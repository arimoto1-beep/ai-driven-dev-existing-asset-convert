# 030_extract_movie_attributes 実装前レビュー・チェックリスト

> このファイルはレビュー観点の定義です。
> レビュー結果や指摘事項はこのファイルに書き込まず、実装後レビューでは別途レビュー結果ファイルに記録してください。

---

## 目的

`030_extract_movie_attributes` の実装・テストコードが、仕様・設計・フロー・テスト計画と整合しているかを確認するためのチェックリストです。

実装担当者・レビュー担当者が以下を見落とさないようにします。

- `20_spec.md` の仕様が正しく反映されているか
- `21_design.md` の設計通りになっているか
- `22_flow.md` の処理順・分岐順になっているか
- `23_test_plan.md` の観点をテストで確認できているか
- `25_review_result.md` / `26_design_review_result.md` / `27_flow_review_result.md` の指摘が反映済みか
- `030_extract_movie_attributes` の責務境界を越えていないか
- 未決事項を勝手に確定していないか

---

## 参照元

| ファイル | 用途 |
|---|---|
| `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md` | 仕様 |
| `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md` | 設計 |
| `docs/recording_cleanup/features/030_extract_movie_attributes/22_flow.md` | 呼び出しフロー |
| `docs/recording_cleanup/features/030_extract_movie_attributes/23_test_plan.md` | テスト計画 |
| `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md` | 仕様レビュー結果 |
| `docs/recording_cleanup/features/030_extract_movie_attributes/26_design_review_result.md` | 設計レビュー結果 |
| `docs/recording_cleanup/features/030_extract_movie_attributes/27_flow_review_result.md` | フローレビュー結果 |
| `original/recording_cleanup_poc/recording_cleanup/movie_rules.py` | 参照実装（読み取り専用） |
| `original/recording_cleanup_poc/tests/test_movie_rules.py` | 参照テスト（読み取り専用） |

---

## チェック対象

| 対象 | パス |
|---|---|
| 実装ファイル | `src/recording_cleanup/features/movie_rules.py`（実装後） |
| テストファイル | `tests/recording_cleanup/features/test_movie_rules.py`（実装後） |

---

## チェック対象外

| 対象外 | 理由 |
|---|---|
| entrypoint のループ制御 | entrypoint / orchestration の責務 |
| CLI 引数解析・設定ファイル読み込み | entrypoint の責務 |
| 候補種別（STRONG/MEDIUM/WEAK 等）の判定 | `050_compare_fingerprints` の責務 |
| レポート生成・出力 | `060_generate_report` の責務 |
| 指紋生成・比較 | `040_build_fingerprint` / `050_compare_fingerprints` の責務 |
| ffprobe によるメタデータ取得 | `020_extract_metadata` の責務 |
| ファイルパスの走査 | `010_scan_files` の責務 |
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | 未決事項（解決しない） |

---

## 仕様チェック

