import * as THREE from 'three';
import { ENV } from './light.js';
import { NOISE, SKY, AIR, RIDGE, SHL } from './air.js';

// One sun, two shadow tiers: a still map of the whole castle and a tight one that follows the princess. The mountains' own shadow comes from the ridge map.
{ const C = THREE.ShaderChunk, a = C.lights_fragment_begin, i = a.indexOf('#pragma unroll_loop_start', a.indexOf('( NUM_DIR_LIGHTS > 0 )')), end = '#pragma unroll_loop_end', j = a.indexOf(end, i) + end.length;
  C.lights_fragment_begin = a.slice(0, i) + 'directionalLight=directionalLights[0]; getDirectionalLightInfo(directionalLight,directLight); directLight.color*=((directLight.visible&&receiveShadow)?sunShade():1.)*gSunV; gSunE=directLight.color; RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight);' + a.slice(j);
  const g = k => `getShadow(directionalShadowMap[${k}],directionalLightShadows[${k}].shadowMapSize,directionalLightShadows[${k}].shadowIntensity,directionalLightShadows[${k}].shadowBias,directionalLightShadows[${k}].shadowRadius,vDirectionalShadowCoord[${k}])`;
  C.shadowmap_pars_fragment += `
float sunShade(){ float sh=1.;
#if NUM_DIR_LIGHTS > 0 && defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
 sh=${g(0)};
 { vec4 q=vDirectionalShadowCoord[0]; vec3 c=q.xyz/q.w; if(all(greaterThan(c,vec3(.002)))&&all(lessThan(c,vec3(.998)))){            // the sun is a disc: the shade of far casters blurs (map 128 m wide, 300 m deep)
   float bz=0.,bn=0.; for(int i=0;i<8;i++){ float a=float(i)*2.399963+.4; vec2 o=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/8.)*.0022; float z=unpackRGBAToDepth(texture2D(directionalShadowMap[0],c.xy+o)); if(z<c.z-.0010){ bz+=z; bn+=1.; } }
   if(bn>0.){ float gap=(c.z-bz/bn)*300.; float rad=gap*.0046/128.; float w=smoothstep(3.,8.,gap); if(w>0.){ float s=0.; float ja=h31(vec3(floor(gl_FragCoord.xy),1.))*6.2832; for(int i=0;i<16;i++){ float a=float(i)*2.399963+ja; vec2 o=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/16.)*rad*1.7; s+=step(c.z-.0008,unpackRGBAToDepth(texture2D(directionalShadowMap[0],c.xy+o))); } sh=mix(sh,s/16.,w); } } } }
#if NUM_DIR_LIGHT_SHADOWS > 1
 if(sh>.003) sh=min(sh,${g(1)});
#endif
#endif
 return sh; }
`; }
export const LAMP = { uLampCol: { value: new THREE.Color(1.0, .50, .17) } };
export const FOGQ = { frag: [18, 60, 1.42], vert: [9, 60, 2.0] };
const LITAT = 'float litAt(float o){ float q=o*7.,g=floor(q+.002); return smoothstep(0.,.016,uLit-(g+.02+(q-g)*.80)/7.); }';                                      // seven groups of windows, one for each lantern on the lake
const VP = o => /* glsl */`
attribute vec4 aTint; attribute float aW; centroid varying vec4 vTint; centroid varying vec3 vWP,vWN; centroid varying float vSunV; uniform float uTime,uLit;
${o.baked ? 'attribute vec4 bk0,bk1; centroid varying vec4 vBN; centroid varying vec3 vBk;' : ''}
${o.fragAir ? 'uniform float uSunTan;' : `centroid varying vec3 vT,vI; ${SKY}${AIR(...(o.airSteps||FOGQ.vert))}`}
${o.noRidge ? '' : RIDGE}
${LITAT}`;
const VM = o => /* glsl */`
vTint=vec4(aTint.rgb,aW);
vWP=(modelMatrix*vec4(transformed,1.)).xyz; vWN=normalize(mat3(modelMatrix)*objectNormal);
vSunV=${o.noRidge ? '1.' : 'ridgeSun(vWP)'};
${o.baked ? `vBN=vec4(bk0.xyz*2.-1.,bk0.w); vBk=vec3(bk1.r*bk1.r,bk1.g*bk1.g*4.*litAt(bk1.b),0.); ${o.bakedSun ? 'vSunV*=bk1.a;' : ''}` : ''}
${o.fragAir ? '' : 'aerial(cameraPosition,vWP,vT,vI);'}
${o.vertEnd || ''}`;
const FP = o => /* glsl */`
centroid varying vec4 vTint; centroid varying vec3 vWP,vWN; centroid varying float vSunV; uniform float uTime,uLit,uLampK,uMirror,uDawn; uniform vec3 uLampCol;
${o.baked ? 'centroid varying vec4 vBN; centroid varying vec3 vBk; uniform vec4 uHerP; float gWet=0.;' : ''} ${NOISE} ${SKY} ${SHL}
${o.fragAir ? AIR(...FOGQ.frag) : 'centroid varying vec3 vT,vI;'} ${o.ridgeFrag ? RIDGE : ''} ${LITAT} ${WATER}
float gAO=1.,gCav=1.,gSunV=1.; vec3 gSunE=vec3(0.); vec3 gBent=vec3(0.,1.,0.);`;
/** stone and wood that stand in the lake: a wet dark foot, green growth at the line, a pale rim of lime where the water used to stand. And the shadow that gathers under her hem on any floor */
const SHORE = /* glsl */`
if(vWP.y<.75){ float wn=fbm2(vec2(vWP.x+vWP.z,vWP.y*.5)*1.9)-.5, wl=.31+.20*wn; gWet=1.-smoothstep(wl-.05,wl+.05,vWP.y); vec3 d0=diffuseColor.rgb; diffuseColor.rgb=mix(d0,mix(d0*vec3(1.,.97,.93)*1.12,vec3(.30,.285,.25),.35),.55*smoothstep(.10,.02,abs(vWP.y-wl-.07))*smoothstep(-.18,.10,wn));
 diffuseColor.rgb*=mix(vec3(1.),vec3(.27,.27,.27),gWet); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.030,.043,.017),gWet*.72*smoothstep(.17,.03,vWP.y+.16*(fbm2(vec2(vWP.x-vWP.z,vWP.y)*5.)-.5))); }
`, HEM = /* glsl */`
{ float hy=vWP.y-uHerP.y; if(abs(hy)<.45){ vec2 hq=vWP.xz-uHerP.xz, hb=-vec2(sin(uHerP.w),cos(uHerP.w)); float hr=length(hq-hb*clamp(dot(hq,hb),0.,.62)), hk=smoothstep(1.02,.50,hr)*smoothstep(.45,.10,abs(hy)); gAO*=1.-.84*hk; gSunV*=1.-.55*smoothstep(.84,.50,hr); } }
`;
/** adds tint, baked light, ridge shadow, harmonics ambient and air to a Standard/Physical material */
export function patch(mat, o = {}) {
  mat.onBeforeCompile = s => {
    for (const k in ENV) s.uniforms[k] = ENV[k]; for (const k in LAMP) s.uniforms[k] = LAMP[k]; for (const k in (o.uniforms || {})) s.uniforms[k] = o.uniforms[k];
    let v = s.vertexShader.replace('#include <common>', '#include <common>\n' + VP(o) + (o.vertPars || '')).replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.vert || '')).replace('#include <project_vertex>', '#include <project_vertex>\n' + VM(o));
    if (o.vertNormal) v = v.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + o.vertNormal); s.vertexShader = v.replace('#include <normal_vertex>', '#include <normal_vertex>\nvNormal+=vec3(1.7e-5,2.3e-5,1.1e-5);');
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\n' + FP(o) + (o.fragPars || '')).replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif(uMirror>.5&&vWP.y<-.02) discard;');
    f = f.replace('#include <map_fragment>', '#include <map_fragment>\n' + (o.noTint ? '' : 'diffuseColor.rgb*=vTint.rgb;') + (o.baked ? 'gAO=mix(.17*smoothstep(0.,.10,vBN.w)+.05,1.,pow(max(vBN.w,1e-4),.90)); gBent=vBN.xyz;' : '') + 'gSunV=vSunV;\n' + (o.color || '') + (o.baked ? (['ashlar', 'trim', 'rock', 'plank', 'paving'].includes(mat.name) ? SHORE : '') + HEM : ''));
    f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (o.orm ? 'gCav=texelRoughness.r;' : '') + (o.rough || '') + (o.baked ? 'roughnessFactor=mix(roughnessFactor,.30,gWet*.85*smoothstep(.35,.75,gCav)); gAO*=1.-.35*gWet;' : ''));
    if (o.normalBegin) f = f.replace('#include <normal_fragment_begin>', o.normalBegin);
    else f = f.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize(normal+vec3(2e-5,1e-5,3e-5));');
    if (o.normal) f = f.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + o.normal);
    f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (o.emissive || ''));
    f = f.replace('#include <lights_fragment_maps>', /* glsl */`
{ vec3 nW=inverseTransformDirection(geometryNormal,viewMatrix), nA=normalize(nW*1.2+gBent*${o.baked ? '.9' : '.0'}+1e-4); vec3 am=skyLight(nA)*gAO*gCav;
${o.baked ? 'am+=uSunColF*vBk.x*3.14159*vec3(1.,.86,.68)*gSunV; am+=uLampCol*(vBk.y*uLampK*3.14159)*gCav;' : ''}
${o.ambient || ''}
am+=uMoon*max(0.,dot(nA,vec3(-.42,.50,.757)))*(.15+.85*gAO);          // a low moon behind the viewer on the pier: pale stone answers it, dark woods hardly do
iblIrradiance+=am; }
#if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
 radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness);
 { float so=smoothstep(.02,.80,gAO+.15*(1.-material.roughness)); radiance*=so*mix(1.,gCav,.7); ${o.baked ? 'radiance+=uLampCol*vBk.y*uLampK*.55;' : ''} }
 #ifdef USE_CLEARCOAT
 clearcoatRadiance+=getIBLRadiance(geometryViewDir,geometryClearcoatNormal,material.clearcoatRoughness)*gAO;
 #endif
#endif
${o.light || ''}`);
    f = f.replace('#include <aomap_fragment>', '');
    // what stands in the lake is seen through the lake: the nearer part of the picture lets the eye down to it
    f = f.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n' + WET);
    if (o.end) f = f.replace('#include <opaque_fragment>', o.end + '\n#include <opaque_fragment>');
    f = f.replace('#include <opaque_fragment>', '#include <opaque_fragment>\n' + (o.fragAir ? '{ vec3 T,I; aerial(cameraPosition,vWP,T,I); gl_FragColor.rgb=gl_FragColor.rgb*T+I; }' : `gl_FragColor.rgb=gl_FragColor.rgb*vT+vI${o.premul ? '*gl_FragColor.a' : ''};`) + ` gl_FragColor.rgb=clamp(gl_FragColor.rgb,vec3(0.),vec3(${(o.max || 60).toFixed(1)}));`+' if(!(gl_FragColor.r+gl_FragColor.g+gl_FragColor.b<200.)) gl_FragColor.rgb=vec3(.05);');
    f = f.replace('#include <common>\n', '#include <common>\nuniform vec3 uSunColF,uMoon;\n'); s.uniforms.uSunColF = ENV.uSunCol; s.fragmentShader = f; mat.userData.shader = s;
  };
  mat.customProgramCacheKey = () => o.key || mat.name; return mat;
}
export const WATER = /* glsl */`
vec3 lakeBody(float dep,vec3 am,vec3 sun){ vec3 deep=vec3(.011,.044,.070)*am*2.0+vec3(.014,.032,.034)*sun*.14, shal=vec3(.055,.105,.090)*am*1.3; return mix(shal,deep,1.-exp(-dep*.35)); }
float lakeNear(float D){ return smoothstep(95.,45.,D); }`;
const WET = /* glsl */`if(vWP.y<0.&&cameraPosition.y>0.&&uMirror<.5){ vec3 vv=cameraPosition-vWP; float dp=-vWP.y, Ds=length(vv)*cameraPosition.y/(cameraPosition.y+dp), L=dp*(1.+.7/max(.25,vv.y/length(vv))); vec3 a=exp(-L*vec3(.62,.42,.40)); gl_FragColor.rgb=mix(gl_FragColor.rgb,mix(lakeBody(dp,skyLight(vec3(0.,1.,0.))/3.14159,uSunColF),gl_FragColor.rgb*vec3(.86,.96,.94),a),lakeNear(Ds)); }`;
const GRIME = /* glsl */`
{ float big=fbm3(vWP*vec3(.35,.22,.35)), vast=fbm3(vWP*vec3(.10,.065,.10)+5.), str=n3(vec3(vWP.x*5.,vWP.y*.35,vWP.z*5.))*.6+n3(vec3(vWP.x*11.,vWP.y*.5,vWP.z*11.))*.4;
  float wall=1.-abs(vWN.y), occ=smoothstep(.70,.10,gAO), streak=smoothstep(.50,.84,str)*wall*smoothstep(.30,.62,big+occ*.40);
  diffuseColor.rgb*=.80+.24*big+.22*vast; diffuseColor.rgb*=mix(vec3(.92,.96,1.06),vec3(1.06,1.,.92),smoothstep(.35,.62,vast));
  diffuseColor.rgb*=mix(vec3(1.),vec3(.58,.56,.54),streak*.55); diffuseColor.rgb*=mix(vec3(1.),vec3(.62,.64,.54),occ*.40);
  float damp=(1.-smoothstep(.6,4.2+3.*big,vWP.y))*smoothstep(.30,.60,big+.15); diffuseColor.rgb*=mix(vec3(1.),vec3(.50,.55,.42),damp*.55*wall); }`;
