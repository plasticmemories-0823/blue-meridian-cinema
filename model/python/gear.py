"""Display accessories. Exterior forms only, in the coordinates of the silhouette chart."""
import bpy
import math
from math import cos, sin, radians, sqrt, pi, atan2, degrees, hypot
from mathutils import Vector, Matrix
import atelier as A

def switch(collection,expression,variables):
    for o in collection.objects:
        if o.type not in {'MESH','FONT','CURVE'}:continue
        for prop in ('hide_viewport','hide_render'):
            A.drive(o,prop,None,expression,variables)
class Draft:
    def __init__(self,g,scale,ou,ov,turn=True):
        self.g=g;self.s=scale;self.u=ou;self.v=ov;self.turn=turn
    def xz(self,u,v):
        if self.turn:
            u=u-36.0 if u<=724 else u+5.0 if u>=754 else u
            return ((self.v-v)*self.s,(self.u-u)*self.s)
        return ((u-self.u)*self.s,(self.v-v)*self.s)
    def xyz(self,u,v,w=0):
        x,z=self.xz(u,v)
        return (x,w*self.s,z)
    def relief(self,title,points,depth,mat='steel',bevel=.28,y=0):
        return A.face(title,self.g,[self.xz(*p) for p in points],self.s*(y-depth*.5),depth*self.s,mat,bevel)
    def plate(self,title,points,half,thick,mat='metal',bevel=.14):
        return [self.relief(title,points,thick,mat,bevel,sign*(half+thick*.5)) for sign in (-1,1)]
    def facet(self,title,outline,depth,face,raise_,mat='steel',bevel=.32):
        return A.loft(title,self.g,[[self.xyz(u,v,w) for u,v in section] for section,w in [(face,depth/2+raise_),(outline,depth/2),(outline,-depth/2),(face,-depth/2-raise_)]],mat,bevel)
    def stud(self,u,v,r,d,mat='metal',inner='black',n=32,center='steel'):
        def c(a,b,r0,m,N):A.cyl('轴盖',self.g,self.xyz(u,v,a),self.xyz(u,v,b),r0*self.s,m,min(.13 if r>3 else .066,abs(b-a)*self.s*.31,r0*self.s*.25),N)
        c(-d/2,d/2,r,mat,n)
        for t in (-1,1):
            a=t*d*.5
            c(a,a+.42*t,.805*r,inner,n)
            c(a+.36*t,a+.96*t,.58*r,center,n)
            if r>4:c(a+.96*t,a+t*1.14,.32*r,'black',6)
    def rail(self,a,b,r,mat='metal',end=None,n=16):
        return A.cyl('接杆',self.g,self.xyz(*a),self.xyz(*b),r*self.s,mat,.15,n,(r if end==None else end)*self.s)
    def stroke(self,title,points,front,r,mat):
        for t in (-1,1):A.line(title,self.g,[self.xyz(a,b,front*t) for a,b in points],r*self.s,mat,6)
def sector(cx,cy,r1,r2,a1,a2,n=16):
    def pts(r):return [(cx+sin(radians(a1+(a2-a1)*j/n))*r,cy+cos(radians(a1+(a2-a1)*j/n))*r) for j in range(n+1)]
    return pts(r2)+pts(r1)[::-1]
def strip(d,name,inner,outer,index,edge_height=4.0):
    # A continuous, cut crystal. The ridges run through the material on both faces.
    V=[];F=[];ids=[]
    count=len(inner);m=5
    for j,(q,p) in enumerate(zip(inner,outer)):
        u,v=q;x,y=p
        crest=(1 if j%2 else .34)*(1+.12*sin(4.72*j))
        for k,(t,h) in enumerate([(0,1.9),(.18,.9*edge_height),(.53,edge_height),(.78,edge_height*.68),(1,.32)]):
            a=u+(x-u)*t;b=v+(y-v)*t
            for s in (-1,1):V.append(d.xyz(a,b,s*(h*crest+.21)))
    def f(v,idx):F.append(v);ids.append(idx)
    for j in range(count-1):
        for k in range(m-1):
            a=2*(j*m+k);b=a+2*m
            for n in (0,1):
                color=1 if (j%4==index and k<2) else 0
                if k==3 and j%3==1:color=2
                f([a+n,b+n,b+2+n,a+2+n],color)
        a=j*m*2;b=a+m*2
        f((a,a+1,b+1,b),1)
        f((a+m*2-2,a+m*2-1,b+m*2-1,b+m*2-2),2)
    for a in (0,(count-1)*m*2):
        for v in range(m-1):
            i=a+v*2;f((i,i+1,i+3,i+2),0)
    return A.mesh(name,d.g,V,F,['fx','fx2','fx3'],.022,indices=ids)
