<p align="center">
  <img src="assets/cover.png" width="100%" alt="reprostamp research project cover" />
</p>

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

## Manifest integrity (0.2)

The `diff BEFORE AFTER` command compares two existing manifests without reading the original dataset. Invalid entries and duplicate JSON keys are rejected. File identity, size and timestamp checks detect many concurrent changes while hashing, but do not provide a filesystem snapshot or protection against an adversary. Manifest creation uses a temporary file and exclusive hard-link publication: it requires a filesystem supporting hard links, never overwrites an existing destination, and does not guarantee power-loss durability. Windows reparse points and symbolic links are rejected during directory traversal. Use stable, trusted input directories. Manifest hashes establish content equality, not authenticity or malware-free status.

## Actual command-line output

![Captured output from a real execution of the CLI](assets/cli-preview.png)

This image renders an excerpt of actual output, not a separate graphical interface. [Full captured output](assets/cli-output.txt) · [Reproduction script and example fixtures](https://github.com/begovicy/begovicy/blob/main/tools/capture_cli.py). The capture uses public or fabricated example inputs; temporary directory paths are redacted.
