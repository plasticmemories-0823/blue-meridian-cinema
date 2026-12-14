"""Mechanical acting for the original Blue Meridian performance.
All controls are functions of time. No object depends on previous samples.
Units: original model grid, angles in degrees, time in seconds.
"""
from math import pi, sin,cos,atan2,acos,asin,exp,sqrt,radians,degrees,copysign
from bisect import bisect_right
from mathutils import Vector as V, Matrix as M, Quaternion as Q
import bpy,atelier as A,sys
import airborne
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
Z=(0,0,0)
LIMBS=(('L',1),('R',-1))
X=V((1,0,0));Y=V((0,1,0));U=V((0,0,1))
def rx(a):return Q(X,radians(a))
def ry(a):return Q(Y,radians(a))
def rz(a):return Q(U,radians(a))
def rot(x=0,y=0,z=0):
    return rz(z)@ry(y)@rx(x)
def mat(v=Z,q=None):return M.LocRotScale(V(v),q,None)
def clip(x,l=0,r=1):return max(l,min(r,x))
def smooth(t,a,b):
    u=clip((t-a)/(b-a))
    return u*u*(3-2*u)
def pulse(t,t0,rise,fall):return exp(-((t-t0)/(rise if t<t0 else fall))**2)
def mix(a,b,f):return a+f*(b-a)
def _slope(a,b,h0,h1):
    if a*b<=0:return 0.
    return 3.*(h0+h1)/((2*h1+h0)/a+(2*h0+h1)/b)
def track(t,frames):
    """C1 shape-preserving channel splines with constant extrapolation."""
    if t<=frames[0][0]:return frames[0][1:]
    if t>=frames[-1][0]:return frames[-1][1:]
    j=bisect_right(frames,(t,1.e50))-1
    f0=frames[j];f1=frames[j+1]
    prv=frames[max(0,j-1)];nxt=frames[min(len(frames)-1,j+2)]
    hp=f0[0]-prv[0];h=f1[0]-f0[0];hn=nxt[0]-f1[0];x=(t-f0[0])/h
    w=x*x*(3-2*x);a=h*x*(1-x)**2;b=-h*x*x*(1-x)
    result=[]
    for k in range(1,len(f0)):
        d=(f1[k]-f0[k])/h
        left=_slope((f0[k]-prv[k])/hp,d,hp,h) if hp else 0.
        right=_slope(d,(nxt[k]-f1[k])/hn,h,hn) if hn else 0.
        result.append(mix(f0[k],f1[k],w)+a*left+b*right)
    return tuple(result)
def joint(name,parent,at=Z):
    obj=A.group(name,parent,at);obj.rotation_mode='QUATERNION'
    return obj
def wrap(name,parent,pivot,children):
    o=joint(name,parent,pivot)
    inv=joint(name+' · 零位',o,-V(pivot))
    for c in children:c.parent=inv
    return o
def grab(name):return bpy.data.objects[name]
def kid(o,label):
    return next(x for x in o.children if label in x.name)
def _fingers(wrist,s):
    chains=[]
    for root in sorted((x for x in wrist.children if '手指 ' in x.name),key=lambda o:o.name):
        links=list(root.children)
        ax=sorted([o for o in links if o.name.split(' · ')[-1].split()[0]=='指轴'],key=lambda o:-o.location.x*s)
        assert len(ax)==3,root.name
        pivots=[c.location.copy() for c in ax]
        mid=joint('PIP · 中节',root,pivots[1])
        tip=joint('DIP · 末节',mid,pivots[2]-pivots[1])
        p0=next(o.location for o in links if '近节' in o.name)
        p1=next(o.location for o in links if '中节' in o.name)
        p2=next(o.location for o in links if '末节' in o.name)
        for o in links:
            refs=pivots if '指轴' in o.name else [p0,p1,p2]
            j=min(range(3),key=lambda j:(refs[j]-o.location).length_squared)
            if '刻槽' in o.name:j=1
            if j:
                o.parent=mid if j==1 else tip
                o.location-=pivots[j]
        chains.append((root,mid,tip))
    assert len(chains)==4
    return chains,kid(wrist,'拇指球座')
def _flex(side,s,t,amount,stagger=0):
    fingers,thumb=D[side]['fingers']
    for j,(root,mid,tip) in enumerate(fingers):
        u=clip(amount+stagger*(j-1.6),0,1)
        frame=D.get('impact') or 0.
        if s>0 and 1262.<frame<1337.:
            from coda_act import fingers as finger_weight,grip
            u=mix(u,grip(frame,j,smooth),finger_weight(frame,smooth))
        root.rotation_euler=(radians((j-1.4)*3.45*u),radians(-s*(15.6*u+4.7*u*u)),0)
        mid.rotation_quaternion=ry(-s*(60.0*u+5*u*u))
        tip.rotation_quaternion=ry(-s*(78.0*u-2*u*u))
    grasp=smooth(t,31.58,32.31)*(1.-smooth(t,35.5,35.83)) if s>0 else 0.
    thumb.rotation_euler=tuple(radians(a) for a in (-7*amount,(31+55*grasp)*s*amount,-6*s*amount))
D={}
def _leg_setup(side,s):
    p='04'+side+' · '
    f=grab(p+'Q · 股骨基准')
    lift=grab(p+'U20 · 踝部伸缩')
    stance=lift.parent
    foot=grab(p+'U · 足底基准')
    data=D[side]
    for k,o in [('thigh',f),('foot',foot),('stance',stance)]:
        data[k]=o;data[k+'0']=o.rotation_euler.to_quaternion().copy();o.rotation_mode='QUATERNION'
    data['lift0']=lift.rotation_euler.to_quaternion().copy()
    data['hub']=grab(p+'Q7 · 髋球万向座')
    data['ankle']=lift
    r['cine.knee.'+side]=f
    r['cine.ankle.'+side]=lift
    data['skirts']=[grab('T'+i+'.'+side+' · '+label+'裙总成.'+side) for i,label in [('7','O3/4 · 前'),('7','Q22/23 · 侧'),('8','O10/11 · 后')]]
