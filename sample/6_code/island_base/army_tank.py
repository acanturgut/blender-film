"""Heavy arms of the island base: tank(), flak(), jeep(). All fictional. Built from army_kit's parts; front +x, left +y, ground z = 0, metres.

    A.paints(); g = Geo(); tank(g); d = rigged(g, 'Tank1')     # d[None] body, d['turret'], d['gun'];  flak: d[None], d['turn'], d['gun'];  jeep: o = g.obj('Jeep1')
rigged() is g.rig() plus paints that fit the moving parts (see there). The parts are already parented (gun -> turret -> body) and sit on their hinges:
place only d[None]; give each part one angle in radians, about its own local Y:
    d['turret'].rotation_euler.y = a      # a > 0 turns to the left, like rotation_euler.z of the whole thing; same for the flak's 'turn'
    d['gun'].rotation_euler.y = -e        # e > 0 lifts the muzzle; tank -6 .. 20 degrees, flak -5 .. 85 degrees
Copies: share the meshes (o.data) of one rig, or call again with another seed. flak_seats() and flak_muzzles() give the gunners' places and the start of the tracers."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, random, functools, bpy, numpy as np
from mathutils import Matrix, Vector
import army_kit as A
from army_kit import bx, bolt, bolts, hose, louvre, door, handle, headlamp, mark, slant, ring_, frame_of, TAU
from meshkit import Geo
C, S = math.cos, math.sin; V = Vector; UP, FW, LF = (0, 0, 1), (1, 0, 0), (0, 1, 0)

# ------------------------------------------------------------------ helpers
def stamp(g, s, M=None):
    """copies a finished small Geo to a place; much faster than building it again"""
    Q = g.M @ (M or Matrix()); a = np.array(Q); P = np.array(s.v, float).reshape(-1, 3) @ a[:3, :3].T+a[:3, 3]; o, k = len(g.v), len(g.f); rev = Q.determinant() < 0; g.v.extend(map(tuple, P.tolist())); g.f.extend([tuple(i+o for i in (reversed(f) if rev else f)) for f in s.f]); g.m.extend(s.m); g.p.extend([g.cur]*len(s.f)); g.uv.update({k+i: (q[2:]+q[:2] if rev else q) for i, q in s.uv.items()})
def side(g, P, y0, y1, mat, c=.012, P1=None):
    """plate or block with the outline P in the side view (x, z), chamfered"""
    with g.at(rx=math.pi/2): slant(g, P, P1 or P, -y1, -y0, mat, c)
def place(o, x, y): """matrix with the given x and y directions"""; x = V(x).normalized(); z = x.cross(V(y)).normalized(); y = z.cross(x); M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = V(o); return M
def weld(g, P, r=.007, mat='a_camo'): g.tube(P, r, 5, mat, False)
@functools.lru_cache(None)
def brick(w, h, t, mat, n):
    """box of reactive armour: lid with pressed rim, bolts, lug"""
    g = Geo(); bx(g, -w/2, w/2, -h/2, h/2, 0, t, mat, .009); k = .022; bx(g, -w/2+k, w/2-k, -h/2+k, h/2-k, t-.003, t+.006, mat, .004); [bolt(g, (x*(w/2-.045), y*(h/2-.045), t+.006), UP, .0085, mat) for x in (-1, 1) for y in ((-1, 1) if n > 2 else (0,))]; bx(g, -.03, .03, h/2-.004, h/2+.016, t*.35, t*.6, mat, .003); return g
def bricks(g, q, nx, nz, t=.075, gap=.012, mat='a_camo', skip=(), n=4, r=None):
    """a wall of them on the face q (four corners: bottom left, bottom right, top right, top left, seen from outside)"""
    q = [V(p) for p in q]; f = lambda u, v: (q[0]*(1-u)+q[1]*u)*(1-v)+(q[3]*(1-u)+q[2]*u)*v
    for i in range(nx):
        for j in range(nz):
            if (i, j) in skip: continue
            a, b, c, d = f(i/nx, (j+.5)/nz), f((i+1)/nx, (j+.5)/nz), f((i+.5)/nx, j/nz), f((i+.5)/nx, (j+1)/nz); M = place(f((i+.5)/nx, (j+.5)/nz), b-a, d-c); k = lambda x: round((x-gap)*100)/100
            stamp(g, brick(k((b-a).length), k((d-c).length), t, mat, n), M @ Matrix.Rotation(r.uniform(-.006, .006) if r else 0, 4, 'Z') @ Matrix.Translation((0, 0, r.uniform(0, .004) if r else 0)))
def shackle(g, p, d, r=.045):
    """tow hook with a shackle through it, pointing along d"""
    M = place(p, d, LF)
    with g.at(M=M): bx(g, -.02, .02, -.09, .09, -.09, .09, 'a_camo', .006); bolts(g, [(.02, y, z) for y in (-.065, .065) for z in (-.065, .065)], FW, .011); g.tube([(.0, 0, -.055), (.07, 0, -.06), (.115, 0, -.02), (.115, 0, .03), (.075, 0, .055), (.035, 0, .045)], .021, 8, 'a_dark'); g.tube([(.06+.125*S(a), .062*C(a)*(1 if abs(C(a)) > .3 else 1), -.02-.16*S(a)*.75) for a in np.linspace(0, math.pi, 13)], .0145, 8, 'a_steel'); g.cyl((.06, -.085, -.02), (.06, .085, -.02), .016, n=10, mat='a_steel'); g.cyl((.06, .072, -.02), (.06, .094, -.02), .026, n=6, mat='a_steel')
def eye(g, p, d, up=UP, r=.05):
    """end of a tow rope: thimble and pressed sleeve"""
    d, u = V(d).normalized(), V(up).normalized(); s = d.cross(u); p = V(p); g.cyl(p, p+d*.13, .027, .024, n=12, mat='a_steel'); g.tube([p+d*(.13+r*1.3*(1-C(a)))+s*r*S(a) for a in np.linspace(0, TAU, 17)], .015, 7, 'a_steel', False)
def whip(g, p, h, r=.0075, lean=(0, 0)):
    """aerial on a spring foot"""
    with g.at(p): g.lathe([(.055, 0), (.055, .02), (.035, .035), (.035, .09), (.018, .10)], 14, 'a_dark'); g.tube([(.024*C(a), .024*S(a), .10+.10*a/(TAU*6)) for a in np.arange(0, TAU*6, .7)], .0048, 5, 'a_steel'); g.cyl((0, 0, .20), (0, 0, .27), .017, .012, n=8, mat='a_brass'); g.tube([(lean[0]*t*t, lean[1]*t*t, .27+h*t) for t in np.linspace(0, 1, 10)], r, 5, 'a_dark'); g.ball((lean[0], lean[1], .27+h), r*1.8, 6, 'a_dark')
def periscope(g, p, rz, w=.15, h=.075, mat='a_camo'):
    with g.at(p, rz=rz): bx(g, -.075, .035, -w/2-.014, w/2+.014, -.02, h+.012, mat, .006); g.add([(.0365, -w/2, .008), (.0365, w/2, .008), (.0365, w/2, h-.004), (.0365, -w/2, h-.004)], [(0, 1, 2, 3)], 'a_glass'); bx(g, -.08, .062, -w/2-.02, w/2+.02, h+.010, h+.020, mat, .004)
def roll(g, a, b, r, mat='a_cloth', seed=0, straps=3):
    """rolled canvas: soft folds, spiral at the ends, straps with buckles"""
    q = random.Random(seed); a, b = V(a), V(b); d, s, t = frame_of(b-a); L = (b-a).length; n, m = 26, 26; ph = [q.uniform(0, TAU) for _ in range(5)]; f = lambda u, k: r*(1+.045*S(3*k+ph[0]+u*3)+.03*S(5*k+ph[1]-u*7)+.022*S(9*k+u*13+ph[2])+.03*S(u*L*9+ph[3])*S(k*2+ph[4])-sum(.10*math.exp(-((u-(i+.5)/straps)/.022)**2) for i in range(straps)))
    g.loft([[tuple(a+d*L*u+(s*C(k)+t*S(k))*f(u, k)*(1 if 0 < u < 1 else .93)) for k in np.arange(m)*TAU/m] for u in np.linspace(0, 1, n)], mat)
    for p, e in ((a, -1), (b, 1)): g.tube([p+d*e*.006+(s*C(k*e)+t*S(k*e))*r*.92*k/(TAU*3.2) for k in np.linspace(.6, TAU*3.2, 46)], .009, 5, mat)
    for i in range(straps): u = (i+.5)/straps; g.loft([[tuple(a+d*(L*u+e)+(s*C(k)+t*S(k))*(f(u, k)+.004)) for k in np.arange(m)*TAU/m] for e in (-.016, .016)], 'a_dark', False, False); p = a+d*L*u+t*(f(u, math.pi/2)+.006)
def net(g, a, b, r, seed=0):
    """rolled camouflage net: lumpy core, strips of cloth in three colours sticking out, two ropes"""
    q = random.Random(seed); roll(g, a, b, r*.86, 'a_dark', seed, 2); a, b = V(a), V(b); d, s, t = frame_of(b-a); L = (b-a).length
    for i in range(int(2600*L)):
        k, u, w, h = q.uniform(0, TAU), q.uniform(-.01, L+.01), q.uniform(.010, .022), q.uniform(.03, .07); n = s*C(k)+t*S(k); e = (d*q.uniform(-1, 1)+(t*C(k)-s*S(k))*q.uniform(-1, 1)).normalized(); f = e.cross(n); o = a+d*u+n*r*q.uniform(.80, 1.0); g.add([tuple(o-f*w), tuple(o+f*w), tuple(o+e*h+n*q.uniform(0, .024)+f*w*.7), tuple(o+e*h+n*q.uniform(0, .024)-f*w*.7)], [(0, 1, 2, 3)], ('a_green', 'a_green', 'a_cloth', 'a_bag')[i % 4])
    for u in (.22, .78): g.tube([a+d*L*u+(s*C(k)+t*S(k))*r*1.03 for k in np.linspace(0, TAU, 25)], .006, 5, 'a_rope', False)
def bag(g, p, l, w, h, rz=0., mat='a_cloth', seed=0):
    """filled kit bag with lid, straps, buckles"""
    q = random.Random(seed); e = [q.uniform(.92, 1.07) for _ in range(16)]
    with g.at(p, rz=rz):
        sq = lambda c, k: math.copysign(abs(c)**k, c); g.loft([[(u*l/2, w/2*s*e[j]*sq(C(a), .6), h/2+h/2*s2*sq(S(a), .55)*(1+.05*S(5*u+j))) for j, a in enumerate(np.arange(16)*TAU/16)] for u, s, s2 in ((-1, .55, .5), (-.97, .85, .8), (-.8, .98, .97), (-.3, 1.03, 1.), (.3, 1., 1.03), (.8, .98, .97), (.97, .85, .8), (1, .55, .5))], mat)
        for x in (-l*.24, l*.24): g.tube([(x, w/2*1.05*sq(C(a), .6), h/2+h/2*1.04*sq(S(a), .55)) for a in np.linspace(-.6, math.pi+.6, 17)], .008, 5, 'a_dark'); bx(g, x-.018, x+.018, w/2*1.03, w/2*1.03+.012, h*.42, h*.60, 'a_steel', .003)
def cushion(g, x0, x1, y0, y1, z0, z1, mat='a_cloth', seed=0):
    """upholstery: soft rounded pad, thickest direction free, with piping round the upper edge and sagging middle"""
    q = random.Random(seed); X, Y, Z = (x0+x1)/2, (y0+y1)/2, (z0+z1)/2; a, b, h = (x1-x0)/2, (y1-y0)/2, (z1-z0)/2; n = 28; f = [q.uniform(-1, 1) for _ in range(n)]; sq = lambda c, k: math.copysign(abs(c)**k, c)
    out = lambda e, z, w=0.: [(X+(a-e)*sq(C(t), .42), Y+(b-e)*sq(S(t), .42), Z+z+w*f[i]) for i, t in enumerate(np.arange(n)*TAU/n)]; g.loft([out(.05, -h), out(.008, -h*.86), out(0, -h*.4), out(.004, 0), out(0, h*.4), out(.008, h*.80, .001), out(.03, h*.98, .002), out(.09, h*1.02, .003), out(min(a, b)*.62, h*.93, .004), out(min(a, b)*.93, h*.84)], mat); [g.tube(P+P[:1], .0055, 5, 'a_dark' if mat == 'a_cloth' else mat, False) for P in (out(.001, h*.72), out(.001, -h*.72))]
def ammobox(g, p, rz=0., l=.34, w=.17, h=.21, mat='a_green'):
    with g.at(p, rz=rz): bx(g, -l/2, l/2, -w/2, w/2, 0, h*.86, mat, .008); bx(g, -l/2-.006, l/2+.006, -w/2-.006, w/2+.006, h*.84, h, mat, .008); g.tube([(-.06, 0, h), (-.055, 0, h+.03), (.055, 0, h+.03), (.06, 0, h)], .006, 6, 'a_steel', False); bx(g, l/2, l/2+.012, -.02, .02, h*.55, h*.93, 'a_steel', .003); [bx(g, -l/2+.02, l/2-.02, *sorted((s*w/2, s*(w/2+.005))), h*k, h*k+.012, mat, .002) for s in (-1, 1) for k in (.25, .6)]
def round_(g, p, d, l=.13, r=.0095):
    """one cartridge"""
    d = V(d).normalized(); p = V(p); g.cyl(p, p+d*l*.68, r, n=7, mat='a_brass'); g.cyl(p+d*l*.68, p+d*l*.76, r, r*.62, n=7, mat='a_brass', cap=False); g.cyl(p+d*l*.76, p+d*l, r*.60, r*.12, n=7, mat='a_steel')
def belt_of(g, P, d, l=.13, r=.0095, gap=2.25):
    """cartridge belt along P, all rounds pointing to d, with steel links"""
    P = np.array([tuple(p) for p in P], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; d = V(d).normalized()
    for q in np.arange(0, L[-1], r*gap): p = V([np.interp(q, L, P[:, k]) for k in range(3)]); round_(g, p, d, l, r); g.cyl(p+d*l*.30, p+d*l*.48, r*1.22, n=7, mat='a_dark')
def hmg(g):
    """heavy machine gun on its cradle; x forward, foot at the origin, axis of the bore .21 above it"""
    z = .21; g.cyl((0, 0, -.02), (0, 0, .08), .030, n=12, mat='a_dark'); g.tube([(-.02, -.055, z+.01), (-.02, -.055, .10), (-.02, 0, .07), (-.02, .055, .10), (-.02, .055, z+.01)], .013, 7, 'a_dark'); bx(g, -.36, .16, -.040, .040, z-.065, z+.055, 'a_dark', .006); bx(g, -.33, .02, -.036, .036, z+.052, z+.072, 'a_dark', .006); bx(g, -.40, -.35, -.046, .046, z-.075, z+.060, 'a_dark', .006); [g.cyl((-.40, s*.05, z-.04), (-.52, s*.055, z-.05), .010, n=7, mat='a_dark') for s in (-1, 1)]; [g.cyl((-.52, s*.055, z-.10), (-.52, s*.055, z+.045), .017, n=9, mat='a_wood') for s in (-1, 1)]; bx(g, -.535, -.50, -.06, .06, z+.02, z+.034, 'a_dark', .003); g.cyl((-.10, -.04, z+.02), (-.10, -.085, z+.02), .010, n=7, mat='a_steel'); g.ball((-.10, -.09, z+.02), .014, 8, 'a_steel')
    g.cyl((.16, 0, z), (.50, 0, z), .034, n=16, mat='a_dark'); [g.cyl((.20+.052*i, .0345*C(a), z+.0345*S(a)), (.20+.052*i, .0355*C(a), z+.0355*S(a)), .012, n=8, mat='a_rubber') for i in range(6) for a in np.arange(6)*TAU/6+.3*(i % 2)]; g.cyl((.50, 0, z), (1.24, 0, z), .0185, .0150, n=12, mat='a_dark'); [g.cyl((x, 0, z), (x+.014, 0, z), .024, n=12, mat='a_dark') for x in (.52, .80, 1.20)]; g.cyl((1.24, 0, z), (1.38, 0, z), .027, n=12, mat='a_dark'); g.cyl((1.381, 0, z), (1.383, 0, z), .010, n=10, mat='a_rubber'); [g.cyl((1.265+.035*i, .026*s, z), (1.265+.035*i, .0285*s, z), .0085, n=8, mat='a_rubber') for i in range(3) for s in (-1, 1)]
    g.cyl((1.16, 0, z+.012), (1.16, 0, z+.075), .005, n=6, mat='a_dark'); bx(g, -.22, -.19, -.022, .022, z+.07, z+.13, 'a_dark', .003); bx(g, -.12, .12, .075, .25, .03, .25, 'a_green', .008); bx(g, -.125, .125, .07, .255, .245, .262, 'a_green', .005); belt_of(g, [(-.035, y, zz) for y, zz in ((.15, .262), (.135, .300), (.105, .305), (.075, .275), (.045, z+.03))], FW); bx(g, -.09, .09, .042, .085, .05, .068, 'a_dark', .003)

# ------------------------------------------------------------------ tracks
def belt(K, sag=(), step=.02):
    """closed line round circles (x, z, r) against the clock, straight between them; sag {i: metres the run after circle i hangs through}"""
    K = np.array(K, float); n = len(K); N = []; P = []; sag = dict(sag)
    for i in range(n): d = K[(i+1) % n, :2]-K[i, :2]; L = np.hypot(*d); d /= L; s = (K[i, 2]-K[(i+1) % n, 2])/L; N.append(d*s+np.array([d[1], -d[0]])*math.sqrt(1-s*s))
    for i in range(n):
        a0, a1 = (math.atan2(q[1], q[0]) for q in (N[i-1], N[i])); a1 += TAU if a1 < a0-1e-6 else 0; P += [K[i, :2]+K[i, 2]*np.array([C(a), S(a)]) for a in np.linspace(a0, a1, max(1, int((a1-a0)*K[i, 2]/step)+1))]; p, q = K[i, :2]+K[i, 2]*N[i], K[(i+1) % n, :2]+K[(i+1) % n, 2]*N[i]; P += [p+(q-p)*t-np.array([0, sag.get(i, 0)*4*t*(1-t)]) for t in np.linspace(0, 1, max(3, int(np.hypot(*(q-p))/step)))[1:-1]]
    P = np.array(P); return P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-5]]
def pins(P, pitch):
    """the line cut into equal links -> places of the pins"""
    Q = np.r_[P, P[:1]]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = round(L[-1]/pitch); s = np.arange(n)*L[-1]/n; return np.stack([np.interp(s, L, Q[:, k]) for k in (0, 1)], 1)
@functools.lru_cache(None)
def link(p=.165, w=.58):
    """one track link: x along the track, y across, z towards the wheels. Cast body, two rubber pads, pins, end connectors with wedge bolts, guide tooth"""
    g = Geo(); h = w/2
    for s in (-1, 1):
        y0, y1 = sorted((s*.030, s*(h-.022))); bx(g, -p*.40, p*.40, y0, y1, -.020, .020, 'a_dark', .006); bx(g, -p*.35, p*.35, y0+.014, y1-.014, -.047, -.017, 'a_rubber', .009); bx(g, -p*.34, p*.34, y0+.02, y1-.03, .017, .027, 'a_rubber', .005); ye = sorted((s*(h-.026), s*(h+.010))); bx(g, p*.5-.056, p*.5+.056, *ye, -.028, .028, 'a_steel', .010); bolt(g, (p*.5, s*(h+.010), .0), (0, s, 0), .012); [g.cyl((p*.5+e*.034, s*(h+.010), 0), (p*.5+e*.034, s*(h+.017), 0), .015, n=9, mat='a_steel') for e in (-1, 1)]
    [g.cyl((e*(p*.5-.034), -h+.03, 0), (e*(p*.5-.034), h-.03, 0), .0165, n=8, mat='a_steel', cap=False) for e in (-1, 1)]; bx(g, p*.5-.050, p*.5+.050, -.026, .026, -.024, .024, 'a_dark', .006); g.loft([[(p*.5+x, y, z) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))] for a, b, z in ((.047, .023, .020), (.043, .021, .055), (.026, .013, .100), (.018, .008, .108))], 'a_steel'); return g
@functools.lru_cache(None)
def roadwheel(r=.375, w=.18, gap=.055, rim='a_camo', holes=0):
    """double wheel: rubber tyres, dished steel discs, hub with bolts and oil glass; axle along z, outer side +z"""
    g = Geo(); t = r-.052
    for s in (1, -1):
        z = lambda q: s*q
        prof = [(t, gap), (r-.006, gap), (r, gap+.010), (r, gap+w-.010), (r-.006, gap+w), (t, gap+w)]; g.lathe([(a, z(b)) for a, b in prof], 44, 't_tyre', False, False); g.lathe([(a, z(b)) for a, b in ((t+.004, gap+.004), (t+.004, gap+w+.004), (t-.012, gap+w+.010), (t-.020, gap+w-.002), (t-.036, gap+w-.030), (.62*r, gap+.075), (.46*r, gap+.052), (.40*r, gap+.050), (.36*r, gap+.055), (.35*r, gap+.02), (.35*r, 0))], 44, rim if s > 0 else 'a_dark', False, False)
    z = gap+.052; [bolt(g, (.40*r*C(a), .40*r*S(a), z), UP, .0125) for a in np.arange(12)*TAU/12]; g.lathe([(.36*r, z-.01), (.33*r, z+.035), (.30*r, z+.045), (.24*r, z+.055), (.235*r, z+.085), (.20*r, z+.10), (.004, z+.10)], 30, rim, False, True); bolts(g, ring_((0, 0, z+.052), UP, .275*r, 8), UP, .008); g.cyl((0, 0, z+.10), (0, 0, z+.112), .10*r, n=12, mat='a_brass'); g.cyl((0, 0, z+.112), (0, 0, z+.114), .07*r, n=12, mat='a_glass')
    for i in range(holes): a = TAU*(i+.5)/holes; q = .70*r; g.cyl((q*C(a), q*S(a), gap+.090), (q*C(a), q*S(a), gap+.097), .085*r, n=14, mat='a_rubber')
    if r > .2:
        for i in range(8):          # stiffening ribs
            with g.at(rz=TAU*(i+.5)/8): side(g, [(.42*r, gap+.040), (.62*r, gap+.066), (t-.028, gap+w-.042), (t-.028, gap+w-.018), (.62*r, gap+.100), (.42*r, gap+.078)], -.0085, .0085, rim, .003)
    return g
@functools.lru_cache(None)
def sprocket(teeth, rp, w=.58):
    """drive wheel: two toothed rings with bolts, drum between them; axle along z, first tooth at angle 0"""
    g = Geo(); a = TAU/teeth; o = []
    for i in range(teeth): o += [((rp+q)*C(i*a+k*a), (rp+q)*S(i*a+k*a)) for k, q in ((-.36, -.034), (-.30, -.030), (-.17, .012), (-.09, .034), (.09, .034), (.17, .012), (.30, -.030), (.36, -.034))]
    for z0, z1 in ((w/2-.050, w/2-.012), (-w/2+.012, -w/2+.050)): g.prism(o, z0, z1, 'a_steel')
    z = w/2-.012; g.lathe([(rp-.045, z), (rp-.06, z+.012), (rp-.10, z+.012), (rp-.12, z-.02), (.17, z-.045), (.15, z-.01), (.12, z+.02), (.06, z+.03), (.004, z+.03)], 40, 'a_camo', False, True); bolts(g, ring_((0, 0, z+.012), UP, rp-.08, teeth), UP, .012); bolts(g, ring_((0, 0, z-.012), UP, .145, 10), UP, .010); g.lathe([(rp-.09, -w/2+.03), (rp-.09, w/2-.03)], 36, 'a_dark', False, False); g.lathe([(rp-.05, -w/2+.012), (.05, -w/2+.012)], 36, 'a_dark', False, False); return g
RUN = dict(wheels=[-2.05+.82*i for i in range(6)], z=.447, r=.375, idler=(2.93, .665, .285), drive=(-2.93, .665), roll=((1.62, .985), (0., 1.0), (-1.62, .985)), rr=.105, pitch=.165, teeth=13, y=1.415)
def gear(g, s, seed=0):
    """running gear of one side (s = 1 left, -1 right): wheels, arms, dampers, rollers, idler, drive wheel, links"""
    q, r = RUN, random.Random(seed*2+s); t = .030; rp = q['teeth']*q['pitch']/TAU; K = [(x, q['z'], q['r']+t) for x in q['wheels']]+[(*q['idler'][:2], q['idler'][2]+t)]+[(x, z, q['rr']+t) for x, z in q['roll']]+[(*q['drive'], rp)]; P = pins(belt(K, {5: .0, 6: .030, 7: .050, 8: .046, 9: .034}), q['pitch']); n = len(P)
    with g.at(sc=(1, s, 1)):
        for i in range(n): a, b = P[i], P[(i+1) % n]; m = (a+b)/2; d = (b-a)/np.linalg.norm(b-a); d += np.array([-d[1], d[0]])*r.uniform(-.012, .012); M = Matrix((V((d[0], 0, d[1])), V((0, 1, 0)), V((-d[1], 0, d[0])))).transposed().to_4x4(); M.translation = (m[0], q['y'], m[1]); stamp(g, link(), M)
        W = lambda x, z, geo, a=0.: stamp(g, geo, Matrix.Translation((x, q['y'], z)) @ Matrix.Rotation(-math.pi/2, 4, 'X') @ Matrix.Rotation(a, 4, 'Z'))
        for i, x in enumerate(q['wheels']): W(x, q['z'], roadwheel(), r.uniform(0, 6)); g.cyl((x, 1.06, q['z']), (x, q['y'], q['z']), .055, n=12, mat='a_dark'); side(g, [(x-.085, q['z']-.05), (x+.02, q['z']-.10), (x+.50, .56), (x+.55, .66), (x+.46, .74), (x-.02, q['z']+.10)], 1.10, 1.165, 'a_dark'); g.cyl((x+.48, 1.02, .655), (x+.48, 1.19, .655), .115, n=20, mat='a_dark'); bolts(g, ring_((x+.48, 1.19, .655), LF, .085, 8), LF, .010)
        for i in (0, 1, 5): x = q['wheels'][i]; g.cyl((x+.05, 1.20, q['z']+.05), (x-.12, 1.16, .92), .036, n=10, mat='a_steel'); g.cyl((x-.02, 1.185, .62), (x-.12, 1.16, .93), .050, n=12, mat='a_dark')
        for x, z in q['roll']: stamp(g, roadwheel(q['rr'], .10, .06), Matrix.Translation((x, q['y'], z)) @ Matrix.Rotation(-math.pi/2, 4, 'X')); g.cyl((x, 1.06, z), (x, q['y'], z), .035, n=10, mat='a_dark')
        W(*q['idler'][:2], roadwheel(q['idler'][2], .17, .055, 'a_camo', 8), .3); side(g, [(q['idler'][0]-.52, .60), (q['idler'][0]+.03, .59), (q['idler'][0]+.06, .74), (q['idler'][0]-.50, .80)], 1.09, 1.16, 'a_dark'); a = np.arctan2(P[:, 1]-q['drive'][1], P[:, 0]-q['drive'][0]); k = int(np.argmin(np.where(np.hypot(P[:, 0]-q['drive'][0], P[:, 1]-q['drive'][1]) < rp+.01, np.abs(np.abs(a)-math.pi), 9))); W(*q['drive'], sprocket(q['teeth'], rp), -(a[k]+math.pi/q['teeth'])); g.cyl((q['drive'][0], 1.02, q['drive'][1]), (q['drive'][0], 1.16, q['drive'][1]), .24, n=24, mat='a_dark'); bolts(g, ring_((q['drive'][0], 1.16, q['drive'][1]), LF, .205, 12), LF, .012)
def skirts(g, s, r):
    """seven side plates on hinges with rubber edges, the front ones carry bricks; every one hangs a little differently"""
    X = [3.02, 2.16, 1.30, .44, -.42, -1.28, -2.12, -2.98]
    with g.at(sc=(1, s, 1)):
        for i, (x1, x0) in enumerate(zip(X, X[1:])):
            with g.at((0, 1.785, 1.17), rx=r.uniform(-.004, .035)*(1.8 if i > 4 else 1), ry=r.uniform(-.006, .006)):
                a, b = x0+.008, x1-.008; top = -.02; bot = -.60+(.10 if i in (0, 6) else 0); bx(g, a, b, -.010, .010, bot, top, 'a_camo', .005); [bx(g, *k, -.002, .018, *z, 'a_camo', .004) for k, z in (((a+.03, b-.03), (bot+.035, bot+.065)), ((a+.03, b-.03), (top-.07, top-.04)))] if i > 1 else None
                [(bx(g, x-.05, x+.05, -.025, .024, top-.10, top+.035, 'a_camo', .005), g.cyl((x-.055, .012, top+.038), (x+.055, .012, top+.038), .014, n=8, mat='a_steel'), bolts(g, [(x-.028, .024, top-.075), (x+.028, .024, top-.075), (x, .024, top-.035)], LF, .010, 'a_camo')) for x in (a+.16, b-.16)]; bolts(g, [(x, .010, bot+.02) for x in np.linspace(a+.06, b-.06, 6)], LF, .0085, 'a_camo')
                n = 13; w = [r.uniform(-.016, .022) for _ in range(n)]; e = [r.uniform(-.003, .003)+(.03 if r.random() < .05 else 0) for _ in range(n)]; g.loft([[(a+(b-a)*k/(n-1), y, z) for y, z in ((-.006, bot+.03), (.006, bot+.03), (.007+w[k]*.5, bot-.07), (.006+w[k], bot-.155+e[k]), (-.007+w[k], bot-.155+e[k]), (-.006+w[k]*.5, bot-.07))] for k in range(n)], 'a_rubber'); bx(g, a, b, .008, .016, bot+.004, bot+.036, 'a_dark', .003)
                if i < 2: bricks(g, [(b-.02, .012, bot+.05), (a+.02, .012, bot+.05), (a+.02, .012, top-.09), (b-.02, .012, top-.09)], 3, 1, .07, .014, r=r)
                if i == 4: mark(g, 'badge', ((a+b)/2, .012, bot+.30), (-1, 0, 0), UP, .22)
                if i == 5: mark(g, 'press' if s < 0 else 'warn', ((a+b)/2, .012, bot+.34), (-1, 0, 0), UP, .15)
                if i in (2, 3, 6) and r.random() < .7: handle(g, (a+.36, .010, bot+.30), (a+.50, .010, bot+.30), LF, .008, .04)

# ------------------------------------------------------------------ battle tank
TURRET, TRUNNION = (.20, 0, 1.32), (1.42, 0, 1.90)
TANK_HATCH = (-.42, -.52, 1.11)          # middle of the open cupola's rim, counted from the turret's pivot and turning with it: a commander may stand there
TANK_MUZZLE = (5.10, 0, 0)          # counted from the trunnion
def hull(g, r):
    c = 'a_camo'; side(g, [(-3.36, .60), (-3.26, .46), (2.72, .44), (3.42, .86), (2.513, 1.316), (-3.416, 1.316)], -1.09, 1.09, c, .010); side(g, [(-3.42, 1.09), (2.97, 1.09), (2.52, 1.32), (-3.42, 1.32)], -1.735, 1.735, c, .010)
    G = lambda u, y, h=0.: V((2.52+.90*u, y, 1.32-.46*u))+V((.455, 0, .890))*h; dn = (.890, 0, -.455); nn = (.455, 0, .890)          # places on the sloped front plate: u down it, y across, h above it
    [weld(g, P) for P in ([(3.42, -1.09, .86), (3.42, 1.09, .86)], [(2.52, -1.735, 1.32), (2.52, 1.735, 1.32)], [(2.72, -1.09, .44), (2.72, 1.09, .44)])]; [weld(g, [(2.97, s*1.735, 1.09), (2.52, s*1.735, 1.32), (-3.42, s*1.735, 1.32)]) for s in (-1, 1)]
    for s in (-1, 1): bricks(g, [G(.60, s*1.02 if s < 0 else .36), G(.60, s*.36 if s < 0 else 1.02), G(.06, s*.36 if s < 0 else 1.02), G(.06, s*1.02 if s < 0 else .36)], 2, 2, .07, .014, r=r)
    bricks(g, [G(.93, -.98), G(.93, .98), G(.64, .98), G(.64, -.98)], 6, 1, .07, .014, r=r); [stamp(g, link(), place(V((3.07, -.60+.171*k, .65))+V((.51, 0, -.86))*.052, (0, 1, 0), (.86, 0, .51))) for k in range(8)]; [bx(g, 3.05, 3.11, y-.02, y+.02, .50, .64, 'a_dark') for y in (-.70, .70)]          # spare links on the lower plate
    for s in (-1, 1):          # lamps in their cages, hooks, mirrors
        o = G(.42, s*1.36); bx(g, o.x-.20, o.x+.10, s*1.36-.21, s*1.36+.21, o.z-.02, o.z+.035, c); headlamp(g, (o.x+.10, s*1.27, o.z+.16), .085); headlamp(g, (o.x+.10, s*1.46, o.z+.15), .065, lens='a_amber'); bx(g, o.x-.06, o.x+.02, s*1.36-.18, s*1.36+.18, o.z+.03, o.z+.08, 'a_dark')
        for y in (1.15, 1.365, 1.57): g.tube([(o.x-.18, s*y, o.z+.03), (o.x-.14, s*y, o.z+.27), (o.x+.02, s*y, o.z+.31), (o.x+.20, s*y, o.z+.27), (o.x+.26, s*y, o.z+.10), (o.x+.24, s*y, o.z-.08)], .012, 7, c)
        [g.tube([(o.x+a, s*1.15, o.z+b), (o.x+a, s*1.57, o.z+b)], .010, 7, c) for a, b in ((.20, .27), (-.14, .27))]; hose(g, (o.x-.02, s*1.27, o.z+.12), (o.x-.24, s*1.16, o.z+.17), .009, .03); shackle(g, (3.10, s*.86, .655), (.86, 0, -.51)); shackle(g, (-3.40, s*.66, .74), (-1, 0, 0)); o = G(.84, s*1.40, .012); mark(g, 'lift', o, (0, 1, 0), (-.89, 0, .455), .15)
    for s in (-1, 1): p = [G(.62, 0), G(.40, s*.34)]; d = (p[1]-p[0]); M = place((p[0]+p[1])/2, d, nn); g.M, old = g.M @ M, g.M; bx(g, -d.length/2, d.length/2, 0, .10, -.008, .008, c, .004); g.M = old          # splash board
    with g.at((2.33, 0, 1.32)):          # driver's hatch
        g.lathe([(.36, -.01), (.36, .03), (.34, .045), (.31, .045)], 40, c, False, False); g.lathe([(.32, .02), (.32, .055), (.30, .075), (.12, .095), (.004, .097)], 40, c, True, True); handle(g, (-.10, -.12, .085), (-.10, .12, .085), UP, .010, .05); g.cyl((-.30, .30, .02), (-.30, .30, .12), .055, n=16, mat=c); bx(g, -.33, -.06, .25, .33, .07, .10, c); [periscope(g, (.36*C(a)+.06, .36*S(a), .02), a, .17, .085) for a in (-.62, 0, .62)]; bolts(g, ring_((0, 0, .045), UP, .345, 14, .2), UP, .008)
    # sponsons: bins, straps, tools, ropes
    for s in (-1, 1):
        for i, (x0, x1) in enumerate(((1.28, 2.06), (.40, 1.22), (-.46, .34), (-1.34, -.52))):
            y0, y1 = sorted((s*1.27, s*1.715)); bx(g, x0, x1, y0, y1, 1.31, 1.475, c, .010); bx(g, x0-.012, x1+.012, y0-.010, y1+.010, 1.465, 1.492, c, .008); [(bx(g, x-.022, x+.022, *sorted((s*1.72, s*1.738)), 1.40, 1.485, 'a_steel', .004), bolt(g, (x, s*1.736, 1.43), (0, s, 0), .008)) for x in (x0+.15, x1-.15)]; [bx(g, x-.05, x+.05, *sorted((s*1.25, s*1.275)), 1.45, 1.50, c, .004) for x in (x0+.18, x1-.18)]; handle(g, ((x0+x1)/2-.07, s*1.722, 1.415), ((x0+x1)/2+.07, s*1.722, 1.415), (0, s, 0), .007, .032)
        [bolts(g, [(x, s*1.735, 1.12) for x in np.arange(-3.3, 2.9, .31)], (0, s, 0), .009, c)]
        for x0, x1, d in ((2.36, 3.05, 1), (-3.10, -3.46, -1)):          # mudguards with rubber flaps
            P = [(2.40, 1.175), (2.95, 1.155), (3.24, 1.10), (3.44, .99)] if d > 0 else [(-3.0, 1.175), (-3.28, 1.150), (-3.44, 1.07), (-3.52, .98)]; g.loft([[(x, s*y, z+o) for y, o in ((1.10, 0), (1.10, .012), (1.80, .012), (1.80, -.055), (1.788, -.055), (1.788, 0))] for x, z in P], c); xe, ze = P[-1]; g.loft([[(xe+d*(.012+.10*t*t)+.015*S(y*9)*t, s*y, ze+.03-.40*t)for y in np.linspace(1.12, 1.78, 9)]+[(xe+d*(.026+.10*t*t)+.015*S(y*9)*t, s*y, ze+.03-.40*t) for y in np.linspace(1.78, 1.12, 9)] for t in np.linspace(0, 1, 7)], 'a_rubber'); bx(g, *sorted((xe+d*.022, xe+d*.034)), *sorted((s*1.13, s*1.77)), ze-.03, ze+.02, 'a_dark', .003); bolts(g, [(xe+d*.034, s*y, ze-.005) for y in np.linspace(1.18, 1.72, 6)], (d, 0, 0), .009)
        P = [(2.74, s*.98, 1.225), (2.62, s*1.10, 1.300), (2.42, s*1.34, 1.350), (2.24, s*1.62, 1.345), (2.10, s*1.745, 1.340)]+[(x, s*(1.754+.005*S(x*5)), 1.338) for x in np.linspace(1.9, -1.2, 9)]+[(-1.42, s*1.735, 1.338), (-1.60, s*1.60, 1.338), (-1.95, s*1.53, 1.338)]; g.rope(P, .0155, 6, .14, 'a_steel', 5, 6); eye(g, P[0], (.80, -s*.40, -.42), (.45, 0, .89)); eye(g, P[-1], (-1, s*.1, 0)); [(bx(g, x-.018, x+.018, *sorted((s*1.728, s*1.778)), 1.318, 1.362, 'a_dark', .004)) for x in (2.02, 1.25, .37, -.49, -1.26)]
    with g.at((-3.0, -1.55, 1.322)): pioneer(g)
    net(g, (1.32, -1.51, 1.585), (2.02, -1.50, 1.585), .110, 9); roll(g, (1.33, 1.51, 1.585), (2.01, 1.51, 1.585), .098, seed=4, straps=2)          # out of the turret's way up to a quarter turn
    for i in (0, 1):          # fire extinguishers
        with g.at((-1.86-.0, 1.44+.17*i, 1.40), ry=-math.pi/2): g.lathe([(.004, -.0), (.05, .008), (.066, .035), (.066, .40), (.055, .435), (.024, .46), (.024, .49), (.004, .495)], 20, 'a_red'); bx(g, -.02, .02, -.03, .03, .485, .525, 'a_brass', .004); [g.lathe([(.068, z), (.071, z+.004), (.071, z+.026), (.068, z+.03)], 20, 'a_steel', False, False) for z in (.10, .30)]
    # engine deck
    side(g, [(-3.36, 1.315), (-1.50, 1.315), (-1.60, 1.395), (-3.30, 1.395)], -1.36, 1.36, c, .010)
    for y in (-.74, .0, .74): louvre(g, (-2.05, y, 1.398), (0, 1, 0), (-1, 0, 0), .60, .72, 11, c, .035)
    for y in (-.46, .46):
        with g.at((-2.88, y, 1.395)): g.lathe([(.37, 0), (.37, .035), (.34, .045), (.325, .040), (.325, .0)], 40, c, False, False); g.lathe([(.32, .006), (.004, .006)], 32, 'a_rubber', False, False); [g.lathe([(q, .020), (q+.011, .028), (q, .034)], 32, 'a_dark', False, False) for q in (.08, .14, .20, .26)]; [bx(g, *((-.32, .32, -.008, .008) if k else (-.008, .008, -.32, .32)), .018, .032, 'a_dark', .003) for k in (0, 1)]; g.lathe([(.07, 0), (.07, .040), (.004, .045)], 16, 'a_dark', False, True); bolts(g, ring_((0, 0, .043), UP, .352, 16), UP, .008)
    [g.cyl((-1.72, y, 1.395), (-1.72, y, 1.43), .075, n=18, mat='a_red' if y < 0 else c) for y in (-1.18, 1.18)]; [handle(g, (x, y-.07, 1.396), (x, y+.07, 1.396), UP, .008, .035) for x in (-2.50, -1.66) for y in (-.37, .37)]; bolts(g, [(x, s*1.31, 1.396) for x in np.linspace(-3.22, -1.70, 12) for s in (-1, 1)], UP, .010, c); mark(g, 'step', (-2.50, -1.05, 1.400), (0, 1, 0), (-1, 0, 0), .26); mark(g, 'fuel', (-1.90, 1.18, 1.400), (0, 1, 0), (-1, 0, 0), .17)
    g.tube([(-2.55+.13*C(a)*(1+a*.012), 1.10+.13*S(a)*(1+a*.012), 1.42+.006*a) for a in np.linspace(0, TAU*3.4, 60)], .017, 7, 'a_rubber'); [bx(g, -2.55+.10*C(a)-.02, -2.55+.18*C(a)+.02, 1.10+.10*S(a)-.018, 1.10+.18*S(a)+.018, 1.40, 1.56, 'a_cloth', .003) for a in (.5,)]          # spare hose
    # exhaust on the left, sooty
    bx(g, -2.88, -2.20, 1.70, 1.835, 1.115, 1.31, 'a_dark', .012); louvre(g, (-2.54, 1.836, 1.212), (-1, 0, 0), UP, .56, .115, 4, 'a_dark', .05); g.grid([[(x, 1.738+.004*S(x*9), z) for z in (1.12, 1.16, 1.22, 1.30)] for x in (-3.36, -3.2, -3.0, -2.89)], 'a_dark')
    # rear: drums, log, lamps, telephone, spare links
    for s in (-1, 1):
        y0, y1 = s*.24, s*1.26; a, b = V((-3.74, min(y0, y1), 1.40)), V((-3.74, max(y0, y1), 1.40)); L = b.y-a.y
        with g.at(a, rx=-math.pi/2): g.lathe([(.004, .015), (.265, .015), (.275, 0), (.287, .006), (.287, .022), (.280, .03), (.280, L*.32), (.290, L*.33), (.290, L*.35), (.280, L*.36), (.280, L*.64), (.290, L*.65), (.290, L*.67), (.280, L*.68), (.280, L-.03), (.287, L-.022), (.287, L-.006), (.275, L), (.265, L-.015), (.004, L-.015)], 40, 'a_green', True, True); g.cyl((.0, -.19, L-.015), (0, -.19, L+.012), .045, n=14, mat='a_steel')
        for y in (y0+s*.22, y1-s*.22): bx(g, -3.76, -3.40, y-.022, y+.022, 1.06, 1.14, c); side(g, [(-3.44, 1.02), (-3.40, 1.02), (-3.40, 1.40), (-3.44, 1.40)], y-.022, y+.022, c, .004); g.tube([(-3.42, y, 1.13)]+[(-3.74+.299*C(k), y, 1.40+.299*S(k)) for k in np.linspace(-2.2, 2.6, 26)[::-1]], .012, 6, 'a_dark'); bolt(g, (-3.40, y+.0, 1.345), (-1, 0, 0), .012)
        bx(g, -3.50, -3.41, *sorted((s*1.40, s*1.68)), 1.12, 1.24, 'a_dark'); g.cyl((-3.50, s*1.60, 1.18), (-3.525, s*1.60, 1.18), .040, n=16, mat='a_redlens'); g.cyl((-3.50, s*1.48, 1.18), (-3.52, s*1.48, 1.18), .032, n=16, mat='a_amber')
    g.cyl((-3.60, -1.45, .93), (-3.60, 1.42, .93), .125, .112, n=18, mat='a_wood'); [g.tube([(-3.42, y, .82), (-3.60, y, .79)]+[(-3.60+.135*C(k), y, .93+.135*S(k)) for k in np.linspace(-1.6, -4.7, 10)]+[(-3.42, y, 1.06)], .009, 6, 'a_steel') for y in (-1.05, 0, 1.05)]; bx(g, -3.52, -3.41, -.16, .16, .52, .74, 'a_green'); mark(g, 'press', (-3.521, 0, .69), (0, -1, 0), UP, .22); bx(g, -3.43, -3.40, -1.02, 1.02, .50, .53, c); mark(g, 'plate', (-3.421, .40, 1.22), (0, -1, 0), UP, .16)
def turret(g, r, num):
    c = 'a_camo'; X, Y, Z = TURRET; z0, z1 = 1.545, 2.26; B = [(1.44, -.60), (1.44, .60), (.95, 1.26), (-.55, 1.46), (-1.45, 1.40), (-2.12, 1.08)]; B += [(x, -y) for x, y in B[:1:-1]]; T = [(1.00, -.50), (1.00, .50), (.70, 1.00), (-.55, 1.22), (-1.40, 1.17), (-2.06, .93)]; T += [(x, -y) for x, y in T[:1:-1]]
    with g.at((X, 0, 0)):
        g.lathe([(1.20, 1.322), (1.20, 1.37), (1.12, 1.39), (1.10, 1.56), (.9, 1.56)], 64, 'a_dark', True, False); bolts(g, ring_((0, 0, 1.37), UP, 1.165, 40), UP, .011); slant(g, B, T, z0, z1, c, .014); F = lambda i, u, v: (V((*B[i], z0))*(1-u)+V((*B[(i+1) % len(B)], z0))*u)*(1-v)+(V((*T[i], z1))*(1-u)+V((*T[(i+1) % len(T)], z1))*u)*v; [weld(g, [F(i, 0, .02), F(i, 0, .98)]) for i in range(len(B))]
        for i, nx, u0, u1 in ((1, 2, .03, .97), (2, 3, .02, .52), (len(B)-1, 2, .03, .97), (len(B)-2, 3, .48, .98)): bricks(g, [F(i, u0, .05), F(i, u1, .05), F(i, u1, .94), F(i, u0, .94)], nx, 2, .085, .014, r=r)
        for s in (-1, 1): q = [(1.02, s*.52, z1), (.72, s*.96, z1), (.10, s*1.08, z1), (.34, s*.52, z1)]; q = q[::-1] if s < 0 else q; bricks(g, [V(p) for p in (q[0], q[1], q[2], q[3])], 2, 2, .05, .014, r=r, skip=((0, 1),) if s < 0 else ())
        # commander's cupola (right), open hatch, machine gun on its ring; loader's hatch (left)
        with g.at((-.42, -.52, z1)):
            g.lathe([(.47, -.01), (.47, .05), (.43, .07), (.415, .15), (.38, .17), (.335, .17), (.335, -.01)], 44, c, False, False); g.lathe([(.333, .02), (.004, .02)], 28, 'a_rubber', False, False); [periscope(g, (.40*C(a), .40*S(a), .085), a, .13, .075) for a in np.arange(8)*TAU/8+TAU/16]; bolts(g, ring_((0, 0, .05), UP, .452, 20), UP, .008); g.lathe([(.505, .045), (.525, .055), (.525, .075), (.505, .085), (.49, .065)], 44, 'a_steel', False, False)
            with g.at((-.40, 0, .185), ry=-1.75) as _, g.at((.36, 0, 0)): g.lathe([(.345, 0), (.345, .035), (.32, .055), (.15, .075), (.004, .077)], 36, c, True, True); g.lathe([(.29, -.004), (.28, -.035), (.004, -.045)], 30, 'a_cloth', False, True); [(g.cyl((-.37, y-.04, .02), (-.37, y+.04, .02), .024, n=12, mat=c), bx(g, -.37, -.18, y-.025, y+.025, .03, .062, c, .006)) for y in (-.12, .12)]; g.tube([(.10, -.09, -.045), (.10, -.09, -.085), (.10, .09, -.085), (.10, .09, -.045)], .009, 7, 'a_steel')
            with g.at((.505, .0, .07), rz=.10, ry=-.05): bx(g, -.07, .06, -.10, .10, -.03, .03, 'a_dark'); g.lathe([(.055, .02), (.050, .05), (.034, .07), (.034, .17)], 16, 'a_dark'); side(g, [(-.06, .02), (.0, .02), (.0, .15), (-.02, .15)], -.012, .012, 'a_dark', .003); g.M = g.M @ Matrix.Translation((0, 0, .17)); hmg(g)
        with g.at((-.42, .55, z1)): g.lathe([(.36, -.01), (.36, .035), (.335, .05), (.33, .02)], 40, c, False, False); g.lathe([(.32, .02), (.32, .05), (.30, .068), (.10, .085), (.004, .087)], 40, c, True, True); handle(g, (.12, -.09, .08), (.12, .09, .08), UP, .009, .045); [(bx(g, -.42, -.16, y-.03, y+.03, .05, .085, c), g.cyl((-.40, y-.045, .05), (-.40, y+.045, .05), .026, n=10, mat='a_steel')) for y in (-.13, .13)]; periscope(g, (.30, .30, .01), .7, .15, .08)
        # sights
        with g.at((.62, -.47, z1)):
            bx(g, -.30, .16, -.20, .20, -.01, .30, c, .016); bx(g, .150, .172, -.20, -.165, .02, .29, c, .005); bx(g, .150, .172, .165, .20, .02, .29, c, .005); bx(g, .150, .215, -.21, .21, .28, .305, c, .006); g.add([(.164, -.165, .045), (.164, .165, .045), (.168, .165, .275), (.168, -.165, .275)], [(0, 1, 2, 3)], 'a_glass'); bx(g, .163, .172, -.010, .010, .04, .28, 'a_dark', .003); [bolts(g, [(.172, s*.183, z) for z in (.06, .15, .24)], FW, .007) for s in (-1, 1)]; [door(g, (.235, s*.29, .16), (s*.55, s*.84, 0) if s > 0 else (.55*1, -.84, 0), UP, .19, .26, c, -s, 2, 0, .016) for s in (-1, 1)]; bolts(g, [(x, y, .302) for x in (-.26, .10) for y in (-.16, .16)], UP, .010); mark(g, 'warn', (-.08, .2015, .15), (-1, 0, 0), UP, .13)
        with g.at((.08, -.10, z1)): g.lathe([(.17, 0), (.17, .05), (.13, .07), (.13, .13), (.155, .14), (.155, .36), (.13, .39), (.004, .395)], 32, c, True, True); [g.add([tuple(V((.158*C(k), .158*S(k), z))) for k, z in ((-.5, .17), (.5, .17), (.5, .33), (-.5, .33))], [(0, 1, 2, 3)], 'a_glass')]; bx(g, .12, .20, -.10, .10, .335, .352, c, .004); bolts(g, ring_((0, 0, .05), UP, .15, 10), UP, .008)
        # smoke launchers, grab rails, lifting eyes, links, aerials, mast
        for s in (-1, 1):
            with g.at((-.22, s*1.40, 1.93), rz=s*.13):
                bx(g, -.30, .34, -.03, .03, -.11, .06, 'a_dark')
                for k in range(4):
                    d = V((C(.35+.22*k), s*S(.35+.22*k), .62)).normalized(); p = V((-.22+.155*k, s*.055, -.015)); g.cyl(p, p+d*.25, .046, n=18, mat=c); g.cyl(p+d*.235, p+d*.262, .050, n=18, mat='a_dark'); g.cyl(p+d*.262, p+d*.272, .036, .022, n=14, mat='a_rubber'); g.cyl(p-d*.03, p+d*.015, .054, n=18, mat='a_dark'); hose(g, p-d*.03, p+V((-.06, -s*.06, -.07)), .006, .02, ends=False)
            for x in (.45, -1.25): o = V((x, s*(1.02 if x > 0 else 1.13), z1)); g.tube([o+V((-.055, 0, -.01)), o+V((-.05, 0, .05)), o+V((0, 0, .075)), o+V((.05, 0, .05)), o+V((.055, 0, -.01))], .016, 7, c)
            whip(g, (-1.78, s*.80, z1), 2.3, lean=(-.22, s*.05)); handle(g, F(3 if s > 0 else 7, .15, .90), F(3 if s > 0 else 7, .85, .90), (0, s, .3), .011, .06); [g.tube([F(i, u, .10)+V((.030*C(a), s*(.006+.012*(1+S(a))), .030*S(a)-.012)) for a in np.linspace(0, TAU, 13)], .006, 5, 'a_steel', False) for i in ((2, 3, 4) if s > 0 else (6, 7, 8)) for u in (.12, .37, .63, .88)]
        g.cyl((-1.95, 0, z1-.01), (-1.95, 0, z1+.03), .05, n=14, mat='a_dark'); g.cyl((-1.95, 0, z1), (-1.95, 0, z1+.72), .013, .010, n=8, mat='a_dark')
        with g.at((-1.95, 0, z1+.72)): g.lathe([(.014, 0), (.035, .012), (.035, .05), (.028, .058), (.028, .075), (.035, .083), (.035, .10), (.004, .115)], 14, 'a_dark')
        with g.at((-1.05, .02, z1)): g.lathe([(.21, 0), (.21, .035), (.17, .06), (.17, .09), (.22, .10), (.20, .135), (.004, .15)], 28, c)          # fan
        [bolts(g, row_, UP, .010) for row_ in ([(x, y, z1) for x in (-1.32, -.78) for y in (-.26, .30)],)]
        for y0, y1 in ((-.92, -.34), (-.30, .28), (.32, .90)): bx(g, -1.90, -1.36, y0, y1, z1-.004, z1+.012, c, .006); bolts(g, [(x, y, z1+.012) for x in np.linspace(-1.86, -1.40, 5) for y in (y0+.04, y1-.04)]+[(x, (y0+y1)/2, z1+.012) for x in (-1.86, -1.40)], UP, .009, c)          # blow-out panels
        hose(g, (-1.95, .03, z1+.02), (-1.24, .0, z1+.05), .009, -.0); hose(g, (-1.78, .76, z1+.03), (-1.34, .30, z1+.02), .008, 0., ends=False); [bx(g, x-.03, x+.03, y-.05, y+.05, z1-.002, z1+.05, c, .006) for x, y in ((.30, .30), (-.02, .42), (.44, .06))]; g.tube([(.44, .06, z1+.03), (.36, .20, z1+.025), (.30, .30, z1+.03), (.12, .38, z1+.02), (-.02, .42, z1+.03), (-.12, .48, z1+.02)], .010, 6, 'a_dark'); handle(g, (-.55, 1.0, z1), (-.85, 1.0, z1), UP, .010, .05); handle(g, (-.55, -1.05, z1), (-.85, -1.05, z1), UP, .010, .05); mark(g, 'step', (.26, -.02+.0, z1+.0), (0, -1, 0), (1, 0, 0), .16)
        # basket and what the crew carries
        R0 = [(-1.42, 1.44), (-2.10, 1.17), (-2.72, 1.10), (-2.72, -1.10), (-2.10, -1.17), (-1.42, -1.44)]; lay = lambda z, o=0.: [(x-o*(x < -2.2), y+(o if y > 0 else -o), z) for x, y in R0]
        [g.tube(lay(z, o), .015, 7, 'a_dark') for z, o in ((1.60, 0), (1.80, .012), (2.02, .02))]; D = [V(p) for p in lay(0)]
        for a, b in zip(D, D[1:]): n = max(2, round((b-a).length/.30)); [g.cyl(a.lerp(b, k/n)+V((0, 0, 1.59)), a.lerp(b, k/n)+V((-.02*(a.x < -2.2), 0, 2.03)), .010, n=6, mat='a_dark') for k in range(n+1)]
        [g.cyl((-2.12, y, 1.60), (-2.72, y, 1.60), .007, n=5, mat='a_dark', cap=False) for y in np.arange(-1.05, 1.06, .075)]; [g.cyl((x, -1.1, 1.605), (x, 1.1, 1.605), .009, n=5, mat='a_dark', cap=False) for x in (-2.25, -2.42, -2.58)]
        net(g, (-2.24, -.98, 2.0), (-2.24, .20, 2.02), .115, 7); roll(g, (-2.40, -1.02, 1.79), (-2.40, .35, 1.79), .155, seed=2); roll(g, (-2.60, -.95, 2.04), (-2.60, .10, 2.02), .095, 'a_bag', 5, 2); bag(g, (-2.42, .66, 1.61), .46, .34, .30, 1.35, seed=3); bag(g, (-2.44, .96, 1.62), .34, .24, .26, 1.5, 'a_green', 4); ammobox(g, (-2.58, .30, 1.99), .2); ammobox(g, (-2.40, .62, 1.915), 1.45); [A.jerrycan(g, (-1.92+.0, s*1.30, 1.60), s*.43+math.pi/2*0, m) for s, m in ((-1, 'a_green'), (1, 'a_sand'))]
        a, b = V((-2.86, -1.18, 1.84)), V((-2.86, .98, 1.84))          # deep-wading pipe on the back of the basket
        with g.at(a, rx=-math.pi/2): L = 2.16; g.lathe([(.12, 0), (.155, 0), (.155, .03), (.135, .04), (.135, L*.48), (.150, L*.485), (.150, L*.515), (.135, L*.52), (.135, L-.04), (.155, L-.03), (.155, L), (.12, L)], 32, 'a_green', False, False); g.lathe([(.12, 0), (.12, .4)], 28, 'a_rubber', False, False); g.lathe([(.12, L), (.12, L-.4)], 28, 'a_rubber', False, False); bolts(g, ring_((0, 0, .03), UP, .146, 10), UP, .007)
        [(g.tube([(-2.72, y, 1.98)]+[(-2.86+.147*C(k), y, 1.84+.147*S(k)) for k in np.linspace(1.0, 5.2, 16)]+[(-2.72, y, 1.70)], .009, 6, 'a_steel')) for y in (-.80, .10, .70)]
        for i in (3, 7): rt = F(i, 1, .5)-F(i, 0, .5); mark(g, num, F(i, .5, .50)+rt.cross(F(i, .5, 1)-F(i, .5, 0)).normalized()*.004, rt, F(i, .5, 1)-F(i, .5, 0), .66)          # number on both sides
def gun(g, r):
    """gun with mantlet and everything that rises with it"""
    x, _, z = TRUNNION; c = 'a_camo'
    with g.at((x, 0, z)):
        slant(g, [(-.10, -.42), (.30, -.36), (.30, .36), (-.10, .42)], [(-.10, -.42), (.18, -.34), (.18, .34), (-.10, .42)], -.27, .27, c, .02); bricks(g, [(.335, -.34, -.22), (.335, -.14, -.22), (.235, -.14, .22), (.235, -.34, .22)], 1, 1, .05, .01, r=r); bricks(g, [(.335, .14, -.22), (.335, .34, -.22), (.235, .34, .22), (.235, .14, .22)], 1, 1, .05, .01, r=r)
        [g.loft([[(xx, q*(.44+.018*(k % 2))*sx, q2*(.29+.018*(k % 2))) for q, q2, sx in ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))] for k, xx in enumerate(np.linspace(-.24, -.06, 9))], 'a_cloth', False, False)]          # canvas bellows behind the mantlet
        g.cyl((.24, -.255, .06), (.375, -.255, .06), .036, n=16, mat='a_dark'); g.cyl((.376, -.255, .06), (.378, -.255, .06), .017, n=12, mat='a_rubber'); g.cyl((.24, .265, .10), (.37, .265, .10), .055, n=20, mat='a_dark'); g.cyl((.371, .265, .10), (.374, .265, .10), .042, n=18, mat='a_glass')
        L = 5.10; e0, e1 = 2.55, 3.35; seams = [1.0, 1.62, 2.24, 3.95, 4.50]
        rad = lambda q: .114-.014*(q-.4)/4.7
        prof = [(.150, .20), (.150, .34), (.126, .37), (rad(.42), .42)]
        for q in seams[:3]: prof += [(rad(q), q-.004), (rad(q)-.006, q-.002), (rad(q)-.006, q+.002), (rad(q), q+.004)]
        prof += [(rad(e0), e0-.06), (.130, e0-.05), (.150, e0), (.155, e0+.06), (.155, e1-.06), (.150, e1), (.128, e1+.05), (rad(e1), e1+.06)]
        for q in seams[3:]: prof += [(rad(q), q-.004), (rad(q)-.006, q-.002), (rad(q)-.006, q+.002), (rad(q), q+.004)]
        prof += [(rad(4.80), 4.80), (.088, 4.83), (.086, L-.16), (.098, L-.15), (.098, L), (.070, L+.004), (.061, L+.002), (.061, L-.35)]
        with g.at(ry=math.pi/2): g.lathe(prof, 40, c, False, False); g.lathe([(.060, L-.34), (.004, L-.34)], 20, 'a_rubber', False, False)
        for q in (.62, 1.0, 1.32, 1.62, 1.95, 2.24, 2.44, 3.50, 3.95, 4.22, 4.50, 4.76):          # straps of the heat sleeve
            k = rad(q)
            with g.at((q, 0, 0), ry=math.pi/2): g.lathe([(k+.001, -.018), (k+.006, -.016), (k+.006, .016), (k+.001, .018)], 40, 'a_steel' if q in (1.0, 1.62, 2.24) else 'a_dark', False, False)
            bx(g, q-.016, q+.016, -.028, .028, -k-.024, -k-.002, 'a_dark', .004); g.cyl((q, -.036, -k-.013), (q, .036, -k-.013), .006, n=6, mat='a_steel')
        [bolt(g, (e0+.03, .150*C(a), .150*S(a)), (0, C(a), S(a)), .009) for a in np.arange(8)*TAU/8]; [bolt(g, (e1-.03, .150*C(a), .150*S(a)), (0, C(a), S(a)), .009) for a in np.arange(8)*TAU/8]
        bx(g, L-.145, L-.02, -.030, .030, .090, .165, 'a_dark', .008); g.cyl((L-.146, 0, .135), (L-.150, 0, .135), .017, n=12, mat='a_glass'); g.tube([(L-.14, .0, .165), (L-.14, 0, .18), (L-.03, 0, .18), (L-.03, 0, .165)], .005, 5, 'a_dark')          # muzzle reference
        [mark(g, 'warn', (.30-.04, 0, .275), (0, -1, 0), (1, 0, 0), .11)]; hose(g, (.02, .30, .27), (-.18, .52, .30), .012, -.03); lift = [(.10, y, .27) for y in (-.18, .18)]; [g.tube([V(p)+V((-.04, 0, -.01)), V(p)+V((-.035, 0, .035)), V(p)+V((.035, 0, .035)), V(p)+V((.04, 0, -.01))], .011, 6, c) for p in lift]
def pioneer(g, only=(0, 1, 2)):
    """shovel, pickaxe, sledge hammer and crowbar in clamps, lying along x on z = 0, 1.2 x .4 m"""
    def bar(y, x0, x1, r, mat='a_wood'): g.tube([(x0, y, .034), (x0+(x1-x0)*.5, y, .036), (x1, y, .034)], r, 9, mat)
    if 0 in only: y = -.12; bar(y, .11, .74, .0165); g.cyl((.70, y, .034), (.84, y, .034), .021, .024, n=10, mat='a_dark'); g.tube([(.13, y, .034), (.09, y+.02, .034), (.05, y+.052, .034), (.0, y+.055, .034)], .010, 7, 'a_dark'); g.tube([(.13, y, .034), (.09, y-.02, .034), (.05, y-.052, .034), (.0, y-.055, .034)], .010, 7, 'a_dark'); g.cyl((.0, y-.064, .034), (.0, y+.064, .034), .0165, n=10, mat='a_wood')
    W = [(.80, .034), (.83, .085), (.86, .105), (.98, .108), (1.05, .098), (1.10, .062), (1.125, .012)]; K = np.linspace(-1, 1, 9); g.loft([[(x, y+w*k, .044-.024*(1-k*k)*(1 if x < 1.1 else .6)+.008) for k in K]+[(x, y+w*k, .044-.024*(1-k*k)*(1 if x < 1.1 else .6)+.0045) for k in K[::-1]] for x, w in W], 'a_steel')
    if 1 in only: y = .02; bar(y, .02, .92, .0185); g.loft([[(.93-.075*t*t+a, y+.27*t, .034+b) for a, b in ((-h, -k), (h, -k), (h, k), (-h, k))] for t in np.linspace(-1, 1, 15) for h, k in ((.021*(1-.75*max(t, 0)), .021*(1-.75*max(t, 0)) if t > 0 else .021+.016*t),)], 'a_dark'); bx(g, .895, .965, y-.03, y+.03, .008, .062, 'a_dark', .008)
    if 2 in only: y = .125; bar(y, .06, .80, .0165); bx(g, .78, .85, y-.075, y+.075, .002, .070, 'a_dark', .010); y = .205; g.tube([(.0, y, .02), (.05, y, .020), (.9, y, .020), (.97, y, .026), (1.01, y, .055)], .0115, 7, 'a_steel')
    for x in (.24, .60): bx(g, x-.018, x+.018, -.17, .235 if 1 in only else -.07, -.004, .014, 'a_dark', .004); [(g.tube([(x, y-q-.006, .010), (x, y-q-.003, .034), (x, y-q*.6, .034+q), (x, y, .037+q), (x, y+q*.6, .034+q), (x, y+q+.003, .034), (x, y+q+.006, .010)], .0055, 5, 'a_steel'), g.cyl((x, y+q+.006, .012), (x, y+q+.006, .03), .008, n=6, mat='a_brass')) for y, q in ((-.12, .018), (.02, .020), (.125, .018))[:len(only)]]
def own():
    """the one paint that army_kit lacks: tyres of road wheels, which the tracks keep dark"""
    if 't_tyre' not in bpy.data.materials: A.coatpaint('t_tyre', ((.024, .024, .023),), rough=.74, chips=0., dust=.10, mud=.16)
    if 't_clear' not in bpy.data.materials:          # window glass one can look through, dusty
        m = bpy.data.materials.new('t_clear'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = lambda k, **v: (lambda n: ([setattr(n.inputs[a.replace('_', ' ')], 'default_value', b) for a, b in v.items()], n)[1])(t.nodes.new('ShaderNode'+k)); L = lambda a, b, i=0: t.links.new(a.outputs[i], b); a, b, c, d, f, o = N('BsdfTransparent', Color=(.86, .91, .88, 1)), N('BsdfGlossy', Roughness=.03), N('BsdfDiffuse', Color=(.34, .29, .21, 1)), N('MixShader'), N('MixShader', Fac=.10), t.nodes.new('ShaderNodeOutputMaterial'); L(N('Fresnel', IOR=1.5), d.inputs[0]); L(a, d.inputs[1]); L(b, d.inputs[2]); L(d, f.inputs[1]); L(c, f.inputs[2]); L(f, o.inputs[0])
def rigged(g, name, *a, **k):
    """g.rig(), then every moving part gets copies of its paints that know where the part sits. Without that, mud, dust and camouflage follow the part's own axes and land on the wrong side"""
    d = g.rig(name, *a, **k)
    for o in d.values():
        M, q = Matrix(), o
        while q is not d[None]: M = Matrix.Translation(q.location) @ q.delta_rotation_euler.to_matrix().to_4x4() @ M; q = q.parent
        if o is d[None]: continue
        for i, m in enumerate(o.data.materials):
            if not any(c.type == 'TEX_COORD' and c.outputs['Object'].links for c in m.node_tree.nodes): continue
            e = M.to_euler(); n = '%s|%s' % (m.name, ','.join('%.2f' % v for v in (*M.translation, *e))); w = bpy.data.materials.get(n)
            if not w:
                w = m.copy(); w.name = n; t = w.node_tree
                for c in [c for c in t.nodes if c.type == 'TEX_COORD' and c.outputs['Object'].links]:
                    p = t.nodes.new('ShaderNodeMapping'); p.inputs['Location'].default_value = M.translation; p.inputs['Rotation'].default_value = e; to = [l.to_socket for l in c.outputs['Object'].links]; t.links.new(c.outputs['Object'], p.inputs['Vector']); [t.links.new(p.outputs[0], x) for x in to]
            o.data.materials[i] = w
    return d
