from pathlib import Path
import os,sys,math,json,concurrent.futures
ROOT=Path(__file__).resolve().parents[2]
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import OpenEXR as exr, numpy as np, PyOpenColorIO as ocio, cv2
cv2.setNumThreads(3)
from functools import lru_cache
from timing import *
def readplate(file,depth=True):
    with exr.File(os.path.relpath(file)) as f:
        c=f.parts[0].channels['Film.Combined'].pixels[:,:,:3].astype('f',order='C')
        d=f.parts[1].channels['Film.Depth.Z'].pixels.astype('f') if depth else None
    return c,d
@lru_cache(6)
def process(contrast='High Contrast'):
    config=Path(os.environ['BM_OCIO'])
    c=ocio.Config.CreateFromStream(config.read_text('utf8'))
    c.setWorkingDir(str(config.parent))
    g=ocio.GroupTransform()
    if contrast:g.appendTransform(ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',looks='AgX - '+contrast))
    g.appendTransform(ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'))
    return c.getProcessor(g).getDefaultCPUProcessor()
def display(c,exposure=-.49,look='High Contrast'):
    c=np.ascontiguousarray(c,np.float32)
    c*=2.**exposure;process(look).applyRGB(c)
    return c
def preview(file,exposure=-.49,w=0):
    file=Path(file)
    c,d=readplate(file)
    if w and w<c.shape[1]:c=cv2.resize(c,(w,round(w/c.shape[1]*c.shape[0])),interpolation=cv2.INTER_AREA)
    met=json.loads(file.with_suffix('.json').read_text(encoding='utf8'))
    print(file.name,'%.3f'%met['s'],np.percentile(c.max(-1),[1,50,80,99,100]).round(3),np.percentile(d,[5,50,90]).round(0))
    c=display(c,exposure)
    img=cv2.convertScaleAbs(c,alpha=255)
    cv2.imwrite(os.path.relpath(file.with_suffix('.jpg')),img[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,97])
if __name__=='__main__':
    for arg in sys.argv[1:]:
        p=Path(arg)
        for f in (sorted(p.glob('*.exr')) if p.is_dir() else [p]):
            if f.with_suffix('.json').exists():preview(f,float(os.getenv('EV','-.49')),int(os.getenv('WIDTH','1100')))
