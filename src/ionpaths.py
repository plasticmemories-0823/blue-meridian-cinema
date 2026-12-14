"""The fifteen light passes live in the vehicle's moving inertial frame.
No Blender or OpenCV dependency: use the same paths for interactive lights and print.
"""
from pathlib import Path
from functools import lru_cache
import json,math
@lru_cache(1)
def marks():
 rows=json.loads(Path(__file__).with_name('ion_marks.json').read_text('utf8'))
 assert len(rows)==15
 return rows
@lru_cache(1)
def opened():
 rows=json.loads(Path(__file__).with_name('expanded_marks.json').read_text('utf8'))
 assert len(rows)==9
 return rows
def lighting(sec):
 candidates=[]
 for r in (opened() if sec>50. else marks()):
  dt=sec-r['s']
  if dt<-.19 or dt>.32:continue
  # The bright pulse lights the armour very close to the instant the leading
  # edge reaches it. A shorter, dimmer ribbon follows along the same axis.
  d=r['direction'];p=r['xyz'];speed=r['speed']
  advance=speed*dt
  along=advance-.34*min(r['length'],max(0.,advance))
  br=math.exp(-.5*((dt-.006)/.066)**2)*r['power']*(r['width']/6.)**.66
  color=(1.,.043,.153) if r['index']%3 else (1.,.069,.272)
  pos=[x+y*along for x,y in zip(p,d)]
  candidates.append((br*1.31,pos,color))
 return sorted(candidates,key=lambda a:-a[0])[:3]
