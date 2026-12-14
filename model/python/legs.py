"""PG 1/60 RX-0 / leg units. The drawing plane is the orthographic sheet on p.72.
The two chains share their mechanical dimensions; no negative object scale or mesh swaps.
Assembly names follow the D/F/G, I/K, M, Q/T and U groups on printed pp.17–26.
"""
from math import atan2, degrees, hypot, sin, cos, radians, pi, sqrt
from mathutils import Matrix, Vector
import atelier as A

# In the DESTROY stance each segment pivots about its anatomical axis.
SA = degrees(atan2(41, 187))
TA = degrees(atan2(25, 89))
K = 60.0 + hypot(41,187)
H = K + hypot(25,89)
LIFT = 11.0 / cos(radians(TA))
PAIR = (-1,1)


def hinge(name, base, pt, **changes):
    """A physical pivot with an inverse drafting datum for points on this part."""
    node = A.group(name, base, pt)
    A.motion(node, **changes)
    return A.group('装配基准 · '+name, node, tuple(-x for x in pt))


def side(name,p,t,yz,x,d,mat='white',b=.33):
    """Profile on the left/right of a yoke. The optional third value is crown depth."""
    pts=[(t*(x+(a[2] if len(a)==3 else 0)),a[0],a[1]) for a in yz]
    return A.plate(name,p,pts,(-t*d,0,0),mat,b)


def shell(name,p,rows,offset,mat='white',b=.33):
    """Close a folded skin, using the same winding order along each open contour."""
    nr=len(rows); nc=len(rows[0]); k=nr*nc
    vv=[tuple(v) for row in rows for v in row]
    vv+= [tuple(x+y for x,y in zip(v,offset)) for v in vv]
    ff=[]
    for j in range(nr-1):
        for i in range(nc-1):
            a=j*nc+i
            ff.extend([(a,a+1,a+1+nc,a+nc),(k+a+nc,k+a+nc+1,k+a+1,k+a)])
    loop=list(range(nc))+[j*nc+nc-1 for j in range(1,nr)]
    loop+=list(range(k-2,k-nc-1,-1))+[(nr-j-1)*nc for j in range(1,nr-1)]
    ff+= [(u,u+k,v+k,v) for u,v in zip(loop,loop[1:]+loop[:1])]
    return A.mesh(name,p,vv,ff,mat,b)


def band(name,p,rings,shrink=.88,mat='white',b=.32):
    """Hollow, creased sleeve. Open endpoints on an arc are closed individually."""
    nr=len(rings); nc=len(rings[0]); k=nr*nc
    vv=[tuple(v) for ring in rings for v in ring]
    vv+= [(x*shrink,(y+2)*shrink-2,z) for x,y,z in vv]
    ff=[]
    for j in range(nr-1):
        for i in range(nc-1):
            a=j*nc+i
            ff.extend([(a,a+1,a+1+nc,a+nc),(k+a+nc,k+a+nc+1,k+a+1,k+a)])
    outline=list(range(nc))+[j*nc+nc-1 for j in range(1,nr)]
    outline+=list(range(k-2,k-nc-1,-1))+[(nr-j-1)*nc for j in range(1,nr-1)]
    ff+= [(u,u+k,v+k,v) for u,v in zip(outline,outline[1:]+outline[:1])]
    return A.mesh(name,p,vv,ff,mat,b)


def zring(z,w,y1,y2,c=3,x=0):
    return [(x+a,b,z) for a,b in
            [(-w+c,y1),(w-c,y1),(w,y1+c),(w,y2-c),
             (w-c,y2),(-w+c,y2),(-w,y2-c),(-w,y1+c)]]


def yring(y,w,z1,z2,dx=3,dz=2,low=1):
    return [(a,y,b) for a,b in
            [(-w+low,z1),(w-low,z1),(w,z1+low),(w,z2-dz),
             (w-dx,z2),(-w+dx,z2),(-w,z2-dz),(-w,z1+low)]]


def bearing(name,p,o,section,mat='steel',n=48,b=.09):
    """Lathe around X. Section is an axial / radial loop, including the bore."""
    x,y,z=o
    vv=[(x+u,y+r*cos(2*pi*i/n),z+r*sin(2*pi*i/n)) for u,r in section for i in range(n)]
    ff=[]
    for j in range(len(section)):
        a=j*n; c=((j+1)%len(section))*n
        for i in range(n):
            ii=(i+1)%n
            ff.append((a+i,a+ii,c+ii,c+i))
    return A.mesh(name,p,vv,ff,mat,b)


def panel_mark(p,pos,norm,extent=8,word='CAUTION',code=0,up=(0,0,1)):
    """Separate printed enamel on a local surface, registration tick and microtype."""
    n=Vector(norm).normalized(); u=Vector(up).cross(n).normalized()
    v=n.cross(u); axes=Matrix((u,v,n)).transposed().to_euler('XYZ')
    a=A.group('水印 · '+word,p,tuple(Vector(pos)+.046*n),tuple(map(degrees,axes)))
    def cut(nm,loop,color):
        return A.top(nm,a,[(u*extent,v*extent) for u,v in loop],0,.026,color,0)
    if code==0:
        cut('标记 · 方向',[(-.49,-.035),(-.404,.11),(-.318,-.035)],'red')
        cut('标记 · 细红条',[(-.305,.045),(.49,.045),(.49,.11),(-.276,.11)],'red')
        cut('标记 · 右对准',[(.34,.018),(.49,.018),(.49,-.047),(.378,-.047)],'ink')
        A.text('水贴 · '+word,a,word,(-.02,-.039,.012),.107*extent,'ink',(0,0,0))
        cut('标记 · 检修线',[(-.49,-.11),(.23,-.11),(.23,-.15),(-.49,-.15)],'ink')
    elif code==1:
        cut('标记 · 右折角',[(-.5,.092),(.5,.092),(.5,-.10),(.436,-.10),(.436,.018),(-.5,.018)],'red')
        A.text('水贴 · '+word,a,word,(-.05,-.077,.01),.125*extent,'ink',(0,0,0))
    else:
        cut('标记 · 对齐边',[(-.46,.093),(-.15,.093),(-.19,-.02),(-.5,-.02)],'ink')
        cut('标记 · 朱印',[(-.1,.093),(.5,.093),(.465,-.02),(-.145,-.02)],'red')
        cut('标记 · 安全线',[(-.33,-.062),(.383,-.062),(.383,-.104),(-.33,-.104)],'ink')


def stud(p,at,axis,r=1,mat='metal',core='steel'):
    v=Vector(at); d=Vector(axis).normalized()
    A.cyl('暗锁 · 套口',p,v-.36*r*d,v+.08*r*d,r,'seam',.035*r,16)
    A.cyl('暗锁 · 压圈',p,v+.041*r*d,v+.16*r*d,.81*r,mat,.025*r,16)
    A.cyl('暗锁 · 六角头',p,v+.127*r*d,v+.19*r*d,.48*r,core,.015*r,6)


def hip_and_thigh(upper,low,s):
    """The socket rides the upper shell. The faceted crystal sleeve is telescopic."""
    hub=A.group('Q7 · 髋球万向座',upper,(0,0,H),(0,s*TA,0))
    # Machined through-bore for the paired 11.6-unit waist shafts.
    crv=[(x,sqrt(17.5*17.5-x*x)) for x in (-15.45,-14,-12,-10,-8,-6,-4,-2,-.25,.25,2,4,6,8,10,12,14,15.45)]
    bearing('Q6 / Q7 · 分壳髋球',hub,(0,0,0),crv+[(15.45,7.38),(-15.45,7.38)],'steel',48,.075)
    bearing('PC1 · 空心衬套',hub,(0,0,0),[(-16.5,7.83),(-13.6,7.83),(-13.5,7.32),
            (13.5,7.32),(13.6,7.83),(16.5,7.83),(16.5,6.20),(-16.5,6.20)],'metal',40,.12)
    bearing('Q9 · 中分止退',hub,(0,0,0),[(-.48,17.53),(.48,17.53),(.48,17.21),(-.48,17.21)],'rubber',48,.025)
    for t in PAIR:
        A.ring('POM11 · 端齿',hub,(t*15.35,0,0),(t*17.25,0,0),8.82,6.14,'black',.17)
    A.cyl('Q7 · 球柄',upper,(0,0,H-22),(0,0,H-13),8.2,'metal',.24)
    A.ring('PC8 · 髋位缓冲',upper,(0,0,H-23),(0,0,H-18),11,8.3,'black',.28)
    A.box('P · 髋球基座',upper,(0,0,H-26),(28,31,13),'steel',.48,cut=3)
    A.box('P · 中空滑座',upper,(0,-2,306),(26,30,34),'black',.45,cut=3.3)
    A.box('Q · 中梁',low,(0,-2,281),(21,26.56,49),'steel',.45,cut=5)
    for t in PAIR:
        A.cyl('P · 伸缩杆',low,(t*12,4,271),(t*12,4,310),2.53,'silver',.08)
        A.box('P · 导向盒',upper,(t*13,4,318),(6.5,9,20),'metal',.2,cut=1.2)

    # Lower edge by vertex. The sloping I-frame gap is hidden by the same D plates at u=0.
    path=[(-13,-26.5,314.8), (12,-26.5,300.7),(18.8,-21,297.3),
          (20.25,-7.5,291.5),(20.35,.2,288.4),(20.1,14.4,294.5),
          (14.5,20,296.8),(-12.5,20,310.6),(-19.6,14.8,312.6),
          (-20.5,4.7,313.25),(-20.2,-7.5,313.8),(-18.7,-20.5,314.1)]
    lower=[270.5,270.5,267.5,263,266.0,262.5,268.6,268.6,262.5,266,264,267.4]
    upperlip=[341,341,342,338,333,341,342,342,341,333,338,342]
    def cross(i,dz=0,f=1,z0=None,delta=0):
        x,y,z=path[i]
        return (s*x*f,(y+2)*f-2,(z if z0 is None else z0)+dz+delta)
    # Angular blue moulding. Front and rear channels have separate witness ribs.
    for part,indices in enumerate(([9,10,11,0,1,2,3,4],[4,5,6,7,8,9])):
        def contour(func,gap=.14):
            nodes=[func(i) for i in indices]
            x,y,z=nodes[0]; nodes[0]=(x,y+(gap if part else -gap),z)
            x,y,z=nodes[-1];nodes[-1]=(x,y+(gap if part else -gap),z)
            return nodes
        ring=[contour(lambda i:cross(i,dz,f)) for dz,f in [(-LIFT-3,.861),(-LIFT-1,.912),(.92,.912),(3,.863)]]
        band(('I12 / I13 · 晶体前壳','I14 / I15 · 晶体后壳')[part],low,ring,.90,'psy',.19)
        top_rings = [contour(lambda i:cross(i,.31,.988)),
                     contour(lambda i:cross(i,2.2,1.003)),
                     contour(lambda i:cross(i,0,1.015,upperlip[i]-6)),
                     contour(lambda i:cross(i,0,.997,upperlip[i]))]
        band(('D8 / D10 · 股前护罩','D5 / D7 · 股后护罩')[part],upper,top_rings,.935,'white' if not part else 'pearl',.32)
        low_rings = [contour(lambda i:cross(i,0,.858,lower[i])),
                     contour(lambda i:cross(i,0,.932,lower[i]+3.2)),
                     contour(lambda i:cross(i,-LIFT-2.3,.991)),
                     contour(lambda i:cross(i,-LIFT-.29,.985))]
        band(('D9 / D11 · 膝上滑甲','D4 / D6 · 股背滑甲')[part],low,low_rings,.930,'white',.27)
    for t in PAIR:
        # Split white cheek cladding, shaped to clear the knee spindle.
        side('D · 轮缘嵌片',low,t,[(-19,269),(-15.5,254),(-12.8,253),(-9.5,260),(-5.2,264.5),
                    (3,265.6),(10,261.5),(13,257),(16,263.6),(13,270.5),(4,273.5),(-10,273.2)],17.75,2.1,'pearl',.29)
        A.line('D · 轮缘压线',low,[(t*17.87,-18.3,267),(t*17.87,-13,268.75),(t*17.87,-8.2,268.2)],.127,'ice')
        A.box('D · 顶部检视槽',upper,(t*20.2,10.5,330),(1.03,4.7,3.9),'seam',.15)
        A.box('D · 检视刻度',upper,(t*20.84,11.6,330),(.29,1.1,3.4),'metal',.09)
        A.line('D · 背侧切线',upper,[(t*20.63,4.9,326.2),(t*20.63,8.2,323.6),(t*20.38,14.18,323.6)],.137,'ice')
    # Under-light across the inner edge of the band, subtle external partitions.
    for i in (0,1,3,4,5,6,9):
        lo=Vector(cross(i,-LIFT-.4,.918)); hi=Vector(cross(i,.04,.918))
        A.rod('I · 晶格分件棱',low,lo,hi,.56,.42,'deep',.085)
    for a,b in [(0,1),(3,4),(4,5),(6,7)]:
        p1=Vector(cross(a,-LIFT+1.1,.921));p2=Vector(cross(b,-LIFT+1.1,.921))
        A.line('I · 内缘光导',low,[p1,p2],.18,'glow')
        # Prism facets and the flush split line beside the injection key.
        for k in (0.18,.77):
            x=Vector(cross(a,-LIFT+.96,.917)).lerp(Vector(cross(b,-LIFT+.96,.917)),k)
            y=Vector(cross(a,-.7,.917)).lerp(Vector(cross(b,-.7,.917)),k+.037)
            A.rod('I · 透明内层棱线',low,x,y,.28,.23,'azure',.04)
        A.line('I · 顶部斜切',low,[cross(a,-.48,.9197),cross(b,-.48,.9197)],.154,'blue')
    # Small printed identifiers in the positions on the color key, below the stripe.
    panel_mark(low,(s*18.15,-12.65,265.75),(s,0,0),5.2,'LIFT',2)
    panel_mark(upper,(0,-26.98,334.1),(0,-1,0),6,'FRAME 04',1)


