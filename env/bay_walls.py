"""Modular ribs, lift shafts, observation galleries and vent banks."""
from math import cos,sin,pi,radians
import bay_geo as g
from bay_geo import Part
from bay_gate import smooth,SIDES
FRAMES=(-1510,-1128,-739,-353,61,448,793)
CARRIERS={}
BOOMS={}

def wall(part,s):
    # u equals the world Y coordinate, v equals Z and projection is inward.
    return part.frame((755*s,0,0),(0,-s,0),(0,0,1)).sub(axis=-s)

def railing(f,x1,x2,v,d,h=26,paint='alloy'):
    n=max(1,round(abs(x2-x1)/57))
    step=(x2-x1)/n
    f.bar(paint,(x1-1.3,v+h,d),(x2+1.3,v+h,d),2.4,2.4)
    f.bar('black',(x1,v+h*.55,d),(x2,v+h*.55,d),1.95,1.95)
    for i in range(n+1):
        x=x1+i*step
        f.B('alloy',x,v+h*.5,2.7,h+.7,d+1.24,2.48)
        f.B('carbon',x,v+1.2,6.1,5.2,d+1.87,3.9)

def gallery(f,x1,x2,v,d=129,act=0):
    """A grated industrial walkway with folded toe-kick plate & tube handrail."""
    u=(x2+x1)*.5;w=x2-x1
    f.B('carbon',u,v-9.8,w,16.,d, max(d-28,9),1.5,.8,'alloy')
    f.B('black',u,v-2.4,w-.54,5.,d+3.,max(d-28,7),1,.44)
    f.B('alloy',u,v-2.6,w-2.,2.,d+3.36,2.4)
    f.B('blue',u,v-13.,w-8.4,7.8,d+.52,3.)
    for side in (-1,1):
        x=u+side*(w*.5-21)
        f.B('mark',x,v-10.,32.,10.,d+2.4,8)
    # Steel hangers supporting the beam from below.
    n=max(1,round(w/99))
    for j in range(n):
        x=x1+w*(j+.5)/n
        f.bar('black',(x,v-12,d-9),(x,v-69,16),9.,8.3)
        f.B('alloy',x,v-16,13.,16.,d-2.,32)
        f.B('carbon',x,v-64,16.,22.,35.,24.)
    if act>0:
        f.B('black',u,v-10,w*.56,7,d+2.2,4)
        f.B('lamp' if act==1 else 'lampwarm',u,v-10,w*.49,4.6,d+2.48,1.61)
    railing(f,x1+3,x2-3,v,d-2,27,'alloy' if act!=2 else 'mark')

def ladder(f,u,v0,v1,d):
    for x in (u-9.6,u+9.6):f.B('alloy',x,(v0+v1)*.5,2.62,v1-v0,d,3.31)
    n=max(1,round((v1-v0)/9.6))
    for j in range(n):
        y=v0+(j+.5)*(v1-v0)/n
        f.B('tread' if j%6 else 'mark',u,y,18.6,1.84,d+.14,2.89)
        if j%7==0:
            f.B('hull',u,y,28,5,d-3.,22)
            f.B('alloy',u,y+1.,35,3,d+8.,5)

