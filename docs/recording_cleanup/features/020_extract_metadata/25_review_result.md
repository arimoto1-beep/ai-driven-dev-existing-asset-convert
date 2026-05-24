# 020_extract_metadata 仕様レビュー結果

> このファイルはレビュー結果です。正式仕様ではありません。
> レビュー結果を見て、人間が反映するかどうかを判断します。

---

## レビュー対象

- 対象ファイル: `docs/recording_cleanup/features/020_extract_metadata/20_spec.md`
- 参照ファイル:
  - `original/recording_cleanup_poc/recording_cleanup/metadata.py`
  - `original/recording_cleanup_poc/tests/test_metadata.py`
  - `docs/recording_cleanup/10_overview.md`
  - `docs/recording_cleanup/_conversion/inventory.md`
  - `docs/recording_cleanup/_conversion/human_decisions.md`
  - `prompts_conversion/create_feature_spec_from_existing_source.md`

---

## 総合判定

**条件付きGO**

spec の構成・責務境界・未決事項の扱いはいずれも正確で、`21_design.md` 作成へ進める水準にある。ただし、エラー扱い表に実装と一致しない記述が 2 点あり（A-1・A-2）、そのままだと `21_design.md` の except 節設計と `23_test_plan.md` のテストケース設計に誤解が生じる可能性がある。修正後に進むことを推奨する。

---

## 良い点

- `VideoMetadata` の全フィールド（型・`None` 許容・`frozen`）が `metadata.py` の `@dataclass(frozen=True)` 定義と完全に一致している
- `probe_video()` の関数シグネチャ（引数名・型・デフォルト値）が実装と一致している
- ffprobe コマンド構成（`-v error -print_format json -show_format -show_streams`）が正確に転記されている
- `resolution` プロパティの動作（`None` 時は `"unknown"`、両方ある場合は `"WxH"` 形式）が実装と一致している
- 例外非伝播の方針が冒頭の「作りたいもの」から一貫して記述されており、feature の性質を正確に表している
- REVIEW / SKIPPED / HD フィルタが entrypoint 責務として整理されており、feature 側への混入がない
- 設定ファイル読み込み・ffprobe_bin の PATH 依存を entrypoint 側の責務として整理している
- タイムアウト値・ffprobe_bin のデフォルト扱いが未決事項として正しく保留されている
- `subprocess.run` のモック方針が `human_decisions.md` のテスト方針と一致している
- 010_scan_files 専用の表現の混入がなく、外部依存 feature としての記述になっている

---

## 指摘事項

### A. 21_design.md 作成前に修正した方がよい点

**A-1. 例外捕捉範囲の記述が不正確**

spec のエラー扱い表:

> ffprobe の起動に失敗した場合（`OSError` 等）

実装（`metadata.py` 47行目）:

```python
except (OSError, subprocess.SubprocessError) as exc:
    return VideoMetadata(None, None, None, None, None, False, False, str(exc))
```

実装では `OSError` に加えて `subprocess.SubprocessError` も同じ except 節で捕捉している。`subprocess.SubprocessError` は `TimeoutExpired` や `CalledProcessError` の親クラスであり、意図的に含まれている。

`21_design.md` で except 節を設計する際、spec に `subprocess.SubprocessError` が明記されていないと捕捉範囲が `OSError` のみになる設計になりかねない。

**修正案:** エラー扱い表の該当行を以下のように修正する。

> ffprobe の起動に失敗した場合（`OSError`・`subprocess.SubprocessError`）

---

**A-2. stdout 空の場合のエラーメッセージが不完全（stderr フォールバックが未記載）**

spec のエラー扱い表:

> ffprobe の stdout が空だった場合（終了コード 0 でも） | `VideoMetadata(error="ffprobe failed: empty stdout")` を返す

実装（`metadata.py` 55〜57行目）:

```python
if not stdout:
    message = (stderr or "ffprobe failed: empty stdout").strip()
    return VideoMetadata(None, None, None, None, None, False, False, message)
```

実装は `stderr` が存在する場合はその内容をエラーメッセージとして使い、`stderr` が空の場合のみ `"ffprobe failed: empty stdout"` になる。

既存テスト（`test_probe_video_handles_empty_stdout_as_error`）は `stderr=b""` のケースのみを扱っているため、テストは通過するが、`stderr` がある場合の動作が spec に記載されていない。`23_test_plan.md` でテストケースを追加する際に仕様の根拠がなくなる。

**修正案:** エラー扱い表の該当行を以下のように修正する。

> ffprobe の stdout が空だった場合（終了コード 0 でも） | `VideoMetadata(error=<stderr の文字列、stderr も空の場合は "ffprobe failed: empty stdout">)` を返す

---

### B. 21_design.md 作成時に注意すべき点

