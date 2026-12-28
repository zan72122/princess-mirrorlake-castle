#!/usr/bin/env python3
"""Thin horizontal lines and steps on still water, which the banding figures of eye.py do not see (it looks for a repeating period, and any real shore edge or soft gradient adds to its energy).
usage: eye_hline.py <image> [<image> ...] [--map out.png]     written after the first re-measurements had shown the gap, so it explains a result and judges no fix
hline = 99.5th percentile of how far the brightness of a row, averaged over 61 px along it, leaves the line between the rows 3 px above and below (levels out of 255, 1440 px width)
step_len = longest run, in % of the region's width, of such a departure of more than 1.0 level that stays within 2 rows"""
import cv2, sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from eye import banding_metrics      # the same figures eye.py gives, for the same strips
Q = {'岸を除いた左の水面': (0, .57, .33, .10), '岸を除いた右の水面': (.68, .59, .32, .10), '手前の湖底の段差（中央）': (.40, .85, .14, .10), '左上の空': (0, 0, .40, .30)}
A = sys.argv[1:]; M = A[A.index('--map') + 1] if '--map' in A else None; A = A[:A.index('--map')] if M else A; cols = []
for f in A:
    col = []
    o = cv2.imread(f); h = round(o.shape[0] * 1440 / o.shape[1]); r = cv2.resize(o, (1440, h), interpolation=cv2.INTER_AREA); g = cv2.cvtColor(r.astype(np.float32) / 255, cv2.COLOR_BGR2GRAY) * 255
    for n, (x, y, w, t) in Q.items():
        c = cv2.blur(g[int(y * h):int((y + t) * h), int(x * 1440):int((x + w) * 1440)], (61, 1)); d = np.abs(c[3:-3] - (c[:-6] + c[6:]) / 2); m = cv2.dilate((d > 1.).astype(np.uint8), np.ones((3, 1), np.uint8)) > 0; run = np.zeros(m.shape[0], int); best = 0
        for k in m.T: run = np.where(k, run + 1, 0); best = max(best, run.max())
        print(f.split('/')[-2], n, 'hline', round(float(np.percentile(d, 99.5)), 2), 'step_len', round(100 * best / m.shape[1], 1), '| eye.py banding', {k: v for k, v in banding_metrics(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY)[int(y * h):int((y + t) * h), int(x * 1440):int((x + w) * 1440)]).items() if k != 'dominant_period_px'})
        p = r[int(y * h):int((y + t) * h), int(x * 1440):int((x + w) * 1440)][3:-3]; q = p.copy(); q[d > 1.] = (60, 60, 230); z = np.vstack([p, q]); col.append(cv2.resize(z, (800, round(z.shape[0] * 800 / z.shape[1])), interpolation=cv2.INTER_AREA))
    cols.append(np.vstack(col))
if M: cv2.imwrite(M, np.hstack(cols))      # one column per image: each region, then the same with the marked pixels in red
