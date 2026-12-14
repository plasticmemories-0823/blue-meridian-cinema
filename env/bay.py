"""S-07 / Horizontal mobile-suit transfer lock. All coordinates in PG scene units.

Unkeyed animation is a deterministic function of seconds. This module never
mutates the supplied model, camera, lights, world, timeline, or render settings.
"""
from pathlib import Path
from math import radians
import sys
_here=str(Path(__file__).resolve().parent)
if _here not in sys.path:sys.path.insert(0,_here)
import bay_geo as g
import bay_gate as gate
import bay_floor as floor
import bay_walls as walls
COLLECTION=None
STATS={}
def practicals():
    # Recessed return from the work lamps. The character retains its own lights.
    g.wash('Lintel return',(-42,-1342,808),(10,-1716,315),715,119,1.04e6,(.59,.755,.96),radians(107),True)
    g.wash('Sill reflection',(193,-1468,63),(8,-1672,401),491,76,440000,(.37,.68,1.),radians(111),True)
    g.wash('Port service spill',(-616,-1446,398),(-174,-1685,471),345,52,360000,(1.,.48,.207),radians(86),True)
    g.wash('Chamber return',(65,581,763),(-9,854,376),610,108,847000,(.339,.592,1.),radians(117),True)
    g.wash('Observation',(431,-172,704),(716,-159,321),412,106,617000,(.89,.606,.398),radians(115),True)
    g.wash('Port recess',(-424,-641,711),(-694,-601,339),624,118,546000,(.296,.524,.993),radians(122),True)
    g.wash('Guide wash',(-104,-908,813),(18,-863,83),872,121,770000,(.482,.729,1.),radians(119),True)
def build(R):
    global COLLECTION,STATS
    COLLECTION=g.start('10  /  S-07  ·  放行舱')
    gate.architecture()
    floor.build()
    walls.assembly()
    practicals()
    STATS=g.finish()
    pose(0.)
    return COLLECTION
def pose(t):
    # The outer seal creeps through its first few degrees, then travels freely.
    # Keep its visual stroke legible in the profile shot after the close lens.
    if 22.5<t<30.83:
        from timing import k
        u=k(t,(22.5,22.5),(24.55,23.23),(26.,23.76),(26.63,24.47),(28.7,28.22),(30.83,30.83))
    else:u=t
    gate.pose(u)
    floor.pose(t)
    walls.pose(t)
