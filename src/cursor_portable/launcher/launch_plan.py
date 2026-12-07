"""Arguments used to start the cached Cursor executable."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path
import plistlib

from cursor_portable.models import HostSystem
from cursor_portable.repack.layout import StickLayout

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class LaunchCommand:
    """A Cursor command line and the environment added for this session."""

    argv: tuple[str, ...]
    extra_env: tuple[tuple[str, str], ...]


def python_segments(layout: StickLayout, system: HostSystem) -> tuple[str, ...]:
    """Directories prepended to PATH so the portable interpreter is first."""
    if system is HostSystem.WINDOWS:
        return (str(layout.python), str(layout.python / "Scripts"))
    return (str(layout.python / "bin"),)


def git_segments(layout: StickLayout, system: HostSystem) -> tuple[str, ...]:
    """Directory prepended to PATH so the portable Git is ahead of the host."""
    if system is HostSystem.WINDOWS:
        return (str(layout.git / "cmd"),)
    return (str(layout.git / "bin"),)


def pwsh_segments(layout: StickLayout) -> tuple[str, ...]:
    """Directory prepended so the portable PowerShell is on PATH."""
    return (str(layout.pwsh),)


def bash_segments(layout: StickLayout, system: HostSystem) -> tuple[str, ...]:
    """Directory prepended for the static bash on macOS and Linux.

    Windows bash is started by its absolute path. ``git/usr/bin`` is not added.
    """
    if system is HostSystem.WINDOWS:
        return ()
    return (str(layout.bash / "bin"),)


def session_segments(layout: StickLayout, system: HostSystem) -> tuple[str, ...]:
    """Python, then Git, then PowerShell, then bash on macOS and Linux."""
    return (
        python_segments(layout, system)
        + git_segments(layout, system)
        + pwsh_segments(layout)
        + bash_segments(layout, system)
    )


def interpreter_path(layout: StickLayout, system: HostSystem) -> Path:
    """Path of the portable interpreter on this operating system."""
    if system is HostSystem.WINDOWS:
        return layout.python / "python.exe"
    return layout.python / "bin" / "python3"


def cursor_executable(cache_dir: Path, system: HostSystem) -> Path:
    """Executable inside the local app cache."""
    if system is HostSystem.WINDOWS:
        return cache_dir / "Cursor.exe"
    if system is HostSystem.MACOS:
        return _macos_executable(cache_dir)
    return cache_dir / "cursor"


def app_present(cache_dir: Path) -> bool:
    """Return whether the cache holds a Cursor or Grok Build application."""
    names = ("Cursor.exe", "cursor")
    if any((cache_dir / name).exists() for name in names):
        return True
    return any(path.is_dir() for path in cache_dir.glob("*.app"))


def _macos_executable(cache_dir: Path) -> Path:
    """Return the app binary, or the historical Cursor.app path."""
    bundle = _macos_bundle(cache_dir)
    if bundle is None:
        return cache_dir / "Cursor.app" / "Contents" / "MacOS" / "Cursor"
    binary = _bundle_executable_name(bundle)
    LOGGER.info("macOS application is %s (%s)", bundle.name, binary)
    return bundle / "Contents" / "MacOS" / binary


def _macos_bundle(cache_dir: Path) -> Path | None:
    """Return one application bundle in the cache."""
    bundles = sorted(path for path in cache_dir.glob("*.app") if path.is_dir())
    if len(bundles) == 1:
        return bundles[0]
    legacy = cache_dir / "Cursor.app"
    if legacy.is_dir():
        return legacy
    if bundles:
        return bundles[0]
    return None


def _bundle_executable_name(bundle: Path) -> str:
    """Read CFBundleExecutable, or the bundle name without ``.app``."""
    listed = _plist_executable(bundle / "Contents" / "Info.plist")
    if listed:
        return listed
    return bundle.stem


def _plist_executable(info: Path) -> str:
    """Return CFBundleExecutable from an Info.plist, or an empty string."""
    if not info.is_file():
        return ""
    try:
        with info.open("rb") as handle:
            loaded = plistlib.load(handle)
    except (OSError, plistlib.InvalidFileException, ValueError):
        LOGGER.warning("Could not read %s", info)
        return ""
    if not isinstance(loaded, dict):
        return ""
    name = loaded.get("CFBundleExecutable")
    if isinstance(name, str) and name:
        return name
    return ""


def build_launch(
    layout: StickLayout,
    cache_dir: Path,
    scratch_dir: Path,
    system: HostSystem,
) -> LaunchCommand:
    """Build the Cursor command. The session profile sits beside the executable.

    ``NODE_NO_WARNINGS=1`` is set on the Cursor process. Packaged Electron
    ignores ``NODE_OPTIONS``, and Cursor's Node still calls ``url.parse()``.
    Without this, that deprecation (DEP0169) is printed in the launcher console.
    """
    del layout
    executable = cursor_executable(cache_dir, system)
    data = cache_dir / "data"
    argv = (
        str(executable),
        f"--user-data-dir={data / 'user-data'}",
        f"--extensions-dir={data / 'extensions'}",
        f"--disk-cache-dir={scratch_dir}",
    )
    env = (
        ("TMP", str(scratch_dir)),
        ("TEMP", str(scratch_dir)),
        ("TMPDIR", str(scratch_dir)),
        ("NODE_NO_WARNINGS", "1"),
        ("POWERSHELL_TELEMETRY_OPTOUT", "1"),
        ("POWERSHELL_UPDATECHECK", "Off"),
    )
    return LaunchCommand(argv=argv, extra_env=env)
