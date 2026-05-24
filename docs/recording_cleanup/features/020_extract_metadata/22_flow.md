# 020_extract_metadata 呼び出しフロー

## 目的

`probe_video()` の呼び出し経路と内部処理フローを整理する。

特に以下を明確にする。

- entrypoint から `probe_video()` がどう呼ばれるか
- `subprocess.run()` 完了後に stdout / stderr を **同時にデコードする** タイミング
- `TimeoutExpired` を `(OSError, subprocess.SubprocessError)` より先に捕捉しなければならない理由
- 各エラーケースのエラーメッセージ優先順位
- stream 抽出・duration 取得のフォールバック順

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/metadata.py`
- `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
- `docs/recording_cleanup/features/020_extract_metadata/21_design.md`
- `docs/recording_cleanup/features/020_extract_metadata/26_design_review_result.md`（B-1 反映）

---

## 全体フロー

### entrypoint からの呼び出し

```text
entrypoint
│
├─ 設定ファイルから tools.ffprobe_path を読み込む
│   └─ ffprobe_bin として保持する
│
├─ 010_scan_files が返した VideoFile リストをループする
│   │
│   └─ probe_video(file_path=video_file.file_path, ffprobe_bin=ffprobe_bin)
│                                  ↓
│                          VideoMetadata を受け取る
│
└─ metadata を評価して分類する（この feature の責務外）
    ├─ metadata.error がある → REVIEW 候補
    ├─ has_video_stream=False → REVIEW 候補
    ├─ duration=None → REVIEW 候補
    ├─ height < min_height → SKIPPED
    └─ それ以外 → eligible（比較対象）
```

**注意:** entrypoint の詳細設計（ループ構造・REVIEW / SKIPPED 判定ロジック）はこの feature の責務外。このフローは接続のみを示す。

---

### probe_video 内部フロー

```text
probe_video(file_path, ffprobe_bin="ffprobe")
│
├─ [1] ffprobe コマンドを組み立てる
│
├─ [2] subprocess.run(command, capture_output=True, timeout=60, check=False) を呼び出す
│   │
│   ├─ [3] TimeoutExpired が発生した場合
│   │       ↓
│   │   error = _process_output_to_text(exc.stderr)
│   │           or _process_output_to_text(exc.stdout)
│   │           or str(exc)
│   │       ↓
│   │   return VideoMetadata(error=error) ← エラー状態
│   │
│   └─ [4] OSError / subprocess.SubprocessError が発生した場合
│               ↓
│           error = str(exc)
│               ↓
│           return VideoMetadata(error=error) ← エラー状態
│
├─ [5] ★ stdout / stderr を同時にデコードする（returncode チェックの前）
│       stdout_text = _process_output_to_text(result.stdout)
│       stderr_text = _process_output_to_text(result.stderr)
│
├─ [6] returncode != 0 を判定する
│   │   error = (stderr_text or stdout_text or "ffprobe failed").strip()
│   └─ NG → return VideoMetadata(error=error) ← エラー状態
│
├─ [7] stdout が空か判定する
│   │   error = (stderr_text or "ffprobe failed: empty stdout").strip()
│   └─ 空 → return VideoMetadata(error=error) ← エラー状態
│
├─ [8] stdout_text を json.loads() でパースする
│   └─ [9] JSONDecodeError / TypeError が発生した場合
│               ↓
│           error = f"ffprobe failed: invalid json: {exc}"
│               ↓
│           return VideoMetadata(error=error) ← エラー状態
│
├─ [10] streams から video_stream / audio_stream を抽出する
│
├─ [11] duration を取得する
│
└─ [12] VideoMetadata(error=None) を生成して返す ← 正常状態
```

---

## 詳細フロー

### 1. ffprobe コマンド構築

```python
command = [
    ffprobe_bin,
    "-v", "error",
    "-print_format", "json",
    "-show_format",
    "-show_streams",
    str(file_path),   # str | Path を str に変換
]
```

### 2. subprocess.run 呼び出し

```python
result = subprocess.run(command, capture_output=True, timeout=60, check=False)
```

| オプション | 設定値 | 意味 |
|---|---|---|
| `capture_output` | `True` | stdout / stderr を bytes で受け取る |
| `timeout` | `60` | 60秒でタイムアウト（ハードコード。設定ファイル化は未決） |
| `check` | `False` | returncode != 0 でも例外を発生させない |

---

