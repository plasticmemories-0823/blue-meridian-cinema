"""S-07 | launch umbilicals and exhaust.
All moving effects evaluate from physical seconds, regardless of the render order.
World scale, pivots and release instants follow PLAN.md.  No frame handlers.
"""
import bpy
import numpy as np
from mathutils import Vector, Matrix
from math import sin, cos, pi, sqrt, exp, tan, radians, floor, tanh
from functools import lru_cache
import atelier as A

MECH = {}
JETS = []
WAKES = []
HOSES = []
PIECES = []
POINTS = []
CLOCK = []
REFERENCE = {}
_clock_next = None
_clock_current = 0.
ZAX = Vector((0, 0, 1))
YAX = Vector((0, 1, 0))
XAX = Vector((1, 0, 0))
FWD = np.array((0., 1., 0.))
UP = np.array((0., 0., 1.))
RIGHT = np.array((1., 0., 0.))
N = np.newaxis
TAU = 2*pi


def clamp(t):
    return max(0., min(t, 1.))


def smooth(a,b,t):
    x=clamp((t-a)/(b-a))
    return x*x*(3.-2.*x)


def unit(x,axis=-1):
    return x / np.maximum(np.linalg.norm(x,axis=axis,keepdims=True),1.e-8)


def visibility(o, on):
    if bool(o.hide_render)==bool(on):
        o.hide_render = not on
        o.hide_viewport = not on


def effect_only(o):
    o['film_keep']=1
    o.visible_shadow=False
    o.visible_diffuse=False
    o.visible_transmission=False
    o.visible_glossy=False
    o.visible_volume_scatter=False
    o.visible_camera=True
    return o


def data_mesh(label,faces,n,indices=None,materials=None,colors=False,curved=True):
    name='FX. '+label
    me=bpy.data.meshes.new(name)
    me.from_pydata(np.zeros((n,3),dtype='f').tolist(),[],faces)
    for m in materials: me.materials.append(MECH[m] if isinstance(m,str) else m)
    if indices is not None: me.polygons.foreach_set('material_index',np.asarray(indices,'i'))
    if curved: me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    if colors:me.color_attributes.new(name='flux',type='FLOAT_COLOR',domain='POINT')
    o=A.obj(name,None,me,(0,0,0))
    o['film_keep']=1
    if colors:effect_only(o)
    return o


def update_mesh(o,verts,c=None):
    me=o.data
    me.vertices.foreach_set('co',np.asarray(verts,dtype='f').ravel())
    if c is not None:
        me.color_attributes['flux'].data.foreach_set('color',np.asarray(c,dtype='f').ravel())
    me.update()


def simple_mat(key,albedo,metal=.45,rough=.28,emit=None):
    m=bpy.data.materials.new('S07_D '+key)
    m.diffuse_color=(*albedo,1.)
    g=m.node_tree
    if g is None:m.use_nodes=True;g=m.node_tree
    bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    for what,val in [('Base Color',(*albedo,1.)),('Metallic',metal),('Roughness',rough)]:
        bs.inputs[what].default_value=val
    if emit:
        bs.inputs['Emission Color'].default_value=(*emit[:3],1.)
        bs.inputs['Emission Strength'].default_value=emit[-1]
        m.cycles.emission_sampling='NONE'
    MECH[key]=m
    return m


def plasma_shader(key,grain=0,add=True,facing=0):
    """Link a floating-point emission field, avoiding alpha-dicing noise on fine trails."""
    m=bpy.data.materials.new('S07_J '+key)
    m.diffuse_color=(.03,.37,1.,1.)
    if m.node_tree is None: m.use_nodes=True
    g=m.node_tree;g.nodes.clear()
    m.cycles.emission_sampling='NONE'
    def new(what,x,y):
        o=g.nodes.new(what)
        o.location=(x,y)
        return o
    connect=g.links.new
    attr=new('ShaderNodeAttribute',-750,330);attr.attribute_name='flux'
    src=attr.outputs['Color']
    mul=None
    if grain:
        # Synchronized advection.  Each beam has a different phase embedded in the mesh.
        ca=new('ShaderNodeAttribute',-1240,-280)
        ca.attribute_name='flow'
        scroll=new('ShaderNodeVectorMath',-990,-280);scroll.operation='ADD'
        connect(ca.outputs['Vector'],scroll.inputs[0])
        CLOCK.append((scroll.inputs[1],grain))
        tex=new('ShaderNodeTexNoise',-770,-250)
        tex.noise_dimensions='3D'
        tex.inputs['Scale'].default_value=1.
        tex.inputs['Detail'].default_value=3.35
        tex.inputs['Roughness'].default_value=.56
        tex.inputs['Distortion'].default_value=.38
        connect(scroll.outputs[0],tex.inputs['Vector'])
        remap=new('ShaderNodeMapRange',-480,-240)
        remap.clamp=True
        for i,val in enumerate((.24,.775,0. if grain==3 else .14,1.75)):
            remap.inputs[i+1].default_value=val
        connect(tex.outputs['Fac'],remap.inputs[0])
        mul=remap.outputs[0]
    if facing:
        geo=new('ShaderNodeNewGeometry',-1170,100)
        dot=new('ShaderNodeVectorMath',-965,100);dot.operation='DOT_PRODUCT'
        connect(geo.outputs['Normal'],dot.inputs[0])
        connect(geo.outputs['Incoming'],dot.inputs[1])
        absolute=new('ShaderNodeMath',-746,103);absolute.operation='ABSOLUTE'
        connect(dot.outputs['Value'],absolute.inputs[0])
        pow_=new('ShaderNodeMath',-485,56);pow_.operation='POWER'
        connect(absolute.outputs[0],pow_.inputs[0]);pow_.inputs[1].default_value=facing
        fill=new('ShaderNodeMath',-248,60);fill.operation='MULTIPLY_ADD'
        connect(pow_.outputs[0],fill.inputs[0]);fill.inputs[1].default_value=.955
        fill.inputs[2].default_value=.045
        if mul is not None:
            times=new('ShaderNodeMath',-30,-7);times.operation='MULTIPLY'
            connect(mul,times.inputs[0]);connect(fill.outputs[0],times.inputs[1]);mul=times.outputs[0]
        else: mul=fill.outputs[0]
    emission=new('ShaderNodeEmission',220,230)
    connect(src,emission.inputs['Color'])
    if mul is not None: connect(mul,emission.inputs['Strength'])
    if add:
        addnode=new('ShaderNodeAddShader',492,190)
        transparent=new('ShaderNodeBsdfTransparent',220,-80)
        connect(emission.outputs[0],addnode.inputs[0]);connect(transparent.outputs[0],addnode.inputs[1])
        shader=addnode.outputs[0]
    else:shader=emission.outputs[0]
    out=new('ShaderNodeOutputMaterial',747,190); connect(shader,out.inputs['Surface'])
    MECH[key]=m
    return m


def palette():
    simple_mat('carbon',(.008,.013,.020),.15,.46)
    simple_mat('braid',(.026,.039,.050),.34,.44)
    simple_mat('black',(.042,.056,.073),.83,.29)
    simple_mat('ti',(.281,.324,.382),.89,.26)
    simple_mat('silver',(.52,.623,.7),.93,.18)
    simple_mat('ceramic',(.72,.755,.777),.36,.254)
    simple_mat('shadow',(.105,.145,.221),.69,.32)
    simple_mat('bronze',(.42,.229,.101),.85,.25)
    simple_mat('navy',(.021,.034,.085),.70,.226)
    simple_mat('hose',(.16,.032,.015),.20,.484)
    simple_mat('vermillion',(.692,.088,.019),.26,.354)
    simple_mat('orange',(.813,.298,.082),.54,.27)
    simple_mat('tracker',(.253,.038,.005),.36,.26,(1.,.241,.042,2.9))
    simple_mat('blue',(.026,.155,.429),.68,.213)
    plasma_shader('discharge',1,True,1.25)
    plasma_shader('fringe',2,True,2.4)
    plasma_shader('mist',3,True,1.75)
    plasma_shader('spark')
    plasma_shader('burner',0,False)


class Lathe:
    """Concatenate closed, sectioned parts while preserving mechanical steps and silhouette."""
    def __init__(self):
        self.p=[];self.f=[];self.ids=[];self.slots=[]
    def slot(self,k):
        if k not in self.slots:self.slots.append(k)
        return self.slots.index(k)
    def mesh(self,label,parent,position=(0,0,0),q=None):
        m=bpy.data.meshes.new(label)
        m.from_pydata(self.p,[],self.f)
        for k in self.slots:m.materials.append(MECH[k])
        m.polygons.foreach_set('material_index',np.asarray(self.ids,'i'))
        m.update()
        o=A.obj(A.seq(label),parent,m,position)
        if q is not None:o.rotation_euler=q.to_euler()
        return o
    def turn(self,rows,n=40,segments=None,center=(0.,0.),angle=0):
        """Closed (radius, height, material) sweep with optional interrupted panels."""
        sl=[self.slot(k) for _,_,k in rows]
        if segments is None:segments=[(0,2*pi)]
        for start,end in segments:
            solid=(abs(end-start-TAU)<1.e-6)
            k=len(self.p); count=n if solid else n+1; h=len(rows)
            for i in range(count):
                a=angle+start+(end-start)*i/n
                self.p.extend((center[0]+r*cos(a),center[1]+r*sin(a),z) for r,z,_ in rows)
            for i in range(n):
                j=(i+1)%count
                for q in range(h):
                    nq=(q+1)%h
                    self.f.append((k+i*h+q,k+j*h+q,k+j*h+nq,k+i*h+nq))
                    self.ids.append(sl[q])
            if not solid:
                self.f.extend([list(range(k,k+h)),list(range(k+n*h,k+n*h+h))[::-1]])
                self.ids.extend((sl[0],sl[0]))
    def ring(self,a,b,ro,ri,mat='ti',edge=.13,n=32,**kw):
        edge=max(0.,min(edge,.43*(ro-ri),.43*(b-a)))
        if edge:
            self.turn([(ri+edge,a,mat),(ro-edge,a,mat),(ro,a+edge,mat),
                       (ro,b-edge,mat),(ro-edge,b,mat),(ri+edge,b,mat),
                       (ri,b-edge,mat),(ri,a+edge,mat)],n=n,**kw)
        else: self.turn([(ri,a,mat),(ro,a,mat),(ro,b,mat),(ri,b,mat)],n=n,**kw)
    def solid(self,a,b,r,mat,n=12,center=(0,0)):
        q=len(self.p); x,y=center
        self.p.extend((x+r*cos(i*TAU/n),y+r*sin(i*TAU/n),z) for z in (a,b) for i in range(n))
        self.f.extend([(q+i,q+(i+1)%n,q+n+(i+1)%n,q+n+i) for i in range(n)])
        self.f.extend([list(range(q,q+n))[::-1],list(range(q+n,q+2*n))])
        self.ids.extend([self.slot(mat)]*(n+2))
    def bolts(self,h,axis,r,count=8,mat='silver',offset=0):
        for i in range(count):
            a=offset+TAU*i/count
            c=(axis*cos(a),axis*sin(a))
            self.solid(h-r*.29,h+r*.21,r,mat,8,c)
            self.solid(h+r*.21,h+r*.32,r*.49,'carbon',6,c)


