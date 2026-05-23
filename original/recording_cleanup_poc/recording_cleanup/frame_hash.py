"""Frame fingerprint extraction using ffmpeg, Pillow, and imagehash."""

from __future__ import annotations

import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageStat
import imagehash


@dataclass(frozen=True)
class FrameFingerprint:
    timestamp_seconds: float
    phash: int | None
    dhash: int | None
    is_low_info: bool
    error: str | None = None


@dataclass(frozen=True)
class WindowFingerprint:
    name: str
    start_seconds: float
    interval_seconds: int
    frames: list[FrameFingerprint] = field(default_factory=list)
    error: str | None = None


@dataclass(frozen=True)
class VideoFingerprint:
    file_path: Path
    windows: dict[str, WindowFingerprint]
    error: str | None = None


def build_video_fingerprint(
    file_path: str | Path,
    duration: float,
    fingerprint_config: dict[str, Any],
    with_thumbnails: bool = False,
    thumbnail_dir: str | Path | None = None,
    ffmpeg_bin: str = "ffmpeg",
    verbose: bool = False,
) -> VideoFingerprint:
    """Build per-window time-series hashes for one video."""
    path = Path(file_path)
    windows: dict[str, WindowFingerprint] = {}
    normal_window_errors: list[str] = []
    fallback_errors: list[str] = []
    fallback_succeeded = False
    windows_config = fingerprint_config["windows"]
    default_min_samples = fingerprint_config.get("min_samples_per_window", 30)
    short_video_config = fingerprint_config.get("short_video", {})

    for window_config in windows_config:
        window = build_window_fingerprint(
            path,
            duration,
            window_config,
            min_samples=int(window_config.get("min_samples", default_min_samples)),
            with_thumbnails=with_thumbnails,
            thumbnail_dir=thumbnail_dir,
            ffmpeg_bin=ffmpeg_bin,
            verbose=verbose,
        )
        if window.frames:
            windows[window.name] = window
        if window.error:
            normal_window_errors.append(f"{window.name}: {window.error}")

    # Short video fallback
    if short_video_config.get("enabled", False) and duration < short_video_config.get("duration_threshold_seconds", 600):
        skip_head = short_video_config.get("skip_head_seconds", 30)
        if duration < 180:
            skip_head = min(skip_head, 10)
        skip_tail = short_video_config.get("skip_tail_seconds", 10)
        interval = short_video_config.get("interval_seconds", 1)
        start = skip_head
        end = max(start, duration - skip_tail)
        if start < end:
            window_config = {
                "name": "short_video_fallback",
                "start_after_seconds": start,
                "window_seconds": end - start,
                "interval_seconds": interval,
            }
            window = build_window_fingerprint(
                path,
                duration,
                window_config,
                min_samples=int(window_config.get("min_samples", default_min_samples)),
                with_thumbnails=with_thumbnails,
                thumbnail_dir=thumbnail_dir,
                ffmpeg_bin=ffmpeg_bin,
                verbose=verbose,
            )
            if window.frames:
                windows[window.name] = window
            if window.frames and not _is_insufficient_samples_error(window.error):
                fallback_succeeded = True
            if window.error:
                fallback_errors.append(f"{window.name}: {window.error}")

    if fallback_succeeded:
        normal_window_errors = [
            error for error in normal_window_errors if not _is_insufficient_samples_error(error)
        ]
    errors = normal_window_errors + fallback_errors
    return VideoFingerprint(path, windows, "; ".join(errors) if errors else None)


