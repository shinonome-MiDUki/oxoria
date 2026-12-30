from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit, QVBoxLayout

from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.search_api import SearchAPI
from oxoria.ui.resources_lib.tag_category_input import TagCategoryInput


class EditResourceDialog(QDialog):
    def __init__(self, pointer: str, parent=None):
        super().__init__(parent)
        self.pointer = pointer
        self.resources_api = ResourcesAPI()
        self.profile = self.resources_api.get_resources_profile()[pointer]
        self.setWindowTitle("Edit resource")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        self.name_input = QLineEdit(self.profile.get("name", ""))
        self.name_input.setPlaceholderText("Resource Name")
        layout.addWidget(self.name_input)
        self.memo_input = QLineEdit(self.profile.get("memo", ""))
        self.memo_input.setPlaceholderText("Memo")
        layout.addWidget(self.memo_input)
        self.tag_category_input = TagCategoryInput(self.profile.get("tags", []),
                                                   self.profile.get("category", ""))
        layout.addWidget(self.tag_category_input)
        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: #FF6B6B;")
        self.error_label.hide()
        layout.addWidget(self.error_label)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self) -> None:
        name = self.name_input.text().strip()
        if not name:
            self._show_error("Name cannot be empty")
            return
        if name != self.profile.get("name") and self.resources_api.unused_name(name) != name:
            self._show_error(f"{name} already exist")
            return
        old_memo = self.profile.get("memo", "")
        memo = self.memo_input.text()
        if memo != old_memo:
            SearchAPI().replace_search_base(old_memo, memo)
        self.resources_api.write_resource_profile(
            pointer=self.pointer,
            profile={"name": name,
                     "memo": memo,
                     "tags": self.tag_category_input.tags(),
                     "category": self.tag_category_input.category()},
            merge=True)
        self.accept()

    def _show_error(self, text: str) -> None:
        self.error_label.setText(text)
        self.error_label.show()
