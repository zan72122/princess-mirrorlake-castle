"""Princess of the lake: skin from one blended distance field, eyes under real lids, hair as swept locks and a braid over the
left shoulder, a gown built of water-lily petals, a thin cape from the shoulders.
Local space: feet at y=0, facing +Z, height about 1.70 m with the tiara. python3 princess.py <out.pkl>"""
import cv2
import sys, os; sys.path.insert(0,os.path.dirname(__file__))
from geo import *
def rod(b,mat,pts,r,n=8,tint=(1,1,1),closed=False,scale=None,crease=60,w=0.0): P,F,U=sweep(np.asarray(pts,float),ring(r,n),closed=closed,scale=scale,caps=not closed); b.add(mat,P,F,U,tint=tint,crease=crease,w=w)
def bezier(p,n=16):
    t=np.linspace(0,1,n)[:,None]; p=[np.asarray(q,float) for q in p]
    while len(p)>1: p=[a*(1-t)+b_*t for a,b_ in zip(p[:-1],p[1:])]
    return p[0]
def look(d,up=(0,1,0)): z=norm(d); x=norm(np.cross(up,z)); return np.stack([x,np.cross(z,x),z],1)
import fast_simplification as fs
from skimage.measure import marching_cubes
rng=np.random.default_rng(12)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ell(p,c,r): r=np.asarray(r,float); q=(p-np.asarray(c))/r; k0=np.linalg.norm(q,axis=-1); k1=np.linalg.norm(q/r,axis=-1); return k0*(k0-1)/np.maximum(k1,1e-9)
def cap(p,a,b,ra,rb=None):
    a=np.asarray(a,float);b=np.asarray(b,float);rb=ra if rb is None else rb; ba=b-a; t=np.clip(((p-a)@ba)/(ba@ba),0,1); return np.linalg.norm(p-a-t[...,None]*ba,axis=-1)-(ra+(rb-ra)*t)
def mir(p): q=p.copy(); q[...,0]=np.abs(q[...,0]); return q
HL0,HL1=-.005,.285                                                                        # hairline height over the forehead: constant + slope toward the front
SC=np.array([0,1.527,-.014])
EY=np.array([.0335,1.4800,.0600]); ER=.0240                                              # eyeball centre / radius
EW=.0208
def lidu(x): return .0092*(1-np.abs(np.clip((x+.0010)/EW,-1,1))**2.4)
def lidd(x): return -.0093*(1-np.abs(np.clip((x-.0025)/EW,-1,1))**2.3)
def almond(q):
    """signed distance-like value of the lid opening in the front plane; outer corner lifts slightly"""
    x=(q[...,0]-EY[0]); y=(q[...,1]-EY[1])-.085*x; w=EW; up=lidu(x); dn=lidd(x); return np.maximum(np.maximum(y-up,dn-y),np.abs(x)-w)
def head(p):
    m=mir(p); d=ell(p,(0,1.527,-.014),(.0770,.0850,.0955)); d=smin(d,ell(p,(0,1.487,.018),(.0660,.0830,.0680)),.03); d=smin(d,ell(p,(0,1.538,.032),(.0560,.0460,.0470)),.03)
    d=smin(d,ell(m,(.0310,1.4500,.0430),(.0258,.0270,.0305)),.028)                      # cheeks
    d=smin(d,cap(m,(.0385,1.4520,.008),(.0060,1.4075,.0560),.0125,.0105),.044); d=smin(d,ell(p,(0,1.4075,.0655),(.0120,.0112,.0118)),.026)  # jaw line, chin
    d=smax(d,-ell(m,(.0345,1.4850,.1110),(.0250,.0170,.0250)),.024)                      # orbit
    lid=np.linalg.norm(m-EY,axis=-1)-(ER+.0014); d=smin(d,lid,.0065)
    d=smin(d,cap(p,(0,1.4920,.0775),(0,1.4625,.0890),.0040,.0044),.0150); d=smin(d,ell(p,(0,1.4575,.0912),(.0058,.0054,.0064)),.0090); d=smin(d,ell(m,(.0066,1.4550,.0846),(.0040,.0040,.0056)),.0060)
    d=smin(d,ell(p,(0,1.4290,.0735),(.0205,.0125,.0125)),.012)                           # muzzle under the lips
    crv=1.4290+.0040*np.clip(m[...,0]/.0195,0,1.3)**2                                    # smiling lip line
    pu=np.stack([m[...,0],p[...,1]-crv,p[...,2]],-1)
    tp=1+1.5*sm(.007,.019,m[...,0]); d=smin(d,ell(np.stack([pu[...,0],pu[...,1]*tp,pu[...,2]],-1),(.0050,.0030,.0822),(.0142,.0037,.0060))/tp,.0032); d=smin(d,ell(pu,(0,-.0046,.0828),(.0138,.0048,.0066)),.0030)
    gro=np.maximum(np.hypot(pu[...,1],np.maximum(0,.0850-p[...,2])*.5)-.0006,pu[...,0]-.0180); d=smax(d,-gro,.0030)
    d=smin(d,ear(m),.006)
    return d
def ear(m): q=m-np.array([.0760,1.4770,-.0060]); a=-.35; c,s=math.cos(a),math.sin(a); x=q[...,0]*c-q[...,2]*s; z=q[...,0]*s+q[...,2]*c; e=np.stack([x,q[...,1],z],-1); d=ell(e,(0,0,0),(.0060,.0270,.0165)); return smax(d,-ell(e,(.0065,.003,.002),(.0050,.0180,.0095)),.004)
def torso(p):
    m=mir(p); d=cap(p,(0,1.430,-.019),(0,1.300,-.029),.0288,.0325); d=smin(d,cap(m,(.018,1.322,-.036),(.135,1.262,-.028),.026,.038),.050); d=smin(d,ell(p,(0,1.180,-.022),(.128,.145,.080)),.05); d=smin(d,ell(m,(.150,1.255,-.026),(.043,.040,.042)),.04)
    d=smin(d,cap(m,(.014,1.289,.018),(.128,1.281,.002),.0062,.0075),.022)               # collar bones
    d=smax(d,-ell(p,(0,1.300,.040),(.0110,.0100,.0120)),.020); d=smin(d,cap(m,(.0125,1.292,.012),(.0400,1.428,-.026),.0058,.0090),.013)
    d=smin(d,ell(m,(.055,1.160,.036),(.052,.050,.046)),.035); return d
def finger(p,a,dirs,lens,r0,r1):
    d=None; q=np.asarray(a,float); n=len(lens)
    for i,(v,l) in enumerate(zip(dirs,lens)): e=q+norm(v)*l; c=cap(p,q,e,r0+(r1-r0)*i/n,r0+(r1-r0)*(i+1)/n); d=c if d is None else smin(d,c,.003); q=e
    return d
