# 人間判断メモ: recording_cleanup_poc

> このファイルは、棚卸し結果に対する人間判断メモです。
> 正式仕様ではありません。
> 後続の 10_overview.md や feature docs 作成時の前提として参照します。

---

## 対象棚卸し

- 対象: `docs/recording_cleanup/_conversion/inventory.md`
- 対象PoC: `original/recording_cleanup_poc/`

---

## 判断方針サマリー

| 判断項目 | 推奨方針 | 状態 |
|---|---|---|
| 外部ライブラリの扱い | Pillow / imagehash / PyYAML の利用を許可する | 推奨方針あり・人間確認が必要 |
| feature分割の境界 | 6候補を 010〜060 の番号プレフィックス付きで採用。番号は設計グループ順 | 確定済み |
| extract_frame_fingerprint() | すぐには削除しない。用途確認を保留 | 人間確認が必要 |
| テスト方針 | 既存のモック戦略を基本的に引き継ぐ | 推奨方針あり |
| config.yaml / config.example.yaml | config.example.yaml を基準にし、config.yaml の追跡方針を確認 | 人間確認が必要 |
| short_video_fallback | 現時点では既存挙動を維持。チューニング対象として扱う | 推奨方針あり |

---

## 1. 外部ライブラリの扱い

### 推奨方針

- 今回の recording_cleanup_poc では、Pillow / imagehash / PyYAML の利用を許可する
- スターターキットの「標準ライブラリのみ」は、学習用サンプルに対する制約であり、既存PoCコンバートにはそのまま適用しない
- ただし、外部ライブラリの利用理由、利用箇所、テスト方針は docs 側に明記する

### 理由

- 動画フレームの画像処理とハッシュ計算がPoCの中心処理であり、外部ライブラリを前提にした構造になっているため
- 代替実装を検討すると、コンバートではなく再実装に近くなるため

### 後続docsへの反映

- `10_overview.md` に依存ライブラリ方針を記載する
- `build_fingerprint` feature の仕様・設計で Pillow / imagehash の利用箇所を明記する
- `23_test_plan.md` で ffmpeg/ffprobe のモック方針と、画像処理部分の扱いを明記する

---

## 2. feature分割の境界

### 推奨方針（仮・10_overview.md 作成時に確定）

以下の6候補を仮方針として扱う。確定ではない。

| feature候補 | 対応ファイル |
|---|---|
| `scan_files` | `scanner.py` |
| `extract_metadata` | `metadata.py` |
| `extract_movie_attributes` | `movie_rules.py` |
| `build_fingerprint` | `frame_hash.py` |
| `compare_fingerprints` | `sequence_match.py` |
| `generate_report` | `report.py` |

- `cli.py` は feature ではなく entrypoint / orchestration として扱う方針
- `movie_rules.py` は現時点では `extract_movie_attributes` として独立候補にする
- ただし、将来的にレポート専用でしか使わないと判断した場合は `generate_report` 側に統合する余地がある

### 決定済み事項（10_overview.md レビュー後に確定）

- feature フォルダには番号プレフィックスを付ける（010〜060）
- 番号は厳密な実行順ではなく、設計上の処理グループ順を示す
- `020_extract_metadata` と `030_extract_movie_attributes` はどちらも「比較対象ファイルに情報を付与する段階」のfeatureとして扱う
- 実装上は `030_extract_movie_attributes`（ファイル名のみで完結）が `020_extract_metadata` より先に呼ばれる場合があるが、番号は入れ替えない
- 実際の呼び出し順は entrypoint / orchestration 側で扱う

---

## 3. extract_frame_fingerprint() の扱い

### 推奨方針

- すぐには削除しない
- ただし、正式docs化の対象に含めるかどうかは保留する
- 将来の `check-file` コマンド等で使う予定があるかを人間確認する

### 理由

- PoCの試行錯誤の痕跡である可能性がある
- いきなり削除すると、将来想定していた用途を失う可能性がある

### 後続作業

- `10_overview.md` では未使用または将来候補として扱う
- `build_fingerprint` feature の正式仕様に含めるかどうかは、feature docs 作成前に判断する

---

## 4. テスト方針

### 推奨方針

- 既存のモック戦略を基本的に引き継ぐ
- 外部プロセス呼び出し（ffmpeg / ffprobe の subprocess.run）は単体テストではモックする
- 実際の ffmpeg/ffprobe を使う確認は、必要に応じて手動テストまたは統合テストとして分離する

### 理由

- 単体テストの安定性と再現性を保つため
- CIや開発環境に ffmpeg/ffprobe がない場合でもテストできるようにするため

### 後続docsへの反映

- `23_test_plan.md` で、単体テストと手動確認の境界を明記する

---

## 5. config.yaml / config.example.yaml の運用方針

### 推奨方針

- 公開・標準設定の説明は `config.example.yaml` を基準にする
- `config.yaml` はローカル実行用設定として扱う
- コンバート後の公開リポジトリでは、`config.yaml` を追跡対象にするかどうかを人間確認する

### 理由

- `config.yaml` には環境依存パスや個人設定が入る可能性があるため
- `config.example.yaml` を基準にした方が、利用者が再現しやすいため

### 後続作業

- `config.yaml` と `config.example.yaml` の差分確認を行う
- 必要なら `config.yaml` は `.gitignore` 対象にするか検討する

---

## 6. short_video_fallback の扱い

### 推奨方針

- 現時点では既存挙動を維持する（デフォルト無効のまま）
- 有効化・無効化の判断は、実データでの比較結果を見て決める
- `10_overview.md` ではチューニング対象として扱う

### 理由

- 短尺動画に対する補完は有用な可能性があるが、誤判定への影響もあり得るため
- PoC段階のチューニング項目として扱うのが自然なため

---

## 7. 今回は判断しないこと

以下は、この `human_decisions.md` では最終判断しない事項です。

- 実装のリファクタリング方針
- 未使用関数の削除
- feature分割の最終確定
- common化の実施
- `src/` 側への移行方法
- `tests/` の書き換え

---

## 後続作業への引き継ぎ

`10_overview.md` 作成時は、この `human_decisions.md` を参照してください。

前提としての合意事項（推奨方針）:

- 外部ライブラリ（Pillow / imagehash / PyYAML）は許可する前提で進める
- feature分割は `inventory.md` の6候補を仮方針として扱う
- `cli.py` は entrypoint / orchestration として扱う
- 正式docs化前に、人間がこのメモの内容を確認する

人間確認が必要な残り事項:

- `extract_frame_fingerprint()` を正式docs化の対象に含めるかどうか
- `config.yaml` のgit追跡方針