def knee_hardware(base):
    """Exposed Q / T double pivot. The concentric plane break is visible from the back."""
    p=A.group('Q2 · 膝枢轴',base,(0,0,K))
    A.cyl('Q2 · 膝关节内轴',p,(-26.3,0,0),(26.3,0,0),8.15,'metal',.33,44)
    A.cyl('Q5 · 膝轴腹鼓',p,(-18.6,0,0),(18.6,0,0),14,'black',.27,48)
    # Twin annular rolls and shoulder recesses. The rear view must read as a twin hinge.
    for t in PAIR:
        bearing('Q4 · 双环随动节',p,(0,0,0),[(t*u,r) for u,r in
                [(1.2,13.7),(1.2,15.82),(2.45,18.62),(4.4,19.37),(6.3,19.37),(8.6,18.05),(9.55,15.2),(9.55,13.7)]],
                'steel',56,.18)
        A.ring('Q5 · 节间轨道',p,(t*.35,0,0),(t*1.28,0,0),16.63,13.95,'metal',.09,48)
        side('T13 · 连杆侧鞍',p,t,[(-12,18),(5,25),(12,15),(10,9),(13,-7),(21,-13),
             (21,-22),(14,-28),(3,-29),(-12,-22),(-18,-4),(-17,9)],16.1,6.2,'steel',.57)
        A.ring('Q5 · 侧轴套',p,(t*15.4,0,0),(t*21.65,0,0),12.67,8.22,'steel',.20,48)
        bearing('Q5 · 轮边压盘',p,(0,0,0),[(t*u,r) for u,r in
              [(20.4,13.2),(22.25,13.75),(26.2,13.2),(27.6,12.36),(28.3,11.2),(28.3,8.72),(26.5,8.51),(23.2,8.66),(20.4,9.48)]],
              'steel',56,.18)
        A.ring('Q8 · 边缘止挡',p,(t*26.52,0,0),(t*27.18,0,0),8.45,7.77,'metal',.09,44)
        A.cyl('Q5 · 凹面锁芯',p,(t*26.26,0,0),(t*27.38,0,0),7.66,'black',.15,40)
        A.cyl('Q5 · 钛合中心盖',p,(t*27.34,0,0),(t*27.69,0,0),5.33,'steel',.13,40)
        for a in (40,130,220,310):
            v=Vector((t*28.3,10.1*cos(radians(a)),10.1*sin(radians(a))))
            A.cyl('Q5 · 检修孔',p,v-Vector((t*.11,0,0)),v+Vector((t*.112,0,0)),.56,'seam',.028,10)
        A.box('Q4 · 带箍接驳',p,(t*5,10,-16.9),(8.45,12,15),'black',.35,(18,0,0),cut=1.3)
        A.rod('T6 · 偏心拉杆',p,(t*9.5,13,-13),(t*9.5,24,-39),5.1,6.3,'steel',.26)
    A.cyl('T15 · 第二膝轴',p,(-16,15,-23),(16,15,-23),9.3,'black',.44,40)
    A.cyl('T14 · 轴芯',p,(-18,15,-23),(18,15,-23),5.7,'metal',.22,36)
    for t in PAIR:
        A.ring('T6 · 双节轴筒',p,(t*2.1,15,-23),(t*8.5,15,-23),10.5,9.3,'steel',.38,36)
        A.box('T6 · 止动块',p,(t*7,16,-31.4),(12,14,15),'steel',.5,cut=3)
        stud(p,(t*18,15,-23),(t,0,0),3.08,'steel','black')
    A.box('T6 · 骨架连接块',p,(0,4,-40),(30,39,24),'steel',.65,cut=6)
    A.cyl('Q4 · 髌板轴',p,(-12,-14,-10.4),(12,-14,-10.4),4.2,'metal',.26,32)


