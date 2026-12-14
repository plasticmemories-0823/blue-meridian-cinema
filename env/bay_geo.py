"""Procedural hard-surface stagecraft for the Meridien dock.

Local artist axes on a Face are right, up, and towards the viewer. The datum
of an applied panel is its visible face. Positive z in a world Face is up.
No context-dependent operators. One part = one exchangeable mesh.
"""
from math import cos,sin,sqrt,hypot,pi
from mathutils import Vector,Matrix
import bpy, os, time
from pathlib import Path

# Scene-linear base, metallic, perceptual roughness. The light alloy is reserved
# for exposed working edges so the machine silhouette keeps the highest value.
METALS={
    'void':((.008,.013,.023),.24,.62),
    'rubber':((.022,.03,.042),.11,.61),
    'carbon':((.035,.049,.066),.52,.46),
    'black':((.049,.063,.086),.84,.345),
    'blue':((.024,.073,.115),.51,.414),
    'rust':((.145,.052,.031),.39,.51),
    'hull':((.098,.134,.163),.56,.423),
    'armor':((.169,.197,.230),.47,.414),
    'shell':((.277,.300,.303),.43,.39),
    'alloy':((.271,.326,.385),.85,.308),
    'rail':((.31,.355,.388),.91,.226),
    'edge':((.31,.347,.381),.78,.314),
    'mirror':((.041,.147,.190),.65,.091),
    'deck':((.071,.098,.129),.68,.321),
    'tread':((.119,.145,.166),.66,.345),
    'ceramic':((.339,.353,.337),.24,.411),
    'paint':((.655,.660,.578),.23,.474),
    'mark':((.52,.202,.041),.41,.403),
    'hazard':((.776,.313,.048),.36,.401),
    'tape':((.73,.47,.097),.25,.487),
    'oxidized':((.168,.123,.075),.81,.365),
    'copper':((.414,.18,.064),.71,.318),
}
GLOW={
    'lamp': ((.719,.878,1),3.8),
    'spot': ((.503,.746,1),5.3),
    'strip': ((.317,.572,1.),2.24),
    'pilot': ((.168,.434,.616),1.016),
    'sodium': ((1.,.319,.052),5.2),
    'lampwarm': ((1.,.625,.292),3.53),
    'red': ((1.,.051,.008),3.4),
    'ready': ((.068,.958,.674),2.58),
    'room': ((.583,.695,.753),.986),
}
MATS={}
SOCKET={}
FONTS={}
OBJECTS={}
LABELS=[]
COLLECTION=None
START=0.
COUNT=0
TRI=0
TOTAL_VERTS=0

