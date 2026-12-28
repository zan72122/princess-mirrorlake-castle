#!/usr/bin/env python3
"""What eye.py does not report per region: colour, spread and stray pixels.
usage: eye_region_lab.py <shots dir> <out.json>      regions = eye_regions/<view>.json, 1440 px width for Lab and std, full size for specks
third argument `extra` = eye_regions/extra/<view>.json, places added in Phase B; adds mean, range (3rd to 97th percentile), dark_share (% of pixels under 0.35 of the median) and lap_rel (Laplacian variance over mean brightness squared x1000)
specks = isolated pixels per 10,000 that differ from the 5x5 median by more than 45 levels and have no similar neighbour (bright / dark counted apart)"""
import cv2, sys, json, glob, os, numpy as np
src, out = sys.argv[1:3]; sub = sys.argv[3] if len(sys.argv) > 3 else ''; W, R = 1440, {}
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../eye_regions', sub, '*.json'))):
    v = os.path.basename(f)[:-5]
    if not os.path.exists(f'{src}/{v}.png'): continue
    o = cv2.imread(f'{src}/{v}.png'); h = round(o.shape[0] * W / o.shape[1]); i = cv2.resize(o, (W, h), interpolation=cv2.INTER_AREA); lab = cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32); G = cv2.cvtColor(o, cv2.COLOR_BGR2GRAY)
    d = G.astype(np.int16) - cv2.medianBlur(G, 5); K = np.ones((3, 3), np.float32); sp = [(m & (cv2.filter2D(m.astype(np.float32), -1, K, borderType=cv2.BORDER_CONSTANT) <= 3)) for m in (d > 45, d < -45)]
    cut = lambda a, q: a[int(q['y'] * a.shape[0]):int((q['y'] + q['h']) * a.shape[0]), int(q['x'] * a.shape[1]):int((q['x'] + q['w']) * a.shape[1])]; R[v] = {}
    for q in json.load(open(f)): L = cut(lab, q).reshape(-1, 3); R[v][q['name']] = dict(L=round(float(L[:, 0].mean()), 2), a=round(float(L[:, 1].mean()), 2), b=round(float(L[:, 2].mean()), 2), std=round(float(cut(g, q).std()), 2), specks_bright=round(float(cut(sp[0], q).mean() * 1e4), 2), specks_dark=round(float(cut(sp[1], q).mean() * 1e4), 2)); c = cut(g, q); R[v][q['name']].update(dict(mean=round(float(c.mean()), 2), range=round(float(np.percentile(c, 97) - np.percentile(c, 3)), 1), dark_share=round(float((c < .35 * np.median(c)).mean() * 100), 2), lap_rel=round(float(cv2.Laplacian(c, cv2.CV_32F).var() / c.mean() ** 2 * 1e3), 2)) if sub else {})
    if sub:                                                                      # dL = lighter (+) or darker (-) than the reference region; drop20, see below; seams = straight vertical edges, 14 px or more, that no cloud would have
        for q in json.load(open(f)):
            if q.get('ref'): R[v][q['name']]['dL'] = round(R[v][q['name']]['L'] - R[v][q['ref']]['L'], 2)
            if q['name'] == 'fog_edge':                                          # drop20 = the largest fall of L* within 20 px (at 1080 lines), median over the columns: how hard the edge of the fog is
                n20 = round(20 * o.shape[0] / 1080); Lf = cv2.blur(cut(cv2.cvtColor(o.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0], q), (9, 3)); R[v][q['name']]['drop20'] = round(float(np.median(np.abs(Lf[n20:] - Lf[:-n20]).max(0))), 2)
            if q['name'] == 'sky':
                c = cv2.blur(cut(G, q).astype(np.float32), (1, 3)); d1 = c[:, 1:] - c[:, :-1]; w3 = np.pad(np.abs(c[:, 3:] - c[:, :-3]), ((0, 0), (1, 1))); side = np.maximum(np.abs(np.roll(d1, 3, 1)), np.abs(np.roll(d1, -3, 1))); m = (w3 >= 6) & (np.abs(d1) >= 3) & (side < np.abs(d1) * .35); n = 0
                for sg in (1, -1):
                    k = m & (d1 * sg > 0); k[:, :4] = k[:, -4:] = False; run = np.zeros(k.shape[1], int)
                    for r in np.vstack([k, np.zeros((1, k.shape[1]), bool)]): n += int(((run >= 14) & ~r).sum()); run = np.where(r, run + 1, 0)
                R[v]['sky']['seams'] = n
json.dump(R, open(out, 'w'), indent=1)
