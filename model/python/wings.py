"""PG Perfectibility 1/60 • back assembly 07/08.
Built from the 2570545 manual. Separate poseable hard-surface shells, not a
printable parts file. X/Z use the marking views; depth comes from the photos.
"""
from math import cos, sin, pi, radians, degrees, sqrt, atan2
from mathutils import Vector, Euler
import atelier as A

SIDES = ((1, "L"), (-1, "R"))
FR = (90, 0, 0)
BK = (90, 0, 180)


def _bolt(p, x, y, z, radius=1.85, sign=1, outer='steel', inner='metal'):
    """Stepped socket on an XZ plane, bolt axis toward sign Y."""
    A.cyl('沉头环', p, (x, y-.3*sign, z), (x, y+.28*sign, z), radius, outer, .075, n=20)
    A.cyl('内六方', p, (x, y+.24*sign, z), (x, y+.39*sign, z), radius*.62, inner, .06, n=6)


def _panel(label, p, points, tiles, dy, mats, bevel=.3):
    """A folded sheet with authored ridge lines and a parallel inside skin.
    tiles are the facets in order, and mats the matching material keys.
    """
    if isinstance(mats, str):
        mats = [mats]*len(tiles)
    skin = list(dict.fromkeys(mats))
    remap = [skin.index(m) for m in mats]
    n = len(points)
    verts = [tuple(v) for v in points] + [(x,y+dy,z) for x,y,z in points]
    faces, ids, border = [], [], {}
    for j, f in enumerate(tiles):
        faces.append(tuple(f))
        ids.append(remap[j])
        faces.append(tuple(i+n for i in f[::-1]))
        ids.append(remap[j])
        for a,b in zip(f, f[1:]+f[:1]):
            key = (min(a,b), max(a,b))
            if key in border:
                del border[key]
            else:
                border[key] = (a,b,j)
    for a,b,i in border.values():
        faces.append((a,b,b+n,a+n))
        ids.append(remap[i])
    return A.mesh(label,p,verts,faces,skin,bevel,indices=ids)


def _ink(name, parent, targets, a, b, width, mat='red', sign=1, lift=.0):
    """Thin painted stripe over a sloping face, in its direct parent's space.
    Project both rails, including the corners at each change of facet.  This
    keeps the edge lines on the paint surface from every camera angle.
    """
    from mathutils.bvhtree import BVHTree
    if not isinstance(targets,(tuple,list)):
        targets=(targets,)
    verts,faces=[],[]
    for o in targets:
        offset=len(verts)
        # These static solids share a local frame with the decal.
        verts.extend(o.matrix_basis @ v.co for v in o.data.vertices)
        faces.extend(tuple(offset+i for i in poly.vertices) for poly in o.data.polygons)
    surf=BVHTree.FromPolygons(verts,faces)
    a,b=Vector(a),Vector(b)
    h=Vector((0,sign,0))
    normal=(b-a).cross(h).normalized()
    n=max(2,int((b-a).length/1.48))
    widths=width if isinstance(width,tuple) else (width,width)
    rows=[]
    for i in range(n+1):
        t=i/n
        center=a.lerp(b,t)
        w=widths[0]*(1.-t)+widths[1]*t
        pair=[]
        for side in (-1,1):
            sample=center+normal*(w*.5*side)
            pt=surf.ray_cast(sample+h*8,-h,16)[0]
            if pt is None:
                foot=surf.find_nearest(sample)[0]
                # Keep the decal's planar outline ordered at a corner.
                # Only the height tracks the nearest face of the substrate.
                pt=sample.copy()
                if foot is not None and (sample-foot).length < 2.5:
                    pt.y=foot.y
            pair.append(pt+h*lift)
        rows.append([pair[0]-h*.03,pair[1]-h*.03,pair[1]+h*.05,pair[0]+h*.05])
    # Match the diagonal on both sides of each bent strip. Automatic
    # triangulation of the two quads can choose opposite diagonals, which
    # cross on a narrow strip when the underlying panel changes slope.
    vtx=[p for ring in rows for p in ring]
    faces=[(3,2,1,0)]
    for i in range(n):
        q=4*i
        for panel in ((0,1,5),(0,5,4),(3,6,2),(3,7,6),(1,2,6,5),(0,4,7,3)):
            faces.append(tuple(q+j for j in panel))
    faces.append(tuple(4*n+j for j in range(4)))
    return A.mesh(name,parent,vtx,faces,mat,0)


def _flat_stamp(p, name, x, y, z, w, h, mat, *, sign=-1, slope=0):
    # One small stencil line on an XZ panel. Mesh, so it follows its parent.
    return A.face(name,p,[(x-w*.5,z-h*.5-slope*.5),(x+w*.5,z-h*.5+slope*.5),
                         (x+w*.5,z+h*.5+slope*.5),(x-w*.5,z+h*.5-slope*.5)],
                  y,sign*.047,mat,0)


def _callout(p, x, y, z, w, sign=-1, bright=False, caption='CAUTION'):
    col1 = 'chalk' if bright else 'red'
    col2 = 'ice' if bright else 'ink'
    _flat_stamp(p,'警告条',x,y,z,w,w*.131,col1,sign=sign)
    _flat_stamp(p,'信息行',x,y,z-w*.16,w,w*.039,col2,sign=sign)
    _flat_stamp(p,'小字',x-w*.14,y,z-w*.232,w*.725,w*.031,col2,sign=sign)
    A.text('微字',p,caption,(x,y+sign*.055,z),w*.131,'ink' if bright else 'chalk',FR if sign==-1 else BK)


def _chamfer_loop(z, half_x, y0, y1, ch=3, center=0):
    return [(center+x,y,z) for x,y in [
        (-half_x+ch,y0),(half_x-ch,y0),(half_x,y0+ch),(half_x,y1-ch),
        (half_x-ch,y1),(-half_x+ch,y1),(-half_x,y1-ch),(-half_x,y0+ch)]]


def _lathe(p, name, profile, materials, segments=48):
    """Profile as (radius, axial position, face material). Closed annular wall."""
    verts=[]
    faces=[]
    ids=[]
    for i,(r,h,m) in enumerate(profile):
        off, nxt=i*segments, ((i+1)%len(profile))*segments
        for j in range(segments):
            a=j*2*pi/segments
            verts.append((r*cos(a),r*sin(a),h))
            k=(j+1)%segments
            faces.append((off+j,off+k,nxt+k,nxt+j))
            ids.append(m)
    return A.mesh(name, p, verts, faces, materials,.085,indices=ids)


def _bell(p, label, at, axis, scale=1):
    """Q3 + G5. Recessed ceramic inner cup, separate outer ring and backplate."""
    q = Vector(axis).to_track_quat('Z','Y').to_euler()
    b = A.group(label,p,at,tuple(degrees(a) for a in q))
    t=scale
    A.cyl('承座',b,(0,0,-5*t),(0,0,2*t),8.4*t,'black',.24,n=36)
    A.ring('锁槽',b,(0,0,-2*t),(0,0,-.4*t),9.1*t,7*t,'metal',.13,n=36)
    rows=[(7.1,.15,0),(8.2,.15,0),(8.5,1.7,1),(8.5,2.1,0),
          (8.85,2.6,0),(8.9,4,2),(8.8,4.35,2),(8.87,4.8,0),
          (9.22,5.4,0),(9.35,6.7,1),(9.32,7.05,2),(9.55,7.6,0),
          (10.4,13,0),(10.2,13.75,1),(9.2,13.75,2),(7.1,3,2)]
    _lathe(b,'Q3 · 钛环喷裙',[(r*t,h*t,m) for r,h,m in rows],['steel','metal','black'])
    rows=[(6.15,.8,1),(6.94,.8,1),(9.26,13.75,0),(9.17,14.1,0),(8.65,14.1,0),
          (8.16,13.6,0),(7.02,7,0),(6.03,3.2,1),(5.5,2,2),(5.5,.8,2)]
    _lathe(b,'G5 · 瓷白内钟',[(r*t,h*t,m) for r,h,m in rows],['white','ice','rubber'])
    A.cyl('喉芯',b,(0,0,.2*t),(0,0,3*t),5.6*t,'seam',.08,n=32)
    for i,(r,col) in enumerate(((4.95,'silver'),(3.72,'deep'),(2.52,'metal'))):
        A.ring('内环 %02d'%i,b,(0,0,2.85*t),(0,0,(3.15+.12*i)*t),
               r*t,(r-.43)*t,col,.06,n=32)
    A.cyl('中心凹穴',b,(0,0,2.94*t),(0,0,3.12*t),1.85*t,'glass',.05,n=16)