def knee_cassette(p):
    """Two telescoping deltoids flank the forward thrust of F8.
    K10 and K11 remain on the shin, under the folding cheek vanes.
    """
    # Clear frame, divided into a trailing lower rank and one upper rank.
    frame=hinge('K10 / K11 · 双列晶脊',p,(0,-15,209),
                closed=(0,20.3,-11),turn=(7.4,0,0),span=(.22,.67))
    A.loft('K10 · 髌下晶架',frame,[zring(174.3,12.5,-34,-11,3),zring(196,16.2,-52,-10,3.5),
                 zring(218.8,15,-51,-10,3.2), zring(229.0,13,-43,-16,2.2)],'deep',.4)
    A.loft('K11 · 髌上晶架',frame,[zring(218.4,14.1,-52,-25,2.7),
             zring(237.5,13.13,-55.1,-30,3.3),zring(253.3,9.31,-53.2,-33,2.5)],'psy',.28)
    A.face('K11 · 导光座',frame,[(-7.12,251),(7.12,251),(10.37,232),(-10.37,232)],-55.22,4.3,'azure',.24)
    A.face('K11 · 导光端面',frame,[(-6.42,249.5),(6.42,249.5),(8.92,233),(-8.92,233)],-55.42,.55,'psy',.14)
    for z in (241,246.5):
        A.line('K11 · 微透镜',frame,[(-6.3,-55.51,z),(6.3,-55.51,z)],.18,'glow')
    for t in PAIR:
        for line,(ya,za,yb,zb,height,teeth) in enumerate([(-51,216.1,-13,186.5,20.4,5),(-50,244.5,-21,222.5,17.7,4)]):
            side('K10 · 侧栅导槽',frame,t,[(ya,za),(yb,zb),(yb+1.8,zb-height-1.1),(ya+1.67,za-height-1.3)],17.13,4,'deep',.32)
            def cell(r,tip):
                return (ya+(yb-ya)*r+1.7*tip,za+(zb-za)*r-tip*height)
            for i in range(teeth):
                l=(i+.03)/teeth; r=(i+.967)/teeth
                side('K10 · 分光棱片',frame,t,[cell(l,.02),cell(r,.02),cell(r,.972),cell(l,.972)],18.55,1.7,'psy',.25)
                a=cell(l+.029,.13);b=cell(l+.029,.86)
                A.rod('K10 · 凹折光',frame,(t*18.64,*a),(t*18.64,*b),.33,.23,'azure',.05,(1,0,0))
                if i:
                    A.rod('K10 · 棱镜分光线',frame,(t*18.64,*cell(l-.006,.034)),(t*18.64,*cell(l-.006,.951)),
                          .64,.31,'deep',.054,(1,0,0))
                if i in (1,3):
                    A.rod('K10 · 光导端接',frame,(t*18.71,*cell(l+.025,.63)),(t*18.71,*cell(r-.018,.63)),
                          .37,.23,'blue',.049,(1,0,0))
            A.rod('K10 · 发光稜边',frame,(t*18.7,*cell(0,.91)),(t*18.7,*cell(1,.91)),.41,.22,'glow',.047,(1,0,0))
        # Narrow crystalline legs between the two visible ridges; no uncut solid stripe.
        for i in range(5):
            y0=-48.9+7.37*i; z0=221.35-5.72*i
            side('I · 晶体承肋',frame,t,[(y0,z0),(y0+6.32,z0-4.89),(y0+6.77,z0-12.32),(y0+.46,z0-7.43)],
                   17.46,1.56,'blue' if i%2 else 'deep',.2)
            A.rod('I · 导电接点',frame,(t*17.57,y0+.64,z0-2.41),(t*17.57,y0+5.9,z0-6.38),
                 .47,.25,'azure',.06,(1,0,0))
        # Opaque contour lip of the lower front cut, plus the carbon retainer.
        side('T8 · 晶架承座',p,t,[(-48,192),(-25,176),(-11,174),(-12,159),(-32,158),(-43,166)],15.35,7.2,'steel',.45)
        A.rod('T8 · 髌骨控制杆',p,(t*8.6,-13,240),(t*8.6,-36,248),4.67,5.8,'steel',.29,(1,0,0))
        A.rod('T7 · 髌骨液压套',p,(t*5.35,-15,240),(t*5.35,-37,258),4.1,4.2,'black',.34,(1,0,0))

    # Hood surrounding the upper exposed pane. Paired cut edges are the F7 folded U.
    hood=hinge('F7 · 上膝罩转轴',p,(0,-30,246),closed=(0,7.25,-5.2),turn=(35.5,0,0),
               span=(.18,.65),via=(0,-5.2,1.0))
    A.loft('F7 · 髌冠折面',hood,[yring(-55.2,10.9,264.3,269.3,2,1.1,.55),
        yring(-51.7,11.65,264.85,271.8,1.9,1.4,.7),yring(-30.7,14.5,271.2,276.8,2.5,1.6,1.1),
        yring(-27.7,14.4,270.1,276.1,2.2,1.8,1.25)],'white',.38)
    for t in PAIR:
        side('F7 · 侧裙板',hood,t,[(-55.4,266),(-52.6,252.6),(-46.4,245.0),(-38.1,247.1),
            (-38.1,251.1),(-26.35,266.85),(-27.88,276.48),(-51.6,271.7)],14.7,3.28,'white',.41)
        A.plate('F7 · 前折角',hood,[(t*x,y,z) for x,y,z in [(7.4,-55.82,265),(11.9,-55.81,266.7),
            (14.77,-52.70,252.6),(11.46,-52.7,252.25),(8.7,-54.3,260.15)]],(0,3,0),'white',.19)
        side('T10 · 冠内加强肋',hood,t,[(-45,259),(-32.25,268),(-29.5,259),(-34,249),(-43,249)],11.25,2.6,'black',.21)
        A.rod('T10 · 膝顶连杆',hood,(t*9,-30,246),(t*9,-35,270),4.6,6,'steel',.26,(1,0,0))
        stud(hood,(t*14.7,-36.1,265.8),(t,0,0),1.13,'ice','metal')
        panel_mark(hood,(t*14.74,-44,251.6),(t,0,0),6.7,'LOCK',2)
        # Narrow white sliding leaf over each rank of K10. The witness slots close in U.
        wing=hinge('D17 · 上棱遮片',p,(t*19,-14,219),
                 closed=(0,2,-1.5),turn=(14.6,0,0),span=(.18,.59))
        side('D17 · 对角上装甲',wing,t,[(-17,229.5),(-21.5,234.2),(-34,239.6),(-38.4,237.3),
              (-45.7,228.65),(-40.2,222),(-17.4,207.35),(-13,213)],20.65,2.5,'white',.29)
        A.line('D17 · 分型刻痕',wing,[(t*20.68,-33.4,239.2),(t*20.68,-29.75,231.1),(t*20.68,-20.61,227.2)],.125,'ice')
        lowleaf=hinge('D16 · 下棱遮片',p,(t*19,-23,190),
                 closed=(0,.7,4.3),turn=(-21.2,0,0),span=(.24,.62))
        side('D16 · 对角下装甲',lowleaf,t,[(-47.3,202.12),(-17,176.6),(-16.9,161),(-34,157.8),
            (-44.6,167.6),(-46,180.8)],19.5,2.61,'pearl',.32)
        A.line('D16 · 切线',lowleaf,[(t*19.56,-29.7,187.5),(t*19.56,-28.2,178.5),(t*19.56,-20,172)],.147,'ice')
    A.cyl('T10 · 冠下拉杆轴',hood,(-10,-30,246),(10,-30,246),4.5,'metal',.25,24)
    A.box('T10 · 冠下滑槽',hood,(0,-44,262),(14.3,16,5.85),'black',.27,cut=1.43)
    # A folded U-shaped return slides out from inside F7 when the crown closes.
    cap=hinge('T10 · 膝冠内滑片',p,(0,-42.41,264.65),closed=(0,-8.68,-32.6),
              turn=(74.3,0,0),via=(0,-8.9,2.3),span=(.19,.56))
    A.loft('F7 · 双层罩芯',cap,[yring(-54.1,12.66,262.8,265.63,1.2,.7,.58),
            yring(-49.91,12.74,262.9,265.66,1.32,.81,.67),
            yring(-31.45,11.82,263,265.43,1.3,.8,.6),yring(-28.82,11.74,263.4,265.14,.9,.62,.53)],'white',.25)
    for t in PAIR:
        side('F7 · 罩芯折边',cap,t,[(-53.7,264.92),(-53.74,258.01),(-47.32,253.3),
                 (-34.8,257.47),(-30.16,264.86)],13.42,1.93,'white',.23)
        A.line('F7 · 搭扣刻线',cap,[(t*6.57,-53.4,265.72),(t*6.57,-45.2,265.7),
                     (t*5.51,-44.08,265.73)],.13,'ice')
    A.line('F7 · 罩芯端锁',cap,[(-5.51,-44.08,265.73),(5.51,-44.08,265.73)],.139,'ice')
    # Lower fixed V keel, arched cheeks F10/F12 and sliding T2 side pins.
    anchor=hinge('T2 · 下髌座翻出',p,(0,-31,172),
             closed=(0,11.3,-3.4),turn=(6.3,0,0),via=(0,-4.9,-2.0),span=(.14,.58))
    A.loft('D14 · 髌甲尾锥',anchor,[zring(148.5,4.4,-70.1,-65.65,1.4),
        zring(157,7.1,-73.3,-63.25,1.9),zring(169,10.3,-69.4,-50,2.3),
        zring(183.5,13,-67.8,-43,3.2),zring(190.25,13,-61.6,-41.8,2.45)],'white',.36)
    A.box('T3 · 双齿轮撑杆',anchor,(0,-39,178.8),(14,24,12),'black',.36,cut=2.5)
    A.cyl('T2 · 交叉轴',anchor,(-17.3,-32,172),(17.3,-32,172),4.7,'steel',.2)
    # The central detachable front plate rides T3 in the guide; no replacement mesh.
    visor=hinge('T3 / T4 · 髌盖滑架',p,(0,-41,196),
         closed=(0,12.2,-10.4),via=(0,-7,-4),arc=(-9,0,0),turn=(5,0,0),span=(.33,.87))
    for t in PAIR:
        A.rod('T4 · 前滑架肋',visor,(t*6.37,-48.6,187.1),(t*6.37,-59.8,219.7),3.9,4.44,'black',.18)
        A.cyl('T3 · 伸缩作动筒',visor,(t*5.6,-58.6,211.7),(t*5.6,-34.6,187.3),2.2,'steel',.16,16)
        A.cyl('T3 · 镀铬活塞',visor,(t*5.6,-37.5,190.25),(t*5.6,-30,182.3),1.25,'silver',.11,16)
        side('F10 / F12 · 髌板翼框',anchor,t,[(-64.6,199),(-56.7,195),(-51.25,189.3),
          (-41.1,185.1),(-28.6,174),(-31.6,164.3),(-42.7,164.3),(-45.1,160.75),(-57.1,163.0),(-68.2,175)],
          16.15,6.12,'white',.37)
        side('F10 · 侧板分色',anchor,t,[(-64.1,197.55),(-56.7,193.8),(-52,188.6),(-46.5,186.3),
           (-52.8,176.4),(-60.1,172.3),(-67.62,176)],16.34,.69,'pearl',.23)
        A.line('F10 · 膝盖压线',anchor,[(t*16.28,-41.4,184.98),(t*16.28,-44.25,175.5),(t*16.28,-53,176.22),
                (t*16.28,-60.2,171.58)],.155,'ink')
        A.line('F10 · 板边压线',anchor,[(t*16.24,-44.25,175.5),(t*16.24,-39,164.37)],.139,'ice')
        A.plate('F10 · 前侧折翼',anchor,[(t*x,y,z) for x,y,z in [(10.25,-66.5,196.6),(16.15,-64.62,198.8),
           (16.1,-68.15,175.25),(7.05,-71.5,161.1),(6.3,-68.52,179.75)]],(0,3.4,0),'white',.32)
        stud(anchor,(t*17.36,-32,172),(t,0,0),2.0)
    A.face('T4 · 髌盖滑座',visor,[(-14,229),(14,229),(14,206),(-14,206)],-61.48,8.83,'steel',.44)
    # Front cheeks are lofted separately to form a true U-shaped socket around the central tongue.
    A.loft('F8 · 中桥',visor,[zring(217.55,11,-66.2,-57.5,2),
        zring(224.7,10,-66.86,-55.9,1.8),zring(229.42,6.5,-65.6,-55.6,1.96),
        zring(239.5,5.27,-62.36,-54.8,1)],'white',.35)
    for t in PAIR:
        rows=[]
        for z,xa,xb,y1,y2 in [(203.1,6.62,14.9,-63.54,-53.86),(213,6.3,17,-66.08,-52.76),
           (224.75,6.81,15.95,-66.86,-51.25),(230.35,6.37,13.73,-65.62,-51.33)]:
            rows.append([(t*xa,y1,z),(t*(xb-3.5),y1,z),(t*xb,y1+3.1,z),(t*xb,y2,z),(t*xa,y2,z)])
        A.loft('F8 · 髌甲侧榫',visor,rows,'white',.34)
        side('F8 · 端面折线',visor,t,[(-64.1,219.2),(-51.3,216.2),(-51.3,212.1),(-64.1,215.2)],17.0,.85,'pearl',.13)
        panel_mark(visor,(t*16.14,-57.25,225.6),(t,0,0),6.0,'AX',2)
    A.loft('K3 · 中央透明脊',visor,[zring(161.21,3.6,-69.6,-63.5,1),zring(187,5.65,-67.7,-54,1.4),
            zring(217,5.65,-63.46,-54.59,1.3)],'deep',.21)
    A.loft('F13 · 中央折脊',visor,[zring(150.63,4.3,-74.66,-68.6,1),zring(160.8,5.11,-75.1,-66,1.1),
               zring(179.53,5.46,-70.3,-61.56,1.23),zring(185.74,5.65,-69.4,-60.3,1.17),
               zring(212.5,5.68,-66.02,-59.36,1.25),zring(216.9,5.65,-65.48,-58.53,1.1)],'white',.29)
    A.line('F13 · 下沿刻线',visor,[(-4,-75.05,157),(-1.25,-75.17,157),(.15,-75.18,158.26),
                    (3.93,-75.05,158.26)],.12,'ice')
    panel_mark(visor,(0,-67.16,204.6),(0,-1,.128),6.8,'PULL',2)
    panel_mark(visor,(0,-63.86,234.95),(0,-1,.324),3.8,'UP',2)


def build(R):
    for s,key,kind in [(1,'L','左'),(-1,'R','右')]:
        def folder(no,label):
            A.section('04.'+key+'·'+str(no)+'  '+kind+label,'04'+key)
        folder(1,'股 · 膝关节')
        stance=A.group('髋至踝 · 支承',R['base'],(s*106,0,0))
        # An exact vertical 27-unit throw at the hip. The forefoot stays on the ground.
        lift=A.group('U20 · 踝部伸缩',stance,(0,0,60),(0,-s*SA,0))
        A.motion(lift,closed=(-s*LIFT*sin(radians(TA)),0,-16))
        leg=A.group('T · 胫骨装配',lift,(0,0,-60))
        femur=A.group('Q · 股骨基准',leg,(0,0,K),(0,-s*(TA-SA),0))
        lower=A.group('Q · 股骨小节',femur,(0,0,-K))
        upper=A.group('P · 股骨大节',lower)
        A.motion(upper,closed=(0,0,-LIFT))
        hip_and_thigh(upper,lower,s)
        knee_hardware(leg)
        folder(2,'髌甲 · 开合')
        knee_cassette(leg)
        folder(3,'胫甲 · 解放翼')
        calf(leg,s)
        folder(4,'足部 · 脚踝')
        cuff(leg,s)
        foot(stance,s)








