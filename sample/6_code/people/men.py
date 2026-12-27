"""Who is on the island base and what they do, in metres round the foot of the headquarters and in world seconds. Used by isle.py.
The alarm starts, the launcher's crew runs to its cabin, everybody takes cover far away from the target; when the bomb falls nobody is near the building."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, numpy as np
from mathutils import Matrix, Vector
import mission as X, yard, army_kit as A, army_tank as K, soldiers as S
from mission import W, TX, TZ
from meshkit import Geo
rad = math.radians; w_ = lambda m: float(W(m)); GX, GY = yard.GUNS[0]
WALLS = [(-113.8, -88.8, 37, 5.6, 7), (-173.5, 59, -19, 5.2, 6), (-171.5, -43.4, 14, 5.2, 6), (-189.5, 8, -3, 5.2, 6)]          # low walls of sandbags: middle, direction to the target, length, rows
def foot(floor):
    """height of what one stands on"""
    def f(x, y):
        z = float(np.ravel(floor(np.array([x+TX]), np.array([y])))[0])-TZ
        for i, (_, cx, cy, l, w, a, mat) in enumerate(yard.ROADS):
            c, s = math.cos(rad(a)), math.sin(rad(a)); u, v = (x-cx)*c+(y-cy)*s, -(x-cx)*s+(y-cy)*c
            if mat and abs(u) < l/2 and abs(v) < w/2: z = max(z, (.035+.0045*i if mat == 'c_slab' else .10-.006*i)+.05*(1-2*abs(v)/w))
        return z
    return f
def behind(k, along, back=.80):
    x, y, a, _, _ = WALLS[k]; c, s = math.cos(rad(a)), math.sin(rad(a)); return x-c*back-s*along, y-s*back+c*along
def run(t0, p, q, clip, h=None, **o):
    """starts at t0 from p, arrives at q after the time a loaded soldier needs"""
    t1 = t0+math.dist(p, q)/4.6+1.15; return [(t0, *p, 'run'), (t1, *q, clip, h, *([o] if o else []))]
def people(a, b):
    """(name, kit, seed, detail, way) of everybody who matters between the mission seconds a and b"""
    P = []; add = lambda name, kit, seed, detail, way: P.append((name, kit, seed, detail, way)); on = lambda m0, m1: a < m1 and b > m0; home = lambda x, y: math.atan2(-y, -x)
    if on(20.4, 24.2):
        add('crew0', 'gunner', 3, 1, run(19.7, (GX-1, GY+5.8), (GX+28.2, GY+9.8), 'ready')); add('crew1', 'tanker', 8, 1, run(20.55, (GX+3.5, GY+6.6), (GX+27.6, GY+11.4), 'ready')); add('crew2', 'rifle', 11, 2, run(20.95, (GX-10.6, GY-2.6), (GX-9.8, GY+18), 'aim', math.pi))
        add('chief', 'officer', 4, 2, [(17., GX-7.2, GY+11.2, 'shout', 2.95)]); add('caller', 'radio', 7, 2, [(17., GX-9.4, GY+12.9, 'radio', 2.6)]); add('load0', 'rifle', 12, 1, [(17., GX+12.4, GY-14.2, 'guard', 2.4), (21.9, GX+12.4, GY-14.2, 'aim', 3.0)]); add('load1', 'tanker', 13, 1, [(17., GX+9.8, GY-13.4, 'ready', 2.9)]); add('box0', 'gunner', 14, 1, [(17., GX+6.2, GY-13.2, 'kneel', 2.6)])
        add('net0', 'rifle', 15, 0, [(17., GX+26, GY+16.5, 'aim', 3.0)])
    if on(4.6, 6.2) or on(20.4, 48):
        for i, (x, y, h) in enumerate(((-206, -26, 2.9), (-208, 193, 2.6), (243, 193, .4), (243, -198, -.5), (-208, -198, -2.6), (18, -198, -1.6), (243, 20, 0.))): add('tower%d' % i, 'rifle', 20+i, 0, [(3., x+1.05*math.cos(h), y+1.05*math.sin(h), 7.36, 'guard', h), (21.5+.2*i, x+1.05*math.cos(h), y+1.05*math.sin(h), 7.36, 'peek' if i % 2 else 'aim', math.pi*.98)])
        add('gate0', 'rifle', 30, 0, [(3., -208.5, -45.2, 'guard', math.pi), (22., -208.5, -45.2, 'aim', math.pi)]); add('gate1', 'rifle', 31, 0, [(3., -205.4, -34.6, 'guard', 2.8)])
    if on(4.6, 6.2):          # before the alarm: what the pilot sees through the infrared eye
        t = w_(5.4); go = lambda name, kit, seed, x, y, a, s=0.: add(name, kit, seed, 1, [(t-6+s, x-7.2*math.cos(rad(a)), y-7.2*math.sin(rad(a)), 'walk'), (t+6+s, x+7.2*math.cos(rad(a)), y+7.2*math.sin(rad(a)), 'guard', rad(a))])
        for i in range(4): go('file%d' % i, ('officer', 'rifle', 'radio', 'rifle')[i], 70+i, -33.5+.25*(i % 2), -20-2.7*i, 90, .13*i)
        go('post0', 'rifle', 75, -47, 24, -90); go('post1', 'tanker', 76, -70, -8, 8, .4); go('post2', 'rifle', 77, -26, 38, 178, -.3); go('post3', 'gunner', 78, -84, 30, -60, .2)
        for i, (x, y, kit, clip, h) in enumerate(((-52.6, 12.4, 'officer', 'shout', .7), (-51.2, 13.6, 'tanker', 'guard', -2.4), (-53.2, 14.3, 'radio', 'radio', -.8), (-57.6, 41.2, 'gunner', 'ready', 2.9), (-59.0, 39.8, 'rifle', 'kneel', 1.7), (-41.5, -9.6, 'rifle', 'guard', 2.8), (-43.0, -9.0, 'rifle', 'guard', -.3), (-85.0, -53.6, 'tanker', 'ready', -1.9), (-91.6, -53.9, 'tanker', 'guard', -.9))): add('work%d' % i, kit, 80+i, 1, [(t-9, x, y, clip, h)])
    if on(31.5, 48):
        e = w_(X.BLAST)-.35          # everybody is in cover before the bomb falls
        for i in range(3): q = behind(1, 1.5-1.5*i); p = (-137.5+2.4*i, 71.5-1.7*i); add('park%d' % i, 'rifle', 40+i, 0, run(e-math.dist(p, q)/4.6-1.15-.12*i, p, q, 'cover', rad(-19)))
        for i in range(3): q = behind(2, 1.5-1.5*i); p = (-134+2.6*i, -46.6-1.3*i); add('road%d' % i, ('rifle', 'radio', 'rifle')[i], 44+i, 0, run(e-math.dist(p, q)/4.6-1.15-.15*i, p, q, 'cover', rad(14)))
        for i in range(3): q = behind(3, 1.5-1.5*i); p = (-152+1.8*i, 14+2.6*i); add('field%d' % i, ('officer', 'rifle', 'tanker')[i], 48+i, 0, run(e-math.dist(p, q)/4.6-1.15-.10*i, p, q, 'cover', rad(-3)))
        t = w_(36.4)
        for i, (al, kit, c0, c1) in enumerate(((-2.05, 'rifle', 'aim', 'peek'), (-.75, 'rifle', 'peek', 'cover'), (.62, 'radio', 'radio', 'cover'), (1.95, 'officer', 'peek', 'peek'))): q = behind(0, al, .74); add('wall%d' % i, kit, 52+i, 2, [(e-12, *q, c0, rad(37)), (t+.2+.05*i, *q, 'cover', rad(37)), (t+2.5+.35*i, *q, c1, rad(37))])
        add('tank0', 'tanker', 60, 1, [(e-12, -93.6, -60.4, 'peek', rad(33)), (t+.1, -93.6, -60.4, 'cover', rad(33))]); add('tank1', 'rifle', 61, 1, [(e-12, -94.3, -58.7, 'cover', rad(32))]); add('lorry0', 'rifle', 62, 1, [(e-12, -133.5, -51.2, 'cover', rad(21))]); add('lorry1', 'rifle', 63, 1, [(e-12, -121.8, -54.0, 'aim', rad(24)), (t+.15, -121.8, -54.0, 'cover', rad(24))])
        x, y = yard.NEST; add('nest0', 'rifle', 64, 1, [(e-12, x+.9, y+1.0, 'aim', rad(37)), (t+.15, x+.9, y+1.0, 'cover', rad(37)), (t+3.1, x+.9, y+1.0, 'peek', rad(37))]); add('nest1', 'gunner', 65, 1, [(e-12, x+1.3, y-.4, 'cover', rad(37))]); add('nest2', 'radio', 66, 1, [(e-12, x-.4, y-.9, 'radio', rad(60))])
    return P
class Men:
    def __init__(s, floor, a, b, flak=()):
        np.seterr(all='ignore'); f = foot(floor); s.ways = {}; M = []
        for i, (x, y, an, l, rows) in enumerate(WALLS):
            g = Geo(); d = rad(an+90); q = [(math.cos(d)*u, math.sin(d)*u) for u in np.linspace(-l/2, l/2, 9)]; A.sandbags(g, q, rows, seed=70+i); A.sandbags(g, [(u+.34*math.cos(rad(an)), v+.34*math.sin(rad(an))) for u, v in q], rows-2, seed=80+i); o = g.obj('Bags%d' % i); o.location = (TX+x, y, TZ+f(x, y)-.03)
        for name, kit, seed, detail, way in people(a, b):
            w = [(q[0], TX+q[1], q[2], TZ+(q[3] if isinstance(q[3], float) else f(q[1], q[2])), *(q[4:] if isinstance(q[3], float) else q[3:])) for q in way]; M.append(dict(name='man_'+name, kit=kit, seed=seed, detail=detail, way=w, last=30.)); s.ways['man_'+name] = w
        t = w_(X.BLAST); s.T = S.Troop(M, shocks=[(t, (TX, 0, TZ+8), 1.)]) if M else None; s.last = {}
        bpy.context.view_layer.update()
        for i, k in enumerate(flak):          # two gunners sit on every gun and turn with it
            for j, Q in enumerate(K.flak_seats(k[None].matrix_world.copy())): q = S.Soldier('crew%d%d' % (i, j), 'gunner', 90+2*i+j, 0); o = q.at('gunner', 2.+j, (0, 0, 0), 0., 0.); p = k['turn']; o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); o.matrix_basis = Q
    def at(s, m, k, far=300.):
        """puts everybody whom the camera can see; the others are left out"""
        if not s.T: return 0
        t = w_(m); e, f, _, z = (q[0] for q in X.camera(m)); lim = math.cos(min(1.5, math.atan(18/z)*1.12+.25)); n = 0
        for q, a, P0, h0, t0 in s.T.men:
            w = s.ways[q.name]; i = max([j for j, v in enumerate(w) if v[0] <= t] or [0]); j = min(i+1, len(w)-1); g = 0. if i == j or t < w[i][0] else (t-w[i][0])/(w[j][0]-w[i][0]) if w[i][4] == 'run' else 0.; p = np.array(w[i][1:4])*(1-g)+np.array(w[j][1:4])*g+[0, 0, 1.]; d = p-e; r = np.linalg.norm(d); see = r*24/max(z, 24.) < far and (d@f > lim*r or r < 6)
            q.ob.hide_render = not see
            if see: q.put(a, min(max(t-t0, 0.), a.t), P0, h0, k, 1/960.); n += 1
        return n
