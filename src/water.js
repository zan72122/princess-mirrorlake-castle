import * as THREE from 'three';
import { ENV } from './light.js';
import { NOISE, SKY, AIR, SHL, RIDGE } from './air.js';
import { FOGQ, WATER } from './mat.js';
export const NR = 20;
/** rings that grow with distance: one triangle never reaches from under the eye to the horizon, where depth would lose its precision */
function disc(n = 40, R = [0, 3, 8, 18, 38, 75, 140, 250, 440, 780, 1350, 2400]) { const p = [], ix = []; R.forEach((r, j) => { for (let i = 0; i < n; i++) { const a = i / n * 6.2832; p.push(Math.cos(a) * r, 0, Math.sin(a) * r); if (j) { const k = (i + 1) % n, A = (j - 1) * n; ix.push(A + i, A + k, A + n + i, A + k, A + n + k, A + n + i); } } }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g; }
/** The lake: a second camera below the surface draws the real scene, ripples bend and stretch what it saw */
export class Lake {
  constructor(geo, depthTex, q) {
    this.q = q; this.rings = Array.from({ length: NR }, () => new THREE.Vector4(0, 0, -99, 0)); this.ringP = Array.from({ length: NR }, () => new THREE.Vector4(2, 1.5, 4, 0)); this.ri = 0; this.cam = new THREE.PerspectiveCamera(); this.M = new THREE.Matrix4();
    this.u = { ...ENV, tRef: { value: null }, uRefM: { value: this.M }, tBed: { value: depthTex }, uRing: { value: this.rings }, uRingP: { value: this.ringP }, uFov: { value: new THREE.Vector3() }, uRes: { value: new THREE.Vector2() }, uHer: { value: new THREE.Vector2(0, -9999) }, uGlow: { value: 1 } };
    this.mat = new THREE.ShaderMaterial({ name: 'water', uniforms: this.u, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, depthWrite: true,
      vertexShader: 'varying vec3 vWP; void main(){ vWP=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(vWP,1.); }',
      fragmentShader: /* glsl */`varying vec3 vWP; uniform sampler2D tRef,tBed; uniform mat4 uRefM; uniform vec4 uRing[${NR}],uRingP[${NR}]; uniform vec3 uFov,uSunCol; uniform vec2 uRes,uHer; uniform float uTime,uGlow; ${NOISE}${SKY}${SHL}${AIR(...FOGQ.frag)}${RIDGE}${WATER}
vec3 noised(vec2 x){ vec2 i=floor(x),f=fract(x),u=f*f*f*(f*(f*6.-15.)+10.),du=30.*f*f*(f*(f-2.)+1.); float a=h21(i),b=h21(i+vec2(1,0)),c=h21(i+vec2(0,1)),d=h21(i+vec2(1,1)); return vec3(a+(b-a)*u.x+(c-a)*u.y+(a-b-c+d)*u.x*u.y,du*(vec2(b-a,c-a)+(a-b-c+d)*u.yx)); }
void main(){
  vec3 P=vWP, Vv=cameraPosition-P; float D=length(Vv); vec3 V=Vv/D; vec2 x=P.xz; float t=uTime;
  // where a breath of air has touched the lake its skin is ruffled; everywhere else it is glass
  vec2 w=x+26.*vec2(n2(x*.011+3.),n2(x*.012+9.)); float ruf=smoothstep(.535,.70,fbm2(vec2(w.x*.0031,w.y*.0135)+vec2(t*.0016,2.3))); ruf*=smoothstep(90.,300.,length((x-vec2(2.,60.))*vec2(1.,.55)))*.92*smoothstep(.10,.30,V.y); 
  float px=D/(uRes.y*.9)*(1./max(.03,V.y));                                                                                                    // footprint of a pixel along the view: ripples finer than that turn into blur
  vec2 g=vec2(0.); float a=.0040, f=.55, sp=.35, rough=0.; mat2 R=mat2(.80,.60,-.60,.80), A=mat2(1.); float amp=mix(.20,2.6,ruf);
  for(int i=0;i<5;i++){ A=R*A; vec2 q=A*x; float k=1.-smoothstep(.16,.60,px*f); if(k>0.){ vec3 n=noised(q*f+vec2(t*sp*f,float(i)*17.)); g+=k*(n.yz*A)*a*amp*f; } rough+=(1.-k)*a*f*amp; f*=2.03; a*=.60; sp*=.82; }
  float calm=mix(.05,1.,smoothstep(.66,1.95,length(x-uHer)));                                                                                  // where cloth touches water the picture and the thing meet, so nothing may slide there
  float crest=0., rw=0.; for(int i=0;i<${NR};i++){ vec4 r=uRing[i], p=uRingP[i]; float age=t-r.z; if(r.w<=0.||age<0.||age>p.z*3.) continue; vec2 o=x-r.xy; float d=length(o); float e=(d-age*p.x)/p.y; if(abs(e)>3.2) continue; float env=exp(-e*e)*r.w*exp(-age/p.z); g+=calm*o/max(d,.05)*env*cos(e*5.2)*min(1.,2.2*p.y/max(px,1e-3)); crest+=p.w*env*max(0.,cos(e*5.2)); rw+=env; }
  vec2 vh=normalize(V.xz), sd=vec2(-vh.y,vh.x); float al=dot(g,vh), sl=dot(g,sd); float nv=max(V.y,.0015); 
  vec4 pr=uRefM*vec4(P,1.); vec2 uv=pr.xy/pr.w; float s=rough*.80+.0003+calm*min(rw,.03)*.16; vec2 du=vec2(sl*2.*nv/uFov.x,al*2./uFov.y); float sv=s*2./uFov.y; float near=smoothstep(0.,.05,1.-abs(uv.y*2.-1.));
  vec3 rf=vec3(0.); float ws=0.; float lod=log2(max(1.,sv*uRes.y*.42)); for(int i=0;i<5;i++){ float o=(float(i)-2.)*.5; float k=exp(-o*o*1.6); vec2 c=uv+du+vec2(0.,-(o+.35*ruf)*sv); c=clamp(c,vec2(.001),vec2(.999)); vec3 z=textureLod(tRef,c,lod).rgb; k/=1.+.06*max(z.r,max(z.g,z.b)); rf+=z*k; ws+=k; } rf/=ws;
  float cs=clamp(nv+abs(al)*.35+s*.9,0.,1.), F=.02+.98*pow(1.-cs,5.); F=max(F,.50+.40*F); F=mix(F,F*.90,ruf);
  vec2 qx=abs(x); float dep=16., dh=16.; if(max(qx.x,qx.y)<1499.){ float b=textureLod(tBed,(x+1500.)/3000.,0.).r; dep=b*b*16.; vec2 dir=-V.xz/max(V.y,.05); float gp=dep; for(int i=1;i<=8;i++){ float rd=float(i)*.55; b=textureLod(tBed,(x+dir*rd+1500.)/3000.,0.).r; float gn=b*b*16.-rd; if(gn<=0.){ dh=rd-.55+.55*gp/max(gp-gn,1e-3); break; } gp=gn; } } float sl2=dep*(1.+.7/max(.25,V.y)); vec3 T,I; aerial(cameraPosition,P,T,I); vec3 am=skyLight(vec3(0.,1.,0.))/3.14159;
  vec3 body=lakeBody(dep,am,uSunCol); float bt=exp(-sl2*.42)*(1.-smoothstep(1.4,3.6,dh))*(1.-smoothstep(1300.,1499.,max(qx.x,qx.y))); bt=mix(bt,1.,lakeNear(D));                                          // close by, everything under water already carries its own depth
  vec3 col=F*rf*mix(vec3(1.),vec3(.965,.985,1.0),.6)+(1.-F)*(1.-bt)*(body*T+I); float edge=1.-smoothstep(.0,.05,dep); float alpha=1.-(1.-F)*bt; col+=vec3(1.,.62,.24)*crest*uGlow*T; col*=1.-edge*.35;
  { vec3 S=uSun, H=normalize(V+S); vec2 dl=-H.xz/max(H.y,.02)-g; float s2=rough*rough*2.+.00036+.0012*ruf, nl=max(S.y,.02); float Dn=exp(-dot(dl,dl)/(2.*s2))/(6.2832*s2); float Fs=.02+.98*pow(1.-max(0.,dot(V,H)),5.);          // the sun does not lie on the water as a disc: each ripple hands on a piece of it
    float gl=Dn*Fs/(4.*max(nv,nl)*max(nl,.05)); float lp=log2(max(px,.02)*3.), fp=floor(lp), q0=exp2(-fp); vec2 xr=mat2(.8,.6,-.6,.8)*x; float gn=mix(n2(xr*q0+t*.9)*n2(x*q0*1.7-t*.7),n2(xr*q0*.5+t*.9)*n2(x*q0*.85-t*.7),lp-fp);          // facets that happen to face the sun, always a few pixels large
    float k=gl*nl*3.14159*ridgeSun(P+vec3(0.,1.,0.)); float cov=.70*smoothstep(-6.,8.,log2(k+1e-4)), sp=smoothstep(1.-cov-.10,1.-cov+.16,smoothstep(.02,.52,gn)); float lk=log2(k+1e-4); col+=uSunCol*(.20*pow(smoothstep(-9.,6.,lk),2.)+4.5*sp*smoothstep(-5.5,2.,lk))*T; }
  gl_FragColor=vec4(min(col,vec3(40.)),alpha); }` });
    this.mesh = new THREE.Mesh(geo, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.mesh.userData.water = true;
    this.bed = new THREE.Mesh(disc(), new THREE.ShaderMaterial({ name: 'deep', uniforms: this.u, vertexShader: 'varying vec3 vWP; void main(){ vWP=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(vWP,1.); }',
      fragmentShader: `varying vec3 vWP; uniform vec3 uSunCol; ${NOISE}${SKY}${SHL}${WATER} void main(){ gl_FragColor=vec4(lakeBody(6.5,skyLight(vec3(0.,1.,0.))/3.14159,uSunCol),1.); }` })); this.bed.position.y = -6.5; this.bed.frustumCulled = false; this.bed.userData.noDepth = true; this.bed.name = 'deep';
  }
  /** speed m/s, width of the wave packet m, life s, glow */
  ring(x, z, amp, speed = 1.7, width = .55, life = 2.6, glow = 0, t = ENV.uTime.value) { const i = this.ri = (this.ri + 1) % NR; this.rings[i].set(x, z, t, amp); this.ringP[i].set(speed, width, life, glow); }
  clear() { this.rings.forEach(r => r.set(0, 0, -99, 0)); }
  size(w, h) { const k = this.q.refl; this.rt?.dispose(); this.rt = new THREE.WebGLRenderTarget(Math.floor(w * k), Math.floor(h * k), { type: THREE.HalfFloatType, samples: this.q.msaa > 2 ? 4 : 0, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.u.tRef.value = this.rt.texture; this.u.uRes.value.set(w, h); }
  render(r, scene, cam) {
    const c = this.cam, p = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), f = new THREE.Vector3(0, 0, -1).transformDirection(cam.matrixWorld), up = new THREE.Vector3(0, 1, 0).transformDirection(cam.matrixWorld); if (this.her) this.u.uHer.value.set(this.her.x, this.her.z); if (p.y < .02) return;
    c.position.set(p.x, -p.y, p.z); c.up.set(up.x, -up.y, up.z); c.lookAt(p.x + f.x, -p.y - f.y, p.z + f.z); c.near = cam.near; c.far = cam.far; c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrixInverse.copy(cam.projectionMatrixInverse); c.updateMatrixWorld(); c.matrixWorldInverse.copy(c.matrixWorld).invert();
    this.M.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); this.u.uFov.value.set(2 / cam.projectionMatrix.elements[0], 2 / cam.projectionMatrix.elements[5], 0);
    const t = r.getRenderTarget(); this.mesh.visible = false; this.bed.visible = false; this.bed.position.x = p.x; this.bed.position.z = p.z; ENV.uMirror.value = 1; r.setRenderTarget(this.rt); r.clear(); r.render(scene, c); r.setRenderTarget(t); ENV.uMirror.value = 0; this.mesh.visible = this.bed.visible = true;
  }
}
