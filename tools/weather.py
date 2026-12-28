"""Second pass over the eroded mountains: no face steeper than rock can stand, then ribs and couloirs cut down every face.
python3 weather.py <work>  (keeps the first version as sim_raw.npy)"""
import numpy as np, numba as nb, cv2, sys, os, math, time
from landform import *
@nb.njit(cache=True)
def _env(h,k,d,sgn):
    """lower (sgn=1) or upper (sgn=-1) envelope of slope k: two chamfer sweeps, repeated"""
    n=h.shape[0]; g=h*sgn; q=d*math.sqrt(2)
    for _ in range(2):
        for y in range(1,n-1):
            for x in range(1,n-1):
                s=k[y,x]; v=g[y,x]; v=min(v,g[y-1,x]+s*d,g[y,x-1]+s*d,g[y-1,x-1]+s*q,g[y-1,x+1]+s*q); g[y,x]=v
        for y in range(n-2,0,-1):
            for x in range(n-2,0,-1):
                s=k[y,x]; v=g[y,x]; v=min(v,g[y+1,x]+s*d,g[y,x+1]+s*d,g[y+1,x+1]+s*q,g[y+1,x-1]+s*q); g[y,x]=v
    return g*sgn
@nb.njit(parallel=True,cache=True)
def _ribs(gx,gz,cell,f,seed,oh,ox,oz):
    """one octave of gullies: cosine stripes that run down the local fall line, blended from jittered cells"""
    n=gx.shape[0]
    for j in nb.prange(n):
        for i in range(n):
            a=gx[j,i]; b=gz[j,i]; L=math.sqrt(a*a+b*b)+1e-5; sx=-b/L; sz=a/L; px=i*cell*f; pz=j*cell*f; ix=math.floor(px); iz=math.floor(pz); c=0.; s=0.; w=0.
            for dz in range(-1,3):
                for dx in range(-1,3):
                    X=ix+dx; Z=iz+dz; h=(X*374761393+Z*668265263+seed*974634777)&0x7fffffff; h=((h^(h>>13))*1274126177)&0x7fffffff; u=(h&1023)/1023.; v=((h>>10)&1023)/1023.; ex=px-X-u*.9; ez=pz-Z-v*.9; r=ex*ex+ez*ez; g=math.exp(-r*2.2); ph=(ex*sx+ez*sz)*6.2831853*1.15; c+=math.cos(ph)*g; s+=math.sin(ph)*g; w+=g
            m=math.sqrt(c*c+s*s)+1e-6; k=min(1.,m/w*2.6); c=c/m*k; s=s/m*k; oh[j,i]=c; ox[j,i]=-s*sx*f*6.2831853*1.15; oz[j,i]=-s*sz*f*6.2831853*1.15
def main(W):
    t=time.time(); p=f'{W}/sim_4096.npy'; r=f'{W}/sim_raw.npy'
    if not os.path.exists(r): np.save(r,np.load(p))
    H=np.load(r).astype(np.float64); n=H.shape[0]; d=SIZE/n; x,z=coords(n); k=1.28+.62*ss(.30,.72,fbm(x/900,z/900,3,81)*.5+.5)+.25*fbm(x/220,z/220,3,82)
    lo=_env(H.copy(),k,d,1.); hi=_env(H.copy(),k,d,-1.); S=.5*(lo+hi); print('relaxed',round(time.time()-t,1),'max',S.max(),flush=True); S=cv2.GaussianBlur(S,(0,0),1.2)
    m=ss(260,620,S)
    G=cv2.GaussianBlur(S,(0,0),7); gz,gx=np.gradient(G,d); st=np.hypot(gx,gz); add=np.zeros_like(S); gx=gx.astype(np.float64); gz=gz.astype(np.float64); fade=1.
    for o,(wl,amp) in enumerate([(330,40),(165,21),(84,10.5),(43,4.8),(23,2.0)]):
        h=np.zeros_like(S); ox=np.zeros_like(S); oz=np.zeros_like(S); _ribs(gx,gz,d,1./wl,o+3,h,ox,oz); a=amp*ss(.30,1.05,st)*fade; sh=(1-np.abs(h))*2-1 if o==9 else h; add+=a*sh; gx+=a*ox*.9; gz+=a*oz*.9; fade=fade*(.55+.45*ss(-.6,.6,h))
    S=np.where(H>0,S*m+H*(1-m)+add*m,H); np.save(p,S.astype(np.float32)); gz,gx=np.gradient(S,d); g=np.hypot(gx,gz); print('slope pct',np.percentile(g[S>600],[10,50,90,99,99.9]).round(2),'max',S.max().round(),round(time.time()-t,1),flush=True)
    sun=np.array([-.86,.32,.4852]); sun/=np.linalg.norm(sun); L=1/np.sqrt(1+g*g); sh=np.clip((-gx*sun[0]+sun[1]-gz*sun[2])*L,0,1); cv2.imwrite(f'{W}/hill.png',(sh[100:1500,1000:3000]*255).astype(np.uint8))
main(sys.argv[1])