def arm(p,sh,el,wr,pd,pn,curl,thumb=1,s=1.0,grip=False,flat=False):
    """sh, el, wr joints; pd palm direction, pn palm normal (toward the held object)"""
    sh,el,wr=map(lambda v:np.asarray(v,float),(sh,el,wr)); pd=norm(pd); pn=norm(pn-np.dot(pn,pd)*pd); sd=np.cross(pd,pn)*thumb
    d=cap(p,sh,el,.0355,.0262); d=smin(d,cap(p,el,wr,.0262,.0182),.010); d=smin(d,cap(p,el*.80+wr*.20,el*.45+wr*.55,.0272,.0225),.020)
    pc=wr+pd*.045; Mx=np.stack([sd,pd,pn],1); q=(p-pc)@Mx; d=smin(d,ell(q,(0,0,0),(.0310,.0440,.0135)),.018)
    for i,(o,l) in enumerate(zip((.0215,.0075,-.0070,-.0205),(.92,1.02,.96,.78))):
        a=wr+pd*(.080-abs(i-1.2)*.004)+sd*o; d=smin(d,ell((p-a+pn*.0045)@Mx,(0,0,0),(.0070,.0085,.0062)),.0050); c=curl[i]; D=[pd*math.cos(c*k)+pn*math.sin(c*k)+sd*o*(.9-.5*k*.5) for k in (.45,1.25,2.0)]; d=smin(d,finger(p,a,D,[.034*l,.023*l,.019*l],.0082,.0062),.006)
    a=wr+pd*.022+sd*.024; D=[pd*.66+sd*.70+pn*.02,pd*.90+sd*.34+pn*.04,pd*.95+sd*.05+pn*.10] if flat else [pd*.72+sd*.62+pn*.30,pd*.86+sd*(.05 if grip else .25)+pn*(.65 if grip else .30),pd*.80-sd*.15+pn*.75]; d=smin(d,finger(p,a,D,[.036,.027,.022],.0098,.0072),.010); return d
def nails(b,wr,pd,pn,curl,thumb=1):
    wr=np.asarray(wr,float); pd=norm(pd); pn=norm(np.asarray(pn,float)-np.dot(pn,pd)*pd); sd=np.cross(pd,pn)*thumb
    for i,(o,l) in enumerate(zip((.0215,.0075,-.0070,-.0205),(.92,1.02,.96,.78))):
        q=wr+pd*(.080-abs(i-1.2)*.004)+sd*o
        for k,L in zip((.45,1.25,2.0),(.034*l,.023*l,.019*l)): c=curl[i]*k; e=norm(pd*math.cos(c)+pn*math.sin(c)+sd*o*(.9-.5*k*.5)); q=q+e*L
        bk=norm(pd*math.sin(c)-pn*math.cos(c)); s=norm(np.cross(e,bk)); P,F=icosphere(2); V=P*[.0043,.0066,.0013]; b.add('skin',V@np.stack([s,e,bk])+q-e*.0012+bk*.0054,F if np.dot(np.cross(s,e),bk)>0 else F[:,::-1],tint=(.90,.56,.55),crease=60)
# pose: gliding. the open right hand carries a little lotus light, the left trails outward for balance
SR=np.array([-.150,1.252,-.026]); ELR=np.array([-.232,1.030,.045]); WRR=np.array([-.196,1.082,.270]); PDR=norm([.10,.0,.99]); PNR=norm([0,1.,0]); CUR=(.17,.13,.14,.19); HOLD=(WRR+PDR*.080+PNR*.0245,.105,np.eye(3))                # an open, level palm: the dish of the lotus rests on it, the fingers lie under the rim
SL=np.array([.150,1.252,-.026]); ELL=np.array([.292,1.060,-.070]); WRL=np.array([.462,.930,-.020]); PDL=norm([.86,-.22,.40]); PNL=norm([-.10,-.95,-.10])
armR=lambda p: arm(p,SR,ELR,WRR,PDR,PNR,CUR,thumb=1,flat=True)
armL=lambda p: arm(p,SL,ELL,WRL,PDL,PNL,(-.06,.12,.22,.30),thumb=1)
def body(p): d=smin(head(p),torso(p),.024); return d
def grad(f,p,e=.0006): return norm(np.stack([f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e) for i in range(3)],-1))
def mesh(f,lo,hi,h,target,cut=None):
    lo=np.asarray(lo,float); hi=np.asarray(hi,float); n=np.ceil((hi-lo)/h).astype(int)+1; ax=[lo[i]+np.arange(n[i])*h for i in range(3)]; D=np.empty(n,np.float32)
    for i in range(0,n[0],24): g=np.stack(np.meshgrid(ax[0][i:i+24],ax[1],ax[2],indexing='ij'),-1); D[i:i+24]=f(g)
    V,F,_,_=marching_cubes(D,0.0,spacing=(h,h,h)); V=V+lo
    for _ in range(2): g=grad(f,V); V=V-g*f(V)[:,None]*.9
    if target and len(F)>target: V,F=fs.simplify(V.astype(np.float32),F.astype(np.int32),target_count=int(target),agg=3); V=np.asarray(V,float); g=grad(f,V); V=V-g*np.clip(f(V),-.002,.002)[:,None]
    N=grad(f,V); c=V[F]; fl=(np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])*N[F].mean(1)).sum(1)<0
    if fl.mean()>.5: F=F[:,::-1]
    return V,F,N
def okl(L,C,h): a=C*math.cos(math.radians(h)); b=C*math.sin(math.radians(h)); l=(L+.3963377774*a+.2158037573*b)**3; m=(L-.1055613458*a-.0638541728*b)**3; s=(L-.0894841775*a-1.2914855480*b)**3; return np.clip(np.array([4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s]),0,1)
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def skin_color(P):
    m=mir(P); base=okl(.865,.045,50); C=np.tile(base,(len(P),1)); mixc=lambda c,w: C*(1-w[:,None])+np.asarray(c)*w[:,None]
    front=sm(.02,.06,P[:,2])*sm(1.36,1.39,P[:,1]); ck=np.exp(-(((m[:,0]-.043)/.019)**2+((P[:,1]-1.4475)/.0125)**2))*front; C=mixc(okl(.745,.115,22),ck*.55)
    nt=np.exp(-((P[:,0]/.012)**2+((P[:,1]-1.455)/.010)**2))*front; C=mixc(okl(.77,.09,34),nt*.35)
    crv=1.4290+.0040*np.clip(m[:,0]/.0195,0,1.3)**2; yy=P[:,1]-crv; q_=np.clip(m[:,0]/.0205,0,1); bow=.0074*(1-q_**3.4)-.0014*np.exp(-(m[:,0]/.0028)**2); low=-.0096*(1-np.clip(m[:,0]/.0188,0,1)**2.2); w=sm(-.0012,.0010,np.minimum(bow-yy,yy-low))*sm(.0212,.0185,m[:,0])*front; C=mixc(okl(.615,.140,17),w*.88); C=mixc(okl(.42,.10,20),np.exp(-(yy/.0010)**2)*sm(.0205,.015,m[:,0])*front*.62); ns=np.exp(-(((m[:,0]-.0040)/.0020)**2+((P[:,1]-1.4518)/.0011)**2))*front; C=mixc(okl(.52,.08,30),ns*.6); lc=np.exp(-((almond(np.stack([m[:,0],P[:,1]-.0040,P[:,2]],-1)))/.0007)**2)*front*(P[:,1]>EY[1]+.004); C=mixc(okl(.60,.07,30),lc*.55)
    a=almond(np.stack([m[:,0],P[:,1],P[:,2]],-1)); sh=np.exp(-((np.maximum(a,0))/.0050)**2)*front*(P[:,1]>EY[1]-.002); C=mixc(okl(.62,.085,28),sh*.48); lin=np.exp(-((a)/.0011)**2)*front*(P[:,1]>EY[1]+.0008); C=mixc(okl(.24,.04,30),lin*.85)
    vd=norm(P-SC); hh=vd[:,1]-(HL0+HL1*vd[:,2]-.55*np.abs(vd[:,0])**2.2); C=mixc(okl(.56,.085,42),np.exp(-(np.maximum(0,-hh)/.085)**2)*sm(1.47,1.50,P[:,1])*(vd[:,2]>0)*.40)
    C=mixc(okl(.70,.115,28),sm(.0735,.0800,m[:,0])*sm(1.44,1.45,P[:,1])*sm(1.515,1.505,P[:,1])*.45); C=mixc(okl(.66,.085,32),sm(1.405,1.392,P[:,1])*sm(1.335,1.375,P[:,1])*sm(.070,.050,P[:,2])*sm(-.03,.02,P[:,2])*.42)
    return np.clip(C,0,1)

