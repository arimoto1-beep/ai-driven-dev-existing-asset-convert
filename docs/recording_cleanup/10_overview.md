# recording_cleanup コマンド概要

> このドキュメントは、既存PoC（`original/recording_cleanup_poc/`）をAI駆動開発構造に載せ直すための最初の入口です。
> 既存PoCを元にした初期版であり、後続の feature docs 作成によって調整される可能性があります。

---

## 目的

動画ファイルの重複候補を映像指紋で探索し、レポートとして出力する。

ファイル名・番組名・チャンネルに依存せず、映像内容の類似性を指標として候補ペアを抽出する。
最終判断は人間が目視確認する前提で、確認候補を絞り込む。

自動削除・自動移動は行わない。候補レポートを出すだけとする。

---

## 背景

既存PoC として `original/recording_cleanup_poc/` が存在する。
この PoC は動作確認済みの実装であり、処理の考え方・設定・テストが整備されている。

この `10_overview.md` は、その PoC を AI 駆動開発で育てられる構造へ載せ直すための最初の入口として作成した。
現時点では、実装の移行・リファクタリングは行わない。
まず feature 構成と仕様を整理し、人間確認を経てから段階的に進める。

参照元棚卸し: `docs/recording_cleanup/_conversion/inventory.md`
判断メモ: `docs/recording_cleanup/_conversion/human_decisions.md`

---

## 想定する利用者

- 大量の動画ファイルを管理しており、重複・類似候補を一覧で確認したい利用者
- 目視確認前の候補絞り込みとして使う運用を想定

---

## 実行単位

- コマンド名: `recording_cleanup`
- 種別: `cli`
- 入口ファイル（移行後想定）: `src/recording_cleanup/entrypoint.py`

現時点の既存 PoC の実行コマンド:

```powershell
python -m recording_cleanup.cli --root "D:\Recorded" --config config.yaml --output "D:\cleanup_report" --verbose
```

移行後の想定実行コマンド（未確定）:

```powershell
python src/recording_cleanup/entrypoint.py --root <root> --config <config> --output <output>
```

---

## このコマンドが担当すること

- 対象フォルダの再帰走査と動画ファイルの一覧取得
- ffprobe によるメタデータ取得（duration・解像度・コーデック・stream有無）
- ファイル名からの映画属性抽出（字幕/吹替/WOWOW 等）※参考情報用
- ffmpeg / Pillow / imagehash による window 単位のフレーム指紋生成
- 指紋列の時間シフト比較と候補種別の判定（STRONG / MEDIUM / WEAK / IGNORE / REVIEW）
- CSV / HTML / summary 等のレポート出力

---

## このコマンドが担当しないこと

- 動画ファイルの削除・移動・名前変更
- 既存 DB への書き込み・読み出し（将来の拡張候補）
- 音声指紋による類似判定（将来の拡張候補）
- SQLite キャッシュによる差分処理（将来の拡張候補）
- 1ファイル照合（`check-file` コマンド）（将来の拡張候補）
- サムネイル出力（将来の拡張候補）
- `original/` 配下のコード修正
- `src/` 側への実装移行（後続作業）

---

## Boundary

### 入力境界

| 入力 | 説明 |
|---|---|
| `--root` | 再帰走査する動画フォルダのパス |
| `--config` | YAML 設定ファイルのパス |
| `--output` | レポート出力先ディレクトリのパス |
| `--max-files` | 走査件数の上限（PoC 用、省略可） |
| `--with-thumbnails` | サムネイル出力フラグ（将来拡張用）|
| `--verbose` | 進捗表示フラグ |

設定ファイル（YAML）で指定できる主な内容:

- `video_extensions`: 対象拡張子（`.ts` / `.mp4` / `.mkv` / `.m2ts`）
- `hd_filter.min_height`: HD フィルタの最小 height（デフォルト 720）
- `fingerprint.windows`: window 名・位置・interval の定義
- `match.*_distance_threshold`: pHash / dHash の一致閾値
- `match.*_min_continuous_match_seconds`: 候補種別判定の連続一致秒数閾値
- `report.max_candidates`: レポートに出力する候補の上限件数
- `tools.ffmpeg_path` / `tools.ffprobe_path`: 外部コマンドのパス

### 出力境界

| 出力ファイル | 内容 |
|---|---|
| `report.csv` | STRONG / MEDIUM / WEAK / REVIEW 候補のペア詳細 |
| `report.html` | 同上の HTML 版（目視確認用） |
| `debug_pairs.csv` | 全ペアの window 別詳細（IGNORE 含む） |
| `scanned_files.csv` | 全スキャンファイルの状態（OK / SKIPPED / FAILED / REVIEW） |
| `summary.txt` | 全体集計テキスト |
| `summary.json` | 全体集計 JSON |

候補種別の定義:

| 種別 | 条件 |
|---|---|
| `STRONG_CANDIDATE` | 5 分以上の連続一致、または複数 window で強い一致 |
| `MEDIUM_CANDIDATE` | 3 分以上の連続一致 |
| `WEAK_CANDIDATE` | 1 分以上の連続一致、または飛び飛びの一致が多い |
| `REVIEW` | ffmpeg 失敗・ffprobe 失敗・指紋生成失敗など処理異常 |
| `IGNORE` | 類似度が低い。HTML レポートには通常表示しない |

