"""Camera and radiometric utilities for scene-referred composition."""
import math
from functools import lru_cache
import cv2,numpy as np
from timing import *
def f32(*v):return np.array(v,dtype='f')
def un(v):return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1.e-7)
def soft(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)
def frac(x):return x-np.floor(x)
def lens_glass(x):return x*(1.5-.5*x*x)
def grey(c,v=(.276,.559,.165)):
    return cv2.transform(c,f32(*v)[None,:])
def gblur(c,r):
    if r<=.0001:return c
    if r<4.5:return cv2.GaussianBlur(c,(0,0),r)
    f=max(2,round(r/2.8));hh,ww=c.shape[:2]
    small=cv2.resize(c,(max(2,int(ww/f)),max(2,int(hh/f))),interpolation=cv2.INTER_AREA)
    small=cv2.GaussianBlur(small,(0,0),r/f)
    return cv2.resize(small,(ww,hh),interpolation=cv2.INTER_LINEAR)
def down(c,factor=4):
    return cv2.resize(c,(round(c.shape[1]/factor),round(c.shape[0]/factor)),interpolation=cv2.INTER_AREA)
def up(c,d):
    return cv2.resize(c,(d.shape[1],d.shape[0]),interpolation=cv2.INTER_LINEAR)
def tint(c,grey,k):
    for i,coeff in enumerate(k):
        if coeff:c[:,:,i]+=grey*coeff
def coords(h,w):
    return np.arange(w,dtype='f')[None,:]+.5,np.arange(h,dtype='f')[:,None]+.5
def plane(v,factor=3):
    return coords(round(v.h/factor),round(v.w/factor))
