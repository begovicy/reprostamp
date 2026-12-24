"""Deterministic file manifests for reproducible research artifacts."""
import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path
import sys

VERSION = 1
RELEASE = '0.2.1'
SHA256 = re.compile(r'^[0-9a-f]{64}$')

def stamp(st):
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def same_file_across_apis(path_stat, fd_stat):
    # CPython #157671: Windows stat/lstat and fstat can report different
    # meanings for ctime. Compare ctime only within each API on Windows.
    if not stat.S_ISREG(path_stat.st_mode) or not stat.S_ISREG(fd_stat.st_mode):
        return False
    if getattr(path_stat,"st_file_attributes",0) & 1024:
        return False
    if os.name == "nt":
        return stamp(path_stat)[:4] == stamp(fd_stat)[:4]
    return stamp(path_stat) == stamp(fd_stat)

def digest(path):
    h = hashlib.sha256()
    size = 0
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or getattr(before,"st_file_attributes",0) & 1024:
        raise ValueError("not a regular file")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not same_file_across_apis(before, opened):
            raise ValueError("file changed before reading")
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
        ended = os.fstat(stream.fileno())
        after = path.lstat()
        if (stamp(ended) != stamp(opened) or stamp(after) != stamp(before)
                or not same_file_across_apis(after, ended) or size != before.st_size):
            raise ValueError("file changed while reading")
    return {"sha256": h.hexdigest(), "bytes": size}

def snapshot(root, exclude=()):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    excluded = {Path(p).resolve() for p in exclude}
    entries = {}
    def fail(error):
        raise error
    for folder, dirs, files in os.walk(root, followlinks=False, onerror=fail):
        base = Path(folder)
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in dirs:
            p = base / name
            if p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0) & 1024:
                raise ValueError("symlink directory: " + p.relative_to(root).as_posix())
        for name in sorted(files):
            p = base / name
            if p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0) & 1024 or not p.is_file():
                raise ValueError("not a regular file: " + p.relative_to(root).as_posix())
            if p.resolve() in excluded:
                continue
            entries[p.relative_to(root).as_posix()] = digest(p)
    return {"version": VERSION, "algorithm": "sha256", "files": dict(sorted(entries.items()))}

def validate_manifest(data):
    if not isinstance(data,dict) or type(data.get("version")) is not int or data["version"]!=VERSION or data.get("algorithm")!="sha256" or not isinstance(data.get("files"),dict):
        raise ValueError("unsupported manifest")
    for key,value in data["files"].items():
        if not isinstance(key,str) or not key or "\\" in key or "\x00" in key or any(part in ("",".","..") for part in key.split("/")):
            raise ValueError("invalid manifest path")
        if not isinstance(value,dict) or set(value)!={"sha256","bytes"} or not isinstance(value["sha256"],str) or not SHA256.fullmatch(value["sha256"]) or type(value["bytes"]) is not int or value["bytes"]<0:
            raise ValueError("invalid manifest entry")
    return data

def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result

def load_manifest(path):
    return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8"),object_pairs_hook=unique_object))

def compare(expected, actual):
    before,after=validate_manifest(expected)["files"],validate_manifest(actual)["files"]
    return {
        "added":sorted(after.keys()-before.keys()),
        "missing":sorted(before.keys()-after.keys()),
        "changed":sorted(k for k in before.keys()&after.keys() if before[k]!=after[k]),
    }

def compare_summary(expected,actual):
    changes=compare(expected,actual)
    before=expected["files"];after=actual["files"]
    added=sum(after[k]["bytes"] for k in changes["added"])
    removed=sum(before[k]["bytes"] for k in changes["missing"])
    delta=sum(after[k]["bytes"]-before[k]["bytes"] for k in changes["changed"])
    return {"counts":{**{k:len(v) for k,v in changes.items()},
                      "unchanged":len(before)-len(changes["missing"])-len(changes["changed"])},
            "added_bytes":added,"removed_bytes":removed,"changed_bytes_delta":delta,
            "net_bytes":added-removed+delta}

def move_candidates(expected,actual):
    """Identify unique equal-content pairs among missing and added paths only."""
    changes=compare(expected,actual)
    def group(manifest,paths):
        groups={}
        for path in paths:
            entry=manifest["files"][path]
            groups.setdefault((entry["sha256"],entry["bytes"]),[]).append(path)
        return groups
    before=group(expected,changes["missing"])
    after=group(actual,changes["added"])
    matches=[];ambiguous=0
    for key in sorted(before.keys() & after.keys()):
        a,b=before[key],after[key]
        if len(a)==len(b)==1:
            matches.append({"before":a[0],"after":b[0],"bytes":key[1]})
        else:ambiguous+=1
    matches.sort(key=lambda m:(m["before"],m["after"]))
    return {"unique_matches":matches,"ambiguous_groups":ambiguous,
            "unmatched_missing":len(changes["missing"])-len(matches),
            "unmatched_added":len(changes["added"])-len(matches)}

def write_manifest(path, data):
    # Publish only a complete file. Hard-link publication is exclusive and atomic
    # on filesystems that support hard links; never fall back to overwriting.
    path=Path(path)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",newline="\n",dir=path.parent,prefix=".reprostamp-",delete=False) as stream:
            temp=Path(stream.name)
            json.dump(validate_manifest(data),stream,indent=2,sort_keys=True,ensure_ascii=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp,path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version",action="version",version=RELEASE)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("create", "verify"):
        p = sub.add_parser(cmd)
        p.add_argument("root", type=Path)
        p.add_argument("manifest", type=Path)
    diff=sub.add_parser("diff")
    diff.add_argument("before",type=Path)
    diff.add_argument("after",type=Path)
    diff.add_argument("--summary",action="store_true")
    diff.add_argument("--moves",action="store_true",help="report possible equal-content moves")
    args = parser.parse_args(argv)
    try:
        if args.command=="diff":
            before,after=load_manifest(args.before),load_manifest(args.after)
            changes=compare(before,after)
            report={"changes":changes} if args.summary or args.moves else changes
            if args.summary:report["summary"]=compare_summary(before,after)
            if args.moves:report["move_candidates"]=move_candidates(before,after)
            print(json.dumps(report,indent=2))
            return int(any(changes.values()))
        if args.manifest.is_symlink():
            raise ValueError("manifest must not be a symlink")
        manifest = args.manifest.resolve()
        current = snapshot(args.root, [manifest])
        if args.command == "create":
            write_manifest(manifest,current)
            print(f"Recorded {len(current['files'])} files")
            return 0
        expected = load_manifest(manifest)
        changes = compare(expected, current)
        print(json.dumps(changes, indent=2))
        return int(any(changes.values()))
    except (OSError, ValueError, TypeError) as exc:
        print(f"reprostamp: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