| No | チェック項目 | 判定 | コメント |
|---|---|---|---|
| SP-01 | `MovieAttributes` の全10フィールドが仕様と一致している | 未確認 | `is_movie` / `is_subtitled` / `is_dubbed` / `is_bilingual` / `is_letterbox` / `is_uncut` / `is_cut` / `is_wowow` / `channel_hint` / `version_keywords` の順・型が `20_spec.md` および `movie_rules.py` と一致しているか確認 |
| SP-02 | `@dataclass(frozen=True)` が付与されている | 未確認 | `frozen=True` により `FrozenInstanceError` が発生することを `T-DA-01` で確認する |
| SP-03 | `has_movie_signal` はフィールドではなく `@property` として定義されている | 未確認 | `dataclasses.fields()` の長さが10であること（`has_movie_signal` がフィールドに含まれないこと）を `T-DA-02` で確認する |
| SP-04 | `has_movie_signal` の条件が `is_movie or bool(version_keywords) or channel_hint is not None` である | 未確認 | 3条件が独立して True になるケースを T-DA-03 / T-DA-04 / T-DA-05 でそれぞれ確認する。すべて False の場合も T-DA-06 で確認する |
| SP-05 | `extract_movie_attributes()` の入力型が `str \| Path` である | 未確認 | Path 型とフルパス str 型の両方を T-EX-01 / T-EX-02 で確認する |
| SP-06 | `movie_flags()` の入力型が `MovieAttributes \| None` であり、`None` のとき `""` を返す | 未確認 | T-FL-01 で `movie_flags(None) == ""` を確認する |
| SP-07 | `movie_reference_note()` の両引数が `MovieAttributes \| None` であり、いずれかが `None` のとき `""` を返す | 未確認 | T-RN-01 / T-RN-02 で左右それぞれ `None` のケースを確認する |
| SP-08 | `version_keywords` の順序がキーワードグループ処理順であり、ファイル名内の出現位置に依存しない | 未確認 | T-VK-01 で「ファイル名で後方にあるグループのキーワードが `version_keywords` では前に来ないこと」を確認する（例: `"字幕版_映画_サンプル.ts"` → `("映画_", "字幕", "字幕版")`） |
| SP-09 | `movie_reference_note()` の差分対象が4属性（`is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow`）のみである | 未確認 | T-RN-05〜T-RN-08 で4属性それぞれの差分で TEXT_DIFF_NOTE が返ることを確認する |
| SP-10 | 差分対象外属性（`is_letterbox` / `is_uncut` / `is_cut` / `is_movie`）の単独差分では `""` が返る | 未確認 | T-RN-10（is_letterbox）/ T-RN-11（is_uncut）/ T-RN-12（is_cut）/ T-RN-13（is_movie）で確認する |
| SP-11 | `TEXT_DIFF_NOTE` の文字列が `movie_rules.py` の定数と完全一致している | 未確認 | T-RN-14 で `from recording_cleanup.features.movie_rules import TEXT_DIFF_NOTE` してインポートした定数と完全一致することを確認する |
| SP-12 | この feature の出力が候補種別判定に使われないことが実装に反映されている | 未確認 | 候補種別判定ロジックを `src/recording_cleanup/features/movie_rules.py` に追加していないことを確認する |
| SP-13 | 外部コマンド・外部ライブラリへの依存がない | 未確認 | import 文に `subprocess` / `json` / `ffprobe` 関連のライブラリが含まれていないことを確認する。標準ライブラリ（`pathlib` / `dataclasses` / `__future__`）のみであること |

---

## 設計チェック

| No | チェック項目 | 判定 | コメント |
|---|---|---|---|
| DS-01 | `extract_movie_attributes()` が `Path(file_name).name` でファイル名部分のみを取り出している | 未確認 | ディレクトリパスを含む入力で T-EX-01 / T-EX-02 が通ることで確認する |
| DS-02 | 8キーワードグループの処理順が `MOVIE → SUBTITLED → DUBBED → BILINGUAL → LETTERBOX → UNCUT → CUT → WOWOW` の順である | 未確認 | `_matches_any()` の呼び出し順を `21_design.md` および `movie_rules.py` と照合する。T-VK-01 でもこの順序を検証する |
| DS-03 | 全グループで同じ `matched: list[str] = []` を共有して `_matches_any()` に渡している | 未確認 | `matched` リストが8回の `_matches_any()` 呼び出しで共有されていることを実装コードで確認する |
| DS-04 | `channel_hint` は `is_wowow=True` のときのみ `"WOWOW"` を設定し、それ以外は `None` である | 未確認 | T-EX-12 で `is_wowow=True` の場合に `channel_hint="WOWOW"` を、T-EX-13 で `is_wowow=False` の場合に `channel_hint=None` を確認する |
| DS-05 | `version_keywords` が `tuple(dict.fromkeys(matched))` で生成されている | 未確認 | 実装コードの `version_keywords=tuple(dict.fromkeys(matched))` の形を `movie_rules.py` と照合する |
| DS-06 | `_matches_any()` が `matched.extend(found)` による破壊的変更を行う | 未確認 | T-MA-04 で呼び出し前後の `matched` リスト内容が変わることを確認する |
| DS-07 | `_matches_any()` がグループ内で複数キーワードがマッチした場合にすべてを `matched` に追加する | 未確認 | T-MA-05 で `SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー")` のうち `"字幕"` と `"字幕版"` の両方が `matched` に追加されることを確認する |
| DS-08 | `movie_flags()` の表示順が固定順（映画 / 字幕 / 吹替 / 二カ国語 / レターボックス / ノーカット/完全版 / カット版 / WOWOW）である | 未確認 | T-FL-11 で複数属性が True の場合に固定順・"/" 区切りで出力されることを確認する |
| DS-09 | `movie_flags()` が `"/".join(flags)` で返す | 未確認 | T-FL-11 で `"映画/字幕"` のような "/" 区切り文字列が返ることを確認する |
| DS-10 | `movie_flags()` が `channel_hint` を `not in flags` チェックで重複追加しない | 未確認 | T-FL-12 で `is_wowow=True` の場合に `"WOWOW"` が1回だけ含まれることを `flags_str.count("WOWOW") == 1` で確認する |
| DS-11 | `movie_reference_note()` の返値決定が4段階の順序（None チェック → has_movie_signal チェック → 4属性差分 → TEXT_DIFF_NOTE or ""）である | 未確認 | T-RN-01〜T-RN-09 の各分岐を順に確認する |
| DS-12 | `_matches_any()` が `keyword in name` の部分文字列一致で判定し、正規表現を使わない | 未確認 | 実装コードに `re.` 等の正規表現ライブラリが含まれていないことを確認する。T-MA-06 で部分一致が動作することも確認する |
| DS-13 | `_matches_any()` が大文字小文字を区別して判定する | 未確認 | T-MA-07 で小文字 `"wowow"` が `("WOWOW",)` にマッチしないことを確認する |
| DS-14 | 実装ファイルパスが `src/recording_cleanup/features/movie_rules.py` である | 未確認 | `AGENTS.md` のディレクトリ構成方針（番号プレフィックスを付けない）に従っているか確認する |
| DS-15 | テストファイルパスが `tests/recording_cleanup/features/test_movie_rules.py` である | 未確認 | `AGENTS.md` のテスト配置方針に従っているか確認する |

