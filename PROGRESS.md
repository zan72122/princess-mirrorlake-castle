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
