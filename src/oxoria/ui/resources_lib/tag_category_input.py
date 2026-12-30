import re

from PySide6.QtWidgets import QComboBox, QLineEdit, QVBoxLayout, QWidget

from oxoria.cmd.resources_api import ResourcesAPI


class TagCategoryInput(QWidget):
    """Tag and category fields shared by the registering and editing dialogs"""

    def __init__(self, tags: list[str] | None = None, category: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.tags_input = QLineEdit(", ".join(tags or []))
        self.tags_input.setPlaceholderText("Tags (separate with commas)")
        layout.addWidget(self.tags_input)
        self.category_input = QComboBox()
        self.category_input.setEditable(True)
        self.category_input.addItems(ResourcesAPI().get_categories())
        self.category_input.setCurrentText(category)
        self.category_input.lineEdit().setPlaceholderText("Category")
        layout.addWidget(self.category_input)

    def tags(self) -> list[str]:
        words = [word.strip().lstrip("#＃") for word in re.split(r"[,、，]", self.tags_input.text())]
        return list(dict.fromkeys(word for word in words if word))

    def category(self) -> str:
        return self.category_input.currentText().strip()
