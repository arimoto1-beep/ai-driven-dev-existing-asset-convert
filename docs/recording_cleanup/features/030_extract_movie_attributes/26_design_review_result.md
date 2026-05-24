# 030_extract_movie_attributes 設計レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
  - `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
  - `original/recording_cleanup_poc/tests/test_movie_rules.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`

---

## 総合判定

**GO**

`movie_rules.py` との整合・25_review_result.md の B 指摘反映・責務境界・未決事項の扱いのすべてが正確で、`22_flow.md` 作成へ進める水準にある。B 指摘が1点あるが、`movie_reference_note()` の返値決定テーブル自体は正確であり、記述の紛らわしさを踏まえて `22_flow.md` 作成時に注意すれば十分。

---

## 良い点

- `MovieAttributes` の `@dataclass(frozen=True)` 定義・全10フィールド・すべて位置引数（デフォルト値なし）が `movie_rules.py` と完全一致している
- `has_movie_signal` のプロパティ条件（`is_movie or bool(version_keywords) or channel_hint is not None`）がソースと完全一致し、テーブルとコードスニペットの両形式で記載されている
- 「version_keywords の順序保証」専用セクションを設け、グループ処理順・グループ内タプル宣言順・ファイル名内出現位置ではないことを三層で明示している（25_review_result.md B-1 反映）
- `_matches_any()` の破壊的変更（`matched` リストへの `extend`）が関数設計と実装時の注意点の両方に記載されており、実装ミスを防ぐ構成になっている
- `movie_flags()` の表示文字列の属性順・`"/".join`・`channel_hint` 重複回避（`not in flags`）が設計テーブルと注意書きで整理されている
- `movie_flags()` の既存テスト不足を「テスト補強が必要な点」として 23_test_plan.md 作成への申し送りとして明示している（25_review_result.md B-2 反映）
- `movie_reference_note()` の返値決定ロジックがテーブル形式で明確に整理されており、4条件の順序・内容がソースと一致している
- `is_letterbox` 差分を無視する設計意図が明記され、既存テスト名（`test_letterbox_alone_does_not_build_reference_note`）も参照されている
- 共通化候補「なし」の理由（標準ライブラリのみで完結・他 feature との処理重複なし）が明記されており、不要な提案が混入していない

---

## 指摘事項

### A. 22_flow.md 作成前に修正した方がよい点

**なし**

---

### B. 22_flow.md 作成時に注意すべき点

**B-1. `movie_reference_note()` の「設計上の注意点」2番目の箇条の表現が紛らわしい**

現在の記述:

```
- `is_uncut`・`is_cut`・`is_movie`・`is_bilingual` の `is_bilingual` は差分対象に含まれる
  - ※ 上記を整理すると差分対象は `is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow` の4属性のみ
