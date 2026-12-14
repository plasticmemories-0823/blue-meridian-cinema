"""PG Perfectibility ・ torso, cockpit and waist.

Control surfaces use the plate coordinates of the manufacturer's marking guide.
The chest is modelled open in the Destroy configuration and the covers physically
return over the same blue inserts. Part references follow the build diagrams for
the surrounding units. Tiny fasteners and the interior detail are illustrative.
"""
from math import cos, sin, pi, radians, degrees, atan2, acos
from mathutils import Vector, Matrix
import atelier as A
import bpy

O=(0,0,0)
X=(1,0,0)
Y=(0,1,0)
Z=(0,0,1)
S='steel'
K='black'
W='white'
I='ice'
P='pearl'
M='metal'
G='psy'
B='deep'
L='glow'
V=Vector


def _mirror(poly):
    return [(-x,y,z) for x,y,z in reversed(poly)] + list(poly)


def _hx(s):
    return 'L' if s>0 else 'R'


def _clip(poly, fn, thresh, keep_above=True):
    """Convex half-plane clipping for the scored optics and louvres."""
    out=[]
    for (x,z),(u,w) in zip(poly,poly[1:]+poly[:1]):
        a,b = fn(x,z)-thresh, fn(u,w)-thresh
        if (a>=0) == keep_above:
            out.append((x,z))
        if a*b < 0:
            out.append((x+a*(u-x)/(a-b), z+a*(w-z)/(a-b)))
    return out


def _facet(poly,fn,lo,hi):
    return _clip(_clip(poly,fn,lo),fn,hi,False)


def _axis(u,v):
    x=V(u).normalized()
    z=x.cross(V(v)).normalized()
    y=z.cross(x)
    return tuple(degrees(a) for a in Matrix((x,y,z)).transposed().to_euler())


class Frame:
    """A mirrored assembly drafted in nominal absolute plate coordinates.

    Moving parts keep their own pivot and local origin. Mirroring at construction
    time avoids a negative object scale on actual metalwork and on text.
    """
    def __init__(self,p,s=1,org=O):
        self.p=p
        self.s=s
        self.org=V(org)

    def vec(self,a):
        return V((a[0]*self.s,a[1],a[2]))

    def loc(self,a):
        return self.vec(V(a)-self.org)

    def rot(self,a):
        return (a[0],a[1]*self.s,a[2]*self.s)

    def sub(self,name,pivot=O,**motion):
        g=A.group(name,self.p,self.loc(pivot))
        if motion:
            A.motion(g,**{key:(self.rot(val) if key in ('turn','spin','arc') else
                              self.vec(val) if key in ('closed','via','extra') else val)
                          for key,val in motion.items()})
        return Frame(g,self.s,pivot)

    def box(self,name,p,sz,m=W,b=.32,rot=O,cut=0):
        return A.box(name,self.p,self.loc(p),sz,m,b,self.rot(rot),cut)

    def rod(self,name,a,b,w,d=None,m=S,bv=.2,up=Y):
        return A.rod(name,self.p,self.loc(a),self.loc(b),w,d,m,bv,self.vec(up))

    def cyl(self,name,a,b,r,m=S,bv=.15,n=24,r2=None):
        return A.cyl(name,self.p,self.loc(a),self.loc(b),r,m,bv,n,r2)

    def ball(self,name,at,r,m=S,n=20):
        return A.ball(name,self.p,self.loc(at),r,m,n)

    def ring(self,name,a,b,r,inner,m=S,bv=.11,n=32):
        return A.ring(name,self.p,self.loc(a),self.loc(b),r,inner,m,bv,n)

    def plate(self,name,pts,dr,m=W,b=.28):
        return A.plate(name,self.p,[self.loc(q) for q in pts],self.vec(dr),m,b)

    def loft(self,name,rings,m=W,b=.28):
        return A.loft(name,self.p,[[self.loc(q) for q in layer] for layer in rings],m,b)

    def line(self,name,pts,r=.13,m='seam',n=6):
        return A.line(name,self.p,[self.loc(p) for p in pts],r,m,n)

    def panel(self,name,poly,surface,depth,m=W,b=.28):
        return self.plate(name,[(x,surface(x,z) if callable(surface) else surface,z) for x,z in poly],(0,depth,0),m,b)

    def side(self,name,poly,x,depth,m=W,b=.28):
        return self.plate(name,[(x(y,z) if callable(x) else x,y,z) for y,z in poly],(depth,0,0),m,b)

    def top(self,name,poly,z,depth,m=W,b=.28):
        return self.plate(name,[(x,y,z(x,y) if callable(z) else z) for x,y in poly],(0,0,depth),m,b)

    def axis(self,name,o,iv,ov,r,m=S,bv=.12,n=24,r2=None,axis=X):
        u=V(axis).normalized()
        return self.cyl(name,V(o)+iv*u,V(o)+ov*u,r,m,bv,n,r2)

    def tube(self,name,o,iv,ov,r,inner,m=S,bv=.12,n=24,axis=X):
        u=V(axis).normalized()
        return self.ring(name,V(o)+iv*u,V(o)+ov*u,r,inner,m,bv,n)

    def screw(self,name,o,axis,r=.8,m='metal',socket=True):
        t=V(axis).normalized()*r
        p=V(o)
        self.cyl(name+' · 座',p-t*.26,p+t*.05,r,'seam',.04*r,16)
        self.cyl(name+' · 芯',p-.05*t,p+t*.12,r*.79,m,.035*r,16)
        if socket:
            self.cyl(name+' · 六角',p+t*.10,p+t*.15,r*.365,'rubber',.02*r,6)

    def label(self,name,o,u,v,body,h,ink='ink',offset=.042):
        # Front-facing local basis, corrected so mirrored labels remain readable.
        ux=self.vec(u).normalized()
        vy=self.vec(v).normalized()
        n=ux.cross(vy).normalized()*self.s
        ux*=self.s
        return A.text(name,self.p,body,self.loc(o)+n*offset,h,ink,_axis(ux,vy))

    def printmark(self,name,o,u,v,k=1,ink='red',style='loop'):
        """Screen-printed micrographics. Each piece is a thin closed mesh."""
        a=V(u).normalized()
        c=a.cross(V(v)).normalized()
        d=c.cross(a).normalized()
        base=V(o)+c*.051
        def q(x,z):
            return base+k*(x*a+z*d)
        def band(x,z,w,h,color):
            points=(q(x,z),q(x+w,z),q(x+w,z+h),q(x,z+h))
            self.plate(name+' · 带',points,-c*.084,color,0)
        if style=='loop':
            self.ring(name+' · 圈',q(1.67,0)-c*.075,q(1.67,0),1.08*k,.93*k,ink,.008,28)
            band(-2.8,.49,3.45,.29,ink)
            band(-2.8,-.06,2.91,.18,ink)
            band(-2.8,-.52,1.83,.21,ink)
            band(-.72,-.52,.69,.21,ink)
        elif style=='key':
            band(-2.53,-.36,5.06,.72,ink)
            band(-2.53,-.98,1.48,.2,ink)
            band(-.89,-.98,2.11,.2,ink)
            band(1.49,-.98,.98,.2,ink)
            band(-2.55,.7,1.21,.2,ink)
            band(-1.12,.7,3.6,.2,ink)
        elif style=='bus':
            band(-3.2,.39,6.2,.22,ink)
            band(-3.2,-.08,1.42,.26,ink)
            band(-1.62,-.08,2.96,.26,ink)
            band(1.61,-.08,1.4,.26,ink)
            band(-3.2,-.6,4.87,.24,ink)
            band(2.1,-.6,.93,.24,ink)
        elif style=='tick':
            self.plate(name+' · 接合线',[q(-1.65,-.4),q(-.85,.4),q(1.65,.4),q(.85,-.4)],-c*.08,ink,0)
        elif style=='brkt':
            self.plate(name+' · 警示',[q(-1.3,0),q(0,2.15),q(1.3,0),q(.73,0),q(0,1.26),q(-.73,0)],-c*.08,ink,0)
            band(-1.33,-.8,2.66,.41,ink)


def _wrap(f,name,outer,inner,thick,m=W,b=.24):
    """Single rectangular or polygonal surround with an actual aperture."""
    n=len(outer)
    assert n==len(inner)
    verts=[f.loc(p) for ring in (outer,inner) for p in ring]
    verts+= [v+f.vec(thick) for v in verts]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces+= [(i,j,j+n,i+n),(i+n*2,j+n*2,j+n*3,i+n*3),
                 (i,j,j+n*2,i+n*2),(i+n,j+n,j+n*3,i+n*3)]
    return A.mesh(name,f.p,verts,faces,m,b)


def _oct(width,dep,cut,cy,z):
    return _mirror([(width-cut,cy-dep,z),(width,cy-dep+cut,z),(width,cy+dep-cut,z),(width-cut,cy+dep,z)])


def _offset(surface,distance):
    return lambda x,z:surface(x,z)+distance


def _capsule(root):
    """H5/H6 spherical service cell and the removable 1/60 seat assembly."""
    f=root.sub("H5-H6 / 全天周驾驶舱",(0,-16,432))
    axis=(0,-1,0)
    # Annular front half. The lip, glazing seat and body really are open.
    ctr=(0,-15.7,432)
    f.ball("H5 · 后舱壳",(0,-8.4,432),(19.1,10.3,19.1),'steel',32)
    for label,y0,y1,r,i,mat in [
      ('赤道导轨',-14.6,-17.7,20,16.6,'steel'),
      ('壳体肋圈',-17.6,-20.8,19.8,16.4,'metal'),
      ('H6 前罩壳',-20.6,-24.7,19.1,15.6,'steel'),
      ('H6 保护层',-24.5,-27.7,17.9,14.3,'navy'),
      ('外环',-27.5,-30.4,16.2,13.9,'metal'),
      ('应急密封',-30.2,-31.8,15.7,13.8,'rubber'),
      ('C17 · 主舱口',-31.6,-32.7,15.2,13.6,'ice'),
      ('C17 · 内框',-32.5,-33.1,14.4,13.6,'steel')]:
        f.ring(label,(0,y0,432),(0,y1,432),r,i,mat,.115,48)
    f.box("L1 · 座椅框架",(0,-17.7,432.6),(11.9,3.7,24.3),S,.54,(-9,0,0),1.5)
    f.box("座椅衬垫",(0,-19.7,432.4),(9.8,2.6,20.8),'rubber',.47,(-9,0,0),1.1)
    f.box("腿部承托",(0,-22.1,426),(11,9.5,2.4),K,.53,(8,0,0),1.1)
    f.box("头枕",(0,-18.5,441.3),(8.7,2.8,5.4),'rubber',.79,(-9,0,0),1)
    f.box("舱底机柜",(0,-24.5,418.7),(11.7,7.9,3.8),S,.28,(9,0,0),1.2)
    # A small, suited assembly figure rather than a flat window graphic.
    pilot=f.sub("B18 · 驾驶员",(0,-22.5,430))
    pilot.box("躯干束腹",(0,-22.6,428.7),(7.2,4.9,5.3),P,.91,(-4,0,0),1.6)
    pilot.loft("驾驶服 · 胸背",[_oct(3.3,2.32,.85,-22.6,429),_oct(4.3,2.76,1.25,-22,435.2),_oct(3.34,2.21,.87,-21.8,436.4)],W,.46)
    pilot.cyl("头盔 · 颈环",(0,-21.9,435.8),(0,-21.9,437.4),2.12,S,.12)
    pilot.ball("头盔 · 外壳",(0,-22.32,439.55),(3.12,3.22,3.63),W)
    pilot.ball("头盔 · 胶圈",(0,-23.69,439.71),(2.79,2.26,2.44),K)
    pilot.ball("头盔 · 面窗",(0,-23.95,439.76),(2.58,2.18,2.12),'glass')
    pilot.box("头盔 · 颏罩",(0,-25.18,437.73),(3.8,1.45,1.65),P,.19,(11,0,0),.43)
    pilot.box("胸部单元",(0,-24.6,433.3),(4.56,1.24,3.28),I,.28,(-7,0,0),.48)
    pilot.box("生命监测",(0,-25.26,433.51),(3.1,.37,1.17),K,.075,(-7,0,0))
    for j,mat in enumerate(('green','orange','green','ink')):
        pilot.box("指标",(j*.76-1.12,-25.47,433.57),(.43,.11,.48),mat,.035)
    for s in (1,-1):
        g=Frame(pilot.p,s,pilot.org)
        g.cyl("头盔 · 通信耳罩",(2.6,-22.7,439.2),(3.36,-22.7,439.2),1.24,I,.11,16)
        g.cyl("头盔 · 锁止环",(3.34,-22.7,439.2),(3.51,-22.7,439.2),.8,S,.078,16)
        g.rod("肩带",(3.53,-23.9,435.9),(1.89,-25.2,430.5),.93,.48,'orange',.11)
        g.ball("驾驶服 · 肩",(4.33,-22.2,434.92),(1.83,2.05,1.92),P,16)
        g.cyl("驾驶服 · 臂",(4.71,-22.74,434.46),(6.55,-24.1,430.6),1.65,W,.26,12,1.35)
        g.ball("手肘",(6.55,-24.08,430.63),1.43,I,16)
        g.cyl("袖套",(6.55,-24.11,430.52),(6.83,-28.3,432.1),1.36,P,.3,12,1.13)
        g.ball("手套",(6.83,-28.57,432.1),1.24,I,16)
        g.rod("扶手",(7.26,-20.09,427.6),(7.26,-29.89,429.9),2.63,2.57,S,.4,Z)
        g.cyl("驾驶握柄",(7.21,-29.1,429.75),(6.8,-29.4,433.17),.57,K,.11,12)
        g.cyl("驾驶服 · 大腿",(2.12,-22.1,428.2),(2.6,-28.75,427.8),2.01,P,.39,16,1.81)
        g.cyl("驾驶服 · 小腿",(2.65,-28.73,427.61),(2.97,-29.6,422.16),1.71,I,.31,16,1.26)
        g.ball("护膝",(2.59,-28.97,427.63),1.87,W,16)
        g.box("靴",(3.02,-30.19,421.89),(2.72,3.52,1.75),K,.34,(3,0,0),.63)
        g.box("控制台",(10.44,-24.98,433),(3.1,6.5,11.12),S,.26,(0,0,15),.8)
        g.box("侧屏",(10.03,-28.15,434.42),(2.14,.55,6.55),'glass',.15,(0,0,15))
        for i in range(4):
            g.box("接点",(9.9,-28.54,436.24-i*1.35),(1.47,.22,.28),'green' if i in (0,2) else 'metal',.025,(0,0,15))
        for j in range(6):
            a=radians(15+j*30)
            pos=(14.8*sin(a),-32.69,432+14.8*cos(a))
            g.screw("检修孔",pos,axis,.28,I,False)
    f.panel("L1-2 · 脚踏架",[(-9.34,415.45),(9.34,415.45),(7.63,403.51),
            (-7.63,403.51)],-32.61,5.31,'steel',.28)
    f.panel("L1-2 · 舱口下衬",[(-7.71,413.73),(7.71,413.73),(6.69,405.04),
            (-6.69,405.04)],-32.91,.84,'rubber',.21)
    for j in range(3):
        f.box("L1-2 · 止滑肋",(0,-33.13,406.66+j*2.29),(11.23+j*.79,.46,1.17),S,.15)
    f.label("舱口 · 承压单位",(0,-32.68,414.69),X,Z,"CABIN  /  NORMAL",.88,'chalk')
    # Concealed practical lights, switched on by raising the hatch. The reflective
    # visor keeps the actual crescent highlight when seen from either side.
    for s in (-1,1):
        g=Frame(f.p,s,f.org)
        g.box("舱灯 · 散热座",(8.93,-29.7,439.55),(2.19,4.2,4.64),S,.22,(-7,0,24),.41)
        g.box("舱灯 · 柔光片",(8.19,-29.64,439.55),(.46,2.48,3.81),'bar' if s<0 else 'glow',.14,(-7,0,24))
        g.line("舱内 · 沿圈示位",[(11.98*sin(radians(i)),-31.62,432+11.98*cos(radians(i))) for i in range(16,61,6)],.154,'azure',6)
        g.cyl("舱门 · 锁标",(11.21,-30.91,428.6),(11.21,-31.92,428.6),.73,'pilot',.11,12)
        lamp=bpy.data.lights.new(A.seq("独立检修灯"),'AREA')
        lamp.shape='RECTANGLE'
        lamp.size=4.3
        lamp.size_y=2.33
        lamp.color=(1,.88,.74) if s<0 else (.23,.74,1.)
        lamp.spread=radians(97)
        lamp.energy=0.
        A.drive(lamp,'energy',None,('345' if s<0 else '174')+'*smoothstep(0.12,0.8,v)',{'v':'hatch'})
        start=V((s*6.71,-30.44,440.91 if s<0 else 437.59))
        end=V((-s*1.14,-21.96,433.65 if s<0 else 434.55))
        item=A.obj(lamp.name,f.p,lamp,f.loc(start))
        item.rotation_euler=(end-start).to_track_quat('-Z','Y').to_euler()
    return f


