"""
Target Image Panel
Zoomable, pannable image viewer with drag-and-drop support.
"""

import logging
from pathlib import Path
from typing import Optional
import numpy as np

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
    QSizePolicy,
)
from PySide6.QtCore import Qt, Signal, QRectF
from PySide6.QtGui import QPixmap, QImage, QWheelEvent, QDragEnterEvent, QDropEvent

logger = logging.getLogger(__name__)

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}


class ZoomableView(QGraphicsView):
    """Graphics view with mouse wheel zoom and middle-click pan."""

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setRenderHint(self.renderHints() | self.renderHints().Antialiasing)
        self.setAcceptDrops(True)
        self._zoom_factor = 1.0

    def wheelEvent(self, event: QWheelEvent):
        delta = event.angleDelta().y()
        factor = 1.15 if delta > 0 else 1 / 1.15
        self._zoom_factor *= factor
        self._zoom_factor = max(0.05, min(self._zoom_factor, 50.0))
        self.scale(factor, factor)

    def fit_image(self):
        """Fit the scene content to the view."""
        self.fitInView(self.scene().itemsBoundingRect(), Qt.KeepAspectRatio)
        self._zoom_factor = 1.0

    def reset_zoom(self):
        self.resetTransform()
        self._zoom_factor = 1.0


class TargetImagePanel(QWidget):
    """
    Center panel for loading and displaying the target image.
    Supports drag-and-drop, zoom, and pan.
    """
    image_loaded = Signal(np.ndarray, str)  # image, path

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image: Optional[np.ndarray] = None
        self._image_path: Optional[str] = None
        self.setAcceptDrops(True)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # Header row
        header_row = QHBoxLayout()
        header = QLabel("Target Image")
        header.setObjectName("PanelHeader")
        header_row.addWidget(header)
        header_row.addStretch()

        load_btn = QPushButton("Open")
        load_btn.setObjectName("SecondaryButton")
        load_btn.clicked.connect(self._browse_image)
        header_row.addWidget(load_btn)

        fit_btn = QPushButton("⊡ Fit")
        fit_btn.setObjectName("SecondaryButton")
        fit_btn.clicked.connect(self._fit_view)
        header_row.addWidget(fit_btn)

        layout.addLayout(header_row)

        # Scene & View
        self._scene = QGraphicsScene(self)
        self._view = ZoomableView(self._scene, self)
        self._view.setMinimumHeight(300)
        self._view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._view.setObjectName("ImageView")
        layout.addWidget(self._view)

        # Drop hint when empty
        self._drop_hint = QLabel("⊕  Drop target image here\nor click Open")
        self._drop_hint.setAlignment(Qt.AlignCenter)
        self._drop_hint.setObjectName("DropZone")
        self._drop_hint.setMinimumHeight(200)
        layout.addWidget(self._drop_hint)

        # Status bar
        self._status = QLabel("No image loaded")
        self._status.setObjectName("StatusLabel")
        layout.addWidget(self._status)

        self._pixmap_item: Optional[QGraphicsPixmapItem] = None
        self._view.setVisible(False)

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Target Image", "",
            "Images (*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp)"
        )
        if path:
            self._load_path(path)

    def _load_path(self, path: str):
        import cv2
        img = cv2.imread(path)
        if img is None:
            logger.warning("Could not load: %s", path)
            return
        self._image = img
        self._image_path = path
        self._display_image(img)
        h, w = img.shape[:2]
        self._status.setText(f"{Path(path).name} — {w}×{h}px")
        self.image_loaded.emit(img, path)

    def _display_image(self, image: np.ndarray):
        import cv2
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg)

        self._scene.clear()
        self._pixmap_item = QGraphicsPixmapItem(pix)
        self._scene.addItem(self._pixmap_item)
        self._view.setSceneRect(QRectF(0, 0, w, h))
        self._view.fit_image()

        self._drop_hint.setVisible(False)
        self._view.setVisible(True)

    def set_image(self, image: np.ndarray, path: str = ""):
        """Programmatically set the displayed image."""
        self._image = image
        if path:
            self._image_path = path
        self._display_image(image)
        h, w = image.shape[:2]
        fname = Path(path).name if path else "image"
        self._status.setText(f"{fname} — {w}×{h}px")

    def _fit_view(self):
        self._view.fit_image()

    def get_image(self) -> Optional[np.ndarray]:
        return self._image

    def get_path(self) -> Optional[str]:
        return self._image_path

    # Drag-and-drop on the panel itself
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if Path(path).suffix.lower() in SUPPORTED_EXTS:
                self._load_path(path)
                break