```

「A・B・C・D の D は差分対象に含まれる」という構文は、「A・B・C は含まれず D のみ含まれる」という意図が読みにくい。サブ箇条の補足説明が正確なため実害はないが、22_flow.md 作成時に参照する際に誤読されるリスクがある。

**22_flow.md 作成時に注意すべきこと:**

- 差分対象は4属性（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）のみである
- 差分対象外の属性: `is_letterbox`・`is_uncut`・`is_cut`・`is_movie`
- `movie_reference_note()` の返値決定テーブル（21_design.md のテーブル）が正確な情報源として優先される

---

### C. 共通プロンプトへの改善候補

**なし**

---

## 20_spec.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| MovieAttributes 全10フィールド | OK | is_movie〜version_keywords の10フィールドが 20_spec.md と完全一致 |
| frozen dataclass | OK | `@dataclass(frozen=True)` が設計コードスニペットに明記されている |
| has_movie_signal の条件 | OK | `is_movie or bool(version_keywords) or channel_hint is not None` がテーブル・コードの両方で一致 |
| extract_movie_attributes 入力・出力 | OK | `str \| Path` 入力・`MovieAttributes` 出力・例外なし設計が一致 |
| movie_flags 入力・出力・None 扱い | OK | `MovieAttributes \| None` 入力・`str` 出力・`None → ""` が一致 |
| movie_reference_note 入力・出力・None 扱い | OK | 両引数 `MovieAttributes \| None`・`str` 出力・`None → ""` が一致 |
| 候補種別判定に使わない | OK | 目的セクションに「候補種別判定には使われない」が明記されている |
| 060_generate_report との統合判断が未決 | OK | 未決事項テーブルに「現時点では未確定」として維持されている |

---

## 25_review_result.md 指摘反映確認

| 指摘 | 判定 | コメント |
|---|---|---|
| B-1: version_keywords の順序根拠（グループ処理順） | OK | 「version_keywords の順序保証」専用セクションで3層明示。実装時の注意点にも「呼び出し順を変えると順序が変わる」旨を記載 |
| B-1: dict.fromkeys(matched) による重複除去 | OK | データ構造・処理概要ステップ5・実装時の注意点の3箇所に記載 |
| B-2: movie_flags() テスト補強が 23_test_plan.md への申し送りとして残されている | OK | 「テスト補強が必要な点」セクションに4観点が列挙されている |

---

## 既存 PoC との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 定数名・キーワードセット | OK | 8グループ全定数・全キーワード・TEXT_DIFF_NOTE がソースと完全一致 |
| _matches_any() のシグネチャ | OK | `(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool` が一致 |
| _matches_any() の破壊的変更 | OK | 「破壊的変更あり・呼び出し側から渡す」が関数設計・実装時の注意点の両方に記載 |
| extract_movie_attributes() グループ呼び出し順 | OK | MOVIE→SUBTITLED→DUBBED→BILINGUAL→LETTERBOX→UNCUT→CUT→WOWOW の順がソースと一致 |
| channel_hint が WOWOW のみ | OK | `is_wowow=True` のときのみ `"WOWOW"` 設計がソースと一致 |
| movie_flags() の表示順・"/" 区切り・channel_hint 重複回避 | OK | 8属性の表示順テーブル・`"/".join`・`not in flags` チェックがソースと一致 |
| movie_reference_note() 差分対象4属性 | OK | is_subtitled・is_dubbed・is_bilingual・is_wowow の4属性がテーブルに明記 |
| is_letterbox 差分を無視 | OK | 設計上の注意点に明記。テスト名も参照されている |

---

## 既存テストとの整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| キーワード判定の挙動 | OK | 字幕版・日本語吹替・WOWOW・レターボックス各ケースが設計でカバーされている |
| movie_reference_note() の返値条件 | OK | 字幕/吹替差分・WOWOW差分→TEXT_DIFF_NOTE・同一→"" の各ケースが返値テーブルに一致 |
| レターボックス単独差分で note を作らない | OK | 設計上の注意点に明記され、テスト名（`test_letterbox_alone_does_not_build_reference_note`）も参照されている |
| movie_flags() のテスト不足 | OK | 既存テスト未カバーの観点が23_test_plan.md への申し送りとして残されている（B-2 反映） |
| spec の過不足 | OK | 設計がテストで確認されている挙動を網羅しており、テストを超えた仕様を勝手に追加していない |

---

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 010_scan_files 境界 | OK | ファイルパスの走査・一覧取得が対象外テーブルに記載されている |
| 020_extract_metadata 境界 | OK | ffprobe によるメタデータ取得が対象外テーブルに記載されている |
| 040_build_fingerprint 境界 | OK | フレーム指紋生成が対象外テーブルに記載されている |
| 050_compare_fingerprints 境界 | OK | 指紋列比較・候補種別判定が対象外テーブルに記載されている |
| 060_generate_report 境界 | OK | レポート整形・出力が対象外テーブルに記載。統合判断は未決として維持されている |
| entrypoint ループ制御 | OK | ループ制御・設定ファイル読み込み・verbose ログが責務境界テーブルおよび対象外テーブルに記載されている |
| 実装改善・リファクタリング | OK | 「今回は対象外」として明記されている |

---

## 設計上の重点確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 実装ファイルパスの妥当性 | OK | `src/recording_cleanup/features/movie_rules.py` は AGENTS.md のディレクトリ構成に準拠。番号プレフィックスを付けない方針も明記されている |
| テストファイルパスの妥当性 | OK | `tests/recording_cleanup/features/test_movie_rules.py` は AGENTS.md のテスト配置方針に準拠 |
| 「例外を発生させない」の対象範囲 | OK | 入力は `str`・`Path`・`MovieAttributes`・`None` に限定されており、ファイルアクセスも外部コマンドも行わないため、設計として適切 |
| from __future__ import annotations の扱い | OK | `str \| Path` 型ヒント用として必要な範囲に留まっており、Python バージョン前提の記述も実装メモとして適切 |
| _matches_any() を内部ヘルパーとして設計することの妥当性 | OK | 既存 PoC と同じ構造。8グループ呼び出しで繰り返し使われる処理としてヘルパー化は妥当 |
| 共通化候補「なし」の妥当性 | OK | 標準ライブラリのみ・他 feature との処理重複なしという理由が記載されており、「なし」は適切 |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `22_flow.md` では `extract_movie_attributes()` のキーワードグループ処理フロー（8グループ順の matched リスト蓄積 → dict.fromkeys → tuple）を中心に記述する
- `movie_flags()` / `movie_reference_note()` の呼び出しフローも 22_flow.md に含める
- B-1 を踏まえ、22_flow.md では `movie_reference_note()` の差分対象を「is_subtitled・is_dubbed・is_bilingual・is_wowow の4属性」と明示し、除外属性（is_letterbox・is_uncut・is_cut・is_movie）をフロー図またはコメントで補足する
- `movie_flags()` は既存テストが不足しているため、23_test_plan.md で補強する前提を維持する
- 未決事項（060_generate_report 統合判断・is_cut/is_uncut 同時 True・has_movie_signal 定義・channel_hint WOWOW のみ）は解決せず維持する
- 候補種別判定には使わない前提を維持する
