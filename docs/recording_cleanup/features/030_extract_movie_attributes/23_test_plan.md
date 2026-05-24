# 030_extract_movie_attributes テスト計画

## 目的

`MovieAttributes` / `has_movie_signal` / `extract_movie_attributes()` / `_matches_any()` / `movie_flags()` / `movie_reference_note()` の単体テスト計画を整理する。

実装者が `23_test_plan.md` を読んでテストコードを書けるレベルの粒度にする。

特に以下を重点的に確認する。

- `version_keywords` の順序がキーワードグループ処理順であること（ファイル名内の出現位置ではない）
- グループ内で複数キーワードがマッチした場合の `version_keywords` の具体的内容（27_flow_review_result.md B-1）
- `movie_flags()` の全観点（既存テストが存在しないため全観点を補強する）
- `movie_reference_note()` の差分対象4属性と差分対象外属性の動作確認

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
- `original/recording_cleanup_poc/tests/test_movie_rules.py`
- `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/22_flow.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md`（B-2 反映）
- `docs/recording_cleanup/features/030_extract_movie_attributes/27_flow_review_result.md`（B-1 反映）

---

## テスト対象

| 対象 | 種別 | 備考 |
|---|---|---|
| `MovieAttributes` | frozen dataclass | フィールド値・`frozen=True`・`has_movie_signal` プロパティ |
| `has_movie_signal` | プロパティ | True / False 条件の各組み合わせ |
| `extract_movie_attributes()` | 公開関数 | ファイル名キーワードマッチ・`MovieAttributes` 生成 |
| `version_keywords` | フィールド | 順序保証・複数マッチ・重複除去・空タプル |
| `_matches_any()` | 内部ヘルパー | マッチ判定・matched への破壊的追記 |
| `movie_flags()` | 公開関数 | 表示文字列生成・"/" 区切り・channel_hint 重複回避 |
| `movie_reference_note()` | 公開関数 | 差分チェック・TEXT_DIFF_NOTE 返却 |

---

## テスト対象外

| 対象外 | 理由 |
|---|---|
| 設定ファイル読み込み | entrypoint の責務 |
| CLI 引数解析 | entrypoint の責務 |
| 複数ファイルへのループ適用 | entrypoint / orchestration の責務 |
| 候補種別（STRONG/MEDIUM/WEAK 等）の判定 | `050_compare_fingerprints` の責務 |
| レポート生成 | `060_generate_report` の責務 |
| 実際のファイルシステムへのアクセス | テスト不要（ファイル名文字列を直接渡す） |
| 外部コマンド呼び出し | この feature に外部依存なし |
| 正規表現化 / キーワード設定ファイル化 / channel_hint 拡張 | 今回対象外 |
| `is_cut` / `is_uncut` の排他制御 | 今回対象外 |
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | 未決事項 |

---

## テスト方針

- **テストフレームワーク**: pytest
- **モック**: 不要。外部コマンド・外部ライブラリ・ファイルアクセスへの依存がない
- **入力**: ファイル名文字列または `Path` 型を直接渡す
- **テストファイルパス**: `tests/recording_cleanup/features/test_movie_rules.py`
- **確認方針**:
  - 各公開関数は例外を発生させない。`pytest.raises` なしに呼び出せることを確認
  - `MovieAttributes` は `frozen=True` のため、フィールド変更が `dataclasses.FrozenInstanceError` を発生させることを確認
  - `movie_flags()` は既存テストが存在しない。本テスト計画の T-FL-01 〜 T-FL-13 で全観点を補強する
  - `version_keywords` の内容をタプル値で具体的に確認する（フラグの True/False のみでなく）
  - `movie_flags()` / `movie_reference_note()` のテストでは、`extract_movie_attributes()` 経由で `MovieAttributes` を取得する方法と、直接 `MovieAttributes` を構築する方法を使い分ける

---

## 既存テストとの対応

