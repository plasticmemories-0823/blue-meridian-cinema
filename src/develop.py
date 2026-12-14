"""Scene-referred lens composite, print transform and final photographic finish."""
import sys,os,pathlib,math,time,json,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lab import *
from fxmath import *
import aether,air,nova
cv2.setNumThreads(int(os.getenv('D_THREADS',3)))
def bloom(v):
    image=v.c
    # Separate cyan frame radiance from the neutral body. Do not bleach the ceramic.
    c=down(image,2)
    mx=np.maximum(c[:,:,1],c[:,:,2])
    mask=soft((c[:,:,2]-1.2*c[:,:,0]-.044)*3.5)
    blue=c*(mask*soft((mx-.08)*1.32))[...,None]
    l=grey(c,(.226,.67,.104))
    all_=c*soft((l-.57)*.98)[...,None]
    R=all_*.71+blue*.87
    r0=np.minimum(R,9.7)
    ksize=v.factor*.5
    # Small near-kernel diffusion, lens-air reflections and deep glass scatter.
    p1=gblur(r0,max(.53,2.17*ksize))
    p2=gblur(r0,max(.85,6.27*ksize))
    p3=gblur(r0,max(1.,19.*ksize))
    p4=gblur(r0,max(1.2,61.*ksize))
    p5=gblur(r0,max(1.68,174.*ksize))
    base=(p1*.062+p2*.097+p3*.127+p4*.114+p5*.051)
    softBlue=max(0.,gate(v.s,41.93,42.57,50.57,53.1))
    base*=f32(1.03,1.02+softBlue*.24,1.135+softBlue*.24)
    # Anamorphic flare from exposed fixtures, never a full-screen overlay.
    streak=down(np.minimum(R*soft((l-1.85)*.45)[...,None],19.),2)
    streak=cv2.GaussianBlur(streak,(0,0),max(1.35,20*v.factor),sigmaY=max(.58,v.factor*.76))
    long_=cv2.resize(streak,(max(1,streak.shape[1]//7),streak.shape[0]),interpolation=cv2.INTER_AREA)
    long_=cv2.GaussianBlur(long_,(0,0),max(.82,6.4*v.factor),sigmaY=.55)
    base+=up(streak,c)*f32(.036,.062,.115)+up(long_,c)*f32(.077,.108,.157)
    v.c+=up(base,image)*(.62 if v.i==0 else 1.)
def grade(v):
    c=v.c
    f=v.factor
    h,w=c.shape[:2]
    t,s=v.t,v.s
    # Gate gain is authored for each cut; a single exposure breath follows the outside dolly.
    stops=[-.385,-.095,-.27,-.38,-.39,-.385,-.58,-.52,-.65,-.48,-.48,-.29]
    exp0=stops[v.i]
    if v.i==10:exp0+=.52*sm(42.48,44.5,t)-.20*gauss(t,41.61,.196)
    if v.i==11:
        exp0+=.27*gate(s,34.1,34.6,39.65,41.83)+.095*gate(s,49.7,50.4,58.51,59.83)
        exp0-=.157*gauss(t,62.51,.87)+.14*sm(62.5,64.7,s)
    x,y=coords(h,w)
    r2=((x/w-.50)*1.86)**2+((y/h-.48)*1.59)**2
    gain=1-.121*r2-.058*r2*r2
    c*=gain[...,None]
    # Keep the night-side shadows open. A very restrained green-cyan toe and a pale tungsten shoulder.
    c*=f32(1.01,1.,.991)
    c+=f32(.00215,.00324,.00495)
    y0=grey(c,(.238,.64,.122))
    c=(c-y0[:,:,None])*1.069+y0[:,:,None]
    c=display(np.clip(c,0,115),exp0)
    np.clip(c,0.,1.,out=c)
    lum=grey(c)
    c+=(c-lum[:,:,None])*.048
    # Near-invisible print halation on abrupt enamel/specular transitions.
    ed=gblur(c,max(.55,f*1.17))
    c+=np.clip((c-ed)*.191,-.047,.047)
    c*=f32(.985,.991,.987)
    c+=f32(.0059,.0072,.0115)
    if h>=540:
        mx=np.broadcast_to(x-.5,(h,w));my=np.broadcast_to(y-.5,(h,w))
        dx=np.broadcast_to((x/w-.5)*2.2*f,(h,w))*r2
        dy=np.broadcast_to((y/h-.5)*1.72*f,(h,w))*r2
        for j,coef in enumerate((.37,.12,-.092)):
            c[:,:,j]=cv2.remap(c[:,:,j],mx+dx*coef,my+dy*coef,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    # Fine, predominantly luminance grain falls away in the white burn and at black.
    rng=np.random.default_rng(30137+round(s*24))
    grain=rng.standard_normal((h,w),dtype='f')
    grain*=.00175+.00212*np.minimum(1.,lum*2.)
    c+=grain[...,None]
    fade=sm(.84,1.83,s)
    if s*24.>1563.:
        wipe=sm(1563.,1567.,s*24.)
        c=c*(1.-wipe)+wipe*f32(1.,1.,1.)
    c*=fade
    return np.clip(255.*c+.5,0.,255.).astype('uint8')
def plate(color,depth,m):
    v=Gate(m,color,depth)
    frame=round(v.s*24.)
    if v.s<.82 or frame>=1581:return np.zeros_like(color,dtype='uint8')
    # The beam hits the film. Six solid-white exposures, then eight neutral
    # steps down to black. The image behind the light never comes back.
    if frame>=1567:
        value=round(255.*(1.-sm(1572.,1581.,frame)))
        return np.full(color.shape,value,dtype='uint8')
    air.integrate(v);air.plasma_sparks(v)
    aether.orbitalgrains(v);aether.ignition(v);aether.awake(v)
    aether.passing(v);aether.radiant_wave(v);nova.wake(v)
    if v.i==0:
        # High shoulder in the moving specular before the reactor comes on.
        y=grey(v.c)
        excess=np.maximum(0.,y-.48)
        v.c*=(1./(1.+excess*.338))[...,None]
    if v.i==10:
        import railfx
        railfx.before(v)
    if 1140<=round(v.s*24)<=1497:
        import resonance
        resonance.before(v)
    bloom(v)
    rgb=grade(v)
    if v.i==10:rgb=railfx.after(v,rgb)
    return rgb
def work(pair,root,postfix='.png',width=0):
    outdir=Path(root)
    path=Path(pair)
    c,d=readplate(path)
    metadata=json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
    t0=time.monotonic()
    q=plate(c,d,metadata)
    if width and q.shape[1]>width:q=cv2.resize(q,(width,round(q.shape[0]*width/q.shape[1])),interpolation=cv2.INTER_AREA)
    final=outdir/(path.stem+postfix)
    opt=[cv2.IMWRITE_PNG_COMPRESSION,2] if postfix=='.png' else [cv2.IMWRITE_JPEG_QUALITY,97]
    tmp=outdir/(path.stem+'.temp'+postfix)
    if not cv2.imwrite(os.path.relpath(tmp),q[:,:,::-1],opt):raise IOError(str(final))
    tmp.replace(final)
    print(path.stem,round(time.monotonic()-t0,3),round(q.mean(),3),flush=True)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('folder');p.add_argument('out')
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--jpg',action='store_true');p.add_argument('--force',action='store_true')
    p.add_argument('--frames',nargs='*')
    a=p.parse_args()
    folder=Path(a.folder);outdir=Path(a.out)
    outdir.mkdir(exist_ok=True,parents=True)
    postfix='.jpg' if a.jpg else '.png'
    ids=[]
    if a.frames:
        for i in a.frames:
            if ':' in i:ids.extend(range(*map(int,i.split(':'))))
            else:ids.append(int(i))
    for path in sorted(folder.glob('*.exr')):
        if ids and int(path.stem) not in ids:continue
        if not a.force and (outdir/(path.stem+postfix)).exists():continue
        if path.with_suffix('.json').exists():work(path,outdir,postfix,a.width)
