#!/usr/bin/env python3
"""Numbers for VERIFICATION.md, read from the saved reports only. usage: verify_tables.py <eye_before> <eye_after> > tables.md
The hero table is the untouched output of eye_compare.py; the others put the nine views and the main regions side by side."""
import json, sys, subprocess, os
B, A = sys.argv[1:3]; H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); J = lambda p: json.load(open(p))
V = [('hero', '最遠景（hero）'), ('front', '正面（front）'), ('quarter', '斜め（quarter）'), ('back', '背面（back）'), ('side', '側面（side）'), ('high', '俯瞰（high）'), ('low', '水面近く（low）'), ('inside', '回廊の中（inside）'), ('princess', 'プリンセス（princess）')]
rep = lambda r, v: J(f'{r}/report.json' if v == 'hero' else f'{r}/views/{v}/report.json'); RB = {v: rep(B, v) for v, _ in V}; RA = {v: rep(A, v) for v, _ in V}
f = lambda x: '—' if x is None else ('%.4g' % x if isinstance(x, float) else str(x)); pair = lambda b, a: f'{f(b)} → {f(a)}'
def table(head, rows): print('| ' + ' | '.join(head) + ' |'); print('|' + '---|' * len(head)); [print('| ' + ' | '.join(r) + ' |') for r in rows]; print()
print('### 全体（9アングル）\n'); table(['アングル', 'lap 1440px', 'lap 720px', 'lap 360px', 'micro_detail_ratio'], [[n] + [pair(RB[v]['laplacian_var_by_scale'][k], RA[v]['laplacian_var_by_scale'][k]) for k in ('1440', '720', '360')] + [pair(RB[v]['micro_detail_ratio_1440_over_360'], RA[v]['micro_detail_ratio_1440_over_360'])] for v, n in V])
table(['アングル', 'p1', 'p50', 'p99', '250以上の割合', '10以下の割合'], [[n] + [pair(RB[v]['brightness'][k], RA[v]['brightness'][k]) for k in ('p1', 'p50', 'p99', 'highlight_ratio_ge250', 'shadow_ratio_le10')] for v, n in V])
table(['アングル', 'streak_energy', 'periodic_share', 'Lab a 平均', 'Lab b 平均', 'symmetry_error'], [[n] + [pair(RB[v]['banding'].get(k), RA[v]['banding'].get(k)) for k in ('streak_energy', 'periodic_share')] + [pair(RB[v]['lab_ab_mean'][k], RA[v]['lab_ab_mean'][k]) for k in ('a_mean_signed', 'b_mean_signed')] + [pair(RB[v]['symmetry_error_mean_abs'], RA[v]['symmetry_error_mean_abs'])] for v, n in V])
print('### 主要領域（eye.py --regions と tools/eye_region_lab.py）\n'); LB, LA = J(f'{B}/region_lab.json'), J(f'{A}/region_lab.json')
rows = []
for v, n in V:
    for q in RB[v].get('regions', {}):
        b, a = RB[v]['regions'][q], RA[v]['regions'][q]; lb, la = LB[v][q], LA[v][q]
        rows.append([f'{v}:{q}', pair(b['lap_var'], a['lap_var']), pair(b['mean_brightness'], a['mean_brightness']), pair(b['p99_brightness'], a['p99_brightness']), pair(lb['std'], la['std']), pair(lb['b'], la['b']), pair(b['banding'].get('streak_energy'), a['banding'].get('streak_energy'))])
