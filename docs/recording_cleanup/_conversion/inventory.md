# 棚卸し: recording_cleanup_poc

> このファイルは中間棚卸し用の作業台です。正式仕様ではありません。
> feature分割・common化・チューニング候補は「候補」であり、確定ではありません。

---

## 対象フォルダ

`original/recording_cleanup_poc/`

---

## ファイル構成

```text
original/recording_cleanup_poc/
├── README.md
├── requirements.txt
├── config.example.yaml
├── config.yaml
├── .gitignore
├── recording_cleanup/
│   ├── __init__.py
│   ├── cli.py
│   ├── scanner.py
│   ├── metadata.py
│   ├── movie_rules.py
│   ├── frame_hash.py
│   ├── sequence_match.py
│   └── report.py
└── tests/
    ├── test_config.py
    ├── test_metadata.py
    ├── test_movie_rules.py
    ├── test_frame_hash.py
    ├── test_sequence_match.py
    └── test_report.py
```

---

## 各ファイルの役割

### ルートファイル

| ファイル | 役割 |
|---|---|
| `README.md` | PoCの目的・実行方法・判定仕様・レポートの見方・今後の拡張候補を記述。設計意図が最も集約されているドキュメント |
| `requirements.txt` | 依存ライブラリ: `Pillow`（画像処理）、`imagehash`（pHash/dHash計算）、`PyYAML`（設定読み込み）、`pytest`（テスト） |
| `config.example.yaml` | 設定のサンプル。対象拡張子、HDフィルタ、fingerprint window定義、match閾値、レポート最大件数、ffmpeg/ffprobeパスを定義 |
| `config.yaml` | 実運用設定（内容は `config.example.yaml` と同等） |

### `recording_cleanup/` パッケージ

| ファイル | 役割 |
|---|---|
| `__init__.py` | バージョン定義のみ（`0.1.0`） |
| `cli.py` | CLIエントリポイント。argparse、設定読み込み、全体処理フローの制御、出力ファイル書き出しを担う。処理の「指揮者」にあたる |
| `scanner.py` | 指定フォルダを再帰走査し、対象拡張子に一致する動画ファイルの一覧（`VideoFile`）を返す |
| `metadata.py` | ffprobeを呼び出し、duration・解像度・コーデック・stream有無を取得する。ffprobe失敗・タイムアウト時もエラー情報付きで返し、例外を上位に伝播させない |
| `movie_rules.py` | ファイル名から字幕/吹替/WOWOW/レターボックス等の映画関連キーワードを抽出する。候補種別（STRONG/MEDIUM等）の決定には使わず、HTMLレポートの参考情報表示専用 |
| `frame_hash.py` | ffmpegでwindow単位のフレームを一括抽出し、Pillowでグレースケール変換・リサイズ後にpHash/dHashを計算する。低情報量フレーム（黒画面・フラット）を検出してフラグを立てる。短尺動画フォールバック（`short_video_fallback`）もサポート |
| `sequence_match.py` | 2本の動画の指紋列を時間シフトしながらハミング距離で比較する。連続一致秒数・match ratio・スコアから候補種別（STRONG/MEDIUM/WEAK/IGNORE/REVIEW）に分類する |
| `report.py` | 比較結果を `report.csv`・`report.html`・`debug_pairs.csv`・`scanned_files.csv`・`summary.txt`・`summary.json` として出力する。ソート・confidence判定・review_priority・review_summary・window_strengthの計算も担う |

### `tests/` ディレクトリ

| ファイル | テスト対象 |
|---|---|
| `test_config.py` | `config.example.yaml` の読み込みと必須キー確認 |
| `test_metadata.py` | ffprobe成功/失敗/タイムアウト時のメタデータ解析（`subprocess.run` をモック） |
| `test_movie_rules.py` | ファイル名からの映画属性抽出・差分ノート生成 |
| `test_frame_hash.py` | window抽出・short_video fallback・ffmpeg失敗時のREVIEWエラー（`subprocess.run` をモック、画像は実生成） |
| `test_sequence_match.py` | 時間シフト比較・連続一致秒数・候補分類・低情報量フレーム除外 |
| `test_report.py` | CSV/HTML出力・ソート順・confidence/review_priority・window_strength・summary出力 |

---

## 処理の流れ（概略）

```
main() 起動
│
├─ 設定ファイル（YAML）を読み込む
│
├─ scanner: rootを再帰走査 → VideoFile一覧を取得
│
├─ 各ファイルについて
│   ├─ movie_rules: ファイル名から映画属性を抽出（参考情報用）
│   ├─ metadata: ffprobeでduration・解像度・コーデックを取得
│   ├─ メタデータ妥当性チェック
│   │   ├─ ffprobe失敗 / video stream無し / duration不明 / height不明 → REVIEW
│   │   └─ height < min_height → SKIPPED（比較対象外）
│   └─ 問題なし → eligible（比較対象）リストに追加
│
├─ eligible各ファイルについて
│   └─ frame_hash: window定義に従い指紋を生成
│       ├─ ffmpegで各windowのフレームを一括抽出（fps=1/interval, scale=320:-1）
│       ├─ Pillowでグレースケール64x64変換
│       ├─ imagehashでpHash/dHash計算
│       ├─ 低情報量フレーム（黒/フラット）を検出してフラグ付け
│       └─ 短尺動画の場合はshort_video_fallback windowで補完
│
├─ eligible同士の全ペア（combinations）について
│   └─ sequence_match: 共通window同士を時間シフトしながら比較
│       ├─ ハミング距離でフレーム単位の一致判定
│       ├─ 連続一致秒数・match ratio・スコアを計算
│       └─ STRONG / MEDIUM / WEAK / IGNORE / REVIEW に分類
│
└─ report: 結果を各フォーマットで出力
    ├─ report.csv / report.html（STRONG/MEDIUM/WEAK/REVIEWのみ）
    ├─ debug_pairs.csv（全ペア、window別詳細）
    ├─ scanned_files.csv（全スキャンファイルの状態）
    └─ summary.txt / summary.json（全体集計）
```

