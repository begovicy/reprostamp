"""Deterministic file manifests for reproducible research artifacts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

VERSION = 1

def digest(path):
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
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
            if p.is_symlink():
                raise ValueError("symlink directory: " + p.relative_to(root).as_posix())
        for name in sorted(files):
            p = base / name
            if p.is_symlink() or not p.is_file():
                raise ValueError("not a regular file: " + p.relative_to(root).as_posix())
            if p.resolve() in excluded:
                continue
            entries[p.relative_to(root).as_posix()] = digest(p)
    return {"version": VERSION, "algorithm": "sha256", "files": dict(sorted(entries.items()))}

def compare(expected, actual):
    if not isinstance(expected, dict) or expected.get("version") != VERSION or expected.get("algorithm") != "sha256" or not isinstance(expected.get("files"), dict):
        raise ValueError("unsupported manifest")
    before, after = expected["files"], actual["files"]
    return {
        "added": sorted(after.keys() - before.keys()),
        "missing": sorted(before.keys() - after.keys()),
        "changed": sorted(k for k in before.keys() & after.keys() if before[k] != after[k]),
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("create", "verify"):
        p = sub.add_parser(cmd)
        p.add_argument("root", type=Path)
        p.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.manifest.is_symlink():
            raise ValueError("manifest must not be a symlink")
        manifest = args.manifest.resolve()
        current = snapshot(args.root, [manifest])
        if args.command == "create":
            with manifest.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(current, stream, indent=2, sort_keys=True, ensure_ascii=True)
                stream.write("\n")
            print(f"Recorded {len(current['files'])} files")
            return 0
        expected = json.loads(manifest.read_text(encoding="utf-8"))
        changes = compare(expected, current)
        print(json.dumps(changes, indent=2))
        return int(any(changes.values()))
    except (OSError, ValueError, TypeError) as exc:
        print(f"reprostamp: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