def mat(key):
    if key in MATS:return MATS[key]
    m=bpy.data.materials.new('G07 / '+key)
    MATS[key]=m
    if m.node_tree is None:m.use_nodes=True
    tree=m.node_tree
    def n(typ,x,y):
        o=tree.nodes.new(typ)
        o.location=(x,y)
        return o
    link=tree.links.new
    output=next(nd for nd in tree.nodes if nd.type=='OUTPUT_MATERIAL')
    bs=next(nd for nd in tree.nodes if nd.type=='BSDF_PRINCIPLED')
    if key in GLOW:
        rgb,power=GLOW[key]
        m.diffuse_color=(*rgb,1.)
        e=n('ShaderNodeEmission',0,0)
        e.inputs[0].default_value=(*rgb,1.)
        e.inputs[1].default_value=power
        link(e.outputs[0],output.inputs[0])
        if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
        SOCKET[key]=e.inputs[1]
        return m
    rgb,mt,rg=METALS[key]
    m.diffuse_color=(*rgb,1.)
    m.metallic=mt;m.roughness=rg
    bs.inputs['Base Color'].default_value=(*rgb,1.)
    bs.inputs['Roughness'].default_value=rg
    bs.inputs['Metallic'].default_value=mt
    if key in ('void','rubber','blue','mirror','copper','rust','oxidized','mark','hazard','ceramic'):return m
    coord=n('ShaderNodeTexCoord',-1290,0)
    pos=coord.outputs['Object']
    if key in ('deck','rail','tread'):
        mult=n('ShaderNodeVectorMath',-1060,-185);mult.operation='MULTIPLY'
        mult.inputs[1].default_value=(1.65,.368,1.2)
        link(pos,mult.inputs[0]);pos=mult.outputs[0]
    noi=n('ShaderNodeTexNoise',-811,-100)
    link(pos,noi.inputs[0])
    noi.inputs['Scale'].default_value=.038 if key not in ('rail','alloy','edge') else .173
    noi.inputs['Detail'].default_value=3.5
    noi.inputs['Roughness'].default_value=.632
    tint=n('ShaderNodeValToRGB',-522,247)
    a,b=tint.color_ramp.elements
    a.position=.19;b.position=.794
    a.color=(*(v*.74 for v in rgb),1);b.color=(*(v*1.23 for v in rgb),1)
    link(noi.outputs[0],tint.inputs[0]);link(tint.outputs[0],bs.inputs['Base Color'])
    rough=n('ShaderNodeMath',-458,-10);rough.operation='MULTIPLY_ADD'
    raw=.417 if key in ('deck','tread','armor','rail') else .305
    rough.inputs[1].default_value=raw;rough.inputs[2].default_value=rg-.5*raw
    link(noi.outputs[0],rough.inputs[0]);link(rough.outputs[0],bs.inputs['Roughness'])
    if key in ('deck','hull','tread','shell','armor'):
        bump=n('ShaderNodeBump',-219,-272)
        bump.inputs['Distance'].default_value=.218
        bump.inputs['Strength'].default_value=.195
        link(noi.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    return m

def material_value(key, mult):
    q=SOCKET.get(key)
    if q is not None:
        x=GLOW[key][1]*mult
        if abs(q.default_value-x)>.0001:q.default_value=x

def start(label):
    global COLLECTION,START,COUNT,TRI,TOTAL_VERTS
    START=time.perf_counter()
    MATS.clear();OBJECTS.clear();SOCKET.clear();LABELS.clear();FONTS.clear()
    COUNT=0;TRI=0;TOTAL_VERTS=0
    COLLECTION=bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(COLLECTION)
    return COLLECTION

def register(name,data=None,parent=None):
    if name in OBJECTS:raise KeyError('Bay object name conflict '+name)
    o=bpy.data.objects.new('G07 / '+name,data)
    COLLECTION.objects.link(o)
    if parent is not None:o.parent=parent
    OBJECTS[name]=o
    return o

def get_font(art):
    if art in FONTS:return FONTS[art]
    name=dict(letter='FRAMDCN.TTF',number='AGENCYB.TTF',type='consolab.ttf',detail='bahnschrift.ttf')[art]
    system=os.environ.get('WINDIR')
    fonts=os.environ.get('BM_FONT_DIR') or (os.path.join(system,'Fonts') if system else None)
    path=os.path.join(fonts,name) if fonts else ''
    if os.path.exists(path):vf=bpy.data.fonts.load(path,check_existing=True)
    else:vf=bpy.data.fonts[0]
    FONTS[art]=vf
    return vf

def bake_labels():
    """Convert text in one pass, embedding geometry without relying on fonts."""
    global TRI,TOTAL_VERTS
    if not LABELS:return
    glyphs={}
    for data in LABELS:
        string,art=data[:2]
        key=string,art
        if key in glyphs:continue
        curve=bpy.data.curves.new('G07 stamp','FONT')
        curve.body=string
        curve.font=get_font(art)
        curve.align_x='CENTER';curve.align_y='CENTER'
        curve.resolution_u=3
        curve.offset=0
        s=bpy.data.objects.new('G07 / typesetting',curve)
        COLLECTION.objects.link(s)
        glyphs[key]=s
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    templates={}
    for key,o in glyphs.items():
        src=o.evaluated_get(dg)
        mesh=src.to_mesh()
        verts=[v.co.xy.copy() for v in mesh.vertices]
        polys=[p.vertices[:] for p in mesh.polygons]
        src.to_mesh_clear()
        if not verts:continue
        x0=min(v.x for v in verts);y0=min(v.y for v in verts)
        width=max(v.x for v in verts)-x0;height=max(v.y for v in verts)-y0
        if min(width,height)<.00001:continue
        templates[key]=([((v.x-x0)/width-.5,(v.y-y0)/height-.5) for v in verts],polys,width/height)
    for obj in glyphs.values():
        curve=obj.data;bpy.data.objects.remove(obj,do_unlink=True);bpy.data.curves.remove(curve)
    # Labels are thin screen-printed ink just proud of the coating.
    groups={}
    for string,art,carrier,k,p,x,y,w,h in LABELS:
        if (string,art) not in templates:continue
        verts,polys,aspect=templates[string,art]
        if not w:w=h*aspect
        if not h:h=w/aspect
        if carrier not in groups:
            parent=OBJECTS[carrier]
            groups[carrier]=Part('Ink · '+carrier,parent)
        part=groups[carrier]
        points=[p+x*(q*w)+y*(r*h) for q,r in verts]
        part.append(points,polys,k)
    for g in groups.values(): g.finish()
    LABELS.clear()

def finish():
    bake_labels()
    result={'objects':len(OBJECTS),'meshes':sum(o.type=='MESH' for o in OBJECTS.values()),
            'triangles':TRI,'verts':TOTAL_VERTS,'solids':COUNT,'materials':len(MATS),
            'seconds':round(time.perf_counter()-START,3)}
    print('GANTRY METRICS',result,flush=True)
    return result

class Part:
    def __init__(self,name,parent=None):
        self.name=name
        self.parent=parent
        self.verts=[];self.polys=[];self.idx=[];self.slots={}
        self.tri=0
    def append(self,v,f,m,flip=False,bevel_start=0,rim=None):
        global COUNT
        COUNT+=1
        offset=len(self.verts)
        self.verts.extend(v)
        mi=self.slots.setdefault(m,len(self.slots))
        ri=self.slots.setdefault(rim,len(self.slots)) if rim else mi
        polys=self.polys;idx=self.idx
        for j,face in enumerate(f):
            polys.append(tuple(offset+i for i in (face[::-1] if flip else face)))
            idx.append(mi if not rim or j<bevel_start else ri)
            self.tri+=len(face)-2
    def finish(self):
        global TRI,TOTAL_VERTS
        mesh=bpy.data.meshes.new('G07 · '+self.name)
        mesh.from_pydata(self.verts,[],self.polys)
        for key in self.slots:mesh.materials.append(mat(key))
        mesh.polygons.foreach_set('material_index',self.idx)
        mesh.update()
        TRI+=self.tri;TOTAL_VERTS+=len(self.verts)
        obj=register(self.name,mesh,self.parent)
        self.verts.clear();self.polys.clear();self.idx.clear()
        return obj
    def frame(self,o=(0,0,0),x=(1,0,0),y=(0,1,0)):
        return Face(self,o,x,y)

def rect(x,y,w,h,c=0):
    x0=x-w*.5;x1=x+w*.5;y0=y-h*.5;y1=y+h*.5
    if not c:
        return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    c=min(.494*min(w,h),c)
    return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),
            (x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]

