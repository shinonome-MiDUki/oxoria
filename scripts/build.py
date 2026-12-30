# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import shutil
import sys
from pathlib import Path

import PyInstaller.__main__

from collect_licenses import collect

ROOT = Path(__file__).resolve().parents[1]

collect(ROOT / "build/licenses")
PyInstaller.__main__.run([
    str(ROOT / "scripts/app.spec"),
    "--noconfirm",
    "--clean",
    f"--distpath={ROOT / 'dist'}",
    f"--workpath={ROOT / 'build'}",
])

# Put the manual and the texts next to the app, where users can see them
target = ROOT / "dist" if sys.platform == "darwin" else ROOT / "dist/OXORIA-NUBIUM"
shutil.copy(ROOT / "LICENSE", target / "LICENSE.txt")
shutil.copy(ROOT / "NOTICE", target / "NOTICE.txt")
for manual in (ROOT / "docs").glob("*.html"):
    shutil.copy(manual, target)
