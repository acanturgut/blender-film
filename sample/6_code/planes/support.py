"""E-2D Advanced Hawkeye and MH-60R Seahawk, measured from telephoto photographs and factory drawings.
Local frame: x forward, y left, z up, z = 0 on the deck. Everything is built with s = metres aft of the nose (x = -s) and moved to its origin (HX, SX) last, so the skins always see x = -s.
Blender side: e2d(), mh60(), materials_(). Painting side: python 6_code/planes/support.py paint [e2d] [mh60]"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs          # HERE: the project folder
import math, os, random, re, sys
import numpy as np

import skin as sk
try:
    import bpy, meshkit, aircraft
    from mathutils import Vector, Matrix
    from meshkit import Geo
    from aircraft import hinge, foil, switches, display, MFD
except ImportError: bpy = None                                           # the painter runs on the system python
R, TAU = math.radians, math.tau; HX, SX = 7.4, 5.0; HAWK, SEA = 'e2dskin', 'mh60skin'

# ------------------------------------------------------------------ curves and sections
def ss(a, b, x): t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def tab(T, s):
    """smooth (Catmull-Rom) lookup of a station table, first column = station"""
    if s <= T[0][0]: return T[0][1:]
    if s >= T[-1][0]: return T[-1][1:]
    i = max(k for k in range(len(T)-1) if T[k][0] <= s); a, b = T[i], T[i+1]; h = b[0]-a[0]; t = (s-a[0])/h; p, q = T[i-1] if i else a, T[i+2] if i+2 < len(T) else b
    return [(2*t**3-3*t*t+1)*a[k]+(t**3-2*t*t+t)*h*(b[k]-p[k])/(b[0]-p[0])+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*h*(q[k]-a[k])/(q[0]-a[0]) for k in range(1, len(a))]
def spt(T, s, a):
    """left half of a section at angle a (-90 = bottom centre, 90 = top centre) -> y, z; rows: station, half width, height of the widest place, top, bottom, exponents above and below"""
    w, zm, zt, zb, nt, nb = tab(T, s); a = R(a); c, q = max(0., math.cos(a)), math.sin(a); e = 2/(nt if q >= 0 else nb); return max(w, 1e-4)*c**e, zm+((zt-zm) if q >= 0 else (zm-zb))*math.copysign(abs(q)**e, q)
def at_z(T, s, z):
    """angle at which a section reaches height z"""
    w, zm, zt, zb, nt, nb = tab(T, s); h, n = (zt-zm, nt) if z >= zm else (zm-zb, nb); return math.copysign(math.degrees(math.asin(min(1, abs(z-zm)/h)**(n/2))), z-zm)
def half(T, s, z): return spt(T, s, at_z(T, s, z))[0]
def topz(T, s, y): w, zm, zt, zb, nt, nb = tab(T, s); return zm+(zt-zm)*max(0., 1-(abs(y)/w)**nt)**(1/nt)
def lowz(T, s, y): w, zm, zt, zb, nt, nb = tab(T, s); return zm-(zm-zb)*max(0., 1-(abs(y)/w)**nb)**(1/nb)
def V(s, y, z): return (-s, y, z)
def lerp(a, b, t): return tuple(p+(q-p)*t for p, q in zip(a, b))
def curve(P, n=6):
    """rounded path through points"""
    P = [np.array(p, float) for p in P]; out = []
    for i in range(len(P)-1):
        a, b = P[i], P[i+1]; m0 = (b-P[i-1])/2 if i else b-a; m1 = (P[i+2]-a)/2 if i+2 < len(P) else b-a
        for k in range(n): t = k/n; out.append(tuple((2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*m0+(-2*t**3+3*t*t)*b+(t**3-t*t)*m1))
    return out+[tuple(P[-1])]

# ------------------------------------------------------------------ mesh tools
def shell(g, groups, mat, skip=None):
    """skin from half sections (bottom centre to top centre, left side) running aft, mirrored and welded; skip(group, row, column, side) leaves openings"""
    ix, vs, fs = {}, [], []
    def vid(p):
        k = tuple(round(c, 5)+0. for c in p)
        if k not in ix: ix[k] = len(vs); vs.append(tuple(p))
        return ix[k]
    for k, rows in enumerate(groups):
        for q in (1, -1):
            I = [[vid((x, q*y, z)) for x, y, z in r] for r in rows]
            for j in range(len(I)-1):
                for c in range(len(I[0])-1):
                    if skip and skip(k, j, c, q): continue
                    f = (I[j][c], I[j+1][c], I[j+1][c+1], I[j][c+1]); fs.append(f if q > 0 else f[::-1])
    g.add(vs, [f for f in fs if len(set(f)) > 2], mat)
def band(g, loops, mat, close=True):
    """strips between closed curves of equal length, seen from outside they run counter-clockwise from the outer to the inner one"""
    n = len(loops[0]); e = n if close else n-1; g.add([p for l in loops for p in l], [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(len(loops)-1) for i in range(e)], mat)
EDGE = [-1, -.975, -.92, -.83, -.70, -.45, -.15, .15, .45, .70, .83, .92, .975]
class Patch:
    """piece of a surface given as a grid [aft][up] of points; K = four corners as (s, z), (s, y) or (y, z) in the view 'xz', 'xy' or 'yz', or (u, v) if view is ''. q(a, b, off): a, b = -1..1 inside the corners"""
    def __init__(s, G, K=((0, 0), (1, 0), (1, 1), (0, 1)), view='', rho=.3):
        s.G = np.array(G, float); n = np.cross(np.gradient(s.G, axis=0), np.gradient(s.G, axis=1)); s.N = n/(np.linalg.norm(n, axis=2, keepdims=True)+1e-12); s.rho = rho if isinstance(rho, tuple) else (rho, rho); s.ax = ['xyz'.index(c) for c in view]; s.W = K; s.K = [s.find(k) for k in K] if view else K
    def uv(s, u, v, off=0.):
        A, B = s.G.shape[:2]; x, y = min(max(u, 0), 1)*(A-1), min(max(v, 0), 1)*(B-1); i, j = min(int(x), A-2), min(int(y), B-2); f, h = x-i, y-j
        L = lambda M: (M[i, j]*(1-f)+M[i+1, j]*f)*(1-h)+(M[i, j+1]*(1-f)+M[i+1, j+1]*f)*h; return tuple(L(s.G)+off*L(s.N)) if off else tuple(L(s.G))
    def find(s, k, at=None):
        """grid coordinates of the point k in the view; at = first guess, without one (or when it leads astray) the nearest of 15 x 15 points"""
        E = lambda u, v: (lambda p: np.array([(-p[a] if a == 0 else p[a])-c for a, c in zip(s.ax, k)]))(s.uv(u, v)); u, v = at or min(((i/14, j/14) for i in range(15) for j in range(15)), key=lambda c: float((E(*c)**2).sum())); best = 9., u, v
        for _ in range(5 if at else 12):
            e = E(u, v); d = float(np.hypot(*e))
            if d < best[0]: best = d, u, v
            if d < 1e-4: break
            h = .01; hu, hv = (h if u < .5 else -h), (h if v < .5 else -h); J = np.stack([(E(u+hu, v)-e)/hu, (E(u, v+hv)-e)/hv], 1); d = np.clip(np.linalg.lstsq(J, -e, rcond=None)[0], -.2, .2); u, v = min(1, max(0, u+float(d[0]))), min(1, max(0, v+float(d[1])))
        if at and best[0] > .001: q = s.find(k); return min((q, best[1:]), key=lambda c: float((E(*c)**2).sum()))
        return best[1:]
    def round(s, a, b):
        rx, ry = s.rho
        if abs(a) > 1-rx and abs(b) > 1-ry: x, y = (abs(a)-1+rx)/rx, (abs(b)-1+ry)/ry; l = math.hypot(x, y) or 1; return math.copysign(1-rx+rx*x/l, a), math.copysign(1-ry+ry*y/l, b)
        return a, b
    def q(s, a, b, off=0.):
        f, h = (a+1)/2, (b+1)/2; m = lambda K: tuple((K[0][k]*(1-f)+K[1][k]*f)*(1-h)+(K[3][k]*(1-f)+K[2][k]*f)*h for k in (0, 1)); c = m(s.K); return s.uv(*(s.find(m(s.W), c) if s.ax else c), off)
    def rim(s, n=None):
        """square outline (a, b) running aft along the bottom, up, forward, down; includes the mesh points of the grid"""
        E = n or EDGE; A, B = s.G.shape[:2]; X = sorted({round(e, 4) for e in E} | {round(2*i/(A-1)-1, 4) for i in range(A-1)}); Y = sorted({round(e, 4) for e in E} | {round(2*i/(B-1)-1, 4) for i in range(B-1)}); return [(x, -1) for x in X]+[(1, y) for y in Y]+[(-x, 1) for x in X]+[(-1, -y) for y in Y]
    def outer(s): return [s.uv((a+1)/2, (b+1)/2) for a, b in s.rim()]
    def loop(s, t=1., off=0.): return [s.q(x*t, y*t, off) for x, y in [s.round(a, b) for a, b in s.rim()]]
def studs(g, P, t=1.07, pitch=.046, r=.0052, mat=None):
    """bolt heads around a pane"""
    L = [Vector(p) for p in P.loop(t, .0)]; N = [Vector(p) for p in P.loop(t, .004)]; d = pitch/2
    for a, b, na in zip(L, L[1:]+L[:1], N):
        e = (b-a).length
        while d < e: c = a.lerp(b, d/e); u = (na-a).normalized(); g.cyl(c-u*.001, c+u*.0028, r, r*.55, 6, mat or SEA); d += pitch
        d -= e
def disc(g, P, mat, off=0., t=1., k=6, bulge=0., flip=False):
    """the area inside a rounded outline as a smooth sheet"""
    T = [t*(1-(i/k)**1.3) for i in range(k)]+[.004]; L = [P.loop(q, off+bulge*(1-(q/t)**2.6)) for q in T]; band(g, [l[::-1] for l in L] if flip else L, mat)
def window(g, P, mat, glass='canopy', bulge=0., depth=.010, trim='panelblack', inner='cockpit'):
    """rounded pane in a rectangular opening of the skin: skin up to the edge, rubber, glass, frame inside"""
    a, b = P.loop(1.), P.loop(.985, -depth); band(g, [P.outer(), a], mat); band(g, [a, P.loop(1., -.004), P.loop(.982, -.005)], trim); disc(g, P, glass, -.006, .985, 7, bulge); band(g, [P.loop(.985, -.012), P.loop(1.03, -.045)], inner)
def sheet(g, G, t, mo, mi, me=None):
    """curved plate: grid [aft][up] of the outer side, thickness, materials outside, inside, edges"""
    P = Patch(G); O = P.G; I = O-P.N*t; A, B = O.shape[:2]; f = [(j*B+c, (j+1)*B+c, (j+1)*B+c+1, j*B+c+1) for j in range(A-1) for c in range(B-1)]; W = lambda M: [tuple(p) for r in M for p in r]
    g.add(W(O), f, mo); g.add(W(I), [q[::-1] for q in f], mi); r = [(j, 0) for j in range(A)]+[(A-1, c) for c in range(1, B)]+[(j, B-1) for j in range(A-2, -1, -1)]+[(0, c) for c in range(B-2, 0, -1)]
    band(g, [[tuple(I[k]) for k in r], [tuple(O[k]) for k in r]], me or mo)
def rod(g, a, b, r, r2=None, n=12, mat='acwhite'): g.cyl(V(*a), V(*b), r, r2, n=n, mat=mat)
def pipe(g, P, r=.007, mat='rubber', n=6, k=5): g.tube(curve([V(*p) for p in P], k), r, n, mat)
def plate(g, P, d, mat, mid=True):
    """flat polygon plate: 3-d corners and thickness vector"""
    d = Vector(d); P = [Vector(p) for p in P]; o = -d/2 if mid else Vector(); c = (P[1]-P[0]).cross(P[2]-P[1]).dot(d) > 0; g.loft([[tuple(p+o) for p in (P if c else P[::-1])], [tuple(p+o+d) for p in (P if c else P[::-1])]], mat)
def wheel(g, *a):
    """wheel of aircraft.py, rims in clean aircraft paint"""
    k = len(g.m); aircraft.wheel(g, *a); g.m[k:] = ['acwhite' if m == 'white' else m for m in g.m[k:]]
def eye(g, c, r, w, ax, mat='steel', n=14):
    """ring, axis ax"""
    u = Vector(ax).normalized(); a = u.orthogonal().normalized(); b = u.cross(a); c = Vector(c); P = [c+a*r*math.cos(TAU*i/n)+b*r*math.sin(TAU*i/n) for i in range(n+1)]; g.tube([tuple(p) for p in P], w, 6, mat, False)
def bolts(g, c, r, k, ax, d=.007, h=.008, mat='fitting'):
    """circle of bolt heads on a face with normal ax"""
    u = Vector(ax).normalized(); a = u.orthogonal().normalized(); b = u.cross(a); c = Vector(c); [g.cyl(tuple(p), tuple(p+u*h), d, n=6, mat=mat) for p in [c+a*r*math.cos(TAU*i/k)+b*r*math.sin(TAU*i/k) for i in range(k)]]
# lifting surfaces: stations (span y, z, leading edge s, trailing edge s, doubled thickness as in aircraft.py)
def cutst(st, y):
    for a, b in zip(st, st[1:]):
        if a[0] <= y <= b[0]: return lerp(a, b, (y-a[0])/(b[0]-a[0]))
def spanst(st, a, b, n=0):
    k = {round(a, 4): cutst(st, a), round(b, 4): cutst(st, b)}; k.update({s[0]: s for s in st if a+.02 < s[0] < b-.02}); k.update({round(y, 4): cutst(st, y) for y in [a+(b-a)*i/(n+1) for i in range(1, n+1)]}); return [k[y] for y in sorted(k)]
def fpt(q, c, up, dz=0.): y, z, le, te, t = q; return (-(le+c*(te-le)), y, z+up*foil(c)*t/2+dz)
def frac(q, s): return (s-q[2])/(q[3]-q[2])
def slab(g, st, mat, c0=0., c1=1., n=9, caps=(True, True), nose=0., thin=0.):
    """closed slice of a wing between chord fractions (a number, a function of the station, or ('s', value) for a fixed place along the fuselage); nose: rounded front of a flap, as a fraction of the chord; thin: lowered upper side there"""
    f = lambda c, q: c(q) if callable(c) else frac(q, c[1]) if isinstance(c, tuple) else c; L = []
    for q in st:
        a, b = f(c0, q), f(c1, q); cs = [a+(b-a)*(1-math.cos(math.pi*i/n))/2 for i in range(n+1)] if a <= 0 else [a+nose+(b-a-nose)*i/n for i in range(n+1)]; e = [thin*(b-c)/(b-a) for c in cs]; up = [fpt(q, c, 1, -k) for c, k in zip(cs[::-1], e[::-1])]; lo = [fpt(q, c, -1, k*.2) for c, k in zip(cs, e)]
        if nose: A, B = np.array(up[-1]), np.array(lo[0]); m = (A+B)/2; h = (A-B)/2; w = nose*(q[3]-q[2]); mid = [tuple(m+h*math.cos(t)+np.array([w*math.sin(t), 0, 0])) for t in [math.pi*i/7 for i in range(1, 7)]]; r = up+mid+lo[:-1]
        else: r = up+(lo[1:-1] if a <= 0 else lo[:-1])
        L.append(r)
    g.loft(L, mat, *caps)

# ------------------------------------------------------------------ E-2D: skin layout and shape
ARM = (4.95, 11.3); W_ = (6.8, 10.7)
sk.layout('e2d', 265, [[('L', 0, 17.7, .6, 3.1), ('nl-', *ARM, 1.2, 3.25), ('nl+', *ARM, 1.2, 3.25)], [('R', 0, 17.7, .6, 3.1), ('nr-', *ARM, 1.2, 3.25), ('nr+', *ARM, 1.2, 3.25)], [('T', 0, 17.7, -1.06, 1.06), ('nlt+', *ARM, 2.8, 3.94), ('nlt-', *ARM, 2.8, 3.94)], [('B', 0, 17.7, -1.06, 1.06), ('nrt+', *ARM, -3.94, -2.8), ('nrt-', *ARM, -3.94, -2.8)],
    [('TL', *W_, 1.06, 12.4), ('TR', *W_, -12.4, -1.06), ('BL', *W_, 1.06, 12.4), ('BR', *W_, -12.4, -1.06), ('dm+', 6.54, 13.94, -3.7, 3.7), ('dm-', 6.54, 13.94, -3.7, 3.7)],
    [('ht+', 15.8, 17.65, 0, 4.1), ('ht-', 15.8, 17.65, 0, 4.1), *[(k+q, 15.4, 17.6, -2., 1.4) for k in ('fl', 'fr') for q in '-+'], *[(k+q, 15.85, 17.6, 0, 1.65) for k in ('il', 'ir') for q in '-+'], ('bl+', -.35, .35, .3, 2.1), ('bl-', -.35, .35, .3, 2.1)],
    [(k+q, a, b, c, d) for k, a, b, c, d in (('ms', 9.1, 12.7, 2.4, 4.8), ('sc', 4.9, 7.0, 2.7, 3.4), ('cd', 5.9, 7.4, 1.1, 2.2)) for q in '-+']])
def box(name, *side, turn=()):
    """projection for a unique skin; parts in the listed views are painted from the side (picture shows s, z) and, where they face up or down, from above; turn = views drawn with the span to the right"""
    V = sk.VIEWS[name]['v']
    def f(r, n, v, c):
        r, n, c, v = r.copy(), n.copy(), c.copy(), v.astype('U8')
        for q in side:
            k = v == q; t = k & (np.abs(n[:, 2]) > np.abs(n[:, 1])*1.3) if q+'t+' in V else k & False; v[t] = q+'t'; k &= ~t
            for a in (r, n, c): a[k] = np.stack([a[k][:, 0], a[k][:, 2], -a[k][:, 1]], 1)
        for q in turn:
            for a in (r, n, c): k = v == q; a[k] = np.stack([-a[k][:, 1], a[k][:, 0], a[k][:, 2]], 1)
        if 'TL' not in V: k = v == ''; r[k, 0] = np.clip(r[k, 0], .01-V['T'][3], -.01-V['T'][2]); k &= np.abs(n[:, 1]) <= np.abs(n[:, 2]); r[k, 1] = np.clip(r[k, 1], V['T'][4]+.01, V['T'][5]-.01)         # what stands out further takes the paint of the edge
        return sk.uv(name, 0., r, n, v, c)
    return f
if bpy: meshkit.PROJ[HAWK] = box('e2d', 'nl', 'nr', 'ms', 'sc', 'cd')
# station, half width, height of the widest place, top, bottom, exponents above and below; the nose runs on under the windscreen
NOSE = [(0, .02, 1.70, 1.715, 1.685, 2, 2), (.02, .155, 1.70, 1.80, 1.605, 2, 2), (.06, .255, 1.70, 1.875, 1.54, 2, 2.05), (.17, .39, 1.72, 1.985, 1.515, 2.05, 2.1), (.34, .50, 1.715, 2.10, 1.41, 2.15, 2.1), (.5, .575, 1.71, 2.19, 1.34, 2.2, 2.1), (.75, .665, 1.705, 2.28, 1.235, 2.3, 2.1), (1., .745, 1.70, 2.35, 1.14, 2.42, 2.15), (1.32, .82, 1.71, 2.445, 1.05, 2.6, 2.2), (1.455, .845, 1.72, 2.485, 1.03, 2.68, 2.2), (1.65, .875, 1.725, 2.62, 1.005, 2.75, 2.2), (1.85, .905, 1.73, 2.75, .985, 4.35, 2.2)]
HULL = [(1.75, .89, 1.725, 2.93, .995, 3.5, 2.2), (1.85, .905, 1.73, 2.965, .985, 3.5, 2.2), (2.11, .92, 1.74, 3.04, .955, 3.5, 2.2), (2.4, .933, 1.75, 3.07, .93, 3.5, 2.2), (2.96, .957, 1.755, 3.065, .925, 3.45, 2.2), (3.29, .97, 1.76, 3.015, .895, 3.2, 2.2), (3.61, .98, 1.76, 2.97, .88, 2.9, 2.2), (3.94, .99, 1.76, 2.92, .865, 2.6, 2.2), (4.27, .998, 1.76, 2.89, .85, 2.4, 2.2), (5., 1.008, 1.76, 2.865, .835, 2.25, 2.2), (5.6, 1.01, 1.76, 2.85, .82, 2.2, 2.2), (7., 1.01, 1.76, 2.80, .79, 2.2, 2.2), (9., 1.01, 1.755, 2.74, .75, 2.2, 2.2), (10.75, 1.01, 1.75, 2.68, .72, 2.2, 2.2), (12., 1.01, 1.75, 2.65, .71, 2.2, 2.2), (13., 1., 1.75, 2.61, .76, 2.2, 2.2), (13.5, .985, 1.76, 2.59, .806, 2.2, 2.2), (14., .96, 1.78, 2.57, .86, 2.2, 2.2), (14.5, .90, 1.80, 2.57, .944, 2.2, 2.2), (14.9, .84, 1.83, 2.62, 1.01, 2.2, 2.2), (15.3, .78, 1.88, 2.74, 1.10, 2.25, 2.2), (16., .62, 2.05, 2.80, 1.42, 2.4, 2.2), (16.7, .45, 2.25, 2.84, 1.72, 2.6, 2.3), (17.3, .22, 2.42, 2.86, 1.95, 2.8, 2.5), (17.55, .06, 2.46, 2.86, 2.05, 3, 3)]
POST = 1.85; FOLD = 4.05; HP = (9.35, FOLD, 2.80); PY, PZ = 3.37, 2.74                  # corner post at the sill, fold line, fold hinge, propeller axis
WING = [(0, 2.95, 6.90, 10.65, 1.), (1., 2.96, 6.93, 10.60, 1.), (2.9, 2.99, 7.21, 10.46, .92), (4.05, 3.01, 7.38, 10.37, .86), (7.07, 3.07, 7.80, 10.15, .64), (9.5, 3.13, 8.12, 10.01, .49), (11.86, 3.18, 8.40, 9.85, .35), (12.12, 3.19, 8.50, 9.80, .26), (12.28, 3.195, 8.72, 9.66, .08)]
NAC = [(5.08, .47, 2.70, 3.17, 1.60, 2.05, 4.), (5.3, .485, 2.70, 3.185, 1.55, 2.05, 4.), (5.7, .495, 2.70, 3.19, 1.43, 2.1, 3.8), (6.2, .50, 2.68, 3.18, 1.33, 2.2, 3.4), (6.8, .50, 2.60, 3.17, 1.27, 2.4, 3.), (7.35, .50, 2.55, 3.16, 1.27, 2.6, 2.8), (8., .485, 2.5, 3.12, 1.33, 2.6, 2.6), (8.7, .46, 2.45, 3.05, 1.50, 2.6, 2.4), (9.15, .42, 2.45, 3., 1.68, 2.6, 2.3), (9.5, .37, 2.45, 2.98, 1.83, 2.6, 2.2)]
DOME = (10.24, 5.21, 3.66)                                               # centre, height of the rim, radius
def cols(*b):
    """angles from break point to break point: a0, (a1, steps), (a2, steps) ..."""
    out = [b[0]]
    for a, n in b[1:]: out += [out[-1]+(a-out[-1])*(i+1)/n for i in range(n)]
    return out
def sill(s):
    """angle of the longitudinal seam under the cabin windows"""
    return at_z(HULL, 6.5, 2.42) if s > 6.5 else at_z(HULL, s, 2.34-.05*ss(1.85, 1.96, s)+.13*ss(2.9, 5.2, s)) if s >= POST else 33+(at_z(NOSE, POST, 2.34)-33)*ss(0, POST, s)
def hawk_body(g, fine):
    n = (3, 5, 5, 2, 3) if fine else (1, 2, 2, 1, 1); kh, ka, kb = (6, 4, 8) if fine else (2, 1, 3); ds = .16 if fine else .55; mat = HAWK
    low = lambda s: cols(-90, (-75.5, n[0]), (-40.6, n[1]), (-8+13*ss(3, 5.3, s), n[2]), (4+17.6*ss(3, 5.3, s), n[3]), (sill(s), n[4])); c0, c1, c2, c3, c4 = np.cumsum(n)
    top = lambda s: cols(sill(s), (at_z(HULL, s, 2.785) if s < 3 else 45+17*ss(3, 4.5, s), kh), (58.2+12*ss(2.8, 4.5, s), ka), (90, kb))
    S0 = [0, .007, .02, .04, .06, .085, .115, .14, .17, .23, .29, .34, .42, .5, .62, .75, .87, 1., 1.14, 1.3, 1.455, 1.6, 1.73, 1.81] if fine else [0, .02, .06, .17, .34, .6, 1., 1.14, 1.455]
    keep = [POST, 1.96, 2.24, 2.74, 3.09, 5.35, 6.15, 10.21, 10.47, 11.17, 11.43, *([2.06, 2.15, 2.33, 2.42, 2.52, 2.63] if fine else []), 17.3, 17.45, 17.55]; S1 = sorted(set(keep) | {round(s, 3) for s in np.arange(3.2, 17.3, ds) if min(abs(s-k) for k in keep) > ds*.35} | ({2.9, 15.1, 15.3, 14.9} if fine else set()))
    P = lambda s, a, T=None: (lambda q: V(s, *q))(spt(T or (NOSE if s < POST else HULL), s, a)); L = [[P(s, a) for a in low(s)] for s in S0+S1]; A = S0+S1
    bay = lambda j, c: 1.14-1e-6 <= A[j] < 3.09-1e-6 and c < c0; dr = lambda j, c, q: q > 0 and 5.35-1e-6 <= A[j] < 6.15-1e-6 and c >= c1; wn = lambda j, c: c2 <= c < c3 and (abs(A[j]-10.21) < 1e-6 or abs(A[j+1]-10.47) < 1e-6 or abs(A[j]-11.17) < 1e-6 or abs(A[j+1]-11.43) < 1e-6)
    # nose above the sill, its last row is the foot of the windscreen
    m = [(0, 0)]; BA = P(POST, sill(POST)); e_ = lambda c: POST-.2*c/ka if c <= ka else 1.65-.195*(1-(half_y(c)/.66))
    a_ = lambda s: cols(sill(s) if s < POST else at_z(NOSE, POST, 2.34), (60-8.6*ss(0, 1.65, s), ka), (90, kb)); half_y = lambda c: spt(NOSE, 1.6, a_(1.6)[c])[0]*.66/spt(NOSE, 1.6, a_(1.6)[ka])[0]
    N = []
    for s in S0+[POST]:
        f = ss(.45, POST, s) if s < POST else 1.; r = []
        for c in range(ka+kb+1): t = s+(e_(c)-POST)*f; r.append(P(t, a_(min(s, 1.8499))[c], NOSE))
        r[0] = BA if s == POST else L[A.index(s)][-1]; N.append(r)
    # cabin above the sill; its first row is the corner post and the head of the windscreen
    D = [.30*i/kh for i in range(kh)]+[.30-.235*i/ka for i in range(ka)]+[.065-.165*i/kb for i in range(kb+1)]; C = [[P(s+d*max(0, 1-(s-POST)/(2.74-POST)), top(s+d*max(0, 1-(s-POST)/(2.74-POST)))[c], HULL) for c, d in enumerate(D)] for s in S1]
    for r, s in zip(C, S1): r[0] = L[A.index(s)][-1]
    j0, j1, h0 = S1.index(1.96), S1.index(2.74), S1.index(2.24); side = lambda j, c: j0 <= j < j1 and c < kh; roof = lambda j, c: h0 <= j < j1 and kh+ka <= c < kh+ka+kb-(2 if fine else 1)
    shell(g, [L, N, C], mat, lambda k, j, c, q: (bay(j, c) or dr(j, c, q) or wn(j, c)) if k == 0 else (side(j, c) or roof(j, c)) if k == 2 else False)
    BO, TO, BC, TC = N[-1][ka], C[0][kh+ka], N[-1][-1], C[0][-1]; mix = lambda B, T, Lf, Rt: [[tuple((1-v)*np.array(B[i])+v*np.array(T[i])+(1-u)*np.array(Lf[j])+u*np.array(Rt[j])-((1-u)*(1-v)*np.array(B[0])+u*(1-v)*np.array(B[-1])+(1-u)*v*np.array(T[0])+u*v*np.array(T[-1]))) for j in range(kh+1) for v in [j/kh]] for i in range(len(B)) for u in [i/(len(B)-1)]]
    ed = lambda a, b: [lerp(a, b, j/kh) for j in range(kh+1)]; F = mix(N[-1][ka:][::-1], C[0][kh+ka:][::-1], ed(BC, TC), ed(BO, TO)); Q = mix(N[-1][:ka+1][::-1], C[0][kh:kh+ka+1][::-1], ed(BO, TO), C[0][:kh+1]); a, b = S1.index(1.96), S1.index(2.74)
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            window(g, Patch(F, ((.055, 2.515), (.62, 2.455), (.60, 2.80), (.055, 2.82)), 'yz', rho=(.10, .13)), mat, 'canopy'); window(g, Patch(Q, ((.20, .10), (.80, .07), (.80, .91), (.22, .93)), rho=(.22, .10)), mat, 'canopy')
            window(g, Patch([r[:kh+1] for r in C[j0:j1+1]], ((1.985, 2.325), (2.69, 2.325), (2.69, 2.745), (2.215, 2.76)), 'xz', rho=(.16, .26)), mat, 'canopy', bulge=.085)
            window(g, Patch([r[kh+ka:kh+ka+kb-(2 if fine else 1)+1] for r in C[h0:j1+1]], ((2.29, .585), (2.70, .585), (2.70, .27), (2.29, .27)), 'xy', rho=.28), mat, 'canopy')
            for s in (10.21, 11.17): j = A.index(s); k = next(i for i in range(j, len(A)) if abs(A[i]-s-.26) < 1e-6); window(g, Patch([r[c2:c3+1] for r in L[j:k+1]], ((s+.005, 1.875), (s+.255, 1.875), (s+.255, 2.125), (s+.005, 2.125)), 'xz', rho=1.), mat, 'canopy')
    return dict(A=A, L=L, n=(c0, c1, c2, c3, c4), door=[r[c1:] for r in L[A.index(5.35):A.index(6.15)+1]], bay=[r[:c0+1] for r in L[A.index(1.14):A.index(3.09)+1]],
        inner=[[r[c1:] for r, s in zip(L, A) if 1.29 < s < 3.1], [r for r, s in zip(N, S0+[POST]) if s > 1.29], [r for r, s in zip(C, S1) if s < 3.1]], skip=lambda k, j, c, q: k == 2 and (side(j, c) or roof(j, c)))

# ------------------------------------------------------------------ E-2D: wings, engines, tail, dish
def rg(s, w, zm, zt, zb, nt=2., nb=2., yc=0., n=28): return aircraft.ring(-s, w, zm, zt, zb, nt, nb, yc, n)
def tubes(g, T, mat, n=28, k=1, c0=False, c1=False):
    """body of superellipse rings: rows of (s, half width, zm, top, bottom[, nt, nb, yc]), smoothed in k steps"""
    S = [T[0][0]]+[a[0]+(b[0]-a[0])*(i+1)/k for a, b in zip(T, T[1:]) for i in range(k)]; g.loft([rg(s, *tab(T, s), n=n) if k > 1 else rg(*r, n=n) for s, r in zip(S, T if k == 1 else S)], mat, c0, c1)
def bar(g, a, b, w, t, mat, n=12, w1=None):
    """streamlined strut, w = depth along the flight direction, t = thickness"""
    a, b = Vector(a), Vector(b); d = (b-a).normalized(); u = Vector((1, 0, 0)); u = (u-d*u.dot(d)).normalized(); v = d.cross(u); g.loft([[tuple(c+u*math.cos(TAU*i/n)*k/2+v*math.sin(TAU*i/n)*t/2) for i in range(n)] for c, k in ((a, w), (b, w1 or w))], mat)
def tailrow(g, st, c, mat, eps=.0025, m=7):
    """closing spar seen in the gap ahead of a flap"""
    v = []
    for q in st: k = frac(q, c[1]) if isinstance(c, tuple) else c; a, b = fpt(q, k+.004, 1), fpt(q, k+.004, -1); v += [a, b]
    g.add(v, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(st)-1)], mat)
def shroud(g, st, c0, c1, mat, m=3):
    """thin upper skin of the wing reaching over the nose of the flap"""
    sheet(g, [[fpt(q, c0+(c1-c0)*i/m, 1) for q in st] for i in range(m+1)], .006, mat, 'acred', mat)
def flap(g, name, st, c, ang, mat, low=True, gap=.012, nose=.05, red=True, n=8):
    """control surface or flap behind the chord station c, turning about a line at its lower (low) or middle nose; positive = trailing edge down (in rig(): negative about local y)"""
    f = lambda q: frac(q, c[1]) if isinstance(c, tuple) else c; a, b = st[0], st[-1]; H = [Vector(fpt(q, f(q)+nose*(0 if low else .9), -1 if low else 0)) for q in (a, b)]
    with hinge(g, name, H[0], H[1], -ang):
        s2 = [(q[0]+(.006 if i == 0 else -.006 if i == len(st)-1 else 0), *q[1:]) for i, q in enumerate(st)]; slab(g, s2, mat, lambda q: f(q)+gap/(q[3]-q[2]), n=n, nose=nose, thin=.013 if red else .0015)
        if red:                                                       # red paint where the flap slides out of the wing
            g.grid([[fpt(q, x, 1, .0015-.013*(1-x)/(1-f(q))) for x in (f(q)+gap/(q[3]-q[2])+nose, f(q)+nose+.035)] for q in s2], 'acred')
def hawk_wing(g, fold, fl, ail, fine):
    """centre wing, folding outer panels with flaps and ailerons, open fold joint"""
    n = 10 if fine else 6; C = .735; A = .76; ins = spanst(WING, 1.06, 2.92); out = spanst(WING, FOLD+.012, 7.05, 1); al = spanst(WING, 7.09, 11.84, 2 if fine else 0)
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            slab(g, spanst(WING, 0, 1.06), HAWK, n=n, caps=(False, True)); slab(g, ins, HAWK, 0, C, n); tailrow(g, ins, C, 'acred'); shroud(g, ins, C, .825, HAWK); flap(g, 'flapI.', ins, C, fl, HAWK, n=n)
            slab(g, spanst(WING, 2.92, 3.70), HAWK, n=n, caps=(True, False)); jt = spanst(WING, 3.70, FOLD); slab(g, jt, HAWK, 0, .66, n, caps=(False, False)); slab(g, jt, HAWK, .66, 1, n); joint(g, fine)
            with hinge(g, 'fold.', V(*HP), tuple(Vector(V(*HP))+Vector((-1, 1, 1))), 120*fold):
                slab(g, out, HAWK, 0, C, n, caps=(False, True)); tailrow(g, out, C, 'acred'); shroud(g, out, C, .825, HAWK); flap(g, 'flapO.', out, C, fl, HAWK, n=n); panel_rib(g, fine)
                slab(g, al, HAWK, 0, A, n); tailrow(g, al, A, 'panelblack'); flap(g, 'aileron.', al, A, ail*q, HAWK, low=False, gap=.008, nose=.045, red=False, n=n); slab(g, spanst(WING, 11.86, 12.28), HAWK, n=n)
                for y in (7.5, 9.0, 10.3, 11.4): k = cutst(WING, y); a, b = fpt(k, .60, -1), fpt(k, .86, -1); tubes(g, [(-a[0], .012, a[2]-.01, a[2]+.02, a[2]-.02, 2, 2, y), (-a[0]+.12, .03, a[2]-.03, a[2]+.02, a[2]-.085, 2, 2, y), (-b[0]-.10, .03, b[2]-.03, b[2]+.02, b[2]-.10, 2, 2, y), (-b[0]+.06, .008, b[2]-.02, b[2]+.01, b[2]-.04, 2, 2, y)], HAWK, 10, c0=True, c1=True)
                k = cutst(WING, 12.05); g.ball((-k[2]-.05, 12.10, k[1]), .055, 12, 'lampred' if q > 0 else 'lampgreen', sq=.8); g.ball((-9.80, 12.10, 3.19), .035, 12, 'glass')
                if fine:
                    for y in (8.2, 9.4, 10.6, 11.7): k = cutst(WING, y); p = fpt(k, 1, 1); rod(g, (-p[0]-.01, y, p[2]), (-p[0]+.16, y, p[2]+.02), .0045, .001, 5, 'panelblack')                       # static wicks
                    tie = cutst(WING, 9.3); p = fpt(tie, .35, -1); eye(g, (p[0], 9.3, p[2]-.012), .022, .006, (1, 0, 0))
            if fold > .98: a = Vector(V(16.05, 4.33, 1.86)); b = Vector(V(16.45, 4.12, 2.55)); g.cyl(a, b, .024, n=10, mat='acred'); g.cyl(a.lerp(b, .4), a.lerp(b, .6), .034, n=10, mat='fitting'); g.cyl(a, a+Vector((0, -.02, -.06)), .045, n=12, mat='acred')              # jury strut between folded tip and outer fin
def joint(g, fine):
    """open end of the centre wing at the fold: ribbed bay full of pipes, locking pins, actuators"""
    a, b = cutst(WING, 3.70), cutst(WING, FOLD); T = lambda q, c, u, d=.02: (lambda p: (p[0], p[1], p[2]-u*d))(fpt(q, c, u)); cs = [.045, .08, .14, .22, .32, .42, .52, .60, .655]; loop = lambda q, d: [T(q, c, 1, d) for c in cs]+[T(q, c, -1, d) for c in cs[::-1]]
    g.loft([loop(b, .022), loop(a, .022)], 'greylight', False, True); band(g, [[tuple(p) for p in loop(b, -.001)], [(p[0], p[1]+.012, p[2]) for p in loop(b, -.001)], [(p[0], p[1]+.012, p[2]) for p in loop(b, .02)], loop(b, .022)], 'rubber')
    at = lambda c, u, y=3.72: (lambda k: (-(k[2]+c*(k[3]-k[2])), y, k[1]+u*foil(c)*k[4]/2))(cutst(WING, y))
    for c in (.10, .20, .31, .43, .55): p, r = at(c, .82), at(c, -.82); g.box(p[0]-.012, p[0]+.012, 3.70, 3.80, r[2], p[2], 'greylight')
    if not fine: return
    rnd = random.Random(5)
    for k in range(13): u = -.72+1.44*k/12; g.tube(curve([at(.09+.02*(k % 3), u*.7, 3.86+.012*(k % 4)), at(.25, u*.8, 3.85+.02*(k % 3)), at(.40, u*.75+rnd.uniform(-.1, .1), 3.87), at(.60, u*.6, 3.90+.01*(k % 3))], 4), rnd.choice((.007, .009, .012)), 6, rnd.choice(('fitting', 'greylight', 'steel')))
    for k in range(9): c = .12+.055*k; u = rnd.uniform(-.6, .6); g.tube(curve([at(c, u, 3.80), at(c+.01, u, 3.93), at(c+.05, u+.25, 3.95), at(c+.06, u+.3, 3.80)], 4), .008, 6, 'greylight')
    for c, u, r, L in ((.085, .30, .045, .22), (.10, -.35, .045, .24), (.42, .45, .055, .26), (.40, -.50, .055, .30), (.24, 0, .035, .18), (.52, .1, .04, .2)): p = at(c, u, 3.9); g.cyl((p[0]+L/2, p[1], p[2]), (p[0]-L/2, p[1], p[2]), r, n=16, mat='greylight'); g.cyl((p[0]+L/2+.03, p[1], p[2]), (p[0]-L/2-.03, p[1], p[2]), r*.7, n=14, mat='fitting'); bolts(g, (p[0]+L/2, p[1], p[2]), r*.84, 6, (1, 0, 0), .006)
    for c, u in ((.055, .3), (.06, -.45), (.62, .5), (.63, -.35)): p = at(c, u, 3.72); g.cyl(p, (p[0], FOLD-.01, p[2]), .036, n=18, mat='acwhite'); g.cyl((p[0], FOLD-.09, p[2]), (p[0], FOLD+.005, p[2]), .024, n=16, mat='chrome')                  # locks
    p = at(.36, .1, 3.9); g.box(p[0]-.05, p[0]+.05, 3.84, 3.95, p[2]-.05, p[2]+.05, 'greylight'); a, b = at(.30, -.55, 3.92), at(.63, .55, 3.92); g.cyl(a, b, .018, n=10, mat='acwhite')
def panel_rib(g, fine):
    """white closing rib of the folding panel: rivets, stiffeners, pipes, lock lugs, fold actuator"""
    y = FOLD+.03; k = cutst(WING, y); cs = [.012, .04, .08, .14, .22, .32, .42, .52, .62, .70, .733]; pt = lambda c, u, d=0.: (-(k[2]+c*(k[3]-k[2])), y-d, k[1]+u*foil(c)*k[4]/2); g.add([pt(c, .985) for c in cs]+[pt(c, -.985) for c in cs[::-1]], [tuple(range(2*len(cs)))], 'acwhite')
    if not fine: return
    for c in cs[1:-1]:
        for i in range(7): g.cyl(pt(c, -.8+1.6*i/6), pt(c, -.8+1.6*i/6, .004), .0045, n=5, mat='fitting', cap=True)
    for c in (.18, .30, .47, .58): a, b = pt(c, .9), pt(c, -.9); g.box(a[0]-.010, a[0]+.010, y-.022, y, b[2], a[2], 'acwhite')
    for i in range(4): u = -.45+.3*i; g.tube(curve([pt(.66, u*1.1, .03), pt(.50, u, .035), pt(.34, u*.9+.1, .035), pt(.16, u*.7, .03), pt(.12, u*.7, 0)], 4), .008, 6, 'steel')
    for c, u in ((.055, .3), (.06, -.45), (.62, .5), (.63, -.35)): a = pt(c, u); g.cyl(a, pt(c, u, .025), .05, n=18, mat='acwhite'); g.cyl(pt(c, u, .02), pt(c, u, .028), .03, n=16, mat='panelblack')
    h = Vector(V(*HP)); g.cyl(h+Vector((.06, .02, .05)), h+Vector((.46, .10, .14)), .05, .042, 18, 'panelblack'); g.cyl(h+Vector((.02, .0, .03)), h+Vector((.40, .06, .11)), .024, n=16, mat='chrome'); d = Vector((-1, 1, 1)).normalized(); g.cyl(h-d*.10, h+d*.10, .055, n=20, mat='acwhite'); g.cyl(h-d*.13, h+d*.13, .028, n=16, mat='fitting')
def nac_row(s, c1, lean=0., d=0., n=(5, 12)):
    """half section of an engine pod in its own frame, bottom to top"""
    a1 = at_z(NAC, min(s, 8.72), 1.69) if c1 else -30; A = cols(-90, (a1, n[0]), (90, n[1])); P = [spt(NAC, s, a) for a in A]; L = [.24*ss(2.35, 1.6, z)*lean for y, z in P]; P = [spt(NAC, s+l, a) for a, l in zip(A, L)]; Q = np.array(P)
    if d: t = np.gradient(Q, axis=0); t[0], t[-1] = (1, 0), (-1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); Q = Q-d*np.stack([t[:, 1], -t[:, 0]], 1); Q[0, 0] = Q[-1, 0] = 0
    return [V(s+l, max(0., y), z) for (y, z), l in zip(Q.tolist(), L)]
def nacelle(g, q, gear, fine):
    """engine pod with intake, oil cooler, exhaust and the bay of the main wheels; local y = 0 on its axis"""
    n = (6, 14) if fine else (3, 6); S = [5.26, 5.4, 5.55, 5.7, 5.9, 6.1, 6.27, 6.5, 6.75, 7.0, 7.2, 7.35, 7.6, 7.85, 8.1, 8.4, 8.72, 8.95, 9.2, 9.48] if fine else [5.3, 5.7, 6.27, 7.35, 8.0, 8.72, 9.2, 9.48]; W = lambda s: max(0., 1-(s-5.08)/.9)
    A = [(5.08, .075), (5.092, .035), (5.12, .010), (5.17, 0)] if fine else [(5.08, .05), (5.15, 0)]; rows = [nac_row(s, 1, W(s), d, n) for s, d in A]+[nac_row(s, 1, W(s), 0, n) for s in S]; k0 = len(A)+S.index(6.27); k1 = len(A)+S.index(8.72); km = len(A)+S.index(7.35)
    shell(g, [rows], HAWK, lambda _, j, c, s: k0 <= j < k1 and c < n[0]); r = rows[0]; g.add(r+[(x, -y, z) for x, y, z in r[1:-1]][::-1], [tuple(range(2*len(r)-2))[::-1]], HAWK)
    r = nac_row(9.48, 1, 0, .035, n); e = [(x-.004, y, z) for x, y, z in r]; shell(g, [[rows[-1], e]], HAWK); g.add(e+[(x, -y, z) for x, y, z in e[1:-1]][::-1], [tuple(range(2*len(e)-2))], 'acframe')
    N = 40 if fine else 18; I = lambda L, yz=(0, 1.96), sq=1., e=2.: [rg(s, r, yz[1], yz[1]+r*sq, yz[1]-r*sq, e, e, 0, N) for s, r in L]                                # intake: lip, duct, compressor face
    g.loft(I([(5.85, .47), (5.6, .445), (5.42, .40), (5.30, .345), (5.225, .295), (5.198, .270)]), HAWK, False, False); g.loft(I([(5.198, .270), (5.190, .256), (5.197, .243), (5.215, .234), (5.26, .228)]), 'fitting', False, False); g.loft(I([(5.26, .228), (5.5, .225), (5.9, .235)]), 'intake', False, False); g.loft(I([(5.9, .235), (5.91, .10), (5.80, .004)]), 'dark', False, False)
    if fine: [plate(g, [V(5.86, math.cos(a)*.09, 1.96+math.sin(a)*.09), V(5.86, math.cos(a+.10)*.225, 1.96+math.sin(a+.10)*.225), V(5.89, math.cos(a+.22)*.225, 1.96+math.sin(a+.22)*.225), V(5.89, math.cos(a+.2)*.09, 1.96+math.sin(a+.2)*.09)], (-.006, 0, 0), 'steel') for a in [TAU*i/18 for i in range(18)]]
    g.loft(I([(5.75, .34), (5.5, .30), (5.38, .262), (5.335, .235)], (0, 1.575), .46, 2.6), HAWK, False, False); g.loft(I([(5.335, .235), (5.33, .222), (5.345, .208), (5.40, .20), (5.60, .20)], (0, 1.575), .42, 2.8), 'panelblack', False, False); g.loft(I([(5.56, .21)], (0, 1.575), .42, 2.8)+I([(5.57, .21)], (0, 1.575), .42, 2.8), 'grate', True, True)
    for s0, s1, r in ((9.30, 9.62, .315), (9.62, 9.30, .295)): g.loft([rg(s, r, 2.17, 2.17+r*1.08, 2.17-r*1.02, 2.2, 2.2, 0, N) for s in (s0, s1)], 'nozzle' if s0 < s1 else 'dark', False, s0 > s1)
    g.loft([rg(9.62, a, 2.17, 2.17+a*1.08, 2.17-a*1.02, 2.2, 2.2, 0, N) for a in (.315, .295)], 'nozzle', False, False)
    tubes(g, [(8.9, .40, 2.75, 3.02, 2.49, 2.3, 2.3), (9.6, .37, 2.74, 2.98, 2.49, 2.3, 2.3), (10.2, .31, 2.71, 2.94, 2.47, 2.2, 2.2), (10.7, .20, 2.64, 2.83, 2.46, 2., 2.), (11.02, .10, 2.57, 2.68, 2.46, 2, 2), (11.2, .015, 2.53, 2.545, 2.515, 2, 2)], HAWK, 32 if fine else 14, 3 if fine else 1, c1=True)
    # wheel bay and its doors: closed they complete the skin, open they hang from the edges at z = 1.69
    B = [nac_row(s, 1, 0, .045, (2, 6))[2:7] for s in (6.29, 7.5, 8.70)]; shell(g, [[[*r, V(-r[0][0], .25, 2.42), V(-r[0][0], 0, 2.44)] for r in B]], 'acwhite')
    for s in (6.29, 8.70): r = nac_row(s, 1, 0, .045, (2, 6))[2:7]; r = [*r, V(s, 0, 2.44)]; g.add(r+[(x, -y, z) for x, y, z in r[:-1]][::-1], [tuple(range(2*len(r)-1))[::1 if s > 7 else -1]], 'acwhite')
    if fine:
        for s in (6.62, 6.95, 7.28, 7.62, 7.96, 8.30, 8.55): a = nac_row(s, 1, 0, .047, (2, 6))[2:7]; b = nac_row(s, 1, 0, .115, (2, 6))[2:7]; shell(g, [[a, b], [b, [(x-.012, y, z) for x, y, z in b]]], 'acwhite')
        for k in range(8): p = -1 if k % 2 else 1; z = 1.78+.07*k; pipe(g, [(6.32, p*(.36-.01*k), z), (7.0, p*(.365-.012*k), z+.03), (7.7, p*(.35-.012*k), z), (8.6, p*(.30-.012*k), z+.05)], (.008, .012, .006, .010)[k % 4], ('fitting', 'rubber', 'steel', 'acyellow')[k % 4], 6, 4)
        for s, y, z, d in ((6.7, .30, 2.05, (.26, .12, .20)), (7.9, -.28, 2.10, (.30, .13, .24)), (6.6, -.30, 1.95, (.20, .10, .18))): g.cbox(V(s, y, z), d, 'panelblack'); bolts(g, V(s, y-math.copysign(d[1]/2, y), z), .05, 6, (0, -math.copysign(1, y), 0))
    for p in (1, -1):
        for i, (a, b, ang) in enumerate(((k0, km, 62), (km, k1, 58))):
            G = [r[:n[0]+1] for r in rows[a:b+1]]; h0, h1 = Vector(G[0][-1]), Vector(G[-1][-1])
            if i == 0: G = [[(x, y, z-.05*ss(6.45, 6.8, -x)*(1-c/n[0])**.5) for c, (x, y, z) in enumerate(r)] for r in G]                                                                     # bulge over the wheel
            with g.at(sc=(1, p, 1)), hinge(g, 'doorM%s%s%d' % ('LR'[q < 0], 'oi'[p < 0], i+1), h1, h0, ang*gear):
                sheet(g, G, .022, HAWK, 'acwhite', 'acred' if i == 0 else 'acwhite')
                if fine:
                    for c in (1, 3, 5): g.tube([tuple(Vector(r[c])+Vector((0, -.015, .035))) for r in G], .012, 6, 'acwhite')
                    for r in G[1:-1]: g.tube([tuple(Vector(v)+Vector((0, -.012, .03))) for v in r[:-1]], .010, 5, 'acwhite')
                    m = Vector(G[len(G)//2][2])+Vector((0, 0, .03)); g.cyl(m, m+Vector((0, .02, .06)), .016, n=8, mat='fitting')
def tail_(g, elev, rud, fine):
    """tailplane, four fins, double-hinged rudders on three of them (the port inner fin has none)"""
    n = 8 if fine else 5; Z = lambda y: 2.75+.18*y; HT = [(0, Z(0), 15.86, 17.60, .40), (1., Z(1), 15.93, 17.60, .40), (3.86, Z(3.86), 16.15, 17.58, .34)]; H = .70
    for q in (1, -1):
        with g.view('ht'), g.at(sc=(1, q, 1), rest=False):            # both halves share their paint
            slab(g, HT, HAWK, 0, H, n, caps=(False, True)); tailrow(g, HT[1:], H, 'panelblack'); slab(g, [HT[0], cutst(HT, .55)], HAWK, H, 1, 4); flap(g, 'elev.', spanst(HT, .57, 3.80), H, elev, HAWK, low=False, gap=.008, nose=.05, red=False, n=n)
        FO = [(-1.97, 0, 16.36, 17.42, .06), (-1.92, 0, 16.32, 17.46, .13), (-1.75, 0, 16.26, 17.475, .19), (-.02, 0, 15.62, 17.52, .27), (1.0, 0, 16.10, 17.55, .20), (1.22, 0, 16.20, 17.55, .15), (1.32, 0, 16.30, 17.50, .10), (1.36, 0, 16.42, 17.40, .04)]
        FI = [(-.05, 0, 15.93, 17.55, .24), (1.2, 0, 16.32, 17.55, .17), (1.42, 0, 16.42, 17.53, .11), (1.52, 0, 16.58, 17.45, .04)]
        for view, st, y, lean, cut, rd in (('f', FO, 3.88, 10, ((-1.90, -.06), (.03, 1.24)), True), ('i', FI, 1.9, 8, ((.06, 1.40),), q < 0)):
            with g.at((0, q*y, Z(y)), rx=R(90+q*lean)), g.view(view+('l' if q > 0 else 'r')):
                c1, c2 = ('s', 16.66), ('s', 17.10)
                if not rd: slab(g, st, HAWK, n=n+2); continue
                slab(g, st, HAWK, 0, c1, n); g_ = [st[0][0]]+[v for c in cut for v in c]+[st[-1][0]]
                for a, b in zip(g_[::2], g_[1::2]): b-a > .005 and slab(g, spanst(st, a, b), HAWK, c1, 1, 5)
                for k, (a, b) in enumerate(cut):
                    s_ = spanst(st, a, b); tailrow(g, s_, c1, 'panelblack'); h = [Vector((-16.72, v, 0)) for v in (a, b)]
                    with hinge(g, 'rudder%s%d' % (view+'LR'[q < 0], k+1), h[0], h[1], rud):
                        slab(g, [(p[0], p[1], p[2], p[3], p[4]) for p in s_], HAWK, ('s', 16.67), ('s', 17.095), 5, nose=.02, thin=.001)
                        with hinge(g, 'rudtab%s%d' % (view+'LR'[q < 0], k+1), Vector((-17.12, a, 0)), Vector((-17.12, b, 0)), rud*.8): slab(g, s_, HAWK, ('s', 17.105), 1, 5, nose=.02, thin=.001)
                if view == 'f':
                    tubes(g, [(s, a, 0, b, -b, 2, 2) for s, a, b in ((15.32, .012, .012), (15.47, .016, .016), (15.50, .035, .03), (15.62, .08, .06), (16.0, .13, .10), (16.6, .14, .115), (17.1, .09, .08), (17.56, .02, .01))], HAWK, 20 if fine else 10, 2 if fine else 1, True, True)
                    for v in (-.95, .5): [g.cyl((-16.98, v, w*.02), (-17.26, v, w*.05), .013, n=6, mat='greylight') for w in (1, -1)]
                    if q < 0: g.cyl((-16.55, 1.33, 0), (-16.55, 1.42, 0), .035, n=12, mat='fitting'); g.ball((-16.55, 1.44, 0), .038, 14, 'lampred', sq=1.2)
MAST = [(3.27, 10.2, 10.55, .05), (3.31, 10.0, 10.85, .10), (3.39, 9.62, 11.45, .15), (3.46, 9.38, 11.80, .185), (3.54, 9.28, 12.14, .20), (3.64, 9.27, 12.14, .20), (3.74, 9.34, 12.05, .195), (3.86, 9.45, 11.93, .19), (3.98, 9.54, 11.86, .185), (4.12, 9.60, 11.82, .18), (4.45, 9.62, 11.80, .175), (4.72, 9.62, 11.80, .175), (4.80, 9.58, 11.84, .19), (4.86, 9.46, 11.96, .26), (4.92, 9.25, 12.15, .42)]
def dish(g, ang, fine):
    """rotating radar dish on its pylon"""
    s, z, r = DOME; k = 22 if fine else 9; N = 96 if fine else 40
    with g.view('ms'):
        L = lambda z_, a, b, w: (lambda P: [(-(a+c*(b-a)), w*foil(c)*2, z_) for c in P]+[(-(a+c*(b-a)), -w*foil(c)*2, z_) for c in P[::-1][1:-1]])([(1-math.cos(math.pi*i/14))/2 for i in range(15)]); g.loft([L(*m) for m in (MAST if fine else MAST[::2]+MAST[-1:])], HAWK, True, False)
        for q in (1, -1): bar(g, V(9.34, q*.08, 3.60), V(9.15, q*.46, 3.12), .15, .07, HAWK); bar(g, V(9.92, q*.10, 3.38), V(9.52, q*.58, 3.05), .19, .08, HAWK); bar(g, V(11.98, q*.10, 3.55), V(12.45, q*.64, 2.42), .21, .085, HAWK)
        bar(g, V(10.21, 0, 3.32), V(10.21, 0, 2.75), .15, .10, HAWK)
    g.box(-11.80, -9.62, -.177, .177, 4.735, 4.742, 'panelblack')
    with g.view('dm'), hinge(g, 'dome', V(s, 0, z), V(s, 0, z+1), ang):
        P = [(r*math.cos(t), z+.36*math.sin(t)) for t in [math.pi/2*(-1+2*i/(2*k)) for i in range(2*k+1)]]
        with g.at(V(s, 0, 0)): g.lathe(P, N, HAWK, False, False)
        fine and [g.cyl(V(s-2.6, y, z+.24), V(s-2.6, y, z+.30), .03, n=8, mat='panelblack') for y in (.5,)]
def scoop(g, fine):
    """cooling scoop on the back, lateral cooler of the starboard side"""
    N = 40 if fine else 18
    with g.view('sc'):
        T = [(4.985, .485, 3.08, 3.345, 2.84, 3.6, 3.6), (5.10, .505, 3.08, 3.37, 2.80, 3.4, 3.2), (5.6, .51, 3.06, 3.385, 2.70, 3.2, 3.), (6.2, .50, 3.03, 3.36, 2.66, 3.2, 3.), (6.7, .485, 3.0, 3.30, 2.6, 3.2, 3.), (7.3, .47, 2.98, 3.22, 2.6, 3., 3.), (8.2, .44, 2.95, 3.0, 2.6, 3, 3)]
        tubes(g, T, HAWK, N, 3 if fine else 1); q = lambda s, d, e=3.6: rg(s, .485-d, 3.08, 3.345-d, 2.84+d, e, e, 0, N); g.loft([q(4.985, 0), q(4.965, .015), q(4.962, .032), q(4.975, .048), q(5.03, .058), q(5.5, .06)], 'panelblack', False, False); g.loft([q(5.38, .058), q(5.39, .058)], 'grate')
        if fine:
            for k in range(9): g.box(-5.385, -5.36, -.41+.1*k, -.40+.1*k, 2.90, 3.28, 'fitting')
            for z in (2.98, 3.08, 3.18): g.box(-5.37, -5.355, -.42, .42, z-.006, z+.006, 'fitting')
    with g.view('cd'):                                                # avionics cooler
        c = lambda s, w, a, b, e=5.: rg(s, w, (a+b)/2, b, a, e, e, -1.20, 32 if fine else 16); g.loft([c(5.98, .20, 1.24, 2.02), c(6.03, .235, 1.20, 2.06), c(6.6, .25, 1.18, 2.08), c(7.2, .24, 1.22, 2.04), c(7.26, .215, 1.25, 2.01)], HAWK, False, False)
        for a, b, m in ((5.98, 6.35, -1), (7.26, 6.9, 1)): g.loft([c(a, .20 if m < 0 else .215, 1.24, 2.02), c(a-m*.015, .175, 1.275, 1.985), c(b, .17, 1.28, 1.98)], 'panelblack', False, True)
        for s, m in ((6.30, 1), (6.95, -1)):
            g.cyl(V(s, -1.20, 1.63), V(s-.03*m, -1.20, 1.63), .15, n=28, mat='steel'); g.cyl(V(s-.03*m, -1.20, 1.63), V(s-.05*m, -1.20, 1.63), .05, n=16, mat='fitting')
            if fine: [plate(g, [V(s-.04*m, -1.2+.04*math.cos(a), 1.63+.04*math.sin(a)), V(s-.04*m, -1.2+.14*math.cos(a), 1.63+.14*math.sin(a)), V(s-.04*m, -1.2+.14*math.cos(a+.4), 1.63+.14*math.sin(a+.4)), V(s-.04*m, -1.2+.04*math.cos(a+.8), 1.63+.04*math.sin(a+.8))], (.004, 0, 0), 'panelblack') for a in [TAU*i/9 for i in range(9)]]
    g.box(-7.1, -6.1, -1.04, -.90, 1.45, 1.80, HAWK)
BLADE = [(.30, .16, .150, 62, 0), (.42, .19, .100, 60, 0), (.55, .245, .062, 55, .010), (.75, .305, .040, 48, .022), (1.0, .335, .028, 41, .028), (1.25, .335, .021, 34, .010), (1.5, .305, .016, 28.5, -.045), (1.7, .265, .013, 25, -.115), (1.85, .225, .011, 23, -.185), (1.96, .185, .009, 21.5, -.245), (2.03, .13, .007, 21, -.295), (2.052, .055, .005, 21, -.325)]     # radius, chord, thickness, angle, sweep
def blade_(g, pitch, mat, fine):
    """one scimitar propeller blade along +z, thrust forward; pitch = blade angle at three quarters of the radius"""
    B = BLADE
    n = 10 if fine else 4; L = []; st = [(q, *tab(B, q)) for q in [B[0][0]]+[a[0]+(b[0]-a[0])*t for a, b in zip(B, B[1:]) for t in (.5, 1)]] if fine else B[::2]+B[-1:]
    U = []
    for r, c, t, tw, sw in st:
        a = R(90-(tw+pitch-26)); cs = [(1-math.cos(math.pi*i/n))/2 for i in range(n+1)]; P = [(.42-x, foil(x)*1.0) for x in cs[::-1]]+[(.42-x, -foil(x)*.55) for x in cs[1:-1]]
        U += [(u*c+sw, r, h*t) for u, h in P]; L.append([(math.cos(a)*(u*c+sw)+math.sin(a)*h*t*1.4, math.sin(a)*(u*c+sw)-math.cos(a)*h*t*1.4, r) for u, h in P])
    v0 = len(g.v); f0 = len(g.f); g.loft(L, mat, True, True)
    if g.r is not None:                                               # flat development on the skin: chord to the right, radius upwards
        for i, p in enumerate(U): g.r[v0+i] = p
        for i in range(f0, len(g.f)): g.w[i] = ('bl', 1)
def propeller(g, q, spin, pitch, fine):
    p = V(5., q*PY, PZ); N = 48 if fine else 20
    with hinge(g, 'prop'+'LR'[q < 0], p, (p[0]+1, p[1], p[2]), spin):
        with g.at(p, ry=math.pi/2): g.lathe([(.43, -.075), (.44, -.05), (.442, .10), (.436, .22), (.42, .34), (.385, .47), (.33, .60), (.255, .70), (.17, .765), (.09, .795), (.03, .803)], N, 'spinner', True, True); g.lathe([(.352, .546), (.346, .562), (.337, .575)], N, 'steel', False, False); g.cyl((0, 0, .80), (0, 0, .815), .035, n=16, mat='panelblack')
        for k in range(8):
            with g.at(p, rx=TAU*k/8*1), (hinge(g, 'blade%s%d' % ('LR'[q < 0], k+1), (0, 0, 0), (0, 0, 1), 0) if fine else g.at()):
                blade_(g, pitch, HAWK, fine); fine and g.cyl((0, 0, .36), (0, 0, .447), .092, n=20, mat='spinner')

# ------------------------------------------------------------------ parts both aircraft share
XR = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) if bpy else None                      # flat panels: x to the right, y forward, z up
def seat(g, p, frame='panelblack', cloth='gearolive'):
    """armoured flight-deck seat, p = hip point of the pilot"""
    with g.at(p):
        for e in (1, -1):
            for P in ([(.24, e*.235, -.20), (-.02, e*.235, -.13), (-.16, e*.235, 0), (-.25, e*.225, .55), (-.28, e*.13, .86)], [(.16, e*.18, -.43), (.10, e*.20, -.17)], [(-.20, e*.18, -.43), (-.17, e*.20, -.10)]): g.tube(curve(P, 4), .015, 8, frame)
            g.box(-.30, .30, e*.18-.018, e*.18+.018, -.46, -.43, 'fitting'); g.loft([[(x, e*(.235+d), z) for x, z in ((.18, -.16), (-.14, -.14), (-.27, .52), (-.17, .53), (-.02, .16), (.18, .02))] for d in (0, .012)], frame)          # floor rail, side armour
            for P in ([(-.215, e*.085, .60), (-.10, e*.10, .50), (-.03, e*.09, .22), (.02, e*.05, -.03)], [(-.12, e*.215, -.10), (.02, e*.16, -.03), (.05, e*.03, -.02)]): g.tube(curve(P, 4), .010, 4, 'strap')
        pad = lambda c, a, b, h, m: g.loft([[(c[0]+a*k*x, c[1]+b*k*y, c[2]+z) for x, y in ((1, .8), (.85, 1), (-.85, 1), (-1, .8), (-1, -.8), (-.85, -1), (.85, -1), (1, -.8))] for z, k in ((0, .97), (h*.35, 1), (h*.75, .98), (h, .88))], m)
        g.cbox((.02, 0, -.175), (.46, .46, .03), frame); pad((.03, 0, -.16), .23, .22, .085, cloth)
        with g.at((-.135, 0, -.10), ry=R(78)): pad((-.33, 0, -.075), .33, .205, .075, cloth); g.box(-.70, .02, -.225, .225, -.10, -.075, frame)
        with g.at((-.285, 0, .80), ry=R(82)): pad((0, 0, -.05), .10, .125, .085, frame)
        g.cyl((.045, 0, -.045), (.055, 0, -.015), .028, n=12, mat='fitting')
def torque(g, a, k, b, w, r=.014, mat='acwhite'):
    """scissor links a - knee - b, w = half widths at the three joints, all (s, z) in the plane of the leg"""
    for q in (1, -1):
        for (p0, w0), (p1, w1) in (((a, w[0]), (k, w[1])), ((k, w[1]), (b, w[2]))): g.cyl(V(p0[0], q*w0, p0[1]), V(p1[0], q*w1, p1[1]), r, r*.8, 8, mat)
    for p, h in ((a, w[0]), (k, w[1]), (b, w[2])): g.cyl(V(p[0], -h-.02, p[1]), V(p[0], h+.02, p[1]), r*1.15, n=10, mat='fitting')

# ------------------------------------------------------------------ E-2D: undercarriage, flight deck, door
def hawk_nose(g, down, lower, fine, bay):
    """twin-wheel nose leg with launch bar, holdback, steering unit and doors; retracts backwards"""
    n = 24 if fine else 10; A = Vector(V(1.46, 0, 1.29))
    with hinge(g, 'gearN', A, A+Vector((0, 1, 0)), 92*(1-down)):
        rod(g, (1.46, -.24, 1.29), (1.46, .24, 1.29), .035, n=14, mat='fitting'); rod(g, (1.46, 0, 1.33), (1.475, 0, .52), .068, n=n); rod(g, (1.475, 0, .52), (1.485, 0, .30), .046, n=n, mat='chrome')
        for z, h, r, m in ((1.16, .05, .080, 'acwhite'), (.98, .03, .076, 'fitting'), (.80, .10, .092, 'acwhite'), (.60, .07, .105, 'acwhite'), (.525, .05, .085, 'fitting')): rod(g, (1.468, 0, z), (1.468, 0, z-h), r, n=n, mat=m)
        g.loft([[V(s, q, z) for s, z in ((1.44, 1.22), (1.52, 1.22), (1.60, .80), (1.88, .64), (1.90, .56), (1.80, .53), (1.50, .60), (1.42, .70))] for q in (-.030, .030)], 'acwhite')           # drag lug behind the leg
        for q in (1, -1): rod(g, (1.86, q*.02, .595), (1.86, q*.055, .595), .045, n=n); rod(g, (1.86, q*.05, .595), (1.86, q*.065, .595), .024, n=12, mat='fitting'); rod(g, (1.45, q*.05, 1.20), (1.46, q*.22, 1.28), .026, n=10)
        rod(g, (1.86, 0, .60), (2.30, 0, 1.03), .030, n=14); rod(g, (2.05, 0, .78), (2.14, 0, .87), .040, n=14, mat='fitting')
        g.loft([rg(1.50+x, w, .29, .29+h, .29-h, 2.6, 2.6, 0, 16) for x, w, h in ((-.075, .055, .055), (-.02, .075, .075), (.06, .07, .065), (.11, .05, .05))], 'acwhite'); rod(g, (1.58, -.255, .24), (1.58, .255, .24), .030, n=16, mat='fitting'); rod(g, (1.53, 0, .29), (1.58, 0, .24), .055, n=16)
        torque(g, (1.55, .66), (1.70, .47), (1.56, .32), (.055, .03, .05), .013)
        rod(g, (1.27, .05, .83), (1.27, .05, .47), .056, n=n, mat='fitting'); [rod(g, (1.27, .05, z), (1.27, .05, z-h), r, n=n, mat=m) for z, h, r, m in ((.83, .03, .064, 'acwhite'), (.50, .03, .062, 'acwhite'), *([(.55+.028*k, -.013, .066, 'greylight') for k in range(8)] if fine else ()))]                        # ribbed steering unit
        for z in (.76, .54): plate(g, [V(1.27, .02, z-.02), V(1.27, .08, z-.02), V(1.46, .05, z-.02), V(1.46, -.03, z-.02)], (0, 0, .035), 'acwhite')
        for q in (1, -1): wheel(g, V(1.58, q*.21, .24), .24, .155, 'rubber', fine)
        L = V(1.44, 0, .335)
        with hinge(g, 'launchbar', L, (L[0], 1, L[2]), lower):        # stowed forward and up; positive = down on the shuttle
            for q in (1, -1): g.loft([[V(s, q*(.055*(1-t)+.018*t)+d, z+h) for d, h in ((-.012, -.018), (.012, -.018), (.012, .018), (-.012, .018))] for s, z, t in ((1.46, .33, 0), (1.25, .40, .5), (1.04, .475, 1))], 'acwhite')
            rod(g, (1.44, -.075, .335), (1.44, .075, .335), .022, n=12, mat='fitting'); g.loft([rg(s, w, .49, .49+h, .49-h, 3, 3, 0, 12) for s, w, h in ((1.06, .035, .022), (1.0, .045, .028), (.96, .075, .026), (.945, .072, .020))], 'fitting')
        H = V(1.63, 0, .30)
        with hinge(g, 'holdback', H, (H[0], 1, H[2])): rod(g, (1.63, 0, .30), (1.80, 0, .235), .018, n=10, mat='fitting'); rod(g, (1.80, 0, .235), (1.86, 0, .21), .028, n=12, mat='fitting')
        if fine:
            for P, r, m in (([(1.43, .06, 1.2), (1.41, .075, .95), (1.42, .08, .7), (1.52, .07, .45), (1.56, .09, .27)], .007, 'rubber'), ([(1.50, -.06, 1.2), (1.53, -.08, .92), (1.52, -.09, .66), (1.62, -.05, .48), (1.57, -.09, .28)], .007, 'rubber'), ([(1.47, .075, 1.15), (1.36, .09, .92), (1.29, .10, .80)], .006, 'acyellow'), ([(1.27, .11, .52), (1.38, .12, .44), (1.50, .09, .40)], .008, 'rubber')): pipe(g, P, r, m)
            for q in (1, -1): [g.cbox(V(1.46, q*.088, z), (.03, .018, .022), 'fitting') for z in (1.08, .90, .70)]; eye(g, V(1.50, q*.105, .56), .026, .008, (1, 0, 0)); g.cbox(V(1.49, q*.093, .72), (.05, .004, .07), 'panelblack')
            g.cyl(V(1.40, 0, .86), V(1.36, 0, .86), .045, n=20, mat='fitting'); g.cyl(V(1.358, 0, .86), V(1.354, 0, .86), .038, n=20, mat='lamp')                                         # taxi lamp
    # doors: the front one turns forward, the two long ones hang from the edges of the bay
    i = next(k for k, r in enumerate(bay) if -r[0][0] > 1.795); a = V(1.14, 0, bay[0][0][2]); G = [[(x+.004, y*.97, z) for x, y, z in [*[(x, -y, z) for x, y, z in r[::-1]], *r[1:]]] for r in bay[:i+1]]
    with hinge(g, 'doorN1', V(1.14, 1, a[2]), V(1.14, 0, a[2]), 131*down): sheet(g, G, .020, HAWK, 'acwhite', 'acred'); fine and [g.box(-1.76, -1.17, y-.01, y+.01, a[2]-.03, a[2]+.045, 'acwhite') for y in (-.12, .12)]
    B = bay[i:]
    for q in (1, -1):
        with g.at(sc=(1, q, 1)), hinge(g, 'doorN2.', B[-1][-1], B[0][-1], 96*down):
            sheet(g, [[(x-(.004 if j == 0 else 0), max(y, .006), z) for x, y, z in r] for j, r in enumerate(B)], .016, HAWK, 'acwhite')
            if fine: [rod(g, (-r[0][0], r[0][1]+.03, r[0][2]+.03), (-r[-1][0], r[-1][1]-.03, r[-1][2]+.02), .009, n=6, mat='acwhite') for r in B[1:-1:3]]
    w = lambda s: spt(NOSE if s < POST else HULL, s, -75.5); S = [1.14, 1.5, 1.85, 2.3, 2.7, 3.09]                                                                                         # bay
    for q in (1, -1):
        g.grid([[V(s, q*w(s)[0], w(s)[1]) for s in S], [V(s, q*.27, 1.36) for s in S], [V(s, q*.22, 1.50) for s in S], [V(s, 0, 1.52) for s in S]], 'acwhite', flip=q < 0)
        for s in (1.65, 1.95, 2.25, 2.55, 2.85) if fine else (): a, b = w(s); g.tube([V(s, q*(a-.01), b), V(s, q*.258, 1.36), V(s, q*.21, 1.488), V(s, 0, 1.508)], .014, 5, 'acwhite')
        for k in range(4) if fine else (): pipe(g, [(1.2, q*(.24-.02*k), 1.05+.10*k), (1.9, q*(.245-.02*k), 1.08+.10*k), (2.6, q*(.24-.02*k), 1.05+.10*k), (3.05, q*(.23-.02*k), 1.1+.09*k)], (.007, .010, .006, .008)[k], ('steel', 'rubber', 'acyellow', 'fitting')[k], 6, 4)
    for s in (1.145, 3.085): a, b = w(s); g.add([V(s, -a, b), V(s, a, b), V(s, .27, 1.36), V(s, .22, 1.50), V(s, -.22, 1.50), V(s, -.27, 1.36)], [(0, 1, 2, 3, 4, 5)], 'acwhite')
def hawk_main(g, down, fine):
    """main leg in the frame of the engine pod: swings forward while the wheel turns flat; local y outward"""
    n = 28 if fine else 10; Z = 1.80; a, b = Vector(V(8.35, -.13, Z)), Vector(V(8.52, -.13, .40)); u = (b-a).normalized(); at = lambda t, f=0., y=0.: tuple(a+u*t+Vector((f*-u.z, y, f*u.x)))
    with hinge(g, 'gearM.', V(8.35, 1, Z), V(8.35, 0, Z), 90*(1-down)):
        g.cyl(V(8.35, -.40, Z), V(8.35, .30, Z), .045, n=16, mat='fitting'); g.cyl(at(.30), at(1.0), .082, .078, n, 'acwhite'); g.loft([[at(t, f, y) for f, y in ((d, w), (-d, w), (-d, k), (d, k))] for t, d, w, k in ((-.03, .045, .28, -.23), (.12, .055, .22, -.18), (.34, .07, .10, -.10), (.55, .06, .06, -.06))], 'acwhite')                       # trunnion plate narrowing into the leg
        for t, h, r, m in ((.42, .05, .098, 'acwhite'), (.74, .03, .092, 'fitting'), (.86, .16, .108, 'acwhite'), (1.02, .05, .120, 'acwhite'), (1.075, .02, .095, 'fitting')): g.cyl(at(t), at(t+h), r, n=n, mat=m)
        for y in (.13, -.11):                                         # folding brace, forward and up
            k = V(7.98, y*1.4-.13, 1.13); g.cyl(at(.90, .06, y*.6), at(.96, .16, y), .040, n=14, mat='acwhite'); g.cyl(at(.95, .15, y), k, .027, n=12, mat='acwhite'); g.cyl(k, V(7.70, y*1.3-.13, 1.62), .027, n=12, mat='acwhite'); g.cyl((k[0], k[1]-.04, k[2]), (k[0], k[1]+.04, k[2]), .036, n=12, mat='fitting')
        g.cyl(at(.55, .12, .02), at(.95, .115, .02), .022, n=12, mat='chrome'); g.cyl(at(.30, .115, .02), at(.60, .12, .02), .032, n=12, mat='acwhite')
        with hinge(g, 'twistM.', a, b, 90*(1-down)):
            g.cyl(at(1.05), at(1.42), .058, n=n, mat='chrome'); g.cyl(at(1.30), at(1.46), .078, n=n, mat='acwhite'); w = Vector(V(8.60, -.40, .38)); c = Vector(at(1.40)); y0 = w[1]+.145
            g.cyl(c, (w[0], -.25, w[2]), .062, .058, 16, 'acwhite'); g.cyl((w[0], -.13, w[2]), (w[0], -.56, w[2]), .040, n=16, mat='fitting')
            g.loft([[at(1.40+h, k, y) for h, y in ((-.05, .05), (.05, .05), (.05, -.05), (-.05, -.05))] for k in (-.17, -.10, 0, .10, .16)], 'acwhite'); [eye(g, at(1.41, f, .03), .028, .010, (0, 1, 0)) for f in (-.19, .18)]                                                              # shoe with the lashing eyes
            for y in (.055, -.055): P = [at(1.10, -.09, y), at(1.22, -.33, y*.5), at(1.38, -.12, y)]; [g.cyl(P[i], P[i+1], .020, .016, 10, 'acwhite') for i in (0, 1)]
            g.cyl(at(1.22, -.33, -.05), at(1.22, -.33, .05), .022, n=10, mat='fitting'); g.cyl(at(1.10, -.09, -.08), at(1.10, -.09, .08), .022, n=10, mat='fitting')
            wheel(g, tuple(w), .38, .29, 'rubber', fine); g.cyl((w[0], y0-.02, w[2]), (w[0], y0+.045, w[2]), .155, n=n, mat='steel'); g.cyl((w[0], y0+.03, w[2]), (w[0], y0+.075, w[2]), .115, n=n, mat='acwhite')                                                          # brake
            if fine:
                bolts(g, (w[0], y0+.045, w[2]), .135, 12, (0, 1, 0), .012, .014); bolts(g, (w[0], y0+.075, w[2]), .09, 8, (0, 1, 0), .008); g.cbox((w[0]+.10, y0+.05, w[2]+.09), (.09, .06, .07), 'fitting')
                for P, r in (([at(.96, -.08, .10), at(1.10, -.22, .10), at(1.26, -.42, .06), at(1.40, -.38, .02), (w[0]+.10, y0+.07, w[2]+.10)], .010), ([at(.96, -.07, .08), at(1.12, -.18, .12), at(1.28, -.38, .09), at(1.42, -.33, .05), (w[0]+.05, y0+.07, w[2]-.02)], .008)): g.tube(curve(P, 5), r, 8, 'rubber')
        if fine:
            for P, r, m in (([(.10, -.06, .10), (.35, -.085, .06), (.70, -.095, .03), (.95, -.11, .06)], .008, 'rubber'), ([(.15, -.05, -.12), (.40, -.09, -.05), (.72, -.10, -.02), (.96, -.115, 0)], .007, 'steel'), ([(.2, .06, -.08), (.5, .09, -.04), (.8, .10, -.05)], .006, 'acyellow')): g.tube(curve([at(*p) for p in P], 5), r, 6, m)
            for p, s, m in (((.5, -.095, .03), (.03, .06, .02), 'fitting'), ((.66, -.095, .03), (.03, .06, .02), 'fitting'), ((.82, -.095, .03), (.03, .06, .02), 'fitting'), ((.62, 0, .084), (.09, .006, .06), 'acred'), ((.93, 0, .110), (.06, .006, .07), 'panelblack'), ((1.40, .02, .053), (.05, .005, .06), 'panelblack')): g.cbox(at(*p), s, m)
def hawk_office(g, d, on, fine):
    """flight deck: lining, coaming, three wide displays, pedestal, control wheels, seats, overhead panel"""
    shell(g, [[[(x, y*.955, 1.75+(z-1.75)*.965) for x, y, z in r] for r in G] for G in d['inner']], 'cockpit', d['skip']); H, Y, Z = 2.45, .45, 1.90; w = lambda s, z: half(NOSE if s < POST else HULL, s, z)*.95
    g.add([V(3.06, q*w(3.06, z), z) for q, z in ((-1, 1.44), (1, 1.44), (1, 1.75), (1, 2.3), (1, 2.7), (.55, 2.93), (-.55, 2.93), (-1, 2.7), (-1, 2.3), (-1, 1.75))], [tuple(range(10))], 'cockpit'); g.grid([[V(s, q*w(s, 1.44), 1.44) for q in (-1, 1)] for s in (1.35, 1.6, 1.85, 2.3, 3.06)], 'cockpit'); g.box(-3.05, -3.03, -.30, .30, 1.44, 2.75, 'panelblack')
    a, b = Vector(V(H-.66, 0, 1.92)), Vector(V(H-.74, 0, 2.36)); v = (b-a).normalized(); u = Vector((0, -1, 0)); M = Matrix((u, v, u.cross(v))).transposed().to_4x4(); M.translation = (a+b)/2
    with g.at(M=M):
        g.add([(-.80, -.23, 0), (.80, -.23, 0), (.80, .10, 0), (.66, .22, 0), (-.66, .22, 0), (-.80, .10, 0)], [(0, 1, 2, 3, 4, 5)], 'panelblack'); [display(g, x, .02, .36, .27, MFD[k], on) for x, k in ((-.47, 1), (0, 0), (.47, 3))]; [g.cyl((x, y, 0), (x, y, .012), .030, n=16, mat='cockpit') for x in (-.235, .235) for y in (.06, -.03)]
        with g.at((0, -.19, 0)): switches(g, 1.4, .06, 21, 44 if fine else 8)
    row = lambda s, z, k: [V(s+(.02+.10*abs(q))*k, q*.80, z-.05*abs(q)**2) for q in (-1, -.75, -.5, -.25, 0, .25, .5, .75, 1)]; g.grid([row(1.50, 2.44, 2.4), row(1.64, 2.445, 1.2), row(1.76, 2.43, 0), row(1.80, 2.39, 0), row(1.76, 2.37, 0)], 'coaming', flip=True)
    g.box(-2.62, -1.80, -.15, .15, 1.44, 1.93, 'cockpit'); g.box(-2.2, -1.74, -.17, .17, 1.90, 2.02, 'cockpit')                                                                # pedestal
    for x, z in ((2.02, 2.02), (2.42, 1.93)):
        with g.at(M=Matrix.Translation(V(x, 0, z)) @ XR): g.decal([(-.14, -.18, .001), (.14, -.18, .001), (.14, .18, .001), (-.14, .18, .001)], (0, .5, .33, .75), 'console'); switches(g, .26, .34, int(x*50), 26 if fine else 6)
    for y, c in ((-.06, 'panelblack'), (0, 'panelblack'), (.07, 'acwhite')): g.tube([V(2.02, y, 2.0), V(1.99, y, 2.13), V(2.0, y, 2.17)], .009, 8, 'fitting'); g.cyl(V(2.0, y-.02, 2.17), V(2.0, y+.02, 2.17), .018, n=12, mat=c)                                                  # power levers
    g.loft([[V(s, y, z) for y, z in ((-.24, a), (.24, a), (.24, a+.06), (-.24, a+.06))] for s, a in ((2.02, 2.85), (2.24, 2.90), (2.72, 2.91))], 'cockpit')
    with g.at(V(2.42, 0, 2.895), ry=math.pi): switches(g, .5, .40, 23, 40 if fine else 6)
    for q in (1, -1):
        p = V(H, q*Y, Z); seat(g, p); g.box(-2.75, -1.95, *sorted((q*.76, q*.86)), 1.44, 2.02, 'cockpit')
        with g.at(p):                                                 # control wheel on its column, pedals
            g.tube(curve([(.52, 0, -.46), (.50, 0, -.10), (.44, 0, .10), (.36, 0, .13)], 5), .020, 10, 'panelblack'); g.cbox((.335, 0, .135), (.05, .08, .06), 'panelblack')
            for e in (1, -1): g.tube(curve([(.33, e*.03, .135), (.325, e*.10, .10), (.32, e*.145, .13), (.31, e*.145, .22)], 4), .014, 8, 'panelblack'); g.box(.60, .62, e*.10-.045, e*.10+.045, -.44, -.30, 'fitting')
        with g.at(M=Matrix.Translation(V(2.3, q*.805, 2.022)) @ XR): switches(g, .09, .55, 31+q, 20 if fine else 4)
def hawk_door(g, d, ang, fine):
    """crew door behind the propeller stripe: hinged along its lower edge, steps on its inner side, lobby with equipment racks"""
    G = d['door']; H0, H1 = Vector(G[0][0]), Vector(G[-1][0]); k = len(G[0]); [g.tube([(x, y-.035, z) for x, y, z in P], .016, 6, 'acyellow') for P in (G[0], G[-1], [r[0] for r in G], [r[-1] for r in G])]
    with hinge(g, 'door', H0, H1, ang):
        sheet(g, [[(x+(.008 if j == 0 else -.008 if j == len(G)-1 else 0), y, z) for x, y, z in r] for j, r in enumerate(G)], .035, HAWK, 'acwhite', 'acyellow')
        for t in (.22, .50, .78):                                     # steps
            i = min(k-2, int(t*(k-1))); a, b = Vector(G[0][i]), Vector(G[0][i+1]); p = a.lerp(b, t*(k-1)-i); m = Vector((-5.75, p.y, p.z)); v = (b-a).normalized(); o = Vector((0, -v.z, v.y)); W = Vector((.24, 0, 0)); q = [m+o*.03, m+o*.24, m+o*.24-v*.03, m+o*.03-v*.16]
            g.loft([[tuple(c-W) for c in q], [tuple(c+W) for c in q]], 'acwhite'); g.loft([[tuple(m+o*h+v*e+Vector((dx, 0, 0))) for dx, h in ((-.22, .05), (.22, .05), (.22, .23), (-.22, .23))] for e in (.002, .006)], 'nonskid')
    if ang > 5: a = Vector(V(6.10, .90, 2.28)); b = Matrix.Translation(H1) @ Matrix.Rotation(R(ang), 4, (H1-H0).normalized()) @ Matrix.Translation(-H1) @ Vector(V(6.08, .92, 2.15)); g.cyl(a, a.lerp(b, .55), .014, n=10, mat='fitting'); g.cyl(a.lerp(b, .5), b, .009, n=8, mat='chrome')                  # telescopic stay
    x0, x1 = -6.55, -5.0; r = random.Random(4)
    e = [(-.46, 1.13), (.74, 1.13), (.92, 1.5), (.95, 1.8), (.90, 2.2), (.76, 2.42), (-.46, 2.42)]; g.loft([[(x, y, z) for y, z in e] for x in (x0, x1)], 'cockpit')
    for i in range(3):
        for j in range(4): g.box(x0+.06+.50*i, x0+.52+.50*i, -.44, -.25+r.uniform(-.03, .05), 1.17+.35*j, 1.49+.35*j, r.choice(('panelblack', 'cockpit', 'greylight'))); fine and g.cyl((x0+.12+.5*i, -.19, 1.40+.35*j), (x0+.46+.5*i, -.19, 1.40+.35*j), .008, n=6, mat='fitting')
def blade_aerial(g, s, y, z, h, c, up=-1, mat=None, sweep=.35, t=.022):
    """blade antenna standing on the skin"""
    f = lambda k, z_: [(-(s+(z_-z)*up*sweep+x*c*k), y+e*t/2*w*k, z_) for x, e, w in ((0, 1, 0), (.12, 1, .8), (.35, 1, 1), (.75, 1, .7), (1, 1, .12), (1, -1, .12), (.75, -1, .7), (.35, -1, 1), (.12, -1, .8))]; g.loft([f(1, z-up*.03), f(1, z), f(.72, z+up*h*.97), f(.60, z+up*h)], mat or HAWK)
def hawk_bits(g, hook, fine):
    """probes, wipers, lamps, aerials, belly blades, side strakes, arresting hook, tail skid, tail end"""
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            T = [(3.38, -44, .01), (3.55, -44, .05), (3.9, -45, .075), (5.5, -46, .08), (9., -47, .08), (12., -46, .08), (13.6, -40, .085), (14.3, -34, .08), (14.52, -32, .02)]                         # cable strake along the lower flank
            def ring(s, a, h): y, z = spt(HULL, s, a); y0, z0 = spt(HULL, s, a-6); y1, z1 = spt(HULL, s, a+6); n = np.array([z1-z0, -(y1-y0)]); n /= np.linalg.norm(n); u = np.array([-n[1], n[0]]); return [V(s, *(np.array([y, z])+u*.165*math.cos(t)+n*(h*(1-abs(math.cos(t))**3) if math.sin(t) >= 0 else -.03))) for t in [TAU*i/(20 if fine else 8) for i in range(20 if fine else 8)]]
            g.loft([ring(s, *tab(T, s)) for s in ([T[0][0], 3.45, 3.55, 3.7]+[3.9+.5*i for i in range(20)]+[13.8, 14.1, 14.3, 14.42, 14.52] if fine else [t[0] for t in T])], HAWK)
            y, z = half(HULL, 2.25, 1.55), 1.55; g.tube(curve([V(2.25, y-.02, z), V(2.25, y+.07, z), V(2.20, y+.09, z), V(2.03, y+.09, z)], 4), .011, 8, 'fitting'); g.cyl(V(2.25, y-.004, z), V(2.25, y+.004, z), .045, n=18, mat='fitting')                                              # air data probe
            y = half(HULL, 2.42, 1.17); g.cyl(V(2.42, y-.02, 1.17), V(2.42, y+.05, 1.165), .012, n=8, mat='fitting'); g.cyl(V(.505, .20, 1.42), V(.462, .20, 1.372), .056, n=20, mat='chrome'); g.ball(V(.468, .20, 1.379), .050, 16, 'glass')                                                     # landing lamp
            a = Vector(V(1.60, .50, 2.462)); b = Vector(V(1.735, .30, 2.70)); g.tube([a, a.lerp(b, .5)+Vector((.028, .0, .018)), b+Vector((.012, 0, .008))], .006, 6, 'panelblack'); g.tube([Vector(V(1.655, .34, 2.58))+Vector((.012, 0, .008)), Vector(V(1.80, .26, 2.79))+Vector((.012, 0, .008))], .005, 5, 'rubber')
            p = V(7.06, .81, 3.17); g.cyl(p, (p[0], .81, 3.40), .016, .012, 8, 'greylight'); g.cyl((p[0], .81, 3.40), (p[0], .81, 3.44), .022, n=8, mat='panelblack'); g.cyl((p[0], .81, 3.42), V(15.62, 3.75, 3.52), .0025, n=4, mat='wire', cap=False)
            for z, s in ((1.60, 16.25),) if fine else (): y = half(HULL, s, z); rod(g, (s, y-.02, z), (s+.10, y+.03, z-.01), .010, n=6, mat='fitting')
    g.tube(curve([V(1.24, 0, 2.40), V(1.24, 0, 2.475), V(1.20, 0, 2.49), V(1.10, 0, 2.485)], 4), .010, 8, 'fitting')
    y = lambda z, s: half(HULL, s, z); g.tube(curve([V(3.9, y(1.66, 3.9)-.01, 1.66), V(3.93, y(1.66, 3.9)+.045, 1.66), V(4.37, y(1.66, 4.37)+.045, 1.66), V(4.40, y(1.66, 4.4)-.01, 1.66)], 4), .013, 8, 'acwhite'); g.cyl(V(5.75, y(1.95, 5.75), 1.95), V(5.75, y(1.95, 5.75)+.012, 1.95), .05, n=16, mat='fitting')
    g.cyl(V(5.9, .99, 1.95), V(6.9, 2.90, 2.56), .003, n=4, mat='wire', cap=False)
    blade_aerial(g, 3.92, 0, 2.90, .54, .20, 1, sweep=.24, t=.05); g.cyl(V(4.02, 0, 3.43), V(17.2, 0, 2.84), .0025, n=4, mat='wire', cap=False); blade_aerial(g, 4.55, .22, 2.85, .16, .16, 1)
    g.ball(V(3.38, 0, 2.985), .085, 16, 'acwhite', 0, .8); g.cyl(V(3.05, 0, 3.05), V(3.05, 0, 3.10), .055, .04, 16, 'fitting')
    for s, h, c in ((3.35, .20, .16), (4.85, .27, .20), (5.96, .30, .19), (7.62, .22, .17), (9.32, .30, .20), (11.0, .27, .22)): blade_aerial(g, s, 0, lowz(HULL, s, 0), h, c, mat=HAWK, sweep=-.12)
    tubes(g, [(s, w, .76, .80, z, 2, 2.4) for s, w, z in ((11.95, .02, .73), (12.02, .13, .68), (12.25, .19, .645), (12.48, .13, .68), (12.55, .02, .73))], 'panelblack', 20, c0=True, c1=True); blade_aerial(g, 13.45, 0, .80, .07, .24, mat='acwhite', t=.09)
    P = V(14.35, 0, .985)                                             # arresting hook: shank, damper, point
    with hinge(g, 'hook', (P[0], 1, P[2]), P, hook):
        k = lambda t, d=0.: V(14.35+1.55*t, 0, .985+.40*t-d); g.cyl(k(0), k(.93), .045, .034, 14, 'acwhite'); [g.cyl(V(14.35+1.55*t, 0, .985+.40*t), V(14.35+1.55*t+.10, 0, .985+.40*t+.026), .036, n=14, mat='panelblack') for t in (.22, .42, .62)]; g.cyl(V(14.35, -.13, .985), V(14.35, .13, .985), .05, n=16, mat='fitting')
        g.loft([[V(s, y, z) for y, z in ((-w, a), (w, a), (w, b), (-w, b))] for s, w, a, b in ((15.76, .035, 1.31, 1.40), (15.86, .055, 1.30, 1.42), (15.97, .060, 1.31, 1.43), (16.05, .045, 1.27, 1.40), (16.03, .035, 1.20, 1.28))], 'steel')
    g.box(-14.62, -14.28, -.20, .20, .97, 1.05, 'cockpit'); tubes(g, [(15.18, .05, 1.10, 1.24, 1.08, 2.5, 2.5), (15.35, .15, 1.14, 1.32, 1.06, 2.5, 2.5), (15.75, .16, 1.24, 1.45, 1.13, 2.5, 2.5), (16.15, .08, 1.42, 1.55, 1.36, 2.5, 2.5)], HAWK, 20, 2, True, True)
    for q in (1, -1): bar(g, V(15.40, q*.10, 1.12), V(15.86, q*.035, .73), .085, .030, 'acwhite', w1=.06)                                                                           # tail skid
    rod(g, (15.74, 0, 1.16), (15.82, 0, .92), .034, n=14); rod(g, (15.82, 0, .92), (15.88, 0, .74), .022, n=12, mat='chrome'); rod(g, (15.45, -.12, 1.10), (15.45, .12, 1.10), .03, n=12, mat='fitting')
    g.loft([[V(s, y, z) for s, z in ((15.80, .76), (15.96, .76), (15.99, .70), (15.90, .67), (15.79, .69))] for y in (-.055, .055)], 'fitting')
    r = [V(17.55, y, z) for y, z in [spt(HULL, 17.55, a) for a in cols(-90, (90, 10))]]; g.add(r+[(x, -y, z) for x, y, z in r[1:-1]][::-1], [tuple(range(2*len(r)-2))], HAWK); g.ball(V(17.555, 0, 2.62), .045, 14, 'glass', sq=1.2); g.ball(V(17.555, 0, 2.62), .025, 10, 'chrome')
    for z in (2.14, 2.04): g.cyl(V(17.40, 0, z), V(17.60, 0, z), .045, n=16, mat='panelblack'); g.cyl(V(17.601, 0, z), V(17.604, 0, z), .036, n=16, mat='dark')
    g.add([V(.0005, *p) for p in [spt(NOSE, 0, a) for a in cols(-90, (90, 8))]+[(-y, z) for y, z in [spt(NOSE, 0, a) for a in cols(-90, (90, 8))][1:-1]][::-1]], [tuple(range(16))], HAWK)

def e2d(folded=False, spin=0, fine=False, gear=True, flaps=0, ail=0, elev=0, rud=0, door=0, hook=0, launch=0, dome=0, pitch=26, on=True):
    """E-2D Advanced Hawkeye. folded 0..1 swings the outer panels back about their skewed hinge; angles in degrees, 0 = flight"""
    g = Geo(rest=True)
    with g.at((HX, 0, 0), rest=False):
        d = hawk_body(g, fine); hawk_nose(g, float(gear), launch, fine, d['bay']); hawk_office(g, d, on, fine); hawk_door(g, d, door, fine); hawk_bits(g, hook, fine); hawk_wing(g, float(folded), flaps, ail, fine); tail_(g, elev, rud, fine); dish(g, dome, fine); scoop(g, fine)
        for q in (1, -1):
            with g.view('nl' if q > 0 else 'nr'), g.at((0, q*PY, 0), sc=(1, q, 1)): nacelle(g, q, float(gear), fine); hawk_main(g, float(gear), fine)
            propeller(g, q, spin, pitch, fine)
    return g

# ------------------------------------------------------------------ MH-60R: skin layout and hull
sk.layout('mh60', 510, [[('L', -.02, 15.38, .2, 3.85)], [('R', -.02, 15.38, .2, 3.85)], [('T', -.02, 15.38, -1.25, 1.25)], [('B', -.02, 15.38, -1.25, 1.25)], [(k+q, 4.1, 7.85, 1.98, 2.96) for k in ('el', 'er') for q in '-+'], [('elt+', 4.1, 7.85, .58, 1.36), ('elt-', 4.1, 7.85, .58, 1.36), ('ert+', 4.1, 7.85, -1.36, -.58), ('ert-', 4.1, 7.85, -1.36, -.58)],
    [('st+', -2.25, 2.25, -14.42, -13.40), ('st-', -2.25, 2.25, -14.42, -13.40), *[(k+q, a, b, c, d) for k, a, b, c, d in (('tb', .15, 1.70, -.17, .17), ('sp', 1.75, 3.0, .38, 1.02)) for q in '-+']], [('bl+', 1.0, 8.25, -.31, .31), ('bl-', 1.0, 8.25, -.31, .31)]])
if bpy: meshkit.PROJ[SEA] = box('mh60', 'el', 'er', 'sp', turn=('st',))
SNOSE = [(0, .02, .94, .955, .925, 2, 2), (.02, .15, .94, 1.03, .85, 2, 2), (.06, .26, .945, 1.10, .80, 2, 2.1), (.12, .37, .95, 1.17, .755, 2.05, 2.2), (.25, .555, .97, 1.275, .685, 2.15, 2.3), (.5, .77, 1.01, 1.41, .605, 2.4, 2.5), (.75, .92, 1.06, 1.487, .56, 2.8, 2.7), (.95, 1.01, 1.11, 1.55, .535, 3.4, 3.0), (1.12, 1.065, 1.15, 1.64, .52, 5.2, 3.3)]
SHIP = [(1.0, 1.03, 1.13, 1.88, .53, 3.3, 3.1), (1.12, 1.065, 1.15, 1.94, .52, 3.4, 3.3), (1.5, 1.135, 1.20, 2.085, .515, 3.7, 3.7), (2., 1.17, 1.24, 2.20, .515, 4., 4.), (2.5, 1.178, 1.25, 2.245, .515, 4.1, 4.2), (6., 1.178, 1.25, 2.25, .515, 4.1, 4.2), (6.5, 1.10, 1.25, 2.25, .517, 3.6, 3.8), (7., .93, 1.26, 2.22, .52, 3.1, 3.4), (7.5, .72, 1.27, 2.15, .53, 2.8, 3.1), (8., .53, 1.27, 2.06, .545, 2.6, 2.9), (8.35, .45, 1.26, 2.0, .555, 2.6, 2.8), (9., .415, 1.24, 1.90, .57, 2.6, 2.8), (10., .365, 1.21, 1.77, .60, 2.6, 2.8), (11., .31, 1.18, 1.65, .655, 2.6, 2.8), (12., .255, 1.15, 1.47, .80, 2.8, 2.9), (12.27, .245, 1.14, 1.42, .855, 2.9, 3.)]
PIL, TF = 1.12, 12.27; MASTP = (4.53, 0, 3.47); TILT = 3.; TRP = (14.45, -.36, 3.62); CANT = 20.      # foot of the windscreen pillar, tail fold; main rotor: hub, forward tilt; tail rotor: hub, cant
def belt(s): return 1.42-.20*ss(8, TF, s)
def reveal(g, G, d, mat, off=0.):
    """edge of an opening cut from the skin grid G, seen from outside"""
    P = Patch(G, rho=1e-4); band(g, [P.loop(1., off), P.loop(1., -d)], mat)
def sea_body(g, cdoor, sdoor, fine):
    """nose, cabin and tail cone up to the fold with real openings: three-piece windscreen, chin and roof windows, cockpit doors, cabin window, sonobuoy launcher, sliding door"""
    n = (5, 7, 3, 4) if fine else (2, 2, 1, 1); kh, ka, kb = (7, 9, 2) if fine else (2, 3, 1); ds = .17 if fine else .8; mat = SEA; c1, c2, c3, c4 = np.cumsum(n)
    sill = lambda s: at_z(SHIP, s, belt(s)) if s >= PIL else 46+(at_z(SHIP, PIL, 1.42)-46)*ss(.35, PIL, s); T = lambda s: SNOSE if s < PIL else SHIP; P = lambda s, a, tb=None: V(s, *spt(tb or T(s), s, a))
    low = lambda s: cols(-90, (-66, n[0]), (at_z(SHIP, s, .88-.08*ss(2.3, 3.6, s)) if s > 1.1 else -15, n[1]), (at_z(SHIP, s, 1.10) if s > 1.1 else 14, n[2]), (sill(s), n[3])); hd = lambda s: at_z(SHIP, s, 1.99+.07*ss(1.57, 2.05, s))+(50-at_z(SHIP, 6.2, 2.06))*ss(6.2, 8, s) if s < 6.2 else at_z(SHIP, 6.2, 2.06)+(50-at_z(SHIP, 6.2, 2.06))*ss(6.2, 8, s)
    top = lambda s: cols(sill(s), (hd(s), kh), (86.6, ka), (90, kb))
    S0 = [0, .007, .02, .045, .08, .12, .17, .23, .30, .37, .44, .52, .60, .68, .76, .84, .92, 1., 1.08] if fine else [0, .02, .08, .30, .52, .80, 1.08]; keep = [PIL, 1.17, 1.30, 1.90, 2.08, 3.76, 3.85, 4.60, 4.68, 4.97, 5.50, TF]; S1 = sorted(set(keep) | {round(s, 3) for s in np.arange(1.45, TF, ds) if min(abs(s-k) for k in keep) > ds*.35} | ({12.1, 12.2} if fine else {2.5, 6.5, 7., 7.5, 8., 8.35}))
    A = S0+S1; L = [[P(s, a) for a in low(s)] for s in A]; J, K = A.index, S1.index; near_ = lambda a: next(i for i, s in enumerate(A) if abs(s-a) < 1e-6)
    # hood above the belt, its last row is the foot of the windscreen
    a_ = lambda s: cols(sill(s) if s < PIL else at_z(SNOSE, PIL, 1.42), (60+23.8*ss(0, .8, s), ka), (90, kb)); fy = lambda c: spt(SNOSE, 1., a_(1.)[c])[0]; foot = lambda c: .90+.22*(fy(c)/fy(0))**2.2; N = []
    for s in S0+[PIL]:
        f = ss(.40, PIL, s) if s < PIL else 1.; r = [P(s+(foot(c)-PIL)*f, a_(min(s, PIL-1e-4))[c], SNOSE) for c in range(ka+kb+1)]; r[0] = P(PIL, sill(PIL)) if s == PIL else L[J(s)][-1]; N.append(r)
    # upper cabin; its first row is the pillar and the head of the windscreen
    D = [.45*i/kh for i in range(kh)]+[.45-.10*(i/ka)**.7 for i in range(ka)]+[.35]*(kb+1); q_ = lambda s: max(0., 1-(s-PIL)/(2.08-PIL)); C = [[P(s+d*q_(s), top(s+d*q_(s))[c], SHIP) for c, d in enumerate(D)] for s in S1]
    for r, s in zip(C, S1): r[0] = L[J(s)][-1]
    R_ = dict(chin=(J(.30), J(1.08)), cock=(K(1.17), K(2.08)), roof=(K(1.17), K(1.90)), win=(K(3.76), K(4.60)), door=(K(3.85), K(4.97)), buoy=(K(4.68), K(5.50))); i0 = len(S0); r0, r1 = kh+1, kh+ka
    def low_(j, c, q): j -= i0; u = lambda k: R_[k][0] <= j < R_[k][1]; return (R_['chin'][0] <= j+i0 < R_['chin'][1] and c >= c1) or (u('cock') and c >= c2) or (q > 0 and (u('win') or u('buoy')) and c >= c3) or (q < 0 and u('door') and c >= c2)
    def top_(j, c, q): u = lambda k: R_[k][0] <= j < R_[k][1]; return (c < kh and (u('cock') or (q > 0 and (u('win') or u('buoy')) and c < kh-(2 if fine else 0)) or (q < 0 and u('door')))) or (u('roof') and r0 <= c < r1)
    skip = lambda k, j, c, q: low_(j, c, q) if k == 0 else top_(j, c, q) if k == 2 else False; shell(g, [L, N, C], mat, skip)
    G = lambda k, a, b: [L[i0+j][a:]+C[j][1:b+1] for j in range(R_[k][0], R_[k][1]+1)]; kw = kh-(2 if fine else 0)                                            # piece of the side from column a of the lower to column b of the upper half
    mix = lambda B, U, Lf, Rt: [[tuple((1-v)*np.array(B[i])+v*np.array(U[i])+(1-u)*np.array(Lf[j])+u*np.array(Rt[j])-((1-u)*(1-v)*np.array(B[0])+u*(1-v)*np.array(B[-1])+(1-u)*v*np.array(U[0])+u*v*np.array(U[-1]))) for j in range(kh+1) for v in [j/kh]] for i in range(len(B)) for u in [i/(len(B)-1)]]
    ed = lambda a, b: [lerp(a, b, j/kh) for j in range(kh+1)]; my = lambda p: (p[0], -p[1], p[2]); f0, h0 = N[-1][ka:], C[0][kh+ka:]; f0, h0 = [my(p) for p in f0]+f0[::-1][1:], [my(p) for p in h0]+h0[::-1][1:]
    F = mix(f0, h0, ed(f0[0], h0[0]), ed(f0[-1], h0[-1])); W = Patch(F, ((-.205, 1.575), (.205, 1.575), (.205, 2.065), (-.205, 2.065)), 'yz', rho=(.10, .08)); window(g, W, mat, 'canopy'); fine and studs(g, W, 1.11)
    Q = mix(N[-1][:ka+1][::-1], C[0][kh:kh+ka+1][::-1], ed(N[-1][ka], C[0][kh+ka]), C[0][:kh+1])
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            for W, t in ((Patch(Q, ((.055, .07), (.945, .10), (.94, .915), (.055, .93)), rho=(.07, .10)), 1.055), (Patch([r[c1:] for r in L[R_['chin'][0]:R_['chin'][1]+1]], ((.48, .77), (.985, .66), (1.04, 1.28), (.39, 1.235)), 'xz', rho=(.55, .62)), 1.05), (Patch([r[r0:r1+1] for r in C[R_['roof'][0]:R_['roof'][1]+1]], ((1.70, .88), (1.965, .88), (1.965, .30), (1.60, .30)), 'xy', rho=(.16, .12)), 1.07)):
                window(g, W, mat, 'canopy'); fine and studs(g, W, t)
                if t == 1.05: b = [W.round(a, .34+.10*a) for a in np.linspace(-1, 1, 13 if fine else 5)]; g.grid([[W.q(a, c+h, o) for a, c in b] for h, o in ((-.050, -.008), (-.045, .006), (.045, .006), (.050, -.008))], mat)        # frame across the chin window
            E = G('cock', c2, kh); reveal(g, E, .05, 'cockpit'); H = [Vector(E[0][0]), Vector(E[0][c4-c2])]
            with hinge(g, 'doorC.', H[1], H[0], cdoor):               # cockpit door, hinged on its front edge
                e = lambda m, x: [[(p[0]+(x if j == 0 else -x if j == len(m)-1 else 0), p[1], p[2]) for p in r] for j, r in enumerate(m)]; O = Patch(e(E, -.006), ((1.245, 1.345), (2.035, 1.345), (2.035, 2.0), (1.66, 1.985)), 'xz', rho=(.18, .16)); window(g, O, mat, 'canopy', bulge=.03); t = [O.uv((a+1)/2, (b+1)/2, -.045) for a, b in O.rim()]; band(g, [t, O.outer()], mat); band(g, [O.loop(1.03, -.045), t], 'cockpit')
                if fine: c, e = Vector(O.q(-.62, -.72, -.006)), Vector(O.q(-.62, -.72, .010)); g.cyl(c, e, .046, .042, 20, 'panelblack'); g.cyl(e, e+(e-c)*.1, .034, n=20, mat='fitting')                                                     # air vent in the pane
                p = O.uv(.93, .36, .0); g.cyl(p, (p[0], p[1]+.045, p[2]), .012, n=8, mat='fitting'); g.tube([(p[0]-.01, p[1]+.045, p[2]), (p[0]+.13, p[1]+.040, p[2]+.012)], .011, 8, 'fitting')                            # handle, hinges
                for v in (.10, .40): a = Vector(O.uv(.0, v)); g.cbox((a.x-.05, a.y+.012, a.z), (.13, .03, .035), 'fitting'); g.cyl((a.x, a.y+.022, a.z-.035), (a.x, a.y+.022, a.z+.035), .014, n=10, mat='fitting')
    window(g, Patch(G('win', c3, kw), ((3.80, 1.14), (4.555, 1.14), (4.555, 1.80), (3.80, 1.80)), 'xz', rho=(.14, .16)), mat, 'canopy')
    B = Patch(G('buoy', c3, kw), ((4.68, 1.03), (5.50, 1.03), (5.50, 1.84), (4.68, 1.84)), 'xz', rho=1e-4); reveal(g, G('buoy', c3, kw), .03, mat, .028); band(g, [B.outer(), B.loop(.998, .028), B.loop(.95, .030), B.loop(.945, .006)], mat); buoys(g, B, fine)
    with g.at(sc=(1, -1, 1)):                                         # sliding door outside the skin on rails
        E = G('door', c2, kh); reveal(g, E, .07, 'cockpit'); n_ = Patch(E).N; E = [[(x+(.05 if j == 0 else -.05 if j == len(E)-1 else 0), y+.028, z-(.02 if c == 0 else 0)) for c, (x, y, z) in enumerate(r)] for j, r in enumerate(E)]
        with g.part('cabindoor', V(4.4, 0, 1.5)), g.at((-1.19*sdoor, .012*sdoor, 0), rest=False):
            O = Patch(E, ((4.05, 1.13), (4.80, 1.13), (4.80, 1.80), (4.05, 1.80)), 'xz', rho=(.14, .16)); window(g, O, mat, 'canopy'); t = [O.uv((a+1)/2, (b+1)/2, -.032) for a, b in O.rim()]; band(g, [t, O.outer()], mat); band(g, [O.loop(1.03, -.045), t], 'cockpit')
            p = O.uv(.05, .42); g.cyl(p, (p[0], p[1]+.04, p[2]), .014, n=10, mat='fitting'); g.tube([(p[0], p[1]+.04, p[2]+.02), (p[0]-.01, p[1]+.042, p[2]-.12)], .012, 8, 'fitting')
    return dict(A=A, L=L, C=C, skip=skip, i0=i0, pane=Patch(Q))
def buoys(g, B, fine):
    """launcher for 25 sonobuoys: plate with open tubes, flush with the raised frame"""
    band(g, [B.loop(.945, .006), B.loop(.02, .006)], 'acgrey')
    for i in range(5):
        for k in range(5): a, b = -.78+.39*i, -.78+.39*k; p = Vector(B.q(a, b, .010)); q = Vector(B.q(a, b, -.16)); u = (p-q).normalized(); g.cyl(p, p-u*.004, .066, .066, 20 if fine else 8, 'acframe'); g.cyl(p+u*.001, p+u*.0012, .058, n=20 if fine else 8, mat='dark'); fine and bolts(g, tuple(p), .073, 3, u, .004, .003, 'acframe')

# ------------------------------------------------------------------ MH-60R: engine deck, tail
COWL = [(1.925, .10, 2.2, 2.25, 2.1, 2.6, 2), (1.945, .24, 2.2, 2.30, 2.05, 2.8, 2), (2.02, .39, 2.2, 2.355, 2.02, 3., 2), (2.15, .51, 2.2, 2.41, 2., 3., 2), (2.4, .63, 2.2, 2.49, 2., 3., 2), (2.7, .72, 2.2, 2.575, 2., 3., 2), (3., .77, 2.2, 2.645, 2., 3., 2), (3.4, .81, 2.2, 2.725, 2., 3.1, 2), (3.8, .82, 2.2, 2.785, 2., 3.2, 2), (4.15, .805, 2.2, 2.83, 2., 3.8, 2), (4.6, .73, 2.2, 2.862, 2., 4.4, 2), (5.2, .64, 2.2, 2.855, 2., 4.2, 2), (6., .63, 2.2, 2.81, 1.95, 4., 2), (6.5, .67, 2.2, 2.775, 1.9, 4.6, 2), (7., .71, 2.18, 2.73, 1.85, 5., 2), (7.4, .70, 2.12, 2.63, 1.8, 4.6, 2), (7.8, .62, 2.05, 2.475, 1.75, 3.8, 2), (8.15, .47, 1.98, 2.32, 1.7, 3.1, 2), (8.45, .30, 1.92, 2.195, 1.7, 2.6, 2), (8.7, .165, 1.85, 2.115, 1.7, 2.3, 2)]
def sea_deck(g, fine):
    """gearbox fairing with its louvres, both engines from the intake to the exhaust, covers of the tail drive shaft"""
    N = 44 if fine else 18; k = 4 if fine else 1; u = [s for a, b in zip(COWL, COWL[1:]) for s in [a[0]+(b[0]-a[0])*i/k for i in range(k)]]+[COWL[-1][0], 4.02, 5.02]; X = sorted(s for s in set(u) if s in (4.02, 5.02) or min(abs(s-4.02), abs(s-5.02)) > .03)
    G = [[V(s, *spt(COWL, s, a)) for a in cols(-70, (0, 2 if fine else 1), (38 if fine else 34, 6 if fine else 2), (90, 10 if fine else 4))] for s in X]; c0 = next(c for c, p in enumerate(G[X.index(4.02)]) if p[1] < .60); hole = lambda j, c: X.index(4.02) <= j < X.index(5.02) and c >= c0
    shell(g, [G], SEA, lambda _, j, c, q: hole(j, c)); T = [[*[(x, -y, z) for x, y, z in r[c0:]], *r[c0:-1][::-1]] for r in G[X.index(4.02):X.index(5.02)+1]]; P = Patch([r[::-1] for r in T], ((4.05, .47), (4.99, .47), (4.99, -.47), (4.05, -.47)), 'xy', rho=1.); f = [G[0][0], *G[0][1:]]; g.add(f+[(x, -y, z) for x, y, z in f[:-1]][::-1], [tuple(range(2*len(f)-1))], SEA)
    band(g, [P.outer(), P.loop(1.)], SEA); band(g, [P.loop(1.), P.loop(1., -.012), P.loop(.985, -.03)], 'fitting'); a = P.loop(.985, -.03); b = [(x, y, 2.50) for x, y, z in a]; band(g, [a, b], 'panelblack'); g.add(b, [tuple(range(len(b)))], 'dark')
    for a, b in ((8.66, 9.62), (9.65, 10.83), (10.86, 12.26)):       # shaft cover in three lengths
        T = lambda s: (.128-.004*(s-8.7), topz(SHIP, s, 0)-.06, topz(SHIP, s, 0)+.17-.004*(s-8.7)); g.loft([[V(s, w*c(t), z0+max(0., math.sin(t))**.72*(z1-z0)) for t in [math.pi*i/(14 if fine else 6) for i in range((14 if fine else 6)+1)]] for s in ([a, a+.02, (a+b)/2, b-.02, b] if fine else [a, b]) for w, z0, z1 in [T(s)] for c in [lambda t: math.copysign(abs(math.cos(t))**.8, math.cos(t))]], SEA, True, True, False)
        if fine: [rod(g, (s, q*(T(s)[0]+.002), T(s)[1]+.075), (s, q*(T(s)[0]+.018), T(s)[1]+.075), .009, n=6, mat='fitting') for s in np.arange(a+.12, b, .27) for q in (1, -1)]
    g.cyl(V(4.40, 0, 2.80), V(4.415, 0, 2.90), .22, .17, 32 if fine else 12, SEA)
    for q in (1, -1):
        v = 'el' if q > 0 else 'er'; n = 40 if fine else 16; Y = .965; r = lambda s, w, zt, zb, sh=0., nt=2.3, y=Y: [(p[0]-sh*(1-(p[1]-y+w)/(2*w)), p[1], p[2]) for p in rg(s, w, (zt+zb)/2, zt, zb, nt, nt, y, n)]
        with g.view(v), g.at(sc=(1, q, 1)):
            g.loft([r(4.545, .205, 2.76, 2.25), r(4.53, .262, 2.825, 2.185), r(4.38, .268, 2.83, 2.18), r(4.27, .262, 2.822, 2.188), r(4.222, .245, 2.80, 2.21), r(4.205, .222, 2.772, 2.238), r(4.215, .200, 2.745, 2.265)], SEA, False, False)                   # intake ring
            g.loft([r(4.215, .200, 2.745, 2.265), r(4.26, .182, 2.722, 2.288), r(4.42, .172, 2.705, 2.305), r(4.75, .165, 2.68, 2.32)], 'intake', False, False); g.loft([r(4.74, .167, 2.68, 2.32), r(4.75, .06, 2.56, 2.44)], 'dark', False, True)
            g.loft([r(4.54, .19, 2.74, 2.27), r(4.70, .19, 2.74, 2.27)], 'panelblack', False, False)
            T = [(4.60, .200, 2.755, 2.255), (4.605, .262, 2.825, 2.185), (4.66, .272, 2.836, 2.172), (4.95, .285, 2.845, 2.16), (5.5, .292, 2.84, 2.155), (6., .290, 2.825, 2.16), (6.3, .285, 2.81, 2.165), (6.52, .28, 2.80, 2.17)]; g.loft([r(*t) for t in T]+[r(6.62, .278, 2.795, 2.175, .55), r(6.655, .272, 2.788, 2.182, .62)], SEA, False, False)
            g.loft([r(6.655, .272, 2.788, 2.182, .62), r(6.652, .258, 2.774, 2.196, .62), r(6.60, .252, 2.768, 2.202, .55), r(6.2, .24, 2.75, 2.21), r(5.8, .22, 2.72, 2.24)], 'soot', False, False); g.loft([r(5.95, .235, 2.74, 2.23), r(5.94, .05, 2.53, 2.43)], 'dark', False, True)
            if fine:
                for i in range(16): a = TAU*i/16; c = V(5.99, Y, 2.485); g.cyl((c[0]-.02, c[1]+.05*math.cos(a), c[2]+.05*math.sin(a)), (c[0]-.02, c[1]+.20*math.cos(a+.2), c[2]+.22*math.sin(a+.2)), .006, n=4, mat='steel')
                g.cyl(V(5.93, Y, 2.485), V(6.12, Y, 2.485), .055, .012, 16, 'steel')
                for a in (20, 75, 130, 200, 250, 310): c = (4.54, Y+.225*math.cos(R(a)), 2.505+.28*math.sin(R(a))); rod(g, c, (4.62, *c[1:]), .012, n=8, mat='fitting')
                pipe(g, [(4.50, 1.24, 2.45), (4.57, 1.262, 2.42), (4.64, 1.26, 2.45)], .007, 'rubber'); pipe(g, [(4.50, 1.05, 2.19), (4.57, 1.07, 2.15), (4.66, 1.06, 2.175)], .009, 'fitting')
            g.loft([rg(s, a, 2.505, 2.505+b, 2.505-b, 2.2, 2.2, .735, 24 if fine else 10) for s, a, b in ((3.93, .012, .012), (3.945, .05, .055), (3.98, .10, .11), (4.04, .14, .155), (4.12, .165, .185), (4.25, .175, .195), (4.62, .17, .19))], SEA, True, False)                                                                             # fairing of the input shaft
            g.cbox(V(6.45, .70, 2.60), (.34, .10, .12), SEA)
        with g.at(sc=(1, q, 1)):
            if fine and q < 0:
                for i in range(6):
                    for k in range(2): s, z = 2.98+.062*i+.02*k, 2.43+.065*k; y = half(COWL, s, z); g.cbox(V(s, y-.004, z), (.046, .022, .050), 'panelblack')                                                                          # cooling louvres
            elif fine: s, z = 3.52, 2.56; g.loft([[V(s+a*k*math.cos(t), half(COWL, s, z)+o, z+b*k*math.sin(t)) for t in [TAU*i/20 for i in range(20)]] for k, o, a, b in ((1.12, -.01, .075, .036), (1.08, .007, .075, .036), (1, .008, .075, .036))], SEA); g.loft([[V(s+.075*math.cos(t), half(COWL, s, z)+.0085, z+.036*math.sin(t)) for t in [TAU*i/20 for i in range(20)]][::-1]]*2, 'dark')
            g.loft([[V(s, y, z) for y, z in ((.60+w, 2.21), (1.0+w*.5, 2.16), (1.0+w*.5, 2.12), (.60, 2.12))] for s, w in ((4.3, 0), (4.5, .03), (6.4, .03), (6.6, 0))], SEA)                                                                             # deck under the engine
    if fine:
        g.cyl(V(5.62, .30, 2.80), V(5.62, .30, 2.93), .10, .12, 20, SEA); g.cyl(V(5.62, .30, 2.93), V(5.62, .30, 2.945), .19, n=24, mat=SEA); g.cbox(V(5.95, -.18, 2.88), (.34, .30, .13), SEA); g.cyl(V(6.35, 0, 2.76), V(6.35, 0, 2.86), .055, n=14, mat='fitting'); g.ball(V(6.35, 0, 2.87), .06, 14, 'lensred', 0, 1.3)
        blade_aerial(g, 6.75, .32, 2.73, .20, .15, 1, SEA, .1, .05); blade_aerial(g, 7.45, -.2, 2.59, .18, .14, 1, SEA, .3, .03); blade_aerial(g, 3.35, .30, 2.69, .13, .10, 1, SEA, .5, .02)
PYL = [((12.285, 1.42), (12.285, .857), .243, 0), ((12.50, 1.53), (12.80, .905), .238, .1), ((12.68, 1.72), (13.28, .985), .230, .3), ((12.88, 1.955), (13.66, 1.04), .220, .5), ((13.10, 2.205), (13.84, 1.36), .208, .75), ((13.30, 2.43), (14.13, 1.73), .195, 1), ((13.52, 2.68), (14.36, 2.04), .182, 1), ((13.715, 2.90), (14.54, 2.29), .172, 1), ((13.73, 2.92), (14.36, 2.36), .170, 1), ((13.93, 3.14), (14.60, 2.70), .160, 1), ((14.13, 3.36), (14.86, 3.06), .150, 1), ((14.34, 3.56), (15.10, 3.38), .135, 1), ((14.50, 3.665), (15.22, 3.565), .10, 1), ((14.60, 3.70), (15.23, 3.63), .045, 1)]
def pylring(F, T, h, k, n, d=0.):
    """section of the tail pylon between a point of its upper front and one of its lower rear edge: rounded box (k = 0) to thick aerofoil (k = 1)"""
    F, T = np.array(F), np.array(T); u = T-F; l = np.linalg.norm(u); u = u/l; F, T = F+u*d, T-u*d; h -= d; P = []
    for i in range(n+1): t = (1-math.cos(math.pi*i/n))/2; w = (1-k)*max(0., 1-abs(2*t-1)**2.9)**(1/2.9)+k*max(0., 1-abs(2*min(1, t/.62)-1 if t < .31 else 0)**2.2)**(1/2.2)*(1-ss(.31, 1., t)*.93 if t > .31 else 1); P.append((F+(T-F)*t, w*h))
    return [V(p[0], w, p[1]) for p, w in P]+[V(p[0], -w, p[1]) for p, w in P[::-1][1:-1]]
def sea_tail(g, fold, stab, spin, fine):
    """tail pylon with fold joint, stabilator, tail rotor and its gearbox; everything aft of the fold swings round to the port side"""
    n = 12 if fine else 6; f = V(TF, .285, 0)
    joint2(g, 1, fold, fine)
    with hinge(g, 'foldT', (f[0], f[1], 2), (f[0], f[1], 0), 180*fold):
        PX = PYL if not fine else [x for a, b in zip(PYL, PYL[1:]) for x in ([a, (lerp(a[0], b[0], .5), lerp(a[1], b[1], .5), (a[2]+b[2])/2, (a[3]+b[3])/2)] if b[0][0]-a[0][0] > .05 else [a])]+[PYL[-1]]; g.loft([pylring(*p, n) for p in PX], SEA, False, True); joint2(g, -1, fold, fine)
        T = lambda s, z: (.115, z-.12, z+.055); g.loft([[V(s+(z-z0)*.0, .115*math.cos(t), z0+max(0., math.sin(t))**.8*(z1-z0)) for t in [math.pi*i/10 for i in range(11)] for z in [z0]] for s, z0, z1 in ((12.285, 1.34, 1.585), (12.45, 1.36, 1.60), (12.60, 1.50, 1.66), (12.72, 1.70, 1.73))], SEA, True, True, False)
        g.loft([[V(s, y+w*math.cos(a), 3.50+w*.92*math.sin(a)) for a in [TAU*i/(28 if fine else 12) for i in range(28 if fine else 12)]] for s, y, w in ((13.93, .10, .02), (13.945, .10, .11), (13.99, .11, .20), (14.07, .12, .275), (14.19, .13, .33), (14.33, .13, .345), (14.47, .12, .32), (14.60, .10, .25), (14.70, .08, .15), (14.75, .07, .03))], SEA)                       # gearbox dome on the port side
        # tail rotor
        c = V(*TRP); A = Vector((0, -math.cos(R(CANT)), math.sin(R(CANT)))); g.cyl(Vector(c)-A*.36, Vector(c)-A*.12, .15, .12, 24 if fine else 10, 'acframe'); g.cyl(Vector(c)-A*.30, Vector(c)-A*.26, .19, n=24 if fine else 10, mat='fitting')
        with hinge(g, 'tailrotor', Vector(c), Vector(c)+A, spin+45*fold), g.at(M=Matrix.Translation(c) @ Vector((0, 0, 1)).rotation_difference(A).to_matrix().to_4x4()): tail_rotor(g, fine)
        g.cyl(V(14.62, .02, 3.66), V(14.66, .02, 3.90), .028, .022, 10, SEA); g.cyl(V(14.66, .02, 3.90), V(14.66, .02, 3.92), .045, n=16, mat='fitting'); g.ball(V(14.66, .02, 3.925), .042, 16, 'lensred', 0, 1.9)                                                    # beacon
        for z, s, h in ((2.86, 14.70, .11), (2.52, 14.46, .10)): tubes(g, [(s-.32, .03, z-.03, z+.01, z-.07, 2, 2), (s-.20, .065, z, z+.065, z-.065, 2, 2), (s, .06, z, z+.06, z-.06, 2, 2), (s+.04, .05, z, z+.05, z-.05, 2, 2)], SEA, 18 if fine else 8, c0=True, c1=True); g.ball(V(s+.035, 0, z), .042, 12, 'glass' if z > 2.7 else 'panelblack')
        for q in (1, -1): g.cyl(V(14.44, q*.13, 2.62), V(14.44, q*.175, 2.62), .05, n=18, mat='fitting'); g.ball(V(14.44, q*.175, 2.62), .042, 14, 'lens')                                                                                            # warning receivers
        g.cyl(V(13.30, 0, 1.00), V(13.86, 0, .93), .030, n=12, mat=SEA); g.loft([rg(s, w, z, z+h, z-h, 2.6, 2.6, 0, 14) for s, w, z, h in ((13.74, .035, .945, .03), (13.80, .055, .935, .04), (13.95, .05, .92, .03), (14.0, .03, .925, .02))], 'panelblack'); g.cyl(V(13.55, 0, 1.06), V(13.78, 0, .95), .016, n=8, mat='chrome')                                    # tail bumper
        if fine:
            for z, L, h, e in ((1.93, .34, .014, 0), (1.995, .38, .014, 0), (2.06, .42, .014, 0), (2.125, .46, .014, 0), (2.19, .42, .014, 0), (2.315, .50, .040, .07)):       # strakes along the lower trailing edge
                s1 = lerp((14.25,), (14.60,), (z-1.78)/.62)[0]; [g.loft([[V(s, q*y0, z-h), V(s, q*(y0+w), z-h*.7), V(s, q*(y0+w), z+h*.7), V(s, q*y0, z+h)][::q] for s, y0, w in ((s1-L, .10, .004), (s1-L*.75, .092, .026), (s1-.02, .04, .030), (s1+e, .02, .028+.2*h))], SEA) for q in (1, -1)]
                if e: g.box(-s1-e-.012, -s1-e+.004, -.045, .045, z-h*.75, z+h*.75, 'greylight')
        # stabilator, folding halves
        H = V(13.70, 0, 1.63)
        with hinge(g, 'stabilator', H, (H[0], 1, H[2]), lerp((stab,), (38,), fold)[0]), g.view('st'), g.at(H, rest=False), g.at((13.70, 0, 0), rest=False): stabilator(g, fold, fine)
def stabilator(g, fold, fine):
    st = lambda *y: [(b, 0, 13.45+e, 14.35-e*.8, t) for b, e, t in y]; m = 10 if fine else 5
    g.loft([[(-s, y, z) for y in (q,) for s, z in ((13.46, .035), (13.6, .075), (14.0, .07), (14.33, .015), (14.33, -.015), (14.0, -.055), (13.6, -.075), (13.46, -.035))] for q in (-.25, .25)], SEA)
    for q in (1, -1):
        with g.at(sc=(1, q, 1)), hinge(g, 'foldS.', (-14.3, .265, .06), (-13.5, .265, .06), 92*fold):
            slab(g, st((.27, 0, .125), (.30, 0, .13), (1.9, 0, .115), (2.10, .01, .108), (2.17, .05, .09), (2.19, .09, .05)), SEA, n=m)
            if fine:
                for i in range(15):
                    y = .42+.115*i
                    for u in (1, -1): zz = lambda c: u*(foil(c)*.120/2); g.loft([[(-(13.45+c*.90), y+dy*w, zz(c)+u*dz*h) for dy, dz in ((-.022, -.004), (-.013, .009), (.013, .009), (.022, -.004))[::u]] for c, w, h in ((.20, .3, .06), (.24, 1, 1), (.70, 1, 1), (.76, .3, .06))], SEA)     # beads that stiffen the skin; an end without area would leave their facing to chance (meshkit.orient)
                for y in (.32, 1.2, 2.08): g.cbox((-14.36, y, 0), (.05, .012, .008), 'fitting')
                for s in (13.60, 14.2): g.cyl((-s, .245, .062), (-s+.07, .245, .062), .018, n=10, mat='fitting')
def joint2(g, e, fold, fine):
    """bulkhead of the tail fold; e = 1: end of the tail cone, -1: front of the pylon"""
    s = TF-.004*e if e > 0 else TF+.018; m = 'foldmetal'; r = [(y, z) for _, y, z in pylring((s, 1.42), (s, .857), .243, 0, 12, .006)]; g.add([V(s, y, z) for y, z in r], [tuple(range(len(r)))], m)
    if not fine: return
    X = lambda d: s+e*d; g.cbox(V(X(-.001), .02, 1.30), (.004, .34, .05), 'panelblack')
    for y, z, w, h in ((.13, 1.245, .10, .05), (-.10, 1.245, .09, .05), (.05, 1.03, .24, .055), (-.12, 1.03, .10, .055)): g.cbox(V(X(.001), y, z), (.006, w, h), 'dark')
    for y in (-.195, -.03, .10): g.cyl(V(X(.022), y, .93), V(X(.022), y, 1.37), .013, n=10, mat='fitting')
    for z in (.905, 1.375): g.cbox(V(X(.018), .02, z), (.03, .40, .026), 'fitting'); [g.cyl(V(X(.030), y, z-.03), V(X(.030), y, z+.03), .024, n=12, mat='steel') for y in (-.195, .10)]; eye(g, V(TF, .285, z), .024, .012, (0, 0, 1), 'steel'); g.cbox(V(X(.03), .25, z), (.055, .06, .024), 'steel')
    for y, z, w in ((-.10, 1.155, .16), (-.09, .965, .16), (.17, 1.14, .10), (.17, .955, .10)): g.cyl(V(X(.020), y-w/2, z), V(X(.020), y+w/2, z), .007, n=8, mat='chrome'); g.cyl(V(X(.020), y-w*.2, z), V(X(.020), y+w*.2, z), .013, n=8, mat='fitting')
    for i in range(14): y, z = -.21+.032*i, (.875 if i % 2 else 1.40); g.cyl(V(X(0), y, z), V(X(.006), y, z), .006, n=6, mat='fitting')
    c = V(X(.03), 0, 1.475); g.cyl(V(X(-.03), 0, 1.475), c, .075, n=28, mat='panelblack'); g.cyl(c, V(X(.036), 0, 1.475), .066, n=28, mat='fitting'); g.cyl(c, V(X(.045), 0, 1.475), .026, n=16, mat='acyellow' if e < 0 else 'panelblack'); bolts(g, V(X(.036), 0, 1.475), .050, 12, V(-e, 0, 0), .006, .005)                                # shaft coupling
    if e > 0 and fold > .5: P = curve([V(TF+.02, -.12, 1.245), V(TF+.06, -.02, 1.255), V(TF+.10, .10, 1.225), V(TF+.12, .285, 1.17), V(TF+.10, .47, 1.225), V(TF+.06, .59, 1.255), V(TF+.02, .69, 1.245)], 10); g.tube(P, .017, 10, 'rubber'); [g.cyl(a, b, .022, n=10, mat='rubber') for a, b in zip([Vector(p) for p in P[1::3]], [Vector(p).lerp(Vector(q), .45) for p, q in zip(P[1::3], P[2::3])])]
def tail_rotor(g, fine):
    """two crossed composite beams with four paddle blades, pitch beam and links; local z = away from the pylon"""
    N = 24 if fine else 10; g.cyl((0, 0, -.12), (0, 0, .10), .062, n=N, mat='fitting'); g.cyl((0, 0, .10), (0, 0, .15), .085, .06, N, 'acframe')
    B = [(.20, .12, .050, 0), (.34, .13, .046, 0), (.44, .15, .042, -.005), (.62, .235, .036, -.012), (.80, .25, .030, -.015), (1.2, .25, .026, -.015), (1.58, .25, .021, -.015), (1.655, .245, .017, -.013), (1.675, .23, .008, -.010)]; m = 9 if fine else 4
    for k in range(4):
        z = .045 if k % 2 else -.045
        with g.at((0, 0, z), rz=TAU*k/4):
            g.box(-.02, .40, -.055, .055, -.012, .012, 'panelblack'); L, U = [], []
            for r, c, t, o in B:
                a = R(14-9*(r-.2)/1.475); x = [(1-math.cos(math.pi*i/m))/2 for i in range(m+1)]; P = [(.5-q, foil(q)*2) for q in x[::-1]]+[(.5-q, -foil(q)*2) for q in x[1:-1]]; L.append([(r, math.cos(a)*(u*c+o)-math.sin(a)*h*t/2, math.sin(a)*(u*c+o)+math.cos(a)*h*t/2) for u, h in P]); U += [(-r, u*c+o, h*t/2) for u, h in P]
            v0, f0 = len(g.v), len(g.f); g.loft(L, SEA, True, True)
            for i, p in enumerate(U): g.r[v0+i] = p
            for i in range(f0, len(g.f)): g.w[i] = ('tb', 1)
            for x_ in (.13, .24): g.cbox((x_, 0, 0), (.035, .17, .085), 'fitting'); [g.cyl((x_, y, .040), (x_, y, .058), .012, n=8, mat='steel') for y in (-.06, .06)]
            if fine:
                g.cbox((.30, .095, .02), (.10, .05, .05), 'acframe'); g.cyl((.32, .115, .02), (.14, .13, .20-z), .009, n=8, mat='fitting'); g.box(.0, .16, .115, .145, .185-z, .215-z, 'acframe'); g.tube(curve([(.06, -.03, .10-z), (.16, -.07, .13-z), (.28, -.05, .06), (.36, -.02, .03)], 5), .006, 6, 'rubber')
    g.cyl((0, 0, .15), (0, 0, .235), .038, n=N, mat='chrome'); g.cyl((0, 0, .185), (0, 0, .215), .075, n=N, mat='acframe')
# ------------------------------------------------------------------ MH-60R: main rotor
FOLD4 = [(45, -6.1, -2.2, -5.5), (135, -8.6, 4.7, 4), (225, -2., 3.6, 4), (315, -3.9, -2.7, -5.5)]      # arm: azimuth from the nose towards port; folded: heading off dead aft (towards port), rise, flap of the arm
RB = [(1.28, .20, .085, 9), (1.42, .235, .072, 9), (1.58, .30, .060, 9), (1.76, .43, .054, 8.6), (1.95, .528, .050, 8), (2.6, .53, .050, 7), (3.6, .53, .050, 5.2), (4.6, .53, .050, 3.4), (5.6, .53, .050, 1.6), (6.6, .53, .049, -.2), (7.3, .53, .048, -1.4), (7.60, .53, .046, -2), (7.75, .528, .044, -2.2), (7.9, .515, .040, -2.4), (8.05, .49, .034, -2.6), (8.14, .46, .024, -2.8), (8.18, .43, .008, -2.8)]     # radius, chord, thickness, twist
def main_blade(g, bend, fine):
    """one blade along +x, leading edge towards +y, swept tip; bend(r) = height of the elastic line"""
    st = RB if fine else [RB[i] for i in (0, 2, 4, 6, 9, 11, 14, 16)]; m = 11 if fine else 4; L, U = [], []; x = [(1-math.cos(math.pi*i/m))/2 for i in range(m+1)]
    if fine: st = [s for a, b in zip(st, st[1:]) for s in ([a, lerp(a, b, .5)] if b[0]-a[0] > .5 else [a])]+[st[-1]]
    for r, c, t, tw in st:
        a = R(tw); o = -math.tan(R(20))*max(0, r-7.60)+(.14 if r > 1.9 else .02+.12*ss(1.4, 1.95, r)); P = [(q, foil(q)*1.25) for q in x[::-1]]+[(q, -foil(q)*.75) for q in x[1:-1]]
        L.append([(r, o-q*c*math.cos(a)+h*t*math.sin(a), bend(r)-(q-.25)*c*math.sin(a)+h*t*math.cos(a)) for q, h in P]); U += [(-r, (.5-q)*c, h*t) for q, h in P]
    v0, f0 = len(g.v), len(g.f); g.loft(L, SEA, True, True)
    for i, p in enumerate(U): g.r[v0+i] = p
    for i in range(f0, len(g.f)): g.w[i] = ('bl', 1)
def sea_rotor(g, f, spin, cone, fine):
    """fully articulated head on a polished mast extender: arms with elastomeric bearings, dampers, pitch links, fold hinges with their motors, four blades"""
    N = 32 if fine else 12; P = Vector(V(*MASTP)); W = Matrix.Rotation(R(TILT), 4, 'Y'); up = W @ Vector((0, 0, 1))
    with g.at(P, ry=R(TILT)): g.lathe([(.445, -.76), (.45, -.70), (.36, -.69), (.33, -.75)], N, 'acframe', False, False); g.lathe([(.30, -.78), (.29, -.68), (.20, -.65), (.16, -.60)], N, 'acgrey', False, False)      # swashplate down in the opening
    with hinge(g, 'rotor', P, P+up, spin*(1-f)), g.at(P, ry=R(TILT)):
        g.lathe([(.16, -.66), (.16, -.56), (.128, -.548), (.112, -.50), (.106, -.44), (.112, -.38), (.126, -.345), (.128, -.19), (.150, -.165), (.155, -.10)], N, 'mast', False, False); fine and bolts(g, (0, 0, -.56), .143, 16, (0, 0, 1), .009, .014)
        g.lathe([(.20, -.13), (.235, -.10), (.235, .07), (.20, .105)], N, 'acgrey'); g.lathe([(.27, .150), (.265, .165), (.20, .20), (.10, .222), (.004, .228)], N, 'acgrey', True, False); g.cyl((0, 0, .10), (0, 0, .16), .16, n=N, mat='fitting')
        if fine:
            for a in (20, 200): 
                with g.at(rz=R(a)): g.loft([[(x*k, y*k, z) for x, y in ((.24, .20), (.26, .22), (.26, .38), (.24, .40), (-.24, .40), (-.26, .38), (-.26, .22), (-.24, .20))] for z, k in ((.150, .97), (.158, 1), (.222, 1), (.230, .97))], 'acgrey'); [g.cyl((x, .30, .228), (x, .30, .234), .009, n=8, mat='steel') for x in (-.22, .22)]; g.box(-.02, .02, .26, .34, .10, .152, 'fitting')
            bolts(g, (0, 0, .165), .245, 12, (0, 0, 1), .008, .010)
        for k, (az, head, rise, flap) in enumerate(FOLD4):
            s_ = 1 if az < 180 else -1; fl = cone+(flap-cone)*f; r = random.Random(k)
            A1 = W @ Matrix.Rotation(R(az), 4, 'Z') @ Matrix.Rotation(-R(flap), 4, 'Y'); d = A1.to_3x3().inverted() @ Vector((-math.cos(R(head))*math.cos(R(rise)), math.sin(R(head))*math.cos(R(rise)), math.sin(R(rise)))); n_ = Vector((1, 0, 0)).cross(d).normalized(); ps = math.degrees(Vector((1, 0, 0)).angle(d)); n_, ps = (n_, ps) if n_.z > 0 else (-n_, -ps)
            with g.at(rz=R(az)):
                bx = lambda T, m: g.loft([[(x, y*w, z*h) for y, z in ((1, .55), (.72, 1), (-.72, 1), (-1, .55), (-1, -.55), (-.72, -1), (.72, -1), (1, -.55))] for x, w, h in T], m); bx([(.12, .19, .10), (.28, .150, .092), (.40, .135, .095)], 'acgrey'); g.cyl((.395, 0, 0), (.465, 0, 0), .118, .118, N//2+4, 'rubber'); g.cyl((.30, .16, -.02), (.30, .16, .09), .03, n=10, mat='fitting')
                rod_ = (.37, .215); g.cyl((*rod_, -.06), (*rod_, -.72), .021, n=12, mat='panelblack'); g.cyl((*rod_, -.11), (*rod_, -.20), .025, n=12, mat='fitting'); g.cyl((*rod_, -.50), (*rod_, -.56), .025, n=12, mat='fitting'); g.ball((*rod_, -.04), .032, 12, 'steel')
                with g.at((.38, 0, 0), ry=-R(fl)):
                    g.cyl((.085, 0, 0), (.125, 0, 0), .125, .115, N//2+4, 'acgrey'); g.cyl((.12, 0, 0), (.60, 0, 0), .088, .080, N//2+4, 'acgrey'); bx([(.26, .105, .100), (.30, .110, .104), (.40, .110, .104), (.44, .105, .100)], 'acgrey')
                    g.loft([[(x, y, z) for x, y, z in ((a, b, -h), (a, b, h), (a+w, b+.01, h), (a+w, b+.01, -h))] for a, b, w, h in ((.13, .06, .16, .040), (.05, .15, .09, .032), (-.045, .215, .075, .026))], 'acgrey'); g.cyl((-.01, .215, -.05), (-.01, .215, .045), .024, n=12, mat='steel')                    # pitch horn
                    g.cyl((-.13, -.205, .035), (.16, -.165, .035), .042, n=16, mat='acgrey'); g.cyl((.15, -.166, .035), (.33, -.142, .035), .018, n=10, mat='chrome'); g.cyl((-.155, -.208, .035), (-.12, -.203, .035), .050, n=16, mat='fitting'); g.box(.31, .36, -.17, -.08, .005, .065, 'fitting'); g.box(-.19, -.13, -.21, -.08, .0, .07, 'acgrey')                    # lead-lag damper
                    bx([(.575, .088, .085), (.60, .130, .102), (.70, .135, .105), (.715, .125, .098)], 'acgrey')                                                                                        # fold hinge
                    H = Vector((.765, -s_*.100, 0))
                    for z in (-.080, .080): g.loft([[(x, y, z+e) for x, y in ((.69, -s_*.135), (.77, -s_*.145), (.81, -s_*.12), (.81, -s_*.075), (.77, -s_*.055), (.69, -s_*.055))][::-s_] for e in (-.016, .016)], 'acgrey')
                    g.cyl(tuple(H-n_*.115), tuple(H+n_*.125), .027, n=14, mat='steel')
                    if fine:
                        g.cyl((.655, .02*s_, .10), (.655, .02*s_, .165), .048, n=18, mat='acgrey'); g.cyl((.655, .02*s_, .165), (.655, .02*s_, .182), .040, n=18, mat='fitting'); g.cyl(tuple(H+n_*.125), tuple(H+n_*.150), .040, n=18, mat='fitting'); c0, c1 = Vector((.655, .02*s_, .172)), H+n_*.138; t = (c1-c0).normalized(); o = t.cross(Vector((0, 0, 1))).normalized(); m = o.cross(t).normalized()*.007; g.loft([[tuple((c0 if k < 9 else c1)+(o*math.cos(R(a))-t*math.sin(R(a))*(1 if k < 9 else -1))*.042*(1 if k < 9 else -1)*w+m*h) for k, a in enumerate([22.5*i for i in range(9)]*2)] for h, w in ((.4, .94), (.8, 1), (1.6, 1), (2, .94))], 'fitting'); [g.cyl(tuple(c0.lerp(c1, f_)+m*1.9), tuple(c0.lerp(c1, f_)+m*2.9), .0085, n=6, mat='steel') for f_ in (.0, .28, .5, .72, 1.)]; [g.cyl((.65, y, -.105), (.65, y, -.125), .018, n=10, mat='steel') for y in (-.07, .07)]; bolts(g, (.645, -s_*.02, -.105), .05, 6, (0, 0, -1), .008, .010)
                        for j in range(5): y0 = r.uniform(-.09, .09); g.tube(curve([(-.30, y0*.8+.02, .155), (-.12, y0+.05, .19+.025*r.random()), (.14, y0*1.3+.02, .145+.05*r.random()), (.40, y0*1.2, .125), (.62, y0*.8+s_*.02, .118)], 5), r.choice((.006, .008, .010)), 7, 'rubber')
                        g.tube(curve([(.05, .10, .07), (.20, .17, .10), (.42, .15, .08), (.60, .11, .02)], 5), .009, 7, 'rubber'); [g.cyl((x, .0, .090), (x+.03, .0, .094), .030, n=12, mat='fitting') for x in (.20, .50)]; g.cbox((.36, .118, .03), (.12, .03, .07), 'panelblack'); g.cyl((.46, .10, -.03), (.56, .10, -.03), .020, n=10, mat='steel'); g.cbox((.22, -.02, .125), (.10, .08, .05), 'fitting'); g.cyl((.10, .13, -.06), (.24, .12, -.06), .016, n=8, mat='acyellow')
                    with hinge(g, 'foldB%d' % (k+1), tuple(H), tuple(H+n_), ps*f):
                        bx([(.735, .115, .060), (.76, .128, .064), (.84, .122, .060), (.96, .108, .045), (1.12, .104, .038), (1.16, .10, .034)], 'acgrey')
                        g.cyl((.86, 0, .055), (.86, 0, .068), .036, n=16, mat='acwhite'); fine and [g.cyl((x, y, -.052+.010*(x < .95)*-1), (x, y, .054-.012*(x-.88)/.24), .0115, n=6, mat='steel') for x in (.93, .985, 1.04, 1.095) for y in (-.062, .062)]
                        with g.at((-.38, 0, 0)): main_blade(g, (lambda q: ((.0016 if cone > 0 else -.0085)*(1-f)-.0022*f)*max(0, q-1.3)**2), fine)
def crutches(g, fine):
    """red tube supports under the folded blades, all four on the starboard side of the tail cone, and the stowed fold poles"""
    m = 'acred'; L = lambda s, z: V(s, -half(SHIP, s, z)-.05, z)
    for a, b, z0, z1, T in ((11.92, 11.28, 1.36, 1.34, (((11.75, -.05, 4.01), 1), ((10.85, -.86, 3.86), 1))), (10.12, 9.42, 1.40, 1.38, (((10.05, .06, 3.01), -1), ((9.05, -.89, 3.11), -1)))):
        p, q = Vector(L(a, z0))+Vector((0, -.12, 0)), Vector(L(b, z1))+Vector((0, -.12, 0)); g.cyl(p, q, .020, n=10, mat='panelblack'); [g.cyl(c+Vector((0, .175, 0)), c+Vector((0, -.05, 0)), .032, n=14, mat=m) for c in (p, q)]
        for (s, y, z), _ in T:
            c = Vector(V(s, y, z)); [g.cyl(e+Vector((0, -.03*i, 0)), c+Vector((.03*(1-2*i), 0, -.11)), .021, n=10, mat=m) for i, e in enumerate((q, p))]; g.cyl(c+Vector((0, 0, -.14)), c+Vector((0, 0, -.045)), .034, n=12, mat='fitting')
            for z_ in (-.052, .045): g.loft([[tuple(c+Vector((x, y_, z_+e))) for x, y_ in ((-.09, -.33), (.09, -.33), (.09, .33), (-.09, .33))] for e in (-.011, .011)], m)
            [g.cyl(c+Vector((0, y_, -.09)), c+Vector((0, y_, .10)), .014, n=8, mat='steel') for y_ in (-.31, .31)]; fine and g.cbox(tuple(c+Vector((0, -.31, .09))), (.07, .05, .03), m)
    a, b = Vector(L(11.75, 1.47)), Vector(L(10.35, 1.33)); u = (b-a).normalized(); a.y -= .02; b.y -= .02; g.loft([[tuple(c+Vector((0, dy, dz))) for dy, dz in ((-.012, -h), (.012, -h), (.012, h), (-.012, h))] for c, h in ((a, .045), (a.lerp(b, .5), .055), (b, .035))], m); g.cyl(b, Vector(L(8.35, 1.10))+Vector((0, -.05, 0)), .020, n=10, mat=m); g.cyl(Vector(L(11.95, 1.36)), Vector(L(9.7, 1.14))+Vector((0, -.02, 0)), .014, n=8, mat='acyellow')
# ------------------------------------------------------------------ MH-60R: sensors, stores, undercarriage, inside
def slope(g, T, mat, caps=(True, True), e=6., n=20):
    """boxy fairing with rounded edges: rows of (s, y inside, y outside, z bottom, z top)"""
    g.loft([rg(s, (b-a)/2, (c+d)/2, d, c, e, e, (a+b)/2, n) for s, a, b, c, d in T], mat, *caps)
def frame_(g, P, w, o, mat='panelblack'):
    """flat strip along the outline of a face: corner points counter-clockwise from outside, width, height above the face"""
    P = [Vector(p) for p in P]; c = sum(P, Vector())/len(P); n = (P[1]-P[0]).cross(P[2]-P[1]).normalized(); band(g, [[tuple(p+n*o) for p in P], [tuple(p+(c-p).normalized()*w*1.4+n*o) for p in P]], mat)
def receiver(g, c, u, v, w, h, fine):
    """face of a warning receiver: rubber seal, square aerial cover, two small round ones; c = centre, u = to the right, v = up"""
    c, u, v = Vector(c), Vector(u).normalized(), Vector(v); n = u.cross(v); K = lambda a, b, d, e, o=0.: [tuple(c+u*(a+x*d/2)+v*(b+y*e/2)+n*o) for x, y in ((-1, -.86), (-.86, -1), (.86, -1), (1, -.86), (1, .86), (.86, 1), (-.86, 1), (-1, .86))]
    frame_(g, K(0, 0, w*.97, h*.97), .007, .0015); g.loft([K(0, -h*.17, w*.66, h*.50), K(0, -h*.17, w*.66, h*.50, .010), K(0, -h*.17, w*.60, h*.45, .014)], 'acgrey'); fine and frame_(g, K(0, -h*.17, w*.74, h*.57), .006, .0012)
    g.cyl(c+u*w*.28+v*h*.30, c+u*w*.28+v*h*.30+n*.007, .030, n=18 if fine else 8, mat='acgrey')
def sea_nose(g, look, d, fine):
    """sensor turret on its shelf, radome ball, warning receivers at the corners, probes, wipers, wire cutters, mirrors, radar pan under the belly"""
    n = 32 if fine else 12; S = [(-.60, .165, .845, .902), (-.55, .195, .832, .905), (-.30, .205, .795, .908), (-.04, .215, .735, .91), (.30, .225, .70, .91)]; lv = lambda T, k=0.: g.loft([[V(s, y, z) for y, z in ((-w-k, b), (w+k, b), (w+k, t), (-w-k, t))] for s, w, b, t in T], 'acgrey')
    lv(S); lv([(s, w, t, t+.010) for s, w, b, t in S], .020); lv([(s, w, b-.010, b) for s, w, b, t in S], .020); fine and [g.cbox(V(s, q*(w+.004), (b+t)/2), (.014, .020, t-b), 'acgrey') for q in (1, -1) for s in (-.46, -.27, -.10, .02) for w, b, t in [tab(S, s)]]
    c = Vector(V(-.36, 0, 1.165)); g.cyl(V(-.36, 0, .912), V(-.36, 0, .938), .192, n=n, mat='panelblack'); g.cyl(V(-.36, 0, .938), V(-.36, 0, .985), .180, .186, n, 'turret')
    with hinge(g, 'turret', V(-.36, 0, .9), V(-.36, 0, 1.9), look):
        g.cyl(V(-.36, 0, .985), V(-.36, 0, 1.015), .205, n=n, mat='turret'); fine and bolts(g, V(-.36, 0, 1.015), .196, 16, (0, 0, 1), .006, .005)
        with g.at(c, rx=-math.pi/2): g.lathe([(.06, -.172), (.150, -.170), (.186, -.145), (.203, -.10), (.205, .10), (.186, .145), (.150, .170), (.06, .172)], n, 'turret')
        for q in (1, -1):
            T = lambda k: [(k*.205*math.cos(R(a)), k*.205*math.sin(R(a))) for a in np.linspace(0, 180, 15 if fine else 7)]+[(-k*.205, -.150), (k*.205, -.150)]; g.loft([[tuple(c+Vector((x, q*y, z))) for x, z in T(k)] for y, k in ((.128, 1.), (.205, 1.), (.217, .975), (.222, .93))][::q], 'turret')
            if fine: [g.cyl(c+Vector((.172*math.cos(R(a)), q*.219, .172*math.sin(R(a)))), c+Vector((.172*math.cos(R(a)), q*.226, .172*math.sin(R(a)))), .006, n=6, mat='fitting') for a in range(0, 181, 20)]; g.cyl(c+Vector((0, q*.22, 0)), c+Vector((0, q*.228, 0)), .062, n=20, mat='turret')
        for x, a, b, z0, z1, m in ((.197, -.118, .118, -.118, .105, 'turret'), (.214, -.098, .040, -.090, .080, 'panelblack'), (.2145, -.088, .030, -.080, .070, 'lens')): g.box(c.x+x-.06, c.x+x, a, b, c.z+z0, c.z+z1, m)
        for y, z, k in ((.080, .042, .026), (.080, -.045, .030)): g.cyl(c+Vector((.19, y, z)), c+Vector((.214, y, z)), k, n=18, mat='panelblack'); g.cyl(c+Vector((.19, y, z)), c+Vector((.2150, y, z)), k*.8, n=18, mat='lens')
    pipe(g, [(-.18, .09, .955), (-.10, .10, 1.0), (-.02, .08, .985), (.06, .06, .99)], .021, 'rubber', 10); fine and [g.cyl(V(-.15+.021*i, .098, .968+.022*math.sin(i*.5)), V(-.142+.021*i, .099, .969+.022*math.sin(i*.5)), .027, n=10, mat='rubber') for i in range(8)]; pipe(g, [(-.18, -.08, .95), (-.08, -.10, .97), (.05, -.09, .96)], .013, 'rubber', 8)
    g.ball(V(.125, 0, .645), .19, n, SEA); g.cyl(V(.125, 0, .74), V(.125, 0, .80), .15, n=n, mat='panelblack')
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            B = [(-.03, .425), (-.03, .795), (-.01, .82), (.34, .82), (.34, .40)]; g.loft([[V(s+(.012 if k and s < 0 else 0), y-(.012 if k and y > .7 else 0), z) for s, y in B][::-1] for z, k in ((.468, 1), (.480, 0), (.842, 0), (.855, 1))], 'acgrey')
            receiver(g, V(-.031, .612, .661), (0, 1, 0), (0, 0, 1), .355, .362, fine); receiver(g, V(.165, .821, .661), (-1, 0, 0), (0, 0, 1), .335, .362, fine)
            slope(g, [(.33, .30, .812, .478, .846), (.52, .32, .835, .476, .842), (.78, .36, .895, .486, .82), (.95, .45, .93, .51, .78), (1.08, .55, .92, .56, .72)], SEA, e=9., n=n); slope(g, [(.405, .74, .975, .466, .662), (.55, .74, .978, .466, .664), (.70, .73, .95, .478, .655), (.86, .70, .89, .51, .63)], SEA, e=6., n=n)
            g.cyl(V(.47, .880, .563), V(.402, .880, .563), .078, n=n, mat='panelblack'); g.cyl(V(.41, .880, .563), V(.4015, .880, .563), .062, n=n, mat='chrome'); g.ball(V(.424, .880, .563), .058, 18, 'glass'); g.ball(V(.415, .880, .563), .020, 10, 'lens')
            tubes(g, [(s, a, 1.335, 1.335+b, 1.335-b, 2, 2, y) for s, a, b, y in ((.50, .012, .015, .800), (.56, .030, .034, .785), (.66, .062, .055, .745), (.80, .06, .06, .755), (.92, .03, .03, .80))], SEA, 16 if fine else 8, c0=True, c1=True); g.cyl(V(.53, .800, 1.335), V(.37, .806, 1.342), .0135, .011, 10, 'fitting'); g.cyl(V(.37, .806, 1.342), V(.31, .808, 1.345), .011, .009, 10, 'steel')                         # pitot head
            W = d['pane']; p = lambda u, v, o: Vector(W.uv(u, v, o)); g.cyl(p(.36, .02, .0), p(.36, .02, .05), .022, n=12, mat='panelblack')                                              # wiper
            for a, b, e, f in ((.36, .02, .43, .58), (.41, .02, .47, .58)): g.tube([p(a, b, .044), p((a+e)/2, .3, .052), p(e, f, .026)], .0065, 6, 'panelblack')
            g.tube([p(.51, .10, .016), p(.47, .50, .016), p(.40, .93, .016)], .0075, 6, 'rubber'); g.tube([p(.50, .20, .024), p(.46, .55, .026), p(.41, .85, .024)], .0045, 5, 'panelblack')
            m = Vector(V(1.24, 1.245, 1.90)); g.loft([[tuple(m+Vector((x, y*w, z*h))) for y, z in [(math.cos(t)*.055, math.copysign(max(0, abs(math.sin(t))*.055)+.055*(abs(math.sin(t)) > .01), math.sin(t))) for t in [TAU*i/20 for i in range(20)]]] for x, w, h in ((-.028, .97, .98), (-.022, 1, 1), (.015, 1, 1), (.034, .75, .86), (.042, .3, .55))], 'acgrey'); g.cbox(m+Vector((-.0285, 0, 0)), (.002, .085, .165), 'chrome')              # mirror
            for s, z, e in ((1.60, 1.98, .085), (1.33, 1.90, .05)): g.tube([V(s, half(SHIP, s, z)-.01, z), m+Vector((0, -.03, e))], .009, 8, 'panelblack')
    z = lambda s, y=0.: topz(SNOSE, s, y); g.loft([[V(s, y, z(s, abs(y))+h) for y in ((-.20, -.1, 0, .1, .20) if h else (.20, .1, 0, -.1, -.20))] for s in (.62,) for h in (0,)]+[[V(s, y, z(s, abs(y))+.012) for y in (.20, .1, 0, -.1, -.20)] for s in (.62, .74)]+[[V(.74, y, z(.74, abs(y))) for y in (.20, .1, 0, -.1, -.20)]], 'acgrey', False, False, False)
    plate(g, [V(.65, 0, z(.65)), V(.80, 0, z(.78)), V(.79, 0, 1.575), V(.755, 0, 1.58)], (0, .016, 0), 'panelblack'); [bar(g, V(.70, q*.13, z(.70)), V(.765, q*.01, 1.55), .028, .012, 'acgrey') for q in (1, -1)]
    plate(g, [V(1.50, 0, 2.08), V(1.68, 0, 2.13), V(1.69, 0, 2.205), V(1.64, 0, 2.205)], (0, .014, 0), 'panelblack'); plate(g, [V(2.24, .10, 2.42), V(2.38, .10, 2.47), V(2.42, .10, 2.60), V(2.385, .10, 2.60)], (0, .012, 0), 'acgrey')
    P = [(.565, 1.), (.42, 1.), (.345, .985), (.305, .945), (.285, .87), (.275, .72), (.272, .3)]; se = lambda k: [V(2.225-1.03*k*math.copysign(abs(math.cos(t))**(2/3.6), math.cos(t)), 1.035*k*math.copysign(abs(math.sin(t))**(2/3.6), math.sin(t)), 0) for t in [TAU*i/(56 if fine else 24) for i in range(56 if fine else 24)]]; g.loft([[(x, y, z) for x, y, _ in se(k)] for z, k in P], SEA, False, True)
def store(g, s, y, z, fine):
    """light torpedo with its parachute pack and the straps of the rack"""
    n = 32 if fine else 14; c = lambda a, r: rg(a, r, z, z+r, z-r, 2, 2, y, n); g.loft([c(s+a, r) for a, r in ((0, .06), (.004, .10), (.025, .135), (.07, .152), (.14, .161), (.22, .162))], 'panelblack'); g.loft([c(s+a, r) for a, r in ((.22, .162), (.225, .1625), (1.95, .1625), (2.10, .155), (2.30, .130), (2.36, .120))], 'greylight'); g.loft([c(s+a, r) for a, r in ((2.36, .125), (2.37, .150), (2.62, .150), (2.68, .135), (2.69, .10))], 'acwhite')
    for a, m in ((.55, 'acyellow'), (.62, 'panelblack'), (1.22, 'fitting'), (1.84, 'fitting'), (2.37, 'fitting')): g.loft([c(s+a-.012, .1632), c(s+a-.010, .1645), c(s+a+.010, .1645), c(s+a+.012, .1632)], m)
    for k in range(4): a = TAU*(k+.5)/4; plate(g, [(-(s+t), y+r*math.cos(a), z+r*math.sin(a)) for t, r in ((2.04, .15), (2.30, .13), (2.36, .215), (2.22, .215))], (0, -.012*math.sin(a), .012*math.cos(a)), 'greylight')
def sea_sides(g, sdoor, fine):
    """port weapon pylon with its torpedo, starboard racks, rescue hoist, door rails, aft receivers, decoy launchers, tail radome, belly aerials"""
    n = 28 if fine else 12; Y, Z = 1.395, .86
    tubes(g, [(s, w, Z+o, Z+o+w*h, Z+o-w*h, 2, 2, Y) for s, w, h, o in ((3.56, .02, 1, .02), (3.575, .06, 1, .02), (3.62, .092, 1, .015), (3.72, .112, 1, 0), (3.95, .115, 1, 0), (6.30, .115, 1, 0), (6.70, .110, .95, 0), (6.95, .085, .85, 0), (7.03, .05, .7, 0), (7.045, .015, .5, 0))], SEA, n, c0=True, c1=True)
    g.loft([[V(s, y, z) for y, z in ((1.10, Z-.06), (Y, Z-.06), (Y, Z+.06), (1.10, Z+.11))] for s in (3.70, 6.70)], SEA)
    g.loft([[V(s+.0*y, y, z) for s, z in ((3.00, .66), (3.10, .665), (3.24, .72), (3.38, .84), (3.48, 1.0), (3.60, 1.05), (3.80, 1.02), (3.86, .90), (3.84, .74), (3.55, .60), (3.2, .58))][::-1] for y in (1.02, 1.22)]+[[V(s, 1.33, z) for s, z in ((3.24, .68), (3.28, .69), (3.36, .74), (3.44, .84), (3.53, .955), (3.62, .985), (3.78, .97), (3.82, .88), (3.80, .78), (3.55, .68), (3.32, .655))][::-1]], SEA)
    fine and [g.cyl(V(s, Y+.05, Z+.10), V(s, Y+.055, Z+.112), .010, n=8, mat='fitting') for s in np.arange(3.9, 6.7, .28)]
    store(g, 3.90, 1.42, .505, fine)
    for s in (4.78, 5.42):                                            # ejector rack with sway braces
        g.cyl(V(s, 1.42, .66), V(s, 1.42, .76), .022, n=10, mat='steel')
        for q in (1, -1): g.cyl(V(s+.05, 1.42+q*.02, .755), V(s+.05, 1.42+q*.135, .690), .016, .012, 8, 'fitting'); g.cyl(V(s+.05, 1.42+q*.135, .705), V(s+.05, 1.42+q*.120, .630), .010, n=8, mat='steel'); g.cyl(V(s+.05, 1.42+q*.124, .640), V(s+.05, 1.42+q*.116, .612), .024, n=10, mat='panelblack')
    g.loft([[V(s, y, z) for y, z in ((1.37, .735), (1.47, .735), (1.47, .785), (1.37, .785))] for s in (4.55, 5.70)], 'acgrey')
    y = half(SHIP, 3.06, .87); g.cyl(V(3.06, y-.01, .87), V(3.06, y+.012, .87), .098, .092, n, 'acgrey'); g.cyl(V(3.06, y, .87), V(3.06, y+.0125, .87), .070, n=n, mat='dark')
    with g.at(sc=(1, -1, 1)):                                         # ---- starboard
        slope(g, [(2.90, 1.16, 1.40, 1.02, 1.17), (2.94, 1.10, 1.54, .99, 1.205), (3.02, 1.08, 1.60, .98, 1.215), (3.84, 1.08, 1.60, .98, 1.215), (3.90, 1.10, 1.57, 1.0, 1.195)], SEA, n=n); slope(g, [(3.05, 1.0, 1.30, .72, 1.0), (3.12, 1.0, 1.36, .70, 1.0), (3.55, 1.0, 1.36, .74, 1.0), (3.72, 1.0, 1.28, .86, 1.0)], SEA, n=n)
        [g.cbox(V(2.72+.055*i+.012*k, half(SHIP, 2.75, .90+.05*k)+.003, .90+.05*k), (.040, .012, .036), 'panelblack') for i in range(5 if fine else 0) for k in (0, 1)]
        g.loft([[V(s, y, z) for y, z in ((1.30, .955), (1.44, .955), (1.44, .985), (1.30, .985))] for s in (3.0, 3.78)], 'acframe'); [g.cyl(V(s, 1.37, .90), V(s, 1.37, .96), .02, n=10, mat='steel') for s in (3.18, 3.58)]
        T = lambda k: [(s, w*k, .94, .94+h*k, .94-h*k, 2.4, 2.4, y) for s, w, h, y in ((5.72, .03, .03, 1.27), (5.74, .08, .08, 1.27), (5.80, .115, .115, 1.27), (5.90, .13, .13, 1.27), (6.24, .135, .135, 1.265), (6.32, .16, .155, 1.255), (6.70, .16, .155, 1.20), (6.82, .12, .12, 1.17), (6.86, .05, .05, 1.16))]; tubes(g, T(1), SEA, n, c0=True, c1=True); fine and [g.cyl(V(s, 1.27+.128*math.cos(a), .94+.128*math.sin(a)), V(s, 1.27+.140*math.cos(a), .94+.140*math.sin(a)), .009, n=6, mat='fitting') for s in (5.88, 6.12) for a in (.2, .8, 1.4, -.5)]
        for z, k in ((.80, .045), (2.115, .030)):                     # rails of the cabin door
            P = [half(SHIP, s, z) for s in (3.80, 6.0, 6.42)]; g.loft([[V(s, p-.02, z-k/2), V(s, p+.035, z-k/2), V(s, p+.035, z+k/2), V(s, p-.02, z+k/2)] for s, p in zip((3.80, 6.0, 6.42), P)], SEA); g.loft([[V(s, p+.036, z-k*.16), V(s, p+.0365, z-k*.16), V(s, p+.0365, z+k*.16), V(s, p+.036, z+k*.16)] for s, p in zip((3.83, 6.0, 6.40), P)], 'dark')
        # rescue hoist on its arm
        for a, b in ((4.30, 4.36), (4.62, 4.52)): g.tube(curve([V(a, .98, 2.24), V(a, 1.12, 2.40), V(b, 1.27, 2.52), V(b, 1.40, 2.58)], 5), .034, 10, 'acgrey')
        tubes(g, [(s, w, 2.62, 2.62+w, 2.62-w*1.05, 2.5, 2.5, 1.46) for s, w in ((4.06, .05), (4.068, .10), (4.10, .135), (4.16, .152), (4.42, .155), (4.425, .162), (4.46, .162), (4.465, .155), (4.70, .150), (4.76, .13), (4.79, .08))], 'acgrey', n, c0=True, c1=True)
        fine and bolts(g, V(4.058, 1.46, 2.62), .035, 6, (1, 0, 0), .007); g.cyl(V(4.44, 1.46, 2.47), V(4.44, 1.46, 2.43), .055, .045, 18, 'fitting'); g.cyl(V(4.44, 1.46, 2.44), V(4.44, 1.46, 2.29), .0035, n=6, mat='steel'); g.ball(V(4.44, 1.46, 2.345), .040, 14, 'rubber'); g.cyl(V(4.44, 1.46, 2.31), V(4.44, 1.46, 2.25), .018, n=10, mat='steel')
        g.tube(curve([V(4.44, 1.46, 2.255), V(4.41, 1.46, 2.215), V(4.44, 1.46, 2.175), V(4.475, 1.46, 2.205), V(4.468, 1.46, 2.235)], 4), .009, 8, 'steel'); g.cbox(V(4.56, 1.36, 2.79), (.20, .10, .05), 'acframe')
        if fine: [g.tube([V(s, half(SHIP, s, 2.08)-.01, 2.08), V(s, half(SHIP, s, 2.08)+.045, 2.09), V(s+.16, half(SHIP, s, 2.08)+.045, 2.09), V(s+.16, half(SHIP, s, 2.08)-.01, 2.08)], .009, 6, SEA) for s in (2.55, 2.95, 3.35)]; g.box(-3.30, -3.12, 1.172, 1.186, .80, .86, 'panelblack')
    for q in (1, -1):                                                 # ---- both sides
        with g.at(sc=(1, q, 1)):
            H = lambda s, z=1.47: half(SHIP, s, z); slope(g, [(6.60, .85, H(6.60)+.004, 1.40, 1.54), (6.75, .75, H(6.75)+.045, 1.33, 1.61), (6.95, .65, .985, 1.27, 1.67), (7.18, .55, .985, 1.255, 1.685)], SEA, (True, False), 5., n); P = [(7.18, .50), (7.18, .985), (7.47, .975), (7.70, .735), (7.70, .40)]
            g.loft([[V(s, y, z) for s, y in P][::-1] for z in (1.255, 1.685)], SEA); u = Vector(V(7.47, .975, 0))-Vector(V(7.70, .735, 0)); receiver(g, V(7.325, .981, 1.47), (-1, -.034, 0), (0, 0, 1), .27, .41, fine); receiver(g, V(7.586, .856, 1.47), -u, (0, 0, 1), .32, .41, fine)
            slope(g, [(7.70, .40, .735, 1.262, 1.678), (7.86, .35, H(7.86)+.05, 1.30, 1.64), (8.15, .3, H(8.15)+.004, 1.36, 1.58)], SEA, (False, True), 5., n)
            h = lambda s: half(SHIP, s, 1.16); B = [(8.72, h(8.72)+.02, .30), (9.34, h(9.34)+.30, .30), (9.45, h(9.45)+.02, .2)]; g.loft([[V(s, y0, .985), V(s, y1, .985), V(s, y1, 1.345), V(s, y0, 1.345)] for s, y1, y0 in B], SEA); A_ = [Vector(V(B[1][0], B[1][1], 0)), Vector(V(B[2][0], B[2][1], 0))]; e = (A_[1]-A_[0]).normalized(); N = Vector((-e.y, e.x, 0)); N = N if N.x < 0 else -N; C = (A_[0]+A_[1])/2+Vector((0, 0, 1.165))
            g.loft([[tuple(C+e*a*.125+Vector((0, 0, b*.155))+N*k) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (.002, .008)], 'fitting'); fine and [g.cbox(tuple(C+e*(-.09+.036*i)+Vector((0, 0, -.12+.048*j))+N*.009), (.016, .016, .030), 'dark') for i in range(6) for j in range(6)]                                    # decoy launcher
            for s, z in ((5.7, .62), (8.35, .66)) if fine else (): eye(g, V(s, half(SHIP, s, z)+.012, z), .028, .007, (1, 0, 0))
    g.ball(V(10.30, 0, .545), .172, n, SEA); g.cyl(V(10.30, 0, .60), V(10.30, 0, .66), .12, n=n, mat='panelblack')
    for s, y, h, c in ((4.95, .55, .16, .18), (7.35, 0, .20, .20), (9.72, 0, .22, .22), (11.35, 0, .10, .10)): blade_aerial(g, s, y, lowz(SHIP, s, y), h, c, mat=SEA, sweep=-.15)
    g.cyl(V(4.62, 0, .55), V(4.62, 0, .455), .235, n=n, mat='acframe'); g.cyl(V(4.62, 0, .46), V(4.62, 0, .40), .16, .12, n, 'panelblack'); g.cyl(V(5.55, 0, .55), V(5.55, 0, .40), .058, n=16, mat='steel'); g.cyl(V(5.55, 0, .47), V(5.55, 0, .44), .085, n=16, mat='fitting')                                                                           # sonar well, deck-landing probe
def sea_gear(g, fine):
    """fixed undercarriage: wheels on drag beams with oleo legs, faired steps with the side lamps, twin tail wheel in the naval position"""
    n = 26 if fine else 10
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            W = (3.47, 1.38, .33); wheel(g, V(*W), .33, .25, 'rubber', fine)
            slope(g, [(1.85, .85, 1.16, .62, .84), (1.88, .85, 1.205, .575, .885), (1.96, .86, 1.26, .545, .905), (2.12, .90, 1.335, .523, .915), (2.32, .96, 1.415, .510, .905), (2.52, 1.03, 1.475, .505, .868), (2.72, 1.09, 1.505, .507, .79), (2.80, 1.11, 1.507, .512, .752), (2.815, 1.13, 1.488, .532, .732)], SEA, e=8., n=n+2 if fine else n)
            g.cyl(V(2.75, 1.30, .62), V(3.36, 1.155, .37), .072, .060, n, 'acgrey'); g.cyl(V(3.30, 1.17, .395), V(3.60, 1.12, .345), .085, .075, n, 'acgrey'); g.cyl(V(3.47, 1.08, .34), V(3.47, 1.40, .33), .052, n=16, mat='fitting'); g.cyl(V(3.47, 1.20, .335), V(3.47, 1.262, .335), .135, n=n, mat='steel')
            g.cyl(V(3.60, 1.075, .98), V(3.545, 1.09, .60), .105, .098, n, 'acgrey'); g.cyl(V(3.55, 1.09, .63), V(3.542, 1.095, .575), .112, n=n, mat='fitting'); g.cyl(V(3.545, 1.09, .60), V(3.52, 1.115, .36), .056, n=n, mat='chrome'); g.cyl(V(3.54, 1.08, .40), V(3.50, 1.12, .30), .070, n=n, mat='acgrey')                                            # oleo leg
            a = V(2.30, 1.425, .79); g.loft([[(a[0]+x*k, a[1]-.02+y, a[2]+z*k) for x, z in [(.075*math.cos(t), .034*math.sin(t)) for t in [TAU*i/16 for i in range(16)]]][::-1] for y, k in ((0, 1), (.03, .92), (.05, .6))], 'lampredoff' if q > 0 else 'lampgreenoff'); g.box(a[0]-.10, a[0]+.10, a[1]-.05, a[1]-.008, a[2]-.05, a[2]+.05, 'acgrey')                 # side lamp
            pipe(g, [(2.30, 1.33, .52), (2.34, 1.43, .45), (2.38, 1.54, .435)], .013, 'fitting', 8); g.box(-2.50, -2.29, 1.53, 1.62, .425, .437, 'nonskid')                                                                                           # step
            if fine:
                eye(g, V(3.62, 1.16, .30), .036, .011, (0, 1, 0)); eye(g, V(2.95, 1.30, .515), .030, .008, (1, 0, 0)); bolts(g, V(3.47, 1.264, .335), .115, 10, (0, 1, 0), .010, .010)
                pipe(g, [(3.60, 1.17, .80), (3.64, 1.18, .60), (3.62, 1.19, .45), (3.55, 1.20, .40)], .009, 'rubber', 8); pipe(g, [(2.80, 1.33, .70), (3.0, 1.31, .61), (3.25, 1.245, .47), (3.40, 1.22, .41)], .007, 'rubber', 7); [g.cyl(V(s, y, z), V(s+.03, y-.007, z-.012), .080, n=18, mat='fitting') for s, y, z in ((2.95, 1.252, .538), (3.15, 1.205, .456))]
    g.cyl(V(8.02, 0, .60), V(8.10, 0, .50), .075, n=n, mat='acgrey'); g.cyl(V(8.06, 0, .56), V(8.17, 0, .34), .052, n=n, mat='acgrey'); g.cyl(V(8.15, 0, .38), V(8.20, 0, .26), .036, n=n, mat='chrome'); g.cyl(V(8.19, 0, .30), V(8.24, 0, .225), .055, n=n, mat='acgrey'); g.cyl(V(8.24, -.235, .225), V(8.24, .235, .225), .026, n=14, mat='fitting')
    for q in (1, -1): g.cyl(V(8.48, q*.16, .585), V(8.21, q*.055, .275), .021, n=12, mat='acgrey'); wheel(g, V(8.24, q*.145, .225), .225, .135, 'rubber', fine); g.cyl(V(7.72, q*.13, .56), V(8.17, q*.04, .33), .018, n=10, mat='acgrey')
    if fine: torque(g, (8.235, .345), (8.335, .30), (8.26, .235), (.035, .02, .03), .010); eye(g, V(8.10, 0, .285), .026, .008, (0, 1, 0)); pipe(g, [(8.0, .05, .55), (8.07, .07, .42), (8.15, .07, .32), (8.22, .07, .27)], .007, 'rubber')
def sea_office(g, d, on, fine):
    """flight deck and cabin: lining, coaming, four displays, wide centre console, overhead panel with the power levers, sticks, seats; sonar winch, operator's rack and seat behind"""
    A, sk_ = d['A'], d['skip']; i0 = d['i0']; nz = lambda r: [(x, y*.955, 1.25+(z-1.25)*.965) for x, y, z in r]; j0 = next(i for i, s in enumerate(A) if s > .25); j1 = next(i for i, s in enumerate(A) if s > 6.45); shell(g, [[nz(r) for r in d['L'][j0:j1]], [nz(r) for r in d['C'][:j1-i0]]], 'cockpit', lambda k, j, c, q: sk_(0, j+j0, c, q) if k == 0 else sk_(2, j, c, q))
    H, Y, Z = 2.0, .52, 1.08; w = lambda s, z: half(SNOSE if s < PIL else SHIP, s, z)*.95; F = .745
    g.grid([[V(s, q*w(s, F), F) for q in (-1, 1)] for s in (.92, 1.12, 1.6, 2.4, 3.4, 5.0, 6.44)], 'cockpit'); g.add([V(6.42, q*w(6.42, z), z) for q, z in ((-1, F), (1, F), (1, 1.1), (1, 1.6), (1, 2.0), (.6, 2.18), (-.6, 2.18), (-1, 2.0), (-1, 1.6), (-1, 1.1))], [tuple(range(10))], 'cockpit')
    a, b = Vector(V(1.235, 0, 1.02)), Vector(V(1.13, 0, 1.40)); v = (b-a).normalized(); u = Vector((0, -1, 0)); M = Matrix((u, v, u.cross(v))).transposed().to_4x4(); M.translation = (a+b)/2
    with g.at(M=M):
        g.add([(-.72, -.10, 0), (-.40, -.20, 0), (.40, -.20, 0), (.72, -.10, 0), (.74, .17, 0), (.52, .24, 0), (-.52, .24, 0), (-.74, .17, 0)], [tuple(range(8))], 'panelblack'); [display(g, x, .02, w_, .20, MFD[k], on) for x, w_, k in ((-.565, .185, 1), (-.29, .25, 0), (.29, .25, 3), (.565, .185, 1))]
        for x, y in ((-.075, .12), (0, .10), (.075, .12)): g.cyl((x, y, 0), (x, y, .014), .034, n=18, mat='cockpit'); g.cyl((x, y, .013), (x, y, .0145), .028, n=18, mat='glassdark'); g.box(x-.0015, x+.0015, y-.004, y+.022, .0146, .0150, 'acwhite')
        with g.at((0, -.06, 0)): switches(g, .16, .16, 21, 14 if fine else 3)
    row = lambda s, z, k: [V(s+k*abs(q)**2, q*.84, z-.13*abs(q)**3) for q in (-1, -.85, -.65, -.4, -.15, .15, .4, .65, .85, 1)]; g.grid([row(.93, 1.505, .18), row(1.05, 1.535, .13), row(1.20, 1.540, .06), row(1.245, 1.52, .03), row(1.235, 1.495, .03), row(1.12, 1.465, .03)], 'coaming', flip=True)
    g.loft([[V(s, y, z) for y, z in ((-w_, F), (w_, F), (w_, z_), (-w_, z_))] for s, w_, z_ in ((1.22, .20, 1.03), (1.42, .235, 1.0), (2.42, .235, .955))], 'panelblack')
    for i, s in enumerate((1.40, 1.66, 1.92, 2.18)):
        for j, y in enumerate((.152, 0, -.152)):
            with g.at(M=Matrix.Translation(V(s, y, 1.004-.045*(s-1.42))) @ XR): g.box(-.070, .070, -.120, .120, 0, .006, 'panelblack'); g.decal([(-.066, -.115, .0065), (.066, -.115, .0065), (.066, .115, .0065), (-.066, .115, .0065)], (0, .5, .33, .75), 'console'); fine and switches(g, .13, .22, i*7+j, 11)
    g.loft([[V(s, y, z) for y, z in ((-w_, a), (w_, a), (w_, a+.05), (-w_, a+.05))] for s, w_, a in ((1.60, .20, 2.015), (1.78, .30, 2.055), (2.45, .30, 2.10))], 'cockpit')
    for y in (-.19, 0, .19):
        with g.at(V(2.10, y, 2.076), ry=math.pi+R(-3.8)): g.box(-.31, .31, -.088, .088, 0, .004, 'panelblack'); switches(g, .58, .16, 23+int(y*50), 26 if fine else 4)
    for y, m in ((-.12, 'acwhite'), (-.045, 'acred'), (.045, 'acred'), (.12, 'acwhite')): g.cyl(V(1.70, y, 2.04), V(1.60, y, 1.955), .008, n=8, mat='fitting'); g.cyl(V(1.60, y-.022, 1.955), V(1.60, y+.022, 1.955), .014, n=10, mat=m)                                                               # power levers
    for q in (1, -1):
        p = V(H, q*Y, Z); seat(g, p)
        with g.at(p):                                                 # cyclic, collective, pedals
            g.tube(curve([(.46, 0, -.33), (.45, 0, -.20), (.38, 0, -.10), (.335, 0, .02), (.32, -.01, .10)], 5), .014, 10, 'panelblack'); g.loft([[(.32+x, -.01+y, z) for x, y in ((.022, 0), (0, .02), (-.022, 0), (0, -.02))] for z in (.07, .17)], 'rubber'); g.cbox((.325, -.02, .178), (.05, .045, .035), 'panelblack')
            g.tube(curve([(-.05, .30, -.24), (.12, .30, -.14), (.30, .30, .02), (.36, .30, .07)], 4), .016, 10, 'panelblack'); g.cyl((.29, .30, .015), (.37, .30, .08), .022, n=12, mat='rubber'); g.cbox((.40, .30, .10), (.07, .06, .045), 'panelblack')
            for e in (1, -1): g.box(.84, .855, e*.10-.040, e*.10+.040, -.27, -.17, 'acframe'); g.cyl((.85, e*.10, -.27), (.95, e*.10, -.33), .010, n=8, mat='panelblack')
        g.box(-2.90, -2.62, *sorted((q*.42, q*1.08)), F, 1.95, 'panelblack')                                                                             # racks behind the seats
        for k in range(4) if fine else (): g.box(-2.625, -2.60, *sorted((q*.46, q*1.04)), F+.08+.29*k, F+.32+.29*k, 'cockpit')
    r = random.Random(8); n_ = 36 if fine else 14; g.box(-3.62, -3.0, .30, 1.06, F, 1.75, 'cockpit')                                                                               # sensor operator on the port side
    with g.at(V(3.625, .68, 1.42), rz=math.pi/2, rx=math.pi/2): [display(g, x, y, .26, .20, MFD[k], on) for x, y, k in ((-.17, .10, 1), (.17, .10, 0))]; g.box(-.34, .34, -.20, -.17, 0, .28, 'panelblack')
    with g.at(V(4.30, .62, 1.16)): seat(g, (0, 0, 0))
    g.cyl(V(4.75, -.34, 1.18), V(4.75, .30, 1.18), .27, n=n_, mat='acframe'); [g.cyl(V(4.75, y, 1.18), V(4.75, y+.03, 1.18), .36, n=n_, mat='acgrey') for y in (-.38, .30)]; g.box(-5.10, -4.40, -.40, .36, F, F+.14, 'cockpit')                                                 # winch of the dipping sonar
    for i in range(3):
        for j in range(4): g.box(-6.40, -6.05+r.uniform(-.05, .03), -1.0+.68*i, -.36+.68*i, F+.04+.34*j, F+.34+.34*j, r.choice(('panelblack', 'cockpit', 'greylight', 'acframe'))); fine and (g.cyl(V(6.02, -.96+.68*i, F+.25+.34*j), V(6.02, -.40+.68*i, F+.25+.34*j), .009, n=6, mat='fitting'), g.cbox(V(6.018, -.80+.68*i, F+.14+.34*j), (.004, .16, .05), 'acwhite'))
    g.box(-5.95, -5.55, -1.02, -.62, F+.32, F+.40, 'gearolive'); g.box(-5.99, -5.93, -1.02, -.62, F+.40, F+.95, 'gearolive')
    for s in (3.3, 3.95, 5.02, 5.7) if fine else (): g.tube([V(s, q*w(s, z)*.985, z) for q, z in ((-1, .80), (-1, 1.2), (-1, 1.7), (-1, 1.98), (-.55, 2.14), (.55, 2.14), (1, 1.98), (1, 1.7), (1, 1.2), (1, .80))], .022, 6, 'cockpit')