def add_mesh(b,mat,V,F,N,tint,w=0.0,UV=None):
    """keeps analytic normals by registering the finished arrays directly"""
    b.ready.setdefault(mat,[]).append(dict(P=V,N=N,U=UV if UV is not None else np.c_[V[:,0],V[:,1]],T=np.broadcast_to(tint,(len(V),3)).copy(),W=np.broadcast_to(np.asarray(w,float),len(V)).copy(),F=F))

# ------------------------------------------------------------------ face furniture
def eyes(b):
    for sg in (-1,1):
        c=EY*[sg,1,1]; P,F=icosphere(4); d=norm(np.array([sg*.05,-.015,1])); M=look(d); Q=P@M.T; t=P[:,2]; bulge=.0011*sm(.86,.95,t); V=c+Q*(ER+bulge)[:,None]; UV=np.c_[P[:,0],P[:,1]]; add_mesh(b,'eye',V,F,norm(Q),(1,1,1),0,UV)
        # upper lash band and individual lashes rooted on the lid margin
        x=np.linspace(-1,1,22); w=EW; up=lidu(x*w); ex=EY[0]+x*w; ey=EY[1]+up+.085*x*w; ez=EY[2]+np.sqrt(np.maximum((ER+.0016)**2-(ex-EY[0])**2-(ey-EY[1])**2,1e-9)); L=np.c_[ex*sg,ey,ez]
        rod(b,'lash',L+[0,.0003,.0006],.00105,6,scale=np.r_[.3,np.linspace(.6,1.45,20),.5])
        for i in range(4,22):
            k=(i-3)/18; p=L[i]; j=.5+.5*math.sin(i*2.4); o=norm(np.array([sg*(x[i]*.55+.20+.25*k),.40+.12*k,1.0-.35*k])); l=(.0030+.0056*k)*(.75+.45*j); rod(b,'lash',bezier([p,p+o*l*.65-[0,l*.16,0],p+o*l*.85+[sg*l*.12,l*.55,0]],7),.00062,5,scale=np.linspace(1.35,.12,7))
        x=np.linspace(-.75,.95,14); dn=lidd(x*w); ex=EY[0]+x*w; ey=EY[1]+dn+.085*x*w; ez=EY[2]+np.sqrt((ER+.0014)**2-(ex-EY[0])**2-(ey-EY[1])**2); L2=np.c_[ex*sg,ey,ez]
        rod(b,'lash',L2,.00030,5,scale=np.linspace(.4,1.2,14),tint=(1.6,1.2,1.1))
        for i in range(5,14,1): p=L2[i]; o=norm(np.array([sg*x[i]*.6,-.75,.6])); rod(b,'lash',[p,p+o*.0021],.00026,4,scale=[1,.2],tint=(1.5,1.2,1.1))
        # brows: fine hairs laid along an arch, on the skin
        n=46
        for i in range(n):
            if i: break
            t=i/(n-1); bx=.0130+.0390*t; by=1.5045+.0068*math.sin(min(1,t*1.15)*math.pi*.60)-.0060*max(0,t-.60)/.40; p=np.array([bx,by+rng.uniform(-.0014,.0014)*(1-t*.55)*.8*min(1,.35+t*4),.12]); p=project(p,(0,0,-1)); a=.52-.85*t; d=norm(np.array([math.cos(a),math.sin(a),-.35*t])); l=.0056-.0016*t; q=np.array([p,p+d*l*.5+[0,0,.0006],p+d*l]); q[1:]=[project(v+[0,0,.02],(0,0,-1))+[0,0,.0004] for v in q[1:]]; rod(b,'lash',q*[sg,1,1],.00085,4,scale=[.7,1.1,.2],tint=(3.4,2.5,1.8))
def brow(b):
    for sg in (-1,1):
        Q=[]
        for t in np.linspace(0,1,22): Q.append(project(np.array([.0135+.0375*t,1.5062+.0052*math.sin(min(1,t*1.12)*math.pi*.60)-.0056*max(0,t-.60)/.40,.12]),(0,0,-1))+[0,0,.0003])
        Q=np.array(Q); lock(b,Q*[sg,1,1],.0018,.0005,mat='lash',tint=(12.,8.2,4.6),taper=(.35,.95,1.0,.80,.50,.06),n=8,flat=np.tile([sg*.25,0.,1.],(22,1)))
        for i in range(38): t=i/37; k=min(20,int(t*20)); a=t*20-k; p=Q[k]*(1-a)+Q[k+1]*a+[0,rng.uniform(-.0013,.0013)*(1-.6*t),0]; tg=norm(Q[k+1]-Q[k]); d=norm(tg+np.array([0,.95*(1-t)**1.5-.10,0])); q=np.array([p-d*.0014,p+d*.0012,p+d*.0034]); q=np.array([project(v+[0,0,.02],(0,0,-1))+[0,0,.0006] for v in q]); rod(b,'lash',q*[sg,1,1],.00030,4,scale=[.8,1,.12],tint=tuple(np.array((10.,6.8,3.8))*rng.uniform(.75,1.2)))
def project(p,d,f=None):
    f=f or head; q=np.asarray(p,float).copy(); d=np.asarray(d,float)
    for _ in range(40): v=float(f(q[None])[0]); q=q+d*v*.8
    return q

# ------------------------------------------------------------------ hair
SC=np.array([0,1.527,-.014]); SR3=np.array([.0785,.0900,.0960])
def skull(p):
    d=ell(p,(0,1.527,-.014),(.0770,.0850,.0955)); d=smin(d,ell(p,(0,1.487,.018),(.0660,.0830,.0680)),.03); return smin(d,ell(p,(0,1.538,.032),(.0560,.0460,.0470)),.03)
def onhead(d,off):
    d=norm(d); one=d.ndim==1; D=np.atleast_2d(d); t=np.full(len(D),.13)
    for _ in range(14): t=t-skull(SC+D*t[:,None])*.95
    P=SC+D*(t[:,None]+off); return P[0] if one else P
def over(b,D,lo=0.):
    """height of the laid hair over the skull along the directions D, so that what is worn on the hair rests on it"""
    import trimesh; T=np.vstack([np.asarray(p[0],float).reshape(-1,3) for p in b.parts['hair']]); m=trimesh.Trimesh(T,np.arange(len(T)).reshape(-1,3),process=False); D=norm(np.asarray(D,float)); S=onhead(D,0.); p,i,_=m.ray.intersects_location(SC+D*.35,-D,multiple_hits=False); h=np.full(len(D),lo); h[i]=np.linalg.norm(p-SC,axis=1)-np.linalg.norm(S[i]-SC,axis=1); return np.maximum(h,lo)
