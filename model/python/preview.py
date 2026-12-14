import sys,os,math,time,pathlib,bpy
from mathutils import Vector
from math import sin,cos,radians
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import atelier as A
import importlib
def area(name,at,target,w,h,energy,col):
    data=bpy.data.lights.new(name,'AREA');data.energy=energy
    data.shape='RECTANGLE';data.size=w;data.size_y=h;data.color=col
    o=A.obj(name,None,data,at)
    o.rotation_euler=(Vector(target)-Vector(at)).to_track_quat('-Z','Y').to_euler()
    return o
def look(c,t,az,el,dist):
    d=Vector((sin(radians(az))*cos(radians(el)),-cos(radians(az))*cos(radians(el)),sin(radians(el))))
    c.location=Vector(t)+d*dist;c.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    return d
def direction(spec):
    angle,sep,above=spec.partition(',')
    az,el={'front':(0,0),'rear':(180,0),'side':(90,0),'left':(-90,0),'three':(32,10),'iso':(-42,23),'bottom':(0,-88),'top':(0,88)}.get(angle,(None,0))
    if az==None:az=float(angle)
    if above:el=float(above)
    return az,el
def camera(t,spec,ortho,width):
    sc=bpy.context.scene
    A.section('90.8 拆件校验','Test')
    data=bpy.data.cameras.new('正交');data.type='ORTHO';data.ortho_scale=ortho;data.clip_end=10000
    c=sc.camera=A.obj('检视',None,data,(0,0,0))
    az,el=direction(spec)
    d=look(c,t,az,el,ortho*2+800)
    x=Vector((cos(radians(az)),sin(radians(az)),0));up=x.cross(-d)
    k=max(ortho,95)
    area('上左',Vector(t)+k*(d*.95-x*.84+up*1.21),t,k*1.12,k*1.4,k*k*21,(1,.928,.842))
    area('右侧',Vector(t)+k*(d*.9+x*.9+up*.12),t,k*.84,k*1.3,k*k*9,(.69,.845,1))
    area('轮廓',Vector(t)+k*(-d*.8+x*.72+up*.74),t,k*.5,k*1.2,k*k*19,(.825,.906,1))
    world=sc.world=bpy.data.worlds.new('检视灰底')
    world.color=(.145,.175,.22)
    if world.node_tree:
        b=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
        b.inputs[0].default_value=(.145,.175,.22,1.)
    sc.render.resolution_x=sc.render.resolution_y=width;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='8'
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=int(os.getenv('PG_SAMPLES','4'))
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=2
    sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE'
    if hasattr(sc.cycles,'denoising_use_gpu'):sc.cycles.denoising_use_gpu=False
    sc.cycles.sample_clamp_indirect=3
    return c
def main(args):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Run the preview in background mode with no file loaded.')
    name,mode,spec,xx,yy,zz,scope,px=args[:8]
    import tempfile
    from pathlib import Path
    root=A.BASE/'check'
    root.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='preview-',dir=root))
    if any(Path(s).name!=s or s in ('.','..') for s in (name,mode,spec)):
        raise ValueError('Expected plain module names and preview options')
    t=time.time()
    A.init(float(mode),False)
    if name=='demo':
        import finish
        A.section('00 检视示例','Demo')
        for j,mat in enumerate(finish.DB):
            x,z=j%6*17-42,34-17*(j//6)
            a=A.group(mat,A.R['base'],(x,0,z))
            A.motion(a,(0,3,-4),(45,0,0),extra=(0,4,-2),spin=(0,0,90))
            A.box('外装',a,(0,0,0),(15,7,15),mat,.6,rot=(17,0,28),cut=1.5)
            A.ring('衬框',a,(0,-5,0),(0,-7,0),3.5,2.6,'metal',.24)
            A.cyl('螺栓',a,(0,-4,0),(0,-6.8,0),2.1,'steel',.15,6)
        A.line('缝',A.R['base'],[(0,0,0),(8,0,15),(12,0,15)],.1,'blue')
    else:
        for m in name.split('+'):importlib.import_module(m).build(A.R)
    for kv in args[8:]:
        k,v=kv.split('=');A.set_control(k,float(v),False)
    bpy.context.view_layer.update()
    print('BUILT',name, 'secs',time.time()-t,'objs',len(bpy.data.objects),'diagnostics',A.DIAG[:15],flush=True)
    camera((float(xx),float(yy),float(zz)),spec,float(scope),int(px))
    sc=bpy.context.scene
    sc.render.filepath=str(out/f'{name}_{mode}_{spec}.png')
    print('IMAGE',sc.render.filepath,flush=True)
    if os.getenv('PG_PREVIEW_SAVE')=='1':
        bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{name}_preview.blend'),compress=True)
    if os.getenv('PG_SKIP_RENDER')!='1':bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
