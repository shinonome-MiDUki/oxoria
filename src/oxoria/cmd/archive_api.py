import io
import json
import os
import zipfile
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPixmap

from oxoria.cmd.resources_api import ResourcesAPI
from oxoria.cmd.search_api import SearchAPI
from oxoria.global_var import GBVar
from oxoria.ui.canvas_area.graphics_item import ImageItem
from oxoria.ui.canvas_area.group_item import ImageGroupItem
from oxoria.ui.canvas_area.memo_item import MemoItem
from oxoria.ui.ui_var import UI_Var

LAYOUT_FILE = "canvas_layout.json"
OLD_LAYOUT_FILE = "temp_canvas.oriana"
PROFILE_FILE = "temp_resources_profile.json"
IMPORT_MARGIN = 400


class ArchiveError(Exception):
    pass


class ArchiveAPI:
    """Export and import of .oxoarchive files.

    canvas_layout.json holds the complete canvas. The two temp_ files are what
    earlier versions of Oxoria wrote, and are kept so old archives can be read.
    """

    def export_archive(self, archive_path: str | Path, old_layout: dict) -> None:
        archive_path = Path(archive_path).with_suffix(".oxoarchive")
        temp_path = archive_path.with_name(archive_path.name + ".tmp")
        profiles = ResourcesAPI().get_resources_profile()
        library = Path(GBVar.DATA_DIR) / "resources_lib"
        used_profiles = {}
        try:
            with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as archive:
                layout = {"version": 2, "items": [], "groups": []}
                groups = []
                items = UI_Var.MAIN_CANVAS.scene().items(Qt.SortOrder.AscendingOrder)
                for index, item in enumerate(items):
                    if not isinstance(item, (ImageItem, MemoItem)):
                        continue
                    entry = {
                        "x": item.scenePos().x(),
                        "y": item.scenePos().y(),
                        "rotation": item.rotation(),
                        "z": item.zValue(),
                        "group": None
                    }
                    group = item.group()
                    if isinstance(group, ImageGroupItem):
                        if group not in groups:
                            groups.append(group)
                            layout["groups"].append({"color": group.frame_color.name(),
                                                     "z": group.zValue()})
                        entry["group"] = groups.index(group)
                    if isinstance(item, MemoItem):
                        entry["memo"] = item.toPlainText()
                    else:
                        profile = profiles.get(item.pointer)
                        source = library / profile["path"] if profile else None
                        if source is not None and source.exists():
                            used_profiles[item.pointer] = profile
                            entry["pointer"] = item.pointer
                        if (entry.get("pointer") is not None
                            and item.library_key == item.base_pixmap.cacheKey()):
                            entry["file"] = f"images/{profile['path']}"
                        else:
                            entry["file"] = f"edited/{index}.png"
                            archive.writestr(entry["file"], self._to_png(item.base_pixmap))
                        if item.unprocessed_pixmap is not None:
                            entry["unprocessed_file"] = f"edited/{index}_unprocessed.png"
                            archive.writestr(entry["unprocessed_file"], self._to_png(item.unprocessed_pixmap))
                        entry["w"] = item.pixmap().width()
                        entry["h"] = item.pixmap().height()
                    layout["items"].append(entry)
                for name in {profile["path"] for profile in used_profiles.values()}:
                    archive.write(library / name, f"images/{name}")
                archive.writestr(LAYOUT_FILE, json.dumps(layout, ensure_ascii=False))
                archive.writestr(OLD_LAYOUT_FILE, json.dumps(
                    {k: v for k, v in old_layout.items() if k in used_profiles}))
                archive.writestr(PROFILE_FILE, json.dumps(used_profiles, ensure_ascii=False))
            os.replace(temp_path, archive_path)
        finally:
            temp_path.unlink(missing_ok=True)

    def import_archive(self, archive_path: str | Path) -> None:
        """Add the archived canvas to the current one, and its images to the library"""
        try:
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
                profiles = json.loads(archive.read(PROFILE_FILE)) if PROFILE_FILE in names else {}
                if LAYOUT_FILE in names:
                    layout = json.loads(archive.read(LAYOUT_FILE))
                elif OLD_LAYOUT_FILE in names:
                    layout = self._convert_old_layout(json.loads(archive.read(OLD_LAYOUT_FILE)),
                                                      profiles)
                else:
                    raise ArchiveError("This file is not a canvas archive.")
                # Build everything first, so a damaged file changes nothing
                items = [self._make_item(entry, archive) for entry in layout["items"]]
                groups = [self._make_group(entry) for entry in layout["groups"]]
                for entry in layout["items"]:
                    if entry["group"] is not None:
                        groups[entry["group"]]
                images = {pointer: archive.read(f"images/{profile['path']}")
                          for pointer, profile in profiles.items()}
        except ArchiveError:
            raise
        except (OSError, zipfile.BadZipFile, KeyError, IndexError,
                TypeError, ValueError, AttributeError) as e:
            raise ArchiveError("The archive could not be read. It may be damaged.") from e

        pointers = {old: self._register(profiles[old], data) for old, data in images.items()}
        for item, entry in zip(items, layout["items"]):
            if isinstance(item, ImageItem):
                item.pointer = pointers.get(entry.get("pointer"))
                if entry["file"].startswith("images/"):
                    item.library_key = item.base_pixmap.cacheKey()
        self._place(items, groups, layout["items"])
        if UI_Var.SIDE_PANEL is not None:
            UI_Var.SIDE_PANEL.reload()

    @staticmethod
    def _to_png(pixmap: QPixmap) -> bytes:
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.toImage().save(buffer, "PNG")
        return data.data()

    @staticmethod
    def _convert_old_layout(old_layout: dict, profiles: dict) -> dict:
        items = []
        for pointer, place in old_layout.items():
            if pointer not in profiles:
                continue
            items.append({
                "x": place["pos_x"], "y": place["pos_y"],
                "w": place["size_w"], "h": place["size_h"],
                "rotation": 0, "z": 0, "group": None,
                "pointer": pointer,
                "file": f"images/{profiles[pointer]['path']}"
            })
        return {"items": items, "groups": []}

    @staticmethod
    def _read_image(archive: zipfile.ZipFile, name: str) -> QPixmap:
        pixmap = QPixmap()
        if not pixmap.loadFromData(archive.read(name)):
            raise ValueError(f"Unreadable image : {name}")
        return pixmap

    @staticmethod
    def _make_item(entry: dict, archive: zipfile.ZipFile) -> ImageItem | MemoItem:
        pos = QPointF(entry["x"], entry["y"])
        if "memo" in entry:
            item = MemoItem(pos)
            item.setPlainText(entry["memo"])
        else:
            pixmap = ArchiveAPI._read_image(archive, entry["file"])
            item = ImageItem(pixmap, pos)
            if entry.get("unprocessed_file"):
                item.unprocessed_pixmap = ArchiveAPI._read_image(archive, entry["unprocessed_file"])
            item.show_pixmap(pixmap.scaled(max(1, round(entry["w"])),
                                           max(1, round(entry["h"])),
                                           Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation))
            item.set_handles_visible(False)
        item.setRotation(entry["rotation"])
        item.setZValue(entry["z"])
        return item

    @staticmethod
    def _make_group(entry: dict) -> ImageGroupItem:
        group = ImageGroupItem()
        group.set_frame_color(QColor(entry["color"]))
        group.setZValue(entry["z"])
        return group

    @staticmethod
    def _register(profile: dict, data: bytes) -> str | None:
        """Add an archived image to the library unless it is already there"""
        resources_api = ResourcesAPI()
        image_hash = resources_api.image_hash.generate_hash(io.BytesIO(data))
        if image_hash is None:
            return None
        if image_hash in resources_api.get_resources_profile():
            return image_hash
        file_name = resources_api.unused_file_name(Path(profile["path"]).name)
        (Path(GBVar.DATA_DIR) / "resources_lib" / file_name).write_bytes(data)
        new_profile = resources_api.make_resource_profile(
            img_path=file_name,
            name=resources_api.unused_name(str(profile.get("name") or Path(file_name).stem)),
            memo=str(profile.get("memo") or ""),
            tags=[str(tag) for tag in profile.get("tags") or []],
            category=str(profile.get("category") or ""))
        resources_api.import_resource(img_hash=image_hash,
                                      img_path=None,
                                      profile=new_profile,
                                      make_clone=False)
        SearchAPI().append_search_base(new_profile["memo"])
        return image_hash

    @staticmethod
    def _place(items: list, groups: list, entries: list[dict]) -> None:
        canvas = UI_Var.MAIN_CANVAS
        scene = canvas.scene()
        existing = QRectF()
        for item in scene.items():
            if isinstance(item, (ImageItem, MemoItem)):
                existing = existing.united(item.sceneBoundingRect())
        area = QRectF()
        for item in items:
            area = area.united(item.sceneBoundingRect())
        offset = QPointF(0, 0)
        if not existing.isNull():
            offset = QPointF(existing.right() + IMPORT_MARGIN - area.left(),
                             existing.top() - area.top())
        scene.clearSelection()
        for group in groups:
            scene.addItem(group)
        for item, entry in zip(items, entries):
            item.setPos(item.pos() + offset)
            scene.addItem(item)
            if entry["group"] is not None:
                groups[entry["group"]].add_member(item)
        for item in groups + items:
            # Selecting or deselecting a member would apply to its whole group
            if not isinstance(item.group(), ImageGroupItem):
                item.setSelected(True)
        if items:
            canvas.centerOn(area.translated(offset).center())