---

## フローチェック

| No | チェック項目 | 判定 | コメント |
|---|---|---|---|
| FL-01 | `extract_movie_attributes()` のフローが「ファイル名取り出し → matched 初期化 → 8グループ処理 → channel_hint 設定 → version_keywords 生成 → MovieAttributes 返却」の順である | 未確認 | `22_flow.md` の詳細フローと実装コードを照合する |
| FL-02 | 8グループの処理順が `MOVIE → SUBTITLED → DUBBED → BILINGUAL → LETTERBOX → UNCUT → CUT → WOWOW` であり、この順序が `version_keywords` の順序を決定する | 未確認 | T-VK-01 で `"字幕版_映画_サンプル.ts"` → `version_keywords=("映画_", "字幕", "字幕版")` を確認する（ファイル名内で "字幕版" が前でも MOVIE が先）|
| FL-03 | 全グループで同じ `matched` リストを共有しており、各 `_matches_any()` 呼び出しが `matched` に追記していく構造になっている | 未確認 | 実装コードの `matched = []` の初期化が8グループ呼び出しの前に1回だけ行われることを確認する |
| FL-04 | グループ内で複数キーワードがマッチした場合、すべてのキーワードが `matched` に追加される（`_matches_any()` の `extend` による） | 未確認 | T-VK-03 で `"映画_サンプル 字幕版.ts"` → `version_keywords=("映画_", "字幕", "字幕版")` を確認する（"字幕版" が "字幕" を包含するため両方マッチ） |
| FL-05 | `version_keywords` の順序はファイル名内の出現位置には依存しない | 未確認 | T-VK-01 / T-VK-02 で位置依存でないことを確認する。`22_flow.md` の順序保証テーブルと実装を照合する |
| FL-06 | `dict.fromkeys(matched)` による重複除去が実装されている | 未確認 | 同じキーワードが重複して `matched` に入った場合でも `version_keywords` に重複が生じないことを T-VK-04 で確認する |
| FL-07 | `channel_hint` の設定が is_wowow 判定後（8グループ処理後）に行われる | 未確認 | 実装コードで `channel_hint = "WOWOW" if is_wowow else None` が `_matches_any()` 呼び出しの後に置かれていることを確認する |
| FL-08 | `movie_flags()` の分岐が「attributes=None → "" / 各フラグチェック（固定順）→ channel_hint チェック → "/".join」の順である | 未確認 | T-FL-01〜T-FL-13 と実装コードのフローを `22_flow.md` と照合する |
| FL-09 | `movie_flags()` の `channel_hint` チェックが `attributes.channel_hint and attributes.channel_hint not in flags` の条件で重複を回避している | 未確認 | T-FL-12 で `is_wowow=True` 時に `"WOWOW"` が重複しないことを確認する。T-FL-13 で `is_wowow=False` かつ `channel_hint="WOWOW"` の場合に末尾追加されることを確認する |
| FL-10 | `movie_reference_note()` の分岐が「None チェック → has_movie_signal チェック → 4属性差分チェック → TEXT_DIFF_NOTE or ""」の順である | 未確認 | T-RN-01〜T-RN-09 のテストケースがこの順序の各段階をカバーしていることを確認する |
| FL-11 | `movie_reference_note()` の差分チェックが `is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow` の4属性のみを対象としている | 未確認 | 実装コードの `if` 条件が4属性のみであることを `movie_rules.py` と照合する |
| FL-12 | `is_letterbox` 単独差分で `movie_reference_note()` が `""` を返す | 未確認 | T-RN-10 で `is_letterbox` のみ左右で異なり他4属性が一致する場合に `""` が返ることを確認する（`test_letterbox_alone_does_not_build_reference_note` の再現） |
| FL-13 | 片側だけ `has_movie_signal=True` の場合、差分チェック（4属性比較）へ進む | 未確認 | T-RN-04 で left が `is_movie=True`・right が全 False（4属性一致）の場合に `""` が返ることを確認する |

