"""
Preview Panel
Before/after slider comparison and result display.
"""

import logging
from typing import Optional
import numpy as np

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QSizePolicy, QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QImage, QPen, QColor, QPainter

logger = logging.getLogger(__name__)


def _bgr_to_pixmap(image: np.ndarray) -> QPixmap:
    import cv2
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


class ComparisonView(QWidget):
    """
    Side-by-side or split-slider comparison widget.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._before: Optional[np.ndarray] = None
        self._after: Optional[np.ndarray] = None
        self._split = 0.5  # 0–1
        self._mode = "split"
        self.setMinimumHeight(300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self._dragging = False

    def set_images(self, before: np.ndarray, after: np.ndarray):
        self._before = before
        self._after = after
        self.update()

    def set_split(self, value: float):
        self._split = max(0.0, min(1.0, value))
        self.update()

    def set_mode(self, mode: str):
        """mode: 'split' or 'side_by_side'"""
        self._mode = mode
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        if self._before is None and self._after is None:
            painter.fillRect(0, 0, w, h, QColor("#1a1a1f"))
            painter.setPen(QColor("#444"))
            painter.drawText(0, 0, w, h, Qt.AlignCenter, "No result yet")
            return

        if self._mode == "split":
            self._paint_split(painter, w, h)
        else:
            self._paint_side_by_side(painter, w, h)

    def _paint_split(self, painter: QPainter, w: int, h: int):
        split_x = int(w * self._split)

        # Draw before (left)
        if self._before is not None:
            pix = _bgr_to_pixmap(self._before).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            px = (w - pix.width()) // 2
            py = (h - pix.height()) // 2
            painter.save()
            painter.setClipRect(0, 0, split_x, h)
            painter.drawPixmap(px, py, pix)
            painter.restore()

        # Draw after (right)
        if self._after is not None:
            pix = _bgr_to_pixmap(self._after).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            px = (w - pix.width()) // 2
            py = (h - pix.height()) // 2
            painter.save()
            painter.setClipRect(split_x, 0, w - split_x, h)
            painter.drawPixmap(px, py, pix)
            painter.restore()

        # Divider line
        pen = QPen(QColor("#00d4ff"), 2)
        painter.setPen(pen)
        painter.drawLine(split_x, 0, split_x, h)

        # Handle
        painter.setBrush(QColor("#00d4ff"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(split_x - 12, h // 2 - 12, 24, 24)
        painter.setPen(QColor("#0a0a0f"))
        painter.drawText(split_x - 5, h // 2 + 5, "⇔")

        # Labels
        painter.setPen(QColor("white"))
        painter.drawText(10, 20, "BEFORE")
        painter.drawText(split_x + 10, 20, "AFTER")

    def _paint_side_by_side(self, painter: QPainter, w: int, h: int):
        half = w // 2
        for i, (img, label) in enumerate(
            [(self._before, "BEFORE"), (self._after, "AFTER")]
        ):
            if img is not None:
                pix = _bgr_to_pixmap(img).scaled(half - 4, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                ox = i * half + (half - pix.width()) // 2
                oy = (h - pix.height()) // 2
                painter.drawPixmap(ox, oy, pix)
            painter.setPen(QColor("white"))
            painter.drawText(i * half + 8, 20, label)

        # Center divider
        painter.setPen(QPen(QColor("#333"), 1))
        painter.drawLine(half, 0, half, h)

    def mousePressEvent(self, event):
        if self._mode == "split" and event.button() == Qt.LeftButton:
            self._dragging = True
            self._split = event.x() / max(1, self.width())
            self.update()

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._split = max(0.02, min(0.98, event.x() / max(1, self.width())))
            self.update()

    def mouseReleaseEvent(self, event):
        self._dragging = False


class PreviewPanel(QWidget):
    """Full preview panel with controls and metrics display."""

    export_requested = Signal(np.ndarray)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._result_image: Optional[np.ndarray] = None
        self._original_image: Optional[np.ndarray] = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # Header
        header_row = QHBoxLayout()
        header = QLabel("Preview")
        header.setObjectName("PanelHeader")
        header_row.addWidget(header)
        header_row.addStretch()

        self._mode_btn = QPushButton("⇔ Split View")
        self._mode_btn.setObjectName("SecondaryButton")
        self._mode_btn.setCheckable(True)
        self._mode_btn.toggled.connect(self._toggle_mode)
        header_row.addWidget(self._mode_btn)

        self._export_btn = QPushButton("⬇ Export")
        self._export_btn.setObjectName("ActionButton")
        self._export_btn.clicked.connect(self._on_export)
        self._export_btn.setEnabled(False)
        header_row.addWidget(self._export_btn)

        layout.addLayout(header_row)

        # Comparison view
        self._comparison = ComparisonView()
        layout.addWidget(self._comparison, stretch=1)

        # Split slider
        slider_row = QHBoxLayout()
        slider_row.addWidget(QLabel("Before"))
        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(0, 100)
        self._slider.setValue(50)
        self._slider.valueChanged.connect(lambda v: self._comparison.set_split(v / 100))
        self._slider.setObjectName("SplitSlider")
        slider_row.addWidget(self._slider)
        slider_row.addWidget(QLabel("After"))
        layout.addLayout(slider_row)

        # Metrics
        self._metrics_frame = QFrame()
        self._metrics_frame.setObjectName("MetricsFrame")
        metrics_layout = QHBoxLayout(self._metrics_frame)
        metrics_layout.setSpacing(12)

        self._metric_labels = {}
        for key, display in [
            ("identity_similarity", "Identity"),
            ("face_quality", "Quality"),
            ("lighting_consistency", "Lighting"),
            ("blend_quality", "Blend"),
        ]:
            col = QVBoxLayout()
            val_lbl = QLabel("—")
            val_lbl.setObjectName("MetricValue")
            val_lbl.setAlignment(Qt.AlignCenter)
            name_lbl = QLabel(display)
            name_lbl.setObjectName("MetricName")
            name_lbl.setAlignment(Qt.AlignCenter)
            col.addWidget(val_lbl)
            col.addWidget(name_lbl)
            metrics_layout.addLayout(col)
            self._metric_labels[key] = val_lbl

        layout.addWidget(self._metrics_frame)
        self._metrics_frame.setVisible(False)

    def set_original(self, image: np.ndarray):
        self._original_image = image
        self._comparison.set_images(image, self._result_image)

    def set_result(self, image: np.ndarray):
        self._result_image = image
        self._comparison.set_images(self._original_image, image)
        self._export_btn.setEnabled(True)

    def set_metrics(self, metrics):
        if metrics is None:
            return
        self._metrics_frame.setVisible(True)
        d = metrics.to_dict()
        for key, lbl in self._metric_labels.items():
            val = d.get(key, 0)
            pct = int(val * 100)
            lbl.setText(f"{pct}%")
            # Color-code
            if pct >= 75:
                lbl.setStyleSheet("color: #4CAF50;")
            elif pct >= 50:
                lbl.setStyleSheet("color: #FF9800;")
            else:
                lbl.setStyleSheet("color: #F44336;")

    def _toggle_mode(self, checked: bool):
        if checked:
            self._comparison.set_mode("side_by_side")
            self._mode_btn.setText("⊟ Side by Side")
        else:
            self._comparison.set_mode("split")
            self._mode_btn.setText("⇔ Split View")

    def _on_export(self):
        if self._result_image is not None:
            self.export_requested.emit(self._result_image)

    def get_result(self) -> Optional[np.ndarray]:
        return self._result_image
