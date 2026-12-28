import * as THREE from 'three';
import { patch } from './mat.js';
/** Mountains, woods and shore. Shape comes from the mesh, relief below mesh size from object-space normal maps, grain from textures whose scale follows distance. */
export function landMaterial(tex, land) {
  const u = { tFarN: { value: land.far_n }, tNearN: { value: land.near_n }, tRockC: { value: tex.rock_c }, tRockN: { value: tex.rock_n }, tGrain: { value: tex.trim_n }, tShade: { value: land.shade } };
  const m = new THREE.MeshStandardMaterial({ name: 'land', color: 0xffffff, roughness: .95, metalness: 0 });
  return patch(m, { key: 'land', noTint: true, noRidge: true, ridgeFrag: true, fragAir: true, uniforms: u,
    fragPars: /* glsl */`uniform sampler2D tFarN,tNearN,tRockC,tRockN,tGrain,tShade; vec3 gN=vec3(0.,1.,0.); float gSky=1.,gRo=.95;
vec2 gx(vec2 p){ return p; }
float seg(vec2 p,vec2 a,vec2 b){ vec2 d=b-a,q=p-a; return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.)); }
float track(vec2 p){ return min(min(seg(p,vec2(183.,-30.),vec2(262.,-46.)),seg(p,vec2(262.,-46.),vec2(296.,-47.))),min(seg(p,vec2(296.,-47.),vec2(340.,-33.)),seg(p,vec2(340.,-33.),vec2(410.,-30.)))); }               // the cart track from the bridge head into the wood
void grain(vec2 p,float sc,float k,out vec3 c,out vec2 n){ vec2 a=p/sc, b=p/(sc*2.); c=mix(texture2D(tRockC,a).rgb,texture2D(tRockC,b).rgb,k); n=mix(texture2D(tRockN,a).xy,texture2D(tRockN,b).xy,k)*2.-1.; }`,
    color: /* glsl */`
{ vec2 xz=vWP.xz, q=abs(xz); float D=length(vWP-cameraPosition), kn=smoothstep(1480.,1400.,max(q.x,q.y)); vec3 nf=texture2D(tFarN,(xz-vec2(-12000.,-16000.))/24000.).xyz*2.-1.; if(kn>0.) nf=mix(nf,texture2D(tNearN,(xz+1500.)/3000.).xyz*2.-1.,kn); vec3 N=normalize(nf); vec4 mp=landMap(xz);
  float y=vWP.y, l=log2(max(D,14.)/14.), fl=floor(l), k=l-fl, sc=1.6*exp2(fl);                                                             // grain keeps its size on screen: no tiling far away, no blur near by
  vec3 ca,cb; vec2 na,nb; vec2 pv=abs(N.x)>abs(N.z)?vec2(vWP.z,y):vec2(vWP.x,y); float steep=smoothstep(.80,.55,N.y); grain(xz,sc,k,ca,na); grain(pv,sc,k,cb,nb); { float g=mix(fbm2(xz/sc*2.6),fbm2(xz/sc*1.3),k); g+=.55*(mix(n2(xz/sc*9.),n2(xz/sc*4.5),k)-.5); ca=vec3(.36)*(.16+1.60*g); na=mix(texture2D(tGrain,xz/sc*.8).xy,texture2D(tGrain,xz/sc*.4).xy,k)*2.-1.; na*=1.9; }          // rock has beds, soil and scree do not
  float bare=smoothstep(.64,.46,N.y); vec3 rc=mix(ca,cb,bare); vec2 rn=mix(na,nb,bare);
  float f1=fbm2(xz*.0031), f2=fbm2(xz*.021+f1*3.), f3=fbm2(xz*.0009+4.), lum=dot(rc,vec3(.33))/.36; float dl=smoothstep(140.,700.,D); lum=mix(lum,.86+.34*(f2-.45)+.30*(fbm2(xz*.06+f1*4.)-.5),dl*steep*.96+dl*.35); 
  vec3 T1=normalize(cross(N,vec3(0.,0.,1.))), B1=cross(T1,N); float amp=mix(.35,.95,steep)*(1.-smoothstep(3000.,9000.,D)*.7)*(1.-.92*dl*steep); vec3 Nd=normalize(N+(T1*rn.x+B1*rn.y)*amp*.8);
  vec3 bed=mix(vec3(.205,.185,.180),vec3(.285,.235,.205),smoothstep(.35,.70,fbm2(vec2(y*.011+f1*2.5,f3*2.)))); vec3 rock=bed*(.45+.62*lum)*(.80+.45*f2); rock=mix(rock,rock*vec3(.27,.29,.37)*(.62+.75*lum),smoothstep(700.,1500.,y));
  vec3 grass=mix(vec3(.052,.074,.024),mix(vec3(.105,.108,.036),vec3(.150,.112,.050),smoothstep(.45,.75,f1)),smoothstep(.35,.72,f2+.25*(f1-.5)))*(.62+.55*lum); vec3 scree=vec3(.27,.245,.225)*(.5+.6*lum); float al=smoothstep(1000.,1450.,y+260.*(f1-.5));
  float turf=smoothstep(.52,.70,Nd.y+.18*(f2-.5))*(1.-al), mead=smoothstep(.60,.76,N.y+.30*(f2-.45)); vec3 c=mix(rock,mix(scree,grass,mix(mead,1.,smoothstep(420.,240.,y)*.85)),turf);
  float fo=mp.b, cn=fbm2(xz*.10); vec3 wood=mix(vec3(.020,.034,.021),vec3(.045,.058,.026),smoothstep(.42,.75,fbm2(xz*.012)))*(.55+.95*cn); float fw=smoothstep(.12,.55,fo); c=mix(c,wood,fw*mix(.80,.96,smoothstep(1500.,4200.,D)));
  if(xz.x>180.&&xz.x<420.&&xz.y>-60.&&xz.y<-16.){ float wob=(fbm2(xz*.10)-.5)*1.1+(fbm2(xz*.55)-.5)*.7, td=track(xz)+wob*.55, on=(1.-smoothstep(1.55,2.35,td+.5*(f2-.5)))*(1.-smoothstep(360.,410.,xz.x)); float rut=smoothstep(.42,.12,abs(td-.78)), mid=smoothstep(.50,.18,td)*smoothstep(.36,.60,fbm2(xz*1.7)); vec3 soil=mix(vec3(.205,.150,.100),vec3(.285,.225,.160),fbm2(xz*.8))*(.50+.62*lum); soil*=1.-.46*rut; c=mix(c,mix(soil,c,mid*.75),on); }
  float gully=clamp((.86-mp.g)*2.2,-.25,.75); float ny=N.y+.35*(Nd.y-N.y)+.10*gully+.10*(f2-.5)+.05*(lum-1.); float sn=smoothstep(1000.,1620.,y+520.*(f1-.45)+260.*gully+140.*(f2-.5)); sn*=smoothstep(mix(.64,.53,smoothstep(1100.,2300.,y)),mix(.74,.63,smoothstep(1100.,2300.,y)),ny); sn*=1.-fw; c=mix(c,vec3(.80,.835,.90)*(.93+.07*lum),sn); Nd=normalize(mix(Nd,N,sn*.72));
  float sh=1.-smoothstep(.25,1.9,y+.9*(f2-.5)); vec3 peb=mix(vec3(.20,.175,.150),vec3(.30,.26,.215),f2)*(.45+.7*lum); c=mix(c,peb,sh*(1.-steep*.5)*smoothstep(-6.,.2,y)); float wt=1.-smoothstep(.03,.30+.25*f2,y); c*=mix(1.,.46,wt); if(y<0.) c=mix(c,vec3(.075,.085,.060)*(.5+.8*lum),smoothstep(0.,-3.,y));
  gN=Nd; gRo=mix(mix(.96,.62,sn),.28,wt*.8); gSky=mp.g*mp.g*mix(1.,.62+.38*cn,fw); gAO=gSky; gCav=mix(1.,.55+.45*clamp(lum,0.,1.3),.6*(1.-sn)); diffuseColor.rgb=c; gSunV=ridgeSun(vWP+vec3(0.,1.,0.))*smoothstep(260.,820.,length(xz-vec2(285.,-4700.)))*mix(1.,.45+.75*cn,fw); { vec2 e=abs(xz); if(max(e.x,e.y)<1490.) gSunV*=mix(1.,texture2D(tShade,(xz+1500.)/3000.).r,smoothstep(.02,.12,uSunTan)); } }`,
    rough: 'roughnessFactor=gRo;',
    normalBegin: 'vec3 normal=normalize((viewMatrix*vec4(gN,0.)).xyz); vec3 nonPerturbedNormal=normal; float faceDirection=1.;',
    ambient: 'am+=uSunColF*3.14159*vec3(.075,.062,.050)*gSunV*(1.-gN.y*.6)*gSky;',
    light: 'reflectedLight.indirectSpecular*=.0; reflectedLight.directSpecular*=.35;',
  });
}
