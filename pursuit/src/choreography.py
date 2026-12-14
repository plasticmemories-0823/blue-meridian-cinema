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
    for name,o,path,index,expression in tracks:
        getattr(o,path)[index]=eval(expression,_SAFE,states[name])
def init(R):
    ctrl=R['control']
    mapping={'H':'head','T':'breast','T5':'belly','T6':'hip','T7':'hip','T8':'hip',
             '04':'leg','SH':'shoulder','AR':'fore','BP':'wing','XC':'crown','DE':'wing','XH':'wing','XB':'wing'}
    for name in list(mapping.values())+['ant','cheek']:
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
        if not name:continue
        for dr in o.animation_data.drivers:
            for var in dr.driver.variables:
                tr=var.targets[0]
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
    if s<40.5:return dict.fromkeys(sections,0.)
    if s>=50.54:return dict.fromkeys(sections,2.)
    h=k(s,(41.68,0),(42.24,.042),(42.535,.117),(42.93,.219),(43.12,.332),(43.29,.44),
        (43.50,.676),(43.68,.829),(44.11,1.),(47.36,1.2),(49.18,1.89),(49.68,2.))
    ant=k(s,(42.,0),(42.45,.392),(42.542,.421),(42.99,.577),(43.32,.695),(43.76,1.),(49.6,2.))
    cheek=k(s,(42.,0),(42.67,.032),(43.1,.16),(43.27,.39),(43.61,.83),(43.95,1.),(49.6,2.))
    def step(a,b,c,d):
        return sm(a,b,s)+sm(c,d,s)
    return {'head':h,'ant':ant,'cheek':cheek,
        'breast':step(43.96,45.59,46.85,49.15),
        'belly':step(44.82,46.43,47.27,49.43),
        'hip':step(45.43,46.95,47.85,49.27),
        'leg':step(46.45,47.94,47.97,49.86),
        'shoulder':step(43.82,45.82,47.16,49.37),
        'fore':step(44.15,46.29,47.92,49.67),
        'crown':step(42.05,44.65,47.45,49.65),
        'wing':step(44.0,46.9,48.26,50.53)}
def apply(R,s):
    wc=wave(s)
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