def _chassis(root):
    """N6 shoulder deck, capsule truss and rear backpack locks."""
    f=root.sub('N6 · 主承力框',(0,3,436))
    f.loft("后承力隔舱",[_oct(28,13.5,5,14.73,413),_oct(32,15.34,4,13.04,425),_oct(31,15.34,4,13.04,460.85)],S,.48)
    f.box("肩梁 · 滑轨",(0,6.8,452),(90,22.7,17.3),K,.62,cut=3)
    f.box("肩梁 · 锁背",(0,12.9,444),(82,24,13.3),S,.56,cut=4)
    f.loft("下甲板",[_oct(26,21.4,5.5,0,409.9),_oct(37,23.8,8,2,415.2),_oct(39,24.3,7.5,2.8,422)],'steel',.55)
    f.top("肩桥盖板",[(-28,29),(-32,19),(-32,-12),(-24,-19),(-17,-19),(-17,15),(17,15),(17,-19),(24,-19),(32,-12),(32,19),(28,29)],461.54,-5,'steel',.26)
    f.box("N20 · 背负导轨",(0,27.96,440.8),(15.61,4.48,49.4),S,.33,cut=.94)
    f.panel("N18 · 锁环托片",[(-7,447),(7,447),(7,411),(3.8,406),(-3.8,406),(-7,411)],30.23,-3.4,S,.22)
    f.box("N18 · 退锁钮",(0,31.61,417.3),(8,1.8,11.8),M,.17)
    f.ring("N18 · 站架接口",(0,29.19,430.1),(0,30.31,430.1),5.8,3.7,'black',.11)
    f.box("后板 · 上锁桥",(0,30.82,463),(58,4.84,7.6),P,.36)
    for s in (1,-1):
        g=Frame(f.p,s,f.org)
        g.box("H5 · 侧舱架",(24.51,-10.06,436),(11.4,24.53,35.6),'black',.6,cut=3)
        g.box("N6 · 液压座",(31.72,-8.1,438.2),(15.36,26.25,23.4),'steel',.5,cut=3)
        g.box("锁梁支架",(19.63,-8.02,453),(9.5,17.1,18),S,.43,cut=2)
        # A genuine through socket and a recessed centre seat receive the
        # separately modelled P2 tongue, both plugs and both 6.2-radius collars.
        angles=set(2*pi*a/32 for a in range(32))
        angles.update(atan2(z-451,x-14)%(2*pi) for x in (8.03,28.14) for z in (424.16,458.47))
        outside=[];inside=[]
        for a in sorted(angles):
            dx,dz=cos(a),sin(a)
            tx=(14.14 if dx>0 else -5.97)/dx if abs(dx)>1.e-6 else 1.e8
            tz=(7.47 if dz>0 else -26.84)/dz if abs(dz)>1.e-6 else 1.e8
            r=min(tx,tz)
            outside.append((14+r*dx,32.46,451+r*dz))
            inside.append((14+4.88*dx,32.46,451+4.88*dz))
        _wrap(g,"后板 · 装配端",outside,inside,(0,-4.19,0),P,.16)
        g.box("C15 · 后柱",(25.86,32.56,444.46),(2.54,1.12,28.21),W,.16)
        g.ring("C15 · 固定套",(14,28.42,451),(14,32.56,451),4.83,4.57,'metal',.066,40)
        g.cyl("C15 · 接口背封",(14,28.28,451),(14,28.74,451),4.89,'black',.052)
        g.screw("背负螺柱",(24.3,32.51,456.6),Y,1.18)
        g.screw("背负螺柱",(15.39,32.48,430),Y,1.16)
        for i in range(3):
            g.box("N20 · 导轨刻槽",(2.1,30.21,453-4*i),(3,.42,1.64),K,.1)
        g.line("肩部软导管",[(19,-16,427),(25,-18,439),(37,-14,443),(39,-8,448)],1.02,'rubber',10)
        g.line("控制线 · 腹腔",[(4.1,30.78,419),(4.1,30,413),(4.1,25,404),(4,20,401)],.72,'rubber',8)


def _neck(root):
    f=root.sub("N19 · 颈部万向节",(0,-3,481))
    ctr=(0,-3,0)
    f.axis("L1-3 · 颈座",ctr,462.5,469.9,16.51,S,.26,48,15.04,Z)
    f.tube("H16 · 颈部感应圈",ctr,468.8,470.7,15.52,13.83,G,.15,48,Z)
    f.axis("L1-4 · 法兰",ctr,469.75,472.4,14.35,S,.24,48,13.75,Z)
    f.tube("颈环 · 冷锻衬套",ctr,471.6,472.81,14.37,12.71,M,.11,48,Z)
    f.axis("PC23 · 转向轴",ctr,472,477.6,12.83,'black',.28,48,12.02,Z)
    f.tube("防尘环",ctr,475.2,476.38,11.46,9.74,S,.12,48,Z)
    f.axis("N19 · 颈球栓",ctr,476.7,480.1,9.34,S,.16,32,8.22,Z)
    f.ball("N19 · 球头",(0,-3,481),9,'metal',32)
    f.side("颈枕 · 后护",( (6.5,471),(15.8,471),(13,482.3),(10.8,484.6),(6.5,484.6)), -7,14,'deep',.46)
    f.box("颈椎 · 固定腹板",(0,14.48,478),(7.67,1.73,11.04),S,.29,(14,0,0))
    for i in range(3):
        f.box("颈椎 · 阻尼节",(0,15.26-.81*i,474.61+3.24*i),(6.37,2.01,1.63),M,.23,(14,0,0))
    # Black open inset in front of the neck, corresponding to the kit cover image.
    f.top("L1-3 · 喉甲后座",[(-17,4),(-16,-14),(-12,-18),(-10,-20.51),(10,-20.51),(12,-18),(16,-14),(17,4)],468.6,-7.39,S,.39)
    f.top("L1-3 · 颈前平台",[(-15.4,-12),(-14.2,-20),(-9.3,-23.4),(9.3,-23.4),(14.2,-20),(15.4,-12),(12.79,-11),(8.8,-15.9),(-8.8,-15.9),(-12.79,-11)],470.54,-2.98,S,.24)
    f.top("下沉式检修门",[(-7,-18.12),(7,-18.12),(6.1,-21.61),(-6.1,-21.61)],470.75,-.57,K,.11)
    f.top("喉甲密封带",[(-6.2,-17.32),(6.2,-17.32),(5.38,-19.35),(-5.38,-19.35)],471.21,-.68,M,.13)
    throat=lambda x,z:-27.16+1.19*(z-461.6)
    f.panel("L1-3 · 喉甲正面",[(-14.6,469.14),(-7.16,469.14),(-5.8,467.04),(5.8,467.04),(7.16,469.14),(14.6,469.14),(10.7,462.11),(-10.7,462.11)],throat,3.66,S,.24)
    f.panel("L1-3 · 喉甲暗槽",[(-6.27,470.3),(6.27,470.3),(5.13,467.24),(-5.13,467.24)],_offset(throat,.49),1.8,K,.16)
    f.label("舱门 · 检修字",(0,throat(0,465.81),465.81),X,(0,1.19,1),"PRESSURE LOCK    01",1.02,'chalk')
    f.label("舱门 · 检修字",(0,throat(0,464.92),464.92),X,(0,1.19,1),"UNSEAL ONLY IN SERVICE",.86,'chalk')
    # C24 elongated white double rail with chamfered rear return.
    f.box("C24 · 颈后白框",(0,23.47,473.41),(36.7,4.33,5.78),W,.46,cut=1.22)
    f.box("C24 · 固定桥",(0,20.89,473.04),(16.6,1.6,4.38),I,.21)
    for s in (1,-1):
        g=Frame(f.p,s,f.org)
        g.plate("C24 · 内衬边",[(16.16,24.5,476.3),(16.16,-15.54,476.3),(14.3,-24.91,467.8),(13.38,-28.73,463.66),(13.38,-23.64,461.97),(14.44,-19.51,464.3),(16.16,-12.2,468.11),(16.16,24.5,469.51)],(2.3,0,0),W,.23)
        g.top("C19 · 颈框罩盖",[(17.36,26),(19,-19.1),(23.72,-20.1),(30.3,-10.31),(30.3,-2.23),(18.88,-2.23),(18.88,19.74),(30.3,19.74),(30.3,29.3),(25.8,31.5),(17.36,31.5)],471.5,-4.71,W,.135)
        g.top("C19 · 内侧压环",[(12.02,6.66),(15.73,-3),(15.79,-16.7),(17.89,-16.7),(17.89,23),(4.96,23),(4.96,12.35)],470.76,-4.31,'ice',.18)
        g.plate("颈椎 · 发光翼片",[(7.1,8.3,476),(7.1,8.3,484.37),(7.1,11.62,484.37),(7.1,15.1,476)],(1.69,0,0),G,.24)
        g.top("C19 · 肩桥导盖",[(18.68,-20.28),(25.3,-18.61),(25.43,-2.49),(18.68,-2.49)],471.22,-3.17,P,.22)
        g.printmark("颈框 · 注意",(11.29,-19.51,470.55),X,Y,.65,'chalk','bus')
        g.printmark("C19 · 检修位",(21.74,-11.59,471.51),X,Y,.8,'red','loop')


