"""3D light fragments, energy transfer, crossing ion streams and front lens bloom.
All projective operations are solved against the depth pass from the active camera.
"""
from fxmath import *
import remap
from timing import lunge
def passing(v):
    if v.i==11 and 34.45<v.s<41.875:
        import pursuitfx
        pursuitfx.passing(v)
@lru_cache(1)
def crossingfield():
    rng=np.random.default_rng(505896)
    n=3740
    return (rng.uniform(-2750,2750,size=(n,3)).astype('f'),rng.standard_normal((n,3),dtype='f'),rng.random((n,),dtype='f')**4.)
def orbitalgrains(v):
    if v.i<=10:return
    s=v.s
    departure=gate(s,30.53,31.19,34.,34.45)
    attack=gate(s,34.39,35.,39.57,41.31)
    second=0.
    curtain=gate(s,40.6,41.52,60.62,62.1)
    visible=.088+departure*.24+attack*.29+second*.35+curtain*.07
    if s<30.52 or s>72.1:return
    p,w,b=crossingfield()
    offset=1175*min(s,43.72)+1590*(min(s,40.75)-34.40)+min(1175.,126.)*max(0.,s-43.72)
    xyz=p.copy();xyz[:,1]=np.remainder(xyz[:,1]+offset,5500.)-2900
    if v.i==10:
        xyz[:,1]+=v.cam[1]-470
        xyz[:,0]*=.29;xyz[:,2]=xyz[:,2]*.25+446
    elif 40.93<s<65.95:
        # Tighter lenses only see a low density of drifting ice.
        xyz[:,2]+=336
    dir=f32(.069 if v.i==10 else -.018,1.,.014)
    step=7.+(departure+attack+second)*38.
    D=np.maximum(1,np.linalg.norm(xyz-v.cam,axis=1))
    power=(b+.04)*visible*(.26+np.clip(2100./D,.1,3.)**.8)
    power*=soft((D-80)/163.)*soft((5100-D)/1854.)
    if v.i!=10:power*=soft((xyz[:,1]+2900)/195)*soft((2600-xyz[:,1])/500)
    tint0=np.clip(f32(.532,.75,.996)+w*.118,.22,1.)
    sprinkle(v,xyz,xyz+step*dir+w*2.,tint0,power,1,True,.525)

@lru_cache(3)
def field(seed,n):
    gen=np.random.default_rng(seed)
    return gen.random((n,10),dtype='f'),gen.standard_normal((n,6),dtype='f')

def awake(v):
    if v.i!=3 and v.i!=6 and not (v.i==11 and (40.5<v.s<44.73 or 1497.<v.s*24<1517.)):return
    t,s=v.t,v.s
    switch=sm(15.95,16.064,t)
    impact=gauss(t,16.07,.074)+.12*gauss(t,16.189,.18)
    f=s*24.
    awaken=gauss(f,1038.4,1.42)+.153*gauss(f,1039.,3.51)+.198*gauss(f,1503.,2.05)
    awaken+=.11*gauss(f,992.,1.3)+.16*gauss(f,1009.,1.38)
    power=2.35*impact+1.45*awaken
    if switch<.001:return
    # Locate actual optical glass including the swing under the raised helmet.
    c=v.c;M=np.maximum(0,c[:,:,1]-1.81*c[:,:,0]-c[:,:,2]*.73-.12)
    hint=v.eye('face')
    h,w=M.shape
    x,y=coords(h,w)
    focus=np.exp(-(((x-hint[0])/(h*.147))**2+((y-hint[1])/(h*.29))**2))
    M*=focus
    cnt=M.sum()
    if cnt<=1.e-2:return
    centre=((M*x).sum()/cnt,(M*y).sum()/cnt)
    a=min(1.,cnt/(v.factor*v.factor*252.))
    color=(.125,1.,.503)
    v.point(centre,v.h*.205,(.037*switch+.23*power)*a,color,.035,.677)
    v.point(centre,v.h*.082,(.025*switch+.32*power)*a,color,.28,.83)
    if power>.01:
        v.star(centre,v.h*.012,power*a,color)
        v.point(centre,v.h*.278,.125*power*a,(.22,.85,1.),.56,.48)
        v.point(centre,v.h*.47,.074*power*a,(.79,1.,.95),.009,.62)
