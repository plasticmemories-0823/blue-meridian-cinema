"""Synthesize the two original radiance lookups for the Blue Meridian sky.

Run with regular python and numpy/opencv, outside Blender. No source images.
Both lookup domains are periodic azimuths. Alpha is an independent data
channel rather than associated opacity. Stored PNG values represent linear
radiances with a cubic encoding, apart from the two independent alpha fields.
"""
from pathlib import Path
from math import sin, cos, sqrt, pi
import os
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
HERE=Path(__file__).resolve().parent
TAU=2*pi
RADIUS=29.0
V0=.68
GAL_SCALE=.18
LIMB_SCALE=48.
def sat(p): return np.maximum(0,np.minimum(1,p))
def bell(x): return np.exp(-x*x)
def smooth(a,b,x):
    q=sat((x-a)/(b-a));return q*q*(3.-2.*q)
def lerp(a,b,t):return a+(b-a)*t
def line(c): return np.asarray(c,dtype=np.float32)
def noise(l,y,seed,n,stretch=1.):
    # tileable in longitude, locally isotropic when stretch=1
    n=max(4,round(n)); r=np.random.default_rng(seed)
    table=r.standard_normal((min(552,max(20,int(.45*n*stretch))),n),dtype=np.float32)
    return cv.remap(table,(l+pi)*np.float32(n/TAU),y*np.float32(stretch*n/TAU)+np.float32(seed*.0371),cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
def fb(x,y,seed,n=5,first=21.,h=.55,stretch=1.):
    z=0
    for k in range(n):
        z=z+h**k*noise(x,y,seed+k,first*2.043**k,stretch)
    return z*(1.18*sqrt((1-h*h)/(1.-h**(2*n))))
def encode(dst,rgb,alpha,scale,seed):
    h,w=rgb.shape[:2]
    rand=np.random.default_rng(seed)
    bgr=sat(np.cbrt(np.maximum(rgb,0.)/np.float32(scale)))
    dst[:,:,:3]=np.clip(bgr[:,:,::-1]*255.0+rand.random((h,w,3),dtype=np.float32)*.64+.18,0,255).astype(np.uint8)
    dst[:,:,3]=np.clip(alpha*255.+.5,0,255).astype(np.uint8)
def save(name,im):
    fn=HERE/(name+'.png');tmp=HERE/(name+'.tmp.png')
    assert cv.imwrite(str(tmp),im,[cv.IMWRITE_PNG_COMPRESSION,4])
    os.replace(tmp,fn)
    print(fn.name,im.shape,fn.stat().st_size,flush=True)
def galactic(x,z):
    # latitude in native galactic frame. Wide, cool opposing spiral arms
    # break around a warped veil of soot. Colour comes from scattering,
    # intervening translucent veils, and a handful of warmer emission wells.
    b=z+.036*np.sin(5*x+.8)+.02*np.sin(9*x+.7)+.018*np.sin(3*x-1.4)
    g0=fb(x,b,34,n=5,first=7,h=.48,stretch=1.35)
    g1=fb(x,b,73,n=5,first=7,h=.48,stretch=1.3)
    g2=fb(x,b,95,n=5,first=23,h=.6,stretch=2.)
    px=x+.046*g1+.006*g2; pz=b+.023*g0+.0035*g2
    tail=fb(px,pz,162,6,18,.57,1.8)
    vale=fb(px,pz,191,5,37,.65,1.35)
    silk=fb(px-.035*tail,pz+.014*vale,1653,6,73,.615,1.7)
    silt=fb(px+.022*tail,pz+.019*silk,555,5,62,.625,1.8)
    stuff=fb(px+.012*vale,pz+.004*silt,846,5,192,.67,1.4)
    grit=fb(px,pz,1664,3,691,.71,1.)
    scatter=fb(px,pz,232,5,7,.56,.65)
    # Eccentric, torn dark lanes embedded into both spiral arms, larger than
    # an individual cloud. Directional thinning off the equator.
    bulge=.56+.95*np.exp(2.5*(np.cos(x-.67)-1.))+.27*np.exp(4.*(np.cos(x+1.03)-1.))
    clouds=.7*tail+.33*vale+.18*silk+.09*stuff+.075*grit
    depth=(.69*scatter+.38*tail+.24*silt+.11*grit)
    arm1=bell((pz+.063+.014*tail-.006*silk)/(.082+.014*np.sin(x*9.)))
    arm2=bell((pz-.101-.015*silt+.005*vale)/(.043+.006*np.cos(x*7.)))
    plane=bell((pz+.022*tail)/.158)
    veil0=bell((pz+.010*vale-.026*np.sin(x*6.)+.007*silt)/(.026+.007*np.cos(5*x)))
    veil1=bell((pz+.078+.011*tail+.006*silk-.004*stuff)/.019)
    diffuse=bell((pz-.05*clouds)/.274)
    density=sat(.55+.36*clouds+.09*silk+.05*grit)
    obsc=sat(.555+.33*vale+.21*silt+.08*stuff+.05*grit-.155*tail)
    extinction=sat(.16+.6*veil0+.69*veil1+.49*obsc+.065*silk)*smooth(.0,.72,plane+.29*diffuse)
    dark=sat(.022+1.-extinction)
    old=.026+sat(.29+.21*clouds+.105*depth+.08*silk)
    arm=(arm1+.72*arm2+.46*plane)*(.09+density**1.96)*(.39+.87*dark)
    light=sat(.40+depth*.18+.116*vale+.029*grit)
    # hue separation muted for the exposed white hull
    cold=sat(.5+.14*tail-.18*depth+.16*silk+.07*grit)
    red=sat(.55-.295*scatter+.3*vale-.09*grit+.07*tail-.22*cold)**3.7
    band=arm*bulge
    faint=sat(.33+.15*vale+.19*tail+.06*silk+.035*grit)
    r=(.5+.5*np.sin(x*3.0-1.7))
    fog=(.13+.64*light+.71*old)*(.39+1.02*dark)*(.12+.82*diffuse)
    bulk=band*.0082
    plum=(.35*plane+arm)*red
    field=(.00095+.00080*faint+.0014*faint*light)
    base=field[...,None]*line((.68,1.33,2.5))
    base+=fog[...,None]*line((.0028,.0055,.0102))
    base+=((.50+.70*cold)*bulk)[...,None]*line((.58,1.27,2.07))
    base+=((.23+.74*r)*bulk*(1.-cold))[...,None]*line((1.86,1.24,.86))
    base+=((.36+red)*plum)[...,None]*line((.0171,.0051,.0057))
    base+=(faint*dark*diffuse)[...,None]*line((.00084,.0017,.0018))
    # Thin neutral filaments on opaque dust edges.
    strand=bell((obsc-.60)/.075)*sat(.45+.31*silk+.22*grit)*density*diffuse
    base+=strand[...,None]*line((.0015,.0020,.0026))
    # high latitude cap protects the polar seam under arbitrary camera turns
    fade=smooth(1.535,1.04,abs(z))
    base=base*fade[...,None]+(1-fade)[...,None]*line((.0013,.0023,.0048))
    stars=sat(.124+.10*faint+.17*diffuse+.62*arm*dark+.17*bell(pz/.12)*bulge*(.8+.2*silk))
    stars=stars*fade+.16*(1.-fade)
    return base,stars
def bake_milky(w=3072):
    h=w//2;result=np.empty((h,w,4),np.uint8)
    l=(np.arange(w,dtype=np.float32)+.5)*np.float32(TAU/w)-np.float32(pi)
    for j in range(0,h,128):
        z=(.5-(np.arange(j,min(h,j+128),dtype=np.float32)+.5)[:,None]/h)*np.float32(pi)
        xx,zz=np.broadcast_arrays(l,z)
        col,stars=galactic(xx,zz)
        encode(result[j:j+len(z)],col,stars,GAL_SCALE,j+471)
    save("interstellar",result)


def continent(x,y):
    # Geodesic tangent coordinates. A dark crescent of ocean between
    # continental shelves and two broken archipelagos.
    s=fb(x,y,408,5,19,.63)
    g=fb(x+.025*s,y-.0177*s,851,4,75,.69,1.)
    h=fb(x-.026*s+.008*g,y+.012*g,195,6,34,.61,1.26)
    bay1=.62*bell((x-.29-.15*np.sin(6.3*y))/.16)*bell((y-.58)/.49)
    bay2=.98*bell((x-.02+.21*np.sin(4.4*y))/.135)*bell((y-.72)/.54)
    belt=1.33*bell((x-.095-.10*np.sin(y*6.42+.75)+.057*s)/.067)*bell((y-.428)/.325)
    coast=.84*bell((x-.43-.123*np.sin(y*6.87-1.21)+.043*s)/.114)*bell((y-.78)/.412)
    islands=1.06*bell((y-.398-.055*s+.18*np.sin(x*8.2+.14))/.072)*bell((x-.608)/.47)
    return .44*s+.52*h+.239*g+.33*belt+.87*coast+.54*islands-.625*bay2-.74*bay1-.24
def settlement_grid(w=2824):
    # Lights of coastal population centres in a dark network of rivers,
    # distributaries, harbours, local highways and dim highways across land.
    f=w/2.4
    rng=np.random.default_rng(4089)
    im=np.zeros((w,w),dtype=np.float32)
    p=rng.uniform(10,w-10,(600,600)).astype(np.float32)
    q=rng.uniform(10,w-10,(600,600)).astype(np.float32)
    ll=p/f-1.2;vv=q/f-.14
    height=continent(ll,vv)
    shore=bell((height-.14)/.29)
    farms=fb(ll,vv,4741,3,27,.62)
    groups=.08+.95*smooth(-.17,1.26,farms)
    keep=(rng.random(p.shape)<(.156*shore+.013*sat(1.3*height))*groups)&(height>-.012)
    x=p[keep];y=q[keep];n=len(x)
    gain=np.clip(np.power(rng.random(n),4.8)*.264,.013,.22)
    for a,b,g in zip(x,y,gain):
        # Peripheral villages, knots of city streets, breakwater lights.
        im[int(b),int(a)]+=g*2.03
        if g>.023:
            radial=rng.exponential(1.15+g*9.5,size=5+int(g*98))
            phi=rng.uniform(0,TAU,size=len(radial))
            px=np.int32(a+np.sin(phi)*radial)%w
            py=np.clip(np.int32(b+np.cos(phi)*radial*.84),0,w-1)
            np.add.at(im,(py,px),rng.uniform(.004,g*.42,size=len(px)))
        if g>.088:
            for j in range(rng.integers(2,6)):
                phi=rng.uniform(0,TAU)
                a0=a;b0=b
                for k in range(rng.integers(3,12)):
                    phi+=rng.normal()*.25
                    a1=a0+rng.uniform(1.0,3.1)*cos(phi);b1=b0+rng.uniform(1,2.51)*sin(phi)
                    cv.line(im,(round(a0),round(b0)),(round(a1),round(b1)),g*.196,1)
                    if 0<=a1<w and 0<=b1<w:
                        im[int(b1),int(a1)]+=rng.uniform(.018,g*.78)
                    a0,b0=a1,b1
            im[int(b),int(a)]+=g*3.45
        if g>.096:
            dist=(x-a)**2+(y-b)**2
            ns=np.flatnonzero((gain>.061)&(dist>254)&(dist<75*75))
            if len(ns)>0:
                for j in ns[np.argsort(dist[ns])[:rng.integers(1,4)]]:
                    knots=np.linspace((a,b),(x[j],y[j]),13)
                    ripple=np.cumsum(rng.normal(0.,1.6,(len(knots),2)),axis=0)
                    ripple-=np.linspace(ripple[0],ripple[-1],len(knots))
                    knots=np.int32(np.round(knots+ripple))
                    cv.polylines(im,[knots],False,rng.uniform(.014,.042),1)
                    for pt in knots[2:11:2]:
                        im[pt[1],pt[0]]+=rng.uniform(.012,.07)
    # Soft light-pollution halos below thin clouds.
    core=np.array(im,copy=True)
    cv.GaussianBlur(core,(0,0),.59,dst=im)
    im*=.77
    im+=core*.68
    im+=cv.GaussianBlur(core,(0,0),1.72)*1.6
    im+=cv.GaussianBlur(core,(0,0),5.4)*1.64
    return im
def marine_weather(u,v):
    a=fb(u,v,39,5,15,.56,1.75)
    b=fb(u,v,121,5,19,.56,1.)
    x=u+.052*a-.025*b
    y=v+.038*b+.0024*fb(u,v,3931,4,128,.6,1.5)
    # Rotating cloud systems in the night-side subtropical storm belt.
    wake=0.;eyes=0.
    stray=fb(u,v,8106,5,201,.61,.98)
    for lon,lat,r,strength in ((.242,.455,.081,2.58),(-.212,.305,.051,-3.5),(.942,.61,.181,2.49),(-.807,.625,.097,3.85),(1.88,.257,.135,1.55),(-2.31,.51,.15,-2.32)):
        dx=u-lon;dy=(v-lat)*1.18;diam=(dx*dx+dy*dy)/(r*r)
        arm=np.exp(-diam*.63)
        spin=arm*(strength+.053*stray)
        ss=np.sin(spin);cc=np.cos(spin)
        x+=arm*(lon+dx*cc+dy*ss-x)
        y+=arm*(lat-dx*ss+dy*cc-y)
        wake+=arm*.55;eyes+=np.exp(-diam*177.)
    streak=fb(x,y,234,6,31,.62,2.55)
    low=fb(x+.032*streak,y+.02*streak,692,4,72,.65,1.5)
    cotton=fb(x+.007*low,y-.0031*low,995,5,148,.64,1.)
    frost=fb(x,y,732,4,485,.61,1.)
    high=fb(u-.019*a,v+.008*b,107,5,55,.55,3.51)
    f=streak*.73+b*.15+low*.29+cotton*.233+frost*.139+.17*stray
    norm=sat(smooth(-.145,1.62,f)*(.82+.18*sat(.4+frost*.35+cotton*.23))+.11*smooth(-.20,1.0,high))
    return sat(norm+.29*wake-1.05*eyes),frost,cotton
def planet(theta,v,rad,grid):
    d=(1.-v/V0)*abs(1.-v/V0)*rad # inward sky angle from solid horizon
    q=rad-np.maximum(0,d)
    surface=np.maximum(0,.5*pi-rad+q-np.arcsin(sat(np.sin(q)/sin(rad))))
    u=theta
    # Equal radial-distance coordinates on the visible Earth. This avoids
    # stretching urban cores into radial streaks close to the nadir.
    scale=np.float32(.5*pi-rad)
    ex=np.sin(theta)*(scale-surface)
    ey=scale-np.cos(theta)*(scale-surface)
    shore=continent(ex,ey)
    cloud,frost,cotton=marine_weather(ex,ey)
    land=smooth(-.021,.048,shore)
    scatter=sat(.31+.10*shore+.12*frost)
    bay=bell((shore+.07)/.144)
    # Moonlit atmosphere slopes into occluded outer space.
    film=np.exp(-np.maximum(d,0)/.049)
    cold=1.-.50*sat(d/.265)
    old=0.66+.34*np.cos(u-.2)
    light=(.64+.62*film)*(.67+.57*old)
    ground=(light*sat(.814+.054*shore))[...,None]*line((.00182,.00391,.00863))
    ground+=((.26*scatter+.14*bay)*land*light)[...,None]*line((.010,.009,.007))
    ground+=((1.-land)*bay*light)[...,None]*line((.00015,.00044,.00069))
    ground+=(.42*film+.36*old)[...,None]*line((.0023,.0058,.012))
    warm=(1.+(u/.184)**2)**(-1.21)
    reflected=warm*np.exp(-np.maximum(d,0)/.035)
    coast=cv.remap(grid,np.float32((ex+1.2)*(grid.shape[1]/2.4)),np.float32((ey+.14)*(grid.shape[1]/2.4)),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    street=coast*(.07+.93*smooth(-.12,.15,shore))*(1.05-.64*film)
    street*=.94-.64*cloud
    ground+=street[...,None]*(line((1.44,.812,.311))+(sat(.42+.24*frost-.17*cotton))[...,None]*line((.06,.32,.49)))
    ground*=1.-cloud[...,None]*.58
    slope=np.roll(cloud,-1,axis=1)-np.roll(cloud,1,axis=1)
    relief=1.-.31*np.tanh(3.35*slope)*np.tanh(12*theta)
    cloudl=sat(.86+.085*frost+.048*cotton)*relief
    ground+=(cloud*cloudl*cold*light)[...,None]*line((.0165,.0255,.0435))
    ground+=(cloud*reflected*relief*(.93+.17*cotton))[...,None]*line((.285,.134,.036))
    # Deep cap merges azimuths in the remote polar singularity.
    pole=smooth(.024,.33,q)
    ground=ground*pole[...,None]+line((.0016,.00325,.0063))*(1.-pole)[...,None]
    opacity=smooth(-.00023,.000065,d)
    value=ground*opacity[...,None]
    orient=.64+.36*np.cos(theta-.26)
    cool=bell((d-.001)/(.0055+.009*sat(.5+d*130)))
    blue=np.exp(-np.maximum(0,-d-.0005)/.00395 - np.maximum(0,d-.0005)/.0145)
    high=bell((d+.0074)/.0032)
    strato=bell((d+.00235)/.00105)
    umbra=(.12+.49*orient+.74*warm)
    # Downward extinction makes the blue limb much brighter at the rim.
    value+=((.24+.79*orient)*blue)[...,None]*line((.021,.131,.366))
    value+=(high*umbra)[...,None]*line((.003,.018,.051))
    value+=(cool*umbra)[...,None]*line((.023,.044,.102))
    value+=(strato*umbra*(.75+.25*np.sin(5*theta)))[...,None]*line((.014,.069,.096))
    # Occluded sunrise. The maximum follows the curvature as a long tapered
    # caustic. The visible sky never contains a solar disk.
    red=(1.+(theta/.29)**2)**-1.7
    gold=(1.+(theta/.13)**2)**-1.63
    yellow=(1.+(theta/.053)**2)**-1.50
    beam=(1.+(theta/.027)**2)**-1.57
    white=bell((d+.00036)/.00138)
    value+=(bell((d-.0008)/.0007)*(.46+red))[...,None]*line((.101,.081,.067))
    value+=(bell((d+.0016)/.00268)*red)[...,None]*line((.20,.041,.014))
    value+=(bell((d-.00175)/.00127)*red)[...,None]*line((1.11,.218,.026))
    value+=(bell((d+.0025)/.0071)*gold)[...,None]*line((.66,.29,.049))
    value+=(yellow*bell((d+.00082)/.00485))[...,None]*line((3.46,1.72,.41))
    value+=(red*white)[...,None]*line((.78,.58,.37))
    value+=(gold*white)[...,None]*line((1.38,.9,.47))
    value+=(yellow*white)[...,None]*line((5.44,3.01,1.54))
    value+=(beam*white)[...,None]*line((31.,19.,7.21))
    # A glancing cyan airglow layer separated from the dense atmosphere.
    value+=(bell((d+.00646)/.00052)*(.08+.92*orient))[...,None]*line((.0018,.0145,.021))
    # Far, blue outer halo and warm forward scattering.
    edge=1./(1.+(theta/.095)**2+(d/.021)**2)**2.5
    dim=1./(1.+(theta/.29)**2+(d/.02)**2)**1.2
    value+=edge[...,None]*line((.43,.174,.042))
    value+=dim[...,None]*line((.107,.062,.043))
    value+=(gold*np.exp(-np.maximum(0,-d)/.015-np.maximum(0,d)/.006))[...,None]*line((.32,.168,.095))
    # Fade below quantization at lookup's outer edge. A two-row gutter
    # keeps star transmittance from bleeding into the planet at wrap.
    value*=smooth(-.104,-.06,d)[...,None]
    trans=(1.-opacity)*(1.-sat(blue*1.1+edge*.82))
    return value,trans
def bake_limb(w=6144,h=1024,r=RADIUS):
    result=np.empty((h,w,4),np.uint8)
    grid=settlement_grid()
    theta=(np.arange(w,dtype=np.float32)+.5)*np.float32(TAU/w)-np.float32(pi)
    for j in range(0,h,58):
        v=1.-(np.arange(j,min(h,j+58),dtype=np.float32)+.5)[:,None]/np.float32(h)
        xx,vv=np.broadcast_arrays(theta,v)
        col,trans=planet(xx,vv,np.float32(np.deg2rad(r)),grid)
        encode(result[j:j+len(v)],col,trans,LIMB_SCALE,j+328)
    result[0:3,:]=[0,0,0,255]
    save("eclipse",result)
if __name__=='__main__':
    import sys
    if not sys.argv[1:] or 'galaxy' in sys.argv:bake_milky()
    if not sys.argv[1:] or 'earth' in sys.argv:bake_limb()
