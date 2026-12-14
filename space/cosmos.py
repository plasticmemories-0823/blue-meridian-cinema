"""World radiance for Blue Meridian. Blender 5.3, Cycles. No animated sky dome.

The calibration constants are in radians/degrees and straight scene-linear
radiance. Moons, stars and sun are not meshes. The visible world branch is
added behind the current lighting branch. Infinite focus and camera motion
automatically change perspective. See forge.py for the two data textures.
"""
from pathlib import Path
from math import pi,sin,cos,radians,acos,atan2,sqrt
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
SUN_DIR=(.036,-1.,-.040)
RADIUS_DEG=29.0
SLOPE_DEG=36.0
GAL_ROLL=24.
GAL_ELEV=1.4
GAL_LON=.87
DUST_POWER=2.14
STAR_POWER=1.
LIMB_POWER=1.
V0=.68

def limb_basis(sun=None, radius=None, slope=None):
    d=Vector(SUN_DIR if sun is None else sun).normalized()
    r=radians(RADIUS_DEG if radius is None else radius)
    a=radians(SLOPE_DEG if slope is None else slope)
    right=d.cross(Vector((0,0,1))).normalized()
    up=right.cross(d)
    inward=right*sin(a)-up*cos(a)
    # Directions of centre, apparent sunrise, and increasing arc length.
    c=d*cos(r)+inward*sin(r)
    n=d*sin(r)-inward*cos(r)
    u=c.cross(n).normalized()
    return c,n,u
def gal_basis():
    rr,el=radians(GAL_ROLL),radians(GAL_ELEV)
    x=Vector((cos(rr),0,sin(rr)))
    y=Vector((0,1,0))
    z=x.cross(y)
    return x, y*cos(el)+z*sin(el), z*cos(el)-y*sin(el)
def _lookup(name):
    fn=HERE/(name+'.png')
    if not fn.is_file():raise RuntimeError(f'Missing procedural field: {fn}')
    i=bpy.data.images.load(str(fn),check_existing=True)
    i.colorspace_settings.name='Non-Color';i.alpha_mode='CHANNEL_PACKED'
    return i
def _put(tree,p,value):
    if isinstance(value,bpy.types.NodeSocket):tree.links.new(value,p)
    else:p.default_value=value

