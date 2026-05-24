# 030_extract_movie_attributes フローレビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/030_extract_movie_attributes/22_flow.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
  - `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md`
  - `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md`
  - `docs/recording_cleanup/features/030_extract_movie_attributes/26_design_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
  - `original/recording_cleanup_poc/tests/test_movie_rules.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`

---

## 総合判定

**GO**

`movie_rules.py` との整合・26_design_review_result.md の B-1 反映・version_keywords の順序保証・責務境界・未決事項の維持がすべて正確で、`23_test_plan.md` 作成へ進める水準にある。B 指摘が1点あるが、`22_flow.md` の内容自体は正確であり、`23_test_plan.md` 作成時に意識すれば十分。

---

## 良い点

- `extract_movie_attributes()` のフロー図と詳細フローの2段構成になっており、概略から詳細へ段階的に追える構造になっている
- `version_keywords` の順序保証を専用テーブル（「順序の根拠 / グループ内の順序 / ファイル名内の出現位置には依存しない / 重複除去 / マッチなし」の5行）で整理し、ファイル名内出現位置との違いを具体例（`"字幕版_映画_サンプル.ts"` → `("映画_", "字幕版")`）で示している
- `movie_reference_note()` の差分対象テーブルで ✓/✗ による明確な区別と「is_letterbox の差分は返値に影響しない（意図的な設計として維持。既存テスト `test_letterbox_alone_does_not_build_reference_note` で確認済み）」という説明を組み合わせており、26_design_review_result.md B-1 の反映が完全にできている
- `_matches_any()` の破壊的変更（`extend`）を ★ マーク付きで全体フロー図・`_matches_any()` 詳細・実装時の注意点の3箇所に記載しており、実装ミスを防ぐ構成になっている
- `movie_flags()` の `channel_hint` 重複回避（`not in flags` チェック）と `is_wowow=True` 時の重複なし動作を内部フロー・出力例・実装時の注意点の3箇所で一貫して説明している
- `movie_flags()` の既存テスト不足（25_review_result.md B-2）が「テスト補強が必要な点」として内部フロー内に残されており、23_test_plan.md 作成への申し送りが明確
- `movie_flags()` / `movie_reference_note()` の呼び出しタイミングがこの feature の責務外であること・候補種別判定に使わないことが全体フロー・後続接続・対象外の3箇所で一貫して明記されている
- 未決事項（060_generate_report 統合判断・is_cut/is_uncut 同時 True・has_movie_signal 定義・channel_hint WOWOW のみ）が勝手に確定されずに維持されている
- `has_movie_signal` の評価タイミング（どちらか一方でも True であれば差分チェックへ進む）が `movie_reference_note()` 内部フローに明記されており、境界値フローとも一致している

---

## 指摘事項

### A. 23_test_plan.md 作成前に修正した方がよい点

**なし**

---

### B. 23_test_plan.md 作成時に注意すべき点

**B-1. グループ内複数キーワードマッチ時の `version_keywords` 内容**

`22_flow.md` の `_matches_any()` 詳細に「グループ内で複数キーワードがマッチした場合、すべて `found` → `matched` に追加される」と正確に記述されている。しかし、既存テスト（`test_detects_subtitled_version` 等）はフラグの True/False のみを確認しており、`version_keywords` の具体的な内容を検証していない。

具体例:

```
SUBTITLED_KEYWORDS = ("字幕", "字幕版", "字幕スーパー")
ファイル名: "映画_サンプル 字幕版.ts"
  → "字幕"   in "映画_サンプル 字幕版.ts" → True（"字幕版" が "字幕" を含む）
  → "字幕版" in "映画_サンプル 字幕版.ts" → True
  → found = ["字幕", "字幕版"]
  → version_keywords = ("映画_", "字幕", "字幕版")  ← 2つ含まれる
