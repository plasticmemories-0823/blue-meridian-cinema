"""Sample the camera and main rigid transform over the actual Cycles shutter interval."""
from mathutils import Vector
from timing import *
from remap import clock
import optics,flight
import bpy
class Track:
    def __init__(self,o):
        self.o=o
        self.action=bpy.data.actions.new(name='Shutter '+o.name)
        self.slot=self.action.slots.new(o.id_type,o.name)
        layer=self.action.layers.new('Path')
        strip=layer.strips.new(type='KEYFRAME')
        bag=strip.channelbag(self.slot,ensure=True)
        self.ch=[]
        for prop in ('location','rotation_quaternion'):
            for i in range(len(getattr(o,prop))):
                cv=bag.fcurves.new(data_path=prop,index=i)
                cv.keyframe_points.add(3)
                for p in cv.keyframe_points:p.interpolation='LINEAR'
                self.ch.append(cv)
        self.anim=o.animation_data_create()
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
    def reset(self):
        self.root.detach();self.cam.detach()
        self.sc.render.use_motion_blur=False
    def apply(self,s,data):
        i=data['i']
        if i in (8,9) or (i==11 and 40.65<s<44.1):return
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
        if obj:self.root.expose(roots)
        self.cam.expose(cams)
        self.sc.render.use_motion_blur=True
        self.sc.render.motion_blur_position='CENTER'
        self.sc.render.motion_blur_shutter=self.duration*(.76 if i==11 and s<40.95 else 1.)
        self.sc.frame_set(11)
        bpy.context.view_layer.update()
        for name,src in [('base','root'),('cine.cam','camera')]:
            err=max(abs(u-v) for a,b in zip(self.R[name].matrix_world,data[src]) for u,v in zip(a,b))
            if err>.01:raise ValueError(('shutter move',s,name,err))
        data['shutter']=self.sc.render.motion_blur_shutter
