# 020_extract_metadata テスト計画

## 目的

`VideoMetadata`・`probe_video()`・ヘルパー関数の単体テスト計画を整理する。

正常系・stream 抽出・duration 取得・5系統のエラーケース・ヘルパー関数を網羅し、`23_test_plan.md` 完成後に実装者がテストコードを書けるレベルの粒度にする。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/metadata.py`
- `original/recording_cleanup_poc/tests/test_metadata.py`
- `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
- `docs/recording_cleanup/features/020_extract_metadata/21_design.md`
- `docs/recording_cleanup/features/020_extract_metadata/22_flow.md`
- `docs/recording_cleanup/features/020_extract_metadata/27_flow_review_result.md`

---

## テスト対象

| 対象 | 種別 | 備考 |
|---|---|---|
| `VideoMetadata` | dataclass | フィールド値・`frozen=True`・`error` デフォルト値 |
| `VideoMetadata.resolution` | プロパティ | `"WxH"` / `"unknown"` の分岐 |
| `probe_video()` | 公開関数 | ffprobe 呼び出し・デコード・JSON パース・stream 抽出・VideoMetadata 生成 |
| `_process_output_to_text()` | ヘルパー | bytes / str / None / その他 の変換 |
| `_parse_float()` | ヘルパー | 数値変換・ValueError / TypeError フォールバック |
| `_parse_int()` | ヘルパー | 数値変換・ValueError / TypeError フォールバック |

---

## テスト対象外

| 対象外 | 理由 |
|---|---|
| 実際の ffprobe コマンド実行 | 単体テストでは subprocess.run をモックする方針 |
| 実動画ファイルの読み込み | テスト環境に依存するため |
| 設定ファイル読み込み | entrypoint の責務 |
| CLI 引数解析 | entrypoint の責務 |
| 複数ファイルへのループ適用 | entrypoint / orchestration の責務 |
| REVIEW / SKIPPED / eligible 分類 | entrypoint / orchestration の責務 |
| HD フィルタ | entrypoint / orchestration の責務 |
| 映画属性抽出 | `030_extract_movie_attributes` の責務 |
| ffmpeg フレーム抽出・fingerprint 生成・比較 | `040_build_fingerprint`・`050_compare_fingerprints` の責務 |
| レポート生成 | `060_generate_report` の責務 |
| timeout=60 の設定ファイル化 | 未決事項 |
| ffprobe_bin の設定必須化 | 未決事項 |
| ffprobe バイナリ存在確認 | 未決事項 |
| `_process_output_to_text()` の common 化 | 未決事項（共通化候補として記録済み） |

---

## テスト方針

- **テストフレームワーク**: pytest
- **モック**: `subprocess.run` を `unittest.mock.patch` でモックする。実際の ffprobe は呼び出さない
- **モック対象モジュールパス**: `recording_cleanup.metadata.subprocess.run`
- **stdout / stderr**: bytes で返すモックを基本とする（`CompletedProcess(["ffprobe"], 0, stdout=b"...", stderr=b"")`）
- **TimeoutExpired**: `mock_run.side_effect = subprocess.TimeoutExpired(...)` で発生させる
- **OSError / SubprocessError**: `mock_run.side_effect = OSError(...)` または `subprocess.SubprocessError(...)` で発生させる
- **JSON 文字列**: 最小構成のダミー JSON を bytes で渡す
- **実動画ファイル**: 不要
- **確認方針**:
  - エラー時は `VideoMetadata` の各フィールドが `None` / `False` になり、`error` が設定されることを確認
  - stream なし・duration なしは `error=None` の正常系として確認
  - `probe_video()` は例外を上位へ伝播させないことを `pytest.raises` 不使用で確認（関数呼び出しが正常終了すること）

---

## 既存テストとの対応

`original/recording_cleanup_poc/tests/test_metadata.py` の4テストケースと本テスト計画の対応:

| 既存テスト名 | 本テスト計画の ID | 備考 |
|---|---|---|
| `test_probe_video_decodes_bytes_stdout` | T-N01 | 正常系・bytes デコード・全フィールド確認 |
| `test_probe_video_handles_empty_stdout_as_error` | T-E-SE02 | stdout 空・stderr も空 → "ffprobe failed: empty stdout" |
| `test_probe_video_handles_invalid_json_as_error` | T-E-JP01 | invalid JSON → "ffprobe failed: invalid json: " で始まる |
| `test_probe_video_decodes_timeout_output_safely` | T-E-TO01 | タイムアウト時の UTF-8 bytes stderr デコード |

