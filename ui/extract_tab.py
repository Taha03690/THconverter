"""Video → Audio extraction tab."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton,
)

from core.converter import build_extract_args
from core.media_info import MediaInfo
from ui.base_tab import BaseConverterTab


class ExtractAudioTab(BaseConverterTab):
    def __init__(self, ffmpeg_mgr, settings):
        super().__init__(
            ffmpeg_mgr, settings,
            accept_hint="Drag & drop video files here",
        )
        self.build_settings_ui()

    def output_suffix(self) -> str:
        return self.format_combo.currentText()

    def prepare_for_convert(self, media: MediaInfo):
        if not media.has_audio:
            return "No audio stream in this video."
        return None

    def build_settings_ui(self) -> None:
        s = self.settings_layout

        header = QLabel("Extraction settings")
        header.setObjectName("SectionLabel")
        s.addWidget(header)

        form = QFormLayout(); form.setSpacing(8)
        form.setContentsMargins(0, 0, 0, 0)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["mp3", "wav", "flac"])
        self.format_combo.setCurrentText(self.settings.get("last_extract_format", "mp3"))
        form.addRow("Output format", self.format_combo)

        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["96k", "128k", "160k", "192k", "256k", "320k"])
        self.bitrate_combo.setCurrentText("192k")
        form.addRow("Audio bitrate", self.bitrate_combo)

        self.sample_combo = QComboBox()
        self.sample_combo.addItems(["original", "22050", "44100", "48000", "96000"])
        form.addRow("Sample rate", self.sample_combo)

        self.metadata_cb = QCheckBox("Preserve metadata")
        self.metadata_cb.setChecked(bool(self.settings.get("preserve_metadata", True)))
        form.addRow("", self.metadata_cb)

        out_row = QHBoxLayout()
        self.outdir_edit = QLineEdit(self.settings.get("output_dir", ""))
        self.outdir_edit.setPlaceholderText("Empty = same folder as input")
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._pick_outdir)
        out_row.addWidget(self.outdir_edit, 1); out_row.addWidget(browse)
        wrap = QFrame(); wrap.setLayout(out_row); out_row.setContentsMargins(0,0,0,0)
        form.addRow("Output folder", wrap)

        s.addLayout(form)

    def _pick_outdir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Output folder", self.outdir_edit.text())
        if d:
            self.outdir_edit.setText(d)
            self.settings.set("output_dir", d)

    def build_task_args(self, media: MediaInfo, output_path: str) -> list[str] | None:
        # Choose first audio stream (caller may warn if multiple tracks)
        if not media.audio_streams:
            return None
        stream = media.audio_streams[0]
        if len(media.audio_streams) > 1:
            # Non-blocking info – converting first track
            pass
        return build_extract_args(
            out_format=self.format_combo.currentText(),
            audio_stream_index=stream.index,
            bitrate=self.bitrate_combo.currentText(),
            sample_rate=self.sample_combo.currentText(),
            preserve_metadata=self.metadata_cb.isChecked(),
        )