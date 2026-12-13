"""THcnverter main window."""
from __future__ import annotations
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from core.ffmpeg_manager import FFmpegManager
from core.settings import SettingsManager
from ui.dialogs import AboutDialog, SettingsDialog
from ui.theme import build_stylesheet
from ui.video_tab import VideoConverterTab
from ui.audio_tab import AudioConverterTab
from ui.extract_tab import ExtractAudioTab


class MainWindow(QMainWindow):
    def __init__(self, settings: SettingsManager, ffmpeg_mgr: FFmpegManager,
                 icon_path: Optional[Path] = None):
        super().__init__()
        self.settings = settings
        self.ffmpeg_mgr = ffmpeg_mgr
        self.setWindowTitle("THconverter | Multimedia Converter")
        self.resize(1280, 780)
        if icon_path and Path(icon_path).exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self._build_ui()
        self._apply_theme()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ---------- Top navigation bar ----------
        topbar = QFrame(); topbar.setObjectName("TopBar")
        topbar.setFixedHeight(72)
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(20, 8, 20, 8)
        tb.setSpacing(16)

        brand = QHBoxLayout()
        brand.setSpacing(2)
        a = QLabel("TH"); a.setObjectName("BrandAccent")
        b = QLabel("converter"); b.setObjectName("Brand")
        brand.addWidget(a); brand.addWidget(b)
        brand_w = QWidget(); brand_w.setLayout(brand)
        tb.addWidget(brand_w)

        tb.addStretch(1)

        # Tabs
        self.tab_buttons: list[QPushButton] = []
        for text in ["VIDEO CONVERTER", "AUDIO CONVERTER", "VIDEO → AUDIO"]:
            btn = QPushButton(text)
            btn.setObjectName("Tab")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, b=btn: self._switch_tab(b))
            tb.addWidget(btn)
            self.tab_buttons.append(btn)
        self.tab_buttons[0].setChecked(True)

        tb.addStretch(1)

        # Right action buttons
        self.theme_btn = QPushButton("☀" if self.settings.get("theme") == "dark" else "☾")
        self.theme_btn.setObjectName("IconButton")
        self.theme_btn.setFixedSize(36, 36)
        self.theme_btn.setToolTip("Toggle theme")
        self.theme_btn.clicked.connect(self._toggle_theme)
        tb.addWidget(self.theme_btn)

        settings_btn = QPushButton("⚙")
        settings_btn.setObjectName("IconButton")
        settings_btn.setFixedSize(36, 36)
        settings_btn.setToolTip("Settings")
        settings_btn.clicked.connect(self._open_settings)
        tb.addWidget(settings_btn)

        about_btn = QPushButton("ℹ")
        about_btn.setObjectName("IconButton")
        about_btn.setFixedSize(36, 36)
        about_btn.setToolTip("About")
        about_btn.clicked.connect(self._open_about)
        tb.addWidget(about_btn)

        layout.addWidget(topbar)

        # ---------- Stacked tabs ----------
        self.stack = QStackedWidget()
        self.video_tab = VideoConverterTab(self.ffmpeg_mgr, self.settings)
        self.audio_tab = AudioConverterTab(self.ffmpeg_mgr, self.settings)
        self.extract_tab = ExtractAudioTab(self.ffmpeg_mgr, self.settings)
        self.stack.addWidget(self.video_tab)
        self.stack.addWidget(self.audio_tab)
        self.stack.addWidget(self.extract_tab)
        layout.addWidget(self.stack, 1)

    # ------------------------------------------------------------------
    def _switch_tab(self, btn: QPushButton) -> None:
        for b in self.tab_buttons:
            b.setChecked(b is btn)
        idx = self.tab_buttons.index(btn)
        self.stack.setCurrentIndex(idx)

    # ------------------------------------------------------------------
    def _apply_theme(self) -> None:
        mode = self.settings.get("theme", "dark")
        accent = self.settings.get("accent", "#6C5CE7")
        self.setStyleSheet(build_stylesheet(mode, accent))
        self.theme_btn.setText("☀" if mode == "dark" else "☾")

    def _toggle_theme(self) -> None:
        current = self.settings.get("theme", "dark")
        self.settings.set("theme", "light" if current == "dark" else "dark")
        self._apply_theme()

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self.settings, self)
        dlg.settings_changed.connect(self._on_settings_changed)
        dlg.exec()

    def _on_settings_changed(self) -> None:
        self._apply_theme()
        # reload ffmpeg with any custom paths
        self.ffmpeg_mgr.find_ffmpeg()
        self.ffmpeg_mgr.find_ffprobe()
        self.ffmpeg_mgr.check_capabilities()

    def _open_about(self) -> None:
        AboutDialog(self).exec()