def hj_fx(d):
    for s in (-1,1):
        inner=[];outer=[]
        for j in range(43):
            t=j/42
            u=24.8+291*t**.90
            shape=(t**1.09)*66
            step=1.55 if j%2 else -.4
            outer.append((u+(.8 if j%2 else 0),90+s*(1.8+shape+step)))
            # V-cut provides a solid seat for the white cheek plates
            inner.append((24+230*(1-(1-t)**3.2)+67*t,90+s*(.05+max(0,(t-.56)/.44)*17)))
        strip(d,'XF2  蓝晶扇面',inner,outer,1 if s>0 else 3,3.79)
    inner=[];outer=[]
    for j in range(59):
        t=j/58;th=radians(-31+62*t)
        r=272+(3.4 if j%2 else -.44)+sin(j*4.7)*1.38
        inner.append((373+sin(th)*211,-6+cos(th)*211))
        outer.append((373+sin(th)*r,-6+cos(th)*r))
    strip(d,'XF4  弧形蓝晶',inner,outer,1,4.92)
def hj(d):
    # White and blue crown in multiple, independently editable layers
    d.relief('XF  三角护面',[(215.75,90.56),(326,62),(322,78),(275,90.5),(275,91.6),(322,108),(317,124),(215.75,91.78)],10,'white',.28)
    d.plate('XF  锐缘',[(217.5,90.76),(325,62.8),(323,69),(246,90.8),(246,91.49),(317,114),(316,123),(217.5,91.55)],4.98,1.35,'pearl',.11)
    d.relief('XF  中层填片',[(259,91),(330,72),(343,80),(343,101),(322,108)],10.8,'navy',.4)
    d.plate('XF  夹层蓝晶',[(263,91),(329,74),(339,82),(338,99),(322,107)],5.4,1.0,'blue')
    d.plate('XE  三角白陶帽',[(280,91),(330,77),(339,84),(337,101),(323,104)],6.4,1.1,'white')
    d.stud(322,92,3.4,15,'ice','navy',24,'silver')
    for p in [[(298,72),(324,65),(321,70),(318,68)],[(303,117),(316,118),(316,121)],[(240,88),(244,88),(248,96)]]:
        d.plate('红色识别',p,6.34,.06,'red',0)
    d.stroke('白陶细刻',[(253,87),(259,85),(270,83)],5.02,.28,'ink')
    d.facet('XG  叉臂',[(339,82),(351,82),(358,77),(371,77),(377,84),(409,85),(420,80),(450,80),(456,89),(453,101),(442,104),(435,100),(430,109),(391,109),(387,102),(337,102)],12,[(342,86),(352,86),(360,81),(368,81),(375,88),(410,89),(422,84),(447,84),(452,90),(449,98),(442,100),(433,96),(429,105),(394,105),(390,98),(342,98)],3,'steel')
    d.relief('XG  滑块',[(351,82),(354,61),(361,61),(366,75),(373,77),(369,86)],16,'black')
    d.plate('XG  端折片',[(353,83),(357,62),(362,62),(363,73),(371,76),(370,82)],8,1,'metal')
    d.stroke('XG  横刻',[(365,92),(400,92),(410,95),(418,95)],9.04,.7,'metal')
    d.stud(430,93,5,19,'metal','black',24,'steel')
    d.stud(360,75,3.3,18,'black','metal')
    # Twin pierced hexagonal accents bridging the two ornaments
    for s in (-1,1):
        loop=[(375,142),(375,137),(379,131),(373,118),(374,115),(381,106),(399,106),(413,108),(425,118),(424,122),(414,136),(414,142),(406,142),(404,137),(414,119),(410,115),(397,115),(395,119),(390,119),(386,115),(382,120),(390,135),(388,142)]
        if s<0:loop=[(x,286-y) for x,y in loop]
        d.relief('XG2  双镂空节',loop,6.9,'steel',.3)
        d.stud(396,143-33*s,3.8,8,'metal','black')
        d.stud(379,143-21*s,2.5,7.1,'black','metal')
        d.stud(416,143-21*s,2.5,7.1,'black','metal')
        d.stroke('压边',[(382,143-7*s),(378,143-15*s)],3.61,.44,'metal')
    d.rail((337,143),(364,143),.7,'steel',9.1,8)
    d.rail((360,143),(547,143),4.9,'metal',n=20)
    for u in [365,414,456,508]:
        d.rail((u-3,143),(u+3,143),5.65,'black')
        d.rail((u+1,143),(u+2,143),5.86,'silver')
    d.relief('XE7  弧骨',sector(373,-6,188,209,-25,26,20),11,'deep',.24)
    d.plate('XE7  上沿',sector(373,-6,187,194,-24.3,26,20),5.35,1.54,'white',.18)
    d.relief('XE1  弧形主板',sector(373,-6,202,217,-25,26,24),16,'white',.26)
    d.plate('XE1  下沿',sector(373,-6,210,216,-24.6,25.75,22),8,.82,'pearl',.1)
    for t in [-23.1,-10.2,5.1,18.6]:
        d.plate('XE  角扣',sector(373,-6,190,207,t-2.3,t+2.5,4),6.86,2.62,'white',.18)
    for t in [-22.5,-6,16]:
        d.plate('XE  红线',sector(373,-6,206,215,t,t+.85,3),8.83,.08,'red',0)
    d.facet('XG14  折角饰板',[(455,166),(503,134),(516,133),(536,150),(511,170),(492,186),(481,193),(463,191)],15,[(460,167),(503,139),(514,138),(531,150),(509,166),(489,182),(479,189),(466,187)],4,'steel')
    d.stud(477,178,12,24,'steel','black',32,'metal')
    d.stroke('XG14  倒切线',[(482,165),(511,145),(519,152)],11.65,.86,'metal')
    d.facet('XG15  面板',[(524,140),(633,140),(651,137),(664,150),(653,167),(640,167),(634,162),(537,162),(525,154)],12,[(528,143),(633,143),(650,140),(660,151),(652,163),(641,163),(635,159),(538,159),(529,153)],4.3,'steel')
    d.plate('XG15  平直侧肋',[(529,143),(632,143),(630,146),(535,146)],10.28,.9,'metal')
    d.plate('XG15  微线',[(539,156),(624,156),(629,158),(537,158)],10.28,.45,'black')
    d.plate('XG15  端标',[(556,149),(576,149),(573,151),(553,151)],10.31,.18,'ice',.04)
    d.stud(646,151,5,20,'black','steel',24,'silver')
    d.facet('XG8  前连节',[(642,142),(648,136),(657,136),(659,124),(692,125),(716,137),(724,165),(711,174),(671,165),(657,161)],14,[(646,143),(651,138),(661,138),(662,128),(691,129),(712,139),(720,163),(710,170),(672,161),(660,158)],4)
    d.plate('XG8  菱形边',[(659,137),(699,148),(714,148),(717,161),(709,166),(664,156)],11,1.62,'black')
    # The small secondary handle is the part visible above the closed right fist.
    d.relief('XG6  悬臂',[(655,131),(657,92),(668,91),(677,107),(690,103),(720,96),(729,100),(734,114),(728,115),(716,108),(698,111),(691,123),(679,121),(674,134)],13,'steel')
    d.plate('XG7  小护面',[(659,95),(664,94),(666,115),(673,116),(672,125),(658,127)],6.5,1.2,'metal')
    d.stud(680,118,4,14,'black','metal',16)
    d.plate('XG10  扣件',[(695,104),(716,99),(724,102),(718,103),(698,108)],6.5,.62,'black')
    # Grip and lower housing
    d.rail((710,144),(866,144),5.12,'rubber',n=24)
    for n in range(10):
        u=725+n*3.0
        d.rail((u,144),(u+1.15,144),5.28,'steel',n=24)
    for u in (754,781,806,833):
        d.rail((u,144),(u+7,144),10.2,'black',n=12)
        d.rail((u+2,144),(u+5,144),10.8,'metal',n=12)
    for u in [760,813]:
        d.relief('XG  尾节',[(u,136),(u+16,136),(u+22,141),(u+19,153),(u+2,153),(u-4,148)],15,'steel')
        d.plate('XG  黑色舌片',[(u+5,142),(u+17,142),(u+15,145),(u+4,145)],7.6,.74,'black')
    d.facet('XG  折面下托',[(840,137),(878,128),(902,132),(913,147),(890,152),(853,162),(839,156)],15,[(843,140),(878,132),(899,135),(908,145),(888,149),(853,158),(842,154)],4)
    d.relief('XG  五边饰盖',[(881,135),(902,129),(922,136),(916,167),(887,169),(876,151)],24,'steel',.43)
    d.plate('XG  侧折线',[(880,150),(898,145),(912,155),(914,162),(890,165)],12,1.1,'metal')
    d.facet('XG  下轴',[(912,132),(997,132),(1016,138),(1054,134),(1061,131),(1112,131),(1139,140),(1142,152),(1101,152),(1095,157),(1062,157),(1056,153),(1011,153),(1006,158),(915,158)],12,[(915,135),(996,135),(1015,141),(1056,137),(1062,134),(1110,134),(1136,142),(1138,149),(1100,149),(1094,154),(1063,154),(1057,150),(1010,150),(1005,155),(918,155)],3.3)
    for j in (924,951,978,1064,1086):
        d.plate('XG  槽板',[(j,143),(j+17,143),(j+19,145),(j+17,151),(j-1,151)],9.22,.9,'black')
        d.stroke('XG  槽边',[(j,152),(j+18,152)],9.33,.35,'metal')
    d.relief('XG  尾端',[(1112,135),(1122,124),(1138,124),(1144,137),(1156,137),(1156,152),(1141,152),(1134,163),(1120,159),(1110,147)],22,'steel')
    d.stud(1126,143,6,22,'metal','black',20)
    d.rail((1153,144),(1180,144),5,'black',n=12)
    for i in range(4):d.rail((1152+i*7,144),(1156+i*7,144),7-i*.37,'steel',n=10)
