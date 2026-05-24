# 既存PoC から作成した feature の 20_spec.md をレビューしてください

あなたは、このリポジトリのAI駆動開発ルールに従うレビュー担当です。

このプロンプトは、`docs/<target_name>/features/<feature_id>/20_spec.md` をレビューし、`25_review_result.md` を作成するためのものです。

このプロンプトファイルは直接書き換えず、チャットでこのファイルのパスと「入力パラメータ」を渡して使います。

---

# 目的

`prompts_conversion/create_feature_spec_from_existing_source.md` を使って作成した feature の `20_spec.md` が、既存PoCのソースコード・テスト・`10_overview.md`・`inventory.md`・`human_decisions.md` と整合しているかをレビューする。

レビュー結果は `25_review_result.md` として記録する。

このプロンプトでは:

- `20_spec.md` を修正しない
- `21_design.md` 以降を作成しない
- `original/`・`src/`・`tests/` を変更しない
- レビュー結果ファイルだけを作成する

指摘の反映は、人間がレビュー結果を確認したあとに、別作業としてAIに依頼する想定。

---

# 利用タイミング

`prompts_conversion/create_feature_spec_from_existing_source.md` で feature の `20_spec.md` を作成したあと、`21_design.md` 着手前に実行する。

`20_spec.md` の人間レビュー前にAIが一度レビューを通すことで、明らかなズレ・誤読・先取りを早めに洗い出す。

---

# 入力パラメータ

利用者は、チャットで以下を指定します。

| パラメータ | 説明 | 例 |
|---|---|---|
| `target_name` | コマンド/アプリ名 | `recording_cleanup` |
| `feature_id` | feature フォルダ名（番号プレフィックス付き） | `030_extract_movie_attributes` |
| `feature_display_name` | feature の表示名（短い説明） | `extract_movie_attributes` |
| `spec_file` | レビュー対象の `20_spec.md` のパス | `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md` |
| `source_files` | 主な参照元ソースファイルのパス（1つ以上） | `original/recording_cleanup_poc/recording_cleanup/movie_rules.py` |
| `related_files` | 関連ファイルのパス（テスト等、省略可） | `original/recording_cleanup_poc/tests/test_movie_rules.py` |
| `output_file` | 作成する `25_review_result.md` のパス | `docs/recording_cleanup/features/030_extract_movie_attributes/25_review_result.md` |
| `supplemental_review_points` | 人間が追加したいレビュー観点（省略可） | `version_keywords の順序根拠を重点確認する` |

---

# 参照対象

以下を読んでから作業を開始してください。

- `AGENTS.md`
- `docs/<target_name>/10_overview.md`
- `docs/<target_name>/_conversion/inventory.md`
- `docs/<target_name>/_conversion/human_decisions.md`
- `prompts_conversion/create_feature_spec_from_existing_source.md`
- `<spec_file>`（レビュー対象）
- `<source_files>` に指定された各ファイル（読み取り専用）
- `<related_files>` に指定された各ファイル（読み取り専用、省略可）
- `docs/templates/20_spec_template.md`
- 必要に応じて同じ feature フォルダ内の既存レビュー結果
- 必要に応じて他 feature の `25_review_result.md`（レビュー観点の参考用）

存在しないファイルがある場合は、存在する関連ファイルを優先して参照してください。  
存在しないファイルを理由に作業を停止しないでください。

---

# 作成するファイル

- `<output_file>`（`25_review_result.md`）のみ

---

# 変更してよい範囲

- `<output_file>` に指定されたファイル（新規作成）

---

# 変更してはいけない範囲

明示指示がない限り、以下は変更しないでください。

- `original/` 配下のすべてのファイル
- `src/` 配下のすべてのファイル
- `tests/` 配下のすべてのファイル
- `AGENTS.md`
- `README.md`
- `docs/conversion/`
- `docs/templates/`
- `docs/<target_name>/10_overview.md`
- `docs/<target_name>/_conversion/`
- `<spec_file>`（レビュー対象の `20_spec.md`）
- 同じ feature フォルダ内の `21_design.md`・`22_flow.md`・`23_test_plan.md`・`24_review_checklist.md`
- 他の feature docs
- `prompts/`
- `prompts_conversion/`

---

# レビュー方針

## 指摘の分類

レビュー結果は以下の3種別に分けて記述してください。

