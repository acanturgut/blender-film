"""Plan of the island base: what stands where, the earth walls, and everything that moves by itself. Used by isle.py inside Blender.
Metres round the foot of the headquarters (TX, 0, TZ); x runs from the main gate in the west to the ammunition area in the east.
west gate - headquarters with yard in the middle - barracks NW - fuel farm NE - ammunition far E - motor pool S - three missile sites outside the fence W"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, random, numpy as np
from mathutils import Matrix, Vector
import mission as X, blaze, base, army_kit as A, army_truck as T, army_base as C
from mission import ss, W, TX, TZ
from meshkit import Geo
rad, deg = math.radians, math.degrees; GUNS = base.GUNS; D = bpy.data; R = random.Random(8); cs = lambda a: (math.cos(rad(a)), math.sin(rad(a)))
# name, middle x, y, length, width, direction, what it is made of ('' = beaten earth)
ROADS = [('Road0', -190, -52, 330, 11, -4, 'b_road'), ('Road1', -20, -62.5, 90, 11, 0, 'b_road'), ('Road2', 120, -58, 190, 9, 3, 'b_road'), ('Road3', -85, 60, 232, 7.5, 90, 'b_road'), ('Road4', 121, 44, 196, 7.5, 90, 'b_road'), ('Road5', 18, 144, 213, 7.5, 0, 'b_road'), ('Road6', 168, 112, 100, 7, 0, 'b_road'), ('Road7', 214, 114, 84, 7, 90, 'b_road'), ('Road8', 60, -88, 58, 8, 90, 'b_road'),
         ('Yard', -52, 0, 42, 122, 0, 'c_slab'), ('Around', 0, 0, 60, 76, 0, 'c_slab'), ('Farm', 71, 79, 60, 60, 0, 'c_slab'), ('Motor', 62, -150, 118, 66, 0, 'c_slab'), ('Helipad', -150, 20, 28, 28, 0, 'c_slab'), ('Parade', -128, 74, 52, 24, 0, 'c_slab'), ('Store', 166, 8, 70, 62, 90, 'c_slab'), ('Gate', -206, -47, 24, 20, 0, 'c_slab'), ('Depot', -50, 80, 40, 38, 0, 'c_slab'),
         ('Pad0', *GUNS[0], 30, 26, 0, 'c_slab'), ('Pad1', *GUNS[1], 26, 22, 0, 'c_slab'), ('Pad2', *GUNS[2], 26, 22, 0, 'c_slab'), ('Track0', -326, -80, 78, 8, 88, ''), ('Track1', -280, 20, 130, 7, 90, ''), ('Track2', -330, -158, 52, 7, 92, ''), ('Site0', -302, -104, 44, 52, 0, '')]
HOUSES = [('barrack', -106, 116, 34, 11, 90), ('barrack', -128, 116, 34, 11, 90), ('barrack', -150, 116, 34, 11, 90), ('barrack', -172, 116, 34, 11, 90), ('barrack', -132, 166, 46, 14, 0), ('barrack', -192, 62, 16, 8, 90), ('hall', 142, -148, 44, 24, 90), ('hall', 171, 8, 54, 26, -90), ('barrack', 30, 172, 38, 12, 0), ('barrack', -14, 172, 26, 10, 0), ('barrack', -170, -170, 24, 9, 0), ('pumphouse', 71, 40, 8, 5, 0)]
PAVED = [(x, y, l, w, a) for _, x, y, l, w, a, _ in ROADS]+[(x, y, l+1, w+1, a) for _, x, y, l, w, a in HOUSES]
BUNKERS = [(226, 88), (226, 114), (226, 140)]; FLAK = [(-101, -41.5), (-30, 119), (158, -88)]; NEST = (-146.5, -109.5)
arc = lambda x, y, r, a0, a1, n=20: [(x+r*math.cos(rad(a)), y+r*math.sin(rad(a))) for a in np.linspace(a0, a1, n)]
WALLS = [(arc(GUNS[0][0]+12, GUNS[0][1]+4, 38, -128, 52), 2.6), (arc(*GUNS[1], 22, -60, 215), 2.4), (arc(*GUNS[2], 22, -150, 60), 2.4), ([(204, 101), (246, 101)], 2.8), ([(204, 127), (246, 127)], 2.8), ([(204, 154), (246, 154)], 2.6), ([(204, 74), (246, 74)], 2.6), ([(-74, 62), (-74, 101), (-28, 101)], 1.5)]
def far_(x, y, P):
    """metres to a line of points"""
    d = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx_, by) in zip(P, P[1:]): ux, uy = bx_-ax, by-ay; t = (((x-ax)*ux+(y-ay)*uy)/(ux*ux+uy*uy)).clip(0, 1); d = np.minimum(d, np.hypot(x-ax-t*ux, y-ay-t*uy))
    return d
def rise(x, y):
    """earth walls round the missile sites and stores, soil over the bunkers"""
    z = np.zeros(np.shape(x)); w = .22*np.sin(x*.55+1.7*np.sin(y*.31))*np.sin(y*.47)
    for P, h in WALLS: d = far_(x, y, P)+w; z = np.maximum(z, h*ss(1.7*h+.5, .45, d)**.85)
    for bx0, by in BUNKERS: u, v = x-bx0, np.abs(y-by); z = np.maximum(z, np.where(u > .35, 4.9*ss(10.5, 3.6, v+w)*ss(22.5, 14.5, u+w), 0.))
    return z
def put(name, f, x, y, rz=0., up=.08, rig=False, **k):
    g = Geo(); f(g, **k); d = __import__('army_tank').rigged(g, name) if rig else {None: g.obj(name)}; o = d[None]
    if o is None: o = D.objects.new(name, None); bpy.context.scene.collection.objects.link(o); [setattr(q, 'parent', o) for q in d.values() if q and hasattr(q, 'parent') and q.parent is None]; d[None] = o
    o.location = (TX+x, y, TZ+up); o.rotation_euler = (0, 0, rad(rz)); return d
def twin(name, d, x, y, rz=0., z=.08):
    """another one of the same kind: shares its mesh"""
    o = d[None].copy(); o.name = name; bpy.context.scene.collection.objects.link(o); o.location = (TX+x, y, TZ+z); o.rotation_euler = (0, 0, rad(rz)); return o
def slab_():
    """concrete plates: joints, tar, patches, tyre marks, oil"""
    from materials import new
    if 'c_slab' in D.materials: return
    m, n = new('c_slab'); P = n('ShaderNodeNewGeometry').node.outputs['Position']; q = n('ShaderNodeSeparateXYZ', P).node.outputs; big, mid, fine = n.noise(.10, P, 7., .66), n.noise(1.1, P, 7., .68), n.noise(26., P, 4., .72); cell = n('ShaderNodeSeparateColor', n('ShaderNodeTexWhiteNoise', n('ShaderNodeCombineXYZ', n.f('FLOOR', n.mul(q[0], 1/5.)), n.f('FLOOR', n.mul(q[1], 1/5.)), 0.), out=1)); k = n.add(n.lerp(big, .66, 1.18), n.f('MULTIPLY_ADD', cell, .22, -.11)); c = n.mix(1., (.335, .318, .285), n('ShaderNodeCombineColor', k, k, k), 'MULTIPLY'); c = n.mix(n.ss(fine, .60, .78, 0., .35), c, (.47, .44, .39))
    j = lambda a: n.f('ABSOLUTE', n.f('SUBTRACT', n.f('FRACT', n.add(n.mul(a, 1/5.), n.mul(mid, .006))), .5)); jt = n.ss(n.f('MAXIMUM', j(q[0]), j(q[1])), .4945, .4975); c = n.mix(n.mul(jt, .85), c, (.030, .028, .026)); weed = n.mul(n.ss(n.f('MAXIMUM', j(q[0]), j(q[1])), .486, .497), n.ss(n.noise(.5, P, 5., .7), .55, .64)); c = n.mix(n.mul(weed, .8), c, (.085, .090, .036))
    ck = n('ShaderNodeTexVoronoi', n('ShaderNodeVectorMath', P, n.v('SCALE', n('ShaderNodeTexNoise', P, Scale=.7, Detail=6., out=1), None)), Scale=.24, feature='DISTANCE_TO_EDGE'); cr = n.mul(n.ss(ck, .007, .0), n.ss(big, .45, .56)); c = n.mix(n.mul(cr, .85), c, (.035, .032, .028)); oil = n.mul(n.ss(n.noise(.42, P, 5., .6), .62, .72), n.ss(mid, .40, .60)); c = n.mix(n.mul(oil, .72), c, (.045, .040, .034)); dust = n.ss(n.noise(.16, P, 8., .7), .50, .66, 0., .75); c = n.mix(dust, c, n.mix(mid, (.24, .185, .125), (.36, .29, .20)))
    return n.end(n.bsdf(Base_Color=c, Roughness=n.lerp(oil, n.lerp(dust, .82, .96), .38) if False else n.lerp(oil, .88, .42), Normal=n('ShaderNodeBump', .55, .012, Height=n.add(n.add(n.mul(fine, .4), n.mul(mid, .6)), n.add(n.mul(jt, -1.6), n.mul(cr, -1.2))))))
def build(tank=None, flak=None, jeep=None):
    """builds everything that stands or drives on the base -> what moves"""
    base.materials_(); C.paints(); slab_(); B = dict(wreck=base.Wreck())
    for i, (nm, x, y, l, w, a, mat) in enumerate(ROADS):
        if mat: base.slab(nm, x, y, l, w, a, mat, .035+.0045*i if mat == 'c_slab' else .10-.006*i)
    kinds = {}
    for i, (k, x, y, l, w, a) in enumerate(HOUSES):
        if k == 'barrack': key = (k, l, w); kinds[key] = kinds.get(key) or put('House%d' % i, C.barrack, x, y, a, 0., l=float(l), w=float(w), seed=i, wall=('c_white', 'c_wall')[i % 2]); kinds[key][None].location.x == TX+x or twin('House%d' % i, kinds[key], x, y, a+180*(i % 2), 0.)
        elif k == 'hall': put('House%d' % i, C.hall, x, y, a, 0., l=float(l), w=float(w), seed=i)
        else: put('House%d' % i, C.pumphouse, x, y, a, .1)
    # --- the three missile sites: launcher, reload lorry; the first one with radar, command cabin under its net, generator, cables
    B['guns'] = [T.join(put('Gun%d' % i, T.launcher, x, y, 0., .10, True, num=('n214', 'n341', 'n052')[i], seed=i+1)) for i, (x, y) in enumerate(GUNS)]; l_ = put('Reload', T.loader, GUNS[0][0]+15, GUNS[0][1]-17, 168, .05); twin('Reload1', l_, GUNS[1][0]+14, GUNS[1][1]+4, 95, .02); twin('Reload2', l_, GUNS[2][0]+15, GUNS[2][1]+2, 80, .02)
    gx, gy = GUNS[0]; B['radar'] = put('Radar', T.radar, gx+19, gy+31, 150, .03, True); put('Cabin', T.cabin, gx+34, gy+12, 262, .0); put('Net', C.net, gx+34, gy+12, 262, 0., l=9.5, w=7., h=3.5); put('Generator', T.genset, gx+32, gy-2, 200, 0.)
    def wires(g): [C.cable(g, [(a_+(b_-a_)*t+1.3*math.sin(5*t+k), c_+(d_-c_)*t+1.1*math.sin(4*t+2*k)) for t in np.linspace(0, 1, 26)], r_, m_, k) for k, (a_, c_, b_, d_, r_, m_) in enumerate(((31, 15.5, 1.8, 3., .028, 'a_rubber'), (31.2, 15.3, 2.4, 2.6, .022, 'a_rubber'), (31.4, 15.1, 1.2, 2.2, .018, 'a_yellow'), (31, 16, 20, 28.5, .028, 'a_rubber'), (31.3, 16.2, 20.6, 28.2, .022, 'a_red'), (33, 8.7, 32, .5, .030, 'a_rubber')))]
    put('Wires', wires, gx, gy, 0., .06)
    for i, (x, y) in enumerate(GUNS[1:]): put('Hut%d' % i, T.genset, x+13, y-7, 40, 0.)
    # --- air defence guns in their rings, with ammunition
    ring = put('Ring', C.ringwall, *FLAK[0], 160, 0.); [twin('Ring%d' % i, ring, *FLAK[i], a, 0.) for i, a in ((1, 250), (2, 30))]; B['flak'] = [put('Flak%d' % i, flak, *p, (200, 250, 180)[i], .0, True, seed=i+1) for i, p in enumerate(FLAK)] if flak else []; ammo = put('Ammo', C.crates, FLAK[0][0]+3.2, FLAK[0][1]+7.6, 12, 0., n=9); twin('Ammo1', ammo, FLAK[1][0]-7.5, FLAK[1][1]-2, 80, 0.); twin('Ammo2', ammo, FLAK[2][0]+7.5, FLAK[2][1]+1, 100, 0.); twin('Ammo3', ammo, gx+6, gy-15, 15, .05); twin('Ammo4', ammo, NEST[0]-2.4, NEST[1]-4.6, 35, 0.)
    # --- fence with razor wire, corner towers, gate
    bay, wire = put('Bay', C.fence, -212.5, 200, 180, 0.), put('Razor', C.razor, -212.5, 200.1, 0, 2.52); ok = False
    for (x0, y0), (x1, y1), a in (((-215, 200), (250, 200), 180), ((250, 200), (250, -205), 90), ((250, -205), (-215, -205), 0), ((-215, -205), (-215, -58), -90), ((-215, -43), (-215, 200), -90)):
        L_ = math.dist((x0, y0), (x1, y1)); n = round(L_/5)
        for k in range(n): x, y = x0+(x1-x0)*(k+.5)/n, y0+(y1-y0)*(k+.5)/n; twin('Fence', bay, x, y, a, -.02); twin('Razor', wire, x, y, a, 2.50)
    tw = put('Tower', C.tower, -206, -26, 180, 0.); [twin('Tower%d' % i, tw, x, y, a, 0.) for i, (x, y, a) in enumerate(((-208, 193, -90), (243, 193, 180), (243, -198, 90), (-208, -198, 0), (18, -198, 0), (243, 20, 90)))]
    put('Guards', C.guardhouse, -205.5, -36.8, 0, .06); put('Boom', C.barrier, -209.5, -44.0, -90, .08, True, l=11.); put('Post0', C.gatepost, -215, -43.6, -90, 0., side=-1); put('Post1', C.gatepost, -215, -57.4, -90, 0., side=1); jb = put('Block', C.jersey, -229, -45.5, 86, .05); [twin('Block%d' % i, jb, x, y, a, .05) for i, (x, y, a) in enumerate([(-229, -48.6, 88), (-240, -54.0, 85), (-240, -51.0, 87), (-251, -44.0, 86), (-251, -47.0, 87)]+[(-76.5, -44+3.3*k-(12 if k > 3 else 0)*0, 90) for k in range(4)]+[(-76.5, 18+3.3*k, 90) for k in range(9)]+[(-110+3.3*k, -49.2-.23*k, -4) for k in range(3)])]
    st = put('Stop', C.sign, -219, -42.2, -90, 0.); twin('Stop1', st, -94, -50.5, -90, 0.); twin('Stop2', st, -89.8, 139, 180, 0.); bd = put('Board', C.board, -196, -41.6, -86, 0.); twin('Board1', bd, -91.5, -47.5, -86, 0.); ar = put('Area', C.board, -215.4, -20, -90, 0., cell='area', w=1.9, h=1.25, z=1.0); [twin('Area%d' % i, ar, -215.4, y, -90, 0.) for i, y in enumerate((-90, -140, 30, 80, 130))]; [twin('AreaS%d' % i, ar, x, -205.4, 0, 0.) for i, x in enumerate(range(-160, 240, 60))]
    # --- headquarters: flags, jeeps, lamps
    fp = put('Pole', C.flagpole, -36, -7, 0, .1); twin('Pole1', fp, -36, 0, 0, .1); twin('Pole2', fp, -36, 7, 0, .1); B['flags'] = []
    for i, y in enumerate((-7, 0, 7)):
        V_, F, U = C.flag(0.); me = D.meshes.new('Flag%d' % i); me.from_pydata([tuple(v) for v in V_], [], F); me.shade_smooth(); L = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', L); u0, v0, u1, v1 = A.CELLS['flag']; me.uv_layers.new(name='UVMap').data.foreach_set('uv', (np.array([u0, v0])+U[L]*[u1-u0, v1-v0]).astype(np.float32).ravel()); me.materials.append(D.materials['a_mark']); o = D.objects.new('Flag%d' % i, me); bpy.context.scene.collection.objects.link(o); o.location = (TX-36, y, TZ+11.9); o.rotation_euler = (0, 0, rad(200)); B['flags'].append(o)
    fl = put('Flood', C.flood, -74, -50.5, 45, 0.); [twin('Flood%d' % i, fl, x, y, a, 0.) for i, (x, y, a) in enumerate(((-32, -52, -30), (-74, 58, 135), (-200, -61, 100), (4, -118, 200), (118, -118, 150), (40, 48, 40), (102, 110, 130), (150, 44, 160), (-104, 60, 60), (-176, 34, 100), (-296, -86, 120), (200, 118, 90)))]
    # --- fuel: farm behind concrete walls, pump house, depot for vehicles, lorries
    def bund(g): [A.bx(g, *q, -.2, 1.7, 'c_wall', .03) for q in ((42, 100, 49.6, 50), (42, 100, 108, 108.4), (41.6, 42, 49.6, 108.4), (100, 100.4, 49.6, 108.4), (42, 100, 78.8, 79.2), (70.8, 71.2, 50, 108))]; [g.tube([(x, 47.5, .43), (x, 52, .43), (x+(3 if x < 71 else -3), 55, .43)], .11, 10, 'a_steel') for x in (68.3, 70.1, 71.9, 73.7)]; [A.mark(g, 'warn', (x, 49.597, 1.1), (1, 0, 0), (0, 0, 1), .8) for x in range(46, 98, 10)]
    put('Bund', bund, 0, 0, 0, .05); ft, fd = put('Tank0', C.fueltank, 58, 66, 0, .1), put('Lid0', C.fuellid, 58, 66, 0, 11.1); B['tanks'] = [(ft[None], fd[None])]+[(twin('Tank%d' % i, ft, 58+26*(i % 2), 66+26*(i//2), 80*i, .1), twin('Lid%d' % i, fd, 58+26*(i % 2), 66+26*(i//2), 80*i, 11.1)) for i in range(1, 4)]
    ly = put('Store0', C.lying, *blaze.DEPOT[0][:2], 62, .1); B['store'] = [ly[None]]+[twin('Store%d' % i, ly, *q[:2], 62, .1) for i, q in enumerate(blaze.DEPOT) if i]; tk = put('Tanker0', T.lorry, *blaze.TRUCKS[0][:2], 184, .12, load='tank', num='n052'); B['tankers'] = [tk[None], twin('Tanker1', tk, *blaze.TRUCKS[1][:2], 176, .12)]; twin('Tanker2', tk, 108, 40, 90, .1)
    # --- motor pool: shelters with tanks, rows of lorries, workshop, spare parts
    sh = put('Shelter', C.shelter, 30, -128, 0, .05, bays=5); twin('Shelter1', sh, 66, -128, 0, .05); twin('Shelter2', sh, 98, -128, 0, .05) if False else None; lo, li = put('LorryC', T.lorry, -128, -49.8, 176, .08, num='n087'), put('LorryO', T.lorry, 14+0*6, -170, 90, .06, load='open', num='n341'); B['lorries'] = [lo[None]]+[twin('Lorry%d' % i, lo, x, y, a, z) for i, (x, y, a, z) in enumerate(((-116, -50.6, 176, .08), (-227, -54.0, -4, .08), (-60, 34, 92, .1), (-60, 45, 88, .1), (20, -170, 91, .06), (26, -170, 89, .06), (32, -170, 90, .06), (44, -170, 90, .06), (50, -169, 90, .06), (120.8, -20, 90, .08), (148, 27, 178, .06)))]; [twin('LorryO%d' % i, li, x, y, a, .06) for i, (x, y, a) in enumerate(((38, -170.5, 90), (56, -170, 91), (150, -8, 2), (-66, -30, 85)))]
    if tank: t0 = put('Panzer0', tank, -88, -57.4, 172, .06, True); B['panzer'] = [t0]+[put_rig('Panzer%d' % (i+1), t0, x, y, a, .05) for i, (x, y, a) in enumerate([(20+5.2*k, -128, -90) for k in range(5)]+[(56+5.2*k, -128, -90) for k in range(4)]+[(72, -160, 60), (84, -158, 75), (60, -96, 100)])]
    if jeep: j0 = put('Jeep0', jeep, -58, 14, 0, .1); B['jeeps'] = [j0[None]]+[twin('Jeep%d' % i, j0, x, y, a, .1) for i, (x, y, a) in enumerate(((-58, 18, 2), (-58, 22, -2), (-58, -18, 1), (-200, -43, 176), (gx+40, gy+22, 140), (-118, 72, 90)))]
    ct = [put('Box%d' % i, C.container, 146+0*i, -30, 0, .06, mat=m_)[None] for i, m_ in enumerate(('a_green', 'a_red', 'a_white', 'a_sand'))]; k = 0
    for x in range(4):
        for y in range(3):
            for z in range(R.choice((1, 2, 2))): o = ct[k] if k < 4 else ct[R.randrange(4)].copy(); k > 3 and bpy.context.scene.collection.objects.link(o); o.location = (TX+206+6.7*x, -40+3.1*y, TZ+.06+2.6*z); o.rotation_euler = (0, 0, rad(R.uniform(-1.5, 1.5)+180*(R.random() < .5))); k += 1
    # --- ammunition, water, wireless, search radar
    bk = put('Bunker0', C.bunker, *BUNKERS[0], -90, 0.); [twin('Bunker%d' % i, bk, *q, -90, 0.) for i, q in enumerate(BUNKERS) if i]; put('Water', C.watertower, -196, 100, 0, 0.); put('Mast', C.mast, 4, 178+12, 0, 0.); put('Radio', lambda g: (g.prism([(-3.2, -3.2), (3.2, -3.2), (3.2, 3.2), (-3.2, 3.2)], -.3, 12.5, 'c_wall', poly1=[(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)]), A.bx(g, -3.6, 3.6, -3.6, 3.6, 12.5, 13., 'c_wall', .04), g.rail([(-3.5, -3.5, 13), (3.5, -3.5, 13), (3.5, 3.5, 13), (-3.5, 3.5, 13)], 1.1, 1.4, 'a_steel', 2, .022, True), g.ladder((-3.35, .6, .1), (-2.72, .6, 13.), .5, 'a_steel', (-1, 0, 0)), g.cyl((0, 0, 13), (0, 0, 14.6), .7, n=24, mat='a_green'), A.door(g, (0, -3.14, 1.2), (1, 0, 0), (0, .058, 1), 1., 2.2, 'a_green', 1, 3)), 62, 158, 0, 0.); B['dish'] = put('Dish', base.dish, 62, 158, 0, 14.6)[None]
    # --- machine-gun nest beside the camera, wire baskets, things lying about
    put('Nest', lambda g: C.ringwall(g, 2.5, -2.2, 2.4, 6, 3), *NEST, 38, 0.); ba = put('Baskets', lambda g: C.basket(g, [(0, 0), (6.4, 0)], 2), -38, -49.5, 0, 0.); [twin('Baskets%d' % i, ba, x, y, a, 0.) for i, (x, y, a) in enumerate(((-45.2, -49.7, 1), (-30.5, 60, 90), (gx+27, gy+17, 85), (-200, -66, 4), (-193, -65.6, 3), (100, -76, 3), (-128, -20, 60)))]
    br, pi, cr = put('Barrels', C.barrels, -64, -44, 0, .06), put('Pile', C.pile, 118, -170, 20, .05), put('Crates', C.crates, -66, 27, 5, .1, n=8, seed=4); [twin('Barrels%d' % i, br, x, y, R.uniform(0, 360), .05) for i, (x, y) in enumerate(((-64, 64), (-32, 66), (112, -128), (-108, -36), (gx+27, gy-9), (128, -112), (-184, -160), (104, -60+12), (-141, -114.5)))]; [twin('Pile%d' % i, pi, x, y, R.uniform(0, 360), .03) for i, (x, y) in enumerate(((112, -180), (124, -124), (-116, -34), (gx-6, gy-14), (-184, 46), (150, 50), (-136, -118)))]; [twin('Crates%d' % i, cr, x, y, R.uniform(0, 360), .05) for i, (x, y) in enumerate(((-33, -44), (110, -152), (218, 74+8), (218, 146), (gx+22, gy+3), (150, -28), (-108, -45), (210, 100)))]
    def dirt(g):
        for x, y, a in [(-60, 34, 0), (-58, 16, 0), (-66, -30, 0)]+[(20+6*k, -170, 0) for k in range(7)]+[(20+5.2*k, -122, 0) for k in range(10)]+[(-205, -49, 0), (gx+1, gy+1, 0), (gx-4, gy-2, 0), (28, -62, 0), (44, -66, 0), (-52, 84, 0), (-40, 74, 0)]: [C.stain(g, x+R.uniform(-2.5, 2.5), y+R.uniform(-3, 3), R.uniform(.7, 2.4), R.uniform(0, 6), z=.03+.002*k) for k in range(3)]
    put('Dirt', dirt, 0, 0, 0, .115)
    def poles(g):
        P = [(-215+40*k, -115.5, 0) for k in range(9)]+[(132, -100, 0), (134, -68, 0)]
        for x, y, _ in P: g.cyl((x, y, -.3), (x, y, 9.4), .16, .11, n=12, mat='a_wood'); A.bx(g, x-.06, x+.06, y-1.15, y+1.15, 8.75, 8.90, 'a_wood'); [g.lathe([(.05, 8.9), (.075, 8.95), (.05, 9.0), (.07, 9.05), (.02, 9.12)], 10, 'a_white') if False else g.cyl((x, y+o, 8.9), (x, y+o, 9.1), .055, .03, n=10, mat='a_white') for o in (-1., 0, 1.)]; g.cyl((x+.12, y, 6.8), (x+.45, y, 7.1), .03, n=6, mat='a_steel') if False else None
        for p, q in zip(P, P[1:]): L_ = math.dist(p, q); [g.tube([(p[0]+(q[0]-p[0])*t, p[1]+o+(q[1]-p[1])*t, 9.1-L_*.13*t*(1-t)) for t in np.linspace(0, 1, 15)], .012, 4, 'a_dark', False) for o in (-1., 0, 1.)]
        x, y, _ = P[7]; A.bx(g, x+.2, x+1.0, y-.4, y+.4, 6.2, 7.4, 'a_green', .04); [g.cyl((x+.6, y+o, 7.4), (x+.6, y+o, 7.75), .05, n=10, mat='a_white') for o in (-.25, 0, .25)]
    put('Poles', poles, 0, 0, 0, 0.); return B
def put_rig(name, d, x, y, rz, z):
    """copy of a rig with its own moving parts but the same meshes"""
    m = {}
    def cp(o, p): q = o.copy(); bpy.context.scene.collection.objects.link(q); q.parent = p; m[o] = q; [cp(c, q) for c in o.children]; return q
    q = cp(d[None], None); q.location = (TX+x, y, TZ+z); q.rotation_euler = (0, 0, rad(rz)); return {k: m.get(o, o) for k, o in d.items() if k != 'rest'}
# ------------------------------------------------------------------ what moves by itself
def moving(B):
    """objects that live() places, all turned by quaternions"""
    o = [g[k] for g in B['guns'] for k in ('turn', 'tubes', 'barrelL', 'barrelR', 'rodL', 'rodR')]+[B['radar']['turn'], B['dish']]+[f[k] for f in B['flak'] for k in ('turn', 'gun') if k in f]+B['lorries']+B.get('jeeps', [])+B['tankers']+B['store']+[p[k] for p in B.get('panzer', []) for k in (None, 'turret', 'gun') if k in p]
    for i, p in enumerate(B.get('panzer', [])): p['turret'].rotation_euler.y = rad((-38, 0, 4, -3, 0, 2, 0, -5, 0, 6, 35, -28, 62)[i % 13]); p['gun'].rotation_euler.y = -rad(1.5+i % 3)
    for q in o: k = q.delta_rotation_euler.to_quaternion(); q.rotation_mode = 'QUATERNION'; q.delta_rotation_quaternion = k; q['home'] = tuple(q.location)+tuple(q.rotation_quaternion)          # the hinge's own direction must not get lost
    return o
def live(B, m):
    """everything on the base at mission second m: search radar turns, launchers wake up and rise, guns follow the jets, lorries rock when the shock wave arrives"""
    w = float(W(m)); hq = lambda o: (Vector(o['home'][:3]), __import__('mathutils').Quaternion(o['home'][3:])); jet = lambda x, y: (lambda p: (math.atan2(p[1]-y, p[0]-TX-x), math.atan2(p[2]-TZ-3, math.hypot(p[0]-TX-x, p[1]-y))))(np.asarray(X.JETS[0].at(w)[0]).ravel()[:3]); near = lambda a, b: a+(b-a+math.pi) % (2*math.pi)-math.pi
    for k, g in enumerate(B['guns']): T.aim(g, rad(90)+rad(82)*float(ss(21.45+.1*k, 22.5+.1*k, m)), rad(12)+rad(36)*float(ss(22., 22.85, m)))
    def spin(o, v, m0, m1, x, y, base_=0.): a0 = v*float(W(min(m, m0))); a = a0 if m <= m0 else a0+(near(a0, jet(x, y)[0]-base_)-a0)*float(ss(m0, m1, m)); l, q = hq(o); o.location = l; o.rotation_quaternion = q @ __import__('mathutils').Quaternion((0, 0, 1), a)
    spin(B['radar']['turn'], 1.3, 21.35, 22.3, GUNS[0][0]+19, GUNS[0][1]+31, rad(150)); spin(B['dish'], 2.2, 21.6, 22.3, 62, 158)
    for k, f in enumerate(B['flak']):
        if 'turn' not in f: continue
        x, y = FLAK[k]; az, el = jet(x, y); r0 = f[None].rotation_euler.z; u = float(ss(22.4+.3*k, 23.7+.3*k, m)); Q = __import__('mathutils').Quaternion; l, q = hq(f['turn']); f['turn'].location = l; f['turn'].rotation_quaternion = q @ Q((0, 1, 0), near(0., az-r0)*u); l, q = hq(f['gun']); f['gun'].location = l; f['gun'].rotation_quaternion = q @ Q((0, 1, 0), -rad(18)*(1-u)-float(np.clip(el, rad(3), rad(80)))*u)
    t = w-float(W(X.BLAST))          # the shock wave pushes everything on wheels
    for o in B['lorries']+B.get('jeeps', [])+[p[None] for p in B.get('panzer', [])]+B['tankers']+B['store']:
        l, q = hq(o); d = l-Vector((TX, 0, TZ)); r = d.length; s = t-max(0, r-25)/380.; o.location = l; o.rotation_quaternion = q
        if 0 < s < 6 and 'Store' not in o.name: h = rad(.7 if 'Panzer' in o.name else 5.5)*min(1.5, (60/r)**1.2)*math.exp(-s/.8)*math.sin(8.2*s); ax = Vector((-d.y, d.x, 0)).normalized(); o.rotation_quaternion = __import__('mathutils').Quaternion(ax, h) @ q; o.location = l+Vector((0, 0, abs(h)*.9))
    for i, o in enumerate(B['tankers'][:2]): o.hide_render = t > (.86, 1.62)[i]
    for i, o in enumerate(B['store']): o.hide_render = t > (1.08, 1.42, 1.86, 2.18)[i]
    for i, o in enumerate(B['flags']):
        g = lambda q: C.flag(q*(1.+(3. if t > .1 else 0)), seed=i*2.1, wind=1.)[0]; a, b = g(w), g(w+.01); o.data.vertices.foreach_set('co', a.astype(np.float32).ravel()); v = o.data.attributes.get('velocity') or o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); v.data.foreach_set('vector', ((b-a)/.01).astype(np.float32).ravel()); o.data.update(); o.hide_render = t > .10          # the poles stand right in front of the building
    for g in B['guns'][:1]: g['cover2'].hide_render = m > X.SHOT1-.02; g['cover5'].hide_render = m > X.SHOT2-.02
def keys(B, M, m, h):
    """keys for shutter open (0) and closed (2) for all that really moves"""
    st = []
    for q in (m-h, m+h): live(B, q); st.append([(tuple(o.location), o.rotation_quaternion.copy()) for o in M])
    for o, a, b in zip(M, *st):
        o.animation_data_clear()
        if max(abs(x-y) for x, y in zip(a[0], b[0])) < 1e-5 and abs(a[1].dot(b[1])) > 1-1e-9: o.location, o.rotation_quaternion = a; continue
        if a[1].dot(b[1]) < 0: b[1].negate()
        for f, (l, q) in ((0, a), (2, b)): o.location, o.rotation_quaternion = l, q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
