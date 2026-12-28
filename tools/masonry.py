"""Building parts used by the castle, the bridge and the pier. Each opening is cut, lined, glazed and barred; nothing is painted on.
`w` on room / glass / flame parts carries the moment (0..1) at which that light comes on."""
from geo import *
rng=np.random.default_rng(20261229)
def jit(c,a): c=np.asarray(c,float); return np.clip(c*(1+rng.uniform(-a,a)+rng.uniform(-a*.35,a*.35,3)),0,1)
def orient(P,F):
    c=P[F]-P.mean(0); return F if (c[:,0]*np.cross(c[:,1],c[:,2])).sum()>0 else F[:,::-1]
def orient_up(P,F,d=(0,.7,.7)):
    """turn every triangle to face the way d points"""
    F=np.asarray(F); n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); return np.where(((n@np.asarray(d,float))<0)[:,None],F[:,::-1],F)
def tri4(F): F=np.asarray(F); return np.vstack([F[:,[0,1,2]],F[:,[0,2,3]]])
def arch_top(L,u,y0,y1): ys=np.linspace(y0,y1,140); k=inside(np.c_[np.full(140,u),ys],L); return ys[k].max() if k.any() else y0
def half(L,cu,w,y): us=np.linspace(0,w/2,70); k=inside(np.c_[cu+us*.999,np.full(70,y)],L); return us[k].max() if k.any() else 0
HIDE=[]                                                                                                     # filled by castle.py
def furnish(b,W,cu,y0,w,h,z,pick):
    """what stands in the room behind a window: shelves, a table with a vase, a chandelier or a high chair back"""
    k=pick%5; q=dict(tint=(.55,.42,.34)); s=1 if pick%2 else -1
    if k==0:
        for i in range(3): wbox(b,'oak',W,cu+s*w*.16,y0+h*(.10+.24*i),z,w*.62,.05,.24,.01,**q); [wbox(b,'oak',W,cu+s*w*.16+w*(.09*j-.24),y0+h*(.10+.24*i)+.15,z,w*.055,.20+.05*((i*3+j*5)%3),.16,0,tint=((.62,.20,.18),(.20,.34,.36),(.60,.46,.22),(.34,.22,.32))[(i+j*2+pick)%4]) for j in range(6) if (i*7+j+pick)%5]
    elif k==1:
        wbox(b,'oak',W,cu,y0+h*.16,z+.2,w*.78,.06,.5,.01,**q); P,F,U=lathe([(.05,0),(.11,.06),(.13,.16),(.07,.27),(.05,.32),(.08,.36)],12); b.add('terracotta',P+W(np.array([cu+s*w*.18]),np.array([y0+h*.16+.03]),np.array([z+.2]))[0],F,U)
        for i in range(9): a=i*2.4; r=.05+.02*(i%4); wbox(b,'leaf',W,cu+s*w*.18+math.cos(a)*r*2.2,y0+h*.16+.42+.05*(i%5),z+.2+math.sin(a)*r,.10,.13,.05,.02,tint=(.6,.8,.5) if i%3 else (1.,.62,.60))
    elif k==2:
        P,F,U=sweep([(math.cos(a)*w*.24,0,math.sin(a)*w*.24) for a in np.linspace(0,TAU,16)[:-1]],ring(.022,6),closed=True); c=W(np.array([cu]),np.array([y0+h*.60]),np.array([z+.35]))[0]; b.add('brass',P+c,F,U); bar(b,'brass',c,c+[0,h*.38,0],.014,5)
        for i in range(6): a=TAU*i/6; bar(b,'wax',c+[math.cos(a)*w*.24,0,math.sin(a)*w*.24],c+[math.cos(a)*w*.24,.13,math.sin(a)*w*.24],.02,5)
    elif k==3:
        wbox(b,'oak',W,cu-s*w*.14,y0+h*.24,z+.1,w*.40,h*.46,.07,.03,**q); wbox(b,'fabric' if False else 'curtain',W,cu-s*w*.14,y0+h*.25,z+.15,w*.30,h*.34,.04,.03,tint=(.42,.10,.12))
