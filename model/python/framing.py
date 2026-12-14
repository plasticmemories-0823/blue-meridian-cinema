"""Fit the three main cameras to the actual assembled, movable silhouette."""
from math import sin,cos,pi,radians
import math,bpy,json,os
import numpy as np
from mathutils import Vector,Matrix
import atelier as A
from preview import look
def cloud(objs):
    sizes=[]
    coordinates=[]
    for ob in objs:
        mesh=ob.data;v=np.zeros(len(mesh.vertices)*3,dtype='f')
        mesh.vertices.foreach_get('co',v)
        sizes.append(len(mesh.vertices));coordinates.append(v.reshape(-1,3))
    return np.concatenate(coordinates,axis=0),np.asarray(sizes,dtype='i')
def at(objs,source,u=1,prop=0,stand=False):
    A.set_control('u',u,False);A.set_control('prop',prop,False);A.set_control('stand',stand)
    V,sizes=source
    M=np.asarray([tuple(map(tuple,o.matrix_world)) for o in objs],dtype='f')
    M=np.repeat(M,sizes,axis=0)
    w=np.einsum('bij,bj->bi',M[:,:3,:3],V)+M[:,:3,3]
    return w[np.repeat([not x.hide_render for x in objs],sizes)]
def model():
    lst=[o for c in bpy.data.collections if c.name[:2] in ('01','02','03','04','05','06','07') for o in c.objects if o.type=='MESH']
    return lst,cloud(lst)
def basis(az,el,roll):
    d=Vector((sin(radians(az))*cos(radians(el)),-cos(radians(az))*cos(radians(el)),sin(radians(el))))
    rot=(-d).to_track_quat('-Z','Y').to_euler()
    rot.rotate_axis('Z',radians(roll))
    return np.asarray(rot.to_matrix())
def fit(xyz,b,lens,aspect,margin,bias=0.):
    # Solve for the intersection of the camera's admissible framing intervals.
    local=xyz@b
    X=local[:,:2];Z=local[:,2:]
    t=(.5-margin)*(36./lens)*np.array([aspect,1.])
    left=(X+t*Z).max(axis=0);right=(X-t*Z).min(axis=0)
    distance=((left-right)/(2*t)).max()
    xy=(left+right)*.5
    if bias:
        lo=left[0]-t[0]*distance;hi=right[0]+t[0]*distance
        center=np.array((0.,0.,388.))@b[:,0]
        xy[0]=np.clip((1-bias)*xy[0]+bias*center,lo,hi)
    local_cam=np.array([float(xy[0]),float(xy[1]),float(distance)])
    cam=b@local_cam
    return cam
def coverage(v,b,cam,lens,aspect):
    local=(v-cam)@b
    xy=-local[:,:2]/local[:,2:]*(lens/36.)/np.array([aspect,1.])
    return np.array([.5+xy[:,0].min(),.5-xy[:,0].max(),.5+xy[:,1].min(),.5-xy[:,1].max()])
def fit_cameras(R):
    cs=['hero','full','back','flight']
    objs,src=model()
    specs=[
        (0.,0,0),(1.,0,0),(1.,1,0),(1.,2,0),(2.,0,0),(0.,1,0),
        (0.,0,1),(1.,0,1),(1.,1,1),(1.,2,1),(2.,0,1),(0.,1,1),
        (.25,0,0),(.5,0,0),(.75,0,0),(1.60,0,0)]
    points=[at(objs,src,*x) for x in specs]
    A.set_control('split',1.)
    spread=[at(objs,src,*x) for x in [(0.,0,1),(1.,0,1),(2.,0,1),(1.,1,1)]]
    A.set_control('split',0.)
    stats={}
    A.section('90.1  摄影机  /  CAMERA','CAM')
    for label in cs:
        cam=R['camera.'+label]
        aspect=cam['frame_aspect'];lens=cam.data.lens
        b=np.asarray(cam.rotation_euler.to_matrix())
        margin={'hero':.076,'full':.088,'back':.08,'flight':.071}[label]
        # A shared framing for the two open modes, and one for the closed mode.
        F0=fit(points[0],b,lens,aspect,.083,.25)
        F1=fit(np.vstack([points[1],points[3],points[4]]),b,lens,aspect,margin,.46)
        H=fit(np.vstack([points[2],points[5]]),b,lens,aspect,margin,.48)
        d0=fit(points[6],b,lens,aspect,.083,.25)-F0
        d1=fit(np.vstack([points[7],points[9],points[10]]),b,lens,aspect,margin,.46)-F1
        dH=fit(np.vstack([points[8],points[11]]),b,lens,aspect,margin,.48)-H
        sep=fit(np.vstack(spread),b,lens,aspect,.062,.0)
        if label=='back':
            mid=fit(np.vstack([points[13],points[14]]),b,lens,aspect,.079,.05)
        # Clamp small layout changes to the full-size view before the wings swing up.
        def interp(u):
            t=min(1.,max(0.,(u-.05)/.60));return t*t*(3.-2.*t)
        def calc(u,p,s):
            if p==1:return H+s*dH
            x=(1-interp(u))*(F0+s*d0)+interp(u)*(F1+s*d1)
            if label=='back': x+=math.sin(math.pi*min(1.,u))**2*(mid-((1-interp(.5))*F0+interp(.5)*F1))
            return x
        rr=[coverage(pts,b,calc(*spec),lens,aspect) for pts,spec in zip(points,specs)]
        stats[label]=[dict(s=spec,margins=np.round(m,4).tolist()) for spec,m in zip(specs,rr)]
        stats[label].extend([dict(s=['split',j],margins=np.round(coverage(vv,b,sep,lens,aspect),4).tolist()) for j,vv in enumerate(spread)])
        m0=np.array(rr).min(axis=0)
        print('FRAME',label,'worst margin',np.round(m0,4),flush=True)
        def f(v):return ('%.6g'%float(v))
        arm=A.group('构图补偿  /  '+label,None)
        cam.parent=arm
        cam.location=F1
        # A zero-offset local camera can still be moved in the normal viewport.
        for i in range(3):
            x=f(H[i]-F1[i])+'+s*'+f(dH[i])+' if p==1 else lerp('+f(F0[i]-F1[i])+'+s*'+f(d0[i])+',s*'+f(d1[i])+',smoothstep(.05,.65,u))'
            if label=='back':x=x.replace('else lerp(','else '+f(mid[i]-((1-interp(.5))*F0+interp(.5)*F1)[i])+'*(.5-.5*cos(2*pi*clamp(u)))+lerp(')
            x='lerp(('+x+'),'+f(sep[i]-F1[i])+',smoothstep(.12,.99,q))'
            A.drive(arm,'location',i,x,{'u':'u','p':'prop','s':'stand','q':'split'})
        A.drive(cam.data.dof,'aperture_fstop',None,f(cam.data.dof.aperture_fstop)+'+.055*q',{'q':'split'})

        # Set the near plane before the front wall of the virtual hangar but well ahead of the model.

        cam['distance']=float(F1@b[:,2])

        cam.data.dof.focus_object=R['body'] if label=='back' else R['focus']
        if label=='back':cam.data.dof.focus_object=R['rear_focus']
    A.set_control('stand',False,False);A.set_control('prop',0,False);A.set_control('u',1.)
    A.set_control('split',0.)
    if A.LOG_DIR is not None:
        (A.LOG_DIR/'frame_metrics.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    return stats
