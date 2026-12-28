"""Mountains grown by erosion, not by noise: uplift under hand-placed ranges, rivers cut them (implicit stream-power
law on a drainage tree), hillslopes relax to their stable angle. Everything drains to the lake at y = 0.
World: metres, +x right, +z toward the south shore. Far domain 24 km square, near domain 3 km square."""
import numpy as np, numba as nb, math, sys, os, time
X0,Z0,SIZE=-12000.,-16000.,24000.          # far domain origin and side
NX0,NZ0,NSIZE=-1500.,-1500.,3000.          # near domain

# ------------------------------------------------------------------ design: ranges (x, z, crest height, radius) in metres
PEAKS=np.array([
 # second layer: forested shoulders either side of the northern arm of the lake
 (-2500,-1900,640,1250),(-1500,-2900,560,900),(-3500,-900,520,1100),(2300,-1500,740,1200),(1250,-2750,600,850),(3400,-500,820,1200),
 # third layer: rock and first snow
 (-4700,-4300,1450,1500),(-2700,-5000,1250,1300),(300,-5500,1050,1300),(2900,-4900,1420,1500),(5200,-3600,1500,1500),(-6900,-3000,1500,1700),
 # fourth layer: the white peaks
 (-1500,-8300,2520,1700),(-4600,-7900,2050,1800),(-8300,-7200,2150,2000),(1700,-8600,2050,1700),(4700,-7700,2250,1900),(8000,-6300,2300,2200),
 # fifth layer: pale crest behind everything
 (-9000,-12500,2800,2500),(-5200,-12900,3150,2300),(-1700,-13600,2900,2200),(2400,-13300,3250,2300),(6400,-12400,3000,2500),(10200,-10800,2900,2500),
 # east wall
 (4600,900,1150,1300),(7600,-900,1950,2100),(6200,3600,1500,1700),(10300,2200,2200,2300),
 # south: hills first, one long ridge behind
 (900,3300,430,900),(-1100,3800,380,900),(2600,4700,980,1400),(-900,6200,820,1500),(1600,7300,1350,1600),(-4300,7300,900,1500),
 # west: kept low toward the sunrise, higher away from it
 (-6200,600,620,1300),(-9200,-1500,1500,2100),(-10500,2200,520,1500),(-7300,6400,420,1600),(-10300,7300,650,1800)],float)

def _hash(ix,iy,s):
    h=(ix*374761393+iy*668265263+s*1274126177)&0xffffffff; h=((h^(h>>13))*1274126177)&0xffffffff; return ((h^(h>>16))&0xffffffff)/4294967295.
def vn(x,y,s):
    i=np.floor(x).astype(np.int64); j=np.floor(y).astype(np.int64); u=x-i; v=y-j; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10)
    return ((_hash(i,j,s)*(1-u)+_hash(i+1,j,s)*u)*(1-v)+(_hash(i,j+1,s)*(1-u)+_hash(i+1,j+1,s)*u)*v)*2-1
def fbm(x,y,o,s,g=.5):
    a=1.;t=0.;r=0.
    for k in range(o): r=r+a*vn(x,y,s+k*31); t+=a; a*=g; x,y=(x*1.62+y*1.18+3.1,-x*1.18+y*1.62+7.7)
    return r/t
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def envelope(x,z):
    """how high the crest may reach here"""
    wx=x+fbm(x/1900,z/1900,3,5)*520; wz=z+fbm(x/1900,z/1900,3,6)*520; s=0
    for px,pz,h,r in PEAKS: d=np.hypot(wx-px,(wz-pz)); s=s+(h*np.exp(-(d/r)**2*.85))**3
    return s**(1/3)
def lake(x,z):
    """signed field, > 0 inside the lake (metres to the shore, roughly)"""
    w=fbm(x/420,z/420,4,11)*95+fbm(x/90,z/90,3,12)*16; q=lambda cx,cz,rx,rz,a=0.: (1-np.hypot(((x-cx)*math.cos(a)+(z-cz)*math.sin(a))/rx,(-(x-cx)*math.sin(a)+(z-cz)*math.cos(a))/rz))*min(rx,rz)
    main=q(-150,170,960,560); west=q(-1050,420,1100,330,-.35); north=q(-230,-900,330,1150,.16); far=q(-120,-2050,260,900,-.12); m=np.maximum(np.maximum(main,west),np.maximum(north,far)); m=m+w
    spurL=-q(-640,-560,360,150,-.38)+0; spurR=-q(560,-470,330,150,.42); m=np.minimum(m,np.minimum(spurL+w*.5,spurR+w*.5))
    cape=-q(118,700,128,66,.42); m=np.minimum(m,cape+w*.22)
    head=-q(470,-52,292,84,.05); m=np.minimum(m,head+w*.30); return m

