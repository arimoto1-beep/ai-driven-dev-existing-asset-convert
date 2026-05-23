# recording_cleanup_poc

録画ファイル同士について、番組名・チャンネル・録画日時に依存せず、動画内容が近い可能性のある候補を見つけるためのPoCです。最終判断は人間が目視確認する前提で、候補を減らせるかを検証することを目的にしています。

このPoCは削除ツールではありません。現時点のPoCでは、録画ファイルの削除・移動・DB更新は一切行わず、ファイルシステムを再帰走査して `report.csv` / `report.html` / `debug_pairs.csv` を出力します。既存DBも使いません。

最終目的はSD画質を含む大量録画ファイルの整理ですが、このPoC段階ではWindows上のHD画質ファイルを対象に、候補抽出精度・ノイズ量・レポート確認性・処理時間を検証します。

## 必要なもの

- Python 3.11 以上
- ffmpeg / ffprobe が PATH に通っていること、または `config.yaml` でパスを指定していること
- Windows 環境を想定

## インストール

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 実行例

```powershell
python -m recording_cleanup.cli --root "D:\Recorded" --config config.yaml --output "D:\cleanup_report" --verbose
```

主なオプション:

- `--root`: 再帰走査する録画フォルダ
- `--config`: YAML設定ファイル
- `--output`: レポート出力先
- `--max-files`: PoC実行時に走査件数を制限
- `--with-thumbnails`: 将来拡張用のサムネイル出力フラグ
- `--verbose`: 進捗表示

ffmpeg / ffprobe に PATH が通っていない場合は、`config.yaml` に以下のように書けます。

```yaml
tools:
  ffmpeg_path: ".\\ffmpeg\\bin\\ffmpeg.exe"
  ffprobe_path: ".\\ffmpeg\\bin\\ffprobe.exe"
```

## 判定の考え方

このPoCの主目的は、タイトル・チャンネル・ファイル名キーワードに依存せず、映像指紋だけで類似候補を見つけられるかを検証することです。候補種別の判定には pHash/dHash の距離、連続一致時間、best offset、windowごとの一致状況、低情報量フレームの除外結果を使います。

字幕/吹替、WOWOW、レターボックスなどの文字情報は、HTMLレポート上の参考情報としてのみ表示します。これらの文字情報で `candidate_type` は変更しません。

対象拡張子は `.ts`, `.mp4`, `.mkv`, `.m2ts` です。初期設定では `height >= 720` のHD動画を比較対象にし、heightが取れないファイルやffprobe失敗ファイルは `REVIEW` として出力します。

動画全体を1つの平均ベクトルにはせず、early_main / middle_probe / late_probe など複数のwindowごとにフレームを抽出し、pHash/dHashの時系列指紋列として比較します。抽出間隔やwindow位置は `config.yaml` で調整できます。比較時には録画開始タイミングのズレを考慮して時間方向にオフセットをずらし、単発一致よりも連続一致時間を重視します。

フレーム抽出はwindow単位でffmpegを起動し、`fps=1/<interval>,scale=320:-1` で連番JPEGを一括抽出します。抽出後の一時ファイルはpHash/dHash計算後に削除します。サンプル時刻ごとにffmpegを個別起動しないため、coarse設定でも処理時間を抑えやすくしています。

## レポートの見方

`report.csv` と `report.html` には、以下の候補種別が出力されます。

- `STRONG_CANDIDATE`: 5分以上の連続一致、または複数windowで強い一致
- `MEDIUM_CANDIDATE`: 3分以上の連続一致
- `WEAK_CANDIDATE`: 1分以上の連続一致、または飛び飛びの一致が多い
- `REVIEW`: ffmpeg失敗、ffprobe失敗、fingerprint生成失敗など、処理上の異常
- `IGNORE`: 類似度が低い候補。HTMLには通常表示しません

