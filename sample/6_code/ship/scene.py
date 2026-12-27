"""Assembles the ship, air wing, crew, vehicles, lights and sky, and saves carrier.blend.
python 6_code/ship/scene.py                build and save
from scene import *                                     everything the film and the exporter need"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE, MAC; from computer import needs, use_card; needs('blender')          # HERE: the project folder
import bpy, sys, os, math, random, time

import numpy as np
from mathutils import Vector, Matrix
import layout as L
import fleet
from layout import DZ, CATS, ELEV, ISLAND, TOWER, JBDW, jbd_frames, land, edge
import materials, hull, island, hornet, support, crew, gear, motion
from meshkit import Geo
rad = math.radians
SUN = (-0.484074, 0.83844, 0.25038); SUN_E = (111.523, 82.446, 48.9129); K = .034              # sun direction and irradiance from sky_bake.py; K brings the scene to camera range

def coll(n):
    c = bpy.data.collections.get(n)
    if not c: c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c)
    return c
def link(name, me, c, loc=(0, 0, 0), rz=0., color=None, sc=1.):
    o = bpy.data.objects.new(name, me); coll(c).objects.link(o); o.location = loc; o.rotation_euler = (0, 0, rz); o.scale = (sc,)*3
    if color: o.color = (*color, 1)
    return o
def cat(i, s, t=0.):
    """point s metres ahead of a catapult's aft end, t metres to port; and the catapult's heading"""
    a, b = CATS[i]; d = math.dist(a, b); u = ((a[0]-b[0])/d, (a[1]-b[1])/d); return (b[0]+u[0]*s-u[1]*t, b[1]+u[1]*s+u[0]*t), math.atan2(u[1], u[0])

# ------------------------------------------------------------------ ship
def ship():
    c = coll('Ship'); M = {}
    def put(n, g, **k):
        if g.piv:
            for q, o in g.rig(n, c, **k).items(): M[n+('_'+q if q else '')] = o
        else: M[n] = g.obj(n, c, **k)
        return M[n]
    for n, f in (('Hull', hull.build_hull), ('Hangar', hull.build_hangar), ('Deck', hull.deck_plate), ('Catwalks', hull.build_catwalks), ('Bow', hull.build_bow), ('HullFittings', hull.build_hull_fittings), ('Stern', hull.build_stern),
                 ('Weapons', hull.build_weapons), ('DeckGear', hull.build_deck_gear), ('Island', island.build_island), ('Mast', island.build_mast), ('AftTower', island.build_tower)): put(n, f())
    for i in range(4): g, o = hull.build_elevator(i); put('Elevator%d' % (i+1), g, origin=o)
    M['Elevator4'].location.z -= DZ-L.HANGAR[0]-.05                                                  # lowered to the hangar
    put('SPS48', island.build_sps48()).location = (ISLAND[0]+5.4, ISLAND[1]-.4, DZ+island.TOP+2.4); put('SPS49', island.build_sps49()).location = (TOWER[0], TOWER[1]-.5, DZ+14.8)
    put('Flag', island.flag_mesh()).location = (ISLAND[0]-6.3, ISLAND[1]-.2, DZ+island.TOP+20.6)
    for i, ((x, y), h) in enumerate(jbd_frames()): o = put('JBD%d' % (i+1), hull.build_jbd(0, JBDW[i])); o.location = (x, y, DZ); o.rotation_euler = (0, rad(48) if i in (1, 3) else 0, h)
    for i in range(4): p, h = cat(i, 1.0); o = put('Shuttle%d' % (i+1), hull.build_shuttle()); o.location = (*p, DZ); o.rotation_euler.z = h
    g = Geo(); r = .118
    for x, y in L.padeyes(): g.decal([(x-r, y-r, DZ+.004), (x+r, y-r, DZ+.004), (x+r, y+r, DZ+.004), (x-r, y+r, DZ+.004)], L.DECAL['padeye'])
    put('Padeyes', g, sharp=None); return M

# ------------------------------------------------------------------ air wing: x, y, heading, options
def foot(x, y, h, wide=False, m=0.):
    """convex outlines of a jet seen from above, for the clearance check"""
    c, s = math.cos(rad(h)), math.sin(rad(h)); W = (6.9 if wide else 4.85)+m; T = 3.6+m; P = [[(10+m, -.5-m), (10+m, .5+m), (1.8, 1.6+m), (1.8, -1.6-m)], [(1.8, -1.6-m), (1.8, 1.6+m), (-1.2, W), (-3.6, W), (-3.6, -W), (-1.2, -W)], [(-3.6, -1.7-m), (-3.6, 1.7+m), (-7.4, T), (-8.6-m, T), (-8.6-m, -T), (-7.4, -T)]]
    return [[(x+c*a-s*b, y+s*a+c*b) for a, b in q] for q in P]
def hit(A, B):
    for p, q in ((A, B), (B, A)):
        for (x0, y0), (x1, y1) in zip(p, p[1:]+p[:1]):
            n = (y1-y0, x0-x1); a = [n[0]*x+n[1]*y for x, y in p]; b = [n[0]*x+n[1]*y for x, y in q]
            if max(a) < min(b) or max(b) < min(a): return False
    return True
def row(x, n, f):
    """park n jets side by side, each as close to the last as the margin allows"""
    out = []
    while len(out) < n:
        p = f(x)
        if not any(hit(a, b) for q in out[-2:] for a in foot(*p, m=.45) for b in foot(*q)): out.append(p)
        x -= .25
    return out
PARK = row(148.5, 6, lambda x: (x, edge(-1, x)+(5. if x > 100 else 6.), 35)) + row(61, 6, lambda x: (x, edge(-1, x)+7., 62)) + row(-96.5, 5, lambda x: (x, edge(-1, x)+(7. if x > -133 else 5.8), 80 if x > -133 else 62)) + row(-97, 4, lambda x: (x, 33.2+.02*(x+97), 268+.2*(x+97))) + [(22, -8., 14), (-1.5, -11.5, 8)]
def clearance():
    F = [foot(*p[:3]) for p in PARK]
    for i in range(len(F)):
        for j in range(i): assert not any(hit(a, b) for a in F[i] for b in F[j]), ('parked jets touch', PARK[i], PARK[j])
        for poly in F[i]:
            for x, y in poly:
                s = (x-L.LAND0[0])*L.LDIR[0]+(y-L.LAND0[1])*L.LDIR[1]; t = -(x-L.LAND0[0])*L.LDIR[1]+(y-L.LAND0[1])*L.LDIR[0]
                assert not (0 < s < 244 and abs(t) < L.LAND_W+.5), ('jet inside the landing area', PARK[i], round(t, 1))
TBAR = 5.265                                                                            # the end of the launch bar, ahead of the jet's origin
def airwing():
    clearance(); A = {}; r = random.Random(21); c = coll('Aircraft'); squad = [('1', 'badge1', 'acgrey'), ('2', 'badge2', 'acgrey'), ('3', 'badge3', 'acgrey')]
    for i, (x, y, h) in enumerate(PARK):
        q, badge, tail = squad[i % 3]; num = i // 3; cag = num == 0 and i < 3
        g = hornet.f18(folded=True, chains=True, modex=q+'%02d' % num, badge=badge, tail=('red', 'greydark', 'green')[i % 3] if cag else tail, stores=(1, 0, 2, 1)[i % 4], crew=False, canopy=-38 if i in (9, 14, 21) else 0, stab=-13, flap=r.choice((0, 0, 30)), ladder=i in (9, 14))
        o = g.obj('F18_%s%02d' % (q, num), c); o.location = (x, y, DZ); o.rotation_euler.z = rad(h+r.uniform(-1.5, 1.5))
    # moving jets: the one on catapult 2, the next in line behind its deflector, one on catapult 4, three in the air
    def rigjet(n, i, s, **k):
        p, h = cat(i, s); R = hornet.f18(folded=False, crew=True, **k).rig(n, c); R[None].location = (*p, DZ); R[None].rotation_euler.z = h; A[n] = R
    rigjet('Launch', 1, 1.0-TBAR, fine=True, flap=0, stores=2, modex='301', badge='badge3', hot=True); rigjet('Next', 1, -35.5, stores=1, modex='107', badge='badge1'); rigjet('Cat4', 3, 1.0-TBAR, bar=0, flap=30, stores=2, modex='204', badge='badge2')
    for k in range(3): A['Fly%d' % k] = hornet.f18(fine=k == 0, folded=False, gear=False, crew=True, hot=k == 0, stores=1, modex=('100', '102', '105')[k], badge='badge1', tail='red' if k == 0 else 'acgrey').rig('Fly%d' % k, c); A['Fly%d' % k][None].location = (-600, 40*k, 220)
    g = hornet.f18(folded=True, chains=False, modex='211', badge='badge2', crew=False).obj('F18_211', c); g.location = (-113.3, 31.0, L.HANGAR[0]+.05); g.rotation_euler.z = rad(270)
    for k, (x, y, h) in enumerate(((-46, -14.8, 4), (-65.5, -16.0, 4))): o = support.e2d(folded=True, fine=True, spin=40*k, door=(0, 122)[k]).obj('E2D_%d' % k, c); o.location = (x, y, DZ); o.rotation_euler.z = rad(h)
    o = support.mh60(folded=True, fine=True).obj('MH60_parked', c); o.location = (-84.5, -19.0, DZ); o.rotation_euler.z = rad(6)
    A['Helo'] = support.mh60(fine=True).rig('Helo', c); A['Helo'][None].location = (-120, 130, 42); return A

# ------------------------------------------------------------------ crew
JERSEY = {'yellow': (.80, .44, .012), 'green': (.018, .19, .060), 'red': (.46, .016, .014), 'purple': (.13, .030, .23), 'blue': (.016, .070, .33), 'brown': (.115, .047, .016), 'white': (.60, .60, .57)}
JOB = {'yellow': 'director', 'green': 'mechanic', 'red': 'ordnance', 'purple': 'fuel', 'blue': 'chains', 'brown': 'captain', 'white': 'safety'}
def people():
    """who stands where, facing where, doing what"""
    P = []; add = lambda x, y, h, pose, col, tag='', job=None, who=None: P.append((x, y, h, pose, col, tag, job or JOB[col], who)); r = random.Random(5)
    def at(i, s, t, dh, pose, col, tag='', job=None, who=None): p, h = cat(i, s, t); add(*p, math.degrees(h)+dh, pose, col, tag, job, who)
    for i in (1, 3):                                                                     # catapult crews
        g = 1 if i == 1 else -1; at(i, 9.5, -8.2*g, 128*g, 'stand', 'yellow', 'shooter%d' % i, 'shooter', 0 if i == 1 else 7); at(i, 13.5, -7.4*g, 135*g, 'ahead_a', 'yellow', '', None, 1 if i == 1 else 4)
        at(i, .65, .75, -40, 'kneel_low', 'green', '', 'hookup', 7); at(i, -1.6, -.75, 40, 'kneel_low', 'green', '', 'holdback', 2)
        at(i, -13, 9.2, 0, 'stand', 'white', '', 'checker', 3); at(i, -13, -9.2, 0, 'stand', 'white', '', 'checker', 4); at(i, 3.6, 8.0, -112, 'kneel', 'green', '', 'topside', 6); at(i, -15.5, 10.5, -60, 'stand', 'green', '', 'topside'); at(i, -1.0, 11.6, -80, 'arms_crossed', 'red', '', 'crash', 5); at(i, -2.4, 12.6, -20, 'stand', 'red', '', 'crash', 0)
    at(1, -24.5, 6.0, 190, 'ahead_b', 'yellow'); at(1, -30, 9.0, -60, 'stand', 'brown'); at(1, -33, -8.5, 70, 'hold', 'green', '', 'topside'); at(1, -39, 8.4, -40, 'crouch', 'white', '', 'checker')
    for i, (x, y, h) in enumerate(PARK):                                                 # plane captains, chain gangs, fuel and ordnance teams
        c, s = math.cos(rad(h)), math.sin(rad(h)); loc = lambda a, b, dh, pose, col: add(x+c*a-s*b, y+s*a+c*b, h+dh, pose, col)
        k = i % 5
        if k in (0, 3): loc(11.4, 1.2, 175, r.choice(('hips', 'stand', 'arms_crossed')), 'brown')
        if k == 1: loc(6.6, 1.5, 200, 'crouch', 'blue'); loc(7.4, 2.2, 215, 'stand', 'blue')
        if k == 2: loc(3.2, -2.4, 100, 'kneel', 'purple'); loc(4.4, -3.1, 120, 'hips', 'purple')
        if k == 4: loc(1.0, 5.2, -110, 'carry', 'red'); loc(2.4, 5.8, -120, 'push', 'red'); loc(3.4, 4.9, -150, 'stand', 'red')
    for x, y, h, pose, col in ((-36, -13, 170, 'stand', 'yellow'), (-36.8, -14.4, 60, 'hips', 'yellow'), (-35.4, -14.8, 110, 'arms_crossed', 'white'), (-55, -21.4, 80, 'stand', 'green'), (-56.4, -21.2, 100, 'arms_crossed', 'green'), (-58.2, -21.6, 85, 'hips', 'brown'), (-60, -21.2, 95, 'stand', 'blue'), (-61.3, -21.7, 60, 'point', 'white'),
                               (-73, -10.8, 20, 'push', 'red'), (-73.2, -9.6, 20, 'push', 'red'), (-70.0, -8.8, 30, 'stand', 'red'), (30, -16.5, 20, 'ahead_b', 'yellow'), (33.4, -10.2, 190, 'stand', 'brown'), (8, -15.5, 190, 'hips', 'white'), (61.0, 20.0, 330, 'arms_crossed', 'green'), (62.6, 21.0, 300, 'stand', 'green'), (64.0, 20.2, 270, 'hips', 'blue'),
                               (-131.5, 25.4, 200, 'stand', 'white'), (-130.4, 26.4, 190, 'hold', 'white'), (-132.6, 26.6, 185, 'stand', 'white'), (-133.6, 25.6, 180, 'arms_crossed', 'white'), (-134.4, 26.8, 200, 'hips', 'white'), (-114.6, 37.6, 80, 'stand', 'blue'), (-109, 37.2, 100, 'stand', 'yellow'), (-106.2, 26.8, 220, 'hold', 'blue')): add(x, y, h, pose, col)
    for x, y, h, pose, col, tag in ((12.3, -.6, 0, 'hold', 'blue', 'nav'), (14.9, -2.6, -20, 'stand', 'white', 'nav'), (14.7, 1.5, 35, 'arms_crossed', 'blue', 'nav'), (14.8, .6, 20, 'hips', 'blue', 'flag'), (14.6, -2.3, 0, 'stand', 'white', 'flag'), (-6.2, 6.9, 90, 'stand', 'yellow', 'pri'), (-8.6, 6.8, 95, 'hold', 'yellow', 'pri')): add(L.ISLAND[0]+x, L.ISLAND[1]+y, h, pose, col, tag)      # watch on the bridge, air boss
    P[24] = (157.36, -3.94, *P[24][2:])                                       # beside the jet that leaves catapult 2, not in front of it
    P[:] = [(*q[:6], 'lso' if q[4] == 'white' and q[0] < -125 else 'elevator' if q[4] == 'blue' and q[1] > 26 and q[0] < -100 else q[6], q[7]) for q in P]
    for w, v, run, col, job, arms in WALK: add(*w[0], math.degrees(math.atan2(w[1][1]-w[0][1], w[1][0]-w[0][0])), 'stand', col, 'walk', job)
    return P
# people under way: path on the deck, metres a second (0 = as fast as that walk goes), running, colour, job, what the arms do
WALK = [(((34., 21.), (52., 17.5), (66., 16.6)), 1.35, False, 'blue', 'chains', 'shoulder'), (((58., 24.5), (47., 17.), (30., 12.)), 1.25, False, 'purple', 'fuel', None), (((46., 26.), (62., 24.5), (82., 22.5)), 2.6, True, 'green', 'topside', None), (((26., -15.5), (52., -13.2), (74., -12.8)), 1.3, False, 'brown', 'captain', None), (((46., -14.4), (20., -16.4), (-4., -17.)), 1.4, False, 'red', 'ordnance', None),
        (((-20., -4.), (8., -3.5), (30., -5.)), 1.35, False, 'yellow', 'director', None), (((-30., 2.), (-52., -4.), (-70., -5.)), 1.3, False, 'blue', 'tractor', None), (((-28., -11.6), (-50., -9.8), (-64., -7.5)), 1.4, False, 'green', 'mechanic', None), (((-90., -11.), (-70., -7.), (-44., -9.6)), 1.3, False, 'white', 'safety', None), (((98., -7.6), (88., -8.8), (62., -14.)), 1.35, False, 'blue', 'chains', 'shoulder')]
_BODY = {}
def body(q, detail):
    """one person dressed for the job, the same clothes at every level of detail"""
    k = (q['i'], detail)
    if k not in _BODY: _BODY[k] = crew.outfit(q['who'], detail, q['job'], q['i'])
    return _BODY[k]
def shape(b, X, h, t, seed, gust=1.):
    """skinned and wind-blown vertices of one person; the wind comes over the bow"""
    R, P = crew.fk(X, b['J']); return crew.deform(b, R[0], P[0], t, (-math.cos(h), math.sin(h), 0.), gust, seed)
def cast():
    """everybody on board: index, body type, place, heading, pose, colour, tag"""
    r = random.Random(9); return [dict(i=i, who=(lambda k: k if who is None else who)(r.randrange(8)), job=job, x=x, y=y, z=(L.HANGAR[0]+.05 if -123 < x < -103 and y > 24.5 else DZ-.15 if x < -125 and y > 23 else DZ+{'nav': 14.2, 'flag': 11.3, 'pri': 11.3}.get(tag, 0))-.001, h=rad(h+r.uniform(-8, 8)), pose=pose, col=col, tag=tag, sc=(lambda k: 1. if tag == 'walk' else k)(r.uniform(.96, 1.05))) for i, (x, y, h, pose, col, tag, job, who) in enumerate(people())]
def crews(detail=0):
    c = coll('Crew'); out = {}; n = 0
    for q in cast():
        b = body(q, detail); t = q['i']*7.3; X = motion.alive(motion.as_vec(q['pose']).copy(), t, q['i'], .6); X = X if q['pose'] == 'sit' else crew.settle(X, b['J']); me = crew.to_mesh('Crew_%03d' % q['i'], b, shape(b, X, q['h'], t, q['i'])); n += len(b['F'])
        o = link('Crew_%03d_%s' % (q['i'], q['col']), me, 'Crew', (q['x'], q['y'], q['z']), q['h'], None, q['sc']); o.color = (*JERSEY[q['col']], crew.TONES[q['who']]); out[q['tag'] or q['i']] = o
    for n_, R, X0, s_, z_, ys in [(q, None, 10, 4.98, 2.40, (0,)) for q in ('Launch', 'Next', 'Cat4', 'Fly0', 'Fly1', 'Fly2')]+[('Helo', None, support.SX, 2.0, 1.08, (.52, -.52))]:
        root = bpy.data.objects.get(n_)
        for k, y in enumerate(ys if root else ()): b, v = crew.pilot(.25*(-1)**k, 0., k*3.); o = link('Pilot_%s%d' % (n_, k), crew.to_mesh('Pilot_%s%d' % (n_, k), b, v), 'Crew', (X0-s_, y, z_)); o.parent = root; o.color = (.1, .1, .1, crew.TONES[(k+len(n_)) % 8]); out['pilot_%s%d' % (n_, k)] = o
    print('crew', len(out), 'triangles', n); return out

# ------------------------------------------------------------------ vehicles, weapons, hoses, chains
def yellow_gear():
    c = coll('Gear'); lib = {}; r = random.Random(3)
    def put(kind, x, y, h=0, z=DZ, *a):
        k = (kind, *a)
        if k not in lib: g = getattr(gear, kind)(*a); g.piv = {}; g.p = [None]*len(g.p); o = g.obj(kind, c); lib[k] = o.data
        else: o = link(kind, lib[k], 'Gear')
        o.location = (x, y, z-.001); o.rotation_euler.z = rad(h); return o
    put('crane', -35.2, -30, 88); put('firetruck', -37.8, -20.6, 60)
    for x, y, h, huff in ((-33, -15.6, 10, False), (-107.8, -13.1, 142, True), (31.5, -13.2, 20, False), (9.6, -17.4, 100, True), (-79.5, -10.6, 170, False), (-90.6, -18.2, 60, False), (-104, 21.8, 185, False), (-57, 28.6, 180, True), (76, -26, 95, False), (60.4, -16.6, 40, False), (-144.5, -18.7, 155, False)): put('tractor', x, y, h, DZ, huff)
    put('forklift', -71.5, -25.5, 120)
    for x, y, h, load in ((-70.6, -10.0, 20, 'bomb'), (-67.0, -9.0, 24, 'bomb'), (-74.8, -22.6, 95, 'missile'), (-77.0, -22.4, 92, 'bomb'), (-40.4, -36.2, 5, 'bomb'), (-45, -38.2, 0, 'missile'), (54.5, -20.4, 70, 'missile'), (43, -19.0, 60, 'bomb'), (8.6, -20.8, 64, 'bomb'), (-124, -18.4, 85, 'missile'), (-92.6, 21.6, 268, 'bomb'), (65.8, 13.2, 10, None)): put('skid', x, y, h, DZ, load)
    for x, y, h in ((-52, -23.0, 0), (-64, -23.2, 5), (-114.7, -13.9, 30)): put('nitro', x, y, h)
    for i, (x, y, h) in enumerate(((23.1, -22.3, 80), (40.2, -23, 53), (-112.4, -20.9, 27), (-82.3, 23.2, 196), (121.6, -8.2, 9), (-7.1, -17.1, 74))): put('hose', x, y, h, DZ, 22, i)
    for i, (x, y, h) in enumerate(((47, -21, 40), (-101.4, -20.0, 38), (13, -14.5, 20), (-71.3, 24.1, 193), (98, -9.6, 15), (-60.5, -20.2, 200))): put('cable', x, y, h, DZ, 16, i+1)
    for i, (x, y) in enumerate(((66.4, -5.6), (30.4, -18.6), (-33.6, -17.6), (-93.4, 22.8), (-115.4, -19.6), (113, -8.4), (10.8, -12.2))): put('chainpile', x, y, 60*i, DZ, i % 3)
    for x, y in ((67.2, -6.0), (31.4, -19.2), (-34.6, -18.4), (-94.4, 23.0), (-116.0, -20.4)): put('chock', x, y, r.uniform(0, 180))
    for x, y in ((-48.6, -22.6), (-49.2, -22.7), (-49.9, -22.4)): put('bottle', x, y, 0)
    for x, y, h in ((-63.0, -8.2, 24), (17, -17.6, 70)): put('dolly', x, y, h)
    for x, y, h in ((35.6, -11.6, 200), (-83.6, -9.4, 170)): put('towbar', x, y, h)

# ------------------------------------------------------------------ sky, sun, render settings
def float_image(name, a, path=None):
    h, w = a.shape[:2]; im = bpy.data.images.get(name)
    if im and tuple(im.size) != (w, h): bpy.data.images.remove(im); im = None
    im = im or bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True); q = np.ones((h, w, 4), np.float32); q[..., :a.shape[2] if a.ndim > 2 else 3] = a if a.ndim > 2 else a[..., None]; im.pixels.foreach_set(q[::-1].ravel()); im.update()
    if path: im.filepath_raw = path; im.file_format = 'OPEN_EXR'; im.save()
    return im
def sky(pano=None):
    """cloudscape as environment light; below the horizon a cheap sea so that hull and wings get their bounce light"""
    f = HERE+'/7_textures/sky.exr'
    if pano:
        a = np.fromfile(pano, np.float32).reshape(1024, 2048, 3); up = a[:512]; el = (np.arange(512)+.5)/512*math.pi/2; F = .02+.98*(1-np.sin(np.maximum(el, .06)))**5; mir = up[::-1]; k = 41; blur = np.stack([np.apply_along_axis(lambda v: np.convolve(np.pad(v, k//2, mode='edge'), np.ones(k)/k, 'valid'), 0, mir[..., c]) for c in range(3)], -1)
        q = a[496:512].mean(0); j = np.arange(-160, 161); w = np.exp(-(j/62.)**2); q = np.stack([np.convolve(np.pad(q[:, c], 160, mode='wrap'), w/w.sum(), 'valid') for c in range(3)], -1)[::8]; float_image('horizon', np.broadcast_to(q, (128, 256, 3)), HERE+'/7_textures/horizon.exr')      # colour of far air by bearing
        a[512:] = np.minimum(blur, 60)*F[:, None, None]+np.array([.05, .24, .40], np.float32); im = float_image('sky', a, f)
    else: im = bpy.data.images.load(f, check_existing=True)
    im.colorspace_settings.name = 'Linear Rec.709'; sc = bpy.context.scene; w = bpy.data.worlds.get('World') or bpy.data.worlds.new('World'); sc.world = w; nt = w.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = im; b = nt.nodes.new('ShaderNodeBackground'); b.inputs[1].default_value = K; o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(e.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0])
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
    l = bpy.data.lights.new('Sun', 'SUN'); l.angle = rad(.545); m = max(SUN_E); l.color = tuple(x/m for x in SUN_E); l.energy = m*K; s = bpy.data.objects.new('Sun', l); coll('Lights').objects.link(s); s.rotation_euler = Vector(SUN).to_track_quat('Z', 'Y').to_euler(); return s
def few_compilers(n=4):
    """only on a Mac: motion-blur shaders need about 3 GB each to compile; Apple's compiler dies when Cycles sends 14 at once, so report fewer slots (this process only)"""
    if not MAC: return
    import ctypes as C, subprocess, tempfile
    try:
        f = tempfile.gettempdir()+'/few%d.dylib' % n
        if not os.path.exists(f): subprocess.run(['clang', '-O1', '-dynamiclib', '-x', 'c', '-', '-o', f], input=b'unsigned long few(void *a, void *b) { return %d; }' % n, check=True)
        o, M, F, V = C.CDLL('/usr/lib/libobjc.dylib'), C.CDLL('/System/Library/Frameworks/Metal.framework/Metal'), C.CDLL(f), C.c_void_p
        for q, r, a in ((M.MTLCreateSystemDefaultDevice, V, []), (o.object_getClass, V, [V]), (o.sel_registerName, V, [C.c_char_p]), (o.class_getInstanceMethod, V, [V, V]), (o.method_setImplementation, V, [V, V])): q.restype, q.argtypes = r, a
        o.method_setImplementation(o.class_getInstanceMethod(o.object_getClass(M.MTLCreateSystemDefaultDevice()), o.sel_registerName(b'maximumConcurrentCompilationTaskCount')), C.cast(F.few, V)); globals()['_few'] = F
    except Exception as e: print('shader compile limit not set:', e)

