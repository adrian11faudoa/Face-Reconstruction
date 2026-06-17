"""
Reference Images Panel
Multi-image drag-and-drop gallery for reference photos.
"""

import logging
from pathlib import Path
from typing import List, Optional
import numpy as np

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QFileDialog,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QImage, QDragEnterEvent, QDropEvent

logger = logging.getLogger(__name__)

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}
THUMB_SIZE = 96


class ThumbnailCard(QFrame):
    """Single reference image thumbnail."""
    removed = Signal(int)

    def __init__(self, index: int, image_path: str, pixmap: QPixmap, parent=None):
        super().__init__(parent)
        self.index = index
        self.image_path = image_path

        self.setObjectName("ThumbnailCard")
        self.setFixedSize(THUMB_SIZE + 16, THUMB_SIZE + 32)
        self.setFrameShape(QFrame.StyledPanel)
        self.setCursor(Qt.ArrowCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        # Image
        self._img_label = QLabel()
        self._img_label.setAlignment(Qt.AlignCenter)
        self._img_label.setFixedSize(THUMB_SIZE, THUMB_SIZE)
        pix_scaled = pixmap.scaled(THUMB_SIZE, THUMB_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._img_label.setPixmap(pix_scaled)
        layout.addWidget(self._img_label)

        # File name
        name = Path(image_path).name
        if len(name) > 14:
            name = name[:12] + "…"
        name_label = QLabel(name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setObjectName("ThumbnailLabel")
        layout.addWidget(name_label)

        # Remove button (appears on hover via stylesheet)
        self._remove_btn = QPushButton("✕")
        self._remove_btn.setObjectName("ThumbnailRemove")
        self._remove_btn.setFixedSize(18, 18)
        self._remove_btn.clicked.connect(lambda: self.removed.emit(self.index))
        self._remove_btn.setParent(self)
        self._remove_btn.move(THUMB_SIZE - 4, 2)
        self._remove_btn.raise_()


class DropZone(QLabel):
    """Drag-and-drop zone shown when no images are loaded."""
    files_dropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName("DropZone")
        self.setMinimumHeight(120)
        self.setText("⊕  Drop reference photos here\nor click Add Images")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setObjectName("DropZoneActive")
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setObjectName("DropZone")
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event: QDropEvent):
        paths = [url.toLocalFile() for url in event.mimeData().urls()
                 if Path(url.toLocalFile()).suffix.lower() in SUPPORTED_EXTS]
        if paths:
            self.files_dropped.emit(paths)
        self.setObjectName("DropZone")
        self.style().unpolish(self)
        self.style().polish(self)


class ReferencePanel(QWidget):
    """
    Left panel showing reference photo thumbnails.
    Emits images_changed when the list changes.
    """
    images_changed = Signal(list)  # list of np.ndarray

    def __init__(self, parent=None):
        super().__init__(parent)
        self._images: List[np.ndarray] = []
        self._paths: List[str] = []
        self._cards: List[ThumbnailCard] = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # Header
        header = QLabel("Reference Photos")
        header.setObjectName("PanelHeader")
        layout.addWidget(header)

        subtitle = QLabel("Faces to learn identity from")
        subtitle.setObjectName("PanelSubtitle")
        layout.addWidget(subtitle)

        # Add button
        add_btn = QPushButton("＋  Add Images")
        add_btn.setObjectName("ActionButton")
        add_btn.clicked.connect(self._browse_images)
        layout.addWidget(add_btn)

        # Scroll area for thumbnails
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setObjectName("ThumbScroll")

        self._grid_widget = QWidget()
        self._grid_widget.setAcceptDrops(True)
        self._grid_layout = QVBoxLayout(self._grid_widget)
        self._grid_layout.setContentsMargins(4, 4, 4, 4)
        self._grid_layout.setSpacing(6)
        self._grid_layout.setAlignment(Qt.AlignTop)

        self._drop_zone = DropZone()
        self._drop_zone.files_dropped.connect(self._add_paths)
        self._grid_layout.addWidget(self._drop_zone)

        self._scroll.setWidget(self._grid_widget)
        layout.addWidget(self._scroll)

        # Status
        self._status_label = QLabel("No reference photos")
        self._status_label.setObjectName("StatusLabel")
        layout.addWidget(self._status_label)

        # Clear all button
        self._clear_btn = QPushButton("Clear All")
        self._clear_btn.setObjectName("DangerButton")
        self._clear_btn.clicked.connect(self._clear_all)
        self._clear_btn.setVisible(False)
        layout.addWidget(self._clear_btn)

    def _browse_images(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Reference Photos",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.webp)",
        )
        if paths:
            self._add_paths(paths)

    def _add_paths(self, paths: List[str]):
        import cv2
        for path in paths:
            if path in self._paths:
                continue
            img = cv2.imread(path)
            if img is None:
                logger.warning("Failed to load: %s", path)
                continue
            self._images.append(img)
            self._paths.append(path)
            self._add_thumbnail(path, img, len(self._images) - 1)

        self._update_state()
        self.images_changed.emit(list(self._images))

    def _add_thumbnail(self, path: str, image: np.ndarray, index: int):
        import cv2
        from PySide6.QtGui import QImage, QPixmap

        # Create thumbnail pixmap
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg)

        card = ThumbnailCard(index, path, pix)
        card.removed.connect(self._remove_image)
        self._cards.append(card)
        self._grid_layout.addWidget(card)

    def _remove_image(self, index: int):
        if 0 <= index < len(self._images):
            self._images.pop(index)
            self._paths.pop(index)
            card = self._cards.pop(index)
            self._grid_layout.removeWidget(card)
            card.deleteLater()
            # Re-index remaining cards
            for i, c in enumerate(self._cards):
                c.index = i
        self._update_state()
        self.images_changed.emit(list(self._images))

    def _clear_all(self):
        for card in self._cards:
            self._grid_layout.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._images.clear()
        self._paths.clear()
        self._update_state()
        self.images_changed.emit([])

    def _update_state(self):
        n = len(self._images)
        self._drop_zone.setVisible(n == 0)
        self._clear_btn.setVisible(n > 0)

        if n == 0:
            self._status_label.setText("No reference photos")
        elif n == 1:
            self._status_label.setText("1 reference photo")
        else:
            self._status_label.setText(f"{n} reference photos")

    def get_images(self) -> List[np.ndarray]:
        return list(self._images)