def inset(pts,b):
    # For convex silhouettes in positive winding. Keep a genuine planar edge.
    q=[]
    for i,(x,y) in enumerate(pts):
        a1,b1=pts[i-1];a2,b2=pts[(i+1)%len(pts)]
        dx,dy=x-a1,y-b1;du,dv=a2-x,b2-y
        h=hypot(dx,dy);k=hypot(du,dv)
        if h<1.e-7 or k<1.e-7:raise ValueError('Coincident silhouette points')
        dx/=h;dy/=h;du/=k;dv/=k
        j=min(b/max(.16,1+dx*du+dy*dv),.422*min(h,k))
        q.append((x-j*(dy+dv),y+j*(dx+du)))
    return q

def extrude_faces(n, bevel):
    f=[tuple(range(n-1,-1,-1)),tuple(range((2 if bevel else 1)*n,(3 if bevel else 2)*n))]
    for level in range(2 if bevel else 1):
        shift=n*level
        for i in range(n):
            a=shift+i;b=shift+(i+1)%n
            f.append((a,b,b+n,a+n))
    return f

def basis(v):
    z=v.normalized()
    a=Vector((0,0,1)) if abs(z.z)<.915 else Vector((0,1,0))
    x=a.cross(z).normalized()
    return x,z.cross(x)

