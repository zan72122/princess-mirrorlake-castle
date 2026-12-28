#!/usr/bin/env python3
"""The lake as a mirror, in pairs (VERIFICATION Q4).
usage: eye_mirror_pair.py <shots dir> <out.json>

Every region called <name>_mirror in eye_regions/<view>.json is compared with its partner <name>, at 1440 px width like eye.py.
light_ratio = mean linear light of the reflection / of the thing (1 = as bright); L_diff in CIE L; lap_ratio and fine_ratio = sharpness of the reflection / of
the thing (below 1 = softer); shape = correlation of the flipped reflection with the thing after a small search (1 = the same picture upside down)."""
import cv2, sys, json, glob, os, numpy as np
src, out = sys.argv[1:3]; W, R = 1440, {}
lin = lambda g: np.where(g <= .04045, g / 12.92, ((g + .055) / 1.055) ** 2.4)
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), '../eye_regions/*.json'))):
    v = os.path.basename(f)[:-5]; r = {q['name']: q for q in json.load(open(f))}; P = [n for n in r if n + '_mirror' in r]
    if not P or not os.path.exists(f'{src}/{v}.png'): continue
    i = cv2.imread(f'{src}/{v}.png'); h = round(i.shape[0] * W / i.shape[1]); i = cv2.resize(i, (W, h), interpolation=cv2.INTER_AREA); g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32); lab = cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    cut = lambda a, q: a[int(q['y'] * h):int((q['y'] + q['h']) * h), int(q['x'] * W):int((q['x'] + q['w']) * W)]
    for n in P:
        a, b = r[n], r[n + '_mirror']; Y = lambda q: float(sum(k * lin(cut(i, q)[..., c] / 255.).mean() for c, k in ((2, .2126), (1, .7152), (0, .0722)))); L = lambda q: cut(lab, q).reshape(-1, 3).mean(0); lp = lambda q: float(cv2.Laplacian(cut(g, q), cv2.CV_32F).var())
        A, B = cut(g, a), cv2.flip(cut(g, b), 0); k = min(A.shape[0], B.shape[0]); w = min(A.shape[1], B.shape[1]); A = cv2.GaussianBlur(A[-k:, :w], (0, 0), 2); B = cv2.GaussianBlur(B[-k:, :w], (0, 0), 2); my, mx = max(2, k // 6), max(2, w // 30)
        s = float(cv2.matchTemplate(A, B[my:-my, mx:-mx], cv2.TM_CCOEFF_NORMED).max()); la, lb = L(a), L(b); fs = lambda q: float(cut(g, q).std())
        R[f'{v}:{n}'] = dict(light=round(Y(a), 4), light_mirror=round(Y(b), 4), light_ratio=round(Y(b) / Y(a), 3), L=round(float(la[0]), 1), L_mirror=round(float(lb[0]), 1), L_diff=round(float(lb[0] - la[0]), 1), b=round(float(la[2]), 1), b_mirror=round(float(lb[2]), 1), std_ratio=round(fs(b) / fs(a), 3), lap=round(lp(a), 1), lap_mirror=round(lp(b), 1), lap_ratio=round(lp(b) / lp(a), 3), shape=round(s, 3))
json.dump(R, open(out, 'w'), indent=1); [print(k, json.dumps(v)) for k, v in R.items()]