def pylon(f,u,dense):
    q=f.sub(u)
    # Web and double-flanged curved knee, repeated at each pressure frame.
    q.B('void',0,494,99,1035,34,64)
    q.P('hull',[(-46,0),(46,0),(45,154),(32,207),(31,697),(57,841),
             (55,991),(-55,991),(-57,841),(-32,698),(-32,204),(-45,151)],96,101,3,'alloy')
    q.B('black',0,404,42,647,100,16,9,2)
    q.B('carbon',0,414,32,615,109,12,6,1.72)
    q.B('rail',0,439,5.4,548,110.8,6.4)
    q.B('black',0,740,49,156,117,53,9,2.)
    for j in (-1,1):
        q.B('alloy',j*30,437,10,599,109,28,4,.73)
        q.B('black',j*30,434,2.8,536,110.14,3.)
        q.bar('armor',(j*32,734,99),(j*32,922,313),21,21)
        q.bar('alloy',(j*32,747,110),(j*32,914,303),10,10)
        q.bar('black',(j*29,690,34),(j*29,937,326),26,22)
    q.bar('hull',(0,718,93),(0,956,346),76.,32)
    q.bar('carbon',(0,725,117),(0,945,348),46.,21)
    q.bar('alloy',(0,731,131),(0,931,338),21.,12.)
    q.bar('strip' if dense else 'carbon',(0,748,152),(0,902,311),6.,9.)
    q.B('armor',0,114,84,228.51,119,91,8,2.7,'alloy')
    q.B('black',0,106,68,136,127,31,9,1.9)
    q.B('hull',0,105,56,123,133,17,5)
    q.B('alloy',0,214,91,29,136,48,4,1)
    q.B('mark',0,199,89,5,133,25)
    q.B('rail',0,102,32,103,137,8,5,1.1)
    q.B('void',0,102,19.63,97,138,4,2,.8)
    q.B('lampwarm' if not dense else 'lamp',0,104,6,81,138.7,2.1,1)
    for j in range(4):
        q.B('black',0,72+j*22,26.,3.6,140,3.)
    for k,v in enumerate((267,462,651)):
        q.B('hull',0,v,57,72,119,45,4,.8)
        q.B('carbon',0,v,38,55,124,21,6,.85)
        q.B('alloy',0,v,20,38,127,9,3,.72)
        q.C('black',0,v,10,128,5.12,n=10)
        q.C('rail',0,v,5.71,129,3.8,n=6,b=1.)
        for j in (-1,1): q.C('black',j*21,v+20,3.2,120,4,8)
    if dense:
        for v in (362,560):
            q.B('black',0,v,30,95,120,19,5,.43)
            q.B('alloy',0,v,19,82.,122,9,3)
            q.B('spot',0,v,10.,78,123,3,2)
            for j in (-1,1):q.B('carbon',0,v+24*j,29.55,7,126,9)
    # Angled bolted attachment between column and beam.
    q.B('carbon',0,708,109,58,135,88,12,1.4)
    q.B('hull',0,710,97,42,139,17,8,1.2)
    q.B('mark',0,710,77,22,140.4,7,1)
    for i in range(8):q.B('black',-30+9*i,710,4,19,141,3)

def lower(f,u,w,n,s):
    q=f.sub(u)
    q.B('carbon',0,124,w,259,13,32,6)
    q.B('black',0,90,w-20,129,17,21,5)
    for i in range(3):
        v=43+i*32
        q.tube('oxidized' if i==1 and n%2 else 'hull',(-w/2-23,v,56),(w/2+23,v,56),11 if i!=2 else 13,10)
    for a in (-1,1):
        x=a*(w/2-31)
        q.B('void',x,81,21,126,78,74,3,1)
        q.B('hull',x,82,15,119,83,24,3,1)
        for v in (47,79,112):
            q.C('black',x,v,5.1,85,5,n=8)
            q.C('rail',x,v,3.1,86,4,n=6)
    # Dedicated tooling bays are separated from the pressure conduits.
    q.B('black',0,187,w-.9,111.21,41,56,4)
    for k in (-1,1):
        r=q.sub(k*w*.24)
        r.B('hull',0,180,w*.46,98,59,39,13,1.5,'alloy')
        if n in (1,4):
            r.B('black',0,182,w*.36,60,64,12,4)
            for j in range(7):r.B('alloy',0,156+8*j,w*.31,3.2,68,12)
        else:
            r.B('carbon',0,179,w*.38,71,62,5,7,.5)
            r.B('armor',0,178,w*.36,64,64,6,4)
            r.B('alloy',w*.14,179,7.2,30,68,12,2)
            r.B('mark',0,204,w*.31,7,65,3)
            r.B('black',-w*.12,161,24,6.1,67,5)
    if n in (1,4) or (n==2 and s<0):
        gallery(q,-w/2+2,w/2-2,248,128,1 if n==4 else 0)
    else:
        q.B('black',0,243,w-10,18,54,17)
        q.B('strip' if n in (0,5) else 'sodium',0,244,w*.32,5.,55,2)