def _pack(parent):
    A.section('05A · 背包 / BACKPACK','BP')
    p=A.group('07 · 背部挂接总成',parent)
    # The coupling seats on the common chest datum y=34.
    A.face('M12 · 脊柱接口',p,[(-17,406),(17,406),(31,424),(31,456),(24,469),
                            (-24,469),(-31,456),(-31,424)],33.4,10,'navy',.62)
    A.box('P2 · 定位舌',p,(0,35,442),(14.5,9,30),'steel',.45,cut=2)
    for s,lr in SIDES:
        A.cyl('上插头 '+lr,p,(s*14,29,451),(s*14,36,451),4.4,'steel',.2)
        A.ring('轴套 '+lr,p,(s*14,32.7,451),(s*14,35,451),6.2,4.55,'metal')
    A.loft('M19 · 脊架',p,[_chamfer_loop(*k) for k in (
        (403,15,48,75,3),(421,31,38,79,6),(448,37,37,78,8),
        (465,33,38,72,5),(477,23,43,67,5))],'navy',.5)
    A.face('I11 · 上背联络架',p,[(-42,443),(-40,464),(-33,475),(-14,471),(0,469),
            (14,471),(33,475),(40,464),(42,443),(31,430),(-31,430)],46,24,'deep',.42)
    A.face('I16 · 水平晶骨',p,[(-42,439),(-32,461),(0,455),(32,461),(42,439),
                              (22,428),(0,431),(-22,428)],70,9,'psy',.42)
    # A separate keel moves out for the third position.
    keel=A.group('I17 · 伸展中梁',p,(0,75,434))
    A.motion(keel,closed=(0,0,6),span=(.23,.58),extra=(0,0,-11),phase=(.24,.6))
    A.loft('I17 · 透晶芯',keel,[_chamfer_loop(*k) for k in (
        (-49,6,-8,9,2),(-24,11,-12,13,3),(-6,16,-11,12,3),
        (12,16,-11,8,3),(32,10,-12,6,2))],'deep',.4)
    A.face('纵脊透光带',keel,[(-6,-34),(-13,-11),(-13,0),(-3,12),(3,12),(13,0),
                        (13,-11),(6,-34)],13.2,-3,'psy',.33)
    A.face('M15 · 尾梁',keel,[(-15,-5),(-10,4),(0,7),(10,4),(15,-5),
             (6,-14),(5,-31),(8,-35),(6,-52),(-6,-52),(-8,-35),(-5,-31),(-6,-14)],
             13.5,4.8,'navy',.43)
    A.face('中梁检查口',keel,[(-4,-43),(-4,-36),(0,-31),(4,-36),(4,-43),(0,-45)],
          18.5,1.2,'steel',.21)
    A.box('底部槽套',keel,(0,4,-48),(14,17,6),'steel',.33,cut=2)
    A.box('对接暗槽',keel,(0,5.2,-51),(9,11,.8),'rubber',.15,cut=1)
    for i in range(4):
        A.box('格栅 '+str(i+1),keel,(0,18.5,-27+i*3),(6.8,1,1.1),'steel',.12)
    for s,lr in SIDES:
        def pp(xz):
            return [(s*x,z) for x,z in xz]
        uf = A.group('上鞍 '+lr,p)
        A.face('M16 · 上桥 '+lr,uf,pp([(3,455),(3,472),(14,471),(29,481),(39,478),
              (42,468),(31,457),(20,458),(12,453)]),49,27,'navy',.44)
        A.face('整流缝 '+lr,uf,pp([(11,466),(32,474),(34,470),(20,466),(11,462)]),
                 76,.45,'deep',.095)
        A.box('PC10 · XC 接口 '+lr,uf,(s*34,57,473),(16,22,11),'steel',.68,cut=4)
        A.cyl('WP15 · 颈轴 '+lr,uf,(s*34,57,475),(s*34,57,486),6,'metal',.18)
        A.ring('PC14 · 套环 '+lr,uf,(s*34,57,476),(s*34,57,479),8.3,6.1,'black',.12)
        A.box('WP17 · 榫座 '+lr,uf,(s*34,57,484),(14.2,17.4,10.8),'navy',.35,cut=2)
        A.cyl('WP17 · 转轴 '+lr,uf,(s*24,57,484),(s*43,57,484),4.7,'steel',.16)
        A.ring('蓝色轴承 '+lr,uf,(s*41,57,484),(s*44,57,484),5.6,3.7,'psy',.08,n=24)
        # Rear inspection cap and its dark diagonal slot.
        a=(s*21,79.1,454)
        A.cyl('M1 · 检修圆盖 '+lr,p,(s*21,77,454),a,8.2,'steel',.32,n=32)
        A.ring('盖环 '+lr,p,a,(s*21,80.2,454),7.4,6.1,'metal',.12)
        A.cyl('内盖 '+lr,p,a,(s*21,80.45,454),5.8,'navy',.1)
        A.box('斜切口 '+lr,p,(s*21,80.54,454),(10,.28,1.65),'seam',.09,(0,s*41,0))
        # Main pod: exposed bell mouth and trapezoid guide around it.
        q=A.group('I1-2 · 主推摆架 '+lr,p,(s*18,63,437))
        A.motion(q,closed=(-s*2,-2,4),turn=(0,4*s,0),span=(.42,.78),
                 extra=(s*3,2,-5),spin=(0,-6*s,0),phase=(.48,.9))
        A.cyl('关节轴 '+lr,q,(0,-8,0),(0,12,0),6,'steel',.18)
        A.loft('下层包壳 '+lr,q,[_chamfer_loop(*k) for k in (
               (-56,10,-2,9,1.5,9*s),(-38,13,-8,9,2,9*s),
               (-16,16,-16,18,3,7*s),(3,13,-13,13,3,5*s))],'navy',.51)
        _bell(q,'Q3 · 内喷口 '+lr,(8*s,14,-24),(s*.11,.53,-.85))
        A.face('M13-14 · 喷裙导流甲 '+lr,q,pp([(-7,-21),(-6,1),(1,7),(15,4),
               (21,-4),(20,-15),(18,-17)]),18.6,-5,'navy',.46)
        A.face('边衬 '+lr,q,pp([(-7,-21),(18,-17),(20,-15),(18,-18),(-6,-23)]),
               18.4,-2.9,'metal',.15)
        _callout(q,s*8,18.68,-10,9,1,True,'PRESET')
        # Side pod: iris first swings down, then the outer hood opens.
        l=A.group('I3-4 · 侧推支座 '+lr,p,(s*35,56,457))
        A.motion(l,closed=(-s*3,-2,2),turn=(0,s*8,0),span=(.18,.59),
                 extra=(s*3,0,-6),spin=(0,-s*10,0),phase=(.02,.41))
        A.box('背侧装甲梁 '+lr,l,(s*3,-2,-9),(20,27,22),'navy',.6,cut=4.8)
        A.box('背侧晶隔层 '+lr,l,(s*6,1,-17),(21,23,7.5),'psy',.37,cut=4)
        A.box('侧推基座 '+lr,l,(s*9,3,-21.6),(22,25,6.5),'steel',.48,cut=4)
        _bell(l,'Q3 · 外喷口 '+lr,(s*9,5,-21),(s*.25,.33,-.91),.96)
        hood=A.group('M10-11 · 侧盖 '+lr,l,(s*10,0,4))
        A.motion(hood,closed=(-s*3,0,0),turn=(0,6*s,0),span=(.14,.46),
                    extra=(s*2,0,0),spin=(0,-s*7,0),phase=(.32,.73))
        A.plate('倾斜导板 '+lr,hood,[(s*x,y,z) for x,y,z in [
                 (-2,-13,2),(4,-18,-11),(14,-13,-45),(14,3,-47),
                 (10,15,-36),(2,14,-9),(-1,7,0)]],(-s*2.6,0,0),'navy',.38)
        A.face('侧盖锁块 '+lr,hood,pp([(-13,-7),(-8,5),(0,8),(6,0),
                  (10,-14),(4,-17),(-6,-16)]),15.6,-9,'navy',.36)
        A.cyl('侧盖铰链 '+lr,hood,(0,13,-4),(0,17,-4),3.45,'black',.14)
        _bolt(hood,0,17,-4,2.6)
        for i in range(3):
            A.box('侧通口 '+lr,hood,(s*(3.7+1.4*i),-2,-13-i*4),(1.9,14.2,2),
                  'black',.21,(0,-18*s,0))
    return p


def _fold_bevel(o):
    # The Y fork has acute concave corners. Arc miters avoid folding the
    # bevel strip into itself while retaining the designed edge radius.
    for bevel in o.modifiers:
        if bevel.type=='BEVEL':
            bevel.miter_inner='MITER_ARC'
            bevel.spread=.82*bevel.width
            bevel.segments=2