class Face:
    __slots__=('part','p','x','y','z','flip')
    def __init__(self,part,o=(0,0,0),x=(1,0,0),y=(0,1,0),z=None):
        self.part=part;self.p=Vector(o);self.x=Vector(x);self.y=Vector(y)
        self.z=Vector(z) if z is not None else self.x.cross(self.y)
        self.flip=self.x.cross(self.y).dot(self.z)<0
    def pt(self,u,v,w):
        return self.p+self.x*u+self.y*v+self.z*w
    def vec(self,u,v,w):
        return self.x*u+self.y*v+self.z*w
    def sub(self,u=0,v=0,w=0,axis=1,roll=0,host=None):
        c,s=cos(roll),sin(roll)
        return Face(host or self.part,self.pt(u,v,w),self.vec(axis*c,axis*s,0),self.vec(-s,c,0),self.z)
    def orient(self,p,x,y,host=None):
        a=self.vec(*x);b=self.vec(*y);z=a.cross(b)
        if self.flip:z=-z
        return Face(host or self.part,self.pt(*p),a,b,z)
    def P(self,mat,pts,d,t,bev=0,rim=None):
        if t<=0:raise ValueError((mat,pts,d,t))
        n=len(pts)
        area=sum(x*pts[(i+1)%n][1]-y*pts[(i+1)%n][0] for i,(x,y) in enumerate(pts))
        if area<0:pts=pts[::-1]
        if abs(area)<1e-5:raise ValueError((mat,pts,d,t))
        p=self.p;x=self.x;y=self.y;z=self.z
        xy=[p+x*u+y*v for u,v in pts]
        b=min(bev,.835*t)
        vertices=[a+z*(d-t) for a in xy]+[a+z*(d-b) for a in xy]
        if b:
            vertices.extend([p+x*u+y*v+z*d for u,v in inset(pts,b)])
        self.part.append(vertices,extrude_faces(n,b),mat,self.flip,n+2,rim)
    def B(self,mat,u,v,w,h,d,t=2,c=0,b=0,rim=None):
        self.P(mat,rect(u,v,w,h,c),d,t,min(b,w*.366,h*.366),rim)
    def C(self,mat,u,v,r,d,t=2,n=8,b=0,rim=None,ang=0):
        step=2*pi/n
        self.P(mat,[(u+r*cos(i*step+ang),v+r*sin(i*step+ang)) for i in range(n)],d,t,min(b,r*.25),rim)
    def bar(self,mat,a,b,w,h=None,roll=None):
        # oriented box; cap axes perpendicular to its long axis
        if h is None:h=w
        a=self.pt(*a);b=self.pt(*b);v=b-a
        x,y=basis(v)
        if roll:
            c,s=cos(roll),sin(roll)
            x,y=c*x+s*y,-s*x+c*y
        x*=w*.5;y*=h*.5
        self.part.append([q+r for q in (a,b) for r in (-x-y,x-y,x+y,-x+y)],extrude_faces(4,False),mat)
    def tube(self,mat,a,b,r,n=8,r2=None):
        a=self.pt(*a);b=self.pt(*b);x,y=basis(b-a)
        cs=[x*cos(i*2*pi/n)+y*sin(i*2*pi/n) for i in range(n)]
        self.part.append([a+k*r for k in cs]+[b+k*(r if r2 is None else r2) for k in cs],extrude_faces(n,False),mat)
    def stripe(self,mat,a,b,w,d,t=.34):
        x,y=a;u,v=b
        l=hypot(v-y,u-x);sx=(v-y)*w/(2*l);sy=(x-u)*w/(2*l)
        self.P(mat,[(x+sx,y+sy),(u+sx,v+sy),(u-sx,v-sy),(x-sx,y-sy)],d,t)
    def zaps(self,u,v,count,pitch,width,height,d,mat='tape',skew=.42):
        h=height*.5
        t=skew*h
        for j in range(count):
            x=u+(j-(count-1)*.5)*pitch
            self.P(mat,[(x-t-width*.5,v-h),(x-t+width*.5,v-h),(x+t+width*.5,v+h),(x+t-width*.5,v+h)],d,.213)
    def bolt(self,u,v,d,r=2.4):
        self.C('void',u,v,r,d+.375,.69,8)
        self.C('alloy',u,v,r*.67,d+.671,.47,6)
    def text(self,string,mat,u,v,d,h,w=0,art='letter',turn=0):
        x=-self.x if self.flip else self.x
        y=self.y
        if turn:
            c,s=cos(turn),sin(turn)
            x,y=c*x+s*y,-s*x+c*y
        LABELS.append((string,art,self.part.name,mat,self.pt(u,v,d),x,y,w,h))
    def warning(self,u,v,w,h,d,base='void',hot='hazard'):
        self.B(base,u,v,w,h,d,.7)
        n=max(1,round(w/(h*1.55)))
        pitch=(w-1)/n
        self.zaps(u,v,n,pitch,.51*pitch,.90*h,d+.19,hot,.49)

def wash(name,p,target,width,height,watts,color,spread=pi,shadows=False):
    d=bpy.data.lights.new('G07 L · '+name,'AREA')
    d.shape='RECTANGLE';d.size=width;d.size_y=height
    d.energy=watts;d.color=color;d.spread=spread
    d.use_shadow=shadows
    o=register(name,d)
    o.location=p;o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    return o
