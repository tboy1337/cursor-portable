"""Choose a relocatable PowerShell 7 build for one stick."""

from __future__ import annotations

from pathlib import Path

from cursor_portable.models import HostSystem

RELEASE_URL = "https://api.github.com/repos/PowerShell/PowerShell/releases/latest"
HASH_ASSET = "hashes.sha256"

# Compressed sizes of the v7.7.0 portable archives. The selector still follows
# the latest release; the wizard uses these figures as the download size.
_DOWNLOAD_BYTES = {
    "windows-x64": 115_330_228,
    "windows-arm64": 107_817_704,
    "linux-x64": 76_881_682,
    "linux-arm64": 72_815_139,
    "macos-x64": 75_989_528,
    "macos-arm64": 71_559_982,
}
_MARKERS = {
    "windows-x64": "win-x64.zip",
    "windows-arm64": "win-arm64.zip",
    "linux-x64": "linux-x64.tar.gz",
    "linux-arm64": "linux-arm64.tar.gz",
    "macos-x64": "osx-x64.tar.gz",
    "macos-arm64": "osx-arm64.tar.gz",
}
_EXCLUDED = ("fxdependent", "musl", "preview")


def powershell_release_url() -> str:
    """Return the GitHub latest-release URL for PowerShell."""
    return RELEASE_URL


def powershell_executable(folder: Path, system: HostSystem) -> Path:
    """Path of the portable ``pwsh`` executable for ``system``."""
    if system is HostSystem.WINDOWS:
        return folder / "pwsh.exe"
    return folder / "pwsh"


def powershell_tree_matches(folder: Path) -> bool:
    """Return whether ``folder`` contains a portable PowerShell tree."""
    return (folder / "pwsh.exe").is_file() or (folder / "pwsh").is_file()


def download_bytes(system: HostSystem, arch: str) -> int | None:
    """Return the compressed size shown in the wizard, or None when unknown."""
    return _DOWNLOAD_BYTES.get(f"{system.value}-{arch}")


def about_megabytes(size: int) -> str:
    """Return ``size`` rounded to the nearest decimal megabyte."""
    return f"about {(size + 500_000) // 1_000_000} MB"


def select_powershell_asset(
    names: tuple[str, ...],
    system: HostSystem,
    arch: str,
) -> str | None:
    """Return the newest portable PowerShell asset for ``system`` and ``arch``."""
    marker = _MARKERS.get(f"{system.value}-{arch}")
    if marker is None:
        return None
    matches = [name for name in names if _asset_matches(name, marker)]
    if not matches:
        return None
    return max(matches, key=_version_key)


def _asset_matches(name: str, marker: str) -> bool:
    folded = name.casefold()
    if not folded.endswith(marker):
        return False
    return all(token not in folded for token in _EXCLUDED)


def _version_key(name: str) -> tuple[int, ...]:
    """Return the numeric version encoded in a PowerShell asset name.

    Names look like ``PowerShell-7.7.0-win-x64.zip``. Comparing those strings
    would treat 7.9 as newer than 7.10.
    """
    token = name.casefold().removeprefix("powershell-").split("-", 1)[0]
    parts: list[int] = []
    for piece in token.split("."):
        if not piece.isdigit():
            return tuple(parts)
        parts.append(int(piece))
    return tuple(parts)
