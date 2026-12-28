"""Procedural mesh kernel: every part is real triangles built from profiles, sweeps and
constrained triangulation. Y is up, units are metres, triangles are CCW seen from outside."""
import numpy as np, numba as nb, math
import triangle as _tri

TAU = 2 * math.pi
def V(*a): return np.array(a, float)
def norm(v): 
    v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

# ------------------------------------------------------------------ transforms
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def xf(P, R=None, t=(0,0,0), s=1.0):
    P = np.asarray(P, float) * s
    if R is not None: P = P @ np.asarray(R).T
    return P + np.asarray(t, float)
def polar(ang, r, y=0.0):
    """ang measured from +Z (front) toward +X, radians"""
    return np.array([math.sin(ang) * r, y, math.cos(ang) * r])

# ------------------------------------------------------------------ builder
class Builder:
    def __init__(self): self.parts = {}
    def add(self, mat, P, F, UV=None, tint=(1,1,1), crease=38, uvscale=1.0, tess=None, w=0.0):
        """P (n,3), F (m,3|4) ; UV per vertex (n,2) | None=box projection in metres.
        tint: rgb or (n,3) ; w: free per-vertex scalar (n) or const"""
        P = np.asarray(P, float); F = np.asarray(F)
        if F.shape[0] == 0: return
        if F.shape[1] == 4: F = np.vstack([F[:, [0,1,2]], F[:, [0,2,3]]])
        C = P[F]
        area = np.linalg.norm(np.cross(C[:,1]-C[:,0], C[:,2]-C[:,0]), axis=1)
        keep = area > 1e-10; F = F[keep]; C = C[keep]
        if UV is None: U = boxuv(C)
        else: U = np.asarray(UV, float)[F]
        t = np.asarray(tint, float)
        T = np.broadcast_to(t, (len(F), 3, 3)).copy() if t.ndim == 1 else t[F]
        ww = np.asarray(w, float)
        W = np.full((len(F), 3), float(ww)) if ww.ndim == 0 else ww[F]
        self.parts.setdefault(mat, []).append((C, U * uvscale, T, W, crease, tess))
    def merge(self, other, R=None, t=(0,0,0), s=1.0, tint=None):
        for m, L in other.parts.items():
            for (C, U, T, W, cr, te) in L:
                C2 = xf(C.reshape(-1,3), R, t, s).reshape(-1,3,3)
                T2 = T if tint is None else T * np.asarray(tint)
                self.parts.setdefault(m, []).append((C2, U, T2, W, cr, te))
    def finalize(self, mat, default_tess=None):
        Vs, Ns, Us, Ts, Ws, Fs = [], [], [], [], [], []; off = 0
        groups = {}
        for (C,U,T,W,cr,te) in self.parts[mat]:
            groups.setdefault((cr, te if te is not None else default_tess), []).append((C,U,T,W))
        for (cr, te), L in groups.items():
            C = np.concatenate([l[0] for l in L]); U = np.concatenate([l[1] for l in L])
            T = np.concatenate([l[2] for l in L]); W = np.concatenate([l[3] for l in L])
            if te: C, U, T, W = tessellate(C, U, T, W, te)
            v, n, u, t, w, f = build_mesh(C, U, T, W, cr)
            Vs.append(v); Ns.append(n); Us.append(u); Ts.append(t); Ws.append(w); Fs.append(f + off); off += len(v)
        return dict(P=np.concatenate(Vs), N=np.concatenate(Ns), U=np.concatenate(Us), T=np.concatenate(Ts), W=np.concatenate(Ws), F=np.concatenate(Fs))

def boxuv(C):
    n = np.cross(C[:,1]-C[:,0], C[:,2]-C[:,0]); a = np.abs(n)
    U = np.zeros((len(C), 3, 2)); ax = a.argmax(1)
    up = a[:,1] > 0.9 * np.linalg.norm(n, axis=1)
    m = up; U[m] = C[m][:, :, [0,2]]
    m = ~up & (a[:,0] >= a[:,2]); U[m] = C[m][:, :, [2,1]]
    m = ~up & (a[:,0] < a[:,2]); U[m] = C[m][:, :, [0,1]]
    return U

