#!/usr/bin/env python3
"""Aerial perspective in numbers (VERIFICATION Q2).
usage: eye_depth_bands.py <hero.png> <hero_depth.png> <out.json> [depth_range.json]

The real depth pass (near = 255, far = 1, no geometry = 0, linear) splits the land above the eye line into three bands.
Only land above the horizon row is used: below it the picture is water, where the depth is the lake's and the colour is a reflection.
The castle box is left out, so that the bands compare landscape with landscape. Band limits were fixed from the terrain, before the colours were looked at.
All figures at 1440 px width, like eye.py. contrast_std = standard deviation of the luma inside the band; local_std = mean 15 px window deviation (not
raised by a slow gradient across the band); lap = variance of the Laplacian; L, a, b = mean CIE Lab."""
import cv2, sys, json, os, numpy as np
W, BANDS, CASTLE = 1440, dict(near=(0, 2200), mid=(2200, 5200), far=(5200, 1e9)), (.44, .42, .10, .15)
img, dep, out = sys.argv[1:4]; rng = json.load(open(sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(dep), 'depth_range.json')))['hero']
i = cv2.imread(img); h = round(i.shape[0] * W / i.shape[1]); i = cv2.resize(i, (W, h), interpolation=cv2.INTER_AREA); d = cv2.resize(cv2.imread(dep, 0), (W, h), interpolation=cv2.INTER_NEAREST).astype(np.float32)
m = np.where(d > 0, rng[0] + (255 - d) / 254 * (rng[1] - rng[0]), -1)
# horizon row from the hero camera (src/views.js): pos y 14.5, at y 37.5, 668 m away, fov 46
el = np.arctan2(37.5 - 14.5, np.hypot(27 - 14, 668)); hy = int(h / 2 + np.tan(el) / np.tan(np.radians(23)) * h / 2)
ok = m > 0; ok[hy - 4:] = False; x, y, w, k = CASTLE; ok[int(y * h):int((y + k) * h), int(x * W):int((x + w) * W)] = False
g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32); lab = cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); lap = cv2.Laplacian(g, cv2.CV_32F); mu = cv2.blur(g, (15, 15)); sd = np.sqrt(np.maximum(cv2.blur(g * g, (15, 15)) - mu * mu, 0))
R = {'width': W, 'horizon_row': hy, 'limits_m': {k: [v[0], None if v[1] > 1e8 else v[1]] for k, v in BANDS.items()}}
for n, (a, b) in BANDS.items():
    s = ok & (m >= a) & (m < b); c = cv2.erode(s.astype(np.uint8), np.ones((3, 3))) > 0; e = cv2.erode(s.astype(np.uint8), np.ones((15, 15))) > 0
    R[n] = dict(area=round(float(s.mean()), 4), median_m=round(float(np.median(m[s]))), contrast_std=round(float(g[s].std()), 2), local_std=round(float(sd[e].mean()), 2), lap=round(float(lap[c].var()), 1), L=round(float(lab[..., 0][s].mean()), 2), a=round(float(lab[..., 1][s].mean()), 2), b=round(float(lab[..., 2][s].mean()), 2))
q = lambda k: [R[n][k] for n in ('near', 'mid', 'far')]; dn = lambda v: v[0] > v[1] > v[2]
R['prediction'] = dict(lower_contrast_with_distance=dict(std=dn(q('contrast_std')), local_std=dn(q('local_std')), lap=dn(q('lap'))), bluer_with_distance=dict(b=dn(q('b'))), lighter_with_distance=q('L')[0] < q('L')[1] < q('L')[2])
json.dump(R, open(out, 'w'), indent=1); print(json.dumps(R))