def mh60(folded=False, fine=False, spin=0, tailspin=0, door=0, cockpit=0, stab=0, cone=3, look=0, on=True):
    """MH-60R Seahawk. folded 0..1: blades swing aft, tail pylon round to the port side; angles in degrees, 0 = flight"""
    g = Geo(rest=True)
    with g.at((SX, 0, 0), rest=False):
        d = sea_body(g, cockpit, door, fine); sea_deck(g, fine); sea_tail(g, float(folded), stab, tailspin, fine); sea_rotor(g, float(folded), spin, cone, fine); sea_nose(g, look+180*float(folded), d, fine); sea_sides(g, door, fine); sea_gear(g, fine); sea_office(g, d, on, fine)
        if folded > .98: crutches(g, fine)
    return g

# ------------------------------------------------------------------ painting (system python): colours, seams, stencils, wear
GULL, SOOT, INK, RED, GOLD, BLACK = (170, 172, 168), (62, 58, 53), (42, 45, 50), (142, 34, 30), (202, 148, 38), (34, 35, 37)
def shades(P, v, n, a0, a1, b0, b1, base, big=1., d=.13):
    """touch-up paint, brushed or rolled on along seams and doors, slightly off in tone"""
    r = P.r
    for _ in range(n): t = r.random(); f = r.uniform(1-d, 1+d*.9); k = (2.2 if t < .12 else 1)*big; P.patch(v, r.uniform(a0, a1), r.uniform(b0, b1), r.uniform(.05, .34)*k, r.uniform(.03, .17)*k, tuple(min(255, max(0, q*f+r.uniform(-3, 3))) for q in base), r.uniform(.30, .80), r.choice((0, 0, 0, 1.57, .5)))