def tessellate(C, U, T, W, L):
    """edge-driven split: an edge is halved iff it is longer than L, so shared edges always agree"""
    for _ in range(9):
        e = np.stack([np.linalg.norm(C[:,(i+1)%3]-C[:,i], axis=1) for i in range(3)], 1)
        s = e > L * 1.0001
        k = s.sum(1)
        if not k.any(): break
        A = np.concatenate([C, U, T, W[..., None]], 2)
        out = [A[k == 0]]
        m = k == 1
        if m.any():
            a = roll(A[m], s[m].argmax(1)); mid = (a[:,0]+a[:,1])/2
            out += [st(a[:,0], mid, a[:,2]), st(mid, a[:,1], a[:,2])]
        m = k == 2
        if m.any():
            a = roll(A[m], ((~s[m]).argmax(1) + 1) % 3)         # split edges are 0-1 and 1-2
            p, q = (a[:,0]+a[:,1])/2, (a[:,1]+a[:,2])/2
            out += [st(p, a[:,1], q), st(a[:,0], p, q), st(a[:,0], q, a[:,2])]
        m = k == 3
        if m.any():
            a = A[m]; p, q, r = (a[:,0]+a[:,1])/2, (a[:,1]+a[:,2])/2, (a[:,2]+a[:,0])/2
            out += [st(a[:,0], p, r), st(p, a[:,1], q), st(r, q, a[:,2]), st(p, q, r)]
        A = np.concatenate(out); C, U, T, W = A[...,:3], A[...,3:5], A[...,5:8], A[...,8]
    return C, U, T, W
def st(a,b,c): return np.stack([a,b,c],1)
def roll(A, k):
    i = (np.arange(3)[None] + k[:,None]) % 3
    return A[np.arange(len(A))[:,None], i]

@nb.njit(cache=True)
def _corner_normals(vid_order, starts, FN, area, cosang, out):
    for g in range(len(starts)-1):
        a, b = starts[g], starts[g+1]
        for i in range(a, b):
            ci = vid_order[i]; fi = ci // 3; nx=ny=nz=0.0
            for j in range(a, b):
                fj = vid_order[j] // 3
                d = FN[fi,0]*FN[fj,0]+FN[fi,1]*FN[fj,1]+FN[fi,2]*FN[fj,2]
                if d >= cosang:
                    w = area[vid_order[j]]; nx += FN[fj,0]*w; ny += FN[fj,1]*w; nz += FN[fj,2]*w
            l = math.sqrt(nx*nx+ny*ny+nz*nz) + 1e-20
            out[ci,0]=nx/l; out[ci,1]=ny/l; out[ci,2]=nz/l

def build_mesh(C, U, T, W, crease):
    nT = len(C); P = C.reshape(-1,3)
    fn = np.cross(C[:,1]-C[:,0], C[:,2]-C[:,0]); FN = norm(fn)
    ang = np.empty((nT,3))                                      # angle weights
    for i in range(3):
        a = norm(C[:,(i+1)%3]-C[:,i]); b = norm(C[:,(i+2)%3]-C[:,i]); ang[:,i] = np.arccos(np.clip((a*b).sum(1),-1,1))
    q = np.round(P * 5000).astype(np.int64)
    key = (q[:,0]*73856093) ^ (q[:,1]*19349663) ^ (q[:,2]*83492791)
    order = np.argsort(key, kind='stable'); ks = key[order]
    starts = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1], True])
    N = np.zeros((nT*3,3)); _corner_normals(order, starts, FN, ang.reshape(-1), math.cos(math.radians(crease)), N)
    full = np.concatenate([np.round(P*5000), np.round(N*200), np.round(U.reshape(-1,2)*2000), np.round(T.reshape(-1,3)*255), np.round(W.reshape(-1,1)*255)],1).astype(np.int64)
    r = np.random.RandomState(7).randint(1, 2**61, full.shape[1], dtype=np.int64)
    with np.errstate(over='ignore'): h = (full * r).sum(1)
    _, idx, inv = np.unique(h, return_index=True, return_inverse=True)
    return P[idx], N[idx], U.reshape(-1,2)[idx], T.reshape(-1,3)[idx], W.reshape(-1)[idx], inv.reshape(-1,3)

