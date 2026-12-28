"""Light transport for the still world, one value set per vertex (embree gather, two bounces).
bk0 = direction of the open sky (xyz) + how much of it is open (a) ; bk1 = first+second bounce of the full sunrise (r), lamp and window light (g), moment at which that light comes on (b), share of the sun disc (a)"""
import sys, pickle, json, time, math, numpy as np, multiprocessing as mp, os
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
HERE=os.path.dirname(os.path.abspath(__file__)); LT=json.load(open(HERE+'/../src/light.json')); SUN=np.array(LT['sun']); SUN/=np.linalg.norm(SUN)
ALB=dict(ashlar=.55,trim=.62,slate=.16,oak=.18,lead=.20,gold=.5,brass=.45,iron=.06,room=.6,curtain=.25,paving=.46,marble=.55,plaster=.62,terracotta=.3,leaf=.16,petal=.6,bronze=.3,rock=.30,bark=.16,birch=.55,needle=.08,reed=.2,pad=.18,lotus=.7,swan=.8,hull=.3,plank=.26,rope=.35,wax=.7,flame=.0)
SKIP={'glass','lampglass','wglass','stained','flame'}; LEAFY={'leaf','needle','petal','reed','lotus','pad'}
def hemi(n,N,rng):
    m=len(n); u1=(np.arange(N)[None]+rng.random((m,N)))/N; u2=(np.arange(N)[None]*.6180339887+rng.random((m,1)))%1; r=np.sqrt(u1); ph=2*math.pi*u2; l=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(np.maximum(0,1-u1))],-1); a=np.where(np.abs(n[:,:1])>.8,np.array([[0,1.,0]]),np.array([[1.,0,0]])); t=np.cross(a,n); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; b=np.cross(n,t); return l[...,:1]*t[:,None]+l[...,1:2]*b[:,None]+l[...,2:]*n[:,None]
G={}
def occl(o,d,far): return G['s'].run(o.astype(np.float32),d.astype(np.float32),dists=far.astype(np.float32),query='OCCLUDED')<0
def job(a):
    i0,i1,NR=a; rng=np.random.default_rng(i0+7); n=G['N'][i0:i1]; o=G['P'][i0:i1]+n*.012; m=len(n); d=hemi(n,NR,rng); D=d.reshape(-1,3); O=np.repeat(o,NR,0); r=G['s'].run(O.astype(np.float32),D.astype(np.float32),query='INTERSECT',output=True); t=r['primID']; tf=np.where(t>=0,r['tfar'],1e9)
    wat=np.where((D[:,1]<-1e-3)&(O[:,1]>0),-O[:,1]/np.minimum(D[:,1],-1e-3),1e9); water=wat<tf; hit=(t>=0)&~water; fn=G['FN'][np.maximum(t,0)]; back=hit&((fn*D).sum(1)>.02)&~G['leafy'][np.maximum(t,0)]&(tf<1.2); w=(~back).reshape(m,NR); wn=np.maximum(w.sum(1),1)
    # the lake hands back a third of the sky: rays that reach it count as partly open
    op=np.where(~hit&~water,1.,np.where(water,.42,0.)); op=np.where(hit,.55*np.clip((tf-9)/40,0,1),op); op=(op.reshape(m,NR)*w); ao=op.sum(1)/wn; bn=(op[...,None]*np.where(D[:,1:2]<0,D*[1,-1,1],D).reshape(m,NR,3)).sum(1); L=np.linalg.norm(bn,axis=1); bn=np.where(L[:,None]>1e-3,bn/np.maximum(L,1e-3)[:,None],n)
    E1=np.where(hit&~back,G['E0'][np.maximum(t,0)],0.).reshape(m,NR).sum(1)/wn; ns=6; sd=SUN+rng.normal(0,.016,(m,ns,3)); sd/=np.linalg.norm(sd,axis=-1,keepdims=True); sv=occl(np.repeat(o,ns,0),sd.reshape(-1,3),np.full(m*ns,1e4)).reshape(m,ns).mean(1); sv=np.where((n@SUN)>0,sv,0)
    e=np.zeros(m); q=np.zeros(m)
    for (p,od,k) in G['L']:
        v=p-o; ds=np.linalg.norm(v,axis=1); c=(v*n).sum(1)/ds; ix=np.flatnonzero((c>0)&(ds<13.*math.sqrt(max(k,.5))))
        if len(ix): f=occl(o[ix],v[ix]/ds[ix,None],ds[ix]-.42)*c[ix]/np.maximum(ds[ix]**2,.12)*k; e[ix]+=f; q[ix]+=f*od
    # light thrown out of the windows onto sills, reveals, balconies and roofs
    rm=np.where(hit&~back,G['room'][np.maximum(t,0)],0.).reshape(m,NR); ro=np.where(hit,G['ord'][np.maximum(t,0)],0.).reshape(m,NR); ew=rm.sum(1)/wn*1.5; e2=e+ew; q=(q+(rm*ro).sum(1)/wn*1.5)/np.maximum(e2,1e-5); return bn,ao,E1,sv,e2,q,((t>=0)&(tf<.22)).reshape(m,NR).mean(1)