# X-C. Front silhouettes are laid out on the p.72 marking view. The three
# hinges carry the two-sided tile work so the blue faces turn into the pack.
def _xc(p, s, lr):
    A.section('05B · XC / 可折叠蓝翼','XC.'+lr)
    a=18.5
    ct=cos(radians(a))
    mount = A.group('WP15-17 · 鞍部滑接',p,(s*34,57,484))
    A.motion(mount,closed=(s*1,8,5),via=(s*2,5,14),span=(.03,.79))
    A.cyl('球节颈',mount,(-s*6,-4,-2),(s*4,0,0),4.7,'steel',.18)
    A.ball('镶嵌球头',mount,(0,0,0),6,'metal')
    # Raise each hinge over the shoulder only while the secondary leaf is
    # swinging through its lowest point. A nested sleeve stays seated on both ends.
    mount=A.group('WP17 · 肩端导架',mount)
    A.motion(mount,via=(0,15.4,8.7),span=(.46,.715))
    lower=A.group('WP15 · 伸缩支柱底座',p,(s*34,57,461))
    tube_joint=A.group('WP15 · 导向筒',lower)
    piston_joint=A.group('WP17 · 伸缩轴',mount)
    for obj,target in [(tube_joint,mount),(piston_joint,lower)]:
        constraint=obj.constraints.new('DAMPED_TRACK')
        constraint.target=target
        constraint.track_axis='TRACK_Z'
    A.ring('WP15 · 支柱筒',tube_joint,(0,0,7),(0,0,22.6),5.03,3.7,'steel',.16,n=24)
    A.ring('WP15 · 止动环',tube_joint,(0,0,19.5),(0,0,22.8),5.6,3.6,'metal',.16,n=24)
    A.cyl('WP17 · 内推杆',piston_joint,(0,0,0),(0,0,23.8),3.47,'metal',.17,n=24)
    A.ring('WP17 · 伸缩轴帽',piston_joint,(0,0,2.8),(0,0,6.1),5.5,3.5,'steel',.17,n=24)
    clear=A.group('XC · 天线避让',mount)
    A.drive(clear,'rotation_euler',0,
            f'-min(29,max(0,({s}*yy-pp*1.08-8.0)*.82))*pi/180*smoothstep(.45,.64,u)',
            {'yy':'yaw','pp':'pitch','u':'u'})
    pitch=A.group('01 · XC 上翻',clear,(0,0,0),(a,0,0))
    A.motion(pitch,turn=(-110-a,0,0),span=(.2,.875))
    blade=A.group('02 · XC 外旋',pitch)
    A.motion(blade,turn=(0,0,-91*s),span=(.27,.67))
    def ip(x,z,d):
        return ((x-34)*s,d,(z-484)/ct)
    def surf(name,xz,d,h,mat='white',b=.38):
        return A.plate(name,blade,[ip(x,z,d) for x,z in xz],(0,h,0),mat,b)
    def band(name,l,dy,mat,b=.25):
        return A.plate(name,blade,[ip(*q) for q in l],(0,dy,0),mat,b)
    def diamond(name,l,panels,dy,mats,b=.27):
        return _panel(name,blade,[ip(*q) for q in l],panels,dy,mats,b)
    def midline(seq,depth,m='seam',r=.18):
        A.line('划线',blade,[ip(x,z,depth) for x,z in seq],r,m)
    # Root trunnion, the concealed face is still a complete part.
    A.ring('WP13 · 根部轴环',blade,(0,-6,0),(0,6,0),7.4,4.8,'steel',.19)
    surf('WR3 · 轴耳',[(28,485),(32,477),(46,476),(54,512),(47,524),(35,514)],-2,9,'navy',.34)
    A.cyl('WP14 · 销轴',blade,(s*6,-5,1),(s*6,9,1),3.7,'metal',.1)
    A.ring('踏边',blade,(s*6,-5.7,1),(s*6,-4.9,1),3.45,2.15,'deep',.09)
    # Inner feather. Deep inner body, metallic face, light rear with a bent lip.
    inner_web=surf('WR2 · 主羽内层',[(30,486),(7,571),(26,566),(21,594),(25,598),(29,591),
          (33,608),(36,613),(52,606),(57,611),(60,609),(59,599),
          (75,606),(84,601),(91,616),(96,616),(93,606),(94,585),(87,550),
          (82,545),(73,540),(60,536),(52,510),(49,484)],-2.9,6.5,'deep')
    _fold_bevel(inner_web)
    surf('WR2 · 内舵背壳',[(30,486),(7.7,570),(29,565),(55,548),(56,527),(46,484)],3.1,4.55)
    surf('WR2 · 肩框',[(31,486),(27,495),(39,539),(56,553),(72,535),(51,502),(47,483)],7.53,4.05,'pearl')
    surf('WR2 · 肩框内缘',[(34,490),(31,495),(42,534),(54,545),(66,535),(50,508),(44,490)],11.5,.45,'white',.12)
    surf('WR2 · 后覆羽外片',[(57.8,548),(57.8,598),(74.7,605.6),
         (84.9,600.3),(90,610),(94,608.3),(93.5,584.5),(84.1,545.5),(74,539)],3.38,6,'white')
    band('WR2 · 后覆羽内片',[(29.8,551,9.2),(23,589,10.1),(33,612,9.7),
           (56.8,601.8,7.7),(56.8,568.3,7.7)],-6.95,'pearl')
    band('后覆羽斜边',[(30.5,551,9.29),(56,568,7.9),(56,571,7.9),(29.7,554.5,9.29)],.2,'white',.06)
    surf('WO6 · 复合晶胶',[(30,489),(8,570),(31,563),(39,572),(27,586),
            (36,601),(58,593),(76,605),(89,598),(85,564),(67,538),(48,488)],-5.5,2.9,'blue')
    diamond('WQ11 · 内侧叉羽',[(7.8,570,-5.4),(30,487,-4),(42.5,535,-9.25),
             (24.6,566,-6.25),(18.5,540.5,-8.6)],[(0,1,4),(1,2,4),(4,2,3,0)],2.8,
             ['azure','deep','blue'])
    diamond('WQ11 · 主棱右',[(21,597,-8.4),(26,596,-8.4),(43,543,-13.1),(39,536,-12.1),
                 (35.5,557.3,-14),(21.5,593.6,-9.2)],[(0,1,4,5),(1,2,4),(2,3,4),(3,5,4)],4.4,
                 ['blue','azure','deep','blue'])
    diamond('WQ11 · 主棱中',[(30.5,618.9,-8),(34,618.5,-7.6),(45,562.7,-10.5),
             (41.3,559.5,-11),(34.6,605,-12)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],8,
             ['azure','blue','blue','deep'])
    diamond('WQ11 · 顶棱',[(36.5,609,-6.7),(53.4,602.8,-7),(46.4,566.1,-8.1),
             (41.7,580.2,-8.7),(47.6,589,-11)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],5.5,
             ['blue','azure','blue','deep'])
    diamond('WQ11 · 上罩',[(57,609.7,-8.7),(60.6,610,-5.6),(54.8,582.5,-11.1),
              (47.4,565.4,-10),(55.3,594,-10.5)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],5.2,
              ['azure','deep','blue','blue'])
    diamond('WQ11 · 水晶鞍面',[(57.9,598,-6.2),(75,605.1,-7.5),(85.8,599,-7.5),
                (81.5,588.8,-9.7),(55.5,583.6,-9),(70,592,-10.1)],
                [(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5)],5.4,
                ['blue','azure','blue','blue','deep'])
    band('WO6 · 透光带',[(54.5,581.8,-8.1),(83,587.1,-8.1),(81.7,582,-8.1),(53,577,-8.1)],3,'azure')
    band('WO6 · 斜反光',[(50,566,-8.1),(72,556,-8.1),(63,552,-8.1),(48,559.4,-8.1)],3,'azure')
    diamond('WQ11 · 侧棱',[(90.7,616,-7),(96,616,-5.8),(78,565,-8.2),
                  (72,558,-8),(86.2,596,-10)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],6.25,
                  ['azure','blue','deep','blue'])
    band('WQ11 · 窄羽',[(74,566,-6.8),(83.6,579.9,-6.8),
                    (85.7,567.7,-6.8),(73,543.4,-6.8),(53.8,541.1,-6.8),(51.6,551,-6.8)],3.9,'blue')
    surf('WQ11 · 羽轴',[(34,486.2),(38,528),(48.2,558.3),(58,554.5),
         (51.3,541.2),(46.4,491.7)],-8.6,4.8,'blue')
    midline([(41.7,555.2),(38.4,542.8),(33.5,512)],-8.8,'deep',.29)
    midline([(87,586),(83.1,577),(79.5,569)],-8.3,'deep',.35)
    # External hinges and the white spar in front of the blue crown.
    holder=A.group('WR11 · 轴槽避让',blade)
    A.motion(holder,closed=(s*12.2,5.3,0),span=(.32,.65))
    tube=Vector(ip(65,495,-9.3))
    top=Vector(ip(89.4,576,-9.3))
    v=top-tube
    for k,(aa,bb,r,col) in enumerate(((0,.34,6.15,'steel'),(.33,.93,5,'pearl'),
                 (.91,1,4.45,'white'),(.86,.89,5.25,'silver'),(.33,.39,6.1,'white'))):
        A.cyl('B1 · 白色收纳轴 %02d'%(k+1),holder,tube+v*aa,tube+v*bb,r,col,.19,n=12)
    A.cyl('E9 · 端盖',holder,top,top+.041*v,4.53,'white',.18,n=12,r2=3.9)
    A.plate('WR11 · 轴护板',holder,[ip(x,z,-13.8) for x,z in [(59,505),(64,519),(73,540),(83,548),(69,512),(68,502)]],(0,9,0),'white',.3)
    surf('WP18 · 轴座',[(57,481),(47,481),(47,488),(66,497),(70,514),(79,516),(74,485)],-5.5,11,'steel')
    surf('WP19 · 连杆外壳',[(58,485),(61,491),(65,499),(70,516),(80,518),(74,489),(68,487)],-7,5,'navy')
    _bolt(blade,s*35,-7.05,8,2.5,-1)
    A.rod('WP12 · 内折止口',blade,ip(42,496,11),ip(74,512,11),10,5,'white',.36)
    midline([(42.2,496.5),(58,503.56),(66,507.5)],13.48,'ice',.21)
    # Second hinge at X=75. Its mounting block passes through the stacked tabs.
    rocker=A.group('WP12 · 净空折臂',blade,ip(43,511,4))
    A.motion(rocker,turn=(0,0,-90*s),span=(.452,.635))
    A.box('WP18 · 支臂下片',rocker,(16*s,0,-4),(32,8,3),'metal',.27,cut=1.1)
    A.box('WP19 · 支臂上片',rocker,(16*s,0,4),(32,8,3),'metal',.27,cut=1.1)
    A.cyl('WP12 · 母销',rocker,(0,0,-7),(0,0,7),5.1,'steel',.18)
    race=A.group('WP12 · 轴槽伸展',rocker,(s*32,0,0))
    A.motion(race,via=(s*15.4,0,0),span=(.452,.635))
    A.cyl('WP12 · 子销',race,(0,0,-7),(0,0,7),5.1,'steel',.18)
    A.box('WP12 · 伸缩芯',race,(-s*10,0,0),(20,5.2,5.2),'steel',.29,cut=.9)
    bearing=A.group('WP12 · 二级转节',race)
    A.motion(bearing,turn=(0,0,90*s),span=(.452,.635))
    A.cyl('WP12 · 横销',blade,ip(75,511,-9),ip(75,511,15),5.5,'metal',.21)
    A.ring('WP12 · 垫圈',blade,ip(75,511,-8.85),ip(75,511,-10),5.4,3.8,'black',.1)
    A.cyl('WP12 · 钛销',blade,ip(75,511,-8.75),ip(75,511,-10.5),2.87,'silver',.08,n=8)
    anti=A.group('03 · 外羽回正',bearing)
    A.motion(anti,turn=(0,0,91*s),span=(.27,.67))
    second=A.group('03 · 外羽仰角',anti)
    A.motion(second,turn=(-56,0,0),span=(.18,.66))
    w=A.group('04 · 外羽展开',second)
    A.motion(w,turn=(0,0,-92*s),span=(.525,.683))
    def op(x,z,d):
        return (s*(x-75),d,(z-511)/ct)
    def cover(name,pts,d,depth,mat,b=.29):
        return A.plate(name,w,[op(x,z,d) for x,z in pts],(0,depth,0),mat,b)
    def raised(name,pts,facets,depth,mats,b=.25):
        return _panel(name,w,[op(*v) for v in pts],facets,depth,mats,b)
    outer_web=cover('WR1 · 叉羽芯',[(73,521),(81,536),(141,600),(173,617),(113,518.7),(167.5,550),
            (151.3,513),(119,482.7),(113,484),(102,474),(100,463),(87,473),(82,461),
            (72.5,471),(68,490),(74,496),(79,510)],5,4.6,'deep',.32)
    _fold_bevel(outer_web)
    # Wide rear-facing white skins. Each has its own crease at the edge.
    raised('WR1 · 主羽背壳',[(76,524,10),(142,600,10),(172.7,616.7,8),(113.1,519,9.3),
                  (104,517,11.7),(143.3,578,15.2),(84,524,15.4)],
             [(0,1,6),(1,2,5,6),(2,3,5),(3,4,6,5),(4,0,6)],-4.2,
             ['pearl','white','white','pearl','white'])
    small_feather=raised('WR1 · 次羽背壳',[(106,514,12.3),(167.3,550,10),(151.1,514,9.9),
            (119,483.4,10.2),(108,485,10.9),(115,503.4,15.1),(150,523,15.1)],
            [(0,1,6,5),(1,2,6),(6,2,3,5),(3,4,0,5)],-4.4,['pearl','white','white','pearl'])
    cover('WR1 · 覆羽外片',[(69,490),(75,513),(83,524),(94,526),(111,512),
             (119,486),(105,475),(100,464),(87.3,473.5),(82,462),(73,472)],
             9.11,5.1,'white')
    cover('WR1 · 中鳞',[(83,485),(92,505),(106,505),(119,486),(105,475),
                  (100.5,465),(87,474)],14.27,2.8,'pearl')
    # Distinct royal and azure facets and unlit back edges.
    raised('WQ10 · 长羽晶刃',[(79.4,535.7,3.1),(142.1,600,3.6),(172.6,616.8,5.3),
            (141.2,564.6,4.2),(82.1,532,-1.8),(129.8,585.1,-3.2)],
            [(0,1,5),(1,2,5),(5,2,3,4),(0,5,4)],4.9,['blue','azure','blue','deep'])
    cover('WO8 · 主羽透条',[(80.6,534),(141,565.2),(135.6,555.9),(80.1,525.1)],1.7,4.5,'azure')
    raised('WQ8 · 主翼心',[(76.2,525.4,-.2),(135.3,555.2,3.5),(112.1,518,3.5),
            (99.3,511,1),(91,502,-.6),(83,506,-3.6),(104,519,-2.1)],
            [(0,1,6),(6,1,2),(6,2,3),(6,3,4,5),(5,0,6)],6.5,
            ['blue','blue','azure','blue','deep'])
    raised('WQ8 · 次羽上刃',[(102.4,511,3),(167,549,.9),(155,521,2),
               (102.1,501,-2.3),(130,518,-2.4)],[(0,1,4),(1,2,4),(4,2,3),(3,0,4)],4.95,
               ['blue','azure','blue','deep'])
    cover('WO8 · 次羽透条',[(100,503),(155,523),(150.8,514.3),(101.3,497.1)],1.1,5,'azure')
    raised('WQ8 · 副翼',[(101.4,496,0),(150.2,513.5,3),(119,483,1.9),(111,483.2,-.3),
               (107.5,489,-2.25)],[(0,1,4),(4,1,2),(2,3,4)],5.35,['blue','blue','deep'])
    cover('WQ8 · 羽根',[(68.6,490),(72,505),(79.4,505.4),(83,524),(91.6,510),
                        (101.8,498),(109,481),(103.5,475),(99.8,464.5),(87,474),
                        (82,462.3),(73,471.6)],-.6,6.4,'blue')
    cover('WP12 · 末端轴耳',[(70,517),(76,520),(86,516),(90,505),(82,490),
                  (74,490),(72,500)],-3,12,'navy')
    for a,b,r,mat in [(0,13,5.6,'steel'),(1.5,3,5.8,'metal'),(10,12,6.17,'metal')]:
        A.cyl('WP19 · 短轴',w,op(75,511,a),op(75,511,b),r,mat,.22,n=24)
    _ink('背翼红线',w,small_feather,op(147,516,11),op(141,510,11),.83)
    _ink('背翼标记',w,small_feather,op(140,509,11),op(138,507,11),.85)
    for x,z in ((84,491),(103,493),(86,511)):
        pos=op(x,z,0)
        _bolt(w,pos[0],14.34,pos[2],1.33,1,'ice','metal')




_ARM_SWEEP = (.09,.9)
_SHAFT_DIR = (.29,.95)
_YAW, _BANK, _PITCH = -9.,-11.2,20.
_CYAW, _CBANK, _CPITCH = -6.,-8.3,13.
_RACK_V = 296.
_RACK_CLOSED = 375.
_DE0=393.


def _crossbar(p):
    A.section('05C · XH / 双翼副臂','XH')
    # The axle and its cover are stationary. Each outrigger rotates on the
    # same axle but carries a counter-rotating knuckle at the plate end.
    b=A.group('XH3 · 横轴座',p,(0,109,432))
    A.side('XH4 · 弓形支架',b,[(-45,43),(-26,43),(-23,34),(-17,30),(-17,20),
         (2,13),(9,7),(8,-8),(-4,-12),(-21,-6),(-25,4),(-25,27),(-33,34),(-45,34)],
         -8.3,16.6,'steel',.58)
    A.box('XH11 · 鞍座搭扣',b,(0,-33,42),(19,19,10),'metal',.54,cut=2.2)
    A.box('XH11 · 深槽',b,(0,-28,46.7),(13,7,2.3),'seam',.24,cut=1.4)
    A.box('XH11 · 定位头',b,(0,-27,47.3),(7,3.3,2.5),'silver',.25)
    A.cyl('XH4 · 横轴',b,(-39,0,0),(39,0,0),6,'metal',.17,n=32)
    A.ring('XH3 · 一体轴壳',b,(-10,0,0),(10,0,0),11.2,6.1,'steel',.25)
    A.box('主轴锁座',b,(0,0,0),(18.8,24.4,22.3),'steel',.54,cut=3)
    A.face('主轴定位片',b,[(-7,-3),(-7,6),(-4,8),(4,8),(7,6),(7,-3),
           (3,-7),(-3,-7)],12.1,1.1,'metal',.21)
    _bolt(b,0,13.2,1,3.4)
    for s,lr in SIDES:
        A.ring('XH4 · 内挡圈 '+lr,b,(s*10,0,0),(s*14,0,0),9.5,6.12,'black',.18,n=32)
        A.ring('XH4 · 外挡圈 '+lr,b,(s*34,0,0),(s*37,0,0),9.4,6.15,'metal',.18,n=32)
        A.cyl('端塞 '+lr,b,(s*37,0,0),(s*40,0,0),7,'steel',.1,n=16)
        A.cyl('端孔 '+lr,b,(s*40,0,0),(s*40.45,0,0),4.5,'black',.1,n=8)
        A.box('主轴指示 '+lr,b,(s*8.7,-15,20),(.9,7,4.2),'navy',.12)
    return b


