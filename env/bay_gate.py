"""Two weighted sliding shells, a three-stage translating dog and a recessed vestibule."""
from math import pi,cos,sin,radians
import bay_geo as g
from bay_geo import Part
INNER=-1740.
OUTER=-2045.
RX=(-1,0,0)
UP=(0,0,1)
STATES={}
SIDES=((-1,'L'),(1,'R'))

def smooth(a,b,t):
    u=min(1.,max(0.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)

def gate_state(t):
    return (688.*smooth(20.40,30.83,t),
            680.*smooth(21.58,30.55,t),
            126.*smooth(19.83,20.40,t),
            18.*smooth(18.04,18.30,t),
            6.*smooth(18.04,18.30,t)-67.*smooth(18.78,19.16,t)+2.3*(smooth(19.12,19.215,t)-smooth(19.215,19.435,t)))

def pulse_state(t):
    if t<17.49:return .024
    if t>31.35:return .034
    q=(t-17.49)*1.37
    q=q%1
    return .046+.954*smooth(.06,.145,q)*(1-smooth(.40,.78,q))

def pose(t):
    inner,outer,slide,out,drop=gate_state(t)
    pick=smooth(17.94,18.49,t)
    for s,name in SIDES:
        full,leaf,dog,pawl=STATES[name]
        full.location=(-s*inner,0,0)
        leaf.location=(-s*outer,0,0)
        dog.location=(-s*slide,out,drop)
        pawl.location=(-s*(8*pick+90*smooth(18.63,19.67,t)),8*pick,0)
    g.material_value('red',pulse_state(t))
    g.material_value('ready',.025+.975*smooth(29.98,30.83,t))

def cap(f,steel,r,i,j,y,d,t,b=.42,rim=None,n=12):
    a=pi*.5
    pts=[(i+r*cos(-a+j1*pi/n),y+r*sin(-a+j1*pi/n)) for j1 in range(n+1)]
    if j:
        t0=[(i+j*cos(a-j1*pi/n),y+j*sin(a-j1*pi/n)) for j1 in range(n+1)]
        pts.extend(t0)
    f.P(steel,pts,d,t,b,rim)

def central(f,side):
    # Floating latch, tubular outboard rollers, radial locking index.
    f.P('black',[(.24,-69),(73,-69),(107,-41),(149,-41),(167,-21),
                 (167,21),(149,41),(107,41),(73,69),(.24,69)],54,29,1.25,'edge')
    for cx in (37,113):
        f.C('rail',cx,0,16,42,39,n=12)
        f.C('alloy',cx,0,23,41,13,n=12,b=1.1)
    f.B('carbon',111,0,118,81.24,57,19,10,2,'alloy')
    for h in (-1,1):
        f.B('alloy',113,29*h,106,13,61,7,2,.7)
        f.B('black',107,30*h,77,8.1,62,3,1,.43)
        f.B('mark',123,30*h,38,3.1,62.8,1)
        for j in range(6):
            f.B('oxidized',79+j*5.6,30*h,2,5.7,62.9,1.2)
    f.P('armor',[(49,-34),(90,-25),(154,-25),(161,-18),(161,18),(154,25),
                 (90,25),(49,34)],74,17,2,'edge')
    f.B('black',116,0,57,26,74.8,3.0,6,.4)
    f.B('carbon',116,0,52,20,75.2,2.1,5)
    f.B('sodium',116,0,41,3.4,75.62,1.)
    for j in range(5):
        f.B('black',102+j*7,0,1.18,6,76.3,1.5)
    for i in (1,-1):
        f.bolt(151,16*i,74,2.9)
        f.B('shell',164,i*27,11,20,73.5,17.1,2,.76)
        f.C('carbon',164,i*27,3.26,74.9,3,n=10)
        f.C('rail',164,i*27,1.76,75.8,1.2,n=8)
    cap(f,'alloy',70,.52,0,0,69.8,15,2,'edge',16)
    cap(f,'carbon',64,.54,0,0,77.3,10.2,.6,None,20)
    cap(f,'alloy',60,.57,0,0,80.1,5.2,1.1,'edge',22)
    cap(f,'void',54.5,.58,0,0,81,2.2,.3,None,22)
    cap(f,'hull',51.3,.66,0,0,87.7,9.2,1.24,'edge',22)
    cap(f,'black',42.8,.69,0,0,88.8,4.6,.31,None,20)
    cap(f,'armor',37.2,.74,0,0,92,5.5,1.06,'alloy',18)
    cap(f,'rail',28.2,.83,0,0,92.82,2.2,.3,None,16)
    cap(f,'carbon',24.4,.94,0,0,94.62,2.2,.54,'edge',14)
    for j in range(9):
        a=(j-4)*pi/9.6
        x,y=.6+46.8*cos(a),46.8*sin(a)
        f.C('black',x,y,2.48,88.05,.69,n=10)
        f.C('rail',x,y,1.721,88.45,.78,n=6)
    for j in range(17):
        a=(j-8)*pi/17.7
        long=j%4==0
        p0=56.4 if long else 57.5
        f.stripe('ceramic' if long else 'carbon',(p0*cos(a)+.6,p0*sin(a)),
                 (59.4*cos(a)+.6,59.4*sin(a)),.71,80.31,.43)
    for j in range(7):
        a=(j-3)*pi/7.5
        e=f.sub(1.09+62.4*cos(a),62.4*sin(a),0,roll=a)
        e.B('rubber',0,0,4.1,16.,78.5,2.2,1.,.22)
        e.B('red',0,0,1.98,14.11,78.83,1.08)
    for j in range(7):
        a=(j-3)*pi/7.62
        e=f.sub(.7+32.9*cos(a),32.9*sin(a),0,roll=a)
        e.B('black',0,0,2.54,6.7,92.28,.77,.33)
    f.B('alloy',1.7,0,1.8,39.4,95.1,1.8,.52,.19)
    f.B('sodium',3.4,0,1.14,32.4,95,1.97)
    f.P('hazard',[(8.6,-9.9),(19.5,0),(8.6,9.9),(8.6,5.8),(14.5,0),(8.6,-5.8)],96.1,1.8,.24)
    f.C('rail',8.2,0,1.82,95.72,1.2,n=8)
    for j in (-1,1):
        f.B('void',71.3,j*33,8.11,15.98,68.43,18,1.1)
        f.C('rail',71.3,j*33,2.44,69.49,1.67,n=8)
    f.text('STOP' if side<0 else 'CAGE','paint',119,17,74.23,4.2,19,'type')
    f.text('04.18' if side<0 else '02.65','ceramic',118,-17,74.23,3.21,15,'type')

def latch_tracks(f,s):
    a=f.sub(0,416)
    a.P('black',[(.81,-129),(106,-129),(154,-89),(274,-89),(313,-51),(313,52),
                 (272,92),(158,92),(105,126),(.81,126)],24,19,3,'edge')
    a.P('carbon',[(.94,-116),(104,-116),(153,-74),(277,-74),(305,-42),(305,39),
                 (273,75),(149,75),(102,112),(.94,112)],27,4,1.2)
    for i in (-1,1):
        z=73*i
        a.B('alloy',188,z,238,17.2,31.2,9.,2,.9)
        a.B('rail',201,z,202,7.,32.31,2.3,1.5,.36)
        a.B('void',188,z,220,1.1,32.74,.77)
        a.B('armor',73,111*i,97,19,35,11.75,2.5,.91)
        a.warning(77,111*i,61,10,35.6)
        for x in (37,112):
            a.bolt(x,111*i,35)
        a.B('black',10.,84*i,11.,71,29.21,4.8,3,.6)
        a.B('rail',10.,84*i,4.93,70,30.44,3.6,1)
    a.B('black',286,0,49,153.73,38,18,7,2)
    a.B('alloy',286,0,9.1,107,42,6,3,.75)
    for i in range(6):
        a.B('carbon',285,24-10*i,20,3.,43.,4.5)
    # Layered housings outside the sliding anvils. A fixed overrun witness.
    for j in (0,1):
        a.B('hazard',283,-60+119*j,41,12.6,41,4.8,2,.5,'edge')
    for i in range(4):
        a.B('alloy',106+38*i,-21,22,89,26.31,15,3)
    a.text('SYNCHRO   07' if s>0 else 'VENTRAL   07','paint',192,96,15.6,6.1,79,'type')
    for x in (26,57,236):
        a.C('carbon',x,0,10,26.02,8,n=12)
        a.C('alloy',x,0,6.5,29.9,5,n=8,b=.96)
    for z in (148,731):
        m=f.sub(0,z)
        m.B('black',111,0,220,60,23,14,6,2)
        for h in [-1,1]:
            m.B('rail',112,h*18,212,11,27,7,1,.7)
            m.B('void',116,h*18,185,3,27.5,1.2)
            m.bolt(212,h*18,27,3.3)
        m.B('mark',204,0,21,23,26,4.2,2,.4)
        m.text('04' if z<220 else '02','paint',204,0,26.5,11,10,'number')

def pawls(f,s):
    for v in (148,731):
        q=f.sub(0,v)
        q.P('hull',[(.26,-32),(76,-32),(107,-16),(132,-16),(139,-11),(139,11),
                    (132,16),(107,16),(76,32),(.26,32)],46,22,2.4,'edge')
        for cx in (26,72):q.C('rail',cx,0,9,32,24,n=12)
        q.B('shell',27,0,51,56,49,7,3,1.)
        q.B('black',23,0,26,39,50.3,2.1,3,.6)
        q.B('red',23,0,5.,32,50.9,1.1)
        for j in (-1,1):
            q.bolt(45,18*j,49,2.73)
        q.warning(80,0,46,16,47.,'black','tape')
        q.B('rail',121,0,20,20,47,3,4,.7)

def inner_plates(f,s):
    # Lit face opening toward the chamber. Bodies meet off the decorative lip.
    f.B('black',358,443,716,946,-.02,71,0,0)
    f.B('void',6,443,9.8,911,1.7,8)
    f.B('rubber',3.8,443,4,925,4.6,5.4)
    f.B('alloy',18,443,15,903,7,8,2,.8)
    f.B('carbon',18,443,9,807,8.96,3.3)
    for z in (63,256,603,823):
        f.B('black',18,z,8,102,10,3,2,.5)
        f.B('red',18,z,3.4,81,10.85,1.7)
    for j,(low,high) in enumerate(((0,126),(138,321),(334,527),(540,743),(756,907))):
        f.B(('armor','hull','armor','hull','armor')[j],366,(low+high)*.5,678,high-low,10.7,12,7,2.33,'edge')
        for x in (42,101,247,492,585):
            f.C('carbon',x,high-7.,2.31,11.09,.83)
    for v in (132,327,533,750):
        f.B('carbon',366,v,679,13,10.8,13,2)
        f.B('alloy',478,v,296,2.3,12.1,2.3)
        f.B('black',187,v,216,5.33,13.21,5.6,1.4)
    # Inverted keystone armor divided by deeply shadowed sills
    for h in [-1,1]:
        q=f.sub(0,439)
        a=[(129,h*325),(177,h*244),(326,h*111),(474,h*111),(486,h*137),(480,h*323)]
        q.P('blue',a,15.92,7.21,1.1,'edge')
        q.P('black',[(81,h*303),(186,h*180),(288,h*113),(325,h*117),
                      (219,h*220),(145,h*302)],20.62,12.8,1.8,'alloy')
        q.stripe('alloy',(128,278*h),(276,136*h),9.1,22.15,3.1)
        q.stripe('mark',(97,277*h),(211,168*h),7.6,18.,7.44)
        q.P('armor',[(137,h*342),(221,h*222),(371,h*149),(450,h*180),
                    (462,h*340)],20.31,7.9,2.41,'edge')
        q.P('carbon',[(155,h*342),(216,h*288),(400,h*288),(412,h*342)],22.,4.5,1.,'alloy')
        for j in range(15):
            q.B('black',221+12*j,h*313,8,38.,22.66,1.2)
        q.B('mark',380,h*367,251,16.,13.98,4.1)
        q.B('paint',191,h*367,121,4.8,14.1,4.1)
        q.B('carbon',514,h*359,95,99,21,15,8,2)
        q.B('hull',514,h*359,83,87,23.8,6,6,1)
        q.C('alloy',514,h*359,30,29,7.8,n=12,b=2)
        q.C('black',514,h*359,23,30,2,n=12)
        q.C('oxidized',514,h*359,17.9,32,4.3,n=12,b=1)
        q.C('void',514,h*359,8,33.5,2,n=6)
    # Large dry-transfer series mark divided across chassis, not the seam.
    f.P('hull',[(320,288),(371,238),(504,238),(539,276),(539,598),
                (488,652),(379,652),(320,594)],22.8,11.,2.8,'edge')
    f.B('carbon',430,442,193,321,24.1,4.8,16,1)
    f.B('armor',430,442,181,303,25.,2.8,14,.4)
    f.B('hazard',430,582,142,7.1,25.41,.7)
    f.text('0' if s<0 else '7','paint',430,448,25.54,201,123,'number')
    f.text('MOBILE SUIT' if s<0 else 'TRANSFER  07','ceramic',430,317,25.44,10,118,'type')
    for u in (351,509):
        for v in (312,572):
            f.bolt(u,v,25,2.3)
    f.B('black',577,442,74,772,28,20,21,2)
    for u in (556,588):
        f.B('rail',u,445,13,721,33.,12.,1.,1.)
        for j in range(9):f.B('carbon',u,121+j*81,19.,13.,35.,6.4,1.1,.48)
    for v in (204,441,676):
        f.B('carbon',637,v,88,179,44,39,13,2.4,'alloy')
        f.B('black',637,v,62,150,45,3.4,9)
        f.B('strip',637,v,16,132,45.9,1.8,2.4)
        for j in range(5):f.B('black',637,v+26*(j-2),42,7,47,5,1)
    f.text('PRESSURE  SEAL' if s<0 else 'KEEP  CLEAR','paint',141,52,12.,14.,149,'letter')
    f.B('mark',436,35,328,11.,12.2,2.6)
    f.warning(63,635,54,20,11.4)
    f.B('carbon',68,238,53,73,14.2,5.4,7,.78)
    for j in range(3):
        f.B('alloy',68,221+j*17,37.,4,16,2.4)

def outer_plates(f,s):
    f.B('black',360,447,720,916,0.,68)
    # Open channel around built-up armored strike face.
    f.B('carbon',24,442,44,900,14,23,4,1.4)
    for a in (9,37):
        f.B('alloy',a,452,7.,861,16.4,4.7)
    for k in (0,1,2,3):
        z=115+k*220
        f.B('hull',370,z,638,213,10.,21.,10.,2,'alloy')
        f.B('black',193,z,255,178,12.5,5.,16,.9)
        f.B('armor',193,z,232,164,16,5.,12,2.)
        f.B('blue',452,z,183,184,19,14,6,2.)
        for j in range(9):
            f.B('black',453,z+(j-4)*17,145,8.1,20,4.1)
            f.B('hull',453,z+(j-4)*17+3,144.6,3,23,4.1)
        for h in (-1,1):
            f.B('black',193,z+h*61,191,11,17.3,2.1)
            f.B('alloy',193,z+h*61,100,3.5,18.,1.4)
        f.B('carbon',618,z,88,187,23,21,7,1)
        f.B('alloy',618,z,36,164,32,16,2,1)
    for j in range(7):
        z=50+j*132
        f.B('alloy',24,z,44.3,24,23,13.7,4,1)
        f.B('black',25,z,25,15,24,3,3)
    f.B('mark',314,441,544,23.,25.4,19.)
    f.text('PRESSURE  SEAL' if s>0 else 'LOCK  B','paint',163,441,26.1,13,127,'type')
    # Exposed space-facing hull.
    r=f.orient((0,0,-68),(-1,0,0),(0,1,0))
    r.B('shell',-355,443,696,891,19,25,10,2)
    for z in (135,442,743):
        r.B('armor',-359,z,614,267,23,6,5,.8)
        r.B('hull',-353,z,587,41,39,18,7,2)
    r.B('mark',-95,445,33,837,43,35)
    r.text('7' if s<0 else '0','carbon',-324,284,25,159,104,'number')

def leafs():
    STATES.clear()
    for s,name in SIDES:
        p=Part('I · Main slide '+name)
        f=p.frame((0,INNER,0),RX,UP).sub(axis=s)
        inner_plates(f,s);latch_tracks(f,s)
        full=p.finish()
        q=Part('II · Pressure slide '+name)
        outer_plates(q.frame((0,OUTER,0),RX,UP).sub(axis=s),s)
        leaf=q.finish()
        dog=Part('Drop dog '+name,full)
        central(dog.frame((0,INNER,448),RX,UP).sub(axis=s),s)
        spindle=dog.finish()
        pawl=Part('Crosslink '+name,full)
        pawls(pawl.frame((0,INNER,0),RX,UP).sub(axis=s),s)
        guides=pawl.finish()
        STATES[name]=(full,leaf,spindle,guides)



def headway():
    p=Part('Inner lintel')
    f=p.frame((0,-1610,0),RX,UP)
    f.B('black',0,965,1714,167,35,89,0,.99)
    f.B('hull',0,930,1500,79,63,84,21,5,'edge')
    f.B('rail',0,900,1320,9,66,12,1,.8)
    f.B('void',0,934,1193,38,68,24,8)
    f.B('carbon',0,930,369,73,77,21,10,1.1)
    f.text('S – 07','paint',0,934,77.36,39,146,'number')
    for s,name in SIDES:
        q=f.sub(axis=s)
        q.B('black',776,459,242,930,38,43,6,1.)
        q.B('hull',731,450,138,879,55,71,9,2.1,'alloy')
        q.B('rail',659,418,15.6,807,59,38,3,1.6)
        q.B('carbon',711,433,81,793,63,17.8,13,1.2)
        q.B('alloy',681,418,12,737,69,23,2,.9)
        for z in (138,321,506,690):
            q.B('black',720,z,56,164,68,8,6)
            q.B('shell',720,z,39,157,71,7.,4.,1)
            q.B('void',720,z,27,145,74,5.,4)
            q.B('lamp',720,z,12,131,77,6,2)
            for y in (-57,0,57):q.B('carbon',720,z+y,40,7.,80.,6)
            q.B('black',684,z,20,37,76.8,9,3)
            q.B('red',684,z,15.,18.7,77.7,2.53,2)
            q.B('ready',684,z+14.,15.,4,77.8,2)
        q.P('black',[(527,894),(668,752),(759.8,768),(759.8,908),(548,953)],88,125,4,'edge')
        q.P('hull',[(546,897),(677,768),(750,808),(750,939),(597,936)],94,49,5,'alloy')
        q.stripe('alloy',(557,889),(674,771),15,97,12)
        q.stripe('sodium',(574,888),(673,789),4.6,98,6.9)
        q.B('mark',690,866,65,65,98,13,11,1)
        q.text('L' if s<0 else 'R','void',690,866,98.8,38,27,'number')
        q.B('alloy',389,939,366,13,74,11.7,4,1.2)
        q.B('black',389,945,368,14,75,14)
        q.B('strip',393,944,337,7,76,2.66)
        for j in range(10):
            q.B('black',234+j*34,941,5,17.43,78,9.36)
        q.B('mark',374,928,301,5,76,11)
        for j in range(6):
            q.B('tape',211+j*10,911,5,14,71.4,8)
        q.B('carbon',709,78,116,163,83,67,11,3)
        q.warning(709,79,87,30,84.)
        q.P('hull',[(521,-21),(685,-21),(685,144),(656,144),(521,14)],42,112,1.4)
        q.stripe('alloy',(535,4),(659,130),22,51.,14.)
        q.stripe('sodium',(554,9),(653,108),6.72,55.,13.)
    p.finish()

def vestibule():
    p=Part('Elliptical vestibule')
    # Interlocked collars in the chamber between the two pressure leaves.
    f=p.frame((0,-1918,0),RX,UP)
    for s,name in SIDES:
        q=f.sub(axis=s)
        q.B('hull',771,455,221,948,103.7,227,3)
        q.P('carbon',[(523,895),(701,718),(770,890),(769,945),(548,953)],98,205,3)
        q.P('carbon',[(532,-18),(674,-18),(683,132),(660,136),(532,16)],99,219,3)
        w=q.orient((659,0,0),(0,0,1),(0,1,0))
        w.B('carbon',0,440,219,868,5.,16.)
        for j in range(10):
            z=94+j*78
            w.B('black',0,z,158,72,9,10,4,1)
            w.B('hull',0,z,136,69,14.,21.,6,1.6)
            w.B('rail',0,z,84,7,18,6,1,.44)
        w.B('black',-84,431,24,722,23,22,3)
        w.B('strip',-84,434,11.65,684,26.,9.,1.5)
        for j in range(5):
            w.B('black',-84,138+154*j,41.,20.,30,17,2)
        w.B('alloy',81,423,21,735,16,16.6)
        for j in range(4):
            w.B('sodium',81,156+161*j,10,122,17,6)
        for y in (-99,81):
            q.B('alloy',656,437,13.,856,y,9.)
            q.stripe('alloy',(537,892),(655,768),15,y,9.)
    f.B('black',0,963,1628,170,104.,225.)
    f.B('armor',0,903,1261,53,108,219,1.)
    for y in (-86,77):
        f.B('alloy',0,886,1185,32,y,14)
        f.B('void',0,868,923,8,y+.4,11)
        f.B('strip',0,864,749,3.81,y+1.93,14)
    p.finish()

def hull():
    # External plating is fully modelled, including the bridge apron and the
    # outboard skin visible past the returning camera's field of view.
    p=Part('Bow · armored collar')
    f=p.frame((0,-2209,0),RX,UP)
    f.B('hull',0,1222,3350,593,89,169,76,8)
    f.B('hull',0,-182,3368,305,92,176,84,8)
    for s,name in SIDES:
        q=f.sub(axis=s)
        q.B('armor',1179,473,1053,1364,93,168,71,6)
        q.P('hull',[(527,986),(657,764),(794,918),(739,1080)],74,164,3)
        q.stripe('alloy',(583,890),(681,743),26,93.44,174)
        q.P('carbon',[(517,-44),(763,-62),(749,134),(652,138)],96,196,2)
        q.stripe('alloy',(524,2),(652,135),27,104,203)
    exterior=f.orient((0,0,-92),(-1,0,0),(0,1,0))
    r=exterior
    r.B('carbon',0,975,1835,110,32,63,21,3)
    r.B('ceramic',0,967,1260,73,46,43,14,2.6,'alloy')
    r.B('mark',0,949,1134,13,49,9)
    r.B('hull',0,1005,1134,17,49,9)
    for s,name in SIDES:
        q=r.sub(axis=s)
        q.B('carbon',723,464,148,939,37,71,17,3,'rail')
        q.B('black',682,471,49,836,56,132,7,2)
        q.B('alloy',680,466,21,789,69,137,1)
        for j in range(10):
            q.B('black',678,155+j*72,43,31,82,21)
            q.B('sodium',678,155+j*72,14,12,83,4)
        q.B('ceramic',811,473,158,1390,66,88,34,2)
        for v in (334,641,899):
            q.B('hull',1281,v,778,243,63,84,29,5)
            q.B('armor',1290,v,722,184,76,26,17,2)
            for j in range(12):
                q.B('carbon',963+j*54,v,29,146,81,17,4)
            q.B('alloy',1277,v+81,599,10,84,11)
        q.B('ceramic',981,1003,195,447,111,67,23,4)
        q.text('S-07','hull',981,1058,112,57,149,'number')
        q.B('mark',981,913,161,35,115,16)
        for j in range(9):
            q.B('hull',803,61+j*113,112,96,93,39,11,2)
            q.B('alloy',803,61+j*113,83,11,97,9)
        # Beveled runway outrigger & side guide vanes ahead of the pressure seal.
        q.P('hull',[(519,-97),(1001,-97),(1001,66),(698,167),(529,42)],149,247,4)
        q.B('armor',679,9,89,80,160,264,10,3)
        q.B('mark',672,16,53,31,164,7)
        q.B('sodium',672,16,22,9,165,2)
    p.finish()

def architecture():
    leafs()
    headway()
    vestibule()
    hull()
