"""Depth-tested intersection with the cloud of ice thrown free at armouring.
The star map remains fixed. Only the small near particles report relative speed."""
from fxmath import *
@lru_cache(1)
def particles():
    g=np.random.default_rng(23590517)
    n=6290
    origin=g.uniform((-2840,-3020,-2030),(2840,3060,2460),size=(n,3)).astype('f')
    vel=g.standard_normal((n,3),dtype='f')
    colors=f32(.492,.711,1.)+.149*g.standard_normal((n,3),dtype='f')
    colors=np.clip(colors,.145,1.25)
    power=.028+g.random(n,dtype='f')**5
    return origin,vel,colors,power
@lru_cache(1)
def speed():
    # Motion is measured per exposure in the moving model frame.
    knots=((1130,15),(1165,36),(1175,81),(1185,462),(1196,615),
        (1214,309),(1229,387),(1249,174),(1273,687),(1284,519),
        (1304,218),(1332,633),(1345,498),(1368,236),(1393,706),(1415,333),(1423,289),
        (1451,774),(1478,386),(1509,852),(1528,405),(1544,546),
        (1565,692),(1581,479),(1594,127),(1605,38),(1626,20))
    v=np.array([k(f,*knots) for f in range(1128,1631)],dtype='f')
    return v,np.cumsum(v,dtype='d')
def fly(v):
    f=int(round(v.s*24))
    if v.i!=11 or not 1145<=f<1617:return
    local=f-1128
    velocity,travel=speed()
    u=float(velocity[local])
    flow=u/750.
    aw=gate(f,1145,1176,1587,1617)
    a,b,c,p=particles()
    # Every particle has a persistent path. Only the far ends of the volume loop.
    drift=f32(.014,1.,-.023)
    d=b*f32(1.15,.98,1.32)+drift*f32(.23,1.,.22)*u
    pos=a+b*((f-1270)*1.25)
    pos[:,1]=np.remainder(pos[:,1]+float(travel[local])+3030.,6080.)-3030.
    width=gate(f,1171,1184,1592,1616)
    length=.132+.116*width+.040*flow
    end=pos-d*length
    q=v.proj(pos);r=v.proj(end)
    sel=v.visible(q,1.25)&v.visible(r,1.25)&(q[:,2]>155.)&(r[:,2]>164.)
    if not np.any(sel):return
    q=q[sel];r=r[sel];d0=q[:,2];l=np.linalg.norm(q[:,:2]-r[:,:2],axis=1)
    keep=soft((d0-155)/183.)*soft((4570.-d0)/1640.)*soft((2830.-np.abs(pos[sel,1]))/405.)
    keep*=soft((l-1.1*v.factor)/max(.5,2.5*v.factor))*soft((v.h*.235-l)/(.119*v.h))
    near=np.minimum(2.44,(1150./np.maximum(d0,230))**.54)
    energy=p[sel]*keep*aw*near*(.14+flow*.44)
    # Leave enough darkness close to the moving face to read the expression.
    face=v.eye('face')
    if face[2]>0:
        energy*=1.-.87*np.exp(-np.square((q[:,:2]-face[:2])/(.131*v.h)).sum(1))
    ok=energy>.014
    if not np.any(ok):return
    sheet=np.zeros_like(v.c)
    streaks(sheet,q[ok],r[ok],c[sel][ok],energy[ok],max(1,round(v.factor)))
    v.c+=gblur(sheet,max(.41,v.factor*.57))
    fast=energy>.42
    if np.any(fast):
        layer=np.zeros_like(v.c)
        streaks(layer,q[fast],r[fast],c[sel][fast],energy[fast]*.42,max(1,round(2*v.factor)))
        v.c+=gblur(layer,max(.7,v.factor*1.95))