def _outrigger(b,s,lr):
    A.section('05C · XH / 双翼副臂','XH.'+lr)
    m=A.group('XH9-13 · 支臂翻转',b,(23*s,0,0))
    A.motion(m,turn=(-180,0,0),span=_ARM_SWEEP)
    A.ring('XH9 · 转轴筒',m,(-9.2,0,0),(9.2,0,0),11.2,6.1,'steel',.38,n=40)
    for sign in (-1,1):
        A.ring('支臂钢环',m,(sign*7,0,0),(sign*8.3,0,0),11.45,10.5,'metal',.14,n=36)
    ax,az=102.,103.
    length=sqrt(ax*ax+az*az)
    l=A.group('XH · 复合臂架',m,(0,0,0),(0,s*degrees(atan2(ax,az)),0))
    A.loft('XH9-13 · 臂骨',l,[_chamfer_loop(*k) for k in (
        (4,9,-8,8,2),(18,12,-10,10,2.4),(31,14,-10,9,3.2),
        (62,11,-9,9,2.6),(80,10,-8,8,3),(100,12,-10,11,2.8),
        (119,11,-9,9.8,2),(136,9,-9,9,3),(145,8,-7,7,2))],'steel',.46)
    for sign in (-1,1):
        A.face('XH1-5 · 斜肩护板',l,[(-11,17),(8,15),(13,20),(15,35),
               (12,67),(7,76),(-8,76),(-13,65),(-14,34)],sign*9,sign*3.2,'steel',.43)
        A.face('梯形沉槽',l,[(-11,35),(11,32),(10,65),(7,69),(-8,69),(-10,64)],
                   sign*12.17,sign*.72,'black',.22)
        A.face('装甲盖',l,[(-10,36),(10,33),(9,64),(6.2,67.4),(-7,67.4),(-9.1,63)],
                   sign*12.78,sign*1.39,'metal',.26)
        A.face('端部副甲',l,[(-10,77),(-5,73),(9,74),(12,81),(15,101),(10,119),
                     (-8,119),(-14,109),(-14,95)],sign*7.8,sign*5.1,'steel',.5)
        A.box('矩槽',l,(0,sign*12.9,102),(21.3,1.1,13.4),'black',.2,cut=.35)
        A.box('矩槽内衬',l,(0,sign*13.4,102.6),(17.9,.3,8.1),'steel',.12)
        A.rod('槽口亮边',l,(-9.8,sign*13.8,106.6),(9.8,sign*13.8,106.6),.77,.87,'metal',.09)
        _bolt(l,0,sign*12.2,24,2.7,sign)
        for j in (0,1,2):
            A.box('防滑齿',l,(0,sign*10.1,121.5+3.5*j),(14.5,2.4,1.15),'metal',.17)
    A.cyl('XH2-6 · 小肘轴',l,(-15,0,80),(15,0,80),6.8,'metal',.17)
    for f in (-1,1):
        A.cyl('小肘端盖',l,(f*14.9,0,80),(f*15.9,0,80),5.8,'steel',.18)
        A.ring('小肘环',l,(f*15.66,0,80),(f*16.55,0,80),4.75,3.3,'black',.1)
        A.cyl('反牙扣',l,(f*15.8,0,80),(f*16.65,0,80),2.85,'metal',.1,n=8)
    A.loft('XH8-14 · 桥接末端',l,[_chamfer_loop(*v) for v in (
               (125,10,-10,10,3),(131,13,-12,12,3),(143,12,-12,12,2),(147,9,-8,8,2))],
               'steel',.47)
    end=A.group('WV26 · 反向转座',m,(s*ax,0,az))
    A.motion(end,turn=(180,0,0),span=_ARM_SWEEP)
    A.cyl('WV26 · 关节销',end,(-14,0,0),(14,0,0),7.65,'steel',.27)
    A.cyl('WV27 · 滚套',end,(0,-4,0),(0,15.1,4),8.55,'black',.26,n=32)
    A.box('WV27 · 轴承块',end,(0,12,4),(18,19,19),'steel',.57,cut=3.5)
    A.rod('WV10 · 垂直轴',end,(0,9,3),(0,29,7),14,12,'steel',.33,up=(1,0,0))
    A.ball('WV10 · 活节',end,(0,30,7),8.45,'metal')
    handle=A.group('DE · 陈列姿态 '+lr,end,(0,30,7))
    yaw=A.group('支承角',handle,(0,0,0),(0,0,_YAW*s))
    A.motion(yaw,turn=(0,0,(_CYAW-_YAW)*s),span=_SHAFT_DIR)
    bank=A.group('内倾',yaw,(0,0,0),(0,_BANK*s,0))
    A.motion(bank,turn=(0,(_CBANK-_BANK)*s,0),span=_SHAFT_DIR)
    pitch=A.group('主翼仰角',bank,(0,0,0),(_PITCH,0,0))
    A.motion(pitch,turn=(_CPITCH-_PITCH,0,0),span=_SHAFT_DIR)
    A.cyl('WV26 · 螺轴',pitch,(0,1.4,0),(0,22,0),5.8,'steel',.12)
    for y in (5,8,11):
        A.ring('轴环',pitch,(0,y,0),(0,y+1.7,0),6.7,5.77,'metal',.12)
    # Carrier in the fifth position from the top when deployed.
    A.face('XC2 · 滑座',pitch,[(-12,-10),(-12,7),(-8,13),(8,13),(12,7),(12,-10),
                  (7,-14),(-7,-14)],9.9,10.5,'steel',.46)
    A.ring('XC6 · 关节衬套',pitch,(0,6.5,0),(0,12,0),9.7,6.4,'black',.23)
    A.ring('XC6 · 防松锁圈',pitch,(0,6.16,0),(0,7.52,0),8.65,6.03,'metal',.13)
    for k in (-1,1):
        A.box('XC7 · 滑扣',pitch,(k*13.1,16,2),(5,14,23),'metal',.32,cut=1)
        A.box('XC1 · 释放钮',pitch,(k*6.9,12,12),(7.5,10,5.2),'navy',.26)
    plate=A.group('XC4 · 纵轨换位',pitch,(0,46,_RACK_V-_DE0))
    A.motion(plate,closed=(0,0,_RACK_CLOSED-_RACK_V),span=(.42,.85))
    return handle,plate


class _WingFace:
    """Layout space in the DE marking drawing: X across, v down, h toward rear.
    A new anchored space can rotate its entire local subset about a y-pin.
    """
    def __init__(self,o,x=0,v=_DE0,h=0):
        self.o,self.x,self.v,self.h=o,x,v,h
    def pt(self,x,v,h=0):
        return (x-self.x,h-self.h,self.v-v)
    def fork(self,label,x,v,h,rot=0,period=(.16,.82),shift=(0,0,0),arc=0):
        o=A.group(label,self.o,self.pt(x,v,h))
        A.motion(o,closed=shift,turn=(0,rot,0),span=period,arc=(0,arc,0))
        return _WingFace(o,x,v,h)
    def face(self,name,poly,h,t,mat='white',b=.33):
        return A.face(name,self.o,[(x-self.x,self.v-v) for x,v in poly],h-self.h,t,mat,b)
    def fold(self,name,points,thick,mat='white',b=.31):
        return A.plate(name,self.o,[self.pt(*v) for v in points],(0,thick,0),mat,b)
    def tiles(self,name,points,tiles,thick,mats,b=.3):
        return _panel(name,self.o,[self.pt(*v) for v in points],tiles,thick,mats,b)
    def cyl(self,name,x,v,h1,h2,r,mat='steel',b=.16,n=32,r2=None):
        return A.cyl(name,self.o,self.pt(x,v,h1),self.pt(x,v,h2),r,mat,b,n,r2)
    def ring(self,name,x,v,h1,h2,r,inner,mat='steel',b=.15,n=36):
        return A.ring(name,self.o,self.pt(x,v,h1),self.pt(x,v,h2),r,inner,mat,b,n)
    def line(self,pts,r=.2,mat='ink'):
        return A.line('面板分隔',self.o,[self.pt(*v) for v in pts],r,mat,n=6)
    def strip(self,name,a,b,w,mat='red'):
        return A.rod(name,self.o,self.pt(*a),self.pt(*b),w,.1,mat,.016)
    def paint(self,name,target,a,b,w,mat='red',lift=0):
        return _ink(name,self.o,target,self.pt(*a),self.pt(*b),w,mat,1 if a[2]>0 else -1,lift)
    def warn(self,x,v,h,w,sign=-1,bright=False,caption='ATTENTION'):
        X,Y,Z=self.pt(x,v,h)
        _callout(self.o,X,Y,Z,w,sign,bright,caption)
    def fasten(self,x,v,h,r=1.8,sign=-1):
        X,Y,Z=self.pt(x,v,h)
        _bolt(self.o,X,Y,Z,r,sign,'metal','ink')
    def warn_dot(self,x,v,h,a=0,scale=1,flipped=False):
        # Small two-part stencil repeated at the points indicated on p.71.
        k=1 if flipped else -1
        c,d=cos(radians(a))*scale,sin(radians(a))*scale
        def f(i,j):
            return (x+c*i-d*j, v+c*j+d*i)
        self.face('54 · 整备标', [f(-1.9,-2),f(1.9,-2),f(1,0),f(-1,0)],h,k*.05,'red',0)
        self.face('编号条', [f(-2.3,.4),f(2.3,.4),f(2.3,1),f(-2.3,1)],h,k*.06,'ink',0)
        self.face('编号线',[f(-1.4,1.45),f(1.4,1.45),f(1.4,1.84),f(-1.4,1.84)],
                  h,k*.06,'red',0)


def _spine(face, name, layout, mat, b=.42):
    """Transverse sections (v, half_width, forward, edge, ridge, ridge half width).
    The side is chamfered and narrows to a raised center strip at the back.
    """
    rings=[]
    for v,w,a,e,d,r in layout:
        c=min(2,w*.12)
        row=[(-w+c,a),(w-c,a),(w,a+1.2),(w,e-1.2),(w-c,e),(r,d),
             (-r,d),(-w+c,e),(-w,e-1.2),(-w,a+1.2)]
        rings.append([face.pt(x,v,h) for x,h in row])
    return A.loft(name,face.o,rings,mat,b)


