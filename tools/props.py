"""Everything around the castle: the crag it stands on, the pier, boat, floating lanterns, water plants, swans, trees."""
from masonry import *
import cv2
import castle as K, fast_simplification as fs
from skimage.measure import marching_cubes
# ------------------------------------------------------------------ the crag
WARD=[(-14.,2.),(19.,2.),(22.,-1.),(40.,-1.5),(48.5,-11.5),(48.5,-20.5),(40.,-21.5),(30.,-21.5),(15.,-27.5),(-3.,-29.),(-22.,-23.5),(-32.5,-9.5),(-30.,5.)]
FRONT=[(-36.,5.),(-14.,2.),(19.,2.),(25.,8.),(24.,22.),(18.,29.),(9.,31.5),(-3.5,31.5),(-13.,28.5),(-18.5,23.),(-20.,15.),(-37.,14.)]
YARD=[(-15.,4.),(19.,4.),(21.,-1.),(21.,-9.5),(38.,-9.5),(41.,-12.),(41.,-20.),(30.,-20.),(15.,-26.),(-3.,-27.),(-21.,-22.),(-31.,-9.),(-29.,6.),(-15.,6.)]        # the paved floor of the ward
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
    sk=np.minimum((np.minimum(pdist(x[:,0,:],z[:,0,:],[(18.,-2.),(41.,-2.),(43.,4.),(33.,12.),(23.,17.)])[:,None,:]+1.5+2*lump+(cid-.5)*2+edge*2,9)),8.0-np.clip(z+1.5,0,99)*.62-y+(cid-.5)*1.8+lump*1.4); s=np.maximum(np.maximum(s1,s2),sk); s=np.where(pdist(x[:,0,:],z[:,0,:],YARD)[:,None,:]>-.75,np.minimum(s,(7.55-y)*.75),s); return np.where((x>36.)&(np.abs(z+16.)<5.2),np.minimum(s,(7.55-y)*.75),s)                # the road through the gate runs over the rock, not through it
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
    d=norm(d); t=np.linspace(0,1,n+1); s=norm(np.cross(d,(0,1,0))+1e-6); c=np.array([p+d*L*q-np.array([0,droop*L*q*q,0]) for q in t]); wd=w*np.sin(math.pi*np.clip(t*.86+.10,0,1))**.8*np.sqrt(np.clip(1-t**6,0,1)); u=norm(np.cross(s,d)); P=np.vstack([c-s*wd[:,None],c+u*w*.18,c+s*wd[:,None]]); b.add(mat,P,grid_faces(3,n+1)[:,::-1],tint=tint,crease=180); return c[-1]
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
        for i in range([3,10][near]): p=t+r.normal(0,h*.045,3); d=norm(r.normal(size=3)+[0,-.35,0]); leafblade(b,'leaf',p,d,h*[.060,.030][near],h*[.030,.0135][near],.3,jit(hue,.16),n=2)
    return b
def shrub(s,seed,hue=(.55,.78,.46),flower=None):
    b=Builder(); r=np.random.default_rng(seed)
    for i in range(96): a=r.random()*TAU; e=math.acos(r.uniform(.05,1)); o=np.array([math.sin(e)*math.cos(a),math.cos(e)*.85,math.sin(e)*math.sin(a)]); p=o*s*r.uniform(.55,.95)*(1+.25*math.sin(a*3+seed)); leafblade(b,'leaf',p,norm(o+r.normal(0,.5,3)),s*.26,s*.092,.25,jit(hue,.2)*(.55+.45*np.linalg.norm(p)/s),n=2)
    if flower is not None:
        for i in range(18): a=r.random()*TAU; e=math.acos(r.uniform(.1,1)); o=np.array([math.sin(e)*math.cos(a),math.cos(e)*.85,math.sin(e)*math.sin(a)]); K.rosette(b,o*s*1.0*(1+.25*math.sin(a*3+seed)),s*.085,jit(flower,.06),a,5)
    return b
