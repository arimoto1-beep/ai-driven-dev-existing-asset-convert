# 020_extract_metadata 呼び出しフローレビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/020_extract_metadata/22_flow.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
  - `docs/recording_cleanup/features/020_extract_metadata/21_design.md`
  - `docs/recording_cleanup/features/020_extract_metadata/26_design_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/metadata.py`
  - `original/recording_cleanup_poc/tests/test_metadata.py`

---

## 総合判定

**GO**

`metadata.py` との整合・26_design_review_result.md の B-1・C-1 反映・責務境界・未決事項の維持がすべて正確で、`23_test_plan.md` 作成へ進める水準にある。C 指摘が1点あるが（詳細フローのステップ番号の重複）、内容の正確性には影響しない。

---

## 良い点

- 全体フローと詳細フローの2段構成になっており、概略から詳細へ段階的に追える構造になっている
- B-1 を「### 5. stdout / stderr 同時デコード ★」として独立ステップに配置し、全体フロー図でも `[5]` を `[2]` 配下ではなく `[6]` 以降と同レベルに置くことで「returncode チェックの前」であることを視覚的に明示している
- `TimeoutExpired` の捕捉順序について、なぜ先に捕捉しなければならないか（サブクラス関係）と、誤った順序で書いた場合に何が壊れるかを Step 3 と実装時の注意点の両方に記載している
- エラー状態 `VideoMetadata` の共通形を「分岐・例外フロー」に一元化し、各ステップは「→ エラー状態の VideoMetadata を返して終了」と簡潔に書くことで重複を避けている
- 「非エラー状態（error=None で返す）」テーブルで stream なし・duration なしがエラーでないことを明示しており、23_test_plan.md でテストケースの分類ミスを防ぐ構成になっている
- `_process_output_to_text()` のヘルパーフローで C-1（`str(value)` による型変換）を正確に補足しており、テスト設計時の混乱を防いでいる
- 「各分岐の error 決め方まとめ」テーブルで5ケース全ての優先順位が一覧できる構成になっている

---

## 指摘事項

### A. 23_test_plan.md 作成前に修正した方がよい点

なし。

---

### B. 23_test_plan.md 作成時に注意すべき点

なし。

---

### C. 表現上の軽微な改善候補

**C-1. 詳細フローのステップ番号が重複している**

22_flow.md の詳細フロー（行 274 と 293）:

```
### 11. duration 取得
...
### 11. VideoMetadata 生成
```

「VideoMetadata 生成」は全体フロー図で `[12]` と番号付けされているが、詳細フローでは `### 11.` になっている。ステップ番号が重複しているため、読者が全体フロー図と詳細フローを対照したときに混乱する可能性がある。

「VideoMetadata 生成」は `### 12. VideoMetadata 生成` とすべきだった。

内容の正確性には影響しない。

---

## 20_spec.md / 21_design.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 目的・入力・出力 | OK | `probe_video(file_path, ffprobe_bin)` の入力・`VideoMetadata` 返却方針が 20_spec.md と一致 |
| エラー非伝播 | OK | 「probe_video() は例外を発生させない」が補足と実装時の注意点に記載されている |
| エラー状態 VideoMetadata | OK | 「分岐・例外フロー」に共通形が明記されており、21_design.md のエラー状態定義と一致 |
| entrypoint 境界 | OK | entrypoint との境界テーブル・対象外テーブルが 20_spec.md・21_design.md の方針と一致 |
| 後続 feature 接続 | OK | 040_build_fingerprint の VideoMetadata 利用内容を「040_build_fingerprint の設計で確認する」として先取りしていない |
| 未決事項 | OK | timeout 設定化・ffprobe_bin PATH 依存・ffprobe 存在確認・REVIEW 分類詳細・common 化の5項目が維持されている |

---

## 26_design_review_result.md 指摘反映確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| stdout/stderr 同時デコード | OK | Step 5 を「★ stdout / stderr を同時にデコードする（returncode チェックの前）」として全体フロー図・詳細フローの両方に独立ステップとして配置されている |
| returncode 前デコード | OK | Step 5 の説明に「このステップは returncode チェック（ステップ6）より前に行う」と明記されている |
| デコード済み変数使用 | OK | Step 6・Step 7 でいずれも `stderr_text` / `stdout_text`（デコード済み変数）を使う流れになっている |
| _process_output_to_text C-1 反映 | OK | ヘルパーフローに「その他 → str(value)（str 型の場合は str(str_value) == str_value と同等。int 等の想定外の型も文字列化される）」と補足されている |

