"""Tests for movie-specific filename rules."""

from recording_cleanup.movie_rules import TEXT_DIFF_NOTE, extract_movie_attributes, movie_reference_note


def test_detects_subtitled_version() -> None:
    attributes = extract_movie_attributes("映画_サンプル 字幕版.ts")

    assert attributes.is_movie is True
    assert attributes.is_subtitled is True


def test_detects_dubbed_version() -> None:
    attributes = extract_movie_attributes("シネマ サンプル 日本語吹替.m2ts")

    assert attributes.is_movie is True
    assert attributes.is_dubbed is True


def test_detects_wowow() -> None:
    attributes = extract_movie_attributes("WOWOW 映画「サンプル」.ts")

    assert attributes.is_wowow is True
    assert attributes.channel_hint == "WOWOW"


def test_detects_letterbox() -> None:
    attributes = extract_movie_attributes("映画_サンプル レターボックス.mp4")

    assert attributes.is_letterbox is True


def test_builds_reference_note_for_subtitle_and_dub_difference() -> None:
    subtitled = extract_movie_attributes("映画_サンプル 字幕版.ts")
    dubbed = extract_movie_attributes("映画_サンプル 吹替版.ts")

    note = movie_reference_note(subtitled, dubbed)

    assert note == TEXT_DIFF_NOTE


def test_builds_reference_note_for_wowow_difference() -> None:
    wowow = extract_movie_attributes("WOWOW 映画「サンプル」.ts")
    non_wowow = extract_movie_attributes("映画「サンプル」.ts")

    note = movie_reference_note(wowow, non_wowow)

    assert note == TEXT_DIFF_NOTE


def test_same_text_attributes_do_not_build_reference_note() -> None:
    left = extract_movie_attributes("映画_サンプル.ts")
    right = extract_movie_attributes("映画_サンプル.ts")

    note = movie_reference_note(left, right)

    assert note == ""


def test_letterbox_alone_does_not_build_reference_note() -> None:
    letterbox = extract_movie_attributes("映画_サンプル レターボックス.ts")
    normal = extract_movie_attributes("映画_サンプル.ts")

    note = movie_reference_note(letterbox, normal)

    assert note == ""