def segs(n,ratio=1,bias=0):
    return [((i+bias)*TAU/n,(i+bias+ratio)*TAU/n) for i in range(n)]


def light(label,parent,pos,col,sz,power=0):
    d=bpy.data.lights.new(label,'POINT')
    d.color=col;d.energy=power;d.shadow_soft_size=sz
    return A.obj(A.seq(label),parent,d,pos)


def disk(n, label, parent, rings, z):
    """Opaque plasma bed.  Flux per ring preserves the shadowed iris before ignition."""
    verts=[(0,0,z)]
    for r,dh in rings:
        verts.extend((cos(i*TAU/n)*r,sin(i*TAU/n)*r,z+dh) for i in range(n))
    f=[(0,i+1,1+(i+1)%n) for i in range(n)]
    f.extend(tuple(1+k*n+x for x in (j,n+j,n+(j+1)%n,(j+1)%n))
          for k in range(len(rings)-1) for j in range(n))
    o=data_mesh(label,f,len(verts),materials=['burner'],colors=True)
    o.parent=parent
    o.data.vertices.foreach_set('co',np.asarray(verts,dtype='f').ravel());o.data.update()
    return o


def gimbal(parent,side,tier):
    """Paired rectangular attachment shoe, segmented ceramic lip and recessed iridium liner."""
    high=tier==0
    radius=17.2 if high else 14.95
    v=216. if high else 358.
    s=side
    rear=26.2
    xy=[(-.9,-1.18),(-1.07,-.71),(-1.07,.57),(-.76,1.20),
        (.76,1.20),(1.07,.57),(1.07,-.71),(.90,-1.18)]
    a=(s*(.05 if high else .085),1.,-.135 if high else -.253)
    step=Vector(a).normalized().to_track_quat('Z','Y')
    pivot=Vector((0,rear,393.-v))
    A.face('DE shoe',parent,[(x*radius,393.-v+y*radius) for x,y in xy],rear-2,9.,MECH['navy'],.51)
    A.face('insulator',parent,[(x*radius*.95,393.-v+y*radius*.947) for x,y in xy],rear+6.3,1.72,MECH['shadow'],.28)
    h=A.group('Dorsal vane',parent,pivot)
    h.rotation_euler=step.to_euler()
    scale=radius/16.
    m=Lathe()
    m.solid(5,13.18,14.35,'carbon',32)
    m.ring(6.45,12,17.25,10.5,'black',.47,n=12,angle=pi/12)
    m.ring(11.86,12.58,17.04,13.13,'ti',.16,n=12,angle=pi/12)
    m.ring(12.21,13.82,14.7,11.8,'black')
    m.bolts(12.58,15.62,.66,12,'ti')
    m.ring(8.9,14.75,17.56,16.26,'ceramic',.22,5,segments=segs(4,.8,.11))
    m.ring(12.69,14.91,14.35,13.52,'blue',.12)
    m.ring(13.12,15.35,12.98,9.87,'ti',.18)
    m.turn([(9.1,12.15,'black'),(10.56,12.15,'bronze'),(11.05,15.22,'black'),
            (12.06,17.88,'ti'),(12.91,22.1,'silver'),(12.86,22.83,'ti'),
            (11.1,22.77,'carbon'),(9.66,16.92,'black')],48)
    m.ring(17.46,19.51,12.28,11.62,'bronze')
    m.ring(18.15,19.12,12.68,11.8,'ti')
    m.turn([(12.35,15.8,'shadow'),(13.46,15.72,'navy'),(14.52,20.09,'ti'),
            (13.2,23.26,'silver'),(12.75,23.26,'black'),(12.77,21.59,'black')],
           2,segs(16,.86))
    m.ring(19.74,22.96,11.35,10.56,'ceramic',.16,n=44)
    m.ring(18.88,20.21,10.61,9.77,'ti')
    m.ring(16.10,18.87,10.15,9.31,'black')
    m.ring(14.21,16.35,9.84,8.08,'bronze')
    m.ring(12.66,14.93,8.36,7.15,'ti')
    m.ring(13.08,14.97,7.25,6.9,'silver')
    m.mesh('DE • Iris',h)
    h.scale=(scale,scale,scale)
    return h



def quads(blocks,rows,width):
    return [(j+i,j+(i+1)%width,j+width+(i+1)%width,j+width+i)
            for k in range(blocks)
            for j in range(k*rows*width,(k*rows+rows-1)*width,width)
            for i in range(width)]


def gradient(points,data):
    return np.stack([np.interp(points,data[:,0],data[:,k]) for k in range(1,4)],axis=-1)


@lru_cache(maxsize=160)
def _station_frame(t):
    """The last flying frame is 969. Follow the film clock through the hold."""
    if t<57.5:return None
    import remap
    f=round(remap.real(t)*24.,5)
    return f if f>969. else None

def _catch(f,stamp,width):
    return exp(-.5*((f-stamp)/width)**2)

@lru_cache(maxsize=96)
def _station_pressure(frame,side,tier):
    """Valve commands in zero-based film frames, ordered upper, lower, inner."""
    f=frame-(.0,.19,.36)[tier]
    idle=(.044,.037,.027)[tier]*(1.+.034*sin(.147*f+.63*side)+.021*cos(.243*f+1.21*tier))
    trim=0.
    if frame<1043.:
        # Stop the climb on the lower row, then two short catches under load.
        # Pressure drops just before the horn opens. No travelling shock front.
        idle*=1.-.29*_catch(f,1018.45,1.47)
        down=.064*_catch(f,977.85,1.34)+.018*_catch(f,981.9,1.98)
        load=(.037+.004*side)*_catch(f,991.9,1.57)+(.046-.004*side)*_catch(f,1008.9,1.69)
        trim+=down*(.38,1.1,1.27)[tier]+load*(.80,.72,1.12)[tier]
        # The charge breaks on 1021 itself, with an asymmetrically fast attack.
        strike=.088*_catch(frame,1021.,.42 if frame<1021. else 1.32+.16*tier)
        trim+=(strike+.017*_catch(f,1025.4,2.24))*(.86,.85,1.12)[tier]
    if 1033.<frame<1178.:
        # A small opposing couple travels down the frame with the armour release.
        shoulders=(.018-.006*side)*_catch(f,1048.,2.18)+.015*_catch(f,1060.,2.6)
        waist=(.013+.004*side)*_catch(f,1072.,2.12)+.014*_catch(f,1085.,2.3)
        knee=(.014-.003*side)*_catch(f,1100.,2.15)+.012*_catch(f,1124.,1.84)
        legs=.032*_catch(f,1130.,2.52)+.018*_catch(f,1137.,1.71)
        wings=.015*_catch(f,1145.+.67*side,2.08)+(.022+.006*side)*_catch(f,1154.8,2.62)
        trim+=shoulders*(1.,.55,.38)[tier]+waist*(.62,.88,.95)[tier]
        trim+=(knee+legs)*(.39,.71,1.14)[tier]+wings*(.95,.79,.24)[tier]
    if 1156.<=frame<1440.:
        # Let the chain and left hand own the light. Two local jets trade sides
        # in the subsequent rear close-up, then return to a steady hero pose.
        idle*=1.-.12*smooth(1190.,1205.,f)*(1.-smooth(1320.,1336.,f))
        trim+=(.006+.003*side)*_catch(f,1321.,2.51)*(.31,.49,1.)[tier]
        rear=(.021+.013*side)*_catch(f,1353.,2.32)+(.022-.014*side)*_catch(f,1386.,2.11)
        trim+=rear*(.88,1.,.17)[tier]
    if frame>=1498.:
        # The right arm rises past the eyes, braces overhead, whips once and
        # locks. Opposing valves trade sides before the pose is held.
        lift=(.011-.005*side)*_catch(f,1514.,2.88)
        brace=.010*_catch(f,1526.7,2.53)
        sweep=(.023+.018*side)*_catch(f,1536.8,1.99)
        seat=(.019-.013*side)*_catch(f,1541.9,1.28)
        trim+=(lift+brace+sweep+seat)*(.72,.49,1.05)[tier]
        # Catch recoil in place. Do not anticipate the beam or relight the wake.
        if frame>=1558.:
            recoil=.028*_catch(f,1559.55,1.62)+.007*_catch(f,1565.4,2.22)
            trim+=recoil*(.39,.82,1.11)[tier]
    return idle+trim

@lru_cache(maxsize=1)
def _brake_pressure():
    import remap
    return _opening_pressure(remap.clock(969./24.))

def hot(t):
    """Valve chirp and launch, then first pursuit and the change to trim power."""
    frame=_station_frame(t)
    if frame is not None:
        w=smooth(969.,976.,frame)
        return (1.-w)*_brake_pressure()+w*_station_pressure(frame,0,0)
    return _opening_pressure(t)

