"""Prepare the 2.20:1 picture master in frame order; keep a full linear plate for grading."""
from pathlib import Path
import sys,os,datetime,json,zlib,time,math,struct,traceback,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
os.environ.update(D_THREADS='2',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',OPENCV_IO_ENABLE_OPENEXR='1')
import cv2,numpy as np
import prune_noise as prune
sys.path.insert(0,str(ROOT/os.getenv('BM_TAKE','')/'src'))
import develop as grade
import remap,timing
from lab import readplate
from functools import lru_cache
import argparse
W,H=3168,1440
black=np.zeros((H,W,3),dtype='uint8')
render=ROOT/'render';finish=ROOT/'finish';proxy=ROOT/'proxy'
for p in (finish,proxy,ROOT/'log'/'frames'):p.mkdir(parents=True,exist_ok=True)
def now():return datetime.datetime.now().isoformat(timespec='seconds')
def is_black(i):return i<=20 or i>=1581
def print_one(i,force=False,reduce=True):
    file=render/f'{i:05d}.exr';meta=file.with_suffix('.json')
    f=finish/f'{i:05d}.png';q=proxy/f'{i:05d}.jpg'
    log=ROOT/'log'/'frames'/(f.stem+'.json')
    if (not force) and log.exists() and f.exists() and q.exists():
        try:
            prior=json.loads(log.read_text('utf-8'))
            if (prior['index']==i and prior['png_size']==f.stat().st_size
                    and (is_black(i) or (file.is_file() and meta.is_file()
                         and max(file.stat().st_mtime_ns,meta.stat().st_mtime_ns)<=log.stat().st_mtime_ns))
                    and prior['png_sha256']==hashlib.sha256(f.read_bytes()).hexdigest()):
                return 0
        except (KeyError,ValueError):
            pass
    t0=time.monotonic()
    origsize=None;checksum=None
    if is_black(i):pic=black
    else:
        if not (file.exists() and meta.exists()):return None
        info=json.loads(meta.read_text(encoding='utf8'))
        assert abs(info['s']-i/24.)<1.e-7 and info['i']==timing.shot(remap.clock(i/24.)) and info['size']==[W,H]
        assert info['horn_angle']<-.99 if i<1021 else True
        assert info['mask_angle']<-1.8 if i>=1046 else True
        if reduce:
            sizes=prune.pack(file)
            if sizes:
                a,b,checksum=sizes;origsize=a
        rgb,depth=readplate(file)
        if rgb.shape!=(H,W,3) or not np.isfinite(rgb).all() or not np.isfinite(depth).all():raise ValueError(('bad EXR',i))
        if depth.shape!=(H,W) or np.min(depth)<=0. or np.max(rgb)<.01:raise ValueError(('bad values',i))
        if checksum is None:checksum=prune.exdigest(file)
        raw_stats=[round(float(x),7) for x in (rgb.mean(),rgb.max(),depth.min(),(depth<5.e5).mean())]
        pic=grade.plate(rgb,depth,info)
        del rgb,depth
    assert pic.shape==(H,W,3) and pic.dtype==np.uint8
    frame=cv2.cvtColor(pic,cv2.COLOR_RGB2BGR)
    panel=cv2.resize(frame,(1056,480),interpolation=cv2.INTER_AREA)
    luma=cv2.cvtColor(panel,cv2.COLOR_BGR2GRAY)
    stat={'index':i,'shot':timing.shot(remap.clock(i/24.)),'mean':round(float(luma.mean()),5),'std':round(float(luma.std()),5),
          'peak':int(luma.max()),'whites':round(float((luma>238).mean()),5),'black':round(float((luma<12).mean()),5),
          'sharp':round(float(cv2.Laplacian(luma,cv2.CV_32F).var()),6),'linear':checksum,'initial_exr_size':origsize}
    if not is_black(i):stat.update({'exr_size':file.stat().st_size,'render_time':info.get('render_seconds',0.),'raw':raw_stats})
    if 44<=i<1558 and (stat['mean']<3 or stat['std']<3.):raise ValueError(('Unexpected black or uniform frame',stat))
    for p,im,opt in [(f,frame,[cv2.IMWRITE_PNG_COMPRESSION,2]),(q,panel,[cv2.IMWRITE_JPEG_QUALITY,96,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])]:
        tmp=p.with_suffix('.part'+p.suffix)
        if not cv2.imwrite(os.path.relpath(tmp),im,opt):raise RuntimeError('output failed: '+str(p))
        if p==f:
            testing=cv2.imread(os.path.relpath(tmp))
            if not np.array_equal(im,testing):raise RuntimeError('PNG check failed')
            del testing
            stat['png_size']=tmp.stat().st_size
            stat['png_sha256']=hashlib.sha256(tmp.read_bytes()).hexdigest()
        tmp.replace(p)
    stat['finish_time']=round(time.monotonic()-t0,2)
    temp_log=log.with_suffix('.new');temp_log.write_text(json.dumps(stat),encoding='utf8');temp_log.replace(log)
    print(now(),i,stat['mean'],stat['sharp'],stat['finish_time'],'s',flush=True)
    return 1
def main():
    p=argparse.ArgumentParser()
    p.add_argument('lo',type=int);p.add_argument('hi',type=int)
    p.add_argument('--tail',action='store_true');p.add_argument('--force',action='store_true');p.add_argument('--keepall',action='store_true')
    p.add_argument('--idlelimit',type=int,default=540)
    args=p.parse_args()
    count=0;current=time.monotonic()
    for i in range(args.lo,args.hi):
        while True:
            result=print_one(i,args.force,not args.keepall)
            if result is not None:
                count+=result;current=time.monotonic();break
            if not args.tail:break
            if time.monotonic()-current>args.idlelimit:
                print('PAUSED at',i,'no new drawing',flush=True);return
            time.sleep(3.)
    print('COMPLETE',count,args.lo,args.hi,flush=True)
if __name__=='__main__':main()
