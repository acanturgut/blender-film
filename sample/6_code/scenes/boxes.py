"""The mission in boxes: the real jets, everything else as plain blocks, drawn fast with EEVEE along the flight paths and the camera of mission.py.
python 6_code/scenes/boxes.py <A|B|C> <folder> [first last step] [w=1920 spp=12]   A = ship's world up to the cloud, B = island, C = landing"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, sys, os, math, numpy as np

from mathutils import Matrix, Vector
import mission as X, layout as L
from mission import ss, unit, W, HZ, UP, TX, TZ
a = sys.argv[sys.argv.index('--')+1:]; opt = dict(q.split('=') for q in a if '=' in q); a = [q for q in a if '=' not in q]; SEG, OUT = a[0], a[1]; os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; new = bpy.data.objects.new; link = sc.collection.objects.link
SUN = unit(np.array([.9, .36, .27])) if SEG == 'B' else np.array([-.48407, .83844, .25038])          # the island burns against the light; the ship keeps the sun of the film
HAZE, ZEN = ((.60, .60, .62), (.07, .19, .44)) if SEG == 'B' else ((.60, .62, .64), (.10, .22, .46))

# ------------------------------------------------------------------ paint
def mat(n, col=(.5, .5, .5), rough=.85, emit=0., alpha=1., kind=None, far=13000.):
    """matt paint that fades into the haze with distance"""
    m = bpy.data.materials.new(n); nt = m.node_tree; N, K = nt.nodes, nt.links.new; N.clear(); o = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Roughness'].default_value = rough; b.inputs['Base Color'].default_value = (*col, 1); out = b.outputs[0]
    if kind == 'attr':                                                 # smoke, fire, flares: colour and glow come with the mesh
        at, so, lo = (N.new('ShaderNodeAttribute') for _ in range(3)); at.attribute_name, so.attribute_name, lo.attribute_name = 'tint', 'soft', 'loc'; n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.7; n1.inputs['Detail'].default_value = 3; K(lo.outputs['Vector'], n1.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .34, .62; K(n1.outputs[0], r.inputs[0]); f = N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .5
        mm = lambda op, x, y: (lambda q: (setattr(q, 'operation', op), [K(v, q.inputs[i]) if not isinstance(v, (int, float)) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((x, y))], q.outputs[0])[-1])(N.new('ShaderNodeMath')); edge = mm('POWER', mm('SUBTRACT', 1., f.outputs['Facing']), 1.5); al = mm('MULTIPLY', mm('MULTIPLY', edge, so.outputs['Fac']), mm('ADD', mm('MULTIPLY', r.outputs[0], .75), .35)); hot = mm('MULTIPLY', at.outputs['Alpha'], mm('ADD', mm('MULTIPLY', r.outputs[0], 1.1), .15)); K(at.outputs['Color'], b.inputs['Base Color']); K(at.outputs['Color'], b.inputs['Emission Color']); K(hot, b.inputs['Emission Strength']); t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); mc = N.new('ShaderNodeClamp'); K(al, mc.inputs[0]); K(mc.outputs[0], mx.inputs[0]); K(t.outputs[0], mx.inputs[1]); K(out, mx.inputs[2]); K(mx.outputs[0], o.inputs[0]); m.surface_render_method = 'DITHERED'; m.use_backface_culling = True; return m
    elif kind == 'cloud':
        g = N.new('ShaderNodeNewGeometry'); n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .012; n1.inputs['Detail'].default_value = 5; K(g.outputs['Position'], n1.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = (.36, .60) if SEG != 'A' else (.16, .50); K(n1.outputs[0], r.inputs[0]); f = N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .5; e = N.new('ShaderNodeMath'); e.operation = 'SUBTRACT'; e.inputs[0].default_value = 1.; K(f.outputs['Facing'], e.inputs[1]); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; K(e.outputs[0], q.inputs[0]); K(r.outputs[0], q.inputs[1]); t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); K(q.outputs[0], mx.inputs[0]); K(t.outputs[0], mx.inputs[1]); b.inputs['Emission Color'].default_value = (*HAZE, 1); b.inputs['Emission Strength'].default_value = .35; K(out, mx.inputs[2]); K(mx.outputs[0], o.inputs[0]); m.surface_render_method = 'DITHERED'; m.use_backface_culling = True; return m
    elif kind == 'rock':
        # layers of stone in the walls, dry grass where it is flat: they show how fast we go
        g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); r = N.new('ShaderNodeValToRGB'); K(g.outputs['Normal'], s.inputs[0]); K(s.outputs[2], r.inputs[0]); r.color_ramp.elements[0].position = .72; r.color_ramp.elements[0].color = (0, 0, 0, 1); r.color_ramp.elements[1].position = .93; r.color_ramp.elements[1].color = (1, 1, 1, 1)
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.006, .006, .16); n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.; n1.inputs['Detail'].default_value = 5; K(g.outputs['Position'], mp.inputs[0]); K(mp.outputs[0], n1.inputs[0]); l = N.new('ShaderNodeValToRGB'); e = l.color_ramp.elements; e[0].position = .36; e[0].color = (.085, .060, .045, 1); e[1].position = .66; e[1].color = (.40, .30, .21, 1); q = e.new(.47); q.color = (.23, .155, .105, 1); q = e.new(.53); q.color = (.15, .115, .09, 1); K(n1.outputs[0], l.inputs[0])
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .02; n2.inputs['Detail'].default_value = 7; K(g.outputs['Position'], n2.inputs[0]); q = N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = .38; q.color_ramp.elements[0].color = (.075, .085, .035, 1); q.color_ramp.elements[1].position = .62; q.color_ramp.elements[1].color = (.24, .20, .115, 1); K(n2.outputs[0], q.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; K(r.outputs[0], mx.inputs[0]); K(l.outputs[0], mx.inputs[6]); K(q.outputs[0], mx.inputs[7]); K(mx.outputs[2], b.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 3.; bp.inputs['Strength'].default_value = .55; n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = .09; n3.inputs['Detail'].default_value = 6; K(g.outputs['Position'], n3.inputs[0]); K(n3.outputs[0], bp.inputs['Height']); K(bp.outputs[0], b.inputs['Normal'])
    elif kind == 'sea':
        tc = N.new('ShaderNodeNewGeometry'); n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .055; n1.inputs['Detail'].default_value = 7; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, .45, 1); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 5.; bp.inputs['Strength'].default_value = .5; K(tc.outputs['Position'], mp.inputs[0]); K(mp.outputs[0], n1.inputs[0]); K(n1.outputs[0], bp.inputs['Height']); K(bp.outputs[0], b.inputs['Normal'])
        r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .60; r.color_ramp.elements[0].color = (*col, 1); r.color_ramp.elements[1].position = .72; r.color_ramp.elements[1].color = (.55, .60, .62, 1); K(n1.outputs[0], r.inputs[0]); K(r.outputs[0], b.inputs['Base Color'])
    elif kind == 'jet':                                                # the leader is red along the back, like the real one
        tc = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); K(tc.outputs['Object'], s.inputs[0]); g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 2.62; K(s.outputs[2], g.inputs[0]); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (.42, .025, .02, 1); K(g.outputs[0], mx.inputs[0]); K(mx.outputs[2], b.inputs['Base Color'])
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); f = N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .4; p = N.new('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 3.; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value, q.inputs[2].default_value = .70, alpha; K(f.outputs['Facing'], p.inputs[0]); K(p.outputs[0], q.inputs[0]); K(q.outputs[0], mx.inputs[0]); K(t.outputs[0], mx.inputs[1]); K(out, mx.inputs[2]); out = mx.outputs[0]; m.surface_render_method = 'BLENDED'; m.use_backface_culling = True          # a pane mirrors more sky the flatter one looks at it
    elif far: cd = N.new('ShaderNodeCameraData'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*HAZE, 1); e.inputs[1].default_value = .9; d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = -far; x = N.new('ShaderNodeMath'); x.operation = 'EXPONENT'; f = N.new('ShaderNodeMath'); f.operation = 'SUBTRACT'; f.inputs[0].default_value = 1.; mx = N.new('ShaderNodeMixShader'); K(cd.outputs['View Distance'], d.inputs[0]); K(d.outputs[0], x.inputs[0]); K(x.outputs[0], f.inputs[1]); K(f.outputs[0], mx.inputs[0]); K(out, mx.inputs[1]); K(e.outputs[0], mx.inputs[2]); out = mx.outputs[0]
    K(out, o.inputs[0]); return m
MAT = dict(rock=mat('rock', kind='rock'), sea=mat('sea', (.012, .045, .075), .32, kind='sea', far=16000.), block=mat('block', (.42, .42, .40)), dark=mat('dark', (.05, .055, .06)), inner=mat('inner', (.16, .175, .19)), skin=mat('skin', (.45, .28, .20)), target=mat('target', (.75, .07, .03), .7), pad=mat('pad', (.24, .24, .23)), enemy=mat('enemy', (.75, .33, .03), .6), jet=mat('jet', (.30, .34, .39), .5), lead=mat('lead', (.30, .34, .39), .5, kind='jet'), glass=mat('glass', (.60, .70, .80), .05, emit=.20, alpha=.045), green=mat('green', (.05, 1., .22), emit=3.), fx=mat('fx', kind='attr'), bomb=mat('bomb', (.16, .19, .12), .6), green2=mat('green2', (.03, .22, .07)), yellow=mat('yellow', (.85, .55, .02), emit=.25), white=mat('white', (.8, .8, .8)), cloud=mat('cloud', (.90, .90, .92), 1., kind='cloud'), burn=mat('burn', (1., .40, .10), emit=11.), deck=mat('deck', (.075, .078, .08), .9), hull=mat('hull', (.27, .29, .31), .7))
def mesh(n, V, F, m, smooth=False):
    me = bpy.data.meshes.new(n); me.from_pydata(V, [], F) if not isinstance(V, np.ndarray) else fill(me, V, F); me.materials.append(MAT[m]); o = new(n, me); link(o); smooth and me.shade_smooth(); return o
def fill(me, V, F):
    F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, F.shape[1], dtype=np.int32)); me.update(calc_edges=True); me.validate()
CUBE = np.array([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (0, 1)], float); CF = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def boxes(n, B, m):
    """many boxes in one mesh: (x, y, z of the foot, length, width, height, turn in degrees)"""
    B = np.array(B, float); c, s = np.cos(np.radians(B[:, 6])), np.sin(np.radians(B[:, 6])); q = CUBE[None]*B[:, None, 3:6]; V = np.stack([q[..., 0]*c[:, None]-q[..., 1]*s[:, None], q[..., 0]*s[:, None]+q[..., 1]*c[:, None], q[..., 2]], -1)+B[:, None, :3]; return mesh(n, V.reshape(-1, 3), (CF[None]+8*np.arange(len(B))[:, None, None]).reshape(-1, 4), m)
def drum(n, p, r, h, m, k=20, top=None):
    t = np.arange(k)*2*math.pi/k; top = r if top is None else top; V = [(p[0]+r*math.cos(q), p[1]+r*math.sin(q), p[2]) for q in t]+[(p[0]+top*math.cos(q), p[1]+top*math.sin(q), p[2]+h) for q in t]; return mesh(n, V, [(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)]+[tuple(range(k, 2*k))], m)

# ------------------------------------------------------------------ jets: the models of the film in plain paint
def paint(name):
    n = name.lower(); return 'glass' if n in ('canopy', 'glass', 'glassedge') or 'visor' in n or n == 'hudglass' else 'green' if 'hudgreen' in n else None
PLAIN = {'sealant': 'dark', 'greylight': 'jet', 'jetwhite': 'white', 'white': 'white', 'pilothelmet': 'white', 'orange': 'yellow', 'steelgear': 'white', 'chrome': 'white', 'rubber': 'dark', 'red': 'target', 'acframe': 'jet', 'fitting': 'jet', 'greydark': 'jet', 'skin': 'skin', 'panelblack': 'dark'}
def jets(names, want):
    with bpy.data.libraries.load(HERE+'/5_projects/carrier.blend', link=False) as (src, dst): dst.objects = [o for o in src.objects if any(o == n or o.startswith(n+'_') or o.startswith('Pilot_'+n) for n in names)]
    for o in dst.objects: o.name not in sc.collection.objects and link(o)
    for o in dst.objects:
        if o.type != 'MESH': continue
        for s in o.material_slots:
            q = s.material.name.split('.')[0] if s.material else ''; k = paint(q)
            if q.startswith(('mfd', 'display', 'screen', 'f18', 'burner', 'nozzle')) and not opt.get('clay'): continue
            s.material = MAT[k or PLAIN.get(q) or ('dark' if o.name.startswith('Pilot') else 'inner')]
    return {n: bpy.data.objects[n] for n in names}
def pose(o, p, f, u):
    f, u = Vector(f).normalized(), Vector(u).normalized(); l = u.cross(f).normalized(); u = f.cross(l); M = Matrix((f, l, u)).transposed().to_4x4(); M.translation = Vector(p)-u*X.CG; o.matrix_world = M
def flames(o):
    """burner cones"""
    out = []
    for y in (.452, -.452): t = np.arange(14)*2*math.pi/14; V = [(-7.4, y+.40*math.cos(q), 2.135+.40*math.sin(q)) for q in t]+[(-9.2, y+.30*math.cos(q), 2.135+.30*math.sin(q)) for q in t]+[(-12.4, y, 2.135)]; e = mesh(o.name+'_burner', V, [(i, (i+1) % 14, 14+(i+1) % 14, 14+i) for i in range(14)]+[(14+i, 14+(i+1) % 14, 28) for i in range(14)], 'burn', True); e.parent = o; e.visible_shadow = False; out.append(e)
    return out
def lighter():
    for i in bpy.data.images:
        p = HERE+'/7_textures/half/'+os.path.basename(i.filepath)
        if i.filepath and os.path.exists(p) and '/half/' not in i.filepath: i.filepath = p
def turn(n, d): o = bpy.data.objects.get(n); o and setattr(o, 'rotation_euler', (0, math.radians(d), 0))

# ------------------------------------------------------------------ everything that burns, smokes or flies apart: one mesh of small balls, filled anew for every picture
import bmesh
_b = bmesh.new(); bmesh.ops.create_icosphere(_b, subdivisions=2, radius=1.); ICO = np.array([v.co for v in _b.verts], np.float32); IFC = np.array([[v.index for v in f.verts] for f in _b.faces]); _b.free(); NB = 2000
FX = mesh('Fx', np.zeros((NB*len(ICO), 3)), (IFC[None]+len(ICO)*np.arange(NB)[:, None, None]).reshape(-1, 3), 'fx', True); FX.data.attributes.new('tint', 'FLOAT_COLOR', 'POINT'); FX.data.attributes.new('soft', 'FLOAT', 'POINT'); FX.data.attributes.new('loc', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', (ICO[None]+np.random.default_rng(9).uniform(0, 90, (NB, 1, 3))).astype(np.float32).ravel()); FX.visible_shadow = True
def puffs(Q):
    """[(place, radius, colour, glow, thickness)] arrays"""
    P = np.zeros((NB, 3), np.float32); R = np.zeros(NB, np.float32); C = np.zeros((NB, 4), np.float32); A = np.zeros(NB, np.float32); i = 0
    for p, r, c, g, *a in Q:
        p = np.asarray(p, float).reshape(-1, 3); k = min(len(p), NB-i)
        if k > 0: P[i:i+k], R[i:i+k] = p[:k], np.broadcast_to(r, len(p))[:k]; C[i:i+k, :3] = np.broadcast_to(c, (len(p), 3))[:k]; C[i:i+k, 3] = np.broadcast_to(g, len(p))[:k]; A[i:i+k] = np.broadcast_to(a[0] if a else 1.6, len(p))[:k]; i += k
    n = len(ICO); FX.data.vertices.foreach_set('co', (P[:, None]+ICO[None]*R[:, None, None]).astype(np.float32).ravel()); FX.data.attributes['tint'].data.foreach_set('color', np.repeat(C, n, 0).ravel()); FX.data.attributes['soft'].data.foreach_set('value', np.repeat(A, n)); FX.data.update()
RND = np.random.default_rng(4).random((900, 8))
def trail(P, i0, i, life, r0, r1, most=330):
    """smoke along a flown track, puff behind puff, wider with age -> places, radii, ages"""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[i0:i+1], axis=0), axis=1))]; K, s = [], d[-1]
    while s > 0 and len(K) < most:
        j = int(np.searchsorted(d, s)); g = (len(d)-1-j)/HZ
        if g > life: break
        K.append((j+i0, g)); s -= .55*(r0+(r1-r0)*math.sqrt(g/life))
    if not K: return np.zeros((0, 3)), np.zeros(0), np.zeros(0)
    k, g = np.array([q[0] for q in K]), np.array([q[1] for q in K]); q = RND[k % 900, :3]-.5; return P[k]+q*(.3+g[:, None]*2.2), r0+(r1-r0)*np.sqrt(g/life), g
def blast(c, t, size, seed):
    """fireball that turns into a rising cloud"""
    if t <= 0: return []
    n = 46; q = RND[(np.arange(n)+seed*53) % 900]; th, z = q[:, 0]*2*math.pi, q[:, 1]; d = np.stack([np.cos(th)*np.sqrt(1-z*z), np.sin(th)*np.sqrt(1-z*z), z*1.25], 1); g = 1-math.exp(-t*3.6); P = np.asarray(c)+d*size*(.32+.68*q[:, 2:3])*g+UP*(size*.42*t**.9*(.4+.9*q[:, 3]))[:, None]; r = size*(.16+.22*q[:, 4])*(.25+.75*g)*(1+.16*t); h = np.clip(1.05-t*(.55+.5*q[:, 5]), 0, 1); col = np.stack([.06+.94*h, .055+.25*h**1.5, .05+.02*h**3], 1); return [(P, r, col, 7.5*h**1.7, 2.2)]
def shards(c, t, size, seed, n=70):
    if t <= 0: return []
    q = RND[(np.arange(n)+seed*91) % 900]; th = q[:, 0]*2*math.pi; v = np.stack([np.cos(th)*(.3+q[:, 1]), np.sin(th)*(.3+q[:, 1]), .5+1.3*q[:, 2]], 1)*size; k = .35; g = (1-math.exp(-k*t))/k; P = np.asarray(c)+v*g-UP*(.5*9.81*t*t); on = P[:, 2] > TZ-1; return [(P[on], (.35+1.1*q[on, 3]), (.07, .065, .06), 2.5*np.clip(.7-t, 0, 1))]

# ------------------------------------------------------------------ the three worlds
def sea(z=0.): mesh('Sea', [(-60000, -60000, z), (60000, -60000, z), (60000, 60000, z), (-60000, 60000, z)], [(0, 1, 2, 3)], 'sea')
def clouds(n, area, z, seed, big=1.):
    r = np.random.default_rng(seed); V, F = [], []
    for i in range(n):
        c = np.array([r.uniform(*area[0]), r.uniform(*area[1]), r.uniform(*z)])
        for j in range(r.integers(7, 13)): s = r.uniform(60, 150)*big; V.append(ICO*[s*1.25, s*1.1, s*.62]+c+[r.normal(0, 170*big), r.normal(0, 130*big), abs(r.normal(0, 40*big))]); F.append(IFC+len(ICO)*len(F))
    return mesh('Clouds', np.concatenate(V), np.concatenate(F), 'cloud', True)
def world():
    w = bpy.data.worlds.new('Sky'); sc.world = w; nt = w.node_tree; N, K = nt.nodes, nt.links.new; N.clear(); g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); K(g.outputs['Incoming'], s.inputs[0]); r = N.new('ShaderNodeValToRGB'); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value = .12, -.75; K(s.outputs[2], mr.inputs[0]); K(mr.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = .14; e[0].color = (*HAZE, 1); e[1].position = .9; e[1].color = (*ZEN, 1); q = e.new(.42); q.color = (*[(x+y)/2*.92 for x, y in zip(HAZE, ZEN)], 1)
    d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = tuple(-SUN); K(g.outputs['Incoming'], d.inputs[0]); p = N.new('ShaderNodeMath'); p.operation = 'POWER'; p.inputs[1].default_value = 90.; mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0; K(d.outputs['Value'], mx.inputs[0]); K(mx.outputs[0], p.inputs[0]); b1 = N.new('ShaderNodeBackground'); b1.inputs[1].default_value = .85; K(r.outputs[0], b1.inputs[0]); b2 = N.new('ShaderNodeBackground'); b2.inputs[0].default_value = (1., .74, .44, 1); ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = 1.6; K(p.outputs[0], ml.inputs[0]); K(ml.outputs[0], b2.inputs[1]); ad = N.new('ShaderNodeAddShader'); K(b1.outputs[0], ad.inputs[0]); K(b2.outputs[0], ad.inputs[1]); o = N.new('ShaderNodeOutputWorld'); K(ad.outputs[0], o.inputs[0])
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 6.2; l.color = (1., .78, .54); l.angle = .012; o = new('Sun', l); link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(SUN).to_track_quat('Z', 'Y'); l.use_shadow_jitter = False; q = bpy.data.lights.new('Fill', 'SUN'); q.energy = .55; q.color = (.62, .78, 1.); q.use_shadow = False; o = new('Fill', q); link(o); o.rotation_euler = (.25, -.2, 0)
def island():
    """rock, gorge, arch, base"""
    x, y, H, d, tm = G = X.ground(); A, B = np.meshgrid(x, y, indexing='ij'); n, m = A.shape; i = np.arange(n*m).reshape(n, m); mesh('Island', np.stack([A, B, H], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), 'rock')
    r = np.random.default_rng(2); near = np.argwhere((d > 22) & (d < 130) & (H > 4) & (tm < 24)); near = near[r.choice(len(near), 1500)]; P = np.stack([x[near[:, 0]]+r.uniform(-5, 5, 1500), y[near[:, 1]]+r.uniform(-5, 5, 1500)], 1); s = r.lognormal(1.5, .5, 1500).clip(2, 18); boxes('Rocks', np.stack([P[:, 0], P[:, 1], X.height(G, P[:, 0], P[:, 1])-s*1.1, s*r.uniform(.8, 1.6, 1500), s*1.1, s*r.uniform(1.0, 1.5, 1500), r.uniform(0, 180, 1500)], 1), 'rock')
    k = int(W(ARCH)*HZ); p, v = X.AXIS[k], unit(X.AXIS[k+4]-X.AXIS[k]); h = math.degrees(math.atan2(v[1], v[0])); q = np.array([-v[1], v[0], 0]); boxes('Arch', [(*(p+q*21)[:2], -10, 17, 13, 62, h), (*(p-q*21)[:2], -10, 19, 14, 62, h), (*p[:2], 49, 20, 72, 17, h), (*(p+q*31)[:2], -10, 26, 16, 70, h+8), (*(p-q*32)[:2], -10, 24, 16, 72, h-6)], 'rock')
    g = TZ; boxes('Target', [(TX, 0, g, 46, 62, 17, 0), (TX+6, 10, g+17, 22, 26, 8, 0)], 'target'); boxes('Detail', [(TX-23.3, y_, g+8, .8, 9, 4, 0) for y_ in (-22, -8, 8, 22)]+[(TX-23.6, 0, g, 1.4, 8, 6, 0)]+[(TX-14, -22, g+17, 9, 6, 3.5, 0), (TX+4, -20, g+17, 5, 5, 3, 0)], 'dark'); drum('Mast', (TX-8, 12, g+17), .9, 34, 'dark', 8, .3)
    boxes('Base', [(TX+110, 95, g, 70, 34, 13, 12), (TX+95, -105, g, 60, 30, 11, -8), (TX-70, 130, g, 40, 22, 9, 30), (TX-95, -150, g, 30, 18, 8, -20), (TX+30, 165, g, 34, 20, 9, 0), (TX+170, 0, g, 40, 60, 12, 0), (TX-170, 60, g, 14, 10, 6, 15), (TX-190, 88, g, 12, 9, 5, 40), (TX+40, -190, g, 46, 20, 8, 5)], 'block'); boxes('Road', [(TX-190, -52, g-.4, 330, 11, .7, -4), (TX-20, -62, g-.4, 90, 12, .72, 0), (TX-52, 0, g-.4, 40, 120, .74, 0), (GUNX, X.GUN[1], g-.4, 40, 34, .8, 0)], 'pad')
    boxes('Trucks', [(TX-118, -46, g, 9, 3, 3.4, -4), (TX-106.5, -46.8, g, 3, 2.8, 2.9, -4), (TX-86, -60, g, 7, 2.8, 2.6, 8)], 'dark'); [drum('Tank%d' % i, (TX+58+26*(i % 2), 66+26*(i//2), g), 10, 11, 'white') for i in range(4)]; drum('Radar', (TX-60, 96, g), 5, 14, 'block'); boxes('Fence', [(TX-215+30*i, -205, g, 1, 1, 3, 0) for i in range(16)]+[(TX-215, -205+27*i, g, 1, 1, 3, 0) for i in range(15)], 'dark')
    for k, (gx, gy) in enumerate(((GUNX, X.GUN[1]), (GUNX+40, X.GUN[1]+215), (GUNX-10, X.GUN[1]-70))):          # launchers: truck and four tubes on a turntable
        boxes('Truck%d' % k, [(gx, gy, g+.9, 9.5, 3.1, 1.3, 0), (gx+5.6, gy, g+.6, 2.4, 3., 2.8, 0)]+[(gx+a_, gy+b_, g, 1.3, .6, 1.3, 0) for a_ in (-3.5, -1.8, 2.6, 5.6) for b_ in (-1.4, 1.4)], 'enemy'); o = boxes('Tubes%d' % k, [(0, y_, z_, 7.2, .95, .95, 0) for y_ in (-1.05, 0, 1.05) for z_ in (0,)]+[(0, y_, 1.05, 7.2, .95, .95, 0) for y_ in (-1.05, 0, 1.05)], 'enemy'); o.location = (gx-.8, gy, g+2.6)
    o = drum('Dish', (0, 0, 0), 1., .5, 'enemy', 24, 6.5); o.location = (TX-60, 96, g+18); return G
GUNX, ARCH = X.GUN[0], 14.02
def dart(n, m, l=5., r=.17, fins=.42, band=None):
    """missile or bomb, nose along +x, origin in the middle"""
    t = np.arange(12)*math.pi/6; R = [(-l/2, r*.8), (-l*.3, r), (l*.28, r), (l*.42, r*.62), (l/2, .01)]; V = [(x_, q*math.cos(k), q*math.sin(k)) for x_, q in R for k in t]; F = [(12*j+i, 12*j+(i+1) % 12, 12*j+12+(i+1) % 12, 12*j+12+i) for j in range(4) for i in range(12)]+[tuple(range(11, -1, -1))]
    for x_, c in ((-l*.46, .13*l), (l*.02, .11*l)):
        for k in range(4): b = len(V); s, z = math.sin(k*math.pi/2+math.pi/4), math.cos(k*math.pi/2+math.pi/4); V += [(x_, s*r, z*r), (x_+c, s*r, z*r), (x_+c*.45, s*(r+fins), z*(r+fins)), (x_, s*(r+fins), z*(r+fins))]; F.append((b, b+1, b+2, b+3))
    o = mesh(n, V, F, m)
    if band: b = drum(n+'_band', (0, 0, 0), r*1.04, l*.05, band, 12); b.rotation_euler = (0, math.pi/2, 0); b.location = (l*.2, 0, 0); b.parent = o
    return o
def aim(o, P, i, q=None): v = unit(P[min(i+3, len(P)-1)]-P[max(i-3, 0)]) if q is None else q; o.matrix_world = Matrix.Translation(P[i]) @ Vector(v).to_track_quat('X', 'Z').to_matrix().to_4x4()

world(); cam = new('Camera', bpy.data.cameras.new('Camera')); link(cam); sc.camera = cam; cam.data.clip_start, cam.data.clip_end = .04, 60000; cam.data.sensor_width = 36
if SEG != 'C': sea(); J = jets(['Fly0', 'Fly1', 'Fly2'], {'Fly0': True}); BUR = [flames(J['Fly%d' % k]) for k in range(3)]
if SEG == 'B':
    island(); clouds(34, ((-9000, 14000), (-9000, 9000)), (1050, 1350), 3); clouds(10, ((7500, 15000), (-5000, 5000)), (1300, 1500), 8, 1.6)
    BOMB = dart('Bomb', 'bomb', 3.0, .19, .30, 'yellow'); BOMB2 = dart('BombL', 'bomb', 3.0, .19, .30, 'yellow'); MIS = [dart('Sam%d' % k, 'enemy', 5.4, .20, .5) for k in range(2)]
if SEG == 'A': clouds(26, ((-2500, 7000), (-2500, 6000)), (520, 900), 11, .8)
if SEG == 'C': exec(open(HERE+'/6_code/scenes/boxes_deck.py').read()) if os.path.exists(HERE+'/6_code/scenes/boxes_deck.py') else None

HAZERS = [n for M in bpy.data.materials if M.node_tree for n in M.node_tree.nodes if n.type == 'MATH' and n.operation == 'DIVIDE' and n.inputs[1].default_value < -1000]; HAZE0 = [n.inputs[1].default_value for n in HAZERS]
def infrared(on):
    for n, v in zip(HAZERS, HAZE0): n.inputs[1].default_value = v*(40 if on else 1)
    b = next(n for n in MAT['target'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1, .9, .8, 1); b.inputs['Emission Strength'].default_value = 1.3 if on else 0
IR = (4.70, 5.86)
def state(m):
    """everything for film second m"""
    w = float(W(m)); i = int(w*HZ); t = m; Q = []
    if SEG == 'A': [pose(J['Fly%d' % k], *(q[0] for q in X.CLIMB[k].at(m))) for k in range(3)]; return
    if SEG == 'C': landing(m); return
    for k in range(3):
        p, f, u = (q[0] for q in X.JETS[k].at(w)); pose(J['Fly%d' % k], p, f, u); n = 'Fly%d' % k; lo = float(np.interp(i, np.arange(len(T)), X.JETS[k].load)); turn(n+'_stabL', 3+1.1*lo); turn(n+'_stabR', 3+1.1*lo); on = (k == 0 and (16.2 < m < 19.6 or 35.6 < m < 46.5)) or (k and (16.6 < m < 19.9 or 36.5 < m < 46.5)); [setattr(o, 'hide_render', not on) for o in BUR[k]]
        if lo > 7.5:                                                   # vapour over the wings when it pulls hard
            r = np.cross(f, u); s = RND[:90]; y_ = (s[:, 1:2]-.5)*11; Q.append((p+f*(2.6-1.0*np.abs(y_)-3.4*s[:, :1]**2)+r*y_+u*(.35+.35*s[:, 2:3]), .22+.38*s[:, 3], (.92, .94, .97), .10, .34*min(1, (lo-7.5)/3)))
    # the leader's bomb hangs under the right wing until it drops; its twin stays
    R = J['Fly0'].matrix_world.to_3x3(); BOMB2.matrix_world = J['Fly0'].matrix_world @ Matrix.Translation((X.RACK[0], -X.RACK[1], X.RACK[2]))
    if m < X.DROP: BOMB.matrix_world = J['Fly0'].matrix_world @ Matrix.Translation(X.RACK)
    else: aim(BOMB, X.Bomb, min(i, X.B1-3), unit(unit(X.Lead.f[X.B0])*(1-ss(0, .9, w-W(X.DROP)))+unit(X.Bomb[min(i, X.B1-4)+3]-X.Bomb[min(i, X.B1-4)])*ss(0, .9, w-W(X.DROP)))); BOMB.hide_render = m > X.HIT+.03; [setattr(c, 'hide_render', m > X.HIT+.03) for c in BOMB.children]
    if 35.2 < m: j = min(i, X.B1); q, r, g = trail(X.Bomb, X.B0, j, .55, .10, .55, 260); Q.append((q, r, (.95, .95, .97), .3, (.9*np.exp(-g/.3)*float(ss(35.2, 35.5, m))*math.exp(-(i-j)/HZ/.25))))
    # launchers wake up, turn towards the jets and fire
    a = math.radians(180*ss(21.5, 22.55, m)-150*ss(21.4, 21.41, m)+150*ss(21.4, 21.41, m)); e = math.radians(48*ss(22.0, 22.8, m))
    for k in range(3): o = bpy.data.objects['Tubes%d' % k]; o.matrix_world = Matrix.Translation((o.location.x, o.location.y, TZ+2.6)) @ Matrix.Rotation(math.radians(90)+math.radians(90-8)*float(ss(21.45+.1*k, 22.5+.1*k, m)), 4, 'Z') @ Matrix.Rotation(-math.radians(48)*float(ss(22.0, 22.85, m)), 4, 'Y')
    d = bpy.data.objects['Dish']; d.rotation_euler = (0, math.radians(70), w*2.2 if m < 21.6 else 2.2*float(W(21.6))+(math.pi-2.2*float(W(21.6)) % (2*math.pi))*float(ss(21.6, 22.3, m)))
    for k, (P, i0, i1) in enumerate((X.M1, X.M2)):
        end = i1 if k == 0 else i1+int(1.6*HZ); on = i0 <= i < end; MIS[k].hide_render = not on
        if i >= i0:
            j = min(i, end); aim(MIS[k], P, min(j, len(P)-4)); q, r, g = trail(P, i0, j, 4.2, .35, 5.2); late = (i-j)/HZ; Q.append((q, r*(1+.3*late), (.80, .80, .82), .10*np.exp(-late), 1.1*np.exp(-g/2.4))); on and Q.append((P[j]-unit(P[j]-P[j-3])*np.array([2.9, 3.6, 4.4])[:, None], [.26, .22, .15], (1., .50, .16), 16., 3.))
        if k == 0: Q += blast(P[i1], (i-i1)/HZ, 30, 3)+shards(P[i1], (i-i1)/HZ, 60, 3, 50)
    P2 = X.M2[0][min(X.M2[2]+int(1.6*HZ), len(T)-1)]; Q += blast(P2, w-(X.M2[2]/HZ+1.6), 15, 5)
    q, g = X.flares(w)
    if len(q): Q.append((q, .55*np.clip(1.2-g/3, .2, 1), (1., .66, .30), 22*np.clip(1.15-g/3.2, 0, 1), 4.)); Q += [(q+UP*(.5*k*g[:, None])-(RND[k, :3]-.5)*g[:, None], .5+.6*g, (.72, .72, .74), .05, .5) for k in (1, 2)]
    # tracer fire from the ground while the bomb falls
    if 30.5 < m < 36.2: s = np.arange(46); a_ = (w*1.6+s*.0618*7) % 1; v = unit(np.stack([-.75+.35*RND[s, 0], (RND[s, 1]-.5)*.7, .32+.35*RND[s, 2]], 1)); Q.append((np.array([TX-30+0, 40, TZ+4])+np.stack([0*s, (s % 3-1)*85., 0*s], 1)+v*(900*a_)[:, None], .6, (1., .50, .15), 16., 4.)); [Q.append((Q[-1][0]-v*3.2, .5, (1., .50, .15), 13., 4.)) for _ in range(3)]
    # red alarm lamps on the roofs
    if 21.6 < m < 36.4 and (m*2.6) % 1 < .5: Q.append((np.array([(TX-22, -30, TZ+18.2), (TX-22, 30, TZ+18.2), (TX-8, 12, TZ+51), (TX-60, 96, TZ+15.5)]), .55, (1., .03, .01), 30., 4.))
    # the hit
    t = w-float(W(X.BLAST))
    if m > X.HIT: h = w-float(W(X.HIT)); q = RND[:40]; Q.append((np.array([TX, 0, TZ+17.5])+np.stack([(q[:, 0]-.5)*16*(1-math.exp(-h*9)), (q[:, 1]-.5)*16*(1-math.exp(-h*9)), 22*q[:, 2]*(1-math.exp(-h*7))], 1), .5+1.5*q[:, 3], (.45, .43, .40), 0.)) if t < .15 else None
    if t > 0:
        c = np.array([TX, 0, TZ+9]); Q += blast(c, t, 74, 0)+blast(c+[8, 14, 22], t-.10, 52, 1)+shards(c, t, 62, 2, 120); [Q.extend(blast(np.array([TX+71, 79, TZ+6])+[13*k, 9*k, 0], t-1.45-.55*k, 30, 6+k)+shards([TX+71, 79, TZ+6], t-1.45-.55*k, 34, 8+k, 30)) for k in range(2)]; Q += blast([TX-60, 96, TZ+8], t-2.6, 20, 11)
        s = np.arange(120); r = 330*(1-math.exp(-t*1.15)); z = RND[s, 1]; Q.append((np.stack([TX+np.cos(s*math.pi/60)*r, np.sin(s*math.pi/60)*r, TZ+2+z*7*min(1, t*2)], 1), (2.5+5*z)*min(1, t*3)*float(ss(4.2, 1., t)), (.52, .48, .43), 0.)) if t < 4.2 else None          # dust driven along the ground
        s = np.arange(170); a_ = np.clip(t-.35*s/17, 0, None); q = RND[s]; z = 30+62*a_**.86; Q.append((np.stack([TX+20+(q[:, 0]-.5)*(38+.34*z)+z*.16, 6+(q[:, 1]-.5)*(38+.34*z), TZ+z], 1), np.where(a_ > 0, (15+.17*z)*(.7+.6*q[:, 2]), 0), np.stack([.085+.05*q[:, 3]]*3, 1), 0.))          # the pillar of smoke, fire at its foot
        if t > 1.: s = np.arange(34); q = RND[s+300]; fl = .6+.4*np.sin(w*(9+7*q[:, 4])+q[:, 5]*9); Q.append((np.stack([TX+(q[:, 0]-.5)*66, (q[:, 1]-.5)*78, TZ+2+10*q[:, 2]], 1), (4+6*q[:, 3])*fl*float(ss(1., 2.2, t)), (1., .27, .04), 7*fl, 2.2))
    tgt = [bpy.data.objects[n] for n in ('Target', 'Detail', 'Mast')]; k = float(ss(0, .30, t)); [setattr(o, 'scale', (1+.0*k, 1, max(.16, 1-.84*k))) or setattr(o, 'location', (0, 0, TZ*(1-max(.16, 1-.84*k)))) for o in tgt]; [setattr(o, 'hide_render', t > 1.45 and i_ < 2) for i_, o in enumerate(bpy.data.objects['Tank%d' % z] for z in range(4))]
    puffs(Q)
T = X.T
def aimcam(m):
    E, F, U, Z = (q[0] for q in X.camera(m)); F, U = Vector(F), Vector(U); R = F.cross(U); M = Matrix((R, U, -F)).transposed().to_4x4(); M.translation = Vector(E); cam.matrix_world = M; cam.data.lens = float(Z)
def shoot(m, blur=0.):
    infrared(SEG == 'B' and IR[0] <= m < IR[1]); f = int(round(m*24)); L_ = []
    for d in ((-blur, blur, 0.) if blur else (0.,)):                   # the middle last: smoke and lens stay as they are there
        aimcam(m+d/24); state(m+d/24); L_.append((d, [(o, o.matrix_world.copy()) for o in MOVES]))
    if blur:
        sc.frame_set(f); T0 = L_[-1][1]
        for o, _ in T0: o.animation_data_clear(); o.rotation_mode = 'QUATERNION'
        for i, (o, M0) in enumerate(T0):
            q0 = M0.to_quaternion()
            for d, S in L_: M = S[i][1]; q = M.to_quaternion(); q.dot(q0) < 0 and q.negate(); o.location = M.translation; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f+d); o.keyframe_insert('rotation_quaternion', frame=f+d)
        sc.frame_set(f)
MOVES = [cam]+([bpy.data.objects[n] for n in ('Fly0', 'Fly1', 'Fly2')] if SEG != 'C' else [JET])+([BOMB, BOMB2]+MIS if SEG == 'B' else [])
if __name__ == '__main__':
    w = int(opt.get('w', 1920)); r = sc.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x, r.resolution_y, r.resolution_percentage = w, int(w*804/1920)//2*2, 100; e = sc.eevee; e.taa_render_samples = int(opt.get('spp', 12)); e.use_shadows = True; e.use_raytracing = False; e.shadow_step_count = 6; e.shadow_resolution_scale = .5; [setattr(o, 'visible_shadow', False) for o in (FX, bpy.data.objects['Clouds'])]; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .15; r.use_persistent_data = True
    BL = float(opt.get('blur', .25)); r.use_motion_blur = BL > 0; r.motion_blur_shutter = 2*BL; e.motion_blur_steps = 1; lighter(); lo, hi = {'A': (0, X.SWAP), 'B': (X.SWAP, X.DECK), 'C': (X.DECK, 51.)}[SEG]; fr = range(*(int(q) for q in a[2:5])) if len(a) > 3 else range(math.ceil(lo*24-1e-6), math.ceil(hi*24-1e-6)); import time
    for f in fr: t0 = time.time(); shoot(f/24+1e-6, BL); r.filepath = '%s/b%04d.jpg' % (OUT, f); bpy.ops.render.render(write_still=True); print('PIC %d %.2fs' % (f, time.time()-t0), flush=True)
