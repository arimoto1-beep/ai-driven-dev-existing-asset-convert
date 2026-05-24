# 020_extract_metadata レビュー観点チェックリスト

> このファイルはレビュー観点の定義です。
> レビュー結果や指摘事項はこのファイルに書き込まず、実装後レビューでは別途レビュー結果ファイルに記録してください。

---

## 目的

`020_extract_metadata` の実装・テストコードが、仕様・設計・フロー・テスト計画と整合しているかを確認するためのチェックリストです。

実装担当者・レビュー担当者が以下を見落とさないようにします。

- `20_spec.md` の仕様を満たしているか
- `21_design.md` の設計通りになっているか
- `22_flow.md` の分岐順・処理順になっているか
- `23_test_plan.md` の観点をテストで確認できているか
- `25_review_result.md` / `26_design_review_result.md` / `27_flow_review_result.md` の指摘が反映済みか
- `020_extract_metadata` の責務境界を越えていないか

---

## 参照元

| ファイル | 用途 |
|---|---|
| `docs/recording_cleanup/features/020_extract_metadata/20_spec.md` | 仕様 |
| `docs/recording_cleanup/features/020_extract_metadata/21_design.md` | 設計 |
| `docs/recording_cleanup/features/020_extract_metadata/22_flow.md` | 呼び出しフロー |
| `docs/recording_cleanup/features/020_extract_metadata/23_test_plan.md` | テスト計画 |
| `docs/recording_cleanup/features/020_extract_metadata/25_review_result.md` | 仕様レビュー結果 |
| `docs/recording_cleanup/features/020_extract_metadata/26_design_review_result.md` | 設計レビュー結果 |
| `docs/recording_cleanup/features/020_extract_metadata/27_flow_review_result.md` | フローレビュー結果 |
| `original/recording_cleanup_poc/recording_cleanup/metadata.py` | 参照実装（読み取り専用） |
| `original/recording_cleanup_poc/tests/test_metadata.py` | 参照テスト（読み取り専用） |

---

## レビュー対象

| 対象 | パス |
|---|---|
| 実装ファイル | `src/recording_cleanup/metadata.py`（実装後） |
| テストファイル | `tests/recording_cleanup/test_metadata.py`（実装後） |

---

## チェックリスト

### 1. 仕様チェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| SP-01 | 関数シグネチャ | `probe_video(file_path, ffprobe_bin="ffprobe")` のシグネチャが守られている | 未確認 |
| SP-02 | VideoMetadata フィールド | `duration`・`width`・`height`・`video_codec`・`audio_codec`・`has_video_stream`・`has_audio_stream`・`error` の全8フィールドが定義されている | 未確認 |
| SP-03 | VideoMetadata frozen | `@dataclass(frozen=True)` が付与されている | 未確認 |
| SP-04 | VideoMetadata error デフォルト | `error: str \| None = None` がデフォルト値になっている（他フィールドはデフォルト値なし） | 未確認 |
| SP-05 | resolution プロパティ | `width` と `height` が両方 `None` でない場合に `"WxH"` 形式を返し、どちらかが `None` の場合は `"unknown"` を返す | 未確認 |
| SP-06 | エラー非伝播 | エラー時も例外を上位へ伝播させず `VideoMetadata(error=...)` を返す | 未確認 |
| SP-07 | stream なし非エラー | 映像ストリームなし・音声ストリームなしは `error=None` の正常状態として扱っている | 未確認 |
| SP-08 | duration なし非エラー | duration が取得できない場合は `duration=None`・`error=None` の正常状態として扱っている | 未確認 |
| SP-09 | ffprobe 使用 | ffprobe 以外の実装（ffmpeg 直接呼び出し等）に置き換えていない | 未確認 |

---

