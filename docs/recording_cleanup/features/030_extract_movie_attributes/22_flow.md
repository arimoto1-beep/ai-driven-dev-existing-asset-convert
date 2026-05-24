# 030_extract_movie_attributes 呼び出しフロー

## 目的

`extract_movie_attributes()` / `movie_flags()` / `movie_reference_note()` の呼び出し経路と内部処理フローを整理する。

特に以下を明確にする。

- entrypoint から `extract_movie_attributes()` がどう呼ばれるか
- 8キーワードグループの処理順と `matched` リストへの蓄積
- `version_keywords` の順序がファイル名内の出現位置ではなくキーワードグループ処理順であること
- `_matches_any()` の `matched` リストへの破壊的変更（`extend`）
- `movie_flags()` / `movie_reference_note()` の呼び出しタイミングがこの feature の責務外であること
- `movie_reference_note()` の差分対象が4属性のみ（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）であること

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
- `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/26_design_review_result.md`（B-1 反映）

---

## 全体フロー

### entrypoint からの呼び出し

```text
entrypoint / orchestration
│
├─ 010_scan_files が返した VideoFile リストをループする
│   │
│   └─ extract_movie_attributes(video_file.file_path)
│                                  ↓
│                          MovieAttributes を受け取る
│                          └─ VideoFile またはそれに相当する構造体に付加する
│
└─ movie_flags() / movie_reference_note() の呼び出しは
    entrypoint / orchestration または 060_generate_report の責務
    （この feature の責務外）
```

**注意:**

- entrypoint のループ構造・ファイル分類ロジックはこの feature の責務外。このフローは接続のみを示す
- この feature の出力は候補種別（STRONG/MEDIUM/WEAK 等）の判定には使われない。HTML レポートの参考情報表示専用
- `movie_flags()` / `movie_reference_note()` の呼び出しタイミングは entrypoint / orchestration または `060_generate_report` が決定する

### 各公開関数の関係

```text
extract_movie_attributes(file_path)
    └─ MovieAttributes を返す
         │
         ├─ movie_flags(attributes)
         │      └─ "/" 区切り表示文字列を返す（レポート用）
         │
         └─ movie_reference_note(left_attrs, right_attrs)
                └─ 差分ノート文字列を返す（ペア比較用）
```

3つの公開関数は独立して呼び出せる。`movie_flags()` / `movie_reference_note()` は `extract_movie_attributes()` の結果を受け取るが、呼び出しタイミングはこの feature が制御しない。

---

## extract_movie_attributes() 内部フロー

### フロー図

```text
extract_movie_attributes(file_name: str | Path)
│
├─ [1] Path(file_name).name でファイル名部分だけを取得する
│
├─ [2] matched: list[str] = [] を初期化する
│
├─ [3] 8グループをこの順で _matches_any() に渡す
│   │
│   ├─ MOVIE_KEYWORDS     → is_movie     / matched に追記
│   ├─ SUBTITLED_KEYWORDS → is_subtitled / matched に追記
│   ├─ DUBBED_KEYWORDS    → is_dubbed    / matched に追記
│   ├─ BILINGUAL_KEYWORDS → is_bilingual / matched に追記
│   ├─ LETTERBOX_KEYWORDS → is_letterbox / matched に追記
│   ├─ UNCUT_KEYWORDS     → is_uncut     / matched に追記
│   ├─ CUT_KEYWORDS       → is_cut       / matched に追記
│   └─ WOWOW_KEYWORDS     → is_wowow     / matched に追記
│
├─ [4] channel_hint = "WOWOW" if is_wowow else None
│
├─ [5] version_keywords = tuple(dict.fromkeys(matched))
│       ★ 順序はグループ処理順（ファイル名内の出現位置ではない）
│
└─ [6] MovieAttributes(...) を生成して返す（例外なし）
```

### 詳細フロー

#### 1. ファイル名取得

```python
name = Path(file_name).name
```

| 入力 | 動作 |
|---|---|
| `"映画_サンプル.ts"` | `"映画_サンプル.ts"` をそのまま使用 |
| `Path("/data/録画/映画_サンプル.ts")` | `"映画_サンプル.ts"` を取り出す（ディレクトリ部分を除去） |
| `"/data/録画/映画_サンプル.ts"`（str 型フルパス） | `"映画_サンプル.ts"` を取り出す |

