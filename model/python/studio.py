"""An enclosed maintenance bay. It belongs to the photographic set only."""
import bpy,math,os
from math import sin,cos,pi,radians
from mathutils import Vector,Euler
import atelier as A
from preview import area,look
def xyr(a,r):
    return (sin(radians(a))*r,cos(radians(a))*r)
def arcs(name,p,r,w,top,bottom,a,b,mat,n=None):
    if n==None:n=max(1,round(abs(b-a)/2.))
    def v(k,t):return (*xyr(a+(b-a)*k/n,t),top)
    return A.top(name,p,[xyr(a+(b-a)*i/n,r+w*.5) for i in range(n+1)]+[xyr(a+(b-a)*i/n,r-w*.5) for i in range(n,-1,-1)],top,bottom-top,mat,min(w*.175,.27,abs(top-bottom)*.22))
def lights():
    A.section('90.2  光场  /  白釉与钴蓝','ST')
    def L(name,p,t,w,h,e,c,fill=0.):
        o=area(name,p,t,w,h,e*1e6,c)
        if fill:A.drive(o.data,'energy',None,f'({e}+{fill}*s)*1000000',{'s':'fill'})
        return o
    L('01  主柔光',(-643,-437,975),(0,0,402),320,400,2.18,(.73,.84,.935),.87)
    L('02  下前反射',(379,-522,503),(0,0,477),387,105,.91,(.507,.7,1.),.19)
    L('03  右缘',(350,155,654),(0,0,417),76,775,8.14,(.09,.37,1.),-1.11)
    L('04  日光反切',(-395,363,612),(0,0,510),166,429,6.37,(1,.61,.31),-1.35)
    L('05  穹顶',(-150,164,1080),(0,0,400),695,210,1.14,(.59,.75,1.),.85)
    L('06  镜面亮条',(45,-785,480),(0,-54,471),365,164,.546,(.572,.767,1.),.326)
    L('07  低侧',(-430,-232,101),(4,0,142),125,209,.152,(.686,.8,1.),.114)
    L('08  后架柔光',(60,850,660),(0,211,480),490,429,.65,(.686,.843,1.),1.03)
    L('09  左尾反射',(-705,356,222),(-358,393,75),113,275,.415,(.61,.777,1.),.146)
    L('10  高位柔光',(-553,-495,884),(0,-22,391),361,485,.115,(1,.87,.73),4.36)
    L('11  前右窗',(610,-273,364),(0,0,417),181,645,.063,(.72,.881,1.),1.26)
    w=bpy.context.scene.world=bpy.data.worlds.new('舱内  ·  冷色环境')
    if not w.node_tree:w.use_nodes=True
    sky=next(x for x in w.node_tree.nodes if x.type=='BACKGROUND')
    sky.inputs[0].default_value=(.024,.042,.076,1.);sky.inputs[1].default_value=.54
def light_card(name,base,level):
    mat=bpy.data.materials.new(name)
    if not mat.node_tree:mat.use_nodes=True
    m=mat.node_tree;nodes=m.nodes;link=m.links.new
    nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial')
    emi=nodes.new('ShaderNodeEmission')
    emi.inputs[0].default_value=(*base,1);emi.inputs[1].default_value=level
    link(emi.outputs[0],out.inputs[0]);out.location=(350,0)
    mat.diffuse_color=(*base,1)
    if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'
    return mat
def sweep_mat():
    # Cooled vertical gradient behind the gantry leaves the silhouette legible.
    m=light_card('远壁 · 雾蓝',(.1,.2,.3),1)
    nodes=m.node_tree.nodes;link=m.node_tree.links.new
    geo=nodes.new('ShaderNodeNewGeometry');geo.location=(-1090,0)
    sep=nodes.new('ShaderNodeSeparateXYZ');sep.location=(-855,0)
    remap=nodes.new('ShaderNodeMapRange');remap.location=(-632,0)
    remap.inputs[1].default_value=-130;remap.inputs[2].default_value=1540
    link(geo.outputs[0],sep.inputs[0]);link(sep.outputs[2],remap.inputs[0])
    color=nodes.new('ShaderNodeValToRGB');color.location=(-345,0);r=color.color_ramp
    r.interpolation='B_SPLINE'
    r.elements[0].color=(.009,.017,.032,1);r.elements[1].color=(.003,.008,.021,1)
    for k,col in [(.194,(.023,.053,.085,1)),(.42,(.043,.088,.156,1)),(.65,(.018,.033,.057,1))]:
        r.elements.new(k).color=col
    link(remap.outputs[0],color.inputs[0]);link(color.outputs[0],next(x for x in nodes if x.type=='EMISSION').inputs[0])
    return m
