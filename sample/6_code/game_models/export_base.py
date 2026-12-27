"""Exports the island base for game engines into 8_work/8_new_game_models/: vehicles, buildings, defences, weapons and soldiers, written by export_game.py's own writer into the same parts.json and materials.json.
Every vehicle is built twice from the film's builders: a light body for the game, and the small things (bolts, welds, tread plate, nuts) that are pressed into its textures. One texture set of its own per vehicle: paint, wear, dust, relief and contact shadow.
python 6_code/game_models/export_base.py launcher tank jeep ...     or count: only the numbers of triangles. Another folder than 8_work/8_new_game_models: set EXPORT in the environment. 6_code/run/09_make_game_models.py does it all"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, use_card; needs('blender')          # HERE: the project folder
import bpy, bmesh, sys, os, math, re, time, functools, contextlib, collections
import numpy as np
from mathutils import Matrix, Vector as V
import export_game as E, meshkit, materials, army_kit as A, army_truck as T, army_tank as K, army_base as C
from meshkit import Geo
from materials import new
from mathutils.bvhtree import BVHTree
D = bpy.data; TAU = 2*math.pi; UP = (0, 0, 1)

# ------------------------------------------------------------------ light versions of the shapes. A material name that ends in '#' = too small for the game body, goes into its textures
HI = [0]
def fine(f):
    """what f builds is pressed into the textures"""
    @functools.wraps(f)
    def q(g, *a, **k): n = len(g.m); HI[0] += 1; f(g, *a, **k); HI[0] -= 1; g.m[n:] = [m if m[-1] == '#' else m+'#' for m in g.m[n:]]
    return q
few = lambda r, n: n if HI[0] else min(n, max(5, round(3+29*math.sqrt(max(r, 1e-4)))))          # sides of something round
def thin(P, e):
    """points of a line that matter: the others lie closer to it than e"""
    P = [V(p) for p in P]
    if len(P) < 3: return P
    a, d = P[0], P[-1]-P[0]; L = d.length; q = [(p-a-d*max(0., min(1., (p-a).dot(d)/L/L if L > 1e-6 else 0.))).length for p in P]; i = max(range(len(q)), key=q.__getitem__); return thin(P[:i+1], e)[:-1]+thin(P[i:], e) if q[i] > e else [P[0], P[-1]]
HOOK = {(-1.95, 0): ('door', 0, UP), (0, -.42): ('antenna', 0, (0, 1, 0)), (0, -1.75): ('hatchR', 0, (0, 1, 0)), (.10, -.05): ('mount', (0, 0, 0), UP), (0, -.17): ('screen', 0, (0, 1, 0))}          # places in the film's builders, known by their turn (rz, ry), whose contents move in the game: part, hinge (0 = the place itself), axis
def lighter():
    """swaps the shapes of meshkit and army_kit for light ones; the film never imports this file"""
    add, at, stamp, hmg = Geo.add, Geo.at, K.stamp, K.hmg
    def add_(s, *a): s.__dict__.setdefault('log', []).append(len(s.f)); add(s, *a)
    def stamp_(g, *a): g.__dict__.setdefault('log', []).append(len(g.f)); stamp(g, *a)
    @contextlib.contextmanager
    def at_(s, p=(0, 0, 0), rz=0, ry=0, *a, **k):
        h = HOOK.get((rz, ry)) if not HI[0] and 'M' not in k else None
        with s.part(h[0], h[1] or p, h[2]) if h else contextlib.nullcontext(), at(s, p, rz, ry, *a, **k): yield s
    def gun(g):
        with g.part('mg', (0, 0, .10)): hmg(g)
    Geo.add, Geo.at, K.stamp, K.hmg = add_, at_, stamp_, gun
    cyl, tube, lathe, ball, bx, slant = Geo.cyl, Geo.tube, Geo.lathe, Geo.ball, A.bx, A.slant
    def soft(f):
        def q(s, *a, **k): n = len(s.m); f(s, *a, **k); s.m[n:] = [m if HI[0] or len(F) != 4 or m[-1] in '#~' else m+'~' for m, F in zip(s.m[n:], s.f[n:])]
        return q
    cyl, tube, lathe, ball = soft(cyl), soft(tube), soft(lathe), soft(ball)
    def cyl_(s, a, b, r, r2=None, n=12, mat='haze', cap=True): (fine(cyl) if not HI[0] and max(r, r2 or 0)*2 < .05 and (V(b)-V(a)).length < .045 else cyl)(s, a, b, r, r2, few(max(r, r2 or 0), n), mat, cap)
    Geo.cyl = cyl_; Geo.tube = lambda s, P, r, n=6, mat='haze', cap=True: tube(s, P if HI[0] else thin(P, max(.35*r, .003)), r, n if HI[0] else min(n, 3 if r < .009 else 4 if r < .02 else 6 if r < .05 else 8), mat, cap)
    Geo.lathe = lambda s, P, n=24, mat='haze', cap0=True, cap1=True: lathe(s, P, few(max(q[0] for q in P), n), mat, cap0, cap1) if len(P) > 1 else None
    Geo.ball = lambda s, c, r, n=20, mat='white', z0=-1, sq=1: ball(s, c, r, few(r, n), mat, z0, sq)
    def box(g, x0, x1, y0, y1, z0, z1, mat, c=.012):
        d = sorted((x1-x0, y1-y0, z1-z0))
        if d[0] <= 1e-6: return
        if not HI[0] and (d[2] < .13 and d[0] < .03 or d[2] < .05): fine(bx)(g, x0, x1, y0, y1, z0, z1, mat, c)
        elif HI[0] or c >= .035: bx(g, x0, x1, y0, y1, z0, z1, mat, c)
        else: g.box(x0, x1, y0, y1, z0, z1, mat)
    def wedge(g, base, top, z0, z1, mat, c=.012): slant(g, base, top, z0, z1, mat, c) if HI[0] else g.loft([[(*q, z0) for q in base], [(*q, z1) for q in top]], mat)
    deck = T.deck
    def plate(g, *a, **k): add = g.add; g.add = lambda v, f, m: add(v, f, m+'#' if len(f) > 200 else m); deck(g, *a, **k); del g.add          # the pattern of the tread plate
    tube_ = T.canister
    def canister(g, i, y, z, *a):
        """the bare tube is a part, alike for all tubes; doors, eyes and markings stay with what carries it"""
        j0, o, of = len(g.log), g.M.translation.copy(), g.cur
        put, f = T.mark, (T.LEN-.24)/10
        def clear(g, cell, p, right, up, w, *r):          # stencils stand between the ribs, not under them
            if cell != 'gauge' and abs(right[0]) > .5: c = -.48+(math.floor((p[0]+.48)/f)+.5+(cell[:4] == 'tube'))*f; w = min(w, .96*(f-.10)); k = (f-.10-w)/2; p = (c+max(-k, min(k, p[0]-c)), *p[1:])
            put(g, cell, p, right, up, w, *r)
        T.mark = clear
        with g.part('can%d' % (i+1), (0, y, z)): tube_(g, i, y, z, *a)
        T.mark = put
        for j, a, b, lo, hi, m in pieces(g):
            if j >= j0: lo, hi = lo-np.array(o), hi-np.array(o); c = (lo+hi)/2; g.p[a:b] = ['can%d' % (i+1) if base(m) not in LOOSE and (abs(c[1]-y) < .06 and abs(c[2]-z) < .06 or lo[0] > T.LEN-.66 or hi[0] < -.54) else of]*(b-a)
    new_ = dict(canister=canister, bx=box, slant=wedge, bolt=fine(A.bolt), bolts=fine(A.bolts), tyre=tyre, wheel=wheel, deck=plate, weld=fine(K.weld), roadwheel=roadwheel, link=link, gear=gear)
    for m in (A, T, K, C): [setattr(m, k, f) for k, f in new_.items() if hasattr(m, k)]
def tyre(g, r, w, rim='a_green', nuts=10, face=1):
    """army_kit's tyre with real lugs, but a plain body; writing, nuts and holes of the rim are pressed in"""
    g.lathe([(r*.60, -w*.46), (r*.66, -w*.50), (r*.84, -w*.52), (r*.95, -w*.46), (r*.965, 0), (r*.95, w*.46), (r*.84, w*.52), (r*.66, w*.50), (r*.60, w*.46)], 24, 'a_rubber', False, False); N = 22
    for i in range(N):
        for s in (-1, 1):
            P = [(h*math.cos(b), h*math.sin(b), z) for z, h, t in ((.03*w*s, r, 0.), (.40*w*s, r*.99, .080), (.515*w*s, r*.925, .09)) for b in (TAU*(i+.25*s)/N+t-.040, TAU*(i+.25*s)/N+t+.040)]; Q = [(x*.955/(math.hypot(x, y)/r), y*.955/(math.hypot(x, y)/r), z) if j < 4 else (x*.985, y*.985, z*.94) for j, (x, y, z) in enumerate(P)]
            F = [f for j in (0, 1) for f in ((2*j, 2*j+1, 2*j+3, 2*j+2), (2*j+6, 2*j, 2*j+2, 2*j+8), (2*j+1, 2*j+7, 2*j+9, 2*j+3))]+[(1, 0, 6, 7)]; g.add(P+Q, [f[::-1] for f in F] if s < 0 else F, 'a_rubber')
    g.lathe([(r*.60, -w*.42), (r*.60, -w*.30), (r*.57, w*.05), (r*.57, w*.30), (r*.645, w*.475), (r*.625, w*.485), (r*.545, w*.31), (r*.54, w*.12), (r*.44, w*.02), (r*.34, w*.02), (r*.19, w*.13), (r*.17, w*.34), (.004, w*.38)], 24, rim, False, True)
    def small(g):
        for i in range(nuts): a = TAU*i/nuts; A.bolt(g, (r*.255*math.cos(a), r*.255*math.sin(a), w*.075), UP, r*.028)
        for i in range(8): a = TAU*(i+.5)/8; g.cyl((r*.44*math.cos(a), r*.44*math.sin(a), w*.018), (r*.44*math.cos(a), r*.44*math.sin(a), w*.045), r*.055, n=12, mat='a_rubber')
        A.bolts(g, A.ring_((0, 0, w*.35), UP, r*.10, 6), UP, r*.013); [g.lathe([(r*k, w*.500), (r*(k+.008), w*.53), (r*(k+.016), w*.500)], 48, 'a_rubber', False, False) for k in (.70, .80)]
    fine(small)(g)