def _hatch(root):
    """C16 front is an articulated shell. The cockpit and collar stay behind."""
    piv=(0,-29.02,461.94)
    h=root.sub("N4 · 驾驶舱上铰链",piv)
    A.drive(h.p,'rotation_euler',0,'-68*pi/180*v',{'v':'hatch'})
    root.axis("N4 · 铰轴",piv,-14.48,14.48,1.23,S,.09)
    h.tube("N4 · 连杆",piv,-9,9,2.05,1.29,M,.1)
    # One continuous skin, a folded knuckle at the centre of the raised prow.
    def sect(z,y,w,b,wy,c):
        return _mirror([(w-c,y,z),(w,y+c,z),(wy,b-1.25,z),(wy-1.16,b,z)])
    h.loft("C16 · 舱盖主体",[
        sect(399.24,-44.79,9.63,-32.98,9.97,1.03),
        sect(426.92,-61.17,10.24,-36.21,12.95,1.55),
        sect(429.72,-60.89,10.74,-36.34,12.99,1.69),
        sect(438.32,-52.29,13.68,-35.2,13.33,1.32),
        sect(449.12,-41.49,12.74,-33.54,12.38,1.22),
        sect(460.16,-30.45,11.42,-25.87,11.4,1.13)],W,.39)
    h.loft("N12 · 舱盖气密条",[
        sect(398.1,-43.89,9.29,-32.75,9.65,.92),
        sect(400.06,-44.05,9.65,-32.37,9.88,.96)],K,.19)
    h.loft("N12 · 盖内衬",[
        _oct(9.2,1.38,1.12,-34.82,400.07),_oct(12.4,2.38,1.2,-36.2,429.15),
        _oct(11.84,2.16,1.39,-36.25,439.64),_oct(11.15,1.52,1.03,-34.92,449.86),
        _oct(11.06,1.38,1.03,-27.2,459.61)],S,.24)
    h.ring("N12 · 舱门接圈",(0,-34.31,432),(0,-33.06,432),10.91,9.05,S,.23,36)
    h.cyl("舱内 · 舱盖衬板",(0,-34.39,432),(0,-32.97,432),9.12,'rubber',.11,36)
    for j in range(6):
        h.box("舱内 · 蜂窝夹层",(0,-32.95,426.71+j*2.13),(11.61+1.4*min(j,5-j),.31,1.39),S,.12)
    # Upper lid and the master marking band.
    face=lambda x,z:z-490.61
    visor=lambda x,z:z-493.77
    h.panel("C25 · 胸部上盖",[(-11.9,460.75),(11.9,460.75),(7.34,447.6),(6.23,446.74),(-6.23,446.74),(-7.34,447.6)],visor,3.9,W,.38)
    h.panel("C25 · 上缘斜盖",[(-11.83,460.43),(-11.94,462.26),(11.94,462.26),(11.83,460.43)],
            lambda x,z:-33.63+.837*(z-460.43),2.79,P,.19)
    h.panel("C25 · 衬垫",[(-7.3,447.62),(7.3,447.62),(6.79,445.82),(-6.79,445.82)],_offset(face,-1.28),1.64,'ice',.13)
    h.label("舱盖编号",(0,visor(0,459.06),459.06),X,(0,1,1),"RX-0   FULL PSYCHO-FRAME",.9,'ink')
    h.label("舱盖警示",(0,face(0,444.82),444.82),X,(0,1,1),"ACCESS     01",1.07,'ink')
    h.label("舱盖警示",(0,face(0,443.98),443.98),X,(0,1,1),"RELEASE BOTH LOCKS BEFORE OPENING",.91,'ink')
    h.label("舱盖警示",(0,face(0,443.03),443.03),X,(0,1,1),"CENTRAL EMERGENCY HATCH",.93,'ink')
    h.printmark("舱盖 · 驾驶舱",(0,face(0,441.5),441.5),X,(0,1,1),1.65,'red','key')
    for s in (1,-1):
        g=Frame(h.p,s,h.org)
        g.tube("N4 · 活页",piv,9.25,11.46,2.16,1.29,'steel',.09)
        g.box("N4 · 连板",(10.34,-31.31,458.24),(2.03,1.77,6.37),S,.12,(-34,0,0),.36)
        g.line("C16 分界",[(8.63,face(8.63,451.85)-.04,451.85),(11.65,face(11.65,451.49)-.04,451.49)],.094,'seam')
        g.panel("C16 · 注意刻线",[(11.64,442.54),(12.28,442.54),(12.6,440.31),(11.8,440.31)],_offset(face,-.052),.09,'ink',.012)
        g.box("内手柄",(7.4,-33.92,413),(1.65,.96,10.81),M,.25)
        for z in (406.2,420.3,443.4):
            g.screw("舱内封紧",(7.2,-33.46,z),Y,.72,M)
        # Colour on the small bevel going around each side of the pilot pod.
        g.printmark("C16 · 解锁位",(10.66,-56.63,426.96),Y,Z,.84,'red')



def _shoulder(root,s):
    f=Frame(root.p,s,root.org)
    suffix='.'+_hx(s)
    core=f.sub("N15/16 · 肩轴伸展"+suffix,(37,7,452),closed=(-5,0,0),span=(.15,.7))
    ctr=(0,7,452)
    # Independent double trunnion with turned collars and the plug for the arms.
    f.axis("N6 · 横栓",ctr,16,42,9.24,S,.23,32)
    def trimmed(name,x0,x1,r,m,bv,n=28,inner=0):
        # Flat chord below the recessed J17/J18 optical channel.
        a=acos(9.36/r)
        ang=[a+(2*pi-2*a)*i/n for i in range(n+1)]
        yz=[(7+r*sin(q),452+r*cos(q)) for q in ang]
        if inner>0:
            yz.extend((7+inner*sin(q),452+inner*cos(q)) for q in reversed(ang))
        core.side(name,yz,x0,x1-x0,m,bv)
    trimmed("Q15 · 肩承托",32,45.95,16.31,S,.39,16)
    trimmed("Q15 · 磁环",42.5,47.08,15.22,M,.21,28,12.47)
    trimmed("Q15 · 胶圈",46.73,48.12,14.68,K,.14,28,12.35)
    trimmed("Q19 · 旋转支点",42.47,48.47,11.89,'steel',.27,28)
    core.axis("Q19 · 旋转端面",ctr,48.46,51.13,11.89,'steel',.28,32)
    core.tube("Q19 · 肩套",ctr,48.87,51.98,12.72,10.27,M,.23,32)
    core.axis("Q19 · 肩插轴",ctr,49.78,77.93,9.67,S,.26,32)
    for j in range(7):
        core.tube("Q19 · 榫槽",ctr,52.62+j*3.46,54.73+j*3.46,9.97,9.55,K if j%2 else 'metal',.16,32)
    core.axis("Q19 · 端面",ctr,77.92,78.13,8.76,'rubber',.08,24)
    core.axis("Q19 · 六角帽",ctr,78.09,78.61,5.01,'metal',.08,6)
    core.side("N21/22 · 肩座外壳",[(-17.4,452.5),(-3,461.26),(20,461.16),(25,460),(25,440.7),(17.15,432.1),(13,430.72),(-7.5,430.72),(-16.4,438.9)],32.73,10.2,'steel',.47)
    core.axis("PC25 · 副气缸",(0,-7.37,448.34),37,47.22,8.83,'black',.24,12)
    core.axis("PC25 · 副气缸垫",(0,-7.37,448.34),47.17,47.86,6.34,M,.11,16)
    core.screw("副气缸 · 中心孔",(47.88,-7.37,448.34),X,3.61,'steel')
    for i in range(4):
        core.box("N21/22 · 缓冲条",(44.34,-6.98+i*5.96,433.59),(4.71,2.9,3.94),K,.17)
    # Shoulder fairing outline follows the side elevation, including the step under the arm.
    outer=[(-25.83,448.56),(-18.2,460.07),(-12.4,470.15),(24.7,470.17),
           (31.62,467.98),(35.2,432.7),(27.3,426.11),(22.8,416.69),
           (1.6,415.84),(-17.64,419.95),(-20.93,424.84),(-24.08,434.39)]
    inner=[(-14.94,449.38),(-5.7,459.17),(-1.85,463.09),(19.72,463.16),
           (22.5,459.86),(22.5,440.7),(17.1,435.43),(16.21,430.77),
           (3.18,429.69),(-5.19,430.01),(-6.38,435.24),(-15.12,443.52)]
    _wrap(core,"C20/21 · 肩架开孔",[(51.04,y,z) for y,z in outer],[(51.04,y,z) for y,z in inner],(-2.28,0,0),W,.39)
    core.side("C20/21 · 肩桥上护边",[(-11.85,469.93),(24.42,469.93),(31.45,467.62),(31.02,463.39),(22.02,462.6),(20.01,464.65),(-2.6,464.65),(-14,453.48),(-18.04,454.92)],51.3,-1.9,P,.18)
    core.side("C20/21 · 腋下固定棱",[(-14.74,439.97),(-6.91,433),(-6.1,425.22),(-13.86,426.99)],51.13,-4,P,.22)
    core.side("C20/21 · 下锁板外壳",[(-16.9,419.5),(1.6,415.61),(22.6,415.71),(20.4,410.51),(4.31,410.29),(-18.65,415.31)],51.33,-11.13,W,.29)
    core.screw("肩背孔",(51.08,28.83,438.82),X,.97,I)
    for y,z,ang in ((-7.15,466.83,-.8),(26.75,467.1,.6),(-19.5,426.38,.5)):
        core.printmark("肩桥 · 对位",(51.38,y,z),(0,1,ang),(0,-ang,1),.85,'ink','tick')
    core.printmark("肩桥 · 止挡",(51.16,-10.85,419.68),(0,1,-.17),(0,.17,1),1.27,'orange','bus')
    # Deck covers and the fold-flat rangefinder rise outward, matching step 5.
    core.top("H7/8 · 肩台",[(23.51,-18.69),(36.86,-16.38),(49.05,-13.53),(49.24,26.11),(43.27,31.76),(25.76,29.95),(25.46,21.66),(48.51,21.66),(48.51,-2.72),(24.46,-2.72)],469.83,-5.61,'pearl',.24)
    core.top("C20/21 · 肩顶罩",[(24.56,-16.4),(38.3,-14.65),(50.79,-12.4),(50.79,24.85),(44.67,31.16),(26.13,30.26),(26.13,19.31),(48.54,19.31),(48.54,-2.14),(24.56,-2.21)],470.83,-3.47,W,.31)
    core.top("肩 · 槽底",[(20.16,-2.14),(48.56,-2.14),(48.56,19.28),(20.16,19.28)],461.76,-1.83,'black',.22)
    joint=(43.96,9.72,471.73)
    lift=core.sub("H7/8 · 肩部升降座"+suffix,joint,closed=(0,0,-5.11),span=(.827,.947))
    lift.box("肩 · 传感器鞍座",(44.19,9.34,469.34),(7.4,8.61,4.02),K,.31,cut=1.3)
    lift.box("传感器 · 枢轴",(44,9.72,470.56),(8.27,14.6,4.73),B,.38,cut=1.4)
    lift.axis("J18 · 耳轴",joint,-7.63,7.63,3.19,S,.12,24,None,Y)
    sensor=lift.sub("J17/18 · 肩部传感器"+suffix,joint,turn=(0,-90,0),span=(.845,.997))
    # The rearward sliding shutter leaves a real channel for the rotating optic.
    for idx,dy in ((0,-1),(1,1)):
        py=8.38+dy*5.2
        cover=core.sub("G13 · 肩槽遮盖"+suffix,(35.92,py,471.5))
        A.drive(cover.p,'location',1,repr(py-core.org.y)+'+'+repr(dy*10.75)+'*smoothstep(.59,.82,u)')
        cover.box("肩槽 · 滑板",(35.92,py,471.5),(24.81,10.14,.99),W,.18,cut=.47)
        if dy>0:
            cover.printmark("G13 · 锁止标",(29.13,py+1.29,472.01),X,Y,.89,'ink','tick')
        else:
            cover.printmark("G13 · 检修标",(32.54,py-.18,472.01),X,Y,.72,'red','loop')
    sensor.side("J17 · 光导柱",[(2.07,469.7),(16.68,469.7),(15.43,478.9),(13.63,486.01),(4.11,486.01),(2.07,479.1)],40.49,6.98,G,.27)
    sensor.box("G12 · 底罩",(43.98,2.52,474.42),(7.63,3.8,6.25),P,.24)
    sensor.box("G13 · 顶盖",(43.98,8.69,488.13),(7.27,10.8,5.92),W,.33,cut=.63)
    sensor.cyl("J17 · 圆镜筒",(43.98,6.86,481.27),(43.98,.25,481.27),4.37,B,.17,32)
    sensor.ring("J17 · 外镜圈",(43.98,1.46,481.27),(43.98,-.73,481.27),4.11,3.06,'blue',.12,32)
    sensor.cyl("J17 · 镜面",(43.98,1.2,481.27),(43.98,-.25,481.27),3.33,'glass',.11,32)
    sensor.ring("J17 · 采集环",(43.98,.29,481.27),(43.98,-.38,481.27),2.71,1.68,'azure',.08,32)
    sensor.ball("J17 · 透镜",(43.98,-.32,481.27),(1.96,.84,1.96),'azure')
    sensor.ring("J17 · 准直圈",(43.98,-.69,481.27),(43.98,-.96,481.27),1.76,1.27,G,.063,24)
    sensor.ball("J17 · 光瞳",(43.98,-.92,481.27),(.94,.61,.94),'glass',16)
    sensor.box("G13 · 后轴盖",(43.98,15.48,478.43),(7.22,2.14,11.54),P,.26,(-13,0,0))
    sensor.screw("J18 · 传感器侧锁",(47.56,11.1,475.6),X,.89,'steel')
    sensor.printmark("J17 · 感应标记",(43.98,3.22,487.74),X,Z,.6,'ink','tick')
    # Projecting secondary armour under the arm and the swing-down lock on the back.
    core.side("C20/21 · 侧裙外缘",[(-22.94,433.16),(-15.06,422.56),(-4.84,420.4),(4.32,412.29),(.86,410.79),(-19.35,415.25),(-24.29,424.09)],54.47,-9.86,P,.43)
    core.side("底缘翻角",[(-24.35,425),(-19.5,415.98),(-21.66,412.44),(-26.34,421.77)],54.32,-7.96,W,.25)
    return core


