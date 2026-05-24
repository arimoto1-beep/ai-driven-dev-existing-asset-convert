# 010_scan_files 関数設計

## 目的

指定した root フォルダを再帰走査し、対象拡張子に一致する動画ファイルを `VideoFile` リストとして返す。

ファイルシステム情報（パス・ファイル名・サイズ・更新日時）のみを収集する。ファイルの中身・メタデータ・fingerprint は扱わない。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/scanner.py`
  - `DEFAULT_VIDEO_EXTENSIONS` 定数
  - `VideoFile` データクラス
  - `scan_video_files()` 関数

## データ設計

### VideoFile

この feature の出力データ型。`scanner.py` の `@dataclass(frozen=True)` 定義を踏襲する。

```
VideoFile
  file_path     : Path      # ファイルのフルパス
  file_name     : str       # ファイル名（ディレクトリ部分なし）
  file_size     : int       # ファイルサイズ（バイト）
  modified_time : datetime  # 更新日時（naive datetime、ローカル時刻）
```

**設計上の注意点:**

- `frozen=True` とし、インスタンス生成後の変更を禁止する
- `modified_time` は `datetime.fromtimestamp(stat.st_mtime)` で生成する naive datetime（タイムゾーン情報なし）である
- `file_name` は `path.name`（`Path.name` プロパティ）から取得する

**配置:**

`VideoFile` は `010_scan_files` の出力型として定義する。後続 feature（`020_extract_metadata`・`030_extract_movie_attributes`）も同じ型を利用するため、将来的には共通型候補になりうる（→ [common化候補](#common化候補) 参照）。

現時点では `src/common/` への移動を行わない。

## 関数一覧

| 関数名 | 役割 |
|---|---|
| `scan_video_files()` | root フォルダを再帰走査し、対象拡張子に一致する `VideoFile` のリストを返す |

定数:

| 定数名 | 値 | 役割 |
|---|---|---|
| `DEFAULT_VIDEO_EXTENSIONS` | `{".ts", ".mp4", ".mkv", ".m2ts"}` | デフォルト対象拡張子のセット |

### scan_video_files

- **役割:** root フォルダを再帰走査し、対象拡張子に一致するファイルを `VideoFile` として収集して返す
- **シグネチャ:**

  ```
  scan_video_files(
      root: str | Path,
      extensions: list[str] | set[str] | None = None,
      max_files: int | None = None,
  ) -> list[VideoFile]
  ```

- **引数:**

  | 引数 | 型 | 省略可 | 説明 |
  |---|---|---|---|
  | `root` | `str \| Path` | 不可 | 再帰走査するルートフォルダのパス |
  | `extensions` | `list[str] \| set[str] \| None` | 可 | 対象拡張子。`None` の場合は `DEFAULT_VIDEO_EXTENSIONS` を使用 |
  | `max_files` | `int \| None` | 可 | 走査打ち切りの件数上限。`None` の場合は上限なし |

- **戻り値:** `list[VideoFile]`。対象ファイルが存在しない場合は空リスト
- **副作用:** なし（ファイルシステムを読み取るのみ。書き込み・削除・外部プロセス呼び出しは行わない）
- **外部依存:** なし（Python 標準ライブラリのみ）

## 処理手順

`scanner.py` の実装ループを踏襲する。

1. `root` を `Path` オブジェクトに変換する
2. 対象拡張子セットを生成する
   - `extensions` が `None` の場合は `DEFAULT_VIDEO_EXTENSIONS` を使用する
   - 各要素を `.lower()` で小文字に正規化してセットを作成する
3. 結果リスト `found: list[VideoFile]` を空で初期化する
4. `root_path.rglob("*")` でエントリを1件ずつ処理する:
   a. `max_files` が指定されており、`len(found) >= max_files` であれば走査を打ち切る（`break`）
   b. `path.is_file()` が `False`、または `path.suffix.lower()` が対象拡張子セットに含まれない場合はスキップする（`continue`）
   c. `path.stat()` を呼び出してサイズ・更新日時を取得する。`OSError` が発生した場合はそのファイルをスキップする（`continue`）
   d. `VideoFile` を生成して `found` に追加する:
      - `file_path = path`
      - `file_name = path.name`
      - `file_size = stat.st_size`
      - `modified_time = datetime.fromtimestamp(stat.st_mtime)`
5. 走査完了後、`found` を返す

**順序の保証:** 結果の順序は `Path.rglob("*")` の走査順に依存する。明示的なソートは行わない（→ [未決事項](#未決事項) 参照）。

## 例外・エラー処理

| 状況 | 設計上の扱い |
|---|---|
| `stat()` 呼び出し時に `OSError` が発生した場合 | `except OSError: continue` でそのファイルをスキップし、走査を続行する。呼び出し元には伝えない |
| root パスが存在しない・アクセスできない場合 | この feature 内では事前チェックをしない。`rglob()` が例外を発生させた場合、呼び出し元（entrypoint）へ伝播する（→ [未決事項](#未決事項) 参照） |
| 対象ファイルが 0 件の場合 | 空リストを返す（エラーではない） |

**方針:**

- ファイル単位の回復可能なエラー（`OSError`）は内部でスキップして続行する
- root パス自体の問題はこの feature では捕捉しない。entrypoint 側でのハンドリングを候補とする
- REVIEW 行の生成・ログ出力・ユーザーへのエラーメッセージ出力はこの feature の責務ではない

## entrypoint との責務境界

| 責務 | 担当 |
|---|---|
| `--root` CLI 引数を受け取る | entrypoint |
| `--max-files` CLI 引数を受け取る | entrypoint |
| 設定ファイルから `video_extensions` を読み込む | entrypoint |
| `scan_video_files()` を呼び出す | entrypoint |
| root を `Path` に変換する | 010_scan_files（feature 内） |
| 拡張子の小文字正規化 | 010_scan_files（feature 内） |
| `rglob` による再帰走査 | 010_scan_files（feature 内） |
| `VideoFile` の生成 | 010_scan_files（feature 内） |
| `max_files` に達したら走査を打ち切る | 010_scan_files（feature 内） |
| `OSError` をスキップして続行する | 010_scan_files（feature 内） |
| root が存在しない場合の事前チェックや例外処理 | entrypoint（候補、未確定） |
| スキャン件数の `--verbose` 出力 | entrypoint |
| HD フィルタ（height による除外） | entrypoint（メタデータ取得後に判断） |
| REVIEW 行生成・レポート出力 | entrypoint / `060_generate_report` |

## 後続 feature との接続

`scan_video_files()` の返値（`list[VideoFile]`）は以下の feature で利用される:

| 後続 feature | 利用フィールド | 目的 |
|---|---|---|
| `020_extract_metadata` | `file_path` | ffprobe を呼び出してduration・解像度・コーデックを取得する |
| `030_extract_movie_attributes` | `file_path`（ファイル名部分） | ファイル名から映画関連キーワードを抽出する |

**実行順の注意:**

feature 番号は設計上の処理グループ順を示す。実際の呼び出しでは `030_extract_movie_attributes`（ファイル名のみで完結）が `020_extract_metadata` より先に呼ばれる場合がある。呼び出し順は entrypoint / orchestration 側が制御する。

## 外部依存

この feature は外部コマンド・外部ライブラリに依存しない。

| 種別 | 利用するもの |
|---|---|
| 標準ライブラリ | `pathlib.Path`、`dataclasses.dataclass`、`datetime.datetime` |
| 外部ライブラリ | なし |
| 外部コマンド | なし（ffmpeg / ffprobe 不使用） |
| ネットワーク | なし |

`typing` モジュール（`list` / `set` の型ヒント）は Python バージョンに応じて利用する。Python 3.9 以降では `list[str]` 等のビルトイン型注釈が使える。

## common化候補

| 項目 | 内容 |
|---|---|
| 候補となる処理 | `VideoFile` データクラス |
| 想定される共通化先 | `src/recording_cleanup/common/` または `src/recording_cleanup/models.py` 等 |
| 共通化を検討する理由 | `020_extract_metadata`・`030_extract_movie_attributes` など複数の後続 feature が `VideoFile` 型を受け取って利用するため |
| 影響を受ける feature | `020_extract_metadata`、`030_extract_movie_attributes`、`040_build_fingerprint`、`050_compare_fingerprints`、`060_generate_report`（型を受け渡すすべての feature） |
| 現時点で共通化すべきかどうか | 候補として記録するが、今回は共通化しない。人間レビュー後に判断する |

## 未決事項

| 項目 | 内容 | 方針 |
|---|---|---|
| root が存在しない場合の扱い | `rglob()` が例外を発生させる可能性がある。既存 PoC では `scanner.py` 内で捕捉していない | この feature 内に事前チェックを追加しない。entrypoint 側でのハンドリングを候補とする。確定は後続判断 |
| 走査結果のソート順保証 | `rglob("*")` の走査順に依存し、OS・ファイルシステムによって変わる可能性がある | 既存 PoC 踏襲としてソート処理を追加しない。順序保証が必要かは後続判断 |
| `modified_time` のタイムゾーン | `datetime.fromtimestamp()` は naive datetime（ローカル時刻）を返す | この feature では timezone 変換・UTC 正規化を行わない。必要性は後続判断。`23_test_plan.md` で型の扱いを明示する |
| シンボリックリンクの扱い | `Path.is_file()` はシンボリックリンクを辿る可能性がある | 既存 PoC 踏襲として追加の除外処理を入れない。厳密な制御が必要かは後続判断。`23_test_plan.md` で確認観点に含めるか検討する |

## 後続作業

1. この `21_design.md` を人間がレビューする
2. 必要に応じて `21_design.md` を修正する
3. `22_flow.md` を作成する（呼び出しフロー）
4. `23_test_plan.md` を作成する（OSError スキップ・max_files 打ち切り・拡張子大文字小文字・modified_time の型の扱いを中心に）
5. `24_review_checklist.md` を作成する
