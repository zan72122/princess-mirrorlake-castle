"""Everything around the castle: the crag it stands on, the pier, boat, floating lanterns, water plants, swans, trees."""
from masonry import *
import cv2
import castle as K, fast_simplification as fs
from skimage.measure import marching_cubes
# ------------------------------------------------------------------ the crag
WARD=[(-14.,2.),(19.,2.),(22.,-1.),(40.,-1.5),(48.5,-11.5),(48.5,-20.5),(40.,-21.5),(30.,-21.5),(15.,-27.5),(-3.,-29.),(-22.,-23.5),(-32.5,-9.5),(-30.,5.)]
FRONT=[(-36.,5.),(-14.,2.),(19.,2.),(25.,8.),(24.,22.),(18.,29.),(9.,31.5),(-3.5,31.5),(-13.,28.5),(-18.5,23.),(-20.,15.),(-37.,14.)]
def pdist(x,z,L):
    """signed distance to a polygon in plan, positive inside"""
    L=np.array(L); d=np.full(x.shape,1e9)
    for i in range(len(L)): a=L[i]; e=L[(i+1)%len(L)]-a; t=np.clip(((x-a[0])*e[0]+(z-a[1])*e[1])/(e@e),0,1); d=np.minimum(d,np.hypot(x-a[0]-e[0]*t,z-a[1]-e[1]*t))
    return np.where(inside(np.c_[x.ravel(),z.ravel()],L).reshape(x.shape),d,-d)
def crag_field(x,y,z):
    P=np.stack([x,y,z],-1); d1=pdist(x[:,0,:],z[:,0,:],WARD)[:,None,:]; d2=pdist(x[:,0,:],z[:,0,:],FRONT)[:,None,:]; lump=fbm(P/9.,3,5); lean=fbm(np.stack([x,y*.35,z],-1)/3.4,3,9)
    f1,f2,cid=worley(np.stack([x*.30+.35*lump,y*.17+x*.05,z*.30],-1),21); edge=np.clip(f2-f1,0,.28)
    reach=1.6+2.4*lump+1.5*lean+(cid-.5)*2.2+edge*2.6                                                # blocks step in and out between open joints
    k1=(d1+reach+(8.0-y)*.42); s1=np.minimum(k1*.75,(8.12-y)+np.minimum(0,d1+.6)*.55+np.where(d1<0,(cid-.5)*1.4,0))
    top=.55+1.5*np.clip(-(x+20)/16,0,1)*np.clip((14-z)/6,0,1); k2=(d2+1.3+1.6*lump+1.2*lean+(cid-.5)*1.4+edge*1.6+(1-y)*.6); s2=np.minimum(k2*.75,top-y+(cid-.5)*.8+lump*.6)
    sk=np.minimum((np.minimum(pdist(x[:,0,:],z[:,0,:],[(18.,-2.),(41.,-2.),(43.,4.),(33.,12.),(23.,17.)])[:,None,:]+1.5+2*lump+(cid-.5)*2+edge*2,9)),8.0-np.clip(z+1.5,0,99)*.62-y+(cid-.5)*1.8+lump*1.4); return np.maximum(np.maximum(s1,s2),sk)
def crag(b,tris=52000):
    h=.55; X=np.arange(-52,60,h); Y=np.arange(-6.,10.,h); Z=np.arange(-42,40,h); x,y,z=np.meshgrid(X,Y,Z,indexing='ij'); f=crag_field(x,y,z); f[[0,-1]]=-1; f[:,:,[0,-1]]=-1; f[:,-1]=-1; f[:,0]=-1; v,F,_,_=marching_cubes(f.astype(np.float32),0,spacing=(h,h,h)); v=v+[X[0],Y[0],Z[0]]
    n=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); c=v[F].mean(1); F=F if (n[:,1]*(c[:,1]>7.5)).sum()>0 else F[:,::-1]; c=v[F].mean(1); hid=(c[:,1]<-4.6)|((pdist(c[None,:,0],c[None,:,2],WARD)[0]>2.2)&(c[:,1]>6.5)); F=F[~hid]; u,i=np.unique(F,return_inverse=True); v,F=fs.simplify(v[u].astype(np.float32),i.reshape(-1,3).astype(np.int32),target_reduction=1-tris/len(F),agg=3); v=v.astype(float)
    m=fbm(v/6.,3,31)*.10+fbm(v/1.6,2,33)*.08; wet=np.clip(1-(v[:,1]-.0)/.9,0,1); base=np.stack([.80+m,.77+m,.74+m],1)*(1-.48*wet[:,None]); b.add('rock',v,F,tint=np.clip(base,0,1),crease=34); return v,F
