"""All finishes are self-contained and use millimeter-scale surface variation."""
import bpy,math
import atelier as A
# name, linear albedo, metal, roughness, clear coat
DB={
'white': ('象牙白  ·  聚合陶瓷',(.756,.795,.836),.20,.28,.26),
'pearl': ('珠光白  ·  抗热涂层',(.592,.649,.721),.31,.315,.17),
'ice':   ('冰灰  ·  耐磨釉',(.397,.474,.560),.39,.316,.20),
'silver':('铂银  ·  精车边',(.74,.79,.86),.96,.216,.08),
'metal': ('钛灰  ·  拉丝钛合金',(.295,.346,.405),.87,.293,.12),
'steel': ('铅灰  ·  烧结钢',(.085,.109,.146),.81,.33,.14),
'black': ('黑铁  ·  磷化',(.022,.029,.044),.65,.396,.09),
'seam':  ('深缝  ·  吸光',(.005,.007,.010),.21,.465,.0),
'rubber':('弹性体  ·  密封',(.018,.023,.032),.0,.521,.0),
'navy':  ('靛青蓝  ·  烤漆',(.021,.048,.117),.52,.255,.35),
'blue':  ('钴蓝  ·  阳极',(.016,.157,.514),.72,.198,.35),
'azure': ('冰川蓝  ·  反光镀膜',(.016,.407,.882),.64,.182,.33),
'deep':  ('蓝晶  ·  基底',(.004,.058,.327),.51,.160,.44),
'psy':   ('精神骨架  ·  蓝晶夹层',(.005,.174,.654),.31,.163,.54),
'glow':  ('共振芯  ·  天青',(.025,.457,.96),.16,.141,.4),
'green': ('传感器  ·  翠绿',(.006,.399,.201),.33,.123,.47),
'glass': ('熏黑光学玻璃',(.006,.035,.05),.45,.11,.60),
'red':   ('印记  ·  朱红',(.678,.025,.032),.12,.364,.13),
'orange':('印记  ·  琥珀',(.97,.222,.023),.18,.34,.1),
'ink':   ('印记  ·  深灰',(.067,.094,.134),.13,.331,.12),
'chalk': ('印记  ·  白墨',(.83,.867,.88),.09,.391,.14),
'gold':  ('香槟金  ·  接点',(.775,.46,.145),.94,.233,.16),
'case':  ('石墨  ·  展台',(.039,.049,.064),.43,.412,.1),
'floor': ('锻造钛  ·  地台',(.047,.064,.089),.70,.299,.05),
'wall':  ('消光  ·  舱壁',(.032,.046,.068),.48,.435,.08),
'bar':   ('冷白示位',(.674,.825,.961),.10,.2,.15),
'pilot': ('橙黄示位',(.968,.28,.045),.20,.25,.14),
'fx':    ('冰晶  ·  透明外沿',(.002,.217,.727),.34,.151,.48),
'fx2':   ('冰晶  ·  折光',(.002,.134,.536),.43,.132,.52),
'fx3':   ('冰晶  ·  锐边',(.018,.513,.912),.32,.156,.55),
}
def plug(bsdf,n,v):
    bsdf.inputs[n].default_value=v
