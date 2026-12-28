"""The castle on the mirror lake. Metres; lake surface y=0; front (loggia, water stair) faces +z; the bridge leaves toward +x.
Seven groups of light, one per floating lantern: 0 loggia+terrace  1 low wing  2 hall lower  3 hall upper+dormers  4 chapel  5 front towers  6 great tower+belfry"""
from masonry import *
G=lambda g,k: (g+.06+.86*k)/7.
T0=2.6                      # terrace floor
PX0,PX1,PZ0,PZ1=-15.,19.,4.,17.      # hall
PTOP=22.5
# windows that would open into a neighbouring tower or roof are not built: (x,y,z) of the middle of the sill
HIDE+=[(-15.,11.,12.8),(-15.,11.,8.2),(-15.,16.6,12.8),(-15.,16.6,8.2),(-13.1,25.9,6.1),(-14.2,32.6,5.3),(-15.,39.3,4.3),(-15.3,42.6,3.7),(-16.8,4.9,14.5),(-16.8,9.7,14.5),(47.5,20.,-18.8),(44.1,20.,-11.3),(-30.6,17.,12.4),(-32.5,17.,7.8),(-27.6,9.7,6.),(21.7,17.8,.1),(19.8,17.8,3.3),(-14.2,28.4,15.2),(19.1,25.6,14.7),(17.7,25.6,15.7),(-19.4,16.8,-23.3),(17.,16.8,-25.6)]
def hall(b,lt):
    # front: arcade below, two window storeys above
    W=flat_map((PX0,0,PZ1),(1,0,0)); w=PX1-PX0; H=[]; bay=w/7
    for i in range(7):
        u=bay*(i+.5); o=arch_outline(3.35,5.7,'round',22,u,T0); H.append(o); voussoirs(b,W,o,.95); loop_sweep(b,'trim',W,o,[(.34,-.02),(.34,.07),(.28,.12),(.14,.12),(.09,.06),(0,.06),(0,0)],crease=30)
        P,F,_=box((0,0,0),(.46,.72,.30),.05); P[:,0]*=1+.25*(P[:,1]>0); b.add('trim',W(P[:,0]+u,P[:,1]+T0+5.78,P[:,2]+.10),F,crease=30)
        if i==3: H+=[arch_outline(2.5,5.2,'round',8,u,9.9),arch_outline(2.5,5.2,'gothic',8,u,15.9)]; continue        # the frontispiece has its own windows here
        H.append(window(b,W,u,10.6,1.35,3.0,G(2,(i*3%7+.5)/7),'round',t=.6,bars=(1,3))); H.append(window(b,W,u,16.3,1.25,3.3,G(3,(i*5%7+.5)/9),'gothic',t=.6,bars=(1,4)))
    wall(b,'ashlar',W,0,w,T0-1.2,PTOP,H,du=1.1,dy=1.1)
    for i in range(1,7):                                                                                     # half columns carry the pier faces, pilaster strips carry on above them
        u=bay*i; c=W(u,T0,.02); column(b,c+[0,0,.10],5.6,.24); wbox(b,'trim',W,u,T0+5.85,.22,.95,.34,.62,.05); wbox(b,'trim',W,u,T0+6.22,.17,.70,.52,.42,.03)              # the impost carries a block up to the cornice
        wbox(b,'ashlar',W,u,(9.4+PTOP-.8)/2,.09,.62,PTOP-.8-9.4,.24,.03,tint=(.99,.98,.96))
    # other faces
    B=flat_map((PX1,0,PZ0),(-1,0,0)); H=[]
    for i in range(6):
        u=w*(i+.5)/6
        if 17<PX1-u<30: continue
        if abs((PX1-u)-(-10.5))<6.4: continue
        H.append(window(b,B,u,12.1,1.15,2.6,G(2,.2+.1*i),'round',bars=(1,3))); H.append(window(b,B,u,18.6,1.0,2.3,G(3,.1+.12*i),'round',bars=(1,2)))
    H.append(door(b,B,w-22.6,8.3,1.7,3.0,t=.5)); wall(b,'ashlar',B,0,w,8.,PTOP,H,du=1.2,dy=1.2); steps(b,B,w-22.6,8.3,2.6)
    for x,ud,sgn in ((PX1,(0,0,-1),1),(PX0,(0,0,1),-1)):
        S=flat_map((x,0,PZ1 if sgn>0 else PZ0),ud); d=PZ1-PZ0; H=[]
        for u,y,h,k in ((4.2,11.,2.6,.55),(8.8,11.,2.6,.75),(4.2,16.6,2.8,.4),(8.8,16.6,2.8,.6)): H.append(window(b,S,u,y,1.15,h,G(2 if y<14 else 3,k),'round',bars=(1,3)))
        wall(b,'ashlar',S,0,d,T0-1.2,PTOP,H,du=1.2,dy=1.2)
    R=[(PX0,PZ1),(PX1,PZ1),(PX1,PZ0),(PX0,PZ0)]; band(b,R,9.3,CORN,door=(PX1-(w-22.6),PZ0,1.17)); band(b,R,15.4,STRING); band(b,R,PTOP,CORN,s=1.25)
    # balcony on the middle bays
    x0,x1=PX0+bay*3-1.05,PX0+bay*4+1.05; zb=PZ1+1.85; P,F,_=box(((x0+x1)/2,9.95,PZ1+.88),(x1-x0,.36,2.06),.05); b.add('trim',P,F,crease=30,tess=1.2); P,F,_=box(((x0+x1)/2,9.72,PZ1+.80),(x1-x0-.24,.14,1.86),.04); b.add('trim',P,F,crease=30,tess=1.2)
    for x,hw in ((PX0+bay*3,.22),(PX0+bay*3.5,.15),(PX0+bay*4,.22)): Q=np.array([(0,0),(0,-.72),(.36,-.70),(.46,-.58),(.56,-.40),(.86,-.34),(1.30,-.24),(1.52,-.10),(1.52,0)]); k=len(Q); P=np.vstack([np.c_[np.full(k,x+s*hw),9.67+Q[:,1],PZ1+Q[:,0]] for s in (-1,1)]); t=tri_simple(Q); F=np.vstack([tri4([(a,(a+1)%k,(a+1)%k+k,a+k) for a in range(k)]),t[:,::-1],t+k]); b.add('trim',P,orient(P,F),crease=35)
    for p,q in (((x0+.2,PZ1+.2),(x0+.2,zb-.1)),((x0+.2,zb-.1),(x1-.2,zb-.1)),((x1-.2,zb-.1),(x1-.2,PZ1+.2))): balustrade(b,p,q,10.12,post0=p[1]>PZ1+1,post1=False,rail=.95)
    # roof: steep hips, dormers, crest, two chimney stacks
    e=.75; ry=PTOP+.25; A=(PX0-e,ry,PZ1+e);Bp=(PX1+e,ry,PZ1+e);C=(PX1+e,ry,PZ0-e);D=(PX0-e,ry,PZ0-e); zc=(PZ0+PZ1)/2; ht=11.6; r0=(PX0+4.4,ry+ht,zc);r1=(PX1-4.4,ry+ht,zc)
    sl_=ht/(PZ1+e-zc); [open_roof(PX0+u,PZ1+e-1.05,sl_,1.35,2.5) for u in (bay*1.5,bay*5.5)]; [open_roof(PX0+u,PZ1+e-3.0,sl_,.8,1.3) for u in (bay*.75,bay*2.35,bay*4.65,bay*6.25)]
    roof_face(b,A,Bp,r1,r0,seed=1); roof_face(b,C,D,r0,r1,seed=2); roof_face(b,Bp,C,r1,r1,seed=3); roof_face(b,D,A,r0,r0,seed=4); crest(b,r0,r1)
    for p,q in ((A,r0),(Bp,r1),(C,r1),(D,r0)): bar(b,'lead',np.array(p)+[0,.12,0],np.array(q)+[0,.1,0],.12,8)
    for p in (r0,r1): finial(b,p,1.15)
    slope=ht/(zc and (PZ1+e-zc)); 
    for i,u in enumerate((bay*1.5,bay*5.5)): dormer(b,PX0+u,PZ1+e-1.05,ry+1.05*slope,slope,1.35,2.5,G(3,.55+.12*i))
    for i,u in enumerate((bay*.75,bay*2.35,bay*4.65,bay*6.25)): dormer(b,PX0+u,PZ1+e-3.0,ry+3.0*slope,slope,.8,1.3,G(3,.8+.04*i),small=True)
    frontis(b,PX0+bay*3.5,bay,ry,slope,e)
    for x in (PX0+8.5,PX1-7.5):
        P,F,_=box((x,ry+ht-.6,zc-1.6),(1.7,5.4,1.05),.05); b.add('ashlar',P,F,crease=30,tess=1.); P,F,_=box((x,ry+ht+2.2,zc-1.6),(2.,.32,1.35),.06); b.add('trim',P,F,crease=30)
        for s in (-.45,.45): P,F,U=lathe([(.24,0),(.27,.08),(.21,.16),(.19,.8),(.25,.88),(.25,.98),(.16,.98),(.16,.4)],10); b.add('terracotta',P+[x+s,ry+ht+2.35,zc-1.6],F,U,crease=35)