def tank(g, num='n214', seed=1):
    """battle tank, hull 6.9 m; parts 'turret' (turns) and in it 'gun' (rises), see the top of the file"""
    own(); r = random.Random(seed); hull(g, r)
    for s in (-1, 1): gear(g, s, seed); skirts(g, s, r)
    with g.part('turret', TURRET, UP):
        turret(g, r, num)
        with g.part('gun', TRUNNION, LF): gun(g, r)

# ------------------------------------------------------------------ twin anti-aircraft gun
FLAK_PIVOT, FLAK_TRUNNION = (0, 0, .60), (.10, 0, .78)          # the second one counted from the first
FLAK_SEATS = [(-.52, .80, .42, 0.), (-.52, -.80, .42, 0.)]          # top of the cushion x, y, z, heading; counted from the pivot, turns with 'turn'
FLAK_MUZZLES = [(3.50, .27, 0.), (3.50, -.27, 0.)]          # counted from the trunnion, bore along +x, rises with 'gun'
def flak_seats(M, turn=0.):
    """places of the two gunners (matrices) for a gun standing at M"""
    return [M @ Matrix.Translation(FLAK_PIVOT) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation(p[:3]) @ Matrix.Rotation(p[3], 4, 'Z') for p in FLAK_SEATS]
def flak_muzzles(M, turn=0., rise=0.):
    """[(muzzle, direction of fire)] for a gun standing at M, angles in radians"""
    Q = M @ Matrix.Translation(FLAK_PIVOT) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation(FLAK_TRUNNION) @ Matrix.Rotation(-rise, 4, 'Y'); return [(Q @ V(p), (Q.to_3x3() @ V((1, 0, 0))).normalized()) for p in FLAK_MUZZLES]
