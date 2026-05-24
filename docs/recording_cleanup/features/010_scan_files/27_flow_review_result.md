# 010_scan_files 呼び出しフローレビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/010_scan_files/22_flow.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/010_scan_files/20_spec.md`
  - `docs/recording_cleanup/features/010_scan_files/21_design.md`
  - `docs/recording_cleanup/features/010_scan_files/26_design_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/scanner.py`

---

## 総合判定

**GO**

`scanner.py` の実装ループと完全に一致しており、`20_spec.md`・`21_design.md` との矛盾もない。entrypoint 呼び出しフロー（軽量）と `scan_video_files()` 内部フロー（主題）が適切に分かれている。未決事項はすべて未決として維持されている。以下の B・C 指摘はあるが、`23_test_plan.md` 作成を阻害する問題ではない。

---

## 良い点

- `scan_video_files()` 内部のテキスト図（[1]〜[9]）と詳細フロー（手順1〜9）の番号が一致しており、どの図の記述がどの詳細説明に対応するかが追いやすい
- max_files 判定が `is_file()` / 拡張子チェックより先に行われることを「**注意:**」として明示しており、`scanner.py` の実装順と対応していることが明確
- 手順6の複合条件（`or` 条件）を1ブロックとして扱いながら、説明文で両方の条件を分けて示す表現が B-2 指摘の方針と一致している
- `found.append(VideoFile(...))` がループ末尾の独立ステップとして明示されており、手順8（VideoFile 生成）と append 操作が分かれて読める
- 分岐・例外フローテーブルに `root_path.rglob()` で例外が発生した場合の扱いが未決として含まれており、漏れがない
- `modified_time` の naive datetime 注記が手順8の VideoFile 生成テーブル直下に配置されており、フィールドとの対応が明確

---

## 指摘事項

### A. 23_test_plan.md 作成前に修正した方がよい点

なし。

### B. 23_test_plan.md 作成時に注意すべき点

**B-1. 分岐・例外フローテーブルの `is_file()` と suffix チェックが別行になっている点**

`22_flow.md` の全体フロー図・詳細フローでは手順6を「複合条件（`or`）」として1ブロックで表現している。一方、分岐・例外フローのテーブルでは `is_file() が False` と `suffix が対象外` が別行になっている。

これは可読性のために分けている表現であり、実装上は `if not path.is_file() or path.suffix.lower() not in target_extensions: continue` の1文になる。

`23_test_plan.md` でテストケースを設計する際には:
- `is_file()` が `False` のケース（ディレクトリ・シンボリックリンク等）
- `suffix` が対象外のケース（例: `.txt` ファイル）
- 両方の条件を組み合わせたケースは不要（どちらかが真なら `continue`）

の観点で個別に確認することを推奨する。実装は1つの `if` 文なので、テストは条件別に独立したケースを用意するとよい。

**B-2. `rglob()` の例外発生タイミング**

分岐・例外フローテーブルで `root_path.rglob()` の例外を「手順4（ループ開始時）」と記載している。実際には `rglob()` の例外はジェネレータの最初のイテレーション時（`next()` 呼び出し時）に発生することが多い。

`23_test_plan.md` でこのケースをテストする場合（または明示的に「テストしない」と決める場合）、例外発生タイミングをどう扱うかを確認しておくこと。テストでは `tmp_path` を使い、root 不存在の状態で `scan_video_files()` を呼んだ場合に例外が上位へ伝播するかどうかを確認するか、未決事項として skip するかを決める必要がある。

### C. 表現上の軽微な改善候補

**C-1. 分岐・例外フローテーブルの `is_file()` / suffix 行のコメントが重複している**

```
| path.is_file() が False（ディレクトリ等） | 手順6（複合条件） | continue。次のエントリへ |
| path.suffix.lower() が対象外              | 手順6（複合条件） | continue。次のエントリへ |
```

