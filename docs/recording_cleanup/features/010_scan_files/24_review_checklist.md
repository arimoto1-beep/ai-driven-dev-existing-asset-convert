# 010_scan_files レビュー観点

このファイルはレビュー観点の定義です。
レビュー結果や指摘事項はこのファイルに書き込まず、実装後レビューでは `25_review_result.md` に記録してください。

このチェックリストは `010_scan_files` の単体レビュー用です。
entrypoint や後続 feature との責務分担の確認にとどめ、command/app 全体の最終確認は `prompts/review_command.md` に委ねてください。

---

## 目的

`010_scan_files` の実装・テストが以下と整合しているかを確認する。

- `20_spec.md` の仕様
- `21_design.md` の関数設計
- `22_flow.md` の処理フロー・分岐・例外処理
- `23_test_plan.md` のテスト観点

---

## 参照元

- `docs/recording_cleanup/features/010_scan_files/20_spec.md`
- `docs/recording_cleanup/features/010_scan_files/21_design.md`
- `docs/recording_cleanup/features/010_scan_files/22_flow.md`
- `docs/recording_cleanup/features/010_scan_files/23_test_plan.md`
- `docs/recording_cleanup/features/010_scan_files/28_test_plan_review_result.md`（B 指摘の引き継ぎ）
- `original/recording_cleanup_poc/recording_cleanup/scanner.py`（参照元 PoC）

---

## レビュー対象

| 対象 | ファイル |
|---|---|
| 実装ファイル | `src/recording_cleanup/features/scan_files.py`（または相当するモジュール） |
| 単体テストファイル | `tests/recording_cleanup/features/test_scan_files.py` |

---

## 仕様チェック

`20_spec.md` の仕様が実装に反映されているかを確認する。

- [ ] 対象フォルダを再帰走査している（`Path.rglob("*")` 等を使用）
- [ ] 対象拡張子に一致するファイルだけを抽出している
- [ ] 拡張子の大文字小文字を区別しない（`.lower()` で正規化）
- [ ] `VideoFile.file_path` がフルパスの `Path` 型になっている
- [ ] `VideoFile.file_name` がファイル名のみ（`path.name`、ディレクトリ部分なし）になっている
- [ ] `VideoFile.file_size` がファイルサイズのバイト数（`stat.st_size` の整数）になっている
- [ ] `VideoFile.modified_time` が `datetime` 型になっている
- [ ] 対象拡張子のファイルが0件の場合に空リストを返している
- [ ] ファイルの中身を読んでいない（`stat()` のみ使用）
- [ ] メタデータ取得（ffprobe）を行っていない
- [ ] fingerprint 生成・比較を行っていない
- [ ] レポート生成を行っていない
- [ ] ファイルの削除・移動・リネームを行っていない

---

## 設計チェック

`21_design.md` の関数設計に沿っているかを確認する。

### 定数・データクラス

- [ ] `DEFAULT_VIDEO_EXTENSIONS` が `{".ts", ".mp4", ".mkv", ".m2ts"}` になっている
- [ ] `VideoFile` が `@dataclass(frozen=True)` として定義されている
- [ ] `VideoFile` のフィールドが `file_path: Path`・`file_name: str`・`file_size: int`・`modified_time: datetime` の4つになっている
- [ ] `VideoFile` を `src/common/` に勝手に移動していない（common 化は候補のまま）

### 関数シグネチャ・戻り値

- [ ] `scan_video_files()` のシグネチャが `(root: str | Path, extensions: list[str] | set[str] | None = None, max_files: int | None = None) -> list[VideoFile]` になっている

### 内部処理

- [ ] `root` を `Path(root)` で `Path` オブジェクトに変換している
- [ ] `extensions=None` の場合に `DEFAULT_VIDEO_EXTENSIONS` を使っている
- [ ] `extensions` 指定時に `{ext.lower() for ext in extensions}` で小文字正規化してセットを生成している
- [ ] `found: list[VideoFile] = []` で結果リストを初期化している
- [ ] `root_path.rglob("*")` で再帰走査している
- [ ] `max_files` 判定が `is_file()` / `suffix` チェックより先（ループ先頭）に行われている
- [ ] `not path.is_file() or path.suffix.lower() not in target_extensions` の複合 `or` 条件で対象ファイル判定をしている
- [ ] `path.stat()` で `file_size`・`modified_time` を取得している
- [ ] `OSError` をファイル単位でスキップしている（`except OSError: continue`）
- [ ] `datetime.fromtimestamp(stat.st_mtime)` で `modified_time` を生成している（naive datetime）
- [ ] `return found` で結果を返している
- [ ] 仕様にない便利機能・余分な抽象化を追加していない

