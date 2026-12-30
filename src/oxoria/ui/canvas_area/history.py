from PySide6.QtCore import QObject, QTimer, Qt, QPointF
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.group_item import ImageGroupItem
from oxoria.ui.canvas_area.memo_item import MemoItem

TRACKED = (ImageItem, MemoItem, ImageGroupItem)


class ItemState:
    """What one canvas item looked like at a point in time."""

    def __init__(self, item):
        self.item = item
        group = item.group()
        self.group = group if isinstance(group, ImageGroupItem) else None
        self.pos = QPointF(item.scenePos())
        self.rotation = item.rotation()
        self.z = item.zValue()
        self.content = ()
        # A group has no position of its own: it follows its members
        place = ()
        if isinstance(item, ImageItem):
            self.base_pixmap = item.base_pixmap
            self.pixmap = item.pixmap()
            self.unprocessed_pixmap = item.unprocessed_pixmap
            self.content = (self.base_pixmap.cacheKey(), self.pixmap.cacheKey())
        elif isinstance(item, MemoItem):
            self.text = item.toPlainText()
            self.content = (self.text,)
        elif isinstance(item, ImageGroupItem):
            self.color = item.frame_color.name()
            self.content = (self.color,)
        if not isinstance(item, ImageGroupItem):
            place = (round(self.pos.x(), 1), round(self.pos.y(), 1), round(self.rotation, 2))
        self.key = (id(item), id(self.group), place, self.z, self.content)

    def apply(self) -> None:
        item = self.item
        item.setPos(self.pos)
        item.setRotation(self.rotation)
        item.setZValue(self.z)
        if isinstance(item, ImageItem):
            item.base_pixmap = self.base_pixmap
            item.unprocessed_pixmap = self.unprocessed_pixmap
            item.show_pixmap(self.pixmap)
        elif isinstance(item, MemoItem) and item.toPlainText() != self.text:
            item.setPlainText(self.text)


class CanvasHistory(QObject):
    """Undo / redo for the canvas.

    The scene is compared with its last known state shortly after it changes,
    so edits made from menus, the console and plugins are all recorded.
    """

    LIMIT = 100

    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        self.undo_stack = []
        self.redo_stack = []
        self.current = self._capture()
        self.saved = self.current
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        self.timer.timeout.connect(self._commit_when_idle)
        self.canvas.scene().changed.connect(self._on_scene_changed)

    def _on_scene_changed(self, _region=None) -> None:
        self.timer.start()

    def _commit_when_idle(self) -> None:
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            self.timer.start()
            return
        if self.canvas.is_editing_text():
            return
        self.commit()

    def _capture(self) -> list[ItemState]:
        items = self.canvas.scene().items(Qt.SortOrder.AscendingOrder)
        return [ItemState(item) for item in items if isinstance(item, TRACKED)]

    @staticmethod
    def _keys(state: list[ItemState]) -> list[tuple]:
        return [entry.key for entry in state]

    def commit(self) -> None:
        state = self._capture()
        if self._keys(state) == self._keys(self.current):
            return
        self.undo_stack.append(self.current)
        del self.undo_stack[:-self.LIMIT]
        self.redo_stack.clear()
        self.current = state

    def reset(self) -> None:
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.current = self._capture()
        self.saved = self.current

    def mark_saved(self) -> None:
        self.saved = self._capture()

    def is_modified(self) -> bool:
        """Whether the canvas differs from the file it was last saved to or opened from"""
        return self._keys(self._capture()) != self._keys(self.saved)

    def undo(self) -> None:
        self._step(self.undo_stack, self.redo_stack)

    def redo(self) -> None:
        self._step(self.redo_stack, self.undo_stack)

    def _step(self, source: list, destination: list) -> None:
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            return
        self.canvas.scene().clearFocus()
        self.commit()
        if not source:
            return
        state = source.pop()
        destination.append(self.current)
        self._restore(state)
        # Captured again so that rounding in the scene is not seen as a new edit
        self.current = self._capture()

    def _restore(self, state: list[ItemState]) -> None:
        scene = self.canvas.scene()
        selected = {id(item) for item in scene.selectedItems()}
        present = [item for item in scene.items() if isinstance(item, TRACKED)]
        for item in present + [entry.item for entry in state]:
            group = item.group()
            if isinstance(group, ImageGroupItem):
                group.release_member(item)
        for item in present:
            scene.removeItem(item)

        # The state is in stacking order, so adding in turn rebuilds that order
        for entry in state:
            item = entry.item
            if isinstance(item, ImageGroupItem):
                item.setPos(0, 0)
                item.setZValue(entry.z)
                item.set_frame_color(QColor(entry.color))
                scene.addItem(item)
                continue
            entry.apply()
            scene.addItem(item)
            if isinstance(item, ImageItem):
                item.set_handles_visible(False)
            if entry.group is not None:
                entry.group.add_member(item)
        for entry in state:
            if entry.group is None:
                entry.item.setSelected(id(entry.item) in selected)