CSVにはファイルA/B、duration、size、resolution、best window、best offset、match ratio、最大連続一致秒数、総合スコア、理由が出ます。HTMLは目視確認しやすいよう候補ごとにまとまって表示します。

現在のレポートには、候補種別とは別に目視確認のための補助情報も出力します。

- `confidence`: `HIGH` / `MEDIUM` / `LOW`。scoreに基づく確度の目安。
- `review_priority`: `HIGH` / `MEDIUM` / `LOW`。確認順序の目安。
- `recommended_action`: 優先確認 / 確認 / 低優先で確認、という運用上の読み替え。現時点では主に `review_priority` を見て判断します。
- `review_summary`: 人間が一目で判断するための短い要約。
- `best_evidence_window`: 目視判断上もっとも根拠が強いwindow。
- `window_strength`: 各windowの `STRONG` / `MEDIUM` / `WEAK` / `NONE`。

共通windowなし、比較可能フレームなし、score=0 のようなペアは通常レポートには出さず、`IGNORE` として `debug_pairs.csv` に残します。通常レポートに出る `REVIEW` は、ffmpeg失敗、ffprobe失敗、fingerprint生成失敗など処理異常寄りのものに限定します。

## 注意点

このPoCは誤判定の可能性があります。黒画面、CM、番組内の定型映像、同じ局ロゴ、テロップ、短い一致などにより類似候補として出ることがあります。逆に、エンコード差、解像度差、編集差、ドロップ、音ズレ、フレーム欠落によって候補から漏れることもあります。

## 今後の拡張候補

- SQLiteキャッシュ
- summary.txt / summary.json
- scanned_files.csv
- サムネイル付きHTML強化
- 退避bat生成
- 既存DB連携
- 1ファイル照合 check-file
- 取り込みバッチ連携
- SD/HD同期
- 映画ルール
- 音声指紋

## CLI設計メモ

現時点のPoCでは、Windows上でHD画質ファイルを対象に、root配下を一括スキャンして全ペア比較します。
Linux連携やSQLite DB化はまだ実装しません。まずはWindows上のHD検証を優先します。

### 現在のPoCコマンド

root配下をスキャンし、対象ファイル同士を全ペア比較して `report.csv` / `report.html` / `debug_pairs.csv` を出力します。

```powershell
python -m recording_cleanup.cli --root "D:\RecordedTest" --config config.yaml --output "D:\cleanup_report"
```

用途:

- Windows上のHD検証用
- ファイルシステムを再帰スキャンする
- 既存DBは使わない
- 自動削除・自動移動は行わず、候補レポートだけを出す

### 将来のDB登録コマンド案

将来的にSQLite DBを導入した後、既存ファイルのfingerprintをDBへ登録するためのコマンド案です。

```bash
python -m recording_cleanup.cli index --root "/path/to/recorded_hd" --db fingerprints.sqlite3 --config config.yaml
```

目的:

- 既存ファイルをスキャンする
- metadata / fingerprint をSQLiteに保存する
- 後続の1ファイル照合で再利用する

### 将来の1ファイル確認コマンド案

Linuxの取り込みバッチから、新規ファイルのフルパスを渡して既存DBと照合するためのコマンド案です。

```bash
python -m recording_cleanup.cli check-file --file "/path/to/new_file.ts" --db fingerprints.sqlite3 --config config.yaml --output "/path/to/report"
```

目的:

- 新規ファイル1件だけの metadata / fingerprint を作る
- SQLite上の既存fingerprintと比較する
- 候補があれば `report.csv` / `report.html` を出力する
- 取り込みバッチから呼び出せる形にする

### 運用方針

- 自動削除・自動移動はしない
- 候補レポートを出すだけにする
- `HIGH` / `MEDIUM` / `LOW` の確認優先度を使って人間が確認する
- Linux連携はSQLite DB化後に実施する
- Linux側は当面SD画質中心のため、DB化前はWindows上のHD検証を優先する
