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
def apron(P,F):
    """the eight wedges of land were thinned one by one, so their edges do not quite meet: a narrow flap hangs from each side edge and closes the crack"""
    e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); u=u[c==1]; a=np.arctan2(P[:,2],P[:,0])/(math.tau/8); d=np.abs(a-np.round(a))*(math.tau/8); u=u[(d[u]<.004).all(1)]; v,iv=np.unique(u,return_inverse=True); iv=iv.reshape(-1,2); r=np.hypot(P[v,0],P[v,2]); Q=P[v]-np.c_[0*r,.004*r+1.5,0*r]; n=len(P); q=np.c_[u[:,0],u[:,1],n+iv[:,1],n+iv[:,0]]; f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); return np.vstack([P,Q]),np.vstack([F,f,f[:,::-1]])
def water(W):
    """a flat sheet of 60 m squares wherever the lake is; it slides under the shore, which hides it"""
    import cv2, terrain as T
    N=np.load(f'{W}/near.npy'); far=np.load(f'{W}/far.npy'); n=2048; x,z=T.coords(n); h=T.height(far,N,x,z); m=(cv2.erode(h.astype(np.float32),np.ones((3,3)))<.05).astype(np.uint8); k,lab=cv2.connectedComponents(m); m=(lab==lab[int(16000/24000*n),int(12000/24000*n)]).astype(np.uint8); m=cv2.dilate(m,np.ones((3,3)))
    c=5; g=n//c; q=m[:g*c,:g*c].reshape(g,c,g,c).max((1,3))>0; s=T.SIZE/n*c; V={}; F=[]; vid=lambda i,j: V.setdefault((i,j),len(V))
    for j in range(g):
        for i in range(g):
            if q[j,i]: a,b_,d,e=vid(i,j),vid(i+1,j),vid(i+1,j+1),vid(i,j+1); F+=[(a,e,d),(a,d,b_)]
    P=np.array([(T.X0+i*s,0,T.Z0+j*s) for i,j in V],np.float32); print('water',len(P),len(F)); return P,np.array(F)
if __name__=='__main__':
    W,OUT=sys.argv[1:3]; raw=pickle.load(open(f'{W}/raw.pkl','rb')); bk=pickle.load(open(f'{W}/bake.pkl','rb')) if os.path.exists(f'{W}/bake.pkl') else {}; G=[]
    for m,x in raw['static'].items():
        for a,b,c in split(x,bk.get(m)): A,i=quant(a,b,m in HI); G.append(('static:'+c,m,A,a['F'],i))
    for k,v in raw['protos'].items():
        for m,x in v.items(): A,i=quant(x); G.append(('proto:'+k,m,A,x['F'],i))
    for i,(P,F,_) in enumerate(pickle.load(open(f'{W}/landmesh.pkl','rb'))): P=np.asarray(P); f=np.asarray(F); c=P[f[:4000]]; up=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0])[:,1].mean(); f=f if up>0 else f[:,::-1]; P,f=apron(P,f); G.append((f'land:{i}','land',dict(pos=coarse(P)),f,{}))
    P,F=water(W); G.append(('water','water',dict(pos=P),F,{}))
    if os.path.exists(f'{W}/princess.pkl'):
        pr=pickle.load(open(f'{W}/princess.pkl','rb'))
        for g in ('body','arm'):
            for m,x in pr[g].items(): A,i=quant(x,None,m in HI); G.append(('princess:'+g,m,A,x['F'],i))
    meta=dict(raw['info']); 
    if os.path.exists(f'{W}/princess.pkl'): meta['princess']=dict(tip=pr['tip'],shoulder=pr['shoulder'])
    t=np.load(f'{W}/trees.npz'); r=np.random.default_rng(4); L=[]
    for k in 'ABCD': a=t[k]; q=np.zeros((len(a),4),np.uint16); q[:,0]=np.round((a[:,0]+4500)/9000*65535); q[:,1]=np.round((a[:,2]+4500)/9000*65535); q[:,2]=np.round(np.clip(a[:,1],0,1500)/1500*65535); q[:,3]=r.integers(0,65536,len(a)) if a.shape[1]<4 else np.round(a[:,3]*65535); d=np.hypot(a[:,0],a[:,2]); L.append(q[np.argsort(d)])
    open(f'{OUT}/trees.bin','wb').write(b''.join(q.tobytes() for q in L)); meta['trees']=[len(q) for q in L]
    N=np.load(f'{W}/near.npy'); g=np.clip(N.reshape(384,8,384,8).max((1,3)),0,650); open(f'{OUT}/ground.bin','wb').write(np.round(g*100).astype(np.uint16).tobytes())          # coarse ground height, keeps the camera out of the hills
    man=write(G,f'{OUT}/world'); meta['meshes']=man; json.dump(meta,open(f'{OUT}/world.raw.json','w'),separators=(',',':'),default=float); print('raw',os.path.getsize(f'{OUT}/world.bin')//1024,'KB',len(man),'meshes; land verts',sum(e['nv'] for e in man if e['g'].startswith('land')))
