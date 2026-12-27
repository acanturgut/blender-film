"""The base on the island, built from real parts: the building that is hit, fuel tanks, launchers, trucks, houses, roads. Used by isle.py inside Blender.
Metres round the foot of the building (TX, 0, TZ)."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, random, numpy as np
from mathutils import Matrix, Vector
import mission as X, target, blaze
from meshkit import Geo
from materials import new, flat
TX, TZ = X.TX, X.TZ; O = (TX, 0., TZ); rad = math.radians; R = random.Random(5); GUNS = [(X.GUN[0]-TX, X.GUN[1]), (X.GUN[0]-TX+40, X.GUN[1]+215), (X.GUN[0]-TX-10, X.GUN[1]-70)]

# ------------------------------------------------------------------ surfaces
def grit(name, c, rough=.86, dirt=.6, joint=0., tin=0., rust=0., bump=.03, metal=0., burnt=None):
    """weathered wall, tin or paint: big stains, fine grain, dark runs under edges, rust"""
    m, n = new(name); rest = n('ShaderNodeAttribute', attribute_name='rest', out=1); pos = n.mix(n.f('GREATER_THAN', n.v('DOT_PRODUCT', rest, rest, out=1), 1e-6), n('ShaderNodeNewGeometry').node.outputs['Position'], rest); q = n('ShaderNodeSeparateXYZ', pos).node.outputs; big, mid, fine = n.noise(.09, pos, 5., .62), n.noise(.7, pos, 6., .66), n.noise(9., pos, 5., .7); run = n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], 1.1), n.mul(q[1], 1.1), n.mul(q[2], .07)), 5., .65); k = n.add(n.lerp(big, .72, 1.2), n.lerp(mid, -.14, .14)); c = n.mix(1., c, n('ShaderNodeCombineColor', k, k, k), 'MULTIPLY'); c = n.mix(n.mul(n.ss(run, .5, .7), dirt), c, (.075, .062, .050)); H = n.add(n.mul(mid, .4), n.mul(fine, .3)); ro = n.lerp(mid, rough-.08, rough+.06)
    if joint: e = n('ShaderNodeTexBrick', n('ShaderNodeMapping', pos, (0, 0, 0), (0, 0, .05)), Scale=1/joint, Mortar_Size=.012, offset=0., out=1); c = n.mix(e, c, (.04, .036, .03)); H = n.add(H, n.mul(e, -1.)); ck = n('ShaderNodeTexVoronoi', n('ShaderNodeVectorMath', pos, n.v('SCALE', n('ShaderNodeTexNoise', pos, Scale=.5, Detail=4., out=1), None)), Scale=.16, feature='DISTANCE_TO_EDGE'); c = n.mix(n.mul(n.ss(ck, .012, .0), .7), c, (.05, .045, .038))
    if rust: r = n.ss(n.add(n.mul(n.noise(.9, pos, 8., .7), .65), n.mul(run, .35)), .62-.16*rust, .74-.12*rust); c = n.mix(r, c, n.mix(fine, (.115, .040, .014), (.22, .095, .035))); ro = n.lerp(r, rough, .92)
    if tin: H = n.add(H, n.mul(n.f('SINE', n.mul(n.add(q[0], q[1]), 2*math.pi/tin)), 1.1))
    if burnt: c = n.mix(n('ShaderNodeAttribute', attribute_name='fly', out=2), c, n.mix(1., burnt, n('ShaderNodeCombineColor', k, k, k), 'MULTIPLY'))          # black only once the fire has torn it off
    return n.end(n.bsdf(Base_Color=c, Roughness=ro, Metallic=metal, Normal=n('ShaderNodeBump', .6, bump, Height=H)))
def road_():
    """asphalt: worn tracks, cracks, patches, faded edge lines"""
    m, n = new('b_road'); pos = n('ShaderNodeNewGeometry').node.outputs['Position']; uv = n('ShaderNodeSeparateXYZ', n('ShaderNodeAttribute', attribute_name='way', out=1)).node.outputs; big, fine = n.noise(.12, pos, 6., .65), n.noise(28., pos, 4., .7); t = uv[1]; c = n.mix(big, (.045, .044, .043), (.105, .100, .092)); w = n.f('ABSOLUTE', t); tr = n.ss(n.f('ABSOLUTE', n.f('SUBTRACT', w, .45)), .22, .05); c = n.mix(n.mul(tr, .45), c, (.035, .034, .033))
    ck = n('ShaderNodeTexVoronoi', n('ShaderNodeVectorMath', pos, n.v('SCALE', n('ShaderNodeTexNoise', pos, Scale=.8, Detail=5., out=1), None)), Scale=.35, feature='DISTANCE_TO_EDGE'); k = n.mul(n.ss(ck, .010, .0), n.ss(big, .42, .58)); c = n.mix(k, c, (.012, .012, .012)); ln = n.mul(n.ss(n.f('ABSOLUTE', n.f('SUBTRACT', w, .90)), .016, .010), n.ss(n.noise(3., pos, 6., .7), .36, .52)); dash = n.mul(n.ss(w, .016, .010), n.f('GREATER_THAN', n.f('FRACT', n.mul(uv[0], 1/9.)), .5)); ln = n.f('MAXIMUM', ln, n.mul(dash, n.ss(n.noise(3., pos, 6., .7), .36, .52))); c = n.mix(n.mul(ln, .8), c, (.52, .50, .44)); dust = n.mul(n.ss(w, .75, 1.02), n.ss(n.noise(.6, pos, 6., .7), .3, .6)); c = n.mix(dust, c, (.27, .205, .145))
    return n.end(n.bsdf(Base_Color=c, Roughness=n.lerp(fine, .72, .95), Normal=n('ShaderNodeBump', .5, .012, Height=n.add(fine, n.mul(k, -3.)))))
def materials_():
    grit('b_wall', (.42, .39, .34)); grit('b_in', (.20, .19, .17), dirt=.8); grit('b_break', (.40, .375, .335), .95, .15, bump=.09); grit('b_roof', (.155, .148, .138), .95, .45, bump=.04); grit('b_block', (.27, .28, .25), dirt=.8); grit('b_house', (.36, .33, .27), dirt=.8); grit('b_pad', (.30, .285, .26), .84, .35, joint=6.); grit('b_tin', (.24, .245, .235), .55, .5, tin=.22, rust=.7, metal=.5); grit('b_white', (.58, .58, .55), .50, .5, rust=.55)
    grit('b_green', (.060, .070, .036), .50, .45, rust=.12); grit('b_enemy', (.075, .085, .045), .55, .45, rust=.10); grit('b_steel', (.24, .24, .235), .5, .5, rust=.5, metal=.6); grit('b_canvas', (.105, .105, .062), .95, .5); grit('b_tyre', (.018, .018, .017), .92, .3); grit('b_dark', (.030, .032, .034), .55, .3); grit('b_wood', (.23, .155, .085), .85, .6); grit('b_bag', (.30, .25, .165), .97, .5, bump=.05); grit('b_stripe', (.45, .06, .03), .6, .4); flat('b_bar', (.09, .042, .022), .75, .7); flat('b_pane', (.012, .017, .020), .06, 0., spec=.8); flat('b_lens', (.55, .57, .55), .12); road_()

# ------------------------------------------------------------------ the building
def panel_box(g, p, mat, dz=0.):
    """one wall panel with its opening, as clean blocks"""
    o, a, b, u, la, lb, th, op, kd = p; M = Matrix((Vector(a), Vector(b), Vector(u))).transposed().to_4x4(); M.translation = Vector(o)
    with g.at(M=M):
        for x0, x1, y0, y1 in ([(0, la, 0, lb)] if op is None else [(0, la, 0, op[2]), (0, la, op[3], lb), (0, op[0], max(0, op[2]), op[3]), (op[1], la, max(0, op[2]), op[3])]):
            if x1-x0 > .05 and y1-y0 > .05: g.box(x0, x1, y0, y1, -th, 0, mat)
KIND = dict(wall='b_wall', roof='b_roof', floor='b_in', block='b_wall', blockroof='b_roof')
def shell():
    """the building as it stands before the bomb"""
    g = Geo(); [panel_box(g, p, KIND[p[-1]]) for p in target.panels()]; return g.obj('Target')
def dress(w):
    """windows, pipes, roof units, mast, steel in the broken concrete: each part belongs to a piece of the wreck and flies with it -> mesh data and the piece every corner belongs to"""
    V, F, M, I, names = [], [], [], [], []; C, kind = w['C'], w['kind']; r = random.Random(8)
    def give(g, i):
        k = sum(len(v) for v in V); V.append(np.array(g.v, float).reshape(-1, 3)); F.extend(tuple(j+k for j in f) for f in g.f)
        for m in g.m: names.append(m) if m not in names else None; M.append(names.index(m))
        I.append(np.full(len(g.v), i))
    near = lambda p, kd: (lambda q: int(q[np.argmin(np.linalg.norm(C[q]-p, axis=1))]))(np.nonzero(np.isin(kind, kd))[0])
    for z, (o, a, b, u, la, lb, th, op, kd) in enumerate(target.panels()):
        if kd not in ('wall', 'block'): continue
        T = Matrix((Vector(a), Vector(b), Vector(u))).transposed().to_4x4(); T.translation = Vector(o); g = Geo(); mid = o+a*la/2
        with g.at(M=T):
            if op is not None and op[1]-op[0] < 5 and op[2] > .5:                          # frame, bars and panes; some panes are open or broken
                x0, x1, y0, y1 = op; n = max(1, round((x1-x0)/1.1)); d = -.16
                for e in (y0, y1-.07): g.box(x0, x1, e, e+.07, d-.05, d+.05, 'b_dark')
                for j in range(n+1): x = x0+(x1-x0-.06)*j/n; g.box(x, x+.06, y0, y1, d-.05, d+.05, 'b_dark')
                for j in range(n):
                    if r.random() < .9: xa, xb = x0+(x1-x0)*j/n+.06, x0+(x1-x0)*(j+1)/n; t = r.uniform(-.012, .012); g.add([(xa, y0+.07, d+t), (xb, y0+.07, d-t), (xb, y1-.07, d-t), (xa, y1-.07, d+t)], [(0, 1, 2, 3)], 'b_pane')
                g.box(x0-.12, x1+.12, y0-.12, y0, -.02, .16, 'b_wall')                       # sill
                if r.random() < .28 and kd == 'wall': xa = r.uniform(x0, x1-.9); g.box(xa, xa+.85, y0-.75, y0-.17, .04, .42, 'b_block'); g.box(xa+.06, xa+.79, y0-.69, y0-.23, .42, .43, 'b_dark')          # air conditioner
            if kd == 'wall' and o[2] < .1 and r.random() < .5: x = r.uniform(.2, la-.2); g.cyl((x, .1, .09), (x, lb, .09), .055, n=8, mat='b_steel')
            if kd == 'wall' and o[2] > 12: g.box(0, la, lb-.10, lb+.62, -.30, .06, 'b_wall'); g.box(-.02, la+.02, lb+.62, lb+.70, -.36, .12, 'b_block')          # parapet
            if kd == 'block' and o[2] > 20: g.box(0, la, lb-.05, lb+.38, -.26, .05, 'b_wall')
        if g.v: q = mid+b*(lb*.92 if o[2] > 12 or kd == 'block' else (op[2]*.5 if op is not None and op[2] > .5 else lb*.5)); give(g, near(q, (kd,)))
    Z = target.BZ
    def roof(x, y, f, kd=('roof',), z=Z): g = Geo(); 0; f(g) if False else None; q = g.at((x, y, z)); q.__enter__(); f(g); q.__exit__(None, None, None); give(g, near(np.array([x, y, z-.2]), kd))
    def unit_(g, l, b, h):
        g.box(-l/2, l/2, -b/2, b/2, .25, h, 'b_white'); [g.box(x-.06, x+.06, -b/2, b/2, 0, .25, 'b_steel') for x in (-l*.35, l*.35)]
        for j in range(max(1, int(l/1.3))): x = -l/2+.65+1.3*j; g.cyl((x, 0, h), (x, 0, h+.16), .5, n=20, mat='b_dark'); g.cyl((x, 0, h+.17), (x, 0, h+.2), .12, n=8, mat='b_steel')
        [g.box(-l/2+.1, l/2-.1, -b/2-.02, -b/2, .35+.12*j, .40+.12*j, 'b_dark') for j in range(int((h-.5)/.12))]
    for x, y, l, b, h in ((-14, -22, 6.2, 2.4, 2.0), (-14, -18.5, 6.2, 2.4, 2.0), (6, -21, 3.6, 2.2, 1.7), (11, -21, 3.6, 2.2, 1.7), (-17, 24, 3.2, 2., 1.5), (16, -12, 2.6, 1.8, 1.4), (-16, 6, 2.4, 1.6, 1.3)): roof(x, y, lambda g: unit_(g, l, b, h))
    roof(8, 14, lambda g: unit_(g, 4.5, 2.2, 1.9), ('blockroof',), Z+8); roof(3, 24, lambda g: unit_(g, 2.6, 2.0, 1.5), ('blockroof',), Z+8)
    for x, y in ((-6, -27), (2, -27), (18, -26), (-19, -8), (19, 0), (-19, 16), (-10, 27)): roof(x, y, lambda g: (g.cyl((0, 0, 0), (0, 0, .9), .16, n=10, mat='b_steel'), g.cyl((0, 0, .9), (0, 0, 1.12), .30, .06, n=12, mat='b_steel')))
    for j in range(12): roof(-10, -26+4.*j, lambda g: (g.cyl((0, -2, .28), (0, 2, .28), .11, n=8, mat='b_steel'), g.cyl((.32, -2, .24), (.32, 2, .24), .07, n=8, mat='b_white'), g.box(-.2, .5, -.08, .08, 0, .16, 'b_block')))          # pipes along the roof
    for j in range(7): roof(-20+6*j, -7.5, lambda g: (g.box(-3, 3, -.14, .14, .16, .30, 'b_steel'), g.box(-.08, .08, -.2, .2, 0, .16, 'b_block')))
    roof(-3, 27.5, lambda g: (g.box(-1.6, 1.6, -1.3, 1.3, 0, 2.3, 'b_wall'), g.box(-1.75, 1.75, -1.45, 1.45, 2.3, 2.45, 'b_roof'), g.box(-1.64, -1.6, -.5, .5, .05, 2.05, 'b_dark')))
    for x, y, h in ((13, 9, 5.5), (13, 21, 7.), (0, 12, 6.2), (1, 27, 4.8)): roof(x, y, lambda g: (g.cyl((0, 0, 0), (0, 0, h), .035, .012, n=6, mat='b_steel'), [g.cyl((0, -.5+.1*k, h*(.55+.08*k)), (0, .5-.1*k, h*(.55+.08*k)), .012, n=5, mat='b_steel') for k in range(5)]), ('blockroof',), Z+8)
    roof(12, 25, lambda g: (g.cyl((0, 0, 0), (0, 0, 1.1), .09, n=8, mat='b_steel'), g.cyl((0, 0, 1.2), (.5, -.3, 1.45), .10, 1.3, n=28, mat='b_white')), ('blockroof',), Z+8)
    # lattice mast in five lengths
    mast = []; mx, my, mh, w0 = -8., 12., 34., 1.35
    for k in range(5):
        g = Geo(); a, b = mh*k/5, mh*(k+1)/5; wd = lambda z: w0*(1-.80*z/mh)
        with g.at((mx, my, Z)):
            P = lambda j, z: (wd(z)*math.cos(TAU*j/3), wd(z)*math.sin(TAU*j/3), z); n = 3+k
            for j in range(3):
                g.cyl(P(j, a), P(j, b), .07-.008*k, n=6, mat='b_stripe' if k % 2 else 'b_white')
                for i in range(n): z0, z1 = a+(b-a)*i/n, a+(b-a)*(i+1)/n; g.cyl(P(j, z0), P(j+1, z1), .028, n=4, mat='b_steel', cap=False); g.cyl(P(j, z1), P(j+1, z1), .024, n=4, mat='b_steel', cap=False)
            if k in (2, 3): [g.cyl((.7, .3*s, b-1.5), (1.1, .3*s, b-1.3), .10, .75, n=24, mat='b_white') for s in (1,)]
            if k == 4: g.cyl((0, 0, b), (0, 0, b+3.4), .035, .01, n=6, mat='b_steel'); [g.cyl((0, 0, b-.6-.7*i), (0, 1.1, b-.6-.7*i), .02, n=5, mat='b_steel') for i in range(5)]
        mast.append((g, (mx, my, Z+(a+b)/2), k))
    # reinforcing steel sticks out where concrete broke
    for i in np.nonzero(np.isin(kind, ('wall', 'floor', 'roof', 'block')) & (w['S'] > 1.7))[0][::2]:
        q = w['V'][w['I'] == i]; c, u = C[i], w['N'][i]; a = np.cross(u, [0, 0, 1.]) if abs(u[2]) < .9 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(u, a); ea, eb = (np.abs((q-c)@k).max() for k in (a, b)); g = Geo()
        for d, e, s in ((a, ea, b), (b, eb, a)):
            for j in range(-1, 2): p = c-u*.03+s*j*.42*(eb if d is a else ea); l0, l1 = e*r.uniform(.7, 1.22), e*r.uniform(.7, 1.22); k = r.uniform(-.16, .16); g.tube([tuple(p-d*l0+u*k), tuple(p-d*l0*.6), tuple(p+d*l1*.6), tuple(p+d*l1-u*k*1.3)], .011, 4, 'b_bar', False)
        give(g, int(i))
    return dict(V=np.concatenate(V), F=F, M=np.array(M), I=np.concatenate(I), names=names, mast=mast)
TAU = 2*math.pi
def raw(name, V, F, M, mats):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], F); [me.materials.append(bpy.data.materials[m]) for m in mats]; me.polygons.foreach_set('material_index', np.asarray(M, np.int32)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
IN = -.0885                                                            # the bomb goes through the roof
class Wreck:
    """building, whole or in pieces, at any moment; t = seconds after the blast"""
    def __init__(s):
        s.w = w = target.wreck(); mast = None; s.d = d = dress(w); k = len(w['C']); C, T0, V0, W0, S, N = [], [], [], [], [], []; r = np.random.default_rng(4); parts = []
        for g, c, j in d['mast']: C.append(c); T0.append(.05+.012*j); V0.append([r.uniform(-14, 14), r.uniform(-14, 14), 20+7*j]); W0.append(r.normal(size=3)*2.2); S.append(3.); N.append([1., 0, 0]); parts.append(np.full(len(g.v), k+j))
        big = dict(C=np.r_[w['C'], C], T0=np.r_[w['T0'], T0], V0=np.r_[w['V0'], V0], W0=np.r_[w['W0'], W0], S=np.r_[w['S'], S], N=np.r_[w['N'], N], V=w['V'], I=w['I']); s.f = target.Flight(big); s.C = big['C']; s.T0 = big['T0']
        for (g, *_), p in zip(d['mast'], parts): o = len(d['V']); d['V'] = np.r_[d['V'], np.array(g.v)]; d['F'] += [tuple(i+o for i in q) for q in g.f]; [d['names'].append(m) for m in g.m if m not in d['names']]; d['M'] = np.r_[d['M'], [d['names'].index(m) for m in g.m]]; d['I'] = np.r_[d['I'], p]
        s.whole = shell(); s.dress = raw('Dress', d['V'], d['F'], d['M'], d['names']); kd = w['kind']; face = np.concatenate([[KIND.get(q, 'b_wall')]*1 for q in kd]); fi = np.array([w['I'][f[0]] for f in w['F']]); mats = ['b_wall', 'b_in', 'b_break', 'b_roof', 'b_soot']; grit('b_soot', (.42, .39, .34), burnt=(.075, .068, .060))
        top = np.isin(kd[fi], ('roof', 'blockroof')); M = np.where(w['M'] == 2, 2, np.where(w['M'] == 1, 1, np.where(top, 3, np.where(kd[fi] == 'floor', 1, 0)))); burnt = (np.random.default_rng(3).random(len(kd)) < .35)[fi]; M = np.where(burnt & (w['M'] < 2), 4, M); s.bits = raw('Bits', w['V'], w['F'], M, mats)
        for o in (s.whole, s.dress, s.bits): o.location = O
        for o, V in ((s.dress, s.d['V']), (s.bits, s.w['V'])): o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); o.data.attributes.new('fly', 'FLOAT', 'POINT'); o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', (np.asarray(V)+[TX, 0, TZ]).astype(np.float32).ravel())
        s.bits.hide_render = True; s.t = None
    def at(s, t, dt=1/960, k=1.):
        """moves everything; velocity goes along so that the open shutter smears it. dt in seconds of the world, k turns metres a second into what the shutter needs"""
        on = t > IN; s.whole.hide_render = on; s.bits.hide_render = not on
        if not on and s.t is not None and s.t <= IN: return
        s.t = t; free = (s.T0 < t+.02).astype(np.float32); P, Q = s.f.at(t); P1, Q1 = s.f.at(t+dt)
        for o, V, I in ((s.dress, s.d['V'], s.d['I']), (s.bits, s.w['V'], s.w['I'])):
            v = V-s.C[I]; a = P[I]+np.einsum('nij,nj->ni', Q[I], v); b = P1[I]+np.einsum('nij,nj->ni', Q1[I], v); o.data.vertices.foreach_set('co', (a if on else V).astype(np.float32).ravel()); o.data.attributes['velocity'].data.foreach_set('vector', ((b-a)*(k/dt) if on else V*0).astype(np.float32).ravel()); o.data.attributes['fly'].data.foreach_set('value', free[I] if on else free[I]*0); o.data.update()

# ------------------------------------------------------------------ vehicles
def wheel(g, x, y, r, w):
    s = 1 if y > 0 else -1
    with g.at((x, y, r), rx=-math.pi/2*s): g.lathe([(r*.62, -w/2), (r*.93, -w/2), (r, -w*.32), (r, w*.32), (r*.93, w/2), (r*.60, w/2), (r*.56, w*.28), (r*.20, w*.24), (r*.18, w*.42), (0, w*.42)], 28, 'b_tyre'); g.cyl((0, 0, w*.2), (0, 0, w*.30), r*.52, n=20, mat='b_green'); [g.cyl((r*.34*math.cos(k), r*.34*math.sin(k), w*.28), (r*.34*math.cos(k), r*.34*math.sin(k), w*.34), r*.045, n=6, mat='b_dark') for k in np.arange(8)*TAU/8]; [g.box(r*.955*math.cos(k)-.03, r*.955*math.cos(k)+.03, r*.955*math.sin(k)-.03, r*.955*math.sin(k)+.03, -w*.46, w*.46, 'b_tyre') for k in np.arange(26)*TAU/26]
def truck(g, load='canvas', c='b_green'):
    """three-axle army lorry, front towards +x"""
    g.box(-3.8, 3.8, -.45, .45, .78, 1.06, 'b_dark'); [g.box(3.95, 4.15, -1.2, 1.2, .58, .88, 'b_dark')]; [wheel(g, x, y, .56, .34) for x in (3.0, -1.55, -2.85) for y in (1.02, -1.02)]; [g.cyl((x, -1., .56), (x, 1., .56), .09, n=8, mat='b_dark') for x in (3.0, -1.55, -2.85)]
    g.prism([(1.62, -1.17), (3.35, -1.17), (3.35, 1.17), (1.62, 1.17)], 1.0, 1.98, c); g.prism([(1.62, -1.17), (3.35, -1.17), (3.35, 1.17), (1.62, 1.17)], 1.98, 2.92, c, poly1=[(1.70, -1.05), (3.0, -1.05), (3.0, 1.05), (1.70, 1.05)]); g.prism([(3.35, -.95), (4.05, -.88), (4.05, .88), (3.35, .95)], .95, 1.92, c, poly1=[(3.35, -.90), (3.98, -.80), (3.98, .80), (3.35, .90)])
    g.add([(3.345, -1.02, 2.06), (3.345, 1.02, 2.06), (3.06, .95, 2.80), (3.06, -.95, 2.80)], [(0, 1, 2, 3)], 'b_pane'); [g.add([(1.95, s*1.165, 2.06), (3.10, s*1.165, 2.06), (2.86, s*1.075, 2.80), (1.95, s*1.075, 2.80)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)], 'b_pane') for s in (-1, 1)]
    [g.box(4.05, 4.09, -.62, .62, 1.06+.09*k, 1.11+.09*k, 'b_dark') for k in range(8)]; [g.cyl((4.0, s*.80, 1.32), (4.10, s*.80, 1.32), .13, n=16, mat='b_lens') for s in (-1, 1)]; [g.box(2.45, 3.55, s*1.05-.14, s*1.05+.14, 1.16, 1.22, c) for s in (-1, 1)]; [(g.cyl((3.3, s*1.15, 2.0), (3.45, s*1.42, 2.25), .015, n=5, mat='b_dark'), g.box(3.42, 3.48, s*1.42-.10, s*1.42+.10, 2.05, 2.5, 'b_dark')) for s in (-1, 1)]; g.cyl((1.45, .95, 1.1), (1.45, .95, 3.05), .06, n=8, mat='b_steel'); g.box(.7, 1.35, -1.2, -.65, .62, 1.05, c); g.cyl((.2, 1.0, .82), (1.3, 1.0, .82), .27, n=16, mat=c)
    if load == 'canvas':
        g.box(-3.9, 1.1, -1.22, 1.22, 1.06, 1.22, c); [g.box(-3.9, 1.1, s*1.2-.035, s*1.2+.035, 1.22, 1.85, c) for s in (-1, 1)]; g.box(-3.93, -3.86, -1.2, 1.2, 1.22, 1.85, c); t = [math.pi*k/12 for k in range(13)]; xs = [-3.88+4.94*k/24 for k in range(25)]; g.grid([[(x, 1.24*math.cos(q), 1.82+1.28*math.sin(q)*(1-.045*math.sin((x+3.88)/4.94*math.pi*4)**2)+.02*R.uniform(-1, 1)) for q in t] for x in xs], 'b_canvas'); g.add([(-3.88, 1.24*math.cos(q), 1.82+1.26*math.sin(q)) for q in t], [tuple(range(13))], 'b_canvas')
    elif load == 'tank':
        t = [TAU*k/28 for k in range(28)]; g.loft([[(x, 1.18*k*math.cos(q), 2.02+.86*k*math.sin(q)) for q in t] for x, k in ((-4.0, .80), (-3.9, .97), (-3.8, 1.), (1.0, 1.), (1.12, .97), (1.2, .80))], 'b_white'); [g.box(-3.7, .9, s*.6-.1, s*.6+.1, 1.06, 1.5, c) for s in (-1, 1)]; [g.cyl((x, 0, 2.86), (x, 0, 3.05), .28, n=16, mat='b_steel') for x in (-2.7, -.1)]; g.box(-3.6, .8, -.35, .35, 2.90, 2.93, 'b_steel'); g.loft([[(x, 1.195*math.cos(q), 2.02+.875*math.sin(q)) for q in t] for x in (-1.5, -1.2)], 'b_stripe', False, False)
def launcher(g):
    """missile lorry: four axles, cab, jacks on the ground, and a turning frame with six launch tubes (their own part)"""
    c = 'b_enemy'; g.box(-5.0, 5.2, -.55, .55, .95, 1.35, 'b_dark'); [wheel(g, x, y, .64, .42) for x in (4.6, 2.7, -2.4, -4.1) for y in (1.25, -1.25)]; [g.cyl((x, -1.2, .64), (x, 1.2, .64), .11, n=8, mat='b_dark') for x in (4.6, 2.7, -2.4, -4.1)]; g.box(-5.1, 3.2, -1.5, 1.5, 1.35, 1.62, c); [g.box(x0, x1, s*1.28-.24, s*1.28+.24, .80, 1.35, c) for s in (-1, 1) for x0, x1 in ((-1.4, -.1), (.1, 1.7))]
    g.prism([(3.3, -1.45), (5.9, -1.45), (5.9, 1.45), (3.3, 1.45)], 1.15, 2.05, c, poly1=[(3.3, -1.45), (6.0, -1.40), (6.0, 1.40), (3.3, 1.45)]); g.prism([(3.3, -1.45), (6.0, -1.40), (6.0, 1.40), (3.3, 1.45)], 2.05, 3.05, c, poly1=[(3.35, -1.32), (5.55, -1.28), (5.55, 1.28), (3.35, 1.32)]); g.add([(6.01, -1.25, 2.15), (6.01, 1.25, 2.15), (5.60, 1.15, 2.92), (5.60, -1.15, 2.92)], [(0, 1, 2, 3)], 'b_pane'); g.box(5.79, 5.83, -.04, .04, 2.15, 2.95, c); [g.add([(4.3, s*1.445, 2.15), (5.7, s*1.42, 2.15), (5.35, s*1.33, 2.9), (4.3, s*1.335, 2.9)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)], 'b_pane') for s in (-1, 1)]; [g.cyl((5.98, s*1.1, 1.62), (6.05, s*1.1, 1.62), .13, n=16, mat='b_lens') for s in (-1, 1)]; g.box(5.95, 6.15, -1.4, 1.4, .85, 1.2, 'b_dark'); [g.box(5.97, 6.02, -.7, .7, 1.35+.09*k, 1.40+.09*k, 'b_dark') for k in range(6)]
    for x in (3.0, -4.95):          # jacks
        for s in (-1, 1): g.box(x-.12, x+.12, s*1.3, s*1.9, 1.20, 1.40, c); g.cyl((x, s*1.85, .10), (x, s*1.85, 1.75), .09, n=10, mat='b_steel'); g.cyl((x, s*1.85, 0), (x, s*1.85, .10), .30, n=16, mat='b_dark')
    g.box(1.9, 3.15, -1.35, 1.35, 1.62, 2.9, c); [g.box(1.88, 1.92, -1.2+.62*k, -.75+.62*k, 1.8, 2.7, 'b_dark') for k in range(4)]; g.rail([(1.95, -1.3, 2.9), (3.1, -1.3, 2.9), (3.1, 1.3, 2.9), (1.95, 1.3, 2.9)], .5, .9, 'b_steel', 1, .018); g.cyl((-.8, 0, 1.62), (-.8, 0, 2.05), 1.05, n=36, mat='b_dark')
    with g.part('tubes', (-.8, 0, 2.6)):
        g.box(-1.5, -.1, -1.5, 1.5, 2.02, 2.22, c); [g.prism([(-1.35, s*1.5-.08), (-.25, s*1.5-.08), (-.25, s*1.5+.08), (-1.35, s*1.5+.08)], 2.2, 3.1, c) for s in (-1, 1)]
        for y in (-1.02, 0, 1.02):
            for z in (2.72, 3.74):
                x0, x1 = -4.4, 2.8; g.box(x0, x1, y-.44, y+.44, z-.44, z+.44, c); [g.box(x-.05, x+.05, y-.49, y+.49, z-.49, z+.49, c) for x in np.linspace(x0+.1, x1-.1, 9)]; g.box(x1, x1+.05, y-.40, y+.40, z-.40, z+.40, 'b_canvas'); g.box(x0-.05, x0, y-.40, y+.40, z-.40, z+.40, 'b_dark'); [g.cyl((x1+.03, y+a*.42, z+b*.42), (x1+.09, y+a*.42, z+b*.42), .035, n=6, mat='b_steel') for a in (-1, 1) for b in (-1, 1)]; g.box(-1.0, -.4, y-.445, y+.445, z-.1, z+.1, 'b_stripe')
        [g.cyl((-1.2, s*.7, 2.15), (.9, s*.7, 2.35), .09, n=10, mat='b_steel') for s in (-1, 1)]; g.tube([(-4.2, .5, 2.2), (-3, .52, 2.12), (-1.6, .5, 2.18)], .04, 6, 'b_tyre')

# ------------------------------------------------------------------ houses, tanks, yard
def house(g, l, w, h, seed, kind='block'):
    """barracks or shed: plinth, windows on all sides, doors, eaves, gable or flat roof, gutters"""
    r = random.Random(seed); wall = 'b_house' if kind == 'gable' else 'b_block'
    for q, (a, b) in enumerate(((l, w), (w, l), (l, w), (w, l))):
        with g.at((0, 0, 0), rz=q*math.pi/2):
            H = []; n = max(2, int(a/4.2)); door = r.randrange(n) if q % 2 == 0 else -1
            for k in range(n):
                x = -a/2+a*(k+.5)/n; H += [(x-1.5, x+1.5, .02, min(3.6, h-1.2))] if k == door and kind != 'gable' else [(x-.6, x+.6, .02, 2.2)] if k == door else [(x-.85, x+.85, z+1.1, z+2.35) for z in (np.arange(max(1, int(h/3.6)))*3.4)] if r.random() < .85 else []
            with g.at((0, -b/2, 0)):
                g.wall(-a/2, a/2, 0, h, H, wall, .25)
                for x0, x1, z0, z1 in H: g.add([(x0, .2, z0), (x1, .2, z0), (x1, .2, z1), (x0, .2, z1)], [(0, 1, 2, 3)], 'b_pane' if z0 > .5 else 'b_green'); (g.box(x0-.08, x1+.08, -.10, .05, z0-.10, z0, wall), g.box((x0+x1)/2-.03, (x0+x1)/2+.03, .15, .2, z0, z1, 'b_dark'), g.box(x0, x1, .15, .2, (z0+z1)/2-.03, (z0+z1)/2+.03, 'b_dark')) if z0 > .5 else None
                g.box(-a/2-.06, a/2+.06, -.06, .05, 0, .5, 'b_wall')
    if kind == 'gable': k = w*.26; e = .55; g.grid([[(x, -w/2-e, h-.12), (x, 0, h+k), (x, w/2+e, h-.12)] for x in np.linspace(-l/2-e, l/2+e, 9)], 'b_tin', flip=True); g.grid([[(x, -w/2-e, h-.20), (x, 0, h+k-.08), (x, w/2+e, h-.20)] for x in (-l/2-e, l/2+e)], 'b_tin'); [g.add([(s*l/2, -w/2, h), (s*l/2, w/2, h), (s*l/2, 0, h+k)], [(0, 1, 2) if s > 0 else (2, 1, 0)], wall) for s in (-1, 1)]; [g.cyl((-l/2-e, s*(w/2+e), h-.2), (l/2+e, s*(w/2+e), h-.2), .07, n=8, mat='b_steel') for s in (-1, 1)]
    else:
        g.box(-l/2, l/2, -w/2, w/2, h-.3, h, 'b_roof'); [g.box(-l/2-.1, l/2+.1, s*w/2-.15, s*w/2+.15, h, h+.5, wall) for s in (-1, 1)]; [g.box(s*l/2-.15, s*l/2+.15, -w/2, w/2, h, h+.5, wall) for s in (-1, 1)]
        for _ in range(int(l*w/160)+1): x, y = r.uniform(-l*.4, l*.4), r.uniform(-w*.36, w*.36); a, b = r.uniform(1.2, 3.4), r.uniform(1.1, 2.2); g.box(x-a/2, x+a/2, y-b/2, y+b/2, h+.2, h+r.uniform(1.2, 2.1), 'b_white'); g.cyl((x+a, y, h), (x+a, y, h+1.3), .14, n=8, mat='b_steel')
def tank(g, r=10., h=11.):
    """standing fuel tank with a winding stair"""
    g.lathe([(r, 0), (r, h)], 72, 'b_white', True, False); g.box(-r-.6, r+.6, -r-.6, r+.6, -.2, .12, 'b_pad'); [g.lathe([(r, z), (r+.05, z), (r+.05, z+.09), (r, z+.09)], 72, 'b_white', False, False) for z in np.arange(1.8, h, 1.83)]; N = 44; P = []
    for k in range(N): a = 2.6+k*.035; z = h*(k+1)/N; c, s = math.cos(a), math.sin(a); g.add([((r+.08)*c, (r+.08)*s, z), ((r+.95)*c, (r+.95)*s, z), ((r+.95)*math.cos(a+.032), (r+.95)*math.sin(a+.032), z), ((r+.08)*math.cos(a+.032), (r+.08)*math.sin(a+.032), z)], [(0, 1, 2, 3)], 'b_steel'); P.append(((r+.95)*c, (r+.95)*s, z))
    g.rail(P[::4], 1.05, 2., 'b_steel', 2, .022); g.tube([(r-.3, 0, .9), (r+1.2, 0, .9), (r+1.2, 0, .35), (r+4.6, 0, .35)], .16, 10, 'b_steel'); g.cyl((r+1.2, 0, .9), (r+1.2, 0, 1.5), .05, n=6, mat='b_stripe'); g.lathe([(.30, 1.5)], 12, 'b_stripe') if False else None
def lid(g, r=10., h=0.): g.lathe([(r+.12, -.12), (r+.12, .06), (r*.7, .55), (r*.35, .85), (.01, .95)], 72, 'b_white'); g.rail([((r-.2)*math.cos(a), (r-.2)*math.sin(a), .08) for a in np.arange(0, TAU, TAU/24)], 1.05, 3., 'b_steel', 2, .022, True); g.cyl((3, 2, .5), (3, 2, 1.5), .35, n=16, mat='b_steel'); g.cyl((-4, 1, .5), (-4, 1, 1.2), .22, n=12, mat='b_steel')
def small_tank(g): g.cyl((-3.5, 0, 1.9), (3.5, 0, 1.9), 1.45, n=36, mat='b_white'); [g.cyl((s*3.5, 0, 1.9), (s*3.85, 0, 1.9), 1.45, .9, n=36, mat='b_white') for s in (-1, 1)]; [g.box(x-.2, x+.2, -1.2, 1.2, 0, 1.0, 'b_pad') for x in (-2.2, 2.2)]; g.cyl((0, 0, 3.3), (0, 0, 3.6), .3, n=16, mat='b_steel'); g.tube([(1.5, 0, 3.3), (1.5, 0, 3.7), (1.5, 1.7, 3.7), (1.5, 1.7, .3), (1.5, 4, .3)], .07, 8, 'b_steel'); g.cyl((-.9, 0, 1.9), (-.7, 0, 1.9), 1.465, n=36, mat='b_stripe', cap=False)
def dish(g):
    """search radar: curved lattice on a turning head, slowly going round"""
    P = lambda u, v: (.55*(u*u*.09+v*v*.16)-.2, u*3.4, v*1.35+1.9); U, V_ = np.linspace(-1, 1, 25), np.linspace(-1, 1, 9); P = lambda u, v: (.9*(u*u)+.35*v*v, u*3.6, v*1.35+2.0)
    for v in V_: g.tube([P(u, v) for u in U], .022, 5, 'b_white')
    for u in U: g.tube([P(u, v) for v in V_], .018, 5, 'b_white')
    for v in (-1, 0, 1): g.tube([(P(u, v)[0]-.16, *P(u, v)[1:]) for u in U], .05, 6, 'b_steel')
    g.box(-.55, .35, -.6, .6, 0, 1.15, 'b_enemy'); [g.cyl((-.2, s*.4, .6), (P(s*.55, -.4)[0]-.1, *P(s*.55, -.4)[1:]), .06, n=8, mat='b_steel') for s in (-1, 1)]; g.tube([(.1, 0, .9), (1.8, 0, .9), (2.6, 0, 1.6)], .05, 6, 'b_steel'); g.box(2.5, 2.75, -.35, .35, 1.6, 2.1, 'b_dark')
def slab(name, x, y, l, w, a, mat, z=.10, n=1):
    """paved strip with its own length and width coordinates"""
    k = max(2, int(l/6)); c, s = math.cos(rad(a)), math.sin(rad(a)); V, U = [], []
    for i in range(-1, k+2):
        for j, zz in ((-1.03, -.25), (-1, z), (-.5, z+.03), (0, z+.05), (.5, z+.03), (1, z), (1.03, -.25)): p, q = -l/2+l*min(max(i, 0), k)/k+(.2 if i > k else -.2 if i < 0 else 0), j*w/2; zz = -.25 if i in (-1, k+1) else zz; V.append((x+p*c-q*s, y+p*s+q*c, zz)); U.append((p+l/2, j, 0))
    o = raw(name, V, [(i*7+j, (i+1)*7+j, (i+1)*7+j+1, i*7+j+1) for i in range(k+2) for j in range(6)], np.zeros((k+2)*6), [mat]); at = o.data.attributes.new('way', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array(U, np.float32).ravel()); o.location = O; return o
def put(name, f, *a, at=(0, 0, 0), rz=0., rig=False, **k):
    g = Geo(); f(g, *a, **k)
    if rig: d = g.rig(name); o = d[None]
    else: o = g.obj(name)
    o.location = (O[0]+at[0], O[1]+at[1], O[2]+at[2]); o.rotation_euler = (0, 0, rad(rz)); return d if rig else o
def yard(g):
    """what lies about: fence, lamps, barrels, crates, sandbags, blocks, poles with wires"""
    for (x0, y0), (x1, y1) in (((-215, -205), (250, -205)), ((-215, -205), (-215, -70)), ((-215, -34), (-215, 200)), ((-215, 200), (250, 200)), ((250, -205), (250, 200))):
        n = int(math.dist((x0, y0), (x1, y1))/3.2); u = Vector((x1-x0, y1-y0, 0)).normalized(); w = Vector((-u.y, u.x, 0))
        for i in range(n+1): p = Vector((x0, y0, 0)).lerp(Vector((x1, y1, 0)), i/n); g.cyl(p, p+Vector((0, 0, 2.5)), .045, n=6, mat='b_steel'); g.cyl(p+Vector((0, 0, 2.5)), p+w*.35+Vector((0, 0, 2.9)), .03, n=5, mat='b_steel')
        for z, o in [(.1+.3*k, 0) for k in range(9)]+[(2.62, .1), (2.75, .22), (2.88, .33)]: g.cyl(Vector((x0, y0, z))+w*o, Vector((x1, y1, z))+w*o, .007, n=3, mat='b_steel', cap=False)
    for x, y, a in [(-196+44*k, -43.5+3.1*k*-1, 0) for k in range(6)]+[(-74, -50, 1), (-74, 10, 1), (-74, 55, 1), (40, -52, 0), (90, 46, 0)]:
        g.cyl((x, y, 0), (x, y, 7.6), .09, .055, n=8, mat='b_steel'); g.tube([(x, y, 7.5), (x, y-.4, 7.9), (x, y-1.7, 8.0)], .035, 6, 'b_steel'); g.box(x-.14, x+.14, y-2.2, y-1.5, 7.92, 8.06, 'b_white'); g.box(x-.25, x+.25, y-.25, y+.25, 0, .25, 'b_pad')
    for x, y, n in ((-40, -46, 9), (-37, -44, 5), (-64, 38, 7), (52, 50, 8), (-60, -88, 6), (-108, -58, 5)):
        for _ in range(n): a, b = x+R.uniform(-2.2, 2.2), y+R.uniform(-1.6, 1.6); m = R.choice(('b_steel', 'b_green', 'b_stripe')); g.cyl((a, b, .1), (a, b, .98), .29, n=20, mat=m); [g.cyl((a, b, z), (a, b, z+.03), .305, n=20, mat=m) for z in (.1, .38, .66, .95)]
    for x, y, n in ((-50, -50, 8), (-66, 26, 6), (-30, 42, 9), (30, -50, 7), (-98, -62, 5)):
        for _ in range(n):
            s = R.uniform(.7, 1.4); 
            with g.at((x+R.uniform(-3, 3), y+R.uniform(-2, 2), .1), rz=R.uniform(0, 3)): g.box(-s/2, s/2, -s/2, s/2, 0, s*.8, 'b_wood'); [g.box(-s/2-.03, s/2+.03, -s/2-.03, s/2+.03, z, z+.09, 'b_wood') for z in (0, s*.8-.09)]; [g.box(a-.05, a+.05, -s/2-.03, s/2+.03, 0, s*.8, 'b_wood') for a in (-s/2+.03, s/2-.03)]
    def bags(x, y, rr, a0, a1, rows=5):
        for z in range(rows):
            for k in range(int(rr*(a1-a0)/.62)):
                a = a0+(k+.5*(z % 2))*.62/rr; q = [TAU*j/8 for j in range(8)]
                with g.at((x+rr*math.cos(a), y+rr*math.sin(a), .12+.17*z), rz=a+math.pi/2+R.uniform(-.1, .1)): g.loft([[(u, .17*s*math.cos(t), .095*s*math.sin(t)) for t in q] for u, s in ((-.33, .35), (-.27, .9), (0, 1.05), (.27, .9), (.33, .35))], 'b_bag')
    bags(-90, -80, 3.2, -2.6, 1.6); bags(-28, -36, 2.8, 2.2, 6.0); bags(-28, 36, 2.8, .4, 4.2); bags(GUNS[0][0]+4, GUNS[0][1]+18, 3.4, .2, 4.4)
    for k in range(9): x, y = -80+R.uniform(-.2, .2), -46+3.1*k-14*(k > 4); g.prism([(x-.3, y-1.2), (x+.3, y-1.2), (x+.3, y+1.2), (x-.3, y+1.2)], .1, .42, 'b_wall', poly1=[(x-.22, y-1.2), (x+.22, y-1.2), (x+.22, y+1.2), (x-.22, y+1.2)]); g.prism([(x-.12, y-1.2), (x+.12, y-1.2), (x+.12, y+1.2), (x-.12, y+1.2)], .42, 1.0, 'b_wall')
    pts = [(-215+46*k, 72+12*math.sin(k*1.3), 0) for k in range(4)]+[(-34, 88, 0)]
    for p, q in zip(pts, pts[1:]): [g.tube([(p[0]+(q[0]-p[0])*t, p[1]+o+(q[1]-p[1])*t, 9.0-1.5*4*t*(1-t)) for t in np.linspace(0, 1, 15)], .012, 4, 'b_dark', False) for o in (-.9, 0, .9)]
    for x, y, _ in pts: g.cyl((x, y, 0), (x, y, 9.6), .15, .10, n=10, mat='b_wood'); g.box(x-.06, x+.06, y-1.1, y+1.1, 8.75, 8.90, 'b_wood'); [g.cyl((x, y+o, 8.9), (x, y+o, 9.05), .05, n=8, mat='b_white') for o in (-.9, 0, .9)]
HOUSES = [(110, 95, 70, 34, 11, 12, 'block'), (95, -105, 60, 30, 10, -8, 'block'), (-70, 130, 40, 18, 5.4, 30, 'gable'), (-95, -150, 30, 14, 4.6, -20, 'gable'), (30, 165, 34, 16, 5.2, 0, 'gable'), (170, 0, 40, 60, 11, 0, 'block'), (-170, 60, 14, 9, 3.6, 15, 'gable'), (-190, 88, 12, 8, 3.4, 40, 'gable'), (40, -190, 46, 18, 5.2, 5, 'gable'), (-150, 150, 26, 12, 4.4, -12, 'gable'), (150, -170, 30, 14, 4.8, 20, 'gable'), (215, 120, 30, 16, 5., 70, 'gable')]
def build():
    """everything on the ground of the base -> the moving parts"""
    materials_(); B = dict(wreck=Wreck()); [put('House%d' % i, house, l, w, h, i, k, at=(x, y, 0), rz=a) for i, (x, y, l, w, h, a, k) in enumerate(HOUSES)]
    slab('Road0', -190, -52, 330, 11, -4, 'b_road'); slab('Road1', -20, -62.5, 90, 11, 0, 'b_road'); slab('Road2', 120, -58, 190, 9, 3, 'b_road', .09); slab('Yard', -52, 0, 42, 122, 0, 'b_pad', .11); slab('Pad0', *GUNS[0], 40, 34, 0, 'b_pad', .06); slab('Pad1', *GUNS[1], 30, 24, 0, 'b_pad', .06); slab('Pad2', *GUNS[2], 30, 24, 0, 'b_pad', .06); slab('Around', 0, 0, 60, 76, 0, 'b_pad', .07); slab('Farm', 71, 79, 66, 64, 0, 'b_pad', .05)
    B['guns'] = [put('Gun%d' % i, launcher, at=(x, y, .1), rig=True) for i, (x, y) in enumerate(GUNS)]; [put('Lorry%d' % i, truck, l, at=(x, y, .16), rz=a) for i, (x, y, a, l) in enumerate(((-118, -46, 172., 'canvas'), (-104.5, -48.2, 178., 'canvas'), (-84, -59, 12., 'canvas'), (-60, 30, 92., 'canvas'), (-60, 40, 88., 'canvas'), (60, -46, 186., 'canvas')))]
    B['tankers'] = [put('Tanker%d' % i, truck, 'tank', at=(x, y, .16), rz=a) for i, ((x, y, _), a) in enumerate(zip(blaze.TRUCKS, (184., 176.)))]; B['tanks'] = [(put('Tank%d' % i, tank, at=(58+26*(i % 2), 66+26*(i//2), .1), rz=80.*i), put('Lid%d' % i, lid, at=(58+26*(i % 2), 66+26*(i//2), 11.1), rz=80.*i)) for i in range(4)]; B['store'] = [put('Store%d' % i, small_tank, at=(x, y, .05), rz=62.) for i, (x, y, _) in enumerate(blaze.DEPOT)]
    put('Tower', lambda g: (g.prism([(-3.2, -3.2), (3.2, -3.2), (3.2, 3.2), (-3.2, 3.2)], 0, 12.5, 'b_block', poly1=[(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)]), g.box(-3.6, 3.6, -3.6, 3.6, 12.5, 13.0, 'b_wall'), g.rail([(-3.5, -3.5, 13), (3.5, -3.5, 13), (3.5, 3.5, 13), (-3.5, 3.5, 13)], 1.1, 1.4, 'b_steel', 2, .022, True), g.ladder((-3.3, .6, .1), (-2.66, .6, 13.), .5, 'b_steel', (-1, 0, 0)), g.cyl((0, 0, 13), (0, 0, 14.6), .7, n=24, mat='b_enemy')), at=(-60, 96, 0)); B['dish'] = put('Dish', dish, at=(-60, 96, 14.6)); put('Things', yard)
    for o in [q for q in bpy.data.objects if q.type == 'MESH' and q.name.split('0')[0] in ('House', 'Things')]: 0
    return B
