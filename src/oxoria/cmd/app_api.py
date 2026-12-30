# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys
import json
import psutil
import subprocess
from pathlib import Path

from oxoria.global_var import GBVar
from oxoria.branding import CAPTURE_MONITOR_TITLE
from oxoria.ui.ui_var import UI_Var
from oxoria.ui.ux_widgets.about_dialog import AboutDialog
from oxoria.ui.ux_widgets.settings_dialog import SettingsDialog
from oxoria.ui.ux_widgets.console_output import OxoriaConsole

class AppAPI:
    def __init__(self):
        pass

    def run_capture_monitor(self) -> None:
        tasktray_script = Path(__file__).resolve().parents[1] / "ui/tasktray/tasktray_ui.py"
        for proc in psutil.process_iter(["cmdline"]):
            cmdl = proc.info["cmdline"]
            # The process title replaces the command line on macOS and Linux, but not on Windows
            if cmdl and (cmdl[0] == CAPTURE_MONITOR_TITLE or str(tasktray_script) in cmdl[1:]):
                return None
        subprocess.Popen([sys.executable, str(tasktray_script)], start_new_session=True)

    def open_new_window(self) -> None:
        app_root_dir = Path(__file__).resolve().parents[1]
        entry_script = app_root_dir / "__main__.py"
        if not entry_script.exists():
            print("Entry script not found")
            return  
        subprocess.Popen([sys.executable, str(entry_script)], start_new_session=True)

    def open_settings(self) -> None:
        settings_dialog = SettingsDialog()
        settings_dialog.draw_dialog()
        settings_dialog.exec()

    def open_about(self) -> None:
        AboutDialog(UI_Var.MAIN_WINDOW).exec()

    def quit_app(self) -> None:
        main_app = GBVar.MAIN_APP
        if main_app is not None:
            main_app.quit()

    def get_command_stack(self,
                          output_length: int = -1
                          ) -> list[str]:
        command_stack = GBVar.COMMAND_STACK
        if not command_stack:
             return []
        output_length = len(command_stack) if output_length == -1 or output_length > len(command_stack) else output_length
        return command_stack[-1 * output_length]
    

    def mycommand(self,
                  cmd: str,
                  shortcut_alphabet: str
                  ) -> None:
        data_dir = GBVar.DATA_DIR
        app_config_file = Path(data_dir).resolve() / "config/app_config.json"
        with open(app_config_file, "r", encoding="utf-8") as f:
            app_config = json.load(f)
        if "mycommand" not in app_config:
            app_config["mycommand"] = {}
        app_config["mycommand"][shortcut_alphabet] = cmd
        with open(app_config_file, "w", encoding="utf-8") as f:
            json.dump(app_config, f, ensure_ascii=False, indent=2)

    def get_mycommand(self,
                      shortcut_alphabet: str
                      ) -> str:
        data_dir = GBVar.DATA_DIR
        app_config_file = Path(data_dir).resolve() / "config/app_config.json"
        with open(app_config_file, "r", encoding="utf-8") as f:
            app_config = json.load(f)
        if "mycommand" not in app_config:
            return ""
        return app_config["mycommand"].get(shortcut_alphabet, "")
    
    def get_data_dir(self) -> str:
        data_dir = GBVar.DATA_DIR
        return data_dir
    
    def get_app_folder_dir(self) -> str:
        app_folder_dir = Path(GBVar.DATA_DIR).resolve()
        return str(app_folder_dir)
    
    def get_gbvar(self) -> GBVar:
        return GBVar

    def make_menu_item(self, 
                       new_items: dict
                       ) -> None:
        with open(Path(GBVar.DATA_DIR).resolve() / "config/editor_config.json", "r", encoding="utf-8") as f:
            editor_config = json.load(f)
        menu_config = editor_config.get("menu_bar", {})
        for k1, v1 in new_items.items():
            if k1 not in menu_config:
                menu_config[k1] = {}
            for k2, v2 in v1.items():
                menu_config[k1][k2] = v2
        editor_config["menu_bar"] = menu_config
        with open(Path(GBVar.DATA_DIR).resolve() / "config/editor_config.json", "w", encoding="utf-8") as f:
            json.dump(editor_config, f, ensure_ascii=False, indent=3)

    
    def oxoprint(self,
                 msg: str
                 ) -> None:
        OxoriaConsole.write_console(msg)

    