def wheel(g, x, y, r, w, a=0., rim='a_green', steer=0., name=''):
    """a road wheel that turns, in front on a hub that steers"""
    s = 1 if y > 0 else -1; k = 'L' if s > 0 else 'R'; i = 1+sum(q.startswith('wheel'+k) for q in g.piv); hub = x > 0 and STEER[0]
    with g.part('steer%s%d' % (k, i), (x, y, r), UP) if hub else g.at():
        hub and g.cyl((x, y-s*.17, r), (x, y-s*.02, r), .17, n=16, mat='a_dark')
        with g.part('wheel%s%d' % (k, i), (x, y, r)), g.at((x, y, r), rx=-math.pi/2*s): tyre(g, r, w, rim)
STEER = [1]
@functools.lru_cache(None)
def roadwheel(r=.375, w=.18, gap=.055, rim='a_camo', holes=0):
    """double wheel of the tank: tyres, dished outer disc with ribs, hub; the inner wheel is plain"""
    g = Geo(); t = r-.052; n = 22 if r > .2 else 12
    for s in (1, -1):
        g.lathe([(t, s*gap), (r-.004, s*gap), (r, s*(gap+.02)), (r, s*(gap+w-.02)), (r-.004, s*(gap+w)), (t, s*(gap+w))], n, 't_tyre', False, False); g.lathe([(t, s*(gap+w+.006)), (t-.020, s*(gap+w-.002)), (t-.036, s*(gap+w-.030)), (.62*r, s*(gap+.075)), (.40*r, s*(gap+.050)), (.35*r, s*gap), (.35*r, 0)], n, rim if s > 0 else 'a_dark', False, False)
        g.lathe([(t, s*gap), (.36*r, s*gap)], n, 'a_dark', False, False)
    z = gap+.052; g.lathe([(.36*r, z-.01), (.31*r, z+.045), (.24*r, z+.055), (.20*r, z+.10), (.004, z+.10)], 14, rim, False, True)
    def small(g): [A.bolt(g, (.45*r*math.cos(a), .45*r*math.sin(a), z), UP, .0125) for a in np.arange(12)*TAU/12]; A.bolts(g, A.ring_((0, 0, z+.050), UP, .275*r, 8), UP, .008); g.cyl((0, 0, z+.09), (0, 0, z+.112), .10*r, n=12, mat='a_brass')
    r > .2 and fine(small)(g)
    for i in range(8 if r > .2 else 0):
        with g.at(rz=TAU*(i+.5)/8): K.side(g, [(.42*r, gap+.040), (t-.028, gap+w-.042), (t-.028, gap+w-.018), (.62*r, gap+.100), (.42*r, gap+.078)], -.0085, .0085, rim, .003)
    fine(lambda g: [g.cyl((.70*r*math.cos(a), .70*r*math.sin(a), gap+.075), (.70*r*math.cos(a), .70*r*math.sin(a), gap+.100), .085*r, n=14, mat='a_rubber') for a in (np.arange(holes)+.5)*TAU/holes])(g) if holes else None; return g
@functools.lru_cache(None)
def link(p=.165, w=.58):
    """one light track link: plate, two pads, end connectors, guide tooth; its bolts are pressed in"""
    g = Geo(); h = w/2; box = lambda x0, x1, y0, y1, z0, z1, mat, no=(): g.add([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [f for k, f in dict(b=(3, 2, 1, 0), t=(4, 5, 6, 7), y0=(0, 1, 5, 4), x1=(1, 2, 6, 5), y1=(2, 3, 7, 6), x0=(3, 0, 4, 7)).items() if k not in no], mat)
    box(-p*.42, p*.42, -h+.03, h-.03, -.020, .022, 'a_dark'); [box(-p*.35, p*.35, *sorted((s*.040, s*(h-.038))), -.047, -.020, 'a_rubber', ('t',)) for s in (-1, 1)]; [box(p*.5-.054, p*.5+.054, *sorted((s*(h-.028), s*(h+.010))), -.028, .028, 'a_steel') for s in (-1, 1)]
    g.loft([[(p*.5+x, y, z) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))] for a, b, z in ((.047, .024, .010), (.040, .020, .060), (.018, .008, .108))], 'a_steel')
    def small(g): [(A.bolt(g, (p*.5, s*(h+.010), .0), (0, s, 0), .012), [g.cyl((p*.5+e*.034, s*(h+.008), 0), (p*.5+e*.034, s*(h+.017), 0), .015, n=9, mat='a_steel') for e in (-1, 1)]) for s in (-1, 1)]; [A.bx(g, -p*.34, p*.34, *sorted((s*.05, s*(h-.052))), .017, .027, 'a_rubber', .005) for s in (-1, 1)]
    fine(small)(g); return g
def gear(g, s, seed=0):
    """running gear of the tank with every wheel on its own axle; the links are one object that track() moves"""
    q = K.RUN; t = .030; rp = q['teeth']*q['pitch']/TAU; P = path(); y = q['y']
    with g.at(sc=(1, s, 1)):
        with g.part('track.', (0, y, 0)): g.track = len(g.v), len(link().v); [K.stamp(g, link(), M) for M in chain(P)]
        def W(name, x, z, geo, a=0.):
            with g.part(name, (x, y, z)): K.stamp(g, geo, Matrix.Translation((x, y, z)) @ Matrix.Rotation(-math.pi/2, 4, 'X') @ Matrix.Rotation(a, 4, 'Z'))
        for i, x in enumerate(q['wheels']): W('wheel.%d' % (i+1), x, q['z'], roadwheel()); g.cyl((x, 1.06, q['z']), (x, y, q['z']), .055, n=12, mat='a_dark'); K.side(g, [(x-.085, q['z']-.05), (x+.02, q['z']-.10), (x+.50, .56), (x+.55, .66), (x+.46, .74), (x-.02, q['z']+.10)], 1.10, 1.165, 'a_dark'); g.cyl((x+.48, 1.02, .655), (x+.48, 1.19, .655), .115, n=20, mat='a_dark'); A.bolts(g, A.ring_((x+.48, 1.19, .655), (0, 1, 0), .085, 8), (0, 1, 0), .010)
        for i in (0, 1, 5): x = q['wheels'][i]; g.cyl((x+.05, 1.20, q['z']+.05), (x-.12, 1.16, .92), .036, n=10, mat='a_steel'); g.cyl((x-.02, 1.185, .62), (x-.12, 1.16, .93), .050, n=12, mat='a_dark')
        for i, (x, z) in enumerate(q['roll']): W('roller.%d' % (i+1), x, z, roadwheel(q['rr'], .10, .06)); g.cyl((x, 1.06, z), (x, y, z), .035, n=10, mat='a_dark')
        W('idler.', *q['idler'][:2], roadwheel(q['idler'][2], .17, .055, 'a_camo', 8)); K.side(g, [(q['idler'][0]-.52, .60), (q['idler'][0]+.03, .59), (q['idler'][0]+.06, .74), (q['idler'][0]-.50, .80)], 1.09, 1.16, 'a_dark')
        a = np.arctan2(P[:, 1]-q['drive'][1], P[:, 0]-q['drive'][0]); k = int(np.argmin(np.where(np.hypot(P[:, 0]-q['drive'][0], P[:, 1]-q['drive'][1]) < rp+.01, np.abs(np.abs(a)-math.pi), 9))); W('sprocket.', *q['drive'], K.sprocket(q['teeth'], rp), -(a[k]+math.pi/q['teeth'])); g.cyl((q['drive'][0], 1.02, q['drive'][1]), (q['drive'][0], 1.16, q['drive'][1]), .24, n=24, mat='a_dark'); A.bolts(g, A.ring_((q['drive'][0], 1.16, q['drive'][1]), (0, 1, 0), .205, 12), (0, 1, 0), .012)
