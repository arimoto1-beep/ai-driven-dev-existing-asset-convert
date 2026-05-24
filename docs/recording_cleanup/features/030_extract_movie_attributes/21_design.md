# 030_extract_movie_attributes 設計

## 目的

動画ファイルのファイル名からキーワード部分文字列一致で映画属性を抽出し、`MovieAttributes` を返す。

外部コマンド・外部ライブラリへの依存なし。例外を発生させない。出力は HTML レポートの参考情報表示専用として使われ、候補種別判定には使われない。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
- `original/recording_cleanup_poc/tests/test_movie_rules.py`
- `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md`

---

## モジュール構成

| ファイル | パス |
|---|---|
| 実装ファイル | `src/recording_cleanup/features/movie_rules.py` |
| テストファイル | `tests/recording_cleanup/features/test_movie_rules.py` |

既存 PoC の `recording_cleanup/movie_rules.py` を踏まえ、実装ファイル名は `movie_rules.py` とする（番号プレフィックスは付けない）。

---

## データ構造

### MovieAttributes

```python
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class MovieAttributes:
    is_movie: bool
    is_subtitled: bool
    is_dubbed: bool
    is_bilingual: bool
    is_letterbox: bool
    is_uncut: bool
    is_cut: bool
    is_wowow: bool
    channel_hint: str | None
    version_keywords: tuple[str, ...]

    @property
    def has_movie_signal(self) -> bool:
        return self.is_movie or bool(self.version_keywords) or self.channel_hint is not None
```

- `@dataclass(frozen=True)` にする（生成後の値変更を防ぐ）
- すべてのフィールドは位置引数（デフォルト値なし）
- `has_movie_signal` はプロパティとして定義する（フィールドではない）

### `has_movie_signal` の判定条件

| 条件 | 返値 |
|---|---|
| `is_movie` が True | True |
| `version_keywords` が空でない | True |
| `channel_hint` が `None` でない | True |
| 上記のいずれにも該当しない | False |

`is_movie=False` でも、WOWOW キーワードだけ含む場合は `version_keywords` に "WOWOW" が入るため `has_movie_signal=True` になる点に注意する（仕様として維持する）。

### `version_keywords` の順序保証

`version_keywords` の要素順序は、**ファイル名内の出現位置ではなく**、以下の順に従う（25_review_result.md B-1 反映）。

1. キーワードグループの処理順: `MOVIE_KEYWORDS → SUBTITLED_KEYWORDS → DUBBED_KEYWORDS → BILINGUAL_KEYWORDS → LETTERBOX_KEYWORDS → UNCUT_KEYWORDS → CUT_KEYWORDS → WOWOW_KEYWORDS`
2. 各グループ内ではキーワードタプルの宣言順

重複は `dict.fromkeys(matched)` により除去する。マッチがない場合は空タプル `()` になる。

---

## 定数設計

既存 PoC の定数をそのまま引き継ぐ。変更しない。

```python
MOVIE_KEYWORDS:    tuple[str, ...] = ("映画_", "シネマ", "映画「")
SUBTITLED_KEYWORDS: tuple[str, ...] = ("字幕", "字幕版", "字幕スーパー")
DUBBED_KEYWORDS:    tuple[str, ...] = ("吹替", "吹替版", "日本語吹替")
BILINGUAL_KEYWORDS: tuple[str, ...] = ("二カ国語", "二か国語")
LETTERBOX_KEYWORDS: tuple[str, ...] = ("レターボックス",)
UNCUT_KEYWORDS:     tuple[str, ...] = ("ノーカット", "完全版")
CUT_KEYWORDS:       tuple[str, ...] = ("カット版",)
WOWOW_KEYWORDS:     tuple[str, ...] = ("WOWOW", "ＷＯＷＯＷ")

TEXT_DIFF_NOTE: str = "文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"
```

- キーワードセットの設定ファイル化は行わない
- 正規表現化は行わない
- WOWOW_KEYWORDS には全角・半角の両方が含まれる

---

## 関数設計

### 関数一覧