`original/recording_cleanup_poc/tests/test_movie_rules.py` の既存8テストと本テスト計画の対応:

| 既存テスト名 | 本テスト計画の ID | 備考 |
|---|---|---|
| `test_detects_subtitled_version` | T-EX-05、T-VK-02/03 | 既存テストはフラグのみ確認。version_keywords の具体値（"字幕" と "字幕版" の両方）は未確認 |
| `test_detects_dubbed_version` | T-EX-06 | 既存テストでカバー済み |
| `test_detects_wowow` | T-EX-11、T-EX-12 | channel_hint="WOWOW" は既存テストでカバー済み |
| `test_detects_letterbox` | T-EX-08 | 既存テストでカバー済み |
| `test_builds_reference_note_for_subtitle_and_dub_difference` | T-RN-05/06 | 既存テストでカバー済み |
| `test_builds_reference_note_for_wowow_difference` | T-RN-08 | 既存テストでカバー済み |
| `test_same_text_attributes_do_not_build_reference_note` | T-RN-09 | 既存テストでカバー済み |
| `test_letterbox_alone_does_not_build_reference_note` | T-RN-10 | 既存テストでカバー済み |

**既存テストにない観点（本テスト計画で追加）:**

| 追加する観点 | 対象 ID |
|---|---|
| `movie_flags()` の全観点（既存テストが存在しない） | T-FL-01 〜 T-FL-13 |
| `_matches_any()` の直接テスト | T-MA-01 〜 T-MA-07 |
| `MovieAttributes` / `has_movie_signal` の構造確認 | T-DA-01 〜 T-DA-07 |
| `version_keywords` の内容・順序・複数マッチの確認 | T-VK-01 〜 T-VK-05 |
| `extract_movie_attributes()` のパス正規化（Path 型・str フルパス） | T-EX-01、T-EX-02 |
| キーワード不一致の全 False / 空タプル確認 | T-EX-03 |
| MOVIE_KEYWORDS / BILINGUAL_KEYWORDS / UNCUT_KEYWORDS / CUT_KEYWORDS の確認 | T-EX-04、T-EX-07、T-EX-09、T-EX-10 |
| 全角 WOWOW 検出 | T-EX-11（補強） |
| 大文字小文字区別 | T-EX-14 |
| `movie_reference_note()` の None 入力 | T-RN-01、T-RN-02 |
| `movie_reference_note()` の has_movie_signal=False 両側 | T-RN-03 |
| `movie_reference_note()` の片側 has_movie_signal=True | T-RN-04 |
| `movie_reference_note()` の差分対象外属性（is_uncut、is_cut、is_movie） | T-RN-11、T-RN-12、T-RN-13 |
| TEXT_DIFF_NOTE の文字列値確認 | T-RN-14 |
| 境界値・例外非伝播 | T-BD-01 〜 T-BD-03 |

---

## テストケース一覧

