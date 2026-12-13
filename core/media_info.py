"""FFprobe wrapper returning structured media information."""
from __future__ import annotations
import json
import subprocess
from dataclasses import dataclass, field
from typing import Optional

from .ffmpeg_manager import FFmpegManager


@dataclass
class StreamInfo:
    index: int
    codec_type: str
    codec_name: str = ""
    width: int = 0
    height: int = 0
    frame_rate: float = 0.0
    channels: int = 0
    sample_rate: int = 0
    duration: float = 0.0
    bit_rate: int = 0
    raw: dict = field(default_factory=dict)


@dataclass
class MediaInfo:
    path: str
    duration: float = 0.0
    size: int = 0
    bit_rate: int = 0
    format_name: str = ""
    streams: list[StreamInfo] = field(default_factory=list)

    @property
    def video_stream(self) -> Optional[StreamInfo]:
        for s in self.streams:
            if s.codec_type == "video" and not s.raw.get("disposition", {}).get("attached_pic"):
                return s
        return None

    @property
    def audio_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "audio"]

    @property
    def audio_stream(self) -> Optional[StreamInfo]:
        return self.audio_streams[0] if self.audio_streams else None

    @property
    def has_audio(self) -> bool:
        return bool(self.audio_streams)

    @property
    def has_video(self) -> bool:
        return self.video_stream is not None

    @property
    def resolution(self) -> str:
        v = self.video_stream
        return f"{v.width}x{v.height}" if v else "-"

    @property
    def fps_str(self) -> str:
        v = self.video_stream
        return f"{v.frame_rate:.2f}" if v and v.frame_rate else "-"


def _parse_fraction(s: str) -> float:
    try:
        if "/" in s:
            num, den = s.split("/", 1)
            d = float(den)
            return float(num) / d if d else 0.0
        return float(s)
    except Exception:
        return 0.0


def probe(ffmpeg_mgr: FFmpegManager, path: str) -> Optional[MediaInfo]:
    if not ffmpeg_mgr.ffprobe_path:
        return None
    try:
        res = subprocess.run(
            ffmpeg_mgr.probe_cmd(path),
            capture_output=True, text=True, timeout=30,
        )
        if res.returncode != 0:
            return None
        data = json.loads(res.stdout or "{}")
    except Exception:
        return None

    fmt = data.get("format", {}) or {}
    info = MediaInfo(
        path=path,
        duration=float(fmt.get("duration", 0) or 0),
        size=int(fmt.get("size", 0) or 0),
        bit_rate=int(fmt.get("bit_rate", 0) or 0),
        format_name=fmt.get("format_name", ""),
    )

    for st in data.get("streams", []) or []:
        info.streams.append(
            StreamInfo(
                index=int(st.get("index", 0)),
                codec_type=st.get("codec_type", ""),
                codec_name=st.get("codec_name", "") or "",
                width=int(st.get("width", 0) or 0),
                height=int(st.get("height", 0) or 0),
                frame_rate=_parse_fraction(st.get("avg_frame_rate") or st.get("r_frame_rate") or "0"),
                channels=int(st.get("channels", 0) or 0),
                sample_rate=int(st.get("sample_rate", 0) or 0),
                duration=float(st.get("duration", 0) or 0),
                bit_rate=int(st.get("bit_rate", 0) or 0),
                raw=st,
            )
        )

    if info.duration <= 0:
        for s in info.streams:
            if s.duration > 0:
                info.duration = s.duration
                break

    return info