---

## feature候補（候補）

以下はコードから読み取れる処理の区切りをもとにした分割案です。確定ではありません。

| 候補 | 対応ファイル | 候補とした理由 |
|---|---|---|
| `scan_files` | `scanner.py` | 責務が明確で独立しており、入力（rootパス）と出力（VideoFileリスト）が単純 |
| `extract_metadata` | `metadata.py` | ffprobe呼び出しに閉じており、他の処理と疎結合 |
| `extract_movie_attributes` | `movie_rules.py` | ファイル名解析のみで、他の処理と独立。ただしレポート専用のため統合も検討可 |
| `build_fingerprint` | `frame_hash.py` | ffmpeg依存・外部ライブラリ依存が最も大きく、独立したfeatureにしやすい |
| `compare_fingerprints` | `sequence_match.py` | 外部ツール依存なし。pureなアルゴリズム処理で独立性が高い |
| `generate_report` | `report.py` | 出力形式の定義・ソート・priority計算をまとめて担っており、レポート生成の責務が完結している |

`cli.py` はentrypointとして薄く保つのが自然な構造になっている。

---

## チューニング・改善候補（候補）

以下はコードと設定から気づいた調整・改善の候補です。確定ではありません。

### 設定チューニング候補

- `match.phash_distance_threshold` / `dhash_distance_threshold`: 閾値の緩め・絞りでノイズと漏れを調整できる
- `match.*_min_continuous_match_seconds`: STRONG/MEDIUM/WEAK各境界値の調整
- `fingerprint.windows`: window名・位置・interval_secondsの調整。coarse（interval=10）とfine（interval=1）の使い分け
- `hd_filter.min_height`: SDファイルを含める場合の閾値調整
- `report.max_candidates`: 出力件数上限

### 実装改善候補

- `extract_frame_fingerprint()`（frame_hash.py）は `build_window_fingerprint()` とは別の1フレーム抽出実装だが、現在のcli.pyからは使われていない。将来の `check-file` コマンド用の準備と読めるが、用途の確認が必要
- `_iter_timestamps()` 関数が定義されているがcli.pyから直接は呼ばれていない（frame_hash.py内部での将来利用の準備と思われる）
- `short_video_fallback` の有効化は `config.yaml` の `short_video.enabled: true` で切り替えられるが、`config.example.yaml` には定義されているが `enabled` キーがないため、デフォルトは `False`

---

## common化候補（候補）

- ffmpegの呼び出しパターン（ffprobe呼び出しは `metadata.py`、ffmpegフレーム抽出は `frame_hash.py` でそれぞれ実装）: 将来的にffmpeg呼び出しのラッパーを共通化する案はあるが、現状は用途が異なり結合度が低いため、今の段階では共通化の必要性は低い候補

---

## 人間判断が必要な点

- **feature分割の境界をどこにするか**: `movie_rules.py` をレポート側に統合するか、独立featureとして残すか。現状はレポート参考情報専用だが、将来の用途次第
- **`extract_frame_fingerprint()` の扱い**: 現在のcliから使われていない。`check-file` コマンド用の準備として残すか、将来コマンドが実装されるまで削除するか
- **外部ライブラリ（Pillow・imagehash）の継続使用**: AI駆動開発スターターキットのルールでは「実装コードでは Python標準ライブラリのみを使うこと」とある。このPoCの外部ライブラリ依存をどう扱うか（ライブラリ継続使用を許可するか、代替実装を検討するか）
- **テスト方針**: 既存テストは `unittest.mock` で ffmpeg/ffprobe呼び出しをモックしている。このモック戦略を引き継ぐかどうか
- **`config.yaml` の運用方針**: `config.example.yaml` と `config.yaml` が両方存在する。コンバート後の運用でどちらをベースにするか
- **short_video_fallback の有効化方針**: `config.example.yaml` にセクションはあるが `enabled` キーがなくデフォルト無効。有効化の判断は人間レビューで行う

---

## 未確認事項

- `config.yaml`（実運用設定）と `config.example.yaml` の差分（ファイルは読んだが、両者の値の違いは確認していない）
- `.gitignore` の内容（コンバート方針への影響は低いと判断して省略）
- `with_thumbnails` フラグ（`--with-thumbnails`）の将来実装: frame_hash.py に hook コードが存在するが、現時点では画像の保存処理は未実装
