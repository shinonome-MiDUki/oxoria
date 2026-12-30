# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import json
from pathlib import Path

from PySide6.QtCore import (
    Qt, QFile, QDataStream, QIODevice, 
    QBuffer, QByteArray, QPointF, QSaveFile
)
from PySide6.QtGui import QPixmap, QImage, QColor
from PySide6.QtWidgets import QGraphicsPixmapItem

from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.ui.ui_var import UI_Var
from oxoria.global_var import GBVar
from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.group_item import ImageGroupItem
from oxoria.ui.canvas_area.memo_item import MemoItem

FILE_MAGIC = 0x4F584F52
FILE_VERSION = 3
# Marks the layout block at the end of the file. OXORIA stops reading before it,
# so it can still open the file.
LAYOUT_MAGIC = 0x4E554249

class IoAPI:
    
    @staticmethod
    def save_oxoria_file(saving_path: str) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        # The existing file is replaced only after everything has been written
        file = QSaveFile(str(saving_path))
        if not file.open(QIODevice.WriteOnly):
            raise IOError(f"File writing error : {saving_path}")
            
        stream = QDataStream(file)
        stream.writeUInt32(FILE_MAGIC) 
        stream.writeUInt32(FILE_VERSION)          
    
        items = [item for item in main_canvas.scene().items(Qt.SortOrder.AscendingOrder)
                 if isinstance(item, (QGraphicsPixmapItem, MemoItem))]
        images = [item for item in items if isinstance(item, QGraphicsPixmapItem)]
        stream.writeInt32(len(images))
        
        for item in images:
            stream.writeQString("pixmap")
            
            stream.writeDouble(item.scenePos().x())
            stream.writeDouble(item.scenePos().y())
            stream.writeDouble(item.scale())
            stream.writeDouble(item.rotation())
            stream.writeDouble(item.zValue())
            
            data_bytes = IoAPI._to_png(IoAPI._full_size_pixmap(item))
            stream.writeUInt32(len(data_bytes))    
            stream.writeBytes(data_bytes) 

        groups = []
        for item in items:
            if isinstance(item.group(), ImageGroupItem) and item.group() not in groups:
                groups.append(item.group())
        stream.writeInt32(len(groups))
        for group in groups:
            indices = [index for index, item in enumerate(images) if item.group() is group]
            stream.writeDouble(group.zValue())
            stream.writeQString(group.frame_color.name())
            stream.writeInt32(len(indices))
            for index in indices:
                stream.writeInt32(index)

        layout = json.dumps(IoAPI._make_layout(items, groups), ensure_ascii=False).encode("utf-8")
        stream.writeUInt32(LAYOUT_MAGIC)
        stream.writeUInt32(len(layout))
        stream.writeBytes(layout)
        # In the order of the entries marked "processed"
        for item in images:
            if getattr(item, "unprocessed_pixmap", None) is not None:
                data_bytes = IoAPI._to_png(item.unprocessed_pixmap)
                stream.writeUInt32(len(data_bytes))
                stream.writeBytes(data_bytes)

        if stream.status() != QDataStream.Status.Ok or not file.commit():
            file.cancelWriting()
            raise IOError(f"File writing error : {saving_path}")
        main_canvas.history.mark_saved()

    @staticmethod
    def _to_png(pixmap: QPixmap) -> bytes:
        byte_array = QByteArray()      
        buffer = QBuffer(byte_array)
        buffer.open(QIODevice.WriteOnly)
        pixmap.toImage().save(buffer, "PNG")
        return byte_array.data()

    @staticmethod
    def _full_size_pixmap(item: QGraphicsPixmapItem) -> QPixmap:
        # Plugins can add plain pixmap items, which have no separate original
        return item.base_pixmap if isinstance(item, ImageItem) else item.pixmap()

    @staticmethod
    def _make_layout(items: list, groups: list) -> dict:
        """What the part of the file shared with OXORIA cannot hold.
        Items are in stacking order. Images are in the same order as in the shared part."""
        entries = []
        for item in items:
            if isinstance(item, MemoItem):
                entry = {
                    "memo": item.toPlainText(),
                    "x": item.scenePos().x(),
                    "y": item.scenePos().y(),
                    "rotation": item.rotation(),
                    "z": item.zValue()
                }
            else:
                entry = {
                    "w": item.pixmap().width(),
                    "h": item.pixmap().height(),
                    "pointer": getattr(item, "pointer", None),
                    "unedited": (isinstance(item, ImageItem)
                                 and item.library_key == item.base_pixmap.cacheKey()),
                    "processed": getattr(item, "unprocessed_pixmap", None) is not None
                }
            entry["group"] = groups.index(item.group()) if item.group() in groups else None
            entries.append(entry)
        return {"version": 1, "items": entries}

    @staticmethod
    def open_oxoria_file(opening_path: str | Path) -> None:
        main_canvas = UI_Var.MAIN_CANVAS
        file = QFile(str(opening_path))
        if not file.open(QIODevice.ReadOnly):
            raise IOError(f"File reading error : {opening_path}")
        try:
            # Read everything first, so that a damaged file does not clear the canvas
            items, groups = IoAPI._read(QDataStream(file))
        except (KeyError, IndexError, StopIteration, TypeError) as e:
            raise ValueError("The file is damaged") from e
        finally:
            file.close()

        CanvasAPI().clear_canvas()
        for group, _ in groups:
            main_canvas.scene().addItem(group)
        for item in items:
            main_canvas.scene().addItem(item)
            for group, members in groups:
                if item in members:
                    group.add_member(item)
        GBVar.LOADED_FILE = str(opening_path)
        main_canvas.history.reset()

    @staticmethod
    def _read(stream: QDataStream) -> tuple[list, list]:
        def check() -> None:
            if stream.status() != QDataStream.Status.Ok:
                raise ValueError("The file is damaged")

        def read_block() -> bytes:
            byte_len = stream.readUInt32()
            check()
            if byte_len > stream.device().bytesAvailable():
                raise ValueError("The file is damaged")
            data = stream.readBytes(byte_len)
            check()
            return bytes(data)

        def read_image() -> QPixmap:
            pixmap = QPixmap.fromImage(QImage.fromData(read_block()))
            if pixmap.isNull():
                raise ValueError("The file is damaged")
            return pixmap

        magic = stream.readUInt32()
        if magic != FILE_MAGIC:
            raise ValueError("Invalid file format (Header error)")
        version = stream.readUInt32()

        images = []
        for _ in range(stream.readInt32()):
            item_type = stream.readQString()
            check()
            if item_type != "pixmap":
                raise ValueError("The file is damaged")
            x = stream.readDouble()
            y = stream.readDouble()
            scale = stream.readDouble()
            rotation = stream.readDouble()
            z_value = stream.readDouble()
            pixmap = read_image()

            item = ImageItem(
                pixmap=pixmap,
                pos=QPointF(x, y)
            )
            item.setScale(scale)
            item.setRotation(rotation)
            item.setZValue(z_value)
            images.append(item)

        groups = []
        if version >= 2:
            for _ in range(stream.readInt32()):
                z_value = stream.readDouble()
                color_name = stream.readQString() if version >= 3 else None
                indices = [stream.readInt32() for _ in range(stream.readInt32())]
                check()
                group = ImageGroupItem()
                if color_name is not None:
                    group.set_frame_color(QColor(color_name))
                group.setZValue(z_value)
                groups.append((group, [images[index] for index in indices]))
        check()

        items = images
        if not stream.atEnd() and stream.readUInt32() == LAYOUT_MAGIC:
            layout = json.loads(read_block())
            items = IoAPI._apply_layout(layout, images, groups)
            image_entries = [entry for entry in layout["items"] if "memo" not in entry]
            for item, entry in zip(images, image_entries):
                if entry.get("processed"):
                    item.unprocessed_pixmap = read_image()
        return items, [(group, members) for group, members in groups if len(members) >= 2]

    @staticmethod
    def _apply_layout(layout: dict, images: list, groups: list) -> list:
        items = []
        remaining = iter(images)
        for entry in layout["items"]:
            if "memo" in entry:
                item = MemoItem(QPointF(entry["x"], entry["y"]))
                item.setPlainText(entry["memo"])
                item.setRotation(entry["rotation"])
                item.setZValue(entry["z"])
                if entry["group"] is not None:
                    groups[entry["group"]][1].append(item)
            else:
                item = next(remaining)
                item.show_pixmap(item.base_pixmap.scaled(
                    max(1, entry["w"]), max(1, entry["h"]),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation))
                item.pointer = entry["pointer"]
                if entry["unedited"]:
                    item.library_key = item.base_pixmap.cacheKey()
            items.append(item)
        return items
