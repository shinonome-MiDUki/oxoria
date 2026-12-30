# PyInstaller build definition. Run it through scripts/build.py.
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
PACKAGE = ROOT / "src/oxoria"
ICON = str(PACKAGE / "_resources/assets/icon.png")
sys.path.insert(0, str(ROOT / "src"))
from oxoria.branding import APP_NAME

# Parts that PyInstaller adds on its own but the app never uses.
# Qt Virtual Keyboard is GPL only, and the QML / Quick libraries are only there because of it.
UNUSED = ("virtualkeyboard", "qt6qml", "qtqml", "qt6quick", "qtquick",
          "qt6pdf", "qtpdf", "qpdf", "opencv_videoio_ffmpeg")


def used(entries):
    return [entry for entry in entries
            if not any(part in entry[0].replace("\\", "/").lower() for part in UNUSED)]


a = Analysis(
    [str(ROOT / "scripts/pyinstaller_entry.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(PACKAGE / "_resources"), "oxoria/_resources"),
        (str(PACKAGE / "__main__.py"), "oxoria"),
        (str(ROOT / "build/licenses"), "licenses"),
        (str(ROOT / "docs"), "docs"),
    ],
    hiddenimports=collect_submodules("oxoria", filter=lambda name: name != "oxoria.search.quantumize"),
    excludes=["oxoria.search.quantumize"],
)
a.binaries = used(a.binaries)
a.datas = used(a.datas)

exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name=APP_NAME, console=False, icon=ICON)
collected = COLLECT(exe, a.binaries, a.datas, name=APP_NAME)
if sys.platform == "darwin":
    app = BUNDLE(collected, name=f"{APP_NAME}.app", icon=ICON,
                 bundle_identifier="io.github.yuuuyuuuyuuun.oxoria-nubium")
