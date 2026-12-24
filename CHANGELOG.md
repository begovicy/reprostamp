# Changelog

## 0.2.1

- Correct Windows path versus descriptor timestamp comparison (CPython #157671). Retain same-API mutation checks and cross-API file identity checks.
- Add four regression tests.


## 0.2.0
- Strict manifest structure, path and digest validation, including duplicate JSON keys.
- Exclusive atomic publication via hard links on supporting filesystems.
- File identity, size and timestamp checks during hashing; reject directory reparse points.
- Offline manifest-to-manifest diff command.
- Five additional integrity tests.

## 0.1.0
Initial deterministic directory manifests and verification.
