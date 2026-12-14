"""Three-dimensional blocking for the first passage. Units are those of the PG rig.
The virtual camera and vehicle share a moving reference frame, not a transform.
A no-roll catch is followed by a late hip brake and a return to the optical close-up.
"""
from functools import lru_cache
from math import exp
from timing import k,sm,mix
# Expanded tangents at the film cut and at every change of direction. There is
# space outside the exposure range so neither vehicle nor camera start at rest.
TRANSLATION=(
 (816,268,212,-97),(823,138,139,-48),(827,54,96,-16),
 (832,-60,35,34),(840,-370,-64,126),(845,-454,-113,138),
 (849,-383,-145,95),(855,-54,-165,-8),(862,307,-117,-122),
 (867,423,-96,-142),(871,386,-141,-110),(875,228,-257,-48),
 (881,-121,-323,-35),(886,-287,-269,-112),(891,-341,-181,-162),
 (896,-303,-120,-119),(901,-121,-79,17),(907,171,-48,127),
 (912,340,-31,172),(916,366,-47,179),(920,329,-109,145),
 (924,155,-182,59),(931,-220,-231,-40),(936,-357,-218,-7),
 (941,-388,-172,42),(945,-336,-147,49),(950,-86,-143,83),
 (956,166,-124,59),(959,185,-143,26),(965,84,-199,-98),
 (968,16,-191,-116),(974,-57,-103,-20),(979,-32,-27,7),
 (985,6,13,6),(989,7,12,3),(995,-3,0,-1),(1005,0,0,0))
ATTITUDE=(
 (821,36.8,5,-10),(827,33.35,3,-13),(831,34,-10,-23),(835,41,-36,-29),
 (839,36,-44,-23),(844,26,-30,-4),(849,25,13,24),
 (856,43,52,31),(861,42,49,17),(867,33,29,-4),
 (871,25,4,-22),(874,28,-18,-30),(882,45,-57,-36),
 (886,45,-55,-27),(890,41,-48,-10),(895,29,-21,10),
 (902,22,25,34),(907,32,50,33),(911,38,57,23),
 (917,26,30,-8),(921,19,-1,-25),(924,18,-25,-34),
 (929,32,-44,-32),(934,39,-47,-24),(942,33,-32,4),
 (950,26,16,27),(956,32,38,14),(963,39,16,-11),
 (968,26,-16,-8),(970,20,-19,-4),(974,11,-10,3),
 (981,4,4,6),(991,5,2,2),(999,4.9,0,0),(1006,5,0,0))
@lru_cache(32)
def columns(rows):
    return tuple(tuple(zip([p[0] for p in rows],values)) for values in tuple(zip(*rows))[1:])
@lru_cache(16)
def kernel(radius):
    weights=[(j*.55,exp(-.5*(j*.55/radius)**2)) for j in range(-int(radius*6.4),1+int(radius*6.4))]
    total=sum(w for u,w in weights)
    return tuple((u,w/total) for u,w in weights)
@lru_cache(11000)
def track(f,rows,radius):
    # Continuous convolution rounds the shoulder of accelerations between keys.
    return tuple(sum(k(f+j,*col)*weight for j,weight in kernel(radius)) for col in columns(rows))
def close(x):
    x=max(0.,min(1.,x))
    return x**3*(10+x*(-15+6*x))
def travel(f,original):
    if f>=993.:return original
    A=track(f,TRANSLATION,1.2)+track(f,ATTITUDE,.89)
    stock=close((f-977.)/16.)
    return tuple(mix(a,b,stock) for a,b in zip(A,original)) if stock else A