def _ram(f,door,surface,x,z,y0):
    """Each end tracks a fixed pin, keeping the two physical sleeves telescoped.
    The opposing local Z axes meet in the bearing without scaling either mesh.
    """
    foot=V((x,y0,414.3+.12*(x-22.4)))
    clevis=V((x,surface(x,z)+2.48,z))
    fixed=f.sub("J11 · 缸脚",foot)
    driven=door.sub("J11 · 活接座",clevis)
    fixed.ball("下枢",foot,1.67,'steel',16)
    driven.ball("上枢",clevis,1.26,'steel',16)
    driven.axis("J11 · 穿轴",clevis,-1.78,1.78,.73,M,.07,16)
    for tag,first,other in (("套管",fixed,driven),("活塞",driven,fixed)):
        eye=A.group("H1/2 · "+tag,first.p)
        aim=eye.constraints.new("DAMPED_TRACK")
        aim.name="双铰支座"
        aim.track_axis='TRACK_Z'
        aim.target=other.p
        if first is fixed:
            A.ring("缸筒",eye,(0,0,.66),(0,0,17.97),1.17,.72,'steel',.11,20)
            A.ring("轴封",eye,(0,0,16.43),(0,0,18.07),1.29,.72,'rubber',.09,20)
            A.ring("承压套",eye,(0,0,14.46),(0,0,16.48),1.22,.71,'metal',.09,20)
        else:
            A.cyl("活塞杆",eye,(0,0,.63),(0,0,16.28),.61,'silver',.084,16)


def _vent_door(f):
    """A diagonal trunnion with a short cam lift, carrying the same cover
    from a flush, closed surface to an exposed lower sill."""
    suffix=_hx(f.s)
    surface=lambda x,z:-46.02+.49*(x-15)-.438*(z-422)
    u=(1,.49,0)
    v=(0,-.438,1)
    at_u=V((14.05,surface(14.05,437.9),437.9))
    at_d=V((17.61,-47.23,413.16))
    yaw=21.18
    pitch=-5.84
    pivot=A.group("C3/4 · 斜肩翻门."+suffix,f.p,f.loc(at_d),f.rot((84,pitch,yaw)))
    A.motion(pivot,closed=f.vec(at_u-at_d),turn=(-84,0,0),span=(.46,.96),
             via=f.vec((5.25,-11.75,-4.7)))
    undo=A.group("H12/13 · 斜轴定位."+suffix,pivot)
    basis=Matrix.Rotation(radians(yaw*f.s),3,'Z')@Matrix.Rotation(radians(pitch*f.s),3,'Y')
    undo.rotation_euler=basis.transposed().to_euler()
    d=Frame(undo,f.s,at_u)
    poly=[(13.68,436.37),(14.05,438.3),(16.68,438.47),(37.79,443.44),
          (45.78,433.04),(45.57,429.98),(15.35,420.98),(14.5,422.87),
          (13.34,422.98),(13.36,425.38),(13.79,425.88),(13.79,433.8)]
    d.panel("C3/4 · 翻转挡片",poly,surface,2.02,W,.32)
    # Recess and serial marking are on the reverse, visible after it swings out.
    d.panel("翻门 · 内层加强",[(15.23,436.2),(16.73,436.5),(35.38,440.92),
            (42.46,432.7),(42.29,430.84),(16.32,423.17)],_offset(surface,1.99),.46,P,.12)
    inner=_offset(surface,2.45)
    d.panel("翻门 · 倒角刻印",[(16.24,435.1),(20.98,429.4),(36.93,433.7),(23.41,431.76)],
            _offset(inner,.058),-.075,'red',0)
    d.panel("翻门 · 警示条",[(20.25,435.6),(25.13,433.87),(32.05,435.55),(25.15,435.24)],
            _offset(inner,.062),-.075,'red',0)
    d.printmark("C3/4 · 锁记",(34.24,inner(34.24,438.56),438.56),u,(0,.438,-1),.69,'red','tick')
    d.label("C3/4 · 维护",(29.2,inner(29.2,438.01),438.01),u,(0,.438,-1),"VENT  /  "+suffix,1.01,'ink')
    d.line("铰接缝",[(34.9,surface(34.9,426.87)-.05,426.87),(37.78,surface(37.78,443.2)-.05,443.2)],.095,'ink')
    for j in (19.82,39.35):
        z=422.61+.287*(j-15)
        p=(j,surface(j,z)+2.04,z)
        d.screw("翻门 · 暗扣",p,(-.49,1,.438),.72,I,False)
    _ram(f,d,surface,22.4,424.78,-11.05)
    _ram(f,d,surface,37.6,429.11,-8.55)
    return d


def _vents(root,s,core):
    f=Frame(root.p,s,root.org)
    g=f.sub("H12/13 · 主排口."+_hx(s),(31,-34,434))
    # The main window is a raked polygon with individually cut and bevelled bars.
    vent=lambda x,z:-42.61+.49*(x-15)-.438*(z-422)
    upper=lambda x,z:-51.05+.3*(x-15)+.98*(z-438)
    poly=[(14.48,422.06),(14.85,436.97),(16.21,439.03),(39.63,443.26),(46.93,433.94),(44.86,430.85)]
    base=g.sub("H12/13 · 伸缩座",(38,-35.96,436),closed=(-1.16,1.16,0),span=(.15,.7))
    base.panel("H12/13 · 内部遮光板",[(14.61,421.38),(14.81,437.42),(16,439.43),
               (39.79,443.82),(47.57,433.56),(45.61,430.06)],_offset(vent,.31),6.18,'navy',.38)
    base.panel("H12/13 · 光导窗",poly,vent,4.03,'deep',.19)
    value=lambda x,z:x-.571*(z-422)
    def valid(band):
        return len(band)>2 and abs(sum(a*d-c*b for (a,b),(c,d) in zip(band,band[1:]+band[:1])))>.5
    for j in range(7):
        a=3.72+j*5.88
        band=_facet(poly,value,a+.23,a+5.59)
        if not valid(band): continue
        # A deep optical layer is relieved with small luminous facets rather than flat colour.
        base.panel("出光格 · %02d"%(j+1),band,_offset(vent,-.68),1.36,B,.055 if j!=4 else 0)
        # Each longitudinal prism has a raised ridge, a dark return and a pale
        # light-catching bevel. The emitter sits behind the outermost facets.
        for i,(lo,hi,depth0,depth1,mat) in enumerate((
                (.39,1.02,.72,1.39,'blue'),(1.03,4.43,1.39,.91,G),
                (4.44,5.12,.91,.76,B),(5.13,5.39,.76,.74,'azure'))):
            prism=_facet(band,value,a+lo,a+hi)
            if not valid(prism):continue
            def facet_y(x,z):
                return vent(x,z)-depth0-(depth1-depth0)*(value(x,z)-a-lo)/(hi-lo)
            base.panel("折射格 · 抛光面",prism,facet_y,.85,mat,.024 if i in (0,1) else 0)
        metal=_facet(poly,value,a-.18,a+.24)
        if valid(metal):
            base.panel("斜栅 · 钛肋",metal,_offset(vent,-1.35),2.03,'steel',.073)
        thin=_facet(poly,value,a+1.11,a+1.355)
        if valid(thin):
            base.panel("内棱折光线",thin,_offset(vent,-1.44),.35,'azure' if j%2 else 'glow',.024)
        low=_facet(band,lambda x,z:z-.31*(x-15),422.33,424.24)
        if valid(low):base.panel("透镜 · 下边",low,_offset(vent,-1.46),.78,'deep',.032)
        mark=_facet(band,value,a+1.56,a+3.83)
        marker=_facet(mark,lambda x,z:z-.305*(x-15),424.64,425.02)
        if valid(marker): base.panel("格栅 · 光点",marker,_offset(vent,-1.37),.55,'glow',.024)
        edge=_facet(band,lambda x,z:z-.232*(x-15),436.8,439.53)
        if valid(edge) and j!=4:base.panel("格栅 · 上托",edge,_offset(vent,-1.44),.78,B,.027)
        # A single split in the central region of the crystal.
        inset=_facet(mark,lambda x,z:z+.11*x,431.32+j*.72,431.61+j*.72)
        if valid(inset):base.panel("出光板 · 隔层",inset,_offset(vent,-1.31),.44,'blue',.02)
    # Side cheeks attach to the octagonal shoulder frame.
    core.plate("H7/8 · 侧腮内衬",[(48.39,-31.77,443.4),(48.39,-25.9,432.83),
                (48.39,-15.57,427.21),(48.39,-7.82,456.78),(48.39,-11.11,465.2)],(-12.31,0,0),'ice',.44)
    core.side("C20/21 · 侧面楔甲",[(-33.95,444.64),(-25.77,433.12),(-16.75,429.51),
              (-14.38,434.6),(-18.34,441.61),(-22.2,442.29),(-11.2,466.86),
              (-11.87,469.15),(-20.48,458.8)],50.96,-5.96,W,.32)
    core.plate("C20/21 · 排口挡肩",[(41.75,-37.9,443.51),(50.9,-34.93,444.66),
              (52.47,-25.85,433.03),(49.24,-28.39,431.3)],(0,3.4,-1.1),P,.31)
    core.screw("侧腮锁孔",(47.94,-33.22,441.29),(.3,-1,-.65),.87,M)
    # Linear actuator inside each flap. Ends are pinned independently of the lid.
    base.rod("H1/2 · 斜座",(15.84,-26.13,420.24),(43.49,-21.14,423.23),3.07,3.13,S,.25)
    base.cyl("J11 · 导向杆",(14.42,-28.45,419.31),(45.01,-23.23,422.45),1.01,M,.13,20)
    for j in (17,27,40):
        pa=V((j,-28.45+(j-14)*.172,419.31+(j-14)*.102))
        base.ring("J11 · 翻板座",pa,pa+V((3.6,.59,.34)),1.85,1.02,'steel',.16,20)
    _vent_door(g)
    # Second, zig-zag break on the top face, behind the moving shoulder armour.
    rail=[(16.64,438.36),(24.1,459.48),(34.74,462.47),(38.23,471.03),
          (46.98,470.54),(42.8,459.58),(32.29,456.99),(25.41,440.42)]
    brace=g.sub("H7/8 · 纵向导光",(33,-28.33,456),closed=(-1,2.06,0),span=(.12,.7))
    brace.panel("H7/8 · 锁骨钢衬",[(15.16,438.69),(18.95,460.38),(36.08,470.85),(47.68,470.36),
            (47.55,445.18),(40.26,444.18),(27.12,441.14)],_offset(upper,2.85),8.05,'steel',.39)
    brace.panel("H7/8 · 蓝色锁骨窗",rail,_offset(upper,1.24),4.89,B,.29)
    for i,(lo,hi) in enumerate(((437.64,444.34),(444.48,450.13),(450.46,456.19),(456.5,461.27),(461.46,465.09),(465.33,471))):
        strip=_facet(rail,lambda x,z:z-.04*x,lo-1.1,hi-1.1)
        if len(strip)>2:
            brace.panel("H7/8 · 导光段",strip,_offset(upper,.78),1.65,G,.15)
    # Two facets along each dog-leg keep the crystal legible as a transparent
    # insert in the close camera. The return is darker than the polished ridge.
    def rib(x,z):
        return x-.363*(z-438)
    for low,high in ((439.46,447.5),(447.72,456.73)):
        for x0,x1,b0,b1,colour in ((17.21,18.78,.64,.11,B),(18.81,20,.11,.37,'azure'),
                                   (20.03,23.16,.37,.65,G),(23.19,24.71,.66,.43,B)):
            def point(x,z):
                return (x+.363*(z-438),z)
            def tilt(x,z):
                return upper(x,z)+b0+(b1-b0)*(rib(x,z)-x0)/(x1-x0)
            brace.panel("H7/8 · 棱镜立面",[point(x0,low),point(x1,low+.28),point(x1,high),point(x0,high-.27)],tilt,.88,colour,.047)
    brace.panel("H7/8 · 上转角",[(25.15,457.44),(29.85,455.77),(33.12,457.66),
                (41.66,459.73),(38.88,461.5),(33,460.66)],lambda x,z:upper(x,z)+.25+.07*(z-456.32),.78,B,.081)
    brace.panel("H7/8 · 角部斜口",[(35.02,462.29),(38.29,470.42),(41.14,470.62),(38.22,462.54)],
                lambda x,z:upper(x,z)+.05+.078*(x-35.01),.8,'blue',.057)
    brace.panel("H7/8 · 上缘压面",[(38.22,462.54),(41.26,470.51),(45.12,470.39),(42.11,459.83)],
                lambda x,z:upper(x,z)+.27+.042*(z-462),.91,G,.068)
    brace.line("H7/8 · 蓝窗棱",[(x,upper(x,z)+.11,z) for x,z in ((19.23,439.21),(25.96,458.62),(36.44,461.39),(39.4,469.8))],.18,'glow')
    for x,z in ((25.25,453.15),(36.59,460.33),(40.84,467.39)):
        brace.screw("H7/8 · 晶格",(x,upper(x,z)+.16,z),(.3,-1,.98),.65,'blue',False)
    # Centre half of the armour is attached to the collar; the outer half follows the shoulder.
    g.panel("C19 · 领根护片",[(14.04,438.43),(17.12,438.33),(24.53,458.94),
           (35.49,461.47),(39.02,470.17),(18.76,470.3),(12.22,459.63),(13.24,449.14)],upper,3.53,W,.29)
    g.panel("C19 · 端面切角",[(17.31,438.97),(18.21,441.58),(17.2,442.01),(15.39,438.65)],
            _offset(upper,-.14),.27,I,.08)
    g.line("C19 · 侧压缝",[(x,upper(x,z)-.04,z) for x,z in ((16.15,451.48),(21.65,450.94))],.107,'seam')
    g.line("C19 · 侧压缝",[(x,upper(x,z)-.04,z) for x,z in ((18.61,464.02),(24.21,463.21),(25.45,460.42))],.084,'ink')
    g.printmark("C19 · 肩标",(34.48,upper(34.48,467.72),467.72),(1,.3,0),(0,.98,1),.89,'red')
    g.printmark("C19 · 微标",(25.59,upper(25.59,462.92),462.92),(1,.3,0),(0,.98,1),.51,'ink','tick')
    g.printmark("C19 · 固定标",(17.05,upper(17.05,444.32),444.32),(0,.98,1),(-1,-.3,0),.71,'ink','tick')
    flap=g.sub("B2/3 · 解放翻片",(15.54,-40.56,448.56),extra=(-.16,-2.72,3.36),spin=(4.51,-31,-4),phase=(.16,.91))
    flap.panel("B2/3 · 斜领外瓣",[(13.62,446.69),(14.55,454.71),(17.36,466.1),
               (22.58,466.21),(21.19,460.09),(18.51,457.41),(15.53,447.51)],_offset(upper,-.97),1.91,P,.24)
    flap.panel("B2/3 · 斜领底层",[(13.59,447.61),(18.7,464.8),(21.27,465.05),(14.63,448.16)],
               _offset(upper,.85),.74,'deep',.1)
    cap=core.sub("C13/14 · 锁骨外装",(40,-23.81,458.4),closed=(-2.57,-3.85,-1.49),span=(.15,.7))
    # Die folds break the slope into a polished triangle and a pearl-grey flange.
    cap.panel("C13/14 · 三角主面",[(24.72,439.99),(31.98,457.71),(36.13,458.8),(44.88,444.81)],upper,3.24,W,.36)
    cap.panel("C13/14 · 斜层",[(36.43,458.88),(42.54,459.21),(46.32,470.19),(51.23,470.27),
              (51.46,464.11),(51.72,453.16),(51.48,445.97),(45.21,444.85)],upper,3.1,P,.34)
    cap.panel("C13/14 · 肩侧接缝",[(36.01,458.71),(36.48,458.88),(45.37,444.86),(44.62,444.78)],_offset(upper,.45),1.7,'ink',.05)
    # Continuous rim built along the crease, with a four-sided cross section
    # at each break rather than a single twisted, concave cap.
    rim=[]
    for x,z,dy,dz in ((24.72,439.99,1.71,1.61),(44.88,444.81,1.9,1.76),(51.45,445.96,1.84,1.84)):
        y=upper(x,z)
        rim.append([(x,y,z),(x,y+dy,z-dz),(x,y+dy+1.64,z-dz+.61),(x,y+1.64,z+.61)])
    cap.loft("C13/14 · 下翻边",rim,P,.16)
    cap.printmark("C13/14 · 下缘警示",(28.44,upper(28.44,442.15),442.15),(1,.51,.22),(0,.98,1),.68,'red','key')
    cap.printmark("C13/14 · 检修",(47.84,upper(47.84,464.41),464.41),(1,.3,0),(0,.98,1),.78,'red')
    cap.printmark("C13/14 · 检修",(46.17,upper(46.17,454.84),454.84),(1,.3,0),(0,.98,1),1.14,'red','key')
    cap.label("C13/14 · 警示",(45.89,upper(45.89,456.82),456.82),(1,.3,0),(0,.98,1),"NO STEP",1.36,'ink')
    cap.screw("C13/14 · 装配点",(45.82,upper(45.82,460.89),460.89),(.3,-1,.98),1,I,False)