@functools.lru_cache(None)
def line():
    """closed centre line of a track, finely cut -> points, length up to each"""
    q = K.RUN; t = .030; rp = q['teeth']*q['pitch']/TAU; P = K.belt([(x, q['z'], q['r']+t) for x in q['wheels']]+[(*q['idler'][:2], q['idler'][2]+t)]+[(x, z, q['rr']+t) for x, z in q['roll']]+[(*q['drive'], rp)], {5: .0, 6: .030, 7: .050, 8: .046, 9: .034}); P = np.r_[P, P[:1]]; return P, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
def path(f=0.):
    """places of the pins when the track has run on by f links"""
    P, L = line(); n = round(L[-1]/K.RUN['pitch']); s = (np.arange(n)+f) % n*L[-1]/n; return np.stack([np.interp(s, L, P[:, k]) for k in (0, 1)], 1)
def chain(P):
    for a, b in zip(P, np.roll(P, -1, 0)): m = (a+b)/2; d = (b-a)/np.linalg.norm(b-a); M = Matrix((V((d[0], 0, d[1])), V((0, 1, 0)), V((-d[1], 0, d[0])))).transposed().to_4x4(); M.translation = (m[0], K.RUN['y'], m[1]); yield M

# ------------------------------------------------------------------ hinges
def pieces(g):
    """what the builder added, shape by shape -> number, first and last face, lowest and highest corner, material"""
    W = np.array(g.v, float).reshape(-1, 3); e = g.log+[len(g.f)]
    for j, (a, b) in enumerate(zip(e, e[1:])):
        if b > a: P = W[sorted({i for f in g.f[a:b] for i in f})]; yield j, a, b, P.min(0), P.max(0), g.m[a]
def carve(g, name, pick, pivot=(0, 0, 0), axis=(0, 1, 0), of=None):
    """shapes of part 'of' that lie in pick (lowest corner, highest corner) or pass pick(number, lowest, highest, material) become a part of their own; name None = they go"""
    n = 0
    for j, a, b, lo, hi, m in list(pieces(g)):
        if g.p[a] == of and (pick(j, lo, hi, base(m)) if callable(pick) else (lo >= pick[0]).all() and (hi <= pick[1]).all()): g.p[a:b] = [name or 'gone']*(b-a); n += b-a
    assert n, 'nothing to carve for '+str(name)
    if name:
        with g.part(name, pivot, axis): pass
        g.piv[name] = of, g.piv[name][1]
def tilt(g, name, a):
    """another rest position: turns a part by a about its hinge"""
    p, F = g.piv[name]; R = F @ Matrix.Rotation(a, 4, 'Y'); Q = np.array(R @ F.inverted()); g.piv[name] = p, R
    for i in {i for f, q in zip(g.f, g.p) if q == name for i in f}: g.v[i] = tuple(Q[:3, :3]@g.v[i]+Q[:3, 3])
FOLLOW = {}          # part -> (leading part, degrees of the leader, degrees of the part)
def follow(cyl, rod, lead, foot, eye, hinge, lo, hi):
    """a ram between foot (x, z) and an eye that turns with the part lead about hinge: how far cylinder and rod turn (degrees about +y) for every angle of the leader"""
    f, e, h = map(np.array, (foot, eye, hinge)); a = np.linspace(lo, hi, 13); t = np.radians(a); d = e-h; P = h+np.stack([d[0]*np.cos(t)+d[1]*np.sin(t), d[1]*np.cos(t)-d[0]*np.sin(t)], 1)-f; k = np.degrees(np.arctan2(*(e-f)[::-1])-np.arctan2(P[:, 1], P[:, 0])); k = (k+180) % 360-180; L = np.hypot(*P.T)
    FOLLOW[cyl], FOLLOW[rod] = (lead, a, k), (lead, a, k-a); return L
def ram(g, n, child, foot, eye, hinge, lo, hi, r=.075, y=0., c='a_dark'):
    """straight ram in the x-z plane of the current frame: cylinder 'ram'+n on the current part, chrome rod 'rod'+n on part child"""
    L = follow('ram'+n, 'rod'+n, child, foot, eye, hinge, lo, hi); f, e = V((foot[0], y, foot[1])), V((eye[0], y, eye[1])); d = (e-f).normalized(); q = min(L)-.10; assert max(L) < 2*q-.05, (n, L)          # both halves as long as the closed ram allows; they still overlap when it is open
    with g.part('ram'+n, f): g.cyl(f-V((0, r*1.1, 0)), f+V((0, r*1.1, 0)), r*.9, n=14, mat='a_steel'); g.cyl(f, f+d*q, r, n=18, mat=c); g.cyl(f+d*(q-.07), f+d*q, r*1.18, n=18, mat='a_dark'); g.tube([f+d*.10+V((0, r, 0)), f+d*.12+V((0, r*1.5, 0)), f+d*(q-.12)+V((0, r*1.5, 0)), f+d*(q-.08)+V((0, r, 0))], .010, 6, 'a_steel')
    with g.part('rod'+n, e): g.cyl(e-V((0, r*1.0, 0)), e+V((0, r*1.0, 0)), r*.85, n=14, mat='a_steel'); g.cyl(e-d*q, e, r*.62, n=16, mat='a_chrome')
    g.piv['rod'+n] = child, g.piv['rod'+n][1]

# ------------------------------------------------------------------ one texture set per vehicle
LOOSE = {'a_mark', 'a_window', 't_clear', 'a_glow', 'a_screen', 'c_red', 'c_lit'}          # keep materials of their own: markings stay sharp, glass stays clear, lamps and screens shine
ROLL = re.compile(r'(wheel|roller|idler|sprocket)[LR]\d*'); GAP = 40.          # parts that turn endlessly lie on their side in the bake, or dust and mud would stick to one half; GAP: metres between the parts while they are baked
base = lambda m: m.rstrip('#~')
def twin(p, piv):
    """-> the part whose shape and textures this one shares, and how it is laid over it"""
    m = p and re.fullmatch(r'(wheel|roller|idler|steer|track|jack|can|cover)([LR]?)(\d*)', p); q = m and next(k for k in piv if k and re.fullmatch(m[1]+r'L?\d*', k)); return (q, '' if m[2] != 'R' else 'mirror' if m[1] == 'track' else 'turn') if m else (p, '')
def pick(g, ids, at=lambda k, v: v, names=lambda m: m.rstrip('#')):
    """some faces of a Geo as a Geo of its own; at(part, points) moves them -> the Geo, number of every point in the old one"""
    h = Geo(); W = np.array(g.v, float).reshape(-1, 3); no = {}
    for i in ids:
        for v in g.f[i]:
            if v not in no: no[v] = len(no), g.p[i]
    k = list(no); Q = np.empty((len(k), 3)); own = [no[v][1] for v in k]
    for p in set(own): q = [j for j, r in enumerate(own) if r == p]; Q[q] = at(p, W[[k[j] for j in q]])
    h.v = [tuple(q) for q in Q.tolist()]; h.f = [tuple(no[v][0] for v in g.f[i]) for i in ids]; h.m = [names(g.m[i]) for i in ids]; h.p = [None]*len(ids); h.uv = {n: g.uv[i] for n, i in enumerate(ids) if i in g.uv}; return h, k
def round_off(o):
    """'~' faces next to each other shade as one round surface"""
    bm = bmesh.new(); bm.from_mesh(o.data); S = [m.name[-1] == '~' for m in o.data.materials]
    for e in bm.edges:
        if len(e.link_faces) == 2 and all(S[f.material_index] for f in e.link_faces) and e.calc_face_angle(9) < 1.45: e.smooth = True
    names = [base(m.name) for m in o.data.materials]; keep = list(dict.fromkeys(names))
    k = np.array([keep.index(names[f.material_index]) for f in bm.faces], np.int32); bm.to_mesh(o.data); bm.free(); o.data.materials.clear(); [o.data.materials.append(D.materials[m]) for m in keep]; o.data.polygons.foreach_set('material_index', k)          # clear() sets every face back to the first material
def apart(o):
    """two faces of different shapes in exactly the same plane flicker in every game and shade black: the later one steps back a millimetre -> pairs found in each round"""
    me = o.data; found = []
    for k in range(8):
        W = [v.co.copy() for v in me.vertices]; Q = [tuple(p.vertices) for p in me.polygons]; N = [p.normal.copy() for p in me.polygons]; tree = BVHTree.FromPolygons(W, Q, epsilon=0.); move = {}; n = 0
        for f, q in enumerate(Q):
            P = [W[i] for i in q]; c = sum(P, V())/len(P); lose = set()
            for a, b in [(p, c) for p in P]+[((p+r)/2, c) for p, r in zip(P, P[1:]+P[:1])]+[(c, c)]:
                L = (b-a).length; a = a+(b-a)*(min(.5, .012/L) if L > 1e-6 else 0)
                for _, _, g, _ in tree.find_nearest_range(a, 4e-5):
                    if g is not None and g != f and N[f].dot(N[g]) > .9995 and not set(q) & set(Q[g]): lose.add(max(f, g))
            for g in lose:
                n += 1
                for i in Q[g]: move.setdefault(i, {})[tuple(round(x, 2) for x in N[g])] = N[g]
        found.append(n)
        if not n: break
        for i, D_ in move.items(): me.vertices[i].co = W[i]-sum(D_.values(), V())*(.0007+.0002*k)
        me.update()
    return found