def _opening_pressure(t):
    if t<37.4:return 0.
    if t<41.50:
        return (.018+.022*smooth(37.4,37.63,t) + .022*exp(-((t-37.55)/.076)**2)+
                .081*smooth(37.58,40.67,t)-.085*smooth(40.75,41.28,t)+.008*smooth(41.33,41.5,t))
    if t<45.5:
        return (.965+.925*exp(-((t-41.565)/.123)**2)+.09*(1.-smooth(41.6,42.1,t))+
                .3*smooth(41.89,42.36,t)-.30*smooth(43.86,45.49,t))
    return (1.09+.485*exp(-((t-41.58)/.168)**2)-.125*smooth(42.4,44.85,t)-
            .30*smooth(45.5,46.2,t)+.145*sin((t-46.1)*2.86)*smooth(45.65,46.32,t)*(1.-smooth(56.5,58.5,t))-
            .453*smooth(57.1,59.52,t)-.121*smooth(59.85,61.83,t)+
            .29*smooth(61.94,63.08,t))


# Linear emission before camera response. Core, shear layer and outer entrainment are distinct.
_SPECTRA=np.array([
    [[0.,6.92,18.6,23.7],[.024,6.6,15.7,21.7],[.115,2.2,7.27,12.74],[.224,.69,4.03,10.2],
     [.44,.17,2.35,6.57],[.74,.061,.88,3.4],[.86,.014,.23,1.76],[1.,0.,0.,0.]],
    [[0.,.985,5.27,10.41],[.02,.486,3.22,8.74],[.12,.12,1.4,5.47],[.235,.021,.701,3.9],
     [.44,.013,.267,2.07],[.65,.006,.145,.678],[.81,0.,.052,.227],[1.,0.,0.,0.]],
    [[0.,.28,.624,2.05],[.015,.125,.59,2.3],[.09,.041,.36,1.82],[.265,.011,.145,.924],
     [.43,.004,.092,.534],[.6,.003,.039,.252],[.8,0.,.011,.092],[1.,0.,0.,0.]]])


# Flight deck commands in zero-based film frames. Sign is the *reaction* of the
# chassis on screen: +X is right and +Z is up. A kick loads the opposite bell.
# The quick corrections anticipate a change of direction, not a change of shot.
_STROKES=(
    # centre, duration (sigma), lateral, vertical, surge
    (832.6,2.5,-1., .68,.86), (839.4,2.1,-.48,.13,.22),
    (847.9,3.1, .99,-.64,.96), (855.7,2.4,.46,-.15,.63),
    (867.6,2.9,-.95,.31,.83), (875.3,3.4,-.69,-.32,.97),
    (885.8,2.5,-.21,-.78,.34), (894.2,3.2,.98,.34,.91),
    (902.7,3.8, .51,.91,.94), (910.4,2.5,.24,.34,.29),
    (917.3,3.2,-.98,-.61,.90), (925.4,3.5,-.68,-.40,.91),
    (936.0,2.9,-.33,-.18,.32), (943.4,3.7,.92,.25,.95),
    (951.4,2.8, .31,.31,.40), (960.1,2.1,-.33,-.89,.52),
    (965.2,2.5,-.18,-.57,.17), (970.2,2.9,.21,.94,.57),
    (978.0,3.6,-.06,-.23,.15))

@lru_cache(maxsize=224)
def _maneuver_sample(frame):
    """A thrust mix sampled from the current camera-independent flight spline."""
    import timing,remap
    u=frame+1.2
    def mark(f):
        t=remap.clock(max(827.,f)/24.)
        if f<=969.:return timing.lunge(t)
        # The last five steering commands look up to 4.7 frames past the cut.
        # Through 973.7 the original pursuit was entirely on the evasion spline.
        # Keep that derivative isolated from the new director.body gesture.
        import evade
        return evade.travel(24.*remap.real(t),(0.,)*6)
    # Centred samples smooth out individual hard poses without adding render state.
    a,b,c=mark(u-3.5),mark(u),mark(u+3.5)
    vx=tanh((c[0]-a[0])/430.)
    vz=tanh((c[2]-a[2])/285.)
    acc_x=tanh((a[0]+c[0]-2.*b[0])/101.)
    acc_z=tanh((a[2]+c[2]-2.*b[2])/68.)
    roll=tanh((c[4]-a[4])/42.)
    x=z=push=0.
    for f,width,lateral,lift,kick in _STROKES:
        if abs(frame-f)>4.*width:continue
        bump=exp(-.5*((frame-f)/width)**2)
        x+=lateral*bump
        z+=lift*bump
        push+=kick*bump
    turn=max(-1.,min(1.,.66*x+.34*acc_x+.115*roll))
    lift=max(-1.,min(1.,.72*z+.43*acc_z))
    work=clamp(.76*push+.14*abs(roll)+.16*max(abs(acc_x),abs(acc_z)))
    brake=smooth(957.,964.,frame)*(1.-smooth(968.5,978.,frame))
    envelope=smooth(827.,832.,frame)
    return envelope,turn,lift,work,brake,vx,vz,roll

def _maneuver_mix(f):
    """Continuous subframe response. Sampled once for each historical exhaust parcel."""
    i=floor(f); q=f-i
    sample=_maneuver_sample
    a=sample(i)
    if q<1.e-7:return a
    b=sample(i+1)
    return tuple(x+(y-x)*q for x,y in zip(a,b))

def _drive_frame(t):
    if not 45.5<t<61.:return None
    import remap
    f=round(remap.real(t)*24.,5)
    return f if 827.<f<=969. else None

def _burn(side,tier,frame):
    e,turn,lift,work,brake,vx,vz,roll=_maneuver_mix(frame-(0.,.62,1.02)[tier])
    thrust=-side*turn
    pitch=(-.155,.155,.366)[tier]*lift
    trim=thrust*(.465,.393,.14)[tier]+pitch+side*roll*(.058,-.062,.013)[tier]
    reaction=clamp(.82*work+.39*max(0.,trim))
    main=.845+.205*work+.056*abs(vx)-.33*brake
    if tier==2:main=.736+.18*work+.49*brake
    scale=max(.34,min(1.52,main+trim))
    extension=.901+.17*reaction+.10*abs(vx)+.17*trim
    extension+=(.21 if tier==2 else -.43)*brake
    return (1.+e*(scale-1.),1.+e*(extension-1.),e*reaction,e*brake,e*trim)

@lru_cache(maxsize=12)
def _wake_samples(frame):
    # Record power at the time *each point* left the nozzle. A thrust reversal
    # sends a travelling knot through the old arc instead of flashing the whole tail.
    seconds=.815
    return np.array([_maneuver_mix(float(k)) for k in frame-Wake.U*(seconds*24.)])

class ExhaustPath:
    """From the actual bell axis into the slipstream. All calculations are in
    nozzle space, so the Mach cells, pressure fronts and particles stay attached.
    Parallel transport of the cross sections prevents flattening in a steep turn.
    """
    def __init__(self,torch,t,world):
        import rail, remap
        f=remap.real(t)*24.
        self.f=f
        self.velocity=(rail.distance(f+.5)-rail.distance(f-.5))/899.
        s=torch.s
        self.speed=smooth(0.,1.,self.velocity)
        self.pulse=exp(-((f-767.7)/1.05)**2) if f>=766.999 else 0.
        self.turn=32. if torch.aux else (54. if torch.tier==0 else 48.)
        # Ejected material follows the launch axis and the ship's climbing run.
        # Very small outboard spacing splits the four luminous cores in projection.
        spread=(.019 if torch.aux else .072+.015*torch.tier)*(1.-.48*self.speed)
        elevation=(-.063 if torch.aux else (.014 if torch.tier==0 else -.014))
        if not torch.aux:
            # During the pitch step, the main pair provide a downward reaction
            # to the lift-off. The stream levels again as ram speed takes over.
            unload=smooth(768.5,769.,f)*(1.-smooth(781.,788.,f))
            self.turn+=(32.-self.turn)*unload
            spread*=1.-.53*unload
            elevation-=(.235 if torch.tier==0 else .167)*unload
        vector=Vector((s*spread+.009*self.speed,1.,elevation-.052*self.speed)).normalized()
        local=np.array(world.to_quaternion().inverted()@vector)
        self.d=unit(UP+(local-UP)*smooth(41.33,41.5,t))
    def evaluate(self,z):
        s=np.maximum(0.,np.asarray(z))[...,None]
        progress=1.-np.exp(-s/self.turn)
        centre=s*self.d+self.turn*progress*(UP-self.d)
        tangent=unit(UP+progress*(self.d-UP))
        return centre,tangent
    @staticmethod
    def rotate(v,tangent):
        # Minimal rotation from the bell's +Z normal to the local streamline tangent.
        p=(v[...,0]*tangent[...,0]+v[...,1]*tangent[...,1])[...,None]
        return v-(tangent+UP)*(p/(1.+tangent[...,2:3]))