---

## テスト計画チェック

| No | チェック項目 | 判定 | コメント |
|---|---|---|---|
| TS-01 | `movie_flags()` の全観点が T-FL-01〜T-FL-13 で補強されている | 未確認 | 既存テスト（`test_movie_rules.py`）は `movie_flags` を一切テストしていない。T-FL-01（None → ""）/ T-FL-02（全 False → ""）/ T-FL-03〜T-FL-10（各属性単独）/ T-FL-11（複数属性・固定順）/ T-FL-12（WOWOW 重複回避）/ T-FL-13（channel_hint 末尾追加）が実装されているか確認する |
| TS-02 | `version_keywords` の具体値（タプル内容）を確認するテストが含まれている | 未確認 | フラグの True/False のみでなく、`version_keywords` のタプル値を `assert result.version_keywords == (...)` で確認していることを確認する |
| TS-03 | グループ内複数キーワードマッチ（例: `"字幕版"` → `"字幕"` と `"字幕版"` の両方）のテストが含まれている | 未確認 | T-VK-03 で `"映画_サンプル 字幕版.ts"` → `version_keywords=("映画_", "字幕", "字幕版")` を確認する（27_flow_review_result.md B-1 反映）|
| TS-04 | グループ処理順の確認テスト（ファイル名内出現順ではない）が含まれている | 未確認 | T-VK-01 で `"字幕版_映画_サンプル.ts"` → `version_keywords=("映画_", "字幕", "字幕版")` を確認する（ファイル名内で "字幕版" が前でも MOVIE グループが先処理）|
| TS-05 | `_matches_any()` の直接テストが含まれている | 未確認 | T-MA-01〜T-MA-07 で `from recording_cleanup.features.movie_rules import _matches_any` してテストしていることを確認する |
| TS-06 | `_matches_any()` の破壊的変更（`matched.extend`）テストが含まれている | 未確認 | T-MA-04 で呼び出し前後の `matched` リストの内容を確認するテストが実装されていることを確認する |
| TS-07 | `movie_reference_note()` の差分対象外属性（is_letterbox / is_uncut / is_cut / is_movie）テストが含まれている | 未確認 | T-RN-10（is_letterbox）/ T-RN-11（is_uncut）/ T-RN-12（is_cut）/ T-RN-13（is_movie）の各単独差分で `""` が返ることを確認する |
| TS-08 | `movie_reference_note()` の片側 `has_movie_signal=True` テストが含まれている | 未確認 | T-RN-04 で片側のみ `is_movie=True` の場合（4属性は一致）に `""` が返ることを確認する |
| TS-09 | 外部モックなしの単体テスト方針になっている | 未確認 | テストファイルに `unittest.mock.patch` / `subprocess` 等のモック設定が含まれていないことを確認する |
| TS-10 | entrypoint / orchestration / `060_generate_report` のテストが混入していない | 未確認 | ループ制御・複数ファイル処理・レポート出力の確認がテストに含まれていないことを確認する |
| TS-11 | `MovieAttributes` の `frozen=True` 確認テストが含まれている | 未確認 | T-DA-01 で `FrozenInstanceError`（または `AttributeError`）が `pytest.raises` で確認されていることを確認する |
| TS-12 | `TEXT_DIFF_NOTE` の文字列値確認テストが含まれている | 未確認 | T-RN-14 で `"文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"` と完全一致することを確認する |
| TS-13 | 大文字小文字区別のテストが含まれている | 未確認 | T-EX-14（小文字 "wowow" → `is_wowow=False`）/ T-MA-07（小文字 "wowow" と大文字キーワードが不一致）が実装されていることを確認する |
| TS-14 | Path 型・str フルパスのパス正規化テストが含まれている | 未確認 | T-EX-01（`Path("/data/録画/映画_サンプル.ts")`）/ T-EX-02（`"/data/録画/映画_サンプル.ts"` 文字列）で `is_movie=True` が確認されていることを確認する |
| TS-15 | `make_attrs()` 相当のヘルパー関数が定義されている場合、全10フィールドを網羅している | 未確認 | デフォルト値なしの `MovieAttributes` を構築するヘルパーを使用する場合は、全10フィールドのデフォルトが正しいことを確認する |