def boulders(b,H,spots,seed=3):
    r=np.random.default_rng(seed)
    for (x,z,s) in spots:
        P,F=icosphere(3 if s>1.15 else 2); q=P*[1.,.72,.9]; k=1+.32*fbm(q*1.3+x,3,int(abs(x*7))%97)[:,None]; f1,f2,cid=worley(q*1.5+z,7); q=q*(k-.13*(cid[...,None]))*s; a=r.random()*TAU; q=q@roty(a).T; y=H(x,z); v=q+[x,y+s*.16,z]; wet=np.clip(1-v[:,1]/.45,0,1); b.add('rock',v,F,tint=np.clip((.78+.1*r.uniform(-1,1))*np.array([1,.97,.94])*(1-.45*wet[:,None]),0,1),crease=32)
# ------------------------------------------------------------------ plants
def leafblade(b,mat,p,d,L,w,droop,tint,n=4):
    d=norm(d); t=np.linspace(0,1,n+1); s=norm(np.cross(d,(0,1,0))+1e-6); c=np.array([p+d*L*q-np.array([0,droop*L*q*q,0]) for q in t]); wd=w*np.sin(math.pi*np.clip(t*.86+.10,0,1))**.8; u=norm(np.cross(s,d)); P=np.vstack([c-s*wd[:,None],c+u*w*.18,c+s*wd[:,None]]); b.add(mat,P,grid_faces(3,n+1)[:,::-1],tint=tint,crease=180); return c[-1]