def observation(f,u,w):
    # Two inset floors to give true parallax across the smoked observation box.
    q=f.sub(u,468)
    q.P('black',[(-w*.5,-137),(w*.5,-137),(w*.5,91),(w*.34,145),(-w*.42,145),(-w*.5,108)],52,57,2,'alloy')
    q.B('hull',0,2,w-18,237,72,31,17,2)
    q.B('blue',0,24,w-27,145,91,42,13,2)
    q.B('black',0,12,w-39,119,103,38,8,1)
    q.B('mirror',0,15,w-59,95.63,107,10.69,6)
    z0=-26
    # Consoles, luminous indicators and a false ceiling band recessed behind mullions.
    for i in range(5):
        x=(i-2)*(w-54)/5
        c=(w-70)/5
        q.B('carbon',x,z0+13,c,35,118,23,2)
        q.B('hull',x,z0+22,c-5,23,122,14,3)
        q.B('void',x,z0+25,c-14,15,123,3,1)
        q.B('pilot' if i!=3 else 'sodium',x,z0+25,c-18,9.61,123.91,1.6)
        q.B('black',x-3,z0+25,1.43,13,124.3,3.)
        q.B('black',x,47,c,12,118,14)
        q.B('room',x,43,c-4,6.2,121,6)
        q.B('black',x+5,28,1.91,24,122,4)
        q.B('alloy',x+5,17,14,7,124,4)
    for i in range(6):
        pos=(i-2.5)*(w-54)/5
        q.B('carbon',pos,11,7.8,104,133,48,1.4,.53)
        q.B('hull',pos,10,3.44,99,136.,8)
    q.B('alloy',0,60,w-38,13.4,138,42,3,.9)
    q.B('black',0,57,w-40,4,139,8)
    q.B('alloy',0,-32,w-41,11.,137,36,2,.83)
    q.B('carbon',0,-41,w-36,12.2,141,59,3)
    q.B('hazard',0,-48,w-41,5.,140,24)
    q.B('shell',0,-82,w-65,56,121,58,8.,2.1,'edge')
    q.B('black',0,-82,w-79,33,125,14,6)
    q.text('FLIGHT   CONTROL','paint',-6,-82,125.4,17,min(w-132,182),'letter')
    q.B('ready',w*.364,-82,8.41,14,125.86,3.1)
    q.B('black',0,96,w-49,37,113,39,8)
    for j in range(7):
        q.B('hull',-114+j*38,96,24,31,118,12)
    q.B('mark',0,85,w-48,7.,126,24)
    gallery(q,-w*.5,w*.5,-139,166,2)

def distribution(f,u,w,n):
    # Exposed coolant manifolds, four staggered actuators, separated header and drain.
    q=f.sub(u,444)
    q.B('black',0,0,w-6,378,18,21,14)
    q.B('blue',0,-5,w-32,329.3,24,19,11,1.4)
    for i in range(4):
        x=(i-1.5)*(w-19)*.247
        a=q.sub(x)
        a.tube('alloy' if (i+n)%3 else 'oxidized',(0,-155,60),(0,144,60),21.,12)
        a.tube('hull',(0,-140.57,60),(0,-51,60),24.,12)
        a.tube('armor',(0,47,60),(0,119,60),24.5,12)
        for y in (-138,-49,42,124):
            a.tube('black',(0,y-3.,60),(0,y+4.,60),26.,10)
            a.tube('alloy',(0,y-6.,60),(0,y-3.1,60),27.,10)
        a.B('alloy',0,28,41,23,97,78,5,1.)
        a.C('carbon',0,32,16,100,21,n=12,b=1.7)
        a.C('hazard' if i==n%4 else 'rail',0,32,8.2,102,6,n=8)
    for y in (-152,141):
        q.B('carbon',0,y,w-31,38,99,103,4)
        q.B('alloy',0,y,w-54,11.4,101,14.,1)
        q.B('black',0,y,w-57,4.,102.,3)
    q.B('hull',0,-81,w-16,39,103,81,4,1)
    q.B('blue',0,-81,w-35,25,106,11,3)
    q.text('COOLANT   /   03' if n%2 else 'RETURN  /  01','paint',-35,-81,106.3,9.4,109,'type')
    q.B('sodium',w*.354,-81,41,4.1,107.31,2.6)
    q.B('carbon',0,179,143,16,90,78,5)
    q.B('strip',0,181,122,7.,92,3.)

