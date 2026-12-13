"""Animated, honest splash screen that runs real init steps."""
from __future__ import annotations
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication, QLabel, QProgressBar, QVBoxLayout, QWidget,
)

from core.ffmpeg_manager import FFmpegManager
from core.settings import SettingsManager


class _InitWorker(QThread):
    step        = Signal(int, str)      # index, message
    finished_ok = Signal(bool, str)     # success, error

    def __init__(self, ffmpeg_mgr: FFmpegManager, settings: SettingsManager):
        super().__init__()
        self.ffmpeg_mgr = ffmpeg_mgr
        self.settings = settings

    def run(self) -> None:
        try:
            self.step.emit(0, "Initializing application...")
            QThread.msleep(60)

            self.step.emit(1, "Loading configuration...")
            self.settings.load()
            QThread.msleep(50)

            self.step.emit(2, "Detecting operating system...")
            self.ffmpeg_mgr.detect_os()
            QThread.msleep(50)

            self.step.emit(3, "Detecting CPU architecture...")
            self.ffmpeg_mgr.detect_arch()
            QThread.msleep(50)

            self.step.emit(4, "Locating FFmpeg...")
            self.ffmpeg_mgr.find_ffmpeg()
            QThread.msleep(50)

            self.step.emit(5, "Locating FFprobe...")
            self.ffmpeg_mgr.find_ffprobe()
            QThread.msleep(50)

            self.step.emit(6, "Checking multimedia capabilities...")
            self.ffmpeg_mgr.check_capabilities()
            QThread.msleep(50)

            self.step.emit(7, "Initializing interface...")
            QThread.msleep(60)

            self.step.emit(8, "Application ready.")
            QThread.msleep(100)

            if self.ffmpeg_mgr.ffmpeg_path and self.ffmpeg_mgr.ffprobe_path:
                self.finished_ok.emit(True, "")
            else:
                self.finished_ok.emit(
                    False,
                    "FFmpeg/FFprobe not found.\n\n"
                    "Place them inside binaries/<os>/<arch>/ OR set custom paths in Settings.\n"
                    "The app will still open, but conversions will fail until fixed.",
                )
        except Exception as e:
            self.finished_ok.emit(False, f"Initialization error: {e}")

    def center_on_screen(self) -> None:
        """Center the splash window on the primary screen."""
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + (geo.height() - self.height()) // 2
        self.move(x, y)
        
class SplashScreen(QWidget):
    finished = Signal(bool, str)

    STEPS = [
        "Initializing application...",
        "Loading configuration...",
        "Detecting operating system...",
        "Detecting CPU architecture...",
        "Locating FFmpeg...",
        "Locating FFprobe...",
        "Checking multimedia capabilities...",
        "Initializing interface...",
        "Application ready.",
    ]


    



    def __init__(self, ffmpeg_mgr: FFmpegManager, settings: SettingsManager,
                 icon_pixmap: QPixmap | None = None):
        super().__init__()
        self.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(560, 340)
        self.setStyleSheet("""
            QWidget { background: #0f1020; color: #ecedf7; }
            QLabel { color: #ecedf7; }
            QProgressBar {
                background: #20223a; border: 1px solid #2f3150;
                border-radius: 6px; text-align: center; color: #ecedf7;
                font-size: 11px; font-weight: 700; min-height: 14px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #6C5CE7, stop:1 #8b7bff);
                border-radius: 6px;
            }
        """)

        self._icon_pm = icon_pixmap

        layout = QVBoxLayout(self)
        layout.setContentsMargins(46, 36, 46, 30)
        layout.setSpacing(14)

        title = QLabel("THconverter")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:34px; font-weight:800; letter-spacing:3px; color:#6C5CE7;")
        layout.addWidget(title)

        subtitle = QLabel("Professional Multimedia Converter")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("font-size:13px; color:#9a9cb8;")
        layout.addWidget(subtitle)

        layout.addSpacing(18)

        self.message_label = QLabel(self.STEPS[0])
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setStyleSheet("font-size:12px; color:#ecedf7;")
        layout.addWidget(self.message_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, len(self.STEPS))
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setFormat("%v / %m")
        layout.addWidget(self.progress)

        layout.addStretch(1)

        version = QLabel("Version 1.0.0")
        version.setAlignment(Qt.AlignCenter)
        version.setStyleSheet("font-size:11px; color:#6c6e8c;")
        layout.addWidget(version)

        self._worker: _InitWorker | None = None

    # ------------------------------------------------------------------
    def start_init(self) -> None:
        self._worker = _InitWorker(self._ffmpeg_mgr, self._settings) if hasattr(self, "_ffmpeg_mgr") else None
        # ^ placeholder; real worker created in set_managers

    def set_managers(self, ffmpeg_mgr: FFmpegManager, settings: SettingsManager) -> None:
        self._ffmpeg_mgr = ffmpeg_mgr
        self._settings = settings
        self._worker = _InitWorker(ffmpeg_mgr, settings)
        self._worker.step.connect(self._on_step)
        self._worker.finished_ok.connect(self._on_finished)
        self._worker.start()

    def _on_step(self, idx: int, msg: str) -> None:
        self.message_label.setText(msg)
        self.progress.setValue(idx + 1)

    def _on_finished(self, success: bool, error: str) -> None:
        QTimer.singleShot(200, lambda: self._emit_finished(success, error))

    def _emit_finished(self, success: bool, error: str) -> None:
        self.finished.emit(success, error)
        self.close()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#0f1020"))
        painter.end()