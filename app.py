"""THcnoverter — entry point."""
from __future__ import annotations
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox

# ---- path bootstrapping so imports work from any cwd ----
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.ffmpeg_manager import FFmpegManager
from core.settings import SettingsManager
from ui.main_window import MainWindow
from ui.splash import SplashScreen


def ensure_icon() -> Path:
    """Generate a simple icon.ico if it doesn't already exist."""
    icon_path = ROOT / "icon.ico"
    if icon_path.exists():
        return icon_path
    try:
        pm = QPixmap(256, 256)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#6C5CE7"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, 256, 256, 56, 56)
        p.setPen(QColor("#ffffff"))
        f = QFont("Segoe UI", 90, QFont.Bold)
        p.setFont(f)
        p.drawText(pm.rect(), Qt.AlignCenter, "TH")
        p.end()
        # Save as PNG (Qt reliably writes PNG).  We'll keep name "icon.ico"
        # since QIcon loads PNG data regardless of extension.
        pm.save(str(icon_path), "PNG")
    except Exception:
        pass
    return icon_path


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("THconverter")
    app.setOrganizationName("THconverter")
    app.setApplicationVersion("1.0.0")

    icon_path = ensure_icon()
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    settings = SettingsManager()
    ffmpeg_mgr = FFmpegManager(settings)

    # Splash & async initialization
    splash = SplashScreen(ffmpeg_mgr, settings)
    splash.set_managers(ffmpeg_mgr, settings)

    def launch_main(success: bool, error: str) -> None:
        window = MainWindow(settings, ffmpeg_mgr, icon_path)
        window.show()
        app._main_window = window  # keep reference

        if not success:
            QTimer.singleShot(300, lambda: QMessageBox.warning(
                window,
                "THconverter — Missing binaries",
                error,
            ))


    splash.finished.connect(launch_main)
    splash.show()
    # Center splash on primary screen
    from PySide6.QtWidgets import QApplication as _QApp
    _screen = _QApp.primaryScreen()
    if _screen is not None:
        _geo = _screen.availableGeometry()
        splash.move(
            _geo.x() + (_geo.width() - splash.width()) // 2,
            _geo.y() + (_geo.height() - splash.height()) // 2,
        )
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())