def chequer(g, inside, x0, x1, y0, y1, z, mat, step=.058):
    """raised lozenges of a tread plate"""
    for i in range(int((x1-x0)/step)):
        for j in range(int((y1-y0)/step)):
            x, y = x0+(i+.5)*step, y0+(j+.5)*step
            if not inside(x, y): continue
            a = math.pi/4*(1 if (i+j) % 2 else -1); u, v = V((C(a), S(a), 0))*step*.42, V((-S(a), C(a), 0))*step*.13; p = V((x, y, z)); g.add([tuple(p-u), tuple(p-v), tuple(p+u), tuple(p+v), tuple(p+V((0, 0, .003)))], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mat)
def handwheel(g, p, d, r=.13, mat='a_dark'):
    d, a, b = frame_of(d); p = V(p); g.tube([p+(a*C(k)+b*S(k))*r for k in np.linspace(0, TAU, 25)], .010, 7, mat, False); [g.cyl(p, p+(a*C(k)+b*S(k))*r, .007, n=6, mat=mat) for k in np.arange(3)*TAU/3+.3]; g.cyl(p-d*.03, p+d*.02, .026, n=12, mat=mat); q = p+(a*C(1.2)+b*S(1.2))*r; g.cyl(q, q+d*.09, .014, n=10, mat='a_wood')
