"""S-07 conveying deck, clamps, service grates and chase lamps."""
from math import pi
import bay_geo as g
from bay_geo import Part
from bay_gate import smooth,SIDES
PROFILE=(-2442,-2259,-2073,-1918,-1753,-1594,-1427,-1259,-1092,-924,-757,-590,-423,-256,-126,84,244,399,555,710,856)
CLAMPS={}
RUNS=13
for i in range(RUNS):
    g.GLOW['run%02d'%i]=((.437,.767,1.),4.12)

def surface():
    p=Part('Bedplate · hold 07')
    f=p.frame()
    f.B('void',0,-782,1526,3338,-32,82)
    # Recesses below the sliding clamps are backed by a tank tread.
    f.B('black',0,-1285,1326,2323,-9.2,32)
    f.B('black',0,476,1326,787,-9.2,32)
    f.B('black',0,-21,286,205,-9.2,32)
    f.B('rubber',0,-27,118,165,-2.3,15,7)
    f.B('hull',0,-26,109,153,-1.1,16,3,.67,'edge')
    f.B('carbon',0,-26,89,132,-.53,3.2,7,.59)
    f.text('07','ceramic',0,-39,-.38,43,55,'number')
    f.B('mark',0,-2,57,3,-.27,.6)
    f.text('CLEAR','paint',0,11,-.27,6.56,31.6,'type')
    for s,name in SIDES:
        q=f.sub(axis=s)
        q.B('void',428,-22,458,215,-9.42,32.)
        q.B('blue',166,-26,62,183,-27.5,12,6)
        for j in range(12):
            q.B('black',174,-97+j*13,54,7,-23,9.1)
        q.B('carbon',107,-24,100,196,-1.01,17,7,1,'alloy')
        q.B('deck',106,-24,84,185,0,9,9,.79,'alloy')
        # Paint is outside the sole contact patch.
        for x in (71,141):
            q.B('black',x,-21,6.8,148,.19,.62,1.1)
            for j in range(12):
                q.B('alloy',x,-87+j*12,5.4,7.9,.39,.51)
        for y in (-110,60):
            q.B('alloy',106,y,60,4.31,.4,.54,1.)
            q.B('mark',106,y,23,3.92,.7,.65,.3)
        q.B('black',170,54,52,43,-.31,17,4)
        q.warning(171,58,44,7,.1)
        q.B('black',171,-104,43,42,-.3,21,4)
        q.warning(171,-111,36,7,.1)
        for x in (64,145):
            for y in (-118,67):q.bolt(x,y,-1.04,2.4)
        for j in range(20):
            a,b=PROFILE[j:j+2]
            v=(a+b)*.5
            # Paired strip plates continue uninterrupted to the ramp end.
            if j!=14:
                q.B('tread' if j in (1,4,5,11,13,15,18) else 'deck',92.2,v,182.4,b-a-2.5,-2.6,13,7,1.3,'hull')
                q.B('black',163,v,9.4,b-a-26,-2.24,1.4,1.)
                for e in (-1,1):
                    q.B('carbon',118,v+e*(b-a-29)*.5,35,6,-2.3,.71,2)
                    q.B('alloy',118,v+e*(b-a-29)*.5,19.,2.6,-2.,.8)
                q.B('mark',21,v,5.6,b-a-12,-2.3,1.)
                if j%2==1:
                    q.stripe('ceramic',(35.5,v+14),(68,v+30),5,-2.32,.67)
                    q.stripe('ceramic',(35.5,v+24),(68,v+40),5,-2.32,.67)
                for x in (11,150):
                    q.C('black',x,a+11,3.1,-2.29,.83)
                    q.C('alloy',x,a+11,1.91,-2.01,.51,6)
            low=-3.1 if j%3 else -2.89
            q.B('deck',399,v,229,b-a-2.8,low,8,11,1.4,'hull')
            q.B('black',400,v,123,b-a-28,low+.51,3.5,7)
            q.B('carbon',400,v,117,b-a-36,low+.81,4.6,6)
            for i in range(9):
                q.B('hull',400,v+(b-a-54)*(i-4)/8,107,6.8,low+1.23,1.4)
            if j in (2,7,11,15,18):
                q.B('mark',489,v,8.5,93,low+.29,.92)
                q.text(str(20-j).zfill(2),'ceramic',489,v,low+.47,17,24,'number')
            q.B('deck',579,v,124,b-a-2,-2.6,13.,7,1.24,'hull')
            q.B('black',577,v,97,b-a-34,-1.97,6,8)
            q.B('tread',577,v,81,b-a-45,-1.65,4,6)
            for i in range(4):
                q.B('carbon',555+14*i,v,4.6,b-a-67.82,-1.35,1.)
            # Delineators along the course. The gait is directed toward -Y.
            q.B('black',310,v,41,115,-1.24,7.83,8,1.)
            q.B('hull',310,v,32,97,-.85,2.1,6)
            if j in range(2,2+RUNS):
                q.B('run%02d'%(14-j),310,v,8,65,-.381,1.94,2)
                for k in (-1,1):
                    q.stripe('paint',(310,v-42),(310+12*k,v-34),3.5,-.221,.95)
            else:
                q.B('sodium',310,v,5.4,33,-.13,1.9)
                q.B('alloy',310,v+28,20,3.1,-.46,1.8)
        for j in range(15):
            y=742-214*j
            q.B('carbon',688,y,83,210.61,-.38,33,7)
            q.B('hull',713,y,20.6,181,.5,3.)
        for j in (3,8,12,16):
            a,b=PROFILE[j:j+2]
            q.warning(404,a+6,112,7,-2.0)
    # The ramp passes through the flush seals. The light edge is below the shoe.
    f.B('black',0,-1284,10,2311,-2.74,18)
    for v in (-2395,-2157,-1972,-1819,-1658,-1546,-1371,-1205,-1058,-873,-707,-544,-348,-227):
        f.B('rail',0,v,7.,79,-2.46,.91)
        f.B('black',0,v,2.,62,-2.12,.74)
    p.finish()