# ------------------------------------------------------------------ primitives (return P,F,UV)
def lathe(prof, seg, a0=0.0, a1=TAU, uref=None, cum=False, wob=None):
    """prof [(r,y)...] listed bottom->top on the outside; returns outward CCW faces"""
    pr = np.asarray(prof, float); m = len(pr); full = abs(a1-a0-TAU) < 1e-6
    A = np.linspace(a0, a1, seg+1)
    R = pr[:,0][:,None] * np.ones(seg+1); Y = pr[:,1][:,None] * np.ones(seg+1)
    if wob is not None: R, Y = wob(A, R, Y)
    P = np.stack([np.sin(A)[None]*R, Y, np.cos(A)[None]*R], -1).reshape(-1,3)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))] if cum else pr[:,1]
    ur = uref if uref is not None else max(pr[:,0].max(), 1e-3)
    UV = np.stack(np.broadcast_arrays((A*ur)[None], d[:,None]), -1).reshape(-1,2)
    i, j = np.meshgrid(np.arange(m-1), np.arange(seg), indexing='ij'); w = seg+1
    a = i*w+j; F = np.stack([a, a+1, a+1+w, a+w], -1).reshape(-1,4)
    return P, F, UV

def grid_faces(m, n, close_n=False):
    i, j = np.meshgrid(np.arange(m-1), np.arange(n if close_n else n-1), indexing='ij')
    a = i*n+j; b = i*n+(j+1)%n
    return np.stack([a, b, b+n, a+n], -1).reshape(-1,4)

def frames(path, up=None, closed=False):
    p = np.asarray(path, float); n = len(p)
    if closed: t = norm(np.roll(p,-1,0)-np.roll(p,1,0))
    else:
        t = np.empty_like(p); t[1:-1] = p[2:]-p[:-2]; t[0]=p[1]-p[0]; t[-1]=p[-1]-p[-2]; t = norm(t)
    if up is not None:
        u = np.broadcast_to(np.asarray(up,float), p.shape)
        x = norm(np.cross(u, t)); y = norm(np.cross(t, x)); return t, x, y
    ref = np.array([0,1,0.]) if abs(t[0][1]) < 0.9 else np.array([1.,0,0])
    x = np.empty_like(p); x[0] = norm(np.cross(ref, t[0]))
    for i in range(1,n):
        v = x[i-1] - t[i]*np.dot(x[i-1], t[i]); x[i] = norm(v)
    if closed:                                                     # spread the holonomy so the seam closes
        v = x[-1]-t[0]*np.dot(x[-1],t[0]); v = norm(v); y0 = np.cross(t[0], x[0])
        a = math.atan2(np.dot(v,y0), np.dot(v,x[0]))
        for i in range(n):
            k = -a*i/n; y = np.cross(t[i], x[i]); x[i] = x[i]*math.cos(k)+y*math.sin(k)
    return t, x, np.cross(t, x)

def sweep(path, sec, up=None, scale=None, closed=False, caps=True, twist=None):
    """sec (k,2) CCW in the (x,y) frame plane; closed cross-section"""
    p = np.asarray(path, float); s = np.asarray(sec, float); n, k = len(p), len(s)
    t, x, y = frames(p, up, closed)
    sc = np.ones((n,2)) if scale is None else np.broadcast_to(np.asarray(scale,float).reshape(n,-1), (n,2))
    if twist is not None:
        c, si = np.cos(twist)[:,None], np.sin(twist)[:,None]; x, y = x*c+y*si, y*c-x*si
    P = p[:,None] + x[:,None]*(s[None,:,0,None]*sc[:,None,0,None]) + y[:,None]*(s[None,:,1,None]*sc[:,None,1,None])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([s,s[:1]]),axis=0),axis=1))]
    P2 = np.concatenate([P, P[:, :1]], 1); kk = k+1
    UV = np.stack(np.broadcast_arrays(per[None], L[:,None]), -1).reshape(-1,2)
    Pf = P2.reshape(-1,3); F = grid_faces(n, kk)
    if closed:
        a = (n-1)*kk+np.arange(k); b = np.arange(k); F = np.vstack([F, np.stack([a, a+1, b+1, b], -1)])
    elif caps:
        o = len(Pf); Pf = np.vstack([Pf, P[0], P[-1]])
        UV = np.vstack([UV, s, s]); ti = tri_simple(s)
        F = [np.vstack([F[:, [0,1,2]], F[:, [0,2,3]]]), ti[:, ::-1]+o, ti+o+k]; F = np.vstack(F)
    return Pf, F, UV

def tri_simple(s):
    s = np.asarray(s,float); area = 0.5*np.sum(s[:,0]*np.roll(s[:,1],-1)-np.roll(s[:,0],-1)*s[:,1])
    T = cdt([s], [])[1]
    return T

