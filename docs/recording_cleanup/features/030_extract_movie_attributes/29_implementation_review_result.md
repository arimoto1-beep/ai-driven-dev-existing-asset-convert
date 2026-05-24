# 030_extract_movie_attributes 実装後レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

| ファイル | 種別 |
|---|---|
| `src/recording_cleanup/features/movie_rules.py` | 実装ファイル |
| `tests/recording_cleanup/features/test_movie_rules.py` | テストファイル |

参照ドキュメント:
- `docs/recording_cleanup/features/030_extract_movie_attributes/20_spec.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/21_design.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/22_flow.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/23_test_plan.md`
- `docs/recording_cleanup/features/030_extract_movie_attributes/24_review_checklist.md`
- `original/recording_cleanup_poc/recording_cleanup/movie_rules.py`
- `original/recording_cleanup_poc/tests/test_movie_rules.py`

---

## 総合判定

**GO**

仕様・設計・フロー・テスト計画との整合はすべて正確。original の `movie_rules.py` との機能差異は型アノテーションの追加のみ（設計書に明示された変更）。テスト70件がすべて合格しており、24_review_checklist.md の全チェック項目を満たしている。A 指摘はなし。

---

## 良い点

- 実装ロジックが `original/recording_cleanup_poc/recording_cleanup/movie_rules.py` と完全一致しており、キーワード定数・関数フロー・返値条件のすべてで差異がない
- `21_design.md` に沿って定数に `tuple[str, ...]` / `str` 型アノテーションを付与しており、既存 PoC よりも型情報が明確になっている
- `matched: list[str] = []` の初期化が8グループ処理の前の1箇所のみであり、全グループで同一リストを共有する設計が正しく実装されている
- `tuple(dict.fromkeys(matched))` による重複除去と Python 3.7+ 挿入順保証への依拠が正確
- `movie_reference_note()` の `if` 条件が `is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow` の4属性のみであり、`is_letterbox` / `is_uncut` / `is_cut` / `is_movie` が条件に含まれていない（差分対象外の正しい扱い）
- `channel_hint not in flags` チェックにより `is_wowow=True` 時の WOWOW 重複が防止されている
- `_FrozenError = getattr(dataclasses, "FrozenInstanceError", AttributeError)` により Python バージョン差異に対応した T-DA-01 の実装になっている
- `make_attrs()` ヘルパーが全10フィールドのデフォルト値を網羅しており、各テストが必要最小限の引数で `MovieAttributes` を構築できている
- 23_test_plan.md の ID 体系（T-DA / T-EX / T-VK / T-MA / T-FL / T-RN / T-BD）に対応したクラス分類になっており、テスト計画との対応が追いやすい
- `movie_flags()` の全13テスト（T-FL-01〜T-FL-13）が追加されており、original のテストで未カバーだった観点が完全に補強されている
- `_matches_any()` の直接テスト（T-MA-01〜T-MA-07）が含まれており、`matched` リストへの破壊的変更（T-MA-04）とグループ内複数マッチ（T-MA-05）が独立して確認できている
- 外部モック・ファイルアクセスを一切使わない単体テスト方針が徹底されている

---

## 指摘事項

### A. 実装完了前に修正した方がよい点

**なし**

---

### B. 今後の実装・レビュー時に注意すべき点

**B-1. T-VK-03 の検証内容が T-VK-02 と重複している**

`test_vk_02` は `"映画_サンプル 字幕版.ts"` で `version_keywords == ("映画_", "字幕", "字幕版")` を厳密な等値で確認している。`test_vk_03` は同じファイル名を使い `"字幕" in result.version_keywords` と `"字幕版" in result.version_keywords` の部分確認を行っている。

T-VK-03 の部分確認は T-VK-02 の等値確認に包含されており、論理的に重複している。27_flow_review_result.md B-1 の「グループ内複数マッチ」という観点を明示するための意図的な分離と読めるが、次の feature のテスト設計時に参考として意識するとよい。

**今後の作業で注意すべきこと:**
- 同一ファイル名に対して「内容の包含関係にあるアサーション」を別テストに分けるかどうかは、可読性とのトレードオフで判断する
- 今回は「グループ内複数マッチ」という観点を強調するための分離として適切であるため、修正不要

---

**B-2. `make_attrs` の型注釈 `defaults: dict` が未パラメータ化**

```python
def make_attrs(**kwargs) -> MovieAttributes:
    defaults: dict = dict(...)
```

