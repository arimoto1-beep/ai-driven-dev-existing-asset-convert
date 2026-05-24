# 020_extract_metadata 仕様

## 作りたいもの

動画ファイルのパスを受け取り、ffprobe を使って duration・解像度・コーデック・ストリーム有無を取得する機能。

ffprobe の失敗・タイムアウト・JSON パースエラーなど、すべてのエラーケースにおいて例外を上位へ伝播させず、`error` フィールドにメッセージを詰めた `VideoMetadata` を返す。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/metadata.py`
  - `VideoMetadata` データクラス
  - `probe_video()` 関数

関連テスト:

- `original/recording_cleanup_poc/tests/test_metadata.py`

## 実行イメージ

この feature は関数として呼ばれる。直接コマンドラインから実行するものではない。

```python
# entrypoint / orchestration 側からの呼び出しイメージ
metadata = probe_video(video_file.file_path, ffprobe_bin=config["tools"]["ffprobe_path"])

if metadata.error:
    # エラー時の REVIEW 分類は entrypoint 側が行う
    ...
```

## 期待する出力

正常系:

```text
VideoMetadata(
  duration=5400.0,
  width=1920,
  height=1080,
  video_codec="h264",
  audio_codec="aac",
  has_video_stream=True,
  has_audio_stream=True,
  error=None
)
```

エラー時（ffprobe 失敗・タイムアウト等）:

```text
VideoMetadata(
  duration=None,
  width=None,
  height=None,
  video_codec=None,
  audio_codec=None,
  has_video_stream=False,
  has_audio_stream=False,
  error="ffprobe failed: <詳細>"
)
```

## 必須要件

- 指定したファイルパスに対して ffprobe を呼び出し、`VideoMetadata` を返す
- ffprobe の失敗・タイムアウト・JSON パースエラーなど、すべてのエラーケースで例外を上位へ伝播させない
- エラー時は `error` フィールドにメッセージを詰め、`has_video_stream=False`・`has_audio_stream=False`・各フィールドを `None` にして返す
- 正常時は `error=None` で返す

## 入力

| 引数 | 型 | 省略可 | デフォルト | 説明 |
|---|---|---|---|---|
| `file_path` | `str \| Path` | 不可 | — | ffprobe を呼び出す動画ファイルのパス |
| `ffprobe_bin` | `str` | 可 | `"ffprobe"` | ffprobe コマンドのパスまたはコマンド名 |

**`ffprobe_bin` の扱い:**

- デフォルトは `"ffprobe"`（PATH が通っている前提）
- entrypoint が設定ファイルの `tools.ffprobe_path` を読み込み、この引数に渡す
- feature 側ではパスの存在確認・解決は行わない

## 出力

`VideoMetadata`（frozen dataclass）。

| フィールド | 型 | 説明 |
|---|---|---|
| `duration` | `float \| None` | 動画の長さ（秒）。取得できない場合は `None` |
| `width` | `int \| None` | 映像の横幅（ピクセル）。映像ストリームがない場合は `None` |
| `height` | `int \| None` | 映像の縦幅（ピクセル）。映像ストリームがない場合は `None` |
| `video_codec` | `str \| None` | 映像コーデック名（例: `"h264"`）。映像ストリームがない場合は `None` |
| `audio_codec` | `str \| None` | 音声コーデック名（例: `"aac"`）。音声ストリームがない場合は `None` |
| `has_video_stream` | `bool` | 映像ストリームが存在するかどうか |
| `has_audio_stream` | `bool` | 音声ストリームが存在するかどうか |
| `error` | `str \| None` | エラーメッセージ。正常時は `None` |

**`resolution` プロパティ:**

`VideoMetadata` は `resolution` プロパティを持つ。`width` と `height` が両方存在する場合は `"WxH"` 形式の文字列を返し、いずれかが `None` の場合は `"unknown"` を返す。

**出力の性質:**

- エラーの有無にかかわらず常に `VideoMetadata` を返す（例外は発生しない）
- `error` が `None` でない場合、各フィールドは `None`（または `False`）になる
- `error` が `None` の場合でも `duration` は `None` になることがある（`format.duration` も映像ストリームの `duration` も取得できなかった場合）

## エラー扱い

| 状況 | 既存 PoC の動作 |
|---|---|
| ffprobe がタイムアウト（60 秒）した場合 | `VideoMetadata(error=<stderr → stdout → str(exc) の優先順位で決まる文字列>)` を返す。例外は伝播しない |
| ffprobe の起動・subprocess 実行に失敗した場合（`OSError`・`subprocess.SubprocessError`） | `VideoMetadata(error=str(exc))` を返す。例外は伝播しない |
| ffprobe の終了コードが 0 以外の場合 | `VideoMetadata(error=<stderr または stdout の文字列、取得できない場合は "ffprobe failed">)` を返す |
| ffprobe の stdout が空だった場合（終了コード 0 でも） | `VideoMetadata(error=<stderr の文字列、stderr も空の場合は "ffprobe failed: empty stdout">)` を返す |
| ffprobe の stdout が JSON でない場合 | `VideoMetadata(error="ffprobe failed: invalid json: <詳細>")` を返す |
| 映像ストリームが存在しない場合 | `has_video_stream=False`・`width=None`・`height=None`・`video_codec=None`・`error=None` を返す（エラーではない） |
| 音声ストリームが存在しない場合 | `has_audio_stream=False`・`audio_codec=None`・`error=None` を返す（エラーではない） |
| `duration` が format にも映像ストリームにもない場合 | `duration=None`・`error=None` を返す（エラーではない） |

**タイムアウト値:**

既存 PoC では `timeout=60`（秒）がハードコードされている。設定ファイルからの変更は現状不可（未決事項参照）。

**stdout / stderr のデコード:**

既存 PoC では bytes 出力を UTF-8（`errors="replace"`）でデコードする。デコード失敗で例外は発生しない。

## 処理概要

1. ffprobe コマンドを `subprocess.run()` で呼び出す（オプション: `-v error -print_format json -show_format -show_streams <file>`）
2. タイムアウト・起動失敗の場合はエラー情報付きの `VideoMetadata` を返す
3. 終了コードが 0 以外、または stdout が空の場合はエラー情報付きの `VideoMetadata` を返す
4. stdout を JSON としてパースする。パース失敗の場合はエラー情報付きの `VideoMetadata` を返す
5. パース結果から映像ストリーム（`codec_type=="video"` の最初の要素）と音声ストリーム（`codec_type=="audio"` の最初の要素）を取り出す
6. `format.duration` を優先して duration を取得する。取得できない場合は映像ストリームの `duration` を使う
7. 各フィールドを詰めた `VideoMetadata` を返す

## 対象外

| 対象外の処理 | 担当 |
|---|---|
| 設定ファイルから `tools.ffprobe_path` を読み込む | entrypoint |
| `probe_video()` を呼び出すループ制御 | entrypoint / orchestration |
| メタデータの妥当性チェック（`has_video_stream`・`duration`・`height` の判定） | entrypoint / orchestration |
| REVIEW / SKIPPED の分類 | entrypoint / orchestration |
| HD フィルタ（`height` による除外） | entrypoint / orchestration |
| ffmpeg の呼び出し・フレーム抽出 | `040_build_fingerprint` |
| ファイル名からの映画属性抽出 | `030_extract_movie_attributes` |
| fingerprint 比較・候補種別判定 | `050_compare_fingerprints` |
| レポート生成 | `060_generate_report` |
| `--verbose` によるログ出力 | entrypoint |
| ファイルの削除・移動・リネーム | このコマンドの責務外 |

## 今回やらないこと

- タイムアウト値の設定ファイル化
- ffprobe 以外の実装への置き換え
- ffprobe バイナリの存在確認
- `src/` 側への移行実装

## entrypoint との責務境界

| 責務 | 担当 |
|---|---|
| `--config` から `tools.ffprobe_path` を読み込む | entrypoint |
| `probe_video()` を呼び出す | entrypoint / orchestration |
| `file_path` として `VideoFile.file_path` を渡す | entrypoint / orchestration |
| ffprobe を subprocess で呼び出す | 020_extract_metadata（feature 内） |
| ffprobe の出力（bytes）を UTF-8 デコードする | 020_extract_metadata（feature 内） |
| ffprobe の JSON 出力を解析して `VideoMetadata` を生成する | 020_extract_metadata（feature 内） |
| タイムアウト・OSError・パースエラーを吸収して `VideoMetadata` を返す | 020_extract_metadata（feature 内） |
| `metadata.error` の有無に基づいて REVIEW を判定する | entrypoint / orchestration |
| `metadata.height` に基づいて HD フィルタを適用する | entrypoint / orchestration |
| `metadata.duration` が `None` のファイルを比較対象から除外する | entrypoint / orchestration |

## 後続 feature との接続

`020_extract_metadata` の出力（`VideoMetadata`）は、以下のように後続処理で利用される:

| 後続 | 利用内容 |
|---|---|
| entrypoint / orchestration | `error` の有無・`has_video_stream`・`duration`・`height` を確認し、REVIEW / SKIPPED / eligible に分類する |
| `040_build_fingerprint` | eligible なファイルに対してフレーム指紋を生成する。`VideoMetadata` の各フィールドを参照するかどうかは `040_build_fingerprint` の仕様で確認する |

**接続に関する注意:**

`010_scan_files` が返した `VideoFile` の各要素に対して `probe_video()` を呼び出すループは entrypoint / orchestration 側が担当する。この feature は 1 ファイル分のメタデータを取得して返すだけを担う。

## 未決事項

| 項目 | 内容 |
|---|---|
| タイムアウト値（60 秒）の設定ファイル化 | 既存 PoC ではハードコード。設定ファイルで変更可能にするかどうかは未決 |
| `ffprobe_bin` のデフォルト値の扱い | 既存 PoC では `"ffprobe"` がデフォルト（PATH 依存）。設定必須とするかどうかは entrypoint 設計時に確認する |

## 後続作業

1. この `20_spec.md` を人間がレビューする
2. 必要に応じて `20_spec.md` を修正する
3. `21_design.md` を作成する（`VideoMetadata` データクラス設計・`probe_video()` の関数設計・モジュール配置）
4. `22_flow.md` を作成する（呼び出しフロー・ffprobe コマンド構築・エラー分岐）
5. `23_test_plan.md` を作成する（各エラーケースのモック設計・bytes デコード・タイムアウト時の出力の扱いを確認する観点）

## レビュー観点

- 要件があいまいすぎないこと
- 入力と出力が明確であること
- 正常系と異常系が想像できること
- 今回やらないことが明記されていること
- 単体試験までの範囲に収まっていること
- `original/` 配下の変更が含まれていないこと
- entrypoint との責務境界が明確であること
- 後続 feature との接続が説明できること
- ffprobe を使わない実装への置き換えを提案していないこと
- ffprobe への外部コマンド依存が仕様として明記されていること

## 補足

- この feature は ffprobe（外部コマンド）への依存が中心的な仕様。ffprobe が存在しない環境では動作しない
- Python 標準ライブラリ（`subprocess`・`json`・`pathlib`）のみで実装可能。外部ライブラリへの依存はない
- 単体テストでは `subprocess.run` をモックする方針（`docs/recording_cleanup/_conversion/human_decisions.md` テスト方針参照）
- `ffprobe_bin` を引数として受け取る設計により、テストコードからモックなしに別パスを指定することも可能だが、既存 PoC は `subprocess.run` のモックを採用している
