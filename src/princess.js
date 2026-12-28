import * as THREE from 'three';
import { patch } from './mat.js';
import { ENV } from './light.js';
const P = { uLag: { value: new THREE.Vector3() }, uHead: { value: new THREE.Vector2() }, uTipL: { value: 0 }, uAct: { value: 0 }, uBlink: { value: 0 }, uSmile: { value: 0 }, uHeld: { value: new THREE.Vector4(0, 0, 0, 1) }, uBase: { value: new THREE.Vector4(0, 0, 0, 0) } };
/** cloth lags behind the glide, hair follows softly, the head turns toward what she looks at. aW runs 0 at the root to 1 at the hem or tip */
const MOVE = k => /* glsl */`{ float w=aW; float t=uTime; float lift=${k.toFixed(3)};
  float hk=smoothstep(1.300,1.430,transformed.y); if(${k < .06 ? 'true' : 'false'}){ float a=uHead.x*hk,b=uHead.y*hk; mat2 R=mat2(cos(a),-sin(a),sin(a),cos(a)); vec3 q=transformed-vec3(0.,1.41,-.014); q.xz=R*q.xz; q.yz=mat2(cos(b),sin(b),-sin(b),cos(b))*q.yz; transformed=q+vec3(0.,1.41,-.014); }
  float ph=atan(transformed.x,transformed.z); float br=sin(t*1.7)*.0016*smoothstep(1.02,1.16,transformed.y)*(1.-smoothstep(1.22,1.32,transformed.y)); transformed.z+=br;
  vec2 d=vec2(sin(t*.9+ph*2.)*.5+sin(t*1.63+ph*3.+1.)*.3,cos(t*.77+ph*2.)*.5+cos(t*1.41+ph*3.)*.3)*.16; transformed.xz+=(uLag.xz+d*(.35+uAct))*lift*w*w; }
  if(uBase.w>0.){ vec3 wp=(modelMatrix*vec4(transformed,1.)).xyz; float hh=wp.y-uBase.y, k=1.-smoothstep(.02,.78,hh), fl=max(.015,min(2.6,2.6-.4824*(wp.z-33.46))); transformed.y+=(fl-uBase.y+max(0.,.012-hh))*k*uBase.w; }
  else if(uBase.y>.5) transformed.y=max(transformed.y,.010+.05*max(0.,transformed.y+.010)); `;          // on the water stair the cloth lies on the line of the step edges, before her and behind her
/** living face: the upper lid rolls over the eyeball, a smile lifts mouth corners, cheeks and lower lid */
const FACE = /* glsl */`if(position.y>1.41&&position.z>.03){ vec3 e=position; float sx=e.x<0.?-1.:1.; e.x=abs(e.x); vec3 q=e-vec3(.0335,1.4800,.0600); float ym=q.y-.085*q.x, r=length(q);
  float mu=.0092*(1.-pow(abs(clamp((q.x+.0010)/.0208,-1.,1.)),2.4)), ld=-.0093*(1.-pow(abs(clamp((q.x-.0025)/.0208,-1.,1.)),2.3)); float in1=1.-smoothstep(.0205,.0235,abs(q.x+.0004)*(r>.034?.7:1.));
  float w=(1.-smoothstep(mu+.0004,max(.0180,mu+.004),ym))*smoothstep(ld*.45,mu*.55+1e-5,ym)*in1*(1.-smoothstep(.0300,.0380,r)*step(ym,mu)); if(r>.0262) w=max(w,(1.-smoothstep(.0205,.0225,ym))*smoothstep(.001,.004,ym)*in1*smoothstep(.0262,.0275,r));
  float a=w*uBlink*(mu-ld)*39.5; q.yz=mat2(cos(a),sin(a),-sin(a),cos(a))*q.yz; q*=mix(1.,max(1.,.0272/r),w*smoothstep(.0,.35,uBlink));
  vec3 s=vec3(0.); vec3 m=e-vec3(.0195,1.4340,.0760); s+=vec3(.0020,.0026,-.0011)*exp(-dot(m,m)/1.1e-4); m=e-vec3(.0340,1.4530,.0680); s+=vec3(.0006,.0018,.0016)*exp(-dot(m,m)/1.9e-4); m=e-vec3(.0340,1.4690,.0800); s+=vec3(0.,.0016,.0004)*exp(-dot(m,m)/6.e-5);
  transformed=q+vec3(.0335,1.4800,.0600)+s*uSmile; transformed.x*=sx; }`;