`defaults: dict` は型パラメータがなく、型チェッカーに対して不正確な注釈になっている。`dict[str, Any]`（または `Any` をインポートして `dict[str, Any]`）の方が意図を正確に表現できる。機能への影響はなく、テストコードとして許容範囲内だが、将来的に型チェックを強化する場合に気になる可能性がある。

**今後の作業で注意すべきこと:**
- テストファイルに型チェック（mypy 等）を導入する場合は修正を検討する
- 今回は実害がないため修正不要

---

**B-3. モジュールパスが original と異なる**

| 区分 | ファイルパス | import パス |
|---|---|---|
| original (参照実装) | `recording_cleanup_poc/recording_cleanup/movie_rules.py` | `from recording_cleanup.movie_rules import ...` |
| 新実装 | `src/recording_cleanup/features/movie_rules.py` | `from recording_cleanup.features.movie_rules import ...` |

AGENTS.md の `features/` 直下にモジュールを置く方針に従っており、意図的な差異である。entrypoint 実装時（または将来の feature 連携時）に import パスが参照実装のサンプルとは異なることに注意が必要。

**今後の作業で注意すべきこと:**
- entrypoint や他 feature の設計書で `movie_rules` の import 例を記載する場合は、`recording_cleanup.features.movie_rules` を使うこと
- original のサンプルコード（`from recording_cleanup.movie_rules import ...`）をそのままコピーしないこと

---

### C. 共通プロンプト・運用ルールへの改善候補

**なし**

---

## 仕様チェック結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| `MovieAttributes` の全10フィールドが仕様と一致 | OK | `is_movie` 〜 `version_keywords` の順・型がすべて `20_spec.md` および `movie_rules.py` と完全一致 |
| `@dataclass(frozen=True)` が付与されている | OK | 21行目に明記されている |
| `has_movie_signal` はフィールドではなく `@property` | OK | `dataclasses.fields()` の長さが10（`has_movie_signal` 非含）であることを T-DA-02 で確認済み |
| `has_movie_signal` の条件が正確 | OK | `is_movie or bool(self.version_keywords) or self.channel_hint is not None` が `movie_rules.py` と完全一致 |
| `extract_movie_attributes()` の入力型が `str \| Path` | OK | シグネチャ・T-EX-01/02 で確認済み |
| `movie_flags(None) == ""` | OK | T-FL-01 で確認済み |
| `movie_reference_note(None, ...)` / `(..., None)` → `""` | OK | T-RN-01/02 で確認済み |
| `version_keywords` の順序がキーワードグループ処理順 | OK | T-VK-01/02 で確認済み |
| 差分対象が4属性のみ | OK | `if` 条件が `is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow` の4属性のみ |
| 差分対象外属性（`is_letterbox` 等）が条件に含まれない | OK | `is_letterbox` / `is_uncut` / `is_cut` / `is_movie` は `if` 条件に存在しない |
| `TEXT_DIFF_NOTE` が original と完全一致 | OK | T-RN-14 で完全一致を確認済み。実装コード 18 行目と `movie_rules.py` 17 行目が一致 |
| 候補種別判定ロジックを含めていない | OK | `movie_rules.py` に STRONG/MEDIUM/WEAK 等の判定は存在しない |
| 外部コマンド・外部ライブラリ・ファイルアクセスなし | OK | import は `dataclasses` / `pathlib` のみ |

---

