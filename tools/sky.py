"""Dawn clouds, ray-marched offline: rows of altocumulus, long stratus bars low over the ridges, combed cirrus above.
Stored as light and cover (R sun share, G skylight share, B cirrus share, A cover) so the page can colour them for any moment of the dawn.
Rows follow (elevation/90)^.55: most of the texture is spent near the horizon."""
import numpy as np, numba as nb, math, sys, os, time, json
from PIL import Image
OUT=sys.argv[1]; WID=int(sys.argv[2]) if len(sys.argv)>2 else 1024; HEI=WID//4
LT=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../src/light.json'))); SUN=np.array(LT['sun']); SUN[1]=.035; SUN/=np.linalg.norm(SUN)
@nb.njit(inline='always')
def h3(i,j,k):
    n=(i*374761393+j*668265263+k*1440662683)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.0
@nb.njit(fastmath=True)
def vn(x,y,z):
    i=math.floor(x);j=math.floor(y);k=math.floor(z);u=x-i;v=y-j;w=z-k;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);i=int(i);j=int(j);k=int(k)
    a=h3(i,j,k)*(1-u)+h3(i+1,j,k)*u;b=h3(i,j+1,k)*(1-u)+h3(i+1,j+1,k)*u;c=h3(i,j,k+1)*(1-u)+h3(i+1,j,k+1)*u;d=h3(i,j+1,k+1)*(1-u)+h3(i+1,j+1,k+1)*u
    return (a*(1-v)+b*v)*(1-w)+(c*(1-v)+d*v)*w
@nb.njit(fastmath=True)
def fb(x,y,z,o):
    a=.5;s=0.;t=0.
    for i in range(o):
        s+=a*vn(x,y,z);t+=a;a*=.5; x,y,z=(.36*x+.48*y-.80*z)*2.03+11.3,(-.80*x+.60*y)*2.03+5.7,(.48*x+.64*y+.60*z)*2.03+3.1
    return s/t
def sm(a,b,x): t=min(1.,max(0.,(x-a)/(b-a))); return t*t*(3-2*t)
sm=nb.njit(sm)
# deck A: altocumulus 3000-3700 m, in rows across the wind   deck B: stratus bars 1500-1900 m far out
@nb.njit(fastmath=True)
def dA(x,y,z,o):
    h=(y-3000.)/700.
    if h<0 or h>1: return 0.
    u=x*.83+z*.56; v=-x*.56+z*.83; w=fb(u/5200.,.3,v/5200.,3); cov=fb(u/9500.+3.7,1.1,v/6800.+1.9,3)-.50+.20*(fb(u/26000.+.4,5.,v/26000.+7.3,2)-.5)*2; row=.5+.5*math.sin((v+(w-.5)*3600.)/620.*2*math.pi*.5); cov=cov*3.3+.42+.22*(row-.5)
    if cov<=0: return 0.
    top=.35+.65*min(1.,cov); 
    if h>top: return 0.
    e=min(1.,cov)*min(1.,h*3.2)*(1-(h/top)**2.6); b=fb(u/1250.,y/640.,v/1000.,o+2); w2=1.-abs(2.*vn(u/420.+7.,y/300.,v/380.)-1.); return min(1.,max(0.,e*1.42-(1.-b)*1.22-w2*.14+.10)*3.6)*.0088
@nb.njit(fastmath=True)
def dB(x,y,z,o):
    h=(y-1500.)/420.
    if h<0 or h>1: return 0.
    d=math.hypot(x,z)
    if d<8500.: return 0.
    u=x*.95+z*.30; v=-x*.30+z*.95; cov=(fb(u/15000.+8.3,2.,v/4200.+3.1,4)-.555)*5.2*sm(8500.,13000.,d)
    if cov<=0: return 0.
    top=.3+.7*min(1.,cov)
    if h>top: return 0.
    e=min(1.,cov)*min(1.,h*3.5)*(1-(h/top)**2.4); b=fb(u/1500.,y/330.,v/900.,o+2); return min(1.,max(0.,e*1.45-(1.-b)*.80)*2.6)*.0060
