"""
Export Dialog
Save result image in multiple formats with quality controls.
"""

import logging
from pathlib import Path
from typing import Optional
import numpy as np

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSlider, QFileDialog, QDialogButtonBox,
)
from PySide6.QtCore import Qt

logger = logging.getLogger(__name__)

FORMATS = {
    "PNG (lossless)": ".png",
    "JPEG (smaller)": ".jpg",
    "TIFF (archival)": ".tiff",
    "WebP (efficient)": ".webp",
}


class ExportDialog(QDialog):
    """Dialog for exporting the result image."""

    def __init__(self, image: np.ndarray, suggested_name: str = "result", parent=None):
        super().__init__(parent)
        self.image = image
        self.suggested_name = suggested_name
        self.setWindowTitle("Export Image")
        self.setMinimumWidth(380)
        self.setObjectName("ExportDialog")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(QLabel("Format"))
        self._format_combo = QComboBox()
        self._format_combo.setObjectName("ComboBox")
        for label in FORMATS:
            self._format_combo.addItem(label)
        self._format_combo.currentIndexChanged.connect(self._on_format_changed)
        layout.addWidget(self._format_combo)

        # Quality (only for JPEG/WebP)
        self._quality_container = QVBoxLayout()
        quality_row = QHBoxLayout()
        quality_row.addWidget(QLabel("Quality"))
        self._quality_slider = QSlider(Qt.Horizontal)
        self._quality_slider.setRange(1, 100)
        self._quality_slider.setValue(95)
        quality_row.addWidget(self._quality_slider)
        self._quality_val = QLabel("95")
        self._quality_val.setFixedWidth(30)
        quality_row.addWidget(self._quality_val)
        self._quality_slider.valueChanged.connect(lambda v: self._quality_val.setText(str(v)))
        self._quality_container.addLayout(quality_row)

        layout.addLayout(self._quality_container)
        self._on_format_changed(0)

        # Image info
        h, w = self.image.shape[:2]
        info = QLabel(f"Output: {w} × {h} pixels")
        info.setObjectName("StatusLabel")
        layout.addWidget(info)

        # Buttons
        btns = QDialogButtonBox()
        self._save_btn = QPushButton("Save…")
        self._save_btn.setObjectName("ActionButton")
        self._save_btn.clicked.connect(self._do_save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("SecondaryButton")
        cancel_btn.clicked.connect(self.reject)
        btns.addButton(self._save_btn, QDialogButtonBox.AcceptRole)
        btns.addButton(cancel_btn, QDialogButtonBox.RejectRole)
        layout.addWidget(btns)

    def _on_format_changed(self, idx: int):
        ext = list(FORMATS.values())[idx]
        lossy = ext in (".jpg", ".webp")
        self._quality_slider.setEnabled(lossy)
        self._quality_val.setEnabled(lossy)

    def _do_save(self):
        ext = list(FORMATS.values())[self._format_combo.currentIndex()]
        default_path = str(Path.home() / f"{self.suggested_name}{ext}")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Image", default_path,
            f"Images (*{ext})"
        )
        if not path:
            return

        from utils.image_utils import save_image
        quality = self._quality_slider.value()
        ok = save_image(self.image, path, quality=quality)
        if ok:
            self.accept()
        else:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Export Failed", f"Could not save to:\n{path}")
