"""Tests for report output."""

import json
from datetime import datetime
from pathlib import Path

from recording_cleanup.metadata import VideoMetadata
from recording_cleanup.movie_rules import extract_movie_attributes, movie_reference_note
from recording_cleanup.report import (
    DebugPairRow,
    ReportRow,
    ScannedFileRow,
    sort_rows,
    window_strength,
    write_debug_pairs,
    write_reports,
    write_scanned_files,
    write_summary,
)
from recording_cleanup.scanner import VideoFile
from recording_cleanup.sequence_match import PairMatchResult, WindowMatchResult


def test_movie_text_info_is_html_reference_only(tmp_path: Path) -> None:
    file_a = VideoFile(Path("映画_サンプル 字幕版.ts"), "映画_サンプル 字幕版.ts", 100, datetime(2026, 1, 1))
    file_b = VideoFile(Path("映画_サンプル 吹替版.ts"), "映画_サンプル 吹替版.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(3600.0, 1920, 1080, "h264", "aac", True, True)
    movie_a = extract_movie_attributes(file_a.file_path)
    movie_b = extract_movie_attributes(file_b.file_path)
    match = PairMatchResult(
        candidate_type="STRONG_CANDIDATE",
        best_window="early",
        best_offset_seconds=3,
        match_ratio=0.95,
        max_continuous_match_seconds=320,
        avg_phash_distance=2.5,
        avg_dhash_distance=3.5,
        overall_similarity_score=0.98,
        reason="a window has at least 5 minutes of continuous match",
        window_results=[
            WindowMatchResult("early", 3, 0.95, 320, 2.5, 3.5, 0.98, 400, 320),
        ],
    )

    csv_path, html_path = write_reports(
        [
            ReportRow(
                "STRONG_CANDIDATE",
                file_a,
                file_b,
                metadata,
                metadata,
                match,
                match.reason,
                movie_attributes_a=movie_a,
                movie_attributes_b=movie_b,
                movie_reference_note=movie_reference_note(movie_a, movie_b),
            )
        ],
        tmp_path,
    )

    csv_text = csv_path.read_text(encoding="utf-8-sig")
    html_text = html_path.read_text(encoding="utf-8")

    assert "movie_flags_a" not in csv_text
    assert "movie_reference_note" not in csv_text
    assert "video_codec_a" in csv_text.splitlines()[0]
    assert "audio_codec_b" in csv_text.splitlines()[0]
    assert "h264" in csv_text
    assert "aac" in csv_text
    assert "STRONG_CANDIDATE" in csv_text
    assert "Video codec: h264" in html_text
    assert "Audio codec: aac" in html_text
    assert "参考情報: 文字情報上の差分あり" in html_text
    assert "字幕/吹替/放送局差の可能性" in html_text
    assert "STRONG_CANDIDATE" in html_text


def test_report_includes_confidence_and_sorts_same_type_by_score(tmp_path: Path) -> None:
    file_a = VideoFile(Path("a.ts"), "a.ts", 100, datetime(2026, 1, 1))
    file_b = VideoFile(Path("b.ts"), "b.ts", 100, datetime(2026, 1, 1))
    file_c = VideoFile(Path("c.ts"), "c.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(3600.0, 1920, 1080, "h264", "aac", True, True)
    high = ReportRow(
        "WEAK_CANDIDATE",
        file_a,
        file_b,
        metadata,
        metadata,
        _match("WEAK_CANDIDATE", 0.85),
        "high weak",
    )
    low = ReportRow(
        "WEAK_CANDIDATE",
        file_a,
        file_c,
        metadata,
        metadata,
        _match("WEAK_CANDIDATE", 0.34),
        "low weak",
    )

    ordered = sort_rows([low, high])
    csv_path, html_path = write_reports([low, high], tmp_path)
    csv_text = csv_path.read_text(encoding="utf-8-sig")
    html_text = html_path.read_text(encoding="utf-8")

    assert ordered == [high, low]
    assert csv_text.splitlines()[0].startswith("candidate_type,confidence,")
    assert "recommended_action" in csv_text.splitlines()[0]
    assert "WEAK_CANDIDATE,HIGH" in csv_text
    assert "WEAK_CANDIDATE,LOW" in csv_text
    assert "LOW_PRIORITY_REVIEW" in csv_text
    assert "WEAK_CANDIDATE / confidence=HIGH" in html_text
    assert "WEAK_CANDIDATE / confidence=LOW" in html_text
    assert "推奨:" in html_text


def test_review_priority_summary_and_best_evidence_are_reported(tmp_path: Path) -> None:
    file_a = VideoFile(Path("a.ts"), "a.ts", 100, datetime(2026, 1, 1))
    file_b = VideoFile(Path("b.ts"), "b.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(3600.0, 1920, 1080, "h264", "aac", True, True)
    match = PairMatchResult(
        candidate_type="WEAK_CANDIDATE",
        best_window="early_probe",
        best_offset_seconds=0,
        match_ratio=0.40,
        max_continuous_match_seconds=20,
        avg_phash_distance=16.0,
        avg_dhash_distance=16.0,
        overall_similarity_score=0.50,
        reason="weak candidate",
        window_results=[
            WindowMatchResult("early_probe", 0, 0.40, 20, 16.0, 16.0, 0.50, 100, 20),
            WindowMatchResult("late_probe", 0, 0.70, 80, 9.0, 10.0, 0.62, 100, 80),
        ],
    )

    summary = {
        "scanned_files": 128,
        "target_files": 120,
        "compared_pairs": 7140,
        "report_output_candidates": 12,
        "strong_candidates": 1,
        "medium_candidates": 4,
        "weak_candidates": 7,
        "review_candidates": 0,
        "ignore_pairs": 7128,
        "elapsed_seconds": 123.4,
    }
    csv_path, html_path = write_reports(
        [ReportRow("WEAK_CANDIDATE", file_a, file_b, metadata, metadata, match, match.reason)],
        tmp_path,
        summary=summary,
    )
    csv_text = csv_path.read_text(encoding="utf-8-sig")
    html_text = html_path.read_text(encoding="utf-8")

    assert "review_priority" in csv_text.splitlines()[0]
    assert "recommended_action" in csv_text.splitlines()[0]
    assert "best_evidence_window" in csv_text.splitlines()[0]
    assert "WEAK_CANDIDATE,MEDIUM,MEDIUM,REVIEW" in csv_text
    assert "late_probe" in csv_text
    assert "late_probeで強めの一致あり" in csv_text
    assert "確認優先度: <strong>MEDIUM</strong>" in html_text
    assert "推奨: 確認" in html_text
    assert "要約: late_probeで強めの一致あり" in html_text
    assert "根拠window: late_probe / MEDIUM" in html_text
    assert "<th>Strength</th>" in html_text
    assert "Scanned files: 128" in html_text
    assert "Report candidates: 12" in html_text


def test_review_priority_mapping_and_sort_order() -> None:
    file_a = VideoFile(Path("a.ts"), "a.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(3600.0, 1920, 1080, "h264", "aac", True, True)
    strong = ReportRow("STRONG_CANDIDATE", file_a, None, metadata, None, _match("STRONG_CANDIDATE", 0.40), "strong")
    medium_high = ReportRow("MEDIUM_CANDIDATE", file_a, None, metadata, None, _match("MEDIUM_CANDIDATE", 0.85), "medium high")
    weak_medium = ReportRow("WEAK_CANDIDATE", file_a, None, metadata, None, _match("WEAK_CANDIDATE", 0.50), "weak medium")
    weak_low = ReportRow("WEAK_CANDIDATE", file_a, None, metadata, None, _match("WEAK_CANDIDATE", 0.20), "weak low")

    ordered = sort_rows([weak_low, weak_medium, medium_high, strong])

    assert ordered == [strong, medium_high, weak_medium, weak_low]


def test_window_strength_classification() -> None:
    assert window_strength(WindowMatchResult("w", 0, 0.85, 10, 10.0, 12.0, 0.8, 10, 10)) == "STRONG"
    assert window_strength(WindowMatchResult("w", 0, 0.20, 120, 30.0, 30.0, 0.4, 10, 120)) == "STRONG"
    assert window_strength(WindowMatchResult("w", 0, 0.60, 10, 14.0, 14.0, 0.6, 10, 10)) == "MEDIUM"
    assert window_strength(WindowMatchResult("w", 0, 0.20, 40, 30.0, 30.0, 0.4, 10, 40)) == "MEDIUM"
    assert window_strength(WindowMatchResult("w", 0, 0.30, 0, 30.0, 30.0, 0.3, 10, 0)) == "WEAK"
    assert window_strength(WindowMatchResult("w", 0, 0.10, 0, 30.0, 30.0, 0.1, 10, 0)) == "NONE"


def test_debug_pairs_include_review_fields(tmp_path: Path) -> None:
    file_a = VideoFile(Path("a.ts"), "a.ts", 100, datetime(2026, 1, 1))
    file_b = VideoFile(Path("b.ts"), "b.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(3600.0, 1920, 1080, "h264", "aac", True, True)
    match = PairMatchResult(
        candidate_type="WEAK_CANDIDATE",
        best_window="late_probe",
        best_offset_seconds=0,
        match_ratio=0.50,
        max_continuous_match_seconds=40,
        avg_phash_distance=12.0,
        avg_dhash_distance=12.0,
        overall_similarity_score=0.50,
        reason="weak",
        window_results=[WindowMatchResult("late_probe", 0, 0.50, 40, 12.0, 12.0, 0.50, 100, 40, max_continuous_match_samples=4)],
    )

    csv_path = write_debug_pairs([DebugPairRow(file_a, file_b, metadata, metadata, match)], tmp_path)
    csv_text = csv_path.read_text(encoding="utf-8-sig")

    assert "window_strength" in csv_text.splitlines()[0]
    assert "review_priority" in csv_text.splitlines()[0]
    assert "review_summary" in csv_text.splitlines()[0]
    assert "MEDIUM" in csv_text
    assert "late_probeで強めの一致あり" in csv_text


def test_scanned_files_csv_is_written(tmp_path: Path) -> None:
    video_file = VideoFile(Path("a.ts"), "a.ts", 100, datetime(2026, 1, 1))
    metadata = VideoMetadata(120.0, 1920, 1080, "h264", "aac", True, True)

    csv_path = write_scanned_files(
        [
            ScannedFileRow(
                video_file,
                metadata,
                "OK",
                window_count=3,
                sample_count_total=42,
            )
        ],
        tmp_path,
    )
    csv_text = csv_path.read_text(encoding="utf-8-sig")

    assert "file_path" in csv_text.splitlines()[0]
    assert "fingerprint_status" in csv_text.splitlines()[0]
    assert "sample_count_total" in csv_text.splitlines()[0]
    assert "video_codec" in csv_text.splitlines()[0]
    assert "audio_codec" in csv_text.splitlines()[0]
    assert "a.ts" in csv_text
    assert "OK" in csv_text
    assert "42" in csv_text
    assert "h264" in csv_text
    assert "aac" in csv_text


def test_summary_outputs_are_written(tmp_path: Path) -> None:
    summary = {
        "scanned_files": 3,
        "target_files": 2,
        "skipped_files": 1,
        "fingerprint_success": 2,
        "fingerprint_failed": 0,
        "compared_pairs": 1,
        "strong_candidates": 1,
        "medium_candidates": 0,
        "weak_candidates": 0,
        "review_candidates": 0,
        "ignore_pairs": 0,
        "report_output_candidates": 1,
        "elapsed_seconds": 1.23,
        "total_fingerprint_seconds": 1.0,
        "total_compare_seconds": 0.1,
        "average_fingerprint_seconds_per_file": 0.5,
    }

    txt_path, json_path = write_summary(summary, tmp_path)

    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    txt_text = txt_path.read_text(encoding="utf-8")
    assert loaded["strong_candidates"] == 1
    assert loaded["compared_pairs"] == 1
    assert "strong_candidates: 1" in txt_text
    assert "elapsed_seconds: 1.23" in txt_text


def _match(candidate_type: str, score: float) -> PairMatchResult:
    return PairMatchResult(
        candidate_type=candidate_type,
        best_window="early",
        best_offset_seconds=0,
        match_ratio=score,
        max_continuous_match_seconds=int(score * 100),
        avg_phash_distance=10.0,
        avg_dhash_distance=10.0,
        overall_similarity_score=score,
        reason=f"score {score}",
        window_results=[WindowMatchResult("early", 0, score, int(score * 100), 10.0, 10.0, score, 100, int(score * 100))],
    )