def stage(R):
    col=A.section('90.3  整备舱  /  地坪','ST')
    root=R['set']=A.group('地坪  ·  支架互锁',None,(0,0,-.121))
    A.drive(root,'location',2,'-.121-44.8*s',{'s':'stand'})
    # Central turntable. The uppermost surface is level with the two soles.
    A.cyl('舱底',root,(0,0,-26),(0,0,-6.24),1610,'black',.32,128)
    A.cyl('中央托盘',root,(0,0,-6.9),(0,0,0),258.46,'floor',.46,196)
    A.ring('压力密封圈',root,(0,0,-5.3),(0,0,-1),264,258.3,'rubber',.26,180)
    A.ring('车削外圈',root,(0,0,-6.71),(0,0,-.1),266.39,263.8,'metal',.16,180)
    A.ring('凹口',root,(0,0,-6.3),(0,0,-3),274.3,266.33,'seam',.22,180)
    amber=light_card('导向点 · 琥珀色',(1,.26,.044),3.4)
    guide=light_card('导向点 · 冷白',(.45,.774,1.),2.6)
    small=light_card('远处设备  ·  低亮',(.10,.30,.57),1.0)
    beam=light_card('检修窗  ·  冷光',(.585,.74,.91),2.23)
    # Low-contrast plate rings and radial drainage slots
    for i in range(16):
        a=22.5*i
        arcs('近环检修盖',root,327.3,105.2,-.62,-6.2,a+.17,a+22.36,'floor',16)
        arcs('压边条',root,281,1.48,-.41,-1.5,a+.7,a+21.79,'steel')
        arcs('排水片',root,398,33.8,-1.15,-6.6,a+.11,a+22.32,'black')
        arcs('导光段',root,270.58,2.07,-.7,-2.9,a+3,a+6.35,amber if i%4==0 else guide)
        for j in range(7):
            b=a+1.22+j*3.17
            A.box('散热格',root,(*xyr(b,397),-1.06),(3.3,27,1.7),'steel',.23,rot=(0,0,-b))
        for j in (1.55,20.95):
            q=xyr(a+j,298)
            A.cyl('沉头紧固件',root,(*q,-.88),(*q,-.4),2.3,'black',.035,8)
            A.cyl('顶面',root,(*q,-.44),(*q,-.32),1.07,'steel',.035,6)
        if i%4==0:
            for j in range(4):arcs('低明度贴条',root,360,11.8,-.39,-.71,a+13.2+j*1.35,a+13.82+j*1.35,'steel')
    for i in range(24):
        a=i*15
        arcs('外轨',root,528,220.6,-1.74,-6.39,a+.09,a+14.9,'floor',12)
        arcs('外环密封',root,646,10.5,-2.1,-6.6,a,a+14.97,'steel',12)
        arcs('库区外道',root,1021,736.6,-2.33,-6.35,a+.04,a+14.96,'wall',14)
        if i%3==1:
            arcs('黄黑引导标',root,635,2.5,-.96,-3,a+.4,a+9.2,'gold')
    for t in (-1,1):
        A.box('引导中心线',root,(t*67,-211,.019),(1.52,59,.045),'metal',.004)
        for k in range(3):
            A.top('短标',root,[(t*72,-228+8*k),(t*83,-224+8*k),(t*83,-221+8*k),(t*72,-225+8*k)],.044,-.089,'steel',.005)
    A.text('泊位号',root,'RX - 0     /     0 1',(0,-221,.112),10.1,'ice',(0,0,0))
    # Only the model is shown in the editable viewport.
    col=A.section('90.4  整备舱  /  远壁与步道','ST')
    backdrop=sweep_mat()
    # Circular hangar, mostly negative space. Sector breaks form a quiet frame.
    A.ring('远壁',root,(0,0,-18),(0,0,2420),1455,1448,backdrop,0,160)
    for i in range(14):
        a=(i+.5)*360/14+6.1
        g=A.group('立面 %02d'%(i+1),root,(0,0,0),(0,0,-a))
        w=2*math.tan(pi/14)*1325
        # A continuous upper chord connects the overhead frame to the bearing columns.
        A.box('穹顶下弦',g,(0,1321,1121),(w+4,129,38),'wall',1.9,cut=6)
        A.box('吊轨外沿',g,(0,1256,1113),(w-2,11,8),'steel',1.1)
        A.box('吊轨阴缝',g,(0,1255,1125),(w-6,10,6),'black',.65)
        A.box('穹顶承托',g,(0,1320,1365),(w+6,153,48),'wall',2.,cut=5)
        A.box('吊梁肋',g,(0,1249,1344),(w-2,16,16),'metal',1.1)
        A.box('屋架',g,(0,1407,1566),(w+3,52,396),'wall',1.3)
        for sign in (-1,1):
            A.rod('上弦斜腹杆',g,(sign*24,1327,1346),(sign*222,1330,1139),25,39,'wall',.66)
            A.rod('腹杆高光',g,(sign*29,1306,1345),(sign*227,1309,1139),5,6,'steel',.48)
            A.box('三向加劲板',g,(sign*99,1299,1178),(34,46,82),'wall',2.2,cut=3)
        if i!=13:A.box('桥架暗光条',g,(0,1257,1098),(94,11,3.2),small,.14)
        # Gantry bottom and access walkway
        A.box('基座',g,(0,1357,51),(w-8,66,109),'wall',2.1,cut=7)
        A.box('防撞梁',g,(0,1295,109),(w-12,73,10),'steel',1.4)
        A.box('层间缝',g,(0,1312,56),(w-32,33,9),'black',1.1)
        A.box('巡视道',g,(0,1290,147),(w-12,89,11),'wall',.84)
        A.box('梁下灯',g,(0,1245,139),(w*.59,5,2.8),small,.39)
        for j in range(9):
            A.box('护栏柱',g,((j-4)*w/9,1251,169),(2.3,2.3,35),'metal',.2)
        A.box('护栏顶杆',g,(0,1251,185),(w-18,2.6,2.3),'steel',.23)
        A.box('护栏中杆',g,(0,1251,168),(w-18,1.68,1.68),'steel',.15)
        A.box('柱底',g,(0,1330,161),(106,116,323),'wall',3.4,cut=9)
        A.box('主梁',g,(0,1330,774),(78,88,1204),'wall',2.85,cut=7)
        A.box('立柱槽',g,(0,1282,700),(32,11,1118),'black',1.3,cut=3)
        A.box('主梁暗面',g,(-7,1277,579),(9,4,543),'steel',.63)
        for z,h in [(312,134),(618,268),(897,177),(1120,140)]:
            if (i%3==1 and z>680) or (i==13 and z==312):continue
            A.box('竖检修光窗',g,(-5,1275,z),(6.73,3.55,h),beam if (i%2==0 or z<500) else small,.47)
            A.box('暗槽分割',g,(19,1278,z+34),(2.3,5,h*.84),'steel',.22)
        for side in (-1,1):
            A.box('次梁',g,(side*54,1345,780),(13,41,1170),'wall',1.7)
            A.box('窄边肋',g,(side*116,1418,823),(7.8,12,1225),'wall',.28)
            A.rod('斜撑',g,(side*19,1334,857),(side*208,1374,1105),13,40,'wall',.74)
            A.rod('斜撑阴边',g,(side*15,1347,785),(side*211,1386,1096),5.7,11,'steel',.48)
            A.rod('底梁',g,(side*48,1367,298),(side*138,1370,143),14,42,'wall',1.22)
            for v in range(3):
                A.box('示位',g,(side*(91+v*11),1344,96),(5.6,6.3,4),amber if v==0 else small,.2)
        A.box('上层工作台',g,(0,1327,968),(w-14,98,27),'wall',2.2)
        A.box('吊轨',g,(0,1275,955),(w-8,15,18),'steel',.89)
        if i%2:
            A.box('上层灯',g,(-132,1266,941),(155,5,5),beam,.6)
            for v in range(3):A.box('门边黄灯',g,(15,1269,400+v*9),(4.34,6,4.34),amber,.24)
        # Maintenance niches and inspection platform at alternate levels.
        if i%3!=1:
            h=352 if i%3==0 else 746
            A.box('检修夹层',g,(0,1318,h),(269,114,19),'black',1.6,cut=4)
            A.box('检修夹层铁边',g,(0,1258,h-5),(267,8,9),'metal',.4)
            A.box('扶栏',g,(0,1264,h+43),(263,3,2.7),'steel',.24)
            A.box('扶栏中层',g,(0,1264,h+29),(264,1.9,1.8),'steel',.12)
            for j in range(6):
                A.box('夹层护柱',g,(-127+j*50.8,1265,h+26),(2,2,35.4),'metal',.12)
            for side in (-1,1):
                A.rod('支托',g,(side*34,1327,h-101),(side*113,1284,h-12),8,17,'wall',.4)
                A.box('航空标线',g,(side*116,1254,h),(25,2.5,3.1),amber,.2)
                A.box('维护端口',g,(side*78,1314,h+27),(58,42,34),'wall',.88,cut=3)
                A.box('维护窗',g,(side*78,1292,h+30),(46,3.56,14),'black',.7)
                for j in range(3):A.box('维护窗灯',g,(side*(64+j*10.7),1289,h+29),(7,3,5),small,.34)
        for side in (-1,1):
            dx=side*(204 if i%2==0 else 242)
            A.box('服务管槽',g,(dx,1400,638),(36,43,1105),'wall',.9,cut=3)
            for v in (0,1):
                A.cyl('壁挂管束',g,(dx+9*v-8,1375,159),(dx+9*v-8,1375,1139),3+2*v,'steel',.13,12)
            for z in (202,387,575,765,944):A.box('管束夹',g,(dx,1374,z),(30,14,9),'metal',.24,cut=2)
            for j in range(2):
                A.box('门背水平槽',g,(side*169,1410,345+j*428),(258,27,7),'wall',.54)
                A.box('门背灯带',g,(side*223,1395,346+j*428),(84,5,3),small,.22)
        if i%2==0:A.text('区段号',g,'%02d'%(i+1),(0,1271,227),48,'metal',(90,0,0))
    return root
