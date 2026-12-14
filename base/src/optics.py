"""Analytic camera dolly. Values use the 36 mm vertical gate of the RX-0 master."""
import bpy,math
from mathutils import Vector,Quaternion,Matrix,Euler
from timing import *
import atelier as A
CAM=None
def setup(R):
    global CAM
    A.section('50.1  |  CAMERA','CIN')
    data=bpy.data.cameras.new('Large format · Iris')
    data.type='PERSP'
    data.sensor_fit='VERTICAL';data.sensor_height=36;data.sensor_width=36
    data.clip_start=.48;data.clip_end=280000
    data.dof.use_dof=True;data.dof.aperture_ratio=1.33;data.dof.aperture_blades=9
    CAM=bpy.context.scene.camera=R['cine.cam']=A.obj('Camera | DAWN',None,data,(0,0,0))
    CAM.rotation_mode='QUATERNION'
    return CAM
def vp(x):return x.matrix_world.to_translation()
def orbital(target,az,alt,f,h):
    a,u=radians(az),radians(alt)
    return Vector(target)+Vector((sin(a)*cos(u),-cos(a)*cos(u),sin(u)))*(h*f/36)
def settle(t):
    amp=.13*gauss(t,16.1,.116)+.62*turn(t,18.04,1.3)+.51*turn(t,18.78,1.4)+.53*turn(t,19.83)
    amp+=.35*turn(t,20.41)+.32*turn(t,30.83)+.39*gauss(t,34.58,.12)+.48*gauss(t,41.56,.3)
    amp+=.56*turn(t,42.26,.64)+.062*gate(t,37.37,40.1,43.8,45.49)+.087*flares(t)
    amp+=.26*gate(t,71.996,72.047,72.112,72.468)+.026*gate(t,71.02,71.57,71.6,71.73)
    return amp
