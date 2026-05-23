"""Metadata extraction through ffprobe."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class VideoMetadata:
    duration: float | None
    width: int | None
    height: int | None
    video_codec: str | None
    audio_codec: str | None
    has_video_stream: bool
    has_audio_stream: bool
    error: str | None = None

    @property
    def resolution(self) -> str:
        if self.width is None or self.height is None:
            return "unknown"
        return f"{self.width}x{self.height}"


def probe_video(file_path: str | Path, ffprobe_bin: str = "ffprobe") -> VideoMetadata:
    """Run ffprobe and return best-effort metadata without raising."""
    command = [
        ffprobe_bin,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=60, check=False)
    except subprocess.TimeoutExpired as exc:
        message = _process_output_to_text(exc.stderr) or _process_output_to_text(exc.stdout) or str(exc)
        return VideoMetadata(None, None, None, None, None, False, False, message)
    except (OSError, subprocess.SubprocessError) as exc:
        return VideoMetadata(None, None, None, None, None, False, False, str(exc))

    stdout = _process_output_to_text(result.stdout)
    stderr = _process_output_to_text(result.stderr)
    if result.returncode != 0:
        message = (stderr or stdout or "ffprobe failed").strip()
        return VideoMetadata(None, None, None, None, None, False, False, message)
    if not stdout:
        message = (stderr or "ffprobe failed: empty stdout").strip()
        return VideoMetadata(None, None, None, None, None, False, False, message)

    try:
        payload: dict[str, Any] = json.loads(stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        return VideoMetadata(None, None, None, None, None, False, False, f"ffprobe failed: invalid json: {exc}")

    streams = payload.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = _parse_float(payload.get("format", {}).get("duration"))
    if duration is None and video_stream is not None:
        duration = _parse_float(video_stream.get("duration"))

    return VideoMetadata(
        duration=duration,
        width=_parse_int(video_stream.get("width")) if video_stream else None,
        height=_parse_int(video_stream.get("height")) if video_stream else None,
        video_codec=video_stream.get("codec_name") if video_stream else None,
        audio_codec=audio_stream.get("codec_name") if audio_stream else None,
        has_video_stream=video_stream is not None,
        has_audio_stream=audio_stream is not None,
        error=None,
    )


def _parse_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _process_output_to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)