# ------------------------------------------------------------------ river network
@nb.njit(cache=True)
def fill_and_order(h,base,n,rng):
    """priority flood with an epsilon gradient; returns receiver of each cell and the pop order (downstream first)"""
    N=n*n; rec=np.full(N,-1,np.int32); order=np.empty(N,np.int32); done=np.zeros(N,np.uint8); hf=h.copy(); heap_k=np.empty(N,np.float64); heap_i=np.empty(N,np.int32); m=0
    def _():pass
    for c in range(N):
        i=c//n;j=c%n
        if base[c] or i==0 or j==0 or i==n-1 or j==n-1:
            done[c]=1; k=m; m+=1; key=h[c]
            while k>0:
                p=(k-1)>>1
                if heap_k[p]<=key: break
                heap_k[k]=heap_k[p]; heap_i[k]=heap_i[p]; k=p
            heap_k[k]=key; heap_i[k]=c; rec[c]=c
    cnt=0
    while m>0:
        c=heap_i[0]; key0=heap_k[0]; m-=1; key=heap_k[m]; it=heap_i[m]; k=0
        while True:
            l=2*k+1
            if l>=m: break
            if l+1<m and heap_k[l+1]<heap_k[l]: l+=1
            if heap_k[l]>=key: break
            heap_k[k]=heap_k[l]; heap_i[k]=heap_i[l]; k=l
        heap_k[k]=key; heap_i[k]=it
        order[cnt]=c; cnt+=1; i=c//n;j=c%n
        for di in range(-1,2):
            for dj in range(-1,2):
                if di==0 and dj==0: continue
                a=i+di;b=j+dj
                if a<0 or b<0 or a>=n or b>=n: continue
                q=a*n+b
                if done[q]: continue
                done[q]=1; v=max(h[q],hf[c]+1e-4); hf[q]=v; rec[q]=c; k=m; m+=1
                while k>0:
                    p=(k-1)>>1
                    if heap_k[p]<=v: break
                    heap_k[k]=heap_k[p]; heap_i[k]=heap_i[p]; k=p
                heap_k[k]=v; heap_i[k]=q
    # steepest descent receiver on the filled surface
    for c in range(N):
        if rec[c]==c: continue
        i=c//n;j=c%n; best=0.; r=rec[c]
        for di in range(-1,2):
            for dj in range(-1,2):
                if di==0 and dj==0: continue
                a=i+di;b=j+dj
                if a<0 or b<0 or a>=n or b>=n: continue
                q=a*n+b; s=(hf[c]-hf[q])/(1.41421356 if di*dj!=0 else 1.)*(1.+.30*rng[(c*7+di*3+dj)%len(rng)])
                if s>best: best=s; r=q
        rec[c]=r
    return rec,order,hf
@nb.njit(cache=True)
def stack_order(rec,n):
    N=n*n; nd=np.zeros(N+1,np.int32)
    for c in range(N):
        if rec[c]!=c: nd[rec[c]+1]+=1
    for c in range(N): nd[c+1]+=nd[c]
    pos=nd[:-1].copy(); don=np.empty(N,np.int32)
    for c in range(N):
        if rec[c]!=c: don[pos[rec[c]]]=c; pos[rec[c]]+=1
    st=np.empty(N,np.int32); tmp=np.empty(N,np.int32); k=0
    for c in range(N):
        if rec[c]==c:
            m=1; tmp[0]=c
            while m>0:
                m-=1; x=tmp[m]; st[k]=x; k+=1
                for q in range(nd[x],nd[x+1]): tmp[m]=don[q]; m+=1
    return st,k
@nb.njit(cache=True)
def erode(h,U,rec,st,n,dx,dt,K,mexp,maxs):
    N=n*n; A=np.full(N,dx*dx)
    for q in range(N-1,-1,-1):
        c=st[q]
        if rec[c]!=c: A[rec[c]]+=A[c]
    for q in range(N):
        c=st[q]; r=rec[c]
        if r==c: continue
        i=c//n;j=c%n;ri=r//n;rj=r%n; L=dx*(1.41421356 if (i!=ri and j!=rj) else 1.); f=K[c]*dt*A[c]**mexp/L; v=(h[c]+U[c]*dt+f*h[r])/(1+f); lim=h[r]+maxs[c]*L; h[c]=min(v,lim)
    return A
@nb.njit(parallel=True,cache=True)
def creep(h,base,n,k):
    o=h.copy()
    for i in nb.prange(1,n-1):
        for j in range(1,n-1):
            if base[i,j]: continue
            o[i,j]=h[i,j]+k*(h[i-1,j]+h[i+1,j]+h[i,j-1]+h[i,j+1]-4*h[i,j])
    return o
