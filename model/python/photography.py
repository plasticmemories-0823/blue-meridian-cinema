"""A native Blender compositor stack, with separate responses to light and blue laminate."""
import bpy
def make(sc,strength=.46,wide=.14,streak=.045):
    sc.compositor_effects.clear()
    g=bpy.data.node_groups.new('镜头  /  Layered diffusion','CompositorNodeTree')
    g.allow_usage_in_scene_compositor_effect=True
    for io in ('INPUT','OUTPUT'):g.interface.new_socket(name='Image',in_out=io,socket_type='NodeSocketColor')
    def node(id_,label,x,y):
        n=g.nodes.new(id_);n.location=(x,y);n.label=label
        return n
    link=g.links.new
    inp=node('NodeGroupInput','底片 / Plate',-1455,300)
    out=node('NodeGroupOutput','合成 / Print',1130,300)
    def mathop(op,first,second,x,y):
        n=node('ShaderNodeMath',op,-1250+x,y);n.operation=op
        link(first,n.inputs[0])
        if isinstance(second,(int,float)):n.inputs[1].default_value=second
        else:link(second,n.inputs[1])
        return n.outputs[0]
    def mix(label,op,a,b,f,x,y):
        n=node('ShaderNodeMix',label,x,y);n.data_type='RGBA'
        n.blend_type=op;n.clamp_factor=False;n.clamp_result=False
        if isinstance(f,(int,float)):n.inputs[0].default_value=f
        else:link(f,n.inputs[0])
        link(a,n.inputs[6])
        if isinstance(b,(list,tuple)):n.inputs[7].default_value=b
        else:link(b,n.inputs[7])
        return n.outputs[2]
    def gl(inp,kind,x,y,threshold,power,radius,sat,tag):
        n=node('CompositorNodeGlare',tag,x,y)
        for k,v in [('Type',kind),('Quality','High'),('Threshold',threshold),('Strength',power),
                ('Smoothness',.13),('Size',radius),('Saturation',sat)]:
            n.inputs[k].default_value=v
        if kind=='Streaks':
            n.inputs['Iterations'].default_value=4;n.inputs['Streaks'].default_value=2
            n.inputs['Streaks Angle'].default_value=.012;n.inputs['Color Modulation'].default_value=.03
            n.inputs['Fade'].default_value=.925
        link(inp,n.inputs[0])
        return n
    C=inp.outputs[0]
    ch=node('CompositorNodeSeparateColor','取蓝色亮部',-1230,-178)
    link(C,ch.inputs[0])
    # A capsule of film halation for the cyan frame, kept off the neutral ceramic.
    red=mathop('MULTIPLY',ch.outputs[0],1.35,239,-308)
    mask=mathop('SUBTRACT',ch.outputs[2],red,441,-165)
    mask=mathop('MULTIPLY',mask,.93,643,-165)
    mask=mathop('MINIMUM',mask,1.,846,-165)
    mask=mathop('MAXIMUM',mask,0.,1048,-170)
    blue=mix('分离蓝光','MULTIPLY',C,(0.,0.,0.,1.),1.,-990,136)
    hdr=mix('蓝色底片','MIX',blue,C,mask,10,-169)
    n0=gl(C,'Fog Glow',-722,320,1.28,.132,.209,1.01,'柔化亮边')
    n1=gl(hdr,'Bloom',244,-100,.118,1.,.286,1.23,'扩散 01')
    n2=gl(hdr,'Fog Glow',246,-405,.09,1.,.193,1.38,'扩散 02')
    n3=gl(hdr,'Streaks',251,-735,.41,1.,.5,1.08,'水平镜内反射')
    f=mix('蓝色扩散 / 宽','ADD',n0.outputs['Image'],n1.outputs['Glare'],wide,450,400)
    h=mix('蓝色扩散 / 窄','ADD',f,n2.outputs['Glare'],strength,650,400)
    q=mix('镜片反射','ADD',h,n3.outputs['Glare'],streak,850,400)
    link(q,out.inputs[0])
    effect=sc.compositor_effects.new('蓝色导光层与高亮漫射')
    effect.node_group=g
    effect.show_node_group_selector=False
    sc.render.use_compositing=True
    sc.render.compositor_device='CPU'
    return g