def shutters(f,u,w,n,s):
    q=f.sub(u,444)
    q.B('black',0,0,w-9,389,25,31,13)
    q.B('hull',0,9,w-25,333,51,52,23,3.4,'alloy')
    q.B('carbon',0,12,w-43,319,54,18,21)
    q.B('armor',0,16,w-59,301,63,26,18,2.3)
    q.B('hull',0,54,w-79,198,67.5,9,12,1.1)
    q.B('mark',0,138,w-86,9,68.3,3)
    if n in (0,1,2):
        if n==0:
            q.text('01','ceramic',-12,56,68.1,108,98,'number')
        else:
            q.text('03','ceramic',-16,56,68.1,99,128,'number')
        q.B('carbon',90,51,17,127,68.32,3,6)
        q.text('S  /  0 7','paint',90,51,69.,7.1,77,'type',pi*.5)
    else:
        q.text('S-07','paint',0,59,68.1,88,151,'number')
        q.B('carbon',0,-14,w-94,32,68.32,3,4)
        q.text('SERVICE   ACCESS','ceramic',0,-14,68.8,10.2,124,'type')
    q.B('alloy',0,-61,w-43,19,82,21,2)
    q.B('black',0,-61,w-63,11,84,4)
    q.B('sodium' if n in (0,4) else 'strip',0,-61,w-128,4.9,85,2)
    for i in range(5):
        q.B('black',0,-125+11*i,w-105,7.,67,12)
    q.B('blue',0,193,w-42,25,53.,29.,2)
    for j in (-1,1):
        q.B('alloy',j*(w*.5-29),26,13,204,69,17)
        q.B('black',j*(w*.5-29),26,5.3,198,70.,13)
        q.C('rail',101*j,-106,12,70,48,n=10,b=1.4)
    if n%2==1:gallery(q,-w*.5,w*.5,-161,117,0)

def lift(f,u,w,s):
    # Roped inspection car. Its carriage follows the guide rails asynchronously.
    q=f.sub(u)
    q.B('void',0,434,w-21,496,17,28,13)
    q.B('carbon',0,421,w-45,459,34,23,11)
    for i in range(10):
        q.B('black',0,253+i*41,w-47,13.,42.,21.,1)
    for a in (-1,1):
        q.B('hull',a*91,424,29,463,58,41,5,1)
        q.B('rail',a*91,427,12,447,67,24,5,1)
        q.B('alloy',a*110,432,7.3,458,49,14)
    ladder(q,121,251,662,64)
    q.B('hull',0,621,192,52,75,54.6,7,1.)
    q.text('INSPECTION','ceramic',0,622,75.42,18.,123,'letter')
    q.B('black',-61,430,5.,391,62,17)
    q.B('black',61,430,5.,391,62,17)
    name='Port' if s<0 else 'Stbd'
    p=Part('Cab · '+name)
    car=q.sub(0,357,0,host=p)
    car.B('carbon',0,0,185,167,112,66,13,1.6)
    car.B('mark',0,2,170,153,126,29,11,2.1,'alloy')
    car.B('black',0,22,144,78,132,26,5,1)
    car.B('mirror',0,22,133,67,135,7,4)
    for v in (-1,1):
        car.B('carbon',v*29,21,9,79,141,14)
        car.B('lampwarm',v*50,46,27,4,136.8,4)
    car.B('alloy',0,-27,162,14.,144,46.36,2,1.)
    car.B('black',0,-52,82,29,133,27,5)
    car.text('L – 2' if s<0 else 'L – 1','paint',0,-52,133.31,13.,53.,'number')
    for j in range(3):
        car.B('carbon',-60,-43-8*j,19,4.26,131,6.)
    for x in (-1,1):
        car.B('hull',x*95,1,22,168,126,63,4,1.)
        car.B('alloy',x*98,1,7.41,151.39,132,19)
        for v in (-1,1):
            car.B('black',x*95,v*67,24,19,136,22,3)
    car.B('lamp',0,72,89,4.42,129.,5.)
    gallery(car,-94,94,-84,179,2)
    CARRIERS[s]=p.finish()

