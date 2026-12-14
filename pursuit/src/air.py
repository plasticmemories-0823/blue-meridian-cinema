"""Spatial scattering in the launch bay. Linear RGB and world-space ray distances."""
from fxmath import *

@lru_cache(1)
def motes():
    r=np.random.default_rng(15074)
    n=10800
    a=r.uniform((-720,-1910,0),(720,800,940),size=(n,3)).astype('f')
    b=r.uniform((-.9,-.24,-.27),(.43,.29,1.1),size=(n,3)).astype('f')
    ph=r.random(n,dtype='f')*6.28
    return a,b,ph,r.random(n,dtype='f')**3.2
def dirt(v):
    x,y,phase,amp=motes()
    t,s=v.t,v.s
    dt=s+.09*sin(1.5*s)
    xyz=x+y*(6.5*dt)
    xyz[:,0]+=np.sin(.79*dt+phase)*5
    xyz[:,1]+=np.cos(.706*dt+.75*phase)*5
    xyz[:,2]+=np.sin(1.12*dt+.2*phase)*7
    ignite=sm(37.4,41.95,t)
    if t>37.4:
        xyz[:,1]+=83*ignite+700*sm(41.43,43.3,t)
        xyz[:,0]+=np.sin(phase)*(ignite*8+93*sm(41.41,42.77,t))
    d=np.linalg.norm(xyz-v.cam,axis=1)
    w=np.square(np.minimum(1.,273/(d+1)))
    glare=np.zeros_like(d)
    if t>21.75:
        level=sm(21.78,27,t)
        glow=(xyz[:,2]-328)/230
        glare=level*np.exp(-(xyz[:,0]/307)**2-glow**2)
    bright=.077+glare*.63+ignite*.26
    lum=amp*bright*(.77+.23*np.sin(1.73*s+phase))*(.32+2.56*w)
    steps=f32(0,-1.8*ignite-.4,0)
    sprinkle(v,xyz,xyz+.22*y+steps,(.58,.84,1),lum,1,True,.71)