def conifer(h,seed,tiers=None,rad=.23,near=2):
    """spruce: trunk, drooping whorled boughs, each bough a fan of folded sprays - all solid leaf geometry. near 2|1|0 = detail"""
    b=Builder(); r=np.random.default_rng(seed); lean=r.uniform(-.02,.02,2); ax=lambda y: np.array([lean[0]*y+.02*h*math.sin(y/h*3+seed),y,lean[1]*y])
    P,F,U=sweep([ax(y) for y in np.linspace(-.3,h*.97,6 if near else 3)],ring(h*.018,[4,6,8][near]),scale=np.linspace(1.25,.03,6 if near else 3)[:,None]); b.add('bark',P,F,U,crease=80)
    T=tiers or [9,15,24][near]; y=h*.10
    for j in range(T):
        t=(j+.3)/T; y=h*(.09+.88*t**.92); R=h*rad*(.085+.915*(1-t)**.80)*(1+.12*math.sin(j*2.1+seed))*(.72+.5*min(1,t*7)); n=int(([5,7,10][near])*(1-t*.55))+1; a0=r.random()*TAU; kd=np.interp(t,[0,.5,1],[-.42,-.18,.55])
        for i in range(n):
            a=a0+TAU*(i+r.uniform(-.25,.25))/n; L=R*r.uniform(.78,1.14); o=np.array([math.sin(a),0,math.cos(a)]); s=np.array([o[2],0,-o[0]]); p=ax(y+r.uniform(-.3,.3)*h/T); m=[2,3,4][near]; q=np.linspace(0,1,m+1); C=np.array([p+o*L*e+np.array([0,(kd*e+.34*e*e*(1-t))*L*.8,0]) for e in q]); wd=L*np.interp(q,[0,.3,.7,1],[.14,.36,.27,.02])
            dark=.62+.38*q; tn=np.array(jit((.80,.95,.86),.13)); 
            if near==0:
                P=np.vstack([C-s*wd[:,None]-[0,L*.10,0],C,C+s*wd[:,None]-[0,L*.10,0]]); b.add('needle',P,grid_faces(3,m+1)[:,::-1],tint=np.clip(tn*np.tile(dark,3)[:,None],0,1),crease=180); continue
            # spine plus side sprays: every spray is a folded blade, so the outline is ragged from every side
            P=np.vstack([C-s*wd[:,None]*.38-[0,L*.05,0],C+[0,L*.012,0],C+s*wd[:,None]*.38-[0,L*.05,0]]); b.add('needle',P,grid_faces(3,m+1)[:,::-1],tint=np.clip(tn*np.tile(dark,3)[:,None],0,1),crease=180); k=[0,4,7][near]
            for g in range(k):
                e=(g+.8)/(k+.4); c=np.array([np.interp(e,q,C[:,x]) for x in range(3)])
                for sg in (-1,1): l=L*np.interp(e,[0,.25,1],[.26,.42,.12])*r.uniform(.8,1.2); d=norm(o*.85+s*sg*(1.05-.35*e)); e1=c+d*l-[0,l*.30,0]; m1=c+d*l*.5-[0,l*.08,0]; w=l*.20; x=norm(np.cross(d,(0,1,0))); P=np.array([c,m1-x*w-[0,w*.7,0],m1+[0,w*.25,0],m1+x*w-[0,w*.7,0],e1]); b.add('needle',P,np.array([(0,2,1),(0,3,2),(1,2,4),(2,3,4)]) ,tint=np.clip(tn*np.array([.62,.85,.8,.85,1.12])[:,None]*r.uniform(.9,1.1),0,1),crease=180)
    return b
def skirt(b,y,R,H,n,r,tn,drop=.42,fold=True):
    """one whorl of a spruce as a ragged drooping star"""
    a0=r.random()*TAU; P=[(0,y+H,0)]; F=[]; T=[tn*.60]
    for i in range(n):
        a=a0+TAU*(i+r.uniform(-.18,.18))/n; R1=R*r.uniform(.80,1.16); av=a+math.pi/n; P+=[(math.sin(a)*R1,y-R1*drop*r.uniform(.8,1.2),math.cos(a)*R1),(math.sin(av)*R*.46,y+H*.20,math.cos(av)*R*.46)]; T+=[tn*1.12,tn*.55]
        if fold: P+=[(math.sin(a)*R1*.55,y+H*.36-R1*drop*.30,math.cos(a)*R1*.55)]; T+=[tn*.92]
    k=3 if fold else 2; o=1
    for i in range(n):
        t,v,pv=o+i*k,o+i*k+1,o+((i-1)%n)*k+1
        if fold: m=o+i*k+2; F+=[(0,m,v),(0,pv,m),(m,t,v),(pv,t,m)]
        else: F+=[(0,t,v),(0,pv,t)]
    b.add('needle',np.array(P),np.array(F),tint=np.clip(np.array(T),0,1),crease=75)
def spruce(h,seed,lod,rad=.20):
    b=Builder(); r=np.random.default_rng(seed); T,n=[(13,8),(6,6),(3,5)][lod]; tn=np.array([.80,.95,.86]); s=[6,4,3][lod]; P,F,U=sweep([(0,-.6,0),(0,h*(.9 if lod<2 else .3),0)],ring(h*.018,s),scale=[1.2,.2],caps=False); b.add('bark',P,F,U,crease=80)
    for j in range(T): t=j/T; y=h*(.10+.80*t**.94); R=h*rad*(1-t*.93)**.85*(1.16 if j%2 else .96)*(1+.18*(lod>0)); skirt(b,y+h*.02,R,h*[.13,.24,.42][lod]*(1-t*.35),max(4,int(round(n*(1-t*.35)))),r,tn*(.86+.28*t),[.44,.40,.30][lod],fold=lod==0)
    return b
