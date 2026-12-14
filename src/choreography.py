"""Link the miniature's hard-surface tracks to a moving transformation wave."""
from timing import *
from math import radians
import bpy
from mathutils import Vector
from remap import real
sections={}
tracks=[]
def recipe(source):
    import ast
    tree=ast.parse(source,mode='eval')
    known={'u','pi','sin','min','max','smoothstep'}
    for node in ast.walk(tree):
        if type(node) not in (ast.Expression,ast.Load,ast.Name,ast.Call,ast.Constant,ast.UnaryOp,ast.USub,ast.UAdd,ast.BinOp,ast.Add,ast.Sub,ast.Mult,ast.Div):
            raise ValueError(source)
        if isinstance(node,ast.Name) and node.id not in known:raise ValueError(source)
        if isinstance(node,ast.Constant) and type(node.value) not in (int,float):raise ValueError(source)
    return compile(tree,'<pose>','eval')
_SAFE={'__builtins__':{},'pi':pi,'sin':sin,'min':min,'max':max,'smoothstep':sm}
def localpose(wc):
    states={name:{'u':wc[name]} for name in wc}
    states['brace']={'u':1.+wc['brace']}
    for name,o,path,index,expression in tracks:
        getattr(o,path)[index]=eval(expression,_SAFE,states[name])
def init(R):
    ctrl=R['control']
    mapping={'H':'head','T':'breast','T5':'belly','T6':'hip','T7':'hip','T8':'hip',
             '04':'leg','SH':'shoulder','AR':'fore','BP':'wing','XC':'crown','DE':'wing','XH':'wing','XB':'wing'}
    labels=[key+side for key in ('femur','knee','calf','ankle','foot') for side in ('L','R')]
    for name in list(mapping.values())+['ant','cheek']+labels:
        prop='wave.'+name
        ctrl[prop]=0.
        sections[name]=prop
    needle=ctrl.modifiers[0].path_from_id()+'.properties.inputs['
    count={}
    for o in bpy.context.scene.objects:
        if not o.animation_data:continue
        f=o.name
        if f.startswith('HD') and '天线开合' in f:name='ant'
        elif f.startswith('HG'):name='cheek'
        else:name=mapping.get(f[:2],mapping.get(f[:1]))
        if name=='leg' and f[:3] in ('04L','04R'):
            part=f.split(' · ')[1].split()[0]
            if part=='P':cluster='femur'
            elif part in ('K10','K11','F7','D17','D16','T10','T2','T3','T4','T8'):cluster='knee'
            elif part in ('K14','F11','T18','T19','T23','K16','K17','G11','K4'):cluster='calf'
            elif part in ('U20','K7','I6','I5','D20~23','D22','D23'):cluster='ankle'
            elif part in ('U15','G6','G9','G10','G1','G2','K5','K6','U13','U9'):cluster='foot'
            else:cluster='knee'
            name=cluster+f[2]
        if f.startswith('BS · ') and any(x in f for x in ('WW10 · 双片翻转','WW6 · 内挡收纳','WW5 · 侧挡伸出','WV5 · 外侧提片','WV5 · 回折罩板','WX4 · 双片滑轨')):
            name='brace'
        if not name:continue
        for dr in o.animation_data.drivers:
            for var in dr.driver.variables:
                tr=var.targets[0]
                if name=='brace' and tr.data_path.endswith('["BS"]'):
                    if len(dr.driver.variables)==1 and var.name=='u':
                        tracks.append((name,o,dr.data_path,dr.array_index,recipe(dr.driver.expression)))
                        count[name]=count.get(name,0)+1
                    continue
                if tr.id==ctrl and tr.data_path.startswith(needle) and tr.data_path==__import__('atelier').CTRL['u'][1]:
                    if len(dr.driver.variables)==1 and var.name=='u':
                        tracks.append((name,o,dr.data_path,dr.array_index,recipe(dr.driver.expression)))
                        count[name]=count.get(name,0)+1
    print('Armour groups',count,flush=True)
    # Unlike hand-assembly there is no need to hold the entire cap perpendicular to the collar.
    # The hinge lifts 11 degrees and a compensating cam keeps the antenna level.
    hinge={}
    for o in bpy.context.scene.objects:
        for name in ('N1 · 上掀','N1 · 归位','N17 · 天线座上抬补偿','N17 · 天线座落位补偿'):
            if o.type=='EMPTY' and o.name.endswith(name) and o.animation_data:hinge[name]=o
    for name,o,path,index,expression in tracks:
        o.driver_remove(path,index)
    R['cine.hinge']=hinge
    print('Hinge',list(hinge.keys()),flush=True)
def wave(s):
    # director.armor drives every live section from physical film frames.
    return dict.fromkeys(sections,0.)
def apply(R,s):
    import director
    wc=director.armor(s,wave(s))
    for name,prop in sections.items():
        R['control'][prop]=wc[name]
    # Offset the paired pivots equally. Both endpoint assemblies remain identical.
    h=wc['head'];cut=25.8
    for name,o in R['cine.hinge'].items():
        offsets={'N1 · 上掀':-cut*(1-sm(.17,.43,h)),
            'N1 · 归位':cut*(1-sm(.65,.84,h)),
            'N17 · 天线座上抬补偿':cut*(1-sm(.173,.429,h)),
            'N17 · 天线座落位补偿':-cut*(1-sm(.65,.84,h))}
        o.delta_rotation_euler.x=radians(offsets[name])
    localpose(wc)
    return wc