#### 2. matched リストの初期化

```python
matched: list[str] = []
```

このリストは8グループ全体で共有する。各 `_matches_any()` 呼び出しでマッチしたキーワードが `extend` により追記される。

#### 3. 8グループの順次処理

8グループを以下の順で処理する。**この呼び出し順が `version_keywords` の順序を決定する。**

```python
is_movie     = _matches_any(name, MOVIE_KEYWORDS,     matched)
is_subtitled = _matches_any(name, SUBTITLED_KEYWORDS, matched)
is_dubbed    = _matches_any(name, DUBBED_KEYWORDS,    matched)
is_bilingual = _matches_any(name, BILINGUAL_KEYWORDS, matched)
is_letterbox = _matches_any(name, LETTERBOX_KEYWORDS, matched)
is_uncut     = _matches_any(name, UNCUT_KEYWORDS,     matched)
is_cut       = _matches_any(name, CUT_KEYWORDS,       matched)
is_wowow     = _matches_any(name, WOWOW_KEYWORDS,     matched)
```

各グループの定数:

| 定数名 | キーワード |
|---|---|
| `MOVIE_KEYWORDS` | `"映画_"`, `"シネマ"`, `"映画「"` |
| `SUBTITLED_KEYWORDS` | `"字幕"`, `"字幕版"`, `"字幕スーパー"` |
| `DUBBED_KEYWORDS` | `"吹替"`, `"吹替版"`, `"日本語吹替"` |
| `BILINGUAL_KEYWORDS` | `"二カ国語"`, `"二か国語"` |
| `LETTERBOX_KEYWORDS` | `"レターボックス"` |
| `UNCUT_KEYWORDS` | `"ノーカット"`, `"完全版"` |
| `CUT_KEYWORDS` | `"カット版"` |
| `WOWOW_KEYWORDS` | `"WOWOW"`, `"ＷＯＷＯＷ"` |

#### 4. channel_hint の決定

```python
channel_hint = "WOWOW" if is_wowow else None
```

`is_wowow=True` のときのみ `"WOWOW"` を設定する。それ以外は `None`。

#### 5. version_keywords の生成 ★

```python
version_keywords = tuple(dict.fromkeys(matched))
```

**順序保証（重要）:**

`version_keywords` の要素順序は、**ファイル名内の出現位置ではなく**、以下の順に従う。

1. キーワードグループの処理順: `MOVIE → SUBTITLED → DUBBED → BILINGUAL → LETTERBOX → UNCUT → CUT → WOWOW`
2. 各グループ内ではキーワードタプルの宣言順

| 規則 | 内容 |
|---|---|
| 順序の根拠 | `_matches_any()` の呼び出し順（キーワードグループ処理順） |
| グループ内の順序 | キーワードタプルの宣言順 |
| ファイル名内の出現位置には依存しない | 例: "字幕版" が "映画_" よりファイル名の前に現れていても `version_keywords` では `"映画_"` が先になる |
| 重複除去 | `dict.fromkeys(matched)` により除去（Python 3.7+ で挿入順を保証） |
| マッチなし | 空タプル `()` になる |

**例:**

ファイル名: `"字幕版_映画_サンプル.ts"` （"字幕版" が "映画_" より前に出現）

```text
→ version_keywords = ("映画_", "字幕版")
  ← グループ処理順（MOVIE → SUBTITLED）で決まる
  ← ファイル名内の出現位置は関係しない
```

#### 6. MovieAttributes 生成

全フィールドを詰めた `MovieAttributes` を返す（例外なし）。

---

## _matches_any() 内部フロー

```text
_matches_any(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool
│
├─ keywords を先頭から順に走査する
│   └─ 各 keyword について keyword in name を判定する
│       └─ True なら found リストに追加する
│
├─ found を matched に extend する  ★ 破壊的変更
│
└─ bool(found) を返す
    ├─ found が空でなければ True
    └─ found が空なら False
```