---

## フローチェック

`22_flow.md` の処理フロー・分岐・例外処理に沿っているかを確認する。

- [ ] entrypoint から `root` / `extensions` / `max_files` を受け取る構造になっている
- [ ] entrypoint の詳細処理（CLI 引数解析・設定ファイル読み込み等）を feature 内に持ち込んでいない
- [ ] `scan_video_files()` の内部フローが `22_flow.md` の手順1〜9に沿っている
- [ ] `max_files` に達した場合に `break` している
- [ ] `is_file()` が `False` または `suffix` が対象外の場合に `continue` している
- [ ] `stat()` で `OSError` が発生した場合に `continue` している（呼び出し元へ非伝播）
- [ ] 対象ファイルが0件の場合に空リストを返している（エラーではない）
- [ ] `root_path.rglob()` で例外が発生した場合にこの feature 内で握りつぶしていない
- [ ] 明示的な `sort()` / `sorted()` を追加していない（走査順に依存、ソートなし）

---

## テストチェック

`23_test_plan.md` のテスト観点が単体テストに反映されているかを確認する。

### 必須テストケース（TC-01〜TC-20）

- [ ] TC-01: `.ts` ファイル1件取得を確認している
- [ ] TC-02: 複数の対象ファイルを全件取得できることを確認している
- [ ] TC-03: サブフォルダ配下のファイルが再帰的に取得できることを確認している
- [ ] TC-04: 対象ファイルが0件の場合に空リストが返ることを確認している
- [ ] TC-05: `extensions=None` で `.ts`・`.mp4`・`.mkv`・`.m2ts` の4種類すべてが対象になることを確認している
- [ ] TC-06: `extensions` 指定時に指定拡張子のみが対象になることを確認している
- [ ] TC-07: 大文字拡張子（`.TS` 等）が小文字と同等に扱われることを確認している
- [ ] TC-08: 対象外拡張子のファイルが結果に含まれないことを確認している
- [ ] TC-09: `max_files=None` の場合に全件取得できることを確認している
- [ ] TC-10: `max_files` 指定時に返却件数が上限以下になることを確認している
- [ ] TC-11: `max_files=0` の場合に空リストが返ることを確認している
- [ ] TC-12: `VideoFile.file_path` が `Path` 型であることを確認している
- [ ] TC-13: `VideoFile.file_name` が `path.name`（ディレクトリ部分なし）と一致することを確認している
- [ ] TC-14: `VideoFile.file_size` が実際のファイルサイズと一致することを確認している
- [ ] TC-15: `VideoFile.modified_time` が `datetime` 型かつ `tzinfo is None`（naive datetime）であることを確認している
- [ ] TC-16: `stat()` で `OSError` が発生したファイルがスキップされ、正常ファイルが返ることを確認している
- [ ] TC-17: `OSError` 発生後も残りのファイルの走査が継続することを確認している（TC-16 と同テスト内）
- [ ] TC-18: `scan_video_files()` が `OSError` を `raise` しないことを確認している
- [ ] TC-19: ディレクトリが結果に含まれないことを確認している（`is_file()` が `False` のケース）
- [ ] TC-20: `is_file()` が `True` の通常ファイルでも、拡張子が対象外の場合は結果に含まれないことを確認している（TC-08 と意図が異なる独立した観点）

### テストデータ・テスト方針