def crown(h,seed,lod):
    """broadleaf tree seen from a distance: trunk and a few lumpy masses of foliage"""
    b=Builder(); r=np.random.default_rng(seed); tn=np.array([.86,.86,.52]); P,F,U=sweep([(0,-.6,0),(h*.02,h*.35,0),(0,h*.7,0)],ring(h*.018,[6,4,3][lod]),scale=[1.2,.9,.3],caps=False); b.add('birch',P,F,U,crease=80)
    # foliage is folded leaf sprays on an egg-shaped crown over a small dark core: a broken outline from every side and light that breaks up over it
    N=[330,110,22][lod]; w=[.041,.068,.145][lod]*h; core=h*.150; P,F=icosphere(1 if lod<2 else 0); b.add('foliage',P*core*np.array([1,1.55,1])*(.85+.3*vnoise(P*3+seed,5)[:,None])+[0,h*.60,0],F,tint=tuple(tn*.34),crease=60); lob=r.uniform(0,TAU,3); V=[];Q=[];T=[]
    for i in range(N):
        y=1-2*(i+.5)/N; a=i*2.399963+r.uniform(-.3,.3); rr=math.sqrt(max(0,1-y*y)); o=np.array([math.cos(a)*rr,y,math.sin(a)*rr]); lump=1+.20*math.sin(a*2+lob[0]+y*3)+.14*math.sin(a*3+lob[1]-y*5)+.10*math.sin(y*9+lob[2]); rad=np.array([.235,.36,.235])*h*lump*r.uniform(.74,1.04); c=o*rad*(1.10-.22*y)+np.array([0,h*.60,0])
        d=norm(o*.75+r.normal(0,.55,3)+[0,-.18,0]); s_=norm(np.cross(d,(0,1,0))+1e-6); u=norm(np.cross(s_,d)); L=w*r.uniform(.9,1.5); wd=w*r.uniform(.55,.85); k=len(V); V+=[c-d*L,c+s_*wd-u*w*.16,c+u*w*.20,c-s_*wd-u*w*.16,c+d*L*1.05-u*w*.28]; Q+=[(k,k+1,k+2),(k,k+2,k+3),(k+2,k+1,k+4),(k+2,k+4,k+3)]; t=tn*np.array(jit((1,1,1),.17))*(.40+.34*(y*.5+.5)+.34*np.linalg.norm(c-[0,h*.6,0])/(h*.36)); T+=[t*.80,t,t*1.05,t,t*1.18]
    b.add('foliage',np.array(V),np.array(Q),tint=np.clip(np.array(T),0,1),crease=70)
    return b
def broadleaf(h,seed,near=1,hue=(.95,.86,.50)):
    """birch in spring leaf: forked limbs and leaf clusters"""
    b=Builder(); r=np.random.default_rng(seed); tips=[]
    def limb(p,d,L,w,k):
        path=[p]; q=p.copy(); 
        for i in range(4): d=norm(d+r.normal(0,.13,3)+[0,.05,0]); q=q+d*L/4; path.append(q.copy())
        P,F,U=sweep(path,ring(w,[4,7][near]),scale=np.linspace(1,.55,5)[:,None],caps=False); b.add('birch' if k<2 else 'bark',P,F,U,crease=80)
        if k<([2,3][near]):
            for i in range([3,4][near]): a=r.random()*TAU; e=r.uniform(.45,1.); c=path[0]+(np.array(path[-1])-path[0])*e; limb(np.array(path[min(4,int(e*4))]),norm(d*.7+np.array([math.cos(a),r.uniform(.0,.5),math.sin(a)])*.85),L*r.uniform(.50,.66),w*.5,k+1)
        if k>=1: tips.extend(path[2:])
    limb(np.array([0,-.2,0.]),np.array([r.uniform(-.1,.1),1,r.uniform(-.1,.1)]),h*.52,h*.020,0)
    for t in tips:
        for i in range([3,5][near]): p=t+r.normal(0,h*.045,3); d=norm(r.normal(size=3)+[0,-.35,0]); leafblade(b,'leaf',p,d,h*[.060,.046][near],h*[.030,.021][near],.3,jit(hue,.16),n=2)
    return b