### 3. TimeoutExpired 分岐

`subprocess.TimeoutExpired` が発生した場合:

```text
error の決め方（優先順位順）:
  1. _process_output_to_text(exc.stderr)   ← 非空なら使う
  2. _process_output_to_text(exc.stdout)   ← stderr が空なら
  3. str(exc)                              ← 両方空なら
```

`exc.stderr` / `exc.stdout` はタイムアウト時点での bytes 出力。`_process_output_to_text()` が UTF-8 デコードを行う。

→ エラー状態の `VideoMetadata` を返して終了。

**捕捉順の注意（B-1 関連）:**

`TimeoutExpired` は `subprocess.SubprocessError` のサブクラスである。
`except (OSError, subprocess.SubprocessError)` を先に書いた場合、`TimeoutExpired` はそちらに捕捉されて `str(exc)` だけになり、`stderr → stdout → str(exc)` のフォールバックロジックに到達しない。
**必ず `TimeoutExpired` の `except` 節を先に記述する。**

```python
# 正しい捕捉順
except subprocess.TimeoutExpired as exc:   # ← 先
    ...
except (OSError, subprocess.SubprocessError) as exc:  # ← 後
    ...
```

---

### 4. OSError / SubprocessError 分岐

`OSError` または `subprocess.SubprocessError`（TimeoutExpired 以外）が発生した場合:

```text
error = str(exc)
```

→ エラー状態の `VideoMetadata` を返して終了。

---

### 5. stdout / stderr 同時デコード ★

`subprocess.run()` が正常に戻った直後、**どのチェックよりも先に** stdout と stderr の両方をデコードする。

```python
stdout_text = _process_output_to_text(result.stdout)  # bytes → str
stderr_text = _process_output_to_text(result.stderr)  # bytes → str
```

**このステップは returncode チェック（ステップ6）より前に行う。**

ステップ 6（returncode チェック）とステップ 7（stdout 空チェック）はどちらも `stderr_text` を error メッセージのフォールバックとして使う。そのため、stderr のデコードはこのタイミングで完了していなければならない。

---

### 6. returncode 判定

```python
if result.returncode != 0:
    message = (stderr_text or stdout_text or "ffprobe failed").strip()
    return VideoMetadata(..., error=message)
```

```text
error の決め方（優先順位順）:
  1. stderr_text   ← 非空なら使う
  2. stdout_text   ← stderr が空なら
  3. "ffprobe failed"  ← 両方空なら
```

→ エラー状態の `VideoMetadata` を返して終了。

---

### 7. stdout 空判定

```python
if not stdout_text:
    message = (stderr_text or "ffprobe failed: empty stdout").strip()
    return VideoMetadata(..., error=message)
```

```text
error の決め方（優先順位順）:
  1. stderr_text               ← 非空なら使う
  2. "ffprobe failed: empty stdout"  ← stderr も空なら
```

終了コード 0 でも stdout が空の場合はエラー扱い。

→ エラー状態の `VideoMetadata` を返して終了。

---

### 8. JSON パース

```python
payload = json.loads(stdout_text)
```

`json.JSONDecodeError` または `TypeError` をキャッチする（ステップ9）。

---

### 9. JSON パース失敗分岐

```python
except (json.JSONDecodeError, TypeError) as exc:
    error = f"ffprobe failed: invalid json: {exc}"
    return VideoMetadata(..., error=error)
```

`TypeError` を捕捉する理由: `json.loads()` に `None` が渡された場合に発生する。

→ エラー状態の `VideoMetadata` を返して終了。

---

### 10. stream 抽出

```python
streams = payload.get("streams", [])
video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
```

| 結果 | 扱い |
|---|---|
| `video_stream` が見つかった | `has_video_stream=True`、width / height / codec を取得 |
| `video_stream` が `None` | `has_video_stream=False`、映像系フィールドはすべて `None` |
| `audio_stream` が見つかった | `has_audio_stream=True`、audio_codec を取得 |
| `audio_stream` が `None` | `has_audio_stream=False`、`audio_codec=None` |

**ストリームなしはエラーではない。** `error=None` のまま処理を続行する。

複数の映像ストリームや音声ストリームが存在する場合も、`next()` で最初の1件のみを採用する。

---

### 11. duration 取得

```python
duration = _parse_float(payload.get("format", {}).get("duration"))
if duration is None and video_stream is not None:
    duration = _parse_float(video_stream.get("duration"))
```

