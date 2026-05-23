from recording_cleanup.sequence_match import (
    HashFrame,
    MatchConfig,
    WindowMatchResult,
    classify_candidate,
    compare_sequences,
    compare_windows,
)


def frame(value: int, low: bool = False) -> HashFrame:
    return HashFrame(phash=value, dhash=value, is_low_info=low)


def frames(count: int) -> list[HashFrame]:
    mask = (1 << 64) - 1
    return [frame(((i + 1) * 0x9E3779B97F4A7C15) & mask) for i in range(count)]


def test_detects_continuous_match_with_time_shift() -> None:
    seq_a = frames(220)
    seq_b = [frame(0xFFFFFFFFFFFFFFFF) for _ in range(12)] + frames(220)

    result = compare_sequences("early", seq_a, seq_b, MatchConfig(medium_min_continuous_match_seconds=180))

    assert result.best_offset_seconds == 12
    assert result.max_continuous_match_seconds == 220
    assert result.match_ratio == 1.0


def test_best_offset_seconds_prefers_longest_run() -> None:
    seq_a = frames(80)
    seq_b = [frame(0xFFFFFFFFFFFFFFFF) for _ in range(5)] + frames(80) + [frame(0)]

    result = compare_sequences("middle", seq_a, seq_b)

    assert result.best_offset_seconds == 5
    assert result.max_continuous_match_seconds == 80


def test_continuous_match_seconds_use_window_interval() -> None:
    seq_a = [HashFrame(frame.phash, frame.dhash, frame.is_low_info, interval_seconds=10) for frame in frames(12)]
    seq_b = [HashFrame(frame.phash, frame.dhash, frame.is_low_info, interval_seconds=10) for frame in frames(12)]

    result = compare_sequences("middle_probe", seq_a, seq_b, MatchConfig(medium_min_continuous_match_seconds=60))

    assert result.max_continuous_match_samples == 12
    assert result.max_continuous_match_seconds == 120
    assert result.strong_match_seconds == 120


def test_best_offset_seconds_use_window_interval() -> None:
    seq_a = [HashFrame(frame.phash, frame.dhash, frame.is_low_info, interval_seconds=10) for frame in frames(12)]
    seq_b = [frame(0xFFFFFFFFFFFFFFFF) for _ in range(2)] + seq_a

    result = compare_sequences("middle_probe", seq_a, seq_b)

    assert result.best_offset_seconds == 20
    assert result.max_continuous_match_samples == 12
    assert result.max_continuous_match_seconds == 120


def test_classifies_strong_medium_and_weak() -> None:
    config = MatchConfig(
        weak_min_continuous_match_seconds=60,
        medium_min_continuous_match_seconds=180,
        strong_min_continuous_match_seconds=300,
    )

    strong, _ = classify_candidate([result_with_run(300)], config)
    medium, _ = classify_candidate([result_with_run(180)], config)
    weak, _ = classify_candidate([result_with_run(60)], config)

    assert strong.name == "STRONG_CANDIDATE"
    assert medium.name == "MEDIUM_CANDIDATE"
    assert weak.name == "WEAK_CANDIDATE"


def test_multiple_medium_windows_classify_as_strong() -> None:
    config = MatchConfig(medium_min_continuous_match_seconds=180, strong_min_continuous_match_seconds=300)

    rank, reason = classify_candidate([result_with_run(180, "early"), result_with_run(180, "late")], config)

    assert rank.name == "STRONG_CANDIDATE"
    assert "multiple high-quality windows" in reason


def test_multiple_short_high_ratio_windows_classify_as_medium() -> None:
    config = MatchConfig(
        weak_min_continuous_match_seconds=60,
        medium_min_continuous_match_seconds=180,
        strong_min_continuous_match_seconds=300,
    )

    rank, reason = classify_candidate(
        [
            result_with_run(93, "early", match_ratio=0.88, avg_phash=6.44, avg_dhash=7.32),
            result_with_run(40, "middle", match_ratio=0.85, avg_phash=7.06, avg_dhash=7.21),
        ],
        config,
    )

    assert rank.name == "MEDIUM_CANDIDATE"
    assert "multiple high-ratio windows, but no strong continuous segment" in reason
    assert "early window: match_ratio=0.88" in reason
    assert "continuous=93s" in reason


def test_strong_min_continuous_match_seconds_is_configurable() -> None:
    strict = MatchConfig(strong_min_continuous_match_seconds=300)
    relaxed = MatchConfig(strong_min_continuous_match_seconds=240)

    strict_rank, _ = classify_candidate([result_with_run(240)], strict)
    relaxed_rank, relaxed_reason = classify_candidate([result_with_run(240)], relaxed)

    assert strict_rank.name == "MEDIUM_CANDIDATE"
    assert relaxed_rank.name == "STRONG_CANDIDATE"
    assert "continuous match >= 240s" in relaxed_reason


def test_low_information_frames_are_not_strong_matches() -> None:
    seq_a = [frame(12345, low=True) for _ in range(400)]
    seq_b = [frame(12345, low=True) for _ in range(400)]

    result = compare_sequences("early", seq_a, seq_b)
    rank, _ = classify_candidate([result])

    assert result.match_ratio == 1.0
    assert result.max_continuous_match_seconds == 0
    assert rank.name == "IGNORE"


def test_no_comparable_windows_is_ignore_not_review() -> None:
    result = compare_windows(
        {"short_video_fallback": frames(30)},
        {"early": frames(300), "middle": frames(300)},
    )

    assert result.candidate_type == "IGNORE"
    assert result.reason == "no comparable windows"


def test_empty_only_window_results_are_ignore_not_review() -> None:
    rank, reason = classify_candidate(
        [
            WindowMatchResult("early", 0, 0.0, 0, None, None, 0.0, 0, 0, "empty sequence"),
            WindowMatchResult("middle", 0, 0.0, 0, None, None, 0.0, 0, 0, "empty sequence"),
        ]
    )

    assert rank.name == "IGNORE"
    assert reason == "no windows with comparable frames"


def test_uncomparable_windows_do_not_hide_valid_weak_result() -> None:
    rank, reason = classify_candidate(
        [
            WindowMatchResult("early", 0, 0.0, 0, None, None, 0.0, 0, 0, "empty sequence"),
            result_with_run(60, "short_video_fallback"),
        ],
        MatchConfig(weak_min_continuous_match_seconds=60),
    )

    assert rank.name == "WEAK_CANDIDATE"
    assert "short_video_fallback window" in reason
    assert "early window" not in reason


def test_forced_review_remains_processing_error_review() -> None:
    result = compare_windows({}, {}, forced_review_reason="fingerprint failed")

    assert result.candidate_type == "REVIEW"
    assert result.reason == "fingerprint failed"


def result_with_run(
    seconds: int,
    name: str = "early",
    match_ratio: float = 1.0,
    avg_phash: float = 0.0,
    avg_dhash: float = 0.0,
) -> WindowMatchResult:
    return WindowMatchResult(
        window_name=name,
        best_offset_seconds=0,
        match_ratio=match_ratio,
        max_continuous_match_seconds=seconds,
        avg_phash_distance=avg_phash,
        avg_dhash_distance=avg_dhash,
        overall_similarity_score=match_ratio,
        compared_frames=max(seconds, 1),
        strong_match_seconds=seconds,
    )
