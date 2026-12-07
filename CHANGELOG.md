# Changelog

## [Unreleased]

## [1.0.14] - 2026-12-07

- A Windows system install downloads the Grok Build system setup. The old `win32-x64-system` and `win32-arm64-system` ids return HTTP 500.
- The session stops `GrokBuildSetup` and `GrokBuildUserSetup`, so an in-app update does not install onto the computer.
- macOS starts `Grok Build.app`. An older `Cursor.app` still starts.

## [1.0.13] - 2026-11-29

- Host uninstall removes a cache that contains read-only files, including Git pack files.
- A Linux copy passes tar excludes before the archive member, which GNU tar requires.
- The optional Linux container session attaches its script on stdin, downloads Git, PowerShell, and published bash, and uses a 4 GiB ext4 image.

## [1.0.12] - 2026-11-29

- Batch scripts check out with Windows line endings. Shell scripts and other text files check out with Unix line endings, including scripts added later.

## [1.0.11] - 2026-11-29

- Windows Git is the official `Git-*.tar.bz2` archive, so the stick includes bash. `git/cmd` stays the only Git directory on PATH. An older MinGit tree is replaced because it has no `usr/bin/bash.exe`.
- The wizard can download portable PowerShell 7 into `pwsh/` and prepend it while Cursor is open. The session sets `POWERSHELL_TELEMETRY_OPTOUT=1` and `POWERSHELL_UPDATECHECK=Off`.
- `CursorPortable-Shell.cmd` and `cursor-portable-shell` start cmd, PowerShell, or bash with the stick on that process PATH only.
- Plain `settings.json` gains portable terminal profiles. The default profile is left unchanged.
- macOS and Linux can include GNU bash 5.3.20. Linux x64 is published. Another target is included once its SHA-256 is committed.

## [1.0.10]

- The wizard downloads a relocatable Git onto the drive and prepends it while Cursor is open. Windows uses MinGit. macOS and Linux use the relocatable Git builds from dugite-native.
- The setup wizard uses tkinter from the Python standard library.
- The wizard and pack script install the newest relocatable CPython 3.14 on the drive.
- A push to main publishes a source-only GitHub release and uploads the wheel to PyPI when `[project].version` in `pyproject.toml` changed, or when that version still has no release. That file is the only version to edit. Install the release with `pip install cursor-portable`.