```text
duration の決め方（優先順位順）:
  1. payload["format"]["duration"]  ← _parse_float で float 変換
  2. video_stream["duration"]       ← format.duration が取得できなかった場合
  3. None                           ← どちらも取得できない場合
```

**`duration=None` はエラーではない。** `error=None` のまま処理を続行する。

---

### 12. VideoMetadata 生成

すべてのエラー分岐を抜けた正常系:

```python
return VideoMetadata(
    duration=duration,
    width=_parse_int(video_stream.get("width")) if video_stream else None,
    height=_parse_int(video_stream.get("height")) if video_stream else None,
    video_codec=video_stream.get("codec_name") if video_stream else None,
    audio_codec=audio_stream.get("codec_name") if audio_stream else None,
    has_video_stream=video_stream is not None,
    has_audio_stream=audio_stream is not None,
    error=None,
)
```

---

## ヘルパーフロー

### _process_output_to_text(value)

```text
value が None     → "" を返す
value が bytes    → value.decode("utf-8", errors="replace") を返す
                    （デコード失敗で例外を発生させない）
value がその他    → str(value) を返す
                    （str 型の場合は str(str_value) == str_value と同等。
                     int 等の想定外の型も文字列化される）
```

**用途:**
- `subprocess.run()` が返す `result.stdout` / `result.stderr`（bytes）のデコード
- `TimeoutExpired` が持つ `exc.stderr` / `exc.stdout`（bytes または None）のデコード

### _parse_float(value)

```text
float(value) が成功 → float を返す
ValueError の場合   → None を返す（例: 文字列 "N/A"）
TypeError の場合    → None を返す（例: value が None）
```

**数値変換失敗はエラー状態の `VideoMetadata` にしない。** duration / width / height が `None` になるだけ。

### _parse_int(value)

```text
int(value) が成功 → int を返す
ValueError の場合 → None を返す
TypeError の場合  → None を返す（例: value が None）
```

---

## 分岐・例外フロー

### エラー状態の VideoMetadata 共通形

エラー分岐（ステップ3・4・6・7・9）では以下を返す。

```python
VideoMetadata(
    duration=None,
    width=None,
    height=None,
    video_codec=None,
    audio_codec=None,
    has_video_stream=False,
    has_audio_stream=False,
    error=<message>,
)
```

### 各分岐の error 決め方まとめ

| 分岐 | error の決め方 |
|---|---|
| TimeoutExpired | `_process_output_to_text(exc.stderr) or _process_output_to_text(exc.stdout) or str(exc)` |
| OSError / SubprocessError | `str(exc)` |
| returncode != 0 | `(stderr_text or stdout_text or "ffprobe failed").strip()` |
| stdout 空 | `(stderr_text or "ffprobe failed: empty stdout").strip()` |
| JSON パース失敗 | `f"ffprobe failed: invalid json: {exc}"` |

### 非エラー状態（error=None で返す）

| 状況 | 結果 |
|---|---|
| video stream なし | `has_video_stream=False`、映像系フィールド `None`、`error=None` |
| audio stream なし | `has_audio_stream=False`、`audio_codec=None`、`error=None` |
| duration 取得不可 | `duration=None`、`error=None` |

---

## 責務の分担

| 関数名 | 責務 |
|---|---|
| `probe_video()` | ffprobe 呼び出し・デコード・JSON パース・stream 抽出・`VideoMetadata` 生成 |
| `_process_output_to_text()` | bytes / str / None → str 変換（UTF-8 デコード） |
| `_parse_float()` | 任意の値 → float または None |
| `_parse_int()` | 任意の値 → int または None |
| entrypoint / orchestration | ループ制御・REVIEW / SKIPPED / eligible 分類・HD フィルタ・設定読み込み |

---

## entrypoint との境界

| 処理 | 担当 |
|---|---|
| 設定ファイルから `tools.ffprobe_path` を読み込む | entrypoint |
| `probe_video()` を複数ファイルに対してループ呼び出しする | entrypoint / orchestration |
| `metadata.error` による REVIEW 判定 | entrypoint / orchestration |
| `metadata.height` による HD フィルタ | entrypoint / orchestration |
| `metadata.duration is None` による比較対象外判定 | entrypoint / orchestration |
| ffprobe を subprocess で呼び出す | `probe_video()`（この feature） |
| stdout / stderr を UTF-8 デコードする | `_process_output_to_text()`（この feature） |
| JSON 解析・stream 抽出・duration 取得 | `probe_video()`（この feature） |
| `VideoMetadata` を生成して返す | `probe_video()`（この feature） |

