import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadWorld } from './world.js';
import { Post } from './post.js';
import { ENV } from './light.js';
import { FLOCK } from './birds.js';
import { Game } from './game.js';
import { UI } from './ui.js';
import { renderDepthPNG } from './depth_pass.js';
import { VIEWS } from './views.js';
const Q = new URLSearchParams(location.search), CAP = Q.has('cap');
const mobile = /iPhone|iPad|Android|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 1100);
const LV = { low: 1, mid: 2, high: 3 }[Q.get('q')] || (mobile ? 1 : 3);
const q = { level: LV, msaa: LV > 1 ? 4 : 2, shadow: LV > 2 ? 4096 : 2048, aniso: LV > 1 ? 8 : 4, dpr: LV > 2 ? 2 : 1.5, refl: LV > 2 ? 1 : LV > 1 ? .7 : .5, trees: LV > 2 ? 1 : LV > 1 ? .8 : .55 };
const canvas = document.getElementById('view'), renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAP });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.info.autoReset = false;      // ACES and sRGB live in post.js
const cam = new THREE.PerspectiveCamera(46, 1, .5, 26000), ctl = new OrbitControls(cam, canvas); Object.assign(ctl, { enableDamping: true, dampingFactor: .06, zoomSpeed: .8, rotateSpeed: .5, enablePan: false });
const ui = CAP ? { progress() {}, fail: e => console.error(e), state() {}, say() {}, bind() {} } : new UI(); if (CAP) document.querySelectorAll('#hud,#start').forEach(e => e.remove()); const post = new Post(renderer, q); let W, game, scale = 1;
function resize() { const w = CAP ? +(Q.get('w') || 1920) : innerWidth, h = CAP ? +(Q.get('h') || 1080) : innerHeight, d = CAP ? 1 : Math.min(devicePixelRatio, q.dpr) * scale; renderer.setPixelRatio(d); renderer.setSize(w, h); const a = Math.floor(w * d), b = Math.floor(h * d); post.size(a, b); W?.lake.size(a, b); cam.aspect = w / h; cam.updateProjectionMatrix(); }
addEventListener('resize', () => CAP || resize());
/** near plane follows how close the nearest thing can be: wide pictures keep their depth precision */
function nearPlane() { const p = cam.position, d = Math.min(p.distanceTo(W.her.g.position) - 1.2, Math.max(p.y - (W.ground(p.x, p.z)), .3), Math.hypot(Math.max(0, Math.abs(p.x - 45) - 4), p.y, Math.max(0, 584 - p.z)) , Math.max(0, Math.hypot(p.x - 60, p.z) - 135) + 1); const n = Math.min(1.5, Math.max(.1, d * .4)); if (Math.abs(n - cam.near) > cam.near * .15) { cam.near = n; cam.updateProjectionMatrix(); } }
function frame() { cam.updateMatrixWorld(); W.forest.update(cam); W.shadows(); renderer.info.reset(); W.lake.render(renderer, W.scene, cam); post.render(W.scene, cam, ENV.uTime.value); }
/** deterministic capture: identical state, clock and lens for every shot */
const api = {
  THREE, get W() { return W; }, get game() { return game; }, cam, renderer, post, ENV, VIEWS, FLOCK,
  shot(name, over = {}) {
    const v = { ...VIEWS[name], ...over }; ENV.uTime.value = v.t ?? 12; ENV.uLit.value = v.lit; FLOCK.value = v.birds ?? 1; if (W.dawnV !== v.dawn) W.setDawn(v.dawn); W.lake.clear(); const p = v.princess, y = p[3] ?? W.floor(p[0], p[1]);
    if (y < .1) for (let i = 0; i < 4; i++) W.lake.ring(p[0] - Math.sin(p[2]) * i * .9, p[1] - Math.cos(p[2]) * i * .9, .020 - i * .003, 1.15, .42, 2.4, 0, ENV.uTime.value - .5 - i * .75);
    W.her.lag.set(0, 0, 0); W.her.cloth(...(v.glide || [0, 0]), 9); W.her.set(p[0], p[1], p[2], v.raise ?? 0, ...(v.look || [0, 0]), y); W.her.u.uBlink.value = 0; W.her.u.uSmile.value = 1; W.aim(new THREE.Vector3(p[0], y, p[1])); W.dirty.far = W.dirty.near = true;
    cam.position.set(...v.pos); cam.fov = v.fov; cam.near = v.near ?? .5; cam.updateProjectionMatrix(); cam.lookAt(...v.at); frame(); const i = renderer.info; return { calls: i.render.calls, tris: i.render.triangles };
  },
  async depth(name, range) { this.shot(name); const { blob, range: rg } = await renderDepthPNG(renderer, W.scene, cam, { width: post.w, height: post.h, range, skip: o => o.userData.noDepth === true }); const b = new Uint8Array(await blob.arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return { png: btoa(s), range: rg }; },
};
let last = performance.now(), acc = 0, frames = 0, still = 0, fit = false;                  // fit: a new size waits for the next frame, because sizing the canvas empties it
function loop() {
  requestAnimationFrame(loop); const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); last = now; if (document.hidden || api.hold) return;
  if (fit) { resize(); fit = false; }
  ENV.uTime.value += dt; if (!game.fly) ctl.update(); game.update(dt); cam.lookAt(ctl.target); nearPlane(); frame();
  acc += dt; frames++; if (acc > 2.5) { const fps = frames / acc; acc = 0; frames = 0; if (fps < 32 && scale > .5) { scale = Math.max(.5, scale * .84); fit = true; still = 0; } else if (fps > 57 && scale < 1 && ++still > 4) { scale = Math.min(1, scale * 1.12); fit = true; still = 0; } window.__fps = fps; }
}
(async () => {
  resize(); W = await loadWorld(renderer, 'assets/', q, p => ui.progress(p)); game = new Game(W, cam, ctl, canvas, ui, CAP); resize(); window.__app = api;
  if (CAP) { window.ready = true; return; }
  game.view('lake', 0); ui.ready(() => game.begin()); loop();
})().catch(e => { console.error(e); ui.fail(e); });