def lock(b,pts,w,t,mat='hair',tint=(1,1,1),taper=(.55,1,1,.8,.08),n=8,flat=None):
    pts=np.asarray(pts,float); k=len(pts); s=np.interp(np.linspace(0,1,k),np.linspace(0,1,len(taper)),taper); T=norm(np.gradient(pts,axis=0)); out=pts-SC*[1,1,1] if flat is None else flat; out=out-(out*T).sum(1)[:,None]*T; out=norm(out); x=np.cross(out,T)
    for i in range(1,k): x[i]=norm(x[i]*.65+x[i-1]*.35)
    out=np.cross(T,x); a=np.arange(n+1)*TAU/n; ca,sa=np.cos(a),np.sin(a); sa=np.sign(sa)*np.abs(sa)**.8
    P=pts[:,None]+x[:,None]*(ca[None,:,None]*(w*s)[:,None,None])+out[:,None]*(sa[None,:,None]*(t*s**.7)[:,None,None]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; u0=rng.random()*3; UV=np.stack(np.broadcast_arrays(u0+a[None]/TAU*w*18,L[:,None]*2.2),-1).reshape(-1,2); F=grid_faces(k,n+1); V=P.reshape(-1,3)
    c=V[F[len(F)//2]]; 
    if np.dot(np.cross(c[1]-c[0],c[2]-c[0]),c.mean(0)-pts[k//2])<0: F=F[:,::-1]
    b.add(mat,V,F,UV,tint=tint,crease=80,w=np.repeat(np.linspace(0,1,k),n+1))
def tone(): return np.clip(np.array([1.0,.97,.86])*rng.uniform(.68,1.12)+rng.normal(0,.018,3),0,1.15)
def hair(b):
    # scalp shell so no skin shows between locks
    P,F=icosphere(4); hl=lambda v: np.where(v[:,2]>0, HL0+HL1*v[:,2]-.55*np.abs(v[:,0])**2.2, -1.0)      # hairline height over the forehead
    lev=lambda v: np.minimum(v[:,1]-hl(v),np.maximum(np.maximum(.10-v[:,2],.55-np.abs(v[:,0])),v[:,1]-.15))
    P,F=icosphere(5); g=lev(P); keep=g>0; fk=keep[F].any(1)&(P[F][:,:,2].max(1)>-2); V0=P.copy(); acc=np.zeros_like(P); cnt=np.zeros(len(P))    # rim corners are pulled back on to the hairline, so the edge is a clean curve
    for a,c in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)):
        ia,ic=F[:,a],F[:,c]; m=keep[ia]&~keep[ic]; lo,hi=P[ia[m]].copy(),P[ic[m]].copy()
        for _ in range(12): mid=norm((lo+hi)/2); k=(lev(mid)>0)[:,None]; lo=np.where(k,mid,lo); hi=np.where(k,hi,mid)
        np.add.at(acc,ic[m],lo); np.add.at(cnt,ic[m],1)
    rim=cnt>0; V0[rim]=norm(acc[rim]/cnt[rim][:,None]); P=V0; V=onhead(P,np.where(rim|~keep,.0002,.0026)[:,None] if False else .0002)+norm(P)*(.0024*np.clip(np.where(keep,g,0)/.10,0,1))[:,None]
    b.add('hair',V,F[fk],np.c_[P[:,0]*2,P[:,1]*2],tint=(.66,.62,.55),crease=80)
    # swept-back layers: roots on the hairline and parting, gathered low behind the head, then falling in waves
    part=.012
    def strand(root,exit_,end,w,t,off0,off1,wave,ph,amp,tnt,n1=12,n2=22):
        a=norm(root); e=norm(exit_); s=np.linspace(0,1,n1); D=norm(a[None]*(1-s[:,None])+e[None]*s[:,None]+np.array([0,.34,0])*np.sin(s*math.pi)[:,None]*.35); A=onhead(D,off0+(off1-off0)*s[:,None]); p0=A[-1]; v=norm(A[-1]-A[-2]); u=np.linspace(0,1,n2)[1:,None]; end=np.asarray(end,float); ln=np.linalg.norm(end-p0); B=(1-u)**3*p0+3*(1-u)**2*u*(p0+v*ln*.26)+3*(1-u)*u**2*(end+[0,ln*.45,-.012])+u**3*end
        wv=np.sin(u*wave*TAU+ph)*amp*u**.7; B=B+np.array([1.,0,0])*wv+np.array([0,0,1.])*np.cos(u*wave*TAU+ph)*amp*.55*u**.7; lock(b,np.vstack([A,B]),w,t,tint=tnt,taper=(.30,.85,1.05,1.1,1.05,.85,.12))
    def hairline(a):
        y=.2
        for _ in range(12): c=math.sqrt(max(0,1-y*y)); z=c*math.cos(a); x=c*math.sin(a); y=.5*y+.5*(max(HL0+HL1*z-.55*abs(x)**2.2,-.62) if z>0 else -.30+.5*z)
        c=math.sqrt(1-y*y); return np.array([c*math.sin(a),y,c*math.cos(a)])
    for layer in range(3):
        n=(24,16,12)[layer]
        for i in range(n):
            for sg in (-1,1):
                f=(i+.35+.3*rng.random())/n; r0=hairline(sg*(.05+f*2.0)); r0=norm(r0+np.array([0,.005+.05*rng.random()+.42*layer*(1-.5*f),-.36*layer*(1-f)])); ex=np.array([sg*(.015+.70*f),-.42-.18*rng.random(),-.86+.12*f]); xe=sg*(.02+.150*f)+rng.uniform(-.014,.014); ye=1.05-.04*layer-.09*(1-f)+rng.uniform(-.05,.03); end=(xe,ye,-.168-.010*layer+.030*f*f); strand(r0,ex,end,rng.uniform(.0110,.0155),rng.uniform(.0042,.0060),-.0012+.002*layer,.013+.006*(2-layer),1.6+rng.uniform(-.1,.1),sg*(1.2+f*1.5)+layer,.011,tone()*(1-.08*layer))
    # fine short hairs along the hairline soften the step from skin to lock
    for sg in (-1,1):
        for i in range(230):
            f=(i+rng.random())/230; r0=hairline(sg*(.02+f*1.75)); r0=norm(r0+[0,rng.uniform(-.040,.014)*(1 if i%3 else 1.5),0]); d1=norm(r0+np.array([sg*(.05+.05*f),.16-.10*f,-.20-.10*f])*rng.uniform(.7,1.3)); d2=norm(r0+np.array([sg*(.09+.09*f),.24-.22*f,-.44-.16*f])*rng.uniform(.8,1.2))
            lock(b,catmull([onhead(r0,.0001),onhead(norm(r0+d1),.0016),onhead(d1,.0030),onhead(d2,.0050)],9),rng.uniform(.0005,.0013),.0006,tint=tone()*1.05,taper=(.08,.7,1,.9,.4),n=4)
    # soft fringe, parted off centre: long side sweeps across the brow
    for sg in (-1,1):
        for i in range(13):
            f=i/12; q=rng.uniform(-.02,.02); long_=.5+.5*math.sin(i*1.9+sg); lo=.05 if sg<0 else 0.; r=onhead(np.array([.16+sg*(.02+.12*f),.80-.05*f,.60-.10*f]),.004); a1=onhead(np.array([.05+sg*(.14+.20*f)+q,.54+.12*f-lo,.84]),.0120-.003*f); a2=onhead(np.array([sg*(.44+.22*f),.16+.25*f+q-lo,.86-.14*f]),.0122-.002*f); a3=onhead(np.array([sg*(.86+.05*f),-.06+.14*f+q,.50-.06*f]),.0120); tip=a3+np.array([sg*(.001+.004*long_),-.034-.024*long_,-.008-.010*f]); tip2=tip+np.array([sg*(.006),-.022-.016*long_,.004]); lock(b,catmull([r,a1,a2,a3,tip,tip2],28),.0086+.0022*rng.random(),.0040,tint=tone(),taper=(.45,1,1.05,1,.8,.42,.03))
        # face-framing locks curl at the collar bone
        for j,(rx,ry,w,L) in enumerate(((.62,.60,.0105,.10),(.80,.44,.0110,.16),(.72,.52,.0085,.06))):
            r=onhead(np.array([sg*rx*.75,ry,.62]),.004); p=[r,onhead(np.array([sg*.92,.22,.36]),.0125+.002*j),onhead(np.array([sg*.97,-.30,.24]),.0145+.002*j),np.array([sg*(.084+.004*j),1.405,.020-.006*j]),np.array([sg*(.090+.006*j),1.355,.034-.008*j]),np.array([sg*(.082+.006*j),1.355-L*.55,.052-.008*j]),np.array([sg*(.098+.006*j),1.355-L,.058-.006*j])]; q=catmull(p,40); u=np.linspace(0,1,40); q[:,0]+=sg*np.sin(u*15+j)*.0080*u**1.5; q[:,2]+=np.cos(u*15+j)*.0090*u**1.5; lock(b,q,w,.0050,tint=tone(),taper=(.40,.9,1,1.05,1.1,1.0,.65,.06))
    # two twisted ropes from the temples meet at the back, where a lily clasp holds them; the ends go under it into the hair
    A=np.linspace(.92,math.pi-.035,96); dr=lambda sg: norm(np.c_[sg*np.sin(A),.52-.34*sm(.92,math.pi,A),np.cos(A)*.95]); top=np.maximum(over(b,dr(-1)),over(b,dr(1))); top=np.convolve(np.pad(np.maximum(cv2.dilate(top[:,None].astype(np.float32),np.ones((5,1)))[:,0],.0125),8,mode='edge'),np.hanning(19)[1:-1]/np.hanning(19).sum(),mode='same')[8:-8]
    for sg in (-1,1):
        Dn=dr(sg)
        for k in range(2):
            q=[]
            for n0,(a,d) in enumerate(zip(A,Dn)): ph=a*13+k*math.pi; t=norm(np.cross(d,(0,1,0))); n_=np.cross(t,d); q.append(onhead(d,top[n0]+.0035+.0050*math.sin(ph))+n_*math.cos(ph)*.0060)
            q=np.array(q); u=sm(.955,1.,np.linspace(0,1,96))[:,None]; q=q*(1-u)+u*(onhead(norm(np.array([0,.18,-.95])),top[-1]-.006)+[sg*-.004,-.004*k,0]); lock(b,q,.0078,.0062,tint=tone()*1.05,taper=(.30,.9,1,1,1,1,1,1,.95,.12),n=8)
    d=norm(np.array([0,.18,-.95])); p=onhead(d,top[-1]+.0085); lily(b,p,d,.0205,n=6,open_=1.12); P,F,U=lathe([(0,-.006),(.0085,-.006),(.0105,-.002),(.0085,.001),(0,.001)],16); b.add('silver',P@look(d,(0,1,0))[:,[0,2,1]].T+p-d*.001,F,U,crease=40)
    # a loose three-strand braid comes over the left shoulder
    C=catmull([(.030,1.440,-.095),(.075,1.392,-.078),(.112,1.335,-.040),(.112,1.288,.022),(.094,1.225,.074),(.086,1.150,.106),(.086,1.075,.112),(.090,1.000,.122)],130); T=norm(np.gradient(C,axis=0)); O=norm(C-np.array([0,0,-.03])*1.-C*[0,1,0]); O=norm(O-(O*T).sum(1)[:,None]*T); X=np.cross(T,O); s=np.linspace(0,1,130); fat=np.interp(s,[0,.15,.6,.955,1],[.8,1.1,1.0,.74,.16]); gt=np.interp(s,[0,.955,1],[1,1,.3])
    for k in range(3):
        for h in range(3): ph=s*46+k*TAU/3; q=C+X*(np.sin(ph)*.0135*fat)[:,None]+O*((np.sin(2*ph)*.0062+.002)*fat)[:,None]+X*((h-1)*.0032*gt)[:,None]+O*(-.0010*abs(h-1)); lock(b,q,.0074,.0064,tint=tone()*1.04,taper=(.6,1,1,1,1,1,1,1,1,1,1,1,.36),n=7,flat=O)        # the strands draw together under the tie
    e=C[-1]; d=T[-1]; P,F,U=lathe([(.0088,-.005),(.0112,-.003),(.0112,.003),(.0088,.005)],14,cum=True); b.add('silver',xf(P,np.stack([X[-1],-d,O[-1]],1),e),F,U,crease=40); lily(b,e+O[-1]*.013,O[-1],.0140,n=6,open_=1.05)
    for i in range(16): a=i*2.4; o=(X[-1]*math.cos(a)+O[-1]*math.sin(a)); lock(b,catmull([e,e+d*.022+o*.0062,e+d*.050+o*.0090,e+d*(.078+.016*rng.random())+o*.0025],14),.0040,.0032,tint=tone(),taper=(.6,1.1,1,.05),n=6)
def catmull(p,n):
    p=[np.asarray(v,float) for v in p]; p=[p[0]*2-p[1]]+p+[p[-1]*2-p[-2]]; m=len(p)-3; out=[]
    for t in np.linspace(0,m-1e-6,n): i=int(t); u=t-i; a,b_,c,d=p[i:i+4]; out.append(.5*((2*b_)+(-a+c)*u+(2*a-5*b_+4*c-d)*u*u+(-a+3*b_-3*c+d)*u**3))
    return np.array(out)

def petal_solid(L,Wd,t=.0012,cup=.35,curl=.5,nx=6,ny=10):
    """little metal or cloth petal: base at origin, runs along +y, faces +z"""
    v=np.linspace(0,1,ny+1); u=np.linspace(-1,1,nx+1); VV,UU=np.meshgrid(v,u,indexing='ij'); w=Wd*.5*np.sin(np.pi*np.clip(.06+.94*VV,0,1)**.85)**.8*(1-.9*VV**9); z=cup*Wd*.5*UU**2*np.sin(np.pi*VV)+curl*L*VV**2.2*.5; F0=np.stack([UU*w,VV*L,z],-1); F=grid_faces(ny+1,nx+1); a=F0.reshape(-1,3); return np.vstack([a,a-[0,0,t]]),np.vstack([F[:, ::-1],F+len(a)])
def lily(b,c,d,s,mat='silver',n=6,open_=.9,heart='gem',up=(0,1,0)):
    """lily rosette facing d: two whorls of petals and a pearl heart"""
    M=look(d,up)
    for k in range(n): a=k*TAU/n; o=open_ if k%2==0 else open_*.80; P,F=petal_solid(s*(1 if k%2==0 else .88),s*.46,s*.04); R=rotz(a)@rotx(math.pi/2-o); b.add(mat,(P@R.T)@M.T+c,F,crease=50)
    P,F=icosphere(2); b.add(heart,P*s*.17+c+M[:,2]*s*.13,F,crease=80)
def tiara(b):
    di=lambda a: norm(np.array([math.sin(a)*.98,.80+.05*math.cos(a),math.cos(a)*.56])); A0=np.linspace(-1.30,1.30,131); top=over(b,np.array([di(a) for a in A0]),.004); top=np.convolve(np.pad(top,14,mode='edge'),np.hanning(15)[1:-1]/np.hanning(15).sum(),mode='same')[14:-14]; pt=lambda a,off: onhead(di(a),float(np.interp(a,A0,top))+off)          # laid on the locks, a hair's breadth into them
    A=np.linspace(-1.27,1.27,72); band=[pt(a,-.0004-.0095*sm(1.02,1.24,abs(a))) for a in A]; rod(b,'silver',band,.0017,8,scale=np.interp(np.abs(A),[0,.8,1.25],[1.25,1.05,.5])); rod(b,'silver',[p+norm(p-SC)*.0035+[0,.0040,0] for p in band],.0009,6,scale=np.interp(np.abs(A),[0,.8,1.25],[1.2,1,.4]))
    for i,a in enumerate(np.linspace(-.92,.92,13)):
        p=pt(a,.0022); d=norm(np.array([math.sin(a),.10,math.cos(a)*.9])); k=abs(i-6)
        if k==0: lily(b,p+np.array([0,.0175,.002]),norm(np.array([0,.18,1])),.0215,n=6,open_=1.02); continue
        if k%2==1:                                                                         # rising lily buds, smaller toward the ears
            h=.030*math.exp(-((k-1)/3.6)**2)+.006
            for o in (-.42,0,.42): P,F=petal_solid(h*(1.15 if o==0 else .85),h*.40,.0009,curl=.25); M=look(d); b.add('silver',(P@rotz(-o-a*.10).T)@M.T+p,F,crease=50)
            P,F=icosphere(2); b.add('pearl',P*(.0021+.0004*(6-k))+p+d*.0020+[0,.001,0],F,crease=80)
        else:
            for sg in (-1,1): P,F=petal_solid(.0125,.0060,.0008,curl=.2); M=look(d); b.add('silver',(P@rotz(-sg*1.02).T)@M.T+p+[0,.002,0],F,crease=50)
            P,F=icosphere(2); b.add('gem',P*.0026+p+d*.002+[0,.0055,0],F,crease=20)
# ------------------------------------------------------------------ gown
WY=1.022
def torso_r(th,y):
    """elliptic bodice sections: waist, ribs, bust, back"""
    ks=[(.985,.118,.096,.0),(1.022,.101,.080,.0),(1.065,.106,.083,.004),(1.11,.120,.091,.010),(1.155,.133,.096,.018),(1.19,.136,.092,.016),(1.225,.137,.086,.008),(1.255,.140,.078,.0)]; Y=[k[0] for k in ks]; a=np.interp(y,Y,[k[1] for k in ks]); c=np.interp(y,Y,[k[2] for k in ks]); z0=np.interp(y,Y,[k[3] for k in ks])
    x=np.sin(th)*a; z=np.cos(th)*c+z0-.018; bust=np.exp(-((np.abs(x)-.056)/.040)**2-((y-1.158)/.040)**2)*np.clip(np.cos(th),0,1)**.7*.018; return x,z+bust
PROF=([0,.05,.13,.26,.45,.70,.90,1.],[.103,.146,.192,.246,.315,.396,.462,.500])
def bodice_xz(th,y,gap=.0046):
    """the bodice: its own cut, eased out wherever the body under it is fuller"""
    X,Z=torso_r(th,y); X=X*1.045+.002*np.clip(X/.012,-1,1); Z=(Z+.018)*1.05-.018; X,Z,Y_=np.broadcast_arrays(X,Z,np.asarray(y,float)); r=np.hypot(X,Z+.018); u=np.stack([X/r,0*r,(Z+.018)/r],-1); c=np.stack([0*r,Y_,0*r-.018],-1); t=np.full(r.shape,.26)
    for _ in range(40): t=np.maximum(t-body((c+u*t[...,None]).reshape(-1,3)).reshape(r.shape)*.9,.03)
    n=np.clip(t+gap-r,0,.022); return X,Z,u,n
def bodice(th,y,gap=.0046):
    X,Z,u,n=bodice_xz(th,y,gap)
    if n.ndim==2 and min(n.shape)>4: n=cv2.GaussianBlur(cv2.dilate(np.hstack([n[:,-9:-1],n,n[:,1:9]]).astype(np.float32),np.ones((3,7))),(0,0),1.6)[:,8:-8]
    return X+u[...,0]*n,Z+u[...,2]*n
def skirt(th,v,off=0.,fold=1.):
    """point on the bell of the skirt; v 0 waist .. 1 hem, past 1 the cloth goes on under water. gathers open from the seam into long folds, the back runs out into a train"""
    r=np.interp(v,*PROF)+.16*np.maximum(0,v-1); f=0; k=sm(0.,.12,v)
    for n,a,p,q in ((8,.42,.6,.5),(13,.50,2.1,-.4),(21,.34,4.0,.3),(34,.14,1.1,0.)): s=np.sin(n*th+p+q*np.sin(v*2.2+p)*3); f=f+a*(1-np.abs(s)**.75*1.35)*(1 if n<30 else np.exp(-v*3))
    r=r+f*(.003+.040*v**.9)*np.minimum(1,v*14+.25)*fold+off; bk=np.clip(-np.cos(th),0,1); y=WY-(WY-.014)*v; fr=np.clip(np.cos(th),0,1); e=.0014+.09*off+.0012*f*fold
    x=np.sin(th)*r*(1+.10*bk*v**2); z=np.cos(th)*r*(1-.12*np.exp(-v*6)); return np.stack([np.sin(th)*(.1076+e)*(1-k)+x*k,y,(np.cos(th)*(.0842+e)*(1-k)+z*k)-.018-.42*bk**1.2*v**2.4-.045*v*fr**2],-1)
def catmull1(p,n): return catmull([np.asarray(q,float) for q in p],n)
def petals(b,tier,n,L,aw,off,phase,edge='gold',v0=0.,skip=()):
    for k in range(n):
        if k in skip: continue
        tc=phase+k*TAU/n; m,q=34,17; v=np.linspace(0,1,m); u=np.linspace(-1,1,q); VV,UU=np.meshgrid(v,u,indexing='ij'); l=L*(1+.05*math.sin(k*2.4+tier)); w=(.66+.50*VV)*np.maximum(0,1-VV**3.0)**.66; th=tc+UU*aw*w
        lift=off+.010*VV+.036*VV**3+.050*np.clip((VV-.70)/.30,0,1)**2+.020*UU**2*VV**.7-.004*np.exp(-(UU/.09)**2)*VV; P=skirt(th,v0+VV*l,lift,.45); P[...,1]+=.045*np.clip((VV-.72)/.28,0,1)**2+.004*np.sin(UU*7+k)*VV**2
        F=grid_faces(m,q)[:, ::-1]; N=norm(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0))); c=P.mean((0,1))-np.array([0,P[...,1].mean(),-.05]); N=N if (N.mean((0,1))*c).sum()>0 else -N; i0=int(m*.86); N[i0:]=N[i0-1:i0]; N=norm(cv2.GaussianBlur(N,(0,0),1.6,borderType=cv2.BORDER_REPLICATE)); UV=np.stack([.04+.92*(UU*.5+.5),.445+.41*VV],-1).reshape(-1,2); tn=tuple(np.array([1,1,1])*(1-.05*tier)*(1+.03*math.sin(k*3.1))); W=(v0+VV*l).reshape(-1)
        c=P.reshape(-1,3)[F[len(F)//2]]; out=np.dot(np.cross(c[1]-c[0],c[2]-c[0]),N[m//2,q//2])>0; F=F if out else F[:, ::-1]
        b.add('dress',P.reshape(-1,3),F,UV,crease=180,w=W,tint=tn); b.add('dress',(P-N*.0034).reshape(-1,3),F[:, ::-1],UV,crease=180,w=W,tint=(.80,.78,.86))
        E=np.vstack([P[:,0],P[::-1,-1][1:]]); ew=np.r_[(v0+v*l),(v0+v*l)[::-1][1:]]; rod_w(b,edge,E,.0019,6,ew)
def rod_w(b,mat,pts,r,n,w):
    pts=np.asarray(pts,float); d=np.r_[1,np.linalg.norm(np.diff(pts,axis=0),axis=1)]>1e-5; pts=pts[d]; P,F,U=sweep(pts,ring(r,n),caps=False); b.add(mat,P,F,U,crease=60,w=np.repeat(np.asarray(w)[d],n+1))
def gown_layers(b):
    """every layer of cloth at one height sways by the same amount, so an under layer can never be dragged through the one above it"""
    for m,L in b.parts.items():
        for i,(C,U,T,Ww,cr,te) in enumerate(L):
            if m in ('dress','chemise','gold') and Ww.max()>0: L[i]=(C,U,T,np.clip((WY-C[...,1])/(WY-.014),0,1),cr,te)
def gown(b):
    n=288; m=88; th=np.linspace(0,TAU,n+1); v=1.085*np.linspace(0,1,m)**.94; T,Vv=np.meshgrid(th,v); P=skirt(T,Vv); UV=np.stack([T/TAU,np.where(Vv<1,Vv*.42,.424)],-1); F=grid_faces(m,n+1)[:, ::-1]; b.add('dress',P.reshape(-1,3),F,UV.reshape(-1,2),crease=180,w=Vv.reshape(-1))
    Pi=skirt(T,Vv,-.006); b.add('dress',Pi.reshape(-1,3)[(m-12)*(n+1):],grid_faces(12,n+1),np.tile([.5,.02],((12)*(n+1),1)),crease=180,w=np.repeat(v[m-12:],n+1),tint=(.55,.5,.6))
    # two whorls of lily petals, opening at the front
    petals(b,1,8,.90,.52,.010,TAU/16); petals(b,0,8,.66,.47,.026,0.); petals(b,2,9,.34,.40,.040,TAU/18); gown_layers(b)
    neck=lambda t: 1.200+.026*np.exp(-((np.abs(np.sin(t))-.40)/.20)**2)*(np.cos(t)>0)+.012*np.abs(np.sin(t))**3+.004*(np.cos(t)<0)-.016*np.exp(-(np.sin(t)/.13)**2)*(np.cos(t)>0)
    t=np.linspace(0,TAU,193); vv=np.linspace(0,1,44); TT,VV=np.meshgrid(t,vv); ytop=neck(TT); yy=.990+(ytop-.990)*VV; X,Z=bodice(TT,yy); Pb=np.stack([X,yy,Z],-1); b.add('dress',Pb.reshape(-1,3),grid_faces(44,193),np.stack([TT/TAU,.88+(1-VV)*.11],-1).reshape(-1,2),crease=180,w=0,tint=(1,1,1)); top=Pb[-1]
    inn=top*[.955,1,.95]-[0,.012,0]; b.add('dress',np.vstack([top,inn]),grid_faces(2,193),np.tile([.5,.02],(386,1)),crease=180); rod(b,'silver',top[:-1]+[0,.001,0],.0022,7,closed=True)
    P,F=icosphere(2)
    for a in np.linspace(0,TAU,73)[:-1]: q=np.array([np.interp(a,t,top[:,i]) for i in range(3)]); b.add('pearl',P*.0030+q+norm((q-[0,q[1],-.018]))*.0012+[0,.0042,0],F,crease=80)
    # a folded sash covers the seam of bodice, skirt and petals, and runs to a point in front
    tl=np.linspace(0,TAU,289); yb=.998-.046*np.clip(np.cos(tl),0,1)**9-.012*np.clip(-np.cos(tl),0,1)**5; yt=1.045+.006*np.clip(np.cos(tl),0,1)**3; rows=[]; K=[0,.05,.14,.27,.40,.53,.66,.79,.91,.98,1.]; cen=np.array([0,0,-.018])
    for k in K:
        y=yt+(yb-yt)*k; BX,BZ=bodice(tl,np.maximum(y,WY)); vv_=(WY-y).clip(0)/(WY-.014); u_=norm(np.c_[np.sin(tl)*1.076,0*tl,np.cos(tl)*.842]); r_=np.hypot(BX,BZ+.018); r0_=r_
        for fo in (0.,.45): S_=skirt(tl,vv_,.054,fo); a_=np.unwrap(np.arctan2(S_[:,0],S_[:,2]+.018)); r_=np.maximum(r_,np.interp(np.unwrap(np.arctan2(u_[:,0],u_[:,2])),a_,np.hypot(S_[:,0],S_[:,2]+.018)))
        r_=r0_+(r_-r0_)*np.clip(1-(y-WY)/.020,0,1); r_=np.pad(r_[:-1],12,mode='wrap'); r_=cv2.GaussianBlur(cv2.dilate(r_[None].astype(np.float32),np.ones((1,9))),(0,0),2.5)[0,12:-12]; r_=np.r_[r_,r_[0]]+(-.0005 if k==0 else .0030+(.0013*math.sin(k*math.pi*7) if k<1 else 0)); rows.append(cen+u_*r_[:,None]+np.c_[0*y,y,0*y])
    b.add('sash',np.concatenate(rows),grid_faces(len(K),289),crease=180); rod(b,'silver',rows[-2][:-1],.0016,6,closed=True); rod(b,'silver',rows[1][:-1],.0013,6,closed=True)
    q=rows[-3][0]; lily(b,q+np.array([0,.004,.0045]),norm(np.array([0,.10,1])),.0265,n=6,open_=1.16); lily(b,np.array([0,1.196,.0985]),norm(np.array([0,.25,1])),.0135,n=6,open_=1.1)
    for sg in (-1,1): sleeve(b,sg)
    Q=catmull([(-.046,1.330,-.030),(-.040,1.314,.012),(-.018,1.292,.034),(0,1.282,.0425),(.018,1.292,.034),(.040,1.314,.012),(.046,1.330,-.030),(.0,1.334,-.071),(-.046,1.330,-.030)],72)[:-1]
    Q=np.array([project(q+norm(q-np.array([0,q[1],-.02]))*.02,-norm(q-np.array([0,q[1],-.02])),body)+norm(q-np.array([0,q[1],-.02]))*.0012 for q in Q]); rod(b,'silver',Q,.0009,6,closed=True); pz=Q[np.argmin(Q[:,1])]; P,F,U=lathe([(0,-.0075),(.0036,-.0035),(.0040,0),(.0022,.0045),(0,.0065)],10); b.add('gem',P+pz+[0,-.0075,.0016],F,U,crease=12)
def on_skin(P,gap,hug):
    """carry cloth clear of shoulder and arm: never nearer than gap, and drawn onto the skin where hug is 1"""
    f=lambda p: np.minimum(np.minimum(body(p),armL(p)),armR(p)); e=np.eye(3)*.0008; P=P.copy()
    for _ in range(9): d=f(P); g=norm(np.stack([f(P+q)-f(P-q) for q in e],-1)); m=np.where(d<gap,gap-d,(gap-d)*hug); P+=g*m[:,None]*.85
    return P
def sleeve(b,sg):
    """three lily petals cupped round each shoulder, tips turning out"""
    c0=np.array([sg*.150,1.243,-.024]); e=(ELR if sg<0 else ELL); ax=norm(e-c0); x=norm(np.cross(ax,(0,0,1))); y=np.cross(ax,x); o0=math.atan2(np.dot([sg,.25,0],y),np.dot([sg,.25,0],x))
    for j,(da,L,r0) in enumerate(((-1.25,.105,.0445),(1.25,.105,.0445),(2.6,.09,.0440),(0.,.135,.0475))):
        m,q=16,11; v=np.linspace(0,1,m); u=np.linspace(-1,1,q); VV,UU=np.meshgrid(v,u,indexing='ij'); w=(.80+.35*VV)*np.maximum(0,1-VV**2.8)**.7; a=o0+da+UU*1.05*w; r=r0+.010*np.sin(VV*math.pi)+.030*VV**2.2+.006*UU**2*VV; rise_=.040+.010*np.cos(a-o0); P=c0+ax*(-rise_+(rise_+L)*VV)[...,None]+x*(np.cos(a)*r)[...,None]+y*(np.sin(a)*r)[...,None]
        P=on_skin(P.reshape(-1,3),.0030+.0014*(j%2)+.0010*UU.ravel()**2+.0035*VV.ravel(),1-sm(.06,.42,VV).ravel()).reshape(P.shape); F=grid_faces(m,q); c=P.reshape(-1,3)[F[len(F)//2]]; o=c.mean(0)-(c0+ax*.03); F=F if np.dot(np.cross(c[1]-c[0],c[2]-c[0]),o)>0 else F[:, ::-1]; UV=np.stack([.04+.92*(UU*.5+.5),.445+.41*(.30+.70*VV)],-1).reshape(-1,2); b.add('dress',P.reshape(-1,3),F,UV,crease=180); D=norm(np.cos(a)[...,None]*x+np.sin(a)[...,None]*y); b.add('dress',(P-D*.0018).reshape(-1,3),F[:, ::-1],UV,crease=180,tint=(.8,.78,.86)); rod_w(b,'silver',np.vstack([P[:,0],P[::-1,-1][1:],P[0,::-1][1:-1]]),.0014,6,np.zeros(2*m-1+q-2))
def cape(b):
    """a length of silk gauze from the shoulder clasps, lifting behind her as she glides"""
    m,q=48,97; v=np.linspace(0,1,m); u=np.linspace(-1,1,q); VV,UU=np.meshgrid(v,u,indexing='ij'); half=np.interp(VV,[0,.12,.5,1],[.128,.150,.36,.60]); x=UU*half; y=np.interp(VV,[0,.15,.5,.8,1],[1.275,1.10,.62,.26,.055])-(1-VV)**3*.090*(1-UU**2)+.05*VV*UU**2*np.sin(VV*3); z=np.interp(VV,[0,.12,.30,.6,1],[-.075,-.135,-.225,-.46,-.98])-.040*(1-UU**2)*(1-VV)-.10*VV*(1-UU**2); f=np.sin(UU*17+1.5*np.sin(VV*2.1))*.55+np.sin(UU*29+2)*.30+np.sin(UU*47)*.15; z=z+f*(.004+.060*VV**1.1); x=x+np.cos(UU*17+1.5*np.sin(VV*2.1))*.020*VV
    P=np.stack([x,y,z],-1); P[:14]=on_skin(P[:14].reshape(-1,3),.0045,0.).reshape(P[:14].shape); cl=[P[0,0].copy(),P[0,-1].copy()]; b.add('veil',P.reshape(-1,3),grid_faces(m,q),np.stack([UU*.5+.5,VV],-1).reshape(-1,2),crease=180,w=VV.reshape(-1)**1.2*1.15)
    for q in cl: n_=grad(body,q[None])[0]; lily(b,q+n_*.0035,n_,.0150,n=6,open_=1.18)
def headcut(p): m=mir(p); d=body(p); return smax(d,-smax(np.maximum(almond(m),EY[2]+.002-p[...,2]),np.linalg.norm(m-EY,axis=-1)-(ER+.010),.001),.0009)
def skin_part(i):
    if i==0: return mesh(headcut,(-.092,1.3350,-.125),(.092,1.640,.120),.00125,52000)
    if i==1: return mesh(lambda p: smin(body(p),smin(armL(p),armR(p),.001),.03),(-.21,1.095,-.115),(.21,1.340,.10),.0024,17000)
    if i==2: return mesh(armL,(.10,.78,-.16),(.68,1.30,.18),.0021,20000)
    return mesh(armR,(-.31,.98,-.09),(-.09,1.30,.46),.0021,20000)

def smooth(a,F,P,it=5):
    from scipy.sparse import csr_matrix
    q=np.unique(np.round(P,5),axis=0,return_inverse=True)[1].reshape(-1); n=q.max()+1; f=q[F]; i=np.r_[f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]]; j=np.r_[f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]]; M=csr_matrix((np.ones(len(i)),(i,j)),shape=(n,n)); d=np.asarray(M.sum(1)).ravel()+1e-9; v=np.bincount(q,a,n)/np.maximum(1,np.bincount(q,minlength=n))
    for _ in range(it): v=.35*v+.65*(M@v)/d
    return v[q]
def main(out):
    import pickle,time; t0=time.time(); b=Builder(); b.ready={}; arm_b=Builder(); arm_b.ready={}
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: (head_,should_,la,ra)=pool.map(skin_part,range(4),chunksize=1)
    for (V,F,N),B_ in ((head_,b),(should_,b),(la,b),(ra,arm_b)): add_mesh(B_,'skin',V,F,N,skin_color(V))
    print('skin',round(time.time()-t0,1))
    eyes(b); brow(b); nails(b,WRL,PDL,PNL,(-.06,.12,.22,.30)); nails(arm_b,WRR,PDR,PNR,CUR); hair(b); tiara(b); gown(b); cape(b); from props import lotus; hold=HOLD[0]; lotus(arm_b,hold,0.,HOLD[1]); tip=(hold+PNR*.04).tolist(); print('dressed',round(time.time()-t0,1))
    def fin(B):
        o={}
        for m in set(B.parts)|set(B.ready):
            L=list(B.ready.get(m,[])); 
            if m in B.parts: L.append(B.finalize(m))
            off=0; fs_=[]
            for x in L: fs_.append(x['F']+off); off+=len(x['P'])
            o[m]={k:np.concatenate([x[k] for x in L]) for k in 'PNUTW'}; o[m]['F']=np.concatenate(fs_)
        return o
    B=fin(b); A=fin(arm_b); 
    for n,g in (('body',B),('arm',A)): print(n,{k:len(v['F']) for k,v in g.items()})
    # self occlusion so cloth, hair and chin shade one another
    import trimesh; from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    allP=[];allF=[];o=0
    for g in (B,A):
        for m,x in g.items(): allP.append(x['P']);allF.append(x['F']+o);o+=len(x['P'])
    allP.append(np.array([[-6,0,-6],[6,0,-6],[6,0,6],[-6,0,6]]));allF.append(np.array([[0,1,2],[0,2,3]])+o); PP=np.concatenate(allP);FF=np.concatenate(allF); s=rs.EmbreeScene(); TriangleMesh(s,PP[FF].astype(np.float32)); r=np.random.default_rng(1); K=64
    for g in (B,A):
        for m,x in g.items():
            n=x['N']/(np.linalg.norm(x['N'],axis=1,keepdims=True)+1e-9); k=len(n); d=r.normal(size=(k,K,3)); d/=np.linalg.norm(d,axis=-1,keepdims=True); d=d+n[:,None]*1.001; d/=np.linalg.norm(d,axis=-1,keepdims=True); oo=np.repeat(x['P']+n*.0022,K,0); h=s.run(oo.astype(np.float32),d.reshape(-1,3).astype(np.float32),dists=np.full(k*K,.55,np.float32),query='OCCLUDED')<0; ao=h.reshape(k,K).mean(1); x['ao']=smooth(ao,x['F'],x['P'])
    pickle.dump(dict(body=B,arm=A,tip=tip,shoulder=SR.tolist()),open(out,'wb')); print('done',round(time.time()-t0,1))
if __name__=='__main__': main(sys.argv[1])