def bush(seed,lod):
    """waist-high thicket, about 1.6 m across: shoots fanning from several roots"""
    b=Builder(); r=np.random.default_rng(seed); k=[90,26,0][lod]; R=np.array([(r.uniform(-.45,.45),0,r.uniform(-.40,.40)) for _ in range(5)])
    for i in range(k): a=r.random()*TAU; e=math.acos(r.uniform(.02,1)); o=np.array([math.sin(e)*math.cos(a),math.cos(e),math.sin(e)*math.sin(a)]); c=R[i%5]; p=c+o*np.array([.62,.85,.62])*r.uniform(.45,1.); leafblade(b,'leaf',p,norm(o+r.normal(0,.45,3)),[.30,.62][lod],[.10,.25][lod],.3,np.clip(jit((.80,.86,.62),.2)*(.45+.65*p[1]),0,1),n=[2,1][lod])
    for c in R[:[3,2,3][lod]]:                                                                                        # the mass of leaves behind the outer ones: closes the bush against the light
        P,F=icosphere([1,1,0][lod]); q=P*(1+.34*fbm(P*2.1+seed+c[0]*7,2,seed%89)[:,None])*[.52,.62,.50]+c+[0,.10,0]; b.add('leaf',q,F,tint=np.clip(np.array((.80,.86,.62))*(.30+.62*np.clip(q[:,1:2],0,1))*(1+.25*fbm(q*5.+seed,2,seed%83)[:,None]),0,1),crease=70)
    return b
def tuft(seed,lod):
    """long meadow grass bent by the wind"""
    b=Builder(); r=np.random.default_rng(seed)
    for i in range([26,8][lod]): a=r.random()*TAU; o=np.array([math.cos(a),0,math.sin(a)]); leafblade(b,'grass',o*r.uniform(0,.30),norm(o*r.uniform(.25,.9)+[.15,1.,.1]),r.uniform(.5,1.05),[.022,.075][lod],.55,np.clip(jit((1.,.95,.70),.2),0,1),n=[4,2][lod])
    return b
def stone(seed,lod):
    b=Builder(); P,F=icosphere([3,1,0][lod]); q=P*[1.,.68,.85]; q=q*(1+.30*fbm(q*1.2+seed,3,seed%97)[:,None]); f1,f2,cid=worley(q*1.4+seed,7); q=q*(1-.16*cid[...,None])*.8; b.add('stone',q+[0,.16,0],F,tint=np.clip((.82+.18*np.clip(q[:,1:2],-1,1))*np.ones(3),0,1),crease=30); return b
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
        for i in range(k): t=TAU*(i+.5*(L%2))/k; d=np.array([math.cos(t)*math.cos(el),math.sin(el),math.sin(t)*math.cos(el)]); leafblade(b,'lotus',c+np.array([math.cos(t)*.13,.05+.03*L,math.sin(t)*.13])*s,d,(.62-.07*L)*s,(.155-.015*L)*s,-.42,jit((1.,.80+.05*L,.82),.03),n=12); b.parts['lotus'][-1]=b.parts['lotus'][-1][:3]+(np.full_like(b.parts['lotus'][-1][3],order),)+b.parts['lotus'][-1][4:]
    P,F,U=lathe([(.10,.04),(.12,.10),(.12,.26),(.10,.28),(0,.27)],14); b.add('wax',P*s+c,F,U,w=order); P,F,U=lathe([(.001,.29),(.034,.325),(.044,.38),(.028,.47),(.001,.60)],10); b.add('flame',P*s+c,F,U,crease=90,w=order)
