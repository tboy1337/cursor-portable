"""Set the portable interpreter in settings.json without destroying JSONC."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from pathlib import Path

from cursor_portable.json_io import dump_object, load_object

LOGGER = logging.getLogger(__name__)


def set_interpreter(settings_path: Path, interpreter: Path) -> bool:
    """Point ``python.defaultInterpreterPath`` at the portable interpreter.

    Returns False when the file is JSONC or otherwise not plain JSON. The file
    is left unchanged in that case so comments are not discarded.
    """
    return _set_json_setting(
        settings_path,
        "python.defaultInterpreterPath",
        str(interpreter),
        "interpreter",
    )


def set_git_path(settings_path: Path, executable: Path) -> bool:
    """Point ``git.path`` at the portable Git executable.

    Returns False when the file is JSONC or otherwise not plain JSON. The file
    is left unchanged in that case so comments are not discarded.
    """
    return _set_json_setting(settings_path, "git.path", str(executable), "git path")


def _set_json_setting(settings_path: Path, key: str, value: str, label: str) -> bool:
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    if not settings_path.exists():
        settings_path.write_text(dump_object({key: value}), encoding="utf-8")
        LOGGER.info("Wrote %s setting to %s", label, settings_path)
        return True
    loaded = load_object(settings_path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        LOGGER.warning("Left %s unchanged because it is not plain JSON.", settings_path)
        return False
    loaded[key] = value
    settings_path.write_text(dump_object(loaded), encoding="utf-8")
    LOGGER.info("Updated %s setting in %s", label, settings_path)
    return True


def merge_object_setting(
    settings_path: Path,
    key: str,
    incoming: Mapping[str, object],
    label: str,
) -> bool:
    """Merge ``incoming`` into the object stored at ``key``.

    A JSONC file is left unchanged. An existing object keeps keys that are not
    in ``incoming``. A value that is not an object is left unchanged.
    """
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    if not settings_path.exists():
        settings_path.write_text(
            dump_object({key: dict(incoming)}),
            encoding="utf-8",
        )
        LOGGER.info("Wrote %s setting to %s", label, settings_path)
        return True
    loaded = load_object(settings_path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        LOGGER.warning(
            "Left %s unchanged because it is not plain JSON.",
            settings_path,
        )
        return False
    merged = _merged_object(loaded.get(key), incoming)
    if merged is None:
        LOGGER.warning(
            "Left %s unchanged because %s is not a JSON object.",
            settings_path,
            key,
        )
        return False
    loaded[key] = merged
    settings_path.write_text(dump_object(loaded), encoding="utf-8")
    LOGGER.info("Updated %s setting in %s", label, settings_path)
    return True


def _merged_object(
    current: object,
    incoming: Mapping[str, object],
) -> dict[str, object] | None:
    if current is None:
        return dict(incoming)
    if not isinstance(current, dict):
        return None
    merged: dict[str, object] = {}
    for key, value in current.items():
        if not isinstance(key, str):
            return None
        merged[key] = value
    merged.update(incoming)
    return merged