**B-1. タイムアウト時のエラーメッセージに `str(exc)` フォールバックが未記載**

spec のエラー扱い表:

> ffprobe がタイムアウト（60 秒）した場合 | `VideoMetadata(error=<stderr または stdout を UTF-8 デコードした文字列>)` を返す

実装（`metadata.py` 44〜46行目）:

```python
except subprocess.TimeoutExpired as exc:
    message = _process_output_to_text(exc.stderr) or _process_output_to_text(exc.stdout) or str(exc)
    return VideoMetadata(None, None, None, None, None, False, False, message)
```

stderr・stdout の両方が空だった場合は `str(exc)` がフォールバックになる。既存テスト（`test_probe_video_decodes_timeout_output_safely`）は stderr にバイト列が入るケースを扱っているため、`str(exc)` フォールバックはテストされていない。

`21_design.md` でこのフォールバック優先順位（stderr → stdout → str(exc)）を設計に落とすこと。

**B-2. `_parse_float()` / `_parse_int()` の `TypeError` 捕捉が spec に未記載**

実装では `_parse_float()` と `_parse_int()` で `ValueError` に加えて `TypeError` も捕捉している。ffprobe の JSON 出力フィールドが `None` の場合や型が予期外の場合のフォールバックとして機能する。

spec の処理概要では「各フィールドを詰めた `VideoMetadata` を返す」とのみ記載しており、内部ヘルパー関数の存在は記載不要（実装詳細）だが、21_design.md でヘルパー関数を設計する際は `TypeError` も捕捉する設計にすること。

---

### C. 共通プロンプトへの改善候補

**C-1. 例外捕捉の型を正確に記述する指示が不足している**

`prompts_conversion/create_feature_spec_from_existing_source.md` の「エラー扱い」見出しの説明には「既存PoCで確認できるエラー時の動作を整理する」とある。ただし、`except` 節が複数の型をまとめて捕捉している場合（例: `except (OSError, subprocess.SubprocessError)`）に、「等」で省略せず正確な型を列挙するよう指示がない。

**改善案:** 「エラー扱い」の記述指示に以下を追加する。

> 例外を捕捉している場合は捕捉する例外の型をすべて列挙すること。「等」「その他」で省略しないでください。

**C-2. エラーメッセージのフォールバック優先順位を明記する指示が不足している**

`stderr or stdout or "デフォルト"` のような条件分岐でエラーメッセージを決定するパターンは、外部コマンド feature に頻出する。このパターンを spec に記述する際、どの順で何をフォールバックにするかを明記しないと設計・テストの根拠が曖昧になる。

**改善案:** 「エラー扱い」の記述指示に以下を追加する。

> エラーメッセージを複数の候補からフォールバックで決定している場合は、優先順位（例: stderr → stdout → デフォルト文字列）をテーブルのコメントまたは補足として明記すること。

---

## metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| VideoMetadata フィールド | OK | 全フィールド（duration/width/height/video_codec/audio_codec/has_video_stream/has_audio_stream/error）の型と None 許容が実装と一致 |
| resolution プロパティ | OK | `None` 時 `"unknown"`、両方ある場合 `"WxH"` 形式が実装と一致 |
| probe_video() 引数 | OK | `file_path: str \| Path`、`ffprobe_bin: str = "ffprobe"` が実装と一致 |
| ffprobe コマンド構成 | OK | `-v error -print_format json -show_format -show_streams <file>` が実装と一致 |
| timeout=60 | OK | ハードコードされていることと値が一致。未決事項として正しく保留されている |
| stdout/stderr デコード | OK | UTF-8 `errors="replace"` デコードの方針が実装と一致 |
| returncode 異常 | OK | `(stderr or stdout or "ffprobe failed").strip()` の動作を「stderr または stdout の文字列、取得できない場合は "ffprobe failed"」と記述しており概ね一致 |
| stdout 空 | 要確認 | spec は「"ffprobe failed: empty stdout"」固定と読めるが、実装は `(stderr or "ffprobe failed: empty stdout").strip()` — stderr がある場合は stderr の内容になる（A-2 参照） |
| JSON パース失敗 | OK | `"ffprobe failed: invalid json: <詳細>"` の形式が実装と一致。`TypeError` 捕捉は実装詳細として許容範囲 |
| OSError / TimeoutExpired | 要確認 | タイムアウトの動作は OK。OSError の捕捉範囲が `OSError` のみの記述で `subprocess.SubprocessError` が抜けている（A-1 参照） |
| 映像/音声ストリームなし | OK | エラーではなく has_video_stream=False / has_audio_stream=False で返す動作が一致 |
| duration 取得 | OK | `format.duration` 優先・映像ストリームの `duration` フォールバックの順序が実装と一致 |
| 例外非伝播 | OK | すべてのエラーケースで例外を上位へ伝播させない方針が実装と一致 |