def shrub(s,seed,hue=(.55,.78,.46),flower=None):
    b=Builder(); r=np.random.default_rng(seed)
    for i in range(96): a=r.random()*TAU; e=math.acos(r.uniform(.05,1)); o=np.array([math.sin(e)*math.cos(a),math.cos(e)*.85,math.sin(e)*math.sin(a)]); p=o*s*r.uniform(.55,.95)*(1+.25*math.sin(a*3+seed)); leafblade(b,'leaf',p,norm(o+r.normal(0,.5,3)),s*.26,s*.092,.25,jit(hue,.2)*(.55+.45*np.linalg.norm(p)/s),n=2)
    if flower is not None:
        for i in range(18): a=r.random()*TAU; e=math.acos(r.uniform(.1,1)); o=np.array([math.sin(e)*math.cos(a),math.cos(e)*.85,math.sin(e)*math.sin(a)]); K.rosette(b,o*s*1.0*(1+.25*math.sin(a*3+seed)),s*.085,jit(flower,.06),a,5)
    return b
def reeds(b,c,n,R,r,h=1.9):
    c=np.asarray(c,float)
    for i in range(n):
        a=r.random()*TAU; q=R*math.sqrt(r.random()); p=c+[math.cos(a)*q,0,math.sin(a)*q*.7]; H=h*r.uniform(.6,1.15); o=np.array([math.cos(a*3),0,math.sin(a*3)])*H*r.uniform(.05,.30); w=.022+.012*r.random(); s=norm(np.array([o[2],0,-o[0]])+1e-5); t=np.array([0,.35,.7,1.]); C=np.array([p+[0,H*e-.4*(e==0),0]+o*e*e for e in t]); wd=w*np.array([1,1,.75,.02]); P=np.vstack([C-s*wd[:,None],C+s*wd[:,None]]); g=jit((.72,.76,.42),.2); b.add('reed',P,grid_faces(2,4)[:,::-1],tint=np.clip(np.tile(np.array([.45,.75,1.,1.15]),2)[:,None]*g,0,1),crease=80)
        if i%7==0: P,F,U=lathe([(.004,H*.86),(.03,H*.88),(.034,H*1.04),(.004,H*1.07),(.003,H*1.18)],6); b.add('bark',P+p+o*.9,F,U,tint=(.62,.40,.24),crease=70)
def lilypad(b,c,s,r,flower=False):
    c=np.asarray(c,float); a0=r.random()*TAU; n=18; a=a0+np.linspace(.16,TAU-.16,n); rr=s*(1+.03*np.sin(a*5)); rim=np.c_[c[0]+np.cos(a)*rr,np.full(n,.030)+.018*np.maximum(0,np.sin(a*2+a0)),c[2]+np.sin(a)*rr]; mid=np.c_[c[0]+np.cos(a)*rr*.55,np.full(n,.022),c[2]+np.sin(a)*rr*.55]; P=np.vstack([[(c[0],.016,c[2])],mid,rim]); F=[(0,i+2,i+1) for i in range(n-1)]+sum([[(i+1,i+2,i+n+2),(i+1,i+n+2,i+n+1)] for i in range(n-1)],[]); g=jit((.52,.70,.40),.16); T=np.vstack([[g*.8],np.tile(g,(n,1)),np.tile(np.clip(g*np.array([1.25,1.05,.9]),0,1),(n,1))]); b.add('pad',P,np.array(F)[:,::-1] if np.cross(P[1]-P[0],P[2]-P[0])[1]>0 else np.array(F),tint=T,crease=60)
    if flower:
        q=c+[math.cos(a0)*s*1.05,.06,math.sin(a0)*s*1.05]
        for L in range(4):
            k=[9,8,7,5][L]; el=[.22,.62,1.0,1.32][L]
            for i in range(k): t=TAU*(i+.5*L)/k; d=np.array([math.cos(t)*math.cos(el),math.sin(el),math.sin(t)*math.cos(el)]); leafblade(b,'petal',q+[0,.02*L,0],d,.24-.028*L,.052,-.35,jit((1.,.86-.03*L,.90-.02*L),.03),n=4)
        P,F=icosphere(1); b.add('petal',P*[.05,.045,.05]+q+[0,.075,0],F,tint=(1.,.82,.36),crease=80)