def make(key):
    label,rgb,met,rgh,coat=DB[key]
    if key in ('white','pearl','ice','silver','metal','steel','navy','blue','azure'):
        coat=min(1.,coat+.148)
        rgh-=.023
        if key in ('white','pearl','ice'):met+=.164
    m=bpy.data.materials.new(label)
    m.diffuse_color=(*{'psy':(.006,.31,.99),'glow':(.042,.672,1.),'green':(.01,.74,.27)}.get(key,rgb),1.)
    m.metallic=met;m.roughness=rgh
    m['finish']=key
    tree=m.node_tree
    if tree is None:
        m.use_nodes=True
        tree=m.node_tree
    nodes=tree.nodes;link=tree.links.new
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    bs.location=(135,340);out.location=(505,340)
    bs.label=label
    def new(id_,x,y,label):
        n=nodes.new(id_);n.location=(x,y);n.label=label;return n
    plug(bs,'Base Color',(*rgb,1.))
    plug(bs,'Metallic',met);plug(bs,'Roughness',rgh)
    plug(bs,'Coat Weight',coat);plug(bs,'Coat Roughness',.08+.23*rgh)
    plug(bs,'IOR',1.47)
    if key in ('blue','azure','navy','deep','silver','metal','steel','gold'):
        plug(bs,'Anisotropic',.17 if key!='metal' else .34) if bs.inputs.get('Anisotropic') else None
    if key in ('fx','fx2','fx3'):
        plug(bs,'Transmission Weight',.39)
        plug(bs,'IOR',1.52)
        plug(bs,'Emission Color',(.002,.27,1.,1.))
        plug(bs,'Emission Strength',{'fx':.235,'fx2':.135,'fx3':.615}[key])
        return m
    if key in ('glass','psy','glow','deep','fx','green'):
        plug(bs,'Transmission Weight',{'glass':.19,'psy':.18,'glow':.08,'deep':.22,'fx':.38,'green':.08}[key])
        plug(bs,'IOR',1.55)
    if key in ('psy','glow','deep','green','bar','pilot','fx'):
        color,strength={'psy':((.001,.104,.918),2.35),'deep':((.003,.083,.571),.47),'glow':((.006,.415,1.),4.98),'green':((.05,1.,.48),4.2),'bar':((.64,.826,1.),5.5),'pilot':((1.,.232,.039),5.9),'fx':((.012,.376,1.),1.38)}[key]
        plug(bs,'Emission Color', (*color,1.))
        plug(bs,'Emission Strength',strength)
        if key in ('psy','glow','deep'):
            A.drive(bs.inputs['Emission Strength'],'default_value',None,f'{strength}*l*(.11+.89*smoothstep(.05,.88,u)+.33*smoothstep(1,2,u))',{'u':'u','l':'light'})
        if key in ('psy','deep','glow'):
            lw=new('ShaderNodeLayerWeight',-470,-110,'层间反射')
            lw.inputs[0].default_value=.38
            ram=new('ShaderNodeValToRGB',-228,-100,'沿边透光')
            ramp=ram.color_ramp
            ramp.elements[0].color=(*color,1.)
            ramp.elements[1].color=(.018 if key!='deep' else .005,.508 if key!='deep' else .153,1.,1.)
            ramp.elements.new(.63).color=(.002,.111 if key!='glow' else .35,.885,1.)
            link(lw.outputs['Facing'],ram.inputs[0]);link(ram.outputs[0],bs.inputs['Emission Color'])
            if A.RENDER and key in ('psy','deep'):
                # Facets in the translucent inlay break up the flat blue, as on the moulded light guide.
                tc=new('ShaderNodeTexCoord',-1280,610,'夹层局部空间')
                tex=new('ShaderNodeTexVoronoi',-1030,610,'晶体切割')
                tex.voronoi_dimensions='3D';tex.feature='F1';tex.distance='CHEBYCHEV'
                tex.inputs['Scale'].default_value=.25
                tex.inputs['Randomness'].default_value=.46
                link(tc.outputs['Object'],tex.inputs['Vector'])
                amount=new('ShaderNodeValToRGB',-786,610,'切面反光')
                rr=amount.color_ramp
                rr.elements[0].color=(.22,.26,.52,1);rr.elements[1].color=(.85,1.,1.,1)
                rr.elements[0].position=.14;rr.elements[1].position=.54
                rr.elements.new(.456).color=(.67,.79,.9,1.)
                rr.elements.new(.48).color=(.153,.278,.52,1.)
                link(tex.outputs['Distance'],amount.inputs[0])
                acc=new('ShaderNodeMixRGB',-250,452,'内层晶格')
                acc.blend_type='MULTIPLY';acc.inputs[0].default_value=.69
                link(ram.outputs[0],acc.inputs[1]);link(amount.outputs[0],acc.inputs[2])
                link(acc.outputs[0],bs.inputs['Emission Color'])
                plug(bs,'Transmission Weight',.31)
                bump=new('ShaderNodeBump',-498,673,'透光晶格')
                plug(bump,'Strength',.16);plug(bump,'Distance',.051)
                link(tex.outputs['Distance'],bump.inputs['Height']);link(bump.outputs['Normal'],bs.inputs['Normal'])
    if key in ('red','ink','chalk','orange','seam','bar','pilot','green','glass','psy','glow','deep','fx','rubber') or not A.RENDER:return m
    # Two spatial frequencies: broad spray variation and the fine orange-peel texture of painted metal.
    tc=new('ShaderNodeTexCoord',-1100,380,'局部空间')
    noise=new('ShaderNodeTexNoise',-864,350,'涂装  /  粗糙度')
    plug(noise,'Scale',1.3 if key!='floor' else .074)
    plug(noise,'Detail',3.2);plug(noise,'Roughness',.59)
    link(tc.outputs['Object'],noise.inputs['Vector'])
    mr=new('ShaderNodeMapRange',-550,350,'光泽范围')
    v=.095 if key in ('silver','metal','steel','case','floor','wall') else .056
    plug(mr,'To Min',rgh-v);plug(mr,'To Max',rgh+v)
    link(noise.outputs['Fac'],mr.inputs['Value']);link(mr.outputs[0],bs.inputs['Roughness'])
    tint=new('ShaderNodeValToRGB',-240,470,'微弱涂层变化')
    tint.color_ramp.elements[0].color=tuple(c*.944 for c in rgb)+(1.,)
    tint.color_ramp.elements[1].color=tuple(c*1.037 for c in rgb)+(1.,)
    link(noise.outputs['Fac'],tint.inputs[0]);link(tint.outputs[0],bs.inputs['Base Color'])
    ng=new('ShaderNodeTexNoise',-864,10,'精细磨砂')
    plug(ng,'Scale',8.3 if key not in ('case','wall','floor') else .52)
    plug(ng,'Detail',2.);plug(ng,'Roughness',.63)
    link(tc.outputs['Object'],ng.inputs['Vector'])
    bump=new('ShaderNodeBump',-335,10,'清漆与底材')
    plug(bump,'Strength',.078 if met>.7 else .048)
    plug(bump,'Distance',.019 if key not in ('case','floor','wall') else .13)
    link(ng.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    return m




def horn_glaze():
    # Matching PC-blue deposit on the front face of the fork. The outer white shell stays opaque.
    special={}
    for o in bpy.data.objects:
        if o.type!='MESH' or not o.name.startswith('HD · ') or '内面晶片' not in o.name:continue
        for i,m in enumerate(o.data.materials):
            if not m or m.get('finish') not in ('blue','azure'):continue
            if m.name not in special:
                secondary=m.get('finish')=='blue'
                n=m.copy();n.diffuse_color=(.006,.279 if secondary else .58,1.,1.);n.name='天线  ·  '+('钴蓝镀层' if secondary else '冰蓝镀层')
                bs=next(b for b in n.node_tree.nodes if b.type=='BSDF_PRINCIPLED')
                plug(bs,'Emission Color',(.003,.30 if secondary else .57,1.,1.))
                strength=.4 if secondary else .66
                A.drive(bs.inputs['Emission Strength'],'default_value',None,f'{strength}*l*smoothstep(.44,.75,u)',{'u':'u','l':'light'})
                plug(bs,'Roughness',.124);plug(bs,'Metallic',.51)
                special[m.name]=n
            o.data.materials[i]=special[m.name]