class Torch:
    """A family of axially convected shock cells, ragged entrainment and particles."""
    def __init__(self,pivot,side,tier,seed):
        self.p=pivot
        self.s=side
        self.tier=tier
        self.aux=tier==2
        self.scale=.55 if self.aux else (1. if tier==0 else .8)
        self.phase=seed*2.713
        self.delay=0 if tier==0 else .034 if tier==1 else .09
        self.origin=14.01 if self.aux else 22.84
        self.diameter=7.8 if self.aux else 10.31
        layers=2 if self.aux else 3
        self.rows=rows=58 if self.aux else 83
        self.width=w=14 if self.aux else 20
        self.layers=layers
        label=('Primary' if tier==0 else 'Vector' if tier==1 else 'Inner')+(' L' if side>0 else ' R')
        self.label=label
        self.socket=disk(28,label+' / plasma bed',pivot,[(.42*self.diameter,.45),(.66*self.diameter,.55),(.86*self.diameter,.28),(.993*self.diameter,.02)],self.origin-1.8)
        self.socket_flux=np.ones((113,4),dtype='f')
        self.socket_base=np.repeat(np.array([(2.65,4.48,4.78),(1.55,4.08,6.32),(.42,2.86,6.28),
                      (.14,1.05,5.14),(.01,.17,1.24)]),[1,28,28,28,28],axis=0)
        self.ring=light(label+' / throat',pivot,(0,0,self.origin+14),(.044,.406,1.),13)
        self.ward=None if self.aux else light(label+' / wash',pivot,(0,0,self.origin+135),(.023,.205,1.),59)
        ids=np.repeat([0,0,1][:layers],(rows-1)*w)
        self.field=data_mesh(label+' / flow',quads(layers,rows,w),w*rows*layers,ids,['discharge','fringe'],True)
        self.field.parent=pivot
        self.jitter=np.random.default_rng(87765+seed)
        self.axis=np.array([0.,0.,1.])
        theta=self.theta=np.tile(np.arange(w)*TAU/w,(layers,rows,1))
        f=self.f=np.tile((np.linspace(0.,1.,rows)**1.35)[None,:,None],(layers,1,w))
        self.k=k=np.arange(layers)[:,None,None].astype(float)
        self.color=np.stack([gradient(y,m) for y,m in zip(f,_SPECTRA[:layers])])
        self.emi=np.ones((*self.color.shape[:-1],4),dtype='f')
        self.ring_vectors=np.stack((np.cos(theta),np.sin(theta),np.zeros_like(theta)),axis=-1)
        self.dir=np.zeros((layers,rows,w,3))
        self.flows=(self.ring_vectors*(1.+k*.95)[...,N])
        self.flows[:,:, :,0]+=self.phase
        self.flows[:,:,:,2]=(f*(6.0+7.*k)+seed*3.92)
        self.field.data.attributes.new('flow','FLOAT_VECTOR','POINT').data.foreach_set('vector',self.flows.astype('f').ravel())
        self.L=np.array([.821,1.,.952])[:layers,None,None]
        self.envelope=(np.array([.79,1.02,1.14])[:layers,None,None]+
                       np.array([.27,1.236,2.62])[:layers,None,None]*(1.-np.exp(-f*9.)))*(1.-.974*f**1.62)
        self.strong=(1.+k)*f**1.138
        self.radial=self.envelope*self.diameter
        self.particles=StreakCloud(label,seed,22 if self.aux else 50,4,pivot)
        self._vis=None
        self.axis_at=(0.,0.,1.)
        # Pressure shell from a single steep power increase.
        self.wave=None
        if not self.aux:
            self.wave=data_mesh(label+' / ring',quads(1,8,50),400,materials=['fringe'],colors=True)
            self.wave.parent=pivot
            ao=np.arange(50)[N,:]*TAU/50
            self.pulseDir=np.stack((np.cos(ao),np.sin(ao),np.zeros_like(ao)),axis=-1)
            self.wave.data.attributes.new('flow','FLOAT_VECTOR','POINT').data.foreach_set('vector',
                np.tile(self.pulseDir*6.,(8,1,1)).astype('f').ravel())
            self.pulseRad=np.linspace(-1.,1.,8)[:,None]
            self.pulseColor=np.ones((8,50,4),dtype='f')
        JETS.append(self)
        self.set_active(False)
    def set_active(self,state):
        if self._vis==state:return
        self._vis=state
        for x in (self.field,self.ring,self.ward,self.socket,self.particles.o,self.wave):
            if x:visibility(x,state)
    def pose(self,t):
        phi=self.phase
        station=_station_frame(t)
        trim_level=smooth(969.,976.,station) if station is not None else 0.
        self.evasion=_drive_frame(t)
        if station is None:
            boost=hot(t-self.delay*(1.-smooth(40.8,41.42,t)))
        else:
            # Bleed off the six individual final braking pressures without
            # replaying the former chase or sampling its future trajectory.
            boost=_brake_pressure()
            if trim_level<1.:self.evasion=969.
        if self.evasion is not None:
            throttle,stretch,accent,brake,trim=_burn(self.s,self.tier,self.evasion)
            boost*=throttle
        if station is not None:
            boost=(1.-trim_level)*boost+trim_level*_station_pressure(station,self.s,self.tier)
        w=self.p.matrix_world
        origin=w@Vector((0.,0.,self.origin))
        axis=(w.to_3x3()@ZAX).normalized()
        POINTS.append((tuple(origin),tuple(axis),boost))
        self.set_active(boost>1.e-6)
        if boost<=1.e-6: return
        self.axis_at=axis
        now=_clock_current
        rail=ExhaustPath(self,t,w) if t<45.5 else None
        flutter=1.+.053*sin(now*36.+phi)+.043*cos(now*17.5+phi*.72)+.026*sin(now*64.+phi*1.1)
        if trim_level:
            # Small irregular shimmer at the lip. Avoid posing as another launch.
            flutter=1.+(flutter-1.)*(1.-.78*trim_level)
        scale=boost*flutter
        rise=.41+.59*smooth(37.4,37.58,t)
        ignition=rail.pulse if rail else exp(-((t-41.548)/.09)**2)
        self.socket_flux[:,:3]=self.socket_base*(rise*.59+scale*2.4+ignition*2.4)
        if trim_level:self.socket_flux[:,:3]*=1.-.60*trim_level
        # The chorus accent lives at the lip, without a launch light or wave.
        flash=0.
        if station is not None and 1020.<=station<1028.:
            flash=.65*_catch(station,1021.,.4 if station<1021. else 1.27)
            self.socket_flux[:,:3]*=1.+flash
        self.socket.data.color_attributes['flux'].data.foreach_set('color',self.socket_flux.ravel())
        self.socket.data.update()
        self.ring.data.energy=(17500*scale+2300*rise+41800*ignition)*self.scale
        if trim_level:self.ring.data.energy*=1.-.76*trim_level
        if self.ward:
            self.ward.data.energy=(134000*scale**1.25+(548000 if rail else 245000)*ignition)*self.scale
            if trim_level:self.ward.data.energy*=1.-.94*trim_level
            span=26.+92.*min(1.,boost)
            if rail:self.ward.location=UP*self.origin+rail.evaluate(span)[0]
            else:self.ward.location=(0.,0.,self.origin+span)
        # During the hold a short visible jet curls away from the hot metal.
        # The full stream does not extend instantly to infinity: a front sweeps down the bay.
        steady=(1.-.51*smooth(53.,60.,t))
        full_length=1004 if self.tier==0 else (863 if self.tier==1 else 386)
        envelope=(.46*min(.24,boost)+(.66 if not self.aux else .58)*boost**.82)*(1.-.26*smooth(42.0,43.5,t))
        start=41.50
        length_pre=full_length*(.023*rise+.71*min(.24,boost)**1.1)
        length_peak=full_length*min(1.07,envelope)*steady
        length=length_pre if t<41.5 else min(length_peak,.104*full_length+max(0.,t-start+.025)*6100.)
        if not rail:
            length=length_peak*(1.-.40*smooth(58.,61.,t)+.34*smooth(65.,67.,t))
            if self.evasion is not None:length*=stretch
            if self.aux:length=min(length,300.)
        elif t<41.5:
            # Small pilots never grow into full lances before the hard ignition.
            length=full_length*(.020*rise+.59*boost**.91)
        else:
            front=490.+392.*max(0.,rail.f-767.)
            launch=.855+.188*ignition+1.41*rail.velocity
            length=min(front,launch*full_length)
            if self.aux:length=min(length,188.+118.*rail.speed)
        if trim_level:
            # The projected jet stays close to the lip. Its idle length is about
            # one nozzle diameter, and only the brief attitude catches extend it.
            trim_length=(10.+286.*min(boost,.101))*(.98,.91,.62)[self.tier]
            length+=(trim_length-length)*trim_level
        if trim_level:
            ripple=(.047*sin(now*11.1+phi)+.023*cos(now*16.8+phi))*(1.-.69*trim_level)
            length=length*(1.+ripple)+.12
        else:
            length=length*(1.+.047*sin(now*11.1+phi)+.023*cos(now*16.8+phi))+.12
        power=(.82*scale**.63+.116*rise+.89*ignition)
        power*=.65 if self.aux else 1.
        if trim_level:power*=1.-.45*trim_level
        if rail:
            if t<41.5:power*=.83
            else:power*=1.12+.67*ignition+.13*rail.speed
        # Cascade direction toward the wake, preserving the bell axis at the throat.
        local=w.to_quaternion().inverted()@YAX
        local.normalize()
        drift=np.array(tuple(local),dtype=float)
        drift[2]=0.
        if self.aux: drift*=.96
        else:drift*=.74+.18*smooth(44.,46.,t)
        # In the tracking shots, drift rolls across the exhaust as the body side-slips.
        if t>45.5:
            drift[0]+=.325*sin((t-46.3)*pi/2.15)*smooth(45.5,46.84,t)*(1.-smooth(56.5,59.5,t))
            drift[1]+=.11*cos((t-47.25)*pi/2.15)*(1.-smooth(56.5,59.5,t))
        if self.evasion is not None:
            # Inertial bending is local to each bell. Preserve the mounting axis
            # at its rim, then trail the actual bank and translation downstream.
            e,dx,dz,work,arrest,vx,vz,roll=_maneuver_mix(self.evasion)
            vec=Vector((-.38*vx-.23*dx+.065*self.s,1.,-.27*vz-.18*dz)).normalized()
            downstream=np.asarray(w.to_quaternion().inverted()@vec,dtype=float)
            downstream[2]=0.
            drift+=(downstream*.95-drift)*(.81*e)
        if trim_level:drift*=1.-.93*trim_level
        self.eddy=drift
        f=self.f;k=self.k;th=self.theta
        a=f*self.L
        grad=np.exp(-f*3.6)
        dist=length*a
        bound=min(1.,length/102.)
        age=(now-37.4)
        # Phase velocity and distortion are independent: coherent eddies persist across frames.
        fast=-age*12.9+phi+f*(14.66+3.42*sin(phi))
        slow=phi-age*7.13+f*9.4
        f2=fast*1.7+k*.6
        grain=(.052*np.sin(slow+th*3.+k*.5)+.041*np.sin(f2-th*2.)+.056*np.sin(fast+.84*th*4.))
        jitter=(np.sin(fast+5.*th+k*2.16)+.71*np.sin(f2-3.*th)+.53*np.cos(f2*1.13+9.*th))
        cells=f*min(37.,length/13.)**.84*1.913+.33*phi-.887*sin(7.*age+phi)
        if rail and t>=41.5:
            # A steep initial train of shock cells relaxes and widens downstream.
            cells=TAU*4.5*np.log1p(dist/(320.+87.*rail.speed))-.31*phi-.33*sin(13.*age+phi)
        density=np.cos(cells)
        r=self.radial*((.89+.19*min(1.1,scale))*(.38+.62*rise))
        r=r*(1.+.196*density*grad+.55*grain+(f*.17+.042)*k*jitter*.46)
        # The visible pressure wall grows radially behind the wave-front.
        r*=1.+np.minimum(1.,f*9.)*(.31*ignition+.095*sin(6.8*now+phi))
        if rail:
            if t<41.5:
                r*=(1.-.38*f)*(.96-.046*k)
            else:
                r*=1.+((1.-np.exp(-dist/30.))*(.29+.31*rail.speed+.17*ignition))
                r*=1.-(.28*grad+.055)*density*(1.-.18*k)
        if trim_level:
            chamber=(.63+.13*k)*self.diameter*(1.-.964*f**1.12)
            chamber*=1.+.065*density*grad+.31*grain
            r+=(chamber-r)*trim_level
        r=np.maximum(.04,r)
        xyz=self.dir
        xyz[:]=self.ring_vectors*r[...,N]
        angle=(.022*np.sin(fast+.37*th*3.)+.029*np.cos(slow*1.3+th*4.+k))*f**1.06
        if not rail:
            xyz[...,2]+=(self.origin-1.83+dist*(1.+angle*(.52+k*.39)))
            xyz+=drift[N,N,N,:]*((dist**1.36/max(length,1.)**.36)*(.53*bound))[...,N]
        else:
            loc,tangent=rail.evaluate(dist*(1.+angle*(.47+k*.31)))
        sway=f**1.44*bound
        if trim_level:sway*=1.-.84*trim_level
        xyz[...,0]+=sway*((5.3+3.9*k)*np.sin(slow)+2.46*np.cos(fast))
        xyz[...,1]+=sway*((5.9+4.5*k)*np.cos(.95*slow)+2.97*np.sin(fast*1.2))
        if rail:
            xyz[:]=rail.rotate(xyz,tangent)+loc+UP*(self.origin-1.80)
        ripples=(1.+(.54*grad+.13)*density+.062*np.sin(f2)+.085*np.cos(th*4.+slow))
        shade=np.clip((.93+.25*np.sin(f2-th*1.00)+.22*jitter+self.strong*.11*np.sin(th*6.-fast)),.02,1.72)
        self.emi[...,:3]=self.color*(ripples*shade*power)[...,N]
        if self.evasion is not None:
            # Local glint confined to the first few pressure cells. No full-frame bloom.
            pinch=(.24*accent+.30*trim+(.275 if self.aux else -.11)*brake)
            self.emi[...,:3]*=(1.+pinch*np.exp(-f*2.75)*(.79+.21*density))[...,N]
        if trim_level:
            # Cooler short sheath and two low-amplitude alternating cell bands.
            local=1.-.51*f-.17*k+.065*np.cos(9.*f-.92*now+phi)*grad
            if flash:local+=flash*np.exp(-6.*f-.82*k)
            self.emi[...,:3]*=(1.+trim_level*(local-1.))[...,N]
        if rail and t>=41.5:
            core=np.maximum(0.,density)**4*np.exp(-dist/(242.+92.*rail.speed))
            knots=core*(1.-np.exp(-dist/18.))*power*(.83+.17*shade)
            self.emi[...,:3]+=np.array([8.6,12.7,15.4])*(knots*np.exp(-3.25*k))[...,None]
        update_mesh(self.field,xyz,self.emi)
        self.particles.plume(now,scale,length,self.origin,drift,phi,
                             self.diameter*(1.-.83*trim_level),min(1.,power)*(1.-.975*trim_level),rail)
        if self.wave:
            dt=(rail.f-767.)/24 if rail else t-41.5
            if abs(dt)<1.e-6:dt=0.
            visibility(self.wave,0.<=dt<.545)
            if 0.<=dt<.545:
                aperture=self.pulseRad*(10.5+46.*dt)
                width=(22.+346.*dt+aperture)
                loc,tangent=rail.evaluate(39.+1510.*dt-17.*self.pulseRad-.037*aperture**2)
                verts=rail.rotate(self.pulseDir*width[...,N],tangent)+loc+UP*self.origin
                front=np.exp(-5.9*self.pulseRad**2)
                self.pulseColor[...,:3]=(np.array([.205,1.02,3.86])*front[...,N]*
                    (1.-smooth(0.,.545,dt))*(1.+.31*sin(phi+86.*dt)))
                update_mesh(self.wave,verts,self.pulseColor)