def _de_body(F):
    # WA / WB. The center joint is a dark multi-layer hub flanked by the
    # two pairs of independently pivoting blue leaves.
    _spine(F,'WB2 · 中央框体',[(99,13,-17,-5,1,4),(143,20,-18,-4,1,5),
            (218,29,-17,-4,1,7),(251,39,-14,-6,1,7),(291,47,-12,-7,1,8),
            (344,37,-12,-5,.5,7),(380,21,-12,-5,.5,7),(393,16,-11,-4,1,5)],'pearl')
    _spine(F,'WB4 · 窗座',[(74.7,12.2,-18.4,-1,2.6,3.8),(81,12.9,-18.4,-1,3,3.8)],
            'white',.27)
    for s,lr in SIDES:
        def M(pts):
            return [(s*x,v) for x,v in pts]
        F.face('WB4 · 窗框 '+lr,M([(10.1,80),(12.7,80),(19.8,128),(15.9,129)]),
               -18.4,20,'white',.28)
        F.face('视窗侧壁 '+lr,M([(8.8,82),(10.6,81),(15,128),(11.9,133)]),
               -16.4,14.5,'metal',.25)
        F.face('窄导轨 '+lr,M([(14.2,103),(16.9,102),(21,143),(19.2,143)]),
               -11.5,14,'white')
    F.face('WB4 · 内屏', [(-10.5,100),(10.5,100),(13.1,158),(-13.1,158)],
                 3.6,-21.2,'steel',.47)
    F.face('抛光遮光片',[(-9.7,101),(9.7,101),(10.8,143),(-10.8,143)],
             3.65,.8,'glass',.21)
    F.face('143 · 视窗衬板',[(-10,83.9),(10,83.9),(10.6,99.5),(-10.6,99.5)],
          -3,4.5,'ice',.2)
    for s,_ in SIDES:
        F.strip('143 · V 印文',(0,91,1.6),(s*8.6,88,1.6),1.24)
        F.strip('143 · 微线',(s*1.8,92,1.6),(s*6,90.8,1.6),.25)
    F.warn(0,138.1,4.53,11.5,1,True,'DO NOT STEP')
    # Underside seen from the hero/front camera; dark inlet, white brace,
    # laminated back plate, inset Y-seam and paired markings.
    F.face('WM1 · 上背甲',[(-12,83),(12,83),(24.6,181),
                       (34,229),(25.5,250),(-25.5,250),(-34,229),(-24.6,181)],
                -19,8.3,'white',.41)
    F.face('WM1 · 上背甲顶片',[(-10.5,82.5),(10.5,82.5),(19.5,132.3),
                 (3,150),(-3,150),(-19.5,132.3)],-24.1,6,'pearl',.4)
    F.face('WM1 · 支承面',[(-18,124),(-23.8,130),(-27.5,177),(-24.6,183.5),
                  (24.6,183.5),(27.5,177),(23.8,130),(18,124),(0,151)],
                 -23.46,6,'white',.41)
    F.line([(-19,129,-24.15),(-2.1,148.4,-24.15),(2.1,148.4,-24.15),
            (19,129,-24.15)],.235,'metal')
    F.line([(-8.5,141.2,-24.2),(8.5,141.2,-24.2)],.16,'metal')
    F.line([(-1.7,149.3,-23.51),(-1.7,159.5,-23.51),(1.7,159.5,-23.51),
                 (1.7,149.3,-23.51)],.19,'ink')
    F.line([(-9.6,90,-24.17),(9.6,90,-24.17)],.19,'ice')
    F.warn(0,107,-24.125,11,-1,False,'DANGER')
    F.strip('128 · 信号',(-5.1,112,-24.19),(5.1,112,-24.19),1.37,'red')
    F.strip('128 · 印刷',(-6.3,103.1,-24.19),(6.3,103.1,-24.19),.9,'ink')
    F.face('WV13 · 炭黑底座',[(-18.5,181.2),(18.5,181.2),(25.9,266.4),(-25.9,266.4)],
           -20.6,8,'black',.62)
    F.face('WV13 · 折光面',[(-16.4,185.1),(16.4,185.1),(23.1,263),(-23.1,263)],
           -22.1,2.9,'steel',.52)
    F.line([(-15.7,186,-22.1),(-22.1,261.6,-22.1),(22.1,261.6,-22.1),
                (15.7,186,-22.1)],.28,'black')
    A.cyl('WV28 · 横承',F.o,F.pt(-17.4,182,-21),F.pt(17.4,182,-21),1.97,'metal',.1)
    F.face('WM1 · 下骨架',[(-30,260),(30,260),(39,296),(46,323),(36,361),
              (24,385),(0,399),(-24,385),(-36,361),(-46,323),(-39,296)],
           -17.6,7.6,'pearl',.38)
    F.face('XC4 · 内衬',[(-18,264),(18,264),(14,324),(27,341),(27,362),
                  (17,374),(19,391),(-19,391),(-17,374),(-27,362),(-27,341),(-14,324)],
           -19.6,5.3,'steel',.38)
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        F.face('WP6 · 纵梁 '+lr,M([(21,147),(28,185),(38,232),(29.5,254),
                  (22.4,199)]),-18.7,13.5,'pearl',.37)
        F.face('WO3 · 侧光导 '+lr,M([(16.4,133),(20,136),(49,213),(38,241),
               (25,228),(19,176)]),-12,22.5,'deep',.4)
        F.face('主隔板 '+lr,M([(26,267),(35,257),(48,278),(52,308),(49,338),
                  (33,376),(21,373),(19,353),(28,333),(13,311),(13,278)]),
              -18.45,5,'white',.38)
        F.line([(s*23,275,-18.54),(s*37,308,-18.54),(s*27.5,314,-18.54),
               (s*22,333,-18.54),(s*32,351,-18.54)],.195,'ink')
        F.line([(s*44,294,-18.54),(s*34,306.75,-18.54)],.165,'ink')
        F.fasten(s*23.9,277,-18.54,1.48)
        F.fasten(s*28,350,-18.54,1.48)
        F.face('鳍内衬 '+lr,M([(38,267),(46,262),(65,292),(54,319),
                       (40,304),(34,272)]),-14.9,14.7,'ice',.37)
        F.face('护脊 '+lr,M([(43,264),(54,253),(73,289),(65,316),
                  (49,308),(44,286)]),-17.2,5,'white',.29)
        F.line([(s*42,263,-17.31),(s*51,268,-17.31),(s*65,290,-17.31)],.22)
    # Sixteen actual tooth faces along the guide, with channel, recessed
    # fasteners, and travel space for the independently anchored slider.
    F.face('XC4 · 齿条背板',[(-12,253),(12,253),(13,260),(13,391),
             (-13,391),(-13,260)],-24,5,'steel',.36)
    for s,lr in SIDES:
        A.box('XC4 · 轨肩 '+lr,F.o,F.pt(10.38*s,322,-27.4),(2.4,7.6,137.5),'black',.32,cut=.42)
        A.box('XC4 · 轨面 '+lr,F.o,F.pt(10.38*s,322,-31.12),(1.38,.69,134.6),'metal',.1)
    for j in range(16):
        v=259.55+8.36*j
        F.face('XC4 · 定位齿 %02d'%(j+1),[(-8.85,v+1.86),(-8.85,v-.4),
            (-5.52,v-2.08),(5.52,v-2.08),(8.85,v-.4),(8.85,v+1.86)],
               -29,5.7,'steel',.26)
        A.box('齿面 %02d'%(j+1),F.o,F.pt(0,v-.32,-29.05),(11,.38,1.8),
              'metal',.16)
    F.face('滑轨端盖',[(-11,389),(11,389),(11,393),(-11,393)],-31.2,9.4,'navy',.3)
    for x in (-6,6):
        F.fasten(x,391,-31.26,1.34)
    F.cyl('WA9 · 旋盘',0,393,-11,9.3,18.6,'steel',.39,48)
    F.cyl('WA9 · 锁盖',0,393,9.2,15.4,17.5,'black',.27,48)
    F.ring('WA9 · 出沿',0,393,13.6,16.8,17.8,15.1,'metal',.18,48)
    F.ring('WA9 · 内圈',0,393,15.1,17.2,14.3,12.7,'navy',.12,48)
    F.cyl('WA9 · 中心',0,393,13,16.65,12.8,'steel',.26,48)
    F.strip('WA9 · 斜槽',(-8.8,402,16.7),(8.8,384,16.7),4.25,'seam')
    F.strip('WA9 · 斜槽衬',(-7.5,401,16.8),(7.5,385,16.8),1.68,'black')
    for s,lr in SIDES:
        F.warn(s*8.2,393,16.675,6,1,True,'LOCK')
    F.face('WA8 · 下导向',[(-1.8,393),(1.8,393),(1.8,470),(-1.8,470)],14.6,-4,'steel',.25)
    # Two white fans of the lower plate travel together along the exposed rail.
    slider=F.fork('WB5 · 下盾滑移',0,463,0,period=(.13,.41),shift=(0,0,53.5))
    _spine(slider,'WB5 · 护盾下段',[(405,12,-7,-3,3,3.7),(426,28,-8,-3,5,4),
        (466,41,-9,-4,9,4),(506,37,-9,-4,12,4),(552,27,-8,-4,9,3),
        (600,14,-5,-2,6,2)],'white')
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        horn=slider.tiles('WB5 · 尖肋 '+lr,[(s*x,v,h) for x,v,h in [
            (10,599,6),(14,619,3),(17,615,3.6),(39,486,4.8),
            (30,506,11),(16.6,598,10.2)]],[(0,1,5),(5,1,2,3,4),(4,5,0)],-10.1,
            ['white','pearl','white'])
        slider.tiles('WB5 · 细肋 '+lr,[(s*x,v,h) for x,v,h in [
            (1.2,542,12),(1.2,599,7), (11.2,599,6.6),(17.5,544,13),
            (31,506,14.8),(3,511,17)]],[(0,1,2,3),(0,3,4,5)],-6.6,
            ['pearl','white'],.24)
        slider.line([(s*1.1,510,13.4),(s*1.1,544,12.2),(s*1.1,596.8,7.3)],.24,'ink')
        slider.paint('58 · 末端警示',horn,(s*20.1,578,8.54),(s*18.5,584,8.2),1.1,'orange')
        slider.face('WA5 · 导条 '+lr,M([(29,478),(32,500),(18,546),(12,546),
                        (17,526),(23,506)]),-10.3,6,'silver',.31)
    slider.line([(-8.5,599,-5.21),(0,599,-5.21),(8.5,599,-5.21)],.2,'ink')
    for x in (-11.2,11.2):
        A.cyl('WA5 · 活塞',slider.o,slider.pt(x,469,-11),slider.pt(x,544,-11),2.4,
              'metal',.14,n=20)
        A.cyl('WA5 · 导筒',slider.o,slider.pt(x,502,-11),slider.pt(x,533,-11),3.55,
              'steel',.22,n=20)


def _de_fans(F):
    # WA4, WA16 and transparent outer fan on separate leaves about the hub.
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        def T(pts):
            return [(x*s,v,h) for x,v,h in pts]
        for up in (1,-1):
            angle=-s*up*(26.1 if up==1 else 18.45)
            plane=F.fork(('WA4 · 上旋片 ' if up==1 else 'WA16 · 下旋片 ')+lr,
                          0,393,4,rot=angle,period=(.1,.47))
            blade=[(11,387),(27,363),(61,300),(85,295),(48,363),(33,390),(13,394)]
            if up==-1:
                blade=[(9,395),(33,398),(49,431),(85.7,532),(63,530),
                     (34,493),(15,427),(9,410)]
            plane.face('WA4 · 晶骨羽',M(blade),2.1,6.1,'psy',.46)
            if up==1:
                lit_fan=plane.face('WA4 · 外层压片',M([(14,384),(36,369),(63,302),
                 (83.5,297),(47,365),(32.1,389),(15.7,392.2)]),8,1.28,'blue',.26)
                plane.face('WA4 · 包边',M([(34.2,389.4),(46.9,362.8),(56.9,351.3),
                  (43.3,386.4)]),8.2,2.79,'white',.32)
                plane.paint('WA4 · 下缘切缝',lit_fan,(s*19.5,382.4,9.3),(s*42.4,366.9,9.3),
                            (1.16,1.72),'navy')
                plane.paint('WA4 · 切缝亮边',lit_fan,(s*20.6,383.13,9.3),(s*40.7,369.7,9.3),
                            .49,'azure')
                plane.warn_dot(s*41.4,382.9,11.07,33*s,1,True)
                # Raised guide facing the model, folded clear of the rack.
                plane.face('WA4 · 导光外挡',M([(23.5,363),(33.5,351),(53,308),
                          (66,302),(46,360),(24,372)]),-12.5,12.8,'deep',.32)
                plane.face('WA4 · 蓝弦',M([(20,359),(49,316),(69,307),(44,356),
                          (21,367)]),-19.1,7.3,'psy',.35)
                plane.strip('光槽',(s*39.2,351.1,-19.2),(s*54,320,-19.2),1.13,'azure')
            else:
                plane.face('WA16 · 下包边',M([(28,399),(43.6,402),(58,435),
                  (44,425)]),8,2.5,'white',.25)
                plane.face('WA16 · 内晶片',M([(11.9,404.5),(15.6,403.9),(28,398),
                      (44,428),(82.6,531),(61,529),(45,503),(32,484),(16,425)]),
                       8,1.21,'blue',.28)
                plane.face('WA16 · 外翼下衬',M([(19,474),(33,475),(59,485),
                  (71,496),(86.6,532),(61.4,530),(42.6,511),(20,485)]),
                  5.46,5.65,'fx2',.37)
                plane.line(T([(29,484,11.22),(51,512,11.22),(54,484,11.22)]),.23,'deep')
                plane.line(T([(25,414,9.3),(45.4,426,9.3)]),.32,'deep')
                plane.warn_dot(s*39,405.2,10.56,-31*s,.95,True)


