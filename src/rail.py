"""Geometry for the revised launch only. f is the zero-based 24 fps exposure.
There is exactly one stepped pose, on the pitch channel, inside the flare.
Translation is an integral of a continuous speed curve. No edit to B.
"""
from math import sin,cos,exp,pi
def smooth(a,b,x):
    x=max(0.,min(1.,(x-a)/(b-a)))
    return x*x*(3-2*x)
def distance(f):
    u=max(0.,float(f)-779.)
    if u<=10:return 5.7*u*u+1.17*u*u*u
    v=u-10.
    return 1740+465*v+434*(v-4.34*(1.-exp(-v/4.34)))
def launch_pose(f):
    # Separate the rotational impact from the impulse down the rails.
    # The suit's 340-unit central pin cannot move from its mark through f779.
    if f<768.5:return (0.,0.,0.,0.,0.,0.)
    u=max(0.,f-779.)
    d=distance(f)
    slope=smooth(784,797,f)
    coast=smooth(803,827,f)
    pitch=45.0-11.65*coast
    bank=-1.7*smooth(780,786,f)+7.5*smooth(787,800,f)-2.8*coast
    yaw=-2.1*smooth(780,787,f)-4.2*smooth(793,806,f)-6.7*coast
    level=smooth(778.999,789.,f)
    z=56.*level+.052*(d-1740.)*slope
    x=-9.*level-.009*(d-1740.)*slope
    return (x,-d,z,pitch,bank,yaw)
def pressure(f):
    if f<=764:return 0.
    from math import exp
    return exp(-((f-767.6)/1.08)**2)+.32*exp(-((f-768.2)/2.6)**2)