### 外部依存

- `ffmpeg`: フレームの一括抽出に使用
- `ffprobe`: 動画メタデータの取得に使用
- `Pillow`: フレーム画像のグレースケール変換・リサイズ
- `imagehash`: pHash / dHash の計算
- `PyYAML`: 設定ファイルの読み込み

外部コマンド（ffmpeg / ffprobe）は PATH に通っているか、設定ファイルでパスを指定すること。

### 変更してよい範囲

- `docs/recording_cleanup/`
- `src/recording_cleanup/`（移行後）
- `tests/recording_cleanup/`（移行後）

### 原則として変更しない範囲

- `AGENTS.md`
- `prompts/`
- `prompts_conversion/`
- `docs/templates/`
- `src/common/`
- `original/`（読み取り専用）
- 他のコマンド/アプリ配下

---

## 処理の流れ

```
1. 設定ファイル（YAML）を読み込む
2. 対象フォルダを再帰走査し、対象拡張子の動画ファイル一覧を取得する
3. 各ファイルのファイル名から映画属性（字幕/吹替/WOWOW 等）を抽出する（参考情報用）
4. 各ファイルに対して ffprobe でメタデータを取得する
5. メタデータの妥当性を確認し、問題のあるファイルを REVIEW / SKIPPED に分類する
6. 問題のないファイル（eligible）に対して ffmpeg / Pillow / imagehash でフレーム指紋を生成する
7. eligible 同士の全ペアについて指紋列を比較し、候補種別を判定する
8. 結果を CSV / HTML / summary としてレポートに出力する
```

処理の詳細は各 feature の `20_spec.md` で扱う。

---

## 機能一覧（feature 構成）

処理順に沿って feature フォルダ名に番号プレフィックスを付ける。

| feature | 対応する既存ファイル | 役割 | ドキュメント | 状態 |
|---|---|---|---|---|
| `010_scan_files` | `scanner.py` | 対象フォルダを再帰走査し VideoFile 一覧を返す | `docs/recording_cleanup/features/010_scan_files/` | 未着手 |
| `020_extract_metadata` | `metadata.py` | ffprobe でメタデータを取得する | `docs/recording_cleanup/features/020_extract_metadata/` | 未着手 |
| `030_extract_movie_attributes` | `movie_rules.py` | ファイル名から映画属性を抽出する（参考情報用） | `docs/recording_cleanup/features/030_extract_movie_attributes/` | 未着手 |
| `040_build_fingerprint` | `frame_hash.py` | ffmpeg / Pillow / imagehash で window 単位の指紋を生成する | `docs/recording_cleanup/features/040_build_fingerprint/` | 未着手 |
| `050_compare_fingerprints` | `sequence_match.py` | 指紋列を比較し候補種別を判定する | `docs/recording_cleanup/features/050_compare_fingerprints/` | 未着手 |
| `060_generate_report` | `report.py` | CSV / HTML / summary を出力する | `docs/recording_cleanup/features/060_generate_report/` | 未着手 |

---

## feature 分割方針

- 入力と出力が説明できる単位で分割する
- 1 つの責務に閉じており、単体テストの観点を書けること
- 処理順・パイプライン順が重要なため、フォルダ名に番号プレフィックスを付ける
- Python の実装ファイル名・モジュール名まで番号付きにしない
- `030_extract_movie_attributes` は現時点では独立した feature 候補とする。将来的にレポート専用でしか使わないと判断した場合、`060_generate_report` 側に統合する余地がある

**feature番号と実行順について:**

feature番号は厳密な実行順ではなく、設計上の処理グループ順を示す。

`020_extract_metadata` と `030_extract_movie_attributes` はどちらも「比較対象ファイルに情報を付与する段階」に属するfeatureとして扱う。
実装上は `030_extract_movie_attributes`（ファイル名のみで完結）が `020_extract_metadata` より先に呼ばれる場合があるが、feature番号は入れ替えない。
実際の呼び出し順は entrypoint / orchestration 側で扱う。

---

## entrypoint の責務

`src/recording_cleanup/entrypoint.py` が担当すること:

- CLI 引数を受け取る（argparse）
- 設定ファイルを読み込む
- 各 feature を処理順に呼び出す
- 結果を出力先ディレクトリへ書き出す
- 終了コードを返す

---

## entrypoint に入れないこと

- ファイルシステムの走査ロジック
- ffprobe / ffmpeg の呼び出し処理
- 指紋の計算・比較ロジック
- レポートの整形・出力処理
- 候補種別の判定ロジック
- 仕様にない便利機能

---

## features 配下の責務

`src/recording_cleanup/features/` 配下が担当すること:

- feature 固有の処理（走査・メタデータ取得・指紋生成・比較・レポート出力）
- 入力に対する処理結果の生成
- 単体テスト可能なロジック

標準出力や CLI 引数解析は原則として features 側には持たせない。

---

## 外部依存方針