def upper(f,u,w,n,s):
    q=f.sub(u,778)
    q.B('carbon',0,0,w,234,36,55.61,8)
    q.B('hull',0,0,w-34,201,47,37,8,2.)
    q.B('black',0,-3,w-41,177,54,18,13)
    if n%3==2:
        q.B('armor',0,-3,w-52,169,69,23,17,2)
        q.B('blue',0,-2,w-67,161,70.31,4,16)
        q.B('mark',0,-68,w-86,8,71.5,3)
        if n==2:
            # Air exchange grille and two amber pitch indices, visible above the cargo ramp.
            q.B('black',0,11,174,96,73,6,8,.7)
            for j in range(7):
                q.B('hull',0,44-11*j,153,5.5,76.,6.,1.)
            q.B('alloy',0,11,13,87,78,7,3)
            for x in (-94,94):
                q.B('tape',x,11,4.,67,72.,3.)
        else:
            q.text('AUX','ceramic',0,13,71.05,53,119,'letter')
            q.text('S E R V I C E','paint',0,-34,71.1,11,134,'type')
    else:
        for i in range(12):
            q.B('hull',0,-72+13*i,w-74,5.48,69,18.73,1.)
        q.B('alloy',0,14,8,178,77,45,1.)
        for x in (-71,71):q.B('black',x,-3,17,167,75,25,2.)
    q.B('carbon',0,-108,w+39,16,94,91,4)
    if n%3!=0:
        q.B('void',0,-109,201,23,96,8,4)
        q.B('spot' if n%2 else 'strip',0,-109,169,6.35,101,12.7,1.)
        for x in (-64,0,64):
            q.B('carbon',x,-109,10,17,104,11)

def build_sides():
    CARRIERS.clear()
    for s,name in SIDES:
        p=Part('Transfer walls '+name)
        f=wall(p,s)
        f.B('void',-438,484,2622,1076.44,.0,54.)
        for i,u in enumerate(FRAMES):
            pylon(f,u,(i+1)%3!=0)
        for i,(a,b) in enumerate(zip(FRAMES,FRAMES[1:])):
            u=(a+b)*.5;w=b-a-87
            f.B('black',u,460,w+27,959,12.,32.)
            lower(f,u,w,i,s)
            if i==4:
                lift(f,u,w,s)
            elif (s==1 and i==3) or (s==-1 and i==1):
                observation(f,u,w)
            elif (s==1 and i in (1,5)) or (s==-1 and i in (2,5)):
                distribution(f,u,w,i)
            else:shutters(f,u,w,i,s)
            upper(f,u,w,i,s)
            q=f.sub(u)
            for j in range(3):
                r=14 if j==1 else 8
                q.tube(('carbon','armor','oxidized')[j],(-w*.5-35,925+j*24,96),(w*.5+35,925+j*24,96),r,10)
            for x in (-105,105):
                q.B('carbon',x,950,18,93,117,121,4)
                q.B('alloy',x,951,6,69,121,11)
        p.finish()


def capstan(q,x,z,r,d,code=True):
    """Round, bolted spindle integrated into a mechanical arm profile."""
    q.C('carbon',x,z,r,d,r*1.46,n=12,b=r*.105,rim='alloy')
    q.C('hull',x,z,r*.827,d+1.92,6.,n=12,b=.92)
    q.C('rail',x,z,r*.57,d+3.62,6.2,n=12,b=.66)
    q.C('black',x,z,r*.431,d+4.95,3.7,n=12)
    q.C('oxidized' if code else 'alloy',x,z,r*.25,d+6.21,5.1,n=8,b=.51)
    for i in range(6):
        a=i*pi/3+pi/6
        q.C('black',x+r*.68*cos(a),z+r*.68*sin(a),r*.081,d+2.54,1.7,n=6)