class StreakCloud:
    """Deterministic material streaks.  Each moving bead is a swept 3-D diamond."""
    def __init__(self,label,seed,n,d,parent=None):
        self.count=n
        self.rng=np.random.default_rng(seed+4191)
        self.rnd=self.rng.random((n,12))
        self.o=o=data_mesh(label+' / hot grains',quads(n,4,d),n*4*d,
                           materials=['spark'],colors=True)
        if parent is not None:o.parent=parent
        u=np.arange(d)*TAU/d
        self.c=np.cos(u)[N,N,:,N]
        self.s=np.sin(u)[N,N,:,N]
        self.t=np.array([-1.,-.14,.017,.136])[N,:,N,N]
        self.w=np.array([.024,.53,1.,.013])[N,:,N,N]
        self.co=np.ones((n,4,d,4),'f')
        self.g=np.array([.001,.49,1.,.41])[N,:,N,N]
    def shoot(self,p,vec,rgb,width):
        vv=vec[:,N,N,:]
        a=unit(np.cross(vv,RIGHT))
        b=unit(np.cross(vv,a))
        v=p[:,N,N,:]+vv*self.t+(a*self.c+b*self.s)*width[:,N,N,N]*self.w
        self.co[...,:3]=rgb[:,N,N,:]*self.g
        update_mesh(self.o,v,self.co)
    def plume(self,t,scale,length,base,drift,phase,r,power,rail=None):
        z=self.rnd.T
        age=(z[0]+(t-37.4)*(1.7+2.41*z[1]))%1.
        az=TAU*z[2]+.16*np.sin(6.23*t+z[2])
        out=np.stack((np.cos(az),np.sin(az),np.zeros_like(az)),axis=-1)
        lateral=r*(.5+.65*z[4]+age*(1.32+4.2*z[3]))
        dist=length*(.71+.52*z[5])*age
        axis=np.array([0.,0.,1.])
        p=out*lateral[:,N]+np.stack((np.zeros_like(age),np.zeros_like(age),base+dist),axis=-1)
        p+=drift[N,:]*dist[:,N]*(.53*np.minimum(1.,dist/max(length,1.))**.36)[:,N]
        vec=unit(axis+out*(.02+.16*z[6])[:,N]+drift[N,:]*(.55*age[:,N]))
        if rail:
            loc,tangent=rail.evaluate(dist)
            p=loc+UP*base+rail.rotate(out*lateral[:,N],tangent)
            vec=unit(tangent+rail.rotate(out,tangent)*(.018+.089*z[6])[:,N])
        vec*=np.maximum(1.,length*(.013+.063*z[7]**3))[:,N]
        lum=np.sin(np.pi*age)**.69*power*(.19+1.46*z[8]**1.1)
        self.shoot(p,vec,np.array([.44,2.86,8.6])*lum[:,N],(.13+.49*z[9])*min(1.,.52+1.9*scale))
    def sparks(self,dt,from_,s,high):
        z=self.rnd.T
        age=dt-.084*z[0]
        age=np.maximum(age,0.)
        life=.2+.62*z[1]**1.7
        live=np.minimum(1.,age/life)
        direction=np.stack(((z[2]-.5)*1.68+s*.42,(z[3]-.41)*1.54,(z[4]-.5)*1.92+(.17 if high else .39)),axis=-1)
        v0=unit(direction)*(.25+.96*z[5])[:,N]*644.
        decay=np.exp(-2.02*age)
        v=v0*decay[:,N]-UP*358.*age[:,N]
        trajectory=from_[N,:]+v0*((1.-decay)/2.02)[:,N]-UP*179.*age[:,N]**2
        tail=v*(.009+.041*z[6])[:,N]
        intensity=(.74+z[7]*1.92)*(1.-live**1.6)**1.3*np.minimum(1.,age/.008)
        color=np.stack((10.+4.*z[8],2.85+3.4*z[8],.27+1.*z[8]),axis=-1)
        color[z[9]>.77]=np.array([4.8,8.25,14.9])
        radius=(.36+1.1*z[10]**3)*(.38+.62*(1.-live))
        self.shoot(trajectory,tail,color*intensity[:,N],radius)


