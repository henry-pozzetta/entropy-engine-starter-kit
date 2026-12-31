# Changelog

All notable changes are listed here.

## [Unreleased]

### Added
- A beginner's view: values arriving, the bars they land in, one reading from 0 to 1, and a Calm, Busy or Wild choice.
- Messages for catching up, warming up, missing data, text data and values outside the limits.
- `--low` and `--high` limits, and a check that more disorder always reads higher.
- Checks that the demo starts on Linux, macOS and Windows, that documented commands run, and that links work.
- `-NoBrowser` (PowerShell) and `--no-browser` (Python) launcher options.
- `archive/` for older files.

### Changed
- **The reading is calculated differently.** Bars now stay fixed while running, and the viewer uses the calculation in `ee/stream.py`. Before, the bars stretched to fit the data, so calm and busy data read the same. Readings are not comparable with v0.1.1.
- The viewer makes its own demo data. The separate generator is optional (`--source tcp`, or `-Source generator` on Windows).
- The 3D arrow is under **Advanced**, and EeFrames print only with `--frames`.
- The viewer's default window is shorter, and pandas and PyYAML are no longer needed.
- README and CLI guide rewritten to describe only what exists.

### Removed
- The Tstar option, which had no effect.

### Fixed
- Browser tabs no longer change the speed of the data, and the viewer runs without one.
- Values from a TCP stream are read in order. JSON values work.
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
