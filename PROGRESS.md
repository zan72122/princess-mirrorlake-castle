# PROGRESS — プリンセスと鏡湖の城

正本ブリーフは BRIEF.md。実装者は作業の節目ごとにこのファイルを更新し、
フェーズの状態を下の STATUS 行で示すこと。
Phase B の修正は、修正前に FIX_PLAN（対象領域と対象指標）をこのファイル
または専用ファイルに記録すること。

STATUS: PHASE_A_COMPLETED

## 記録欄
- セッション: https://claude.ai/code/session_017tygc4VKHdMqKqrTSfsA8R
- ブランチ: claude/relaxed-feynman-z3jk6r
- 開始: 2026-12-28 12:05 JST
- 実装者モデルの確認: 開始時にセッション情報で確認し、停止条件に該当しなかった（思考量 xhigh）

- 2026-12-28 13:20 JST Phase A 完了。`shots_before/`（9枚）→ `VISION_BEFORE.md`（測定前の目視）→ `eye_before/`（hero は実深度パス付き reliable=true）の順で作成し、凍結した。以後この3つは変更しない。
  - 測定の道具：`tools/phase.sh`（撮影と測定を毎回同じ条件で行う）、`eye_regions/*.json`（領域の座標）、`tools/eye_depth_bands.py`（Q2）、`tools/eye_mirror_pair.py`（Q4）
  - 補足：`banding` は幅130・高さ80画素（測定幅1440px）未満の領域では値を返さない。霧の横筋と湖底の段差の5領域が低すぎたため、修正に入る前に高さ .105〜.11 へ広げ、同じ凍結画像 `shots_before/` を測り直して `eye_before/` を確定した。

- 2026-12-28 13:20〜14:05 JST Phase B 前半（自分で見つけた問題 FX01〜FX22）。再測定2回目までで「直った」6件、「一部だけ動いた」5件、「動かなかった」9件。やり直しは `FIX_PLAN.json` の `tries` に、原因と直し方を直す前に書いた。
- 2026-12-28 14:05 JST 監査第1回（別エージェント。Phase A の凍結版を対象）：**差し戻し**。S0=1、S1=15、S2=24、S3=6、52点。全文は `audit/AUDIT1.md`、監査のカメラは `audit/views1/`。
- S0・S1 の全件と、効果の大きい S2・S3 を FX23〜FX42 として直す前に登録した。9アングルに写らない欠陥は、形を数える検査（`tools/geocheck.py`）、動作の検査（`tools/runcheck.mjs`）、寄りの撮影（`tools/closeups.js`）を作り、修正前の値を凍結した版 `phase-a-frozen` から取って `eye_before/` に足した（既にある値は書き換えていない）。
