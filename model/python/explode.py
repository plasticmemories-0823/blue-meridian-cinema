"""An optional, non-destructive inspection spread of the main PG assemblies."""
import bpy
import atelier as A
def build(R):
    A.section('00  /  总控 · NT-D','')
    def wrap(o,name,vec,when=(.04,.95)):
        old=o.parent
        axis=A.group('检视  /  '+name,old)
        o.parent=axis
        for i,x in enumerate(vec):
            if not x:continue
            v=x if isinstance(x,str) else str(x)+'*smoothstep('+str(when[0])+','+str(when[1])+',d)'
            A.drive(axis,'location',i,v,{'d':'split'})
        return axis
    # Free the rear mount first. The front assemblies then fan out about the hip datum.
    lroots=[o for o in R['base'].children if '髋至踝' in o.name]
    if len(lroots)!=2:raise ValueError('Need both shank supports for the exploded diagram.')
    for root in lroots:
        s=1 if root.location.x>0 else -1
        wrap(root,'左腿' if s>0 else '右腿',(-291+s*33,-112,0),(.15,.99))
    wrap(R['hips'],'腰部',(-291,-112,110),(.15,.99))
    wrap(R['body'],'胸部',(0,0,72),(.15,.99))
    wrap(R['head'].parent,'头部',(0,0,81),(.15,.99))
    wrap(R['arm.R'],'右臂',(-106,-5,-35),(.15,.99))
    wrap(R['arm.L'],'左臂',(106,-5,-35),(.15,.99))
    wrap(R['pack'],'背架与尾翼',(620,'270*smoothstep(.0,.49,d)',-143),(.15,.99))
    wrap(R['pedestal'],'底座',(-291,-112,0),(.15,.99))
    wrap(R['extra'],'备件',(-321,0,105),(.15,.99))