def doors(P, v, n, a0, a1, b0, b1):
    """small covers, plugs and drains with the odd stain below them"""
    r = P.r
    for _ in range(n): a, b = r.uniform(a0, a1), r.uniform(b0, b1); w = r.choice((.06, .08, .11, .15, .20, .26)); h = w*r.choice((1, 1, .6, 1.5)); P.panel(v, (a, b), (w, h), w*r.choice((.5, .18, .18)), .030, latch=r.choice((0, 0, 0, 2))); r.random() < .5 and P.streak(v, a+w*r.uniform(-.4, .4), b-h/2, r.uniform(.05, .4), r.uniform(.004, .014), r.uniform(25, 90), -1.2 if v[0] in 'LR' else 0)
def grime(P, v, n, a0, a1, b0, b1, L=(.1, 1.), k=(20, 90), w=(.006, .03), ang=(-.05, .05)):
    r = P.r; [P.streak(v, r.uniform(a0, a1), r.uniform(b0, b1), r.uniform(*L), r.uniform(*w), r.uniform(*k), r.uniform(*ang)) for _ in range(n)]
def warn(P, v, pts, col): P.poly(v, pts, 'col', col)
def stencil(P, v, a, b, h, txt, ang, w=.62):
    """block letters turned by ang"""
    from livery import block
    m = block(txt, round(h*P.S['ppm']*2), w=w, pen=.18).rotate(ang, expand=True); x, y = P.p(v, a, b); P.im['col'].paste(INK, (round(x-m.width/2), round(y-m.height/2)), m)
