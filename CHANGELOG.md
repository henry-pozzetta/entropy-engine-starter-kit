# Changelog

All notable changes are listed here.

## [Unreleased]

### Added
- Checks that the demo starts on Linux, macOS and Windows, that documented commands run, and that links work.
- `-NoBrowser` (PowerShell) and `--no-browser` (Python) launcher options.
- `archive/` for older files.

### Changed
- README and CLI guide rewritten to describe only what exists.
- README marks this kit as a 2025 proof of concept with known signal defects.

### Fixed
- The Linux and macOS launcher no longer crashes on start.
- `run-demo.ps1 -Stop` now stops the demo.
- The Windows launcher works from folders with spaces in their names.
- `tools/ee_bench.py` and `ws/ee_stream_server.py` run as documented.
- `LICENSE` is plain text, so tools can recognize it as MIT.

## [v0.1.1] - 2025-08-27

- Launcher cleanup, cone arrows in the viewer, and generator fixes.

## [v0.1.0] - 2025-08-26

- Initial release.
- *Correction:* the original entry listed schema validation, TTL and idempotency. The viewer writes a time-to-live value into its output, but does not implement these checks.

[Unreleased]: https://github.com/henry-pozzetta/entropy-engine-starter-kit/compare/v0.1.1...main
[v0.1.1]: https://github.com/henry-pozzetta/entropy-engine-starter-kit/releases/tag/v0.1.1
[v0.1.0]: https://github.com/henry-pozzetta/entropy-engine-starter-kit/releases/tag/v0.1.0
