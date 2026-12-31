import sys
from PySide6.QtWidgets import QGraphicsTextItem, QGraphicsScene, QGraphicsView, QApplication
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QFont, QPen, QPainterPath
from oxoria.cmd.config_api import UseConfigData as Cfg
from oxoria.ui.canvas_area.resize_handle import ResizeHandle

class MemoItem(QGraphicsTextItem):
    def __init__(self, pos: QPointF = QPointF(0, 0), size: int = 1200):
        super().__init__()
        self.setPos(pos)
        self.width = size
        self.min_height = size
        self.height = size

        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)

        font = QFont(Cfg.editor_config().memo_text_font, Cfg.editor_config().memo_text_font_size)
        self.setFont(font)
        self.setDefaultTextColor(QColor(Cfg.editor_config().memo_text_color)) 
        self.setPlainText("Memo ...")

        self.margin = Cfg.editor_config().memo_text_margin
        self.setTextWidth(self.width - (self.margin * 2))

        self.setFlags(
            self.GraphicsItemFlag.ItemIsMovable |
            self.GraphicsItemFlag.ItemIsSelectable |
            self.GraphicsItemFlag.ItemSendsGeometryChanges |
            self.GraphicsItemFlag.ItemIsFocusable
        )
        self.setCursor(Qt.CursorShape.SizeAllCursor)

        self.handles = {
            "TL": ResizeHandle("TL", self),
            "TR": ResizeHandle("TR", self),
            "BL": ResizeHandle("BL", self),
            "BR": ResizeHandle("BR", self),
        }
        self.document().documentLayout().documentSizeChanged.connect(self._update_height)
        self._update_height()
        self._place_handles()

    def boundingRect(self):
        return QRectF(0, 0, self.width, self.height)

    def shape(self):
        path = QPainterPath()
        path.addRect(self.boundingRect())
        return path

    def contains(self, point):
        return self.boundingRect().contains(point)

    def _update_height(self, *_):
        height = max(self.min_height, self.document().size().height())
        if height != self.height:
            self.prepareGeometryChange()
            self.height = height
            if self.group() is not None:
                self.group().prepareGeometryChange()
        self._place_handles()

    def _place_handles(self):
        if not hasattr(self, "handles"):
            return
        self.handles["TL"].setPos(0, 0)
        self.handles["TR"].setPos(self.width, 0)
        self.handles["BL"].setPos(0, self.height)
        self.handles["BR"].setPos(self.width, self.height)

    def resize_by_handle(self, corner, scene_pos):
        item_pos = self.mapFromScene(scene_pos)
        min_size = Cfg.editor_config().min_item_size
        old_width = self.width
        old_height = self.height

        new_width = item_pos.x() if "R" in corner else old_width - item_pos.x()
        new_height = item_pos.y() if "B" in corner else old_height - item_pos.y()

        self.prepareGeometryChange()
        self.width = max(min_size, new_width)
        self.min_height = max(min_size, new_height)
        self.setTextWidth(self.width - (self.margin * 2))
        self._update_height()

        delta = QPointF(old_width - self.width if "L" in corner else 0,
                        old_height - self.height if "T" in corner else 0)
        self.setPos(self.pos() + self.mapToParent(delta) - self.mapToParent(QPointF(0, 0)))

    def paint(self, painter, option, widget):
        painter.setBrush(QColor(Cfg.editor_config().memo_paper_color))
        
        rect = self.boundingRect()
        painter.drawRect(rect)

        super().paint(painter, option, widget)


    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
            self.setFocus() 
            super().mouseDoubleClickEvent(event)

    def focusInEvent(self, event):
        for handle in self.handles.values():
            handle.setVisible(True)
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        if not any(handle.is_activated for handle in self.handles.values()):
            for handle in self.handles.values():
                handle.setVisible(False)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setFlag(self.GraphicsItemFlag.ItemIsFocusable, True)
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        super().focusOutEvent(event)