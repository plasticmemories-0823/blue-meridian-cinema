"""Drop the noisy duplicate EXR layer after checking bit equality of both retained passes."""
from pathlib import Path
import sys,os,hashlib,json,time
root=Path(__file__).resolve().parents[1]
import OpenEXR as x
import numpy as np
def exdigest(path):
    H=hashlib.sha256()
    with x.File(os.path.relpath(path)) as tex:
        for j,key in enumerate(('Film.Combined','Film.Depth.Z')):
            data=tex.parts[j].channels[key].pixels
            H.update(data.tobytes())
        return H.hexdigest()
def pack(path,dst=None):
    src=path.resolve()
    tmp=src.with_suffix('.ready.exr')
    if dst is None:
        assert src.parent.resolve()==(root/'render').resolve() and len(src.stem)==5 and src.stem.isdigit()
        assert src.with_suffix('.json').exists()
    else:tmp=dst.resolve()
    with x.File(os.path.relpath(src)) as plate:
        if len(plate.parts)==2:return False
        assert len(plate.parts)==3
        assert plate.parts[0].name()=='Film.Combined'
        assert plate.parts[1].name()=='Film.Depth'
        assert plate.parts[2].name()=='Film.Noisy Image'
        H=hashlib.sha256()
        for j,key in enumerate(('Film.Combined','Film.Depth.Z')):
            data=plate.parts[j].channels[key].pixels
            if not np.isfinite(data).all():raise ValueError(('nonfinite',src,j))
            H.update(data.tobytes())
        old=H.hexdigest()
        with x.File(plate.parts[:2]) as fout:fout.write(os.path.relpath(tmp))
    del plate,fout,data
    import gc
    gc.collect()
    assert old==exdigest(tmp),('altered data',src)
    a=src.stat().st_size;b=tmp.stat().st_size
    if dst is None:
        gc.collect()
        for attempt in range(9):
            try:
                tmp.replace(src)
                break
            except PermissionError:
                if attempt>=8:raise
                time.sleep(.25)
    return a,b,old
