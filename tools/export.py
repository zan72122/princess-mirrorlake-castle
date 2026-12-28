"""raw.pkl + baked light + land -> quantised binary; layout in world.raw.json, packed by pack.mjs"""
import sys, json, pickle, numpy as np, os, math
def quant(x,bake=None,hiN=False):
    P=x['P']; lo,s=P.min(0),float(max((P.max(0)-P.min(0)).max(),1e-6)); n=len(P); A={}; q=np.zeros((n,4),np.uint16); q[:,:3]=np.round((P-lo)/s*65535); q[:,3]=np.round(np.clip(x['W'],0,1)*65535); A['pos']=q; N=x['N']/(np.linalg.norm(x['N'],axis=1,keepdims=True)+1e-12)
    m=np.zeros((n,4),np.int16 if hiN else np.int8); m[:,:3]=np.round(N*(32767 if hiN else 127)); A['nrm']=m; U=x['U']; ul=U.min(0); us=float(max((U.max(0)-ul).max(),1e-6)); A['uv']=np.round((U-ul)/us*65535).astype(np.uint16); t=np.zeros((n,4),np.uint8); t[:,:3]=np.round(np.clip(x['T'],0,1)*255); t[:,3]=np.round(np.clip(x['ao'],0,1)*255) if 'ao' in x else 255; A['col']=t
    for k in (bake or {}): A[k]=bake[k]
    return A,dict(o=lo.tolist(),s=s,uo=ul.tolist(),us=us)
def split(x,bk):
    """castle | bridge | everything out on the lake and at the pier: finer grids and something to cull"""
    F=x['F']; c=x['P'][F].mean(1); r=np.where(c[:,2]>90,2,np.where(c[:,0]>50,1,0)); ids=np.unique(r)
    for i in ids: f=F[r==i]; u,inv=np.unique(f,return_inverse=True); yield {**{k:x[k][u] for k in x if k!='F'},'F':inv.reshape(-1,3)},None if bk is None else {k:bk[k][u] for k in bk},'cbp'[i]
def write(groups,path):
    blob=bytearray(); man=[]
    for g,name,A,F,info in groups:
        e=dict(g=g,m=name,nv=len(next(iter(A.values()))),a={},**info)
        for k,arr in list(A.items())+[('idx',F.astype(np.uint32).reshape(-1))]:
            while len(blob)%8: blob.append(0)
            raw=arr.tobytes(); e['a'][k]=dict(off=len(blob),len=len(raw),t=str(arr.dtype),n=1 if arr.ndim==1 else arr.shape[1]); blob+=raw
        man.append(e)
    open(path+'.bin','wb').write(blob); return man
HI=('gold','skin','lampglass','wglass','stained','hair','eye','dress','sash','lash','gem','brass','swan','bronze')
def coarse(P):
    """land: keep 12 significant bits of the distance from the lake, so error shrinks with nearness and neighbours still meet"""
    r=np.maximum(np.hypot(P[:,0],P[:,2]),64); st=2.**(np.floor(np.log2(r))-12); return (np.round(P/st[:,None])*st[:,None]).astype(np.float32)
def water(W):
    import cv2, triangle as tr, terrain as T
    N=np.load(f'{W}/near.npy'); far=np.load(f'{W}/far.npy'); n=2048; x,z=T.coords(n); h=T.height(far,N,x,z); m=(cv2.erode(h.astype(np.float32),np.ones((3,3)))<.05).astype(np.uint8); k,lab=cv2.connectedComponents(m); m=(lab==lab[int(16000/24000*n),int(12000/24000*n)]).astype(np.uint8); cs,hi=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE); V=[];E=[];H=[]
    for c,hh in zip(cs,hi[0]):
        c=cv2.approxPolyDP(c,.7,True)[:,0].astype(float)
        if len(c)<3: continue
        o=len(V); V+=[(p[0]+.5,p[1]+.5) for p in c]; E+=[(o+i,o+(i+1)%len(c)) for i in range(len(c))]
        if hh[3]>=0: q=np.argwhere((m==0)&(cv2.drawContours(np.zeros_like(m),[c.astype(np.int32)],-1,1,-1)>0)); H+=[(q[len(q)//2][1]+.5,q[len(q)//2][0]+.5)] if len(q) else []
    d=dict(vertices=np.array(V),segments=np.array(E)); 
    if H: d['holes']=np.array(H)
    r=tr.triangulate(d,'pq20'); P=np.asarray(r['vertices'])/n*T.SIZE+[T.X0,T.Z0]; F=np.asarray(r['triangles']); c=P[F]; a=(c[:,1,0]-c[:,0,0])*(c[:,2,1]-c[:,0,1])-(c[:,1,1]-c[:,0,1])*(c[:,2,0]-c[:,0,0]); F[a>0]=F[a>0][:,::-1]; print('water',len(P),len(F),'holes',len(H)); return np.c_[P[:,0],0*P[:,0],P[:,1]].astype(np.float32),F
if __name__=='__main__':
    W,OUT=sys.argv[1:3]; raw=pickle.load(open(f'{W}/raw.pkl','rb')); bk=pickle.load(open(f'{W}/bake.pkl','rb')) if os.path.exists(f'{W}/bake.pkl') else {}; G=[]
    for m,x in raw['static'].items():
        for a,b,c in split(x,bk.get(m)): A,i=quant(a,b,m in HI); G.append(('static:'+c,m,A,a['F'],i))
    for k,v in raw['protos'].items():
        for m,x in v.items(): A,i=quant(x); G.append(('proto:'+k,m,A,x['F'],i))
    for i,(P,F,_) in enumerate(pickle.load(open(f'{W}/landmesh.pkl','rb'))): P=np.asarray(P); f=np.asarray(F); c=P[f[:4000]]; up=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])[:,1].mean(); G.append((f'land:{i}','land',dict(pos=coarse(P)),f if up>0 else f[:,::-1],{}))
    P,F=water(W); G.append(('water','water',dict(pos=P),F,{}))
    if os.path.exists(f'{W}/princess.pkl'):
        pr=pickle.load(open(f'{W}/princess.pkl','rb'))
        for g in ('body','arm'):
            for m,x in pr[g].items(): A,i=quant(x,None,m in HI); G.append(('princess:'+g,m,A,x['F'],i))
    meta=dict(raw['info']); 
    if os.path.exists(f'{W}/princess.pkl'): meta['princess']=dict(tip=pr['tip'],shoulder=pr['shoulder'])
    t=np.load(f'{W}/trees.npz'); r=np.random.default_rng(4); L=[]
    for k in 'ABC': a=t[k]; q=np.zeros((len(a),4),np.uint16); q[:,0]=np.round((a[:,0]+4500)/9000*65535); q[:,1]=np.round((a[:,2]+4500)/9000*65535); q[:,2]=np.round(np.clip(a[:,1],0,1500)/1500*65535); q[:,3]=r.integers(0,65536,len(a)); d=np.hypot(a[:,0],a[:,2]); L.append(q[np.argsort(d)])
    open(f'{OUT}/trees.bin','wb').write(b''.join(q.tobytes() for q in L)); meta['trees']=[len(q) for q in L]
    man=write(G,f'{OUT}/world'); meta['meshes']=man; json.dump(meta,open(f'{OUT}/world.raw.json','w'),separators=(',',':'),default=float); print('raw',os.path.getsize(f'{OUT}/world.bin')//1024,'KB',len(man),'meshes; land verts',sum(e['nv'] for e in man if e['g'].startswith('land')))
