"""PG60 | native shell/hinge library. Coordinates refer to the registered drawing."""
import sys, math, os
from math import sin,cos,pi,radians
import bpy, bmesh
from mathutils import Vector,Matrix,Euler,Quaternion
from collections import defaultdict
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
LOG_DIR=None  # Only the standalone builder requests diagnostic files.
Z=(0.,0.,0.)
section_now=None
prefix=''
COLS={}
R={}
MATS={}
labels={}
CTRL={}
counter=defaultdict(int)
DIAG=[]
RENDER=False
MODE=1.0
SCALE=21.7/533/60
def section(name,key=''):
    global section_now,prefix
    name=str(name);prefix=key
    if name not in COLS:
        c=bpy.data.collections.new(name)
        p=name[:2]
        if p in BUCKETS and name!=BUCKETS[p].name:
            BUCKETS[p].children.link(c)
        else:bpy.context.scene.collection.children.link(c)
        if p in COLOR:c.color_tag=COLOR[p]
        COLS[name]=c
    section_now=COLS[name]
    return section_now
def seq(name):
    n=(prefix+' · ' if prefix else '')+str(name)
    counter[n]+=1
    tag='' if counter[n]==1 else ' %02d'%counter[n]
    # Blender has a byte limit on human-readable names
    return n.encode('utf8')[:61-len(tag)].decode('utf8','ignore')+tag
BUCKETS={}
COLOR={'00':'COLOR_04','01':'COLOR_01','02':'COLOR_02','03':'COLOR_03','04':'COLOR_04','05':'COLOR_05','06':'COLOR_06','07':'COLOR_07','80':'COLOR_08','90':'COLOR_08'}
def obj(name,parent,data,at,rot=Z):
    o=bpy.data.objects.new(name,data)
    section_now.objects.link(o)
    if parent is not None:o.parent=parent
    o.location=at
    if rot is not None:o.rotation_euler=tuple(math.radians(t) for t in rot)
    return o
def group(name,parent,at=Z,rot=Z):
    o=obj(seq(name),parent,None,at,rot)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=2.1
    return o