def _arm_setup(R,side,s):
    data=D[side]
    arm=R['arm.'+side];e=R['elbow.'+side]
    start=next(o for o in arm.children if 'S14' in o.name)
    cap=kid(arm,'肩销座')
    data['upper']=wrap('肱轴 '+side,arm,(81*s,7,452),[start])
    data['cap']=wrap('肩铠 '+side,arm,(75*s,7,452),[cap])
    data['elbow']=e
    h=R['grip.L' if s>0 else 'grip'].parent
    data['hand']=h
    # Hand pivots through its socket; palm and finger carriage stay connected.
    wrist=wrap('腕轴 '+side,e,(15.5*s,0,-73),[h])
    data['wrist']=wrist
    data['fingers']=_fingers(h,s)
    if s<0:
        data['clear']=grab('BS · WW10 · 后翼避位')
        tip=grab('BS · WW10 · 双片翻转')
        emit=joint('辉点 · 蓝光汇聚',tip)
        emit.rotation_quaternion=ry(-degrees(atan2(.072,1)))
        R['emit']=emit
    data['tail']=[]
    for j in range(1,10):
        a='XB.'+side+' · 关节 %02d · '%j
        data['tail'].append((*[grab(a+w) for w in ('偏摆','俯仰')], *([grab(a+w) for w in ('随动 A','随动 B')] if j<9 else [None,None])))
def build(R):
    global r
    r=R;D.clear()
    A.section('20 · 机动演出 / 运动学','ACT')
    D["echo"]=(0.,0.)
    D["passage"]=None
    D["impact"]=None
    D["travel"]=0.
    D["brace"]=0.
    D["return_crown"]=grab('XC.R · XC · 天线避让')
    D["return_left"]=grab('XC.L · XC · 天线避让')
    D['suspension']=wrap('蓄力 · 躯干沉降',R['hips'].parent,Z,[R['hips']])
    D['waist']=wrap('腰胸 · 承力转轴',R['body'].parent,(0,0,370),[R['body']])
    for side,s in LIMBS:
        D[side]={}
        _leg_setup(side,s)
        _arm_setup(R,side,s)
    # Three independent petal pivots leave the main rigid forearm seat in place.
    D["petals"]=[o for o in R["VN"].children if o.type=="EMPTY" and any(k in o.name for k in ("中央叶轴","内叶张开","外叶轴"))]
    if len(D["petals"])!=6:raise RuntimeError("Forearm carriage hierarchy not intact")
    # Follow the paired rail cams all the way down to the last white tips.
    # Leave their own native driver channels in place through transformation.
    from choreography import recipe
    D['clench']={}
    for o in R['VN'].children_recursive:
        if o.type!='EMPTY' or not o.animation_data:continue
        for dr in o.animation_data.drivers:
            vs=dr.driver.variables
            if len(vs)==1 and vs[0].name=='u' and vs[0].targets[0].data_path.endswith('["VN"]'):
                D['clench'].setdefault(o,[]).append((dr.data_path,dr.array_index,recipe(dr.driver.expression)))
    if len(D['clench'])!=18:raise RuntimeError(('Left forearm closure',len(D['clench'])))
    A.set_control('el',0,False);A.set_control('er',0,False)
    _cable_setup(R)
    return D
def _basis(a,b):
    f=a.normalized()
    up=f.cross(b).normalized()
    return M((f,up.cross(f),up)).transposed()
SH=V((76,7,452))
TOUCH=V((65,11,554))
ELBOW_POLE=V((.33,-1,.04))
def ik_pick(h,pole=ELBOW_POLE):
    # Two rigid links with an anatomical lateral socket offset.
    a=V((10,0,-66));b=V((17.63,0,-88.94))
    v=h-SH;reach=clip(v.length,48.5,156)
    cosine=((reach*reach-a.length_squared-b.length_squared)*.5-a.x*b.x)/(a.z*b.z)
    theta=degrees(acos(clip(cosine,-1,1)))
    axis=v.normalized()
    p=(pole-axis*pole.dot(axis)).normalized()
    s=(a.length_squared+reach*reach-b.length_squared)/(2*reach)
    elbow=s*axis+p*sqrt(max(0,a.length_squared-s*s))
    q=(_basis(elbow,v)@_basis(a,rx(-theta)@b).transposed()).to_quaternion()
    return q,theta
def _reach(t):
    # The service socket is rigid on the torso, all positions in body coordinates.
    x,y,z,px,py=track(t,[
        (30.45,127,-95,367,1,.42),
        (31.26,139,-102,420,.97,.08),
        (31.68,136,-94,491,.68,-.6),
        (32.12,120,-25,551,.40,-.88),
        (32.48,93,17,563,.34,-1),
        (32.78,*TOUCH,.33,-1),
        (33.23,*TOUCH,.33,-1),
        (34.07,TOUCH.x+1,TOUCH.y-2,TOUCH.z+1,.38,-1),
        (34.47,TOUCH.x+2,TOUCH.y-3,TOUCH.z+2,.44,-1),
        (34.54,TOUCH.x+4,TOUCH.y-5,TOUCH.z+3,.46,-1),
        (34.75,115,-44,566,.46,-1),
        (35.12,179,-77,508,.77,-.64),
        (35.32,198,-69,462,.99,-.18),
        (35.55,200,-44,404,1,.35),
        (36.07,153,-41,331,.81,.68)])
    pz=.04-1.12*pulse(t,35.24,.40,.45)-.315*pulse(t,31.62,.32,.27)
    return ik_pick(V((x,y,z)),V((px,py,pz)))


# The master camera departs from the manufacturing controls in two places:
# separate transformation times, and the long, real-time post-transformation dive.
# Resolve the override from the shot clock each time. Repeated frames stay exact.
def _echo(t):
    if 66.28<t<68.27:
        import remap
        sec=remap.real(t)
        return smooth(sec,50.40,51.25)*(1.-smooth(sec,59.40,60.82)),sec
    return 0.,0.
def _blend(values,alternate,alpha):
    return tuple(mix(x,y,alpha) for x,y in zip(values,alternate))
