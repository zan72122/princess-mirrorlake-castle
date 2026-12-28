import * as THREE from 'three';
import { inflate, buildGeometry } from './loader.js';
import { ENV, SUN, setDawn } from './light.js';
import { SKY, CLOUDS, AIR, NOISE } from './air.js';
import { makeMaterials, FOGQ } from './mat.js';
import { landMaterial } from './land.js';
import { Lake } from './water.js';
import { Forest, treeMaterials } from './trees.js';
import { Princess } from './princess.js';
import { makeBirds } from './birds.js';
const SETS = ['ashlar', 'trim', 'slate', 'oak', 'gold', 'paving', 'marble', 'bark', 'terracotta', 'rock', 'plank', 'fabric', 'hair', 'dress'];
export async function loadWorld(renderer, base, q, progress = () => {}) {
  const v = globalThis.__V || ''; let done = 0, total = SETS.length * 3 + 16; const tick = () => progress(Math.min(1, ++done / total)); const tl = new THREE.ImageBitmapLoader(); tl.setOptions({ imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const tx = async (url, o = {}) => { const ld = o.shrink ? Object.assign(new THREE.ImageBitmapLoader(), {}).setOptions({ imageOrientation: 'none', premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: o.shrink, resizeHeight: o.shrink / 4, resizeQuality: 'medium' }) : tl, im = await ld.loadAsync(base + url + v), t = new THREE.Texture(im); t.flipY = false; t.generateMipmaps = o.mip !== false; t.minFilter = o.mip === false ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; t.anisotropy = o.an ?? 1; t.wrapS = t.wrapT = o.clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; if (o.srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; tick(); return t; };
  const tex = {}, land = {}; const get = async (u, b) => { const r = await fetch(base + u + v); if (!r.ok) throw new Error(u + ' ' + r.status); const x = await r[b](); tick(); return x; };
  const jobs = SETS.flatMap(n => ['c', 'n', 'r'].map(async k => { tex[`${n}_${k}`] = await tx(`tex/${n}_${k}.webp`, { srgb: k === 'c', an: q.aniso }); }));
  jobs.push(...[['far_n', { an: 4 }], ['near_n', { an: 4 }], ['far_m', {}], ['near_m', {}], ['depth', {}], ['shade', { an: 4 }]].map(async ([n, o]) => { land[n] = await tx(`land/${n}.webp`, { clamp: true, ...o }); }), ...[['tFogA', 'land/fog_a.png'], ['tFogL', 'land/fog_l.png']].map(async ([k, u]) => { ENV[k].value = await tx(u, { clamp: true, mip: false }); }), (async () => { const t = ENV.tClouds.value = await tx('clouds.webp', { an: 4, shrink: q.level < 2 || renderer.capabilities.maxTextureSize < 6144 ? 3072 : 0 }); t.wrapT = THREE.ClampToEdgeWrapping; })());
  let meta, buf, trees, gnd; jobs.push((async () => { meta = await get('world.json', 'json'); })(), (async () => { buf = await inflate(await get('world.mz', 'arrayBuffer')); })(), (async () => { trees = await get('trees.bin', 'arrayBuffer'); })(), (async () => { gnd = new Uint16Array(await get('ground.bin', 'arrayBuffer')); })()); await Promise.all(jobs); ENV.tFarM.value = land.far_m; ENV.tNearM.value = land.near_m;
  const scene = new THREE.Scene(), M = makeMaterials(tex), LM = landMaterial(tex, land), protos = {}, princess = { body: {}, arm: {} }; let lakeGeo; const still = new THREE.Group(), cast = ['curtain', 'room', 'flame', 'lampglass', 'wglass', 'stained'];
  for (const e of meta.meshes) {
    const g = buildGeometry(e, buf, q.level < 3), [a, b] = e.g.split(':'); if (a === 'static') { const m = new THREE.Mesh(g, M[e.m] || M.trim); if (!M[e.m]) console.warn('no material', e.m); m.name = e.m + ':' + b; m.castShadow = !cast.includes(e.m); m.receiveShadow = true; if (['wglass', 'lampglass'].includes(e.m)) { m.renderOrder = 6; m.userData.noDepth = true; } if (b === 'p') m.userData.pier = true; still.add(m); }
    else if (a === 'proto') (protos[b] ??= {})[e.m] = g; else if (a === 'land') { const m = new THREE.Mesh(g, LM); m.name = 'land' + b; m.receiveShadow = false; scene.add(m); } else if (a === 'water') lakeGeo = g; else if (a === 'princess') princess[b][e.m] = g;
  }
  scene.add(still); const lake = new Lake(lakeGeo, land.depth, q); scene.add(lake.mesh, lake.bed); const forest = new Forest(trees, meta.trees, protos, treeMaterials(tex, q), q); scene.add(forest.group);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ name: 'sky', side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: { ...ENV, uEnv: { value: 0 } }, vertexShader: 'varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*vec4(mat3(viewMatrix)*position,1.); gl_Position=p.xyww; }',
    fragmentShader: `varying vec3 vD; uniform float uEnv,uMirror; ${NOISE}${SKY}${CLOUDS}${AIR(...FOGQ.frag)} void main(){ vec3 d=normalize(vD); vec3 e=vec3(d.x,abs(d.y),d.z); vec3 c=skyFull(uEnv>.5?normalize(e):normalize(vec3(d.x,max(d.y,.0),d.z)),(1.-uEnv)*(1.-uMirror)); if(uEnv>.5){ if(d.y<0.) c*=.45; } else { vec3 T,I; aerial(cameraPosition,cameraPosition+d*15000.,T,I); vec3 hz=c; c=mix(hz,c*T+I,smoothstep(-.02,.0,d.y)*(1.-smoothstep(.0,.30,d.y))); } gl_FragColor=vec4(c,1.); }` }));
  sky.frustumCulled = false; sky.renderOrder = -10; sky.userData.noDepth = true; scene.add(sky);
  // environment for reflections off gold, glass and wet stone
  const pm = new THREE.PMREMGenerator(renderer), es = new THREE.Scene(), em = sky.clone(); em.material = sky.material.clone(); for (const k in ENV) em.material.uniforms[k] = ENV[k]; em.material.uniforms.uEnv = { value: 1 }; es.add(em); let envRT = null;
  const her = new Princess(meta, princess, tex); scene.add(her.g); lake.her = her.g.position;
  scene.add(makeBirds([meta.great[0], 62, meta.great[2]]));
  const W = { scene, her, depthImage: land.depth.image, still, lake, forest, M, meta, princess, tex, protos, dawnV: -1, shadow: true };
  W.setDawn = (t, env = true) => { setDawn(t); sun.color.setRGB(ENV.uSunCol.value.x, ENV.uSunCol.value.y, ENV.uSunCol.value.z); near.color.copy(sun.color); if (env) { const o = envRT; envRT = pm.fromScene(es, 0, .1, 100, { size: 256 }); scene.environment = envRT.texture; o?.dispose(); } W.dawnV = t; };
  /** where her feet are: lake, water stairs, terrace, pier deck */
  W.floor = (x, z) => x > 43.4 && x < 46.6 && z > 586 && z < 654 || Math.abs(x - 45) < 3.2 && z > 585.8 && z < 592.2 ? 1.15 : x > -1.8 && x < 7.8 && z > 33 && z < 40 ? Math.max(.015, Math.min(2.6, 2.6 - .4824 * (z - 33.46))) : z <= 33 && z > 8 && x > -16 && x < 22 ? 2.6 : .015;
  W.ground = (x, z) => { const n = 384; if ( Math.abs(x) > 1490 || Math.abs(z) > 1490) return 0; return gnd[Math.floor((z + 1500) / 3000 * n) * n + Math.floor((x + 1500) / 3000 * n)] / 100; };
  const mk = (w, h, d, size, bias, nb) => { const l = new THREE.DirectionalLight(0xffffff, Math.PI); l.castShadow = true; Object.assign(l.shadow.camera, { left: -w / 2, right: w / 2, top: h / 2, bottom: -h / 2, near: .5, far: d }); l.shadow.mapSize.set(size, size); l.shadow.bias = bias; l.shadow.normalBias = nb; l.shadow.radius = 1.2; l.shadow.autoUpdate = false; scene.add(l, l.target); return l; };
  const sun = W.sun = mk(128, 88, 300, q.shadow, -.0004, .04), near = W.near = mk(34, 34, 90, q.shadow / 2, -.0004, .02); sun.target.position.set(4, 30, 0); sun.position.copy(SUN).multiplyScalar(120).add(sun.target.position); near.intensity = Math.PI;
  W.aim = p => { near.target.position.set(p.x, p.y + 3, p.z); near.position.copy(SUN).multiplyScalar(45).add(near.target.position); near.target.updateMatrixWorld(); };
  W.aim(new THREE.Vector3(45, 1, 590)); renderer.shadowMap.autoUpdate = false; W.dirty = { far: true, near: true };
  const walls = still.children.filter(m => m.castShadow && !m.userData.pier); W.shadows = () => { const only = !W.dirty.far; if (walls[0].castShadow === only) walls.forEach(m => { m.castShadow = !only; }); if (only && !W.dirty.near) return;                        // the castle is cast once into the still map; the small one is for her and the pier
    sun.shadow.needsUpdate = W.dirty.far; near.shadow.needsUpdate = W.dirty.near; renderer.shadowMap.needsUpdate = true; W.dirty.far = W.dirty.near = false; };
  W.setDawn(1); return W;
}
