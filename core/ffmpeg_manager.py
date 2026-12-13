"""Locate bundled FFmpeg / FFprobe and expose capability info."""
from __future__ import annotations
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

from .settings import SettingsManager


class FFmpegManager:
    def __init__(self, settings: SettingsManager) -> None:
        self.settings = settings
        self.os_name: str = "unknown"
        self.arch: str = "unknown"
        self.ffmpeg_path: Optional[str] = None
        self.ffprobe_path: Optional[str] = None
        self.ffmpeg_version: str = ""
        self.error: str = ""

    # ------------------------------------------------------------------
    def detect_os(self) -> str:
        if sys.platform.startswith("win"):
            self.os_name = "windows"
        elif sys.platform.startswith("linux"):
            self.os_name = "linux"
        elif sys.platform == "darwin":
            self.os_name = "macos"
        else:
            self.os_name = sys.platform
        return self.os_name

    def detect_arch(self) -> str:
        m = platform.machine().lower()
        if m in ("x86_64", "amd64"):
            self.arch = "x64"
        elif m in ("aarch64", "arm64"):
            self.arch = "arm64"
        elif m in ("x86", "i386", "i686"):
            self.arch = "x86"
        else:
            self.arch = m
        return self.arch

    # ------------------------------------------------------------------
    def _exe(self, name: str) -> str:
        return f"{name}.exe" if self.os_name == "windows" else name

    def _bundled(self, name: str) -> Optional[Path]:
        base = Path(__file__).resolve().parent.parent / "binaries"
        p = base / self.os_name / self.arch / self._exe(name)
        return p if p.exists() else None

    def _resolve(self, name: str) -> Optional[str]:
        # 1) user-configured path in settings
        custom_key = f"{name}_path"
        custom = self.settings.get(custom_key, "")
        if custom and Path(custom).exists():
            return custom
        # 2) bundled binaries
        b = self._bundled(name)
        if b:
            return str(b)
        # 3) system PATH
        sys_bin = shutil.which(name)
        if sys_bin:
            return sys_bin
        return None

    # ------------------------------------------------------------------
    def find_ffmpeg(self) -> Optional[str]:
        self.ffmpeg_path = self._resolve("ffmpeg")
        return self.ffmpeg_path

    def find_ffprobe(self) -> Optional[str]:
        self.ffprobe_path = self._resolve("ffprobe")
        return self.ffprobe_path

    def check_capabilities(self) -> bool:
        if not self.ffmpeg_path:
            self.error = "FFmpeg binary not found."
            return False
        try:
            out = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True, text=True, timeout=15,
            )
            if out.returncode != 0:
                self.error = "FFmpeg did not respond correctly."
                return False
            first = (out.stdout or "").splitlines()[0] if out.stdout else ""
            self.ffmpeg_version = first.strip()
        except Exception as e:
            self.error = f"FFmpeg check failed: {e}"
            return False
        if not self.ffprobe_path:
            self.error = "FFprobe binary not found."
            return False
        return True

    # ------------------------------------------------------------------
    def probe_cmd(self, input_path: str) -> list[str]:
        return [
            self.ffprobe_path or "ffprobe",
            "-v", "error",
            "-show_format", "-show_streams",
            "-print_format", "json",
            input_path,
        ]