"""Deck vehicles and yellow gear. x = forward, y = left, z = 0 on the deck."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, random
from meshkit import Geo, circle, TAU
from aircraft import wheel, bomb, missile, chain

def rbox(g, x0, x1, y0, y1, z0, z1, mat, r=.06, top=None):
    """box with chamfered vertical edges and a softened top"""
    P = lambda d: [(x0+r+d, y0+d), (x1-r-d, y0+d), (x1-d, y0+r+d), (x1-d, y1-r-d), (x1-r-d, y1-d), (x0+r+d, y1-d), (x0+d, y1-r-d), (x0+d, y0+r+d)]
    g.prism(P(0), z0, z1-r, mat, poly1=None); g.prism(P(0), z1-r, z1, top or mat, poly1=P(r))

def bend(P, n=8):
    """smooth path through points (Catmull-Rom)"""
    from mathutils import Vector
    P = [Vector(p) for p in P]; out = []
    for i in range(len(P)-1):
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, len(P)-1)]
        for k in range(n): t = k/n; out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out+[P[-1]]

def lampset(g, x, ys, z, d=1, mat='lampwarm'):
    for y in ys: g.cyl((x-.06*d, y, z), (x+.03*d, y, z), .085, n=14, mat='greydark'); g.cyl((x+.03*d, y, z), (x+.04*d, y, z), .07, n=14, mat=mat)

def seat(g, x, y, z):
    g.cbox((x, y, z+.08), (.46, .46, .14), 'greydark'); g.cbox((x-.25, y, z+.36), (.1, .44, .5), 'greydark')

def steer(g, x, y, z):
    with g.at((x, y, z), ry=-.6): g.tube([(.17*math.cos(TAU*k/16), .17*math.sin(TAU*k/16), 0) for k in range(17)], .015, 6, 'greydark'); g.cyl((0, 0, 0), (0, 0, -.4), .025, n=8, mat='greydark'); g.box(-.17, .17, -.012, .012, -.01, .01, 'greydark')

def tractor(huffer=False):
    """aircraft tow tractor, about 3.4 m long"""
    g = Geo(); c = 'gearwhite'
    rbox(g, -1.7, 1.7, -.95, .95, .26, .62, c, .1); rbox(g, .25, 1.62, -.88, .88, .62, .98, c, .09); rbox(g, -1.6, -.75, -.88, .88, .62, .92, c, .09, 'nonskid'); g.box(-.75, .25, .05, .9, .60, .64, 'nonskid'); rbox(g, -.75, .25, -.88, -.05, .62, .90, c, .05)
    for x in (-1.08, 1.05):
        for s in (-1, 1): wheel(g, (x, s*.80, .36), .36, .30); g.loft([[(x+.46*math.cos(a), s*y, .36+.46*math.sin(a)) for a in [math.pi*k/10 for k in range(11)]] for y in (.62, .98)][::s], c, False, False, close=False)
    seat(g, -.45, .48, .64); steer(g, .05, .48, 1.05); g.box(.18, .28, .12, .84, .62, 1.0, 'greydark')
    lampset(g, 1.70, (-.62, .62), .74); lampset(g, -1.70, (-.62, .62), .5, -1, 'lampred'); g.cyl((-.9, -.6, .92), (-.9, -.6, 1.5), .03, n=8, mat='greydark'); g.cyl((-.9, -.6, 1.5), (-.9, -.6, 1.64), .07, n=12, mat='lampamber')
    for x, d in ((1.72, 1), (-1.72, -1)): g.cbox((x+.06*d, 0, .42), (.18, .32, .1), 'steel'); g.cyl((x+.1*d, 0, .34), (x+.1*d, 0, .62), .03, n=8, mat='steel')
    for x in (.45, .75, 1.05, 1.35): g.box(x, x+.2, -.5, .5, .982, .987, 'greydark')
    for s in (-1, 1): g.box(-1.5, 1.5, s*.952-.003, s*.952+.003, .30, .36, 'hazard')
    if huffer:                                                         # air-start unit with its hose
        rbox(g, -1.62, -.72, -.86, .86, .92, 1.62, 'gearyellow', .06); [g.box(-1.60+.1*k, -1.55+.1*k, -.872, -.868, 1.05, 1.5, 'greydark') for k in range(8)]; g.cyl((-1.2, .3, 1.6), (-1.2, .3, 1.85), .14, n=14, mat='greydark')
        g.tube(bend([(-1.5, -.80, 1.1), (-1.6, -1.15, .55), (-1.9, -1.5, .09), (-3.2, -1.9, .08), (-4.3, -1.4, .08), (-5.2, -1.6, .08)]), .075, 12, 'canvas')
    return g

def crane():
    """crash and salvage crane"""
    g = Geo(); c = 'gearyellow'
    rbox(g, -4.4, 4.6, -1.25, 1.25, 1.0, 1.75, c, .12); rbox(g, -4.5, -1.2, -1.5, 1.5, 1.75, 2.9, c, .12); rbox(g, 1.2, 3.0, .45, 1.75, 1.75, 3.5, c, .12)
    for y0, y1 in ((.60, 1.60),): g.box(2.98, 3.02, y0, y1, 2.4, 3.3, 'glass'); g.box(1.4, 2.8, 1.74, 1.77, 2.4, 3.3, 'glass'); g.box(1.4, 2.8, .43, .46, 2.4, 3.3, 'glass')
    for x in (-2.9, 3.0):
        for s in (-1, 1): wheel(g, (x, s*1.65, .85), .85, .62)
        g.cyl((x, -1.6, .85), (x, 1.6, .85), .18, n=10, mat='greydark')
    with g.at((-3.6, -.35, 2.9), ry=-math.radians(17)):                 # boom: lattice box
        for y in (-.45, .45):
            for z in (0, .9): g.cyl((0, y, z), (10.6, y*.55, .45+(z-.45)*.6), .07, n=8, mat=c)
        for k in range(14):
            a, b = k*.75, (k+1)*.75; w = lambda q: .45*(1-.45*q/10.6); h = lambda q, z: .45+(z-.45)*(1-.4*q/10.6)
            for y in (-1, 1): g.cyl((a, y*w(a), h(a, 0 if k % 2 else .9)), (b, y*w(b), h(b, .9 if k % 2 else 0)), .035, n=6, mat=c)
            for z in (0, .9): g.cyl((a, -w(a), h(a, z)), (a, w(a), h(a, z)), .03, n=6, mat=c)
        g.cbox((10.7, 0, .45), (.5, .6, .7), c)
    tip = (-3.6+10.7*math.cos(math.radians(17)), -.35, 2.9+10.7*math.sin(math.radians(17))+.4)
    for y in (-.12, .12): g.cyl((tip[0], tip[1]+y, tip[2]), (tip[0], tip[1]+y, 3.2), .015, n=5, mat='wire'); g.cyl((-3.4, -.35+y, 4.4), (tip[0]-.2, tip[1]+y, tip[2]+.4), .014, n=5, mat='wire')
    g.cbox((tip[0], tip[1], 3.0), (.35, .4, .5), 'orange'); g.tube(bend([(tip[0], tip[1], 2.75), (tip[0], tip[1], 2.5), (tip[0]+.16, tip[1], 2.36), (tip[0]+.18, tip[1], 2.5)]), .05, 8, 'steel')
    g.cbox((-3.4, -.35, 3.6), (.6, 1.3, 1.6), c); lampset(g, 4.6, (-.9, .9), 1.4); g.cyl((2.1, 1.1, 3.5), (2.1, 1.1, 3.75), .1, n=12, mat='lampamber')
    for s in (-1, 1): g.box(-4.2, 4.4, s*1.255-.004, s*1.255+.004, 1.05, 1.25, 'hazard')
    g.rail([(-4.4, -1.4, 2.9), (-4.4, 1.4, 2.9), (-1.4, 1.4, 2.9)], .9, 1.2, 'gearyellow', 2)
    return g

def firetruck():
    g = Geo(); c = 'gearyellow'
    rbox(g, -2.3, 2.3, -.98, .98, .34, .80, c, .1); rbox(g, -2.2, .1, -.92, .92, .80, 1.32, c, .1); rbox(g, 1.45, 2.22, -.92, .92, .80, 1.08, c, .1); g.box(.1, 1.45, -.88, .88, .78, .82, 'nonskid')
    for x in (-1.45, 1.4):
        for s in (-1, 1): wheel(g, (x, s*.84, .42), .42, .30)
    seat(g, .55, .42, .82); seat(g, .55, -.42, .82); steer(g, 1.15, .42, 1.25)
    g.tube([(.15, -.85, .8), (.15, -.85, 1.95), (.15, .85, 1.95), (.15, .85, .8)], .04, 8, 'greydark'); g.cyl((.15, 0, 1.95), (.15, 0, 2.1), .08, n=12, mat='lampred'); g.cyl((1.9, 0, 1.08), (1.9, 0, 1.3), .07, n=10, mat='steel'); g.cyl((1.75, 0, 1.36), (2.45, 0, 1.42), .06, .045, n=10, mat='red')
    for s in (-1, 1): g.cyl((-1.1, s*.70, 1.05), (-1.1, s*.95, 1.05), .33, n=20, mat='red'); g.box(-2.1, 2.1, s*.984-.004, s*.984+.004, .42, .52, 'tape')
    for k in range(3): g.cyl((-1.9+.3*k, 0, 1.32), (-1.9+.3*k, 0, 1.62), .11, n=12, mat='red')
    lampset(g, 2.3, (-.65, .65), .62); return g

def forklift():
    g = Geo(); c = 'gearyellow'
    rbox(g, -1.2, .7, -.6, .6, .3, 1.0, c, .1); rbox(g, -1.3, -.6, -.6, .6, 1.0, 1.3, c, .08); seat(g, -.25, 0, 1.0); steer(g, .35, 0, 1.35)
    for x, r in ((-.8, .32), (.6, .38)):
        for s in (-1, 1): wheel(g, (x, s*.62, r), r, .24)
    for x, y in ((-.7, .5), (-.7, -.5), (.55, .5), (.55, -.5)): g.cyl((x, y, 1.0), (x*.8, y, 2.15), .035, n=8, mat='greydark')
    g.box(-.62, .5, -.54, .54, 2.13, 2.2, 'greydark')
    for y in (-.3, .3): g.box(.92, 1.04, y-.05, y+.05, .1, 2.3, 'greydark'); g.box(1.06, 2.2, y-.06, y+.06, .10, .15, 'steel')
    g.box(1.03, 1.08, -.5, .5, .1, .9, 'greydark'); return g

def skid(load='bomb'):
    """munitions skid"""
    g = Geo(); c = 'gearyellow'
    for y in (-.38, .38): g.box(-1.2, 1.2, y-.05, y+.05, .30, .40, c)
    for x in (-1.0, 0, 1.0): g.box(x-.05, x+.05, -.42, .42, .28, .40, c)
    for x in (-.95, .95):
        for y in (-.48, .48): wheel(g, (x, y, .16), .16, .1)
    g.tube([(1.2, -.3, .36), (1.75, 0, .5), (2.1, 0, .95)], .03, 7, c); g.tube([(1.2, .3, .36), (1.75, 0, .5)], .03, 7, c); g.cyl((2.1, -.2, .95), (2.1, .2, .95), .025, n=7, mat='greydark')
    if load == 'bomb': [bomb(g, (0, y, .60), 2.9, .185) for y in (-.24, .24)]
    elif load == 'missile': [missile(g, (0, y, .52), 3.66, .09, .18) for y in (-.3, .3)]
    return g

def dolly():
    """low spotting dolly"""
    g = Geo(); c = 'gearyellow'
    g.prism([(-1.7, -1.0), (1.2, -1.0), (2.2, -.35), (2.2, .35), (1.2, 1.0), (-1.7, 1.0)], .14, .48, c); g.prism([(-1.5, -.8), (.9, -.8), (.9, .8), (-1.5, .8)], .48, .62, c, top='nonskid')
    for s in (-1, 1): wheel(g, (-1.1, s*1.12, .28), .28, .22); wheel(g, (.9, s*1.08, .28), .28, .22)
    for k in range(4): g.box(-1.3+.35*k, -1.1+.35*k, -.5, .5, .621, .626, 'greydark')
    g.cyl((2.2, 0, .3), (2.9, 0, .3), .06, n=8, mat='steel'); g.cyl((2.9, -.3, .3), (2.9, .3, .3), .04, n=8, mat='steel'); return g

def towbar():
    g = Geo(); g.cyl((0, 0, .28), (4.4, 0, .34), .055, n=10, mat='gearyellow'); g.cyl((0, -.28, .28), (0, .28, .28), .04, n=8, mat='steel'); wheel(g, (.9, .16, .16), .16, .08); wheel(g, (.9, -.16, .16), .16, .08); g.cyl((.9, -.2, .16), (.9, .2, .16), .03, n=8, mat='steel'); g.cyl((4.4, 0, .34), (4.65, 0, .34), .09, n=12, mat='steel'); return g

def hose(L=22, seed=0):
    """fuel hose snaking over the deck"""
    r = random.Random(seed); a, b, c = r.uniform(.5, 1.4), r.uniform(.2, .5), r.uniform(0, 6); g = Geo()
    g.tube([(L*k/60, a*math.sin(k*.11+c)+b*math.sin(k*.29), .055) for k in range(61)], .052, 9, 'rubber'); g.cyl((L, a*math.sin(6.6+c)+b*math.sin(17.4), .06), (L+.35, a*math.sin(6.6+c)+b*math.sin(17.4), .1), .075, n=12, mat='steel'); return g

def cable(L=16, seed=1):
    r = random.Random(seed); c = r.uniform(0, 6); g = Geo(); g.tube([(L*k/50, .8*math.sin(k*.13+c)+.25*math.sin(k*.41), .02) for k in range(51)], .017, 6, 'rubber'); return g

def chainpile(seed=0):
    r = random.Random(seed); g = Geo(); p = (0, 0, .03)
    for k in range(16):
        q = (r.uniform(-.45, .45), r.uniform(-.3, .3), .03+.012*k*(k % 3)/2); chain(g, p, q, 0); p = q
    return g

def chock():
    g = Geo()
    for x in (-.32, .32): g.prism([(x-.09, -.28), (x+.09, -.28), (x+.09, .28), (x-.09, .28)], 0, .16, 'gearyellow', poly1=[(x-.04, -.28), (x+.04, -.28), (x+.04, .28), (x-.04, .28)])
    for y in (-.3, .3): g.cyl((-.42, y, .08), (.42, y, .08), .02, n=6, mat='steel')
    return g

def bottle():
    """wheeled fire bottle"""
    g = Geo(); g.cyl((0, 0, .32), (0, 0, 1.25), .17, n=18, mat='red'); g.ball((0, 0, 1.25), .17, 16, 'red', 0); g.cyl((0, 0, 1.4), (0, 0, 1.55), .04, n=8, mat='steel'); [wheel(g, (0, s*.26, .2), .2, .07) for s in (-1, 1)]; g.tube([(-.12, -.14, .3), (-.3, -.14, 1.2), (-.3, .14, 1.2), (-.12, .14, .3)], .018, 6, 'greydark'); g.tube(bend([(.05, 0, 1.5), (.3, .1, 1.1), (.24, .16, .6), (.2, 0, .9)]), .02, 8, 'rubber'); return g

def nitro():
    """servicing cart"""
    g = Geo(); rbox(g, -.9, .9, -.55, .55, .35, 1.05, 'gearyellow', .06); [wheel(g, (x, s*.6, .2), .2, .1) for x in (-.6, .6) for s in (-1, 1)]; [g.cyl((-.8, -.35+.23*k, 1.17), (.8, -.35+.23*k, 1.17), .11, n=14, mat='green') for k in range(4)]; g.cbox((.91, 0, .8), (.03, .7, .35), 'greydark'); [g.cyl((.92, -.22+.15*k, .85), (.94, -.22+.15*k, .85), .05, n=12, mat='white') for k in range(4)]; g.tube([(.9, 0, .5), (1.5, 0, .3), (1.8, 0, .8)], .025, 6, 'greydark'); return g
