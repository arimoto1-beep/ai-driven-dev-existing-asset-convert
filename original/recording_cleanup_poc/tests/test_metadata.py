"""Tests for metadata extraction."""

from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

from recording_cleanup.metadata import probe_video


def test_probe_video_decodes_bytes_stdout() -> None:
    payload = (
        b'{"format":{"duration":"123.5"},"streams":['
        b'{"codec_type":"video","width":1920,"height":1080,"codec_name":"h264"},'
        b'{"codec_type":"audio","codec_name":"aac"}]}'
    )

    with patch("recording_cleanup.metadata.subprocess.run") as mock_run:
        mock_run.return_value = CompletedProcess(["ffprobe"], 0, stdout=payload, stderr=b"")

        metadata = probe_video("dummy.mp4")

    assert metadata.error is None
    assert metadata.duration == 123.5
    assert metadata.width == 1920
    assert metadata.height == 1080
    assert metadata.video_codec == "h264"
    assert metadata.audio_codec == "aac"
    assert metadata.has_video_stream is True
    assert metadata.has_audio_stream is True


def test_probe_video_handles_empty_stdout_as_error() -> None:
    with patch("recording_cleanup.metadata.subprocess.run") as mock_run:
        mock_run.return_value = CompletedProcess(["ffprobe"], 0, stdout=b"", stderr=b"")

        metadata = probe_video("dummy.mp4")

    assert metadata.error == "ffprobe failed: empty stdout"
    assert metadata.has_video_stream is False


def test_probe_video_handles_invalid_json_as_error() -> None:
    with patch("recording_cleanup.metadata.subprocess.run") as mock_run:
        mock_run.return_value = CompletedProcess(["ffprobe"], 0, stdout=b"not json", stderr=b"")

        metadata = probe_video("dummy.mp4")

    assert metadata.error is not None
    assert metadata.error.startswith("ffprobe failed: invalid json:")
    assert metadata.has_video_stream is False


def test_probe_video_decodes_timeout_output_safely() -> None:
    with patch("recording_cleanup.metadata.subprocess.run") as mock_run:
        mock_run.side_effect = TimeoutExpired(
            cmd=["ffprobe"],
            timeout=60,
            output=b"",
            stderr=b"\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\xa0\xe3\x82\xa2\xe3\x82\xa6\xe3\x83\x88",
        )

        metadata = probe_video("dummy.mp4")

    assert metadata.error == "タイムアウト"
    assert metadata.has_video_stream is False
