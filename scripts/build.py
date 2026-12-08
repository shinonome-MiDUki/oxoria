import os
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src/oxoria"


def data(source: Path, target: str) -> str:
    return f"--add-data={source}{os.pathsep}{target}"


args = [
    str(ROOT / "scripts/pyinstaller_entry.py"),
    "--name=Oxoria",
    "--windowed",
    "--noconfirm",
    "--clean",
    f"--paths={ROOT / 'src'}",
    f"--icon={PACKAGE / '_resources/assets/icon.png'}",
    data(PACKAGE / "_resources", "oxoria/_resources"),
    data(PACKAGE / "__main__.py", "oxoria"),
    "--collect-submodules=oxoria",
    "--exclude-module=oxoria.search.quantumize",
    f"--distpath={ROOT / 'dist'}",
    f"--workpath={ROOT / 'build'}",
    f"--specpath={ROOT / 'build'}",
]
if sys.platform == "darwin":
    args.append("--osx-bundle-identifier=com.shinonome-miduki.oxoria")

PyInstaller.__main__.run(args)
