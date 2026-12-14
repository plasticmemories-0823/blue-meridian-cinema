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
def clock(s):
    # The launch pickup ends exactly at the original exterior cut.
    if s>=827./24.:
        import basemapping
        return basemapping.clock(s)
    return _p(s,True)
@lru_cache(30000)
def real(t):
    # Invert the actual interpolation so hits sync even on the fast phrases.
    a=-1.;b=75.
    for _ in range(35):
        m=.5*(a+b)
        if clock(m)<t:a=m
        else:b=m
    return round((a+b)*.5,8)
# second wave heard during the unbroken release
ECHO=[(51.62,-1,.52,.16,1.11),(52.11,-1,.18,.09,.92),(52.57,1,.89,.27,.68),
      (54.06,1,-.12,-.33,1.),(54.48,1,-.59,-.26,.97),
      (56.49,-1,-.38,.25,1.07),(57.08,-1,-.67,.44,.87),
      (58.91,1,.42,-.23,.88),(59.37,1,.89,-.09,1.02)]
if __name__=='__main__':
    from timing import *
    print('t = animation clock, s = seconds on the final 24 fps timeline.')
    for t in [0.,5.5,9.5,13.5,16.,17.5,18.04,18.78,19.5,19.83,20.4,21.85,22.5,26,30.83,31,32.95,33+14/24,34,34.54,35.25,35.96,36,36.62,37.4,40.75,41.50,42,42.12,42.27,42.42,42.56,43.86,44.17,45.50,59.,60.,61.05,61.35,61.58,62.3,62.75,63.25,63.85,64.7,65.5,66.4,68.25,69.57,70,71.,71.5,71.7,71.8,72,73.45,74]:
        print('t=%06.3f  ->  s=%06.3f   (视频帧 %04d)'%(t,real(t),round(real(t)*24)))
    print('闪避波次，近身 s，近左或右，近身高度，亮度')
    for t,d,h,b,p in SALVO:print('s=%06.3f    '%real(t),('左' if d<0 else '右'),h,p)
    print('第二段爆甲后额外弹幕（已是真实秒），相机在主角前方随长镜头移动，持续至59.4秒')
    for s,d,h,b,p in ECHO:print('s=%06.3f    '%s,('左' if d<0 else '右'),h,p)
