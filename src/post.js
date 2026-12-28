import * as THREE from 'three';
import { NOISE } from './air.js';
const VS = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';
/** HDR scene (MSAA) -> bloom pyramid -> ACES -> OKLCH grade with a floor and a ceiling: nothing ends pure black, pure white or grey */
export class Post {
  constructor(renderer, q) {
    this.r = renderer; this.q = q; this.cam = new THREE.Camera(); this.sc = new THREE.Scene(); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.sc.add(this.quad); const v = x => ({ value: x });
    const mk = (fs, u, o = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, toneMapped: false, ...o });
    this.down = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float uFirst; vec3 s(vec2 o){ vec3 c=texture2D(t,vUv+o*px).rgb; if(uFirst>.5){ float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-1.7)/max(l,1e-4); c=c/(1.+l*.12);} return c; }
      void main(){ vec3 c=s(vec2(0.))*.125+(s(vec2(-2,2))+s(vec2(2,2))+s(vec2(-2,-2))+s(vec2(2,-2)))*.03125+(s(vec2(0,2))+s(vec2(-2,0))+s(vec2(2,0))+s(vec2(0,-2)))*.0625+(s(vec2(-1,1))+s(vec2(1,1))+s(vec2(-1,-1))+s(vec2(1,-1)))*.125; gl_FragColor=vec4(c,1.); }`, { t: v(null), px: v(new THREE.Vector2()), uFirst: v(0) });
    this.up = mk(/* glsl */`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c=texture2D(t,vUv).rgb*4.; for(int i=0;i<4;i++){ vec2 o=i==0?vec2(1,0):i==1?vec2(-1,0):i==2?vec2(0,1):vec2(0,-1); c+=texture2D(t,vUv+o*px).rgb*2.; vec2 e=vec2(o.x+o.y,o.x-o.y); c+=texture2D(t,vUv+e*px).rgb; } gl_FragColor=vec4(c/16.*k,1.); }`, { t: v(null), px: v(new THREE.Vector2()), k: v(1) }, { blending: THREE.AdditiveBlending, transparent: true });
    this.fin = mk(/* glsl */`varying vec2 vUv; uniform sampler2D tC,tB; uniform float uBloom,uExp,uT; ${NOISE}
      vec3 RRT(vec3 v){ vec3 a=v*(v+.0245786)-.000090537, b=v*(.983729*v+.4329510)+.238081; return a/b; }
      vec3 aces(vec3 c){ const mat3 I=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777), O=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602); return clamp(O*RRT(I*(c/.6)),0.,1.); }
      vec3 toLab(vec3 c){ vec3 l=pow(max(vec3(0.),mat3(.4122214708,.2119034982,.0883024619,.5363325363,.6806995451,.2817188376,.0514459929,.1073969566,.6299787005)*c),vec3(1./3.)); return mat3(.2104542553,1.9779984951,.0259040371,.7936177850,-2.4285922050,.7827717662,-.0040720468,.4505937099,-.8086757660)*l; }
      vec3 toRgb(vec3 c){ vec3 l=mat3(1.,1.,1.,.3963377774,-.1055613458,-.0894841775,.2158037573,-.0638541728,-1.2914855480)*c; l=l*l*l; return mat3(4.0767416621,-1.2684380046,-.0041960863,-3.3077115913,2.6097574011,-.7034186147,.2309699292,-.3413193965,1.7076147010)*l; }
      void main(){ vec3 c=texture2D(tC,vUv).rgb+texture2D(tB,vUv).rgb*uBloom; vec2 q=vUv-.5; c*=1.-dot(q,q)*.30; c=aces(c*uExp);
        vec3 o=toLab(c); float sh=smoothstep(.55,.08,o.x), hi=smoothstep(.70,1.,o.x); o.yz+=sh*vec2(-.001,-.020)+hi*vec2(.004,.012); float C=length(o.yz); o.yz*=1.+.12*smoothstep(0.,.07,C)*(1.-smoothstep(.15,.25,C)); o.x+=.020*sin((o.x-.5)*5.03); o.x=.050+o.x*.938;
        c=clamp(toRgb(o),0.,1.); c=mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); c+=(h31(vec3(gl_FragCoord.xy,uT))+h31(vec3(gl_FragCoord.yx,uT+3.))-1.)/255.; gl_FragColor=vec4(c,1.); }`, { tC: v(null), tB: v(null), uBloom: v(.16), uExp: v(.62), uT: v(0) });
  }
  size(w, h) {
    this.rt?.depthTexture?.dispose(); this.rt?.dispose(); (this.mips || []).forEach(m => m.dispose()); this.w = w; this.h = h; const H = THREE.HalfFloatType, o = { type: H, depthBuffer: false };
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: H, samples: this.q.msaa, depthTexture: new THREE.DepthTexture(w, h, THREE.FloatType) });
    this.mips = []; let mw = w, mh = h; for (let i = 0; i < 7 && Math.min(mw, mh) > 12; i++) { mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1); this.mips.push(new THREE.WebGLRenderTarget(mw, mh, o)); }
  }
  pass(m, t, clear = true) { this.quad.material = m; this.r.setRenderTarget(t); const a = this.r.autoClear; this.r.autoClear = clear; this.r.render(this.sc, this.cam); this.r.autoClear = a; }
  render(scene, cam, time, out = null) {
    const r = this.r, u = (m, o) => { for (const k in o) { const x = m.uniforms[k]; if (x.value?.copy && !x.value.isTexture) x.value.copy(o[k]); else x.value = o[k]; } };
    r.setRenderTarget(this.rt); r.clear(); r.render(scene, cam);
    let src = this.rt; this.mips.forEach((m, i) => { u(this.down, { t: src.texture, px: new THREE.Vector2(1 / src.width, 1 / src.height), uFirst: i ? 0 : 1 }); this.pass(this.down, m); src = m; });
    for (let i = this.mips.length - 1; i > 0; i--) { const m = this.mips[i]; u(this.up, { t: m.texture, px: new THREE.Vector2(1 / m.width, 1 / m.height), k: .82 }); this.pass(this.up, this.mips[i - 1], false); }
    u(this.fin, { tC: this.rt.texture, tB: this.mips[0].texture, uT: time % 10 }); this.pass(this.fin, out); r.setRenderTarget(null);
  }
}
