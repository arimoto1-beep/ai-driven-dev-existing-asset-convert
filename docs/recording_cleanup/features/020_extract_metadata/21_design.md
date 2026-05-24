# 020_extract_metadata 設計

## 目的

動画ファイルのパスを受け取り、ffprobe を subprocess 経由で呼び出し、`VideoMetadata` を返す。

すべてのエラーケース（タイムアウト・起動失敗・JSON パース失敗等）において例外を上位へ伝播させず、常に `VideoMetadata` を返す。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/metadata.py`
- `original/recording_cleanup_poc/tests/test_metadata.py`
- `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
- `docs/recording_cleanup/features/020_extract_metadata/25_review_result.md`

---

## データ設計

### VideoMetadata

```python
@dataclass(frozen=True)
class VideoMetadata:
    duration: float | None
    width: int | None
    height: int | None
    video_codec: str | None
    audio_codec: str | None
    has_video_stream: bool
    has_audio_stream: bool
    error: str | None = None
```

- `@dataclass(frozen=True)` にする（生成後の値変更を防ぐ）
- `error` のみデフォルト値 `None` を持つ。他フィールドはすべて位置引数
- エラー状態では `duration=None`・`width=None`・`height=None`・`video_codec=None`・`audio_codec=None`・`has_video_stream=False`・`has_audio_stream=False`・`error=<message>` を渡す

### resolution プロパティ

`VideoMetadata` に `resolution` プロパティを持たせる。

| 条件 | 返値 |
|---|---|
| `width` または `height` が `None` | `"unknown"` |
| 両方 `None` でない | `"{width}x{height}"` |

```python
@property
def resolution(self) -> str:
    if self.width is None or self.height is None:
        return "unknown"
    return f"{self.width}x{self.height}"
```

---

## 関数設計

### 関数一覧

| 関数名 | 役割 |
|---|---|
| `probe_video()` | ffprobe を呼び出し `VideoMetadata` を返す（公開 API） |
| `_process_output_to_text()` | bytes / str / None を文字列に変換するヘルパー |
| `_parse_float()` | 任意の値を `float` に変換するヘルパー。変換不能なら `None` |
| `_parse_int()` | 任意の値を `int` に変換するヘルパー。変換不能なら `None` |

### probe_video()

- **役割**: 1ファイル分の ffprobe 実行・stdout/stderr デコード・JSON パース・stream 抽出・`VideoMetadata` 生成
- **シグネチャ**: `probe_video(file_path: str | Path, ffprobe_bin: str = "ffprobe") -> VideoMetadata`
- **入力**:
  - `file_path`: ffprobe に渡すファイルパス。`str` と `Path` の両方を受け入れ、`subprocess.run` 呼び出し時に `str(file_path)` に変換する
  - `ffprobe_bin`: ffprobe コマンド名またはパス。デフォルトは `"ffprobe"`（PATH 依存）
- **出力**: `VideoMetadata`（エラーの有無にかかわらず常に返す）
- **例外**: 発生させない。すべてのエラーケースで `VideoMetadata(error=...)` を返す

### ヘルパー関数

#### `_process_output_to_text(value: Any) -> str`

- **役割**: `subprocess.run` の `stdout` / `stderr` および `TimeoutExpired` の `exc.stderr` / `exc.stdout` を文字列に変換する
- **入力**: `bytes` / `str` / `None` のいずれか
- **出力**: 変換後の文字列。`None` は `""`、`bytes` は UTF-8 `errors="replace"` でデコード、`str` はそのまま返す
- **エラー扱い**: デコード失敗で例外を発生させない（`errors="replace"` による）

```
None   → ""
bytes  → value.decode("utf-8", errors="replace")
str    → value（そのまま）
```

#### `_parse_float(value: Any) -> float | None`

- **役割**: ffprobe JSON の duration 文字列などを `float` に変換する
- **入力**: 任意の値（`str` / `None` / その他）
- **出力**: 変換成功時は `float`、失敗時は `None`
- **エラー扱い**: `ValueError` と `TypeError` を捕捉して `None` を返す。ffprobe JSON の値が `None` や想定外の型でも例外を上位へ伝播させない

#### `_parse_int(value: Any) -> int | None`

- **役割**: ffprobe JSON の width / height などを `int` に変換する
- **入力**: 任意の値（`int` / `str` / `None` / その他）
- **出力**: 変換成功時は `int`、失敗時は `None`
- **エラー扱い**: `ValueError` と `TypeError` を捕捉して `None` を返す。ffprobe JSON の値が `None` や想定外の型でも例外を上位へ伝播させない

---

## ffprobe 呼び出し設計

```python
command = [
    ffprobe_bin,
    "-v", "error",
    "-print_format", "json",
    "-show_format",
    "-show_streams",
    str(file_path),
]
result = subprocess.run(command, capture_output=True, timeout=60, check=False)
```

| オプション | 値 | 理由 |
|---|---|---|
| `capture_output` | `True` | stdout / stderr を bytes で取得する |
| `timeout` | `60` | ハードコード。設定ファイル化は未決事項 |
| `check` | `False` | returncode != 0 でも例外を発生させず、自前で判定する |