def skids():
    p=Part('Linear carriage · rail pair')
    f=p.frame()
    for s,name in SIDES:
        q=f.sub(axis=s)
        q.B('void',235,-796,97,3283.5,-7.91,26)
        q.B('hull',208,-794,13,3280,.6,17,.9)
        q.B('rail',211,-795,11,3280,2.,7.,1.1,.86)
        q.B('black',239,-795,36,3279.52,-3.8,16)
        q.B('alloy',224,-795,5.,3280,-.91,8,.7,.45)
        q.B('rail',251,-795,6.8,3280,-.61,9,.7,.45)
        q.B('tread',270,-795,22,3280,1.75,12.,4,1.4,'edge')
        q.B('black',270,-796,13,3230,2.15,5.,2.)
        q.B('mark',270,-796,7.6,3199,2.31,2.,1.6)
        q.B('hull',375,-2449,289,9,-23,53)
        for i in range(95):
            y=822-34*i
            q.B('hull' if i%5 else 'alloy',236,y,17.16,19.8,-2.14,6.8,1.9)
            if i%4==1:
                q.B('black',201,y,18.,19.,1.94,9,2)
                q.C('rail',200,y,4.3,2.7,7.,6)
                q.B('carbon',271,y,21.,13.,2.67,4,2)
                q.C('black',271,y,3.5,3.2,3.,8)
            if i%8==0:
                q.B('tape',190,y,5.6,132.,-.46,11.)
                q.B('lampwarm',190,y+63,7.23,12.48,.17,4.62)
        # Toothed guide at the final few metres. Low lights only.
        q.B('shell',337,-2294,41,298,2.21,19,9,1.8)
        q.B('black',337,-2289,24,281,3.02,5,3)
        q.B('lamp',337,-2289,7.5,270,3.43,2.,2.)
        for i in range(10):
            q.B('alloy',337,-2417+i*28.6,27,7.,5.12,4.1,1.)
        # The strip continues up the underside, avoiding a paper-thin cut-off.
        w=q.orient((0,-2449,0),(1,0,0),(0,0,1))
        w.B('armor',370,-66,750,106,9,34,12,2.)
        for j in range(6):
            w.B('carbon',74+j*116,-71,78,56,14,19,5)
            w.B('strip',74+j*116,-71,32,4.21,16,4)
        w.B('mark',354,-25,611,11,13,5)
    p.finish()

def clamps():
    CLAMPS.clear()
    for s,name in SIDES:
        p=Part('Boot stay '+name)
        q=p.frame().sub(axis=s)
        q.B('carbon',167,-28,43,106,6.,24,7,1.7,'alloy')
        q.B('rubber',163,-28,37,104,9.7,10.,7,1.1)
        for j in (-1,1):
            y=-28+j*32
            q.B('hull',159,y,32,35,19.8,13.,5,1.58,'edge')
            q.B('mark',152,y,17.6,33,24.,8.53,3.,.79,'alloy')
            q.B('alloy',177,y,14,21,13.,9.,3.,.46)
            q.C('black',177,y,5.6,14.,3.,8)
            q.C('rail',177,y,3.6,14.6,2,6,.41)
            q.B('black',171,y,16,11,21.12,14.,3)
            q.B('rubber',143,y,8,22,21.,16,1.12)
            q.B('hazard',143,y,5,21.23,22.,9,.49)
            q.B('alloy',151,y,4.77,29,24.52,1.11)
            q.C('black',151,y,2.82,24.85,1.21)
            # Front warning lamps in a protected pocket.
            w=q.orient((0,y-15,0),(1,0,0),(0,0,1))
            w.B('carbon',157,11,20,12.,4.8,8,2,.3)
            w.B('sodium',155,12,10,2.77,5.14,1.8)
            w.B('alloy',169,11,3.,9,4.1,10)
            for i in range(3):w.B('black',145+3*i,19.7,1.87,5.7,2.1,1.1)
        q.B('carbon',162,-28,21,25,13,8,3)
        q.C('alloy',162,-28,8,14.51,6,n=10,b=.41)
        q.C('black',162,-28,6.46,15.02,3,n=10)
        q.C('mark',162,-28,3.22,15.64,2,n=6)
        q.B('sodium',179,-28,3.3,25.3,9.89,8.21,1.)
        CLAMPS[s]=p.finish()

def build():
    surface()
    skids()
    clamps()

def pose(t):
    for s,o in CLAMPS.items():
        o.location=(s*11.6*smooth(35.96,36.32,t),0,-31.4*smooth(36.14,36.62,t))
    for i in range(RUNS):
        at=36.32+.20*i
        kick=40.90+.184*i
        on=.047+.542*smooth(at,at+.27,t)
        pulse=1.4*smooth(kick,kick+.13,t)*(1.-smooth(kick+.13,kick+.49,t))
        g.material_value('run%02d'%i,on+pulse)