def ring(r, n, phase=0.0, ry=None):
    a = np.arange(n)*TAU/n+phase; return np.stack([np.cos(a)*r, np.sin(a)*(ry if ry is not None else r)], 1)
def rect(w, h, b=0.0, cx=0, cy=0):
    x, y = w/2, h/2
    if b <= 0: s = [(-x,-y),(x,-y),(x,y),(-x,y)]
    else: s = [(-x+b,-y),(x-b,-y),(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b)]
    return np.array(s)+[cx,cy]

def box(c, s, bevel=0.0, R=None):
    """chamfered box: 6 faces + 12 edge strips + 8 corners"""
    h = np.asarray(s,float)/2; b = min(bevel, h.min()*0.9); P=[]; F=[]
    if b <= 0:
        for ax in range(3):
            for sg in (-1,1):
                u,v = (ax+1)%3,(ax+2)%3; q=[]
                for (i,j) in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    p=np.zeros(3); p[ax]=sg*h[ax]; p[u]=i*h[u]; p[v]=j*h[v]; q.append(p)
                if sg<0: q=q[::-1]
                o=len(P); P+=q; F.append((o,o+1,o+2,o+3))
    else:
        idx={}
        for ax in range(3):
            for sg in (-1,1):
                u,v=(ax+1)%3,(ax+2)%3; ids=[]
                for (i,j) in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    p=np.zeros(3); p[ax]=sg*h[ax]; p[u]=i*(h[u]-b); p[v]=j*(h[v]-b)
                    sgn=[0,0,0]; sgn[ax]=sg; sgn[u]=i; sgn[v]=j; idx[(ax,tuple(sgn))]=len(P); ids.append(len(P)); P.append(p)
                F.append(tuple(ids if sg>0 else ids[::-1]))
        def face(q):
            pts=np.array([P[i] for i in q]); n=np.cross(pts[1]-pts[0],pts[2]-pts[0])
            if np.dot(n, pts.mean(0))<0: q=q[::-1]
            F.append(tuple(q) if len(q)==4 else (q[0],q[1],q[2],q[2]))
        for ax in range(3):                                         # edges parallel to ax
            u,v=(ax+1)%3,(ax+2)%3
            for i in (-1,1):
                for j in (-1,1):
                    a=[0,0,0]; a[u]=i; a[v]=j; a0=a.copy(); a0[ax]=-1; a1=a.copy(); a1[ax]=1
                    face([idx[(u,tuple(a0))],idx[(u,tuple(a1))],idx[(v,tuple(a1))],idx[(v,tuple(a0))]])
        for i in (-1,1):
            for j in (-1,1):
                for k in (-1,1): face([idx[(ax,(i,j,k))] for ax in range(3)])
    P = np.array(P)
    if R is not None: P = P @ np.asarray(R).T
    return P+np.asarray(c,float), np.array(F), None

def cdt(loops, steiner, holes=None):
    """loops: outer boundary + optional hole loops (all closed polylines). returns pts, tris inside outer minus holes"""
    vs=[]; ed=[]
    for L in loops: o=len(vs); n=len(L); vs+=[(float(p[0]),float(p[1])) for p in L]; ed+=[(o+i,o+(i+1)%n) for i in range(n)]
    vs+=[(float(p[0]),float(p[1])) for p in steiner]
    Q=np.array(vs); _,first,inv=np.unique(np.round(Q*1e5).astype(np.int64),axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); o=np.argsort(first); rk=np.empty(len(o),int); rk[o]=np.arange(len(o)); inv=rk[inv]; first=first[o]; E=inv[np.array(ed)]; E=np.unique(np.sort(E[E[:,0]!=E[:,1]],1),axis=0)
    r=_tri.triangulate(dict(vertices=Q[first],segments=E),'p'); P=np.asarray(r['vertices'],float); T=np.asarray(r['triangles'],int)
    c=P[T].mean(1); keep=inside(c, loops[0])
    for L in loops[1:]: keep &= ~inside(c, L)
    T=T[keep]
    a=P[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0])
    T[cr<0]=T[cr<0][:, ::-1]
    return P, T