def coilspring(g, x0, x1, R_, r=.010, pitch=.034, mat='a_steel'):
    n = int((x1-x0)/pitch*12); g.tube([(x0+(x1-x0)*i/n, R_*C(i*TAU/12), R_*S(i*TAU/12)) for i in range(n+1)], r, 6, mat)
def generator(g, r):
    """field generator on skids, 1.1 x .66 m, sockets on the +x side"""
    c = 'a_green'; [bx(g, -.60, .60, y-.04, y+.04, .0, .07, 'a_dark') for y in (-.27, .27)]; bx(g, -.55, .55, -.33, .33, .07, .11, c); bx(g, -.52, .52, -.30, .30, .11, .66, c, .02)
    for s in (-1, 1): louvre(g, (-.20, s*.301, .40), (-s, 0, 0), UP, .48, .36, 9, c, .025); door(g, (.27, s*.30, .39), (-s, 0, 0), UP, .34, .42, c); handle(g, (-.44, s*.31, .60), (-.24, s*.31, .60), (0, s, 0), .009, .04) if s > 0 else mark(g, 'warn', (.27, -.325, .47), (1, 0, 0), UP, .11)
    for x in (-.56, .56): g.tube([(x, -.32, .08), (x, -.32, .74), (x, -.28, .78), (x, .28, .78), (x, .32, .74), (x, .32, .08)], .018, 8, 'a_dark')
    [g.tube([(-.56, y, .78), (.56, y, .78)], .016, 8, 'a_dark') for y in (-.26, .26)]; g.cyl((-.25, -.16, .72), (.15, -.16, .72), .062, n=18, mat='a_dark'); g.tube([(.15, -.16, .72), (.24, -.16, .73), (.28, -.16, .80), (.28, -.16, .92)], .020, 9, 'a_dark'); bx(g, .24, .32, -.20, -.12, .925, .932, 'a_dark', .003); g.cyl((-.10, .12, .66), (-.10, .12, .70), .05, n=16, mat='a_red')
    mark(g, 'gauge', (.523, .0, .50), LF, UP, .22); bx(g, .515, .55, -.22, .22, .17, .33, 'a_dark'); [(g.cyl((.55, y, .25), (.585, y, .25), .034, n=14, mat='a_steel'), g.cyl((.585, y, .25), (.60, y, .25), .024, n=12, mat='a_rubber')) for y in (-.14, 0, .14)]