def arrow(P, v, a, b, L, h, ang, col, txt=None, tc=INK, flip=0., edge=None):
    """arrow with lettering, pointing along ang, centred at a, b; flip = 180 on views that are drawn upside down; edge = colour of the outline"""
    c, s = math.cos(R(ang)), math.sin(R(ang)); T = lambda q, e=0.: [(a+x*c-y*s, b+x*s+y*c) for x, y in q]; S = [(-L/2, -h/2), (L/2-h*1.1, -h/2), (L/2-h*1.1, -h), (L/2, 0), (L/2-h*1.1, h), (L/2-h*1.1, h/2), (-L/2, h/2)]
    P.poly(v, T(S), 'col', col); edge and P.line(v, T(S+S[:2]), .010, edge, 'col'); m = ang if v != 'R' else 180-ang; m = (m+90) % 180-90
    if txt: P.text(v, a-h*.45*c, b-h*.45*s, h*.62, txt, tc, ang=m+flip)
def star(P, v, a, b, r, cols=((92, 99, 107), (166, 172, 175), (92, 99, 107)), turn=0.):
    from livery import insignia
    c, s = math.cos(R(turn)), math.sin(R(turn)); insignia(lambda p, col: P.poly(v, [(a+(x-a)*c-(y-b)*s, b+(x-a)*s+(y-b)*c) for x, y in p], 'col', col), a, b, r, *cols)