既存テストにない観点として以下を追加:
- TimeoutExpired のフォールバック（stderr 空 → stdout、両方空 → str(exc)）
- OSError / SubprocessError の各ケース
- returncode != 0 のエラー優先順位
- stdout 空かつ stderr あり のケース（T-E-SE01）
- stream なし・duration なしが error=None であること
- ヘルパー関数の単体テスト

---

## テストケース一覧

| ID | 観点 | 条件 | 期待結果 | 優先度 |
|---|---|---|---|---|
| T-N01 | 正常系: 全フィールド | 正常 JSON、bytes stdout、video+audio stream あり | 全フィールド正確、error=None | 高 |
| T-N02 | 正常系: stdout bytes → UTF-8 デコード | bytes stdout（ASCII 範囲） | 正常に VideoMetadata が返る | 高 |
| T-R01 | resolution: width/height あり | width=1920, height=1080 | `"1920x1080"` | 中 |
| T-R02 | resolution: width が None | width=None, height=1080 | `"unknown"` | 中 |
| T-R03 | resolution: height が None | width=1920, height=None | `"unknown"` | 中 |
| T-R04 | resolution: 両方 None | width=None, height=None | `"unknown"` | 中 |
| T-S01 | stream: video あり | codec_type=="video" のストリームあり | has_video_stream=True、width/height/video_codec 取得 | 高 |
| T-S02 | stream: audio あり | codec_type=="audio" のストリームあり | has_audio_stream=True、audio_codec 取得 | 高 |
| T-S03 | stream: video なし | streams に video なし | has_video_stream=False、映像系フィールド None、error=None | 高 |
| T-S04 | stream: audio なし | streams に audio なし | has_audio_stream=False、audio_codec=None、error=None | 高 |
| T-S05 | stream: 複数 video | video stream が2件以上 | 最初の1件のみ採用 | 中 |
| T-S06 | stream: 複数 audio | audio stream が2件以上 | 最初の1件のみ採用 | 中 |
| T-S07 | stream: video も audio もなし | streams=[] | has_video_stream=False, has_audio_stream=False, error=None | 高 |
| T-D01 | duration: format.duration あり | format.duration="123.5" | duration=123.5 | 高 |
| T-D02 | duration: format なし → video stream | format.duration なし、video_stream.duration="90.0" | duration=90.0 | 高 |
| T-D03 | duration: どちらもなし | format.duration なし、video stream なし | duration=None、error=None | 高 |
| T-D04 | duration: 変換不可 | format.duration="N/A" | duration=None、error=None | 中 |
| T-D05 | duration: video stream なし → format のみ | format.duration="60.0"、video stream なし | duration=60.0 | 中 |
| T-E-TO01 | TimeoutExpired: stderr あり | exc.stderr=b"タイムアウト"（UTF-8） | error="タイムアウト"（デコード済み）| 高 |
| T-E-TO02 | TimeoutExpired: stderr 空、stdout あり | exc.stderr=b"", exc.stdout=b"timeout msg" | error="timeout msg" | 高 |
| T-E-TO03 | TimeoutExpired: stderr/stdout 両方空 | exc.stderr=b"", exc.stdout=b"" | error=str(exc) | 高 |
| T-E-TO04 | TimeoutExpired: 例外非伝播 | TimeoutExpired が発生 | probe_video() が正常終了し VideoMetadata を返す | 高 |
| T-E-OS01 | OSError | OSError("not found") が発生 | error="not found"、例外非伝播 | 高 |
| T-E-OS02 | SubprocessError | subprocess.SubprocessError が発生 | error=str(exc)、例外非伝播 | 高 |
| T-E-RC01 | returncode != 0: stderr あり | returncode=1, stderr=b"error msg" | error="error msg" | 高 |
| T-E-RC02 | returncode != 0: stderr 空、stdout あり | returncode=1, stderr=b"", stdout=b"stdout msg" | error="stdout msg" | 中 |
| T-E-RC03 | returncode != 0: stderr/stdout 両方空 | returncode=1, stderr=b"", stdout=b"" | error="ffprobe failed" | 中 |
| T-E-RC04 | returncode != 0: strip | returncode=1, stderr=b"  msg  " | error="msg"（前後の空白除去） | 中 |
| T-E-RC05 | returncode != 0: フィールド確認 | returncode=1 | has_video_stream=False, duration=None 等の確認 | 高 |
| T-E-SE01 | stdout 空: stderr あり | returncode=0, stdout=b"", stderr=b"something" | error="something" | 高 |
| T-E-SE02 | stdout 空: stderr も空 | returncode=0, stdout=b"", stderr=b"" | error="ffprobe failed: empty stdout" | 高 |
| T-E-SE03 | stdout 空: strip | returncode=0, stdout=b"", stderr=b"  msg  " | error="msg"（前後の空白除去） | 中 |
| T-E-SE04 | stdout 空: フィールド確認 | returncode=0, stdout=b"" | has_video_stream=False, duration=None 等の確認 | 高 |
| T-E-JP01 | JSON パース失敗: invalid JSON | stdout=b"not json" | error が "ffprobe failed: invalid json:" で始まる | 高 |
| T-E-JP02 | JSON パース失敗: TypeError | json.loads に TypeError が発生するケース | error が "ffprobe failed: invalid json:" で始まる | 中 |
| T-E-JP03 | JSON パース失敗: 例外非伝播 | invalid JSON | probe_video() が正常終了し VideoMetadata を返す | 高 |
| T-H-PT01 | _process_output_to_text: None | value=None | `""` | 中 |
| T-H-PT02 | _process_output_to_text: bytes | value=b"hello" | `"hello"` | 高 |
| T-H-PT03 | _process_output_to_text: str | value="hello" | `"hello"` | 中 |
| T-H-PT04 | _process_output_to_text: 無効 bytes | value=b"\xff\xfe"（不正 UTF-8） | 例外なし、置換文字を含む文字列 | 高 |
| T-H-PT05 | _process_output_to_text: その他型 | value=42（int） | `"42"` | 低 |
| T-H-PF01 | _parse_float: 文字列 | value="123.5" | `123.5` | 中 |
| T-H-PF02 | _parse_float: 数値 | value=10 | `10.0` | 中 |
| T-H-PF03 | _parse_float: None | value=None | `None` | 高 |
| T-H-PF04 | _parse_float: 変換不可 | value="N/A" | `None` | 高 |
| T-H-PF05 | _parse_float: 例外非伝播 | value=None | ValueError / TypeError が上位に伝播しない | 高 |
| T-H-PI01 | _parse_int: 文字列 | value="1920" | `1920` | 中 |
| T-H-PI02 | _parse_int: 数値 | value=1920 | `1920` | 中 |
| T-H-PI03 | _parse_int: None | value=None | `None` | 高 |
| T-H-PI04 | _parse_int: 変換不可 | value="N/A" | `None` | 高 |
| T-H-PI05 | _parse_int: 例外非伝播 | value=None | ValueError / TypeError が上位に伝播しない | 高 |

