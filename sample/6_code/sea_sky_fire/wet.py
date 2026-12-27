"""The storm on the ground, inside Blender: darker sky, shadow of the clouds, lightning, lamps that wake up with the alarm, wet concrete, puddles with rings of rain. Used by isle.py.
S = wet.Storm(sun) after the base is built and before the jets are, S.at(m) for every picture. The pictures of the sky come from: python 6_code/sea_sky_fire/stormy.py bake"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, os, math, numpy as np
from mathutils import Vector, Matrix
import mission as X, stormy
from mission import ss, W, TX, TZ
from materials import N, new
D = bpy.data; rad = math.radians; link = lambda o: (bpy.context.scene.collection.objects.link(o), o)[1]
TN = math.tan(rad(14.5)); SU = stormy.SU
def more(m): n = N.__new__(N); n.t, n.m = m.node_tree, m; return n
def share(n, k, own=False): return n('ShaderNodeAttribute', attribute_type='OBJECT' if own else 'VIEW_LAYER', attribute_name=k, out=2)          # a number that is set for every picture: scene['wet'], or an object's own
def tap(b, k): s = b.inputs[k]; return s.links[0].from_socket if s.is_linked else tuple(s.default_value)[:3] if k == 'Base Color' else s.default_value
def rings(n, P):
    """rain on water: every cell of three patterns is a drop that falls again and again, its ring grows and dies"""
    t = share(n, 'raint'); H = None
    for k, (s, r, o) in enumerate(((4.3, 1.55, 0.), (6.1, 1.9, .37), (8.7, 2.3, .71))):
        v = n('ShaderNodeTexVoronoi', n.v('ADD', P, (13.7*k, 5.1*k, 0)), Scale=s, voronoi_dimensions='2D').node; ph = n.f('FRACT', n.add(n.mul(t, r), n.add(n('ShaderNodeSeparateColor', v.outputs[1]), o))); x = n.mul(n.f('SUBTRACT', v.outputs[0], n.mul(ph, .85)), 30.); e = n.f('EXPONENT', n.mul(n.mul(x, x), -.05)); a = n.f('SUBTRACT', 1., ph); h = n.mul(n.mul(n.f('SINE', x), e), n.mul(n.mul(a, a), 1/(1+.35*k))); H = h if H is None else n.add(H, h)
    near = n.ss(n('ShaderNodeCameraData', out=2), 60., 6.); return n('ShaderNodeBump', n.mul(near, share(n, 'rain')), .0021, Height=n.add(H, n.mul(n.noise(2.2, P, 2., .5), .35)))
def soak(m, gloss=.15, pools=False):
    """a film of water on what is there: darker, shinier, more of it where it can lie; on roads and slabs it stands in the hollows as a mirror"""
    b = next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
    if not b: return
    n = more(m); w = share(n, 'wet'); g = n('ShaderNodeNewGeometry').node.outputs; P = g['Position']; up = n.ss(n('ShaderNodeSeparateXYZ', g['Normal'], out=2), .05, .75); film = n.mul(w, n.mul(n.lerp(up, .45, 1.), n.lerp(n.noise(.8, P, 3., .6), .55, 1.05))); c, r = tap(b, 'Base Color'), tap(b, 'Roughness'); L = m.node_tree.links.new
    c = n.mix(n.mul(film, .80), c, n.mix(1., c, (.34, .335, .35), 'MULTIPLY')); r = n.lerp(film, r, gloss)
    if pools:
        low = n.add(n.mul(n.noise(.085, P, 3., .55), .62), n.add(n.mul(n.noise(.45, P, 4., .6), .28), n.mul(n.noise(3.1, P, 3., .6), .10))); p = n.mul(n.ss(low, .512, .528), w); c = n.mix(p, c, n.mix(1., c, (.42, .41, .40), 'MULTIPLY')); r = n.lerp(p, r, .012); q = tap(b, 'Normal') if b.inputs['Normal'].is_linked else g['Normal']; L(n.mix(p, q, rings(n, P)), b.inputs['Normal'])
    L(c, b.inputs['Base Color']); L(r, b.inputs['Roughness'])
def pools(floor, near, out):
    """real water in the lowest places of the beaten earth"""
    m, n = new('pool'); P = n('ShaderNodeNewGeometry').node.outputs['Position']; n.end(n.bsdf(Base_Color=(.040, .032, .022), Roughness=.012, IOR=1.33, Normal=rings(n, P)))
    for i, (x0, x1, y0, y1) in enumerate(near):
        c = .5; x, y = np.meshgrid(np.arange(x0, x1, c), np.arange(y0, y1, c), indexing='ij'); z = floor(x+c/2, y+c/2); free = out(x+c/2-TX, y+c/2) > .1; level = np.quantile(z[free], .13); k = free & (z < level+.09); a, b = x[k], y[k]; V = np.stack([a, b, a+c, b, a+c, b+c, a, b+c], 1).reshape(-1, 2); me = D.meshes.new('Pool%d' % i); me.from_pydata([(*q, level) for q in V], [], np.arange(len(V)).reshape(-1, 4).tolist()); me.materials.append(m); link(D.objects.new('Pool%d' % i, me))
def eyes(o, mat='a_lens'):
    """where a vehicle's headlamps are, in its own metres"""
    me = o.data; k = [i for i, q in enumerate(me.materials) if q and q.name == mat]; P = [(p.center.copy(), p.area) for p in me.polygons if p.material_index in k and p.normal.x > .8]; g = {}
    for c, a in P: g.setdefault((round(c.x/.3), round(c.y/.24), round(c.z/.24)), []).append((c, a))
    return [sum((c*a for c, a in q), Vector())/max(sum(a for _, a in q), 1e-9) for q in g.values()]