def boom(s,name):
    # Three rotary joints. Parentage is deliberately flat so moving mechanical
    # elements can be baked as independent matrices without evaluating handlers.
    base=(s*587,68,499 if s<0 else 509)
    p=Part('Service arm · headstock '+name)
    anchor=wall(p,s).sub(68,base[2])
    anchor.B('black',0,0,143,159,149,114,14,3,'edge')
    anchor.B('alloy',0,0,103,103,157,37.38,11,1.)
    anchor.B('hull',0,0,54,64,173,59,8,1)
    for y in (-42,42):
        anchor.B('carbon',y,0,34,96,184,102,9,3)
        anchor.B('rail',y,0,18,46,192,48,5,1.4)
    anchor.B('hazard',0,-68,80,9,151,26)
    p.finish()
    def face(part,y):
        return g.Face(part,(0,y,0),(-s,0,0),(0,0,1),(0,-1,0))
    def link(length,secondary):
        k=' II ' if secondary else ' I '
        p=Part('Service arm ·'+k+name)
        q=face(p,0)
        v=13 if secondary else 18.2
        # Double rails surrounding a hydraulic spine.
        q.P('carbon',[(-4,-v),(length*.73,-v),(length,-v*.6),
            (length,v*.6),(length*.73,v),(-4,v)],21,42,2.3,'edge')
        for sign in (-1,1):
            j=q if sign>0 else q.orient((0,0,0),(-1,0,0),(0,1,0)).sub(axis=-1)
            j.P('hull',[(8,-v*.96),(length*.6,-v),(length-10,-v*.69),(length-10,v*.69),
                (length*.68,v),(6,v)],24,6,1.44,'edge')
            j.B('black',length*.48,0,length*.63,v*1.16,25,5.4,4,.37)
            j.B('mark' if not secondary else 'alloy',length*.48,0,length*.54,v*.65,26,3,1.)
            j.B('black',length*.48,0,length*.43,v*.27,26.32,1.3)
            for y in (-1,1):
                j.B('rail',length*.49,y*(v*.83),length*.47,2.,26.18,4.)
            capstan(j,0,0,v*1.56,31.,not secondary)
            capstan(j,length,0,v*1.013,28.,not secondary)
            if not secondary:j.text('07 / M','paint',77,0,26.61,3.6,26,'type')
        q.tube('rail',(6,v+5.9,0),(length-1,v*.82+6,0),4.6,8)
        q.tube('carbon',(13,v+5.8,0),(length*.57,v+4,0),7.2,8)
        for x in (11,length*.45,length-11):q.B('hull',x,v-1.,8,17,8,16,2,.46)
        return p.finish()
    upper=link(166,False)
    lower=link(103,True)
    p=Part('Service arm · grapple '+name)
    q=face(p,0)
    capstan(q,0,0,16,23)
    q.B('hull',24,-2,37,36,14,28,5,1.1,'alloy')
    q.B('black',30,-2,14,35,17,33,3)
    q.B('mark',16,-3,18,36,16,5,3,.54)
    q.B('lampwarm',15,-3,9,4.3,16.62,1.3)
    for y in (-1,1):
        q.P('alloy',[(27,y*7),(50,y*12),(56,y*6),(70,y*7),(59,y*19),
                     (39,y*21),(25,y*15)],10,20,.91,'rail')
        q.B('rubber',65,y*7,12,4.8,12,23,1.)
        q.C('black',31,y*14,4.,17.5,11.2,n=8)
    BOOMS[s]=(base,upper,lower,p.finish())

