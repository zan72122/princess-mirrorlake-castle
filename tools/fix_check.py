#!/usr/bin/env python3
"""FIX_PLAN.json is written before a fix; this reads the same figures again afterwards and says whether the named figure moved.
usage: fix_check.py <eye_before dir> <eye_after dir> [--write]     --write stores the result in FIX_PLAN.json and renders FIX_PLAN.md
target = [source, region, metric, want, least]  source: a view name (eye.py regions), "lab:<view>" (region_lab), "bands", "pair"; want: up | down | to:<value>;
least = smallest change that counts as moved (absolute). "to:<v>" counts when the distance to v shrinks by at least `least`.
a plan with "base": "<dir>" is judged against the figures of the version the audit looked at (kept in that folder) and not against phase A: used for faults that came in during phase B."""
import json, sys, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); a = [x for x in sys.argv[1:] if not x.startswith('--')]; P = json.load(open(f'{R}/FIX_PLAN.json'))
def get(root, src, reg, met):
    try:
        if src == 'bands': return json.load(open(f'{root}/depth_bands.json'))[reg][met]
        if src == 'geo': return json.load(open(f'{root}/geocheck.json'))[met]
        if src == 'run': return json.load(open(f'{root}/runcheck.json'))[met]
        if src.startswith('c:'): return json.load(open(f'{root}/closeups.json'))[src[2:]][reg][met]
        if src == 'pair': return json.load(open(f'{root}/mirror_pair.json'))[reg][met]
        if src.startswith('lab:'): return json.load(open(f'{root}/region_lab.json'))[src[4:]][reg][met]
        if src.startswith('x:'): return json.load(open(f'{root}/region_extra.json'))[src[2:]][reg][met]
        q = json.load(open(f'{root}/report.json' if src == 'hero' else f'{root}/views/{src}/report.json'))['regions'][reg]; return q[met] if met in q else q['banding'][met]
    except (KeyError, FileNotFoundError): return None
def judge(b, n, want, least):
    if b is None or n is None: return None
    if want == 'up': return n - b >= least
    if want == 'down': return b - n >= least
    v = float(want[3:]); return abs(b - v) - abs(n - v) >= least
for p in P:
    if len(a) == 2 and p.get('done'):
        p['result'] = []
        for s, r, m, w, l in p['targets']: b, n = get(f"{R}/{p['base']}" if p.get('base') else a[0], s, r, m), get(a[1], s, r, m); p['result'].append([b, n, judge(b, n, w, l)])
        ok = [x[2] for x in p['result']]; p['verdict'] = '目視だけで確かめた（指標なし）' if not p['targets'] else '直った' if ok and all(ok) else '一部だけ動いた' if any(ok) else '未検証の修正（動かなかった）'
        print(p['id'], p['verdict'], *[f"{s}:{r}.{m} {b}->{n} ({w})" for (s, r, m, w, l), (b, n, k) in zip(p['targets'], p['result'])], sep=' | ')
if '--write' in sys.argv:
    json.dump(P, open(f'{R}/FIX_PLAN.json', 'w'), ensure_ascii=False, indent=1); W = {'up': '上がる', 'down': '下がる'}
    o = ['# FIX_PLAN — 修正の事前登録と再測定', '', '修正の前に「対象領域」「対象指標」「動いたと数える最小の変化」を決めて `FIX_PLAN.json` に書き、コミットしてから直す。', '再測定は同じアングル・同じ条件・測定幅1440pxで行い、`tools/fix_check.py` が前後の値を読んで判定する。動かなかったものは「未検証の修正」と記録する。', '', '領域の座標は `eye_regions/<アングル>.json`（画面比の x, y, w, h）。`lab:` は `tools/eye_region_lab.py`、`bands` は `tools/eye_depth_bands.py`、`pair` は `tools/eye_mirror_pair.py`、`x:` は Phase B で足した区画、`c:` は寄りの撮影（`tools/closeups.js`）、`geo` は `tools/geocheck.py`、`run` は `tools/runcheck.mjs` の値。', '']
    C = {}
    for f in [f for f in os.listdir(f'{R}/eye_regions') if f.endswith('.json')]: C[f[:-5]] = {q['name']: (q['x'], q['y'], q['w'], q['h']) for q in json.load(open(f'{R}/eye_regions/{f}'))}
    for f in os.listdir(f'{R}/eye_regions/extra'): C['x:' + f[:-5]] = C['c:' + f[:-5]] = {q['name']: (q['x'], q['y'], q['w'], q['h']) for q in json.load(open(f'{R}/eye_regions/extra/{f}'))}
    for p in P:
        o += [f"## {p['id']}（{p['sev']}・{p['from']}）{p['issue']}", f"- 原因：{p.get('cause', '調査中')}", f"- 直し方：{p.get('change', '')}"] + ([f"- 「前」の値：監査第{p['base'][-1]}回が見た版（`{p['base']}/`）。Phase B の途中で入ったか形が変わった欠陥なので、凍結版とは比べない。"] if p.get('base') else []) + ['', '| 対象領域 | 座標 | 指標 | ねらい | 最小変化 | 前 | 後 | 判定 |', '|---|---|---|---|---|---|---|---|']
        for i, (s, r, m, w, l) in enumerate(p['targets']):
            v = s[4:] if s.startswith('lab:') else r.split(':')[0] if s == 'pair' else s; n = r.split(':')[-1]; c = C.get(v, {}).get(n); q = p.get('result', [])[i:i + 1]; b = q[0][0] if q else get(f"{R}/{p.get('base', 'eye_before')}", s, r, m)
            o.append(f"| {s}:{r} | {', '.join(map(str, c)) if c else {'bands': '深度帯', 'geo': '形の検査', 'run': '動作の検査'}.get(s, '')} | {m} | {W.get(w, w.replace('to:', '→ '))} | {l} | {b} | {q[0][1] if q else ''} | {('動いた' if q[0][2] else '動かない') if q else '未測定'} |")
        o += [''] + [f"- やり直し{k + 1}：{t['why']}。→ {t['do']}" for k, t in enumerate(p.get('tries', []))]
        o += ['', f"**結果：{p['verdict'] if p.get('done') and p.get('verdict') else ('記録のみ' if p.get('skip') else '未実施')}**" + (f" {p['note']}" if p.get('note') else ''), '']
    open(f'{R}/FIX_PLAN.md', 'w').write('\n'.join(o) + '\n')