def flak(g, seed=1, gen=(-2.7, 1.9)):
    """twin 35 mm gun on a cross platform (arms 1.95 m along x, 1.55 m along y; barrels sweep 3.6 m), parts 'turn' and in it 'gun'. gen: place of its generator or None"""
    own(); r = random.Random(seed); c, k = 'a_camo2', 'a_dark'; X, Y, Z = FLAK_PIVOT
    g.lathe([(.44, .28), (.50, .32), (.50, .46), (.46, .50), (.46, .535), (.53, .54), (.53, .575), (.44, .585), (.10, .585)], 52, c, True, True); bolts(g, ring_((0, 0, .575), UP, .497, 26), UP, .011); [door(g, (.505*C(a), .505*S(a), .40), (-S(a), C(a), 0), UP, .17, .12, c, 1, 2) for a in (.8, 2.35, 3.95, 5.5)]
    for i, L in enumerate((1.95, 1.55, 1.95, 1.55)):
        J = 1.38 if i % 2 == 0 else 1.40
        with g.at(rz=i*math.pi/2):
            side(g, [(.40, .29), (L-.05, .36), (L, .38), (L, .49), (L-.03, .51), (.40, .53)], -.115, .115, c); bx(g, .46, L-.02, -.150, .150, .505, .522, c, .004); [weld(g, [(.46, y, .503), (L-.03, y, .503)], .006, c) for y in (-.117, .117)]
            for x in np.arange(.66, L-.42, .24): [g.cyl((x, s*.114, .415), (x, s*.118, .415), .056, n=20, mat='a_rubber') for s in (-1, 1)]; [g.tube([(x+.058*C(a), s*.117, .415+.058*S(a)) for a in np.linspace(0, TAU, 21)], .006, 5, c, False) for s in (-1, 1)]
            g.cyl((J, 0, .29), (J, 0, .66), .082, n=28, mat=c); [g.cyl((J, 0, z), (J, 0, z+.02), .092, n=28, mat=c) for z in (.29, .62)]; bolts(g, ring_((J, 0, .66), UP, .062, 6), UP, .008)
            with g.at((J, 0, 0)):
                g.lathe([(.036+.007*(q % 2), .10+.0085*q) for q in range(96)], 14, 'a_steel', True, True); g.lathe([(.004, .0), (.205, .0), (.215, .012), (.205, .026), (.10, .045), (.065, .075), (.060, .115), (.004, .115)], 32, c, False, True); bolts(g, ring_((0, 0, .030), UP, .165, 8), UP, .010); g.cyl((0, 0, .91), (0, 0, .945), .036, n=6, mat='a_steel'); a = r.uniform(-1.1, 1.1); d = V((C(a), S(a), 0)); g.cyl(d*-.03+V((0, 0, .955)), d*.20+V((0, 0, .955)), .011, n=8, mat='a_steel'); g.cyl(d*.19+V((0, 0, .945)), d*.19+V((0, 0, 1.05)), .015, n=10, mat='a_wood')
                [(g.cyl((.24*C(b), .24*S(b), -.02), (.225*C(b), .225*S(b), .17), .013, n=8, mat='a_steel'), g.cyl((.225*C(b), .225*S(b), .165), (.225*C(b), .225*S(b), .180), .028, n=10, mat='a_steel')) for b in (.9, 2.6, 4.4)]
            if i % 2 == 0:          # wheels, lifted off the ground
                g.cyl((1.76, -.55, .53), (1.76, .55, .53), .042, n=16, mat=k); [(bx(g, 1.68, 1.84, y-.02, y+.02, .47, .60, c), bolts(g, [(1.71, y, .60), (1.81, y, .60)], UP, .010)) for y in (-.135, .135)]
                with g.at((0, 0, .19)): [A.wheel(g, 1.76, s*.62, .34, .19, r.uniform(0, 6), 'a_green') for s in (-1, 1)]
                [g.loft([[(1.76+.40*C(a), s*y, .53+.40*S(a)+o) for y, o in ((.51, 0), (.51, .010), (.74, .010), (.74, -.03), (.732, -.03), (.732, 0))] for a in np.linspace(.35, math.pi-.35, 13)], c) for s in (-1, 1)]; [g.cyl((1.76, s*.14, .56), (1.76, s*.60, .93), .016, n=8, mat=k) for s in (-1, 1)]
            if i % 2: mark(g, 'lift', (L-.28, 0, .524), (0, -1, 0), FW, .14)
    [g.tube([(1.93, s*.10, .43), (2.45, s*.05, .40), (2.86, s*.012, .38)], .026, 9, c) for s in (-1, 1)]; g.tube([(2.95+.075*C(a), .075*S(a), .38) for a in np.linspace(0, TAU, 25)], .020, 9, 'a_steel', False); g.cyl((2.45, 0, .02), (2.45, 0, .62), .024, n=12, mat=k); g.cyl((2.45, 0, 0), (2.45, 0, .02), .07, n=16, mat=k); mark(g, 'plate', (-1.953, 0, .44), (0, -1, 0), UP, .15); [bx(g, -1.97, -1.95, *sorted((s*.075, s*.115)), .41, .45, 'a_redlens') for s in (-1, 1)]
    for a in (.35, 2.79): ammobox(g, (1.12*C(a)+.1, -1.12*S(a)-.35, 0), a, .46, .24, .26); 
    P0 = V((-.44, .30, .40)); bx(g, -.50, -.34, .22, .40, .32, .48, c)
    if gen:
        gx, gy = gen; a = math.atan2(-gy, -gx)
        with g.at((gx, gy, 0), rz=a): generator(g, r)
        for j, q in enumerate((-.14, 0., .14)):
            p = V((gx, gy, .25))+V((C(a)*.60-S(a)*q, S(a)*.60+C(a)*q, 0)); d = V((C(a), S(a), 0)); e = V((-.52, .27+.05*j, .40)); m = p.lerp(e, .5)+V((r.uniform(-.25, .25), r.uniform(-.25, .25), 0)); f = lambda z, v: V((v.x, v.y, z)); W = [p, p+d*.08, f(.10, p+d*.20), f(.02, p+d*.34), f(.018, p.lerp(m, .55)+V((.10*(j-1), .08, 0))), f(.018, m), f(.018, m.lerp(e, .6)+V((-.12, .06*j, 0))), f(.03, e+V((-.30, .12, 0))), f(.20, e+V((-.16, .05, 0))), e+V((-.05, .01, 0)), e+V((.04, 0, 0))]
            U = []; [U.extend(((W[i]*2+(W[i+1]-W[i-1])*t+(W[i-1]*2-W[i]*5+W[i+1]*4-W[min(i+2, 10)])*t*t+(W[i]*3-W[i-1]-W[i+1]*3+W[min(i+2, 10)])*t**3)*.5) for t in np.arange(0, 1, .14)) for i in range(1, 10)]; g.tube([W[0]]+U+[W[-1]], .015 if j != 1 else .021, 7, 'a_rubber', False)
    with g.part('turn', FLAK_PIVOT, UP):
        with g.at(FLAK_PIVOT):
            P = [(.62, -1.06), (.62, 1.06), (.56, 1.10), (-.92, 1.10), (-1.06, .62), (-1.06, -.62), (-.92, -1.10), (.56, -1.10)]; g.lathe([(.50, -.012), (.50, .03), (.44, .06), (.10, .06)], 48, k, True, False); slant(g, P, P, .055, .082, c, .006); [bx(g, -1.0, .55, y-.02, y+.02, .01, .056, k) for y in (-.62, .62)]; [bx(g, x-.02, x+.02, -1.02, 1.02, .012, .056, k) for x in (-.80, .0)]; chequer(g, lambda x, y: abs(y) > .56 and x < .52 and abs(y) < 1.06 and x > -.88 or abs(y) <= .50 and -1.02 < x < -.60, -1.04, .56, -1.07, 1.07, .082, c); g.tube([(x, y, .092) for x, y in P[2:4]], .012, 6, c); g.tube([(x, y, .092) for x, y in P[6:]], .012, 6, c)
            for s in (-1, 1):
                T = [(-.52, .08), (.48, .08), (.36, .50), (.25, .85), (.17, .905), (.03, .905), (-.05, .85), (-.34, .46)]; side(g, T, *sorted((s*.430, s*.470)), c, .008); g.tube([(x, s*.450, z) for x, z in T[1:]+T[:1]], .017, 7, c); [(g.cyl((x, s*.425, z), (x, s*.475, z), q, n=24, mat='a_rubber'), g.tube([(x+q*C(a), s*.471, z+q*S(a)) for a in np.linspace(0, TAU, 25)], .008, 5, c, False)) for x, z, q in ((-.12, .26, .085), (.17, .26, .085), (.06, .50, .070))]; bx(g, -.54, .50, *sorted((s*.40, s*.54)), .080, .100, c); bolts(g, [(x, s*.515, .100) for x in np.linspace(-.48, .44, 7)], UP, .011)
                g.cyl((.10, s*.40, .78), (.10, s*.505, .78), .115, n=32, mat=k); g.cyl((.10, s*.505, .78), (.10, s*.520, .78), .090, n=32, mat='a_steel'); bolts(g, ring_((.10, s*.505, .78), (0, s, 0), .100, 8), (0, s, 0), .009)
                # gunner's place
                sx, sy, sz, _ = FLAK_SEATS[0 if s > 0 else 1]; g.cyl((sx-.02, sy, .08), (sx-.02, sy, sz-.10), .038, n=16, mat=k); g.cyl((sx-.02, sy, .08), (sx-.02, sy, .10), .085, n=20, mat=k); bolts(g, ring_((sx-.02, sy, .10), UP, .065, 6), UP, .008); coilspring_ = [(sx-.02+.055*C(a), sy+.055*S(a), sz-.20+.10*a/(TAU*5)) for a in np.arange(0, TAU*5, .5)]; g.tube(coilspring_, .008, 6, 'a_steel'); bx(g, sx-.20, sx+.20, sy-.20, sy+.20, sz-.10, sz-.075, k); cushion(g, sx-.21, sx+.21, sy-.21, sy+.21, sz-.080, sz+.004); [g.tube([(sx-.19, sy+q*.15, sz-.09), (sx-.25, sy+q*.15, sz-.02), (sx-.31, sy+q*.15, sz+.40)], .012, 7, k) for q in (-1, 1)]
                with g.at((sx-.265, sy, sz+.25), ry=-.14+math.pi/2): cushion(g, -.17, .14, -.20, .20, -.035, .035)
                [g.tube([(sx-.18, sy+q*.18, sz-.02), (sx-.10, sy+q*.215, sz+.0), (sx+.02, sy+q*.225, sz-.05), (sx+.05, sy+q*.222, sz-.17)], .010, 5, 'a_cloth') for q in (-1, 1)]; g.cyl((.02, sy-.19, .20), (.02, sy+.19, .20), .018, n=10, mat='a_rubber'); [g.cyl((-.06, sy+q*.17, .08), (.02, sy+q*.17, .20), .012, n=7, mat=k) for q in (-1, 1)]; g.tube([(-.14, sy, .08), (-.12, sy, .50), (-.10, sy-s*.02, .56)], .024, 9, k); bx(g, -.20, -.02, sy-.13, sy+.13, .53, .66, c); mark(g, 'gauge', (-.202, sy, .60), (0, -1, 0), UP, .17); handwheel(g, (-.12, sy+s*.17, .60), (0, s, .0), .11); handwheel(g, (-.24, sy-s*.10, .50), (-1, 0, 0), .085)
                # shield with a window and a hinged flap
                y0, y1 = sorted((s*.53, s*1.10)); Q = lambda z: .60-.12*(z-.1); W0, W1 = s*.66, s*.96; pl = lambda a, b, z0, z1: side(g, [(Q(z0)-.007, z0), (Q(z0)+.007, z0), (Q(z1)+.007, z1), (Q(z1)-.007, z1)], *sorted((a, b)), c, .003); pl(y0, y1, .09, .98); bx(g, .545, .625, y0+.02, y1-.02, .080, .094, k); bolts(g, [(.560, y, .094) for y in (y0+.06, (y0+y1)/2, y1-.06)], UP, .010); pl(y0, min(W0, W1), .98, 1.22); pl(max(W0, W1), y1, .98, 1.22); pl(y0, y1, 1.22, 1.36); g.add([(Q(.99), a, b) for a, b in ((min(W0, W1), .99), (max(W0, W1), .99), (max(W0, W1), 1.21), (min(W0, W1), 1.21))], [(0, 1, 2, 3)], 't_clear'); bolts(g, [(Q(z)+.007, y, z) for z in (.20, .60, .93, 1.32) for y in (y0+.04, (y0+y1)/2, y1-.04)], FW, .010); [g.cyl((Q(z)-.01, y, z), (.10, y, .09), .014, n=8, mat=k) for y in (y0+.10, y1-.10) for z in (.70,)]; [bx(g, Q(.97)+.008, Q(.97)+.022, y-.03, y+.03, .93, 1.02, k, .003) for y in (W0, W1)]
                with g.at((Q(1.36), 0, 1.36), ry=.55): bx(g, -.006, .006, y0+.01, y1-.01, .012, .16, c, .003); [g.cyl((0, y-.05, .006), (0, y+.05, .006), .011, n=8, mat='a_steel') for y in (y0+.12, y1-.12)]
            # sights: computing sight left, ring sight right
            g.tube([(.05, .475, .70), (.02, .60, .86), (.04, .74, 1.02)], .024, 9, k); bx(g, -.12, .22, .70, .90, 1.02, 1.17, 'a_green', .014); g.cyl((.22, .80, 1.10), (.30, .80, 1.10), .050, n=20, mat=k); g.cyl((.301, .80, 1.10), (.304, .80, 1.10), .042, n=20, mat='a_glass'); g.tube([(-.12, .78, 1.12), (-.19, .78, 1.15), (-.24, .78, 1.15)], .026, 12, k); g.cyl((-.24, .78, 1.15), (-.275, .78, 1.15), .034, .040, n=16, mat='a_rubber'); mark(g, 'warn', (.05, .9015, 1.10), (-1, 0, 0), UP, .08); [g.cyl((.0+.06*i, .905, 1.06), (.0+.06*i, .925, 1.06), .014, n=10, mat=k) for i in range(3)]
            g.tube([(.05, -.475, .70), (.10, -.62, .92), (.16, -.80, 1.02), (.16, -.80, 1.06)], .020, 9, k); [g.tube([(.16, -.80+q*C(a), 1.18+q*S(a)) for a in np.linspace(0, TAU, 33)], .0035, 5, k, False) for q in (.025, .065, .115)]; [g.cyl((.16, -.80+.115*C(a), 1.18+.115*S(a)), (.16, -.80-.115*C(a), 1.18-.115*S(a)), .003, n=5, mat=k) for a in (0, math.pi/2)]; g.cyl((-.16, -.80, 1.06), (-.16, -.80, 1.18), .004, n=6, mat=k); g.ball((-.16, -.80, 1.18), .008, 8, k); g.tube([(-.16, -.80, 1.06), (.16, -.80, 1.06)], .010, 7, k)
            # locker with ready clips, motor, cables
            bx(g, -1.02, -.70, -.44, .44, .085, .42, 'a_green', .012); bx(g, -1.03, -.69, -.45, .45, .41, .445, 'a_green', .010); [bx(g, -.690, -.672, y-.02, y+.02, .33, .44, 'a_steel', .004) for y in (-.25, .25)]; mark(g, 'blast', (-1.022, .18, .25), (0, -1, 0), UP, .16); [([round_(g, (-1.0+.0, y+i*.062, .475+.0), (1, 0, 0), .30, .024) for i in range(5)], bx(g, -.985, -.965, y-.03, y+.28, .445, .507, 'a_steel', .003)) for y in (-.36, .06)]
            g.cyl((-.30, -.24, .20), (-.30, .16, .20), .105, n=26, mat=k); [g.cyl((-.30, y, .20), (-.30, y+.02, .20), .115, n=26, mat=k) for y in (-.24, .0, .14)]; bx(g, -.42, -.18, -.18, .10, .08, .12, k); hose(g, (-.30, .17, .24), (-.05, .40, .40), .012, .05); hose(g, (-.70, .30, .20), (-.30, .10, .31), .012, .04); hose(g, (-.1, .74, .60), (.04, .48, .60), .009, .06); hose(g, (-.1, -.74, .60), (.04, -.48, .60), .009, .06); g.cyl((-.16, -.16, .36), (-.16, .16, .36), .040, n=18, mat='a_steel')
        with g.part('gun', tuple(V(FLAK_PIVOT)+V(FLAK_TRUNNION)), LF):
            with g.at(tuple(V(FLAK_PIVOT)+V(FLAK_TRUNNION))):
                g.cyl((0, -.425, 0), (0, .425, 0), .078, n=28, mat=k); [bx(g, -.18, .92, *sorted((s*.395, s*.420)), -.075, .075, c, .008) for s in (-1, 1)]; bx(g, .88, .93, -.42, .42, -.13, .13, c); bx(g, -.22, .92, -.16, .16, -.055, -.025, c); bolts(g, [(.93, y, z) for y in (-.38, 0, .38) for z in (-.09, .09)], FW, .012)
                o, m = [], 44; a0, a1 = math.radians(128), math.radians(243); [o.extend(((q*C(a0+(a1-a0)*(i+f)/m), q*S(a0+(a1-a0)*(i+f)/m)) for f, q in ((0, .325), (.25, .345), (.5, .345), (.75, .325)))) for i in range(m)]; P = o+[(.27*C(a), .27*S(a)) for a in np.linspace(a1, a0, 18)]
                with g.at(rx=math.pi/2): g.prism([tuple(p) for p in P], -.025, .025, 'a_steel')
                for a in (a0+.1, (a0+a1)/2, a1-.1): g.cyl((0, 0, 0), (.28*C(a), 0, .28*S(a)), .020, n=10, mat=k)
                for s in (-1, 1):
                    with g.at((0, s*.27, 0), sc=(1, s, 1)):
                        bx(g, -.50, .80, -.080, .080, -.115, .105, k, .010); bx(g, -.42, .62, -.066, .066, .100, .135, k, .008); [bx(g, x, x+.02, -.088, .088, -.122, .112, k, .004) for x in (-.50, -.16, .22, .56, .78)]; g.cyl((-.50, 0, -.01), (-.60, 0, -.01), .066, n=24, mat=k); g.cyl((-.60, 0, -.01), (-.645, 0, -.01), .050, .040, n=24, mat='a_steel'); bolts(g, ring_((-.60, 0, -.01), (-1, 0, 0), .056, 6), (-1, 0, 0), .008); bx(g, .02, .20, .080, .086, -.04, .04, 'a_steel', .003); g.cyl((-.10, .08, .02), (-.10, .135, .02), .010, n=8, mat='a_steel'); g.ball((-.10, .14, .02), .017, 10, 'a_steel'); bolts(g, [(x, .080, z) for x in (-.40, -.28, .30, .44, .70) for z in (-.085, .075)], LF, .009); side(g, [(.0, -.115), (.22, -.115), (.16, -.26), (-.02, -.24)], -.055, .055, k, .006)
                        prof = [(.004, .78), (.064, .78), (.064, .92), (.058, .93), (.058, 1.62), (.055, 1.64), (.050, 1.66), (.044, 2.40), (.046, 2.41), (.046, 2.45), (.042, 2.46), (.038, 3.14), (.004, 3.14)]
                        with g.at(ry=math.pi/2): g.lathe(prof, 26, k, False, False); [g.lathe([(.060, q), (.088, q), (.088, q+w), (.060, q+w)], 30, 'a_steel', False, False) for q, w in ((.93, .03), (1.60, .035))]; g.lathe([(.038, 3.10), (.056, 3.105), (.056, 3.17), (.050, 3.175), (.030, 3.176)], 26, k, False, False); g.lathe([(.072, 3.445), (.080, 3.45), (.082, 3.495), (.074, 3.50), (.066, 3.495), (.064, 3.45), (.072, 3.445)], 30, k, False, False); g.lathe([(.026, 3.176), (.026, 2.9)], 18, 'a_rubber', False, False)
                        coilspring(g, .97, 1.60, .074, .0105)
                        for i in range(9):
                            q0, q1 = TAU*(i-.30)/9, TAU*(i+.30)/9; f = lambda x, a, w: (x, (.050+(x-3.17)*.085+w)*C(a), (.050+(x-3.17)*.085+w)*S(a)); g.loft([[f(x, q0, -.006), f(x, q0, .003), f(x, (q0+q1)/2, .005), f(x, q1, .003), f(x, q1, -.006)] for x in np.linspace(3.168, 3.452, 6)], k)
                        # drum with its belt
                        for x0, x1, q in ((-.12, .30, .185), (-.135, -.115, .20), (.295, .315, .20), (.08, .10, .195)): g.cyl((x0, .22, .385), (x1, .22, .385), q, n=36, mat='a_green'); 
                        g.cyl((.315, .22, .385), (.345, .22, .385), .06, n=20, mat=k); [g.cyl((.316, .22+.02*C(a), .385+.02*S(a)), (.330, .22+.185*C(a), .385+.185*S(a)), .010, n=6, mat='a_green') for a in np.arange(6)*TAU/6]; bolts(g, ring_((.315, .22, .385), FW, .165, 10), FW, .008); mark(g, 'max', (-.137, .22, .42), (0, -1, 0), UP, .12); [bx(g, x, x+.03, .06, .30, .13, .22, k, .004) for x in (-.09, .24)]
                        belt_of(g, [(-.06, .22+.21*C(a), .385+.21*S(a)) for a in np.linspace(1.2, 2.9, 14)]+[(-.06, .012, .32), (-.06, .0, .25), (-.06, .0, .15)], FW, .30, .021, 2.2); [g.tube([(x, .22+.245*C(a), .385+.245*S(a)) for a in np.linspace(1.0, 2.9, 12)]+[(x, -.028, .30), (x, -.030, .14)], .006, 5, k) for x in (-.05, .22)]
                g.cyl((.70, .0, .08), (.70, .0, .20), .020, n=10, mat=k); bx(g, .55, .95, -.05, .05, .20, .30, 'a_green', .012); g.cyl((.95, 0, .25), (.99, 0, .25), .040, n=18, mat=k); g.cyl((.991, 0, .25), (.993, 0, .25), .034, n=18, mat='a_glass'); hose(g, (.55, 0, .24), (.02, .10, .09), .010, .05)          # aiming camera between the barrels

