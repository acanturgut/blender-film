"""Island superstructure, mast, radars, aft radar tower. Local frame: x forward, y port, z = 0 at the flight deck."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import font          # HERE: the project folder
import math, random
from mathutils import Vector
from meshkit import Geo, circle, text_mesh, TAU
from layout import *

FONT = font('labels')[0]
BASE = [(13, -5), (13.6, -4.4), (13.6, 2.6), (11.8, 4.4), (-13.5, 4.4), (-13.5, -5)]
BRIDGE = [(16.0, -5.8), (17.0, -4.8), (17.0, 3.6), (14.8, 6.0), (8.6, 6.0), (8.6, -5.8)]
BODY = [(8.6, -5.4), (8.6, 4.9), (-13.4, 4.9), (-14.0, 4.3), (-14.0, -5.4)]
PRIFLY = [(-3.4, 4.9), (-3.4, 7.6), (-4.2, 8.4), (-12.6, 8.4), (-14.2, 6.8), (-14.2, 4.9)]
LV = [0, 2.8, 5.6, 8.4, 11.3, 14.2, 17.1]
TOP = LV[-1]

def offset(P, d):
    n, out = len(P), []
    for i in range(n):
        a, b, c = Vector(P[i-1]), Vector(P[i]), Vector(P[(i+1) % n])
        u, v = (b-a).normalized(), (c-b).normalized()
        nu, nv = Vector((u.y, -u.x)), Vector((v.y, -v.x)); m = (nu+nv).normalized()
        out.append(tuple(b+m*d/max(.35, m.dot(nu))))
    return out

def sides(P, closed=True):
    return list(zip(P, P[1:]+P[:1])) if closed else list(zip(P, P[1:]))

def frame(g, a, b):
    """local frame of a wall running a -> b with the outside on local -y"""
    a, b = Vector(a), Vector(b); d = b-a
    return g.at((a.x, a.y, 0), rz=math.atan2(d.y, d.x)), d.length

def walls(g, P, z0, z1, win=None, only=None, mat='haze', w=.92, gap=.17):
    """polygon walls; win = (sill, head) cuts a glazed window band"""
    for i, (a, b) in enumerate(sides(P)):
        f, L = frame(g, a, b)
        with f:
            holes = []
            if win and L > 1.3 and (only is None or i in only):
                n = int((L-.3)/(w+gap)); m = (L-n*(w+gap)+gap)/2
                holes = [(m+k*(w+gap), m+k*(w+gap)+w, z0+win[0], z0+win[1]) for k in range(n)]
            g.wall(0, L, z0, z1, holes, mat, .16, 'greydark')
            for h in holes:
                g.add([(h[0], .1, h[2]), (h[1], .1, h[2]), (h[1], .1, h[3]), (h[0], .1, h[3])], [(0, 1, 2, 3)], 'bridgeglass')
                g.box(h[0]-.03, h[1]+.03, -.035, 0, h[2]-.05, h[2], 'haze'); g.box(h[0]-.03, h[1]+.03, -.035, 0, h[3], h[3]+.05, 'haze')
            if holes: g.box(holes[0][0]-.15, holes[-1][1]+.15, -.42, 0, z0+win[1]+.16, z0+win[1]+.21, 'haze')     # visor

def walk(g, pts, z, solid=True, h=1.16):
    """walkway outer edge: solid bulwark or open rail"""
    if solid:
        for a, b in sides(pts, False):
            f, L = frame(g, a, b)
            with f:
                g.box(0, L, -.05, 0, z-.3, z+h, 'haze'); g.box(-.03, L+.03, -.09, .04, z+h, z+h+.06, 'haze')
                for k in range(int(L/1.2)+1): g.box(min(k*1.2, L-.05), min(k*1.2, L-.05)+.05, 0, .12, z, z+h, 'haze')
    else: g.rail([(*p, z) for p in pts], h, 1.3)

def desk(g, L, n0=0):
    """console under a band of windows (outside is +y): sloped top with lit screens, handrail, phones"""
    g.box(0, L, -1.0, -.45, 0, .78, 'panelblack'); g.add([(0, -1.04, .78), (L, -1.04, .78), (L, -.40, 1.02), (0, -.40, 1.02)], [(0, 1, 2, 3)], 'panelblack'); g.box(0, L, -.42, -.39, .75, 1.02, 'panelblack'); g.cyl((0, -1.13, .84), (L, -1.13, .84), .018, n=8, mat='chrome')
    for k in range(int(L/.72)):
        x, c = .06+k*.72, (n0+k) % 6; f = lambda a, b: (x+a*.56, -1.0+b*.52, .797+b*.195); g.decal([f(0, 0), f(1, 0), f(1, 1), f(0, 1)], (c % 3/3, .75-.25*(c//3), (c % 3+1)/3, 1-.25*(c//3)), 'mfd')
        if k % 3 == 1: g.cbox((x+.28, -.52, 2.32), (.52, .10, .34), 'panelblack'); g.decal([(x+.05, -.575, 2.18), (x+.51, -.575, 2.18), (x+.51, -.575, 2.46), (x+.05, -.575, 2.46)], ((c+1) % 3/3, .75, ((c+1) % 3+1)/3, 1), 'mfd')
def chair(g, x, y, rz):
    with g.at((x, y, 0), rz=rz):
        g.cyl((0, 0, 0), (0, 0, .82), .05, n=12, mat='steel'); g.cyl((0, 0, 0), (0, 0, .03), .24, n=16, mat='steel'); g.cbox((0, 0, .88), (.52, .50, .13), 'rubber'); g.cbox((-.25, 0, 1.26), (.11, .50, .66), 'rubber'); g.cyl((.38, -.2, .42), (.38, .2, .42), .016, n=8, mat='chrome')
        for q in (-.30, .30): g.cbox((0, q, 1.12), (.40, .07, .05), 'rubber'); g.cyl((.05, q, .9), (.05, q, 1.1), .015, n=8, mat='steel')
def room(g, z, h, x0, x1, y0, y1):
    """overhead of a watch space: cable trays, pipes, light panels"""
    with g.at((0, 0, z)):
        for k, y in enumerate((y0+.9, (y0+y1)/2, y1-.9)): g.box(x0, x1, y-.16, y+.16, h-.40, h-.33, 'greydark'); [g.cyl((x0, y+q, h-.31), (x1, y+q, h-.31), .022, n=6, mat='rubber') for q in (-.10, -.03, .05, .11)]; [g.box(x-.55, x+.55, y+.34, y+.50, h-.34, h-.31, 'lampwarm') for x in ((x0*2+x1)/3, (x0+x1*2)/3)]
        g.cyl((x0, y0+1.5, h-.36), (x1, y0+1.5, h-.36), .05, n=10, mat='white'); g.cyl((x0, y1-1.6, h-.40), (x1, y1-1.6, h-.40), .035, n=10, mat='red')
def door(g, x, z):
    g.prism([(x-.48, -.05), (x+.48, -.05), (x+.48, 0), (x-.48, 0)], z+.18, z+2.05, 'haze')
    g.box(x-.38, x+.38, -.10, -.04, z+.28, z+1.95, 'haze2')
    for q in (.4, 1.1, 1.8):
        for k in (-.42, .42): g.box(x+k-.07, x+k+.07, -.135, -.09, z+q-.025, z+q+.025, 'steel')
    g.cyl((x+.2, -.1, z+1.1), (x+.2, -.2, z+1.1), .025, n=6, mat='steel'); g.box(x+.03, x+.23, -.22, -.19, z+1.08, z+1.12, 'steel')

def greeble(g, a, b, z0, z1, rng, doors=1, dens=.55):
    """fit a wall with the clutter of a real ship: pipes, cable trays, boxes, vents, ladders, lamps, horns"""
    f, L = frame(g, a, b); h = z1-z0
    with f:
        used = []
        def slot(w):
            for _ in range(12):
                x = rng.uniform(w/2+.1, L-w/2-.1) if L > w+.3 else None
                if x is None: return None
                if all(abs(x-u) > (w+v)/2+.06 for u, v in used): used.append((x, w)); return x
        for _ in range(doors):
            x = slot(1.2)
            if x is not None: door(g, x, z0); g.cbox((x, -.16, z0+2.32), (.18, .32, .16), 'lampwarm')
        for _ in range(int(L*dens)):
            t = rng.random()
            if t < .22:
                x = slot(.3)
                if x: r = rng.uniform(.03, .08); g.cyl((x, -.12, z0), (x, -.12, z1), r, n=8); [g.box(x-.12, x+.12, -.14, 0, z0+q, z0+q+.05, 'haze') for q in (.5, h-.6)]
            elif t < .42:
                x = slot(.8)
                if x: q = rng.uniform(.6, max(.7, h-1.2)); g.cbox((x, -.12, z0+q), (rng.uniform(.3, .75), .24, rng.uniform(.35, .8)), rng.choice(['haze', 'haze', 'haze2', 'greydark']))
            elif t < .56:
                x = slot(1.1)
                if x:
                    q = z0+rng.uniform(.9, max(1, h-1.1)); g.cbox((x, -.06, q), (1.0, .14, .72), 'haze')
                    for k in range(5): g.add([(x-.43, -.14, q-.28+.13*k), (x+.43, -.14, q-.28+.13*k), (x+.43, -.2, q-.34+.13*k), (x-.43, -.2, q-.34+.13*k)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'greydark')
            elif t < .66:
                x = slot(.6)
                if x: g.ladder((x, -.18, z0), (x, -.18, z1), .42, out=(0, -1, 0))
            elif t < .76:
                x = slot(.5)
                if x: q = z1-.55; g.cyl((x, 0, q), (x, -.4, q+.05), .03, n=5); g.cyl((x, -.36, q), (x, -.62, q-.14), .10, .17, n=12, mat='greydark'); g.cyl((x, -.61, q-.135), (x, -.625, q-.143), .15, n=12, mat='lampwarm')
            elif t < .84:
                x = slot(.5)
                if x: q = z1-.7; g.cyl((x, -.1, q), (x, -.42, q), .06, .2, n=12, mat='haze2')
            elif t < .92:
                x = slot(.9)
                if x: g.cbox((x, -.17, z0+.95), (.7, .32, .8), 'red'); g.cyl((x, -.36, z0+1.0), (x, -.40, z0+1.0), .24, n=14, mat='white')
            else:
                x = slot(.8)
                if x:
                    with g.at((x, -.09, z0+1.35), rx=math.pi/2): g.loft([circle(.36+.07*math.cos(TAU*k/10), 18, .07*math.sin(TAU*k/10)) for k in range(11)], 'orange', False, False)
        for q, r in ((h-.24, .045), (h-.36, .03), (h-.46, .055)): g.cyl((.05, -.09, z0+q), (L-.05, -.09, z0+q), r, n=6)

def dome(g, p, r, ped=.7, mat='white'):
    x, y, z = p; g.cyl((x, y, z), (x, y, z+ped), r*.78, r*.72, n=24, mat='haze'); g.ball((x, y, z+ped+r*.62), r, 32, mat, -.62)
    g.cyl((x, y, z+ped-.02), (x, y, z+ped+.06), r*.84, n=24, mat='haze')

def cone_platform(g, p, r, h, floor='nonskid'):
    """flared round sponson with ribs, as on the aft side of the island"""
    x, y, z = p
    with g.at((x, y, z)):
        g.lathe([(r*.28, -h), (r*.34, -h*.9), (r, -.32), (r, .0)], 28, 'haze', True, False); g.add(circle(r, 28, 0), [tuple(range(28))], floor)
        for k in range(14):
            a = TAU*k/14; c, s = math.cos(a), math.sin(a)
            g.add([(c*r*.34, s*r*.34, -h*.9), (c*r*1.01, s*r*1.01, -.36), (c*r*1.0, s*r*1.0, -.75), (c*r*.45, s*r*.45, -h*.98)], [(0, 1, 2, 3), (3, 2, 1, 0)], 'haze')
        g.rail([(math.cos(TAU*k/16)*(r-.08), math.sin(TAU*k/16)*(r-.08), 0) for k in range(16)], 1.1, 9, close=True)

def dish(g, p, r, rz=0, tilt=.2, mat='haze'):
    with g.at(p, rz=rz):
        g.cyl((0, 0, 0), (0, 0, .9), .32, .24, n=12); g.cbox((0, 0, 1.0), (.5, .7, .5), 'haze')
        with g.at((.1, 0, 1.3), ry=math.pi/2-tilt):
            g.lathe([(r*k/6, .32*r*(k/6)**2) for k in range(7)], 24, mat, False, False); g.lathe([(r*k/6, .32*r*(k/6)**2-.04) for k in range(7)][::-1], 24, mat, False, False)
            for k in range(3): g.cyl((r*.8*math.cos(k*TAU/3), r*.8*math.sin(k*TAU/3), .2*r), (0, 0, .8*r), .02, n=5)
            g.cyl((0, 0, .72*r), (0, 0, .9*r), .1, n=10, mat='greydark')

def build_island():
    g, rng = Geo(), random.Random(21)
    X, Y = ISLAND
    with g.at((X, Y, DZ)):
        # base block, three levels
        walls(g, BASE, 0, LV[3]); g.prism(BASE, LV[3]-.01, LV[3], 'haze')
        for i, (a, b) in enumerate(sides(BASE)):
            for k in range(3): greeble(g, a, b, LV[k], LV[k+1], rng, 1 if k == 0 or i in (3, 4) else 0, .42 if i != 3 else .28)
        # superstructure body and bridge block, three glazed levels
        for k in (3, 4, 5):
            z0, z1 = LV[k], LV[k+1]
            walls(g, BODY, z0, z1); walls(g, BRIDGE, z0, z1, (1.2, 2.12), None if k > 3 else (0, 1, 2, 3))
            for i, (a, b) in enumerate(sides(BODY)):
                if i in (1, 3, 4): greeble(g, a, b, z0, z1, rng, 1, .5)
            greeble(g, BRIDGE[5], BRIDGE[0], z0, z0+1.15, rng, 0, .3); room(g, z0, z1-z0, 8.8, 16.6, -5.6, 5.4)
            with g.at((17., 3.3, z0), rz=-math.pi/2): desk(g, 7.9, k)
            with g.at((0, 0, z0)): chair(g, 14.7, 3.3, .55); chair(g, 14.9, -4.2, -.2); g.box(12.9, 13.5, -1.3, .1, 0, 1.02, 'panelblack'); g.decal([(12.95, 0, 1.024), (12.95, -1.2, 1.024), (13.42, -1.2, 1.024), (13.42, 0, 1.024)], (0, .5, 2/3, .75), 'mfd'); g.tube([(12.82, -.6+.23*math.cos(q*TAU/20), 1.02+.23*math.sin(q*TAU/20)) for q in range(21)], .017, 8, 'rubber'); g.box(9.2, 11.4, -1.6, .4, 0, .92, 'greydark'); g.box(9.15, 11.45, -1.65, .45, .92, .95, 'white')
            slab = offset(BRIDGE, 1.15); g.prism(slab, z0-.18, z0, 'haze', top='nonskid')
            walk(g, [slab[5], slab[0], slab[1], slab[2], slab[3], slab[4]], z0)
            pw = [(9.75, 7.15), (9.75, 6.3), (-14.1, 6.3), (-14.9, 5.3)]
            g.prism([(9.8, 4.8), (9.8, 6.3), (-14.1, 6.3), (-14.9, 5.3), (-14.9, 4.2)], z0-.18, z0, 'haze', top='nonskid')
            walk(g, [(9.8, 6.3), (-14.1, 6.3), (-14.9, 5.3)] if k != 4 else [(9.8, 6.3), (-3.3, 6.3)], z0)
            g.prism([(8.6, -7.0), (8.6, -5.3), (-14, -5.3), (-14, -7.0)][::-1], z0-.18, z0, 'haze', top='nonskid')
            walk(g, [(-14, -5.4), (-14, -7.0), (8.6, -7.0)], z0, False)
            for x in range(-12, 9, 4): g.add([(x, -5.4, z0-1.5), (x, -6.9, z0-.2), (x, -5.4, z0-.2)], [(0, 1, 2), (2, 1, 0)], 'haze'); g.add([(x, 4.5, z0-1.3), (x, 6.2, z0-.2), (x, 4.5, z0-.2)], [(0, 1, 2), (2, 1, 0)], 'haze')
        # primary flight control, overhanging the deck
        walls(g, PRIFLY, LV[4], LV[5]+.2, (.95, 2.35), (1, 2, 3, 4), w=1.25); g.prism(PRIFLY, LV[4]-.25, LV[4], 'haze'); g.prism(offset(PRIFLY, .3), LV[5]+.2, LV[5]+.4, 'haze', top='nonskid')
        room(g, LV[4], LV[5]+.2-LV[4], -13.4, -4., 5.1, 8.2)
        with g.at((-12.4, 8.4, LV[4])): desk(g, 8., 2)
        with g.at((0, 0, LV[4])): chair(g, -7.2, 6.5, 1.57); chair(g, -9.8, 6.5, 1.57)
        for x in (-5, -8.4, -11.8): g.add([(x, 4.8, LV[4]-2.6), (x, 8.2, LV[4]-.25), (x, 4.8, LV[4]-.25)], [(0, 1, 2), (2, 1, 0)], 'haze')
        # roof
        roof = [(16.6, -5.6), (16.6, 3.8), (14.6, 5.8), (-13.8, 5.0), (-14.2, 4.2), (-14.2, -5.6)]
        g.prism(roof, TOP, TOP+.2, 'haze', top='nonskid'); g.rail([(*p, TOP+.2) for p in roof], 1.1, 1.4, close=True)
        T = TOP+.2
        g.box(-9, 1.5, -3.6, 3.0, T, T+2.7, 'haze'); g.prism([(-9.2, -3.8), (1.7, -3.8), (1.7, 3.2), (-9.2, 3.2)], T+2.7, T+2.8, 'haze', top='nonskid')
        for a, b in sides([(1.5, -3.6), (1.5, 3.0), (-9, 3.0), (-9, -3.6)]): greeble(g, a, b, T, T+2.7, rng, 1, .7)
        g.rail([(-9.2, -3.8, T+2.8), (1.7, -3.8, T+2.8), (1.7, 3.2, T+2.8), (-9.2, 3.2, T+2.8)], 1.05, 1.4, close=True)
        for p, r in (((14.2, 2.4, T), .72), ((14.4, -3.8, T), .72), ((9.6, 3.6, T), .95), ((6.4, -4.2, T), .95), ((-10.8, 3.0, T), 1.15), ((-11.6, -3.4, T), 1.15), ((-7.6, 1.6, T+2.8), 1.0)): dome(g, p, r, 1.3 if r > .9 else .8)
        for x in (12, 10.5, 4, 2.6, -12.8): g.cyl((x, 4.6, T), (x, 4.6, T+1.3), .05, n=6); g.cyl((x-.18, 4.6, T+1.45), (x+.22, 4.6, T+1.45), .19, n=14, mat='greydark'); g.cyl((x+.22, 4.6, T+1.45), (x+.24, 4.6, T+1.45), .17, n=14, mat='glass')
        for k in range(26):
            x, y = rng.uniform(-13, 15), rng.choice((-5.0, 4.3, -2.2)); q = rng.uniform(.5, 1.5)
            if x > 2 or y != -2.2: g.cbox((x, y, T+q/2), (rng.uniform(.3, .9), rng.uniform(.3, .7), q), rng.choice(['haze', 'haze2', 'greydark', 'white']))
        for x, y, h in ((15.8, -5, 5), (15.8, 3, 5.5), (-13.6, 3.6, 6), (-13.6, -5, 6.5), (4.2, 4.6, 4.5), (0, -5.2, 5.2), (8, -5.2, 3.6)): g.cyl((x, y, T), (x, y, T+h), .045, .015, n=6, mat='white'); g.cyl((x, y, T), (x, y, T+.6), .09, n=8)
        # round sponsons with approach radars and directors
        cone_platform(g, (-15.2, 7.6, 11.4), 2.7, 3.0); dish(g, (-15.2, 7.6, 11.4), 1.1, math.pi*.9, .1)
        cone_platform(g, (-17.2, 1.6, 9.6), 3.0, 3.2); dish(g, (-17.2, 1.6, 9.6), 1.15, math.pi, .1)
        cone_platform(g, (12, -9.0, 13.2), 2.5, 2.7); dome(g, (12, -9.0, 13.2), .8, 1.3)
        for (x, y, z), (u, v, w) in (((-15.2, 7.6, 8.6), (-12, 5, 8.6)), ((-17.2, 1.6, 6.6), (-13.6, 1.6, 5)), ((12, -9, 10.6), (12, -5.4, 9.4))): g.cyl((x, y, z), (u, v, w), .55, .7, n=14)
        for z, y, x in ((5.8, 5.8, 9.5), (3.4, 6.4, -9.5)):                     # small dome sponsons over the deck
            g.box(x-1.2, x+1.2, 4.3, y+.9, z-.15, z, 'nonskid'); g.rail([(x-1.2, 4.5, z), (x-1.2, y+.85, z), (x+1.2, y+.85, z), (x+1.2, 4.5, z)], 1.05, 1); dome(g, (x, y, z), .62, .4)
            g.cyl((x, y+.2, z-.15), (x, 4.4, z-1.9), .08, n=8)
        # hull numbers, honours
        V, F = text_mesh(HULL_NO, 8.4, FONT, .04)
        for y, rz in ((4.43, math.pi), (-5.03, 0)):
            with g.at((-3.5, y, 4.3), rz=rz, rx=math.pi/2): g.add([(a+.34, b-.30, c-.018) for a, b, c in V], F, 'panelblack'); g.add(V, F, 'white')      # white on a black shadow
        q = lambda x, z, w, h: [(x+w/2, 4.44, z-h/2), (x-w/2, 4.44, z-h/2), (x-w/2, 4.44, z+h/2), (x+w/2, 4.44, z+h/2)]
        g.decal(q(6.2, 5.9, 2.6, 2.6), DECAL['ribbons']); g.decal(q(8.9, 5.9, 1.5, 1.5), DECAL['ewarn']); g.decal(q(-8.6, 1.9, 2.8, .7), DECAL['danger'])
        # outboard weapons-elevator trunk and stacks of lockers at the foot
        g.box(-9, 6, -6.6, -5, 0, 4.4, 'haze'); greeble(g, (-9, -6.6), (6, -6.6), 0, 4.4, rng, 2, .6)
        for x in range(-12, 13, 3): g.cbox((x, 5.0, .55), (1.6, .8, 1.1), rng.choice(['haze', 'haze2', 'yellow']))
    return g

def build_mast():
    g, rng = Geo(), random.Random(4)
    with g.at((*ISLAND, DZ+TOP+3.0)):
        g.prism([(-3.2, -1.7), (.6, -1.7), (.6, 1.3), (-3.2, 1.3)], 0, 6.2, 'haze', poly1=[(-2.6, -1.1), (-.4, -1.1), (-.4, .7), (-2.6, .7)])
        for z in (1.5, 3.2, 4.9): g.box(-3.4+z*.1, .8-z*.16, -1.9+z*.1, 1.5-z*.1, z, z+.08, 'haze')
        M = (-1.5, -.2)
        g.cyl((*M, 5.5), (*M, 24.6), .62, .36, n=20)
        g.ladder((M[0]-.75, M[1], 6), (M[0]-.5, M[1], 24), .45, out=(-1, 0, 0))
        def yard(z, half, deckw):
            for s in (-1, 1):
                g.cyl((M[0], M[1], z), (M[0], M[1]+s*half, z+.35), .17, .09, n=10); g.cyl((M[0]+.5, M[1], z), (M[0]+.5, M[1]+s*half*.96, z+.33), .08, n=8)
                g.cyl((M[0], M[1]+s*.4, z-2.6), (M[0], M[1]+s*half*.52, z), .09, n=8)
                n = int(half/1.05)
                for k in range(1, n+1):
                    y = M[1]+s*half*k/n; q = z+.35*k/n; h = rng.choice((.7, 1.1, 1.6, 2.3)); r = rng.choice((.03, .05, .09))
                    g.cyl((M[0], y, q), (M[0], y, q+h), r, r*.7, n=8, mat=rng.choice(['white', 'haze', 'greydark']))
                    if k % 2: g.cyl((M[0]-.1, y, q+.3), (M[0]-.1, y, q+.75), .19, n=12, mat='white')
                    if k % 3 == 0: g.ball((M[0], y, q+h+.12), .2, 12, 'white')
                    g.box(M[0], M[0]+.5, y-.04, y+.04, q-.04, q+.04, 'haze')
            g.box(M[0]-1.6, M[0]+2.0, M[1]-deckw, M[1]+deckw, z-.06, z+.06, 'grate')
            g.rail([(M[0]-1.6, M[1]-deckw, z), (M[0]+2, M[1]-deckw, z), (M[0]+2, M[1]+deckw, z), (M[0]-1.6, M[1]+deckw, z)], 1.0, 1.2, close=True)
        yard(7.2, 8.6, 1.9); yard(20.6, 7.2, 1.7)
        for z, r in ((11.0, 1.5), (14.2, 1.7), (17.2, 1.3)):
            g.cyl((*M, z-.05), (*M, z+.05), r, n=20, mat='grate'); g.rail([(M[0]+r*.95*math.cos(TAU*k/12), M[1]+r*.95*math.sin(TAU*k/12), z) for k in range(12)], 1.0, 9, close=True)
            for k in range(4): g.cyl((M[0]+.4*math.cos(k*TAU/4), M[1]+.4*math.sin(k*TAU/4), z-1.1), (M[0]+r*.9*math.cos(k*TAU/4), M[1]+r*.9*math.sin(k*TAU/4), z), .05, n=6)
        # side platforms with surface-search sets
        for y, z in ((3.0, 11.0), (-3.2, 14.2)):
            s = 1 if y > 0 else -1; g.box(M[0]-1, M[0]+1, *sorted((M[1]+s*1, M[1]+y+s*.7)), z-.08, z, 'grate'); g.cyl((M[0], M[1]+s*.5, z-1.7), (M[0], M[1]+y, z-.1), .08, n=8)
            g.rail([(M[0]-1, M[1]+s, z), (M[0]-1, M[1]+y+s*.65, z), (M[0]+1, M[1]+y+s*.65, z), (M[0]+1, M[1]+s, z)], 1, 1)
        dish(g, (M[0], M[1]+3.0, 11.0), .85, .4, .05); dome(g, (M[0]+1.0, M[1]-3.1, 14.2), .75, .3)
        g.ball((M[0]+1.35, M[1], 15.9), .95, 28, 'haze2')
        # top dome and TACAN
        g.cyl((M[0]+.9, M[1], 21.2), (M[0]+.9, M[1], 22.2), .9, .8, n=24); g.ball((M[0]+.9, M[1], 23.2), 1.42, 36, 'white')
        g.cyl((*M, 24.6), (*M, 28.4), .16, .1, n=10); g.cyl((*M, 26.4), (*M, 27.3), .48, n=20, mat='white'); g.cyl((*M, 28.4), (*M, 29.5), .02, n=5, mat='steel')
        for z in (24.9, 25.8): g.cbox((M[0], M[1], z), (.9, .9, .08), 'haze'); g.cyl((M[0]+.4, M[1], z), (M[0]+.4, M[1], z+.25), .09, n=10, mat='lampred')
        # gaff and halyards
        g.cyl((M[0], M[1], 18.2), (M[0]-4.6, M[1], 19.6), .07, .04, n=8)
        for k in range(1, 6):
            for s in (-1, 1): g.cyl((M[0], M[1]+s*(2.6+k*1.05), 7.3), (3.5-k*.3, s*(4.4 if s > 0 else 5.2), -3+.2), .013, n=4, mat='wire', cap=False)
        for s in (-1, 1):
            for x, y in ((9, 4.6), (-12, 4.4)): g.cyl((M[0], M[1]+s*6.8, 20.8), (x, s*y, -2.8), .013, n=4, mat='wire', cap=False)
        g.cyl((M[0]-4.6, M[1], 19.6), (-12.5, 2, -2.8), .012, n=4, mat='wire', cap=False)
    return g

def build_sps48():
    """rotating 3D air-search array; local origin on its axis"""
    g = Geo(); g.cyl((0, 0, -2.2), (0, 0, 0), .55, .45, n=20); g.cbox((-.3, 0, .35), (1.3, 1.6, .7), 'haze')
    with g.at((.3, 0, .5), ry=-math.radians(17)):
        g.box(-.55, 0, -2.75, 2.75, 0, 5.4, 'haze')
        for k in range(44): g.box(.0, .085, -2.68, 2.68, .08+k*.121, .16+k*.121, 'greydark')
        for y in (-2.75, 2.65): g.box(-.6, .14, y, y+.1, -.05, 5.45, 'haze')
        for z in (.4, 2.6, 4.8): g.box(-.95, -.55, -2.3, 2.3, z, z+.16, 'haze')
        for y in (-1.8, 0, 1.8): g.cyl((-.95, y, .1), (-.95, y, 5.2), .07, n=8)
    return g

def build_sps49():
    """rotating long-range radar: open lattice reflector with a feed boom"""
    g = Geo(); g.cyl((0, 0, -1.0), (0, 0, .2), .42, .34, n=18); g.cbox((0, 0, .45), (1.2, 1.0, .6), 'haze')
    P = lambda u, v: (1.5-((u/3.65)**2*1.15+((v-1.1)/2.2)**2*.55)*-1 - 2.1, u, 1.0+v)
    for i in range(23): u = -3.65+7.3*i/22; g.tube([P(u, v*.35) for v in range(0, 11)], .018, 5)
    for j in range(13): v = 3.5*j/12; g.tube([P(-3.65+.73*k, v) for k in range(11)], .02 if 0 < j < 12 else .045, 5)
    for u in (-2.4, 0, 2.4):
        for v in (.4, 2.6): g.cyl(P(u, v), (.1+.0, u*.25, .7), .035, n=6)
    for y in (-.5, .5): g.cyl((.1, y, .45), (3.6, y*.3, 1.0), .05, n=8)
    g.cbox((3.7, 0, 1.25), (.5, 1.1, .7), 'greydark'); g.cyl((-.2, 0, .5), (-1.7, 0, .7), .12, n=10); g.cbox((-1.7, 0, .7), (.6, 1.2, .5), 'greydark')
    return g

def build_tower():
    """aft radar tower"""
    g, rng = Geo(), random.Random(8)
    with g.at((*TOWER, DZ)):
        g.box(-4.2, 4.2, -3.8, 2.6, 0, 3.0, 'haze'); g.rail([(-4.2, -3.8, 3), (4.2, -3.8, 3), (4.2, 2.6, 3), (-4.2, 2.6, 3)], 1.1, 1.5, close=True)
        for a, b in sides([(4.2, -3.8), (4.2, 2.6), (-4.2, 2.6), (-4.2, -3.8)]): greeble(g, a, b, 0, 3.0, rng, 1, .7)
        lo, hi = [(-2.6, -2.8), (2.4, -2.8), (2.4, 1.8), (-2.6, 1.8)], [(-1.3, -1.6), (1.1, -1.6), (1.1, .6), (-1.3, .6)]
        g.prism(lo, 3.0, 13.6, 'haze', poly1=hi)
        for z in (5.5, 8, 10.5): k = (z-3)/10.6; g.prism([(p[0]+(q[0]-p[0])*k+math.copysign(.06, p[0]), p[1]+(q[1]-p[1])*k+math.copysign(.06, p[1]+.5)) for p, q in zip(lo, hi)], z, z+.12, 'haze')
        g.ladder((-2.7, -.5, 3), (-1.42, -.5, 13.6), .5, out=(-1, 0, 0))
        g.box(-3.1, 3.1, -3.6, 2.6, 13.6, 13.8, 'haze'); g.m[-5] = 'nonskid'; g.rail([(-3.1, -3.6, 13.8), (3.1, -3.6, 13.8), (3.1, 2.6, 13.8), (-3.1, 2.6, 13.8)], 1.1, 1.3, close=True)
        for x, y in ((-2.8, -3.2), (2.8, -3.2), (2.8, 2.2), (-2.8, 2.2)): g.cyl((x*.4, y*.4-.3, 11.4), (x, y, 13.6), .08, n=8)
        for x, y in ((2.8, 2.3), (-2.8, -3.3)): g.cyl((x, y, 13.8), (x, y, 18.4), .05, .02, n=6, mat='white')
        g.box(-1.4, 1.4, 1.2, 4.0, 7.2, 7.35, 'nonskid'); g.rail([(-1.4, 1.4, 7.35), (-1.4, 3.95, 7.35), (1.4, 3.95, 7.35), (1.4, 1.4, 7.35)], 1.05, 1); dome(g, (0, 3.0, 7.35), .8, .5)
        for y in (3.8,): g.cyl((0, y, 7.2), (0, 1.5, 5.0), .09, n=8)
        for s in (-1, 1): g.cyl((s*1.6, -.6, 6.5), (6.5, s*2, 8.6), .16, n=10)
    return g

def flag_mesh(w=2.9, h=1.55):
    g = Geo(); nx, nz = 28, 10; u0, v0, u1, v1 = DECAL['flag']
    for i in range(nx):
        for j in range(nz):
            q = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
            g.uv[len(g.f)] = [(u0+(u1-u0)*a/nx, v0+(v1-v0)*b/nz) for a, b in q]
            g.add([(-w*a/nx, .16*math.sin(a*.62-b*.12)*(a/nx)**.6, h*b/nz-.35*(a/nx)**1.6) for a, b in q], [(0, 1, 2, 3)], 'flag')
    return g
