"""Assemble from the clean RX0 file in a private background process and render unclipped HDR plates."""
from pathlib import Path
import sys,os,time,math,traceback,json,random,argparse,importlib
import bpy
from mathutils import Vector,Quaternion,Matrix
ROOT=Path(__file__).resolve().parents[1]
ORIG=ROOT/'model'/'python'
for p in [ORIG,ROOT/'env',ROOT/'thrust',ROOT/'anim',ROOT/'space',ROOT/'src']:
    sys.path.insert(0,str(p))
import atelier as A,build,studio
from timing import *
import flight,optics,beacon,remap,choreography
def stopwatch(tag,t0):
    print('  %s %.3f'%(tag,time.monotonic()-t0),flush=True)
def mic(v):return [round(float(x),7) for x in v]
def mx(m):return [mic(a) for a in m]
def remove_studio():
    sc=bpy.context.scene
    sc.compositor_effects.clear();sc.render.use_compositing=False
    sc.camera=None
    coll=[c for c in sc.collection.children if c.name.startswith('90')]
    drop=set(o for group in coll for o in group.all_objects)
    drop.update([o for o in sc.objects if o.type in ('LIGHT','CAMERA')])
    bpy.data.batch_remove(drop)
    bpy.data.batch_remove([c for c in bpy.data.collections if c.name.startswith('90')])
    bpy.data.orphans_purge(do_recursive=True)
    for m in bpy.data.materials:
        f=m.get('finish')
        if f and (f not in A.MATS or m.name.startswith('传感器')):A.MATS[f]=m
    A.RENDER=True
    sc.render.fps=24;sc.render.fps_base=1.
    sc.frame_start=1;sc.frame_end=N
    sc.frame_set(1);sc.render.film_transparent=False
    return sc
