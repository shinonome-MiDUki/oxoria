# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys

from PySide6.QtCore import Qt, QPointF
from PySide6.QtWidgets import (
    QWidget, QMenu, QLineEdit,
    QVBoxLayout, QWidgetAction
)

from oxoria.ui.canvas_area.canvas import MainCanvas
from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.memo_item import MemoItem
from oxoria.ui.canvas_area.group_item import ImageGroupItem
from oxoria.cmd.std_cv_cmd import CvProcessAPI as CvAPI
from oxoria.cmd.canvas_api import CanvasAPI

class CanvasCtxMenu(MainCanvas):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu_ctx)

    def menu_ctx(self, pos):
        menu = QMenu()
        selected_items = self.scene().selectedItems()
        delete_action = menu.addAction("Delete")
        delete_action.setEnabled(len(selected_items) >= 1)
        delete_action.triggered.connect(lambda: self.delete_images())
        resettrans_action = menu.addAction('Reset Transform')
        resettrans_action.triggered.connect(lambda: self.reset_transform())
        move_layer_up_action = menu.addAction('Move one layer above')
        move_layer_up_action.triggered.connect(lambda: self.move_layer(unit=1))
        move_layer_up_action.setEnabled(len(selected_items) >= 1)
        move_layer_down_action = menu.addAction('Move one layer below')
        move_layer_down_action.triggered.connect(lambda: self.move_layer(unit=-1))
        move_layer_down_action.setEnabled(len(selected_items) >= 1)
        grouping_action = menu.addAction('Group items')
        grouping_action.triggered.connect(lambda: self.group_items())
        grouping_action.setEnabled(len(selected_items) >= 2)
        ungrouping_action = menu.addAction('Ungroup items')
        ungrouping_action.triggered.connect(lambda: self.ungroup_items())
        ungrouping_action.setEnabled(
            any(isinstance(item, ImageGroupItem) for item in selected_items))
        canvas_api = CanvasAPI()
        transform_submenu = menu.addMenu('Rotate / Flip')
        transform_submenu.setEnabled(len(selected_items) >= 1)
        self.fill_submenu(transform_submenu, [
            ('Rotate right 90°', lambda: canvas_api.rotate_selected(90)),
            ('Rotate left 90°', lambda: canvas_api.rotate_selected(-90)),
            ('Rotate by angle...', lambda: canvas_api.rotate_selected_by_dialog()),
            None,
            ('Flip horizontal', lambda: canvas_api.flip_selected("horizontal")),
            ('Flip vertical', lambda: canvas_api.flip_selected("vertical"))
        ])
        align_submenu = menu.addMenu('Align')
        align_submenu.setEnabled(len(selected_items) >= 2)
        self.fill_submenu(align_submenu, [
            ('Align left', lambda: canvas_api.align_selected("left")),
            ('Align center', lambda: canvas_api.align_selected("center")),
            ('Align right', lambda: canvas_api.align_selected("right")),
            None,
            ('Align top', lambda: canvas_api.align_selected("top")),
            ('Align middle', lambda: canvas_api.align_selected("middle")),
            ('Align bottom', lambda: canvas_api.align_selected("bottom")),
            None,
            ('Distribute horizontally', lambda: canvas_api.distribute_selected("horizontal")),
            ('Distribute vertically', lambda: canvas_api.distribute_selected("vertical"))
        ])
        memo_action = menu.addAction('Add memo')
        memo_action.triggered.connect(lambda: self.add_memo_paper(self.mapToScene(pos)))
        menu.addSeparator()
        cv_submenu = menu.addMenu('OpenCV')
        selected_images = [item for item in canvas_api.get_selected() if isinstance(item, ImageItem)]
        cv_submenu.setEnabled(len(selected_images) >= 1)
        self.cv_submenu_ctx(cv_submenu)

        menu.exec_(self.mapToGlobal(pos))

    def fill_submenu(self, submenu: QMenu, entries: list):
        for entry in entries:
            if entry is None:
                submenu.addSeparator()
                continue
            label, command = entry
            submenu.addAction(label).triggered.connect(lambda checked=False, run=command: run())

    def cv_submenu_ctx(self, submenu: QMenu):
        tobw_action = submenu.addAction("To Black-White")
        tobw_action.triggered.connect(lambda: self.cv_toblackwhite())
        recovercolor_action = submenu.addAction("Recover Color")
        recovercolor_action.setEnabled(
            any(item.unprocessed_pixmap is not None for item in CanvasAPI().get_selected()
                if isinstance(item, ImageItem)))
        recovercolor_action.triggered.connect(lambda: self.cv_recovercolor())
        denoise_action = submenu.addAction("Denoise")
        denoise_action.triggered.connect(lambda: self.cv_denoise())
        custom_cv_menu = submenu.addMenu("Custom OpenCV")
        self.custom_cv_submenu_ctx(custom_cv_menu)

    def custom_cv_submenu_ctx(self, custom_cv_menu: QMenu):
        custom_cv_cmd_widget = QWidget()
        custom_cv_cmd_layout = QVBoxLayout(custom_cv_cmd_widget)
        custom_cv_cmd_input = QLineEdit()
        custom_cv_cmd_input.setPlaceholderText("cv2:")
        custom_cv_cmd_layout.addWidget(custom_cv_cmd_input)
        custom_cv_action = QWidgetAction(custom_cv_menu)
        custom_cv_action.setDefaultWidget(custom_cv_cmd_widget)
        custom_cv_menu.addAction(custom_cv_action)
        exec_custom_cv_action = custom_cv_menu.addAction("Run")
        exec_custom_cv_action.triggered.connect(lambda: CvAPI.custom_operation(cv2_cmd=custom_cv_cmd_input.text()))


    def delete_images(self):
        CanvasAPI().delete_selected()

    def reset_transform(self):
        CanvasAPI().set_to_origin()

    def group_items(self):
        CanvasAPI().group_selected()

    def ungroup_items(self):
        CanvasAPI().ungroup_selected()

    def move_layer(self, unit: int):
        selected_item = self.scene().selectedItems()
        for item in selected_item:
            current_z = item.zValue()
            item.setZValue(current_z + unit)

    def add_memo_paper(self, scene_pos: QPointF):
        memo = MemoItem(pos=scene_pos)
        # In front of everything, since it is often put on an image
        memo.setZValue(max([0, *(item.zValue() for item in self.scene().items())]))
        self.scene().addItem(memo)

    def cv_toblackwhite(self):
        CvAPI.to_blackwhite()

    def cv_recovercolor(self):
        CvAPI.recover_color()

    def cv_denoise(self):
        CvAPI.denoise_img()
    
