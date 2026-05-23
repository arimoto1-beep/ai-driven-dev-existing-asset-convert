"""Command line interface for the recording cleanup candidate PoC."""

from __future__ import annotations

import argparse
import time
from itertools import combinations
from pathlib import Path
from typing import Any

import yaml

from recording_cleanup.frame_hash import VideoFingerprint, build_video_fingerprint
from recording_cleanup.metadata import VideoMetadata, probe_video
from recording_cleanup.movie_rules import MovieAttributes, extract_movie_attributes, movie_reference_note
from recording_cleanup.report import (
    DebugPairRow,
    ReportRow,
    ScannedFileRow,
    write_debug_pairs,
    write_reports,
    write_scanned_files,
    write_summary,
)
from recording_cleanup.scanner import VideoFile, scan_video_files
from recording_cleanup.sequence_match import HashFrame, MatchConfig, compare_windows


def main(argv: list[str] | None = None) -> int:
    started_at = time.perf_counter()
    args = parse_args(argv)
    config = load_config(args.config)
    tools_config = config.get("tools", {})
    ffmpeg_bin = tools_config.get("ffmpeg_path") or "ffmpeg"
    ffprobe_bin = tools_config.get("ffprobe_path") or "ffprobe"
    output_dir = Path(args.output)
    thumbnail_dir = output_dir / "thumbnails" if args.with_thumbnails else None

    files = scan_video_files(args.root, config["video_extensions"], args.max_files)
    if args.verbose:
        print(f"scanned {len(files)} video files")

    metadata_by_path: dict[Path, VideoMetadata] = {}
    movie_attributes_by_path: dict[Path, MovieAttributes] = {}
    review_rows: list[ReportRow] = []
    eligible: list[VideoFile] = []
    scanned_status_by_path: dict[Path, ScannedFileRow] = {}
    min_height = int(config.get("hd_filter", {}).get("min_height", 720))

    for video_file in files:
        movie_attributes = extract_movie_attributes(video_file.file_path)
        movie_attributes_by_path[video_file.file_path] = movie_attributes
        metadata = probe_video(video_file.file_path, ffprobe_bin=ffprobe_bin)
        metadata_by_path[video_file.file_path] = metadata
        if args.verbose:
            print(
                "ffprobe "
                f"{video_file.file_path}: "
                f"duration={_format_duration(metadata)}, "
                f"resolution={metadata.resolution}, "
                f"video_stream={metadata.has_video_stream}, "
                f"audio_stream={metadata.has_audio_stream}"
            )
        review_reason = metadata_review_reason(metadata, min_height)
        if review_reason:
            scanned_status_by_path[video_file.file_path] = ScannedFileRow(
                video_file,
                metadata,
                "FAILED" if metadata.error else "REVIEW",
                error=review_reason,
            )
            review_rows.append(
                ReportRow(
                    "REVIEW",
                    video_file,
                    None,
                    metadata,
                    None,
                    None,
                    review_reason,
                    movie_attributes_a=movie_attributes,
                )
            )
            continue
        if metadata.height is not None and metadata.height < min_height:
            scanned_status_by_path[video_file.file_path] = ScannedFileRow(
                video_file,
                metadata,
                "SKIPPED",
                error=f"height below min_height ({metadata.height} < {min_height})",
            )
            continue
        eligible.append(video_file)

    fingerprints: dict[Path, VideoFingerprint] = {}
    total_fingerprint_seconds = 0.0
    for video_file in eligible:
        metadata = metadata_by_path[video_file.file_path]
        try:
            fingerprint_started_at = time.perf_counter()
            fingerprint = build_video_fingerprint(
                video_file.file_path,
                metadata.duration or 0,
                config["fingerprint"],
                with_thumbnails=args.with_thumbnails,
                thumbnail_dir=thumbnail_dir,
                ffmpeg_bin=ffmpeg_bin,
                verbose=args.verbose,
            )
            fingerprint_seconds = time.perf_counter() - fingerprint_started_at
            total_fingerprint_seconds += fingerprint_seconds
            fingerprints[video_file.file_path] = fingerprint
            scanned_status_by_path[video_file.file_path] = ScannedFileRow(
                video_file,
                metadata,
                "REVIEW" if fingerprint.error else "OK",
                window_count=len(fingerprint.windows),
                sample_count_total=_fingerprint_sample_count(fingerprint),
                error=fingerprint.error or "",
            )
            if args.verbose:
                print(f"fingerprint {video_file.file_path}:")
                for window_name in _fingerprint_window_names(config["fingerprint"], fingerprint):
                    window = fingerprint.windows.get(window_name)
                    sample_count = len(window.frames) if window else 0
                    print(f"  {window_name} samples: {sample_count}")
            if fingerprint.error:
                review_rows.append(
                    ReportRow(
                        "REVIEW",
                        video_file,
                        None,
                        metadata,
                        None,
                        None,
                        f"fingerprint error: {fingerprint.error}",
                        movie_attributes_a=movie_attributes_by_path.get(video_file.file_path),
                    )
                )
        except Exception as exc:
            scanned_status_by_path[video_file.file_path] = ScannedFileRow(
                video_file,
                metadata,
                "FAILED",
                error=f"fingerprint failed: {exc}",
            )
            review_rows.append(
                ReportRow(
                    "REVIEW",
                    video_file,
                    None,
                    metadata,
                    None,
                    None,
                    f"fingerprint failed: {exc}",
                    movie_attributes_a=movie_attributes_by_path.get(video_file.file_path),
                )
            )

    match_config = MatchConfig(**config.get("match", {}))
    candidate_rows: list[ReportRow] = []
    debug_pair_rows: list[DebugPairRow] = []
    compared_pair_count = 0
    total_compare_seconds = 0.0
    candidate_type_counts = {
        "STRONG_CANDIDATE": 0,
        "MEDIUM_CANDIDATE": 0,
        "WEAK_CANDIDATE": 0,
        "REVIEW": 0,
        "IGNORE": 0,
    }
    for file_a, file_b in combinations(eligible, 2):
        fp_a = fingerprints.get(file_a.file_path)
        fp_b = fingerprints.get(file_b.file_path)
        if fp_a is None or fp_b is None:
            continue
        compared_pair_count += 1
        compare_started_at = time.perf_counter()
        match = compare_windows(_to_hash_windows(fp_a), _to_hash_windows(fp_b), match_config)
        total_compare_seconds += time.perf_counter() - compare_started_at
        candidate_type_counts[match.candidate_type] = candidate_type_counts.get(match.candidate_type, 0) + 1
        debug_pair_rows.append(
            DebugPairRow(
                file_a,
                file_b,
                metadata_by_path[file_a.file_path],
                metadata_by_path[file_b.file_path],
                match,
            )
        )
        if args.verbose:
            print(
                "pair "
                f"{file_a.file_path} <-> {file_b.file_path}: "
                f"{match.candidate_type} ({match.reason})"
            )
        if match.candidate_type == "IGNORE":
            continue
        movie_attributes_a = movie_attributes_by_path[file_a.file_path]
        movie_attributes_b = movie_attributes_by_path[file_b.file_path]
        candidate_rows.append(
            ReportRow(
                match.candidate_type,
                file_a,
                file_b,
                metadata_by_path[file_a.file_path],
                metadata_by_path[file_b.file_path],
                match,
                match.reason,
                movie_attributes_a=movie_attributes_a,
                movie_attributes_b=movie_attributes_b,
                movie_reference_note=movie_reference_note(movie_attributes_a, movie_attributes_b),
            )
        )
    if args.verbose:
        print(f"compared {compared_pair_count} pairs")

    max_candidates = int(config.get("report", {}).get("max_candidates", 500))
    rows = candidate_rows[:max_candidates] + review_rows
    summary = _build_summary(
        files=files,
        eligible=eligible,
        scanned_rows=list(scanned_status_by_path.values()),
        compared_pair_count=compared_pair_count,
        candidate_type_counts=candidate_type_counts,
        report_rows=rows,
        elapsed_seconds=time.perf_counter() - started_at,
        total_fingerprint_seconds=total_fingerprint_seconds,
        total_compare_seconds=total_compare_seconds,
    )
    csv_path, html_path = write_reports(rows, output_dir, summary=summary)
    debug_csv_path = write_debug_pairs(debug_pair_rows, output_dir)
    scanned_csv_path = write_scanned_files(
        [scanned_status_by_path[file.file_path] for file in files if file.file_path in scanned_status_by_path],
        output_dir,
    )
    summary_txt_path, summary_json_path = write_summary(summary, output_dir)
    if args.verbose:
        print(f"wrote {csv_path}")
        print(f"wrote {html_path}")
        print(f"wrote {debug_csv_path}")
        print(f"wrote {scanned_csv_path}")
        print(f"wrote {summary_txt_path}")
        print(f"wrote {summary_json_path}")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find visually similar recording candidates.")
    parser.add_argument("--root", required=True, help="Root directory to scan recursively.")
    parser.add_argument("--config", default="config.example.yaml", help="YAML configuration path.")
    parser.add_argument("--output", required=True, help="Directory for report.csv and report.html.")
    parser.add_argument("--max-files", type=int, default=None, help="Stop scanning after this many files.")
    parser.add_argument("--with-thumbnails", action="store_true", help="Enable optional thumbnail output.")
    parser.add_argument("--verbose", action="store_true", help="Print progress.")
    return parser.parse_args(argv)