def calf(p,s):
    """T6 carbon inner spar, split F-series windows and the G11 rear bell fairing."""
    A.loft('T6 · 胫骨内梁',p,
         [zring(100,13,-16,16,4),zring(129,14,-19,18,4),
          zring(155,18,-23,24,5),zring(199,19,-23,25,4),zring(217,15,-13,24,4)],'black',.53)
    A.loft('T6 · 踝轴上盒',p,[zring(97,14,-16,15,3),zring(105,18,-18,17,4),
                    zring(117,18,-17,21,5),zring(128,15,-18,19,4)],'steel',.39)
    for t in PAIR:
        A.cyl('T7 · 后置活塞',p,(t*9.5,19,108),(t*9.5,23.1,155),3.5,'metal',.22,20)
        A.cyl('T7 · 胫骨作动筒',p,(t*9.5,20.95,130),(t*9.5,26.9,200),4.39,'steel',.23,20)
        A.cyl('T7 · 活塞锁环',p,(t*9.5,21.07,131),(t*9.5,21.43,134),4.57,'silver',.12,20)
        A.line('T · 导管',p,[(t*12,19,115),(t*15,22,124),(t*15.5,25.3,156),
                     (t*15.2,22.7,169),(t*13,22.4,182)],.89,'rubber',10)
        A.rod('T · 胫骨纵筋',p,(t*16,-10,115),(t*21,-10,194),4,5,'steel',.32)
    # Asymmetric D13 / D14 shin keels. The lower edge is shared with the ankle's hood.
    def sk(z0,z1,z2,z3,ya,yb,ww):
        return [(s*x,y,z) for x,y,z in [(-ww,ya+9,z0),(-ww+4,ya+2.4,z0),(-ww+6.6,ya,z0),
                 (-4.5,ya,z1),(10.2,ya,z2),(ww-5.7,ya,z2),(ww-3,ya+2.5,z2),(ww,yb,z3)]]
    rows=[sk(117.6,117.6,131.1,130.4,-33.3,-25,20.8),
          sk(143.4,143.4,146.2,147.5,-31.9,-24,19.5),
          sk(163,163,163,164,-30.4,-22,19),
          sk(172.6,179.7,179.7,172.6,-32.7,-26,20.1)]
    shell('D13 / D14 · 迎风胫甲',p,rows,(0,5.3,0),'white',.44)
    # Tapering side shields. The load path runs continuously to the rear hinge.
    for t in PAIR:
        side('F9 / F11 · 后胫侧支座',p,t,[(8,231,-4),(19,239,-3),(30,239,-3),(39,230,-2),(32,211,0),
             (39,204,1),(38,192,2),(33,182,1),(31,149,-1),(34,139,-2),(24,145,-4),(17,162,-3),
             (12,183,0),(9,197,1)],23,6.5,'pearl',.36)
        side('T17 · 侧梁衬板',p,t,[(-13.3,230,-4),(12,229,-4),(22,212,-2),(22,182,1),
               (20,151,-1),(10,133,-4),(-8,132,-4),(-21,153,-2),(-22,179,0),(-18,207,-1)],
               23.1,5.45,'steel',.38)
        # Colour breaks stay with the flanking armour instead of floating when opened.
        side('F9 / F11 · 胫前棱板',p,t,[(-27,129,-3),(-20,125,-2),(-6,135,0),
          (-10,151,1),(-17,163,1),(-26,169,0),(-30.1,162,-2),(-30.95,146,-3)],22.8,5.5,'white',.32)
        A.plate('D · 前甲斜边',p,[(t*17.53,-30.45,163.18),(t*21.0,-27.05,166.56),
             (t*22.35,-26.22,129.6),(t*18.7,-31.17,128.7)],(0,3.63,0),'pearl',.22)
        side('F9 / F11 · 前甲肩片',p,t,[(-39.5,238,-3),(-21,231,-1),(-12.7,237,-2),
           (-9,220,1),(-15.2,205,2),(-19.75,207,1),(-43.9,223.5,-3)],
            23.55,4.1,'white',.27)
        A.line('F9 · 肩片压线',p,[(t*20.79,-39.1,237.7),(t*22.41,-35,229.25),
             (t*23.97,-16.18,219.28)],.145,'ice')
        # A retracting inner guard closes the rectangular side view in Unicorn mode.
        guard=hinge('T8 · 膝侧锁片',p,(t*20,-16.5,194.3),
                closed=(t*7.67,-19.8,11.9),via=(-t*4.27,0,0),span=(.12,.59))
        side('T8 · 膝内衬檐',guard,t,[(-26.6,206.8),(-19.21,216.79),(-11.13,217.1),
              (4,206.6),(4.31,175.16),(-.91,168.39),(-12.23,169.18),(-23.72,180.43)],
             14.15,3,'white',.31)
        A.line('T8 · 膝侧压线',guard,[(t*14.19,-23,181),(t*14.19,-8.2,192.5),(t*14.19,3.49,185.72)],.134,'ice')
        side('F9 · 前胫根部',p,t,[(-32.4,174.2,-3),(-17.1,183,0),(-13.8,180,1),(-10.3,157,1),
                     (-22.2,149.6,0),(-29.3,158.3,-2)],24.1,4.05,'white',.32)
        A.line('F9 · 后缘线',p,[(t*21.08,33.15,211.1),(t*24.15,24.23,204.2),(t*24.15,17.4,202.6)],.14,'ink')
        side('F11 · 后侧阶梯甲',p,t,[(10.75,194,1),(29,211.83,.5),(33.7,211.5,.6),
              (37.7,200,.45),(36.4,187,.2),(28,179,-.7),(21,164.4,-1.4),(18.55,166.2,-1.0),
              (17,182,0)],25.42,4,'white',.29)
        rear_gem=hinge('K14 · 尾翼内缩座',p,(t*20.2,21,166),closed=(-t*6.1,-3.8,0),
                     span=(.42,.96),spin=(0,-t*8,0),phase=(.43,.92))
        side('K14 · 尾翼夹层',rear_gem,t,[(11,184),(21.2,180.1),(34.4,193.7),(30.6,165.4),(29.7,140.7),(16,157.8)],23.9,5.95,'deep',.24)
        side('K14 · 尾翼光导',rear_gem,t,[(19,172.5),(28.3,183.9),(32,186.1),(26.34,160.5),(22.98,150.39)],
              24,1.64,'psy',.21)
        A.line('F9 · 尾翼斜封口',rear_gem,[(t*24.39,26.6,166),(t*25.14,32.93,182.9)],.3,'ice')
        # Rear cheeks define the shadow gaps around K14 and slide forward behind F11.
        seat=hinge('F11 · 后缘密合板',p,(t*24.1,22,188),closed=(t*1.2,2.8,-5.3),
             turn=(-5.13,0,0),span=(.35,.79),spin=(0,-t*7,0),phase=(.25,.94))
        side('F11 · 胫后护板',seat,t,[(12.92,180.38,1.56),(16.3,183.62,1.12),
             (23.04,178.49,.6),(29.79,193.72,.13),(37.25,201.22,-1.08),(39.65,193.92,-1.33),
             (36.51,161.7,-3.45),(31.59,142.03,-4.5),(26.41,144.18,-4.3),(23.13,157.3,-2.8),
             (21.3,165.85,-1.1)],25.15,3.66,'pearl',.26)
        A.line('F11 · 护板分型线',seat,[(t*24.45,28.6,178.07),(t*22.52,32.84,165.34),
                 (t*21.72,36.85,162.7)],.138,'ice')
        side('F11 · 腓侧内甲',p,t,[(19.2,183.7,-.3),(25.3,189.47,-1.7),(30.71,169.6,-2.4),
             (31.67,137.3,-3.49),(22.53,121.53,-3.26),(15.7,124.1,-2.81),(13.9,147.53,-1.25)],21.42,4.59,'steel',.32)
        # Trapezoidal inner fairing closes the radiator slot as the crystal retracts.
        trim=hinge('F11 · 回收护门',p,(t*20.2,17.51,149.36),closed=(t*4.8,0,-.32),
             span=(.34,.94),spin=(0,-t*17.2,0),phase=(.11,1))
        side('F11 · 嵌接斜板',trim,t,[(14.1,169.1,1),(23.4,171.22,1.34),(28.87,154.31,.01),
            (33.47,143.34,-.65),(24.21,134.13,-1.89),(20.43,125.3,-1.9),(13.1,133.14,-1.72),
            (11.73,148.6,-.83)],19.96,2.56,'pearl',.31)
        A.line('F11 · 回收板折边',trim,[(t*18.25,19,131.44),(t*19.35,25.6,141.06),
             (t*19.61,30.1,143.57)],.14,'ice')
        # Front and rear service loops meet under the side panel.
        for i in range(3):
            A.rod('T17 · 滑轨加强肋',p,(t*20,-16,181-i*8),(t*20,15,181-i*8),3,3.6,'metal',.13)
        A.box('U28 · 侧扣伸缩舌',p,(t*22.6,.3,136.1),(4.2,5.3,39.4),'black',.26,cut=.71)
        A.rod('U28 · 银边导轨',p,(t*24.9,-.86,118.3),(t*24.9,-.86,151.3),.98,.75,'metal',.06)
        side('U28 · 侧扣',p,t,[(-7.2,120.65),(7.2,120.65),(5.3,105.85),(-4.3,105.85)],
             26.4,6.3,'steel',.49)
        stud(p,(t*26.4,.5,112.8),(t,0,0),2.02,'steel','black')
        # F5 upper vent and F1 lower vent are hinged independently about real axes.
        shutters(p,t)
    A.line('D14 · 斜边细缝',p,[(s*1.45,-32.91,123.5),(s*3.87,-32.91,125.7),(s*5.45,-32.91,125.7)],
           .145,'ink')
    panel_mark(p,(-s*6.8,-32.62,131.55),(0,-1,.056),6.53,'VENT',2)
    stud(p,(s*11.32,-32.93,135.75),(0,-1,.057),1.03,'ice','metal')
    rear_fairing(p)