| ID | 観点 | 条件 | 期待結果 | 優先度 |
|---|---|---|---|---|
| T-DA-01 | frozen=True | `MovieAttributes` インスタンスへのフィールド変更 | `FrozenInstanceError` が発生する | 高 |
| T-DA-02 | フィールド数 | `dataclasses.fields(MovieAttributes)` の長さ | `10` | 中 |
| T-DA-03 | has_movie_signal: is_movie=True | `is_movie=True`、他すべて False/空/None | `True` | 高 |
| T-DA-04 | has_movie_signal: version_keywords 非空 | `is_movie=False`、`version_keywords=("test",)`、`channel_hint=None` | `True` | 高 |
| T-DA-05 | has_movie_signal: channel_hint 非 None | `is_movie=False`、`version_keywords=()`、`channel_hint="WOWOW"` | `True` | 高 |
| T-DA-06 | has_movie_signal: すべて非該当 | `is_movie=False`、`version_keywords=()`、`channel_hint=None` | `False` | 高 |
| T-DA-07 | has_movie_signal: WOWOW のみ（is_movie=False） | `extract_movie_attributes("WOWOW サンプル.ts")` | `has_movie_signal=True`（version_keywords 非空のため） | 高 |
| T-EX-01 | Path 型: ディレクトリパス付き | `extract_movie_attributes(Path("/data/録画/映画_サンプル.ts"))` | `is_movie=True`（ディレクトリ部分を無視） | 高 |
| T-EX-02 | str 型フルパス | `extract_movie_attributes("/data/録画/映画_サンプル.ts")` | `is_movie=True`（ディレクトリ部分を無視） | 高 |
| T-EX-03 | キーワード不一致 | `extract_movie_attributes("ドラマ_サンプル.ts")` | 全フラグ False、`version_keywords=()`、`channel_hint=None` | 高 |
| T-EX-04 | MOVIE_KEYWORDS 各キーワード検出 | `"映画_サンプル.ts"`、`"シネマ サンプル.ts"`、`"映画「サンプル」.ts"` | 各 `is_movie=True` | 高 |
| T-EX-05 | SUBTITLED_KEYWORDS 各キーワード検出 | `"字幕版.ts"`、`"字幕スーパー版.ts"` | 各 `is_subtitled=True` | 高 |
| T-EX-06 | DUBBED_KEYWORDS 各キーワード検出 | `"吹替版.ts"`、`"日本語吹替.ts"` | 各 `is_dubbed=True` | 高 |
| T-EX-07 | BILINGUAL_KEYWORDS 各キーワード検出 | `"二カ国語版.ts"`、`"二か国語版.ts"` | 各 `is_bilingual=True` | 中 |
| T-EX-08 | LETTERBOX_KEYWORDS 検出 | `"映画_サンプル レターボックス.ts"` | `is_letterbox=True` | 中 |
| T-EX-09 | UNCUT_KEYWORDS 各キーワード検出 | `"映画_サンプル ノーカット.ts"`、`"完全版.ts"` | 各 `is_uncut=True` | 中 |
| T-EX-10 | CUT_KEYWORDS 検出 | `"映画_サンプル カット版.ts"` | `is_cut=True` | 中 |
| T-EX-11 | WOWOW_KEYWORDS 各キーワード検出（半角・全角） | `"WOWOW 映画_サンプル.ts"`、`"ＷＯＷＯＷ 映画_サンプル.ts"` | 各 `is_wowow=True` | 高 |
| T-EX-12 | channel_hint: is_wowow=True | `"WOWOW 映画_サンプル.ts"` | `channel_hint="WOWOW"` | 高 |
| T-EX-13 | channel_hint: is_wowow=False | `"ドラマ_サンプル.ts"` | `channel_hint=None` | 高 |
| T-EX-14 | 大文字小文字区別 | `"wowow サンプル.ts"`（小文字） | `is_wowow=False`（不一致） | 高 |
| T-VK-01 | グループ処理順（ファイル名内出現順ではない） | `"字幕版_映画_サンプル.ts"`（"字幕版" が "映画_" より前に出現） | `version_keywords=("映画_", "字幕", "字幕版")`（MOVIE グループが先） | 高 |
| T-VK-02 | グループ内キーワードタプル宣言順 | `"映画_サンプル 字幕版.ts"` | `version_keywords=("映画_", "字幕", "字幕版")`（"字幕" が "字幕版" より前） | 高 |
| T-VK-03 | グループ内複数マッチ → すべて含まれる | `"映画_サンプル 字幕版.ts"` | `version_keywords` に `"字幕"` と `"字幕版"` の両方が含まれる | 高 |
| T-VK-04 | dict.fromkeys による重複除去 | `matched = ["字幕"]` に `_matches_any("字幕サンプル", ("字幕",), matched)` を呼んで matched 重複後 dict.fromkeys で確認 | 重複なしの tuple になる | 中 |
| T-VK-05 | マッチなし → 空タプル | `"ドラマ_サンプル.ts"` | `version_keywords=()` | 高 |
| T-MA-01 | 1つ以上マッチ → True | `name="映画_サンプル"`、`keywords=("映画_",)`、`matched=[]` | `True` を返す | 高 |
| T-MA-02 | 1つもマッチしない → False | `name="ドラマ_サンプル"`、`keywords=("映画_",)`、`matched=[]` | `False` を返す | 高 |
| T-MA-03 | matched へのキーワード追加 | マッチあり | `matched` リストに一致キーワードが追加される | 高 |
| T-MA-04 | matched の破壊的変更 | 空の `matched=[]` を渡してマッチあり | 呼び出し前後で `matched` の内容が変わる | 高 |
| T-MA-05 | グループ内複数マッチ → 複数追加 | `name="字幕版サンプル"`、`keywords=("字幕", "字幕版", "字幕スーパー")`、`matched=[]` | `matched == ["字幕", "字幕版"]` | 高 |
| T-MA-06 | 部分文字列一致 | `name="映画_サンプル版"`、`keywords=("映画_",)` | `True`（部分一致） | 中 |
| T-MA-07 | 大文字小文字区別 | `name="wowow"`、`keywords=("WOWOW",)` | `False`（大文字小文字不一致） | 高 |
| T-FL-01 | attributes=None → "" | `movie_flags(None)` | `""` | 高 |
| T-FL-02 | 全フラグ False / channel_hint=None → "" | 全フラグ False の `MovieAttributes` | `""` | 高 |
| T-FL-03 | is_movie=True のみ → "映画" | `is_movie=True`、他 False / None / () | `"映画"` | 高 |
| T-FL-04 | is_subtitled=True のみ → "字幕" | `is_subtitled=True`、他 False / None / () | `"字幕"` | 高 |
| T-FL-05 | is_dubbed=True のみ → "吹替" | `is_dubbed=True`、他 False / None / () | `"吹替"` | 高 |
| T-FL-06 | is_bilingual=True のみ → "二カ国語" | `is_bilingual=True`、他 False / None / () | `"二カ国語"` | 中 |
| T-FL-07 | is_letterbox=True のみ → "レターボックス" | `is_letterbox=True`、他 False / None / () | `"レターボックス"` | 中 |
| T-FL-08 | is_uncut=True のみ → "ノーカット/完全版" | `is_uncut=True`、他 False / None / () | `"ノーカット/完全版"` | 中 |
| T-FL-09 | is_cut=True のみ → "カット版" | `is_cut=True`、他 False / None / () | `"カット版"` | 中 |
| T-FL-10 | is_wowow=True のみ → "WOWOW" | `is_wowow=True`、他 False / None / () | `"WOWOW"` | 高 |
| T-FL-11 | 複数属性 True → 固定順・"/" 区切り | `is_movie=True`、`is_subtitled=True`、他 False | `"映画/字幕"` | 高 |
| T-FL-12 | is_wowow=True / channel_hint → 重複なし | `extract_movie_attributes("WOWOW 映画_サンプル.ts")` | `"映画/WOWOW"`（"WOWOW" は1回だけ） | 高 |
| T-FL-13 | channel_hint が flags にない場合 → 末尾追加 | `channel_hint="WOWOW"`、`is_wowow=False` で直接 MovieAttributes を構築 | `channel_hint` の値が末尾に追加される（例: `"WOWOW"`） | 中 |
| T-RN-01 | left=None → "" | `movie_reference_note(None, right)` | `""` | 高 |
| T-RN-02 | right=None → "" | `movie_reference_note(left, None)` | `""` | 高 |
| T-RN-03 | 両方 has_movie_signal=False → "" | 両方全フラグ False / version_keywords=() / channel_hint=None | `""` | 高 |
| T-RN-04 | 片方のみ has_movie_signal=True → 差分チェック | left: `is_movie=True`、right: 全 False（4属性は一致） | `""`（差分なし）| 高 |
| T-RN-05 | is_subtitled 差分 → TEXT_DIFF_NOTE | `left: is_subtitled=True、is_movie=True`、`right: is_subtitled=False、is_movie=True` | `TEXT_DIFF_NOTE` | 高 |
| T-RN-06 | is_dubbed 差分 → TEXT_DIFF_NOTE | `left: is_dubbed=True、is_movie=True`、`right: is_dubbed=False、is_movie=True` | `TEXT_DIFF_NOTE` | 高 |
| T-RN-07 | is_bilingual 差分 → TEXT_DIFF_NOTE | `left: is_bilingual=True、is_movie=True`、`right: is_bilingual=False、is_movie=True` | `TEXT_DIFF_NOTE` | 中 |
| T-RN-08 | is_wowow 差分 → TEXT_DIFF_NOTE | WOWOW あり vs なし（`has_movie_signal` がどちらかで True） | `TEXT_DIFF_NOTE` | 高 |
| T-RN-09 | 4属性すべて一致 → "" | 同一ファイル名の属性を2つ渡す | `""` | 高 |
| T-RN-10 | is_letterbox のみ差分 → "" | `is_letterbox` のみ左右で異なる（他4属性同一、映画シグナルあり） | `""` | 高 |
| T-RN-11 | is_uncut のみ差分 → "" | `is_uncut` のみ左右で異なる | `""` | 中 |
| T-RN-12 | is_cut のみ差分 → "" | `is_cut` のみ左右で異なる | `""` | 中 |
| T-RN-13 | is_movie のみ差分 → "" | `is_movie` のみ左右で異なる（4属性は一致） | `""` | 中 |
| T-RN-14 | TEXT_DIFF_NOTE の文字列値 | is_subtitled 差分などで TEXT_DIFF_NOTE が返る場合 | `"文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"` と完全一致 | 高 |
| T-BD-01 | extract_movie_attributes() 例外非伝播 | 任意のファイル名 | 例外なく `MovieAttributes` を返す | 高 |
| T-BD-02 | movie_flags() 例外非伝播 | `movie_flags(None)` | 例外なく `""` を返す | 高 |
| T-BD-03 | movie_reference_note() 例外非伝播 | `movie_reference_note(None, None)` | 例外なく `""` を返す | 高 |

