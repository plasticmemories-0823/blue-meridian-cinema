"""3D light fragments, energy transfer, crossing ion streams and front lens bloom.
All projective operations are solved against the depth pass from the active camera.
"""
from fxmath import *
import remap
from timing import lunge
@lru_cache(1)
def streams():
    wave=[(remap.real(t),side,height,slope,powr) for t,side,height,slope,powr in SALVO]+remap.ECHO
    out=[]
    for j,(sec,side,height,slope,powr) in enumerate(wave):
        t=remap.clock(sec)
        x,y,z,*_=lunge(t)
        # Incoming streams cross the space just vacated by the suit. Not locked to the frame.
        bias=226+55*math.cos(j*3.17)
        X=x+bias*side
        Z=z+338+height*296
        centre=f32(X,y,Z)
        d=un(f32(-.40*side+slope*.39,1.,-.255*height+.61*slope))
        speed=(4950+1150*math.sin(j*1.673))*(1. if j<15 else .76)
        width=7.1+3.3*sin(j*4.62)**2
        length=665+540*powr
        out.append((sec,centre,d,speed,width,powr,length,j))
    return out
def passing(v):
    s=v.s
    if v.i!=11 or not 34.45<s<60.85:return
    if s<42. or 1213<=s*24<1477:
        import pursuitfx
        return pursuitfx.passing(v)
    for sec,base,d,speed,width,power,length,j in streams():
        dt=s-sec
        if not -.54<dt<.81:continue
        z0=v.rot[:,2]
        start=base+(speed*dt-length)*d;tip=base+speed*dt*d
        nearest=(v.cam-tip)@z0
        if nearest<=18:continue
        # Clip in depth so perspective remains finite even as the origin passes the lens.
        if (v.cam-start)@z0<18:start=tip-d*((nearest-18)/max(.001,-float(d@z0)))
        light=gate(dt,-.42,-.18,.22,.76)*power
        if light<.002:continue
        bends=7
        u=np.linspace(0.,1.,bends+1,dtype='f')[:,None]
        sweep=start+(tip-start)*u
        P=v.proj(sweep)
        if P[:,0].max()<-v.w*.17 or P[:,0].min()>v.w*1.17:continue
        if P[:,1].max()<-v.h*.33 or P[:,1].min()>v.h*1.33:continue
        hull=(1.,.04,.147) if j%4 else (1.,.033,.375)
        kernel=(1.,.274,.176) if j%3 else (1.,.243,.478)
        for i in range(bends):
            a,b=P[i:i+2]
            if a[2]<=0 or b[2]<=0:continue
            if max(a[0],b[0])<-86 or min(a[0],b[0])>v.w+86 or max(a[1],b[1])<-86 or min(a[1],b[1])>v.h+86:continue
            widthp=min(v.h*.048,max(.88,v.f*width*1.8/(a[2]+b[2])))
            force=(.32+.63*i/(bends-1))**.74
            lines=[a,b]
            v.stroke(lines,widthp*3.75,.72*light*force,hull,True,True)
            v.stroke(lines,widthp*1.54,5.8*light*force,hull,True,True)
            v.stroke(lines,widthp*.55,15.*light*force,kernel,True,False)
        q=P[-1];ok=v.visible(q,9.)
        if ok:
            radius=np.clip(v.f*width/q[2],.8,v.h*.033)
            v.point(q,radius,16.*light,kernel)
            v.point(q,radius*4,.81*light,hull,1,.61)
        # Red reflection in the anamorphic element during near miss.
        if abs(dt)<.181:
            edge=v.proj(base)
            edge[0]=min(v.w+v.w*.23,max(-v.w*.23,edge[0]))
            v.point(edge,v.h*.267,.059*light*gauss(dt,0,.072),hull,1.18,.53)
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
    second=gate(s,48.,50.72,60.22,62.53)
    curtain=gate(s,40.6,41.52,48.26,50.1)
    visible=.088+departure*.24+attack*.29+second*.35+curtain*.07
    if s<30.52 or s>72.1:return
    p,w,b=crossingfield()
    offset=1175*s+1590*(min(s,40.75)-34.40)+1320*max(0.,min(s,60.8)-50.)
    xyz=p.copy();xyz[:,1]=np.remainder(xyz[:,1]+offset,5500.)-2900
    if v.i==10:
        xyz[:,1]+=v.cam[1]-470
        xyz[:,0]*=.29;xyz[:,2]=xyz[:,2]*.25+446
    elif 40.93<s<49.65:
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
    if v.i!=3 and v.i!=6 and not (v.i==11 and 40.5<v.s<44.73):return
    t,s=v.t,v.s
    switch=sm(15.95,16.064,t)
    impact=gauss(t,16.07,.074)+.12*gauss(t,16.189,.18)
    awaken=gauss(s,43.591,.073)+.153*gauss(s,43.657,.183)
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
    if v.i!=11 or not 41.36<v.s<53.2:return
    s=v.s
    # Each row is lifted with a real joint, then separates into low mass luminous fragments.
    regions=[('brow',42.585,3.9,10.,566,.61),('face',43.42,12.,2.7,790,.47),
       ('shoulderR',44.51,21.,16.,550,.77),('shoulderL',44.56,21.,16.,550,.77),
       ('core',45.022,43.,14.,1930,.84),('belt',46.228,36.,11.,1210,.78),
       ('kneeR',47.46,14.,17.,733,.9),('kneeL',47.67,14.,17.,733,.88),
       ('wingR',48.87,37.,59.,1136,.94),('wingL',48.88,37.,59.,1136,1.01)]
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
        if box[2]>0 and flash>.004:
            v.point(box,v.f*(wx+10.)/box[2],.32*flash,(.06,.49,1),.74,.72)
            v.point(box,v.f*(wx+12.)/box[2]*1.42,.18*flash,(.1,.56,1.),.029,.58)
    if X:
        sprinkle(v,np.concatenate(X),np.concatenate(U),np.concatenate(C),np.concatenate(W),1,True,.62)
    peak=max(gauss(s,m,d) for m,d in ((42.58,.12),(43.54,.17),(44.91,.26),(46.2,.22),(47.52,.244),(48.95,.43)))
    warm=.26*gate(s,42.02,42.52,49.85,51.85)+peak*1.3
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
