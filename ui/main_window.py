"""
Main Window
Primary application window with 4-panel layout.
"""

import logging
from pathlib import Path
from typing import Optional, List
import numpy as np

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QSplitter, QStatusBar, QMessageBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence

from ui.panels import ReferencePanel, TargetImagePanel, PreviewPanel, ControlsPanel
from ui.dialogs import ExportDialog
from ui.widgets import ProcessingManager
from core.pipeline import ProcessingPipeline, ProcessRequest, ProcessMode

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """
    Main application window.
    
    Layout:
    ┌─────────────────────────────────────────────────────┐
    │  Menu Bar                                           │
    ├──────────┬──────────────┬──────────────┬───────────┤
    │ Reference│ Target Image │ Preview      │ Controls  │
    │  Photos  │              │ Before/After │ & Sliders │
    │          │              │              │           │
    │ Gallery  │ Zoom/Pan     │ Comparison   │ Run Btn   │
    └──────────┴──────────────┴──────────────┴───────────┘
    │  Status Bar                                         │
    └─────────────────────────────────────────────────────┘
    """

    def __init__(self, settings=None):
        super().__init__()
        self.settings = settings
        self._result_image: Optional[np.ndarray] = None
        self._pipeline: Optional[ProcessingPipeline] = None
        self._manager: Optional[ProcessingManager] = None

        self.setWindowTitle("Face Reconstruction Studio")
        self.setMinimumSize(1200, 750)

        ui_cfg = settings.ui if settings else None
        if ui_cfg:
            self.resize(ui_cfg.window_width, ui_cfg.window_height)
        else:
            self.resize(1400, 900)

        self._build_ui()
        self._build_menu()
        self._connect_signals()
        self._init_pipeline()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(0)

        # Horizontal splitter for four panels
        splitter = QSplitter(Qt.Horizontal)
        splitter.setObjectName("MainSplitter")
        splitter.setChildrenCollapsible(False)

        # Left panel: reference images (fixed narrow)
        self._ref_panel = ReferencePanel()
        self._ref_panel.setMinimumWidth(180)
        self._ref_panel.setMaximumWidth(280)
        splitter.addWidget(self._ref_panel)

        # Center-left: target image
        self._target_panel = TargetImagePanel()
        self._target_panel.setMinimumWidth(300)
        splitter.addWidget(self._target_panel)

        # Center-right: preview
        self._preview_panel = PreviewPanel()
        self._preview_panel.setMinimumWidth(300)
        splitter.addWidget(self._preview_panel)

        # Right panel: controls (fixed width)
        self._controls_panel = ControlsPanel()
        self._controls_panel.setFixedWidth(260)
        splitter.addWidget(self._controls_panel)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 2)
        splitter.setStretchFactor(2, 2)
        splitter.setStretchFactor(3, 0)

        root_layout.addWidget(splitter)

        # Status bar
        self._status_bar = QStatusBar()
        self._status_bar.setObjectName("StatusBar")
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("Ready  ·  Load reference photos and a target image to begin.")

    def _build_menu(self):
        menu_bar = self.menuBar()

        # File menu
        file_menu = menu_bar.addMenu("File")
        open_target = QAction("Open Target Image…", self)
        open_target.setShortcut(QKeySequence.Open)
        open_target.triggered.connect(self._target_panel._browse_image)
        file_menu.addAction(open_target)

        add_refs = QAction("Add Reference Photos…", self)
        add_refs.triggered.connect(self._ref_panel._browse_images)
        file_menu.addAction(add_refs)

        file_menu.addSeparator()
        export_action = QAction("Export Result…", self)
        export_action.setShortcut(QKeySequence.Save)
        export_action.triggered.connect(self._export_result)
        file_menu.addAction(export_action)

        file_menu.addSeparator()
        quit_action = QAction("Quit", self)
        quit_action.setShortcut(QKeySequence.Quit)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # View menu
        view_menu = menu_bar.addMenu("View")
        fit_action = QAction("Fit Target Image", self)
        fit_action.setShortcut("F")
        fit_action.triggered.connect(self._target_panel._fit_view)
        view_menu.addAction(fit_action)

        # Help menu
        help_menu = menu_bar.addMenu("Help")
        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _connect_signals(self):
        self._ref_panel.images_changed.connect(self._on_references_changed)
        self._target_panel.image_loaded.connect(self._on_target_loaded)
        self._controls_panel.process_requested.connect(self._on_process_requested)
        self._preview_panel.export_requested.connect(self._export_result_image)

    def _init_pipeline(self):
        """Initialize the processing pipeline (lazy)."""
        try:
            self._pipeline = ProcessingPipeline(settings=self.settings)
            self._manager = ProcessingManager(self._pipeline)
            self._manager.progress_updated.connect(self._on_progress)
            self._manager.processing_finished.connect(self._on_processing_done)
            self._manager.processing_error.connect(self._on_processing_error)
            logger.info("Pipeline initialized")
        except Exception as e:
            logger.error("Pipeline init failed: %s", e)
            self._status_bar.showMessage(f"⚠ Pipeline error: {e}")

    def _on_references_changed(self, images: List[np.ndarray]):
        n = len(images)
        if n:
            self._status_bar.showMessage(f"✓ {n} reference photo(s) loaded")
        else:
            self._status_bar.showMessage("Reference photos cleared")

    def _on_target_loaded(self, image: np.ndarray, path: str):
        self._preview_panel.set_original(image)
        fname = Path(path).name
        self._status_bar.showMessage(f"✓ Target loaded: {fname}")

    def _on_process_requested(self, params: dict):
        ref_images = self._ref_panel.get_images()
        target_image = self._target_panel.get_image()

        if not ref_images:
            QMessageBox.warning(self, "Missing Input",
                                "Please add at least one reference photo.")
            return

        if target_image is None:
            QMessageBox.warning(self, "Missing Input",
                                "Please load a target image.")
            return

        if self._pipeline is None:
            QMessageBox.critical(self, "Error", "Processing pipeline not initialized.")
            return

        mode_map = {
            "face_swap": ProcessMode.FACE_SWAP,
            "reconstruction": ProcessMode.RECONSTRUCTION,
            "full_generation": ProcessMode.FULL_GENERATION,
        }

        request = ProcessRequest(
            target_image=target_image,
            reference_images=ref_images,
            mode=mode_map[params["mode"]],
            identity_strength=params["identity_strength"],
            realism_strength=params["realism_strength"],
            restoration_strength=params["restoration_strength"],
            blend_strength=params["blend_strength"],
            num_steps=params["num_steps"],
            seed=params["seed"],
        )

        self._controls_panel.set_processing(True)
        self._controls_panel.set_enabled_controls(False)
        self._status_bar.showMessage("Processing…")

        if self._manager:
            self._manager.start(request)

    def _on_progress(self, percent: int, message: str):
        self._controls_panel.update_progress(percent, message)
        self._status_bar.showMessage(f"[{percent}%] {message}")

    def _on_processing_done(self, result):
        self._controls_panel.set_processing(False)
        self._controls_panel.set_enabled_controls(True)

        if result.success:
            self._result_image = result.result_image
            self._preview_panel.set_result(result.result_image)
            self._preview_panel.set_metrics(result.metrics)

            if result.metrics:
                score = int(result.metrics.overall * 100)
                self._status_bar.showMessage(
                    f"✓ Processing complete — Overall score: {score}%"
                )
            else:
                self._status_bar.showMessage("✓ Processing complete")
        else:
            self._status_bar.showMessage(f"✗ Failed: {result.error}")
            QMessageBox.critical(self, "Processing Failed",
                                 f"Error: {result.error}")

    def _on_processing_error(self, msg: str):
        self._controls_panel.set_processing(False)
        self._controls_panel.set_enabled_controls(True)
        self._status_bar.showMessage(f"✗ Error: {msg}")
        QMessageBox.critical(self, "Error", msg)

    def _export_result(self):
        img = self._result_image or self._preview_panel.get_result()
        if img is None:
            QMessageBox.information(self, "Nothing to Export",
                                    "Process an image first.")
            return
        self._export_result_image(img)

    def _export_result_image(self, image: np.ndarray):
        target_path = self._target_panel.get_path() or ""
        stem = Path(target_path).stem if target_path else "result"
        suggested = f"{stem}_reconstructed"
        dlg = ExportDialog(image, suggested_name=suggested, parent=self)
        dlg.setObjectName("ExportDialog")
        dlg.exec()

    def _show_about(self):
        QMessageBox.about(
            self,
            "About Face Reconstruction Studio",
            "<h3>Face Reconstruction Studio v1.0</h3>"
            "<p>AI-powered face replacement, reconstruction, and generation.</p>"
            "<p>Supports InsightFace, Stable Diffusion, GFPGAN, CodeFormer.</p>"
            "<p>Runs fully locally — no cloud services required.</p>"
        )

    def closeEvent(self, event):
        if self._manager and self._manager.is_running():
            reply = QMessageBox.question(
                self, "Processing Running",
                "Processing is still running. Quit anyway?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                event.ignore()
                return
            self._manager.cancel()

        if self.settings:
            self.settings.ui.window_width = self.width()
            self.settings.ui.window_height = self.height()
            self.settings.save()

        event.accept()