def shutters(p,t):
    # Four lamellae per flank. Paired upper and lower shutters open in two stages.
    x=t*23.15; y=.1
    A.cyl('T18 · 上铰轴',p,(x,-8.9,230.3),(x,8.9,230.3),1.82,'steel',.11,18)
    A.cyl('T19 · 下铰轴',p,(t*26.3,-9.6,188.3),(t*26.3,9.6,188.3),1.8,'steel',.11,18)
    side('T17 · 上铰耳座',p,t,[(-9.7,224),(-8.5,232.3),(-6.45,233.2),
          (7.68,233.2),(9.58,226.3),(6.26,220.33),(-6.96,220.33)],22.97,8.44,'steel',.34)
    A.ring('T18 · 恒力弹簧座',p,(x,-6.19,230.3),(x,6.19,230.3),3.11,1.83,'black',.17,22)
    A.rod('T24 · 活动铰片',p,(t*16.5,6,217.28),(t*22.8,6,230.08),3.63,3.41,'metal',.19)
    a=hinge('T18 · 上翼轴',p,(x,y,230.3),spin=(0,-t*49,0),extra=(t*1.15,-.5,1.7),phase=(.05,.76))
    b=hinge('T19 · 胫翼轴',p,(t*26.3,y,188.3),spin=(0,-t*37.5,0),extra=(t*1.2,0,1.56),phase=(.23,.98))
    tip=hinge('T23 · 复合翼轴',p,(t*23,8,177),spin=(0,-t*23,0),phase=(.36,.94))
    # Intermediate K links deploy at half the angle of the outer white doors.
    upper_gem=hinge('K16 · 晶翼中间节',p,(x,y,230.3),spin=(0,-t*27.3,0),phase=(.10,.76))
    lower_gem=hinge('K17 · 晶翼内支点',p,(t*25.8,y,188.3),spin=(0,-t*18.2,0),phase=(.29,.92))
    A.rod('T18 · 藏式滑块',p,(t*19.6,.3,195.3),(t*21.8,.3,226.31),8,2.91,'black',.4,(1,0,0))
    for d in PAIR:
        A.rod('T18 · 导向丝杆',p,(t*21.84,d*4.85,194.6),(t*21.84,d*4.85,224.44),1.75,1.99,'metal',.18,(1,0,0))
        A.rod('T19 · 闭锁槽',p,(t*18.36,d*5.65,151.55),(t*21.7,d*5.65,185.07),3.4,2.45,'steel',.21,(1,0,0))
    for z in (202.9,214.67,223.16):
        A.box('T18 · 伸缩挡块',p,(t*21.44,0,z),(3.88,9.84,2.18),'steel',.24,cut=.52)
    # Transparent frames have depth and relief. They remain inset in the closed armour.
    side('K15 / K16 · 上翼锁耳',upper_gem,t,[(-8.8,228.5,-2.5),(6.1,229.4,-2.6),(12,216,-.9),
                   (12,198,.5),(6,193,1),(-5.7,192,1),(-12.25,198,1.1),(-13.5,207,1)],24.14,2.67,'psy',.21)
    side('T24 · 上翼滑座',upper_gem,t,[(-5.7,229,-2.25),(5.3,229,-2.25),(6.8,210,1),(-6.53,210,1)],23.4,2.24,'deep',.21)
    side('K17 / K18 · 胫翼锁耳',lower_gem,t,[(-13,185),(14,185),(13.15,166,-2),(6.7,152,-4.7),
                   (4.5,147.1,-5.74),(-5,145.35,-5.74),(-9.41,154.7,-4.2),(-14.3,169.3,-1.43)],25.05,2.2,'psy',.27)
    side('T19 · 透明压条',lower_gem,t,[(-5,183),(-1.4,184.7),(-1,150.6,-4.8),(-5.73,148.3,-5.5)],25.1,1.14,'deep',.17)
    side('K18 · 复合翼内层',tip,t,[(15,181,1),(23,176.2,1),(26,145,-1.6),(17.7,134.4,-2.4),
               (10.1,147.3,-1.2)],22.5,3.5,'psy',.26)
    side('K17 · 前卡齿',tip,t,[(-15.4,180,1),(-7,175.8,.7),(-8,148,-2.3),(-14,139,-3.2),
             (-20,154.3,-1.5)],22.7,3.45,'deep',.23)
    # Inner relief follows both covers when the lower doors lean outward.
    for d in PAIR:
        A.rod('F5 · 散热背肋',a,(t*22.64,d*4.5,225.4),(t*26.1,d*6.13,198.52),
             2.71,2.2,'ice',.21,(1,0,0))
        A.rod('F1 · 散热背肋',b,(t*25.72,d*7.1,182.61),(t*19.51,d*7.26,147.18),
             2.11,2.03,'ice',.18,(1,0,0))
        A.rod('K15 · 透明肋',upper_gem,(t*25.09,d*10.15,199.74),(t*23.67,d*10.16,220.46),
              .88,.47,'deep',.11,(1,0,0))
        A.rod('K17 · 透明肋',lower_gem,(t*24.98,d*8.7,182.24),(t*20.56,d*7.4,149.34),
              .86,.53,'deep',.11,(1,0,0))
    # F5. Two proud longitudinal bevels, matching upper aperture and lower bridge.
    def cut(y,z):
        return (t*(29.72-.154*(190-z)-.0069*abs(y)**2) if z<190 else
                t*(29.72-.15*(z-194)-.0069*abs(y)**2),y,z)
    def rake(name,node,outline,mat,bv,d=2.2):
        A.plate(name,node,[cut(y,z) for y,z in outline],(-t*d,0,0),mat,bv)
    # Build the rectangular face around the black optically inset slot as three parts.
    rake('F5 · 翼眉',a,[(-7,236.5),(7,236.5),(8.7,231.4),(1.9,230.75),(-1.9,230.75),(-8.7,231.4)],'pearl',.24)
    for d in PAIR:
        rake('F5 · 两侧锁片',a,[(d*y,z) for y,z in [(8.5,231.4),(14.2,225.55),(18.5,209.25),
                  (17.06,192.1),(10.64,187.2),(8.7,193.75),(1.7,194.4),(1.7,230.75)]],'white',.36)
        stud(a,cut(d*9.82,225.1),(t,.137*d,.15),.88,'ice','metal')
    rake('F5 · 芯部榫块',a,[(-2.65,210.33),(2.65,210.33),(2.65,194.48),(-2.65,194.48)],'white',.17)
    A.rod('F5 · 竖向检视孔',a,(t*27.3,0,210),(t*24,0,231),3.44,1.9,'seam',.21,(1,0,0))
    A.rod('F5 · 孔内封片',a,(t*27.85,0,211.6),(t*25.9,0,225.4),1.64,.8,'steel',.12,(1,0,0))
    panel_mark(a,cut(0,205.4),(t,0,.15),11,'09   CAUTION',0)
    # F1 main flap, divided between the centre and the two canted flanks.
    for d in PAIR:
        rake('F1 · 放射折面',b,[(d*y,z) for y,z in [(9.8,188.9),(17.6,191.3),(17.3,173.5),(14.5,153),
                 (10.3,132.7),(2.55,132.7),(2.55,164.03),(.65,164.03),(.65,189.9)]],'white',.33)
        rake('F1 · 下缘折片',b,[(d*y,z) for y,z in [(16.5,169),(23.2,163.87),(29.7,157.83),(31.4,141.9),
                 (24.7,146.95),(10.95,132.7),(14.92,151.7)]],'pearl',.25)
    rake('F1 · 过桥榫',b,[(-11.8,187.65),(-8.53,194.1),(8.53,194.1),(11.8,187.65),(2.2,182.8),
           (2.2,164.42),(-2.2,164.42),(-2.2,182.8)],'white',.26)
    A.rod('F1 · 端部黑线',b,(t*29.86,-5.6,191.7),(t*29.86,5.6,191.7),1.61,1.03,'ink',.21,(1,0,0))
    A.rod('F1 · 检视狭缝',b,(t*25.2,0,164.65),(t*28.11,0,180.7),1.42,1.13,'ink',.19,(1,0,0))
    A.rod('U28 · 中央遮片',b,(t*25.18,0,164.2),(t*20.6,0,134.04),4.75,2.55,'black',.21,(1,0,0))
    for d in PAIR:
        stud(b,cut(d*13.34,188.35),(t,.2*d,-.13),1.21,'ice','metal')
    panel_mark(b,cut(0,157.15),(t,0,-.154),5.12,'CAUTION',2)


def rear_fairing(p):
    # The hinge lays the long G11 panel down the spine of the calf in Unicorn mode.
    c=hinge('G11 · 后甲铰臂',p,(0,31.5,206),turn=(-16.1,0,0),
            arc=(2.6,0,0),span=(.47,.88),spin=(1.45,0,0),phase=(.2,1))
    A.cyl('G11 · 转轴',p,(-15.65,31.5,206),(15.65,31.5,206),5.3,'metal',.32,36)
    for t in PAIR:
        side('G11 · 铰耳',c,t,[(24.67,209.9),(27,213),(36.72,213),(42.7,201.7),
             (46.43,192.56),(37.25,183.66),(26,197)],13.6,4.66,'steel',.42)
        A.ring('G11 · 轴承',c,(t*14,31.5,206),(t*16.14,31.5,206),6.2,3.52,'steel',.26)
        A.cyl('G11 · 端盖',c,(t*15.66,31.5,206),(t*16.65,31.5,206),3.38,'black',.12)
        A.rod('G11 · 排气仓支架',c,(t*8.6,30.5,194.4),(t*8.6,42.92,142.14),5.3,6.72,'steel',.29)
    A.loft('K4 · 蓝晶导流壳',c,[zring(126.5,6.4,36.4,42.3,1.2),zring(132,9.9,31.4,44.2,2.72),
               zring(167,14.6,26.2,47.3,4.31),zring(189,12.24,26.6,42.62,3.22),
               zring(194.2,8.6,30,42.3,3.4)],'deep',.36)
    A.loft('G11 · 后甲脊板',c,[zring(61.6,8.2,75.65,80.77,1.66),
           zring(65.5,9.52,72.24,80.93,2.18),zring(82,10.61,63.7,75.65,2.18),
           zring(151.8,13.1,37.6,53.65,3.75),zring(171.7,13.86,35.2,55.67,4.74),
           zring(191,13.86,33.61,49.75,4.59),zring(210.4,13.6,29.23,39.7,3.2),
           zring(213.22,12.1,29.11,37.5,2)],'white',.54)
    # White side returns run beside the rear crystal bell, exposing a slim sloping intake.
    for t in PAIR:
        side('G11 · 后罩上反边',c,t,[(29.26,206.1,-2.4),(37.2,204.88,-1.17),(45.28,192.82,-.8),
              (50.64,169.31,-1.82),(49.27,151,-2.6),(38.66,142.76,-2.71),(34.28,150.14,-1.03),
              (36.67,175.58,-.43),(32.9,191,-1.9),(28,193.96,-2.4)],16.78,4.76,'white',.35)
        side('G11 · 后盖下内衬',c,t,[(30.54,185.74,-.64),(37.16,172.87,-.43),(34.23,150,-1),
               (41.61,132.06,-1.85),(35.79,134.69,-2),(29.93,147.76,-.74)],15.93,3.8,'ice',.29)
        side('G11 · 散热舱护肩',c,t,[(37.37,143.69,-1.06),(41.47,148.15,-.6),(48.4,148.3,-.9),
             (51.07,140.23,-1.7),(48.77,130.44,-2.27),(41.98,125.6,-2.48),(36.51,130.01,-1.25)],
              15.07,3.8,'steel',.29)
    A.plate('G11 · 下方折底',c,[(-7.21,72.93,65.74),(7.21,72.93,65.74),
                       (9.1,60.42,92.26),(-9.1,60.42,92.26)],(0,1.3,.34),'pearl',.21)
    for t in PAIR:
        A.line('G11 · 长边检修线',c,[(t*9.57,77.21,72.15),(t*11.28,61.4,119),
                           (t*11.4,54,142.61)],.165,'ice')
        side('G11 · 尾翼端折面',c,t,[(79.5,65.6,-1.86),(75,81.5,-.8),(66.6,104.3,.28),(66.4,97.8,.1),(74,72.5,-1.2)],
             10.5,1.33,'pearl',.23)
    # Fine rear markings at the two numbered positions on the reference sheet.
    panel_mark(c,(0,47.21,196.1),(0,1,.518),12.11,'04  RELEASE',0)
    panel_mark(c,(0,54.08,153.5),(0,1,-.10),11.5,'CAUTION',1)
    panel_mark(c,(0,56.82,142.49),(0,1,.319),13.1,'HEAT VENT',2)
    A.line('G11 · 上方标线',c,[(-9.34,55.58,171.9),(9.34,55.58,171.9)],.126,'ice')
    A.line('G11 · 短插槽',c,[(-1.77,53.9,154.5),(-1.77,54.68,161), (1.77,54.68,161),(1.77,53.9,154.5)],.15,'ice')
    # Behind the articulated cover, a nested stepped bell and an independently hinged crystal vane.
    small=hinge('K4 · 内折导流片',p,(0,31.5,161),turn=(-10,0,0),span=(.53,.85))
    A.loft('K4 · 内侧晶片',small,[zring(80.8,4.2,45.5,48,1),
             zring(91,8,40.2,46.8,1.5),zring(120.5,10,31.7,38.5,2.2),
             zring(155.2,9.2,25.7,34.5,2),zring(164.3,7.6,25,31.27,1.3)],'deep',.29)
    for t in PAIR:
        side('G11 · 尾叶内蒙皮',small,t,[(25,160,-.7),(33.84,154.21,0),(40.5,116.4,-.6),
            (45.93,95.08,-1.74),(47.52,78.55,-2.5),(41.17,88.53,-1.14),(30.47,121.22,-.54)],
             11.37,2.4,'navy',.29)
        A.line('K4 · 晶层棱线',small,[(t*6,41.2,94.3),(t*7.7,34.85,119.5),(t*7.7,30.24,151)],.56,'psy')
    q=Vector((0,35.56,141.57)); n=Vector((0,.38,-1)).normalized()
    A.cyl('Q3 · 散热口基部',c,q-n*5,q+n*4,8.7,'steel',.26,32,9.15)
    for i in range(4):
        A.ring('Q3 · 环形导流口',c,q+n*(3.6+i*2.46),q+n*(6.04+i*2.46),8.4+i*.37,6.5+i*.29,'metal',.13,36)
    A.ring('G5 · 白瓷护环',c,q+n*13,q+n*15.81,9.82,7.6,'pearl',.16,36)
    A.cyl('Q3 · 消光内衬',c,q+n*3,q+n*7.9,6.71,'seam',.11,36)
    A.ring('Q3 · 内层导光',c,q+n*8,q+n*8.8,5.4,4.9,'azure',.07,32)