def _panel():
    """Modifier controls use only native RNA properties. Drivers are simple expressions."""
    m=bpy.data.meshes.new('NT-D  /  控制器')
    m.from_pydata([(0,0,-1.7)],[],[])
    o=obj('00  ╱  变身控制  ·  NT-D',None,m,Z)
    o.show_in_front=False
    o.display_type='WIRE';o.hide_render=True
    ng=bpy.data.node_groups.new('RX-0  ·  PERFECTIBILITY','GeometryNodeTree')
    ng.is_modifier=True
    for way in ('INPUT','OUTPUT'):
        ng.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
    def slider(key,label,lo,hi,default,txt,kind='Float',parent=None,fac=False):
        k=ng.interface.new_socket(name=label,in_out='INPUT',socket_type='NodeSocket'+kind,parent=parent)
        k.description=txt
        if kind!='Bool':k.min_value=lo;k.max_value=hi
        k.default_value=default;k.force_non_field=True
        if fac:k.subtype='FACTOR'
        labels[key]=(k.identifier,label)
    primary=ng.interface.new_panel(name='0独角  1毁灭  2解放',default_closed=False)
    slider('u','变身',0,2,1.,'从 0 拖到 2。可在任意中间位置检查同一套零件的转轴和导轨。',parent=primary)
    slider('prop','手持',0,2,0,'0 空手，1 长柄 HJ，2 短柄 BM。持物时右侧外甲保持折叠。','Int',primary)
    slider('split','拆分',0.,1.,0.,'拉开头、胸、腰、四肢和背部总成，查看接口与内衬。调回 0 即可装配。',parent=primary,fac=True)
    slider('light','蓝光',0.,3.,1.18,'控制蓝色骨架自发光强度。独角兽态会自动降低。',parent=primary)
    extra=ng.interface.new_panel(name='姿态与陈列',default_closed=False)
    slider('fill','补光',0.,1.,.26,'在冷色主光和暖白补光之间调节，按 F12 查看。',parent=extra,fac=True)
    slider('yaw','转头',-35.,35.,0.,'角度（度）',parent=extra)
    slider('pitch','俯仰',-14.,14.,0.,'角度（度）',parent=extra)
    slider('el','左肘',0.,90.,0.,'左臂造型。摆动后请检查与身侧装甲的间距。',parent=extra)
    slider('er','右肘',0.,90.,0.,'空手状态下调整右肘，持物时自动定位。',parent=extra)
    slider('hatch','舱盖',0.,1.,0.,'掀开胸甲查看内舱。',parent=extra,fac=True)
    slider('effect','特效',0,1,True,'只控制长柄上两片透明蓝色装饰。','Bool',extra)
    slider('spares','备件',0,1,False,'在机体左侧陈列未装配的手掌、蓝色透明件和挂件。','Bool',extra)
    slider('stand','底座',0,1,False,'陈列模型或单独查看机体。','Bool',extra)
    n=ng.nodes.new('NodeGroupInput');x=ng.nodes.new('NodeGroupOutput');x.location=(420,0)
    # A real, single-vertex settings carrier keeps every field editable in the modifier UI.
    n.location=(-580,260); x.location=(1850,260)
    last=n.outputs[0]
    for j,(key,(identifier,caption)) in enumerate(labels.items()):
        store=ng.nodes.new('GeometryNodeStoreNamedAttribute')
        store.domain='POINT';store.data_type='BOOLEAN' if key in ('effect','spares','stand') else 'INT' if key=='prop' else 'FLOAT'
        store.inputs['Name'].default_value='RX0_'+key
        store.location=(-380+j*198,260);store.label=caption
        ng.links.new(last,store.inputs['Geometry'])
        ng.links.new(next(sock for sock in n.outputs if sock.identifier==identifier),store.inputs['Value'])
        last=store.outputs[0]
    ng.links.new(last,x.inputs[0])
    mod=o.modifiers.new('NT-D','NODES')
    mod.node_group=ng;mod.show_group_selector=False;mod.show_manage_panel=False
    for k,(id_,_) in labels.items(): CTRL[k]=(o,mod.path_from_id()+'.properties.inputs["'+id_+'"]["value"]')
    return o
def set_control(key,x,update=True):
    o=R['control'];data=o.modifiers[0].properties.inputs[labels[key][0]]
    data['value']=type(data['value'])(x)
    o.update_tag()
    if update:bpy.context.view_layer.update()
def get_control(key):
    return CTRL[key][0].path_resolve(CTRL[key][1])
def drive(o,prop,index,expression,variables=None):
    f=o.driver_add(prop,index) if index is not None and index!=-1 else o.driver_add(prop)
    d=f.driver;d.type='SCRIPTED'
    for vname,source in (variables or {'u':'u'}).items():
        target,path=CTRL[source] if isinstance(source,str) else source
        v=d.variables.new();v.name=vname;v.type='SINGLE_PROP'
        v.targets[0].id=target;v.targets[0].data_path=path
    if len(expression)>250: raise ValueError(str(o)+' driver too long '+expression)
    d.expression=expression
    if not d.is_simple_expression:DIAG.append(('unsafe expression',str(o),expression))
    return f