---

## 重点確認項目

### 正常系

- **T-N01**: `test_probe_video_decodes_bytes_stdout`（既存テスト相当）の再現
  - bytes stdout を `_process_output_to_text()` で UTF-8 デコードして JSON パース
  - `duration=123.5`、`width=1920`、`height=1080`、`video_codec="h264"`、`audio_codec="aac"`、`has_video_stream=True`、`has_audio_stream=True`、`error=None` を確認
  - モック設定例:
    ```python
    payload = (
        b'{"format":{"duration":"123.5"},"streams":['
        b'{"codec_type":"video","width":1920,"height":1080,"codec_name":"h264"},'
        b'{"codec_type":"audio","codec_name":"aac"}]}'
    )
    mock_run.return_value = CompletedProcess(["ffprobe"], 0, stdout=payload, stderr=b"")
    ```

### stream 抽出

- **T-S03**: video stream なしは `error=None` であることを確認（`has_video_stream=False`・`error=None`）
- **T-S04**: audio stream なしは `error=None` であることを確認（`has_audio_stream=False`・`error=None`）
- **T-S07**: `streams=[]` の場合も `error=None` で両方 `False` になることを確認
- **T-S05**: 複数 video stream がある場合、最初の1件の codec_name / width / height が使われることを確認
  - 2件目の video stream の値が使われないこと
  - モック JSON 例:
    ```json
    {"format":{},"streams":[
      {"codec_type":"video","width":1920,"height":1080,"codec_name":"h264"},
      {"codec_type":"video","width":640,"height":480,"codec_name":"mpeg4"}
    ]}
    ```

### duration 取得

- **T-D02**: `format.duration` がない場合に video stream の `duration` にフォールバックすることを確認
  - `format` キーが空 `{}` または `duration` キーがない JSON を使う
- **T-D03**: どちらもない場合 `duration=None`・`error=None` を確認
- **T-D04**: `format.duration="N/A"` など変換不可の場合も `duration=None`・`error=None` を確認

### エラー状態 VideoMetadata

エラー分岐（TimeoutExpired・OSError・SubprocessError・returncode != 0・stdout 空・JSON パース失敗）では、以下をすべて確認する:

```python
assert metadata.duration is None
assert metadata.width is None
assert metadata.height is None
assert metadata.video_codec is None
assert metadata.audio_codec is None
assert metadata.has_video_stream is False
assert metadata.has_audio_stream is False
assert metadata.error is not None  # or specific value
```

各系統の代表ケース（T-E-TO04・T-E-RC05・T-E-SE04）でこの共通形を一括確認する。

### TimeoutExpired

- **T-E-TO01**: `test_probe_video_decodes_timeout_output_safely`（既存テスト相当）の再現
  - `exc.stderr` に UTF-8 bytes（例: `b"\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\xa0\xe3\x82\xa6\xe3\x83\x88"` = "タイムアウト"）
  - `metadata.error == "タイムアウト"` を確認
  - モック設定例:
    ```python
    mock_run.side_effect = TimeoutExpired(
        cmd=["ffprobe"], timeout=60,
        output=b"",
        stderr=b"\xe3\x82\xbf\xe3\x82\xa4\xe3\x83\xa0\xe3\x82\xa6\xe3\x83\x88",
    )
    ```
- **T-E-TO02**: `exc.stderr=b""`, `exc.stdout=b"timeout stdout"` → `error == "timeout stdout"`
- **T-E-TO03**: `exc.stderr=b""`, `exc.stdout=b""` → `error == str(exc)` を確認
  - `str(TimeoutExpired(["ffprobe"], 60))` の形式を確認しておく
- **T-E-TO04**: `probe_video()` の呼び出しが例外を発生させないこと（`with pytest.raises` で囲わずに呼び出せること）

### OSError / SubprocessError

- **T-E-OS01**: `mock_run.side_effect = OSError("ffprobe not found")` → `metadata.error == "ffprobe not found"`
- **T-E-OS02**: `mock_run.side_effect = subprocess.SubprocessError("subprocess error")` → `metadata.error == "subprocess error"`
  - `TimeoutExpired` とは別の `SubprocessError` として確認する
- **T-E-OS01/02** 両方で例外が上位へ伝播しないことを確認

### returncode 異常

- **T-E-RC01**: `returncode=1, stderr=b"error from stderr"` → `metadata.error == "error from stderr"`
- **T-E-RC02**: `returncode=1, stderr=b"", stdout=b"error from stdout"` → `metadata.error == "error from stdout"`
- **T-E-RC03**: `returncode=1, stderr=b"", stdout=b""` → `metadata.error == "ffprobe failed"`
- **T-E-RC04**: `returncode=1, stderr=b"  err  "` → `metadata.error == "err"`（strip 確認）
- **T-E-RC05**: returncode != 0 のエラー状態 VideoMetadata の共通形を確認

### stdout 空

- **T-E-SE01**: `returncode=0, stdout=b"", stderr=b"something"` → `metadata.error == "something"`
  - この観点は既存テストに存在しない（既存テストは `stderr=b""` のみ）
  - 実装の `(stderr or "ffprobe failed: empty stdout").strip()` の動作確認として重要
- **T-E-SE02**: `returncode=0, stdout=b"", stderr=b""` → `metadata.error == "ffprobe failed: empty stdout"`
  - `test_probe_video_handles_empty_stdout_as_error`（既存テスト相当）
- **T-E-SE04**: stdout 空のエラー状態 VideoMetadata の共通形を確認

### JSON パース失敗

- **T-E-JP01**: `stdout=b"not json"` → `metadata.error.startswith("ffprobe failed: invalid json:")` を確認
  - `test_probe_video_handles_invalid_json_as_error`（既存テスト相当）
- **T-E-JP02**: `json.loads` に `TypeError` が発生するケース
  - 実装で `stdout_text` が `None` になる経路は通常起こらないが、`except (json.JSONDecodeError, TypeError)` が `TypeError` を捕捉することを確認できる最小ケースを検討する
  - `unittest.mock.patch("json.loads", side_effect=TypeError("type error"))` で発生させてもよい

### ヘルパー関数

**_process_output_to_text():**

- **T-H-PT04**: デコード不能バイト列の扱いが最重要
  - `b"\xff\xfe"` など不正 UTF-8 を渡しても例外が発生せず、置換文字 (`�`) を含む文字列が返ることを確認
  - `errors="replace"` の動作確認として位置づける

**_parse_float() / _parse_int():**

- **T-H-PF03 / T-H-PI03**: `None` が渡された場合に `None` を返すことを確認
  - ffprobe JSON のフィールドが欠落した場合の対応として重要
- **T-H-PF04 / T-H-PI04**: `"N/A"` などの変換不可文字列で `None` を返すことを確認

---

## テストデータ方針

### 正常系の最小 JSON ペイロード

