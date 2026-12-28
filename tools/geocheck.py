#!/usr/bin/env python3
"""Faults between parts, counted by casting rays at the built geometry instead of judged by eye.
usage: geocheck.py <folder with the tools to test> <out.json>      the same counts are taken from the frozen first version and from the present one
window_blocked  windows whose opening is crossed by a string course, a neighbouring tower or any other stone
window_crowded  windows where stone stands within 0.6 m in front of any part of the opening frame
chapel_eave_gap sight lines from outside and below that slip between the chapel wall and its roof into the sky
deck_rock       spots on the road through the gate and over the first bay of the bridge where the first thing met from above is rock
tree_in_wall    conifers on the crag whose trunk stands less than 1 m from, or inside, masonry
ward_gap        directions (of 720, from three places in the ward, eye height) that leave the ward without meeting stone and not through the gate
gable_poke      spots behind the ridge of the hall where the front gable stands above the back slope
keystone_clash  arches of the loggia whose keystone is covered by a balcony bracket
boat_water      share of the boat's inside, seen from above, where the first thing met is below the waterline (%)
road_trees      trees of the wood standing on the road beyond the bridge
-- added after the second audit --
boat_poke       spots on the outside of the boat's planking where seats, ribs or floor boards are met first
beam_gap        metres missing between the ends of the bell beam and the wall of the belfry (both ends together)
flash_float     spire dormers whose apron stands more than 12 cm off the slates at any corner
yard_rock       spots in the ward (0.3 m grid) where rock or loose greenery is met before the paving
band_door       doors crossed by a string course
arch_bar        arches of the bridge with stone lying across the water between their feet
road_boughs     trees whose crown can reach the bridge or the road beyond it
sleeve_skin     share of the sleeve petals that lies under the skin of shoulder and arm (%)"""
import sys, os, json, math
D = os.path.abspath(sys.argv[1]); sys.path.insert(0, D); os.chdir(D)
import numpy as np, trimesh, traceback, scene as SC, masonry as MA, castle as CA, props as PR, geo as GE
WIN, TREE, BOAT = [], [], []
w0 = MA.window
def window(b, W, cu, y0, w, h, order, *a, **k):
    o = w0(b, W, cu, y0, w, h, order, *a, **k)
    if o is not None: WIN.append((W, cu, y0, w, h, type(b), id(b)))
    return o
MA.window = window; CA.window = window
c0 = PR.conifer
def conifer(h, *a, **k): q = c0(h, *a, **k); q._tree = h; return q
SC.conifer = conifer; m0 = GE.Builder.merge
def merge(self, q, R=None, t=(0, 0, 0), *a, **k):
    if hasattr(q, '_tree'): TREE.append((np.array(t, float), q._tree))
    return m0(self, q, R, t, *a, **k)
GE.Builder.merge = merge; b0 = PR.boat
def boat(b, c, a): BOAT.append((np.array(c, float), a)); return b0(b, c, a)
PR.boat = boat; SC.boat = boat
DOOR, DORM, BELL = [], [], []; d0 = MA.door
def door(b, W, cu, y0, w, h, *a, **k): DOOR.append((W, cu, y0, w, h, id(b))); return d0(b, W, cu, y0, w, h, *a, **k)
MA.door = door; CA.door = door; l0 = CA.lucarne
def lucarne(b, c, a, y, r, *q): DORM.append(np.array(c, float) + [math.sin(a) * r, y, math.cos(a) * r]); return l0(b, c, a, y, r, *q)
CA.lucarne = lucarne; e0 = CA.bell
def bell(b, c): BELL.append(np.array(c, float)); return e0(b, c)
CA.bell = bell
a0 = GE.Builder.add; CALL = {}
def add(self, mat, *a, **k):
    n = len(self.parts.get(mat, [])); a0(self, mat, *a, **k)
    if len(self.parts.get(mat, [])) > n: CALL[id(self.parts[mat][n][0])] = [f'{os.path.basename(f.filename)}:{f.lineno} {f.name}' for f in traceback.extract_stack(limit=5)[:-1]][::-1]; KEEP.append(self.parts[mat][n][0])