| 種別 | 扱い |
|---|---|
| **A指摘** | `21_design.md` 作成前に修正した方がよい点。仕様の誤り・整合違反・責務境界違反・改善混入など、設計に影響する点 |
| **B指摘** | `21_design.md` 作成時に注意すべき点。spec として致命的ではないが、設計段階で踏まえておきたい点。記述の不正確さ・テストカバレッジの偏り・補強が必要な観点など |
| **C指摘** | 共通プロンプト（`prompts_conversion/create_feature_spec_from_existing_source.md` など）への改善候補。今すぐの修正対象ではないが、次の feature でも再発しやすいパターン |

## 総合判定の出し方

| 判定 | 条件 |
|---|---|
| **GO** | A指摘がなく、B/C指摘のみ。21_design.md 作成へ進める |
| **条件付きGO** | A指摘があるが軽微で、限定的な修正で 21_design.md 作成に進めると判断できる |
| **STOP** | A指摘が複数あり、spec の前提が崩れている。21_design.md 作成前に spec の見直しが必要 |

迷う場合は安全側に倒し、**条件付きGO** を選んでください。  
**STOP** は spec の構造的な問題がある場合に限ってください。

## レビューの姿勢

- spec の改善案を勝手に書き込まず、指摘として残す
- 未決事項を AI が勝手に解決しない
- 「おそらく〜だと思われる」のような推測でレビューを下さない
- ソースコード・テスト・overview と矛盾しているかどうかをコードで確認する
- spec の文言を読み流さず、原典（ソース・テスト）と突き合わせる

---

# レビュー観点

## 1. 既存ソースとの整合

`<source_files>` のコードを読み、`20_spec.md` の記述と矛盾していないかを確認してください。

- 関数・クラス・データ構造の名前が一致しているか
- 引数・型・デフォルト値が一致しているか
- 返値の型・フィールド・プロパティが一致しているか
- エラー処理・例外捕捉・フォールバック（`stderr → stdout → str(exc)` 等）が一致しているか
- 外部依存（外部コマンド・ライブラリ）の有無が一致しているか
- コレクション型出力（`tuple`・`list`・`set` 等）の順序根拠・重複除去・空コレクションの扱いが正しいか
- `None` 入力・空文字列・境界値の扱いが正しいか
- 既存PoCにない改善・リファクタリングが仕様に混入していないか

特に、`except` 節で複数の例外型を捕捉している場合に「等」で省略していないか、エラーメッセージのフォールバック優先順位が正しく記述されているかを確認してください。

## 2. 既存テストとの整合

`<related_files>` のテストを読み、`20_spec.md` の記述と矛盾していないかを確認してください。

- 既存テストで確認されている挙動が spec に含まれているか
- 既存テストと矛盾する記述がないか
- 既存テストにないがソースから読み取れる重要挙動が spec に含まれているか
- 既存テストでカバーされていない関数・分岐がある場合、`23_test_plan.md` 作成時の補強観点として残せているか
- spec が既存テストより過剰に仕様を広げていないか

## 3. overview / inventory / human_decisions との整合

- feature の責務が `10_overview.md` の feature 構成・処理フローと矛盾していないか
- `inventory.md` の feature 候補欄と矛盾していないか
- `human_decisions.md` の確定済み判断と矛盾していないか
- `human_decisions.md` の「人間確認が必要」とされた点を AI が勝手に確定していないか
- 後続 feature や entrypoint の責務を先取りしていないか

## 4. 責務境界

- entrypoint の責務（CLI引数・設定読み込み・ループ制御・標準出力・終了コード）を feature に含めていないか
- 前段 feature の責務を含めていないか
- 後続 feature の責務を先取りしていないか
- `src/common/` への共通化を勝手に確定していないか
- 外部依存を勝手に置き換えていないか
- 実装改善・リファクタリングを仕様に混ぜていないか
- ファイル削除・移動・リネーム等、コマンド全体の責務外を含めていないか

## 5. 未決事項の扱い

- 既存PoCのコードから読み取れない点が「未決事項」に残されているか
- 人間判断が必要な点を AI が勝手に確定していないか
- 仕様候補（「既存PoCでは〜している」）と確定仕様が混ざっていないか
- 後続 feature 側で判断すべきことを先取りしていないか
- `10_overview.md` で未決とされている項目が、spec 側でも未決として継承されているか

## 6. feature 種別ごとの確認

feature の性質に応じて、該当する観点を重点的に確認してください。

### 外部コマンド・subprocess 系 feature（例: `020_extract_metadata`）

- 捕捉している例外型を「等」で省略していないか（`OSError` と `subprocess.SubprocessError` を両方列挙しているか等）
- エラーメッセージのフォールバック優先順位（`stderr → stdout → str(exc)` 等）を明記しているか
- `stdout` / `stderr` / `returncode` / `timeout` の扱いが正しいか
- タイムアウト値などのハードコード値の出所が明記されているか
- bytes 出力のデコード方針（UTF-8 / `errors="replace"` 等）が明記されているか
- 実コマンド実行と単体テスト（モック）の境界が整理されているか