```python
def _matches_any(name: str, keywords: tuple[str, ...], matched: list[str]) -> bool:
    found = [keyword for keyword in keywords if keyword in name]
    matched.extend(found)
    return bool(found)
```

| 項目 | 内容 |
|---|---|
| マッチ方式 | `keyword in name`（部分文字列一致） |
| 大文字・小文字 | 区別する（`"WOWOW"` と `"wowow"` は別扱い） |
| 正規表現 | 使わない |
| `matched` への変更 | **破壊的変更（extend）あり**。呼び出し元から渡したリストが変更される |
| 複数マッチ | グループ内で複数キーワードがマッチした場合、すべて `found` → `matched` に追加される |

---

## movie_flags() 内部フロー

```text
movie_flags(attributes: MovieAttributes | None) -> str
│
├─ attributes is None → "" を返す
│
├─ flags: list[str] = [] を初期化する
│
├─ 以下の順で属性を確認し、True の場合に表示文字列を flags に追加する
│   ├─ is_movie      → "映画"
│   ├─ is_subtitled  → "字幕"
│   ├─ is_dubbed     → "吹替"
│   ├─ is_bilingual  → "二カ国語"
│   ├─ is_letterbox  → "レターボックス"
│   ├─ is_uncut      → "ノーカット/完全版"
│   ├─ is_cut        → "カット版"
│   └─ is_wowow      → "WOWOW"
│
├─ channel_hint が存在し、かつ flags にまだ含まれていない場合 → 末尾に追加する
│   └─ ★ is_wowow=True のとき "WOWOW" は既に flags にあるため、
│         channel_hint="WOWOW" は重複追加されない（not in チェックで除外）
│
└─ "/".join(flags) を返す
    └─ flags が空の場合は "" を返す（"/".join([]) == ""）
```

**属性→表示文字列 対応表:**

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

**出力例:**

| 入力 | 出力 |
|---|---|
| `is_movie=True, is_subtitled=True`、他 False | `"映画/字幕"` |
| `is_wowow=True`（`channel_hint="WOWOW"`）、他 False | `"WOWOW"`（重複なし） |
| すべて False、`channel_hint=None` | `""` |
| `attributes=None` | `""` |

**テスト補強が必要な点（25_review_result.md B-2 反映）:**

`movie_flags()` は既存テスト（`test_movie_rules.py`）でカバーされていない。`23_test_plan.md` で以下の観点を追加する。

- 各属性が True のみ / 複数の組み合わせ時の表示文字列と "/" 区切り
- `None` 入力時に空文字列が返ること
- マッチがない場合（全フラグ False）に空文字列が返ること
- `channel_hint` が flags に含まれていない場合・含まれている場合の出力

---

## movie_reference_note() 内部フロー

```text
movie_reference_note(left: MovieAttributes | None, right: MovieAttributes | None) -> str
│
├─ [1] left is None または right is None → "" を返す
│
├─ [2] not (left.has_movie_signal or right.has_movie_signal) → "" を返す
│       （両方とも映画シグナルがない場合）
│
├─ [3] 以下4属性の差分を確認する  ★ 差分対象は4属性のみ
│       ├─ is_subtitled: 左右で異なるか
│       ├─ is_dubbed:    左右で異なるか
│       ├─ is_bilingual: 左右で異なるか
│       └─ is_wowow:     左右で異なるか
│
├─ いずれかが異なる → TEXT_DIFF_NOTE を返す
│
└─ すべて一致 → "" を返す
```

**差分対象と差分対象外の整理（26_design_review_result.md B-1 反映）:**

| 属性 | 差分対象か |
|---|---|
| `is_subtitled` | ✓ **差分対象** |
| `is_dubbed` | ✓ **差分対象** |
| `is_bilingual` | ✓ **差分対象** |
| `is_wowow` | ✓ **差分対象** |
| `is_letterbox` | ✗ **差分対象外** — `is_letterbox` の差分は返値に影響しない |
| `is_uncut` | ✗ **差分対象外** |
| `is_cut` | ✗ **差分対象外** |
| `is_movie` | ✗ **差分対象外** |

**差分対象外の説明:**