def build_window_fingerprint(
    file_path: Path,
    duration: float,
    window_config: dict[str, Any],
    min_samples: int = 30,
    with_thumbnails: bool = False,
    thumbnail_dir: str | Path | None = None,
    ffmpeg_bin: str = "ffmpeg",
    verbose: bool = False,
) -> WindowFingerprint:
    name = str(window_config["name"])
    start = _window_start_seconds(duration, window_config)
    window_seconds = int(window_config.get("window_seconds", 0))
    interval = max(1, int(window_config.get("interval_seconds", 1)))
    if duration <= 0 or start >= duration:
        return WindowFingerprint(name, start, interval, [], None)  # Skip window

    end = min(duration, start + window_seconds)
    extract_duration = max(0.0, end - start)
    frames: list[FrameFingerprint] = []
    errors: list[str] = []
    started_at = time.perf_counter()
    image_extension = str(window_config.get("image_extension", "jpg")).lstrip(".") or "jpg"

    try:
        with tempfile.TemporaryDirectory(prefix=f"recording_cleanup_{name}_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            output_pattern = tmp_path / f"frame_%06d.{image_extension}"
            command = [
                ffmpeg_bin,
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                f"{start:.3f}",
                "-t",
                f"{extract_duration:.3f}",
                "-i",
                str(file_path),
                "-vf",
                f"fps=1/{interval},scale=320:-1",
                "-y",
                str(output_pattern),
            ]
            result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
            image_paths = sorted(tmp_path.glob(f"frame_*.{image_extension}"))
            if result.returncode != 0 or not image_paths:
                message = (result.stderr or "ffmpeg window extraction failed").strip()
                _print_window_extract_verbose(verbose, name, len(image_paths), started_at)
                return WindowFingerprint(
                    name,
                    start,
                    interval,
                    [],
                    f"REVIEW: ffmpeg window extraction failed: {message}",
                )

            for index, image_path in enumerate(image_paths):
                timestamp = start + (index * interval)
                frame = fingerprint_image(image_path, timestamp)
                frames.append(frame)
                if frame.error:
                    errors.append(frame.error)
    except subprocess.TimeoutExpired as exc:
        _print_window_extract_verbose(verbose, name, 0, started_at)
        return WindowFingerprint(name, start, interval, [], f"REVIEW: ffmpeg window extraction timed out: {exc}")
    except OSError as exc:
        _print_window_extract_verbose(verbose, name, 0, started_at)
        return WindowFingerprint(name, start, interval, [], f"REVIEW: ffmpeg window extraction failed: {exc}")

    _print_window_extract_verbose(verbose, name, len(frames), started_at)

    # Reserved hook: thumbnails are optional and not needed by the initial PoC.
    if with_thumbnails and thumbnail_dir is not None:
        Path(thumbnail_dir).mkdir(parents=True, exist_ok=True)

    error = "; ".join(errors[:5]) if errors else None
    if len(frames) < min_samples:
        msg = f"REVIEW: insufficient samples ({len(frames)} < {min_samples})"
        error = f"{error}; {msg}" if error else msg

    return WindowFingerprint(name, start, interval, frames, error)


def fingerprint_image(image_path: str | Path, timestamp_seconds: float) -> FrameFingerprint:
    """Hash one already-extracted frame image."""
    try:
        with Image.open(image_path) as image:
            normalized = image.convert("L").resize((64, 64))
            is_low_info = detect_low_information_frame(normalized)
            phash_value = int(str(imagehash.phash(normalized)), 16)
            dhash_value = int(str(imagehash.dhash(normalized)), 16)
            return FrameFingerprint(timestamp_seconds, phash_value, dhash_value, is_low_info, None)
    except Exception as exc:
        return FrameFingerprint(timestamp_seconds, None, None, True, str(exc))


def extract_frame_fingerprint(
    file_path: str | Path,
    timestamp_seconds: float,
    ffmpeg_bin: str = "ffmpeg",
) -> FrameFingerprint:
    """Extract one frame to a temporary PNG, hash it, and immediately delete it."""
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = Path(tmp.name)

        command = [
            ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{timestamp_seconds:.3f}",
            "-i",
            str(file_path),
            "-frames:v",
            "1",
            "-y",
            str(tmp_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
        if result.returncode != 0 or not tmp_path.exists() or tmp_path.stat().st_size == 0:
            message = (result.stderr or "ffmpeg frame extraction failed").strip()
            return FrameFingerprint(timestamp_seconds, None, None, True, message)

        return fingerprint_image(tmp_path, timestamp_seconds)
    except Exception as exc:
        return FrameFingerprint(timestamp_seconds, None, None, True, str(exc))
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def detect_low_information_frame(image: Image.Image) -> bool:
    """Detect black, flat, or nearly content-free frames."""
    grayscale = image.convert("L")
    stat = ImageStat.Stat(grayscale)
    mean = stat.mean[0]
    stddev = stat.stddev[0]
    extrema = grayscale.getextrema()
    contrast = extrema[1] - extrema[0]
    return mean < 8 or mean > 247 or stddev < 5 or contrast < 18


def _print_window_extract_verbose(verbose: bool, name: str, frame_count: int, started_at: float) -> None:
    if not verbose:
        return
    elapsed = time.perf_counter() - started_at
    print(f"  {name} extracted frames: {frame_count} in {elapsed:.2f}s")


def _is_insufficient_samples_error(error: str | None) -> bool:
    if not error:
        return False
    detail = error.split(": ", 1)[1] if ": " in error else error
    return detail.startswith("REVIEW: insufficient samples")


def _window_start_seconds(duration: float, window_config: dict[str, Any]) -> float:
    if "start_after_seconds" in window_config:
        return float(window_config["start_after_seconds"])
    if "relative_start" in window_config:
        return max(0.0, duration * float(window_config["relative_start"]))
    return 0.0


def _iter_timestamps(start: float, end: float, interval: int) -> list[float]:
    timestamps: list[float] = []
    current = start
    while current < end:
        timestamps.append(current)
        current += max(1, interval)
    return timestamps