### 2. 設計チェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| DS-01 | ffprobe コマンドリスト | `[ffprobe_bin, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(file_path)]` と一致している | 未確認 |
| DS-02 | subprocess.run オプション | `capture_output=True`・`timeout=60`・`check=False` の3つがすべて設定されている | 未確認 |
| DS-03 | デコード関数 | `_process_output_to_text()` が `None → ""`・`bytes → UTF-8 errors="replace" デコード`・その他 → `str(value)` の変換を行っている | 未確認 |
| DS-04 | _parse_float 例外捕捉 | `_parse_float()` が `ValueError` と `TypeError` の両方を捕捉して `None` を返している | 未確認 |
| DS-05 | _parse_int 例外捕捉 | `_parse_int()` が `ValueError` と `TypeError` の両方を捕捉して `None` を返している | 未確認 |
| DS-06 | TimeoutExpired 捕捉順序 | `TimeoutExpired` の `except` 節が `(OSError, subprocess.SubprocessError)` の `except` 節より前に記載されている | 未確認 |
| DS-07 | OSError + SubprocessError 捕捉 | `except (OSError, subprocess.SubprocessError)` として両方をまとめて捕捉している（どちらか一方のみでない） | 未確認 |
| DS-08 | JSON パース例外捕捉 | `json.loads()` の失敗で `json.JSONDecodeError` と `TypeError` の両方を捕捉している | 未確認 |

---

### 3. フローチェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| FL-01 | デコードタイミング | `subprocess.run()` 完了後、`returncode` チェックより前に `stdout` と `stderr` を**同時に**デコードしている | 未確認 |
| FL-02 | returncode 異常エラー優先順位 | `returncode != 0` 時のエラーが `stderr_text → stdout_text → "ffprobe failed"` の優先順位で決まっている | 未確認 |
| FL-03 | stdout 空エラー優先順位 | stdout 空時のエラーが `stderr_text → "ffprobe failed: empty stdout"` の優先順位で決まっている | 未確認 |
| FL-04 | TimeoutExpired エラー優先順位 | `TimeoutExpired` 時のエラーが `_process_output_to_text(exc.stderr) → _process_output_to_text(exc.stdout) → str(exc)` の優先順位で決まっている | 未確認 |
| FL-05 | returncode / stdout チェックでデコード済み変数使用 | `returncode` チェック・stdout 空チェックでいずれも `stderr_text` / `stdout_text`（デコード済み）を使っている（`result.stderr` / `result.stdout` の生 bytes を使っていない） | 未確認 |
| FL-06 | stream 抽出 | video / audio stream の抽出で `codec_type` が一致する最初の1件を採用している | 未確認 |
| FL-07 | duration 取得優先順位 | duration を `format.duration → video_stream["duration"] → None` の優先順位で取得している | 未確認 |
| FL-08 | エラー分岐後の終了 | エラー分岐（5ケース）に入った後は処理を継続せず、エラー状態の `VideoMetadata` を返して終了している | 未確認 |

---