def _echo_legs(s,sec):
    if s>0:
        return track(sec,[
           (50.40,-15,39,7,11,18),(51.36,-31,63,12,16,24),
           (52.10,-39,74,14,20,21),(52.95,-18,35,7,12,20),
           (53.48,-4,28,4,10,13),(54.26,5,22,7,11,20),
           (54.92,-17,41,9,12,19),(55.78,-34,59,13,16,18),
           (56.54,-41,78,19,19,21),(57.25,-26,47,12,13,23),
           (58.14,1,19,6,7,13),(58.99,-4,30,8,9,22),
           (59.58,-29,58,13,16,24),(60.55,-41,73,16,18,21)])
    return track(sec,[
           (50.40,-18,44,10,12,17),(51.35,3,22,7,10,24),
           (52.03,8,16,8,13,18),(52.76,-11,39,6,9,19),
           (53.59,-38,67,15,22,22),(54.37,-43,83,17,22,20),
           (54.91,-20,52,9,14,24),(55.55,-3,31,8,9,15),
           (56.74,-6,19,9,13,24),(57.16,-14,35,8,12,20),
           (58.00,-35,65,13,19,18),(58.82,-39,74,14,21,24),
           (59.4,-23,53,9,14,20),(60.36,-5,25,10,11,18)])
def _echo_arms(s,sec):
    if s>0:
        # Countersteer with the claw, retract it on the rightward acceleration.
        return track(sec,[
           (50.38,10,17,6,18,.39),(51.14,1,24,7,38,.45),
           (51.87,-11,26,8,49,.21),(52.42,4,23,10,32,.14),
           (53.32,25,34,16,12,.68),(54.28,18,39,13,18,.82),
           (54.85,7,21,4,30,.32),(55.69,-4,22,5,48,.13),
           (56.36,10,24,9,29,.22),(56.86,1,30,6,41,.26),
           (57.55,18,31,12,23,.60),(58.35,26,37,11,13,.89),
           (58.91,14,27,10,26,.51),(59.49,6,19,5,34,.31),
           (60.44,16,27,7,19,.4)])
    return track(sec,[
           (50.38,9,19,-2,25,.24),(51.36,21,31,-9,15,.56),
           (52.12,13,35,-14,12,.62),(52.67,6,22,-6,29,.15),
           (53.33,-10,16,-2,47,.02),(54.04,-3,13,5,61,.04),
           (54.48,8,15,6,51,.09),(55.14,13,28,-6,32,.33),
           (55.85,22,34,-8,21,.6),(56.58,16,30,-11,29,.42),
           (57.24,9,24,-4,32,.25),(58.,-7,15,3,56,.03),
           (58.95,0,18,4,67,.04),(59.36,11,21,4,44,.16),
           (60.67,1,17,4,69,.02)])
def _echo_body(sec):
    # The neck leads each bank. The shoulder and pelvis settle in succession.
    return track(sec,[
        (50.40,-1.,0,-2.,-1.,-1.),(51.17,-2.4,1.5,4.1,-11.,8.7),
        (51.93,2.1,2.5,1.,-13.,-12.),(52.52,-4.,-1.4,-6.,-6.,-14.),
        (53.49,-3.6,-2.1,-5.,-15.6,2.1),(54.23,1.2,-.8,3.4,-10.,16.4),
        (54.99,2.8,1.3,7.5,-9.,9.2),(55.65,-5.,2.4,3.1,-15.4,-1.2),
        (56.56,-1.5,2.,1.3,-9.,-11.),(57.19,2.,-1.,-4.2,-5.,-13.8),
        (57.99,-4.,-3.,-8.,-12.,-5.),(58.72,-2.,-1.4,-6.,-15.,10.),
        (59.44,1.6,0,4.5,-12.5,11.8),(60.20,2.75,1.7,3.1,-3.,1.8),
        (60.82,3.4,1.2,2.6,-2.,-5.)])

