"""PG 1/60 RX-0 Perfectibility: 03 / arm units.
Geometry in plate 37 coordinates. All poses share the same transformable parts.
Local positive u is outboard on both sides. Forearm ATTACHMENTS are purely
decorative reproductions of the fictional plastic kit's nonfunctional exterior.
"""
from math import pi, cos, sin, atan2, radians, degrees, hypot
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import atelier as A

O=(0,0,0)
def _v(d,x,z):
    return d(x,z) if callable(d) else d
def _plus(d,t):
    return (lambda x,z:d(x,z)+t) if callable(d) else d+t

class Frame:
    # Absolute drafting coordinates make paired hinged panels easy to register.
    def __init__(self,o,s,b=O):
        self.o,self.s,self.b=o,s,b
    def loc(self,v):
        x,y,z=v; bx,by,bz=self.b
        return ((x-bx)*self.s,y-by,z-bz)
    def delta(self,v): return (self.s*v[0],v[1],v[2])
    def angles(self,v): return (v[0],self.s*v[1],self.s*v[2])
    def branch(self,n,at,rot=O,*,reset=False,**motion):
        obj=A.group(n,self.o,self.loc(at),self.angles(rot))
        if motion:
            for k in ('closed','via','extra'):
                if k in motion:motion[k]=self.delta(motion[k])
            for k in ('turn','arc','spin'):
                if k in motion:motion[k]=self.angles(motion[k])
            A.motion(obj,**motion)
        return Frame(obj,self.s,O if reset else at)
    def box(self,n,c,size,mat='white',b=.3,rot=O,cut=0):
        return A.box(n,self.o,self.loc(c),size,mat,b,self.angles(rot),cut)
    def loft(self,n,rings,mat='white',b=.28):
        return A.loft(n,self.o,[[self.loc(v) for v in ring] for ring in rings],mat,b)
    def sheet(self,n,pts,thick,mat='white',b=.28):
        return A.plate(n,self.o,[self.loc(v) for v in pts],self.delta(thick),mat,b)
    def plate(self,n,poly,q,d,t,mat='white',b=.28):
        return self.sheet(n,[(x,q*_v(d,x,z),z) for x,z in poly],(0,-q*t,0),mat,b)
    def side(self,n,poly,x,t,mat='white',b=.28):
        return self.sheet(n,[(x,y,z) for y,z in poly],(t,0,0),mat,b)
    def top(self,n,poly,z,t,mat='white',b=.28):
        return self.sheet(n,[(x,y,z) for x,y in poly],(0,0,t),mat,b)
    def column(self,n,sections,mat='white',b=.32):
        rings=[[(x+dx,y+dy,z) for dx,dy in A.rect(w,d,cut)] for x,y,z,w,d,cut in sections]
        return self.loft(n,rings,mat,b)
    def cyl(self,n,a,c,r,mat='steel',b=.15,k=24,r2=None):
        return A.cyl(n,self.o,self.loc(a),self.loc(c),r,mat,b,k,r2)
    def ring(self,n,a,c,r,ri,mat='steel',b=.12,k=32):
        return A.ring(n,self.o,self.loc(a),self.loc(c),r,ri,mat,b,k)
    def ball(self,n,a,r,mat='steel',k=20):
        return A.ball(n,self.o,self.loc(a),r,mat,k)
    def rod(self,n,a,c,w,d,mat='steel',b=.15,up=(0,1,0)):
        return A.rod(n,self.o,self.loc(a),self.loc(c),w,d,mat,b,self.delta(up))
    def line(self,n,pts,r=.13,mat='seam',k=6):
        return A.line(n,self.o,[self.loc(v) for v in pts],r,mat,k)
    def path(self,n,poly,q,d,r=.13,mat='seam'):
        return self.line(n,[(x,q*_v(d,x,z),z) for x,z in poly],r,mat)
    def label(self,n,body,x,z,q,d,size,mat='ink',angle=0,ratio=1.):
        a=radians(angle); s=self.s
        c=Vector(self.loc((x,q*_v(d,x,z),z)))
        dx=cos(a); dz=sin(a)
        vx=(Vector(self.loc((x+dx,q*_v(d,x+dx,z+dz),z+dz)))-c).normalized()*(-q*s)
        vy=(Vector(self.loc((x-dz,q*_v(d,x-dz,z+dx),z+dx)))-c).normalized()
        normal=vx.cross(vy).normalized()
        vy=normal.cross(vx).normalized()
        eul=tuple(degrees(i) for i in Matrix((vx,vy,normal)).transposed().to_euler())
        o=A.text(n,self.o,body,c,size,mat,rot=eul)
        if ratio!=1.:o.data.space_character=ratio
        return o
    def bolt(self,x,z,q,d,r=.68,mat='steel',bright=False):
        c=_v(d,x,z)
        self.cyl('轴孔 · 压环',(x,q*(c-.35*r),z),(x,q*(c+.04*r),z),r,'seam',.06*r,16)
        self.cyl('轴孔 · 六角柱',(x,q*(c+.035*r),z),(x,q*(c+.13*r),z),r*.68,mat,.03*r,6)
        if bright:
            self.cyl('轴孔 · 锁标',(x,q*(c+.12*r),z),(x,q*(c+.17*r),z),r*.29,'silver',0,6)

def _offset(poly,x,z):
    return [(a+x,b+z) for a,b in poly]

