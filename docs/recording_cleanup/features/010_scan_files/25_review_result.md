# 010_scan_files 仕様レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/010_scan_files/20_spec.md`
- 参照ファイル:
  - `original/recording_cleanup_poc/recording_cleanup/scanner.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`

---

## 総合判定

**GO**

`scanner.py` の実装と完全に整合しており、`10_overview.md` の方針に沿っている。入力・出力・エラー扱い・entrypoint 境界・後続 feature との接続がいずれも明確に記述されている。以下の B・C 指摘はあるが、`21_design.md` 作成を阻害する問題ではない。

---

## 良い点

- `VideoFile` の4フィールド（`file_path`・`file_name`・`file_size`・`modified_time`）が `scanner.py` の `@dataclass` 定義と完全一致している
- デフォルト拡張子（`.ts` / `.mp4` / `.mkv` / `.m2ts`）が `DEFAULT_VIDEO_EXTENSIONS` と一致している
- 処理概要のステップ順（max_files チェック → is_file チェック → 拡張子チェック → stat() → VideoFile生成）が `scan_video_files()` の実装ループと一致している
- OSError をスキップして続行する挙動が、実装の `except OSError: continue` と正確に対応している
- root が存在しない場合を「未決事項」として残しており、実装での `rglob()` 例外非捕捉の状態を正直に反映している
- entrypoint との責務境界がテーブル形式で明記されており、境界の考え方も文章で補足されている
- 後続 feature（020・030）との接続が説明されており、実行順と feature 番号の不一致についても注意書きがある
- 対象外（ffprobe・movie_rules・fingerprint 等）が列挙されており、feature の閉じた範囲が明確
- 外部コマンド・外部ライブラリへの非依存（標準ライブラリのみ）が補足として明記されている

---

## 指摘事項

### A. 21_design.md 作成前に修正した方がよい点

なし。

### B. 後続作業で注意すべき点

**B-1. `modified_time` の型がタイムゾーン非認識（naive）であることが未記載**

`scanner.py` の実装は `datetime.fromtimestamp(stat.st_mtime)` を使っている。この呼び出しはタイムゾーン情報を持たない naive datetime（ローカル時刻）を返す。

仕様の出力フィールド表では型を `datetime` とのみ記載しており、naive/aware の区別に触れていない。

`23_test_plan.md` 作成時には、モック用 `stat.st_mtime` のタイムスタンプ設定と、`VideoFile.modified_time` との比較方法（`datetime.fromtimestamp(expected_mtime)` と同じ方法で生成した値と突き合わせる等）を意識しておくとよい。

仕様修正の要否は低いが、テスト計画で型の扱いを明示することを推奨する。

**B-2. `is_file()` とシンボリックリンクの挙動が未言及**

`scanner.py` の `path.is_file()` はシンボリックリンクを辿る（リンク先がファイルであれば `True`）。現行 PoC のこの挙動について、仕様では特に言及していない。

既存 PoC の動作を引き継ぐため現時点では問題ではないが、`21_design.md` または `23_test_plan.md` でシンボリックリンクの扱いを「PoC と同様（辿る）」か「対象外」かを明示するとよい。

### C. 表現上の軽微な改善候補

**C-1. 処理概要ステップ4の小項目順と実装との対応を補足すると読みやすい**

現状の記述:

```
4. 各エントリについて、以下を確認する:
   - `max_files` 件数に達していれば走査を打ち切る
   - ファイルでない（ディレクトリ等）場合はスキップする
   - 拡張子（小文字）が対象拡張子セットに含まれない場合はスキップする
```

実装では `is_file()` と拡張子チェックは同一の `if` 条件（`or` で結合）で1行で処理されている。仕様では2行に分けて記述しているが、「同じ `continue` 条件」という説明があると実装との対応がより明確になる。大きな問題ではない。

---

## scanner.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| `scan_video_files()` の関数シグネチャ | OK | `root: str \| Path`、`extensions: list[str] \| set[str] \| None`、`max_files: int \| None` が一致 |
| `DEFAULT_VIDEO_EXTENSIONS` | OK | `.ts` / `.mp4` / `.mkv` / `.m2ts` が一致 |
| `VideoFile` のフィールド定義 | OK | 4フィールドの名前・型が完全一致 |
| 処理ループの順序 | OK | max_files → is_file/suffix → stat() → VideoFile の順が一致 |
| max_files の打ち切り条件 | OK | `len(found) >= max_files` のタイミング（break）が正確に反映されている |
| OSError のスキップ | OK | `except OSError: continue` の動作と一致 |
| root 非存在時の例外非捕捉 | OK | 未決事項として残しており、実装での非捕捉を正直に反映している |
| 拡張子の小文字正規化 | OK | `ext.lower()` での正規化がデフォルト・引数の両方で記述されている |
| 返値の型 | OK | `list[VideoFile]` が一致 |
| 外部依存なし（標準ライブラリのみ） | OK | `pathlib`・`datetime` のみと補足に明記されている |

---

## 10_overview.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| feature の対応ファイル | OK | `scanner.py` を参照元として明記している |
| 機能の粒度 | OK | ffprobe・movie_rules・fingerprint は対象外として明記。10_overview.md の feature 分割方針と一致 |
| entrypoint との責務分担 | OK | CLI 引数受け取り・設定読み込みは entrypoint 側と明記。10_overview.md の entrypoint 責務と一致 |
| 後続 feature との接続 | OK | 020 が `file_path` を使い、030 が `file_path`（ファイル名）を使うことが明記されている |
| 実行順と feature 番号の不一致への言及 | OK | 030 が 020 より先に呼ばれる場合があると注意書きがある |
| `original/` 変更なし | OK | 対象外に明記されている |
| `src/` 側への移行は今回やらないこと | OK | 今回やらないことに明記されている |

---

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| root が存在しない場合の扱い | OK | 未決事項テーブルに記載。既存 PoC で scanner.py が捕捉していない事実を正確に反映している |
| 走査結果のソート順の保証 | OK | 未決事項テーブルに記載。`rglob` の走査順依存であることが明記されている |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `21_design.md` では `scan_video_files()` の関数設計・`VideoFile` データクラス設計・モジュール配置を記述する
- `23_test_plan.md` では B-1 を踏まえ、`modified_time` の比較方法（naive datetime）を明示する
- B-2（シンボリックリンクの扱い）は `21_design.md` または `23_test_plan.md` で方針を明記する
- 未決事項（root 非存在・ソート順）は引き続き未決として扱い、feature docs 内で勝手に確定しない
