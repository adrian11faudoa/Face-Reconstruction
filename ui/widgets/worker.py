"""
Processing Worker Thread
Runs the pipeline in a background QThread to keep the UI responsive.
"""

import logging
from typing import Optional

from PySide6.QtCore import QThread, Signal, QObject, Slot

logger = logging.getLogger(__name__)


class ProcessWorker(QObject):
    """Worker that runs the processing pipeline in a background thread."""

    progress = Signal(int, str)       # percent, message
    finished = Signal(object)         # ProcessResult
    error = Signal(str)

    def __init__(self, pipeline, request, parent=None):
        super().__init__(parent)
        self._pipeline = pipeline
        self._request = request
        self._cancelled = False

    @Slot()
    def run(self):
        """Execute the pipeline. Called from a QThread."""
        try:
            result = self._pipeline.process(
                self._request,
                progress_callback=lambda pct, msg: self.progress.emit(pct, msg),
            )
            if not self._cancelled:
                self.finished.emit(result)
        except Exception as e:
            logger.exception("Worker error: %s", e)
            self.error.emit(str(e))

    def cancel(self):
        self._cancelled = True


class ProcessingManager(QObject):
    """
    Manages background processing thread.
    Provides start/cancel interface for the UI.
    """

    progress_updated = Signal(int, str)
    processing_finished = Signal(object)   # ProcessResult
    processing_error = Signal(str)

    def __init__(self, pipeline, parent=None):
        super().__init__(parent)
        self._pipeline = pipeline
        self._thread: Optional[QThread] = None
        self._worker: Optional[ProcessWorker] = None

    def start(self, request):
        """Start processing in background thread."""
        if self._thread is not None and self._thread.isRunning():
            logger.warning("Processing already running")
            return

        self._thread = QThread()
        self._worker = ProcessWorker(self._pipeline, request)
        self._worker.moveToThread(self._thread)

        # Wire signals
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.progress_updated)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)

        # Stop thread when worker is done (either path)
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)

        # Clean up Python references AFTER thread has stopped
        # (deleteLater schedules C++ deletion; we null our refs in _on_thread_done)
        self._thread.finished.connect(self._on_thread_done)

        self._thread.start()
        logger.info("Processing thread started")

    def cancel(self):
        """Cancel ongoing processing."""
        if self._worker:
            self._worker.cancel()
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(3000)
            # _on_thread_done will fire via finished signal
        logger.info("Processing cancelled")

    @Slot()
    def _on_thread_done(self):
        """Called when the QThread finishes — safe to null references and schedule deletion."""
        thread = self._thread
        worker = self._worker
        # Null Python refs BEFORE deleteLater so is_running() won't touch a dead object
        self._thread = None
        self._worker = None
        if worker is not None:
            worker.deleteLater()
        if thread is not None:
            thread.deleteLater()
        logger.debug("Worker thread cleaned up")

    def _on_finished(self, result):
        self.processing_finished.emit(result)

    def _on_error(self, msg: str):
        self.processing_error.emit(msg)

    def is_running(self) -> bool:
        """Safe check — returns False if thread is None or not running."""
        return self._thread is not None and self._thread.isRunning()