```json
{
  "format": {"duration": "123.5"},
  "streams": [
    {"codec_type": "video", "width": 1920, "height": 1080, "codec_name": "h264"},
    {"codec_type": "audio", "codec_name": "aac"}
  ]
}
```

bytes に変換: `json.dumps(...).encode("utf-8")`

### stream パターン別 JSON

| パターン | streams の内容 |
|---|---|
| video のみ | `[{"codec_type": "video", "width": 1920, "height": 1080, "codec_name": "h264"}]` |
| audio のみ | `[{"codec_type": "audio", "codec_name": "aac"}]` |
| stream なし | `[]` |
| video 2件 | `[{"codec_type":"video","codec_name":"h264"},{"codec_type":"video","codec_name":"mpeg4"}]` |

### duration パターン別 JSON

| パターン | JSON の内容 |
|---|---|
| format.duration あり | `{"format": {"duration": "123.5"}, "streams": [...]}` |
| format.duration なし、video stream duration あり | `{"format": {}, "streams": [{"codec_type": "video", "duration": "90.0", ...}]}` |
| どちらもなし | `{"format": {}, "streams": []}` |
| 変換不可 | `{"format": {"duration": "N/A"}, "streams": []}` |

### TimeoutExpired のモック設定

```python
from subprocess import TimeoutExpired
mock_run.side_effect = TimeoutExpired(
    cmd=["ffprobe"], timeout=60,
    output=<stdout_bytes>,
    stderr=<stderr_bytes>,
)
```

- `TimeoutExpired` の `output` キーワード引数が `exc.stdout` に対応する

### OSError / SubprocessError のモック設定

```python
import subprocess
mock_run.side_effect = OSError("No such file or directory: 'ffprobe'")
mock_run.side_effect = subprocess.SubprocessError("process error")
```

### returncode != 0 / stdout 空のモック設定

```python
from subprocess import CompletedProcess
# returncode != 0
mock_run.return_value = CompletedProcess(["ffprobe"], 1, stdout=b"", stderr=b"error msg")
# stdout 空 (returncode=0)
mock_run.return_value = CompletedProcess(["ffprobe"], 0, stdout=b"", stderr=b"something")
```

---

## テスト対象外（再掲）

- 実際の ffprobe コマンド実行（環境依存のため単体テスト対象外）
- 実動画ファイルの読み込み
- timeout=60 の設定ファイル化
- ffprobe_bin の設定必須化
- ffprobe バイナリ存在確認

---

## レビュー観点

- 仕様の必須要件（エラー非伝播・error フィールド設定・stream なし非エラー）を確認できること
- 正常系だけに偏っておらず、5系統のエラーケースが含まれること
- TimeoutExpired の stderr → stdout → str(exc) フォールバックが確認できること
- stdout 空の stderr フォールバック（T-E-SE01）が既存テストになかったケースとして含まれること
- ヘルパー関数の ValueError / TypeError フォールバックが確認できること
- 実際の ffprobe を必要としないこと
- 単体試験の範囲に収まっていること

---

## 未決事項

| 項目 | 内容 |
|---|---|
| timeout=60 の設定ファイル化 | テスト計画に影響しない（ハードコードのまま確認） |
| `ffprobe_bin` のデフォルト値の扱い | テストでは `probe_video("dummy.mp4")` のデフォルト呼び出しで確認できる |
| ffprobe バイナリの存在確認 | entrypoint 設計時に確定。このテスト計画の対象外 |
| REVIEW / SKIPPED / eligible 分類の詳細 | entrypoint 設計時に確定。このテスト計画の対象外 |
| `_process_output_to_text()` の common 化 | `040_build_fingerprint` の設計確定後に判断。テストファイルの配置に影響する可能性がある |
| T-E-JP02 の実現方法 | `json.loads` で `TypeError` が発生するケースの具体的なモック方法は実装時に確認する |

---

## 後続作業

1. この `23_test_plan.md` を人間がレビューする
2. 必要に応じて `23_test_plan.md` を修正する
3. `24_review_checklist.md` を作成する
4. テストコードを `tests/recording_cleanup/test_metadata.py` に実装する（`23_test_plan.md` 完成・人間レビュー後）

---

## 補足

- `TimeoutExpired` のコンストラクタ引数 `output` は `exc.stdout` に対応する（`exc.stderr` は `stderr` キーワード引数）
- 既存テスト（`test_metadata.py`）の4ケースはすべて `unittest.mock.patch` を使っており、本テスト計画のモック方針と整合する
- `VideoMetadata` は `frozen=True` のため、テストコードでフィールドを直接生成する場合はすべての必須引数を渡す必要がある