### 4. テストチェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| TS-01 | 実 ffprobe 不使用 | 実際の ffprobe コマンドを呼び出すテストが含まれていない | 未確認 |
| TS-02 | 実動画ファイル不使用 | 実動画ファイルをテストデータとして使用していない | 未確認 |
| TS-03 | subprocess.run モック | `unittest.mock.patch("recording_cleanup.metadata.subprocess.run")` でモックしている | 未確認 |
| TS-04 | 正常系全フィールド確認 | T-N01 相当: 正常 JSON から全8フィールドの値を確認している（`error=None` を含む）| 未確認 |
| TS-05 | resolution プロパティ | T-R01〜T-R04 相当: `"WxH"` と `"unknown"` の両パターンを確認している | 未確認 |
| TS-06 | stream なし非エラー | T-S03・T-S04・T-S07 相当: video なし・audio なし・stream なし（`streams=[]`）のいずれも `error=None` であることを確認している | 未確認 |
| TS-07 | duration なし非エラー | T-D03・T-D04 相当: duration が取得できない場合に `duration=None`・`error=None` であることを確認している | 未確認 |
| TS-08 | 複数 stream 先頭採用 | T-S05・T-S06 相当: video / audio stream が複数ある場合に最初の1件のみを採用していることを確認している | 未確認 |
| TS-09 | duration フォールバック | T-D02 相当: `format.duration` がない場合に video stream の duration にフォールバックすることを確認している | 未確認 |
| TS-10 | TimeoutExpired stderr フォールバック | T-E-TO01〜T-E-TO03 相当: stderr あり・stderr 空で stdout あり・両方空で str(exc) の3パターンを確認している | 未確認 |
| TS-11 | TimeoutExpired 例外非伝播 | T-E-TO04 相当: `TimeoutExpired` が発生しても `probe_video()` が正常終了することを確認している | 未確認 |
| TS-12 | OSError / SubprocessError | T-E-OS01・T-E-OS02 相当: `OSError` と `subprocess.SubprocessError` をそれぞれ個別に確認している | 未確認 |
| TS-13 | returncode 異常フォールバック | T-E-RC01〜T-E-RC04 相当: stderr あり・stderr 空で stdout あり・両方空（"ffprobe failed"）・strip の各パターンを確認している | 未確認 |
| TS-14 | stdout 空フォールバック | T-E-SE01・T-E-SE02 相当: stderr あり（"something" を返す）・stderr 空（"ffprobe failed: empty stdout"）の両パターンを確認している（T-E-SE01 は既存テストにない観点） | 未確認 |
| TS-15 | JSON パース失敗 | T-E-JP01〜T-E-JP02 相当: `json.JSONDecodeError`（invalid JSON）と `TypeError` の両パターンで `error` が `"ffprobe failed: invalid json:"` で始まることを確認している | 未確認 |
| TS-16 | エラー状態共通形 | T-E-RC05・T-E-SE04 等: エラー分岐の代表ケースで `duration=None`・`width=None`・`height=None`・`video_codec=None`・`audio_codec=None`・`has_video_stream=False`・`has_audio_stream=False` を確認している | 未確認 |
| TS-17 | _process_output_to_text: None | T-H-PT01 相当: `None` を渡すと `""` を返すことを確認している | 未確認 |
| TS-18 | _process_output_to_text: bytes | T-H-PT02 相当: bytes を渡すと UTF-8 文字列に変換されることを確認している | 未確認 |
| TS-19 | _process_output_to_text: 不正 bytes | T-H-PT04 相当: 不正 UTF-8 バイト列（`b"\xff\xfe"` 等）を渡しても例外が発生せず置換文字を含む文字列が返ることを確認している | 未確認 |
| TS-20 | _parse_float: None / 変換不可 | T-H-PF03・T-H-PF04 相当: `None` と `"N/A"` 等の変換不可値で `None` を返すことを確認している | 未確認 |
| TS-21 | _parse_int: None / 変換不可 | T-H-PI03・T-H-PI04 相当: `None` と `"N/A"` 等の変換不可値で `None` を返すことを確認している | 未確認 |
| TS-22 | ヘルパー関数 例外非伝播 | T-H-PF05・T-H-PI05 相当: `ValueError` / `TypeError` が `_parse_float()` / `_parse_int()` の外に伝播しないことを確認している | 未確認 |

---

### 5. 責務境界チェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| RB-01 | 設定ファイル読み込みなし | 設定ファイルの読み込み処理を `020_extract_metadata` の実装に含めていない（entrypoint の責務） | 未確認 |
| RB-02 | CLI 引数解析なし | CLI 引数の解析処理を含めていない（entrypoint の責務） | 未確認 |
| RB-03 | 複数ファイルループなし | 複数ファイルへのループ適用を含めていない（entrypoint / orchestration の責務） | 未確認 |
| RB-04 | REVIEW / SKIPPED 分類なし | REVIEW / SKIPPED / eligible の判定処理を含めていない（entrypoint / orchestration の責務） | 未確認 |
| RB-05 | HD フィルタなし | 高さによる HD フィルタリングを含めていない（entrypoint / orchestration の責務） | 未確認 |
| RB-06 | 映画属性抽出なし | 映画属性抽出（タイトル・年等）を含めていない（`030_extract_movie_attributes` の責務） | 未確認 |
| RB-07 | fingerprint 処理なし | ffmpeg フレーム抽出・fingerprint 生成・比較処理を含めていない（`040_build_fingerprint`・`050_compare_fingerprints` の責務） | 未確認 |
| RB-08 | レポート生成なし | レポート生成処理を含めていない（`060_generate_report` の責務） | 未確認 |
| RB-09 | _process_output_to_text common 化なし | `_process_output_to_text()` を `src/common/` 等に勝手に切り出していない（040_build_fingerprint 設計確定後に判断） | 未確認 |

---

### 6. 未決事項チェック