class Vapor:
    """Nine low-cost spinning and cooling medium shells. Lighting is baked into vertex flux."""
    def __init__(self,label,seed):
        self.count=n=9
        rng=np.random.default_rng(seed+7878)
        self.rnd=rng.random((n,9))
        w=14; rows=11
        self.o=o=data_mesh(label+' / boil-off',quads(n,rows,w),rows*w*n,materials=['mist'],colors=True)
        u=np.arange(w)[N,N,:,N]*TAU/w
        v=np.linspace(.025,pi-.025,rows)[N,:,N,N]
        self.base=np.concatenate((np.cos(u)*np.sin(v),np.sin(u)*np.sin(v),np.cos(v)+u*0.),axis=-1)
        self.modes=2.2*v+3.*u
        vecs=np.asarray(self.base*2.94+self.rnd[:,N,N,4:7]*68.9,dtype='f')
        o.data.attributes.new('flow','FLOAT_VECTOR','POINT').data.foreach_set('vector',vecs.ravel())
        self.flux=np.ones((n,rows,w,4),dtype='f')
    def pose(self,dt,pos,side,high):
        z=self.rnd.T
        age=np.maximum(0.,dt-.155*z[0])
        life=.39+.45*z[1]
        alpha=np.clip(1.-age/life,0.,1.)**1.87*np.minimum(1.,age/.055)
        warm=exp(-dt*12.)
        offset=np.stack((side*(z[2]+.2)*155.,70.+119.*z[3],(z[4]-.5)*235.+64.),axis=-1)
        q=pos[N,:]+offset*((1.-np.exp(-2.5*age))/2.5)[:,N]+UP*96.*age[:,N]**2
        r=(2.+98.*np.sqrt(age))*(.55+.46*z[5])
        coarse=1.+.22*np.sin(self.modes+7.15*age[:,N,N,N]+z[6][:,N,N,N]*10.)
        surface=q[:,N,N,:]+self.base*r[:,N,N,N]*coarse
        col=np.array([.095,.208,.43])+np.array([1.2,.38,.087])*warm
        self.flux[...,:3]=col*(.68*alpha[:,N,N,N]*coarse)
        update_mesh(self.o,surface,self.flux)


def terminal(plate,side,hi):
    y,z=(23.,222.) if hi else (16.4,-9.)
    d=Vector((.26*side,1.,.21 if hi else -.37)).normalized().to_track_quat('Z','Y')
    sock=A.group('DE extension socket',plate,(0,y,z))
    sock.rotation_euler=d.to_euler()
    m=Lathe()
    m.solid(-4.,5.82,11.9,'black',10)
    m.ring(3.45,6.07,12.43,8.95,'silver',.26,n=10)
    m.ring(5.88,8.2,10.16,7.96,'black')
    m.solid(6.,7.3,8.66,'carbon',28)
    m.ring(7.07,8.46,8.79,7.14,'bronze')
    m.ring(7.03,7.89,6.32,5.61,'blue')
    m.bolts(6.11,10.93,.52,10,'navy')
    m.ring(3.82,6.86,13.19,12.08,'orange',.05,6,segments=segs(3,.53))
    m.mesh('Service port',sock)
    return sock


def fitting(label):
    m=Lathe()
    m.solid(-3.15,8.2,7.65,'black',20)
    m.ring(-2.84,5.3,8.16,6.3,'ti')
    m.ring(-1.24,.14,8.37,7.28,'bronze')
    m.ring(2.6,4.18,8.27,7.6,'navy')
    m.ring(5.76,9.88,10.92,7.28,'shadow',.27,12)
    m.ring(7.17,8.39,11.69,9.8,'vermillion',.22,12)
    m.ring(9.22,10.93,10.47,6.1,'ti')
    m.solid(8.73,20.25,8.26,'black',24)
    m.ring(10.77,15.64,9.92,8.12,'silver',.28,6,segments=segs(4,.73))
    for i in range(3):
        m.ring(16.56+2.38*i,18.01+2.38*i,8.69-i*.4,6.34,'navy',.26,24)
    m.solid(18.7,23.73,6.92,'carbon',20)
    m.solid(-7.88,-2.07,4.84,'bronze',20)
    m.ring(-8.28,-6.41,5.3,3.82,'silver',.21,20)
    m.solid(-8.98,-7.94,3.68,'carbon',20)
    m.bolts(-8.98,2.7,.69,4,'bronze')
    o=m.mesh(label+' plug',None)
    o.rotation_mode='QUATERNION'
    o['film_keep']=1
    return o


def reel(label,p):
    m=Lathe()
    m.solid(-14.2,3.73,46.2,'navy',8)
    m.ring(1.3,5.,47.72,39.,'shadow',.36,8)
    m.ring(4.44,6.16,44.,41.2,'orange',.35,8,segments=segs(8,.62,.19))
    m.ring(3.2,9.25,38.21,29.31,'black',.26,20)
    m.ring(8.28,10.3,36.9,32.64,'ti')
    m.bolts(9.61,34.2,1.2,10)
    m.solid(3.,19.2,28.6,'black',16)
    m.ring(12.5,15.4,29.8,28.1,'orange',.26,8,segments=segs(4,.69,.13))
    m.ring(16.3,21.6,26.81,20.36,'ti')
    m.ring(20.35,24.13,22.54,15.47,'navy')
    m.solid(17.44,23.84,16.73,'carbon',32)
    m.ring(21.,25.5,14.7,9.44,'bronze',.52)
    m.ring(23.33,25.8,9.99,6.89,'black',.51)
    m.ring(6.12,9.45,38.45,36.2,'tracker',.2,3,segments=segs(6,.27))
    return m.mesh(label+' Reel',None,p,(-YAX).to_track_quat('Z','Y'))


def auxorient(d):
    m=np.cross(d,np.array([.994,0.,.108]))
    if np.min(np.linalg.norm(m,axis=-1))<.003: m=np.cross(d,UP)
    return unit(m)


# Coordinates of the four sockets at their individual release poses, measured
# in the flight carrier frame, including the falling waist and rotating wings.
# The wake of the sparks must not inherit the body's motion after detachment.
RELEASE_POINTS={
    'G03':(-134.08756,215.71302,284.48241),
    'G04':(-101.81555,181.68539,515.25041),
    'G06':(142.19200,210.67198,283.12543),
    'G07':(111.62125,183.78394,514.43631),
}