def rose(b,W,cu,cy,R,order,t=.55):
    """wheel window: twelve petals and a hub cut through a stone slab, coloured glass behind"""
    circ=lambda r,n=36: np.array([(cu+math.cos(a)*r,cy+math.sin(a)*r) for a in np.linspace(0,TAU,n+1)[:-1]]); o=circ(R); loop_sweep(b,'trim',W,o,[(0,.02),(0,-t)],crease=30); loop_sweep(b,'trim',W,o,[(.34,-.02),(.34,.10),(.26,.16),(.12,.16),(.06,.07),(0,.07),(0,0)],crease=30); H=[circ(R*.17,12)]
    for k in range(12): a=TAU*k/12; L=np.array([(R*.27,0),(R*.62,-R*.115),(R*.74,-R*.125),(R*.86,-R*.07),(R*.89,0),(R*.86,R*.07),(R*.74,R*.125),(R*.62,R*.115)]); H.append(np.c_[cu+L[:,0]*math.cos(a)-L[:,1]*math.sin(a),cy+L[:,0]*math.sin(a)+L[:,1]*math.cos(a)])
    P,F,_=extrude([offset(o,-.005)]+H,-t*.55-.08,-t*.55+.08); b.add('trim',W(P[:,0],P[:,1],P[:,2]),F,P[:,:2],crease=25); P2,T=cdt([o],[]); b.add('stained',W(P2[:,0],P2[:,1],np.full(len(P2),-t*.55-.03)),T,P2-[cu,cy],w=order); m=len(o); Q=offset(o,.1); b.add('room',np.vstack([W(o[:,0],o[:,1],np.full(m,-t)),W(Q[:,0],Q[:,1],np.full(m,-t-1.4))]),grid_faces(2,m,True),w=order,tint=(.6,.6,.6)); P2,T=cdt([Q],[]); b.add('room',W(P2[:,0],P2[:,1],np.full(len(P2),-t-1.4)),T,P2,w=order,tint=(1.1,1.1,1.1)); return o
def frontis(b,x,bay,ry,slope,e):
    w=bay+1.1; d=.62; z=PZ1+d; W=flat_map((x-w/2,0,z),(1,0,0)); yb=9.72; ye=ry+4.6; yp=ye+6.4; H=[window(b,W,w/2,10.14,2.1,4.5,G(2,.5),'round',t=.7,bars=(3,4),sill=False,curtain=False),window(b,W,w/2,16.2,2.1,4.4,G(3,.45),'gothic',t=.7,bars=(1,4),tracery=True,curtain=False),rose(b,W,w/2,ye+.35,1.62,G(3,.9))]
    ol=[(0,yb),(w,yb),(w,ye),(w/2,yp),(0,ye)]; wall(b,'ashlar',W,0,w,yb,yp,H,outer=ol,du=1.,dy=1.); R=[(x-w/2,z),(x+w/2,z),(x+w/2,PZ1),(x-w/2,PZ1)]; dz=(ye-ry)/slope+.4; dr=(yp+.1-ry)/slope-.45+.14                              # the ridge stops where it meets the big roof
    for s in (-1,1): wbox(b,'oak',W,w/2+s*.52,10.62,-.36,.92,.92,.09,.02,tint=(.9,.85,.8)); wbox(b,'oak',W,w/2+s*.52,10.62,-.30,.66,.62,.05,.02,tint=(.8,.75,.7)); wbox(b,'brass',W,w/2+s*.09,11.35,-.29,.035,.22,.05,.01)
    for s in (-1,1):
        X=x+s*w/2; Q=np.array([(X,yb,z),(X,ye,z),(X,ye,PZ1+e-dz),(X,ry-.1,PZ1-.02),(X,yb,PZ1-.02)]); f=np.array([(0,1,2),(0,2,3),(0,3,4)]); b.add('ashlar',Q,f if s<0 else f[:,::-1],tess=1.2)
        g=(yp-ye)/(w/2); ev=np.array([X+s*.34,ye-.34*g+.1,z-.32]); rd=np.array([x,yp+.1,z-.32]); eb=ev+[0,0,-dz-.5]; rb=rd+[0,0,-dr]; roof_face(b,*((ev,eb,rb,rd) if s>0 else (eb,ev,rd,rb)),L=.44,tile=.46,seed=90+s); q0,q1=[np.array([X_,y_+.05,PZ1+e-(y_-ry)/slope+.03]) for X_,y_ in ((ev[0],ev[1]),(x,yp+.1))]; P,F,U=sweep([q0-(q1-q0)*.06,q0,(q0+q1)/2,q1],rect(.52,.07,.02),up=(0,0,1)); b.add('lead',P,F,U,crease=30)                     # valley gutter of sheet lead where the gable roof meets the big one
        P,F,U=sweep([(X+s*.12,ye-.12*g,z-.02),(x,yp+.16,z-.02)],rect(.52,.34,.05),up=(0,0,1)); b.add('trim',P,F,U,crease=30,tess=1.)
        for k in range(1,9): t=k/9; c=np.array([X+(x-X)*t+s*.12,ye+(yp-ye)*t+.16,z-.02]); crocket(b,c,s)
        c=np.array([X,0,z+.02]); P,F,_=box((X,(yb+ye)/2+.9,z-.06),(.74,ye-yb+1.8,.74),.06); b.add('trim',P,F,crease=30,tess=1.2); pinnacle(b,(X,ye+1.8,z-.06),.74)
    for y in (15.35,ry-.05): 
        for sg,p,q in ((0,(x-w/2+.37,z),(x+w/2-.37,z)),): S=flat_map((p[0],0,z),(1,0,0)); wbox(b,'trim',S,(q[0]-p[0])/2,y,.10,q[0]-p[0],.30,.24,.05,tess=1.2)
    finial(b,(x,yp+.2,z-.05),1.15)
def crocket(b,c,s):
    P,F,U=sweep([c,c+[s*.10,.16,0],c+[s*.24,.24,0],c+[s*.27,.13,0]],np.array([(-.09,0),(0,-.05),(.09,0),(0,.05)]),up=(0,0,1),scale=[1.2,1.,.9,.3]); b.add('trim',P,F,U,crease=50)
def pinnacle(b,c,w):
    c=np.asarray(c,float); P,F,_=box(c+[0,.12,0],(w+.2,.24,w+.2),.05); b.add('trim',P,F,crease=30); P,F,U=lathe([(w*.62,.24),(.05,w*3.6)],4,a0=math.pi/4,a1=math.pi/4+TAU); b.add('trim',P+c,F,U,crease=20)
    for k in range(4):
        a=math.pi/4+k*math.pi/2; o=np.array([math.sin(a),0,math.cos(a)])
        for t in (.2,.45,.7): r=w*.62*(1-t)+.03; q=c+o*r+[0,.24+t*(w*3.6-.24),0]; P,F,U=sweep([q,q+o*.10+[0,.10,0],q+o*.18+[0,.06,0]],ring(.05,5),scale=[1.,1.,.4]); b.add('trim',P,F,U,crease=60)
    finial(b,c+[0,w*3.55,0],.42)
def open_roof(x,z,slope,w,h): hw=w*.39+.18; CUTS.append((x-hw,x+hw,z-(h*.8+.80)/slope,z-.01))                 # the room behind a dormer window, cut out of the main roof before it is slated
def dormer(b,x,z,y,slope,w,h,order,small=False):
    """little gabled house standing on the roof slope: front wall with window, cheeks, own slates"""
    t=.22; ow=w+.66; W=flat_map((x-ow/2,0,z),(1,0,0)); o=window(b,W,ow/2,y+.35,w*.78,h*.80,order,'round',t=.26,bars=(1,2),s=.6,curtain=not small); gh=ow*.72; ol=[(0,y-.5),(ow,y-.5),(ow,y+h+.35),(ow/2,y+h+.35+gh),(0,y+h+.35)]; wall(b,'trim',W,0,ow,y-.5,y+h+.35,[o],outer=ol,du=1.5,dy=1.5)
    dz=(h+.35+.5)/slope+.3; dr=(h+.35+gh+.5)/slope+.3
    for s in (-1,1):
        X=x+s*ow/2; P=np.array([(X,y-.5,z),(X,y+h+.35,z),(X,y+h+.35,z-dz),(X,y-.5,z-.02)]); b.add('trim',P,np.array([(0,1,2),(0,2,3)]) if s<0 else np.array([(2,1,0),(3,2,0)]))
        ev=np.array([x+s*(ow/2+.22),y+h+.35-.22*gh/(ow/2),z+.25]); rd=np.array([x,y+h+.35+gh+.08,z+.25]); eb=ev+[0,0,-dz-.35]; rb=rd+[0,0,-dr]; roof_face(b,*((ev,eb,rb,rd) if s>0 else (eb,ev,rd,rb)),L=.34,tile=.36,seed=int(abs(x)*7)+s+1)
        P,F,U=sweep([ev+[0,.02,.02],rd+[0,.02,.02]],rect(.12,.20,.02),up=(0,0,1)); b.add('trim',P,F,U,crease=30)
    bar(b,'lead',rd+[0,.08,0],rd+[0,.08,-dr],.07,6); finial(b,rd+[0,.05,-.05],.42)
    nn=norm(np.array([0,1.,slope])); dn=norm(np.array([0,-slope,1.])); X=np.array([x-ow/2-.09,x+ow/2+.09])                                                 # lead apron: turned up against the wall, dressed down over the slates
    P=np.array([[(q,y+.17,z+.012) for q in X],[(q,y+.115,z+.030) for q in X],*[[tuple(np.array([q,y,z])+dn*s_+nn*o_) for q in X] for s_,o_ in ((.05,.088),(.30,.088),(.315,.080),(.315,.02))]]).reshape(-1,3); b.add('lead',P,orient_up(P,grid_faces(6,2)),crease=30,tint=(.46,.55,.60),tess=.5)
    tm=(h+.35-.24*math.hypot(1,slope)*.5-.30)/slope/dz
    for s in (-1,1):                                                                                                                                         # soakers along the cheeks, ending under the eaves
        P=np.array([[np.array([x+s*(ow/2+a_),y,z])-dn*t_*(dz*math.hypot(1,slope))+nn*o_ for a_,o_ in ((.006,.24),(.006,.088),(.11,.088),(.115,.03))] for t_ in (-.02,.5*tm,tm)]).reshape(-1,3); b.add('lead',P,orient_up(P,grid_faces(3,4)),crease=30,tint=(.46,.55,.60))