def inside(q, L):
    L=np.asarray(L,float); x,y=q[:,0],q[:,1]; r=np.zeros(len(q),bool); n=len(L)
    for i in range(n):
        x1,y1=L[i]; x2,y2=L[(i+1)%n]
        if y1==y2: continue
        c=((y1>y)!=(y2>y)); xi=(x2-x1)*(y-y1)/(y2-y1)+x1; r^=c&(x<xi)
    return r

def extrude(loops, z0, z1, bevel=0.0, steiner=()):
    """prism of a polygon with holes, front face at z1; bevel chamfers the front edge"""
    P2,T=cdt(loops, steiner); n=len(P2); P=[]; F=[]
    def loops_off(L,b,outer):
        L=np.asarray(L,float); a=0.5*np.sum(L[:,0]*np.roll(L[:,1],-1)-np.roll(L[:,0],-1)*L[:,1])
        if (a<0)==outer: L=L[::-1]
        return L if b==0 else offset(L,-b)
    if bevel>0:
        inner=[loops_off(L,bevel,i==0) for i,L in enumerate(loops)]; P2,T=cdt(inner,steiner); n=len(P2)
    P.append(np.c_[P2,np.full(n,z1)]); F.append(T); o=n
    back,Tb=cdt(loops,()); P.append(np.c_[back,np.full(len(back),z0)]); F.append(Tb[:,::-1]+o); o+=len(back)
    for i,L in enumerate(loops):
        A=loops_off(L,0,i==0); k=len(A); rows=[np.c_[A,np.full(k,z0)], np.c_[A,np.full(k,z1-bevel)]]
        if bevel>0: rows.append(np.c_[loops_off(L,bevel,i==0),np.full(k,z1)])
        m=len(rows); P.append(np.vstack(rows)); f=grid_faces(m,k,True)+o
        F.append(np.vstack([f[:,[0,1,2]],f[:,[0,2,3]]])); o+=m*k
    return np.vstack(P), np.vstack(F), None

def offset(L, d):
    """parallel offset of a closed CCW loop; +d grows outward. mitre limited"""
    L=np.asarray(L,float); a=np.roll(L,1,0); b=np.roll(L,-1,0)
    t1=norm(L-a); t2=norm(b-L); n1=np.c_[t1[:,1],-t1[:,0]]; n2=np.c_[t2[:,1],-t2[:,0]]
    m=norm(n1+n2); c=np.clip((m*n1).sum(1),0.35,1); return L+m*(d/c)[:,None]

def arch_outline(w, h, kind='round', n=10, cx=0.0, y0=0.0):
    """CCW opening outline starting bottom-left; h is the total height"""
    x=w/2; pts=[(-x,0),(x,0)]
    if kind=='rect': pts+=[(x,h),(-x,h)]
    elif kind=='round':
        s=h-x; pts+=[(x*math.cos(a),s+x*math.sin(a)) for a in np.linspace(0,math.pi,n*2+1)]
    elif kind=='gothic':
        R=w*1.05; c=R-x; top=math.sqrt(max(R*R-c*c,0)); s=h-top; am=math.acos(c/R)
        rs=[(-c+R*math.cos(a),s+R*math.sin(a)) for a in np.linspace(0,am,n+1)]
        pts+=rs+[(-p[0],p[1]) for p in rs[-2::-1]]
    return np.array(pts)+[cx,y0]

# ------------------------------------------------------------------ wall mappings (u along wall, y up, d outward)
def flat_map(origin, udir, up=(0,1,0)):
    o=np.asarray(origin,float); u=norm(udir); y=np.asarray(up,float); n=np.cross(u,y)
    f=lambda U,Y,D: o+np.multiply.outer(U,u)+np.multiply.outer(Y,y)+np.multiply.outer(D,n); f.R=1e9; return f
def cyl_map(c, r, y0=0.0):
    c=np.asarray(c,float)
    def f(U,Y,D):
        U,Y,D=np.broadcast_arrays(np.asarray(U,float),Y,D); a=U/r; R=r+D
        return np.stack([c[0]+np.sin(a)*R, c[1]+y0+Y, c[2]+np.cos(a)*R],-1)
    f.R=r; return f

