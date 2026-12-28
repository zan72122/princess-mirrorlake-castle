"""Gown cloth, 2048^2: silk dyed from lake teal to first light, silver-gilt thread drawn in metres on the real cloth.
rows: 0-.42 underskirt, .445-.855 one lily petal (waist to tip), .88-.99 bodice (top edge at .88)"""
import numpy as np, sys, math
from PIL import Image
OUT=sys.argv[1]; N=2048; TAU=math.tau; rng=np.random.default_rng(5)
def okl(L,C,h): a=C*math.cos(math.radians(h)); b=C*math.sin(math.radians(h)); l=(L+.3963377774*a+.2158037573*b)**3; m=(L-.1055613458*a-.0638541728*b)**3; s=(L-.0894841775*a-1.2914855480*b)**3; return np.clip(np.array([4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s]),0,1)
sm=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
v,u=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N,indexing='ij')
def ramp(t,ks): K=np.array([okl(*k[1:]) for k in ks]); return np.stack([np.interp(t,[k[0] for k in ks],K[:,i]) for i in range(3)],-1)
t1=np.clip(v/.42,0,1); t2=np.clip((v-.445)/.41,0,1); t3=np.clip((v-.88)/.11,0,1); e2=np.abs(u-.5)*2                       # e2: 0 on the midrib, 1 at the petal's edge
under=ramp(t1,[(0,.84,.055,310),(.35,.84,.055,295),(.66,.80,.060,262),(.88,.70,.080,228),(1,.58,.085,212)])
over=ramp(np.clip(t2+.10*(e2-.5),0,1),[(0,.46,.085,222),(.22,.56,.090,248),(.45,.68,.085,290),(.68,.80,.090,350),(.88,.89,.065,45),(1,.93,.060,75)])
bod=ramp(t3,[(0,.50,.085,205),(.6,.40,.080,215),(1,.36,.075,225)])
C=np.where((v<.43)[...,None],under,np.where((v<.87)[...,None],over,bod))
H=np.zeros((N,N)); G=np.zeros((N,N)); S=np.zeros((N,N))                                       # height (m), gold cover, sequin
def circ(vv):
    if vv<.43: t=vv/.42; return TAU*np.interp(t,[0,.05,.13,.26,.45,.70,.90,1.],[.103,.146,.192,.246,.315,.396,.462,.500])
    if vv<.87: return .36
    return TAU*.118
def rowm(vv): return 1.01/.42 if vv<.43 else .78/.41 if vv<.87 else .215/.11                    # metres per unit v
def win(cu,cv,r):
    cu%=1; ru=r/circ(cv); rv=r/rowm(cv); i0=max(0,int((cv-rv)*N)); i1=min(N,int((cv+rv)*N)+2); j=np.arange(int((cu-ru)*N),int((cu+ru)*N)+2); jj=j%N; y=((np.arange(i0,i1)+.5)/N-cv)*rowm(cv); x=((j+.5)/N-cu)*circ(cv); return np.ix_(np.arange(i0,i1),jj),*np.meshgrid(x,y)
def put(ix,d,ang,w=.0011,relief=.0007):
    """satin stitch: threads run along ang, edge anti-aliased in metres"""
    a=np.clip(.5-d/.0012,0,1); h=relief*np.clip(-d/.0016,0,1)**.6*(.82+.18*np.sin(ang/.00042)); m=a>G[ix]; G[ix]=np.maximum(G[ix],a); H[ix]=np.where(m,np.maximum(H[ix],h),H[ix])
def star(cu,cv,R,n=5,rot=0,inner=.42):
    ix,x,y=win(cu,cv,R*1.1); a=np.arctan2(x,-y)+rot; r=np.hypot(x,y); s=TAU/n; b=np.abs((a+s/2)%s-s/2); p=np.array([math.sin(s/2)*inner*R,math.cos(s/2)*inner*R]); px=r*np.sin(b); py=r*np.cos(b); e=p-np.array([0,R]); nx,ny=-e[1],e[0]; l=math.hypot(nx,ny); d=((px)*nx+(py-R)*ny)/l; d=d if ((0)*nx+(0-R)*ny)<0 else -d; put(ix,d,px*.9+py*.45)
def petal(cu,cv,L,W,ang):
    ix,x,y=win(cu,cv,L*1.05); c,s=math.cos(ang),math.sin(ang); q=x*s-y*c; w=x*c+y*s; t=np.clip(q/L,0,1); hw=W*np.sin(np.pi*t**.8)**.8; d=np.where((q>0)&(q<L),np.abs(w)-hw,.01); put(ix,d,q*.7+np.abs(w))
def line(pts,w):
    pts=np.asarray(pts)
    for (u0,v0),(u1,v1) in zip(pts[:-1],pts[1:]):
        k=max(2,int(math.hypot((u1-u0)*circ(v0),(v1-v0)*rowm(v0))/.0016))
        for t in np.linspace(0,1,k,endpoint=False): ix,x,y=win(u0+(u1-u0)*t,v0+(v1-v0)*t,w*1.6+.0012); put(ix,np.hypot(x,y)-w,x+y,relief=.0006)
def dot(cu,cv,r): ix,x,y=win(cu,cv,r*1.4); d=np.hypot(x,y)-r; S[ix]=np.maximum(S[ix],np.clip(.5-d/.0010,0,1)); H[ix]=np.maximum(H[ix],.0011*np.sqrt(np.clip(1-(np.hypot(x,y)/r)**2,0,1)))
def flower(cu,cv,R,rot=0):
    for k in range(5): petal(cu,cv,R,R*.30,rot+k*TAU/5)
    dot(cu,cv,R*.16)