- `is_letterbox` の差分は返値に影響しない（意図的な設計として維持。既存テスト `test_letterbox_alone_does_not_build_reference_note` で確認済み）
- `is_uncut`・`is_cut`・`is_movie` の差分も返値に影響しない

**TEXT_DIFF_NOTE の値:**

```text
"文字情報上の差分あり。映像は近いが、字幕/吹替/放送局差の可能性があるため要確認"
```

**has_movie_signal の評価タイミング:**

`left.has_movie_signal or right.has_movie_signal` の評価: **どちらか一方でも True** であれば差分チェックへ進む。両方 False の場合のみ早期リターン。

```text
has_movie_signal = is_movie or bool(version_keywords) or channel_hint is not None
```

---

## 分岐・境界値フロー

### extract_movie_attributes() の境界値

| 入力 | 動作 |
|---|---|
| キーワードが一切マッチしない | すべてフラグ `False`、`version_keywords=()`、`channel_hint=None` の `MovieAttributes` を返す |
| ディレクトリパスを含む `Path` 型 | `Path(file_name).name` でファイル名部分のみを使用 |
| `str` 型のフルパス | `Path(file_name).name` でファイル名部分のみを使用 |

### movie_flags() の境界値

| 入力 | 動作 |
|---|---|
| `None` | `""` を返す |
| 全フラグ `False`、`channel_hint=None` | `""` を返す |
| `is_wowow=True`（`channel_hint="WOWOW"`） | `"WOWOW"` を1回だけ含む（重複なし） |

### movie_reference_note() の境界値

| 入力 | 動作 |
|---|---|
| `left=None` | `""` を返す |
| `right=None` | `""` を返す |
| 両方とも `has_movie_signal=False` | `""` を返す |
| 片方だけ `has_movie_signal=True` | 差分チェックへ進む |
| `is_letterbox` だけが左右で異なる | `""` を返す（差分対象外） |
| `is_subtitled` が左右で異なる | `TEXT_DIFF_NOTE` を返す |
| 4属性すべて左右で一致 | `""` を返す |

---

## 責務の分担

| 関数名 | 責務 |
|---|---|
| `extract_movie_attributes()` | ファイル名キーワードマッチ・`MovieAttributes` 生成 |
| `movie_flags()` | `MovieAttributes` → "/" 区切り表示文字列への変換 |
| `movie_reference_note()` | 2つの `MovieAttributes` の差分チェック・差分ノート生成 |
| `_matches_any()` | 単一グループのキーワードマッチ・`matched` リストへの追記 |
| entrypoint / orchestration | ループ制御・`video_file.file_path` の引き渡し・`movie_flags()` / `movie_reference_note()` の呼び出し判断 |

---

## entrypoint との境界

| 処理 | 担当 |
|---|---|
| `extract_movie_attributes()` を複数ファイルに対してループ呼び出しする | entrypoint / orchestration |
| `video_file.file_path` を引数に渡す | entrypoint / orchestration |
| `MovieAttributes` を `VideoFile` または構造体に付加する | entrypoint / orchestration |
| `movie_flags()` の呼び出しタイミングを決定する | entrypoint / orchestration または `060_generate_report` |
| `movie_reference_note()` のペア単位の呼び出しを管理する | entrypoint / orchestration または `060_generate_report` |
| ファイル名からのキーワード判定 | この feature（030_extract_movie_attributes） |
| `MovieAttributes` の生成 | この feature |
| フラグ表示文字列の生成 | この feature |
| 差分ノートの生成 | この feature |

---

## 後続 feature への接続

`extract_movie_attributes()` が返した `MovieAttributes` は次のように使われる。

| 後続 | 利用内容 |
|---|---|
| entrypoint / orchestration | 各ファイルの `MovieAttributes` を `VideoFile` またはそれに相当する構造体に付加する |
| `060_generate_report` | `movie_flags()` の結果を HTML レポートの参考情報として表示する。`movie_reference_note()` の結果をペアの差分ノートとして表示する |

**接続に関する注意:**