def hawk_paint():
    P = sk.Painter('e2d', GULL, 11); r = P.r; T = P.text; near = lambda c, f: tuple(min(255, q*f) for q in c); N1 = near(GULL, .93); FR = [.62, 1.0, 1.92, 2.78, 3.30, 3.86, 4.44, 5.22, 5.35, 6.15, 6.75, 7.35, 7.95, 8.55, 9.15, 9.75, 10.10, 10.62, 11.02, 11.60, 12.2, 12.8, 13.4, 14.0, 14.6, 15.2, 15.8, 16.4, 17.0]
    # ---- body
    for v in 'LR': shades(P, v, 260, .3, 17.3, .8, 2.7, GULL); P.poly(v, [(0, .55), (17.7, .55), (17.7, .86), (0, .92)], 'col', N1)
    for v in 'TB': shades(P, v, 260, .3, 17.3, -.9, .9, GULL); shades(P, v, 12, 6, 16, -.6, .6, GULL, 2.2)
    for v in 'LRTB':
        b0, b1 = (.55, 3.1) if v in 'LR' else (-1.06, 1.06); z0, z1 = (.92, 2.62) if v in 'LR' else (-.80, .80)
        for s in FR: P.seam(v, [(s, b0), (s, b1)], pitch=.036, both=r.random() < .7)
        for s in np.arange(2.3, 16.5, .285): P.rivets(v, [(s, z0), (s, z1)], .050, .0024, val=70)                                     # frames under the skin
        for b, a0, a1 in ((1.18, 1.0, 15.0), (1.62, .62, 16.2), (2.22, 3.3, 17.2), (2.50, 3.3, 15.6)) if v in 'LR' else ((.30, 3.3, 17), (.66, 1.0, 16), (-.30, 3.3, 17), (-.66, 1.0, 16)): P.seam(v, [(a0, b), (a1, b)], pitch=.040, both=r.random() < .5)
        warn(P, v, [(-.05, b0), (.17, b0), (.17, b1), (-.05, b1)], BLACK); P.line(v, [(.17, b0), (.17, b1)], .007)                                                   # radome cap
    y = lambda s, z: half(NOSE, s, z); S = np.linspace(.96, 1.45, 14); foot = [(1.455, 0), (1.55, .34), (1.65, .66), (1.75, .79), (1.85, .885)]; TT = [(s, y(s, 2.335)) for s in S]+[(1.65, y(1.65, 2.335)), (1.85, .92)]
    warn(P, 'T', TT+foot[::-1]+[(a, -b) for a, b in foot[1:]]+[(a, -b) for a, b in TT[::-1]], BLACK)
    for v in 'LR': warn(P, v, [(.95, 2.335), (1.85, 2.335), (1.85, 2.35), (1.75, 2.425), (1.65, 2.462), (1.455, 2.495)], BLACK)       # anti-glare panel
    for v in 'LRTB': b0, b1 = (.55, 3.1) if v in 'LR' else (-1.06, 1.06); warn(P, v, [(5.02, b0), (5.12, b0), (5.12, b1), (5.02, b1)], RED)
    for k, v in enumerate('LR'):
        T(v, 5.07, 1.86, .062, 'PROPELLER', (214, 212, 204), ang=90 if v == 'L' else 90); [arrow(P, v, a, 1.52, .30, .055, g, RED, 'DANGER', (216, 212, 204)) for a, g in ((4.80, 0), (5.34, 180))]
        P.block(v, 2.03, 1.94, .30, '601', INK, w=.62, pen=.18); P.block(v, 14.48, 1.90, .46, 'NAVY', INK, w=.74, pen=.18); star(P, v, 12.55, 1.88, .43, ((40, 48, 70), (206, 206, 200), (134, 44, 42))); T(v, 13.9, 1.56, .085, 'VAW-138', INK); T(v, 14.45, 2.24, .085, 'USS RESOLUTE', INK); T(v, 15.98, 2.30, .055, 'E-2D', INK); T(v, 15.98, 2.18, .075, '168274', INK); P.block(v, 16.75, 2.52, .17, '601', INK, w=.62, pen=.18)
        T(v, 2.36, 2.215, .046, ('LT M. AMARO  "SONAR"', 'LCDR K. LINDQVIST  "FJORD"')[k], INK); arrow(P, v, 3.08, 2.62, .44, .072, 122 if v == 'L' else 122, GOLD, 'RESCUE', INK, edge=INK)
        c = (3.42, 1.98); P.dot(v, *c, .235, 'col', INK); P.dot(v, *c, .222, 'col', (86, 96, 118)); P.dot(v, *c, .150, 'col', INK); P.dot(v, *c, .143, 'col', (150, 158, 162))        # squadron badge: night bird over a radar sweep
        for j in range(5): a = R(20+35*j); P.line(v, [c, (c[0]+.135*math.cos(a), c[1]+.135*math.sin(a))], .004, (90, 104, 128), 'col')
        warn(P, v, [(c[0]+x*.13, c[1]+y_*.13) for x, y_ in ((-1, .30), (-.45, .46), (-.12, .20), (0, .42), (.12, .20), (.45, .46), (1, .30), (.55, .05), (.22, -.12), (0, -.62), (-.22, -.12), (-.55, .05))], INK); T(v, c[0], c[1]+.186, .040, 'NIGHTJARS', (196, 178, 120)); T(v, c[0], c[1]-.186, .034, 'VAW-138', (196, 178, 120))
        for a, b, w in ((2.25, 1.55, .075), (2.42, 1.17, .070), (4.62, 1.70, .06), (3.25, 1.45, .075)): P.dot(v, a, b, w, 'col', RED); P.dot(v, a, b, w-.013, 'col', GULL); P.dot(v, a, b, .008, 'cav'); T(v, a, b-w-.03, .013, 'STATIC PORT\nKEEP CLEAN', INK)
        for a, w in ((1.55, .09), (1.86, .10), (2.20, .10), (2.62, .10), (2.75, .10), (3.05, .12), (3.62, .10), (4.05, .12), (4.35, .12)): P.panel(v, (a, 1.32), (w, .13), .035, .020); T(v, a, 1.225, .011, 'DO NOT PAINT', (150, 110, 30))
        for a, b, w, h in ((4.12, 1.12, .34, .24), (6.62, 1.55, .40, .55), (7.3, 1.35, .34, .30), (7.6, 1.95, .55, .30), (8.4, 1.5, .42, .30), (9.05, 1.95, .40, .55), (9.6, 1.35, .34, .30), (10.4, 1.45, .50, .28), (11.5, 1.30, .36, .30), (13.1, 1.25, .42, .24), (15.55, 1.75, .42, .40), (16.2, 1.95, .28, .24), (14.9, 1.38, .30, .18), (12.0, 2.40, .40, .18), (13.4, 2.40, .40, .16), (3.62, 2.42, .3, .2)): P.panel(v, (a, b), (w, h), .04, .040, latch=r.choice((0, 3, 4)))
        [P.line(v, [(a+x, b), (a, b), (a, b+y_)], .012, GOLD, 'col') for a, b, x, y_ in ((10.55, 1.05, .10, .10), (11.35, 1.05, -.10, .10), (10.55, 1.62, .10, -.10), (11.35, 1.62, -.10, -.10))]; T(v, 10.95, 1.33, .030, 'CUT HERE FOR\nEMERGENCY RESCUE', (150, 110, 30))
        doors(P, v, 46, 2.9, 15.4, 1.0, 2.5); T(v, 16.55, 1.88, .030, 'NO STEP', INK); T(v, 5.75, 2.32, .022, 'PUSH IN - TURN\nPULL OUT', INK); T(v, 5.72, 1.42, .030, 'ENTRANCE', INK) if v == 'L' else None; arrow(P, v, 4.62, 1.10, .30, .05, 0, GOLD, 'RESCUE', INK)
        P.line(v, [(5.35, 1.12), (6.15, 1.12), (6.15, 2.42), (5.35, 2.42), (5.35, 1.12)], .010) if v == 'L' else None
        for _ in range(40): T(v, r.uniform(1.4, 16), r.uniform(1.0, 2.5), r.choice((.009, .011, .014)), r.choice(('NO STEP', 'LIFT HERE', '1/4 TURN', 'GROUND HERE', 'DRAIN', 'JACK POINT', 'NO PUSH', 'HOIST POINT', 'EXT PWR 115 V', 'SEE T.O.\nBEFORE OPENING', 'FUEL VENT')), INK)
        for q in (.285, .33): P.rivets(v, [(1.93, 2.27), (2.74, 2.27), (2.74, 2.80), (2.23, 2.80), (1.93, 2.36), (1.93, 2.27)], .028, off=0)
        for s in FR: grime(P, v, 12, s-.02, s+.03, 1.0, 2.5, (.08, .55), (25, 85), (.005, .018), (-.4, 0)); grime(P, v, 5, s-.02, s+.02, 1.0, 2.6, (.1, .4), (20, 60), (.004, .010), (-1.6, -1.3))
        grime(P, v, 120, 2, 15.5, .7, 1.15, (.3, 1.8), (35, 120), (.01, .035)); grime(P, v, 40, 9.6, 12, 1.4, 2.4, (.8, 2.8), (30, 95), (.02, .06), (-.06, .03)); grime(P, v, 40, 2.0, 2.7, 2.24, 2.30, (.05, .30), (20, 70), (.004, .010), (-1.6, -1.2)); grime(P, v, 24, 15.0, 16.6, 1.2, 2.2, (.3, 1.2), (30, 90))
    for s, b in ((2.48, .43), (2.48, -.43)): P.panel('T', (s, b), (.60, .46), .08, .030); T('T', s+.42, b, .024, 'ESCAPE HATCH\nPULL HANDLE', INK, ang=0)
    for q in (1, -1): P.line('T', [(3.4, q*.44), (4.7, q*.44)], .012, INK, 'col'); T('T', 4.0, q*.60, .035, 'NO STEP', INK); [P.panel('T', (a, q*.42), (.34, .30), .04, .036) for a in (11.3, 12.0, 13.2, 14.4)]
    grime(P, 'T', 240, 3, 16, -.8, .8, (.1, 1.2), (18, 80)); grime(P, 'B', 380, 2, 16, -.7, .7, (.3, 2.2), (35, 130), (.01, .04)); doors(P, 'B', 60, 3.3, 15, -.7, .7); [P.dot('T', r.uniform(3.2, 6), r.uniform(-.7, .7), r.uniform(.01, .035), 'dirt', r.randint(15, 60)) for _ in range(90)]
    P.panel('L', (16.85, 1.62), (.30, .25), .04, .045)
    # ---- engine pods; '-' views stand upright, '+' views are drawn upside down
    for v, u in (('nl-', 0), ('nl+', 180), ('nr-', 0), ('nr+', 180)):
        X = lambda a, b, z, t, c=INK, ang=0.: T(v, a, b, z, t, c, ang=ang+u); shades(P, v, 90, 5.1, 9.5, 1.3, 3.1, GULL); out = v in ('nl-', 'nr+')
        for pts in ([(5.45, 1.35), (5.45, 3.2)], [(5.9, 1.3), (5.9, 3.2)], [(7.05, 1.70), (7.05, 3.0)], [(8.75, 1.4), (8.75, 3.0)], [(5.15, 2.42), (5.55, 2.46), (7.05, 2.62), (8.75, 2.60)], [(5.45, 1.72), (6.27, 1.69), (8.75, 1.69)], [(5.9, 2.92), (8.4, 2.92)], [(6.45, 1.70), (6.45, 2.55)], [(7.9, 1.7), (7.9, 2.6)]): P.seam(v, pts, .0045, .036)
        for a, b, w, h in ((6.18, 2.12, .44, .72), (6.76, 2.12, .46, .72), (7.47, 2.14, .62, .66), (8.32, 2.12, .60, .66), (5.68, 2.10, .32, .60), (6.4, 2.77, .55, .20), (7.5, 2.77, .60, .20), (9.1, 2.3, .34, .5)): P.panel(v, (a, b), (w, h), .06, .036, latch=5)
        warn(P, v, [(5.885, 1.62), (5.915, 1.62), (5.915, 2.66), (5.885, 2.66)], RED); arrow(P, v, 5.70, 2.78, .34, .022, 0, RED); X(5.70, 2.825, .028, 'WARNING - STAND CLEAR', RED); X(5.70, 2.735, .026, 'STARTER TURBINE PLANE', RED)
        for j in range(4): warn(P, v, [(5.28+.045*j, 2.68), (5.302+.045*j, 2.68), (5.302+.045*j, 2.86), (5.28+.045*j, 2.86)], (24, 24, 25)); P.line(v, [(5.29+.045*j, 2.68), (5.29+.045*j, 2.86)], .012)
        P.panel(v, (8.05, 2.02), (.30, .22), .02, .03); warn(P, v, [(7.95, 1.96), (8.15, 1.96), (8.15, 2.08), (7.95, 2.08)], (30, 30, 31)); X(8.05, 2.165, .015, 'IGNITER ACCESS'); P.panel(v, (6.0, 2.98), (.12, .07), .01, .02)
        arrow(P, v, 6.72, 1.52, .42, .085, 180, RED, 'DANGER', (216, 212, 204), u) if out else None; X(6.72, 1.40, .040, 'PROP AREA', RED); X(9.10, 2.62, .030, 'JET BLAST', RED); arrow(P, v, 9.1, 2.54, .30, .055, 0, RED, 'DANGER', (216, 212, 204), u)
        for a, b, t in ((6.15, 1.60, 'OIL COOLER FLAP\nACCESS DOOR'), (8.3, 1.80, 'TIE DOWN\nFITTING INSIDE'), (7.4, 1.76, 'SEAL VENT'), (7.5, 2.56, 'BLEED AIR DUCT'), (6.7, 2.56, 'ENGINE OIL\nMIL-PRF-23699'), (5.68, 2.46, 'HYD FLUID')): X(a, b, .015, t)
        doors(P, v, 26, 5.5, 9.2, 1.75, 2.9); grime(P, v, 130, 5.3, 8.8, 1.45, 2.9, (.15, 1.2), (25, 95), (.006, .03), (-.12, .04)); grime(P, v, 50, 8.6, 10, 2.1, 2.7, (.5, 1.6), (70, 170), (.02, .06)); grime(P, v, 40, 5.5, 8.9, 1.68, 1.74, (.05, .5), (40, 120), (.005, .016), (-1.6, -1.1))
    for v in ('nlt+', 'nlt-', 'nrt+', 'nrt-'): c = PY if v[1] == 'l' else -PY; [P.seam(v, [(s, c-.55), (s, c+.55)], .0045, .036) for s in (5.45, 5.9, 7.05, 8.75)]; grime(P, v, 90, 5.2, 9.5, c-.4, c+.4, (.2, 1.5), (30, 110)); [P.seam(v, [(5.2, c+q), (8.8, c+q)], pitch=.036) for q in (-.25, .25)]; v[-1] == '+' and T(v, 6.3, c, .035, 'NO STEP', INK)
    # ---- wings
    for v in ('T', 'B', 'TL', 'TR', 'BL', 'BR'):
        q = -1 if v[-1] == 'R' else 1; up = v[0] == 'T'; c = lambda y_, f: (lambda k: (k[2]+f*(k[3]-k[2]), q*y_))(cutst(WING, y_))
        if len(v) == 1: continue
        shades(P, v, 150, 7.2, 10.4, *sorted((q*1.2, q*12)), GULL)
        for y0, y1 in ((1.0, 2.88), (4.10, 7.02), (7.12, 11.95)):
            m = (y0+y1)/2; warn(P, v, [c(y0, -.02), c(m, -.02), c(y1, -.02), c(y1, .055), c(m, .055), c(y0, .055)], BLACK); P.line(v, [c(y0, .055), c(m, .055), c(y1, .055)], .004); P.rivets(v, [c(y0, .070), c(m, .070), c(y1, .070)], .030)
            for f in (.16, .30, .44, .58, .70): P.seam(v, [c(y0, f), c(m, f), c(y1, f)], pitch=.040)
        warn(P, v, [c(4.07, -.02), c(4.10, -.02), c(4.10, .70), c(4.07, .70)], (206, 206, 200))
        for y_ in np.arange(1.3, 12.0, .43): P.seam(v, [c(y_, .06), c(y_, .72)], pitch=.040, both=False); P.rivets(v, [c(y_, .78), c(y_, .985)], .036)
        for y_ in (1.05, 2.92, 4.055, 7.07, 11.85): P.line(v, [c(y_, .0), c(y_, 1)], .006)
        for y_, f in ((1.6, .37), (2.4, .37), (4.9, .37), (5.8, .37), (6.6, .37), (8.0, .37), (9.6, .37), (10.6, .37)): P.panel(v, c(y_, f), (.30, .42), .05, .036)
        for y_ in (1.4, 2.5, 4.6, 6.2, 8.2, 10.4): T(v, *c(y_, .88), .035, 'NO STEP', INK, ang=90 if q > 0 else -90)
        if up: [P.line(v, [c(a, f) for a in (1.12, 2.0, 2.86)], .012, INK, 'col') for f in (.12, .66)]; P.line(v, [c(1.12, .12), c(1.12, .66)], .012, INK, 'col'); P.line(v, [c(2.86, .12), c(2.86, .66)], .012, INK, 'col'); T(v, *c(2.0, .22), .05, 'WALKWAY', INK, ang=90 if q > 0 else -90)
        if v in ('TL', 'BR'): star(P, v, 9.05, q*8.75, .44, ((40, 48, 70), (206, 206, 200), (134, 44, 42)), 90)
        else: T(v, 9.05, q*8.75, .52, 'NAVY', INK, ang=90 if q > 0 else -90)
        doors(P, v, 40, 7.7, 9.6, *sorted((q*1.2, q*11.5))); grime(P, v, 420, 7.4, 10.2, *sorted((q*1.1, q*12)), (.1, 1.4), (18, 85), (.006, .03)); grime(P, v, 90, 8.0, 10.2, *sorted((q*2.8, q*4.6)), (.4, 1.8), (50, 150), (.02, .05))
        for y_ in np.linspace(1.05, 11.9, 150): P.dot(v, c(y_, 0)[0]+r.uniform(-.01, .02), q*y_, r.uniform(.002, .009), 'bare', r.randint(50, 200))
        for y_ in np.arange(1.3, 12, .43): grime(P, v, 3, c(y_, .1)[0], c(y_, .8)[0], q*y_-.01, q*y_+.01, (.1, .6), (30, 90), (.005, .015))
    # ---- dish
    for v in ('dm+', 'dm-'):
        s0 = DOME[0]; ring = lambda q, a0=0, a1=360: [(s0+q*math.cos(R(a)), q*math.sin(R(a))) for a in np.linspace(a0, a1, 97)]; shades(P, v, 130, 6.8, 13.6, -3.3, 3.3, GULL)
        for q, w in ((.62, .004), (1.35, .006), (2.62, .0045), (3.40, .006)): P.line(v, ring(q), w); P.rivets(v, ring(q), .06, off=.02)
        for a in range(0, 360, 30): a_ = R(a); P.seam(v, [(s0+q*math.cos(a_), q*math.sin(a_)) for q in (1.35, 3.40)], pitch=.06, both=a % 90 == 0)
        P.line(v, ring(3.52), .02, (150, 152, 149), 'col'); [P.panel(v, (s0+2.0*math.cos(R(a+15)), 2.0*math.sin(R(a+15))), (.36, .30), .04, .04) for a in range(0, 360, 60)]; T(v, s0, 2.05, .05, 'NO STEP', INK); T(v, s0, -2.05, .05, 'NO STEP', INK, ang=180)
        for _ in range(260): a = r.uniform(0, math.tau); q = r.uniform(.6, 3.5); P.streak(v, s0+q*math.cos(a), q*math.sin(a), r.uniform(.05, .6), r.uniform(.006, .04), r.uniform(15, 65), r.choice((0, a)))
    # ---- tail
    for v in ('ht+', 'ht-'):
        H_ = lambda y_, f: (lambda k: (k[0]+f*(k[1]-k[0]), y_))((lerp((15.86, 17.60), (15.93, 17.60), y_) if y_ < 1 else lerp((15.93, 17.60), (16.15, 17.58), (y_-1)/2.86))); shades(P, v, 50, 16, 17.5, .2, 3.9, GULL); warn(P, v, [H_(.35, -.03), H_(1.80, -.03), H_(3.85, -.03), H_(3.85, .075), H_(1.8, .075), H_(.35, .075)], BLACK)
        for f in (.2, .38, .55, .67): P.seam(v, [H_(.1, f), H_(2, f), H_(3.85, f)], pitch=.036)
        for y_ in np.arange(.5, 3.9, .34): P.seam(v, [H_(y_, .08), H_(y_, .68)], pitch=.036, both=False); P.rivets(v, [H_(y_, .74), H_(y_, .98)], .034)
        grime(P, v, 150, 16, 17.5, .1, 3.9, (.1, .8), (20, 85))
    for v in ('fl-', 'fl+', 'fr-', 'fr+', 'il-', 'il+', 'ir-', 'ir+'):
        u = 180 if v[-1] == '+' else 0; out = v in ('fl-', 'fr+'); big = v[0] == 'f'; b0, b1 = (-1.97, 1.36) if big else (0, 1.52); a = (lambda h: lerp((16.26,), (15.62,), (h+1.75)/1.73)[0] if h < -.02 else lerp((15.62,), (16.20,), (h+.02)/1.24)[0]) if big else (lambda h: 15.93+.39*h/1.2); shades(P, v, 26, 16, 17.5, b0, b1, GULL)
        hs = [b0+(b1-b0)*i/12 for i in range(13)]; k = [h for h in hs if h < (1.05 if big else 1.2)]; warn(P, v, [(a(h)-.05, h) for h in k]+[(a(h)+.13, h) for h in k[::-1]], BLACK)
        for s in (16.36, 16.64): P.seam(v, [(s, b0), (s, b1)], pitch=.036)
        for h in np.arange(b0+.22, b1, .30): P.seam(v, [(a(h)+.14, h), (16.65, h)], pitch=.036, both=False); P.rivets(v, [(16.74, h), (17.06, h)], .034); P.rivets(v, [(17.16, h), (17.5, h)], .034)
        if big:
            warn(P, v, [(15.9, 1.02), (17.7, 1.02), (17.7, 1.45), (15.9, 1.45)], (58, 66, 84)); warn(P, v, [(15.9, .965), (17.7, .965), (17.7, .995), (15.9, .995)], GOLD); P.seam(v, [(15.8, 1.0), (17.6, 1.0)], .004, .030)
            if out:
                for txt, s, h, sz, wd in (('ZD', 16.86, .56, .46, .72), ('8274', 16.88, -1.52, .30, .62)): stencil(P, v, s, h, sz, txt, u, w=wd)
                T(v, 16.9, -1.12, .075, 'VAW-138', INK, ang=u); T(v, 16.55, -.55, .022, 'RUDDER THROW\nKEEP CLEAR', INK, ang=u)
        else: warn(P, v, [(15.9, 1.24), (17.7, 1.24), (17.7, 1.65), (15.9, 1.65)], (58, 66, 84)); warn(P, v, [(15.9, 1.195), (17.7, 1.195), (17.7, 1.22), (15.9, 1.22)], GOLD)
        grime(P, v, 150, 15.9, 17.5, b0, b1, (.1, .9), (20, 90), (.005, .022)); [P.dot(v, a(h)+r.uniform(-.01, .02), h, r.uniform(.002, .009), 'bare', r.randint(60, 220)) for h in np.linspace(b0, k[-1], 60)]
    # ---- blades: chord to the right, radius upwards
    for v in ('bl+', 'bl-'):
        warn(P, v, [(-.35, .2), (.35, .2), (.35, 2.1), (-.35, 2.1)], (90, 99, 116)); E = lambda q: (lambda t: -(.42*t[0]+t[1]))([np.interp(q, [b[0] for b in BLADE], [b[k] for b in BLADE]) for k in (1, 4)]); Q = np.linspace(.95, 2.06, 24)
        warn(P, v, [(E(q)-.05, q) for q in Q]+[(E(q)+.034, q) for q in Q[::-1]], (172, 174, 172)); warn(P, v, [(-.35, 1.955), (.35, 1.90), (.35, 2.1), (-.35, 2.1)], (196, 194, 170)); P.line(v, [(E(q)+.034, q) for q in Q], .003)
        for w, c in ((1., (196, 194, 184)), (.80, (90, 99, 116)), (.62, (196, 194, 184)), (.46, (120, 50, 52))): warn(P, v, [(-.028+.052*w*math.cos(t), .98+.088*w*math.sin(t)) for t in np.linspace(0, math.tau, 30)], c)
        T(v, -.02, .80, .045, '4', (190, 188, 180)); grime(P, v, 60, -.15, .12, .4, 2.0, (.02, .12), (30, 110), (.004, .02), (-3, 3)); [P.dot(v, E(q)+r.uniform(-.004, .02), q, r.uniform(.001, .005), 'bare', r.randint(60, 200)) for q in np.linspace(.8, 2.05, 90)]
    # ---- pylon, scoop, cooler
    for v, u in (('ms-', 0), ('ms+', 180)):
        shades(P, v, 30, 9.4, 12.2, 3.3, 4.7, GULL); [P.seam(v, p, .004, .036) for p in ([(9.5, 4.05), (12, 4.05)], [(10.2, 3.3), (10.2, 4.7)], [(11.2, 3.4), (11.2, 4.7)], [(9.4, 3.62), (12.1, 3.62)], [(9.75, 3.4), (9.75, 4.7)], [(11.7, 3.4), (11.7, 4.7)])]
        [P.panel(v, c, d, .03, .034, latch=3) for c, d in (((10.62, 3.80), (.36, .26)), ((10.0, 3.80), (.26, .24)), ((11.45, 3.82), (.30, .24)), ((10.7, 4.36), (.50, .28)))]; T(v, 10.1, 4.52, .03, 'DOME LOCK', INK, ang=u); T(v, 11.45, 4.25, .022, 'HYD PRESSURE\nRELIEVE BEFORE SERVICING', INK, ang=u); warn(P, v, [(10.42, 3.98), (10.52, 3.98), (10.52, 4.03), (10.42, 4.03)], BLACK); grime(P, v, 130, 9.4, 12.2, 3.2, 4.7, (.05, .6), (25, 95), (.005, .02), (-1.6, .1))
    for v, u in (('sc-', 0), ('sc+', 180)):
        shades(P, v, 14, 5.1, 6.9, 2.8, 3.3, GULL); [P.seam(v, p, .004, .036) for p in ([(5.62, 2.7), (5.62, 3.4)], [(6.3, 2.7), (6.3, 3.4)], [(5.15, 2.96), (7, 2.96)])]; warn(P, v, [(5.13, 2.6), (5.22, 2.6), (5.22, 3.42), (5.13, 3.42)], RED); T(v, 5.95, 3.12, .03, 'NO STEP', INK, ang=u); grime(P, v, 60, 5, 6.8, 2.75, 3.35, (.1, .9), (25, 95))
    warn(P, 'T', [(5.13, -.60), (5.22, -.60), (5.22, .60), (5.13, .60)], RED); [P.seam('T', [(s, -.5), (s, .5)], .004, .036) for s in (5.62, 6.3)]; T('T', 5.95, 0, .05, 'NO STEP', INK)
    for v, u in (('cd-', 0), ('cd+', 180)): P.panel(v, (6.6, 1.62), (.60, .50), .04, .034, latch=5); [P.rivets(v, [(s, 1.2), (s, 2.1)], .04) for s in (6.08, 7.14)]; T(v, 6.62, 1.98, .022, 'EQUIPMENT COOLING\nKEEP CLEAR OF INLET', INK, ang=u); grime(P, v, 60, 6, 7.2, 1.2, 2.1, (.1, .8), (30, 100))
    P.save()