def pose(t):
    for s,o in CARRIERS.items():
        top=smooth(3.1,15.72,t) if s<0 else smooth(16.48,28.63,t)
        o.location.z=(151. if s<0 else 124.)*top
    for s,(base,upper,lower,end) in BOOMS.items():
        delay=.63 if s>0 else 0.
        a=smooth(16.44+delay,20.43+delay,t)
        b=smooth(16.74+delay,19.76+delay,t)
        u=radians((27 if s>0 else 21)+54*a)
        v=radians((-52 if s>0 else -49)-47*b)
        theta=radians((-11 if s>0 else -5)+47*b)
        x,y,z=base
        ex=x-s*166*cos(u);ez=z+166*sin(u)
        tx=ex-s*103*cos(v);tz=ez+103*sin(v)
        upper.location=base;upper.rotation_euler=(0,s*u,0)
        lower.location=(ex,y,ez);lower.rotation_euler=(0,s*v,0)
        end.location=(tx,y,tz);end.rotation_euler=(0,s*theta,0)

def rear():
    p=Part('Aft bulkhead · umbilical exchange')
    f=p.frame((0,865,0),(1,0,0),(0,0,1))
    f.B('black',0,488,1624,1068,0.,63)
    # Central negative space keeps cold-start silhouette readable.
    f.B('carbon',0,443,427,773,22,38,48,5,'hull')
    f.B('black',0,451,379,737,26.5,37,30,2)
    f.B('hull',0,190,341,245,34.3,24,31,1.9,'alloy')
    f.B('void',0,192,284,184,39,23,19)
    for j in range(13):
        f.B('carbon',0,112+j*12,252,5.7,48,33)
    f.B('blue',0,431,314,198,34,21,21)
    f.B('black',0,427,279,161,35.1,14,19)
    f.B('carbon',0,428,253,149,39,24,16)
    for x in (-61,61):
        f.B('black',x,412,110,106,46,11,15,1.2)
        f.B('alloy',x,412,7.32,81,51.,17.,1.)
    f.B('hull',0,655,329,223,36,22,32,2.45)
    f.B('carbon',0,658,274,169,38.7,16,18)
    for j in range(9):
        f.B('black',0,588+j*17,237,10,45,16)
    for s,name in SIDES:
        q=f.sub(axis=s)
        # Keep the two external cable sockets completely unobstructed at r<60.
        q.B('hull',397,472,331,583,19.7,29,18,2.6)
        for x,v in ((335,350),(478,620)):
            q.B('armor',x,v,165,166,25.,26.,18,2,'alloy')
            for sign in (-1,1):
                q.B('black',x+sign*72,v,10,112,29,19,2,.51)
                q.B('pilot',x+sign*72,v,3.5,79,30,3)
                for h in (1,-1):
                    q.bolt(x+sign*60,v+sign*h*66,25.,4.6)
            q.B('mark',x,v+71,84,7.8,26.,4.)
        q.B('black',217,482,24,614,34,47,7)
        q.B('alloy',216,461,7,503,39,8)
        for z in (238,414,597):
            q.B('carbon',210,z,34,110,53,38,2)
            q.B('strip',210,z,8.,67,54,3)
        q.B('carbon',523,372,62,272,31,31,4.)
        for z in (264,427):
            q.B('hull',492,z,43,65,46,21,6,1.4)
            q.B('void',490,z,29,54,51,11)
            q.B('lampwarm',490,z,7,34,53,11)
        q.B('black',318,618,114,232,31,21,3,1.1)
        q.B('blue',316,622,102,198,33,13,11)
        q.text('P–04' if s<0 else 'P–03','ceramic',316,641,33.32,32,70,'number')
        q.B('mark',316,600,71,7.,34.,2.)
        q.warning(318,544,73,13,34.)
        q.B('carbon',371,479,221,36,34,19,4)
        q.B('alloy',371,479,180,6.5,36,9)
        q.B('mark',368,468,177,3.,37.,6.)
        q.B('black',587,534,47,921,66,83,14)
        q.B('alloy',587,532,17,887,73,25,6,1.3)
        for k in range(6):
            z=126+k*129
            q.B('hull',587,z,72,54,82,51,8,2)
            q.B('black',587,z,36,39,85,13,4)
            q.B('strip',587,z,11,24,87,9)
        for c in (636,684):
            q.tube('oxidized' if c==684 else 'hull',(c,82,33),(c,840,33),18.1,12)
            for j in range(6):
                z=142+j*105
                q.tube('alloy',(c,z,33),(c,z+13,33),22.,10)
        q.B('hull',396,112,324,186,54,173,20,2.)
        q.B('black',403,107,266,121,56,18,9)
        for j in range(8):
            q.B('alloy',406,66+12*j,225,5,63,18)
        q.B('black',349,193,192,26,76,52,4)
        q.B('sodium',330,193,129,6.,77,8)
        q.B('carbon',428,865,467,173,81,137,28,1.11)
        q.B('armor',416,853,372,113,99,62,24,3,'edge')
        q.B('black',416,853,355,96,102,17,21,1)
        for j in range(15):q.B('hull',263+22*j,854,13.8,78,111,24)
        q.B('black',391,791,308,24.69,94,63,3)
        q.B('spot',392,791,209,6.2,96.,3.5)
    f.B('black',0,906,397,153,83,162,23)
    f.B('hull',0,894,384,108,98,21,4,1.5)
    f.B('blue',0,891,347,76,101,17,3,1.)
    f.text('SERVICE   BAY','ceramic',0,897,101.8,32,232,'letter')
    f.B('sodium',0,867,179,3.8,102,2)
    p.finish()

