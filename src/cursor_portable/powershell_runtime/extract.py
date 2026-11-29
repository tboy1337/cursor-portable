"""Unpack a PowerShell zip or tar archive into regular files."""

from __future__ import annotations

import logging
from pathlib import Path, PurePosixPath
import tarfile
import zipfile

from cursor_portable.failure import Failure

LOGGER = logging.getLogger(__name__)


def unpack_powershell(archive: Path, destination: Path) -> Failure | None:
    """Write ``archive`` into ``destination``. The directory must already exist."""
    LOGGER.info("Extracting PowerShell archive %s into %s", archive, destination)
    try:
        if zipfile.is_zipfile(archive):
            _extract_zip(archive, destination)
            return None
        with tarfile.open(archive, "r:*") as handle:
            handle.extractall(destination, filter="data")
    except (
        OSError,
        tarfile.TarError,
        zipfile.BadZipFile,
        UnicodeError,
        ValueError,
    ) as exc:
        return Failure("pwsh", f"Could not extract {archive.name}: {exc}")
    return None


def powershell_root(extracted: Path) -> Path | Failure:
    """Return the directory that contains ``pwsh`` or ``pwsh.exe``."""
    found = [
        path
        for name in ("pwsh.exe", "pwsh")
        for path in extracted.rglob(name)
        if path.is_file()
    ]
    if not found:
        return Failure("pwsh", "The PowerShell archive has no pwsh executable.")
    found.sort(key=lambda path: len(path.parts))
    return found[0].parent


def _extract_zip(archive: Path, destination: Path) -> None:
    with zipfile.ZipFile(archive) as handle:
        for info in handle.infolist():
            relative = _zip_relative(info.filename)
            if relative is None:
                raise ValueError(f"Refusing archive member {info.filename}.")
            target = destination / relative
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(handle.read(info))


def _zip_relative(name: str) -> Path | None:
    text = name.replace("\\", "/")
    if text.startswith("/") or (len(text) >= 2 and text[1] == ":"):
        return None
    parts: list[str] = []
    for part in PurePosixPath(text).parts:
        if part in {"", "."}:
            continue
        if part == "..":
            return None
        parts.append(part)
    return Path(*parts)