def swan(b,c,a,s=1.,pose=0):
    """one skin from tail to bill along a planar spine, so neck and breast flow into each other; wings are folded shells laid with overlapping feathers"""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    q=Builder(); m=22                                        # spine: y, z, half width, half height
    K=np.array([(.235,-.70,.020,.012),(.215,-.62,.085,.050),(.165,-.46,.185,.130),(.130,-.24,.262,.205),(.120,.02,.285,.235),(.140,.26,.245,.225),(.205,.45,.165,.165),(.330,.575,.098,.105),(.480,.625,.068,.074),(.640,.590,.057,.060),(.790,.535,.052,.054),(.905,.535,.052,.053),(.985,.580,.056,.055),(1.010,.655,.056,.052),(.990,.725,.042,.038),(.972,.765,.028,.026)] if pose==0 else [(.235,-.70,.020,.012),(.215,-.62,.085,.050),(.165,-.46,.185,.130),(.130,-.24,.262,.205),(.120,.02,.285,.235),(.140,.26,.245,.225),(.205,.45,.165,.165),(.320,.580,.098,.105),(.445,.625,.068,.074),(.570,.585,.057,.060),(.690,.515,.052,.054),(.790,.505,.052,.053),(.865,.555,.056,.055),(.870,.635,.056,.052),(.825,.695,.042,.038),(.795,.728,.028,.026)])
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(K[:,:2],axis=0).T))]; u=np.linspace(0,d[-1],64); cy=CubicSpline(d,K[:,0]); cz=CubicSpline(d,K[:,1]); w=PchipInterpolator(d,K[:,2])(u); h=PchipInterpolator(d,K[:,3])(u); y,z=cy(u),cz(u); ty,tz=cy(u,1),cz(u,1); l=np.hypot(ty,tz); ty,tz=ty/l,tz/l; A=np.linspace(0,TAU,m,endpoint=False)
    P=np.array([[(math.cos(x)*w[i],y[i]+math.sin(x)*h[i]*tz[i],z[i]-math.sin(x)*h[i]*ty[i]) for x in A] for i in range(64)]).reshape(-1,3); q.add('swan',P,grid_faces(64,m,True),crease=88)
    e=np.array([0,y[-1],z[-1]]); dr=np.array([0,ty[-1],tz[-1]]); P,F,U=sweep([e-dr*.035,e+dr*.02,e+dr*.07,e+dr*.115,e+dr*.135],ring(.034,12,ry=.024),scale=[1.02,.96,.80,.62,.25]); q.add('petal',P,F,U,crease=70,tint=(1.,.44,.12)); P,F=icosphere(2); q.add('iron',P*[.022,.026,.034]+e+[0,.030,-.012],F,crease=80)
    for sg in (-1,1): q.add('iron',P*.0105+e-dr*.062+[sg*.044,.016,0],F,crease=80); Q,G,V=sweep([e-dr*.062+[sg*.040,.014,0],e-dr*.030+[sg*.034,.012,0],e+dr*.004+[sg*.026,.012,0]],ring(.010,6)); q.add('iron',Q,G,V,crease=80)
    quill=lambda p,dv,L,wd,dp,k,mt='swan': leafblade(q,mt,np.asarray(p,float),np.asarray(dv,float),L,wd,dp,(1,1,1) if k%2 else (.965,.965,.985),n=5)
    for sg in (-1,1):
        n=20; mm=14; t=np.linspace(0,1,n); wv=np.sin(math.pi*np.clip(t*.976+.004,0,1))**.60; B=np.linspace(0,TAU,mm,endpoint=False); C=np.c_[sg*(.125+.080*np.clip(t/.26,0,1)**.7-.085*t**1.4),.250+.055*np.sin(math.pi*t)+.045*t*t,.33-.98*t]
        P=np.array([[C[i]+[math.cos(x)*.075*wv[i]+sg*.010,math.sin(x)*.150*wv[i]*(1.12-.45*t[i]),0] for x in B] for i in range(n)]).reshape(-1,3); q.add('swan',P,grid_faces(n,mm,True)[:,::-1],crease=80)
        for row,(k0,L,wd) in enumerate(((7,.30,.070),(8,.36,.062))):                                        # coverts, then flight feathers, each half hidden by the next
            for i in range(k0): f=i/(k0-1); quill((sg*(.262-.03*row-.055*f),.375-.20*f,.06-.17*row-.10*f),(sg*(-.10+.02*row),-.02+.05*f,-1.),L*(1.1-.2*f),wd,-.10+.12*f,i+row)
        for i in range(7): f=i/6; quill((sg*(.175-.09*f),.300+.055*f,-.40-.03*i),(sg*(-.22+.16*f),.03+.16*f,-1.),.44-.04*i,.062,-.10,i)
    for r_ in (0,1):
        for i in range(7): f=(i-3)/3; quill((f*.075,.232+.018*r_-.012*f*f,-.52+.03*r_),(f*.34,.16+.10*r_,-1.),.28-.03*abs(f),.058,-.10,i+r_)
    b.merge(q,roty(a),c,s)
