import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadWorld } from './world.js';
import { Post } from './post.js';
import { ENV } from './light.js';
import { renderDepthPNG } from './depth_pass.js';
import { VIEWS } from './views.js';
const Q = new URLSearchParams(location.search), CAP = Q.has('cap');
const mobile = /iPhone|iPad|Android|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && innerWidth < 1100);
const LV = { low: 1, mid: 2, high: 3 }[Q.get('q')] || (mobile ? 1 : 3);
const q = { level: LV, msaa: LV > 1 ? 4 : 2, shadow: LV > 2 ? 4096 : 2048, aniso: LV > 1 ? 8 : 4, dpr: LV > 2 ? 2 : 1.5, refl: LV > 2 ? 1 : LV > 1 ? .7 : .5, trees: LV > 2 ? 1 : LV > 1 ? .8 : .55 };
const canvas = document.getElementById('view'), renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: CAP });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.info.autoReset = false;      // ACES and sRGB live in post.js
const cam = new THREE.PerspectiveCamera(46, 1, .5, 26000), ctl = new OrbitControls(cam, canvas); Object.assign(ctl, { enableDamping: true, dampingFactor: .06, minDistance: 2, maxDistance: 900, maxPolarAngle: Math.PI * .51 }); const post = new Post(renderer, q); let W, scale = 1;
function resize() { const w = CAP ? +(Q.get('w') || 1920) : innerWidth, h = CAP ? +(Q.get('h') || 1080) : innerHeight, d = CAP ? 1 : Math.min(devicePixelRatio, q.dpr) * scale; renderer.setPixelRatio(d); renderer.setSize(w, h); post.size(Math.floor(w * d), Math.floor(h * d)); W?.lake.size(Math.floor(w * d), Math.floor(h * d)); cam.aspect = w / h; cam.updateProjectionMatrix(); }
function frame() { cam.updateMatrixWorld(); W.forest.update(cam); W.shadows(); renderer.info.reset(); W.lake.render(renderer, W.scene, cam); post.render(W.scene, cam, ENV.uTime.value); }
const api = {
  THREE, get W() { return W; }, cam, renderer, post, ENV, VIEWS,
  shot(name, over = {}) { const v = { ...VIEWS[name], ...over }; ENV.uTime.value = v.t ?? 12; ENV.uLit.value = v.lit; if (W.dawnV !== v.dawn) W.setDawn(v.dawn); W.lake.clear(); cam.position.set(...v.pos); cam.fov = v.fov; cam.near = v.near ?? .5; cam.updateProjectionMatrix(); cam.lookAt(...v.at); cam.updateMatrixWorld(); W.aim(new THREE.Vector3(v.princess[0], 1, v.princess[1])); W.dirty.far = W.dirty.near = true; frame(); const i = renderer.info; return { calls: i.render.calls, tris: i.render.triangles }; },
  async depth(name, range) { this.shot(name); const { blob, range: rg } = await renderDepthPNG(renderer, W.scene, cam, { width: post.w, height: post.h, range, skip: o => o.userData.noDepth === true }); const b = new Uint8Array(await blob.arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return { png: btoa(s), range: rg }; },
};
(async () => { resize(); W = await loadWorld(renderer, 'assets/', q); resize(); window.__app = api; if (CAP) { window.ready = true; return; } cam.position.set(...VIEWS.hero.pos); ctl.target.set(...VIEWS.hero.at); const loop = () => { requestAnimationFrame(loop); ENV.uTime.value += .016; ctl.update(); frame(); }; loop(); })().catch(e => { console.error(e); });