def spang(d,cen,rad):
    u,v=cen;d.stud(u,v,rad,21,'metal','black',24,'steel')
def bm_exterior(d):
    d.rail((32,350),(154,350),4.6,'steel',7.6)
    d.rail((74,350),(112,350),6.3,'metal',7.)
    d.rail((112,350),(137,350),7.6,'steel',6.2)
    d.rail((137,350),(154,350),6.4,'black')
    d.rail((146,350),(155,350),7.8,'metal')
    d.rail((36,350),(44,350),4.8,'black')
    d.facet('V  上侧护板',[(147,351),(158,342),(179,342),(187,339),(209,339),(217,335),(263,334),(271,337),(283,338),(275,358),(219,364),(184,360),(166,357),(152,357)],15,[(151,351),(159,345),(178,345),(189,342),(211,342),(217,338),(262,337),(272,340),(279,340),(272,355),(220,361),(185,357),(167,354),(154,354)],3.5)
    d.relief('V  后部外壳',[(248,343),(274,336),(305,336),(318,332),(354,344),(363,351),(375,351),(384,344),(387,364),(372,373),(349,370),(342,365),(291,365),(275,377),(256,373),(252,359)],17,'steel',.45)
    d.plate('V  梯形边',[(278,341),(308,340),(316,336),(357,349),(357,353),(338,350),(315,343),(280,347)],8.5,2.9,'metal')
    d.relief('V  上凸台',[(204,337),(208,328),(204,317),(229,318),(249,329),(239,336),(240,341),(210,342)],15,'steel',.58)
    d.plate('V  反光层',[(209,320),(223,320),(232,323),(237,328),(212,327)],7.5,1.14,'black')
    d.plate('V  浅色标识',[(214,322),(222,322),(223,324),(215,324)],8.6,.16,'silver',.04)
    d.plate('V  侧轨',[(179,349),(212,345),(221,341),(255,341),(272,346),(270,352),(209,352)],11,2.18,'metal')
    d.plate('V  挡片',[(259,345),(278,342),(297,345),(289,352),(267,352)],12.9,1.43,'black')
    d.plate('V  下护板',[(162,358),(190,358),(219,361),(234,358),(259,364),(271,378),(251,388),(240,384),(243.4,379.7),(242.95,379.12),(218,382),(186,377),(200.24,366.57),(199.96,365.94),(183,365),(162,359.05)],7.2,3.83,'steel')
    d.plate('V  细线层',[(198,375),(218,366),(248,368),(254,372),(229,371),(217,377)],11.1,.55,'metal')
    d.stud(249,367,5.2,24);d.stud(299,351,4.6,24);d.stud(208,348,4.4,27)
    d.relief('W  蓝饰板框',[(257,362),(274,361),(303,376),(293,400),(260,389),(248,382)],18,'black')
    for i in range(5):
        d.plate('W  钴蓝扇形块',[(261-i*2.3,364+i*4.15),(281-i*1.27,369+i*4.9),(294-i*1.2,375+i*4.5),(290-i*1.32,379+i*4.5),(256-i*2.27,367+i*4)],9.03,3.55,'navy',.21)
    d.relief('V  梯形吊饰',[(244,390),(250,386),(276,397),(278,403),(274,407),(271,407),(270,401),(248,394),(243,398),(247,405),(272,412),(274,410),(278,412),(275,416),(270,416),(240,408),(238,401)],10,'metal')
    d.relief('V  护环',[(291,363),(316,359),(323,368),(319,375),(304,373),(297,377),(295,398),(308,421),(324,421),(325,416),(330,413),(332,423),(327,427),(306,427),(287,399),(287,377)],12,'black')
    d.relief('V  侧后薄饰',[(337,361),(351,367),(358,365),(361,371),(352,374),(348,377),(342,374),(340,371),(336,370)],15,'steel')
    d.rail((329,362),(329,425),3.94,'rubber')
    d.stroke('V  水贴',[(195,346),(207,344)],13.16,.42,'chalk')
    d.stroke('V  三角标',[(313,343),(319,342),(322,344)],11.4,.57,'red')
    d.stud(368,359,3.7,19)