def fade(P, v, b0, b1, col, a0=None, a1=None):
    """soft change of paint across a view: nothing at b0, full colour at b1 and beyond"""
    x0, _ = P.p(v, P.S['v'][v][2] if a0 is None else a0, b0); x1, _ = P.p(v, P.S['v'][v][3] if a1 is None else a1, b0); x0, x1 = sorted((int(x0), int(x1))); y0, y1 = P.p(v, 0, b0)[1], P.p(v, 0, b1)[1]; lo, hi = sorted((P.p(v, 0, P.S['v'][v][4])[1], P.p(v, 0, P.S['v'][v][5])[1])); Y = np.arange(int(lo), int(hi)); t = np.clip((Y-y0)/(y1-y0), 0, 1); m = P.I.fromarray(np.repeat((t*t*(3-2*t)*255).astype(np.uint8)[:, None], x1-x0, 1)); P.im['col'].paste(tuple(col), (x0, int(lo)), m)
def heads(P, v, pts, pitch=.040):
    """row of button-head rivets with the dirt that collects round them"""
    P.rivets(v, pts, pitch, .0036, val=235); a, b = np.array(pts[0], float), np.array(pts[-1], float); n = max(1, int(np.hypot(*(b-a))/pitch)); [P.dot(v, *(a+(b-a)*(i+.5)/n+(.0012, -.0016)), .0050, 'dirt', P.r.randint(55, 130)) for i in range(n)]
