"""Individually calibrated camera rails, baked on a vertical 36 mm gate at 24 fps.
X composition remains independent. Profile heights and look angles are authored
in rail_builder.py. The sampling table is shared by Cycles, blur and the native edit.
"""
from pathlib import Path
from functools import lru_cache
import json,math
@lru_cache(1)
def plot():
    return json.loads(Path(__file__).with_name('shotrail.json').read_text('utf8'))
@lru_cache(1)
def survey():
    return json.loads(Path(__file__).with_name('surface.json').read_text('utf8'))
def surface(f):
    return survey()[str(min(1580,max(969,int(round(f)))))]
def physical(f):
    entries=plot()
    f=max(969.,min(1584.,round(f,5)))
    i=math.floor(f);u=f-i
    r=entries[str(i)]
    if u>1.e-5:
        s=entries[str(i+1)]
        r=[x+(y-x)*u for x,y in zip(r,s)]
    return r[:3],r[3:7],r[7],r[8],r[9]
def view(f,R,base):
    from mathutils import Vector,Quaternion
    if f<=969.0001:return base
    p,q,mm,focus,iris=physical(f)
    return Vector(p),Quaternion(q).normalized(),mm,focus,iris