def load_config(config_path: str | Path) -> dict[str, Any]:
    with Path(config_path).open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def metadata_review_reason(metadata: VideoMetadata, min_height: int) -> str | None:
    if metadata.error:
        return f"ffprobe failed: {metadata.error}"
    if not metadata.has_video_stream:
        return "no video stream"
    if metadata.duration is None:
        return "duration is unknown"
    if metadata.height is None:
        return "height is unknown"
    return None


def _format_duration(metadata: VideoMetadata) -> str:
    if metadata.duration is None:
        return "unknown"
    return f"{metadata.duration:.1f}"


def _fingerprint_sample_count(fingerprint: VideoFingerprint) -> int:
    return sum(len(window.frames) for window in fingerprint.windows.values())


def _build_summary(
    files: list[VideoFile],
    eligible: list[VideoFile],
    scanned_rows: list[ScannedFileRow],
    compared_pair_count: int,
    candidate_type_counts: dict[str, int],
    report_rows: list[ReportRow],
    elapsed_seconds: float,
    total_fingerprint_seconds: float,
    total_compare_seconds: float,
) -> dict[str, object]:
    fingerprint_success = sum(1 for row in scanned_rows if row.fingerprint_status == "OK")
    fingerprint_failed = sum(1 for row in scanned_rows if row.fingerprint_status == "FAILED")
    fingerprint_attempts = fingerprint_success + sum(1 for row in scanned_rows if row.fingerprint_status == "REVIEW")
    average_fingerprint_seconds = total_fingerprint_seconds / fingerprint_attempts if fingerprint_attempts else 0.0
    return {
        "scanned_files": len(files),
        "target_files": len(eligible),
        "skipped_files": sum(1 for row in scanned_rows if row.fingerprint_status == "SKIPPED"),
        "fingerprint_success": fingerprint_success,
        "fingerprint_failed": fingerprint_failed,
        "compared_pairs": compared_pair_count,
        "strong_candidates": candidate_type_counts.get("STRONG_CANDIDATE", 0),
        "medium_candidates": candidate_type_counts.get("MEDIUM_CANDIDATE", 0),
        "weak_candidates": candidate_type_counts.get("WEAK_CANDIDATE", 0),
        "review_candidates": len([row for row in report_rows if row.candidate_type == "REVIEW"]),
        "ignore_pairs": candidate_type_counts.get("IGNORE", 0),
        "report_output_candidates": len(report_rows),
        "elapsed_seconds": round(elapsed_seconds, 3),
        "total_fingerprint_seconds": round(total_fingerprint_seconds, 3),
        "total_compare_seconds": round(total_compare_seconds, 3),
        "average_fingerprint_seconds_per_file": round(average_fingerprint_seconds, 3),
    }


def _fingerprint_window_names(fingerprint_config: dict[str, Any], fingerprint: VideoFingerprint) -> list[str]:
    names = [str(window["name"]) for window in fingerprint_config.get("windows", []) if "name" in window]
    return names + [name for name in fingerprint.windows if name not in names]


def _to_hash_windows(fingerprint: VideoFingerprint) -> dict[str, list[HashFrame]]:
    return {
        name: [
            HashFrame(frame.phash, frame.dhash, frame.is_low_info, frame.timestamp_seconds, window.interval_seconds)
            for frame in window.frames
        ]
        for name, window in fingerprint.windows.items()
    }


if __name__ == "__main__":
    raise SystemExit(main())