def trident(P, v, c, k, col, ang=0.):
    """badge of the invented squadron"""
    q, z = math.cos(ang), math.sin(ang); T = lambda pts: [(c[0]+k*(x*q-y*z), c[1]+k*(x*z+y*q)) for x, y in pts]
    for pts in ([(-.035, -1), (.035, -1), (.035, .55), (.09, .55), (0, 1), (-.09, .55), (-.035, .55)], [(-.40, .02), (-.33, -.10), (.33, -.10), (.40, .02), (.40, .42), (.47, .42), (.37, .80), (.27, .42), (.33, .42), (.30, .04), (-.30, .04), (-.33, .42), (-.27, .42), (-.37, .80), (-.47, .42), (-.40, .42)]): warn(P, v, T(pts), col)
def sea_paint():
    SIDE, TOP, LOW, DUSK = (131, 139, 145), (106, 116, 126), (150, 156, 159), (50, 59, 76); P = sk.Painter('mh60', SIDE, 23); r = P.r; T = P.text; FR = [1.13, 1.62, 2.10, 2.42, 2.68, 3.05, 3.42, 3.74, 4.63, 5.58, 6.02, 6.44, 6.86, 7.28, 7.70, 8.12, 8.56, 9.0, 9.56, 10.12, 10.7, 11.3, 11.9, 12.22]
    # ---- body: darker from above, paler below
    for v in 'LR':
        fade(P, v, 1.62, 2.15, TOP); fade(P, v, .92, .60, LOW); fade(P, v, 1.12, 1.44, TOP, 0, 1.0); shades(P, v, 230, .3, 12.2, .6, 2.0, SIDE); shades(P, v, 40, 2, 8.4, 2.2, 2.8, TOP); shades(P, v, 40, 12.4, 14.9, 1., 3.5, SIDE)
        for s in FR: P.seam(v, [(s, .5), (s, 2.25)], pitch=.034, both=r.random() < .75); heads(P, v, [(s-.030, .5), (s-.030, 2.25)], .034)
        for a, b in zip(FR, FR[1:]):                                  # button heads on frames and stringers
            for i in range(1, round((b-a)/.19)): heads(P, v, [(a+(b-a)*i/round((b-a)/.19), .56), (a+(b-a)*i/round((b-a)/.19), 2.2)])
        for z, a0, a1 in ((.78, 1.13, 12.2), (1.42, 2.1, 3.42), (1.93, 2.1, 8.1), (1.34, 5.58, 12.2), (1.08, 5.58, 12.2), (1.62, 6.0, 10.7)): P.seam(v, [(a0, z), (a1, z)], pitch=.036, both=r.random() < .6)
        for z in np.arange(.66, 2.12, .118): heads(P, v, [(2.1, z), (12.2 if .85 < z < 1.45 else 8.0+(1.95-z)*6.0 if z > 1.4 else 11.0, z)], .042)
        P.line(v, [(.565, .5), (.560, .8), (.565, 1.1), (.60, 1.5)], .008); P.rivets(v, [(.590, .55), (.588, 1.1), (.62, 1.45)], .040); P.seam(v, [(.02, .80), (.35, .72), (.56, .70)], pitch=.036)                                                      # hinged nose cone
        warn(P, v, [(.500, .93), (.530, .93), (.530, 1.02), (.500, 1.02)], BLACK); [P.dot(v, .515, z, .006, 'up') for z in (.95, 1.0)]; [P.panel(v, (s, z), (.10, .05), .008, .02) for s, z in ((.30, .80), (.30, 1.12))]
        for c, d, l in (((3.06, 1.42), (.62, .74), 0), ((3.58, 1.30), (.24, 1.05), 4), ((2.38, 1.55), (.30, .42), 3), ((2.38, 1.06), (.34, .30), 3), ((6.23, 1.72), (.30, .24), 2), ((6.23, 1.18), (.30, .28), 3), ((8.0, 1.15), (.40, .30), 3), ((10.4, 1.28), (.36, .22), 3), ((11.0, 1.08), (.42, .22), 3), ((12.0, 1.18), (.24, .36), 4), ((9.8, 1.56), (.30, .16), 2), ((2.38, .70), (.40, .15), 2), ((4.2, .93), (.60, .16), 3), ((5.2, .70), (.44, .14), 2)): P.panel(v, c, d, .03, .036, latch=l)
        # pylon
        for pts in ([(12.62, 1.66), (13.86, 3.02), (14.12, 3.30)], [(12.92, 1.62), (14.36, 3.20)], [(13.28, 1.62), (14.78, 3.26)], [(12.3, 1.42), (13.6, 1.62), (14.0, 1.62)], [(12.55, .90), (12.70, 1.62)], [(13.1, .98), (13.2, 1.62)], [(13.05, 2.10), (14.0, 1.78)], [(13.45, 2.55), (14.38, 2.22)], [(13.85, 3.02), (14.62, 2.72)], [(14.2, 3.36), (14.95, 3.10)]): P.seam(v, pts, .0036, .034)
        for i in range(1, 9): a = lerp((12.9, 1.66), (14.3, 3.24), i/9); heads(P, v, [a, (a[0]+.52, a[1]-.18)], .038)
        for c, d in (((13.05, 1.28), (.30, .26)), ((13.55, 1.32), (.30, .24)), ((13.40, 1.98), (.22, .18)), ((14.05, 2.55), (.24, .20)), ((14.42, 3.02), (.22, .18))): P.panel(v, c, d, .03, .034, latch=2)
        warn(P, v, [(12.42, 1.49), (12.42, 1.30), (12.60, 1.38)], BLACK); fade(P, v, 3.15, 3.40, tuple(int(q*.86) for q in SIDE), 13.6, 15.38)
        # tail marking and stencils
        band_ = lambda d0, d1, L=1.5: [(13.0+.659*d, 2.05+.752*d) for d in (d0, d1)]+[(13.0+.659*d+.752*L, 2.05+.752*d-.659*L) for d in (d1, d0)]; warn(P, v, band_(1.02, 1.36), DUSK); [warn(P, v, band_(d, d+.022), GOLD) for d in (.975, 1.385)]; trident(P, v, (14.24, 2.68), .145, (186, 192, 194), -.72)
        P.block(v, 13.70, 2.24, .30, 'ZD', INK, w=.72, pen=.18)
        T(v, 13.42, 1.24, .085, 'DANGER', INK); T(v, 13.42, 1.13, .060, 'KEEP AWAY', INK); arrow(P, v, 13.92, 1.27, .34, .05, 0, INK); [T(v, 14.05, 1.50, .028, 'ROTATING TAIL ROTOR', RED)]
        # lettering of the body
        P.block(v, 1.50, .772, .185, '704', INK, w=.62, pen=.18); P.block(v, 8.44, 1.815, .165, '704', INK, w=.62, pen=.18); P.block(v, 10.28, 1.18, .30, 'NAVY', INK, w=.74, pen=.18); P.block(v, 7.86, .755, .165, 'HSM-88', INK, w=.62, pen=.17); T(v, 11.55, 1.33, .055, 'MH-60R', INK); T(v, 11.55, 1.24, .070, '168542', INK); T(v, 11.36, .93, .060, 'USS RESOLUTE', INK)
        star(P, v, *((5.98, 1.52, .20) if v == 'L' else (8.46, 1.54, .165)), ((74, 80, 88), (156, 161, 164), (74, 80, 88)))
        c = (3.06, 1.44); P.dot(v, *c, .235, 'col', INK); P.dot(v, *c, .223, 'col', (112, 122, 134)); P.dot(v, *c, .158, 'col', INK); P.dot(v, *c, .150, 'col', (150, 157, 160))                                                                              # badge: trident over the tide
        for i in range(3): P.line(v, [(c[0]-.13+.26*j/24, c[1]-.055-.030*i+.010*math.sin(j*1.05+i)) for j in range(25)], .0065, DUSK, 'col')
        trident(P, v, (c[0], c[1]+.005), .128, INK); T(v, c[0], c[1]+.190, .040, 'TIDEHUNTERS', (198, 188, 150)); T(v, c[0], c[1]-.190, .036, 'HSM-88', (198, 188, 150))
        a = 138 if v == 'L' else 138; arrow(P, v, 1.76, 1.055, .48, .105, a, SIDE, 'RESCUE', INK, edge=INK); T(v, 1.62, 1.300, .026, ('LT R. HALVORSEN  "KELP"', 'LCDR J. OKAFOR  "METRO"')[v == 'R'], INK); T(v, 2.12, 1.84, .018, 'EMERGENCY RELEASE\nPULL RING - PUSH WINDOW', INK)
        for a, b in ((2.36, 1.84), (2.44, 1.33)): P.dot(v, a, b, .038, 'col', INK); P.dot(v, a, b, .031, 'col', (152, 144, 118)); P.dot(v, a, b, .015, 'cav')                                                                                                   # pressure ports
        for i in range(3): warn(P, v, [(3.55+.006*i, 1.62-.34*(i == 9)), (3.57+.006*i, 1.62), (3.57+.006*i, 1.90), (3.55+.006*i, 1.90)], BLACK)
        warn(P, v, [(1.98, .385), (2.045, .45), (1.98, .515), (1.915, .45)], (170, 40, 34)); P.line(v, [(1.98, .395), (2.035, .45), (1.98, .505), (1.925, .45), (1.98, .395)], .004, (206, 200, 190), 'col'); T(v, 1.98, .45, .014, 'RADIATION\nHAZARD', (214, 208, 198)); warn(P, v, [(1.44, .38), (1.52, .38), (1.52, .53), (1.44, .53)], BLACK); T(v, .125, .63, .026, 'DANGER RADIATION\nKEEP 10 FT CLEAR', (150, 44, 38))
        P.line(v, [(2.02, .855), (2.02, .56)], .005); P.rivets(v, [(2.05, .86), (2.05, .56)], .03); T(v, 2.52, .70, .018, 'TIE DOWN\nNO STEP', INK); T(v, 2.86, .74, .014, 'JACK PAD', INK)
        if v == 'R': warn(P, v, [(7.0, .80), (7.11, .80), (7.11, 1.10), (7.0, 1.10)], (20, 20, 21)); P.block(v, 6.58, 1.76, .10, 'E', INK, w=.70, pen=.2); T(v, 5.70, 1.02, .020, 'OPEN  <  >  CLOSE', INK)
        else: P.dot(v, 6.92, 1.02, .075, 'col', (52, 55, 58)); P.panel(v, (6.92, 1.02), (.22, .22), .11, .03); T(v, 6.92, 1.17, .018, 'JP-5 FUEL ONLY\nGROUND BEFORE FUELING', INK); T(v, 5.09, 1.93, .018, 'SONOBUOY LAUNCHER - KEEP CLEAR WHEN ARMED', (150, 44, 38))
        for a, z in ((7.35, 1.90), (9.25, 1.62), (11.1, 1.45)): T(v, a, z, .022, 'NO STEP', INK)
        doors(P, v, 44, 2.0, 12.0, .75, 1.85); doors(P, v, 14, 12.5, 14.4, 1.1, 2.6)
        for _ in range(46): T(v, r.uniform(1.2, 12), r.uniform(.70, 1.95), r.choice((.009, .011, .014)), r.choice(('NO STEP', 'LIFT HERE', '1/4 TURN', 'GROUND HERE', 'DRAIN', 'JACK POINT', 'NO PUSH', 'HOIST POINT', 'DC PWR 28 V', 'SEE T.O.\nBEFORE OPENING', 'VENT')), INK)
        # cowl: sooted wall behind the exhaust, seams
        warn(P, v, [(6.10, 2.24), (6.40, 2.36), (6.62, 2.78), (7.05, 2.75), (7.45, 2.62), (7.9, 2.41), (8.3, 2.23), (8.62, 2.09), (8.6, 1.98), (8.0, 2.05), (7.4, 2.14), (6.9, 2.18), (6.2, 2.19)], (27, 27, 28)); [P.seam(v, p, .004, .034) for p in ([(3.02, 2.2), (3.02, 2.7)], [(3.92, 2.2), (3.92, 2.85)], [(2.0, 2.27), (3.9, 2.27)], [(5.1, 2.2), (5.1, 2.9)], [(5.9, 2.2), (5.9, 2.85)])]; T(v, 2.55, 2.38, .024, 'NO STEP', INK); P.panel(v, (3.42, 2.42), (.32, .20), .02, .03, latch=3)
        # wear: rain and oil down from the roof line, soot along the tail, dirt along the keel
        for s in FR: grime(P, v, 10, s-.02, s+.03, .75, 2.1, (.06, .50), (25, 90), (.004, .015), (-.25, .05)); grime(P, v, 6, s-.02, s+.02, .8, 2.1, (.1, .45), (20, 70), (.003, .010), (-1.6, -1.35))
        grime(P, v, 130, 3.9, 6.6, 2.02, 2.18, (.10, .95), (45, 170), (.004, .018), (-1.62, -1.30)); grime(P, v, 60, 2.2, 12, .9, 2.0, (.10, .60), (40, 130), (.003, .010), (-1.60, -1.38)); grime(P, v, 210, 6.6, 9.5, 1.50, 2.05, (.8, 3.2), (45, 150), (.02, .075), (-.14, -.05)); grime(P, v, 120, 9, 12.4, 1.2, 1.7, (.5, 2.0), (35, 120), (.02, .06), (-.12, -.04)); grime(P, v, 150, 1.2, 11.5, .56, .86, (.2, 1.5), (35, 120), (.008, .03)); grime(P, v, 90, 12.4, 14.0, 1.2, 2.9, (.2, .9), (25, 95), (.01, .05), (.0, .5)); grime(P, v, 60, 1.9, 3.0, .55, .88, (.05, .5), (30, 110), (.004, .016), (-1.6, .1))
        for _ in range(130): P.dot(v, r.uniform(1.15, 2.1), r.gauss(.86, .05), r.uniform(.001, .005), 'bare', r.randint(40, 180))
    # ---- from above and below
    for v in 'TB':
        fade(P, v, 0, .0001, TOP if v == 'T' else LOW); fade(P, v, 0, -.0001, TOP if v == 'T' else LOW); shades(P, v, 200, .4, 12.2, -1, 1, TOP if v == 'T' else LOW)
        for s in FR: P.seam(v, [(s, -1.2), (s, 1.2)], pitch=.034, both=r.random() < .6)
        for b in (-.98, -.76, -.38, .38, .76, .98): P.seam(v, [(1.6 if abs(b) > .5 else 2.0, b), (7.0 if abs(b) > .5 else 12.2, b)], pitch=.036, both=False)
    for s in (2.42, 3.02, 3.92, 5.10, 5.90, 6.62, 7.45): P.line('T', [(s, -.86), (s, .86)], .0055)
    P.line('T', [(5.1, 0), (8.6, 0)], .005); [P.line('T', [(5.2, q), (6.7, q)], .012, INK, 'col') for q in (-.44, .44)]; [T('T', s, y, .040, 'NO STEP', INK) for s, y in ((3.4, .62), (3.4, -.62), (6.9, .3), (6.9, -.3), (9.3, 0), (11, 0))]; T('T', 5.45, -.30, .05, 'WALKWAY', INK); warn(P, 'T', [(6.0, .12), (6.32, .12), (6.32, .30), (6.0, .30)], (104, 98, 62)); [P.panel('T', c, d, .03, .034, latch=3) for c, d in (((3.40, .24), (.46, .30)), ((3.40, -.24), (.46, .30)), ((6.35, -.3), (.40, .30)), ((7.1, .28), (.40, .30)), ((7.1, -.28), (.40, .30)), ((2.55, 0), (.30, .40)), ((.95, .62), (.20, .28)), ((.95, -.62), (.20, .28)))]
    ring = lambda a, b, q: [(a+q*math.cos(t), b+q*math.sin(t)) for t in np.linspace(0, math.tau, 40)]; [P.line('T', ring(.36, -.20, q), w) for q, w in ((.125, .004), (.095, .0032))]; P.rivets('T', ring(.36, -.20, .110), .026, .0034, val=220); P.block('T', .40, .27, .11, '04', INK, w=.62, pen=.18); P.line('T', [(.60, -.8), (.575, -.4), (.565, 0), (.575, .4), (.60, .8)], .008); P.rivets('T', [(.63, -.8), (.605, -.4), (.595, 0), (.605, .4), (.63, .8)], .038); P.seam('T', [(.82, -.95), (.79, -.4), (.78, 0), (.79, .4), (.82, .95)], pitch=.034)
    P.rivets('T', [(1.42, -.05), (1.42, .05)], .02); grime(P, 'T', 230, 1.6, 12, -.9, .9, (.1, 1.2), (20, 90)); grime(P, 'T', 150, 6.5, 12.4, -.45, .45, (.6, 2.6), (40, 130), (.02, .07)); grime(P, 'B', 420, 1.2, 12, -.95, .95, (.3, 2.2), (40, 140), (.01, .045)); doors(P, 'B', 60, 1.4, 11, -.7, .7); [P.dot('T', r.uniform(2.5, 7), r.uniform(-.8, .8), r.uniform(.01, .04), 'dirt', r.randint(15, 70)) for _ in range(120)]; [P.panel('B', (s, 0), (.5, .6), .05, .036, latch=4) for s in (3.7, 6.1, 7.0)]
    # ---- engines; '-' views upright, '+' views drawn upside down
    for v, u in (('el-', 0), ('el+', 180), ('er-', 0), ('er+', 180)):
        X = lambda a, b, z, t, c=INK, ang=0.: T(v, a, b, z, t, c, ang=ang+u); out = v in ('el-', 'er+'); fade(P, v, 2.42, 2.76, TOP); shades(P, v, 34, 4.3, 6.4, 2.2, 2.8, SIDE)
        for pts in ([(4.52, 2.1), (4.52, 2.9)], [(4.64, 2.1), (4.64, 2.9)], [(5.34, 2.1), (5.34, 2.9)], [(5.98, 2.1), (5.98, 2.9)], [(6.42, 2.1), (6.42, 2.9)], [(4.64, 2.50), (6.42, 2.48)], [(5.34, 2.30), (6.42, 2.30)]): P.seam(v, pts, .0042, .032)
        k = -1 if v[-1] == '+' else 1; warn(P, v, [(4.66, 2.80), (4.83, 2.80), (5.24, 2.50), (4.83, 2.20), (4.66, 2.20), (5.07, 2.50)], RED); X(4.93, 2.665, .078, 'JET', (214, 210, 202), -36*k); X(4.92, 2.345, .078, 'INTAKE', (214, 210, 202), 36*k); arrow(P, v, 5.52, 2.60, .34, .058, 180, RED, 'DANGER', (214, 210, 202), u)
        for c, d in (((5.66, 2.62), (.46, .22)), ((5.66, 2.40), (.46, .14)), ((6.20, 2.40), (.30, .24)), ((6.20, 2.65), (.26, .20))): P.panel(v, c, d, .03, .034, latch=3)
        for a, b, t in ((5.66, 2.45, 'ENGINE OIL\nMIL-PRF-23699'), (6.2, 2.30, 'NO STEP'), (5.2, 2.25, 'FIRE ACCESS'), (6.55, 2.62, 'HOT')): X(a, b, .018, t)
        doors(P, v, 8, 5.3, 6.3, 2.25, 2.75); grime(P, v, 90, 4.6, 6.4, 2.2, 2.8, (.1, .8), (25, 100), (.004, .02), (-.1, .1)); grime(P, v, 110, 6.0, 6.45, 2.15, 2.85, (.2, .7), (70, 190), (.015, .05)); grime(P, v, 30, 4.6, 6.3, 2.3, 2.45, (.05, .3), (40, 120), (.003, .010), (-1.6*k, -1.4*k) if k > 0 else (1.4, 1.6))
    for v in ('elt+', 'elt-', 'ert+', 'ert-'): c = .965 if v[1] == 'l' else -.965; fade(P, v, c-9, c-8, TOP if v[-1] == '+' else SIDE); [P.seam(v, [(s, c-.4), (s, c+.4)], .0042, .032) for s in (4.52, 4.64, 5.34, 5.98, 6.42)]; P.seam(v, [(4.64, c), (6.42, c)], pitch=.034); grime(P, v, 70, 4.4, 6.4, c-.3, c+.3, (.2, 1.0), (30, 110)); grime(P, v, 60, 6.0, 6.45, c-.3, c+.3, (.2, .7), (70, 190), (.015, .05)); T(v, 5.65, c, .035, 'NO STEP', INK)
    # ---- stabilator: span to the right, trailing edge up; the lettering reads from behind
    for v in ('st+', 'st-'):
        shades(P, v, 40, -2.1, 2.1, -14.3, -13.5, SIDE); [P.seam(v, [(-2.2, b), (2.2, b)], pitch=.034) for b in (-13.62, -14.20)]; [P.seam(v, [(q*y, -13.5), (q*y, -14.33)], pitch=.034) for q in (1, -1) for y in (.30, 2.05)]; warn(P, v, [(-2.25, -13.40), (2.25, -13.40), (2.25, -13.50), (-2.25, -13.50)], (64, 68, 72))
        for q in (1, -1):
            for y in (.92, 1.56): P.dot(v, q*y, -14.255, .036, 'col', (28, 29, 30)); P.dot(v, q*y+.05, -14.255, .036, 'col', (28, 29, 30))                                                                                                                        # hand holes
            T(v, q*1.25, -14.29, .022, 'NO STEP', INK, ang=180 if v == 'st+' else 0)
        stencil(P, v, -1.32 if v == 'st+' else 1.32, -13.92, .34, '704', 180 if v == 'st+' else 0, w=.66)
        grime(P, v, 160, -2.1, 2.1, -14.3, -13.5, (.05, .5), (25, 100), (.004, .02), (-1.7, -1.4))
    # ---- blades
    for v in ('bl+', 'bl-'):
        base = (66, 72, 78) if v == 'bl+' else (75, 81, 87); warn(P, v, [(1, -.31), (8.25, -.31), (8.25, .31), (1, .31)], base); shades(P, v, 60, 1.5, 8, -.25, .25, base); LE = [(q, .5*np.interp(q, [b[0] for b in RB], [b[1] for b in RB])) for q in np.linspace(1.3, 8.18, 90)]
        warn(P, v, [(q, b+.02) for q, b in LE]+[(q, b-.055) for q, b in LE[::-1]], (88, 90, 91)); P.line(v, [(q, b-.055) for q, b in LE], .0028); [P.line(v, [(s, -.3), (s, .3)], .0032) for s in (7.60, 1.95, 4.75)]; [P.line(v, [(s, -.20), (s, -.27)], .003) for s in (4.0, 5.1, 6.2)]; P.line(v, [(4.0, -.20), (6.2, -.20)], .003); T(v, 2.4, -.05, .030, 'NO STEP - NO PUSH', (150, 152, 150)); T(v, 2.7, .08, .018, 'P/N 70150-09100   S/N A007-2214', (140, 142, 140))
        warn(P, v, [(8.02, -.31), (8.25, -.31), (8.25, .31), (8.02, .31)], (150, 146, 118)); grime(P, v, 150, 1.4, 8, -.24, .24, (.03, .22), (25, 100), (.004, .02), (-1.8, -1.3)); [P.dot(v, q+r.uniform(-.04, .04), b-abs(r.gauss(0, .02)), r.uniform(.001, .006), 'bare', r.randint(60, 220)) for q, b in LE for _ in range(4) if q > 3]
    for v in ('tb+', 'tb-'):
        warn(P, v, [(.15, -.17), (1.7, -.17), (1.7, .17), (.15, .17)], (68, 74, 81)); warn(P, v, [(.60, .062), (1.7, .062), (1.7, .17), (.60, .17)], (88, 90, 91)); warn(P, v, [(1.58, -.17), (1.7, -.17), (1.7, .17), (1.58, .17)], (150, 146, 118)); P.line(v, [(.60, .062), (1.7, .062)], .0028); T(v, .95, -.03, .022, 'NO PUSH', (150, 152, 150)); grime(P, v, 40, .4, 1.6, -.12, .12, (.02, .12), (30, 110), (.004, .014), (-1.8, -1.3)); [P.dot(v, r.uniform(.7, 1.66), .13-abs(r.gauss(0, .015)), r.uniform(.001, .004), 'bare', r.randint(60, 220)) for _ in range(120)]
    P.save()

