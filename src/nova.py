"""A time-resolved, photographed plasma charge approaching the front element."""
from fxmath import *
from aether import field
def wake(v):
    f=round(v.s*24.)
    if f<1541 or f>1566 or 'emit' not in v.axes:return
    # Locked negative. Remap the old charge and collapse to the thirteen
    # exposures after the arm clears the face. There is no retiming of motion.
    s=k(f,(1541.,69.5),(1542.,69.89),(1546.,70.61),(1552.,71.31),
        (1555.,71.695),(1556.,71.812),(1557.,71.901),(1558.,72.))
    if f>1558:s=72.+(f-1558.)/11.2
    P=v.axes['emit'];D=un(v.axes['aim']-P)
    X=un(np.cross(D,f32(0,0,1.)));Y=un(np.cross(X,D))
    front=max(0.,D@un(v.cam-P))
    alpha=sm(69.71,70.46,s)
    env=k(s,(63.45,.0),(64.31,.04),(64.95,.17),(65.55,.13),(66.24,.29),(66.8,.245),
            (67.7,.51),(68.36,.49),(69.5,.711),(70.36,.86),(71.57,1.),(71.91,.48),
            (72.01,1.46),(72.83,1.2),(73.48,0.))
    env*=sm(69.71,70.48,s)
    flutter=(.84+.11*sin(19.*s+sin(s*8.4))+.078*cos(67.*s))
    beat=gauss(s,65.068,.085)+gauss(s,66.39,.07)+gauss(s,67.64,.068)+gauss(s,68.84,.061)+gauss(s,69.62,.044)+gauss(s,70.44,.045)+gauss(s,71.17,.057)
    # Keep the helmet visible throughout the compressed final charge.
    calm=1.-sm(71.966,72.0,s)
    level=env*front**.84*flutter*(1.-.37*calm)
    col=(.029,.32,1.);hot=(.27,.779,1.)
    # Nested flicker follows the world-space socket of the model.
    # The light condenses between the vanes and travels forward.
    # The camera stays on the same continuous rail alongside the beam.
    E=P+D*(-119.+22.*sm(1542.,1555.,f)+113.*sm(1555.,1560.,f))
    e=v.proj(E)
    if e[2]<1.:return
    vision=v.f/e[2]
    # Measure apparent radii on the vertical sensor, for the changed field of view.
    vision=min(vision,v.h*(.0046-.00265*sm(1555.,1558.,f)))
    a=vision*(8.+14.3*env+3.26*beat*alpha)*(1.-.43*calm)
    plasma=gauss(s,72.032,.033)
    compact=gauss(s,71.893,.062)
    collapse=1.-compact*.71
    aimflare=sm(.08,.74,front)
    if f<1558:
        # Preserve depth occlusion under the two ceramic strips.
        original=v.c;v.c=np.zeros_like(original)
    # Two mechanically separated light guides charge first.
    for side in (-1,1):
        bulb0=E+Y*(side*9.2)-D*2.2
        bulb1=bulb0+Y*side*2.
        r=v.proj(bulb1);g=alpha*(.59+.48*env)*(1.-.54*calm)
        v.point(r,vision*6.5,.88*g,col,1,.73)
        v.point(r,vision*3.65,1.56*g,hot,1,.77)
        if s<72.66:
            line=np.array([bulb1-D*13.,bulb1+D*.5,E])
            v.stroke(v.proj(line),vision*1.74,alpha*(.99+env),col,False,True)
    # Elongated flecks with lift, spiral and shutter length all in the rotating local basis.
    if 64.29<s<72.37:
        n=1440
        rng,jitter=field(26657,n)
        root=frac(rng[:,0]+(s-64.28)*(.339+.84*rng[:,2])+.064*max(0,s-68.6)**2.0)
        flag=sm(64.29,66.35,s)*(1-sm(71.58,72.32,s))
        a1=rng[:,1]*(2.*pi);x2=.3+.6*rng[:,4]
        def p(u):
            arm=a1+u*(.789+rng[:,3]*3.4)
            rad=(1.-u)**1.74*(70.+266.*x2)+18.
            zz=(1.-u)**1.71*(135*jitter[:,3]+61)
            return E+((np.cos(arm)*rad)[:,None]*X+(np.sin(arm)*rad)[:,None]*Y+zz[:,None]*D)
        brightness=soft((1.-root)*8.)*soft(root*4.)*(.23+7.*rng[:,7]**4)*level*flag
        color=f32(.01,.176,.84)+f32(.52,.67,.16)*rng[:,8:9]**3
        q=p(root);q2=p(np.maximum(.0,root-(.011+.021*env)*(.77+rng[:,2]*.5)))
        sprinkle(v,q,q2,color,brightness,1,True,.62)
    if 65.5<s<72.04:
        # Interrupted, spatially irregular field arcs. No fixed HUD circles.
        for j in range(6):
            r=frac(s*(.38+.042*j)+j*.414)
            g=sm(65.5,67.3,s)*level*sm(.04,.27,r)*(1-sm(.78,1.,r))*(1-sm(71.65,72.,s))
            if g<.015:continue
            n=39
            speed=1. if j%2 else -1.
            a0=.97*j+s*(1.74+.17*j)*speed
            a1=a0+(.26+1.165*env)*speed
            ang=np.linspace(a0,a1,n,dtype='f')
            rad=15.+(1.-r)**1.41*(35.+32.*env)
            rr=rad*(1.+.061*np.sin(ang*9.2+5.8*s)+.08*np.cos(ang*4.1)+.029*np.cos(ang*33+11*s))
            z=(r-.39)*48+rr*.155*np.sin(ang*2.5+1.31*j)
            trail=E+X*(rr*np.cos(ang))[:,None]+Y*(rr*np.sin(ang))[:,None]+D*z[:,None]
            v.stroke(v.proj(trail),max(.56,vision*(.68+1.27*r)),g*2.1,col,True)
            v.point(v.proj(trail[-1]),vision*2.38,g*3.76,hot)
    gain=(level+(.34-.18*calm)*beat*alpha)*aimflare*sm(69.395,69.83,s)
    v.star(e,a*.46*collapse,gain*(2.03+plasma*4.8),hot)
    v.point(e,a*1.74*collapse,gain*1.63,col,1.,.757)
    v.point(e,a*.85*collapse,(gain*gain*12.2+plasma*56.),hot,1.,.878)
    v.point(e,a*.31*collapse,gain*48.5+compact*9.8,(.87,.98,1.),1.,.72)
    v.point(e,v.h*.33,gain*.062,col,1.,.5)
    v.point(e,v.h*.341,gain**2*.364,(.27,.611,1.),.009,.523)
    if f<1558:
        z=float(-(E-v.cam)@v.rot[:,2])
        original+=v.c*soft((v.d-z+48.)*.38)[:,:,None]
        v.c=original
        v.point(e,v.h*.208,.227*gain,col,.8,.84)
        v.point(e,v.h*.355,.167*gain,(.193,.483,1.),.027,.633)
    # Lens charge field: direction fixed through the end of the release, no 2D cut.
    if s>=72.:
        dt=s-72
        q=e[:2]
        # A streak along the actual moving arm axis, with the leading rim advancing to camera.
        beam(v,E,D,X,Y,f)
        # A leading shock forms on the optical axis followed by the near beam front.
        dist=(E-v.cam)@(-D)
        sec=sm(71.94,72.85,s)
        pulse=gauss(s,72.02,.057)
        scale=max(.038,1.-.971*sec)
        a0=v.f*(9.17+12.4*sm(71.985,72.32,s))/max(22.,dist*scale)
        scale2=sm(72.528,72.869,s)
        # A curved leading edge with a wake. The image of the front slides across the film gate
        # as the beam arrives slightly to the right of the optical centre.
        qx,qy=q[0]+(.006+sec*.020)*v.h,q[1]-sec*.019*v.h
        streak=np.array([[q[0],q[1],dist],[qx,qy,max(1,dist*scale)]],dtype='f')
        v.stroke(streak,min(.16*v.h,max(2.,a0*.41)),12.9*sm(71.97,72.09,s),(.085,.47,1.),False,True)
        # Large-scale variation in the leading shock. Projected aperture expands into the camera.
        x,y=coords(v.h,v.w)
        dx=(x-qx)/v.h;dy=(y-qy)/v.h
        rad=np.sqrt(dx*dx+dy*dy)
        ang=np.arctan2(dy,dx)
        phase=(ang*3.1+dt*15.)
        arot=ang+1.6*.18*np.sin(ang*7+dt*21)+.118*np.cos(ang*16-dt*6.)
        field0=(np.sin(ang*41+np.sin(phase)*8+dt*21)+.62*np.sin(ang*83+dt*54)+.3*np.cos(ang*233-dt*44))
        turb=.058*np.sin(ang*6.+dt*11.)+.029*np.sin(ang*17.-dt*22.)+.022*field0
        rr=rad*(1.+turb)
        bright=sm(71.986,72.045,s)
        R=a0/v.h*(.53+.04*sin(36*dt))
        lobe=np.exp(-.55*(rr/(max(.001,R)*2.15))**1.36)
        belt=np.exp(-((rr-R*1.75)/(.026+R*.28))**2)
        core=np.exp(-(rr/(R*.90+.00035))**3)
        shockR=.087+dt*1.64
        shock=np.exp(-((rad-shockR+.011*turb)/(.003+dt*.036))**2)
        rim=np.exp(-((rad-shockR*.91)/(.022+dt*.074))**2)
        side=np.abs(np.cos(arot*22+dt*15.5))**14+.25*np.abs(np.sin(ang*169+dt*21))**24
        spines=side*bright*np.exp(-np.abs(rad-R*2.6)/(.112+R*2.9))
        tint(v.c,lobe*bright*(1.+field0*.082),(.026,.41,1.83))
        tint(v.c,(belt*.84+lobe*.19+spines*.28)*bright,(.031,.612,2.64))
        tint(v.c,(shock*1.95+rim*.45)*bright,(.074,.61,1.))
        tint(v.c,core*bright*(17.+field0*1.47),(.48,.91,1.27))
        tint(v.c,(lobe*bright*.089+pulse*.079+scale2*.28),(.54,.963,1.95))
        v.c+=f32(.78,.915,1.)*(pulse*.056+scale2*3.31)


