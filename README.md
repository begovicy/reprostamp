# reprostamp

**Make research artifacts independently verifiable.**

A dependency-free Python CLI for recording deterministic SHA-256 manifests and checking a dataset or experiment output directory for added, missing, or modified files. Intended for research teams, data pipelines, and software release artifacts.

## Usage

Requires Python 3.10+.

```sh
python reprostamp.py create ./dataset manifest.json
python reprostamp.py verify ./dataset manifest.json
python -m unittest -v
```

The manifest uses sorted relative paths, SHA-256 digests, and byte counts, with no timestamps or absolute paths. Verification returns a machine-readable JSON diff. Exit codes: 0 match or created, 1 differences, 2 input or filesystem error. Creation refuses to overwrite an existing manifest. Symlinks are rejected and .git directories excluded.

## Scope and limitations

This is a file-integrity utility, not a signed attestation or proof of scientific validity. Protect the manifest separately. Do not modify files during a scan; concurrent changes are not locked. File metadata and empty directories are not recorded. Files are not uploaded. Manifests can reveal filenames; review them before sharing.

## Example

```json
{"added":["new.csv"],"missing":[],"changed":["results.csv"]}
```

MIT licensed. Issues and reproducible bug reports welcome.

## Source and security

The source code, tests and MIT license are publicly available in this repository. No separate executable installer is required for the documented source-based workflow. Review [SECURITY.md](SECURITY.md) for the program's access and security limitations. Run the test suite locally before use; independent security review has not been established.
