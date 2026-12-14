'''Master clock for ORBIT / DAWN. All times are seconds, intervals half open.'''
import math
from math import sin,cos,pi,radians,exp
from bisect import bisect_right
from functools import lru_cache
FPS=24
LENGTH=74
N=FPS*LENGTH
CUTS=[0.,5.5,9.5,13.5,17.5,19.5,22.5,26.,31.,33+14/24,36.,45.5,74.]
def shot(t):return max(0,min(len(CUTS)-2,bisect_right(CUTS,t)-1))
def clamp(x):return max(0.,min(x,1.))
def mix(x,y,s):return x+(y-x)*s
def sat(a,b,x):return clamp((x-a)/(b-a))
def sm(a,b,t):
    s=sat(a,b,t)
    return s*s*(3-2*s)
def progress(a,b,t,soft=.55):
    s=sat(a,b,t)
    return s+soft*(s*s*(3.-2.*s)-s)
def gauss(t,mid,sigma):return exp(-.5*((t-mid)/sigma)**2)
def gate(t,start,in_end,out_start,end):return sm(start,in_end,t)*(1-sm(out_start,end,t))
def turn(t,delay,rate=1):
    dt=max(t-delay,0.)
    return sin(dt*rate*21.5)*exp(-dt*rate*5.)
@lru_cache(maxsize=200)
def _spline(table):
    pts,vals=tuple(zip(*table))
    n=len(vals)
    h=[pts[i+1]-pts[i] for i in range(n-1)]
    d=[(vals[i+1]-vals[i])/h[i] for i in range(n-1)]
    m=[0.]*n
    for i in range(1,n-1):
        if d[i-1]*d[i]<=0:continue
        u,v=2*h[i]+h[i-1],2*h[i-1]+h[i]
        m[i]=(u+v)/(u/d[i-1]+v/d[i])
    return pts,vals,m
def k(t,*table):
    if t<=table[0][0]:return table[0][1]
    if t>=table[-1][0]:return table[-1][1]
    pts,vals,m=_spline(table)
    idx=bisect_right(pts,t)-1
    h=pts[idx+1]-pts[idx];r=(t-pts[idx])/h
    return mix(vals[idx],vals[idx+1],r*r*(3-2*r))+r*(1-r)*h*((1-r)*m[idx]-r*m[idx+1])
def path(t,*table):
    return tuple(k(t,*[(p[0],p[i]) for p in table]) for i in range(1,len(table[0])))
def form(t):
    return k(t,(59.4,0),(60.7,.13),(61.35,.355),(61.75,.445),(62.34,.62),(62.85,.748),(63.3,.87),(64.7,1),(65.6,1.74),(66.4,2))
def reactor(t):
    return k(t,(16,0),(16.15,.45),(17,.06),(30.5,.105),(31.75,.42),(35.1,.52),(36.7,.65),(37.7,1.32),(40.9,1.3),(41.55,2.6),(43,1.1),(56,.76),(59.75,.68),(60.65,1.92),(61,1.25),(61.38,.74),(61.73,1.98),(62.1,1.23),(62.70,2.1),(63.49,2.45),(65.42,2.24),(66.42,1.23),(68.2,1.6),(69.2,1.33),(71.4,1.95),(71.83,.78),(72.04,3),(73.85,1.3))
def awakening(t):
    # Sub-frame impulse, decaying xenon overdrive and a second electrical strike.
    return sm(15.965,16.04,t)*(1+13.*gauss(t,16.077,.064)+1.79*gauss(t,16.205,.113)+.88*gauss(t,16.3,.024)+.32*gauss(t,16.47,.047))
def flares(t):
    return (.75*gauss(t,61.66,.085)+1.12*gauss(t,62.48,.105)
            +.57*gauss(t,63.25,.107)+.44*gauss(t,63.86,.13)+.55*gauss(t,64.67,.126)+.65*gauss(t,65.45,.21))