---

## レビュー指摘反映チェック

| No | 指摘元 | チェック項目 | 判定 | コメント |
|---|---|---|---|---|
| RV-01 | 25_review_result.md B-1 | `version_keywords` の順序説明が「ファイル名内での出現順」ではなく「キーワードグループ処理順」として正しく実装されている | 未確認 | 25_review_result.md B-1 で「ファイル名内での出現順」という不正確な説明が指摘された。21_design.md で「グループ処理順・グループ内はキーワードタプル宣言順」として修正済み。実装コードがこの仕様に従っているか、T-VK-01 で確認する |
| RV-02 | 25_review_result.md B-2 | `movie_flags()` の既存テスト不足が 23_test_plan.md の T-FL-01〜T-FL-13 で補強されており、実装で確認されている | 未確認 | 25_review_result.md B-2 で既存テストが `movie_flags` を一切テストしていないことが指摘された。T-FL-01〜T-FL-13 の13テストが実装されているか確認する |
| RV-03 | 26_design_review_result.md B-1 | `movie_reference_note()` の差分対象が4属性（`is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow`）のみであり、差分対象外（`is_letterbox` / `is_uncut` / `is_cut` / `is_movie`）と明確に区別されている | 未確認 | 26_design_review_result.md B-1 で差分対象の表現が紛らわしいことが指摘された。22_flow.md の ✓/✗ テーブルで反映済み。実装コードの `if` 条件が4属性のみであることを `movie_rules.py` と照合する |
| RV-04 | 27_flow_review_result.md B-1 | グループ内複数キーワードマッチ（例: `"字幕版"` を含むファイル名で `"字幕"` と `"字幕版"` の両方がマッチする）のテストが T-VK-03 で実装されている | 未確認 | 27_flow_review_result.md B-1 で既存テストがこのシナリオを確認していないことが指摘された。T-VK-03 で `version_keywords=("映画_", "字幕", "字幕版")` を検証するテストが実装されているか確認する |

---

## 責務境界チェック

