from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsItemGroup, QStyle
)
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPen

from oxoria.ui.canvas_area.resize_handle import ResizeHandle
from oxoria.cmd.config_api import UseConfigData as Cfg

class ImageGroupItem(QGraphicsItemGroup):

    def __init__(self):
        super().__init__()
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
        )
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.frame_color = QColor(Cfg.editor_config().group_frame_color)

    def set_frame_color(self, color: QColor) -> None:
        self.frame_color = QColor(color)
        self.update()

    def members(self) -> list[QGraphicsItem]:
        return sorted(self.childItems(), key=lambda item: item.zValue())

    def add_member(self, item: QGraphicsItem) -> None:
        item.setSelected(False)
        if item.scene() is not None:
            item.scene().selectedItems()
        item.clearFocus()
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable, False)
        self._set_handles_visible(item, False)
        self.prepareGeometryChange()
        self.addToGroup(item)

    def release_member(self, item: QGraphicsItem) -> None:
        self.prepareGeometryChange()
        self.removeFromGroup(item)
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable, True)

    def dissolve(self) -> list[QGraphicsItem]:
        members = self.members()
        was_selected = self.isSelected()
        if members:
            offset = self.zValue() - members[-1].zValue()
            for item in members:
                self.release_member(item)
                item.setZValue(item.zValue() + offset)
                item.setSelected(was_selected)
        self.scene().removeItem(self)
        return members

    def _set_handles_visible(self, item: QGraphicsItem, visible: bool) -> None:
        for child in item.childItems():
            if isinstance(child, ResizeHandle):
                child.is_activated = False
                child.setVisible(visible)

    def boundingRect(self) -> QRectF:
        rect = QRectF()
        for item in self.childItems():
            rect = rect.united(item.mapRectToParent(item.boundingRect()))
        padding = Cfg.editor_config().group_frame_padding
        return rect.adjusted(-padding, -padding, padding, padding)

    def paint(self, painter, option, widget=None):
        thickness = Cfg.editor_config().group_frame_thickness
        if option.state & QStyle.StateFlag.State_Selected:
            thickness *= 2
        painter.setPen(QPen(self.frame_color, thickness, Qt.PenStyle.SolidLine))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        half = thickness / 2
        painter.drawRect(self.boundingRect().adjusted(half, half, -half, -half))