# ------------------------------------------------------------------ the floating lanterns
def lotus(b,c,order,s=1.):
    """lantern in the shape of an opening water lily, on a gilt dish"""
    c=np.asarray(c,float); P,F,U=lathe([(.10,-.10),(.44,-.07),(.60,.02),(.62,.05),(.56,.06),(.30,.02),(0,.02)],28,cum=True); b.add('gold',P*s+c,F,U,crease=40)
    for L in range(3):
        k=[10,8,6][L]; el=[.34,.78,1.12][L]
        for i in range(k): t=TAU*(i+.5*(L%2))/k; d=np.array([math.cos(t)*math.cos(el),math.sin(el),math.sin(t)*math.cos(el)]); leafblade(b,'lotus',c+np.array([math.cos(t)*.13,.05+.03*L,math.sin(t)*.13])*s,d,(.62-.07*L)*s,(.155-.015*L)*s,-.42,jit((1.,.80+.05*L,.82),.03),n=6); b.parts['lotus'][-1]=b.parts['lotus'][-1][:3]+(np.full_like(b.parts['lotus'][-1][3],order),)+b.parts['lotus'][-1][4:]
    P,F,U=lathe([(.10,.04),(.12,.10),(.12,.26),(.10,.28),(0,.27)],14); b.add('wax',P*s+c,F,U,w=order); P,F,U=lathe([(.001,.29),(.034,.325),(.044,.38),(.028,.47),(.001,.60)],10); b.add('flame',P*s+c,F,U,crease=90,w=order)
