# 020_extract_metadata 設計レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/020_extract_metadata/21_design.md`
- 参照ファイル:
  - `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
  - `docs/recording_cleanup/features/020_extract_metadata/25_review_result.md`
  - `original/recording_cleanup_poc/recording_cleanup/metadata.py`
  - `original/recording_cleanup_poc/tests/test_metadata.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`

---

## 総合判定

**GO**

`metadata.py` との整合・25_review_result.md の A/B 指摘反映・責務境界・未決事項の扱いのすべてが正確で、`22_flow.md` 作成へ進める水準にある。B 指摘が1点あるが、それは 22_flow.md 側で解決すべき内容であり、21_design.md 自体の前提を崩さない。

---

## 良い点

- `VideoMetadata` の `@dataclass(frozen=True)` 定義・全フィールド・`error` のデフォルト値 `None` が `metadata.py` と完全一致している
- `resolution` プロパティのコードスニペットが実装と完全に一致しており、条件テーブルと合わせて二重に確認できる構成になっている
- エラー分岐テーブルにタイムアウト・起動失敗・returncode 異常・stdout 空・JSON パース失敗の5ケースを整理し、それぞれの error の決め方が実装と一致している
- A-1・A-2・B-1・B-2 の各指摘をエラー分岐テーブル・エラー処理方針・実装時の注意点・ヘルパー関数設計の複数箇所に分散して記載しており、各観点が独立して参照できる
- `TimeoutExpired` を `(OSError, subprocess.SubprocessError)` より先に捕捉する理由（サブクラス関係）が実装時の注意点に明記されており、実装ミスを防ぐ記述になっている
- `_process_output_to_text()` の用途（`subprocess.run` の stdout/stderr と `TimeoutExpired` の exc.stderr/exc.stdout の両方に使う）が明示されており、タイムアウト時と通常時の使い分けが読み取れる
- 共通化候補セクションが実装指示でなく「候補として記録」に留まっており、`040_build_fingerprint` の設計確定後に判断する旨が明記されている
- `duration=None` はエラーではない点が duration 取得セクションとエラー処理方針の両方に記載されており、後続の 22_flow.md / 23_test_plan.md で誤解されにくい

---

## 指摘事項

### A. 22_flow.md 作成前に修正した方がよい点

なし。

### B. 22_flow.md 作成時に注意すべき点

**B-1. 処理手順における stdout/stderr デコードのタイミングが不明確**

21_design.md の処理手順:

```
4. result.returncode != 0 の場合 → エラー状態の VideoMetadata を返す
5. stdout をデコードし、空の場合 → エラー状態の VideoMetadata を返す
```

実装（`metadata.py`）では、stdout と stderr の**両方**を `subprocess.run()` 完了直後（returncode チェックの**前**）に同時デコードする。

```python
stdout = _process_output_to_text(result.stdout)  # returncode チェック前にデコード
stderr = _process_output_to_text(result.stderr)  # returncode チェック前にデコード
if result.returncode != 0:
    message = (stderr or stdout or "ffprobe failed").strip()  # デコード済みの変数を使う
if not stdout:
    message = (stderr or "ffprobe failed: empty stdout").strip()  # デコード済みの変数を使う
