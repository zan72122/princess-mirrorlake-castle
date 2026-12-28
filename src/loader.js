import * as THREE from 'three';
import { MeshoptDecoder as D } from 'meshoptimizer/meshopt_decoder.module.js';
export const inflate = async b => { await D.ready; return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
const T = { uint16: Uint16Array, int16: Int16Array, int8: Int8Array, uint8: Uint8Array, uint32: Uint32Array, float32: Float32Array };
/** Rebuilds quantised buffers into BufferGeometries. Position w carries the free scalar aW. */
export function buildGeometry(e, buf, light = false) {
  const g = new THREE.BufferGeometry();
  const arr = k => { const a = e.a[k], o = new Uint8Array(a.count * a.st), s = new Uint8Array(buf, a.off, a.len); if (k === 'idx' || k === 'lo') D.decodeIndexBuffer(o, a.count, 4, s); else D.decodeVertexBuffer(o, a.count, a.st, s); return new T[a.t](o.buffer); };
  if (!e.a.nrm) { g.setAttribute('position', new THREE.BufferAttribute(arr('pos'), 3)); g.setIndex(new THREE.BufferAttribute(arr(light && e.a.lo ? 'lo' : 'idx'), 1)); g.computeBoundingSphere(); return g; }
  const q = arr('pos'), n = e.nv, P = new Float32Array(n * 3), W = new Uint8Array(n), s = e.s / 65535;
  for (let i = 0; i < n; i++) { P[i*3] = e.o[0] + q[i*4]*s; P[i*3+1] = e.o[1] + q[i*4+1]*s; P[i*3+2] = e.o[2] + q[i*4+2]*s; W[i] = Math.round(q[i*4+3] / 257); }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(arr('nrm'), 4, true));
  const u = arr('uv'), U = new Float32Array(n * 2), us = e.us / 65535;
  for (let i = 0; i < n; i++) { U[i*2] = e.uo[0] + u[i*2]*us; U[i*2+1] = e.uo[1] + u[i*2+1]*us; }
  g.setAttribute('uv', new THREE.BufferAttribute(U, 2));
  g.setAttribute('aTint', new THREE.BufferAttribute(arr('col'), 4, true));
  g.setAttribute('aW', new THREE.BufferAttribute(W, 1, true));
  for (const k of ['bk0', 'bk1', 'bk2', 'bk3']) if (e.a[k]) g.setAttribute(k, new THREE.BufferAttribute(arr(k), 4, true));
  g.setIndex(new THREE.BufferAttribute(arr(light && e.a.lo ? 'lo' : 'idx'), 1));
  g.computeBoundingSphere(); g.computeBoundingBox();
  return g;
}
