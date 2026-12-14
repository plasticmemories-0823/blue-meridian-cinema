"""Exhaust scatter and a shutter-time-resolved spray of frost in the hatch.
The launch silhouette is always native Blender geometry. Only the light response,
condensation and fine moving particles are integrated here, in scene linear light.
"""
from fxmath import *
from rail import distance
@lru_cache(1)
def snow():
    rng=np.random.default_rng(280718)
    # Poisson spacing along the rail. Repeat along y only after a full period.
    n=2470
    phi=rng.random(n)*2.*math.pi
    rad=160.+1300.*rng.random(n)**.76
    x=rad*np.cos(phi);z=rad*np.sin(phi)
    vec=np.stack((x,rng.uniform(-7100.,0,n),z),1).astype('f')
    intensity=(rng.random(n)**4.1).astype('f')
    tc=rng.random((n,1)).astype('f')
    spectra=f32(.20,.42,1.)*(1.-tc)+tc*f32(.77,.92,1.)
    return vec,intensity,spectra
def wake_lines(v,f):
    if f<780:return
    field,w,c=snow()
    xyz=field.copy()
    # Fixed in space for the short exposure. A few proximate flecks register as
    # long streaks, while the sparse vacuum outside reads mainly as pin points.
    xyz[:,1]=np.remainder(field[:,1]-v.cam[1]+6450.,7100.)-6450.+v.cam[1]
    xyz[:,2]+=395.+np.maximum(0.,-xyz[:,1]-1740.)*.052
    xyz[:,0]-=np.maximum(0.,-xyz[:,1]-1740.)*.009
    depth=np.linalg.norm(xyz-v.cam[None,:],axis=1)
    near=soft((depth-106)/253.)*soft((5920.-depth)/3450.)
    ext=sm(795.,801.,f)
    vcam=distance(f-5.19)-distance(f-6.19)
    flow=gate(f,780.,789.,819.,828.)
    lv=flow*(.167+.168*gauss(f,794.,2.05))*(1.-.74*ext)
    # Shutter blades limit the length and the energy of a high-speed streak.
    light=lv*w*near*(.67+.4*np.minimum(3.,1630./(depth+20.)))
    step=min(216.,max(9.,vcam*(.47-.24*ext)))
    drift=xyz+f32(.009*step,step,-.052*step)
    sprinkle(v,xyz,drift,c,light,max(1,round(v.factor)),True,.59)
def centers(v):
    acc=[]
    for pos,normal,strength in v.m.get('jets',[]):
        if strength<.005:continue
        p=v.proj(f32(*pos)+f32(*normal)*14.)
        if p[2]>0 and -.25*v.w<p[0]<v.w*1.25 and -.2*v.h<p[1]<1.2*v.h:acc.append(p)
    return np.mean(acc,axis=0) if len(acc)>0 else v.eye('back')
def before(v):
    f=round(v.s*24,5)
    if f<650:return
    suck=gauss(f,765.,2.37)
    v.c*=1.-.325*suck
    h,w=v.h,v.w
    if 766.5<=f<785.:
        # Luminous plume first scatters in the bore and briefly overruns the lens.
        # The hottest exposure is immediately before the ONE-frame change in pitch.
        q=centers(v)
        g=(.198 if f<767.5 else gauss(f,767.76,.66)) if f<768.5 else 0.
        press=gauss(f,767.9,1.3)*(1. if f<768.5 else .072)
        recoil=.26*gauss(f,780.,1.30)
        v.point(q,.71*h,4.34*g+.195*press+.17*recoil,(.26,.67,1.),1.1,.63)
        v.point(q,.28*h,12.3*g+.45*press+.69*recoil,(.68,.93,1.),1.,.63)
        v.point(q,1.52*w,4.13*g+.128*press+.37*recoil,(.35,.74,1.),.018,.63)
        v.point(q,1.73*w,1.41*g+.06*press,(.39,.64,1.),.024,.48)
        if 766.5<f<769:
            v.c*=1.+.66*g
            v.c+=f32(.76,1.19,2.38)*g*(.064 if f<767.5 else .91)
    if 768.5<f<779.6:
        # A little detail in the steel after exposure recovers. Keep the profile legible.
        q=centers(v)
        v.point(q,h*.46,.063*gauss(f,770.7,2.87),(.09,.52,1.))
    if 779.<=f<=797.:
        q=centers(v)
        # Local fog behind the suit, lit by the moving plasma source.
        v.point(q,h*(.085+.11*sm(782,789,f)),.11*gate(f,779.,783.,789.,796.),(.09,.42,1.),.55,.67)
    wake_lines(v,f)
def after(v,rgb):
    f=round(v.s*24.)
    if f not in (767,768,769,770):return rgb
    # The two stepped highlights are centred on the actual cluster of nozzles;
    # the rightmost wall retains a line of cyan, then the shutter sees the pose.
    x,y=coords(v.h,v.w)
    q=centers(v)
    dist=((x-q[0])/v.w)**2+((y-q[1])/(1.29*v.h))**2
    mask=np.exp(-1.69*dist)
    if f==767:a=.053+.49*mask
    elif f==768:a=.683+.283*mask
    elif f==769:a=.034*mask
    else:a=.014*mask
    target=np.empty_like(rgb,dtype='f')
    target[:,:,0]=176.+78.7*soft(mask*1.24)
    target[:,:,1]=225.+29.9*mask
    target[:,:,2]=255.
    q=rgb+(target-rgb)*a[...,None]
    return np.clip(q+.5,0.,255.).astype('uint8')
