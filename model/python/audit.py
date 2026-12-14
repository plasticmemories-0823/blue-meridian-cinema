"""Offline inspection of the native file. No modelling is done here."""
import sys,math,os,pathlib,bpy,bmesh,time,json
from collections import Counter,defaultdict
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
if __name__=='__main__':
    sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import atelier as A,build
R=build.link()
S=bpy.context.scene
def meta(o):
    return o.users_collection[0].name if o.users_collection else ''
kmap={o.name:c.name for c in bpy.data.collections for o in c.objects}
MESH=[o for o in bpy.data.objects if o.type=='MESH' and kmap[o.name][:2] in ('01','02','03','04','05','06','07')]
def configure(**kwargs):
    for key,val in kwargs.items():A.set_control(key,val,False)
    A.R['control'].update_tag(refresh={'OBJECT','DATA'})
    bpy.context.view_layer.update()
def checkmesh(m):
    bm=bmesh.new();bm.from_mesh(m)
    # Measurements are kept in the reference chart's units.
    faults={}
    non=sum(not e.is_manifold for e in bm.edges)
    wind=sum(not e.is_contiguous for e in bm.edges if e.is_manifold)
    neg=bm.calc_volume(signed=True)
    zero=sum(f.calc_area()<1.e-9 for f in bm.faces)
    loose=sum(not v.link_edges for v in bm.verts)
    if non:faults['boundary']=non
    if wind:faults['winding']=wind
    if neg<=1e-10:faults['vol']=round(neg,9)
    if zero:faults['area']=zero
    if loose:faults['loose']=loose
    bm.free()
    return faults
def shape(o):
    r=tuple(o.scale)
    if any(abs(i-1)>1.e-5 for i in r):return [round(i,6) for i in r]
def static():
    dg=bpy.context.evaluated_depsgraph_get()
    # Make optional meshes available for dependency graph computation even when hidden.
    stats=defaultdict(lambda:Counter())
    flaws={'base':{},'evaluated':{},'transforms':{}}
    done=set()
    for p in (1,2):
        configure(u=1,prop=p,stand=1,spares=1,effect=1)
        dg=bpy.context.evaluated_depsgraph_get()
        for o in MESH:
            if o.name in done or o.hide_viewport:continue
            label=kmap[o.name][:2]
            done.add(o.name)
            stats[label]['mesh']+=1
            for k,m in [('base',o.data),('evaluated',o.evaluated_get(dg).data)]:
                stats[label][k+'_verts']+=len(m.vertices)
                stats[label][k+'_tris']+=len(m.loops)-2*len(m.polygons)
                faults=checkmesh(m)
                if faults:flaws[k][o.name]=faults
            if shape(o):flaws['transforms'][o.name]=shape(o)
    assert len(done)==len(MESH), (len(done),len(MESH))
    configure(u=1,prop=0,stand=0,spares=0)
    mats=sorted({m.name for o in MESH for m in o.data.materials if m})
    return {'stats':stats,'flaws':flaws,'materials':mats}
def driver_stats():
    seen=set();issues=[];total=0
    for o in list(bpy.data.objects)+[m.node_tree for m in bpy.data.materials if m.node_tree]+list(bpy.data.cameras)+list(bpy.data.lights):
        if not o.animation_data:continue
        for f in o.animation_data.drivers:
            total+=1;d=f.driver
            if not d.is_simple_expression or not f.is_valid or not d.is_valid:
                issues.append((o.name,f.data_path,f.array_index,d.expression,d.is_valid,d.is_simple_expression))
            for v in d.variables:
                t=v.targets[0]
                key=(t.id.name if t.id else '-',t.data_path)
                if key in seen:continue
                seen.add(key)
                try:t.id.path_resolve(t.data_path)
                except Exception as ex:issues.append(('target',str(key),str(ex)))
    return dict(drivers=total,variables=len(seen),issues=issues)
def bounds(obs):
    xyz=[o.matrix_world @ Vector(v) for o in obs for v in o.bound_box]
    b=np.asarray(xyz)
    return {'min':b.min(axis=0).round(4).tolist(),'max':b.max(axis=0).round(4).tolist(),'size_cm':((b.max(axis=0)-b.min(axis=0))*A.SCALE*100).round(4).tolist()}
def exact_bounds(obs,dg):
    a=np.ones(3)*1e8;b=-a
    for o in obs:
        ev=o.evaluated_get(dg);me=ev.data
        v=np.zeros(len(me.vertices)*3,dtype=np.float32)
        me.vertices.foreach_get('co',v)
        mat=np.asarray(ev.matrix_world)
        vv=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        if len(vv):
            a=np.minimum(a,vv.min(axis=0));b=np.maximum(b,vv.max(axis=0))
    return {'min':a.round(4).tolist(),'max':b.round(4).tolist(),'size_cm':((b-a)*A.SCALE*100).round(4).tolist()}
def kit_metrics(state):
    configure(u=state,prop=0,stand=0,spares=0,yaw=0,pitch=0)
    dg=bpy.context.evaluated_depsgraph_get()
    ret={}
    for label,gs in [('model','01 02 03 04 05'),('body','01 02 03 04'),('head','01'),('legs','04'),('pack','05')]:
        objs=[o for o in MESH if kmap[o.name][:2] in gs and not o.hide_viewport]
        ret[label]=exact_bounds(objs,dg)
    ret['grip']=[round(i,3) for i in R['grip'].matrix_world.translation]
    return ret
