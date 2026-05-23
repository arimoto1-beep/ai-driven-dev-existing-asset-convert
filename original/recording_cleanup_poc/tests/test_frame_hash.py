"""Tests for frame_hash module."""

import subprocess
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from recording_cleanup.frame_hash import (
    FrameFingerprint,
    WindowFingerprint,
    build_video_fingerprint,
    build_window_fingerprint,
)


def test_short_video_fallback() -> None:
    """Test that short videos get fallback window."""
    config = {
        "windows": [
            {"name": "early", "start_after_seconds": 120, "window_seconds": 600, "interval_seconds": 1}
        ],
        "min_samples_per_window": 30,
        "short_video": {
            "enabled": True,
            "duration_threshold_seconds": 600,
            "skip_head_seconds": 30,
            "skip_tail_seconds": 10,
            "interval_seconds": 1
        }
    }

    with patch("recording_cleanup.frame_hash.build_window_fingerprint") as mock_build:
        # Mock window for early (skipped due to start >= duration)
        mock_build.return_value = type("MockWindow", (), {
            "name": "early",
            "start_seconds": 120,
            "interval_seconds": 1,
            "frames": [],
            "error": None
        })()

        # Short video duration 300 < 600
        fingerprint = build_video_fingerprint(
            Path("dummy.mp4"),
            300.0,
            config,
            ffmpeg_bin="ffmpeg"
        )

        # Should call build_window_fingerprint twice: once for early, once for fallback
        assert mock_build.call_count == 2
        calls = mock_build.call_args_list
        # First call for early
        assert calls[0][0][2]["name"] == "early"  # args[2] is window_config
        # Second call for short_video_fallback
        assert calls[1][0][2]["name"] == "short_video_fallback"
        assert calls[1][0][2]["start_after_seconds"] == 30
        assert calls[1][0][2]["window_seconds"] == 260  # 300 - 30 - 10


def test_window_clamping() -> None:
    """Test window start/end clamping."""
    config = {
        "windows": [
            {"name": "test", "start_after_seconds": 100, "window_seconds": 300, "interval_seconds": 1}
        ],
        "min_samples_per_window": 30
    }

    created_tmp_dirs: list[Path] = []

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        output_pattern = Path(command[-1])
        created_tmp_dirs.append(output_pattern.parent)
        for index in range(3):
            image = Image.new("RGB", (80, 60), (index * 40, 20, 180))
            image.save(output_pattern.parent / f"frame_{index + 1:06d}.jpg")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    with patch("recording_cleanup.frame_hash.subprocess.run", side_effect=fake_run) as mock_run:
        fingerprint = build_video_fingerprint(
            Path("dummy.mp4"),
            150.0,  # duration 150, start 100, end min(150, 100+300)=150
            config,
            ffmpeg_bin="ffmpeg"
        )

    assert mock_run.call_count == 1
    command = mock_run.call_args.args[0]
    assert command[command.index("-ss") + 1] == "100.000"
    assert command[command.index("-t") + 1] == "50.000"
    assert command[command.index("-vf") + 1] == "fps=1/1,scale=320:-1"
    assert len(fingerprint.windows["test"].frames) == 3
    assert [frame.timestamp_seconds for frame in fingerprint.windows["test"].frames] == [100, 101, 102]
    assert all(not tmp_dir.exists() for tmp_dir in created_tmp_dirs)


def test_window_ffmpeg_failure_marks_review() -> None:
    """Test that window-level extraction failures become REVIEW errors."""
    window_config = {"name": "early", "start_after_seconds": 10, "window_seconds": 60, "interval_seconds": 2}

    with patch("recording_cleanup.frame_hash.subprocess.run") as mock_run:
        mock_run.return_value = subprocess.CompletedProcess([], 1, stdout="", stderr="boom")
        window = build_window_fingerprint(
            Path("dummy.mp4"),
            120.0,
            window_config,
            min_samples=1,
            ffmpeg_bin="ffmpeg",
        )

    assert mock_run.call_count == 1
    assert window.frames == []
    assert window.error is not None
    assert "REVIEW: ffmpeg window extraction failed: boom" == window.error


def test_video_fingerprint_keeps_empty_window_errors() -> None:
    """Test that an empty failed window is surfaced as a video fingerprint error."""
    config = {
        "windows": [
            {"name": "early", "start_after_seconds": 10, "window_seconds": 60, "interval_seconds": 2}
        ],
        "min_samples_per_window": 1,
    }

    with patch("recording_cleanup.frame_hash.subprocess.run") as mock_run:
        mock_run.return_value = subprocess.CompletedProcess([], 1, stdout="", stderr="boom")
        fingerprint = build_video_fingerprint(Path("dummy.mp4"), 120.0, config, ffmpeg_bin="ffmpeg")

    assert fingerprint.windows == {}
    assert fingerprint.error == "early: REVIEW: ffmpeg window extraction failed: boom"


def test_window_min_samples_overrides_global_minimum() -> None:
    """Test that coarse windows can use their own minimum sample count."""
    config = {
        "windows": [
            {
                "name": "middle_probe",
                "start_after_seconds": 0,
                "window_seconds": 120,
                "interval_seconds": 10,
                "min_samples": 8,
            }
        ],
        "min_samples_per_window": 30,
    }

    def fake_run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        output_pattern = Path(command[-1])
        for index in range(12):
            image = Image.new("RGB", (80, 60), (index * 10, 50, 200))
            image.save(output_pattern.parent / f"frame_{index + 1:06d}.jpg")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    with patch("recording_cleanup.frame_hash.subprocess.run", side_effect=fake_run):
        fingerprint = build_video_fingerprint(Path("dummy.mp4"), 180.0, config, ffmpeg_bin="ffmpeg")

    assert len(fingerprint.windows["middle_probe"].frames) == 12
    assert fingerprint.error is None


def test_short_video_fallback_success_suppresses_regular_insufficient_sample_review() -> None:
    """Test that successful short-video fallback represents short files."""
    config = {
        "windows": [
            {"name": "middle_probe", "start_after_seconds": 0, "window_seconds": 120, "interval_seconds": 10}
        ],
        "min_samples_per_window": 30,
        "short_video": {
            "enabled": True,
            "duration_threshold_seconds": 600,
            "skip_head_seconds": 10,
            "skip_tail_seconds": 10,
            "interval_seconds": 1,
        },
    }
    short_regular_window = WindowFingerprint(
        "middle_probe",
        0,
        10,
        [FrameFingerprint(float(index * 10), 1, 1, False) for index in range(12)],
        "REVIEW: insufficient samples (12 < 30)",
    )
    fallback_window = WindowFingerprint(
        "short_video_fallback",
        10,
        1,
        [FrameFingerprint(float(index), 1, 1, False) for index in range(40)],
        None,
    )

    with patch(
        "recording_cleanup.frame_hash.build_window_fingerprint",
        side_effect=[short_regular_window, fallback_window],
    ):
        fingerprint = build_video_fingerprint(Path("dummy.mp4"), 120.0, config, ffmpeg_bin="ffmpeg")

    assert set(fingerprint.windows) == {"middle_probe", "short_video_fallback"}
    assert fingerprint.windows["middle_probe"].error == "REVIEW: insufficient samples (12 < 30)"
    assert fingerprint.error is None