def vault(b,lt):
    """loggia: marble floor, groin vault on ribs, back wall with doors, benches, hanging lanterns"""
    z1,z0=PZ1-.95,PZ1-8.0; w=PX1-PX0; bay=w/7; ys=T0+4.05; H=2.25; n=25; m=25
    P,F,_=box(((PX0+PX1)/2,T0-.12,(z0+PZ1)/2+.25),(w-1.2,.24,PZ1-z0+.7),0); f=np.abs(P[:,1]-T0)<1e-6; xs=np.linspace(PX0+.6,PX1-.6,57); zs=np.linspace(z0,PZ1+.35,14); X,Z=np.meshgrid(xs,zs); b.add('marble',np.c_[X.ravel(),np.full(X.size,T0),Z.ravel()],grid_faces(14,57)[:,::-1],np.c_[(X.ravel()-PX0)/bay,(Z.ravel()-z0)/bay])
    for i in range(7):
        cx=PX0+bay*(i+.5); u=np.sin(np.linspace(-1,1,n)*math.pi/2); v=np.sin(np.linspace(-1,1,m)*math.pi/2); U,V_=np.meshgrid(u,v); y=ys+H*np.sqrt(np.clip(1-np.minimum(np.abs(U),np.abs(V_))**2,0,1)); P=np.stack([cx+U*bay/2,y,(z0+z1)/2+V_*(z1-z0)/2],-1).reshape(-1,3); q=grid_faces(m,n); sg=(U.ravel()[q].mean(1)*V_.ravel()[q].mean(1))>0; F=np.vstack([q[sg][:,[0,1,2]],q[sg][:,[0,2,3]],q[~sg][:,[0,1,3]],q[~sg][:,[1,2,3]]]); b.add('plaster',P,F,np.c_[P[:,0],P[:,2]],crease=30)
        for s in (-1,1): t=np.sin(np.linspace(-1,1,27)*math.pi/2); path=np.c_[cx+t*bay/2,ys-.04+H*np.sqrt(np.clip(1-t**2,0,1)),(z0+z1)/2+s*t*(z1-z0)/2]; P,F,U=sweep(path,rect(.17,.15,.04),up=(0,1,0)); b.add('trim',P,F,U,crease=40)
        P,F,U=lathe([(0,-.18),(.16,-.15),(.26,-.05),(.28,.05),(.20,.10)],12,cum=True); b.add('gold',P+[cx,ys+H,(z0+z1)/2],F,U,crease=40)
        c=np.array([cx,ys+H-1.75,(z0+z1)/2]); bar(b,'iron',c+[0,.86,0],[cx,ys+H-.1,(z0+z1)/2],.014,5); lantern(b,c,.95,G(0,(i+.5)/7*.9),lights=lt)
    for i in range(8):
        x=PX0+bay*i; 
        for z in (z0,z1):
            x_=np.clip(x,PX0+.75,PX1-.75); P,F,U=lathe([(0,-.62),(.05,-.60),(.09,-.50),(.08,-.42),(.16,-.30),(.26,-.10),(.30,-.04),(.30,.05),(0,.05)],12,0,TAU); b.add('trim',P+[x_,ys,z+(.12 if z==z0 else -.12)],F,U,crease=40)
        if 0<i<7: t=np.sin(np.linspace(-1,1,27)*math.pi/2); path=np.c_[np.full(27,x),ys-.05+H*.98*np.sqrt(np.clip(1-t**2,0,1)),(z0+z1)/2+t*(z1-z0)/2]; P,F,U=sweep(path,rect(.40,.22,.05),up=(1,0,0)); b.add('trim',P,F,U,crease=40)
    Wi=flat_map((PX1,0,PZ1-.95),(-1,0,0)); wall(b,'ashlar',Wi,0,w,T0,ys+H+.3,[arch_outline(3.35,5.7,'round',12,w-bay*(i+.5),T0) for i in range(7)],du=1.,dy=1.)
    W=flat_map((PX0,0,z0),(1,0,0)); H_=[]
    for i in range(7):
        u=bay*(i+.5)
        if i in (1,3,5): H_.append(door(b,W,u,T0,2.1 if i==3 else 1.6,3.7 if i==3 else 3.1,t=.5))
        else: H_.append(window(b,W,u,T0+1.35,1.5,2.7,G(0,.3+.08*i),'round',t=.5,bars=(1,3),warm=.8))
        if i in (0,2,4,6): P,F,_=box((PX0+u,T0+.44,z0+.42),(2.5,.12,.62),.03); b.add('trim',P,F,crease=30); [b.add('trim',*(lambda q:(q[0],q[1]))(box((PX0+u+s*.95,T0+.19,z0+.42),(.24,.38,.5),.03)),crease=30) for s in (-1,1)]
    wall(b,'ashlar',W,0,w,T0,ys+H+.3,H_,du=1.,dy=1.)
    for x,ud,o in ((PX0+.62,(0,0,-1),z1+.95),(PX1-.62,(0,0,1),z0)): S=flat_map((x,0,o),ud); d=z1+.95-z0; wall(b,'ashlar',S,0,d,T0,ys+H+.3,[],du=1.2,dy=1.2)
def great(b,lt):
    c=np.array([-10.5,0,1.5]); r=5.3; y0,y1=7.,46.; wins=[]; k=0
    for j,y in enumerate(np.arange(12.5,43,3.35)):                                                               # windows climb with the stair inside
        for q in range(2 if j%2 else 3):
            a=j*.92+q*TAU/(2 if j%2 else 3)
            if y<24 and (-.9<(a+math.pi)%TAU-math.pi<.9 or 0.9<=(a+math.pi)%TAU-math.pi<2.2): continue
            wins.append((a,y,.95,2.3,'round',G(6,.05+.6*(y-12)/31)))
    W=cyl_map(c,r); H=[window(b,W,(a%TAU)*r if (a%TAU)*r>.75 else .8,y,w,h,o,k_,t=.55,s=.8,bars=(1,2)) for a,y,w,h,k_,o in wins]+[door(b,W,2.72*r,8.3,1.5,2.9,t=.5)]; wrapwall(b,c,r,y0,y1,H); steps(b,W,2.72*r,8.3,2.3)
    for y in (25.36,35.42): course(b,c,r,y,STRING,56)
    corbels(b,W,TAU*r,y1,.95,h=1.5,w=.30,n=36); ro=r+.95; Wc=cyl_map(c,ro); course(b,c,ro,y1,[(-1.0,-.02),(.08,0),(.14,.08),(.14,.22),(0,.27)],56)
    P,F,U=lathe([(0,y1+.32),(ro-.05,y1+.32)],56); b.add('paving',P+c,F[:,::-1]); n=12
    for i in range(n): a0,a1=TAU*i/n,TAU*(i+1)/n; g=ro-.25; balustrade(b,(c[0]+math.sin(a0)*g,c[2]+math.cos(a0)*g),(c[0]+math.sin(a1)*g,c[2]+math.cos(a1)*g),y1+.3,post1=False,rail=1.0)
    # belfry: eight arches on a drum, the bell hangs in the open
    rb=4.05; yb=y1+.32; yt=yb+7.4; Wb=cyl_map(c,rb); per=TAU*rb; H=[]
    for i in range(8): u=per*(i+.5)/8; o=arch_outline(1.95,5.6,'round',9,u,yb+.75); H.append(o); loop_sweep(b,'trim',Wb,o,[(0,.02),(0,-.62)],crease=30); loop_sweep(b,'trim',Wb,o,[(.22,-.02),(.22,.06),(.16,.10),(.06,.10),(0,.04),(0,0)],crease=30)
    wrapwall(b,c,rb,yb,yt,H); Wi=lambda U,Y,D: Wb(U,Y,np.asarray(D)-.62); us=[h for h in H]; n0=len(b.parts['ashlar']); wall(b,'ashlar',Wi,0,per,yb,yt,H,du=.7,dy=.9); C,U_,T,Ww,cr,te=b.parts['ashlar'][n0]; b.parts['ashlar'][n0]=(C[:,::-1],U_[:,::-1],T[:,::-1],Ww[:,::-1],cr,te)
    for i in range(8): u=per*i/8; column(b,Wb(u,yb+.02,.18),6.9,.20,seg=12)
    P,F,U=lathe([(0,yt-.02),(rb-.5,yt-.02)],32); b.add('oak',P+c,F,U,tint=(.8,.7,.6)); course(b,c,rb+.12,yt-.1,CORN,56)
    bell(b,c+[0,yb+5.4,0]); 
    for a in (0.4,2.5,4.6): lt.append(dict(p=(c+[math.sin(a)*2.4,yb+4.6,math.cos(a)*2.4]).tolist(),o=G(6,.86),k=2.2))
    P,F,U=lathe([(.001,0),(.16,.06),(.20,.20),(.12,.42),(.001,.62)],10)
    for a in (0.4,2.5,4.6): p=c+[math.sin(a)*2.4,yb+4.3,math.cos(a)*2.4]; lantern(b,p,1.5,G(6,.86)); bar(b,'iron',p+[0,1.33,0],[p[0],yt,p[2]],.025,6)
    e=rb+.85; ht=17.5; cone_roof(b,c,[(e,yt+.12),(e*.80,yt+1.6),(e*.56,yt+5.0),(e*.27,yt+11.6),(.10,yt+ht)],L=.44,tile=.44,seed=11); P,F,U=lathe([(rb,yt+.0),(e*.97,yt+.08)],36); b.add('oak',P+c,F,U,tint=(.6,.55,.5)); finial(b,c+[0,yt+ht,0],1.7,2.0)
    for i in range(4): a=TAU*(i+.5)/4+.2; lucarne(b,c,a,yt+3.0,e*.70,G(6,.92))
    # a slim oriel turret hangs on the shaft and breaks its outline
    a=-1.0; t=c+[math.sin(a)*(r+.75),0,math.cos(a)*(r+.75)]; P,F,U=lathe([(.05,27.2),(.35,27.5),(.62,28.6),(1.05,29.6),(1.50,30.5),(1.72,31.4),(1.72,31.7)],22,cum=True); b.add('trim',P+t,F,U,crease=40); tower(b,t+[0,0,0],1.62,31.6,40.2,8.2,[(a+q,y,.5,1.35,'round',G(6,.5+.05*i)) for i,(q,y) in enumerate(((0,33.0),(1.0,35.1),(-1.0,35.1),(0,37.2)))],over=.22,seed=21,courses=(32.3,),vane=2.0,batter=False,lights=G(6,.8)); return c