def wall(b, mat, W, u0, u1, y0, y1, holes=(), du=0.6, dy=0.8, tint=(1,1,1), d=0.0, tess=None, uvo=(0,0), outer=None):
    holes=[h for h in holes if h is not None]; nu=max(1,int(round((u1-u0)/du))); ny=max(1,int(round((y1-y0)/dy)))
    us=np.linspace(u0,u1,nu+1); ys=np.linspace(y0,y1,ny+1)
    if outer is None: outer=[(x,y0) for x in us[:-1]]+[(u1,y) for y in ys[:-1]]+[(x,y1) for x in us[:0:-1]]+[(u0,y) for y in ys[:0:-1]]
    g=np.array([(x,y) for x in us[1:-1] for y in ys[1:-1]]).reshape(-1,2)
    if len(g):
        k=inside(g,outer)
        for h in holes: k&=~inside(g,offset(h,0.12))
        g=g[k]
    P2,T=cdt([np.array(outer)]+[np.asarray(h) for h in holes], g)
    b.add(mat, W(P2[:,0],P2[:,1],np.full(len(P2),d)), T, P2+np.asarray(uvo), tint=tint, tess=tess)

def loop_sweep(b, mat, W, loop, sec, closed=True, **k):
    """moulding along an outline in wall space: sec = [(offset outward from outline, depth)...] ordered so faces look out"""
    L=np.asarray(loop,float); rows=[]
    for (o,d) in sec:
        Q=offset(L,o) if o else L; rows.append(W(Q[:,0],Q[:,1],np.full(len(Q),d)))
    n=len(L); m=len(rows); P=np.vstack(rows); F=grid_faces(m,n,closed)
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(np.asarray(sec,float),axis=0).T))]; per=np.r_[0,np.cumsum(np.hypot(*np.diff(L,axis=0).T))]
    b.add(mat,P,F,np.stack(np.broadcast_arrays(per[None],s[:,None]),-1).reshape(-1,2),**k)

def wbox(b, mat, W, u, y, d, su, sy, sd, bevel=0.0, nu=1, **k):
    """box given in wall space, bent with the wall"""
    P,F,_=box((0,0,0),(su,sy,sd),bevel); b.add(mat, W(P[:,0]+u,P[:,1]+y,P[:,2]+d), F, **k)

# ------------------------------------------------------------------ noise
def _hash(ix,iy,iz,seed):
    h=(ix*374761393+iy*668265263+iz*2147483647+seed*1274126177)&0xffffffff
    h=((h^(h>>13))*1274126177)&0xffffffff; return ((h^(h>>16))&0xffffffff)/4294967295.0
def vnoise(P, seed=0):
    P=np.asarray(P,float); i=np.floor(P).astype(np.int64); f=P-i; u=f*f*f*(f*(f*6-15)+10); r=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                w=(u[...,0] if dx else 1-u[...,0])*(u[...,1] if dy else 1-u[...,1])*(u[...,2] if dz else 1-u[...,2])
                r=r+w*_hash(i[...,0]+dx,i[...,1]+dy,i[...,2]+dz,seed)
    return r*2-1
def fbm(P, oct=4, seed=0, gain=0.5, lac=2.03):
    a=1.0; s=0; t=0; Q=np.asarray(P,float)
    for o in range(oct): s=s+a*vnoise(Q,seed+o*17); t+=a; a*=gain; Q=Q*lac+13.7
    return s/t
def ridged(P, oct=4, seed=0, gain=0.5):
    a=1.0; s=0; t=0; Q=np.asarray(P,float)
    for o in range(oct): s=s+a*(1-2*np.abs(vnoise(Q,seed+o*17))); t+=a; a*=gain; Q=Q*2.07+7.1
    return s/t
def worley(P, seed=0):
    """F1,F2 distances and a cell id"""
    P=np.asarray(P,float); i=np.floor(P).astype(np.int64); f=P-i; d1=np.full(P.shape[:-1],9.0); d2=d1.copy(); cid=np.zeros(P.shape[:-1])
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for dz in (-1,0,1):
                c=i+[dx,dy,dz]; q=np.stack([_hash(c[...,0],c[...,1],c[...,2],seed+k*31) for k in range(3)],-1)
                d=np.linalg.norm(q+[dx,dy,dz]-f,axis=-1); idv=_hash(c[...,0],c[...,1],c[...,2],seed+99)
                n1=d<d1; d2=np.where(n1,d1,np.minimum(d2,d)); cid=np.where(n1,idv,cid); d1=np.where(n1,d,d1)
    return d1,d2,cid

def icosphere(n=2):
    import trimesh; m=trimesh.creation.icosphere(subdivisions=n); return np.array(m.vertices), np.array(m.faces)