def settings(w=1920, h=804, spp=128):
    few_compilers()
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; print('Blender draws with', use_card(sc), flush=True); cy = sc.cycles; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .035; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 12; cy.volume_bounces = 4; cy.volume_biased = True; cy.volume_step_rate = 2.5; cy.sample_clamp_indirect = 6.; cy.sample_clamp_direct = 0.; cy.caustics_reflective = cy.caustics_refractive = False; cy.blur_glossy = .5
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = 5000; sc.view_settings.white_balance_tint = 6; sc.view_settings.exposure = .45; sc.render.fps = 24; sc.unit_settings.system = 'METRIC'
def camera():
    c = bpy.data.objects.get('Camera') or bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    if c.name not in bpy.context.scene.collection.all_objects: coll('Lights').objects.link(c)
    c.data.clip_start, c.data.clip_end = .05, 120000; c.data.sensor_width = 36; bpy.context.scene.camera = c; return c
def aim(c, a, b, lens=35, fstop=None, focus=None, roll=0.):
    c.location = a; q = (Vector(b)-Vector(a)).to_track_quat('-Z', 'Y'); c.rotation_euler = (q @ Matrix.Rotation(roll, 3, 'Z').to_quaternion()).to_euler(); c.data.lens = lens; c.data.dof.use_dof = bool(fstop)
    if fstop: c.data.dof.aperture_fstop = fstop; c.data.dof.focus_distance = focus or (Vector(b)-Vector(a)).length

