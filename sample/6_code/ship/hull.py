"""Hull, hangar, flight deck, catwalks, sponsons, stern."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import numpy as np
import math, random
from mathutils import Vector, Matrix
from meshkit import Geo, circle, TAU
from layout import *

def stations():
    X = [156-d for d in (0, .04, .12, .25, .45, .7, 1, 1.4, 1.9, 2.5, 3.2, 4, 5, 6.2, 7.6, 9.2, 11, 13, 15, 17.5, 20)]
    x = 134.0
    while x > -158: X.append(x); x -= 1.6
    X.append(-158.0)
    for s, a, b in DOORS: X += [a, b, a-1.2, b+1.2]
    for p in PORTS: X += [p[1], p[2]]
    out = []
    for x in sorted(set(X), reverse=True):
        if out and out[-1]-x < .03: continue
        out.append(x)
    return out

def hull_frame(side, X, z):
    """position, outward normal and a matrix (local -y out, z up, x forward) on the hull skin"""
    p = lambda X, z: Vector((lambda q: (q[0], side*q[1], z))(half(side, X, z)))
    a, b, c = p(X, z), p(X-.6, z), p(X, z+.6)
    n = (b-a).cross(c-a).normalized()
    if n.y*side < 0: n.negate()
    xa = Vector((0, 0, 1)).cross(n).normalized() if abs(n.z) < .98 else Vector((1, 0, 0))
    m = Matrix((xa, -n, xa.cross(-n))).transposed().to_4x4(); m.translation = a
    return a, n, m

def build_hull():
    g = Geo(); XS = stations()
    for side in (1, -1):
        rows = [[(lambda q: (q[0], side*q[1], z))(half(side, X, z)) for z in ZL] for X in XS]
        def skip(j, i):
            xm, zm = (XS[j]+XS[j+1])/2, (ZL[i]+ZL[i+1])/2
            return any(s == side and a < xm < b and HANGAR[0] < zm < HANGAR[1] for s, a, b in DOORS) \
                or any(s == side and a < xm < b and c < zm < d for s, a, b, c, d in PORTS)
        g.grid(rows, 'hull', skip, flip=side > 0)
    # transom with gallery openings
    zs = [z for z in ZL if z >= -1.5]
    for z0, z1 in zip(ZL, ZL[1:]):
        a, b = half(1, -158, z0), half(1, -158, z1)
        if z0 >= HANGAR[0] and z1 <= HANGAR[1]: continue
        g.add([(a[0], -a[1], z0), (a[0], a[1], z0), (b[0], b[1], z1), (b[0], -b[1], z1)], [(1, 0, 3, 2)], 'hull')
    # recesses behind the side openings
    for s, a, b, c, d in PORTS:
        y1 = min(half(s, x, z)[1] for x in (a, b) for z in (c, d)); yi = y1-4
        P = lambda x, y, z: (x, s*y, z)
        ya0, ya1, yb0, yb1 = half(s, a, c)[1], half(s, a, d)[1], half(s, b, c)[1], half(s, b, d)[1]
        q = [P(a, ya0, c), P(b, yb0, c), P(b, yb1, d), P(a, ya1, d), P(a, yi, c), P(b, yi, c), P(b, yi, d), P(a, yi, d)]
        f = [(4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
        g.add(q, f if s > 0 else [tuple(reversed(k)) for k in f], 'inside')
        g.rail([P(a+.1, y1-.35, c), P(b-.1, y1-.35, c)], 1.1)
        rng = random.Random(int(a*10))
        for k in range(int((b-a)/1.6)):
            x = a+.8+k*1.6; h = rng.uniform(.6, 1.7)
            g.cbox((x, s*(yi+.5), c+h/2), (1.1, .8, h), rng.choice(['haze', 'inside', 'white', 'greydark']))
        for k in range(3): g.cyl(P(a, yi+.15+.2*k, d-.25), P(b, yi+.15+.2*k, d-.25), .07, mat='haze', n=8)
    return g

def build_hangar():
    g = Geo(); z0, z1 = HANGAR; zc = 14.9
    X0, X1, Y = -132, 62, 16.5
    g.box(X0, X1, -Y, Y, z0-.3, z0, 'nonskid'); g.box(X0, X1, -Y, Y, zc, zc+.2, 'inside')
    for s in (1, -1):
        holes = [(a, b, z0, z1) for q, a, b in DOORS if q == s]
        with g.at((0, s*Y, 0), sc=(1, s, 1)):
            g.wall(X0, X1, z0, zc, holes, 'inside', thick=-(20.4-Y), reveal='haze')
    for x in (X0, X1): g.box(x-.1, x+.1, -Y, Y, z0, zc, 'inside')
    for x in range(X0+3, X1, 6):                                      # frames, cable trays, lamps
        g.box(x-.2, x+.2, -Y, Y, zc-.55, zc, 'haze')
        for y in (-Y+.25, Y-.25): g.box(x-.2, x+.2, y-.25, y+.25, z0, zc, 'haze')
        for y in (-11, -3.8, 3.8, 11): g.box(x+1.6, x+4.4, y-.14, y+.14, zc-.42, zc-.34, 'lamp')
    for y in (-14, -13.6, -7, 7, 13.4, 14): g.cyl((X0, y, zc-.75), (X1, y, zc-.75), .11, n=8, mat='white')
    for s, a, b in DOORS:                                             # folded sliding doors and guide columns
        for x in (a+.5, b-.5): g.box(x-.45, x+.45, s*20.45, s*21.3, z0-1.2, 17.6, 'haze')
        g.box(a, b, s*20.2, s*21.0, z1, 16.4, 'haze'); g.box(a-1, b+1, s*20.3, s*21.6, z0-.5, z0, 'haze')
    rng = random.Random(3)
    for k in range(70):                                               # crates, tanks and racks along the sides
        x = rng.uniform(X0+2, X1-3); s = rng.choice((1, -1))
        if any(q == s and a-1.5 < x < b+1.5 for q, a, b in DOORS): continue
        h = rng.uniform(.8, 2.2); g.cbox((x, s*(Y-1.3), z0+h/2), (rng.uniform(1, 2.4), 1.3, h), rng.choice(['haze', 'yellow', 'white', 'greydark', 'green']))
    return g

def deck_plate():
    g = Geo(); P = outline()
    g.prism(P, DZ-.6, DZ, 'edge', top='deck', bot='haze')
    # round-down: the stern lip curves away
    a, b = STBD[-1], PORT[-1]
    rows = []
    for i in range(7):
        t = i/6*1.15; r = 1.7
        rows.append([(a[0]-r*math.sin(t)-.0, a[1], DZ-r*(1-math.cos(t))), (b[0]-r*math.sin(t), b[1], DZ-r*(1-math.cos(t)))])
    g.grid(rows, 'ramp', flip=True)
    g.add([(*a, DZ-.6), (*b, DZ-.6), rows[-1][1], rows[-1][0]], [(0, 1, 2, 3)], 'haze')
    return g

def path(side, x0, x1, step=3.0, off=0.0):
    """points along the deck edge from x0 aft to x1, pushed outboard by off; returns [(point, outward normal)]"""
    line = PORT if side > 0 else STBD
    P = [Vector((x0, edge(side, x0)))]+[Vector(p) for p in line if x1 < p[0] < x0]+[Vector((x1, edge(side, x1)))]
    out = []
    for a, b in zip(P, P[1:]):
        L = (b-a).length
        if L < .01: continue
        n = max(1, round(L/step))
        out += [a.lerp(b, i/n) for i in range(n)]
    out.append(P[-1]); res = []
    for i, p in enumerate(out):
        d = (out[min(i+1, len(out)-1)]-out[max(i-1, 0)]).normalized(); nrm = Vector((-d.y, d.x))
        if nrm.y*side < 0: nrm.negate()
        res.append((p+nrm*off, nrm))
    return res

WALKS = [(1, 158, 91), (1, 88, 67), (1, 61, -100.5), (1, -127, -160), (-1, 158, 88), (-1, 68, 38), (-1, 12, -7), (-1, -33, -87), (-1, -113, -158)]
RAFTS = [(1, 40, 4), (1, -4, -30), (1, -58, -96), (-1, 66, 42), (-1, 11, -6), (-1, -36, -62), (-1, -72, -86), (-1, -115, -140)]

def build_catwalks():
    g, zf = Geo(), DZ-1.75
    rng = random.Random(7)
    for side, a, b in WALKS:
        P = path(side, a, b); W = 1.45
        R = lambda o, z: [(*(p+n*o), z) for p, n in P]
        fl = side < 0
        g.grid([R(.0, zf), R(W, zf)], 'grate', flip=not fl); g.grid([R(.0, zf-.06), R(W, zf-.06)], 'grate', flip=fl)
        g.grid([R(W, zf-.12), R(W, zf+.16)], 'haze', flip=not fl); g.grid([R(W-.03, zf-.12), R(W-.03, zf+.16)], 'haze', flip=fl)
        g.rail(R(W-.02, zf), 1.12, 1.5)
        for k, (o, z, r) in enumerate(((.10, zf+.35, .07), (.12, zf+.62, .05), (.10, zf+.86, .085), (.09, zf+1.12, .035), (.35, zf-.2, .06))):
            g.tube(R(o, z), r, 6, ['haze', 'haze', 'haze2', 'greydark', 'haze'][k])
        g.tube(R(.02, DZ-.05), .09, 6, 'edge')                         # deck-edge coaming
        for i, (p, n) in enumerate(P[:-1]):
            q = P[i+1][0]; m = (p+q)/2; ang = math.atan2(n.y, n.x)
            with g.at((*p, zf), rz=ang):                              # gusset under the walkway
                g.prism([(0, -.05), (W, -.05), (W, .05), (0, .05)], -.28, -.12, 'haze')
                g.add([(0, -.03, -1.5), (W, -.03, -.15), (0, -.03, -.15), (0, .03, -1.5), (W, .03, -.15), (0, .03, -.15)],
                      [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1)], 'haze')
            t = rng.random()
            with g.at((*m, zf), rz=ang):
                if t < .07: g.cbox((.28, 0, .95), (.3, .7, .9), 'red'); g.cyl((.3, .55, .5), (.3, .55, 1.2), .11, mat='red', n=10)
                elif t < .34: g.cbox((.25, 0, .8), (.35, .9, 1.1), 'haze'); g.cbox((.44, .1, .9), (.04, .5, .5), 'greydark')
                elif t < .46: g.cyl((.3, -.5, .8), (.3, .5, .8), .33, mat='greydark', n=14)      # hose reel
                elif t < .55: g.ladder((.25, 0, 0), (.02, 0, 1.75), .5, out=(1, 0, 0))
                elif t < .66: g.cbox((.2, 0, 1.0), (.25, .45, 1.5), 'white')
                elif t < .69: [g.cyl((.3, -.3+.3*k, .05), (.3, -.3+.3*k, 1.3), .12, mat='green', n=10) for k in range(3)]
                g.cyl((-.12, .8, 1.76), (-.12, .8, 1.86), .09, mat='lampedge', n=8)               # deck edge light
    # life-raft canisters: two tiers hung outboard
    for side, a, b in RAFTS:
        P = path(side, a, b, 1.72, 1.95)
        for i, (p, n) in enumerate(P[:-1]):
            if i % 9 == 8: continue
            q = P[i+1][0]; d = (q-p).normalized()
            for z in (DZ-1.95, DZ-1.05):
                c = Vector((*((p+q)/2), z)); u = Vector((*d, 0))
                g.cyl(c-u*.70, c+u*.70, .36, n=14, mat='raft')
                for k in (-.42, 0, .42): g.cyl(c+u*(k-.03), c+u*(k+.03), .385, n=14, mat='greydark')
            for z in (DZ-2.4, DZ-1.5):
                g.box(*sorted((p.x, q.x)), *sorted((p.y-n.y*.5, p.y+n.y*.3)), z, z+.07, 'haze') if abs(d.y) < .1 else None
            g.cyl((*(p-n*.45), DZ-2.5), (*(p-n*.45), DZ-.6), .05, n=6)
    # safety nets
    def net(pts, n, w=1.5, z=DZ-.18):
        n = Vector((*n, 0)).normalized(); A = [Vector((*p, z)) for p in pts]; B = [p+n*w+Vector((0, 0, .12)) for p in A]
        g.grid([[tuple(p) for p in A], [tuple(p) for p in B]], 'net'); g.tube([tuple(p) for p in B], .035, 5)
        for a, b in zip(A, B): g.cyl(a, b, .03, n=5)
    net([(166.35, -12+k*2) for k in range(13)], (1, 0), 1.3, DZ-.75)
    for side, a, b in ((1, 88, 67),): net([tuple(p) for p, n in path(side, a, b, 2)], path(side, a, b)[2][1], 1.4)
    net([(-124.4, 25+k*2) for k in range(8)], (-1, 0), 1.6)
    return g

def anchor(g, mat='anchor'):
    """stockless bower anchor hanging from the origin: shackle, shank, crown, tripping palms, two flukes. Flukes spread along local y"""
    box = lambda z, a, b, k=3.2, n=20: [(a*math.copysign(abs(math.cos(t))**(2/k), math.cos(t)), b*math.copysign(abs(math.sin(t))**(2/k), math.sin(t)), z) for t in [TAU*(i+.5)/n for i in range(n)]]
    U = [(0, .20*math.cos(t), -.30+.26*math.sin(t)) for t in [math.pi*k/14 for k in range(15)]]; g.tube([(0, .20, -.72)]+U+[(0, -.20, -.72)], .075, 12, mat); g.cyl((0, -.34, -.70), (0, .34, -.70), .085, n=14, mat=mat); [g.cyl((0, q*.30, -.70), (0, q*.36, -.70), .13, n=8, mat=mat) for q in (-1, 1)]
    g.loft([box(z, a, b) for z, a, b in ((-.50, .10, .08), (-.54, .15, .115), (-.70, .185, .125), (-.95, .165, .13), (-1.6, .175, .155), (-2.8, .20, .20), (-3.45, .235, .25), (-3.75, .26, .28))], mat)
    # crown: heavy cross-head carrying both flukes, tilted a little out of line with the shank
    with g.at((0, 0, -3.72), ry=.20):
        g.loft([[(a*math.copysign(abs(math.cos(t))**.7, math.cos(t)), y, z0+b*math.copysign(abs(math.sin(t))**.7, math.sin(t))) for t in [TAU*(i+.5)/22 for i in range(22)]] for y, a, b, z0 in ((-1.42, .20, .10, -.10), (-1.36, .34, .20, -.10), (-1.05, .42, .29, -.08), (-.45, .44, .36, -.04), (0, .46, .40, -.02), (.45, .44, .36, -.04), (1.05, .42, .29, -.08), (1.36, .34, .20, -.10), (1.42, .20, .10, -.10))], mat)
        for q in (-1, 1):
            F = [(-.10, .62, .30), (.35, .60, .27), (.95, .55, .215), (1.55, .43, .16), (2.05, .27, .105), (2.38, .10, .05), (2.46, .02, .02)]
            g.loft([[(x*t, q*(.86-.10*(z/2.4)+y*w/2), z) for x, y in ((.55, -1), (1, -.45), (1.12, 0), (1, .45), (.55, 1), (-.55, 1), (-.8, .4), (-.8, -.4), (-.55, -1))] for z, w, t in F][::q], mat)
            g.loft([[(x, q*y, z) for x, y in ((-.50, .66), (.50, .66), (.50, 1.30), (-.50, 1.30))] for z in (-.44, -.30)], mat); g.box(-.05, .05, *sorted((q*.30, q*.60)), -.05, .5, mat)
        for q in (-.55, .55): g.cyl((0, q, .34), (0, q*1.12, .34), .16, n=16, mat=mat)
    for q in (-1, 1): g.cyl((-.30*q, 0, -3.72), (-.38*q, 0, -3.72), .19, n=20, mat=mat)

def mooring(g, p, rz=0, coils=2, seed=0):
    """bitts with a belayed line, flemished coils and a heaving line"""
    rng = random.Random(seed); R = .036
    with g.at(p, rz=rz):
        g.box(-.75, .75, -.32, .32, 0, .05, 'haze')
        for x in (-.45, .45):
            with g.at((x, 0, 0)): g.lathe([(.21, .05), (.17, .12), (.16, .82), (.23, .88), (.23, .93), (.10, .96)], 22, 'haze')
        pts = [(2.6, -.9, R)]; r = .16+R
        for k in range(5):
            z = .20+.115*k
            for c, a0, a1 in ((.45, -110, 110), (-.45, 70, 290)): pts += [(c+r*math.cos(math.radians(a)), r*math.sin(math.radians(a)), z+.05*(c < 0)) for a in range(a0, a1+1, 20)]
        g.rope(pts+[(-.2, .5, .55), (-.5, .85, .12), (-1.1, 1.0, R), (-1.7, 1.1, R)], R, sec=6)
        for k in range(coils):
            with g.at((-2.4-1.75*k, .75+rng.uniform(-.1, .1), .0), rz=rng.uniform(0, 6)): e = g.coil(.14, 9, R, layers=2 if k == 0 else 1, sec=6)
        with g.at((1.7, .75, 0)): g.coil(.05, 11, .011, 'ropelight', 2, sec=4); g.ball((.42, .1, .07), .07, 12, 'ropelight')

def build_bow():
    g = Geo()
    # curved bow fascia (the pale band) and its walkway
    P = [Vector((x, edge(-1, x)-.24)) for x in (147, 150, 153, 156, 159, 162, 164.4)]+[Vector((165.7, -12.95)), Vector((166.3, -11.9))]
    P = P+[Vector((166.4, y)) for y in range(-9, 10, 3)]+[Vector((p.x, -p.y)) for p in reversed(P)]
    c = Vector((140, 0)); inn = lambda p, d: p-(p-c).normalized()*d
    lo = lambda p, z: z+(18.95-z)*(1-smooth(147, 160, p.x))
    rows = [[(*inn(p, .45), lo(p, 16.55)) for p in P]]+[[(*p, lo(p, z)) for p in P] for z in (16.75, 18.2, 19.25)]+[[(*p, 19.43) for p in P], [(*inn(p, .3), 19.48) for p in P]]
    g.grid(rows, 'haze2')
    g.grid([[(*inn(p, 2.0), lo(p, 16.6)) for p in P], rows[0]], 'haze')
    for y in [k*1.35-10.8 for k in range(17)]:                          # stiffeners on the face
        g.box(166.3, 166.44, y-.05, y+.05, 17.9, 19.25, 'haze2')
    g.box(166.3, 166.5, -11.6, 11.6, 17.8, 17.9, 'haze2')
    # mooring chocks and bullnose
    for sd, X, z, r in ((0, 156, 14.0, .62), (1, 154.6, 14.5, .46), (-1, 154.6, 14.5, .46), (1, 149.5, 14.6, .40), (-1, 149.5, 14.6, .40)):
        a, n, m = hull_frame(sd or 1, X, z)
        with (g.at(M=m) if sd else g.at((stem(z)+.02, 0, z), ry=R90+.56)):
            with g.at(rx=R90 if sd else 0):
                g.loft([circle(r*k, 24, h, ry=r*k*.72) for k, h in ((1.25, -.3), (1.36, .08), (1.24, .24), (1.0, .22), (.84, -.1))], 'haze2', False, False)
                g.add(circle(r*.86, 24, -.04, ry=r*.63), [tuple(range(24))], 'dark')
    # hawsepipes with rounded bolsters; the anchors hang by their chains
    for s in (1, -1):
        a, n, m = hull_frame(s, 145.5, 12.1); out = Vector((0, s, 0))
        with g.at(M=m):
            with g.at(rx=math.pi/2): g.loft([circle(k, 32, z, ry=k*1.12) for k, z in ((1.95, -.12), (1.90, .10), (1.72, .26), (1.45, .34), (1.18, .28), (.98, .08), (.90, -.3), (.88, -2.4))], 'haze', False, True)
            for k in range(26): t = TAU*k/26; g.cyl((1.83*math.cos(t), -.12, 1.83*1.12*math.sin(t)), (1.83*math.cos(t), -.215, 1.83*1.12*math.sin(t)), .045, n=6, mat='haze')
        q = lambda y, z: g.M.inverted() @ (m @ Vector((0, y, z))); lip = q(-.52, -.86); P = [q(1.9, .55), q(.6, .02), q(-.08, -.42), q(-.40, -.62), lip]; e = 2.05
        if s < 0:                                                       # starboard anchor housed: shank up the pipe, crown and palms hard against the plating
            with g.part('anchorR', m @ Vector((0, -.30, 0)), (0, 1, 0)), g.at(M=m @ Matrix.Translation((0, -.62, -.10)) @ Matrix.Rotation(-math.pi/2, 4, 'X') @ Matrix.Rotation(math.radians(-36), 4, 'Z') @ Matrix.Translation((0, 0, 3.72))): anchor(g)
            continue
        g.links(P, .125, 'anchorchain', True, 6, 10, pitch=.5)          # port anchor ready to let go: it swings on five links, moved by anchors.py
        for k in range(5):
            p = lip-Vector((0, 0, .5*k))
            with g.part('chainL%d' % k, tuple(p), (0, 1, 0)): g.links([p, p-Vector((0, 0, .5))], .125, ('anchorchain', 'anchorchain', 'red', 'white', 'anchorchain')[k], True, 6, 10, pitch=.5, roll=math.pi/2*(k+1))
        p = lip-Vector((0, 0, 2.5))
        with g.part('anchorL', tuple(p), (0, 1, 0)), g.at(tuple(p+Vector((0, 0, .06))), rz=math.pi/2): anchor(g)
    return g

def build_hull_fittings():
    """overboard discharges, ladders, vents, lights, rubbing strakes, rudder posts"""
    g, rng = Geo(), random.Random(11)
    for s in (1, -1):
        for q, X, z, t in scuppers():
            if q != s: continue
            a, n, m = hull_frame(s, X, z)
            with g.at(M=m):
                if t < .45: g.cyl((0, .1, 0), (0, -.16, -.04), .17, n=12, mat='haze'); g.cyl((0, -.13, 0), (0, -.165, 0), .12, n=12, mat='dark')
                elif t < .6: g.cbox((0, -.06, 0), (.9, .14, .6), 'haze'); [g.box(-.4, .4, -.16, -.13, -.24+.12*j, -.18+.12*j, 'greydark') for j in range(4)]
                elif t < .8: g.cbox((0, -.03, 0), (.7, .08, 1.0), 'haze'); g.cyl((-.25, -.07, .3), (-.25, -.12, .3), .05, n=8)
                else: g.cbox((0, -.12, 0), (.22, .25, .16), 'greydark')
        for X in (120, 92, 40, 6, -36, -86, -132):                      # hull ladders
            a, n, m = hull_frame(s, X, 1.2); b = hull_frame(s, X, 5.4)[0]
            g.ladder(a+n*.12, b+n*.12, .42, out=n)
    return g

def build_stern():
    g = Geo(); z0 = 8.6
    x0 = half(1, -158, z0)[0]
    # fantail recess
    with g.at((x0, 0, 0), rz=-math.pi/2):
        g.wall(-20.2, 20.2, HANGAR[0], HANGAR[1], [(-14.5, -5.5, 8.6, 13.6), (-4.5, 4.5, 8.6, 13.6), (5.5, 14.5, 8.6, 13.6)], 'hull', thick=.4)
    g.box(x0+.4, x0+12, -16, 16, 8.4, 8.6, 'nonskid'); g.box(x0+11.8, x0+12, -16, 16, 8.6, 13.8, 'inside')
    g.box(x0+.4, x0+12, -16, 16, 13.7, 13.9, 'inside')
    for y in (-16, 16): g.box(x0+.4, x0+12, y-.1, y+.1, 8.6, 13.8, 'inside')
    rng = random.Random(5)
    for k in range(34):
        h = rng.uniform(.8, 2.6); g.cbox((x0+rng.uniform(2, 11), rng.uniform(-15, 15), 8.6+h/2), (rng.uniform(.6, 2), rng.uniform(.6, 1.8), h), rng.choice(['haze', 'greydark', 'white', 'yellow', 'red']))
    for y in (-10, 0, 10): g.box(x0+4, x0+7, y-.15, y+.15, 13.55, 13.65, 'lamp')
    # galleries and jet-engine test stand
    for z, d, w in ((8.5, 3.2, 17), (14.6, 4.6, 15), (16.6, 2.6, 19)):
        g.box(x0-d, x0+.3, -w, w, z-.2, z, 'nonskid'); g.box(x0-d, x0-d+.12, -w, w, z-.5, z, 'haze')
        g.rail([(x0-.1, -w, z), (x0-d+.05, -w, z), (x0-d+.05, w, z), (x0-.1, w, z)], 1.1)
        for y in range(-int(w)+1, int(w), 4): g.add([(x0, y, z-2), (x0-d, y, z-.3), (x0, y, z-.3)], [(0, 1, 2), (2, 1, 0)], 'haze')
    for y in (-13, 13): g.cyl((x0-2.6, y, 8.5), (x0-2.6, y, DZ-.7), .28, n=12)
    for y in (-7, 7):
        g.cyl((x0-1.6, y, 9.0), (x0-1.6, y, 10.2), .5, n=16); g.cyl((x0-1.6, y-.8, 10.4), (x0-1.6, y+.8, 10.4), .55, n=16, mat='greydark')
    for k, (y, r) in enumerate(((-14.2, 0), (-11.0, math.pi), (12.6, 0), (15.4, math.pi))): mooring(g, (x0-1.5, y, 8.5), math.pi/2+r, 1, k)
    g.cyl((x0-3, -4, 9.6), (x0+1, -4, 9.6), .75, n=20, mat='steel'); g.box(x0-3, x0+1, -4.6, -3.4, 8.6, 9.0, 'yellow')
    return g

def ciws(g, p, rz=0):
    """Phalanx mount: trains about z, elevates about its trunnion"""
    with g.at(p, rz=rz), g.part('ciws#', (0, 0, 0), (0, 0, 1)):
        g.cyl((0, 0, 0), (0, 0, .55), 1.25, 1.15, n=24); g.cbox((0, 0, 1.05), (1.7, 1.5, 1.0), 'haze')
        for y in (-.72, .72): g.prism([(-.7, y-.12), (.55, y-.12), (.55, y+.12), (-.7, y+.12)], .9, 2.5, 'haze')
        g.cyl((-.1, 0, 1.95), (1.0, 0, 1.95), .34, n=16, mat='haze'); g.cyl((1.0, 0, 1.95), (2.35, 0, 1.95), .14, .11, n=10, mat='gun')
        for k in range(6): g.cyl((1.0, .09*math.cos(k*TAU/6), 1.95+.09*math.sin(k*TAU/6)), (2.45, .09*math.cos(k*TAU/6), 1.95+.09*math.sin(k*TAU/6)), .035, n=6, mat='gun')
        g.cbox((-.25, 0, 2.55), (1.0, 1.1, .5), 'white'); g.cyl((-.15, 0, 2.6), (-.15, 0, 3.75), .56, n=24, mat='white'); g.ball((-.15, 0, 3.75), .56, 24, 'white', 0)
        g.cyl((-.5, 0, 1.45), (.5, 0, 1.45), .48, n=18, mat='greydark')

def ram(g, p, rz=0, tilt=.18):
    """21-cell RAM launcher"""
    with g.at(p, rz=rz), g.part('ram#', (0, 0, 0), (0, 0, 1)):
        g.cyl((0, 0, 0), (0, 0, .8), 1.0, .85, n=24); g.cbox((0, 0, 1.2), (1.3, 1.5, .9), 'haze')
        for y in (-.98, .98): g.cbox((0, y, 1.9), (.8, .22, 1.7), 'haze')
        with g.at((0, 0, 2.3), ry=-tilt):
            g.cbox((0, 0, 0), (2.7, 1.65, 1.45), 'haze')
            for i in range(5):
                for j in range(4): g.cyl((1.34, -.62+.31*i, -.5+.33*j), (1.40, -.62+.31*i, -.5+.33*j), .115, n=10, mat='greydark')

def sparrow(g, p, rz=0, tilt=.25):
    with g.at(p, rz=rz), g.part('sparrow#', (0, 0, 0), (0, 0, 1)):
        g.cyl((0, 0, 0), (0, 0, .9), 1.1, .9, n=24); g.cbox((0, 0, 1.5), (1.2, 1.1, 1.3), 'haze')
        for y in (-1.15, 1.15):
            with g.at((0, y, 2.3), ry=-tilt):
                g.cbox((0, 0, 0), (4.0, 1.15, 1.2), 'haze2')
                for a in (-.28, .28):
                    for b in (-.29, .29): g.cbox((2.0, a, b), (.06, .5, .52), 'white')

def sponson(g, side, x0, x1, z, out, deep=5.5):
    """weapons platform faired into the hull; returns its outer y"""
    n = 9; yo = lambda t: out-1.6*(2*t-1)**4
    top, low = [], []
    for i in range(n):
        t = i/(n-1); x = x1+(x0-x1)*t; yi = half(side, x, z)[1]
        top.append((x, max(yi, yo(t)))); k = math.sin(math.pi*t)**.5
        low.append((x+(0), half(side, x, z-deep*k)[1], z-deep*k))
    yi = lambda x, zz: half(side, x, zz)[1]-.3
    S = lambda p: (p[0], side*p[1], p[2]); fl = side < 0
    g.grid([[S((x, yi(x, z), z)) for x, _ in top], [S((x, y, z)) for x, y in top]], 'nonskid', flip=not fl)
    g.grid([[S((x, y, z+1.15)) for x, y in top], [S((x, y, z-1.0)) for x, y in top]], 'haze', flip=fl)
    g.grid([[S((x, y-.12, z+1.15)) for x, y in top], [S((x, y-.12, z)) for x, y in top]], 'haze', flip=not fl)
    g.grid([[S((x, y-.12, z+1.15)) for x, y in top], [S((x, y, z+1.15)) for x, y in top]], 'haze', flip=fl)
    g.grid([[S((x, y, z-1.0)) for x, y in top], [S(((x+q[0])/2, (y*.55+q[1]*.45), (z-1.0)*.62+q[2]*.38)) for (x, y), q in zip(top, low)], [S(q) for q in low]], 'haze', flip=fl)
    g.rail([S((x, y-.06, z+1.15)) for x, y in top], .5, 1.6, bars=1)

def build_weapons():
    g = Geo()
    sponson(g, -1, 78, 104, 12.6, 27.5); ciws(g, (99.5, -24.6, 12.6), -.5); ram(g, (92, -25, 12.6), -.6); g.box(82, 88, -24, -20, 12.6, 15.4, 'haze')
    sponson(g, 1, 90, 108, 12.4, 25.5); sparrow(g, (99, 22.6, 12.4), .6)
    sponson(g, 1, -152, -132, 9.2, 26.5); ciws(g, (-148.5, 23.4, 9.2), 2.6); ram(g, (-142, 23.6, 9.2), 2.3); g.box(-138.5, -133.5, 20, 24, 9.2, 12, 'haze')
    sponson(g, -1, -156, -136, 9.2, 27); ciws(g, (-152.5, -23.6, 9.2), -2.6); sparrow(g, (-144.5, -23.8, 9.2), -2.2)
    # big satcom radomes on edge brackets
    for x, s, r in ((-129.6, 1, 1.75), (57, 1, 1.35), (-30.5, 1, .9), (86, -1, .9), (-141, -1, 1.2)):
        y = s*(abs(edge(s, x))+2.6); g.cyl((x, y, DZ-2.6), (x, y, DZ-1.0), r*.75, r*.8, n=24); g.ball((x, y, DZ-1.0+r*.55), r, 32, 'white')
        g.box(x-1.8, x+1.8, *sorted((y-s*3.2, y+s*1.9)), DZ-2.8, DZ-2.6, 'haze')
        g.rail([(x-1.8, y+s*-1, DZ-2.6), (x-1.8, y+s*1.8, DZ-2.6), (x+1.8, y+s*1.8, DZ-2.6), (x+1.8, y-s*1, DZ-2.6)])
        for q in (-1.5, 1.5): g.cyl((x+q, y+s*1.4, DZ-2.8), (x+q, y-s*2.8, DZ-5.6), .11, n=8)
    # whip antennas folded outboard, bow pole mast
    for x, s in ((140, 1), (126, 1), (112, -1), (134, -1), (52, 1), (10, 1), (-44, 1), (-90, 1), (60, -1), (8, -1), (-46, -1), (-118, -1), (-150, 1), (-148, -1)):
        y = edge(s, x); b = Vector((x, y+s*1.6, DZ-1.4)); d = Vector((.15, s, .42)).normalized()
        g.cyl(b-d*.2, b+d*.9, .11, n=8, mat='haze'); g.cyl(b+d*.9, b+d*10.5, .045, .018, n=6, mat='haze')
    x, y = 71.5, -36.2
    g.cyl((x, y, DZ-3), (x, y, DZ+13.5), .26, .16, n=12); g.box(x-.06, x+.06, y-1.5, y+1.5, DZ+10.4, DZ+10.52, 'haze')
    for q in (-1.3, 0, 1.3): g.cyl((x, y+q, DZ+10.5), (x, y+q, DZ+11.8), .04, n=6)
    g.cyl((x, y, DZ+13.5), (x, y, DZ+15.2), .05, n=6); g.ladder((x+.3, y, DZ-1), (x+.24, y, DZ+13), .4, out=(1, 0, 0))
    # refuelling-at-sea stations, starboard
    for x in (4, -40, -118):
        y = edge(-1, x)-1.4
        g.box(x-2.2, x+2.2, y-1.6, y+1.6, DZ-4.4, DZ-4.2, 'nonskid'); g.rail([(x-2.2, y+1.5, DZ-4.2), (x-2.2, y-1.55, DZ-4.2), (x+2.2, y-1.55, DZ-4.2), (x+2.2, y+1.5, DZ-4.2)])
        for q in (-1.4, 1.4): g.cyl((x+q, y+.6, DZ-4.2), (x+q*.4, y-1.2, DZ-1.0), .13, n=8, mat='greydark')
        g.cyl((x-.9, y-.9, DZ-3.9), (x+.9, y-.9, DZ-3.9), .55, n=16, mat='greydark')
    return g

def build_elevator(i):
    x0, x1, y0, y1 = ELEV[i]; g = Geo(); e = .12; s = 1 if y0 > 0 else -1
    g.box(x0+e, x1-e, y0+e, y1-e, DZ-.5, DZ, 'elev'); g.m[-5] = 'deck'
    yo, yi = (y1-e, y0+e) if s > 0 else (y0+e, y1-e)
    for x in (x0+e, x0+5, (x0+x1)/2, x1-5, x1-e):                      # tapered girders
        x = min(max(x, x0+.35), x1-.35)
        g.add([(x-.2, yi, DZ-2.6), (x-.2, yo, DZ-1.5), (x-.2, yo, DZ-.5), (x-.2, yi, DZ-.5), (x+.2, yi, DZ-2.6), (x+.2, yo, DZ-1.5), (x+.2, yo, DZ-.5), (x+.2, yi, DZ-.5)],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (1, 5, 6, 2), (0, 3, 7, 4)], 'haze')
    for y in (yo, (yo+yi)/2): g.box(x0+e, x1-e, *sorted((y, y-s*.3)), DZ-1.5, DZ-.5, 'haze')
    for x in (x0+.6, x1-.6): g.box(x-.3, x+.3, *sorted((yi, yi+s*.3)), DZ-3.4, DZ, 'haze')
    g.rail([(x0+.3, yo-s*.05, DZ), (x1-.3, yo-s*.05, DZ)], .5, 1.8, bars=2)      # retractable stanchions
    return g, ((x0+x1)/2, (y0+y1)/2, DZ)

def plates(g, X, Y, h, mat, c=.006):
    """flat steel plates with a small chamfer: X, Y = lists of (from, to)"""
    for x0, x1 in X:
        for y0, y1 in Y: g.add([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0+c, y0+c, h), (x1-c, y0+c, h), (x1-c, y1-c, h), (x0+c, y1-c, h)], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
def studs(g, P, z, r, mat, n=8):
    """bolt heads flush in a plate"""
    C = [(r*math.cos(TAU*k/n), r*math.sin(TAU*k/n)) for k in range(n)]; g.add([(x+a, y+b, z) for x, y in P for a, b in C], [tuple(range(n*i, n*i+n)) for i in range(len(P))], mat)

def build_jbd(up=0, w=JBD[0]):
    """jet blast deflector lying flat, after photographs: six frames with seven rows of water-cooled tiles, scorched and scuffed, barber stripes on the outer edges, ribs and rams behind. Turn it about its local y by +48 degrees to raise it. Origin on the hinge, jets blow from +x"""
    g = Geo(); h = JBD[1]; D = .30
    with g.at(ry=math.radians(up)):
        for k in range(6):
            y0 = -w/2+k*w/6+.012; y1 = y0+w/6-.024; m = (y0+y1)/2
            with g.at((0, 0, .002)): plates(g, [(-h+h*q/7+.005, -h+h*(q+1)/7-.005) for q in range(7)], [(y0, y1)], .014, 'jbdface', .008)
            g.box(-h, 0, y0+.01, y1-.01, -.022, .004, 'greydark')
            for q in range(8): g.box(-h*q/7-.012+(.012 if not q else 0), -h*q/7+.012-(.012 if not q else 0), y0+.02, y1-.02, -D, -.02, 'gearwhite'); 
            for y in (y0+.02, m-.28, m+.28, y1-.02): g.box(-h, 0, y-.012, y+.012, -D, -.02, 'gearwhite'); g.box(-h, 0, y-.05, y+.05, -D-.012, -D, 'gearwhite')
            for x in (-h*.62, -h*.30): g.box(x-.09, x+.09, y0+.05, y1-.05, -D-.10, -D, 'gearwhite')
            for y in (y0+.32, y1-.32):                                 # rams: they fold below the deck with the panel
                a, b = Vector((-h*.62, y, -D-.06)), Vector((-h*.62+1.55, y, -2.0)); c = a.lerp(b, .55); g.cyl(a, c, .062, n=14, mat='chrome'); g.cyl(c, b, .105, n=16, mat='greylight'); g.cyl(c, c.lerp(b, .08), .125, n=16, mat='greylight'); g.cyl(a-Vector((0, .13, 0)), a+Vector((0, .13, 0)), .075, n=12, mat='steel'); g.cyl((-h*.30, y, -D-.06), (-h*.30+.1, y, -1.7), .07, n=12, mat='greylight')
            for y in (m-.35, m+.35): g.box(-h-.045, -h, y-.07, y+.07, -.09, -.01, 'greydark')
        for q, y in ((-1, -w/2+.004), (1, w/2-.004)):                   # red and white edge
            x = -h-D; i = 0
            while x < 0:
                P = [(x, 0), (x+.36, 0), (x+.36+D, -D), (x+D, -D)]; P = [(min(0, max(-h, a)), b) for a, b in P]; g.add([(a, y, b) for a, b in P], [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], 'red' if i % 2 else 'white'); x += .36; i += 1
    return g

def build_deck_gear():
    """catapult tracks and shuttles, arresting wires, sheaves, LSO platform, landing lens, deck lights"""
    g = Geo()
    for i, (a, b) in enumerate(CATS):
        a, b = Vector(a), Vector(b); d = (b-a).normalized(); L = (b-a).length
        with g.at((a.x, a.y, DZ), rz=math.atan2(d.y, d.x)):
            E = L+5.4; g.box(0, E, -.034, .034, 0, .003, 'dark'); seg = lambda p, o=0.: [(max(0, x)+.003, min(E, x+p)-.003) for x in np.arange(-o, E-.1, p)]          # narrow slot between bolted cover plates, brown with grease
            plates(g, seg(1.83), [(-.345, -.034), (.034, .345)], .020, 'catplate'); plates(g, seg(3.66, 1.2), [(-.640, -.351), (.351, .640)], .013, 'catplate'); plates(g, [(0, E)], [(-.668, -.645), (.645, .668)], .018, 'track', .008)
            studs(g, [(x, q*y) for x in np.arange(.115, E-.05, .2288) for y in (.082, .300) for q in (-1, 1)], .0204, .0135, 'steel'); studs(g, [(x, q*y) for x in np.arange(.23, E-.05, .4575) for y in (.395, .600) for q in (-1, 1)], .0134, .0135, 'steel')
            [g.box(x-.028, x+.028, -.085, .085, .0195, .0206, 'dark') for x in np.arange(L+.55, E-.3, .152)]                                                     # rack that takes the foot of the holdback bar
            plates(g, [(-2.6, -1.31), (-1.29, -.004)], [(-.90, -.006), (.006, .90)], .020, 'catplate', .010); studs(g, [(x, q*y) for x in np.arange(-2.5, -.05, .24) for y in (.07, .83) for q in (-1, 1)], .0204, .016, 'steel')
    for s in WIRES:
        a, b = land(s, -16.5), land(s, 16.5)
        pts = [(*land(s, t), DZ+.05+.09*max(0, 1-(abs(t)/15)**6)) for t in [-16.5+33*k/24 for k in range(25)]]
        g.rope(pts, .021, 6, .24, 'wire', 4, 8)
        for t in (-10.5, -6.5, -2.3, 2.3, 6.5, 10.5):                    # leaf-spring supports
            with g.at((*land(s, t), DZ), rz=math.atan2(LDIR[1], LDIR[0])): g.box(-.32, .32, -.035, .035, 0, .10, 'steel')
        for p in (a, b):
            g.cyl((*p, DZ), (*p, DZ+.22), .42, .36, n=18, mat='steel'); g.cyl((*p, DZ+.22), (*p, DZ+.27), .14, n=10, mat='yellow')
    # LSO platform, port quarter
    x, y = -131, 22.9
    g.box(x-5, x+3, y+1.6, y+4.8, DZ-.35, DZ-.15, 'nonskid'); g.rail([(x-5, y+1.7, DZ-.15), (x-5, y+4.75, DZ-.15), (x+3, y+4.75, DZ-.15), (x+3, y+1.7, DZ-.15)])
    g.box(x+2.7, x+2.8, y+1.7, y+4.7, DZ-.1, DZ+1.7, 'canvas'); g.cbox((x-1.5, y+4.2, DZ+.4), (1.6, .5, 1.0), 'greydark'); g.cbox((x-1.5, y+4.0, DZ+1.05), (1.3, .1, .4), 'screen')
    # landing lens (IFLOLS)
    x = -47; y = edge(1, x)+1.4
    g.box(x-1.4, x+1.4, y-1.6, y+1.6, DZ-1.0, DZ-.8, 'haze'); g.cyl((x, y, DZ-.8), (x, y, DZ+.4), .25, n=12)
    g.box(x-.25, x+.25, y-.55, y+.55, DZ+.2, DZ+2.4, 'greydark')
    for k in range(12): g.cbox((x-.27, y, DZ+.42+.16*k), (.05, .5, .11), 'lampamber' if k == 7 else 'glassdark')
    for q in (-1, 1):
        for k in range(6): g.cyl((x-.24, y+q*(.9+.34*k), DZ+1.3), (x-.32, y+q*(.9+.34*k), DZ+1.3), .11, n=10, mat='lampgreen')
        g.box(x-.2, x+.1, *sorted((y+q*.6, y+q*2.8)), DZ+1.15, DZ+1.45, 'greydark')
    # flush deck lights along the landing area
    for k in range(0, 26):
        for t in (-LAND_W-.9, LAND_W+.9):
            g.cyl((*land(6+k*9, t), DZ), (*land(6+k*9, t), DZ+.03), .11, n=10, mat='lampedge')
    return g

def build_shuttle():
    """shuttle of the catapult, after close-up photographs: a wedge that runs between the nose wheels; dark front with two hooks behind the end of the launch bar, chipped white side panels with a round hole and bolts under red crosses. Origin: where the end of the launch bar lies, +x = launch direction"""
    g = Geo(); W = .084; top = [(-.13, .178), (-.29, .168), (-.62, .130), (-1.02, .080), (-1.36, .036), (-1.46, .022)]
    g.loft([[(x, -W, .012), (x, W, .012), (x, W, z-.010), (x, W-.010, z), (x, -W+.010, z), (x, -W, z-.010)] for x, z in top], 'greydark'); g.prism([(.02, -.05), (.02, .05), (-.05, .098), (-1.42, .098), (-1.56, .04), (-1.56, -.04), (-1.42, -.098), (-.05, -.098)], 0, .030, 'track')
    hook = [(-.14, .028), (-.036, .028), (-.030, .050), (-.038, .070), (-.040, .095), (-.036, .118), (-.024, .134), (.006, .146), (.010, .160), (-.010, .172), (-.050, .177), (-.14, .178)]; n = len(hook)
    for q in (-1, 1):
        a, b = sorted((q*.052, q*W)); g.add([(x, a, z) for x, z in hook]+[(x, b, z) for x, z in hook], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], 'track')
        y = q*(W+.004); P = [(-.285, .034), (-1.10, .034), (-1.02, .062), (-.62, .112), (-.285, .150)]; g.add([(x, y, z) for x, z in P]+[(x, q*(W-.001), z) for x, z in P], [tuple(range(5))]+[(i, 5+i, 5+(i+1) % 5, (i+1) % 5) for i in range(5)], 'gearwhite')
        ring = lambda x, z, r, y, m, k=20: g.add([(x+r*math.cos(TAU*i/k), y, z+r*math.sin(TAU*i/k)) for i in range(k)], [tuple(range(k))], m)
        ring(-.385, .088, .034, q*(W+.0046), 'greydark'); ring(-.385, .088, .028, q*(W+.0050), 'dark')
        for x, z in ((-.53, .092), (-.53, .052), (-.69, .070), (-.84, .056)): [g.add([(x-c, q*(W+.0046), z-d), (x+c, q*(W+.0046), z-d), (x+c, q*(W+.0046), z+d), (x-c, q*(W+.0046), z+d)], [(0, 1, 2, 3)], 'red') for c, d in ((.034, .0065), (.0065, .022))]; g.cyl((x, q*W, z), (x, q*(W+.010), z), .0115, n=6, mat='steel')
        for x, z in ((-.085, .152), (-.115, .060), (-.205, .150), (-.235, .062)): g.cyl((x, q*(W-.004), z), (x, q*(W+.006), z), .012, n=12, mat='steel')
    g.cyl((-.155, -.050, .150), (-.155, .050, .150), .020, n=16, mat='steel'); return g
