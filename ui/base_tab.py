"""Shared base class for the three converter tabs."""
from __future__ import annotations
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from core.converter import (
    ConversionTask, ConversionWorker, unique_output_path,
)
from core.ffmpeg_manager import FFmpegManager
from core.media_info import MediaInfo, probe
from core.settings import SettingsManager
from ui.widgets import DropZone, FileCard, TaskCard


class BaseConverterTab(QWidget):
    """Common tab structure: drop zone + file list + settings area + task list."""

    def __init__(self, ffmpeg_mgr: FFmpegManager, settings: SettingsManager,
                 accept_hint: str):
        super().__init__()
        self.ffmpeg_mgr = ffmpeg_mgr
        self.settings = settings

        # path -> info
        self.files: dict[str, Optional[MediaInfo]] = {}
        # task_id -> (ConversionTask, TaskCard, ConversionWorker)
        self.tasks: dict[str, tuple[ConversionTask, TaskCard, ConversionWorker]] = {}
        self._task_counter = 0

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # ---------- Left column: drop zone + list ----------
        left = QVBoxLayout(); left.setSpacing(12)

        self.drop_zone = DropZone(accept_hint)
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.drop_zone.folder_dropped.connect(self._on_folder_dropped)
        left.addWidget(self.drop_zone)

        list_header = QHBoxLayout()
        self.file_count_label = QLabel("Files (0)")
        self.file_count_label.setObjectName("SectionLabel")
        list_header.addWidget(self.file_count_label)
        list_header.addStretch(1)

        self.add_files_btn = QPushButton("Add files")
        self.add_files_btn.clicked.connect(self._choose_files)
        self.add_folder_btn = QPushButton("Add folder")
        self.add_folder_btn.clicked.connect(self._choose_folder)
        self.clear_files_btn = QPushButton("Clear")
        self.clear_files_btn.setObjectName("Danger")
        self.clear_files_btn.clicked.connect(self._clear_files)
        list_header.addWidget(self.add_files_btn)
        list_header.addWidget(self.add_folder_btn)
        list_header.addWidget(self.clear_files_btn)
        left.addLayout(list_header)

        self.list_widget = QListWidget()
        self.list_widget.setMinimumWidth(420)
        left.addWidget(self.list_widget, 1)

        left_frame = QFrame()
        left_frame.setLayout(left)
        root.addWidget(left_frame, 5)

        # ---------- Right column: settings + action + tasks ----------
        right = QVBoxLayout(); right.setSpacing(12)

        settings_frame = QFrame(); settings_frame.setObjectName("Card")
        self.settings_layout = QVBoxLayout(settings_frame)
        self.settings_layout.setContentsMargins(18, 18, 18, 18)
        self.settings_layout.setSpacing(10)
        right.addWidget(settings_frame)

        # Convert button
        self.convert_btn = QPushButton("▶  Convert All")
        self.convert_btn.setObjectName("Accent")
        self.convert_btn.setMinimumHeight(46)
        self.convert_btn.clicked.connect(self._start_conversion)
        right.addWidget(self.convert_btn)

        # Task cards area
        tasks_header = QHBoxLayout()
        self.tasks_header = QLabel("Conversion queue")
        self.tasks_header.setObjectName("SectionLabel")
        tasks_header.addWidget(self.tasks_header)
        tasks_header.addStretch(1)
        self.cancel_all_btn = QPushButton("Cancel all")
        self.cancel_all_btn.setObjectName("Danger")
        self.cancel_all_btn.setVisible(False)
        self.cancel_all_btn.clicked.connect(self._cancel_all)
        tasks_header.addWidget(self.cancel_all_btn)
        right.addLayout(tasks_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self.tasks_container = QWidget()
        self.tasks_layout = QVBoxLayout(self.tasks_container)
        self.tasks_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_layout.setSpacing(8)
        self.tasks_layout.addStretch(1)
        scroll.setWidget(self.tasks_container)
        right.addWidget(scroll, 1)

        right_frame = QFrame()
        right_frame.setLayout(right)
        right_frame.setMinimumWidth(420)
        root.addWidget(right_frame, 4)

    # ------------------------------------------------------------------
    # Subclasses override to build their settings controls.
    # ------------------------------------------------------------------
    def build_settings_ui(self) -> None:
        pass

    def build_task_args(self, media: MediaInfo, output_path: str) -> Optional[list[str]]:
        raise NotImplementedError

    def output_suffix(self) -> str:
        raise NotImplementedError

    def prepare_for_convert(self, media: MediaInfo) -> Optional[str]:
        """Return an error string if this file cannot be converted; else None."""
        return None

    # ------------------------------------------------------------------
    def _on_files_dropped(self, paths: list[str]) -> None:
        self.add_files(paths)

    def _on_folder_dropped(self, folder: str) -> None:
        found = [
            str(p) for p in Path(folder).iterdir()
            if p.is_file() and p.suffix.lower() not in (".txt", ".md", ".json")
        ]
        self.add_files(found)

    def add_files(self, paths: list[str]) -> None:
        for p in paths:
            if p in self.files:
                continue
            info = probe(self.ffmpeg_mgr, p)
            self.files[p] = info
            card = FileCard(p, info)
            card.remove_requested.connect(self._remove_file)
            item = QListWidgetItem()
            item.setSizeHint(card.sizeHint())
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, card)
            item.setData(Qt.UserRole, p)
        self._refresh_file_count()

    def _remove_file(self, path: str) -> None:
        for i in range(self.list_widget.count()):
            it = self.list_widget.item(i)
            if it.data(Qt.UserRole) == path:
                self.list_widget.takeItem(i)
                break
        self.files.pop(path, None)
        self._refresh_file_count()

    def _clear_files(self) -> None:
        if not self.files:
            return
        self.list_widget.clear()
        self.files.clear()
        self._refresh_file_count()

    def _refresh_file_count(self) -> None:
        self.file_count_label.setText(f"Files ({len(self.files)})")

    def _choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Select media files")
        if files:
            self.add_files(files)

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select folder")
        if folder:
            self._on_folder_dropped(folder)

    # ------------------------------------------------------------------
    def _compute_output_path(self, input_path: str) -> str:
        out_dir = self.settings.get("output_dir", "") or str(Path(input_path).parent)
        p = Path(input_path)
        candidate = Path(out_dir) / f"{p.stem}.{self.output_suffix()}"
        if not self.settings.get("overwrite_output", False):
            return unique_output_path(str(candidate))
        return str(candidate)

    def _start_conversion(self) -> None:
        if not self.ffmpeg_mgr.ffmpeg_path:
            QMessageBox.critical(
                self, "FFmpeg missing",
                "FFmpeg binary is not available.\n"
                "Place it in binaries/<os>/<arch>/ or set the path in Settings.",
            )
            return
        if not self.files:
            QMessageBox.information(self, "No files", "Please add files to convert first.")
            return

        any_queued = False
        for path, info in list(self.files.items()):
            if info is None:
                self._show_error(f"Cannot read media info for:\n{path}")
                continue
            err = self.prepare_for_convert(info)
            if err:
                self._show_error(f"{Path(path).name}: {err}")
                continue
            output_path = self._compute_output_path(path)
            ffmpeg_args = self.build_task_args(info, output_path)
            if ffmpeg_args is None:
                continue

            self._task_counter += 1
            tid = f"task_{self._task_counter}"

            # Collision between task IDs
            task = ConversionTask(
                id=tid,
                input_path=path,
                output_path=output_path,
                ffmpeg_args=ffmpeg_args,
                duration=info.duration,
            )
            card = TaskCard(task)
            card.cancel_requested.connect(self._cancel_task)
            card.retry_requested.connect(self._retry_task)
            self.tasks_layout.insertWidget(self.tasks_layout.count() - 1, card)

            worker = ConversionWorker(self.ffmpeg_mgr.ffmpeg_path, task,
                                      overwrite=self.settings.get("overwrite_output", False))
            worker.progress_changed.connect(self._on_progress)
            worker.finished_one.connect(self._on_finished)
            worker.log_message.connect(lambda m: None)
            self.tasks[tid] = (task, card, worker)
            worker.start()
            any_queued = True

        if any_queued:
            self.cancel_all_btn.setVisible(True)

    def _on_progress(self, tid: str, pct: float, speed: str, elapsed: int, eta: int) -> None:
        item = self.tasks.get(tid)
        if item:
            item[1].update_progress(pct, speed, elapsed, eta)

    def _on_finished(self, tid: str, ok: bool, msg: str) -> None:
        item = self.tasks.get(tid)
        if not item:
            return
        _, card, worker = item
        card.mark_done(ok, msg)
        if ok:
            item[0].status = "done"
        else:
            item[0].status = "cancelled" if "cancel" in msg.lower() else "failed"
        if not ok and "cancel" not in msg.lower():
            self._show_error(f"Conversion failed:\n{msg}")

    def _cancel_task(self, tid: str) -> None:
        item = self.tasks.get(tid)
        if item:
            item[2].cancel()

    def _cancel_all(self) -> None:
        for _, (_, _, worker) in self.tasks.items():
            worker.cancel()

    def _retry_task(self, tid: str) -> None:
        item = self.tasks.get(tid)
        if not item:
            return
        task, card, worker = item
        # reset
        task.progress = 0.0
        task.status = "queued"
        card.bar.setValue(0)
        card.retry_btn.setVisible(False)
        card.cancel_btn.setVisible(True)
        card.open_btn.setVisible(False)
        new_worker = ConversionWorker(
            self.ffmpeg_mgr.ffmpeg_path, task,
            overwrite=self.settings.get("overwrite_output", False),
        )
        new_worker.progress_changed.connect(self._on_progress)
        new_worker.finished_one.connect(self._on_finished)
        new_worker.log_message.connect(lambda m: None)
        self.tasks[tid] = (task, card, new_worker)
        new_worker.start()

    def _show_error(self, msg: str) -> None:
        QMessageBox.warning(self, "THcnverter", msg)