def lucarne(b,c,a,y,r,order):
    R=roty(a); q=Builder(); fz=.20; W=flat_map((-.55,0,fz),(1,0,0)); o=window(q,W,.55,.25,.55,.95,order,'round',t=.2,bars=(0,1),s=.4,sill=False,curtain=False); wall(q,'trim',W,0,1.1,-.66,1.35,[o],outer=[(0,-.66),(1.1,-.66),(1.1,1.3),(.55,2.15),(0,1.3)],du=2,dy=2); o2=offset(np.asarray(o),.05); q2,T2=cdt([o2],[]); q.add('room',W(q2[:,0],q2[:,1],np.full(len(q2),-.17)),T2,q2,w=order,tint=(1.1,1.05,1.))          # the drum of the spire runs close behind: the lit room is only a hand deep
    for s in (-1,1): P=np.array([(s*.55,-.66,fz),(s*.55,1.3,fz),(s*.55,1.3,-1.3),(s*.55,-.66,-.5)]); q.add('trim',P,np.array([(0,1,2),(0,2,3)]) if s<0 else np.array([(2,1,0),(3,2,0)])); A=np.array([(s*.70,1.12,.14+fz),(0,2.28,.14+fz),(0,2.28,-2.),(s*.70,1.12,-1.5)]); q.add('slate',A,np.array([(0,1,2),(0,2,3)]) if s<0 else np.array([(2,1,0),(3,2,0)]),tint=(.35,.5,.55)); q.add('slate',A-[s*.03,.05,0],np.array([(0,1,2),(0,2,3)])[:,::-1] if s<0 else np.array([(2,1,0),(3,2,0)])[:,::-1],tint=(.2,.3,.34))
    finial(q,np.array([0,2.22,.05+fz]),.35); k=.24/3.4/.70; X=np.linspace(-.60,.60,13)                                                                       # apron dressed down over the slates, following the cone
    P=np.array([[ (x,y_,math.sqrt((r*(1-k*y_))**2-x*x)-r+o) for x in X] for y_,o in ((-.40,.02),(-.42,.094),(-.74,.098),(-.77,.104),(-.78,.02))]).reshape(-1,3); q.add('lead',P,grid_faces(5,13)[:,::-1],crease=40,tint=(.46,.55,.60)); b.merge(q,R,c+[math.sin(a)*r,y,math.cos(a)*r])
def bell(b,c):
    P,F,U=lathe([(.95,-1.55),(1.02,-1.50),(.98,-1.40),(.80,-1.10),(.66,-.70),(.60,-.35),(.50,-.12),(.30,-.02),(0,0)],28,cum=True); b.add('bronze',P+c,F,U,crease=40); b.add('bronze',P*[.9,.96,.9]+c,F[:,::-1],U,crease=40)
    for y,r in ((-1.28,.93),(-.55,.655),(-.45,.64)): P,F,U=sweep([(math.sin(a)*r,y,math.cos(a)*r) for a in np.linspace(0,TAU,28,endpoint=False)],ring(.022,5),closed=True); b.add('bronze',P+c,F,U,crease=60)
    bar(b,'iron',c+[0,-.1,0],c+[0,-1.35,0],.035,6); P,F=icosphere(2); b.add('iron',P*.15+c+[0,-1.42,0],F,crease=80); P,F,_=box((0,.26,0),(7.36,.42,.42),.04); b.add('oak',P+c,F,crease=30)
    for s in (-1,1):                                                                                         # the beam is built into the drum and rests on corbel stones
        for h,d in ((-.12,.62),(-.36,.38)): P,F,_=box((s*(3.50-d/2),h,0),(d,.24,.62),.04); b.add('trim',P+c,F,crease=30)
    for s in (-.18,.18): P,F,U=sweep([c+[s,-.05,-.18],c+[s,.30,-.26],c+[s,.52,0],c+[s,.30,.26],c+[s,-.05,.18]],rect(.07,.05,.01)); b.add('iron',P,F,U,crease=40)
def chapel(b,lt):
    x0,x1,z0,z1=21.,38.,-9.5,-1.; y0,yt=8.2,20.5; w=x1-x0; d=z1-z0; zc=(z0+z1)/2
    for S,sg in ((flat_map((x0,0,z1),(1,0,0)),1),(flat_map((x1,0,z0),(-1,0,0)),-1)):
        H=[window(b,S,w*(i+.5)/4,y0+3.4,1.75,6.9,G(4,.1+.2*i if sg>0 else .15+.2*i),'gothic',t=.7,bars=(1,4),tracery=True,curtain=False,warm=1.15) for i in range(4)]; wall(b,'ashlar',S,0,w,y0-1.5,yt,H,du=1.2,dy=1.2)
        for i in range(5):                                                                                 # stepped buttresses
            u=np.clip(w*i/4,.35,w-.35)
            for (h0,h1,dp) in ((y0-1.5,y0+4.5,1.25),(y0+4.5,yt-2.4,.75)): wbox(b,'ashlar',S,u,(h0+h1)/2,dp/2-.02,.72,h1-h0,dp,.04,tint=jit((.98,.97,.95),.03)); Q=np.array([(0,0),(0,.75),(dp,0)]); P=np.vstack([S(np.full(3,u+s*.42),h1+Q[:,1],Q[:,0]) for s in (-1,1)]); b.add('trim',P,orient(P,np.array([(0,1,2),(3,5,4),(0,3,4),(0,4,1),(1,4,5),(1,5,2),(2,5,3),(2,3,0)])),crease=20)
    S=flat_map((x0,0,z0),(0,0,1)); gh=8.8; steps(b,S,d/2,8.3,3.2); wall(b,'ashlar',S,0,d,y0-1.5,yt,[door(b,S,d/2,8.3,2.1,3.9,t=.6,kind='gothic'),rose(b,S,d/2,yt-2.2,1.9,G(4,.55))],outer=[(0,y0-1.5),(d,y0-1.5),(d,yt),(d/2,yt+gh),(0,yt)],du=1.3,dy=1.3)
    # apse: five faces with tall lights, half-pyramid roof
    n=5; r=d/2; A=[(x1+math.sin(a)*r*1.06,zc+math.cos(a)*r) for a in np.linspace(0,math.pi,n+1)]
    for i in range(n):
        p,q=np.array(A[i]),np.array(A[i+1]); L=np.linalg.norm(q-p); S=flat_map((p[0],0,p[1]),(q[0]-p[0],0,q[1]-p[1])); H=[window(b,S,L/2,y0+3.4,1.05,6.4,G(4,.75+.04*i),'gothic',t=.55,bars=(1,4),curtain=False,warm=1.15)]; wall(b,'ashlar',S,0,L,y0-1.5,yt,H,du=1.1,dy=1.2); roof_face(b,(p[0]+(p[0]-x1)*.12,yt+.2,p[1]+(p[1]-zc)*.12),(q[0]+(q[0]-x1)*.12,yt+.2,q[1]+(q[1]-zc)*.12),(x1-.6,yt+gh,zc),(x1-.6,yt+gh,zc),seed=30+i)
    R=[(x0,z1),(x1,z1)]+A[1:-1]+[(x1,z0),(x0,z0)]; band(b,R,yt,CORN); band(b,R,y0+2.6,STRING,door=(x0,zc,1.42)); roof_face(b,(x0-.4,yt+.2,z1+.55),(x1,yt+.2,z1+.55),(x1-.6,yt+gh,zc),(x0-.4,yt+gh,zc),seed=36); roof_face(b,(x1,yt+.2,z0-.55),(x0-.4,yt+.2,z0-.55),(x0-.4,yt+gh,zc),(x1-.6,yt+gh,zc),seed=37); [crest(b,(p_,yt+gh+.05,zc),(q_,yt+gh+.05,zc)) for p_,q_ in ((x0-.4,x0+8-.90),(x0+8+.90,x1-.6))]; finial(b,(x1-.6,yt+gh,zc),1.2)
    c=np.array([x0+8.,yt+gh-1.6,zc]); P,F,_=box(c+[0,.8,0],(1.7,2.6,1.7),.05); b.add('lead',P,F,crease=30)            # flèche
    for i in range(8): a=TAU*(i+.5)/8; bar(b,'trim',c+[math.sin(a)*.72,2.,math.cos(a)*.72],c+[math.sin(a)*.72,4.6,math.cos(a)*.72],.09,6)
    course(b,c,.80,4.6,STRING,16); course(b,c,.80,2.1,STRING,16); cone_roof(b,c,[(1.12,4.7),(.86,5.4),(.42,8.6),(.07,13.2)],L=.26,tile=.155,seed=38,th=.024); finial(b,c+[0,13.2,0],1.)
