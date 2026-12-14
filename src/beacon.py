"""Photographic key, practicals, moving portal light slice and reflected effects."""
import math,bpy
from mathutils import Vector,Matrix,Euler
from timing import *
import atelier as A
lights={}
flux={}
eyes={}
slit=[]
def new(name,at,to,w,h,c,power,shadows=True,kind='AREA'):
    data=bpy.data.lights.new(name,type=kind)
    data.color=c;data.energy=power*1e6 if kind!='SUN' else power
    data.use_shadow=shadows
    if kind=='AREA':
        data.shape='RECTANGLE';data.size=w;data.size_y=h
    if kind=='POINT':data.shadow_soft_size=w
    if kind=='SUN':data.angle=radians(w)
    o=A.obj(name,None,data,at)
    if to is not None:aim(o,to)
    lights[name]=o;flux[name]=data.energy
    return o
def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def weight(name,a):
    o=lights[name]
    o.data.energy=flux[name]*max(0.,a)
def world():
    sc=bpy.context.scene
    w=sc.world=bpy.data.worlds.new('Cold reflected fill')
    if w.node_tree is None:w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.026,.049,.083,1)
    bg.inputs[1].default_value=.69
    w.cycles.sampling_method='NONE'
def setup(R):
    A.section('50.2 | KEY AND RIM','LIGHT')
    loc=(0,0,362)
    new('PORT',(-515,-87,729),loc,155,550,(.52,.74,1),2.43)
    new('CRANE',(383,86,772),loc,108,461,(1,.538,.266),2.73)
    new('CROWN',(-83,-126,903),loc,587,92,(.444,.695,1),1.21)
    new('CUTTER',(-430,451,450),(0,22,385),55,541,(.208,.512,1.),5.75)
    new('STARBOARD',(507,-376,344),(0,0,410),116,365,(.38,.64,1),1.069)
    new('BOUNCE',(147,-561,527),(0,-20,433),479,161,(.565,.73,1.),.57)
    new('GOLD',(-370,-155,98),(-110,31,199),35,160,(1.,.358,.136),.158)
    new('DOOR-A',(-454,-1225,714),(0,-1712,410),202,351,(.54,.744,1.),1.83)
    new('DOOR-B',(373,-1330,290),(0,-1702,458),74,461,(1.,.487,.198),1.08)
    new('SUN',(.036,-1,-.04),(0,0,0),1.08,1.,(1.,.602,.307),5.68,True,'SUN')
    new('BORE',(.065,-1,.095),(0,0,0),9.75,1.,(.88,.855,1),1.15,True,'SUN')
    new('DASH',(0,-98,469),(0,-21,458),43,36,(.09,1.,.69),.0022,False)
    new('ARC',(68,14,507),None,7,7,(.33,.65,1.),.14,False,'POINT')
    new('BLAST',(-96,-270,362),None,42,1.,(.105,.55,1.),5.3,False,'POINT')
    new('PULSE',(0,-160,477),None,39,1.,(.071,.47,1.),.185,False,'POINT')
    new('DAWN',(15,-319,467),(0,-10,462),4.75,98,(1.,.635,.267),1.189)
    new('WARNING',(-12,29,166),(0,0,414),74,60,(1.,.051,.01),.34,False)
    new('NIGHT-A',(-586,-524,806),(0,0,372),356,510,(.595,.754,.934),3.19)
    new('NIGHT-B',(566,-358,392),(0,0,406),153,641,(.295,.496,1.),.726)
    new('NIGHT-C',(327,349,761),(0,0,377),72,640,(.064,.313,1.),10.5)
    new('NIGHT-D',(-504,362,620),(0,0,418),169,516,(1.,.564,.229),9.1)
    new('NIGHT-E',(95,-720,432),(0,0,386),482,182,(.516,.765,1.),.83)
    new('NIGHT-F',(58,33,1035),(0,0,399),516,125,(.52,.74,1.),1.71)
    new('EARTHSHINE',(-90,30,-350),(0,0,255),945,612,(.16,.367,.847),.58)
    for j in range(3):
        new('TRACE%d'%j,(0,-80,250),None,37,1.,(1.,.125,.076),.924,False,'POINT')
    # A pair of off-camera flags projects a real, widening slash over the curved helmet.
    for side in (-1,1):
        o=A.box('Portal slit',None,(0,-136,460),(1340,.4,1330),'black',0,rot=(0,12,0))
        o.visible_camera=False;o.visible_glossy=False;o.visible_transmission=False
        o.visible_diffuse=False;o.visible_volume_scatter=False
        o.hide_render=True;slit.append(o)
    for mat in list(bpy.data.materials):
        k0=mat.name.split(' · ')[0]
        if k0 in ('WA1','WA2','WA3') and mat.node_tree:
            n=next(q for q in mat.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
            inp=n.inputs['Emission Strength'];inp.driver_remove('default_value')
            eyes[k0]=(inp,n.inputs['Base Color'])
        elif mat.get('finish')=='green' and mat.node_tree:
            n=next(q for q in mat.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
            eyes['CROWN']=(n.inputs['Emission Strength'],n.inputs['Base Color'])
def pulse(t,R):
    u=R.get('curve',{}).get('head',form(t));a=awakening(t)
    swap=.262<u<.65
    for w,(strength,base) in eyes.items():
        if w=='WA3' and swap:
            # The single optical strip travels on the folding faceplate.
            # Dim it BEFORE the split pair becomes visible through the opening.
            power=a*(1-sm(.269,.383,u))
            level=2.27
        elif w=='WA1' and swap:
            level=3.15*sm(.403,.578,u)
            power=a*(1+7.4*gauss(t,62.42,.083))*sm(.373,.502,u)
        elif w=='WA3':level=2.27*(1-sm(.36,.64,u));power=a
        elif w=='WA1':level=3.15*sm(.33,.58,u);power=a*(1+7.4*gauss(t,62.42,.083))
        elif w=='WA2':level=.16+1.43*sm(.27,.656,u);power=a
        else:level=2.21;power=sm(16.06,16.51,t)
        strength.default_value=power*level
        val=min(1.,power)
        base.default_value=(.002+.002*val,.017+.263*val,.024+.1*val,1)
    return a
def pose(t,R):
    L=lights;a=pulse(t,R)
    i=shot(t)
    w=sm(21.8,30.76,t)
    frame=R['base'].matrix_world@Vector((0,0,340))
    x,y,z=frame
    loc=Vector((x,y,z));g=gauss(t,16.052,.129)
    for name in L:weight(name,0)
    # Portal light is masked outside shot 6. Flags only affect the short close-up angle.
    for side,o in zip((-1,1),slit):
        o.hide_render=i!=6
        if i==6:
            s=progress(22.50,26.,t,.33)
            width=k(t,(22.35,.1),(22.75,1.7),(23.24,2.2),(23.94,5.8),(24.92,19),(25.65,58),(26,72))
            o.location.x=-27.2+47*s+side*(670.+width)/cos(radians(12))
    if i<=10:
        opening=.64+.25*sm(10.,17.,t)
        # Real steel reflections are lit on different axes per lens.
        weight('PORT',opening*(1.+.28*sm(22.,28.,t)))
        weight('CRANE',.94 if i<7 else .82)
        weight('CROWN',.66+w*.4)
        weight('CUTTER',1.18 if i<=3 else .86)
        weight('STARBOARD',.58+.4*sm(14.,17.,t))
        weight('BOUNCE',.19+.28*sm(15.7,17.,t)+w*.18)
        weight('GOLD',1.28 if i<2 else .32)
        weight('DOOR-A',.88);weight('DOOR-B',.69)
        weight('SUN',sm(21.80,24.6,t)*(.08 if i==6 else 1.)+.9*gauss(t,27.35,.94))
        weight('BORE',sm(23.47,29.37,t))
        weight('DAWN',gate(t,22.4,22.98,25.5,26.6))
        weight('DASH',.14*sm(15.94,16.06,t)+g*1.43 if i in (3,6) else 0.)
        if 'umbilical_socket' in R:L['ARC'].location=R['umbilical_socket'].matrix_world.translation+Vector((2,-2,14))
        weight('ARC',gauss(t,34.574,.056)+.27*gauss(t,34.71,.043))
        # Warning emitter on the console sweeps to red through startup and then powers down.
        L['WARNING'].location=(283*sin(t*2.54),-222+143*cos(t*2.54),123+51*cos(t*3.4))
        aim(L['WARNING'],(0,0,334))
        weight('WARNING',.29*gate(t,16.5,19,39,41.5)*(.38+.62*max(0,sin(2*pi*t*1.097))**2))
        if i==0:
            L['BOUNCE'].location=(-249+25*t,-418,186+25*t);aim(L['BOUNCE'],(-115,0,70))
            weight('BOUNCE',.41)
        else:
            L['BOUNCE'].location=(147,-561,527);aim(L['BOUNCE'],(0,-20,433))
        if i==10:
            weight('CUTTER',.57);weight('CRANE',.76)
            weight('BOUNCE',.4)
            weight('NIGHT-D',.65*sm(43.45,44.34,t))
            L['NIGHT-D'].location=loc+Vector((-385,173,268));aim(L['NIGHT-D'],loc)
            weight('NIGHT-C',.50*sm(43.45,44.34,t))
            L['NIGHT-C'].location=loc+Vector((310,244,245));aim(L['NIGHT-C'],loc)
    if i>=11:
        b=sm(57,60,t)
        attitude=sm(64.8,67.3,t)
        sky=k(t,(45.5,1.05),(48.0,.88),(50.35,.78),(52.41,1.12),(54.25,1.04),(56.4,1.12),(58.45,1.06),(59.9,1.19),(62.82,1.),(66.76,1.),(71.55,.67),(73.49,.91))
        for key,pos,target,mul in [
            ('NIGHT-A',(-586,-524,806),(0,0,385),.89*sky),
            ('NIGHT-B',(566,-358,392),(0,0,408),.90),
            ('NIGHT-C',(327,349,761),(0,0,377),1.0),
            ('NIGHT-D',(-504,362,620),(0,0,418),.92+attitude*.39),
            ('NIGHT-E',(95,-720,432),(0,0,386),.72+b*.36),
            ('NIGHT-F',(58,33,1035),(0,0,399),1.08),
            ('EARTHSHINE',(-90,30,-350),(0,0,255),.83)]:
            shift=Vector((x,y,z-340))
            L[key].location=Vector(pos)+shift;aim(L[key],Vector(target)+shift)
            weight(key,mul)
        import remap
        sec=remap.real(t)
        lift=gate(sec,58.68,60.31,64.89,65.22)
        if sec>57.:weight('NIGHT-D',(.92+attitude*.39)*(1.-.44*gate(sec,58.34,59.5,60.75,61.67)))
        if lift>0:
            # A moving three-quarter key grazes the dark underside and catches the cheek.
            weight('NIGHT-A',.89*sky+.38*lift)
            face=R['head'].matrix_world@Vector((0,-24,496))
            key='BOUNCE'
            L[key].location=face+Vector((-182.,-300.,90.))
            aim(L[key],face+Vector((-62.,-80.,-32.)))
            weight(key,.51*lift)
            weight('NIGHT-B',.90+.27*lift)
        bursts=[(remap.real(q[0]),*q[1:]) for q in SALVO] if t<66.4 else remap.ECHO
        if sec*24.<1005:
            import ionpaths
            bursts=[]
            for j,(br,where,color) in enumerate(ionpaths.lighting(sec)):
                key='TRACE%d'%j
                L[key].location=where
                L[key].data.color=color
                weight(key,br)
        else:
            for j in range(3):L['TRACE%d'%j].data.color=(1.,.125,.076)
        for j,(mid,s,h,_,power) in enumerate(bursts):
            dt=sec-mid
            if abs(dt)>.47:continue
            key='TRACE%d'%(j%3)
            L[key].location=Vector((s*187,dt*2202,h*284))+loc
            weight(key,gauss(sec,mid,.078 if t<66.4 else .117)*power*1.35)
        eye=R['head'].matrix_world@Vector((0,-72,496))
        L['PULSE'].location=eye+Vector((6,-25,-365*sm(62.73,65.3,t)))
        weight('PULSE',.19*flares(t)+.13*gauss(t,62.32,.27)+.02*gate(t,61.25,62.,65.,66.))
        f=sec*24
        if 970<=f<=1024:
            lift=.2*gauss(f,979.,2.8)+.45*gauss(f,992.,2.)+.57*gauss(f,1009.,2.4)+.83*gauss(f,1022.,1.4)
            weight('PULSE',lift*.16+.014)
            weight('NIGHT-C',.73+.52*lift)
            weight('NIGHT-A',.79*sky+.18*lift)
        if 1140<=f<1498:
            weight('NIGHT-D',.43+.41*gauss(f,1418.,34.))
            weight('NIGHT-A',.86*sky+.21*gauss(f,1322.,16.)+.38*gauss(f,1442.,11.))
            weight('NIGHT-C',.76+.45*gauss(f,1157.,8.)+.21*gauss(f,1444.,20.))
            if 1263.5<f<1336.:
                p=R['grip.L'].matrix_world.translation
                L['PULSE'].location=p+Vector((6,-39,11))
                weight('PULSE',.016+.099*gate(f,1268.,1292.,1310.,1324.)+.27*gauss(f,1320.7,1.23))
        if 1497.5<=f:
            weight('NIGHT-D',.38+.19*gauss(f,1527.,8.))
            weight('NIGHT-C',.83+.27*gauss(f,1525.,8.))
            weight('NIGHT-B',1.27)
        if R.get('emit'):
            em=R['emit'].matrix_world
            L['BLAST'].location=em.translation+em.to_quaternion()@Vector((0,0,72))
        # Cool reflected spill, continuous with the blue-white charge.
        L['BLAST'].data.color=(.105,.55,1.)
        surge=gauss(f,1558.72,1.62)+.83*gauss(f,1566.5,1.25)
        weight('BLAST',.23*charge(t)**2+(1.1+1.45*surge)*blast(t)+.72*surge)