const TURN = /* glsl */`{ float hk=smoothstep(1.300,1.430,position.y); float a=uHead.x*hk,b=uHead.y*hk; objectNormal.xz=mat2(cos(a),-sin(a),sin(a),cos(a))*objectNormal.xz; objectNormal.yz=mat2(cos(b),sin(b),-sin(b),cos(b))*objectNormal.yz; }`;
const VP = 'uniform float uBlink,uSmile; uniform vec3 uLag; uniform vec2 uHead; uniform float uAct; uniform vec4 uBase; varying vec3 vOP; varying vec2 vUvP; varying float vAOp;';
/** the little light in her palm */
const HELD = 'vec3 hl=uHeld.xyz-vWP; float hd=dot(hl,hl); am+=uLampCol*uHeld.w*.20*max(0.,.35+.65*dot(nW,hl/sqrt(hd+1e-5)))/(.030+hd);';
export function makePrincessMaterials(tex, mats) {
  const mk = (name, C, p, o = {}, k = 0) => { const m = new C({ name: 'pr_' + name, ...p }); return patch(m, { key: 'pr_' + name, noTint: name === 'veil', uniforms: P, ambient: HELD, vertPars: VP, vert: 'vOP=position; vUvP=uv; vAOp=aTint.a;' + (o.face ? FACE : '') + MOVE(k), vertNormal: k < .06 ? TURN : '', fragPars: 'varying vec3 vOP; varying vec2 vUvP; varying float vAOp; uniform vec4 uHeld;\n#define uProbe (skyLight(vec3(0.,.75,.1))*.26)\n' + (o.fp || ''), ...o, color: 'gAO=vAOp;' + (o.color || '') }); };
  const S = THREE.MeshStandardMaterial, Y = THREE.MeshPhysicalMaterial, M = {}, t = (n, r) => { const f = s => { const x = tex[n + s].clone(); x.repeat.set(r[0], r[1]); x.needsUpdate = true; return x; }; return { map: f('_c'), normalMap: f('_n'), roughnessMap: f('_r') }; };
  // skin: blood-warmed terminator and thin translucency instead of a hard Lambert edge
  M.skin = mk('skin', S, { roughness: .47 }, { face: true,
    color: 'diffuseColor.rgb*=vec3(.80,.735,.755)*(.965+.07*fbm3(vOP*130.));', rough: 'roughnessFactor=mix(.52,.38,smoothstep(1.44,1.50,vOP.y))+.10*(n3(vOP*900.)-.5); { float red=(vTint.r-vTint.g)/max(vTint.r,.01); float lip=smoothstep(.52,.66,red)*step(vOP.y,1.446); roughnessFactor=mix(roughnessFactor,.27,lip); }',
    light: `#if NUM_DIR_LIGHTS > 0
 { vec3 Ls=directionalLights[0].direction; float nl=dot(geometryNormal,Ls); float sh=sunShade()*gSunV; vec3 wr=max(vec3(0.),(vec3(nl)+vec3(.30,.17,.12))/(1.+vec3(.30,.17,.12))); wr*=wr; vec3 ex=max(vec3(0.),wr-max(0.,nl)*vec3(1.)); reflectedLight.directDiffuse+=directionalLights[0].color*ex*(sh*.8+.2)*material.diffuseColor*RECIPROCAL_PI*vec3(1.,.80,.70)*gAO; }
#endif
 iblIrradiance*=vec3(1.24,1.10,1.06);` });
  // hair: two shifted strand highlights (dual lobe) along the lock direction carried by v
  M.hair = mk('hair', S, { roughness: .62, ...t('hair', [1, 1]), normalScale: new THREE.Vector2(.55, .55), side: THREE.DoubleSide }, { orm: true, color: 'diffuseColor.rgb*=vec3(.74,.72,.66);',
    fp: 'vec3 strandT(vec3 N){ vec3 a=dFdx(-vViewPosition),b=dFdy(-vViewPosition); vec2 u=dFdx(vUvP),v=dFdy(vUvP); float dt=u.x*v.y-v.x*u.y; vec3 T=(b*u.x-a*v.x)*sign(dt); T-=N*dot(N,T); return normalize(T+1e-6); } vec3 kk(vec3 T,vec3 N,vec3 V,vec3 Lg,vec3 col){ vec3 H=normalize(Lg+V); float fw=clamp(length(fwidth(N))*2.2,0.,1.); float s1=dot(normalize(T+N*.10),H), s2=dot(normalize(T-N*.14),H); float a=pow(sqrt(max(0.,1.-s1*s1)),mix(90.,14.,fw))*(1.-.75*fw), b=pow(sqrt(max(0.,1.-s2*s2)),mix(22.,8.,fw))*(1.-.45*fw); float w=smoothstep(-.25,.35,dot(N,Lg)); return (vec3(1.,.92,.80)*a*.07+col*b*.55)*w; }',
    light: `{ reflectedLight.directSpecular*=1.-.75*clamp(length(fwidth(geometryNormal))*2.2,0.,1.); vec3 TT=strandT(geometryNormal); vec3 hc=sqrt(material.diffuseColor)*1.25;
#if NUM_DIR_LIGHTS > 0
 float sh=sunShade()*gSunV; reflectedLight.directSpecular+=directionalLights[0].color*kk(TT,geometryNormal,geometryViewDir,directionalLights[0].direction,hc)*sh*.30*gAO; float back=pow(max(0.,dot(-geometryViewDir,directionalLights[0].direction)),4.)*pow(1.-abs(dot(geometryNormal,geometryViewDir)),2.); reflectedLight.directSpecular+=directionalLights[0].color*hc*back*sh*.55;
#endif
 reflectedLight.directSpecular+=uProbe*kk(TT,geometryNormal,geometryViewDir,normalize((viewMatrix*vec4(.1,1.,.2,0.)).xyz),hc)*1.6*gAO; }` }, .05);
  // eye: painted iris under a clear cornea bulge
  M.eye = mk('eye', Y, { roughness: .34, clearcoat: 1, clearcoatRoughness: .20, envMapIntensity: .35 }, { light: 'reflectedLight.directSpecular*=.12; clearcoatSpecularDirect*=.16;',                                       // the wide lobe of a low sun would fog the iris; catch-lights are placed below
    color: /* glsl */`{ vec2 q=vUvP; q.y+=.03; float r=length(q),a=atan(q.y,q.x); vec3 scl=mix(vec3(.80,.74,.71),vec3(.66,.44,.40),smoothstep(.70,1.02,r))*smoothstep(1.02,.80,abs(vUvP.x)); float R=.570; float k=r/R; float fib=n3(vec3(cos(a)*9.,sin(a)*9.,k*2.5))*.6+n3(vec3(cos(a)*24.,sin(a)*24.,k*4.))*.4;
      vec3 iris=mix(vec3(.012,.060,.075),vec3(.070,.330,.330),smoothstep(.15,1.,fib*.9+.35*(1.-abs(k-.62)*2.))); iris=mix(iris,vec3(.42,.30,.10)*.8,smoothstep(.66,.44,k)*.75); iris=mix(iris,vec3(.38,.80,.70),smoothstep(-.10,-.80,q.y/R)*.70*(.6+.5*fib)); iris*=mix(1.,.10,smoothstep(.76,.99,k)); iris=mix(iris,vec3(.007,.006,.014),smoothstep(.47,.41,k));
      diffuseColor.rgb=mix(iris,scl,smoothstep(.96,1.05,k)); diffuseColor.rgb*=mix(.46,1.,smoothstep(.55,.08,q.y)); gAO=max(gAO,.75); }`,
    emissive: `{ float r=length(vUvP+vec2(0.,.03)); totalEmissiveRadiance+=diffuseColor.rgb*smoothstep(.59,.52,r)*.45*clamp(dot(uProbe,vec3(.6)),.15,1.);          // light refracted across the iris
      vec3 N=normalize(normal), V=normalize(vViewPosition), R=reflect(-V,N); vec3 Rw=inverseTransformDirection(R,viewMatrix);                                                 // cornea mirrors the western sky, the lamps' side and a soft eye light carried beside the camera
      vec3 k1=normalize(vec3(-.42,.52,.74)), k2=normalize(vec3(.75,.30,.58)); float a=smoothstep(.955,.985,dot(Rw,k1)), b=smoothstep(.975,.992,dot(Rw,k2)); vec2 e=R.xy-vec2(-.25,.25)*R.z; float c=(1.-smoothstep(.165,.215,length(e*vec2(1.,.90))))*step(0.,R.z), c2=(1.-smoothstep(.06,.13,length(R.xy-vec2(.33,-.34)*R.z)))*step(0.,R.z); float lum=clamp(dot(uProbe,vec3(.33)),.10,.9);
      totalEmissiveRadiance+=vec3(1.,.90,.80)*a*(.20+.8*lum)*(1.-c)+vec3(.66,.74,1.)*b*(.10+.40*lum)+vec3(1.,.95,.92)*c*(.7+3.7*lum)+vec3(.80,.84,1.)*c2*(.25+.9*lum); }` });
  M.lash = mk('lash', S, { color: 0x2c1a10, roughness: .55 }, { face: true });
  const satin = (n, p, o, k) => mk(n, Y, { side: THREE.DoubleSide, sheen: .55, sheenRoughness: .38, sheenColor: new THREE.Color(.95, .82, .90), ...p }, o, k);
  const dt = { map: tex.dress_c, normalMap: tex.dress_n, roughnessMap: tex.dress_r, metalnessMap: tex.dress_r, metalness: 1, roughness: 1, normalScale: new THREE.Vector2(.9, .9) };
  const weave = 'diffuseColor.rgb*=.94+.12*fbm3(vOP*vec3(60.,9.,60.));';
  const thru = k => `
#if NUM_DIR_LIGHTS > 0
 { float bt=max(0.,dot(-geometryNormal,directionalLights[0].direction)); reflectedLight.directDiffuse+=gSunE*bt*material.diffuseColor*vec3(1.,.74,.62)*${k}; }
#endif`;
  // silk that trails in the lake: soaked and dark at the water, wicking up unevenly along the folds
  const wet = 'gWk=uBase.y<.5?1.-smoothstep(.004,.050+.050*n3(vec3(vOP.x*26.,vOP.z*26.,1.)),vWP.y):0.; diffuseColor.rgb*=mix(vec3(1.),vec3(.40,.44,.50),gWk);';
  M.dress = satin('dress', dt, { orm: true, fp: 'float gWk; uniform vec4 uBase;', color: weave + wet, rough: 'roughnessFactor=mix(roughnessFactor,.30,gWk);', light: thru('.09') }, .30);
  M.sash = satin('sash', { color: new THREE.Color().setRGB(.050, .150, .175), roughness: .42 }, { color: 'diffuseColor.rgb*=.9+.2*n3(vOP*vec3(30.,200.,30.));' }, 0);
  M.chemise = satin('chemise', { color: new THREE.Color().setRGB(.055, .235, .285), roughness: .8, sheenColor: new THREE.Color(1, .92, .85) }, { color: weave }, .30);
  M.veil = mk('veil', S, { color: new THREE.Color().setRGB(.50, .62, .86), roughness: .7, transparent: true, side: THREE.DoubleSide, depthWrite: false }, { light: thru('.30'), end: '{ float f=1.-abs(dot(normal,normalize(vViewPosition))); float th=.5+.5*sin(vOP.x*900.)*sin(vOP.y*900.)*step(length(vViewPosition),2.); diffuseColor.a=clamp(.26+.62*f*f+.10*smoothstep(.97,1.,vUvP.y),0.,.92)*mix(.96,1.04,th); }' }, .42);
  const silver = { color: new THREE.Color().setRGB(.80, .82, .88), metalness: 1, roughness: .26, envMapIntensity: 1.25 };
  M.silver = mk('silver', S, silver, {}, .30); M.gold = mk('gold', S, { ...t('gold', [3, 3]), metalness: 1, roughness: .8, color: new THREE.Color(1, .92, .80), envMapIntensity: 1.25 }, { orm: true }, .30);
  M.pearl = mk('pearl', Y, { color: new THREE.Color().setRGB(.84, .78, .74), roughness: .30, clearcoat: .7, clearcoatRoughness: .12, envMapIntensity: 1.1 }, {}, 0);
  M.gem = mk('gem', Y, { color: new THREE.Color().setRGB(.10, .55, .60), roughness: .06, clearcoat: 1, clearcoatRoughness: .02, envMapIntensity: 1.8 }, { emissive: 'totalEmissiveRadiance+=vec3(.05,.34,.36)*(.5+.45*pow(1.-abs(dot(normal,normalize(vViewPosition))),2.));' });
  M.lotus = mk('lotus', S, { color: new THREE.Color(.86, .62, .66), roughness: .42, side: THREE.DoubleSide }, { emissive: '{ float r=vUvP.y; totalEmissiveRadiance+=mix(vec3(1.9,.62,.22),vec3(1.1,.26,.20),smoothstep(.1,.6,r))*(1.-.55*smoothstep(.2,.65,r))*uHeld.w; }' });
  M.wax = mk('wax', S, { color: new THREE.Color(.85, .8, .68), roughness: .5 }, { emissive: 'totalEmissiveRadiance+=vec3(1.,.42,.12)*uHeld.w*.9;' }); M.flame = mk('flame', S, { color: 0 }, { emissive: 'if(uHeld.w<.01) discard; totalEmissiveRadiance+=vec3(1.,.55,.18)*22.*uHeld.w*(.9+.1*sin(uTime*9.));' });
  for (const k in M) M[k].userData.sway = { skin: 0, hair: .05, dress: .30, chemise: .30, gold: .30, silver: .30, veil: .42 }[k] ?? 0;
  return M;
}
export class Princess {
  constructor(meta, geos, tex) {
    this.g = new THREE.Group(); this.g.name = 'princess'; this.arm = new THREE.Group(); this.arm.position.set(...meta.princess.shoulder); this.g.add(this.arm); this.tip = new THREE.Vector3(...meta.princess.tip).sub(this.arm.position); this.M = makePrincessMaterials(tex); this.u = P; this.lag = new THREE.Vector3(); this.raise = 0;
    for (const part of ['body', 'arm']) for (const n in geos[part]) {
      const g = geos[part][n], arm = part === 'arm'; if (arm) g.translate(-this.arm.position.x, -this.arm.position.y, -this.arm.position.z); const m = arm ? this.armMat(n) : this.M[n]; if (!m) { console.warn('princess material', n); continue; }
      const o = new THREE.Mesh(g, m); o.name = 'pr:' + n; o.castShadow = !['eye', 'lash', 'veil', 'flame'].includes(n); o.receiveShadow = n !== 'eye'; o.frustumCulled = false; if (n === 'veil') { o.renderOrder = 7; o.userData.noDepth = true; } if (o.castShadow && m.userData.sway) o.customDepthMaterial = this.depthMat(m.userData.sway); (arm ? this.arm : this.g).add(o);
    }
  }
  armMat(n) { const s = this.M[n], c = s.clone(); c.name = s.name + '_arm'; c.onBeforeCompile = s.onBeforeCompile; const k = s.customProgramCacheKey(); c.customProgramCacheKey = () => k; return c; }
  depthMat(k) { const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); m.onBeforeCompile = s => { Object.assign(s.uniforms, P, { uTime: ENV.uTime }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aW; uniform float uTime; uniform vec3 uLag; uniform vec2 uHead; uniform float uAct; uniform vec4 uBase;').replace('#include <begin_vertex>', '#include <begin_vertex>\n' + MOVE(k)); }; m.customProgramCacheKey = () => 'prd' + k; return m; }
  /** place and light her: x, z, yaw, wand raise 0..1, head look yaw/pitch */
  set(x, z, yaw, raise = 0, hy = 0, hp = 0, y = 0) { this.g.position.set(x, y, z); ENV.uHerP.value.set(x, y, z, yaw); P.uBase.value.set(x, y, z, Math.abs(x - 3) < 7 && z > 30 && z < 42.5 ? 1 : 0); this.g.rotation.y = yaw; this.arm.rotation.set(-raise * .55, raise * .10, raise * -.10); P.uHead.value.set(hy, hp); this.g.updateMatrixWorld(true); const t = this.tip.clone().applyMatrix4(this.arm.matrixWorld); P.uHeld.value.set(t.x, t.y, t.z, P.uHeld.value.w); }
  /** joy 0..1 opens the smile; eyes close briefly every few seconds, sometimes twice */
  face(t, joy, dt) { const k = 1 - Math.exp(-dt * 3); P.uSmile.value += (joy - P.uSmile.value) * k; const c = t % 4.3, n = Math.floor(t / 4.3) % 3 === 1; const b = x => { const u = (c - x) / .17; return u > 0 && u < 1 ? Math.sin(u * Math.PI) ** .7 : 0; }; P.uBlink.value = Math.max(b(2.2), n ? b(2.52) : 0); }
  cloth(vx, vz, dt) { const c = Math.cos(-this.g.rotation.y), s = Math.sin(-this.g.rotation.y), lx = vx * c + vz * s, lz = -vx * s + vz * c, k = 1 - Math.exp(-dt * 4); const q = .55 / (1 + Math.hypot(vx, vz) * .16); this.lag.x += (-lx * q - this.lag.x) * k; this.lag.z += (-lz * q - this.lag.z) * k; P.uLag.value.copy(this.lag); P.uAct.value += (Math.min(1, Math.hypot(vx, vz)) - P.uAct.value) * k; }
}