class _Space:
    def __init__(self):
        self.ng=g=bpy.data.node_groups.new("41 · 星野与地平线  /  ORBIT","ShaderNodeTree")
        g.interface.new_socket(name='Radiance',in_out='OUTPUT',socket_type='NodeSocketColor')
        for name,default in (('银河',DUST_POWER),('恒星',STAR_POWER),('曙光',LIMB_POWER)):
            s=g.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketFloat')
            s.min_value=0.;s.max_value=20.;s.default_value=default
        ins=self.node('NodeGroupInput','Exposure').outputs
        self.world=self.node('ShaderNodeTexCoord','Camera ray · direction').outputs['Generated']
        dust,density=self.dust()
        stars=self.stars(density)
        limb,trans=self.planet()
        layer=self.v('ADD',self.v('SCALE',dust,ins[0]),self.v('SCALE',stars,ins[1]))
        visible=self.m('ADD',self.m('MULTIPLY',trans,ins[2]),self.m('SUBTRACT',1.,ins[2]))
        emission=self.v('ADD',self.v('SCALE',layer,visible),self.v('SCALE',limb,ins[2]))
        final=self.node('NodeGroupOutput','Radiance')
        self.set(final.inputs[0],emission)
        self.layout(final)
    def layout(self,root):
        # Lay out a legible acyclic node tree with shared dependencies.
        layers={root:0}
        queue=[root]
        while queue:
            a=queue.pop(0);k=layers[a]+1
            for i in a.inputs:
                for l in i.links:
                    b=l.from_node
                    if layers.get(b,-1)<k:layers[b]=k;queue.append(b)
        rows={}
        for n,z in layers.items():
            rows.setdefault(z,[]).append(n)
        for z,ns in rows.items():
            delta=(len(ns)-1)/2.
            for i,n in enumerate(ns):
                n.location=(1960-238*z,(delta-i)*244-62)
                n.width=181
                if n.type in {'MATH','VECT_MATH'}:n.hide=True
    def node(self,k,tag=''):
        n=self.ng.nodes.new(k)
        if tag:n.label=tag
        return n
    def set(self,p,value):_put(self.ng,p,value)
    def m(self,operation,*values,tag=''):
        n=self.node('ShaderNodeMath',tag)
        n.operation=operation
        for i,v in enumerate(values):self.set(n.inputs[i],v)
        return n.outputs[0]
    def v(self,operation,a,b=None,tag=''):
        n=self.node('ShaderNodeVectorMath',tag)
        n.operation=operation
        self.set(n.inputs[0],a)
        if b is not None:self.set(n.inputs['Scale'] if operation=='SCALE' else n.inputs[1],b)
        return n.outputs['Value' if operation=='DOT_PRODUCT' else 'Vector']
    def dot(self,vec):
        return self.v('DOT_PRODUCT',self.world,vec)
    def image(self,field,u,v,power):
        pair=self.node('ShaderNodeCombineXYZ','Longitude · height')
        self.set(pair.inputs[0],u);self.set(pair.inputs[1],v)
        img=self.node('ShaderNodeTexImage',field)
        img.interpolation='Linear'
        img.extension='REPEAT'
        img.image=_lookup(field)
        self.set(img.inputs[0],pair.outputs[0])
        c=img.outputs[0]
        raw=self.v('MULTIPLY',self.v('MULTIPLY',c,c),c)
        return self.v('SCALE',raw,power),img.outputs['Alpha']
    def dust(self):
        x,y,z=gal_basis();m=self.m
        lon=m('ARCTAN2',self.dot(x),self.dot(y))
        u=m('MULTIPLY_ADD',lon,1./(pi*2.),.5+GAL_LON/(pi*2.))
        v=m('MULTIPLY_ADD',m('ARCSINE',self.dot(z)),1./pi,.5)
        return self.image('interstellar',u,v,.18)
    def planet(self):
        cen,north,east=limb_basis()
        m=self.m
        phi=m('ARCTAN2',self.dot(east),self.dot(north),tag='Around the limb')
        u=m('MULTIPLY_ADD',phi,1./(pi*2.),.5)
        sep=m('ARCCOSINE',self.dot(cen),tag='Range from Earth')
        b=m('MULTIPLY_ADD',sep,1/radians(RADIUS_DEG),-1.)
        h=m('MULTIPLY',m('SIGN',b),m('SQRT',m('ABSOLUTE',b)))
        v=m('MULTIPLY_ADD',h,V0,V0)
        v=m('MAXIMUM',.0017,m('MINIMUM',.9975,v))
        return self.image('eclipse',u,v,48.)
    def stars(self,density):
        # Each 3-D Voronoi cell supplies a potential point spread function.
        # Analytically finite cores make the stars stable during a pan.
        m=self.m;v=self.v
        stars=None
        for i,(sc,sigma,flux,halo,core,fill) in enumerate((
                (209.,.000347,.184,0.,.083,1.42),
                (83.,.000424,.777,.022,.342,1.18),
                (32.,.000594,3.26,.053,.61,1.28))):
            n=self.node('ShaderNodeTexVoronoi',('Unresolved','Field','Primaries')[i])
            n.voronoi_dimensions='3D';n.feature='F1';n.distance='EUCLIDEAN';n.normalize=False
            n.inputs['Scale'].default_value=sc;n.inputs['Randomness'].default_value=1.
            n.inputs['Detail'].default_value=0.
            self.set(n.inputs[0],self.world)
            col=self.node('ShaderNodeSeparateColor','Temperature / radiant power')
            self.set(col.inputs[0],n.outputs['Color'])
            amp=m('MULTIPLY_ADD',col.outputs[1],.82,.18)
            rr=n.outputs['Distance'];r2=m('MULTIPLY',rr,rr)
            fall=-.5/(sc*sigma)**2
            energy=m('EXPONENT',m('MULTIPLY',r2,fall))
            if halo:
                # Scatter is projected only around *visible* stars. A 3-D
                # shell around the focal sphere would create free-floating
                # patches unrelated to an actual source.
                depth=m('MULTIPLY_ADD',v('DOT_PRODUCT',n.outputs['Position'],self.world),sc,-sc)
                scatter=m('MULTIPLY_ADD',m('MULTIPLY',depth,depth),.93,m('MULTIPLY',r2,.07))
                haze=m('EXPONENT',m('MULTIPLY',scatter,fall))
                energy=m('MULTIPLY_ADD',haze,halo,energy)
            energy=m('MULTIPLY',energy,amp)
            energy=m('MULTIPLY',energy,m('MULTIPLY_ADD',density,fill*flux,core*flux))
            blackbody=self.node('ShaderNodeMixRGB','Starlight · warm to icy')
            blackbody.blend_type='MIX';blackbody.use_clamp=False
            self.set(blackbody.inputs[0],m('POWER',col.outputs[0],.52))
            blackbody.inputs[1].default_value=(1.09,.67,.44,1.)
            blackbody.inputs[2].default_value=(.365,.7,1.18,1.)
            lights=v('SCALE',blackbody.outputs[0],energy)
            stars=lights if stars is None else v('ADD',stars,lights)
        return stars

