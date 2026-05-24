# 010_scan_files テスト計画

## 目的

`scan_video_files()` と `VideoFile` の振る舞いを単体テストで確認する。

対象フォルダの再帰走査・拡張子判定・max_files 打ち切り・OSError スキップ・VideoFile の生成内容を中心に、正常系と異常系の観点を整理する。

既存 PoC（`scanner.py`）にはテストファイルが存在しないため、このテスト計画が初めての単体テスト設計となる。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/scanner.py`
- `docs/recording_cleanup/features/010_scan_files/20_spec.md`
- `docs/recording_cleanup/features/010_scan_files/21_design.md`
- `docs/recording_cleanup/features/010_scan_files/22_flow.md`
- `docs/recording_cleanup/features/010_scan_files/27_flow_review_result.md`（B-1・B-2 指摘）

## テスト対象

| 対象 | 内容 |
|---|---|
| `scan_video_files()` | 関数全体の振る舞い |
| `VideoFile` | 生成された各フィールドの型・値 |
| `DEFAULT_VIDEO_EXTENSIONS` | 定数の参照 |
| 拡張子判定 | 大文字小文字・対象外・デフォルト |
| `max_files` | 打ち切り動作 |
| OSError スキップ | 例外が発生したファイルのスキップと継続 |
| `modified_time` の型 | naive datetime であることの確認 |

## テスト対象外

| 対象外 | 理由 |
|---|---|
| ffprobe / ffmpeg | この feature に依存しない |
| 映画属性抽出 | `030_extract_movie_attributes` の責務 |
| fingerprint 生成・比較 | `040_build_fingerprint`・`050_compare_fingerprints` の責務 |
| レポート生成 | `060_generate_report` の責務 |
| CLI 引数解析・設定ファイル読み込み | entrypoint の責務 |
| root 事前チェックの仕様確定 | 未決事項（後続判断） |
| ファイルの削除・移動・リネーム | この feature は読み取り専用 |
| timezone 変換・UTC 正規化 | 未決事項（後続判断） |
| シンボリックリンク除外 | 未決事項（後続判断） |
| ソート順保証 | 未決事項（後続判断） |

---

## テスト方針

- **テストフレームワーク:** pytest
- **ファイル操作:** `tmp_path` フィクスチャを使った一時ファイル・一時ディレクトリを使用する。実動画ファイルは不要。ファイルの中身は空（または最小のダミー）でよい。`scanner.py` はファイルの中身を読まないため
- **外部依存:** なし。この feature は Python 標準ライブラリのみに依存する
- **OSError のモック:** `path.stat()` を monkeypatch で差し替え、対象パスに対して `OSError` を発生させる方針を採用する。ファイルシステムのアクセス権操作は環境依存のため使わない
- **走査順:** 結果リストの順序は `rglob` の走査順に依存するため、テストでは順序を仮定しない。集合（set）や包含確認でアサートする
- **スコープ:** 単体テストのみ。entrypoint・結合試験・CI/CD は対象外

---

## テストケース一覧

| ID | 観点 | 条件 | 期待結果 | 優先度 |
|---|---|---|---|---|
| TC-01 | 正常系 | .ts ファイル1件が存在する | VideoFile が1件返る | 高 |
| TC-02 | 正常系（複数） | 複数の対象ファイルが存在する | 全件が返る | 高 |
| TC-03 | 正常系（再帰） | サブフォルダに対象ファイルが存在する | サブフォルダのファイルも含まれる | 高 |
| TC-04 | 正常系（0件） | 対象拡張子のファイルが存在しない | 空リストが返る | 高 |
| TC-05 | デフォルト拡張子 | extensions=None で .ts/.mp4/.mkv/.m2ts が混在する | 4種類すべてが返る | 高 |
| TC-06 | 拡張子指定 | extensions=[".mp4"] を指定し .ts/.mp4 が混在する | .mp4 のみが返る | 高 |
| TC-07 | 大文字拡張子 | .TS ファイル（大文字）が存在する | .ts と同等に扱われ結果に含まれる | 高 |
| TC-08 | 対象外拡張子 | .txt など対象外拡張子のファイルが存在する | 結果に含まれない | 高 |
| TC-09 | max_files=None | max_files=None で複数ファイルが存在する | 全件が返る | 高 |
| TC-10 | max_files 打ち切り | max_files=2 で3件以上の対象ファイルが存在する | 返却件数が2件以下になる | 高 |
| TC-11 | max_files=0 | max_files=0 を指定する | 空リストが返る | 中 |
| TC-12 | VideoFile.file_path | 対象ファイルを取得する | file_path が Path 型である | 高 |
| TC-13 | VideoFile.file_name | 対象ファイルを取得する | file_name がファイル名のみ（path.name と一致） | 高 |
| TC-14 | VideoFile.file_size | サイズが既知のファイルを作成して取得する | file_size が実際のサイズと一致する | 高 |
| TC-15 | VideoFile.modified_time 型 | 対象ファイルを取得する | modified_time が datetime 型かつ tzinfo が None（naive datetime）である | 高 |
| TC-16 | OSError スキップ | stat() が OSError を発生させる1ファイルと正常ファイルが混在する | OSError ファイルはスキップされ、正常ファイルは返る | 高 |
| TC-17 | OSError 継続 | TC-16 と同条件 | OSError 後も他ファイルの走査が継続する（TC-16 と同テスト内で確認） | 高 |
| TC-18 | OSError 非伝播 | stat() が OSError を発生させるファイルが存在する | scan_video_files() が例外を raise しない | 高 |
| TC-19 | is_file() False | ディレクトリのみが存在する（ファイルなし） | ディレクトリは結果に含まれない（空リストが返る） | 高 |
| TC-20 | suffix チェック（独立） | is_file() は True だが suffix が対象外のファイルが存在する（例: .txt） | 結果に含まれない（TC-08 と同条件だが is_file は True であることを明示） | 中 |
| TC-C01 | root 不存在（候補） | 存在しないパスを root として渡す | 例外が呼び出し元へ伝播することを確認する（正式仕様未確定） | 候補 |
| TC-C02 | シンボリックリンク（候補） | is_file() が True を返すシンボリックリンクが存在する | 既存 PoC の挙動（対象に含まれる可能性）を確認する（正式仕様未確定） | 候補 |

---

## 重点確認項目

### 拡張子判定

- `DEFAULT_VIDEO_EXTENSIONS`（`.ts`・`.mp4`・`.mkv`・`.m2ts`）の4種類すべてが対象になることを確認する（TC-05）
- `extensions` に値を指定した場合、デフォルトは使われないことを確認する（TC-06）
- 大文字拡張子（`.TS`・`.MP4` 等）が小文字と同等に扱われることを確認する（TC-07）。テスト時は `tmp_path` に大文字拡張子でファイルを作成する
- 対象外拡張子が除外されることは TC-08・TC-20 の両方で確認できるが、後者では `is_file()` が True であることを前提とした確認として扱う

### max_files

- TC-10 では、対象ファイルを3件以上作成して `max_files=2` を渡し、返却件数が2件以下であることを確認する
- rglob の走査順は保証されないため、「どの2件が返るか」は検証しない。件数のみを確認する
- TC-11（`max_files=0`）は `len(found) >= 0` が常に True になるため、ループ先頭で即 break し、空リストが返ることを確認する
- max_files 判定が `is_file()` / suffix チェックより先に行われることは、テストで直接確認するのが難しい（実行順は内部処理）。件数の正しさを確認することで間接的に保証する

### OSError スキップ

- `monkeypatch` を使い、特定のパスに対して `Path.stat` が `OSError` を発生させるようにする
- テストでは OSError を発生させるファイルと、正常に stat() できるファイルを混在させる（TC-16）
- 期待結果: 正常ファイルのみが結果に含まれ、scan_video_files() が例外を raise しないこと（TC-18）
- TC-16・TC-17・TC-18 は同一のテストセットアップで複数のアサートとして確認できる

### modified_time

- `isinstance(video_file.modified_time, datetime)` が True であることを確認する（TC-15）
- `video_file.modified_time.tzinfo is None` が True であることを確認する（naive datetime の確認）
- timezone 変換・UTC 正規化のテストは対象外。このテストでは「naive datetime が返ること」のみを確認する
- `modified_time` の正確な値のテストは、`tmp_path` で作成したファイルの `stat().st_mtime` を `datetime.fromtimestamp()` で変換した値と一致するかどうかで確認できる

### is_file() / suffix チェック

27_flow_review_result.md の B-1 に従い、2つの条件は独立したテスト観点として扱う:

- **is_file() が False のケース（TC-19）:** ディレクトリのみの場合、結果が空リストになることを確認する。実装では `is_file()` と suffix チェックが `or` 条件で結合されているが、このケースは `is_file()` が False の分岐を独立して確認する
- **suffix が対象外のケース（TC-20）:** `is_file()` は True の通常ファイルだが、拡張子が `.txt` 等の場合に除外されることを確認する。TC-08 と条件は同じだが、`is_file()` の評価が True である点を前提として明示する

両方の条件を同時に失敗させるテストケース（例: ディレクトリかつ拡張子対象外）は必須にしない。

### root 不存在時の扱い

TC-C01 は**候補テスト**として扱う。正式な必須テストケースにはしない。

目的: 既存 PoC の実装（`scanner.py` が root 不存在時に例外を捕捉していない）の挙動を確認する。

期待挙動（確認のみ）: 存在しないパスを root として渡した場合、`rglob()` が例外を発生させ、それが `scan_video_files()` の呼び出し元へ伝播すると想定される。

**注意:** この挙動を仕様として確定しない。entrypoint 側で事前チェックするかどうかは後続判断。

### ソート順

- 結果リストの順序は `rglob("*")` の走査順に依存するため、テストでは順序を仮定しない
- アサートは `assert set(result_file_names) == expected_file_names_set` のように集合比較を使う
- `assert result[0].file_name == "foo.ts"` のような順序依存アサートは書かない
- ソート順保証が必要かどうかは未決事項として維持する

### シンボリックリンク

TC-C02 は**候補テスト**として扱う。正式な必須テストケースにはしない。

目的: `is_file()` がシンボリックリンクを辿る場合の挙動（既存 PoC の実装踏襲）を確認する。

テスト環境の制約に注意: シンボリックリンク作成には OS 権限が必要な場合がある。pytest の `tmp_path` 上でシンボリックリンクが作成できる環境でのみ実施する。

---

## テストデータ方針

- pytest の `tmp_path` フィクスチャを使い、テストごとに独立した一時ディレクトリを用意する
- ファイルの中身は空（0バイト）でよい。`scanner.py` はファイルの中身を読まず `stat()` で取得できる情報のみを使う
- ファイルサイズを確認するテスト（TC-14）では、既知サイズのダミーデータを書き込む（例: `b"x" * 1024` など）
- 実際の動画ファイルは不要
- サブフォルダの作成は `tmp_path / "sub"` 等で行う（`mkdir()` を使用）
- OSError のシミュレーションには `monkeypatch.setattr(pathlib.Path, "stat", ...)` を使う。テスト対象のファイルパスを特定して OSError を発生させ、他パスは正常動作させる

---

## 未決事項

| 項目 | 内容 | テスト計画での扱い |
|---|---|---|
| root が存在しない場合の扱い | scanner.py では捕捉していない | 候補テスト（TC-C01）として記載。正式必須テストにはしない |
| 走査結果のソート順保証 | rglob の走査順依存 | 順序を仮定しないアサートを使う方針を明記。ソート保証は後続判断 |
| `modified_time` のタイムゾーン | naive datetime（ローカル時刻） | naive であることを確認するのみ。timezone 変換テストは対象外 |
| シンボリックリンクの扱い | is_file() が辿る可能性 | 候補テスト（TC-C02）として記載。正式必須テストにはしない |

---

## 後続作業

1. この `23_test_plan.md` を人間がレビューする
2. 必要に応じて `23_test_plan.md` を修正する
3. `24_review_checklist.md` を作成する
4. `src/recording_cleanup/features/scan_files.py`（または相当するモジュール）の実装（`src/` 側への移行後）
5. `tests/recording_cleanup/features/test_scan_files.py` の実装（`src/` 側への移行後）