---

## 重点確認項目

### MovieAttributes / has_movie_signal

**T-DA-01: frozen=True の確認**

```python
attrs = extract_movie_attributes("映画_サンプル.ts")
attrs.is_movie = False  # FrozenInstanceError が発生することを確認
```

`dataclasses.FrozenInstanceError`（または `AttributeError`）が発生することを `pytest.raises` で確認する。

**T-DA-03〜07: has_movie_signal の条件確認**

`has_movie_signal` は `is_movie`・`version_keywords`・`channel_hint` の3条件のいずれか1つで True になる。以下の最小ケースで各条件を独立して確認する。

```python
# T-DA-06: すべて非該当 → False
MovieAttributes(
    is_movie=False, is_subtitled=False, is_dubbed=False, is_bilingual=False,
    is_letterbox=False, is_uncut=False, is_cut=False, is_wowow=False,
    channel_hint=None, version_keywords=()
)
# → has_movie_signal=False

# T-DA-07: WOWOW のみ（is_movie=False） → True
extract_movie_attributes("WOWOW サンプル.ts")
# → is_movie=False, version_keywords=("WOWOW",), has_movie_signal=True
```

---

### extract_movie_attributes()

**T-EX-01/02: パス正規化の確認**

```python
# Path 型
result = extract_movie_attributes(Path("/data/録画/映画_サンプル.ts"))
assert result.is_movie is True

# str 型フルパス
result = extract_movie_attributes("/data/録画/映画_サンプル.ts")
assert result.is_movie is True
```

