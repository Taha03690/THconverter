"""Settings & About dialogs."""
from __future__ import annotations
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QFormLayout,
    QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QSpinBox, QVBoxLayout,
)

from core.settings import SettingsManager


class SettingsDialog(QDialog):
    settings_changed = Signal()

    def __init__(self, settings: SettingsManager, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Settings — THcnverter")
        self.setMinimumWidth(560)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Settings")
        title.setObjectName("Title")
        layout.addWidget(title)

        form_card = QFrame(); form_card.setObjectName("Card")
        form = QFormLayout(form_card)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(12)

        # Theme
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        self.theme_combo.setCurrentText(self.settings.get("theme", "dark"))
        form.addRow("Theme", self.theme_combo)

        # Accent
        accent_row = QHBoxLayout()
        self.accent_preview = QLabel()
        self.accent_preview.setFixedSize(28, 28)
        self.accent_preview.setStyleSheet(
            f"background:{self.settings.get('accent','#6C5CE7')}; border-radius:14px;"
        )
        pick_btn = QPushButton("Choose color…")
        pick_btn.clicked.connect(self._pick_accent)
        accent_row.addWidget(self.accent_preview)
        accent_row.addWidget(pick_btn)
        accent_row.addStretch(1)
        form.addRow("Accent color", self._wrap(accent_row))

        # Output dir
        out_row = QHBoxLayout()
        self.out_edit = QLineEdit(self.settings.get("output_dir", ""))
        self.out_edit.setPlaceholderText("Same folder as input when empty")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._pick_output)
        out_row.addWidget(self.out_edit, 1); out_row.addWidget(browse)
        form.addRow("Default output folder", self._wrap(out_row))

        # FFmpeg paths
        self.ffmpeg_edit = QLineEdit(self.settings.get("ffmpeg_path", ""))
        self.ffmpeg_edit.setPlaceholderText("Empty = auto-detect")
        ff_btn = QPushButton("Browse…"); ff_btn.clicked.connect(lambda: self._pick_bin(self.ffmpeg_edit))
        ff_row = QHBoxLayout(); ff_row.addWidget(self.ffmpeg_edit, 1); ff_row.addWidget(ff_btn)
        form.addRow("FFmpeg binary", self._wrap(ff_row))

        self.ffprobe_edit = QLineEdit(self.settings.get("ffprobe_path", ""))
        self.ffprobe_edit.setPlaceholderText("Empty = auto-detect")
        fp_btn = QPushButton("Browse…"); fp_btn.clicked.connect(lambda: self._pick_bin(self.ffprobe_edit))
        fp_row = QHBoxLayout(); fp_row.addWidget(self.ffprobe_edit, 1); fp_row.addWidget(fp_btn)
        form.addRow("FFprobe binary", self._wrap(fp_row))

        # Concurrency
        self.conc_spin = QSpinBox(); self.conc_spin.setRange(1, 8)
        self.conc_spin.setValue(int(self.settings.get("max_concurrent", 2)))
        form.addRow("Max simultaneous conversions", self.conc_spin)

        # HW accel
        self.hw_combo = QComboBox()
        self.hw_combo.addItems(["none", "auto", "nvenc", "vaapi", "qsv", "videotoolbox"])
        self.hw_combo.setCurrentText(self.settings.get("hw_accel", "none"))
        form.addRow("Hardware acceleration", self.hw_combo)

        # Overwrite
        self.overwrite_cb = QCheckBox("Overwrite existing output files without asking")
        self.overwrite_cb.setChecked(bool(self.settings.get("overwrite_output", False)))
        form.addRow("", self.overwrite_cb)

        layout.addWidget(form_card)

        # Buttons
        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel = QPushButton("Cancel"); cancel.clicked.connect(self.reject)
        save = QPushButton("Save"); save.setObjectName("Accent"); save.clicked.connect(self._save)
        btns.addWidget(cancel); btns.addWidget(save)
        layout.addLayout(btns)

    # ------------------------------------------------------------------
    def _wrap(self, layout) -> QFrame:
        w = QFrame(); w.setLayout(layout); layout.setContentsMargins(0, 0, 0, 0)
        return w

    def _pick_accent(self) -> None:
        c = QColorDialog.getColor(QColor(self.settings.get("accent", "#6C5CE7")), self)
        if c.isValid():
            self.accent_preview.setStyleSheet(
                f"background:{c.name()}; border-radius:14px;"
            )
            self._new_accent = c.name()

    def _pick_output(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Choose output folder", self.out_edit.text())
        if d:
            self.out_edit.setText(d)

    def _pick_bin(self, edit: QLineEdit) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Select binary")
        if f:
            edit.setText(f)

    def _save(self) -> None:
        self.settings.update({
            "theme": self.theme_combo.currentText(),
            "accent": getattr(self, "_new_accent", self.settings.get("accent", "#6C5CE7")),
            "output_dir": self.out_edit.text().strip(),
            "ffmpeg_path": self.ffmpeg_edit.text().strip(),
            "ffprobe_path": self.ffprobe_edit.text().strip(),
            "max_concurrent": self.conc_spin.value(),
            "hw_accel": self.hw_combo.currentText(),
            "overwrite_output": self.overwrite_cb.isChecked(),
        })
        self.settings_changed.emit()
        self.accept()


# ----------------------------------------------------------------------
class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About THcnverter")
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 24)
        layout.setSpacing(10)

        title = QLabel("THcnverter")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:32px; font-weight:800; color:#6C5CE7; letter-spacing:2px;")
        layout.addWidget(title)

        sub = QLabel("Professional Multimedia Converter")
        sub.setAlignment(Qt.AlignCenter)
        sub.setObjectName("Dim")
        layout.addWidget(sub)

        layout.addSpacing(10)

        info = QLabel(
            "Version 1.0.0\n\n"
            "Built with Python 3.11+, PySide6 and FFmpeg.\n"
            "Real progress monitoring, hardware acceleration,\n"
            "and portable FFmpeg integration.\n\n"
            "FFmpeg is © its respective authors — LGPL/GPL.\n"
            "See https://ffmpeg.org/legal.html for license details."
        )
        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)
        info.setObjectName("Dim")
        layout.addWidget(info)

        layout.addStretch(1)

        ok = QPushButton("Close"); ok.setObjectName("Accent"); ok.clicked.connect(self.accept)
        layout.addWidget(ok)