---

## 後続 feature への接続

`probe_video()` が返した `VideoMetadata` は次のように使われる。

| 後続 | 利用内容 |
|---|---|
| entrypoint / orchestration | `error` の有無・`has_video_stream`・`duration`・`height` で REVIEW / SKIPPED / eligible に分類する |
| `040_build_fingerprint` | eligible なファイルに対してフレーム指紋を生成する。`VideoMetadata` の参照内容は `040_build_fingerprint` の設計で確認する |

---

## 対象外

| 対象外の処理 | 担当 |
|---|---|
| 設定ファイル読み込み | entrypoint |
| CLI 引数解析 | entrypoint |
| 複数ファイルへのループ適用 | entrypoint / orchestration |
| REVIEW / SKIPPED / eligible 分類 | entrypoint / orchestration |
| HD フィルタ | entrypoint / orchestration |
| ファイル名からの映画属性抽出 | `030_extract_movie_attributes` |
| ffmpeg フレーム抽出・fingerprint 生成 | `040_build_fingerprint` |
| fingerprint 比較・候補種別判定 | `050_compare_fingerprints` |
| レポート生成 | `060_generate_report` |
| `_process_output_to_text()` の common 化実施 | 今回は対象外（共通化候補として記録済み） |
| 実装改善・リファクタリング | 今回は対象外 |
| テストコード作成 | `23_test_plan.md` 以降 |

---

## 実装時の注意点

- `TimeoutExpired` の except 節は `(OSError, subprocess.SubprocessError)` の except 節より**前**に書く。`TimeoutExpired` は `SubprocessError` のサブクラスのため、後に書くと到達しない
- `subprocess.run()` が正常に戻った後、returncode チェックより前に stdout と stderr を**同時に**デコードする。デコードの遅延（returncode チェック後にデコードするなど）は、returncode エラー時の stderr フォールバックが空文字になるバグを引き起こす
- `json.loads()` の except 節では `json.JSONDecodeError` だけでなく `TypeError` も捕捉する
- `_parse_float()` / `_parse_int()` は `ValueError` と `TypeError` の両方を捕捉する（`None` が渡された場合の `TypeError` への対応）

---

## レビュー観点

- `TimeoutExpired` の捕捉が `(OSError, subprocess.SubprocessError)` より前に来ていること
- stdout と stderr のデコードが returncode チェックより前に行われていること
- 各エラー分岐の error メッセージ優先順位（stderr → stdout → デフォルト）が実装と一致していること
- stream 抽出・duration 取得のフォールバックが `None` で終わり、エラー状態にならないこと
- entrypoint の責務（REVIEW 判定・HD フィルタ・設定読み込み）がこの feature のフローに含まれていないこと
- 共通化候補が実装指示でなく候補記録に留まっていること

---

## 未決事項

| 項目 | 内容 |
|---|---|
| timeout=60 の設定ファイル化 | 現状ハードコード。設定ファイルで変更可能にするかどうかは未決 |
| `ffprobe_bin` のデフォルト値の扱い | `"ffprobe"` がデフォルト（PATH 依存）。設定必須とするかどうかは entrypoint 設計時に確認する |
| ffprobe バイナリの存在確認 | entrypoint で事前チェックするかどうかは未決 |
| REVIEW / SKIPPED / eligible 分類の詳細 | entrypoint 設計時に確定する |
| `_process_output_to_text()` の common 化 | `040_build_fingerprint` の設計確定後に判断する |

---

## 後続作業

1. この `22_flow.md` を人間がレビューする
2. 必要に応じて `22_flow.md` を修正する
3. `23_test_plan.md` を作成する（各エラーケースのモック設計・タイムアウト時の stderr/stdout/str(exc) フォールバック・stdout 空で stderr あり/なしの観点・stream なし・duration なしの観点）
4. `24_review_checklist.md` を作成する

---

## 補足

- `probe_video()` は例外を発生させない。呼び出し元は常に `VideoMetadata` を受け取れる
- 単体テストでは `subprocess.run` をモックする方針（`human_decisions.md` テスト方針参照）
- Python 標準ライブラリ（`subprocess`・`json`・`pathlib`・`dataclasses`）のみで実装できる
