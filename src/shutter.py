"""Sample the camera and main rigid transform over the actual Cycles shutter interval."""
from mathutils import Vector
from timing import *
from remap import clock
import optics,flight
import bpy
class Track:
    def __init__(self,o,props=("location","rotation_quaternion")):
        self.props=props
        self.o=o
        self.action=bpy.data.actions.new(name='Shutter '+o.name)
        self.slot=self.action.slots.new(o.id_type,o.name)
        layer=self.action.layers.new('Path')
        strip=layer.strips.new(type='KEYFRAME')
        bag=strip.channelbag(self.slot,ensure=True)
        self.ch=[]
        for prop in self.props:
            for i in range(len(getattr(o,prop))):
                cv=bag.fcurves.new(data_path=prop,index=i)
                cv.keyframe_points.add(3)
                for p in cv.keyframe_points:p.interpolation='LINEAR'
                self.ch.append(cv)
        self.anim=o.animation_data_create()
    def values(self):return [v for p in self.props for v in getattr(self.o,p)]
    def detach(self):
        if self.anim.action:self.anim.action=None
    def expose(self,samples):
        for k,cv in enumerate(self.ch):
            cv.keyframe_points.foreach_set('co',(10.,samples[0][k],11.,samples[1][k],12.,samples[2][k]))
            cv.update()
        self.anim.action=self.action;self.anim.action_slot=self.slot
        self.action.update_tag()
class Shutter:
    def __init__(self,R,duration=.33):
        self.R=R;self.duration=duration
        self.root=Track(R['base']);self.cam=Track(R['cine.cam'])
        self.sc=bpy.context.scene
        self.links=None
    def reset(self):
        self.root.detach();self.cam.detach()
        if self.links:self.links.reset()
        self.sc.render.use_motion_blur=False
    def apply(self,s,data):
        i=data['i']
        if i==10 and 766.5<=24*s<=769.5:return
        if i in (8,9):return
        if i==11 and any(round(s*24) in (k-1,k) for k in (1201,1264,1336,1408,1498)):
            data['cut_edge']=True
            return
        if shot(clock(s-1/24))!=i or shot(clock(s+1/24))!=i:return
        roots=[];cams=[]
        for offset in (-1,0,1):
            t=clock(s+offset/24.)
            loc,q=flight.transform(t)
            if roots and sum(v*w for v,w in zip(roots[-1][3:],q))<0:q.negate()
            roots.append([*loc,*q])
            p,c=optics.shot_params(t,self.R)[:2]
            if cams and sum(v*w for v,w in zip(cams[-1][3:],c))<0:c.negate()
            cams.append([*p,*c])
        def amount(seq):return sum(abs(a-b) for a,b in zip(seq[0],seq[2]))
        obj=amount(roots)>.000001
        if not obj and amount(cams)<1.e-7:return
        if i==11 and 828<=round(s*24)<=1580:
            if not self.links:
                import jointshutter
                self.links=jointshutter.LinkExposure(self.R,Track)
            self.links.sample(s,data)
        if obj:self.root.expose(roots)
        self.cam.expose(cams)
        self.sc.render.use_motion_blur=True
        self.sc.render.motion_blur_position='CENTER'
        self.sc.render.motion_blur_shutter=self.duration*(.76 if i==11 and s<40.95 else 1.)
        if i==10:
            # Short exposure on the step, strong rails in flight and a
            # progressively shorter shutter as the suit outruns the camera.
            self.sc.render.motion_blur_shutter=k(s*24.,(650,.315),(746,.25),(765,.16),(769,.13),(778,.15),(781,.18),(786,.36),(792,.48),(796,.34),(804,.31),(826,.245))
        if i==11 and 827<=s*24<976:
            # Keep readable fingers and panels on rapid crossings.
            self.sc.render.motion_blur_shutter=k(24*s,(827,.23),(839,.17),(844,.235),(857,.154),(865,.233),(879,.156),(890,.242),(903,.167),(915,.238),(928,.169),(941,.24),(951,.184),(962,.221),(968,.179),(975,.221))
        if i==11 and s*24>969:
            self.sc.render.motion_blur_shutter=k(s*24.,(969,.18),(976,.154),(979,.131),(990,.128),(1017,.117),(1025,.11),(1038,.135),
                (1050,.155),(1070,.161),(1088,.151),(1100,.136),(1121,.14),(1132,.163),(1155,.20),(1190,.217),
                (1202,.184),(1224,.157),(1256,.178),(1270,.186),(1317,.145),(1324,.125),(1337,.173),
                (1427,.24),(1495,.198),(1506,.152),(1516,.115),(1528,.158),(1536,.115),(1539,.111),
                (1543,.16),(1554,.19),(1557,.104),(1560,.105),(1563,.145),(1578,.24))
        self.sc.frame_set(11)
        bpy.context.view_layer.update()
        for name,src in [('base','root'),('cine.cam','camera')]:
            err=max(abs(u-v) for a,b in zip(self.R[name].matrix_world,data[src]) for u,v in zip(a,b))
            if err>.01:raise ValueError(('shutter move',s,name,err))
        if self.links:self.links.verify(data)
        data['shutter']=self.sc.render.motion_blur_shutter