def _abdomen(body,hips):
    # The waist has two cast shells sharing the same stepped break line. Rising
    # with the shoulders exposes the H14/H15 band only along that line.
    bust=body.sub("L1-6 · 腹腔上盖",(0,-3.5,410))
    stem=hips.sub("L1-5 · 腹腔下座",(0,-3.5,381))
    profile=[(11.79,-29.18,390.84),(14.06,-28.33,391.43),(23.1,-24.43,394.02),(30.03,-21.19,398.1),
             (33.27,-16.7,394.17),(33.27,-9,395.66),(33.27,-5.39,399.8),
             (33.27,-.41,400.57),(33.27,1.3,396.31),(33.27,12.13,393.92),
             (29.22,17.52,394.45),(18.78,21.64,392.73),(8,22.67,393.87)]
    def layer(zoff=0,scale=1.,fixed=None):
        return _mirror([(x*scale,y*scale, z+zoff if fixed is None else fixed) for x,y,z in profile])
    # The central post extends into the sliding upper bearing.
    stem.cyl("N11 · 腰轮",(0,-1.82,367.5),(0,-1.82,389),20.62,S,.21,36)
    stem.ring("N11 · 转接圈",(0,-1.82,370.32),(0,-1.82,374.1),24.19,20.17,M,.22,36)
    stem.loft("L1-5 · 腹部下钢甲",[layer(scale=1.1,fixed=374.53),layer(scale=1.135,fixed=377.42),layer()],S,.34)
    # The stepped optical waist is a hollow band around the post. Closing
    # the end with strips preserves the stepped profile without twisting a fan.
    def belt(name,outer,inside,mat,bv):
        n=len(outer[0])
        rows=outer+[[(x*inside,y*inside,z) for x,y,z in row] for row in reversed(outer)]
        verts=[stem.loc(v) for row in rows for v in row]
        faces=[(j*n+i,j*n+(i+1)%n,(j+1)%len(rows)*n+(i+1)%n,(j+1)%len(rows)*n+i)
               for j in range(len(rows)) for i in range(n)]
        A.mesh(name,stem.p,verts,faces,mat,bv)
    belt("H14 · 精神骨架腰带",[layer(scale=.948,fixed=380),layer(7.04,.955),layer(12.77,.957)],.81,B,.083)
    belt("H15 · 发光腰带",[layer(-2.24,.97),layer(6.97,.97)],.958,G,.081)
    bust.loft("L1-6 · 腹部上钢甲",[layer(6.63,1.008),layer(scale=1.08,fixed=413.3),layer(scale=1.05,fixed=418)],S,.31)
    bust.loft("L1-6 · 肋部环带",[layer(scale=1.063,fixed=410.96),layer(scale=1.089,fixed=413.11)],'black',.18)
    # Sternum frame. Its lower fork follows the cage rather than the pelvis.
    bust.loft("C18 · 胸骨尾楔",[
            _oct(10.13,6.97,1.43,-31.29,383.97),_oct(12.27,8.46,1.54,-31.28,395.7),
            _oct(12.07,10.08,1.48,-31.53,397.97)],W,.47)
    bust.top("C18 · 尾楔锁舌",[(-5,-31.06),(-5,-35.88),(-3.74,-36.93),(3.74,-36.93),(5,-35.88),(5,-31.06)],384.49,-1.42,I,.18)
    for s in (1,-1):
        g=Frame(bust.p,s,bust.org)
        h=Frame(stem.p,s,stem.org)
        # Rigid panels meet around the vent; each has its own return face.
        seat=g.sub("C18 · 内沉导板",(33,-25,418),closed=(0,-11.64,0),span=(.25,.56))
        saddle=lambda x,z:-26.52+.328*(x-15)-.1*(z-421)
        seat.panel("C18 · 进气口下基座",[(14.33,423.05),(44.88,432.03),(46,419.69),
                (41.43,416.39),(32.03,413.23),(23.41,413.74),(15.06,411.35)],saddle,8.66,P,.29)
        seat.panel("C18 · 边锁",[(40.84,429.09),(45.22,430.62),(46.24,417.19),(39.48,415.22)],
                _offset(saddle,-.19),3.72,W,.19)
        seat.printmark("C18 · 检修警示",(30.11,saddle(30.11,422.46),422.46),(1,.419,0),(0,-.1,1),.76,'ink','bus')
        g.plate("C18 · 胸骨侧壁",[(9.72,-38.24,383.93),(12.44,-40.06,391.05),(15.05,-38.52,403.61),
                (20.34,-32.57,401.52),(17.43,-31.21,394.12),(11.27,-31.34,383.93)],(-2.49,3.13,0),W,.28)
        slope=lambda x,z:-43.38+.50*(x-10)+.23*(z-398)
        g.panel("C18 · 前肋甲",[(9.49,398.09),(15.16,414.87),(21.9,413.41),(24.45,416.62),
                (32.63,414.71),(31.33,405.94),(23.54,400.35),(17.02,397.72)],slope,5.41,W,.37)
        g.panel("C18 · 外肋甲",[(32.93,414.66),(42.65,418.48),(43.81,415.32),(39,406.44),(31.63,405.95)],
                slope,7.13,P,.29)
        rim=[]
        for x,z,xb,yb,zb in ((17.02,397.72,16,-25.71,396.69),
                              (23.54,400.35,21.96,-20.21,401.33),
                              (31.33,405.94,31,-15.43,407.44)):
            y=slope(x,z)
            rim.append([(x,y,z),(xb,yb,zb),(xb,yb+1.03,zb+1.38),(x,y+1.03,z+1.38)])
        g.loft("C18 · 下回边",rim,P,.19)
        g.plate("C18 · 内肋折角",[(10.46,-43.52,398.05),(14.72,-39.47,414.83),(17.08,-36.93,397.66),
                (13.53,-36.92,391.48)],(0,3.72,.51),W,.27)
        g.plate("H14 · 侧导光区",[(39.79,-21.61,421.97),(47.75,-20.39,422.31),(44.44,-17.04,413.41),
                (39.03,-17.9,411.39)],(0,9.18,0),B,.31)
        g.side("C18 · 腋下回护",[(-23.2,417.35),(-20.1,424.18),(-12.6,422.61),(-13.2,414.46),
                (-18.3,406.14),(-24.3,405.78)],36.43,-7.75,W,.33)
        g.printmark("C18 · 对位",(19.54,slope(19.54,402.87),402.87),(0,.23,1),(-1,-.5,0),.88,'ink','tick')
        g.screw("C18 · 锁扣",(36.27,slope(36.27,408.28),408.28),(.5,-1,.23),.78,I,False)
        g.printmark("C18 · 提示",(36.53,-21.3,414.33),Y,Z,.86,'orange','key')
        for i in (1,3,5,8,10):
            v=profile[i]
            h.rod("H15 · 导光肋",(v[0]*.97,v[1]*.97,v[2]-.95),(v[0]*.97,v[1]*.97,v[2]+7.26),.65,.69,'deep',.07)
        # Stepped trapezoid side cutouts and their integral retaining tabs.
        h.panel("L1-5 · 腰底止挡",[(24.25,377.63),(26.7,381.28),(28.27,381.28),(29.37,377.63)],
                lambda x,z:-36.99+.368*(x-9)+.1*(z-376),1.68,'black',.21)
        h.panel("L1-5 · 下扣",[(25.67,377.39),(26.81,380.14),(27.94,380.14),(28.43,377.39)],
                lambda x,z:-37.24+.368*(x-9)+.1*(z-376),1.37,M,.12)
        h.box("H14 · 固定垫片",(13.51,-28.96,379.92),(3,2.46,7),'black',.14,(0,8,21))
        h.box("L1-5 · 侧腹挡边",(33.27,-8.68,383.05),(3.07,13.93,15.07),S,.26,(0,-9,0),1.13)
    # N18 release behind the sliding waist lock.
    lock=bust.sub("N18 · 腹部锁止片",(0,28.89,425.1),arc=(12.1,0,0),span=(.02,.89))
    lock.side("N18 · 锁柄",[(25.49,426.84),(29.59,426.2),(30.63,418.11),(24.68,394.08),(20.51,394.84),(23.33,414.05)],-5.13,10.26,S,.37)
    lock.box("N18 · 锁舌",(0,22.74,398.85),(10.74,5.58,6.88),M,.31,(-23,0,0))
    bust.axis("N18 · 锁轴",(0,28.61,424.29),-7.45,7.45,2.44,M,.18)
    for s in (1,-1):
        g=Frame(bust.p,s,bust.org)
        g.box("N20 · 锁耳",(7.29,28.53,423.19),(3.85,5.48,6.53),S,.19,cut=.7)


