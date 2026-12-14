"""One stabilised travelling lens. World carriage leads, misses and recovers.
The heading of the optic is kept independent of the 3-D flight path and subject.
Frames are from the final negative, before grade and lens reflections.
"""
from math import sin,cos,radians
from mathutils import Vector,Quaternion
from timing import k,mix,gauss,sm
from evade import track,close
# Flag on the dolly floor: camera looks to these marks, not to a bone.
# x,y,z of the mark. Height in the focus plane, lens mm and orientation.
BOOM=(
 (813, 110, 192, 241, 1785, 48, -17.5, -12.7, -1.6),
 (822, 56, 135, 268, 1440, 47, -16.4, -10.8, -2.4),
 (827, 9, 86, 302, 1250, 46, -14.8, -8.7, -2.6),
 (835, -34, 14, 350, 1079, 45.5, -12.4, -5.6, -1.1),
 (842, -75, -51, 393, 968, 45, -9.7, -1.7, 1.6),
 (847, -96, -94, 411, 914, 44.5, -7.3, 1.0, 3.0),
 (852, -88, -119, 381, 875, 44.3, -3.8, 3.6, 2.6),
 (860, 10, -122, 315, 882, 45.2, 3.9, 6.4, -1.8),
 (868, 120, -117, 254, 751, 44.8, 11.1, 5.7, -3.9),
 (873, 138, -150, 271, 616, 43.1, 14.5, 2.2, -2.6),
 (880, -56, -198, 332, 440, 40.3, 17.8, -5.7, 0.2),
 (884, -206, -191, 304, 413, 39.7, 17.2, -8.5, 2.3),
 (891, -209, -148, 215, 541, 39.9, 13.6, -11.3, 4.1),
 (897, -138, -122, 216, 708, 40.2, 10.2, -11.0, 3.3),
 (905, -35, -72, 363, 816, 41.6, 4.4, -8.1, -0.7),
 (913, 72, -62, 451, 873, 43.7, -1.7, -3.5, -3.4),
 (918, 107, -84, 458, 894, 45.1, -5.3, -1.0, -4.1),
 (923, 106, -110, 425, 906, 46.6, -9.5, 3.2, -2.45),
 (930, 18, -161, 334, 883, 48.2, -14.2, 5.9, 0.51),
 (937, -95, -186, 323, 817, 49.4, -16.8, 5.1, 2.28),
 (943, -127, -174, 346, 763, 50, -16.9, 2.35, 3.0),
 (948, -116, -159, 373, 738, 50, -15.0, -0.3, 2.1),
 (955, -33, -156, 400, 691, 49.5, -9.0, -3.9, -0.65),
 (960, 44, -157, 380, 643, 49.0, -3.3, -5.8, -2.6),
 (966, 82, -165, 302, 555, 49.6, 4.4, -7.8, -2.65),
 (970, 71, -155, 291, 479, 51.0, 8.3, -8.7, -1.6),
 (975, 4, -106, 360, 371, 56.1, 10.9, -8.9, 0.2),
 (980, -33, -58, 431, 253, 66.2, 9.1, -8.4, -0.36),
 (985, -18, -25, 458, 175, 78.6, 4.7, -6.9, -1.81),
 (989, 5, -22, 465, 142, 88, 0.35, -5.3, -2.4),
 (994, 1, -32, 466, 116.5, 95, -3.5, -4.91, -2.2),
 (1000, 0, -37, 465, 98, 96, -3.8, -4.0, -1.9),
 (1005, 0, -37, 465, 92.5, 96, -2.6, -3.2, -1.45),
 (1012, 2, -37, 467, 93.6, 96, -1.5, -1.2, -0.94))
def view(f,R,standard):
    if f>=1002.:return standard
    x,y,z,h,mm,az,alt,roll=track(f,BOOM,1.89)
    # A small damped response as the operator pulls through the close pass.
    # The star field never inherits machine shake or mirror-like left/right snaps.
    p=gauss(f,881.,4.3)-.54*gauss(f,887.5,5.)-.67*gauss(f,963.4,3.66)
    roll+=.41*p
    alt+=.103*p
    az+=.127*p
    v=Vector((sin(radians(az))*cos(radians(alt)),-cos(radians(az))*cos(radians(alt)),sin(radians(alt))))
    length=h*mm/36.
    target=Vector((x,y,z))
    point=target+v*length
    q=(-v).to_track_quat('-Z','Y')@Quaternion((0,0,1),radians(roll))
    # Physical focus carriage combines a face mark and a centre-chest mark.
    # The amount of the deliberate front-focus is released on the long lens.
    head=R['head'].matrix_world@Vector((0,-22,496))
    chest=R['body'].matrix_world@Vector((0,-53,435))
    lead=k(f,(826,.31),(865,.44),(884,.63),(914,.42),(940,.48),(964,.5),(980,.75),(993,.86))
    distance=(point-chest.lerp(head,lead)).dot(v)
    iris=k(f,(825,.0105),(852,.0096),(877,.0085),(889,.0092),
            (918,.0105),(950,.0093),(968,.0125),(981,.025),(996,.036))
    focus=mix(distance,length,.12)
    a=close((f-983)/19.)
    if a:
        p0,q0,l0,r0,i0=standard
        point=point.lerp(p0,a)
        q=q.slerp(q0,a)
        mm=mix(mm,l0,a);focus=mix(focus,r0,a);iris=mix(iris,i0,a)
    return point,q,mm,max(60.,focus),iris