def _area2(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def _clip(src,edge):
    # Intersect a polygon with a triangulated region of the shell.
    pts=src
    for a,b in zip(edge,edge[1:]+edge[:1]):
        if not pts:break
        out=[];p=pts[-1];v=_area2(a,b,p)
        for t in pts:
            w=_area2(a,b,t)
            if (v>=0)!=(w>=0):
                k=v/(v-w)
                out.append((p[0]+k*(t[0]-p[0]),p[1]+k*(t[1]-p[1])))
            if w>=0:out.append(t)
            p=t;v=w
        pts=out
    return pts
def _tris(poly):
    vs=[Vector((x,z,0)) for x,z in poly]
    for a,b,c in tessellate_polygon([vs]):
        t=[poly[a],poly[b],poly[c]]
        if _area2(*t)<0:t.reverse()
        yield t
def _insignia(P,poly,q,d,shift):
    # The red shoulder print spans four separate sliding panels in the
    # reference. Clip the closed-state horse/feathers/ribbon on each part.
    shapes=[
        [(73,32),(318,134),(334,134),(346,149),(358,153),(357,173),(346,185),(340,202),(339,224),(331,255),(298,279),(289,297),(272,316),(267,346),(245,344),(260,310),(246,315),(243,306),(257,287),(288,231),(295,186),(303,176)],
        [(325,88),(356,87),(392,90),(430,100),(465,115),(497,135),(522,163),(539,189),(553,232),(557,282),(530,283),(518,299),(481,333),(422,369),(393,397),(371,428),(362,428),(371,351),(391,285),(375,255),(352,276),(326,292),(305,331),(282,340),(286,314),(304,294),(310,272),(337,253),(348,226),(352,192),(369,177),(369,149),(346,142),(332,120)],
        [(382,456),(397,419),(418,391),(455,367),(495,341),(537,291),(555,293),(549,333),(532,357),(508,388),(491,414),(462,432),(422,455),(390,462)]]
    # Five tapered laurel leaves on each flank
    leaves=[
        [(244,153),(226,162),(211,178),(203,198),(201,218),(208,239),(221,222),(236,197)],
        [(243,217),(218,244),(229,277),(239,260)],
        [(181,224),(181,254),(190,282),(201,302),(230,326),(226,301),(208,258)],
        [(179,300),(185,332),(201,363),(245,387),(241,362),(230,342)],
        [(202,378),(225,414),(250,442),(273,457),(303,464),(286,433),(260,407)],
        [(257,362),(257,393),(294,423),(279,394)],
        [(303,429),(315,457),(338,470),(370,478),(393,476),(346,451)]]
    for shape in leaves:
        shapes.append(shape);shapes.append([(800-a,b) for a,b in shape])
    shapes+= [
        [(113,368),(145,369),(177,385),(171,448),(168,469),(183,488),(238,515),(233,522),(187,504),(162,482),(160,442),(109,433),(133,404),(108,366),(121,373),(144,405),(123,425),(157,433),(166,387)],
        [(687,368),(655,369),(623,385),(629,448),(632,469),(617,488),(562,515),(567,522),(613,504),(638,482),(640,442),(691,433),(667,404),(692,366),(679,373),(656,405),(677,425),(643,433),(634,387)],
        [(252,489),(326,511),(399,515),(477,511),(548,489),(573,545),(540,565),(464,579),(399,583),(335,579),(263,565),(228,545)]]
    verts=[];faces=[]
    clipreg=[]
    # 0.42 BU set-back keeps print off chamfers
    cx=sum(a for a,b in poly)/len(poly);cz=sum(b for a,b in poly)/len(poly)
    for tri in _tris([(cx+(x-cx)*.963,cz+(z-cz)*.961) for x,z in poly]):
        clipreg.append(tri)
    for shape in shapes:
        # Restore position relative to the closed seam before splitting
        src=[(90.4+(x-387)/19.7+shift[0],464.45-(z-270)/19.7+shift[1]) for x,z in shape]
        for tri in _tris(src):
            for region in clipreg:
                raw=_clip(tri,region)
                if len(raw)<3:continue
                if abs(sum(_area2(raw[0],b,c) for b,c in zip(raw[1:],raw[2:])))<.004:continue
                # Narrow clearance lets each piece be watertight even when two
                # triangles share their original outline after segmentation.
                ax=sum(a for a,b in raw)/len(raw);az=sum(b for a,b in raw)/len(raw)
                pts=[(ax+(a-ax)*.9995,az+(b-az)*.9995) for a,b in raw]
                delta=1.e-3
                pts=[(x,z) for i,(x,z) in enumerate(pts) if hypot(x-pts[i-1][0],z-pts[i-1][1])>delta]
                if len(pts)<3:continue
                h=len(verts);N=len(pts)
                for t in (.013,.039):
                    verts.extend(P.loc((x,q*(_v(d,x,z)+t),z)) for x,z in pts)
                faces.extend([tuple(range(h,h+N)),tuple(range(h+N,h+2*N))])
                for j in range(N):
                    k=(j+1)%N;faces.append((h+j,h+k,h+k+N,h+j+N))
    if verts:A.mesh('134 · 飞马水贴 / 分色',P.o,verts,faces,'red',0)
    # Tiny eye on upper unit
    if shift[1]>8:
        P.plate('134 · 独角兽之眼',[(86.55,476.80),(87.42,476.85),(86.98,476.05)],q,_plus(d,.052),.035,'white',0)
    if shift==(0,0) and cx>82:
        for i,char in enumerate('PERFECTIBILITY'):
            dx=(i-6.5)*.838
            P.label('134 · 绶带',char,91.65+dx,450.36+.019*dx*dx,q,_plus(d,.067),1.24,'chalk',degrees(atan2(dx*.038,1)))

def notice(P,x,z,q,d,size=1.,ang=0,mat='red',code='CAUTION',invert=False):
    # Scale-matched maintenance transfers. Real height of small print ~0.6 mm.
    co,si=cos(radians(ang)),sin(radians(ang))
    def xz(u,v):return (x+size*(co*u-si*v),z+size*(si*u+co*v))
    def band(poly,m,off=.045):
        P.plate('微标 · '+code,[xz(u,v) for u,v in poly],q,_plus(d,off),.035,m,0)
    band([(-3.5,.55),(-.7,.55),(-.25,.97),(-3.5,.97)],mat)
    band([(.3,.55),(2.85,.55),(3.35,.97),(.7,.97)],mat)
    P.label('警示字 · '+code,code,*xz(0,-.2),q,_plus(d,.051),.94*size,'chalk' if invert else 'ink',ang,1.04)
    band([(-2.95,-1),(1.45,-1),(1.45,-.83),(-2.95,-.83)],'chalk' if invert else 'ink')
    band([(1.76,-1),(2.52,-1),(2.52,-.83),(1.76,-.83)],mat)

def _stripe(P,a,b,q,d,w=.15,mat='seam'):
    x,z=a;u,v=b;L=hypot(u-x,v-z);dx=(v-z)/L*w*.5;dz=(x-u)/L*w*.5
    P.plate('面板 · 细线',[(x+dx,z+dz),(u+dx,v+dz),(u-dx,v-dz),(x-dx,z-dz)],q,_plus(d,.037),.029,mat,0)


def _shoulder(P):
    # S1/2/16 carrier on the transverse axle, with J15/16 behind
    # E10/E11/E12/E13. The white E3 arch and cheek caps unlock separately.
    S=P.branch('S · 肩销座',(75,0,452))
    S.ring('S18 · 肩轴内套',(61.2,0,452),(81.2,0,452),12.6,10.15,'steel',.21,40)
    S.ring('PC15 · 内密封',(60.8,0,452),(63.1,0,452),13.95,10.19,'rubber',.16)
    S.ring('S14 · 轴肩镀圈',(62.9,0,452),(65.4,0,452),15.05,12.77,'metal',.22)
    S.ring('S15 · 限位盘',(65.15,0,452),(80,0,452),14.3,12.61,'black',.2)
    S.cyl('S1 · 肩关节圆头',(80,0,452),(92.8,0,452),13.65,'steel',.31,40)
    S.cyl('P18 · 关节角度盘',(92.5,0,452),(94.7,0,452),12,'black',.22)
    S.ring('S2 · 端面嵌件',(94,0,452),(95.9,0,452),10.8,7.75,'metal',.22)
    S.cyl('S2 · 压帽',(94,0,452),(96.6,0,452),6.95,'steel',.25,8)
    S.cyl('S2 · 压帽衬芯',(96.5,0,452),(96.9,0,452),3.65,'black',.09,6)
    S.cyl('S2 · 紧固端',(96.85,0,452),(97.25,0,452),2.36,'metal',.12,6)
    S.box('S13 · 桥架上部',(80,0,469.1),(29,27,10),'steel',.52,cut=3)
    S.box('S8 · 上支架',(82.6,0,474.9),(25,17.5,5),'black',.46,cut=2.4)
    for i,x in enumerate((73.25,93)):
        S.cyl('E6 · 升降座',(x,0,471),(x,0,479),4.6,'metal',.21)
        lift=S.branch('S23 · 上随动柱',(x,0,476),closed=(0,0,-9.17),span=(.24,.63),via=(0,0,.62))
        lift.cyl('S23 · 滑柱',(x,0,473),(x,0,486),3.05,'silver',.14)
        S.ring('S23 · 止环',(x,0,475.6),(x,0,477.65),5.2,3.23,'black',.13)
    for i in range(5):
        a=radians(25+30*i)
        cy,cz=13.8*cos(a),452+13.8*sin(a)
        S.cyl('S14 · 轴座锁扣',(62.75,cy,cz),(63.15,cy,cz),.75,'ink',.04,6)
    # One-piece sliding arch. A second knockout on the outer corners
    # hinges away from the end of the raised arch.
    U=S.branch('E3 · 肩冠升轨',(83,0,482),closed=(0,0,-9.17),span=(.24,.63),via=(0,0,.62))
    U.plate('E3 · 冠桥内裙',[(62.6,474.4),(73.6,484.8),(80,485.8),(87.2,490.3),(104,493.2),(109.6,490.3),(108.7,477.8),(98.6,470),(92,469.75),(89.5,472.6),(75,472.52),(69,472.48)],1,14.35,28.7,'steel',.48)
    U.plate('E8 · 矩形盖板',[(60,476),(61,481.6),(74.7,493.8),(81.4,495.45),(87,496.4),(88,487.9),(83.8,477.3),(76.2,474.75)],1,13.4,26.8,'pearl',.49)
    U.plate('E3 · 斜顶',[(76.55,488.4),(80.1,493.8),(89,499.2),(109.25,499.5),(113.55,495.1),(112.6,489.2),(105.2,483.4),(87,483.1)],1,14.1,28.2,'white',.55)
    U.plate('E3 · 肩顶水口罩',[(103.8,488.8),(110.15,489.7),(114.7,487.15),(114.7,470.55),(105.85,467.5),(102.7,473.8)],1,12.5,25,'pearl',.38)
    U.side('S8 · 外肩内衬',[(-10.9,473.55),(-10.9,486.4),(-9.3,487.9),(9.3,487.9),(10.9,486.4),(10.9,473.55),(9.5,472.15),(-9.5,472.15)],114.55,1,'seam',.29)
    U.side('E7 · 冠缘嵌板',[(-9.8,474.75),(-9.8,485.3),(-8.4,486.7),(8.4,486.7),(9.8,485.3),(9.8,474.75),(8.7,473.45),(-8.7,473.45)],115.51,.55,'black',.13)
    for z in (475.3,477.45,479.6,481.75,483.9):
        U.rod('S9 · 肩冠百叶',(116.05,-8.35,z),(116.05,8.35,z),.85,1.1,'steel',.12,up=(.7,0,1))
    U.box('S9 · 散热顶窗',(87.5,0,498.38),(7.2,17,1.5),'seam',.16,(0,-5,0),.75)
    for j in (-1,1):
        U.box('E3 · 顶窗侧框',(87.7,j*11.2,499.1),(6.6,4.95,1),'pearl',.23,(0,-6,0))
    for i in range(3):
        U.box('S9 · 顶窗格栅',(85.55+i*1.68,0,499.15+i*.165),(.63,15.55,.47),'metal',.1,(0,-16,0))
    U.box('E3 · 上盖分件',(99.3,0,499.48),(17.5,23.9,.32),'white',.12,cut=.8)
    for j in (-1,1):
        U.box('E3 · 上盖卡扣',(108.3,j*9.85,499.55),(1.71,3.8,.51),'ice',.16)
    # Top transfer, straight along the chine
    A.text('102 · 警告',U.o,'LIFT   /   RELEASE',U.loc((98.9,0,499.707)),1.54,'ink',rot=(0,0,90*P.s))
    U.box('102 · 色标',(97.4,0,499.694),(.31,8.35,.064),'red',.015)
    U.box('S13 · 颈侧接口块',(64.9,0,476.8),(11.5,26.7,8.74),'steel',.47,cut=2.35)
    U.box('S13 · 颈侧格栅',(59.1,0,476.8),(1.65,19.7,8.4),'black',.24)
    for k in range(3):
        U.box('S13 · 导流条',(58.27,0,474.4+2.35*k),(1.15,18.2,.79),'metal',.1,(0,25,0))
    # Vary plate relief across the shoulder (narrower at the crest).
    skin=lambda x,z: 28.45-(x-55)*.061
    inner=[(58.45,451.0),(69.4,454.5),(73.05,460.3),(86.6,464.55),(89.17,461.95),(78.25,437.6),(78.55,436.45),(65.25,430.8),(63,432.6)]
    outer=[(78.98,437.27),(89.9,461.67),(108.47,467.1),(101.9,444.92),(99.8,444.23)]
    hood=[(57.63,460.88),(69.73,464.6),(73.55,470.26),(86.5,474.5),(89.27,472.08),(105.8,493.16),(103.9,495.83),(79.7,491.9),(66.9,478.7),(57.32,478.7),(55.5,474.55)]
    ear=[(97.46,469.05),(115.4,474.6),(122.3,490.28),(121,492.45),(114.8,491.65),(97.26,470.8)]
    # E3 underside returns form the prominent bevel seen from below.
    for q in (-1,1):
        carrier=[(57.55,470),(71.75,477.5),(85.8,478.5),(103.8,484.1),(112.4,478.55),(108.2,463.65),(101,445.5),(64.3,430.6),(59.6,449.5)]
        S.plate('S10/11 · 肩甲层架',carrier,q,18.45,4.1,'steel',.45)
        S.plate('S12 · 肩内锁位',[(60,462),(65.55,467.8),(82.3,470.9),(94.5,469),(103.3,464.5),(99.45,450.6),(64.45,435.5)],q,19.35,1.35,'black',.36)
        for a,c in (((62,449),(64,438.3)),((98.8,451.5),(103,464)),((68.8,473.2),(83.2,475.2))):
            S.rod('S11 · 加劲筋',(a[0],q*16.5,a[1]),(c[0],q*16.5,c[1]),2.7,4.5,'metal',.2)
        # Collared psycho-frame, fluted at an angle. A triangular tip sits
        # behind the upper side cap, with twin recessed cylinders on it.
        strip=[(59.55,448.1),(69.3,450.4),(74,455.2),(86,459.7),(90,457.1),(106.8,464),(111.42,477.5),(108.4,482.35),(105.82,482.4),(84,475.1),(73.75,471.95),(62.55,465.9),(57.15,462.8)]
        S.plate('J6/7 · 透明肩座',strip,q,_plus(skin,-4.18),4.34,'deep',.25)
        crystal=[(59.15,449.1),(69.65,452.65),(74.2,457.2),(86.2,461),(90,459.3),(107,465.55),(110.87,476),(105.7,482.8),(89.6,476.75),(84.9,477.2),(72.8,472.5),(68,466.7),(57.6,463.6)]
        S.plate('J15/16 · 斜嵌晶板',crystal,q,_plus(skin,-3.63),1.2,'deep',.19)
        S.plate('J6/7 · 透明侧扉',[(59.55,452.32),(64.08,453.61),(72.88,465.78),(70.35,467.5),(59.55,464.37)],q,_plus(skin,-3.53),.43,'blue',.11)
        # Diamond-cut refracting cells. Full narrow inserts remain legible even
        # when the dimmer is down, and the standing seams shade successive bays.
        for j,(x,z,L) in enumerate(((60.3,449.8,13.5),(66,451.2,15.4),(71.65,455.4,16.25),(77.1,457.75,16.75),(82.8,459.6,17),(88.75,460.5,18.4),(94.6,461.85,17.9))):
            u=x+.405;v=z+1.0;l=L-1.63
            cells=[(u,v),(u+3.35,v+.72),(u+4.05+.76*l,v+l+.27),(u+.25+.76*l,v+l),(u-.08+.56*l,v+.77*l)]
            S.plate('J15 · 分光棱',cells,q,_plus(skin,-3.51+.033*(j%3)),.35,('psy','blue','psy','psy','blue','psy','psy')[j],.085)
            _stripe(S,(u+1.1,v+1.2),(u+1.1+.76*l,v+l+1.2),q,_plus(skin,-3.4),.24,'azure')
        for j,(x,z,L) in enumerate(((60.3,449.8,14.85),(66,451.2,15.4),(71.65,455.4,16.25),(77.1,457.75,16.75),(82.8,459.6,17),(88.75,460.5,19.25),(94.6,461.85,17.9),(100.4,464.4,16.4))):
            _stripe(S,(x,z),(x+.76*L,z+L),q,_plus(skin,-3.43),.56,'deep')
            _stripe(S,(x+.47,z+.06),(x+.47+.76*L,z+L+.06),q,_plus(skin,-3.37),.14,'glow')
        S.path('J15 · 内侧棱光',[(59.85,453.45),(70,457.5),(74.8,463.36),(84,466.38),(91,465.95),(105,470.7)],q,_plus(skin,-3.34),.14,'azure')
        # E10/E11 remains attached to the over-arm, E12/E13 opens in mode 2.
        K=S.branch('E12/13 · 下内滑轨',(77,q*20,449),extra=(-1.1,q*.8,-5.75),spin=(0,2.75,0),phase=(.1,.72))
        K.plate('E12/13 · 内肩下壳',inner,q,skin,5.3,'white',.38)
        S.plate('E10/11 · 外肩下壳',outer,q,skin,5.35,'pearl',.4)
        # Long chamfers on the sloping skirt
        K.sheet('E12 · 下缘折边',[(63.07,q*skin(63,433),433.18),(65.33,q*skin(65.3,431),430.94),(78.31,q*skin(78,436),436.4),(78.62,q*(skin(78,436)-2.35),434.36),(65.12,q*(skin(65,431)-2.4),428.6),(62.51,q*(skin(62,433)-2.4),431.57)],(0,-q*6.3,.1),'pearl',.21)
        S.sheet('E11 · 外缘折边',[(79.01,q*skin(79,436),437),(101.86,q*skin(101,445),445),(101.57,q*(skin(101,445)-1.94),443.27),(79.46,q*(skin(79,436)-2.22),434.7)],(0,-q*6.1,0),'ice',.18)
        # Side ribs and pins visible between shell and inner unit
        S.plate('S11 · 侧颊内胆',[(91,447),(102,450),(108.56,466.8),(99.12,464)],q,18.89,5.85,'steel',.22)
        S.plate('E10 · 侧缘回折',[(101.9,444.97),(108.61,466.95),(106.5,467.9),(99.51,444.94)],q,22.85,8.64,'ice',.36)
        U.plate('E3 · 上肩面甲',hood,q,skin,5.48,'white',.43)
        U.plate('E3 · 内侧锁片',[(57,476),(63.08,478.52),(78.3,491.75),(81.7,491.9),(66.6,473.4),(58.9,470.7)],q,_plus(skin,-2.9),8.3,'pearl',.29)
        # Wide angled shoulder ridge, transitioning to the top face
        U.loft('E3 · 斜面冠带',[
            [(x,q*(skin(x,z)-.48),z-.67),(x,q*(skin(x,z)-.49),z+.13),
             (a,q*18.87,h),(a,q*13.55,h-.1),(a,q*13.55,h-5.7)] for x,z,a,h in [
                 (66.9,478.7,64.35,481.45),(79.7,491.9,79.05,495.08),
                 (103.9,495.83,106.05,499.28),(105.8,493.16,110.7,494.85)]
        ],'pearl',.17)
        U.plate('E3 · 冠带内封板',[(63.9,480.3),(79,494.5),(106.3,498.64),(110.85,493.6),(108.3,488.7),(99.8,487.6),(93.75,479),(67.1,476.2)],q,19.18,5.7,'white',.31)
        U.plate('S17 · 侧端暗腔',[(92.1,473.85),(101.55,485.66),(107,490.75),(112.65,486.75),(107.3,474.25),(100.35,472.2)],q,_plus(skin,-4.1),5.4,'seam',.22)
        U.plate('E1 · 头挡限位片',[(93.2,474.77),(97.16,481.57),(98.76,480.29),(97.9,477.4),(96.2,474.66)],q,_plus(skin,-2.14),3.52,'pearl',.18)
        for i in range(2):
            x,z=(99.22+i*4.43,480.1+i*3.01)
            dep=_v(skin,x,z)-2.15
            U.ring('S17 · 双通气孔',(x,q*(dep-2.3),z),(x,q*dep,z),1.93,1.24,'metal',.09,16)
            U.cyl('S17 · 通气孔内衬',(x,q*(dep-2.4),z),(x,q*(dep-1.28),z),1.21,'black',.09,16)
        E=S.branch('J4 · 侧颊翻轴',(109,q*16.13,480.55),closed=(-6.8,0,-6.12),span=(.35,.8),via=(4.1,q*.7,.6),arc=(0,8.2,0),extra=(4.56,q*1.6,3.4),spin=(0,-9,0),phase=(.33,.88))
        E.plate('E1/2 · 肩端外翻盖',ear,q,skin,5.18,'white',.38)
        E.plate('E1/2 · 肩端内唇',[(97.68,468.92),(115.5,474.54),(122.18,490.08),(119.12,488.25),(113.08,476.77),(99.1,471.36)],q,_plus(skin,-2.14),8.36,'pearl',.21)
        E.plate('S17 · 翻盖榫',[(103.37,471.98),(107.22,478.67),(114.06,484.38),(117.96,483.1),(114,476.61)],q,17.55,5.8,'steel',.27)
        E.ring('J4 · 翻盖环',(109.8,q*11.85,479.45),(109.8,q*17.71,479.45),3.63,1.9,'metal',.14,24)
        E.cyl('J4 · 翻盖销',(109.8,q*11.65,479.45),(109.8,q*17.95,479.45),1.81,'steel',.1,16)
        E.box('S17 · 端面小挡片',(118.5,q*16.45,483.6),(3.65,6.77,9.26),'pearl',.28,(0,19,0))
        U.box('E8 · 冠桥侧缝',(99.8,q*13.22,499.4),(13.6,.3,.25),'ice',.08)
        _stripe(U,(63.6,474.4),(79.5,491.12),q,skin,.23,'ice')
        _stripe(K,(60.1,446.15),(67.4,448.36),q,skin,.23,'ice')
        _stripe(K,(60.23,445.0),(64.16,446.18),q,skin,.18,'ice')
        K.bolt(64.23,435.62,q,skin,.63,'metal')
        S.bolt(98.77,447.19,q,skin,.63,'metal')
        E.bolt(117.57,488.82,q,skin,.71,'metal')
        # Official shoulder insignia is only on the front. Different port
        # and starboard markings, with independent mirrored engineering labels.
        if q<0 and S.s>0:
            for m,p,sh in ((U,hood,(0,9.17)),(K,inner,(0,0)),(S,outer,(0,0)),(E,ear,(6.8,6.12))):
                _insignia(m,p,q,skin,sh)
        elif q<0:
            U.label('37 · 联邦军','E.F.S.F.',78.8,479.26,q,_plus(skin,.052),4.71,'ink',17.75,1.04)
            U.label('37 · 识别字','EARTH FEDERATION SPACE FORCE',78.22,476.82,q,_plus(skin,.054),.86,'ink',17.75)
            _stripe(U,(73.85,473.78),(86.58,477.79),q,skin,.32,'red')
            E.label('38 · 型号','RX-0',112,480.8,q,_plus(skin,.049),2.65,'ink',18.85)
            notice(E,111.83,478.73,q,skin,.6,18)
        else:
            U.label('机身号','RX - 0',73.7,477.74,q,_plus(skin,.041),1.47,'ink',17.5)
            notice(U,74.8,475.65,q,skin,.82,17.5)
        notice(U,63.5,465.8,q,skin,1.11,17.7)
        notice(K,65.26,442.16,q,skin,.97,16.45)
        notice(S,94.01,447.86,q,skin,.99,18.6)
        notice(E,116.07,486.41,q,skin,.62,21.3,'orange')


def build(R):
    for s,side,tag in ((1,'L','左'),(-1,'R','右')):
        A.section('03.1'+side+' · '+tag+'肩分解甲','SH.'+side)
        P=Frame(R['arm.'+side],s,(0,-7,0))
        _shoulder(P)
        A.section('03.2'+side+' · '+tag+'肘与腕套','AR.'+side)
        # When the long side shells articulate, lead with a small amount of
        # shoulder abduction so their inner ends clear the flared shin plates.
        if s>0:
            P=P.branch('S14 · 左肩避位',(81,0,452),arc=(0,-1.95,0),span=(.16,.82))
            P=P.branch('S14 · 左肩侧展',(81,0,452),turn=(0,-3.3,0),span=(.32,.89),spin=(0,-7.1,0),phase=(.02,.51),channel='VN')
        else:
            P=P.branch('S14 · 右肩侧展',(81,0,452),spin=(0,-4.45,0),phase=(.023,.42),channel='BS')
        _upper(P)
        E=P.branch('S3 · '+tag+'肘屈伸',(91,0,386),reset=True)
        R['elbow.'+side]=E.o
        F=E.branch('J9 · 前臂基轴',O,(0,-11,0),reset=True)
        _forearm(F)
        A.section('03.3'+side+' · '+tag+'手指节','HN.'+side)
        _hand(E,R)
        if side=='L':
            A.section('03.4L · VN 左腕外装','VN')
            _vn(F,R)
        else:
            A.section('03.4R · BS 右腕外装','BS')
            _bs(E,R)



def _upper(P):
    U=P.branch('S7 · 上臂支柱',(91,0,386),(0,-9.15,0),reset=True)
    U.cyl('POM · 上臂回转',(0,0,48),(0,0,54.72),9.75,'black',.27,32)
    U.ring('PC · 回转端环',(0,0,49.3),(0,0,52.7),10.89,8.4,'metal',.17)
    U.column('S7 · 上臂承力架',[(0,0,10,17.9,17.4,3.15),(0,0,15.7,20.3,20,2.42),(0,0,45.5,19.6,19.8,2.15),(0,0,50.5,16.9,17.6,2.9)],'steel',.37)
    U.box('J12 · 内嵌块',(0,0,33.23),(17.8,21.55,30.3),'deep',.32,cut=1.88)
    for q in (-1,1):
        U.plate('J12 · 透明锁片',[(-9.26,28.4),(-.68,33.65),(-.5,46.8),(6.2,48.6),(6.46,33.25),(-5.44,24.6),(-8.8,24.29)],q,10.93,2.4,'psy',.18)
        U.path('J12 · 导光线',[(-6.32,28.58),(2.42,34.6),(2.42,46.34)],q,10.985,.112,'glow')
    # In unchained position the two opposed offsets pull an oblique seam
    # apart and leave an opening in front of the clear J runner.
    for sign in (-1,1):
        C=U.branch('E18 · 丝杆外盖' if sign>0 else 'E19 · 丝杆内盖',(9.55*sign,0,32.6),extra=(2.5*sign,0,-.38*sign),phase=(.03,.48))
        inset=[(-11.09,28.3),(1.98,36.32),(1.98,51.85),(-9.4,53.19),(-11.09,51.64)]
        out=[(-11.14,16.51),(-11.14,27.62),(2.5,35.95),(2.5,52.05),(9.91,52.69),(11.38,50.78),(11.38,16.51)]
        cut=[(-10.6,50.94),(10.6,50.94),(12.5,48.43),(12.5,21.33),(14.3,20.33),(14.3,12.39),(13.3,10.3),(-12.7,10.3),(-14.1,11.9),(-14.1,20.3),(-12.7,21.31),(-12.7,48.38)]
        C.side('E4/5 · 外侧主甲',cut,sign*9.93,sign*2.63,'pearl' if sign>0 else 'white',.36)
        C.side('E4/5 · 下轴夹板',[(-12.96,8.9),(-14.35,10.4),(-14.35,20.94),(-12.32,22.82),(12.32,22.82),(14.35,20.94),(14.35,10.4),(12.96,8.9)],sign*10.41,sign*4.03,'white',.38)
        C.rod('E4/5 · 铰链划线',(14.405*sign,-13.9,18.6),(14.405*sign,13.9,18.6),.25,.185,'ice',.03)
        for q in (-1,1):
            C.plate('E18/19 · 交叠面甲',inset if sign<0 else out,q,12.63,2.14,'pearl' if sign<0 else 'white',.27)
            C.box('E4/5 · 翻边扣',(sign*11.87,q*10.5,14.87),(4.34,8.03,8.03),'pearl',.29,cut=.51)
            C.cyl('E4/5 · 上臂扣钉',(14.38*sign,8*q,13.7),(14.58*sign,8*q,13.7),.93,'ink',.04,12)
            C.cyl('E4/5 · 扣钉内柱',(14.53*sign,8*q,13.7),(14.71*sign,8*q,13.7),.61,'metal',.045,6)
            if sign>0:
                notice(C,2.91,19.38,q,12.63,.735,0,'red','S-07')
                _stripe(C,(8.15,41.4),(8.15,47.2),q,12.63,.21,'ice')
    # Separate internal diaphragm and a stack of shouldered fasteners
    # built around the elbow. The hinge itself remains concentric on flexion.
    H=P.branch('S3/4 · 肘部圆座',(91,0,386),reset=True)
    H.cyl('PC3 · 肘内轴',(-14.82,0,0),(14.82,0,0),5.94,'metal',.13)
    H.cyl('S4 · 转轴心',(-9.95,0,0),(9.95,0,0),11.85,'seam',.23,40)
    for q in (-1,1):
        H.cyl('S5/6 · 关节轴承',(1.04*q,0,0),(9.5*q,0,0),12.37,'metal',.42,40)
        H.ring('S5/6 · 哑光配合环',(2.2*q,0,0),(2.74*q,0,0),12.46,11.64,'steel',.095,40)
        H.ring('S5/6 · 滚雕边圈',(8.43*q,0,0),(9.42*q,0,0),12.52,10.98,'steel',.115,32)
        H.cyl('S5/6 · 接缝',(9.4*q,0,0),(10.25*q,0,0),10.9,'black',.15,32)
        H.cyl('S5/6 · 轴承盖',(10.17*q,0,0),(12.75*q,0,0),11.55,'steel',.21,40)
        H.ring('S5/6 · 车削环',(12.64*q,0,0),(13.26*q,0,0),9.1,7.95,'metal',.14,32)
        H.cyl('S5/6 · 轴心底',(12.92*q,0,0),(13.49*q,0,0),7.71,'black',.16,32)
        H.cyl('S5/6 · 内嵌',(13.35*q,0,0),(14.22*q,0,0),6.92,'steel',.18,32)
        H.cyl('S5/6 · 内柱帽',(14.14*q,0,0),(14.95*q,0,0),5.98,'metal',.21,16)
        H.cyl('S5/6 · 槽',(14.89*q,0,0),(15.21*q,0,0),3.76,'black',.1,6)
        H.cyl('S5/6 · 内柱锁',(15.16*q,0,0),(15.51*q,0,0),2.72,'steel',.1,6)
        for j in range(4):
            a=pi*.246+j*pi*.5
            y,z=10.08*cos(a),10.08*sin(a)
            H.cyl('S5/6 · 角锁',(12.68*q,y,z),(12.94*q,y,z),.81,'black',.07,8)
    H.ring('PC · 肘中轴隔环',(-.83,0,0),(.83,0,0),11.47,8.64,'black',.19)

def _forearm(F):
    # Distal elbow link with cross-pin and guides for the shoulder-to-cuff
    # telescope. u=0 is the upper-arm axis, z=0 the elbow articulation.
    F.box('S23 · 双轴连接座',(0,0,-12.83),(20.15,17.08,9.27),'steel',.29,cut=2.7)
    F.cyl('S23 · 肘连轴',(-14.95,0,-13.3),(14.95,0,-13.3),5.25,'black',.22,24)
    for i in (-1,1):
        F.cyl('S23 · 滑块销',(1.2*i,0,-13.3),(7.7*i,0,-13.3),6.37,'steel',.25,24)
        F.cyl('S23 · 端帽',(13.75*i,0,-13.3),(15.24*i,0,-13.3),4.24,'metal',.16,16)
        F.cyl('S23 · 端帽槽',(15.15*i,0,-13.3),(15.43*i,0,-13.3),2.1,'seam',.08,6)
        F.box('S23 · 肘侧连接片',(8.5*i,0,-13.1),(2.2,11.1,14.9),'black',.24,cut=.56)
    F.column('J1/2 · 臂内框',[(0,0,-65.5,25.4,26.3,3.02),(0,0,-56.3,28.7,28.08,3.8),(0,0,-22.1,26.7,25.6,3.3),(0,0,-16.4,20.6,18.05,3.11)],'steel',.46)
    F.box('J13 · 横插臂锁',(0,0,-30.2),(26.7,28,13),'black',.36,cut=3.6)
    for q in (-1,1):
        F.cyl('J1 · 滑轨芯',(10.7*q,0,-63.5),(10.7*q,0,-24.6),3,'silver',.17,24)
        F.cyl('J1 · 滑轨套',(10.7*q,0,-52.55),(10.7*q,0,-37.65),3.56,'steel',.18,24)
        F.box('J9 · 腕部蓝框',(0,8.8*q,-37.6),(32.4,12.6,34),'deep',.29,cut=2.16)
        F.plate('J10 · 三角晶板',[(-14.8,-17.48),(-11.9,-17.64),(16.63,-26.9),(16.6,-54),(-14.76,-54)],q,15.58,3.2,'deep',.25)
        F.plate('J10 · 上透带',[(-14.8,-18.68),(14.86,-26.4),(15.52,-35.6),(-14.77,-23.7)],q,15.79,1.8,'psy',.14)
        F.plate('J10 · 下透带',[(-14.6,-42.1),(15.49,-40.9),(15.49,-51.54),(-14.63,-49.6)],q,15.86,2.2,'psy',.13)
        for j in (-10,-3,4,11):
            top=-22-j*.35
            _stripe(F,(j,top+2.71),(j-1.42,top-5.17),q,15.79,.34,'blue')
            _stripe(F,(j-1.82,-42.1),(j+.5,-51.18),q,15.86,.31,'deep')
        _stripe(F,(-12.37,-20.53),(14.75,-30.9),q,15.82,.3,'azure')
        _stripe(F,(-13,-46.8),(14,-46.1),q,15.92,.21,'glow')
        F.plate('E21 · 内腕斜肩',[(-16.15,-17.93),(-16.03,-15.8),(-13.8,-15.54),(-10.07,-16.95),(-5.87,-16.9),(-2.45,-16.29),(-.82,-15.94),(10.72,-16.16),(11.76,-13.19),(15.7,-13.2),(16.86,-31.38),(-12.35,-20.3)],q,17.14,3.2,'pearl',.24)
        F.plate('E21 · 斜面嵌件',[(-16.09,-15.91),(-14.03,-15.77),(-12.31,-16.51),(-10.14,-19.65),(-16.15,-18.71)],q,17.48,2.58,'white',.27)
        F.bolt(-13.92,-17.65,q,17.48,.65,'metal')
    # Sliding trapezoid between the two crystal reveals
    M=F.branch('E16 · 三角导甲',(0,0,-34),closed=(0,0,3.64),span=(.14,.53))
    M.side('E16 · 内侧护腕衬',[(-14.8,-23.66),(-9.1,-23.66),(-8.4,-19.13),(8.4,-19.13),(9.2,-23.66),(14.8,-23.66),(14.8,-44.82),(-14.8,-44.82)],-16.5,3.17,'white',.39)
    M.side('E16 · 肘窝折边',[(-7.63,-22.05),(-7.63,-6.4),(-5.13,-4.1),(5.13,-4.1),(7.63,-6.4),(7.63,-22.05)],-17.99,1.8,'pearl',.36)
    M.ring('E16 · 端套',(-16.39,0,-10.65),(-18.27,0,-10.65),5.8,3.95,'white',.18,24)
    M.cyl('E16 · 端孔',(-18.13,0,-10.65),(-18.53,0,-10.65),3.89,'ice',.09,24)
    M.cyl('E16 · 中央柱',(-18.48,0,-10.65),(-18.73,0,-10.65),2.43,'metal',.09,6)
    for q in (-1,1):
        p=[(-15.08,-24.74),(14.15,-35.73),(14.03,-44.46),(-14.47,-44.7),(-16.23,-43.1),(-16.23,-25.48)]
        M.plate('E16 · 内腕分甲',p,q,18.23,2.37,'white',.34)
        M.sheet('E16 · 斜面折边',[(-16.29,q*16.47,-26.6),(-16.29,q*16.47,-42.8),(-14.87,q*18.17,-44.4),(-14.87,q*18.17,-24.89)],(1.81,-q*1.2,0),'pearl',.16)
        M.bolt(-12.59,-40.64,q,18.21,.74,'metal')
        notice(M,-9.17,-28.94,q,18.23,.73,-20)
        _stripe(M,(7.55,-43.71),(12.7,-43.71),q,18.23,.21,'ice')
    # E20 cuff and S22 socket; the hand is attached to this lower carriage.
    W=F.branch('E20 · 下护腕滑轨',(0,0,-58),closed=(0,0,7.19),span=(.06,.53))
    def band(z,w,h,cut,slope=0):
        return [(x,y,z-slope*x) for x,y in A.rect(w,h,cut)]
    W.loft('E20 · 护腕整流罩',[band(-69.53,34.4,33.6,2.7,.192),band(-67.7,36.85,37.28,3.58,.19),band(-49.44,36.59,37.19,3.58),band(-48.79,35.09,35.69,3.4)],'white',.39)
    W.loft('S22 · 腕座暗边',[band(-70.64,29.29,29.36,3.4,.194),band(-68.64,32.21,30.89,3.68,.194)],'seam',.2)
    W.loft('S22 · 腕座盖板',[band(-72.71,23.41,24.08,5.43,.194),band(-70.55,27.9,28.9,4.08,.193)],'steel',.28)
    W.ring('PC9 · 腕球托',(-.26,0,-70.54),(.39,0,-73.89),10.39,6.52,'metal',.18,24)
    W.ball('R · 手腕轴心',(.69,0,-75.13),6.82,'steel',24)
    for q in (-1,1):
        W.plate('E20 · 腕甲分界线',[(-14.37,-50.22),(-5.68,-50.22),(14.09,-56.04),(14.09,-56.38),(-5.68,-50.58),(-14.37,-50.58)],q,18.78,.34,'ice',.038)
        W.plate('E20 · 排风口框',[(10.53,-70.37),(10.81,-65.01),(13.15,-64.75),(14.14,-65.55),(14.14,-70.79)],q,18.92,1.2,'pearl',.1)
        W.plate('E20 · 排风口',[(11.47,-69.03),(11.65,-65.86),(13.36,-65.98),(13.36,-69.3)],q,19,.33,'ink',.074)
        W.path('E20 · 小叶片',[(11.57,-67.05),(13.31,-67.19)],q,19.06,.148,'metal')
        notice(W,-10.64,-54.33,q,18.68,.785,0,'red','LOCK')
        _stripe(W,(-14.11,-55.79),(-14.11,-59.31),q,18.68,.24,'red')
    # Rear forearm fairing seen in 37. Slim separate side strips flank the
    # upright B1 cylinder. A keyed connector for each outer part sits ahead.
    F.box('S21 · 背腕桥',(17.59,0,-25.86),(6.13,22.1,29.9),'black',.48,cut=1.97)
    F.cyl('B1 · 背腕圆柱',(0,18.25,-41.8),(0,18.25,9.1),4.1,'pearl',.23,24)
    for h in (-31.8,-21.6,-10.1,3.4):
        F.ring('B1 · 圆柱环箍',(0,18.25,h-1.2),(0,18.25,h+1.2),4.45,3.92,'white',.15,24)
    F.cyl('E9 · 杆端盖',(0,18.25,8.63),(0,18.25,10.58),4.54,'ice',.21,32)
    F.cyl('E9 · 杆端槽',(0,18.25,10.39),(0,18.25,10.84),3.28,'black',.1,24)
    F.cyl('E9 · 端孔',(0,18.25,10.72),(0,18.25,11.05),2.08,'deep',.09,24)
    for x in (-5.87,5.87):
        F.side('S19/20 · 背腕侧板',[(15.83,-41.8),(16.42,-7.1),(17.32,8.45),(22.39,8.1),(23.93,-2.41),(24.64,-35.95),(20.66,-42.72)],x-1.35,2.7,'pearl',.24)
        F.box('E24 · 背腕侧耳',(x,21.75,-32.21),(5.55,7.41,8.55),'white',.31,cut=1.3)
    F.box('E24 · 封条',(0,23.06,-18.52),(9.67,3.86,34.5),'white',.31,cut=1.19)
    F.cyl('S20 · 背腕轴',(-9.5,22.31,-32.74),(9.5,22.31,-32.74),3.16,'steel',.15)
    F.plate('E24 · 联锁板',[(-7.6,-36.03),(-7.6,-29.18),(7.6,-29.18),(7.6,-36.03),(4.56,-39.1),(-4.56,-39.1)],1,26.43,2.5,'pearl',.24)
    notice(F,0,-32.37,1,26.43,.82,0,'orange','B01')


def _digit(P,n,a,b,w=4.85,d=4.71,material='steel',label=0):
    # Split knuckle casing, recessed knuckle joint, raised dorsal pad.
    x,y,z=a;u,v,k=b
    t=Vector((u-x,v-y,k-z))
    L=t.length
    t.normalize()
    normal=Vector((-t.z,0,t.x)).normalized()
    across=t.cross(normal).normalized()
    a=Vector(a)
    def section(h,w1,d1,c,nudge=0):
        return [a+t*h+across*i+normal*(j+nudge) for i,j in A.rect(w1,d1,c)]
    P.loft(n,[section(.25,w*.79,d*.78,.62),section(1.31,w,d,.58),section(L-1.15,w*.98,d,.62),section(L-.24,w*.82,d*.86,.54)],material,.19)
    P.loft('R · 指甲衬片',[section(1.15,w*.77,.75,.25,d*.45),section(1.85,w*.92,1.07,.27,d*.46),section(L-1.95,w*.91,.92,.25,d*.46),section(L-1.05,w*.68,.58,.24,d*.48)],'metal' if label==2 else 'steel',.0575)
    if label==1:
        P.rod('R · 指节刻槽',a+t*(L-2.31)+normal*(d*.475+.4)+across*(-w*.28),a+t*(L-2.31)+normal*(d*.475+.4)+across*(w*.28),.37,.32,'black',.05,up=normal)
def _hand(E,R):
    # Grip is exactly the centre of the bore along the folded fingers.
    H=E.branch('R4/5 · 腕座',(19,0,-96),reset=True,closed=(-1.37,0,7.06),span=(.06,.53))
    if E.s<0:R['grip']=A.group('右手 / 持物轴',H.o,O,(90,0,0))
    else:R['grip.L']=A.group('左手 / 掌心',H.o,O,(90,0,0))
    H.cyl('R · 腕球颈',(-4.15,0,22.21),(-2.15,0,16.55),4.5,'steel',.2)
    H.cyl('R · 腕部回旋盘',(-3.15,0,19),(-2.6,0,16.45),6.43,'black',.2,24,7.12)
    H.column('R · 掌根',[(-1.4,0,18.45,15.7,19.6,3),(-.87,0,16.9,19.35,22.9,2.72),(.04,0,11.42,19.89,24.3,2.85),(.25,0,8.18,15.46,23.78,2.58)],'black',.31)
    H.plate('R · 掌骨架',[(-6.64,15.9),(7.9,17.27),(10.38,11.54),(10.38,.09),(6.32,-1.17),(4.89,4.39),(.72,6.91),(-5.1,7.37),(-6.64,12.91)],1,11.81,23.62,'steel',.37)
    H.plate('P10/13 · 掌心承板',[(-7.91,11.84),(-6.92,15),(3.99,16.32),(6.1,12.21),(5.49,4.66),(1.1,5.31),(-2.95,5.39),(-6,7.71)],1,10.43,20.87,'rubber',.27)
    for q in (-1,1):
        H.plate('P · 侧掌衬板',[(-5.14,14.4),(3.93,15.84),(7.42,13.63),(7.42,8.15),(3.85,6.12),(-4.82,7.56)],q,12.21,1.64,'black',.26)
        H.cyl('P · 掌侧楔销',(.82,q*11.86,11.26),(.82,q*12.9,11.26),3.57,'steel',.16,16)
        H.cyl('P · 掌侧锁',(.82,q*12.83,11.26),(.82,q*13.24,11.26),2.14,'metal',.08,6)
    # Back of hand forms a single hollow overhanging white fairing.
    H.loft('B10/11 · 手背盾',[
        [(8.24,y,z) for y,z in [(-13.26,15.9),(-10.9,18.5),(9.37,18.5),(13.31,15.7),(13.31,2.01),(9.67,-1.4),(-9.73,-1.4),(-13.26,1.08)]],
        [(12.2,y,z) for y,z in [(-13.8,16.7),(-10.82,19.43),(9.53,19.43),(13.8,15.44),(13.8,.32),(9.67,-3.53),(-9.84,-3.53),(-13.8,.36)]],
        [(13.64,y,z) for y,z in [(-11.8,15.6),(-9.91,17.49),(9.12,17.49),(11.77,14.7),(11.77,1.11),(8.96,-1.64),(-8.8,-1.64),(-11.8,1.1)]]],'white',.28)
    H.side('B10/11 · 掌背阴刻',[(-9.8,12.8),(-8.16,15.03),(8.42,15.03),(9.8,13.9),(9.8,12.66),(6.24,12.66),(5.61,13.2),(-5.5,13.2),(-6.3,12.79)],13.61,.15,'ice',.03)
    for q in (-1,1):
        H.side('B10/11 · 掌边内衬',[(q*12.35,15.53),(q*13.56,15.01),(q*13.56,.99),(q*12.42,1.64)],7.97,-1.24,'ice',.2)
    # Four articulated chains curl onto the same 8.4 BU cylindrical volume.
    for j,y in enumerate((-8.72,-2.91,2.9,8.71)):
        shift=(.2,0,.28,1.03)[j]
        length=(1.,1.036,.97,.87)[j]
        points=[(7.42,y,1.14+shift),(5.48+.35*shift,y,-6.35),( -4.66*length,y,-7.84),(-8.11*length-.34,y,1.06-1.83*shift)]
        frame=H.branch(f'R · 手指 {j+1:02d}',points[0])
        for i in range(3):
            a,b=points[i:i+2]
            x,y0,z=a
            W=4.74 if j==3 else 5.04
            frame.cyl('R · 指轴',(x,y0-W*.53,z),(x,y0+W*.53,z),2.13,'black',.13,16)
            if j in (0,3):
                q=-1 if j==0 else 1
                frame.cyl('R · 指轴端',(x,y0+q*W*.5,z),(x,y0+q*W*.56,z),1.36,'metal',.08,12)
                frame.cyl('R · 指轴芯',(x,y0+q*W*.545,z),(x,y0+q*W*.59,z),.65,'black',.055,6)
            _digit(frame,('R · 近节','R · 中节','R · 末节')[i],a,b,W,4.41 if i==0 else 4.56,'steel',i)
        H.box('P · 掌垫',(-2,y,6.26),(5.02,4.41,1.81),'rubber',.26,(0,-5.65,0),.53)
    # Separate opposing thumb sweeps over the index knuckle, never through
    # the socket. It moves with the wrist carriage below the E20 cuff.
    T=H.branch('R · 拇指球座',(-4.48,-10.61,12.5))
    T.ball('R · 拇指球',(-4.48,-10.61,12.44),3.81,'black',16)
    thumb=[(-4.48,-10.61,12.44),(-9.44,-13.69,7.14),(-9.96,-14.7,-.13),(-6.5,-13.97,-6.47)]
    for i in range(3):
        a,c=thumb[i:i+2]
        if i:T.ball('R · 拇指扣',a,2.45,'black',16)
        _digit(T,'R · 拇指骨',a,c,5.65,5.63,'steel',i)
        if i==1:
            x,y,z=a
            T.cyl('R · 拇指端',(x,y-2.1,z),(x,y-2.6,z),1.58,'metal',.11,12)




def _outermount(P,code):
    # Common raised forearm furniture, built around the lateral S21 bridge.
    P.box('装甲榫 · 衬垫',(20.96,0,-21.65),(6.7,21.64,27.91),'steel',.33,cut=1.77)
    P.box('装甲榫 · 晶架',(23.1,0,-19.12),(10.05,26.27,28.73),'deep',.37,cut=2.7)
    P.plate('装甲榫 · 立柱',[(24.74,-34.98),(22.7,-21.1),(22.54,9.8),(25.3,14.2),(27.32,25.87),(36.79,31.26),(40.73,27.52),(42.13,10.7),(39.24,3.8),(39.28,-19.7),(47.5,-25.8),(47.9,-40.86),(42.7,-46.68)],1,12.13,24.26,'steel',.47)
    P.plate('立甲 · 杆端盖',[(26.42,23.33),(27.28,35.74),(30.32,42.86),(39,42.84),(42.82,32.82),(38.8,24.51),(33.29,26.71)],1,14.27,28.54,'white',.42)
    P.plate('立甲 · 外缘折甲',[(28.84,29.64),(38.74,25.57),(42.91,32.66),(46.48,16.14),(42.66,9.59),(42.66,-19.2),(37.51,-22.92),(33.64,-19.9),(33.64,5.27),(27.73,8.88)],1,14.05,28.1,'pearl',.33)
    P.side('立甲 · 槽窗',[(-8.6,3.45),(-8.6,-14.33),(-6.6,-16.74),(6.6,-16.74),(8.6,-14.33),(8.6,3.45)],42.41,.72,'seam',.15)
    P.side('立甲 · 中央筋',[(-4.7,2.47),(-4.7,-13.77),(4.7,-13.77),(4.7,2.47)],42.93,1.19,'ice',.19)
    P.side('立甲 · 侧槽蓝芯',[(-2.69,-.87),(-2.69,-10.08),(2.69,-10.08),(2.69,-.87)],44.,.45,'deep',.09)
    for q in (-1,1):
        P.plate('装甲榫 · 挂臂',[(11.6,-17.44),(19.86,-13.4),(26.75,-5.11),(28.46,-19.64),(23.44,-28.59),(14.66,-26.86)],q,15.7,5.77,'pearl',.32)
        P.plate('装甲榫 · 透明肩',[(13.45,-15.5),(19.14,-11.28),(25.13,-8.22),(24.65,-18.36),(18.36,-19.85),(13.65,-20.2)],q,16.15,1.18,'psy',.17)
        P.plate('立甲 · 前裙',[(20.4,22.7),(24.4,23.45),(27,31.31),(39.55,25.62),(39.28,10.85),(36.48,8.21),(36.52,-13.74),(27,-10.22),(22.64,-5.35),(22.64,5.66),(20.18,8.09)],q,17.02,5.16,'white',.32)
        P.plate('侧甲 · 座环',[(17.71,11.48),(20.09,14.12),(31.06,14.12),(32.5,12.64),(32.47,-12.52),(30.91,-15.35),(18.91,-15.35),(17.4,-13.6)],q,18.74,4.55,'pearl',.31)
        P.plate('侧甲 · 立槽',[(20.26,8.57),(29.66,8.57),(29.67,-12.67),(20.24,-12.67)],q,18.99,1.22,'ink',.13)
        P.box('侧甲 · 滑槽芯',(25,q*19.23,-2.09),(7.66,1.11,19.8),'ice',.21)
        P.box('侧甲 · 蓝光滑块',(24.97,q*19.63,-2.94),(6.97,.74,13.26),'psy',.15)
        P.box('侧甲 · 伸缩压盖',(25.05,q*19.64,6.57),(7.79,1.39,6.87),'white',.21,cut=.35)
        for j in (-10.87,9.73):
            P.box('侧甲 · 导轨端塞',(25.05,q*19.64,j),(8.13,1.87,3.72),'pearl',.19,cut=.36)
        P.box('侧甲 · 导轨内侧',(19.55,q*19.63,-2.13),(2.78,.83,23.45),'white',.19)
        P.box('侧甲 · 导轨外侧',(30.57,q*19.63,-2.13),(2.71,.83,23.45),'white',.19)
        P.box('侧甲 · 防脱螺帽',(20.61,q*19.02,-3.26),(3.05,4.46,12),'white',.29,cut=.48)
        P.cyl('侧甲 · 螺帽芯',(20.6,q*21.18,-3.15),(20.6,q*21.72,-3.15),1.14,'metal',.12,8)
        P.box('侧甲 · 隐藏插榫',(25.1,q*16.78,-17.21),(8.23,5.14,9.11),'ice',.31,cut=.78)
        P.plate('立甲 · 尖端可拆片',[(27.22,32.16),(30.76,41.72),(38.53,41.72),(40.67,32.78),(39.77,26.52)],q,14.56,2.85,'white',.31)
        _stripe(P,(28.19,30.06),(38.47,25.51),q,17.02,.27,'ink')
        notice(P,28.75,20.78,q,17.02,.88,0,'red',code)
        P.bolt(33.44,15.74,q,17,.73,'metal')

def _vn(F,R):
    V=F.branch('VN · WV/WU 收展座',(20,0,-21),closed=(-1.5,0,.64),span=(.03,.28),channel='VN')
    R['VN']=V.o
    _outermount(V,'VN')
    V.plate('WU11/14 · 中央桥',[(18.75,-11.86),(27.21,-9.75),(37.68,-13.17),(48.9,-24.82),(49.08,-42.38),(43.38,-48.57),(19.4,-36.37)],1,16.13,32.26,'black',.46)
    V.plate('WU11/14 · 中央覆甲',[(35.47,-12.13),(41.12,-14.05),(50.44,-21.79),(50.44,-40.82),(46.71,-43.44),(43.5,-25.36),(35.47,-19.12)],1,8.42,16.84,'pearl',.37)
    V.cyl('WV11 · 腕外主轴',(42,-25.54,-44),(42,25.54,-44),5.95,'steel',.23,32)
    V.box('WW12 · 中心轴套',(42,0,-43.68),(13.21,14.17,13.12),'metal',.41,cut=1.38)
    V.box('WW12 · 中心护盖',(46.83,0,-43.9),(5.7,12.64,14.02),'white',.35,cut=.89)
    for q in (-1,1):
        V.plate('WU14/11 · 肩台',[(5.12,-21.32),(12.6,-17.3),(12.87,-13.52),(20.8,-12.75),(23.65,-20.12),(30.31,-20.29),(30.31,-15.22),(36,-15.66),(48.76,-23.57),(48.93,-40.73),(45.22,-47.66),(20.31,-35.38),(18.91,-31.62),(12.8,-29.1)],q,20.35,6.81,'white',.35)
        V.plate('WU9/10 · 斜面连座',[(12.42,-26.88),(40.05,-38.04),(42.77,-48.47),(38.8,-50.24),(11.19,-37.87)],q,26.41,7.61,'pearl',.35)
        V.plate('WU9/10 · 连座上沿',[(12.61,-27.08),(14.02,-27.58),(36.8,-36.93),(35.2,-38.25),(12.43,-28.72)],q,26.68,2.62,'white',.19)
        V.plate('WU14 · 折角',[(31.89,-16.35),(35.83,-16.02),(48.63,-24.02),(48.77,-28.47),(33.77,-19.5)],q,20.51,2.31,'ice',.25)
        V.ring('WV11 · 外轴承',(42,q*9,-44),(42,q*23,-44),7.44,5.86,'white',.33)
        V.cyl('WV11 · 外轴压盖',(42,q*23.1,-44),(42,q*27.14,-44),7.2,'white',.34,32)
        V.ring('WV11 · 压盖托圈',(42,q*26.91,-44),(42,q*27.46,-44),6.71,5.31,'pearl',.16)
        V.cyl('WV11 · 端盖',(42,q*27.22,-44),(42,q*27.73,-44),5.07,'white',.15,32)
        V.bolt(42,-44,q,27.74,.97,'ice')
        notice(V,40.65,-29.33,q,20.37,.92,-26,'orange','VN-01')
        V.box('WU9 · 内扣桥',(11.11,q*19.65,-41.52),(13,5.84,8.47),'steel',.49,(0,21,0),1.52)
        V.cyl('WU9 · 内扣轴',(11.11,q*18.92,-41.52),(11.11,q*27.67,-41.52),3.76,'metal',.19)
        # The centre petal stays between the two independent movable rays.
        C=V.branch('WU5/6 · 中央叶轴',(30.11,q*15.38,-57.72),extra=(1.41,q*2.96,-.62),spin=(q*3.9,7.8,0),phase=(.32,.91),channel='VN')
        C.cyl('WU5 · 中叶连接柱',(30.11,q*10.81,-57.72),(30.11,q*25.32,-57.72),5.41,'black',.2)
        C.plate('WU5 · 内撑',[(21.4,-44.35),(35.74,-49.67),(37.14,-65.52),(25.06,-109.83),(6.48,-118.27),(5.03,-81.62)],q,21.57,5.43,'steel',.39)
        C.plate('WX2/3 · 内叶夹芯',[(6.44,-82.04),(31.59,-52.78),(37.3,-61.4),(23.92,-112.83),(2.66,-121.47)],q,23.48,4.54,'deep',.27)
        b=[(5.89,-80.95),(30.34,-52.16),(37.46,-60.57),(24.79,-109.74),(3.14,-121.01),(1.98,-117.76)]
        C.plate('WU5/6 · 中央叶甲',b,q,26.46,4.61,'white',.36)
        C.sheet('WU5/6 · 中叶折面',[(3.14,q*26.36,-121.01),(24.79,q*26.36,-109.74),(26.29,q*23.79,-111.13),(3.43,q*23.79,-123.23)],(0,-q*4.38,.63),'pearl',.19)
        C.plate('WU5/6 · 内面轻量凹口',[(11.49,-83.11),(28.94,-63.75),(20.35,-104.24),(8.53,-111.36)],-q,-15.98,.92,'ice',.14)
        notice(C,23.84,-75.26,q,26.46,.82,21.61,'red','WU-05')
        _stripe(C,(7.86,-111.34),(19.71,-105.34),q,26.46,.235,'ice')
        # Outer pair articulates around the long transverse cap. The distal
        # segments have their own sliding shank under each ceramic shell.
        J=V.branch('WU12/15 · 外叶轴',(42,q*17,-44),spin=(q*7.8,-21.5,0),phase=(.07,.59),channel='VN')
        J.plate('WU13 · 外叶铰架',[(38.13,-49.74),(45.3,-46.79),(53.71,-54.91),(54.36,-61.4),(41.66,-98.75),(31.94,-94.62),(39.45,-62.33),(36.81,-57.12)],q,23.98,13.73,'white',.41)
        J.plate('WX5 · 外叶神经夹层',[(38.5,-61.37),(43.54,-67.98),(37.88,-94.05),(35.03,-99.58),(29.99,-96.66)],q,21.33,9.3,'deep',.26)
        J.plate('WU12 · 中段',[(38.54,-61.09),(53.81,-61.71),(41.99,-99.23),(30.09,-94.45)],q,26.54,5.44,'white',.42)
        J.sheet('WU12/15 · 折面',[(38.54,q*26.36,-61.09),(53.78,q*26.36,-61.71),(53.67,q*23.88,-55.52),(45.31,q*23.88,-47.64),(38.95,q*23.88,-50.62),(36.83,q*23.89,-57.06)],(0,-q*3.52,.21),'pearl',.24)
        J.path('WU12/15 · 滑槽边',[(51.54,-65.27),(47.67,-78.52),(46.13,-78.3),(42.97,-87.91)],q,26.59,.137,'ice')
        J.side('WU13 · 内扣榫',[(q*10.71,-84.42),(q*23.36,-84.42),(q*23.36,-95.27),(q*10.71,-95.27)],32.06,6.54,'steel',.23)
        J.cyl('WX5 · 外叶拉杆',(35.21,q*17.83,-89.46),(27.98,q*17.83,-106.3),3.55,'psy',.17,16)
        J.cyl('WX5 · 活轴',(35.03,q*11.62,-96.73),(35.03,q*24.67,-96.73),3.62,'deep',.19,24)
        K=J.branch('WU1/2 · 外端滑节',(35.03,q*17,-96.73),extra=(-3.18,0,-7.9),phase=(.25,.72),channel='VN')
        D=K.branch('WU1/2 · 外端回折',(35.03,q*17,-96.73),spin=(0,4.34,0),phase=(.43,.88),channel='VN')
        D.plate('WX1/7 · 外端透芯',[(29.84,-95.92),(39.42,-99.03),(30.62,-124.87),(3.92,-137.38),(-.28,-132.01),(3.61,-125.03),(19.05,-117.15),(21.73,-108.05),(19.59,-101.67),(24.58,-101.81)],q,24.03,13.24,'psy',.19)
        D.plate('WU1/2 · 外端白甲',[(29.76,-95.78),(41.78,-100.03),(32.8,-124.14),(4.49,-138.21),(3.38,-132.65),(4.33,-124.91),(26.63,-112.78)],q,26.32,3.63,'white',.31)
        D.sheet('WU1/2 · 外折掌边',[(41.78,q*26.28,-100.03),(32.8,q*26.28,-124.14),(4.49,q*26.28,-138.21),(4.91,q*24.11,-140.12),(34.48,q*24.11,-125.63),(44.11,q*24.11,-100.81)],(0,-q*12.83,0),'pearl',.26)
        D.plate('WU1/2 · 外端内甲',[(32.3,-98.28),(43.53,-100.87),(33.02,-125.69),(14.24,-133.83),(12.55,-124.93),(27.98,-114.65)],-q,-10.16,4.43,'white',.28)
        Utip=D.branch('WX7 · 末端蓝片',(7.89,q*17.51,-131),extra=(-8.11,0,-.98),spin=(0,-7.2,0),phase=(.62,.99),channel='VN')
        Utip.plate('WX7 · 外端晶面',[(22.92,-114.1),(20.67,-128.04),(3.05,-137.43),(.59,-136.46),(2.91,-127.95)],q,25.04,13.36,'blue',.23)
        Utip.plate('WX7 · 切光面',[(15.37,-119.1),(6.77,-130.74),(.59,-136.49),(2.91,-127.92)],q,25.29,12.35,'psy',.17)
        D.bolt(34.06,-104.3,q,26.33,.78,'metal')
        # The inner pair unfolds through two offsets by the wrist. Distal
        # crystal faces oppose the outer pair in the final open silhouette.
        J=V.branch('WU7/8 · 内叶张开',(11.11,q*22.84,-41.52),spin=(q*6.9,19.9,0),phase=(.1,.61),channel='VN')
        J.plate('WW13 · 内叶底架',[(-5.17,-56.13),(5.83,-39.72),(28.12,-49.44),(32.71,-56.21),(6.52,-84.24),(-7.39,-81.18)],q,26.95,7.49,'steel',.32)
        main=[(-5.87,-55.56),(5.45,-36.32),(28.89,-46.63),(32.78,-55.63),(6.21,-84.62),(-8.07,-81.62),(-7.07,-67.02)]
        J.plate('WU7/8 · 内叶甲',main,q,30.32,5.08,'white',.41)
        J.sheet('WU7/8 · 内叶光面',[(5.43,q*30.11,-36.32),(-5.87,q*30.11,-55.56),(-8.12,q*27.94,-54.85),(3.67,q*27.94,-37.31)],(0,-q*7.51,0),'pearl',.19)
        J.plate('WX3 · 内叶透脊',[(0,-82.4),(-6.39,-82.33),(-11.42,-106.27),(-8.19,-112.5),(-.03,-111.83),(3.57,-85.12)],q,27.89,8.09,'deep',.28)
        J.cyl('WX3 · 小轴',(-.52,q*17.05,-81.84),(-.52,q*28.77,-81.84),3.26,'metal',.16,24)
        notice(J,4.51,-72.16,q,30.32,.91,-8,'red','WX-03')
        _stripe(J,(22.46,-49.92),(27.32,-52.27),q,30.32,.26,'ice')
        I=J.branch('WV14/15 · 内端偏移',(-.52,q*23.31,-81.84),spin=(0,-10.2,0),phase=(.36,.73),channel='VN')
        I.plate('WV14/15 · 内端盖',[(-12.64,-79.98),(-8.42,-79.52),(6.09,-85.35),(.86,-118.49),(-3.87,-116.27),(-10.53,-100.06)],q,30.77,9.47,'white',.3)
        I.plate('WX3 · 内端透光夹片',[(-12.85,-82.82),(-5.24,-86.68),(-5.87,-103.86),(.63,-121.06),(-2.26,-124.72),(-10.13,-117.05)],q,26.08,7.41,'psy',.21)
        I.cyl('WX2/3 · 末端角轴',(-8.11,q*17.82,-111.73),(-8.11,q*25.66,-111.73),3.02,'blue',.13)
        I.cyl('WX2/3 · 斜拉晶柱',(-7.68,q*20.24,-104.62),(-9.68,q*20.24,-126.07),3.75,'psy',.25,16)
        T=I.branch('WU3/4 · 内端翻展',(-8.11,q*20.31,-111.73),extra=(-1.3,0,-12.6),spin=(0,-24,0),phase=(.48,.99),channel='VN')
        T.plate('WX9/10 · 内端晶芯',[(-13.73,-89.28),(-8.66,-99.65),(-3.58,-116.74),(4.38,-122.46),(5.22,-136.84),(-1.57,-136.38),(-20.56,-124.04)],q,24.46,6.72,'deep',.19)
        T.plate('WU3/4 · 内折掌面',[(-15.17,-84.7),(-13.62,-84.52),(-9.07,-104.97),(-1.23,-122.55),(2.84,-124.82),(1.53,-137.32),(-20.48,-124.63)],q,26.79,5.07,'white',.31)
        T.sheet('WU3/4 · 折边甲',[(-15.18,q*26.64,-84.74),(-20.3,q*26.64,-124.73),(1.53,q*26.64,-137.32),(.93,q*23.76,-139.57),(-22.72,q*23.76,-125.5),(-16.88,q*23.76,-84.84)],(0,-q*10.6,0),'pearl',.23)
        T.plate('WU3/4 · 内掌背片',[(-16.42,-91.16),(-10.41,-117.05),(-4.27,-124.96),(-6.27,-134.56),(-22,-125.27)],-q,-12.85,3.58,'white',.3)
        Vtip=T.branch('WX9/10 · 末端滑块',(-4.93,q*20.71,-131.34),extra=(7.2,0,-.28),spin=(0,-8.7,0),phase=(.61,.99),channel='VN')
        Vtip.plate('WX9/10 · 内端晶面',[(-11.56,-122.4),(1.43,-122.35),(6.68,-127.94),(8.21,-136.02),(-1.46,-135.75),(-11.47,-130.73)],q,25.58,11.4,'blue',.24)
        Vtip.plate('WX9/10 · 切光面',[(.07,-122.43),(1.52,-122.25),(6.78,-127.91),(8.31,-135.70),(5.22,-132.49)],q,25.76,10.1,'psy',.16)
        T.bolt(-13.31,-117.64,q,26.77,.69,'metal')





def _bs(E,R):
    F=E.branch('BS · WW/WV 装甲节座',O,(0,-11,0),reset=True)
    R['BS']=F.o
    V=F.branch('WW8/9 · 腕外滑轨',(21.4,0,-35.55),closed=(-1.19,0,1.36),span=(.02,.35),channel='BS')
    _outermount(V,'BS')
    # Paired white vanes pivot around an exposed decorative wrist axle.
    # At 1 the fairings remain folded along the upper arm. At 2 they turn
    # outboard as one shell, then the blue inserts are drawn into view.
    ax=32.1;az=-95.7
    V.plate('WW8 · 挂臂中央衬',[(20.13,-16.59),(30.1,-15.31),(40.73,-23.01),(43.29,-36.74),(37.3,-60.21),(35.9,-89.65),(34.43,-98.25),(28.46,-99.77),(22.05,-79.23),(22.91,-45.22),(17.97,-40.93)],1,13.83,27.66,'steel',.49)
    V.plate('WW9 · 挂臂中罩',[(31.48,-19.17),(40.29,-20.69),(48.48,-24.17),(47.51,-40.65),(41.24,-46.79),(39.44,-77.47),(36.49,-85.78),(30.83,-85.21)],1,9.35,18.7,'pearl',.43)
    V.side('WW8 · 轴脊饰盖',[(-4.8,-30.86),(4.8,-30.86),(4.8,-40.42),(-4.8,-40.42)],47.97,1.2,'white',.12)
    V.side('WW8 · 背面嵌条',[(-4,-32.62),(4,-32.62),(4,-35.69),(-4,-35.69)],49.,.41,'ice',.15)
    V.cyl('WW10 · 腕外主轴',(ax,-27.89,az),(ax,27.89,az),5.52,'steel',.29,32)
    V.ring('WW10 · 中央护套',(ax,-12.41,az),(ax,12.41,az),7.6,5.88,'black',.21)
    for q in (-1,1):
        V.plate('WW8/9 · 上臂外接板',[(8.15,-23.08),(15.78,-17.24),(24.11,-16.59),(30.8,-18.39),(31.8,-25.6),(34.79,-32.65),(34.99,-51.71),(24.21,-56.12),(21.57,-43.51),(18.1,-42.63),(17.28,-34.24),(14.64,-31.93)],q,17.91,4.34,'white',.33)
        V.plate('WW9 · 裙边折件',[(18.17,-31.9),(26.6,-31.95),(25.97,-49.62),(20.34,-49.61),(18.16,-46.25)],q,18.46,1.1,'pearl',.2)
        V.plate('WW8 · 扣舌',[(18.19,-44.5),(35.08,-44.5),(37.31,-52.16),(35.3,-79.61),(38.41,-92.72),(26.37,-95.88),(22.88,-79.76),(18.32,-76.04)],q,16.93,5.22,'pearl',.41)
        V.plate('WW9 · 静侧盖',[(19.66,-46.33),(28.91,-46.33),(29.61,-75.19),(27.21,-79.12),(20.03,-73.72)],q,17.28,1.3,'white',.27)
        V.plate('WW9 · 辅助扣',[(20.88,-47.62),(25.14,-47.62),(25.87,-53.11),(21.22,-53.11)],q,17.72,1.35,'ice',.14)
        V.ring('WW10 · 限位轴套',(ax,q*12.2,az),(ax,q*19,az),8.63,6.08,'steel',.23)
        V.ring('WW10 · 轴套嵌边',(ax,q*15.55,az),(ax,q*17.29,az),8.84,6.76,'metal',.15)
        notice(V,23.47,-61.33,q,17.33,.82,-90,'red','WW-09')
        V.bolt(24.5,-72.6,q,17.32,.69,'metal')
    # At small intermediate *manual elbow* angles the very long folded
    # fairing would otherwise brush the blue secondary fins behind the head.
    # A second shoulder on the same pivot permits the outboard clearance.
    detent=V.branch('WW10 · 后翼避位',(ax,0,az))
    A.drive(detent.o,'rotation_euler',1,'0 if p>0 else -0.332*smoothstep(0,6,a)*(1-smoothstep(39,59,a))*(1-smoothstep(1.16,1.37,u))',{'p':'prop','a':'er','u':'u'})
    M=detent.branch('WW10 · 双片翻转',(ax,0,az),reset=True,spin=(0,173.75,0),phase=(.13,.83),channel='BS')
    # transverse shell end and hinged cover
    retract=M.branch('WW6 · 内挡收纳',(16.5,0,-5.5),extra=(0,0,24.8),phase=(.26,.56),channel='BS')
    hinge=M.branch('WW5 · 侧挡伸出',(37.5,0,-7.52),extra=(14.1,0,0),phase=(.26,.55),channel='BS')
    hinge.cyl('WW5 · 翻盖连轴',(37.5,-23.42,-7.52),(37.5,23.42,-7.52),3.08,'steel',.18,24)
    retract.plate('WW6 · 内挡',[(3.21,-5.43),(8.1,-8.53),(36.03,-8.53),(39.83,-4.21),(39.61,-1.54),(10.15,-1.54)],1,19.58,39.16,'black',.31)
    retract.plate('WW6 · 内挡贴边',[(9.5,-9.37),(37.89,-9.37),(39.33,-6.19),(9.5,-6.19)],1,15.82,31.64,'metal',.21)
    gate=hinge.branch('WV5 · 外侧提片',(37.5,0,-7.52),spin=(0,88.7,0),phase=(.01,.2),channel='BS')
    L=gate.branch('WV5 · 回折罩板',(37.5,0,-7.52),spin=(0,-88.7,0),phase=(.31,.54),channel='BS')
    for q in (-1,1):
        M.plate('WW6 · 内挡轨座',[(10.08,-8.23),(31.98,-8.23),(31.98,25.4),(11.69,25.4),(8.45,22.31)],q,20.56,2.02,'black',.24)
        retract.cyl('WW6 · 导向榫销',(18.2,q*16.12,-4.8),(18.2,q*20.24,-4.8),2.03,'metal',.13,18)
        hinge.plate('WW5 · 侧挡引导片',[(17.35,-8.61),(38.21,-10.64),(41.4,-5.31),(38.26,-.76),(19.47,-.76)],q,23.56,4.69,'white',.32)
        hinge.cyl('WW5 · 小端盖',(37.5,q*20.37,-7.52),(37.5,q*24.42,-7.52),3.43,'pearl',.21,24)

    L.plate('WV6 · 折面挡板',[(37.53,-10.45),(42.15,-9.19),(49.89,18.16),(44.07,32.35),(39.8,31.58),(44.41,17.61),(35.97,-4.73)],1,18.18,36.36,'white',.4)
    L.plate('WV5 · 内衬',[(37.23,-5.49),(45.26,17.83),(39.13,30.14),(36.76,28.57),(41.72,17.75),(34.57,-4.47)],1,14.2,28.4,'steel',.26)
    for q in (-1,1):
        L.plate('WV5 · 挡板翻边',[(35.17,-9.71),(40.38,-8.29),(45.5,14.44),(44.58,20.85),(40.7,19.97),(35.02,-2.17)],q,18.76,4.27,'pearl',.24)
        L.cyl('WV5 · 挡板小轴',(37.5,q*10.26,-7.53),(37.5,q*18.74,-7.53),3.29,'metal',.19,24)
    for q in (-1,1):
        B=M.branch('WW1 · 前侧装甲' if q<0 else 'WW7 · 后侧装甲',(0,q*20.98,0))
        base=[(-4.1,4.6),(.31,-6.93),(7.24,-10.08),(37.34,-10.02),(45.51,17.43),(40.58,41.36),(2.35,43.7),(-5.51,15.21)]
        B.plate('WW1/7 · 翻转壳内板',[(21+(x-21)*.975,16+(z-16)*.975) for x,z in base],q,24.1,5.16,'steel',.42)
        B.plate('WW2/6 · 翻转壳',base,q,27.38,5.54,'white',.44)
        B.plate('WW2/6 · 折角边板',[(37.27,-10.03),(41.37,-9.86),(49.72,17.38),(43.49,40.76),(40.54,41.36),(45.37,17.41)],q,26.91,6.66,'pearl',.38)
        B.plate('WW2 · 轴根嵌边',[(3.27,-4.55),(7.08,-7.7),(33.46,-7.75),(32.64,-6.61),(7.2,-6.57)],q,27.65,1.35,'pearl',.12)
        B.ring('WW10 · 铰轴外圈',(0,q*18.87,0),(0,q*29.75,0),7.15,5.53,'pearl',.33)
        B.cyl('WW10 · 铰轴外端',(0,q*26.49,0),(0,q*30.32,0),5.85,'white',.29,32)
        B.cyl('WW10 · 释放孔',(0,q*30.21,0),(0,q*30.56,0),1.26,'ice',.08,12)
        B.cyl('WW10 · 释放螺钉',(0,q*30.48,0),(0,q*30.77,0),.73,'metal',.08,6)
        notice(B,33.2,2.47,q,27.38,.92,90,'red','BS')
        B.bolt(8.64,-3.77,q,27.38,.71,'metal')
        # Three levels of shell relief. At the end of the arc the pair slides
        # open along its own axis to expose the blue lower and upper inlays.
        U=B.branch('WX4 · 双片滑轨',(22.69,q*22.15,44),extra=(1.76,0,26.02),phase=(.67,.97),channel='BS')
        root=[(.78,38.25),(43.54,38.25),(43.16,47.1),(34.61,87.94),(32.45,101.31),(19.51,101.31)]
        B.plate('WX4 · 透明导片',root,q,23.48,4.59,'deep',.29)
        B.plate('WX4 · 透光内片',[(3.62,40.89),(41.8,40.89),(34.24,86.24),(18.41,86.24)],q,23.82,1.3,'psy',.2)
        B.plate('WW1/7 · 内脊',[(8.41,37.14),(42,37.14),(38.51,82.5),(26.51,204.37),(21.76,173.49)],q,20.33,2.35,'black',.32)
        # Long shell follows the gunpla's measured trapezoid and a slight
        # crown in cross section, narrowing as it approaches the tip.
        mid=lambda z:21.72+.072*z
        def x(u,z):return mid(z)+u
        def poly(d):return [(x(u,z),z) for u,z in d]
        def body(z,w,lo,hi):
            c=mid(z)
            return [(c+a,q*b,z) for a,b in [(-w,lo),(-w,hi-1.67),(-w+1.83,hi),(-6.48,hi),(6.48,hi),(w-1.83,hi),(w,hi-1.67),(w,lo)]]
        U.loft('WW4 · 滑动叶片',[body(42.54,21.52,18.71,24.5),body(46.57,22.96,18.65,24.53),body(83.4,20.6,18.21,24.22),body(207.56,12.55,17.68,23.78),body(213.56,12.51,17.72,23.71)],'steel',.26)
        for h in (-1,1):
            U.plate('WV2/3 · 侧边长甲',poly([(h*6.95,43.77),(h*19.9,43.7),(h*22.98,47.92),(h*13.04,213.44),(h*6.95,213.44)]),q,26.3,3.21,'white',.29)
            U.plate('WV2/3 · 斜面切边',poly([(h*22.8,48.07),(h*13.03,213.31),(h*11.74,213.37),(h*20.84,47.02)]),q,26.49,4.58,'pearl',.15)
            _stripe(U,(x(h*6.62,70.78),70.78),(x(h*6.62,208.3),208.3),q,25.98,.26,'ink')
            # Eight small engineering ribs integrated into the darker reverse.
            for k in range(12):
                z=58+11.45*k;w=18.53-(z-44)*.053
                U.plate('WW4 · 背面排槽',poly([(h*(w-3.33),z),(h*w,z+2.8),(h*w,z+4.44),(h*(w-3.33),z+1.67)]),-q,-17.43,1.83,'black',.15)
        B.plate('WW1 · 中央盖甲',poly([(-7.64,34.47),(7.64,34.47),(6.14,54.21),(6.14,212.41),(-6.14,212.41),(-6.14,54.21)]),q,26.14,3.36,'white',.31)
        B.plate('WV1 · 内层片座',poly([(-9.35,18.73),(9.35,18.73),(12.82,33.16),(6.55,59.06),(-6.55,59.06),(-12.82,33.16)]),q,29.78,6.29,'pearl',.33)
        B.sheet('WV1 · 多面上罩',[(x(-9.45,18.63),q*29.44,18.63),(x(9.45,18.63),q*29.44,18.63),(x(12.81,32.96),q*33.37,32.96),(x(-12.81,32.96),q*33.37,32.96)],(0,-q*2.89,0),'white',.29)
        B.sheet('WV1 · 多面下罩',[(x(-12.81,32.96),q*33.37,32.96),(x(12.81,32.96),q*33.37,32.96),(x(6.3,58.73),q*29.53,58.73),(x(-6.3,58.73),q*29.53,58.73)],(0,-q*3.2,0),'white',.31)
        d=lambda a,z:33.37-(z-32.96)*3.84/(58.73-32.96)
        notice(B,x(0,46.8),46.8,q,d,1.11,176,'red','RX - 0')
        B.bolt(x(0,51.64),51.64,q,d,.85,'ice')
        notice(B,x(0,63.4),63.4,q,26.14,.77,176,'orange','LIFT')
        U.plate('WX4 · 透明末端',poly([(-6.27,178.12),(6.27,178.12),(6.27,213.53),(-6.27,213.53)]),q,25.38,5.62,'psy',.29)
        U.plate('WX4 · 末端晶格',poly([(-5.06,180.67),(5.06,180.67),(5.08,212.82),(-5.08,212.82)]),q,25.53,1.53,'blue',.19)
        notice(B,x(0,203.63),203.63,q,26.14,1.27,176,'red','CAUTION')
        B.plate('119 · 校对箭头',poly([(-5.31,206.42),(0,204.84),(5.31,206.42),(5.31,207.94),(0,206.2),(-5.31,207.94)]),q,26.21,.048,'red',.009)
        for h in (-1,1):
            U.plate('45 · 末端红标',poly([(h*7.47,207.53),(h*11.31,207.53),(h*11.31,208.87),(h*7.47,208.87)]),q,26.37,.071,'red',.01)