def support_badges(d):
    for j in range(2):
        z=39*j
        d.relief('附属  外衬',[(7,z+1),(10,z-2),(27,z-2),(32,z+2),(30,z+9),(8,z+9)],20,'black')
        d.relief('附属  素色外甲',[(6,z+1),(8,z-5),(26,z-6),(32,z-4),(33,z),(31,z+2),(11,z+2)],23,'white',.58)
        for i in range(4):
            d.rail((7,z+6,(i-1.5)*5.25),(20,z+6,(i-1.5)*5.25),3,'steel',n=8)
            d.rail((6,z+6.55,(i-1.5)*5.25),(6,z+18,(i-1.5)*5.25),2.59,'metal',n=8)
            d.rail((6,z+18,(i-1.5)*5.25),(16,z+19,(i-1.5)*5.25),2.49,'steel',n=8)
        d.rail((29,z+6,0),(38,z+6,0),3.8,'steel')
        A.ball('替换手  球头',d.g,d.xyz(37,z+6),4.5,'black')
        d.rail((25,z+8,(-1)**j*9),(16,z+17,(-1)**j*11),3.4,'steel',n=8)
def build(R):
    if 'grip' not in R:
        R['grip']=A.group('握位 预览',R['arm.R'],(-110,-89,386))
    if 'elbow.R' in R:
        A.drive(R['elbow.R'],'rotation_euler',0,'(-90 if p>0 else -e)*pi/180',{'p':'prop','e':'er'})
        A.drive(R['elbow.L'],'rotation_euler',0,'-e*pi/180',{'e':'el'})
        A.drive(R['grip'].parent,'rotation_euler',2,'-11*pi/180 if p==1 else 0',{'p':'prop'})
    shell=A.section('06.1  长柄  /  HJ','HJ')
    # Slight outward rake clears the front of the hip and keeps the helmet readable.
    holder=R['HJ']=A.group('长柄展示件  ·  B',R['grip'],(0,0,0),(0,0 if 'elbow.R' in R else -11,-21.5))
    sketch=Draft(holder,.7365,737,144)
    hj(sketch)
    switch(shell,'p!=1',{'p':'prop'})
    fx=A.section('06.2  长柄透明件  /  XF','XF')
    hj_fx(sketch)
    switch(fx,'p!=1 or not e',{'p':'prop','e':'effect'})
    mb=A.section('06.3  短柄  /  BM','BM')
    mount=R['BM']=A.group('短柄展示件',R['grip'],(0,0,0),(0,0,90))
    bm_exterior(Draft(mount,1,329,400,False))
    switch(mb,'p!=2',{'p':'prop'})
    c=A.section('06.4  替换件  /  OPTION','OPT')
    opt=R['extra']=A.group('备用件检视  /  位于机体左侧',R['base'],(330,-85,192))
    for s in (-1,1):
        x=s*10
        A.cyl('透明蓝件',opt,(x,0,-140),(x,0,-126),2.04,'azure',.19,24,3.3)
        A.cyl('透光柱',opt,(x,0,-126),(x,0,144),3.28,'fx',.08,32,.64)
        A.cyl('蓝色尖端',opt,(x,0,144),(x,0,145.5),.64,'glow',.03,12,.1)
    A.box('W1 / W2 托',opt,(44,2,-111),(23,17,4),'steel',.41,cut=2.)
    for j in range(5):
        A.box('W1 / W2  备用蓝件',opt,(44-.52*j,2,-105.8+6.22*j),(22.4,15.85,6.1),'navy',.52,rot=(0,-4,-2.1*j),cut=2.15)
        A.box('W  分色',opt,(41-.52*j,-6,-105.8+6.22*j),(10,1.7,2),'blue',.31)
    support_badges(Draft(A.group('替换手  ×2',opt,(24,4,12),(14,0,-12)),1,0,0,False))
    switch(c,'not s',{'s':'spares'})
