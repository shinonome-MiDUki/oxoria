# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys
import json
from pathlib import Path
from functools import partial

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, 
    QMenu, QToolBar
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence

from oxoria.global_var import GBVar
from oxoria.cmd.std_menu_cmd import StdMenuCmd
from oxoria.cmd.std_cv_cmd import CvProcessAPI
from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.search_api import SearchAPI
from oxoria.cmd.app_api import AppAPI
from oxoria.cmd.config_api import UseConfigData as Cfg
from oxoria.cmd.package_api import PackageAPI

class MenuBar():
    def __init__(self, main_window: QMainWindow):
        self.main_window = main_window
        self.menu_bar = self.main_window.menuBar()
        with open(Path(GBVar.DATA_DIR).resolve() / "config/editor_config.json", "r", encoding="utf-8") as f:
            self.config = json.load(f)
        if "menu_bar" in self.config:
            self.config["menu_bar"] = self.add_missing_entries(self.config["menu_bar"])

    @staticmethod
    def add_missing_entries(user_menu: dict) -> dict:
        """Show entries added after the user's config file was created.
        The config file itself is left as it is."""
        default_path = Path(__file__).resolve().parents[2] / "_resources/init_config/editor_config.json"
        with open(default_path, "r", encoding="utf-8") as f:
            default_menu = json.load(f)["menu_bar"]
        merged = {}
        for menu_name in [*default_menu, *(name for name in user_menu if name not in default_menu)]:
            default_entries = default_menu.get(menu_name, {})
            user_entries = user_menu.get(menu_name, {})
            if not isinstance(user_entries, dict):
                merged[menu_name] = user_entries
                continue
            merged[menu_name] = {}
            for name in [*default_entries, *(name for name in user_entries if name not in default_entries)]:
                default_entry = default_entries.get(name, {})
                # Older config files list entries without an action, which did nothing
                entry = user_entries.get(name) or default_entry
                if entry.get("action") == default_entry.get("action"):
                    entry = {**default_entry, **entry}
                merged[menu_name][name] = entry
        return merged

    def build_menu(self):
        if "menu_bar" not in self.config:
            return
        std_menu_cmd = StdMenuCmd()
        std_cv_cmd = CvProcessAPI
        canvas_api = CanvasAPI()
        resources_api = ResourcesAPI()
        search_api = SearchAPI()
        app_api = AppAPI()
        package_api = PackageAPI()
        api_set = {
            "std": std_menu_cmd,
            "cv": std_cv_cmd,
            "canvas": canvas_api,
            "resources": resources_api,
            "search": search_api,
            "app": app_api,
            "package": package_api,
            "cfg": Cfg
        }
        for menu_item, entries in self.config["menu_bar"].items():
            if isinstance(entries, dict) and not any(entry.get("action") for entry in entries.values()):
                continue
            menu_item_obj = self.menu_bar.addMenu(str(menu_item))
            if not isinstance(self.config["menu_bar"][menu_item], dict):
                continue
            for action_name, action_config in self.config["menu_bar"][menu_item].items():
                if action_config.get("separator", None) is not None:
                    menu_item_obj.addSeparator()
                    continue
                if action_config.get("action", None) is None:
                    continue
                action = QAction(action_name, self.main_window)
                if action_config.get("action", None) is not None:
                    cmd = str(action_config.get("action"))
                    action.triggered.connect(partial(exec, cmd, api_set))
                    if action_config.get("shortcut", None) is not None:
                        shortcuts = action_config.get("shortcut")
                        if isinstance(shortcuts, str):
                            shortcuts = [shortcuts]
                        action.setShortcuts([QKeySequence(shortcut) for shortcut in shortcuts])
                menu_item_obj.addAction(action)