def integrate(v):
    h,w=v.h,v.w
    t=v.t
    if v.i==11:return
    # Volumetric extinction follows the camera ray to the first visible surface.
    dist=np.minimum(v.d,3200.)
    veiling=1.-np.exp(-dist*(.000066 if v.i!=7 else .000109))
    air=1.-sm(43.1,44.85,t)
    if air<.001:return
    v.c*=1.-(.85*air)*veiling[...,None]
    tint(v.c,veiling*air,(.039,.086,.17))
    dirt(v)
    if t<21.65:return
    if v.i==5:
        # Radiance along the far blast door as sunlight first passes through both seals.
        op=sm(21.75,22.38,t)
        if op<.001:return
        a=v.proj((0,-2050,9));b=v.proj((0,-2050,872))
        screen=max(.35,op*min(13,3+sm(21.83,22.64,t)*21)*v.factor)
        v.stroke([a,b],screen*(.46+.33*op),1.6*op,(1.,.61,.291))
        v.stroke([a,b],screen*.34,3.65*op,(1.,.748,.35))
        hot=v.proj((0,-2047,363))
        v.point(hot,v.h*.061,1.13*op,(1.,.52,.22),4.4,.49)
        v.point(hot,v.h*.31,.064*op,(1.,.44,.154),1.7,.48)
        v.star(hot,8.2*v.factor,2.41*op,(1.,.55,.223))
        return
    if v.i==6:
        # Slender reflected blade, evaluated on the visible 3D face rather than in screen space.
        s=progress(22.50,26.,t,.33)
        width=k(t,(22.35,.1),(22.75,1.6),(23.24,1.95),(23.94,4.4),(24.92,12),(25.65,53),(26,72))
        xo=-27.2+47*s
        h,w=v.d.shape
        ray=v.rays(h,w)
        p=ray*np.minimum(v.d,1050)[...,None]+v.cam
        face=soft((58-np.abs(p[...,0]))/29)*soft((67-p[...,1])/27.)
        x=p[...,0]-.214*(p[...,2]-460.)+p[...,1]*.052
        stripe=soft(1.0-np.abs(x-xo)/(.74+width*1.3))*face
        glint=.074+.325*gauss(t,23.81,.65)
        v.c+=stripe[...,None]*(v.c+.055)*f32(1.,.69,.246)*(.79+1.26*gauss(t,23.8,.4))
        tint(v.c,gblur(stripe,12*v.factor)*glint,(1.,.505,.193))
        x0=v.proj((xo,-20,460))
        mult=gauss(t,23.86,.61)
        v.point(x0,h*.069,.209*mult,(1.,.46,.143),6.,.64)
        v.point(x0,h*.45,.049*mult,(1.,.528,.18),.89,.58)
        return
    # Integrate depth intersection with a bank of tilted, parallel light volumes.
    # Four levels of beams carry the breaks between horizontal shutter leaves.
    H=max(120,int(h*.274));W=round(w*H/h)
    maxd=np.minimum(3600,cv2.resize(v.d,(W,H),interpolation=cv2.INTER_NEAREST))
    rays=v.rays(H,W)
    beam=np.zeros((H,W),'f')
    aim=un(f32(.036,-1,-.04));to_sun=np.maximum(0.,rays@aim)
    gx=v.cam[0]+.038*(v.cam[1]+1700)
    gz=v.cam[2]+.014*(v.cam[1]+1700)
    dx=rays[...,0]+.038*rays[...,1]
    dz=rays[...,2]+.014*rays[...,1]
    dy=rays[...,1]
    sx=.48+.52*sm(25.9,31,t)
    for bx,half,bz,radius,power,slope in [
            (-14,460,371,289,.19,-.144),(-102,204,510,71,.20,-.203),
            (-94,126,372,51,.34,-.19),(-111,92,306,16,.23,-.172),
            (101,230,238,47,.166,-.118),(123,130,156,8,.156,-.088),
            (162,270,590,115,.19,-.249),(160,250,573,12,.16,-.235)]:
        # Analytical slab intervals, with a soft upper atmosphere and film diffusion.
        bx=bx*sx;half=half*sx
        ux=(1./np.maximum(1.e-5,np.abs(dx)))
        xc=(bx-gx)*np.sign(dx)*ux
        dxr=half*ux
        rz=dz-dy*slope
        uz=(1./np.maximum(1.e-5,np.abs(rz)))
        zc=(bz-gz+slope*(v.cam[1]+1700))*np.sign(rz)*uz
        dzr=radius*uz
        uy=(1./np.maximum(1.e-5,np.abs(dy)))
        yc=(-835.-v.cam[1])*np.sign(dy)*uy
        lo=np.maximum(np.maximum(0.,xc-dxr),np.maximum(zc-dzr,yc-1045*uy))
        hi=np.minimum(np.minimum(maxd,xc+dxr),np.minimum(zc+dzr,yc+1045*uy))
        thick=np.maximum(0.,hi-lo)
        beam+=power*thick*.001
    if v.i in (7,10):
        amp=(.23+.38*sm(26,30.8,t)) if v.i==7 else .039
        gain=amp*(.54+1.5*to_sun**8)*air
        glow=gblur(beam*gain,1.92)
        tint(v.c,up(glow,v.c),(1.,.617,.31))
    if v.i==7:
        # Narrow sheets of sunlight threaded through the opening, crossing
        # behind the pilot's optics and out into the air in front of the lens.
        x0=.045
        X,Z=scales=(v.cam[0]+.033*(v.cam[1]+1810.),v.cam[2]-.089*(v.cam[1]+1810.))
        ddx=rays[...,0]+.033*rays[...,1];ddz=rays[...,2]-.089*rays[...,1]
        entry=(X-.07)/np.maximum(ddx,.08)
        x,y=coords(H,W)
        jitter=1.+.045*np.sin(x*.111+y*.017+v.s*1.1)+.013*np.sin(x*.04-y*.22+v.s*1.7)
        mid=241-48*sm(26,31,t)
        alpha=.16+.62*sm(26,30.7,t)
        width=sm(26,31,t)
        a0=np.zeros_like(maxd)
        for bx,half,bz,dz0,g in [(0.,283.,mid,79.+44.*width,.19),(-24.,130.,mid+75,12+.5*width,.84),(21,135.,mid+100,2.2,.68),(-21,269,mid+8,7.9,1.13),
            (-20,274,mid-32,19.35,.47),(0,173,mid-55,1.7,1.46),(61,330,mid-82,26.,.18),(65,280,mid+140,77.,.043)]:
            u0=(bx-X)/np.maximum(.01,ddx);rad=half/np.maximum(.01,ddx)
            zz=np.abs(ddz)+.0001
            v0=(bz-Z)*np.sign(ddz)/zz;rr=dz0/zz
            lo=np.maximum(0.,np.maximum(u0-rad,v0-rr));hi=np.minimum(maxd,np.minimum(u0+rad,v0+rr))
            y0=-v.cam[1]-rays[...,1]*(.5*lo+.5*hi)
            near=soft((y0+519)/1184.)
            a0+=np.maximum(0.,hi-lo)*g*near*alpha*.0044*soft((2228.-y0)/121.)
        tint(v.c,up(gblur(a0*jitter,1.37),v.c),(1.,.634,.327))
        q=v.proj((-16,-2004,mid+9))
        v.point(q,h*.116,.313,(1.,.585,.255),1.1,.67)
        v.point(q,h*.35,.117,(1.,.53,.182),.147,.48)
        v.point(q,h*.27,.163,(1.,.642,.36),.022,.64)
        v.point(q,h*.071,.22,(1.,.7,.397),.78,.54)
    if v.i in (8,9):tint(v.c,up(gblur(beam,2.42),v.c),(.18,.115,.047))
    if v.i==10:
        # No solar disk. Broad off-axis light comes from behind the limb.
        q=v.proj(aim,True)
        if q[2]>0:
            edge=sm(-.34,0.,q[0]/w)*sm(1.34,1.,q[0]/w)*sm(1.25,.90,q[1]/h)
            r=sm(36.,37.,t)
            strength=(.069+.037*r+.20*sm(42,44.29,t))*edge
            v.point(q,h*.225,strength*.47,(1.,.561,.29),1.,.42)
            v.point(q,h*.261,strength*.48,(1.,.58,.32),.063,.67)