def build(R):
    """Keep the previous world light path. Isolate the camera sky from GI."""
    sc=bpy.context.scene
    if sc.world is None:sc.world=bpy.data.worlds.new('40 · 沉星港')
    w=sc.world
    if not w.node_tree:w.use_nodes=True
    g=w.node_tree
    output=next((n for n in g.nodes if n.type=='OUTPUT_WORLD' and n.is_active_output),None)
    if output is None:output=g.nodes.new('ShaderNodeOutputWorld')
    old=output.inputs['Surface'].links[0].from_socket if output.inputs['Surface'].links else None
    if old is not None and old.node.get("orbital_camera"):return next((n for n in g.nodes if n.get("orbital_controls")),None)
    if not old:
        bg=g.nodes.new('ShaderNodeBackground')
        bg.inputs[0].default_value=(.025,.04,.085,1.); bg.inputs[1].default_value=.24
        old=bg.outputs[0]
    x=output.location.x;y=output.location.y
    sky=g.nodes.new('ShaderNodeGroup');sky.node_tree=_Space().ng;sky.location=(x-216,y-436)
    sky.label='41  ／  大气弧、星团、银河';sky.width=225;sky['orbital_controls']=1
    path=g.nodes.new('ShaderNodeLightPath');path.location=(x-146,y+472)
    camera=g.nodes.new('ShaderNodeBackground');camera.location=(x+75,y-227)
    camera.label="42  ／  视线辐射";camera.inputs[1].default_value=1.
    mix=g.nodes.new('ShaderNodeMixShader');mix.location=(x+345,y);mix.label="43  ／  镜头 · 环境";mix['orbital_camera']=1
    g.links.new(sky.outputs[0],camera.inputs[0])
    g.links.new(path.outputs['Is Camera Ray'],mix.inputs[0])
    g.links.new(old,mix.inputs[1]);g.links.new(camera.outputs[0],mix.inputs[2])
    g.links.new(mix.outputs[0],output.inputs['Surface']);output.location=(x+650,y)
    w.cycles.sampling_method='NONE'
    global atmosphere
    atmosphere=sky.inputs[2]
    return sky

def pose(t):
    # Distant stars should never move with the orbiting suit or camera.
    # The ray direction already includes the animation's attitude.
    # The camera cuts to the deep-space set at 34:11. No second planet.
    if 'atmosphere' in globals():atmosphere.default_value=LIMB_POWER if t<45.5 else 0.
