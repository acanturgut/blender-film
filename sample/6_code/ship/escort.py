"""Escort ships: guided-missile destroyer, cruiser and replenishment ship. Local frame: x forward, y port, z up, waterline z = 0, midships x = 0, metres.
The destroyer was measured from photographs of the real class (eight solved cameras, a few centimetres to decimetres off)."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, math, random, os, sys

import numpy as np
from mathutils import Vector, Matrix
import meshkit, materials
from meshkit import Geo, circle, smooth, text_mesh, TAU
from hull import ciws
from island import FONT, door, greeble, desk, chair, room, flag_mesh, build_sps49
from layout import DECAL
R90 = math.pi/2

# ---------------------------------------------------------------- hull forms
def curve(*P):
    """smooth monotone curve through points (x, y); works on numbers and arrays"""
    x, y = np.array(sorted(P), float).T; h = np.diff(x); d = np.diff(y)/h; m = np.concatenate([d[:1], np.zeros(len(x)-2), d[-1:]]); k = d[:-1]*d[1:] > 0; a, b = np.where(k, d[:-1], 1), np.where(k, d[1:], 1); w, v = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]; m[1:-1] = np.where(k, (w+v)/(w/a+v/b), 0)
    X = np.linspace(x[0], x[-1], 3000); i = np.clip(np.searchsorted(x, X, 'right')-1, 0, len(h)-1); t = (X-x[i])/h[i]; Y = y[i]*(1+2*t)*(1-t)**2+h[i]*m[i]*t*(1-t)**2+y[i+1]*t*t*(3-2*t)+h[i]*m[i+1]*t*t*(t-1); return lambda q: np.interp(q, X, Y)

class Form:
    """hull lines: half breadth at the waterline and at the deck edge as curves of the distance from the stem at that height"""
    def __init__(s, L, B, T, stem, stern, sheer, wl, dk, keel, bilge, flare=1.25, deck=None, step=(0, 0, 0, ()), boot=.75):
        s.L, s.B, s.T, s.stem, s.stern, s.sheer, s.wl, s.dk, s.keel, s.bilge, s.flare, s.deck, s.step, s.boot = L, B, T, stem, stern, sheer, wl, dk, keel, bilge, flare if callable(flare) else lambda t: t**flare, deck or sheer, step, boot; s.x1 = float(stem(0.)); s.x0 = float(stern(0.))
    def half(s, x, z):
        """half breadth at x, z; 0 outside the hull; numbers or arrays"""
        x, z = np.asarray(x, float), np.asarray(z, float); q = s.stem(z)-x; w = s.wl(q); t = np.clip(z/s.sheer(x), 0, 1); k = np.clip(z/np.minimum(s.keel(x), -.01), 0, 1)
        y = np.where(z >= 0, w+(s.dk(q)-w)*s.flare(t), w*(1-k**s.bilge(x))**.62); y = np.where((q < 0) | (x < s.stern(z)-1e-6) | (z < s.keel(x)) | (z > s.deck(x)+1e-3), 0, y); return y if y.ndim else float(y)
    def at(s, x, z, sd=1, off=0.):
        """point on the plating (sd = +1 port, -1 starboard), pushed outward by off, and the outward normal"""
        f = lambda x, z: s.wl(s.stem(z)-x)+(s.dk(s.stem(z)-x)-s.wl(s.stem(z)-x))*s.flare(np.clip(z/s.sheer(x), 0, 1.2)) if z >= 0 else s.half(x, z)
        y = float(f(x, z)); n = Vector((-(float(f(x+.2, z))-float(f(x-.2, z)))/.4, 1, -(float(f(x, z+.1))-y)/.1)).normalized(); p = Vector((x, y, z))+n*off; return Vector((p.x, p.y*sd, p.z)), Vector((n.x, n.y*sd, n.z))

def _dd():
    deck0 = curve((-90, 4.7), (-77.65, 4.65), (-60, 4.35), (-54.2, 6.3), (22, 6.3), (29, 6.48), (36, 6.88), (44, 7.42), (50.7, 7.95), (57, 8.52), (64.3, 9.2), (70.8, 9.82), (77.65, 10.5), (80, 10.75))
    def deck(x):
        x = np.asarray(x, float); return np.where(x > -54.5, np.where(x < 0, 6.3, deck0(x)), np.where(x > -56.9, 4.3+2.*np.clip((x+56.9)/2.4, 0, 1)**1.6, 4.3+.35*np.clip((-56.9-x)/20.75, 0, 1)))
    wl = curve((-5, 0), (0, 0), (.12, .10), (.5, .19), (1.95, .50), (5.25, 1.27), (9.65, 2.50), (14.4, 3.82), (18.9, 4.98), (23, 5.86), (28.3, 6.78), (34.4, 7.72), (41, 8.56), (46.2, 8.99), (51.8, 9.25), (58.9, 9.46), (67, 9.56), (88, 9.58), (98, 9.50), (108, 9.35), (117, 9.05), (124, 8.70), (130, 8.28), (136, 7.62), (141, 6.62), (144.6, 5.45), (160, 4.))
    dk = curve((-5, 0), (0, 0), (.10, .16), (.5, .45), (1.7, 1.05), (3.4, 1.80), (5, 2.46), (6.9, 3.18), (8.8, 3.86), (10.3, 4.38), (13.4, 5.33), (17, 6.27), (20.7, 7.05), (24.2, 7.66), (27, 8.09), (30.4, 8.57), (34, 9.0), (37, 9.29), (41.7, 9.62), (48.8, 9.86), (56, 9.98), (68, 10.04), (78, 10.05), (93, 9.98), (108, 9.73), (122, 9.28), (132, 8.88), (134.6, 8.76), (141, 8.42), (148, 7.72), (155.4, 6.70), (170, 5.))
    keel = curve((-80, -.35), (-77, -.5), (-70, -1.5), (-60, -3.0), (-48, -4.7), (-34, -5.9), (-20, -6.3), (48, -6.3), (56, -6.2), (61, -5.4), (64, -3.6), (66.0, -1.2), (67.2, -.05), (80, -.01))
    return Form(155.3, 20.1, 6.3, lambda z: 66.86+np.where(np.asarray(z) > 0, .69*np.asarray(z)+.033*np.asarray(z, float)**2, .75*np.asarray(z)), lambda z: -77.0-.14*np.asarray(z, float), deck0, wl, dk, keel, curve((-80, 2.), (-50, 2.6), (-20, 5.), (20, 4.6), (45, 2.), (62, 1.35), (80, 1.2)), 1.25, deck, (-57, -53.4, 4.33, (-53.2, -53.45, *np.arange(-54.5, -57.2, -.25))))
def _cg():
    line = curve((-92, 5.8), (30, 5.75), (36, 5.93), (41, 6.2), (47, 6.55), (53, 6.9), (60, 7.28), (70, 7.85), (80, 8.45), (86.4, 8.85), (92, 9.2))
    def deck(x): x = np.asarray(x, float); return np.where(x > -62.3, line(x), 3.6+2.2*np.clip((x+67.7)/5.4, 0, 1)**2.2)
    wl = curve((-5, 0), (0, 0), (.12, .08), (.5, .16), (2, .42), (5, .95), (10, 1.85), (15, 2.75), (20, 3.62), (25, 4.42), (31, 5.25), (38, 6.1), (46, 6.85), (55, 7.5), (65, 8.0), (78, 8.32), (90, 8.38), (105, 8.33), (120, 8.1), (135, 7.7), (150, 7.05), (163, 6.4), (178, 5.9))
    dk = curve((-5, 0), (0, 0), (.1, .13), (.5, .42), (1.1, .75), (2.2, 1.2), (4.5, 1.8), (7.6, 2.45), (13.5, 3.6), (19.25, 4.6), (21.5, 4.95), (27, 5.8), (33, 6.5), (42.5, 7.22), (49.5, 7.56), (60, 7.9), (67.4, 8.08), (82, 8.32), (97, 8.38), (112, 8.25), (122.4, 8.02), (135.4, 7.8), (146.4, 7.55), (157.6, 7.5), (167, 7.3), (180, 7.0))
    keel = curve((-90, -.5), (-86, -.7), (-76, -2.2), (-62, -4.2), (-48, -6.0), (-34, -7.0), (-24, -7.2), (52, -7.2), (60, -7.0), (66, -6.2), (71, -4.4), (74.5, -2.0), (76.6, -.3), (77.0, -.05), (90, -.01))
    return Form(172.8, 16.8, 7.2, lambda z: 76.8+np.where(np.asarray(z) > 0, .98, .75)*np.asarray(z, float), lambda z: -86.1-.08*np.asarray(z, float), line, wl, dk, keel, curve((-90, 2.), (-60, 2.4), (-30, 5.), (20, 4.6), (48, 2.2), (68, 1.35), (90, 1.2)), 1.25, deck, (-67.7, -62.33, 3.6, (-62.2, -62.36, *np.arange(-62.6, -67.9, -.3))))
def _sp():
    line = curve((-116, 9.4), (-60, 9.45), (20, 9.5), (50, 9.7), (73, 10.2), (86, 10.9), (99, 11.5), (115, 12.2), (120, 12.4))
    wl = curve((-5, 0), (0, 0), (.3, .2), (2, .7), (6, 1.8), (14, 4.0), (26, 7.4), (40, 10.9), (55, 13.6), (70, 15.3), (85, 16.1), (100, 16.3), (150, 16.3), (165, 16.0), (180, 15.0), (195, 13.2), (208, 11.0), (221, 8.6), (240, 6))
    dk = curve((-5, 0), (0, 0), (.2, 1.0), (1, 2.2), (4, 4.9), (9, 8.0), (16, 11.0), (26, 13.9), (38, 15.6), (50, 16.2), (60, 16.3), (195, 16.3), (205, 16.1), (215, 15.3), (225, 13.6), (240, 11.5))
    keel = curve((-116, -.3), (-110, -.6), (-104, -2.6), (-92, -5.6), (-78, -9.0), (-62, -11.4), (-50, -11.8), (95, -11.8), (103, -11.2), (107.5, -8), (109.3, -4), (110.2, -.5), (111, -.05), (125, -.01))
    return Form(229.9, 32.6, 11.8, lambda z: 110.4+np.where(np.asarray(z) > 0, .376, .15)*np.asarray(z, float), lambda z: -110.2-np.where(np.asarray(z) > 0, .5, 1.6)*np.asarray(z, float), line, wl, dk, keel, curve((-116, 2.), (-80, 2.2), (-45, 5.), (50, 6.), (80, 2.6), (105, 1.4), (125, 1.2)), lambda t: .93*np.clip(np.asarray(t)/.66, 0, 1)**1.15+.07*np.asarray(t), boot=2.1)      # flare below the knuckle, upright above
DD, CG, SP = _dd(), _cg(), _sp()
HULLS = {n: dict(L=F.L, B=F.B, T=F.T, x0=F.x0, x1=F.x1, half=F.half, deck=F.deck) for n, F in (('destroyer', DD), ('cruiser', CG), ('supply', SP))}

def skin(g, F, fine, step=.55):
    """shell plating, transom and weather deck. fine: one material that paints itself by height; else plain bands"""
    q, d = [0, .04, .10, .2, .35, .55, .8, 1.1], 1.4
    while d < F.stem(0.)-F.stern(0.): q.append(d); d += step*(1 if fine else 5)*(.6+.4*smooth(6, 30, d))
    S = F.x1; xa, xb, zs, X = F.step; q += [S-x for x in X] if fine else []; q = sorted(q)+[S-F.x0]; band = ([-1., -.88, -.72, -.55, -.4, -.25, -.12], [-.6, -.25, 0, .35, F.boot], [.05, .11, .18, .26, .34, .42, .5, .58, .66, .74, .82, .9, .96, 1.]) if fine else ([-1., -.6, -.25], [-.6, F.boot], [.33, .66, 1.])
    def row(d):
        w = 1-smooth(12, 60, d); u = smooth(100, 144, d); out = []
        def p(z): return S-d+(float(F.stem(z))-S)*w+(float(F.stern(z))-F.x0)*u
        for k in band[0]: z = band[1][0]+(min(float(F.keel(p(-3.))), band[1][0]-.05)-band[1][0])*-k; out.append((p(z), z))
        for z in band[1]: out.append((p(z), z))
        for f in band[2]:
            x = p(5.)
            for _ in range(4): z = F.boot+(float(F.deck(x))-F.boot)*f; x = p(z)
            out.append((x, z))
        return out
    R = [row(d) for d in q]; m = len(R[0]); lo, wt = len(band[0]), len(band[0])+len(band[1])-1; name = lambda i: ('esc_hull' if F.boot < 1 else 'esc_hull2') if fine else 'red' if i < lo else 'black' if i < wt else 'esc_side'
    Y = [[float(F.wl(F.stem(z)-x)*max(0., 1-min(1., z/min(float(F.keel(x)), -.01))**float(F.bilge(x)))**.62) if z < 0 else F.at(x, z)[0].y for x, z in r] for r in R]
    for sd in (1, -1):
        V = [[(x, sd*y, z) for (x, z), y in zip(r, h)] for r, h in zip(R, Y)]
        for a, b in ((0, lo), (lo, wt), (wt, m-1)) if not fine else ((0, m-1),): g.grid([r[a:b+1] for r in V], name(a), flip=sd > 0)
    a, h = R[-1], Y[-1]
    for i in range(m-1): g.add([(a[i][0], -h[i], a[i][1]), (a[i][0], h[i], a[i][1]), (a[i+1][0], h[i+1], a[i+1][1]), (a[i+1][0], -h[i+1], a[i+1][1])], [(1, 0, 3, 2)], name(i))
    # weather deck: cambered, with a smooth painted waterway along the edge
    K = [-1, None, -.6, -.2, .2, .6, None, 1]; T = [(r[-1][0], F.at(r[-1][0], zs)[0].y, zs) if xa < r[-1][0] < xb else (r[-1][0], h[-1], r[-1][1]) for r, h in zip(R, Y)]
    def line(x, y, z): w = max(.0, y-.42); return [(x, s*min(y, w if k is None else y*abs(k)), z+.10*(1-(min(y, w if k is None else y*abs(k))/max(y, .01))**2)*smooth(1, 6, y)) for k, s in zip(K, (-1, -1, -1, -1, 1, 1, 1, 1))]
    D = [line(*t) for t in T]; g.grid([r[1:7] for r in D], 'nonskid', flip=True); g.grid([r[:2] for r in D], 'haze', flip=True); g.grid([r[6:] for r in D], 'haze', flip=True)

# ---------------------------------------------------------------- toolkit
class Low(Geo):
    """the same ship for the game: round parts with few sides, hair-thin parts and loose gear left out"""
    def cyl(s, a, b, r, r2=None, n=12, mat='haze', cap=True):
        q = max(r, r2 or 0)
        if q >= .045: super().cyl(a, b, r, r2, min(n, 3 if q < .1 else 5 if q < .25 else 10 if q < 1 else 20), mat, cap and q > .1)
    def tube(s, pts, r, n=6, mat='haze', cap=True):
        if r >= .045: super().tube(pts, r, 3 if r < .1 else 5, mat, False)
    def lathe(s, prof, n=24, mat='haze', cap0=True, cap1=True): super().lathe(prof, min(n, 16), mat, cap0, cap1)
    def ball(s, c, r, n=20, mat='white', z0=-1, sq=1): super().ball(c, r, min(n, 14), mat, z0, sq)
    def links(s, *a, **k): pass
    def rope(s, *a, **k): pass
    def coil(s, *a, **k): return (0, 0, 0)
    def ladder(s, a, b, w=.45, mat='haze', out=(0, 0, 0)): pass
    def rail(s, pts, h=1.1, step=1.7, mat='haze', bars=3, r=.022, close=False):
        P = [Vector(p) for p in pts]+([Vector(pts[0])] if close else []); u = Vector((0, 0, h))
        for a, b in zip(P, P[1:]):
            for q in (.5, 1): Geo.cyl(s, a+u*q, b+u*q, .02, n=3, mat=mat, cap=False)
            for i in range(max(1, round((b-a).length/3.2))): Geo.cyl(s, a.lerp(b, i/max(1, round((b-a).length/3.2))), a.lerp(b, i/max(1, round((b-a).length/3.2)))+u, .03, n=3, mat=mat, cap=False)

def low(g): return isinstance(g, Low)
def sym(P): return list(P)+[(x, -y) for x, y in reversed(P)]
def mir(g, s): return g.at(sc=(1, s, 1))
def on(g, a, b, c):
    """frame on a flat plate: x runs a -> b along its foot, z climbs towards c, the outside is -y (as in island.walls and greeble)"""
    a, b, c = Vector(a), Vector(b), Vector(c); x = (b-a).normalized(); y = (c-a).cross(x).normalized(); z = x.cross(y); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = a; return g.at(M=M), (b-a).length, (c-a).dot(z)
def face(g, lo, hi, z0, z1, i): j = (i+1) % len(lo); return on(g, (*lo[i], z0), (*lo[j], z0), (*hi[i], z1))
def block(g, lo, hi, z0, z1, top='nonskid', mat='haze'): g.prism(lo, z0, z1, mat, top=top, poly1=hi)
def merge(g, h):
    for i, f in enumerate(h.f):
        if i in h.uv: g.uv[len(g.f)] = h.uv[i]
        g.add([h.v[v] for v in f], [tuple(range(len(f)))], h.m[i])

def rrect(x0, x1, z0, z1, r, y=0., n=4):
    return [(x+r*math.cos(a), y, z+r*math.sin(a)) for x, z, q in ((x1-r, z1-r, 0), (x0+r, z1-r, 1), (x0+r, z0+r, 2), (x1-r, z0+r, 3)) for a in [R90*(q+k/n) for k in range(n+1)]]
def louvre(g, x0, x1, z0, z1, mat='haze'):
    """ventilation intake: bolted frame with round corners round a close screen of slats"""
    if low(g): g.box(x0, x1, -.05, .02, z0, z1, 'greydark'); [g.add([(x0+.08, -.09, z), (x1-.08, -.09, z), (x1-.08, -.05, z+.2), (x0+.08, -.05, z+.2)], [(0, 1, 2, 3)], mat) for z in np.arange(z0+.08, z1-.25, .34)]; return
    R = lambda d, y: rrect(x0-d, x1+d, z0-d, z1+d, .17+d, y); g.loft([R(.085, 0), R(.08, -.05), R(.015, -.06), R(0, -.05), R(0, .03)], mat, False, False); g.add(R(0, -.004), [tuple(range(20))], 'greydark')
    k = int((z1-z0-.06)/.058)
    for i in range(k):
        z = z0+.03+i*(z1-z0-.06)/k; e = min(z+.03-z0, z1-.03-z); d = .17-(.17**2-max(0, .17-e)**2)**.5+.004 if e < .17 else .004; g.add([(x0+d, -.040, z), (x1-d, -.040, z), (x1-d, -.014, z+.044), (x0+d, -.014, z+.044)], [(0, 1, 2, 3)], mat)
    for x in np.linspace(x0, x1, 4)[1:-1]: g.box(x-.010, x+.010, -.046, -.01, z0+.02, z1-.02, mat)
PAINT = {'haze': 'esc_haze', 'haze2': 'esc_haze2', 'white': 'esc_white', 'raft': 'esc_haze2', 'nonskid': 'esc_deck', 'line': 'esc_line'}
def dress(g):
    """swap the carrier's close-range paints for the ship-scale ones of materials_()"""
    g.m = [PAINT.get(m, m) for m in g.m]; return g
def clutter(*a):
    """island.greeble with its lamps switched off for daylight"""
    g = a[0]; i = len(g.m); greeble(*a); g.m[i:] = [{'lampwarm': 'glass', 'white': 'haze2'}.get(m, m) for m in g.m[i:]]
def spy(g, x, z, w=1.9, h=2.05):
    """phased-array face: octagonal cover with its row of bolts"""
    O = lambda k, y: [(x+a*(w+k), y, z+b*(h+k)) for a, b in ((-1, -.60), (-.42, -1), (.42, -1), (1, -.60), (1, .60), (.42, 1), (-.42, 1), (-1, .60))]
    g.loft([O(.10, 0), O(.09, -.05), O(.02, -.06), O(0, -.10), O(-.10, -.125)], 'esc_array', False, True)
    if low(g): return
    P = [Vector(p) for p in O(.055, -.055)]
    for a, b in zip(P, P[1:]+P[:1]):
        n = round((b-a).length/.27)
        for i in range(n): p = a.lerp(b, i/n); g.cyl(p, p+Vector((0, -.022, 0)), .022, n=6, mat='steel')
    for a, b in ((-.42, .86), (.42, .86), (-.42, -.86), (.42, -.86)): g.cyl((x+a*w, -.12, z+b*h), (x+a*w, -.20, z+b*h), .05, n=8)
def radome(g, p, r, ped=0., neck=False):
    """satellite antenna cover: white cap on a grey tapering skirt, or a ball on a neck"""
    with g.at(p):
        if neck: g.cyl((0, 0, 0), (0, 0, ped), r*.42, n=14); g.lathe([(r*.42, ped), (r*.80, ped+.42*r), (r*.98, ped+.85*r), (r, ped+r)], 28, 'haze2', True, False); g.ball((0, 0, ped+r), r, 28, 'white', 0.); g.cyl((0, 0, ped+r-.02), (0, 0, ped+r+.02), r*1.015, n=28, mat='haze2')
        else: g.lathe([(r*.86, 0), (r*.86, .05), (r*.76, .06), (r, r*.95), (r*1.01, r*.95), (r*1.01, r*.98)], 32, 'haze2', True, False); g.ball((0, 0, r*.96), r, 32, 'white', 0., .97)
def band(g, P, z0, z1, only, w=(.62, .42), gap=.075, sill=.11, head=.07):
    """wheelhouse windows: wide and narrow panes set close together right up to the corners"""
    for i in only:
        a, b = Vector((*P[i], 0)), Vector((*P[(i+1) % len(P)], 0)); L = (b-a).length; n = max(1, round((L-.1)/(sum(w)/2+gap))); W = [w[k % 2] for k in range(n)]; s = (L-.10-gap*(n-1))/sum(W); x = .05; H = []
        for q in W: H.append((x, x+q*s, z0+sill, z1-head)); x += q*s+gap
        with g.at((a.x, a.y, 0), rz=math.atan2(b.y-a.y, b.x-a.x)):
            g.wall(0, L, z0, z1, H, 'haze', .09, 'greydark')
            for h in H:
                g.add([(h[0], .055, h[2]), (h[1], .055, h[2]), (h[1], .055, h[3]), (h[0], .055, h[3])], [(0, 1, 2, 3)], 'bridgeglass')
                if not low(g): m = (h[0]+h[1])/2; g.tube([(m-.1, -.03, h[3]+.02), (m+.02, .03, (h[2]+h[3])/2)], .009, 4, 'black'); g.cbox((m-.1, -.03, h[3]+.03), (.09, .07, .06), 'greydark')
def raft(g, x, z, y=-.50, L=1.30, r=.29):
    """inflatable raft in its canister on a cradle, wall frame"""
    P = [(-1, .0), (-.99, .55), (-.95, .86), (-.86, 1), (.86, 1), (.95, .86), (.99, .55), (1, .0)]; n = 6 if low(g) else 18
    g.loft([[(x+a*L/2, y+max(k, .01)*r*math.cos(t), z+max(k, .01)*r*math.sin(t)) for t in [TAU*i/n for i in range(n)]] for a, k in P], 'raft', False, False)
    if low(g): return
    for a in (-.62, -.31, .0, .31, .62): g.cyl((x+a*L/2-.02, y, z), (x+a*L/2+.02, y, z), r*1.05, n=18, mat='haze' if a else 'greydark')
    for a in (-.45, .45): g.box(x+a*L-.03, x+a*L+.03, y-.18, 0, z-r-.06, z-r+.02, 'haze'); g.add([(x+a*L, 0, z-r-.45), (x+a*L, y+.1, z-r-.05), (x+a*L, 0, z-r-.05)], [(0, 1, 2), (2, 1, 0)], 'haze')
def bitts(g, p, rz=0.):
    with g.at(p, rz=rz):
        g.box(-.52, .52, -.23, .23, 0, .04, 'haze')
        for x in (-.29, .29):
            with g.at((x, 0, 0)): g.lathe([(.19, .04), (.150, .08), (.140, .20), (.140, .44), (.185, .48), (.185, .53), (.16, .55)], 20, 'haze')
def chock(g, p, rz=0., w=.19):
    """closed chock: thick rounded eye on the deck edge"""
    if low(g): return
    with g.at(p, rz=rz): g.loft([[(w*math.cos(t)*(1+.32*math.cos(q)), .085*math.sin(q), .15+.10*math.sin(t)*(1+.55*math.cos(q))) for q in [TAU*k/8 for k in range(8)]] for t in [TAU*j/20 for j in range(21)]], 'haze', False, False); g.box(-w-.12, w+.12, -.11, .11, 0, .05, 'haze')
def lifeline(g, pts, h=1.07, step=2.3, lean=0., mat='haze'):
    """stanchions with three slack wires; lean tips the posts outboard (metres at the top, away from the centreline)"""
    P = [Vector(p) for p in pts]; A = [0.]; [A.append(A[-1]+(b-a).length) for a, b in zip(P, P[1:])]; n = max(1, round(A[-1]/step)); Q = []
    for i in range(n+1):
        s = A[-1]*i/n; k = min(len(P)-2, max([j for j in range(len(A)) if A[j] <= s+1e-6][-1], 0)); p = P[k].lerp(P[k+1], (s-A[k])/max(1e-6, A[k+1]-A[k])); Q.append((p, p+Vector((0, math.copysign(lean, p.y), h))))
    if low(g): g.rail([p for p, _ in Q], h, 3.2, mat); return
    for p, t in Q: g.cyl(p, t, .030, .022, n=7, mat=mat); g.cyl(p, p+(t-p)*.07, .055, .045, n=7, mat=mat)
    for f, r in ((1., .011), (.66, .009), (.34, .009)):
        L = []
        for (a, b), (c, d) in zip(Q, Q[1:]): u, v = a.lerp(b, f-.015), c.lerp(d, f-.015); L += [u, u.lerp(v, .3)-Vector((0, 0, .035)), u.lerp(v, .7)-Vector((0, 0, .035))]
        g.tube(L+[Q[-1][0].lerp(Q[-1][1], f-.015)], r, 4, 'wire' if f < 1 else 'steel', False)
def vls(g, x0, y0, nx, ny, z, coam=.35):
    """vertical launcher: nx by ny modules of eight cells; hatches, uptake covers, hinges on a low coaming"""
    W, H = 2.08, 4.12; X, Y = nx*W, ny*H; e = .35; q = lambda k: [(x0-X-k, y0-Y/2-k), (x0+k, y0-Y/2-k), (x0+k, y0+Y/2+k), (x0-X-k, y0+Y/2+k)]
    g.prism(q(e+coam*.9), z, z+coam, 'haze', top='nonskid', poly1=q(e))
    for i in range(nx):
        for j in range(ny):
            with g.at((x0-(i+.5)*W, y0-Y/2+(j+.5)*H, z+coam)):
                g.box(-W/2+.03, W/2-.03, -H/2+.03, H/2-.03, 0, .035, 'haze')
                for a in (-1, 1):
                    for b in range(4):
                        y = (b-1.5)*.98; u, v = sorted((a*.24, a*.94)); g.box(u, v, y-.42, y+.42, .03, .11, 'haze2')
                        if not low(g): g.box(u+.07, v-.07, y-.35, y+.35, .11, .125, 'white'); [g.box(*sorted((a*.94, a*1.0)), y+k-.05, y+k+.05, .03, .15, 'haze') for k in (-.25, .25)]
                if not low(g): [g.box(-.16, .16, y-.42, y+.42, .03, .085, 'haze') for y in (-1.47, -.49, .49, 1.47)]

def hullnum(g, F, txt, x, z, h, sd, mat='white', w=.085, off=.012, seg=.3, shade=True):
    """block numerals with cut corners laid on the plating, black drop shadow first; x = forward edge of the number"""
    D = {'0': [((0, 1), (0, 6), (1, 7), (3, 7), (4, 6), (4, 1), (3, 0), (1, 0), (0, 1))], '1': [((2, 0), (2, 7))], '2': [((0, 5.4), (0, 6), (1, 7), (3, 7), (4, 6), (4, 4.6), (0, .9), (0, 0), (4, 0))], '3': [((0, 5.6), (0, 6), (1, 7), (3, 7), (4, 6), (4, 4.4), (3.2, 3.6), (4, 2.8), (4, 1), (3, 0), (1, 0), (0, 1), (0, 1.4)), ((1.4, 3.6), (3.2, 3.6))],
         '4': [((3.1, 0), (3.1, 7), (0, 2.4), (0, 1.7), (4.3, 1.7))], '5': [((4, 7), (0, 7), (0, 4), (3, 4), (4, 3), (4, 1), (3, 0), (1, 0), (0, 1), (0, 1.4))], '6': [((4, 5.6), (4, 6), (3, 7), (1, 7), (0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 3), (3, 4), (0, 4))], '7': [((0, 7), (4, 7), (4, 6.2), (1.4, 0))], '8': [((1, 3.7), (0, 4.6), (0, 6), (1, 7), (3, 7), (4, 6), (4, 4.6), (3, 3.7), (4, 2.8), (4, 1), (3, 0), (1, 0), (0, 1), (0, 2.8), (1, 3.7), (3, 3.7))], '9': [((0, 1.4), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6), (3, 7), (1, 7), (0, 6), (0, 4), (1, 3), (4, 3))]}
    k = h/7; w *= h; W = 4*k+w*2; adv = W+.16*h; T = len(txt)*adv-.16*h; n = lambda a, b: Vector((-(b-a).y, (b-a).x)).normalized()
    for (dx, dz, m, o) in (((.055*h, -.055*h, 'black', off), (0, 0, mat, off*2)) if shade else ((0, 0, mat, off),)):
        for i, c in enumerate(txt):
            u0 = i*adv+w                                                              # reading direction: aft on the port side, forward on the starboard side
            P = lambda u, v: F.at(x-(u0+u*k+dx*sd) if sd > 0 else x-T+u0+u*k+dx, z+w+v*(h-2*w)/7+dz, sd, o)[0]
            for S in D[c]:
                S = [Vector(p) for p in S]; loop = S[0] == S[-1]; N = len(S); E = []
                for j in range(N):
                    a, b, d = S[j-1] if j else (S[-2] if loop else None), S[j], S[j+1] if j < N-1 else (S[1] if loop else None); m1, m2 = n(a, b) if a else n(b, d), n(b, d) if d else n(a, b); q = (m1+m2).normalized(); E.append(q/max(.5, q.dot(m1))*w/k)
                for j in range(N-1):
                    a, b = S[j], S[j+1]; r = max(1, math.ceil((b-a).length*k/seg)); A, B = [[(a+e*E[j]).lerp(b+e*E[j+1], t/r) for t in range(r+1)] for e in (1, -1)]
                    for t in range(r): Q = [P(*A[t]), P(*A[t+1]), P(*B[t+1]), P(*B[t])]; nr = (Q[1]-Q[0]).cross(Q[3]-Q[0]); g.add(Q if nr.y*sd > 0 else Q[::-1], [(0, 1, 2, 3)], m)

