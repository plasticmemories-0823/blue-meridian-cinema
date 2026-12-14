"""Resonance after the last latch. Scene-linear, before film/bloom in develop.

All clocks are 24 fps frame numbers. World space is the rig's original model
space after posing. Nothing is advanced from the preceding frame. This matters
when different render workers compute the two sides of a cut.
"""
from functools import lru_cache
from math import pi
import numpy as np
import cv2
from fxmath import f32, un, sm, gate, soft, gauss, tint, coords

# Independent trims in stops relative to the plate, 0.0 = photographed level.
RELEASE, TAIL, PALM, WINGS, SKY = 0., 0., 0., 0., 0.
LEAD = 'L'
CRUSH = 1321.
ICE = (.055, .485, 1.)
ARC = (.41, .88, 1.)
DEEP = (.025, .235, 1.)
TAU = 2.*pi


@lru_cache(maxsize=28)
def _seeds(tag, count):
    values = np.random.default_rng(tag).random((count, 12), dtype='f')
    values.flags.writeable = False
    return values


def _frame(axis, helper):
    """Two stable transverse vectors without a pole at a principal axis."""
    x = np.cross(axis, helper)
    if x@x < .001:
        x = np.cross(axis, np.eye(3, dtype='f')[np.argmin(np.abs(axis))])
    x = un(x)
    return x, un(np.cross(axis, x))


def _sphere(a):
    c = 2.*a[:, 1]-1.
    r = np.sqrt(np.maximum(0., 1.-c*c))
    phase = TAU*a[:, 0]
    return np.stack((r*np.cos(phase), r*np.sin(phase), c), -1)


def _project(v, points):
    """Pair Gate screen coordinates with the EXR pass's axial camera Z.

    Gate.proj returns radial distance. Checking the terminal link against
    the actual depth plate shows a 26-unit difference near a frame corner.
    """
    xyz = np.asarray(points,'f')
    p = v.proj(xyz)
    p[...,2] = (v.cam-xyz)@v.rot[:,2]
    return p


def _patch(v, pos, size, extent=2.6):
    """Screen footprint of a soft emitter at the *axial* focus distance."""
    z = (v.cam-pos)@v.rot[:, 2]
    if z <= 2.:
        return None
    x, y, _ = v.proj(pos)
    r = max(.7, v.f*size/z)
    x0 = max(0, int(x-extent*r))
    x1 = min(v.w, int(x+extent*r)+1)
    y0 = max(0, int(y-extent*r))
    y1 = min(v.h, int(y+extent*r)+1)
    if x1 <= x0 or y1 <= y0:
        return None
    X, Y = coords(y1-y0, x1-x0)
    return (np.s_[y0:y1, x0:x1], (X+x0-x)/r, (Y+y0-y)/r, z)


def _edge_filter(v):
    # The depth pass has one opaque sample per pixel. Integrate its lighting
    # response over a small aperture before adding it to motion-blurred RGB.
    sigma = max(.75,.94*(v.h/360.)**.71)
    return sigma,int(sigma*3.2+1.)


