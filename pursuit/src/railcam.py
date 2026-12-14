"""Rear launch shot. All distances are in the original scanned model scale."""
import math
from mathutils import Vector,Euler
from timing import progress, path, k, sm, gauss, gate, radians, sin, cos
from rail import launch_pose,distance
def view(t,f,R):
    # The rear dolly swings to profile before the flash. Its physical
    # anchor stays put for the pose cut, so the suit has to supply the angle.
    x,y,z,*_=launch_pose(f)
    s=progress(36.,42.,t,.4)
    px,py,pz,tx,ty,tz,mm,roll,offset=path(f,
        (651,-476.75,528.85,280.66,35.55,-120.8,309.31,29.42,-1.98,-76),
        (673,-442.,517.,302.,29.,-91.,317.,29.4,-1.5,-74),
        (703,-412.,486.,320.,15.,-48.,332.,29.85,-.8,-65),
        (721,-417.,457.,323.,8.,-31.,349.,31.2,-.45,-51),
        (735,-456.,412.,309.,8.,-23.,352.,31.49,-.12,-37),
        (750,-528.,297.,242.,0.,-42.,321.,28.1,.27,-42),
        (761,-599.,209.,203.,1.,-65.,290.,27.3,.6,-52),
        (767,-615.,187.,189.,6.,-72.,286.,27.6,.7,-56),
        (769,-619.,183.,182.,5.,-71.,290.,27.2,.7,-56),
        (776,-625.,174.,188.,0.,-57.,292.,28.05,.80,-52),
        (780,-625.,176.,184.,-2.,-69.,292.,28.23,.88,-51),
        (783,-617.,182.,170.,-12.,-86.,302.,27.88,.63,-45),
        (786,-529.,224.,133.,-16.,-53.,319.,26.17,-.3,-30),
        (789,-369.,250.,126.,-50.,-5.,345.,25.9,-1.86,-4),
        (794,-197.,187.,218.,-59.,0.,349.,32.3,-2.57,-6),
        (797,-181.,125.,327.,-51.,0.,348.,36.5,-1.94,-6),
        (805,-323.,0.,510.,-17.,0.,344.,42.5,1.7,-20),
        (815,-283.,0.,654.,18.,0.,317.,47.5,4.5,-16),
        (828,-150.,0.,815.,51.,0.,292.,49.0,5.6,-12))
    # The moored camera is late off its mark, then runs past the two gate
    # jambs. Beyond them the boom catches up briefly before falling behind.
    m=sm(794.,806.,f)
    if f>779:
        py-=distance(f-5.19)
        lag=k(f,(792.,3460.),(796.,3730.),(802.,2925.),(807.,1760.),(811.,1510.),
                    (816.,1755.),(822.,2462.),(827.,3500.))
        py=py*(1.-m)+(y+lag)*m
        px+=x*sm(794.,804.,f)
        pz+=z*sm(794.,804.,f)-310.*sm(798.,813.,f)-350.*sm(813.,827.,f)
    tz+=23.*gate(f,747.,763.,780.,788.)
    mm*=1.-.034*gate(f,748.,762.,780.,788.)
    point=Vector((px,py,pz))
    # Shape a short, real pan lag; the travel of the robot is continuous.
    lead=.27*sm(779.,785.,f)*(1-sm(786.,791.,f))
    target=Vector((x+tx,y*(1.-lead)+ty,z+tz))
    if f<=651.001:
        point=Vector((-507+155*s,531-11*s,267+70*s))
        target=Vector((41-28*s,-145+124*s,306+17*s))
        mm,roll,offset=29.28+.73*s,-2.7+3.7*s,-76.
    fstop=k(f,(651,.0075),(715,.0105),(760,.0078),(776,.007),(788,.0059),(800,.0076),(827,.0084))
    direction=(target-point).normalized()
    q=direction.to_track_quat('-Z','Y')
    # Delayed damped kick. No roll trick on the 45 degree exposure.
    def hit(start,fall,rate):
        x=max(0,f-start)
        return math.exp(-x*fall)*sin(rate*x)
    j=.066*gate(f,651.,690.,755.,766.)
    rx=1.63*hit(767,.39,1.72)+.99*hit(779,.24,1.13)+.42*hit(793,.49,1.2)+j*sin(1.71*f)
    ry=-.86*hit(767,.44,1.12)+.42*hit(779,.21,2.05)-.38*hit(794,.42,1.75)+j*.6*cos(1.41*f)
    rz=roll+.64*hit(767,.58,1.94)+.61*hit(780,.31,1.35)+.33*hit(794,.41,1.15)
    q=q@Euler((radians(rx),radians(ry),radians(rz)),'XYZ').to_quaternion()
    return point,q,mm,max(62.,(point-target).length+offset),fstop