def swan(b,c,a,s=1.,pose=0):
    q=Builder(); n=22; m=20                                                                               # body as one lofted shell, neck a tapered S, folded wing feathers
    t=np.linspace(0,1,n); cz=-.62+1.28*t; hw=.27*np.sin(math.pi*np.clip(t*.94+.0,0,1))**.62; hh=.25*np.sin(math.pi*np.clip(t*.93,0,1))**.62; cy=.12+.34*np.clip(.42-t,0,1)**1.5+.05*t*t; A=np.linspace(0,TAU,m,endpoint=False); P=np.array([[ (math.cos(x)*w,y+math.sin(x)*(h if math.sin(x)>0 else h*.8),z) for x in A] for z,w,h,y in zip(cz,hw,hh,cy)]).reshape(-1,3); q.add('swan',P,grid_faces(n,m,True),crease=85)
    N=np.array([(0,.17,.44),(0,.24,.64),(0,.40,.76),(0,.60,.72),(0,.78,.60),(0,.94,.56),(0,1.02,.65),(0,.985,.78)]) if pose==0 else np.array([(0,.17,.44),(0,.24,.63),(0,.40,.74),(0,.56,.66),(0,.70,.54),(0,.84,.53),(0,.90,.63),(0,.84,.75)])
    from scipy.interpolate import CubicSpline; T=np.linspace(0,1,len(N)); u=np.linspace(0,1,26); path=CubicSpline(T,N)(u); P,F,U=sweep(path,ring(.055,12),scale=np.interp(u,[0,.15,.5,.80,.90,1],[2.1,1.35,.92,.92,1.22,.72])[:,None]); q.add('swan',P,F,U,crease=85); h=path[-1]; d=norm(path[-1]-path[-4]); P,F,U=sweep([h-d*.03,h+d*.05,h+d*.12,h+d*.165],ring(.036,10,ry=.028),scale=[1.12,.95,.72,.35]); q.add('petal',P,F,U,crease=70,tint=(1.,.50,.16)); P,F=icosphere(1); q.add('iron',P*.026+h-d*.0+[0,.030,0],F,crease=80); [q.add('iron',P*.0115+h-d*.035+[sg*.043,.014,0],F,crease=80) for sg in (-1,1)]
    for sg in (-1,1):                                                                                     # folded wing: a tapering shell, coverts as shallow scallops, long flight feathers behind
        n=18; m=12; t=np.linspace(0,1,n); wv=np.sin(math.pi*np.clip(t*.97+.0,0,1))**.7; A=np.linspace(0,TAU,m,endpoint=False); C=np.c_[sg*(.175-.10*t**1.5),.265+.05*np.sin(math.pi*t)+.07*t*t,.36-1.02*t]; sc=1+.05*np.sin(t*math.pi*9)
        P=np.array([[C[i]+[math.cos(x)*.085*wv[i]*sc[i]+sg*.012,math.sin(x)*.150*wv[i]*sc[i]*(1.15-.4*t[i]),0] for x in A] for i in range(n)]).reshape(-1,3); q.add('swan',P,grid_faces(n,m,True)[:,::-1],crease=80)
        for i in range(6): e=i/5; leafblade(q,'swan',np.array([sg*(.13-.05*e),.30+.045*e,-.34-.06*e]),np.array([sg*(-.16+.10*e),.02+.20*e,-1.]),.52-.05*i,.055,-.10,(1,1,1) if i%2 else (.95,.95,.98),n=3)
    for i in range(5): e=(i-2)/2; leafblade(q,'swan',np.array([e*.09,.23,-.50]),np.array([e*.30,.10,-1]),.30,.055,-.1,(1,1,1),n=3)
    b.merge(q,roty(a),c,s)
def boat(b,c,a):
    q=Builder(); n=21; t=np.linspace(-1,1,n); L=2.35; prof=np.array([(0,-.30),(.30,-.27),(.55,-.12),(.70,.10),(.76,.34)]); hw=np.clip(1-np.abs(t)**2.6,0,1)**.75; sh=.24*np.abs(t)**2.2; rk=.20*np.abs(t)**3
    for sg in (-1,1):
        for off,fl in ((0,False),(.035,True)):
            P=np.array([[ (sg*max((x-off)*w,0),y+s+k*(1-(y+.3)/.64)+off,z*L) for z,w,s,k in zip(t,hw,sh,rk)] for x,y in prof]).reshape(-1,3); F=grid_faces(5,n); q.add('hull' if not fl else 'oak',P,F if (sg<0)!=fl else F[:,::-1],crease=30,tint=(1,1,1) if not fl else (.95,.86,.74))
        rail=np.array([(sg*.78*w,.35+s,z*L) for z,w,s in zip(t,hw,sh)]); P,F,U=sweep(rail,rect(.07,.05,.012),up=(0,1,0)); q.add('gold',P,F,U,crease=30)
    for z in (-1.15,0.1,1.2): w=.70*np.interp(z/L,t,hw); P,F,_=box((0,.16+.02,z),(2*w,.045,.30),.012); q.add('oak',P,F,crease=30,tint=(.95,.88,.78))
    for k in np.linspace(-.42,.42,6): P,F,_=box((k,-.17,0),(.14,.03,3.0),.008); q.add('oak',P,F,crease=30,tint=jit((.8,.72,.62),.1))
    for sg in (-1,1): p=np.array([sg*.52,.24,.9]); e=np.array([sg*.30,.40,-1.7]); bar(q,'oak',p,e,.024,7); P,F,_=box((0,0,0),(.15,.025,.6),.01); d=norm(p-e); q.add('oak',P@np.stack([norm(np.cross((0,1,0),d)),np.cross(d,norm(np.cross((0,1,0),d))),d],1).T+p+d*.25,F,crease=30)
    b.merge(q,roty(a),c); return c
