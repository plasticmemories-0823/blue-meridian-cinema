"""Use the director's current lenses and lighting without loading a duplicate hero."""
import bpy
from mathutils import Vector
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT.parent/'rx0-pg60-blue-studio'/'src'))
import optics,beacon,atelier as A,timing,remap
def setup():
    scene=bpy.context.scene
    A.section('99 / TEST','TEST')
    head=A.group('Temporary lens target',None)
    r={'base':head,'head':head}
    optics.setup(r)
    beacon.world()
    beacon.setup(r)
    return r
def set_pose(r,t):
    r['base'].location=timing.lunge(t)[:3]
    bpy.context.view_layer.update()
    beacon.pose(t,r)
    return optics.apply(t,r)