# ------------------------------------------------------------------ jeep
JEEP_SEATS = [(-.20, .36, .80, 0.), (-.20, -.36, .80, 0.), (-1.06, .30, .86, 0.), (-1.06, -.30, .86, 0.)]          # top of the cushions, the first one drives
def jeep(g, num='n087', seed=1, mg=False, screen=1.):
    """open light 4x4, 3.5 x 1.6 m; screen 1 = windscreen up, 0 = folded onto the bonnet; mg = machine gun on a post behind the seats. One object (g.obj)"""
    own(); r = random.Random(seed); c, k = 'a_green', 'a_dark'; xf, xr, wr, hy = 1.06, -1.04, .375, .67
    # wheels, axles, springs, frame
    for x in (xf, xr):
        [A.wheel(g, x, s*hy, wr, .20, r.uniform(0, 6), c, .16 if x > 0 else 0.) for s in (-1, 1)]; g.cyl((x, -.56, wr), (x, .56, wr), .036, n=16, mat=k); q = .18 if x > 0 else 0; g.ball((x, q, wr), .125, 20, k); bolts(g, ring_((x-.105, q, wr), (-1, 0, 0), .075, 8), (-1, 0, 0), .009); g.cyl((x+(-.12), q, wr+.0), (x-.20, q, wr+.02), .045, n=14, mat=k) if x > 0 else g.cyl((x+.12, q, wr), (x+.20, q, wr+.02), .045, n=14, mat=k)
        for s in (-1, 1):
            for j in range(5): l = .44*(1-.17*j); g.loft([[(x+t*l, s*.40+o, wr+.045-.0085*j+.075*(t*l/.44)**2+h) for o, h in ((-.026, 0), (.026, 0), (.026, .0065), (-.026, .0065))] for t in np.linspace(-1, 1, 11)], k)
            [g.cyl((x+e*.44, s*.40-.04, wr+.125), (x+e*.44, s*.40+.04, wr+.125), .020, n=12, mat='a_steel') for e in (-1, 1)]; [g.tube([(x+e, s*.40+.034, wr-.05), (x+e, s*.40+.034, wr+.07), (x+e, s*.40-.034, wr+.07), (x+e, s*.40-.034, wr-.05)], .007, 6, 'a_steel') for e in (-.045, .045)]; bx(g, x-.07, x+.07, s*.40-.05, s*.40+.05, wr-.052, wr-.040, k, .003); g.cyl((x+.10, s*.47, wr-.02), (x+.16, s*.47, wr+.30), .024, n=12, mat=k); g.cyl((x+.13, s*.47, wr+.13), (x+.165, s*.47, wr+.32), .032, n=14, mat=k)
    [bx(g, -1.62, 1.68, s*.37-.032, s*.37+.032, .475, .565, k) for s in (-1, 1)]; [bx(g, x-.03, x+.03, -.37, .37, .48, .55, k) for x in (-1.58, -.60, .10, .62, 1.50)]; bx(g, -.34, .02, -.16, .18, .30, .50, k, .03); A.shaft(g, (xr+.20, 0, .39), (-.34, 0, .41)); A.shaft(g, (xf-.20, .18, .39), (.02, .14, .41)); g.tube([(1.0, -.24, .52), (.60, -.26, .44), (.0, -.28, .42)], .022, 9, 'a_steel'); g.cyl((.0, -.28, .42), (-.52, -.28, .42), .062, n=20, mat='a_steel'); g.tube([(-.52, -.28, .42), (-.86, -.50, .56), (-1.30, -.52, .50), (-1.70, -.54, .46)], .020, 9, 'a_steel')
    # body: floor, sides with door openings and wheel arches, rear panel
    bx(g, -1.58, .52, -.76, .76, .555, .575, c, .004); chequer(g, lambda x, y: True, -.95, .44, -.55, .55, .575, c, .066); arch = [(xr+.465*C(a), .41+.465*S(a)) for a in np.linspace(math.pi-.32, .32, 15)]; Y0, Y1 = .765, .785
    P = [(-1.60, .555)]+arch+[(.52, .555), (.52, .97), (.36, .975), (.27, .93), (.20, .82), (.13, .745), (.03, .715), (-.22, .715), (-.31, .74), (-.37, .81), (-.41, .90), (-.46, .935), (-1.60, .935)]
    for s in (-1, 1):
        side(g, P, *sorted((s*Y0, s*Y1)), c, .005); g.tube([(x, s*.775, z) for x, z in P[-14:]], .0135, 8, c); g.tube([(x, s*.783, z) for x, z in arch], .009, 6, c); [weld(g, [(x0, s*.787, z), (x1, s*.787, z)], .007, c) for x0, x1, z in ((-.42, .48, .66),)]
        bx(g, -1.60, -.44, *sorted((s*.57, s*.775)), .915, .932, c, .004); bx(g, -1.60, -.44, *sorted((s*.565, s*.580)), .56, .93, c, .004); bx(g, -.455, -.440, *sorted((s*.57, s*.775)), .56, .93, c, .004); bolts(g, [(x, s*.785, .905) for x in np.arange(-1.54, -.45, .155)], (0, s, 0), .0075); bolts(g, [(x, s*.785, z) for x in (.32, .48) for z in (.62, .78, .86)], (0, s, 0), .0075)
        handle(g, (-1.28, s*.785, .84), (-1.06, s*.785, .84), (0, s, 0), .009, .04, c); handle(g, (.30, s*.785, .80), (.30, s*.785, .66), (0, s, 0), .009, .04, c) if s < 0 else None; g.tube([(.28, s*.775, .90), (.10, s*.780, .80+.0), (-.14, s*.780, .80), (-.36, s*.775, .88)], .009, 5, 'a_cloth'); [g.cyl((x, s*.75, z), (x, s*.80, z), .013, n=8, mat='a_steel') for x, z in ((.28, .90), (-.36, .88))]
        g.loft([[(xr-.44-.03*t+.0, s*y, .50-.24*t) for y in (.57, .785)]+[(xr-.452-.03*t, s*y, .50-.24*t) for y in (.785, .57)] for t in np.linspace(0, 1, 4)], 'a_rubber')
    bx(g, -1.615, -1.595, -.785, .785, .555, .935, c, .005); g.tube([(-1.605, y, .935) for y in (-.775, .775)], .0135, 8, c); [bx(g, -1.624, -1.612, y-.02, y+.02, .60, .90, c, .004) for y in (-.05, .12)]
    for s in (-1, 1): bx(g, -1.66, -1.612, *sorted((s*.62, s*.755)), .66, .75, k); g.cyl((-1.66, s*.715, .705), (-1.677, s*.715, .705), .030, n=16, mat='a_redlens'); g.cyl((-1.66, s*.655, .705), (-1.675, s*.655, .705), .022, n=14, mat='a_amber'); g.cyl((-1.612, s*.69, .60), (-1.62, s*.69, .60), .032, n=16, mat='a_redlens'); bx(g, -1.70, -1.60, *sorted((s*.44, s*.78)), .47, .54, k); bolts(g, [(-1.70, s*y, .505) for y in (.50, .72)], (-1, 0, 0), .011)
    A.spare(g, (-1.735, -.26, .80), (-1, 0, 0), .37, .20); [g.cyl((-1.61, -.26+a, .80+b), (-1.70, -.26, .80), .014, n=8, mat=k) for a, b in ((-.12, -.10), (.12, -.10), (0, .12))]; A.jerrycan(g, (-1.72, .40, .62), math.pi/2, 'a_sand' if seed % 2 else c); bx(g, -1.83, -1.61, .20, .60, .595, .615, k, .004); [g.tube([(-1.615, .40+q, .84), (-1.825, .40+q, .84), (-1.825, .40+q, .61)], .009, 6, k) for q in (-.10, .10)]; g.tube([(-1.83, .20, .74), (-1.83, .60, .74)], .009, 6, k); g.tube([(-1.62, .0, .505), (-1.76, .0, .505), (-1.80, .0, .54), (-1.78, 0, .575), (-1.74, 0, .57)], .017, 8, 'a_steel'); bx(g, -1.635, -1.60, -.07, .07, .45, .56, k); mark(g, 'plate', (-1.617, .68, .86), (0, -1, 0), UP, .17); mark(g, 'tyre', (-1.617, -.70, .86), (0, -1, 0), UP, .13)
    # scuttle, dashboard, bonnet, grille
    bx(g, .50, .525, -.775, .775, .56, .98, c, .004); side(g, [(.30, .955), (.53, .955), (.53, .99), (.33, .99)], -.77, .77, c, .008); bx(g, .335, .36, -.755, .755, .79, .965, c, .008); bx(g, .328, .337, .20, .52, .815, .955, k, .003); [(mark(g, 'gauge', (.3265, y, z), (0, -1, 0), UP, w), g.tube([(.327, y+w*.5*C(a), z+w*.5*S(a)) for a in np.linspace(0, TAU, 21)], .0035, 5, 'a_chrome', False)) for y, z, w in ((.36, .888, .105), (.265, .915, .055), (.265, .852, .055), (.455, .915, .055), (.455, .852, .055))]; [(g.cyl((.336, y, z), (.322, y, z), q, n=14, mat=m)) for y, z, q, m in ((.02, .86, .016, 'a_chrome'), (-.05, .86, .012, k), (-.10, .86, .012, 'a_red'), (.02, .92, .010, 'a_amber'), (.56, .87, .014, k), (.62, .87, .014, k))]; bx(g, .325, .338, -.62, -.22, .82, .94, c, .005); g.cyl((.318, -.42, .92), (.326, -.42, .92), .012, n=10, mat='a_steel'); g.tube([(.335, -.66, .915), (.29, -.66, .915), (.29, -.20, .915), (.335, -.20, .915)], .010, 7, k); mark(g, 'plate2', (.324, -.42, .865), (0, -1, 0), UP, .12)
    hw = lambda x: .505-.085*(x-.52); top = lambda x: .985-.05*(x-.52)**1.5; H = np.linspace(.525, 1.50, 8); sec = lambda x: [(-hw(x), .70), (-hw(x), top(x)-.075), (-hw(x)+.018, top(x)-.030), (-hw(x)+.065, top(x)-.008), (-hw(x)*.5, top(x)+.004), (-.012, top(x)+.008), (0, top(x)+.012), (.012, top(x)+.008), (hw(x)*.5, top(x)+.004), (hw(x)-.065, top(x)-.008), (hw(x)-.018, top(x)-.030), (hw(x), top(x)-.075), (hw(x), .70)]; g.loft([[(x, y, z) for y, z in sec(x)] for x in H], c)
    for s in (-1, 1):
        yy = lambda x, o=0.: s*(hw(x)+o); [bx(g, x-.012, x+.012, *sorted((yy(x, -.004), yy(x, .012))), .735, .845, k, .004) for x in np.arange(1.02, 1.33, .045)]; [(g.cyl((x, yy(x, .002), .78), (x, yy(x, .020), .78), .014, n=10, mat='a_steel'), g.tube([(x, yy(x, .018), .78), (x, yy(x, .024), .83), (x, yy(x, .018), .875)], .006, 6, 'a_steel'), bx(g, x-.014, x+.014, *sorted((yy(x, 0), yy(x, .022))), .868, .884, 'a_steel', .003)) for x in (.68, 1.40)]; mark(g, num, (.405, s*.7865, .875), (-s, 0, 0), UP, .20)
        E = [(.53, .60), (.585, .76), (.66, .845), (.76, .868), (1.36, .868), (1.50, .850), (1.60, .79), (1.625, .73)]; g.loft([[(x, s*y, z+o) for y, o in ((.41, 0), (.41, .010), (.775, .010), (.786, .002), (.786, -.040), (.776, -.040), (.774, -.004))] for x, z in E], c); bolts(g, [(x, s*.45, .878) for x in (.80, 1.0, 1.2, 1.35)], UP, .008); g.cyl((1.44, s*.64, .865), (1.44, s*.64, .905), .036, n=16, mat=k); g.ball((1.462, s*.64, .888), .026, 12, 'a_amber'); bx(g, .53, 1.50, *sorted((s*.40, s*.415)), .56, .72, k, .003)
        headlamp(g, (1.555, s*.305, .80), .082); mark(g, 'lift', (1.02, s*.60, .8785), (0, -1, 0), FW, .10)
    [mark(g, q, (x, y, top(x)+.004), LF, (-1, 0, .055), w, lift=.007) for q, x, y, w in ((num, 1.16, -.215, .34), ('badge', 1.16, .22, .19))]
    bx(g, 1.50, 1.515, -.43, .43, .56, .70, c); [bx(g, 1.50, 1.545, *y, *z, c, .008) for y, z in (((-.43, -.395), (.56, .945)), ((.395, .43), (.56, .945)), ((-.43, .43), (.905, .950)), ((-.43, .43), (.555, .605)), ((-.215, -.195), (.60, .91)), ((.195, .215), (.60, .91)))]; bx(g, 1.44, 1.49, -.40, .40, .58, .93, 'a_rubber', .004); [side(g, [(1.503, z), (1.507, z-.006), (1.540, z+.014), (1.536, z+.020)], -.40, .40, c, .001) for z in np.arange(.625, .90, .040)]; g.cyl((1.42, 0, top(1.42)+.004), (1.42, 0, top(1.42)+.030), .034, n=14, mat=k); bolts(g, [(1.545, y, .928) for y in (-.32, 0, .32)], FW, .009); mark(g, 'badge', (1.549, 0, .585), LF, UP, .055)
    bx(g, 1.68, 1.735, -.79, .79, .455, .575, k, .010); bx(g, 1.60, 1.68, -.41, -.33, .46, .57, k); bx(g, 1.60, 1.68, .33, .41, .46, .57, k); bolts(g, [(1.735, y, z) for y in (-.37, .37) for z in (.485, .545)], FW, .012); mark(g, 'plate', (1.739, .16, .515), LF, UP, .19); mark(g, 'haz', (1.739, -.64, .515), LF, UP, .22, .10); mark(g, 'haz', (1.739, .64, .515), LF, UP, .22, .10)
    for s in (-1, 1):
        with g.at((1.735, s*.27, .515), sc=(.62, .62, .62)): shackle(g, (0, 0, 0), FW)
    g.cyl((1.60, -.13, .62), (1.60, .13, .62), .042, n=20, mat=k); g.rope([(1.60+(.050+.0)*C(a), -.115+.23*(a/(TAU*13)), .62+.050*S(a)) for a in np.arange(0, TAU*13, .42)], .0075, 3, .06, 'a_steel', 4, 3); [g.cyl((1.60, y, .62), (1.60, y+.012, .62), .078, n=24, mat=k) for y in (-.135, .125)]; bx(g, 1.54, 1.67, .137, .26, .565, .69, k, .016); g.tube([(1.655, .03, .63), (1.72, .02, .60), (1.75, .0, .56)], .0075, 6, 'a_steel'); shackle_ = [(1.75, 0, .56), (1.765, .02, .53), (1.765, .02, .50), (1.75, .0, .48), (1.738, -.018, .50)]; g.tube(shackle_, .009, 7, 'a_steel')
    bx(g, 1.69, 1.725, -.018, .018, .57, 1.52, k, .004); g.cyl((1.70, 0, 1.50), (1.80, 0, 1.56), .010, n=7, mat=k); g.cyl((1.70, 0, 1.12), (1.52, 0, .95), .010, n=7, mat=k)          # wire cutter
    # windscreen
    with g.at((.50, 0, .995), ry=-.17*screen+(1-screen)*1.50):
        [bx(g, -.013, .013, *y, *z, c, .005) for y, z in (((-.70, -.665), (.0, .50)), ((.665, .70), (.0, .50)), ((-.70, .70), (.0, .045)), ((-.70, .70), (.465, .50)), ((-.016, .016), (.04, .47)))]; [g.add([(0, a, .04), (0, b, .04), (0, b, .47), (0, a, .47)], [(0, 1, 2, 3)], 't_clear') for a, b in ((-.668, -.014), (.014, .668))]
        for y in (-.34, .34): g.cyl((.016, y, .482), (.045, y, .482), .016, n=10, mat=k); g.tube([(.032, y, .482), (.028, y-.10, .30)], .0045, 5, k); g.tube([(.012, y-.045, .40), (.012, y-.155, .14)], .006, 5, 'a_rubber')
        [(g.cyl((-.01, y-.05, .0), (-.01, y+.05, .0), .014, n=10, mat='a_steel'), bx(g, -.03, .03, y-.035, y+.035, -.012, .0, k, .003)) for y in (-.52, .52)]; g.tube([(-.01, .69, .30), (-.03, .80, .34), (-.03, .84, .40)], .008, 6, k); bx(g, -.05, -.03, .78, .92, .33, .47, k, .010); g.add([(-.0505, .915, .335), (-.0505, .785, .335), (-.0505, .785, .465), (-.0505, .915, .465)], [(0, 1, 2, 3)], 'a_chrome')
    if screen > .5: [g.cyl((.405, s*.71, 1.30), (.36, s*.735, .98), .009, n=7, mat='a_steel') for s in (-1, 1)]
    # driving place
    g.cyl((.40, .36, .74), (.10, .36, 1.00), .020, n=12, mat=k); M = place((.085, .36, 1.013), (.50, 0, .866), LF)
    with g.at(M=M): g.tube([(.195*C(a), .195*S(a), 0) for a in np.linspace(0, TAU, 37)], .0125, 9, 'a_rubber', False); [g.tube([(.03*C(a), .03*S(a), .02), (.10*C(a), .10*S(a), .012), (.19*C(a), .19*S(a), 0)], .008, 7, 'a_steel') for a in (math.pi, math.pi/3, -math.pi/3)]; g.lathe([(.040, .035), (.040, -.01), (.024, -.025), (.004, -.028)], 18, k, True, False)
    [(g.tube([(x, y, .57), (x-.01, y, .57+h*.6), (x-.05, y+q, .57+h)], .009, 7, 'a_steel'), g.ball((x-.05, y+q, .575+h), .022, 12, k)) for x, y, h, q in ((.22, .02, .36, .03), (.12, -.05, .24, 0), (.06, -.09, .22, 0))]; g.cyl((.22, .02, .575), (.22, .02, .62), .055, .025, n=14, mat='a_rubber'); [(g.tube([(.44, y, .72), (.38, y, .66), (.36, y, .64)], .008, 6, k), bx(g, .345, .365, y-.032, y+.032, .62, .69, 'a_rubber', .004)) for y in (.24, .36, .47)]
    for x, y, z, _ in JEEP_SEATS[:2]:
        cushion(g, x-.23, x+.23, y-.215, y+.215, z-.090, z+.004, seed=int(y > 0)); [g.tube([(x+.20, y+q*.19, .575), (x+.20, y+q*.19, z-.10), (x-.20, y+q*.19, z-.10), (x-.27, y+q*.19, z+.02), (x-.33, y+q*.19, z+.46)], .013, 8, k) for q in (-1, 1)]; [g.cyl((x-.18, y+q*.19, .575), (x-.18, y+q*.19, z-.10), .012, n=8, mat=k) for q in (-1, 1)]; g.cyl((x-.33, y-.19, z+.46), (x-.33, y+.19, z+.46), .013, n=8, mat=k)
        with g.at((x-.285, y, z+.26), ry=-.14): g.M, old = g.M @ Matrix.Rotation(math.pi/2, 4, 'Y'), g.M; cushion(g, -.20, .17, -.20, .20, -.030, .042); g.M = old; [bx(g, -.045, -.028, -.195, .195, h, h+.05, k, .004) for h in (-.10, .06)]
    z = JEEP_SEATS[2][2]; [cushion(g, -1.28, -.84, *y, z-.085, z+.004, seed=j) for j, y in enumerate(((-.55, -.01), (.01, .55)))]; bx(g, -1.27, -.86, -.53, .53, .575, z-.08, c); 
    with g.at((-1.345, 0, z+.22), ry=-.12+math.pi/2): [cushion(g, -.17, .15, *y, -.035, .035, seed=j+2) for j, y in enumerate(((-.55, -.01), (.01, .55)))]
    # roll bar, hood, load, radio
    B = lambda x: [(x, -.67, .93), (x, -.67, 1.46), (x+.005, -.64, 1.54), (x+.01, -.56, 1.575), (x+.01, .56, 1.575), (x+.005, .64, 1.54), (x, .67, 1.46), (x, .67, .93)]; g.tube(B(-.60), .025, 12, k); [(g.tube([(-.60, s*.665, 1.42), (-1.40, s*.67, .935)], .020, 10, k), [bx(g, x-.05, x+.05, s*.67-.05, s*.67+.05, .930, .945, k, .003) for x in (-.60, -1.40)]) for s in (-1, 1)]
    roll(g, (-1.53, -.62, 1.02), (-1.53, .62, 1.02), .078, seed=seed+3); [g.tube([(-1.53, y, .935), (-1.62, y, .99), (-1.60, y, 1.07), (-1.53, y, 1.106), (-1.46, y, 1.07), (-1.44, y, .99), (-1.53, y, .935)], .007, 5, 'a_dark') for y in (-.40, .40)]
    with g.at((-1.06, -.665, .934)):
        bx(g, -.22, .22, -.095, .095, .012, .235, c, .010); [bx(g, x-.02, x+.02, -.11, .11, .0, .016, k, .003) for x in (-.16, .16)]; bx(g, -.20, .20, .095, .100, .03, .22, k, .002); mark(g, 'gauge', (-.10, .1015, .145), (-1, 0, 0), UP, .13); [g.cyl((x, .10, z), (x, .122, z), q, n=14, mat=k) for x, z, q in ((.03, .16, .022), (.10, .16, .022), (.16, .16, .014), (.03, .08, .014), (.08, .08, .014), (.13, .08, .014))]; [g.tube([(x, .098, .05), (x, .135, .05), (x, .135, .20), (x, .098, .20)], .006, 6, 'a_steel') for x in (-.19, .19)]; g.cyl((-.05, .10, .06), (-.05, .115, .06), .013, n=10, mat='a_redlens'); n = 90; g.tube([(-.10+.16*t+.014*C(t*60), .115+.05*S(t*math.pi)+.014*S(t*60), .06-.09*S(t*math.pi)+.0*t) for t in np.linspace(0, 1, n)], .0035, 5, 'a_rubber', False); g.cyl((.10, .02, .245), (.26, .02, .245), .020, n=10, mat=k); [g.cyl((x, .02, .245), (x, .06, .245), .026, n=12, mat=k) for x in (.12, .24)]
    whip(g, (-1.48, -.69, .934), 2.3, lean=(-.30, -.03)); hose(g, (-1.28, -.68, 1.04), (-1.45, -.69, .98), .007, .03)
    M = place((.56, .789, .605), (-1, 0, 0), UP); old = g.M; g.M = g.M @ M @ Matrix.Scale(.80, 4)
    b = Geo(); pioneer(b, only=(0,)); stamp(g, b, Matrix.Translation((.0, .12, 0))); g.M = old
    ammobox(g, (-.62, .20, .575), 1.57); ammobox(g, (-.66, -.04, .575), 1.57); bag(g, (-.66, -.36, .575), .40, .26, .26, 1.57, seed=seed+5); g.cyl((.44, -.70, .60), (.44, -.70, .90), .040, n=16, mat='a_red'); g.cyl((.44, -.70, .90), (.44, -.70, .94), .015, n=10, mat='a_brass')
    if mg:
        [g.cyl((-.62, 0, a), (-.62, 0, b), q, n=18, mat=k) for a, b, q in ((.575, .592, .13), (.592, 1.66, .034))]
        with g.at((-.62, 0, 1.66)): hmg(g)
