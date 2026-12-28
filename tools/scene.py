"""Puts the whole near world together. b = static parts that get baked light; protos = things drawn many times."""
import sys
from props import *
W_=os.environ.get('MLW','/tmp/claude-0/s/947476370246/scratchpad/w') if (os:=__import__('os')) else ''
PATH=[(45.,574.),(33.,500.),(14.,424.),(-6.,346.),(-14.,268.),(-10.,190.),(-2.,114.)]        # seven lanterns lead across the lake to the water stair
def ground():
    import terrain as T; N=np.load(f'{W_}/near.npy'); return lambda x,z: float(T.samp(N,np.array([[x]],float),np.array([[z]],float),T.NEAR)[0,0])
def crag_top(v,F):
    import trimesh; m=trimesh.Trimesh(v,F,process=False); 
    def H(x,z): 
        p,_,_=m.ray.intersects_location([[x,30.,z]],[[0,-1.,0]]); return float(p[:,1].max()) if len(p) else -9.
    return H
def build(b,castle=True,seed=8):
    r=np.random.default_rng(seed); info=K.build(b); lt=info['lights']; v,F=crag(b); top=crag_top(v,F); H=ground()
    # rocks awash round the island
    sp=[]
    for i in range(400):
        a=r.random()*TAU; x=3+math.cos(a)*r.uniform(38,62); z=-3+math.sin(a)*r.uniform(30,48); d=max(pdist(np.array([[x]]),np.array([[z]]),WARD)[0,0],pdist(np.array([[x]]),np.array([[z]]),FRONT)[0,0])
        if -9<d<-3.5 and not (z>20 and -20<x<30) and not (x>46 and abs(z+16)<9): sp.append((x,z,r.uniform(.5,1.9)*(.6 if d<-7 else 1)))
        if len(sp)>=34: break
    boulders(b,lambda x,z:-.35,sp)
    # shrubs, flowers and small spruces rooted on the crag
    k=0; cn=[]
    for i in range(1500):
        x=r.uniform(-44,52); z=r.uniform(-36,30); y=top(x,z); d1=pdist(np.array([[x]]),np.array([[z]]),WARD)[0,0]; d2=pdist(np.array([[x]]),np.array([[z]]),FRONT)[0,0]
        if y<.9 or d1>-1.2 or d2>-1.0 or y>8.4 or pdist(np.array([[x]]),np.array([[z]]),YARD)[0,0]>-1.3: continue
        s=r.uniform(.45,1.05); q=shrub(s,i,hue=[(.50,.72,.42),(.62,.80,.44),(.46,.66,.50)][i%3],flower=[None,None,(1.,.86,.90),(1.,.96,.88),None][i%5]); b.merge(q,roty(r.random()*TAU),(x,y-s*.15,z)); k+=1
        if k%4==0: cn.append((x,y-.2,z,r.uniform(3.5,7.5)))
        if k>=92: break
    for (x,z,h) in ((24.5,4.5,8.5),(28.,2.8,10.5),(32.5,3.6,7.),(27.,8.6,5.5),(35.,6.,5.),(-24.,1.,8.),(-22.5,-3.,6.5),(3.,-15.,7.),(9.,-19.,9.),(-12.,-18.,8.)): cn.append((x,max(top(x,z),0)-.2 if z>-1 or x<-20 else 8.1,z,h))
    # the turf below the postern of the chapel yard is kept clear of bushes: people go down to the water there
    way=np.array([(40.2,-10.1),(41.4,-8.6),(43.4,-6.6),(44.6,-4.2),(45.6,-1.6),(47.4,.8),(49.4,2.4)]);
    from scipy.spatial import cKDTree
    st=np.vstack([p[0].reshape(-1,3) for n_ in ('ashlar','trim') for p in b.parts[n_]]+[p[0].mean(1) for n_ in ('ashlar','trim') for p in b.parts[n_]]); kd=cKDTree(st)
    def clear(x,y,z,h): return min(kd.query([[x,y+h*f,z] for f in (.1,.3,.5,.7)])[0])>min(2.3,1.2+h*.12) and not (abs(z+16)<5.5 and x>36)          # room for the boughs, and never in the road
    cn=[c for c in cn if clear(*c) and np.hypot(way[:,0]-c[0],way[:,1]-c[2]).min()>2.6]
    for i,(x,y,z,h) in enumerate(cn[:26]): b.merge(conifer(h,200+i,tiers=13,near=1),roty(r.random()*TAU),(x,y,z))
    pier(b,lt,H)
    lan=[]
    for i,(x,z) in enumerate(PATH): lotus(b,(x,.10,z),(i+.02)/7.,1.7); lan.append((x,z)); lt.append(dict(p=[x,.10+.38*1.7,z],o=(i+.02)/7.,k=2.6,lotus=i))
    # water garden: by the pier, round the headland and below the terrace
    beds=[(28.,612.,34,11.),(62.,606.,30,10.),(12.,640.,26,9.),(78.,622.,18,8.),(-24.,31.,24,6.),(33.,25.,22,6.),(-46.,20.,16,6.)]
    for (cx,cz,n,R) in beds:
        P=[]
        for i in range(n*6):
            a=r.random()*TAU; q=R*math.sqrt(r.random()); x=cx+math.cos(a)*q*1.35; z=cz+math.sin(a)*q; s=r.uniform(.28,.62)
            if H(x,z)>-.25 and cz>300: continue
            if all(math.hypot(x-u,z-w)>s+t+.05 for u,w,t in P): P.append((x,z,s)); lilypad(b,(x,0,z),s,r,flower=len(P)%5==0)
            if len(P)>=n: break
    for i in range(900):
        x=r.uniform(-30,125); z=r.uniform(592,700); h=H(x,z)
        if -.75<h<-.05 and abs(x-45)>4.5: reeds(b,(x,h,z),int(r.uniform(12,30)),r.uniform(.8,2.),r)
        if len(b.parts.get('reed',[]))>2300: break
    boulders(b,H,[(x,z,s) for x,z,s in ((30,636,.9),(33,633,.6),(55,634,1.1),(58.5,637,.7),(24,648,.8),(70,640,1.3),(73,643,.7),(19,659,1.),(90,652,1.2),(178,-20,1.8),(183,-14,1.4),(176,-42,1.7),(181,-46,1.2),(171,-24,1.),(173,-37,.9))],9)
    for i,(x,z,a,s,p) in enumerate(((31.,584.,2.7,1.,0),(27.8,581.5,2.5,.95,1),(-22.,52.,1.2,1.,0),(-24.,55.,1.6,.95,1),(56.,470.,-2.0,1.,0))): swan(b,(x,0.,z),a,s*1.15,p)
    info.update(lanterns=lan,path=PATH); return info