ディレクトリ部分が除去され、ファイル名 `"映画_サンプル.ts"` だけを対象にすることを確認。

**T-EX-03: キーワード不一致の全 False**

```python
result = extract_movie_attributes("ドラマ_サンプル.ts")
assert result.is_movie is False
assert result.is_subtitled is False
# ... 全フラグ False
assert result.version_keywords == ()
assert result.channel_hint is None
```

**T-EX-14: 大文字小文字区別**

```python
result = extract_movie_attributes("wowow サンプル.ts")  # 小文字
assert result.is_wowow is False  # "WOWOW" と不一致
```

---

### version_keywords

**T-VK-01: グループ処理順（ファイル名内出現順ではない）（27_flow_review_result.md B-1 反映）**

```python
# ファイル名では "字幕版" が "映画_" より先に出現する
result = extract_movie_attributes("字幕版_映画_サンプル.ts")
# MOVIE グループが SUBTITLED グループより先に処理されるため:
assert result.version_keywords == ("映画_", "字幕", "字幕版")
# 注意: ファイル名内の出現位置ではなくグループ処理順
```

**T-VK-02/03: グループ内複数マッチ（B-1 の核心ケース）**

```python
# SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー")
# "字幕版" を含むファイル名では "字幕" も部分一致する
result = extract_movie_attributes("映画_サンプル 字幕版.ts")
assert result.is_movie is True
assert result.is_subtitled is True
assert result.version_keywords == ("映画_", "字幕", "字幕版")
# "字幕" と "字幕版" の両方が version_keywords に含まれること
```

