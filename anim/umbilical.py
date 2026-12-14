"""The shoulder quick-release, retracting main line and forked electrical flash.
Geometry centres are authored in the prop's local grip and socket frames.
"""
from math import sin,cos,pi,exp,radians
from mathutils import Vector as V,Quaternion as Q,Matrix as M
import numpy as np,bpy
import atelier as A
T={}
Y=V((0,1,0));X=V((1,0,0));Z=V((0,0,1));TOP=V((190,440,964))
def coat(name,col,metal,rough,em=0):
    m=bpy.data.materials.new('UM · '+name)
    if not m.node_tree:m.use_nodes=True
    m.diffuse_color=(*col,1)
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',(*col,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*col,1)),('Emission Strength',em)]:
        bs.inputs[k].default_value=v
    return m
def materials():
    T['sleeve']=coat('玄武岩护套',(.027,.034,.051),.16,.38)
    T['poly']=coat('硫化橡胶',(.013,.016,.021),.095,.55)
    T['metal']=coat('铣削钛合金',(.305,.358,.419),.82,.315)
    T['ink']=coat('阳极氧化',(.078,.092,.126),.76,.275)
    T['silver']=coat('铂银压环',(.55,.64,.72),.885,.21)
    T['tan']=coat('热警示标记',(.935,.334,.047),.34,.297)
    T['orange']=coat('橙红外胶',(.62,.064,.012),.20,.306)
    T['bronze']=coat('紫铜插片',(.42,.17,.067),.76,.225)
    T['mark']=coat('耐热反光漆',(.836,.851,.865),.11,.43)
    T['warm']=coat('电缆电位灯',(1,.147,.019),.14,.201,3.07)
    T['cold']=coat('对接灯',(.055,.486,1.),.19,.21,4.48)
    T['arc']=coat('端弧耀斑',(.28,.633,1.),0,.54,35)
    T['fork']=coat('辉光余焰',(.22,.36,1.),0,.61,11)
    T['socketlight']=coat('供电标记',(.068,.50,1.),.08,.28,6.)
    T['pilot']=next(n for n in T['socketlight'].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
def cyl(name,p,y0,y1,rr,mm,r2=None,b=.12,n=28):
    return A.cyl(name,p,(0,y0,0),(0,y1,0),rr,T[mm],b,n,r2)
def ring(name,p,y0,y1,r0,r1,mm,b=.10,n=28):
    return A.ring(name,p,(0,y0,0),(0,y1,0),r0,r1,T[mm],b,n)
def profile(name,p,start,keys):
    vals=[]
    y0=start
    for j,(y,r,ma,*opt) in enumerate(keys):
        vals.append(cyl(name+' '+str(j),p,y0,y,r,ma,*opt))
        y0=y
    return vals
def radial(name,p,count,rad,y,width,depth,thick,ma,phase=0,b=.1):
    for j in range(count):
        a=2*pi*(j/count+phase)
        A.box(name,p,(rad*sin(a),y,rad*cos(a)),(width,depth,thick),T[ma],b,(0,a*180/pi,0),min(.42,.15*width))
def support(F,R):
    A.section('21 · 颈后充能接口 / TRAVELLING SADDLE','SUP')
    cfg=F._hand_local(32.8)
    pos=cfg@(-Y*28)
    axis=cfg.to_quaternion()
    # Fixed yoke and two staggered telescopic rails behind the left collar.
    origin=V((22.,65.,466.))
    slide=(pos-origin).normalized();length=(pos-origin).length
    seat=R['umbilical_socket']=F.joint('N1 · 断开基准',R['body'],pos)
    seat.rotation_quaternion=axis
    T['seat']=seat;T['seat_pos']=pos;T['origin']=origin
    rig=T['rig']=F.joint('N1.1 · 随动导杆',R['body'],origin)
    rig.rotation_quaternion=slide.to_track_quat('Y','Z')
    T['rigRest']=rig.rotation_quaternion.copy();T['seatRest']=seat.rotation_quaternion.copy()
    T['len']=length
    piston=T['piston']=F.joint('N1.2 · 镀层滑道',rig)
    rod=T['rod']=F.joint('N1.3 · 内层滑道',rig)
    A.box('上鞍背板',R['body'],(21,61,464),(23,16,22),T['ink'],.5,cut=3)
    for side in (-1,1):
        A.cyl('P19 · 鞍后主轴',R['body'],(21+side*3,65,466),(21+side*14,65,466),8.,T['metal'],.15,24)
        A.cyl('P19 · 绝缘片',R['body'],(21+side*14,65,466),(21+side*14.66,65,466),6.,T['sleeve'],.14,22)
    profile('主杆筒座',rig,0,[(7,9,'ink'),(8.6,8.9,'silver'),(25.6,8.45,'sleeve'),(28,9.,'metal'),(29.5,8.6,'orange'),(32.15,8.52,'ink')])
    radial('工形筋',rig,7,8.49,17,2.1,12.1,.67,'ink')
    profile('外滑道',piston,0,[(27,6.84,'metal'),(28.,7.2,'ink'),(30.,7.3,'silver'),(31,7.,'tan'),(31.71,6.8,'ink')])
    profile('内滑道',rod,0,[(23.,5.62,'silver'),(26.,6.3,'ink'),(28.3,7.2,'metal'),(30.04,7.,'ink')])
    A.ball('主缆导向球',seat,(0,-5.3,0),9,T['ink'])
    profile('接缆筒',seat,-16.,[(-11,7.,'ink',11.4),(-6.2,12.12,'metal'),(-4.5,12.96,'silver'),(-3.25,12.55,'socketlight'),(-1.4,12.7,'sleeve')])
    radial('筒外鳍片',seat,10,12.,-9,3.6,6.1,1.51,'ink',.05)
    ring('圆环限位',seat,-1.42,.24,12.7,8.18,'metal')
    ring('绝缘托架',seat,-1.61,.19,8.12,6.12,'poly')
    ring('电极护圈',seat,-1.54,-.61,6.31,4.21,'bronze')
    cyl('触点腔底',seat,-2.66,-1.51,7.3,'poly')
    T['locks']=[]
    for j in range(3):
        ang=2*pi*j/3
        u=V((sin(ang),0,cos(ang)))
        lock=F.joint('基座释锁爪',seat,12.6*u-Y*6.)
        Q0=F.ry(ang*180/pi)
        T['locks'].append((lock,Q0))
        A.box('卡榫外包',lock,(0,4.15,1.12),(4.51,11.6,2.8),T['tan'],.15,cut=.65)
        A.box('卡榫夹片',lock,(0,8.9,-.02),(4.51,2.4,1.81),T['ink'],.075,cut=.45)
        A.cyl('快拆转轴',lock,(-3.1,0,.41),(3.1,0,.41),2.1,T['silver'],.09,16)
def tool(F,R):
    A.section('22 · 主缆快速接头 / N1','UMB')
    T['assembly']=A.section_now
    hand=R['umbilical_grip']=F.joint('N2 · 握把',None)
    plug=R['umbilical_plug']=F.joint('N3 · 端子',hand,-28*Y)
    profile('电缆拔销',hand,-28,[
        (-26.5,10.65,'ink'),(-25.7,11.05,'silver'),(-23.1,10.51,'orange'),(-20.3,10.48,'tan'),(-18.9,9.45,'ink',7.5),(-18.1,7.5,'silver'),(-17.49,6.1,'ink'),
        (15.92,3.59,'poly'),(17.55,6.1,'ink'),(18.65,7.7,'silver'),(21.35,8.6,'orange',10.45),
        (25.1,10.5,'ink'),(26.2,11.05,'silver'),(27.8,11.16,'warm'),(33.1,11.03,'ink'),(34.2,10.6,'metal'),(35.9,10.25,'orange'),(40.9,10.28,'sleeve',9.99)])
    radial('外壳识别短线',hand,10,11.11,30.4,3.45,4.1,1.17,'orange',.05)
    radial('端帽齿块',hand,12,10.51,-22.48,2.89,4.55,1.48,'ink',.02)
    cyc=range(-7,8)
    for i in cyc:
        cyl('握柄压纹',hand,i*2.04-.82,i*2.04+.76,3.91,'sleeve',b=.082)
    cyl('陶瓷绝缘盘',plug,-.56,.21,7.11,'bronze')
    cyl('防护绝缘盘',plug,-1.32,-.37,5.68,'poly')
    for j in range(6):
        u=V((sin(j*pi/3),0,cos(j*pi/3)))*3.5
        A.cyl('铜触头',plug,u-5.16*Y,u-.1*Y,1.06,T['bronze'],.09,12)
        A.cyl('铜触点',plug,u-5.52*Y,u-5.12*Y,.89,T['warm'],.032,12)
    cyl('中触针',plug,-6.,-.6,1.91,'silver')
    for i in range(4):
        cyl('折弯护圈',hand,36.1+i*1.61,36.86+i*1.61,10.28-.19*i,'ink',b=.09)
    n=26;ax=[];radii=[];tints=[]
    for j in range(88):
        insulated=j in (0,1,2,3,4,5,6,7,8,9,10,11)
        band=(j in (2,3,7,8) or j%23 in (15,16))
        for k,(a,rr) in enumerate(((0,8.71),(.19,9.14),(.79,9.18),(.96,8.71))):
            ax.append((j+a)/88.)
            radii.append(rr+(1.02 if insulated else 0))
            tints.append(3 if band else 0 if k==3 else 2 if insulated else 1)
    ribbon=_tube('R1 高压线 · 聚合胶/绝缘护带',[T[i] for i in ('poly','sleeve','orange','tan','ink','mark')],n,ax,radii,tints)
    T['wire']=ribbon
    # Small braided conductor spirals embedded in the dark outer jacket.
    T['guides']=[]
    for j in range(3):
        ys=np.linspace(0,1,155)
        guide=_tube('R1 复合层 · 绞线 '+str(j),[T['ink'] if j!=1 else T['orange']],8,ys,[.929 if j!=1 else .745]*len(ys),[0]*len(ys))
        T['guides'].append(guide)
    A.section('23 · 侧舱主缆提升器 / CAPSTAN','WIN')
    T['winch']=A.section_now
    winch=F.joint('挂接盘',None,TOP)
    A.box('维修孔',winch,(0,0,21),(92,92,12),T['ink'],.92,cut=12)
    for z1,z2,a,b,m in [(0,7,25,18,'metal'),(7,11,32,16,'tan'),(11,19,35,17,'sleeve')]:
        A.ring('钢缆定位箍',winch,(0,0,z1),(0,0,z2),a,b,T[m],.25,28)
    for j in range(8):
        p=Z*(-.9)+V((21.5*sin(j*pi/4),21.5*cos(j*pi/4),0))
        A.cyl('钢缆锁栓',winch,p,p+Z*2,2.06,T['ink'],.17,6)
def _tube(name,materials,n,ax,radii,tints):
    m=bpy.data.meshes.new(name)
    ng=len(ax)
    faces=[]
    mids=[]
    for i in range(ng-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
            mids.append(tints[i])
    faces.extend((list(range(n-1,-1,-1)),list(range(n*(ng-1),n*ng))))
    mids.extend([0,0])
    rim=np.arange(n)*2*pi/n
    circles=np.stack((np.cos(rim),np.sin(rim)),axis=1)
    pts=[(x,y,k) for k in range(ng) for x,y in circles]
    m.from_pydata(pts,[],faces)
    for material in materials:m.materials.append(material)
    m.polygons.foreach_set('material_index',np.asarray(mids,dtype=np.int32))
    m.polygons.foreach_set('use_smooth',np.asarray([True]*(len(faces)-2)+[False]*2,dtype=bool))
    m.update()
    o=A.obj(name,None,m,(0,0,0));o['film_keep']=1;o['flex']=1
    return o,np.array(ax),np.array(radii)[:,None,None],circles[None,:,0:1],circles[None,:,1:2]
def _norm(v):
    return v/np.maximum(1.e-9,np.sqrt(np.sum(v*v,axis=1,keepdims=True)))
def _draw(info,ctrl,twist=None):
    o,xx,rad,ca,sa=info
    c=np.array(ctrl)
    if len(c)!=len(xx) or twist is not None:
        lengths=np.concatenate(([0.],np.linalg.norm(np.diff(c,axis=0),axis=1).cumsum()))
        c=np.stack([np.interp(xx*lengths[-1],lengths,p) for p in c.T],axis=1)
    tangent=_norm(np.gradient(c,axis=0))
    i=_norm(np.cross(np.array([.884,.22,-.26]),tangent))
    j=np.cross(tangent,i)
    if twist is not None:
        a=xx*12+twist
        c+=9.*(i*np.cos(a[:,None])+j*np.sin(a[:,None]))
    pts=(c[:,None,:]+rad*(ca*i[:,None,:]+sa*j[:,None,:])).astype(np.float32)
    o.data.vertices.foreach_set('co',pts.reshape(-1));o.data.update()
def electric(F,R):
    A.section('24 · 线束电离 / CORONA','EL')
    T['corona']=A.section_now
    lines=[]
    for j in range(8):
        u=np.linspace(0,1,25 if j<3 else 12)
        thickness=.47 if j==0 else .26 if j<3 else .108
        thickness*=1.-.47*u
        lines.append(_tube('辉弧 · %02d'%j,[T['arc' if j<3 else 'fork']],7,u,thickness,[0]*len(u)))
    T['arcs']=lines
def discharge(F,t,base,grip):
    on=34.515<=t<34.89
    show(T['corona'],on)
    if not on:return
    c=base@T['seat_pos'];b=grip.translation-grip.to_quaternion()@Y*32
    d=(b-c).length
    f=clip=(t-34.515)/.375
    # Stepped fractal branching along a stretched discharge filament.
    T['pilot'].default_value=4.+45.*max(0,1.-f)
    for n,(o,u,*_) in enumerate(T['arcs']):
        life=1.-F.smooth(f, .29+.06*n,.86+.017*n)
        rand=np.random.default_rng(1103+n*149+int(t*30))
        a=np.array(c+X*(3.5*cos(n*1.7))+Y*(3.7*sin(n*1.7)))
        z=np.array(b+X*(1.51*sin(n*4.7))+Z*(2.38*cos(n*1.7)))
        p=a+(z-a)*u[:,None]
        fall=np.sin(pi*u)[:,None]
        p+=fall*(np.array((4.1*sin(n*4.8),4.7*cos(n*2.7),6.6*sin(n*2.5)))+rand.normal(size=p.shape)*(1.0+1.71*f))
        if n>=3:
            p=a+(p-a)*.53+np.array((21*sin(n*1.9),17*cos(n*1.7),16.*cos(n))) *u[:,None]**1.6
        p=a+(p-a)*max(.01,life)
        _draw(T['arcs'][n],p)
def build(F,R):
    T.clear()
    materials()
    support(F,R)
    tool(F,R)
    electric(F,R)
    pose(F,R,0)
def show(coll,visible):
    if coll.hide_render==visible:coll.hide_render=not visible
    for item in coll.objects:
        if item.get("flex") and item.hide_render==visible:item.hide_render=not visible
def pose(F,R,t):
    c=F.smooth(t,35.31,36.59)
    span=T['len']-41*c
    fold=F.rx(-110*F.smooth(t,35.84,37.84))
    T['seat'].location=T['origin']+fold@((T['seat_pos']-T['origin'])*(span/T['len']))
    T['seat'].rotation_quaternion=fold@T['seatRest']
    T['rig'].rotation_quaternion=fold@T['rigRest']
    T['piston'].location.y=(span-28)*.48
    T['rod'].location.y=span-30.5
    T['pilot'].default_value=5.6*(1.-F.smooth(t,34.64,34.96))
    for j,(lock,q) in enumerate(T['locks']):
        lock.rotation_quaternion=q@F.rx(53*F.smooth(t,34.43+j*.014,34.55+j*.015))
    show(T['assembly'],t<37.85)
    show(T['winch'],t<45.5)
    if t>=37.85:
        R['umbilical_grip'].matrix_basis=F.mat((190,440,1030),F.rx(90))
        show(T['corona'],False)
        return
    base=F._body_abs()
    if t<=35.25:
        grip=base@F._hand_local(F.clip(t,32.8,35.25))
    else:
        start=T['letgo']
        x,y,z,roll,pitch,turn=F.track(t,[
            (35.25,*start.translation,0,0,0),
            (35.42,189,-123,478,38,22,8),
            (35.65,254,-96,563,87,13,-15),
            (35.96,238,45,680,132,25,-34),
            (36.43,156,183,789,174,34,-66),
            (36.88,130,343,853,198,9,-38),
            (37.29,190,438,903,214,-7,-33),
            (37.85,190,440,1029,240,-13,-29)])
        f=F.smooth(t,35.25,36.47)
        qq=F.rot(roll,pitch,turn)@start.to_quaternion()
        qq=qq.slerp(F.rx(90.)@F.ry(53*sin((t-35.37)*4)),f)
        grip=F.mat((x,y,z),qq)
        # Release into the palm opening before the cable snaps back.
        if t<35.5:
            opening=F._body_abs()@F._hand_local(t)
            offset=F.smooth(t,35.25,35.37)
            contact=opening@V((-26*offset,0,-13*offset))
            k=F.smooth(t,35.33,35.5)
            grip=F.mat(contact.lerp(grip.translation,k),opening.to_quaternion().slerp(qq,k))
    R['umbilical_grip'].matrix_basis=grip
    discharge(F,t,base,grip)
    h=grip.translation
    y=grip.to_quaternion()@Y
    v=F.smooth(t,35.29,37.79)
    b=h+y*39.7
    p=np.array(b);q=np.array(TOP)
    f=F.clip((TOP.z-b.z)/210.,0,1)
    whip=F.smooth(t,34.79,35.24)*(1.-F.smooth(t,35.58,36.23))
    p1=np.array(b+(y*(48.+41.*whip)+Z*(78.-69.*whip)+V((50,-81,0))*whip)*f)
    p2=np.array(V((87+336*whip,20-310*whip,806-184*whip)).lerp(TOP,.87*v))
    p3=np.array(V((156,291,881)).lerp(TOP,.81*v))
    p4=np.array(V((190,433,881)).lerp(TOP,.93*v))
    s=np.linspace(0,1,241)[:,None]
    w=1.-s
    path=w**5*p+5*s*w**4*p1+10*s**2*w**3*p2+10*s**3*w**2*p3+5*s**4*w*p4+s**5*q
    b=F.smooth(t,35.46,37.23)
    path=path*(1-b)+b*(p*w+q*s)
    kick=F.smooth(t,34.51,34.83)*(1-F.smooth(t,36.11,37.09))
    path[:,0]+=np.sin(pi*s[:,0])*(1.21*sin(1.98*t)+kick*(41+26*np.sin(18*s[:,0]-13*t)))
    path[:,1]+=np.sin(pi*s[:,0])*(.81*cos(2.44*t)+kick*(25*np.sin(14*s[:,0]-11*t)))
    _draw(T['wire'],path)
    for j,guide in enumerate(T['guides']):_draw(guide,path,2.0944*j)