この2行は「発生箇所」も「対応」も同じ内容になっている。テスト計画での個別確認を意図して分けていることは理解できるが、「この2条件は1つの `or` 条件として同じ `continue` になる」という補足があると、フロー図の「複合条件」との対応がより明確になる。

---

## scanner.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| root Path化 | OK | `Path(root)` で `root_path` を生成する流れが手順1・全体フロー[1]に明記されている |
| extensions 決定 | OK | None の場合は `DEFAULT_VIDEO_EXTENSIONS`、指定時は `{ext.lower() for ext in extensions}` の2経路が一致 |
| found 初期化 | OK | `found: list[VideoFile] = []` を `rglob` 開始前に初期化する流れが一致 |
| rglob 走査 | OK | `root_path.rglob("*")` のパターンが一致。OS 依存の走査順も明記されている |
| max_files 判定 | OK | `len(found) >= max_files` のタイミングで `break`。is_file チェックより先に行う点も明記 |
| is_file / suffix 複合判定 | OK | `or` 条件として1ブロックで表現。`not path.is_file() または path.suffix.lower() not in target_extensions` が一致 |
| OSError continue | OK | `path.stat()` の `OSError` 時に `continue`。呼び出し元へ非伝播が明記されている |
| VideoFile 生成 | OK | 4フィールド全て（file_path=path、file_name=path.name、file_size=stat.st_size、modified_time=datetime.fromtimestamp(stat.st_mtime)）が一致 |
| return found | OK | ループ自然終了と `break` の両方で `found` を返す流れが手順9に明記されている |

---

## 20_spec.md / 21_design.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 目的 | OK | 「再帰走査して VideoFile リストを返す」という目的が全体フローで確認できる |
| 入力 | OK | root・extensions・max_files の3引数が entrypoint 呼び出しフロー・内部フローの両方に示されている |
| 出力 | OK | `list[VideoFile]` 返却と 0 件時の空リスト返却が手順9に明記されている |
| 処理手順 | OK | 21_design.md の処理手順ステップ a〜d と 22_flow.md の手順5〜8が1対1で対応している |
| entrypoint 境界 | OK | `entrypoint との境界` テーブルが 20_spec.md・21_design.md の責務境界と矛盾なし |
| 後続 feature 接続 | OK | 020 が `file_path` を ffprobe に、030 が `file_path`（ファイル名）をキーワード抽出に使うことが明記されている |
| 未決事項 | OK | 4件の未決事項がすべて `未決事項` セクションに残されており、フロー内で解決されていない |

---

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| root が存在しない場合 | OK | 「この feature 内では捕捉しない。entrypoint へ伝播する。事前チェックの実施は後続判断」と明記されている |
| 走査結果のソート順 | OK | 「明示的なソートは行わない。順序保証が必要かは後続判断」と明記されている |
| modified_time の timezone | OK | 「timezone 変換・UTC 正規化はこの feature では行わない。必要性は後続判断」と明記されている |
| シンボリックリンク | OK | 「既存 PoC 踏襲。追加の除外処理は行わない。厳密な制御が必要かは後続判断」と明記されている |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `23_test_plan.md` では OSError スキップ・max_files 打ち切り・拡張子大文字小文字・`modified_time` の型（naive datetime との比較方法）を重点確認観点とする
- B-1 を踏まえ、`is_file() が False` のケースと `suffix が対象外` のケースはそれぞれ独立したテストケースとして設計する
- B-2 を踏まえ、root 不存在時の例外伝播テストを「確認する」か「未決として skip する」かを `23_test_plan.md` 作成時に明示的に判断する
- 走査結果のソート順を仮定しないテスト方針を `23_test_plan.md` に明示する
- root 不存在・ソート順・timezone・シンボリックリンクは引き続き未決事項として維持し、`23_test_plan.md` 内で勝手に確定しない
- `scanner.py` の既存挙動を基準とし、テスト計画も既存挙動の確認を主眼とする