| No | チェック項目 | 判定 | コメント |
|---|---|---|---|
| RB-01 | 候補種別（STRONG/MEDIUM/WEAK 等）の判定ロジックを含めていない | 未確認 | `movie_rules.py` の実装に候補種別判定・REVIEW/SKIPPED 分類が含まれていないことを確認する |
| RB-02 | `060_generate_report` との統合判断を確定していない | 未確認 | `movie_flags()` / `movie_reference_note()` の呼び出しタイミング決定を実装に含めていないことを確認する。統合判断はこの feature の責務外 |
| RB-03 | entrypoint のループ制御（複数ファイルへの適用）を含めていない | 未確認 | `movie_rules.py` に for ループ等のファイル巡回処理が含まれていないことを確認する |
| RB-04 | `010_scan_files` の責務（ファイルパスの走査・一覧取得）を含めていない | 未確認 | `movie_rules.py` に `os.walk` / `glob` 等のファイル走査処理が含まれていないことを確認する |
| RB-05 | `020_extract_metadata` の責務（ffprobe によるメタデータ取得）を含めていない | 未確認 | `movie_rules.py` に `subprocess` / `ffprobe` 関連の処理が含まれていないことを確認する |
| RB-06 | `040_build_fingerprint` の責務（フレーム指紋生成）を含めていない | 未確認 | `movie_rules.py` にフレーム抽出・指紋生成処理が含まれていないことを確認する |
| RB-07 | `050_compare_fingerprints` の責務（指紋比較・候補種別判定）を含めていない | 未確認 | `movie_rules.py` に指紋比較・類似度計算処理が含まれていないことを確認する |
| RB-08 | 正規表現化していない | 未確認 | `movie_rules.py` に `import re` が含まれていないことを確認する |
| RB-09 | キーワードセットを設定ファイル化していない | 未確認 | 8グループの定数（`MOVIE_KEYWORDS` 等）がファイル内にハードコードされており、外部設定ファイルから読み込む処理を追加していないことを確認する |
| RB-10 | `channel_hint` 対象チャンネルを WOWOW 以外に増やしていない | 未確認 | `channel_hint = "WOWOW" if is_wowow else None` のロジックに他チャンネルの判定が追加されていないことを確認する |
| RB-11 | `is_cut` と `is_uncut` の排他制御を追加していない | 未確認 | 両キーワードがファイル名に含まれれば両方 True になる既存 PoC の挙動を維持していることを確認する（排他ロジックを追加していないこと） |

---

## 未決事項チェック

| No | 未決事項 | 判定 | コメント |
|---|---|---|---|
| PD-01 | `030_extract_movie_attributes` と `060_generate_report` の統合判断が未決のまま | 未確認 | `movie_flags()` / `movie_reference_note()` の結果をレポートに含める判断を `movie_rules.py` で確定していないことを確認する。統合先の実装が `movie_rules.py` に混入していないこと |
| PD-02 | `is_cut` と `is_uncut` が同時に True になるケースの仕様許容が未決のまま | 未確認 | 排他制御ロジック（`is_cut` と `is_uncut` が同時 True の場合の特別処理）が実装に追加されていないことを確認する |
| PD-03 | `has_movie_signal` の定義の妥当性が未決のまま | 未確認 | `has_movie_signal` の条件を `movie_rules.py` の既存定義（`is_movie or bool(version_keywords) or channel_hint is not None`）から変更していないことを確認する |
| PD-04 | `channel_hint` が WOWOW のみ対応している理由が未決のまま | 未確認 | WOWOW 以外のチャンネルを `channel_hint` に追加する実装がされていないことを確認する |

---

## 実装前の重点確認

### 1. version_keywords の順序（最重要）

`version_keywords` の順序はキーワードグループ処理順（`_matches_any()` の呼び出し順）に従い、ファイル名内の出現位置には依存しない。

```
# 例: "字幕版_映画_サンプル.ts"
# ファイル名内では "字幕版" が先だが、
# MOVIE グループが SUBTITLED グループより先に処理されるため:
version_keywords = ("映画_", "字幕", "字幕版")  # MOVIE の "映画_" が先
#                              ↑↑↑
# グループ内複数マッチ: "字幕版" が "字幕" を包含するため
# SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー") の
# "字幕" と "字幕版" の両方が matched に追加される
```

参照: `25_review_result.md` B-1 / `27_flow_review_result.md` B-1 / `22_flow.md` 順序保証テーブル

---

### 2. グループ内複数キーワードマッチ（最重要）

`SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー")` のとき、`"字幕版"` を含むファイル名では `"字幕"` も `"字幕版"` もマッチする（`"字幕版"` が `"字幕"` を包含するため）。

- `_matches_any()` は `[keyword for keyword in keywords if keyword in name]` でマッチしたすべてを返す
- `matched.extend(found)` でリストに全マッチを追加する
- 結果として `version_keywords` に `"字幕"` と `"字幕版"` の両方が含まれる

テスト T-VK-03 でこの動作を確認する。

---

### 3. `_matches_any()` の破壊的変更

`_matches_any()` は `matched` リストを `extend` で直接変更する（破壊的変更）。

- 正しい実装: `matched.extend(found)` — 呼び出し側の `matched` が変わる
- 誤った実装例: `matched = matched + found` — 呼び出し側の `matched` は変わらない（ローカル変数になる）

`matched` の参照渡しが正しく機能していることを T-MA-04 で確認する。

---

### 4. `movie_reference_note()` の差分対象と差分対象外