class Gate:
    def __init__(self,meta,color,depth):
        self.m=meta;self.c=color;self.d=depth
        self.h,self.w=color.shape[:2]
        self.factor=self.h/1080
        self.s=meta['s'];self.t=meta['t'];self.i=meta['i']
        self.C=np.array(meta['camera'],'f')
        self.rot=self.C[:3,:3].copy()
        self.cam=self.C[:3,3].copy()
        self.f=self.h*meta['lens']/36.
        self.axes={a:np.array(p,'f') for a,p in meta['anchors'].items()}
        self.root=np.array(meta['root'],'f')
    def proj(self,vs,infinite=False):
        vec=np.asarray(vs,dtype='f')
        if not infinite:vec=vec-self.cam
        p=vec@self.rot
        z=-p[...,2].copy()
        w=1./np.maximum(z,.001)
        p[...,0]=.5*self.w+self.f*p[...,0]*w
        p[...,1]=.5*self.h-self.f*p[...,1]*w
        p[...,2]=np.where(z>0,np.linalg.norm(vec,axis=-1),-1)
        return p
    def eye(self,label):return self.proj(self.axes[label])
    def xyz(self,x,y,z):
        return self.root[:3,:3]@f32(x,y,z)+self.root[:3,3]
    def visible(self,uvz,tol=1.):
        x,y,z=np.moveaxis(uvz,-1,0)
        u=np.clip(x,0,self.w-1).astype('i');v=np.clip(y,0,self.h-1).astype('i')
        # Z from the multilayer camera pass is depth along optical -Z.
        if self.s*24.>=970:
            z=z/np.sqrt(1.+np.square((x-self.w*.5)/self.f)+np.square((y-self.h*.5)/self.f))
        return (x>=0)&(y>=0)&(x<self.w)&(y<self.h)&(z>0)&(z<=self.d[v,u]+tol)
    def rays(self,h,w):
        x,y=coords(h,w)
        xx=(x*self.w/w-self.w*.5)/self.f;yy=(self.h*.5-y*self.h/h)/self.f
        a,b,c=self.rot.T
        return un(xx[:,:,None]*a+yy[:,:,None]*b-c)
    def point(self,xy,radius,power,color=(1.,1.,1.),tall=1.,softness=1.,maxExtent=3.8,layer=None):
        if power<=.00001 or radius<=0:return
        if layer is None:layer=self.c
        x,y=xy[:2];hp,wp=layer.shape[:2]
        a=max(.62,float(radius));b=max(a*tall,.62)
        x0=max(0,int(x-a*maxExtent));x1=min(wp,int(x+a*maxExtent)+1)
        y0=max(0,int(y-b*maxExtent));y1=min(hp,int(y+b*maxExtent)+1)
        if x0>=x1 or y0>=y1:return
        X=((np.arange(x0,x1,dtype='f')+.5-x)/a)[None,:]
        Y=((np.arange(y0,y1,dtype='f')+.5-y)/b)[:,None]
        m=np.square(Y)+np.square(X)
        if softness!=1:m=np.power(m,softness)
        m=np.exp(-m)*power
        tint(layer[y0:y1,x0:x1],m,color)
    def star(self,xy,r,gain,color,angle=0):
        if gain<.0001:return
        x,y=xy[:2];r=float(r)
        self.point(xy,r*.26,4.5*gain,color)
        self.point(xy,r,1.6*gain,color,softness=.66)
        self.point(xy,7*r,.078*gain,color,softness=.62)
        self.point(xy,7.4*r,.97*gain,color,.041,.73)
        self.point(xy,26*r,.075*gain,color,.022,.42)
        self.point(xy,1.8*r,.23*gain,color,.193,.47)
    def stroke(self,line,thickness,power,color=(1.,1.,1.),ztest=False,halo=True):
        if power<=1.e-4:return
        line=np.asarray(line,'f')
        midline=line[:,:2]
        if not np.isfinite(line).all():return
        r=max(.565,float(thickness));k=max(3,r*4.) if halo else max(2,r*2.5)
        x0,y0=np.maximum(np.floor(midline.min(0)-k),0).astype(int)
        x1,y1=np.minimum(np.ceil(midline.max(0)+k),[self.w,self.h]).astype(int)
        if x1<=x0 or y1<=y0:return
        segs=midline-f32(x0,y0)
        mask=np.zeros((y1-y0,x1-x0),'f')
        cv2.polylines(mask,[(segs*32).round().astype('i')],False,(1.,),max(1,int(r+.57)),cv2.LINE_8,5)
        core=cv2.GaussianBlur(mask,(0,0),max(.48,r*.33))
        if halo:core+=gblur(mask,max(1.12,r*1.85))*.44
        if ztest:
            x,y=coords(y1-y0,x1-x0)
            start=line[0];end=line[-1]
            dx,dy=end[0]-start[0],end[1]-start[1]
            param=np.clip(((x+x0-start[0])*dx+(y+y0-start[1])*dy)/(dx*dx+dy*dy+.01),0,1)
            z=1./((1-param)/start[2]+param/end[2])
            core*=soft((self.d[y0:y1,x0:x1]+2-z)*.25)
        tint(self.c[y0:y1,x0:x1],core*power,color)
def streaks(layer,uv,uv2,spectrum,weights,thickness=1.):
    # Fine grains of incandescent dust. Fixed spatial random seed, analytic lifetime.
    if not len(uv):return
    pix=np.concatenate([uv[:,:2],uv2[:,:2]],axis=1)
    ok=np.isfinite(pix).all(axis=1)
    xy=np.nan_to_num(np.clip(pix,-50000,50000)).round().astype(int).tolist()
    colors=(np.asarray(weights)[:,None]*np.asarray(spectrum)).tolist()
    for isok,(x0,y0,x1,y1),col in zip(ok,xy,colors):
        if isok:cv2.line(layer,(x0,y0),(x1,y1),col,int(thickness))
def sprinkle(v,xyz,xyz1,color,lum,thickness=1.,depth=True,blur=.56):
    a=v.proj(xyz);b=v.proj(xyz1)
    if depth:sel=v.visible(a,3.)&(b[:,2]>0)
    else:sel=(a[:,2]>0)&(b[:,2]>0)
    sel&=(lum>.0005)
    if not sel.any():return
    mask=np.zeros_like(v.c)
    if np.ndim(color)>1:color=color[sel]
    streaks(mask,a[sel],b[sel],color,lum[sel],thickness)
    v.c+=gblur(mask,max(.39,blur*v.factor))
def bell(curve,t,c):return curve*gauss(t,*c)