def up(a,n):
    import cv2; return cv2.resize(a.astype(np.float32),(n,n),interpolation=cv2.INTER_CUBIC).astype(np.float64)
def coords(n,x0=X0,z0=Z0,s=SIZE): g=(np.arange(n)+.5)/n*s; return np.meshgrid(x0+g,z0+g)
def bend(x,z):
    """the rivers are computed on a curved sheet, so no valley can line up with the grid"""
    k=ss(500,2200,np.hypot(x,z)); return x+k*(fbm(x/2600,z/2600,2,71)*520+fbm(x/800,z/800,2,73)*110), z+k*(fbm(x/2600,z/2600,2,72)*520+fbm(x/800,z/800,2,74)*110)
def unbend(x,z):
    a,b=x,z
    for _ in range(12): p,q=bend(a,b); a=a+(x-p)*.8; b=b+(z-q)*.8
    return a,b
def grow(final=2048,verbose=True):
    h=None; rng=np.random.default_rng(3)
    for n,steps,dt in ((256,160,1.),(512,110,.7),(1024,50,.35),(2048,20,.18))[:{256:1,512:2,1024:3,2048:4}[final]]:
        t0=time.time(); x,z=bend(*coords(n)); E=envelope(x,z); L=lake(x,z); base=(L>0); dx=SIZE/n
        if h is None: h=E*.15+rng.random((n,n))*4
        else: h=np.maximum(up(h,n),0)+fbm(x/160,z/160,3,21)*np.minimum(E*.03,9)*(~base)
        h[base]=0; shore=ss(0,-260,L); U=(E*.00026*(1+(E/1500)**1.35)*(.30+.70*shore)*(1+.35*fbm(x/1500,z/1500,3,33))).ravel(); hard=1+.55*fbm(x/700,z/2100,4,31); K=(.0062*np.clip(hard,.5,1.7)).ravel()
        ms=np.clip(.58+.75*ss(700,2300,E)+.35*fbm(x/500,z/500,3,41),.42,1.9).ravel(); b=base.ravel()
        for s in range(steps):
            jit=rng.random(9973); hr=h.ravel(); rec,order,hf=fill_and_order(hr,b,n,jit); st,k=stack_order(rec,n); hr=hf.copy(); erode(hr,U,rec,st,n,dx,dt*70,K,.46,ms); h=hr.reshape(n,n); h[base]=0; h=creep(h,base,n,.035 if n<2048 else .02)
        if verbose: print(n,'max',round(h.max()),'time',round(time.time()-t0,1),flush=True)
    return h
def settle(h):
    """pull the grown relief to the designed crest line without touching its valleys"""
    import cv2; n=h.shape[0]; x,z=coords(n); a,b=unbend(x,z); h=np.maximum(cv2.remap(h.astype(np.float32),((a-X0)/SIZE*n-.5).astype(np.float32),((b-Z0)/SIZE*n-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0); E=envelope(x,z); k=int(1500/SIZE*n)|1; m=cv2.dilate(h.astype(np.float32),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))); m=cv2.GaussianBlur(m,(0,0),k*.6); g=cv2.GaussianBlur(E.astype(np.float32),(0,0),k*.35); return h*np.clip(g/np.maximum(m,20),.25,2.2)
def refine(h,steps=7):
    """the same rivers once more at 5.9 m, so gullies stay sharp at the skyline"""
    n=4096; rng=np.random.default_rng(8); x,z=coords(n); E=envelope(x,z); base=lake(x,z)>0; dx=SIZE/n; h=np.maximum(up(h,n),0)+fbm(x/55,z/55,3,81)*np.minimum(E*.006,7)*(~base); h[base]=0
    U=np.zeros(n*n); K=(.0052*np.clip(1+.6*fbm(x/260,z/760,4,31),.45,1.8)).ravel(); ms=np.clip(.62+.85*ss(700,2300,E)+.45*fbm(x/300,z/300,3,41),.45,2.3).ravel(); b=base.ravel()
    for s in range(steps): hr=h.ravel(); rec,order,hf=fill_and_order(hr,b,n,rng.random(9973)); st,k=stack_order(rec,n); hr=hf.copy(); erode(hr,U,rec,st,n,dx,9.,K,.46,ms); h=hr.reshape(n,n); h[base]=0
    return creep(h,base,n,.03)
if __name__=='__main__':
    W=sys.argv[1]; os.makedirs(W,exist_ok=True); n=int(sys.argv[2]) if len(sys.argv)>2 else 2048; t=time.time(); h=settle(grow(n))
    if n==2048: h=refine(h); print('refined',round(time.time()-t))
    np.save(f'{W}/sim_{h.shape[0]}.npy',h.astype(np.float32))
