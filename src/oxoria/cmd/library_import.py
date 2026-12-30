"""Copy the library of the original OXORIA into OXORIA-NUBIUM.

The original files are only read, never changed.
"""
import json
import shutil
from pathlib import Path

from oxoria.branding import original_settings

LIBRARY_FOLDERS = ["resources_lib", "config", "img_process", "language_model",
                   "model", "plugins", "script"]
PROFILE = "resources_lib/resources_profile.json"


def find_original_library() -> Path | None:
    value = original_settings().value("central_repo_dir", "")
    if value and (Path(value) / PROFILE).exists():
        return Path(value)
    return None


def has_library(folder: str | Path) -> bool:
    return (Path(folder) / PROFILE).exists()


def is_same_or_nested(folder: str | Path, other: str | Path) -> bool:
    folder, other = Path(folder).resolve(), Path(other).resolve()
    return folder == other or other in folder.parents or folder in other.parents


def copy_library(source: str | Path, target: str | Path) -> None:
    source, target = Path(source), Path(target)
    for name in LIBRARY_FOLDERS:
        if (source / name).is_dir():
            shutil.copytree(source / name, target / name, dirs_exist_ok=True)
    # Both files can hold absolute paths into the original library
    for name in ("resources_profile.json", "temp_resources.json"):
        file = target / "resources_lib" / name
        if file.exists():
            _point_to_copy(file, source / "resources_lib", target / "resources_lib")


def _point_to_copy(file: Path, source_lib: Path, target_lib: Path) -> None:
    entries = json.loads(file.read_text(encoding="utf-8"))
    changed = False
    for entry in entries.values():
        path = Path(entry.get("path", ""))
        if path.is_absolute() and path.is_relative_to(source_lib):
            entry["path"] = str(target_lib / path.relative_to(source_lib))
            changed = True
    if changed:
        file.write_text(json.dumps(entries, ensure_ascii=False, indent=4), encoding="utf-8")
