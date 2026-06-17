#!/usr/bin/env python3
"""
Face Reconstruction Studio
A professional AI-powered face reconstruction and identity-preserving editing tool.
"""

import sys
import logging
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(ROOT / "logs" / "app.log", mode="a"),
    ],
)

(ROOT / "logs").mkdir(exist_ok=True)
logger = logging.getLogger("FRS")


def main():
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QIcon

    from ui.main_window import MainWindow
    from config.settings import AppSettings

    # High-DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Face Reconstruction Studio")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("FRS")

    # Apply stylesheet
    qss_path = ROOT / "assets" / "style.qss"
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text())

    settings = AppSettings()
    window = MainWindow(settings)
    window.show()

    logger.info("Face Reconstruction Studio started.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
