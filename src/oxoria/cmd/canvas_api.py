# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
from pathlib import Path

from PySide6.QtGui import QPixmap, QColor, QTransform
from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtWidgets import QInputDialog

from oxoria.ui.ui_var import UI_Var
from oxoria.global_var import GBVar
from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.group_item import ImageGroupItem
from oxoria.ui.canvas_area.memo_item import MemoItem

class CanvasAPI:
    def __init__(self):
        pass

    def make_oxoria_file(self) -> dict:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        save_dict = {}
        scene = main_canvas.scene()
        item_list = scene.items()
        for graphics_item in item_list:
            if not isinstance(graphics_item, ImageItem):
                continue
            pointer = graphics_item.pointer
            size_h = graphics_item.img_h
            size_w = graphics_item.img_w
            pos_x = graphics_item.scenePos().x()
            pos_y = graphics_item.scenePos().y()
            save_dict[pointer] = {
                "size_h" : size_h,
                "size_w" : size_w,
                "pos_x" : pos_x,
                "pos_y" : pos_y
            }
        return save_dict

        
    def open_resource_on_canvas(self,
                                img_path: str | Path
                                ) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        main_canvas.handle_file_drop(path=str(img_path),
                                     event=None,
                                     open_from_ext=True)
        
    def clear_canvas(self) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        for graphics_item in main_canvas.scene().items():
            if graphics_item.parentItem() is None:
                main_canvas.scene().removeItem(graphics_item)
        GBVar.OPENED_FILE = None
        GBVar.LOADED_FILE = None
        main_canvas.history.reset()

    def wrap_canvas(self,
                    archive_path: str | Path
                    ) -> None:
        from oxoria.cmd.archive_api import ArchiveAPI
        if UI_Var.MAIN_CANVAS is None:
            return
        ArchiveAPI().export_archive(archive_path, old_layout=self.make_oxoria_file())

    def delete_item(self,
                    items_to_delete: list[ImageItem]
                    ) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        for item in items_to_delete:
            group = item.group()
            if isinstance(group, ImageGroupItem):
                group.release_member(item)
                if len(group.members()) < 2:
                    group.dissolve()
            main_canvas.scene().removeItem(item)
        
    def get_selected(self) -> list[ImageItem]:
        main_canvas = UI_Var.MAIN_CANVAS
        selected_items = []
        for item in main_canvas.scene().selectedItems():
            if isinstance(item, ImageGroupItem):
                selected_items.extend(item.members())
            else:
                selected_items.append(item)
        return selected_items
    
    def group_selected(self) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        scene = main_canvas.scene()
        selected_items = scene.selectedItems()
        if len(selected_items) < 2:
            return
        ordered_items = [item for item in scene.items(Qt.SortOrder.AscendingOrder)
                         if item in selected_items]
        members = []
        frame_color = None
        for item in ordered_items:
            if isinstance(item, ImageGroupItem):
                frame_color = item.frame_color
                members.extend(item.dissolve())
            else:
                members.append(item)
        group = ImageGroupItem()
        if frame_color is not None:
            group.set_frame_color(frame_color)
        scene.addItem(group)
        group.setZValue(max(item.zValue() for item in members))
        for item in members:
            group.add_member(item)
        group.setSelected(True)

    def ungroup_selected(self) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return
        for item in main_canvas.scene().selectedItems():
            if isinstance(item, ImageGroupItem):
                item.dissolve()

    def get_selected_groups(self) -> list[ImageGroupItem]:
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None: 
            return []
        return [item for item in main_canvas.scene().selectedItems()
                if isinstance(item, ImageGroupItem)]

    def set_group_color(self, color: QColor | str) -> None:
        for group in self.get_selected_groups():
            group.set_frame_color(QColor(color))

    def is_anything_selected(self) -> bool:
        return True if self.get_selected() else False
    
    def set_to_origin(self) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        main_canvas.resetTransform()
        main_canvas.centerOn(0, 0)
        main_canvas.scale(0.15, 0.15) 
    
    def set_pixmap(self,
                   pixmap: QPixmap,
                   image_item: ImageItem
                   ) -> None:
        """Replace the image, for example with a processed one. It is shown at the same scale as before"""
        if image_item.unprocessed_pixmap is None:
            image_item.unprocessed_pixmap = image_item.base_pixmap
        self._replace_base(image_item, pixmap)

    def restore_unprocessed(self) -> None:
        """Bring the selected images back to what they were before processing"""
        for item in self.get_selected():
            if isinstance(item, ImageItem) and item.unprocessed_pixmap is not None:
                self._replace_base(item, item.unprocessed_pixmap)
                item.unprocessed_pixmap = None

    @staticmethod
    def _replace_base(item: ImageItem, pixmap: QPixmap) -> None:
        size = item.pixmap().size()
        if pixmap.size() != item.base_pixmap.size():
            scale = size.width() / item.base_pixmap.width()
            size = QSize(max(1, round(pixmap.width() * scale)), max(1, round(pixmap.height() * scale)))
        if item.group() is not None:
            item.group().prepareGeometryChange()
        item.base_pixmap = pixmap
        item.show_pixmap(pixmap.scaled(size,
                                       Qt.AspectRatioMode.IgnoreAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation))

    def undo(self) -> None:
        if UI_Var.MAIN_CANVAS is not None:
            UI_Var.MAIN_CANVAS.history.undo()

    def redo(self) -> None:
        if UI_Var.MAIN_CANVAS is not None:
            UI_Var.MAIN_CANVAS.history.redo()

    def delete_selected(self) -> None:
        for item in self._selected_units():
            UI_Var.MAIN_CANVAS.scene().removeItem(item)

    def _selected_units(self) -> list:
        """Selected items, with a group counted as one"""
        main_canvas = UI_Var.MAIN_CANVAS
        if main_canvas is None:
            return []
        return [item for item in main_canvas.scene().selectedItems()
                if isinstance(item, (ImageItem, MemoItem, ImageGroupItem))]

    @staticmethod
    def _parts(unit) -> list:
        return unit.members() if isinstance(unit, ImageGroupItem) else [unit]

    def _unit_rect(self, unit) -> QRectF:
        rect = QRectF()
        for item in self._parts(unit):
            rect = rect.united(item.sceneBoundingRect())
        return rect

    @staticmethod
    def _center_of(item) -> QPointF:
        return item.mapToScene(item.boundingRect().center())

    def _move_center(self, item, target: QPointF) -> None:
        item.setPos(item.pos() + target - self._center_of(item))

    def rotate_selected(self, angle: float) -> None:
        """Rotate clockwise by the given degrees. A group turns as one."""
        turn = QTransform().rotate(angle)
        for unit in self._selected_units():
            pivot = self._unit_rect(unit).center()
            unit.prepareGeometryChange()
            for item in self._parts(unit):
                target = pivot + turn.map(self._center_of(item) - pivot)
                item.setRotation((item.rotation() + angle + 180) % 360 - 180)
                self._move_center(item, target)

    def rotate_selected_by_dialog(self) -> None:
        if not self._selected_units():
            return
        angle, accepted = QInputDialog.getDouble(
            UI_Var.MAIN_WINDOW, "Rotate", "Degrees (clockwise, minus for counterclockwise)",
            0, -360, 360, 1)
        if accepted:
            self.rotate_selected(angle)

    def flip_selected(self, direction: str = "horizontal") -> None:
        """Mirror images. A group is mirrored as one. Memos keep their text readable."""
        sx, sy = (-1, 1) if direction == "horizontal" else (1, -1)
        mirror = QTransform().scale(sx, sy)
        for unit in self._selected_units():
            pivot = self._unit_rect(unit).center()
            unit.prepareGeometryChange()
            for item in self._parts(unit):
                target = pivot + mirror.map(self._center_of(item) - pivot)
                if isinstance(item, ImageItem):
                    item.base_pixmap = item.base_pixmap.transformed(mirror)
                    if item.unprocessed_pixmap is not None:
                        item.unprocessed_pixmap = item.unprocessed_pixmap.transformed(mirror)
                    item.show_pixmap(item.pixmap().transformed(mirror))
                    item.setRotation(-item.rotation())
                self._move_center(item, target)

    def align_selected(self, edge: str) -> None:
        """Line up with the outermost item. edge: left, center, right, top, middle, bottom"""
        units = [(unit, self._unit_rect(unit)) for unit in self._selected_units()]
        if len(units) < 2:
            return
        area = QRectF()
        for _, rect in units:
            area = area.united(rect)
        for unit, rect in units:
            match edge:
                case "left":
                    unit.moveBy(area.left() - rect.left(), 0)
                case "center":
                    unit.moveBy(area.center().x() - rect.center().x(), 0)
                case "right":
                    unit.moveBy(area.right() - rect.right(), 0)
                case "top":
                    unit.moveBy(0, area.top() - rect.top())
                case "middle":
                    unit.moveBy(0, area.center().y() - rect.center().y())
                case "bottom":
                    unit.moveBy(0, area.bottom() - rect.bottom())

    def distribute_selected(self, direction: str = "horizontal") -> None:
        """Make the gaps between items equal, keeping the outermost two in place"""
        units = [(unit, self._unit_rect(unit)) for unit in self._selected_units()]
        if len(units) < 3:
            return
        if direction == "horizontal":
            spans = [(unit, rect.left(), rect.width()) for unit, rect in units]
        else:
            spans = [(unit, rect.top(), rect.height()) for unit, rect in units]
        spans.sort(key=lambda span: span[1] + span[2] / 2)
        start = spans[0][1]
        end = spans[-1][1] + spans[-1][2]
        gap = (end - start - sum(size for _, _, size in spans)) / (len(spans) - 1)
        position = start
        for unit, current, size in spans:
            delta = position - current
            unit.moveBy(*((delta, 0) if direction == "horizontal" else (0, delta)))
            position += size + gap
