import * as THREE from 'three';
import { ENV } from './light.js';
import { Sound } from './sound.js';
import { FLOCK } from './birds.js';
import { VIEWS } from './views.js';
const TAU = Math.PI * 2, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), ease = t => t * t * t * (t * (t * 6 - 15) + 10), wrap = a => ((a + Math.PI) % TAU + TAU) % TAU - Math.PI;
const TER = [[-19, 13], [-19, 24], [-13, 30], [-3.5, 33], [9.5, 33], [19, 30], [25, 24], [25, 13]];
/** where she can glide: the lake where it is deep enough, the water stair, the terrace. A* on a 4 m grid, then string pulling */
class Nav {
  constructor(depth, lanterns) {
    const c = document.createElement('canvas'), n = this.dn = depth.width; c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(depth, 0, 0); this.d = g.getImageData(0, 0, n, n).data; this.s = 4; this.h = 800; this.n = 401;
    this.ob = [...lanterns.map(([x, z]) => [x, z, 1.5]), [53, 606, 4]]; this.ok = new Uint8Array(this.n * this.n); for (let j = 0; j < this.n; j++) for (let i = 0; i < this.n; i++) this.ok[j * this.n + i] = this.free(i * 4 - 800, j * 4 - 800, .5) ? 1 : 0;
  }
  depth(x, z) { const f = v => clamp(Math.floor((v + 1500) / 3000 * this.dn), 0, this.dn - 1), b = this.d[(f(z) * this.dn + f(x)) * 4] / 255; return b * b * 16; }
  terrace(x, z, m) { let ins = true; for (let i = 0; i < TER.length; i++) { const [ax, az] = TER[i], [bx, bz] = TER[(i + 1) % TER.length], l = Math.hypot(bx - ax, bz - az), s = ((bx - ax) * (z - az) - (bz - az) * (x - ax)) / l; if (-s < m) { ins = false; break; } } return ins; }
  free(x, z, m = 0) {
    if (Math.abs(x) > 795 || Math.abs(z) > 795) return false; const B = .75 + m;
    if (x > -1.8 + B * .7 && x < 7.8 - B * .7 && z > 31 && z <= 41) return true; if (this.terrace(x, z, B)) return Math.hypot(x + 16.6, z - 17.6) > 3.5 + B * .6 && Math.hypot(x - 20.0, z - 17.4) > 3.4 + B * .6; if (x > -23 - m && x < 29 + m && z > 6 && z < 41 && !(z > 41)) return false;
    if (this.depth(x, z) < .30 + m * .4) return false; if (z > 584.9 - m && z < 660 && x > 41 - m && x < 49 + m) return false;                                   // pier
    if (x > 40 && x < 200 && Math.abs(z + 23 + (x - 115) * .1) < 9 + m) return Math.abs(((x - 48) % 16.9 + 16.9) % 16.9 - 8.45) < 4.6;                                                            // under the arches, not through the piers
    for (const [a, b, r] of this.ob) if (Math.hypot(x - a, z - b) < r + m * .5) return false; return true;
  }
  nearest(x, z) { const n = this.n, ci = clamp(Math.round((x + 800) / 4), 0, n - 1), cj = clamp(Math.round((z + 800) / 4), 0, n - 1); for (let R = 0; R < 200; R++) { let b = null, bd = 1e9; for (let j = cj - R; j <= cj + R; j++) for (let i = ci - R; i <= ci + R; i++) { if (Math.max(Math.abs(i - ci), Math.abs(j - cj)) !== R || i < 0 || j < 0 || i >= n || j >= n || !this.ok[j * n + i]) continue; const d = (i * 4 - 800 - x) ** 2 + (j * 4 - 800 - z) ** 2; if (d < bd) { bd = d; b = [i, j]; } } if (b) return b; } return null; }
  clear(x0, z0, x1, z1) { const l = Math.hypot(x1 - x0, z1 - z0), k = Math.ceil(l / 1.2); for (let i = 1; i < k; i++) if (!this.free(x0 + (x1 - x0) * i / k, z0 + (z1 - z0) * i / k, .25)) return false; return true; }
  path(x0, z0, x1, z1) {
    const free = this.free(x1, z1, .1); if (free && this.clear(x0, z0, x1, z1)) return [[x1, z1]]; const n = this.n, S = this.nearest(x0, z0), E = this.nearest(x1, z1); if (!S || !E) return []; const id = c => c[1] * n + c[0], g = new Float32Array(n * n).fill(1e9), from = new Int32Array(n * n).fill(-1), H = [];
    const push = (k, f) => { let i = H.push([k, f]) - 1; while (i) { const p = (i - 1) >> 1; if (H[p][1] <= H[i][1]) break; [H[p], H[i]] = [H[i], H[p]]; i = p; } }, pop = () => { const t = H[0], l = H.pop(); if (H.length) { H[0] = l; let i = 0; for (;;) { let c = i * 2 + 1; if (c >= H.length) break; if (c + 1 < H.length && H[c + 1][1] < H[c][1]) c++; if (H[i][1] <= H[c][1]) break; [H[c], H[i]] = [H[i], H[c]]; i = c; } } return t; };
    g[id(S)] = 0; push(id(S), 0); const e = id(E); while (H.length) { const [k] = pop(); if (k === e) break; const i = k % n, j = (k / n) | 0; for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= n || b >= n) continue; const q = b * n + a; if (!this.ok[q]) continue; const c = g[k] + Math.hypot(di, dj); if (c < g[q]) { g[q] = c; from[q] = k; push(q, c + Math.hypot(a - E[0], b - E[1])); } } }
    if (from[e] < 0 && e !== id(S)) return []; const P = []; for (let k = e; k >= 0; k = from[k]) P.push([(k % n) * 4 - 800, ((k / n) | 0) * 4 - 800]); P.reverse(); if (free) P.push([x1, z1]); const out = []; let [cx, cz] = [x0, z0], a = -1; while (a < P.length - 1) { let b = Math.min(P.length - 1, a + 90); while (b > a + 1 && !this.clear(cx, cz, ...P[b])) b--; out.push(P[b]); [cx, cz] = P[b]; a = b; } return out;
  }
}
const CAMS = { lake: { pos: VIEWS.hero.pos, at: VIEWS.hero.at, fov: 46, min: 60, max: 900 }, castle: { pos: [-62, 15, 128], at: [2, 24, 0], fov: 42, min: 30, max: 420 }, her: { fov: 44, min: 2.2, max: 60 } };
export class Game {
  constructor(W, cam, ctl, el, ui, cap) {
    Object.assign(this, { W, cam, ctl, el, ui, cap }); this.L = W.meta.lanterns; this.on = this.L.map(() => false); this.lit = 0; this.dawn = 0; this.dawnT = 0; this.pos = new THREE.Vector2(36.5, 581); this.vel = new THREE.Vector2(); this.yaw = .25; this.raise = 0; this.raiseT = 0; this.path = []; this.keys = new Set(); this.mode = 'lake'; this.fly = null; this.auto = false; this.time = 0; this.want = null; this.trail = 0; this.drag = 9; this.envT = 0; this.y = 0; this.look = [0, 0]; this.sound = new Sound(); this.wait = 0; this.fin = 0; this.farDone = true;
    this.nav = new Nav(W.depthImage, this.L); if (!cap) { this.bind(); this.W.setDawn(0); ENV.uLit.value = 0; FLOCK.value = 0; this.place(0); }
  }
  // ---------------------------------------------------------------- input
  bind() {
    const ray = new THREE.Raycaster(), p = new THREE.Vector2(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), hit = new THREE.Vector3(); let d = null, held = 0;
    this.el.addEventListener('pointerdown', e => { held++; d = held === 1 ? { x: e.clientX, y: e.clientY, t: performance.now() } : null; this.drag = 0; if (this.fly && this.fly.t > .2) this.fly = null; });
    const up = () => { held = Math.max(0, held - 1); }; addEventListener('pointercancel', up); this.el.addEventListener('wheel', () => { this.drag = 0; if (this.fly && this.fly.t > .2) this.fly = null; }, { passive: true });
    this.el.addEventListener('pointerup', e => {
      up(); if (!d || Math.hypot(e.clientX - d.x, e.clientY - d.y) > 9 || performance.now() - d.t > 500) return; p.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(p, this.cam); let best = -1, bd = 1e9;
      this.L.forEach(([x, z], i) => { const v = new THREE.Vector3(x, .5, z), k = ray.ray.distanceToPoint(v) / Math.max(1, this.cam.position.distanceTo(v) * .035); if (k < 1 && k < bd) { bd = k; best = i; } }); if (best >= 0) { this.auto = false; this.toLantern(best); return; }
      if (ray.ray.intersectPlane(plane, hit) && hit.length() < 900) { this.auto = false; this.want = null; this.go(hit.x, hit.z); this.W.lake.ring(hit.x, hit.z, .05, 1.1, .45, 1.6, .5); } });
    const map = { ArrowUp: 'f', KeyW: 'f', ArrowDown: 'b', KeyS: 'b', ArrowLeft: 'l', KeyA: 'l', ArrowRight: 'r', KeyD: 'r' };
    addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey) return; if (map[e.code]) { this.keys.add(map[e.code]); this.path = []; this.want = null; this.auto = false; if (this.mode !== 'her') this.view('her'); e.preventDefault(); } else if (e.code === 'Digit1') this.view('lake'); else if (e.code === 'Digit2') this.view('castle'); else if (e.code === 'Digit3') this.view('her'); else if (e.code === 'KeyR') this.reset(); });
    addEventListener('keyup', e => this.keys.delete(map[e.code])); addEventListener('blur', () => this.keys.clear());
    this.ui.bind({ view: m => this.view(m), auto: () => this.tour(), reset: () => this.reset(), sound: on => this.sound.enable(on) });
  }
  state() { this.ui.state(this.on, this.mode, this.auto); }
  begin() { this.sound.start(); this.view('her', 4.5); this.state(); }
  go(x, z) { const P = this.nav.path(this.pos.x, this.pos.y, x, z); this.path = P; return P.length > 0; }
  toLantern(i) { const [x, z] = this.L[i], dx = this.pos.x - x, dz = this.pos.y - z, l = Math.hypot(dx, dz) || 1; this.want = i; this.go(x + dx / l * 2.1, z + dz / l * 2.1); }
  view(m, dur = 3.2) {
    this.mode = m; this.state(); const c = CAMS[m], to = new THREE.Vector3(), at = new THREE.Vector3(), tall = innerWidth < innerHeight;
    if (m === 'her') { at.set(this.pos.x, this.y + 1.05, this.pos.y); const nx = this.next(), a = nx && this.on.some(Boolean) ? Math.atan2(nx[0] - this.pos.x, nx[1] - this.pos.y) : Math.atan2(-this.pos.x, -this.pos.y); const near = s => { const q = a + Math.PI + s * .42, u = at.x + Math.sin(q) * 7, w = at.z + Math.cos(q) * 7; return u > 37 && u < 53 && w > 582; }, b = a + Math.PI + (near(1) && !near(-1) ? -.42 : .42); to.set(at.x + Math.sin(b) * 7, this.y + 2.5, at.z + Math.cos(b) * 7); } else { to.set(...c.pos); at.set(...c.at); if (tall && m === 'castle') to.sub(at).multiplyScalar(1.7).add(at); if (tall && m === 'lake') at.set(-10, 38, 0); }
    this.ctl.minDistance = c.min; this.ctl.maxDistance = c.max; this.ctl.maxPolarAngle = m === 'her' ? 1.545 : m === 'castle' ? 1.60 : 1.63; this.drag = 9;
    if (!dur) { this.cam.position.copy(to); this.ctl.target.copy(at); this.cam.fov = c.fov; this.cam.updateProjectionMatrix(); this.fly = null; } else this.fly = { t: 0, dur, p0: this.cam.position.clone(), a0: this.ctl.target.clone(), p1: to, a1: at, f0: this.cam.fov, f1: c.fov };
  }
  next() { let b = null, bd = 1e9; this.L.forEach((l, i) => { if (this.on[i]) return; const d = Math.hypot(l[0] - this.pos.x, l[1] - this.pos.y); if (d < bd) { bd = d; b = l; } }); return b; }
  tour() { this.auto = !this.auto; if (this.auto) { if (this.on.every(Boolean)) this.reset(); if (this.mode !== 'her') this.view('her'); this.wait = .4; } else this.path = []; this.state(); }
  reset() { this.on.fill(false); this.dawnT = 0; this.fin = 0; this.want = null; this.path = []; this.pos.set(36.5, 581); this.vel.set(0, 0); this.yaw = .25; this.W.lake.clear(); this.state(); if (this.mode === 'her') this.view('her', 2.4); this.ui.say('夜明け前に戻りました'); }
  light(i) {
    if (this.on[i]) return; this.on[i] = true; const n = this.on.filter(Boolean).length, [x, z] = this.L[i]; this.raiseT = 1.8; this.sound.chime(n); this.state(); this.W.lake.ring(x, z, .045, 21, 2.6, 7, 1); this.W.lake.ring(x, z, .03, 2.2, .7, 2.6, .6);
    if (n === 7) { this.fin = 5.2; this.ui.say('七つの灯りがそろいました'); } else { this.dawnT = n * .045; this.ui.say(`灯籠がともりました　あと${7 - n}つ`); }
  }
  sunrise() { this.dawnT = 1; this.sound.finale(); this.ui.say('鐘が鳴り、湖に朝が来ました', 6); if (this.auto) { this.auto = false; this.view('castle', 6); this.go(3, 60); } this.state(); }
  // ---------------------------------------------------------------- frame
  update(dt) {
    this.time += dt; const N = this.nav, top = 10.5; let tx = 0, tz = 0; if (this.fin > 0 && (this.fin -= dt) <= 0) this.sunrise();
    if (this.auto && !this.path.length && this.vel.length() < .6 && (this.wait -= dt) < 0) { const l = this.next(); if (l) this.toLantern(this.L.indexOf(l)); this.wait = 1.1; }
    if (this.keys.size) { const f = new THREE.Vector3(); this.cam.getWorldDirection(f); f.y = 0; f.normalize(); const k = this.keys, a = (k.has('f') ? 1 : 0) - (k.has('b') ? 1 : 0), b = (k.has('r') ? 1 : 0) - (k.has('l') ? 1 : 0); tx = f.x * a - f.z * b; tz = f.z * a + f.x * b; const l = Math.hypot(tx, tz) || 1, s = this.y > .2 ? 3 : 8; tx *= s / l; tz *= s / l; }
    else if (this.path.length) { const [x, z] = this.path[0], dx = x - this.pos.x, dz = z - this.pos.y, d = Math.hypot(dx, dz), last = this.path.length === 1; if (d < (last ? .12 : .35) || !last && d < 2.2 && N.clear(this.pos.x, this.pos.y, ...this.path[1])) { this.path.shift(); this.slow = 0; } else { const s = Math.min(this.y > .2 ? 3 : top, last ? d * .95 + .25 : top); tx = dx / d * s; tz = dz / d * s; } }
    const kk = 1 - Math.exp(-dt * (tx || tz ? 1.7 : 1.5)); this.vel.x += (tx - this.vel.x) * kk; this.vel.y += (tz - this.vel.y) * kk; const sp = this.vel.length(), ox = this.pos.x, oz = this.pos.y;
    if (sp > .01) { const nx = ox + this.vel.x * dt, nz = oz + this.vel.y * dt; if (N.free(nx, nz) || !N.free(ox, oz)) this.pos.set(nx, nz); else { let ok = false; const g = this.side ||= 1; for (const a of [.35 * g, .7 * g, -.35 * g, 1.05 * g, -.7 * g, 1.4 * g, -1.05 * g, 1.65 * g, -1.4 * g, 1.9 * g, -1.65 * g]) { const c = Math.cos(a), s = Math.sin(a), e = this.path.length ? Math.max(Math.abs(c), Math.min(1, 1.6 / sp)) : Math.abs(c); const qx = ox + (this.vel.x * c - this.vel.y * s) * e * dt, qz = oz + (this.vel.x * s + this.vel.y * c) * e * dt;          // round an obstacle she keeps to the side she started on, and keeps walking pace
        if (N.free(qx, qz)) { this.pos.set(qx, qz); this.vel.set((qx - ox) / dt, (qz - oz) / dt); this.side = Math.sign(a); ok = true; break; } } if (!ok) this.vel.multiplyScalar(.2); } }
    if (this.path.length) { this.slow = Math.hypot(this.pos.x - ox, this.pos.y - oz) < .35 * dt ? (this.slow || 0) + dt : 0; if (this.slow > 1.2) { this.slow = 0; this.side = -this.side || -1; const e = this.path[this.path.length - 1]; this.path = N.path(this.pos.x, this.pos.y, e[0], e[1]); } }
    const facing = sp > .5 ? Math.atan2(this.vel.x, this.vel.y) : this.mode === 'her' && sp < .15 && !this.path.length ? Math.atan2(this.cam.position.x - this.pos.x, this.cam.position.z - this.pos.y) + .22 : this.yaw; this.yaw += wrap(facing - this.yaw) * (1 - Math.exp(-dt * (sp > .5 ? 3.2 : .9)));
    const gy = this.W.floor(this.pos.x, this.pos.y); this.y = damp(this.y, gy, 9, dt); this.L.forEach(([x, z], i) => { if (!this.on[i] && Math.hypot(this.pos.x - x, this.pos.y - z) < 3.4) this.light(i); });
    this.raiseT = Math.max(0, this.raiseT - dt); this.raise = damp(this.raise, this.raiseT > 0 ? 1 : 0, 3.5, dt); this.sound.move(clamp(sp / 9, 0, 1) * (gy < .1 ? 1 : .2));
    if (gy < .1 && (this.trail -= dt * (sp + .25)) < 0) { this.trail = sp > 1 ? 1.5 : .55; this.W.lake.ring(this.pos.x, this.pos.y, .012 + .0032 * sp, 1.15, .42, sp > 1 ? 2.0 : 1.5); }
    // light: windows follow the lantern, morning follows the bell
    const n = this.on.filter(Boolean).length; const T = n / 7; this.lit = this.lit < T ? Math.min(T, this.lit + dt / 7 / 4.6) : damp(this.lit, T, 2.5, dt); if (this.lit < .001) this.lit = 0; ENV.uLit.value = this.lit; const od = this.dawn; this.dawn = this.dawnT > this.dawn ? Math.min(this.dawnT, this.dawn + dt / 15) : Math.max(this.dawnT, this.dawn - dt / 3.5); FLOCK.value = damp(FLOCK.value, this.dawn > .55 ? 1 : 0, .5, dt);
    if (od !== this.dawn || this.W.dawnV !== ease(this.dawn)) { this.envT -= dt; const end = this.dawn === this.dawnT; if (this.envT < 0 || end) { this.W.setDawn(ease(this.dawn)); this.envT = .22; } else this.W.setDawn(ease(this.dawn), false); }
    this.place(dt); this.camera(dt, this.pos.x - ox, this.pos.y - oz);
  }
  place(dt) {
    const H = this.W.her, g = Math.atan2(this.cam.position.x - this.pos.x, this.cam.position.z - this.pos.y), sp = this.vel.length(); const l = clamp(wrap(g - this.yaw), -.62, .62) * (Math.abs(wrap(g - this.yaw)) < 1.7 ? .8 : 0); this.look[0] = damp(this.look[0], l, 2.2, dt); const lean = clamp(sp / 10, 0, 1);
    H.set(this.pos.x, this.pos.y, this.yaw, this.raise, this.look[0], .02 + .04 * lean, this.y + (this.y < .1 ? Math.sin(this.time * 1.3) * .012 : 0)); H.cloth(this.vel.x * .32, this.vel.y * .32, dt || 9); H.face(this.time, this.raise > .3 || this.dawn > .6 ? 1 : .45, dt); H.g.rotation.x = lean * .055; H.g.updateMatrixWorld(true);
    const p = H.g.position; if (!this.aimed || this.aimed.distanceTo(p) > .02 || this.raise > .01) { this.aimed = p.clone(); this.W.aim(p); this.W.dirty.near = true; }
  }
  camera(dt, dx, dz) {
    this.drag += dt; if (this.fly) { const f = this.fly; f.t += dt; const k = ease(clamp(f.t / f.dur, 0, 1)); if (this.mode === 'her') { f.p1.x += dx; f.p1.z += dz; f.a1.x += dx; f.a1.z += dz; } this.cam.position.lerpVectors(f.p0, f.p1, k); this.cam.position.y += Math.sin(k * Math.PI) * Math.min(26, f.p0.distanceTo(f.p1) * .06); this.ctl.target.lerpVectors(f.a0, f.a1, k); this.cam.fov = f.f0 + (f.f1 - f.f0) * k; this.cam.updateProjectionMatrix(); if (f.t >= f.dur) this.fly = null; }
    else if (this.mode === 'her') { const c = this.cam.position, t = this.ctl.target; c.x += dx; c.z += dz; t.x += dx; t.z += dz; const y = this.y + 1.05, dy = damp(t.y, y, 4, dt) - t.y; t.y += dy; c.y += dy; t.x = damp(t.x, this.pos.x, 3, dt); t.z = damp(t.z, this.pos.y, 3, dt);
      if (this.vel.length() > 2.5 && this.drag > 2.2) { const r = Math.hypot(c.x - t.x, c.z - t.z), a = Math.atan2(c.x - t.x, c.z - t.z), b = Math.atan2(-this.vel.x, -this.vel.y) + .34, na = a + wrap(b - a) * (1 - Math.exp(-dt * .55)); c.x = t.x + Math.sin(na) * r; c.z = t.z + Math.cos(na) * r; } }
    const c = this.cam.position; let f = .35; if (Math.hypot(c.x, c.z) > 200) { const g = this.W.ground?.(c.x, c.z) ?? 0; f = Math.max(f, g + 1.2); } if (c.y < f) c.y = f;
  }
}