def wing(b,lt):
    x0,x1,z0,z1=-33.,-15.,6.,14.5; y0,yt=2.,14.2; w=x1-x0; S=flat_map((x0,0,z1),(1,0,0)); H=[]
    for i in range(5): u=w*(i+.5)/5; H.append(window(b,S,u,4.9,1.15,2.5,G(1,.1+.15*i),'round',bars=(1,3))); H.append(window(b,S,u,9.7,1.2,2.8,G(1,.2+.15*((i*2)%5)),'gothic',bars=(1,3)))
    wall(b,'ashlar',S,0,w,y0-3,yt,H,du=1.2,dy=1.2); S=flat_map((x1,0,z0),(-1,0,0)); H=[window(b,S,w*(i+.5)/5,9.7,1.1,2.4,G(1,.25+.13*i),'round') for i in range(1,5)]; wall(b,'ashlar',S,0,w,y0-1,yt,H,du=1.2,dy=1.2); S=flat_map((x0,0,z0),(0,0,1)); wall(b,'ashlar',S,0,z1-z0,y0-3,yt,[window(b,S,4.2,9.7,1.1,2.4,G(1,.8),'round')],du=1.2,dy=1.2)
    R=[(x0,z1),(x1,z1),(x1,z0),(x0,z0)]; band(b,R,8.6,STRING); band(b,R,yt,CORN); e=.6; zc=(z0+z1)/2; ry=yt+.2; ht=7.8; A=(x0-e,ry,z1+e);B=(x1+.05,ry,z1+e);C=(x1+.05,ry,z0-e);D=(x0-e,ry,z0-e); r0=(x0+3.,ry+ht,zc); r1=(x1+.05,ry+ht,zc); sl=ht/(z1+e-zc); [open_roof(x0+4.8+5.4*i,z1+e-.75,sl,1.0,1.7) for i in range(2)]; roof_face(b,A,B,r1,r0,seed=41); roof_face(b,C,D,r0,r1,seed=42); roof_face(b,D,A,r0,r0,seed=43); crest(b,r0,(x1-.3,ry+ht,zc)); finial(b,r0,1.); sl=ht/(z1+e-zc)
    for i in range(2): dormer(b,x0+4.8+5.4*i,z1+e-.75,ry+.75*sl,sl,1.0,1.7,G(1,.7+.09*i))
    for p,q in ((A,r0),(D,r0)): bar(b,'lead',np.array(p)+[0,.12,0],np.array(q)+[0,.1,0],.11,8)
def terrace(b,lt):
    """promenade on the water with a stair going down into it"""
    O=[(-19.,PZ1-.2),(-19.,24.),(-13.,30.),(-3.5,33.),(9.5,33.),(19.,30.),(25.,24.),(25.,PZ1-.2)]; sx0,sx1=-1.8,7.8
    P2,T=cdt([np.array(O)[:, :]],[(x,z) for x in np.arange(-18,25,1.6) for z in np.arange(18,33,1.6) if inside(np.array([(x,z)]),np.array(O))[0]]); P=np.c_[P2[:,0],np.full(len(P2),T0),P2[:,1]]; c=P[T[0]]; T=T if np.cross(c[1]-c[0],c[2]-c[0])[1]>0 else T[:,::-1]; b.add('paving',P,T,P2,tess=1.3)
    for i in range(len(O)-1):
        p,q=np.array(O[i]),np.array(O[i+1]); L=np.linalg.norm(q-p); S=flat_map((p[0],0,p[1]),(q[0]-p[0],0,q[1]-p[1])); wall(b,'ashlar',S,0,L,-3.4,T0,[],du=1.2,dy=1.2)
        for (yy,h,dp) in ((T0-.12,.30,.24),(.55,.24,.20)): wbox(b,'trim',S,L/2,yy,.05,L+.12,h,dp,.05,tess=1.3)
        for u in np.arange(1.8,L-1,3.6): wbox(b,'ashlar',S,u,-1.1,.18,.9,3.9,.42,.05,tint=jit((.95,.95,.94),.03)); Q=np.array([(-.02,0),(-.02,.62),(.39,0)]); P=np.vstack([S(np.full(3,u+s*.45),.85+Q[:,1],Q[:,0]) for s in (-1,1)]); b.add('trim',P,orient(P,np.array([(0,1,2),(3,5,4),(0,3,4),(0,4,1),(1,4,5),(1,5,2),(2,5,3),(2,3,0)])),crease=20,tint=(.80,.77,.73))          # buttresses with a weathered slope
        if i==3: balustrade(b,p,(sx0-.35,33.),T0); balustrade(b,(sx1+.35,33.),q,T0,post1=False)
        else: balustrade(b,p,q,T0,post0=True,post1=False)
    n=16; rise=(T0+.95)/n; run=.46; rg=np.random.default_rng(16)
    for i in range(n):
        y=T0-rise*(i+1); cut=np.r_[sx0,np.sort(np.linspace(sx0,sx1,7)[1:-1]+rg.uniform(-.28,.28,5)+(.40 if i%2 else -.40)),sx1]
        for a_,z_ in zip(cut[:-1],cut[1:]): P,F,_=box(((a_+z_)/2,y+rise/2-.55+rg.uniform(-.004,.004),33.+run*(i+.5)+.02),(z_-a_-.012,rise+1.1,run+.04),.022); b.add('trim',P,F,crease=30,tint=jit((.90,.86,.83),.05))          # slabs that break joint from step to step
    for x in (sx0-.36,sx1+.36):                                                                             # cheek walls step down with the stair and end in lamp plinths at the water
        z1=33.+run*n; P=np.array([(x+s*.34,y,z) for s in (-1,1) for (y,z) in ((-3.2,32.9),(T0+.42,32.9),(T0+.42,33.6),(.72,z1-1.3),(.72,z1),(-3.2,z1))]); F=np.vstack([tri4([(a,(a+1)%6,(a+1)%6+6,a+6) for a in range(6)]),np.array([(0,2,1),(0,3,2),(0,5,3),(5,4,3),(6,7,8),(6,8,9),(6,9,11),(11,9,10)])]); b.add('trim',P,orient(P,F),crease=25,tess=1.2); lamppost(b,(x,.72,z1-.55),2.5,G(0,.05 if x<0 else .12),lt,1.25)
    for i,(x,z) in enumerate(((-18.6,23.8),(-12.8,29.4),(18.8,29.4),(24.6,23.8))): lamppost(b,(x*.955,T0,z-.75),3.0,G(0,.2+.17*i),lt,1.25)
    for x,z,s in ((-16.2,19.8,1.),(-9.5,26.6,.9),(14.5,26.8,1.),(22.2,19.8,.95)): urn(b,(x,T0,z),s)
def urn(b,c,s=1.):
    c=np.asarray(c,float); P,F,U=lathe([(.42,0),(.42,.12),(.30,.18),(.20,.30),(.22,.40),(.46,.62),(.62,.92),(.66,1.12),(.74,1.16),(.74,1.24),(.62,1.24),(.58,1.10),(0,1.08)],20,cum=True); b.add('trim',P*s+c,F,U,crease=35); r=np.random.default_rng(int(c[0]*10+c[2])+999)
    for i in range(46): a=r.random()*TAU; q=.5*math.sqrt(r.random()); h=r.uniform(.25,.8); p=c+np.array([math.cos(a)*q,1.05,math.sin(a)*q])*s; o=np.array([math.cos(a),0,math.sin(a)])*r.uniform(.15,.55); path=[p,p+o*.35+[0,h*.75,0],p+o*1.1+[0,h*.85 if i%2 else h*.45,0]]; P,F,U=sweep(path,np.array([(-.05,0),(0,-.012),(.05,0),(0,.012)]),up=(0,1,0),scale=[.5,1.2,.1]); b.add('leaf',P,F,U,crease=60,tint=jit((.62,.86,.52),.2))
    for i in range(26): a=r.random()*TAU; q=.55*math.sqrt(r.random()); h=1.25+.55*r.random()-.4*q; p=c+np.array([math.cos(a)*q*1.15,h,math.sin(a)*q*1.15])*s; rosette(b,p,.11*s*r.uniform(.8,1.2),jit((1.,.80,.84) if i%3 else (1.,.95,.86),.05),a)
def rosette(b,p,r,tint,a,n=6):
    P=[(0,-r*.2,0)];F=[]
    for i in range(n): t=TAU*i/n+a; w=.42; o=len(P); P+=[(math.cos(t-w)*r*.72,r*.18,math.sin(t-w)*r*.72),(math.cos(t)*r,r*.42,math.sin(t)*r),(math.cos(t+w)*r*.72,r*.18,math.sin(t+w)*r*.72)]; F+=[(0,o+1,o),(0,o+2,o+1),(0,o,o+1),(0,o+1,o+2)]
    b.add('petal',np.array(P)+p,np.array(F),tint=tint,crease=25)
