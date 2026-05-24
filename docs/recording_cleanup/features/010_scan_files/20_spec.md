# 010_scan_files 仕様

## 作りたいもの

対象フォルダを再帰走査し、設定された対象拡張子に一致する動画ファイルの一覧を取得する機能。

ファイルの中身を読まず、ファイルシステム上の情報（パス・サイズ・更新日時）だけを収集して返す。
メタデータ取得・fingerprint生成・比較・レポート出力は行わない。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/scanner.py`
  - `scan_video_files()` 関数
  - `VideoFile` データクラス

## 実行イメージ

この feature は関数として呼ばれる。直接コマンドラインから実行するものではない。

```python
# entrypoint / orchestration 側からの呼び出しイメージ
files = scan_video_files(root, config["video_extensions"], max_files)
```

## 期待する出力

```text
[
  VideoFile(file_path=Path("D:/Recorded/foo.ts"), file_name="foo.ts", file_size=4294967296, modified_time=datetime(...)),
  VideoFile(file_path=Path("D:/Recorded/sub/bar.mp4"), file_name="bar.mp4", file_size=2147483648, modified_time=datetime(...)),
  ...
]
```

対象拡張子に一致するファイルが存在しない場合は、空リストを返す。

## 必須要件

- 指定した root パスを再帰的に走査する
- 対象拡張子（大文字・小文字を区別しない）に一致するファイルだけを抽出する
- 各ファイルについて、パス・ファイル名・サイズ・更新日時を収集する
- max_files が指定されている場合は、その件数に達した時点で走査を打ち切る
- エラーが発生しても例外を上位へ伝播させない（ファイル単位で続行できる範囲は続行する）

## 入力

| 引数 | 型 | 省略可 | 説明 |
|---|---|---|---|
| `root` | `str \| Path` | 不可 | 再帰走査するルートフォルダのパス |
| `extensions` | `list[str] \| set[str] \| None` | 可 | 対象拡張子のリストまたはセット。`None` の場合はデフォルト拡張子を使用 |
| `max_files` | `int \| None` | 可 | 走査を打ち切るファイル件数の上限。`None` の場合は上限なし |

**デフォルト拡張子:**

```text
.ts / .mp4 / .mkv / .m2ts
```

**拡張子の扱い:**

- 大文字・小文字を区別せず一致判定する（`.TS` も `.ts` と同等に扱う）
- `extensions` に渡される値は小文字への正規化を feature 内で行う

**max_files の扱い:**

- `max_files` は CLI の `--max-files` オプションから entrypoint が受け取り、この feature に渡す
- feature は渡された値を使って「見つかった件数が上限に達したら走査を止める」だけを担当する
- 「制限をかけるかどうか」の判断は entrypoint 側が行う

## 出力

`VideoFile` のリスト（`list[VideoFile]`）。

`VideoFile` の各フィールド:

| フィールド | 型 | 説明 |
|---|---|---|
| `file_path` | `Path` | ファイルのフルパス |
| `file_name` | `str` | ファイル名（フォルダなし） |
| `file_size` | `int` | ファイルサイズ（バイト） |
| `modified_time` | `datetime` | 更新日時 |

**出力の性質:**

- ファイルが存在しない場合は空リストを返す
- 順序は `Path.rglob("*")` の走査順に依存する（ソートは行わない）
- max_files が指定されている場合、リストの要素数は最大 max_files 件

## エラー扱い

| 状況 | 既存PoCの動作 |
|---|---|
| ファイルの `stat()` 呼び出しで `OSError` が発生した場合 | そのファイルを静かにスキップし、走査を続行する。呼び出し元にはエラーを伝えない |
| root パスが存在しない、またはアクセスできない場合 | `Path.rglob()` が例外を発生させる可能性がある。既存 PoC では scanner.py 内では捕捉していない。entrypoint 側の扱いは未確認（未決事項参照） |
| root パス配下に対象ファイルが 0 件の場合 | 空リストを返す（エラーではない） |

## 処理概要

1. `root` を `Path` に変換する
2. 対象拡張子を小文字に正規化してセットを作成する（未指定の場合はデフォルト拡張子を使用）
3. `root_path.rglob("*")` で再帰走査を開始する
4. 各エントリについて、以下を確認する:
   - `max_files` 件数に達していれば走査を打ち切る
   - ファイルでない（ディレクトリ等）場合はスキップする
   - 拡張子（小文字）が対象拡張子セットに含まれない場合はスキップする
5. `stat()` を呼び出してサイズ・更新日時を取得する。`OSError` の場合はスキップする
6. `VideoFile` を生成してリストに追加する
7. 全走査が完了したらリストを返す

## 対象外

- ffprobe によるメタデータ取得（020_extract_metadata の責務）
- ファイル名からの映画属性抽出（030_extract_movie_attributes の責務）
- ffmpeg / Pillow / imagehash によるfingerprint生成（040_build_fingerprint の責務）
- fingerprint 比較・候補種別判定（050_compare_fingerprints の責務）
- レポート生成（060_generate_report の責務）
- HD フィルタ（min_height による除外）。メタデータ取得後に entrypoint 側で判断する
- ファイルの削除・移動・リネーム
- `original/` 配下の変更
- `src/` 側への移行実装

## 今回やらないこと

- `VideoFile` データクラスの変更
- スキャン結果のキャッシュ（SQLite 等）
- 走査中の進捗報告（`--verbose` の出力は entrypoint / orchestration 側が担当）
- 走査失敗のレポート行生成（REVIEW 行の生成は entrypoint 側が担当）

## entrypoint との責務境界

| 責務 | 担当 |
|---|---|
| `--root` CLI 引数を受け取る | entrypoint |
| `--max-files` CLI 引数を受け取る | entrypoint |
| 設定ファイルから `video_extensions` を読み込む | entrypoint |
| `scan_video_files()` を呼び出す | entrypoint |
| 拡張子の小文字正規化 | 010_scan_files（feature 内） |
| max_files に達したら走査を打ち切る | 010_scan_files（feature 内） |
| `OSError` をスキップして続行する | 010_scan_files（feature 内） |
| root が存在しない場合の例外処理 | 未確認（未決事項参照） |
| スキャン件数を `--verbose` で出力する | entrypoint |
| HD フィルタ（height による除外） | entrypoint（メタデータ取得後に判断） |

**境界の考え方:**

`scan_video_files()` はファイルシステムの走査と `VideoFile` 一覧の生成のみを担当する。
「何件あったか」を報告する・HDかどうかを判断する・ログを出力する、といった責務は持たない。

## 後続 feature との接続

`010_scan_files` の出力（`list[VideoFile]`）は、以下の feature で利用される:

| 後続 feature | 利用内容 |
|---|---|
| `020_extract_metadata` | `VideoFile.file_path` を使って ffprobe を呼び出しメタデータを取得する |
| `030_extract_movie_attributes` | `VideoFile.file_path`（ファイル名）を使って映画属性を抽出する |

**接続に関する注意:**

feature 番号は設計上の処理グループ順を示す。実装上は `030_extract_movie_attributes`（ファイル名のみで完結）が `020_extract_metadata` より先に呼ばれる場合がある。実際の呼び出し順は entrypoint / orchestration 側で扱う（`docs/recording_cleanup/10_overview.md` の feature 分割方針を参照）。

## 未決事項

| 項目 | 内容 |
|---|---|
| root が存在しない場合の扱い | 既存 PoC では scanner.py 内で捕捉していない。entrypoint 側で事前チェックするか、例外を上位で捕捉するかは未確認 |
| 走査結果のソート順の保証 | 現状は `rglob` の走査順に依存する。順序保証が必要かは後続作業で確認 |

## 後続作業

1. この `20_spec.md` を人間がレビューする
2. 必要に応じて `20_spec.md` を修正する
3. `21_design.md` を作成する（関数設計・`VideoFile` データクラス設計・モジュール配置）
4. `22_flow.md` を作成する（呼び出しフロー）
5. `23_test_plan.md` を作成する（特に OSError のスキップ・max_files の打ち切り・拡張子の大文字小文字を確認する観点）

## レビュー観点

- 要件があいまいすぎないこと
- 入力と出力が明確であること
- 正常系と異常系が想像できること
- 今回やらないことが明記されていること
- 単体試験までの範囲に収まっていること
- `original/` 配下の変更が含まれていないこと
- entrypoint との責務境界が明確であること
- 後続 feature との接続が説明できること

## 補足

- `scan_video_files()` は外部コマンド（ffmpeg / ffprobe）に依存しない。標準ライブラリ（`pathlib`・`datetime`）のみで完結する
- 外部ライブラリへの依存なし。単体テストで実ファイルシステムを使うか `tmp_path` を使うかは `23_test_plan.md` で検討する
