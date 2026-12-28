#!/usr/bin/env python3
"""Before | after of every place whose named figure did not (fully) move, cut from the same spot of the same frames, to judge by eye whether the fault or the figure was the problem.
usage: pair_sheet.py <shots before> <shots after> <out.png>      places come from FIX_PLAN.json (verdict other than 直った) and eye_regions/; close-ups (c:) are left out: they were not kept for phase A"""
import json, os, sys
from PIL import Image, ImageDraw
B, A, out = sys.argv[1:4]; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); L = []
for p in json.load(open(f'{R}/FIX_PLAN.json')):
    if not p.get('done') or not p['targets'] or p['verdict'] == '直った': continue
    for s, r, m, *_ in p['targets']:
        v = s.split(':')[-1]; e = 'extra/' if s.startswith('x:') else ''
        if s in ('geo', 'run', 'bands', 'pair') or s.startswith('c:') or any(q[1:3] == (v, r) for q in L): continue
        L.append((p['id'], v, r, e, m))
W, H, C = 330, 300, 3; T = Image.new('RGB', (C * (2 * W + 24), -(-len(L) // C) * (H + 26)), (24, 26, 40)); d = ImageDraw.Draw(T)
for i, (id_, v, r, e, m) in enumerate(L):
    q = next(x for x in json.load(open(f'{R}/eye_regions/{e}{v}.json')) if x['name'] == r); X, Y = i % C * (2 * W + 24), i // C * (H + 26)
    for k, root in enumerate((B, A)):
        im = Image.open(f'{root}/{v}.png').convert('RGB'); w, h = im.size; bw = max(q['w'] * w, q['h'] * h * W / H) * 1.05; bh = bw * H / W; cx, cy = (q['x'] + q['w'] / 2) * w, (q['y'] + q['h'] / 2) * h
        T.paste(im.crop([int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2)]).resize((W, H), Image.LANCZOS), (X + k * (W + 4), Y))
    d.text((X + 4, Y + H + 7), f'{id_}  {v}:{r}  ({m})   before | after', fill=(240, 225, 190))
T.save(out); print(len(L), 'places', T.size)
