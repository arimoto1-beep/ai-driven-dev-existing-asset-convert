# 030_extract_movie_attributes 仕様

## 作りたいもの

動画ファイルのファイル名から映画関連属性（字幕・吹替・WOWOW・レターボックス等）を抽出する機能。

ファイル名に含まれるキーワードを部分文字列一致でチェックし、属性フラグのセット（`MovieAttributes`）を返す。外部コマンド・外部ライブラリへの依存はなく、ファイル名のテキスト解析のみで完結する。

この feature の出力は候補種別（STRONG/MEDIUM/WEAK 等）の判定には使われず、HTML レポートの参考情報表示専用として利用される。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
  - `MovieAttributes` データクラス
  - `extract_movie_attributes()` 関数
  - `movie_flags()` 関数
  - `movie_reference_note()` 関数

関連テスト:

- `original/recording_cleanup_poc/tests/test_movie_rules.py`

## 実行イメージ

この feature は関数として呼ばれる。直接コマンドラインから実行するものではない。

```python
# entrypoint / orchestration 側からの呼び出しイメージ
from recording_cleanup.movie_rules import extract_movie_attributes, movie_flags, movie_reference_note

# 各ファイルに対して属性を取得
attrs = extract_movie_attributes(video_file.file_path)

# HTML レポートの参考情報表示用フラグ文字列を生成
flags = movie_flags(attrs)  # 例: "映画/字幕"

# ペア比較時の差分ノート（レポート生成または orchestration 側で使用）
note = movie_reference_note(attrs_left, attrs_right)
```

## 期待する出力

映画関連キーワードが複数含まれるファイル名の場合（例: `"映画_サンプル 字幕版.ts"`）:

```text
MovieAttributes(
  is_movie=True,
  is_subtitled=True,
  is_dubbed=False,
  is_bilingual=False,
  is_letterbox=False,
  is_uncut=False,
  is_cut=False,
  is_wowow=False,
  channel_hint=None,
  version_keywords=("映画_", "字幕版")
)
```

映画関連キーワードが含まれないファイル名の場合:

```text
MovieAttributes(
  is_movie=False,
  is_subtitled=False,
  is_dubbed=False,
  is_bilingual=False,
  is_letterbox=False,
  is_uncut=False,
  is_cut=False,
  is_wowow=False,
  channel_hint=None,
  version_keywords=()
)
```

## 必須要件

- 指定したファイル名（またはパス）に対してキーワード部分文字列一致で映画属性を判定し、`MovieAttributes` を返す
- ディレクトリパスが含まれる場合はファイル名部分（`Path.name`）のみを対象とする
- 外部コマンド・外部ライブラリを使わず、標準ライブラリのみで動作する
- `movie_flags()` で属性フラグを "/" 区切りの表示文字列に変換できる
- `movie_reference_note()` で2ファイルの属性差分ノートを生成できる

## 入力

### `extract_movie_attributes()`

| 引数 | 型 | 省略可 | デフォルト | 説明 |
|---|---|---|---|---|
| `file_name` | `str \| Path` | 不可 | — | ファイル名またはファイルパス。パスが渡された場合はファイル名部分のみを対象とする |

### `movie_flags()`

| 引数 | 型 | 省略可 | デフォルト | 説明 |
|---|---|---|---|---|
| `attributes` | `MovieAttributes \| None` | 不可 | — | `extract_movie_attributes()` の返値。`None` の場合は空文字列を返す |

### `movie_reference_note()`

| 引数 | 型 | 省略可 | デフォルト | 説明 |
|---|---|---|---|---|
| `left` | `MovieAttributes \| None` | 不可 | — | 比較対象1。`None` の場合は空文字列を返す |
| `right` | `MovieAttributes \| None` | 不可 | — | 比較対象2。`None` の場合は空文字列を返す |

## 出力

### `extract_movie_attributes()` の返値: `MovieAttributes`（frozen dataclass）