- `ffmpeg` / `ffprobe` は外部コマンドとして利用する。PATH に通っているか、設定ファイルでパスを指定する
- `Pillow` / `imagehash` / `PyYAML` は既存 PoC の必要依存として利用を許可する
  - スターターキットの「標準ライブラリのみ」は学習用サンプルに対する制約であり、この既存 PoC コンバートにはそのまま適用しない
  - 外部ライブラリの利用理由・利用箇所・テスト方針は各 feature docs と `23_test_plan.md` で明記する
- `src/common/` へ早すぎる共通化はしない

---

## 設定ファイル方針

| ファイル | 位置づけ |
|---|---|
| `config.example.yaml` | 公開・標準設定の基準。設定項目と既定値の説明として扱う |
| `config.yaml` | ローカル実行用設定。環境依存パスや個人設定が含まれる可能性がある |

- コンバート後のリポジトリで `config.yaml` を git 追跡対象にするかどうかは人間確認が必要（保留）
- `config.yaml` と `config.example.yaml` の差分確認は後続作業とする

---

## テスト方針

- 既存テスト（`original/recording_cleanup_poc/tests/`）は維持対象の参考とする
- `ffmpeg` / `ffprobe` の `subprocess` 呼び出しは単体テストでモックする方針を引き継ぐ
- 実際の `ffmpeg` / `ffprobe` を使う確認は、必要に応じて手動テストまたは統合テストとして分離する
- 画像処理（Pillow / imagehash）のテストは、テスト用の小さな画像を生成してテストする既存方針を参照する
- 各 feature の詳細なテスト計画は `23_test_plan.md` で扱う

---

## チューニング対象

以下は確定設定ではなく、実データでの確認を経て調整するチューニング対象として扱う。

| 項目 | 設定箇所 | 概要 |
|---|---|---|
| `match.phash_distance_threshold` / `dhash_distance_threshold` | `config.yaml` | 閾値の緩め・絞りでノイズと漏れを調整 |
| `match.*_min_continuous_match_seconds` | `config.yaml` | STRONG / MEDIUM / WEAK 各境界値 |
| `fingerprint.windows` | `config.yaml` | window 名・位置・interval の調整 |
| `hd_filter.min_height` | `config.yaml` | SD ファイルを含める場合の閾値 |
| `report.max_candidates` | `config.yaml` | 出力件数の上限 |
| `short_video_fallback` | `config.yaml` | 短尺動画の補完処理。デフォルト無効。有効化・無効化は実データでの比較結果を見て判断する |

---

## common の扱い

`src/common/` は共通処理置き場だが、保護対象。

AIは人間の明示指示なしに `src/common/` を作成・更新しない。
共通化候補がある場合は、実装せず、設計書またはレビュー結果に提案として記録する。

---

## 今回やらないこと

- `original/` 配下のコード修正
- `src/` 側への実装移行
- 実装のリファクタリング
- 未使用関数（`extract_frame_fingerprint()` 等）の削除
- feature docs の作成（この `10_overview.md` のレビュー後に着手）
- common 化の実施
- 実データに基づく閾値調整

---

## 未決事項

| 項目 | 内容 | 判断が必要な理由 |
|---|---|---|
| `extract_frame_fingerprint()` の扱い | 現在 `cli.py` から未使用。正式 docs 化対象に含めるか | 将来の `check-file` コマンド用の準備の可能性があるため |
| `config.yaml` の git 追跡方針 | 追跡対象にするか `.gitignore` 対象にするか | 環境依存パスや個人設定が含まれる可能性があるため |
| `030_extract_movie_attributes` の統合判断 | 将来的に `060_generate_report` 側へ統合するか | 現時点ではレポートの参考情報専用だが、将来用途が広がる可能性があるため |
| `config.yaml` と `config.example.yaml` の差分 | 未確認 | 後続作業で確認が必要 |
| feature フォルダ名の番号プレフィックス | 設計上の処理グループ順として 010〜060 を採用。番号は厳密な実行順ではない（確定済み） | 確定済み。020 と 030 は番号を入れ替えない |

---

## 仕様変更時の扱い

実装中に仕様変更が必要だと判断した場合は、実装で勝手に吸収しない。

まず作業を止め、以下を整理する:

- 変更が必要だと判断した理由
- 影響を受ける feature
- 修正が必要なドキュメント
- 実装への影響
- テストへの影響

必要に応じて、対象 feature の `20_spec.md` に戻って見直す。

---

## 変更時の注意点

- `entrypoint.py` を厚くしない
- feature の責務を曖昧にしない
- `src/common/` へ勝手に共通化しない
- `original/` 配下を変更しない
- 他のコマンド/アプリ配下を変更しない
- 仕様にない便利機能を追加しない

---

## 後続作業

1. この `10_overview.md` を人間がレビューする
2. 必要に応じて `10_overview.md` を修正する
3. 未決事項（`extract_frame_fingerprint()` の扱い・`config.yaml` 追跡方針・番号プレフィックスの確定）を人間が判断する
4. feature docs 作成に進む。最初は `010_scan_files` の `20_spec.md` から着手する
5. 以降、処理順（020 → 030 → 040 → 050 → 060）に feature docs を展開する
