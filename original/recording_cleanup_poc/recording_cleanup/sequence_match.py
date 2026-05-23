"""Time-shifted fingerprint sequence matching."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Iterable


class CandidateRank(IntEnum):
    IGNORE = 0
    REVIEW = 1
    WEAK_CANDIDATE = 2
    MEDIUM_CANDIDATE = 3
    STRONG_CANDIDATE = 4


@dataclass(frozen=True)
class HashFrame:
    phash: int | None
    dhash: int | None
    is_low_info: bool = False
    timestamp_seconds: float | None = None
    interval_seconds: int = 1


@dataclass(frozen=True)
class WindowMatchResult:
    window_name: str
    best_offset_seconds: int
    match_ratio: float
    max_continuous_match_seconds: int
    avg_phash_distance: float | None
    avg_dhash_distance: float | None
    overall_similarity_score: float
    compared_frames: int
    strong_match_seconds: int
    reason: str = ""
    max_continuous_match_samples: int = 0


@dataclass(frozen=True)
class PairMatchResult:
    candidate_type: str
    best_window: str
    best_offset_seconds: int
    match_ratio: float
    max_continuous_match_seconds: int
    avg_phash_distance: float | None
    avg_dhash_distance: float | None
    overall_similarity_score: float
    reason: str
    window_results: list[WindowMatchResult] = field(default_factory=list)


@dataclass(frozen=True)
class MatchConfig:
    phash_distance_threshold: int = 10
    dhash_distance_threshold: int = 12
    weak_min_continuous_match_seconds: int = 60
    medium_min_continuous_match_seconds: int = 180
    strong_min_continuous_match_seconds: int = 300
    multi_window_strong_min_match_ratio: float = 0.85
    multi_window_strong_max_avg_phash_distance: float = 8.0
    multi_window_strong_max_avg_dhash_distance: float = 8.0
    multi_window_strong_min_continuous_match_seconds: int = 180
    max_offset_seconds: int | None = None


def compare_sequences(
    window_name: str,
    frames_a: list[HashFrame],
    frames_b: list[HashFrame],
    config: MatchConfig | None = None,
) -> WindowMatchResult:
    """Compare two hash sequences while shifting them along time."""
    cfg = config or MatchConfig()
    if not frames_a or not frames_b:
        return WindowMatchResult(window_name, 0, 0.0, 0, None, None, 0.0, 0, 0, "empty sequence")

    interval_seconds = _sequence_interval_seconds(frames_a, frames_b)
    max_offset_samples = max(len(frames_a), len(frames_b)) - 1
    if cfg.max_offset_seconds is not None:
        max_offset_samples = min(max_offset_samples, max(0, cfg.max_offset_seconds // interval_seconds))

    best: WindowMatchResult | None = None
    for offset in range(-max_offset_samples, max_offset_samples + 1):
        result = _score_at_offset(window_name, frames_a, frames_b, offset, interval_seconds, cfg)
        if best is None or _window_sort_key(result) > _window_sort_key(best):
            best = result

    return best or WindowMatchResult(window_name, 0, 0.0, 0, None, None, 0.0, 0, 0, "no overlap")


def compare_windows(
    windows_a: dict[str, list[HashFrame]],
    windows_b: dict[str, list[HashFrame]],
    config: MatchConfig | None = None,
    forced_review_reason: str | None = None,
) -> PairMatchResult:
    """Compare same-name windows and classify the pair."""
    cfg = config or MatchConfig()
    if forced_review_reason:
        return PairMatchResult("REVIEW", "", 0, 0.0, 0, None, None, 0.0, forced_review_reason, [])

    results = [
        compare_sequences(name, windows_a[name], windows_b[name], cfg)
        for name in sorted(set(windows_a).intersection(windows_b))
    ]
    if not results:
        return PairMatchResult("IGNORE", "", 0, 0.0, 0, None, None, 0.0, "no comparable windows", [])

    best = max(results, key=_window_sort_key)
    rank, reason = classify_candidate(results, cfg)
    avg_score = _combined_similarity_score(results, cfg)
    return PairMatchResult(
        candidate_type=rank.name,
        best_window=best.window_name,
        best_offset_seconds=best.best_offset_seconds,
        match_ratio=best.match_ratio,
        max_continuous_match_seconds=best.max_continuous_match_seconds,
        avg_phash_distance=best.avg_phash_distance,
        avg_dhash_distance=best.avg_dhash_distance,
        overall_similarity_score=max(best.overall_similarity_score, avg_score),
        reason=reason,
        window_results=results,
    )


def classify_candidate(
    window_results: Iterable[WindowMatchResult],
    config: MatchConfig | None = None,
) -> tuple[CandidateRank, str]:
    cfg = config or MatchConfig()
    results = list(window_results)
    if not results:
        return CandidateRank.IGNORE, "no comparison result"
    useful_results = [r for r in results if r.compared_frames > 0]
    if not useful_results:
        return CandidateRank.IGNORE, "no windows with comparable frames"

    strong_windows = [r for r in useful_results if r.max_continuous_match_seconds >= cfg.strong_min_continuous_match_seconds]
    multi_window_strong_windows = [
        r
        for r in useful_results
        if _is_multi_window_strong_evidence(r, cfg)
        and r.max_continuous_match_seconds >= cfg.multi_window_strong_min_continuous_match_seconds
    ]
    high_ratio_windows = [r for r in useful_results if _is_multi_window_strong_evidence(r, cfg)]
    mediumish_windows = [
        r
        for r in useful_results
        if r.max_continuous_match_seconds >= cfg.medium_min_continuous_match_seconds
        or (r.match_ratio >= 0.45 and r.strong_match_seconds >= cfg.weak_min_continuous_match_seconds)
    ]
    weak_windows = [
        r
        for r in useful_results
        if r.max_continuous_match_seconds >= cfg.weak_min_continuous_match_seconds
        or (r.match_ratio >= 0.35 and r.strong_match_seconds >= cfg.weak_min_continuous_match_seconds)
    ]

    if strong_windows:
        best = max(strong_windows, key=_window_sort_key)
        return (
            CandidateRank.STRONG_CANDIDATE,
            _classification_reason(
                f"{best.window_name} window has continuous match >= {cfg.strong_min_continuous_match_seconds}s",
                useful_results,
            ),
        )
    if len(multi_window_strong_windows) >= 2:
        return (
            CandidateRank.STRONG_CANDIDATE,
            _classification_reason("multiple high-quality windows with sufficient continuous match", useful_results),
        )
    if len(high_ratio_windows) >= 2:
        return (
            CandidateRank.MEDIUM_CANDIDATE,
            _classification_reason(
                "multiple high-ratio windows, but no strong continuous segment",
                useful_results,
            ),
        )
    if any(r.max_continuous_match_seconds >= cfg.medium_min_continuous_match_seconds for r in useful_results):
        return (
            CandidateRank.MEDIUM_CANDIDATE,
            _classification_reason(
                f"a window has continuous match >= {cfg.medium_min_continuous_match_seconds}s",
                useful_results,
            ),
        )
    if weak_windows:
        return (
            CandidateRank.WEAK_CANDIDATE,
            _classification_reason(
                f"a window has continuous/scattered evidence around {cfg.weak_min_continuous_match_seconds}s",
                useful_results,
            ),
        )
    return CandidateRank.IGNORE, _classification_reason("similarity is low", useful_results)


def _score_at_offset(
    window_name: str,
    frames_a: list[HashFrame],
    frames_b: list[HashFrame],
    offset: int,
    interval_seconds: int,
    config: MatchConfig,
) -> WindowMatchResult:
    matches = 0
    strong_matches = 0
    current_run = 0
    max_run = 0
    compared = 0
    phash_distances: list[int] = []
    dhash_distances: list[int] = []

    for index_a, frame_a in enumerate(frames_a):
        index_b = index_a + offset
        if index_b < 0 or index_b >= len(frames_b):
            continue
        frame_b = frames_b[index_b]
        if frame_a.phash is None or frame_a.dhash is None or frame_b.phash is None or frame_b.dhash is None:
            current_run = 0
            continue

        compared += 1
        phash_distance = hamming_distance(frame_a.phash, frame_b.phash)
        dhash_distance = hamming_distance(frame_a.dhash, frame_b.dhash)
        phash_distances.append(phash_distance)
        dhash_distances.append(dhash_distance)

        hashes_match = (
            phash_distance <= config.phash_distance_threshold
            and dhash_distance <= config.dhash_distance_threshold
        )
        strong_match = hashes_match and not (frame_a.is_low_info and frame_b.is_low_info)
        if hashes_match:
            matches += 1
        if strong_match:
            strong_matches += 1
            current_run += 1
            max_run = max(max_run, current_run)
        else:
            current_run = 0

    match_ratio = matches / compared if compared else 0.0
    strong_ratio = strong_matches / compared if compared else 0.0
    avg_phash = sum(phash_distances) / len(phash_distances) if phash_distances else None
    avg_dhash = sum(dhash_distances) / len(dhash_distances) if dhash_distances else None
    max_run_seconds = max_run * interval_seconds
    strong_match_seconds = strong_matches * interval_seconds
    best_offset_seconds = offset * interval_seconds
    continuity_bonus = min(max_run_seconds / max(1, config.strong_min_continuous_match_seconds), 1.0)
    score = min(1.0, (strong_ratio * 0.55) + (match_ratio * 0.25) + (continuity_bonus * 0.20))

    return WindowMatchResult(
        window_name=window_name,
        best_offset_seconds=best_offset_seconds,
        match_ratio=match_ratio,
        max_continuous_match_seconds=max_run_seconds,
        avg_phash_distance=avg_phash,
        avg_dhash_distance=avg_dhash,
        overall_similarity_score=score,
        compared_frames=compared,
        strong_match_seconds=strong_match_seconds,
        max_continuous_match_samples=max_run,
    )


def hamming_distance(left: int, right: int) -> int:
    return (left ^ right).bit_count()


def _window_sort_key(result: WindowMatchResult) -> tuple[int, float, int, float]:
    return (
        result.max_continuous_match_seconds,
        result.overall_similarity_score,
        result.strong_match_seconds,
        result.match_ratio,
    )


def _combined_similarity_score(results: list[WindowMatchResult], config: MatchConfig) -> float:
    useful = [r for r in results if r.compared_frames > 0]
    if not useful:
        return 0.0
    strongish = sum(
        1
        for r in useful
        if r.max_continuous_match_seconds >= config.medium_min_continuous_match_seconds
        or r.overall_similarity_score >= 0.65
    )
    average = sum(r.overall_similarity_score for r in useful) / len(useful)
    multi_window_bonus = min(0.2, max(0, strongish - 1) * 0.1)
    return min(1.0, average + multi_window_bonus)


def _is_multi_window_strong_evidence(result: WindowMatchResult, config: MatchConfig) -> bool:
    if result.avg_phash_distance is None or result.avg_dhash_distance is None:
        return False
    return (
        result.match_ratio >= config.multi_window_strong_min_match_ratio
        and result.avg_phash_distance <= config.multi_window_strong_max_avg_phash_distance
        and result.avg_dhash_distance <= config.multi_window_strong_max_avg_dhash_distance
    )


def _classification_reason(summary: str, results: list[WindowMatchResult]) -> str:
    lines = [summary]
    lines.extend(_window_summary(result) for result in sorted(results, key=lambda r: r.window_name))
    return "\n".join(lines)


def _window_summary(result: WindowMatchResult) -> str:
    return (
        f"{result.window_name} window: "
        f"match_ratio={result.match_ratio:.2f}, "
        f"avg_phash={_fmt_distance(result.avg_phash_distance)}, "
        f"avg_dhash={_fmt_distance(result.avg_dhash_distance)}, "
        f"continuous={result.max_continuous_match_seconds}s, "
        f"best_offset={result.best_offset_seconds}s"
    )


def _fmt_distance(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _sequence_interval_seconds(frames_a: list[HashFrame], frames_b: list[HashFrame]) -> int:
    for frame in [*frames_a, *frames_b]:
        if frame.interval_seconds > 0:
            return frame.interval_seconds
    return 1
