"""Real FFmpeg conversion worker with progress parsing."""
from __future__ import annotations
import os
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QThread, Signal


@dataclass
class ConversionTask:
    id: str
    input_path: str
    output_path: str
    ffmpeg_args: list[str]
    duration: float = 0.0
    status: str = "queued"       # queued | running | done | failed | cancelled
    progress: float = 0.0
    speed: str = ""
    elapsed: int = 0
    eta: int = 0
    error: str = ""
    extra: dict = field(default_factory=dict)


def unique_output_path(path: str) -> str:
    p = Path(path)
    if not p.exists():
        return str(p)
    stem, suffix = p.stem, p.suffix
    i = 1
    while True:
        candidate = p.parent / f"{stem}_{i}{suffix}"
        if not candidate.exists():
            return str(candidate)
        i += 1


class ConversionWorker(QThread):
    progress_changed = Signal(str, float, str, int, int)  # task_id, pct, speed, elapsed, eta
    finished_one    = Signal(str, bool, str)              # task_id, success, message
    log_message     = Signal(str)

    def __init__(self, ffmpeg_path: str, task: ConversionTask, overwrite: bool = False):
        super().__init__()
        self.ffmpeg_path = ffmpeg_path
        self.task = task
        self.overwrite = overwrite
        self._cancel_flag = False
        self._proc = None

    # ------------------------------------------------------------------
    def cancel(self) -> None:
        self._cancel_flag = True
        proc = self._proc
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass

    # ------------------------------------------------------------------
    def build_command(self) -> list[str]:
        t = self.task
        args = [self.ffmpeg_path, "-nostdin", "-hide_banner"]
        if self.overwrite:
            args.append("-y")
        args += ["-i", t.input_path]
        args += t.ffmpeg_args
        args += ["-progress", "pipe:1", "-nostats", t.output_path]
        return args

    def run(self) -> None:  # noqa: C901
        cmd = self.build_command()
        self.log_message.emit(" ".join(cmd))

        err_file = tempfile.NamedTemporaryFile(
            mode="w+", delete=False, encoding="utf-8", errors="replace"
        )
        try:
            try:
                self._proc = __import__("subprocess").Popen(
                    cmd,
                    stdout=__import__("subprocess").PIPE,
                    stderr=err_file,
                    stdin=__import__("subprocess").DEVNULL,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                )
            except FileNotFoundError:
                self.finished_one.emit(self.task.id, False, "FFmpeg binary not found.")
                return
            except Exception as e:
                self.finished_one.emit(self.task.id, False, f"Failed to start FFmpeg: {e}")
                return

            start = time.time()
            speed = ""
            while True:
                if self._cancel_flag:
                    try:
                        self._proc.kill()
                    except Exception:
                        pass
                    self.finished_one.emit(self.task.id, False, "Cancelled")
                    return
                line = self._proc.stdout.readline() if self._proc.stdout else ""
                if not line:
                    break
                line = line.strip()
                if not line or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                if key in ("out_time_us", "out_time_ms"):
                    try:
                        us = int(val)
                        if self.task.duration > 0:
                            pct = min(100.0, (us / (self.task.duration * 1_000_000)) * 100.0)
                            elapsed = int(time.time() - start)
                            eta = int((elapsed / pct) * (100 - pct)) if pct > 0.5 else 0
                            self.progress_changed.emit(self.task.id, pct, speed, elapsed, eta)
                    except ValueError:
                        pass
                elif key == "speed":
                    speed = val
                elif key == "progress" and val == "end":
                    self.progress_changed.emit(self.task.id, 100.0, speed, int(time.time() - start), 0)

            rc = self._proc.wait()
            err_file.flush()
            err_file.seek(0)
            stderr_text = err_file.read()
        finally:
            try:
                err_file.close()
                os.unlink(err_file.name)
            except Exception:
                pass

        if rc == 0:
            self.progress_changed.emit(self.task.id, 100.0, speed, int(time.time() - start), 0)
            self.finished_one.emit(self.task.id, True, "Completed")
        else:
            tail = "\n".join(stderr_text.strip().splitlines()[-15:]) or "Conversion failed"
            self.finished_one.emit(self.task.id, False, tail)


# ----------------------------------------------------------------------
# Argument builders
# ----------------------------------------------------------------------

VIDEO_CODECS = {
    "mp4": ["libx264", "libx265", "mpeg4", "copy"],
    "mkv": ["libx264", "libx265", "libvpx-vp9", "libaom-av1", "mpeg4", "copy"],
    "mov": ["libx264", "libx265", "prores_ks", "copy"],
}

