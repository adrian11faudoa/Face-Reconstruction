"""
Image utility functions.
"""

import logging
from pathlib import Path
from typing import Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)

SUPPORTED_READ = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}
SUPPORTED_WRITE = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".webp"}


def load_image(path: str) -> Optional[np.ndarray]:
    """Load an image from disk. Returns BGR numpy array or None on failure."""
    import cv2

    p = Path(path)
    if not p.exists():
        logger.error("Image not found: %s", path)
        return None

    if p.suffix.lower() not in SUPPORTED_READ:
        logger.error("Unsupported image format: %s", p.suffix)
        return None

    img = cv2.imread(str(p))
    if img is None:
        logger.error("cv2 failed to read: %s", path)
        return None

    logger.debug("Loaded image %s — shape=%s", p.name, img.shape)
    return img


def save_image(image: np.ndarray, path: str, quality: int = 95) -> bool:
    """Save a BGR image to disk."""
    import cv2

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    ext = p.suffix.lower()

    params = []
    if ext in (".jpg", ".jpeg"):
        params = [cv2.IMWRITE_JPEG_QUALITY, quality]
    elif ext == ".png":
        params = [cv2.IMWRITE_PNG_COMPRESSION, max(0, min(9, (100 - quality) // 10))]
    elif ext == ".webp":
        params = [cv2.IMWRITE_WEBP_QUALITY, quality]

    ok = cv2.imwrite(str(p), image, params)
    if ok:
        logger.info("Saved image to %s", path)
    else:
        logger.error("Failed to save image to %s", path)
    return ok


def bgr_to_qimage(image: np.ndarray):
    """Convert BGR numpy array to QImage for PySide6."""
    from PySide6.QtGui import QImage
    import cv2

    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    bytes_per_line = ch * w
    return QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888).copy()


def qimage_to_bgr(qimage) -> np.ndarray:
    """Convert QImage to BGR numpy array."""
    import cv2
    from PySide6.QtGui import QImage

    qimage = qimage.convertToFormat(QImage.Format.Format_RGB888)
    w, h = qimage.width(), qimage.height()
    ptr = qimage.bits()
    arr = np.frombuffer(ptr, dtype=np.uint8).reshape((h, w, 3))
    return cv2.cvtColor(arr.copy(), cv2.COLOR_RGB2BGR)


def resize_keep_aspect(
    image: np.ndarray, max_dim: int
) -> Tuple[np.ndarray, float]:
    """
    Resize image so that the longest dimension equals max_dim.
    Returns (resized_image, scale_factor).
    """
    import cv2

    h, w = image.shape[:2]
    scale = min(max_dim / h, max_dim / w)
    if scale >= 1.0:
        return image.copy(), 1.0

    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
    return resized, scale


def validate_image(image: np.ndarray) -> Tuple[bool, str]:
    """Validate that an image is usable."""
    if image is None:
        return False, "Image is None"
    if image.ndim != 3 or image.shape[2] != 3:
        return False, f"Unexpected shape: {image.shape}"
    if image.shape[0] < 32 or image.shape[1] < 32:
        return False, f"Image too small: {image.shape[:2]}"
    return True, "OK"