FREE = ('Fly0', 'Fly1', 'Fly2', 'Helo')                                                  # these fly; everything else rides on the ship
def afloat():
    """hang the whole ship on one empty, so that it can pitch, heave and roll"""
    s = bpy.data.objects.new('Ship', None); bpy.context.scene.collection.objects.link(s); s.rotation_mode = 'QUATERNION'
    for o in bpy.data.objects:
        if o.parent is None and o is not s and o.name not in FREE and not o.name.startswith('Escort_'): o.parent = s
def build(pano=None):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.materials): bpy.data.materials.remove(m)
    t = time.time(); T = lambda n: print('%-9s %.1fs' % (n, time.time()-t)); materials.build(); support.materials_(); T('materials'); S = ship(); T('ship'); A = airwing(); T('aircraft'); C = crews(); T('crew'); yellow_gear(); T('gear'); fleet.build(coll('Escorts')); T('escorts'); afloat(); sky(pano); settings(); camera(); assert not plain(), plain(); return S, A, C
def plain():
    """materials nobody defined: a mesh that asks for an unknown name gets Blender's grey one"""
    return sorted({m.name for o in bpy.data.objects if o.type == 'MESH' for m in o.data.materials if m and len(m.node_tree.nodes) == 2 and any(q.type == 'BSDF_PRINCIPLED' and not q.inputs[0].is_linked and abs(q.inputs[0].default_value[0]-.8) < .01 and abs(q.inputs[0].default_value[1]-.8) < .01 for q in m.node_tree.nodes)})
def stats(): return sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; o = os.path.abspath(a[0] if a else HERE+'/8_work/carrier_new.blend'); build(); bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
    bpy.ops.wm.save_as_mainfile(filepath=o, compress=False, relative_remap=True); print('objects', len(bpy.data.objects), 'triangles shown', stats(), 'saved %s %.0f MB' % (o, os.path.getsize(o)/1e6))