class Storm:
    LIT = ('House', 'Bunker', 'Guards', 'Post', 'Shelter', 'Radio', 'Gun', 'Lorry', 'Jeep4', 'Panzer0', 'Reload', 'Cabin', 'Generator', 'Area')          # whose lamps burn
    def __init__(s, floor=None, near=(), out=None, sheet=None):
        sc = s.sc = bpy.context.scene; s.old = {}
        for k in ('wet', 'rain', 'raint', 'lamps'): sc[k] = 0.
        rd = lambda k: np.fromfile('%s/8_work/simulations/sky/env/%s.f32' % (HERE, k), np.float32); nt = sc.world.node_tree; s.env = next(q for q in nt.nodes if q.type == 'TEX_ENVIRONMENT'); im = s.env.image; a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); s.E = dict(clear=a.reshape(im.size[1], im.size[0], 4)); s.space = im.colorspace_settings.name
        for k in ('under', 'mid', 'open', 'over'):
            e = rd(k).reshape(1024, 2048, 3)[::-1]
            if k != 'over': e = e.copy(); e[:512] = np.clip(e[512:], 0, 60).mean((0, 1))*np.array([.30, .27, .20], np.float32)          # what the land gives back
            s.E[k] = np.dstack([e*dict(mid=2.0, under=1.35, open=1.2).get(k, 1.), np.ones(e.shape[:2], np.float32)])          # an eye under a storm opens; the light of the sky is lifted here, not the whole picture
        i = np.arange(1200); i = np.minimum(i, i[::-1])/60; i = np.minimum(i[:, None], i[None]).clip(0, 1); i = i*i*(3-2*i)          # the sheet ends 6 km out: its shadows fade there, or a cloud cut by the edge leaves a dark square on the sea
        s.map = [1-.86*i*(1-np.maximum(rd(k).reshape(1200, 1200)[::-1], stormy.breaks())) for k in ('shut', 'torn')]; s.mix = None
        # shadow of the clouds: a sheet high over the island that only the sun's rays notice
        z = 745.; P = np.array([(-6000, -6000), (6000, -6000), (6000, 6000), (-6000, 6000)], float); P = P@stormy.R3[:2, :2]+[TX, 0]+SU*z/TN; me = D.meshes.new('Clouds'); me.from_pydata([(*q, z) for q in P], [], [(0, 1, 2, 3)]); me.uv_layers.new(name='UVMap').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); s.o = o = link(D.objects.new('Clouds', me)); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = False
        m, n = new('cloudshadow'); s.im = n('ShaderNodeTexImage', n('ShaderNodeUVMap')).node; s.im.extension = 'EXTEND'; su = (SU[0]*math.cos(rad(14.5)), SU[1]*math.cos(rad(14.5)), math.sin(rad(14.5))); ray = n.v('DOT_PRODUCT', n('ShaderNodeNewGeometry').node.outputs['Incoming'], tuple(-float(q) for q in su), out=1); n.end(n('ShaderNodeBsdfTransparent', n.mix(n.f('GREATER_THAN', ray, .9975), (1, 1, 1), s.im.outputs[0]))); me.materials.append(m)
        s.flash = []
        for k, w in (('Flash', 1.), ('Gleam', .14)):          # a stroke lights every surface, but the wet ground mirrors only a little of it, or the valley looks full of snow
            l = D.lights.new(k, 'SUN'); l.angle = rad(60 if w < 1 else 16); l.color = (.80, .88, 1.); l['w'] = w; o = link(D.objects.new(k, l)); o.visible_glossy, o.visible_diffuse = w < 1, w == 1; s.flash.append(o)
        s.spots = []; s.beacons = []; s.lit = []
        if floor is None: return
        # --- lamps
        def spot(name, e, size, col, soft=.2, blend=.6): l = D.lights.new(name, 'SPOT'); l.energy = 0; l.spot_size = rad(size); l.spot_blend = blend; l.color = col; l.shadow_soft_size = soft; o = link(D.objects.new(name, l)); o['full'] = float(e); return o
        aim = lambda d: Vector(d).to_track_quat('-Z', 'Y').to_euler()
        for i, o in enumerate(sorted((o for o in D.objects if o.name.startswith('Flood')), key=lambda o: math.hypot(o.location.x-TX+300, o.location.y+110))):
            a = o.rotation_euler.z; d = Vector((math.sin(a), -math.cos(a), 0)); q = spot('Spot%d' % i, 5200, 128, (1., .90, .74)); q.location = o.location+Vector((0, 0, 11.2))+d*.45; q.rotation_euler = aim((d.x, d.y, -.9)); s.spots.append((q, o, 21.15+.13*i))
        m = D.materials['c_lampglass']; n = more(m); b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1., .90, .74, 1); m.node_tree.links.new(n.mul(share(n, 'lit', True), 95.), b.inputs['Emission Strength'])
        m = D.materials['a_lens']; n = more(m); b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1., .93, .80, 1); m.node_tree.links.new(n.mul(share(n, 'lit', True), 60.), b.inputs['Emission Strength'])
        for o in list(D.objects):
            if o.type == 'MESH' and o.name.startswith(s.LIT) and any(q and q.name == 'a_lens' for q in o.data.materials): s.lit.append((o, 21.3+(hash_(o.name) % 97)/70.))
        for name in ('LorryC', 'Lorry0', 'Lorry1', 'Gun0', 'Gun1', 'Jeep4', 'Panzer0'):
            o = D.objects.get(name)
            for p in (eyes(o) if o and o.type == 'MESH' else [])[:4]: q = spot('Beam', 1500, 62, (1., .93, .80), .06, .8); q.parent = o; q.location = p+Vector((.12, 0, 0)); q.rotation_euler = aim((1, 0, -.09)); s.spots.append((q, None, 21.3+(hash_(name) % 97)/70.))
        # lit windows
        m = D.materials.get('b_pane'); b = m and next((q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
        if b: n = more(m); P = n('ShaderNodeNewGeometry').node.outputs['Position']; r = n('ShaderNodeTexWhiteNoise', n.v('FLOOR', n.v('MULTIPLY', P, (1/3.4, 1/3.4, 1/3.3))), out=0); b.inputs['Emission Color'].default_value = (1., .60, .25, 1); m.node_tree.links.new(n.mul(n.mul(n.f('GREATER_THAN', r, .62), n.lerp(r, .1, .75)), share(n, 'lamps')), b.inputs['Emission Strength'])
        # alarm: red lamps that turn on poles, gate and roof
        for i, (x, y, z) in enumerate(((-296, -86, 11.55), (-200, -61, 11.55), (-74, -50.5, 11.55), (-32, -52, 11.55), (-205.5, -36.8, 3.3), (-24, -34.5, 18.2), (40, 48, 11.55))):
            m, n = new('alarm%d' % i); e = n('ShaderNodeEmission', (1., .035, .010), 1.); n.end(e); me = D.meshes.new('Alarm%d' % i); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=.17); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); o = link(D.objects.new('Alarm%d' % i, me)); o.location = (TX+x, y, TZ+z); q = spot('Turn%d' % i, 9000, 76, (1., .045, .012), .15, .5); q.location = o.location; s.beacons.append((q, o, e.node, i))
        # --- water
        for m in list(D.materials):
            if not m.node_tree or m.name in ('smokeshadow', 'cloudshadow', 'pool') or m.name.startswith(('alarm', 'a_glow', 'a_screen', 'a_glass', 'b_pane', 'c_lampglass', 'a_lens')): continue
            soft = m.name.startswith(('leaf', 'grass', 'soil', 'cliff', 'boulder', 'b_canvas', 's_', 'b_bag', 'a_bag', 'a_net', 'a_rope', 'b_wood', 'a_wood', 'a_canvas')); soak(m, .42 if soft else .15, m.name in ('b_road', 'c_slab', 'c_floor'))
        near and pools(floor, near, out)
    KEYS = (0, 16.2, 18.5, 20.4, 21.5, 23.3, 24.3, 31.5, 33.4, 37.6, 39.8, 40.2, 41.3, 45.8, 46.9); WHO = ('clear', 'clear', 'mid', 'mid', 'under', 'under', 'mid', 'mid', 'under', 'under', 'open', 'open', 'over', 'over', 'clear')
    def at(s, m, eye=None):
        sc = s.sc; w = float(W(m)); sc['wet'] = float(ss(15.6, 17.8, m)); sc['rain'] = float(stormy.rain(m)) if m > 16 else 0.; sc['raint'] = w; blast = w-float(W(X.BLAST)); power = float(blast < .02); on = lambda t: power*(0. if m < t else 1. if m > t+.40 else (1., .15, .9, .0, .55, .2, 1., .7, .9, 1.)[int((m-t)*24) % 10])          # neon and hot lamps stutter before they burn; the blast puts out everything
        i = max(k for k, q in enumerate(s.KEYS) if q <= m); j = min(i+1, len(s.KEYS)-1); f = round(float(ss(s.KEYS[i], s.KEYS[j], m)), 2) if s.WHO[i] != s.WHO[j] else 0.; tear = round(float(ss(37.45, 40.3, m)), 2); fade = round(float(ss(15.5, 17.5, m)*ss(47., 46., m)), 2); key = (s.WHO[i], s.WHO[j], f)
        if s.mix != key:          # the sky changes only while the jets fly from one place to the next
            a = s.E[key[0]] if not f else s.E[key[0]]*(1-f)+s.E[key[1]]*f; im = D.images.new('storm', a.shape[1], a.shape[0], alpha=False, float_buffer=True); im.colorspace_settings.name = s.space; im.pixels.foreach_set(a.astype(np.float32).ravel()); im.update(); old = s.env.image; s.env.image = im; old.name.startswith('storm') and D.images.remove(old); s.mix = key
        if s.old.get('shade') != (tear, fade):
            T = 1-(1-(s.map[0]*(1-tear)+s.map[1]*tear))*fade; im = D.images.new('cloudshade', 1200, 1200, float_buffer=True, is_data=True); im.pixels.foreach_set(np.dstack([T, T, T, T*0+1]).astype(np.float32).ravel()); im.update(); old = s.im.image; s.im.image = im; old and D.images.remove(old); s.old['shade'] = (tear, fade)
        s.o.hide_render = fade <= 0
        i, f = stormy.flash(m)
        for o in s.flash: o.data.energy = 5.5*f*o.data['w']*(1. if m > 16 else 0.); o.hide_render = f < .01
        for o in s.flash if f > .01 else (): o.rotation_euler = (Vector(stormy.bolt_at(i))-Vector(eye if eye is not None else (TX, 0, TZ))).normalized().to_track_quat('Z', 'Y').to_euler()
        sc['lamps'] = on(21.6)
        for q, o, t in s.spots:
            v = on(t) if o is not None else float(m > t); q.data.energy = q['full']*v; q.hide_render = v <= 0
            if o is not None: o['lit'] = v
        for o, t in s.lit: o['lit'] = on(t) if not o.name.startswith(('Lorry', 'Gun', 'Jeep', 'Panzer', 'Reload')) else float(m > t)
        for q, o, e, i in s.beacons:
            a = 2*math.pi*(1.9*w+.31*i); v = power*float(m > 21.5+.05*i); q.hide_render = v <= 0; q.data.energy = q['full']*v; q.rotation_euler = Vector((math.cos(a), math.sin(a), -.16)).to_track_quat('-Z', 'Y').to_euler(); d = (Vector(eye)-o.location).normalized() if eye is not None else Vector((1, 0, 0)); e.inputs[1].default_value = v*(6+260*max(0., d.x*math.cos(a)+d.y*math.sin(a))**8); o.hide_render = i == 5 and blast > .02
        for o in [z for q, o, _ in s.spots for z in (q, o) if z is not None]+[o for o, _ in s.lit]: o.update_tag()
hash_ = lambda t: sum((k+1)*ord(c)*31 for k, c in enumerate(t))