def ceiling():
    p=Part('Overhead · service trunk')
    f=p.frame((0,0,990),(-1,0,0),(0,1,0))
    f.B('carbon',0,-436,1593,2619,0.,68.)
    f.B('black',0,-338,377,2383,11,25)
    for i,(y0,y1) in enumerate(zip(FRAMES,FRAMES[1:])):
        v=.5*(y0+y1);h=y1-y0-57
        f.B('blue',0,v,271,h,22,18,21,1.6)
        f.B('black',0,v,208,h-41,26,12,14)
        for j in range(9):
            f.B('hull',0,v+(j-4)*(h-71)/8,192,11,33,24,1.)
        for s,name in SIDES:
            q=f.sub(axis=s)
            q.B('hull',444,v,482,h+26,21,56,12,1.7)
            q.B('black',459,v,324,h-19,26,11,13)
            q.B('armor',461,v,296,h-45,37,21,13,2.)
            for x in (376,477):
                q.B('carbon',x,v,69,h-83,49,16,12)
                q.B('black',x,v,45,h-89,55,28,7)
                if i in (0,2,4):q.B('lamp',x,v,19,h-117,57,8,4)
                else:q.B('hull',x,v,24,h-117,57,8,4)
                for j in range(4):
                    q.B('carbon',x,v+(j-1.5)*.176*h,51,9,59,6.)
    for y in FRAMES:
        if y==448:
            extent=[(-388,293),(250,745)]
            for x,span in extent:
                f.B('hull',x,y,span,54,49,53,8,2.)
                f.B('alloy',x,y,span-8,39,57,24,4,.8)
                f.B('black',x,y,span-11,22,59,8,2)
        else:
            f.B('hull',0,y,1272,54,49,53,8,2.)
            f.B('alloy',0,y,841,39,57,24,4,.8)
            f.B('black',0,y,820,22,59,8,2)
        f.B('strip',0,y,218,5.2,61,4.)
    for s,name in SIDES:
        q=f.sub(axis=s)
        for j,x in enumerate((266,297,329)):
            q.tube(('black','oxidized','armor')[j],(x,-1510,59),(x,803,59),12 if j!=0 else 15,10)
        q.B('alloy',341,-380,10.,2322,87,47)
        for y in FRAMES:
            q.B('carbon',297,y,110,52,86,61,6)
            q.B('alloy',297,y,101,17,91,14,2)
        q.B('black',586,-331,27,2277,119,98)
        q.B('alloy',580,-333,9,2217,131,33)
    # Raised support at the primary umbilical anchor (190,440,964).
    f.B('black',-190,440,125,117,9,20,12,1)
    for c in (-1,1):
        f.B('alloy',-190,440+54*c,92,11,25,28,3,1.)
        f.B('hazard',-190,440+54*c,46,4,26,2.)
    p.finish()

def assembly():
    build_sides()
    rear()
    ceiling()
    BOOMS.clear()
    for s,name in SIDES:boom(s,name)
