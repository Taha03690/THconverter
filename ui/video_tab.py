"""Video Converter tab."""
from __future__ import annotations
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QPushButton,
)

from core.converter import (
    AUDIO_CODECS, VIDEO_CODECS, build_video_args,
)
from core.media_info import MediaInfo
from ui.base_tab import BaseConverterTab


class VideoConverterTab(BaseConverterTab):
    def __init__(self, ffmpeg_mgr, settings):
        super().__init__(
            ffmpeg_mgr, settings,
            accept_hint="Drag & drop video files here",
        )
        self.build_settings_ui()

    def output_suffix(self) -> str:
        return self.format_combo.currentText()

    def build_settings_ui(self) -> None:
        s = self.settings_layout

        header = QLabel("Output settings")
        header.setObjectName("SectionLabel")
        s.addWidget(header)

        form = QFormLayout(); form.setSpacing(8)
        form.setContentsMargins(0, 0, 0, 0)

        # Format
        self.format_combo = QComboBox()
        self.format_combo.addItems(["mp4", "mkv", "mov"])
        self.format_combo.setCurrentText(self.settings.get("last_video_format", "mp4"))
        self.format_combo.currentTextChanged.connect(self._refresh_codecs)
        form.addRow("Output format", self.format_combo)

        # Quality
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["original", "high", "medium", "low", "custom"])
        self.quality_combo.setCurrentText(self.settings.get("default_quality", "high"))
        form.addRow("Quality", self.quality_combo)

        # Video codec
        self.vcodec_combo = QComboBox()
        form.addRow("Video codec", self.vcodec_combo)

        # Audio codec
        self.acodec_combo = QComboBox()
        form.addRow("Audio codec", self.acodec_combo)

        # Resolution
        self.res_combo = QComboBox()
        self.res_combo.addItems(
            ["original", "3840x2160", "2560x1440", "1920x1080", "1280x720", "854x480", "640x360"]
        )
        form.addRow("Resolution", self.res_combo)

        # FPS
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(["original", "24", "25", "30", "50", "60"])
        form.addRow("Frame rate", self.fps_combo)

        # Video bitrate
        self.vbitrate_edit = QLineEdit()
        self.vbitrate_edit.setPlaceholderText("e.g. 4M (leave empty = auto)")
        form.addRow("Video bitrate", self.vbitrate_edit)

        # Audio bitrate
        self.abitrate_combo = QComboBox()
        self.abitrate_combo.addItems(["64k", "96k", "128k", "160k", "192k", "256k", "320k"])
        self.abitrate_combo.setCurrentText("192k")
        form.addRow("Audio bitrate", self.abitrate_combo)

        # Output dir
        out_row = QHBoxLayout()
        self.outdir_edit = QLineEdit(self.settings.get("output_dir", ""))
        self.outdir_edit.setPlaceholderText("Empty = same folder as input")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._pick_outdir)
        out_row.addWidget(self.outdir_edit, 1); out_row.addWidget(browse)
        wrap = QFrame(); wrap.setLayout(out_row); out_row.setContentsMargins(0,0,0,0)
        form.addRow("Output folder", wrap)

        s.addLayout(form)

        self._refresh_codecs()

    def _pick_outdir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Output folder", self.outdir_edit.text())
        if d:
            self.outdir_edit.setText(d)
            self.settings.set("output_dir", d)

    def _refresh_codecs(self) -> None:
        fmt = self.format_combo.currentText()
        self.vcodec_combo.clear()
        self.vcodec_combo.addItems(VIDEO_CODECS.get(fmt, ["libx264"]))
        self.acodec_combo.clear()
        self.acodec_combo.addItems(AUDIO_CODECS.get(fmt, ["aac"]))

    def build_task_args(self, media: MediaInfo, output_path: str) -> list[str] | None:
        fmt = self.format_combo.currentText()
        quality = self.quality_combo.currentText()
        vcodec = self.vcodec_combo.currentText()
        acodec = self.acodec_combo.currentText()

        # safety: if user picked "copy" for video but format is not compatible
        if vcodec == "copy" and not media.has_video:
            vcodec = "libx264"

        args = build_video_args(
            out_format=fmt,
            quality=quality,
            video_codec=vcodec,
            audio_codec=acodec if media.has_audio else "none",
            resolution=self.res_combo.currentText(),
            fps=self.fps_combo.currentText(),
            video_bitrate=self.vbitrate_edit.text().strip(),
            audio_bitrate=self.abitrate_combo.currentText(),
            hw_accel=self.settings.get("hw_accel", "none"),
        )
        return args