def _leg(side,s,t,u,drop,blend,bias,drag):
    data=D[side]
    close=1-smooth(r.get("curve",{}).get("leg",u),0,1)
    h=V((40*s,0.,336-27*close))
    kn=V((s*(65-3.08988764*close),0.,247-16*close))
    foot=V((s*(106-3.08988764*close),0.,60-16*close))
    # On the cradle the shoe soles stay planted. Compress by solving both links.
    tl=h.z-kn.z;sl=kn.z-foot.z;height=tl+sl-drop
    thigh=-degrees(acos(clip((tl*tl+height*height-sl*sl)/(2*height*tl),-1,1)))
    shin=degrees(asin(clip(-tl*sin(radians(thigh))/sl,-1,1)))
    knee=shin-thigh
    if s>0:
        poses=[(41.90,-20,32,2,0,16),(42.65,-23,48,1,5,19),
            (43.6,-12,51,4,11,21),(45.2,4,30,2,8,26),(45.8,4,34,4,11,21),
            (47.4,-15,51,5,6,21),(49.2,-32,74,12,17,16),
            (51.36,6,22,2,5,26),(52.2,-7,32,4,11,28),
            (53.8,-30,52,8,18,18),(55.65,2,30,5,9,23),
            (56.55,-11,49,3,8,19),(57.52,-33,61,10,16,16),
            (59.65,-16,35,4,9,18),(61.5,-22,36,5,12,21),
            (62.7,-13,28,3,6,16),(64.3,-8,19,4,9,12),
            (65.8,-15,36,8,11,18),(66.65,-36,64,15,18,24),
            (67.8,-53,92,18,24,16),(68.77,-32,63,14,18,24),
            (69.64,-39,77,17,19,20),(71.78,-42,79,18,21,19),
            (72.39,-48,81,16,19,25),(73.30,-39,77,18,20,21)]
    else:
        poses=[(41.90,-9,33,1,0,12),(42.71,-12,39,6,11,21),
            (43.4,-25,55,10,14,23),(45.25,-32,64,7,13,18),(46.8,-34,71,11,18,19),
            (47.47,-37,73,11,17,22),(49.4,5,28,2,3,28),
            (51.45,-34,69,12,18,17),(52.36,-21,51,9,15,24),
            (53.82,3,34,3,5,22),(55.47,-36,74,13,17,17),
            (56.33,-24,48,7,9,18),(57.5,-11,30,3,5,21),
            (58.13,-12,34,6,7,26),(59.68,-4,32,1,5,25),(61.7,-12,43,4,9,20),
            (62.65,-5,33,6,7,16),(64.4,-18,32,7,11,13),
            (65.6,-24,49,11,15,18),(66.61,-13,35,9,9,14),
            (67.54,-2,26,7,13,16),(68.5,3,13,10,13,14),
            (69.32,8,12,7,14,24),(71.77,10,17,9,16,24),(72.34,6,22,8,17,24),
            (73.40,9,16,8,14,19)]
    alpha,sec=D["echo"]
    primary=track(t,poses)
    tx,flex,spread,yaw,plantar=_blend(primary,_echo_legs(s,sec),alpha) if alpha else primary
    tx+=bias*s*3.4
    act=D["passage"]
    if act:
        tx,flex,spread,yaw,plantar=_blend((tx,flex,spread,yaw,plantar),act.legs[side][:5],act.weight)
    pitch=mix(thigh,tx,blend)
    flex=mix(knee,flex,blend)
    spread=spread*blend
    yaw=yaw*blend
    ankle=mix(-shin,plantar,blend)
    f=rz(s*yaw)@ry(-s*spread)@rx(pitch)
    sh=f@rx(flex)
    toe=sh@rx(ankle)
    if act:toe=sh@ry(-s*act.weight*act.legs[side][5])@rx(ankle)
    # The source armature runs from the ankle up. Drive its stance matrix and
    # invert the knee relative to that matrix, preserving every telescopic rail.
    pos=V((s*106,0,0))
    newkn=h+(27*(close-1.+smooth(u,0,1))-drop)*U+f@(kn-h)
    stance=data['stance']
    if D["impact"] and D["impact"]>1048.:
        # The femoral slide and ankle now open at different times. Read each
        # working pivot, so the knee rises with the thigh and the boot remains
        # exactly on its own ankle even during the long split-leg take.
        hub=_relative(data['hub'],data['thigh']).translation
        lower=data['lift0']@(data['thigh'].parent.location+data['thigh'].location)
        ankle_at=data['ankle'].location.copy()
        ball=_relative(r['hips'],r['base'])@V((40*s,0,336))
        newkn=ball-f@(data['lift0']@data['thigh0']@hub)
        stance.location=newkn-sh@(ankle_at+lower)
        foot=pos+ankle_at
    else:stance.location=newkn+sh@(pos-kn)
    stance.rotation_quaternion=sh
    lift=data['lift0']
    data['thigh'].rotation_quaternion=lift.inverted()@sh.inverted()@f@lift@data['thigh0']
    rel=sh.inverted()@toe
    data['foot'].location=(foot-pos)-rel@(foot-pos)
    data['foot'].rotation_quaternion=rel@data['foot0']
    # Armour lifts before the reaching knee and drops onto it after the kick.
    front,out,back=data['skirts']
    front.delta_rotation_euler=(radians(min(0,pitch)*.85),radians(-s*spread*.5),radians(s*yaw*.40))
    out.delta_rotation_euler=(radians(-.10*pitch),radians(-s*(spread*1.58+.38*max(0,-pitch))),radians(s*yaw*.24))
    out.delta_location=(s*spread*.15,.2*spread,.21*spread)
    back.delta_rotation_euler=(radians(max(0,pitch)*.75+4*blend),radians(-s*spread*.34),radians(s*yaw*.1))
