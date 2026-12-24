---
name: macro-refresh
description: マクロ経済モニター（ir-evaluator/data/macro/report.html と元データの JSON）を最新データで作り直す。上書き前の状態は data/macro/history/<日付>/ に、実行ログは history/log.jsonl に残る。ユーザーが「マクロを更新」「report.html を更新」「マクロモニターを作り直す」「macro refresh」と言ったとき、または評価の前にマクロデータが古いとき（overall.json の _meta.fetched_at が 1 週間以上前）に使う。
---

# マクロ経済モニターの更新

`uv run python -m macro.refresh`（`ir-evaluator/macro/refresh.py`）を実行して、結果を確かめる。
取得・生成・過去分の保存はすべてこのコマンドの中で行う。スキルの中でファイルを手でコピーしたり、
個別の `macro.fetch*` を順に叩いたりしない（GitHub Actions の週次更新と同じ処理にそろえるため）。

## 手順

1. **前提を確認する**（`ir-evaluator/` で）
   - `git status --short data/macro` で未コミットの変更がないか見る。あれば上書きしてよいかユーザーに聞く。
   - master では毎週月曜 7:00 JST に GitHub Actions（`.github/workflows/macro-refresh.yml`）が同じ更新をコミットする。
     手元で更新する前に `git pull` を勧める（コンフリクトを避けるため）。
   - 必要な環境変数: `FRED_API_KEY` / `ESTAT_APP_ID` / `GOOGLE_API_KEY`。値は表示せず、設定の有無だけ確認する。

2. **実行する**
   ```bash
   uv run python -m macro.refresh            # 既定: 過去分を保存してから更新
   uv run python -m macro.refresh --model <model>   # 解説文のモデルを変える場合
   ```
   - 通信先（api.stlouisfed.org / api.e-stat.go.jp / generativelanguage.googleapis.com など）がサンドボックスで
     拒否されたら、ユーザーに `! cd ir-evaluator && make macro-refresh` を実行してもらう。
   - 数分かかる。終了コード 1 は「どれかのステップが失敗」を意味し、成功したステップの結果は書き込まれている。

3. **結果を確かめる**
   - 最後に出る結果表（`[OK]` / `[FAIL]` とステップ名）を読む。ステップは
     `archive` → `japan_market` → `overall` → `us` → `sectors` → `sectors_extra` → `report`。
   - `[FAIL]` のステップは前回のデータのまま残る。原因（API キー未設定、一時的な不通、LLM の JSON 崩れなど）を
     detail から読み取る。`report` だけが LLM の一時エラーで失敗した場合は、もう一度実行すれば通ることが多い。
   - `git diff --stat data/macro` で更新されたファイルと、新しくできた `data/macro/history/<日付>/` を確認する。

4. **報告する**（日本語、短く）
   - 各ステップの成否、失敗があればその理由と対処
   - 過去分の保存先（`data/macro/history/<日付>/`。同じ日付が既にあればスキップされた旨）
   - 生成されたページ: `ir-evaluator/data/macro/report.html`
   - コミットはユーザーに聞いてから行う。

## 過去分の保存について

- 保存されるのは上書き前の `report.html`・`narrative.json`・データ JSON（`indicator_catalog.json` は静的設定なので対象外）。
- フォルダ名の日付は、保存対象の report.html が生成された日（ページ内の「ページ生成日時」）。
- `history/log.jsonl` には 1 回の実行ごとに 1 行、実行時刻・保存先・各ステップの成否が追記される。
- 過去分を残したくない一回限りの実行では `--no-archive` を付ける（ログは書かれる）。
- 過去のページを見たいときは `data/macro/history/<日付>/report.html` をブラウザで開く。
