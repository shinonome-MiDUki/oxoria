# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys
import math
from pathlib import Path

from PySide6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QDialog,
    QGraphicsTextItem, QColorDialog
)
from PySide6.QtCore import (
    Qt, QPoint, QLineF
)
from PySide6.QtGui import (
    QPainter, QColor, QBrush, 
    QPixmap, QPen, QCursor
)

from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.history import CanvasHistory
from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.cmd.std_menu_cmd import StdMenuCmd
from oxoria.ui.resources_lib.registering_dialog import RegisterResourcesDialog
from oxoria.cmd.config_api import UseConfigData as Cfg
from oxoria.ui.ui_var import UI_Var

class MainCanvas(QGraphicsView):

    def __init__(self, parent=None):
        super().__init__(parent)


        self.main_scene = QGraphicsScene(self)
        self.main_scene.setSceneRect(-50000, -50000, 100000, 100000)
        self.setScene(self.main_scene)

        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QBrush(QColor(Cfg.editor_config().canvas_bg_color)))
        self.setAcceptDrops(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        Cfg.editor_config().canvas_height = self.size().height()
        self.centerOn(0, 0)
        self.scale(0.15, 0.15)  

        self.panning     = False
        self.pan_start   = QPoint()
        UI_Var.MAIN_CANVAS = self
        self.history = CanvasHistory(self)

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)
        if not Cfg.editor_config().is_draw_ruled_lines:
            return
        
        transform = self.transform()
        scale = transform.m11()  
        
        base_step = Cfg.editor_config().ruled_line_interval
        
        if scale > 2.0:
            step = base_step / 2
        elif scale < 0.5:
            step = base_step * 2
        else:
            step = base_step

        left = rect.left()
        top = rect.top()
        right = rect.right()
        bottom = rect.bottom()

        start_x = math.floor(left / step) * step
        start_y = math.floor(top / step) * step

        thin_pen = QPen(QColor(Cfg.editor_config().ruled_line_thin_color), Cfg.editor_config().ruled_line_thin_thickness / scale)
        thick_pen = QPen(QColor(Cfg.editor_config().ruled_line_thich_color), Cfg.editor_config().ruled_line_thick_thickness / scale)

        x = start_x
        while x < right:
            painter.setPen(thick_pen if int(x) % int(step * 5) == 0 else thin_pen)
            painter.drawLine(QLineF(x, top, x, bottom))
            x += step

        y = start_y
        while y < bottom:
            painter.setPen(thick_pen if int(y) % int(step * 5) == 0 else thin_pen)
            painter.drawLine(QLineF(left, y, right, y))
            y += step

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.panning   = True
            self.pan_start = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        elif (event.button() == Qt.MouseButton.RightButton
              and self.select_for_menu(event.position().toPoint())):
            event.accept()
        else:
            super().mousePressEvent(event)

    def select_for_menu(self, pos: QPoint) -> bool:
        """Select what is under the mouse, unless it is already part of the selection"""
        item = self.itemAt(pos)
        while item is not None and item.parentItem() is not None:
            item = item.parentItem()
        if item is None:
            return False
        if not item.isSelected():
            self.scene().clearSelection()
            item.setSelected(True)
        return True

    def mouseMoveEvent(self, event):
        if self.panning:
            delta = event.position().toPoint() - self.pan_start
            self.pan_start = event.position().toPoint()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.panning = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:
            super().wheelEvent(event)
            return
        current = self.transform().m11()
        target = current * (1.0 + Cfg.editor_config().scaling_step) ** (delta / 120)
        target = max(min(current, 0.01), min(max(current, 5.0), target))
        self.scale(target / current, target / current)
        event.accept()

    def dragEnterEvent(self, event):
        if (event.mimeData().hasUrls() or 
            event.mimeData().hasFormat("application/oxoria_resources")):
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if (event.mimeData().hasUrls() or 
            event.mimeData().hasFormat("application/oxoria_resources")):
            event.acceptProposedAction()

    def handle_file_drop(self, 
                         path: str, 
                         event = None,
                         open_from_ext: bool = False,
                         ) -> None:
        extension = Path(path).suffix.lstrip(".").lower()
        if extension == "oxoria":
            StdMenuCmd().load_canvas(path)
            return
        if extension == "oxoarchive":
            StdMenuCmd().import_archive(archive_path=path)
            return
        if extension not in ["bmp", "cur", "gif", "ico", "jfif", "jpeg",
                             "jpg", "pbm", "pgm", "png", "ppm", "svg", 
                             "svgz", "webp", "xbm", "xpm"]:
            return
        resources_api = ResourcesAPI()
        existance_status = resources_api.check_exists(img_hash=None,
                                                        img_path=path,
                                                        tolerance=0)
        img_hash = existance_status[0]
        if img_hash is None: 
            return
        if not existance_status[1]:
            img_hash = existance_status[0]
            resources_register_dialog = RegisterResourcesDialog()
            resources_register_dialog.draw_dialog(img_path=path, img_hash=img_hash)
            register_status = resources_register_dialog.exec()
            if register_status == QDialog.DialogCode.Rejected:
                return
        else:
            img_hash = existance_status[0]
            path = resources_api.pointer_to_path(img_hash)
        if event is None and not open_from_ext:
            return
        pm = QPixmap(path)
        if open_from_ext:
            cursor_glob_pos = QCursor.pos()
            scene_pos = self.mapToScene(self.mapFromGlobal(cursor_glob_pos))
        else:
            scene_pos = self.mapToScene(event.position().toPoint())
        if not pm.isNull():
            item = ImageItem(pm, scene_pos)
            item.original_path = path
            item.pointer = img_hash
            item.library_key = pm.cacheKey()
            self.scene().addItem(item)

    def dropEvent(self, event):
        event_mime = event.mimeData()
        if event_mime.hasUrls():
            for url in event_mime.urls():
                img_path = url.toLocalFile()
                self.handle_file_drop(img_path, event)
        elif event_mime.hasFormat("application/oxoria_resources"):
            img_pointer_b = event_mime.data("application/oxoria_resources")
            img_pointer = str(img_pointer_b, encoding="utf-8")
            resources_api = ResourcesAPI()
            img_path = resources_api.pointer_to_path(img_pointer)
            self.handle_file_drop(img_path, event)
        event.acceptProposedAction()

    def is_editing_text(self) -> bool:
        item = self.scene().focusItem()
        return (isinstance(item, QGraphicsTextItem) and
                item.textInteractionFlags() != Qt.TextInteractionFlag.NoTextInteraction)

    def choose_group_color(self) -> bool:
        canvas_api = CanvasAPI()
        groups = canvas_api.get_selected_groups()
        if not groups:
            return False
        color = QColorDialog.getColor(groups[0].frame_color, self, "Group frame color")
        if color.isValid():
            canvas_api.set_group_color(color)
        return True

    def keyPressEvent(self, event):
        modifiers = event.modifiers()
        if (event.key() == Qt.Key.Key_C 
            and modifiers == Qt.KeyboardModifier.NoModifier
            and not self.is_editing_text()
            and self.choose_group_color()):
            event.accept()
            return
        if event.key() == Qt.Key.Key_Delete and not self.is_editing_text():
            CanvasAPI().delete_selected()
            event.accept()
            return
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            factor = 1.0
            if event.key() == Qt.Key_Semicolon:
                factor = 1.0 + Cfg.editor_config().scaling_step
            elif event.key() == Qt.Key_Colon:
                factor = 1.0 - Cfg.editor_config().scaling_step
            self.scale(factor, factor)
            Cfg.editor_config().canvas_height = self.size().height()
        super().keyPressEvent(event)