# ------------------------------------------------------------------ materials, self-check
def materials_():
    """painted skins and the few clean aircraft paints that materials.build() does not have"""
    import materials as m
    m.aircraft(HAWK, 'e2d', rough=.40, grime=1.25); m.aircraft(SEA, 'mh60', rough=.45, grime=1.3); m.flat('spinner', (.013, .014, .016), .46); m.paint('acred', 'skin', (.40, .026, .020), rough=.44, rust=0., bevel=0., relief=.5); m.paint('acyellow', 'skin', (.60, .36, .03), rough=.46, rust=0., bevel=0., relief=.5); m.flat('soot', (.012, .011, .010), .85); m.flat('lensred', (.42, .012, .008), .14, 0, .10); m.paint('foldmetal', 'skin', (.34, .31, .22), rough=.50, rust=0., bevel=0., relief=.6, metal=.4); m.paint('turret', 'skin', (.105, .110, .108), rough=.50, rust=0., bevel=0., relief=.4); m.flat('mast', (.55, .54, .51), .30, 1.); m.flat('lampredoff', (.30, .012, .010), .12); m.flat('lampgreenoff', (.012, .16, .075), .12)

# for the game: how far every part of rig() may go from the default state (gear down, wings and rotors spread): degrees about its local y, None = turns endlessly, three values = metres along that local axis
RANGE = dict(e2d={'gearN': (0, 92), 'gearM.': (0, 90), 'twistM.': (0, 90), 'doorN1': (-131, 0), 'doorN2.': (-96, 0), 'doorM..1': (-62, 0), 'doorM..2': (-58, 0), 'launchbar': (0, 50), 'holdback': (-10, 10), 'door': (0, 122), 'hook': (0, 52), 'flap..': (-30, 0), 'aileron.': (-20, 25), 'elev.': (-20, 25), 'rudder...': (-30, 30), 'rudtab...': (-24, 24), 'fold.': (0, 120), 'dome': None, 'prop.': None, 'blade..': (-60, 26), 'wheel.': None},
    mh60={'rotor': None, 'tailrotor': None, 'foldB.': (0, 150), 'foldT': (0, 180), 'foldS.': (0, 92), 'stabilator': (-39, 38), 'doorC.': (0, 75), 'cabindoor': ('X', -1.19, 0), 'turret': (-180, 180), 'wheel.': None})
def inward(me):
    """number of closed shells of a built mesh that face inwards (negative volume): they would take the paint of the other side, and a game does not draw them"""
    up = list(range(len(me.vertices))); C = {}
    def top(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for p in me.polygons:
        for q in p.vertices[1:]: up[top(q)] = top(p.vertices[0])
    for p in me.polygons: C.setdefault(top(p.vertices[0]), []).append(p)
    n = 0
    for k, P in C.items(): e = [q for p in P for q in p.edge_keys]; n += len(e) == 2*len(set(e)) and sum((p.center-me.vertices[k].co).dot(p.normal)*p.area for p in P) < -3e-10
    return n
def check():
    """main dimensions within 2 per cent, triangle limits, moving parts, wheels on the deck, signs of the control surfaces"""
    bad = []; verts = lambda g, *n: np.array([g.v[i] for f, c in zip(g.f, g.p) if not n or c in n for i in f]); tri = lambda g: sum(len(f)-2 for f in g.f)
    def ok(what, a, b, tol=None): f = abs(a-b) <= (abs(b)*.02 if tol is None else tol); print('%-4s %-36s %9.3f  should be %9.3f' % ('ok' if f else 'BAD', what, a, b)); f or bad.append(what)
    def most(what, a, b): print('%-4s %-36s %9.2f  at most   %9.2f' % ('ok' if a <= b else 'BAD', what, a, b)); a <= b or bad.append(what)
    def has(what, g, names): m = [n for n in names.split() if n not in g.piv]; print('%-4s %-36s %s' % ('BAD' if m else 'ok', what, m or '%d moving parts' % len(g.piv))); m and bad.append(what)
    E = {(a, b): e2d(folded=a, fine=b) for a in (0, 1) for b in (0, 1)}; M = {(a, b): mh60(folded=a, fine=b) for a in (0, 1) for b in (0, 1)}
    for n, D in (('E-2D', E), ('MH-60R', M)): most(n+' triangles, film', max(tri(D[a, 1]) for a in (0, 1)), 250000); most(n+' triangles, game', max(tri(D[a, 0]) for a in (0, 1)), 70000)
    g = E[0, 1]; v = verts(g); ok('E-2D length', np.ptp(v[:, 0]), 17.6); ok('E-2D span', np.ptp(v[:, 1]), 24.56); ok('E-2D height', v[:, 2].max(), 5.58); ok('E-2D dish across', np.ptp(verts(g, 'dome')[:, 1]), 7.32)
    ok('E-2D propeller across', 2*np.hypot(*(verts(g, *['bladeL%d' % k for k in range(1, 9)])-(0, PY, PZ))[:, 1:].T).max(), 4.1); ok('E-2D folded width', np.ptp(verts(E[1, 1], 'foldL', 'foldR', 'aileronL', 'aileronR')[:, 1]), 8.94)
    has('E-2D parts', g, 'gearN gearML gearMR launchbar holdback doorN1 door hook flapIL flapIR flapOL flapOR aileronL aileronR elevL elevR rudderfL1 rudderfR1 rudderiR1 foldL foldR dome propL propR wheel1 wheel2 wheel3 wheel4')
    g = M[0, 1]; ok('MH-60R nose to end of the pylon', SX-verts(g, 'foldT')[:, 0].min(), 15.26); ok('MH-60R rotor across', 2*np.linalg.norm(verts(g, 'foldB1')-(SX-MASTP[0], 0, MASTP[2]), axis=1).max(), 16.36); ok('MH-60R tail rotor across', 2*np.linalg.norm(verts(g, 'tailrotor')-(SX-TRP[0], *TRP[1:]), axis=1).max(), 3.35)
    ok('MH-60R height, tail rotor turning', TRP[2]+1.675*math.cos(R(CANT)), 5.18); ok('MH-60R tailplane span', np.ptp(verts(g, 'foldSL', 'foldSR')[:, 1]), 4.38); ok('MH-60R folded width', np.ptp(verts(M[1, 1])[:, 1]), 3.26); has('MH-60R parts', g, 'rotor tailrotor foldB1 foldB2 foldB3 foldB4 foldT foldSL foldSR stabilator doorCL doorCR cabindoor turret wheel1 wheel2 wheel3 wheel4')
    for n, D in (('E-2D', E), ('MH-60R', M)): [ok(n+' lowest point of '+w, verts(D[k, 1], w)[:, 2].min(), 0, .012) for k in (0, 1) for w in ('wheel1', 'wheel2', 'wheel3', 'wheel4')]; ok(n+' lowest point of all', min(verts(g)[:, 2].min() for g in D.values()), 0, .012)
    for n, D in (('e2d', E), ('mh60', M)): miss = [p for p in D[0, 1].piv if sum(bool(re.fullmatch(k, p)) for k in RANGE[n]) != 1]; print('%-4s %-36s %s' % ('BAD' if miss else 'ok', n+' every part has one range', miss)); bad.extend(miss)
    for g, h, L in ((E[0, 1], e2d(folded=1, fine=1, gear=False, door=122, hook=52, pitch=46), dict(gearN=92, gearML=90, gearMR=90, doorN1=-131, doorN2L=-96, doorN2R=-96, doorMLo1=-62, doorMRi2=-58, door=122, hook=52, foldL=120, foldR=120, bladeL1=-20, bladeR4=-20)), (M[0, 1], mh60(folded=1, fine=1, cockpit=75), dict(foldT=180, doorCL=75, doorCR=75))):
        for n, a in L.items(): F = g.piv[n][1]; W = np.array(F @ Matrix.Rotation(R(a), 4, 'Y') @ F.inverted()); ok('rig %s turned by %d is the built one' % (n, a), np.abs(verts(g, n)@W[:3, :3].T+W[:3, 3]-verts(h, n)).max(), 0, .04 if n[:5] == 'blade' else .003)
    for n, g in (('E-2D', E[0, 1]), ('MH-60R', M[0, 1]), ('MH-60R folded', M[1, 1])): ok(n+' closed shells inside out', inward(g.obj('check').data), 0, 0)
    a, b = E[0, 0], e2d(flaps=20, ail=20, elev=20, rud=20); z = lambda n, k=2: (verts(b, n)-verts(a, n))[:, k].mean()
    for n, k, s in (('flapIL', 2, -1), ('flapIR', 2, -1), ('flapOL', 2, -1), ('flapOR', 2, -1), ('aileronL', 2, -1), ('aileronR', 2, 1), ('elevL', 2, -1), ('elevR', 2, -1), ('rudderfL1', 1, -1), ('rudderfR1', 1, -1), ('rudderiR1', 1, -1)): ok('E-2D %s at +20 moves %s' % (n, 'yz'[k-1]), np.sign(z(n, k)), s, 0)
    print('FAILED: '+', '.join(bad) if bad else 'all good'); return not bad
if __name__ == '__main__':
    if 'paint' in sys.argv: [f() for k, f in (('e2d', hawk_paint), ('mh60', sea_paint)) if k in sys.argv or not {'e2d', 'mh60'} & set(sys.argv)]
    else: needs('blender'); sys.exit(not check())
