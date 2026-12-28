import * as THREE from 'three';
import L from './light.json';
/** One dawn, one source of light. Colours are written in OKLCH and mixed in OKLab, so the way from night to day never passes through grey. */
const lab = ([l, c, h]) => [l, c * Math.cos(h * Math.PI / 180), c * Math.sin(h * Math.PI / 180)];
export const labToRgb = ([L, a, b]) => { const l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3; return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s]; };
export const oklch = (l, c, h, g = 1) => { const r = labToRgb(lab([l, c, h])); return new THREE.Color(r[0] * g, r[1] * g, r[2] * g); };
const mix = (k, t) => { const A = L.night[k], B = L.day[k], p = lab(A), q = lab(B), e = p.map((x, i) => x + (q[i] - x) * t), g = A[3] + (B[3] - A[3]) * t; const r = labToRgb(e); return r.map(x => Math.max(0, x) * g); };
export const SUN = new THREE.Vector3(...L.sun).normalize(), SUN_TAN = SUN.y / Math.hypot(SUN.x, SUN.z);
const v = x => ({ value: x }), KEYS = ['zenith', 'midOpp', 'midSun', 'horOpp', 'horSun', 'belt', 'glow', 'cloudLit', 'cloudAmb'];
export const ENV = {
  uSun: v(SUN.clone()), uSunH: v(new THREE.Vector2(SUN.x, SUN.z).normalize()), uSunTan: v(SUN_TAN), uSunCol: v(new THREE.Vector3()), uMoon: v(new THREE.Vector3()), uSky: v(KEYS.map(() => new THREE.Vector3())), uFogShade: v(new THREE.Vector3()), uFogSun: v(new THREE.Vector3()), uHaze: v(new THREE.Vector3()),
  uSH: v(Array.from({ length: 9 }, () => new THREE.Vector3())), uTime: v(0), uLit: v(1), uLampK: v(1), uMirror: v(0), uDawn: v(1),
  tFogA: v(null), tFogL: v(null), tClouds: v(null), tFarM: v(null), tNearM: v(null), uFogD: v(new THREE.Vector4(.00125, .00098, .00102, .00034)), uFogH: v(new THREE.Vector4(8, 64, 78, 70)), uFogK: v(1), uHazeB: v(new THREE.Vector3(.000091, .000133, .000207)), uHerP: v(new THREE.Vector4(0, -99, 0, 0)),
};
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
/** the sky without clouds: same words as skyBase() in GLSL, needed here to integrate the ambient light */
function sky(d, S) {
  const h = ENV.uSunH.value, l = Math.hypot(d[0], d[2]) + 1e-6, az = (d[0] * h.x + d[2] * h.y) / l * .5 + .5, w = az ** 1.7, y = Math.max(d[1], 0), t = Math.sqrt(y), q = Math.exp(-(((d[1] - .13) / .10) ** 2)) * (1 - w), a = smooth(0, .46, t), b = smooth(.30, 1, t), g = Math.max(0, d[0] * SUN.x + d[1] * SUN.y + d[2] * SUN.z), gl = g ** 5 * .22 + g ** 28 * .55, cv = .30 * smooth(.0, .1, y);
  return [0, 1, 2].map(i => { const hr = S.horOpp[i] * (1 - w) + S.horSun[i] * w + S.belt[i] * q, m = S.midOpp[i] * (1 - w) + S.midSun[i] * w; let c = (hr * (1 - a) + m * a) * (1 - b) + S.zenith[i] * b + S.glow[i] * gl; return c * (1 - cv) + (S.cloudLit[i] * .45 + S.cloudAmb[i] * .8) * cv; });
}
export function setDawn(t) {
  const S = {}; for (const k of [...KEYS, 'sunCol', 'fogShade', 'fogSun', 'haze']) S[k] = mix(k, t);
  const up = smooth(.18, .85, t); ENV.uDawn.value = t; ENV.uSunTan.value = -.030 + (SUN_TAN + .030) * smooth(0, 1, t); ENV.uSunCol.value.set(...S.sunCol).multiplyScalar(up / Math.max(1e-3, 1));
  KEYS.forEach((k, i) => ENV.uSky.value[i].set(...S[k])); ENV.uFogShade.value.set(...S.fogShade); ENV.uFogSun.value.set(...S.fogSun); ENV.uHaze.value.set(...S.haze);
  // order-2 harmonics of sky above, lake and wooded shore below
  const N = 640, sh = Array.from({ length: 9 }, () => [0, 0, 0]);
  for (let i = 0; i < N; i++) { const y = 1 - 2 * (i + .5) / N, r = Math.sqrt(1 - y * y), p = i * 2.399963, d = [Math.cos(p) * r, y, Math.sin(p) * r]; let c = sky([d[0], Math.abs(y), d[2]], S); if (y < 0) c = c.map((x, j) => x * .58 + S.sunCol[j] * up * .024); const B = [.282095, .488603 * d[1], .488603 * d[2], .488603 * d[0], 1.092548 * d[0] * d[1], 1.092548 * d[1] * d[2], .315392 * (3 * d[2] * d[2] - 1), 1.092548 * d[0] * d[2], .546274 * (d[0] * d[0] - d[1] * d[1])]; for (let k = 0; k < 9; k++) for (let j = 0; j < 3; j++) sh[k][j] += c[j] * B[k] * 4 * Math.PI / N; }
  { const m = 1.5 * (1 - smooth(0, .55, t)); ENV.uMoon.value.set(.50 * m, .60 * m, 1. * m); }
  const nk = 1 - .22 * (1 - smooth(0, .6, t)); sh.forEach((c, k) => ENV.uSH.value[k].set(...c.map((x, j) => x * nk * (1 + (1 - t) * [.02, .02, .08][j])))); return S;          // before sunrise the sky is the lamp and everything under it is darker than the lamp
}
