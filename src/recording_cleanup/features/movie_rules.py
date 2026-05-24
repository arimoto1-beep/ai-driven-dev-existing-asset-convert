"""Movie-specific filename rules for review assistance."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


MOVIE_KEYWORDS: tuple[str, ...] = ("映画_", "シネマ", "映画「")
SUBTITLED_KEYWORDS: tuple[str, ...] = ("字幕", "字幕版", "字幕スーパー")
DUBBED_KEYWORDS: tuple[str, ...] = ("吹替", "吹替版", "日本語吹替")
BILINGUAL_KEYWORDS: tuple[str, ...] = ("二カ国語", "二か国語")
LETTERBOX_KEYWORDS: tuple[str, ...] = ("レターボックス",)
UNCUT_KEYWORDS: tuple[str, ...] = ("ノーカット", "完全版")
CUT_KEYWORDS: tuple[str, ...] = ("カット版",)
WOWOW_KEYWORDS: tuple[str, ...] = ("WOWOW", "ＷＯＷＯＷ")

TEXT_DIFF_NOTE: str = "文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"


@dataclass(frozen=True)
class MovieAttributes:
    is_movie: bool
    is_subtitled: bool
    is_dubbed: bool
    is_bilingual: bool
    is_letterbox: bool
    is_uncut: bool
    is_cut: bool
    is_wowow: bool
    channel_hint: str | None
    version_keywords: tuple[str, ...]

    @property
    def has_movie_signal(self) -> bool:
        return self.is_movie or bool(self.version_keywords) or self.channel_hint is not None


def extract_movie_attributes(file_name: str | Path) -> MovieAttributes:
    name = Path(file_name).name
    matched: list[str] = []

    is_movie = _matches_any(name, MOVIE_KEYWORDS, matched)
    is_subtitled = _matches_any(name, SUBTITLED_KEYWORDS, matched)
    is_dubbed = _matches_any(name, DUBBED_KEYWORDS, matched)
    is_bilingual = _matches_any(name, BILINGUAL_KEYWORDS, matched)
    is_letterbox = _matches_any(name, LETTERBOX_KEYWORDS, matched)
    is_uncut = _matches_any(name, UNCUT_KEYWORDS, matched)
    is_cut = _matches_any(name, CUT_KEYWORDS, matched)
    is_wowow = _matches_any(name, WOWOW_KEYWORDS, matched)
    channel_hint = "WOWOW" if is_wowow else None

    return MovieAttributes(
        is_movie=is_movie,
        is_subtitled=is_subtitled,
        is_dubbed=is_dubbed,
        is_bilingual=is_bilingual,
        is_letterbox=is_letterbox,
        is_uncut=is_uncut,
        is_cut=is_cut,
        is_wowow=is_wowow,
        channel_hint=channel_hint,
        version_keywords=tuple(dict.fromkeys(matched)),
    )


def movie_flags(attributes: MovieAttributes | None) -> str:
    if attributes is None:
        return ""
    flags: list[str] = []
    if attributes.is_movie:
        flags.append("映画")
    if attributes.is_subtitled:
        flags.append("字幕")
    if attributes.is_dubbed:
        flags.append("吹替")
    if attributes.is_bilingual:
        flags.append("二カ国語")
    if attributes.is_letterbox:
        flags.append("レターボックス")
    if attributes.is_uncut:
        flags.append("ノーカット/完全版")
    if attributes.is_cut:
        flags.append("カット版")
    if attributes.is_wowow:
        flags.append("WOWOW")
    if attributes.channel_hint and attributes.channel_hint not in flags:
        flags.append(attributes.channel_hint)
    return "/".join(flags)


def movie_reference_note(left: MovieAttributes | None, right: MovieAttributes | None) -> str:
    if left is None or right is None:
        return ""
    if not (left.has_movie_signal or right.has_movie_signal):
        return ""
    if (
        left.is_subtitled != right.is_subtitled
        or left.is_dubbed != right.is_dubbed
        or left.is_bilingual != right.is_bilingual
        or left.is_wowow != right.is_wowow
    ):
        return TEXT_DIFF_NOTE
    return ""


def _matches_any(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool:
    found = [keyword for keyword in keywords if keyword in name]
    matched.extend(found)
    return bool(found)