def _f(x): return ('%.9g'%float(x))
def motion(o,closed=Z,turn=Z,span=(0,1),extra=Z,spin=Z,via=Z,arc=Z,phase=(0,1),channel='u'):
    a,b=span;c,d=phase
    t='smoothstep('+_f(a)+','+_f(b)+',u)'
    v='smoothstep('+_f(1+c)+','+_f(1+d)+',u)'
    for path,P,Q,D,k in [('location',closed,extra,via,1.),('rotation_euler',turn,spin,arc,pi/180)]:
        for i in range(3):
            p,q,h=P[i]*k,Q[i]*k,D[i]*k
            if abs(p)+abs(q)+abs(h)<1.e-9: continue
            vals=[_f(getattr(o,path)[i])]
            if abs(p)>1e-9: vals.append(_f(p)+'*(1-'+t+')')
            if abs(q)>1e-9: vals.append(_f(q)+'*'+v)
            if abs(h)>1e-9: vals.append(_f(h)+'*sin(pi*'+t+')')
            drive(o,path,i,'+'.join(vals),{'u':channel})
    return o
def init(mode=1,render=False):
    global MODE,RENDER
    MODE=mode;RENDER=render
    # Only an explicitly authorised independent background, blank file may be built.
    if not bpy.app.background or bpy.data.filepath:raise RuntimeError('Clean, file-less background build required')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for x in (BUCKETS,COLS,R,MATS,CTRL,labels,counter,DIAG):x.clear()
    sc=bpy.context.scene;sc.name='RX-0  /  Perfectibility   ·   1∶60'
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=SCALE;sc.unit_settings.length_unit='CENTIMETERS'
    sc.render.fps=24
    sc.view_settings.view_transform='AgX'
    try: sc.view_settings.look='AgX - Medium High Contrast'
    except TypeError: pass
    section('00  /  总控 · NT-D','')
    for name in ['01  /  头部 · HEAD','02  /  胸腰 · BODY','03  /  肩臂 · ARM','04  /  腿足 · LEG','05  /  背翼 · BACKPACK','06  /  附件 · GEAR','07  /  展台 · DOCK','90  /  摄影 · STUDIO']:
        BUCKETS[name[:2]]=section(name)
    section('00  /  总控 · NT-D','')
    R['control']=o=_panel()
    set_control('u',mode,False)
    R['base']=g=group('RX-0  /  装配基准',None)
    g['BS']=float(mode)
    drive(g,'["BS"]',None,'min(u,1) if p>0 else u',{'u':'u','p':'prop'});CTRL['BS']=(g,'["BS"]')
    g['VN']=float(mode)
    drive(g,'["VN"]',None,'max(u,2*smoothstep(0,1,u)) if p==1 else u',{'u':'u','p':'prop'});CTRL['VN']=(g,'["VN"]')
    R['hips']=motion(group('腰部  /  支撑伸缩',g),closed=(0,0,-27))
    R['body']=motion(group('胸部  /  主轴',R['hips']),closed=(0,0,-9),span=(.1,.73))
    piv=group('颈部  /  姿态',R['body'],(0,-3,481))
    drive(piv,'rotation_euler',2,'v*pi/180',{'v':'yaw'})
    drive(piv,'rotation_euler',0,'v*pi/180',{'v':'pitch'})
    R['head']=group('头部  /  面甲',piv,(0,3,-481))
    R['focus']=group('焦点  /  面罩',R['head'],(0,-22,496))
    R['rear_focus']=group('焦点  /  背架',R['body'],(0,195,402))
    R['pack']=group('背部  /  主架',R['body'])
    for s,side_ in [(1,'L'),(-1,'R')]:
        R['arm.'+side_]=motion(group('肩部  /  展臂.'+side_,R['body']),closed=(-s*5,0,0),span=(.15,.7))
    return R
def material(key):
    if isinstance(key,bpy.types.Material):return key
    if key in MATS:return MATS[key]
    import finish
    m=finish.make(key)
    MATS[key]=m
    return m