# azimuth, elevation, lens mm, target, field height at target, W/H, roll
SHOTS={
'hero': (5.5,-5.9,76,(35,5,394),921,1.22,-.65),
'full': (-7.2,3.7,88,(-42,43,376),877,1.22,0),
'portrait': (16,-5.5,98,(0,-12,465),231,1.76,-2.4),
'face':(-23,3.6,117,(0,-12,508),95,1.56,0),
'visor':(8,-3,112,(0,-6,468),142,1.86,-1),
'chest': (-27,-6.5,79,(0,-7,413),358,1.48,-5),
'back': (165,9.8,90,(0,155,369),956,1.26,0),
'flight': (15,-5.1,75,(65,18,438),1062,1.18,-2.65),
'joint': (43,3,84,(49,-18,204),242,1.2,-3),
'open': (14,2.7,85,(0,-24,430),132,1.49,0),
'front':(0,0,0,(0,0,385),980,1.24,0),
'rear':(180,0,0,(0,0,385),980,1.24,0),
'side':(90,0,0,(0,161,385),880,1.13,0),
}
NAMES={'hero':'装配完成','full':'全身','portrait':'胸像','face':'头部特写','visor':'光学面甲','chest':'胸部机构','back':'双翼与尾节','flight':'持物全景','joint':'膝部机构','open':'驾驶舱','front':'正视','rear':'后视','side':'侧视'}
def cameras(R):
    A.section('90.1  摄影机  /  CAMERA','CAM')
    for i,(label,params) in enumerate(SHOTS.items(),1):
        az,el,lens,t,h,aspect,roll=params
        name='%02d  /  %s  ·  %s'%(i,NAMES[label],label.upper())
        d=bpy.data.cameras.new(name);d.sensor_fit='VERTICAL';d.sensor_height=36;d.sensor_width=36
        d.clip_start=.7;d.clip_end=14000.;d.passepartout_alpha=1.
        d.display_size=17
        if lens:
            d.lens=lens;dist=h*lens/36
        else:
            d.type='ORTHO';d.ortho_scale=h;dist=1105
        c=A.obj(name,None,d,(0,0,0));look(c,t,az,el,dist)
        c.rotation_euler.rotate_axis('Z',radians(roll))
        c['shot']=label;c['frame_aspect']=aspect;R['camera.'+label]=c
        c['target']=list(t);c['distance']=dist
        if lens:
            d.dof.focus_distance=dist
            d.dof.use_dof=True
            d.dof.aperture_blades=8
            d.dof.aperture_ratio=1.15
            d.dof.aperture_fstop={'hero':.0056,'full':.0062,'flight':.0062,'portrait':.025,
                'visor':.032,'face':.057,'open':.045,'chest':.013,'back':.009,'joint':.019}.get(label,.011)
            if label in ('portrait','visor','face','chest'):
                d.dof.focus_distance=(Vector((0,-28,496))-c.location).length
            if label in ('portrait','visor','face','chest','open','joint'):
                A.drive(c,'location',2,str(round(c.location.z,5))+'-27*(1-smoothstep(0,1,u))-9*(1-smoothstep(.1,.73,u))' if label!='joint' else str(round(c.location.z,5))+'-16*(1-smoothstep(0,1,u))')

    return shot('hero',1000)