def radiant_wave(v):
    if v.i!=11 or not 40.50<v.s<64.62:return
    s=v.s
    # Each row is lifted with a real joint, then separates into low mass luminous fragments.
    regions=[('brow',1023/24.,3.9,10.,422,.38),('face',1036/24.,12.,2.7,539,.34),
       ('pauldronR',1048/24.,19.,13.,352,.41),('shoulderL',1050/24.,16.,11.,294,.44),
       ('chestR',1058/24.,19.,9.,279,.39),('chest',1061/24.,37.,13.,474,.41),
       ('chestL',1063/24.,17.,10.,269,.35),('abdomen',1072/24.,29.,7.,350,.43),
       ('waist',1083/24.,36.,12.,456,.41),('hipL',1087/24.,18.,11.,257,.31),
       ('thighL',1092/24.,16.,9.,257,.38),('patellaL',1100/24.,18.,14.,379,.43),
       ('shinL',1108/24.,17.,22.,370,.42),('cuffL',1115/24.,16.,12.,285,.42),
       ('instepL',1121/24.,19.,8.,248,.34),('tipL',1126/24.,17.,6.,219,.31),
       ('wingRootR',1135/24.,35.,45.,913,.56),('wingRootL',1137/24.,35.,45.,897,.63),
       ('wingOuterR',1145/24.,36.,64.,1276,.85),('wingOuterL',1147/24.,36.,64.,1487,.82),
       ('plateR',1540/24.,19.,10.,154,.19)]
    X=[];U=[];W=[];C=[]
    for ind,(name,mid,wx,wz,n,life) in enumerate(regions):
        if s<mid-.46 or s>mid+2.08 or name not in v.axes:continue
        a,b=field(550+ind,n)
        p=v.axes[name]
        if name.startswith('knee'):p=p+f32(0,-29,0)
        if name=='core':p=p+f32(0,-7,0)
        if name=='brow':p=p+f32(0,-11,9)
        age=s-mid+.39-a[:,0]*.84
        lifetime=life*(.39+a[:,1]*1.26)
        ton=soft(age*19.)*soft((lifetime-age)/(lifetime*.82))
        b0=b[:,0]
        if name=='core':b0=np.sign(b0)*(.59+.23*np.abs(b0))
        start=p+np.stack((wx*b0,-5-6*a[:,5],wz*b[:,1]),axis=1)
        u=f32(wx*.45+7,14+wz*.6,wz+9)
        kernel=1.+a[:,6]**2*2.68
        velocity=np.stack((b0*1.63+a[:,7]*.44,-.93-.25*b[:,4],b[:,1]*.83+.09+b[:,5]*.3),axis=1)*u
        velocity*=kernel[:,None]
        def fly(age):
            m=age[:,None]
            return start+velocity*(1.-np.exp(-1.7*m))*.79+np.sin(b[:,2:5]*4+m*8.1)*m*3.1
        xyz=fly(age);prev=fly(age-.009)
        weights=ton*(1.1+8.2*a[:,3]**5)*(.74+.26*np.sin(a[:,9]*10+age*25.))
        colors=f32(.047,.237,1.)+a[:,4:5]**3*f32(.58,.77,.0)
        X.append(xyz);U.append(prev);W.append(weights);C.append(colors)
        flash=gauss(s,mid,.081)+.22*gauss(s,mid,.21)
        box=v.proj(p)
        if box[2]>26 and flash>.004:
            v.point(box,v.f*(wx+10.)/box[2],.32*flash,(.06,.49,1),.74,.72)
            v.point(box,v.f*(wx+12.)/box[2]*1.42,.18*flash,(.1,.56,1.),.029,.58)
    if X:
        sprinkle(v,np.concatenate(X),np.concatenate(U),np.concatenate(C),np.concatenate(W),1,True,.62)
    peak=max(gauss(s*24.,m,w) for m,w in ((992,1.8),(1009,2.1),(1021,2.7),(1038,2.2),(1048,2.6),
         (1060,2.1),(1072,2.2),(1085,2.0),(1100,2.2),(1115,2.3),(1125,1.8),(1147,3.8)))
    warm=.15*gate(s,41.2,42.54,48.4,49.52)+peak*.89
    src=np.maximum(0.,v.c[:,:,2]-v.c[:,:,0]*1.8-.57)
    tex=gblur(np.minimum(src,5.),1.7*v.factor)
    tint(v.c,tex*warm,(.064,.329,.77))

def ignition(v):
    if v.i!=10:return
    t=v.t
    a=sm(37.36,37.98,t)
    shock=(gauss(t,41.594,.062)+.34*gauss(t,41.67,.24))*(1. if 766.5<v.s*24<768.5 else .028)
    if a<.001:return
    for pos,di,p in v.m.get('jets',[]):
        if p<.003:continue
        P=f32(*pos);D=f32(*di);c=v.proj(P+D*17)
        if c[2]<0:continue
        # Avoid drawing lights through any near-side airframe part.
        ok=v.visible(c,96.)
        if not ok:continue
        w=v.f*8.5/c[2]
        v.point(c,4.3*w,.195*p*(.68+shock),(.076,.47,1.),1.1,.64)
        v.point(c,15.2*w,.073*p*(.35+shock),(.18,.71,1.),.045,.6)
        v.point(c,2.3*w,.72*shock,(.114,.654,1.),1.,.54)
    if shock>.0001:
        tint(v.c,gblur(np.clip(v.c[:,:,2]-.58,0.,4.),v.h*.052)*shock,(.12,.453,.85))
        v.c*=1.+shock*.19