class Shoot:
    def __init__(self,args):
        self.args=args;t0=time.monotonic()
        self.sc=sc=remove_studio();self.R=R=build.link()
        stopwatch('clean',t0)
        self.modules={}
        def pull(name):
            step=time.monotonic()
            if name in args.parts.split(','):
                mod=importlib.import_module(name)
                self.modules[name]=mod
                mod.build(R)
                stopwatch('build '+name,step)
        beacon.world()
        pull('cosmos')
        pull('bay')
        pull('performance')
        pull('drivefx')
        optics.setup(R);beacon.setup(R);choreography.init(R)
        bpy.context.view_layer.update()
        self.hangar=[c for c in bpy.data.collections if c.name.startswith('10')]
        self.solver=sc.view_layers[0];self.solver.name='Film'
        self.last_in=None
        self.settings()
        if args.mb:
            import shutter
            self.shutter_impl=shutter.Shutter(R,args.mb)
        stopwatch('assembled %d objects'%len(sc.objects),t0)
    def settings(self):
        a=self.args
        sc=self.sc
        sc.render.engine='CYCLES'
        if a.cpu:sc.cycles.device='CPU'
        else:
            dev=studio.device()
            print('DEVICE',dev,flush=True)
            if dev=='CPU' and not a.cpu:raise RuntimeError('No supported Cycles GPU. Run again with --cpu.')
        sc.render.resolution_y=a.height;sc.render.resolution_x=(a.width or 2*round(a.height*1.1))
        sc.render.resolution_percentage=100
        sc.render.use_persistent_data=True
        sc.render.use_compositing=False
        sc.render.use_sequencer=False
        sc.cycles.samples=a.spp
        sc.cycles.use_adaptive_sampling=True
        sc.cycles.adaptive_threshold=a.adapt
        sc.cycles.adaptive_min_samples=min(a.spp,8 if a.height>=1080 else 4)
        sc.cycles.max_bounces=4
        sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=2;sc.cycles.transmission_bounces=3
        sc.cycles.transparent_max_bounces=36
        sc.cycles.sample_clamp_indirect=3.65;sc.cycles.sample_clamp_direct=0.
        sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False
        sc.cycles.blur_glossy=.92
        sc.cycles.use_animated_seed=False;sc.cycles.seed=71
        sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX' if a.optix else 'OPENIMAGEDENOISE'
        sc.cycles.denoising_use_gpu=not a.cpu
        sc.cycles.denoising_prefilter='ACCURATE' if a.height>=1080 else 'FAST'
        sc.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        sc.cycles.use_light_tree=True
        sc.render.use_motion_blur=False
        sc.view_settings.view_transform='AgX'
        sc.view_settings.look='AgX - High Contrast';sc.view_settings.exposure=-.49
        self.solver.use_pass_z=not a.png
        sc.render.image_settings.color_mode='RGB'
        if a.png:
            sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='8'
            sc.render.image_settings.compression=20
        else:
            sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16'
            sc.render.image_settings.exr_codec='PIZ'
        sc.render.use_file_extension=True
    def set(self,s,meta=True,updatecam=True):
        t=remap.clock(s);R=self.R
        inside=t<45.5
        if self.last_in!=inside:
            for c in self.hangar:c.hide_render=not inside
            self.last_in=inside
        R["curve"]=choreography.apply(R,s)
        flight.pose(R,t)
        for key in ('bay','performance','drivefx','cosmos'):
            if key not in self.modules or (key=='bay' and not inside):continue
            obj=self.modules[key]
            if hasattr(obj,'realtime'):obj.realtime(s)
            obj.pose(t)
            if key=='performance':bpy.context.view_layer.update()
        bpy.context.view_layer.update()
        beacon.pose(t,R)
        if updatecam:optics.apply(t,R)
        bpy.context.view_layer.update()
        if meta:return self.meta(s,t)
    def meta(self,s,t):
        R=self.R;c=R['cine.cam'];cam=c.data
        p={}
        def mark(label,ob,v=(0,0,0)):
            if ob in R:p[label]=mic(R[ob].matrix_world@Vector(v))
        mark('face','head',(0,-23,497));mark('brow','head',(0,-27,509))
        mark('eyeL','head',(6,-21,498));mark('eyeR','head',(-6,-21,498))
        mark('core','body',(0,-53,437));mark('back','body',(0,228,416))
        mark('belt','hips',(0,-52,354));mark('cable','umbilical_socket');mark('end','umbilical_plug')
        mark('emit','emit');mark('tip','emit',(0,0,60));mark('aim','emit',(0,0,1000))
        for side,sign in [('R',-1),('L',1)]:
            mark('wing'+side,'body',(sign*187,171,527))
            mark('shoulder'+side,'arm.'+side,(sign*106,-26,448))
            if 'cine.knee.'+side in R:mark('knee'+side,'cine.knee.'+side)
            else:mark('knee'+side,'base',(sign*67,-8,253))
        if round(s*24)>=970:
            from kinetic import surface
            p.update(surface(s*24.))
        return dict(s=s,t=t,i=shot(t),camera=mx(c.matrix_world),lens=cam.lens,focus=cam.dof.focus_distance,
            iris=cam.dof.aperture_fstop,form=form(t),root=mx(R['base'].matrix_world),anchors=p,
            jets=[(mic(a),mic(b),float(br)) for a,b,br in self.modules['drivefx'].points()] if 'drivefx' in self.modules else [],
            size=[self.sc.render.resolution_x,self.sc.render.resolution_y])
    def render(self,idx,folder):
        start=time.monotonic()
        s=idx/FPS
        path=folder/('%05d'%idx)
        meta=path.with_suffix('.json')
        final=path.with_suffix('.png' if self.args.png else '.exr')
        if not self.args.force and meta.exists() and final.exists():return
        if self.args.mb:self.shutter_impl.reset()
        data=self.set(s)
        if self.args.onlymeta:
            meta.write_text(json.dumps(data),encoding='utf-8')
            return
        if self.args.mb and idx>0:
            self.shutter(s,data)
        if self.args.save and idx==self.indices[0]:
            bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work'/'lighting.blend'),compress=True,copy=True)
        dt=time.monotonic()-start
        print('BEGIN FRAME %05d, s=%.3f  t=%.4f  shot=%d   evaluation=%.3fs'%(idx,s,data['t'],data['i'],dt),flush=True)
        self.sc.render.filepath=str(final)
        self.sc.render.use_overwrite=True
        res=bpy.ops.render.render(write_still=True)
        if res!={'FINISHED'} or not final.exists() or final.stat().st_size<4096:raise RuntimeError('Output missing '+str(final))
        data['brace_angle']=float(bpy.data.objects['BS · WW10 · 双片翻转'].rotation_euler.y)
        data['render_seconds']=round(time.monotonic()-start,4)
        data['samples']=self.args.spp
        data['aperture_choreography']=self.R['curve']
        data['horn_angle']=float(next(o for o in self.sc.objects if o.name.startswith('HD · A1 · 天线开合')).rotation_euler.z)
        data['mask_angle']=float(next(o for o in self.sc.objects if o.name.startswith('HF · B20 · 面罩下翻')).rotation_euler.x)
        if idx>=1044 and abs(data['horn_angle'])>.01:raise RuntimeError('Crest not deployed')
        if idx<1021 and abs(data['horn_angle'])<1.54:raise RuntimeError('Crest opened early')
        if idx>=1046 and data['mask_angle']>-1.89:raise RuntimeError('Mask not stowed')
        temp=meta.with_suffix('.saving');temp.write_text(json.dumps(data),encoding='utf-8');temp.replace(meta)
        print('COMPLETE FRAME %05d in %.3f  s=%.4f   %d bytes'%(idx,time.monotonic()-start,s,final.stat().st_size),flush=True)
    def run(self,ids):
        self.indices=ids
        folder=ROOT/self.args.out
        folder.mkdir(exist_ok=True,parents=True)
        for idx in ids:self.render(idx,folder)
        print('FINISHED',len(ids),self.args.out,flush=True)
    def shutter(self,s,data):
        self.shutter_impl.apply(s,data)
def parse():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parts',default='cosmos,bay,performance,drivefx')
    ap.add_argument('--spp',type=int,default=8)
    ap.add_argument('--height',type=int,default=384)
    ap.add_argument('--width',type=int,default=0)
    ap.add_argument('--adapt',type=float,default=.025)
    ap.add_argument('--mb',type=float,default=0.)
    ap.add_argument('--out',default='check/start')
    for switch in ('png','optix','cpu','force','save','onlymeta'):
        ap.add_argument('--'+switch,action='store_true')
    ap.add_argument('--frames',nargs='+',required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    ids=[]
    for term in args.frames:
        if ':' in term:ids+=list(range(*map(int,term.split(':'))))
        elif term.startswith('s'):ids.append(round(float(term[1:])*FPS))
        elif term.startswith('t'):ids.append(round(remap.real(float(term[1:]))*FPS))
        else:ids.append(int(term))
    return args,ids
if __name__=='__main__':
    args,ids=parse()
    if not bpy.app.background or 'PG60_' not in bpy.data.filepath:raise RuntimeError('Use independent render session')
    obj=Shoot(args)
    obj.run(ids)