KEEP = []
if '-i' in sys.argv: GE.Builder.add = add
b = GE.Builder(); main = id(b); SC.build(b)
V, F, M, names = [], [], [], []; o = 0
for m, L in b.parts.items():
    if m in ('leaf', 'petal', 'needle', 'bark', 'reed', 'pad', 'flame', 'lampglass'): continue
    for part in L:
        C = np.asarray(part[0], float).reshape(-1, 3); V.append(C); F.append(np.arange(len(C)).reshape(-1, 3) + o); M.append(np.full(len(C) // 3, len(names))); o += len(C)
    names.append(m)
V = np.vstack(V); F = np.vstack(F); M = np.concatenate(M); mesh = trimesh.Trimesh(V, F, process=False); ray = mesh.ray
def first(o, d, only=None):
    """distance and material of the first hit"""
    o = np.asarray(o, float).reshape(-1, 3); d = np.asarray(d, float).reshape(-1, 3); d = d / np.linalg.norm(d, axis=1)[:, None]; t = np.full(len(o), np.inf); mt = np.full(len(o), -1)
    p, ir, it = ray.intersects_location(o, d, multiple_hits=False); t[ir] = np.linalg.norm(p - o[ir], axis=1); mt[ir] = M[it]; return t, mt
R = {}; glass = [names.index(n) for n in ('wglass', 'stained', 'lead', 'room', 'curtain') if n in names]
blocked = crowd = 0; LIST = []
for W, cu, y0, w, h, *q in WIN:
    if q[1] != main: continue
    U, Y = np.meshgrid(cu + np.linspace(-.36, .36, 5) * w, y0 + np.linspace(.12, .72, 7) * h); U, Y = U.ravel(), Y.ravel(); a = W(U, Y, np.full(U.size, 1.6)); e = W(U, Y, np.full(U.size, .03)); t, _m = first(a, e - a); L = np.linalg.norm(e - a, axis=1); bl = (t < L - .01).mean() > .04; blocked += bl; LIST.append(('blocked', np.round(W(np.array([cu]), np.array([y0]), np.zeros(1))[0], 1).tolist(), w, h, [names[i] for i in set(_m[t < L - .01])])) if bl else 0
    U = np.r_[np.full(6, cu - w * .62), np.full(6, cu + w * .62)]; Y = np.tile(y0 + np.linspace(.1, .8, 6) * h, 2); a = W(U, Y, np.full(12, .62)); e = W(U, Y, np.full(12, .30)); t, _ = first(a, e - a); t2, _ = first(e, a - e); cr = (np.minimum(t, t2) < .31).mean() > .2; crowd += cr; LIST.append(('crowded', np.round(W(np.array([cu]), np.array([y0]), np.zeros(1))[0], 1).tolist(), w, h)) if cr else 0
R['window_blocked'] = int(blocked); R['window_crowded'] = int(crowd); R['windows'] = sum(q[6] == main for q in WIN)
# chapel eaves: walls x 21..38, z -9.5..-1, wall head 20.5. Only faces turned toward the eye are drawn, so only they close the view
O, T = [], []
for side in ('s', 'n', 'w', 'apse'):
    for s in np.linspace(.02, .98, 26):
        if side == 'apse': g = .15 + s * (math.pi - .3); n = np.array([math.sin(g), math.cos(g)]); q = np.array([38 + 4.3 * n[0], -5.25 + 4.1 * n[1]])
        else: n = dict(s=np.array([0, 1.]), n=np.array([0, -1.]), w=np.array([-1., 0]))[side]; q = dict(s=(21.5 + 11.5 * s, -1.), n=(21.5 + 16 * s, -9.5), w=(21., -8.8 + 7 * s))[side]
        for lat in (-7., -2.5, 0, 2.5, 7.):
            for sl in (.12, .22, .34):
                for up in np.arange(.02, .62, .04): L = math.hypot(3, lat); T.append((q[0] + n[0] * .31, 20.5 + up, q[1] + n[1] * .31)); O.append((q[0] + n[0] * 3.31 - n[1] * lat, 20.5 + up - L * sl, q[1] + n[1] * 3.31 + n[0] * lat))
O, T = np.array(O), np.array(T); d = T - O; d /= np.linalg.norm(d, axis=1)[:, None]; seen = np.zeros(len(O), bool); fn = mesh.face_normals
for i0 in range(0, len(O), 1000):
    p, ir, it = ray.intersects_location(O[i0:i0 + 1000], d[i0:i0 + 1000], multiple_hits=True); k = (fn[it] * d[i0:i0 + 1000][ir]).sum(1) < 0; seen[i0 + np.unique(ir[k])] = True
R['chapel_eave_gap'] = int((~seen).sum()); LIST += [('gap', np.round(O[i], 2).tolist(), np.round(T[i], 2).tolist()) for i in np.flatnonzero(~seen)[::25]]; R['chapel_eave_rays'] = len(O)
X, Z = np.meshgrid(np.arange(38., 62., .4), np.arange(-18.1, -13.8, .4)); P = np.c_[X.ravel(), np.full(X.size, 11.2), Z.ravel()]; t, m = first(P, np.tile([0, -1., 0], (len(P), 1))); R['deck_rock'] = int(((m == names.index('rock')) & (t < 3.0)).sum()); R['deck_spots'] = len(P)
wall = [i for i, n in enumerate(names) if n in ('ashlar', 'trim')]; bad = 0; A = np.linspace(0, math.tau, 24, endpoint=False)
for p, h in TREE:
    near = 9.
    for f in (.12, .3, .5): o = np.tile(p + [0, h * f, 0], (24, 1)); t, m = first(o, np.c_[np.sin(A), 0 * A, np.cos(A)]); k = np.isin(m, wall); near = min(near, t[k].min() if k.any() else 9.)
    bad += near < 1.
R['tree_in_wall'] = int(bad); R['trees_on_crag'] = len(TREE)
A = np.arange(720) * math.tau / 720; esc = 0
for p in ((-3., 10.1, -14.), (25., 10.1, -15.), (36., 10.1, -14.5)):
    d = np.c_[np.sin(A), 0 * A, np.cos(A)]; t, m = first(np.tile(p, (720, 1)), d); far = (t > 80)
    with np.errstate(divide='ignore', invalid='ignore'): zg = p[2] + d[:, 2] / d[:, 0] * (47. - p[0])
    g_ = (far & ~((d[:, 0] > 0) & (np.abs(zg + 16) < 2.5))); LIST += [('open', p, int(i / 2)) for i in np.flatnonzero(g_)[::4]]; esc += int((far & ~((d[:, 0] > 0) & (np.abs(zg + 16) < 2.5))).sum())
R['ward_gap'] = esc
X, Z = np.meshgrid(np.arange(-3, 7.01, .2), np.arange(4., 10.4, .2)); P = np.c_[X.ravel(), np.full(X.size, 60.), Z.ravel()]; t, m = first(P, np.tile([0, -1., 0], (len(P), 1))); y = 60 - t; ry = CA.PTOP + .25; e = .75; sl = 11.6 / (CA.PZ1 + e - (CA.PZ0 + CA.PZ1) / 2); back = ry + (Z.ravel() - (CA.PZ0 - e)) * sl; R['gable_poke'] = int(((y > back + .45) & np.isin(m, [names.index('slate'), names.index('trim')]) & (Z.ravel() < 10.0)).sum())
n = 0; bay = 34 / 7
for i in range(7): x = CA.PX0 + bay * (i + .5); y = np.linspace(8.1, 8.7, 6); P = np.c_[np.tile(x + np.array([-.12, 0, .12]), 6), np.repeat(y, 3), np.full(18, CA.PZ1 + 1.2)]; t, m = first(P, np.tile([0, 0, -1.], (18, 1))); n += (t < .85).mean() > .1
R['keystone_clash'] = int(n)
c, a = BOAT[0]; u, z = np.meshgrid(np.linspace(-.5, .5, 21), np.linspace(-1.7, 1.7, 41)); k = np.abs(u) < .55 * np.clip(1 - np.abs(z / 2.35) ** 2.6, 0, 1) ** .75; u, z = u[k], z[k]; L = np.c_[u.ravel(), np.zeros(u.size), z.ravel()] @ GE.roty(a).T + c; P = L.copy(); P[:, 1] = 2.; t, m = first(P, np.tile([0, -1., 0], (len(P), 1))); LIST += [('water', np.round(L[i], 2).tolist(), round(float(z[i]), 2), names[m[i]]) for i in np.flatnonzero(2. - t < .02)[::12]]; R['boat_water'] = round(float((2. - t < .02).mean() * 100), 1)
f = f'{D}/../public/assets/trees.bin'; s = s_ = np.fromfile(f, np.uint16).reshape(-1, 4); x = s[:, 0] / 65535 * 9000 - 4500; z = s[:, 1] / 65535 * 9000 - 4500; ax, az, bx, bz = 183., -30., 262., -46.; k = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1); R['road_trees'] = int((np.hypot(x - ax - k * (bx - ax), z - az - k * (bz - az)) < 3.6).sum())
# ---- added after the second audit
def near(mat, c, r): return [np.asarray(p[0], float).reshape(-1, 3) for p in b.parts.get(mat, []) if np.abs(np.asarray(p[0], float).reshape(-1, 3).mean(0) - c).max() < r]
c, a = BOAT[0]; RB = GE.roty(a); n = 0
for sg in (-1, 1): y, z = np.meshgrid(np.linspace(.0, .32, 12), np.linspace(-2.1, 2.1, 211)); y, z = y.ravel(), z.ravel(); o = np.c_[np.full(y.size, sg * 1.4), y, z] @ RB.T + c; t, m = first(o, np.tile(np.array([-sg, 0, 0.]) @ RB.T, (y.size, 1))); ok = np.isfinite(t) & (t < 1.4); n += int((ok & (m == names.index('oak'))).sum())
R['boat_poke'] = n
q = BELL[0] + [0, .26, 0]; gap = 0.
for sg in (-1, 1):
    p, ir, it = ray.intersects_location([q + [0, .0, 0]], [[sg, 0, 0.]], multiple_hits=True); dd = np.abs(p[:, 0] - q[0]); mm = M[it]; oak = dd[(mm == names.index('oak')) & (dd < 6)]; st = dd[np.isin(mm, [names.index('ashlar'), names.index('trim')]) & (dd < 6)]; gap += max(0., st.min() - oak.max()) if len(oak) and len(st) else 9.
R['beam_gap'] = round(float(gap), 2)
sl = np.isin(M, [names.index('slate')]); top_ = [d for d in DORM if d[1] > 50]; n = 0
for d in top_:
    k = sl & (np.abs(V[F].mean(1) - d).max(1) < 3.5); sm_ = trimesh.Trimesh(V, F[k], process=False); L = [x for x in near('lead', d, 1.6) if np.ptp(x, 0).max() > .9 and np.ptp(x, 0).max() < 2.4 and x[:, 1].max() < d[1] + .25]; n += any(trimesh.proximity.closest_point(sm_, x)[1].max() > .12 for x in L)
R['flash_float'] = int(n); R['spire_dormers'] = len(top_)
G_ = [np.asarray(p[0], float).reshape(-1, 3) for m in ('leaf', 'reed', 'bark') for p in b.parts.get(m, [])]; G_ = np.vstack([g for g in G_]); gm = trimesh.Trimesh(G_, np.arange(len(G_)).reshape(-1, 3), process=False)
X, Z = np.meshgrid(np.arange(-26., 40., .3), np.arange(-21., 3.9, .3)); X, Z = X.ravel(), Z.ravel(); from_ = PR.pdist(X[None], Z[None], [(-15., 4.), (19., 4.), (21., -1.), (21., -9.5), (38., -9.5), (41., -12.), (41., -20.), (30., -20.), (15., -26.), (-3., -27.), (-21., -22.), (-31., -9.), (-29., 6.), (-15., 6.)][::1])[0]; P = np.c_[X, np.full(X.size, 9.6), Z]; t, m = first(P, np.tile([0, -1., 0], (len(P), 1))); lv = names.index('paving'); rk = (m == names.index('rock')) & (t < 1.6); below = 9.6 - t; k = rk & (below > 8.2) & (from_ > .15); R['yard_rock'] = int(k.sum()); R['yard_spots'] = int(((m == lv) | k).sum()); LIST += [('rock', np.round(P[i], 1).tolist(), round(float(below[i]), 2)) for i in np.flatnonzero(k)[::6]]
n = 0; tr = names.index('trim')
for W, cu, y0, w, h, i_ in DOOR:
    if i_ != main: continue
    U, Y = np.meshgrid(cu + np.linspace(-.34, .34, 5) * w, y0 + np.linspace(.10, .74, 24) * h); U, Y = U.ravel(), Y.ravel(); a_ = W(U, Y, np.full(U.size, .55)); e_ = W(U, Y, np.full(U.size, -.2)); t, m = first(a_, e_ - a_); hit = (m == tr) & (t < .72); n += hit.mean() > .03; LIST += [('door', np.round(W(np.array([cu]), np.array([y0]), np.zeros(1))[0], 1).tolist(), round(float(hit.mean()), 2))] if hit.mean() > .03 else []
R['band_door'] = int(n); R['doors'] = len(DOOR)
n = 0; zc_, dz_ = -16., -14.; pp = 135. / 8
for i in range(7):
    x = 48 + pp * (i + .5); zf = zc_ + dz_ * float(CA.ss_((x - 48) / 135)); hit = 0
    for xo in (-2., 0., 2.):
        zz = zf + np.linspace(-3.6, 3.6, 73); P = np.c_[np.full(73, x + xo), np.full(73, .30), zz]; t, m = first(P, np.tile([0, -1., 0], (73, 1))); hit += int((np.isfinite(t) & (t < 2.7) & (m == tr)).sum())
    n += hit > 0
R['arch_bar'] = int(n)
x = s_[:, 0] / 65535 * 9000 - 4500; z = s_[:, 1] / 65535 * 9000 - 4500; dmin = np.full(len(x), 99.)
for (ax, az), (bx, bz) in (((150., -29.), (183., -30.)), ((183., -30.), (262., -46.))): k = np.clip(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2), 0, 1); dmin = np.minimum(dmin, np.hypot(x - ax - k * (bx - ax), z - az - k * (bz - az)))
TC = json.load(open(f'{D}/../public/assets/world.json'))['trees']; R['road_boughs'] = int((dmin[:sum(TC[:3])] < 7.0).sum())
import princess as PP
q = GE.Builder(); [PP.sleeve(q, sg) for sg in (-1, 1)]; C = np.vstack([np.asarray(p[0], float).reshape(-1, 3) for p in q.parts['dress']]); d = np.minimum(np.minimum(PP.body(C), PP.armL(C)), PP.armR(C)); R['sleeve_skin'] = round(float((d < .0004).mean() * 100), 1)
if '-i' in sys.argv:                                                                    # closed bodies whose faces look inward
    from collections import Counter; bad_ = Counter()
    for C in KEEP:
        if len(C) < 4 or len(C) > 60000: continue
        q = np.round(C.reshape(-1, 3), 5); u, iv = np.unique(q, axis=0, return_inverse=True); f = iv.reshape(-1, 3); e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); es = np.sort(e, 1); _, c = np.unique(es, axis=0, return_counts=True); o = C.mean((0, 1)); vol = np.einsum('ij,ij->i', C[:, 0] - o, np.cross(C[:, 1] - o, C[:, 2] - o)).sum() / 6
        if (c == 2).mean() > .5 and vol < 0: bad_[' < '.join(CALL[id(C)][:3])] += 1
    for k_, n_ in bad_.most_common(40): print('inside out', n_, k_)
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])) if os.path.isabs(sys.argv[2]) else '.', exist_ok=True); json.dump(R, open(sys.argv[2], 'w'), indent=1); print(json.dumps(R)); [print(*x) for x in LIST if '-v' in sys.argv]