def main():
    W=sys.argv[1]; NR=int(sys.argv[2]) if len(sys.argv)>2 else 64; t0=time.time(); raw=pickle.load(open(f'{W}/raw.pkl','rb')); st=raw['static']; Ps=[];Ns=[];Fs=[];A=[];R=[];Od=[];Lf=[];S=[];o=0
    for m,x in st.items():
        if m in SKIP: continue
        n=len(x['P']); Ps.append(x['P']);Ns.append(x['N']/(np.linalg.norm(x['N'],axis=1,keepdims=True)+1e-12));Fs.append(x['F']+o); f=len(x['F']); A.append(np.full(f,ALB.get(m,.35))*np.clip(x['T'],0,1)[x['F']].mean((1,2))); R.append((np.clip(x['T'],0,2)[x['F']].mean((1,2)) if m=='room' else np.zeros(f))); Od.append(x['W'][x['F'][:,0]]); Lf.append(np.full(f,m in LEAFY)); S.append((m,o,n)); o+=n
    P,N,F=np.concatenate(Ps),np.concatenate(Ns),np.concatenate(Fs); C=P[F]; FN=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0]); FN/=np.linalg.norm(FN,axis=1,keepdims=True)+1e-12; s=rs.EmbreeScene(); TriangleMesh(s,C.astype(np.float32)); G.update(P=P,N=N,FN=FN,s=s,leafy=np.concatenate(Lf),room=np.concatenate(R),ord=np.concatenate(Od),L=[(np.array(l['p']),l['o'],l['k']) for l in raw['info']['lights']])
    c=C.mean(1)+FN*.02; k=np.clip(FN@SUN,0,1); lit=occl(c,np.broadcast_to(SUN,c.shape),np.full(len(c),1e4))*k; alb=np.concatenate(A); G['E0']=lit*alb; print('verts',len(P),'tris',len(F),'lights',len(G['L']),round(time.time()-t0,1),flush=True)
    J=[(i,min(i+5000,len(P)),NR) for i in range(0,len(P),5000)]
    with mp.get_context('fork').Pool(4) as p: Z=p.map(job,J,chunksize=2)
    bn,ao,E1,sv,e,q,near=[np.concatenate([z[i] for z in Z]) for i in range(7)]; print('gather',round(time.time()-t0,1),flush=True)
    G['E0']=np.clip(E1,0,1)[F].mean(1)*alb+lit*alb
    with mp.get_context('fork').Pool(4) as p: Z=p.map(job,[(a,b_,max(16,NR//3)) for a,b_,_ in J],chunksize=2)
    E2=np.concatenate([z[2] for z in Z]); out={}
    # a wall vertex that ends up inside a sill or a string course sees nothing and would drag a black wedge across the face: it takes the light of its open neighbours on the same plane
    from scipy.spatial import cKDTree; wall=np.zeros(len(P),bool)
    for m,o,n in S: wall[o:o+n]=m in ('ashlar','trim','plaster','paving','marble')
    bad=((near>.62)|(ao<.012))&wall; good=np.flatnonzero(~bad); T=cKDTree(P[good]); ib=np.flatnonzero(bad); dd,jj=T.query(P[ib],k=24,distance_upper_bound=2.2); ok=np.isfinite(dd); jj=np.where(ok,jj,0); g=good[jj]; w=ok*np.maximum(0,(N[g]*N[ib][:,None]).sum(-1)-.55)/(dd.clip(.05,9)**2); ws=w.sum(1); f=ws>1e-6; w=w[f]/ws[f,None]; g=g[f]; ib=ib[f]
    print('buried',int(bad.sum()),'filled',len(ib),flush=True); k=.66
    for a in (ao,E2,e,q,sv): a[ib]=(a[g]*w).sum(1)*(k if a is not q else 1)
    b=(bn[g]*w[...,None]).sum(1); bn[ib]=b/(np.linalg.norm(b,axis=1,keepdims=True)+1e-9)
    for m,o,n in S:
        a=slice(o,o+n); b0=np.zeros((n,4),np.uint8); b0[:,:3]=np.round(bn[a]*127.5+127.5); b0[:,3]=np.round(np.clip(ao[a],0,1)*255); b1=np.stack([np.sqrt(np.clip(E2[a],0,1)),np.sqrt(np.clip(e[a]/4.,0,1)),np.clip(q[a],0,1),sv[a]],1); out[m]=dict(bk0=b0,bk1=np.round(b1*255).astype(np.uint8))
    for m in st:
        if m in SKIP: n=len(st[m]['P']); out[m]=dict(bk0=np.tile(np.array([128,255,128,200],np.uint8),(n,1)),bk1=np.zeros((n,4),np.uint8)); out[m]['bk1'][:,2]=np.round(np.clip(st[m]['W'],0,1)*255); out[m]['bk1'][:,3]=255
    pickle.dump(out,open(f'{W}/bake.pkl','wb')); print('done',round(time.time()-t0,1))
if __name__=='__main__': main()
