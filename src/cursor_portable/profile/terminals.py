"""Cursor terminal profiles for the shells carried on the stick."""

from __future__ import annotations

import logging
from pathlib import Path

from cursor_portable.models import HostSystem
from cursor_portable.powershell_runtime.pin import powershell_executable
from cursor_portable.profile.settings import merge_object_setting
from cursor_portable.repack.layout import StickLayout

LOGGER = logging.getLogger(__name__)

POWERSHELL_PROFILE = "Portable PowerShell"
COMMAND_PROFILE = "Portable Command Prompt"
BASH_PROFILE = "Portable Bash"
_PROFILE_KEYS = {
    HostSystem.WINDOWS: "terminal.integrated.profiles.windows",
    HostSystem.MACOS: "terminal.integrated.profiles.osx",
    HostSystem.LINUX: "terminal.integrated.profiles.linux",
}


def profile_key(system: HostSystem) -> str:
    """Return the Cursor settings key for terminal profiles on ``system``."""
    return _PROFILE_KEYS[system]


def shell_profiles(layout: StickLayout, system: HostSystem) -> dict[str, object]:
    """Profiles for the shells that are actually present on ``layout``."""
    profiles: dict[str, object] = {}
    executable = powershell_executable(layout.pwsh, system)
    if executable.is_file():
        profiles[POWERSHELL_PROFILE] = {
            "path": str(executable),
            "args": ["-NoLogo"],
        }
    if system is HostSystem.WINDOWS:
        profiles[COMMAND_PROFILE] = {"path": "cmd.exe"}
    bash = _bash_path(layout, system)
    if bash is not None:
        profiles[BASH_PROFILE] = {"path": str(bash)}
    return profiles


def apply_shell_profiles(
    settings: Path,
    layout: StickLayout,
    system: HostSystem,
) -> bool:
    """Merge portable shell profiles. The default profile is left alone."""
    profiles = shell_profiles(layout, system)
    if not profiles:
        LOGGER.info("No portable shell profiles to write for %s", system.value)
        return True
    return merge_object_setting(
        settings,
        profile_key(system),
        profiles,
        "terminal profiles",
    )


def _bash_path(layout: StickLayout, system: HostSystem) -> Path | None:
    if system is HostSystem.WINDOWS:
        return _windows_bash(layout.git)
    candidate = layout.bash / "bin" / "bash"
    if candidate.is_file():
        return candidate
    return None


def _windows_bash(git_root: Path) -> Path | None:
    """Absolute bash from Git for Windows. ``usr/bin`` stays off PATH."""
    for relative in (Path("bin") / "bash.exe", Path("usr") / "bin" / "bash.exe"):
        candidate = git_root / relative
        if candidate.is_file():
            return candidate
    return None