def _de_nose(F):
    # Large cast clear panels under the center line of stepped hexagons.
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        def T(pts):
            return [(x*s,v,h) for x,v,h in pts]
        F.face('WO3-4 · 上蓝片 '+lr,M([(14.8,126),(20.7,135),(38.5,181),
                    (49.7,213),(38.7,229.1),(20,221.3)]),6.6,4.76,'blue',.5)
        F.face('WO3-4 · 蓝芯 '+lr,M([(18.3,135.8),(21,139.4),(45.1,210),
                    (36,223),(24,216.3)]),11.25,2.27,'fx',.24)
        F.strip('上蓝缝',(s*23,188,13.63),(s*32.5,176.1,13.63),1.47,'deep')
        # Bevelled optical joint cut through the upper facet of the crystal.
        # The carrier and the face share all boundary vertices.
        crystal=F.tiles('WO5 · 透明主框 '+lr,T([(0,209,14),(24.8,210,12.6),(31,256,12.5),
               (41.2,326,12.6),(16.1,367.4,16.2),(0,373,18.7),
               (4.9,313,20),(8.9,264,18.1),
               (32.8054,268.39,12.52),(33.0196,269.86,11.26),(33.2338,271.33,12.56),
               (10.4176,314.976,18.87),(11.5792,315.392,17.39),(12.7408,315.808,18.4)]),
               [(0,1,2,7),(0,7,6,5),(7,2,8,11,6),(8,9,12,11),(9,10,13,12),
                (10,3,13),(6,11,12,13,3,4,5)],-6.7,
               ['deep','deep','fx','navy','deep','fx','fx2'],.26)
        F.paint('WO5 · 下段镶边',crystal,(s*40.08,326.7,12.7),(s*17.4,363.1,16.61),
                 (2.43,2.28),'navy')
        F.paint('WO5 · 银白斜肋',crystal,(s*39.46,326.34,12.7),(s*17.47,362,16.14),
                 (1.68,1.38),'pearl',.047)
        F.paint('WO5 · 内嵌刃缘',crystal,(s*38.06,326.41,13.1),(s*16.8,360.55,16.78),
                 (.59,.42),'azure')
        F.paint('WO5 · 斜肋止口',crystal,(s*28.3,345.4,14.6),(s*24.4,351.8,15.3),
                 (3.49,3.01),'ice',.102)
        F.paint('WO5 · 止口压条',crystal,(s*26.65,344.9,14.6),(s*29.7,346.8,14.6),
                 .69,'metal',.158)
        F.face('WO5 · 下三角 '+lr,M([(26,358.9),(39,332),(39.7,353),(18,380),
           (17.7,368.2)]),7,4.46,'deep',.33)
        # WM3 and WM4 fold inboard to cover the upper blue strip.
        outer=F.fork('WM3-4 · 顶部折片 '+lr,s*18.4,132,0,rot=12.5*s,
                      period=(.39,.62))
        F.cyl('WP1 · 长销 '+lr,s*18.4,132,-16.4,19,3.31,'steel',.18,n=20)
        outer.cyl('WM3 · 轴凸 '+lr,s*18.4,132,-16.7,-12.9,4.38,'white')
        outer.ring('WP1 · 定位圈 '+lr,s*18.4,132,-16.9,-18.2,3.6,2.62,'metal')
        sail=outer.tiles('WM3-4 · 顶部导风体 '+lr,T([(16.7,122,14),(24,115.6,12.7),
             (40,154.6,14),(71,226,11.2),(44.7,219.4,14),(22,151,16),
             (36,154,16.96),(56.25,199,15.8)]),[(0,1,6,5),(1,2,6),(2,3,7,6),
               (7,3,4),(4,5,6,7)],-9,['white','pearl','white','pearl','white'],.31)
        outer.fold('WM3 · 上缘背甲 '+lr,T([(16.9,123,-14),(24,115.9,-12),
              (58,188,-11),(33.5,169,-14),(21,146,-14)]),24,'white')
        low_sail=outer.tiles('WM4 · 下缘背甲 '+lr,T([(33.8,169,-14.1),(58.5,189.2,-11.24),
                (70.6,226.1,-10.6),(44.8,219,-14.1),(53,206,-15.21)]),
                [(0,1,4),(1,2,4),(4,2,3),(3,0,4)],22.1,['pearl','white','pearl','white'])
        outer.line(T([(20,137.1,16.1),(39.9,151.9,14.3)]),.165,'ink')
        outer.line(T([(45,212.1,14.2),(60.5,200.8,15.99)]),.235,'metal')
        outer.line(T([(33.5,170.1,-14.4),(57.5,189,-11.3)]),.18,'metal')
        outer.paint('52 · 斜线',low_sail,(s*59.2,217.6,-12.7),(s*63.5,213.3,-12.44),1.11,'red')
        outer.paint('54 · 小标',sail,(s*52.1,198,16.3),(s*56.1,193.9,16.36),.95,'red')
        # Side panels turn on visible stepped pins, preserving both the dark
        # inset bevel and the white outer shell through the full travel.
        wing=F.fork('WN1-4 · 侧甲 '+lr,s*32.6,221,0,rot=17.7*s,period=(.53,.83))
        F.cyl('WP2 · 支承 '+lr,s*32.6,221,-19,24.6,4.55,'metal')
        F.cyl('WP2 · 支承盖 '+lr,s*32.6,221,-20.5,-19,3.68,'white')
        wing.ring('WP2 · 轴套',s*32.6,221,17.3,23,6.41,4.67,'steel')
        wing.face('WN1 · 内支承甲 '+lr,M([(26.8,215),(32.7,209),(37.1,210),(64.4,244),
                  (73.2,263),(78.3,306),(74.8,355),(54.6,334),(48.4,309),
                  (33,269),(28.3,252)]),4,16.7,'pearl',.51)
        wing.tiles('WN1 · 上背流线 '+lr,T([(26.7,215,25.8),(32.7,209,26.5),(37.3,210,26.5),
                    (55.9,235.5,29.6),(40.4,258,29.6),(27,235.5,25.8)]),
                      [(0,1,2,3,4,5)],-10.55,'white')
        wing.tiles('WN1 · 上翻护缘 '+lr,T([(40.4,258.4,29.55),(56.1,235.9,29.6),
                   (63,245,27.5),(50,278.4,31),(43.6,268.8,31)]),[(0,1,2,3),(0,3,4)],
                   -12.7,['pearl','white'])
        wing.tiles('WN1 · 下翻护缘 '+lr,T([(33,260.7,26),(42.2,254,27.8),
                (49.8,276.5,31),(50.8,308.7,30.6),(38.7,295.9,26)]),
                [(0,1,2,3,4)],-11,'white')
        side_mask=wing.tiles('WN1 · 副翼面 '+lr,T([(50.1,277.4,31.2),(76,301,25.4),
                (80,320,24),(76.5,356.1,21),(49.4,325,30),
                (50.3,310,31),(73.5,324,26)]),[(0,1,6,5),(1,2,6),(6,2,3,4,5)],
                -12,['white','pearl','white'])
        wing.paint('侧纹 A',side_mask,(s*56.3,296,29.98),(s*56.3,305,29.98),.43,'metal')
        wing.paint('侧纹 B',side_mask,(s*56.3,305.1,29.98),(s*74,324,26.13),.42,'metal')
        wing.tiles('WP9-10 · 折边底框 '+lr,T([(50.3,277.1,30.5),(62.45,243.9,29),
               (92.7,286.5,14),(88.85,317.9,13),(82.8,309.4,18.3)]),
               [(0,1,2,4),(4,2,3)],-16.5,['metal','steel'])
        wing.tiles('WP9-10 · 石墨折边 '+lr,T([(51.9,277,31.6),(62.8,247,30.04),
                (91.4,286.5,15.8),(87.8,316.6,15.25),(84,310.8,19.1)]),
               [(0,1,2,4),(4,2,3)],-3,['steel','black'])
        wing.line(T([(80,272,22.19),(77,299.7,21.45),(82,304,19.8)]),.41,'black')
        wing.tiles('WN4 · 导风背板 '+lr,T([(27.2,214,-16.35),(32,210,-15.7),(40,215,-14.4),
                   (62,244,-11.9),(65,275,-14.2),(52,305,-15.4),
                   (44,276,-16.4),(34,254,-16.7)]),[(0,1,2,3,7),(7,3,4,6),(6,4,5)],
                   22.2,['white','pearl','white'])
        wing.face('WN4 · 外辅翼 '+lr,M([(37,246),(64,250),(76,264),(86,287),(79,319),
                   (67,310),(65,335),(57,332),(46,316),(47,280),(31.7,260)]),-20.7,
                   12.3,'white',.35)
        wing.face('WN4 · 导流尖 '+lr,M([(63.8,287),(78,302),(75.8,355),
                        (63.8,339.5),(57,331.5)]),-15.7,21.1,'pearl',.34)
        wing.face('WN4 · 端口 '+lr,M([(71.9,260.4),(92.5,286.7),(89,318.6),
                 (84.1,315),(73.3,276.6)]),-17.9,21.9,'steel',.38)
        wing.face('WN4 · 石墨嵌片 '+lr,M([(74.8,266.2),(91.2,286.8),(88.5,315),
                      (81.5,295.2)]),-18.8,3.1,'black',.28)
        wing.line(T([(39.5,246.95,-20.82),(62.4,250.6,-20.82),
              (77.4,268.5,-20.82)]),.24,'metal')
        wing.line(T([(39.3,267.8,-20.82),(48.1,278.6,-20.82),(56.5,285.3,-20.82),
                     (72.5,304.3,-20.82)]),.19,'metal')
        wing.warn_dot(s*68,262,-20.72,-35*s,.97)
        wing.paint('54 · 维护标',side_mask,(s*53,286.2,30.62),(s*56,291,29.94),1.28,'red')
        wing.fasten(55*s,308,-20.75,1.54)
        wing.fasten(49*s,258,-20.75,1.22)
        # A return vane seats behind the outboard cover in the open state.
        # Its lower edge keys the stepped, hexagonal center plate when closed.
        flap=wing.fork('WN2-3 · 回收内衬 '+lr,s*34,288,19,
                       shift=(-s*8.5,0,-31.5),period=(.53,.77))
        c=cos(radians(17.7))
        sn=sin(radians(17.7))
        def projected(u,v):
            return (s*(41.1+(u-32.6)*c+(v-221)*sn),189.5-(u-32.6)*sn+(v-221)*c)
        contour=[(13,260.7),(7.1,285.9),(14.8,305.1),(7.1,323),(16.1,369.6),
               (3.4,386.7),(13,390.5),(28,373.8),(43,345),(42.7,305),(31,263.1)]
        flap.face('WN2 · 琢面内甲 '+lr,[projected(u,v) for u,v in contour],
                  21.6,-4.43,'white',.32)
        path=[projected(u,v) for u,v in [(15.9,266),(23,295),(23.6,332),(21.1,344.6)]]
        flap.line([(ix,iv,21.7) for ix,iv in path],.174,'ice')
    # WM6 is a compact stack over a single carrier with visible seam lines.
    F.face('WM6 · 轴梁',[(-12,145),(12,145),(21,212),(16,261),(8,306),
             (13,373),(0,391),(-13,373),(-8,306),(-16,261),(-21,212)],12.7,7.4,'ice')
    _spine(F,'WM6 · 上胸片',[(143,16.3,1,16.2,21.2,14.6),(216.9,23.6,1,20,27,21.3)],
        'white',.48)
    _spine(F,'WM6 · 分界甲',[(217.65,23.9,10,20,27,21.2),(254.1,27.6,10,21.2,28,24.7),
                    (262.9,13.1,11,23,27.7,11.4)],'white',.45)
    _spine(F,'WM6 · 首节',[(263.6,12.5,18.2,24.1,27.5,10.7),
                           (285.7,7.5,18.5,24,27.5,5.8)],'pearl',.32)
    _spine(F,'WM6 · 六棱脊',[(286.5,7.65,18.1,24.3,27.4,5.8),
          (305.8,14.9,18.1,24.1,29,12.2),(322.7,7.45,18.1,24.5,27.3,5.5)],'white',.33)
    _spine(F,'WM6 · 尾节',[(323.4,7.3,17.7,24.1,27.1,5.68),
                   (369.4,16.4,17.5,23.7,27.6,14.4),(388.9,1.4,17.4,22.1,23,.98)],
                   'white',.36)
    for sign in (-1,1):
        F.strip('132 · 中心十字纹',(sign*3.5,244.9,27.9),(0,246.1,27.89),.92)
        F.strip('133 · 细标',(sign*9.62,249,27.99),(0,249.1,27.99),.99)
        F.strip('133 · 衬线',(sign*6.25,250.7,28.03),(0,250.7,28.03),.46,'ink')
    F.strip('132 · 顶标',(0,241,27.77),(0,246,27.92),1.25)
    F.warn_dot(0,257.3,27.913,0,.84,True)


