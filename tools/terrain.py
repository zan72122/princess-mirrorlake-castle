"""Height fields -> everything the page needs to know about the land: near-shore relief, sunrise horizon, sky visibility,
forest and snow cover, fog pools. Output: numpy arrays in <work>, textures in public/assets/land."""
import numpy as np, numba as nb, cv2, math, sys, os, time
from landform import *
SUN=np.array([-.8600,.1580,.4852]); SUN/=np.linalg.norm(SUN)                                   # direction to the sun at full sunrise
AZ=math.atan2(SUN[2],SUN[0])
def samp(a,x,z,dom):
    if x.shape[-1]>30000: n=x.size; m=(n+4095)//4096*4096; f=lambda q: np.pad(q.reshape(-1),(0,m-n),mode='edge').reshape(-1,4096); return samp(a,f(x),f(z),dom).reshape(-1)[:n].reshape(x.shape)
    x0,z0,s=dom; n=a.shape[0]; return cv2.remap(a.astype(np.float32),((x-x0)/s*n-.5).astype(np.float32),((z-z0)/s*n-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
FAR=(X0,Z0,SIZE); NEAR=(NX0,NZ0,NSIZE)
@nb.njit(parallel=True,cache=True)
def _sweep(L,d,out):
    """per row: tangent of the highest horizon looking toward +column, by an upper hull kept on a stack"""
    m,n=L.shape
    for r in nb.prange(m):
        sx=np.empty(n,np.int32); k=0
        for c in range(n-1,-1,-1):
            h=L[r,c]
            while k>1:
                a=sx[k-1]; b=sx[k-2]
                if (L[r,a]-h)*(b-c)<=(L[r,b]-h)*(a-c): k-=1
                else: break
            out[r,c]=(L[r,sx[k-1]]-h)/((sx[k-1]-c)*d) if k>0 else 0.
            sx[k]=c; k+=1
def horizon(h,dom,az):
    """tan(elevation) of the terrain skyline seen from every cell toward azimuth az (atan2(z,x))"""
    n=h.shape[0]; m=int(n*1.4143)+2; c,s=math.cos(az),math.sin(az); u=(np.arange(m)-m/2+.5); X,Y=np.meshgrid(u,u); mx=(X*c-Y*s+n/2-.5).astype(np.float32); my=(X*s+Y*c+n/2-.5).astype(np.float32)
    L=cv2.remap(h.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0).astype(np.float64); O=np.zeros_like(L); _sweep(L,dom[2]/n,O)
    i,j=np.meshgrid(np.arange(n)-n/2+.5,np.arange(n)-n/2+.5); qx=(i*c+j*s+m/2-.5).astype(np.float32); qy=(-i*s+j*c+m/2-.5).astype(np.float32); return cv2.remap(O.astype(np.float32),qx,qy,cv2.INTER_LINEAR)
def skyview(h,dom,k=16):
    v=0
    for a in np.arange(k)*2*math.pi/k: t=np.maximum(horizon(h,dom,a),0); v=v+1/(1+t*t)
    return (v/k).astype(np.float32)
def normals(h,cell): gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3,scale=1/(8*cell)); gz=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3,scale=1/(8*cell)); L=np.sqrt(gx*gx+gz*gz+1); return -gx/L,1/L,-gz/L
# ------------------------------------------------------------------ near relief: headlands, shore, lake bed
def ridge(x,z,ax,az,bx,bz,h,w):
    dx,dz=bx-ax,bz-az; t=np.clip(((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz),0,1); d=np.hypot(x-ax-dx*t,z-az-dz*t); return h*np.exp(-(d/w)**2*1.4)*(.45+.55*t)
def nearland(F,n=3072):
    x,z=coords(n,*NEAR); L=lake(x,z); h=samp(F,x,z,FAR); fade=ss(1480,1150,np.maximum(np.abs(x),np.abs(z)))
    n1=fbm(x/170,z/170,5,51); n2=fbm(x/38,z/38,5,52); rg=1-np.abs(fbm(x/60,z/60,5,53))*2
    bump=ridge(x,z,-430,-520,-1250,-640,150,230)+ridge(x,z,390,-430,1150,-560,185,240)+ridge(x,z,255,-46,1050,-60,92,150)+ridge(x,z,60,690,420,860,30,120)+ridge(x,z,-900,820,200,1050,38,260)+ridge(x,z,-1300,-150,-1500,-300,120,260)
    land=ss(0,-95,L); cliff=ss(.0,.45,fbm(x/210,z/210,3,54)); s=h+bump*(1+.35*n1)*land+(ss(0,-26,L)*(2.2+7*cliff)+n2*2.6*land+(rg-.5)*3.0*land)*fade
    def seg(ax,az,bx,bz): dx,dz=bx-ax,bz-az; t=np.clip(((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz),0,1); return np.hypot(x-ax-dx*t,z-az-dz*t),t
    q,t=seg(187.,-30.2,262.,-46.); rd=8.35+4*t; e=np.maximum(q-5.5+n2*1.5,0); s=np.where(q<60,np.maximum(np.minimum(s,rd+np.maximum(q-4,0)*1.1),rd-e*.95),s); L=np.where((q<18)&(s>0),np.minimum(L,-1.),L)      # causeway where the bridge lands
    q,t=seg(45.,652.,112.,752.); rd=1.0+3.4*t; e=np.maximum(q-3.,0); s=np.where(q<60,np.maximum(np.minimum(s,rd+e*.30),rd-e*.05-.02*np.maximum(q-14,0)),s); L=np.minimum(L,q-15-16*t+n1*9+n2*3)                 # low headland that carries the pier
    dry=np.maximum(s,np.minimum(-L*.05,.6)+.02); d=np.maximum(L,0); bed=-(np.minimum(d*.16,1.4)+np.maximum(d-9,0)*.30); bed=np.maximum(bed,-15+n2*1.2)+n2*.35*ss(2,12,d); return np.where(L>0,np.minimum(bed,-.02),dry).astype(np.float32),L.astype(np.float32)
def height(F,N,x,z):
    k=ss(1470,1380,np.maximum(np.abs(x),np.abs(z))); return samp(F,x,z,FAR)*(1-k)+samp(N,np.clip(x,-1499,1499),np.clip(z,-1499,1499),NEAR)*k
# ------------------------------------------------------------------ what the visitor can ever see
@nb.njit(parallel=True,cache=True)
def _seen(h,n,x0,z0,cell,vx,vy,vz,out,na):
    for q in nb.prange(na):
        a=q*2*math.pi/na; dx=math.cos(a); dz=math.sin(a); r=cell; top=-9.
        while r<27000.:
            i=int((vx+dx*r-x0)/cell); j=int((vz+dz*r-z0)/cell)
            if i<0 or j<0 or i>=n or j>=n: break
            t=(h[j,i]-vy)/r
            if t>=top-.004: out[j,i]=1
            if t>top: top=t
            r+=cell*.9
def viewshed(H,dom):
    n=H.shape[0]; out=np.zeros((n,n),np.uint8); V=[(R*math.cos(a),y,R*math.sin(a)*.8+60) for R,y in ((60,90),(330,20),(330,170),(650,25),(650,260),(820,120)) for a in np.arange(10)*math.tau/10]
    for v in V: _seen(H,n,dom[0],dom[1],dom[2]/n,*v,out,int(n*3.2))
    return cv2.dilate(out,np.ones((5,5),np.uint8))
# ------------------------------------------------------------------ meshes: equal error per degree of view, not per metre
def polar_mesh(F,N,seen,W):
    import fast_simplification as fs, multiprocessing as mp
    na=3200; k=math.tau/na; r0=95.; nr=int(math.log(15800/r0)/k)
    def sector(s,ns):
        a=np.arange(s*na//ns,(s+1)*na//ns+1)*k; lr=math.log(r0)+np.arange(nr+1)*k; A,R=np.meshgrid(a,lr); r=np.exp(R); x=np.cos(A)*r; z=np.sin(A)*r; keep=(np.abs(x+0)<11950)&(z>-15950)&(z<7950); y=height(F,N,x,z); vs=samp(seen.astype(np.float32),x,z,FAR)>.2; ok=keep&(y>-9.); vs=vs|((y<1.)&(r<1000))
        m,c=A.shape; i,j=np.meshgrid(np.arange(m-1),np.arange(c-1),indexing='ij'); v=(i*c+j); q=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:]&(vs[:-1,:-1]|vs[1:,1:]); v=v[q]; f=np.vstack([np.c_[v,v+c,v+c+1],np.c_[v,v+c+1,v+1]]); P=np.c_[A.ravel(),R.ravel(),(y/r).ravel()]; u,inv=np.unique(f,return_inverse=True); P=P[u]; f=inv.reshape(-1,3)
        return P,f
    jobs=8; 
    global _sector; _sector=sector
    with mp.get_context('fork').Pool(4) as p: S=p.map(_run,[(s,jobs) for s in range(jobs)],chunksize=1)
    return S
def _run(a):
    import fast_simplification as fs
    P,f=_sector(*a); n0=len(f); want=105000 if a[0] in (1,2) else 52000; t=min(.95,max(.0,1-want/max(n0,1))); o=P.mean(0); V,G=fs.simplify(((P-o)*1000).astype(np.float32),f.astype(np.int32),target_reduction=t,agg=5); V=V.astype(float)/1000+o; r=np.exp(V[:,1]); return np.c_[np.cos(V[:,0])*r,V[:,2]*r,np.sin(V[:,0])*r],G,n0
# ------------------------------------------------------------------ fog pools
def fogmaps(F,n=512):
    x,z=coords(n); g=cv2.resize(F,(n,n),interpolation=cv2.INTER_AREA); low=cv2.GaussianBlur(g,(0,0),3.2); r=np.hypot(x,z); w=lambda s,sx,sz,o: fbm(x/sx+fbm(x/1700,z/1700,2,s+7)*.7,z/sz,o,s)
    a=ss(150,20,low)*np.clip(.55+1.1*w(91,900,520,4),0,1.3)*(.16+.84*ss(330,900,np.hypot(x,(z-40)*1.0))); north=np.exp(-((x+260)/420)**2-((z+1500)/1000)**2)*.7; a=a+north*(.6+.8*w(95,500,300,3))
    b=ss(-.30,.42,w(101,2300,620,5))*ss(520,60,low)*ss(700,1700,r); c=ss(-.22,.46,w(111,3000,800,5))*ss(1000,250,low)*ss(1700,3300,r); d=ss(-.12,.5,w(121,4200,1100,5))*ss(1900,600,low)*ss(3800,6500,r)
    Y=(45.,250.,610.,1120.); L=[]
    for y in Y: q=np.maximum(cv2.resize(F,(2048,2048),interpolation=cv2.INTER_AREA),0); L.append(cv2.resize(lifted(q,y),(n,n),interpolation=cv2.INTER_AREA))
    return np.stack([a,b,c,d],-1),np.stack(L,-1)
def lifted(h,y):
    """sunrise horizon for a sheet of fog hanging at height y"""
    n=h.shape[0]; m=int(n*1.4143)+2; c,s=math.cos(AZ),math.sin(AZ); u=(np.arange(m)-m/2+.5); X,Y=np.meshgrid(u,u); L=cv2.remap(h.astype(np.float32),(X*c-Y*s+n/2-.5).astype(np.float32),(X*s+Y*c+n/2-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0).astype(np.float64); O=np.zeros_like(L); _lift(L,y,SIZE/n,O); i,j=np.meshgrid(np.arange(n)-n/2+.5,np.arange(n)-n/2+.5); return cv2.remap(O.astype(np.float32),(i*c+j*s+m/2-.5).astype(np.float32),(-i*s+j*c+m/2-.5).astype(np.float32),cv2.INTER_LINEAR)
@nb.njit(parallel=True,cache=True)
def _lift(L,y,d,out):
    m,n=L.shape
    for r in nb.prange(m):
        for c in range(n):
            b=0.; h=max(y,L[r,c])
            for q in range(c+1,min(n,c+900)): b=max(b,(L[r,q]-h)/((q-c)*d))
            out[r,c]=b
# ------------------------------------------------------------------ cover and scatter
def forest(h,ny,x,z,L=None):
    f=ss(1180,820,h+fbm(x/420,z/420,4,61)*260)*ss(.62,.76,ny)*ss(1.2,3.2,h)*ss(-.42,-.12,fbm(x/310,z/310,4,62)+.10)
    lawn=np.exp(-((x-52)/66)**2-((z-690)/62)**2); return f*np.clip(1-lawn*1.7,0,1)
ROAD=[(150.,-29.),(183.,-30.),(262.,-46.),(296.,-47.),(340.,-33.),(410.,-30.)]                              # bridge head and the cart track into the wood; src/land.js draws the same line
def road_d(x,z):
    """distance to the track, and which stretch is nearest"""
    d=np.full(np.shape(x),1e9); w=np.zeros(np.shape(x),int)
    for i in range(len(ROAD)-1): (ax,az),(bx,bz)=ROAD[i],ROAD[i+1]; k=np.clip(((x-ax)*(bx-ax)+(z-az)*(bz-az))/((bx-ax)**2+(bz-az)**2),0,1); q=np.hypot(x-ax-k*(bx-ax),z-az-k*(bz-az)); w=np.where(q<d,i,w); d=np.minimum(d,q)
    return d,w
def scatter(F,N,seen,W):
    rng=np.random.default_rng(17); out=[]
    def pick(n,r0,r1,sp):
        a=rng.random(n)*math.tau; r=np.sqrt(rng.random(n)*(r1*r1-r0*r0)+r0*r0); x=np.cos(a)*r; z=np.sin(a)*r; o=np.full(n,1.); e=6.
        h=height(F,N,x[None],z[None])[0]; hx=height(F,N,x[None]+e,z[None])[0]; hz=height(F,N,x[None],z[None]+e)[0]; ny=1/np.sqrt(1+((hx-h)/e)**2+((hz-h)/e)**2); p=forest(h,ny,x,z); vis=samp(seen.astype(np.float32),x[None],z[None],FAR)[0]>.3; rd,ri=road_d(x,z); road=rd>np.where(ri<2,8.6,5.4); ok=(rng.random(n)<p)&vis&(np.hypot(x,z)>150)&road; x,z,h=x[ok],z[ok],h[ok]
        from scipy.spatial import cKDTree; t=cKDTree(np.c_[x,z]); kill=np.zeros(len(x),bool)
        for i,j in t.query_pairs(sp): 
            if not kill[i]: kill[j]=True
        return np.c_[x,h,z][~kill]
    A=pick(150000,150,1050,5.2); B=pick(90000,1050,1900,7.5); C=pick(120000,1900,4200,13.)
    # what grows and lies under and between the trees: bushes at the wood's edge and in drifts over the meadows, tufts and stones toward the shore
    n=640000; a=rng.random(n)*math.tau; r=np.sqrt(rng.random(n)*(900.**2-150.**2)+150.**2); x=np.cos(a)*r; z=np.sin(a)*r; e=3.; h=height(F,N,x[None],z[None])[0]; hx=height(F,N,x[None]+e,z[None])[0]; hz=height(F,N,x[None],z[None]+e)[0]; ny=1/np.sqrt(1+((hx-h)/e)**2+((hz-h)/e)**2); f=forest(h,ny,x,z)
    p=.06+.75*ss(.02,.35,f)*(1-ss(.55,.95,f))+.62*ss(.08,.42,fbm(x/34,z/34,3,71))+.45*np.exp(-((h-2.6)/1.8)**2); rd,_=road_d(x,z); ok=(rng.random(n)<p*ss(.50,.66,ny))&(h>1.1)&(h<520)&(samp(seen.astype(np.float32),x[None],z[None],FAR)[0]>.3)&(rd>3.2)&~((np.abs(x-45)<5)&(z>640)&(z<700)); x,z,h=x[ok],z[ok],h[ok]
    from scipy.spatial import cKDTree; kill=np.zeros(len(x),bool)
    for i,j in cKDTree(np.c_[x,z]).query_pairs(1.7):
        if not kill[i]: kill[j]=True
    D=np.c_[x,h,z][~kill]; dr=rng.random(len(D)); print('low growth',len(D))
    # thickets: bushes of all sizes grown together, thick in the drifts and at the wood's edge, single ones between
    n=64000; a=rng.random(n)*math.tau; r=np.sqrt(rng.random(n)*(900.**2-150.**2)+150.**2); cx=np.cos(a)*r; cz=np.sin(a)*r; R_=.4+6.2*rng.random(n)**2.4; f=forest(height(F,N,cx[None],cz[None])[0],np.ones(n),cx,cz); ok=rng.random(n)<.09+.80*ss(.10,.40,fbm(cx/60,cz/60,3,73))+.45*ss(.02,.3,f)*(1-ss(.6,.95,f)); cx,cz,R_=cx[ok],cz[ok],R_[ok]
    k=np.maximum(1,(R_**2*.62*rng.uniform(.7,1.2,len(R_))).astype(int)); i=np.repeat(np.arange(len(k)),k); a=rng.random(len(i))*math.tau; u=np.sqrt(rng.random(len(i))); x=cx[i]+np.cos(a)*u*R_[i]*1.25; z=cz[i]+np.sin(a)*u*R_[i]*.85; e=3.; h=height(F,N,x[None],z[None])[0]; hx=height(F,N,x[None]+e,z[None])[0]; hz=height(F,N,x[None],z[None]+e)[0]; ny=1/np.sqrt(1+((hx-h)/e)**2+((hz-h)/e)**2); rd,_=road_d(x,z)
    ok=(ny>.60)&(h>1.6)&(h<520)&(samp(seen.astype(np.float32),x[None],z[None],FAR)[0]>.3)&(rd>4.2)&~((np.abs(x-45)<7)&(z>640)&(z<700)); big=np.clip((1-u)*.9+rng.uniform(-.25,.25,len(u)),0,.999)*np.clip(R_[i]/3.,.45,1)          # tall in the middle of a thicket, low at its edge
    q=(np.floor(big*389)+rng.uniform(.82,.98,len(big)))/389; D=np.vstack([D,np.c_[x,h,z][ok]]); dr=np.r_[dr,np.clip(q[ok],0,.9999)]; print('with thickets',len(D)); return A,B,C,np.c_[D,dr]
def low_kind(h,r):
    """what stands at a low place, and how large: the same rule as in src/trees.js (2 bush, 3 tuft, 4 stone)"""
    r=np.round(r*65535)/65535; low=np.exp(-np.maximum(0,h-2)/5); t=r*389%1; k=np.where(t<.16+.30*low,4,np.where(t<.52+.25*low,3,2)); return k,np.where(k==4,.35+1.5*r**3,np.where(k==3,.8+.7*r,.75+2.1*r*r))
def shade(A,N,OUT,D=None):
    """the long shadows of single trees over meadow and shore: skyline with the trees standing on the ground, minus the skyline without them"""
    n=3072; N0=np.maximum(N,0).astype(np.float32); c=NSIZE/n; T_=np.zeros_like(N0); i=np.round((A[:,0]-NX0)/c-.5).astype(int); j=np.round((A[:,2]-NZ0)/c-.5).astype(int); ok=(i>4)&(j>4)&(i<n-5)&(j<n-5)
    for dx in range(-3,4):
        for dz in range(-3,4):
            q=math.hypot(dx,dz)*c
            if q<3.: np.maximum.at(T_,(j[ok]+dz,i[ok]+dx),np.float32(13.5*(1-q/3.3)))
    if D is not None:                                                                                        # bushes and stones cast theirs too
        k,s=low_kind(D[:,1],D[:,3]); ok=(k!=3)&(np.abs(D[:,0])<1480)&(np.abs(D[:,2])<1480); x,z,s,t=D[ok,0],D[ok,2],s[ok],np.where(k[ok]==2,.80,.55); i=np.floor((x-NX0)/c).astype(int); j=np.floor((z-NZ0)/c).astype(int)
        for dx in range(-3,4):
            for dz in range(-3,4): q=np.hypot(NX0+(i+dx+.5)*c-x,NZ0+(j+dz+.5)*c-z)/(s*.85); w=np.clip(1.15-q**2,0,1)**.5; np.maximum.at(T_,(j+dz,i+dx),np.float32(t*s*w))
    a=horizon(N0,NEAR,AZ); b=horizon(N0+T_,NEAR,AZ); s=SUN[1]/math.hypot(SUN[0],SUN[2]); k=ss(s-.012,s+.012,b)*(1-ss(s-.012,s+.012,a)); from PIL import Image
    im=cv2.resize(cv2.GaussianBlur(k.astype(np.float32),(0,0),.7),(2048,2048),interpolation=cv2.INTER_AREA); Image.fromarray((np.clip(1-im,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/shade.webp',quality=82,method=4); print('shade',os.path.getsize(f'{OUT}/shade.webp')//1024,'KB',float(im.mean()))
def save_rgb(a,path,q,size=None):
    from PIL import Image
    im=(np.clip(a,0,1)*255+.5).astype(np.uint8)
    if size: im=cv2.resize(im,(size,size),interpolation=cv2.INTER_AREA)
    Image.fromarray(im).save(path,quality=q,method=4,use_sharp_yuv=True); print(os.path.basename(path),os.path.getsize(path)//1024,'KB',flush=True)
def main(W,OUT):
    t0=time.time(); T=lambda s: print(s,round(time.time()-t0,1),flush=True); os.makedirs(OUT,exist_ok=True); F=np.load(f'{W}/sim_4096.npy'); N,L=nearland(F); np.save(f'{W}/near.npy',N); T('near')
    x,z=coords(4096); blend=ss(1470,1380,np.maximum(np.abs(x),np.abs(z))); H=F*(1-blend)+samp(N,np.clip(x,-1499,1499),np.clip(z,-1499,1499),NEAR)*blend; H=np.where(F<=0,np.minimum(H,F),H); np.save(f'{W}/far.npy',H.astype(np.float32))
    seen=viewshed(np.maximum(H,0),FAR); np.save(f'{W}/seen.npy',seen); T('seen %.3f'%seen.mean())
    # far maps
    H0=np.maximum(H,0).astype(np.float32); hor=horizon(H0,FAR,AZ); sv=skyview(cv2.resize(H0,(2048,2048),interpolation=cv2.INTER_AREA),FAR); T('far horizon')
    _,ny,_=normals(cv2.GaussianBlur(H0,(0,0),1.5),SIZE/4096); fo=forest(H0,ny,x,z); can=(fbm(x/13,z/13,2,63)*5.5+fbm(x/40,z/40,2,64)*3)*fo; nx,ny,nz=normals((H0+can).astype(np.float32),SIZE/4096); vis=cv2.blur(seen.astype(np.float32),(9,9))[...,None]; nm=np.stack([nx,ny,nz],-1)*.5+.5; nm=nm*vis+np.array([.5,1,.5])*(1-vis)
    save_rgb(nm,f'{OUT}/far_n.webp',86); save_rgb(np.stack([np.clip(hor/.5,0,1),sv_up(sv,4096),fo],-1)*np.maximum(vis,.0)+np.array([0,1,0])*(1-vis),f'{OUT}/far_m.webp',90,2048); T('far maps')
    # near maps
    xn,zn=coords(3072,*NEAR); N0=np.maximum(N,0); hn=np.maximum(horizon(N0,NEAR,AZ),0); hf=samp(hor,xn,zn,FAR); hn=np.maximum(hn,hf); svn=skyview(cv2.resize(N0,(1536,1536),interpolation=cv2.INTER_AREA),NEAR); svf=samp(sv,xn,zn,FAR); _,nyn,_=normals(cv2.GaussianBlur(N0,(0,0),3),NSIZE/3072); fn=forest(N0,nyn,xn,zn); g=N+(fbm(xn/3.2,zn/3.2,3,65)*.35)*(N>0); a,b,c=normals(g.astype(np.float32),NSIZE/3072); save_rgb(np.stack([a,b,c],-1)*.5+.5,f'{OUT}/near_n.webp',84); save_rgb(np.stack([np.clip(hn/.5,0,1),np.minimum(cv2.resize(svn,(3072,3072)),svf),fn],-1),f'{OUT}/near_m.webp',88,1536)
    save_rgb(np.repeat(np.clip(-N/16,0,1)[...,None]**.5,3,-1),f'{OUT}/depth.webp',90,1536); T('near maps')
    fa,fl=fogmaps(H0); np.savez(f'{W}/fog.npz',a=fa,l=fl); from PIL import Image
    savefog(fa,fl,OUT); T('fog')
def savefog(fa,fl,OUT):
    """light on a sheet of fog is only known where there is fog: carry it from there across the ground that sticks out, and let it spread as light does inside a cloud"""
    from PIL import Image; fa=np.clip(fa,0,None).astype(np.float32); l=np.clip(fl,0,.5).astype(np.float32); G=lambda a,s: cv2.GaussianBlur(a,(0,0),s); w=fa+1e-5; L=0; Wt=0
    for sg,k in ((3.,1.),(9.,.03),(30.,.001),(90.,1e-5)): L=L+k*G(l*w,sg); Wt=Wt+k*G(w,sg)
    fl=L/np.maximum(Wt,1e-12); fa=G(fa,1.)
    Image.fromarray((np.clip(fa/1.4,0,1)*255).astype(np.uint8),'RGBA').save(f'{OUT}/fog_a.png'); Image.fromarray((np.clip(fl/.5,0,1)*255).astype(np.uint8),'RGBA').save(f'{OUT}/fog_l.png')
def sv_up(a,n): return cv2.resize(a,(n,n),interpolation=cv2.INTER_LINEAR)
if __name__=='__main__':
    if sys.argv[1]=='trees': W=sys.argv[2]; t0=time.time(); N=np.load(f'{W}/near.npy'); A,B,C,D=scatter(np.load(f'{W}/sim_4096.npy'),N,np.load(f'{W}/seen.npy'),W); np.savez(f'{W}/trees.npz',A=A,B=B,C=C,D=D); shade(A,N,sys.argv[3],D); print('trees',len(A),len(B),len(C),len(D),round(time.time()-t0))
    elif sys.argv[1]=='fog': d=np.load(f'{sys.argv[2]}/fog.npz'); savefog(d['a'],d['l'],sys.argv[3])
    elif sys.argv[1]=='mesh':
        import pickle; W=sys.argv[2]; t0=time.time(); S=polar_mesh(np.load(f'{W}/sim_4096.npy'),np.load(f'{W}/near.npy'),np.load(f'{W}/seen.npy'),W); print([ (n0,len(f)) for _,f,n0 in S],sum(len(f) for _,f,_ in S),round(time.time()-t0)); pickle.dump(S,open(f'{W}/landmesh.pkl','wb'))
    else: main(sys.argv[1],sys.argv[2])
