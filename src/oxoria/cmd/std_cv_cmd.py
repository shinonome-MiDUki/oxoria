# Modified for OXORIA-NUBIUM, 2026. See CHANGES.md.
import sys

from PySide6.QtGui import QPixmap, QImage

import cv2
import numpy as np

from oxoria.cmd.canvas_api import CanvasAPI
from oxoria.cmd.cv_api import opencv_convert


class CvProcessAPI:

    @classmethod
    @opencv_convert
    def to_blackwhite(cls,
                      cv_img: np.ndarray=None
                      ) -> np.ndarray:
        greyscale = cv2.cvtColor(cv_img, cv2.COLOR_RGBA2GRAY)
        rtn = cv2.cvtColor(greyscale, cv2.COLOR_GRAY2RGBA)
        rtn[:, :, 3] = cv_img[:, :, 3]
        return rtn
    
    @classmethod
    def recover_color(cls) -> None:
        CanvasAPI().restore_unprocessed()
    
    @classmethod
    @opencv_convert
    def denoise_img(cls,
                    cv_img: np.ndarray=None
                    ) -> np.ndarray:
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_RGBA2RGB)
        rgb = cv2.fastNlMeansDenoisingColored(rgb, None, 10, 10, 7, 21)
        rtn = np.dstack([rgb, cv_img[:, :, 3]])
        return rtn
    
    @classmethod
    @opencv_convert
    def custom_operation(cls,
                         cv2_cmd: str,
                         cv_img: np.ndarray=None
                         ) -> np.ndarray:
        ctx = {"cv2": cv2, "np": np, "cv_img": cv_img}
        rtn = eval(cv2_cmd, {}, ctx)
        return rtn
    