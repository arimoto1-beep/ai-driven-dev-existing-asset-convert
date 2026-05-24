# 010_scan_files 呼び出しフロー

## 目的

`scan_video_files()` が呼ばれてから `list[VideoFile]` を返すまでの流れを整理する。

entrypoint からの呼び出し経路と `scan_video_files()` 内部の処理フローを分けて記載する。

## 参照元

- `original/recording_cleanup_poc/recording_cleanup/scanner.py`
- `docs/recording_cleanup/features/010_scan_files/20_spec.md`
- `docs/recording_cleanup/features/010_scan_files/21_design.md`

---

## 全体フロー

### entrypoint からの呼び出し

entrypoint / orchestration 側から見た `010_scan_files` の呼び出し経路。

```text
entrypoint（cli.py 相当）
│
├─ CLI 引数を受け取る
│   ├─ --root         → root パス
│   └─ --max-files    → max_files（省略時は None）
│
├─ 設定ファイルを読み込む
│   └─ video_extensions → extensions（省略時は None → feature 側でデフォルト使用）
│
├─ scan_video_files(root, extensions, max_files) を呼び出す
│   │
│   └─ ← list[VideoFile] が返る
│
└─ VideoFile リストを後続 feature に渡す
    ├─ 各 VideoFile.file_path → 020_extract_metadata（ffprobe 呼び出し）
    └─ 各 VideoFile.file_path → 030_extract_movie_attributes（ファイル名からキーワード抽出）
```

entrypoint の詳細設計は `10_overview.md` および entrypoint の feature docs を参照。
このフロー図では `scan_video_files()` への入力と返値のやり取りのみを示す。

### scan_video_files 内部フロー

`scan_video_files()` 内部の全体フロー（`scanner.py` の実装ループを踏襲）。

```text
scan_video_files(root, extensions=None, max_files=None)
│
├─ [1] Path(root) で root_path を生成
│
├─ [2] 対象拡張子セットを決定
│   ├─ extensions が None
│   │   └─ target_extensions = DEFAULT_VIDEO_EXTENSIONS を使用
│   └─ extensions が指定されている
│       └─ target_extensions = {ext.lower() for ext in extensions}
│
├─ [3] found: list[VideoFile] = [] を初期化
│
├─ [4] root_path.rglob("*") で再帰走査ループ開始
│   │
│   ├─ [5] max_files 判定
│   │   └─ max_files is not None かつ len(found) >= max_files
│   │       → break（走査を打ち切って [9] へ）
│   │
│   ├─ [6] 対象ファイル判定（複合条件）
│   │   └─ not path.is_file() または path.suffix.lower() not in target_extensions
│   │       → continue（次のエントリへ）
│   │
│   ├─ [7] path.stat() でサイズと更新日時を取得
│   │   └─ OSError 発生
│   │       → continue（このファイルをスキップ、次のエントリへ）
│   │
│   ├─ [8] VideoFile を生成
│   │   ├─ file_path     = path
│   │   ├─ file_name     = path.name
│   │   ├─ file_size     = stat.st_size
│   │   └─ modified_time = datetime.fromtimestamp(stat.st_mtime)  ※ naive datetime
│   │
│   └─ found.append(VideoFile(...))
│       → 次のエントリへ（ループ先頭に戻る）
│
└─ [9] return found
```

---

## 詳細フロー

### 1. root の Path 化

