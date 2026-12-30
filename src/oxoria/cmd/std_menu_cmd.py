# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from oxoria.ui.ux_widgets.console_output import OxoriaConsole
from oxoria.ui.ui_var import UI_Var
from oxoria.global_var import GBVar
from oxoria.branding import manual_url
from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.app_api import AppAPI
from oxoria.cmd.io_api import IoAPI
from oxoria.cmd.package_api import PackageAPI
from oxoria.cmd.archive_api import ArchiveAPI, ArchiveError


class StdMenuCmd:
    def __init__(self):
        self.canvas_api = CanvasAPI()
        self.resource_api = ResourcesAPI()
        self.app_api = AppAPI()

    def confirm_discard(self) -> bool:
        """Ask about unsaved changes. False means that the canvas has to stay as it is"""
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None or not main_canvas.history.is_modified():
            return True
        opened_file = GBVar.OPENED_FILE or GBVar.LOADED_FILE
        dialog = QMessageBox(UI_Var.MAIN_WINDOW)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle("Unsaved changes")
        dialog.setText(f"Save the changes to {Path(opened_file).name if opened_file else 'this canvas'}?")
        dialog.setInformativeText("Changes that are not saved will be lost.")
        save_btn = dialog.addButton("Save", QMessageBox.ButtonRole.AcceptRole)
        discard_btn = dialog.addButton("Don't save", QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = dialog.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        dialog.setDefaultButton(save_btn)
        dialog.setEscapeButton(cancel_btn)
        dialog.exec()
        if dialog.clickedButton() is save_btn:
            return self.save_file()
        return dialog.clickedButton() is discard_btn

    def _save_to(self, path: str) -> bool:
        try:
            IoAPI.save_oxoria_file(saving_path=path)
        except OSError:
            QMessageBox.warning(UI_Var.MAIN_WINDOW, "Save",
                                f"The canvas could not be saved to:\n{path}")
            return False
        GBVar.OPENED_FILE = path
        return True

    def save_as(self) -> bool:
        """False if nothing was saved"""
        main_window = UI_Var.MAIN_WINDOW
        if main_window is None:
            return False
        saving_file, _ = QFileDialog.getSaveFileName(
            main_window,
            caption="Save file as ...",
            filter="Canvas (*.oxoria)")
        if not saving_file:
            return False
        return self._save_to(str(Path(saving_file).with_suffix(".oxoria")))

    def save_file(self) -> bool:
        """False if nothing was saved"""
        opened_file = GBVar.OPENED_FILE or GBVar.LOADED_FILE
        if opened_file is None:
            return self.save_as()
        return self._save_to(opened_file)

    def open_resource(self) -> None:
        main_window = UI_Var.MAIN_WINDOW
        if main_window is None:
            return
        img_path, _ = QFileDialog.getOpenFileName(
            main_window,
            caption="Open file",
            filter="All files (*)")
        self.canvas_api.open_resource_on_canvas(img_path=img_path)

    def new_canvas(self) -> None:
        if self.confirm_discard():
            self.canvas_api.clear_canvas()

    def open_oxoria_file(self) -> None:
        main_window = UI_Var.MAIN_WINDOW
        if main_window is None:
            return
        oxoria_file_path, _ = QFileDialog.getOpenFileName(
            main_window,
            caption="Open file",
            filter="Canvas (*.oxoria)")
        if oxoria_file_path:
            self.load_canvas(oxoria_file_path)

    def load_canvas(self, path: str) -> None:
        """Replace the canvas with a saved one"""
        if not self.confirm_discard():
            return
        try:
            IoAPI.open_oxoria_file(opening_path=path)
        except (OSError, ValueError):
            QMessageBox.warning(UI_Var.MAIN_WINDOW, "Open file",
                                f"This file could not be opened. It may be damaged:\n{path}")

    def export_canvas(self) -> None:
        main_window = UI_Var.MAIN_WINDOW
        if main_window is None:
            return
        archive_file_path, _ = QFileDialog.getSaveFileName(
            main_window,
            caption="Save canvas archive as ...",
            filter="Canvas archive (*.oxoarchive)")
        if archive_file_path:
            archive_file_path = Path(archive_file_path).with_suffix(".oxoarchive")
            self.canvas_api.wrap_canvas(archive_file_path)

    def import_archive(self, archive_path: str | None = None) -> None:
        main_window = UI_Var.MAIN_WINDOW
        if main_window is None:
            return
        if archive_path is None:
            archive_path, _ = QFileDialog.getOpenFileName(
                main_window,
                caption="Import canvas archive",
                filter="Canvas archive (*.oxoarchive)")
        if not archive_path:
            return
        try:
            ArchiveAPI().import_archive(archive_path)
        except ArchiveError as e:
            QMessageBox.warning(main_window, "Import canvas archive", str(e))

    def new_window(self) -> None:
        self.app_api.open_new_window()

    def quit_app(self) -> None:
        # Closing the main window asks about unsaved changes
        self.app_api.quit_app()

    def force_quit_app(self) -> None:
        if UI_Var.MAIN_CANVAS is not None:
            UI_Var.MAIN_CANVAS.history.mark_saved()
        self.app_api.quit_app()

    def open_manual(self) -> None:
        QDesktopServices.openUrl(manual_url())

    def open_api_ref(self) -> None:
        api_ref_path = Path(__file__).resolve().parents[1] / "_resources/docs/api_reference.html"
        api_ref_path = str(api_ref_path)
        QDesktopServices.openUrl(QUrl.fromLocalFile(api_ref_path))

    def open_settings(self) -> None:
        self.app_api.open_settings()

    def open_about(self) -> None:
        self.app_api.open_about()

    def install_plugin(self) -> None:
        PackageAPI().install_from_browser()

    def test(self) -> None:
        OxoriaConsole.write_console("Test command executed")