def mesh(name,parent,verts,faces,mat='white',bevel=.35,*,smooth=False,indices=None,origin=None):
    n=seq(name)
    m=bpy.data.meshes.new(n)
    V=[tuple(map(float,v)) for v in verts]
    if origin is None:origin=tuple((min(t)+max(t))*.5 for t in zip(*V))
    ox,oy,oz=origin
    F=[tuple(f) for f in faces]
    m.from_pydata([(x-ox,y-oy,z-oz) for x,y,z in V],[],F)
    keys=mat if isinstance(mat,(list,tuple)) else [mat]
    for key in keys:m.materials.append(material(key))
    if indices is not None:
        for f,j in zip(m.polygons,indices):f.material_index=int(j)
    bm=bmesh.new();bm.from_mesh(m)
    if not bm.verts or not bm.faces:raise ValueError(n+' empty geometry')
    if len(V)<1800:
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1.e-5)
    degen=[p for p in bm.faces if p.calc_area()<1.e-7]
    if degen:
        bmesh.ops.delete(bm,geom=degen,context='FACES')
        DIAG.append((n,'degenerate removed',len(degen)))
    # repair both face winding and mirrored parts
    if bm.faces:bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    for f in bm.faces: f.smooth=bool(smooth)
    bm.to_mesh(m);bm.free()
    m.update()
    o=obj(n,parent,m,origin)
    if bevel is not None and bevel>0:
        b=o.modifiers.new('切边  /  Bevel','BEVEL')
        b.width=bevel;b.segments=3 if bevel>=.24 else 2
        b.limit_method='ANGLE';b.angle_limit=radians(24)
        b.affect='EDGES';b.profile=.5;b.use_clamp_overlap=True;b.harden_normals=True
        b.loop_slide=True
        b.show_expanded=False
        # Harden normals keeps planar white paint flat around the edge.
    return o
def loft(name,parent,rings,mat='white',bevel=.35,*,caps=True,origin=None):
    rings=[list(s) for s in rings]
    n=len(rings[0]);k=len(rings)
    if min(n,k)<2 or any(len(s)!=n for s in rings):raise ValueError(str(name)+' inconsistent rings '+str([len(s) for s in rings]))
    verts=[v for s in rings for v in s]
    faces=[]
    for j in range(k-1):
        for i in range(n):
            u=j*n+i;v=j*n+(i+1)%n;faces.append((u,v,v+n,u+n))
    if caps:faces+=[tuple(range(n-1,-1,-1)),tuple(range(n*(k-1),n*k))]
    return mesh(name,parent,verts,faces,mat,bevel,origin=origin)
def plate(name,parent,points,thick,mat='white',bevel=.28,*,origin=None):
    dx,dy,dz=thick;pts=list(points)
    return loft(name,parent,[pts,[(x+dx,y+dy,z+dz) for x,y,z in pts]],mat,bevel,origin=origin)
def face(name,parent,points,y,depth,mat='white',bevel=.28,*,origin=None):
    return plate(name,parent,[(u,y,w) for u,w in points],(0,depth,0),mat,bevel,origin=origin)
def side(name,parent,points,x,depth,mat='white',bevel=.28,*,origin=None):
    return plate(name,parent,[(x,u,w) for u,w in points],(depth,0,0),mat,bevel,origin=origin)
def top(name,parent,points,z,depth,mat='white',bevel=.28,*,origin=None):
    return plate(name,parent,[(u,w,z) for u,w in points],(0,0,depth),mat,bevel,origin=origin)
def rect(x,y,cut=0):
    a=abs(x)*.5;b=abs(y)*.5;c=min(cut,a*.995,b*.995)
    return [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)] if c>0 else [(-a,-b),(a,-b),(a,b),(-a,b)]
def box(name,parent,at,size,mat='white',bevel=.35,rot=Z,cut=0):
    a,b,h=size
    v=top(name,parent,rect(a,b,cut),-.5*h,h,mat,bevel,origin=Z)
    v.location=at;v.rotation_euler=tuple(radians(i) for i in rot)
    return v
def axes(a,b,up=(0,1,0)):
    a,b=Vector(a),Vector(b)
    t=b-a
    if t.length<1e-6:raise ValueError('Length zero: '+str(a))
    k=t.normalized();j=Vector(up)
    if abs(k.dot(j.normalized()))>.99998:j=Vector((0,0,1)) if abs(k.z)<.999 else Vector((1,0,0))
    i=j.cross(k).normalized();j=k.cross(i).normalized()
    return a,b,i,j,k
