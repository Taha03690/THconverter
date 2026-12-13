"""Persistent settings stored as JSON next to the app."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any


DEFAULTS: dict[str, Any] = {
    "theme": "dark",
    "accent": "#6C5CE7",
    "output_dir": "",
    "default_quality": "high",
    "ffmpeg_path": "",
    "ffprobe_path": "",
    "max_concurrent": 2,
    "hw_accel": "none",       # none | auto | nvenc | vaapi | qsv | videotoolbox
    "last_video_format": "mp4",
    "last_audio_format": "mp3",
    "last_extract_format": "mp3",
    "overwrite_output": False,
    "preserve_metadata": True,
}


class SettingsManager:
    def __init__(self) -> None:
        self.path = Path(__file__).resolve().parent.parent / "settings.json"
        self.data: dict[str, Any] = dict(DEFAULTS)
        self.load()

    # ------------------------------------------------------------------
    def load(self) -> None:
        try:
            if self.path.exists():
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
        except Exception:
            pass

    def save(self) -> None:
        try:
            self.path.write_text(
                json.dumps(self.data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.save()

    def update(self, mapping: dict[str, Any]) -> None:
        self.data.update(mapping)
        self.save()