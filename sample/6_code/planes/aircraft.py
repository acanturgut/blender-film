"""Air wing: F/A-18E, E-2D, MH-60R. Local frame: x forward, y left, z up, z = 0 on the deck."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import numpy as np
import math, random
from contextlib import contextmanager
from mathutils import Vector, Matrix
from meshkit import Geo, circle, TAU
from layout import DECAL

R = math.radians

def table(T, s):
    """smooth (Catmull-Rom) lookup of a station table, first column = station"""
    if s <= T[0][0]: return T[0][1:]
    if s >= T[-1][0]: return T[-1][1:]
    i = max(k for k in range(len(T)-1) if T[k][0] <= s)
    a, b = T[i], T[i+1]; h = b[0]-a[0]; t = (s-a[0])/h
    p, q = T[i-1] if i else a, T[i+2] if i+2 < len(T) else b
    out = []
    for k in range(1, len(a)):
        m0 = (b[k]-p[k])/(b[0]-p[0]); m1 = (q[k]-a[k])/(q[0]-a[0])
        out.append((2*t**3-3*t*t+1)*a[k]+(t**3-2*t*t+t)*h*m0+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*h*m1)
    return out

def ring(x, w, zm, zt, zb, nt, nb, yc=0, n=28):
    out = []
    for i in range(n):
        a = TAU*i/n; c, s = math.cos(a), math.sin(a); e = 2/(nt if s >= 0 else nb)
        out.append((x, yc+max(w, .002)*math.copysign(abs(c)**e, c), zm+((zt-zm) if s >= 0 else (zm-zb))*math.copysign(abs(s)**e, s)))
    return out

def body(g, T, X0, mat, s0=None, s1=None, ds=.3, n=28, caps=(True, True), hole=None, cut=()):
    s0 = T[0][0] if s0 is None else s0; s1 = T[-1][0] if s1 is None else s1
    k = max(2, int((s1-s0)/ds)); st = sorted({s0+(s1-s0)*i/k for i in range(k+1)} | {t[0] for t in T if s0 < t[0] < s1} | (set(hole[:2]) if hole else set()) | ({q/20 for q in range(round(20*min(c[0] for w in cut for c in w))-2, round(20*max(c[0] for w in cut for c in w))+3)} if cut else set()), reverse=True); v0 = len(g.v); R_ = [ring(X0-s, *table(T, s), n=n) for s in st]; f0 = len(g.f)
    if hole:                                                          # (from, to, half width): the top is left open there
        q = n//8
        for s, r in zip(st, R_):
            if hole[0]-1e-6 <= s <= hole[1]+1e-6: z = skin_z(T, s, hole[2]); r[q] = (X0-s, hole[2], z); r[n//2-q] = (X0-s, -hole[2], z)
    g.loft(R_, mat, *caps)
    if cut:                                                           # real openings behind the window panes (station, angle), both sides
        def inside(s, q, P): return all((b[0]-a_[0])*(q-a_[1])-(b[1]-a_[1])*(s-a_[0]) > 0 for a_, b in zip(P, P[1:]+P[:1]))
        for i in range(len(g.f)-1, f0-1, -1):
            if len(g.f[i]) == 4:
                k = [(j-v0) % n for j in g.f[i]]; s = sum(st[(j-v0)//n] for j in g.f[i])/4; q = (sum(k)/4 if max(k)-min(k) < n/2 else 0)*360/n
                if any(inside(s, q, P) or inside(s, 180-q, P) for P in cut): del g.f[i], g.m[i], g.p[i]
    if hole:
        for i in range(len(g.f)-1, f0-1, -1):
            c = [g.v[j] for j in g.f[i]]; m = sum(v[0] for v in c)/len(c)
            if len(c) == 4 and X0-hole[1] < m < X0-hole[0] and all(abs(v[1]) < hole[2]+1e-4 and v[2] > 2.55 for v in c): del g.f[i], g.m[i], g.p[i]

def skin_z(T, s, y):
    """height of the upper skin at a distance from the centre line"""
    w, zm, zt, zb, nt, nb, *yc = table(T, s); return zm+(zt-zm)*max(0., 1-(abs(y)/w)**nt)**(1/nt)

def surf_y(T, s, z):
    """half-width of a body at station s and height z"""
    w, zm, zt, zb, nt, nb, *yc = table(T, s)
    n, h = (nt, zt-zm) if z >= zm else (nb, zm-zb)
    return (yc[0] if yc else 0)+w*max(0, 1-min(1, abs(z-zm)/h)**n)**(1/n)

def side_decal(g, T, X0, s0, s1, z0, z1, cell, side=1, eps=.006, n=4):
    """wrap an atlas cell onto the flank of a body; reads correctly from outside on both sides"""
    def f(a, b): s, z = s0+(s1-s0)*(a if side > 0 else 1-a), z0+(z1-z0)*b; return X0-s, side*(surf_y(T, s, z)+eps), z            # left flank: nose is on the viewer's left
    lay(g, f, cell, n, n)

def skin(T, X0, s, a, eps=0):
    """point on a body at station s and ring angle a (0 = left side, 90 = top)"""
    w, zm, zt, zb, nt, nb, *yc = table(T, s); a = R(a); c, q = math.cos(a), math.sin(a); e = 2/(nt if q >= 0 else nb); h = (zt-zm) if q >= 0 else (zm-zb)
    y, z = w*math.copysign(abs(c)**e, c), h*math.copysign(abs(q)**e, q); n = Vector((0, y/max(w, .01)**2, z/max(h, .01)**2)).normalized()
    return Vector((X0-s, (yc[0] if yc else 0)+y, zm+z))+n*eps

def pane(g, T, X0, quad, mat='glass', frame=None, eps=.012, n=(7, 6), w=.022):
    """curved window: quad of (station, angle) corners, front-low, aft-low, aft-high, front-high"""
    A, B, C, D = quad; L = lambda p, q, t: (p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t)
    rows = [[tuple(skin(T, X0, *L(L(A, B, i/n[0]), L(D, C, i/n[0]), j/n[1]), eps)) for i in range(n[0]+1)] for j in range(n[1]+1)]
    g.grid(rows, mat, flip=A[0] < B[0])
    if frame: g.tube(rows[0]+[r[-1] for r in rows[1:]]+rows[-1][::-1][1:]+[r[0] for r in rows[::-1][1:]], w, 6, frame)

FOILC = [1, .9, .75, .55, .35, .18, .07, .015]
def foil(c): return 5*(.2969*c**.5-.126*c-.3516*c*c+.2843*c**3-.1015*c**4)

def wing(g, st, X0, mat, flap=0, slat=0, caps=(True, True)):
    """st: (y, z, leading edge s, trailing edge s, max thickness)"""
    rings = []
    for y, z, le, te, t in st:
        ch = te-le; r = []
        for up in (1, -1):
            for c in (FOILC if up > 0 else [0]+FOILC[::-1][:-1]):
                h = foil(c)*t/2*up; dz = -max(0, c-.74)*ch*math.tan(R(flap))-max(0, .16-c)*ch*math.tan(R(slat))
                r.append((X0-(le+c*ch), y, z+h+dz))
        rings.append(r)
    g.loft(rings, mat, *caps)

@contextmanager
def hinge(g, name, a, b, ang=0):
    """movable part turning about the line a -> b, already deflected by ang degrees"""
    a, b = Vector(a), Vector(b); ax = (b-a).normalized()
    with g.part(name, a, ax), g.at(M=Matrix.Translation(a) @ Matrix.Rotation(R(ang), 4, ax) @ Matrix.Translation(-a), rest=False): yield

def seg(g, st, X0, mat, c0=0., c1=1., n=8, caps=(True, True)):
    """closed airfoil slice between chord fractions c0 and c1"""
    cs = [c0+(c1-c0)*(1-math.cos(math.pi*i/n))/2 for i in range(n+1)]
    g.loft([[(X0-(le+c*(te-le)), y, z+foil(c)*t/2) for c in reversed(cs)]+[(X0-(le+c*(te-le)), y, z-foil(c)*t/2) for c in (cs[1:] if c0 == 0 else cs)] for y, z, le, te, t in st], mat, *caps)

def cut(st, y):
    """wing station interpolated at span y"""
    for a, b in zip(st, st[1:]):
        if a[0] <= y <= b[0]: t = (y-a[0])/(b[0]-a[0]); return tuple(p+(q-p)*t for p, q in zip(a, b))

def span(st, a, b): return [cut(st, a)]+[s for s in st if a+.01 < s[0] < b-.01]+[cut(st, b)]

def lay(g, f, cell, nu=8, nv=5):
    """marking laid on a curved surface: f(u, v) -> point, u to the right, v up"""
    u0, v0, u1, v1 = cell; L = lambda a, b, t: a+(b-a)*t; m = g.M.determinant() < 0
    for i in range(nu):
        for j in range(nv): a, b, c, d = i/nu, (i+1)/nu, j/nv, (j+1)/nv; A, B = (1-b, 1-a) if m else (a, b); g.decal([f(a, c), f(b, c), f(b, d), f(a, d)], (L(u0, u1, A), L(v0, v1, c), L(u0, u1, B), L(v0, v1, d)))
def on_wing(st, X0, s, y, up=1, eps=.004): _, z, le, te, t = cut(st, y); return (X0-s, y, z+up*(foil(min(max((s-le)/(te-le), 0), 1))*t/2+eps))

def chordpt(st, X0, c, k): y, z, le, te, t = st[k]; return (X0-(le+c*(te-le)), y, z)

def wheel(g, p, r, w, mat='rubber', fine=False):
    """grooved tyre on a bolted, dished hub; fine = close-up quality"""
    x, y, z = p; n = 56 if fine else 24
    with g.part('wheel#', p), g.at((x, y-w/2, z), rx=-math.pi/2):
        half = [(r*.56, w*.10), (r*.60, w*.03), (r*.70, 0), (r*.785, 0), (r*.80, -w*.012), (r*.82, -w*.012), (r*.835, w*.002), (r*.89, w*.03), (r*.955, w*.09), (r*.988, w*.19)]; tread = [q for c in ((.31, .44, .56, .69) if fine else (.36, .64)) for q in ((r, w*(c-.026)), (r*.962, w*(c-.016)), (r*.962, w*(c+.016)), (r, w*(c+.026)))]
        g.lathe(half+tread+[(a, w-b) for a, b in half[::-1]], n, mat, False, False)
        hub = [(r*.575, w*.11), (r*.565, w*.06), (r*.53, w*.055), (r*.505, w*.10), (r*.49, w*.19), (r*.40, w*.25), (r*.24, w*.21), (r*.215, w*.08), (r*.12, w*.06), (r*.11, w*.02), (0, w*.02)]; g.lathe(hub[::-1], n, 'white', False, False); g.lathe([(a, w-b) for a, b in hub], n, 'white', False, False)
        if fine:
            for f, z0 in ((1, 0), (-1, w)):
                for k in range(9): a = TAU*k/9; c, q = math.cos(a), math.sin(a); Z = lambda v: z0+f*v; g.cyl((r*.335*c, r*.335*q, Z(w*.32)), (r*.335*c, r*.335*q, Z(w*.215)), r*.050, n=14, mat='dark'); g.cyl((r*.45*c, r*.45*q, Z(w*.24)), (r*.45*c, r*.45*q, Z(w*.13)), r*.026, n=6, mat='fitting'); g.cyl((r*.45*c, r*.45*q, Z(w*.13)), (r*.45*c, r*.45*q, Z(w*.10)), r*.013, n=8, mat='fitting')
                g.cyl((0, 0, Z(w*.02)), (0, 0, Z(-w*.03)), r*.075, n=6, mat='fitting'); g.cyl((r*.515, 0, Z(w*.08)), (r*.515, 0, Z(-.004)), r*.014, n=8, mat='panelblack')

def leg(g, X, bar):
    """nose landing gear for close-ups: collars, torque arms, lines and clamps, lamps in housings, tie-down rings, launch bar"""
    a, b = Vector((X-5.1, 0, 1.45)), Vector((X-4.96, 0, .72)); u = (b-a).normalized(); at = lambda q, y=0., f=0.: a+u*q+Vector((f*-u.z, y, f*u.x)); n = 28
    g.cyl(a, b, .078, n=n, mat='white'); [g.cyl(at(q), at(q+h), r, n=n, mat=m) for q, h, r, m in ((.10, .05, .092, 'white'), (.34, .035, .088, 'fitting'), (.52, .06, .094, 'white'), (.665, .075, .100, 'fitting'), (.735, .02, .072, 'panelblack'))]; [g.cyl(at(.70, .100*math.sin(k*TAU/8), .100*math.cos(k*TAU/8)), at(.755, .085*math.sin(k*TAU/8), .085*math.cos(k*TAU/8)), .009, n=6, mat='fitting') for k in range(8)]
    lo = Vector((X-4.9, 0, .28)); g.cyl(b, lo+Vector((0, 0, .06)), .054, n=n, mat='chrome'); g.cyl(lo+Vector((0, 0, .15)), lo-Vector((0, 0, .06)), .066, n=n, mat='white'); g.cyl((X-4.9, -.24, .28), (X-4.9, .24, .28), .036, n=18, mat='fitting')
    with hinge(g, 'braceN', (X-4.99, 0, .84), (X-4.99, 1, .84)): g.cyl((X-6.3, 0, 1.4), (X-4.99, 0, .84), .040, n=16, mat='white'); g.cyl((X-5.55, 0, 1.08), (X-5.35, 0, .995), .054, n=16, mat='fitting')
    g.cyl((X-5.25, .10, .93), (X-4.93, .10, .93), .030, n=14, mat='fitting'); g.cyl((X-5.02, .10, .93), (X-4.90, .10, .93), .017, n=12, mat='chrome')
    for q in (-1, 1):                                                 # torque arms: two tapered links with a pin at the knee
        for A, B, w0, w1 in (((X-5.045, .735), (X-5.205, .53), .058, .026), ((X-5.205, .53), (X-4.965, .33), .026, .055)): A, B = Vector((A[0], q*w0, A[1])), Vector((B[0], q*w1, B[1])); g.cyl(A, B, .017, .013, n=10, mat='white'); g.cyl(A.lerp(B, .15), B.lerp(A, .1), .010, n=8, mat='white')
        with g.at((X-5.02, q*.112, .985), rx=math.pi/2): g.tube([(.040*math.cos(k*TAU/16), .040*math.sin(k*TAU/16), 0) for k in range(17)], .009, 8, 'steel')
        g.cyl((X-5.02, q*.070, 1.015), (X-5.02, q*.120, 1.015), .016, n=10, mat='fitting')
    [g.cyl((X-x, -.07, z), (X-x, .07, z), .013, n=10, mat='fitting') for x, z in ((5.045, .735), (5.205, .53), (4.965, .33))]
    for k, (y, r, m) in enumerate(((.055, .0075, 'rubber'), (.075, .006, 'fitting'), (-.060, .0075, 'rubber'), (-.080, .005, 'rubber'))): g.tube([tuple(at(q, y*(1+.25*math.sin(q*9+k)), .060+.012*math.sin(q*7+k*2))) for q in np.linspace(.02, .70, 14)]+[(X-4.875+.02*(k % 2), y*1.25, .60), (X-4.86, y*1.35, .48), (X-4.90, y*1.2, .37)], r, 8, m)
    for q in (.20, .43, .60): g.cyl(at(q-.008), at(q+.008), .0835, n=n, mat='fitting'); [g.cbox(tuple(at(q, y, .070)), (.022, .020, .016), 'fitting') for y in (-.068, .066)]
    # lamps in their housings
    for y, z, r, m, d in ((0, 1.0, .078, 'lampwarm', .095), (-.092, .835, .029, 'lampred', .05), (0, .835, .029, 'lampamber', .05), (.092, .835, .029, 'lampgreen', .05)):
        with g.at((X-4.86, y, z), ry=math.pi/2): g.lathe([(r*.55, -d*.35), (r*1.05, .0), (r*1.16, d*.62), (r*1.16, d*.70), (r*1.02, d*.70), (r*1.0, d*.56)], 26, 'fitting', True, False); g.lathe([(r*.99, d*.56), (r*.75, d*.625), (r*.4, d*.655), (0, d*.665)], 26, m, False, False); [g.cyl((r*1.09*math.cos(k*TAU/6), r*1.09*math.sin(k*TAU/6), d*.69), (r*1.09*math.cos(k*TAU/6), r*1.09*math.sin(k*TAU/6), d*.75), r*.05+.0015, n=6, mat='panelblack') for k in range(6)]
    g.cbox((X-4.915, 0, .835), (.05, .27, .022), 'white'); g.cbox((X-4.925, 0, .925), (.03, .10, .012), 'white'); g.tube([(X-4.89, .03, .97), (X-4.95, .085, .93), (X-4.97, .080, .88)], .006, 6, 'rubber')
    for y in (-.17, .17): wheel(g, (X-4.9, y, .28), .28, .18, fine=True)
    with hinge(g, 'launchbar', (X-4.86, 0, .34), (X-4.86, 1, .34), bar):
        for q in (-1, 1): A, B = Vector((X-4.86, q*.066, .34)), Vector((X-4.17, q*.068, .238)); g.cyl(A, B, .021, n=14, mat='white'); g.cyl(A.lerp(B, .72), B, .0235, n=14, mat='steel'); g.cyl(A+Vector((0, -q*.024, 0)), A+Vector((0, q*.026, 0)), .034, n=16, mat='fitting')
        g.cyl((X-4.16, -.118, .234), (X-4.16, .118, .234), .033, n=18, mat='steel'); [g.cyl((X-4.16, q*.118, .234), (X-4.16, q*.132, .234), .040, n=18, mat='steel') for q in (-1, 1)]; g.cyl((X-4.55, -.066, .294), (X-4.55, .066, .294), .012, n=10, mat='steel')
    with hinge(g, 'holdback', (X-5.0, 0, .335), (X-5.0, 1, .335)):      # stays on the deck when the catapult fires
        A, B = Vector((X-5.0, 0, .335)), Vector((X-5.78, 0, .085)); g.cyl(A, B, .022, n=14, mat='steel'); g.cyl(A.lerp(B, .30), A.lerp(B, .56), .036, n=16, mat='steel'); [g.cyl(A.lerp(B, q), A.lerp(B, q+.02), .040, n=16, mat='fitting') for q in (.29, .55)]; g.cbox(tuple(B), (.10, .085, .055), 'steel'); g.cyl(tuple(B+Vector((0, -.06, 0))), tuple(B+Vector((0, .06, 0))), .017, n=10, mat='fitting')
def gear_door(g, x0, x1, y, sg):
    """nose gear door seen from both sides: skin, ribs with lightening holes, rivets, hinge links, red warning edge"""
    z0, z1 = .85, 1.42; T = .009; g.box(x0, x1, y-T, y+T, z0, z1, 'white'); g.box(x0-.002, x1+.002, y-T-.002, y+T+.002, z0-.002, z0+.022, 'red'); g.box(x0-.002, x0+.016, y-T-.002, y+T+.002, z0, z1, 'red'); g.box(x1-.016, x1+.002, y-T-.002, y+T+.002, z0, z1, 'red'); I = y-sg*T
    f = lambda d: (min(I, I-sg*d), max(I, I-sg*d)); [g.box(x0+.03, x1-.03, *f(.026), z-.006, z+.006, 'white') for z in (z0+.05, z0+.28, z1-.05)]; X_ = np.linspace(x0+.06, x1-.06, 7); [g.box(x-.005, x+.005, *f(.030), z0+.05, z1-.05, 'white') for x in X_]
    for k, x in enumerate(X_):
        for z in np.arange(z0+.075, z1-.04, .042): [g.cyl((x+q, I-sg*.0005, z), (x+q, I-sg*.0032, z), .0036, n=6, mat='fitting') for q in (-.016, .016)]; g.cyl((x-.016, y+sg*T, z), (x-.016, y+sg*(T+.0012), z), .0034, n=6, mat='white')
        if k < 6: [g.cyl(((x+X_[k+1])/2, I-sg*.001, z), ((x+X_[k+1])/2, I-sg*.0016, z), .044, n=20, mat='dark') for z in (z0+.165, z0+.40)]
    for x in (x0+.25, x1-.25): g.cyl((x, I-sg*.015, z1-.09), (x, I-sg*.20, z1+.03), .012, n=10, mat='fitting'); g.cbox((x, I-sg*.014, z1-.09), (.06, .03, .035), 'fitting')

def missile(g, p, L, r, fins=.16, mat='white', nose='acframe'):
    x, y, z = p
    with g.at((x, y, z), ry=math.pi/2):
        g.lathe([(r, -L/2), (r, L*.40)], 12, mat); g.lathe([(r, L*.40), (r*.85, L*.45), (r*.45, L*.49), (0, L*.5)], 12, nose, False)
        for z0, h in ((-L/2+.02, .30), (L*.12, .22)):
            for k in range(4):
                a = TAU*k/4+TAU/8; c, s = math.cos(a), math.sin(a)
                g.add([(c*r, s*r, z0), (c*(r+fins), s*(r+fins), z0), (c*(r+fins), s*(r+fins), z0+h*.5), (c*r, s*r, z0+h)], [(0, 1, 2, 3), (3, 2, 1, 0)], mat)

def bomb(g, p, L=2.9, r=.19, mat='olive'):
    x, y, z = p
    with g.at((x, y, z), ry=math.pi/2):
        g.lathe([(r*.45, -L*.5), (r*.5, -L*.32), (r*.9, -L*.18), (r, 0), (r*.96, L*.18), (r*.7, L*.34), (r*.3, L*.45), (.02, L*.48)], 16, mat)
        g.lathe([(r*.93, L*.10), (r*.93, L*.13)], 16, 'yellow', False, False)
        for k in range(4):
            a = TAU*k/4+TAU/8; c, s = math.cos(a), math.sin(a)
            g.add([(c*r*.4, s*r*.4, -L*.5), (c*r*1.5, s*r*1.5, -L*.5), (c*r*1.5, s*r*1.5, -L*.38), (c*r*.5, s*r*.5, -L*.28)], [(0, 1, 2, 3), (3, 2, 1, 0)], mat)

def pilot(g, x, z, helmet='white'):
    g.cbox((x-.22, 0, z+.10), (.16, .46, .95), 'acframe'); g.cbox((x-.24, 0, z+.62), (.18, .34, .24), 'acframe')     # ejection seat
    g.cbox((x-.02, 0, z), (.26, .42, .5), 'olive'); g.ball((x, 0, z+.42), .148, 20, helmet, -.75)
    V = lambda a, e, r=.153: (x+r*math.cos(R(e))*math.cos(R(a)), r*math.cos(R(e))*math.sin(R(a)), z+.42+r*math.sin(R(e)))
    g.grid([[V(a, e) for a in range(-72, 73, 12)] for e in (-14, 0, 14, 26)], 'visor'); g.cbox((x+.12, 0, z+.33), (.10, .10, .13), 'acframe'); g.tube([(x+.14, 0, z+.28), (x+.2, .05, z+.12), (x+.1, .16, z-.1)], .018, 6, 'acframe')
    for s in (-1, 1): g.cyl((x, s*.2, z+.14), (x+.3, s*.2, z-.1), .06, .045, n=8, mat='olive')

MFD = [(0, .5, .5, 1), (.5, .5, 1, 1), (0, 0, .5, .5), (.5, 0, 1, .5)]     # radar, map, radios, engines
def switches(g, w, h, seed, n=22):
    """knobs, toggles and guarded switches standing on a panel (local x right, y up, z out)"""
    r = random.Random(seed)
    for k in range(n):
        x, y = r.uniform(-w/2+.012, w/2-.012), r.uniform(-h/2+.012, h/2-.012); t = r.random()
        if t < .45: g.cyl((x, y, 0), (x, y, .006), .0055, n=8, mat='panelblack'); g.cyl((x, y, .004), (x+r.uniform(-.003, .003), y+r.choice((-.006, .006)), .020), .0018, .0026, n=6, mat='chrome')
        elif t < .85: q = r.uniform(.008, .013); g.cyl((x, y, 0), (x, y, .013), q, q*.86, n=14, mat='panelblack'); g.cbox((x, y+q*.4, .0135), (.0018, q*.9, .0012), 'white')
        else: g.cbox((x, y, .006), (.014, .022, .012), 'red' if t > .95 else 'yellow' if t > .92 else 'panelblack')

def display(g, x, y, w, h, cell, on=True):
    """screen in a bezel with push buttons all round"""
    e = .021; g.cbox((x, y, .007), (w+2*e, h+2*e, .018), 'panelblack'); g.box(x-w/2-.002, x+w/2+.002, y-h/2-.002, y+h/2+.002, .016, .0168, 'glassdark'); g.decal([(x-w/2, y-h/2, .0172), (x+w/2, y-h/2, .0172), (x+w/2, y+h/2, .0172), (x-w/2, y+h/2, .0172)], cell, 'mfd' if on else 'glassdark')
    for k in range(5):
        t = (k-2)*.19
        for u, v in ((x+t*w, y+h/2+e/2), (x+t*w, y-h/2-e/2), (x-w/2-e/2, y+t*h), (x+w/2+e/2, y+t*h)): g.cbox((u, v, .018), (.0105, .0105, .007), 'cockpit')

def twinseat(g, X, s, z, y, front, w, on=True):
    """side-by-side flight deck; s, z: hip point, y: seat offset, front: distance to the instrument panel, w: its half width"""
    P = lambda a, b, c: (X-a, b, c); g.box(X-s-.7, X-s+front+.25, -w-.1, w+.1, z-.47, z-.44, 'cockpit'); g.box(X-s-.72, X-s-.70, -w-.15, w+.15, z-.47, z+.95, 'cockpit'); g.box(X-s-.25, X-s+front, -.17, .17, z-.45, z-.05, 'cockpit')
    with g.at(M=Matrix.Translation(P(s-front/2+.12, 0, z-.048)) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))): g.decal([(-.16, -.40, 0), (.16, -.40, 0), (.16, .40, 0), (-.16, .40, 0)], (0, .5, .22, .75), 'console'); switches(g, .3, .8, 11, 40)
    a, b = Vector(P(s-front, 0, z-.02)), Vector(P(s-front-.10, 0, z+.42)); v = (b-a).normalized(); u = Vector((0, -1, 0)); M = Matrix((u, v, u.cross(v))).transposed().to_4x4(); M.translation = (a+b)/2
    with g.at(M=M):
        g.box(-w, w, -.24, .24, -.03, 0, 'cockpit')
        for k, x in enumerate((-w*.72, -w*.30, w*.30, w*.72)): display(g, x, .04, .20, .25, MFD[(1, 0, 3, 1)[k]], on)
        with g.at((0, -.16, 0)): switches(g, w*1.7, .10, 12, 34)
        with g.at((0, .05, 0)): switches(g, .14, .3, 13, 10)
    g.grid([[P(s-front-d, q*w, z+h) for q in (-1, -.5, 0, .5, 1)] for d, h in ((.45, .33), (.22, .45), (-.03, .48), (-.05, .45))], 'coaming', flip=True)
    with g.at(P(s-front/2, 0, z+1.02)): g.cbox((0, 0, .06), (.7, .34, .10), 'cockpit'); [g.cbox((-.3+.06*k, -.12+.08*(k*7 % 4), .003), (.02, .02, .02), 'panelblack') for k in range(11)]
    for q in (y, -y):
        with g.at(P(s, q, z)):
            g.cbox((.03, 0, -.20), (.46, .46, .10), 'seat'); g.loft([[(.03+.22*a_*c, .22*b_*c, h) for a_, b_ in ((1, .8), (.85, 1), (-.85, 1), (-1, .8), (-1, -.8), (-.85, -1), (.85, -1), (1, -.8))] for h, c in ((-.15, 1), (-.115, 1), (-.10, .9))], 'gearolive'); g.cyl((0, 0, -.45), (0, 0, -.24), .10, n=10, mat='fitting')
            with g.at((-.17, 0, -.12), ry=R(-12)): g.cbox((-.07, 0, .32), (.07, .48, .70), 'seat'); g.cbox((-.02, 0, .32), (.04, .40, .62), 'gearolive'); g.cbox((-.06, 0, .82), (.07, .28, .22), 'seat'); [g.box(-.08, .16, *sorted((e*.25, e*.29)), -.05, .52, 'seat') for e in (1, -1)]; [g.grid([[(.01, e*(.08+t), .66) for t in (-.022, .022)], [(.03, e*(.09+t), .30) for t in (-.022, .022)]], 'strap', flip=e > 0) for e in (1, -1)]
            g.tube([(.30, 0, -.45), (.33, 0, -.15), (.32, -.03, .06)], .012, 8, 'panelblack'); g.cyl((.32, -.03, .04), (.325, -.03, .17), .021, .025, n=10, mat='panelblack'); g.tube([(-.05, .30, -.22), (.20, .30, .02), (.33, .30, .08)], .015, 8, 'panelblack'); g.cyl((.30, .30, .07), (.40, .30, .10), .022, n=10, mat='panelblack')

def cockpit(g, X, on=True, seat=True):
    """single-seat office of the jet: tub, main panel, consoles, glare shield, head-up display, stick, throttles, ejection seat"""
    P = lambda s, y, z: (X-s, y, z); sill = lambda s: 2.735+.045*max(0, s-4.6); S = [4.60, 4.72, 5.0, 5.4, 5.8, 6.2, 6.55]; cz = 2.535
    for q in (1, -1):                                                 # side wall, console, footwell
        g.grid([[P(s, q*.452, sill(s)) for s in S], [P(s, q*.425, sill(s)-.025) for s in S], [P(s, q*.415, cz) for s in S], [P(s, q*.215, cz-.012) for s in S], [P(s, q*.205, cz-.03) for s in S], [P(s, q*.20, 2.04) for s in S], [P(s, 0, 2.04) for s in S]], 'cockpit', flip=q < 0)
        with g.at(M=Matrix.Translation(P(5.52, q*.315, cz-.004)) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Rotation(math.radians(3.4*q), 4, 'Y')):        # x to the right, y forward, z up
            for k in range(3): c = (k/3, .75, (k+1)/3, 1) if q > 0 else (k/3, .5, (k+1)/3, .75); y0 = -.72+k*.48; g.decal([(-.094, y0, 0), (.094, y0, 0), (.094, y0+.475, 0), (-.094, y0+.475, 0)], (c[0], c[1], c[0]+.11, c[3]), 'console')
            switches(g, .175, 1.40, 5+q, 64)
        for k in range(3): g.tube([P(5.0+.45*k, q*.42, sill(5+.45*k)-.05), P(5.2+.45*k, q*.428, 2.62), P(5.4+.45*k, q*.42, sill(5.4+.45*k)-.05)], .006, 6, 'black')
    g.box(X-6.57, X-6.55, -.45, .45, 2.0, 2.93, 'cockpit'); g.grid([[P(s, y, z) for y in (-.45, -.2, .2, .45)] for s, z in ((6.55, 2.90), (6.75, 2.95), (6.98, 2.97))], 'cockpit', flip=True); [g.cbox(P(6.78, y, 3.0), (.26, .2, .09), 'acframe') for y in (-.24, .24)]; g.cyl(P(6.62, 0, 2.95), P(6.98, 0, 3.05), .03, n=10, mat='fitting')
    # main panel, leaning away from the pilot's knees
    a = Vector(P(4.80, 0, 2.33)); b = Vector(P(4.685, 0, 2.925)); v = (b-a).normalized(); u = Vector((0, -1, 0)); M = Matrix((u, v, u.cross(v))).transposed().to_4x4(); M.translation = (a+b)/2
    with g.at(M=M):
        g.box(-.43, .43, -.31, .30, -.02, 0, 'cockpit'); g.decal([(-.425, -.30, .001), (.425, -.30, .001), (.425, .295, .001), (-.425, .295, .001)], (0, 0, 1, .5), 'console'); display(g, -.225, .150, .150, .150, MFD[0], on); display(g, .225, .150, .150, .150, MFD[3], on); display(g, 0, .165, .150, .120, MFD[2], on); display(g, 0, -.055, .185, .185, MFD[1], on); display(g, -.225, -.055, .11, .11, MFD[3], on)
        for k, (x, y) in enumerate(((.18, -.03), (.27, -.03), (.18, -.12), (.27, -.12))): g.cyl((x, y, 0), (x, y, .012), .040, .038, n=22, mat='panelblack'); g.cyl((x, y, .012), (x, y, .0125), .033, n=22, mat='dark'); g.cbox((x, y+.010, .0135), (.003, .024, .001), 'white'); [g.cbox((x+.029*math.cos(q), y+.029*math.sin(q), .0132), (.003, .003, .0008), 'white') for q in [TAU*i/12 for i in range(12)]]
        with g.at((-.30, -.21, 0)): switches(g, .2, .13, 3, 10)
        with g.at((.30, -.23, 0)): switches(g, .2, .10, 4, 9)
        with g.at((0, -.235, 0)): switches(g, .24, .08, 8, 9)
        for k in range(6): g.cbox((-.11+.044*k, .262, .006), (.038, .018, .008), ('lampamber', 'panelblack', 'lampred', 'panelblack', 'lampgreen', 'panelblack')[k] if on else 'panelblack')
        g.cbox((.36, .235, .02), (.05, .014, .03), 'yellow')
    g.grid([[P(s, .425*math.cos(t)*w, z+h*math.sin(t)) for t in [math.pi*k/14 for k in range(15)]] for s, w, z, h in ((4.32, .92, 2.735, .07), (4.45, .97, 2.80, .085), (4.62, 1., 2.875, .082), (4.80, .98, 2.915, .070), (4.835, .97, 2.905, .066), (4.80, .95, 2.90, .045))], 'coaming', flip=True)
    # head-up display: projector, tilted combiner glasses, symbology
    g.cbox(P(4.60, 0, 2.985), (.26, .17, .07), 'panelblack'); g.cyl(P(4.60, 0, 3.02), P(4.60, 0, 3.026), .062, n=20, mat='lens'); g.cbox(P(4.80, 0, 3.0), (.05, .16, .05), 'panelblack')
    for ds, dz in ((0, 0), (.055, .012)): c = [P(4.52+ds, -.095, 3.035+dz), P(4.52+ds, .095, 3.035+dz), P(4.665+ds, .085, 3.215+dz), P(4.665+ds, -.085, 3.215+dz)]; g.add(c, [(0, 1, 2, 3)], 'hudglass')
    for q in (1, -1): g.tube([P(4.48, q*.10, 3.0), P(4.52, q*.101, 3.04), P(4.70, q*.092, 3.22), P(4.725, q*.092, 3.225)], .0055, 6, 'panelblack')
    if on:
        L = lambda y, h: P(4.575+.145*h+.004, y, 3.047+.180*h); ln = lambda y0, h0, y1, h1: g.cyl(L(y0, h0), L(y1, h1), .0008, n=4, mat='hudgreen', cap=False)
        for h in (.22, .38, .70, .86): [ln(q*.016, h, q*.042, h) for q in (1, -1)]
        ln(-.05, .54, -.012, .54); ln(.05, .54, .012, .54); [ln(.006*math.cos(t), .54+.034*math.sin(t), .006*math.cos(t+.8), .54+.034*math.sin(t+.8)) for t in [TAU*k/8 for k in range(8)]]; ln(.006, .54, .014, .54); ln(-.006, .54, -.014, .54); [ln(-.045+.015*k, .95, -.045+.015*k, .985) for k in range(7)]
        for y in (-.066, .066): ln(y-.010, .5, y+.010, .5); ln(y-.010, .58, y+.010, .58); ln(y-.010, .5, y-.010, .58); ln(y+.010, .5, y+.010, .58)
    # stick and throttles
    g.tube([P(5.36, 0, 2.05), P(5.38, 0, 2.28), P(5.47, 0, 2.47), P(5.55, 0, 2.58)], .014, 10, 'panelblack'); g.cyl(P(5.35, 0, 2.04), P(5.37, 0, 2.18), .060, .02, n=14, mat='black')
    with g.at(P(5.553, 0, 2.58), ry=math.radians(-10)):
        g.loft([[(r*1.25*math.cos(t)+x, r*.85*math.sin(t), z) for t in [TAU*k/14 for k in range(14)]] for x, z, r in ((0, -.02, .016), (0, 0, .024), (.004, .04, .021), (0, .085, .022), (.010, .125, .027), (.012, .150, .025), (.012, .160, .012))], 'panelblack'); g.cbox((-.018, .012, .150), (.014, .012, .018), 'red'); g.cyl((-.016, -.010, .150), (-.030, -.010, .156), .006, n=8, mat='chrome'); g.cbox((.036, 0, .10), (.012, .008, .026), 'chrome')
    for y in (.285, .335): g.prism([(X-5.60, y-.021), (X-5.50, y-.021), (X-5.50, y+.021), (X-5.60, y+.021)], 2.60, 2.685, 'panelblack', poly1=[(X-5.59, y-.018), (X-5.52, y-.018), (X-5.52, y+.018), (X-5.59, y+.018)]); g.cyl(P(5.55, y, 2.53), P(5.55, y, 2.61), .012, n=8, mat='fitting'); g.cbox(P(5.55, y, 2.533), (.20, .012, .006), 'dark')
    # ejection seat
    if seat:
        for q in (1, -1): g.prism([(X-5.62, q*.215-.014), (X-6.10, q*.215-.014), (X-6.10, q*.215+.014), (X-5.62, q*.215+.014)], 2.18, 2.50, 'seat', poly1=[(X-5.66, q*.215-.014), (X-6.12, q*.215-.014), (X-6.12, q*.215+.014), (X-5.66, q*.215+.014)])
        g.cbox(P(5.86, 0, 2.30), (.48, .42, .16), 'seat'); g.loft([[(X-5.86+.24*a*c, .195*b*c, z) for a, b in ((1, .8), (.85, 1), (-.85, 1), (-1, .8), (-1, -.8), (-.85, -1), (.85, -1), (1, -.8))] for z, c in ((2.37, 1), (2.42, 1), (2.445, .9))], 'gearolive')
        with g.at(P(6.10, 0, 2.40), ry=math.radians(-15)):
            g.cbox((-.07, 0, .30), (.09, .40, .74), 'seat'); g.loft([[(x, .17*b*c, .30+.31*a*c) for a, b in ((1, .8), (.9, 1), (-.9, 1), (-1, .8), (-1, -.8), (-.9, -1), (.9, -1), (1, -.8))] for x, c in ((-.03, 1), (.015, 1), (.035, .88))], 'gearolive')
            g.loft([[(x, .195*b, .80+.13*a) for a, b in ((1, .8), (.8, 1), (-.8, 1), (-1, .8), (-1, -.8), (-.8, -1), (.8, -1), (1, -.8))] for x in (-.16, .035)], 'seat'); g.loft([[(x, .15*b*c, .80+.095*a*c) for a, b in ((1, .8), (.8, 1), (-.8, 1), (-1, .8), (-1, -.8), (-.8, -1), (.8, -1), (1, -.8))] for x, c in ((.03, 1), (.055, 1), (.068, .85))], 'gearblack')
            for q in (1, -1): g.box(-.17, -.02, *sorted((q*.20, q*.222)), -.2, .88, 'fitting'); g.cyl((-.10, q*.215, .86), (-.10, q*.215, 1.0), .016, n=8, mat='fitting'); g.grid([[(.075, q*(.07+w), .72) for w in (-.022, .022)], [(.085, q*(.085+w), .60) for w in (-.022, .022)], [(.05, q*(.10+w), .46) for w in (-.022, .022)]], 'strap', flip=q > 0); g.cbox((-.06, q*.12, .935), (.16, .05, .012), 'yellow')
        H = [P(5.60, .075*math.cos(t), 2.425+.13*math.sin(t)) for t in [math.pi*k/12 for k in range(13)]]
        for k, (p0, p1) in enumerate(zip(H, H[1:])): g.cyl(p0, p1, .0105, n=8, mat='yellow' if k % 2 else 'black')

# --------------------------------------------------------------------------- F/A-18E
FX = 10.0      # local x of the nose tip
FUS = [(0, .012, 1.92, 1.932, 1.908, 2, 2), (.35, .115, 1.93, 2.045, 1.82, 2, 2), (.9, .23, 1.95, 2.18, 1.72, 2, 2), (1.6, .345, 1.98, 2.34, 1.61, 2, 2), (2.4, .45, 2.02, 2.5, 1.51, 2, 2.1),
       (3.3, .535, 2.08, 2.66, 1.43, 2, 2.2), (4.2, .59, 2.14, 2.80, 1.38, 2.1, 2.4), (5.2, .61, 2.2, 2.88, 1.36, 2.3, 2.6), (6.4, .62, 2.25, 3.0, 1.36, 2.4, 2.8), (7.4, .66, 2.3, 3.14, 1.38, 2.2, 3),
       (8.6, .74, 2.35, 3.15, 1.4, 2.1, 3), (10, .95, 2.3, 3.08, 1.36, 2.2, 3.2), (12, 1.08, 2.25, 2.95, 1.32, 2.4, 3.4), (14, 1.0, 2.2, 2.78, 1.34, 2.6, 3.4), (15.6, .72, 2.12, 2.56, 1.5, 2.8, 3), (16.7, .32, 2.05, 2.36, 1.78, 3, 3), (17.1, .1, 2.0, 2.12, 1.9, 3, 3)]
NAC = [(8.45, .47, 1.70, 2.20, 1.20, 6, 6, 1.03), (9.2, .52, 1.70, 2.30, 1.12, 5, 5, 1.02), (10.4, .60, 1.75, 2.42, 1.08, 4, 4, .98), (12, .68, 1.8, 2.55, 1.08, 3.2, 3.4, .90), (13.6, .70, 1.85, 2.58, 1.12, 2.8, 3, .82), (15.2, .64, 1.88, 2.5, 1.24, 2.3, 2.4, .74), (16.4, .56, 1.9, 2.46, 1.34, 2, 2, .68)]

def nozzle(g, x, y, z, r0, r1, L, hot=False):
    with g.at((x, y, z), ry=-math.pi/2):
        n = 14
        def petals(r, h, d): return [((r+(d if i % 4 in (1, 2) else 0))*math.cos(TAU*i/(n*4)), (r+(d if i % 4 in (1, 2) else 0))*math.sin(TAU*i/(n*4)), h) for i in range(n*4)]
        g.loft([petals(r0, 0, .0), petals(r0*1.0, L*.25, .022), petals((r0+r1)/2*1.04, L*.62, .02), petals(r1, L, .008), petals(r1-.03, L, 0), petals(r1-.02, L*.55, 0), petals(r0*.86, .05, 0)], 'nozzle', False, False)
        g.add(circle(r0*.86, 24, .06), [tuple(range(24))], 'burner' if hot else 'dark'); g.lathe([(r0*.3, .06), (r0*.22, .25), (0, .4)], 16, 'nozzle', False)

def f18(fine=False, folded=False, gear=True, hot=False, flap=0, slat=0, ail=0, stab=0, rud=0, stores=1, tail='acgrey', modex='301', crew=True, badge='badge1', chains=False, canopy=0, hook=0, bar=0, ladder=False):
    """angles in degrees; flap: trailing edge down, slat: leading edge down, stab: trailing edge up"""
    g = Geo(); X = FX; ac = 'acgrey'
    body(g, FUS, X, ac, .0, 2.2, .2, 32); body(g, FUS, X, ac, 2.2, None, .28, 32, hole=(4.3, 6.95, .455))
    for s in (1, -1):
        with g.at(sc=(1, s, 1)):
            body(g, NAC, X, ac, ds=.3, caps=(True, False))
            # raked intake with a dark throat and splitter plate
            a = ring(X-8.45, *table(NAC, 8.45)); inn = [(p[0]-(.25*(p[2]-1.2)), 1.03+(p[1]-1.03)*.9, 1.7+(p[2]-1.7)*.9) for p in a]; deep = [(p[0]-2.4, .95+(p[1]-1.0)*.66, 1.8+(p[2]-1.75)*.62) for p in a]
            lip = [(p[0]+.34-.34*(p[2]-1.2), p[1], p[2]) for p in a]; li = [(q[0], 1.03+(q[1]-1.03)*.94, 1.7+(q[2]-1.7)*.94) for q in lip]
            g.loft([deep, inn, li], 'intake', False, False); g.add(deep, [tuple(range(len(deep)))], 'dark'); g.loft([a, lip], ac, False, False); g.loft([lip, li], ac, False, False)
            g.box(X-9.3, X-8.0, .50, .54, 1.3, 2.3, ac)
            with g.part('nozzle.', (X-16.35, .68, 1.9), (1, 0, 0)): nozzle(g, X-16.35, .68, 1.9, .555, .50 if hot else .40, .95, hot)
            # leading-edge extension
            E = [(4.7, .56), (5.3, .72), (6.0, .92), (6.8, 1.16), (7.6, 1.46), (8.2, 1.74), (8.7, 1.98), (9.3, 2.05)]
            for zz, fl in ((.10, 0), (-.10, 1)):
                g.grid([[(X-q, .42, 2.52+zz*min(1, (q-4.6)*.8)) for q, y in E], [(X-q, (.42+y)/2, 2.515+zz*.75*min(1, (q-4.6)*.8)) for q, y in E], [(X-q, y, 2.50) for q, y in E]], ac, flip=not fl)
            # wing: fixed box, slats, flaps, folding panel with aileron
            yf, zf = 4.2, 2.43
            W = [(.45, 2.50, 8.2, 14.0, .24), (1.35, 2.49, 8.72, 13.65, .22), (2.8, 2.46, 9.53, 13.42, .17), (yf, zf, 10.32, 13.24, .13)]
            O = [(yf+.02, zf, 10.08, 13.24, .13), (5.0, zf-.03, 10.62, 13.1, .10), (5.66, zf-.05, 11.02, 13.0, .075)]
            seg(g, W[:2], X, ac, .0, 1); I = span(W, 1.36, yf); seg(g, I, X, ac, .125, .738)
            with hinge(g, 'slat.', chordpt(I, X, .13, 0), chordpt(I, X, .13, -1), slat): seg(g, span(I, 1.40, yf-.02), X, ac, 0, .122)
            with hinge(g, 'flap.', chordpt(I, X, .75, 0), chordpt(I, X, .75, -1), -flap): seg(g, span(I, 1.40, yf-.03), X, ac, .744, 1)
            with hinge(g, 'fold.', (X-13.1, yf, zf+.07), (X-10.1, yf, zf+.07), 98 if folded else 0):
                seg(g, O, X, ac, .125, .738); g.box(X-13.1, X-10.7, 5.64, 5.73, zf-.10, zf-.02, ac)
                with hinge(g, 'slatO.', chordpt(O, X, .13, 0), chordpt(O, X, .13, -1), slat): seg(g, span(O, yf+.03, 5.63), X, ac, 0, .122)
                with hinge(g, 'aileron.', chordpt(O, X, .75, 0), chordpt(O, X, .75, -1), -ail-flap*.6): seg(g, span(O, yf+.04, 5.60), X, ac, .744, 1)
                if stores: missile(g, (X-11.7, 5.80, zf-.07), 3.0, .064, .13, 'white')
                g.cbox((X-10.75, 5.70, zf-.06), (.16, .05, .05), 'lampred' if s > 0 else 'lampgreen')
                if folded: g.box(X-13.0, X-10.2, yf+.0, yf+.02, zf-.06, zf+.06, 'acframe')
            for k in range(5): g.cyl((X-10.7-.5*k, yf-.02, zf+.03), (X-10.55-.5*k, yf-.02, zf+.03), .045, n=8, mat='steel')
            # canted fin with rudder, all-moving tail
            with g.at((0, 1.28, 2.45), rx=R(70)):
                V = [(-.1, 0, 12.0, 15.75, .19), (.3, 0, 12.45, 15.8, .16), (1.4, 0, 13.72, 16.35, .12), (2.52, 0, 15.0, 16.9, .07)]; q = span(V, .32, 1.72)
                seg(g, V[:2], X, tail); seg(g, q, X, tail, 0, .735); seg(g, span(V, 1.74, 2.52), X, tail)
                with hinge(g, 'rudder.', chordpt(q, X, .745, 0), chordpt(q, X, .745, -1), rud*s): seg(g, span(V, .35, 1.69), X, tail, .745, 1)
                for u in (1, -1):
                    lay(g, lambda a, b: on_wing(V, X, (15.05-1.05*a if u > 0 else 14.0+1.05*a)+.3*b, .95+.7*b, u), DECAL[badge] if u*s > 0 else DECAL['tailcode'])
                g.box(X-14.9, X-14.4, 2.5, 2.56, -.03, .03, ac); g.cbox((X-14.6, 2.2, 0), (.5, .05, .10), 'lampform')
            with hinge(g, 'stab.', (X-16.3, .98, 1.98), (X-16.3, 3.0, 1.98), stab):
                with g.at(rx=R(-2)): seg(g, [(1.0, 2.01, 14.75, 17.4, .15), (1.5, 2.02, 15.15, 17.75, .13), (3.62, 2.09, 17.3, 18.55, .05)], X, ac)
            # pylons and stores
            for y, c in ((2.35, 11.6), (3.25, 11.9)): g.prism([(X-c-1.1, y-.05), (X-c+1.0, y-.05), (X-c+1.0, y+.05), (X-c-1.1, y+.05)], 1.95, 2.42, ac)
            if stores == 1: missile(g, (X-11.9, 3.25, 1.85), 3.66, .09, .2)
            if stores == 2: bomb(g, (X-11.5, 2.35, 1.72)); bomb(g, (X-11.8, 3.25, 1.72))
            if stores == 3:                                          # wing tanks
                with g.at((X-11.4, 2.35, 1.62), ry=math.pi/2): g.lathe([(.02, -2.7), (.16, -2.3), (.31, -1.4), (.36, -.2), (.33, 1.2), (.2, 2.1), (.02, 2.55)], 20, ac)
            missile(g, (X-13.0, 1.42, 1.32), 3.66, .09, .16) if stores else None
            g.cbox((X-7.2, 1.36, 2.53), (.5, .02, .04), 'lampform'); g.cbox((X-12.4, 1.55, 2.1), (.5, .02, .05), 'lampform')
            for k in range(5): g.box(X-7.95-.09*k, X-7.90-.09*k, .40, .60, 3.02+.0, 3.035, 'acframe')         # spine vents
            # main gear: trailing link, brake, door, dark well
            if gear:
                g.box(X-12.0, X-10.3, .78, 1.38, 1.10, 1.30, 'dark')
                with g.part('gearM.', (X-10.6, 1.0, 1.3)):
                    g.cyl((X-10.6, 1.0, 1.35), (X-10.85, 1.48, .62), .085, n=14, mat='white'); g.cyl((X-10.85, 1.48, .72), (X-10.85, 1.48, .36), .06, n=12, mat='steel'); g.cyl((X-11.4, 1.0, 1.3), (X-10.85, 1.42, .5), .05, n=10, mat='white')
                    g.cyl((X-11.05, 1.2, 1.15), (X-10.9, 1.43, .62), .055, n=12, mat='white'); g.cyl((X-10.9, 1.43, .62), (X-10.85, 1.46, .46), .032, n=10, mat='chrome')
                    g.cyl((X-10.85, 1.38, .38), (X-10.85, 1.75, .38), .05, n=8, mat='steel'); g.cyl((X-10.85, 1.50, .38), (X-10.85, 1.60, .38), .19, n=18, mat='acframe')
                    g.tube([(X-10.62, .98, 1.25), (X-10.74, 1.28, .95), (X-10.80, 1.52, .72), (X-10.80, 1.54, .45)], .010, 6, 'rubber'); g.tube([(X-10.68, .98, 1.25), (X-10.92, 1.30, .9), (X-10.93, 1.53, .55)], .008, 6, 'rubber')
                    wheel(g, (X-10.85, 1.62, .38), .38, .28)
                with g.part('doorM.', (X-10.6, 1.42, 1.2), (1, 0, 0)):
                    g.add([(X-9.6, 1.42, 1.2), (X-11.6, 1.42, 1.2), (X-11.5, 1.78, .66), (X-9.7, 1.78, .66), (X-9.6, 1.45, 1.2), (X-11.6, 1.45, 1.2), (X-11.5, 1.81, .67), (X-9.7, 1.81, .67)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 7, 4, 0)], 'white')
                    g.add([(X-11.5, 1.78, .66), (X-9.7, 1.78, .66), (X-9.7, 1.81, .67), (X-11.5, 1.81, .67), (X-11.6, 1.42, 1.2), (X-11.6, 1.45, 1.2)], [(0, 3, 2, 1), (4, 5, 3, 0)], 'red')
    if stores:                                                       # centreline tank
        g.prism([(X-12, -.05), (X-9.2, -.05), (X-9.2, .05), (X-12, .05)], 1.15, 1.45, ac)
        with g.at((X-10.4, 0, .90), ry=math.pi/2): g.lathe([(.02, -2.7), (.16, -2.3), (.31, -1.4), (.36, -.2), (.33, 1.2), (.2, 2.1), (.02, 2.55)], 24, ac)
    cockpit(g, X, crew)
    # canopy: fixed windscreen, hinged bubble with frame and sill
    C = [(3.72, .20, 2.72, 2.76), (4.15, .40, 2.74, 2.98), (4.6, .47, 2.77, 3.24), (5.2, .495, 2.80, 3.46), (5.8, .49, 2.84, 3.48), (6.5, .45, 2.90, 3.36), (7.15, .34, 2.98, 3.22), (7.5, .20, 3.05, 3.14)]
    arc = lambda s, k=1, m=20: [(X-s, table(C, s)[0]*k*math.cos(math.pi*i/m), table(C, s)[1]-.03+(table(C, s)[2]-table(C, s)[1]+.03)*k*math.sin(math.pi*i/m)) for i in range(m+1)]
    s0, s1 = [3.72, 3.85, 4.0, 4.2, 4.4, 4.6], [4.63, 4.8, 5.0, 5.3, 5.6, 5.9, 6.2, 6.5, 6.8, 7.1, 7.35, 7.5]
    g.grid([arc(s) for s in s0], 'canopy'); g.tube(arc(4.6, 1.004), .024, 6, ac)
    for k in (0, -1): g.tube([(p[0], p[1]*1.01, p[2]) for p in [arc(s)[k] for s in s0]], .03, 6, ac)
    with hinge(g, 'canopy', (X-7.45, 0, 3.08), (X-7.45, 1, 3.08), -canopy):
        g.grid([arc(s) for s in s1], 'canopy'); g.tube(arc(4.64, 1.004), .024, 6, ac); g.tube(arc(7.0, 1.004), .024, 6, ac)
        for y in (0, .23, -.23): q = table(C, 4.70); z = q[1]-.03+(q[2]-q[1]+.03)*math.sqrt(1-(y/q[0])**2)-.052; g.cbox((X-4.70, y, z), (.018, .088, .038), 'panelblack'); g.box(X-4.7115, X-4.7095, y-.039, y+.039, z-.015, z+.015, 'chrome'); g.cyl((X-4.68, y, z+.01), (X-4.66, y*1.02, z+.05), .006, n=6, mat='panelblack')
        for k in (0, -1): g.tube([(p[0], p[1]*1.01, p[2]) for p in [arc(s)[k] for s in s1]], .03, 6, ac)
    for q in (1, -1):
        S_ = [4.3, 4.6, 5.0, 5.4, 5.8, 6.2, 6.6, 6.95]; g.grid([[(X-s, q*.455, skin_z(FUS, s, .455)-.004) for s in S_], [(X-s, q*(table(C, s)[0]*1.012 if s < 6.3 else .455), table(C, s)[1]-.028) for s in S_]], ac, flip=q > 0)
    # nose gear, launch bar, hook, probes, blade aerials, gun port
    if gear:
        g.box(X-6.3, X-4.6, -.24, .24, 1.36, 1.46, 'dark')
        with g.part('gearN', (X-5.1, 0, 1.45)):
            if fine: leg(g, X, bar)
            else:
                g.cyl((X-5.1, 0, 1.45), (X-4.96, 0, .72), .08, n=14, mat='white'); g.cyl((X-4.96, 0, .72), (X-4.9, 0, .34), .055, n=12, mat='chrome')
                with hinge(g, 'braceN', (X-4.97, 0, .8), (X-4.97, 1, .8)): g.cyl((X-6.3, 0, 1.4), (X-4.97, 0, .8), .045, n=10, mat='white')
                g.cyl((X-4.9, -.2, .28), (X-4.9, .2, .28), .035, n=8, mat='steel'); g.cbox((X-4.86, 0, .98), (.12, .24, .22), 'white'); g.cyl((X-4.80, 0, 1.0), (X-4.77, 0, 1.0), .085, n=16, mat='lampwarm')
                for q, m in ((-.09, 'lampred'), (0, 'lampamber'), (.09, 'lampgreen')): g.cyl((X-4.82, q, .84), (X-4.79, q, .84), .032, n=10, mat=m)
                for q in (-1, 1): g.cyl((X-5.02, q*.05, .75), (X-5.16, q*.05, .52), .018, n=6, mat='steel'); g.cyl((X-5.16, q*.05, .52), (X-4.94, q*.05, .36), .018, n=6, mat='steel')
                g.tube([(X-5.05, .07, 1.35), (X-4.93, .10, .9), (X-4.90, .09, .5)], .009, 6, 'rubber')
                for y in (-.17, .17): wheel(g, (X-4.9, y, .28), .28, .18)
                with hinge(g, 'launchbar', (X-4.86, 0, .34), (X-4.86, 1, .34), bar):
                    for q in (-1, 1): g.cyl((X-4.86, q*.05, .34), (X-4.20, q*.03, .24), .024, n=8, mat='steel')
                    g.cbox((X-4.16, 0, .235), (.14, .20, .06), 'steel')
                with hinge(g, 'holdback', (X-5.0, 0, .335), (X-5.0, 1, .335)): g.cyl((X-5.05, 0, .36), (X-5.75, 0, .10), .028, n=8, mat='steel')
        for s in (-1, 1):
            with g.part('doorN'+('L' if s > 0 else 'R'), (X-5, s*.41, 1.345-(s < 0)*.024), (s, 0, 0)):                 # closed they lie just under the dark bay
                if fine: gear_door(g, X-5.6, X-4.4, s*.41, s)
                else: g.box(X-5.6, X-4.4, s*.41-.01, s*.41+.01, .85, 1.42, 'white'); g.box(X-5.6, X-4.4, s*.41-.012, s*.41+.012, .85, .875, 'red')
    with hinge(g, 'hook', (X-14.6, 0, 1.42), (X-14.6, 1, 1.42), -hook):
        g.cyl((X-14.6, 0, 1.42), (X-17.0, 0, 1.55 if not gear else 1.3), .045, n=10, mat='white'); g.cyl((X-15.6, 0, 1.38 if gear else 1.48), (X-15.75, 0, 1.37 if gear else 1.485), .05, n=10, mat='acframe'); g.cbox((X-17.05, 0, 1.53 if not gear else 1.28), (.2, .16, .1), 'acframe')
    for s in (-1, 1): g.cyl((X-1.9, s*.36, 1.86), (X-1.55, s*.46, 1.86), .018, n=6, mat='steel'); g.cyl((X-2.2, s*.42, 2.0), (X-2.2, s*.50, 2.0), .03, .012, n=8, mat='steel')
    for q, z, h in ((6.0, 1.36, -.22), (8.4, 3.14, .24), (9.4, 1.36, -.2)): g.add([(X-q, -.012, z), (X-q-.34, -.012, z), (X-q-.38, -.012, z+h), (X-q-.16, -.012, z+h), (X-q, .012, z), (X-q-.34, .012, z), (X-q-.38, .012, z+h), (X-q-.16, .012, z+h)], [(0, 1, 2, 3), (3, 2, 1, 0), (7, 6, 5, 4), (4, 5, 6, 7), (2, 6, 7, 3)], ac)
    g.cyl((X-1.05, 0, 2.20), (X-.7, 0, 2.19), .05, .035, n=8, mat='acframe')
    # markings
    for s in (1, -1):
        for i, d in enumerate(modex): k = i if s > 0 else len(modex)-1-i; side_decal(g, FUS, X, 2.45+k*.30, 2.75+k*.30, 1.96, 2.40, DECAL[d], s)
        side_decal(g, FUS, X, 5.0, 6.3, 1.78, 2.34, DECAL['star'], s); side_decal(g, NAC, X, 12.9, 15.2, 1.72, 2.16, DECAL['navy'], s); side_decal(g, NAC, X, 8.62, 9.1, 1.5, 1.95, DECAL['ewarn'], s)
    lay(g, lambda a, b: on_wing(W, X, 12.1-1.2*b, 3.9-1.3*a), DECAL['star'])
    if ladder:
        for q in (0, .42): g.cyl((X-4.6-q, 1.5, .02), (X-4.75-q, .62, 2.62), .025, n=8, mat='yellow')
        for k in range(8): t = (k+.5)/8; g.cyl((X-4.6-.15*t, 1.5-.88*t, .02+2.6*t), (X-5.02-.15*t, 1.5-.88*t, .02+2.6*t), .018, n=6, mat='yellow')
    if chains:                                                       # tie-down chains to the deck, chocks
        for s in (1, -1):
            for a, b in (((X-10.85, s*1.5, .75), (X-8.9, s*2.9, .02)), ((X-10.95, s*1.5, .75), (X-13.2, s*2.9, .02)), ((X-4.95, s*.08, .8), (X-3.4, s*1.5, .02)), ((X-5.0, s*.08, .8), (X-6.7, s*1.5, .02))): chain(g, a, b); d = (Vector(b)-Vector(a)).normalized(); c = Vector(b)-d*.45; g.cyl(c-d*.13, c+d*.13, .035, n=8, mat='gearyellow')
        for y in (1.62, -1.62):
            for q in (10.42, 11.28): g.prism([(X-q-.09, y-.28), (X-q+.09, y-.28), (X-q+.09, y+.28), (X-q-.09, y+.28)], 0, .17, 'gearyellow', poly1=[(X-q-.04, y-.28), (X-q+.04, y-.28), (X-q+.04, y+.28), (X-q-.04, y+.28)])
            for q in (-.3, .3): g.cyl((X-10.3, y+q, .07), (X-11.4, y+q, .07), .018, n=6, mat='steel')
    return g

def chain(g, a, b, sag=.05, d=.0125, **k):
    """tie-down chain with a little slack"""
    a, b = Vector(a), Vector(b); g.links([a.lerp(b, t/10)-Vector((0, 0, sag*4*t/10*(1-t/10))) for t in range(11)], d, **k)

# --------------------------------------------------------------------------- E-2D
HX = 7.4
HF = [(0, .02, 2.2, 2.22, 2.18, 2, 2), (.35, .5, 2.2, 2.62, 1.75, 2, 2), (1.0, .85, 2.25, 3.0, 1.42, 2.1, 2.1), (1.9, 1.05, 2.35, 3.52, 1.22, 2.1, 2.3), (3.2, 1.14, 2.4, 3.66, 1.15, 2.2, 2.4), (8, 1.14, 2.4, 3.66, 1.15, 2.2, 2.4), (11, 1.05, 2.45, 3.6, 1.3, 2.2, 2.3), (14, .68, 2.7, 3.45, 1.9, 2.1, 2.1), (16.6, .22, 3.0, 3.25, 2.7, 2, 2), (17.2, .04, 3.1, 3.14, 3.05, 2, 2)]

def e2d(folded=True, spin=False):
    g = Geo(); X = HX; w = 'acwhite'
    W = [[(1.42, 30), (2.0, 27), (2.0, 52), (1.62, 55)], [(2.08, 27), (2.75, 27), (2.75, 50), (2.08, 52)], [(1.18, 56), (1.6, 58), (1.9, 88), (1.35, 88)]]
    body(g, HF, X, w, ds=.35, n=96, cut=W); twinseat(g, X, 2.45, 2.36, .42, .80, .66, spin)
    for s in (1, -1):
        with g.at(sc=(1, s, 1)):
            wing(g, [(.4, 3.5, 5.4, 8.6, .5), (3.3, 3.55, 5.5, 8.45, .44), (4.4, 3.57, 5.56, 8.4, .40)], X, w)
            out = [(4.45, 3.57, 5.56, 8.4, .40), (8, 3.66, 5.85, 8.0, .28), (12.2, 3.76, 6.15, 7.55, .17)]
            if folded:                                                # swung back along the fuselage, leading edge down
                with g.part('fold.', (X-8.3, 3.9, 3.0), (1, 0, 0)), g.at(M=Matrix.Translation((X-8.3, 3.9, 3.0)) @ Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (-1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Translation((-(X-7), -4.45, -3.57))): wing(g, out, X, w)
            else:
                with g.part('fold.', (X-7, 4.42, 3.57), (1, 0, 0)): wing(g, out, X, w)
            N = [(3.5, .30, 2.98, 3.28, 2.68, 2, 2, 3.3), (4.0, .5, 2.95, 3.5, 2.42, 2.2, 2.2, 3.3), (5.5, .58, 2.9, 3.62, 2.2, 2.4, 2.6, 3.3), (7.6, .55, 2.95, 3.6, 2.3, 2.3, 2.5, 3.3), (9.4, .3, 3.2, 3.5, 2.8, 2, 2, 3.3), (9.9, .12, 3.3, 3.42, 3.15, 2, 2, 3.3)]
            body(g, N, X, w, ds=.4, n=24); g.cbox((X-3.95, 3.3, 2.46), (.5, .5, .3), 'dark')
            if not spin:
                with g.part('prop.', (X-3.4, 3.3, 2.98), (1, 0, 0)), g.at((X-3.4, 3.3, 2.98), ry=math.pi/2): propeller(g)
            wing(g, [(.0, 3.18, 14.6, 16.7, .2), (2.0, 3.5, 14.75, 16.6, .17), (4.0, 3.85, 14.9, 16.5, .12)], X, w)
            for y, z0, z1 in ((1.9, 3.45, 4.9), (4.0, 2.9, 4.95)):
                with g.at((0, y, 0), rx=R(90-0)): wing(g, [(z0, 0, 14.7, 16.75, .12), (z1, 0, 15.4, 16.7, .08)], X, w)
            g.cyl((X-7.2, 3.3, 2.4), (X-7.3, 3.3, .5), .10, n=12, mat='white'); g.cyl((X-8.4, 3.3, 2.4), (X-7.3, 3.3, .9), .06, n=8, mat='white'); wheel(g, (X-7.3, 3.3, .46), .46, .34)
            g.add([(X-6.4, 3.75, 2.3), (X-8.4, 3.75, 2.3), (X-8.3, 3.85, 1.35), (X-6.5, 3.85, 1.35)], [(0, 1, 2, 3), (3, 2, 1, 0)], w)
            side_decal(g, HF, X, 9.0, 11.2, 2.15, 2.85, DECAL['star'], s if s > 0 else 1); side_decal(g, HF, X, 4.6, 7.6, 2.5, 3.05, DECAL['navy'], 1)
            for q in W: pane(g, HF, X, q, 'canopy', 'acframe', w=.034)
            pane(g, HF, X, [(6.2, 14), (6.7, 14), (6.7, 32), (6.2, 32)], frame=w)
    # windscreen, dome, pylon
    g.prism([(X-7.0, -.35), (X-8.9, -.35), (X-8.9, .35), (X-7.0, .35)][::-1], 3.5, 4.75, w, poly1=[(X-7.5, -.22), (X-8.6, -.22), (X-8.6, .22), (X-7.5, .22)][::-1])
    with g.part('dome', (X-8.0, 0, 5.05), (0, 0, 1)), g.at((X-8.0, 0, 5.05)): g.lathe([(.4, -.36), (2.0, -.30), (3.2, -.14), (3.62, -.03), (3.66, .03), (3.2, .16), (2.0, .32), (.5, .40), (0, .41)], 48, w, True, False); g.lathe([(3.05, .185), (3.15, .172)], 48, 'acframe', False, False)
    g.cyl((X-2.3, 0, 1.3), (X-2.2, 0, .3), .08, n=10, mat='white'); [wheel(g, (X-2.2, y, .3), .3, .18) for y in (-.18, .18)]
    g.cyl((X-15.6, 0, 2.6), (X-17.4, 0, 2.2), .05, n=8, mat='white')
    return g

def propeller(g, r=2.05, n=8, axis=True):
    g.lathe([(.26, -.3), (.27, 0), (.2, .22), (.05, .4), (0, .42)], 20, 'acframe')
    for k in range(n):
        with g.at((0, 0, 0), rz=TAU*k/n):
            st = [(.24, .11, 28), (.6, .17, 38), (1.1, .2, 52), (1.6, .19, 64), (r, .10, 72)]
            rows = [[(math.cos(R(b))*c*(q-.45)*-1*1.0, y, math.sin(R(90-b))*c*(q-.45)*1.2+c*c*.25*(y/r)) for q in (0, 1)] for y, c, b in st]
            g.grid(rows, 'acframe'); g.grid(rows, 'acframe', flip=True)
            g.add([rows[-2][0], rows[-2][1], rows[-1][1], rows[-1][0]], [(0, 1, 2, 3), (3, 2, 1, 0)], 'yellow') if 0 else None

# --------------------------------------------------------------------------- MH-60R
SX = 5.0
SF = [(0, .05, 1.16, 1.24, 1.06, 2, 2), (.12, .36, 1.16, 1.42, .92, 2.2, 2.2), (.45, .62, 1.18, 1.56, .78, 2.4, 2.4), (.95, .84, 1.26, 1.70, .68, 2.6, 2.8), (1.45, .95, 1.36, 2.10, .64, 2.6, 3), (1.95, 1.02, 1.46, 2.50, .62, 2.8, 3.4), (2.45, 1.07, 1.52, 2.70, .6, 3, 3.6), (3.2, 1.10, 1.55, 2.76, .6, 3.2, 3.8), (7.2, 1.10, 1.6, 2.78, .6, 3.4, 4), (8.6, .92, 1.8, 2.74, .92, 3, 3.2), (9.8, .55, 2.05, 2.66, 1.42, 2.5, 2.6), (12.2, .36, 2.3, 2.66, 1.92, 2.2, 2.2), (14.0, .25, 2.45, 2.7, 2.2, 2, 2)]

def mh60(folded=True, rotor=True):
    g = Geo(); X = SX; m = 'heligrey'
    W = [[(1.02, 40), (1.5, 40), (2.02, 88), (1.0, 88)], [(1.62, 12), (2.62, 10), (2.62, 44), (2.0, 48)], [(.55, -48), (1.05, -44), (1.05, -14), (.62, -16)]]
    body(g, SF, X, m, ds=.35, n=96, cut=W); twinseat(g, X, 2.35, 1.28, .46, .78, .72, rotor)
    body(g, [(2.6, .5, 2.74, 2.9, 2.5, 2, 2), (3.4, .85, 2.8, 3.32, 2.5, 2.6, 2), (5.4, .9, 2.8, 3.42, 2.5, 2.6, 2), (7.4, .7, 2.78, 3.2, 2.5, 2.4, 2), (9.2, .25, 2.7, 2.86, 2.5, 2, 2)], X, m, ds=.35)
    for s in (1, -1):
        with g.at(sc=(1, s, 1)):
            body(g, [(3.7, .30, 3.0, 3.3, 2.7, 2.2, 2.2, .82), (4.2, .37, 3.0, 3.38, 2.62, 2.2, 2.2, .82), (6.2, .37, 3.0, 3.38, 2.62, 2.2, 2.2, .84), (7.3, .27, 3.0, 3.28, 2.74, 2, 2, .9)], X, m, ds=.4, n=20)
            g.add([(X-3.69, .82+.24*math.cos(TAU*k/16), 3.0+.24*math.sin(TAU*k/16)) for k in range(16)], [tuple(range(16))], 'dark'); g.add([(X-7.31, .9+.2*math.cos(-TAU*k/16), 3.0+.2*math.sin(-TAU*k/16)) for k in range(16)], [tuple(range(16))], 'dark')
            P = lambda q, z, e=.012: (X-q, surf_y(SF, q, z)+e, z)
            [pane(g, SF, X, q, 'canopy', 'acframe', w=.034) for q in W]
            pane(g, SF, X, [(4.7, 10), (5.6, 10), (5.6, 38), (4.7, 38)], frame='acframe'); pane(g, SF, X, [(6.75, 12), (7.25, 12), (7.25, 34), (6.75, 34)], frame='acframe')
            g.tube([P(3.35, .8, .02), P(3.35, 2.6, .02), P(6.6, 2.6, .02), P(6.6, .8, .02)], .025, 5, m); g.cyl(P(3.3, 2.66, .03), P(7.6, 2.66, .03), .03, n=6, mat='acframe')
            g.cyl((X-2.9, .9, .85), (X-3.1, 1.42, .42), .10, n=10, mat=m); wheel(g, (X-3.1, 1.55, .34), .34, .24)
            wing(g, [(.15, 2.42, 13.3, 14.4, .1), (2.15, 2.42, 13.35, 14.3, .06)], X, m)
            side_decal(g, SF, X, 9.2, 11.8, 2.1, 2.52, DECAL['navy'], 1); side_decal(g, SF, X, 7.0, 8.3, 1.4, 1.95, DECAL['star'], 1)
    with g.at((0, 0, 0), rx=R(90)):                                   # fin, swept
        wing(g, [(2.3, 0, 13.2, 14.6, .28), (3.4, 0, 14.1, 15.3, .22), (4.35, 0, 14.8, 15.8, .16)], X, m)
    g.cyl((X-15.1, 0, 4.0), (X-15.1, -.42, 4.08), .13, n=12, mat='acframe'); g.cyl((X-9.6, 0, 1.45), (X-9.9, 0, .3), .06, n=8, mat=m); [wheel(g, (X-9.9, y, .24), .24, .14) for y in (-.13, .13)]
    g.ball((X-.42, 0, .74), .24, 18, 'acframe'); g.cbox((X-.42, 0, .93), (.3, .3, .2), 'acframe'); g.cyl((X-5.2, 0, .62), (X-5.2, 0, .30), .55, .6, n=24, mat='acframe')
    g.cyl((X-4.9, 0, 3.35), (X-4.9, 0, 3.85), .16, n=14, mat='acframe')
    if rotor:
        with g.part('rotor', (X-4.9, 0, 3.9), (0, 0, 1)), g.at((X-4.9, 0, 3.9)): rotor_main(g, folded)
        with g.part('tailrotor', (X-15.1, -.5, 4.08), (0, -math.cos(R(12)), math.sin(R(12)))), g.at((X-15.1, -.5, 4.08), rx=R(90-12)): rotor_tail(g)
    # rescue hoist, weapon racks, aerials, steps, lights
    g.cyl((X-3.55, -1.25, 2.92), (X-4.25, -1.25, 2.92), .13, n=14, mat='acframe'); g.cyl((X-3.9, -.8, 2.86), (X-3.9, -1.3, 2.95), .06, n=8, mat=m); g.cyl((X-3.9, -1.28, 2.82), (X-3.9, -1.28, 2.45), .012, n=5, mat='wire'); g.cbox((X-3.9, -1.28, 2.4), (.1, .1, .16), 'orange')
    for s in (-1, 1):
        g.prism([(X-7.0, min(s*1.0, s*1.95)), (X-6.2, min(s*1.0, s*1.95)), (X-6.2, max(s*1.0, s*1.95)), (X-7.0, max(s*1.0, s*1.95))], 1.22, 1.30, m); g.cyl((X-6.6, s*1.0, .9), (X-6.6, s*1.8, 1.22), .04, n=8, mat=m)
        missile(g, (X-6.5, s*1.75, 1.0), 2.8, .16, .10, 'acframe', 'white') if s > 0 else [missile(g, (X-6.5, s*1.75+q, z), 1.63, .09, .07, 'olive') for q in (-.17, .17) for z in (.88, 1.12)]
        g.cbox((X-2.6, s*1.06, .72), (.5, .16, .05), 'acframe'); g.cyl((X-1.0, s*.62, 1.62), (X-.55, s*.66, 1.66), .014, n=6, mat='steel')
    for q in (8.4, 10.2, 11.6): g.add([(X-q, 0, table(SF, q)[3]+.02), (X-q-.3, 0, table(SF, q)[3]+.02), (X-q-.36, 0, table(SF, q)[3]-.26), (X-q-.14, 0, table(SF, q)[3]-.26)], [(0, 1, 2, 3), (3, 2, 1, 0)], m)
    g.cyl((X-6.6, 0, 3.42), (X-6.6, 0, 3.52), .06, n=10, mat='lampred'); g.tube([(X-9.0, .45, 2.75), (X-9.0, .5, 2.95), (X-13.4, .22, 3.0), (X-13.4, .2, 2.7)], .015, 6, 'acframe')
    return g

def rotor_main(g, folded=False, r=8.18):
    """elastomeric hub: spindles, dampers, pitch links, swashplate; blades droop parked and cone in flight"""
    g.cyl((0, 0, -.42), (0, 0, -.34), .34, n=28, mat='steel'); g.cyl((0, 0, -.34), (0, 0, -.28), .30, n=28, mat='acframe')
    g.prism([(.46*math.cos(TAU*k/16)*(1 if k % 4 == 0 else .74), .46*math.sin(TAU*k/16)*(1 if k % 4 == 0 else .74)) for k in range(16)], -.10, .10, 'steel'); g.lathe([(.34, .10), (.36, .16), (.26, .27), (0, .31)], 24, 'acframe')
    for k in range(4):
        a = TAU*k/4+.3 if not folded else math.pi+(k-1.5)*R(7.5)
        with g.at((0, 0, .02), rz=a):
            g.cyl((.34, 0, 0), (.62, 0, 0), .11, .085, n=12, mat='steel'); g.cyl((.62, 0, 0), (1.12, 0, .02), .075, .06, n=10, mat='acframe'); g.cyl((.42, .10, .04), (.92, .19, .03), .028, n=8, mat='chrome'); g.cyl((.92, .17, .03), (.92, .02, .02), .03, n=8, mat='steel')
            g.cyl((.70, -.20, .0), (.32, -.20, -.32), .018, n=8, mat='steel'); g.cyl((.70, -.20, 0), (.70, 0, 0), .028, n=8, mat='steel')
            st = [(1.0, .30), (1.35, .50), (1.6, .53), (4.5, .53), (7.4, .53), (7.75, .49), (r, .32)]; z = lambda x: .02+(-.0046*x*x if folded else .0032*x*x)
            for sg in (1, -1): g.grid([[(x-(.30*(x-7.4) if x > 7.4 else 0)*(q == 1), c*(q-.27), z(x)+sg*c*.095*h-(q-.27)*c*.10) for q, h in ((0, 0), (.03, .45), (.12, .85), (.30, 1), (.6, .65), (1, .02))] for x, c in st], 'blade', flip=sg > 0)
            for x0, x1 in ((7.0, 7.35),): g.grid([[(x, .53*(q-.27), z(x)+.0535*h-(q-.27)*.053) for q, h in ((.03, .47), (.12, .87), (.30, 1.02), (.6, .67), (.98, .06))] for x in (x0, x1)], 'yellow', flip=True)

def rotor_tail(g, r=1.68):
    g.cyl((0, 0, -.1), (0, 0, .1), .14, n=12, mat='acframe')
    for k in range(4):
        with g.at((0, 0, .05), rz=TAU*k/4): g.box(.1, r, -.11, .11, -.012, .012, 'blade')
