"""Integrate the visible part of a moving, tapered light pulse on the film plane.
The beam surface and all optical highlights are evaluated against the actual
pixel depth. No line is attached to the projected vehicle.
"""
from fxmath import *
from ionpaths import marks,opened
def pulse(v,mark):
    idx=mark['index'];s=v.s;dt=s-mark['s']
    if not -.39<dt<.58:return
    en=mark['power']*gate(dt,-.325,-.141,.119,.484)
    if idx>=15:en*=.95
    if en<=.0008:return
    # Camera coordinates, negative Z forward.
    D=f32(*mark['direction'])@v.rot
    if D[2]>-.03:return
    T=(f32(*mark['xyz'])-v.cam)@v.rot+mark['speed']*dt*D
    if T[2]>-25:return
    L=min(mark['length'],(-25.-T[2])/(-D[2]))
    if L<2.:return
    r=mark['width']
    sx,sy,sz=D
    # Collect only the small screen tiles touched by the projected segment.
    ends=np.array((T,T-D*L))
    xy=ends[:,:2]*f32(v.f,-v.f)/(-ends[:,2:3])+f32(v.w*.5,v.h*.5)
    uv0,uv1=xy
    axis=uv1-uv0
    if (xy.min(0)>f32(v.w+.26*v.h,v.h*1.26)).any() or (xy.max(0)<-.26*v.h).any():return
    if np.linalg.norm(axis)<.2:return
    # The ends can lie far off the exposed gate. Clip in 2D before making bands.
    low,high=0.,1.
    for a,b,cap in zip(uv0,axis,(v.w,v.h)):
        if abs(b)<.0001:continue
        lo=(-.22*v.h-a)/b;hi=(cap+.22*v.h-a)/b
        low=max(low,min(lo,hi));high=min(high,max(lo,hi))
    if high<=low:return
    ends=np.array((uv0+axis*low,uv0+axis*high))
    dx,dy=ends[1]-ends[0]
    count=max(1,math.ceil(max(abs(dx),abs(dy))/(.22*v.h)))
    # Tint variation is very slight: separate emitter groups read as families.
    hull=(1.,.024,.117) if idx%3 else (1.,.029,.246)
    core=(1.,.351,.234) if idx%3 else (1.,.361,.52)
    c0=float(T@D)
    # Rectangles are disjoint in the longer axis. No seams at section joins.
    horiz=abs(dx)>=abs(dy)
    if not horiz:ends=ends[:,::-1]
    ends=ends[np.argsort(ends[:,0])]
    width,height=(v.w,v.h) if horiz else (v.h,v.w)
    aa,ab=ends
    grad=(ab[1]-aa[1])/max(.001,ab[0]-aa[0])
    pad=min(.24*v.h,max(.065*v.h,7.*v.f*r/max(100.,-T[2]*.59)))
    s0=max(0.,aa[0]-pad);s1=min(float(width),ab[0]+pad)
    if s1<=s0:return
    along=np.linspace(s0,s1,count+1).round().astype(int)
    for a,b in zip(along,along[1:]):
        c=aa[1]+grad*(a-aa[0]);d=aa[1]+grad*(b-aa[0])
        y0=max(0,int(min(c,d)-1.6*pad));y1=min(height,1+int(max(c,d)+1.6*pad))
        if y1<=y0 or b<=a:continue
        if horiz:x0,x1=a,b
        else:x0,x1,y0,y1=y0,y1,a,b
        X,Y=coords(y1-y0,x1-x0)
        X=(X+x0-v.w*.5)/v.f;Y=(v.h*.5-Y-y0)/v.f
        area=X*X+Y*Y+1.
        dot=X*sx+Y*sy-sz
        ref=X*T[0]+Y*T[1]-T[2]
        depth=(ref-dot*c0)/np.maximum(.000001,area-dot*dot)
        u=np.clip(c0-dot*depth,0.,L)
        depth=(ref-dot*u)/area
        # Distance to the segment in 3D. Subtract components before squaring
        # so there are no precision block artifacts along the narrow filament.
        dist2=(depth*X-T[0]+sx*u)**2+(depth*Y-T[1]+sy*u)**2+(-depth-T[2]+sz*u)**2
        front=soft((v.d[y0:y1,x0:x1]+2.-depth*np.sqrt(area))*.34)
        rel=u/mark['length']
        # Finite shutter at the critical wrap. Front and sheath do not pop
        # on a frame boundary when the off-axis pulse passes the glass.
        axial=soft((1.-rel)/.34)*(.19+.81*(1.-rel)**.58)
        front*=soft((depth-40.)/145.)
        front*=axial
        if front.max()<1e-5:continue
        near=soft((530.-depth)/428.)
        gauge=r*(.87-.35*rel+.49*near)
        q=dist2/(gauge*gauge)
        # Front knot, one optical filament and a transparent ion sheath.
        hot=1.+np.exp(-u/max(r*4.,1.))*.85
        gain=en*hot*front
        skin=(np.exp(-q*1.2)*5.67+np.exp(-q*.17)*.539+np.exp(-q*.048)*.065)*gain
        filament=np.exp(-q*6.9)*gain*21.
        view=v.c[y0:y1,x0:x1]
        tint(view,skin,hull);tint(view,filament,core)
    tip=uv0
    if 0<=tip[0]<v.w and 0<=tip[1]<v.h:
        q=f32(tip[0],tip[1],np.linalg.norm(T))
        if v.visible(q,.5*r):
            scale=min(v.h*.032,max(.0015*v.h,v.f*r/(-T[2])))
            v.point(q,scale*1.1,4.9*en,core,1.,.7)
            v.point(q,scale*3.55,.22*en,hull,1.,.64)
            v.point(q,scale*6.1,.137*en,hull,.058,.71)
    if abs(dt)<.149:
        # Lens flare at the exact passing side, responsive to its depth.
        src=v.proj(f32(*mark['xyz']))
        if src[2]>5.:
            strength=gauss(dt,0,.053)*en*(.84 if idx in (0,3,6,9,14) else .42)
            v.point(src,.243*v.h,.050*strength,hull,1.2,.65)
            if idx in (3,5,9,11,14):
                v.point(src,.64*v.h,.0175*strength,hull,.024,.59)
def passing(v):
    for m in (opened() if v.s>50. else marks()):
        pulse(v,m)