**T-VK-05: マッチなし → 空タプル**

```python
result = extract_movie_attributes("ドラマ_サンプル.ts")
assert result.version_keywords == ()
```

---

### _matches_any()

`_matches_any()` はアンダースコアプレフィックスの内部関数だが直接テスト可能。`from recording_cleanup.movie_rules import _matches_any` でインポートして確認する。

**T-MA-04/05: matched への破壊的変更と複数追加**

```python
# T-MA-04: 破壊的変更
matched = []
_matches_any("映画_サンプル", ("映画_",), matched)
assert matched == ["映画_"]  # matched が変更されている

# T-MA-05: グループ内複数マッチ
matched = []
_matches_any("字幕版サンプル", ("字幕", "字幕版", "字幕スーパー"), matched)
assert matched == ["字幕", "字幕版"]  # 2つとも追加される
```

**T-MA-07: 大文字小文字区別**

```python
matched = []
result = _matches_any("wowow", ("WOWOW",), matched)
assert result is False
assert matched == []
```

---

### movie_flags()

`movie_flags()` は既存テストが存在しない（`test_movie_rules.py` は `movie_flags` をインポートしていない）。T-FL-01〜T-FL-13 で全観点を補強する。

**T-FL-01/02: None と全 False**

```python
assert movie_flags(None) == ""

attrs_all_false = MovieAttributes(
    is_movie=False, is_subtitled=False, is_dubbed=False, is_bilingual=False,
    is_letterbox=False, is_uncut=False, is_cut=False, is_wowow=False,
    channel_hint=None, version_keywords=()
)
assert movie_flags(attrs_all_false) == ""
```

**T-FL-11: 複数属性 True → 固定順・"/" 区切り**

```python
result = extract_movie_attributes("映画_サンプル 字幕版.ts")
assert movie_flags(result) == "映画/字幕"
# 固定順: is_movie → is_subtitled の順で出力
```

```python
result = extract_movie_attributes("WOWOW 映画_サンプル 字幕版.ts")
assert movie_flags(result) == "映画/字幕/WOWOW"
# 固定順: is_movie → is_subtitled → is_wowow
```

**T-FL-12: is_wowow=True 時の重複回避**