### 外部依存なし・ルール抽出系 feature（例: `030_extract_movie_attributes`）

- 「例外が発生しない想定」であることが明記されているか
- `None` 入力・空文字列・空コレクション・パス渡し等の境界値での動作が整理されているか
- マッチしない場合の返値（空コレクション / フラグ全 False 等）が明記されているか
- 存在しない外部コマンド失敗や I/O 失敗を想像で追加していないか
- 標準ライブラリのみで動作することが明記されているか

### コレクション型出力を持つ feature

- 順序の根拠が正しいか（入力順 / 出現順 / 処理順 / 定数定義順 / ソート順 / 順序保証なし）
- 「ファイル名内での出現順」「入力順」などを推測で書いていないか
- 重複除去の有無と方法（`dict.fromkeys` / `set` / 明示的な比較等）が明記されているか
- 空コレクション・`None` の扱いが明記されているか

## 7. 共通プロンプト適用結果

以下を確認し、共通プロンプトの効き方を見てください。

- 他 feature 専用の表現（例: ffprobe / VideoMetadata の話など）が今回の feature の spec に混入していないか
- 入力・出力・責務・対象外・entrypoint境界・後続接続・未決事項の各セクションが揃っているか
- feature 種別に合わせた粒度になっているか
- spec の改善混入が抑止されているか
- 共通プロンプト自体に改善余地があれば C指摘 に記載する（共通プロンプトはこの作業では修正しない）

---

# 出力ファイルの構成

`<output_file>` を以下の構成で作成してください。

`<feature_id>` は実際の値に置き換えてください。確認項目欄は feature の内容に合わせて適宜追加・省略してかまいません（ただし「判定」「コメント」の列構成は維持する）。