def gate(b,lt):
    """gatehouse on the east spur of the rock, facing the bridge (+x)"""
    x=47.; zc=-16.; y0=8.6; w=9.; S=flat_map((x,0,zc+w/2),(0,0,-1)); o=arch_outline(4.4,5.6,'gothic',10,w/2,y0); jamb=np.vstack([o[1:],o[:1]])
    for d0,d1 in ((0,.97),(.97,1.94),(2.46,3.6),(3.6,4.73),(4.73,5.87),(5.87,7.)): voussoirs(b,lambda U,Y,D,d0=d0: S(U,Y,np.asarray(D)-d0),o,d1-d0,L=.52)
    loop_sweep(b,'trim',S,jamb,[(0,-1.94),(.34,-1.94),(.34,-2.46),(0,-2.46)],closed=False,crease=20,tint=(.40,.38,.37))                                # the slot the portcullis runs in
    loop_sweep(b,'trim',S,o,[(.42,-.02),(.42,.10),(.32,.18),(.14,.18),(.08,.08),(0,.08),(0,0)],crease=30); H=[o]+[window(b,S,w/2+s*1.6,y0+7.4,.9,2.1,G(5,.75),'gothic') for s in (-1,1)]; wall(b,'ashlar',S,0,w,y0-3.,y0+11.6,H,du=1.,dy=1.)
    B=flat_map((x-7.,0,zc-w/2),(0,0,1)); wall(b,'ashlar',B,0,w,y0-3,y0+11.6,[arch_outline(4.4,5.6,'gothic',10,w/2,y0)]+[window(b,B,w/2+s*1.8,y0+7.4,.9,2.1,G(5,.85),'gothic') for s in (-1,1)],du=1.,dy=1.)
    for z,ud,o_ in ((zc+w/2,(1,0,0),x-7),(zc-w/2,(-1,0,0),x)): wall(b,'ashlar',flat_map((o_,0,z),ud),0,7.,y0-3,y0+11.6,[],du=1.2,dy=1.2)
    R=[(x-7,zc+w/2),(x,zc+w/2),(x,zc-w/2),(x-7,zc-w/2)]; band(b,R,y0+6.7,STRING); band(b,R,y0+11.6,CORN); ry=y0+11.8; ht=7.; e=.5; A=(x-7-e,ry,zc+w/2+e);B_=(x+e,ry,zc+w/2+e);C=(x+e,ry,zc-w/2-e);D=(x-7-e,ry,zc-w/2-e); r0=(x-3.5,ry+ht,zc+1.4); r1=(x-3.5,ry+ht,zc-1.4); roof_face(b,A,B_,r0,r0,seed=51); roof_face(b,B_,C,r1,r0,seed=52); roof_face(b,C,D,r1,r1,seed=53); roof_face(b,D,A,r0,r1,seed=54); crest(b,r0,r1); [finial(b,p,.9) for p in (r0,r1)]
    for s in (-1,1): tower(b,(x-.4,0,zc+s*(w/2+.6)),2.15,y0-2.6,y0+11.,8.4,[(math.pi/2+s*.3,y0+3,.5,1.5,'round',G(5,.7)),(math.pi/2-s*.2,y0+7.6,.5,1.5,'round',G(5,.8))],seed=55+s,courses=(y0+6.4,),lights=G(5,.9)); lantern(b,(x+.72,y0+4.4,zc+s*2.85),1.1,G(5,.66),lights=lt); arm(b,(x,y0+5.5,zc+s*2.85),.72)
    P,F,_=box((x-3.5,y0-.14,zc),(7.4,.3,4.6),0); b.add('paving',P,F,tess=1.2)
    for k in np.linspace(-1.62,1.62,9):                                                                      # portcullis, drawn up: every spike ends at the same height, bars and rails run on into the slot
        yt=arch_top(o,w/2+k,y0,y0+5.6); P,F,_=box((x-2.2,(y0+3.42+yt+.30)/2,zc+k),(.075,yt+.30-y0-3.42,.075),.012); b.add('iron',P,F,crease=30); P,F,U=lathe([(0,-.24),(.052,-.02),(.052,.02),(0,.03)],4); b.add('iron',P+[x-2.2,y0+3.42,zc+k],F,U,crease=20)
    for yy,hh in ((3.62,.15),(4.25,.085),(4.88,.085)): h=half(o,w/2,4.4,y0+yy)+.28; P,F,_=box((x-2.2+.055,y0+yy,zc),(.05,hh,2*h),.01); b.add('iron' if hh<.1 else 'oak',P,F,crease=30,tint=(1,1,1) if hh<.1 else (.55,.48,.42))
def bridge(b,lt,x1=183.,n=8):
    """round arches: with their mirror image each one closes to a full circle"""
    x0=48.; zc=-16.; dz=-14.; yd=8.45; R=6.1; p=(x1-x0)/n; hw=3.1; f=lambda x: zc+dz*ss_((x-x0)/(x1-x0)); g=lambda x: yd+.9*math.sin(math.pi*np.clip((x-x0)/(x1-x0),0,1))
    def W(sg):
        def m(U,Y,D): U,Y,D=np.broadcast_arrays(np.asarray(U,float),Y,D); x=x0+(U if sg>0 else (x1-x0)-U); return np.stack([x,Y,zc+dz*ss_((x-x0)/(x1-x0))+sg*(hw+D)],-1)
        m.R=1e9; return m
    L=x1-x0
    for sg in (1,-1):
        w=W(sg); H=[]
        for i in (range(n-1) if sg>0 else range(1,n)):                                                         # the bay on the bank is solid wall
            u=p*(i+.5); o=np.array([(u-R,-2.5),(u+R,-2.5)]+[(u+R*math.cos(a),.35+R*math.sin(a)) for a in np.linspace(0,math.pi,25)]); H.append(o); ring_stones(b,w,np.vstack([o[1:],o[:1]]),[(.62,-.02),(.62,.10),(.10,.10),(0,.04),(0,-.03)],.66)                  # both feet go down to the same depth, open below
            if sg>0:                                                                                          # barrel soffit from face to face
                q=np.r_[[o[1]],o[2:],[o[0]]]; k=len(q); zz=np.linspace(0,1,6); P=np.array([[ (x0+a[0],a[1],zc+dz*ss_(a[0]/L)+hw-2*hw*t) for a in q] for t in zz]).reshape(-1,3); b.add('ashlar',P,grid_faces(6,k),np.array([[ (c*.6,t*2*hw) for c in range(k)] for t in zz]).reshape(-1,2),crease=40)
        ou=[(0,-3.5),(L,-3.5)]+[(u,g(x0+(u if sg>0 else L-u))) for u in np.linspace(L,0,46)]; ou=[(a,c) for a,c in ou]; wall(b,'ashlar',w,0,L,-3.5,8.5,[np.array([(max(.01,x),y) for x,y in h]) for h in H],outer=ou,du=1.3,dy=1.2)
        for i in range(1,n):                                                                                  # cutwaters with sloped caps
            u=p*i; C=np.array([(-1.18,-.02),(-1.18,.62),(-.86,1.18),(-.40,1.62),(.40,1.62),(.86,1.18),(1.18,.62),(1.18,-.02)]); k=len(C)                   # blunt nose, as deep as a pier, with a coped cap
            for mat,rows in (('ashlar',[(1.,-3.5),(1.,-1.2),(1.,.6),(1.,2.55)]),('trim',[(1.02,2.52),(1.08,2.56),(1.08,2.78),(1.,2.84),(.72,3.55),(.36,4.30),(.02,4.72)])): V=np.vstack([w(u+C[:,0]*q,np.full(k,y),np.maximum(C[:,1]*q,-.02)) for q,y in rows]); F=grid_faces(len(rows),k); c0=V[F].mean(1); nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); F=F if (nn*(c0-w(np.array([u]),np.array([0.]),np.array([.2]))[0])*[1,0,1]).sum()>0 else F[:,::-1]; b.add(mat,V,F,crease=32,tess=1.2)
        us=np.linspace(0,L,46); X=x0+(us if sg>0 else L-us)
        for prof in ([(-.02,-.30),(.22,-.22),(.28,-.02),(.28,.12),(-.45,.12)],):                                  # string under the parapet
            P=np.array([[ (x,g(x)+h,f(x)+sg*(hw+d)) for x in X] for d,h in prof]).reshape(-1,3); b.add('trim',P,grid_faces(len(prof),46),crease=30,tess=1.4)
        P=np.array([[ (x,g(x)+h,f(x)+sg*(hw+d)) for x in X] for d,h in ((.12,.10),(.12,1.0),(.20,1.02),(.20,1.18),(-.36,1.18),(-.36,1.02),(-.28,1.),(-.28,-.02))]).reshape(-1,3); b.add('ashlar',P,grid_faces(8,46),crease=25,tess=1.4)
        for i in range(0,n+1,2): x=np.clip(x0+p*i,x0+1.2,x1-1.); lamppost(b,(x,g(x)+1.18,f(x)+sg*(hw-.08)),1.9,G(5,.1+.5*(1-i/n)),lt,1.15)
    xs=np.linspace(x0-.6,x1,64); zs=np.linspace(-1,1,7); P=np.array([[ (x,g(x)+.05*(1-t*t),f(x)+t*(hw-.2)) for x in xs] for t in zs]).reshape(-1,3); b.add('paving',P,grid_faces(7,64) if np.cross(P[1]-P[0],P[64]-P[0])[1]>0 else grid_faces(7,64)[:,::-1],np.c_[P[:,0],P[:,2]])
    E=20.; hd=np.array([1.,0,-.213]); hd/=np.linalg.norm(hd); sd=np.array([-hd[2],0,hd[0]]); lay=lambda u: np.array([x1,0,zc+dz])+u*(hd*min(1,u/3.)+np.array([1.,0,0])*(1-min(1,u/3.))); us=np.linspace(-.4,15.2,18); P=np.array([lay(max(0,u))+[min(u,0),max(8.45,8.35+4*(u-4)/76.7)+.075+.05*(1-t*t),0]+(sd*min(1,max(0,u)/3.)+np.array([0,0,1.])*(1-min(1,max(0,u)/3.)))*t*(hw-.2+1.5*(max(0,u)/E)**2) for t in zs for u in us]); b.add('paving',P,grid_faces(7,18) if np.cross(P[1]-P[0],P[18]-P[0])[1]>0 else grid_faces(7,18)[:,::-1],np.c_[P[:,0],P[:,2]])
    for i in range(9): t=(i-4)*.72; P,F,_=box((0,0,0),(.42,.34,.68),.035,roty(math.atan2(sd[0],sd[2]))); b.add('trim',P+lay(15.3)+sd*t+[0,8.35+4*11.3/76.7-.05,0],F,crease=30,tint=jit((.90,.88,.84),.06))        # a sill of set stones where the paving gives way to the cart track
    # abutment: the parapets run on over the bank, flare a little and end in capped piers whose feet are well below the turf
    for sg in (1,-1):
        def V(U,Y,D,sg=sg):
            U,Y,D=np.broadcast_arrays(np.asarray(U,float),Y,D); u=U if sg>0 else E-U; k=np.clip(u/E,0,1); c=np.array([x1,0,zc+dz])+u[...,None]*(hd*np.clip(u/3.,0,1)[...,None]+np.array([1.,0,0])*(1-np.clip(u/3.,0,1))[...,None]); return c+sd*(sg*(hw+D+1.5*k*k))[...,None]*np.clip(u/3.,0,1)[...,None]+np.array([0,0,1.])*(sg*(hw+D+1.5*k*k))[...,None]*(1-np.clip(u/3.,0,1))[...,None]+np.stack([np.zeros_like(Y),Y,np.zeros_like(Y)],-1)
        V.R=1e9; wall(b,'ashlar',V,0,E,-1.5,yd,[],du=1.2,dy=1.2); us=np.linspace(0,E,18)
        for mat,prof in (('trim',[(-.02,-.30),(.22,-.22),(.28,-.02),(.28,.12),(-.45,.12)]),('ashlar',[(.12,.10),(.12,1.0),(.20,1.02),(.20,1.18),(-.36,1.18),(-.36,1.02),(-.28,1.),(-.28,-.02)])):
            P=np.vstack([V(us,np.full(18,yd+h),np.full(18,d)) for d,h in prof]); b.add(mat,P,grid_faces(len(prof),18),crease=27,tess=1.4)
        u=E-.2 if sg>0 else .2; wbox(b,'ashlar',V,u,yd-1.4,-.05,1.5,6.2,1.5,.05,tess=1.2); wbox(b,'trim',V,u,yd+1.78,-.05,1.8,.22,1.8,.06); P,F,U=lathe([(.62,0),(.50,.10),(.20,.18),(.20,.26),(.44,.48),(.46,.70),(.34,.92),(.0,1.04)],14); b.add('trim',P+V(np.array([u]),yd+1.88,-.05)[0],F,U,crease=50)
