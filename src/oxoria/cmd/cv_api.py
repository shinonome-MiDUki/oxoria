# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
from PySide6.QtGui import QPixmap, QImage

import cv2
import numpy as np

from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.ui.canvas_area.graphics_item import ImageItem

def opencv_convert(func):
    def wrapper(*args, **kwargs):
        for item in CanvasAPI().get_selected():
            if not isinstance(item, ImageItem):
                continue
            pixmap = item.base_pixmap
            q_image = pixmap.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
            img_rgba = np.frombuffer(
                bytes(q_image.bits()), dtype=np.uint8
                ).reshape(
                    (q_image.height(), q_image.width(), 4)
                )
            kwargs["cv_img"] = img_rgba
            processed_img: np.ndarray = func(*args, **kwargs)
            if processed_img.ndim == 2:
                processed_img = cv2.cvtColor(processed_img, cv2.COLOR_GRAY2RGBA)
            elif processed_img.shape[2] == 3:
                processed_img = cv2.cvtColor(processed_img, cv2.COLOR_RGB2RGBA)
            processed_img = np.ascontiguousarray(processed_img)
            h, w, ch = processed_img.shape
            q_image_rtn = QImage(processed_img.data, w, h, ch * w, QImage.Format.Format_RGBA8888)
            processed_pixmap = QPixmap.fromImage(q_image_rtn)
            CanvasAPI().set_pixmap(
                 pixmap=processed_pixmap,
                 image_item=item
            )
    return wrapper