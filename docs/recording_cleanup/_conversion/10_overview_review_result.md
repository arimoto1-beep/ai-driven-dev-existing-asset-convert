# 10_overview レビュー結果: recording_cleanup

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/10_overview.md`
- 参照ファイル:
  - `docs/recording_cleanup/_conversion/inventory.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`
  - `docs/conversion/README.md`
  - `docs/conversion/target_recording_cleanup.md`
  - `docs/templates/10_overview_template.md`
  - `prompts/review_command.md`（レビュー観点の参照）

---

## 総合判定

**GO**

inventory.md と human_decisions.md の内容が適切な粒度で反映されており、未決事項も未決として残されている。責務境界も概ね明確。以下のB・C指摘はあるが、`010_scan_files` の `20_spec.md` 作成を阻害する問題ではない。

---

## 良い点

- inventory.md の処理フロー（スキャン→メタデータ→指紋→比較→レポート）と全6出力ファイルが漏れなく反映されている
- human_decisions.md のすべての推奨方針（外部ライブラリ許可・feature分割6候補・テスト方針等）が明確に反映されている
- 外部ライブラリ許可の根拠（「スターターキットの制約は既存PoCコンバートにそのまま適用しない」）が明文化されており、後続で判断の根拠を参照できる
- 未決事項がテーブル形式で整理されており、何を人間確認すべきかが明確
- `entrypoint に入れないこと` が具体的に列挙されており、feature docs 作成時に責務が流入しにくい構造になっている
- `original/`（読み取り専用）が複数箇所（変更しない範囲・変更時の注意点）で一貫して扱われている
- チューニング対象が「確定設定ではない」として本文から明示的に分離されている
- `src/recording_cleanup/`・`tests/recording_cleanup/` の変更可能範囲に「（移行後）」の注釈が付いており、現時点での誤変更を防ぎやすい

---

## 指摘事項

### A. feature docs 作成前に修正した方がよい点

なし。

### B. 後続作業で注意すべき点

**B-1. feature番号の処理順と実行順の不整合**

`機能一覧` での feature 番号（020_extract_metadata → 030_extract_movie_attributes）と、`処理の流れ` のステップ順（ステップ3 = 映画属性抽出 → ステップ4 = メタデータ取得）が逆になっている。

既存 PoC の `cli.py` では、各ファイルに対するループ内で `extract_movie_attributes()` を先に呼び、`probe_video()` を後に呼んでいる（参考情報用の属性抽出はファイル名だけで完結するため、ffprobe より先に実行している）。

番号プレフィックスが処理順を示す前提に立つと、`020_extract_metadata` と `030_extract_movie_attributes` の順が実行順と逆になっている。

feature docs 作成に進む前に、以下のどちらかを確認・決定すること:

- 番号は処理順を示す → 020 と 030 の番号を入れ替える
- 番号は論理的なグループ順であり、実行順と必ずしも一致しない → 処理の流れのステップ3・4の記述を「ステップ順 ≠ feature 番号順」として明示する

なお、`feature フォルダ名の番号プレフィックス要否` はすでに未決事項に残っており、この確認を含めて人間レビューで確定することが望ましい。

**B-2. entrypoint の責務「結果を出力先ディレクトリへ書き出す」の読み取り方**

`entrypoint の責務` に「結果を出力先ディレクトリへ書き出す」とある。既存 PoC では `main()` が `write_reports()`・`write_debug_pairs()`・`write_scanned_files()`・`write_summary()` を直接呼んでいるため、技術的には entrypoint が出力先を管理して `060_generate_report` 相当の機能を呼び出す構造になっている。

feature spec を作成する際、「entrypoint 自身がファイルを書き出す」と誤解されると、060_generate_report の責務との境界が曖昧になる可能性がある。

`060_generate_report` の `20_spec.md` 作成前に、「entrypoint は出力先パスを管理しつつ generate_report を呼ぶ」という境界を spec に明記するとよい。

### C. 表現上の軽微な改善候補

**C-1. 「このコマンドが担当しないこと」と「今回やらないこと」の重複**

`このコマンドが担当しないこと` に `original/ 配下のコード修正`・`src/ 側への実装移行（後続作業）` が含まれている一方、`今回やらないこと` にも同一の項目が列挙されている。

テンプレートの構造上の重複であり大きな問題ではないが、「担当しないこと（このコマンドの永続的な非担当）」と「今回やらないこと（現時点の作業制約）」を意図して区別しているなら、前者から後者寄りの項目を削除して整理すると読みやすくなる。

**C-2. 設定ファイル方針の設定箇所表記**

チューニング対象の表の「設定箇所」列にすべて `config.yaml` と書かれているが、実際には `config.example.yaml` が公開・標準設定の基準という方針（設定ファイル方針セクション）を踏まえると、`config.yaml`（または `config.example.yaml`）と書いた方が混乱を避けられる可能性がある。

---

## inventory.md 反映確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 目的 | OK | 「動画ファイルの重複候補を映像指紋で探索」「自動削除・移動は行わない」が正確に反映されている |
| 入力 | OK | CLI引数6項目と設定ファイルキーが漏れなく記載されている |
| 出力 | OK | 6種類の出力ファイルと候補種別の定義が反映されている |
| 処理フロー | OK | 8ステップで整理されており、inventory.md の概略フローと矛盾しない。ただしステップ3と4の順がfeature番号と逆（B-1参照） |
| feature候補 | OK | 6候補が番号付きで反映されている。対応既存ファイルも明記されている |
| チューニング候補 | OK | inventory.md の6候補がすべて表形式で反映されている |

---

## human_decisions.md 反映確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 外部ライブラリ許可 | OK | 外部依存方針セクションで明確に許可し、理由も記載されている |
| feature分割6候補 | OK | 機能一覧に010〜060として反映されている |
| cli.py の扱い | OK | entrypoint / orchestration として扱う方針が entrypoint責務セクションに反映されている |
| extract_frame_fingerprint() の保留 | OK | 今回やらないことと未決事項の両方に記載されている |
| config方針 | OK | 設定ファイル方針セクションで config.example.yaml 基準・config.yaml の追跡方針保留が反映されている |
| short_video_fallback | OK | チューニング対象として「デフォルト無効。有効化・無効化は実データでの比較結果を見て判断する」と反映されている |
| テスト方針 | OK | ffmpeg/ffprobeのモック戦略と手動テスト分離方針が反映されている |

---

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| extract_frame_fingerprint() | OK | 未決事項テーブルに記載。今回やらないことにも記載。確定として断定されていない |
| config.yaml の git 追跡方針 | OK | 「人間確認が必要（保留）」と明記されている |
| movie_rules.py の統合判断 | OK | feature分割方針に「統合する余地がある」として候補に留めている |
| common化 | OK | 今回やらないことに明記。common の扱いセクションで「AIは人間の明示指示なしに作成・更新しない」と明記 |
| src 側への移行方法 | OK | 今回やらないことに明記。実行単位に「（移行後想定）」と注釈されている |
| 実データによる閾値調整 | OK | 今回やらないことに明記。チューニング対象セクションで「実データでの確認を経て調整」と記載 |

番号プレフィックス（未決事項テーブルに「最終確定ではない」と記載）と、機能一覧・feature分割方針（010〜060を採用した記述）の間に若干の緊張感があるが、「採用しつつも確定していない」という意図は読み取れる。B-1で述べた実行順との整合確認を含めて、人間レビューで確定することを推奨する。

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `010_scan_files` は `scanner.py` を参照元として `20_spec.md` を作成する
- entrypoint との責務境界を意識し、「scan_files は VideoFile 一覧を返す。entrypoint はそれを受け取って後続処理を呼ぶ」という構造で記述する
- feature docs 作成時も未確定事項（番号プレフィックスの確定・extract_frame_fingerprint()の扱い等）を勝手に確定しない
- `040_build_fingerprint` の spec 作成前に、B-2 の境界（entrypoint vs generate_report のファイル書き出し責務）を意識しておく
- 020 と 030 の番号順と実行順の不整合（B-1）は、feature docs 作成前に人間が確認・決定することが望ましい