## 設計チェック結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| `Path(file_name).name` でファイル名部分のみ取得 | OK | 40行目 `name = Path(file_name).name` で確認 |
| `matched = []` が1回だけ初期化されている | OK | 41行目で初期化後、8グループで共有 |
| 8グループの処理順が `MOVIE→SUBTITLED→DUBBED→BILINGUAL→LETTERBOX→UNCUT→CUT→WOWOW` | OK | 43〜50行目の呼び出し順が `movie_rules.py` と完全一致 |
| 全グループで同じ `matched` を共有 | OK | 同一変数 `matched` を8回の `_matches_any()` 呼び出しに渡している |
| `channel_hint = "WOWOW" if is_wowow else None` | OK | 51行目で確認 |
| `version_keywords = tuple(dict.fromkeys(matched))` | OK | 63行目で確認 |
| `_matches_any()` が `matched.extend(found)` で破壊的変更 | OK | 109行目 `matched.extend(found)` で確認 |
| `movie_flags()` の表示順が固定順 | OK | 71〜88行目が `is_movie`→`is_subtitled`→`is_dubbed`→`is_bilingual`→`is_letterbox`→`is_uncut`→`is_cut`→`is_wowow`→`channel_hint` の順 |
| `movie_flags()` が `"/".join(flags)` で返す | OK | 89行目で確認 |
| `channel_hint not in flags` チェックによる重複回避 | OK | 87行目 `attributes.channel_hint not in flags` で確認 |
| `movie_reference_note()` が4段階順序（None → has_movie_signal → 差分 → TEXT_DIFF_NOTE）| OK | 93〜104行目の構造が設計通り |
| `_matches_any()` が正規表現を使わない | OK | `[keyword for keyword in keywords if keyword in name]` のみ。`import re` なし |
| 型アノテーションが定数に付与されている | OK | `21_design.md` のコードスニペットで明示された `tuple[str, ...]` / `str` アノテーションが付与されている |
| 実装ファイルパスが `src/recording_cleanup/features/movie_rules.py` | OK | AGENTS.md のディレクトリ方針に準拠 |
| テストファイルパスが `tests/recording_cleanup/features/test_movie_rules.py` | OK | AGENTS.md のテスト配置方針に準拠 |

---

## フローチェック結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| `extract_movie_attributes()` のフローが「ファイル名取り出し → matched 初期化 → 8グループ → channel_hint → version_keywords → 返却」 | OK | 39〜64行目の構造が `22_flow.md` の詳細フローと一致 |
| 8グループ処理順が version_keywords の順序を決定している | OK | T-VK-01 で `"字幕版_映画_サンプル.ts"` → `("映画_", "字幕", "字幕版")` が確認済み |
| グループ内複数マッチ時にすべてが `matched` に追加される | OK | T-MA-05 / T-VK-02/03 で `"字幕"` と `"字幕版"` の両方が追加されることを確認 |
| `dict.fromkeys` による重複除去が実装されている | OK | T-VK-04 で動作確認済み |
| `channel_hint` の設定が8グループ処理後に行われる | OK | 43〜51行目の順序が正しい |
| `movie_flags()` の `channel_hint` チェックが重複を回避している | OK | T-FL-12 で `count("WOWOW") == 1` を確認 |
| `movie_reference_note()` の差分対象が4属性のみ | OK | 97〜102行目が `is_subtitled` / `is_dubbed` / `is_bilingual` / `is_wowow` のみ |
| `is_letterbox` 単独差分で `""` が返る | OK | T-RN-10 で確認済み（`test_letterbox_alone_does_not_build_reference_note` の再現） |
| 片側のみ `has_movie_signal=True` で差分チェックへ進む | OK | T-RN-04 で確認済み |

---

## テストチェック結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| 23_test_plan.md の ID 体系（T-DA〜T-BD）に対応している | OK | 7クラスが各カテゴリに対応 |
| `make_attrs()` が全10フィールドを網羅している | OK | `defaults` に全10フィールドが列挙されている |
| `movie_flags()` の全観点が T-FL-01〜T-FL-13 で補強されている | OK | 13テストすべてが実装されており、None / 全 False / 各属性単独 / 複数属性 / 重複回避 / channel_hint 末尾追加をカバー |
| `version_keywords` の具体値確認テストがある | OK | T-VK-01/02 で `== ("映画_", "字幕", "字幕版")` を等値確認 |
| グループ内複数キーワードマッチの確認がある | OK | T-VK-03 / T-MA-05 で `"字幕"` と `"字幕版"` の両方マッチを確認 |
| `_matches_any()` の直接テストがある | OK | T-MA-01〜07（`from recording_cleanup.features.movie_rules import _matches_any`）で確認 |
| `movie_reference_note()` の差分対象外属性テストがある | OK | T-RN-10（is_letterbox）/ T-RN-11（is_uncut）/ T-RN-12（is_cut）/ T-RN-13（is_movie）の4属性を個別に確認 |
| 外部モックを使っていない | OK | `unittest.mock` / `subprocess` 等のモック設定なし |
| entrypoint / orchestration / `060_generate_report` のテストが混入していない | OK | ループ・レポート生成・複数ファイル処理のテストなし |
| `FrozenInstanceError` / `AttributeError` 互換対応がある | OK | `_FrozenError = getattr(dataclasses, "FrozenInstanceError", AttributeError)` で Python 3.10 以前も対応 |
| T-VK-03 と T-VK-02 の重複 | 確認 | T-VK-02 の等値確認に T-VK-03 の部分確認が包含されている。意図的な分離（B-1 参照） |