def build(R):
    body=Frame(R['body'])
    hips=Frame(R['hips'])
    A.section('02.1  /  胸架与颈托   ·   13–16','T1')
    _chassis(body)
    _neck(body)
    A.section('02.2  /  球舱与座椅   ·   13','T2')
    _capsule(body)
    A.section('02.3  /  中央舱门   ·   16','T3')
    _hatch(body)
    for s in (1,-1):
        side=_hx(s)
        A.section('02.4  /  肩座及胸甲.'+side+'   ·   14–15','T4.'+side)
        core=_shoulder(body,s)
        _vents(body,s,core)
    A.section('02.5  /  伸缩腰腹   ·   13–16','T5')
    _abdomen(body,hips)
    A.section('02.6  /  骨盆与中央锁   ·   27','T6')
    _pelvis(hips)
    _codpiece(hips)
    for s in (1,-1):
        side=_hx(s)
        A.section('02.7  /  前裙与侧裙.'+side+'   ·   28','T7.'+side)
        _apron(hips,s)
        _lateral(hips,s)
        A.section('02.8  /  后裙与翻翼.'+side+'   ·   28–29','T8.'+side)
        _rear(hips,s)


def _pelvis(base):
    """O7/O8 gear case and Q9 ball rail. Hip sockets stay with the legs."""
    f=base.sub("O7/8 · 髋部传动箱",(0,0,336))
    f.loft("O7/8 · 骨盆中壳",[_oct(12.51,22.14,3.67,-2.13,306.43),
           _oct(14.64,26.08,3.64,-2.4,313.17),_oct(14.63,30.02,4.37,-1.32,343.34),
           _oct(13.88,32.87,4.62,-1.13,363.61)],S,.35)
    f.box("O7/8 · 合模筋",(0,-2.61,306.26),(23.87,35.06,3.53),K,.26,cut=2.5)
    f.axis("O15 · 髋关节轴",(0,0,336),-38,38,5.81,M,.16,32)
    f.loft("Q9 · 六向法兰",[_oct(31.86,22.1,6,-2.31,357.42),
          _oct(43.76,23.36,6.89,-2.31,361.13),_oct(43.76,23.33,6.89,-2.31,369.33),
          _oct(34.32,20.77,6.93,-2.31,373.55)],S,.38)
    f.ring("Q9 · 腰座外圈",(0,-1.82,369.28),(0,-1.82,374.4),23.3,20.81,'black',.23,48)
    f.ring("Q9 · 腰座内圈",(0,-1.82,368.03),(0,-1.82,374.31),18.81,14.68,M,.16,36)
    f.axis("腰椎止动套",(0,-1.82,0),369,383.75,14.17,S,.26,32,None,Z)
    f.box("O12 · 连接器",(0,27.6,336.2),(16.1,9.61,34.4),K,.21,cut=1.2)
    for s in (-1,1):
        g=Frame(f.p,s,f.org)
        g.side("O7/8 · 检修肋板",[(-26,350),(-21.26,356.67),(24.81,357.26),(27.16,343.76),
               (25.5,319.73),(17.16,314.6),(-22.22,314.6)],14.2,2.33,'steel',.28)
        g.tube("Q24 · 传动盘",(0,0,336),15.9,18.36,17.72,6.15,M,.24,36)
        g.tube("POM10 · 齿轮衬圈",(0,0,336),17.8,18.7,13.74,7.31,'black',.16,36)
        g.tube("O17 · 锁止圈",(0,0,336),18.2,20.05,10.73,6.19,S,.24)
        # One continuous machined sector of shallow teeth.
        profile=[]
        for i in range(24):
            for d,r in ((-.45,17.56),(-.24,18.09),(.24,18.09),(.45,17.56)):
                a=radians(-13+(i+d)*8.85)
                profile.append((r*cos(a),336+r*sin(a)))
        profile.extend([ (14.73*cos(radians(a)),336+14.73*sin(radians(a))) for a in range(195,-17,-7) ])
        g.side("Q24 · 调节齿条",profile,16.21,1.9,'steel',.057)
        for i in range(5):
            g.tube("O15 · 防滑槽",(0,0,336),19.86+3.47*i,21.52+3.47*i,5.97,5.33,K,.095)
        for y,z in ((-22.3,325.1),(21.76,344.44),(-18.44,354.15)):
            g.screw("固定螺冒",(16.55,y,z),X,1.33,I,True)
        for code,a,b in (
           ("前",(25.61,-13.5,363.1),(32.25,-31.88,363.88)),
           ("侧",(37.43,-3.5,365.1),(52.17,-3.5,364.85)),
           ("后",(30.73,15.71,364.9),(33.27,26.44,365.3))):
            g.cyl("Q9 · "+code+"铰栓",a,b,3.61,S,.19,16,2.87)
            g.ball("Q9 · "+code+"球扣",b,4.48,M)
            g.ring("Q9 · "+code+"隔振圈",V(a).lerp(V(b),.46),V(a).lerp(V(b),.69),4.23,2.97,K,.18,20)
        for h in range(3):
            g.line("驱动线 · 腰带",[(9.91+1.44*h,22.15,365.07),(23.7+h,22.66,361.6),(38.72+h,20.1,360.35),(47.5+h,11.63,360.03),(52.51,.51,361.2+h)],.52,'rubber',8)
        g.rod("前裙滑轨支座",(30.22,-15.93,362.53),(25.34,-26.19,351.4),5.1,3.13,'steel',.32)
        g.box("O12 · 背锁座",(8.81,28.6,339.1),(5.91,8.42,40.02),S,.31,cut=1.1)


def _codpiece(base):
    f=base.sub("D1/D3 · 腰中锁",(0,-36,342))
    f.side("O16 · 中央承载架",[(-24.8,369.86),(-34.08,373.43),(-42.72,369.99),
           (-44.28,359.62),(-38.1,347.57),(-39.79,323.23),(-45.61,312.37),
           (-42.79,305.5),(-27.36,305.25),(-24.76,314.36)],-11.31,22.62,'steel',.35)
    f.axis("D2 · 上盖转轴",(0,-41.01,376),-11.91,11.91,2.39,M,.24,20)
    f.axis("D3 · 下盖转轴",(0,-40,307),-12.5,12.5,2.19,M,.18,20)
    for s in (1,-1):
        g=Frame(f.p,s,f.org)
        g.side("O16 · 侧枢支片",[(-31.31,363.12),(-37.44,377.46),(-41.27,378.49),(-43.81,375.55),
               (-39,361.72)],8.29,2.85,S,.29)
        g.side("O16 · 侧导边",[(-42.31,313),(-40.54,324),(-39,345.31),(-42.03,352),(-37.41,354.31),
               (-34.5,332.4),(-36.29,311.83)],10.48,1.29,K,.17)
        g.screw("O16 · 上枢",(11.89,-41.01,376),X,1.13,S)
        g.screw("O16 · 下枢",(12.44,-40,307),X,1.24,S)
    core=f.sub("H19-20 · 腰部光脊",(0,-49.94,351.54),closed=(0,17.93,-.26),turn=(-6,0,0),span=(.25,.69))
    # The sloping leading edge is a distinct pentagonal optic, not a luminous cuboid.
    def rim(z,y,w,b):
        return _mirror([(.25,y,z),(w-.98,y+2.13,z),(w,y+3.65,z),(w,b,z)])
    core.loft("H19/20 · 中脊",[
      rim(332.06,-72.01,7.49,-56.21),rim(340.51,-73.74,8.22,-54.15),
      rim(353.7,-65.84,8.61,-48.26),rim(366.6,-60.75,8.25,-43.63)],B,.22)
    core.loft("H23 · 后部导光槽",[_oct(8.69,6.61,1.64,-54,335.06),
          _oct(9.51,6.02,1.37,-49.36,352.76),_oct(9.01,4.49,1.36,-46.82,364.22)],'navy',.21)
    for s in (-1,1):
        g=Frame(core.p,s,core.org)
        for j,(z,y,top_z,top_y) in enumerate(((333.31,-72.6,340.17,-74.05),
                                           (340.59,-74.08,353.37,-66.44),
                                           (353.93,-66.18,365.32,-61.6))):
            slope=(top_y-y)/(top_z-z)
            surf=lambda x,zp:y+.276*(x-.27)+slope*(zp-z)
            g.panel("H23 · 面棱",[(.27,z),(.27,top_z),(7.24,top_z),(7.24,z)],
                    surf,1.74,G,.11)
            g.panel("H23 · 凹槽",[(5.54,z+.19),(6.29,z+.19),(6.29,top_z-.2),(5.54,top_z-.2)],
                    _offset(surf,-.097),.23,B,.043)
            g.panel("H23 · 光芯",[(.86,z+.48),(1.16,z+.48),(1.16,top_z-.81),(.86,top_z-.81)],
                    _offset(surf,-.09),.36,'glow',.036)
            g.panel("H23 · 斜面刻痕",[(2.27,z+1.74),(5.03,z+2.54),(5.12,z+2.85),(2.24,z+2.03)],
                    _offset(surf,-.079),.22,'azure',.036)
        for j in range(4):
            g.box("H20 · 侧光导轨",(8.12,-60.33+j*2.39,340+5.72*j),(1.06,9.71,4.84),G,.21,(-23,0,0))
    top=f.sub("D2 · 中央上舌",(0,-41.01,376),turn=(33.37,0,0),closed=(0,-2.1,-2.03),span=(.1,.49),arc=(-4,0,0))
    top.loft("D2 · 机首翻盖",[
         _mirror([(6.22,-68.6,365.13),(7.71,-67.75,365.13),(8.64,-60,365.13)]),
         _mirror([(5.74,-70.04,367.23),(7.59,-68.72,367.23),(8.49,-56.39,367.23)]),
         _mirror([(6.36,-68.9,370.27),(8.32,-67.91,370.27),(9.54,-42.55,370.27)]),
         _mirror([(8.04,-49.15,377.47),(9.14,-48.81,377.47),(11.6,-40.49,377.47)])],W,.37)
    top.side("D2 · 上端外腰封",[(-48.21,377.33),(-41.02,377.76),(-33.91,373.22),(-35.67,367.34),
             (-48.8,369.39)],-10.93,21.86,P,.34)
    for s in (1,-1):
        g=Frame(top.p,s,top.org)
        g.side("D2 · 导向耳", [(-57.2,373.91),(-47.45,377.73),(-35.72,371.81),(-35.09,360.42),
               (-43.08,358.31),(-51.14,361.23)],8.69,3.46,P,.33)
        g.side("D2 · 锁舌衬片",[(-57.58,369.83),(-42.67,362.14),(-42.58,360.75),(-54.1,364.28)],8.13,1,S,.16)
    low=f.sub("D1/D3 · 下护舌",(0,-40,307),turn=(-24.31,0,0),span=(.03,.42),arc=(2,0,0))
    low.loft("D3 · 腰锁护面",[
       _mirror([(8.52,-45.17,306.1),(10.84,-43.56,306.1),(11.74,-37.09,306.1)]),
       _mirror([(8.85,-55.82,313.83),(10.84,-54.06,313.83),(11.96,-40.43,313.83)]),
       _mirror([(9.03,-77.66,331.21),(10.79,-75.93,331.21),(11.92,-53.17,331.21)]),
       _mirror([(8.64,-79.22,338.06),(10.67,-77.14,338.06),(11.53,-74.61,338.06)])],W,.39)
    low.side("D3 · 锁舌底档",[(-76.1,337.17),(-73.28,337.5),(-69.17,331.88),(-57.34,316.03),
             (-61,317.51),(-72.11,332.03)],-8.46,16.92,'steel',.16)
    low.box("O16 · 安全舌",(0,-51.13,309.21),(12.39,9.43,10.18),P,.44,(24,0,0),.87)
    low.box("O16 · 锁止缝",(0,-57.43,314.15),(11.47,1.48,.92),K,.14,(-39,0,0))
    for s in (1,-1):
        g=Frame(low.p,s,low.org)
        g.side("D1 · 下护翼",[(-79.18,339.85),(-72.03,341.21),(-66.55,346.8),
               (-54.1,337.69),(-50.64,328.06),(-55.38,313.79),(-75.88,330.61)],8.63,3.63,W,.31)
        g.side("D1 · 下护翼内衬",[(-75.53,338.26),(-66.62,344.91),(-54.42,336.07),(-55.94,332.1)],
                8.14,1.06,I,.17)
        g.printmark("D1 · 检查位",(12.27,-70.67,336.56),(0,.6,.8),(0,-.8,.6),.94,'red','loop')
        g.screw("D1 · 驱动锁孔",(12.18,-55.71,325.69),X,.72,I,False)
    f.box("O12 · 后盖",(0,33,337),(24.4,11.84,66),W,.61,(8,0,0),2.45)
    f.box("D3 · 背部固定",(0,33.09,359.47),(17.9,9.91,23.25),P,.41,(8,0,0),2.06)
    f.box("O12 · 拉手",(0,39.02,365.44),(4.5,3.48,7.5),I,.27,(8,0,0))