FAR = 18.          # metres after which a ray counts as free; longer than any room, or the insides of houses stay
LUCK = np.random.default_rng(7); EDGE, NEAR = .010, .9          # roundness of sharp edges, reach of the contact shadow
def out(cast, p, d):
    """does this ray get away? Houses (FAR > 99) stand on the ground: what goes down has to find a second way from there"""
    if FAR < 99 or d[2] >= 0: return cast(p, d, FAR)[0] is None
    L = (p[2]+.02)/-d[2]
    if L <= 0 or cast(p, d, L)[0] is not None: return False
    e = LUCK.normal(size=3); e[2] = abs(e[2])+.2; return cast([p[0]+d[0]*L, p[1]+d[1]*L, -.015], (e/np.linalg.norm(e)).tolist(), FAR)[0] is None
def unseen(o, n=44):
    """faces that no ray can leave go: undersides of boxes that stand on something, pipes inside walls; the rest is cut into triangles"""
    T, p, _ = E.facets(o); cast = E.soup(T); r = np.random.default_rng(5); N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; free = np.zeros(len(o.data.polygons), bool)
    for _ in range(n):
        i = np.flatnonzero(~free[p]); b = np.sort(r.random((len(i), 2)), 1); P = T[i, 0]*b[:, :1]+T[i, 1]*(b[:, 1:]-b[:, :1])+T[i, 2]*(1-b[:, 1:]); d = r.normal(size=(len(i), 3)); d *= (np.where(np.einsum('ij,ij->i', d, N[i]) < 0, -1, 1)/np.linalg.norm(d, axis=1))[:, None]; free[p[i[[out(cast, a, c) for a, c in zip((P+N[i]*.0015).tolist(), d.tolist())]]]] = True
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~free)], context='FACES'); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free(); return int((~free).sum())
def sky(o, n=10):
    """share of rays from every triangle that get away: how well it can be seen"""
    T, p, _ = E.facets(o); cast = E.soup(T); r = np.random.default_rng(6); N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; clear = np.zeros(len(T))
    for _ in range(n): b = np.sort(r.random((len(T), 2)), 1); P = T[:, 0]*b[:, :1]+T[:, 1]*(b[:, 1:]-b[:, :1])+T[:, 2]*(1-b[:, 1:]); d = r.normal(size=(len(T), 3)); d *= (np.where(np.einsum('ij,ij->i', d, N) < 0, -1, 1)/np.linalg.norm(d, axis=1))[:, None]; clear += [out(cast, a, c) for a, c in zip((P+N*.0015).tolist(), d.tolist())]
    return clear/n
def wire(name, im, relief):
    """copy of a procedural material for the bake: patterns hang on the attribute 'rest', three outputs in turn: colour, (contact shadow, roughness, metal), relief"""
    m = D.materials[name].copy(); t = m.node_tree; n = object.__new__(materials.N); n.t, n.m = t, m; out = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL' and q.is_active_output); L = t.links.new
    for q in list(t.nodes):
        if q.type == 'TEX_COORD':
            for k, s in (('Object', n('ShaderNodeAttribute', attribute_name='rest', out=1)), ('UV', n('ShaderNodeUVMap', uv_map='UVMap'))): [L(s, l.to_socket) for l in list(q.outputs[k].links)]
        if q.type == 'UVMAP' and not q.uv_map: q.uv_map = 'UVMap'
        if q.type == 'TEX_IMAGE' and not q.inputs[0].is_linked: L(n('ShaderNodeUVMap', uv_map='UVMap'), q.inputs[0])
    b = next((q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'), None); assert b, name+' has no paint to press'; val = lambda k: b.inputs[k].links[0].from_socket if b.inputs[k].is_linked else tuple(b.inputs[k].default_value)[:3] if k == 'Base Color' else b.inputs[k].default_value
    if relief:                                                                          # sharp edges of the light body get the roundness of real ones
        e = n('ShaderNodeBevel', EDGE, samples=6)
        for q in [q for q in t.nodes if q.type == 'BUMP' and not q.inputs['Normal'].is_linked] or [b]: L(e, q.inputs['Normal'])
    ao = n('ShaderNodeAmbientOcclusion', Distance=NEAR, samples=8, out=1); o = [n('ShaderNodeEmission', val('Base Color')), n('ShaderNodeEmission', n('ShaderNodeCombineColor', ao, val('Roughness'), val('Metallic'))), out.inputs[0].links[0].from_socket]; k = n('ShaderNodeTexImage', image=im).node; t.nodes.active = k; k.select = True; return m, lambda i: L(o[i], out.inputs[0])
DRAFT = int(os.environ.get('DRAFT', 1))          # 4 = quick look: a quarter of the pixels, a quarter of the samples
def chip():
    """the graphics card bakes, unless the environment says GPU=0"""
    if os.environ.get('GPU', '1') == '1': use_card(bpy.context.scene)
def press(name, g, px=4096, dense=lambda part, c, n: 1., spp=12):
    """rig of a vehicle -> its body, with every part on its hinge. All paint, wear, dust, relief and contact shadow goes into the texture set <name>_skin; twins share one mesh"""
    t0 = time.time(); whole, px, spp = px, max(256, px//DRAFT), max(1, spp//DRAFT); piv = {None: (None, Matrix()), **g.piv}; deep = lambda p: 0 if p is None else 1+deep(piv[p][0]); piv = {p: piv[p] for p in sorted(piv, key=deep)}; same = {p: twin(p, g.piv) for p in piv}; real = [p for p in piv if same[p] == (p, '')]; no = {p: i for i, p in enumerate(real)}; LAY = Matrix.Rotation(math.pi/2, 4, 'X'); C_ = bpy.context
    turn = lambda M, v: np.asarray(v)@np.array(M)[:3, :3].T+np.array(M)[:3, 3]; rolls = lambda p: bool(p and ROLL.fullmatch(p))
    away = lambda p, v: turn(Matrix.Translation((0, GAP*no[p], 0)) @ (LAY @ piv[p][1].inverted() if rolls(p) else Matrix()), v); back = lambda p, v: turn((LAY.inverted() if rolls(p) else piv[p][1].inverted()) @ Matrix.Translation((0, -GAP*no[p], 0)), v)
    ids = lambda f: [i for i, (m, p) in enumerate(zip(g.m, g.p)) if p in no and f(m)]; (J, pts), S = pick(g, ids(lambda m: m[-1] != '#' and base(m) not in LOOSE), away), ids(lambda m: m[-1] == '#' and base(m) not in LOOSE); J = J.obj('J'); S = pick(g, S, away)[0].obj('S') if S else None
    if getattr(g, 'track', 0): v0, k = g.track; q = (np.array(pts)-v0)//k; J.data.attributes.new('link', 'INT', 'POINT').data.foreach_set('value', np.where((q >= 0) & (np.array(pts) < v0+k*len(path())), q, -1).astype(np.int32))
    round_off(J); near = apart(J); E_solid([J], [], collections.defaultdict(lambda: dict(alpha=1)), set()); gone = unseen(J)
    for o in filter(None, (J, S)): v = E.points(o, False); i = np.round(v[:, 1]/GAP).astype(int); lie = np.array([rolls(p) for p in real])[i]; v[:, 1] -= GAP*i; v[:, 2] += .45*lie; o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.astype(np.float32).ravel())
    def want(c, N, clear):
        part = np.round(c[:, 1]/GAP).astype(int); c = c-np.outer(part, (0, GAP, 0)); return np.array([(1.5 if rolls(real[i]) else 1.)*(.55 if n[2] < -.7 and z[2] < 1.6 and not rolls(real[i]) else 1.)*dense(real[i], z, n) for i, z, n in zip(part, c, N)])*(np.clip(.3+1.1*clear, .3, 1) if FAR < 99 else np.clip(.18+1.6*clear, .18, 1))
    unfold(J, name, whole, want, '%s faces in one plane moved apart, %d hidden faces gone' % (near, gone)); burn(J, S, name, px, spp); me = J.data; U = me.uv_layers; q = len(me.polygons); s = C_.scene
    # ---- parts again, each in the frame of its hinge
    me.materials.clear(); me.materials.append(new(name+'_skin')[0]); me.polygons.foreach_set('material_index', np.zeros(q, np.int32)); U.remove(U['UVMap']); U['bake'].name = 'UVMap'; X = ids(lambda m: base(m) in LOOSE); mesh = {}; out = {}
    for p in real:
        o = J.copy(); o.data = me.copy(); s.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if round(f.calc_center_median().y/GAP) != no[p]], context='FACES'); bm.to_mesh(o.data); bm.free(); v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); o.data.vertices.foreach_set('co', back(p, v.reshape(-1, 3)).astype(np.float32).ravel()); x = [i for i in X if g.p[i] == p]; o.data.attributes.remove(o.data.attributes['rest'])
        if x: y = pick(g, x, lambda _, v: turn(piv[p][1].inverted(), v))[0].obj('x'); round_off(y); [k.select_set(k in (o, y)) for k in D.objects]; C_.view_layer.objects.active = o; bpy.ops.object.join()
        o.data.update(); mesh[p, ''] = o.data; o.data.name = name+('_'+p if p else ''); D.objects.remove(o)
    for p, (par, F) in piv.items():
        q, how = key = same[p]
        if key not in mesh:
            r = F.to_3x3().to_4x4(); mesh[key] = mesh[q, ''].copy(); mesh[key].transform(Matrix.Diagonal((1, -1, 1, 1)) if how == 'mirror' else r.inverted() @ Matrix.Rotation(math.pi, 4, 'Z') @ r)
            if how == 'mirror': mesh[key].flip_normals()
        o = D.objects.new(name+('_'+p if p else ''), mesh[key]); s.collection.objects.link(o); out[p] = o; L = piv[par][1].inverted() @ F if p else Matrix(); o.location = L.translation; o.delta_rotation_euler = L.to_euler()
        if p: o.parent = out[par]
    for p in [p for p in out if p and p[:5] == 'track']:          # four shapes on the way to the next link, driving forward: 'run4' looks like the rest shape again
        o = out[p]; me = o.data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); k = np.empty(len(v), np.int32); me.attributes['link'].data.foreach_get('value', k); assert (k >= 0).all(); o.shape_key_add(name='Basis'); A0 = [M.inverted() for M in chain(path())]
        for j in range(1, 5): Q = np.array([M @ I for M, I in zip(chain(path(-j/4)), A0)])[k]; w = np.einsum('nij,nj->ni', Q[:, :3, :3], v*(1, 0, 1))+Q[:, :3, 3]; w[:, 1] = v[:, 1]; o.shape_key_add(name='run%d' % j).data.foreach_set('co', w.astype(np.float32).ravel())
    for m in {o.data for o in out.values()}: 'link' in m.attributes and m.attributes.remove(m.attributes['link'])
    [D.objects.remove(o) for o in (J, S) if o]; print('PRESSED %s in %.0f s' % (name, time.time()-t0), flush=True); return out[None]