def _de_skirt(F):
    # WN7/8 folded chevron over the sliding section. The two transparent
    # vanes behind this cross are siblings of the porcelain covers.
    _spine(F,'WN8 · 折叶基板',[(416,13,-1.9,12,16.7,4),(437,36,-1.3,14,20.3,4),
                   (462,24,-1.5,15,21.9,4),(485,20,2,14,19,3.5)],'ice',.39)
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        def T(pts):
            return [(x*s,v,h) for x,v,h in pts]
        collar=F.tiles('WN7 · 领口 '+lr,T([(2.1,408,18.2),(7.8,402.8,18.5),(17.8,402.8,19),
            (30.6,421.1,21),(20.5,450,24.3),(1.7,464.3,26.5),(1.7,434.2,23.1),(14,426,24)]),
           [(0,1,2,7,6),(2,3,4,7),(7,4,5,6)],-6.5,['pearl','white','white'],.34)
        F.fold('WN7 · 折缘 '+lr,T([(10,429,24.3),(22,417.5,22.1),
             (25,426.1,22.7),(15.8,444,25.9)]),-6,'pearl')
        F.line(T([(1.9,459.2,26.3),(15.8,444,26.1),(24.4,425.7,23)]),.23,'metal')
        F.paint('132 · 领口标',collar,(s*5.48,442.8,25.6),(s*9,439.5,25.6),.94,'red')
        F.face('WA8 · 滑移暗槽 '+lr,M([(0,410),(1.6,410),(1.6,461),(0,464)]),
               23.7,-9.3,'steel',.26)
    chev=F.tiles('WN8 · 中央箭面',[(-18,457.4,20),(-26,483.5,19),(-2,518.2,20.2),
            (2,518.2,20.2),(26,483.5,19),(18,457.4,20),(0,467.1,23.8),(0,515,22.8)],
            [(0,1,2,7,6),(7,2,3),(7,3,4,5,6)],-10.5,['white','pearl','white'],.26)
    for s,lr in SIDES:
        def M(pts):
            return [(x*s,v) for x,v in pts]
        def T(pts):
            return [(x*s,v,h) for x,v,h in pts]
        F.paint('124-125 · 箭印',chev,(s*4,467.9,24.02),(s*22,488.6,20.56),2.83,'red')
        F.paint('124-125 · 记号',chev,(s*14,479.6,22.68),(s*16,481.6,22.36),.6,'chalk',.055)
        F.cyl('WP8 · 翻叶中轴 '+lr,s*22,466,-3,24.1,4.9,'steel',.26,n=24)
        F.ring('WP8 · 翻叶轴环 '+lr,s*22,466,23.8,24.9,5.1,3.11,'metal',.19,n=24)
        F.cyl('WP8 · 上盖 '+lr,s*22,466,24.2,25.1,3,'pearl',.16,n=12)
        pet=F.fork('WN5-6 · 四折飞羽 '+lr,s*22,466,20,rot=s*56.8,
                   period=(.61,.94),arc=-s*2.8)
        vent_cover=pet.tiles('WN5 · 外缘整流 '+lr,T([(18.2,470.35,31),(18,446.8,26),
             (55.8,434,22),(72.1,444,24.1),(91.4,441,23),(117,456,18.6),
             (92.3,471,22.5),(119.3,492,15),(117.6,496.3,16),(92,507,21),
             (29.85,479.05,30),(72.6,457,30.6),(91.6,452,27)]),
             [(0,1,2,11,10),(11,2,3),(3,4,12,11),(4,5,6,12),(11,12,6,9,10),
              (6,7,8,9)],-9.7,['white','pearl','white','white','white','pearl'],.4)
        clasp=pet.tiles('WN5 · 扣片 '+lr,T([(68,443,27),(71,426.5,25),(105,419.4,20.7),
             (113.3,427.2,19.6),(92,448,26),(72,448,27.5)]),
                 [(0,1,2,3,4,5)],-9.7,'white',.33)
        corner_cap=pet.tiles('WN6 · 小外翼 '+lr,T([(82.6,448.5,25.1),(112.6,427.1,19),
                    (133,454,15),(123,466.3,15.4),(101.6,469.3,18)]),
                 [(0,1,2,3,4)],-9.7,'pearl')
        graphite=pet.tiles('WP3-4 · 石墨端板 '+lr,T([(101.84,467.18,19.65),(132.32,455.55,17.3),
                    (150.8,480.2,12.69),(120.3,479.41,17.27),(120.7,476.65,18.2),(144.7,477.9,14.6)]),
              [(0,1,5,4),(0,4,3),(4,5,2,3),(1,2,5)],-7.2,
              ['steel','black','navy','black'],.34)
        pet.paint('WP3 · 斜切暗边',graphite,(s*105,467.64,19.4),(s*131.74,457.26,17.36),
                  (1.7,1.3),'black')
        pet.paint('WP3 · 翼尖隔槽',graphite,(s*128.76,460.13,17.42),(s*141.1,476.9,15.23),
                  (1.11,.8),'black')
        pet.fold('WP3-4 · 窄边 '+lr,T([(101.6,467,.3),(132.5,454,-2),(150.3,482,-4),
                        (121.2,482,0)]),8.5,'black')
        lid=pet.fold('WP3 · 检修片 '+lr,T([(103.6,468,-.3),(131.6,457,-2.4),
                   (145.7,478.9,-3.45),(121.6,479.5,-.6)]),2.1,'steel')
        pet.fold('WN6 · 后翻窄羽 '+lr,T([(98,447.1,1.2),(111.8,427.2,-2),
                   (132,455.1,-1.8),(103,468.4,1.2),(96.2,463.2,1.5)]),10.3,'white')
        pet.face('WN6 · 端片斜衬 '+lr,M([(106,459.2),(130.9,450.8),(136,459.3),
                                     (117.2,465.9)]),5.1,9.1,'white')
        pet.paint('WN5 · 翼根内折缝',vent_cover,(s*22.2,447.53,26.85),(s*55.19,435.94,22.19),
                  (.98,.72),'metal')
        pet.paint('WN5 · 翼根回折线',vent_cover,(s*55.7,436.04,22.12),(s*72.43,456.3,30.2),
                 .89,'metal')
        pet.paint('WN5 · 翼肩直缝',vent_cover,(s*72.42,444.6,24.32),(s*72.6,456.58,30.3),
                 .86,'ink')
        pet.paint('WN5 · 台阶暗缝',clasp,(s*71.32,442.1,27),(s*92.36,446.21,26.3),
                  .67,'ink')
        pet.paint('WN5 · 翼肩底缝',clasp,(s*92.42,446.1,26.3),(s*110.59,428.14,20.45),
                  .67,'ink')
        pet.paint('WN5 · 翼端折线一',vent_cover,(s*90.8,453.24,27),(s*98.7,459.92,25.91),
                  .85,'metal')
        pet.paint('WN5 · 翼端折线二',vent_cover,(s*98.8,460,25.85),(s*90.49,469.09,23.8),
                  .85,'metal')
        pet.paint('WN5 · 翼端折线三',vent_cover,(s*90.5,469.2,23.5),(s*114.9,493.8,17.3),
                  .85,'metal')
        pet.paint('141 · 脚注',graphite,(s*122,476.8,17.03),(s*141,476.8,14.72),
                  .84,'chalk')
        pet.paint('54 · 斜标记',vent_cover,(s*51.49,448.2,27.61),(s*56,441.8,26.39),1.42)
        pet.strip('外侧饰线',(s*76.7,430,24.8),(s*103,424.5,21.71),.84,'ice')
        pet.fold('WN6 · 下覆片 '+lr,T([(32,478,10),(73,461,10),(103,471,9),
                     (120,495,5),(91,506.5,10),(59,493,10)]),5.65,'pearl',.3)
        pet.line(T([(68,464,9.8),(81,476,9.6),(105,486,7.6)]),.25,'ink')
        pet.face('WN6 · 后表筋 '+lr,M([(36,450),(74,446),(72,461),(93,459),
               (108,466),(87,491),(45.2,483),(24,474)]),10.3,10.3,'white',.33)
        pet.paint('护套刻线',lid,(s*123,477.2,-1.36),(s*139,474,-2.91),1.1,'ink')
        # Secondary white/toothed blade below the broad outer fan.
        back=F.fork('WO1-2 · 下层尾翼 '+lr,s*15,453,2,rot=s*30.4,period=(.41,.76))
        back.face('WO1 · 侧水晶 '+lr,M([(15,465),(37,471.5),(64.1,493.3),
                (79.5,524.1),(63.5,531.4),(35,497),(22,494)]),3.8,5.9,'deep',.37)
        # The continuous crystal runs from the center chevron to the outer
        # deep-blue tip. The horseshoe cap nests above it on the same pin.
        lens=back.tiles('WO2 · 下侧导光 '+lr,T([(18.6,463.4,12.6),(28.7,471.3,13.4),
                  (48.35,484.65,13.2),(70.26,494.1,12.67),(86.26,532.55,10.87),
                  (62.15,530.88,11.73),(42.18,509.64,13.28),(20.12,486.58,13.14),
                  (30.2,483.5,14),(45.41,491,13.97),(52.46,516.75,12.65)]),
                 [(0,1,8,7),(1,2,9,8),(8,9,10,6,7),(2,3,9),
                  (3,4,10,9),(4,5,10),(10,5,6)],-4.55,
                 ['fx','fx','fx3','fx2','fx','azure','fx'],.33)
        back.paint('WO2 · 刃口蓝边',lens,(s*62.74,529.85,11.71),(s*84.62,531.51,11.12),
                   (.98,1.26),'deep')
        back.paint('WO2 · 明暗分界',lens,(s*48.9,485.96,13.13),(s*55.1,520.01,12.12),
                   (1.31,.82),'navy')
        back.paint('WO2 · 晶面亮线',lens,(s*47.7,485.6,13.32),(s*53.74,517.75,12.59),
                   .74,'azure')
        back.paint('WO2 · 内缘光折',lens,(s*22.1,486.98,13.42),(s*60.7,527.8,11.96),
                   (.46,1.26),'blue')
        back.tiles('WN8 · 从动辅翼 '+lr,T([(19,459,-4),(43,443,-5.5),
               (75,485,-1.7),(59.5,483,-2.3),(72.2,527,-6),(52,521,-7),(31,482,-6),
               (46.4,471,-11)]),[(0,1,7,6),(1,2,3,7),(7,3,4,5,6)],
               9,['pearl','white','white'],.34)
        back.face('WO2 · 反光楔 '+lr,M([(26,460),(39,464),(73.6,522),
                           (55,509),(39.1,495)]),-7.5,3.6,'blue',.25)
        # Although the crystal pivots, the housing for the stabiliser stays seated.
        F.fold('XA1 · 双角外骨 '+lr,T([(22,414,-13),(35.7,421,-9.6),(48.6,462,-6.2),
                 (37.1,452,-8.25),(27,441,-13)]),7.35,'white',.33)
        F.face('XA1 · 窄刃 '+lr,M([(16,427),(34,440),(58.3,513),
                        (45.3,506),(24,472)]),-14.9,6.65,'pearl')
        F.face('XA1 · 折边 '+lr,M([(21,436),(31,445),(52,502),(45.8,498)]),
               -15.51,2.43,'white',.27)
        F.line(T([(23,440,-15.6),(32,456,-15.6),(45.3,496,-15.6)]),.19,'ice')
        F.face('XA1 · 根部透片 '+lr,M([(20,419),(32,427),(37,446),(28,440),
                (22,461),(16,448)]),-17.3,5,'deep',.35)
        # Inner closing panel. It follows the white fan and beds over the
        # transparent sector in Unicorn mode.
        c=cos(radians(56.8))
        sn=sin(radians(56.8))
        def outer_coord(u,v,h):
            return (s*(22+(u-22)*c+(v-466)*sn),466-(u-22)*sn+(v-466)*c,h)
        pts=[outer_coord(*q) for q in [(1.6,469,19.5),(18,455,18.7),(38,470,17.7),
               (57,498,16.7),(45,535,14.7),(27,543,14.7),(1.6,529,16.6),
               (13.8,493,20),(20.9,528,17.7)]]
        # The return vane runs up inside the white fan, leaving WO2 visible.
        # Its closed endpoint matches the previous interlocking edge exactly.
        guide=A.group('WN5 · 鳞片回收滑槽 '+lr,pet.o,(0,0,20.8))
        A.motion(guide,closed=(0,0,-20.8),span=(.65,.943))
        inset=_WingFace(guide,pet.x,pet.v,pet.h)
        inset.tiles('WN5 · 内折鳞片 '+lr,pts,[(0,1,7),(1,2,3,7),(3,4,8,7),
                 (4,5,6,8),(0,7,8,6)],-4.7,['pearl','white','white','pearl','white'],.28)
        inset.line([outer_coord(*q) for q in [(13.8,493,20.18),(20.9,528,17.91),
                 (27,542.9,14.86)]],.16,'ice')
    # Removable dorsal bracket above the long stabilizer.
    stabilizer=_spine(F,'XA2 · 稳定器上座',[(383.2,14.5,-22.5,-15.5,-8,4.4),
                 (400,16,-24.9,-13,-8,5.5),(415,21.1,-26.6,-11.2,-6,8),
                 (442,19.6,-27,-13,-6,7),(503,15.3,-25.1,-13,-5,5),
                 (538,10.7,-23,-13,-6,4)],'pearl',.43)
    F.face('XA1 · 接合甲',[(-11.9,392),(-17.3,390),(-19.1,402),(-17.7,415),
         (-12.6,426),(-15.1,434),(0,447.2),(15.1,434),(12.6,426),(17.7,415),
         (19,402),(17.3,390),(12,392)],-28.6,7,'white',.45)
    st_plate=F.tiles('XA1 · V 形饰面',[(-12.4,426.2,-25.7),(-6.7,537.1,-27.1),
             (0,546.5,-28.2),(6.7,537.1,-27.1),(12.4,426.2,-25.7),(0,447.5,-31)],
             [(0,1,2,5),(5,2,3,4)],9.3,['white','pearl'],.32)
    F.line([(0,447.7,-31.3),(0,493,-30.1),(0,542.4,-28.6)],.19,'ink')
    for s,lr in SIDES:
        F.strip('126 · 中梁色标',(s*2,440,-28.73),(s*13,434,-28.73),1.39)
        F.strip('126 · 细色标',(s*1.3,436,-28.73),(s*8,436,-28.73),1.04)
        F.paint('127 · 斜色标',(st_plate,stabilizer),(s*4,445,-30.22),(s*13,462,-25.89),2.4)
        F.paint('127 · 横纹',(st_plate,stabilizer),(s*5.45,447.7,-30.26),(s*11.5,458,-27.45),.49,'white',.054)
        F.fasten(s*14.2,403,-28.71,1.12)
    F.cyl('XD1 · 尾部接口',0,539,-31,-6,7.2,'steel',.21,n=24)
    F.cyl('XD1 · 尾座外盖',0,539,-31.4,-29.9,5.7,'ice',.17,n=8)
    F.ring('XD1 · 内圈',0,539,-31.65,-31.3,4.25,3.6,'metal',.09)


