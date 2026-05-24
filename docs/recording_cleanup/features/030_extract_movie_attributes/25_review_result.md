# 030_extract_movie_attributes 仕様レビュー結果

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
- 参照ファイル:
  - `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
  - `original/recording_cleanup_poc/tests/test_movie_rules.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/inventory.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`
  - `prompts_conversion/create_feature_spec_from_existing_source.md`

---

## 総合判定

**GO**

`movie_rules.py` との整合は全体的に正確で、責務境界・未決事項の扱いも適切。
軽微な記述の不正確さが1点あるが（`version_keywords` の順序説明）、21_design.md 着手を止めるほどの問題ではない。

---

## 良い点

- `MovieAttributes` の全フィールド・型・frozen dataclass である点が正確に記述されている
- `has_movie_signal` プロパティの条件（`is_movie OR bool(version_keywords) OR channel_hint is not None`）がソースと完全一致している
- キーワードセット（全8グループ・全キーワード）が漏れなく記載されている
- `movie_reference_note()` の差分対象4属性の列挙と、`is_letterbox` が対象外であることが明記されている
- `None` 入力での空文字列返却が両関数ともに正しく記述されている
- 候補種別判定に使われない（参考情報専用）という特性が冒頭・対象外・後続接続の3箇所で一貫して強調されている
- 外部依存なし・例外なしの性質が「エラー扱い」セクションで適切に表現されている
- 未決事項の4項目が勝手に確定されずに残されている

---

## 指摘事項

### A. 21_design.md 作成前に修正した方がよい点

**なし**

---

### B. 21_design.md 作成時に注意すべき点

**B-1. `version_keywords` の順序説明が正確ではない**

`20_spec.md` の「出力」セクションには「ファイル名内での出現順に重複除去して格納される」と記述されている。

しかし `movie_rules.py` の実装を確認すると、順序はファイル名内の出現位置ではなく**キーワードグループの処理順（`_matches_any()` の呼び出し順）**と、グループ内のキーワードタプル順によって決まる。

```python
# 処理順: MOVIE_KEYWORDS → SUBTITLED_KEYWORDS → DUBBED_KEYWORDS → ...
is_movie = _matches_any(name, MOVIE_KEYWORDS, matched)
is_subtitled = _matches_any(name, SUBTITLED_KEYWORDS, matched)
...
version_keywords=tuple(dict.fromkeys(matched))
```

例: `"字幕版 映画_サンプル.ts"` の場合、ファイル名内では "字幕版" が先だが、MOVIE_KEYWORDS が先に処理されるため `version_keywords=("映画_", "字幕版")` になる。

`spec` の例 `("映画_", "字幕版")` 自体は正しいが、説明文が誤解を招く。
`21_design.md` では「キーワードグループ処理順・グループ内はキーワードタプル順」として設計を記述すること。

**B-2. `movie_flags()` に対する既存テストが存在しない**

`test_movie_rules.py` のインポート文は `extract_movie_attributes` と `movie_reference_note` のみで、`movie_flags()` はテストされていない。

`23_test_plan.md` では以下の観点を補強すること:
- 各属性が True/False の組み合わせ時の表示文字列と "/" 区切り
- `None` 入力時に空文字列が返ること
- `channel_hint` が flags に既に含まれる場合・含まれない場合の出力

---

### C. 共通プロンプトへの改善候補

**C-1. コレクション型出力の順序保証に関するガイダンスが弱い**

`create_feature_spec_from_existing_source.md` の「既存ソースの読み方」セクションは、例外型の列挙や stderr/stdout のフォールバック優先順位を明示化するよう指示しているが、コレクション型（`tuple`・`list`）の出力フィールドに対して「順序の根拠・保証の有無」を確認・記述する観点が抜けている。

今回の `version_keywords` のように、「出現順」に見えて実は「処理順」であるケースは、仕様の正確性に影響する。

改善案:
> 「コレクション型（tuple・list）の出力フィールドは、順序の根拠（入力順/処理順/宣言順など）・重複除去の有無・Noneや空コレクションの扱いを明示してください」

**C-2. 外部依存のない feature における「エラー扱い」セクションの書き方ガイダンスが不足**

現プロンプトの「エラー扱い」ガイダンスは「外部コマンド・サブプロセスを使う feature」を前提にした記述が中心で、外部依存のないルール抽出系 feature に適用したとき「エラーは発生しない」が主旨のセクションになる。

今回の spec では対応できているが、AI が迷わないよう以下のガイダンスを補足すると再現性が上がる:

改善案:
> 「外部コマンド・外部ライブラリへの依存がない feature では、エラー扱いセクションには『例外が発生しない旨』と『境界値入力（None・空文字列・パス渡し等）での動作』のみを記載してください」

---

## movie_rules.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| MovieAttributes フィールド | OK | 全10フィールドの型・名前が一致 |
| frozen dataclass | OK | `@dataclass(frozen=True)` であることが正しく記述されている |
| has_movie_signal | OK | `is_movie or bool(version_keywords) or channel_hint is not None` と完全一致 |
| extract_movie_attributes 入力 | OK | `str \| Path`、返値 `MovieAttributes` が一致 |
| Path.name | OK | `Path(file_name).name` でファイル名部分のみを対象にする点が一致 |
| キーワードセット | OK | 全8グループ・全キーワードが正確に列挙されている |
| 部分文字列一致 | OK | `keyword in name` による部分文字列一致が正しく記述されている |
| 大文字小文字区別 | OK | 区別ありと正しく記述されている |
| version_keywords | 要確認 | 重複除去（`dict.fromkeys`）は正確。ただし「ファイル名内での出現順」という表現は不正確（実際はキーワードグループ処理順）→ B-1 参照 |
| channel_hint | OK | `is_wowow=True` のときのみ `"WOWOW"`、それ以外 `None` が一致 |
| movie_flags | OK | 表示文字列の内容・順序・`"/"` 区切り・`channel_hint` 末尾追記が一致 |
| movie_reference_note | OK | 差分対象4属性・返値の条件テーブルが一致 |
| is_letterbox 差分 | OK | `movie_reference_note()` がレターボックス差分を無視することが正しく記述されている |
| None 入力 | OK | 両関数とも `None` 入力で空文字列を返す点が一致 |

---

## test_movie_rules.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| キーワード判定 | OK | 字幕版・日本語吹替・WOWOW・レターボックスによるフラグ検出が spec でカバーされている |
| movie_flags | OK | テストは存在しないがソースから正確に記述されている。→ B-2 参照 |
| movie_reference_note | OK | 字幕/吹替差分 → TEXT_DIFF_NOTE、WOWOW差分 → TEXT_DIFF_NOTE、同一属性 → `""` が一致 |
| レターボックス差分 | OK | `test_letterbox_alone_does_not_build_reference_note` の挙動が spec に含まれている |
| None 入力 | OK | テストはないがソースから正確に記述されている |
| spec の過不足 | OK | テストで確認されている挙動は spec に含まれており、spec がテストを超えた仕様を勝手に追加していない |

---

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 010_scan_files 境界 | OK | ファイルパスの走査を「対象外」で明示 |
| 020_extract_metadata 境界 | OK | ffprobe / VideoMetadata への言及なし |
| 040_build_fingerprint 境界 | OK | 指紋生成を「対象外」で明示 |
| 050_compare_fingerprints 境界 | OK | 候補種別判定を「対象外」で明示 |
| 060_generate_report 境界 | OK | レポート整形・出力を「対象外」で明示。`movie_flags()`/`movie_reference_note()` の結果をレポートに含める判断も entrypoint / orchestration 側と記述されており、先取りしすぎていない |
| entrypoint 境界 | OK | ループ制御・`file_path` を渡す処理が entrypoint / orchestration 側と明記されている |
| 候補種別判定 | OK | 候補種別判定への不使用が冒頭・対象外・後続接続で一貫して明記されている |

---

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| 060_generate_report 統合判断 | OK | 勝手に確定せず「未決事項」に残されている。`10_overview.md` の記述を正確に引用している |
| is_cut / is_uncut 同時 True | OK | 既存 PoC の挙動として「排他していない」と記述し、仕様許容の可否は未決として残している |
| has_movie_signal 定義 | OK | 定義の妥当性を問う観点として未決に残している |
| channel_hint WOWOW のみ | OK | 理由未確認として未決に残している |
| キーワード設定ファイル化 | OK | 「今回やらないこと」に明記。勝手に仕様化していない |
| 正規表現化 | OK | 「今回やらないこと」に明記。勝手に仕様化していない |

---

## 共通プロンプト適用結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| 020 専用表現の混入 | OK | ffprobe・VideoMetadata・subprocess・タイムアウトへの言及はない |
| 入出力・責務・対象外 | OK | 入力（3関数）・出力（`MovieAttributes` + 2 str）・対象外・entrypoint境界・後続接続・未決事項のすべてのセクションが揃っている |
| ルール抽出系 feature への対応 | OK | 外部依存なし・例外なしの特性が「エラー扱い」セクションで適切に表現されている |
| 20_spec.md の粒度 | OK | キーワードリスト・フラグ出力順など仕様として必要な粒度は記載されている。ループの書き方・変数名等の実装詳細には踏み込んでいない |
| 改善混入の抑止 | OK | 「正規表現化」「設定ファイル化」等の改善は「今回やらないこと」に収め、仕様本文に混入していない |
| 他 feature への再利用性 | OK | 全体的に再利用可能な構造。ルール抽出系への適用課題は C-1・C-2 として記録 |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- `21_design.md` では `MovieAttributes` データクラス・`extract_movie_attributes()` / `movie_flags()` / `movie_reference_note()` の関数設計・モジュール配置に進む
- `version_keywords` の順序は「キーワードグループ処理順、グループ内はキーワードタプル順」として設計を記述する（「ファイル名内での出現順」ではない）
- キーワードマッチは既存 PoC の部分文字列一致（`keyword in name`）を維持する
- 正規表現化・設定ファイル化は未決事項として維持する
- `060_generate_report` との統合判断は未決事項として維持する
- 候補種別判定には使わない前提を維持する
- `movie_flags()` は既存テストが存在しないため、`23_test_plan.md` で補強する
