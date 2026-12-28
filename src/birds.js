import * as THREE from 'three';
import { patch } from './mat.js';
export const FLOCK = { value: 0 };
/** a flight of white birds that wakes with the bell and circles the great tower: real wings, moved in the vertex shader */
export function makeBirds(c, n = 22) {
  const P = [], S = [], T = [], I = [], B = [[0, 0, .34], [.055, .01, .12], [0, .06, .10], [-.055, .01, .12], [0, -.05, .08], [.05, 0, -.34], [-.05, 0, -.34]], F = [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1, 1, 5, 2, 2, 5, 6, 2, 6, 3, 3, 6, 4, 4, 6, 5, 4, 5, 1];
  const W = [[.04, .02, .17], [.34, .02, .16], [.66, .02, -.02], [.40, .02, -.08], [.04, .02, -.06]], G = [0, 1, 4, 1, 3, 4, 1, 2, 3]; const r = i => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5; return x - Math.floor(x); };
  for (let i = 0; i < n; i++) { const add = (V, f, m) => { const o = P.length / 3; for (const v of V) { P.push(v[0] * m, v[1], v[2]); S.push(r(i), r(i + 50), r(i + 90)); T.push(255, 250, 244, 255); } for (let k = 0; k < f.length; k += 3) I.push(o + f[k], o + f[k + (m > 0 ? 2 : 1)], o + f[k + (m > 0 ? 1 : 2)]); }; add(B, F, 1); add(W, G, 1); add(W, G, -1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aSeed', new THREE.Float32BufferAttribute(S, 3)); g.setAttribute('aTint', new THREE.Uint8BufferAttribute(T, 4, true)); g.setAttribute('aW', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3), 1)); g.setIndex(I); g.computeVertexNormals();
  const m = patch(new THREE.MeshStandardMaterial({ name: 'bird', color: new THREE.Color(.82, .80, .80), roughness: .8, side: THREE.DoubleSide }), { key: 'bird', uniforms: { uFlock: FLOCK }, vertPars: 'attribute vec3 aSeed; uniform float uFlock;',
    vert: /* glsl */`{ float s=aSeed.x*6.2832, t=uTime; float beat=t*(8.+3.*aSeed.y)+s*7.; float ax=abs(transformed.x); float gl=smoothstep(-.2,.6,sin(t*.7+s*3.)); transformed.y+=ax*sin(beat-ax*1.6)*.75*(1.-.75*gl)+ax*.16*gl; float k=smoothstep(0.,1.,clamp(uFlock*1.7-aSeed.z*.7,0.,1.)); float R=mix(2.,20.+26.*aSeed.y,k), dir=1.; float a=s*.55+t*(.20+.06*aSeed.z)*dir; float h=mix(-6.,10.*sin(s*2.)+7.*sin(t*.23+s),k);
      float c=cos(a), n=sin(a), bank=-.38; vec3 q=transformed*1.7*k; q.xy=mat2(cos(bank),sin(bank),-sin(bank),cos(bank))*q.xy; transformed=vec3(c*q.x-n*q.z+c*R,q.y+h,n*q.x+c*q.z+n*R)+vec3(${c.map(x => x.toFixed(2)).join(',')}); }` });
  const o = new THREE.Mesh(g, m); o.name = 'birds'; o.frustumCulled = false; return o;
}