# Eight independent XB shells on each side: the two halves of every sleeve
# meet on a narrow ice-coloured edge. These are not a deformation of one strip.
def _tail_section(p, j, length):
    def ring(w,d,z,tip):
        return [(-w,0,-z),(-w*.82,-d*.68,-z-.18),(-1.12,-d,-tip),
                (1.12,-d,-tip),(w*.82,-d*.68,-z-.18),(w,0,-z),
                (w*.82,d*.68,-z-.18),(1.12,d,-tip),(-1.12,d,-tip),(-w*.82,d*.68,-z-.18)]
    a=ring(10.3,4.8,2.9,4.28)
    b=ring(15.25,8.1,24.54,31.78)
    c=ring(8.72,4.55,length-4.3,length-2.32)
    def skin(name,ids,mat):
        rs=[]
        for q in (a,b,c):
            pts=[q[i] for i in ids]
            pts+=[(q[ids[-1]][0]*.93,0,q[ids[-1]][2]),
                  (q[ids[0]][0]*.93,0,q[ids[0]][2])]
            rs.append(pts)
        return A.loft(name,p,rs,mat,.315)
    skin('XB1 · 上半甲 %02d'%j,(0,1,2,3,4,5),'white')
    skin('XB2 · 下半甲 %02d'%j,(5,6,7,8,9,0),'pearl')
    A.cyl('XD1 · 中心轴 %02d'%j,p,(0,0,1),(0,0,-length-1.2),3.54,'steel',.25,n=16)
    A.ball('XD1 · 万向节 %02d'%j,p,(0,0,0),5.66,'steel',n=16)
    A.cyl('尾销 %02d'%j,p,(-5.7,0,0),(5.7,0,0),2.48,'metal',.21,n=12)
    for h in (-1,1):
        A.plate('XB · 折面倒口',p,[(-2.12,h*8.14,-31.1),(2.12,h*8.14,-31.1),
                        (1.22,h*6.87,-40),(-1.22,h*6.87,-40)],(0,-h*.58,0),'ice',.12)
        A.line('XB · 折线',p,[(-12.5,h*5.59,-24.9),(0,h*8.14,-32.01),
               (12.5,h*5.59,-24.9)],.13,'ice')


def _tail_tip(p):
    def ring(w,d,z,c):
        return [(-w,.03,-z),(-w*.76,-d*.84,-z),(-c,-d,-z),(c,-d,-z),
                  (w*.76,-d*.84,-z),(w,.03,-z),(w*.76,d*.84,-z),(c,d,-z),
                  (-c,d,-z),(-w*.76,d*.84,-z)]
    a=ring(12,5.4,2.8,1)
    b=ring(20.8,9.6,36,2)
    c=ring(.85,.6,127.9,.2)
    spine=A.loft('XA3 · 长尾锥体',p,[a,b,c],'white',.31)
    A.ball('XD1 · 尾尖万向节',p,(0,0,0),5.64,'steel',n=16)
    A.cyl('末端横销',p,(-6.3,0,0),(6.3,0,0),2.14,'metal',.18,n=12)
    for h in (-1,1):
        shoulder=A.plate('XA4 · 端部棱甲',p,[(-8.89,h*5.17,-3.5),(8.89,h*5.17,-3.5),
                  (12.6,h*8.88,-35.89),(-12.6,h*8.88,-35.89)],(0,-h*1.71,0),'pearl',.2)
        tip=A.plate('XA4 · 箭脊',p,[(-12.5,h*8.78,-36.4),(12.5,h*8.78,-36.4),
                  (1.16,h*3.82,-96.4),(-1.16,h*3.82,-96.4)],(0,-h*.92,0),'pearl',.2)
        A.line('轴线',p,[(0,h*9.62,-36.3),(0,h*3.34,-100),(0,h*.74,-126.2)],.155,'ice')
        for s in (-1,1):
            _ink('147 · 轮廓印上',p,(spine,shoulder),(s*11.25,h*5,-9.4),
                 (s*5.11,h*7.25,-19.9),(3.16,2.74),'red',h)
            _ink('147 · 轮廓印下',p,(spine,tip),(s*7.36,h*9,-36.8),
                 (s*13.82,h*6.5,-54.43),(2.38,2.91),'red',h)
        _ink('147 · 中印',p,(spine,shoulder),(-7.7,h*8.72,-27.3),(7.7,h*8.72,-27.3),1.24,'red',h)
        _ink('147 · 小字',p,(spine,shoulder),(-5.4,h*8.91,-29.4),(5.4,h*8.91,-29.4),.63,'ink',h)


def _tail(R,F,s,lr):
    A.section('05E · 长尾 / STABILIZER.'+lr,'XB.'+lr)
    # Mirror the three carrier gimbals in reverse order before laying out
    # the articulated links in the model frame. All pivots have exact seats.
    t=A.group('补偿 · 仰角',F.o,F.pt(0,546,-27),(-_PITCH,0,0))
    A.motion(t,turn=(_PITCH-_CPITCH,0,0),span=_SHAFT_DIR)
    t=A.group('补偿 · 内倾',t,(0,0,0),(0,-_BANK*s,0))
    A.motion(t,turn=(0,(_BANK-_CBANK)*s,0),span=_SHAFT_DIR)
    t=A.group('补偿 · 支承角',t,(0,0,0),(0,0,-_YAW*s))
    A.motion(t,turn=(0,0,(_YAW-_CYAW)*s),span=_SHAFT_DIR)
    t=R['tail.'+lr]=A.group('长尾 · 陈列姿态 '+lr,t)
    # Drawing 71: eight XB1/XB2 links, a double pin and XA3/XA4 end cap.
    reach=[(31,21),(29,26),(30,32),(33,38),(37,47),(43,61),(51,80),(64,97),(81,106)]
    rest=[(35,17),(27,44),(24,80),(26,96),(31,101),(35,102),(39,100),(44,100),(54,98)]
    d=56.56
    period=(.27,.93)
    for j,((az,el),(az0,el0)) in enumerate(zip(reach,rest),1):
        a=A.group('关节 %02d · 偏摆'%j,t,(0,0,0),(0,0,-s*az))
        A.motion(a,turn=(0,0,-s*(az0-az)),span=period)
        e=A.group('关节 %02d · 俯仰'%j,a,(0,0,0),(el,0,0))
        A.motion(e,turn=(el0-el,0,0),span=period)
        if j==9:
            _tail_tip(e)
            break
        _tail_section(e,j,d)
        t=A.group('关节 %02d · 随动 A'%j,e,(0,0,-d),(-el,0,0))
        A.motion(t,turn=(el-el0,0,0),span=period)
        t=A.group('关节 %02d · 随动 B'%j,t,(0,0,0),(0,0,s*az))
        A.motion(t,turn=(0,0,s*(az0-az)),span=period)


def build(R):
    p=_pack(R['pack'])
    for s,lr in SIDES:
        _xc(p,s,lr)
    b=_crossbar(p)
    for s,lr in SIDES:
        handle,plate=_outrigger(b,s,lr)
        R['wing.'+lr]=handle
        A.section('05D · DE / 可变盾翼.'+lr,'DE.'+lr)
        F=_WingFace(plate)
        _de_body(F)
        _de_fans(F)
        _de_nose(F)
        _de_skirt(F)
        _tail(R,F,s,lr)