def deckz(F, x, y):
    """height of the cambered weather deck of F, or of a flat deck when F is a number"""
    if not isinstance(F, Form): return F
    z = F.step[2] if F.step[0] < x < F.step[1] else float(F.deck(x)); w = max(.5, F.at(x, z)[0].y); return z+.10*(1-min(1, abs(y)/w)**2)*smooth(1, 6, w)
def stripe(g, F, P, w, mat='line', up=.022, seg=1.2):
    """painted line lying on the deck along the points P"""
    P = [Vector(p[:2]) for p in P]; up = up if not low(g) else .05; d = [(b-a).normalized() for a, b in zip(P, P[1:])]; loop = (P[0]-P[-1]).length < 1e-3; N = []
    for i in range(len(P)): a, b = d[i-1] if i or loop else d[0], d[i] if i < len(d) else d[0] if loop else d[-1]; t = (a+b).normalized(); N.append(Vector((-t.y, t.x))*w/2/max(.5, t.dot(a)))
    for a, b, m, n in zip(P, P[1:], N, N[1:]):
        k = max(1, math.ceil((b-a).length/seg)); L = [[(*q, deckz(F, *q)+up) for q in (a.lerp(b, i/k)-m.lerp(n, i/k), a.lerp(b, i/k)+m.lerp(n, i/k))] for i in range(k+1)]; g.grid(L, mat, flip=True)

# ---------------------------------------------------------------- weapons, boats, running gear
def barrel(g, R=.90, w=.36):
    with g.part('barrel#', (.55, 0, 2.58), (0, 1, 0)):
        o = Vector((.55, 0, 2.58)); a = math.radians(5); d = Vector((math.cos(a), 0, math.sin(a))); U = Vector((-d.z, 0, d.x)); V = Vector((0, 1, 0)); q = 6 if low(g) else 22; tube = lambda L, m, c0=False, c1=False: g.loft([[tuple(o+d*t+(V*math.cos(TAU*k/q)+U*math.sin(TAU*k/q))*r) for k in range(q)] for t, r in L], m, c0, c1)
        g.cyl((.55, -w, 2.58), (.55, w, 2.58), R, n=36, mat='greydark'); tube([(.7, .33), (1.02, .33), (1.04, .29), (1.12, .28)], 'haze2'); tube([(1.1, .245), (1.25, .27), (1.4, .235), (1.6, .25), (1.8, .215), (2.05, .20), (2.08, .175)], 'canvas' if low(g) else 'haze2'); tube([(2.0, .165), (3.6, .155), (3.62, .146), (7.35, .108), (7.37, .118), (7.52, .118), (7.53, .10)], 'haze'); tube([(7.53, .10), (7.53, .066), (6.9, .064)], 'dark', False, True); g.cbox(tuple(o+d*.95+U*.45), (.22, .32, .22), 'haze2')
def mk45(g, p, rz=0.):
    """127 mm gun in its faceted low-signature house: part gun# trains about z, its barrel# elevates about y (a negative angle lifts the muzzle)"""
    with g.at(p, rz=rz):
        q = lambda r, z: circle(r, 10, z, .3); g.loft([q(1.86, 0), q(1.74, .40)], 'haze', False, True); g.cyl((0, 0, .38), (0, 0, .50), 1.62, n=36, mat='haze'); [g.box(1.66*math.cos(a)-.05, 1.66*math.cos(a)+.05, 1.66*math.sin(a)-.05, 1.66*math.sin(a)+.05, .40, .55, 'haze') for a in [TAU*k/12 for k in range(12)]]
        with g.part('gun#', (0, 0, 0), (0, 0, 1)):
            g.cyl((0, 0, .45), (0, 0, .74), 1.30, 1.42, n=36, mat='greydark'); b, k, t, s, w = .72, 2.48, 3.59, 1.86, .44; xf = lambda z: 2.41-1.33*(z-b)/(t-b); yf = lambda z: .92-.07*(z-b)/(t-b); m = 'haze'
            for sd in (1, -1):
                with mir(g, sd):
                    B, T0, T1, K = [(2.41, .92, b), (1.25, 1.62, b), (-1.50, 1.62, b), (-1.90, 1.20, b)], (1.08, .85, t), (-1.73, .85, t), (-2.02, 1.04, k)
                    g.add([*B, T0, T1, K], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 6), (2, 6, 5)], m); g.add([(xf(s), w, s), (xf(s), yf(s), s), T0, (1.08, w, t), (-.35, w, t), (-.35, .85, t)], [(0, 1, 2, 3), (3, 2, 5, 4)], m)
                    g.add([(xf(s), w, s), (1.08, w, t), (-.35, w, t), (-.35, w, s)], [(0, 1, 2, 3)], 'haze'); g.loft([[(.55+r*math.cos(a), y, 2.58+r*math.sin(a)) for a in [-.9+k*.16 for k in range(17)]] for r, y in ((.99, w), (.99, w-.05), (.93, w-.05))], m, False, False, False)
                    with on(g, (1.25, 1.62, b), (-1.50, 1.62, b), (1.08, .85, t))[0]:
                        if low(g): continue
                        g.loft([rrect(.42, 1.62, .16, 1.78, .05, 0), rrect(.43, 1.61, .17, 1.77, .05, -.03)], m, False, True); [g.box(1.58, 1.74, -.075, -.01, z-.05, z+.05, 'greydark') for z in (.40, .95, 1.48)]; g.cyl((.72, -.03, .92), (.72, -.05, .92), .075, n=12, mat='dark'); g.box(.68, .82, -.09, -.05, .87, .91, 'steel'); g.cyl((2.25, 0, 1.9), (2.25, -.12, 1.9), .04, n=8); g.cyl((2.3, 0, .3), (2.3, -.10, .3), .05, n=8)
            y = lambda q: (q, -q); g.add([(2.41, .92, b), (2.41, -.92, b), (xf(s), -yf(s), s), (xf(s), yf(s), s)], [(1, 0, 3, 2)], m); g.add([(-1.90, 1.2, b), (-1.90, -1.2, b), (-2.02, -1.04, k), (-2.02, 1.04, k), (-1.73, -.85, t), (-1.73, .85, t)], [(0, 1, 2, 3), (3, 2, 4, 5)], m)
            g.add([(-1.73, .85, t), (-1.73, -.85, t), (-.35, -.85, t), (-.35, .85, t)], [(0, 1, 2, 3)], m); g.add([(-.35, w, s), (-.35, -w, s), (xf(s), -w, s), (xf(s), w, s)], [(0, 1, 2, 3)], 'greydark'); g.add([(-.35, w, s), (-.35, -w, s), (-.35, -w, t), (-.35, w, t)], [(0, 1, 2, 3)], 'greydark'); g.add([(2.41, .92, b), (1.25, 1.62, b), (-1.5, 1.62, b), (-1.9, 1.2, b), (-1.9, -1.2, b), (-1.5, -1.62, b), (1.25, -1.62, b), (2.41, -.92, b)], [tuple(range(8))], 'greydark')
            if not low(g):
                with on(g, (2.41, -.92, b), (2.41, .92, b), (xf(s), -.9, s))[0]: g.loft([rrect(.42, 1.42, .16, 1.10, .06, 0), rrect(.43, 1.41, .17, 1.09, .06, -.025)], m, False, True); [g.box(.52, 1.32, -.035, -.02, z, z+.055, 'dark') for z in (.42, .66)]
                g.cyl((-1.90, .42, 2.95), (-1.96, .42, 2.93), .16, n=20, mat='haze'); g.cyl((-1.90, .42, 2.95), (-1.975, .42, 2.925), .125, n=20, mat='dark'); g.cbox((-.9, -.4, t+.05), (.5, .4, .10), m); g.cyl((-1.3, .5, t), (-1.3, .5, t+.12), .05, n=8)
            barrel(g)

def spg62(g, p, rz=0., tilt=.35):
    """fire-control illuminator: part spg# trains about z"""
    with g.at(p, rz=rz):
        g.cyl((0, 0, 0), (0, 0, .9), .36, .30, n=20)
        with g.part('spg#', (0, 0, 0), (0, 0, 1)):
            g.cyl((0, 0, .9), (0, 0, 1.08), .40, n=20); g.prism([(-.32, -.28), (.26, -.28), (.26, .28), (-.32, .28)], 1.05, 1.75, 'haze', poly1=[(-.22, -.2), (.16, -.2), (.16, .2), (-.22, .2)]); g.cyl((0, -.42, 1.9), (0, .42, 1.9), .20, n=16)
            with g.at((.22, 0, 1.95), ry=R90-tilt):
                R = 1.2; q = [(R*k/8, .32*(k/8)**2) for k in range(9)]; g.lathe(q, 36, 'white', False, False); g.lathe([(r+.012*(k == 8), z-.045-.05*(1-k/8)) for k, (r, z) in enumerate(q)][::-1], 36, 'haze', False, False); g.lathe([(R, .32), (R+.02, .30), (R+.012, .275)], 36, 'haze', False, False)
                for k in range(4): a = TAU*k/4+.4; g.cyl((R*.96*math.cos(a), R*.96*math.sin(a), .28), (.07*math.cos(a), .07*math.sin(a), 1.0), .022, n=6, mat='greydark')
                g.cyl((0, 0, .92), (0, 0, 1.12), .11, .07, n=12, mat='haze'); g.cyl((0, 0, -.30), (0, 0, .0), .24, .34, n=16); g.cbox((0, 0, -.35), (.5, .42, .25), 'haze'); [g.cyl((.8*math.cos(a), .8*math.sin(a), .10), (.2*math.cos(a), .2*math.sin(a), -.28), .025, n=6) for a in (.8, 2.3, 3.9, 5.5)]
def tubes(g, p, rz=0.):
    """triple torpedo tubes: part tubes# trains about z"""
    with g.at(p, rz=rz):
        g.cyl((0, 0, 0), (0, 0, .45), .42, .34, n=18)
        with g.part('tubes#', (0, 0, 0), (0, 0, 1)):
            g.cbox((0, 0, .52), (.9, .8, .12), 'haze')
            for y, z in ((-.25, .80), (.25, .80), (0, 1.22)):
                g.cyl((-1.55, y, z), (1.75, y, z), .215, n=18, mat='haze2'); g.cyl((1.75, y, z), (1.80, y, z), .235, n=18, mat='haze'); g.cyl((-1.75, y, z), (-1.55, y, z), .20, .235, n=18, mat='haze'); [g.cyl((x, y, z), (x+.05, y, z), .235, n=18, mat='haze') for x in (-1.0, -.1, .8)]
            for x in (-.9, .9): g.box(x-.05, x+.05, -.5, .5, .52, 1.0, 'haze')