- 入力の `root`（`str` または `Path`）を `Path(root)` で `Path` オブジェクトに変換する
- 変換後の変数名は `root_path`
- root が存在しない場合の事前チェックは行わない（→ [未決事項](#未決事項) 参照）

### 2. extensions の決定

2つの経路がある:

| 条件 | 経路 |
|---|---|
| `extensions` が `None` | `DEFAULT_VIDEO_EXTENSIONS`（`{".ts", ".mp4", ".mkv", ".m2ts"}`）をそのまま使用 |
| `extensions` が指定されている | `{ext.lower() for ext in extensions}` でセット生成（小文字に正規化） |

結果は `target_extensions: set[str]` として保持する。
正規化は feature 内で行い、entrypoint 側では行わない。

### 3. 結果リスト初期化

- `found: list[VideoFile] = []` を空リストで初期化する
- `rglob` の走査が始まる前に初期化する

### 4. 再帰走査ループ

- `root_path.rglob("*")` でジェネレータを得て、エントリを1件ずつ取り出す
- 走査順序は `Path.rglob()` の OS・ファイルシステム依存の順序に従う
- 明示的なソートは行わない（→ [未決事項](#未決事項) 参照）

各エントリは以下の手順 5〜9 で処理する。

### 5. max_files 判定

- `max_files` が `None` の場合は判定をスキップする
- `max_files` が指定されており `len(found) >= max_files` の場合は `break` する
  - ループを抜けて `found` を返す（手順 9 へ）
- まだ上限に達していない場合は次の判定（手順 6）へ進む

**注意:** max_files 判定は `is_file()` および拡張子チェックより先に行う（実装と同順）。

### 6. 対象ファイル判定

以下の複合条件を1つの判定として扱う（`or` 条件）:

```text
not path.is_file() または path.suffix.lower() not in target_extensions
```

- いずれかが真の場合は `continue`（このエントリをスキップして次へ）
- 両方が偽の場合のみ手順 7 に進む

**`is_file()` の挙動注記:**
`Path.is_file()` はシンボリックリンクを辿る可能性がある（リンク先がファイルであれば `True`）。
既存 PoC の挙動を踏襲し、追加の除外処理は行わない（→ [未決事項](#未決事項) 参照）。

### 7. stat 取得

- `path.stat()` を呼び出し、ファイルサイズ・更新日時を取得する
- `OSError` が発生した場合は `continue`（このファイルをスキップ、ループを続行）
  - 呼び出し元（entrypoint）へは伝播しない
  - ログ出力・REVIEW 行生成はこの feature では行わない
- 成功した場合は `stat` オブジェクトを手順 8 で使用する

### 8. VideoFile 生成

`VideoFile` を生成して `found` に追加する。

| フィールド | 取得元 |
|---|---|
| `file_path` | `path`（`Path` オブジェクトのまま） |
| `file_name` | `path.name`（`Path.name` プロパティ） |
| `file_size` | `stat.st_size`（バイト単位の整数） |
| `modified_time` | `datetime.fromtimestamp(stat.st_mtime)` |

**`modified_time` の注記:**
`datetime.fromtimestamp()` は naive datetime（ローカル時刻、タイムゾーン情報なし）を返す。
timezone 変換・UTC 正規化はこの feature では行わない（→ [未決事項](#未決事項) 参照）。

### 9. 結果返却

- ループが自然終了（全エントリ処理済み）または `break`（max_files 到達）で抜けた後、`found` を返す
- 対象ファイルが 0 件の場合は空リスト `[]` を返す（エラーではない）
- 結果の順序は `rglob("*")` の走査順に依存する

---

## 分岐・例外フロー

| 状況 | 発生箇所 | 対応 |
|---|---|---|
| `max_files` に達した | 手順5（ループ先頭） | `break`。それまでに収集した `found` を返す |
| `path.is_file()` が `False`（ディレクトリ等） | 手順6（複合条件） | `continue`。次のエントリへ |
| `path.suffix.lower()` が対象外 | 手順6（複合条件） | `continue`。次のエントリへ |
| `path.stat()` で `OSError` が発生 | 手順7 | `continue`。このファイルをスキップ。呼び出し元へ非伝播 |
| 対象ファイルが 0 件 | 手順9 | 空リストを返す（正常終了） |
| `root_path.rglob()` で例外が発生（root 不存在等） | 手順4（ループ開始時） | この feature では捕捉しない。entrypoint へ伝播する（→ [未決事項](#未決事項) 参照） |

---

## entrypoint との境界

`scan_video_files()` はここで終了する。以下は entrypoint が担当する。

| 処理 | 担当 |
|---|---|
| `scan_video_files()` の呼び出し | entrypoint |
| CLI 引数（`--root`・`--max-files`）の受け取り | entrypoint |
| 設定ファイル（`video_extensions`）の読み込み | entrypoint |
| `list[VideoFile]` の受け取りと後続 feature への渡し | entrypoint |
| root が存在しない場合の事前チェックや例外処理 | entrypoint（候補、未確定） |
| スキャン件数の `--verbose` 出力 | entrypoint |
| HD フィルタ（height による除外） | entrypoint（メタデータ取得後に判断） |
| REVIEW 行生成・レポート出力 | entrypoint / `060_generate_report` |

---

## 後続 feature への接続

`scan_video_files()` が返す `list[VideoFile]` は entrypoint 経由で以下の feature に渡される。

| 後続 feature | 受け取るフィールド | 処理内容 |
|---|---|---|
| `020_extract_metadata` | `VideoFile.file_path` | ffprobe を呼び出して duration・解像度・コーデックを取得する |
| `030_extract_movie_attributes` | `VideoFile.file_path`（ファイル名部分） | ファイル名から映画関連キーワードを抽出する |

**実行順の注記:**
feature 番号は設計上の処理グループ順を示す。実際の呼び出しでは `030_extract_movie_attributes` が `020_extract_metadata` より先に呼ばれる場合がある。呼び出し順は entrypoint / orchestration 側が制御する。

---

## 未決事項

| 項目 | 内容 | このフローでの扱い |
|---|---|---|
| root が存在しない場合の扱い | `rglob()` が例外を発生させる可能性がある | この feature 内では捕捉しない。entrypoint へ伝播する。事前チェックの実施は後続判断 |
| 走査結果のソート順保証 | `rglob("*")` の走査順に依存し、OS・ファイルシステムにより変わりうる | 明示的なソートは行わない。順序保証が必要かは後続判断 |
| `modified_time` のタイムゾーン | `datetime.fromtimestamp()` は naive datetime を返す | timezone 変換・UTC 正規化はこの feature では行わない。必要性は後続判断 |
| シンボリックリンクの扱い | `path.is_file()` はシンボリックリンクを辿る可能性がある | 既存 PoC 踏襲。追加の除外処理は行わない。厳密な制御が必要かは後続判断 |

---

## 後続作業

1. この `22_flow.md` を人間がレビューする
2. 必要に応じて `22_flow.md` を修正する
3. `23_test_plan.md` を作成する（OSError スキップ・max_files 打ち切り・拡張子大文字小文字・modified_time の型の扱いを中心に）
4. `24_review_checklist.md` を作成する