| 関数名 | 種別 | 役割 |
|---|---|---|
| `extract_movie_attributes()` | 公開 | ファイル名からキーワードマッチで `MovieAttributes` を生成する |
| `movie_flags()` | 公開 | `MovieAttributes` を "/" 区切りの表示文字列に変換する |
| `movie_reference_note()` | 公開 | 2つの `MovieAttributes` を比較し差分ノートを返す |
| `_matches_any()` | 内部 | 名前にいずれかのキーワードが含まれるかを判定し、matched リストに記録する |

---

### `extract_movie_attributes()`

- **シグネチャ**: `extract_movie_attributes(file_name: str | Path) -> MovieAttributes`
- **入力**:
  - `file_name`: ファイル名またはファイルパス。`str` / `Path` 両方を受け入れる
- **出力**: `MovieAttributes`（例外なし）
- **例外**: 発生させない

**処理概要:**

1. `Path(file_name).name` でファイル名部分のみを取り出す
2. 空のリスト `matched: list[str]` を用意する
3. 各キーワードグループを以下の順で `_matches_any()` に渡し、フラグを取得する。各呼び出しで matched リストに一致キーワードが追記される
   - `MOVIE_KEYWORDS` → `is_movie`
   - `SUBTITLED_KEYWORDS` → `is_subtitled`
   - `DUBBED_KEYWORDS` → `is_dubbed`
   - `BILINGUAL_KEYWORDS` → `is_bilingual`
   - `LETTERBOX_KEYWORDS` → `is_letterbox`
   - `UNCUT_KEYWORDS` → `is_uncut`
   - `CUT_KEYWORDS` → `is_cut`
   - `WOWOW_KEYWORDS` → `is_wowow`
4. `channel_hint = "WOWOW" if is_wowow else None` で channel_hint を決定する
5. `tuple(dict.fromkeys(matched))` で重複除去して `version_keywords` を生成する
6. 全フィールドを詰めた `MovieAttributes` を返す

**境界値の扱い:**

| 入力 | 動作 |
|---|---|
| ディレクトリパスを含む `Path` 型 | `Path(file_name).name` でファイル名部分のみを使用する |
| キーワードが一切マッチしない | すべてのフラグが `False`、`version_keywords=()`, `channel_hint=None` の `MovieAttributes` を返す |

---

### `_matches_any()`（内部ヘルパー）

- **シグネチャ**: `_matches_any(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool`
- **役割**: `name` にいずれかのキーワードが含まれるかを判定し、一致したキーワードを `matched` に追記する
- **入力**:
  - `name`: 判定対象の文字列（ファイル名）
  - `keywords`: 検索するキーワードのタプル
  - `matched`: 一致したキーワードを蓄積するリスト（破壊的変更あり・呼び出し側から渡す）
- **出力**: `True`（1つ以上マッチ） / `False`（1つもマッチしない）
- **マッチ方式**: `keyword in name`（部分文字列一致・大文字小文字区別あり）

---

### `movie_flags()`

- **シグネチャ**: `movie_flags(attributes: MovieAttributes | None) -> str`
- **入力**: `MovieAttributes` または `None`
- **出力**: "/" 区切りの表示文字列
- **例外**: 発生させない

**処理概要:**

1. `attributes is None` の場合は `""` を返す
2. 以下の順でフラグが True の属性の表示文字列を収集する

| 属性 | 表示文字列 |
|---|---|
| `is_movie` | `"映画"` |
| `is_subtitled` | `"字幕"` |
| `is_dubbed` | `"吹替"` |
| `is_bilingual` | `"二カ国語"` |
| `is_letterbox` | `"レターボックス"` |
| `is_uncut` | `"ノーカット/完全版"` |
| `is_cut` | `"カット版"` |
| `is_wowow` | `"WOWOW"` |

3. `channel_hint` が存在し、かつ収集済みの表示文字列リストに含まれていない場合に末尾に追記する
4. `"/".join(flags)` で結合して返す。マッチがない場合は `""` を返す