```

処理手順のステップ 5 が「stdout をデコードし」と書いているため、デコードが returncode チェック（ステップ 4）の後に行われるように読める。また、stderr のデコードタイミングが処理手順から読み取れない。

22_flow.md では以下を明示すること:

1. `subprocess.run()` 完了後、例外補足の後に、stdout と stderr を**同時に**デコードするステップを独立させる
2. returncode チェックも stdout 空チェックも、デコード済みの変数を使うことをフローに明記する

例:

```
[subprocess.run 完了]
↓
stdout_text = _process_output_to_text(result.stdout)
stderr_text = _process_output_to_text(result.stderr)
↓
[returncode チェック] ← デコード後
↓
[stdout 空チェック] ← デコード後
↓
...
```

---

### C. 表現上の軽微な改善候補

**C-1. `_process_output_to_text` の変換表が実装を若干単純化している**

21_design.md の変換表:

```
None   → ""
bytes  → value.decode("utf-8", errors="replace")
str    → value（そのまま）
```

実装（`metadata.py`）の最終行は `return str(value)` であり、`str` 以外の型（例: `int`）も文字列に変換する。通常の使用では `bytes` / `str` / `None` しか渡されないため実害はないが、「str → value（そのまま）」は厳密には `str(value)` による変換を行っている。

22_flow.md や 23_test_plan.md での混乱防止のため、「str → str(value)（通常はそのまま）」または「その他 → str(value)」と補足するか、実装時の注意点に一言添えるとよい。

---

## 20_spec.md / 25_review_result.md との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 目的・入力・出力 | OK | `file_path: str \| Path`・`ffprobe_bin: str = "ffprobe"`・返値 `VideoMetadata` が 20_spec.md と一致 |
| VideoMetadata | OK | 全8フィールドの型・None 許容が 20_spec.md と一致。`error` のみデフォルト値 `None` |
| resolution | OK | `width` または `height` が `None` なら `"unknown"`、両方あれば `"{width}x{height}"` が一致 |
| エラー非伝播 | OK | 「すべてのエラーケースで `VideoMetadata(error=...)` を返す。例外は発生させない」が目的・probe_video 設計・エラー処理方針の3箇所に記載されている |
| A-1 反映 | OK | エラー分岐テーブルに `OSError`・`subprocess.SubprocessError` を明記。エラー処理方針と実装時の注意点にも記載 |
| A-2 反映 | OK | エラー分岐テーブルの stdout 空行に「stderr or 'ffprobe failed: empty stdout'」を記載。B-1 後注記も明示 |
| B-1 反映 | OK | タイムアウト行に `_process_output_to_text(exc.stderr) or _process_output_to_text(exc.stdout) or str(exc)` を記載 |
| B-2 反映 | OK | `_parse_float()` / `_parse_int()` の設計に「`ValueError` と `TypeError` を捕捉」を明記。エラー処理方針にも記載 |
| entrypoint 境界 | OK | entrypoint との責務境界テーブルが 20_spec.md の記述と一致 |
| 未決事項 | OK | timeout 設定化・ffprobe_bin PATH 依存・ffprobe 存在確認・REVIEW 分類詳細の4項目が未決事項テーブルに維持されている |

---

## metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| dataclass | OK | `@dataclass(frozen=True)` が設計に明記されている |
| resolution | OK | コードスニペットが `metadata.py` の実装と完全一致 |
| probe_video signature | OK | `probe_video(file_path: str \| Path, ffprobe_bin: str = "ffprobe") -> VideoMetadata` が一致 |
| helper functions | OK | `_process_output_to_text`・`_parse_float`・`_parse_int` の役割・入出力・例外捕捉が一致。C-1 の微小な単純化あり |
| ffprobe command | OK | コマンドリストが `metadata.py` の実装と完全一致 |
| subprocess.run options | OK | `capture_output=True`・`timeout=60`・`check=False` が一致 |
| TimeoutExpired | OK | `exc.stderr → exc.stdout → str(exc)` の優先順位と捕捉順序が一致 |
| OSError / SubprocessError | OK | `(OSError, subprocess.SubprocessError)` のセット捕捉が設計に明記されている |
| returncode != 0 | OK | `(stderr or stdout or "ffprobe failed").strip()` の優先順位が一致 |
| stdout empty | OK | `(stderr or "ffprobe failed: empty stdout").strip()` の優先順位が一致 |
| JSON parse error | OK | `(json.JSONDecodeError, TypeError)` 捕捉と `"ffprobe failed: invalid json: {exc}"` 形式が一致 |
| stream extraction | OK | `codec_type == "video"` / `"audio"` の最初の要素を取得するパターンが一致 |
| duration extraction | OK | `format.duration` 優先 → `video_stream.duration` フォールバック → `None` の順が一致 |

---

## test_metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| bytes stdout decode | OK | `_process_output_to_text()` の bytes → UTF-8 `errors="replace"` デコードが設計に記載されている |
| empty stdout | OK | stdout 空ケースのエラーメッセージ優先順位がエラー分岐テーブルに記載されている |
| invalid json | OK | JSON パース失敗ケース（`json.JSONDecodeError`・`TypeError`）がエラー分岐テーブルに記載されている |
| timeout decode | OK | `_process_output_to_text(exc.stderr)` を最初に試みる設計になっており、`test_probe_video_decodes_timeout_output_safely` の観点と一致 |
| subprocess.run mock | OK | 補足に「単体テストでは `subprocess.run` をモックする方針」が記載されており、`human_decisions.md` の方針と一致 |

---

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 設定ファイル読み込み | OK | entrypoint の責務として entrypoint との責務境界テーブルと対象外テーブルの両方に記載されている |
| CLI 引数解析 | OK | entrypoint の責務として対象外テーブルに記載されている |
| 複数ファイルループ | OK | entrypoint / orchestration の責務として記載されている |
| REVIEW / SKIPPED 分類 | OK | entrypoint / orchestration の責務として記載されている |
| HD フィルタ | OK | `metadata.height` による除外は entrypoint 責務として記載されている |
| 後続 feature 先取り | OK | 030/040/050/060 の各責務が対象外テーブルに整理されており、設計への先取りがない |
| ffprobe 依存 | OK | ffprobe を subprocess 経由で使う設計が維持されており、他の実装への置き換え提案はない |

---

## 未決事項・共通化候補の扱い確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| timeout 設定化 | OK | 未決事項テーブルに「設定ファイルで変更可能にするかどうかは未決」として維持されている |
| ffprobe_bin / PATH 依存 | OK | 未決事項テーブルに「設定必須とするかどうかは entrypoint 設計時に確認する」として維持されている |
| ffprobe 存在確認 | OK | 未決事項テーブルに「entrypoint で事前チェックするかどうかは未決」として維持されている |
| REVIEW 分類詳細 | OK | 未決事項テーブルに「entrypoint 設計時に確定する」として維持されている |
| _process_output_to_text common 化 | OK | 共通化候補セクションに「候補として記録するが、今回は共通化しない」と明記されており、実装指示になっていない |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- 22_flow.md では ffprobe 呼び出し → stdout/stderr デコード（同時）→ returncode チェック → stdout 空チェック → JSON パース → stream 抽出 → duration 取得 → `VideoMetadata` 返却の順でフローを記述する
- B-1 を踏まえ、stdout と stderr のデコードを **returncode チェックの前の独立したステップ**として明示する
- TimeoutExpired と OSError/SubprocessError の捕捉順序（TimeoutExpired を先に）をフローの例外分岐に明示する
- エラー状態の `VideoMetadata` を返す各分岐（5ケース）のエラーメッセージ優先順位をフローに落とす
- stream 抽出・duration 取得の分岐（None の場合のフォールバック）をフローに含める
- 未決事項（timeout 設定化・ffprobe_bin の扱い・存在確認）と共通化候補（`_process_output_to_text`）は解決せず維持する
