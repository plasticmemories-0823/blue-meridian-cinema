import math,bpy
from mathutils import Vector, Euler, Matrix
import atelier as A
from timing import lunge,form,reactor
pivot=Vector((0,0,340))
def transform(t):
    x,y,z,rx,ry,rz=lunge(t)
    q=Euler(tuple(math.radians(x) for x in (rx,ry,rz)),'XYZ').to_quaternion()
    return Vector((x,y,z))+pivot-q@pivot,q
def place(R,t):
    o=R['base'];o.rotation_mode='QUATERNION'
    o.location,o.rotation_quaternion=transform(t)
def pose(R,t):
    A.set_control('u',form(t),False)
    A.set_control('light',reactor(t),False)
    place(R,t)
    bpy.context.view_layer.update()
