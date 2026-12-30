"""Collect the license files of everything that is shipped with the app."""
import shutil
import sys
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
FILE_NAMES = ("licen", "copying", "notice", "thirdparty", "third_party", "authors")
# Packages whose wheels have no usable license text -> text to ship instead
FALLBACK = {
    "tokenizers": ROOT / "LICENSE",  # Apache License 2.0
    "flatbuffers": ROOT / "LICENSE",  # Apache License 2.0
    "pyside6": ROOT / "licenses/LGPL-3.0.txt",
    "pyside6-essentials": ROOT / "licenses/LGPL-3.0.txt",
    "pyside6-addons": ROOT / "licenses/LGPL-3.0.txt",
    "shiboken6": ROOT / "licenses/LGPL-3.0.txt",
}
# Installed along with PySide6, but no part of them is in the app
NOT_SHIPPED = ("pyside6-pdf", "pyside6-webengine")


def normalized(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


def shipped_packages() -> dict[str, metadata.Distribution]:
    """Every installed package the app needs, directly or indirectly."""
    found = {}
    waiting = ["oxoria-nubium"]
    while waiting:
        name = normalized(waiting.pop())
        if name in found:
            continue
        try:
            found[name] = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        for line in found[name].requires or []:
            requirement = Requirement(line)
            if requirement.marker is None or requirement.marker.evaluate({"extra": ""}):
                waiting.append(requirement.name)
    if "oxoria-nubium" not in found:
        raise SystemExit("Install the app first: python -m pip install . pyinstaller")
    del found["oxoria-nubium"]
    for name in NOT_SHIPPED:
        found.pop(name, None)
    found["pyinstaller"] = metadata.distribution("pyinstaller")
    return found


def license_files(package: metadata.Distribution) -> list[Path]:
    files = []
    for entry in package.files or []:
        # Texts of the package itself: in *.dist-info or directly in the package folder
        in_info = entry.parts[0].endswith(".dist-info")
        if (in_info or len(entry.parts) == 2) and entry.name.lower().startswith(FILE_NAMES):
            path = Path(package.locate_file(entry))
            if path.is_file() and path.suffix.lower() not in (".py", ".pyc"):
                files.append(path)
    return files


def python_license() -> list[Path]:
    base = Path(sys.base_prefix)
    places = [base / "LICENSE.txt", base / "LICENSE", Path(shutil.__file__).parent / "LICENSE.txt"]
    return [path for path in places if path.is_file()][:1]


def collect(target: Path) -> None:
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    shutil.copy(ROOT / "LICENSE", target / "LICENSE.txt")
    shutil.copy(ROOT / "NOTICE", target / "NOTICE.txt")
    for text in (ROOT / "licenses").glob("*.txt"):
        shutil.copy(text, target)

    rows = []
    for name, package in sorted(shipped_packages().items()):
        files = license_files(package)
        if name in FALLBACK:
            files = [FALLBACK[name]]
        if not files:
            raise SystemExit(f"No license text found for {name}")
        folder = target / "third_party" / name
        folder.mkdir(parents=True)
        for number, path in enumerate(files):
            new_name = path.name if not (folder / path.name).exists() else f"{number}_{path.name}"
            shutil.copy(path, folder / new_name)
        info = package.metadata
        homepage = info.get("Home-page") or next(
            (url.split(",", 1)[1].strip() for url in info.get_all("Project-URL") or []), "")
        rows.append(f"{info['Name']} {package.version}  {homepage}".rstrip())

    python_files = python_license()
    if not python_files:
        raise SystemExit("No license text found for Python")
    (target / "third_party/python").mkdir()
    shutil.copy(python_files[0], target / "third_party/python/LICENSE.txt")
    for number, terms in enumerate(sorted(Path(sys.base_prefix).glob("tcl/t*8.6/license.terms"))):
        shutil.copy(terms, target / f"third_party/python/tcl_tk_{number}.txt")
    rows.append(f"Python {sys.version.split()[0]} (with Tcl/Tk, OpenSSL and SQLite)  https://www.python.org")
    (target / "third_party/PACKAGES.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
