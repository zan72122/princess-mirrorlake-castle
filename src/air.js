/** GLSL shared by everything that is seen through air: sky, haze, fog pools, sunrise shadow of the mountains */
export const NOISE = /* glsl */`
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float n2(vec2 x){ vec2 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm2(vec2 p){ float s=n2(p)*.5; p=mat2(.8,.6,-.6,.8)*p*2.03+7.1; s+=n2(p)*.26; p=mat2(.8,.6,-.6,.8)*p*2.05+3.7; s+=n2(p)*.15; p=mat2(.8,.6,-.6,.8)*p*2.01+9.2; return s+n2(p)*.09; }
float n3(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm3(vec3 p){ return n3(p)*.5+n3(p*2.03+7.1)*.27+n3(p*4.1+3.3)*.15+n3(p*8.3)*.08; }
`;
export const SKY = /* glsl */`
uniform vec3 uSun; uniform vec2 uSunH; uniform vec3 uSky[9];
vec3 skyBase(vec3 d,float glow){
  float az=dot(normalize(d.xz+vec2(1e-6,0.)),uSunH)*.5+.5, w=pow(az,1.7), y=max(d.y,0.), t=sqrt(y);
  vec3 hor=mix(uSky[3],uSky[4],w)+uSky[5]*exp(-(d.y-.13)*(d.y-.13)*100.)*(1.-w), mid=mix(uSky[1],uSky[2],w);
  vec3 c=mix(mix(hor,mid,smoothstep(0.,.46,t)),uSky[0],smoothstep(.30,1.,t)); float g=max(0.,dot(d,uSun));
  return c+uSky[6]*(pow(g,5.)*.22+pow(g,28.)*.55+pow(g,220.)*1.6*glow);
}`;
/** nk = number of shells, ratio = growth: shells sit at fixed distances from the eye, so nothing swims or bands when it moves */
export const AIR = (nk, first, ratio) => /* glsl */`
uniform sampler2D tFogA,tFogL; uniform vec4 uFogD,uFogH; uniform float uFogK,uSunTan; uniform vec3 uFogShade,uFogSun,uHaze,uHazeB;
const vec4 FY=vec4(2.5,205.,590.,1110.);
vec2 airUV(vec2 xz){ return (xz-vec2(-12000.,-16000.))/24000.; }
vec4 colI(float y){ float a=abs(y); vec4 s=tanh(clamp((a-FY)/uFogH,-8.,8.))+tanh(clamp(FY/uFogH,-8.,8.)); return y<0.?-s:s; }              // the lake mirrors the air too: density is a function of |y|
void aerial(vec3 ro,vec3 wp,out vec3 T,out vec3 I){
  vec3 d=wp-ro; float L=length(d); d/=max(L,1e-3); T=vec3(1.); I=vec3(0.); float mu=max(0.,dot(d,uSun)), back=max(0.,-dot(d,uSun)), ph=.62+1.10*pow(mu,4.)+1.6*pow(mu,24.)+.18*back*back; vec3 hz=skyBase(normalize(vec3(d.x,.05,d.z)),0.), air=mix(uHaze,hz,.10+.38*pow(mu,3.));
  float s0=0.,s1=${first.toFixed(1)}; vec4 a0=textureLod(tFogA,airUV(ro.xz),0.), l0=textureLod(tFogL,airUV(ro.xz),0.); float y0=ro.y; vec4 c0=colI(y0);
  for(int i=0;i<${nk};i++){ float s=min(s1,L), ds=s-s0; vec3 p=ro+d*s; vec2 q=airUV(ro.xz+d.xz*s1); vec2 qe=min(q,1.-q); float e1=ds/(s1-s0)*smoothstep(.005,.05,min(qe.x,qe.y)); vec4 a1=mix(a0,textureLod(tFogA,q,0.),e1), l1=mix(l0,textureLod(tFogL,q,0.),e1);          // read at the shell, not at the surface: the air in front of two neighbouring pixels is then the same air
    float dy=p.y-y0; vec4 c1=colI(p.y), r=(abs(vec4(p.y+y0)*.5)-FY)/uFogH, e=1./cosh(clamp(r,-9.,9.)); 
    vec4 col=mix(e*e*ds,uFogH*(c1-c0)*ds/(abs(dy)<1e-4?1e-4:dy),smoothstep(.02,.10,abs(dy)/uFogH));               // exact through a thin sheet, plain product when the ray runs level inside it
    vec4 od=max(vec4(0.),(a0+a1)*.7*uFogD*uFogK*col), lit=smoothstep(-.022,.022,uSunTan-(l0+l1)*.25); float of=dot(od,vec4(1.)); vec3 fc=uFogShade+uFogSun*ph*(dot(od*vec4(1.,.62,.50,.42),lit)/max(of,1e-6));
    vec3 oa=uHazeB*ds*exp(-abs(p.y+y0)*.5/750.)*mix(.34,1.02,smoothstep(500.,5200.,(s0+s)*.5)); float low=smoothstep(-.03,.03,uSunTan-dot(l0+l1,vec4(.0625))*1.); vec3 ac=air*(.72+.28*low); vec3 ot=oa+of, st=1.-exp(-ot); I+=T*st*(oa*ac+of*fc)/max(ot,vec3(1e-7)); T*=1.-st;
    if(s1>=L) break; s0=s; s1*=${ratio.toFixed(3)}; a0=a1; l0=l1; y0=p.y; c0=c1; }
}`;
export const CLOUDS = /* glsl */`
uniform sampler2D tClouds;
vec3 skyFull(vec3 d,float disc){
  vec3 c=skyBase(d,1.); float el=asin(clamp(d.y,0.,1.)); vec2 uv=vec2(atan(d.x,d.z)/6.2831853+.5,pow(max(el/1.5707963,1e-5),.55));
  vec2 dx=dFdx(uv),dy=dFdy(uv); if(abs(dx.x)>.5) dx.x-=sign(dx.x); if(abs(dy.x)>.5) dy.x-=sign(dy.x); vec4 k=textureGrad(tClouds,uv,dx,dy); float az=dot(normalize(d.xz+1e-6),uSunH)*.5+.5;
  vec3 lit=mix(uSky[7]*vec3(1.02,.86,.96),uSky[7],az), kc=lit*k.r*k.r*3.*(.92+.22*az)+uSky[8]*k.g*1.05; float a=k.a*smoothstep(.0,.012,d.y);
  if(a>.004){ vec2 q=d.xz/(d.y+.05)*11.; q=vec2(q.x*.83+q.y*.56,(q.y*.83-q.x*.56)*1.7); float w=1.-smoothstep(.22,.75,length(fwidth(q))); if(w>0.){ float e=(fbm2(q)*.62+fbm2(q*3.1+7.)*.38-.5)*w; a=clamp(a+e*3.9*a*(1.-a),0.,1.); kc*=1.+e*.66; } }                       // torn edges and soft lumps finer than the picture of the clouds can hold
  c=mix(c,kc,a*.94);
  float g=dot(d,uSun); float q=max(0.,2.-2.*g); c+=uSky[6]*disc*(26.*exp(-q/1.1e-4)+2.4*exp(-q/8.e-4)+.5*exp(-q/6.e-3))*(1.-a*.9); return c; }`;