def cuff(p,s):
    """Split ankle shroud. The side locks lift clear before the cuff rides down U20."""
    # The dark core continues under the shroud to the universal joint on the shoe.
    A.loft('U20 · 下踝伸缩件',p,[zring(62,10,-13,14,3),zring(67,14,-15,18,4),
           zring(79,15.5,-16,21,3),zring(103,13.83,-13,20,3)],'steel',.52)
    for i in range(3):
        A.box('U20 · 踝部滑座',p,(0,3,83.1+5.23*i),(29.6,34.2,3.3),'black',.33,cut=5.8)
        A.box('U20 · 啮合齿',p,(0,20.3,84.4+5.23*i),(20.6,3.2,3.1),'metal',.21,cut=.75)
    A.cyl('U26 · 下轴销',p,(-20.3,0,72.8),(20.3,0,72.8),7.9,'steel',.31,28)
    for t in PAIR:
        A.ring('U26 · 密封圈',p,(t*17.4,0,72.8),(t*20.73,0,72.8),8.3,6.3,'black',.23)
        A.cyl('U26 · 导向销',p,(t*20.73,0,72.8),(t*21.34,0,72.8),5.4,'metal',.17,28)
        stud(p,(t*21.35,0,72.8),(t,0,0),2.94,'steel','black')
        A.rod('T · 胫甲下撑',p,(t*10.2,10,114.2),(t*10.2,25.5,109.1),3.96,5.77,'steel',.14)
    # K7 blue section is folded to the same slopes as the white plates above and below.
    arc=[(-15.5,-32.4,116.35),(-5,-32.41,116.35),(10.44,-32.41,130.1),
         (15.68,-32.41,130.1),(20.3,-26.1,125.8),(21.51,-19.31,119.78),
         (21.67,-10.13,129.6),(21.68,9.82,129.6),(21.3,22.3,118.8),
         (18.92,28,116.51),(13.1,30.7,116.51),(-12.71,30.7,116.51),
         (-18.92,28,116.51),(-21.3,22.3,118.8),(-21.68,9.82,129.6),
         (-21.67,-10.13,129.6),(-21.51,-19.31,119.78),(-20.3,-26.1,117.0)]
    for i,inds in enumerate(([17,0,1,2,3,4,5],[5,6,7,8,9,10],[10,11],[11,12,13,14,15,16,17])):
        step=((0,6,1.3),(-s*5.75,0,.48),(0,-5.2,0),(s*5.75,0,.48))[i]
        holder=hinge('K7 · 四分晶环',p,(0,0,117),closed=step,span=(.16,.63))
        def moulding(delta,k):
            row=[Vector((s*arc[j][0]*k,arc[j][1]*k,arc[j][2]+delta)) for j in inds]
            row[0]+=(row[1]-row[0]).normalized()*.085
            row[-1]+=(row[-2]-row[-1]).normalized()*.085
            return row
        band('K7 · 踝环晶体',holder,[moulding(-16,.911),moulding(-9,1.0),moulding(2,1.0),moulding(6,.89)],
             .91,'psy' if i else 'deep',.26)
    for t in PAIR:
        pipe=hinge('K7 · 内接导管',p,(0,0,117),closed=(-t*5.75,0,.48),span=(.16,.63))
        A.line('K7 · 双斜角光导',pipe,[(t*21.84,-20.4,113.54),(t*21.90,-10.6,124.2),
             (t*21.88,9.14,124.2),(t*21.41,21.83,114.2)],.59,'azure')
    for t in PAIR:
        # A return lip backs the opening when the ring withdraws.
        inner=hinge('I6 · 锁舌内衬',p,(t*18,0,114),closed=(t*5.83,0,.3),span=(.12,.60))
        side('I6 · 嵌合条',inner,t,[(-25.13,120.7),(-14,131.57),(-5.63,134.11),(11.65,133.39),
             (31.7,118.7),(28.8,107.17),(18.41,110.75),(-23,109.18)],17.6,3.37,'pearl',.37)
    hood=hinge('I5 / I6 · 踝甲滑移',p,(0,0,102),closed=(0,-1.55,8.37),span=(.11,.59))
    # Layered inner guides are visible through the front fork even with the foot released.
    A.loft('I5 · 踝前作动盒',p,[zring(67,12.35,-20.53,-6.11,2.71),zring(83,14,-28,-10,3.2),
               zring(96.5,16,-34.1,-12,3.6),zring(109,18,-32.9,-15,3.8)],'black',.34)
    for t in PAIR:
        A.rod('U21 · 踝甲内骨',p,(t*14,-8.15,72.1),(t*16.8,-28.3,107.7),6.5,7.91,'steel',.3)
        A.rod('U20 · 足背导柱',p,(t*6.19,-16.31,68.26),(t*6.19,-31.2,94.6),3.9,5.2,'metal',.17)
        A.cyl('U20 · 足背滑轮',p,(t*14.76,-21,83.15),(t*20.61,-21,83.15),5.02,'steel',.21,24)
        A.ring('U20 · 足背压圈',p,(t*19.6,-21,83.15),(t*21.21,-21,83.15),4.06,2.15,'metal',.13,24)
        A.rod('U20 · 连接块',p,(t*12.77,-27,92.6),(t*15.02,-42.86,95),4.66,6.25,'black',.31,(0,0,1))
        side('I6 · 扣座外装甲',hood,t,[(-44.65,92.66),(-34.61,110.22),(-25.92,109.76),
                   (-26.73,80.89),(-37.14,76.3),(-43.96,80.72)],19.49,5.95,'pearl',.26)
        side('I5 · 扣座内板',hood,t,[(-46.74,100),(-30.97,101),(-28.67,83.4),
            (-38.72,80.51),(-46.11,85.1)],15.2,5.12,'ice',.29)
    # Forward crest with an asymmetric break into the shin and the small notch over U8.
    opening=[(-21,88.27),(-10.66,89.47),(-10.66,94.35),(-6.82,94.35),(-5.21,96.53),
          (5.22,96.53),(7.1,94.35),(10.67,94.35),(10.67,89.47),(21.4,88.27),
          (21.4,111.7),(17.41,125.55),(10.85,128.76),(-4.35,115.48),(-15.64,115.48),(-21,111.77)]
    def front(yz):
        return [(s*x,-47.6+(z-88.3)*.349,z) for x,z in yz]
    A.plate('D12 / D15 · 踝前冠',hood,front(opening),(0,8.47,-.7),'white',.4)
    # Narrow bevels from central plate to either side of the ankle.
    for t in PAIR:
        y_top,z_top=(-34.64,125.59) if t==s else (-38.13,115.57)
        rows=[[(t*20.45,-47.73,88.31),(t*23.1,-45.09,88.97),(t*25.79,-34.4,89.65),(t*25.93,-30.16,86.55)],
              [(t*20.47,-42.63,102.26),(t*24.63,-39.64,101.73),(t*26.86,-31.3,103.3),(t*26.16,-26.4,104.1)],
              [(t*16.84,y_top,z_top),(t*20.17,y_top+.7,z_top-.23),(t*21.2,-28.1,110.46),(t*23.63,-22.5,113.66)]]
        # Follow the bisector of the arch and its side return to keep thickness through the fold.
        shell('D · 踝甲折角',hood,rows,(-3.75*t,2.4,-.25),'white',.3)
        # Deep side gorges allow the dark wedge leading to the hinge to be seen.
        cheek=hinge('D20~23 · 踝部止挡翻片',hood,(t*24,-13,106),
              via=(t*4.24,0,0),arc=(0,-t*6.8,0),span=(.025,.62))
        side('D18 / D21 · 前踝板',cheek,t,[(-34,108,-1.8),(-22.2,112.45,-.7),(-11.8,120,0),
            (-7.2,120,0),(-5.7,105.1,.7),(-2.52,98.1,.45),(-8.2,74.03,-2.5),(-14.32,71.7,-2.7),
            (-29.1,77.08,-1.95),(-33.6,88.4,-1),(-36.76,92.6,-1)],
            27.6,5.37,'white',.38)
        side('D19 / D20 · 后踝板',cheek,t,[(5.75,119.5,0),(11.3,119.5,.1),(23.7,114.5,1.63),
            (33.9,118,2.55),(39.46,115.6,2.66),(35.9,102.6,2.7),(29.4,99.5,2.18),
            (25,78.4,-.4),(13.6,71.44,-2.5),(8.46,74.4,-2.45),(2.9,98.4,.64),
            (5.83,105,.65)],27.6,5.5,'white',.34)
        A.line('D · 前板钣缝',cheek,[(t*26.1,-31.05,81.7),(t*27.9,-25.06,88.2),(t*27.95,-23.6,100.4),
                 (t*27.25,-17.77,106.6),(t*27.19,-17.77,113.82)],.124,'ice')
        A.line('D · 后板钣缝',cheek,[(t*28.15,26,83.87),(t*28.38,20.6,90.34),
                      (t*28.5,20.6,98.1),(t*29.2,28.52,105.21)],.15,'ice')
        side('D · 胫前挡片',hood,t,[(-48.6,97.12),(-42.3,112.7),(-35.4,129.16),
             (-31.52,128.15),(-27.18,114.6),(-27.61,101.54),(-35.4,89.6),(-51.91,74)],
             21.9,2.9,'pearl',.29)
        A.line('D · 后缘分界线',hood,[(t*22,-45.73,103.03),(t*22,-38.75,95.16),
                        (t*22,-35.17,89.65)],.145,'ink')
        stud(cheek,(t*27.44,-11.9,108.83),(t,0,0),1.43,'ice','metal')
        stud(cheek,(t*28.64,11.93,108.83),(t,0,0),1.34,'ice','metal')
        panel_mark(cheek,(t*28.59,20.45,100.73),(t,-.075,-.126),5.2,'STOP',2)
        # Tapered side bridge links the upper skirt to the lower white shoe shroud.
        side('I5 · 脚踝导向内板',p,t,[(-24.17,81),(-13.5,84.4),(-3,76.49),(-3.16,65.48),
             (-11.93,59.63),(-22.45,63.74),(-29.77,72.28)],17.86,6.61,'black',.44)
        A.cyl('U16 · 踝部支杆',p,(t*13.6,-17.72,61.2),(t*13.6,-28.44,78.65),3.66,'steel',.21,24)
        A.cyl('U16 · 支承杆缸',p,(t*13.6,-22.23,68.64),(t*13.6,-28.61,78.83),4.14,'metal',.24,24)
        A.cyl('U16 · 电镀压环',p,(t*13.6,-22.37,68.94),(t*13.6,-23.37,70.59),4.49,'silver',.14,24)
        side('I6 · 驱动连臂',hood,t,[(-38.42,85.6),(-30.57,94.23),(-18.75,89.16),(-13.3,74.62),
            (-18.21,69.42),(-28.37,71.54),(-38.42,80.05)],18.86,4.33,'steel',.32)
        A.ring('I6 · 连臂止动环',hood,(t*16.94,-23.3,77.6),(t*19.69,-23.3,77.6),3.73,2.32,'metal',.19,22)
        A.cyl('I6 · 连臂短销',hood,(t*14.55,-23.3,77.6),(t*20.13,-23.3,77.6),2.31,'black',.16,20)
        # F11 and K7 tails pivot clear last, creating the two shorter fins above the heel.
        flap=hinge('D22 / D23 · 踝尾扰流板',hood,(t*24.4,32,111.4),turn=(-9.6,0,0),
                   span=(.31,.8),extra=(t*5,1.5,0),spin=(8.3,-t*29.7,t*5.2),phase=(.33,.93))
        side('K7 · 踝后晶片',flap,t,[(30.31,114.92),(36.95,109.78),(46.17,80.58),
                     (45,76.8),(39.37,81.55),(30.13,97.58)],24.32,4.31,'deep',.3)
        side('D · 踝尾盖片',flap,t,[(29.47,112.1),(39.92,116.2),(44.26,96.2),
                     (49.89,72.99),(47.67,70.92),(42.16,76.2),(31.61,95.69)],27.32,2.6,'pearl',.31)
        A.cyl('D · 尾板短轴',flap,(t*19.5,32,111.4),(t*27.27,32,111.4),2.44,'metal',.17,24)
        panel_mark(flap,(t*27.33,36.3,108.7),(t,0,0),5.7,'D',2)
    A.line('D · 踝前上棱',hood,front([(-11,96.65),(-7.69,96.65),(-6.25,98.57),
             (6.34,98.57),(7.72,96.65),(11,96.65)]),.173,'ice')
    panel_mark(hood,(0,-42.75,102.15),(0,-1,.349),12.7,'CAUTION',0)
    panel_mark(hood,(s*12,-39.20,112.32),(0,-1,.349),4.65,'02',2)