class Link:
    """A profiled moving line with a seated plug and a reel.
    Up to the break, a bow, slow sway and a wavelength of motor tremor share the load.
    After release a travelling arc reaches the heel before the reel takes in the slack.
    All poses are analytic: there is no hidden solver history to lose in a render retry.
    """
    def __init__(self,carrier,side,hi,snap,seed):
        self.side=s=side; self.hi=hi
        self.seed=seed
        self.snap=snap
        self.mount=terminal(carrier,side,hi)
        self.pivot=np.array([s*(478. if hi else 335.),840.,620. if hi else 350.])
        self.tail=self.pivot-24.*FWD
        self.label=label='G%02d'%seed
        self.pieces=[reel(label,self.pivot)]
        self.fitting=fitting(label)
        self.fitting.scale=(1.,1.,1.) if hi else (.92,.92,.92)
        self.ring=light(label+' flash',None,(0.,0.,0.),(1.,.294,.045),16.)
        self.jets=StreakCloud(label+' snap',seed,71,5)
        self.mist=Vapor(label,seed)
        self.pieces.extend([self.fitting,self.ring,self.jets.o,self.mist.o])
        self.width=w=14
        r=5.32 if hi else 4.68
        # Rubber jacket, flush markings, sparse steel collars, a few chafe bands and recessed grooves.
        rows=[(0.,1.14,0),(.012,1.28,1),(.021,1.31,2),(.027,1.32,0),(.036,1.08,0)]
        for i in range(12):
            u=.0395+.074*i
            m=4 if hi else 1
            rows.extend([(u,1.035,m),(u+.014,1.,m),(u+.029,1.,m),(u+.042,1.,m)])
            if i in (1,5,9):
                rows.extend([(u+.049,1.,2),(u+.050,1.218,2),(u+.053,1.237,3),
                             (u+.062,1.231,2),(u+.066,1.18,2),(u+.067,1.,m)])
            elif i in (3,7,11):
                rows.extend([(u+.054,1.,3),(u+.057,1.012,m),(u+.061,1.012,5),
                             (u+.065,1.012,m),(u+.069,1.,m)])
            else:
                rows.extend([(u+.058,1.,m),(u+.070,1.,m)])
        for i in range(7):
            u=.93+.009*i
            rows.extend([(u,1.074,0),(u+.002,1.207,1),(u+.006,1.201,0), (u+.008,1.082,1)])
        rows.extend([(.995,1.14,2),(1.,1.12,2)])
        slots=['carbon','braid','ti','orange','hose','vermillion']
        self.count=len(rows)
        self.u=np.array([x[0] for x in rows]);self.g=1.-self.u
        self.radii=np.array([x[1] for x in rows])[:,N,N]*r
        ids=np.repeat(np.array([x[2] for x in rows[:-1]],dtype='i'),w)
        self.skin=data_mesh(label+' service',quads(1,len(rows),w),
                       len(rows)*w,ids,slots)
        self.pieces.append(self.skin)
        a=np.arange(w)*TAU/w
        self.cos=np.cos(a)[N,:,N]
        self.sin=np.sin(a)[N,:,N]
        self.flash_point=np.zeros(3)
        self.start_pos=np.zeros(3)
        self.known=None
        self.coord=None
        self._vis=None
        HOSES.append(self)
    def show(self,state):
        if self._vis==state:return
        self._vis=state
        for o in self.pieces:visibility(o,state)
    def snapshot(self):
        rel=REFERENCE['base'].matrix_world.inverted() @ self.mount.matrix_world
        self.base_position=rel@Vector((0.,0.,9.1))
    def target(self):
        m=self.mount.matrix_world
        return np.array(tuple(m@Vector((0.,0.,9.1)))),np.array(tuple((m.to_3x3()@ZAX).normalized()))
    def last_position(self,t):
        import flight
        p,q=flight.transform(self.snap)
        return np.array(p+q@Vector(RELEASE_POINTS[self.label]))
    def deflect(self,P,t,dt):
        if not self.hi or t<41.58:return
        # After the body tips, the upper feed passes over the bell. The pressure
        # head bends the free span up and out, leaving both connectors seated.
        length=np.linalg.norm(P[-1]-self.tail)
        reach=self.g*length
        guide=-np.expm1(-reach/58.)*np.exp(-reach/341.)*(-np.expm1(-self.u*length/63.))
        guide*=smooth(41.58,41.65,t)*(1.-smooth(.14,.44,dt))
        P+=guide[:,None]*np.array((91.*self.side,0.,109.))
        if dt>0.:
            # A spring return pushes the unlatched tip out of the moving jet
            # before the slower wave has reached the fixed end of the hose.
            snap=smooth(0.,.053,dt)*(1.-smooth(.106,.33,dt))
            P+=np.exp(-reach[:,None]/210.)*snap*np.array((55.*self.side,0.,72.))
            # Overhead guides progressively redirect the arc beneath the truss.
            dz=np.maximum(P[:,2]-685.,0.)
            P[:,2]+=136.*np.tanh(dz/136.)-dz
    def style(self,t,pos,direction):
        # u=0 at the reel, u=1 at the coupling.  Keep visible jacket inside the strain relief.
        u=self.u; a=u[:,N]; b=1.-a
        end=pos+direction*16.3
        wire=end-self.tail
        phase=self.seed*1.731
        pre=smooth(41.37,self.snap,t)
        tremor=smooth(37.51,40.88,t)+1.2*smooth(41.43,41.65,t)
        amplitude=(1.-pre)*(.88+.12*(1.-smooth(37.5,41.2,t)))
        n=np.cross(wire,UP);n=unit(n)*(-self.side)
        sag=((142.9 if self.hi else 94.)+11.*(self.seed%3))*amplitude
        # Deliberate outboard lead clears the column directly behind the four engines.
        ev=np.sin(pi*u)
        bow=n[N,:]*ev[:,N]*(.98 if self.hi else .79)*sag
        drop=(.34 if self.hi else .89)*sag
        bow[:,2]-=drop*ev
        wob=(2.+2.2*tremor)*(1.-pre)
        if '_clock_current' in globals():t=_clock_current
        bow[:,2]+=wob*ev*np.sin(u*5.7-1.75*t+phase)
        bow[:,0]+=wob*ev*np.sin(u*7.2-1.33*t+phase)
        bow+=((.13+.34*tremor)*ev*(1.-pre)*np.sin(u*21.-17.43*t+phase))[:,N]*n
        pts=self.tail+a*wire[N,:]+bow
        # Smooth terminal entry. Sleeve axis aligns with its gimbal even under lateral load.
        lead=unit(end-self.tail)
        tangent=unit(lead+(-direction-lead)*(1.-pre))
        pts+=((u-1.)*np.exp(-(1.-u)*18.))[:,N]*(tangent-lead)*np.linalg.norm(wire)
        return pts
    def release(self,t,pos):
        # Inextensible centreline sampled by integrating a travelling wave of tangent
        # rotations. Whip front moves reelward, while the released shoe curls outward.
        dt=self.elapsed(t)
        u=self.u
        origin=pos
        s=self.side
        tstart=unit(self.tail-origin)
        end=origin+tstart*16.3
        d=end-self.tail
        L=np.linalg.norm(d)
        d=unit(d)
        lateral=unit(np.cross(UP,d))*s
        vertical=unit(np.cross(d,lateral))*s
        seg=np.diff(u)
        mid=(u[1:]+u[:-1])*.5
        moving=dt-(1.-mid)*.608
        def ease(x):
            z=np.clip(x,0.,1.)
            return z*z*(3.-2.*z)
        phase=(.35+self.seed*1.101)
        route=ease(moving/.153)
        kick=np.exp(-((moving-.19)/.101)**2)*route
        pitch=(1.932 if self.hi else 2.05)*kick
        pitch+=.18*route+.86*np.sin((moving-.26)*13.3+.54)*ease((moving-.20)/.151)*np.exp(-np.maximum(moving-.23,0.)*2.34)
        pitch-=.125*ease((moving-.31)/.54)
        roll=(1.46 if self.hi else -.90)*route
        roll+=.31*np.sin(12.7*moving+phase)*np.exp(-np.maximum(0.,moving-.17)*1.84)*route
        roll-=.64*ease((moving-.24)/.68)
        # A second, much smaller wave reflects off the feed block.
        roll+=.24*np.sin(dt*11.8-mid*7.1+phase)*ease((dt-.36)/.36)*np.exp(-dt*.74)
        pitch+=.34*np.sin((dt-.455)*11.8+mid*7.1)*ease((dt-.36)/.37)*np.exp(-dt*.93)
        pitch*=ease((mid-.037)/(.346 if self.hi else .299))
        v=(np.sin(pitch)[:,N]*(lateral*np.cos(roll)[:,N]+vertical*np.sin(roll)[:,N])+
           np.cos(pitch)[:,N]*d)
        # Length taken up by the reel starts after the shock reaches it; no stretching.
        L*=1.-(.39 if self.hi else .30)*smooth(0.,.5,dt)-(.54 if self.hi else .63)*smooth(.36,2.55,dt)
        points=np.vstack([self.tail,self.tail+np.cumsum(v*(seg*L)[:,N],axis=0)])
        # Cable weight and a delayed eddy in the ground effect.
        points[:,2]-=78.*u**2*smooth(.28,1.17,dt)*(1.-smooth(1.3,2.95,dt))
        return points
    def elapsed(self,t):
        # The edit retimes the projectile, not the service reel or the sparks.
        import remap
        return max(0.,remap.real(t)-remap.real(self.snap))
    def pose(self,t):
        self.show(t<45.5)
        if t>=45.5: return
        dt=self.elapsed(t) if t>=self.snap-1.e-8 else -1.
        active=0.<=dt<.94
        for o in (self.jets.o,self.mist.o,self.ring):visibility(o,active)
        if dt<=1.e-7:
            plug,normal=self.target()
            P=self.style(t,plug,normal)
            self.deflect(P,t,dt)
        else:
            anchor=self.last_position(t)
            P=self.release(t,anchor)
            self.deflect(P,t,dt)
            normal=unit(P[-2]-P[-1])
            plug=P[-1]-normal*16.3
        if dt>=0.:
            if dt<=1.e-7:anchor=self.last_position(t)
            self.flash_point=anchor
            if active:
                self.jets.sparks(dt+.009,anchor,self.side,self.hi)
                self.mist.pose(dt+.008,anchor,self.side,self.hi)
                self.ring.location=anchor+14.*normal
                self.ring.data.energy=245000.*exp(-dt*15.)*(.72+.28*cos(dt*75.))
        self.fitting.location=plug
        self.fitting.rotation_quaternion=Vector(tuple(normal)).to_track_quat('Z','Y')
        d=unit(np.gradient(P,self.u,axis=0))
        ni=auxorient(d)
        nj=unit(np.cross(d,ni))
        annulus=(ni[:,N,:]*self.cos+nj[:,N,:]*self.sin)*self.radii
        update_mesh(self.skin,P[:,N,:]+annulus)
        self.coord=P
        self.start_pos=plug