def unfold(J, name, whole, want, note=''):
    """cuts a body open and lays it on its sheet, the uv map 'bake'. want(centres, normals, share of the sky they see) -> how fine every triangle shall be"""
    t0 = time.time(); C_ = bpy.context
    me = J.data; C_.view_layer.objects.active = J; [o.select_set(o == J) for o in D.objects]; U = me.uv_layers; U.active = U.new(name='bake'); U['bake'].active_render = True; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0., correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    q = len(me.polygons); get = lambda k, w: (lambda a: (me.polygons.foreach_get(k, a), a.reshape(q, w))[1])(np.empty(q*w, np.float32)); c, N, area = get('center', 3), get('normal', 3), get('area', 1)[:, 0]; F = np.repeat(np.arange(q), 3); uv = np.empty(q*6, np.float32); U['bake'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).astype(float); vi = np.empty(q*3, np.int32); me.loops.foreach_get('vertex_index', vi); flat = lambda u: (lambda t: np.abs((t[:, 1, 0]-t[:, 0, 0])*(t[:, 2, 1]-t[:, 0, 1])-(t[:, 2, 0]-t[:, 0, 0])*(t[:, 1, 1]-t[:, 0, 1]))/2)(u.reshape(-1, 3, 2))
    isl = islands(vi, uv, F); a2 = flat(uv); one = math.sqrt(area.sum()/a2.sum())          # metres per unit of the sheet
    want = want(c, N, sky(J)); k = isl.max()+1; f = np.bincount(isl, area*want, k)/np.maximum(np.bincount(isl, area, k), 1e-12); size = np.sqrt(np.bincount(isl, area, k)/np.maximum(np.bincount(isl, a2, k), 1e-12))/one; i = isl[F]; mid = np.stack([np.bincount(i, uv[:, j], k)/np.bincount(i, None, k) for j in (0, 1)], 1); uv = long_ones((uv-mid[i])*(f*np.clip(size, .2, 5))[i][:, None], i, k)+mid[i]; U['bake'].data.foreach_set('uv', uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION', margin=1.6/whole, shape_method=os.environ.get('PACK', 'AABB')); bpy.ops.object.mode_set(mode='OBJECT'); U['bake'].data.foreach_get('uv', x := np.empty(q*6, np.float32)); fill = flat(x).sum(); print('SHEET %s: %d triangles, %.2f m2, %d islands, %.0f%% of the sheet used, %.0f pixels a metre  %s  %.0f s' % (name, q, area.sum(), k, 100*fill, whole*math.sqrt(fill/area.sum()), note, time.time()-t0), flush=True)
def burn(J, S, name, px, spp):
    """bakes the paint of J, and of the small parts S on top of it, into the texture set <name>_skin"""
    t0 = time.time(); C_ = bpy.context
    E.cycles(); chip(); s = C_.scene; s.cycles.samples = spp; b = s.render.bake; b.margin_type = 'EXTEND'; b.cage_extrusion = .040; b.max_ray_distance = .044; im = D.images.new(name, px, px, alpha=True, float_buffer=True, is_data=True); R = []; W = {}
    for o in filter(None, (J, S)):
        for i, m in enumerate(o.data.materials): W[o, i] = wire(base(m.name), im, o == J); o.data.materials[i] = W[o, i][0]
    for i in range(3):
        [w[1](i) for w in W.values()]; kind = 'NORMAL' if i == 2 else 'EMIT'; im.generated_color = (0, 0, 0, 0); S and setattr(S, 'hide_render', True); [o.select_set(o == J) for o in D.objects]; C_.view_layer.objects.active = J; bpy.ops.object.bake(type=kind, margin=6, use_clear=True, uv_layer='bake', use_selected_to_active=False)
        if S: S.hide_render = False; S.select_set(True); bpy.ops.object.bake(type=kind, margin=0, use_clear=False, uv_layer='bake', use_selected_to_active=True, cage_extrusion=.040, max_ray_distance=.044)
        a = np.empty(px*px*4, np.float32); im.pixels.foreach_get(a); R.append(a.reshape(px, px, 4).copy()); print('  %s pass %d  %.0f s' % (name, i, time.time()-t0), flush=True)
    full = R[0][..., 3] > .5; [a.__setitem__(~full, a[full].mean(0)) for a in R]; h = [E.shrink(R[1][..., i], 2) for i in range(3)]; E.merge('materials.json', {name+'_skin': E.keep(name+'_skin', dict(color=R[0][..., :3], ao=h[0], rough=h[1], metal=h[2], normal=R[2][..., :3], alpha=1., spec=.45), True)}); D.images.remove(im)
def long_ones(x, i, k):
    """islands much longer than wide lie along the sheet, and the ones that would shrink all others give up detail along their length"""
    s = [np.bincount(i, w, k) for w in (x[:, 0]**2, x[:, 1]**2, x[:, 0]*x[:, 1])]; a = .5*np.arctan2(2*s[2], s[0]-s[1]); r = np.hypot((s[0]-s[1])/2, s[2]); m = (s[0]+s[1])/2; thin_ = m+r > 9*np.maximum(m-r, 1e-12); a = np.where(thin_, a, 0.)[i]; x = np.stack([x[:, 0]*np.cos(a)+x[:, 1]*np.sin(a), x[:, 1]*np.cos(a)-x[:, 0]*np.sin(a)], 1)
    L = np.zeros((k, 2)); [np.maximum.at(L[:, j], i, np.abs(x[:, j])) for j in (0, 1)]; T = x.reshape(-1, 3, 2); A = np.abs((T[:, 1, 0]-T[:, 0, 0])*(T[:, 2, 1]-T[:, 0, 1])-(T[:, 2, 0]-T[:, 0, 0])*(T[:, 1, 1]-T[:, 0, 1])).sum()/2; return x*np.minimum(1, 1.05*math.sqrt(A)/np.maximum(2*L, 1e-9))[i]
def islands(vi, uv, F):
    """connected pieces of a sheet -> number of the piece of every face"""
    _, a = np.unique(np.c_[vi, np.round(uv*2**17).astype(np.int64)], axis=0, return_inverse=True); a = a.ravel(); g = np.arange(F.max()+1)
    while True:
        lo = np.full(a.max()+1, len(g)); np.minimum.at(lo, a, g[F]); h = g.copy(); np.minimum.at(h, F, lo[a]); h = np.minimum(h, h[h])
        if (h == g).all(): return np.unique(g, return_inverse=True)[1].ravel()
        g = h
E.CUT = True; E_solid, raw = E.solid, lambda O: [o for o in O if not any(m.name.endswith('_skin') for m in o.data.materials)]; E.solid = lambda objs, moving, *a: E_solid(raw(objs), raw(moving), *a)          # pressed bodies went through it before their bake

# ------------------------------------------------------------------ the vehicles
def built(f, *a, **k): g = Geo(); f(g, *a, **k); return g
def shove(g, pick, move, to=None):
    """shapes of the body that pass pick(lowest, highest corner, material) get their corners from move(point), or go to the part 'to'"""
    n = 0
    for j, a, b, lo, hi, m in list(pieces(g)):
        if g.p[a] is None and pick(lo, hi, base(m)):
            n += 1
            if to: g.p[a:b] = [to]*(b-a)
            else:
                for i in {i for f in g.f[a:b] for i in f}: g.v[i] = tuple(move(*g.v[i]))
    assert n, 'nothing to shove'; return n
def room(g):
    """heavy lorries: the front tyres can steer 32 degrees. Springs and dampers sit further in, brake chambers with their hose turn with the wheel, steps hang ahead of and behind the front wheel"""
    W = {k: F.translation for k, (_, F) in g.piv.items() if k.startswith('steer') and k[5:6] in 'LR' and len(k) > 6}; X = max(w.x for w in W.values())
    for k, w in W.items():
        s = 1 if w.y > 0 else -1; h = abs(w.y); side_ = lambda lo, hi: sorted((abs(lo[1]), abs(hi[1]))) if lo[1]*hi[1] > 0 and lo[1]*s > 0 else (0, 9); near = lambda lo, hi: abs((lo[0]+hi[0])/2-w.x) < .5 and lo[2] > .5 and hi[2] < 1.3
        shove(g, lambda lo, hi, m: near(lo, hi) and hi[0] < w.x-.15 and (side_(lo, hi)[0] > h-.40 and side_(lo, hi)[1] < h-.17 or side_(lo, hi)[0] < .46 and abs(side_(lo, hi)[1]-h+.28) < .04 and hi[0]-lo[0] < .16), None, k)
        shove(g, lambda lo, hi, m: near(lo, hi) and side_(lo, hi)[0] > h-.50 and side_(lo, hi)[1] < h-.27, lambda x, y, z: (x, y-s*.22, z))
    step = lambda lo, hi, m, a, b: m == 'a_steel' and 1.44 < min(abs(lo[1]), abs(hi[1])) and max(abs(lo[1]), abs(hi[1])) < 1.62 and .72 < lo[2] and hi[2] < 1.21 and lo[0] > a and hi[0] < b
    F = [(lo[0], hi[0]) for _, a, _, lo, hi, m in pieces(g) if g.p[a] is None and step(lo, hi, base(m), X-.2, X+.7)]; R = [(lo[0], hi[0]) for _, a, _, lo, hi, m in pieces(g) if g.p[a] is None and step(lo, hi, base(m), X-1.1, X-.2)]
    for L, a, b, t in ((F, X+.80, X+1.22, (.02, .40)), (R, X-1.18, X-.80, (.06, .32))):
        x0, x1 = min(q[0] for q in L), max(q[1] for q in L); z = max(hi[2] for _, q, _, lo, hi, m in pieces(g) if g.p[q] is None and step(lo, hi, base(m), x0-.01, x1+.01))
        shove(g, lambda lo, hi, m: step(lo, hi, m, x0-.01, x1+.01), lambda x, y, z: (a+(x-x0)*(b-a)/(x1-x0), y, z))
        for s in (-1, 1):          # the boards hang on brackets under the cab
            for e in t: T.bx(g, a+e-.012, a+e+.012, *sorted((s*1.42, s*1.54)), max(z, 1.185)-.012, max(z, 1.185)+.012, 'a_steel', .003); L is R and T.bx(g, a+e-.012, a+e+.012, *sorted((s*1.515, s*1.54)), z-.02, 1.19, 'a_steel', .003)
def lorry_(g, jacks=()):
    """what the heavy lorries share: steering wheel, support legs"""
    carve(g, 'steering', ((5.12, .46, 1.84), (5.43, .98, 2.25)), (5.28, .72, 2.04), (math.sin(-.95), 0, math.cos(-.95)))
    for x, s in jacks: k = 'LR'[s < 0]; n = 1+sum(p.startswith('jack'+k) for p in g.piv); y = s*2.0; carve(g, 'jack%s%d' % (k, n), lambda j, lo, hi, m: m != 'a_wood' and hi[2] < .48 and abs((lo[0]+hi[0])/2-x) < .3 and abs((lo[1]+hi[1])/2-y) < .4 and lo[2] > .05, (x, y, .47))
    if jacks: carve(g, 'planks', lambda j, lo, hi, m: m == 'a_wood' and hi[2] < .11)
    L = list(pieces(g)); W = lambda q: [g.v[i] for i in sorted({i for f in g.f[q[1]:q[2]] for i in f})]          # mudguards are two sheets, one in the other: close the slit between them on both long sides
    for q, w in zip(L, L[1:]):
        if q[2]-q[1] == w[2]-w[1] == 42 and q[5] != w[5] == 'a_dark' and len(W(q)) == len(W(w)) == 60:
            A_, B_ = W(q), W(w); mid = (q[3][1]+q[4][1])/2
            old, g.cur = g.cur, g.p[q[1]]
            for r in (0, 45): R = [[tuple(x) for x in A_[r:r+15]], [tuple(x) for x in B_[r:r+15]]]; up = (V(R[0][1])-V(R[0][0])).cross(V(R[1][0])-V(R[0][0])).y*(R[0][0][1]-mid) > 0; g.add(R[0]+R[1], [(k, k+1, k+16, k+15) if up else (k+15, k+16, k+1, k) for k in range(14)], 'a_dark')
            g.cur = old
    room(g); return g
def launcher():
    g = lorry_(built(T.launcher), [(x, s) for x in (3.17-1.62, -5.02) for s in (1, -1)]); g.piv['tubes'] = 'turn', g.piv['tubes'][1]; e = (T.PIV[0]+T.RAMB[0], T.PIV[1]+T.RAMB[1]-.04); f = (T.RAMA[0], T.RAMA[1]+.22)
    for k in 'LR': g.piv['barrel'+k] = 'turn', g.piv['barrel'+k][1]; g.piv['rod'+k] = 'tubes', g.piv['rod'+k][1]; follow('barrel'+k, 'rod'+k, 'tubes', f, e, T.PIV, -50, 0); [tilt(g, p+k, -math.atan2(e[1]-f[1], e[0]-f[0])) for p in ('barrel', 'rod')]          # the film lays them flat and turns them for every picture
    for i, (y, z) in enumerate(T.TUBES): g.piv['cover%d' % i] = 'tubes', g.piv['cover%d' % i][1] @ Matrix.Translation((T.LEN-.57, y, z)); g.piv['can%d' % (i+1)] = 'tubes', g.piv['can%d' % (i+1)][1]
    return g
def loader():
    """the film's reload lorry with a new crane that really folds: column, arm, jib, hook, two rams"""
    g = lorry_(built(T.loader), [(1.95, 1), (1.95, -1)]); j0 = next(j for j, a, b, lo, hi, m in pieces(g) if abs(hi[2]-T.ZD-.5) < .02 and abs(lo[0]-2.19) < .02); carve(g, None, lambda j, lo, hi, m: j > j0 and hi[2] > 2.95); c = 'a_camo'; A_, B_, C_ = (0, 2.35), (1.645, 4.10), (4.21, 3.55); P = lambda q, y=0: V((q[0], y, q[1])); a, b, k = P(A_), P(B_), P(C_)
    with g.at((2.55, 0, T.ZD), rz=math.atan2(1.45, -3.95)), g.part('crane', (0, 0, .5), UP):
        g.lathe([(.26, .5), (.26, .56), (.21, .60), (.19, 2.12)], 24, c, False, False); T.bolts(g, T.ring_((0, 0, .56), UP, .235, 10), UP, .012); [g.lathe([(.215, z), (.225, z+.01), (.225, z+.05), (.215, z+.06)], 24, 'a_dark', False, False) for z in (1.0, 1.62)]; T.bx(g, -.24, .24, -.23, .23, 2.08, 2.22, c, .02); [K.side(g, [(-.24, 2.20), (.24, 2.20), (.13, 2.50), (-.13, 2.50)], *sorted((s*.155, s*.215)), c, .008) for s in (-1, 1)]; g.cyl((0, -.25, 2.35), (0, .25, 2.35), .065, n=16, mat='a_steel')
        f1 = (.36, 1.22); [K.side(g, [(.16, 1.06), (.40, 1.16), (.40, 1.28), (.16, 1.36)], *sorted((s*.085, s*.115)), c, .005) for s in (-1, 1)]; [T.hose(g, (.02, y, 2.08), (.20, y*1.5, 1.15), .013, .12, out=((-1, 0, .4), (-.6, 0, -1))) for y in (-.12, .12)]
        e1 = a.lerp(b, .50)+V((.12, 0, -.12)); ram(g, 'A', 'arm', f1, (e1.x, e1.z), A_, -28, 46, .078)
        def beam(p, q, w0, w1, y0, y1):          # welded box arm: tapering, with bosses at both joints and a rib on every side
            d = (q-p).normalized(); u = d.cross(V((0, -1, 0))); L = (q-p).length; at = lambda x, z, y: p+d*x+u*z+V((0, y, 0)); g.loft([[tuple(at(x, z*w, y*v)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, w, v in ((-.05, w0*.7, y0), (.12, w0, y0), (L-.14, w1, y1), (L+.05, w1*.75, y1))], c); [g.cyl(o-V((0, v*1.25, 0)), o+V((0, v*1.25, 0)), r, n=16, mat='a_dark') for o, v, r in ((p, y0, w0*.95), (q, y1, w1*.95))]
            [T.bolts(g, [at(x, z, s*(y0+(y1-y0)*x/L)) for x in np.arange(.3, L-.2, .24) for z in (-w1*.55, w1*.55)], (0, s, 0), .010) for s in (-1, 1)]; return at
        with g.part('arm', a):
            at = beam(a, b, .165, .135, .125, .105); f2 = at(.95, .245, 0); [K.side(g, [(at(x, z, 0).x, at(x, z, 0).z) for x, z in ((.76, .12), (1.14, .12), (1.02, .30), (.88, .30))], *sorted((s*.085, s*.11)), c, .005) for s in (-1, 1)]; [K.side(g, [(at(x, z, 0).x, at(x, z, 0).z) for x, z in ((.92, -.10), (1.42, -.10), (1.31, -.24), (1.10, -.26))], *sorted((s*.085, s*.11)), c, .005) for s in (-1, 1)]; g.tube([at(x, .02, .15) for x in (.1, 2.2)], .013, 6, 'a_rubber'); g.tube([at(x, -.03, .15) for x in (.1, 2.2)], .013, 6, 'a_rubber'); [T.bx(g, *(lambda q: (q.x-.03, q.x+.03, .12, .165, q.z-.05, q.z+.05))(at(x, 0, 0)), 'a_steel', .004) for x in (.5, 1.1, 1.7)]; T.mark(g, 'haz', at(1.55, 0, -.119), at(1, 0, 0)-at(0, 0, 0), at(0, 1, 0)-at(0, 0, 0), .5, .12)
            db = (k-b).normalized(); e2 = b+db*.28+db.cross(V((0, -1, 0)))*.28; ram(g, 'B', 'jib', (f2.x, f2.z), (e2.x, e2.z), B_, -8, 95, .066)
            with g.part('jib', b):
                at = beam(b, k, .125, .085, .095, .075); [K.side(g, [(at(x, z, 0).x, at(x, z, 0).z) for x, z in ((.05, .08), (.55, .08), (.36, .34), (.20, .34))], *sorted((s*.075, s*.10)), c, .005) for s in (-1, 1)]; T.mark(g, 'warn', at(1.2, 0, -.090), at(1, 0, 0)-at(0, 0, 0), at(0, 1, 0)-at(0, 0, 0), .15); g.tube([at(x, 0, .115) for x in (.1, 2.45)], .011, 6, 'a_rubber')
                with g.part('hook', k), g.at(tuple(k)): g.links([(0, 0, -.04), (0, 0, -.62)], .020, 'a_steel'); g.lathe([(.004, -.60), (.05, -.60), (.075, -.63), (.075, -.76), (.05, -.79), (.004, -.79)][::-1], 16, 'a_yellow'); g.tube([(.085*math.sin(t), 0, -.89+.085*math.cos(t)) for t in np.linspace(-.3, 3.9, 12)], .024, 8, 'a_steel')
    return g
def radar():
    """fire control radar; the antenna folds down flat for driving"""
    g = lorry_(built(T.radar), [(x, s) for x in (1.55, -5.02) for s in (1, -1)]); p, F = g.piv['antenna']; o = V((-3.0, 0, T.ZD+.32)); q = lambda lo, hi, y, x0, x1, z0, z1: abs((lo[1]+hi[1])/2-y) < .02 and lo[0] > o.x+x0 and hi[0] < o.x+x1 and lo[2] > o.z+z0 and hi[2] < o.z+z1 and hi[1]-lo[1] < .19
    for y in (-.75, .75): carve(g, None, lambda j, lo, hi, m: m in ('a_dark', 'a_chrome') and q(lo, hi, y, -.95, -.2, .45, 2.12), of='turn')
    old = g.M, g.cur; g.M = Matrix.Translation(o); g.cur = 'turn'; [ram(g, k, 'antenna', (-.85, .55), (-.36, 1.98), (.10, 1.70), -66, 24, .07, y) for k, y in (('L', .75), ('R', -.75))]; g.M, g.cur = old; return g
def lorry():
    """one lorry for two vehicles: bed with sides, tailgate, canvas and crates, or a fuel tank"""
    a, b, t = (built(T.lorry, k) for k in ('canvas', 'open', 'tank')); same = lambda p, q: next(x[1] for x, y in zip(pieces(p), pieces(q)) if x[2]-x[1] != y[2]-y[1] or np.abs(x[3]-y[3]).max() > 1e-4 or np.abs(x[4]-y[4]).max() > 1e-4 or x[5] != y[5]); cab, bed = same(a, t), same(a, b); a.p[cab:] = ['bed']*(bed-cab)+['canvas']*(len(a.f)-bed)
    for k in ('bed', 'canvas'):
        with a.part(k): pass
    for h, i, k in ((b, bed, 'crates'), (t, cab, 'tank')):
        with a.part(k): K.stamp(a, pick(h, range(i, len(h.f)), names=lambda m: m)[0])
    carve(a, 'tailgate', ((-4.72, -1.3, 1.49), (-4.599, 1.3, 2.13)), (-4.625, 0, 1.50), of='bed'); a.piv.update({k: ('bed', a.piv[k][1]) for k in ('canvas', 'crates')}); return lorry_(a)
def net(g, a, b, r, seed=0):
    """rolled camouflage net with fewer and larger strips of cloth than in the film; every strip has a back of its own"""
    q = __import__('random').Random(seed); K.roll(g, a, b, r*.86, 'a_dark', seed, 2); a, b = V(a), V(b); d, s, t = K.frame_of(b-a); L = (b-a).length
    for i in range(int(1150*L)):
        k, u, w, h = q.uniform(0, TAU), q.uniform(-.01, L+.01), q.uniform(.015, .031), q.uniform(.04, .085); n = s*math.cos(k)+t*math.sin(k); e = (d*q.uniform(-1, 1)+(t*math.cos(k)-s*math.sin(k))*q.uniform(-1, 1)).normalized(); f = e.cross(n); o = a+d*u+n*r*q.uniform(.82, 1.); P = [o-f*w, o+f*w, o+e*h+n*q.uniform(0, .03)+f*w*.7, o+e*h+n*q.uniform(0, .03)-f*w*.7]; m = (P[1]-P[0]).cross(P[2]-P[0]).normalized()*.0008
        g.add([tuple(p) for p in P+[p-m for p in P]], [(0, 1, 2, 3), (7, 6, 5, 4)], ('a_green', 'a_green', 'a_cloth', 'a_bag')[i % 4])
    for u in (.22, .78): g.tube([a+d*L*u+(s*math.cos(k)+t*math.sin(k))*r*1.03 for k in np.linspace(0, TAU, 13)], .006, 5, 'a_rope', False)
def tank():
    K.net = net; g = built(K.tank); x, _, z = K.TRUNNION; carve(g, 'barrel', lambda j, lo, hi, m: lo[0] > x+.19 and hi[0] > x+.55 and lo[1] > -.17 and hi[1] < .17, (x+.2, 0, z), of='gun'); carve(g, 'hatchL', lambda j, lo, hi, m: lo[2] > 2.274 and hi[2] < 2.41 and abs(lo[0]+hi[0]+.44) < .9 and lo[0] > -.68 and hi[0] < .16 and lo[1] > .17 and hi[1] < .93, (-.62, .55, 2.31), of='turret'); old, g.cur = g.cur, 'turret'; g.cyl((-.22, .55, 2.255), (-.22, .55, 2.268), .318, n=20, mat='a_rubber'); g.cur = old; return g          # dark hole under the second hatch
SIT = .335          # seat of the gunners over the floor plate they put their boots on
def flak():
    STEER[0] = 0; g = built(K.flak, gen=None); STEER[0] = 1; o = V(K.FLAK_PIVOT)+V(K.FLAK_TRUNNION); [carve(g, 'barrel'+k, lambda j, lo, hi, m: lo[0] > o.x+.76 and hi[0] > o.x+1.63 and lo[1]*s > 0 and hi[1]*s > 0, (o.x+.9, s*.27, o.z), of='gun') for k, s in (('L', 1), ('R', -1))]
    for k, s in (('L', 1), ('R', -1)):          # the gunners turn these four hand wheels: 1 beside the seat, 2 in front of it
        for n, c, d, r in ((1, (-.12, s*.97, .60), (0, s, 0), .11), (2, (-.24, s*.70, .50), (-1, 0, 0), .085)): c = V(c)+V(K.FLAK_PIVOT); e = np.array([.105 if a else r+.03 for a in d]); carve(g, 'crank%s%d' % (k, n), (np.array(c)-e, np.array(c)+e), c, d, of='turn')
    return g
def jeep():
    g = built(K.jeep, mg=True)
    for s in (-1, 1):          # room for the front tyres to steer 30 degrees
        q = lambda lo, hi, a, b, y0, y1: a < lo[0] and hi[0] < b and hi[2] < .72 and lo[1]*s > 0 < hi[1]*s and min(abs(lo[1]), abs(hi[1])) > y0 and max(abs(lo[1]), abs(hi[1])) < y1
        shove(g, lambda lo, hi, m: q(lo, hi, 1.10, 1.30, .43, .51), lambda x, y, z: (x, y-s*.03, z)); shove(g, lambda lo, hi, m: q(lo, hi, .55, 1.57, .34, .455) and lo[2] < .45, lambda x, y, z: (x, y-s*.05, z))
    [carve_to(g, 'screen', ((.34, min(s*.69, s*.75), .97), (.42, max(s*.69, s*.75), 1.31))) for s in (-1, 1)]; carve(g, 'steering', ((-.05, .14, .86), (.20, .58, 1.16)), (.085, .36, 1.013), (-.866, 0, .5)); carve(g, 'mount', ((-.76, -.14, .57), (-.48, .14, 1.67)), (-.62, 0, 1.66), UP); g.piv['mg'] = 'mount', g.piv['mg'][1]; return g
def carve_to(g, name, box): F = g.piv[name]; carve(g, name, box); g.piv[name] = F          # more shapes for a part that exists
def generator(): g = Geo(); K.own(); K.generator(g, __import__('random').Random(3)); return g
def cabin(): return built(T.cabin)
def genset(): return built(T.genset)
BUILD = dict(launcher=launcher, loader=loader, radar=radar, cabin=cabin, genset=genset, lorry=lorry, tank=tank, flak=flak, generator=generator, jeep=jeep)
def count():
    from collections import Counter
    for k, f in BUILD.items():
        t = time.time(); g = f(); c, s, p, q = Counter(), Counter(), Counter(), 0
        for F, m, r in zip(g.f, g.m, g.p):
            n = len(F)-2
            if m[-1] == '#': q += n
            else: c[m] += n; p[r and re.sub(r'\d+$', '*', r)] += n
        print('COUNT %-11s %7d triangles, %6d pressed in  %s  %s  %.1f s' % (k, sum(c.values()), q, dict(p.most_common(9)), dict(c.most_common(6)), time.time()-t), flush=True)

def paints():
    for k in ('objects', 'materials', 'meshes', 'images'): D.batch_remove(getattr(D, k)[:])
    A.paints(); C.paints(); T.window(); K.own(); bpy.context.scene.render.fps = E.FPS; os.makedirs(E.TEX, exist_ok=True)
def marks():
    """materials that need no bake: the sheet of markings, screens, lamps, glass"""
    paints(); im = D.images.load(HERE+'/7_textures/army_marks.png'); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); c = a[..., :3]; Q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    E.merge('materials.json', {'a_mark': E.keep('a_mark', dict(color=np.where(c < .04045, c/12.92, ((c+.055)/1.055)**2.4), alpha=a[..., 3]*.94, rough=.62, metal=0., spec=.5)), 'a_screen': dict(color=[.01]*3, rough=.25, metal=0., alpha=1., spec=.5, emit='a_mark_color.png', strength=1.6), 'a_glow': dict(color=[.5, .05, .015], rough=.4, metal=0., alpha=1., spec=.5, emit=[1., .1, .03], strength=14.), **{k: E.keep(k, E.bake(k, [(u, 0, v) for u, v in Q], Q, 8, 8)) for k in ('a_window', 't_clear')}})
ROAD = {r'wheel[LR]\d': None, r'steer[LR]\d': (-32, 32), 'steering': (-540, 540), r'jack[LR]\d': ('slide', 'Z', 0, .2)}; GUN = {'mount': None, 'mg': (-45, 10)}
E.MOVES.update(launcher={**ROAD, 'turn': None, 'tubes': (-50, 0)}, loader={**ROAD, 'crane': None, 'arm': (-28, 46), 'jib': (-8, 95), 'hook': (-180, 180)}, radar={**ROAD, 'turn': None, 'antenna': (-66, 24)}, command_post={**ROAD, 'door': (0, 111.7)}, lorry={**ROAD, 'tailgate': (-115, 0)},
    tank={r'(wheel|roller|idler|sprocket)[LR]\d*': None, 'turret': None, 'gun': (-20, 6), 'barrel': ('slide', 'X', -.35, 0), 'hatchR': (0, 100), 'hatchL': (-110, 0), **GUN, 'mg': (-30, 10)}, flak={r'wheel[LR]\d': None, r'crank[LR]\d': None, 'turn': None, 'gun': (-85, 5), 'barrel.': ('slide', 'X', -.2, 0)}, jeep={**ROAD, r'steer[LR]\d': (-30, 30), 'screen': (0, 95), **GUN})
SWITCH = {'can': 'launch tube: hide it to show an empty place', 'cover': 'cap of a tube: hide it when the missile leaves', 'planks': 'lie on the ground under the support legs: hide them while the lorry drives', 'bed': 'flat bed with sides', 'canvas': 'cover of the bed: hide it and the crates show', 'crates': 'load on the bed', 'tank': 'fuel tank', 'mount': 'machine gun on its post: hide it for the plain jeep'}
E.NOTE.clear(); E.NOTE.update({'tubes': 'the two rams follow: see "follow" of barrelL/R and rodL/R', 'hook': 'hangs: turn it back by what arm and jib have turned', '_antenna': '-66 = folded flat for driving, 24 = upright', 'arm': 'rams follow, see "follow"', 'jib': 'rams follow, see "follow"', 'hatchR': 'open at rest; 100 = closed. First turn tank_mount by 90: the grips of the machine gun hang over this hatch', 'cabin_door': 'open at rest; 111.7 = closed', '_screen': '95 = folded down on the bonnet', 'barrel': 'recoil', 'barrelL': 'recoil', 'barrelR': 'recoil'})
def double(o, name, drop, also=()):
    """a second vehicle from the same meshes: the copy goes without the parts 'also', the first one without 'drop'"""
    L = [o, *o.children_recursive]; new_ = {q: q.copy() for q in L}
    for q, c in new_.items(): c.name = name+q.name[len(o.name):]; c.parent = new_.get(q.parent); bpy.context.scene.collection.objects.link(c)
    cut = lambda r, D_: [D.objects.remove(q) for q in [q for q in r.children_recursive if q.name[len(r.name)+1:] in D_]]; cut(o, drop); cut(new_[o], also); return new_[o]
def export(name, more={}, second=None, **roots):
    """bake, hinges and files of one vehicle: root = (builder, pixels of its sheet); second = (name, what the first goes without, what the second goes without)"""
    paints(); FOLLOW.clear(); R, y = [], 0.
    L = [press(k, f(), px) for k, (f, px) in roots.items()]; L += [double(L[0], *second)] if second else []
    for o in L: bpy.context.view_layer.update(); q = E.points(o); o.location.y = y-q[:, 1].min() if R else 0.; y = o.location.y+q[:, 1].max()+1.; R.append(o)
    E.MOVES[name].update({p: (round(float(k.min()), 2), round(float(k.max()), 2)) for p, (_, _, k) in FOLLOW.items()}); show = {o.name: t for r in R for o in r.children_recursive for w, t in SWITCH.items() if re.fullmatch(w+r'\d?', o.name.split('_')[-1]) and (w != 'mount' or name == 'jeep')}; E.export(name, R, more={**({'switch': show} if show else {}), **more}); J = E.load('parts.json')[name]
    for p, (lead, a, k) in FOLLOW.items(): J['parts'][name+'_'+p]['follow'] = dict(part=name+'_'+lead, table=[[round(float(x), 1), round(float(q), 2)] for x, q in zip(a, k)])
    E.merge('parts.json', {name: J})
CHAIN = lambda: dict(tracks=dict(links=len(path()), metres_per_link=round(float(line()[1][-1]/len(path())), 5), shapes=['run1', 'run2', 'run3', 'run4'], how='f = metres driven / metres_per_link, x = 4 * (f - floor(f)), k = floor(x): shape run(k+1) = x - k, shape run(k) = 1 - (x - k), all others 0', wheel_radius={'wheel': K.RUN['r'], 'roller': K.RUN['rr'], 'idler': K.RUN['idler'][2], 'sprocket': round(K.RUN['teeth']*K.RUN['pitch']/TAU, 4)}))
STAGE = dict(marks=marks, count=count, launcher=lambda: export('launcher', dict(wheel_radius=.64), launcher=(launcher, 4096)), loader=lambda: export('loader', dict(wheel_radius=.64), loader=(loader, 4096)), radar=lambda: export('radar', dict(wheel_radius=.64), radar=(radar, 4096)), post=lambda: export('command_post', dict(wheel_radius=.46), cabin=(cabin, 4096), genset=(genset, 2048)),
             lorry=lambda: export('lorry', dict(wheel_radius=.62), ('fuel_lorry', ('tank',), ('bed', 'tailgate', 'canvas', 'crates')), lorry=(lorry, 4096)), tank=lambda: export('tank', CHAIN(), tank=(tank, 4096)), flak=lambda: export('flak', dict(wheel_radius=.34, seats=dict(part='flak_turn', places=[[-.52, .80, .42], [-.52, -.80, .42]], how='top of the cushions, metres from the pivot of flak_turn in the axes of the whole model (x ahead, y left, z up), they turn with it. A gunner of soldiers.glb sits there with the clip gunner_left (+Y) or gunner_right (-Y) when his root is %.3f m below, on the floor plate' % SIT), crank_speed='with the gunner clips (10 s): crank 1 turns 3 times, crank 2 minus 4 times'), flak=(flak, 4096), generator=(generator, 1024)), jeep=lambda: export('jeep', dict(wheel_radius=.375), jeep=(jeep, 4096)))
if __name__ == '__main__':
    lighter()
    for s in sys.argv[sys.argv.index('--')+1:]: t = time.time(); STAGE[s](); print('STAGE %s done in %.0fs' % (s, time.time()-t), flush=True)
