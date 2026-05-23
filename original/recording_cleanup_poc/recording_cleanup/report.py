"""CSV and HTML reporting."""

from __future__ import annotations

import csv
import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from recording_cleanup.metadata import VideoMetadata
from recording_cleanup.movie_rules import MovieAttributes, movie_flags
from recording_cleanup.scanner import VideoFile
from recording_cleanup.sequence_match import PairMatchResult, WindowMatchResult


@dataclass(frozen=True)
class ReportRow:
    candidate_type: str
    file_a: VideoFile
    file_b: VideoFile | None
    metadata_a: VideoMetadata | None
    metadata_b: VideoMetadata | None
    match: PairMatchResult | None
    reason: str
    movie_attributes_a: MovieAttributes | None = None
    movie_attributes_b: MovieAttributes | None = None
    movie_reference_note: str = ""


@dataclass(frozen=True)
class DebugPairRow:
    file_a: VideoFile
    file_b: VideoFile
    metadata_a: VideoMetadata | None
    metadata_b: VideoMetadata | None
    match: PairMatchResult


@dataclass(frozen=True)
class ReportEvidence:
    confidence: str
    review_priority: str
    review_summary: str
    best_evidence_window: str
    best_evidence_window_strength: str
    strong_window_count: int
    medium_window_count: int
    weak_window_count: int
    best_evidence_continuous_seconds: int


@dataclass(frozen=True)
class ScannedFileRow:
    video_file: VideoFile
    metadata: VideoMetadata | None
    fingerprint_status: str
    window_count: int = 0
    sample_count_total: int = 0
    error: str = ""


CSV_FIELDS = [
    "candidate_type",
    "confidence",
    "review_priority",
    "recommended_action",
    "review_summary",
    "best_evidence_window",
    "best_evidence_window_strength",
    "strong_window_count",
    "medium_window_count",
    "weak_window_count",
    "file_a",
    "file_b",
    "duration_a",
    "duration_b",
    "size_a",
    "size_b",
    "resolution_a",
    "resolution_b",
    "video_codec_a",
    "video_codec_b",
    "audio_codec_a",
    "audio_codec_b",
    "best_window",
    "best_offset_seconds",
    "match_ratio",
    "max_continuous_match_seconds",
    "overall_similarity_score",
    "reason",
]


DEBUG_PAIR_FIELDS = [
    "file_a",
    "file_b",
    "duration_a",
    "duration_b",
    "window",
    "best_offset_seconds",
    "match_ratio",
    "max_continuous_match_seconds",
    "max_continuous_match_samples",
    "window_strength",
    "avg_phash_distance",
    "avg_dhash_distance",
    "overall_similarity_score",
    "candidate_type",
    "review_priority",
    "review_summary",
    "reason",
]


SCANNED_FILE_FIELDS = [
    "file_path",
    "file_name",
    "file_size",
    "duration",
    "resolution",
    "width",
    "height",
    "video_stream",
    "audio_stream",
    "video_codec",
    "audio_codec",
    "fingerprint_status",
    "window_count",
    "sample_count_total",
    "error",
]


def write_reports(rows: list[ReportRow], output_dir: str | Path, summary: dict[str, Any] | None = None) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "report.csv"
    html_path = output / "report.html"
    ordered = sort_rows(rows)
    write_csv(ordered, csv_path)
    write_html(ordered, html_path, summary=summary)
    return csv_path, html_path


