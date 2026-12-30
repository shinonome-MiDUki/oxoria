import sys
import os
import json
import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, 
    QMenu, QToolBar
)
from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtGui import QAction

from oxoria.ui.canvas_area.ctx_menu import CanvasCtxMenu
from oxoria.ui.resources_lib.side_panel import SidePanel
from oxoria.ui.ux_widgets.splitter import Splitter
from oxoria.ui.ux_widgets.console_line import ConsoleLine
from oxoria.ui.ux_widgets.console_output import OxoriaConsole
from oxoria.ui.outline.menu_bar import MenuBar
from oxoria.ui.ui_var import UI_Var
from oxoria.global_var import GBVar
from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.search_api import SearchAPI
from oxoria.cmd.config_api import UseConfigData as Cfg

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        GBVar.DATA_DIR = str(QSettings("App", "oxoria").value("central_repo_dir"))
        self.check_temp_registered_resource()
        self.setWindowTitle("Oxoria 1.0")
        self.resize(1280, 800)
        self.setStyleSheet("background: #1E1E1E;")

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.menu_bar = MenuBar(self)
        self.menu_bar.build_menu()

        self.splitter = Splitter(Qt.Orientation.Horizontal)

        self.side_panel = SidePanel()
        self.canvas = CanvasCtxMenu()

        self.splitter.addWidget(self.side_panel)
        self.splitter.addWidget(self.canvas)

        self.splitter.setSizes([Cfg.editor_config().sidebar_default, 9999])
        self.splitter.setCollapsible(0, True)  
        self.splitter.setCollapsible(1, False) 

        main_layout.addWidget(self.splitter, stretch=1)
        main_layout.addWidget(ConsoleLine())
        UI_Var.MAIN_WINDOW = self
        OxoriaConsole.write_console(
            console_text=f"-----{datetime.datetime.now().strftime('%Y/%m/%d %H:%M:%S.%f')}----- \n" \
                "Oxoria launched"
            )

        self.temp_resources_timer = QTimer(self)
        self.temp_resources_timer.timeout.connect(self.refresh_temp_registered_resource)
        self.temp_resources_timer.start(1000)

    def refresh_temp_registered_resource(self):
        if self.check_temp_registered_resource():
            self.side_panel._build_ui()

    def check_temp_registered_resource(self):
        temp_resources_path = Path(QSettings("App", "oxoria").value("central_repo_dir")) / "resources_lib/temp_resources.json"
        if temp_resources_path.exists():
            claimed_path = temp_resources_path.with_name(f"temp_resources_{os.getpid()}.json")
            try:
                with open(temp_resources_path, "r", encoding="utf-8") as f:
                    temp_resources = json.load(f)
                temp_resources_path.rename(claimed_path)
            except (FileNotFoundError, json.JSONDecodeError):
                return False
            resource_api = ResourcesAPI()
            for k, v in temp_resources.items():
                path = Path(v["path"])
                if not path.exists():
                    continue
                resource_profile = resource_api.make_resource_profile(img_path=str(path),
                                                                    name=v["name"],
                                                                    memo=v["memo"],
                                                                    tags=["a", "b", "c"])
                import_status = resource_api.import_resource(img_hash=None,
                                                             img_path=path,
                                                             profile=resource_profile,
                                                             skip_existencce_check=False,
                                                             make_clone=False)
                if not import_status:
                    continue
                search_api = SearchAPI()
                search_api.append_search_base(kw=v["memo"])
            claimed_path.unlink()
            return True
        else:
            return False