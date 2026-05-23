"""Filesystem scanner for recording files."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


DEFAULT_VIDEO_EXTENSIONS = {".ts", ".mp4", ".mkv", ".m2ts"}


@dataclass(frozen=True)
class VideoFile:
    file_path: Path
    file_name: str
    file_size: int
    modified_time: datetime


def scan_video_files(
    root: str | Path,
    extensions: list[str] | set[str] | None = None,
    max_files: int | None = None,
) -> list[VideoFile]:
    """Recursively scan root for target video files."""
    root_path = Path(root)
    target_extensions = {ext.lower() for ext in (extensions or DEFAULT_VIDEO_EXTENSIONS)}
    found: list[VideoFile] = []

    for path in root_path.rglob("*"):
        if max_files is not None and len(found) >= max_files:
            break
        if not path.is_file() or path.suffix.lower() not in target_extensions:
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        found.append(
            VideoFile(
                file_path=path,
                file_name=path.name,
                file_size=stat.st_size,
                modified_time=datetime.fromtimestamp(stat.st_mtime),
            )
        )

    return found