AUDIO_CODECS = {
    "mp4": ["aac", "libmp3lame", "ac3", "copy"],
    "mkv": ["aac", "libmp3lame", "libopus", "flac", "copy"],
    "mov": ["aac", "alac", "pcm_s16le", "copy"],
}

AUDIO_OUTPUT_CODECS = {
    "mp3":  "libmp3lame",
    "wav":  "pcm_s16le",
    "flac": "flac",
}


def quality_to_crf(q: str) -> Optional[int]:
    return {"original": 18, "high": 20, "medium": 23, "low": 28}.get(q)


def build_video_args(
    out_format: str,
    quality: str,
    video_codec: str | None,
    audio_codec: str | None,
    resolution: str,
    fps: str,
    video_bitrate: str,
    audio_bitrate: str,
    hw_accel: str = "none",
) -> list[str]:
    args: list[str] = []

    # ---- Video codec ----
    if video_codec == "copy":
        args += ["-c:v", "copy"]
    else:
        vc = video_codec or ("libx265" if quality == "original" and out_format in ("mp4", "mkv") else "libx264")
        # pick safe default per container
        if out_format == "mp4" and vc not in ("libx264", "libx265", "mpeg4", "h264_nvenc", "hevc_nvenc"):
            vc = "libx264"
        if out_format == "mov" and vc not in ("libx264", "libx265", "prores_ks"):
            vc = "libx264"
        args += ["-c:v", vc]

        if hw_accel == "nvenc" and vc == "libx264":
            args += ["-preset", "p5", "-rc", "vbr", "-cq", str(quality_to_crf(quality) or 20)]
        elif vc in ("libx264", "libx265"):
            args += ["-preset", "medium", "-crf", str(quality_to_crf(quality) or 23)]
        elif vc == "mpeg4":
            args += ["-q:v", "4"]
        elif vc == "libvpx-vp9":
            args += ["-b:v", video_bitrate or "2M", "-crf", str(quality_to_crf(quality) or 30), "-row-mt", "1"]
        elif vc == "prores_ks":
            args += ["-profile:v", "3"]

        if video_bitrate:
            args += ["-b:v", video_bitrate]

    # ---- Resolution ----
    if resolution and resolution != "original":
        args += ["-vf", f"scale=-2:{resolution.split('x')[-1]}"] if "x" in resolution else ["-vf", f"scale={resolution}"]

    # ---- FPS ----
    if fps and fps != "original":
        args += ["-r", fps]

    # ---- Audio ----
    if audio_codec == "copy":
        args += ["-c:a", "copy"]
    elif audio_codec == "none":
        args += ["-an"]
    else:
        ac = audio_codec or "aac"
        if out_format == "mp4" and ac not in ("aac", "libmp3lame", "ac3"):
            ac = "aac"
        if out_format == "mov" and ac not in ("aac", "alac", "pcm_s16le"):
            ac = "aac"
        args += ["-c:a", ac]
        if audio_bitrate:
            args += ["-b:a", audio_bitrate]

    # Faststart for mp4
    if out_format == "mp4":
        args += ["-movflags", "+faststart"]

    return args


def build_audio_args(
    out_format: str,
    bitrate: str,
    sample_rate: str,
    channels: str,
    preserve_metadata: bool = True,
) -> list[str]:
    ac = AUDIO_OUTPUT_CODECS.get(out_format, "libmp3lame")
    args = ["-vn", "-c:a", ac]
    if out_format != "flac":
        if bitrate:
            args += ["-b:a", bitrate]
    if sample_rate and sample_rate != "original":
        args += ["-ar", sample_rate]
    if channels and channels != "original":
        args += ["-ac", channels]
    if preserve_metadata:
        args += ["-map_metadata", "0"]
    return args


def build_extract_args(
    out_format: str,
    audio_stream_index: int,
    bitrate: str,
    sample_rate: str,
    preserve_metadata: bool = True,
) -> list[str]:
    ac = AUDIO_OUTPUT_CODECS.get(out_format, "libmp3lame")
    args = ["-vn", "-map", f"0:{audio_stream_index}", "-c:a", ac]
    if out_format != "flac" and bitrate:
        args += ["-b:a", bitrate]
    if sample_rate and sample_rate != "original":
        args += ["-ar", sample_rate]
    if preserve_metadata:
        args += ["-map_metadata", "0"]
    return args