def _body(t,bank):
    pitch,tilt,yaw,drop=track(t,[
        (29.8,0,0,0,0),(31.0,.7,0,-2,0),(31.8,2.5,-2.4,-5.2,0),
        (32.85,.1,-1,-2,0),(33.83,1.9,0,-3.2,0),(34.47,2.4,0,-4.5,0),
        (34.83,-1.,1.3,-2.,0),(35.29,-2,2.8,5,0),(36.2,.25,.55,1.7,0),
        (36.42,.75,0,0,0),(37.61,4,0,-2,5.2),(38.12,3.6,.25,-1.3,4.6),
        (40.52,5,0,-2,6.55),(41.37,8.6,.42,-3.1,10.2),
        (41.62,9.6,.8,-4.1,11.5),(42.16,5.,.2,-3.4,4.45),(42.64,.3,.4,-1.8,.6),(43.42,-4,0,2,0),
        (44.79,-6.,1.,-2.2,0),(45.5,-4,0,-2.8,0),(47.52,-4,-1.5,7.,0),
        (49.56,-6.,1.8,-7.3,0),(51.55,-5,-1.1,8.1,0),(53.97,-5.,1.8,-7.,0),
        (55.97,-6.1,-1,6.7,0),(57.52,-4.5,1.8,1.8,0),(58.60,-1.,-.6,-3,0),
        (59.45,0,0,0,0),(61.35,4.4,0,0,0),(62.57,-4,0,-.55,0),
        (63.64,-.5,0,0,0),(64.7,3,0,-1,0),(65.63,-2,-.45,-3,0),
        (66.76,0,-3,-7,0),(67.79,-1,-5.5,-13,0),(68.58,5,2.8,8,0),
        (69.42,2.4,3.7,14,0),(70.3,3.55,3.3,12,0),(71.89,4.25,2.14,12.5,0),
        (72.16,-2.9,-3,4,0),(72.43,-1.3,.53,6,0),(73.5,2.2,2.1,10,0)])
    tilt-=2.3*bank
    tip,turn=track(t,[
        (29.12,2.45,0),(30.85,-3.4,1.15),(31.97,-2.2,-10.2),(33.,-2.7,-10.4),
        (34.53,1.2,-8.5),(34.72,3.4,-13.),(35.42,-2.4,-5.2),(36.09,-3.2,1.2),
        (38.56,-5.,.5),(40.72,-6,-1),(41.4,-10.4,.32),
        (42.,-9.4,-.4),(43.4,-15.8,3.7),(45.04,-18.7,-8.),(46.25,-17.,-11.4),
        (47.22,-13.1,13.8),(48.8,-16.3,2.2),(49.48,-16.,-19.8),(50.94,-15.4,2.1),
        (51.29,-12.,10.50),(52.33,-15.,16.6),(53.69,-12.8,-18.5),
        (54.86,-16.,-3.2),(55.81,-12.5,13.4),(56.76,-13.2,8.4),(57.47,-8.,-8.),
        (58.62,-4.8,2.3),(59.60,-6.75,-1.9),(60.23,4.1,.33),
        (60.85,10.,0),(61.15,9.7,0),(61.51,11.2,.2),(61.88,9.1,0),
        (62.38,-7.,-1.2),(62.64,-9.8,1.1),(62.96,-4.2,1.8),(63.55,-2.3,.5),
        (64.6,2.6,-3.1),(65.5,-3.5,-5.),(66.43,-5.15,-3.8),(67.5,1.82,9.1),
        (68.12,3.,-1.),(69.4,1.16,-15.),(70.78,2.1,-12.15),(71.95,1.84,-12.7),
        (72.18,-3.4,-8.),(72.45,.24,-7.4),(73.37,1.,-11.)])
    alpha,sec=D["echo"]
    if alpha:pitch,tilt,yaw,tip,turn=_blend((pitch,tilt,yaw,tip,turn),_echo_body(sec),alpha)
    jitter=exp(-max(t-61.1,0)*4.2)*smooth(t,60.98,61.13)
    tip+=jitter*(.5*sin(t*47)+.53*sin(t*34))
    turn+=jitter*.67*sin(t*43)
    if t>34.54:
        rattle=exp(-(t-34.54)*7.5)*sin((t-34.54)*34)
        tip+=rattle*1.08;yaw+=rattle*.48
    if t>41.5:
        rattle=exp(-(t-41.5)*6.)*sin((t-41.5)*35)
        pitch+=rattle*1.33;turn+=rattle*.43
    if 36.0<=t<45.5:
        import remap
        f=24.*remap.real(t)
        # Keep the torso near vertical on the rail. All 45 degrees of
        # launch pitch arrive on the root, without a second waist rotation.
        if f<768.50:
            pitch*=1.-.64*smooth(f,657,758)
        else:
            pitch=0.
            tilt*=.15
            yaw*=.30
            tip=-17.25+2.2*pulse(f,770.1,.92,2.8)-4.3*smooth(f,778.,788.)
            drop=8.3*(1.-smooth(f,769.,782.))
    roll=-2.5*bank
    act=D["passage"]
    if act:
        pitch,tilt,yaw=_blend((pitch,tilt,yaw),act.chest,act.weight)
        tip,turn,roll=_blend((tip,turn,roll),act.eyes,act.weight)
        drop=mix(drop,D["travel"],act.weight)
    D['suspension'].location.z=-drop
    D['waist'].rotation_quaternion=rot(pitch,tilt,yaw)
    # This is a transient performance override. All authored controls remain intact.
    A.set_control('yaw',turn,False)
    A.set_control('pitch',clip(tip,-14.,14.),False)
    r['head'].parent.delta_rotation_euler=(radians(tip-clip(tip,-14,14)),radians(roll),0)
    f=D.get('impact') or 0.
    if f>1532.:
        from director import target
        collar=r['base'].matrix_world@_relative(r['body'],r['base'])
        mark=collar.inverted()@V(target(f))-V((0.,-3.,481.))
        native=rz(turn)@rx(clip(tip,-14.,14.))
        start=r['head'].parent.delta_rotation_euler.to_quaternion()@native
        end=start
        for j in range(3):
            axis=(mark-end@V((0,-20,16))).normalized()
            end=rz(degrees(atan2(axis.x,-axis.y)))@rx(-degrees(asin(axis.z)))@ry(roll)
        look=start.slerp(end,smooth(f,1532,1542))
        r['head'].parent.delta_rotation_euler=(look@native.inverted()).to_euler('XYZ')
    if 969.<f<1036.:
        from coda_act import shrug,pressure
        r['head'].parent.delta_location.z=2.6*pulse(f,975.2,2.6,2.0)-shrug(f,smooth)*(1.8+.43*pressure(f))
    else:r['head'].parent.delta_location.z=0.
    return drop
def _relative(child,ancestor):
    # Read actual joint bases. Cached world matrices still have the last
    # exposure until the scene updates after the performance.
    transform=M.Identity(4)
    while child!=ancestor:
        if child is None:raise RuntimeError('Lost arm hierarchy')
        transform=child.matrix_parent_inverse@child.matrix_basis@transform
        child=child.parent
    return transform
def _optical_pose(f,q,el):
    from director import target
    arm=D['R']
    upper=arm['upper']
    socket=(r['base'].matrix_world@_relative(upper.parent,r['base'])@
            upper.matrix_parent_inverse@M.Translation(upper.location))
    local=socket.inverted()@V(target(f))
    lens=_relative(r['emit'],upper)
    spot=lens.translation
    ray=(lens.to_quaternion()@U).normalized()
    a=spot.dot(ray)
    # Fit the live shoulder, elbow and optical mark to the white-out by
    # rotating the whole arm as a rigid chain about the shoulder socket.
    reach=local.length_squared-spot.length_squared+a*a
    if reach<=0:raise ValueError(('Optical target too close',f))
    end=spot+ray*(sqrt(reach)-a)
    return (q@end).rotation_difference(local)@q