def motion(steps):
    mark=[]
    ctl=list(A.labels)
    for v in [0.,1.,2.]:
        configure(u=v,prop=0,stand=False,spares=False,yaw=0,pitch=0,el=0,er=0)
        mark.append(np.array([o.matrix_world for o in MESH if kmap[o.name][:2] in ['01','02','03','04','05']]))
    tracks=[o for o in MESH if kmap[o.name][:2] in ['01','02','03','04','05']]
    p0=mark[0]
    changes=defaultdict(lambda:Counter())
    for i,o in enumerate(tracks):
        label=kmap[o.name][:2]
        changes[label]['parts']+=1
        for k,x,y in (('deploy',mark[0][i],mark[1][i]),('release',mark[1][i],mark[2][i])):
            changes[label][k]+=int(not np.allclose(x,y,rtol=1e-6,atol=1e-5))
    old=None;faults=[];out=[];mmax=[]
    for state in np.linspace(0,2,steps):
        configure(u=state)
        mx=np.asarray([o.matrix_world for o in tracks])
        diff=np.max(abs(np.linalg.det(mx[:,:3,:3])-1))
        if not np.isfinite(mx).all() or diff>3e-5:faults.append([float(state),'matrix invalid',float(diff)])
        if old is not None:
            moved=np.linalg.norm(mx[:,:3,3]-old[:,:3,3],axis=1)
            j=int(np.argmax(moved));mmax.append((float(moved[j]),tracks[j].name,round(float(state),4)))
        old=mx.copy()
        z=R['body'].matrix_world.translation.z
        if not (-36.01<=z<=.01):faults.append([float(state),'body',z])
        if len(out) and out[-1][1]>z+.005:faults.append([float(state),'nonmonotonic',z])
        out.append([round(float(state),5),round(z,4)])
    configure(u=0.)
    end=np.array([o.matrix_world for o in tracks])
    rev=float(np.max(abs(p0-end)))
    return {'samples':steps,'changes':changes,'faults':faults,'residual':rev,'largest_displacements':sorted(mmax,reverse=True)[:7],'body_z':out}
def options():
    tests=[]
    for u,p,stand,spares,effect,yaw,pitch,hatch in [(1,1,0,0,1,-12,4,.5),(0,1,1,0,1,0,0,0),(2,1,1,1,0,0,0,1),(1,2,0,0,1,0,0,0),(2,0,0,0,1,0,0,0)]:
        configure(u=u,prop=p,stand=stand,spares=spares,effect=effect,yaw=yaw,pitch=pitch,hatch=hatch)
        vis=Counter();rend=Counter()
        for o in MESH:
            co=kmap[o.name][:4]
            if co[:2] in ('06','07'):
                if not o.hide_render:rend[co]+=1
                if not o.hide_viewport:vis[co]+=1
        tests.append([u,p,stand,spares,effect,dict(vis),dict(rend),[round(x,1) for x in R['grip'].matrix_world.translation],round(R['base']['VN'],3),round(R['base']['BS'],3)])
    return tests
def main(args):
    if not bpy.app.background or not bpy.data.filepath:
        raise RuntimeError('Load the standalone .blend in Blender background mode.')
    if not args or pathlib.Path(args[0]).suffix.lower()!='.json':
        raise ValueError('Expected: -- <new-report.json> [static] [size] [options] [motion]')
    report=pathlib.Path(args[0])
    if report.exists():
        raise FileExistsError(f'Choose a new destination: {report}')
    report.parent.mkdir(parents=True,exist_ok=True)
    start=time.monotonic();out={}
    keys=args[1:]
    if 'static' in keys:
        out['assets']=static();print('MESH WARNING',[(k,len(v)) for k,v in out['assets']['flaws'].items()],flush=True)
    out['file']=pathlib.Path(bpy.data.filepath).name
    out['master']=dict(Counter(o.type for o in bpy.data.objects))
    out['controllers']=driver_stats()
    out['scene']={'external':[str(p) for p in bpy.utils.blend_paths(absolute=True) if p and not pathlib.Path(p).is_file()],'actions':len(bpy.data.actions),'materials':len(bpy.data.materials),'collections':len(bpy.data.collections)}
    print('DRIVERS',out['controllers']['drivers'],len(out['controllers']['issues']),'MASTER',out['master'],flush=True)
    if 'size' in keys:out['size']={str(i):kit_metrics(i) for i in (0,1,2)}
    if 'motion' in keys:
        out['motion']=motion(int(os.environ.get('PG_STEPS','41')))
        print('MOTION',out['motion']['samples'],len(out['motion']['faults']),out['motion']['residual'],flush=True)
    if 'options' in keys:out['options']=options();print('ACCESSORIES',out['options'],flush=True)
    out['seconds']=round(time.monotonic()-start,2)
    with report.open('x',encoding='utf-8') as fp:
        json.dump(out,fp,indent=2,ensure_ascii=False)
    print('LOG',args[0],out['seconds'],flush=True)
if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
