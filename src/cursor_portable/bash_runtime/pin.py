"""Choose a relocatable bash build for macOS or Linux.

Windows bash comes from the Git tree. This module is only the static binary
built for the other two systems. ``SHA256SUMS`` is empty until that build is
published.
"""

from __future__ import annotations

from pathlib import Path

from cursor_portable.download.sum_file import expected_sha256
from cursor_portable.models import HostSystem

_SUMS = Path(__file__).with_name("SHA256SUMS")
_NAMES = {
    "linux-x64": "bash-linux-x64",
    "linux-arm64": "bash-linux-arm64",
    "macos-x64": "bash-macos-x64",
    "macos-arm64": "bash-macos-arm64",
}


def bash_asset_name(system: HostSystem, arch: str) -> str | None:
    """Return the static bash file name, or None on Windows."""
    if system is HostSystem.WINDOWS:
        return None
    return _NAMES.get(f"{system.value}-{arch}")


def bash_executable(folder: Path) -> Path:
    """Path of the static ``bash`` binary inside ``folder``."""
    return folder / "bin" / "bash"


def bash_tree_matches(folder: Path) -> bool:
    """Return whether ``folder`` contains the static bash binary."""
    return bash_executable(folder).is_file()


def committed_sha256(name: str) -> str | None:
    """Return the SHA-256 committed for ``name``, or None when it is absent."""
    if not _SUMS.is_file():
        return None
    return expected_sha256(_SUMS.read_text(encoding="utf-8"), name)


def bash_is_published(system: HostSystem, arch: str) -> bool:
    """Return whether this target has a committed static bash binary."""
    name = bash_asset_name(system, arch)
    if name is None:
        return False
    return committed_sha256(name) is not None


def vendored_bash(name: str) -> Path | None:
    """Return a binary shipped beside this module when its hash matches."""
    digest = committed_sha256(name)
    candidate = Path(__file__).with_name("vendor") / name
    if digest is None or not candidate.is_file():
        return None
    return candidate