class Wake:
    """Ion path through the actual chicane. Advected positions use a 3-D, retarded
    film clock, so rolls, time ramps, frame skipping and reverse scrubs agree."""
    N=64
    W=12
    U=np.linspace(0.,1.,N)
    # World lip and axis at the end of the first pass, from the matching F969
    # flight3 nozzle survey. A detached puff must not inherit a new wing pose.
    # (side, row), with left = +1, upper = 0. No dependence on render order.
    CUT_LIPS={
        (1,0):((104.0151978,27.1915112,478.3665161),(.3593037,.8820965,.3046415)),
        (1,1):((147.8892365,71.806633,348.6901855),(.4166847,.8863878,.2017189)),
        (-1,0):((-174.3899231,41.0505829,373.276947),(-.2643754,.9491699,.1708286)),
        (-1,1):((-135.6775208,91.5309296,244.1085815),(-.2591806,.9643177,.0540056))}
    def __init__(self,jet,index):
        self.jet=jet
        self.phi=jet.phase
        self.s=jet.s
        self.offset=jet.tier
        self.size=1. if not self.offset else .746
        rows=self.N
        width=self.W
        layers=2
        name='Blue meridian / '+jet.label
        self.field=data_mesh(name,quads(layers,rows,width),layers*rows*width,
           np.repeat([0,1],(rows-1)*width),['discharge','fringe'],colors=True)
        self.cloud=StreakCloud(name,711+index,48 if not self.offset else 26,4)
        angle=np.arange(width)[None,None,:]*TAU/width
        self.ct=np.cos(angle);self.st=np.sin(angle)
        u=self.U[None,:,None]
        k=np.arange(layers)[:,None,None]
        self.fcolor=np.ones((layers,rows,width,4),dtype='f')
        x,y=np.broadcast_arrays(angle+0.*k,u)
        vec=np.stack((np.cos(x)*(1.85+2.*k)+self.phi,np.sin(x)*(1.85+2.*k)-self.phi,y*16.),axis=-1)
        self.field.data.attributes.new('flow','FLOAT_VECTOR','POINT').data.foreach_set('vector',vec.astype('f').ravel())
        # The compact, churning center may contain briefly white hot knots. The broad
        # outer flow is cold blue and almost transparent near grazing angles.
        pal=np.array([
            [[0,.005,.026,.11],[.066,.021,.265,.902],[.191,.173,1.16,3.79],
             [.347,.059,.69,2.2],[.58,.038,.37,1.25],[.78,.011,.117,.43],[1,0.,0.,0.]],
            [[0,.0004,.003,.01],[.066,.005,.096,.41],[.191,.014,.298,1.37],
             [.347,.004,.19,.951],[.58,.003,.091,.536],[.78,.0004,.049,.22],[1,0.,0.,0.]]])
        self.rgb=np.stack([gradient(self.U,m) for m in pal])[:,:,None,:]
        self.radius=((1.-k)*(5.1+10.*(1.-np.exp(-3.72*u)))+k*(11.3+31.1*(1.-np.exp(-4.35*u))))*self.size*(1.-.54*u**2)
        self.angle=angle
        self.k=k
        self.on=False
        visibility(self.cloud.o,False)
        visibility(self.field,False)
        self.center=None
    @classmethod
    def history(cls,t,clock):
        """Once per frame. Use the body quaternion on the actual recorded path."""
        if not 45.5<=t<59.21:return None
        import flight,remap
        f=_station_frame(t)
        if f is not None and f>=976.:return None
        spent=0. if f is None else f-969.
        if spent:t=remap.clock(969./24.)
        now=remap.real(t)
        gate=smooth(45.5,46.35,t)*(1.-smooth(57.64,59.20,t))
        delta=.815
        rest=45.5
        if gate<1.e-4:return None
        parent=REFERENCE['base'].matrix_world
        seconds=now-cls.U*delta
        chrono=[max(remap.clock(float(u)),rest) for u in seconds]
        transforms=[flight.transform(x) for x in chrono]
        trans=np.asarray([tuple(q) for q,w in transforms])
        rota=np.asarray([[tuple(row) for row in w.to_matrix()] for q,w in transforms])
        if not spent:
            trans[0]=tuple(parent.translation)
            rota[0]=np.asarray(parent.to_3x3())
        else:
            # Residual plasma only. Start near 80% and dissipate to 1.5% on
            # the sixth frame, before removing both meshes on frame 976.
            gate*=(1.-spent/7.)**(1.19+.16*spent)
        # Local parallax in a chase-camera frame. The full group recedes along Y.
        trans[:,1]+=cls.U*1336.
        trans[:,2]+=cls.U*87.
        rel=rota@np.array([0.,0.,340.])
        samples=trans+rel
        delta=samples[-1]-samples[0]
        speed=clamp(np.hypot(delta[0],delta[2])/685.)
        return (gate,trans,rota,parent.inverted(),speed,spent)
    def pose(self,history,clock):
        live=history is not None
        if live!=self.on:
            visibility(self.cloud.o,live);visibility(self.field,live);self.on=live
        if not live:
            self.center=None;return
        gate,p,q,inv,speed,spent=history
        if spent:
            start,nozzle=map(np.asarray,self.CUT_LIPS[self.s,self.offset])
            local=q[0].T@(start-p[0])
            evasion=969.
        else:
            m=self.jet.p.matrix_world
            pt=m@Vector((0.,0.,self.jet.origin))
            local=np.array(inv@pt)
            nozzle=np.array(self.jet.axis_at)
            start=np.array(pt)
            evasion=self.jet.evasion
        line=p+q@local
        # The local bell determines the first tangent; the oldest ejected plasma
        # tracks the acceleration, not the instantaneous angle of the rear shell.
        u=self.U[:,None]
        decay=np.clip((u-.048)/.248,0.,1.)
        decay=decay**2*(3.-2.*decay)
        offset=line-start
        horizon=1336.
        raw=start+nozzle*(u*horizon)
        # Blend the near tangent into the history. Keep a substantial part of its
        # initial velocity as the streams disperse, without flattening lateral banks.
        separation=np.array((self.s*70.,0.,-34. if self.offset else 38.))
        reel=offset+.28*(nozzle-FWD)*(u*horizon)+separation*u
        if evasion is not None:
            # Kinematic history is already present in 'line'. Add the component
            # carried by the exhaust plume, not a second copy of the body motion.
            e,dx,dz,load,brake,vx,vz,roll=_wake_samples(evasion).T
            level=_maneuver_mix(evasion)[0]
            side=-self.s*dx
            tilt=(.13 if self.offset else -.13)*dz
            steer=.39*side+tilt+(.051 if not self.offset else -.051)*self.s*roll
            memory=e*level
            lateral=-64.*dx-35.*vx+self.s*(13.*load+19.*brake)
            climb=-51.*dz-34.*vz+(-8. if self.offset else 8.)*load
            parcel=memory*self.U
            reel[:,0]+=lateral*parcel
            reel[:,2]+=climb*parcel
            reel[:,1]+=parcel*(97.*load-74.*brake)
            # Keep the plasma behind the carrier, even during a fast close pass.
            reel[:,1]+=np.maximum(0.,898.*self.U-reel[:,1])*level
            pulse=1.+memory*np.clip(-.18+.31*load+steer-.37*brake,-.69,.39)
            diameter=1.+memory*np.clip(-.12+.15*load+.35*steer-.21*brake,-.38,.14)
        center=raw*(1.-decay)+(start+reel)*decay
        # Diffusion across two temporal neighbours avoids creases at attitude inflections.
        # Preserve the first/last parcel and hence the exact nozzle seat and lifetime.
        for _ in range(3):
            center[1:-1]=.25*(center[:-2]+center[2:])+.5*center[1:-1]
        tangent=unit(np.gradient(center,axis=0))
        x=unit(np.cross(tangent,UP))
        y=unit(np.cross(tangent,x))
        phi=self.phi
        b=8.*clock
        d=clock*11.5
        swirl=u**.85
        center+=x*(7.34*np.sin(24.*u+phi-b)+4.72*np.cos(31.*u-d+phi*.832))*swirl
        center+=y*(4.32*np.cos(21.*u+phi-b)+3.0*np.sin(25.*u+.31*phi-d))*swirl
        if spent:
            # Coast in world space along the previous exhaust axis, diffuse
            # across the tail and cool. No point follows the current carrier.
            advance=28.*spent-1.35*spent**2
            center+=advance*(.37*nozzle+.63*FWD+(.025*UP+.038*self.s*RIGHT)*u)
        self.center=center
        radial=self.ct[...,None]*x[None,:,None,:]+self.st[...,None]*y[None,:,None,:]
        theta=self.angle
        a=self.U[None,:,None]
        s1=np.sin(19.*a+phi-b+2.*theta)
        s2=np.cos(23.*a+.2*phi-d+3.*theta)
        s3=np.cos(29.*a+.86*phi-d-6.*theta)
        inner=1.+(.126+.105*self.k)*(s1+.54*s2+.58*s3)
        amp=.929+.137*np.sin(25.*a+phi-clock*7.3)
        r=self.radius*inner*amp
        if evasion is not None:r*=diameter[N,:,N]
        if spent:r*=1.+.018*spent**1.38
        world=center[None,:,None,:]+radial*r[...,None]
        gain=gate*(.73+.33*speed)*(.81+.19*self.size)
        jitter=np.minimum(1.95,np.maximum(.11, .989+.32*s1+.25*s2+.21*s3))
        self.fcolor[...,:3]=self.rgb*(gain*jitter)[...,None]
        if evasion is not None:
            self.fcolor[...,:3]*=pulse[N,:,N,N]
        update_mesh(self.field,world,self.fcolor)
        z=self.cloud.rnd.T
        age=(z[0]+clock*(1.026+.437*z[1]))%1.
        if spent:
            # No new sparks after cutoff and no looping at the end of the arc.
            age=np.minimum(.99999,(z[0]+(969./24.)*(1.026+.437*z[1]))%1.+spent*.022)
        fract=age*(self.N-1.0001)
        low=fract.astype('i')
        def val(arr):return arr[low]+(arr[low+1]-arr[low])*(fract-low)[:,None]
        at=val(center)
        direction=val(tangent)
        az=TAU*z[2]+age*.92
        flecks=val(x)*np.cos(az)[:,None]+val(y)*np.sin(az)[:,None]
        spots=at+flecks*((8.+65.*z[3])*np.sqrt(age))[:,None]
        shine=np.sin(pi*age)**1.4*gain*(.29+1.37*z[4])
        if evasion is not None:
            shine*=pulse[low]+(pulse[low+1]-pulse[low])*(fract-low)
        clr=shine[:,None]*np.array([.47,2.6,9.])
        width=.48+1.03*z[5]
        length=17.9+57.*z[6]**1.8
        self.cloud.shoot(spots,direction*length[:,None],clr,width)



def build(R):
    global REFERENCE
    REFERENCE=R
    for block in (MECH,JETS,WAKES,HOSES,CLOCK,POINTS,PIECES):
        block.clear()
    palette()
    for side,lr in ((1,'L'),(-1,'R')):
        plate=bpy.data.objects['XH.'+lr+' · XC4 · 纵轨换位']
        inner=bpy.data.objects['BP · Q3 · 内喷口 '+lr]
        # Side pod doors on this assembly obstruct the bell throat while closed,
        # so the two inner BP bells are the live low trim pair for this take.
        A.section('31 · 内推力与翼背推力  /  VECTOR','JET.'+lr)
        Torch(inner,side,2,81+side)
        for tier in (0,1):
            h=gimbal(plate,side,tier)
            Torch(h,side,tier,18+side+tier*11)
        A.section('32 · 牵引管束  /  UMBILICAL','UMB.'+lr)
        Link(plate,side,True,42.27 if side<0 else 42.56,4 if side<0 else 7)
        Link(plate,side,False,42.12 if side<0 else 42.42,3 if side<0 else 6)
    A.section('33 · 电离尾迹  /  RETARDED FLOW','ION')
    WAKES.extend(Wake(j,i) for i,j in enumerate(JETS) if not j.aux)
    prior=A.get_control('u')
    try:
        A.set_control('u',0)
        for y in HOSES:y.snapshot()
    finally:
        A.set_control('u',prior)
    pose(0.)


def realtime(seconds):
    """Set particle and turbulence advection clock for the next pose call only."""
    global _clock_next
    _clock_next=float(seconds)


def pose(t):
    global _clock_next,_clock_current
    POINTS.clear()
    t=float(t)
    _clock_current=t if _clock_next is None else _clock_next
    _clock_next=None
    if t>=37.4:
        v=_clock_current-37.4
        for gain,n in CLOCK:
            if n==3:gain.default_value=(v*.761,v*.918,-v*1.34)
            else:gain.default_value=(.65*sin(v*1.635+n),.26*v,-v*(6.39 if n==2 else 4.26))
    for y in JETS:y.pose(t)
    history=Wake.history(t,_clock_current)
    for wake in WAKES:wake.pose(history,_clock_current)
    for l in HOSES:l.pose(t)


def points():
    """[(world nozzle position XYZ, world jet axis XYZ, normalized thrust), ...]."""
    return tuple(POINTS)