```python
result = extract_movie_attributes("WOWOW 映画_サンプル.ts")
flags_str = movie_flags(result)
assert flags_str.count("WOWOW") == 1  # "WOWOW" は1回だけ
```

**T-FL-13: channel_hint が flags にない場合 → 末尾追加**

通常 `extract_movie_attributes()` は `channel_hint="WOWOW"` と `is_wowow=True` を同時に設定するため、この状態は `extract_movie_attributes()` 経由では生成されない。直接 `MovieAttributes` を構築してコードパスを確認する。

```python
attrs = MovieAttributes(
    is_movie=False, is_subtitled=False, is_dubbed=False, is_bilingual=False,
    is_letterbox=False, is_uncut=False, is_cut=False, is_wowow=False,
    channel_hint="WOWOW",  # is_wowow=False だが channel_hint あり
    version_keywords=()
)
assert movie_flags(attrs) == "WOWOW"  # channel_hint が末尾に追加される
```

---

### movie_reference_note()

**T-RN-03/04: has_movie_signal チェック**

```python
# T-RN-03: 両方 has_movie_signal=False → ""
all_false = extract_movie_attributes("ドラマ_サンプル.ts")
assert all_false.has_movie_signal is False
assert movie_reference_note(all_false, all_false) == ""

# T-RN-04: 片方のみ has_movie_signal=True → 差分チェックへ進む（4属性が一致 → ""）
movie_only = extract_movie_attributes("映画_サンプル.ts")
assert movie_reference_note(movie_only, all_false) == ""
# is_subtitled/is_dubbed/is_bilingual/is_wowow はどちらも False で一致 → ""
```

**T-RN-10: is_letterbox 単独差分 → ""（差分対象外）**

```python
letterbox = extract_movie_attributes("映画_サンプル レターボックス.ts")
normal = extract_movie_attributes("映画_サンプル.ts")
# is_letterbox のみ異なる。差分対象4属性はすべて一致
assert movie_reference_note(letterbox, normal) == ""
# test_letterbox_alone_does_not_build_reference_note の再現
```

**T-RN-11〜13: 他の差分対象外属性**

```python
# is_uncut のみ差分（他は一致）
# is_cut のみ差分（他は一致）
# is_movie のみ差分（4属性: is_subtitled/is_dubbed/is_bilingual/is_wowow は一致）
# いずれも "" を返すことを確認
```

**T-RN-14: TEXT_DIFF_NOTE の文字列確認**

```python
from recording_cleanup.movie_rules import TEXT_DIFF_NOTE
expected = "文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"
assert TEXT_DIFF_NOTE == expected

subtitled = extract_movie_attributes("映画_サンプル 字幕版.ts")
dubbed = extract_movie_attributes("映画_サンプル 吹替版.ts")
assert movie_reference_note(subtitled, dubbed) == expected
```

---

## テストデータ方針

### ファイル名パターン

| パターン | ファイル名 | 確認できること |
|---|---|---|
| 映画のみ | `"映画_サンプル.ts"` | is_movie=True |
| 字幕版 | `"映画_サンプル 字幕版.ts"` | is_movie=True、is_subtitled=True、version_keywords に "字幕" と "字幕版" |
| 吹替版 | `"シネマ サンプル 日本語吹替.m2ts"` | is_movie=True、is_dubbed=True |
| WOWOW | `"WOWOW 映画「サンプル」.ts"` | is_wowow=True、channel_hint="WOWOW" |
| レターボックス | `"映画_サンプル レターボックス.ts"` | is_letterbox=True |
| キーワードなし | `"ドラマ_サンプル.ts"` | 全フラグ False、version_keywords=() |
| グループ処理順テスト | `"字幕版_映画_サンプル.ts"` | version_keywords の順序確認（グループ処理順） |
| 大文字小文字テスト | `"wowow サンプル.ts"` | is_wowow=False（区別あり） |
| 全角 WOWOW | `"ＷＯＷＯＷ 映画_サンプル.ts"` | is_wowow=True |