**注意:** `is_wowow=True` のとき "WOWOW" が追加され、`channel_hint="WOWOW"` も同値のため、ステップ3の `not in` 条件により channel_hint は重複追加されない。

**テスト補強が必要な点（25_review_result.md B-2 反映）:**

`movie_flags()` は既存テスト（`test_movie_rules.py`）でカバーされていない。`23_test_plan.md` で以下の観点を追加する。

- 各属性が True のみ/複数の組み合わせ時の表示文字列と "/" 区切り
- `None` 入力時に空文字列が返ること
- マッチがない場合（全フラグ False）に空文字列が返ること
- `channel_hint` が flags に含まれていない場合・含まれている場合の出力

---

### `movie_reference_note()`

- **シグネチャ**: `movie_reference_note(left: MovieAttributes | None, right: MovieAttributes | None) -> str`
- **入力**: 比較する2つの `MovieAttributes`（どちらも `None` になり得る）
- **出力**: 差分ノート文字列 または 空文字列
- **例外**: 発生させない

**返値の決定ロジック:**

| 条件 | 返値 |
|---|---|
| `left is None` または `right is None` | `""` |
| `not (left.has_movie_signal or right.has_movie_signal)` | `""` |
| 以下4属性のいずれかが左右で異なる: `is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow` | `TEXT_DIFF_NOTE` |
| 上記4属性がすべて一致する | `""` |

**設計上の注意点:**

- `is_letterbox` の差分は返値に影響しない（意図的な設計として維持する。テスト `test_letterbox_alone_does_not_build_reference_note` で確認済み）
- `is_uncut`・`is_cut`・`is_movie`・`is_bilingual` の `is_bilingual` は差分対象に含まれる
  - ※ 上記を整理すると差分対象は `is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow` の4属性のみ
- `has_movie_signal` の評価: `left.has_movie_signal or right.has_movie_signal` が False の場合のみ早期リターン。どちらか一方でも True であれば差分チェックへ進む

---

## エラー処理方針

- この feature はファイル名のテキスト解析のみを行う
- 外部コマンド・外部ライブラリ・ファイルアクセスへの依存がない
- 例外は発生しない想定。`try/except` は不要
- `None` 入力（`movie_flags(None)`・`movie_reference_note(None, ...)` 等）は早期リターンで対応する

---

## 責務境界

| 責務 | 担当 |
|---|---|
| `extract_movie_attributes()` を呼び出すループ制御 | entrypoint / orchestration |
| `video_file.file_path` を引数に渡す | entrypoint / orchestration |
| `movie_flags()` / `movie_reference_note()` の結果をレポートに含める判断 | entrypoint / orchestration または `060_generate_report` |
| ファイル名からのキーワード判定 | この feature（030_extract_movie_attributes） |
| `MovieAttributes` の生成 | この feature |
| フラグ表示文字列の生成 | この feature |
| 差分ノートの生成 | この feature |

---

## 共通化候補

共通化は実装指示ではなく、レビュー対象の提案として扱います。
候補がある場合も、人間レビュー前に `src/common/` へ切り出しません。

- **候補となる処理**: なし（この feature は標準ライブラリのみで完結し、他 feature との処理の重複はない）
- **現時点で共通化すべきかどうか**: 候補として記録するものなし

---

## 対象外

| 対象外の処理 | 担当 |
|---|---|
| ファイルパスの走査・ファイル一覧の取得 | `010_scan_files` |
| ffprobe によるメタデータ取得 | `020_extract_metadata` |
| フレーム指紋の生成 | `040_build_fingerprint` |
| 指紋列の比較・候補種別判定 | `050_compare_fingerprints` |
| レポートの整形・出力（CSV/HTML/summary） | `060_generate_report` |
| ループ制御・設定ファイル読み込み | entrypoint |
| `--verbose` によるログ出力 | entrypoint |
| ファイルの削除・移動・リネーム | このコマンドの責務外 |
| 実装改善・リファクタリング | 今回は対象外 |
| テストコード作成 | `23_test_plan.md` 以降 |

---

## 今回やらないこと

