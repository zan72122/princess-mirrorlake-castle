"""fast column-marching preview of the height field with haze: used to compose the ranges before any mesh exists"""
import numpy as np, numba as nb, math, cv2, sys
from landform import *
@nb.njit(parallel=True,cache=True)
def view(h,n,x0,z0,cell,cam,yaw,pitch,fov,W,H,sun,img,dep):
    f=(H/2)/math.tan(fov/2); 
    for c in nb.prange(W):
        a=math.atan((c-W/2+.5)/f); ca=math.cos(a); az=yaw+a; dx=math.sin(az); dz=-math.cos(az); ymin=H; r=20.
        while r<26000. and ymin>0:
            x=cam[0]+dx*r; z=cam[2]+dz*r; u=(x-x0)/cell-.5; v=(z-z0)/cell-.5; i=int(u); j=int(v)
            if i<1 or j<1 or i>=n-2 or j>=n-2: break
            fu=u-i; fv=v-j; y=(h[j,i]*(1-fu)+h[j,i+1]*fu)*(1-fv)+(h[j+1,i]*(1-fu)+h[j+1,i+1]*fu)*fv
            py=H/2-f*((y-cam[1])/(r*ca)-math.tan(pitch)); p=int(max(py,0))
            if p<ymin:
                gx=(h[j,i+1]-h[j,i-1])/(2*cell); gz=(h[j+1,i]-h[j-1,i])/(2*cell); L=math.sqrt(gx*gx+gz*gz+1); nl=max(0.,(-gx*sun[0]+sun[1]-gz*sun[2])/L); sl=1/L
                sn=min(1.,max(0.,(y-900)/500))*min(1.,max(0.,(sl-.55)/.2)); t=1-math.exp(-r/6500.); 
                for k in range(3):
                    alb=(.10,.13,.12)[k]*(1-sn)+.75*sn; col=alb*(nl*(1.9,1.25,.95)[k]+(.35,.42,.62)[k]); hz=(.62,.60,.70)[k]
                    if y<=.01: col=(.30,.33,.42)[k]
                    v2=col*(1-t)+hz*t
                    for q in range(p,ymin): img[q,c,k]=v2
                for q in range(p,ymin): dep[q,c]=r
                ymin=p
            r+=max(cell*.35,r*.0018)
        for q in range(0,ymin):
            t=q/H; 
            for k in range(3): img[q,c,k]=(.55,.60,.78)[k]*(1-t)+(1.0,.78,.66)[k]*t
def render(h,cam,at,fov,W=1280,H=720,dom=(X0,Z0,SIZE)):
    n=h.shape[0]; d=np.array(at,float)-cam; yaw=math.atan2(d[0],-d[2]); pitch=math.atan2(d[1],math.hypot(d[0],d[2])); img=np.zeros((H,W,3)); dep=np.zeros((H,W)); s=np.array([-.86,.16,.485]); s/=np.linalg.norm(s)
    view(h.astype(np.float64),n,dom[0],dom[1],dom[2]/n,np.array(cam,float),yaw,pitch,math.radians(fov),W,H,s,img,dep); return np.ascontiguousarray((np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1]),dep
def marker(img,cam,at,fov,p,h):
    H,W=img.shape[:2]; d=np.array(at,float)-cam; f=norm3(d); r=norm3(np.cross(f,[0,1,0])); u=np.cross(r,f); F=(H/2)/math.tan(math.radians(fov)/2); 
    def pr(q): v=np.array(q,float)-cam; z=v@f; return int(W/2+F*(v@r)/z),int(H/2-F*(v@u)/z)
    a,b=pr(p),pr((p[0],p[1]+h,p[2])); cv2.line(img,a,b,(40,40,230),max(2,int(F*14/np.linalg.norm(np.array(p)-cam))))
def norm3(v): return v/np.linalg.norm(v)
def shade(h,cell):
    gz,gx=np.gradient(h,cell); L=np.sqrt(gx**2+gz**2+1); s=np.array([-.86,.45,.485]); s/=np.linalg.norm(s); nl=np.clip((-gx*s[0]+s[1]-gz*s[2])/L,0,1); im=np.stack([nl*200+30]*3,-1); im[h<=.01]=(140,90,50); return im.astype(np.uint8)
if __name__=='__main__':
    h=np.load(sys.argv[1]).astype(float); out=sys.argv[2]; n=h.shape[0]
    cv2.imwrite(out+'_map.png',cv2.resize(shade(h,SIZE/n),(1100,1100),interpolation=cv2.INTER_AREA))
    V=[((20,16,650),(-60,36,0),46),((-700,60,420),(0,30,0),46),((60,60,-520),(0,30,100),46),((620,30,-60),(0,30,0),46)]
    T=[]
    for c,a,f in V: im,_=render(h,np.array(c,float),a,f,960,540); marker(im,np.array(c,float),a,f,(0,12,0),60); T.append(im)
    cv2.imwrite(out+'_views.png',np.vstack([np.hstack(T[:2]),np.hstack(T[2:])]))