def plasma_sparks(v):
    if v.i!=9 or not 34.51<v.t<35.86 or not 'cable' in v.axes:return
    base=v.axes['cable'];t=v.t
    rng=np.random.default_rng(6875)
    n=362
    side=un(rng.standard_normal((n,3),dtype='f')+f32(.48,-.06,.52))
    b=rng.random(n,dtype='f')
    velocity=side*(96+280*b[:,None])
    age=t-34.546-rng.random(n,dtype='f')**1.8*.136
    life=.062+rng.random(n,dtype='f')**1.61*.67
    power=soft((life-age)/(.59*life))*soft(age*48)*(2.1+33*rng.random(n,dtype='f')**1.9)
    def pos(age):
        dt=age[:,None]
        return base+velocity*dt/(1.+.94*dt)+f32(0,0,-234)*dt**2
    tintc=np.where(b[:,None]<.52,f32(1.,.31,.065),f32(.36,.75,1.))
    sprinkle(v,pos(age),pos(age-.016),tintc,power,1,True,.71)
    light=gauss(t,34.598,.053)+.34*gauss(t,34.731,.033)
    v.star(v.eye('cable'),.019*v.h,5.5*light,(.318,.645,1.))
    v.point(v.eye('cable'),.24*v.h,light*.154,(.29,.61,1),1.,.62)