def boat(b,c,a):
    q=Builder(); n=41; t=np.linspace(-1,1,n); t=np.sign(t)*(1-(1-np.abs(t))**1.35); L=2.35; prof=np.array([(0,-.30),(.30,-.27),(.55,-.12),(.70,.10),(.76,.34)]); hw=np.clip(1-np.abs(t)**2.6,0,1)**.75; sh=.24*np.abs(t)**2.2; rk=.20*np.abs(t)**3
    for sg in (-1,1):
        for off,fl in ((0,False),(.035,True)):
            P=np.array([[ (sg*max(x*w-off,0),y+s+k*(1-(y+.3)/.64)+off,z*L) for z,w,s,k in zip(t,hw,sh,rk)] for x,y in prof]).reshape(-1,3); F=tri4(grid_faces(5,n)); q.add('hull' if not fl else 'oak',P,F if (sg<0)!=fl else F[:,::-1],crease=30,tint=(1,1,1) if not fl else (.95,.86,.74))
        rail=np.array([(sg*.78*w,.35+s,z*L) for z,w,s in zip(t,hw,sh)]); P,F,U=sweep(rail,rect(.07,.05,.012),up=(0,1,0)); q.add('gold',P,F,U,crease=30)
    side=lambda y,z: np.interp((y-.24*np.abs(z/L)**2.2-.10625*np.abs(z/L)**3)/(1-.3125*np.abs(z/L)**3),[-.30,-.27,-.12,.10,.34],[0,.30,.55,.70,.76])*np.interp(z/L,t,hw)                          # half breadth of the hull at a height
    in_=lambda y,z,h: min(side(y,z-h),side(y,z),side(y,z+h))                                                    # the narrower end of a piece decides its length
    for z in (-1.15,0.1,1.2): w=in_(.225,z,.15)-.040; P,F,_=box((0,.25,z),(2*w,.045,.30),.010); q.add('oak',P,F,crease=30,tint=(.95,.88,.78)); [q.add('oak',*box((sg*(in_(.18,z,.21)-.075),.205,z),(.07,.05,.42),.008)[:2],crease=30,tint=(.8,.72,.62)) for sg in (-1,1)]
    m=9; zz=np.linspace(-1.74,1.74,41); hb=np.maximum(np.array([side(-.055+.10*abs(z/L)**3,z) for z in zz])-.045,.004)                                                             # bottom boards lie above the waterline and run out to the planking
    for i in range(m): a0_,c_=-1+2*i/m,-1+2*(i+1)/m-.022; P=np.vstack([np.c_[a0_*hb,np.full(41,-.035)+.10*np.abs(zz/L)**3,zz],np.c_[c_*hb,np.full(41,-.035)+.10*np.abs(zz/L)**3,zz]]); q.add('oak',P,grid_faces(2,41),np.c_[P[:,0],P[:,2]],crease=30,tint=jit((.84,.76,.66),.10))
    P=np.vstack([np.c_[-hb,np.full(41,-.05)+.10*np.abs(zz/L)**3,zz],np.c_[hb,np.full(41,-.05)+.10*np.abs(zz/L)**3,zz]]); q.add('oak',P,grid_faces(2,41),crease=30,tint=(.18,.15,.13))
    for z in (-1.6,-.55,.65,1.65): Q=np.array([(-.02,-.02),(-.10,.12),(-.20,.30)]); [bar(q,'oak',(sg*(in_(-.045,z,.03)-.062),-.02,z),(sg*(in_(.10,z,.03)-.070),.10,z),.022,5) or bar(q,'oak',(sg*(in_(.10,z,.02)-.062),.10,z),(sg*(in_(.33,z,.02)-.062),.33,z),.022,5) for sg in (-1,1)]
    for sg in (-1,1):                                                                                     # oars shipped: they lie on the three seats, blades over the stern boards
        p=np.array([sg*.17,.302,1.30]); e=np.array([sg*.20,.302,-1.30]); bar(q,'oak',p,e,.026,8,tint=(1.,.95,.84)); P,F,_=box((sg*.165,.302,1.52),(.15,.024,.50),.010); q.add('oak',P,F,crease=30,tint=(1.,.95,.84)); bar(q,'oak',e,e+[0,0,-.16],.019,7,tint=(.7,.6,.5)); w=side(.35,-.35); bar(q,'iron',(sg*w,.36,-.35),(sg*w,.474,-.35),.014,6); P,F,U=sweep([(sg*w,.47+.055+math.sin(a_)*.055,-.35+math.cos(a_)*.055) for a_ in np.linspace(.5*math.pi+.62,2.5*math.pi-.62,11)],ring(.012,5)); q.add('iron',P,F,U)
    P,F,U=sweep([(math.cos(a_)*.05,.50+math.sin(a_)*.05,-2.20) for a_ in np.linspace(0,TAU,13)[:-1]],ring(.011,5),closed=True); q.add('iron',P,F,U); bar(q,'iron',(0,.40,-2.20),(0,.455,-2.20),.013,5)
    b.merge(q,roty(a),c); return c