def foot(stance,s):
    """Toe, heel, two hinged pairs of spats, sprung instep and raised ankle stem."""
    p=A.group('U · 足底基准',stance,(0,0,0),(0,0,s*1.8))
    # M series sole. Transverse sections follow the trapezoidal toe and the undercut arch.
    A.loft('M1/2-2 · 脚尖底面',p,[yring(-103.9,17.56,.65,4.6,1.5,1.2,.8),
             yring(-102.27,19.32,.26,7.8,2.17,1.7,.85),yring(-77.1,22.6,.26,10.4,1.7,1.9,.9),
             yring(-55.5,23.7,.26,12.42,1.5,2.4,.8),yring(-29.55,25.3,.26,13.27,1.85,2.4,1.35),
             yring(-25.2,24.41,1.33,13.30,1.99,2.6,1.62),yring(-9.26,21.49,16.58,22.63,2.4,2.2,1.42)],'navy',.38)
    A.loft('M1/2-3 · 蓝色脚尖甲',p,[yring(-104.52,17.41,1.72,4.7,1.6,.85,.7),
            yring(-100.1,19.24,3.07,10,1.87,2.1,1),yring(-75.3,21.08,5.14,21.92,2.71,2.7,1.1),
            yring(-68.25,21.35,6.14,22.48,2.82,2.7,1.1),yring(-59.18,21.92,9.13,21.9,2.61,2.6,1.31)],'navy',.37)
    A.loft('U10 / U14 · 足芯主梁',p,[yring(-74,14.2,7,19.68,2.4,2.7,1.8),
            yring(-45,17.4,8.9,30,2.7,3.2,3),yring(-18,18.8,10.1,37,2.7,3,1.67),
            yring(0,18.8,20,44.5,4.2,3.7,1.7),yring(21,16.78,26.1,43,4.1,3.6,1.4)],'steel',.53)
    # The inset sole carries actual split grip pads and the keyed centre channel.
    for ind,(y1,y2,w) in enumerate([(-99.9,-86.2,17.61),(-84.9,-66.4,19.4),(-65.2,-51.45,20.94),
                                     (-49.7,-39.5,22.22),(-38.07,-29.54,22.9)]):
        for t in PAIR:
            pts=[(t*3,y1+1.4),(t*(w-2),y1),(t*w,y1+2.3),(t*w,y2-1.4),
             (t*(w-1.6),y2),(t*3,y2-2),(t*2,y2-3),(t*2,y1+2.2)]
            A.top('M1/2-2 · 分段足垫',p,pts,0,.95,'rubber',.19)
            A.rod('M1/2-2 · 足垫沟槽',p,(t*4.5,y1+3.4,.132),(t*(w-1.4),y1+3.5,.132),
                  .62,.25,'seam',.045,(0,0,1))
    A.box('M1/2-2 · 足弓加强件',p,(0,-61.4,.5),(2.51,60,.8),'steel',.19,cut=.9)
    for t in PAIR:
        # Navy cheek cut into three deliberate sections instead of one extrusion.
        side('M1/2-3 · 脚尖侧翼',p,t,[(-80,3,-1.6),(-72,18.5,-1.8),(-56.53,24,-.4),(-43,20,0),(-38.3,14,.25),(-40,.81,.27),(-69,.81,-.35)],
             23.94,5.05,'navy',.35)
        side('M1/2-3 · 足弓侧翼',p,t,[(-47.28,20.87),(-28.3,27.9),(-14.2,31.3),(-8.53,24.1),(-8.16,16.4),(-24.7,.97),(-39.4,.97),(-38.14,12.75)],
             25.04,6.31,'navy',.41)
        A.line('M1/2-3 · 指端折线',p,[(t*22.04,-73.55,17.05),(t*23.47,-63,2.29)],.224,'black')
        A.line('M1/2-3 · 鞋底分界',p,[(t*25.2,-40,1.17),(t*25.19,-38.7,13),
                    (t*25.17,-46.97,20.4)],.21,'black')
        A.line('M1/2-3 · 银边',p,[(t*25.07,-26.3,3.05),(t*23.37,-9.45,19.38)],.19,'metal')
    # Ceramic instep, topped by the moving G3 tongue below.
    A.loft('G7 · 脚面外甲',p,[yring(-73.8,18.42,18.1,22.25,2.2,1.4,.8),
              yring(-67.38,19.91,17.5,27.1,3.3,3.55,1.25),yring(-48.54,21.04,20,39.33,3.5,3.4,1.9),
              yring(-39.68,20.57,20.48,41.12,3.2,3,1.86),yring(-24.94,20.02,24.67,42.5,3.1,3,1.6),
              yring(-18.51,18.23,27.11,37.59,2.9,2.54,1.4)],'white',.45)
    for t in PAIR:
        A.line('G7 · 刻痕',p,[(t*14.31,-70.77,24.58),(t*14.31,-67.6,27.14),(t*14.38,-62.6,30.26)],.179,'ice')
        A.line('G7 · 鞋头饰边',p,[(t*16.37,-65.15,28.58),(t*16.85,-53.87,35.98)],.185,'pearl')
    A.line('G7 · 分界槽',p,[(-15.68,-73.47,22.54),(15.66,-73.47,22.54)],.179,'steel')
    # Heel pivot. The compensating rise clears both the plane and the swing of the ankle locks.
    heel=hinge('U15 · 后跟翻转',p,(0,17,25),closed=(0,8,.05505),turn=(-90,0,0),
              via=(0,.72,9.84),span=(.33,.85))
    A.loft('M1/2-4 · 脚后跟',heel,[zring(.29,19.2,14,36,2.54),zring(3.7,20.5,13.2,39.5,2.82),
             zring(10,20.57,12.79,42,2.83),zring(31.57,20.5,10.8,42,3.2),zring(42.7,18.4,8.7,31.7,2.6)],'navy',.41)
    A.box('M1/2-4 · 后跟足垫',heel,(0,25.46,.38),(34.4,19.03,.76),'rubber',.21,cut=2.22)
    A.box('M1/2-4 · 下翻支承',heel,(0,41.648,20.34),(34.65,.636,19.63),'navy',.15,cut=.18)
    A.face('M1/2-4 · 限位凹槽',heel,[(-2.7,31.81),(2.69,31.81),(2.69,12.23),(-2.67,12.23)],
              42.02,-.58,'black',.16)
    A.face('M1/2-4 · 限位嵌片',heel,[(-2.1,31.36),(2.1,31.36),(2.1,13.07),(-2.1,13.07)],
              42.055,-.43,'navy',.16)
    # G6 cap is on the foot, independent of the rotating heel insert.
    cap=hinge('G6 · 后跟滑罩',p,(0,17,45),closed=(0,.74,-10.24),via=(0,1.3,2.4),span=(.12,.72))
    A.loft('G6 · 后跟上盖',cap,[zring(42.34,23.03,-3.72,39.2,3),zring(47.7,24.79,-4.76,39.39,2.88),
                 zring(59.16,22.93,-2.45,34.79,3.4)],'white',.39)
    A.cyl('U15 · 翻转轴',heel,(-22.3,17,25),(22.3,17,25),5.42,'black',.25,30)
    for t in PAIR:
        side('G6 · 后跟夹板',cap,t,[(-4.04,31.21),(-3.95,54.2),(8,59.51),(33.5,59.35),(40.71,44.45),
                        (32.32,39.87),(20.48,23.08),(3.21,20.72)],24.2,3.46,'pearl',.42)
        A.line('G6 · 工艺刻线',cap,[(t*24.26,24.53,52.15),(t*24.26,34.89,52.15)],.24,'ice')
        A.cyl('U15 · 后跟支销',cap,(t*20.24,17,33.2),(t*24.54,17,33.2),3.65,'metal',.21,22)
        stud(cap,(t*24.54,17,33.2),(t,0,0),2.65,'black','steel')
    A.box('U24 · 旋转基座',cap,(0,1.3,52.55),(36,37,15.7),'black',.4,cut=4.25)
    A.cyl('U26 · 下踝盘',cap,(0,0,54.44),(0,0,62.28),16.32,'steel',.25,32)
    A.ring('U16 · 踝关节压环',cap,(0,0,60.23),(0,0,62.85),16.64,13.62,'metal',.17)
    A.box('U27 · 踝关节内座',cap,(0,-1,63),(23.51,27,12.05),'black',.39,cut=4.7)
    # Rectangular two-axis shoe yoke and an inset ribbed boot under the ankle.
    A.loft('U2 · 足背前轭',cap,[zring(30.4,13.6,-30.03,-7.7,2.94),
             zring(39.5,16.71,-34.31,-7.7,3.75),zring(48.31,17.64,-32.62,-7.1,4.62),
             zring(56.7,17.1,-22.43,-6.35,3.14),zring(62.25,13.21,-15.6,-6.11,3)],'steel',.47)
    for t in PAIR:
        side('U2 · 踝架外翻边',cap,t,[(-25.77,53.44),(-14.2,61.2),(-7.8,58.72),(-4.31,47.51),
                  (-16.1,33.83),(-27.4,36.45),(-31.91,46.07)],19.88,4.97,'black',.39)
        A.cyl('U2 · 前踝支承销',cap,(t*13.91,-20.3,46.15),(t*20.34,-20.3,46.15),5.6,'steel',.26,24)
        stud(cap,(t*20.37,-20.3,46.15),(t,0,0),3.33,'metal','steel')
        A.cyl('U1 · 合页保险栓',cap,(t*20.77,-8,30),(t*26.17,-8,30),4.4,'steel',.18,20)
    for z in (40.16,43.8,47.24):
        A.rod('U2 · 防尘胶叠',cap,(-12,-34.1+(z-40)*.21,z),(12,-34.1+(z-40)*.21,z),2.16,2.23,
              'rubber',.27,(0,1,.12))
    A.cyl('U13 · 足背转轴',cap,(-22.64,-8.1,49.1),(22.64,-8.1,49.1),6.3,'steel',.21,30)
    spats(p,cap)
    tongue(p,s)