table(['領域', 'lap', '明るさ平均', 'p99', 'std', 'Lab b', 'streak_energy'], rows)
print('### 追加の領域と検査（Phase B で足したもの。修正前の値は凍結した版から取った）\n'); XB, XA = J(f'{B}/region_extra.json'), J(f'{A}/region_extra.json'); CB, CA = J(f'{B}/closeups.json'), J(f'{A}/closeups.json')
table(['領域', '明るさ平均', '広がり（3〜97%）', '暗い画素 %', 'lap_rel', 'std'], [[f'{t}{v}:{q}'] + [pair(D[v][q].get(k), E[v][q].get(k)) for k in ('mean', 'range', 'dark_share', 'lap_rel', 'std')] for t, D, E in (('', XB, XA), ('', CB, CA)) for v in D for q in D[v] if v in E and q in E[v]])
gb, ga = J(f'{B}/geocheck.json'), J(f'{A}/geocheck.json'); N = dict(window_blocked='塞がれた窓', window_crowded='窓どうしの重なり', chapel_eave_gap='礼拝堂の軒の隙間を抜ける光線', deck_rock='床を突き抜ける岩', tree_in_wall='壁に刺さる木', ward_gap='囲いの切れ目を抜ける光線', gable_poke='屋根を突き抜ける切妻', keystone_clash='要石とぶつかる受け石', boat_water='舟の内側に見える水 %', road_trees='道の上の木')
rb, ra = J(f'{B}/runcheck.json'), J(f'{A}/runcheck.json'); table(['検査', '前', '後'], [[n, f(gb[k]), f(ga[k])] for k, n in N.items()] + [['視点を変えたとき描かれない木', f(rb['missing']), f(ra['missing'])]])
if os.path.exists(f'{H}/eye_audit2/geocheck.json'):                              # checks added after the second audit: some defects came in with the first round of repairs, so its build has a column of its own
    gc, rc = J(f'{H}/eye_audit2/geocheck.json'), J(f'{H}/eye_audit2/runcheck.json'); M = dict(sleeve_skin='肌より内側にある袖の頂点 %', boat_poke='船体の外へ出た舟の材', beam_gap='鐘の梁と壁のすき間 m', flash_float='屋根から浮いた水切り', yard_rock='中庭の石畳より高い岩の点', band_door='石の帯が横切る扉', arch_bar='足元が閉じた橋の輪', road_boughs='道の上へ張り出す枝の木')
    table(['監査第2回のあとに足した検査', '凍結版', '監査第2回が見た版', '後'], [[n, f(gb[k]), f(gc[k]), f(ga[k])] for k, n in M.items()] + [[n, f(rb[k]), f(rc[k]), f(ra[k])] for k, n in (('hem_buried', '水階段で石に埋まる布 %'), ('hem_buried_worst', '同、いちばん悪い向き %'), ('stuck', '灯籠の裏へ回れず止まる道（996通り中）'))])
if os.path.exists(f'{H}/eye_audit3/geocheck.json'):                              # and after the third
    gd, rd = J(f'{H}/eye_audit3/geocheck.json'), J(f'{H}/eye_audit3/runcheck.json'); M = dict(bodice_skin='胴着より外へ出た肌 %', waist_gap='腰で布が体から離れる所 %', dish_finger='灯籠の皿を貫く手 %', tiara_gap='ティアラと髪のすき間 mm', rope_open='開いたまま終わる髪の束', hem_lift='水面から裾の布までの高さ cm（負なら水の中）', fleche_hole='小尖塔の瓦を抜ける視線 %', fleche_spike='小尖塔の台を突き抜ける棟飾り', dorm_tile='屋根窓の中に見える主屋根の瓦 %', flash_poke='水切りを突き抜ける瓦 %', boat_ends='船体の外に見える内側の板（船首・船尾を含む）', oarlock_gap='オール受けの輪と軸のすき間 cm', slope_shrubs='右岸の丘に立つ、形のある茂みと石')
    table(['監査第3回のあとに足した検査', '凍結版', '監査第2回が見た版', '監査第3回が見た版', '後'], [[n, f(gb.get(k)), f(gc.get(k)), f(gd.get(k)), f(ga.get(k))] for k, n in M.items()] + [['解像度が変わるときに空になるコマ', f(rb.get('blank_frames')), '測っていない', f(rd.get('blank_frames')), f(ra.get('blank_frames'))]])
print('### Q2 深度帯\n'); db, da = J(f'{B}/depth_bands.json'), J(f'{A}/depth_bands.json'); table(['帯', '距離の中央値 m', '面積', '標準偏差（帯全体）', '標準偏差（局所）', 'lap', 'L', 'Lab b'], [[n, f(da[k]['median_m'])] + [pair(db[k][m], da[k][m]) for m in ('area', 'contrast_std', 'local_std', 'lap', 'L', 'b')] for k, n in (('near', '近'), ('mid', '中'), ('far', '遠'))]); print('予想との一致（前）', db['prediction'], '\n\n予想との一致（後）', da['prediction'], '\n')
print('### Q4 本物と映り込み\n'); mb, ma = J(f'{B}/mirror_pair.json'), J(f'{A}/mirror_pair.json'); table(['組', '明るさの比（線形、映り込み÷本物）', 'L の差', 'std の比', 'lap の比', '形の相関'], [[k] + [pair(mb[k][m], ma[k][m]) for m in ('light_ratio', 'L_diff', 'std_ratio', 'lap_ratio', 'shape')] for k in mb])
print('### hero：eye_compare.py の出力（そのまま）\n'); print(subprocess.run([sys.executable, f'{H}/eye_compare.py', f'{B}/report.json', f'{A}/report.json'], capture_output=True, text=True).stdout)