DRAPE=((.46,.105,.115),(.46,.29,.095),(.10,.235,.27),(.55,.45,.34))
def window(b,W,cu,y0,w,h,order,kind='round',t=.5,bars=(1,3),s=1.,tracery=False,room=True,warm=1.,curtain=True,sill=True):
    at=W(np.array([cu]),np.array([y0]),np.zeros(1))[0]
    if any(np.abs(at-q).max()<.45 for q in HIDE): return None                                               # nobody opens a window behind a tower or into a roof
    pick=int(abs(at[0]*13.1+at[1]*7.7+at[2]*5.3)*3); n=7 if w>.7 else 4; o=arch_outline(w,h,kind,n,cu,y0); L=np.asarray(o)
    loop_sweep(b,'trim',W,o,[(0,.02),(0,-t)],crease=30)
    if s>.5: loop_sweep(b,'trim',W,o,[(.20*s,-.02),(.20*s,.05*s),(.15*s,.085*s),(.06*s,.085*s),(.03*s,.045*s),(0,.045*s),(0,0)],crease=30)
    else: loop_sweep(b,'trim',W,o,[(.10,-.02),(.10,.05),(0,.05),(0,0)],crease=30)
    if sill:
        wbox(b,'trim',W,cu,y0-.07*s,.07*s,w+.52*s,.15*s,.30*s,.025)
        if s>.7:
            for sx in (-1,1): wbox(b,'trim',W,cu+sx*(w/2+.06*s),y0-.24*s,.03*s,.13*s,.2*s,.17*s,.03)
    fd=-t*.55; fr=.05*max(s,.6); loop_sweep(b,'lead',W,o,[(0,fd-.03),(0,fd+.04),(-fr,fd+.04),(-fr,fd-.03)],crease=20)
    nv,nh=bars
    for i in range(nv): u=cu-w/2+w*(i+1)/(nv+1); yt=arch_top(L,u,y0,y0+h); wbox(b,'trim' if tracery else 'lead',W,u,(y0+yt)/2,fd,(.11 if tracery else .04)*max(s,.7),yt-y0,.12 if tracery else .045,.012)
    for j in range(nh):
        y=y0+h*.97*(j+1)/(nh+1); hw=half(L,cu,w,y)
        if hw>.08: wbox(b,'lead',W,cu,y,fd,2*hw,.03*max(s,.7),.035,.005)
    if tracery:                                                                                              # two lancets and an oculus, cut through a stone slab
        r=w*.21; oc=np.array([(cu+math.cos(a)*r,y0+h*.76+math.sin(a)*r) for a in np.linspace(0,TAU,17)[:-1]]); lw=w*.40; lc=[arch_outline(lw,h*.60,'gothic',5,cu+sx*w*.245,y0) for sx in (-1,1)]
        P,F,_=extrude([offset(L,-.01),oc,*[offset(l,-.02) for l in lc]],fd-.06,fd+.06); b.add('trim',W(P[:,0],P[:,1],P[:,2]),F,P[:,:2],crease=25)
        k=6
        for q in range(k): a=TAU*q/k; c=np.array([cu+math.cos(a)*r*.55,y0+h*.76+math.sin(a)*r*.55]); P,F,_=box((0,0,0),(.05,.05,.05),.01); wbox(b,'trim',W,c[0]+math.cos(a)*r*.3,c[1]+math.sin(a)*r*.3,fd,.06,.06,.1,.012)
    P2,T=cdt([L],[]); b.add('stained' if tracery else 'wglass',W(P2[:,0],P2[:,1],np.full(len(P2),fd-.005)),T,P2-[cu,y0],w=order)
    if room:
        dp=1.5; In=offset(L,.14); m=len(L); R=[W(L[:,0],L[:,1],np.full(m,-t)),W(In[:,0],In[:,1],np.full(m,-t-.02)),W(In[:,0],In[:,1],np.full(m,-t-dp))]; y=np.concatenate([L[:,1],In[:,1],In[:,1]]); sh=np.clip(.62-.22*(y-y0)/h,0,1)*warm
        b.add('room',np.vstack(R),grid_faces(3,m,True),tint=np.c_[sh,sh,sh],w=order,crease=20); P2,T=cdt([In],[]); q=np.clip(1-.35*np.abs(P2[:,0]-cu)/w-.25*np.abs((P2[:,1]-y0)/h-.55),0,1)*warm; b.add('room',W(P2[:,0],P2[:,1],np.full(len(P2),-t-dp)),T,P2,w=order,tint=np.c_[q,q,q])
        if curtain and w>.7:
            col=DRAPE[(int(y0)+pick//7)%4]; op=(.20,.30,.38,.27,.13)[pick%5]; tie=(pick//3)%3                      # cloth, how far it is drawn, and whether it is tied back
            for sx in (-1,1):
                if tie==2 and sx<0 and op>.3: continue
                us=np.linspace(0,1,10); v=np.linspace(0,1,9); g=(1.-.52*np.exp(-((v-.42)/.20)**2)-.10*np.clip(.42-v,0,1)) if tie<2 else 1.-.10*(1-v); P=[W(cu+sx*(w/2+.04-w*op*k*us),np.full(10,y0-.03+q*h*.87),-t-.15+.032*np.cos(us*math.pi*7+q*.8)*(.6+.4*k)) for q,k in zip(v,g)]; b.add('curtain',np.vstack(P),grid_faces(9,10),w=order,crease=80,tint=col)
                if tie<2: wbox(b,'gold',W,cu+sx*(w/2+.02-w*op*.24),y0-.03+.42*h*.87,-t-.13,w*op*.55,.05,.10,.015)
            if s>=1. and w>.9: furnish(b,W,cu,y0,w,h,-t-dp+.16,pick//2)
    return o
# ------------------------------------------------------------------ slate roofs laid tile by tile
SL=[(.30,.44,.50),(.26,.40,.47),(.34,.46,.52),(.25,.41,.44),(.38,.45,.52),(.31,.38,.47)]
CUTS=[]                                                                                                    # (x0,x1,z0,z1): rooms of dormers on slopes that fall toward +z; the main roof is left open there. filled by castle.py
def cut_tile(p0,p1,up,lap):
    """the parts of one slate that stay outside the rooms: (left share, right share, lap)"""
    out=[(0.,1.,lap)]
    if abs(p1[0]-p0[0])<.05 or up[2]>-.05: return out
    for x0,x1,z0,z1 in CUTS:
        zb=p0[2]; new=[]
        for a,c,l in out:
            zt=zb+up[2]*l; xa,xc=p0[0]+(p1[0]-p0[0])*a,p0[0]+(p1[0]-p0[0])*c
            if min(xa,xc)>=x1 or max(xa,xc)<=x0 or zt>=z1 or zb<=z0: new.append((a,c,l)); continue
            s=sorted(((x-p0[0])/(p1[0]-p0[0])) for x in (x0,x1)); m0,m1=max(a,s[0]),min(c,s[1])
            if m0-a>.02: new.append((a,m0,l))
            if c-m1>.02: new.append((m1,c,l))
            if zb>z1+.02: new.append((m0,m1,(zb-z1)/-up[2]))                                                 # a slate in front of the wall ends at the wall
        out=new
    return out
def slates(b,rows,mat='slate',seed=0,th=.035):
    """rows: list of (left point, right point, up vector to the next row, normal, tile count)"""
    r=np.random.default_rng(seed); P=[];F=[];T=[];U=[]
    def lay(p0,p1,up,nn,u,dy,lift,k,lap,c,ou,l,q,wd):
        o=len(P); ln=np.linalg.norm(up)*lap; P.extend([p0+u*dy+nn*(lift+k),p1+u*dy+nn*(lift-k),p1+up*lap+nn*.004,p0+up*lap+nn*.004,p0+u*dy+nn*(lift+k-th),p1+u*dy+nn*(lift-k-th)]); F.extend([(o,o+1,o+2),(o,o+2,o+3),(o+4,o+5,o+1),(o+4,o+1,o)]); T.extend([c]*6); x0=l*wd; x1=q*wd; U.extend([(ou[0]+x0,ou[1]),(ou[0]+x1,ou[1]),(ou[0]+x1,ou[1]+ln),(ou[0]+x0,ou[1]+ln),(ou[0]+x0,ou[1]-.03),(ou[0]+x1,ou[1]-.03)])
    for j,(A,B,up,nn,n) in enumerate(rows):
        off=.5 if j%2 else 0.; lap=1.42 if j<len(rows)-1 else 1.02; e=np.r_[0,(np.arange(1,n+(1 if off else 0))-off)/n,1]; a=norm(B-A); wd=np.linalg.norm(B-A)
        for i in range(len(e)-1):
            l,q=e[i],e[i+1]
            if (q-l)*wd<.05: continue
            g=.012/wd; lift=th*1.3+r.uniform(0,.014); dy=r.uniform(-.014,.014); u=norm(up); p0=A+(B-A)*(l+g); p1=A+(B-A)*(q-g); k=r.uniform(-.012,.012); c=np.clip((np.array(SL[r.integers(6)])*.45+np.mean(np.array(SL),0)*.55)*r.uniform(.90,1.10)*1.25,0,1); ou=r.uniform(0,3,2)
            for sa,sb,lp in (cut_tile(p0,p1,up,lap) if CUTS else ((0.,1.,lap),)): lay(p0+(p1-p0)*sa,p0+(p1-p0)*sb,up,nn,u,dy,lift,k,lp,c,ou,l+(q-l)*sa,l+(q-l)*sb,wd)
    if P: b.add(mat,np.array(P),np.array(F),np.array(U),tint=np.array(T),crease=25)
def roof_face(b,A,B,C,D,L=.46,tile=.5,seed=0,tint=(.2,.3,.34)):
    """A,B along the eave (left to right seen from outside), C,D along the ridge above B,A; triangle when C==D"""
    A,B,C,D=map(lambda v:np.asarray(v,float),(A,B,C,D)); n=norm(np.cross(B-A,D-A)); H=np.linalg.norm((D-A)-norm(B-A)*np.dot(D-A,norm(B-A))); m=max(1,int(H/L)); R=[]
    for j in range(m):
        t=j/m; a=A+(D-A)*t; c=B+(C-B)*t; w=np.linalg.norm(c-a)
        if w<.15: break
        up=((D-A)-norm(B-A)*np.dot(D-A,norm(B-A)))/m; R.append((a,c,up,n,max(1,int(round(w/tile)))))
    e=norm(B-A)
    if L>.4: i_=norm(np.array([n[0],0,n[2]]))*-1.; Q=np.array([A,B,B+i_*.95,A+i_*.95])-[0,.045,0]; f=np.array([(0,1,2),(0,2,3)]); f=f if np.cross(Q[1]-Q[0],Q[2]-Q[0])[1]<0 else f[:,::-1]; b.add('oak',Q,f,tint=(.50,.44,.40),tess=1.4)          # boarded eave, closed back to the wall
    P,F,U=sweep([A-n*.02-e*.02,B-n*.02+e*.02],rect(.13,.12,.03)); b.add('lead',P,F,U,crease=30)
    slates(b,R,seed=seed); tri=np.array([(0,1,2),(0,2,3)]) if np.linalg.norm(C-D)>1e-3 else np.array([(0,1,2)]); V=np.array([A,B,C,D]); ex=norm(B-A); ey=norm((D-A)-ex*np.dot(D-A,ex)); H=[]
    if CUTS and abs(ex[0])>.95 and ey[2]<-.05:
        for x0,x1,z0,z1 in CUTS:
            q=[((x-A[0])/ex[0],(z-A[2])/ey[2]) for x,z in ((x0,z1),(x1,z1),(x1,z0),(x0,z0))]
            if A[2]>z1>D[2] and min(A[0],B[0])<x0 and x1<max(A[0],B[0]): H.append(np.array(q))
    if H: q=np.c_[(V-A)@ex,(V-A)@ey]; q=q[:3] if len(tri)==1 else q; P2,tri=cdt([q,*H],[]); V=A+P2[:,:1]*ex+P2[:,1:]*ey; tri=tri if np.dot(np.cross(V[tri[0][1]]-V[tri[0][0]],V[tri[0][2]]-V[tri[0][0]]),n)>0 else tri[:,::-1]
    b.add('oak',V-n*.075,tri[:,::-1],tint=(.50,.44,.40)); b.add('slate',V-n*.05,tri,tint=tint); b.add('oak',V-n*.11,tri[:,::-1],tint=(.6,.55,.5))
def bar(b,mat,p,q,r=.09,n=6,**k): P,F,U=sweep([p,q],ring(r,n)); b.add(mat,P,F,U,crease=40,**k)
def crest(b,p,q,step=.42,h=.38):
    """lead roll with a row of small gilt lilies along the ridge"""
    p=np.asarray(p,float);q=np.asarray(q,float); bar(b,'lead',p,q,.13,8); L=np.linalg.norm(q-p); n=int(L/step); d=(q-p)/L; s=np.cross(d,(0,1,0))
    for i in range(n+1): c=p+d*L*i/max(n,1)+[0,.1,0]; k=1.5 if i%4==0 else 1.; P=np.array([c-d*.03+s*.02,c+d*.03+s*.02,c+d*.03-s*.02,c-d*.03-s*.02,c+[0,h*.62*k,0]-d*.10,c+[0,h*k,0],c+[0,h*.62*k,0]+d*.10,c+[0,h*.36*k,0]]); b.add('gold',P,np.array([(0,7,1),(1,7,2),(2,7,3),(3,7,0),(7,6,5),(7,5,4),(6,7,5),(5,7,4)]),crease=5)
def cone_roof(b,c,prof,L=.40,tile=.42,seed=0,th=.035):
    c=np.asarray(c,float); p=np.asarray(prof,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; m=int((d[-1]-.35)/L); r_=np.random.default_rng(seed); P=[];F=[];T=[];U=[];o=0
    f=lambda q:(np.interp(q,d,p[:,0]),np.interp(q,d,p[:,1]))
    e0,y_=p[0]; r1_,y1_=f(min(1.2,d[-1]*.3)); Q,G,V=lathe([(e0-.01,y_-.045),(e0+.075,y_-.03),(e0+.085,y_+.02),(e0+.03,y_+.035)],max(20,int(e0*12))); b.add('lead',Q+c,G,V,crease=30); kn=[(q[0]-.03,q[1]-.02) for q,s_ in zip(p,d) if 0<s_<min(1.2,d[-1]*.3)-.05]; Q,G,V=lathe([(r1_-.03,y1_-.02),*kn[::-1],(e0,y_-.03)],max(20,int(e0*12)) if th>.03 else 44); b.add('oak',Q+c,G[:,::-1],V,tint=(.50,.44,.40)); b.add('slate',Q+c,G,V,tint=(.2,.3,.34))   # drip edge and boarding under the lowest tiles
    for j in range(m):
        r0,y0=f(j*L); r1,y1=f(min((j+1.42)*L,d[-1])); n=max(7,int(round(TAU*r0/tile))); sl=norm(np.array([r1-r0,y1-y0])); nr,ny=sl[1],-sl[0]
        if nr<0: nr,ny=-nr,-ny
        for i in range(n):
            a0=TAU*(i+(.5 if j%2 else 0)+.02)/n; a1=a0+TAU*.96/n; lf=th*1.29+r_.uniform(0,.014)*th/.035; k=r_.uniform(-.01,.01)*th/.035; pt=lambda a,r,y,h: c+[math.sin(a)*(r+nr*h),y+ny*h,math.cos(a)*(r+nr*h)]
            P+=[pt(a0,r0,y0,lf+k),pt(a1,r0,y0,lf-k),pt(a1,r1,y1,.004),pt(a0,r1,y1,.004),pt(a0,r0,y0,lf+k-th),pt(a1,r0,y0,lf-k-th)]; F+=[(o,o+1,o+2),(o,o+2,o+3),(o+4,o+5,o+1),(o+4,o+1,o)]; cc=np.clip(np.array(SL[r_.integers(6)])*r_.uniform(.78,1.22)*1.25,0,1); T+=[cc]*6; ou=r_.uniform(0,3,2); w=TAU*r0/n; U+=[(ou[0],ou[1]),(ou[0]+w,ou[1]),(ou[0]+w,ou[1]+L*1.4),(ou[0],ou[1]+L*1.4),(ou[0],ou[1]-.03),(ou[0]+w,ou[1]-.03)]; o+=6
    b.add('slate',np.array(P),np.array(F),np.array(U),tint=np.array(T),crease=25); P,F,U=lathe([(q[0]*.97 if th>.03 else q[0]-.012,q[1]) for q in p],26 if th>.03 else 44); b.add('slate',P+c,F,U,tint=(.2,.3,.34))
    rr,yy=f(m*L-.12); P,F,U=lathe([(rr+.12,yy-.18),(rr+.17,yy-.14),(rr+.15,yy-.04),(rr*.7+.08,yy+.2),(.09,p[-1,1]+.05),(0,p[-1,1]+.06)],16); b.add('gold',P+c,F,U,tint=(.62,.86,.80))
def finial(b,c,s=1.,vane=None):
    P,F,U=lathe([(0,-.05),(.15,0),(.16,.05),(.07,.12),(.055,.34),(.12,.40),(.13,.46),(.06,.53),(.04,.85),(.10,.92),(.15,1.02),(.15,1.08),(.10,1.18),(.03,1.25),(.022,2.0),(0,2.04)],12,cum=True); b.add('gold',P*s+np.asarray(c),F,U)
    if vane is not None:                                                                                      # forked pennant of beaten copper, all vanes agree on the wind
        d=np.array([math.sin(vane),0,math.cos(vane)]); n=18; t=np.linspace(0,1,n); top=np.array([np.asarray(c)+[0,(1.95-.10*q)*s,0]+d*q*1.25*s+np.cross(d,(0,1,0))*.09*s*math.sin(q*6)*q for q in t]); hh=(.42-.30*t)*s; bot=top-np.c_[0*t,hh,0*t]; mid=(top+bot)/2-d*.0; P=np.vstack([top,mid,bot]); cut=np.array([(0,0,0)]); P[n+n-1]=mid[-1]-d*.28*s; F=grid_faces(3,n); b.add('gold',P,F,crease=60,tint=(1,.72,.62)); b.add('gold',P+np.cross(d,(0,1,0))*.012,F[:,::-1],crease=60,tint=(1,.72,.62))
STRING=[(-.02,-.14),(.05,-.12),(.13,-.02),(.15,.02),(.15,.08),(.05,.14),(-.02,.15)]
CORN=[(-.02,-.36),(.05,-.34),(.07,-.23),(.17,-.13),(.20,-.06),(.29,-.04),(.31,.06),(.31,.13),(.20,.18),(-.02,.20)]
def course(b,c,r,y,prof=STRING,seg=48,mat='trim'): P,F,U=lathe([(r+d,y+h) for d,h in prof],seg,cum=True); b.add(mat,P+np.asarray(c),F,U,crease=35,tess=1.2)
def band(b,pts,y,prof=STRING,mat='trim',closed=True,s=1.,door=None):
    """moulding along a horizontal outline given counter-clockwise from above seen with +x right, +z down; door=(x,z,half width): it stops at the frame and starts again beyond"""
    L=np.asarray(pts,float); caps=False
    if door is not None:
        q=np.array(door[:2],float); m=len(L); e=min(range(m),key=lambda i: (lambda a,d: np.linalg.norm(q-a-d*np.clip((q-a)@d/(d@d),0,1)))(L[i],L[(i+1)%m]-L[i])); a=L[e]; d=norm(L[(e+1)%m]-a); c=a+d*((q-a)@d); L=np.array([c+d*door[2]]+[L[(e+1+i)%m] for i in range(m)]+[c-d*door[2]]); closed=False; caps=True
    n=len(L); k=np.roll(L,-1,0)-L; nrm=norm(np.c_[-k[:,1],k[:,0]]) ; rows=[]
    for d,h in prof:
        d*=s;h*=s; Q=[]
        for i in range(n): a=nrm[i-1]; c=nrm[i]; m=norm(a+c) if (closed or 0<i<n-1) else (c if i==0 else a); e=max(.35,m@c if i<n-1 or closed else m@a); q=L[i]+m*d/e; Q.append((q[0],y+h,q[1]))
        rows.append(Q)
    P=np.array(rows).reshape(-1,3); F=grid_faces(len(prof),n,closed); b.add(mat,P,F,crease=35,tess=1.2)
    if caps:
        for i,o in ((0,-1),(n-1,1)):
            Q=np.array([r[i] for r in rows]); T=tri_simple(np.asarray(prof,float)); d=norm(L[1]-L[0]) if i==0 else norm(L[-1]-L[-2]); f=Q[T[0]]; T=T if np.cross(f[1]-f[0],f[2]-f[0])@np.array([d[0],0,d[1]])*o>0 else T[:,::-1]; b.add(mat,Q,T,crease=20)
def merlons(b,W,u0,u1,y,d=0,pitch=1.35,mw=.80,h=.85,th=.42):
    n=max(1,int(round((u1-u0)/pitch))); p=(u1-u0)/n
    for i in range(n): u=u0+p*(i+.5); wbox(b,'ashlar',W,u,y+h/2,d,mw,h,th,.03,tint=jit((.98,.97,.95),.05)); wbox(b,'trim',W,u,y+h+.05,d,mw+.12,.11,th+.12,.03)
def corbels(b,W,U,y,d1,h=.8,w=.28,n=None,closed=True):
    n=n or int(U/.72); p=U/n; Q=np.array([(0,0),(0,-h),(.10,-h),(.16*(d1/.5),-h*.72),(d1*.62,-h*.42),(d1*.72,-h*.36),(d1,-h*.12),(d1,0)]); k=len(Q); t=tri_simple(Q)
    if any((tr[j]+1)%k==tr[(j+1)%3] for tr in t for j in range(3)): t=t[:,::-1]
    for i in range(n+(0 if closed else 1)):
        u=p*i; P=np.vstack([W(np.full(k,u-w/2),y+Q[:,1],Q[:,0]),W(np.full(k,u+w/2),y+Q[:,1],Q[:,0])]); F=np.vstack([tri4([(a,(a+1)%k,(a+1)%k+k,a+k) for a in range(k)]),t,t[:,::-1]+k]); b.add('trim',P,orient(P,F),crease=35,tint=jit((1,1,1),.05))
    r=(p-w)/2; hh=r+.14
    for i in range(n):
        u=p*(i+.5); m=7; a=np.linspace(0,math.pi,m); ol=[(u-p/2,y),(u-p/2,y-hh)]+[(u-r*math.cos(q),y-hh+r*math.sin(q)) for q in a]+[(u+p/2,y-hh),(u+p/2,y)]; PP,FF,_=extrude([ol[::-1]],d1-.16,d1-.02); b.add('trim',W(PP[:,0],PP[:,1],PP[:,2]),FF,PP[:,:2],crease=20)
        ar=np.array([(u-r*math.cos(q),y-hh+r*math.sin(q)) for q in a]); P=np.vstack([W(ar[:,0],ar[:,1],np.full(m,d1-.02)),W(ar[:,0],ar[:,1],np.full(m,-.02))]); b.add('trim',P,grid_faces(2,m)[:,::-1],crease=50)
def wrapwall(b,c,r,y0,y1,holes,**k):
    holes=[h for h in holes if h is not None]; per=TAU*r; q=max(1,round(per/4))*4/per; W=cyl_map(c,r); n0=len(b.parts.get('ashlar',[])); lo=min([h[:,0].min() for h in holes]+[0])-.3; lo=lo if holes and min(h[:,0].min() for h in holes)<.05 else 0; hi=max([h[:,0].max() for h in holes]+[0]); wall(b,'ashlar',W,lo,lo+per,y0,y1,holes,du=min(.6,r*.22),dy=.9,**k); C,U,T,Ww,cr,te=b.parts['ashlar'][n0]; U=U.copy(); U[...,0]*=q; b.parts['ashlar'][n0]=(C,U,T,Ww,cr,te)
def tower(b,c,r,y0,y1,roof,wins=(),over=.34,crown=1.75,seed=0,courses=(),vane=None,batter=True,lights=None,top='roof'):
    """round tower: battered foot, string courses, corbelled crown with its own small lights, flared slate cone"""
    c=np.asarray(c,float); W=cyl_map(c,r); per=TAU*r; H=[window(b,W,(a%TAU)*r if (a%TAU)*r>.75 else (a%TAU)*r,y,w,h,o,k,t=.42,s=.72,bars=(1 if w>.6 else 0,2)) for a,y,w,h,k,o in wins]; wrapwall(b,c,r,y0,y1,H)
    if batter: P,F,U=lathe([(r+.55,y0-1.2),(r+.45,y0+.6),(r+.36,y0+.75),(r+.08,y0+1.5),(r-.02,y0+1.6)],40,uref=r); b.add('ashlar',P+c,F,U,crease=30,tess=1.)
    for y in courses: course(b,c,r,y)
    corbels(b,W,per,y1,over,h=.66,w=.2,n=max(10,int(per/.66))); ro=r+over; Wc=cyl_map(c,ro); course(b,c,ro,y1,[(-.4,-.02),(.05,0),(.09,.05),(.09,.13),(0,.17)])
    if top!='roof':
        P,F,U=lathe([(0,y1+.4),(ro-.3,y1+.4)],36); b.add('paving',P+c,F[:,::-1]); P,F,U=lathe([(ro,y1+.1),(ro,y1+.9),(ro-.36,y1+.9),(ro-.36,y1+.35)],40,uref=ro); b.add('ashlar',P+c,F,U,crease=20); merlons(b,Wc,0,TAU*ro,y1+.88,-.18,pitch=1.05,mw=.6,h=.7,th=.34); return
    m=max(5,int(TAU*ro/1.7)); H=[]
    for i in range(m): H.append(window(b,Wc,TAU*ro*(i+.5)/m,y1+.42,.42,.86,lights if lights is not None else .9,'round',t=.3,bars=(0,1),s=.4,sill=False,curtain=False))
    wrapwall(b,c,ro,y1+.15,y1+crown,H); ye=y1+crown; course(b,c,ro,ye,CORN); e=ro+.50; cone_roof(b,c,[(e,ye+.12),(e*.79,ye+.12+roof*.095),(e*.53,ye+roof*.33),(e*.25,ye+roof*.69),(.09,ye+roof)],seed=seed); P,F,U=lathe([(ro-.1,ye+.02),(e*.97,ye+.08)],28); b.add('oak',P+c,F,U,tint=(.6,.55,.5)); finial(b,c+[0,ye+roof,0],1.,vane)
# ------------------------------------------------------------------ classical parts
def baluster(h=.72): return [(.085,0),(.085,.05),(.05,.07),(.042,.11),(.075,.20),(.088,.28),(.07,.38),(.042,.50),(.036,.58),(.05,.62),(.05,.65),(.082,.67),(.082,h)]
def balustrade(b,p,q,y,lamp=False,post0=True,post1=True,rail=1.0):
    p=np.array([p[0],y,p[1]],float); q=np.array([q[0],y,q[1]],float); L=np.linalg.norm(q-p); d=(q-p)/L; n=max(2,int(L/.30)); R=np.stack([d,[0,1,0],np.cross(d,[0,1,0])],1); mid=(p+q)/2
    for (yy,h,w) in ((.07,.14,.30),(rail-.09,.10,.26),(rail,.09,.36)): P,F,_=box((0,0,0),(L,h,w),.025); b.add('trim',P@R.T+mid+[0,yy,0],F,crease=30,tess=1.2)
    bp,bf,bu=lathe([(r,h*(rail-.28)/.72+.14) for r,h in baluster()],12)
    for i in range(n): b.add('trim',bp+p+d*L*(i+.5)/n,bf,bu,crease=40)
    for ok,e in ((post0,p),(post1,q)):
        if ok: P,F,_=box((0,rail/2+.02,0),(.46,rail+.1,.46),.03); b.add('trim',P@R.T+e,F,crease=30); P,F,_=box((0,rail+.12,0),(.58,.12,.58),.03); b.add('trim',P@R.T+e,F,crease=30); P,F,U=lathe([(0,.15),(.16,.16),(.20,.22),(.12,.30),(.21,.44),(.21,.54),(.12,.66),(0,.70)][1:],20); b.add('trim',np.vstack([P])+e+[0,rail,0],F,U,crease=40)
def column(b,c,h,r=.26,mat='trim',seg=16):
    P,F,_=box((c[0],c[1]+.09,c[2]),(r*2.9,.18,r*2.9),.02); b.add(mat,P,F,crease=30); P,F,U=lathe([(r*1.38,.18),(r*1.42,.24),(r*1.36,.31),(r*1.12,.34),(r*1.12,.38),(r*1.24,.42),(r*1.2,.48),(r,.53),(r*1.02,h*.35),(r*.88,h-.62),(r*1.02,h-.60),(r*1.02,h-.56),(r*.90,h-.53),(r*.98,h-.40),(r*1.25,h-.24),(r*1.5,h-.16),(r*1.5,h-.14)],seg,cum=True); b.add(mat,P+np.asarray(c),F,U,crease=35)
    for k in range(8):                                                                                      # capital: eight curled leaves around the bell
        a=TAU*(k+.5)/8; q=[(r*.90,h-.52),(r*1.02,h-.40),(r*1.26,h-.27),(r*1.55,h-.25),(r*1.52,h-.32)]; path=[np.asarray(c)+[math.sin(a)*x,y,math.cos(a)*x] for x,y in q]; P,F,U=sweep(path,np.array([(-.075,0),(.0,-.02),(.075,0),(0,.02)])*(r/.26),up=(0,1,0),scale=[.7,1.,1.,.8,.3]); b.add(mat,P,F,U,crease=50)
    P,F,_=box((c[0],c[1]+h-.07,c[2]),(r*3.1,.14,r*3.1),.02); b.add(mat,P,F,crease=30)
def lantern(b,c,s=1.,order=.1,hang=False,lights=None,power=1.):
    """six-sided brass lantern: floor pan, posts, panes, vented hood, flame on a wick"""
    c=np.asarray(c,float); r=.17*s; h=.46*s; g=lambda prof,mat,**k: (lambda q:b.add(mat,q[0]+c,q[1],q[2],crease=20,**k))(lathe([(x*s,y*s) for x,y in prof],6))
    g([(0,-.06),(.10,-.05),(.21,0),(.21,.03),(.17,.05),(0,.05)],'brass'); g([(.21,.47),(.235,.50),(.21,.54),(.10,.68),(.10,.74),(.13,.76),(.05,.86),(.02,.90)],'brass')
    for k in range(6): a=TAU*k/6; p=c+[math.sin(a)*r*1.02,.04*s,math.cos(a)*r*1.02]; bar(b,'brass',p,p+[0,h,0],.013*s,5)
    P,F,U=lathe([(r*.96,.05*s),(r*.96,.05*s+h-.03*s)],6); b.add('lampglass',P+c,F,U,crease=10,w=order); P,F,U=lathe([(.035,.05),(.035,.17),(.01,.18)],8); b.add('wax',P*s+c,F,U); P,F,U=lathe([(.001,.185),(.028,.21),(.036,.25),(.024,.31),(.001,.40)],8); b.add('flame',P*s+c,F,U,crease=90,w=order)
    if lights is not None: lights.append(dict(p=(c+[0,.27*s,0]).tolist(),o=float(order),k=float(power)))
def lamppost(b,c,h=2.6,order=.1,lights=None,s=1.,mat='iron'):
    c=np.asarray(c,float); P,F,U=lathe([(.20,0),(.20,.08),(.13,.12),(.13,.42),(.16,.46),(.08,.54),(.045,.70),(.038,h-.35),(.06,h-.30),(.06,h-.24),(.03,h-.18),(.03,h-.08),(.11,h-.04),(.12,h),(0,h)][:-1],10,cum=True); b.add(mat,P+c,F,U,crease=35); lantern(b,c+[0,h+.06*s,0],s,order,lights=lights)
    for sg in (-1,1): P,F,U=sweep([c+[sg*.03,h-.55,0],c+[sg*.16,h-.42,0],c+[sg*.20,h-.24,0],c+[sg*.12,h-.10,0]],ring(.012,5)); b.add(mat,P,F,U,crease=60)
def planks(b,W,u0,u1,y0,y1,d,n,mat='oak',th=.08,tint=(.9,.85,.8)):
    for i in range(n): u=u0+(u1-u0)*(i+.5)/n; wbox(b,mat,W,u,(y0+y1)/2,d,(u1-u0)/n*.95,y1-y0,th,.01,tint=jit(tint,.12))
def door(b,W,cu,y0,w,h,t=.6,kind='round'):
    o=arch_outline(w,h,kind,8,cu,y0); L=np.asarray(o); loop_sweep(b,'trim',W,o,[(.30,-.02),(.30,.08),(.23,.13),(.08,.13),(0,.05),(0,-t)],crease=30); n=max(4,int(w/.24))
    for i in range(n): x0=cu-w/2+w*i/n+.004; x1=cu-w/2+w*(i+1)/n-.004; xs=np.linspace(x0,x1,5); ys=[arch_top(L,np.clip(x,cu-w*.499,cu+w*.499),y0,y0+h)+.03 for x in xs]; P,F,_=extrude([np.array([(x0,y0),(x1,y0)]+[(x,y) for x,y in zip(xs[::-1],ys[::-1])])],-t*.75-.05,-t*.75+.05+.006*(i%2),.008); b.add('oak',W(P[:,0],P[:,1],P[:,2]),F,P[:,:2],crease=30,tint=jit((.9,.85,.8),.14))
    P2,T=cdt([L],[]); b.add('oak',W(P2[:,0],P2[:,1],np.full(len(P2),-t*.75-.04)),T,P2,tint=(.35,.3,.28))
    for yy in (y0+h*.18,y0+h*.6): hw=half(L,cu,w,yy)*.94; wbox(b,'iron',W,cu,yy,-t*.75+.06,2*hw,.09,.03,.008)
    P,F,U=sweep([(math.cos(a)*.12,math.sin(a)*.12,0) for a in np.linspace(0,TAU,16)[:-1]],ring(.016,6),closed=True); b.add('brass',W(P[:,0]+cu+w*.18,P[:,1]+y0+h*.4,P[:,2]-t*.75+.09),F,U); return o
def voussoirs(b,W,o,depth,L=.44,floor=None,mat='trim',tint=(1.,.985,.96)):
    """the inside of an arch as laid stone: blocks with sunk, rounded joints, bonded in depth. o = closed outline of the opening; its bottom edge is left out"""
    o=np.asarray(o,float); n=len(o); y0=o[:,1].min(); e=[i for i in range(n) if abs(o[i,1]-y0)<1e-6 and abs(o[(i+1)%n,1]-y0)<1e-6]; k=(e[0]+1)%n if e else 0; o=np.roll(o,-k,0)
    if e and np.linalg.norm(o[-1]-o[0])<1e-9: o=o[:-1]
    loop_sweep(b,mat,W,o,[(.036,-.004),(.036,-depth+.004)],closed=False,crease=40,tint=(.40,.38,.37))                       # bed behind the joints: no daylight through them
    c=o.mean(0); d=np.linalg.norm(np.diff(o,axis=0),axis=1); s=np.r_[0,np.cumsum(d)]; T=s[-1]; m=max(3,int(round(T/L))); at=lambda q: np.c_[np.interp(q,s,o[:,0]),np.interp(q,s,o[:,1])]
    J=.024; g=.022; D=np.array([0,.02,.5*depth-.13-g,.5*depth-.13,.5*depth-.13+g,.5*depth+.13-g,.5*depth+.13,.5*depth+.13+g,depth-.02,depth])
    for i in range(m):
        a,z=T*i/m,T*(i+1)/m; q=np.array([a,a+g,(a+z)/2-(z-a)*.17,(a+z)/2+(z-a)*.17,z-g,z]); p=at(q); t=at(np.clip(q+.03,0,T))-at(np.clip(q-.03,0,T)); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; nn=np.c_[t[:,1],-t[:,0]]; mid=((p-c)*nn).sum(1).mean(); nn=nn*(1 if mid>0 else -1)                                                           # nn points into the wall
        hs=np.array([J,0,0,0,0,J]); hd=np.zeros(len(D)); hd[[0,-1]]=J*.8; hd[3 if i%2 else 6]=J; off=np.maximum(hs[:,None],hd[None]); P=np.array([W(p[u,0]+nn[u,0]*off[u,v],p[u,1]+nn[u,1]*off[u,v],.02-D[v]*(depth+.02)/depth) for u in range(6) for v in range(len(D))]).reshape(-1,3); F=grid_faces(6,len(D)); ou=rng.uniform(0,3,2); U=np.c_[np.repeat(q,len(D))+ou[0],np.tile(D,6)+ou[1]]
        ctr=W(*c,-depth/2); f0=P[F[len(F)//2]]; nr=np.cross(f0[1]-f0[0],f0[2]-f0[0])
        if nr@(np.asarray(ctr).ravel()-f0.mean(0))<0: F=F[:,::-1]
        b.add(mat,P,F,U,tint=np.array(jit(tint,.11))[None]*np.where(off.reshape(-1)>J*.5,.40,1.)[:,None],crease=50)