def _apron(base,s):
    """Stepped front skirts. B12/B13 travel on a diagonal guide above H17/H18."""
    f=Frame(base.p,s,base.org)
    lab=_hx(s)
    g=f.sub("O3/4 · 前裙总成."+lab,(32.25,-31.88,363.88))
    surf=lambda x,z:-40.56+.21*(x-20)+.275*(z-370)
    u=(1,.21,0)
    v=(0,.275,1)
    shell=[(15.56,368.54),(18,370.67),(45.78,376.78),(49.36,375.01),(54.9,346.36),
           (53.51,330.04),(20.81,310.74),(16.44,318.4)]
    g.panel("O3/4 · 前裙承载板",shell,_offset(surf,4.28),4.02,'steel',.38)
    g.panel("O3/4 · 内框",[(16.69,365.39),(43.91,371.66),(47.15,369.72),(54.33,341.68),
            (53.36,331.53),(21.11,312.86),(17.74,318.37)],_offset(surf,8.01),1.47,'black',.22)
    g.ring("O3/4 · 关节套",(32.25,-34.1,363.88),(32.25,-29.16,363.88),5.66,3.63,S,.26)
    # Armour core has a two-stage inner grid with an independent lower extension.
    window=[(17.04,322.08),(18.93,312.57),(21.43,310.96),(52.82,330.88),
            (54.64,351.33),(47.44,363.47),(23,352.14)]
    glass=_offset(surf,1.22)
    g.panel("H17/18 · 前裙蓝窗",window,glass,3.97,B,.29)
    right=lambda x,z:x-.21*(z-318)
    for j in range(6):
        lo=14.6+6.45*j
        obj=_facet(window,right,lo+.18,lo+6.16)
        if len(obj)>2: g.panel("H17/18 · 晶片",obj,_offset(surf,.76),1.26,G,.13)
        stripe=_facet(window,right,lo-.16,lo+.12)
        if len(stripe)>2:
            g.panel("H17/18 · 晶片分隔筋",stripe,_offset(surf,.58),1.82,B,.063)
        lit=_facet(window,right,lo+.53,lo+.87)
        if len(lit)>2:
            g.panel("前裙 · 折射线",lit,_offset(surf,.59),.84,'azure',.039)
        for a in (313.31,317.78,326.32):
            m=_facet(obj,lambda x,z:z-.64*(x-21),a,a+.42)
            if len(m)>2 and abs(sum(x*w-h*z for (x,z),(h,w) in zip(m,m[1:]+m[:1])))>.6:
                g.panel("H17/18 · 细纹",m,_offset(surf,.61),.66,B if a<314 else 'azure',.036)
    extra=[(18.61,319.77),(53.46,340.99),(53.29,328.84),(21.98,307.49),(19.33,312.62)]
    g.panel("H3/4 · 下滑光脊",extra,_offset(surf,2.33),2.36,B,.19)
    for j in range(5):
        tile=_facet(extra,lambda x,z:x-.05*z,-.85+7.41*j,6.13+7.41*j)
        if len(tile)>2:g.panel("H3/4 · 二级晶格",tile,_offset(surf,1.87),1.11,G,.087 if j!=1 else .026)
    # Ball-hung main fixed member.
    g.panel("C7/8 · 裙甲基面",[(15.2,367.51),(17.13,370.43),(44.7,376.33),(45.81,375.13),
          (42.74,362.98),(22.42,350.98),(18.41,318.85),(16.16,320.77)],surf,5.41,W,.38)
    g.panel("C7/8 · 裙甲外肋",[(45.11,376.12),(48.65,375.43),(54.98,349.66),(54.54,326.17),
          (51.79,329.29),(47.13,354.28),(42.93,362.82)],_offset(surf,.39),5.63,P,.27)
    g.panel("C7/8 · 翻边",[(22.43,350.88),(29.84,355.02),(29.37,350.69),(22.43,346.97)],
            _offset(surf,.08),2.81,P,.19)
    g.panel("C7/8 · 内缘倒角",[(15.09,367.6),(16.48,320.85),(14.24,319.63),(13.52,366.29)],
            _offset(surf,.94),5.72,P,.23)
    g.printmark("C7/8 · 固定座",(39.87,surf(39.87,372.23),372.23),(1,.37,.58),(0,.275,1),1.02,'ink','tick')
    g.printmark("C7/8 · 导路",(22.98,surf(22.98,354.61),354.61),u,v,.71,'ink','brkt')
    g.screw("O3/4 · 下锁",(40.57,surf(40.57,329.97)+8.81,329.97),(-.21,1,-.275),1.01,M)
    # Real offset slide concealed by the outer leaf in both positions.
    g.rod("Q25 · 斜导轨",(26.84,surf(26.84,340.41)+1.87,340.41),
          (43.17,surf(43.17,357.27)+1.87,357.27),4.47,2.01,'navy',.21)
    g.rod("Q25 · 导槽芯",(27.4,surf(27.4,341.1)+.87,341.1),(42.5,surf(42.5,356.65)+.87,356.65),
          2.42,1.17,B,.15)
    # Outer blade travels in its own plane. Its projecting top ear is part of the same cam.
    q=g.sub("B12/13 · 前裙斜升."+lab,(39,surf(39,353),353),closed=(-8.91,-4.41,-9.1),
            via=(0,-1.19,0),span=(.33,.83))
    q.panel("Q25 · 斜滑块",[(32.74,345.53),(39.29,352.26),(43.55,351.8),(35.31,342.95)],
            _offset(surf,-1.22),3.71,'steel',.18)
    primary=lambda x,z:surf(x,z)-2.69
    crease=lambda x:.655*x+318.57
    lower=lambda x,z:primary(x,z)-.124*(z-crease(x))
    outer=lambda x,z:primary(x,z)+.084*(x-44.64-.19*(z-347.84))
    q.panel("B12/13 · 上滑甲内面",[(27.83,crease(27.83)),(31.06,359.53),(49.03,369.66),
            (44.64,crease(44.64))],primary,1.81,W,.25)
    q.panel("B12/13 · 升甲外面",[(44.79,crease(44.79)),(49.32,370.02),(57.13,374.59),
            (63.53,377.92),(67.22,crease(67.22))],outer,1.73,W,.22)
    q.panel("B12/13 · 上角耳",[(49.41,370.33),(53.74,391.16),(54.79,392.02),(57.36,391.75),
            (63.22,378.1)],outer,1.73,P,.19)
    q.panel("B12/13 · 下折面",[(27.84,crease(27.84)-.06),(44.77,crease(44.77)-.06),
            (54.59,342.84),(31.38,328.13)],lower,1.5,P,.27)
    q.plate("B12/13 · 外沿折面",[(44.87,outer(44.87,crease(44.87)),crease(44.87)),
            (66.92,outer(66.92,crease(66.92)),crease(66.92)),(59.36,outer(59.36,351.1)-.87,351.1),
            (54.72,lower(54.72,342.91),342.91)],(0,1.41,0),P,.22)
    q.screw("B12/13 · 圆形止挡",(63.01,outer(63.01,364.77),364.77),(.4,-1,.239),1.43,I,False)
    q.printmark("B12/13 · 警示",(33.31,primary(33.31,344.52),344.52),u,v,1.18,'red','loop')
    q.printmark("B12/13 · 警示",(55.92,outer(55.92,386.81),386.81),(1,.383,-.17),(0,.24,1),.9,'red','key')
    q.label("B12/13 · 边标",(55.98,outer(55.98,384.74),384.74),(1,.398,0),(0,.24,1),"LOCK",1.22,'ink')
    # Hidden return of the raised panel. It closes the outer triangle when
    # the skirt is down and becomes the pale rim above the D-mode waist slot.
    q.panel("B12/13 · 折返翼",[(51.43,340.38),(54.66,342.52),(59.4,350.85),(61.53,350.44),
            (61.77,346.94),(52.04,340.08)],_offset(surf,-1.38),1.32,P,.19)
    # Sliding lower border. The blue substrate behind it remains present at every setting.
    trim=g.sub("C9/10 · 前裙二级下滑."+lab,(36,-44,315),closed=(0,2,7.26),span=(.41,.84),
               extra=(.68,-2.69,-9.84),phase=(.29,.87))
    border=lambda x,z:surf(x,z)-1.57
    trim.panel("C9/10 · 防撞下缘",[(15.03,318.11),(18.8,320.3),(22.16,311.15),
               (52.71,331.62),(52.18,336.4),(55.43,339.28),(57.76,322.47),
               (22.06,298.11),(20.42,298.1)],border,1.98,W,.31)
    trim.panel("C9/10 · 折面",[(21.28,310.49),(52.73,331.4),(52.51,326.73),(20.25,305.07)],
               lambda x,z:border(x,z)-.06+.128*(z-.664*x-296.58),1.18,P,.15)
    trim.printmark("C9/10 · 止动位",(17.7,border(17.7,317.14),317.14),u,v,.56,'red','key')


def _lateral(base,s):
    """G4 and G8 flank plates interlock over J14, with a separate central tongue."""
    g=Frame(base.p,s,base.org).sub("Q22/23 · 侧裙总成."+_hx(s),(52.17,-3.5,364.85))
    out=lambda y,z:57.72+.344*(365-z)
    def off(delta):
        return lambda y,z:out(y,z)+delta
    g.side("Q23 · 侧裙内板",[(-16.27,375.46),(8.17,375.53),(17.83,347.74),(12.28,321.04),
          (8.6,318.3),(-15,318.3),(-24.85,337.49),(-22.3,352.19)],off(-3.41),-1.12,S,.17)
    g.side("Q22 · 侧裙外框",[(-18,368),(10,368),(18,343),(14,327),(8,325),
          (8,344),(-14,344),(-17,322),(-22,326),(-25,341)],off(-3.27),-1.38,K,.22)
    g.side("J14 · 蓝色V窗",[(-17.22,368.88),(10.91,368.79),(15.84,351.32),(1.16,339.65),
           (1.16,321.12),(-7.1,321.12),(-7.1,339.01),(-22.19,350.09)],off(-1.28),-3.51,B,.25)
    for j,p in enumerate((
        [(-17.23,367.82),(-12.28,363.36),(-15.33,346.88),(-21.78,350.7)],
        [(-11.94,363.02),(-5.63,358.4),(-5.74,340.09),(-14.93,346.67)],
        [(-.69,358.41),(6.22,363.42),(8.96,346.58),(-.69,340.11)],
        [(6.51,363.82),(10.45,367.75),(15.2,351.21),(9.34,346.73)])):
        g.side("J14 · 侧窗分片",p,off(-.91),-1.74,G,.17)
    g.side("J14 · 中光竖槽",[(-5.7,338.26),(-.59,338.26),(-.59,324.37),(-5.7,324.37)],off(-.68),-2.33,G,.16)
    g.side("J14 · 竖槽内芯",[(-4,335.31),(-2.53,335.31),(-2.53,325.41),(-4,325.41)],off(-.56),-.7,'glow',.1)
    g.side("G4 · 侧甲冠",[(-22.14,350.37),(-16.14,376.39),(-10.22,376.39),(-9.47,374.61),
           (2.55,374.61),(3.02,376.39),(9.94,376.39),(17.35,349.27),(15.18,348.68),
           (10.11,366.94),(-.84,358.38),(-5.68,358.38),(-16.69,366.54),(-20.39,349.28)],out,-5.02,W,.3)
    g.side("G4 · 上插舌",[(-5.46,358.67),(-.92,358.67),(-.92,340.91),(-5.46,340.91)],off(-.33),-2.44,P,.17)
    for z in (355.39,351.17,342.39):
        g.line("G4 · 读数缝",[(out(y,z)-.22,y,z) for y in (-5.12,-1.16)],.098,'ink')
    g.printmark("G4 · 操纵警示",(out(-3.49,371.19),-3.49,371.19),Y,(-.344,0,1),1.63,'red','key')
    g.label("G4 · 警示位",(out(-3.49,368.55),-3.49,368.55),Y,(-.344,0,1),"SLIDE TO RELEASE",1.36,'ink')
    g.printmark("G4 · 警戒带",(out(-3.49,366.96),-3.49,366.96),Y,(-.344,0,1),1.55,'ink','bus')
    leaf=g.sub("G8 · 侧裙光窗滑盖."+_hx(s),(70,-4,335),closed=(-5.36,0,15.58),via=(1.21,0,0),span=(.33,.81),
               extra=(2.22,0,-6.48),phase=(.21,.81))
    leaf.side("G8 · 侧下甲",[(-21.41,337.47),(-18.02,350.18),(-5.4,340.79),(-5.4,322.81),(-.86,322.81),
            (-.86,340.79),(11.62,350.18),(15.46,337.47),(8.54,312.81),(-14.59,312.81)],
            out,-4.37,W,.35)
    leaf.side("G8 · 底端斜切", [(-14.59,312.61),(8.54,312.61),(9.16,301.12),(-15.51,301.12)],
              lambda y,z:out(y,z)+.129*(z-312.6),-4.28,P,.27)
    leaf.side("G8 · 靴缘", [(-15.4,303.37),(9.44,303.37),(9.31,300.83),(-15.58,300.83)],
              off(-1.36),-4,W,.18)
    for j in (-1,1):
        def ref(poly):
            return [(-3.19+j*y,z) for y,z in poly]
        leaf.side("G8 · 分流耳",ref([(16.31,344.47),(23.45,341.96),(24.96,331.73),(20.41,305.19),(14.1,302.18),(11.64,311)]),off(-.86),-4.39,P,.26)
        leaf.side("T20/21 · 侧板密封",ref([(16.11,336.7),(22.26,335.51),(19.73,307.91),(13.31,307.13),(12.3,310.74)]),off(-.33),-2.81,'black',.19)
        leaf.side("T20/21 · 深灰隔热片",ref([(16.49,334.21),(21.05,333.44),(18.97,310.19),(14.46,309.89),(13.4,311.59)]),off(-.18),-1.34,S,.18)
        # The angled end returns remain readable from the front and rear as
        # well as in the side view. Each louvre is seated in a recessed frame.
        def lip(t,z,depth=0.):
            return (out(0,z)-6.55+6.64*t+.49*depth,-3.19+j*(27.95-6.81*t+depth),z)
        def flange(name,profile,di,thick,mat,bevel):
            return leaf.plate(name,[lip(t,z,di) for t,z in profile],(-thick*.62,-thick*j,0),mat,bevel)
        flange("G8 · 护耳折边",[(.03,343.05),(.45,347.19),(.97,344.54),(1,306.49),
                (.73,303.12),(.18,305.46),(.04,309.44)],-.6,1.74,W,.28)
        flange("T20/21 · 侧窗翻沿",[(.17,331.27),(.88,334.62),(.89,308.43),(.65,306.91),(.18,309.09)],-.39,1.1,K,.14)
        flange("T20/21 · 棱面塞片",[(.26,329.91),(.79,332.85),(.79,309.49),(.61,308.7),(.28,310.05)],-.23,.81,S,.16)
        for ii in range(3):
            a=314.71+ii*5.31
            flange("T20/21 · 排风叶片",[(.31,a),(.75,a+1.61),(.74,a+2.01),(.31,a+.4)],-.064,.61,K,.055)
        flange("G8 · 激活区",[(.1,337.54),(.9,340.44),(.88,344.32),(.32,345.51),(.11,344.24)],-.36,.87,B,.17)
        flange("G8 · 导光凹面",[(.26,339.14),(.74,340.97),(.75,343.59),(.32,344.55),(.21,343.93)],-.26,.61,G,.12)
        leaf.side("G8 · 榫位",ref([(7.38,313.11),(7.61,316.25),(8.92,316.25),(8.74,313.11)]),off(.035),-.86,'ink',.09)


