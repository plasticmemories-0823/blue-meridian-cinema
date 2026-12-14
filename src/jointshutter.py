"""Per-link mechanical exposure on the fast exterior action.
The plate in the middle of the shutter must stay on the approved blocking.
"""
import bpy,math
from remap import clock
class LinkExposure:
 def __init__(self,R,Track):
    import performance as act
    self.act=act
    self.parts=[]
    def link(o,*props):
        if o.animation_data is not None and o.animation_data.action is not None:
            raise RuntimeError(('Cannot substitute a live action',o.name))
        if any(item.o==o for item in self.parts):raise RuntimeError(('duplicate link',o.name))
        self.parts.append(Track(o,props))
    q='rotation_quaternion';de='delta_rotation_euler';loc='location'
    link(act.D['waist'],q)
    link(R['head'].parent,de)
    for side in ('R','L'):
        d=act.D[side]
        for name in ('upper','thigh','foot','wrist'):link(d[name],q)
        link(d['cap'],loc,q)
        link(d['stance'],loc,q)
        link(d['elbow'],de)
        for skirt in d['skirts']:link(skirt,de)
        wing=R['wing.'+side]
        link(wing,'rotation_euler')
        link(wing.parent,de)
        link(wing.parent.parent,de)
    self.R=R
    self.flip=[];self.braces=[]
    import choreography as mc
    lookup={}
    for label,o,path,index,expr in mc.tracks:
        if label!='brace':continue
        self.braces.append((o,path,index,expr))
        lookup.setdefault(o,set()).add(path)
    assert len(self.braces)==9
    self.flip=[Track(o,tuple(sorted(paths))) for o,paths in lookup.items()]
    self.center={}
 def reset(self):
    for t in self.parts+self.flip:t.detach()
    self.center={}
 def sample(self,s,d):
    import director,choreography as mc
    flick=1528<=round(s*24)<=1544
    parts=self.parts+self.flip if flick else self.parts
    start=[t.values() for t in parts]
    self.center={t.o:t.o.matrix_world.copy() for t in parts}
    positions=[]
    for dt in (-1.,1.,0.):
        if flick:
            u=director.brace(s*24.+dt)
            self.R['curve']['brace']=u
            for o,path,index,expression in self.braces:
                getattr(o,path)[index]=eval(expression,mc._SAFE,{'u':1.+u})
        self.act.pose(clock(s+dt/24.))
        positions.append([t.values() for t in parts])
    early,late,mid=positions
    d['brace_shutter']=len(self.braces) if flick else 0
    for t,a,b,c,ref in zip(parts,early,mid,late,start):
        if max(abs(x-y) for x,y in zip(b,ref))>.00003:raise RuntimeError(('Non deterministic channel',s,t.o.name))
        if 'rotation_quaternion' in t.props:
            for alt in (a,c):
                if sum(x*y for x,y in zip(b[-4:],alt[-4:]))<0:alt[-4:]=[-x for x in alt[-4:]]
        t.expose((a,b,c))
    d['link_shutter']=len(self.parts)
 def verify(self,d):
    if not self.center:return
    error=max(max(abs(x-y) for row_a,row_b in zip(o.matrix_world,mx) for x,y in zip(row_a,row_b)) for o,mx in self.center.items())
    if error>.012:raise RuntimeError(('link centre drift',error,d['s']))
    d['link_midpoint_error']=round(error,8)