| フィールド | 型 | 説明 |
|---|---|---|
| `is_movie` | `bool` | 映画キーワード（"映画_"・"シネマ"・"映画「"）が含まれるかどうか |
| `is_subtitled` | `bool` | 字幕キーワード（"字幕"・"字幕版"・"字幕スーパー"）が含まれるかどうか |
| `is_dubbed` | `bool` | 吹替キーワード（"吹替"・"吹替版"・"日本語吹替"）が含まれるかどうか |
| `is_bilingual` | `bool` | 二カ国語キーワード（"二カ国語"・"二か国語"）が含まれるかどうか |
| `is_letterbox` | `bool` | "レターボックス" が含まれるかどうか |
| `is_uncut` | `bool` | ノーカット/完全版キーワード（"ノーカット"・"完全版"）が含まれるかどうか |
| `is_cut` | `bool` | "カット版" が含まれるかどうか |
| `is_wowow` | `bool` | WOWOW キーワード（"WOWOW"・"ＷＯＷＯＷ"）が含まれるかどうか |
| `channel_hint` | `str \| None` | チャンネルの推定値。現在は `is_wowow` が True の場合のみ `"WOWOW"` を返す。それ以外は `None` |
| `version_keywords` | `tuple[str, ...]` | 実際にマッチしたキーワードのタプル。順序はファイル名内の出現位置ではなく、既存 PoC におけるキーワードグループの処理順（MOVIE → SUBTITLED → DUBBED → BILINGUAL → LETTERBOX → UNCUT → CUT → WOWOW）、および各グループ内のキーワードタプル順に従う。重複は `dict.fromkeys(matched)` により除去される。マッチがない場合は空タプル `()` になる |

**`has_movie_signal` プロパティ（読み取り専用）:**

`is_movie` が True、または `version_keywords` が空でない、または `channel_hint` が `None` でない場合に `True` を返す。

### `movie_flags()` の返値: `str`

マッチした属性に対応する表示文字列（"映画"・"字幕"・"吹替"・"二カ国語"・"レターボックス"・"ノーカット/完全版"・"カット版"・"WOWOW"）を収集し、`"/"` で結合した文字列。マッチがない場合または `attributes` が `None` の場合は空文字列を返す。

`channel_hint` が存在し、かつまだ表示文字列に含まれていない場合は末尾に追記される。

### `movie_reference_note()` の返値: `str`

| 状況 | 返値 |
|---|---|
| `left` または `right` が `None` | `""` |
| 両方とも `has_movie_signal` が False | `""` |
| `is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow` のいずれかが左右で異なる | `"文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"` |
| 上記4属性がすべて一致している | `""` |

**補足:** `is_letterbox` の差分は `movie_reference_note()` の返値に影響しない（既存 PoC テスト `test_letterbox_alone_does_not_build_reference_note` で確認済み）。

## エラー扱い

この feature はファイル名のテキスト解析のみを行う。ファイルアクセスも外部コマンド呼び出しも行わないため、実行時エラーは発生しない想定。

| 状況 | 既存 PoC の動作 |
|---|---|
| `file_name` が `Path` 型のパスである場合 | `Path(file_name).name` でファイル名部分を取り出し、ディレクトリ部分を無視する |
| キーワードが一つもマッチしない場合 | すべてのフラグが `False`、`version_keywords` が空タプル、`channel_hint` が `None` の `MovieAttributes` を返す |
| `movie_flags()` に `None` が渡された場合 | 空文字列を返す（例外を発生させない） |
| `movie_reference_note()` に `None` が渡された場合 | 空文字列を返す（例外を発生させない） |

## 処理概要

### `extract_movie_attributes()`

1. `Path(file_name).name` でファイル名部分のみを取り出す
2. 各キーワードグループ（映画・字幕・吹替・二カ国語・レターボックス・ノーカット/完全版・カット版・WOWOW）について、ファイル名への部分文字列一致（`keyword in name`）でフラグを判定する
3. マッチしたキーワードをリストに記録する
4. `is_wowow` が True の場合に `channel_hint = "WOWOW"` を設定する
5. マッチしたキーワードリストをキーワードグループ処理順のまま `dict.fromkeys(matched)` で重複除去し、タプルに変換して `version_keywords` に格納する
6. 各属性を詰めた `MovieAttributes` を返す

### `movie_flags()`

マッチした属性フラグに対応する表示文字列を収集し、`"/"` で結合して返す。

### `movie_reference_note()`

両属性の `has_movie_signal` を確認し、差分チェック対象の4属性（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）を比較してノートを返す。

## 対象外

| 対象外の処理 | 担当 |
|---|---|
| ファイルパスの走査・ファイル一覧の取得 | `010_scan_files` |
| ffprobe によるメタデータ取得 | `020_extract_metadata` |
| フレーム指紋の生成 | `040_build_fingerprint` |
| 指紋列の比較・候補種別（STRONG/MEDIUM/WEAK 等）の判定 | `050_compare_fingerprints` |
| レポートの整形・出力（CSV/HTML/summary） | `060_generate_report` |
| `extract_movie_attributes()` を呼び出すループ制御 | entrypoint / orchestration |
| 映画属性に基づく候補種別の変更・除外判定 | このコマンドの責務外（`10_overview.md` より参考情報専用） |
| `--verbose` によるログ出力 | entrypoint |
| ファイルの削除・移動・リネーム | このコマンドの責務外 |