```markdown
# <feature_id> 仕様レビュー結果

## レビュー対象

- 対象ファイル: <spec_file>
- 参照ファイル:
  - <source_files に指定された各ファイル>
  - <related_files に指定された各ファイル>
  - docs/<target_name>/10_overview.md
  - docs/<target_name>/_conversion/inventory.md
  - docs/<target_name>/_conversion/human_decisions.md
  - prompts_conversion/create_feature_spec_from_existing_source.md

## 総合判定

**GO** / **条件付きGO** / **STOP** のいずれかを記載してください。

理由を短く（2〜4文程度）説明してください。

## 良い点

レビューとして有用な良い点を箇条書きで記載してください。
過剰に褒めず、後続作業（21_design.md・23_test_plan.md 等）に役立つ点に絞ってください。

## 指摘事項

### A. 21_design.md 作成前に修正した方がよい点

21_design.md 作成へ進む前に修正した方がよい点を記載してください。
それぞれに「何が」「なぜ問題か」「修正の方向性（spec の表現として）」を簡潔に書いてください。
なければ「**なし**」と記載してください。

### B. 21_design.md 作成時に注意すべき点

今すぐ 20_spec.md を直さなくてもよいが、21_design.md・22_flow.md・23_test_plan.md 作成時に注意すべき点を記載してください。
なければ「**なし**」と記載してください。

### C. 共通プロンプトへの改善候補

`prompts_conversion/create_feature_spec_from_existing_source.md` を今後改善するとしたら、どの観点を足すとよいかを記載してください。
今回は共通プロンプトを修正しません。
なければ「**なし**」と記載してください。

## 既存ソースとの整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 関数・クラスの名前 | OK / 要確認 | ... |
| 引数・型・デフォルト | OK / 要確認 | ... |
| 返値の型・フィールド | OK / 要確認 | ... |
| 例外捕捉・フォールバック | OK / 要確認 | ... |
| 外部依存の有無 | OK / 要確認 | ... |
| コレクション型出力 | OK / 要確認 / 該当なし | ... |
| 境界値・None 入力 | OK / 要確認 | ... |
| 改善混入の有無 | OK / 要確認 | ... |

feature の内容に応じて行を追加・削除してかまいません。

## 既存テストとの整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| テストで確認済みの挙動 | OK / 要確認 | ... |
| テストと矛盾する記述 | OK / 要確認 | ... |
| テスト未カバーの挙動 | OK / 要確認 | ... |
| spec の過不足 | OK / 要確認 | ... |

## overview / inventory / human_decisions との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 10_overview.md との整合 | OK / 要確認 | ... |
| inventory.md との整合 | OK / 要確認 | ... |
| human_decisions.md との整合 | OK / 要確認 | ... |
| 未決事項の継承 | OK / 要確認 | ... |

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| entrypoint 境界 | OK / 要確認 | ... |
| 前段 feature 境界 | OK / 要確認 / 該当なし | ... |
| 後続 feature 境界 | OK / 要確認 / 該当なし | ... |
| common 化 | OK / 要確認 | ... |
| 外部依存の置き換え | OK / 要確認 / 該当なし | ... |
| 実装改善の混入 | OK / 要確認 | ... |

feature の構成に応じて、具体的な後続 feature 名で行を追加してかまいません（例: 「020_extract_metadata 境界」「060_generate_report 境界」など）。

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| <未決事項の項目> | OK / 要確認 | ... |

spec 内に挙がっている未決事項を列挙し、それぞれが勝手に確定されていないかを確認してください。

## feature 種別ごとの重点確認

feature の性質に応じて、該当する観点のみテーブル形式で記載してください。
該当しない種別の見出しは省略してかまいません。

### 外部コマンド・subprocess 系（該当する場合のみ）

| 確認項目 | 判定 | コメント |
|---|---|---|
| 例外型の列挙 | OK / 要確認 | ... |
| エラーメッセージ優先順位 | OK / 要確認 | ... |
| stdout / stderr / returncode | OK / 要確認 | ... |
| タイムアウト・デコード方針 | OK / 要確認 | ... |
| モック境界 | OK / 要確認 | ... |

### 外部依存なし・ルール抽出系（該当する場合のみ）

| 確認項目 | 判定 | コメント |
|---|---|---|
| 例外なし明記 | OK / 要確認 | ... |
| 境界値入力の整理 | OK / 要確認 | ... |
| マッチしない場合の返値 | OK / 要確認 | ... |
| 想像で追加した失敗の有無 | OK / 要確認 | ... |

### コレクション型出力（該当する場合のみ）

| 確認項目 | 判定 | コメント |
|---|---|---|
| 順序の根拠 | OK / 要確認 | ... |
| 推測表現の有無 | OK / 要確認 | ... |
| 重複除去 | OK / 要確認 | ... |
| 空コレクション・None | OK / 要確認 | ... |

## 共通プロンプト適用結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| 他 feature 専用表現の混入 | OK / 要確認 | ... |
| セクションの揃い | OK / 要確認 | ... |
| feature 種別に合った粒度 | OK / 要確認 | ... |
| 改善混入の抑止 | OK / 要確認 | ... |
| 他 feature への再利用性 | OK / 要確認 | ... |

## 次に進む場合の前提

**GO** または **条件付きGO** の場合、`21_design.md` 作成へ進む前提を箇条書きで記載してください。

例:

- `original/` は読み取り専用のまま参照する
- `21_design.md` では <主要なデータクラス・関数> の設計に進む
- <重要な仕様判断> は既存PoC の挙動を維持する
- <未決事項> は未決のまま維持する
- 候補種別判定・レポート出力等、後続 feature の責務には踏み込まない

**STOP** の場合は、このセクションを省略するか、「STOP のため、まず spec 側の修正を先行する」とのみ記載してください。
```

---

# 禁止事項

- `<spec_file>`（レビュー対象の `20_spec.md`）を変更しないでください
- `original/` 配下を変更しないでください
- `src/` 配下を変更しないでください
- `tests/` 配下のファイルを変更・新規作成しないでください
- `21_design.md`・`22_flow.md`・`23_test_plan.md`・`24_review_checklist.md` を作成しないでください
- 実装コード（`src/` 側のファイル）を作成しないでください
- テストコード（`tests/` 側のファイル）を作成しないでください
- `AGENTS.md`・`docs/templates/`・`prompts/`・`prompts_conversion/` を変更しないでください
- `docs/<target_name>/_conversion/` 配下を変更しないでください
- `docs/<target_name>/10_overview.md` を変更しないでください
- レビュー中に発見した問題をその場で `20_spec.md` に修正しないでください
- 未確定事項をレビュー中に確定しないでください
- 「おそらく〜だと思われる」のような推測で判定を下さないでください
- C指摘として共通プロンプトの改善余地を書いてよいが、共通プロンプト自体は修正しないでください

---

# 作業後の報告

作業後は、以下を簡潔に報告してください。

1. 作成したファイル
2. 参照したファイル
3. 変更しなかった範囲
4. 総合判定（**GO** / **条件付きGO** / **STOP**）
5. A指摘の有無（あれば件数と主旨）
6. B指摘の有無（あれば件数と主旨）
7. C指摘の有無（あれば件数と主旨）
8. 次に実施するとよさそうな作業