export function makeMaterials(tex) {
  const T = (n, rep) => { const o = {}; for (const [k, s] of [['map', 'c'], ['normalMap', 'n'], ['roughnessMap', 'r']]) { const t = tex[n + '_' + s].clone(); t.repeat.set(1 / rep, 1 / rep); t.needsUpdate = true; o[k] = t; } return o; };
  const std = (name, t, rep, p = {}, o = {}) => patch(new THREE.MeshStandardMaterial({ name, ...(t ? T(t, rep) : {}), roughness: 1, metalness: 0, shadowSide: THREE.DoubleSide, ...p }), { baked: true, orm: !!t, key: name, ...o });
  const M = {}, wet = {}, n2 = x => new THREE.Vector2(x, x), leafy = { side: THREE.DoubleSide, roughness: .55 };
  M.ashlar = std('ashlar', 'ashlar', 4, { normalScale: n2(1.1), color: new THREE.Color(.99, 1.05, 1.25) }, { color: GRIME, ...wet });
  M.trim = std('trim', 'trim', 1.6, { color: new THREE.Color(1.14, 1.18, 1.30) }, { color: GRIME, ...wet });
  M.paving = std('paving', 'paving', 4, {}, { color: 'float gW2=1.-smoothstep(.1,.9,vWP.y); diffuseColor.rgb*=mix(1.,.45,gW2);', rough: 'roughnessFactor=mix(roughnessFactor,.2,gW2*.8);' });
  M.marble = std('marble', 'marble', 2, {}, {});
  M.plaster = std('plaster', 'trim', 1.6, { normalScale: n2(.6) }, { color: 'diffuseColor.rgb*=vec3(1.16,1.13,1.10);', ambient: 'am+=uSunColF*3.14159*vec3(.026,.021,.018)*gSunV;' });
  M.slate = std('slate', 'slate', 1, { color: new THREE.Color(.62, .92, 1.02), normalScale: n2(.9) }, { color: '{ vec3 av=texture2D(map,vMapUv,6.).rgb*diffuse*vTint.rgb; diffuseColor.rgb=mix(av,diffuseColor.rgb,.36); float b=fbm3(vWP*.22); diffuseColor.rgb*=.62+.75*b; diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.10,1.12,.80),smoothstep(.55,.8,fbm3(vWP*.7+3.))*.6); }', rough: 'roughnessFactor*=.86;' });
  M.oak = std('oak', 'oak', .8, { color: new THREE.Color(.62, .44, .30) });
  M.plank = std('plank', 'plank', 1.2, { color: new THREE.Color(.62, .57, .52), normalScale: n2(.55) }, { bakedSun: true, color: 'diffuseColor.rgb=mix(vec3(dot(diffuseColor.rgb,vec3(.3,.6,.1)))*vec3(1.10,.98,.86),diffuseColor.rgb,.55); diffuseColor.rgb=mix(vec3(.170,.145,.122),diffuseColor.rgb,.50)*(.80+.40*fbm3(vWP*vec3(1.3,1.3,.5))); float gW2=1.-smoothstep(.05,.40,vWP.y+.18*(n3(vWP*6.)-.5)); diffuseColor.rgb*=mix(1.,.45,gW2);', rough: 'roughnessFactor=mix(roughnessFactor,.25,gW2*.8);' });
  M.bark = std('bark', 'bark', .5, { color: new THREE.Color(.55, .42, .34) }); M.birch = std('birch', 'bark', .5, { color: new THREE.Color(1.5, 1.42, 1.32) });
  M.terracotta = std('terracotta', 'terracotta', .5); M.rope = std('rope', 'fabric', .06, { color: new THREE.Color(.42, .34, .22) });
  M.lead = std('lead', null, 1, { color: new THREE.Color(.17, .19, .22), roughness: .52, metalness: .55 }); M.iron = std('iron', null, 1, { color: new THREE.Color(.045, .05, .055), roughness: .5, metalness: .4 });
  M.gold = std('gold', 'gold', .6, { metalness: 1, color: new THREE.Color(1.05, .86, .58) }, { rough: 'roughnessFactor=clamp(roughnessFactor*1.05,.16,1.);' }); M.brass = std('brass', 'gold', .6, { metalness: 1, color: new THREE.Color(.82, .62, .36) }); M.bronze = std('bronze', 'gold', .6, { metalness: 1, color: new THREE.Color(.62, .44, .22) });
  M.rock = std('rock', 'rock', 8, { normalScale: n2(1.2) }, { bakedSun: false, ...wet, fragPars: (wet.fragPars || '') + 'float gMoss=0.;', normal: 'normal=normalize(mix(normal,normalize(normalize(vNormal)+.22*(viewMatrix*vec4(n3(vWP*7.)-.5,0.,n3(vWP*7.+31.)-.5,0.)).xyz),gMoss*.86));', color: '{ float b=fbm3(vWP*.5), up=smoothstep(.35,.85,vWN.y); vec3 mo=vec3(.16,.22,.07)*(.6+.9*fbm3(vWP*3.1)); float k=up*smoothstep(.42,.62,b+.12*gAO)*smoothstep(.7,2.2,vWP.y); float b2=fbm3(vWP*vec3(.16,.5,.16)+3.); diffuseColor.rgb*=mix(vec3(1.35,1.28,1.28),vec3(2.15,2.00,1.90),smoothstep(.34,.66,b2))*(.62+.76*b); diffuseColor.rgb*=mix(vec3(1.),vec3(.80,.90,.74),smoothstep(.5,.75,fbm3(vWP*1.3+9.))*.6); diffuseColor.rgb=mix(diffuseColor.rgb,mo,k*.95); gMoss=k; }' });
  M.leaf = std('leaf', null, 1, { ...leafy, color: new THREE.Color(.155, .205, .075) }, LEAF(.55)); M.needle = std('needle', null, 1, { ...leafy, roughness: .7, color: new THREE.Color(.060, .098, .058) }, LEAF(.25)); M.reed = std('reed', null, 1, { ...leafy, color: new THREE.Color(.36, .36, .17) }, { bakedSun: true, ...LEAF(.6) });
  M.petal = std('petal', null, 1, { ...leafy, color: new THREE.Color(.88, .80, .78) }, LEAF(.5)); M.pad = std('pad', null, 1, { side: THREE.DoubleSide, roughness: .34, color: new THREE.Color(.20, .30, .115) }, { bakedSun: true });
  M.swan = std('swan', null, 1, { roughness: .62, color: new THREE.Color(.84, .82, .80), side: THREE.DoubleSide }, { bakedSun: true, ...LEAF(.12) }); M.hull = std('hull', null, 1, { roughness: .30, color: new THREE.Color(.12, .27, .30) }, { bakedSun: true });
  M.wax = std('wax', null, 1, { roughness: .5, color: new THREE.Color(.85, .80, .68) }, { emissive: 'totalEmissiveRadiance+=vec3(1.,.42,.12)*litAt(vTint.w)*.9;' });
  M.lotus = std('lotus', null, 1, { roughness: .42, side: THREE.DoubleSide, color: new THREE.Color(.86, .62, .66) }, { bakedSun: true, ...LEAF(.5), emissive: '{ float r=vUvL.y; totalEmissiveRadiance+=mix(vec3(1.9,.62,.22),vec3(1.1,.26,.20),smoothstep(.1,.6,r))*(1.-.55*smoothstep(.2,.65,r))*litAt(vTint.w)*(.94+.06*sin(uTime*7.+vTint.w*40.)); }', vertPars: 'varying vec2 vUvL;', vert: 'vUvL=uv;', fragPars: 'varying vec2 vUvL;' });
  const glow = (name, e, o = {}) => patch(new THREE.MeshStandardMaterial({ name, color: 0x000000, roughness: 1, ...o.p }), { key: name, noRidge: true, emissive: `{ float on=litAt(vTint.w); ${e} }`, ...o });
  M.flame = glow('flame', 'if(on<.01) discard; totalEmissiveRadiance+=vec3(1.,.55,.18)*on*26.*(.9+.1*sin(uTime*9.+vWP.x*3.));');
  M.room = glow('room', 'float k=vTint.r; totalEmissiveRadiance+=mix(vec3(1.,.36,.09),vec3(1.,.50,.17),k)*(.030+on*k*k*mix(6.4,3.6,uDawn))*(.97+.03*sin(uTime*5.+vTint.w*90.));', { p: { side: THREE.DoubleSide } });
  M.curtain = std('curtain', 'fabric', .06, { side: THREE.DoubleSide }, { emissive: 'totalEmissiveRadiance+=vTint.rgb*vec3(1.15,.86,.42)*litAt(vTint.w);' });
  const pane = (name, op, extra, p = {}) => patch(new THREE.MeshStandardMaterial({ name, color: 0x05070a, roughness: .06, metalness: 0, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, ...p }), { key: name, noRidge: false, premul: true, ...extra, end: `{ float f=pow(1.-abs(dot(normal,normalize(vViewPosition))),5.)*.9+.08; outgoingLight=reflectedLight.directSpecular*.35+reflectedLight.indirectSpecular*1.25+totalEmissiveRadiance; diffuseColor.a=clamp(f+${op},0.,1.); }` });
  M.wglass = pane('wglass', '.10', { normal: '{ vec2 c=floor(vWP.xy*2.3+vWP.zz*2.3); normal=normalize(normal+.030*vec3(h21(c)-.5,h21(c+7.)-.5,0.)); }' });
  M.lampglass = pane('lampglass', '.12', { emissive: 'totalEmissiveRadiance+=vec3(1.,.52,.17)*litAt(vTint.w)*2.6;' });
  M.stained = pane('stained', '.96', { noTint: true, vertPars: 'varying vec2 vUvS;', vert: 'vUvS=uv;', fragPars: 'varying vec2 vUvS; vec3 gGl=vec3(0.);', color: STAINED, emissive: 'totalEmissiveRadiance+=gGl*(litAt(vTint.w)*mix(3.4,1.15,uDawn)+.05);' }, { depthWrite: true });
  return M;
}
function LEAF(k) { return { light: `{ vec3 L=(viewMatrix*vec4(uSun,0.)).xyz; float b=max(0.,-dot(geometryNormal,L)); reflectedLight.directDiffuse+=gSunE*b*${k.toFixed(2)}*BRDF_Lambert(material.diffuseColor)*vec3(1.15,1.1,.6); }` }; }
/** leaded glass: a rose of petals in the wheel windows, tall panels of diamonds in the lancets */
const STAINED = /* glsl */`{ vec2 q=vUvS; vec3 cob=vec3(.05,.13,.62),tea=vec3(.05,.42,.50),rub=vec3(.80,.07,.09),gol=vec3(1.,.60,.14),vio=vec3(.36,.12,.55),pal=vec3(.55,.72,.85); vec3 k; float lead;
  { vec2 d=vec2(q.x*4.2+q.y*2.6,q.x*4.2-q.y*2.6), c=floor(d), f=abs(fract(d)-.5); float h=h21(c+3.); k=mix(cob,tea,smoothstep(.35,.85,h)); if(h<.10) k=vio; lead=smoothstep(.42,.47,max(f.x,f.y));                                    // a quiet ground of blues in small quarries
    vec2 m=vec2(abs(q.x)-(abs(q.x)>.20?.36:0.),mod(q.y+.1,.92)-.46); float r=length(m*vec2(1.,.8)); float s=atan(m.y,m.x); if(r<.27){ k=r<.10?gol:(mod(floor(s*6./3.14159),2.)<.5?rub:pal*.8); lead=max(smoothstep(.028,.012,abs(r-.10)),smoothstep(.10,.04,abs(fract(s*6./3.14159)-.5)*-1.+.5)*step(.10,r)); } lead=max(lead,smoothstep(.034,.014,abs(r-.27))); }   // ruby and gold roundels, one above another
  gGl=k*(.75+.5*h21(floor(q*9.)+11.))*(1.-lead*.92); diffuseColor.rgb=vec3(.01); }`;