stdout / stderr は `_process_output_to_text()` で UTF-8 `errors="replace"` デコードする。

---

## 処理手順

1. ffprobe コマンドを組み立て、`subprocess.run()` を呼び出す
2. `TimeoutExpired` が発生した場合 → エラー状態の `VideoMetadata` を返す（エラー分岐参照）
3. `OSError` / `subprocess.SubprocessError` が発生した場合 → エラー状態の `VideoMetadata` を返す（エラー分岐参照）
4. `result.returncode != 0` の場合 → エラー状態の `VideoMetadata` を返す
5. stdout をデコードし、空の場合 → エラー状態の `VideoMetadata` を返す
6. stdout を `json.loads()` でパースする。失敗した場合 → エラー状態の `VideoMetadata` を返す
7. JSON の `streams` から映像ストリームと音声ストリームを取り出す（stream 抽出参照）
8. `format.duration` を優先して duration を取得する（duration 取得参照）
9. 各フィールドを詰めた `VideoMetadata(error=None)` を返す

---

## エラー分岐

### エラー状態の VideoMetadata の共通形

エラー時は以下を基本とする。

```
VideoMetadata(
    duration=None, width=None, height=None,
    video_codec=None, audio_codec=None,
    has_video_stream=False, has_audio_stream=False,
    error=<message>
)
```

### 各ケースの設計

| 状況 | 例外 / 条件 | error の決め方 |
|---|---|---|
| タイムアウト | `subprocess.TimeoutExpired` | `_process_output_to_text(exc.stderr) or _process_output_to_text(exc.stdout) or str(exc)` |
| 起動・実行失敗 | `OSError`・`subprocess.SubprocessError` | `str(exc)` |
| 終了コード異常 | `result.returncode != 0` | `stderr or stdout or "ffprobe failed"`（`.strip()` する） |
| stdout 空 | stdout が空文字 | `stderr or "ffprobe failed: empty stdout"`（`.strip()` する） |
| JSON パース失敗 | `json.JSONDecodeError`・`TypeError` | `f"ffprobe failed: invalid json: {exc}"` |

**タイムアウトの優先順位（B-1 反映）**: stderr → stdout → str(exc)

**stdout 空の優先順位（A-2 反映）**: stderr → `"ffprobe failed: empty stdout"`

**OSError の捕捉範囲（A-1 反映）**: `except (OSError, subprocess.SubprocessError) as exc` — `OSError` のみでなく `subprocess.SubprocessError` も含む

**TimeoutExpired は別の except 節で先に捕捉する**（`subprocess.SubprocessError` の前に記述する）

---

## stream 抽出

```
streams = payload.get("streams", [])
video_stream = streams から codec_type == "video" の最初の要素（なければ None）
audio_stream = streams から codec_type == "audio" の最初の要素（なければ None）
```

- `next((s for s in streams if s.get("codec_type") == "video"), None)` のパターン
- 複数ストリームがあっても最初の1件を採用する
- ストリームが存在しない場合はエラーではない（`has_video_stream=False` / `has_audio_stream=False` を `error=None` で返す）

---

## duration 取得

```
duration = _parse_float(payload.get("format", {}).get("duration"))
if duration is None and video_stream is not None:
    duration = _parse_float(video_stream.get("duration"))
```

| 条件 | duration の値 |
|---|---|
| `format.duration` が取得・変換できる | その float 値 |
| `format.duration` が取得不可・変換不可 かつ 映像ストリームの `duration` が取得・変換できる | 映像ストリームの duration |
| どちらも取得不可 / 変換不可 | `None` |

- `duration=None` はエラーではない（`error=None` のまま）
- `_parse_float()` は `ValueError` と `TypeError` を捕捉して `None` にフォールバックする

---

## entrypoint との責務境界

| 責務 | 担当 |
|---|---|
| `--config` から `tools.ffprobe_path` を読み込む | entrypoint |
| `probe_video()` を呼び出す | entrypoint / orchestration |
| `VideoFile.file_path` を `file_path` 引数に渡す | entrypoint / orchestration |
| `metadata.error` の有無に基づいて REVIEW を判定する | entrypoint / orchestration |
| `metadata.height` に基づいて HD フィルタを適用する | entrypoint / orchestration |
| `metadata.duration is None` のファイルを比較対象から除外する | entrypoint / orchestration |
| ffprobe を subprocess で呼び出す | この feature（020_extract_metadata） |
| stdout / stderr を UTF-8 デコードする | この feature |
| ffprobe の JSON 出力を解析して `VideoMetadata` を生成する | この feature |
| タイムアウト・OSError・パースエラーを吸収して `VideoMetadata` を返す | この feature |

---

## エラー処理方針

- `probe_video()` は例外を発生させない。すべてのエラーケースで `VideoMetadata(error=...)` を返す
- 映像ストリームなし・音声ストリームなし・duration なし はエラーではない
- `TimeoutExpired` と `(OSError, subprocess.SubprocessError)` を別の except 節に分けて捕捉する
- `_parse_float()` / `_parse_int()` は `ValueError` と `TypeError` を捕捉して `None` を返す（B-2 反映）

