"""Names and storage locations of OXORIA-NUBIUM.

The Python package is still called "oxoria" so that plugins and updates
from the original project keep working.
"""
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QUrl

APP_NAME = "OXORIA-NUBIUM"
APP_ID = "oxoria-nubium"
VERSION = "0.1.0"
PROJECT_URL = "https://github.com/yuuuyuuuyuuun/oxoria"
ORIGINAL_URL = "https://github.com/shinonome-MiDUki/oxoria"
CAPTURE_MONITOR_TITLE = f"{APP_NAME} Screen Capture Monitor"
DATA_DIR_ENV = "OXORIA_NUBIUM_CENTRAL_REPO_DIR"


def app_settings() -> QSettings:
    return QSettings("App", APP_ID)


def original_settings() -> QSettings:
    """Settings of the original OXORIA. Read only."""
    return QSettings("App", "oxoria")


def default_data_dir() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        return home / "AppData/Local" / APP_ID
    if sys.platform == "darwin":
        return home / "Library/Application Support" / APP_ID
    return home / ".local/share" / APP_ID


def manual_url() -> QUrl:
    folder = Path(sys._MEIPASS if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2])
    for manual in (folder / "docs").glob("*.html"):
        return QUrl.fromLocalFile(str(manual))
    return QUrl(PROJECT_URL)


def licenses_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "licenses"
    return Path(__file__).resolve().parents[2]
