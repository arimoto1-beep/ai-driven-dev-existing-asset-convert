# 010_scan_files 関数設計レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/010_scan_files/21_design.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/010_scan_files/20_spec.md`
  - `docs/recording_cleanup/features/010_scan_files/25_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/scanner.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/templates/21_design_template.md`

---

## 総合判定

**GO**

`scanner.py` との整合に問題はなく、`20_spec.md` の内容が適切な粒度で設計に反映されている。`25_review_result.md` の B 指摘（naive datetime・シンボリックリンク）も漏れなく取り込まれており、未決事項は未決のまま残されている。以下の B・C 指摘はあるが、`22_flow.md` 作成を阻害する問題ではない。

---

## 良い点

- `VideoFile` の `frozen=True`、4フィールドの型、`file_name = path.name` の取得元まで明記されており、実装時の判断余地を残していない
- `処理手順` のステップが `scanner.py` の実装ループと1対1で対応しており、コードを読まなくても設計から実装が導ける構造になっている
- `scan_video_files()` の副作用（なし）と外部依存（標準ライブラリのみ）が明示されており、テスト容易性が設計段階で担保されている
- `entrypoint との責務境界` テーブルが `20_spec.md` の内容を正確に引き継いでおり、「root 存在チェックは entrypoint 候補、未確定」と正直に記載されている
- `common化候補` が候補として記録されており、影響を受ける feature 全5件（020〜060）が列挙されている。確定にはなっていない
- `未決事項` が4件（root 不存在・ソート順・timezone・シンボリックリンク）として明示されており、いずれも `25_review_result.md` の指摘を踏まえた方針が付記されている

---

## 指摘事項

### A. 22_flow.md 作成前に修正した方がよい点

なし。

### B. 22_flow.md 作成時に注意すべき点

**B-1. 22_flow.md でのフロー粒度の方針を事前に確認すること**

`処理手順` のステップ 4 は「`rglob("*")` でエントリを1件ずつ処理する」というループ全体をひとつのステップとして記述しており、内部の条件チェックをサブステップ a〜d で表現している。

`22_flow.md` を作成する際、以下の選択肢がある:

- **案A**: entrypoint → `scan_video_files()` 呼び出しフローと、`scan_video_files()` 内部のループフローを別々のフロー図として記述する
- **案B**: `scan_video_files()` 内部のループフロー1本に絞り、entrypoint からの呼び出しは前提として省略する

どちらでも `21_design.md` の記述と矛盾しないが、22_flow.md 作成前に方針を決めておくと作業がスムーズになる。

**B-2. ステップ 4b の複合条件を 22_flow.md でどう表現するかを検討すること**

`scanner.py` の実装では `is_file()` と suffix チェックは `or` で結合した1行の `if` 文になっている（`if not path.is_file() or path.suffix.lower() not in target_extensions: continue`）。

`21_design.md` の `処理手順` ではこれを「is_file() が False **または** 拡張子が対象外の場合はスキップ」と正確に記述している。22_flow.md のフロー図でこれを描く場合、1つの複合判定ブロックにするか、2つの判定ブロックに分けるかを判断すること。実装に合わせて1つの複合ブロックにするのが自然。

### C. 表現上の軽微な改善候補

**C-1. テンプレートの一部見出しが省略されている点**

`docs/templates/21_design_template.md` には `## 今回やらないこと` と `## レビュー観点` の見出しがある。テンプレートは「不要な章がある場合も削除せず、『今回は対象外』と記載してください」と指示している。

ただし、今回の `21_design.md` の見出し構成は利用者が明示的に指定したものであり、テンプレートとの相違は意図的なもの。大きな問題ではなく、後続作業で困る性質のものでもない。

---

## scanner.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| `DEFAULT_VIDEO_EXTENSIONS` | OK | `{".ts", ".mp4", ".mkv", ".m2ts"}` が一致 |
| `VideoFile` | OK | `frozen=True`、4フィールドの名前・型・取得元が一致 |
| `scan_video_files` シグネチャ | OK | `root: str \| Path`、`extensions: list[str] \| set[str] \| None = None`、`max_files: int \| None = None` が一致 |
| `extensions` 正規化 | OK | `None` 時は `DEFAULT_VIDEO_EXTENSIONS`、各要素を `.lower()` で正規化してセット生成 |
| `root` Path 化 | OK | `Path(root)` への変換が手順ステップ1に明記されている |
| `rglob` 走査 | OK | `root_path.rglob("*")` のパターンが一致 |
| `is_file` / `suffix` 判定 | OK | `is_file()` が `False` または `suffix.lower()` が対象外でスキップ（`or` 条件）が一致 |
| `OSError` スキップ | OK | `except OSError: continue` で対象ファイルをスキップ、呼び出し元へ非伝播 |
| `modified_time` | OK | `datetime.fromtimestamp(stat.st_mtime)` を明記。naive datetime（ローカル時刻）であることも明記されている |
| `max_files` | OK | `len(found) >= max_files` のタイミングで `break`（走査打ち切り）が一致 |

---

## 20_spec.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 目的 | OK | 「再帰走査して VideoFile リストを返す」「ファイルシステム情報のみを収集」がそのまま反映されている |
| 入力 | OK | `root`・`extensions`・`max_files` の型・省略可否・説明が一致 |
| 出力 | OK | `list[VideoFile]`、空リスト返却の条件が一致 |
| 対象外 | OK | `ffprobe`・`movie_rules`・`fingerprint`・HD フィルタ・削除/移動が責務境界テーブルおよびエラー処理方針に反映されている |
| `entrypoint` 境界 | OK | CLI 引数・設定読み込み・verbose 出力・REVIEW 行生成が entrypoint 側と明記されており、`20_spec.md` の責務境界テーブルと矛盾なし |
| 後続 feature 接続 | OK | 020 が `file_path` を ffprobe 呼び出しに使用し、030 がファイル名部分を keyword 抽出に使用することが明記されている |
| 未決事項 | OK | root 不存在・ソート順の2件が未決事項テーブルに残されており、設計内で確定していない |

---

## B指摘反映確認

| 指摘 | 判定 | コメント |
|---|---|---|
| naive datetime | OK | `VideoFile` の設計上の注意点と未決事項テーブルの両方で「naive datetime（タイムゾーン情報なし）」「timezone 変換・UTC 正規化は行わない」が明記されている |
| シンボリックリンク | OK | 未決事項テーブルで `is_file()` がシンボリックリンクを辿る可能性を明記し、追加の除外処理を入れない方針と後続判断への委ね方も記載されている |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `22_flow.md` では `scan_video_files()` の内部処理フロー（ループ・条件分岐・VideoFile 生成）を主題とする
- entrypoint からの呼び出しフローを含めるかどうかは `22_flow.md` 作成前に方針を確認する（B-1 参照）
- ステップ 4b の `is_file()` と suffix チェックの複合条件は、フロー図で1ブロックにまとめる方向で検討する（B-2 参照）
- root 不存在・ソート順・timezone・シンボリックリンクは引き続き未決事項として維持し、`22_flow.md` 内で勝手に確定しない
- `VideoFile` の common 化は候補として記録されているが、`22_flow.md` では確定しない
