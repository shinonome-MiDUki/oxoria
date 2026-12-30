# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys
import json
from enum import StrEnum
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget,QVBoxLayout, QHBoxLayout, QLineEdit, 
    QTreeWidget, QTreeWidgetItem,QLabel, QPushButton,
    QComboBox, QMenu, QMessageBox
)
from PySide6.QtGui import (
    QColor, QPixmap, QDrag
)
from PySide6.QtCore import (
    Qt, QMimeData, Signal
)

from oxoria.cmd.search_api import SearchAPI
from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.config_api import UseConfigData as Cfg
from oxoria.global_var import GBVar
from oxoria.branding import app_settings
from oxoria.ui.resources_lib.edit_dialog import EditResourceDialog


class SearchMode(StrEnum):
    SEMANTIC = "semantic"
    KEYWORD = "keyword"


ALL_TAGS = "All tags"


class ResourceIcon(QWidget):
    edit_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, 
                 pointer: str,
                 resource_name: str,
                 memo_text: str,
                 tags: list[str],
                 img_path: str, 
                 ) -> None:
        super().__init__()
        self.hlayout = QHBoxLayout(self)
        self.hlayout.setContentsMargins(4, 4, 4, 4)
        self.pointer = pointer
        self.resource_name = resource_name
        self.memo_text = memo_text
        self.tags = tags
        self.img_path = img_path
        self._set_icon()

    def _set_icon(self):
        self.thumbnail = QLabel()
        pixmap = QPixmap(self.img_path)
        self.thumbnail.setPixmap(pixmap.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.thumbnail.setFixedSize(48, 48)
        self.hlayout.addWidget(self.thumbnail)

        text_layout = QVBoxLayout()
        self.title_label = QLabel(self.resource_name)
        self.title_label.setStyleSheet("font-weight: bold; color: #ffffff; font-size: 12px;")
        self.title_label.setWordWrap(True)
        text_layout.addWidget(self.title_label)
        self.memo_label = QLabel(self.memo_text)
        self.memo_label.setStyleSheet("color: #ffffff; font-size: 11px;")
        self.memo_label.setWordWrap(True)
        text_layout.addWidget(self.memo_label)
        tag_list = ", ".join([f"#{t}" for t in self.tags])
        self.tag_label = QLabel(tag_list)
        self.tag_label.setStyleSheet("color: #ffffff; font-size: 10px;")
        self.tag_label.setWordWrap(True)
        text_layout.addWidget(self.tag_label)
        self.hlayout.addLayout(text_layout)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            drag = QDrag(self)
            drag_mime_data = QMimeData()
            drag_mime_data.setText(self.pointer)
            drag_mime_data.setData("application/oxoria_resources", self.pointer.encode("utf-8"))
            drag.setMimeData(drag_mime_data)
            drag.setPixmap(self.thumbnail.pixmap())
            drag.exec(Qt.CopyAction)

    def contextMenuEvent(self, event):
        menu = QMenu()
        edit_action = menu.addAction("Edit...")
        delete_action = menu.addAction("Delete from library...")
        chosen = menu.exec(event.globalPos())
        if chosen is edit_action:
            self.edit_requested.emit(self.pointer)
        elif chosen is delete_action:
            self.delete_requested.emit(self.pointer)

class SidePanel(QWidget):
    """
    上部：検索バー
    下部：ツリービュー（グループ + アイテム）
    幅は QSplitter によって制御される
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.resource_lib_dir = Path(app_settings().value("central_repo_dir")) / "resources_lib"
        self.resources_index_path = self.resource_lib_dir / "resources_profile.json"
        self.setMinimumWidth(Cfg.editor_config().sidebar_min)
        self.setMaximumWidth(Cfg.editor_config().sidebar_max)
        self._build_ui()
        self._apply_style()

    def _build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ── タイトルバー ──────────────────────
        title_bar = QWidget()
        title_bar.setObjectName("titleBar")
        title_bar.setFixedHeight(36)
        tb_layout = QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(12, 0, 8, 0)

        title_label = QLabel("My Resources")
        title_label.setObjectName("titleLabel")

        icon_btn = QPushButton("···")
        icon_btn.setObjectName("iconBtn")
        icon_btn.setFixedSize(24, 24)
        icon_btn.setToolTip("More actions")

        tb_layout.addWidget(title_label)
        tb_layout.addStretch()
        tb_layout.addWidget(icon_btn)

        # ── 検索バー ──────────────────────────
        search_frame = QWidget()
        search_frame.setObjectName("searchFrame")
        sf_layout = QVBoxLayout(search_frame)
        sf_layout.setContentsMargins(8, 6, 8, 6)
        
        self.search_mode_combo = QComboBox()
        search_modes = ["semantic", "keyword"]
        self.search_mode_combo.addItems(search_modes)
        self.search_mode_combo.setStyleSheet("color: #BBBBBB;")
        sf_layout.addWidget(self.search_mode_combo)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search My Resources")
        self.search_box.setObjectName("searchBox")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.editingFinished.connect(self._on_search_changed)
        sf_layout.addWidget(self.search_box)

        # ── フィルターボタン行 ─────────────────
        filter_frame = QWidget()
        filter_frame.setObjectName("filterFrame")
        ff_layout = QHBoxLayout(filter_frame)
        ff_layout.setContentsMargins(8, 0, 8, 4)
        ff_layout.setSpacing(4)

        self.tag_combo = QComboBox()
        self.tag_combo.setStyleSheet("color: #BBBBBB;")
        self.tag_combo.activated.connect(self._apply_filter)
        ff_layout.addWidget(self.tag_combo)
        self.found_pointers = None

        # ── ツリービュー ──────────────────────
        self.tree = QTreeWidget()
        self.tree.setObjectName("SearchTree")
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16)
        self.tree.setRootIsDecorated(True)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.reload()

        # ── 組み立て ──────────────────────────
        root_layout.addWidget(title_bar)
        root_layout.addWidget(search_frame)
        root_layout.addWidget(filter_frame)
        root_layout.addWidget(self.tree, stretch=1)

    def reload(self) -> None:
        """Read the library again, keeping the current search and tag"""
        current_tag = self.tag_combo.currentText()
        self.tag_combo.clear()
        self.tag_combo.addItem(ALL_TAGS)
        self.tag_combo.addItems(ResourcesAPI(str(self.resource_lib_dir.parent)).get_tags())
        self.tag_combo.setCurrentIndex(max(0, self.tag_combo.findText(current_tag)))
        self.tree.clear()
        self._populate_tree()
        self._apply_filter()

    def _populate_tree(self):
        with open(self.resources_index_path, "r", encoding="utf-8") as f:
            resources_data = json.load(f)

        catagories = {}
        for pointer in resources_data:
            resource = resources_data[pointer]
            img_path = str(self.resource_lib_dir / resource.get("path", ""))
            name = resource.get("name", "Unnamed Resource")
            memo = resource.get("memo", "")
            tags = resource.get("tags", [])
            category = resource.get("category") or "Uncategorized"
            if category not in catagories:
                tree_item = QTreeWidgetItem(self.tree)
                tree_item.setText(0, category)
                tree_item.setExpanded(True)
                font = tree_item.font(0)
                font.setBold(True)
                tree_item.setFont(0, font)
                tree_item.setForeground(0, QColor("#9D9D9D"))
                catagories[category] = tree_item
            if img_path == "" or not Path(img_path).exists():
                continue
            resource_icon = ResourceIcon(pointer=pointer,
                                resource_name=name, 
                                memo_text=memo, 
                                tags=tags, 
                                img_path=img_path)
            # Queued, because the library list is rebuilt while handling these
            resource_icon.edit_requested.connect(self.edit_resource, Qt.QueuedConnection)
            resource_icon.delete_requested.connect(self.delete_resource, Qt.QueuedConnection)
            tree_item_to_append = catagories[category]
            child_item = QTreeWidgetItem(tree_item_to_append)
            self.tree.setItemWidget(child_item, 0, resource_icon)
            child_item.setSizeHint(0, resource_icon.sizeHint())

    def edit_resource(self, pointer: str) -> None:
        if EditResourceDialog(pointer, self.window()).exec():
            self.reload()

    def delete_resource(self, pointer: str) -> None:
        resources_api = ResourcesAPI()
        profile = resources_api.get_resources_profile()[pointer]
        answer = QMessageBox.question(
            self.window(), "Delete from library",
            f"Delete \"{profile.get('name', '')}\" from the library?\n"
            "The image file will be moved to the recycle bin.\n"
            "Images already placed on the canvas will stay.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        if not resources_api.delete_resource(pointer):
            QMessageBox.warning(self.window(), "Delete from library",
                                "The image file could not be moved to the recycle bin.")
            return
        SearchAPI().remove_search_base(profile.get("memo", ""))
        self.reload()

    def _apply_filter(self, _index: int = 0) -> None:
        """Show the items that match both the search and the chosen tag"""
        tag = self.tag_combo.currentText() if self.tag_combo.currentIndex() > 0 else None
        for i in range(self.tree.topLevelItemCount()):
            catagory_item = self.tree.topLevelItem(i)
            has_match = False
            for j in range(catagory_item.childCount()):
                child_item = catagory_item.child(j)
                resource_icon = self.tree.itemWidget(child_item, 0)
                is_match = ((self.found_pointers is None or resource_icon.pointer in self.found_pointers)
                            and (tag is None or tag in resource_icon.tags))
                child_item.setHidden(not is_match)
                has_match = has_match or is_match
            catagory_item.setHidden(not has_match)

    def _on_search_changed(self):
        kw = self.search_box.text().strip()
        self.found_pointers = None
        if kw == "":
            self._apply_filter()
            return
        search_api = SearchAPI()
        search_mode = self.search_mode_combo.currentText()
        if search_mode == SearchMode.KEYWORD:
            kw = kw[1:]
            suitable_pointer_list = search_api.distance_search_kw(kw=self.search_box.text(),
                                                                return_num=Cfg.app_config().distance_search_length,
                                                                cutoff=Cfg.app_config().distance_search_cutoff)
            if suitable_pointer_list and suitable_pointer_list[0] is not None:
                self.found_pointers = suitable_pointer_list[:1]
        elif search_mode == SearchMode.SEMANTIC:
            suitable_pointer_list = search_api.semantic_search_kw_to_pointer(kw=self.search_box.text(),
                                                                             return_num=Cfg.app_config().semantic_search_length,
                                                                             cutoff=Cfg.app_config().semantic_search_cutoff)
            self.found_pointers = suitable_pointer_list
        self._apply_filter()

    def _on_item_clicked(self, item, column):
        pass  

    def _apply_style(self):
        style_sheet_file = Path(GBVar.DATA_DIR).resolve() / "config/style_sheet/sidepanel_style_sheet.txt"
        if style_sheet_file.exists():
            with open(style_sheet_file, "r", encoding="utf-8") as f:
                style_sheet = f.read()
        else:
            style_sheet = """
                SidePanel {
                    background: #252526;
                }
                QWidget#titleBar {
                    background: #252526;
                    border-bottom: 1px solid #3C3C3C;
                }
                QLabel#titleLabel {
                    color: #BBBBBB;
                    font-size: 11px;
                    font-weight: bold;
                    letter-spacing: 1px;
                }
                QPushButton#iconBtn {
                    background: transparent;
                    color: #BBBBBB;
                    border: none;
                    font-size: 16px;
                    border-radius: 3px;
                }
                QPushButton#iconBtn:hover {
                    background: #3A3A3A;
                }
                QWidget#searchFrame {
                    background: #252526;
                }
                QLineEdit#searchBox {
                    background: #3C3C3C;
                    color: #D4D4D4;
                    border: 1px solid #3C3C3C;
                    border-radius: 4px;
                    padding: 4px 8px;
                    font-size: 12px;
                }
                QLineEdit#searchBox:focus {
                    border: 1px solid #007ACC;
                }
                QWidget#filterFrame {
                    background: #252526;
                }
                QTreeWidget#SearchTree {
                    color: #CCCCCC;
                    border: none;
                    font-size: 12px;
                    outline: none;
                }
                QTreeWidget#SearchTree::item {
                    padding: 3px 0;
                }
                QTreeWidget#SearchTree::item:hover {
                    background: #2A2D2E;
                }
                QTreeWidget#SearchTree::item:selected {
                    background: #094771;
                }
                QScrollBar:vertical {
                    background: #252526;
                    width: 8px;
                }
                QScrollBar::handle:vertical {
                    background: #424242;
                    border-radius: 4px;
                }
            """
        self.setStyleSheet(style_sheet)