---

## 共通化候補

共通化は実装指示ではなく、レビュー対象の提案として扱います。
候補がある場合も、人間レビュー前に `src/common/` へ切り出しません。

- **候補となる処理**: `_process_output_to_text()` の bytes/str/None → str 変換は、同じく subprocess を使う `040_build_fingerprint` でも必要になる可能性がある
- **想定される共通化先**: `src/common/` または feature 内ユーティリティ
- **共通化を検討する理由**: ffprobe と ffmpeg の双方で stdout / stderr のデコード処理が発生するため
- **影響を受ける機能**: `020_extract_metadata`・`040_build_fingerprint`
- **現時点で共通化すべきかどうか**: 候補として記録するが、今回は共通化しない（`040_build_fingerprint` の設計が確定してから判断する）

---

## 対象外

| 対象外の処理 | 担当 |
|---|---|
| 設定ファイルから `tools.ffprobe_path` を読み込む | entrypoint |
| CLI 引数解析 | entrypoint |
| `probe_video()` を複数ファイルに対してループ適用する | entrypoint / orchestration |
| REVIEW / SKIPPED / eligible 分類 | entrypoint / orchestration |
| HD フィルタ（`height` による除外） | entrypoint / orchestration |
| ファイル名からの映画属性抽出 | `030_extract_movie_attributes` |
| ffmpeg フレーム抽出・fingerprint 生成 | `040_build_fingerprint` |
| fingerprint 比較・候補種別判定 | `050_compare_fingerprints` |
| レポート生成 | `060_generate_report` |
| 実装改善・リファクタリング | 今回は対象外 |
| テストコード作成 | `23_test_plan.md` 以降 |

---

## 実装時の注意点

- `TimeoutExpired` の except 節は `(OSError, subprocess.SubprocessError)` の except 節より前に記述する（`TimeoutExpired` は `SubprocessError` のサブクラスのため、後に書くと到達しない）
- `json.loads()` は `json.JSONDecodeError` と `TypeError` の両方を捕捉する（JSON が `None` 型になる場合に `TypeError` が発生する）
- `_parse_float()` / `_parse_int()` の `TypeError` 捕捉は、ffprobe JSON の値が `None` の場合への対応として必須
- stdout / stderr の空文字判定は `_process_output_to_text()` でデコードした後に行う
- `VideoMetadata` は `frozen=True` のため、生成後のフィールド変更はできない

---

## 未決事項

| 項目 | 内容 |
|---|---|
| timeout=60 の設定ファイル化 | 現状ハードコード。設定ファイルで変更可能にするかどうかは未決 |
| `ffprobe_bin` のデフォルト値の扱い | `"ffprobe"` がデフォルト（PATH 依存）。設定必須とするかどうかは entrypoint 設計時に確認する |
| ffprobe バイナリの存在確認 | entrypoint で事前チェックするかどうかは未決 |
| REVIEW / SKIPPED / eligible 分類の詳細 | entrypoint 設計時に確定する |

---

## 今回やらないこと

- 実装コード（`src/` 側のファイル）の作成
- テストコード（`tests/` 側のファイル）の作成
- `original/` 配下の変更
- 既存 PoC の改善・リファクタリング
- `_process_output_to_text()` の `src/common/` への切り出し
- `22_flow.md`・`23_test_plan.md`・`24_review_checklist.md` の作成

---

## レビュー観点

- `VideoMetadata` フィールドが `20_spec.md` の出力定義と一致していること
- `probe_video()` が例外を発生させず常に `VideoMetadata` を返す設計になっていること
- `TimeoutExpired` の except 節が `(OSError, subprocess.SubprocessError)` の前に記述されていること
- `_parse_float()` / `_parse_int()` が `TypeError` も捕捉していること
- stdout 空・タイムアウト各ケースのエラーメッセージ優先順位が実装と一致していること
- entrypoint の責務（REVIEW 判定・HD フィルタ・設定読み込み）がこの feature に含まれていないこと
- 共通化候補が提案にとどまっていること（実装指示になっていないこと）

---

## 後続作業

1. この `21_design.md` を人間がレビューする
2. 必要に応じて `21_design.md` を修正する
3. `22_flow.md` を作成する（ffprobe 呼び出し → stdout/stderr デコード → JSON パース → stream 抽出 → VideoMetadata 生成の呼び出しフロー）
4. `23_test_plan.md` を作成する（各エラーケースのモック設計・タイムアウト時 stderr/stdout/str(exc) フォールバック・stdout 空で stderr あり/なし の観点）
5. `24_review_checklist.md` を作成する

---

## 補足

- この feature は Python 標準ライブラリ（`subprocess`・`json`・`pathlib`・`dataclasses`）のみで実装できる。外部ライブラリへの依存はない
- 単体テストでは `subprocess.run` をモックする方針（`human_decisions.md` テスト方針参照）
- `ffprobe_bin` を引数で受け取る設計により、テストから別パスを指定することも可能だが、既存 PoC は `subprocess.run` のモックを採用している