- 実装コード（`src/` 側のファイル）の作成
- テストコード（`tests/` 側のファイル）の作成
- `original/` 配下の変更
- 既存 PoC の改善・リファクタリング
- 正規表現化
- キーワードセットの設定ファイル化
- `channel_hint` の対象チャンネルの追加
- `is_cut` / `is_uncut` の排他制御
- `22_flow.md`・`23_test_plan.md`・`24_review_checklist.md` の作成

---

## 未決事項

| 項目 | 内容 |
|---|---|
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | `10_overview.md` では「将来的にレポート専用でしか使わないと判断した場合、`060_generate_report` 側に統合する余地がある」とされており、現時点では未確定 |
| `is_cut` と `is_uncut` が同時に True になるケースの仕様許容 | 既存 PoC では排他していない。仕様として許容するかどうかは未決 |
| `has_movie_signal` の定義の妥当性 | `is_movie=False` でも `version_keywords` が空でなければ True になる（例: WOWOW キーワードのみ）。この判定条件が仕様として適切かどうかは未決 |
| `channel_hint` が WOWOW のみ対応している理由 | 既存 PoC で WOWOW 以外が対応していない理由・意図は未確認 |

---

## 実装時の注意点

- `MovieAttributes` は `frozen=True` のため、生成後のフィールド変更はできない
- `_matches_any()` は `matched` リストへの **破壊的変更**（`extend`）を持つ。呼び出し側で `matched = []` を初期化してから渡すこと
- `version_keywords` の順序はファイル名内の出現位置ではなく、`_matches_any()` の呼び出し順（グループ処理順）に従う。実装でグループの呼び出し順を変えると順序が変わるため、呼び出し順は既存 PoC 通りに維持する
- `dict.fromkeys(matched)` は Python 3.7+ で挿入順を保証する。CPython 3.6+ でも同様だが、仕様として 3.7+ の保証に依存する形で実装する
- `movie_flags()` の `channel_hint` の重複チェック（`channel_hint not in flags`）は、現在 `is_wowow=True` → `channel_hint="WOWOW"` → "WOWOW" が flags に既にある、という1パターンしか発生しないが、既存 PoC の挙動として維持する
- `from __future__ import annotations` を使う場合、`str | Path` の型ヒントは Python 3.9 以下でも動作する

---

## レビュー観点

- `MovieAttributes` のフィールド・型・`frozen=True` が `20_spec.md` と一致していること
- `has_movie_signal` の判定条件がソースと一致していること
- `extract_movie_attributes()` が例外を発生させない設計になっていること
- `version_keywords` の順序がキーワードグループ処理順（ファイル名内出現位置ではない）として設計されていること
- `_matches_any()` の破壊的変更（matched リストへの extend）が明記されていること
- `movie_flags()` の表示文字列の順序・"/".join・`channel_hint` の重複チェックが設計に含まれていること
- `movie_reference_note()` の差分対象が4属性（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）であること
- `is_letterbox` 差分が `movie_reference_note()` の対象外であることが設計に含まれていること
- entrypoint のループ制御がこの feature に含まれていないこと
- 共通化候補が提案にとどまっていること（実装指示になっていないこと）

---

## 後続作業

1. この `21_design.md` を人間がレビューする
2. 必要に応じて `21_design.md` を修正する
3. `22_flow.md` を作成する（`extract_movie_attributes()` のキーワードグループ処理フロー・`movie_flags()` / `movie_reference_note()` の呼び出しフロー）
4. `23_test_plan.md` を作成する。特に `movie_flags()` のテスト観点を補強する（既存テストが不足しているため）
5. `24_review_checklist.md` を作成する

---

## 補足

- この feature は Python 標準ライブラリ（`pathlib`・`dataclasses`）のみで実装できる。外部ライブラリへの依存はない
- 単体テストは外部モックなしで実施可能（ファイル名文字列を直接渡すだけでよい）
- `movie_reference_note()` がレターボックス差分を無視することは、既存 PoC テスト（`test_letterbox_alone_does_not_build_reference_note`）で確認済み。設計意図は未確認だが、既存 PoC の挙動として維持する
