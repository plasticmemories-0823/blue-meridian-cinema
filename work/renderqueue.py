"""Run only project renders, check the output of each job, and resume at a verified frame boundary."""
import os,sys,subprocess,struct,ctypes,time,shutil,json,math,datetime,traceback
from pathlib import Path
os.environ.update(PYTHONIOENCODING='utf-8',PYTHONUTF8='1')
P=Path(__file__).resolve().parents[1]
os.chdir(P)
os.environ['TEMP']=os.environ['TMP']=str(P/'temp')
BL=os.environ['BLENDER_EXE']
MODEL=P/'model'/'PG60_Blue.blend'
assert Path(BL).exists() and MODEL.exists(),MODEL
def note(*msg):print(datetime.datetime.now().isoformat(timespec='seconds'),*msg,flush=True)
plans=[(21,156,'metal',96,.0132),(156,288,'wake',104,.0128),(288,441,'iris',104,.013),
           (441,525,'dawn',104,.0128),(525,618,'hands',100,.0129),(618,733,'engines',108,.0128),
           (733,827,'launch',112,.0124),(827,970,'pursuit',108,.0125),
           (970,1044,'compression',112,.0118),(1044,1156,'deployment',112,.0119),
           (1156,1201,'reveal',108,.0121),(1201,1264,'chain',112,.0118),
           (1264,1336,'palm',112,.0118),(1336,1408,'wings',108,.012),
           (1408,1498,'silhouette',108,.0121),(1498,1556,'throw',112,.0118),
           (1556,1581,'ignition',112,.0118)]
def valid(folder,i,hw):
    f=folder/f'{i:05d}.exr';j=f.with_suffix('.json')
    if not j.exists() or not f.exists() or f.stat().st_size<125000:return False
    try:
        with f.open('rb') as source:
            if source.read(4)!=b'\x76\x2f\x31\x01':return False
        m=json.loads(j.read_text('utf-8'))
        return abs(m['s']*24-i)<.001 and m['size']==list(hw)
    except (KeyError,TypeError,ValueError):
        return False
def do(tag,ids,hw,spp,adapt,mb):
    folder=P/'render'
    todo=[i for i in ids if not valid(folder,i,hw)]
    if not todo:return True
    log=P/'log'/f'reel_{tag}_{todo[0]:04d}.log'
    if log.exists():log=log.with_name(log.stem+'_'+str(int(time.time()))+'.log')
    note('START',tag,len(todo),todo[0],todo[-1],hw,spp,adapt,mb,'free',round(shutil.disk_usage(P).free/2**30,1),'GiB')
    if shutil.disk_usage(P).free<9*2**30:raise RuntimeError('Checkpoint requested at low disk reserve')
    cmd=[BL,'-b','-t','7','--factory-startup','--disable-autoexec',str(MODEL),'--python-exit-code','1','-P',str(Path(os.getenv('BM_TAKE',''))/'src/stage.py'),'--',
         '--out','render','--width',str(hw[0]),'--height',str(hw[1]),'--spp',str(spp),'--adapt',str(adapt),'--mb',str(mb),
         '--force','--frames']+[str(i) for i in todo]
    with log.open('wb') as f:
        if os.getenv('BM_CPU')=='1':cmd.insert(cmd.index('--frames'),'--cpu')
        code=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    failed=[i for i in todo if not valid(folder,i,hw)]
    note('END',tag,'code',code,'invalid',len(failed),failed[:4])
    if code!=0 or failed:
        note(log.read_text('utf-8',errors='replace')[-1234:])
        return False
    return True
def run():
    lo=int(sys.argv[1]);hi=int(sys.argv[2])
    assert 21<=lo<hi<=1581
    hw=(3168,1440)
    mb=float(os.getenv('CIN_MOTION','.315'))
    for a,b,key,spp,ada in plans:
        if a>=hi or b<=lo:continue
        ids=list(range(max(a,lo),min(b,hi)))
        if not do(key,ids,hw,spp,ada,mb):
            time.sleep(1)
            if not do(key+'_retry',ids,hw,spp,ada,mb):raise RuntimeError('failed checkpoint: '+key)
    note('VERIFIED',lo,hi)
if __name__=='__main__':
    # Hold an execution request only while actively computing. Leave the display and power plan alone.
    win=os.name=='nt'
    if win:ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:run()
    finally:
        if win:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
