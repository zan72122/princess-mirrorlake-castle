"""Quick ray-cast look at a Builder (sun + sky occlusion, flat material colours, back faces in magenta)."""
import numpy as np, cv2, math, sys, time
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
MAT=dict(ashlar=(.80,.72,.60),trim=(.86,.79,.68),slate=(.6,.9,.95),oak=(.40,.27,.17),lead=(.35,.38,.43),gold=(.95,.70,.25),brass=(.8,.6,.25),iron=(.12,.12,.14),wglass=(.25,.32,.42),stained=(.35,.2,.5),lampglass=(.9,.85,.7),room=(1.,.72,.35),curtain=(.7,.25,.3),flame=(1.,.8,.4),wax=(.95,.9,.8),paving=(.66,.60,.52),marble=(.85,.83,.80),plaster=(.88,.82,.72),terracotta=(.7,.38,.25),leaf=(.20,.38,.14),petal=(.95,.6,.65),bronze=(.55,.42,.22),foliage=(.30,.38,.15),rock=(.55,.50,.46),bark=(.32,.24,.18),birch=(.85,.80,.74),needle=(.10,.19,.13),reed=(.45,.44,.22),pad=(.20,.32,.14),lotus=(1.,.75,.78),swan=(.93,.92,.90),hull=(.35,.55,.62),plank=(.52,.46,.40),rope=(.62,.54,.40))
LEAF=np.zeros(1,bool)
TWO=('leaf','needle','petal','reed','lotus','pad','foliage')
def flat(b,skip=()):
    global LEAF
    C=[];K=[];M=[]
    for m,L in b.parts.items():
        if m in skip: continue
        for (c,u,t,w,cr,te) in L: C.append(c); K.append(np.clip(t.mean(1),0,1)*MAT.get(m,(.7,.3,.7))); M.append(np.full(len(c),m in TWO))
    LEAF=np.concatenate(M); return np.concatenate(C),np.concatenate(K)
def shoot(C,K,eye,at,fov,W=960,H=540,sun=(-.86,.158,.485),water=True,ao=6,ss=1):
    sc=rs.EmbreeScene(); TriangleMesh(sc,C.astype(np.float32)); return _shoot(sc,C,K,eye,at,fov,W,H,sun,water,ao)
def _shoot(sc,C,K,eye,at,fov,W,H,sun,water,ao):
    e=np.array(eye,float); f=np.array(at,float)-e; f/=np.linalg.norm(f); r=np.cross(f,(0,1,0)); r/=np.linalg.norm(r); u=np.cross(r,f); t=math.tan(math.radians(fov)/2); X,Y=np.meshgrid((np.arange(W)+.5)/W*2-1,1-(np.arange(H)+.5)/H*2); D=f+X[...,None]*r*t*W/H+Y[...,None]*u*t; D=(D/np.linalg.norm(D,axis=-1,keepdims=True)).reshape(-1,3).astype(np.float32); O=np.broadcast_to(e.astype(np.float32),D.shape).copy()
    N=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0]); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; sun=np.array(sun)/np.linalg.norm(sun); rng=np.random.default_rng(1)
    def trace(O,D,depth):
        q=sc.run(O,D,query='INTERSECT') if False else sc.run(O,D); col=np.array([.62,.66,.82])*(1-.4*np.clip(D[:,1:2],0,1))+np.array([.35,.18,.05])*np.exp(-np.clip(D[:,1:2],0,1)*6)*.9; 
        T=sc.run(O,D,query='DISTANCE'); hit=q>=0; tw=np.where(D[:,1]<-1e-4,-O[:,1]/np.minimum(D[:,1],-1e-4),1e9); w=water&(tw<np.where(hit,T,1e9))
        i=np.flatnonzero(hit&~w); P=O[i]+D[i]*T[i,None]; n=N[q[i]]; back=(n*D[i]).sum(1)>0; n=np.where(back[:,None],-n,n); P0=(P+n*.01).astype(np.float32); l=np.clip(n@sun,0,1); sh=sc.run(P0,np.broadcast_to(sun.astype(np.float32),P0.shape).copy(),query='OCCLUDED'); l=l*(sh<0); o=np.zeros(len(P))
        for k in range(ao): d=n+rng.normal(size=n.shape)*.7; d/=np.linalg.norm(d,axis=1,keepdims=True); o+=(sc.run(P0,d.astype(np.float32),query='OCCLUDED')<0)*(.5+.5*d[:,1])
        o=o/max(ao,1) if ao else .7; c=K[q[i]]*(l[:,None]*np.array([2.2,1.45,.85])+o[:,None]*np.array([.62,.70,1.0])*.95+.05); c[back&~LEAF[q[i]]]=(1,0,1); col[i]=c
        i=np.flatnonzero(w)
        if len(i) and depth: d=D[i]*[1,-1,1]; p=O[i]+D[i]*tw[i,None]; fr=.04+.96*(1-np.abs(d[:,1:2]))**5; col[i]=trace((p+[0,.001,0]).astype(np.float32),d.astype(np.float32),0)*(.25+.75*fr)+np.array([.05,.10,.13])*(1-fr)
        elif len(i): col[i]=(.1,.15,.2)
        return col
    c=trace(O,D,1).reshape(H,W,3); return (np.clip(c/(1+c*.35),0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1]
if __name__=='__main__':
    import castle; t=time.time(); b=castle.Builder(); castle.build(b); C,K=flat(b); print('tris',len(C),round(time.time()-t,1)); print({m:sum(len(l[0]) for l in L) for m,L in b.parts.items()}); sc=rs.EmbreeScene(); TriangleMesh(sc,C.astype(np.float32)); out=sys.argv[1]
    V=dict(front=((4,14,120),(4,24,0),42),quarter=((-75,16,95),(2,24,0),42),back=((60,40,-110),(0,22,0),42),side=((130,12,30),(20,20,-5),42),high=((-60,95,90),(2,12,0),42),low=((10,2.2,72),(-3,24,0),52),inside=((-11.5,4.3,10.5),(8,4.6,22),58),bridge=((130,8,60),(100,6,-16),50))
    for k in (sys.argv[2].split(',') if len(sys.argv)>2 else V): cv2.imwrite(f'{out}_{k}.png',_shoot(sc,C,K,*V[k],1280,720,(-.86,.158,.485),True,5)); 
    print(round(time.time()-t,1))