| ID | 観点 | チェック内容 | 判定 |
|---|---|---|---|
| PD-01 | timeout 設定ファイル化 | `timeout=60` をハードコードしたままにしており、設定ファイルで変更可能にする処理を追加していない | 未確認 |
| PD-02 | ffprobe_bin PATH 依存 | `ffprobe_bin` をデフォルト `"ffprobe"` のままにしており、設定必須化の処理を追加していない | 未確認 |
| PD-03 | ffprobe 存在確認 | ffprobe バイナリの事前存在確認処理を `020_extract_metadata` に追加していない（entrypoint で確認するかどうかは未決） | 未確認 |
| PD-04 | REVIEW / SKIPPED 分類詳細 | REVIEW / SKIPPED 分類の詳細ロジックを `020_extract_metadata` に追加していない（entrypoint 設計時に確定） | 未確認 |
| PD-05 | _process_output_to_text common 化 | `_process_output_to_text()` を `src/common/` 等に切り出していない（`040_build_fingerprint` 設計確定後に判断） | 未確認 |

---

## 重点レビュー項目

以下の項目は、仕様・設計・フローのレビュー工程で特に注意が必要と判定された観点です。実装・テストのレビューで重点的に確認してください。

### 1. stdout / stderr デコードタイミング（FL-01・FL-05）

`subprocess.run()` 完了直後・`returncode` チェックの**前**に、`stdout` と `stderr` を**同時に**デコードする必要があります。

デコードを `returncode` チェックの後に行うと、`returncode != 0` 時のエラーメッセージで `stderr_text` が空文字列になるため、正しいエラー優先順位が実現しません。

- 参照: `26_design_review_result.md` B-1・`22_flow.md` ステップ5（★）

### 2. TimeoutExpired の捕捉順序（DS-06）

`TimeoutExpired` は `subprocess.SubprocessError` のサブクラスです。`(OSError, subprocess.SubprocessError)` より**後**に `TimeoutExpired` を捕捉すると、タイムアウト時に `str(exc)` のみのエラーメッセージになり、`stderr → stdout → str(exc)` のフォールバック優先順位が失われます。

- 参照: `25_review_result.md` A-1・`21_design.md` 実装時の注意点

### 3. OSError + SubprocessError 両方の捕捉（DS-07）

ffprobe の起動失敗は `OSError` として、それ以外の subprocess 実行失敗は `subprocess.SubprocessError` として発生します。どちらか一方のみの捕捉では不十分です。`except (OSError, subprocess.SubprocessError)` として両方をまとめて捕捉してください。

- 参照: `25_review_result.md` A-1・`20_spec.md`

### 4. stdout 空かつ stderr ありのケース（TS-14）

`returncode=0`・`stdout=b""`・`stderr=b"something"` のケース（T-E-SE01）は、既存の参照テスト（`test_metadata.py`）には存在しない観点です。実装の `(stderr_text or "ffprobe failed: empty stdout").strip()` が正しく動作することを確認してください。

- 参照: `23_test_plan.md` T-E-SE01

### 5. エラー状態 VideoMetadata の共通形（TS-16）

エラー分岐後の `VideoMetadata` は `duration=None`・`width=None`・`height=None`・`video_codec=None`・`audio_codec=None`・`has_video_stream=False`・`has_audio_stream=False`・`error=<文字列>` の形であることを、各エラー系統の代表テストケースで確認してください。

- 参照: `23_test_plan.md` エラー状態 VideoMetadata の共通形

---

## レビュー時の注意

- `original/` 配下のファイルは読み取り専用の参照実装です。レビュー中に変更しないでください
- 未決事項（PD-01〜PD-05）は意図的に解決を保留しています。実装時に解決されていた場合はその理由を確認してください
- `_process_output_to_text()` の `src/common/` への切り出し（RB-09）は `040_build_fingerprint` の設計確定後に判断します。先行して共通化されていた場合はその判断経緯を確認してください
- `24_review_checklist.md` はレビュー観点の定義です。このファイルにレビュー結果や指摘事項を書き込まず、別途レビュー結果ファイルに記録してください
- T-E-JP02（`json.loads` での `TypeError` 発生方法）は実装時に具体的な方法を検討します。`unittest.mock.patch("json.loads", side_effect=TypeError(...))` による方法も選択肢の一つです

---

## 後続作業

1. `src/recording_cleanup/metadata.py` を実装する（`23_test_plan.md` 完成・人間レビュー後）
2. `tests/recording_cleanup/test_metadata.py` を実装する（`23_test_plan.md` に基づく）
3. このチェックリストに基づいて実装・テストをレビューする
4. レビュー結果を別途レビュー結果ファイルに記録する
5. `040_build_fingerprint` の設計確定後に `_process_output_to_text()` の common 化判断（PD-05）を行う