- この feature の出力は候補種別（STRONG/MEDIUM/WEAK/IGNORE/REVIEW）の判定には使われない
- `movie_reference_note()` はペア単位での呼び出しが必要なため、呼び出しタイミングの管理は `060_generate_report` または orchestration が担う
- `030_extract_movie_attributes` と `060_generate_report` の統合判断は未決（未決事項参照）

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
| 候補種別判定への映画属性の利用 | このコマンドの責務外 |
| 正規表現化 | 今回は対象外 |
| キーワードセットの設定ファイル化 | 今回は対象外 |
| `channel_hint` の対象チャンネルの追加 | 今回は対象外 |
| `is_cut` / `is_uncut` の排他制御 | 今回は対象外 |
| 実装コードの作成 | `src/` 側への移行は実装フェーズで行う |
| テストコードの作成 | `23_test_plan.md` 以降 |

---

## 実装時の注意点

- `_matches_any()` は `matched` リストへの**破壊的変更**（`extend`）を持つ。呼び出し側で `matched = []` を初期化してから渡すこと
- `version_keywords` の順序はファイル名内の出現位置ではなく、`_matches_any()` の呼び出し順（グループ処理順）に従う。実装でグループの呼び出し順を変えると順序が変わるため、呼び出し順は既存 PoC 通りに維持する
- `dict.fromkeys(matched)` は Python 3.7+ で挿入順を保証する。順序保証に依存するため、CPython 3.6 以下での動作は対象外
- `movie_flags()` の `channel_hint` 重複チェック（`channel_hint not in flags`）は、現在 `is_wowow=True` → `channel_hint="WOWOW"` → `"WOWOW"` が flags に既にある1パターンしか発生しないが、既存 PoC の挙動として維持する
- `movie_reference_note()` の差分対象は4属性（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）のみ。`is_letterbox`・`is_uncut`・`is_cut`・`is_movie` は差分チェックに含めない
- `MovieAttributes` は `frozen=True` のため、生成後のフィールド変更はできない
- `from __future__ import annotations` を使う場合、`str | Path` の型ヒントは Python 3.9 以下でも動作する

---

## レビュー観点

- `extract_movie_attributes()` の8グループ処理順が既存 PoC と一致していること
- `version_keywords` の順序説明が「ファイル名内の出現位置ではなく、グループ処理順」として記載されていること
- `_matches_any()` の `matched` への破壊的変更（`extend`）が明記されていること
- `movie_reference_note()` の差分対象が4属性のみ（`is_subtitled`・`is_dubbed`・`is_bilingual`・`is_wowow`）であること
- `is_letterbox`・`is_uncut`・`is_cut`・`is_movie` が差分対象外であることが明記されていること
- `movie_flags()` / `movie_reference_note()` の呼び出しタイミングがこの feature の責務外であることが明記されていること
- 候補種別判定に使わないことが明記されていること
- entrypoint のループ制御がこの feature に含まれていないこと

---

## 未決事項

| 項目 | 内容 |
|---|---|
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | `10_overview.md` では「将来的にレポート専用でしか使わないと判断した場合、`060_generate_report` 側に統合する余地がある」とされており、現時点では未確定 |
| `is_cut` と `is_uncut` が同時に True になるケースの仕様許容 | 既存 PoC では排他していない。仕様として許容するかどうかは未決 |
| `has_movie_signal` の定義の妥当性 | `is_movie=False` でも `version_keywords` が空でなければ True になる（例: WOWOW キーワードのみ）。この判定条件が仕様として適切かどうかは未決 |
| `channel_hint` が WOWOW のみ対応している理由 | 既存 PoC で WOWOW 以外が対応していない理由・意図は未確認 |

---

## 後続作業

1. この `22_flow.md` を人間がレビューする
2. 必要に応じて `22_flow.md` を修正する
3. `23_test_plan.md` を作成する（特に `movie_flags()` のテスト観点を補強する。既存テストが不足しているため）
4. `24_review_checklist.md` を作成する

---

## 補足

- この feature の全関数は例外を発生させない。呼び出し元は常に `MovieAttributes` または `str` を受け取れる
- 単体テストは外部モックなしで実施可能（ファイル名文字列を直接渡すだけでよい）
- Python 標準ライブラリ（`pathlib`・`dataclasses`）のみで実装できる。外部ライブラリへの依存はない
