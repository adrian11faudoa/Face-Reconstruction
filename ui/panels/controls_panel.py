"""
Controls Panel
Processing mode selector, parameter sliders, and run button.
"""

import logging
from typing import Callable, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSlider, QButtonGroup, QProgressBar, QSpinBox,
    QGroupBox,
)
from PySide6.QtCore import Qt, Signal

logger = logging.getLogger(__name__)


class LabeledSlider(QWidget):
    """A slider with a label and current value display."""
    valueChanged = Signal(float)

    def __init__(self, label: str, min_v: int = 0, max_v: int = 100,
                 default: int = 75, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        lbl = QLabel(label)
        lbl.setFixedWidth(130)
        lbl.setObjectName("SliderLabel")
        layout.addWidget(lbl)

        self._slider = QSlider(Qt.Horizontal)
        self._slider.setRange(min_v, max_v)
        self._slider.setValue(default)
        self._slider.setObjectName("ControlSlider")
        layout.addWidget(self._slider)

        self._val_label = QLabel(f"{default}%")
        self._val_label.setObjectName("SliderValue")
        self._val_label.setFixedWidth(36)
        self._val_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self._val_label)

        self._slider.valueChanged.connect(self._on_change)

    def _on_change(self, v: int):
        self._val_label.setText(f"{v}%")
        self.valueChanged.emit(v / 100.0)

    def value(self) -> float:
        return self._slider.value() / 100.0

    def setValue(self, v: float):
        self._slider.setValue(int(v * 100))


class ModeButton(QPushButton):
    def __init__(self, title: str, description: str, icon: str = "", parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setObjectName("ModeButton")
        self.setMinimumHeight(64)
        self._title = title
        self._description = description
        self._icon = icon
        self._update_text()

    def _update_text(self):
        self.setText(f"{self._icon}  {self._title}\n{self._description}")


class ControlsPanel(QWidget):
    """Right panel with all processing controls."""

    process_requested = Signal(dict)  # emits parameters dict

    def __init__(self, parent=None):
        super().__init__(parent)
        self._processing = False
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Header
        header = QLabel("Processing")
        header.setObjectName("PanelHeader")
        layout.addWidget(header)

        # Mode selection
        mode_group = QGroupBox("Mode")
        mode_group.setObjectName("ControlGroup")
        mode_layout = QVBoxLayout(mode_group)
        mode_layout.setSpacing(4)

        self._mode_buttons = QButtonGroup(self)
        modes = [
            ("Face Swap", "Replace existing face", "⇄", "face_swap"),
            ("Reconstruct", "Restore partial face", "⊙", "reconstruction"),
            ("Generate", "Create missing face", "✦", "full_generation"),
        ]
        self._mode_ids = {}
        for i, (title, desc, icon, mode_id) in enumerate(modes):
            btn = ModeButton(title, desc, icon)
            self._mode_buttons.addButton(btn, i)
            self._mode_ids[i] = mode_id
            mode_layout.addWidget(btn)

        self._mode_buttons.button(0).setChecked(True)
        layout.addWidget(mode_group)

        # Sliders
        sliders_group = QGroupBox("Parameters")
        sliders_group.setObjectName("ControlGroup")
        sliders_layout = QVBoxLayout(sliders_group)
        sliders_layout.setSpacing(8)

        self._identity_slider = LabeledSlider("Identity Strength", default=85)
        self._realism_slider = LabeledSlider("Realism Strength", default=75)
        self._restoration_slider = LabeledSlider("Face Restoration", default=70)
        self._blend_slider = LabeledSlider("Blend Strength", default=80)

        for slider in [self._identity_slider, self._realism_slider,
                       self._restoration_slider, self._blend_slider]:
            sliders_layout.addWidget(slider)

        layout.addWidget(sliders_group)

        # Generation settings
        gen_group = QGroupBox("Generation")
        gen_group.setObjectName("ControlGroup")
        gen_layout = QVBoxLayout(gen_group)

        steps_row = QHBoxLayout()
        steps_row.addWidget(QLabel("Steps"))
        self._steps_spin = QSpinBox()
        self._steps_spin.setRange(10, 100)
        self._steps_spin.setValue(30)
        self._steps_spin.setObjectName("SpinBox")
        steps_row.addWidget(self._steps_spin)
        steps_row.addStretch()
        gen_layout.addLayout(steps_row)

        seed_row = QHBoxLayout()
        seed_row.addWidget(QLabel("Seed"))
        self._seed_spin = QSpinBox()
        self._seed_spin.setRange(-1, 2147483647)
        self._seed_spin.setValue(-1)
        self._seed_spin.setSpecialValueText("Random")
        self._seed_spin.setObjectName("SpinBox")
        seed_row.addWidget(self._seed_spin)
        seed_row.addStretch()
        gen_layout.addLayout(seed_row)

        layout.addWidget(gen_group)

        layout.addStretch()

        # Progress
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setObjectName("ProgressBar")
        self._progress_bar.setVisible(False)
        layout.addWidget(self._progress_bar)

        self._progress_label = QLabel("")
        self._progress_label.setObjectName("StatusLabel")
        self._progress_label.setVisible(False)
        layout.addWidget(self._progress_label)

        # Run button
        self._run_btn = QPushButton("▶  Process")
        self._run_btn.setObjectName("RunButton")
        self._run_btn.setMinimumHeight(50)
        self._run_btn.clicked.connect(self._on_run)
        layout.addWidget(self._run_btn)

        # Stop button
        self._stop_btn = QPushButton("⏹  Stop")
        self._stop_btn.setObjectName("DangerButton")
        self._stop_btn.setMinimumHeight(40)
        self._stop_btn.clicked.connect(self._on_stop)
        self._stop_btn.setVisible(False)
        layout.addWidget(self._stop_btn)

    def _on_run(self):
        if self._processing:
            return
        params = self.get_parameters()
        self.process_requested.emit(params)

    def _on_stop(self):
        self.set_processing(False)

    def get_parameters(self) -> dict:
        mode_idx = self._mode_buttons.checkedId()
        return {
            "mode": self._mode_ids.get(mode_idx, "face_swap"),
            "identity_strength": self._identity_slider.value(),
            "realism_strength": self._realism_slider.value(),
            "restoration_strength": self._restoration_slider.value(),
            "blend_strength": self._blend_slider.value(),
            "num_steps": self._steps_spin.value(),
            "seed": self._seed_spin.value(),
        }

    def set_processing(self, active: bool):
        self._processing = active
        self._run_btn.setVisible(not active)
        self._stop_btn.setVisible(active)
        self._progress_bar.setVisible(active)
        self._progress_label.setVisible(active)
        if not active:
            self._progress_bar.setValue(0)
            self._progress_label.setText("")

    def update_progress(self, percent: int, message: str):
        self._progress_bar.setValue(percent)
        self._progress_label.setText(message)

    def set_enabled_controls(self, enabled: bool):
        for btn in self._mode_buttons.buttons():
            btn.setEnabled(enabled)
        for slider in [self._identity_slider, self._realism_slider,
                       self._restoration_slider, self._blend_slider]:
            slider.setEnabled(enabled)
