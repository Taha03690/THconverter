# THconverter — Professional Multimedia Converter

A modern PySide6 desktop application for converting video, audio, and extracting audio from video.
All conversion is performed by **FFmpeg** with real progress monitoring via `-progress pipe:1`.

## Features

- 🎬 **Video Converter** — MP4 / MKV / MOV output with codec, resolution, FPS, bitrate control
- 🎧 **Audio Converter** — MP3 / WAV / FLAC with bitrate, sample rate, channels, metadata
- 🎥 **Video → Audio** — Extract audio tracks (multi-track aware)
- ⚡ Real per-task progress, elapsed time, ETA, speed
- 🎨 Beautiful dark & light themes with configurable accent color
- 📦 **Portable FFmpeg** — no system installation required
- 🖱 Drag & drop, folder batch, per-task cancel/retry
- 🧠 Queue with configurable max concurrency
- 💾 Persistent settings (JSON next to `app.py`)

  ## Preview

 ![THconventer Screenshot](image.png)


## Requirements

- Python **3.11+**
- PySide6 (`pip install PySide6`)
- FFmpeg & FFprobe binaries (see below)

## Installation

```bash
git clone <this repo>
cd THcnverter
python -m pip install -r requirements.txt
