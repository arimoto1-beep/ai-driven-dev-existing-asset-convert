"""Tests for the example configuration."""

from pathlib import Path

import yaml

from recording_cleanup.cli import load_config


CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.example.yaml"


def test_config_example_yaml_is_readable() -> None:
    with CONFIG_PATH.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)

    assert isinstance(config, dict)


def test_config_example_has_required_keys() -> None:
    config = load_config(CONFIG_PATH)

    assert config["tools"]["ffmpeg_path"] == "ffmpeg"
    assert config["tools"]["ffprobe_path"] == "ffprobe"
    assert config["video_extensions"]
    assert config["fingerprint"]["windows"]
    assert "phash_distance_threshold" in config["match"]
    assert "dhash_distance_threshold" in config["match"]
    assert "max_candidates" in config["report"]


def test_cli_load_config_accepts_config_example() -> None:
    config = load_config(CONFIG_PATH)

    assert isinstance(config, dict)
    assert config["tools"]["ffmpeg_path"] == "ffmpeg"
    assert config["tools"]["ffprobe_path"] == "ffprobe"


def test_config_example_coarse_middle_probe_has_window_min_samples() -> None:
    config = load_config(CONFIG_PATH)

    coarse_windows = config["coarse_example"]["fingerprint"]["windows"]
    middle_probe = next(window for window in coarse_windows if window["name"] == "middle_probe")

    assert middle_probe["window_seconds"] == 120
    assert middle_probe["interval_seconds"] == 10
    assert middle_probe["min_samples"] == 8
