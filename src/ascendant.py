"""Expanded flight. The camera sweeps over the climbing bank, carries on through
the wide release and comes back under the shoulder without another cut.
The four original changes of direction and final arm lock stay on their beat.
"""
from math import sin,cos,radians
from evade import close,track
from timing import mix,k
# x,y,z of the inertial sight line. Vertical gate, focal mm, azimuth, elevation, roll.
CURVE=(
 (1201,11,-48,378,865,47.,-15.,-12.,-4.6),
 (1213,15,-34,373,982,48.3,-16.6,-14.,-3.7),
 (1224,18,-20,340,1004,49.,-18.5,-14.6,-3.5),
 (1238,58,37,315,849,50.,-22.2,-12.3,-2.5),
 (1249,122,8,284,747,49.1,-22.6,-6.5,.9),
 (1260,165,-52,331,629,46.8,-16.2,.65,3.9),
 (1273,97,-21,421,514,45.3,-4.7,7.82,5.4),
 (1283,26,43,475,585,45.2,4.6,8.6,4.65),
 (1296,-49,96,465,735,46.1,11.9,4.4,2.4),
 (1308,-119,116,422,801,47.8,15.25,-2.,.35),
 (1318,-133,82,369,820,49.4,18.7,-7.4,-2.85),
 (1333,-75,-9,294,702,52.0,16.2,-11.,-4.2),
 (1345,19,-39,307,737,53.5,6.1,-12.6,-3.7),
 (1357,106,-23,394,835,54.3,-4.2,-11.2,-1.9),
 (1369,126,23,441,938,55.6,-14.4,-8.8,1.6),
 (1383,61,63,410,829,56.2,-22.9,-4.7,3.75),
 (1394,-21,117,353,652,56.7,-24.7,.25,3.1),
 (1408,-129,138,288,524,56.5,-17.1,5.3,-1.1),
 (1418,-181,67,260,588,56.9,-12.7,5.65,-3.8),
 (1425,-212,18,272,664,57.5,-8.85,3.1,-3.15),
 (1434,-203,-24,319,745,58.3,-6.6,-.27,-1.8),
 (1442,-138,-57,366,802,59.9,-8.8,-5.2,.97),
 (1454,-47,-72,388,879,61.5,-20.7,-9.6,4.67),
 (1464,-16,-78,383,890,63.3,-28.1,-8.,5.36),
 (1476,-19,-81,384,800,63.8,-33.3,-7.3,4.71),
 (1485,-20,-84,384,753,64.275,-33.97,-6.1,4.2))
def rail(f):
    return track(f,CURVE,2.72)
def weight(f):
    return close((f-1213.)/20.)*(1.-close((f-1444.)/31.))
def view(f,R,original):
    from mathutils import Vector,Quaternion
    a=weight(f)
    if a<=.000000001:return original
    x,y,z,h,mm,az,alt,roll=rail(f)
    v=Vector((sin(radians(az))*cos(radians(alt)),-cos(radians(az))*cos(radians(alt)),sin(radians(alt))))
    dist=h*mm/36.
    cp=Vector((x,y,z))+dist*v
    q=(-v).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    face=R['head'].matrix_world@Vector((0,-23,496))
    core=R['body'].matrix_world@Vector((0,-55,437))
    eyes=k(f,(1213,.3),(1243,.46),(1278,.73),(1321,.49),(1352,.43),(1388,.38),(1417,.81),(1446,.46))
    fo=.09*dist+.91*(cp-core.lerp(face,eyes)).dot(v)
    iris=k(f,(1213,.0092),(1265,.0104),(1283,.0098),(1311,.0089),(1340,.0102),
              (1370,.0096),(1410,.0117),(1429,.0106),(1476,.0099))
    p0,q0,mm0,fo0,iris0=original
    if a>=.999999999:return cp,q,mm,max(100.,fo),iris
    return p0.lerp(cp,a),q0.slerp(q,a),mix(mm0,mm,a),mix(fo0,fo,a),mix(iris0,iris,a)