```

`23_test_plan.md` で注意すべきこと:

- `version_keywords` の内容を確認するテストケースを含める
- グループ内で複数キーワードがマッチする場合（例: "字幕版" を含むファイル名に "字幕" と "字幕版" がともにマッチする）の `version_keywords` を検証する
- このシナリオは `22_flow.md` に正確な記述があるが、既存テストにはカバーされていない

---

### C. 共通プロンプトへの改善候補

**なし**

---

## 21_design.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| extract_movie_attributes() の8グループ処理順 | OK | MOVIE→SUBTITLED→DUBBED→BILINGUAL→LETTERBOX→UNCUT→CUT→WOWOW の順がフロー図・詳細フロー両方に記載されており、21_design.md と完全一致 |
| matched: list[str] = [] の初期化 | OK | ステップ [2] として独立して説明されており、8グループ共有の意図も明記されている |
| channel_hint 決定ロジック | OK | `"WOWOW" if is_wowow else None` がフロー図・詳細フロー・境界値フローの3箇所に記載されており、21_design.md と一致 |
| version_keywords 生成 | OK | `tuple(dict.fromkeys(matched))` がフロー図（★マーク付き）・詳細フロー・実装時の注意点の3箇所に記載されており、21_design.md と一致 |
| _matches_any() の破壊的変更 | OK | `extend` による破壊的変更が `_matches_any()` 詳細・実装時の注意点の両方に記載されており、21_design.md と一致 |
| movie_flags() の表示順 | OK | 8属性の固定順（is_movie→is_wowow）・属性→表示文字列対応テーブルが 21_design.md と完全一致 |
| movie_flags() の "/" 結合 | OK | `"/".join(flags)` と flags 空の場合 `""` が内部フローに明記されており、21_design.md と一致 |
| movie_flags() の channel_hint 重複回避 | OK | `not in flags` チェック・is_wowow=True 時の重複なし動作が 21_design.md と一致 |
| movie_reference_note() の返値決定ロジック（4段階） | OK | None check → has_movie_signal check → 4属性差分 → TEXT_DIFF_NOTE or "" の順序が 21_design.md と完全一致 |
| 境界値フロー | OK | キーワード一切マッチなし・ディレクトリパス・None 入力・is_letterbox 単独差分などが 21_design.md と矛盾していない |

---

## 26_design_review_result.md 指摘反映確認

| 指摘 | 判定 | コメント |
|---|---|---|
| B-1: 差分対象4属性の明示（is_subtitled・is_dubbed・is_bilingual・is_wowow） | OK | `movie_reference_note()` 内部フローの ✓/✗ テーブルで4属性が差分対象として明記されている |
| B-1: 差分対象外の属性の明示（is_letterbox・is_uncut・is_cut・is_movie） | OK | 同テーブルで4属性が ✗ 差分対象外として、各属性に説明付きで明記されている |
| B-1: is_letterbox 差分が返値に影響しないことの明記 | OK | 「is_letterbox の差分は返値に影響しない（意図的な設計として維持。既存テスト test_letterbox_alone_does_not_build_reference_note で確認済み）」と明記されている |
| B-1: is_uncut・is_cut・is_movie 差分も返値に影響しないことの明記 | OK | 「is_uncut・is_cut・is_movie の差分も返値に影響しない」と明記されている |

---

## version_keywords 順序保証確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| ファイル名内の出現位置ではないことの明記 | OK | フロー図ステップ [5] に「★ 順序はグループ処理順（ファイル名内の出現位置ではない）」、詳細フローのテーブルに「ファイル名内の出現位置には依存しない」として明記されている |
| _matches_any() 呼び出し順（グループ処理順）に従うことの明記 | OK | 「この呼び出し順が version_keywords の順序を決定する」と明記されており、グループ処理順の一覧とともに記載されている |
| グループ内ではキーワードタプルの宣言順に従うことの明記 | OK | 順序保証テーブルの「グループ内の順序: キーワードタプルの宣言順」として明記されている |
| dict.fromkeys(matched) による重複除去の明記 | OK | 順序保証テーブルと実装時の注意点の両方に記載されており、Python 3.7+ の挿入順保証も明記されている |
| マッチなしの場合は空タプル () になることの明記 | OK | 順序保証テーブルの「マッチなし: 空タプル () になる」として明記されている |
| 具体例の正確性 | OK | `"字幕版_映画_サンプル.ts"` の例で `version_keywords = ("映画_", "字幕版")` となる理由（MOVIE → SUBTITLED のグループ処理順で決まり、ファイル名内出現位置は関係しない）が正確に示されている |

---

## 既存 PoC との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 8キーワードグループの処理順 | OK | MOVIE→SUBTITLED→DUBBED→BILINGUAL→LETTERBOX→UNCUT→CUT→WOWOW の順が `movie_rules.py` と完全一致 |
| 定数の内容 | OK | 各グループの定数テーブルが `movie_rules.py` の定数（全8グループ・全キーワード）と完全一致 |
| _matches_any() のシグネチャ | OK | `(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool` が一致 |
| _matches_any() の内部フロー | OK | リスト内包表記で keyword in name を判定 → matched.extend(found) → bool(found) を返す流れが一致 |
| _matches_any() のマッチ方式 | OK | 部分文字列一致・大文字小文字区別あり・正規表現なしが明記されており `movie_rules.py` と一致 |
| channel_hint の決定 | OK | `"WOWOW" if is_wowow else None` が `movie_rules.py` と一致 |
| movie_flags() の属性確認順 | OK | 8属性の固定順（is_movie→is_subtitled→is_dubbed→is_bilingual→is_letterbox→is_uncut→is_cut→is_wowow）が `movie_rules.py` と完全一致 |
| movie_flags() の channel_hint チェック | OK | `attributes.channel_hint and attributes.channel_hint not in flags` の条件が正確に記述されている |
| movie_flags() の返値 | OK | `"/".join(flags)` が `movie_rules.py` と一致 |
| movie_reference_note() の None チェック | OK | `if left is None or right is None: return ""` が `movie_rules.py` と一致 |
| movie_reference_note() の has_movie_signal チェック | OK | `not (left.has_movie_signal or right.has_movie_signal)` が一致 |
| movie_reference_note() の4属性差分チェック | OK | is_subtitled・is_dubbed・is_bilingual・is_wowow の4属性が `movie_rules.py` の `if` 条件と完全一致 |
| TEXT_DIFF_NOTE の値 | OK | 「文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認」が `movie_rules.py` と完全一致 |

---

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| entrypoint のループ制御 | OK | 「entrypoint のループ構造・ファイル分類ロジックはこの feature の責務外。このフローは接続のみを示す」と明記されている |
| movie_flags() / movie_reference_note() 呼び出しタイミング | OK | 全体フロー・entrypoint との境界テーブル・後続 feature への接続の3箇所で「entrypoint / orchestration または 060_generate_report の責務（この feature の責務外）」と明記されている |
| 候補種別判定への不使用 | OK | 全体フローの注意・後続 feature への接続・対象外テーブルで一貫して「候補種別判定には使われない」が明記されている |
| 060_generate_report との統合判断 | OK | 「030_extract_movie_attributes と 060_generate_report の統合判断は未決（未決事項参照）」として確定されていない |
| 正規表現化・設定ファイル化・channel_hint 拡張 | OK | 対象外テーブルに「今回は対象外」として列挙されており、フロー本文に混入していない |
| is_cut / is_uncut 排他制御 | OK | 対象外テーブルに「今回は対象外」として明記されており、フローに排他制御フローは含まれていない |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `23_test_plan.md` では以下を前提とする
  - `movie_flags()` のテスト補強が必要（既存テストが `movie_flags` を一切テストしていない）。`22_flow.md` の「テスト補強が必要な点」に記載の4観点を含めること
  - `version_keywords` の内容を検証するテストケースを含めること。特に「グループ内で複数キーワードがマッチする場合（例: "字幕版" を含むファイル名に "字幕" と "字幕版" が両方マッチする）の version_keywords」を観点として追加する（B-1 参照）
  - `version_keywords` の順序がグループ処理順であることを確認するテストケースを含めること（ファイル名内で後方に現れるグループのキーワードが version_keywords では前に来ないことを検証する）
  - `movie_reference_note()` の差分対象は4属性のみ。`is_letterbox` 単独差分で `""` が返ることを既存テスト `test_letterbox_alone_does_not_build_reference_note` と合わせて確認する
  - `movie_reference_note()` で片方だけ `has_movie_signal=True` の場合の差分チェック動作も観点として含める
  - 単体テストは外部モックなし（ファイル名文字列を直接渡すだけでよい）
- 未決事項（060_generate_report 統合判断・is_cut/is_uncut 同時 True・has_movie_signal 定義・channel_hint WOWOW のみ）は解決せず維持する
- 候補種別判定には使わない前提を維持する