- [ ] `tmp_path` を使った一時ファイル・一時ディレクトリでテストしている
- [ ] 実動画ファイルを使っていない（空ファイルまたは最小ダミーで代替）
- [ ] ファイルサイズ確認（TC-14）では既知サイズのデータを書き込んでいる
- [ ] 複数ファイルの確認で順序依存の `assert`（`result[0].file_name == "..."` 等）を書いていない
- [ ] 複数ファイルの確認は集合比較（`set(...)` 等）など、順序に依存しない方法で行っている
- [ ] `timezone` 変換・UTC 正規化を要求していない（naive datetime 確認のみ）
- [ ] `OSError` は `monkeypatch` 等で環境依存なく再現している（ファイル権限操作を使っていない）
- [ ] テスト名が観点を読み取れる名前になっている
- [ ] 単体試験の範囲に収まっている（entrypoint・結合試験へ広がっていない）

### 候補テストケース（TC-C01 / TC-C02）

- [ ] TC-C01（root 不存在）は候補テストとして扱われ、必須テストになっていない
- [ ] TC-C02（シンボリックリンク）は候補テストとして扱われ、必須テストになっていない

---

## 未決事項チェック

未決事項が勝手に仕様確定されていないかを確認する。

- [ ] root が存在しない場合の事前チェックを feature 内に追加していない
- [ ] root 不存在時のテストは TC-C01 候補扱いのままである
- [ ] 走査結果のソートを追加していない（`sort()` / `sorted()` なし）
- [ ] `modified_time` の timezone 変換・UTC 正規化を追加していない
- [ ] シンボリックリンクを除外する追加処理を入れていない
- [ ] `VideoFile` を `src/common/` に勝手に移動していない（common 化は候補のまま）

---

## 責務境界チェック

entrypoint や後続 feature の責務が `010_scan_files` に流入していないかを確認する。

- [ ] CLI 引数解析（`argparse` 等）を `scan_files` に入れていない
- [ ] 設定ファイル読み込み（PyYAML 等）を `scan_files` に入れていない
- [ ] `verbose` 出力（`print` / `logging` 等）を `scan_files` に入れていない
- [ ] HD フィルタ（height による除外）を `scan_files` に入れていない
- [ ] REVIEW 行生成を `scan_files` に入れていない
- [ ] レポート生成を `scan_files` に入れていない
- [ ] `ffmpeg` / `ffprobe` に依存していない
- [ ] `Pillow` / `imagehash` / `PyYAML` に依存していない

---

## 28_test_plan_review_result.md からの引き継ぎ

`28_test_plan_review_result.md` の B 指摘をレビュー時に確認する。

### B-1. TC-16 / TC-17 / TC-18 の統合確認

`23_test_plan.md` では OSError スキップ（TC-16）・OSError 後の継続（TC-17）・OSError 非伝播（TC-18）を別 ID で整理している。実装では同一セットアップで複数アサートとして確認できる。

- [ ] TC-16・TC-17・TC-18 が1つのテスト関数または適切なパラメタライズにまとめられており、重複したセットアップを持つ別々のテスト関数として実装されていない
- [ ] 上記の統合により可読性が損なわれていない（無理な統合になっていない）

### B-2. TC-08 / TC-20 の意図区別確認

TC-08（対象外拡張子の除外）と TC-20（`is_file()` が `True` の通常ファイルに対する suffix チェックの独立確認）は条件が重複して見えるが、観点が異なる。

- [ ] TC-20 が TC-08 と重複しているとして省略されていない
- [ ] TC-20 のテストが `is_file()` が `True` のケース（通常ファイル）を前提としていることがテスト名またはコメントで読み取れる

---

## レビュー判定

レビュー完了後、以下のいずれかを `25_review_result.md` に記録する。

| 判定 | 基準 |
|---|---|
| **GO** | 実装・テストが仕様/設計/フロー/テスト計画に沿っており、大きなズレがない |
| **条件付きGO** | 軽微な修正で進められる（責務の微妙な混入・テスト観点の不足等） |
| **STOP** | 仕様逸脱・責務境界の崩れ・未決事項の勝手な確定などが確認された |

command/app 全体の最終判定は `prompts/review_command.md` に委ねる。

---

## 後続作業

1. この `24_review_checklist.md` を人間がレビューする
2. 必要に応じて `24_review_checklist.md` を修正する
3. `src/` 側への移行後に実装・テストを作成する
4. 実装後に `25_review_result.md` を作成し、このチェックリストに沿ってレビューを行う