TESS=dict(ashlar=2.2,trim=2.2,paving=1.6,plaster=1.2,marble=1.2)
def finish(b): return {m:b.finalize(m,TESS.get(m)) for m in b.parts}
def protos():
    o={}
    for i in range(2): o[f'near{i}']=conifer(14.,41+i,near=2 if i==0 else 1); o[f'birch{i}']=broadleaf(11.,51+i)
    for l in range(3):
        for i in range([3,3,2][l]): o[f's{l}{i}']=spruce(14.,60+i+l*10,l)
        for i in range([2,2,1][l]): o[f'c{l}{i}']=crown(12.,80+i+l*10,l)
    for i in range(2): o[f'bush2{i}']=bush(120+i,2); o[f'stone2{i}']=stone(160+i,2)
    for l in range(2):
        for i in range(2): o[f'bush{l}{i}']=bush(120+i,l); o[f'tuft{l}{i}']=tuft(140+i,l); o[f'stone{l}{i}']=stone(160+i,l)
    return {k:finish(v) for k,v in o.items()}
if __name__=='__main__' and len(sys.argv)>2 and sys.argv[1]=='raw':
    import pickle,time; t=time.time(); b=Builder(); info=build(b); raw=dict(static=finish(b),protos=protos(),info=info); pickle.dump(raw,open(sys.argv[2]+'/raw.pkl','wb')); print('verts',sum(len(x['P']) for x in raw['static'].values()),'tris',sum(len(x['F']) for x in raw['static'].values()),round(time.time()-t,1)); print({k:sum(len(x['F']) for x in v.values()) for k,v in raw['protos'].items()})
elif __name__=='__main__':
    import look,sys,time; t=time.time(); b=Builder(); build(b); C,Kc=look.flat(b); print('tris',len(C),round(time.time()-t,1)); print({m:sum(len(l[0]) for l in L) for m,L in b.parts.items()}); sc=look.rs.EmbreeScene(); look.TriangleMesh(sc,C.astype(np.float32)); out=sys.argv[1]
    V=dict(front=((4,14,120),(4,24,0),42),quarter=((-75,16,95),(2,24,0),42),back=((60,40,-110),(0,22,0),42),side=((130,12,30),(20,20,-5),42),high=((-60,95,90),(2,12,0),42),low=((10,2.2,72),(-3,24,0),52),inside=((-11.5,4.3,10.5),(8,4.6,22),58),bridge=((130,8,60),(100,6,-16),50),pier=((27,15,668),(20,6,560),46),stage=((36,3,600),(47,1.6,583),50),swan=((27,1.4,588),(30,.6,583),40),lotus=((42,2.2,579),(45,.4,574),40))
    for k in (sys.argv[2].split(',') if len(sys.argv)>2 else V): cv2.imwrite(f'{out}_{k}.png',look._shoot(sc,C,Kc,*V[k],1280,720,(-.86,.158,.485),True,5)); 
    print(round(time.time()-t,1))
