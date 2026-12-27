"""What flies over the island: the three jets with pilots, moving surfaces and burners, the guided bomb, the missiles from the ground, and the sea round it all. Used by isle.py inside Blender."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, sys, os, math, numpy as np

from mathutils import Matrix, Vector, Quaternion
import mission as X, fbw, film, sea, ocean, motion, army_kit as A, army_truck as T
from mission import ss, unit, W, TX, TZ
from meshkit import Geo
D = bpy.data; rad = math.radians; HZ = X.HZ; HERE = film.HERE; TAU = 2*math.pi; link = lambda o: (bpy.context.scene.collection.objects.link(o), o)[1]
def near_(o):
    """marks a thing as near: post keeps its distance apart from that of the ground behind it"""
    if o.type == 'MESH' and 'fly' not in o.data.attributes: o.data.attributes.new('fly', 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(o.data.vertices), np.float32))
    return o
def frame_(f, u, p): f, u = Vector(f).normalized(), Vector(u).normalized(); l = u.cross(f).normalized(); M = Matrix((f, l, f.cross(l))).transposed().to_4x4(); M.translation = Vector(p); return M
def key(o, Ms):
    """places at the opening and the closing of the shutter"""
    o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; old = None
    for f, M in zip((0, 2), Ms):
        q = M.to_quaternion(); old and q.dot(old) < 0 and q.negate(); old = q.copy(); o.location, o.rotation_quaternion = M.translation, q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

# ------------------------------------------------------------------ weapons, nose along +x, middle at the origin
def turned(g, P, mat, n=64, caps=(False, False)):
    """body of revolution round x from (x, radius)"""
    with g.at(ry=math.pi/2): g.lathe([(r, x) for x, r in P], n, mat, *caps)
def fin(g, a, r0, r1, x0, x1, x2, x3, th, mat):
    """wing panel with a real wedge section: root from x0 to x1 at radius r0, tip from x2 to x3 at r1"""
    c, s = math.cos(a), math.sin(a); V = []
    for r, p, q, t in ((r0, x0, x1, th), (r1, x2, x3, th*.55)): V += [(p, c*r, s*r), (p+(q-p)*.62, c*r-s*t/2, s*r+c*t/2), (q, c*r-s*t*.12, s*r+c*t*.12), (q, c*r+s*t*.12, s*r-c*t*.12), (p+(q-p)*.62, c*r+s*t/2, s*r-c*t/2)]
    g.add(V, [(i, (i+1) % 5, 5+(i+1) % 5, 5+i) for i in range(5)]+[(5, 6, 7, 8, 9), (4, 3, 2, 1, 0)], mat)
def wrapped(g, cell, x, w, a, r, h=None, k=6):
    """a stencil bent round the body: centre x, angle a, width w along the axis; reads from left to right on both sides"""
    u0, v0, u1, v1 = A.CELLS[cell]; h = h or w*(v1-v0)/(u1-u0); r += .0012; q = h/r/2; f = 1 if math.cos(a) > 0 else -1
    for i in range(k): b0, b1 = a+f*q*(-1+2*i/k), a+f*q*(-1+2*(i+1)/k); g.decal([(x-f*w/2*e, r*math.cos(b), r*math.sin(b)) for e, b in ((-1, b0), (1, b0), (1, b1), (-1, b1))], (u0, v0+(v1-v0)*i/k, u1, v0+(v1-v0)*(i+1)/k), 'a_mark')
def screws(g, x, r, n, s=.0045, mat='a_steel'): A.bolts(g, [(x, r*math.cos(TAU*i/n), r*math.sin(TAU*i/n)) for i in range(0)], (1, 0, 0)); [A.bolt(g, (x, r*math.cos(t), r*math.sin(t)), (0, math.cos(t), math.sin(t)), s, mat) for t in (TAU*(i+.5)/n for i in range(n))]
def paints():
    A.paints()
    if 's_olive' in D.materials: return
    c = A.coatpaint; c('s_olive', ((.088, .094, .047),), rough=.50, chips=.50, dust=.05, mud=0., seed=11., edge=.006); c('s_grey', ((.285, .305, .315),), rough=.44, chips=.45, dust=.05, mud=0., seed=12., edge=.006); c('s_white', ((.62, .62, .59),), rough=.42, chips=.40, dust=.08, mud=0., seed=13., edge=.006); c('s_yellow', ((.62, .42, .03),), rough=.5, chips=.55, dust=.05, mud=0., seed=14., edge=.004); c('s_black', ((.030, .031, .032),), rough=.5, chips=.5, dust=.05, mud=0., seed=15., edge=.004)
def bomb(g):
    """1000-pound bomb with a seeker head and folding tail, steel straps, wiring, lugs, stencils"""
    turned(g, [(-.68, .150), (-.655, .168), (-.60, .181), (-.45, .1895), (-.2, .190), (.28, .190), (.48, .1835), (.66, .163), (.82, .136), (.93, .114), (.955, .106)], 's_olive', 72)
    for x0, x1, r in ((.565, .640, .1775), (.505, .525, .1835)): turned(g, [(x0, r+.004), (x0+.001, r+.0052), (x1-.001, r-.0022*(x1-x0)/.02+.0048), (x1, r-.0022*(x1-x0)/.02+.003)], 's_yellow', 72)
    turned(g, [(.94, .098), (.945, .108), (.965, .108), (.972, .092), (1.02, .080), (1.22, .080), (1.225, .083), (1.245, .083), (1.25, .078), (1.33, .074), (1.352, .058), (1.36, .050)], 's_grey', 48); screws(g, .955, .1075, 10, .005); screws(g, 1.05, .0795, 8, .0035); screws(g, 1.235, .0825, 12, .003); screws(g, 1.30, .0755, 6, .0032)
    turned(g, [(1.36, .050), (1.365, .046), (1.44, .046), (1.446, .043), (1.45, .036)], 's_black', 40); turned(g, [(1.448, .0375), (1.462, .034), (1.474, .024), (1.480, .010), (1.4815, .0)], 'a_lens', 32); turned(g, [(1.372, .072), (1.376, .078), (1.405, .078), (1.409, .072), (1.40, .070), (1.38, .070), (1.372, .072)], 's_grey', 40)          # the seeker and its wind ring
    for i in range(4):
        a = TAU*i/4+TAU/8; c, s = math.cos(a), math.sin(a); g.cyl((1.39, c*.045, s*.045), (1.39, c*.071, s*.071), .004, n=6, mat='s_grey')
        fin(g, a, .078, .245, 1.02, 1.21, 1.13, 1.205, .013, 's_grey'); g.cyl((1.135, c*.076, s*.076), (1.135, c*.090, s*.090), .020, .018, n=16, mat='a_steel')          # canards that steer
        fin(g, a, .115, .40, -1.44, -.92, -1.44, -1.22, .016, 's_olive'); g.tube([(-1.40, c*.125-s*.012, s*.125+c*.012), (-.99, c*.158-s*.012, s*.158+c*.012)], .009, 8, 'a_steel'); g.tube([(-1.40, c*.125+s*.012, s*.125-c*.012), (-.99, c*.158+s*.012, s*.158-c*.012)], .009, 8, 'a_steel'); [A.bolt(g, (x, c*q-s*.0085*o, s*q+c*.0085*o), (0, -s*o, c*o), .0045) for x, q in ((-1.38, .20), (-1.30, .22), (-1.38, .33), (-1.18, .21)) for o in (-1, 1)]
    turned(g, [(-1.475, .060), (-1.47, .078), (-1.455, .084), (-1.44, .088), (-1.10, .125), (-.80, .158), (-.70, .168), (-.695, .172), (-.665, .172), (-.660, .166)], 's_olive', 60); screws(g, -.68, .1715, 12, .005); screws(g, -1.42, .0895, 8, .004); turned(g, [(-1.476, .0), (-1.476, .052), (-1.470, .060)], 's_black', 32)
    for x, r in ((-.34, .190), (.08, .190), (.40, .187)): turned(g, [(x-.013, r), (x-.012, r+.0030), (x+.012, r+.0030), (x+.013, r)], 'a_steel', 72); A.bx(g, x-.018, x+.018, -.020, .020, -r-.020, -r+.002, 'a_steel', .003); A.bolt(g, (x, .020, -r-.010), (0, 1, 0), .006)
    g.tube([(.95, .0, -.112), (.90, 0, -.130), (.70, 0, -.166), (.45, 0, -.194), (.0, 0, -.199), (-.45, 0, -.199), (-.62, 0, -.190), (-.75, 0, -.172), (-1.02, .02, -.142)], .0085, 8, 's_black'); [g.lathe([(0, 0)], 3, 's_black') for _ in ()]
    for x in (-.178, .178):          # lugs it hangs from
        g.cyl((x, 0, .186), (x, 0, .203), .030, .026, n=24, mat='a_steel'); g.tube([(x-.022, 0, .200), (x-.021, 0, .226), (x-.012, 0, .240), (x+.012, 0, .240), (x+.021, 0, .226), (x+.022, 0, .200)], .0085, 10, 'a_steel')
    g.tube([(.178, .010, .236), (.45, .03, .212), (.80, .03, .150), (1.10, .02, .095), (1.33, .01, .079)], .0014, 5, 'a_brass', False)
    for a in (rad(8), rad(172)): f = 1 if a < 2 else -1; wrapped(g, 'n087', .02, .30, a, .190, h=.115); wrapped(g, 'warn', -.52, .085, a, .186); wrapped(g, 'plate', .335, .115, a+.62*f, .189); wrapped(g, 'arrow', -.17, .06, a+1.0*f, .190); wrapped(g, 'plate2', -.90, .10, a+.2*f, .147, h=.05); wrapped(g, 'press', 1.13, .075, a, .080, h=.024)
def sam(g):
    """missile of the launcher: white nose, four long wings, four steering fins, cable ducts, rings, scorched nozzle"""
    turned(g, [(2.72, .0), (2.715, .012), (2.66, .034), (2.50, .078), (2.25, .127), (2.0, .162), (1.75, .185), (1.52, .197), (1.45, .199)], 's_white', 64); turned(g, [(2.735, .0), (2.733, .008), (2.68, .024)], 's_black', 20)
    turned(g, [(1.45, .1985), (1.448, .2025), (1.405, .2025), (1.402, .200), (.62, .200), (.619, .203), (.575, .203), (.574, .200), (-.86, .200), (-.861, .2035), (-.915, .2035), (-.916, .200), (-2.18, .200), (-2.181, .204), (-2.23, .204), (-2.231, .200), (-2.58, .200), (-2.66, .186), (-2.69, .176)], 's_olive', 64)
    for x0, x1, m in ((1.16, 1.24, 's_yellow'), (-1.62, -1.56, 's_black'), (-1.50, -1.44, 's_black')): turned(g, [(x0, .2002), (x0, .2012), (x1, .2012), (x1, .2002)], m, 64)
    [screws(g, x, .2025, 16, .005) for x in (1.427, .597, -.888, -2.205)]; turned(g, [(-2.69, .176), (-2.70, .160), (-2.68, .150), (-2.60, .105), (-2.55, .075), (-2.50, .085)], 's_black', 48); turned(g, [(-2.52, .0), (-2.52, .088)], 's_glow', 32)
    for i in range(4):
        a = TAU*i/4+TAU/8; c, s = math.cos(a), math.sin(a); fin(g, a, .197, .46, -1.36, .52, -1.30, -.62, .020, 's_olive'); [A.bx(g, x-.05, x+.05, -.001, .001, 0, .001, 's_olive') for x in ()]
        fin(g, a, .215, .52, -2.60, -2.24, -2.60, -2.40, .022, 's_grey'); g.cyl((-2.42, c*.196, s*.196), (-2.42, c*.222, s*.222), .040, .036, n=20, mat='a_steel'); [A.bolt(g, (x, c*.24-s*.011*o, s*.24+c*.011*o), (0, -s*o, c*o), .005) for x in (-1.25, -.9, -.55, -.2) for o in (-1, 1)]
        b = a+TAU/8; c, s = math.cos(b), math.sin(b); i % 2 or g.tube([(1.0, c*.200, s*.200), (.93, c*.210, s*.210), (-2.02, c*.210, s*.210), (-2.10, c*.200, s*.200)], .014, 8, 's_olive')
    for a in (0., math.pi): wrapped(g, 'n341', .98, .30, a, .200, h=.12); wrapped(g, 'warn', .30, .12, a, .200); wrapped(g, 'plate', .02, .15, a, .200); wrapped(g, 'arrow', -1.05, .08, a, .200); wrapped(g, 'blast', -2.05, .14, a, .200)
MUZZLE = [None, None]
def tube(k):
    """opening and direction (world) of the tube missile k leaves"""
    az, el = rad(172), rad(48); p, d = T.mouth((2, 5)[k], el); R = Matrix.Rotation(az, 3, 'Z'); return Vector((X.GUN[0], X.GUN[1], TZ+.10))+Vector(T.CEN)+R @ p, R @ d
def sam_at(k, w):
    """the missile lies in its tube, comes out along it and glides over to the track of mission.py -> matrix, seconds since the shot, or None"""
    P, i0, i1 = (X.M1, X.M2)[k]; x = w*HZ; end = i1 if k == 0 else i1+int(1.6*HZ)
    if not i0-2*HZ < x < end: return None
    a = max(x-i0, 0)/HZ; j = min(max(x, i0), len(P)-3); i = int(j); f = j-i; p = P[i]*(1-f)+P[i+1]*f; q, d = tube(k); s = float(ss(.75, .05, a)); v = unit(P[i+3]-P[i]) if x > i0 else np.array(d); v = unit(np.array(d)*s+v*(1-s)); return frame_(v, (0, 0, 1), p+(np.array(q-d*3.0)-P[i0])*s), a
class Arms:
    def __init__(s, lo, hi):
        paints(); m = D.materials.get('s_glow') or D.materials.new('s_glow'); n = m.node_tree; n.nodes.clear(); e = n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1., .62, .30, 1); e.inputs[1].default_value = 60.; o = n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(e.outputs[0], o.inputs[0])
        g = Geo(); bomb(g); s.bomb = near_(g.obj('Bomb')); s.twin = link(s.bomb.copy()); g = Geo(); sam(g); s.sam = [near_(g.obj('Sam0'))]; s.sam.append(link(s.sam[0].copy())); s.lamp = []
        for k in range(2): l = D.lights.new('Motor%d' % k, 'POINT'); l.color = (1., .58, .26); l.shadow_soft_size = .5; q = link(D.objects.new('Motor%d' % k, l)); q.visible_camera = q.visible_glossy = False; s.lamp.append(q)
    def at(s, m, h, jet):
        """jet: matrix of the leader for a film second"""
        R = Matrix.Translation(X.RACK); L = Matrix.Translation((X.RACK[0], -X.RACK[1], X.RACK[2])); t = (m-h, m+h); key(s.twin, [jet(q) @ L for q in t]); s.bomb.hide_render = m > X.HIT+.03; key(s.bomb, [s.fall(q) if q > X.DROP else jet(q) @ R for q in t])
        for k in range(2):
            a = [sam_at(k, float(W(q))) for q in t]; ok = a[0] is not None and a[1] is not None; s.sam[k].hide_render = not ok; s.lamp[k].hide_render = True
            if ok: key(s.sam[k], [q[0] for q in a]); u = a[1][1]
            if ok and u > 0: s.lamp[k].hide_render = False; key(s.lamp[k], [q[0] @ Matrix.Translation((-4.6, 0, 0)) for q in a]); s.lamp[k].data.energy = (9000, 4000)[k]*(1+.3*film.noise(m, k, 40.))*min(1, u/.03)
    def fall(s, m):
        w = float(W(m)); x = min(w*HZ, X.B1-4); i = int(x); f = x-i; P = X.Bomb; p = P[i]*(1-f)+P[i+1]*f; a = float(ss(0, .9, w-W(X.DROP))); v = unit(unit(X.Lead.f[X.B0])*(1-a)+unit(P[i+3]-P[i])*a); r = Vector(X.Lead.at(float(W(X.DROP)))[2][0]); return frame_(v, r*(1-a)+Vector((0, 0, 1))*a, p)

# ------------------------------------------------------------------ jets
def power(k, m): return float(ss(16.2, 16.4, m)*ss(19.6, 19.35, m)+ss(35.6, 35.8, m)*ss(46.6, 46.4, m)) if k == 0 else float(ss(16.6, 16.8, m)*ss(19.9, 19.6, m)+ss(36.5, 36.7, m)*ss(46.6, 46.4, m))
def jet_at(k, m): p, f, u = (q[0] for q in X.JETS[k].at(float(W(m)))); M = frame_(f, u, p); M.translation = Vector(p)-(M.to_3x3() @ Vector((0, 0, X.CG))); return M
class Jets:
    def __init__(s):
        with D.libraries.load(HERE+'/5_projects/carrier.blend', link=False) as (a, b): b.objects = [q for q in a.objects if q.startswith(('Fly0', 'Fly1', 'Fly2', 'Pilot_Fly'))]
        [q.name in bpy.context.scene.collection.objects or link(q) for q in b.objects]; [film.flame('Fly%d' % k) for k in range(3)]; s.o = [D.objects['Fly%d' % k] for k in range(3)]; [near_(q) for q in b.objects]; s.law = []
        for k, J in enumerate(X.JETS): fbw.bend('Fly%d' % k); s.law.append(fbw.law(*J.at(np.arange(len(J.load))/HZ), 1/HZ))
    def at(s, m, h):
        w = float(W(m)); e = X.camera(m)[0][0]; [setattr(q.inputs['Emission Strength'], 'default_value', .25+60*max(power(k, m) for k in range(3))) for q in D.materials['burner'].node_tree.nodes if q.type == 'BSDF_PRINCIPLED']          # without afterburner the pipe is nearly dark
        for k, o in enumerate(s.o):
            n = 'Fly%d' % k; key(o, [jet_at(k, m-h), jet_at(k, m+h)]); d = float(np.linalg.norm(np.array(o.location)-e)); L = fbw.moment(s.law[k], w*HZ); lo, rr = L['n'], L['p']; c = lambda v, a, b: min(b, max(a, v)); q = film.noise(m, 31+k, 3.)
            for z in ('stabL', 'stabR', 'aileronL', 'aileronR'): L[z] += .5*film.noise(m, 40+k+len(z), 7.)          # the computer never rests
            fbw.show(n, L); p = power(k, m)
            for z in 'LR': film.petals(n+'_nozzle'+z).value = .86-.86*p+.03*q
            film.ob(n+'_glow').data.energy = 0.; [setattr(film.ob(n+'_flame'+z), 'hide_render', True) for z in 'LR']
            if p > .01: film.burn(n, p, m+.37*k)
            if d < (60 if k == 0 else 45): f = motion.pilot_formation(m+3.+5*k, side=(-1, 1, -1)[k]*.6); f.update(stick=(-.045*c((lo-1)/8, -.4, 1), -.05*c(L['R']/25, -1, 1)), press=c((lo-2)/9, 0, 1), shake=c(.05+(lo-4)/16, .05, .6), lean=f['lean']-c(rr/2600, -.12, .12)); film.pilot('Pilot_Fly%d0' % k, 2 if d < 14 else 1, **f); near_(D.objects['Pilot_Fly%d0' % k])

# ------------------------------------------------------------------ the sea of the film, round the island and up the gorge
class Water:
    def __init__(s, land):
        sea.V = 0.; s.S = sea.Sea(); s.S.ships[0].g.update(OX=1e7, OY=0.); s.land = land; m = ocean.material(); [setattr(q.inputs[i], 'default_value', -1e-9) for q in m.node_tree.nodes if q.type == 'MATH' for i in (0, 1) if not q.inputs[i].is_linked and abs(q.inputs[i].default_value+1/24000.) < 1e-7]          # the haze comes later
    def at(s, m, px):
        e, f, u, z = (q[0] for q in X.camera(m)); r = np.cross(f, u); lev = np.cross(f, [0, 0, 1.]); lev /= max(np.linalg.norm(lev), 1e-6); c = abs(float(r@lev)); q = math.sqrt(max(0, 1-c*c)); tx = 18/float(z); ty = tx*804/1920; a, b = tx*c+ty*q, ty*c+tx*q; low = m < 16.6 or m > 41.4; F = sea.frame(s.S, 60+float(W(m)), e, f, a, a/b, 6., px if low else px//3, sun=(math.cos(rad(21.8)), math.sin(rad(21.8)), .25), **({} if low else dict(cols=420, maxrows=420))); G = F['Sea']; P = G['co']; x, y = P[:, 0], P[:, 1]
        k = (1-.88*ss(-160, 160, x)*(np.abs(y) < 300)*(x < 1500)).astype(np.float32); H = s.land(x, y)+1.1*np.sin(x*.21+2*np.sin(y*.13))*np.sin(y*.19+1.7*np.sin(x*.11)); P[:, 2] *= k; [G.__setitem__(q, G[q]*k*k) for q in ('cap', 'lace', 'crest')]; shore = ss(-5.5, .4, H)*(H < 7); G['foam'] = np.maximum(G['foam'], 1.25*shore*(.55+.45*k)).astype(np.float32); G['aer'] = np.maximum(G['aer'], .75*ss(-8.6, -1.5, H)*(H < 8)).astype(np.float32); ocean.to_blender(F); D.objects['Sea'].hide_render = False
def bake():
    """shape of the vapour over the wings at full load, from the real upper side of the jet -> 8_work/simulations/jets/vapour.bin; openings of the two launch tubes -> 8_work/simulations/jets/tubes.txt; both for wisps.py"""
    J = Jets(); J.at(4., .001); o = J.o[0]; bpy.context.view_layer.update(); inv = np.array(o.matrix_world.inverted()); dg = bpy.context.evaluated_depsgraph_get(); rng = np.random.default_rng(1); dx = .09; lo = np.array([-13., -6.93, 2.1]); n = (200, 154, 40); H = np.full(n[:2], -9.)
    for q in (z for z in D.objects if z.type == 'MESH' and z.name.startswith('Fly0') and not any(w in z.name.lower() for w in ('fin', 'rudder', 'canopy', 'flame', 'hook', 'gear'))):
        r = q.evaluated_get(dg); d = r.to_mesh(); d.calc_loop_triangles(); c = np.empty(len(d.vertices)*3, np.float32); d.vertices.foreach_get('co', c); M = inv@np.array(q.matrix_world); c = c.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; t = np.empty(len(d.loop_triangles)*3, np.int32); d.loop_triangles.foreach_get('vertices', t); c = c[t.reshape(-1, 3)]; r.to_mesh_clear(); k = np.minimum(np.ceil(np.linalg.norm(np.cross(c[:, 1]-c[:, 0], c[:, 2]-c[:, 0]), axis=1)/2/dx**2*3).astype(int)+1, 4000); j = np.repeat(np.arange(len(c)), k); a_, b_ = rng.random((2, len(j))); w = a_+b_ > 1; a_[w], b_[w] = 1-a_[w], 1-b_[w]; p = c[j, 0]+(c[j, 1]-c[j, 0])*a_[:, None]+(c[j, 2]-c[j, 0])*b_[:, None]; i_, j_ = ((p[:, 0]-lo[0])/dx).astype(int), ((p[:, 1]-lo[1])/dx).astype(int); w = (i_ >= 0) & (i_ < n[0]) & (j_ >= 0) & (j_ < n[1]); np.maximum.at(H, (i_[w], j_[w]), p[w, 2])
    xs, ys, zs = (lo[k]+dx*(np.arange(n[k])+.5) for k in range(3)); wing = (H > 1.9) & (H < 3.6) & (xs[:, None] > -5.6); chord = np.cumsum(wing[::-1], 0)[::-1]*dx; full = np.maximum(chord.max(0), .1); s = np.where(wing, chord/full, 0); E3 = lambda q: q[:, :, None]; Y = np.abs(ys)[None, :, None]; d_ = zs[None, None]-E3(np.where(wing, H, -99)); V = np.where(d_ > -.05, np.exp(-(np.maximum(d_, 0)/E3(.12+.62*s**1.1))**1.6), 0)*E3(ss(.05, .30, s))*ss(1.25, 2.3, Y)*ss(6.3, 5.5, Y)*(d_ < 9)
    for i in range(n[0]-2, -1, -1): V[i] = np.maximum(V[i], V[i+1]*math.exp(-dx/1.15))          # it streams off the trailing edge and dies
    for g in (1, -1): t = (3.9-xs)/9.5; cy, cz, cr = g*(.95+1.0*np.clip(t, 0, 1.4)), 2.95+1.15*np.clip(t, 0, 1.4), .11+.50*np.clip(t, 0, 1.4); r = np.sqrt((ys[None, :, None]-cy[:, None, None])**2+(zs[None, None]-cz[:, None, None])**2)/cr[:, None, None]; V = np.maximum(V, 1.05*np.exp(-r**2)*(ss(.0, .12, t)*ss(1.35, .8, t))[:, None, None])
    for ax in (0, 0, 0, 1, 2): V = (np.roll(V, 1, ax)+2*V+np.roll(V, -1, ax))/4          # no steps from the cells
    V *= ss(-13, -11.5, xs)[:, None, None]; V = np.where((zs[None, None] < E3(H)-.03) & (E3(H) > 0), 0, V).astype(np.float32); open(HERE+'/8_work/simulations/jets/vapour.bin', 'wb').write(np.array([*n, *lo, *(np.array(n)*dx)], np.float32).tobytes()+V.transpose(2, 1, 0).tobytes()); np.savetxt(HERE+'/8_work/simulations/jets/tubes.txt', [np.r_[tuple(q), tuple(d)] for q, d in (tube(0), tube(1))]); print('vapour', V.shape, 'filled %.2f' % (V > .05).mean(), 'wing cells', int(wing.sum()))
if __name__ == '__main__' and 'bake' in sys.argv: [D.objects.remove(o) for o in list(D.objects)]; bake()
elif __name__ == '__main__':          # python 6_code/scenes/strike.py  ->  counts, and the missile leaves the tube without a jump
    [D.objects.remove(o) for o in list(D.objects)]; J, Q = Jets(), Arms(0, 54); print('bomb', len(Q.bomb.data.polygons), 'missile', len(Q.sam[0].data.polygons))
    for m in (4., 12.9, 18.8, 23.05, 27., 33.5, 45.): J.at(m, .0075); Q.at(m, .0075, lambda q: jet_at(0, q))
    for k, m0 in enumerate((X.SHOT1, X.SHOT2)): p = np.array([sam_at(k, float(W(m0))+t)[0].translation for t in np.arange(-.05, 1.2, 1/48)]); v = np.linalg.norm(np.diff(p, axis=0), axis=1)*48; print('missile', k, 'speed', v.round()[:40:3]); assert (np.abs(np.diff(v[4:])) < 40).all()
    q, d = tube(0); print('tube', [round(c, 2) for c in q], [round(c, 2) for c in d], 'track', X.unit(X.M1[0][X.M1[1]+5]-X.M1[0][X.M1[1]]).round(2)); print('ok')
