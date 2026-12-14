"""Editorial curve. Local time of the choreographed action is mapped to the recording.
Use for geometry, never for the music, audio or real-time emission noise."""
import bisect
from functools import lru_cache
from math import *
# (choreography, real film seconds)
MAP=[
    (0,0),(5.5,3.75),(9.5,6.5),(13.5,9.),(16.,253/24),(17.5,12),
    (19.5,13.75),(22.5,15.875),(26,18.375),(31,21.875),(33+14/24,23+21/24),
    (34.54,24+15/24),(36,25+18/24),(37.4,27+3/24),(39.9,730/24),(40.75,749/24),(41.2,760/24),
    (41.5,767/24),(41.58,768/24),(41.65,769/24),(42.,779/24),
    (42.12,780/24),(42.27,782/24),(42.42,784/24),(42.56,785/24),
    (43.86,789/24),(44.17,795/24),
    (45.5,34+11/24),(47.05,35+3/24),(49.1,36+2/24),(51,37+1/24),
    (53.6,38+4/24),(55.62,39+3/24),(57.50,40+7/24),
    (58.9,40+20/24),(59.95,41.5),(61.35,42+10/24),(61.58,42+13/24),
    (62.34,43+12/24),(62.85,44+6/24),(63.32,45+5/24),
    (63.89,46+6/24),(64.68,47+13/24),(65.55,49+1/24),
    (66.40,50+13/24),(66.74,52+10/24),(67.23,55+12/24),(67.85,59+4/24),
    (68.25,60+20/24),(68.83,62.67),(69.57,64.9),(70.,66.25),
    (71.,69.44),(71.5,71.125),(71.8,71.80),(72.,72.),(74,74)]
@lru_cache(2)
def _setup(inv=False):
    u,v=zip(*MAP)
    if inv:u,v=v,u
    h=[b-a for a,b in zip(u,u[1:])]
    d=[(b-a)/dx for a,b,dx in zip(v,v[1:],h)]
    m=[d[0]]
    for i in range(1,len(u)-1):
        a=2*h[i]+h[i-1];b=2*h[i-1]+h[i]
        m.append((a+b)/(a/d[i-1]+b/d[i]))
    m.append(d[-1])
    return u,v,m
def _p(t,inv):
    u,v,m=_setup(inv)
    i=max(0,min(len(u)-2,bisect.bisect_right(u,t)-1))
    dx=u[i+1]-u[i];r=(t-u[i])/dx
    return v[i]+(v[i+1]-v[i])*r*r*(3-2*r)+r*(1-r)*dx*((1-r)*m[i]-r*m[i+1])
# The clock only controls the assembly and light rigs. Screen time stays linear.
CUES=((1004,60.44838917827956),(1011,60.881427),(1018,61.3500),(1021,61.58),(1027,61.927),
      (1034,62.147),(1038,62.344),(1043,62.56),(1049,62.80),(1060,63.13),(1072,63.52),
      (1085,63.91),(1094,64.28),(1101,64.49),(1109,64.78),(1116,65.03),(1125,65.26),
      (1136,65.58),(1144,65.92),(1155,66.40),(1201,66.74),(1264,67.23),(1336,67.85),
      (1408,68.25),(1443,68.83),(1498,69.57),(1518,70.01),(1530,70.48),(1542,71.012),
      (1555,71.83),(1558,72.),(1565,72.49),(1576,73.57),(1584,74.))
def clock(s):
    if s<827./24.:return _p(s,True)
    f=s*24.
    if f<=1004.:
        import basemapping
        return basemapping.clock(s)
    if f>=1584:return 74.+(f-1584.)/24.
    from timing import k
    return k(f,*CUES)
@lru_cache(30000)
def real(t):
    # Invert the actual interpolation so hits sync even on the fast phrases.
    a=-1.;b=75.
    for _ in range(35):
        m=.5*(a+b)
        if clock(m)<t:a=m
        else:b=m
    return round((a+b)*.5,8)
ECHO=[]