def pier(b,lt,H):
    """timber pier from the south shore, a covered landing stage at its end"""
    x0,x1=43.4,46.6; za,zb=654.,592.; y=1.15; r=np.random.default_rng(5); n=int((za-zb)/.235)
    zd=[z for z in np.linspace(za,zb,n)]
    for i,z in enumerate(zd): w=(x1-x0)+r.uniform(-.05,.05); P,F,_=box(((x0+x1)/2+r.uniform(-.03,.03),y+r.uniform(-.006,.006),z),(w,.06,.215),.010); b.add('plank',P,F,P[:,[2,0]]*[1,[1,-1][i%2]]+r.uniform(0,7,2),crease=30,tint=jit((.92,.90,.88),.13))          # every board is cut from another piece of wood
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
    for i in range(24): z=zb-.12-.235*i; P,F,_=box(((x0+x1)/2,y+r.uniform(-.006,.006),z),(6.6+r.uniform(-.05,.05),.06,.215),.010); b.add('plank',P,F,P[:,[2,0]]*[1,[1,-1][i%2]]+r.uniform(0,7,2),crease=30,tint=jit((.92,.90,.88),.13))
    for x in (x0-1.6,x1+1.6):
        for z in (zb-.5,zb-5.2): P,F,U=lathe([(.14,-3.4),(.14,.2),(.125,y+.95),(.15,y+1.0),(.15,y+1.08),(0,y+1.12)],12); b.add('plank',P+[x,0,z],F,U,crease=40,tint=(.8,.78,.74))
        P,F,_=box((x,y-.13,zb-2.8),(.16,.2,5.6),.01); b.add('plank',P,F,crease=30,tint=(.6,.58,.56))
    boat(b,(x1+2.6,.10,zb+9.5),.10); k=ps[1] if len(ps)>1 else zb+4.6; e=np.array([0,.50,-2.20])@roty(.10).T+[x1+2.6,.10,zb+9.5]; a_=np.array([x1+.15,y+.22,k]); t=np.linspace(0,1,18)[:,None]
    P,F,U=sweep(a_+(e-a_)*t-np.array([0,.42,0])*4*t*(1-t),ring(.019,6)); b.add('rope',P,F,U,crease=80); [b.add('rope',*(lambda q:(q[0]+[x1+.02,y+.16+.036*j,k],q[1],q[2]))(sweep([(math.cos(u)*.145,0,math.sin(u)*.145) for u in np.linspace(0,TAU,16)[:-1]],ring(.019,6),closed=True)),crease=80) for j in range(4)]