def ring_stones(b,W,path,sec,pitch,gap=.022,mat='trim'):
    """an arch ring cut into stones: each is the moulding swept over its own stretch, closed at the joints; a dark bed lies a little behind"""
    path=np.asarray(path,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(path,axis=0).T))]; L=s[-1]; m=int(round(L/pitch)); m+=1-m%2; at=lambda q: np.c_[np.interp(q,s,path[:,0]),np.interp(q,s,path[:,1])]
    def nrm(q): t=at(np.clip(q+.05,0,L))-at(np.clip(q-.05,0,L)); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; return np.c_[t[:,1],-t[:,0]]
    c=path.mean(0); sg=1 if ((at(np.array([L*.5]))-c)*nrm(np.array([L*.5]))).sum()>0 else -1; sec=np.asarray(sec,float); k=len(sec); T=tri_simple(sec)
    def strip(q,sc,tint,caps):
        p,n_=at(q),nrm(q)*sg; P=np.vstack([W(p[:,0]+n_[:,0]*o,p[:,1]+n_[:,1]*o,np.full(len(q),d)) for o,d in sc]); u=len(q); F=grid_faces(k,u); f=P[F[(k-2)*(u-1)+(u-1)//2 if False else 0]]
        mid=P.mean(0); ctr=P.reshape(k,u,3)[:,u//2].mean(0); nn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); F=F if (nn*(P[F].mean(1)-ctr)).sum()>0 else F[:,::-1]; U=np.stack(np.broadcast_arrays(q[None]+rng.uniform(0,3),np.r_[0,np.cumsum(np.hypot(*np.diff(sec,axis=0).T))][:,None]),-1).reshape(-1,2); b.add(mat,P,F,U,crease=30,tint=tint)
        if caps:
            for i,j in ((0,1),(u-1,u-2)):
                Q=P.reshape(k,u,3)[:,i]; d=Q.mean(0)-P.reshape(k,u,3)[:,j].mean(0); f=Q[T[0]]; G_=T if np.cross(f[1]-f[0],f[2]-f[0])@d>0 else T[:,::-1]; b.add(mat,Q,G_,crease=20,tint=tint)
    for i in range(m):
        key=i==m//2; a,z=L*i/m+gap/2,L*(i+1)/m-gap/2; sc=sec*[1.10 if key else 1.,1]+[[0,.05 if key else 0]]*k; strip(np.linspace(a,z,4),sc,jit((1.,.985,.96),.07),True)
    strip(np.linspace(0,L,4*m+1),np.c_[sec[:,0]*.96+.012,sec[:,1]-.045],(.42,.40,.39),False)
def ss_(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def curtain_wall(b,lt):
    """rear ward: wall walk with merlons between two drum towers"""
    pts=[(-28.4,6.6),(-31.,-9.),(-21.,-22.),(-3.,-27.),(15.,-26.),(30.,-20.),(40.9,-20.3)]; y0,yt=6.2,15.
    for i in range(len(pts)-1):
        p,q=np.array(pts[i]),np.array(pts[i+1]); L=np.linalg.norm(q-p)
        for sg,(a,c) in ((1,(q,p)),(-1,(p,q))): S=flat_map((a[0],0,a[1]),(c[0]-a[0],0,c[1]-a[1])); T_=lambda U,Y,D,S=S: S(U,Y,np.asarray(D)+.8); T_.R=1e9; wall(b,'ashlar',T_,0,L,y0-4.,yt,[],du=1.4,dy=1.3); 
        S=flat_map((q[0],0,q[1]),(p[0]-q[0],0,p[1]-q[1])); wbox(b,'trim',S,L/2,yt-.1,.78,L,.26,.34,.05,tess=1.3); wbox(b,'paving',S,L/2,yt-.02,0,L,.12,1.6,0,tess=1.4); wbox(b,'ashlar',S,L/2,yt+.5,.64,L,1.0,.32,0,tess=1.3); wbox(b,'trim',S,L/2,yt+1.02,.66,L,.10,.44,.02,tess=1.3); merlons(b,S,0,L,yt+1.05,.66)
    tower(b,(-31.,0,-9.),2.9,3.,18.2,8.6,[(-1.9,9,.55,1.5,'round',G(1,.95)),(-1.2,13.5,.55,1.5,'round',G(1,.9)),(-2.9,13.5,.55,1.5,'round',G(1,.9))],seed=61,courses=(12.,),lights=G(1,.97)); tower(b,(-3.,0,-27.),3.2,3.,19.5,9.4,[(math.pi,9.5,.6,1.6,'round',G(4,.9)),(2.4,14.6,.6,1.6,'round',G(4,.93)),(-2.4,14.6,.6,1.6,'round',G(4,.93))],seed=62,courses=(13.,),vane=2.0,lights=G(4,.97)); tower(b,(30.,0,-20.),2.7,3.,17.6,8.2,[(2.6,10.,.55,1.5,'round',G(4,.9)),(2.2,14.,.55,1.4,'round',G(4,.93))],seed=63,courses=(12.5,),lights=G(4,.97))
def turrets(b):
    for x,z,sd in ((-21.,-22.,64),(15.,-26.,65)): tower(b,(x,0,z),1.75,3.,16.4,6.2,[(math.pi+(.5 if x<0 else -.4),12.4,.42,1.2,'round',G(1 if x<0 else 4,.92))],seed=sd,courses=(11.8,),lights=G(1 if x<0 else 4,.96),over=.26)
def ward(b):
    P2,T=cdt([np.array([(-15.,4.),(19.,4.),(21.,-1.),(21.,-9.5),(38.,-9.5),(41.,-12.),(41.,-20.),(30.,-20.),(15.,-26.),(-3.,-27.),(-21.,-22.),(-31.,-9.),(-29.,6.),(-15.,6.)])],[]); P=np.c_[P2[:,0],np.full(len(P2),8.3),P2[:,1]]; c=P[T[0]]; T=T if np.cross(c[1]-c[0],c[2]-c[0])[1]>0 else T[:,::-1]; b.add('paving',P,T,P2,tess=2.)
def steps(b,W,u,y,w):
    for i in range(2): wbox(b,'trim',W,u,y+.10-.0*i-.1*i,.34+.36*i,w+.3*i,.20-.0*i,.70,.03,tess=1.3)
def arm(b,p,L,s=1.):
    """wall bracket: plate, arm and scroll, reaching out along +x; the lantern hangs from its end"""
    p=np.asarray(p,float); P,F,_=box(p+[.03,-.25,0],(.06,.95,.20),.015); b.add('iron',P,F,crease=30); bar(b,'iron',p+[.02,0,0],p+[L+.06,0,0],.035,7); P,F,U=sweep([p+[.04,-.62,0],p+[L*.35,-.50,0],p+[L*.70,-.22,0],p+[L*.86,-.02,0]],ring(.028,6)); b.add('iron',P,F,U,crease=60); P,F,U=sweep([p+[L*.30+math.cos(a)*.13*(1-a/9),-.20+math.sin(a)*.13*(1-a/9),0] for a in np.linspace(0,7.5,20)],ring(.016,5)); b.add('iron',P,F,U,crease=60); bar(b,'iron',p+[L,.02,0],p+[L,-.13,0],.02,6)
def rampart(b,p,q,y0,yt,th=.9,door_=False):
    """a piece of wall between two buildings, coped, walked past at the foot"""
    p,q=np.array(p,float),np.array(q,float); L=np.linalg.norm(q-p)
    for a,c in ((p,q),(q,p)): S=flat_map((a[0],0,a[1]),(c[0]-a[0],0,c[1]-a[1])); T_=lambda U,Y,D,S=S: S(U,Y,np.asarray(D)+th/2); T_.R=1e9; wall(b,'ashlar',T_,0,L,y0,yt,[door(b,T_,L/2,8.3,1.3,2.3,t=th/2-.04,kind='gothic')] if door_ else [],du=1.1,dy=1.1)
    S=flat_map((p[0],0,p[1]),(q[0]-p[0],0,q[1]-p[1])); wbox(b,'trim',S,L/2,yt+.02,0,L,.18,th+.24,.05,tess=1.3); wbox(b,'trim',S,L/2,yt+.20,0,L,.20,th-.30,.06,tess=1.3)
def court(b,lt):
    """the ward is lived in: walls that close it, a well, a cart, barrels, wood, orange trees in tubs, two lamps"""
    rampart(b,(19.05,4.1),(21.05,-.9),1.5,13.2); tower(b,(20.75,0,1.7),1.55,1.,17.4,6.8,[(1.25,8.9,.5,1.4,'round',G(4,.5)),(1.25,13.4,.5,1.4,'round',G(4,.55)),(-1.9,13.4,.5,1.4,'round',G(4,.6))],seed=74,courses=(12.1,),lights=G(4,.7),over=.28)
    rampart(b,(38.0,-9.4),(40.6,-12.3),5.,11.4,door_=True)
    y=8.3; r=np.random.default_rng(77); c=np.array([5.5,y,-14.5])                                              # well: stone drum, two posts, windlass, bucket, slate roof
    P,F,U=lathe([(1.30,-.1),(1.30,.10),(1.12,.14),(1.12,.80),(1.22,.84),(1.22,1.0),(.84,1.0),(.84,-.05),(.0,-.05)],28,uref=1.1); b.add('trim',P+c,F,U,crease=28); 
    for s in (-1,1): P,F,_=box(c+[s*1.05,1.45,0],(.17,2.9,.17),.02); b.add('oak',P,F,crease=30); bar(b,'oak',c+[s*1.05,1.75,0],c+[s*.55,2.75,0],.05,6)
    bar(b,'oak',c+[-1.2,1.72,0],c+[1.25,1.72,0],.09,10); bar(b,'iron',c+[1.25,1.72,0],c+[1.28,1.38,.05],.025,6); bar(b,'iron',c+[1.28,1.38,.05],c+[1.48,1.38,.05],.025,6); bar(b,'rope',c+[.1,1.7,.08],c+[.1,1.22,.08],.018,5); P,F,U=lathe([(0,.0),(.15,.0),(.19,.32),(.17,.32),(.14,.05)],14); b.add('oak',P+c+[.1,.88,.08],F,U,crease=30); a=np.linspace(0,math.pi,9); P,F,U=sweep([c+[.1+math.cos(q)*.18,1.19+math.sin(q)*.10,.08] for q in a],ring(.012,5)); b.add('iron',P,F,U)
    for s in (-1,1): e=lambda x,z,h: c+[x,h,z]; roof_face(b,*((e(-1.5,s*1.15,2.55),e(1.5,s*1.15,2.55),e(1.5,0,3.75),e(-1.5,0,3.75)) if s>0 else (e(1.5,s*1.15,2.55),e(-1.5,s*1.15,2.55),e(-1.5,0,3.75),e(1.5,0,3.75))),L=.30,tile=.30,seed=95+s)
    for s in (-1,1): P=np.array([c+[s*1.32,2.62,-1.05],c+[s*1.32,2.62,1.05],c+[s*1.32,3.70,0]]); b.add('oak',np.vstack([P,P]),np.array([(0,1,2),(5,4,3)]),tint=(.8,.75,.7))
    q=Builder(); P,F,_=box((0,.78,0),(1.35,.08,2.5),.02); q.add('oak',P,F,crease=30)                             # hand cart with hay
    for s in (-1,1):
        for k in range(3): P,F,_=box((s*.68,.92+.17*k,0),(.05,.13,2.5),.01); q.add('oak',P,F,crease=30,tint=jit((.92,.86,.80),.1))
        P,F,_=box((0,1.06,s*1.24),(1.35,.48,.05),.01); q.add('oak',P,F,crease=30); bar(q,'oak',(s*.55,.74,1.2),(s*.42,.42,3.0),.045,7); w=[(s*.86,.58+math.sin(a)*.56,math.cos(a)*.56) for a in np.linspace(0,TAU,24,endpoint=False)]; P,F,U=sweep(w,rect(.09,.10,.015),closed=True); q.add('oak',P,F,U,crease=30); P,F,U=sweep([(x,(yy-.58)*1.09+.58,z*1.09) for x,yy,z in w],rect(.09,.03),closed=True); q.add('iron',P,F,U,crease=30); [bar(q,'oak',(s*.86,.58,0),(s*.86,.58+math.sin(a)*.54,math.cos(a)*.54),.03,5) for a in np.linspace(0,TAU,10,endpoint=False)]; bar(q,'iron',(s*.72,.58,0),(s*.98,.58,0),.07,8)
    P,F=icosphere(3); P=P*[.60,.42,1.12]+[0,1.12,0]; P[:,1]+=.05*np.sin(P[:,0]*17+P[:,2]*11); q.add('rope',P,F,tint=(1.,.92,.62),crease=60); b.merge(q,roty(.9),(13.5,y,-17.5))
    def barrel(p,s=1.,R=None): Q,F,U=lathe([(0,0),(.27,0),(.30,.06),(.36,.28),(.38,.45),(.36,.62),(.30,.84),(.27,.90),(.25,.90),(.25,.86),(0,.86)],18); k=Q@(R if R is not None else np.eye(3)).T*s; b.add('oak',k+p,F,U,crease=35,tint=jit((.95,.88,.80),.1)); [b.add('iron',(H_[0]@(R if R is not None else np.eye(3)).T)*s+p,H_[1],H_[2],crease=30) for yy,rr in ((.14,.335),(.30,.372),(.60,.372),(.76,.335)) for H_ in [lathe([(rr,yy-.03),(rr+.012,yy-.025),(rr+.012,yy+.025),(rr,yy+.03)],18)]]
    for x,z,s in ((-16.5,-20.6,1.05),(-15.6,-21.2,1.),(-16.9,-19.7,.9),(-14.7,-21.7,1.1)): barrel(np.array([x,y,z]),s)
    barrel(np.array([-13.4,y+.36,-20.9]),1.,rotz(math.pi/2)@roty(.3)); 
    for i in range(34): x=22.6+.27*(i%9)+.13*((i//9)%2); h=.14+.23*(i//9); P,F,U=lathe([(0,-.6),(.125,-.6),(.13,.6),(0,.6)],9); b.add('bark',P@rotx(math.pi/2).T+[x,y+h,-20.6+r.uniform(-.05,.05)],F,U,crease=40,tint=jit((1.,.9,.8),.15))          # stacked firewood
    for x,z in ((18.6,-9.2),(18.6,-1.6),(5.0,2.1),(10.6,2.1),(-3.0,-6.6),(33.5,-14.5)):
        P,F,U=lathe([(0,0),(.40,0),(.50,.62),(.54,.64),(.54,.74),(.44,.74),(.42,.60),(0,.60)],16); b.add('terracotta',P+[x,y,z],F,U,crease=30); bar(b,'bark',(x,y+.5,z),(x+.04,y+1.55,z),.05,7)
        for j in range(150): v=r.normal(size=3); v/=np.linalg.norm(v); p=np.array([x,y+2.05,z])+v*r.uniform(.42,.68); d=v+r.normal(size=3)*.6; P,F,U=sweep([p,p+norm(d)*.10,p+norm(d)*.19+[0,-.03,0]],np.array([(-.05,0),(0,-.012),(.05,0),(0,.012)]),scale=[.4,1.1,.1]); b.add('leaf',P,F,U,crease=60,tint=jit((.60,.86,.50),.2)*(.7+.3*(v[1]>-.2)))
        for j in range(12): v=r.normal(size=3); v/=np.linalg.norm(v); P,F=icosphere(1); b.add('petal',P*.055+np.array([x,y+2.05,z])+v*.66,F,tint=(1.,.62,.20),crease=80)
    for x,z in ((-4.5,-19.),(24.,-14.6)): lamppost(b,(x,y,z),2.7,G(4,.93),lt,1.25)
def build(b):
    lt=[]; hall(b,lt); vault(b,lt); gc=great(b,lt); chapel(b,lt); wing(b,lt); terrace(b,lt); gate(b,lt); bridge(b,lt); curtain_wall(b,lt); turrets(b); ward(b); court(b,lt)
    ring4=lambda a,y,g,k: [(a+q,yy,.62,1.75,'round',G(g,k+.04*i)) for i,(q,yy) in enumerate(((0,y),(.9,y+3.6),(-.8,y+3.6),(.1,y+7.2),(1.2,y+10.6),(-1.,y+10.6)))]
    tower(b,(-16.6,0,17.6),3.0,-2.6,28.,11.6,ring4(0,5.4,5,.08)+[(-.3,20.4,.62,1.75,'round',G(5,.34)),(.9,23.6,.62,1.75,'round',G(5,.38))],seed=71,courses=(8.12,19.),vane=2.0,lights=G(5,.5)); tower(b,(20.0,0,17.4),2.55,-2.6,25.2,10.4,ring4(.2,5.4,5,.12)+[(.3,20.2,.6,1.6,'round',G(5,.42))],seed=72,courses=(8.12,18.95),vane=2.0,lights=G(5,.55))
    tower(b,(-35.,0,11.5),4.1,-3.,16.6,11.2,[(a,y,.75,1.9,'round',G(1,k)) for a,y,k in ((-.2,4.6,.3),(-1.4,4.6,.35),(.5,9.8,.5),(-.7,9.8,.55),(-1.9,9.8,.6),(-2.9,9.8,.65))],seed=73,courses=(8.6,),vane=2.0,lights=G(1,.9))
    return dict(lights=lt,great=gc.tolist())