def cyl(name,parent,a,b,r,mat='steel',bevel=.18,n=24,r2=None):
    a,b,i,j,_=axes(a,b)
    rim=[i*cos(t*2*pi/n)+j*sin(t*2*pi/n) for t in range(n)]
    if r2 is None:r2=r
    return loft(name,parent,[[p+q*x for q in rim] for p,x in [(a,r),(b,r2)]],mat,bevel,origin=(a+b)*.5)
def ring(name,parent,a,b,r,inner,mat='steel',bevel=.12,n=32):
    a,b,i,j,_=axes(a,b)
    rim=[i*cos(t*2*pi/n)+j*sin(t*2*pi/n) for t in range(n)]
    V=[p+q*x for p,x in [(a,r),(b,r),(b,inner),(a,inner)] for q in rim]
    F=[(k*n+q,k*n+(q+1)%n,(k+1)%4*n+(q+1)%n,(k+1)%4*n+q) for k in range(4) for q in range(n)]
    return mesh(name,parent,V,F,mat,bevel,origin=(a+b)*.5)
def ball(name,parent,at,r,mat='steel',n=24):
    a,b,c=(r,r,r) if isinstance(r,(int,float)) else r
    lat=max(4,n//2)
    V=[(a*sin(pi*t/lat)*cos(k*2*pi/n),b*sin(pi*t/lat)*sin(k*2*pi/n),c*cos(pi*t/lat)) for t in range(1,lat) for k in range(n)]+[(0,0,c),(0,0,-c)]
    F=[(k,(k//n)*n+(k+1)%n,(k//n+1)*n+(k+1)%n,k+n) for k in range((lat-2)*n)]
    F+=[(k,(k+1)%n,len(V)-2) for k in range(n)]+[((lat-2)*n+(k+1)%n,(lat-2)*n+k,len(V)-1) for k in range(n)]
    o=mesh(name,parent,V,F,mat,0,smooth=True,origin=Z);o.location=at
    return o
def rod(name,parent,a,b,w,d=None,mat='steel',bevel=.18,up=(0,1,0)):
    a,b,i,j,_=axes(a,b,up);d=w if d is None else d
    return loft(name,parent,[[p+i*x+j*y for x,y in rect(w,d)] for p in (a,b)],mat,bevel,origin=(a+b)*.5)
def line(name,parent,points,r=.16,mat='seam',n=6):
    pts=[Vector(x) for x in points];rows=[]
    for k,p in enumerate(pts):
        t=(pts[min(len(pts)-1,k+1)]-pts[max(0,k-1)]).normalized()
        _,_,i,j,_=axes(Z,t,up=(0,1,0) if k==0 else j)
        rows.append([p+i*(r*cos(q*2*pi/n))+j*(r*sin(q*2*pi/n)) for q in range(n)])
    if (pts[0]-pts[-1]).length<1e-4:
        # A closed seam has no cap at its joint.
        t=(pts[1]-pts[-2]).normalized()
        _,_,i,j,_=axes(Z,t)
        rows[0]=rows[-1]=[pts[0]+i*(r*cos(q*2*pi/n))+j*(r*sin(q*2*pi/n)) for q in range(n)]
        return loft(name,parent,rows,mat,0,caps=False)
    return loft(name,parent,rows,mat,0)
def text(name,parent,body,at,size,mat='ink',rot=(90,0,0),align='CENTER'):
    n=seq(name)
    d=bpy.data.curves.new(n,'FONT');d.body=body;d.size=size;d.align_x=align;d.align_y='CENTER'
    d.resolution_u=3;d.extrude=0.;d.fill_mode='FRONT'
    d.materials.append(material(mat))
    return obj(n,parent,d,at,rot)
