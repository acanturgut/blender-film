"""Exports the carrier, its aircraft, escorts, deck gear and crew for game engines into 8_work/8_new_game_models/ (the finished ones in 3_game_models stay as they are until 6_code/run/10_use_new_results.py): baked PBR textures, one .glb and .fbx per asset, parts.json, materials.json.
Calls the builders directly, so it always exports the current code; carrier.blend is not read. Works on the processor only, a film may render meanwhile. Bakes first, then the assets in any order:
python 6_code/game_models/export_game.py bake skins hull deck escort     then: ship aircraft escorts gear crew     then: verify, reads every file back. 6_code/run/09_make_game_models.py does it all"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, Turn; needs('blender')          # HERE: the project folder
import bpy, bmesh, sys, os, json, math, re, time, inspect, colorsys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import layout as L, meshkit, materials, scene, skin, aircraft, hornet, support, escort, hull, gear, crew, motion
from meshkit import Geo
OUT = os.environ.get('EXPORT') or HERE+'/8_work/8_new_game_models'; TEX, FPS = OUT+'/textures', 30
import io_scene_fbx.export_fbx_bin as fbx_bin; _vid = fbx_bin._gen_vid_path; fbx_bin._gen_vid_path = lambda *a: (_vid(*a)[1],)*2      # relative texture paths only: the absolute ones hold the home folder and work on no other computer
Geo.rope = lambda s, pts, R, strands=3, lay=None, mat='rope', sec=5, div=9: s.tube(pts, R, 6, mat)      # game version: one tube instead of wound strands, a tenth of the triangles
def wheel(g, p, r, w, mat='rubber', fine=False, name='wheel#', rim='white'):
    """game version of aircraft.wheel: plain tyre on a dished hub, half of the triangles or less"""
    n = 24 if r > .3 else 16; T = [(r*.56, w*.10), (r*.70, 0), (r*.84, 0), (r*.96, w*.10), (r, w*.28)]; H = [(0, w*.02), (r*.20, w*.06), (r*.24, w*.21), (r*.49, w*.19), (r*.53, w*.055), (r*.57, w*.11)]
    with g.part(name, p), g.at((p[0], p[1]-w/2, p[2]), rx=-math.pi/2): g.lathe(T+[(a, w-b) for a, b in T[::-1]], n, mat, False, False); g.lathe(H, n, rim, False, False); g.lathe([(a, w-b) for a, b in H[::-1]], n, rim, False, False)
aircraft.wheel = gear.wheel = wheel; hornet.wheel = lambda g, p, r, w, out, fine, name, main=False: wheel(g, p, r, w, name=name, rim='jetwhite')
def nose_gear(g, fine, bar, hold, f=hornet.nose_gear):
    """with the bar that holds the jet back on the catapult; the drag brace and the arm behind the leg get hinges of their own, or they would stick out of the belly when the leg swings up"""
    add = g.add; a = Vector((5.70, .885)); d = Vector((1.06, .635)).normalized()
    def sort(vs, fs, mat):
        k, n = len(g.v), len(g.f); add(vs, fs, mat); P = [(hornet.X-x, y, z) for x, y, z in g.v[k:]]; s = [p[0] for p in P]
        if g.cur == 'gearN' and max(s) > 5.75: g.p[n:] = ['braceN' if min(s) > 5.67 and all(math.hypot((Vector((p[0], p[2]))-a).cross(d), p[1]) < .13 for p in P) else 'linkN' if min(s) > 5.49 and all(p[2] < .66 and abs(p[1]) < .1 for p in P) else 'gearN']*(len(g.f)-n)
    g.add = sort; f(g, fine, bar, True); del g.add; g.piv['braceN'] = None, Matrix.Translation(hornet.V(6.76, 0, 1.52)); g.piv['linkN'] = 'gearN', Matrix.Translation(hornet.V(5.53, 0, .56))
hornet.nose_gear = nose_gear
def chain(f=hull.build_bow):
    """port anchor: every link hangs on the one above it, so that the chain stays whole when a link turns; the housed starboard anchor belongs to the hull"""
    g = f(); q = ['chainL%d' % k for k in range(5)]+['anchorL']; [g.piv.__setitem__(b, (a, g.piv[b][1])) for a, b in zip(q, q[1:])]; del g.piv['anchorR']; g.p = [None if k == 'anchorR' else k for k in g.p]; return g
hull.build_bow = chain
def hangar(f=hull.build_hangar, wall=Geo.wall):
    """the frames of the elevator openings reach out to the hull; hull.py builds them inwards, and a lowered elevator would show a gap down into the hollow ship"""
    Geo.wall = lambda s, *a, thick=.12, **k: wall(s, *a, thick=abs(thick), **k); g = f(); Geo.wall = wall; return g
hull.build_hangar = hangar
def plating(g, F, fine, step=.55, f=escort.skin, grid=Geo.grid):
    """three rows more at the bottom of the game hulls, on the true lines of the ship; escort.py cuts the turn of the bilge there and its bilge keels stood up to 5 m off the plating; the two halves meet at the keel, a slit up to 3 m wide was open towards the stern"""
    def cut(a, b, t): x, z = a[0]+(b[0]-a[0])*t, a[2]+(b[2]-a[2])*t; return x, math.copysign(F.half(max(x, float(F.stern(z))+1e-3), z), b[1]), z
    Geo.grid = lambda s, R, mat, *a, **k: grid(s, [[(r[0][0], 0., r[0][2]), *[cut(r[0], r[1], t) for t in (.25, .5, .75)], *r[1:]] for r in R] if mat == 'red' else R, mat, *a, **k); f(g, F, fine, step); Geo.grid = grid
escort.skin = plating

def fresh():
    for k in ('objects', 'materials', 'meshes', 'images', 'actions', 'armatures'): bpy.data.batch_remove(getattr(bpy.data, k)[:])
    materials.build(); support.materials_(); escort.materials_(); crew.wardrobe(); bpy.context.scene.render.fps = FPS          # the crew's cloth last, as in the film: it replaces some plain ones of the same name
    meshkit.TILE.update({k: BIG for k, v in meshkit.TILE.items() if k[:4] == 'esc_' and k not in ('esc_deck', 'esc_stack')})
def merge(f, d):
    """add entries to a json file that parallel stages share"""
    with Turn('models'), open(OUT+'/'+f, 'a+') as h: h.seek(0); j = json.loads(h.read() or '{}'); j.update(d); h.truncate(0); json.dump(dict(sorted(j.items())), h, indent=1)
def load(f): return json.load(open(OUT+'/'+f))
BIG = 18.3                                                                    # metres per tile of the escorts' ship-scale paint: whole numbers of its 6.1 x 2.6 m plates
WIN = {'hull': L.HULL_UV, 'deck': L.DECK_UV, 'esc_hull': (-88, 88, -10, 12), 'esc_hull2': (-118, 118, -12, 17.5), 'jbdface': (-4.3, 0, -5.5, 5.5)}          # surfaces with a map of their own, metres: from, to, lowest, highest. Hulls show starboard below and port above, deck and deflectors lie flat
SKINS = {'f18': ('f18skin', hornet.X), 'e2d': ('e2dskin', 0.), 'mh60': ('mh60skin', 0.)}          # sheet of skin.py -> material, x of the nose in the coordinates it is painted in

# ------------------------------------------------------------------ baking
def bake(name, P, U, w, h, spp=8):
    """what a quad with corners P (metres) and UVs U (or {layer: UVs}; other layers get metres / TILE) shows of a procedural material -> {channel: array (h, w[, 3]) where it varies, else a number}"""
    m = bpy.data.materials[name].copy(); t = m.node_tree; n = object.__new__(materials.N); n.t, n.m = t, m; out = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL' and q.is_active_output)
    for l in [l for l in t.links if l.from_node.type == 'OBJECT_INFO']:                                    # neutral crew colour, light skin, one fixed random number
        x, k = {'Color': 1., 'Alpha': 1., 'Random': .3}.get(l.from_socket.name, 0.), l.to_socket; t.links.remove(l); k.default_value = x if isinstance(k.default_value, float) else [x]*len(k.default_value)
    up = [out]
    for q in up: up += [l.from_node for s in q.inputs for l in s.links if l.from_node not in up]
    b = next((q for q in up if q.type == 'BSDF_PRINCIPLED'), None)
    if not b:                                                                                              # glass built from plain shaders: thin tinted pane
        c = next((q.inputs[0].default_value[:3] for q in up if q.type == 'BSDF_TRANSPARENT'), (1, 1, 1)); a = 1-sum(c)/3; return dict(color=[x*(.06 if a < .5 else .3) for x in c], rough=.03, metal=0., alpha=max(.25, a), spec=.5)
    me = bpy.data.meshes.new('q'); me.from_pydata(P, [], [(0, 1, 2, 3)]); A, B = (Vector(P[k])-Vector(P[0]) for k in (1, 3)); A.normalize(); B.normalize(); S = meshkit.TILE.get(name, 4.); U = U if isinstance(U, dict) else {'UVMap': U}; U = {**{q.uv_map: [(Vector(p).dot(A)/S, Vector(p).dot(B)/S) for p in P] for q in t.nodes if getattr(q, 'uv_map', '')}, **U, 'bake': ((0, 0), (1, 0), (1, 1), (0, 1))}
    for k in U: me.uv_layers.new(name=k)
    for k, q in U.items(): me.uv_layers[k].data.foreach_set('uv', np.ravel(q))
    me.uv_layers['UVMap'].active_render = True
    for k in {q.attribute_name for q in t.nodes if q.type == 'ATTRIBUTE'}: me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.ravel(P)*(k != 'tone'))          # 'tone' = stains of one person: none
    me.materials.append(m); o = bpy.data.objects.new('q', me); sc = bpy.context.scene; sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    im = bpy.data.images.new('q', w, h, float_buffer=True, is_data=True); t.nodes.active = n('ShaderNodeTexImage', image=im).node; e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], out.inputs[0]); sc.cycles.samples = spp
    def shot(c):
        t.links.new(c, e.inputs[0]); bpy.ops.object.bake(type='EMIT', margin=0, uv_layer='bake'); a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[..., :3].copy()
    on = lambda *k: any(b.inputs[q].is_linked for q in k); val = lambda k: b.inputs[k].links[0].from_socket if on(k) else b.inputs[k].default_value
    r = dict(color=shot(val('Base Color')) if on('Base Color') else list(val('Base Color')[:3]), rough=val('Roughness'), metal=val('Metallic'), alpha=val('Alpha'), spec=val('Specular IOR Level'))
    if on('Roughness', 'Metallic', 'Alpha', 'Coat Weight'):                                                # a water film becomes low roughness, as game shaders have no second gloss layer
        q = n.lerp(n.mul(val('Coat Weight'), .7), val('Roughness'), val('Coat Roughness')) if on('Coat Weight') else val('Roughness'); q = shot(n('ShaderNodeCombineColor', q, val('Metallic'), val('Alpha')))
        for i, (k, s) in enumerate((('rough', ('Roughness', 'Coat Weight')), ('metal', ('Metallic',)), ('alpha', ('Alpha',)))): r[k] = q[..., i] if on(*s) else r[k]
    if on('Normal'): r['normal'] = shot(n('ShaderNodeCombineColor', *[n.f('MULTIPLY_ADD', n.v('DOT_PRODUCT', val('Normal'), tuple(x), out=1), .5, .5) for x in (A, B, A.cross(B))]))
    if on('Emission Strength', 'Emission Color') or val('Emission Strength') > 0: k = val('Emission Strength'); r['emit'] = shot(val('Emission Color')) if on('Emission Color') else list(val('Emission Color')[:3]); r['strength'] = 1. if on('Emission Strength') else max(k, 1.) if on('Emission Color') else k      # displays stay readable in daylight
    bpy.data.batch_remove([o, me, m, im]); return {k: float(v) if isinstance(v, (int, float)) else v for k, v in r.items()}

def seamless(a, n):
    """cross-fade the surplus margin into the start, so the n-pixel tile repeats without an edge"""
    m = a.shape[0]-n; w = crew.ss(0, 1, (np.arange(m)+.5)/m).astype(np.float32).reshape(-1, *[1]*(a.ndim-1))
    for _ in range(2 if m else 0): a = np.concatenate([a[:m]*w+a[n:]*(1-w), a[m:n]]).swapaxes(0, 1)
    return a
def shrink(a, f): return a.reshape(a.shape[0]//f, f, a.shape[1]//f, f, -1).mean((1, 3)).squeeze()
KEPT = []
def save(a, name, q=92):
    """8-bit texture; an identical map of another material is shared instead of written again -> file name"""
    a = np.clip(a if a.ndim == 3 else a[..., None], 0, 1); srgb = np.where(a[..., :3] < .0031308, a[..., :3]*12.92, 1.055*a[..., :3]**(1/2.4)-.055) if name[:-4].endswith(('color', 'emit')) else a[..., :3]; h, w = a.shape[:2]; b = np.full((h, w, 4), 255, np.uint8); b[..., :3] = srgb*255+.5; b[..., 3] = a[..., 3]*255+.5 if a.shape[2] == 4 else 255; kind = name[:-4].split('_')[-1]
    for f, c in KEPT:
        if f[:-4].split('_')[-1] == kind and c.shape == b.shape and np.percentile(np.abs(c[::4, ::4, :3].astype(int)-b[::4, ::4, :3]), 99.8) < 7: return f
    im = bpy.data.images.new('s', w, h, alpha=a.shape[2] == 4); im.pixels.foreach_set((b.astype(np.float32)/255).ravel()); im.filepath_raw = TEX+'/'+name; im.file_format = 'PNG' if name.endswith('png') else 'JPEG'; im.save(quality=q); bpy.data.images.remove(im); KEPT.append((name, b)); return name
def keep(name, r, big=False):
    """files for what varies, numbers for what does not -> materials.json entry"""
    d = {'ao': 'orm'} if 'ao' in r else {}; arr = lambda k: isinstance(r.get(k), np.ndarray)
    if arr('normal'): v = r['normal']*2-1; s = np.linalg.norm(v, axis=-1); r['normal'] = v/np.maximum(s, 1e-6)[..., None]*.5+.5; s = shrink(s, len(s)//len(r['rough'])) if arr('rough') else s; r['rough'] = np.clip(np.asarray(r['rough'])**4+2/np.clip(s, .3, 1)-2, 0, 1)**.25          # relief finer than a pixel becomes roughness
    for k in [k for k in r if k != 'ao']:
        if arr(k) and k != 'normal' and r[k].std((0, 1)).max() < (.012 if k == 'rough' else .004): r[k] = r[k].mean((0, 1)).tolist()
        if not arr(k) and k != 'normal': d[k] = r[k]
    c = r['color']
    if arr('alpha'): s = r['alpha'].shape; c = np.dstack([np.broadcast_to(np.asarray(c, np.float32), (*s, 3)), r['alpha']]); d['alpha'] = 'color'
    if isinstance(c, np.ndarray): d['color'] = save(c, name+('_color.png' if arr('alpha') else '_color.jpg'))
    if arr('rough') or arr('metal'):
        s = r['rough' if arr('rough') else 'metal'].shape; q = [np.broadcast_to(np.asarray(r[k], np.float32), s) for k in ('rough', 'metal')]; d['orm'] = save(np.dstack([r.pop('ao', np.ones(s, np.float32)), *q]), name+'_orm.jpg'); d['rough'], d['metal'] = (round(float(x.mean()), 3) for x in q)
        if arr('rough'): d['rough_fbx'] = save(q[0], name+'_rough.jpg')
    if arr('normal'): d['normal'] = save(r['normal'], name+('_normal.jpg' if big else '_normal.png'), 95)
    if arr('emit'): d['emit'] = save(r['emit'], name+'_emit.jpg')
    return d
def cycles(): os.makedirs(TEX, exist_ok=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = s.cycles.use_adaptive_sampling = s.render.use_persistent_data = False
def tiles(only=()):
    """one repeating tile per material, 1024 px (ship-scale paint 2048); pictures laid out in UV space (decals, displays) keep their own size. only: bake these again, touch nothing else"""
    body = {str(x) for b in [crew.library()['pilot', '0', d] for d in '10g']+[crew.outfit(k, d, job, 3) for k, job in WHO.values() for d in '10g'] for x in b['names']}; only or everything(); used = set(only) or {m.name for o in bpy.data.objects if o.type == 'MESH' for m in o.data.materials} | body; bpy.data.batch_remove(bpy.data.objects[:]); cycles(); J = {}; own = {*WIN, *(m for m, _ in SKINS.values()), 'f18mark'}
    for f in os.listdir(TEX): only or f.startswith((*(k+'_' for k in own), *TINT)) or os.remove(TEX+'/'+f)                # left over from materials that are gone
    for name in sorted(used-own):
        t = time.time(); raw = [q.image.size[0] for q in bpy.data.materials[name].node_tree.nodes if q.type == 'TEX_IMAGE' and q.image and name not in meshkit.TILE and (not q.inputs[0].is_linked or q.inputs[0].links[0].from_node.type == 'UVMAP')]
        k = 1 if raw else 1.125; S = meshkit.TILE.get(name, 1. if name in body else 4.); n = min(4096, max(2048 if S == BIG else 1024, *raw, 0)); u = k*(S/4 if S == BIG else 1); r = bake(name, [(0, 0, 0), (S*k, 0, 0), (S*k, 0, S*k), (0, 0, S*k)], [(0, 0), (u, 0), (u, u), (0, u)], int(n*k), int(n*k))          # ship-scale paint reads its own fine pictures at 4 m
        J[name] = {**keep(name, {q: v if not isinstance(v, np.ndarray) else shrink(v, 4) if n == 4096 and q in ('rough', 'metal', 'normal') else seamless(v, n) for q, v in r.items()}), 'metres_per_tile': S}; print('baked %-12s %.1fs' % (name, time.time()-t), J[name], flush=True)
    merge('materials.json', J)
def unique(name, W, H, n):
    """the whole surface in one map of W x H pixels, baked in n steps along: full size for the paint, half for the rest"""
    x0, x1, a0, a1 = WIN[name]; flat = name in ('deck', 'jbdface'); rows = 1 if flat else 2; cycles(); R = {}; w, h = W//n, H//rows
    for j in range(rows):
        for i in range(n):
            u, v = (i/n, (i+1)/n), (j/rows, (j+1)/rows); X = lambda q: x0+(x1-x0)*(1-q if j else q); C = [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]; P = [(X(p), a0+(a1-a0)*q, L.DZ if name == 'deck' else 0.) if flat else (X(p), 22 if j else -22, a0+(a1-a0)*(q*2-j)) for p, q in C]
            for k, a in bake(name, P, C if name in ('hull', 'deck') else [(p[0]/4, p[1 if flat else 2]/4) for p in P], w, h, 6).items():
                if not isinstance(a, np.ndarray): R[k] = a; continue
                if k != 'color': a = shrink(a, 2)
                y, x = a.shape[:2]; R.setdefault(k, np.empty((y*rows, x*n, *a.shape[2:]), np.float32))[j*y:(j+1)*y, i*x:(i+1)*x] = a
    merge('materials.json', {name: keep(name, R, True)})
def skins(N=4096):
    """painted skins of the aircraft: every flat view of a sheet is baked in place, with a pixel to spare all round; and the sheet of markings"""
    cycles()
    for sheet, (name, X) in SKINS.items():
        S = skin.VIEWS[sheet]; k, f = S['ppm'], S['size']/N; R, full = {}, np.zeros((N, N), bool)
        for v, (x, y, s0, s1, b0, b1) in S['v'].items():
            c0, c1, r0, r1 = max(0, int(x/f)-1), min(N, math.ceil((x+(s1-s0)*k)/f)+1), max(0, int(y/f)-1), min(N, math.ceil((y+(b1-b0)*k)/f)+1); C = [(c0, r1), (c1, r1), (c1, r0), (c0, r0)]; s_ = lambda c: s1-(c*f-x)/k if v == 'R' else s0+(c*f-x)/k; b_ = lambda r: b0+(r*f-y)/k if v[0] in 'T' or v[-1] == '+' else b1-(r*f-y)/k
            for q, a in bake(name, [(X-s_(c), {'L': 1., 'R': -1.}[v], b_(r)) if v in 'LR' else (X-s_(c), b_(r), 1.) for c, r in C], [(c/N, 1-r/N) for c, r in C], c1-c0, r1-r0, 6).items():
                if isinstance(a, np.ndarray): R.setdefault(q, np.zeros((N, N, *a.shape[2:]), np.float32))[N-r1:N-r0, c0:c1] = a
                else: R[q] = a
            full[N-r1:N-r0, c0:c1] = True
        for q, a in R.items():
            if isinstance(a, np.ndarray): a[~full] = a[full].mean(0)
        merge('materials.json', {name: keep(name, {q: shrink(a, 2) if q in ('rough', 'metal') and isinstance(a, np.ndarray) else a for q, a in R.items()}, True)}); print('baked', name, len(S['v']), 'views', flush=True)
    U = [(0, 0), (1, 0), (1, 1), (0, 1)]; merge('materials.json', {'f18mark': keep('f18mark', bake('f18mark', [(8*u, 0, 8*v) for u, v in U], {'UVMap': [(.5, .5)]*4, 'Mark': U}, N, N), True)})

# ------------------------------------------------------------------ game materials
TINT = {k+'_'+c: (k, colorsys.hsv_to_rgb(*(lambda h, s, v: (h, s*f, v))(*colorsys.rgb_to_hsv(*x)))) for k, f in (('jersey', .88), ('rib', .88), ('coat', .95), ('coatedge', .65), ('cranial', .88)) for c, x in scene.JERSEY.items()}          # f: how far the film's cloth has faded
for i, t in enumerate(crew.TONES): TINT['skin_%d' % i] = 'skin', [1-(1-a)*(1-t) for a in (.165, .149, .133)]      # skin tone of every body type
def game(name, M, fbx=False):
    """swap a procedural material for its baked version, in the plain wiring that both exporters understand"""
    base, tint = TINT.get(name, (name, None)); d = M[base]; m = bpy.data.materials.get(name) or bpy.data.materials.new(name); t = m.node_tree; t.nodes.clear(); b, o = t.nodes.new('ShaderNodeBsdfPrincipled'), t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0]); I = b.inputs
    def pic(f, to, data=True):
        q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(TEX+'/'+f, check_existing=True); q.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        if to: t.links.new(q.outputs[0], to)
        return q
    I['Roughness'].default_value, I['Metallic'].default_value, I['Specular IOR Level'].default_value = d['rough'], d['metal'], d['spec']; c = d['color']
    if isinstance(c, str) and tint and fbx: pic(name+'_color.jpg', I['Base Color'], False)
    elif isinstance(c, str):
        q = pic(c, None if tint else I['Base Color'], False)
        if tint: x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; s = [k for k in x.inputs if k.enabled]; s[0].default_value = 1.; s[2].default_value = (*tint, 1); t.links.new(q.outputs[0], s[1]); t.links.new(next(k for k in x.outputs if k.enabled), I['Base Color'])
        if d['alpha'] == 'color': t.links.new(q.outputs[1], I['Alpha'])
    else: I['Base Color'].default_value = (*(np.array(c)*(tint or 1)), 1)
    if d['alpha'] != 'color': I['Alpha'].default_value = d['alpha']
    if fbx and 'rough_fbx' in d: pic(d['rough_fbx'], I['Roughness'])
    elif 'orm' in d and not fbx:
        q = pic(d['orm'], I['Roughness']); t.links.new(q.outputs[0], I['Metallic'])
        if 'ao' in d: from io_scene_gltf2.blender.com import material_helpers as h; k = t.nodes.new('ShaderNodeGroup'); k.node_tree = bpy.data.node_groups.get(h.get_gltf_node_name()) or h.create_settings_group(h.get_gltf_node_name()); t.links.new(q.outputs[0], k.inputs['Occlusion'])          # contact shadows, red channel
    if 'normal' in d: k = t.nodes.new('ShaderNodeNormalMap'); pic(d['normal'], k.inputs[1]); t.links.new(k.outputs[0], I['Normal'])
    if 'emit' in d:
        I['Emission Strength'].default_value = d['strength']
        if isinstance(d['emit'], str): pic(d['emit'], I['Emission Color'], False)
        else: I['Emission Color'].default_value = (*d['emit'], 1)
    m.use_backface_culling = d['alpha'] in (1, 'color'); m.surface_render_method = 'BLENDED' if d['alpha'] != 1 else 'DITHERED'

# ------------------------------------------------------------------ moving parts of every asset: (lowest, highest) = degrees about the local Y axis, None = turns endlessly, or in full (kind, local axis, lowest, highest)
LID = .4                                                                      # metres the covers of the fighter's wheel bays wait above their place
ESC = {r'gun\d': (-150, 150), r'barrel\d': (-60, 8), r'spg\d': (-170, 170), r'tubes\d': (-90, 90), r'davit\d': (-180, 180), r'ciws\d': (-150, 150), r'radar\d': None, r'flag\d': (-180, 180), r'rudder\d': (-35, 35), r'prop\d': None}
MOVES = {'carrier_ship': {r'chainL\d': (-5, 5), 'anchorL': (-15, 15), r'ciws\d': (-150, 150), r'ram\d': (-150, 150), r'sparrow\d': (-150, 150), r'Elevator\d': ('slide', 'Z', L.HANGAR[0]+.05-L.DZ, 0), r'JBD\d': (0, 48), r'Shuttle\d': ('slide', 'X', 0, 92), 'SPS4[89]': ('turn', 'Z'), 'Flag': ('turn', 'Z', -180, 180)},
         'f18': {'slatO?.': (0, 34), 'flap.': (-40, 0), 'aileron.': (-42, 25), 'rudder.': (-40, 40), 'stab.': (-20, 24), 'fold.': (0, 98), 'gearN': (-90, 0), 'braceN': (-38, 0), 'linkN': (0, 80), 'launchbar': (-75, 60), 'holdback': (-6, 6), 'doorNA': (-100, 0), 'doorN[BR]': (0, 120), 'doorM.': (0, 150), 'lid.': ('slide', 'Z', -LID, 0),
                 'gearML': ('turn', (-.4415, .8273, .3473), 0, 76.4), 'gearMR': ('turn', (.4415, .8273, -.3473), 0, 76.4), 'canopy': (-38, 0), 'hook': (-50, 0), 'nozzle.': ('scale', 'XZ', .8, 1.02), 'wheel..': None},          # the main legs swing about a skewed axis, up into the engine trunk
         'e2d': {**support.RANGE['e2d'], 'gearM.': (0, 108)}, 'mh60': dict(support.RANGE['mh60']), 'destroyer': ESC, 'cruiser': ESC, 'supply_ship': ESC, 'deck_gear': {r'wheel\d+': None}, 'crew': {}}
NOTE = {'f18_holdback': 'belongs to the deck: show it only while the aircraft sits on the catapult', 'launchbar': 'at rest it is raised; at the upper end of its range it lies in the shuttle', 'f18_launchbar': 'at rest it is raised; 60 = down in the shuttle, -75 = along the leg before the wheels go up', 'f18_gearN': 'wheels up: turn launchbar to -75, linkN, braceN, gearN, gearM* and all doors to the far end of their ranges, then slide the lids down',
        **{'lid'+k: 'cover of a wheel bay: waits inside the body, slides down flush with the belly when the wheels are up' for k in 'NLR'}, 'chainL0': 'every link hangs on the one above it, the anchor on the last'}
def rule(asset, part):
    v = next((v for p, v in MOVES[asset].items() if re.fullmatch(p, part)), 0); return None if v == 0 else ('turn', 'Y') if v is None else v if v[0] in ('turn', 'slide', 'scale') else ('slide', *v) if isinstance(v[0], str) else ('turn', 'Y', *v)
def points(o, kids=True):
    """world-space vertices of a part and everything that hangs on it"""
    P = []
    for q in (o, *(o.children_recursive if kids else ())):
        if q.type == 'MESH': v = np.empty(len(q.data.vertices)*3, np.float32); q.data.vertices.foreach_get('co', v); m = np.array(q.matrix_world); P.append(v.reshape(-1, 3).astype(float)@m[:3, :3].T+m[:3, 3])
    return np.concatenate(P)
def facets(o):
    """world-space triangles of an object, the face each one belongs to, and the material slot of every face"""
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); t, p, k = np.empty(n*3, np.int32), np.empty(n, np.int32), np.empty(len(me.polygons), np.int32); me.loop_triangles.foreach_get('vertices', t); me.loop_triangles.foreach_get('polygon_index', p); me.polygons.foreach_get('material_index', k); return points(o, False)[t].reshape(-1, 3, 3), p, k
def clear(o, M): return np.array([M[TINT.get(m.name, (m.name,))[0]]['alpha'] != 1 for m in o.data.materials])                # slots with glass or decals
def soup(T): return BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T)*3).reshape(-1, 3).tolist()).ray_cast
def moved(o, kind, ax, k):
    """matrix that moves a part by k degrees or metres from rest"""
    v = Vector([float(c in ax) for c in 'XYZ']) if isinstance(ax, str) else Vector(ax); return o.matrix_basis @ (Matrix.Rotation(math.radians(k), 4, v) if kind == 'turn' else Matrix.Translation(v*k) if kind == 'slide' else Matrix.Diagonal((*[k if x else 1. for x in v], 1)))
def tris(o): return sum(len(p.vertices)-2 for p in o.data.polygons)
CUT = False          # the island base switches it on
def solid(objs, moving, M, soft):
    """game engines hide back faces: turn the pieces that show more of their back than of their front, and give faces seen from both sides a reversed copy (not on the soft ones, people, whose materials are two-sided instead).
    Seen = rays from random points of a face get away; static objects block each other, a moving part only itself, glass and decals nothing"""
    r = np.random.default_rng(1); K = 24; B = np.sort(r.random((K, 2)), 1); B = np.stack([B[:, 0], B[:, 1]-B[:, 0], 1-B[:, 1]], 1); turned = added = 0
    for G in filter(None, [[o for o in objs if o not in moving], *([o] for o in moving)]):
        W = {}
        for o in G: T, p, k = facets(o); W[o] = T, p, clear(o, M)[k]
        cast = soup(np.concatenate([T[~c[p]] for T, p, c in W.values()]))
        for o, (T, p, c) in W.items():
            bm = bmesh.new(); bm.from_mesh(o.data); isl = np.full(len(bm.faces), -1); n = 0
            for f in bm.faces:                                                                              # connected pieces
                if isl[f.index] >= 0: continue
                todo = [f]; isl[f.index] = n; n += 1
                for q in todo:
                    for e in q.edges:
                        for k in e.link_faces:
                            if isl[k.index] < 0: isl[k.index] = isl[q.index]; todo.append(k)
            N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; d = r.normal(size=(len(T), K, 3)); d *= (np.where(np.einsum('tkc,tc->tk', d, N) < 0, -1, 1)/np.linalg.norm(d, axis=2))[..., None]; P = np.einsum('kj,tjc->tkc', B, T); see = []
            for s in (1, -1): see.append(np.bincount(p, [sum(cast(a, b, 400.)[0] is None for a, b in zip(u, v)) for u, v in zip((P+N[:, None]*s*.002).tolist(), (d*s).tolist())], len(isl)))
            front, back = (np.bincount(isl, x)[isl] for x in see); flip = front < np.where(c, .1, 1)*back; away = np.where(flip, *see); bm.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in np.nonzero(flip)[0]]); C = np.array([f.calc_center_median()[:] for f in bm.faces]); lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9); np.minimum.at(lo, isl, C); np.maximum.at(hi, isl, C); girth = (np.bincount(isl, [f.calc_area() for f in bm.faces])/np.maximum((hi-lo).max(1), .02))[isl]
            two = (away > np.minimum((.05 if CUT else .08)*K*np.bincount(p, minlength=len(isl)), 2 if CUT else 3)) & ~((np.minimum(front, back) < .3*np.maximum(front, back)) & (girth < 1.5))          # tubes, sleeves and hems that show their inside only through an open end stay single: twice the triangles for a hole nobody finds
            two[[k.index for i in np.nonzero(two)[0] for e in bm.faces[i].edges for k in e.link_faces]] = True          # one ring more, for faces that the few rays missed
            two &= ~c & (o not in soft); turned += int(flip.sum()); added += int(two.sum())
            if CUT:          # front and back of a bent square must share their diagonal, or the back sticks out: cut first, then copy
                q = bm.faces.layers.int.new('twice'); bm.faces.ensure_lookup_table()
                for i in np.nonzero(two)[0]: bm.faces[i][q] = 1
                bmesh.ops.triangulate(bm, faces=bm.faces[:]); twice = [f for f in bm.faces if f[q]]
            else: twice = [bm.faces[i] for i in np.nonzero(two)[0]]
            new = [g for g in bmesh.ops.duplicate(bm, geom=twice)['geom'] if isinstance(g, bmesh.types.BMFace)] if twice else []
            for v in {v for g in new for v in g.verts}: q = sum((g.normal for g in v.link_faces), Vector())/len(v.link_faces); v.co -= q.normalized()*.002*(q.length > .4)              # 2 mm behind the front, or renderers without culling show dark patches; points on the rim of a thin blade stay, behind one side is before the other
            bmesh.ops.reverse_faces(bm, faces=new); bm.to_mesh(o.data); bm.free(); CUT and o.data.attributes.remove(o.data.attributes['twice']); o.data.update()
    print('back faces: %d turned, %d backed up' % (turned, added), flush=True)

def plain(o):
    """what a game needs of a mesh: one UV layer (markings move to their place on the marking sheet), no helper data, no unused material"""
    me = o.data; U = me.uv_layers; mi, n = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); me.polygons.foreach_get('loop_total', n); mark = [i for i, m in enumerate(me.materials) if m.name == 'f18mark']
    if mark: a, b = (np.empty(len(me.loops)*2, np.float32) for _ in 'ab'); U['UVMap'].data.foreach_get('uv', a); U['Mark'].data.foreach_get('uv', b); U['UVMap'].data.foreach_set('uv', np.where(np.repeat(np.repeat(mi == mark[0], n), 2), b, a))
    for k in ('Tile', 'Mark'): k in U and U.remove(U[k])
    for k in ('rest', 'tone'): k in me.attributes and me.attributes.remove(me.attributes[k])
    for i in sorted(set(range(len(me.materials)))-set(mi.tolist()), reverse=True): me.materials.pop(index=i)
def own(o, name, pick):
    """give the faces with pick(material names, face centres) their place on the map of a whole surface"""
    me = o.data; q = len(me.polygons); get = lambda k, t, n: (lambda a: (me.polygons.foreach_get(k, a), a.reshape(q, n))[1])(np.empty(q*n, t)); mi, n, c, N = get('material_index', np.int32, 1)[:, 0], get('loop_total', np.int32, 1)[:, 0], get('center', np.float32, 3), get('normal', np.float32, 3); k = pick(np.array([m.name for m in me.materials])[mi], c)
    me.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name)); me.polygons.foreach_set('material_index', np.where(k, len(me.materials)-1, mi).astype(np.int32)); f = np.repeat(np.arange(q), n); vi, uv, co = np.empty(len(f), np.int32), np.empty(len(f)*2, np.float32), np.empty(len(me.vertices)*3, np.float32); me.loops.foreach_get('vertex_index', vi); me.uv_layers[0].data.foreach_get('uv', uv); me.vertices.foreach_get('co', co); p = co.reshape(-1, 3)[vi]
    x0, x1, a0, a1 = WIN[name]; ends = np.abs(N).argmax(1)[f] == 0; port = N[f, 1] > 0; X = p[:, 0] if name == 'jbdface' else np.where(ends, p[:, 1]-40, p[:, 0]); u = (X-x0)/(x1-x0); w = np.stack([u, (p[:, 1]-a0)/(a1-a0)] if name == 'jbdface' else [np.where(port, 1-u, u), np.clip((p[:, 2]-a0)/(a1-a0), .001, .999)/2+.5*port], 1)          # transoms borrow plain side plating
    me.uv_layers[0].data.foreach_set('uv', np.where(k[f][:, None], w, uv.reshape(-1, 2)).astype(np.float32).ravel()); me.update(); return int(k.sum())
def lighten(o, n):
    """down to n triangles by joining the smallest details; painted skins, hulls, markings and lamps stay as they are"""
    me = o.data; hold = {v for p in me.polygons if any(k in me.materials[p.material_index].name for k in ('skin', 'mark', 'decal', 'hull', 'lamp')) for v in p.vertices}; o.vertex_groups.new(name='w').add([i for i in range(len(me.vertices)) if i not in hold], 1., 'REPLACE'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1., n/tris(o)); m.use_collapse_triangulate = True; m.vertex_group = 'w'; m.vertex_group_factor = 1.
    o.data = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.vertex_groups.clear(); o.data.validate(clean_customdata=False); o.data.set_sharp_from_angle(angle=math.radians(35))          # a detail squeezed flat has two faces on the same three points, and .fbx readers drop one of them

def export(name, roots, anim=False, more={}):
    """name.glb and name.fbx from these roots, and their entry in parts.json"""
    bpy.context.scene.render.fps = FPS; M = load('materials.json'); bpy.context.view_layer.update(); objs = {q for r in roots for q in (r, *r.children_recursive)}; mesh = [o for o in objs if o.type == 'MESH']; [plain(o) for o in mesh]; used = {m.name for o in mesh for m in o.data.materials}; parts = {}; P = np.concatenate([points(r) for r in roots])
    move = {o: rule(name, o.name.split('_')[-1]) for o in mesh if o not in roots}; [print('NO RANGE, add it to MOVES:', o.name) for o, q in move.items() if not q and o.parent.type == 'MESH' and not o.name.startswith('Pilot') and o.name not in more.get('switch', {}) and not o.data.shape_keys]; soft = {o for o in mesh if anim or o.name.startswith('Pilot')}; solid(mesh, [o for o in mesh if (move.get(o) or ('scale',))[0] != 'scale' or o in soft], M, soft)          # a nozzle opens and closes in its place: the body around it always hides its outside
    for o in bpy.data.objects: o.select_set(o in objs)
    for o in sorted(objs, key=lambda o: o.name):
        q = move.get(o)
        if not q: continue
        c0 = points(o).mean(0); b = o.matrix_basis.copy(); o.matrix_basis = moved(o, *q[:2], 8 if q[0] == 'turn' else 1.); bpy.context.view_layer.update(); p1 = points(o); o.matrix_basis = b; bpy.context.view_layer.update(); d = p1.mean(0)-c0; i = int(np.abs(d).argmax())
        v = [float(c in q[1]) for c in 'XYZ'] if isinstance(q[1], str) else q[1]; glb = lambda v: [v[0], v[2], -v[1]]         # local axes as each format stores them
        parts[o.name] = dict(parent=o.parent.name, move=q[0], axis_glb=q[0] != 'scale' and glb(v) or None, axis_fbx=q[0] != 'scale' and v or None, range=list(q[2:4]) or 'endless', unit={'turn': 'degrees', 'slide': 'metres', 'scale': 'factor'}[q[0]], positive=(('forward', 'to port', 'up') if d[i] > 0 else ('aft', 'to starboard', 'down'))[i] if q[2:] and abs(d[i]) > .004 else 'about its axis', test=np.round([p1.min(0), p1.max(0)], 3).tolist(), **{'note': n for k, n in NOTE.items() if o.name.endswith(k)})
    f = OUT+'/'+name
    for m in used: game(m, M, True)
    for m in [m for o in mesh for m in o.modifiers]: m.show_viewport = False                                # at rest anyway; saves bending every body in every frame of every clip
    bpy.ops.export_scene.fbx(filepath=f+'.fbx', use_selection=True, object_types={'EMPTY', 'MESH', 'ARMATURE'}, apply_scale_options='FBX_SCALE_ALL', mesh_smooth_type='FACE', use_triangles=True, add_leaf_bones=False, bake_anim=anim, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=.2, path_mode='RELATIVE')
    for m in [m for o in mesh for m in o.modifiers]: m.show_viewport = True
    for m in used: game(m, M); bpy.data.materials[m].use_backface_culling &= not any(m in o.data.materials for o in soft)                                                                               # second, because this exporter hides the skinned meshes while it samples and loses the selection
    bpy.ops.export_scene.gltf(filepath=f+'.glb', export_format='GLB', use_selection=True, export_animations=anim, export_anim_slide_to_zero=True, export_optimize_disable_viewport=True, export_skins=anim, export_image_quality=92)
    info = dict(forward='+X', triangles=sum(map(tris, mesh)), meshes=len(mesh), nodes=len(objs), materials=len(used), bounds_xyz_up_z=np.round([P.min(0), P.max(0)], 3).tolist(), megabytes={k: round(os.path.getsize(f+'.'+k)/1e6, 1) for k in ('glb', 'fbx')}, roots=[r.name for r in roots], optional={o.name: tris(o) for o in mesh if o.name.startswith('Pilot')}, **more, parts=parts); merge('parts.json', {name: info}); print('EXPORTED', name, {k: v for k, v in info.items() if k != 'parts'}, len(parts), 'parts', flush=True)

# ------------------------------------------------------------------ assets
def ship():
    M = scene.ship(); root = bpy.data.objects.new('carrier_ship', None); scene.coll('Ship').objects.link(root)
    for i in range(1, 5): M['Elevator%d' % i].location.z = L.DZ; M['JBD%d' % i].rotation_euler.y = 0; own(M['JBD%d' % i], 'jbdface', lambda m, c: m == 'jbdface')                  # rest state: everything flush with the deck
    for o in M.values(): o.parent = o.parent or root
    return [root]
def jet():
    """the fighter: tip missiles go up with the folding wings, the nose leg swings about a point that leaves room between belly and cockpit, and the belly skin that the film's flying jets have
    in place of the wheel bays becomes three covers"""
    g, shut = hornet.f18(), hornet.f18(gear=False); key = lambda q, f: frozenset(tuple(round(c, 3) for c in q.v[i]) for i in f); have = {key(g, f) for f, m in zip(g.f, g.m) if m == 'f18skin'}
    g.p = [('foldL' if g.v[f[0]][1] > 0 else 'foldR') if p is None and min(abs(g.v[i][1]) for i in f) > 6.3 else p for f, p in zip(g.f, g.p)]; g.piv['gearN'] = None, Matrix.Translation(hornet.V(5.57, 0, 1.655)); new = [f for f, m in zip(shut.f, shut.m) if m == 'f18skin' and key(shut, f) not in have]
    for n, (a, b), side in (('N', hornet.WELL[:2], 0), ('L', hornet.MWEL, 1), ('R', hornet.MWEL, -1)):
        Q = [f for f in new if all(a-.01 < hornet.X-shut.v[i][0] < b+.01 and shut.v[i][2] < 1.6 and (shut.v[i][1]*side > .3 if side else abs(shut.v[i][1]) < .3) for i in f)]; ids = sorted({i for f in Q for i in f}); at = {i: k for k, i in enumerate(ids)}; P = [shut.v[i] for i in ids]
        with g.part('lid'+n, sum(map(Vector, P), Vector())/len(P)): g.add(P, [tuple(at[i] for i in f) for f in Q], 'f18skin')
    for k, a in (('doorNB', 120), ('doorNR', 120), ('doorML', 150), ('doorMR', 150)): p, m = g.piv[k]; n, d = m.col[1].to_3d(), Vector((0, 0, .06)); g.piv[k] = p, Matrix.Translation(d/2+n.cross(d)/math.tan(math.radians(a/2))/2) @ m          # hinges a little off their real place, so that shut doors end 6 cm higher, inside the covers
    return g
def planes():
    """the three types, wings and rotors spread, gear down, with their pilots seated as in scene.crews()"""
    out, A, h = {}, {}, support.hinge; support.hinge = lambda g, n, p, q, a, *k, **o: (A.__setitem__(n, a), h(g, n, p, q, a, *k, **o))[1]; support.mh60(folded=True); support.hinge = h; MOVES['mh60'] = {**{n: (min(a, 0.), max(a, 0.)) for n, a in ((n, round(a, 1)) for n, a in A.items() if n[:5] == 'foldB')}, **support.RANGE['mh60']}          # every rotor blade folds by its own angle, known to the stowed build
    for k, g, x, z, ys in (('f18', jet(), hornet.X-4.98, 2.40, (0,)), ('e2d', support.e2d(), support.HX-2.45, 1.90, (.45, -.45)), ('mh60', support.mh60(), support.SX-2.0, 1.08, (.52, -.52))):
        R = g.rig(k); out[k] = [R[None]]
        for n in 'NLR'*(k == 'f18'): R['lid'+n].location.z += LID
        for p, n in LIGHT.get(k, {}).items(): lighten(R[p or None], n)
        if k == 'f18': g = Geo(rest=True); hornet.seat_print(g, hornet.X-hornet.PEL[0], hornet.PEL[1], True); q = [R[None], g.rig('sign')[None]]; bpy.context.view_layer.update()
        if k == 'f18':
            with bpy.context.temp_override(active_object=q[0], object=q[0], selected_objects=q, selected_editable_objects=q): bpy.ops.object.join()          # the letters come after the lightening, which would crush them
        for i, y in enumerate(ys): o = scene.link('Pilot_%s%d' % (k, i), crew.to_mesh('Pilot', *crew.pilot(.25*(-1)**i, 0., i*3., detail='g')), 'Crew', (x, y, z)); o.parent = R[None]
    return out
LIGHT = {'f18': {'': 32000, 'nozzleL': 2700, 'nozzleR': 2700, 'gearN': 4000, 'gearML': 3400, 'gearMR': 3400}, 'e2d': {'': 34000}, 'mh60': {'': 34000}, 'cruiser': {'': 56700}}          # triangles for parts that are modelled for close-ups
def escorts():
    """destroyer, cruiser and supply ship with their game geometry; the plating gets the weathered paint of the film, baked on a map of its own"""
    out = {}
    for k, f, no, F, m in (('destroyer', escort.destroyer, '163', escort.DD, 'esc_hull'), ('cruiser', escort.cruiser, '87', escort.CG, 'esc_hull'), ('supply_ship', escort.supply, '12', escort.SP, 'esc_hull2')):
        R = f(no=no, fine=False).rig(k); out[k] = [R[None]]; own(R[None], m, lambda n, c: (n == 'esc_side') | np.isin(n, ('red', 'black')) & (c[:, 2] < F.boot)); [lighten(R[p or None], n) for p, n in LIGHT.get(k, {}).items()]
    return out
def yellow():
    """every builder in gear.py that needs no arguments, and the variants, side by side"""
    F = {k: f for k, f in vars(gear).items() if inspect.isfunction(f) and f.__module__ == 'gear' and all(p.default is not p.empty for p in inspect.signature(f).parameters.values())}; F.update(tractor_huffer=lambda: gear.tractor(True), skid_missile=lambda: gear.skid('missile'), skid_empty=lambda: gear.skid(None)); y, R = 0., []
    for k in sorted(F): o = F[k]().rig(k)[None]; bpy.context.view_layer.update(); q = points(o); o.location.y = y-q[:, 1].min(); y += float(np.ptp(q[:, 1]))+1.; R.append(o)
    return R
def everything(): ship(); planes(); escorts(); yellow()

WHO = {'yellow': (7, 'director'), 'green': (1, 'hookup'), 'red': (4, 'ordnance'), 'purple': (3, 'fuel'), 'blue': (2, 'chains'), 'brown': (5, 'captain'), 'white': (6, 'checker')}          # jersey -> body type of crew.TYPES and job of crew.JOBS
def clips():
    """every clip of motion.py at 30 fps, its idle in other stances, a seat for drivers, and the pilot on the catapult and in formation; loops end on their first frame
    -> {name: (pose vectors, metres ahead, metres to the left, turn, facts)}"""
    C = {}; still = lambda n: (np.zeros(n),)*3; loop = lambda f, T: np.array([(lambda w: f(t+T)*(1-w)+f(t)*w)(float(crew.ss(0, 1, t))) for t in np.arange(round(T*FPS)+1)/FPS])          # the first second fades in from what follows the end
    def take(key, name, **o):
        T, i = motion.plan(name, **o).t, motion.info(name, **o); n = round(T*FPS); X, *go = map(np.array, zip(*[motion.clip(name, T*k/n, **o) for k in range(n+1)])); X[-1] = X[0] if i['loop'] else X[-1]; C[key] = X, *go, {k: i[k] for k in ('loop', 'metres', 'marks', 'props')}
    for k in motion.CLIPS: take(k, k)
    for p in ('hips', 'arms_crossed', 'hold'): take('idle_'+p, 'idle', pose=p)
    def fly(kw):
        """the pose vector that crew.pilot arrives at with its last call of fk"""
        got, fk, bend = [], crew.fk, crew.deform; crew.fk, crew.deform = lambda X, J: (got.append(np.array(X).ravel()), fk(X, J))[1], lambda b, *a: b['V']; crew.pilot(**kw, detail='g'); crew.fk, crew.deform = fk, bend; return got[-1]
    X = loop(lambda t: motion.alive(motion.V['sit'].copy(), t, 3., .5), 5.); C['sit'] = X, *still(len(X)), dict(loop=True, metres=0., marks={}, props='both hands on a wheel or handle')
    X = np.array([fly(motion.pilot_launch(k/FPS-8)) for k in range(12*FPS+1)]); C['pilot_launch'] = X, *still(len(X)), dict(loop=False, metres=0., marks={'salute': 3.45, 'hand on the frame': 5.65, 'fire': 8., 'flying': 11.}, props='origin = hip joint on the seat')
    X = loop(lambda t: fly(motion.pilot_formation(t)), 7.); C['pilot_formation'] = X, *still(len(X)), dict(loop=True, metres=0., marks={}, props='origin = hip joint on the seat; the leader flies on his left'); return C
def people():
    """one shared 53-bone skeleton; seven jerseys on seven body types and the pilot, each at three levels of detail"""
    lib = crew.library(); ref = lib['pilot', '0', '1']; J, T, B = ref['J'], ref['T'], crew.BONES; ar = bpy.data.armatures.new('crew_rig'); A = bpy.data.objects.new('Armature', ar); scene.coll('Crew').objects.link(A)          # Unreal drops the extra root node only under this name
    bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT'); E = ar.edit_bones; E.new('root').tail = (0, .2, 0)
    for i, b in enumerate(B): e = E.new(b); e.head, e.tail, e.parent = J[i], T[i], E[crew.PAR[b] or 'root']
    bpy.ops.object.mode_set(mode='OBJECT')
    def person(name, b, new={}):
        b = dict(b); V = crew.deform(b, np.tile(np.eye(3), (len(B), 1, 1)), b['J'], gust=0); W = b['_'][0].copy(); U = b['ui']; W[U] += b['us']*(np.einsum('nk,nkb->nb', b['uw'], W[b['ut']])-W[U]) if len(U) else 0          # what is worn beneath the coat lies under it as in the film, and moves with it, or it would come through in every bend
        i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w /= w.sum(1, keepdims=True); b['V'] = (V+np.einsum('nk,nkc->nc', w, (J-b['J'])[i])).astype(np.float32); b['names'] = [new.get(str(x), str(x)) for x in b['names']]; me = crew.to_mesh(name, b)     # joints of all body types moved on to the shared skeleton
        bm = bmesh.new(); bm.from_mesh(me); d = bm.verts.layers.deform.verify()
        for v, i, w in zip(bm.verts, i.tolist(), w.tolist()):
            for k, x in zip(i, w):
                if x > .002: v[d][k] = x
        bm.to_mesh(me); bm.free(); o = scene.link(name, me, 'Crew'); [o.vertex_groups.new(name=x) for x in B]; o.parent = A; o.modifiers.new('rig', 'ARMATURE').object = A; return o
    for n, d in enumerate('10g'):
        person('pilot_LOD%d' % n, lib['pilot', '0', d], {'skin': 'skin_0'})
        for c, (k, job) in WHO.items(): person('crew_%s_LOD%d' % (c, n), crew.outfit(k, d, job, 3), {**{q: q+'_'+c for q in ('jersey', 'rib', 'coat', 'coatedge', 'cranial')}, 'skin': 'skin_%d' % k})
    info = {}; rest = {b: np.array(ar.bones[b].matrix_local.to_3x3()) for b in B}; A.animation_data_create()
    for name, (X, ahead, left, turn, facts) in clips().items():
        R, P = crew.fk(X, J); n = len(X); P = P-P[:, :1] if name[:6] == 'pilot_' else P; a = bpy.data.actions.new(name); s = a.slots.new(id_type='OBJECT', name='Armature'); cb = a.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(s, ensure=True); t = np.arange(n, dtype=np.float32)
        def curve(path, k, y): f = cb.fcurves.new(path, index=k); f.keyframe_points.add(n); f.keyframe_points.foreach_set('co', np.stack([t, y], 1).astype(np.float32).ravel()); f.update()
        for k, y in enumerate((ahead, left, 0*t)): curve('pose.bones["root"].location', k, y)                    # where the body goes and faces; everything else is relative to this bone
        for k, y in enumerate((np.cos(turn/2), 0*t, 0*t, np.sin(turn/2))): curve('pose.bones["root"].rotation_quaternion', k, y)
        for i, b in enumerate(B):
            Q = rest[b]; M = Q.T@(R[:, crew.IX[crew.PAR[b]]].transpose(0, 2, 1) if crew.PAR[b] else np.eye(3))@R[:, i]@Q; q = np.array([Matrix(m).to_quaternion() for m in M])                       # turn relative to the parent, seen from the bone's own rest axes
            for k in range(1, n): q[k] *= 1 if q[k]@q[k-1] >= 0 else -1
            for k in range(4): curve('pose.bones["%s"].rotation_quaternion' % b, k, q[:, k])
            if not crew.PAR[b]:
                for k in range(3): curve('pose.bones["%s"].location' % b, k, ((P[:, i]-J[i])@Q)[:, k])
        m = n//2; Z = np.array(Matrix.Rotation(turn[m], 3, 'Z')); info[name] = dict(seconds=round((n-1)/FPS, 3), **facts, turn_degrees=round(math.degrees(turn[-1]), 1), test=[m, {b: (Z@P[m, crew.IX[b]]+[ahead[m], left[m], 0]).round(3).tolist() for b in ('head', 'hand_l', 'hand_r', 'foot_l', 'foot_r')}]); A.animation_data.action = a; A.animation_data.action_slot = s
    A.animation_data.action = bpy.data.actions['idle']; A.animation_data.action_slot = bpy.data.actions['idle'].slots[0]; bpy.context.scene.frame_set(0)
    for k, (q, c) in TINT.items():                                                                          # FBX has no tint, so it gets coloured copies
        f = load('materials.json')[q]['color']
        if isinstance(f, str): im = bpy.data.images.load(TEX+'/'+f); w, h = im.size; x = np.empty(w*h*4, np.float32); im.pixels.foreach_get(x); x = x.reshape(h, w, 4)[..., :3]; x = np.where(x < .04045, x/12.92, ((x+.055)/1.055)**2.4)*np.array(c, np.float32); bpy.data.images.remove(im); KEPT.clear(); save(x, k+'_color.jpg')
    return [A], dict(two_sided='clothes, straps and hair are single sheets: the .glb marks the crew materials as two-sided, after importing the .fbx switch that on in the engine', clips=info, root_motion='position and heading are on the bone root, the body moves in place below it', bodies={'crew_'+c: dict(job=job, body='%s %s, %s' % crew.TYPES[k], real_height=crew.WHO[k]['h']) for c, (k, job) in WHO.items()}, skeleton_height=1.77, size_note='every body is fitted to the shared skeleton; scale a character by real_height / skeleton_height to give it its own size')

# ------------------------------------------------------------------ checks
def backs(G, M, soft=False, n=60000, ground=False):
    """percentage of rays from outside that meet the back of a face first, where an engine shows a hole (soft: count two-sided materials as well; ground: what stands on the ground is only seen from above)"""
    F = [(o, *facets(o)) for o in G]; T = np.concatenate([T[~clear(o, M)[k][p]] for o, T, p, k in F]); N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); A = np.linalg.norm(N, axis=1); r = np.random.default_rng(2); i = np.r_[r.choice(len(T), n//2, p=A/A.sum()), r.integers(0, len(T), n//2)]; d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d[:, 2] = np.where(ground, -np.abs(d[:, 2]), d[:, 2]); cast = soup(T); S = np.concatenate([np.array([soft or m.use_backface_culling for m in o.data.materials])[k][p][~clear(o, M)[k][p]] for o, T, p, k in F])
    hit = [(cast(a, b)[2], b) for a, b in zip((T[i].mean(1)-d*600).tolist(), d.tolist())]; return 100*sum(j is not None and S[j] and N[j]@b > 1e-3*A[j] for j, b in hit)/n
def unread(G, moving=()):
    """number of marking triangles, and how many of them read mirrored or upside down; on moving parts, like the arm of a crane, only mirrored ones count"""
    n = bad = 0
    for o in G:
        T, p, k = facets(o); w = np.array([x.name.split('.')[0] in ('decal', 'f18mark', 'a_mark') for x in o.data.materials], bool)[k][p]
        if not w.any(): continue
        t, uv = np.empty(len(p)*3, np.int32), np.empty(len(o.data.loops)*2, np.float32); o.data.loop_triangles.foreach_get('loops', t); o.data.uv_layers[0].uv.foreach_get('vector', uv); U = uv.reshape(-1, 2)[t].reshape(-1, 3, 2)[w].astype(float); T = T[w]; a, b, c, d = U[:, 1]-U[:, 0], U[:, 2]-U[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]
        area = a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]; N = np.cross(c, d); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; up = (d*a[:, :1]-c*b[:, :1])*np.sign(area)[:, None]; up /= np.maximum(np.linalg.norm(up, axis=1), 1e-12)[:, None]; n += len(T); bad += int(((area < 0) | (o.name not in moving) & (np.abs(N[:, 2]) < .7) & (up[:, 2] < -.3)).sum())
    return n, bad
def verify():
    """re-import every file (env ONLY=name,name: these) into an empty scene and compare it with what was exported"""
    J = load('parts.json'); M = load('materials.json'); bad = []; J = {k: J[k] for k in os.environ['ONLY'].split(',')} if os.environ.get('ONLY') else J
    for name, e in J.items():
        for ext in ('glb', 'fbx'):
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS; f = '%s/%s.%s' % (OUT, name, ext); (bpy.ops.import_scene.gltf if ext == 'glb' else bpy.ops.wm.fbx_import)(filepath=f); O = bpy.data.objects; say = lambda ok, *t: (print('  ', 'ok  ' if ok else 'FAIL', *t), ok or bad.append((name, ext, *t)))
            for a in bpy.data.armatures: a.pose_position = 'REST'
            bpy.context.view_layer.update(); mesh = [o for o in O if o.type == 'MESH' and not o.name.startswith('Icosphere')]; print(name, ext); P = np.concatenate([points(o, False) for o in mesh] or [np.zeros((1, 3))])
            say(len(mesh) == e['meshes'] and sum(map(tris, mesh)) == e['triangles'], len(mesh), 'meshes', sum(map(tris, mesh)), 'triangles'); d = np.abs(np.array([P.min(0), P.max(0)])-e['bounds_xyz_up_z']).max(); say(d < .01, 'bounds differ by %.4f m' % d)
            I = [i for i in bpy.data.images if i.type == 'IMAGE']; say(all(i.size[0] for i in I), len(I), 'images loaded'); worst = (0, '')
            if ext == 'glb': h = max(backs([o], M, True) for o in mesh) if 'two_sided' in e else backs(mesh, M, ground='ground' in e); say(h < (4 if 'two_sided' in e else .5), '%.2f%% of views from outside meet a back face' % h); 'two_sided' in e and say(not any(m.use_backface_culling for o in mesh for m in o.data.materials), 'all crew materials are two-sided')          # single sheets show a few edges from behind; more would be a piece turned inside out
            n, k = unread(mesh, e['parts']); say(not k, '%d of %d marking triangles mirrored or upside down' % (k, n)) if n else None
            for k, p in e['parts'].items():
                o = O.get(k)
                if not o: say(False, 'missing part', k); continue
                b = o.matrix_basis.copy(); o.matrix_basis = moved(o, p['move'], Vector(p['axis_fbx']) if p['axis_fbx'] else 'XZ', 8 if p['move'] == 'turn' else 1.); bpy.context.view_layer.update(); q = points(o); worst = max(worst, (float(np.abs([q.min(0), q.max(0)]-np.array(p['test'])).max()), k)); o.matrix_basis = b
            say(worst[0] < .02, len(e['parts']), 'parts moved about their hinges, worst error %.4f m %s' % worst) if e['parts'] else None
            if 'clips' in e: a = {x.name.split('|')[-1]: x for x in bpy.data.actions}; say(set(e['clips']) <= set(a), len(a), 'actions'); say(all(abs((a[k].frame_range[1]-a[k].frame_range[0])/bpy.context.scene.render.fps-c['seconds']) < .05 for k, c in e['clips'].items() if k in a), 'clip lengths'); say(len(bpy.data.armatures) == 1 and len(bpy.data.armatures[0].bones) == e.get('bones', 53), len(bpy.data.armatures), 'armature,', len(bpy.data.armatures[0].bones), 'bones')
            if 'clips' in e:
                R = next(o for o in O if o.type == 'ARMATURE'); R.data.pose_position = 'POSE'; R.animation_data_create(); [setattr(t, 'mute', True) for t in R.animation_data.nla_tracks]; worst = (0, '')
                for k, c in e['clips'].items(): x = a[k]; R.animation_data.action = x; R.animation_data.action_slot = x.slots[0]; bpy.context.scene.frame_set(round(x.frame_range[0])+c['test'][0]); worst = max([worst, *[((R.matrix_world @ R.pose.bones[b].head-Vector(p)).length, k+' '+b) for b, p in c['test'][1].items()]])
                say(worst[0] < (.03 if e.get('bones', 0) > 100 else .005), 'joints halfway through every clip, worst error %.4f m %s' % worst)
    print('VERIFY', 'FAILED %s' % bad if bad else 'all good'); assert not bad

STAGE = dict(bake=tiles, skins=skins, hull=lambda: unique('hull', 16384, 4096, 4), deck=lambda: unique('deck', 16384, 4096, 4), escort=lambda: [unique('esc_hull', 8192, 2048, 2), unique('esc_hull2', 8192, 2048, 2), unique('jbdface', 1024, 2048, 1)],
             ship=lambda: export('carrier_ship', ship()), aircraft=lambda: [export(k, r) for k, r in planes().items()], escorts=lambda: [export(k, r) for k, r in escorts().items()], gear=lambda: export('deck_gear', yellow()), crew=lambda: (lambda r, i: export('crew', r, True, i))(*people()), verify=verify)
if __name__ == '__main__':
    for s in sys.argv[sys.argv.index('--')+1:]: t = time.time(); fresh() if s != 'verify' else None; STAGE[s](); print('STAGE %s done in %.0fs' % (s, time.time()-t), flush=True)