def write_debug_pairs(rows: list[DebugPairRow], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "debug_pairs.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=DEBUG_PAIR_FIELDS)
        writer.writeheader()
        for row in rows:
            for data in _debug_pair_to_dicts(row):
                writer.writerow(data)
    return csv_path


def write_scanned_files(rows: list[ScannedFileRow], output_dir: str | Path) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "scanned_files.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=SCANNED_FILE_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(_scanned_file_to_dict(row))
    return csv_path


def write_summary(summary: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    json_path = output / "summary.json"
    txt_path = output / "summary.txt"
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    txt_path.write_text(_summary_text(summary), encoding="utf-8")
    return txt_path, json_path


def sort_rows(rows: list[ReportRow]) -> list[ReportRow]:
    priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    candidate_order = {"STRONG_CANDIDATE": 0, "MEDIUM_CANDIDATE": 1, "WEAK_CANDIDATE": 2, "REVIEW": 3, "IGNORE": 4}
    confidence_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    return sorted(
        rows,
        key=lambda row: (
            priority_order.get(_report_evidence(row).review_priority, 99),
            candidate_order.get(row.candidate_type, 99),
            confidence_order.get(_report_evidence(row).confidence, 99),
            -_report_evidence(row).best_evidence_continuous_seconds,
            -(row.match.overall_similarity_score if row.match else 0.0),
            row.file_a.file_name,
        ),
    )


def write_csv(rows: list[ReportRow], csv_path: Path) -> None:
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(_row_to_dict(row))


def write_html(rows: list[ReportRow], html_path: Path, summary: dict[str, Any] | None = None) -> None:
    visible_rows = [r for r in rows if r.candidate_type != "IGNORE"]
    summary_html = _render_summary(summary) if summary else ""
    body = "\n".join(_render_row(row) for row in visible_rows)
    document = f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <title>Recording Cleanup Candidate Report</title>
  <style>
    body {{ font-family: "Segoe UI", sans-serif; margin: 24px; color: #1f2933; background: #f6f8fa; }}
    h1 {{ font-size: 24px; margin-bottom: 16px; }}
    .candidate {{ background: #fff; border: 1px solid #d8dee4; border-radius: 8px; margin: 16px 0; padding: 16px; }}
    .rank {{ font-weight: 700; font-size: 15px; }}
    .STRONG_CANDIDATE {{ border-left: 6px solid #d92d20; }}
    .MEDIUM_CANDIDATE {{ border-left: 6px solid #f79009; }}
    .WEAK_CANDIDATE {{ border-left: 6px solid #2e90fa; }}
    .REVIEW {{ border-left: 6px solid #667085; }}
    .movie-reference {{ border: 1px solid #98a2b3; background: #f8fafc; color: #344054; border-radius: 6px; padding: 10px; margin: 12px 0; font-weight: 700; }}
    .reason {{ white-space: pre-line; }}
    .files {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; margin: 12px 0; }}
    .filebox {{ border: 1px solid #e5e7eb; border-radius: 6px; padding: 10px; background: #fbfcfd; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
    th, td {{ border-bottom: 1px solid #e5e7eb; padding: 6px 8px; text-align: left; }}
    th {{ background: #eef2f6; }}
    code {{ word-break: break-all; }}
  </style>
</head>
<body>
  <h1>Recording Cleanup Candidate Report</h1>
  {summary_html}
  {body or "<p>No visible candidates.</p>"}
</body>
</html>
"""
    html_path.write_text(document, encoding="utf-8")


def _row_to_dict(row: ReportRow) -> dict[str, object]:
    match = row.match
    evidence = _report_evidence(row)
    return {
        "candidate_type": row.candidate_type,
        "confidence": evidence.confidence,
        "review_priority": evidence.review_priority,
        "recommended_action": recommended_action(evidence.review_priority),
        "review_summary": evidence.review_summary,
        "best_evidence_window": evidence.best_evidence_window,
        "best_evidence_window_strength": evidence.best_evidence_window_strength,
        "strong_window_count": evidence.strong_window_count,
        "medium_window_count": evidence.medium_window_count,
        "weak_window_count": evidence.weak_window_count,
        "file_a": str(row.file_a.file_path),
        "file_b": str(row.file_b.file_path) if row.file_b else "",
        "duration_a": _duration(row.metadata_a),
        "duration_b": _duration(row.metadata_b),
        "size_a": row.file_a.file_size,
        "size_b": row.file_b.file_size if row.file_b else "",
        "resolution_a": row.metadata_a.resolution if row.metadata_a else "unknown",
        "resolution_b": row.metadata_b.resolution if row.metadata_b else "",
        "video_codec_a": _codec(row.metadata_a, "video"),
        "video_codec_b": _codec(row.metadata_b, "video"),
        "audio_codec_a": _codec(row.metadata_a, "audio"),
        "audio_codec_b": _codec(row.metadata_b, "audio"),
        "best_window": match.best_window if match else "",
        "best_offset_seconds": match.best_offset_seconds if match else "",
        "match_ratio": f"{match.match_ratio:.4f}" if match else "",
        "max_continuous_match_seconds": match.max_continuous_match_seconds if match else "",
        "overall_similarity_score": f"{match.overall_similarity_score:.4f}" if match else "",
        "reason": row.reason,
    }


def _debug_pair_to_dicts(row: DebugPairRow) -> list[dict[str, object]]:
    if not row.match.window_results:
        return [_debug_pair_to_dict(row)]
    return [_debug_pair_to_dict(row, window_name=result.window_name, window_result=result) for result in row.match.window_results]


def _debug_pair_to_dict(
    row: DebugPairRow,
    window_name: str | None = None,
    window_result: WindowMatchResult | None = None,
) -> dict[str, object]:
    result = window_result or row.match
    evidence = _report_evidence(
        ReportRow(row.match.candidate_type, row.file_a, row.file_b, row.metadata_a, row.metadata_b, row.match, row.match.reason)
    )
    return {
        "file_a": str(row.file_a.file_path),
        "file_b": str(row.file_b.file_path),
        "duration_a": _duration(row.metadata_a),
        "duration_b": _duration(row.metadata_b),
        "window": window_name or row.match.best_window,
        "best_offset_seconds": result.best_offset_seconds,
        "match_ratio": f"{result.match_ratio:.4f}",
        "max_continuous_match_seconds": result.max_continuous_match_seconds,
        "max_continuous_match_samples": getattr(result, "max_continuous_match_samples", ""),
        "window_strength": window_strength(result) if window_result else "",
        "avg_phash_distance": _fmt(result.avg_phash_distance),
        "avg_dhash_distance": _fmt(result.avg_dhash_distance),
        "overall_similarity_score": f"{result.overall_similarity_score:.4f}",
        "candidate_type": row.match.candidate_type,
        "review_priority": evidence.review_priority,
        "review_summary": evidence.review_summary,
        "reason": row.match.reason,
    }


def _render_row(row: ReportRow) -> str:
    data = _row_to_dict(row)
    window_table = _render_window_table(row.match) if row.match else ""
    movie_reference = _render_movie_reference(row.movie_reference_note)
    movie_flags_a = movie_flags(row.movie_attributes_a)
    movie_flags_b = movie_flags(row.movie_attributes_b)
    file_b = row.file_b.file_path if row.file_b else "(none)"
    meta_b = row.metadata_b.resolution if row.metadata_b else "unknown"
    return f"""<section class="candidate {html.escape(row.candidate_type)}">
  <div class="rank">{html.escape(row.candidate_type)} / confidence={html.escape(str(data["confidence"]))}</div>
  <div>確認優先度: <strong>{html.escape(str(data["review_priority"]))}</strong></div>
  <div>推奨: {html.escape(_recommended_action_label(str(data["recommended_action"])))}</div>
  <div>要約: {html.escape(str(data["review_summary"]))}</div>
  <div>根拠window: {html.escape(str(data["best_evidence_window"]))} / {html.escape(str(data["best_evidence_window_strength"]))}</div>
  <p class="reason">{html.escape(str(data["reason"]))}</p>
  {movie_reference}
  <div class="files">
    <div class="filebox"><strong>File A</strong><br><code>{html.escape(str(row.file_a.file_path))}</code><br>Size: {row.file_a.file_size}<br>Duration: {_duration(row.metadata_a)}<br>Resolution: {html.escape(row.metadata_a.resolution if row.metadata_a else "unknown")}<br>Video codec: {html.escape(_codec(row.metadata_a, "video"))}<br>Audio codec: {html.escape(_codec(row.metadata_a, "audio"))}<br>Movie: {html.escape(movie_flags_a)}</div>
    <div class="filebox"><strong>File B</strong><br><code>{html.escape(str(file_b))}</code><br>Size: {row.file_b.file_size if row.file_b else ""}<br>Duration: {_duration(row.metadata_b)}<br>Resolution: {html.escape(meta_b)}<br>Video codec: {html.escape(_codec(row.metadata_b, "video"))}<br>Audio codec: {html.escape(_codec(row.metadata_b, "audio"))}<br>Movie: {html.escape(movie_flags_b)}</div>
  </div>
  <table>
    <tr><th>Best window</th><th>Offset</th><th>Match ratio</th><th>Max continuous</th><th>Score</th></tr>
    <tr><td>{html.escape(str(data["best_window"]))}</td><td>{data["best_offset_seconds"]}</td><td>{data["match_ratio"]}</td><td>{data["max_continuous_match_seconds"]}</td><td>{data["overall_similarity_score"]}</td></tr>
  </table>
  {window_table}
</section>"""


def _render_movie_reference(note: str) -> str:
    if not note:
        return ""
    return f'<div class="movie-reference">参考情報: {html.escape(note)}</div>'


def _render_window_table(match: PairMatchResult | None) -> str:
    if match is None:
        return ""
    rows = "\n".join(
        f"<tr><td>{html.escape(r.window_name)}</td><td>{window_strength(r)}</td><td>{r.best_offset_seconds}</td><td>{r.match_ratio:.4f}</td><td>{r.max_continuous_match_seconds}</td><td>{r.overall_similarity_score:.4f}</td><td>{_fmt(r.avg_phash_distance)}</td><td>{_fmt(r.avg_dhash_distance)}</td></tr>"
        for r in match.window_results
    )
    return f"""<table>
    <tr><th>Window</th><th>Strength</th><th>Offset</th><th>Match ratio</th><th>Max continuous</th><th>Score</th><th>Avg pHash distance</th><th>Avg dHash distance</th></tr>
    {rows}
  </table>"""


def _duration(metadata: VideoMetadata | None) -> str:
    if metadata is None or metadata.duration is None:
        return ""
    return f"{metadata.duration:.1f}"


def _codec(metadata: VideoMetadata | None, stream_type: str) -> str:
    if metadata is None:
        return ""
    if stream_type == "video":
        return metadata.video_codec or ""
    if stream_type == "audio":
        return metadata.audio_codec or ""
    return ""


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def _confidence(match: PairMatchResult | None) -> str:
    if match is None:
        return "LOW"
    score = match.overall_similarity_score
    if score >= 0.75:
        return "HIGH"
    if score >= 0.45:
        return "MEDIUM"
    return "LOW"


def recommended_action(review_priority: str) -> str:
    if review_priority == "HIGH":
        return "PRIORITY_REVIEW"
    if review_priority == "MEDIUM":
        return "REVIEW"
    return "LOW_PRIORITY_REVIEW"


def window_strength(result: WindowMatchResult) -> str:
    phash = result.avg_phash_distance
    dhash = result.avg_dhash_distance
    has_strong_distances = phash is not None and dhash is not None and phash <= 10 and dhash <= 12
    has_medium_distances = phash is not None and dhash is not None and phash <= 14 and dhash <= 14
    if (result.match_ratio >= 0.85 and has_strong_distances) or result.max_continuous_match_seconds >= 120:
        return "STRONG"
    if (result.match_ratio >= 0.60 and has_medium_distances) or result.max_continuous_match_seconds >= 40:
        return "MEDIUM"
    if result.match_ratio >= 0.30 or result.max_continuous_match_seconds >= 15:
        return "WEAK"
    return "NONE"


def _report_evidence(row: ReportRow) -> ReportEvidence:
    confidence = _confidence(row.match)
    best_window = _best_evidence_window(row.match)
    strengths = [window_strength(result) for result in row.match.window_results] if row.match else []
    strength = window_strength(best_window) if best_window else ""
    review_summary = _review_summary(row, best_window, strength)
    return ReportEvidence(
        confidence=confidence,
        review_priority=_review_priority(row.candidate_type, confidence),
        review_summary=review_summary,
        best_evidence_window=best_window.window_name if best_window else "",
        best_evidence_window_strength=strength,
        strong_window_count=strengths.count("STRONG"),
        medium_window_count=strengths.count("MEDIUM"),
        weak_window_count=strengths.count("WEAK"),
        best_evidence_continuous_seconds=best_window.max_continuous_match_seconds if best_window else 0,
    )


def _review_priority(candidate_type: str, confidence: str) -> str:
    if candidate_type == "STRONG_CANDIDATE":
        return "HIGH"
    if candidate_type == "MEDIUM_CANDIDATE" and confidence == "HIGH":
        return "HIGH"
    if candidate_type == "MEDIUM_CANDIDATE":
        return "MEDIUM"
    if candidate_type == "WEAK_CANDIDATE" and confidence == "MEDIUM":
        return "MEDIUM"
    if candidate_type == "WEAK_CANDIDATE":
        return "LOW"
    if candidate_type == "REVIEW":
        return "LOW"
    return "LOW"


def _best_evidence_window(match: PairMatchResult | None) -> WindowMatchResult | None:
    if match is None or not match.window_results:
        return None
    return max(match.window_results, key=_evidence_sort_key)


def _evidence_sort_key(result: WindowMatchResult) -> tuple[int, int, float, float, float, float]:
    strength_order = {"NONE": 0, "WEAK": 1, "MEDIUM": 2, "STRONG": 3}
    phash = result.avg_phash_distance if result.avg_phash_distance is not None else 99.0
    dhash = result.avg_dhash_distance if result.avg_dhash_distance is not None else 99.0
    return (
        strength_order[window_strength(result)],
        result.max_continuous_match_seconds,
        result.match_ratio,
        -phash,
        -dhash,
        result.overall_similarity_score,
    )


def _review_summary(row: ReportRow, best_window: WindowMatchResult | None, strength: str) -> str:
    if row.movie_reference_note:
        return "映像は近いが字幕/吹替/放送局差の可能性あり"
    if row.candidate_type == "REVIEW":
        return "処理異常のため確認が必要"
    if best_window is None:
        return "根拠windowなし"
    if best_window.max_continuous_match_seconds >= 300:
        return f"{best_window.window_name}で{best_window.max_continuous_match_seconds}秒連続一致"
    if best_window.max_continuous_match_seconds >= 120:
        return f"{best_window.window_name}で{best_window.max_continuous_match_seconds}秒連続一致。かなり強い候補"
    if _count_windows_at_least(row.match, "MEDIUM") >= 2:
        return "複数windowで一致傾向あり"
    if strength in {"STRONG", "MEDIUM"} and "late" in best_window.window_name:
        return f"{best_window.window_name}で強めの一致あり"
    if strength == "MEDIUM":
        return f"{best_window.window_name}で強めの一致あり"
    return "一部windowのみ弱一致。要確認"


def _count_windows_at_least(match: PairMatchResult | None, minimum: str) -> int:
    strength_order = {"NONE": 0, "WEAK": 1, "MEDIUM": 2, "STRONG": 3}
    if match is None:
        return 0
    return sum(1 for result in match.window_results if strength_order[window_strength(result)] >= strength_order[minimum])


def _recommended_action_label(action: str) -> str:
    labels = {
        "PRIORITY_REVIEW": "優先確認",
        "REVIEW": "確認",
        "LOW_PRIORITY_REVIEW": "低優先で確認",
    }
    return labels.get(action, action)


def _render_summary(summary: dict[str, Any]) -> str:
    return f"""<section class="summary">
  <h2>Summary</h2>
  <p>Scanned files: {html.escape(str(summary.get("scanned_files", 0)))}<br>
  Target files: {html.escape(str(summary.get("target_files", 0)))}<br>
  Compared pairs: {html.escape(str(summary.get("compared_pairs", 0)))}<br>
  Report candidates: {html.escape(str(summary.get("report_output_candidates", 0)))}<br>
  STRONG: {html.escape(str(summary.get("strong_candidates", 0)))} / MEDIUM: {html.escape(str(summary.get("medium_candidates", 0)))} / WEAK: {html.escape(str(summary.get("weak_candidates", 0)))} / REVIEW: {html.escape(str(summary.get("review_candidates", 0)))}<br>
  IGNORE: {html.escape(str(summary.get("ignore_pairs", 0)))}<br>
  Elapsed: {html.escape(str(summary.get("elapsed_seconds", 0)))} seconds</p>
</section>"""


def _scanned_file_to_dict(row: ScannedFileRow) -> dict[str, object]:
    metadata = row.metadata
    return {
        "file_path": str(row.video_file.file_path),
        "file_name": row.video_file.file_name,
        "file_size": row.video_file.file_size,
        "duration": _duration(metadata),
        "resolution": metadata.resolution if metadata else "",
        "width": metadata.width if metadata and metadata.width is not None else "",
        "height": metadata.height if metadata and metadata.height is not None else "",
        "video_stream": metadata.has_video_stream if metadata else "",
        "audio_stream": metadata.has_audio_stream if metadata else "",
        "video_codec": _codec(metadata, "video"),
        "audio_codec": _codec(metadata, "audio"),
        "fingerprint_status": row.fingerprint_status,
        "window_count": row.window_count,
        "sample_count_total": row.sample_count_total,
        "error": row.error,
    }


def _summary_text(summary: dict[str, Any]) -> str:
    lines = [
        f"scanned_files: {summary.get('scanned_files', 0)}",
        f"target_files: {summary.get('target_files', 0)}",
        f"skipped_files: {summary.get('skipped_files', 0)}",
        f"fingerprint_success: {summary.get('fingerprint_success', 0)}",
        f"fingerprint_failed: {summary.get('fingerprint_failed', 0)}",
        f"compared_pairs: {summary.get('compared_pairs', 0)}",
        f"strong_candidates: {summary.get('strong_candidates', 0)}",
        f"medium_candidates: {summary.get('medium_candidates', 0)}",
        f"weak_candidates: {summary.get('weak_candidates', 0)}",
        f"review_candidates: {summary.get('review_candidates', 0)}",
        f"ignore_pairs: {summary.get('ignore_pairs', 0)}",
        f"report_output_candidates: {summary.get('report_output_candidates', 0)}",
        f"elapsed_seconds: {summary.get('elapsed_seconds', 0)}",
        f"total_fingerprint_seconds: {summary.get('total_fingerprint_seconds', 0)}",
        f"total_compare_seconds: {summary.get('total_compare_seconds', 0)}",
        f"average_fingerprint_seconds_per_file: {summary.get('average_fingerprint_seconds_per_file', 0)}",
    ]
    return "\n".join(lines) + "\n"
