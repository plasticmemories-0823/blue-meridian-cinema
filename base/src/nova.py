"""A time-resolved, photographed plasma charge approaching the front element."""
from fxmath import *
from aether import field
def wake(v):
    s=v.s
    if not 63.4<=s<=73.51 or 'emit' not in v.axes:return
    P=v.axes['emit'];D=un(v.axes['aim']-P)
    X=un(np.cross(D,f32(0,0,1.)));Y=un(np.cross(X,D))
    front=max(0.,D@un(v.cam-P))
    alpha=sm(63.49,65.32,s)
    env=k(s,(63.45,.0),(64.31,.04),(64.95,.17),(65.55,.13),(66.24,.29),(66.8,.245),
            (67.7,.51),(68.36,.49),(69.5,.711),(70.36,.86),(71.57,1.),(71.91,.48),
            (72.01,1.46),(72.83,1.2),(73.48,0.))
    flutter=(.84+.11*sin(19.*s+sin(s*8.4))+.078*cos(67.*s))
    beat=gauss(s,65.068,.085)+gauss(s,66.39,.07)+gauss(s,67.64,.068)+gauss(s,68.84,.061)+gauss(s,69.62,.044)+gauss(s,70.44,.045)+gauss(s,71.17,.057)
    level=env*front**1.63*flutter
    col=(.029,.32,1.);hot=(.27,.779,1.)
    # Nested flicker follows the world-space socket of the model.
    E=P+D*(4.+11*env+1.4*sin(s*7))
    e=v.proj(E)
    if e[2]<1.:return
    vision=v.f/e[2]
    a=vision*(8.+14.3*env+3.26*beat*alpha)
    plasma=gauss(s,72.032,.033)
    compact=gauss(s,71.893,.062)
    collapse=1.-compact*.71
    aimflare=sm(.3,.94,front)
    # Two mechanically separated light guides charge first.
    for side in (-1,1):
        bulb0=P+Y*(side*10.)+D*7.1
        bulb1=bulb0+Y*side*2.
        r=v.proj(bulb1);g=alpha*(.59+.48*env)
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
            rad=24.+(1.-r)**1.41*(44.+56.*env)
            rr=rad*(1.+.061*np.sin(ang*9.2+5.8*s)+.08*np.cos(ang*4.1)+.029*np.cos(ang*33+11*s))
            z=(r-.39)*48+rr*.155*np.sin(ang*2.5+1.31*j)
            trail=E+X*(rr*np.cos(ang))[:,None]+Y*(rr*np.sin(ang))[:,None]+D*z[:,None]
            v.stroke(v.proj(trail),max(.62,vision*(.8+1.7*r)),g*3.4,col,True)
            v.point(v.proj(trail[-1]),vision*2.38,g*3.76,hot)
    gain=(level+.34*beat*alpha)*aimflare
    v.star(e,a*.46*collapse,gain*(2.03+plasma*4.8),hot)
    v.point(e,a*1.74*collapse,gain*1.63,col,1.,.757)
    v.point(e,a*.85*collapse,(gain*gain*12.2+plasma*56.),hot,1.,.878)
    v.point(e,a*.31*collapse,gain*48.5+compact*9.8,(.87,.98,1.),1.,.72)
    v.point(e,v.h*.33,gain*.062,col,1.,.5)
    v.point(e,v.h*.341,gain**2*.364,(.27,.611,1.),.009,.523)
    # Lens charge field: direction fixed through the end of the release, no 2D cut.
    if s>=72.:
        dt=s-72
        q=e[:2]
        # A leading shock forms on the optical axis followed by the near beam front.
        dist=(E-v.cam)@(-D)
        sec=sm(71.94,72.89,s)
        pulse=gauss(s,72.02,.057)
        scale=max(.084,1.-.936*sec)
        a0=v.f*(10.7+12.8*sm(71.985,72.32,s))/max(35.,dist*scale)
        scale2=sm(72.79,73.08,s)
        # A curved leading edge with a wake. The image of the front slides across the film gate
        # as the beam arrives slightly to the right of the optical centre.
        qx,qy=q[0]+(.009+sec*.067)*v.h,q[1]-sec*.042*v.h
        streak=np.array([[q[0],q[1],dist],[qx,qy,max(1,dist*scale)]],dtype='f')
        v.stroke(streak,min(.22*v.h,max(2.,a0*.46)),12.9*sm(71.97,72.09,s),(.085,.47,1.),False,True)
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
        R=a0/v.h*(.89+.05*sin(36*dt))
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
        tint(v.c,(shock*2.75+rim*.57)*bright,(.074,.61,1.))
        tint(v.c,core*bright*(27.+field0*1.47),(.48,.91,1.27))
        tint(v.c,(lobe*bright*.12+pulse*.093+scale2*.28),(.62,1.04,1.95))
        v.c+=f32(.78,.915,1.)*(pulse*.073+scale2*4.58)