def _bounce(v, pos, radius, intensity, glass=1.):
    """Illuminate nearby geometry. A projected glow alone bleeds through armor.

    Evaluate distance to the EXR surface and favour existing luminous seams
    over white metal. The outer, low density scatter only appears in front of
    the emitter's first occluder. All offsets are in rig units.
    """
    if intensity < .0004:
        return
    patch = _patch(v, pos, radius, 2.15)
    if patch is None:
        return
    region, x, y, distance = patch
    depth, film = v.d[region], v.c[region]
    # A macro view of the hand can fill the gate. Bound simultaneous work
    # buffers to a strip; the lighting expression is fully local.
    stripe = max(32,278528//film.shape[1])
    sigma,pad = _edge_filter(v)
    pending = None
    for y0 in range(0,len(y),stripe):
        y1 = min(len(y),y0+stripe)
        start,stop = max(0,y0-pad),min(len(y),y1+pad)
        c = film[start:stop]
        q = x*x+y[start:stop]**2
        dz = np.clip((depth[start:stop]-distance)/radius, -3., 3.)
        surface = np.exp(-1.34*(q+dz*dz))
        signal = soft((c[:,:,2]-1.32*c[:,:,0]-.031)*2.7)
        # Cast blue into neutral steel without turning the white armor itself cyan.
        illuminance = intensity*surface*(.038 + .157*np.minimum(c[:,:,1], .55)
                                        + glass*signal*(.26+.68*np.minimum(c[:,:,2], 2.)))
        illuminance += .028*intensity*np.exp(-1.85*q)*soft(1.+dz*1.25)
        response = cv2.GaussianBlur(illuminance,(2*pad+1,2*pad+1),sigma)
        # Delay each write by one strip. Adjacent filter margins must read
        # the unmodified neighboring signal, even when a seam crosses them.
        if pending is not None:
            tint(*pending,ICE)
        pending = film[y0:y1],response[y0-start:y1-start]
    if pending is not None:
        tint(*pending,ICE)


def _light(v, pos, radius, intensity, color=ARC, tol=1.):
    if intensity <= .0001:
        return
    patch = _patch(v, pos, radius)
    if patch is None:
        return
    region, x, y, distance = patch
    z = v.d[region]
    vis = soft((z-distance+tol)/max(.5, .85*tol))
    vis = cv2.GaussianBlur(vis,(0,0),_edge_filter(v)[0])
    tint(v.c[region], intensity*np.exp(-x*x-y*y)*vis, color)


def _thread(v, path, strength, width, color=ARC, surface=False):
    """Continuous optical width at any sampling scale, including subpixel wires.

    For the actual folds on a link the depth must agree on *both* sides of
    the surface. Do not draw missing bits across the sky or through corners.
    """
    if strength < .003:
        return
    points = _project(v,path)
    if points[:,2].min()<5. or np.abs(points[:,:2]).max()>3.e4:
        return
    px = width*min(v.h*.036, v.f/points[:,2].mean())
    radius = (.207+(px*.54)**2)**.5
    margin = 2.4*radius
    lo = np.floor(points[:,:2].min(0)-margin).astype('i')
    hi = np.ceil(points[:,:2].max(0)+margin).astype('i')
    left, top = np.maximum((0,0),lo)
    right, bottom = np.minimum((v.w,v.h),hi)
    if left>=right or top>=bottom:
        return
    acc = np.zeros((bottom-top,right-left),'f')
    for p,q in zip(points[:-1],points[1:]):
        xa = max(left,int(min(p[0],q[0])-margin))
        xb = min(right,int(max(p[0],q[0])+margin)+1)
        ya = max(top,int(min(p[1],q[1])-margin))
        yb = min(bottom,int(max(p[1],q[1])+margin)+1)
        if xa>=xb or ya>=yb:
            continue
        x,y = coords(yb-ya,xb-xa)
        dx,dy = x+float(xa)-p[0], y+float(ya)-p[1]
        vx,vy = q[:2]-p[:2]
        u = np.clip((dx*vx+dy*vy)/(vx*vx+vy*vy+.0001),0.,1.)
        depth = 1./((1.-u)/p[2]+u/q[2])
        height = v.d[ya:yb,xa:xb]-depth
        vis = soft((height+2.5)/2.9)
        if surface:
            vis *= soft((8.-height)/6.)
            vis = cv2.GaussianBlur(vis,(0,0),_edge_filter(v)[0])
        r2 = (dx-u*vx)**2+(dy-u*vy)**2
        tile = acc[ya-top:yb-top,xa-left:xb-left]
        np.maximum(tile,vis*np.exp(-r2/radius**2),out=tile)
    tint(v.c[top:bottom,left:right],acc*(.57*px/radius*strength),color)


class _Dust:
    """Scatter to subpixel splats, conserving exposure across preview scales.

    Four overlapping optical depth-of-field bands share the shutter samples.
    Large circles of confusion are integrated at lower resolution. No animated
    white-noise texture or hard bin crossing is used.
    """
    def __init__(self, v):
        self.v = v
        self.samples = []

    def add(self, xyz, previous, flux, defocus=0.):
        v = self.v
        uv = _project(v,xyz)
        uv0 = _project(v,previous)
        z = uv[:,2]
        sel = (flux>.0002)&(z>5.)&(uv0[:,2]>4.)
        sel &= (uv[:,0]>-.1*v.w)&(uv[:,0]<1.1*v.w)&(uv[:,1]>-.1*v.h)&(uv[:,1]<1.1*v.h)
        if not sel.any():
            return
        z, uv, uv0 = z[sel], uv[sel], uv0[sel]
        focal = max(1., float(v.m.get('focus', 800.)))
        # Lens distance and the first opaque hit share camera-space depth.
        blur = np.minimum(3., np.log2(1.+4.*np.abs(1.-focal/z)+defocus))
        light = flux[sel]*soft(z/(.14*focal))*(v.h/450.)**2
        self.samples.append((uv, uv0, light, blur))

    def expose(self):
        if not self.samples:
            return
        v = self.v
        p, q, light, blur = map(np.concatenate, zip(*self.samples))
        delta = q-p
        max_span = max(4., v.h*.045)
        delta *= np.minimum(1., max_span/np.maximum(1., np.linalg.norm(delta[:,:2], axis=1)))[:,None]
        count = min(14, max(3, int(np.linalg.norm(delta[:,:2], axis=1).max())+2))
        # Integrate a centred shutter.  Bilinear footprints avoid one-pixel
        # stepping on moving details at 700 px wide.
        uv = p[:,None,:]+delta[:,None,:]*np.linspace(-.5,.5,count,dtype='f')[None,:,None]
        x, y, depth = np.moveaxis(uv, -1, 0)
        # Filter the comparison result rather than interpolating the Z buffer.
        # This keeps out-of-focus flecks from popping at an armor silhouette.
        sx = np.clip(x-.5,0.,v.w-1.)
        sy = np.clip(y-.5,0.,v.h-1.)
        xx, yy = sx.astype('i'), sy.astype('i')
        fx, fy = sx-xx, sy-yy
        visible = np.zeros_like(depth)
        for i,wx in ((xx,1.-fx),(np.minimum(xx+1,v.w-1),fx)):
            for j,wy in ((yy,1.-fy),(np.minimum(yy+1,v.h-1),fy)):
                visible += soft((v.d[j,i]-depth+1.45)/2.6)*wx*wy
        light = visible*(light[:,None]/count)
        for b in range(4):
            weights = np.maximum(0., 1.-np.abs(blur-b))
            select = weights>.0001
            if not select.any():
                continue
            a = light[select]*weights[select,None]
            # First band retains crisp specular flecks at delivery resolution.
            scale = (1, 2, 4, 8)[b]
            h, w = max(4, v.h//scale), max(4, v.w//scale)
            X = x[select]*(w/v.w)-.5
            Y = y[select]*(h/v.h)-.5
            ix, iy = np.floor(X).astype('i'), np.floor(Y).astype('i')
            dx, dy = X-ix, Y-iy
            m = np.zeros((h+10, w+10), 'f')
            valid = (ix>=-5)&(ix<w+4)&(iy>=-5)&(iy<h+4)&(a>0)
            if not valid.any():
                continue
            i, j, dx, dy = ix[valid]+5, iy[valid]+5, dx[valid], dy[valid]
            a = a[valid]*(w*h/(v.w*v.h))
            for ox, wx in ((0, 1.-dx), (1, dx)):
                for oy, wy in ((0, 1.-dy), (1, dy)):
                    np.add.at(m, (j+oy,i+ox), a*wx*wy)
            sigma = max(.49, (.36, .52, .69, .89)[b]*v.h/450.)
            m = cv2.GaussianBlur(m, (0,0), sigma)[5:-5,5:-5]
            if scale>1:
                m = cv2.resize(m, (v.w, v.h), interpolation=cv2.INTER_LINEAR)
            np.minimum(m, 13., out=m)
            tint(v.c, m, ((.29,.77,1.), (.115,.56,1.), ICE, DEEP)[b])


def _chain_tangents(nodes, edges):
    """Reconstruct exact link axes from the two rig samples per link.

    Let U[j] be the half-link vector. Adjacent links share a hinge, hence
    U[j] = C[j]-C[j-1]-U[j-1] = B[j]+(-1)^j U[0]. Dotting it with each
    measured bevel displacement, and differencing squared lengths, leaves
    a small linear solve for U[0]. This also fixes the outermost link, where
    centered finite differences slide visibly across the tapered tip.
    """
    if any(n is None for n in nodes+edges):
        return None
    c = np.array(nodes,dtype='d')
    e = np.array(edges,dtype='d')-c
    length = np.array([28.28]*8+[65.35])
    along = np.array([3.73]*8+[-29.05])
    sign = np.array([1.,-1.]*4+[1.])
    b = np.zeros_like(c)
    for j in range(1,9):
        b[j] = c[j]-c[j-1]-b[j-1]
    m = np.vstack((e,b[1:]))
    fold = sign*(length*along-(e*b).sum(1))
    joint = .5*sign*(length**2-length[0]**2-(b*b).sum(1))
    scale = np.maximum(.001,np.linalg.norm(m,axis=1))
    u,_,rank,_ = np.linalg.lstsq(m/scale[:,None],np.r_[fold,joint[1:]]/scale,rcond=.0001)
    vec = b+sign[:,None]*u
    if rank!=3 or np.max(np.abs(np.linalg.norm(vec,axis=1)-length))>.04:
        return None
    return un(vec).astype('f')


def _tail_nodes(v, side):
    nodes = [v.axes.get('tail'+side+str(j)) for j in range(9)]
    edges = [v.axes.get('tailEdge'+side+str(j)) for j in range(9)]
    axes = _chain_tangents(nodes,edges)
    for j, center in enumerate(nodes):
        if center is None:
            continue
        a = nodes[j-1] if j else None
        b = nodes[j+1] if j<8 else None
        if a is None and b is None:
            continue
        tangent = un((center if b is None else b)-(center if a is None else a))
        edge = edges[j]
        # Constrain the measured tangent by the exact known local displacement
        # from the center sample to the +Y crystal fold on each hinged link.
        along, bevel = (-29.05, 9.62) if j==8 else (3.73, 8.14)
        if axes is not None:
            tangent = axes[j]
            normal = un(edge-center-along*tangent)
        elif edge is not None and np.linalg.norm(edge-center)>1.:
            d = un(edge-center)
            r = max(.001, (bevel**2+along**2)**.5)
            tangent = un((along/r)*d+(bevel/r)*un(tangent-(tangent@d)*d))
            normal = un(edge-center-along*tangent)
        else:
            normal = un(np.cross(tangent, v.root[:3,0]))
        side_axis = un(np.cross(tangent, normal))
        yield j, center+along*tangent, tangent, normal, side_axis, bevel


def _tip_spine(v, head, end):
    """Fit the taper to its visible depth profile, including pilot rails.

    Sparse interpolated pilot anchors can miss the point by a few dozen pixels
    between key poses. Search only across the projected final link and inside
    its depth slab. The thin end is estimated from the last several slices,
    not from a single potentially noisy foreground pixel.
    """
    h,p = _project(v,[head,end])
    if min(h[2],p[2])<15.:
        return None
    vector = p[:2]-h[:2]
    length = np.linalg.norm(vector)
    if length<9. or length>v.h*2.:
        return None
    normal = f32(-vector[1],vector[0])
    longitudinal = np.linspace(-.13,1.27,190,dtype='f')[:,None]
    cross = np.linspace(-.405,.405,147,dtype='f')[None,:]
    x = h[0]+longitudinal*vector[0]+cross*normal[0]
    y = h[1]+longitudinal*vector[1]+cross*normal[1]
    d = v.d[np.clip(y,0,v.h-1).astype('i'),np.clip(x,0,v.w-1).astype('i')]
    predicted = h[2]+longitudinal*(p[2]-h[2])
    mask = (x>=0)&(x<v.w)&(y>=0)&(y<v.h)&(np.abs(d-predicted)<.18*predicted+12.)
    width = mask.sum(1)
    visible = np.flatnonzero(width>=2)
    if len(visible)<52:
        return None
    tip = float(longitudinal[visible[-1],0])+.009
    if not .60<tip<1.25:
        return None
    points = []
    for u in (.01,.26,.49,.72,.905,.964):
        select = np.abs(longitudinal[:,0]-u*tip)<.027
        m = mask&select[:,None]
        if m.sum()<5:
            return None
        # Fit the center of each section in the depth image, then return
        # to the same 3D unit system as the other anchors.
        x0 = np.median(x[m])
        y0 = np.median(y[m])
        z0 = np.percentile(d[m],28.)
        ray = v.rot@f32((x0-.5*v.w)/v.f,(.5*v.h-y0)/v.f,-1.)
        points.append(v.cam+ray*(float(z0)-.85))
    return np.array(points,dtype='f')


def _tip_charge(v, dust, frame, base, axis, normal, level):
    if not 1240.<frame<1264. or level<.001:
        return
    head, end = base+9.62*normal, base+90.*axis+.78*normal
    spine = _tip_spine(v,head,end)
    if spine is None:
        return
    # The glow travels under the slit first, then *stays inside* the point.
    # A second, narrower pulse feeds the held charge from behind.
    fade = level*sm(1240.,1246.,frame)
    travel = sm(1241.,1251.,frame)*4.48
    j = int(travel)
    centre = spine[j]+(spine[j+1]-spine[j])*(travel-j)
    wave = .72+.15*np.cos((frame-1254.)*.77)+.34*gauss(frame,1260.,1.4)
    hold = sm(1245.,1252.,frame)
    energy = fade*(.5+hold*wave)
    _thread(v, np.vstack((spine[:j+1],centre)), fade*(.93-.61*hold), 1.37, ICE, True)
    _bounce(v,centre,18.,energy*.72)
    _light(v,centre,7.8,.42*energy,DEEP,4.)
    _light(v,centre,3.65,1.67*energy,ICE,3.)
    _light(v,centre,1.77,6.15*energy,(.67,.95,1.),2.1)
    feeding = sm(1248.,1261.,frame)
    if feeding>.001:
        pos = spine[0]+(spine[4]-spine[0])*feeding
        _light(v,pos,3.75,.49*fade*np.sin(pi*feeding),ICE,4.5)
    # Fine fragments curve in from the root and collapse onto the lit
    # corner. Convergence keeps the tip from reading as an outgoing shot.
    a = _seeds(2285,330)
    dt = frame-1242.-a[:,0]*19.
    life = 6.7+10.5*a[:,1]
    live = soft(dt/3.)*soft((life-dt)/3.)
    basis = _sphere(a[:,2:])-.74*axis
    def gather(t):
        radius = 2.+(14.+27.*a[:,4:5])*np.clip(1.-t[:,None]/life[:,None],0.,1.)**1.38
        return centre+radius*basis
    flux = fade*live*(.72+14.*a[:,5]**5)*(.46+.54*np.cos(.39*frame+7.*a[:,7])**4)
    dust.add(gather(dt),gather(dt-.31),flux)


def _tails(v, dust, f, gain, start=1203., pace=5.06, delay=9.):
    if gain < .0001:
        return
    for side in 'LR':
        clock = f-start-(delay if side!=LEAD else 0.)
        for j, base, t, n, x, h in _tail_nodes(v,side):
            age = clock-pace*j
            if not -12.<age<33.:
                continue
            pulse = (gauss(age,-.35,1.95)+.37*gauss(age,3.8,4.7)
                     +.12*gauss(age,13.,6.1))*gain
            terminal = j==8 and side==LEAD and start==1203.
            if terminal:
                oriented = n if n@un(v.cam-base)>=0. else -n
                _tip_charge(v,dust,f,base,t,oriented,2.**TAIL)
            _bounce(v, base, 25., 1.45*pulse)
            if pulse>.001:
                # Both actual folds, never an interpolated line floating
                # between two neighboring links. One face self-occludes.
                for sign in (-1., 1.):
                    face = n*sign
                    front = sm(-.23,.44,face@un(v.cam-base))
                    if front<.001:
                        continue
                    head = base+face*h
                    e = front*pulse
                    _light(v, head, 3.7, .55*e, ICE, 3.)
                    if j<8:
                        w = base+face*5.59-7.11*t
                        _thread(v,[w-12.45*x, head, w+12.45*x], 2.25*e, 1.48, surface=True)
                    elif not terminal:
                        travel = sm(-2.,8.,age)
                        end = base+90.*t+.78*face
                        p = (1.-travel)*head+travel*end
                        _thread(v,[head,p], 1.4*e, 1.55, surface=True)
                        _light(v,p,3.8,.91*e,ARC,3.)
                        _bounce(v,p,16.,1.1*e)
            opening = j<3 and start==1203. and side==LEAD
            if (-8. if opening else -4.)<age<24.:
                a = _seeds(2100+j+(side=='R')*20,112 if opening else 56)
                age0 = age+(6. if opening else 2.)-5.4*a[:,0]
                life = soft(age0/2.)*soft((9.+11.*a[:,1]-age0)/7.)
                sign = np.where(a[:,2:3]>.5,1.,-1.).astype('f')
                local = (2.*a[:,3:4]-1.)*12.
                origin = base+(h-.21*np.abs(local))*sign*n+local*x-.56*np.abs(local)*t
                velocity = (1.2+4.8*a[:,4:5])*(sign*n+.41*_sphere(a[:,5:]))
                velocity += (2.3+3.*a[:,7:8])*t
                p = origin+velocity*age0[:,None]
                flux = life*gain*(.43+9.5*a[:,8]**5)*(.5+.5*np.cos(9.*a[:,9]+age*.52)**4)
                if opening:
                    flux *= 1.67
                dust.add(p,p-.29*velocity,flux)


def _palm(v, dust, f, gain):
    if gain<.0001:
        return
    a = v.axes
    palm = a.get('palmL', a.get('handL',a.get('wristL')))
    if palm is None:
        return
    wrist = a.get('wristL',palm)
    face = a.get('palmFaceL')
    tips = [a[k] for k in ('fingerL0','fingerL1','fingerL2','fingerL3','thumbL') if k in a]
    charge = gate(f,1269.,1296.,1318.,CRUSH+1.4)
    snap = gauss(f,CRUSH,.97)
    age = f-CRUSH
    if face is not None:
        n = un(face-palm)
    else:
        n = un(.58*un(v.cam-palm)+.42*un(palm-wrist))
        face = palm+14.*n
    x, y = _frame(n, palm-wrist if np.linalg.norm(palm-wrist)>1. else v.root[:3,2])
    grasp = sm(1305.,CRUSH,f)
    centre = face+(4.-9.*grasp)*n
    if tips:
        centre = .77*centre+.23*np.mean(tips,axis=0)
    pressure = (.23+1.16*grasp)*charge+1.28*snap
    _bounce(v,palm,32.,gain*(.61*charge+pressure))
    _light(v,centre,6.5-2.7*grasp,gain*(.088*charge+.47*pressure),ICE,2.)
    _light(v,centre,1.5,gain*pressure*2.3,ARC,.9)
    # From the thumb across the open palm. Short, tapering, edge-lit
    # filaments bridge the changing distance to the knuckles before overload.
    u = np.linspace(0.,1.,25,dtype='f')[:,None]
    for j, tip in enumerate(tips):
        pulse = gate(f,1280.+3.*j,1288.+3.*j,1316.-.85*j,CRUSH+.25)
        pulse *= .53+.51*np.cos(.28*f+2.37*j)**4
        _bounce(v, tip, 7.8, gain*(.46*pulse+.92*snap))
        if pulse>.002:
            for k in (0,1):
                phase = f*.135+j*1.3+k*1.77
                wobble = np.sin(u*pi)*(1.-.71*grasp)
                line = tip*(1.-u)+u*centre
                line += wobble*(x*(2.4*np.cos(u*5.+phase)+.58*np.sin(phase*2.7+u*23.))
                                +y*(3.1*np.sin(phase*1.2+u*6.)+.4*np.sin(u*32.+phase))
                                +n*(2.+k*.7))
                _thread(v,line,gain*pulse*(.82 if k==0 else .34),.2,ICE if k else ARC)
    if charge>.0001:
        a = _seeds(3601,1050)
        born = 1266.+47.*a[:,2]
        life = 11.+19.*a[:,3]
        period = (f-born)/life
        active = soft(period*4.)*soft((1.-period)*6.)
        z = (a[:,1:2]*2.-1.)*.73
        def advect(dt):
            s = np.clip(period[:,None]+dt/life[:,None],0.,1.)
            phase = TAU*a[:,:1]+s*s*(1.6+1.35*a[:,8:9])
            r = 2.+(1.-s)**1.33*(50.+81.*a[:,4:5])
            return centre+r*(np.cos(phase)*x+np.sin(phase)*y+z*n)
        flux = active*gain*(.74+17.*a[:,5]**7)*charge*(.28+.72*np.sin(f*.32+17.*a[:,6])**4)
        dust.add(advect(0.),advect(-.22),flux)
    if age>-.5:
        a = _seeds(3602,450)
        dt = age-2.25*a[:,2]+.47
        flick = soft(dt/1.17)*soft((5.+12.*a[:,3]-dt)/6.)
        direction = _sphere(a)+.24*n
        speed = (.86+7.*a[:,4:5]**1.72)
        velocity = direction*speed
        p = centre+velocity*(dt[:,None]+.78)
        flux = flick*gain*(.86+17.*a[:,5]**5)*(.46+.54*np.cos(16.*a[:,6]+.48*f)**6)
        dust.add(p,p-.37*velocity,flux)


@lru_cache(1)
def _turbulence():
    out = np.zeros((512,512),'f')
    rng = np.random.default_rng(102213)
    for scale, amp in ((8,.48),(16,.34),(32,.19),(64,.11),(128,.06)):
        a = rng.standard_normal((scale,scale),dtype='f')
        out += amp*cv2.resize(a,(512,512),interpolation=cv2.INTER_CUBIC)
    return out


def _vent(v, dust, frame, emit, origin, axis, out, tag, gain, port=False):
    """A short blow-off; low-frequency advected condensate plus ice specks."""
    age = frame-emit
    if not -4.<age<32. or gain<.001:
        return
    swirl = un(np.cross(axis,out))
    if swirl@v.root[:3,1]<0.:
        swirl = -swirl
    jet = un(axis+.08*out+.09*swirl) if port else un(.52*axis+.36*out+.44*swirl)
    for j in range(4):
        t = age+2.-2.63*j
        envelope = gate(t,0.,3.7,6.,21.+j)*gain
        if envelope < .0001:
            continue
        r = (6.+1.82*t) if port else (8.+2.18*t)
        pos = origin+(3.+5.5*t)*jet+(j-1.5)*(.91*t+1.)*out
        patch = _patch(v, pos, r, 2.25)
        if patch is None:
            continue
        region, x, y, d = patch
        # Coordinates travel with each puff. Low frequencies roll outward
        # while the smaller structures lag behind the gas front.
        u = x*(41.+1.22*t)+109.+j*82.+tag%73
        w = y*(49.+.88*t)+194.+j*57.-t*2.55
        grid_u = np.broadcast_to(u,(len(y),x.shape[1]))
        grid_v = np.broadcast_to(w,grid_u.shape)
        fractal = cv2.remap(_turbulence(),grid_u,grid_v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        density = soft(.39+.76*fractal)*np.exp(-1.51*(x*x+y*y))
        density *= soft((v.d[region]-d)/r+.67)
        tint(v.c[region], (.16 if port else .135)*density*envelope, (.18,.57,1.))
    a = _seeds(tag, 197)
    t = age+2.-a[:,0]*8.1
    live = soft(t/1.85)*soft((8.+14.*a[:,1]-t)/5.5)
    velocity = jet*(3.85+5.*a[:,2:3])+_sphere(a[:,3:])*(.8+3.8*a[:,5:6])
    p = origin+t[:,None]*velocity+3.*_sphere(a[:,6:])
    flux = gain*(.49+9.8*a[:,7]**4)*live*(.49+.51*np.cos(a[:,9]*8.+.33*age)**6)
    dust.add(p,p-.29*velocity,flux,.13)


def _cooling(v,dust,f,emit,side,out,gain):
    """Condensation on the visible lower exhaust bell, not a thrust plume."""
    index = 2 if side=='L' else 5
    jets = v.m.get('jets',())
    energy = gain*gate(f,emit-5.,emit+.5,emit+7.,emit+20.)
    if len(jets)<=index or energy<.0001:
        return
    socket,axis,_ = jets[index]
    pos = np.asarray(socket,'f')
    axis = un(np.asarray(axis,'f'))
    x,y,z = _project(v,pos)
    if z<4. or x<2. or x>=v.w-2 or y<2. or y>=v.h-2:
        return
    # Some exports sample the back of the housing. Reproject to the first
    # visible face of the bell without punching through an occluding panel.
    px,py = int(x),int(y)
    r = max(1,int(3.*v.f/z))
    region = v.d[max(0,py-r):py+r+1,max(0,px-r):px+r+1]
    dz = float(z)-float(np.median(region))
    visible = sm(-21.,-8.,dz)*(1.-sm(36.,52.,dz))
    if visible<.001:
        return
    pos = pos+(v.cam-pos)*((max(0.,dz)+1.8)/z)
    pulse = visible*energy*gauss(f,emit+2.1,2.73)
    _bounce(v,pos,22.,.65*pulse)
    _light(v,pos,8.,1.32*pulse,ICE,4.5)
    _light(v,pos,3.,1.87*pulse,ARC,3.)
    _vent(v,dust,f,emit+1.7,pos,axis,out,499+index,
          energy*visible*(.69 if side=='L' else 1.13),True)


def _wings(v, dust, frame, gain):
    if gain<.0001:
        return
    a = v.axes
    for j, side in enumerate((LEAD, 'R' if LEAD=='L' else 'L')):
        pivot = a.get('wingRoot'+side,a.get('wing'+side))
        if pivot is None:
            continue
        edge = a.get('wingOuter'+side)
        head = a.get('wingTip'+side)
        out = un(edge-pivot) if edge is not None else v.root[:3,0]*(1.-2.*j)
        axis = un(head-pivot) if head is not None else v.root[:3,2]
        emit = 1351.+28.*j
        edge = pivot+out*47. if edge is None else edge
        head = pivot+axis*54. if head is None else head
        age = frame-emit
        wave = gate(age,-15.,-8.,7.,16.)*gain
        travel = sm(-13.,9.,age)
        # From the lower panel past the actuator and around the outside
        # chevron. Only pre-existing blue glass and its reflections respond.
        path = pivot+(202.*travel-151.)*axis+out*34.*np.sin(pi*travel)
        # The key already skims the nearer blue-painted wing. Restrict the
        # overlapping light fields so the small stepped plates keep relief.
        trim = .59 if side=='L' else .87
        _bounce(v,path,43.,1.20*wave*trim,1.24)
        _bounce(v,pivot,42.,gain*trim*(.21+gauss(age,-3.,4.)))
        _bounce(v,edge,39.,gain*trim*(.17+gauss(age,-1.,3.9)))
        _bounce(v,head,31.,gain*trim*gauss(age,3.,3.2))
        _vent(v,dust,frame,emit,edge,out,axis,487+j,gain*(1.13+.57*j))
        _vent(v,dust,frame,emit+2.,head,axis,out,493+j,(.81+.31*j)*gain)
        _cooling(v,dust,frame,emit,side,out,gain)
    _tails(v,dust,frame,gain*.56,1351.,3.42,24.)


def _burst(v, dust, f, gain, hero=False):
    """Ballistic shards, laid in lateral fans rooted behind the shoulders."""
    a = v.axes
    if 'core' not in a or gain<.0001:
        return
    pivot = a['core']
    vertical = un(pivot-a['belt']) if 'belt' in a else v.root[:3,2]
    span = un(a['shoulderL']-a['shoulderR']) if 'shoulderL' in a and 'shoulderR' in a else v.root[:3,0]
    depth = un(np.cross(vertical,span))
    count = 980 if hero else 1770
    b = _seeds(7132 if hero else 7100,count)
    side = np.where(b[:,0:1]>.5,1.,-1.).astype('f')
    dt = f-(1419. if hero else 1154.)-b[:,1]*(22. if hero else 13.)
    live = soft(dt/4.55)*soft(((58. if hero else 32.)+19.*b[:,2]-dt)/15.)
    spray = _sphere(b[:,3:])
    slope = (b[:,5:6]-.52)*.79
    drift = span*side+depth*(b[:,6:7]-.54)*1.9+vertical*(slope+.38)
    direction = un(drift+spray*(.25+.77*b[:,7:8]**4))
    velocity = direction*(4.5+18.*b[:,8:9]**2.2)
    source = pivot+span*side*(90.+85.*b[:,9:10])+vertical*(163.*b[:,10:11]-89.)+depth*73.
    p = source+velocity*dt[:,None]+35.*spray
    # The facets rotate relative to the sun instead of blinking with frame number.
    glint = (.117+.89*np.sin(b[:,11]*TAU+dt*(.083+.18*b[:,0]))**8)
    flux = live*gain*glint*(.73+26.*b[:,3]**7)
    uv = v.proj(p)
    # With a side-on angle many outward trajectories can project on top
    # of the head. Let these facets catch only the faint, reflected light.
    for key, radius, minimum in (('face',69.,.11), ('core',74.,.28)):
        if key in a:
            point = _project(v,a[key])
            if point[2] > 0.:
                dist = np.linalg.norm(uv[:,:2]-point[:2],axis=1)*point[2]/v.f
                flux *= minimum+(1.-minimum)*soft((dist-radius*.57)/radius)
    dust.add(p,p-.32*velocity,flux)


def _lightfront(v, f, gain, hero=False):
    """A broken light front in the vacuum behind the airframe.

    Work in transverse world distances on a low-resolution ray bundle. Each
    sightline samples a broad warped luminous sheet behind the shoulder line.
    Its profile varies in altitude, width, spectral order and propagation time.
    Z-tested before the optical bloom, so the suit retains its dark silhouette.
    """
    p = v.axes.get('core')
    if p is None or gain<.0005:
        return
    diff = p-v.cam
    if -diff@v.rot[:,2]<60.:
        return
    axis = un(diff)
    long_side = v.root[:3,0]
    if 'shoulderL' in v.axes and 'shoulderR' in v.axes:
        long_side = un(v.axes['shoulderL']-v.axes['shoulderR'])
    up = v.root[:3,2]
    # Fix the waves to the suit's projected up vector rather than screen Y.
    tangent = np.cross(axis, up)
    tangent = un(tangent+.08*long_side+.23*v.rot[:,0])
    vertical = un(np.cross(tangent, axis))
    h = min(v.h,384)
    w = round(h*v.w/v.h)
    rays = v.rays(h,w)
    s = np.linalg.norm(diff)
    behind = s+(295. if hero else 124.)
    t = behind/np.maximum(.16,rays@axis)
    x = t*(rays@tangent)
    y = t*(rays@vertical)
    age = f-(1415. if hero else 1152.)
    z = cv2.resize(v.d,(w,h),interpolation=cv2.INTER_NEAREST)
    ok = soft((z-t*(-rays@v.rot[:,2])+64.)/128.)
    # Large scales are advected in world coordinates. Wrinkles vary smoothly
    # with incidence and phase to avoid a flat circular ripple.
    a = np.abs(x)
    if hero:
        u = x+39.*np.sin(.0031*y+.025*age)
        center = 68.+(age-18.)*7.6-.00044*u*u+.126*u
        center += 54.*np.sin(u*.00274+.051*age)
        d = y-center
        envelope = (.13+.87*soft((a-23.)/316.))*np.exp(-((a-460.)/680.)**2)
        envelope *= .42+.58*np.cos(x*.0031+y*.0027+.017*age)**2
        width = 28.+43.*(.5+.5*np.sin(x*.0055-.08*age))
    else:
        center = (.32*a+.09*x-84.-.00024*a*a)+age*5.7
        d = y-center
        envelope = soft((a-39.)/164.)*np.exp(-((a-age*12.-120.)/287.)**2)
        envelope *= .54+.46*(.5+.5*np.cos(a*.0062-.077*age))
        width = 51.+48.*(.5+.5*np.sin(.0087*x))
    noise = cv2.remap(_turbulence(),177.+x*.148-age*1.64,239.+y*.136+age*.61,
                      cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    turbulence = soft(.52+noise*.51)
    d = d+(noise*15.+8.*np.sin(x*.019+.046*age))
    light = ok*envelope*gain
    mist = np.exp(-((d+61.)/(width*2.32))**2)*(.22+.78*turbulence)
    fringe = np.exp(-(d/width)**2)*(.12+.88*turbulence)
    layer = (light*(.073*mist+.092*fringe))[:,:,None]*f32(*DEEP)
    if hero:
        # A sparse violet fringe on the dispersive side and the cold inner wall.
        veil = light*(.48+.52*turbulence)*(.45+.55*np.sin(x*.009+y*.005-.021*age)**4)
        layer += (.066*veil*np.exp(-((d-31.)/.74/width)**2))[:,:,None]*f32(.42,.14,1.)
        layer += (.114*veil*np.exp(-((d+8.)/.44/width)**2))[:,:,None]*f32(.081,.71,1.)
    else:
        # Opacity variations of the wake are stretched along ballistic
        # trajectories. Irregular apertures avoid evenly spaced stripes.
        slope = (y+42.-.08*x-.74*age)/(a+128.)
        angular = cv2.remap(_turbulence(),176.+x*.049-1.21*age,251.+slope*535.,
                            cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        shafts = soft(.42+.74*angular)**2
        layer += (.102*light*shafts*mist)[:,:,None]*f32(.095,.585,1.)
    if v.h!=h:
        # Working one channel at a time avoids a second full RGB plate.
        for c in range(3):
            v.c[:,:,c] += cv2.resize(layer[:,:,c],(v.w,v.h),interpolation=cv2.INTER_LINEAR)
    else:
        v.c += layer


def before(v):
    """Apply once to a Gate after the background, before develop.bloom(v)."""
    f = v.s*24.
    if not 1140.<f<1497. or not v.axes:
        return
    dust = _Dust(v)
    if f<1211.:
        level = 2.**RELEASE*gate(f,1140.,1157.,1182.,1211.)
        for key, when in (('wingOuterR',1146.), ('wingOuterL',1148.), ('wingTipL',1153.),
                          ('core',1158.), ('wingRootL',1162.), ('wingRootR',1164.)):
            if key in v.axes:
                _bounce(v,v.axes[key],34. if when<1157 else 65.,
                        level*(gauss(f,when,3.8)+.26*gauss(f,when+6.,9.)))
        _lightfront(v,f,level*gate(f,1151.,1164.,1175.,1205.))
        _burst(v,dust,f,level)
    if 1189.<f<1264.:
        _tails(v,dust,f,2.**TAIL*gate(f,1189.,1205.,1255.,1271.))
    if 1264.<f<1338.:
        _palm(v,dust,f,2.**PALM*gate(f,1264.,1284.,1326.,1338.))
    if 1333.<f<1418.:
        _wings(v,dust,f,2.**WINGS*gate(f,1333.,1347.,1393.,1418.))
    if f>1408.:
        level = 2.**SKY*gate(f,1408.,1439.,1447.,1497.)
        peak = gauss(f,1443.,7.7)
        _lightfront(v,f,level*(.68+.56*peak),True)
        _burst(v,dust,f,level*.68,True)
        for key in ('wingRootL','wingRootR','chestLightR','chestLightL'):
            if key in v.axes:
                _bounce(v,v.axes[key],75.,level*(.17+.35*peak))
    dust.expose()
