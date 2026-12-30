# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys
import argparse
from pathlib import Path

from dotenv import load_dotenv
from PySide6.QtWidgets import QApplication, QSplashScreen
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QIcon
import setproctitle

from oxoria.ui.main_ui import MainWindow
from oxoria.ui.initial.initialise_ui import InitUI
from oxoria.cmd.search_api import SearchAPI
from oxoria.cmd.app_api import AppAPI
from oxoria.global_var import GBVar
from oxoria.branding import APP_ID, APP_NAME, app_settings

def check_first_run() -> bool:
    settings = app_settings()
    # settings.setValue("first_run", "true")
    if settings.value("first_run", "true") == "true" or not settings.value("central_repo_dir", ""):
        settings.setValue("first_run", "false")
        return True
    return False

def run_program():
    load_dotenv()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationName(APP_ID)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "_resources/assets/icon.png")))

    splash_img_path = Path(__file__).resolve().parent / "_resources/assets/initial_image.jpg"
    splash = QSplashScreen(QPixmap(str(splash_img_path)))
    splash.show()
    splash.showMessage("Loading...", Qt.AlignBottom | Qt.AlignCenter, Qt.black)
    
    search_api = SearchAPI()
    setproctitle.setproctitle(APP_NAME)
    if check_first_run():
        win = InitUI()
    else:
        if app_settings().value("use_capture_monitor", "true") == "true":
            app_api = AppAPI()
            app_api.run_capture_monitor()
        win = MainWindow()
    win.show()
    GBVar.MAIN_APP = app  
    splash.finish(win)  
    sys.exit(app.exec())

def main():
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("-r", "--reset", action="store_true", help=f"reset {APP_NAME}")
    parser.add_argument("-d", "--delete", action="store_true", help="delete repository")
    args = parser.parse_args()

    if args.reset:
        settings = app_settings()
        if settings.value("first_run", "true") == "true":
            return
        settings.setValue("first_run", "true")
        if args.delete:
            central_repo_dir = settings.value("central_repo_dir", "")
            if not central_repo_dir:
                print("central_repo_dir not set")
                return
            print(f"Are you sure that you want to permanantly delete {central_repo_dir} ?")
            confirmation = str(input("Yes/[No] : "))
            if confirmation not in ["Yes", "YES"]:
                return
            import shutil
            shutil.rmtree(central_repo_dir)
        return
    run_program()


if __name__ == "__main__":
    main()