def _overhead(f,twist,wrist):
    # The fist crosses the brow in shoulder coordinates, then accelerates past
    # the overhead mark. The elbow pole defines which side folds at the apex.
    from coda_act import HAND_PATH,POLE_ROLL
    x,y,z,px,py,pz=track(f,HAND_PATH)
    h=V((x,y,z));axis=h.normalized()
    pole=V((px,py,pz))
    side=(pole-axis*axis.dot(pole)).normalized()
    a=V((-10.,0.,-66.))
    seat=V((-15.5,0.,-73.))
    b=rz(twist)@(seat+wrist@(V((-19.,0.,-96.))-seat))
    k=.5*(h.length_squared-a.length_squared-b.length_squared)-a.x*b.x
    ca=a.z*b.z;sa=-a.z*b.y
    el=clip(degrees(atan2(sa,ca)+acos(clip(k/sqrt(ca*ca+sa*sa),-1.,1.))),8.,90.)
    rest=a+rx(-el)@b
    d=(a.length_squared+rest.length_squared-b.length_squared)/(2.*rest.length)
    elbow=axis*d+side*sqrt(max(0.,a.length_squared-d*d))
    q=(_basis(elbow,axis)@_basis(a,rest).transposed()).to_quaternion()
    # Carry the elbow around the fixed fist mark, tucking the swept housing
    # outside both the shoulder shell and the back frame.
    tuck=37.*smooth(f,1519,1525)*(1.-smooth(f,1530,1536))
    return Q(axis,radians(track(f,POLE_ROLL)[0]+tuck))@q@ry(-4.45),el
def _clench(frame):
    from choreography import _SAFE
    close=smooth(frame,1532.,1541.)
    for obj,tracks in D['clench'].items():
        obj.delta_location=Z
        obj.delta_rotation_euler=Z
        if close:
            basis=obj.rotation_euler.copy()
            for path,i,rule in tracks:
                delta=eval(rule,_SAFE,{'u':2.-close})-eval(rule,_SAFE,{'u':2.})
                if path=='location':obj.delta_location[i]=delta
                elif path=='rotation_euler':basis[i]+=delta
                else:raise RuntimeError(path)
            obj.delta_rotation_euler=(basis.to_quaternion()@obj.rotation_euler.to_quaternion().inverted()).to_euler('XYZ')