def garland(vb,n,amp,R,wl,leaf=True):
    U=np.linspace(0,1,n*24+1); V=vb+amp*np.sin(U*n*TAU/2); line(np.c_[U,V],wl)
    for k in range(n):
        uc=(k+.5)/n; sg=1 if k%2==0 else -1; flower(uc,vb+amp*sg*-.10,R*(1.0 if k%2==0 else .78),rng.uniform(0,1))
        for q in (.18,.33,.67,.82):
            uu=(k+q)/n; vv=vb+amp*math.sin(uu*n*TAU/2); 
            for s2 in (-1,1): petal(uu,vv,R*.62,R*.13,s2*(1.0+.5*q)+(math.pi if q>.5 else 0)*0+rng.uniform(-.2,.2))
# underskirt: rings spreading on water along the hem, lilies riding on them, pearls thinning upward
for vv,w_,am,n in ((.411,.0016,.0,1),(.403,.0010,.0022,40),(.392,.0010,.0030,40),(.378,.0009,.0036,40),(.360,.0008,.0040,40),(.338,.0007,.0044,40)): U=np.linspace(0,1,n*16+1); line(np.c_[U,vv+am*np.sin(U*n*TAU)],w_)
for k in range(20):
    uc=(k+.5)/20; R=.034 if k%2==0 else .024
    for q in range(7): petal(uc,.386,R*(1-.12*abs(q-3)),R*.17,math.pi+(q-3)*.42) if False else petal(uc,.390,R*(1-.10*abs(q-3)),R*.17,-math.pi/2*0+(q-3)*.42)
    for q in (-1,1): line([(uc+q*.004,.392),(uc+q*.020,.394)],.0010)
U=np.linspace(0,1,200); line(np.c_[U,np.full(200,.4165)],.0022)                                       # a cord along the hem
for k in range(320): vv=.330-.290*rng.random()**1.5; dot(rng.random(),vv,rng.uniform(.0010,.0023)*(.5+.5*vv/.33))
for k in range(90): vv=.325-.20*rng.random()**1.6; star(rng.random(),vv,rng.uniform(.005,.009),n=4,rot=0,inner=.24)
# one petal: midrib, veins that leave it and run toward the tip, pearls along the edge, a spray near the point
line([(.5,.450),(.5,.846)],.0013)
for i in range(13):
    v0=.468+.026*i; span=.40*(1-.035*i)
    for sg in (-1,1): line([(.5+sg*span*t**.8,v0+(.030+.055*t)*t**1.2) for t in np.linspace(.0,1,14)],.00065)
for sg in (-1,1):
    for t in np.linspace(0,1,64): dot(.5+sg*.445,.450+.40*t,.0017)
for sg in (-1,1):
    for j in range(5): petal(.5,.800-.018*j,.040*(1-.08*j),.0064,sg*(.42+.07*j)+math.pi*0)
flower(.5,.818,.021,0)
# bodice: star-flower spray on the front panel, small sprigs around
for side in (-1,1):
    P=[(.0+side*(.012+.050*t**1.3),.985-.085*t) for t in np.linspace(0,1,20)]; line(P,.0009)
    for i in range(3,19,3): petal(P[i][0]%1,P[i][1],.013,.0032,side*(.2)+.9); petal(P[i][0]%1,P[i][1],.013,.0032,side*(.2)-.9)
    flower(P[-1][0],P[-1][1],.013,.3)
flower(0,.925,.017,0); flower(0,.958,.011,.4)
for k in range(150): star(rng.uniform(.10,.90),rng.uniform(.888,.985),rng.uniform(.0025,.0045),rot=rng.uniform(0,1.2))
# cloth: moire dye variation, warp threads
import cv2
n1=cv2.GaussianBlur(rng.normal(size=(N//16,N//16)),(0,0),3); n1=cv2.resize(n1/n1.std(),(N,N),interpolation=cv2.INTER_CUBIC); C=C*(1+.030*n1)[...,None]; thread=rng.normal(size=(1,N)).repeat(N,0)*.5+rng.normal(size=(N,1)).repeat(N,1)*.5; C*=(1+.018*thread)[...,None]
gold=okl(.88,.075,86); gold=np.where((v<.43)[...,None],okl(.80,.085,68),gold); gd=gold*(.86+.34*np.clip(H/.0007,0,1))[...,None]; C=C*(1-G[...,None])+gd*G[...,None]; pearl=okl(.93,.03,70); C=C*(1-S[...,None])+pearl*S[...,None]
sh=cv2.GaussianBlur(np.maximum(G,S),(0,0),2.2)-np.maximum(G,S); C*=(1-np.where(v<.334,.30,.24)*np.clip(sh,0,1))[...,None]              # thread presses into the cloth
C=np.clip(C,0,1); srgb=np.where(C<=.0031308,C*12.92,1.055*C**(1/2.4)-.055); Image.fromarray((srgb*255+.5).astype(np.uint8)).save(f'{OUT}/dress_c.webp',quality=90)
Hh=H+thread*.000010; k=.0018; gx=(np.roll(Hh,-1,1)-np.roll(Hh,1,1))/(2*k); gy=(np.roll(Hh,-1,0)-np.roll(Hh,1,0))/(2*.0012); n=np.stack([-gx*1.2,-gy*1.2,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); Image.fromarray(((n*.5+.5)*255+.5).astype(np.uint8)).save(f'{OUT}/dress_n.webp',quality=92)
r=.46+.05*n1*.3; r=r*(1-G)+.34*G; r=r*(1-S)+.16*S; m=G*np.where(v<.334,.12,.52); cav=1-.35*np.clip(sh,0,1); Image.fromarray((np.clip(np.stack([cav,r,m],-1),0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/dress_r.webp',quality=90); print('gown ok',G.mean().round(3))             # gilt thread is half metal, half cloth: it stays gold in shade