/** sunlight that clears the skyline: the horizon map stores the tangent of the ridge seen toward the sun */
export const RIDGE = /* glsl */`
uniform sampler2D tFarM,tNearM; 
vec4 landMap(vec2 xz){ vec2 q=abs(xz); float k=smoothstep(1480.,1400.,max(q.x,q.y)); vec4 f=textureLod(tFarM,(xz-vec2(-12000.,-16000.))/24000.,0.); return k>0.?mix(f,textureLod(tNearM,(xz+1500.)/3000.,0.),k):f; }
float ridgeSun(vec3 p){ float h=landMap(p.xz).r*.5-max(0.,p.y)/3400.; return smoothstep(-.010,.012,uSunTan-h); }`;
export const SHL = /* glsl */`
uniform vec3 uSH[9];
vec3 skyLight(vec3 n){ return max(vec3(0.),uSH[0]*.886227+uSH[1]*(1.023328*n.y)+uSH[2]*(1.023328*n.z)+uSH[3]*(1.023328*n.x)+uSH[4]*(.858086*n.x*n.y)+uSH[5]*(.858086*n.y*n.z)+uSH[6]*(.743125*n.z*n.z-.247708)+uSH[7]*(.858086*n.x*n.z)+uSH[8]*(.429043*(n.x*n.x-n.y*n.y))); }`;