@nb.njit(fastmath=True)
def march(dx,dy,dz,S,B0,B1,deck,jt,g):
    t0=B0/dy; t1=min(B1/dy,70000.)
    if t1<=t0: return 0.,0.,1.
    n=int(70+90*min(1.,(t1-t0)/12000.)); ds=(t1-t0)/n; T=1.;L=0.;A=0.
    for i in range(n):
        s=t0+(i+jt)*ds; x,y,z=dx*s,dy*s,dz*s; d=dA(x,y,z,6) if deck==0 else dB(x,y,z,6)
        if d>0:
            od=0.; l=90.
            for q in range(5): xx=l*(1.6**q-.4); od+=(dA(x+S[0]*xx,y+S[1]*xx,z+S[2]*xx,4) if deck==0 else dB(x+S[0]*xx,y+S[1]*xx,z+S[2]*xx,4))*l*(1.6**q)*.75
            hh=(y-B0)/(B1-B0); ph=.55+.9*g**4+1.3*g**14; be=math.exp(-od*.60)+.30*math.exp(-od*.12); a2=1-math.exp(-d*ds); L+=T*a2*be*ph*(1-.5*math.exp(-d*260.)); A+=T*a2*(.34+.80*hh); T*=1-a2
            if T<.01: break
    return L,A,T
@nb.njit(parallel=True,fastmath=True)
def render(W,H,S):
    o=np.zeros((H,W,4),np.float32); hl=math.hypot(S[0],S[2])
    for r in nb.prange(H):
        el=math.radians(90.)*((r+.5)/H)**(1/.55); ce=math.cos(el); dy=math.sin(el)
        for c in range(W):
            ph=(c+.5)/W*2*math.pi-math.pi; dx=math.sin(ph)*ce; dz=math.cos(ph)*ce; g=max(0.,dx*S[0]+dy*S[1]+dz*S[2]); jt=h3(r*7+3,c*13,5)
            if dy<.004: continue
            LA,AA,TA=march(dx,dy,dz,S,3000.,3700.,0,jt,g); LB,AB,TB=march(dx,dy,dz,S,1500.,1920.,1,jt,g)
            k=8200./(dy+.05); x=dx*k; z=dz*k; wx=fb(x/11000.,1.,z/11000.,3)*6500.; u=(x*.72+z*.69+wx)/8200.; v=(-x*.69+z*.72)/1500.; f=fb(u,v*.5,2.2,6); m=fb(x/16000.+2.,3.,z/16000.+5.,3); ci=min(.62,max(0.,f-.49)*2.6*sm(.42,.62,m))*min(1.,dy*7)
            # B is the nearer deck low down: B over A over cirrus; distance bleaches both
            fa=1-math.exp(-3300./dy/60000.); L=LB+TB*(LA*(1-fa*.45)+TA*ci*(.75+.6*g**4)); A=AB+TB*(AA+TA*ci*.62); T=TB*TA*(1-ci); fd=sm(.004,.030,dy); a=(1-T)*fd; o[r,c,0]=L/max(1-T,1e-4); o[r,c,1]=A/max(1-T,1e-4); o[r,c,2]=TB*TA*ci/max(1-T,1e-4); o[r,c,3]=a
    return o
if __name__=='__main__':
    t=time.time(); o=render(WID,HEI,SUN); print(o.shape,round(time.time()-t,1),'s cover',o[...,3].mean(),'max',o.max((0,1))); os.makedirs(OUT,exist_ok=True)
    a=np.clip(np.stack([np.sqrt(o[...,0]/3.),o[...,1]/1.1,o[...,2],o[...,3]],-1),0,1); m=o[...,3:]>1e-3; fill=a[...,:3][m[...,0]].mean(0); a[...,:3]=np.where(m,a[...,:3],fill); im=Image.fromarray((a*255+.5).astype(np.uint8),'RGBA'); im.save(OUT+'/clouds.webp',quality=88,alpha_quality=92,method=4,exact=True); print(os.path.getsize(OUT+'/clouds.webp')//1024,'KB')
    if len(sys.argv)>3:
        L=o[...,:1]*np.array([1.0,.62,.42])*.9+o[...,1:2]*np.array([.36,.34,.52])*.8; r=((np.arange(HEI)+.5)/HEI)[:,None,None]; sky=np.array([.75,.55,.62])*(1-r)**2+np.array([.22,.30,.62])*(1-(1-r)**2); c=sky*(1-o[...,3:])+L*o[...,3:]; Image.fromarray((np.clip(1-np.exp(-c*1.4),0,1)[::-1]**(1/2.2)*255).astype(np.uint8)).save(sys.argv[3])