---

## metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| ffprobe command | OK | コマンドリスト（-v error -print_format json -show_format -show_streams str(file_path)）が完全一致 |
| subprocess.run options | OK | `capture_output=True`・`timeout=60`・`check=False` が一致 |
| TimeoutExpired | OK | `exc.stderr → exc.stdout → str(exc)` の優先順位・`except` 節の順序・サブクラス関係の説明が一致 |
| OSError / SubprocessError | OK | `except (OSError, subprocess.SubprocessError)` で `str(exc)` を使う流れが一致 |
| stdout/stderr decode | OK | `subprocess.run()` 完了直後・returncode チェック前に両方デコードする流れが一致 |
| returncode != 0 | OK | `(stderr_text or stdout_text or "ffprobe failed").strip()` の優先順位が一致 |
| stdout empty | OK | `(stderr_text or "ffprobe failed: empty stdout").strip()` の優先順位が一致 |
| JSON parse error | OK | `(json.JSONDecodeError, TypeError)` 捕捉と `f"ffprobe failed: invalid json: {exc}"` 形式が一致 |
| stream extraction | OK | `next((s for s in streams if s.get("codec_type") == "video"), None)` パターンが一致。最初の1件採用も明記 |
| duration extraction | OK | `format.duration` → `video_stream["duration"]` → `None` の優先順位が一致 |

---

## test_metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| bytes stdout decode | OK | Step 5 で `_process_output_to_text(result.stdout)` による bytes → str 変換が示されている。`test_probe_video_decodes_bytes_stdout` の観点をカバー |
| empty stdout | OK | Step 7 で `not stdout_text` の分岐と error 優先順位が示されている。`test_probe_video_handles_empty_stdout_as_error` の観点をカバー |
| invalid json | OK | Steps 8-9 で `json.JSONDecodeError`・`TypeError` 捕捉と error 形式が示されている。`test_probe_video_handles_invalid_json_as_error` の観点をカバー |
| timeout output decode | OK | Step 3 で `_process_output_to_text(exc.stderr)` を最初に試みる流れが示されている。`test_probe_video_decodes_timeout_output_safely` の観点をカバー |
| subprocess.run mock | OK | 補足に「単体テストでは subprocess.run をモックする方針」が記載されており、モック前提と矛盾しない |

---

## 責務境界・未決事項確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 設定ファイル読み込み | OK | entrypoint の責務として対象外テーブルと entrypoint との境界テーブルに記載されている |
| CLI 引数解析 | OK | entrypoint の責務として対象外テーブルに記載されている |
| 複数ファイルループ | OK | entrypoint / orchestration の責務として記載されている |
| REVIEW / SKIPPED 分類 | OK | entrypoint / orchestration の責務として「この feature の責務外」と注意書きで明記されている |
| HD フィルタ | OK | entrypoint / orchestration の責務として記載されている |
| common 化 | OK | 「_process_output_to_text() の common 化実施 → 今回は対象外（共通化候補として記録済み）」と対象外テーブルに記載されている |
| timeout 設定化 | OK | 未決事項テーブルに「設定ファイルで変更可能にするかどうかは未決」として維持されている |
| ffprobe_bin / PATH 依存 | OK | 未決事項テーブルに「設定必須とするかどうかは entrypoint 設計時に確認する」として維持されている |
| ffprobe 存在確認 | OK | 未決事項テーブルに「entrypoint で事前チェックするかどうかは未決」として維持されている |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- 23_test_plan.md では `subprocess.run` のモック方針（`human_decisions.md` 参照）を前提にする
- テストケースの分類は以下の5つのエラー分岐を対象とする
  - TimeoutExpired（stderr あり / stderr なし で error の内容が変わる点を観点に含める）
  - OSError / SubprocessError
  - returncode != 0（stderr あり / なし / stdout あり / なし の組み合わせ）
  - stdout 空（stderr あり / なし を分けて検討する）
  - JSON パース失敗（invalid json / None が渡る場合）
- stream なし・duration なしはエラーではないことを正常系テストケースに含める
- 既存の4テストケース（test_metadata.py）との対応を意識してテスト観点を整理する
- 未決事項（timeout 設定化・ffprobe_bin の扱い・ffprobe 存在確認・REVIEW 分類詳細）と common 化候補は解決せず維持する
- C-1 のステップ番号重複（「### 11. VideoMetadata 生成」は「### 12.」が正しい）は 22_flow.md の修正判断を人間に委ねる