def spats(p,cap):
    # G9/G10 fan with a real bevel over the compressed toe. K5/K6 nest under G1/G2.
    for t in PAIR:
        fore=hinge('G9 / G10 · 足侧前翼',p,(t*25.87,-8,30),closed=(0,6,-1.42),
             turn=(56,0,0),via=(t*2.3,-3,2.24),span=(.48,.97))
        hind=hinge('G1 / G2 · 足侧后翼',p,(t*24.9,8,47),closed=(0,-.8,-10.2),
             turn=(-51,0,0),via=(t*4.8,1.7,2.26),span=(.34,.79))
        A.cyl('U18 · 前翼转轴',fore,(t*19.44,-8,30),(t*31.69,-8,30),4.87,'metal',.25,24)
        A.ring('U18 · 前翼轴套',fore,(t*22.7,-8,30),(t*27.32,-8,30),6.31,4.89,'steel',.22,24)
        side('G9 / G10 · 翻折主片',fore,t,[(-64,71,-1.74),(-52.85,70,-1.81),(-13,45,0),
                    (-8.72,35,.25),(-8.45,29,.27),(-14.23,25,.3),(-27,24.87,0),(-39,28,-.68),(-53,48,-1.75)],
                    30.5,4.64,'white',.42)
        side('G9 / G10 · 折棱斜面',fore,t,[(-64,70.9,-1.74),(-52.64,69.95,-1.81),
                    (-13.89,45.4,0),(-15,42,.27),(-55.28,66.42,-1.44)],30.71,1.1,'pearl',.24)
        A.line('G9 · 贴面线',fore,[(t*29,-56.55,66.27),(t*29.86,-37,54.36),
                     (t*30.53,-27.09,48.64)],.145,'ice')
        A.line('G9 · 复折引线',fore,[(t*29.77,-43.32,43.68),(t*29.89,-39.04,43.11),
                    (t*30.3,-32.66,36.23),(t*30.7,-22.33,35.78)],.138,'ice')
        A.line('G9 · 内缘细槽',fore,[(t*30.58,-15.2,26.11),(t*30.58,-15.2,29.75),
                        (t*30.65,-12.1,31.74)],.128,'ink')
        panel_mark(fore,(t*29.18,-45,61.37),(t,-.032,.012),8,'04',2,up=(0,.55,.836))
        stud(fore,(t*31.75,-8,30),(t,0,0),2.1,'ice','steel')
        carrier=[(-2.7,61.74),(4.38,61.8),(19.97,47.21),(15.71,37.9),(-5.6,11.55),
             (-9.63,17.51),(-4.23,37.88),(-16.24,46.61),(-16.26,55.73),(-8.42,56.72)]
        lower_k=hinge('K5 / K6 · 翼托止退',hind,(t*24.9,8,47),closed=(-t*3.35,2,-.54),span=(.37,.81))
        side('K5 / K6 · 后翼晶托',lower_k,t,carrier,29.11,4.24,'deep',.29)
        A.cyl('U25 · 后翼轴',hind,(t*18.47,8,47),(t*31.2,8,47),5.31,'metal',.24,26)
        side('G1 / G2 · 后翼主片',hind,t,[(-1.64,62.92), (5.09,62.58), (21.21,47.34), (17.24,38.33),
                   (-5.45,13.36),(-9.21,17.2),(-3.69,38.12),(-11.31,46.07)],31.97,3.05,'white',.42)
        side('G1 / G2 · 足翼翻边',hind,t,[(-16.64,57.33),(-12.9,63.11),(-2.66,63.49),
              (6.34,54.78),(-4.26,42.28),(-16.77,47.67)],34.24,3.86,'pearl',.31)
        side('G1 / G2 · 三角嵌片',hind,t,[(-5.81,42.71),(-3.24,37.69),(-8.47,17.18),(-5.56,13.4),
              (-.62,18.74),(4.73,43.17),(8.11,48.47),(6.24,54.3)],32.18,1.17,'white',.26)
        A.line('G1 · 后翼刻线',hind,[(t*34.23,-12.5,55.94),(t*34.24,-7.47,54.24)],.27,'ink')
        stud(hind,(t*32,13.12,48.42),(t,0,0),1.8,'steel','silver')
        panel_mark(hind,(t*32,6.16,56.84),(t,0,0),4.12,'06',2)


def tongue(p,s):
    """The spring loaded G3 closes across G7. U8 meets the cutout beneath D15."""
    node=A.group('U13 · 足舌四连杆',p,(-9.12*s,-47.5,95),(0,-s*SA,-s*1.8))
    A.motion(node,closed=(9.12*s,21.43,-39.77),turn=(-44,s*SA,s*1.8),
             via=(0,-8.35,3.56),span=(.23,.85))
    g=A.group('G3 · 锁舌装配',node,(0,47.5,-95))
    # A long central web and two raised side rails produce the original U8 fork.
    A.loft('G3 · 足背长盖',g,[zring(39.86,15.78,-61.36,-56.2,1.29),
        zring(43.33,17.11,-60.65,-51.47,1.55),zring(62.43,18.58,-56.34,-43.34,2.56),
        zring(70.56,18.71,-54.2,-41.68,2.95),zring(73.7,18.62,-53.62,-41.84,2.75)],'white',.4)
    for t in PAIR:
        A.loft('G3 · 足舌叉槽',g,[[(t*x,y,z) for x,y in row] for z,row in [
             (66.97,[(9.72,-54.93),(15.69,-54.93),(18.65,-52.61),(18.65,-41.77),(9.72,-41.77)]),
             (78.9,[(9.82,-52.23),(15.71,-52.23),(18.66,-49.55),(18.56,-39.85),(9.82,-39.85)]),
             (89.64,[(9.91,-49.19),(15.33,-49.19),(17.2,-47.71),(17.2,-39.33),(9.91,-39.33)])]],'white',.31)
        A.line('G3 · 斜向检修线',g,[(t*15.4,-58.36,53.47),(t*12.23,-57.58,56.99),
             (t*12.23,-56.53,61.62)],.124,'pearl')
        A.line('G3 · 锁舌端标',g,[(t*12.3,-60.53,44.05),(t*12.3,-59.33,49.34)],.245,'ice')
        A.rod('U6 / U7 · 支杆',g,(t*5.3,-42.9,86.15),(t*5.3,-36.75,61.3),4.8,4,'steel',.33,(1,0,0))
        A.cyl('U9 · 足舌轴',g,(t*3.44,-41,86.15),(t*9.95,-41,86.15),3.86,'metal',.18,22)
        A.cyl('U6 · 足背弹簧柱',p,(t*6.62,-17.2,42.25),(t*6.62,-28.47,54.22),2.93,'steel',.21,24)
    A.loft('U8 · 前踝锁扣',g,[zring(73.71,8.32,-55.38,-47.6,1.13),zring(76.16,9.67,-54.95,-45.6,1.36),
                  zring(86.49,9.67,-52.67,-41.42,1.43),zring(89,8.79,-51.97,-40.43,1.3)],'steel',.34)
    A.loft('U8 · 锁扣鼻',g,[zring(85.93,5.57,-52.85,-41,1),zring(95.28,5.54,-50.27,-38.32,1.05)],'steel',.31)
    A.box('U8 · 锁扣横销',g,(0,-47.15,91.9),(18.53,4.21,3.72),'black',.43,cut=.7)
    for t in PAIR:
        A.box('U8 · 卡钩状况窗',g,(t*6.84,-53.43,83.65),(1.25,.5,4.1),'black',.16,(-12,0,0))
        A.box('U8 · 状况窗高光边',g,(t*6.84,-53.62,83.57),(.38,.2,2.95),'metal',.07,(-12,0,0))
    A.line('U8 · 锁扣压线',g,[(-7.91,-54.72,77.55),(7.91,-54.72,77.55)],.2,'metal')
    # Folding carriage behind the projecting tongue. A metal channel carries both pins.
    side('U13 · 足背内滑槽',g,1,[(-51,55.2),(-47.51,72.64),(-41.55,90.16),
                 (-35.12,83.79),(-35.6,61.77),(-46.4,52.31)],10.5,21,'black',.32)
    for t in PAIR:
        side('U6 · 踝封板',g,t,[(-47.26,70.92),(-43.11,84.6),(-32.19,80.6),
                 (-30.74,71.21),(-38.76,60.61),(-46.32,61.69)],15.7,5.6,'steel',.27)
        A.cyl('U6 · 四连杆内轴',g,(t*8.4,-35.5,73.51),(t*18.13,-35.5,73.51),4.35,'black',.19,20)
        stud(g,(t*18.13,-35.5,73.51),(t,0,0),2.66)
    # Visible T-link under the lifted tongue.
    strut=hinge('U9 · 足背撑臂',p,(0,-23.7,44.82),turn=(-42,0,0),closed=(0,0,0),span=(.18,.83))
    A.cyl('U13 · 双孔轴',strut,(-9.2,-23.7,44.82),(9.2,-23.7,44.82),3.13,'metal',.16)
    for t in PAIR:
        A.rod('U9 · 足背拉杆',strut,(t*4.85,-23.7,44.82),(t*4.85,-38.69,63.69),3.9,3.83,'black',.25,(1,0,0))