def kick(t):return gate(t,72.,72.124,72.14,73.26)
def blast(t):return sm(71.996,72.085,t)*(1-sm(73.08,73.6,t))
def charge(t):return sm(69.32,71.8,t)*(1-sm(71.81,71.996,t))
# Screen-near arrival time / horizontal and vertical side of the crossing / approach slope / brightness
SALVO=[
    (47.05,1,-.52,-.264,1.0),(47.42,1,-.1,-.156,.74),(47.71,-1,-.78,.065,.94),
    (49.10,-1,.30,.31,1.15),(49.42,-1,.79,.25,.90),
    (51.00,1,.75,-.48,.88),(51.45,1,.29,-.36,.97),(51.85,-1,.89,-.27,.76),
    (53.20,-1,-.45,.30,.95),(53.60,-1,-.09,.46,1.11),(54.00,1,-.72,.20,.87),
    (55.62,1,.25,-.16,.9),(55.93,1,.74,-.12,1.1),(56.28,-1,-.75,-.21,.9),
    (57.50,1,.87,.065,1.15)
]
def lunge(t):
    # Centre path in the bay followed by coordinates relative to the chase camera.
    if t<36.:return (0.,0.,0.,0.,0.,0.)
    if t<45.5:
        import rail,remap
        return rail.launch_pose(remap.real(t)*24.)
    x,y,z=path(t,(44.4,68,130,67),(45.64,5,50,0),(46.,-27,0,-25),(47.30,-556,-52,190),
        (47.65,-528,-35,174),(48.4,-32,-107,-67),(49.55,485,-105,-158),(49.84,442,-120,-141),
        (50.67,-92,-36,91),(51.5,-450,0,-91),(51.85,-419,-82,-108),(52.64,-57,-120,86),
        (53.90,389,-16,155),(54.18,363,-8,138),(54.93,37,-61,-109),(55.98,-271,-72,3),
        (56.22,-235,-49,18),(56.95,53,4,34),(57.52,119,0,-62),(57.8,92,4,-63),
        (58.65,1,0,1),(59.25,-4,0,0),(60.6,0,0,0),(64.2,0,0,0),(66.7,12,0,12),(69.2,0,0,0))
    pitch,bank,yaw=path(t,(44.5,32,8,-12),(45.5,33,3,-13),(46.38,39,-26,-35),(47.28,30,-14,5),
        (47.93,33,34,28),(48.62,43,44,33),(49.48,33,12,-12),(50.39,29,-40,-34),(50.98,42,-55,-18),
        (51.54,35,-35,3),(52.44,22,35,38),(53.19,35,53,18),(53.92,29,13,-9),
        (54.78,41,-36,-25),(55.72,32,-32,-3),(56.21,26,6,15),(56.98,32,28,20),
        (57.59,28,15,3),(58.47,15,-6,-3),(59.6,4.4,1.,1.2),(60.6,5,0,0),
        (62.44,2.,0,0),(63.62,4,1.,0),(64.97,9.,1.7,2.5),(66.8,12.,-12.,-10.7),(67.6,8.2,-8,-8.),
        (69.58,0,0,0),(72,0,0,0),(72.22,-3,-2.5,1.7),(73.4,2.,0,0))
    if 66.0<t<68.44:
        import remap
        sec=remap.real(t)
        dx,dy,dz,dp,db,dw=path(sec,(49.94,0,0,0,0,0,0),
            (50.60,31,73,-6,4,15,16),
            (51.34,260,130,-29,11,29,19),(52.02,412,44,-88,16,15,-7),
            (52.61,280,-86,-48,7,-16,-29),(53.43,-65,13,133,22,-51,-27),
            (54.30,-371,190,88,13,-22,7),(54.84,-305,158,57,9,18,24),
            (55.62,4,-82,-111,22,44,32),(56.56,413,-11,50,12,38,20),
            (57.1,388,37,93,6,1,-14),(58.,-41,210,-22,15,-54,-30),
            (58.98,-391,92,-112,22,-26,-6),(59.36,-363,39,-96,20,-13,16),
            (60.02,-161,-40,37,4,16,11),(60.83,0,0,0,0,0,0))
        x+=dx; y+=dy; z+=dz; pitch+=dp; bank+=db; yaw+=dw
    drift=gate(t,57.95,59.1,68.45,69.48)
    old=(x+1.1*drift*sin(t*2.4),y+32*kick(t),z+.91*drift*cos(t*2.6)+6.*kick(t),pitch,bank,yaw)

    if 45.5<=t<60.54:
        import evade,remap
        return evade.travel(24.*remap.real(t),old)
    return old
