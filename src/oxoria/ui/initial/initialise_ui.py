# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import json
import shutil
import platform
from dotenv import set_key, find_dotenv
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QWidget, 
    QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QStackedWidget, 
    QFileDialog, QStyle, QCheckBox, QMessageBox
    )
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap, QDesktopServices

from oxoria.cmd.app_api import AppAPI
from oxoria.search.use_vector import UseVector
from oxoria.global_var import GBVar
from oxoria.branding import APP_NAME, DATA_DIR_ENV, app_settings, default_data_dir
from oxoria.cmd.library_import import copy_library, find_original_library, has_library, is_same_or_nested

class InitUI(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Setup")
        self.setFixedSize(600, 640)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.image_label = QLabel("Image Area")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #2c3e50; color: white; font-size: 20px;")
        
        self.current_dir = Path(__file__).resolve().parents[2]
        img_path = self.current_dir / "_resources/assets/initial_image.jpg"
        img = QPixmap(str(img_path))
        self.image_label.setPixmap(img.scaled(600, 345, Qt.KeepAspectRatioByExpanding))
        
        self.image_label.setFixedHeight(345) 
        main_layout.addWidget(self.image_label)

        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)
        self.central_repo_dir = self.app_data_dir()  
        self.folders_to_make = ["resources_lib", "config", "img_process", "language_model"]

        self.setup_page_1()
        self.setup_page_2()
        self.setup_page_3()

    def app_data_dir(self) -> str:
        return str(default_data_dir())

    def setup_page_1(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        layout.addStretch()
        layout.addWidget(QLabel("Central repository directory: "))
        sublauyout = QHBoxLayout()
        self.central_repo = QLineEdit()
        sublauyout.addWidget(self.central_repo)
        self.central_repo.setText(self.central_repo_dir)
        self.browse_btn = QPushButton()
        sublauyout.addWidget(self.browse_btn)
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogStart)
        self.browse_btn.setIcon(icon)
        layout.addLayout(sublauyout)
        self.browse_btn.setFixedWidth(40)
        self.browse_btn.clicked.connect(self.open_file_dialog)
        
        self.original_library = find_original_library()
        self.import_checkbox = QCheckBox("Copy images and settings from OXORIA (the originals stay as they are)")
        self.import_checkbox.setChecked(self.original_library is not None)
        self.import_checkbox.setVisible(self.original_library is not None)
        layout.addWidget(self.import_checkbox)

        next_btn = QPushButton("Next →")
        next_btn.setFixedHeight(30)
        next_btn.clicked.connect(self.confirm_directory)
        layout.addWidget(next_btn)
        layout.addStretch()
        
        self.stack.addWidget(page)

    def setup_page_2(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addStretch()
        self.use_capture_checkbox = QCheckBox(f"Use {APP_NAME} Screen Capture Monitor")
        layout.addWidget(self.use_capture_checkbox)
        layout.addStretch()

        next_btn = QPushButton("Next →")
        next_btn.setFixedHeight(30)
        next_btn.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        layout.addWidget(next_btn)
        
        self.stack.addWidget(page)

    def setup_page_3(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        
        layout.addStretch()
        self.is_model_downloaded = False
        self.launch_btn = QPushButton("Download Model")
        self.launch_btn.clicked.connect(self.launch_main_window)
        layout.addWidget(self.launch_btn)
        layout.addStretch()
        
        self.stack.addWidget(page)

    def open_file_dialog(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory", str(Path.home()))
        if dir_path:
            self.central_repo_dir = dir_path
            self.central_repo.setText(dir_path)

    def confirm_directory(self):
        folder = self.central_repo.text().strip()
        problem = ""
        if not folder or not Path(folder).is_absolute():
            problem = "Please choose a folder."
        elif self.original_library is not None and is_same_or_nested(folder, self.original_library):
            problem = f"This folder is used by OXORIA. Please choose another folder for {APP_NAME}."
        if problem:
            QMessageBox.warning(self, APP_NAME, problem)
            return
        self.central_repo.setText(folder)
        self.stack.setCurrentIndex(1)

    def make_dirs(self):
        self.central_repo_dir = self.central_repo.text()
        if not Path(self.central_repo_dir).exists():
            Path(self.central_repo_dir).mkdir(parents=True, exist_ok=True)
        for folder in self.folders_to_make:
            sub_folder = Path(self.central_repo_dir) / folder
            sub_folder.mkdir(parents=True, exist_ok=True)
        # Files that already exist are kept, so that an existing library can be used again
        if self.import_checkbox.isChecked() and self.original_library is not None and not has_library(self.central_repo_dir):
            copy_library(self.original_library, self.central_repo_dir)
        for name in ("editor_config.json", "app_config.json"):
            config_file = Path(self.central_repo_dir) / "config" / name
            if not config_file.exists():
                shutil.copyfile(self.current_dir / "_resources/init_config" / name, config_file)
        if not has_library(self.central_repo_dir):
            with open(Path(self.central_repo_dir) / "resources_lib" / "resources_profile.json", mode="w", encoding="utf-8") as f:
                json.dump({}, f, ensure_ascii=False, indent=4)
        settings = app_settings()
        settings.setValue("central_repo_dir", self.central_repo_dir)
        env_file = find_dotenv()
        if env_file:
            set_key(env_file, DATA_DIR_ENV, self.central_repo_dir)
        GBVar.DATA_DIR = self.central_repo_dir

    def open_capture_monitor(self):
        situation = "true" if self.use_capture_checkbox.isChecked() else "false"
        app_settings().setValue("use_capture_monitor", situation)
        if self.use_capture_checkbox.isChecked():
            app_api = AppAPI()
            app_api.run_capture_monitor()
            if platform.system() == "Darwin":
                url = QUrl("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")
                QDesktopServices.openUrl(url)
            elif platform.system() == "Windows":
                try:
                    url = QUrl("ms-settings:privacy-extra-caps")
                    QDesktopServices.openUrl(url)
                except:
                    url = QUrl("ms-settings:privacy")
                    QDesktopServices.openUrl(url)
            else:
                pass

    def launch_main_window(self):
        if not self.is_model_downloaded:
            self.make_dirs()
            self.open_capture_monitor()
            model_dir = Path(GBVar.DATA_DIR).resolve() / "model"
            model_config_path = model_dir / "config.json"
            if not model_dir.exists() or not model_config_path.exists():
                UseVector().drop_model_and_tokenizer()
            self.launch_btn.setText("Launch")
            self.is_model_downloaded = True
        else:
            from oxoria.ui.main_ui import MainWindow
            self.main_window = MainWindow()
            self.main_window.show()
            self.close()