### MovieAttributes の直接構築（全 False の基本形）

`movie_flags()` / `movie_reference_note()` のテストで直接 `MovieAttributes` を構築する場合の基本形:

```python
from recording_cleanup.movie_rules import MovieAttributes

def make_attrs(**kwargs) -> MovieAttributes:
    defaults = dict(
        is_movie=False, is_subtitled=False, is_dubbed=False, is_bilingual=False,
        is_letterbox=False, is_uncut=False, is_cut=False, is_wowow=False,
        channel_hint=None, version_keywords=()
    )
    defaults.update(kwargs)
    return MovieAttributes(**defaults)
```

このようなヘルパー関数をテストファイルに定義すると、各テストの記述量が減る。

### TEXT_DIFF_NOTE のインポート

`movie_reference_note()` の返値確認時は定数からインポートして比較する。

```python
from recording_cleanup.movie_rules import TEXT_DIFF_NOTE
assert movie_reference_note(left, right) == TEXT_DIFF_NOTE
```

---

## レビュー観点

- `version_keywords` の順序がグループ処理順（ファイル名内出現順ではない）として確認できること
- グループ内複数マッチ（例: "字幕版" → "字幕" と "字幕版" の両方）が T-VK-03 で確認できること
- `movie_flags()` の全観点（None・全False・各属性・固定順・重複回避）が T-FL-01〜T-FL-13 で網羅されていること
- `movie_reference_note()` の差分対象4属性（is_subtitled・is_dubbed・is_bilingual・is_wowow）と差分対象外属性（is_letterbox・is_uncut・is_cut・is_movie）が明確に分けて確認できること
- 既存テスト8ケースがこのテスト計画の ID と対応していること
- 外部モックを必要としないこと
- 単体試験の範囲に収まっていること
- 未決事項（060_generate_report 統合判断・is_cut/is_uncut 同時 True・has_movie_signal 定義・channel_hint WOWOW のみ）を前提にしたテストが含まれていないこと

---

## 未決事項

| 項目 | 内容 |
|---|---|
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | テスト計画に影響しない（独立した feature として確認する） |
| `is_cut` と `is_uncut` が同時に True になるケースの仕様許容 | 排他制御なしで両方 True になることは確認できる（T-EX-09/T-EX-10 が独立しているため）が、仕様として許容するかどうかは未決 |
| `has_movie_signal` の定義の妥当性 | T-DA-07 で WOWOW のみで True になることを確認するが、この判定条件が適切かどうかは未決 |
| `channel_hint` が WOWOW のみ対応している理由 | T-EX-12/13 で動作確認はするが、設計意図は未確認 |

---

## 後続作業

1. この `23_test_plan.md` を人間がレビューする
2. 必要に応じて `23_test_plan.md` を修正する
3. `24_review_checklist.md` を作成する
4. テストコードを `tests/recording_cleanup/features/test_movie_rules.py` に実装する（`23_test_plan.md` 完成・人間レビュー後）

---

## 補足

- この feature は外部コマンド・外部ライブラリへの依存がない。単体テストにモックは不要
- `_matches_any()` はアンダースコアプレフィックスの内部関数だが、Python では `from recording_cleanup.movie_rules import _matches_any` で直接テスト可能
- `MovieAttributes` は `frozen=True` のため、テストコードで直接構築する場合は全10フィールドを渡す必要がある（デフォルト値なし）
- `T-FL-13` は `extract_movie_attributes()` では生成できない状態（`is_wowow=False` かつ `channel_hint!=None`）を直接構築してテストする。実装上は `channel_hint` が常に `is_wowow` から導出されるため、このパスは通常発生しないが、`movie_flags()` のコードパスを確認する目的で含める
- 既存テスト（`test_movie_rules.py`）は `movie_flags` をインポートしていない。本テスト計画では `movie_flags` のインポートを追加して全観点を補強する
