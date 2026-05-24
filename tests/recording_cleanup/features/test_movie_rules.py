"""Tests for recording_cleanup/features/movie_rules.py.

Test plan: docs/recording_cleanup/features/030_extract_movie_attributes/23_test_plan.md
Test IDs : T-DA (dataclass), T-EX (extract), T-VK (version_keywords),
           T-MA (_matches_any), T-FL (movie_flags), T-RN (movie_reference_note),
           T-BD (boundary)
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
import sys

import pytest


ROOT_DIR = Path(__file__).resolve().parents[3]
SRC_DIR = ROOT_DIR / "src"
sys.path.insert(0, str(SRC_DIR))

from recording_cleanup.features.movie_rules import (
    MovieAttributes,
    TEXT_DIFF_NOTE,
    _matches_any,
    extract_movie_attributes,
    movie_flags,
    movie_reference_note,
)

# Python 3.11+ has FrozenInstanceError; earlier versions raise AttributeError.
_FrozenError = getattr(dataclasses, "FrozenInstanceError", AttributeError)


def make_attrs(**kwargs) -> MovieAttributes:
    """Build a MovieAttributes with all-False defaults, overridden by kwargs."""
    defaults: dict = dict(
        is_movie=False,
        is_subtitled=False,
        is_dubbed=False,
        is_bilingual=False,
        is_letterbox=False,
        is_uncut=False,
        is_cut=False,
        is_wowow=False,
        channel_hint=None,
        version_keywords=(),
    )
    defaults.update(kwargs)
    return MovieAttributes(**defaults)


# ---------------------------------------------------------------------------
# T-DA: MovieAttributes dataclass and has_movie_signal property
# ---------------------------------------------------------------------------

class TestMovieAttributesDataclass:

    def test_da_01_frozen_raises_on_field_assignment(self):
        attrs = extract_movie_attributes("映画_サンプル.ts")
        with pytest.raises(_FrozenError):
            attrs.is_movie = False  # type: ignore[misc]

    def test_da_02_field_count_is_ten(self):
        assert len(dataclasses.fields(MovieAttributes)) == 10

    def test_da_03_has_movie_signal_true_when_is_movie(self):
        attrs = make_attrs(is_movie=True)
        assert attrs.has_movie_signal is True

    def test_da_04_has_movie_signal_true_when_version_keywords_nonempty(self):
        attrs = make_attrs(version_keywords=("test",))
        assert attrs.has_movie_signal is True

    def test_da_05_has_movie_signal_true_when_channel_hint_notnone(self):
        attrs = make_attrs(channel_hint="WOWOW")
        assert attrs.has_movie_signal is True

    def test_da_06_has_movie_signal_false_when_all_absent(self):
        attrs = make_attrs()
        assert attrs.has_movie_signal is False

    def test_da_07_has_movie_signal_true_for_wowow_only_no_movie_keyword(self):
        # is_movie=False, but version_keywords=("WOWOW",) is non-empty → True
        attrs = extract_movie_attributes("WOWOW サンプル.ts")
        assert attrs.is_movie is False
        assert attrs.has_movie_signal is True


# ---------------------------------------------------------------------------
# T-EX: extract_movie_attributes()
# ---------------------------------------------------------------------------

class TestExtractMovieAttributes:

    def test_ex_01_path_type_ignores_directory_part(self):
        result = extract_movie_attributes(Path("/data/録画/映画_サンプル.ts"))
        assert result.is_movie is True

    def test_ex_02_str_fullpath_ignores_directory_part(self):
        result = extract_movie_attributes("/data/録画/映画_サンプル.ts")
        assert result.is_movie is True

    def test_ex_03_no_keyword_match_all_false_empty_tuple(self):
        result = extract_movie_attributes("ドラマ_サンプル.ts")
        assert result.is_movie is False
        assert result.is_subtitled is False
        assert result.is_dubbed is False
        assert result.is_bilingual is False
        assert result.is_letterbox is False
        assert result.is_uncut is False
        assert result.is_cut is False
        assert result.is_wowow is False
        assert result.version_keywords == ()
        assert result.channel_hint is None

    @pytest.mark.parametrize("filename", [
        "映画_サンプル.ts",
        "シネマ サンプル.ts",
        "映画「サンプル」.ts",
    ])
    def test_ex_04_movie_keywords_each_detected(self, filename):
        assert extract_movie_attributes(filename).is_movie is True

    @pytest.mark.parametrize("filename", [
        "字幕版.ts",
        "字幕スーパー版.ts",
    ])
    def test_ex_05_subtitled_keywords_each_detected(self, filename):
        assert extract_movie_attributes(filename).is_subtitled is True

    @pytest.mark.parametrize("filename", [
        "吹替版.ts",
        "日本語吹替.ts",
    ])
    def test_ex_06_dubbed_keywords_each_detected(self, filename):
        assert extract_movie_attributes(filename).is_dubbed is True

    @pytest.mark.parametrize("filename", [
        "映画_サンプル 二カ国語.ts",
        "映画_サンプル 二か国語.ts",
    ])
    def test_ex_07_bilingual_keywords_each_detected(self, filename):
        assert extract_movie_attributes(filename).is_bilingual is True

    def test_ex_08_letterbox_keyword_detected(self):
        result = extract_movie_attributes("映画_サンプル レターボックス.mp4")
        assert result.is_letterbox is True

    @pytest.mark.parametrize("filename", [
        "映画_サンプル ノーカット.ts",
        "完全版.ts",
    ])
    def test_ex_09_uncut_keywords_each_detected(self, filename):
        assert extract_movie_attributes(filename).is_uncut is True

    def test_ex_10_cut_keyword_detected(self):
        result = extract_movie_attributes("映画_サンプル カット版.ts")
        assert result.is_cut is True

    @pytest.mark.parametrize("filename", [
        "WOWOW 映画_サンプル.ts",
        "ＷＯＷＯＷ 映画_サンプル.ts",
    ])
    def test_ex_11_wowow_keywords_halfwidth_and_fullwidth(self, filename):
        assert extract_movie_attributes(filename).is_wowow is True

    def test_ex_12_channel_hint_set_to_wowow_when_is_wowow(self):
        result = extract_movie_attributes("WOWOW 映画_サンプル.ts")
        assert result.channel_hint == "WOWOW"

    def test_ex_13_channel_hint_is_none_when_not_wowow(self):
        result = extract_movie_attributes("ドラマ_サンプル.ts")
        assert result.channel_hint is None

    def test_ex_14_keyword_matching_is_case_sensitive(self):
        # lowercase "wowow" does not match WOWOW_KEYWORDS = ("WOWOW", "ＷＯＷＯＷ")
        result = extract_movie_attributes("wowow サンプル.ts")
        assert result.is_wowow is False


# ---------------------------------------------------------------------------
# T-VK: version_keywords ordering and content
# ---------------------------------------------------------------------------

class TestVersionKeywords:

    def test_vk_01_group_processing_order_not_filename_position(self):
        # "字幕版" appears before "映画_" in filename,
        # but MOVIE group is processed first → "映画_" leads version_keywords
        result = extract_movie_attributes("字幕版_映画_サンプル.ts")
        assert result.version_keywords == ("映画_", "字幕", "字幕版")

    def test_vk_02_within_group_follows_keyword_tuple_declaration_order(self):
        # SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー")
        # Both "字幕" and "字幕版" match; "字幕" is declared first
        result = extract_movie_attributes("映画_サンプル 字幕版.ts")
        assert result.version_keywords == ("映画_", "字幕", "字幕版")

    def test_vk_03_substring_keyword_and_longer_keyword_both_match(self):
        # "字幕版" contains "字幕", so SUBTITLED scan adds both to matched
        result = extract_movie_attributes("映画_サンプル 字幕版.ts")
        assert "字幕" in result.version_keywords
        assert "字幕版" in result.version_keywords

    def test_vk_04_dict_fromkeys_removes_duplicates_preserving_order(self):
        # Simulate a duplicate being introduced via _matches_any, then deduplicate
        matched: list[str] = ["字幕"]
        _matches_any("字幕サンプル", ("字幕",), matched)
        # matched is now ["字幕", "字幕"]
        result = tuple(dict.fromkeys(matched))
        assert result == ("字幕",)

    def test_vk_05_no_match_produces_empty_tuple(self):
        result = extract_movie_attributes("ドラマ_サンプル.ts")
        assert result.version_keywords == ()


# ---------------------------------------------------------------------------
# T-MA: _matches_any() internal helper
# ---------------------------------------------------------------------------

class TestMatchesAny:

    def test_ma_01_returns_true_on_match(self):
        matched: list[str] = []
        assert _matches_any("映画_サンプル", ("映画_",), matched) is True

    def test_ma_02_returns_false_on_no_match(self):
        matched: list[str] = []
        assert _matches_any("ドラマ_サンプル", ("映画_",), matched) is False

    def test_ma_03_matching_keyword_appended_to_matched(self):
        matched: list[str] = []
        _matches_any("映画_サンプル", ("映画_",), matched)
        assert "映画_" in matched

    def test_ma_04_matched_list_mutated_by_caller_reference(self):
        matched: list[str] = []
        _matches_any("映画_サンプル", ("映画_",), matched)
        assert matched == ["映画_"]

    def test_ma_05_multiple_keywords_in_group_all_appended(self):
        # "字幕版" contains "字幕" → both match from SUBTITLED_KEYWORDS tuple
        matched: list[str] = []
        _matches_any("字幕版サンプル", ("字幕", "字幕版", "字幕スーパー"), matched)
        assert matched == ["字幕", "字幕版"]

    def test_ma_06_partial_substring_is_sufficient_for_match(self):
        matched: list[str] = []
        assert _matches_any("映画_サンプル版", ("映画_",), matched) is True

    def test_ma_07_matching_is_case_sensitive(self):
        matched: list[str] = []
        result = _matches_any("wowow", ("WOWOW",), matched)
        assert result is False
        assert matched == []


# ---------------------------------------------------------------------------
# T-FL: movie_flags() — no existing tests in original PoC
# ---------------------------------------------------------------------------

class TestMovieFlags:

    def test_fl_01_none_input_returns_empty_string(self):
        assert movie_flags(None) == ""

    def test_fl_02_all_false_returns_empty_string(self):
        assert movie_flags(make_attrs()) == ""

    def test_fl_03_is_movie_only_shows_eiga(self):
        assert movie_flags(make_attrs(is_movie=True)) == "映画"

    def test_fl_04_is_subtitled_only_shows_jimaku(self):
        assert movie_flags(make_attrs(is_subtitled=True)) == "字幕"

    def test_fl_05_is_dubbed_only_shows_fukikae(self):
        assert movie_flags(make_attrs(is_dubbed=True)) == "吹替"

    def test_fl_06_is_bilingual_only_shows_nikakokugo(self):
        assert movie_flags(make_attrs(is_bilingual=True)) == "二カ国語"

    def test_fl_07_is_letterbox_only_shows_letterbox(self):
        assert movie_flags(make_attrs(is_letterbox=True)) == "レターボックス"

    def test_fl_08_is_uncut_only_shows_nocut_label(self):
        assert movie_flags(make_attrs(is_uncut=True)) == "ノーカット/完全版"

    def test_fl_09_is_cut_only_shows_cut_label(self):
        assert movie_flags(make_attrs(is_cut=True)) == "カット版"

    def test_fl_10_is_wowow_only_shows_wowow(self):
        assert movie_flags(make_attrs(is_wowow=True)) == "WOWOW"

    def test_fl_11_multiple_true_flags_joined_in_fixed_order(self):
        # is_movie and is_subtitled both True → "映画/字幕" (movie before subtitled)
        assert movie_flags(make_attrs(is_movie=True, is_subtitled=True)) == "映画/字幕"
        # Three attributes via extract_movie_attributes
        result = extract_movie_attributes("WOWOW 映画_サンプル 字幕版.ts")
        assert movie_flags(result) == "映画/字幕/WOWOW"

    def test_fl_12_wowow_not_duplicated_when_is_wowow_and_channel_hint(self):
        # is_wowow=True → "WOWOW" added; channel_hint="WOWOW" already in flags → skipped
        result = extract_movie_attributes("WOWOW 映画_サンプル.ts")
        assert movie_flags(result).count("WOWOW") == 1

    def test_fl_13_channel_hint_appended_when_absent_from_flags(self):
        # is_wowow=False but channel_hint="WOWOW": only reachable via direct construction
        attrs = make_attrs(channel_hint="WOWOW")
        assert movie_flags(attrs) == "WOWOW"


# ---------------------------------------------------------------------------
# T-RN: movie_reference_note()
# ---------------------------------------------------------------------------

class TestMovieReferenceNote:

    def test_rn_01_left_none_returns_empty_string(self):
        right = extract_movie_attributes("映画_サンプル.ts")
        assert movie_reference_note(None, right) == ""

    def test_rn_02_right_none_returns_empty_string(self):
        left = extract_movie_attributes("映画_サンプル.ts")
        assert movie_reference_note(left, None) == ""

    def test_rn_03_both_no_movie_signal_returns_empty_string(self):
        drama = extract_movie_attributes("ドラマ_サンプル.ts")
        assert drama.has_movie_signal is False
        assert movie_reference_note(drama, drama) == ""

    def test_rn_04_one_side_has_movie_signal_proceeds_to_diff_check(self):
        # left.has_movie_signal=True, right=False; 4 diff attributes all same → ""
        movie = extract_movie_attributes("映画_サンプル.ts")
        drama = extract_movie_attributes("ドラマ_サンプル.ts")
        assert movie_reference_note(movie, drama) == ""

    def test_rn_05_subtitled_difference_returns_text_diff_note(self):
        left = make_attrs(is_movie=True, is_subtitled=True)
        right = make_attrs(is_movie=True, is_subtitled=False)
        assert movie_reference_note(left, right) == TEXT_DIFF_NOTE

    def test_rn_06_dubbed_difference_returns_text_diff_note(self):
        left = make_attrs(is_movie=True, is_dubbed=True)
        right = make_attrs(is_movie=True)
        assert movie_reference_note(left, right) == TEXT_DIFF_NOTE

    def test_rn_07_bilingual_difference_returns_text_diff_note(self):
        left = make_attrs(is_movie=True, is_bilingual=True)
        right = make_attrs(is_movie=True)
        assert movie_reference_note(left, right) == TEXT_DIFF_NOTE

    def test_rn_08_wowow_difference_returns_text_diff_note(self):
        wowow = extract_movie_attributes("WOWOW 映画「サンプル」.ts")
        non_wowow = extract_movie_attributes("映画「サンプル」.ts")
        assert movie_reference_note(wowow, non_wowow) == TEXT_DIFF_NOTE

    def test_rn_09_all_four_attributes_same_returns_empty_string(self):
        left = extract_movie_attributes("映画_サンプル.ts")
        right = extract_movie_attributes("映画_サンプル.ts")
        assert movie_reference_note(left, right) == ""

    def test_rn_10_letterbox_diff_alone_returns_empty_string(self):
        # is_letterbox is not a diff target; the 4 diff attributes remain same
        letterbox = extract_movie_attributes("映画_サンプル レターボックス.ts")
        normal = extract_movie_attributes("映画_サンプル.ts")
        assert movie_reference_note(letterbox, normal) == ""

    def test_rn_11_uncut_diff_alone_returns_empty_string(self):
        left = make_attrs(is_movie=True, is_uncut=True)
        right = make_attrs(is_movie=True)
        assert movie_reference_note(left, right) == ""

    def test_rn_12_cut_diff_alone_returns_empty_string(self):
        left = make_attrs(is_movie=True, is_cut=True)
        right = make_attrs(is_movie=True)
        assert movie_reference_note(left, right) == ""

    def test_rn_13_movie_flag_diff_alone_returns_empty_string(self):
        # only is_movie differs; 4 diff attributes all False/False → ""
        left = make_attrs(is_movie=True)
        right = make_attrs(is_movie=False)
        assert movie_reference_note(left, right) == ""

    def test_rn_14_text_diff_note_exact_string_value(self):
        expected = "文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"
        assert TEXT_DIFF_NOTE == expected
        subtitled = extract_movie_attributes("映画_サンプル 字幕版.ts")
        dubbed = extract_movie_attributes("映画_サンプル 吹替版.ts")
        assert movie_reference_note(subtitled, dubbed) == expected


# ---------------------------------------------------------------------------
# T-BD: boundary values and exception non-propagation
# ---------------------------------------------------------------------------

class TestBoundaryAndNonPropagation:

    def test_bd_01_extract_does_not_raise(self):
        result = extract_movie_attributes("ドラマ_サンプル.ts")
        assert isinstance(result, MovieAttributes)

    def test_bd_02_movie_flags_none_does_not_raise(self):
        assert movie_flags(None) == ""

    def test_bd_03_movie_reference_note_both_none_does_not_raise(self):
        assert movie_reference_note(None, None) == ""