def beam(v,E,D,ax,ay,f):
    # Intersect a diverging luminous stream with the projection of the arm axis.
    # Solve inverse depth along the screen line. The near ridge belongs to the
    # closest point of the cone and the stream widens continuously in perspective.
    t=f-1558.
    z=-float((E-v.cam)@v.rot[:,2])
    rate=float(D@v.rot[:,2])
    if z<=3:return
    axis=D
    end=(.664+.236*sm(.2,3.,t))*z/max(.38,rate)
    q=v.proj(E+axis*end);p=v.proj(E)
    if q[2]<20:return
    r=q[:2]-p[:2]
    span=float(np.linalg.norm(r))
    if span<=.1:return
    r/=span
    x,y=coords(v.h,v.w)
    a=(x-p[0])*r[0]+(y-p[1])*r[1]
    b=-(x-p[0])*r[1]+(y-p[1])*r[0]
    u=np.clip(a/span,0.,1.)
    z1=z-end*rate
    dep=1./((1.-u)/z+u/max(15.,z1))
    travel=dep*u*end/max(z1,15.)
    wave=sm(0.,3.,t)
    widen=sm(4.55,9.25,t)
    w=v.f/dep*(3.58+2.02*wave+12.1*widen+travel*(.0059+.0059*wave+.101*widen))
    w*=1.+.026*np.sin(travel*.11-t*2.95)+.017*np.sin(travel*.31+t*1.32)
    dist=np.hypot(b,np.maximum(np.maximum(a-span,-a),0.))/np.maximum(1.,w)
    pulse=.88+.12*math.cos(1.12*t)
    shell=np.exp(-np.square((dist-.87)*5.2))
    haze=np.exp(-.72*dist**1.34)
    core=np.exp(-np.power(np.maximum(0.,dist)*1.58,3.8))
    tint(v.c,haze*(.65+.57*wave),(.026,.52,2.38))
    tint(v.c,shell*pulse*(1.44+.38*wave),(.11,.784,2.8))
    tint(v.c,core*(8.7+wave*5.+pulse*2.7),(.61,.94,1.33))
    # Long wisps rotate and shear parallel to the outgoing view-space motion.
    for j in range(11):
        path=np.linspace(.015+.017*j,1.,42,dtype='f')
        phase=.571*j+t*.37+path*(.7+.336*(j%3))
        rad=(6.8+end*path*(.014+.0021*(j%4)+widen*.175))*(1.03+.13*np.sin(path*13.-t*.7+j))
        line=E+axis*(path*end)[:,None]+ax*(rad*np.cos(phase))[:,None]+ay*(rad*np.sin(phase))[:,None]
        # The two far arms of the cone can pass the focal plane at the end.
        # Clip them in 3D before converting to fixed-point stroke coordinates.
        depth=-(line-v.cam)@v.rot[:,2]
        bad=np.nonzero(depth<max(28.,z*.10))[0]
        if len(bad):line=line[:bad[0]]
        if len(line)>1:
            projection=v.proj(line)
            v.stroke(projection,max(.58,v.factor*(1.3+.37*(j%4))),.5+.29*wave,(.212,.86,1.7),False,True)