## 今回やらないこと

- `src/` 側への移行実装
- キーワードセットの設定ファイル化
- 正規表現マッチへの変更
- 他チャンネルの `channel_hint` 対応の追加

## entrypoint との責務境界

| 責務 | 担当 |
|---|---|
| `extract_movie_attributes()` を呼び出すループ制御 | entrypoint / orchestration |
| `video_file.file_path` をこの feature に渡す | entrypoint / orchestration |
| `movie_flags()` / `movie_reference_note()` の結果をレポートに含める判断 | entrypoint / orchestration または `060_generate_report` |
| ファイル名からのキーワード判定 | 030_extract_movie_attributes（feature 内） |
| `MovieAttributes` の生成 | 030_extract_movie_attributes（feature 内） |
| フラグ表示文字列の生成 | 030_extract_movie_attributes（feature 内） |
| 差分ノートの生成 | 030_extract_movie_attributes（feature 内） |

## 後続 feature との接続

`030_extract_movie_attributes` の出力は、以下のように後続処理で利用される:

| 後続 | 利用内容 |
|---|---|
| entrypoint / orchestration | `extract_movie_attributes()` を各ファイルに対して呼び出す。結果の `MovieAttributes` を `VideoFile` またはそれに相当する構造体に付加する |
| `060_generate_report` | `movie_flags()` の結果を HTML レポートの参考情報として表示する。`movie_reference_note()` の結果をペアの差分ノートとして表示する |

**接続に関する注意:**

- この feature の出力は候補種別（STRONG/MEDIUM/WEAK/IGNORE/REVIEW）の判定に使われない（`10_overview.md` より）
- `movie_reference_note()` はペア単位での呼び出しが必要なため、呼び出しのタイミングは `060_generate_report` または orchestration 側が担当する

## 未決事項

| 項目 | 内容 |
|---|---|
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | `10_overview.md` では「将来的にレポート専用でしか使わないと判断した場合、`060_generate_report` 側に統合する余地がある」とされており、現時点では未確定 |
| `is_cut` と `is_uncut` が同時に True になるケースの扱い | 既存 PoC では排他していない（両方のキーワードがファイル名に含まれれば両方 True になる）。仕様として許容するかどうかは未決 |
| `has_movie_signal` の定義の妥当性 | `is_movie=False` でも `version_keywords` が空でなければ True になる（例: WOWOW キーワードのみ含むファイル名）。この判定条件が仕様として適切かどうかは未決 |
| `channel_hint` が WOWOW のみ対応している理由 | 既存 PoC で WOWOW 以外のチャンネルが `channel_hint` に対応していない理由・意図は未確認 |

## 後続作業

1. この `20_spec.md` を人間がレビューする
2. 必要に応じて `20_spec.md` を修正する
3. `030_extract_movie_attributes` と `060_generate_report` の統合判断を行う（`10_overview.md` 未決事項参照）
4. `21_design.md` を作成する（`MovieAttributes` データクラス設計・各関数の設計・モジュール配置）
5. `22_flow.md` を作成する（呼び出しフロー・キーワードマッチ処理の流れ）
6. `23_test_plan.md` を作成する（各属性のマッチ・非マッチ・複数マッチ・`None` 入力・パス渡しの扱いを確認する観点）

## レビュー観点

- 要件があいまいすぎないこと
- 入力と出力が明確であること
- 正常系と異常系が想像できること
- 今回やらないことが明記されていること
- 単体試験までの範囲に収まっていること
- `original/` 配下の変更が含まれていないこと
- entrypoint との責務境界が明確であること
- 後続 feature との接続が説明できること
- 映画属性が候補種別（STRONG/MEDIUM/WEAK 等）の判定に使われないことが明記されていること
- `060_generate_report` との統合可能性が未決として残されていること

## 補足

- この feature は外部コマンド・外部ライブラリへの依存がない。Python 標準ライブラリ（`pathlib`）のみで動作する
- キーワードマッチングは大文字・小文字を区別する部分文字列一致（`in` 演算子）。正規表現は使用していない
- `version_keywords` のキーワードの順序はファイル名内の出現位置ではなく、キーワードグループの処理順（MOVIE → SUBTITLED → DUBBED → BILINGUAL → LETTERBOX → UNCUT → CUT → WOWOW）およびグループ内のキーワードタプル順に従う。重複は `dict.fromkeys(matched)` により除去される
- 単体テストは外部モックなしで実施可能（ファイル名文字列を直接渡すだけでよい）
- `movie_reference_note()` がレターボックス差分を無視することは、既存 PoC テスト（`test_letterbox_alone_does_not_build_reference_note`）で確認済み。設計意図は未確認