---

## test_metadata.py との整合確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| 正常系 | OK | `test_probe_video_decodes_bytes_stdout`（bytes stdout のデコード・全フィールド取得）が spec の正常系出力例と一致 |
| 異常系 | OK | 空 stdout・invalid json・タイムアウトの 3 ケースがいずれも spec のエラー扱い表にカバーされている |
| subprocess.run モック | OK | `@patch("recording_cleanup.metadata.subprocess.run")` によるモック方針が spec 補足の記述と一致。`human_decisions.md` の方針とも一致 |
| spec の過不足 | OK | 既存テストが確認している動作（bytes デコード・empty stdout・invalid json・タイムアウト時の UTF-8 デコード）はすべて spec に記述されている。returncode != 0 と OSError のテストは既存 PoC に存在しないが、spec 側に動作記述はある |

---

## 責務境界確認

| 確認項目 | 判定 | コメント |
|---|---|---|
| entrypoint 境界 | OK | 設定ファイル読み込み・ループ制御・ログ出力が entrypoint 責務として明記されている |
| REVIEW / SKIPPED 分類 | OK | entrypoint / orchestration 担当として明記。feature 側の責務になっていない |
| HD フィルタ | OK | `metadata.height` による除外は entrypoint 責務として明記されている |
| 設定ファイル読み込み | OK | `tools.ffprobe_path` の読み込みは entrypoint 責務として明記されている |
| 後続 feature 先取り | OK | 040/050/060 の処理は対象外テーブルに記載するのみで、仕様の先取りはない |
| ffprobe 依存 | OK | ffprobe への外部コマンド依存が仕様の中心として明記されており、排除・置き換えの提案もない |

---

## 未決事項の扱い確認

| 未決事項 | 判定 | コメント |
|---|---|---|
| timeout 設定化 | OK | ハードコードであることを記載した上で「設定ファイルで変更可能にするかどうかは未決」として保留されている |
| ffprobe_bin / PATH 依存 | OK | デフォルト `"ffprobe"`（PATH 依存）であることを記載し、設定必須とするかどうかは entrypoint 設計時に確認する旨が保留されている |
| REVIEW 分類 | OK | feature 内仕様として確定せず、entrypoint 責務として扱っている |
| 外部コマンド依存 | OK | 「今回やらないこと」に「ffprobe 以外の実装への置き換え」が明記されており、外部依存を排除する提案はない |

---

## 共通プロンプト適用結果

| 確認項目 | 判定 | コメント |
|---|---|---|
| 010_scan_files 専用表現の混入 | OK | VideoFile の取り扱い・scan に関連する表現の混入なし。外部コマンド依存 feature として独立した記述になっている |
| 入出力・責務・対象外 | OK | 入力テーブル・出力テーブル・対象外テーブル・entrypoint 責務境界テーブルがすべて揃っている |
| 外部依存 feature への対応 | OK | ffprobe 依存・subprocess.run モック方針・外部コマンドのパス引数化が適切に記述されている。プロンプトが外部依存 feature にも機能している |
| 20_spec.md の粒度 | OK | 変数名・ループの書き方・ヘルパー関数の実装詳細には立ち入っておらず、概略レベルに留まっている |
| 改善混入の抑止 | OK | 既存 PoC の改善（タイムアウト値の変更・ffprobe 置き換え等）を仕様に混ぜていない |
| 他 feature への再利用性 | OK | 030_extract_movie_attributes（外部依存なし）・040_build_fingerprint（ffmpeg 依存）にも同じプロンプトを適用できる構成になっている |

---

## 次に進む場合の前提

- `original/` は読み取り専用のまま参照する
- A-1（例外捕捉範囲）と A-2（stdout 空のフォールバック）を 20_spec.md で修正してから 21_design.md 作成へ進む
- 21_design.md では `VideoMetadata` データクラス設計と `probe_video()` の関数設計・モジュール配置に進む
- 例外非伝播と `VideoMetadata(error=...)` 返却を設計の中心に置く
- except 節の設計では `(OSError, subprocess.SubprocessError)` をセットで捕捉する設計にする（A-1 の修正を反映）
- stdout が空で stderr がある場合のエラーメッセージ動作を設計に落とす（A-2 の修正を反映）
- タイムアウト時のフォールバック優先順位（stderr → stdout → str(exc)）を設計に落とす（B-1 参照）
- subprocess.run の呼び出し・stdout/stderr デコード・JSON パース・stream 抽出の分岐を設計に落とす
- timeout 設定化と ffprobe_bin の扱いは未決事項として維持する
- REVIEW / SKIPPED / HD フィルタは entrypoint 責務として維持する
