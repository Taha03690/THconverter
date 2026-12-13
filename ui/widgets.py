"""Reusable widgets: drop zone, file card, task/progress card."""
from __future__ import annotations
from pathlib import Path
from typing import Iterable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from core.converter import ConversionTask
from core.media_info import MediaInfo


def human_size(num: int) -> str:
    if num <= 0:
        return "-"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024:
            return f"{num:.1f} {unit}" if unit != "B" else f"{num} B"
        num /= 1024
    return f"{num:.1f} PB"


def human_duration(sec: float) -> str:
    if sec <= 0:
        return "-"
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


# ----------------------------------------------------------------------
class DropZone(QFrame):
    files_dropped = Signal(list)         # list[str] file paths
    folder_dropped = Signal(str)

    def __init__(self, accept_hint: str = "Drag & drop media files here"):
        super().__init__()
        self.setObjectName("Card")
        self.setAcceptDrops(True)
        self.setMinimumHeight(130)
        self._hint = accept_hint
        self._hovering = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(6)

        self.icon = QLabel("⬇")
        self.icon.setAlignment(Qt.AlignCenter)
        self.icon.setStyleSheet("font-size:34px; color:#6C5CE7;")
        layout.addWidget(self.icon)

        self.text = QLabel(accept_hint)
        self.text.setAlignment(Qt.AlignCenter)
        self.text.setStyleSheet("font-size:15px; font-weight:600;")
        layout.addWidget(self.text)

        self.sub = QLabel("or use the buttons below — multiple files & folders supported")
        self.sub.setAlignment(Qt.AlignCenter)
        self.sub.setObjectName("Dim")
        self.sub.setStyleSheet("font-size:12px;")
        layout.addWidget(self.sub)

        self._refresh_style()

    def _refresh_style(self) -> None:
        color = "#6C5CE7" if self._hovering else ""
        self.setStyleSheet(f"QFrame#Card {{ border: 2px dashed {'#6C5CE7' if self._hovering else '#2f3150'}; }}")

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            self._hovering = True
            self._refresh_style()
            e.acceptProposedAction()

    def dragLeaveEvent(self, e) -> None:
        self._hovering = False
        self._refresh_style()

    def dropEvent(self, e) -> None:
        self._hovering = False
        self._refresh_style()
        paths: list[str] = []
        folders: list[str] = []
        for url in e.mimeData().urls():
            p = url.toLocalFile()
            if not p:
                continue
            if Path(p).is_dir():
                folders.append(p)
            elif Path(p).is_file():
                paths.append(p)
        if folders:
            for f in folders:
                self.folder_dropped.emit(f)
        if paths:
            self.files_dropped.emit(paths)
        e.acceptProposedAction()


# ----------------------------------------------------------------------
class FileCard(QFrame):
    remove_requested = Signal(str)

    def __init__(self, path: str, info: MediaInfo | None, extra_note: str = ""):
        super().__init__()
        self.path = path
        self.setObjectName("SubCard")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)

        name_label = QLabel(Path(path).name)
        name_label.setStyleSheet("font-weight:700; font-size:13px;")
        name_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        details = _format_details(info)
        if extra_note:
            details = (details + "  •  " + extra_note) if details else extra_note
        info_label = QLabel(details)
        info_label.setObjectName("Dim")
        info_label.setStyleSheet("font-size:11px;")

        remove_btn = QPushButton("✕")
        remove_btn.setObjectName("IconButton")
        remove_btn.setFixedSize(28, 28)
        remove_btn.setToolTip("Remove")
        remove_btn.clicked.connect(lambda: self.remove_requested.emit(self.path))

        layout.addWidget(name_label, 1)
        layout.addWidget(info_label)
        layout.addWidget(remove_btn)


def _format_details(info: MediaInfo | None) -> str:
    if info is None:
        return "unreadable"
    parts = []
    if info.video_stream:
        parts.append(f"{info.resolution} • {info.fps_str} fps • {info.video_stream.codec_name}")
    if info.audio_streams:
        codecs = "/".join(sorted({s.codec_name for s in info.audio_streams}))
        parts.append(f"audio: {codecs} ({len(info.audio_streams)})")
    parts.append(f"{human_size(info.size)} • {human_duration(info.duration)}")
    return "  •  ".join(parts)


# ----------------------------------------------------------------------
class TaskCard(QFrame):
    cancel_requested = Signal(str)
    retry_requested = Signal(str)

    def __init__(self, task: ConversionTask):
        super().__init__()
        self.task = task
        self.setObjectName("Card")
        self.setMinimumHeight(96)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(6)

        top = QHBoxLayout()
        self.name = QLabel(Path(task.output_path).name)
        self.name.setStyleSheet("font-weight:700; font-size:13px;")
        self.status = QLabel("Queued")
        self.status.setObjectName("Dim")
        self.status.setStyleSheet("font-size:11px;")
        top.addWidget(self.name, 1)
        top.addWidget(self.status)
        layout.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setFormat("%p%")
        layout.addWidget(self.bar)

        bottom = QHBoxLayout()
        self.meta = QLabel(f"{human_duration(task.duration)} total")
        self.meta.setObjectName("Faint")
        self.meta.setStyleSheet("font-size:11px;")
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("Danger")
        self.cancel_btn.setFixedHeight(26)
        self.cancel_btn.clicked.connect(lambda: self.cancel_requested.emit(self.task.id))
        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setFixedHeight(26)
        self.retry_btn.setVisible(False)
        self.retry_btn.clicked.connect(lambda: self.retry_requested.emit(self.task.id))
        self.open_btn = QPushButton("Open folder")
        self.open_btn.setFixedHeight(26)
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self._open_folder)

        bottom.addWidget(self.meta, 1)
        bottom.addWidget(self.open_btn)
        bottom.addWidget(self.retry_btn)
        bottom.addWidget(self.cancel_btn)
        layout.addLayout(bottom)

    def _open_folder(self) -> None:
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        folder = str(Path(self.task.output_path).parent)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def update_progress(self, pct: float, speed: str, elapsed: int, eta: int) -> None:
        self.bar.setValue(int(pct))
        self.status.setText(f"Running • {speed or '...'} • {int(pct)}%")
        self.meta.setText(
            f"elapsed {elapsed}s • eta {eta}s • speed {speed or '-'}"
        )

    def mark_done(self, ok: bool, msg: str) -> None:
        self.cancel_btn.setVisible(False)
        if ok:
            self.bar.setValue(100)
            self.status.setText("✓ Completed")
            self.status.setStyleSheet("font-size:11px; color:#22c55e; font-weight:700;")
            self.open_btn.setVisible(True)
        else:
            if "cancel" in msg.lower():
                self.status.setText("✕ Cancelled")
                self.status.setStyleSheet("font-size:11px; color:#f59e0b; font-weight:700;")
            else:
                self.status.setText("✕ Failed")
                self.status.setStyleSheet("font-size:11px; color:#ef4444; font-weight:700;")
            self.meta.setText(msg.splitlines()[-1][:160])
            self.retry_btn.setVisible(True)