| 属性 | 差分対象 | 備考 |
|---|---|---|
| `is_subtitled` | ✓ | 差分があれば TEXT_DIFF_NOTE |
| `is_dubbed` | ✓ | 差分があれば TEXT_DIFF_NOTE |
| `is_bilingual` | ✓ | 差分があれば TEXT_DIFF_NOTE |
| `is_wowow` | ✓ | 差分があれば TEXT_DIFF_NOTE |
| `is_letterbox` | ✗ | 差分があっても "" （設計意図として維持） |
| `is_uncut` | ✗ | 差分があっても "" |
| `is_cut` | ✗ | 差分があっても "" |
| `is_movie` | ✗ | 差分があっても "" |

実装コードの `if` 条件が4属性のみであることを `movie_rules.py` と照合する。

---

### 5. `movie_flags()` の `channel_hint` 重複回避

`is_wowow=True` の場合、`is_wowow` フラグで `"WOWOW"` が flags に追加され、さらに `channel_hint="WOWOW"` が `not in flags` チェックを経てスキップされる。結果として `"WOWOW"` は1回だけ出力される。

T-FL-12 でこの動作を `flags_str.count("WOWOW") == 1` で確認する。

---

## 実装後の重点確認

### A. 実装コードと既存 PoC の照合

実装完了後、以下の各点で `movie_rules.py` と照合する:

- 定数名・キーワード内容（8グループ全定数・全キーワード・`TEXT_DIFF_NOTE`）
- `MovieAttributes` の全10フィールドの順序・型
- `_matches_any()` のシグネチャと内部フロー（`extend` による破壊的変更）
- `extract_movie_attributes()` のグループ呼び出し順（MOVIE→WOWOW）
- `movie_flags()` の属性確認順（`is_movie`→`is_subtitled`→...→`is_wowow`→`channel_hint`）
- `movie_reference_note()` の `if` 条件（4属性のみ）

---

### B. テストコードの観点網羅確認

実装完了後、以下を確認する:

| 確認観点 | 対応テスト | 確認方法 |
|---|---|---|
| `movie_flags()` の全観点 | T-FL-01〜T-FL-13 | 既存テスト（`test_movie_rules.py`）には `movie_flags` のテストが一切ない。13テストすべてが追加されていることを確認する |
| グループ内複数マッチの `version_keywords` | T-VK-03 | `"字幕版"` → `("映画_", "字幕", "字幕版")` の検証が `assert result.version_keywords == (...)` で行われていることを確認する |
| グループ処理順の `version_keywords` | T-VK-01 | `"字幕版_映画_サンプル.ts"` → `("映画_", "字幕", "字幕版")` の検証が行われていることを確認する |
| 差分対象外属性（`is_uncut` / `is_cut` / `is_movie`） | T-RN-11〜13 | 既存テストには `is_letterbox` 以外の差分対象外確認がない。T-RN-11〜13 が追加されていることを確認する |
| `_matches_any()` 直接テスト | T-MA-01〜07 | `from recording_cleanup.features.movie_rules import _matches_any` でインポートしてテストしていることを確認する |

---

## 後続作業

1. この `24_review_checklist.md` を人間がレビューする
2. 必要に応じて `24_review_checklist.md` を修正する
3. `src/recording_cleanup/features/movie_rules.py` を実装する（`23_test_plan.md` 完成・人間レビュー後）
4. `tests/recording_cleanup/features/test_movie_rules.py` を実装する（`23_test_plan.md` に基づく）
5. このチェックリストに基づいて実装・テストをレビューする
6. レビュー結果を別途レビュー結果ファイルに記録する
7. `040_build_fingerprint` の設計作業へ進む

---

## レビュー時の注意

- `original/` 配下のファイルは読み取り専用の参照実装です。レビュー中に変更しないでください
- 未決事項（PD-01〜PD-04）は意図的に解決を保留しています。実装時に解決されていた場合はその理由を確認してください
- このチェックリストはレビュー観点の定義です。このファイルにレビュー結果や指摘事項を書き込まず、別途レビュー結果ファイルに記録してください
- T-FL-13（`is_wowow=False` かつ `channel_hint="WOWOW"` の直接構築）は `extract_movie_attributes()` では生成できない状態です。`movie_flags()` のコードパスをテストする目的でのみ使用します