def shot_params(t,R):
    i=shot(t);fo=None;point=None;fd=0.;roll=0.;az=0.;alt=0.;fs=.014
    # Deliberately avoid panning continuously across a single still pose. Each cut adds a functional detail.
    if i==0:
        s=progress(0.,5.5,t,.20)
        target=Vector((-109+30*s,-29+23*s,55+77*s))
        az=-67+46*s;alt=1.8-15*s;h=156-5*s;f=81.;roll=2.6-3.7*s;fs=.012
        fd=-24+4*s
    elif i==1:
        s=progress(5.5,9.5,t,.18)
        target=Vector((-118+38*s,-15-28*s,248+75*s))
        az=13-39*s;alt=-6+16*s;h=139+18*s;f=99;roll=-2.2+1.3*s;fs=.0175;fd=-26
    elif i==2:
        s=progress(9.5,13.5,t,.29)
        target=Vector((48+9*s,109-33*s,316+158*s))
        az=128-45*s;alt=4-16*s;h=231-67*s;f=66;roll=-3.4+6.3*s;fs=.015;fd=-84+7*s
    elif i==3:
        s=progress(13.5,17.5,t,.06)
        target=Vector((-8+10*s,-17,464-2*s))
        az=-30+39*s;alt=-4.2+4.8*s;h=132-73*s;f=111;roll=.9-1.1*s;fs=.030;fd=-8
    elif i==4:
        s=progress(17.5,19.5,t,.58)
        target=Vector((36*(1-s),-1644+13*sm(18.03,18.33,t),460-64*sm(18.805,19.35,t)))
        az=145+31*s;alt=-9+21*s;h=297-91*s;f=65;roll=8-12*s;fs=.013
        fd=-8
    elif i==5:
        s=progress(19.5,22.5,t,.15)
        target=Vector((0,-1678,404+52*s));az=-169-10*s;alt=-4.-1.8*s;h=471+428*s;f=46
        fs=.0064;fd=-21
    elif i==6:
        s=progress(22.5,26.,t,.21)
        target=Vector((6.7-11*s,-14,461.+1.6*s))
        az=38-45*s;alt=-5-1.6*s;h=77+23*s;f=103;roll=-3.1+2.9*s;fs=.023;fd=-12
    elif i==7:
        s=progress(26.,31.,t,.175)
        point=Vector((-724-55*s,-211-114*s,115+17*s))
        target=Vector((0,-464-96*s,399-15*s));f=24.64+1.29*s;roll=.57-1.45*s;fo=942+146*s;fs=.0073
    elif i in (8,9):
        p=vp(R['umbilical_grip']) if 'umbilical_grip' in R else Vector((74,12,437))
        socket=vp(R['umbilical_socket']) if 'umbilical_socket' in R else Vector((47,31,436))
        if i==8:
            s=progress(31,33+14/24,t,.44)
            w=sm(31.,33.4,t)
            target=Vector((42,-9,399)).lerp(socket.lerp(p,.44),w)
            az=-17-14*w;alt=8+24*w;h=288-135*w;f=65;roll=-2.2+4.1*s;fs=.023;fd=-8
        else:
            s=progress(33+14/24,36,t,.48)
            w=sm(34.53,35.58,t)
            target=socket.lerp(p,.32+.16*w-.39*sm(35.21,35.76,t))
            az=174-23*w;alt=60+11*w;h=115+133*w;f=77-22*w;roll=1.7-6.3*s;fs=.027;fd=-3
    elif i==10:
        # Off-axis launch. Camera is first moored to the hangar, then dragged after the suit at release.
        s=progress(36.,42.,t,.4)
        u=max(0.,t-42.)
        x,y,z,*_=lunge(t)
        lag=.47*sm(42,43.23,t)
        dy=max(0,u-lag)
        py=-520*dy*dy+140*max(0.,dy-2.4)**2
        py+=402*sm(44.6,45.73,t)
        point=Vector((-507+155*s+166*sm(42.4,44.7,t),531-11*s+py,267+70*s-95*sm(41.9,43,t)+28*sm(44,45.5,t)))
        target=Vector((41-28*s,y-145+124*s,306+17*s+.95*z+11.*sm(44,45.5,t)))
        f=29.28+.73*s-1.35*sm(41.87,42.55,t)+23*sm(42.85,45.7,t)
        roll=-2.7+3.7*s+4.2*sm(42.,45.5,t)
        fs=.0075;fd=-76
    else:
        # Single unbroken camera move. The rollout for launch and the orbital telephoto have independent frames.
        h= k(t,(44.5,2530),(45.5,2020),(46.5,1560),(47.8,1375),(49.38,1240),(51.78,1115),
          (53.9,1020),(55.64,891),(56.6,803),(57.66,608),(58.43,336),(59.32,147),(60.55,92),
          (61.54,93),(62.27,107),(62.81,139),(63.4,164),(63.97,194),(64.64,260),(65.12,365),
          (65.85,738),(66.56,1048),(67.28,1155),(67.88,1093),(68.62,745),(69.63,623),(71.,501),(71.86,452),(72.32,566),(73.5,580))
        f=k(t,(45.,34),(48.,43),(53,47),(56.23,44),(58.3,57),(59.96,96),(61.88,96),(63.25,69),
            (64.77,48),(65.51,41),(66.94,54),(68.25,63),(69.7,68),(71.69,109),(73.,92))
        az=k(t,(44.,-9.),(47.,-5.),(52.,2.7),(56.,3.5),(58.,9.8),(59.96,-4),(61.8,2),(63.11,-12.7),
            (64.95,-1.5),(66.55,-17),(67.63,-4),(68.02,-16),(68.52,-34),(69.5,-17),(70.25,1))
        alt=k(t,(44.,3),(50,0),(54,-3.3),(57.6,-2.7),(59.63,-5),(61.76,1.7),(62.38,3.4),(62.97,-8.1),
            (64.06,-3),(65.4,-6.0),(66.86,-16),(68.34,-8),(69.77,2),(71.5,3))
        roll=k(t,(44.5,2),(48.,-.18),(53.,.14),(56.6,-.38),(59.,-2.35),(61.8,.2),(63.04,3.7),
            (64.4,1.4),(65.78,-7.2),(67.67,6.5),(69.34,1.9),(71.9,-.55),(73.7,0))
        pz=k(t,(45.5,340),(51.7,332),(55.,338),(56.87,350),(57.97,361),(58.92,448),(59.6,462),
            (61.26,477),(62.03,494),(62.57,502),(62.98,462),(63.45,414),(63.92,352),
            (64.71,251),(65.18,264),(66.45,381),(68.6,386),(70.6,389),(72.3,389))
        px=k(t,(56,0),(57.9,18),(58.9,-8),(59.73,0),(64.35,0),(66.62,24),(68.91,-19),(71.6,-44))
        py=k(t,(56,0),(58.15,-33),(59.90,-37),(61.64,-31),(62.81,-23),(63.7,-47),(64.5,-32),(65.95,0),(68.05,-58),(69.97,-100))
        target=Vector((px,py,pz))
        if 58.4<t<62.91:
            # Track the optical bench as it travels upwards, with space for the fork.
            eye=R['head'].matrix_world@Vector((0,-17,501+10*sm(61.4,62.45,t)))
            target=target.lerp(eye,.75*gate(t,58.4,59.44,62.5,62.91))
        if t>68.43:
            w=sm(68.43,70.44,t);target=target.lerp(Vector((-6,-47,431)),w)
            target.z+=13*sm(70.8,71.78,t)
        point=orbital(target,az,alt,f,h)
        blend=sm(68.79,71.73,t)
        if blend and R.get('emit'):
            aim=Vector((0,-1170,405))
            # The energy source lands near the lower left, and tracks straight into the glass.
            point=point.lerp(aim,blend)
            if t>72.001:point+=Vector((0,-1,0))*88*sm(72.,72.246,t)
        fs=k(t,(45, .008),(56.3,.011),(58.4,.016),(60.1,.036),(62.8,.029),(64.58,.015),(66.1,.009),(70.6,.011))
        fd=k(t,(45,0),(47,-73),(49,-126),(51,-52),(54,-87),(57,0),(59.7,5),
              (62.42,-4),(63.15,-18),(64.93,-17),(66.97,-35),(68.63,-12),(70.57,5),(71.73,-260))
    if point is None:point=orbital(target,az,alt,f,h)
    if fo is None:fo=(point-target).length+fd
    dr=(target-point).normalized()
    q=dr.to_track_quat('-Z','Y')
    aa=settle(t)
    if t>=71.6:
        kickback=gate(t,72.,72.122,72.18,72.62)
        rotation=Euler((radians(.47*kickback+aa*(sin(34.2*t)+.25*cos(26*t))),radians(.18*kickback+aa*.61*cos(22.*t)),radians(roll+aa*.59*sin(28.4*t))),'XYZ')
    else:
        rotation=Euler((radians(aa*(sin(80.2*t)+.22*cos(102*t))),radians(aa*.9*cos(67.2*t)),radians(roll+aa*.58*sin(50.7*t))),'XYZ')
    q=q@rotation.to_quaternion()
    return point,q,f,max(40,fo),fs
def apply(t,R):
    p,q,f,fo,fs=shot_params(t,R)
    c=R['cine.cam'];c.location=p;c.rotation_quaternion=q;c.data.lens=f
    c.data.clip_start=(.48 if shot(t)!=7 else max(155.,-p.x-454.))
    c.data.dof.focus_distance=fo;c.data.dof.aperture_fstop=fs
    return p,q,f,fo,fs