def _arm(side,s,t,u,bank,recoil):
    d=D[side]
    alpha,sec=D["echo"]
    act=D["passage"]
    frame=D.get('impact') or 0.
    wrist=rot(*(act.weight*a for a in act.arms[side][5:])) if act else Q()
    twist=0.
    def pass_arm(pitch,spread,yaw,el,opening):
        return _blend((pitch,spread,yaw,el,opening),act.arms[side][:5],act.weight)
    if s>0:
        pitch,spread,yaw,el,open_=track(t,[
            (30.66,0,0,0,0,.17),(31.30,-20,17,-17,51,.58),(32.,-40,25,-15,67,1),
            (32.58,-40,25,-15,67,.97),(32.82,-40,25,-15,67,.48),
            (32.95,-40,25,-15,67,0),(35.10,-20,52,-15,35,0),(35.25,8,47,-16,25,1),
            (35.66,6,33,-8,22,.78),(36.37,6,11,3,14,.28),
            (37.45,8,11,3,23,.1),(38.18,9,9,-3,25,.08),(40.7,11,9,-5,27,.05),
            (41.56,13,11,-8,35,.0),(42.47,23,16,3,28,.21),(43.85,31,15,12,22,.39),
            (45.35,20,13,8,36,.41),(46.72,14,23,8,33,.21),(47.63,20,18,-2,47,.33),
            (49.29,27,7,2,28,.43),(50.84,26,30,6,25,.59),
            (51.72,24,15,1,36,.29),(53.18,21,6,-2,52,.175),(54.63,23,26,4,22,.48),
            (55.82,24,21,8,24,.41),(57.34,16,7,-4,42,.19),(58.48,9,8,-1,23,.32),
            (59.3,8,5,-1,17,.24),(61.52,-2,4,-3,18,.0),
            (62.59,12,11,2,24,.09),(64.27,8,9,2,17,.11),
            (65.83,11,16,9,14,.54),(66.66,12,19,10,18,.36),
            (67.63,12,24,2,21,.13),(68.38,16,28,11,24,.48),
            (69.49,24,39,17,12,.84),(70.3,22,35,19,11,.7),
            (71.87,24,31,18,14,.56),(72.29,22,43,22,13,.85),(73.67,19,34,16,17,.68)])
        pull=smooth(t,30.81,31.51)*(1.-smooth(t,35.53,36.4))
        lead=smooth(t,30.82,31.97)*(1.-smooth(t,35.18,36.21))
        if alpha:pitch,spread,yaw,el,open_=_blend((pitch,spread,yaw,el,open_),_echo_arms(s,sec),alpha)
        pitch-=1.4*bank
        if act:pitch,spread,yaw,el,open_=pass_arm(pitch,spread,yaw,el,open_)
        q=rot(pitch,-spread,yaw)
        if frame>1244.:
            twist=track(frame,((1244,0.),(1273,13.),(1295,24.),(1310,23.),
                 (1321,16.),(1338,0.),(1526,0.),(1541,-8.),(1584,-7.)))[0]
        if pull:
            qr,flex=_reach(t)
            q=q.slerp(qr@ry(3.3),pull)
            el=mix(el,flex,pull)
        cap=rot(.59*pitch,-.43*spread,0)
        if pull:
            uaxis=q@ry(-3.3)@V((10,0,-66))
            bend=degrees(atan2(uaxis.y,-uaxis.z))
            fan=degrees(asin(clip(uaxis.x/uaxis.length,-1,1)))-9.
            cap=cap.slerp(rx(.96*bend)@ry(-.47*fan),pull)
        d['cap'].location.x=75+2.6*smooth(spread,10,29)*(1.-lead)
        stagger=3.4*min(open_,1.-open_)*(.15 if 32.5<t<33 else -.082 if 35.13<t<35.4 else .034)
    else:
        pitch,spread,yaw,el,open_=track(t,[
            (30.,0,0,0,0,.16),(31.88,3,3,0,8,.19),(33.24,2,5,-1.3,9,.16),
            (34.5,2.4,3,-2.,10,.03),(35.12,7.,5.4,1.,13,.16),(36.2,5.15,3.5,1.,10,.15),
            (37.62,6,5.7,3,14,.025),(40.8,4.5,6,1,17,.04),
            (41.64,4.75,7.2,.75,19,0),(42.46,17.,10,1.5,16,.3),(44.41,25,12,-.4,15,.39),
            (45.57,22,15,-3,24,.19),(46.6,24,13,-2,29,.17),(47.53,16,21,-4,17,.3),
            (48.62,14,23,3,16,.54),(50.12,21,14,1,24,.21),
            (51.12,24,7,-1,32,.15),(52.78,23,24,1,18,.45),
            (53.52,18,19,-2,24,.33),(54.47,22,8.5,-3,33,.17),(55.81,19,13,-1,24,.16),
            (56.57,18,18,0,23,.31),(57.74,11,10,3,29,.06),(58.65,6,7,0,19,.24),
            (59.43,3,5,0,12,.14),(61.33,0,3,0,8,0),
            (62.73,4,7,1,14,.16),(63.86,2,5,-2,9,.14),(64.65,5,9,-2,5,.04),
            (65.1,4,14,-3,2,.14),(65.89,6,18,-2,6,.42),(66.58,10,18,0,22,.25),
            (67.25,13,22,-5,49,.08),(67.77,18,17,1,65,.035),
            (68.16,-2,18,9,77,.0),(68.71,-30,14,10,66,.0),
            (69.44,-48,8,2,44,.01),(70.03,-46,8,-2,49,0),(71.83,-43,9,0,45,0),
            (72.15,-32,12,-4,64,.02),(72.53,-43,8,1,47,.01),(73.36,-42,10,0,51,.02)])
        if alpha:pitch,spread,yaw,el,open_=_blend((pitch,spread,yaw,el,open_),_echo_arms(s,sec),alpha)
        if act:pitch,spread,yaw,el,open_=pass_arm(pitch,spread,yaw,el,open_)
        q=rot(pitch,spread,yaw)
        if frame>1498.:
            from coda_act import TWIST
            twist=track(frame,TWIST)[0]
            reach=smooth(frame,1498.,1509.)*(1.-smooth(frame,1536.,1542.))
            if reach:
                raised,bend=_overhead(frame,twist,wrist)
                q=q.slerp(raised,reach)
                el=mix(el,bend,reach)
        d['elbow'].delta_rotation_euler=(rx(-el)@rz(twist)).to_euler('XYZ') if twist else (radians(-el),0.,0.)
        cap=rot(.70*pitch,.40*spread,.16*yaw)
        d['cap'].location.x=-75.-4.25*smooth(spread,11,29)*smooth(u,1.,1.7)
        open_*=1.-.60*smooth(u,1.41,1.9)
        stagger=.03*open_
        f=D['impact']
        if f is None:
            d['clear'].delta_rotation_euler.y=radians(-13*smooth(el,0,13)*(1-smooth(u,1.,1.32)))
        else:
            # The white shells stay swept back until the short right-arm cast.
            # Their clearance hinge returns to its seat on the final roll.
            relief=13*smooth(el,0,13)+smooth(f,1021.,1036.)*(3.6+4.5*smooth(el,24.,52.))
            # A broad lateral arm arc passes the crown. The second WW10 joint
            # fans out with the shoulder while the two panels remain closed.
            lateral=clip(25.+.37*(spread-16)+.15*max(0.,pitch-5.)-.14*max(0.,el-30.),23.,36.)
            relief=mix(relief,lateral,smooth(f,1019.,1037.)*(1.-smooth(f,1504.,1512.)))
            if f>1498.:
                cap=rot((.68-.16*smooth(f,1506.,1517.))*pitch,.4*spread,.14*yaw)
            d['clear'].delta_rotation_euler.y=radians(-relief*(1.-smooth(D['brace'],.22,.82)))
            lock=smooth(f,1536.,1541.9)*smooth(D['brace'],.4,.90)
            if lock:q=q.slerp(_optical_pose(f,q,el),lock)
    if s>0:
        # Outrun the knuckles with the outer armour before the jaw closes.
        _clench(frame)
        clearance=smooth(t,30.89,31.72)*(1.-smooth(t,35.79,36.49))
        for leaf in (D['petals'] if frame<=1532. else ()):
            f=1. if leaf.location.y>0 else -1.
            deg=43 if '中央叶轴' in leaf.name else 46 if '外叶轴' in leaf.name else 39
            leaf.delta_rotation_euler.y=radians(-deg*clearance)
            leaf.delta_rotation_euler.x=radians(f*5.*clearance)
        r['VN'].delta_location=(1.94*clearance,0,-.42*clearance)
    if act:
        d['wrist'].rotation_quaternion=wrist
        if D["impact"] and s<0:
            stagger+=.06*pulse(D["impact"],1494.,2.7,3.2)
        if s>0:cap=cap.slerp(rot(.73*pitch,-.69*spread,.10*yaw),act.weight*smooth(spread,23,41))
        d['cap'].location.x+=s*act.weight*3.3*smooth(spread,12,37)
    else:
        d['wrist'].rotation_quaternion=Q()
    d['upper'].rotation_quaternion=q
    if s>0:d['elbow'].delta_rotation_euler=(rx(-el)@rz(twist)).to_euler('XYZ') if twist else (radians(-el),0.,0.)
    if 970.<frame<1035.:
        from coda_act import shrug,pressure
        d['cap'].location.z=452.+shrug(frame,smooth)*(5.6+.68*pressure(frame))
    else:d['cap'].location.z=452.
    d['cap'].rotation_quaternion=cap
    _flex(side,s,t,open_,stagger)