---

## レビュー指摘反映チェック結果

| 指摘元 | 判定 | コメント |
|---|---|---|
| 25_review_result.md B-1: `version_keywords` の順序が「グループ処理順」である | OK | 実装コードが `_matches_any()` 呼び出し順（MOVIE→WOWOW）で `matched` を蓄積しており、T-VK-01 で検証済み |
| 25_review_result.md B-2: `movie_flags()` テスト不足の補強 | OK | T-FL-01〜T-FL-13 の13テストが新規追加されており、original テストに存在しなかった全観点をカバー |
| 26_design_review_result.md B-1: 差分対象4属性と差分対象外の明確な区別 | OK | 実装コードの `if` 条件が4属性のみ。T-RN-10〜13 でそれぞれの差分対象外属性が `""` を返すことを確認 |
| 27_flow_review_result.md B-1: グループ内複数マッチの `version_keywords` 検証 | OK | T-VK-03 で `"字幕"` と `"字幕版"` の両方が `version_keywords` に含まれることを確認 |

---

## 責務境界チェック結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| 候補種別（STRONG/MEDIUM/WEAK 等）の判定ロジックなし | OK | 実装ファイルに判定ロジックは存在しない |
| `060_generate_report` との統合判断を確定していない | OK | `movie_flags()` / `movie_reference_note()` の呼び出しタイミング決定ロジックは存在しない |
| entrypoint のループ制御なし | OK | `movie_rules.py` に for ループ等のファイル巡回処理なし |
| `010_scan_files` の責務（ファイル走査）なし | OK | `os.walk` / `glob` 等の走査処理なし |
| `020_extract_metadata` の責務（ffprobe）なし | OK | `subprocess` / `ffprobe` 関連の処理なし |
| `040_build_fingerprint` の責務なし | OK | フレーム抽出・指紋生成処理なし |
| `050_compare_fingerprints` の責務なし | OK | 指紋比較・類似度計算処理なし |
| 正規表現化していない | OK | `import re` なし。`keyword in name` の部分文字列一致のみ |
| キーワードセットを設定ファイル化していない | OK | 8グループ定数がモジュール内にハードコードされており、外部読み込みなし |
| `channel_hint` を WOWOW 以外に拡張していない | OK | `"WOWOW" if is_wowow else None` のみ |
| `is_cut` / `is_uncut` の排他制御を追加していない | OK | 両フラグが独立して判定される既存 PoC の挙動を維持 |

---

## pytest 結果

- 実行コマンド: `python -m pytest tests/ -v`
- **tests/recording_cleanup/features/test_movie_rules.py: 70 passed**
- **tests/ 全体: 91 passed（既存21件 + 新規70件）**
- 失敗・エラーなし
- `original/` 配下のテストの収集エラーは今回の変更とは無関係（既存の問題）

テスト内容についても確認した。70件は 23_test_plan.md の7カテゴリ・全IDをカバーしており、テスト結果のみならずテスト観点の妥当性についても問題を確認できなかった。

---

## 未決事項の扱い

| 未決事項 | 判定 | コメント |
|---|---|---|
| `030_extract_movie_attributes` と `060_generate_report` の統合判断 | OK | 実装に統合コードは含まれていない。未決のまま維持されている |
| `is_cut` と `is_uncut` が同時に True になるケースの仕様許容 | OK | 排他制御ロジックは追加されていない。既存 PoC の挙動を維持 |
| `has_movie_signal` の定義の妥当性 | OK | 条件を変更していない。`is_movie or bool(version_keywords) or channel_hint is not None` を維持 |
| `channel_hint` が WOWOW のみ対応している理由 | OK | WOWOW 以外のチャンネルは追加されていない |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- B-1（T-VK-03 と T-VK-02 の重複）は修正不要。次の feature のテスト設計時に「等値確認と部分確認の使い分け」を意識する程度でよい
- B-2（`make_attrs` の型注釈）は修正不要。型チェック強化時に検討する
- B-3（モジュールパス差異）は次の feature 連携・entrypoint 実装時に注意する。`from recording_cleanup.features.movie_rules import ...` を使用する
- 未決事項（4件）は解決せず維持する
- 次の作業として `040_build_fingerprint` の設計作業（`20_spec.md` 作成）へ進める
- 今回の `030_extract_movie_attributes` 実装は完了と判断する
