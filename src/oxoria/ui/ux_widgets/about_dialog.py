from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from oxoria.branding import APP_NAME, ORIGINAL_URL, PROJECT_URL, VERSION, licenses_dir


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About")
        self.setStyleSheet("QDialog, QLabel { background: #1E1E1E; color: #E0E0E0; }"
                           "QPushButton { background: #333333; color: #E0E0E0; padding: 6px 14px; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(12)

        title = QLabel(f"{APP_NAME} {VERSION}")
        title.setStyleSheet("font-size: 22px;")
        layout.addWidget(title)

        text = QLabel(
            f'An unofficial modified version of <a style="color:#6FB1F0" href="{ORIGINAL_URL}">OXORIA</a>'
            " by shinonome-MiDUki.<br>It is not made or supported by the author of OXORIA.<br><br>"
            f'<a style="color:#6FB1F0" href="{PROJECT_URL}">Source code</a>'
            " · Licensed under the Apache License 2.0.<br>"
            "Uses Qt and PySide6 under the GNU LGPL version 3."
        )
        text.setTextFormat(Qt.TextFormat.RichText)
        text.setOpenExternalLinks(True)
        layout.addWidget(text)

        buttons = QHBoxLayout()
        buttons.addStretch()
        licenses_btn = QPushButton("Open license files")
        licenses_btn.clicked.connect(self.open_licenses)
        buttons.addWidget(licenses_btn)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

    def open_licenses(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(licenses_dir())))