def shot(label,h=1152):
    sc=bpy.context.scene
    cam=next(x for x in bpy.data.objects if x.type=='CAMERA' and x.get('shot')==label)
    sc.camera=cam
    sc.render.resolution_y=int(h);sc.render.resolution_x=int(h*cam['frame_aspect']/2+.5)*2
    sc.render.resolution_percentage=100
    return cam
def device(gpu=True):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    if gpu:
        p=bpy.context.preferences.addons['cycles'].preferences
        for backend in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
            try:
                p.compute_device_type=backend
                p.refresh_devices()
                if any(d.type==backend for d in p.devices):
                    for d in p.devices:d.use=d.type==backend
                    sc.cycles.device='GPU';return backend
            except Exception as e: print('BACKEND',str(e))
    sc.cycles.device='CPU';return 'CPU'
def settings(sc,samples=24):
    sc.render.engine='CYCLES';sc.cycles.samples=samples
    sc.cycles.max_bounces=6;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3
    sc.cycles.transmission_bounces=4;sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=False
    sc.cycles.preview_samples=24;sc.cycles.use_preview_denoising=True
    sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.019
    sc.cycles.adaptive_min_samples=4
    sc.cycles.sample_clamp_indirect=3.5;sc.cycles.sample_clamp_direct=12.
    sc.cycles.caustics_reflective=False;sc.cycles.caustics_refractive=False
    sc.cycles.blur_glossy=.85
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - High Contrast'
    sc.view_settings.exposure=-.14
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=22
    sc.render.film_transparent=False;sc.render.use_file_extension=True
def build(R):
    sc=bpy.context.scene
    import photography,framing
    stage(R);lights();cameras(R);photography.make(sc,.565,.267,.072);settings(sc)
    framing.fit_cameras(R)
    import bay_lens
    bay_lens.install()
    bpy.context.view_layer.update()
    for o in A.BUCKETS['90'].all_objects:
        if o.type not in ('CAMERA','LIGHT'):
            o.hide_set(True)
            o.hide_select=True