def pier(b,lt,H):
    """timber pier from the south shore, a covered landing stage at its end"""
    x0,x1=43.4,46.6; za,zb=654.,592.; y=1.15; r=np.random.default_rng(5); n=int((za-zb)/.235)
    zd=[z for z in np.linspace(za,zb,n)]
    for i,z in enumerate(zd): w=(x1-x0)+r.uniform(-.05,.05); P,F,_=box(((x0+x1)/2+r.uniform(-.03,.03),y+r.uniform(-.006,.006),z),(w,.06,.215),.010); b.add('plank',P,F,crease=30,tint=jit((.92,.90,.88),.13))
    for x in (x0+.35,(x0+x1)/2,x1-.35): P,F,_=box((x,y-.13,(za+zb)/2),(.16,.20,za-zb),.01); b.add('plank',P,F,crease=30,tint=(.6,.58,.56))
    ps=np.arange(zb+.2,za-4,4.4)
    for k,z in enumerate(ps):
        for x in (x0-.02,x1+.02):
            top=y+(1.05 if k%2==0 else .42); P,F,U=lathe([(.125,-3.2),(.13,.0),(.115,top-.05),(.10,top),(0,top+.02)],10); b.add('plank',P+[x,0,z],F,U,crease=40,tint=np.clip(np.where(P[:,1:2]<.30,.45,.80)*np.array([1.,.97,.93]),0,1))
            P,F,U=lathe([(.14,top-.20),(.15,top-.18),(.15,top-.10),(.14,top-.08)],10); b.add('iron',P+[x,0,z],F,U,crease=30)
        P,F,_=box(((x0+x1)/2,y-.30,z),(x1-x0+.1,.16,.14),.01); b.add('plank',P,F,crease=30,tint=(.6,.58,.56))
        if k%2==0 and k+2<len(ps):                                                                           # slack rope rail
            for x in (x0-.02,x1+.02): t=np.linspace(0,1,13); P,F,U=sweep(np.c_[np.full(13,x),y+.92-.24*np.sin(math.pi*t),z+(ps[k+2]-z)*t],ring(.022,5)); b.add('rope',P,F,U,crease=80)
    for k,z in enumerate((zb+.6,zb+22,zb+44)):
        for x in ((x0-.02,x1+.02) if k==0 else (x1+.02,)): lamppost(b,(x,y,z+.0),2.5,.04,lt,1.35)
    # landing stage: broader deck with a light timber canopy whose lattice frames the castle
    P,F,_=box(((x0+x1)/2,y-.02,zb-2.2),(0,0,0),0)
    for i in range(24): z=zb-.12-.235*i; P,F,_=box(((x0+x1)/2,y+r.uniform(-.006,.006),z),(6.6+r.uniform(-.05,.05),.06,.215),.010); b.add('plank',P,F,crease=30,tint=jit((.92,.90,.88),.13))
    for x in (x0-1.6,x1+1.6):
        for z in (zb-.5,zb-5.2): P,F,U=lathe([(.14,-3.4),(.14,.2),(.125,y+.95),(.15,y+1.0),(.15,y+1.08),(0,y+1.12)],12); b.add('plank',P+[x,0,z],F,U,crease=40,tint=(.8,.78,.74))
        P,F,_=box((x,y-.13,zb-2.8),(.16,.2,5.6),.01); b.add('plank',P,F,crease=30,tint=(.6,.58,.56))
    boat(b,(x1+2.6,0.02,zb+9.5),.10); P,F,U=sweep(np.array([(x1+.0,y+.35,zb+4.6),(x1+.9,y-.35,zb+5.5),(x1+2.3,.62,zb+7.3)]),ring(.02,5)); b.add('rope',P,F,U,crease=80)