def _wings(side,s,t,spin,drag,bank,u,drop):
    # Delayed flank feathering. Each foil is gimballed on its existing cardan mount.
    flight=smooth(t,41.4,43.8)
    flap=smooth(t,65.03,65.77)
    flutter=(sin(4.51*t-.7*s)+.33*sin(8.4*t+.6))*flight
    sl=sin(3.2*t-.4*s)*flight
    act=D["passage"]
    foil=(
        -6.5*flight+3.7*bank*s+1.15*sl+1.1*flap-.33*drag,
        s*(3.8*flight+.85*flap+2.05*flutter+1.2*drag)-3.5*bank,
        s*(-7.*flight+2.2*flutter+flap)+2.1*bank)
    if act:foil=_blend(foil,act.wings[side],act.weight)
    r['wing.'+side].rotation_euler=tuple(map(radians,foil))
    end=r['wing.'+side].parent
    angle=radians(act.weight*act.carrier[side]) if act else 0.
    end.parent.delta_rotation_euler.x=angle
    end.delta_rotation_euler.x=-angle if act else 0.
    # Restore the distal link's frame at the hinge centre. This leaves the original
    # hinge lengths exact while a bank and throttle wave travels down the links.
    c=smooth(r.get("curve",{}).get("wing",u),.27,.93)
    alpha,sec=D["echo"]
    if alpha:import remap
    folded=((35,17),(27,44),(24,80),(26,96),(31,101),(35,102),(39,100),(44,100),(54,98))
    open_=((31,21),(29,26),(30,32),(33,38),(37,47),(43,61),(51,80),(64,97),(81,106))
    for j,(a,p,inv,iv) in enumerate(D[side]['tail']):
        base_a=mix(folded[j][0],open_[j][0],c)
        base_p=mix(folded[j][1],open_[j][1],c)
        delay=.072*j
        fly=smooth(t-delay,41.4,43.22)
        wa=sin((t-delay)*3.4-.47*s-2.5)
        wb=sin((t-delay)*2.48+.7*s-1.3)
        loose=smooth(t,57.,60.1)
        steer=spin(t-delay)
        if alpha:
            steer=mix(steer,spin(remap.clock(sec-.083*j)),alpha)
            wa=mix(wa,sin((sec-.10*j)*3.5+s*.71),alpha)
            wb=mix(wb,sin((sec-.081*j)*3.1-.96*s),alpha)
        spread=mix(7.5+1.62*j,16.5+3.65*j,loose)
        az=spread+8.6*(1.-loose)+(5.3+.8*j)*wa*fly+1.2*sin(t*3+j*.8)
        pitch=36+min(1.,j*.30)*39+8.1*wb+(j-2)*.61*wa
        pitch+=loose*(j*1.24-12.4)
        flare=(1.-smooth(t,66.4,67.7))*smooth(t,64.,65.77)
        if D['impact'] and D['impact']>1020.:
            f=D['impact']-1.22*j
            flare=smooth(f,1125.,1155.)*(1.-smooth(f,1163.,1184.))
        pitch+=flare*(15+1.25*j)
        if alpha:
            # Prior banks travel through the nine joints, then dissipate at the tip.
            pitch+=alpha*(6.+6.4*wa-5.*s*steer)
            az+=alpha*(10.2+2.*wb+4.*s*steer)
        az+=flare*19.
        pitch+=3.6*drag+(23.7-5.*j if j<5 else 0.)*(1.-loose)
        # While docked, the lower links skim above the cradle without touching.
        v=drop*.41+1.55*smooth(t,30.8,31.6)*(1.-smooth(t,35.5,36.4))
        da=(-s*(az-base_a)+steer*(8+.9*j))*fly
        dp=(pitch-base_p)*fly+v*(1.-fly)*max(0,1.-.125*j)
        dp+=1.04*sin(t*10.1-j*.73)*smooth(t,37.4,39.)*(1.-smooth(t,41.57,42.6))
        if act:
            sweep,heave=act.tails[side][j]
            da+=act.weight*sweep
            dp+=act.weight*heave
        a.delta_rotation_euler.z=radians(da)
        p.delta_rotation_euler.x=radians(dp)
        if inv:
            inv.delta_rotation_euler.x=radians(-dp)
            iv.delta_rotation_euler.z=radians(-da)
def pose(t):
    from timing import lunge,form
    u=form(t)
    D["echo"]=(0.,0.)
    D["passage"]=None
    D["impact"]=None
    D["travel"]=0.
    D["brace"]=0.
    if 45.5<=t<61.:
        import remap
        D["passage"]=airborne.sample(24.*remap.real(t),track,smooth)
    spin=lambda t:lunge(t)[4]/50 if 45.5<=t<74 else 0.
    bank=spin(t);drag=(spin(t)-spin(t-.45))
    extension=smooth(u,1.67,1.97)
    if t>57.:
        import remap,coda_act
        f=24.*remap.real(t)
        if abs(f-round(f))<1.e-5:f=round(f)
        if f>969:
            D["impact"]=f
            D["passage"],D["travel"]=coda_act.sample(f,track,smooth)
            D["brace"]=r.get("curve",{}).get("brace",smooth(f,1528,1542))
            extension=smooth(D["brace"],.67,.97)
    frame=D['impact'] or 0.
    lift=12.*smooth(frame,1023.,1029.)*(1.-smooth(frame,1039.,1048.))
    right=lift+14.*smooth(frame,1533.,1541.)
    D["return_crown"].delta_rotation_euler.x=radians(-right) if right else 0.
    D["return_left"].delta_rotation_euler.x=radians(-lift) if lift else 0.
    r['emit'].location=(-37.10132-1.76*extension,0.,213.56+26.02*extension)
    drop=_body(t,bank)
    blend=smooth(t,42.23,42.94)
    if 41.5<t<45.50:
        import remap
        frame=remap.real(t)*24
        if frame>=768.50:
            blend=.38+.62*smooth(frame,769.,784.5)
    for side,s in LIMBS:
        _leg(side,s,t,u,drop,blend,bank,drag)
        _arm(side,s,t,u,bank,0)
        _wings(side,s,t,spin,drag,bank,u,drop)
    _cable_pose(t)

def _cable_setup(R):
    import importlib.util
    spec=importlib.util.spec_from_file_location('blue_line',ROOT/'umbilical.py')
    D['cable']=line=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(line)
    me=sys.modules[__name__]
    line.build(me,R)
    _body(35.25,0)
    line.T['letgo']=_body_abs()@_hand_local(35.25)
    _body(0,0)

def _body_abs():
    b=V((0,0,370))
    q=D['waist'].rotation_quaternion
    return mat(b-V((0,0,27)),q)@mat(-b-V((0,0,9)))
def _hand_local(t):
    q,angle=_reach(t)
    e=q@rx(-angle)
    return mat(SH+q@V((10,0,-66))+e@V((17.63,0,-88.94)),e)
def _cable_pose(t):
    D['cable'].pose(sys.modules[__name__],r,t)
