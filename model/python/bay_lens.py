"""Back-lighting and cut-away of the camera-facing half of the cyclorama."""
import bpy
import atelier as A
def wall_shader(m):
    mat=m.copy();mat.name='外景  /  '+m.name
    g=mat.node_tree;nodes=g.nodes;link=g.links.new
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    ori=out.inputs['Surface'].links[0].from_socket
    def make(key,x,y):
        n=nodes.new(key);n.location=(x,y)
        return n
    geo=make('ShaderNodeNewGeometry',240,-420)
    sel=make('ShaderNodeVectorMath',465,-377);sel.operation='MULTIPLY'
    link(geo.outputs['Position'],sel.inputs[0]);sel.inputs[1].default_value=(1,1,0)
    dot=make('ShaderNodeVectorMath',684,-410);dot.operation='DOT_PRODUCT'
    link(sel.outputs[0],dot.inputs[0]);link(geo.outputs['Incoming'],dot.inputs[1])
    side=make('ShaderNodeMath',897,-340);side.operation='GREATER_THAN';side.inputs[1].default_value=0
    link(dot.outputs['Value'],side.inputs[0])
    path=make('ShaderNodeLightPath',686,-720)
    visible=make('ShaderNodeMath',1102,-422);visible.operation='MULTIPLY'
    link(side.outputs[0],visible.inputs[0]);link(path.outputs['Is Camera Ray'],visible.inputs[1])
    mixer=make('ShaderNodeMixShader',1340,40)
    tran=make('ShaderNodeBsdfTransparent',1102,-140)
    link(visible.outputs[0],mixer.inputs[0]);link(ori,mixer.inputs[1]);link(tran.outputs[0],mixer.inputs[2])
    link(mixer.outputs[0],out.inputs[0]);out.location=(1565,30)
    return mat
def install():
    sc=bpy.context.scene
    sc.cycles.transparent_max_bounces=36
    back=next(c for c in bpy.data.collections if c.name.startswith('90.4'))
    swap={}
    for obj in back.objects:
        if obj.type not in {'MESH','FONT','CURVE'}:continue
        for i,mat in enumerate(obj.data.materials):
            if mat.name not in swap:swap[mat.name]=wall_shader(mat)
            obj.data.materials[i]=swap[mat.name]
    for o in [o for o in bpy.data.objects if o.type=='CAMERA']:
        if o.data.animation_data:
            for f in list(o.data.animation_data.drivers):
                if f.data_path=='clip_start':o.data.driver_remove('clip_start')
        o.data.clip_start=1.65
    print('Wall coatings',len(swap))