def rhib(g, p, rz=0.):
    """rigid inflatable boat of 7 m in its cradle, bow along +x"""
    with g.at(p, rz=rz):
        k = 5 if low(g) else 12; P = [(-3.3, .92, .95), (-1.5, .98, .95), (.8, .95, .98), (2.0, .72, 1.08), (2.9, .36, 1.2), (3.35, 0, 1.26)]; P = P+[(x, -y, z) for x, y, z in P[-2::-1]]; C = [Vector(a).lerp(Vector(b), t/3) for a, b in zip(P, P[1:]) for t in range(3)]+[Vector(P[-1])]
        for _ in range(2): C[1:-1] = [(a+b*2+c)/4 for a, b, c in zip(C, C[1:], C[2:])]
        Geo.tube(g, C, .27, k, 'edge'); [g.cyl((-3.62, s*.90, .97), (-3.3, s*.92, .95), .12, .27, n=k, mat='edge') for s in (-1, 1)]; [g.cyl(p, p+(q-p).normalized()*.05, .28, n=k, mat='greydark') for p, q in zip(C[4::7], C[5::7])]
        S = [(-3.2, .78, .80, .22), (-1.4, .82, .80, .16), (.8, .78, .86, .16), (2.0, .55, .98, .34), (2.95, .16, 1.12, .82)]; g.loft([[(x, -w, z), (x, -w*.72, (z+q)/2-.04), (x, 0, q), (x, w*.72, (z+q)/2-.04), (x, w, z)] for x, w, z, q in S], 'haze2', True, True, close=False)
        g.grid([[(-3.1, -.75, .82), (-3.1, .75, .82)], [(1.9, -.55, .92), (1.9, .55, .92)]], 'greydark'); g.cbox((-.5, 0, 1.28), (.75, .8, .85), 'haze2'); g.add([(-.15, -.38, 1.7), (-.15, .38, 1.7), (-.38, .34, 2.1), (-.38, -.34, 2.1)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'glass')
        for x in (-1.45, -2.15): g.cbox((x, 0, 1.12), (.42, .42, .5), 'black'); g.cbox((x-.2, 0, 1.45), (.08, .42, .42), 'black')
        g.cbox((-3.05, 0, 1.15), (.5, .9, .55), 'greydark'); g.tube([(-2.7, -.72, 1.0), (-2.75, -.68, 2.25), (-2.75, .68, 2.25), (-2.7, .72, 1.0)], .045, 8, 'haze2')
        for x in (-2.2, 1.3): g.box(x-.09, x+.09, -.85, .85, .0, .18, 'haze'); [g.prism([(x-.07, s*.45-.16), (x+.07, s*.45-.16), (x+.07, s*.45+.16), (x-.07, s*.45+.16)], .15, .62, 'haze') for s in (-1, 1)]
def crane(g, p, rz=0.):
    """slewing-arm davit: part davit# slews about z"""
    with g.at(p, rz=rz):
        g.lathe([(.62, 0), (.62, .12), (.46, .3), (.42, 2.6), (.50, 2.75), (.50, 2.95)], 20, 'haze')
        with g.part('davit#', (0, 0, 0), (0, 0, 1)):
            g.lathe([(.50, 2.95), (.50, 3.25), (.36, 3.4), (.32, 4.4)], 20, 'haze'); a, b = Vector((.0, 0, 3.6)), Vector((4.6, 0, 7.1)); d = (b-a).normalized(); u = Vector((-d.z, 0, d.x)); y = Vector((0, 1, 0))
            g.loft([[tuple(a.lerp(b, t)+y*s*w+u*q*h) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for t, w, h in ((-.06, .24, .30), (.35, .22, .34), (.8, .17, .22), (1, .15, .16))], 'haze'); g.cyl((.75, 0, 3.15), (2.0, 0, 4.75), .11, n=12, mat='haze2'); g.cyl((1.2, 0, 3.72), (2.0, 0, 4.75), .06, n=10, mat='chrome')
            g.cyl((4.55, -.18, 7.05), (4.55, .18, 7.05), .22, n=16, mat='greydark'); g.cyl((4.72, 0, 7.05), (4.72, 0, 4.7), .016, n=5, mat='wire'); g.cbox((4.72, 0, 4.55), (.2, .16, .34), 'yellow'); g.cbox((-.55, 0, 3.7), (.7, .8, .7), 'haze'); g.cyl((-.55, -.45, 3.75), (-.55, .45, 3.75), .27, n=16, mat='greydark'); g.tube([(-.3, 0, 4.1), (1.8, 0, 5.4), (4.55, 0, 7.29)], .014, 5, 'wire')
def screw(g, p, R, sd, blades=5):
    """propeller: part prop#, turns about x"""
    with g.at(p), g.part('prop#', (0, 0, 0), (1, 0, 0)):
        with g.at(ry=-R90): g.lathe([(.02, -R*.42), (R*.10, -R*.36), (R*.19, -R*.16), (R*.21, .0), (R*.19, R*.22)], 20, 'steel')
        for k in range(blades):
            with g.at(rx=TAU*k/blades, sc=(1, sd, 1)):
                S = []
                for t in (.18, .3, .45, .6, .75, .88, .97, 1.):
                    c = R*(.28+.52*math.sin(math.pi*min(1, t*.92)**1.25))*(1 if t < .9 else (1-((t-.9)/.105)**2)**.5+.05); a = math.atan(1.25/(TAU*t)*1.0)*1.0; h = R*.035*(1.15-t); q = .35*(t-.2)**2*R
                    S.append([(u*c/2*math.sin(a)+v*h*math.cos(a), (u*c/2+q)*math.cos(a)-v*h*math.sin(a), t*R) for u, v in ((-1, 0), (-.5, .8), (0, 1), (.5, .8), (1, 0), (.5, -.8), (0, -1), (-.5, -.8))])
                g.loft(S, 'steel')
def gear(g, F, x, y, z, R, xs, rud):
    """shafts, struts, screws and rudders of a twin-screw ship: parts prop#, rudder# (about z)"""
    for s in (1, -1):
        g.cyl((xs, s*y*.86, float(F.keel(xs))+.35), (x-.3, s*y, z), .26, n=12, mat='red' if low(g) else 'esc_hull'); screw(g, (x, s*y, z), R, s)
        for dy in (-.9, 1.5): g.loft([[(x+1.1+a*.75, s*(y+dy*k)+b*.10, z+(-z+float(F.keel(x))+.7)*k) for a, b in ((1, 0), (.2, 1), (-1, 0), (.2, -1))] for k in (0, 1)], 'red' if low(g) else 'esc_hull', False, False)
        xr, zr, c, h = rud
        with g.part('rudder#', (xr, s*y, zr), (0, 0, 1)):
            f = [(.40, 0), (.30, .11), (.05, .15), (-.35, .08), (-.60, 0), (-.35, -.08), (.05, -.15), (.30, -.11)]; g.loft([[(xr+u*c*k, s*y+v*c*k, zr-t*h) for u, v in f] for t, k in ((0, 1.1), (.5, 1.0), (1, .82))], 'red' if low(g) else 'esc_hull')
def fence(g, a, b, o):
    """one deck-edge net frame between a and b, standing up along o"""
    L = (b-a).length; g.tube([a, a+o, b+o, b, a], .030, 6, 'haze'); g.cyl(a.lerp(b, .5), a.lerp(b, .5)+o, .024, n=5)
    if low(g): [g.cyl(a+o*t, b+o*t, .046, n=3, mat='greydark', cap=False) for t in (.33, .66)]; return
    for k in range(1, int(L/.13)): p = a.lerp(b, k*.13/L); Geo.cyl(g, p, p+o, .0065, n=3, mat='edge', cap=False)
    for k in range(1, 9): Geo.cyl(g, a+o*k/9, b+o*k/9, .0065, n=3, mat='edge', cap=False)
def flagpart(g, p, w=2.4, h=1.3, rz=0.):
    with g.at(p, rz=rz), g.part('flag#', (0, 0, 0), (0, 0, 1)): merge(g, flag_mesh(w, h))

# ---------------------------------------------------------------- mast
def beam(g, a, b, w, h, w2=None, h2=None, mat='haze'):
    """rectangular spar from a to b: w across (horizontal), h the other way"""
    a, b = Vector(a), Vector(b); d = (b-a).normalized(); u = Vector((0, 1, 0)) if abs(d.y) < .8 else Vector((1, 0, 0)); u = (u-d*u.dot(d)).normalized(); v = d.cross(u); g.loft([[tuple(p+u*s*x/2+v*t*y/2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, x, y in ((a, w, h), (b, w2 or w, h2 or h))], mat)
def yard(g, x, z, hw, y0, xt, truss=.75, brace=(.55, 3.4), mat='haze'):
    """one pair of yard arms with the hanging truss below and a strut to the mast"""
    for s in (1, -1):
        a, b = Vector((x, s*y0, z)), Vector((xt, s*hw, z+.04)); beam(g, a, b, .26, .20, .20, .16, mat); q = Vector((0, 0, -truss)); L = (b-a); c = a+L*.18; g.cyl(c+q, b-L*.02+q*.92, .035, n=6, mat=mat); n = max(3, round(L.length/.95))
        for k in range(n+1): p = c.lerp(b-L*.02, k/n); g.cyl(p, p+q*(.94+.06*(1-k/n)), .03, n=6, mat=mat); k < n and k % 2 == 0 and g.cyl(p+q*.95, c.lerp(b-L*.02, (k+1)/n), .024, n=5, mat=mat)
        g.cyl((x+.1, s*.45, z-brace[1]), tuple(a.lerp(b, brace[0])), .10, .08, n=10, mat=mat); [g.cyl((x+.1, s*.5, z-brace[1]*k), tuple(a.lerp(b, brace[0]*k)), .045, n=6, mat=mat) for k in (.35, .68)]
def plat(g, P, z, rail=1.05, mat='grate', t=.10):
    g.prism(P, z-t, z, 'haze', top=mat); rail and g.rail([(*p, z) for p in P], rail, 1.25, bars=3, close=True)
def whip(g, a, d, L, r=.05, mat='haze2'): a = Vector(a); d = Vector(d).normalized(); g.cyl(a, a+d*.55, r*2.2, r*1.8, n=10, mat='haze'); g.cyl(a+d*.5, a+d*L, r, r*.45, n=7, mat=mat)
def dd_mast(g, F):
    A = [((18.5, 19.9), 1.15, .95), ((17.6, 23.8), 1.02, .84), ((16.15, 29.7), .84, .70), ((14.95, 34.6), .70, .60), ((14.4, 36.8), .66, .58)]
    ring = lambda x, z, a, b: [(x+a*u, b*v, z-.25*a*u) for u, v in ((1, .55), (.6, 1), (-.6, 1), (-1, .55), (-1, -.55), (-.6, -1), (.6, -1), (1, -.55))]
    g.loft([ring(x, z, a, b) for (x, z), a, b in A], 'haze'); g.ladder((16.9, .78, 24.2), (14.35, .62, 35), .4, out=(0, 1, 0)); g.ladder((17.6, -.98, 20), (16.6, -.86, 24), .4, out=(0, -1, 0))
    for s in (1, -1): beam(g, (13.85, s*3.25, 15.2), (16.2, s*.70, 29.6), .62, .52, .46, .42); g.box(13.35, 14.4, *sorted((s*2.75, s*3.75)), 15.0, 15.45, 'haze'); g.cyl((14.6, s*2.45, 19.8), (17.9, s*.7, 22.4), .09, n=8); g.cyl((15.25, s*1.72, 23.7), (17.0, s*.75, 23.7), .08, n=8)
    g.cyl((14.6, 2.45, 19.8), (14.6, -2.45, 19.8), .09, n=8)
    # first platform: small navigation radar forward, floodlights
    plat(g, [(22.1, -.95), (22.1, .95), (19.4, 1.7), (13.9, 1.55), (13.9, -1.55), (19.4, -1.7)], 23.9); [g.cyl((21.6, s*.6, 23.8), (18.1, s*.55, 21.6), .07, n=8) for s in (-1, 1)]
    g.cyl((21.4, 0, 23.9), (21.4, 0, 24.75), .13, n=12); g.cbox((21.4, 0, 24.9), (.45, .4, .34), 'white')
    with g.part('radar#', (21.4, 0, 25.1), (0, 0, 1)): g.cbox((21.4, 0, 25.2), (.16, 1.9, .17), 'white'); g.cyl((21.4, 0, 25.05), (21.4, 0, 25.15), .1, n=10, mat='white')
    # lower yard and its working platform, surface-search radar
    P = [(21.3, -.8), (21.3, .8), (19.2, 1.5), (14.2, 1.5), (14.2, -1.5), (19.2, -1.5)]; plat(g, P, 29.85, t=.16); yard(g, 15.7, 29.95, 9.55, 1.2, 14.5, .85, (.55, 3.6)); [(g.cyl((20.9, s*.5, 29.7), (17.2, s*.45, 26.2), .09, n=8), g.cyl((18.8, s*1.4, 29.7), (17.0, s*.7, 27.0), .06, n=8)) for s in (-1, 1)]
    g.cyl((19.9, 0, 29.85), (19.9, 0, 30.9), .22, .17, n=14); g.cbox((19.9, 0, 31.1), (.55, .5, .5), 'haze')
    with g.part('radar#', (19.9, 0, 31.35), (0, 0, 1)): g.cbox((19.9, 0, 31.62), (.34, 2.9, .24), 'haze2'); g.cyl((19.9, 0, 31.3), (19.9, 0, 31.52), .14, n=12); g.cbox((19.78, 0, 31.48), (.16, 1.5, .1), 'haze')
    for s, k in ((1, 0), (-1, 1)):
        x, y = 14.55, s*8.9; g.cyl((x, y, 30.05), (x, y, 30.7), .07, n=8); g.cbox((x, y, 30.9), (.3, .26, .42), 'haze2'); g.cyl((x, y, 31.1), (x, y, 31.65), .025, n=6); [g.cyl((x-.3, y, 30.6+q), (x+.3, y, 30.6+q), .014, n=5) for q in (0, .3, .6)]
        g.cyl((14.9, s*6.6, 30.0), (14.9, s*6.6, 31.0), .05, n=8, mat='white'); radome(g, (14.9, s*6.6, 31.0), .19); g.cyl((14.8, s*7.7, 30.0), (14.8, s*7.7, 30.5), .035, n=6); g.cyl((15.0, s*4.6, 30.0), (15.0, s*4.6, 31.3+k*.5), .03, .02, n=6, mat='white'); g.cbox((15.2, s*3.2, 30.3), (.35, .35, .5), 'haze')
        g.cyl((14.5, s*9.35, 29.95), (14.5, s*9.35, 30.28), .07, n=8, mat='greydark'); g.cyl((14.5, s*9.35, 30.28), (14.5, s*9.35, 30.42), .08, n=8, mat='red' if s > 0 else 'green')
    # upper yard: electronic support boxes, whips, wind gauges
    P = [(17.9, -.7), (17.9, .7), (16.6, 1.35), (11.7, 1.3), (11.7, -1.3), (16.6, -1.35)]; plat(g, P, 34.95, t=.14); yard(g, 14.8, 35.05, 7.65, 1.05, 14.1, .72, (.58, 3.0))
    for s in (1, -1):
        whip(g, (14.2, s*6.35, 35.1), (-.03, s*.05, 1), 3.3, .055, 'white'); radome(g, (14.5, s*5.0, 35.15), .24); g.cyl((14.1, s*7.4, 35.1), (14.1, s*7.4, 35.55), .10, .06, n=10, mat='white'); g.cbox((16.0, s*1.15, 35.75), (.7, .5, .95), 'haze2'); g.cbox((13.1, s*1.2, 35.6), (.8, .45, .75), 'haze'); g.cyl((14.6, s*3.6, 35.1), (14.6, s*3.6, 35.8), .045, n=8, mat='white'); g.cyl((14.35, s*4.2, 35.1), (14.35, s*4.2, 36.0), .02, n=6); g.cbox((15.7, s*2.1, 35.35), (.3, .4, .45), 'haze')
    g.cbox((16.6, 0, 36.05), (.12, 1.5, .85), 'white'); g.cyl((17.6, 0, 34.95), (17.6, 0, 35.9), .05, n=8); g.cbox((17.6, 0, 36.0), (.25, .5, .2), 'greydark')
    # round top platform with its ribbed rim, dome, pole
    g.cyl((14.35, 0, 36.75), (14.35, 0, 36.85), 1.1, 1.82, n=40); g.cyl((14.35, 0, 36.85), (14.35, 0, 37.25), 1.87, n=40, mat='haze', cap=False); g.add([(14.35+x, y, 37.0) for x, y, _ in circle(1.86, 40)], [tuple(range(40))], 'grate')
    if not low(g): [g.box(14.35+1.87*math.cos(a)-.02, 14.35+1.87*math.cos(a)+.02, 1.87*math.sin(a)-.02, 1.87*math.sin(a)+.02, 36.86, 37.25, 'haze2') for a in [TAU*k/60 for k in range(60)]]
    g.cyl((15.1, 0, 37.0), (15.1, 0, 37.5), .72, .80, n=28, mat='haze2'); g.cyl((15.1, 0, 37.5), (15.1, 0, 38.35), .80, n=28, mat='white'); g.ball((15.1, 0, 38.35), .80, 28, 'white', 0.)
    a, b = Vector((13.2, 0, 37.0)), Vector((12.5, 0, 43.4)); at = lambda t: a.lerp(b, t); g.cyl(a, at(.35), .20, .16, n=14); g.cyl(at(.35), b, .12, .08, n=12); [g.cyl((12.9+.5*u, .5*v, 37.0), at(.22), .045, n=6) for u, v in ((-1, 1), (-1, -1), (1.3, 0))]
    for t, r, h, m in ((.33, .60, .46, 'white'), (.30, .48, .2, 'haze2'), (1.0, .66, .13, 'white'), (.985, .3, .1, 'haze')): g.cyl(at(t), at(t)+Vector((0, 0, h)), r, r*(1.06 if m == 'white' and h > .3 else .96), n=26, mat=m)
    for q in (.62, .665): p = at(q); g.cyl(p-Vector((0, .6, 0)), p+Vector((0, .6, 0)), .025, n=6); g.cyl(p-Vector((.6, 0, 0)), p+Vector((.6, 0, 0)), .025, n=6); [g.cyl(p+Vector((.6*math.cos(k*R90), .6*math.sin(k*R90), -.14)), p+Vector((.6*math.cos(k*R90), .6*math.sin(k*R90), .14)), .02, n=5) for k in range(4)]
    g.cyl(b, b+Vector((0, 0, .9)), .016, n=5, mat='steel'); p = at(.8); g.cyl(p+Vector((.12, 0, 0)), p+Vector((.12, 0, .2)), .09, n=10, mat='red')
    # gaff with the ensign, halyards and signal hoist
    g.cyl((14.6, 0, 32.6), (11.2, 0, 34.0), .06, .04, n=8); flagpart(g, (11.3, 0, 32.35), 2.5, 1.32); g.cyl((11.3, 0, 33.9), (13.6, 1.0, 30), .008, n=4, mat='wire')
    if low(g): return
    for s in (1, -1):
        for y, z0, x1, y1 in ((9.2, 29.9, 17.2, 7.4), (8.4, 29.9, 17.5, 7.2), (7.5, 29.9, 17.8, 7.0), (6.4, 29.9, 18.1, 6.8), (7.3, 35.0, 13.2, 5.6), (6.0, 35.0, 13.6, 5.3)): g.tube([Vector((14.6, s*y, z0)).lerp(Vector((x1, s*y1, 17.6)), t)-Vector((.25*math.sin(math.pi*t), 0, .1*math.sin(math.pi*t))) for t in (0, .25, .5, .75, 1)], .0085, 4, 'wire', False)
    for k, (m, h) in enumerate((('red', .75), ('white', .75), ('yellow', .75))):
        p = Vector((14.6, 8.4, 29.9)).lerp(Vector((17.5, 7.2, 17.6)), .10+.085*k); g.grid([[tuple(p+Vector((-u*.95, .10*math.sin(u*5+k), -v*h+.10*u*u))) for u in np.linspace(0, 1, 9)] for v in (0, .5, 1)], m)

# ---------------------------------------------------------------- destroyer
def fender_marks(g, F, X, z0=5.4, z1=1.7, hi=46):
    """discharge pipes and the drain spouts under the deck edge"""
    for s in (1, -1):
        for x in X:
            P = [F.at(x, z0+(z1-z0)*k/8, s, .02)[0] for k in range(9)]; g.tube(P, .065, 8, 'haze2'); [g.cyl(P[i]-Vector((.13, 0, 0)), P[i]+Vector((.13, 0, 0)), .03, n=5) for i in (0, 4, 8)]
        for x in (q for q in (-49.4, -41.2, -33.8, -22.6, -11.5, -5.9, 4.3, 9.7, 18.4, 22.5, 35.6, 44.8) if q < hi):
            p, n = F.at(x, float(F.deck(x))-.32, s); g.cyl(p-n*.1, p+n*.26-Vector((0, 0, .15)), .05, n=8, mat='dark')
SCUP = [(s, round(r.uniform(-74, 60), 2), r.choice([1.5, 1.9, 2.4, 2.9, 3.6, 4.4, 5.2]), r.random()) for r in [random.Random(9)] for s in (1, -1) for _ in range(46)]
def scuppers(g, F):
    for s, x, z, t in SCUP:
        if x < F.x0+3 or z > float(F.deck(x))-.8: continue
        p, n = F.at(x, z, s); g.cyl(p-n*.05, p+n*(.10 if t < .6 else .16), .085 if t < .6 else .12, n=12, mat='haze'); g.cyl(p+n*.08, p+n*(.105 if t < .6 else .165), .06 if t < .6 else .09, n=10, mat='dark')
def stern_name(g, F, txt, y, z, size, mat='greydark'):
    if low(g) and size < .5: return
    V, T = text_mesh(txt, size, FONT, .015); n = Vector((-1, 0, -.14)).normalized(); X = Vector((0, -1, 0)); M = Matrix((X, n.cross(X), n)).transposed().to_4x4(); M.translation = (float(F.stern(z))-.012, y, z)
    with g.at(M=M): g.add(V, T, mat)
def hawse(g, H, c, d, R, u=(0, 0, 1)):
    """anchor bolster: a snout faired out of the plating. H(a) = point and normal on the plating at angle a from u, c = centre of the mouth, d = its axis pointing out"""
    c, d = Vector(c), Vector(d).normalized(); u = Vector(u); u = (u-d*u.dot(d)).normalized(); w = d.cross(u); m = 'haze' if low(g) else 'esc_hull'; n, k = (10, 3) if low(g) else (40, 12); A = [TAU*i/n for i in range(n)]; rows = [[] for _ in range(k+1)]
    for a in A:
        h, q = H(a); q = Vector(q); e = c+(u*math.cos(a)+w*math.sin(a))*R; f = e-h; f = f-q*f.dot(q); L = (e-h).length; p1 = h+f.normalized()*L*.52; p2 = e-d*L*.50
        for i in range(k+1): t = i/k; rows[i].append(tuple(h*(1-t)**3+p1*3*t*(1-t)**2+p2*3*t*t*(1-t)+e*t**3))
    O = lambda r, s: [tuple(c+d*s+(u*math.cos(a)+w*math.sin(a))*r*R) for a in A]
    g.loft(rows, m, False, False); g.loft([O(1, 0), O(.97, .05), O(.89, .075), O(.80, .05), O(.74, -.04), O(.70, -.25), O(.68, -.9)], m, False, False); g.add(O(.69, -.7), [tuple(range(n))], 'dark')
def stowed(g, c, d, spread, k=1., wide=False, m='edge'):
    """bower anchor in its hawse: head at c, shank up the pipe against d, flukes folded back outside the bolster; ends in palms, or in a long stock (wide)"""
    z = Vector(d).normalized(); y = Vector(spread); y = (y-z*y.dot(z)).normalized(); x = y.cross(z); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(c); el = lambda y, a, b, z=0., n=16: [(a*math.copysign(abs(math.cos(t))**.7, math.cos(t)), y, z+b*math.copysign(abs(math.sin(t))**.7, math.sin(t))) for t in [TAU*(i+.5)/n for i in range(n)]]; f = .36 if wide else .70
    with g.at(M=M), g.at(sc=(k, k, k)):
        g.loft([el(y, a, b) for y, a, b in ((-.62, .15, .13), (-.40, .20, .16), (-.24, .30, .25), (0, .36, .31), (.24, .30, .25), (.40, .20, .16), (.62, .15, .13))], m); g.cyl((0, 0, .2), (0, 0, .36), .20, .17, n=16, mat=m); g.cyl((0, 0, .30), (0, 0, .37), .10, n=12, mat='dark'); g.cyl((0, 0, 0), (0, 0, -.9), .15, .13, n=12, mat=m)
        for s in (1, -1):
            if wide: g.loft([el(s*y, a, b, .02) for y, a, b in ((.5, .11, .13), (.90, .085, .10), (.95, .07, .085))], m)
            else: g.loft([[(x, s*(.60+q), z) for z, q in ((-b, -.06), (a, -.05), (a, .10), (-b, .11))] for x, a, b in ((-.60, .20, .05), (-.56, .23, .12), (-.30, .15, .14), (0, .10, .17), (.30, .15, .14), (.56, .23, .12), (.60, .20, .05))], m)
            g.loft([[(x*w, s*(f+o+q*h), z) for x, q in ((-1, 0), (-.5, 1), (.5, 1), (1, 0), (.5, -1), (-.5, -1))] for z, w, h, o in ((.02, .20, .10, 0), (-.25, .26, .10, .01), (-.7, .24, .08, .03), (-1.1, .15, .055, .06), (-1.38, .03, .02, .08))], m)

def capstan(g, p):
    with g.at(p): g.lathe([(.75, 0), (.75, .10), (.50, .16), (.40, .34), (.37, .60), (.44, .84), (.56, .90), (.56, 1.02), (.2, 1.06)], 30, 'haze2'); [g.cyl((.45*math.cos(a), .45*math.sin(a), .96), (.58*math.cos(a), .58*math.sin(a), .96), .035, n=8, mat='dark') for a in [TAU*k/8 for k in range(8)]]
def cable(g, F, P):
    """anchor chain along the deck points P: studded links, stoppers, hawse pipe at the end"""
    Q = [(x, y, float(F.deck(x))+.10+.055+(.30 if i == 0 else 0)) for i, (x, y) in enumerate(P)]; g.links(Q+[(P[-1][0]+.35, P[-1][1]+.03, Q[-1][2]-.35)], .056, 'anchorchain', True, 5, 7, pitch=.24); a = math.atan2(P[-1][1]-P[-2][1], P[-1][0]-P[-2][0])
    with g.at((*P[-1], float(F.deck(P[-1][0]))+.09), rz=a): g.lathe([(.62, 0), (.60, .10), (.48, .16), (.36, .10), (.34, -.3)][::-1], 26, 'haze', False, False); g.add(circle(.35, 20, .0), [tuple(range(20))], 'dark')
    for t in (.42, .72):                                                           # chain stoppers
        c = Vector(Q[1]).lerp(Vector(Q[2]), t)
        with g.at(tuple(c-Vector((0, 0, .055))), rz=a): g.box(-.35, .35, -.20, .20, 0, .04, 'haze'); [g.box(-.2, .2, *sorted((s*.10, s*.16)), .04, .24, 'haze') for s in (-1, 1)]; g.cyl((-.05, -.18, .24), (-.05, .18, .24), .03, n=8, mat='steel')

def destroyer(no='163', fine=True):
    """Arleigh Burke type, flight IIA. no = hull number; fine = film, else game"""
    g, F, rng, no = Geo() if fine else Low(), DD, random.Random(5), str(no); dk = lambda x: float(F.deck(x)); E = lambda x, q=0.: F.at(x, dk(x))[0].y-q; H = 'esc_hull' if fine else 'red'
    skin(g, F, fine); scuppers(g, F); fender_marks(g, F, (35.5, 24.5, 7.5, -9.5, -31.5))
    # below water: sonar dome, bilge keels, running gear
    g.loft([[(x, w*math.cos(t), -7.15+h*math.sin(t)) for t in [TAU*k/18 for k in range(18)]] for x, w, h in ((67.3, .1, .1), (67.0, .9, .85), (65.8, 1.65, 1.6), (63.5, 2.2, 2.1), (60, 2.5, 2.25), (56, 2.4, 2.2), (52, 1.6, 1.8), (48.5, .5, 1.1))], H)
    for s in (1, -1): g.loft([[(x, s*(y+a*.7), z-a*.7+b) for a, b in ((-.3, -.05), (k, 0), (-.3, .05))] for x, y, z, k in ((20, 7.0, -4.9, 0), (14, 7.3, -4.9, .9), (-14, 7.4, -4.9, .9), (-22, 7.2, -4.8, 0))], H)
    gear(g, F, -64.6, 3.5, -4.1, 2.55, -40, (-69.6, -1.45, 2.9, 4.1))
    # numbers, draught marks, name
    for s in (1, -1):
        hullnum(g, F, no, 67.4, 6.02, 2.48, s); hullnum(g, F, no, -71.2+(0 if s > 0 else 2.), 2.75, .80, s, shade=False, seg=.6)
        if fine: [hullnum(g, F, t, x, z, .17, s, w=.09, seg=1., shade=False) for x, q in ((65.6, 0), (-74.6, 0)) for t, z in (('20', -.42), ('21', -.12), ('22', .18), ('23', .48))]
    stern_name(g, F, {0: 'TOLLIVER', 1: 'NORTHWICK', 2: 'ASHGROVE'}[int(no) % 3 if no.isdigit() else 0], .9, 3.05, .78); stern_name(g, F, 'DDG '+no, .9, 2.2, .46)
    for y in (-3.0, -4.1):                                                             # towed-array and decoy ports in the transom
        with g.at((float(F.stern(2.4)), y, 2.4), ry=-R90): g.lathe([(.30, -.4), (.34, .10), (.44, .20), (.52, .14), (.54, 0)][::-1], 28, 'steel', False, False); g.add(circle(.31, 24, -.02), [tuple(range(24))], 'dark')
    # ---- forecastle
    def stem_ring(a):                                                                  # foot of the centreline bolster on both bows, tight round the stem
        s, f = math.sin(a), math.cos(a); z = 7.42+1.12*f; x = float(F.stem(z))-1.75*abs(s)**.8-.02; p, q = F.at(x, z, -1 if s > 0 else 1); return p, q
    hawse(g, stem_ring, (74.72, 0, 7.28), (.93, 0, -.36), .74); stowed(g, (75.02, 0, 7.14), (.93, 0, -.36), (0, 1, 0), 1., m='haze')
    hawse(g, lambda a: F.at(69.7+1.8*math.sin(a), 8.72+.80*math.cos(a), 1), (71.75, 2.98, 9.22), (1, -.10, -.02), .58); stowed(g, (72.10, 2.98, 9.18), (1, -.10, -.02), (0, .10, 1), 1.5, True, 'haze')
    for s in (1, -1):                                                                  # bullnose: the bulwarks sweep up into a closed fairlead at the tip
        X = [75.7, 76.0, 76.4, 76.8, 77.2, 77.55]; hb = lambda x: .44*smooth(75.6, 77.0, x)+.02; o = lambda x: s*(max(.03, E(min(x, 77.45)))+hb(x)*.30); g.grid([[(x, s*E(min(x, 77.45)), dk(x)-.02), (x+.05, o(x), dk(x)+hb(x)), (x+.03, o(x)-s*.16, dk(x)+hb(x)+.05), (x-.03, o(x)-s*.24, dk(x)+hb(x)-.03), (x-.05, s*max(.0, E(min(x, 77.45))-.28), dk(x)+.02)] for x in X], 'haze', flip=s > 0)
    with g.at((77.50, 0, dk(77.5)+.22), ry=.12): g.loft([[(.10*math.sin(q)-.02*math.cos(t)**2, .45*math.cos(t)*(1+.25*math.cos(q)), .25*math.sin(t)*(1+.42*math.cos(q))) for q in [TAU*k/12 for k in range(12)]] for t in [TAU*j/32 for j in range(33)]], 'haze', False, False); g.box(-.6, -.05, -.42, .42, -.30, -.24, 'haze')
    X = [76.1, 75.2, 73.6, 71.8, 69.5, 66.5, 63, 59, 55, 51, 47, 43, 39, 35, 31.5, 29.1]
    for s in (1, -1): lifeline(g, [(x, s*E(x, .10), dk(x)) for x in X], step=2.25, lean=.27)
    for s in (1, -1):
        for x, q in ((73.6, .55), (68.3, .65), (56.5, .75), (36.2, .75)): bitts(g, (x, s*E(x, q), dk(x)+.02), s*-math.atan2(E(x-2)-E(x+2), 4))
        for x in (75.4, 71.9, 67.2, 61.5, 51.8, 42, 33.4): chock(g, (x, s*E(x, .2), dk(x)), s*-math.atan2(E(x-1)-E(x+1), 2))
    z = dk(64.2)+.09
    with g.at((64.2, .95, z)): g.lathe([(.98, 0), (.98, .12), (.70, .16), (.62, .30), (.80, .42), (.80, .48), (.58, .56), (.52, .85), (.60, 1.12), (.72, 1.18), (.72, 1.26), (.3, 1.32)], 32, 'haze'); [g.box(.6*math.cos(a)-.05, .6*math.cos(a)+.05, .6*math.sin(a)-.05, .6*math.sin(a)+.05, .16, .42, 'greydark') for a in [TAU*k/10 for k in range(10)]]
    capstan(g, (66.0, -1.25, dk(66)+.09))
    [cable(g, F, P) for P in ([(64.6, .30), (66.6, .16), (69.2, .06), (71.6, 0)], [(64.6, 1.60), (66.4, 2.1), (68.6, 2.75), (70.1, 3.15)])]
    for x, y in ((63.0, 1.7), (63.2, .25)):                                            # hand wheels of the windlass brakes
        g.cyl((x, y, dk(x)+.08), (x, y, dk(x)+.95), .035, n=8)
        with g.at((x, y, dk(x)+.98)): g.loft([circle(.19+.022*math.cos(q), 18, .022*math.sin(q)) for q in [TAU*k/6 for k in range(7)]], 'red', False, False); [g.cyl((0, 0, 0), (.19*math.cos(a), .19*math.sin(a), 0), .012, n=5, mat='red') for a in (0, 2.1, 4.2)]
    with g.at((61.9, 1.5, dk(61.9)+.09), rz=.15): g.prism([(-.05, -1.15), (.05, -1.15), (.05, 1.15), (-.05, 1.15)], 0, 1.45, 'haze', poly1=[(-.25, -1.15), (-.17, -1.15), (-.17, 1.15), (-.25, 1.15)]); [g.add([(-.1, y, 0), (-.85, y, 0), (-.25, y, 1.2)], [(0, 1, 2), (2, 1, 0)], 'haze') for y in (-1, 0, 1)]; g.cbox((-.5, .4, .55), (.4, .7, .9), 'haze2'); g.cbox((-.42, -.55, .45), (.35, .5, .8), 'greydark')
    with g.at((61.6, -2.3, dk(61.6)+.09), rz=.1): g.cyl((0, -.75, .72), (0, .75, .72), .46, n=26, mat='rope'); [g.cyl((0, q, .72), (0, q+.05, .72), .66, n=28, mat='haze') for q in (-.8, .75)]; [g.prism([(-.4, q-.03), (.4, q-.03), (.4, q+.03), (-.4, q+.03)], 0, .75, 'haze', poly1=[(-.06, q-.03), (.06, q-.03), (.06, q+.03), (-.06, q+.03)]) for q in (-.88, .88)]
    for x, y, r, h in ((69.0, -1.15, .22, .5), (67.7, 1.35, .2, .45), (60.3, 3.2, .26, .55), (58.8, -3.4, .24, .5), (45.0, 4.2, .24, .5)): g.cyl((x, y, dk(x)), (x, y, dk(x)+h), r*.6, n=14); g.cyl((x, y, dk(x)+h), (x, y, dk(x)+h+.16), r, r*.7, n=18, mat='haze2')
    for x, y, a, b in ((58.6, 2.1, .9, .9), (52.0, -3.6, 1.1, .8), (44.2, -5.6, .9, .9), (67.4, -.1, .6, .6)): g.box(x-a/2, x+a/2, y-b/2, y+b/2, dk(x), dk(x)+.22, 'haze'); g.box(x-a/2+.05, x+a/2-.05, y-b/2+.05, y+b/2-.05, dk(x)+.22, dk(x)+.27, 'nonskid'); [g.cbox((x-a/2, y+q, dk(x)+.26), (.12, .1, .08), 'haze') for q in (-.2, .2)]
    for P in ([(52.6, -4.2), (52.6, 4.2)], [(59.6, -4.2), (59.6, 4.2)], [(52.45, 4.2), (59.75, 4.2)], [(52.45, -4.2), (59.75, -4.2)]): stripe(g, F, P, .28)
    [stripe(g, F, [(56.1, k*1.02-.36), (56.1, k*1.02+.36)], .20) for k in range(-6, 7) if abs(k*1.02) < E(56.1)-.9]
    fine and stripe(g, F, [(47.9+8.3*math.cos(k*.07-1.45), 7.7*math.sin(k*.07-1.45)) for k in range(43)], .07, 'red')
    mk45(g, (47.9, 0, dk(47.9)+.06)); vls(g, 41.5, 0, 2, 2, dk(41.4)+.02, .32)
    for s in (1, -1):                                                                  # breakwater
        with mir(g, s):
            a, b, u, k = Vector((45.0, 0, dk(45)+.05)), Vector((43.7, 4.9, dk(43.7)-.02)), Vector((.34, 0, .55)), Vector((-.035, 0, 0)); g.loft([[tuple(p) for p in (q, q+u, q+u+k, q+k)] for q in (a, b)], 'haze'); g.cyl(a+u, b+u, .03, n=8); [g.add([p+k, p+u*.9+k, p+Vector((-.30, 0, 0))], [(0, 1, 2), (2, 1, 0)], 'haze') for p in [a.lerp(b, (i+.5)/4) for i in range(4)]]
    # ---- forward deckhouse
    r2 = 2**.5; xf, df = (lambda z: 27.95-.208*(z-11.4)), (lambda z: 23.5-.37*(z-11.4)); da, xa = (lambda z: -7.4+.37*(18.8-z)), (lambda z: 12.3+.284*(z-11.4)); ys = lambda z: 9.2-(.185 if z > 11.2 else .125)*(z-11.2)
    P = lambda z: sym([(xf(z), r2*df(z)-xf(z)), (r2*df(z)-ys(z), ys(z)), (ys(z)-r2*da(z), ys(z)), (xa(z), xa(z)+r2*da(z))])
    A1 = sym([(28.85, 9.72), (24.2, 9.80)]), sym([(28.65, 9.42), (24.2, ys(9.05))]); block(g, *A1, 6.36, 9.05); A2 = sym([(24.3, ys(6.4)), (7.9, ys(6.4))]), sym([(24.05, 9.2), (7.9, 9.2)]); block(g, *A2, 6.3, 11.2)
    FB = sym([(33.45, 3.5), (28.3, 6.0), (27, 6.0)]), sym([(32.9, 2.95), (27.9, 5.25), (27, 5.25)]); block(g, *FB, 6.5, 11.35)
    for a, b in ((9.05, 11.2), (11.2, 15.05)): block(g, P(a), P(b), a, b)
    # bridge: tilted front and corner plates carried up to the sill, window band, roof
    yw = 7.0; W0 = lambda z: [(xf(z), r2*df(z)-xf(z)), (r2*df(z)-yw, yw), (20.3, yw)]; block(g, sym(W0(15.05)), sym(W0(16.35)), 15.05, 16.35); PH = sym([(26.94, 4.02), (23.88, 7.08), (20.3, 7.08)])
    band(g, PH, 16.33, 17.30, (0, 1, 3, 4, 5)); roof = sym([(27.12, 4.10), (23.96, 7.26), (20.2, 7.26)]); g.prism(roof, 17.30, 17.5, 'haze', top='nonskid')
    for (a, b) in zip(roof[-1:]+roof, roof[:3]) if fine else ():                       # guard rails folded down along the roof edge
        a, b = Vector((*a, 17.53)), Vector((*b, 17.53)); n = max(1, round((b-a).length/1.25)); o = Vector((b.y-a.y, a.x-b.x, 0)).normalized(); [(g.cyl(p-o*.10, p+o*.42+(b-a).normalized()*.5, .02, n=5), g.cbox(tuple(p-o*.12), (.12, .12, .14), 'haze')) for p in [a.lerp(b, (k+.4)/n) for k in range(n)]]
    if fine:
        room(g, 15.1, 2.3, 20.6, 26.5, -3.8, 3.8); g.prism(sym([(26.6, 3.9), (23.6, 6.9), (20.4, 6.9)]), 15.06, 15.1, 'nonskid'); g.prism(sym([(26.7, 3.9), (23.6, 6.9), (20.4, 6.9)]), 17.30, 17.34, 'inside')
        with g.at((26.55, 3.6, 15.1), rz=-R90): desk(g, 7.2, 1)
        with g.at((0, 0, 15.1)): chair(g, 24.3, 2.9, .3); chair(g, 24.3, -2.9, -.3); g.box(22.9, 23.5, -.7, .7, 0, 1.0, 'panelblack')
    AB = lambda z: sym([(20.2+(18.8-z)*.42, ys(z)), (ys(z)-r2*da(z), ys(z)), (xa(z), xa(z)+r2*da(z))]); block(g, AB(15.05), AB(18.8), 15.05, 18.8)
    for i, z0, z1 in ((0, 11.2, 16.35), (6, 11.2, 16.35)):                             # forward arrays
        f, W, h = face(g, P(z0), P(z1), z0, z1, i)
        with f: spy(g, W/2+(.15 if i == 0 else -.15), 2.75, 1.9, 2.0)
    for i in (2, 4):
        f, W, h = face(g, P(11.2), P(18.8), 11.2, 18.8, i)
        with f: spy(g, W/2, 5.35, 1.9, 2.0); [g.cyl((W/2+q, 0, 1.6), (W/2+q, -.12, 1.6), .16, n=14, mat='haze2') for q in (-1.4, 1.4)]
    f, W, h = face(g, P(11.4), P(16.35), 11.4, 16.35, 7)                               # bridge face: rungs, seam, lamps, brackets
    with f:
        for x in (W/2+.9, W/2-2.6): [g.tube([(x-.17, 0, z), (x-.17, -.13, z), (x+.17, -.13, z), (x+.17, 0, z)], .014, 5) for z in np.arange(.2, h-.5, .30)]
        g.box(.1, W-.1, -.012, 0, h-1.15, h-1.10, 'haze2'); [(g.cyl((x, 0, z), (x, -.22, z-.03), .03, n=6), g.cyl((x, -.18, z-.03), (x, -.34, z-.10), .09, .14, n=12, mat='haze2')) for x, z in ((1.0, 2.6), (W/2+.2, 1.7), (W/2+.2, 1.35), (W-1.2, 2.5))]; g.cbox((W/2-1.3, -.1, h-1.5), (.5, .2, .1), 'greydark'); g.cyl((W/2+2.0, -.02, h-1.6), (W/2+2.0, -.55, h-1.6), .05, n=8)
    g.prism([(28.0, 2.75), (28.95, 2.95), (28.95, 3.65), (27.0, 3.95)], 13.75, 14.25, 'haze', poly1=[(27.1, 2.5), (29.25, 2.7), (29.25, 3.9), (26.6, 4.1)]); radome(g, (28.45, 3.3, 14.25), .76, .16, True)
    for s in (1, -1):
        with mir(g, s):                                                                # bridge wing, countermeasures platform, rafts, louvres
            q = lambda z: r2*df(z)-ys(z); W1 = [(q(16.35), ys(16.35)), (q(16.35)-1.30, ys(16.35)+1.30), (17.55, ys(16.35)+1.30), (17.55, 7.0), (22.0, 7.0)][::-1]; g.prism(W1, 14.86, 14.98, 'haze', top='nonskid'); yo = ys(16.35)+1.30
            for a, b in zip(W1[::-1], W1[::-1][1:4]):                                  # bridge wing: bulwark in line with the array plate, capped and stiffened
                a, b = Vector((*a, 14.86)), Vector((*b, 14.86)); n = Vector((a.y-b.y, b.x-a.x, 0)).normalized()*.06; g.loft([[tuple(p+Vector((0, 0, z))), tuple(p-n+Vector((0, 0, z))), tuple(e-n+Vector((0, 0, z))), tuple(e+Vector((0, 0, z)))] for z in (0, 1.50) for p, e in ((a, b),)], 'haze'); g.loft([[tuple(p+n*k+Vector((0, 0, z))) for k, z in ((.6, 1.47), (.6, 1.54), (-1.7, 1.54), (-1.7, 1.47))] for p in (a, b)], 'haze')
            [beam(g, (x, yo-.1, 14.86), (x, ys(13.9)-.02, 13.75), .09, .09) for x in (18.0, 19.6, 21.0)]; g.add([(22.1, 7.0, 14.98), (22.3, ys(15.05), 15.05), (22.42, ys(16.35), 16.35), (22.1, 7.0, 16.35)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'haze')
            g.cyl((20.9, 8.9, 14.98), (20.9, 8.9, 16.2), .12, n=14); g.cyl((20.9, 8.9, 16.2), (20.9, 8.9, 16.42), .20, n=18, mat='haze2'); g.cyl((20.9, 8.9, 16.42), (20.9, 8.9, 16.62), .06, .1, n=10, mat='greydark'); g.cyl((18.3, 9.1, 14.98), (18.3, 9.1, 16.5), .05, n=8)
            with g.at((18.3, 9.1, 16.74), rz=.5): g.cyl((-.20, 0, 0), (.22, 0, 0), .20, n=20, mat='haze'); g.cyl((.22, 0, 0), (.24, 0, 0), .175, n=20, mat='glass'); g.cyl((0, -.24, 0), (0, .24, 0), .03, n=6); g.cbox((-.05, 0, -.26), (.08, .5, .06), 'haze')
            g.prism([(23.3, 9.0), (23.0, 10.35), (17.9, 10.35), (17.7, 9.0)][::-1], 11.08, 11.2, 'haze', top='nonskid'); g.rail([(23.25, 9.3, 11.2), (22.95, 10.3, 11.2), (17.95, 10.3, 11.2), (17.75, 9.3, 11.2)], 1.1, .9)
            for x in (18.3, 20.3, 22.6): beam(g, (x, 10.2, 11.05), (x, 9.42, 9.75), .10, .10)
            with g.at((20.5, 9.75, 11.2)): g.cyl((0, 0, 0), (0, 0, .55), .34, .26, n=18); g.cbox((0, 0, .75), (.8, .7, .5), 'greydark'); g.cbox((0, 0, 1.55), (2.1, .95, 1.05), 'haze2'); g.cbox((-.75, .1, 2.2), (.5, .5, .28), 'haze2'); [g.box(x-.42, x+.42, .47, .52, 1.12, 1.98, 'white') for x in (-.52, .52)]; g.box(1.04, 1.09, -.4, .4, 1.12, 1.98, 'white')
            f, W, h = on(g, (24.3, ys(6.4), 6.4), (7.9, ys(6.4), 6.4), (24.05, 9.2, 11.2)); U = lambda x: 24.3-x; Z = lambda z: (z-6.4)*h/4.8
            with f:
                for x in (16.05, 14.4): [raft(g, U(x), Z(z)) for z in (11.2, 10.25)]
                for a, b in ((13.5, 12.05), (11.75, 10.3), (9.95, 8.45)): louvre(g, U(a), U(b), Z(9.72), Z(11.0))
                raft(g, U(6.9), Z(9.75)); raft(g, U(6.9), Z(8.65)); [g.cbox((U(x), -.08, Z(z)), (a, .16, b), 'haze') for x, z, a, b in ((21.5, 7.3, .35, .3), (11.2, 8.2, .3, .25), (17.6, 8.0, .25, .4))]; g.cyl((U(23.0), -.05, Z(6.5)), (U(23.0), -.05, Z(9.0)), .045, n=8)
            f, W, h = on(g, (28.85, 9.72, 6.4), (24.3, 9.8, 6.4), (28.65, 9.42, 9.05))
            with f: g.cbox((3.2, -.06, 1.7), (.3, .12, .3), 'haze')
            f, W, h = on(g, (28.85, 5.9, 6.42), (28.85, 9.72, 6.42), (28.65, 5.9, 9.05))   # front of the lower house: door, hoses, lockers
            with f: clutter(g, (0, 0), (W, 0), 0, h, rng, 1, 1.1); [g.box(x, x+.9, -.55, 0, 0, 1.3, m) for x, m in ((.15, 'haze2'), (2.75, 'haze'))]
            f, W, h = on(g, (33.45, 3.5, 6.6), (28.3, 6.0, 6.6), (32.9, 2.95, 11.35))
            with f: clutter(g, (0, 0), (W, 0), 0, 2.5, rng, 1, .8); clutter(g, (0, 0), (W, 0), 2.55, h-.1, rng, 1, .7); [g.loft([[(x+a, -.02-b, z) for a, b in ((-.2, 0), (-.16, .20), (.16, .20), (.2, 0))] for x, z in ((q, 2.95), (q, 3.4), (q, 3.95))], 'orange') for q in (1.2, 1.75)]
            f, W, h = face(g, P(9.05), P(11.2), 9.05, 11.2, 0)
            with f:                                                                    # refuelling and fire station under the array
                door(g, .9, 0); g.box(3.6, 4.6, -.45, 0, .5, 1.7, 'haze2'); g.tube([(3.9, -.45, 1.25), (3.7, -.9, 1.2), (3.45, -.95, .5), (2.9, -.8, .16), (2.0, -.75, .15)], .10, 10, 'black'); g.cyl((4.6, -.25, 1.2), (5.1, -.35, 1.2), .10, n=12, mat='white'); g.cbox((2.2, -.12, 1.75), (.5, .24, .4), 'red'); [g.cyl((q, 0, 1.95), (q, -.3, 1.95), .05, n=8) for q in (1.7, 3.1, 5.4)]; g.cbox((5.4, -.1, 1.0), (.6, .2, .8), 'haze')
            g.rail([(27.0, 5.35, 9.05), (28.6, 5.6, 9.05), (28.6, 9.32, 9.05), (24.5, 9.32, 9.05)], 1.1, 1.3)
            for q, x, y in ((0, 25.35, 4.35), ): radome(g, (x, y, 17.5), 1.13)
            radome(g, (16.75, 4.45, 18.8), 1.22); radome(g, (19.35, 5.4, 18.8), .86) if s > 0 else g.rail([(20.0, 5.2, 18.8), (18.6, 6.9, 18.8), (17.8, 6.9, 18.8)], .9, 1.2); g.box(11.4, 13.1, 3.3, 5.1, 17.35, 17.5, 'haze'); g.cyl((12.2, 3.0, 15.6), (12.3, 4.3, 17.35), .1, n=8); g.rail([(11.4, 5.05, 17.5), (13.1, 5.05, 17.5), (13.1, 3.4, 17.5)], .95, 1.); radome(g, (12.2, 4.3, 17.5), .72, .34, True)
    f, W, h = on(g, (33.45, -3.5, 6.6), (33.45, 3.5, 6.6), (32.9, -2.95, 11.35))        # face of the forward block
    with f:
        for x, w in ((.95, 1.5), (3.0, 1.1), (5.0, 1.7)): g.prism([(x-w/2, -.72), (x+w/2, -.72), (x+w/2, 0), (x-w/2, 0)], 0, 1.35, 'haze', poly1=[(x-w/2+.1, -.5), (x+w/2-.1, -.5), (x+w/2-.1, 0), (x-w/2+.1, 0)])
        for x in (1.7, 2.35, 4.05, 6.3): g.loft([[(x+a, -.02-b, z) for a, b in ((-.2, 0), (-.16, .2), (.16, .2), (.2, 0))] for z in (.35, .8, 1.3)], 'orange')
        clutter(g, (0, 0), (W, 0), 1.9, h-.15, rng, 0, .75); g.box(.2, W-.2, -.03, 0, 1.72, 1.78, 'haze')
        with g.at((3.2, -.12, 1.75), rx=R90): g.loft([circle(.34+.07*math.cos(TAU*k/10), 20, .07*math.sin(TAU*k/10)) for k in range(11)], 'orange', False, False)
    g.rail([(27.2, 5.2, 11.35), (27.9, 5.15, 11.35), (32.8, 2.9, 11.35), (32.8, -2.9, 11.35), (27.9, -5.15, 11.35), (27.2, -5.2, 11.35)], 1.1, 1.35)
    # tower on the wheelhouse roof, forward illuminator, mast
    T0, T1 = sym([(26.3, 1.95), (22.6, 3.1), (15.6, 3.1)]), sym([(24.3, .80), (22.3, 1.95), (16.0, 1.95)]); block(g, T0, T1, 17.5, 20.0); g.rail([(*p, 20.0) for p in sym([(24.2, .75), (22.3, 1.9), (16.1, 1.9)])], 1.0, 1.4, close=True)
    for i in (0, 1, 3, 4, 5):
        f, W, h = face(g, T0, T1, 17.5, 20., i)
        with f: [g.cbox((rng.uniform(.4, W-.4), -.18, rng.uniform(.3, h-.4)), (rng.uniform(.3, .7), .36, rng.uniform(.2, .6)), rng.choice(('haze', 'haze2', 'greydark'))) for _ in range(int(W*1.1))]; [g.cyl((x, -.07, 0), (x, -.07, h), .04, n=6) for x in (.25, W-.3)]; i in (1, 3) and door(g, W*.55, 0)
    g.cyl((23.7, .3, 20), (23.7, .3, 20.35), .2, n=12); g.cbox((23.7, .3, 20.55), (.5, 1.15, .36), 'haze'); g.cyl((23.7, .3, 20.7), (23.7, .3, 21.0), .40, .3, n=18, mat='haze2'); spg62(g, (21.6, 0, 20.0), .45, .50)
    for s in (1, -1): g.cbox((26.2, s*1.4, 18.7), (1.3, .16, .10), 'haze2'); g.cyl((24.6, s*3.4, 17.5), (24.6, s*3.4, 18.9), .04, n=6); whip(g, (20.6, s*7.2, 17.5), (.02, s*.12, 1), 4.2, .03)
    dd_mast(g, F)
    # aft face of the forward house, wall between mast legs and funnel
    f, W, h = face(g, P(11.2), P(18.8), 11.2, 18.8, 3)
    with f: clutter(g, (0, 0), (W, 0), 0, 2.4, rng, 1, .9); clutter(g, (0, 0), (W, 0), 2.6, 5.0, rng, 1, .7)
    g.rail([(9.3, 9.1, 11.2), (8.0, 9.1, 11.2)], 1.1, 1.); g.rail([(24.0, 9.12, 11.2), (22.8, 9.12, 11.2)], 1.1, 1.)
    funnels(g, rng, fine); midship(g, F, rng, fine, dk, E); hangar(g, F, rng, fine, dk, E); return dress(g)

def funnels(g, rng, fine):
    """two uptakes with flush openings in rusty tops, screened louvres, pole aerials; the after one steps down to two illuminators"""
    top = 'esc_stack' if fine else 'black'; dk = 'black' if not fine else 'dark'
    def side(lo, hi, z0, z1, s): f, W, H = face(g, lo, hi, z0, z1, 0 if s > 0 else 2); return f, (lambda x: lo[0][0]-x if s > 0 else x-lo[1][0]), (lambda z: (z-z0)*H/(z1-z0))
    def lou(lo, hi, z0, z1, L):
        for s in (1, -1):
            f, u, v = side(lo, hi, z0, z1, s)
            with f: [louvre(g, *sorted((u(a), u(b))), v(c), v(d)) for a, b, c, d in L]
    def holes(z, H):
        for x, y, rx, ry in H: g.loft([[(x+rx*k*c, y+ry*k*q, z+h) for c, q, _ in circle(1, 28)] for k, h in ((1.09, 0), (1.09, .05), (1.0, .05), (1.0, .012))], top, False, False); g.add([(x+rx*c, y+ry*q, z+.014) for c, q, _ in circle(1, 28)], [tuple(range(28))], dk)
    A = sym([(10.62, 3.95), (-.35, 3.47)]), sym([(9.5, 1.75), (1.5, 1.4)]); block(g, *A, 9.5, 18.25, top); lou(*A, 9.5, 18.25, ((8.25, 6.45, 11.9, 13.9), (5.95, 4.5, 11.9, 13.9), (4.0, 2.6, 11.9, 13.9))); holes(18.25, ((7.55, .1, 1.45, 1.0), (3.35, -.05, 1.35, .95), (5.45, .55, .42, .36)))
    for s in (1, -1):                                                                  # crest on the uptake
        f, u, v = side(*A, 9.5, 18.25, s)
        with f, g.at((u(5.6), -.012, v(16.7)), rx=R90): g.add(circle(.92, 40, .0), [tuple(range(40))], 'red'); g.add(circle(.83, 40, .006), [tuple(range(40))], 'white'); g.decal([(-.62, -.62, .012), (.62, -.62, .012), (.62, .62, .012), (-.62, .62, .012)], DECAL['badge2']); g.loft([circle(k, 40, h) for k, h in ((.92, 0), (.95, .02), (.92, .035), (.90, .02))], 'white', False, False)
    f, W, H = face(g, *A, 9.5, 18.25, 1)
    with f:                                                                            # after face: ladder, aerial platform with two poles
        g.ladder((1.0, -.16, 0), (1.0, -.16, H-.2), .42, out=(0, -1, 0)); g.box(W/2-1.35, W/2+1.35, -1.25, 0, 6.35, 6.45, 'haze'); g.rail([(W/2-1.3, 0, 6.45), (W/2-1.3, -1.2, 6.45), (W/2+1.3, -1.2, 6.45), (W/2+1.3, 0, 6.45)], 1., 1.); [g.cyl((W/2+q, -1.1, 6.35), (W/2+q, -.05, 5.1), .05, n=6) for q in (-1.2, 1.2)]; clutter(g, (.1, 0), (W-.1, 0), 0, 2.6, rng, 1, .8)
    for s in (1, -1): a, d = Vector((.55, s*.72, 15.95)), Vector((-4.45, s*.22, 4.5)).normalized(); g.cyl(a-Vector((0, 0, .5)), a+Vector((0, 0, .15)), .14, n=10); g.cyl(a, a+d*1.1, .115, n=10, mat='haze'); g.cyl(a+d*1.0, a+d*6.5, .075, .05, n=8, mat='haze2'); g.cyl(a+d*1.05, a+d*1.4, .15, n=10, mat='haze2')
    y = lambda z: 3.45-.178*(z-9.6)
    B = sym([(-5.0, y(6.3)), (-16.9, y(6.3))]), sym([(-8.2, y(18.35)), (-15.75, y(18.35))]); block(g, *B, 6.3, 18.35, top)
    C = sym([(-16.585, y(9.6)), (-20.7, y(9.6))]), sym([(-15.888, y(16.9)), (-19.35, y(16.9))]); block(g, *C, 9.6, 16.9); D = sym([(-20.7, y(9.6)), (-24.0, y(9.6))]), sym([(-19.794, y(14.5)), (-23.1, y(14.5))]); block(g, *D, 9.6, 14.5)
    lou(*B, 6.3, 18.35, ((-8.1, -10.1, 12.2, 14.1), (-10.55, -12.0, 12.2, 14.1), (-12.45, -14.5, 12.2, 14.1))); lou(*C, 9.6, 16.9, [(-a, -b, c, d) for a, b, c, d in ((17.05, 18.2, 12.35, 14.1), (18.5, 19.5, 12.35, 14.1), (17.2, 18.05, 9.95, 11.95), (18.3, 19.15, 9.95, 11.95), (19.4, 20.25, 9.95, 11.95))]); lou(*D, 9.6, 14.5, [(-a, -b, 9.95, 11.95) for a, b in ((21.05, 21.95), (22.25, 23.4))])
    holes(18.35, ((-9.95, .1, 1.35, 1.05), (-14.2, 0, 1.1, 1.0), (-12.1, .7, .42, .38), (-12.2, -.75, .3, .28)))
    for x, z in ((-18.6, 16.9), (-22.35, 14.5)): spg62(g, (x, 0, z), math.pi, .62)
    for x0, x1, z, w in ((-15.95, -19.3, 16.9, y(16.9)), (-19.6, -23.05, 14.5, y(14.5))): g.rail([(x0-.1, w-.08, z), (x1, w-.14, z), (x1, -w+.14, z), (x0-.1, -w+.08, z)], 1.05, 1.1)
    for P, i, z0, z1 in ((B, 3, 6.3, 18.35), (C, 1, 9.6, 16.9), (D, 1, 9.6, 14.5)):
        f, W, H = face(g, *P, z0, z1, i)
        with f:
            g.ladder((W*.66, -.16, 0), (W*.66, -.16, H-.1), .42, out=(0, -1, 0))
            if i == 3: g.box(W/2-1.3, W/2+1.1, -1.0, 0, 10.35, 10.45, 'haze'); g.rail([(W/2-1.25, 0, 10.45), (W/2-1.25, -.95, 10.45), (W/2+1.05, -.95, 10.45), (W/2+1.05, 0, 10.45)], 1., 1.); [g.cyl((q, -.9, 10.35), (q, 0, 9.2), .05, n=6) for q in (W/2-1.2, W/2+1)]; clutter(g, (0, 0), (W*.55, 0), 3.4, 6.0, rng, 0, .7); g.cbox((W*.3, -.2, 8.3), (.5, .4, .4), 'haze2')
            else: clutter(g, (0, 0), (W*.55, 0), 0, 2.6, rng, 1 if P is D else 0, 1.); [g.loft([[(x+a, -.03-b, z) for a, b in ((-.24, 0), (-.19, .24), (.19, .24), (.24, 0))] for z in (.7, 1.1, 1.75)], 'orange') for x in (W*.2, W*.88) if P is D]
    a = Vector((-7.0, .2, 17.0)); g.cyl(a, a+Vector((0, 0, .45)), .17, .13, n=12); g.cyl(a+Vector((0, 0, .4)), a+Vector((-1.45, 0, 9.6)), .085, .022, n=8, mat='greydark')
    for s in (1, -1):                                                                  # working rig on the side plates
        f, u, v = side(*B, 6.3, 18.35, s)
        with f: [g.loft([[(u(x)+a, -.03-b, v(z)) for a, b in ((-.22, 0), (-.17, .2), (.17, .2), (.22, 0))] for z in (q, q+.45, q+1.0)], 'orange') for x, q in ((-10.8, 10.1), (-10.9, 11.2)) if s < 0 or q < 11]; [g.cbox((u(x), -.1, v(z)), (.3, .2, .24), 'greydark') for x, z in ((-9.0, 11.5), (-13.4, 11.5), (-15.2, 11.2))]

def midship(g, F, rng, fine, dk, E):
    """waist: passage with replenishment posts between the uptakes, after house with an open gallery to port and the boat deck to starboard"""
    # house under the forward uptake
    g.prism([(8, 7.6), (5.7, 7.6), (5.7, 5.1), (-1.6, 5.1), (-1.6, -5.1), (5.7, -5.1), (5.7, -7.6), (8, -7.6)], 6.3, 9.5, 'haze', top='nonskid')
    for s in (1, -1):
        with mir(g, s):                                                                # hull plating carried up aft of the deckhouse, rounded passage door
            y0, y1 = 9.80, 9.415; a = [(7.95, y0, 6.3), (2.05, y0, 6.3), (2.45, y0-.10, 7.0), (4.0, y1, 9.45), (7.95, y1, 9.45)]; b = [(x, y-.10, z) for x, y, z in a]
            f, W, H = on(g, a[0], a[1], (7.95, y1, 9.45))
            with f:
                pol = [(0, 0), (5.9, 0), (5.5, .7), (4.0, 3.17), (0, 3.17)]; hole = [(x, z) for x, _, z in rrect(3.05, 4.75, .42, 2.05, .32, 0, 5)]
                ring = pol[2:]+pol[:3]+[hole[0]]+hole[::-1]      # plate with an opening: outline joined to the hole by a slit
                g.add([(x, 0, z) for x, z in ring], [tuple(range(len(ring)))], 'haze'); g.loft([[(x, d, z) for x, z in hole] for d in (0, .25)], 'haze', False, False)
                g.box(5.35, 5.9, .0, .06, 0, .05, 'haze')
            g.prism([(2.5, 5.1), (5.7, 5.1), (5.7, 7.6), (2.5, 7.6)], 9.36, 9.5, 'haze', top='nonskid'); g.add([(7.95, y0, 6.3), (7.95, y1, 9.45), (7.88, 9.3, 9.45), (7.88, 9.7, 6.3)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'haze'); g.box(2.5, 8, 5.1, y0-.3, 6.3, 6.36, 'greydark'); g.box(2.55, 2.75, 5.1, 7.6, 6.36, 9.4, 'haze'); g.prism([(3.9, 7.5), (8, 7.5), (8, 9.3), (3.9, 9.3)], 9.40, 9.52, 'haze', top='nonskid')
            g.rail([(7.8, 9.2, 9.52), (4.0, 9.2, 9.52), (4.0, 7.6, 9.52), (2.6, 7.4, 9.5), (2.6, 5.0, 9.5), (-1.5, 5.0, 9.5), (-1.5, 3.6, 9.5)], 1.08, 1.4)
            for x, w in ((6.2, 1.25), (4.9, 1.25)): g.box(x-w/2, x+w/2, 4.6, 5.5, 9.52, 11.3, 'white'); [g.box(x+q-.27, x+q+.27, 5.5, 5.53, 9.65, 11.18, 'haze2') for q in (-.3, .3)]; g.box(x-w/2-.04, x+w/2+.04, 4.55, 5.56, 11.3, 11.36, 'white')
            for x0, x1 in ((2.35, 2.95), (1.0, 1.6)): g.prism([(x0, 6.4), (x1, 6.4), (x1, 6.7), (x0, 6.7)], 9.5, 11.7, 'haze', poly1=[(x0-.12, 6.35), (x1-.12, 6.35), (x1-.12, 6.6), (x0-.12, 6.6)]) if s > 0 else None
            # replenishment post: box column, sliding block, stays
            [(g.box(x-.19, x+.19, 2.72, 3.26, 6.3, 11.9, 'haze'), g.box(x-.13, x+.13, 3.26, 3.30, 6.5, 11.8, 'greydark')) for x in (-3.15, -2.3)]; g.box(-3.42, -2.03, 2.66, 3.34, 11.9, 12.15, 'haze'); g.box(-3.0, -2.45, 2.8, 3.5, 9.4, 10.1, 'haze2'); g.cyl((-2.72, 3.5, 9.75), (-2.72, 3.95, 9.75), .13, n=12, mat='steel'); g.cyl((-2.72, 2.95, 11.95), (-2.72, 2.95, 6.4), .02, n=5, mat='wire'); g.cbox((-2.72, 2.95, 6.9), (.5, .5, .7), 'greydark'); g.cyl((-2.7, 3.0, 11.4), (1.2, 2.6, 11.4), .08, n=10); g.cyl((-3.1, 3.0, 11.0), (-6.3, 3.0, 9.0), .08, n=10); g.cyl((-2.5, 3.0, 11.0), (1.0, 2.8, 9.6), .07, n=8); g.ladder((-3.42, 3.0, 6.4), (-3.42, 3.0, 11.6), .4, out=(-1, 0, 0))
    g.box(-5.0, -1.6, -1.6, 1.6, 9.36, 9.5, 'haze'); g.rail([(-1.6, 1.55, 9.5), (-6.0, 1.55, 9.5)], 1.05, 1.3); g.rail([(-1.6, -1.55, 9.5), (-6.0, -1.55, 9.5)], 1.05, 1.3)
    for s in (1, -1):                                                                  # inclined ladders from the main deck to the 01 level
        a, b = Vector((-5.0, s*4.6, 6.36)), Vector((-2.2, s*4.6, 9.5)); [g.cyl(a+Vector((0, q, 0)), b+Vector((0, q, 0)), .035, n=6, mat='haze') for q in (-.38, .38)]
        if fine: [g.box(p.x-.1, p.x+.1, p.y-.36, p.y+.36, p.z-.015, p.z+.015, 'steel') for p in [a.lerp(b, (k+.5)/11) for k in range(11)]]; [g.tube([a+Vector((0, q, .95)), b+Vector((0, q, .95))], .02, 6) for q in (-.4, .4)]
    # after house: sloping port wall behind the gallery, starboard wall behind the boats
    top = 9.65; lo = [(-5.6, -5.55), (-5.6, 8.45), (-33.2, 8.45), (-33.2, -5.55)]; hi = [(-6.2, -5.15), (-6.2, 7.85), (-33.2, 7.85), (-33.2, -5.15)]; block(g, lo, hi, 6.3, top)
    f, W, H = face(g, lo, hi, 6.3, top, 1); u = lambda x: -5.6-x
    with f:                                                                            # port gallery
        door(g, u(-15.8), 0); door(g, u(-29.9), 0) if fine else None; louvre(g, u(-10.6), u(-11.5), 1.5, 2.6); louvre(g, u(-20.3), u(-21.6), 1.2, 2.7); clutter(g, (u(-6.2), 0), (u(-14.8), 0), 0, H, rng, 1, .8); clutter(g, (u(-22.0), 0), (u(-31.0), 0), 0, H, rng, 1, .9)
        for x in (-7.6, -12.4, -23.4): g.cbox((u(x), -.42, 2.0), (1.15, .84, .7), 'haze2')
        g.box(u(-14.4), u(-22.8), -.60, 0, .55, 1.25, 'haze2') if fine else None; g.ladder((u(-28.4), -.2, 0), (u(-28.4), -.2, H+.9), .45, out=(0, -1, 0))
        if fine: g.tube([(u(-24.6), -.35, 1.7), (u(-24.3), -.9, 1.5), (u(-24.4), -1.0, .5), (u(-25.4), -1.0, .18), (u(-26.6), -.95, .15), (u(-27.0), -.9, .8), (u(-26.6), -.6, 1.6)], .11, 10, 'black'); g.cyl((u(-24.6), -.3, 1.7), (u(-24.6), 0, 1.7), .16, n=14, mat='white'); g.box(u(-22.95), u(-23.75), -1.02, -1.0, .35, 1.15, 'white'); [g.add([(u(-22.95)+a*.8, -1.03, .35+b*.8) for a, b in T], [(0, 1, 2)], m) for T, m in ((((0, 1), (.5, .5), (1, 1)), 'red'), (((0, 0), (1, 0), (.5, .5)), 'yellow'), (((0, 0), (.5, .5), (0, 1)), 'track'), (((1, 0), (1, 1), (.5, .5)), 'track'))]
    f, W, H = face(g, lo, hi, 6.3, top, 3); u = lambda x: x+33.2
    with f: louvre(g, u(-13.4), u(-11.4), .8, 2.6); door(g, u(-9.4), 0); door(g, u(-26.2), 0); clutter(g, (u(-9), 0), (u(-5.8), 0), 0, H, rng, 0, 1.); clutter(g, (u(-32.5), 0), (u(-14), 0), 0, H, rng, 1, .7); [g.loft([[(u(x)+a, -.03-b, z) for a, b in ((-.3, 0), (-.24, .26), (.24, .26), (.3, 0))] for z in (.8, 1.3, 2.0)], 'orange') for x in (-15.0, -8.0)]
    g.rail([(-6.3, 1.7, top), (-6.3, 7.75, top), (-32.8, 7.75, top)], 1.08, 1.6); g.rail([(-6.3, -1.7, top), (-6.3, -5.05, top), (-32.8, -5.05, top)], 1.08, 1.6)
    for x, y, r, L in ((-14.8, 7.1, .36, 1.7), (-19.6, 7.1, .36, 1.7)): g.cyl((x-L/2, y, top+.5), (x+L/2, y, top+.5), r, n=20, mat='canvas'); g.box(x-L/2+.2, x+L/2-.2, y-.3, y+.3, top, top+.25, 'haze')
    g.cbox((-17.1, 7.1, top+.5), (1.2, .75, 1.0), 'white'); [g.box(x-.6, x+.6, -4.9, -4.2, top, top+.9, 'haze2') for x in (-9.5, -21.5)]
    # tubes, boats, crane, life-rail along both sides of the main deck
    tubes(g, (-3.0, 7.75, 6.34), .06); tubes(g, (-7.2, -7.4, 6.34), -.10); rhib(g, (-25.9, -7.9, 6.36), 0.); rhib(g, (-13.9, -8.0, 6.36), 0.); crane(g, (-20.2, -7.3, 6.34), .30)
    for s, a, b in ((1, 1.7, -32.2), (-1, 1.7, -10.0), (-1, -18.0, -21.6), (-1, -30.2, -32.2)): lifeline(g, [(x, s*E(x, .12), 6.32) for x in np.linspace(a, b, 5)], 1.05, 1.9)
    for x, y, z, a, b, h, m in ((1.2, 8.6, 6.36, .9, .7, 1.1, 'white'), (-8.4, 9.0, 6.36, .8, .5, .8, 'yellow'), (-1.0, -8.5, 6.36, 1., .7, 1., 'haze2'), (-10.5, -6.2, 6.36, .7, .6, 1.2, 'haze2'), (-32, -7.6, 6.36, .8, 1.4, 1.2, 'haze2')): g.box(x-a/2, x+a/2, y-b/2, y+b/2, z, z+h, m)
    # close-in weapon on its house
    A = sym([(-23.0, 3.2), (-31.6, 3.2)]), sym([(-23.0, 2.9), (-31.2, 2.9)]); block(g, *A, top, 11.85); ciws(g, (-27.4, 0, 11.85), math.pi); g.rail([(-24.0, 2.8, 11.85), (-31.0, 2.8, 11.85), (-31.0, -2.8, 11.85), (-24.0, -2.8, 11.85)], 1.05, 1.5)
    for i in (0, 1, 2):
        f, W, H = face(g, *A, top, 11.85, i)
        with f: clutter(g, (0, 0), (W, 0), 0, H, rng, 1, .9)

def hangar(g, F, rng, fine, dk, E):
    """twin hangar with the after launcher field in its roof, landing control booth, flight deck with its markings and nets"""
    T, X = 9.65, [-33.2, -36, -40, -45, -50, -54.5]; q = lambda x: E(x, .36)
    for s in (1, -1):
        with mir(g, s):
            y = lambda x: E(x) if x > -54.4 else F.at(-54.5, 6.3)[0].y
            g.grid([[(x, y(x), 6.3), (x+(.5 if x < -54 else 0), y(x)-.36, T)] for x in X], 'esc_hull' if fine else 'esc_side', flip=True); g.add([(-33.2, 7.0, 6.3), (-33.2, y(-33.2), 6.3), (-33.2, y(-33.2)-.36, T), (-33.2, 7.0, T)], [(0, 1, 2, 3)], 'haze')
            P = [(x, float(F.deck(x))) for x in np.linspace(-54.5, -56.95, 9)]; g.add([(x, F.at(x, z)[0].y-.13, z) for x, z in P]+[(x, F.at(x, 4.3)[0].y-.13, 4.3) for x, z in P[::-1]], [tuple(range(18))], 'haze'); g.grid([[(x, F.at(x, z)[0].y-k, z) for k in (0, .13)] for x, z in P], 'haze')
    R = [(-33.2, q(-33.2)), *[(x, q(x)) for x in X[1:-1]], (-54.0, F.at(-54.5, 6.3)[0].y-.36)]; g.add([(x, y, T) for x, y in sym(R)], [tuple(range(2*len(R)))], 'nonskid')
    ya, yb, yc = [F.at(-54.6, z)[0].y-k for z, k in ((4.34, .1), (6.3, 0), (6.3, .36))]; f, W, H = on(g, (-54.83, ya, 4.34), (-54.83, -ya, 4.34), (-54.0, ya, T))
    with f:                                                                            # after bulkhead: roller doors, booth, floodlights
        m = W/2; v = 1.96*H/(T-4.34); g.add([(m-ya, 0, 0), (m+ya, 0, 0), (m+yb, 0, v), (m+yc, 0, H), (m-yc, 0, H), (m-yb, 0, v)], [tuple(range(6))], 'haze')
        for s in (-1, 1):
            a, b = sorted((m+s*2.35, m+s*7.95)); g.wall(a-.12, b+.12, .02, H-.45, [], 'haze'); g.loft([rrect(a-.10, b+.10, .0, H-.42, .12, 0), rrect(a-.06, b+.06, .02, H-.46, .1, -.06), rrect(a, b, .05, H-.52, .05, -.06), rrect(a, b, .05, H-.52, .05, -.015)], 'haze', False, False); n = 6
            g.add([(a, -.016, .05), (b, -.016, .05), (b, -.016, H-.55), (a, -.016, H-.55)], [(0, 1, 2, 3)], 'greydark')
            for k in range(n): z0, z1 = .05+k*(H-.6)/n, .05+(k+1)*(H-.6)/n; g.box(a+.01, b-.01, -.034, -.016, z0+.011, z1-.011, 'haze'); [g.cyl((x, -.03, z), (x, -.052, z), .035, n=6) for x in np.linspace(a+.5, b-.5, 5) for z in (z0+.14, z1-.14) if fine]
            for x in (a-.05, b+.05): g.box(x-.05, x+.05, -.10, 0, 0, H-.4, 'haze')
            g.uv[len(g.f)] = [(0, 0), ((b-a)/1.2, 0), ((b-a)/1.2, .5), (0, .5)]; g.add([(a, -.052, .06), (b, -.052, .06), (b, -.052, .62), (a, -.052, .62)], [(0, 1, 2, 3)], 'esc_hazard' if fine else 'hazard')
            for k in range(6): x = a+.35+k*(b-a-.7)/5; g.cyl((x, 0, H-.14), (x, -.50, H-.24), .035, n=6); g.cyl((x, -.40, H-.18), (x, -.66, H-.40), .08, .125, n=12, mat='haze2'); g.cyl((x, -.655, H-.396), (x, -.665, H-.405), .11, n=12, mat='glass')
        g.prism([(m-1.75, -2.55), (m+1.75, -2.55), (m+1.75, 0), (m-1.75, 0)], 0, 2.62, 'haze', top='nonskid', poly1=[(m-1.65, -2.35), (m+1.65, -2.35), (m+1.65, 0), (m-1.65, 0)])
        g.wall(m-1.30, m+.02, 2.9, 4.5, [(m-1.24, m-.62, 2.98, 4.44), (m-.56, m-.04, 2.98, 4.44)], 'haze', .07, 'greydark'); g.box(m-1.3, m+.02, .06, .07, 2.9, 4.5, 'bridgeglass')
        B = lambda y, z, k=0.: [(m+.08-k, y0, z) if y0 == 0 else (x, y0, z) for x, y0 in ((m+.08-k, 0), (m+.30-k, -y), (m+1.45+k, -y), (m+1.72+k, 0))]; g.loft([B(.22, 2.85), B(.72, 3.45)], 'haze', True, True, True); W1 = [(x, y) for x, y, _ in B(.72, 0)]; band(g, W1, 3.45, 4.36, (0, 1, 2), (.55, .55), .07, .03, .03); g.loft([B(.90, 4.34, .12), B(.98, 4.42, .16), B(.55, 4.74, .04)], 'white')
        if fine: g.box(m+.12, m+1.66, -.05, -.02, 3.46, 4.34, 'inside'); g.box(m+.6, m+1.2, -.5, -.3, 4.30, 4.33, 'lampwarm')
        for y in (-1.5, -.85, .68, 1.38):                                               # lineup stripes down the bulkhead, over the booth roof and down its face
            x = m+y; g.box(x-.07, x+.07, -.016, 0, 2.62 if y < -1 else 4.5 if y < 0 else 4.7, H, 'white'); g.add([(x-.09, -2.37, 2.64), (x+.09, -2.37, 2.64), (x+.09, -1.45, 2.64), (x-.09, -1.45, 2.64)], [(0, 1, 2, 3)], 'white'); g.add([(x-.09, -2.565, .02), (x+.09, -2.565, .02), (x+.09, -2.368, 2.63), (x-.09, -2.368, 2.63)], [(0, 1, 2, 3)], 'white')
        with g.at((m+1.70, -1.2, 0), rz=R90): door(g, 0, 0)
        for s in (-1, 1): g.tube([(m+s*8.3, -.1, .4), (m+s*8.3, -.1, H-.5)], .05, 8); g.cbox((m+s*2.05, -.14, 1.2), (.45, .28, .7), 'haze2')
    # roof: launcher, low house, sponson gear
    vls(g, -38.75, 0, 4, 2, T, .10); A = sym([(-47.9, 3.4), (-51.9, 3.4)]), sym([(-48.2, 3.0), (-51.3, 3.0)]); block(g, *A, T, 10.9); g.cyl((-49.6, -.6, 10.9), (-49.6, -.6, 11.05), .62, n=26, mat='steel'); g.rail([(*p, 10.9) for p in sym([(-48.3, 2.9), (-51.2, 2.9)])], .95, 1.2, close=True); radome(g, (-52.4, 4.9, T), .74, .35, True); radome(g, (-52.5, -3.6, T), .42, .3, True)
    for i in (0, 1, 2):
        f, W, H = face(g, *A, T, 10.9, i)
        with f: [(louvre(g, x-.5, x+.5, .25, .95) if i-1 or x > 3 else g.box(x-.55, x+.55, -.03, .05, .25, 1.0, 'dark')) for x in ((1.0, 2.6) if i != 1 else (1.3, 3.4, 5.2))]
    for s in (1, -1):
        with mir(g, s):
            lifeline(g, [(x, q(x)-.08, T) for x in (-33.4, -40, -47, -53.7)], 1.05, 2.0); g.rail([(-53.75, 8.2, T), (-53.75, 1.9, T)], 1.0, 1.5)
            for x in ((-43.6, -45.05, -46.5) if s < 0 else (-43.9, -45.6)): f, W, H = on(g, (x+.7, E(x), 6.3), (x-.8, E(x), 6.3), (x+.7, q(x), T)); f.__enter__(); raft(g, .75, 2.75, -.50); raft(g, .75, 2.05, -.50) if s > 0 else None; f.__exit__(None, None, None)
            for x, z in ((-37.1, 8.2), (-39.3, 8.2), (-41.4, 7.6)): f, W, H = on(g, (x+.7, E(x), 6.3), (x-.7, E(x), 6.3), (x+.7, q(x), T)); f.__enter__(); g.prism([(.1, -.62), (1.25, -.62), (1.25, 0), (.1, 0)], z-6.3, z-5.75, 'haze2'); f.__exit__(None, None, None)
            g.box(-47.6, -50.6, E(-49)-.2, E(-49)+.95, 7.7, 7.8, 'haze'); g.rail([(-47.6, E(-49), 7.8), (-47.6, E(-49)+.9, 7.8), (-50.6, E(-49)+.9, 7.8), (-50.6, E(-49), 7.8)], 1., 1.); g.add([(-47.8, E(-49), 6.6), (-50.4, E(-49), 6.6), (-50.4, E(-49)+.9, 7.7), (-47.8, E(-49)+.9, 7.7)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'haze'); g.cyl((-50.2, E(-49)+.55, 8.25), (-44.8, E(-46)+.55, 8.15), .085, .05, n=9, mat='white')
            g.cyl((-41.5, 8.2, T), (-41.5, 8.2, T+1.0), .10, .07, n=10); g.cyl((-41.9, 8.2, T+1.12), (-40.2, 8.35, T+1.18), .045, .025, n=8, mat='gun'); g.cbox((-41.8, 8.2, T+1.12), (.7, .16, .22), 'gun'); g.box(-41.55, -41.5, 7.85, 8.55, T+.85, T+1.55, 'greydark')
    with g.at((-35.4, -4.2, T)): [g.cyl((a, b, 0), (0, b*.4, 1.75), .06, n=8) for a in (-.6, .6) for b in (-.6, .6)]; g.cyl((0, -.35, 1.2), (0, .35, 1.2), .52, n=24, mat='black'); g.cyl((0, -.45, 1.75), (0, .45, 1.75), .07, n=10)
    for x, y, h in ((-34.8, 3.6, .5), (-36.4, 1.2, .35), (-37.2, -6.6, .45)): g.box(x-.35, x+.35, y-.3, y+.3, T, T+h, 'haze2'); g.cyl((x, y, T+h), (x, y, T+h+1.6), .02, n=6)
    # flight deck markings, nets, gear along the edge
    S = lambda *P, w=.24: stripe(g, F, P, w); S((-57.6, 6.4), (-75.6, 5.4)); S((-57.6, -6.4), (-75.6, -5.4)); S((-75.55, 5.45), (-75.55, -5.45)); S((-57.7, 6.4), (-57.7, -6.4)); S((-57.7, 0), (-75.5, 0)); S((-61.6, 6.3), (-61.6, -6.3)); S((-57.7, 6.3), (-66.0, 0), (-57.7, -6.3), w=.18); S((-75.5, 5.4), (-68.2, 0), (-75.5, -5.4), w=.18)
    S(*[(-68.4+3.1*math.cos(TAU*k/40), 3.1*math.sin(TAU*k/40)) for k in range(41)], w=.32); [S((-72.6, y), (-72.6, y+.55), w=.14) for y in np.arange(-5.2, 5, 1.05)]; g.cyl((-68.4, 0, dk(-68)+.09), (-68.4, 0, dk(-68)+.13), .85, n=30, mat='steel')
    for s in (1, -1):
        X = np.linspace(-57.6, -77.0, 9 if fine else 5); P = [(x, s*(E(x)+.02), dk(x)) for x in X]
        for a, b in zip(P, P[1:]):                                                     # deck-edge nets, raised as a fence
            a, b = Vector(a), Vector(b); a, b = a.lerp(b, .015), b.lerp(a, .015); fence(g, a, b, Vector((0, s*.34, 1.12)))
            if fine: [g.cbox(tuple(a.lerp(b, t)+Vector((0, -s*.12, .08))), (.16, .2, .16), 'haze2') for t in (.1, .9)]
        g.box(-58.2, -57.35, *sorted((s*7.7, s*8.3)), 4.35, 5.0, 'haze2'); g.box(-58.25, -57.3, *sorted((s*7.65, s*8.35)), 5.0, 5.05, 'haze2'); [chock(g, (x, s*E(x, .3), dk(x)), s*.05) for x in (-59.2, -70.4, -75.6)]
    Y = np.linspace(-E(-77.3), E(-77.3), 6 if fine else 3)
    for a, b in zip(Y, Y[1:]): fence(g, Vector((-77.5, a+.05, dk(-77.5))), Vector((-77.5, b-.05, dk(-77.5))), Vector((-.34, 0, 1.12)))

# ---------------------------------------------------------------- materials of the film version
# ---------------------------------------------------------------- cruiser
def gunhouse(g, p, rz=0.):
    """the older rounded 127 mm gun house; parts gun# and barrel# as in mk45"""
    with g.at(p, rz=rz):
        g.lathe([(1.50, 0), (1.50, .05), (1.32, .06), (1.32, .36), (1.42, .37), (1.42, .46)], 40, 'haze'); fine = not low(g); fine and [g.cyl((1.37*math.cos(a), 1.37*math.sin(a), .46), (1.37*math.cos(a), 1.37*math.sin(a), .51), .04, n=6, mat='steel') for a in [TAU*k/28 for k in range(28)]]
        with g.part('gun#', (0, 0, 0), (0, 0, 1)):
            S = ((.46, -1.40, 1.72, 1.02), (.58, -1.62, 1.90, 1.13), (1.0, -1.86, 1.90, 1.17), (1.6, -1.95, 1.80, 1.13), (2.2, -1.92, 1.62, 1.03), (2.65, -1.80, 1.42, .91), (2.92, -1.60, 1.18, .77), (3.06, -1.32, .92, .60), (3.13, -.90, .52, .36)); n = 48 if fine else 16; k = .62
            pw = lambda c: math.copysign(abs(c)**k, c); g.loft([[((a+b)/2+(b-a)/2*pw(math.cos(t)), w*pw(math.sin(t)), z) for t in [TAU*i/n for i in range(n)]] for z, a, b, w in S], 'haze')
            Z = np.linspace(.95, 3.06, 12); X = np.interp(Z, [q[0] for q in S], [q[2] for q in S]); O = [(x+.02, z) for x, z in zip(X, Z)]+[(.45, 3.15), (-.5, 3.15)]; g.grid([[(x, y, z) for y in (-.29, .29)] for x, z in O], 'dark'); g.box(.6, 1.9, -.27, .27, .62, 1.30, 'haze2')
            for y in (-.32, .32): g.tube([(x+.01, y, z) for x, z in O], .04, 6)
            for s in (1, -1):
                with mir(g, s), on(g, (1.0, 1.185, .9), (-1.0, 1.185, .9), (1.0, .95, 2.6))[0]:
                    if fine: g.loft([rrect(.75, 1.72, .0, 1.35, .10, .03), rrect(.76, 1.71, .01, 1.34, .10, -.03)], 'haze', False, True); [g.box(1.70, 1.82, -.05, .0, z, z+.09, 'greydark') for z in (.22, 1.0)]; g.cyl((.35, .02, .7), (.35, -.05, .7), .07, n=10, mat='dark')
            barrel(g, .50, .27)
def harpoon(g, p, rz=0.):
    """four missile canisters on their inclined frame, muzzles towards +x"""
    with g.at(p, rz=rz):
        d = Vector((math.cos(.61), 0, math.sin(.61))); u = Vector((-d.z, 0, d.x)); m = 10 if low(g) else 24
        for y in (-.42, .42):
            for h in (0, .74):
                a = Vector((-1.75, y, .62))+u*h; g.cyl(a, a+d*4.35, .30, n=m, mat='haze2'); [g.cyl(a+d*t, a+d*(t+w), .345, n=m, mat='haze') for t, w in ((-.06, .16), (1.1, .07), (2.2, .07), (3.3, .07), (4.22, .18))]
        for y in (-.85, .85): beam(g, (-1.7, y, .10), (-1.7, y, .75), .10, .16); beam(g, (1.1, y, .10), (1.1, y, 2.35), .10, .16); beam(g, (-1.75, y, .12), (1.25, y, .12), .10, .14); beam(g, (-1.5, y, .45), (1.35, y, 2.45), .08, .16); beam(g, (-1.4, y, .15), (1.05, y, 1.6), .06, .08)
        for x, z in ((-1.7, .3), (1.1, 2.2), (1.1, .9), (-.2, 1.25)): g.cyl((x, -.85, z), (x, .85, z), .05, n=8)
def flue(g, x, y, z0, z1, r, top):
    with g.at((x, y, 0)): n = 16 if low(g) else 44; g.lathe([(r, z0), (r, z1-.28)], n, 'greydark', False, False); g.lathe([(r, z1-.28), (r*1.02, z1-.27), (r*1.02, z1), (r*.94, z1), (r*.93, z1-1.3)], n, top, False, False); g.add(circle(r*.93, n, z1-1.3), [tuple(range(n))], 'dark')
def truss(g, legs, n, r, mat='haze'):
    """lattice between neighbouring legs, each (foot, top): struts at n levels, one diagonal per bay"""
    L = [(Vector(a), Vector(b)) for a, b in legs]
    for i, (a, b) in enumerate(zip(L, L[1:]+L[:1] if len(L) > 2 else L[1:])):
        for k in range(n):
            t, u = k/n, (k+1)/n; g.cyl(a[0].lerp(a[1], u), b[0].lerp(b[1], u), r*.85, n=8, mat=mat); [g.cyl(p[0].lerp(p[1], t), q[0].lerp(q[1], u), r*.8, n=8, mat=mat) for p, q in ((a, b), (b, a))[(k+i) % 2 if low(g) else 0:][:1 if low(g) else 2]]
def stairs(g, a, b, w=.7):
    a, b = Vector(a), Vector(b); d = b-a; q = Vector((-d.y, d.x, 0)).normalized()*w/2; n = round(abs(d.z)/.24)
    for s in (1, -1): beam(g, a+q*s, b+q*s, .05, .18); g.tube([a+q*s, a+q*s+Vector((0, 0, .95)), b+q*s+Vector((0, 0, .95)), b+q*s], .02, 5)
    for k in range(1, n):
        with g.at(a.lerp(b, k/n), rz=math.atan2(d.y, d.x)): g.box(-.10, .10, -w/2, w/2, -.015, .015, 'haze')
def grab(g, x0, x1, z, z1=None):
    """safety rail along the plating, in the frame of on()"""
    if low(g): return
    z1 = z if z1 is None else z1; n = max(1, round(abs(x1-x0)/1.25)); g.tube([(x0, -.11, z), (x1, -.11, z1)], .016, 5, 'haze'); [g.cyl((x0+(x1-x0)*k/n, 0, z+(z1-z)*k/n), (x0+(x1-x0)*k/n, -.12, z+(z1-z)*k/n), .018, n=5) for k in range(n+1)]
def mg(g, p, rz=0.):
    with g.at(p, rz=rz): g.cyl((0, 0, 0), (0, 0, 1.05), .05, .035, n=8, mat='haze'); g.cbox((-.05, 0, 1.13), (.62, .11, .15), 'black'); g.cyl((.24, 0, 1.15), (.62, 0, 1.17), .036, n=8, mat='black'); g.cyl((.6, 0, 1.17), (1.20, 0, 1.19), .02, n=6, mat='black'); g.cbox((-.42, 0, 1.12), (.12, .2, .1), 'black'); g.cbox((.05, .17, 1.08), (.24, .16, .2), 'greydark')
def jdavit(g, p, rz):
    with g.at(p, rz=rz): g.tube([(0, 0, 0), (0, 0, 1.2), (0, 0, 1.95)]+[(.55-.55*math.cos(a), 0, 2.05+.55*math.sin(a)) for a in np.linspace(.12, 2.9, 11)], .075, 10, 'haze2'); g.cyl((0, 0, 0), (0, 0, .75), .115, n=12); g.cbox((1.07, 0, 2.05), (.12, .10, .22), 'greydark'); g.tube([(1.07, 0, 1.95), (.8, .1, 1.1), (.13, 0, .9)], .014, 5, 'rope')
def jammer(g, p, s):
    """electronic-warfare box on its stand, canted faces fore and aft"""
    with g.at(p), mir(g, s): g.prism([(1.25, -.6), (1.25, .3), (.8, .75), (-.8, .75), (-1.25, .3), (-1.25, -.6)], .75, 2.05, 'haze2'); [g.loft([rrect(-.45, .45, z, z+.42, .06, .75), rrect(-.42, .42, z+.03, z+.39, .06, .84)][::-1], 'haze', True, False) for z in (.86, 1.48)]; [g.cyl((-.95, y, 2.2), (.95, y, 2.2), .16, n=14, mat='white') for y in (-.3, .25)]; [beam(g, (x, y, 0), (x, y, .75), .09, .09) for x in (-1.1, 1.1) for y in (-.5, .6)]; g.box(-1.26, -1.1, -.55, .25, .85, 1.95, 'greydark'); g.box(1.1, 1.26, -.55, .25, .85, 1.95, 'greydark')
def flares(g, p, rz=0.):
    with g.at(p, rz=rz): g.cbox((0, 0, .30), (.75, 1.05, .6), 'haze'); [g.cyl((x, y, .5), (x+.55, y, 1.25), .075, n=10, mat='greydark') for x in (-.2, .1) for y in (-.36, 0, .36)]
def rect(x0, x1, y0, y1): return [(x1, y1), (x0, y1), (x0, y0), (x1, y0)]
def house(g, P, z0, z1, rng, only=(0, 1, 2, 3), doors=1, dens=.55, top='nonskid'):
    """plain deckhouse, the walls named in only fitted out deck by deck"""
    g.prism(P, z0, z1, 'haze', top=top); n = max(1, round((z1-z0)/2.6))
    for i in only: [clutter(g, P[i], P[(i+1) % len(P)], z0+(z1-z0)*k/n, z0+(z1-z0)*(k+1)/n, rng, doors, dens*(.45 if low(g) else 1)) for k in range(n)]

def bulwark(g, F, fine):
    """bow bulwark: knuckled outward from the deck edge, swept down to the deck at its after end, capped, stiffened inside, with fairleads"""
    top = curve((60, 6.45), (64.9, 5.85), (71, 4.68), (77.3, 3.24), (83, 1.92), (85.3, 1.14), (86.1, .64), (86.42, 0), (90, -1)); m = 'esc_hull' if fine else 'esc_side'
    def P(x): z = float(F.deck(x)); f = Vector((x, F.at(x, z)[0].y, z)); k = math.sqrt(min(1, max(0, (x-62.5)/2.0)))*smooth(62.4, 63.4, x); xt = x+.94*smooth(77, 85.47, x); t = Vector((xt, max(0., float(top(xt))), 8.2+(xt-64.9)*.0754)); return f, f.lerp(t, k)
    X = [62.5, 62.6, 62.75, 62.95, 63.2, 63.5, 63.9, 64.5, 65.3, 66.5, 68.5, 71, 73.5, 76, 78.5, 80.5, 82.2, 83.5, 84.4, 84.9, 85.25, 85.42, 85.47]
    for s in (1, -1):
        with mir(g, s):
            R = [P(x) for x in X]; y = Vector((0, -.07, 0)); g.grid([[f, f.lerp(t, .5), t] for f, t in R], m, flip=True); g.grid([[t+y, f+y] for f, t in R], 'haze', flip=True); g.grid([[t+Vector((0, .03, -.01)), t+Vector((0, .03, .04)), t+Vector((0, -.15, .04)), t+Vector((0, -.15, -.01))] for f, t in R], 'haze', flip=True)
            for x in np.arange(64.6, 84.6, 1.12):
                f, t = P(x); a = Vector((0, -.46, .02)); g.add([f+a, f+a*.1, t+Vector((0, -.08, -.02)), t+Vector((0, -.20, -.02)), f+a*.55+Vector((0, .06, .45))], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], 'haze')
            L = [(f+(t-f)*.52+Vector((0, -.30, 0))) for f, t in [P(x) for x in np.arange(65, 84.4, 1.2)]]; g.tube(L, .035, 5, 'haze')
            for x, w, h, z in ((69.4, .42, .30, .42), (74.6, 1.42, .50, .40), (81.6, .48, .40, .40), (84.45, .95, .56, .44)):
                f, W, H = on(g, P(x+w)[0], P(x-w)[0], P(x+w)[1]); r = lambda d, y: rrect(W/2-w/2-d, W/2+w/2+d, z-h/2-d, z+h/2+d, (h/2+d)*.97, y)
                with f: g.loft([r(.055, .01), r(.05, -.035), r(.0, -.05), r(-.04, -.03), r(-.05, .02)], 'haze2', False, False); g.add(r(-.045, -.012), [tuple(range(20))], 'dark'); w > .8 and [g.cyl((W/2+q*w*.27, -.02, z-h*.42), (W/2+q*w*.27, -.02, z+h*.42), .07, n=10, mat='haze2') for q in (-1, 1)]

def cruiser(no='84', fine=True):
    """Ticonderoga type, measured from an overhead photograph, a side drawing and five more solved views. no = hull number; fine = film, else game"""
    g, F, rng, no = Geo() if fine else Low(), CG, random.Random(7), str(no); dk = lambda x: float(F.deck(x)); E = lambda x, q=0.: F.at(x, dk(x))[0].y-q; H = 'esc_hull' if fine else 'red'; top = 'esc_stack' if fine else 'black'
    skin(g, F, fine, .6); scuppers(g, F); fender_marks(g, F, (-21, -37), 5.2, 1.4, 6); bulwark(g, F, fine)
    for d, x0, x1 in ((1.9, -60, 76), (3.4, -58, 73), (4.7, -40, 60)):
        for s in (1, -1):
            for x in np.arange(x0, x1, 3.36) if fine else (): p, n = F.at(x, dk(x)-d, s); g.cyl(p-n*.02, p+n*.10, .05, .035, n=6, mat='haze'); g.cyl(p+n*.09-Vector((0, 0, .05)), p+n*.09+Vector((0, 0, .05)), .02, n=5, mat='dark')
    g.loft([[(x, w*math.cos(t), -7.85+h*math.sin(t)) for t in [TAU*k/18 for k in range(18)]] for x, w, h in ((75.4, .1, .1), (75.1, .95, .9), (73.6, 1.75, 1.7), (71, 2.3, 2.15), (67, 2.5, 2.3), (63, 2.3, 2.2), (59, 1.5, 1.7), (55.5, .4, 1.0))], H)
    for s in (1, -1): g.loft([[(x, s*(F.half(x, -5.3)-.05+a*.7), -5.3-a*.7+b) for a, b in ((-.3, -.05), (k, 0), (-.3, .05))] for x, k in ((22, 0), (15, .9), (-18, .9), (-27, 0))], H)
    gear(g, F, -75.6, 3.7, -5.0, 2.6, -46, (-82.0, -1.5, 3.2, 4.3))
    for s in (1, -1):
        hullnum(g, F, no, 74.6, 4.25, 2.5, s); hullnum(g, F, no, -82.6+(0 if s > 0 else .9), 2.2, .62, s, shade=False, seg=.6)
        if fine: [hullnum(g, F, t, x, z, .17, s, w=.09, seg=1., shade=False) for x in (73.6, -76.4, -83.6) for t, z in (('23', -.42), ('24', -.12), ('25', .18), ('26', .48), ('27', .78), ('28', 1.08))]
    stern_name(g, F, 'HALDEN RIDGE', 0, 2.0, .60); stern_name(g, F, 'CG '+no, 0, 1.2, .42)
    with g.at((float(F.stern(1.9)), -4.4, 1.9), ry=-R90): g.lathe([(.30, -.4), (.34, .10), (.44, .20), (.52, .14), (.54, 0)][::-1], 28, 'steel', False, False); g.add(circle(.31, 24, -.02), [tuple(range(24))], 'dark')
    # ---- forecastle: anchors, cables, capstans, mooring gear, gun, launcher
    def stem_ring(a): s, f = math.sin(a), math.cos(a); z = 5.62+.98*f; x = float(F.stem(z))-1.45*abs(s)**.8-.02; return F.at(x, z, -1 if s > 0 else 1)
    hawse(g, stem_ring, (82.95, 0, 5.52), (.93, 0, -.36), .62); stowed(g, (83.18, 0, 5.42), (.93, 0, -.36), (0, 1, 0), 1., m='haze'); d = Vector((-.10, -.90, -.36)).normalized(); c = Vector((78.75, -2.42, 5.92)); hawse(g, lambda a: F.at(78.85-1.05*math.sin(a), 6.15+1.0*math.cos(a), -1), c, d, .55); stowed(g, c+d*.20, d, (.62, 0, .78), 1.05, m='haze')
    [cable(g, F, P) for P in ([(67.6, .95), (70, .85), (75, .50), (79.6, .10)], [(67.6, -1.05), (69.5, -1.0), (73, -.75), (75.7, -.55)])]; [capstan(g, (67.0, y, dk(67)+.09)) for y in (1.05, -1.05)]
    for y, q in ((3.2, 1), (-2.9, -1)):                                                # spray shields of the winch stations
        with g.at((65.3, y, dk(65.3))): A = [.7+(TAU-1.4)*k/18+math.pi for k in range(19)]; g.grid([[(.72*math.cos(a), .72*math.sin(a), z) for a in A] for z in (0, 1.15)], 'haze'); g.tube([(.72*math.cos(a), .72*math.sin(a), 1.15) for a in A], .035, 6); g.cyl((0, 0, 0), (0, 0, .8), .16, .12, n=12, mat='haze2')
    for x, y, a, b, h, m in ((65.4, .1, 1.1, .95, .45, 'haze2'), (56.4, .4, .8, .8, .35, 'haze'), (64.6, 4.0, 1.1, .7, .75, 'haze2'), (64.3, -3.9, 1.0, .7, .75, 'haze2'), (62.0, -4.2, .8, .6, .6, 'white'), (70.6, -1.9, .7, .6, .25, 'haze')): g.box(x-a/2, x+a/2, y-b/2, y+b/2, dk(x), dk(x)+h, m)
    for x, y, r in ((66.6, 2.2, .16), (71.8, .1, .2), (69.4, -2.3, .16), (58.6, 3.9, .2), (49.8, -5.2, .22), (47.6, 5.3, .22)): g.cyl((x, y, dk(x)), (x, y, dk(x)+.45), r*.6, n=14); g.cyl((x, y, dk(x)+.45), (x, y, dk(x)+.6), r, r*.7, n=18, mat='haze2')
    for s in (1, -1):
        for x, q in ((37.5, .55), (53.4, .55), (70.8, .75), (78.0, .75), (-70.9, .6), (-79.6, .6), (-84.6, .8)): bitts(g, (x, s*E(x, q), dk(x)+.02), s*-math.atan2(E(x-1.5)-E(x+1.5), 3))
        for x in (35.2, 50.5, 58.8, -55.5, -69.4, -77.2, -85.3): chock(g, (x, s*E(x, .16), dk(x)), s*-math.atan2(E(x-1)-E(x+1), 2))
        lifeline(g, [(x, s*E(x, .10), dk(x)) for x in (62.3, 57, 52, 47, 42, 37, 32.7)], step=2.2); lifeline(g, [(x, s*E(x, .10), 3.6) for x in (-67.4, -72, -78, -85.9)], step=2.2)
        jdavit(g, (43.4, s*6.45, dk(43.4)), s*.9); mg(g, (84.0, s*.62, dk(84.0)), s*.7); mg(g, (62.0, s*4.85, dk(62.0)), s*1.2)
    lifeline(g, [(-85.95, y, 3.6) for y in (6.6, 2.2, -2.2, -6.6)], step=2.2)
    for P in ([(57.2, 3.2), (63.0, 3.2), (63.0, -2.8), (57.2, -2.8), (57.2, 3.2)], [(-82.7, 1.4), (-82.7, -4.5), (-76.7, -4.5), (-76.7, 1.4), (-82.7, 1.4)]): stripe(g, F, P, .32)
    [stripe(g, F, [(x, k*1.02-.34), (x, k*1.02+.34)], .26) for x in (60.3, -79.5) for k in range(-7, 8) if abs(k*1.02) < E(x)-.7]
    for x, q in ((52.6, 0), (-73.3, math.pi)):                                          # danger arcs of the guns
        A = [(x+8.4*math.cos(a), 6.9*math.sin(a)) for a in [k*.07-1.45+q for k in range(43)]]; A = [p for p in A if abs(p[1]) < E(p[0], .45)]; fine and stripe(g, F, A, .07, 'red')
    g.cyl((85.3, 0, dk(85.3)), (85.75, 0, 13.6), .05, .03, n=8, mat='white')
    for x, z in ((48.4, dk(48.4)), (-68.4, 5.8)): g.box(x-1.2, x+1.2, -.75, .75, z, z+.26, 'haze'); g.box(x-1.05, x+1.05, -.6, .6, z+.26, z+.29, 'esc_deck'); [g.box(x-1.35, x+1.35, y-.07, y+.07, z+.09, z+.14, 'line') for y in (-.95, .95)]; [g.box(x+q-.07, x+q+.07, -.95, .95, z+.09, z+.14, 'line') for q in (-1.35, 1.35)]
    gunhouse(g, (52.6, 0, dk(52.6)+.07)); gunhouse(g, (-73.3, 0, 3.68), math.pi)
    with g.at((44.6, 0, dk(41)+.03), sc=(1, .85, 1)): vls(g, 0, 0, 4, 2, 0, .30)
    # ---- quarterdeck, the break and the after launcher
    B = sym([(-62.2, 7.45), (-63.3, 7.3), (-65.4, 5.2), (-70.0, 2.4)]); g.prism(B, 3.55, 5.80, 'haze'); g.grid([[(x, w*t, 5.81+.09*(1-(w*t/7.5)**2)) for t in np.linspace(1, -1, 9)] for (x, w) in B[:4]], 'nonskid')
    for i in range(1, 6): clutter(g, B[i], B[i+1], 3.62, 5.75, rng, i in (2, 4), .9)
    for s in (1, -1):
        L = [(x, s*(F.at(x, dk(x))[0].y-.02), dk(x)+.01) for x in np.linspace(-67.7, -62.3, 14)]; g.tube(L, .07, 8, 'haze'); lifeline(g, [(*[B[3][0], s*B[3][1]], 5.85), (B[2][0], s*B[2][1], 5.85), (B[1][0], s*B[1][1], 5.85), (-62.3, s*7.35, 5.85), (-53.2, s*E(-53.2, .1), 5.8)], step=1.9)
    lifeline(g, [(-70, 2.4, 5.85), (-70, -2.4, 5.85)], step=1.6)
    with g.at((-58.1, 0, 5.83), sc=(1, .85, 1)): vls(g, 0, 0, 4, 2, 0, .30)
    g.cyl((-60.6, -5.3, 5.8), (-60.6, -5.3, 6.75), .48, n=26, mat='haze2'); g.cyl((-60.6, -5.3, 6.75), (-60.6, -5.3, 6.8), .54, n=26); g.rail([(-60.6+1.1*math.cos(a), -5.3+1.1*math.sin(a), 5.8) for a in [TAU*k/14 for k in range(14)]], 1.35, 9, close=True)
    harpoon(g, (-83.4, 4.4, 3.68), -R90); harpoon(g, (-80.5, 4.9, 3.68), R90); capstan(g, (-80.3, -5.4, 3.68)); g.cyl((-85.8, 0, 3.6), (-86.7, 0, 8.3), .06, .035, n=8, mat='haze2'); g.cyl((-85.75, 0, 3.6), (-85.95, 0, 4.6), .10, n=10)
    # ---- flight deck, one level up, with its folding nets
    fd = [(-29.6, 6.5), (-52.1, 6.5), (-53.7, 5.0), (-53.7, -4.3), (-51.6, -6.2), (-29.6, -6.2)]; g.prism(fd, 8.0, 8.2, 'haze', top='nonskid'); house(g, rect(-52.4, -29.6, -5.9, 6.1), 5.8, 8.0, rng, (0, 1, 2), 3, .7)
    c = .4
    for P, w in (([(-30.4, c+5.6), (-50.9, c+5.6), (-52.9, c+3.9), (-52.9, c-3.9), (-50.9, c-5.6), (-30.4, c-5.6)], .30), ([(-30.4, c), (-52.8, c)], .20), ([(-43.9+3.5*math.cos(a), c+3.5*math.sin(a)) for a in [TAU*k/48 for k in range(49)]], .32)): stripe(g, 8.2, P, w)
    [stripe(g, 8.2, [(-46.4, c+k*.95-.30), (-46.4, c+k*.95+.30)], .42) for k in range(-5, 6)]; g.add([(-43.9+.55*math.cos(a), c+.55*math.sin(a), 8.23) for a in [TAU*k/20 for k in range(20)]], [tuple(range(20))], 'line')
    g.box(-47.6, -45.0, c-1.75, c-.25, 8.2, 8.24, 'haze'); [g.box(-47.3, -45.3, y-.05, y+.05, 8.24, 8.27, 'yellow') for y in (c-1.5, c-.5)]; fine and [g.cyl((x, y, 8.2), (x, y, 8.215), .11, n=10, mat='haze2') for x in np.arange(-51.5, -31, 1.9) for y in np.arange(-5, 6, 1.75)]
    for s, y in ((1, 6.55), (-1, -6.25)): [fence(g, Vector((x-.06, y, 8.2)), Vector((x-2.55, y, 8.2)), Vector((0, s*.16, 1.22))) for x in np.arange(-30.6, -50.5, -2.68)]
    for a, b in zip(fd[1:4], fd[2:5]): a, b = Vector((*a, 8.2)), Vector((*b, 8.2)); n = max(1, round((b-a).length/2.4)); o = Vector((b.y-a.y, a.x-b.x, 0)).normalized()*-.16+Vector((0, 0, 1.22)); o = Vector((-abs(o.x), o.y, o.z)); [fence(g, a.lerp(b, (k+.03)/n), a.lerp(b, (k+.97)/n), o) for k in range(n)]
    # ---- after house: hangar, arrays aft and to port, helicopter control and uptakes to starboard
    AH = [(-15.25, 8.36), (-29.65, 8.22), (-29.65, -5.9), (-15.25, -5.9)]; g.prism(AH, 5.8, 13.75, 'haze', top='nonskid'); g.box(-29.75, -29.65, -4.9, 1.5, 8.2, 13.1, 'greydark'); [g.box(-29.83, -29.74, -4.8, 1.4, 8.3+k*.2, 8.44+k*.2, 'haze') for k in range(24)]; [g.box(-29.95, -29.65, *sorted((y, y+.18)), 8.2, 13.3, 'haze') for y in (-5.08, 1.5)]; g.box(-29.98, -29.65, -5.08, 1.68, 13.1, 13.35, 'haze')
    clutter(g, (-29.65, 8.0), (-29.65, 1.9), 8.2, 10.8, rng, 1, .7); clutter(g, (-29.65, -5.9), (-15.25, -5.9), 5.8, 8.2, rng, 3, .8); clutter(g, (-29.65, -5.9), (-15.25, -5.9), 8.25, 10.9, rng, 2, .8); clutter(g, (-29.65, -5.9), (-22, -5.9), 11.0, 13.5, rng, 0, .5); clutter(g, (-15.25, -5.9), (-15.25, 8.3), 5.8, 8.2, rng, 2, .8); clutter(g, (-15.25, 3.4), (-15.25, 8.3), 8.25, 13.5, rng, 1, .6)
    A0, A1 = [(-22.3, 8.29), (-29.65, 8.22), (-29.65, -.9), (-22.3, -.9)], [(-22.5, 6.4), (-27.6, 6.3), (-27.6, .6), (-22.5, .6)]; g.prism(A0, 13.75, 20.05, 'haze', top='nonskid', poly1=A1); g.box(-29.75, -15.2, 8.2, 8.42, 13.68, 13.78, 'haze')
    for i, u, w in ((0, .56, 2.9), (1, .5, 3.0)):
        f, W, h = face(g, A0, A1, 13.75, 20.05, i)
        with f: spy(g, W*u, w, 1.95, 2.0); [g.box(W*u+q-.03, W*u+q+.03, -.02, 0, .1, h-.1, 'haze2') for q in (-2.3, 2.3)]
    g.prism([(-15.25, 8.31), (-22.4, 8.29), (-22.4, -.9), (-15.25, -.9)], 13.75, 16.95, 'haze', top='nonskid', poly1=[(-15.4, 7.31), (-22.4, 7.31), (-22.4, -.9), (-15.4, -.9)]); S0, S1 = [(-19.5, 7.31), (-22.6, 7.31), (-22.6, .6), (-19.5, .6)], [(-19.6, 6.38), (-22.6, 6.38), (-22.6, .6), (-19.6, .6)]; g.prism(S0, 16.95, 20.05, 'haze', top='nonskid', poly1=S1); f, W, h = face(g, S0, S1, 16.95, 20.05, 3)
    with f: clutter(g, (0, 0), (W, 0), 0, 2.6, rng, 1, .9); g.ladder((W*.12, -.16, 0), (W*.12, -.16, h), .42, out=(0, -1, 0))
    g.rail([(-19.4, 7.2, 16.95), (-15.5, 7.2, 16.95), (-15.5, -.8, 16.95), (-22.2, -.8, 16.95)], 1.1, 1.5); [flares(g, (-17.6, y, 16.95), .5) for y in (5.9, 4.6)]; g.box(-17.0, -15.7, 1.35, 2.75, 16.95, 18.75, 'haze2'); g.box(-21.6, -20.2, -.6, .4, 16.95, 18.5, 'white'); g.cyl((-16.4, 3.5, 16.95), (-16.4, 3.5, 18.9), .13, .10, n=12); radome(g, (-16.4, 3.5, 18.7), .66, .35, True)
    f, W, h = on(g, (-15.25, -5.9, 5.8), (-15.25, 8.36, 5.8), (-15.25, -5.9, 8.))
    with f:
        for x0, x1, z0, z1, r in ((10.95, 12.35, 3.6, 6.8, .69), (12.75, 13.85, 2.45, 4.95, .25)): g.loft([rrect(x0-.10, x1+.10, z0-.10, z1+.10, r, .01), rrect(x0-.08, x1+.08, z0-.08, z1+.08, r, -.05), rrect(x0, x1, z0, z1, r, -.05), rrect(x0, x1, z0, z1, r, -.005)], 'haze', False, False); g.add(rrect(x0, x1, z0, z1, r, -.012), [tuple(range(20))], 'dark')
        g.loft([rrect(10.35, 10.95, 9.5, 10.9, .08, 0), rrect(10.4, 10.9, 9.75, 10.85, .08, -.42)], 'haze', False, True); [grab(g, 9.2, 14.1, z) for z in (7.7, 5.15)]; g.tube([(9.4, -.06, 10.9), (9.4, -.06, 8.0), (9.0, -.06, 7.6), (9.0, -.06, 2.5)], .05, 7)
    beam(g, (-15.25, 6.7, 12.95), (-8.7, 6.7, 12.95), .24, .36); beam(g, (-15.25, 6.7, 13.7), (-11.2, 6.7, 13.05), .12, .16); g.cbox((-9.9, 6.7, 12.55), (.9, .45, .42), 'greydark'); g.cyl((-9.9, 6.35, 12.5), (-9.9, 7.05, 12.5), .24, n=16, mat='haze'); [g.tube([(-9.9+q*.2, 6.7, 12.4), (-9.9+q*1.9, 6.7, 10.35)], .012, 4, 'wire', False) for q in (-1, 1)]
    with g.at((-21.0, 4.4, 20.0)): g.lathe([(1.30, 0), (1.02, 2.0)], 32, 'haze', False, True); [g.cyl((1.05*math.cos(a), 1.05*math.sin(a), 1.35), (1.95*math.cos(a), 1.95*math.sin(a), 2.18), .05, n=6) for a in [TAU*k/12 for k in range(12)]]; g.cyl((0, 0, 2.18), (0, 0, 2.30), 2.05, n=28); g.add(circle(2.05, 28, 2.31), [tuple(range(28))], 'nonskid'); g.rail([(2.0*math.cos(a), 2.0*math.sin(a), 2.31) for a in [TAU*k/14 for k in range(14)]], 1.1, 9, close=True); g.lathe([(.55, 2.3), (.66, 3.35)], 24, 'haze', False, True)
    spg62(g, (-21.0, 4.4, 22.31), 2.6, .5); spg62(g, (-25.4, 3.4, 20.05), math.pi, .55); g.rail([(*p, 20.05) for p in ((-19.7, 6.25), (-27.45, 6.2), (-27.45, .75), (-19.7, .75))], 1.1, 1.5, close=True)
    HC = rect(-29.6, -24.9, -5.9, -.9); g.prism(HC, 13.75, 14.7, 'haze'); band(g, HC, 14.7, 15.62, (1, 2), (.86, .86), .12, .08, .06); g.prism(rect(-29.85, -24.9, -6.1, -.9), 15.62, 16.15, 'haze', top='nonskid', poly1=rect(-29.6, -24.9, -5.9, -.9)); g.prism(rect(-31.3, -21.5, -7.2, -5.9), 13.62, 13.74, 'haze', top='nonskid'); g.prism(rect(-31.3, -29.6, -5.9, -2.6), 13.62, 13.74, 'haze', top='nonskid'); g.rail([(-29.7, -2.7, 13.74), (-31.2, -2.7, 13.74), (-31.2, -7.1, 13.74), (-21.6, -7.1, 13.74)], 1.1, 1.4); [beam(g, (x, -7.1, 13.62), (x, -5.92, 12.4), .09, .09) for x in (-29, -26, -23)]
    fine and room(g, 13.8, 2.0, -29.4, -25.1, -5.6, -1.2)
    house(g, rect(-27.7, -24.6, -5.5, -2.4), 16.15, 17.2, rng, (), 0); radome(g, (-26.1, -4.0, 17.2), 1.95); g.prism(rect(-31.2, -29.7, -6.3, -4.3), 13.74, 15.5, 'haze'); radome(g, (-30.45, -5.3, 15.5), 1.05)
    U0, U1 = [(-16.4, -2.1), (-24.9, -2.1), (-24.9, -6.0), (-17.2, -6.0), (-16.4, -5.2)], [(-16.7, -2.4), (-24.6, -2.4), (-24.6, -5.6), (-17.4, -5.6), (-16.7, -4.9)]; g.prism(U0, 13.75, 17.35, 'haze', top=top, poly1=U1); [flue(g, x, y, 17.3, z, r, top) for x, y, r, z in ((-22.7, -4.05, 1.27, 20.15), (-19.95, -4.0, 1.27, 20.15), (-17.75, -4.1, .58, 20.0))]
    f, W, h = face(g, U0, U1, 13.75, 17.35, 2)
    with f: [louvre(g, x, x+1.35, .7, 2.5) for x in (.4, 2.15, 3.9, 5.65)]; g.cyl((3.8, -.1, 2.7), (3.8, -.1, 9.5), .09, .05, n=8, mat='haze2')
    # starboard gallery with its boat, main-deck passage below
    G = [(-7.6, -5.0), (-29.6, -5.0), (-29.6, -7.95), (-10.2, -8.15), (-8.4, -7.6)]; g.prism(G, 8.1, 8.22, 'haze', top='nonskid'); g.rail([(-29.5, -7.9, 8.22), (-10.2, -8.08, 8.22), (-8.4, -7.5, 8.22), (-7.7, -5.1, 8.22)], 1.1, 1.8); [g.cyl((x, -7.95, 5.8), (x, -7.95, 8.1), .055, n=8) for x in np.arange(-28.6, -9, 3.2)]
    for x, y, h in ((-10.6, -6.55, .55), (-9.9, 6.7, 1.1)):
        with g.at((x, y, 8.22), rz=.04*math.copysign(1, y)): rhib(g, (0, 0, h)); [g.box(q-.08, q+.08, -.8, .8, h-.1, h, 'haze') for q in (-2.2, 1.3)]; [beam(g, (q, t, 0), (q, t, h), .12, .12) for q in (-2.2, 1.3) for t in (-.6, .6)]
    crane(g, (-15.0, -7.2, 8.22), .12); stairs(g, (-.6, 7.0, 11.32), (-3.3, 7.0, 8.22))
    g.prism([(8.4, 5.8), (8.4, 8.1), (-15.2, 8.2), (-15.2, 5.8)], 8.1, 8.22, 'haze', top='nonskid'); g.rail([(8.3, 8.02, 8.22), (-15.1, 8.12, 8.22)], 1.1, 1.8); [g.cyl((x, 8.05, 5.8), (x, 8.05, 8.1), .055, n=8) for x in np.arange(-13.6, 8, 3.2)]; lifeline(g, [(8.6, E(8.6, .1), 5.8), (0, E(0, .1), 5.8), (-15.2, E(-15.2, .1), 5.8)], step=2.0)
    # ---- waist: trunk under the main mast
    T = rect(-15.25, -.9, -3.3, 3.2); g.prism(T, 5.8, 13.6, 'haze'); [clutter(g, T[i], T[(i+1) % 4], z, z+2.5, rng, 2, .7) for i in (0, 2) for z in (5.8, 8.25, 11.0)]
    M = [(-.9, 5.9), (-1.6, 4.4), (-3.4, 3.6), (-15.25, 3.6), (-15.25, -5.9), (-14.5, -4.5), (-13.0, -3.8), (-4.9, -3.9), (-2.6, -4.7), (-1.3, -5.9), (-.9, -5.9)]; g.prism(M, 13.45, 13.75, 'haze', top='nonskid'); g.rail([(*p, 13.75) for p in M[5:10]], 1.1, 1.6); g.rail([(*p, 13.75) for p in M[1:4]], 1.1, 1.6)
    # ---- forward block: close-in weapons, rafts, uptakes, satellite antennas
    house(g, rect(-.9, 20.9, -5.9, 5.9), 5.8, 13.75, rng, (0, 1, 2), 2, .7); W2 = [(20.9, E(20.9)), (8.6, E(8.6)), (8.6, 5.85), (20.9, 5.85)]; g.prism(W2, 9.2, 13.75, 'haze', top='nonskid'); clutter(g, W2[1], W2[2], 11.3, 13.6, rng, 1, .4); clutter(g, (20.9, 5.9), (8.6, 5.9), 5.8, 8.6, rng, 2, .9); [g.cyl((x, E(x, .25), 5.8), (x, E(x, .25), 9.2), .06, n=8) for x in (9.0, 13.0, 17.0)]; lifeline(g, [(20.6, E(20.6, .1), 5.8), (14, E(14, .1), 5.8), (8.6, E(8.6, .1), 5.8)], step=2.0)
    f, W, h = on(g, (20.9, E(20.9), 9.2), (8.6, E(8.6), 9.2), (20.9, E(20.9), 10))
    with f:
        [grab(g, .2, W-.2, z) for z in (1.9, 4.42)]; [g.tube([(x, -.06, a), (x, -.06, b), (x+q, -.06, b-.25), (x+q, -.06, .05)], .045, 7) for x, q, a, b in ((.25, .35, 4.5, 3.2), (6.2, .5, 4.3, 3.9), (11.2, -.3, 4.3, 1.6))]; [g.box(x, x+w, -d, 0, z, z+q, 'haze2') for x, z, w, q, d in ((4.4, 2.6, .28, .4, .12), (8.6, 1.2, .5, .62, .14), (9.6, 3.1, .35, .3, .10))]
        [g.add([(x, -.008, z), (x+w, -.008, z), (x+w, -.008, z+q), (x, -.008, z+q)], [(0, 1, 2, 3)], 'esc_haze2') for x, z, w, q in ((1.2, .5, 2.1, 1.1), (7.3, 2.7, 1.3, 1.5))]
    for k in range(5):
        for z in (8.95, 8.30):
            with g.at((9.35+k*.78, 7.62, z), rz=R90): raft(g, 0, 0, 0)
    for s in (1, -1):
        with mir(g, s):
            g.prism(rect(-.9, 4.9, 5.85, 8.0), 13.5, 13.75, 'haze', top='nonskid'); g.rail([(4.9, 7.95, 13.75), (-.85, 7.95, 13.75), (-.85, 5.9, 13.75)], 1.1, 1.5); [beam(g, (x, 7.7, 13.5), (x, 5.92, 11.6), .12, .12) for x in (0, 2.0, 4.0)]
            g.prism(rect(.4, 3.7, 3.9, 7.1), 13.75, 14.75, 'haze', top='nonskid'); clutter(g, (3.7, 7.1), (.4, 7.1), 13.75, 14.7, rng, 0, .9)
            x1 = 8.6 if s > 0 else 20.7; g.prism(rect(-6.4 if s < 0 else -.9, x1, 5.85, 8.0), 11.2, 11.32, 'haze', top='nonskid'); g.rail([(x1, 7.93, 11.32), (-6.3 if s < 0 else -.8, 7.93, 11.32), (-6.3 if s < 0 else -.8, 5.9, 11.32)], 1.1, 1.8); [beam(g, (x, 7.8, 11.2), (x, 5.92, 9.8), .10, .10) for x in np.arange(-.4, x1, 2.6)]
            if s < 0:
                f, W, h = on(g, (8.5, 5.9, 5.8), (-.9, 5.9, 5.8), (8.5, 5.9, 8))
                with f: [raft(g, x, z) for x in (1.6, 3.1, 4.6, 6.1) for z in (3.35, 4.1)]
            jammer(g, (1.0, 7.25, 11.2), 1)
    ciws(g, (2.05, 5.45, 14.75), R90); ciws(g, (2.05, -5.45, 14.75), -R90)
    for x in (1.45, 2.95):
        for y in (-1.75, .1, 1.95): g.box(x-.36, x+.36, y-.86, y+.86, 13.95, 14.85, 'white'); g.box(x-.42, x+.42, y-.7, y-.6, 13.75, 14.9, 'haze'); g.box(x-.42, x+.42, y+.6, y+.7, 13.75, 14.9, 'haze')
    g.prism(rect(-.6, .4, -.6, .6), 13.75, 16.2, 'haze', poly1=rect(-.35, .15, -.3, .3)); radome(g, (-.1, 0, 16.2), .95, .3, True)
    U0, U1 = [(14.9, 5.35), (7.4, 5.35), (6.6, 4.6), (6.6, 1.85), (14.9, 1.85)], [(14.75, 5.1), (7.5, 5.1), (6.8, 4.5), (6.8, 2.15), (14.75, 2.15)]; g.prism(U0, 13.75, 19.7, 'haze', top=top, poly1=U1); [flue(g, x, y, 19.65, z, r, top) for x, y, r, z in ((7.95, 4.1, .58, 22.4), (10.2, 3.85, 1.27, 22.6), (12.95, 3.85, 1.27, 22.6))]
    f, W, h = face(g, U0, U1, 13.75, 19.7, 3)
    with f: [louvre(g, x, x+1.2, .5, 2.4) for x in (.35, 1.85, 3.35, 4.85, 6.35)]; g.box(.1, W-.1, -.5, 0, 2.7, 2.8, 'haze'); clutter(g, (.2, 0), (W-.2, 0), 2.9, 5.6, rng, 0, .5)
    f, W, h = face(g, U0, U1, 13.75, 19.7, 0)
    with f:
        for x in (1.35, 2.75, 4.15, 5.55): g.loft([rrect(x-.06, x+1.06, .64, 2.36, .12, .0), rrect(x-.05, x+1.05, .65, 2.35, .12, -.07), rrect(x, x+1.0, .70, 2.30, .10, -.07), rrect(x, x+1.0, .70, 2.30, .10, .0)], 'haze', False, False); g.add(rrect(x, x+1.0, .70, 2.30, .10, -.010), [tuple(range(20))], 'dark'); [g.box(x+q-.03, x+q+.03, -.05, -.01, .70, 2.30, 'greydark') for q in (.25, .5, .75)]
        grab(g, .2, W-.2, 3.6)
    f, W, h = face(g, U0, U1, 13.75, 19.7, 4)
    with f: louvre(g, W-1.6, W-.35, .4, 2.6)
    plat(g, rect(14.0, 18.0, 4.3, 8.1), 17.5, 1.05, 'nonskid'); [beam(g, (x, 7.9, 17.4), (x, 5.3, 15.2), .10, .12) for x in (14.3, 17.7)]; [beam(g, (x, 4.6, 17.4), (x, 4.6, 13.75), .14, .14) for x in (14.4, 17.8)]; g.box(14.9, 16.6, 6.5, 7.5, 17.5, 18.5, 'haze2'); [g.cyl((15.85+1.1*math.cos(a), 5.65+1.1*math.sin(a), 17.5), (15.85+1.25*math.cos(a), 5.65+1.25*math.sin(a), 19.3), .07, n=8) for a in (.8, 2.35, 3.9, 5.5)]; g.cyl((15.85, 5.65, 19.25), (15.85, 5.65, 19.4), 1.52, n=32, mat='haze2'); radome(g, (15.85, 5.65, 19.38), 1.84)
    for x, z1 in ((9.9, 30.2), (12.4, 30.4)): g.cyl((x, 5.75, 17.9), (x, 5.75, 19.9), .11, n=12, mat='haze2'); g.cyl((x, 5.75, 19.55), (x, 5.75, 19.8), .16, n=12, mat='red'); whip(g, (x, 5.75, 19.8), (.01, .02, 1), z1-19.8, .075, 'greydark')
    for x in (9.9, 12.4): g.box(x-.18, x+.18, 5.0, 5.9, 17.85, 18.0, 'haze')
    for x, y, a, b, h, m in ((18.2, -3.1, 1.6, 1.3, 1.5, 'white'), (18.2, -4.6, 1.6, 1.3, 1.5, 'white'), (12.0, -2.3, .9, 1.7, .7, 'haze2'), (10.3, -2.3, .9, 1.7, .7, 'haze2'), (7.6, -4.9, 1.2, .6, 1.1, 'haze'), (14.6, -5.2, 1.3, .6, .9, 'haze')): g.box(x-a/2, x+a/2, y-b/2, y+b/2, 13.75, 13.75+h, m)
    g.rail([(4.9, -5.8, 13.75), (20.7, -5.8, 13.75)], 1.1, 1.8); g.rail([(20.7, 7.8, 13.75), (17.2, 7.9, 13.75)], 1.1, 1.8)
    bridge(g, F, rng, fine, E); cg_masts(g); return dress(g)

def bridge(g, F, rng, fine, E):
    """forward house over the full beam, knuckled and sloping in to the bridge deck, arrays ahead and to starboard, wheelhouse, illuminators"""
    a, b = E(32.4), E(20.9); Z = 17.42; top = [(31.1, 6.3), (20.9, 6.1)]
    for s in (1, -1):
        with mir(g, s): g.add([(32.4, a, 5.7), (20.9, b, 5.7), (20.9, b, 11.2), (32.4, a, 12.5), (20.9, 6.1, Z), (31.1, 6.3, Z)], [(0, 1, 2, 3), (3, 2, 4, 5)], 'haze')
    g.add([(32.4, -a, 5.7), (32.4, a, 5.7), (32.4, a, 12.5), (32.4, -a, 12.5), (31.1, 6.3, Z), (31.1, -6.3, Z)], [(0, 1, 2, 3), (3, 2, 4, 5)], 'haze'); g.add([(20.9, b, 5.7), (20.9, -b, 5.7), (20.9, -b, 11.2), (20.9, -6.1, Z), (20.9, 6.1, Z), (20.9, b, 11.2)], [tuple(range(6))], 'haze'); g.add([(*p, Z) for p in sym(top)], [(0, 1, 2, 3)], 'nonskid')
    f, W, h = on(g, (32.4, -a, 12.5), (32.4, a, 12.5), (31.1, -6.3, Z))
    with f: spy(g, W/2-2.05, 2.42, 1.92, 2.0); [g.cyl((W/2+x, 0, 3.75), (W/2+x, -.06, 3.75), .19, n=18, mat='dark') for x in (1.7, 2.9)]; [g.box(W/2+x-.03, W/2+x+.03, -.02, 0, .05, h-.05, 'haze2') for x in (-4.5, .35)]
    f, W, h = on(g, (20.9, -b, 11.2), (32.4, -a, 12.5), (20.9, -6.1, Z))
    with f: spy(g, W/2, 2.95, 1.92, 2.0); g.box(.2, W-.2, -.02, 0, .55, .60, 'haze2')
    f, W, h = on(g, (32.4, -a, 5.75), (32.4, a, 5.75), (32.4, -a, 12.5))
    with f:
        g.box(.05, W-.05, -.015, 0, 5.3, 5.36, 'haze2')
        for x in (W/2-5.1, W/2-.45, W/2+4.6): g.cyl((x, 0, 4.7), (x, -.30, 4.66), .035, n=6); g.cyl((x, -.26, 4.68), (x, -.50, 4.56), .12, .20, n=16, mat='greydark'); g.cyl((x, -.49, 4.565), (x, -.505, 4.557), .17, n=16, mat='glass')
        for x in (W/2-7.0, W/2+5.4): g.loft([rrect(x-.12, x+1.62, .10, 2.52, .16, 0), rrect(x-.10, x+1.6, .12, 2.5, .16, -.07), rrect(x, x+1.5, .22, 2.4, .14, -.07), rrect(x, x+1.5, .22, 2.4, .14, -.01)], 'haze', False, False); g.add(rrect(x, x+1.5, .22, 2.4, .14, -.02), [tuple(range(20))], 'greydark'); [g.cbox((x+q, -.05, z), (.10, .06, .16), 'haze2') for q in (.12, 1.38) for z in (.6, 1.3, 2.0)]
        [grab(g, a, b, z) for a, b, z in ((.3, 2.6, 5.85), (W-2.4, W-.2, 5.7), (.3, 2.0, 1.95+2.6), (W-3.0, W-.2, 6.45))]; door(g, W/2-3.3, 0); g.box(W/2-1.9, W/2-.4, -.6, 0, 0, 1.0, 'haze2'); g.box(W/2+1.0, W/2+2.6, -.55, 0, 0, 1.2, 'haze'); g.cbox((W/2+3.6, -.15, 1.2), (.7, .3, .8), 'red'); g.cyl((W/2+3.0, -.09, 0), (W/2+3.0, -.09, 5.2), .05, n=8); g.cyl((W/2-.2, -.02, 2.1), (W/2-.2, -.25, 2.1), .05, n=8); g.cyl((W/2-.2, -.28, 1.78), (W/2-.2, -.28, 2.05), .20, .06, n=16, mat='brass')
    for s in (1, -1):                                                                  # rungs and scuttles on the side plating
        f, W, h = on(g, *(((32.4, a, 5.8), (20.9, b, 5.8), (32.4, a, 12.5)) if s > 0 else ((20.9, -b, 5.8), (32.4, -a, 5.8), (20.9, -b, 11.2)))); q = (lambda x: 32.4-x) if s > 0 else (lambda x: x-20.9)
        with f: [g.loft([rrect(q(x)-.24, q(x)+.24, z-.18, z+.18, .06, .0, 2), rrect(q(x)-.24, q(x)+.24, z-.18, z+.18, .06, -.05, 2)], 'haze2', False, False) for x, z in ((23.6, 3.9), (25.0, 3.9), (24.0, 3.2))]; [g.box(q(x)-.2, q(x)+.2, -.012, .0, z-.14, z+.14, 'dark') for x, z in ((23.6, 3.9), (25.0, 3.9), (24.0, 3.2))]; g.box(.1, W-.1, -.015, 0, 2.55, 2.60, 'haze2')
        f, W, h = on(g, *(((32.4, a, 12.5), (20.9, b, 11.2), (31.1, 6.3, Z)) if s > 0 else ((20.9, -b, 11.2), (32.4, -a, 12.5), (20.9, -6.1, Z))))
        with f:
            grab(g, .6, W-.6, .25); grab(g, 1.2 if s > 0 else .3, W-.5 if s > 0 else W-1.5, 4.0)
            if s > 0:
                for x, z in ((5.9, 1.2), (7.3, .75), (7.0, 2.0), (6.3, 1.7)): g.loft([rrect(x-.17, x+.17, z-.25, z+.25, .16, .0), rrect(x-.17, x+.17, z-.25, z+.25, .16, -.05), rrect(x-.12, x+.12, z-.20, z+.20, .11, -.05), rrect(x-.12, x+.12, z-.20, z+.20, .11, -.01)], 'haze', False, False); g.add(rrect(x-.12, x+.12, z-.20, z+.20, .11, -.02), [tuple(range(20))], 'dark')
                g.prism([(2.6, 0), (4.4, 0), (4.4, -.9)], 2.95, 3.02, 'haze2'); g.rail([(4.3, -.05, 3.02), (4.3, -.8, 3.02)], 1., 2.); g.prism([(7.6, 0), (9.0, 0), (9.0, -.7)], 4.35, 4.42, 'haze2'); [g.tube([(8.55+q, -.02, 4.4), (8.55+q, -.35, 5.0), (8.55+q, -.35, 5.9)], .02, 5) for q in (0, .4)]
    # wheelhouse
    P = rect(23.4, 28.85, -4.66, 4.66); g.prism(P, Z, 18.36, 'haze'); band(g, P, 18.36, 19.2, (0, 2, 3), (.92, .92), .115, .07, .07); R0, R1 = rect(23.2, 29.25, -5.0, 5.0), rect(23.2, 28.75, -4.6, 4.6); g.prism(R0, 19.2, 19.62, 'haze', top='nonskid', poly1=R1); house(g, rect(20.9, 23.4, -4.5, 4.5), Z, 19.6, rng, (0, 1, 2), 1, .7)
    if fine:
        room(g, Z+.03, 1.75, 23.6, 28.7, -4.5, 4.5); g.prism(rect(23.5, 28.75, -4.55, 4.55), 19.16, 19.2, 'inside')
        with g.at((28.6, 4.3, Z+.05), rz=-R90): desk(g, 8.6, 1)
        with g.at((0, 0, Z+.05)): chair(g, 26.6, 2.9, .2); chair(g, 26.6, -2.9, -.2); g.box(25.0, 25.6, -.7, .7, 0, 1.0, 'panelblack')
    for s in (1, -1):
        with mir(g, s):
            y = lambda x: 6.1+(x-20.9)*.0196-.04; Q = [(28.3, 4.7), (28.3, y(28.3)), (22.6, y(22.6))]                                                                   # bridge wing
            for p, q in zip(Q, Q[1:]): p, q = Vector((*p, Z)), Vector((*q, Z)); n = Vector((p.y-q.y, q.x-p.x, 0)).normalized()*.06; u = Vector((0, 0, 1.08)); g.loft([[p, p-n, p-n+u, p+u], [q, q-n, q-n+u, q+u]], 'haze'); g.loft([[r+u-n*2.2, r+u+n*.6, r+u+n*.6+Vector((0, 0, .05)), r+u-n*2.2+Vector((0, 0, .05))] for r in (p, q)], 'haze')
            g.rail([(22.5, 6.05, Z), (21.0, 6.0, Z), (21.0, 4.6, Z)], 1.1, 1.2); g.cyl((26.9, 5.6, Z), (26.9, 5.6, Z+1.25), .11, n=14); g.cyl((26.9, 5.6, Z+1.25), (26.9, 5.6, Z+1.5), .19, n=16, mat='haze2'); g.cyl((24.6, 5.7, Z), (24.6, 5.7, Z+1.5), .05, n=8)
            with g.at((24.6, 5.7, Z+1.74), rz=.4): g.cyl((-.20, 0, 0), (.22, 0, 0), .20, n=20, mat='haze'); g.cyl((.22, 0, 0), (.24, 0, 0), .175, n=20, mat='glass')
            g.cyl((31.0, 5.6, Z), (31.0, 5.6, Z+.45), .05, n=8); g.ball((31.0, 5.6, Z+.55), .12, 12, 'haze2'); g.tube([(30.9, 6.1, Z), (30.9, 6.7, Z+.1), (30.9, 7.0, Z-.4)], .035, 6)
            O = [(22.75+2.15*math.cos(t), 3.35+2.15*math.sin(t)) for t in [TAU*(k+.5)/8 for k in range(8)]]; plat(g, O, 20.6, 1.05, 'nonskid', .12); [g.cyl((22.75+1.0*math.cos(t), 3.35+1.0*math.sin(t), 19.55), (22.75+1.7*math.cos(t), 3.35+1.7*math.sin(t), 20.5), .07, n=8) for t in [TAU*k/8 for k in range(8)]]
            with g.at((22.75, 3.35, 19.6)): g.cyl((0, 0, 0), (0, 0, .95), .75, n=24); g.lathe([(.52, 1.0), (.68, 2.25)], 26, 'haze', False, True)
            spg62(g, (22.75, 3.35, 20.65), .35, .45); g.cbox((27.4, 2.6, 19.75), (.5, .5, .3), 'haze'); whip(g, (24.0, 4.4, 19.6), (-.05, .1, 1), 3.6, .03)
    g.cyl((27.6, 0, 19.6), (27.6, 0, 20.2), .10, n=12); g.cbox((27.6, 0, 20.35), (.4, .4, .32), 'white')
    with g.part('radar#', (27.6, 0, 20.55), (0, 0, 1)): g.cbox((27.6, 0, 20.62), (.16, 1.9, .16), 'white'); g.cyl((27.6, 0, 20.48), (27.6, 0, 20.56), .1, n=10, mat='white')
    for x, y in ((25.6, 1.4), (25.2, -1.6), (26.5, -3.0)): g.cbox((x, y, 19.78), (.7, .5, .35), 'haze2')
    A = [TAU*k/3+.5 for k in range(3)]; ft = [Vector((22.3+1.25*math.cos(a), 1.15*math.sin(a), 19.6)) for a in A]; hd = [Vector((22.3+.72*math.cos(a), .72*math.sin(a), 23.0)) for a in A]; [g.cyl(p, q, .085, n=10) for p, q in zip(ft, hd)]; truss(g, list(zip(ft, hd)), 3, .045); g.cyl((22.3, 0, 23.0), (22.3, 0, 23.3), .98, .95, n=28, mat='haze2'); radome(g, (22.3, 0, 23.3), 1.07)
    d = Vector((.62, .28, .73)).normalized(); c = Vector((22.6, 1.72, 20.95)); g.cyl(c-d*.28, c+d*.28, .47, .52, n=28, mat='haze2'); g.cyl(c+d*.24, c+d*.285, .46, n=28, mat='haze'); g.cyl((22.4, 1.65, 19.6), c, .09, n=10)

def cg_masts(g):
    """main mast: thick pole ahead, two raking legs, lattice between; fore mast: braced pole with a ball radome; radar#, flag#; the upper works stained by the uptakes"""
    i0 = len(g.f); z0, z1 = 13.75, 31.0; L = [((-4.0, 0, z0), (-4.6, 0, z1)), ((-9.3, 3.4, z0), (-7.0, 1.1, z1)), ((-9.3, -3.4, z0), (-7.0, -1.1, z1))]; g.cyl(*L[0], .36, n=20); [g.cyl(a, b, .21, .18, n=14) for a, b in L[1:]]; truss(g, L, 6, .095)
    g.ladder((-3.55, 0, z0), (-4.15, 0, z1), .42, out=(1, 0, 0)); [g.tube([(-3.9+k*.09, .36+k*.05, z0), (-4.45+k*.09, .36+k*.05, z1)], .03, 5, 'black') for k in range(3)]
    plat(g, sym([(-3.0, .9), (-12.3, 1.35)]), 25.4, 1.05, t=.16); [g.cyl((-12.0, s*1.1, 25.3), (-7.6, s*1.9, 21.4), .10, n=10) for s in (1, -1)]; g.cyl((-9.9, 0, 25.4), (-9.9, 0, 26.0), .55, .45, n=20)
    with g.part('radar#', (-9.9, 0, 26.4), (0, 0, 1)), g.at((-9.9, 0, 26.9)): h = build_sps49(); merge(g, h)
    plat(g, sym([(-2.5, .8), (-3.6, 1.35), (-7.9, 1.35)]), 31.1, 1.05, t=.16); yard(g, -5.6, 31.15, 7.35, 1.25, -6.1, .85, (.62, 2.7))
    for s in (1, -1):
        for y, h, r in ((2.4, 1.3, .03), (3.5, 1.0, .02), (4.3, 1.6, .035), (5.9, 3.6, .055), (6.8, .5, .06)): g.cyl((-5.9, s*y, 31.2), (-5.9, s*y, 31.2+h), r, r*.7, n=6, mat='white' if h > 3 else 'haze2')
        g.cbox((-5.7, s*3.0, 31.5), (.35, .35, .5), 'haze'); radome(g, (-5.9, s*5.1, 31.25), .24); g.cyl((-6.1, s*7.2, 31.2), (-6.1, s*7.2, 31.55), .08, n=8, mat='red' if s > 0 else 'green'); g.cbox((-4.4, s*.75, 32.6), (.5, .4, .9), 'haze2'); g.cbox((-5.3, s*.6, 29.6), (.45, .5, .7), 'haze2')
    g.cyl((-4.6, 0, z1), (-4.62, 0, 34.2), .34, .26, n=18); [g.cyl((-4.45+.3*math.cos(a), .3*math.sin(a), 32.7), (-4.0+1.6*math.cos(a), 1.6*math.sin(a), 33.62), .06, n=8) for a in [TAU*k/8 for k in range(8)]]; g.cyl((-4.0, 0, 33.60), (-4.0, 0, 33.86), 1.86, n=40, mat='haze2'); g.cyl((-4.0, 0, 33.75), (-4.0, 0, 34.2), 1.82, n=40, cap=False); g.add([(-4.0+x, y, 33.95) for x, y, _ in circle(1.81, 36)], [tuple(range(36))], 'grate')
    if not low(g): [g.box(-4.0+1.82*math.cos(a)-.02, -4.0+1.82*math.cos(a)+.02, 1.82*math.sin(a)-.02, 1.82*math.sin(a)+.02, 33.76, 34.2, 'haze2') for a in [TAU*k/56 for k in range(56)]]
    g.cyl((-3.2, -.35, 33.95), (-3.2, -.35, 34.7), .72, .78, n=28, mat='haze2'); g.ball((-3.2, -.35, 34.7), .78, 28, 'white', 0.)
    a, b = Vector((-4.95, .1, 34.0)), Vector((-5.05, .1, 40.9)); at = lambda t: a.lerp(b, t); g.cyl(a, at(.5), .19, .16, n=14); g.cyl(at(.5), b, .13, .09, n=12); g.cyl(at(.80), at(.82), .58, n=24, mat='haze2'); g.cyl(at(.855), at(.945), .48, .42, n=28, mat='white'); g.cyl(at(.94), b, .22, n=14, mat='dark'); g.cyl(b, b+Vector((0, 0, .13)), .60, n=28, mat='haze2'); g.cyl(b, b+Vector((0, 0, 1.3)), .018, n=5, mat='steel')
    for q in (.10, .27, .42, .57, .72): p = at(q); [g.cyl(p, p+Vector(d), .025, n=6) for d in ((0, .6, 0), (0, -.6, 0), (.6, 0, 0), (-.6, 0, 0))]; [g.cyl(p+Vector((.58*math.cos(k*R90), .58*math.sin(k*R90), -.28)), p+Vector((.58*math.cos(k*R90), .58*math.sin(k*R90), .28)), .04, n=6, mat='haze2') for k in range(4)]
    # fore mast
    g.cyl((16.9, 0, 13.75), (16.75, 0, 29.0), .30, .24, n=18); g.cyl((16.75, 0, 29.0), (16.7, 0, 34.4), .20, .12, n=14); T = [((20.9, 1.5, 19.6), (19.1, .7, 24.2)), ((20.9, -1.5, 19.6), (19.1, -.7, 24.2)), ((14.6, -1.5, 13.75), (15.9, -.6, 24.1)), ((14.6, 1.5, 13.75), (15.9, .6, 24.1))]; [g.cyl(p, q, .15, .12, n=12) for p, q in T]; truss(g, T[2:], 5, .06); truss(g, T[:2], 2, .06)
    house(g, rect(14.9, 20.9, -1.3, 2.6), 13.75, 16.4, random.Random(3), (0, 1, 2), 1, .7); plat(g, [(18.4, .95), (15.6, .95), (15.6, -.95), (18.4, -.95)], 24.2, 1.0, t=.14); g.cyl((19.3, 0, 23.6), (19.3, 0, 24.35), .55, .95, n=28); g.cyl((19.3, 0, 24.35), (19.3, 0, 24.5), 1.02, n=32, mat='white'); g.ball((19.3, 0, 25.72), 1.45, 36, 'white', -.84); [g.cyl((16.9, 0, z), (18.9, 0, z+.1), .09, n=10) for z in (23.5, 24.1)]
    plat(g, sym([(20.8, .7), (19.6, 1.1), (15.4, 1.1)]), 28.45, 1.0, t=.12); [g.cyl((20.4, s*.6, 28.4), (17.1, s*.2, 26.6), .06, n=8) for s in (1, -1)]; yard(g, 16.5, 28.9, 6.4, .25, 16.2, .8, (.60, 2.3)); g.cyl((20.0, 0, 28.45), (20.0, 0, 29.1), .14, n=12); g.cbox((20.0, 0, 29.25), (.5, .45, .35), 'haze')
    with g.part('radar#', (20.0, 0, 29.45), (0, 0, 1)): g.cbox((20.0, 0, 29.65), (.3, 2.6, .22), 'haze2'); g.cyl((20.0, 0, 29.4), (20.0, 0, 29.55), .12, n=12)
    for s in (1, -1):
        for y, h in ((1.6, 1.0), (2.6, 1.4), (3.6, .8), (4.6, 1.5), (5.8, 2.4)): g.cyl((16.4, s*y, 28.95), (16.4, s*y, 28.95+h), .03, .02, n=6, mat='haze2')
        g.cyl((16.2, s*6.2, 28.95), (16.2, s*6.2, 29.35), .09, n=10, mat='white')
    for z, r in ((30.6, .55), (31.7, .5), (32.8, .45)): [g.cyl((16.72, 0, z), (16.72+r*c, r*q, z), .022, n=6) for c, q in ((1, 0), (-1, 0), (0, 1), (0, -1))]; [g.cyl((16.72+r*c, r*q, z-.3), (16.72+r*c, r*q, z+.3), .035, n=6, mat='haze2') for c, q in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    g.cyl((16.7, 0, 34.4), (16.7, 0, 34.55), .45, n=20, mat='white'); g.cyl((16.7, 0, 34.5), (16.7, 0, 35.3), .016, n=5, mat='steel'); g.cyl((16.6, 0, 26.9), (13.7, 0, 28.0), .05, .035, n=8); flagpart(g, (13.8, 0, 26.35), 2.7, 1.42)
    g.m[i0:] = ['esc_soot' if m == 'haze' and min(g.v[i][2] for i in f) > 25.6 else m for m, f in zip(g.m[i0:], g.f[i0:])]
    if low(g): return
    for s in (1, -1):
        for y0, x1, y1, z in ((5.9, 21.4, 5.6, 28.9), (5.2, 21.2, 5.3, 28.9), (4.4, 21.0, 5.0, 28.9)): g.tube([Vector((16.4, s*y0, z)).lerp(Vector((x1, s*y1, 17.45)), t)-Vector((.2*math.sin(math.pi*t), 0, .1*math.sin(math.pi*t))) for t in (0, .25, .5, .75, 1)], .0085, 4, 'wire', False)
        for x0, y0, a, b in ((-5.9, 6.6, (7.0, s*3.4, 19.8), .5), (-5.9, 5.6, (7.0, s*2.6, 19.8), .4), (-9.0, 1.2, (-23, s*1.5, 20.1), .6)): g.tube([Vector((x0, s*y0, 31.1 if x0 > -8 else 25.4)).lerp(Vector(a), t)-Vector((0, 0, b*math.sin(math.pi*t))) for t in np.linspace(0, 1, 9)], .009, 4, 'wire', False)

# ---------------------------------------------------------------- replenishment ship
def station(g, x, s, hose, dome=0):
    """transfer station: fuel = slanting outrigger over the side with its bundle of hoses, dry stores = twin post with sliding block"""
    with g.at((x, 0, 0)), mir(g, s):
        if hose:
            beam(g, (0, 9.6, 9.6), (0, 9.6, 23.2), 1.3, 1.0); beam(g, (0, 8.2, 21.4), (0, 17.0, 27.6), 1.15, 1.7, .8, .9); beam(g, (0, 9.8, 17.5), (0, 13.2, 24.2), .5, .5); L = [(-.55, 9.0, 22.9), (-.55, 16.9, 28.1)]; g.rail(L, 1.0, 1.6); g.rail([(.55, y, z) for _, y, z in L], 1.0, 1.6); g.box(-.7, .7, 16.2, 17.3, 27.9, 28.1, 'haze'); g.cyl((0, 16.6, 28.1), (0, 16.6, 28.9), .32, .26, n=12, mat='white')
            for k in range(3 if low(g) else 7): t = (k-1)*.8 if low(g) else (k-3)*.30; j = .35*math.sin(k*2.1); Geo.tube(g, [(t*.5, 15.9, 27.0), (t, 16.2+j*.3, 24.5), (t, 16.0+j, 18.5), (t, 15.6+j, 13.2), (t, 15.0, 10.7), (t, 14.3, 10.9), (t, 13.9-j*.3, 13.5), (t*.8, 13.2, 18.0), (t*.6, 12.0, 21.5)], .13 if low(g) else .105, 4 if low(g) else 7, 'black')
            for z in (13.4, 17.4): g.box(-1.5, 1.5, 10.0, 12.6, z, z+.12, 'haze'); g.rail([(-1.45, 12.5, z+.12), (1.45, 12.5, z+.12)], 1.0, 1.4)
        else:
            for q in (-.95, .95): beam(g, (q, 12.6, 9.5), (q, 12.6, 23.4), .62, .95)
            g.box(-.60, .60, 12.45, 12.75, 9.8, 23.0, 'esc_stack'); g.cbox((0, 12.55, 17.2 if s > 0 else 14.6), (1.1, .9, 1.7), 'greydark'); g.box(-1.6, 3.0, 11.9, 13.4, 23.2, 24.1, 'haze'); g.rail([(-1.6, 11.9, 24.1), (3., 11.9, 24.1), (3., 13.4, 24.1), (-1.6, 13.4, 24.1)], 1.0, 1.6, close=True); g.cbox((0, 13.42, 23.7), (.8, .06, .7), 'white'); g.cyl((2.4, 13.2, 23.4), (2.4, 14.4, 23.0), .28, n=12, mat='haze2'); beam(g, (0, 7.4, 15.0), (0, 12.3, 22.5), .35, .4)
        if dome: radome(g, (0, 12.4 if not hose else 11.2, 24.1 if not hose else 25.2), .85, .8, True)
        g.box(1.9, 4.0, 8.4, 10.4, 9.6, 12.1, 'haze'); g.box(1.9, 4.0, 8.4, 10.6, 12.1, 14.4, 'haze'); g.box(2.1, 3.8, 10.58, 10.64, 13.0, 14.1, 'dark'); g.box(4.0, 4.05, 8.7, 10.3, 13.0, 14.1, 'dark')      # winch operator's cabin

def supply(no='12', fine=True):
    """fast combat support ship of 230 m, laid out from a broadside and three aerial photographs; made for distances of several hundred metres"""
    g, F, rng, no = Geo() if fine else Low(), SP, random.Random(11), str(no); dk = lambda x: float(F.deck(x)); E = lambda x, q=0.: F.at(x, dk(x))[0].y-q; cl = lambda P, z0, z1, only, d=2, q=.5: [clutter(g, P[i], P[(i+1) % len(P)], z0+(z1-z0)*k/n, z0+(z1-z0)*(k+1)/n, rng, d, q*(.25 if low(g) else 1)) for n in [max(1, round((z1-z0)/2.7))] for i in only for k in range(n)]
    skin(g, F, fine, 1.3); gear(g, F, -98.0, 5.2, -7.0, 3.4, -60, (-104.4, -2.8, 4.0, 7.0))
    for s in (1, -1):
        hullnum(g, F, no, 101.4, 7.45, 2.4, s, w=.10); hullnum(g, F, no, -109.0+(0 if s > 0 else 1.2), 4.3, 1.1, s, shade=False, seg=.6); g.loft([[(x, s*(F.half(x, -9.4)-.05+a*.7), -9.4-a*.7+b) for a, b in ((-.3, -.05), (k, 0), (-.3, .05))] for x, k in ((36, 0), (26, 1.2), (-30, 1.2), (-42, 0))], 'esc_hull' if fine else 'red')
        # bulwark round the forecastle and along the cargo deck
        for a, b, h in ((84.8, 114.75, 1.05), (56, 72.4, 1.1), (36.5, 51.5, 1.1), (16.5, 32, 1.1), (-4.0, 11.5, 1.1), (-23.5, -9.5, 1.1), (-39, -29, 1.1), (-60, -45, 1.1)):
            P = [F.at(x, dk(x), s, -.02)[0] for x in np.linspace(a, b, max(3, round((b-a)/(1.5 if fine else 6))))]; u = Vector((0, 0, h)); y = Vector((0, -s*.09, 0)); m = 'esc_hull' if fine else 'esc_side'; g.grid([[p, p+u] for p in P], m, flip=s > 0); g.grid([[p+u+y, p+y] for p in P], 'haze', flip=s > 0); g.grid([[p+u, p+u+y] for p in P], 'haze', flip=s > 0)
        for x, w in ((106.4, .5), (101.6, .5), (95.2, .4), (92.6, 1.2), (89.6, 1.1), (87.4, .8)): p, q = F.at(x+w, dk(x), s, .03)[0], F.at(x-w, dk(x), s, .03)[0]; u, v = Vector((0, 0, .30)), Vector((0, 0, .72)); g.add([p+u, q+u, q+v, p+v], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], 'dark')
        # anchor in its bolster
        c, n = F.at(105.9, 8.5, s); d = Vector((n.x, n.y, -.30)).normalized(); c = c+d*.75; hawse(g, lambda a: F.at(105.9-1.3*math.sin(a)*s*-1, 8.6+1.25*math.cos(a), s), c, d, .72); stowed(g, c+d*.22, d, (.7, 0, .7), 1.5, m='haze2')
        # side screens of the forward house, swept down to the deck abaft the bridge
        X = [86.3, 85.6, 84.9, 84.2, 82, 78, 74.2, 73.2, 72.4, 71.8, 71.2, 70.6]; Z = [0, .45, .85, 1, 1, 1, 1, .92, .66, .38, .15, 0]; R = [(F.at(x, dk(x), s, -.02)[0], (14.1-dk(x))*z+.02) for x, z in zip(X, Z)]; m = 'esc_hull' if fine else 'esc_side'; g.grid([[p, p+Vector((0, 0, h))] for p, h in R], m, flip=s > 0); g.grid([[p+Vector((0, -s*.12, h)), p+Vector((0, -s*.12, 0))] for p, h in R], 'haze', flip=s > 0); g.grid([[p+Vector((0, 0, h)), p+Vector((0, -s*.12, h))] for p, h in R], 'haze', flip=s > 0)
        # mooring deck under the flight deck: long openings, drain pipes down the counter
        for x in (-87.0, -93.2, -99.1, -104.9, -110.5):
            f, W, h = on(g, F.at(x-s*2.45, 7.1, s, .10)[0], F.at(x+s*2.45, 7.1, s, .10)[0], F.at(x-s*2.45, 8.2, s, .10)[0])
            with f: g.loft([rrect(-.12, W+.12, -.12, h+.12, .62, .12), rrect(-.10, W+.10, -.10, h+.10, .62, -.05), rrect(0, W, 0, h, .54, -.05), rrect(0, W, 0, h, .54, .0)], 'haze', False, False); g.add(rrect(0, W, 0, h, .54, -.015), [tuple(range(20))], 'dark')
        for a, b in ((-89.7, -88.9), (-96.1, -94.4), (-102.2, -99.6), (-107.9, -105.0), (-113.6, -110.6)): g.tube([F.at(a+(b-a)*t, 9.0-7.4*t, s, .06)[0] for t in np.linspace(0, 1, 7)], .09, 6, 'haze2')
        for x in np.arange(-86.5, -113.5, -3.0): p, q = F.at(x, 9.35, s)[0], F.at(x-2.85, 9.35, s)[0]; n = Vector((0, s*1.15, .22)); fence(g, p+Vector((0, 0, .1)), q+Vector((0, 0, .1)), n)
        g.rail([(*(F.at(x, dk(x), s, -.15)[0].xy), dk(x)) for x in (-61, -66, -72, -78, -84.5)], 1.1, 2.0)
        # stations: three fuel, three dry stores a side
        for x, h, d in ((53.8, 1, 0), (34.3, 0, 1), (14.0, 0, 1), (-7.0, 1, 0), (-26.4, 1, 1), (-42.0, 0, 0)): station(g, x-(0 if s > 0 else 1.5), s, h, d)
        for a, b in (((15.2, 13.0, 13.0), (32.2, 13.2, 22.8)), ((-43.6, 13.0, 12.8), (-62.6, 13.4, 19.0))):                                     # stowed cargo booms
            a, b = Vector((a[0], s*a[1], a[2])), Vector((b[0], s*b[1], b[2])); g.cyl(a, b, .30, .20, n=12, mat='haze2'); g.cyl(b-Vector((.25, 0, 0)), b+Vector((.25, 0, 0)), .34, n=10, mat='white'); g.tube([b, b+(a-b)*.5+Vector((0, 0, -.5)), a+Vector((0, 0, .6))], .03, 4, 'wire')
        for x in (8, 26, -14): g.tube([(x+q, s*(15.4+.4*math.sin(q)), 10.7) for q in np.linspace(-3, 3, 9)], .10, 5, 'black')
    for y in (-9.4, -4.7, 0, 4.7, 9.4): g.box(float(F.stern(7.6))-.03, float(F.stern(7.6))+.4, y-1.7, y+1.7, 7.1, 8.15, 'dark')
    stern_name(g, F, 'TRINITY SOUND', 0, 5.2, .85); [g.tube([(float(F.stern(z))-.12, y, z) for z in (9.0, 5, 2.3)], .11, 6, 'haze') for y in (-7.4, -2.6, 2.6, 7.4)]
    for y in np.arange(-11.5, 11.5, 2.9): fence(g, Vector((float(F.stern(9.4))-.02, y+2.8, 9.5)), Vector((float(F.stern(9.4))-.02, y, 9.5)), Vector((-1.15, 0, .22)))
    # ---- forecastle
    z = dk(94); [cable(g, F, [(96, y*.9), (98.5, y), (102, y*1.05), (104.6, y*1.1)]) for y in (2.2, -2.2)]; [capstan(g, (95.2, y, dk(95)+.1)) for y in (2.0, -2.0)]; g.prism([(91.2, 9.5), (90.9, 9.5), (92.6, 0), (90.9, -9.5), (91.2, -9.5), (92.9, 0)], z-.6, z+.9, 'haze')
    for x, y in ((100, 5.0), (93, 8.8), (88.5, 11.2), (108, 2.6), (-88, 14.4), (-60, 14.8)): [bitts(g, (x, s*y, dk(x)+.05), 0) for s in (1, -1)]
    g.cyl((113.6, 0, dk(113)), (114.0, 0, 19.0), .07, .04, n=6, mat='white')
    # ---- forward superstructure: low front house, bridge right across the ship, galleries behind it
    A = [(86.0, 9.0), (84.0, 13.6), (72.0, 13.8), (72.0, -13.8), (84.0, -13.6), (86.0, -9.0)]; g.prism(A, 9.8, 14.1, 'haze', top='nonskid'); cl(A, 10.7, 13.9, (5, 0, 4), 2, .6); g.rail([(*p, 14.1) for p in A[:2]]+[(74, 14.2, 14.1)], 1.1, 2.); g.rail([(*p, 14.1) for p in A[4:]]+[(86, 9, 14.1)], 1.1, 2.); B = rect(72, 82.6, -8.6, 8.6); g.prism(B, 14.1, 16.8, 'haze', top='nonskid'); cl(B, 14.1, 16.7, (3, 0, 2), 1, .6)
    radome(g, (79.4, 5.6, 16.8), 1.25); [g.cyl((x, s*10.6, 14.65), (x, s*12.4, 14.65), .36, n=12, mat='white') for s in (1, -1) for x in (76.4, 77.3, 78.2, 79.1, 80.0)]
    W = [(77.7, 10.6), (75.6, 16.1), (72.9, 16.1), (72.9, -16.1), (75.6, -16.1), (77.7, -10.6)]; g.prism(W, 14.1, 14.35, 'haze'); [g.prism(W, q, q+.35, 'haze', top='nonskid') for q in (16.6, 18.7)]; g.prism(W, 20.9, 22.7, 'haze', top='nonskid'); g.box(77.0, 77.4, -10.3, 10.3, 14.1, 19.1, 'haze')
    for i in (0, 4, 5): a, b = Vector((*W[i], 0)), Vector((*W[(i+1) % 6], 0)); n = Vector((b.y-a.y, a.x-b.x, 0)).normalized(); g.loft([[p+Vector((0, 0, q)) for q in (0, 1.15)]+[p-n*.12+Vector((0, 0, q)) for q in (1.15, 0)] for p in (a+Vector((0, 0, 16.95)), b+Vector((0, 0, 16.95)))], 'haze')
    band(g, W, 19.05, 20.95, (0, 4, 5), (1.0, 1.0), .34, .42, .30); g.box(72.9, 76.9, -9.8, 9.8, 14.1, 20.9, 'haze'); g.prism([(77.3, 10.3), (75.4, 15.7), (75.2, 15.7), (76.9, 10.2), (76.9, -10.2), (75.2, -15.7), (75.4, -15.7), (77.3, -10.3)], 19.1, 19.2, 'greydark')
    for s in (1, -1): [g.cyl((x, s*15.9, 14.2), (x, s*15.9, 20.9), .10, n=8) for x in (73.1, 75.4)]; [g.rail([(73.0, s*16.0, q), (75.5, s*16.0, q)], 1.05, 1.3) for q in (14.35, 19.05)]
    C = rect(54.5, 72.9, -10.5, 10.5); g.prism(C, 9.6, 18.06, 'haze', top='nonskid'); cl(C, 9.8, 18.0, (0, 2), 3, .7); cl(C, 9.8, 18.0, (1,), 2, .5); D = rect(54.5, 69.4, -8.6, 8.6); g.prism(D, 18.06, 22.2, 'haze', top='nonskid'); cl(D, 18.1, 22.1, (0, 2), 2, .5); g.rail([(*p, 22.2) for p in D], 1.1, 2., close=True)
    for s in (1, -1):
        for q, x0 in ((12.6, 64.2), (15.5, 64.2), (18.06, 54.4)): g.box(x0, 72.9, *sorted((s*10.4, s*13.4)), q-.16, q, 'haze'); g.rail([(x0, s*10.6, q), (x0, s*13.3, q), (72.8, s*13.3, q)], 1.05, 1.9); [g.cyl((x, s*13.2, q-2.7), (x, s*13.2, q-.1), .07, n=6) for x in (64.4, 68.6)]
        stairs(g, (66.5, s*12.6, 15.5), (69.6, s*12.6, 12.6)); stairs(g, (66.5, s*12.6, 18.06), (69.6, s*12.6, 15.5)); whip(g, (68.7, s*7.8, 22.2), (0, 0, 1), 9, .07, 'white'); [whip(g, (76.4+k*.7, s*12.2, 22.7), (.45, 0, 1), 3.6, .045, 'white') for k in (0, 1)]
    P = rect(63.0, 70.0, -4.1, 4.1); g.prism(P, 22.2, 23.0, 'haze'); band(g, P, 23.0, 24.2, (0, 2, 3), (.75, .75), .30, .10, .10); g.prism(rect(62.8, 70.5, -4.4, 4.4), 24.2, 24.6, 'haze', top='nonskid'); g.cyl((72.2, 0, 22.7), (72.2, 0, 27.6), .16, .10, n=8, mat='haze2'); g.cbox((72.2, 0, 27.6), (.5, 1.2, .25), 'haze2')
    # ---- foremast
    L = [((52.6, 2.6, 18.0), (49.9, 1.25, 32.0)), ((52.6, -2.6, 18.0), (49.9, -1.25, 32.0)), ((46.2, 0, 14.0), (47.6, 0, 32.0))]; [g.cyl(a, b, .26, .22, n=12) for a, b in L]; truss(g, [(tuple(Vector(a).lerp(Vector(b), (18-a[2])/(b[2]-a[2]))), b) for a, b in L], 5, .10); g.prism(rect(43.5, 51.0, -5.5, 5.5), 9.6, 14.2, 'haze', top='nonskid'); cl(rect(43.5, 51.0, -5.5, 5.5), 9.7, 14.0, (0, 1, 2), 2, .6)
    plat(g, rect(45.6, 53.2, -2.0, 2.0), 32.1, 1.05, 'nonskid', .18); plat(g, rect(47.2, 52.4, -1.7, 1.7), 26.6, 1.0, 'nonskid', .14); yard(g, 49.2, 32.2, 8.7, 2.0, 48.8, .9, (.55, 3.0)); g.cyl((46.8, 0, 32.1), (46.8, 0, 37.2), .22, .12, n=12); g.cyl((46.8, 0, 37.2), (46.8, 0, 37.4), .75, n=20, mat='haze2'); g.cyl((46.8, 0, 37.4), (46.8, 0, 38.8), .03, n=5, mat='steel')
    for x, zz, w in ((51.6, 33.0, 3.6), (48.6, 34.4, 2.6)):
        g.cyl((x, 0, 32.1), (x, 0, zz), .2, n=10); g.cbox((x, 0, zz), (.6, .5, .4), 'haze2')
        with g.part('radar#', (x, 0, zz+.2), (0, 0, 1)): g.cbox((x, 0, zz+.45), (.35, w, .32), 'white'); g.cyl((x, 0, zz+.2), (x, 0, zz+.35), .16, n=10, mat='haze2')
    for s in (1, -1): [g.cyl((48.9, s*y, 32.3), (48.9, s*y, 32.3+h), .035, .02, n=5, mat='white') for y, h in ((3.0, 1.4), (4.6, 1.0), (6.4, 2.2), (8.3, 1.2))]; [g.tube([(48.9, s*y, 32.2), (54.8, s*(y*.6+2.5), 22.4)], .012, 4, 'wire') for y in (5.2, 6.6, 7.8)]
    # ---- cargo deck house with hatches, winches and vents
    H = rect(-22, 42.5, -7.4, 7.4); g.prism(H, 9.5, 15.5, 'haze', top='nonskid'); cl(H, 9.7, 15.4, (0, 2), 9, .8); cl(H, 9.7, 15.4, (3,), 2, .5); g.rail([(*p, 15.5) for p in H], 1.1, 2.4, close=True)
    for s in (1, -1): [g.box(x-2.4, x+2.4, *sorted((s*7.36, s*7.44)), 9.7, 12.9, 'dark') for x in (27.5, 5.0, -13.5)]; [(g.cyl((x, s*9.0, 13.5), (x+1.2, s*9.0, 13.5), .55, n=14, mat='greydark'), g.box(x-.3, x+1.5, *sorted((s*8.2, s*9.8)), 12.6, 12.9, 'haze')) for x in (39.5, 22, 18, -1.5, -17.5)]; g.box(-21, 42, *sorted((s*7.4, s*10.6)), 12.45, 12.62, 'haze'); g.rail([(-21, s*10.5, 12.62), (42, s*10.5, 12.62)], 1.05, 2.4); [g.cyl((x, s*10.3, 9.5), (x, s*10.3, 12.5), .08, n=6) for x in np.arange(-20, 42, 5.0)]
    for x, y, a, b, h, m in [(rng.uniform(-20, 40), rng.uniform(-5.5, 5.5), rng.uniform(.8, 3), rng.uniform(.8, 2.4), rng.uniform(.5, 1.7), rng.choice(['haze', 'haze', 'haze2', 'greydark', 'white'])) for _ in range(26)]: g.box(x-a/2, x+a/2, y-b/2, y+b/2, 15.5, 15.5+h, m)
    for x, y, h in ((29.6, 3.5, 7.4), (25.5, -4, 6.0), (12, 4.2, 7), (-15.2, 3.8, 6.4), (2, -4.6, 6.2)): g.box(x-.8, x+.8, y-.9, y+.9, 15.5, 15.5+h, 'haze'); plat(g, rect(x-1.4, x+2.2, y-1.4, y+1.4), 15.6+h, 1.0, 'nonskid', .12); radome(g, (x, y, 15.6+h), .6, .5, True)
    # ---- after superstructure: uptakes with their bands, machinery house, pole mast
    I = rect(-66.2, -27.4, -11.4, 11.4); g.prism(I, 9.5, 13.0, 'haze', top='nonskid'); J = rect(-66.2, -40.7, -11.4, 11.4); g.prism(J, 13.0, 17.3, 'haze', top='nonskid'); cl(J, 13.1, 17.2, (0, 2), 3, .5); cl(I, 9.7, 12.9, (0, 2), 5, .7); g.rail([(*p, 17.3) for p in J], 1.1, 2.2, close=True)
    for s in (1, -1): [g.box(x-2.2, x+2.2, *sorted((s*11.36, s*11.44)), 9.7, 12.0, 'dark') for x in (-51.0, -36.5)]
    def uptake(P, z0, z1, pipes, top):
        Q = [(x+(.4 if x < sum(p[0] for p in P)/4 else -.4), y) for x, y in P]; g.prism(P, z0, z1-2.6, 'haze'); K = [[(p[0]+(q[0]-p[0])*t, p[1], z) for p, q in zip(P, Q)] for t, z in ((0, z1-2.6), (.3, z1-1.9), (.45, z1-1.7), (.6, z1-1.0), (1, z1))]; [g.loft(K[i:i+2], m, False, False) for i, m in enumerate(('yellow', 'esc_white', 'esc_blue', top))]; g.add(K[-1], [(0, 1, 2, 3)], 'black')
        for x, y, r, h in pipes: g.cyl((x, y, z1-.1), (x, y, z1+h), r, n=20 if fine else 10, mat='black', cap=False); g.add([(x+a, y+b, z1+h-.5) for a, b, _ in circle(r, 14)], [tuple(range(14))], 'dark')
    S1 = rect(-34.7, -27.4, -5.4, 2.6); uptake(S1, 13.0, 23.6, ((-29.2, -2.8, .55, 2.6), (-29.2, -.6, .55, 2.6), (-32.6, -3.4, 1.2, 1.9), (-32.6, -.2, 1.2, 1.9)), 'haze'); cl(S1, 13.2, 20.6, (0, 2, 3), 2, .5); M = rect(-40.7, -34.7, -6.4, 6.4); g.prism(M, 13.0, 21.5, 'haze', top='nonskid')
    for i in (0, 2): f, W1, h = face(g, M, M, 13.0, 21.5, i); f.__enter__(); [louvre(g, x, x+1.2, q, q+1.6) for x in (.35, 1.75, 3.15, 4.55) for q in (4.6, 6.6)]; f.__exit__(None, None, None)
    S2 = rect(-54.0, -46.7, -10.6, -4.2); uptake(S2, 17.3, 23.0, ((-48.2, -8.8, .5, 2.8), (-48.2, -6.6, .5, 2.8), (-51.6, -8.8, 1.15, 2.0), (-51.6, -6.0, 1.15, 2.0)), 'black'); g.prism(rect(-55.6, -51.0, -11.2, -3.8), 22.6, 22.9, 'black'); whip(g, (-55.2, -4.4, 22.9), (0, 0, 1), 9.5, .07, 'haze2')
    a, b = Vector((-23.7, -2.8, 13)), Vector((-23.7, -2.8, 40.0)); g.cyl(a, b, .42, .20, n=16); [(beam(g, (-23.7, -2.8-2.2*(h < 1), a.z+27*t), (-23.7, -2.8+2.2, a.z+27*t), .12, .12), [g.cyl((-23.7, -2.8+q, a.z+27*t), (-23.7, -2.8+q, a.z+27*t+.6), .09, n=6, mat='greydark') for q in (-2.1, 2.1)]) for t, h in ((.60, 0), (.78, 0), (.95, 0))]; g.ladder((-23.2, -2.8, 13), (-23.45, -2.8, 39), .4, out=(1, 0, 0)); flagpart(g, (-24.0, -2.8, 31.0), 3.6, 1.9)
    # ---- hangars, boat deck, flight deck
    N = rect(-85, -66.2, -12.2, 12.2); g.prism(N, 9.45, 15.8, 'haze', top='nonskid'); cl(N, 9.6, 12.3, (0, 2), 4, .8); g.rail([(*p, 15.8) for p in N], 1.1, 2.2, close=True); O = rect(-85, -75.1, 3.6, 11.4); g.prism(O, 15.8, 20.7, 'haze', top='nonskid'); cl(O, 15.9, 20.5, (0, 1, 2, 3), 1, .6); g.rail([(*p, 20.7) for p in O], 1.1, 2., close=True); Y = rect(-83.5, -79.5, -1.6, 2.0); g.prism(Y, 15.8, 18.6, 'haze', top='nonskid'); band(g, rect(-83.6, -79.4, -1.7, 2.1), 17.0, 18.2, (0, 1, 2), (.8, .8), .2, .1, .1)
    g.box(-85.06, -84.9, -10.6, 2.6, 9.5, 15.0, 'haze2'); [g.box(-85.14, -85.0, *sorted((y, y+.3)), 9.5, 15.3, 'haze') for y in (-10.8, -4.15, 2.5)]; g.box(-85.14, -85, -10.8, 2.8, 15.0, 15.3, 'haze'); g.box(-85.10, -85, -10.5, 2.5, 9.5, 9.95, 'orange'); [g.box(-85.08, -85, y, y+.05, 9.95, 15, 'greydark') for y in (-8.9, -7.3, -5.7, -2.6, -.8, 1.)]; g.box(-85.05, -84.9, 5.0, 7.2, 9.5, 12.0, 'dark')
    for s in (1, -1):
        g.box(-89.8, -61.6, *sorted((s*11.6, s*15.7)), 12.36, 12.5, 'haze'); g.rail([(-61.7, s*15.6, 12.5), (-89.7, s*15.6, 12.5), (-89.7, s*11.8, 12.5)], 1.1, 2.); [g.cyl((x, s*15.4, 9.5), (x, s*15.4, 12.4), .10, n=8) for x in np.arange(-88, -62, 4.2)]
        with g.at((-70.4, s*13.9, 12.6)): rhib(g, (0, 0, .35))
        crane(g, (-75.6, s*13.6, 12.5)); [g.cyl((x, s*12.6, 14.1+.45*k), (x, s*14.6, 14.1+.45*k), .42, n=12, mat='white') for k, x in enumerate((-88.4, -87.4, -86.4, -85.4))]; g.box(-89.0, -85.0, *sorted((s*13.3, s*13.9)), 12.5, 13.9, 'haze')
    c = -99.4; stripe(g, F, [(-86.6, 0), (-113.6, 0)], .32); stripe(g, F, [(c+4.6*math.cos(a), 4.6*math.sin(a)) for a in [TAU*k/40 for k in range(41)]], .34); [stripe(g, F, [(-87, y0), (-101.5, 0)], .3) for y0 in (12.0, -12.0)]; stripe(g, F, [(-86.8, 13.4), (-104, 13.4), (-113.4, 10.6), (-113.4, -10.6), (-104, -13.4), (-86.8, -13.4), (-86.8, 13.4)], .28)
    return dress(g)

def materials_():
    """painted shell that knows its height above the water, radar covers, uptake tops; call after materials.build()"""
    W, H = 8192, 1024
    # rust and dirt runs under every scupper, scrapes from tugs and fenders, touched-up paint: x -88..88, z -1..11, starboard below and port above
    # ponytail: drawn for the destroyer's scuppers; the cruiser shares it and on the longer supply ship it repeats beyond +-88 m
    rng = np.random.default_rng(4); A = np.zeros((H, W, 4), np.float32); A[..., 3] = 1; A[..., 2] = .5; h2 = H//2; px, pz = W/176, h2/12
    def run(s, x, z, L, w, ch, a):
        c, z0 = (x+88)*px, (z+1)*pz; n = int(L*pz); r = int(max(3, w*px*3)); y = np.arange(n); y = y[z0-y > 1]; t = y/max(1, n); wob = np.cumsum(rng.normal(0, .22, len(y)))*.35; X = np.arange(int(c)-r-6, int(c)+r+7); k = (X >= 0) & (X < W); X = X[k]
        q = np.exp(-(((X[None]-c-wob[:, None])/(w*px*(.55+.9*t[:, None])))**2))*((1-t)**1.3*np.minimum(1, y/3+.3))[:, None]*rng.uniform(.6, 1, (len(y), 1))*(.75+.25*rng.random((len(y), len(X)))); R = (z0-y).astype(int)+(h2 if s > 0 else 0); A[R[:, None], X[None], ch] = np.maximum(A[R[:, None], X[None], ch], a*q)
    for s, x, z, t in SCUP: run(s, x, z-.05, 1.2+3.4*t, .045+.05*t, 1, .75); t > .45 and run(s, x+.02, z-.05, .5+2.6*t, .03+.05*t, 0, .5+.5*t); t > .78 and run(s, x, z-.05, 1.4+10*(t-.78), .20+.8*(t-.78), 0, .65+1.5*(t-.78))
    for s in (1, -1):
        for _ in range(150): x = rng.uniform(-76, 74); run(s, x, float(DD.deck(x))-rng.uniform(.0, .3), rng.uniform(.5, 4.6), rng.uniform(.015, .08), int(rng.random() > .3), rng.uniform(.12, .55))
        for _ in range(80): run(s, rng.uniform(-76, 66), rng.uniform(1.2, 5), rng.uniform(.3, 1.6), rng.uniform(.01, .035), 0, rng.uniform(.3, .9))
        for _ in range(26): x, z, l = rng.uniform(-70, 40), rng.uniform(1.2, 3.8), rng.uniform(1.5, 7); r = slice(int((z+1)*pz)+(h2 if s > 0 else 0), int((z+1+rng.uniform(.05, .35))*pz)+(h2 if s > 0 else 0)+1); c = slice(int((x+88)*px), int((x+88+l)*px)); q = A[r, c, 1]; n = q.shape[1]; e = np.clip(np.minimum(np.arange(n), n-np.arange(n))/(.3*n), 0, 1); A[r, c, 1] = np.maximum(q, e[None]*rng.uniform(.10, .42)*rng.random((q.shape[0], 1))**.5*np.repeat(rng.random((1, n//24+1)), 24, 1)[:, :n]**.5)
        for _ in range(34): x, z, l, k = rng.uniform(-76, 62), rng.uniform(1, 7), rng.uniform(.8, 5), rng.uniform(.5, 2.4); A[int((z+1)*pz)+(h2 if s > 0 else 0):min(h2, int((z+1+k)*pz))+(h2 if s > 0 else 0), int((x+88)*px):int((x+88+l)*px), 2] = rng.uniform(0, 1)
    for s, x, z in ((1, 75.4, 6.3), (-1, 75.4, 6.3), (1, 72.2, 8.2)): [run(s, x+rng.normal(-.3, .35), z+rng.uniform(-.4, .3), rng.uniform(1.5, 4.5), rng.uniform(.03, .11), 0, rng.uniform(.5, 1)) for _ in range(9)]
    im = bpy.data.images.get('escort_runs') or bpy.data.images.new('escort_runs', W, H); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.clip(A, 0, 1).ravel()); im.update(); im.pack()

    def shell(name, tint, hull=False, seams=1., dirt=1., rough=.50, boot=.75):
        """weathered ship paint in metres of the ship: plate tones, weld lines, dishing between the frames, rain streaks, a little rust"""
        meshkit.TILE[name] = 4.; m, n = materials.new(name); P = n('ShaderNodeTexCoord', out=3); X, Y, Z = n('ShaderNodeSeparateXYZ', P).node.outputs; port = n.f('GREATER_THAN', Y, 0.); No = n('ShaderNodeTexCoord', out=1); up = n.f('ABSOLUTE', n('ShaderNodeSeparateXYZ', No, out=2)); nx, ny = [n.f('ABSOLUTE', q) for q in n('ShaderNodeSeparateXYZ', No).node.outputs[:2]]; U = X if hull else n.lerp(n.f('GREATER_THAN', ny, nx), Y, X)
        g1, g2, g3 = n.noise(.11, P, 5., .6), n.noise(1.1, P, 5., .65), n.noise(9., P, 4., .6); st = n.noise(1., n.v('MULTIPLY', P, (2.3, 2.3, .13)), 5., .62); flat_ = n.ss(up, .75, .5); a, h0 = (9.12, 2.44) if hull else (6.1, 2.6)
        cell = n('ShaderNodeTexWhiteNoise', n('ShaderNodeCombineXYZ', n.f('FLOOR', n.mul(U, 1/a)), n.f('FLOOR', n.f('MULTIPLY_ADD', Z, 1/h0, .35)), port), noise_dimensions='3D'); tone = n.add(n.lerp(cell, 1-.045*seams, 1+.03*seams), n.lerp(g1, -.13, .13)); tone = n.add(tone, n.lerp(g2, -.05, .05)); line = lambda q, p, w, o: n.ss(n.f('PINGPONG', n.add(q, o), p/2), w, 0.); sz, sx = line(Z, h0, .045, .85), line(U, a, .035, .4); weld = n.mul(n.f('MAXIMUM', sz, sx), seams)
        c = n.mix(1., tint, n('ShaderNodeCombineColor', tone, tone, tone), 'MULTIPLY'); c = n.mix(n.mul(weld, .22), c, tuple(min(1., q*1.5) for q in tint)); c = n.mix(n.mul(n.mul(n.ss(st, .50, .78), flat_), .30*dirt), c, (.085, .083, .076)); c = n.mix(n.mul(n.ss(st, .42, .22), .16*dirt), c, tuple(min(1., q*1.45+.03) for q in tint))
        if seams and not hull: wz = n.lerp(g2, -.10, .10); row = n.f('FLOOR', n.mul(n.add(Z, wz), 1/.92)); q = n('ShaderNodeTexWhiteNoise', n('ShaderNodeCombineXYZ', n.f('FLOOR', n.add(n.mul(n.add(U, wz), 1/1.85), n.mul(row, .37))), row, port), noise_dimensions='3D'); f = n.lerp(n.mul(n.add(q, -.92), 12.5), .80, 1.16); c = n.mix(n.mul(n.f('GREATER_THAN', q, .92), .8), c, n.mix(1., c, n('ShaderNodeCombineColor', f, f, f), 'MULTIPLY'))
        L = n.rgb(n.img('haze_layers', n.uv())); ru = n.mul(n.mul(L[1], n.ss(g1, .56, .70)), .75*dirt); r = n.add(n.lerp(g2, rough-.07, rough+.09), n.lerp(g3, -.04, .04)); bump = n.add(n.mul(n.noise(.55, P, 2.), .016), n.mul(weld, .0025)); W = {}
        if hull:
            R = n.rgb(n('ShaderNodeTexImage', n('ShaderNodeCombineXYZ', n.f('MULTIPLY_ADD', X, 1/176, .5), n.add(n.f('MULTIPLY_ADD', n.f('MINIMUM', n.f('MAXIMUM', Z, -.95), 10.9), .5/12, .5/12), n.mul(port, .5)), 0.), image=im, interpolation='Cubic')); f = n.lerp(R[2], .85, 1.15); c = n.mix(1., c, n('ShaderNodeCombineColor', f, f, f), 'MULTIPLY'); c = n.mix(n.mul(R[1], .72), c, (.055, .052, .046)); ru = n.sat(n.f('MAXIMUM', n.mul(ru, .5), n.mul(R[0], n.lerp(g2, .6, 1.3))))
        c = n.mix(n.sat(n.mul(ru, 1.1)), c, n.mix(n.ss(ru, .25, .8), (.27, .135, .055), (.095, .034, .014)))
        if hull:                                                                       # by height: wet and salted plating, boot topping, fouled bottom paint
            wet = n.ss(n.add(Z, n.lerp(g1, -1.2, 1.2)), 2.3, .9); salt = n.mul(n.mul(n.ss(n.add(Z, n.lerp(st, -1.8, 1.8)), 4.6, 1.8), n.ss(g2, .42, .7)), .20); c = n.mix(salt, c, (.50, .52, .52)); c = n.mix(n.mul(wet, .55), c, n.mix(1., c, (.52, .56, .58), 'MULTIPLY'))
            e = n.add(Z, n.lerp(g2, -.012, .012)); scuff = n.mul(n.ss(n.add(n.noise(.33, n.v('MULTIPLY', P, (1, 1, 3.)), 6., .72), n.mul(n.noise(6., P, 4., .7), .10)), .56, .70), n.ss(Z, 1.9, .7)); band, red = n.f('MAXIMUM', n.ss(e, boot+.007, boot-.007), n.mul(scuff, .82)), n.ss(e, -.593, -.607); fo = n.ss(n.add(n.noise(3.1, P, 6., .7), n.mul(st, .4)), .62, .92); c = n.mix(band, c, n.mix(n.mul(fo, .6), (.016, .016, .017), (.060, .064, .050))); c = n.mix(red, c, n.mix(n.mul(fo, .55), (.16, .030, .020), (.07, .062, .04))); r = n.lerp(band, n.lerp(wet, r, .30), .38); W['Coat Weight'] = n.mul(wet, .5)
        s2 = lambda q, p: n.f('POWER', n.f('ABSOLUTE', n.f('SINE', n.mul(q, math.pi/p))), 1.3); d = n.mul(n.mul(n.mul(s2(U, 2.44 if hull else 1.22), s2(Z, .69)), n.ss(n.noise(.23, P, 4.), .36, .72)), -(.017 if hull else .008)*seams); b = n.bsdf(Base_Color=c, Roughness=r, IOR=1.5, Normal=n('ShaderNodeBump', 1., 1., Height=n.add(bump, n.mul(d, flat_)), Normal=n.nmap(n.img('haze_normal', n.uv()), .25)))
        for q, v in W.items(): n.t.links.new(v, b.node.inputs[q])
        b.node.inputs['Coat Roughness'].default_value = .12; b.node.inputs['Coat IOR'].default_value = 1.333; n.end(b); m.use_fake_user = True
    hz, hs = (.250, .267, .275), (.212, .228, .237); shell('esc_hull', hs, True); shell('esc_hull2', hs, True, boot=2.1); shell('esc_side', hs); shell('esc_haze', hz);          # the sides read darker than the houses in all photographs
    shell('esc_haze2', (.315, .330, .335), seams=0.); shell('esc_soot', (.150, .150, .146), seams=0.); shell('esc_blue', (.035, .115, .30), seams=0.); shell('esc_white', (.60, .61, .60), seams=0., dirt=.6, rough=.42); m, n = materials.new('esc_line'); P = n('ShaderNodeTexCoord', out=3); n.end(n.bsdf(Base_Color=n.mix(n.ss(n.add(n.noise(2.6, P, 6., .72), n.mul(n.noise(.35, P, 3.), .35)), .66, .84), (.52, .505, .44), (.135, .126, .113)), Roughness=.8)); m.use_fake_user = True; m, n = materials.new('esc_hazard'); q = n('ShaderNodeSeparateXYZ', n('ShaderNodeTexCoord', out=3)).node.outputs; n.end(n.bsdf(Base_Color=n.mix(n.f('GREATER_THAN', n.f('FRACT', n.mul(n.add(q[1], q[2]), 2.6)), .5), (.66, .25, .015), (.022, .021, .020)), Roughness=.55)); m.use_fake_user = True; shell('esc_array', (.42, .405, .345), seams=0., dirt=.5, rough=.60)
    materials.paint('esc_deck', 'nonskid', (.122, .114, .103), rough=.86, relief=2.); materials.paint('esc_stack', 'steel', (.085, .052, .033), .80, .2, 1., 1., 0., 1.)
    for q in ('esc_deck', 'esc_stack'): bpy.data.materials[q].use_fake_user = True

if __name__ == '__main__':                                # geometry only; the looks are judged from renders
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, no, F, low_z, need in (('destroyer', '163', DD, -9.4, 'gun1 barrel1 ciws1 spg3 tubes2 radar2 davit1 flag1 rudder2 prop2'), ('cruiser', '84', CG, -10.1, 'gun2 barrel2 ciws2 spg4 radar3 davit1 flag1 rudder2 prop2'), ('supply', '12', SP, -11.8, 'radar2 davit2 flag1 rudder2 prop2')):
        H = HULLS[name]; assert abs(H['x1']-H['x0']-F.L) < .12*F.L and H['x0'] < 0 < H['x1']
        for z in np.linspace(-F.T, 5, 40): y = H['half'](np.linspace(-F.L/2-3, F.L/2+3, 400), z); assert (y >= 0).all() and y.max() <= F.B/2*1.01 and y[0] == y[-1] == 0, (name, z)
        for fine in (True, False):
            t = Geo(); skin(t, F, fine); v = np.array(t.v); q = np.array([(*np.mean([t.v[i] for i in f], 0), *Vector(np.cross(np.subtract(t.v[f[2]], t.v[f[0]]), np.subtract(t.v[f[-1]], t.v[f[1]]))).normalized()) for f in t.f]); d = np.array([m in ('nonskid', 'haze') for m in t.m]) & (q[:, 5] > .9)
            u = np.array([(x, abs(y), z, float(F.half(x, z))) for x, y, z in v if x > F.x0+1 and z < F.deck(x)-.02 and abs(y) > .3 and z > F.keel(x)+.05]); e = np.abs(u[:, 1]-u[:, 3]); assert np.quantile(e, .98) < .02, (name, fine, 'HULLS do not fit the mesh', np.quantile(e, .98))
            O = globals()[name](no, fine).rig(name, None); w = np.array([o.matrix_world @ Vector(c) for o in O.values() for c in o.bound_box]); n = sum(len(p.vertices)-2 for o in O.values() for p in o.data.polygons); lack = [p for p in need.split() if p not in O]
            print(f"{name:10}{'film' if fine else 'game'}  {n:7d} triangles  hull {np.ptp(v[:, 0]):.1f} x {np.ptp(v[:, 1]):.2f} m, keel {v[:, 2].min():.2f}, lowest {w[:, 2].min():.2f}, top {w[:, 2].max():.1f}, fit {np.quantile(e, .98)*100:.1f} cm, parts {len(O)-1}")
            assert not lack, (name, lack); assert n < (1.5e6 if fine else 1.2e5); assert abs(np.ptp(v[:, 0])/F.L-1) < .03 and abs(np.ptp(v[:, 1])/F.B-1) < .03 and abs(v[:, 2].min()+F.T) < .1 and abs(w[:, 2].min()-low_z) < .5, (name, 'size')
