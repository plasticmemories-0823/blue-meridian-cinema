"""Build the standalone display model or attach to its existing controls."""
import sys,time,pathlib,os,bpy,json,math,importlib
from mathutils import Vector, Matrix, Euler
from collections import Counter
if __name__=='__main__':
    sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import atelier as A, studio
def all_parts(draft=False,stage=True,mode=1.0):
    start=time.perf_counter()
    R=A.init(mode,True)
    for module in ['head','torso','arms','legs','wings','gear','dock','explode']+(['studio'] if stage else []):
        lib=importlib.import_module(module)
        if draft and module=='arms':
            if not hasattr(lib,'_bs'):lib._bs=lambda *_:None
            if not hasattr(lib,'_vn'):lib._vn=lambda *_:None
        if draft and module=='wings' and not hasattr(lib,'build'):
            p=lib._pack(R['pack'])
            for s,lr in lib.SIDES:lib._xc(p,s,lr)
            b=lib._crossbar(p)
            for s,lr in lib.SIDES:
                h,q=lib._outrigger(b,s,lr)
                A.section('05D · DE.'+lr,'DE.'+lr)
                F=lib._WingFace(q)
                for section in ('body','fans','nose','skirt'):
                    if hasattr(lib,'_de_'+section):getattr(lib,'_de_'+section)(F)
        else:lib.build(R)
        print('PART',module,len(bpy.data.objects),round(time.perf_counter()-start,2),flush=True)
    import finish
    finish.horn_glaze()
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    sc['modules']=json.dumps({k:o.name for k,o in R.items() if isinstance(o,bpy.types.Object)},ensure_ascii=False)
    sc['controls']=json.dumps(A.labels,ensure_ascii=False)
    sc['diagram']='https://manual.bandai-hobby.net/menus/detail/2359'
    sc['scale_info']='1:60 · 1 BU = %.5f mm · PG 2570545'%(A.SCALE*1000)
    sc['draft']=draft
    sc.render.filepath='//RX-0_'
    print('STATUS',dict(Counter(o.type for o in sc.objects)),len(bpy.data.materials), 'diagnostics',len(A.DIAG), A.DIAG[:5],flush=True)
    if A.LOG_DIR is not None:
        (A.LOG_DIR/'modelling.json').write_text(json.dumps(A.DIAG,ensure_ascii=False,indent=2),encoding='utf-8')
    return R
def link():
    sc=bpy.context.scene
    A.R.clear();A.R.update({k:bpy.data.objects[v] for k,v in json.loads(sc['modules']).items() if v in bpy.data.objects})
    A.labels.clear();A.labels.update(json.loads(sc['controls']))
    o=A.R['control']
    for k,(id_,_) in A.labels.items():
        A.CTRL[k]=(o,o.modifiers[0].path_from_id()+'.properties.inputs["'+id_+'"]["value"]')
    return A.R
def layout(R):
    sc=bpy.context.scene
    ctrl=R['control']
    for o in bpy.context.selected_objects:o.select_set(False)
    bpy.context.view_layer.objects.active=ctrl;ctrl.select_set(True)
    for a in bpy.context.screen.areas:
        s=a.spaces.active
        if a.type=='VIEW_3D':
            r=s.region_3d
            dr=Vector((.112,-1,.041))
            r.view_rotation=(-dr).to_track_quat('-Z','Y')
            r.view_distance=1507;r.view_location=Vector((0,65,388))
            r.view_perspective='PERSP'
            s.clip_start=.4;s.clip_end=12000;s.lens=66
            s.shading.type='SOLID';s.shading.light='STUDIO'
            s.shading.studio_light='paint.sl';s.shading.color_type='MATERIAL'
            s.shading.show_cavity=True;s.shading.cavity_type='BOTH'
            s.shading.cavity_ridge_factor=.8;s.shading.cavity_valley_factor=1.32
            s.shading.curvature_ridge_factor=.77;s.shading.curvature_valley_factor=1.21
            s.shading.show_object_outline=False
            s.shading.show_specular_highlight=True
            s.shading.background_type='VIEWPORT';s.shading.background_color=(.023,.032,.053)
            s.overlay.show_overlays=True;s.overlay.show_outline_selected=True;s.overlay.show_extras=False
            s.overlay.show_cursor=False;s.overlay.show_text=False
            s.overlay.show_object_origins=False;s.overlay.show_object_origins_all=False
            s.overlay.show_ortho_grid=False
            s.overlay.show_relationship_lines=False;s.overlay.show_floor=False
            s.overlay.show_axis_x=False;s.overlay.show_axis_y=False
            s.show_gizmo=False;s.show_region_ui=False
            s.camera=sc.camera
            r.view_perspective='CAMERA'
            r.view_camera_offset=(0.,0.);r.view_camera_zoom=26.
            s.overlay.show_camera_guides=False;s.overlay.show_camera_passepartout=False
            sc.camera.data.passepartout_alpha=.67
        if a.type=='PROPERTIES':
            try:
                s.pin_id=ctrl;s.use_pin_id=True;s.context='MODIFIER'
            except Exception as ex:print('UI NOTE',ex)
        if a.type=='OUTLINER':
            s.show_restrict_column_viewport=True;s.show_restrict_column_render=True
    bpy.context.workspace.name='01  变身控制  ·  NT-D'
    sc.tool_settings.use_keyframe_insert_auto=False
    sc.frame_start=1;sc.frame_end=1;sc.frame_set(1)
    sc.render.filepath='//RX-0_'
    bpy.context.view_layer.update()
def notes():
    f=pathlib.Path(__file__).with_name('readme_zh.txt')
    if f.exists():bpy.data.texts.new('请先读我  /  RX-0').write(f.read_text(encoding='utf-8-sig'))
def main(args):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Use Blender in background mode with factory settings and no file loaded.')
    if not args or args[1:] not in ([], ['--draft']):
        raise ValueError('Expected: -- <new-file.blend> [--draft]')
    path=args[0]
    draft='--draft' in args
    if path!='nosave':
        dst=pathlib.Path(path).expanduser().resolve()
        if dst.suffix.lower()!='.blend':
            raise ValueError('Expected a .blend output path')
        if dst.exists():
            raise FileExistsError(f'Choose a new destination: {dst}')
        import tempfile
        log_root=dst.parent/'log'
        log_root.mkdir(parents=True,exist_ok=True)
        A.LOG_DIR=pathlib.Path(tempfile.mkdtemp(prefix=dst.stem+'-',dir=log_root))
        print('LOG',A.LOG_DIR,flush=True)
    R=all_parts(draft=draft)
    layout(R);notes()
    A.set_control('u',1.)
    studio.shot('hero',3360)
    bpy.context.scene.render.resolution_x=4096
    studio.settings(bpy.context.scene,72)
    if not draft:studio.device(True)
    if A.DIAG:raise RuntimeError('Geometry or driver warnings: '+str(A.DIAG[:3]))
    bpy.context.preferences.filepaths.save_version=0
    if path!='nosave':
        if dst.exists():
            raise FileExistsError(f'Choose a new destination: {dst}')
        if bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)!={'FINISHED'}:
            raise RuntimeError(f'Could not save {dst}')
        print('FILE',dst,dst.stat().st_size,flush=True)
if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