def _rear(base,s):
    """Large rear fins hinge up. The lower slide reveals the recessed cowls."""
    lab=_hx(s)
    g=Frame(base.p,s,base.org).sub("O10/11 · 后裙总成."+lab,(33.27,26.44,365.3))
    finish=lambda x,z:38.89+.116*(x-23)-.384*(z-300)
    upper=lambda x,z:32.53+.912*(375-z)-.18*(x-32)
    ax=(0,32.17,376.11)
    wing=lambda x,z:26.71+.071*(x-22)-.212*(z-340)
    # Split side rails leave the centre of the skirt open for the moving cowls.
    g.panel("O10/11 · 后裙内梁",[(13.93,369),(17.1,372.22),(23.54,373.19),
            (22.11,352.75),(21.44,321.4),(18.43,314.38),(16.72,328.13)],
            wing,-3.64,S,.34)
    g.panel("O10/11 · 后裙外梁",[(44.31,378.84),(52.68,375.69),(57,342.86),
            (49.81,325.67),(44.21,318.66),(45.39,343.44)],
            wing,-3.68,S,.34)
    g.rod("O10/11 · 顶部连杆",(32.63,24.56,364.98),(32.65,31.01,375.37),7.67,6.46,M,.38)
    g.axis("C11/12 · 铰链固定轴",ax,19.2,41.54,2.91,S,.17)
    g.tube("C11/12 · 轴套",ax,23.71,38.01,4.37,2.97,P,.29)
    for j in (25,40.14):
        g.cyl("C11/12 · 伸缩杆",(j,26.43,374.32),(j,39.76,374.32),1.67,M,.15,20)
        g.ring("C11/12 · 导槽",(j,24.67,374.32),(j,32.43,374.32),2.39,1.74,S,.16,20)
    for j,web in enumerate((
      [(17.44,369.3),(24.38,374.2),(23.05,352.62),(20.16,321.72),(19.59,308.74),(18.56,309.4)],
      [(42.16,373.91),(48.13,376.22),(55.82,345.54),(46.57,322.57),(44.79,319.83),(44.47,345.09)])):
        g.panel("H10/11 · 后裙内衬",web,_offset(wing,.5),-3.1,B,.26)
        g.panel("H10/11 · 光导条",web,_offset(wing,.88),-.81,G,.14)
    g.panel("C5/6 · 支梁",[(13.62,368.65),(18.43,370.45),(20.89,313.53),
            (20.65,307.47),(18.76,310.63)],_offset(wing,2.13),-5.24,W,.26)
    g.panel("C1/2 · 翻翼下壳",[ (43.61,378.98),(49.34,382.05),(54.37,377.72),(60.68,356.27),
            (57.32,349.27),(47.16,350.86),(41.78,362.52)],_offset(wing,4.32),-6.37,P,.34)
    g.box("O13/14 · 阻尼座",(33.69,22.17,363.62),(12.39,17.5,17.49),'steel',.44,(-12,1,5),2.47)
    # Recessed nozzles with an open ceramic liner, not capped cylinders.
    fin=g.sub("C11/12 · 后裙上翻."+lab,(32.1,32.17,376.11),turn=(-26.51,0,0),
              closed=(0,6.43,-.29),span=(.48,.94),arc=(3.26,0,0))
    a=V((32.28,31.18,357.47))
    n=V((.019,.535,-.845)).normalized()
    fixed=g
    g=fin
    g.axis("H21/22 · 导入段",a,-3.75,15.88,5.21,B,.19,24,8.26,n)
    g.tube("H21/22 · 蓝环",a,8.29,10.96,7.49,6.4,G,.16,32,n)
    g.tube("Q21 · 隔热环",a,14.64,18.11,9.61,7.26,S,.16,32,n)
    g.axis("Q21 · 喉部",a,15.92,18.66,8.19,K,.12,24,None,n)
    g.tube("Q3 · 鳞环",a,17.25,22.79,9.34,7.37,'black',.16,32,n)
    g.tube("Q3 · 鳞环",a,22.29,26,10.01,7.94,S,.13,32,n)
    g.tube("Q3 · 鳞环",a,25.73,29.73,10.78,8.92,'black',.18,32,n)
    g.tube("Q3 · 出气口",a,29.29,34.16,11.44,9.87,'steel',.18,32,n)
    g.tube("G5 · 陶瓷内衬",a,27.12,34.07,10.12,8.61,W,.14,32,n)
    g.tube("G5 · 口沿",a,33.71,34.44,10.71,9.15,I,.11,32,n)
    g.tube("Q21 · 热区",a,18.44,21.61,7.22,5.67,'steel',.09,32,n)
    g.tube("Q21 · 内圈",a,18.64,19.78,5.2,4.43,'deep',.1,24,n)
    g=fixed
    # Lower shield runs on a diagonal secondary slot; its profile continues behind the thigh.
    lower=g.sub("C1/2 · 后裙二级滑片."+lab,(31.8,34.6,313),closed=(0,-2.48,6.47),span=(.16,.63),
            extra=(0,3.02,-8.21),phase=(.17,.83))
    lower.panel("H10/11 · 显露面",[(20.32,309.31),(21.73,315.6),(46.86,322.78),(46.7,312.43),
            (30.41,293.5),(23.74,292.36)],finish,-4.58,B,.24)
    for i,poly in enumerate((
        [(22.26,315.64),(28.23,317.12),(31.42,306.23),(24.24,302.31)],
        [(28.6,317.27),(36.63,319.41),(41.13,311.51),(34.17,305.41),(31.93,306.17)],
        [(36.97,319.77),(46,322.07),(45.44,313.62),(41.42,311.87)])):
        lower.panel("H10/11 · 后窗晶体",poly,_offset(finish,.54),-1.67,G,.12)
    lower.panel("C1/2 · 反翼",[(20.13,307.27),(23.58,306.59),(33.83,305.39),(46.59,312.52),
             (49.06,290.39),(23.52,271.32)],_offset(finish,1.49),-6.16,W,.39)
    lower.panel("C1/2 · 缘板",[(23.49,271.16),(49,290.23),(49.15,293.67),(21.24,278.12)],
                _offset(finish,1.58),-1.12,P,.24)
    lower.panel("C1/2 · 接缝",[(23.1,304.95),(46.18,313.09),(47.11,305.77),(22.51,291.64)],
                _offset(finish,1.67),-.55,P,.14)
    lower.panel("C5/6 · 侧口边",[(18.41,319.68),(21.17,319.8),(23.87,270.92),(21.01,273.88)],
                _offset(finish,1.48),-6.89,P,.19)
    lower.panel("C5/6 · 内侧缘",[(46.09,327.86),(48.3,327.09),(49.68,292.35),(47.41,293.71)],
                _offset(finish,1.28),-6.12,W,.19)
    # A single mitred narrow strip avoids overlapping tubular corners.
    path=[V(p) for p in ((30.28,276.31),(30.71,278.56),(44.86,288.84),(45.15,287.46))]
    normals=[]
    for p,q in zip(path,path[1:]):
        d=(q-p).normalized()
        normals.append(V((-d.y,d.x)))
    offsets=[normals[0]*.131]
    for a,b in zip(normals,normals[1:]):
        m=(a+b).normalized()
        offsets.append(m*(.131/m.dot(a)))
    offsets.append(normals[-1]*.131)
    strip=[p+d for p,d in zip(path,offsets)]+list(reversed([p-d for p,d in zip(path,offsets)]))
    lower.panel("C1/2 · 装配缝",strip,_offset(finish,1.636),-.223,'ink',.027)
    flank=g.sub("T22 · 后裙侧锁."+lab,(52.24,27.06,342.17),closed=(-1.9,0,2.63),span=(.42,.87))
    flank.panel("C1/2 · 后侧锁甲",[(46.7,373.31),(57.32,367.59),(61.56,345.05),
                (60.42,318.36),(48.92,314.11),(46.06,332.36)],_offset(wing,5.67),-5.18,P,.26)
    flank.panel("T22 · 排气孔",[(46.14,332.07),(57.73,338.76),(58.12,334.24),(46.96,327.56)],
                _offset(wing,5.81),-1.72,K,.19)
    flank.panel("T9 · 排气孔内板",[(47.1,331.86),(57.24,337.85),(57.32,335.36),(47.56,329.52)],
                _offset(wing,5.92),-1.51,S,.13)
    flank.printmark("后裙 · 注意",(50.97,wing(50.97,355.88)+5.7,355.88),(-1,-.09,0),(0,-.213,1),1.07,'red')
    # The white rear fairing swings from a sloped back to a nearly level tailplane.
    fin.panel("C11/12 · 背裙上甲",[(12.67,370.61),(43.69,378.91),(47.07,362.17),
             (46.33,357.09),(16.29,340.38)],upper,-3.72,W,.39)
    fin.panel("C11/12 · 背裙下甲",[(16.31,340.11),(46.42,356.82),(55.16,334.28),
             (19.38,313.38)],upper,-3.83,W,.37)
    fin.panel("内锁接口",[(17.85,339.32),(17.56,341.58),(45.99,357.3),(46.49,355.05)],
              _offset(upper,-.52),-1.29,'ink',.09)
    fin.panel("C11/12 · 翼根斜面",[(23.24,372.64),(43.8,378.26),(46.18,363.95),
             (42.35,361.39),(37,361.41)],_offset(upper,1.13),-3.4,P,.36)
    fin.panel("C11/12 · 翼根压条",[(24.65,372.25),(26.12,367.68),(43.01,372.4),
               (42.18,377.63)],_offset(upper,1.93),-2.41,I,.24)
    fin.rod("C11/12 · 翼根凸耳",(25.22,upper(25.22,372.12)+1.54,372.12),
            (41.29,upper(41.29,376.75)+1.53,376.75),2.35,3.14,W,.28)
    fin.printmark("C11 · 安全位",(16.64,upper(16.64,368.99),368.99),(-1,.241,0),(0,-.941,1),.99,'ink','tick')
    fin.printmark("C11 · 警示",(40.85,upper(40.85,367.08)+1.14,367.08),(-1,.241,0),(0,-.941,1),1.15,'red')
    fin.printmark("C11 · 下标",(47.94,upper(47.94,334.18),334.18),(-1,.241,0),(0,-.941,1),1.01,'ink','tick')
    fin.label("C11 · 维护铭记",(39.42,upper(39.42,349.44),349.44),(-1,.72,-.51),(0,-.941,1),"SERVICE   /   KEEP CLEAR",1.12,'ink')
    fin.printmark("C11 · 维护条",(39.42,upper(39.42,347.81),347.81),(-1,.72,-.51),(0,-.941,1),1.63,'ink','bus')
