"""The strike mission in real quality: island, base, jets, weapons, and the light of the fire on everything.
python 6_code/scenes/isle.py <folder> <first> <last> [step] [w=1920 spp=32 sh=.36 fire=<folder of blaze.py sim hit>] [only=504-576 or only=504,540]   ->  i%04d.exr (colour, coverage, distance)
Pictures count from the start of the mission, 24 a second. first and last also decide what is built and where every bush stands, so for single pictures keep the ranges of 6_code/run/05_render_scenes.py and name them with only=. Sky, smoke and flames are put in by 6_code/post_production/isle_post.py."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, Turn; needs('blender')          # HERE: the project folder
import bpy, sys, os, math, time, random, numpy as np

from mathutils import Matrix, Vector
import mission as X, scene, base, blaze, yard, strike, film, wet, men, runs, stormy
from mission import ss, unit, W, TX, TZ
from materials import new
a = sys.argv[sys.argv.index('--')+1:]; opt = dict(q.split('=') for q in a if '=' in q); a = [q for q in a if '=' not in q]; OUT = os.path.abspath(a[0]); os.makedirs(OUT, exist_ok=True); O = lambda k, v: type(v)(opt.get(k, v)); PIC = range(*(int(q) for q in a[1:4])); BL = O('sh', .36)
sc = bpy.context.scene; rng = np.random.default_rng(3); T0 = time.time(); say = lambda *q: print('ISLE %.0fs' % (time.time()-T0), *q, flush=True); [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; link = lambda o: (sc.collection.objects.link(o), o)[1]; D = bpy.data
LO, HI = PIC[0]/24, PIC[-1]/24; seen = lambda a_, b_: LO < b_ and HI > a_          # which part of the mission is asked for: only what it shows is built
def mesh(name, V, F, mats=(), smooth=False):
    me = D.meshes.new(name); F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, F.shape[1], dtype=np.int32)); me.update(calc_edges=True); [me.materials.append(q) for q in mats]; smooth and me.shade_smooth(); return link(D.objects.new(name, me))
def grid(n, k): i = (np.arange(n-1)[:, None]*k+np.arange(k-1)).ravel(); return np.stack([i, i+k, i+k+1, i+1], 1)
def attr(o, name, v): q = o.data.attributes.new(name, 'FLOAT', 'POINT'); q.data.foreach_set('value', np.asarray(v, np.float32).ravel()); return o
def ramp(n, t, C):
    r = n('ShaderNodeValToRGB', t).node; e = r.color_ramp.elements
    while len(e) < len(C): e.new(.5)
    for q, (p, c) in zip(e, C): q.position, q.color = p, (*c, 1)
    return r.outputs[0]

# ------------------------------------------------------------------ stone, soil, leaves
def stone():
    """bent layers of sandstone: benches, ledges and cracks are real relief; what is finer than the mesh becomes shading"""
    m, n = new('cliff'); g = n('ShaderNodeNewGeometry').node.outputs; pos = g['Position']; q = n('ShaderNodeSeparateXYZ', pos).node.outputs; nz = n('ShaderNodeSeparateXYZ', g['Normal'], out=2); flat = n.ss(nz, .72, .93)
    h = n.add(q[2], n.add(n.f('MULTIPLY_ADD', n.noise(.0045, pos, 3., .5), 70., -35.), n.f('MULTIPLY_ADD', n.noise(.045, pos, 3., .55), 6., -3.))); at = lambda kz, kx, o: n('ShaderNodeCombineXYZ', n.mul(q[0], kx), n.mul(q[1], kx), n.f('MULTIPLY_ADD', h, kz, o))
    big, mid, fine, grit = n.ss(n.noise(1., at(.075, .0035, 3.), 2., .5), .43, .57), n.noise(1., at(.36, .010, 17.), 3., .62), n.noise(1., at(1.9, .05, 41.), 4., .66), n.noise(.19, pos, 9., .64)
    block = n('ShaderNodeTexVoronoi', at(.055, .115, 5.), Scale=1., feature='DISTANCE_TO_EDGE'); crack = n.ss(block, .055, .0); cell = n('ShaderNodeSeparateColor', n('ShaderNodeTexVoronoi', at(.055, .115, 5.), Scale=1., out=1)); wall = n.f('SUBTRACT', 1., flat)
    H = n.add(n.mul(wall, n.add(n.add(n.mul(big, 4.6), n.mul(n.ss(mid, .36, .62), 2.1)), n.add(n.mul(fine, .55), n.add(n.add(n.mul(cell, 1.5), n.mul(crack, -1.3)), n.f('MULTIPLY_ADD', grit, 2.6, -4.6))))), n.mul(flat, n.f('MULTIPLY_ADD', grit, .7, -.35))); d = n('ShaderNodeDisplacement', H, 0., 1.)
    c = ramp(n, n.noise(1., at(.135, .002, 9.), 4., .62), ((.28, (.17, .095, .062)), (.40, (.34, .205, .125)), (.47, (.225, .15, .11)), (.54, (.43, .315, .215)), (.61, (.30, .18, .115)), (.72, (.47, .385, .295)))); c = n.mix(n.mul(n.ss(cell, .2, .9), .22), c, (.16, .115, .09)); c = n.mix(n.mul(n.ss(fine, .60, .38), .5), c, n.mix(1., c, (.45, .42, .40), 'MULTIPLY'))
    run = n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], .33), n.mul(q[1], .33), n.mul(q[2], .016)), 5., .66); c = n.mix(n.mul(n.mul(n.ss(run, .50, .66), n.ss(nz, .62, .30)), .62), c, (.048, .038, .034)); c = n.mix(n.mul(crack, .75), c, (.050, .040, .034))
    c = n.mix(n.ss(nz, .52, .86, 0., .62), c, n.mix(grit, (.30, .215, .145), (.44, .345, .245))); grass = n.noise(.05, pos, 7., .62); c = n.mix(n.mul(n.ss(nz, .74, .93), n.ss(grass, .40, .56)), c, n.mix(n.noise(.9, pos, 4., .6), (.055, .066, .022), (.20, .175, .082)))
    im = D.images['runs']; t = n('ShaderNodeTexImage', n('ShaderNodeCombineXYZ', n.f('MULTIPLY_ADD', q[0], 1/im.size[0], -runs.X0/im.size[0]), n.f('MULTIPLY_ADD', q[1], 1/im.size[1], -runs.Y0/im.size[1]), 0.), image=im, extension='CLIP').node; road, track, bed = n.rgb(t.outputs[0]); rough_ = n.f('MULTIPLY_ADD', n.noise(.22, pos, 6., .66), 1.1, -.55); bed, road = n.ss(n.add(bed, rough_), .36, .60), n.ss(n.add(road, n.mul(rough_, .8)), .34, .64); c = n.mix(n.mul(bed, .92), c, n.mix(n.noise(.55, pos, 6., .7), (.235, .175, .120), (.47, .40, .30))); c = n.mix(n.mul(road, n.f('MULTIPLY_ADD', track, .38, .55)), c, n.mix(track, (.27, .20, .135), (.44, .36, .265)))
    flood = n.mul(n.ss(n.add(t.outputs[1], n.mul(rough_, .9)), .42, .56), n('ShaderNodeAttribute', attribute_type='VIEW_LAYER', attribute_name='wet', out=2)); c = n.mix(flood, c, (.105, .072, .045))          # after an hour of storm brown water runs in the river beds
    wet = n.ss(n.add(q[2], n.mul(grit, -5.)), 2.2, -.8); c = n.mix(wet, c, n.mix(1., c, (.30, .31, .30), 'MULTIPLY')); b = n.bsdf(Base_Color=c, Roughness=n.lerp(flood, n.lerp(wet, .90, .24), .06), Normal=n('ShaderNodeBump', n.lerp(flood, .6, .03), .12, Height=n.noise(3.2, pos, 6., .68))); n.end(b); o = next(z for z in n.t.nodes if z.type == 'OUTPUT_MATERIAL'); n.t.links.new(d, o.inputs['Displacement']); m.displacement_method = 'BOTH'; return m
def soil():
    """the ground of the base: beaten earth, gravel, stones, dry grass that is worn away where people walk and drive"""
    m, n = new('soil'); pos = n('ShaderNodeNewGeometry').node.outputs['Position']; bare = n('ShaderNodeAttribute', attribute_name='bare', out=2); big, mid, clod, fine = n.noise(.035, pos, 6., .62), n.noise(.32, pos, 6., .64), n.noise(1.7, pos, 6., .66), n.noise(14., pos, 5., .7)
    c = n.mix(n.ss(mid, .32, .68), (.225, .160, .100), (.375, .295, .205)); c = n.mix(n.ss(big, .42, .62, 0., .6), c, (.30, .275, .235)); c = n.mix(n.ss(clod, .58, .36, 0., .6), c, (.120, .088, .058)); c = n.mix(n.ss(fine, .60, .74, 0., .5), c, (.47, .42, .35))
    v = n('ShaderNodeTexVoronoi', pos, Scale=7.).node; v2 = n('ShaderNodeTexVoronoi', pos, Scale=23.).node; peb = lambda q, k: n.mul(n.ss(q.outputs[0], .42, .12), n.f('GREATER_THAN', n('ShaderNodeSeparateColor', q.outputs[1]), k)); p1, p2 = peb(v, .72), peb(v2, .55); c = n.mix(n.mul(p1, .8), c, n.mix(n('ShaderNodeSeparateColor', v.outputs[1], out=1), (.23, .20, .17), (.46, .42, .37))); c = n.mix(n.mul(p2, .55), c, n.mix(n('ShaderNodeSeparateColor', v2.outputs[1], out=1), (.17, .145, .12), (.44, .40, .35)))
    g = n.mul(n.ss(n.add(n.noise(.11, pos, 8., .66), n.mul(bare, -.34)), .43, .56), n.lerp(clod, .55, 1.1)); c = n.mix(n.mul(g, .85), c, n.mix(n.noise(2.6, pos, 5., .7), (.105, .100, .038), (.265, .225, .105))); track = n.ss(bare, .55, .95); c = n.mix(n.mul(track, .35), c, (.40, .33, .245))
    H = n.add(n.add(n.f('MULTIPLY_ADD', clod, .10, -.05), n.f('MULTIPLY_ADD', mid, .16, -.08)), n.add(n.mul(p1, .045), n.add(n.mul(p2, .014), n.mul(fine, .016)))); H = n.mul(H, n.lerp(track, 1., .45)); b = n.bsdf(Base_Color=c, Roughness=.95, Specular_IOR_Level=.25); n.end(b); o = next(z for z in n.t.nodes if z.type == 'OUTPUT_MATERIAL'); n.t.links.new(n('ShaderNodeDisplacement', H, 0., 1.), o.inputs['Displacement']); m.displacement_method = 'BOTH'; return m
def leafy(name, c, k=.38):
    m, n = new(name); r = n('ShaderNodeObjectInfo').node.outputs[5]; c = n.mix(r, c, tuple(q*k_ for q, k_ in zip(c, (2.0, 1.55, 1.3)))); return n.end(n('ShaderNodeMixShader', k, n.bsdf(Base_Color=c, Roughness=.62), n('ShaderNodeBsdfTranslucent', c)))
def bush(name, r, h, k, leaf, mat, trunk=0.):
    """leaves on a handful of lobes, a few sticks under them"""
    L = 8; C = np.c_[rng.normal(0, .40, (L, 2))*r, trunk+h*(.30+.5*rng.random(L))]; R = r*(.40+.28*rng.random(L)); j = rng.integers(0, L, k); d = unit(rng.normal(size=(k, 3))); p = C[j]+d*np.array([1, 1, .72])*R[j, None]*(rng.random(k)[:, None]**.30); p[:, 2] = np.abs(p[:, 2]); f = unit(d+rng.normal(0, .75, (k, 3))); u = unit(np.cross(f, rng.normal(size=(k, 3)))); v = np.cross(f, u); s = leaf*(.6+.8*rng.random(k))[:, None]
    V = np.stack([p-u*s, p-v*s*.55, p+u*s, p+v*s*.55], 1).reshape(-1, 3); F = np.arange(4*k).reshape(-1, 4); t = np.arange(6)*math.pi/3
    for c_ in C: b = np.array([0, 0, 0.]); w = .035*r*np.stack([np.cos(t), np.sin(t), 0*t], 1); i = len(V); V = np.r_[V, b+w*1.6, c_+w*.5]; F = np.r_[F, np.stack([i+np.arange(6), i+(np.arange(6)+1) % 6, i+6+(np.arange(6)+1) % 6, i+6+np.arange(6)], 1)]
    return mesh(name, V, F, [mat])
def tuft(name, mat, k=80, h=(.10, .34), w=.006, spread=.16):
    t = rng.uniform(0, 6.283, k); b = rng.normal(0, spread, (k, 2)); hg = rng.uniform(*h, k); lean = rng.normal(0, .13, (k, 2)); sd = np.stack([np.cos(t), np.sin(t), 0*t], 1)*w; b0 = np.c_[b, 0*t-.03]; b1 = np.c_[b+lean*.35, hg*.6]; b2 = np.c_[b+lean, hg]; return mesh(name, np.stack([b0-sd, b0+sd, b1+sd*.8, b1-sd*.8, b1-sd*.8, b1+sd*.8, b2+sd*.1, b2-sd*.1], 1).reshape(-1, 3), np.arange(8*k).reshape(-1, 4), [mat])
def rock(name, mat, sub=3):
    """a stone: a ball beaten flat on many sides"""
    import bmesh; from mathutils import noise as mn
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=.5); v = np.array([q.co[:] for q in b.verts]); d = unit(v)
    for _ in range(16): n_ = unit(rng.normal(size=3)*[1, 1, .8]); c = rng.uniform(.26, .42); k = (v@n_-c).clip(0); v -= k[:, None]*n_
    if sub > 3: o_ = rng.uniform(-50, 50, 3); q = np.array([mn.fractal(Vector(p*3.1+o_), .9, 2.1, 6)*.050+abs(mn.noise(Vector(p*[2., 2., 7.]+o_)))*.055 for p in v]); v += d*q[:, None]
    v *= [1, rng.uniform(.6, .9), rng.uniform(.45, .7)]
    for q, p in zip(b.verts, v): q.co = p
    me = D.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(mat); return link(D.objects.new(name, me))
def scatter(name, P, size, thing, lift=0.):
    """thing stands at every place of P, turned at random"""
    if not len(P): D.objects.remove(thing); return
    t = rng.uniform(0, 6.283, len(P)); e = np.stack([np.cos(t), np.sin(t), 0*t], 1)*np.asarray(size)[:, None]/2; g = np.stack([-e[:, 1], e[:, 0], 0*t], 1); P = P+[0, 0, lift]; o = mesh(name, np.stack([P-e-g, P+e-g, P+e+g, P-e+g], 1).reshape(-1, 3), np.arange(4*len(P)).reshape(-1, 4)); thing.parent = o; o.instance_type = 'FACES'; o.use_instance_faces_scale = True; o.show_instancer_for_render = False; return o

# ------------------------------------------------------------------ the island
G = X.ground(); H_ = G[2]
for _ in range(2): q = np.pad(H_, 1, mode='edge'); H_ = (q[1:-1, 1:-1]*2+q[:-2, 1:-1]+q[2:, 1:-1]+q[1:-1, :-2]+q[1:-1, 2:])/6          # a point every 10 m: no kinks between them
G = (G[0], G[1], H_, *G[3:]); land = lambda x, y: X.height(G, x, y)
RUN, FREE = runs.draw(land); FREE = np.pad(FREE, 1, constant_values=99.); at_ = lambda A, x, y: A[(np.asarray(y)-runs.Y0).clip(-1, A.shape[0]-2).astype(int)+1, (np.asarray(x)-runs.X0).clip(-1, A.shape[1]-2).astype(int)+1]          # metres to the nearest river bed
U_, V_ = np.meshgrid(G[0], G[1], indexing='ij'); H_ = -9+(H_-1.8*ss(5., -5., at_(FREE, U_, V_))+9)*ss(0, 170, np.minimum.reduce([U_-G[0][0], G[0][-1]-U_, V_-G[1][0], G[1][-1]-V_]));          # land that touched the edge of the map went on for ever as a line of foam
G = (G[0], G[1], H_, *G[3:]); MAP = D.images.new('runs', RUN.shape[1], RUN.shape[0], alpha=True, float_buffer=True, is_data=True); MAP.alpha_mode = 'CHANNEL_PACKED'; MAP.pixels.foreach_set(RUN.ravel()); MAP.update()
PAVED = yard.PAVED
def out(x, y, r=PAVED):
    """metres to the nearest road, yard or house (negative on it)"""
    o = np.full(np.shape(x), 1e9)
    for cx, cy, l, w, a_ in r: c, s = math.cos(math.radians(a_)), math.sin(math.radians(a_)); u, v = np.abs((x-cx)*c+(y-cy)*s)-l/2, np.abs(-(x-cx)*s+(y-cy)*c)-w/2; o = np.minimum(o, np.where((u > 0) & (v > 0), np.hypot(u.clip(0), v.clip(0)), np.maximum(u, v)))
    return o
def lumps(x, y):
    """the ground of the base is not a table: soft humps away from roads and houses"""
    q = .16*np.sin(x*.11+1.3*np.sin(y*.07))*np.sin(y*.13+1.1*np.sin(x*.05))+.09*np.sin(x*.31+y*.17)*np.sin(y*.29-x*.12)+.05*np.sin(x*.83-y*.4)*np.sin(y*.71+x*.33); o = out(x, y); return q*ss(1.5, 14, o)-.02+yard.rise(x, y)+.085*ss(-.5, .15, o)*ss(2.2, .5, o)*(.75+.35*np.sin(x*1.9+np.sin(y*2.3))*np.sin(y*1.7))          # gravel lies heaped against the edges of the concrete
floor = lambda x, y: land(x, y)+lumps(x-TX, y)                             # where things stand
def fine(o, edge): m = o.modifiers.new('fine', 'SUBSURF'); m.subdivision_type = 'CATMULL_CLARK'; m.use_adaptive_subdivision = True; m.adaptive_space = 'OBJECT'; m.adaptive_object_edge_length = edge; return o
def sheet(name, x, y, z, mat, edge, hole=(), extra=None):
    """piece of ground on its own grid; holes: boxes (x0 x1 y0 y1) where a finer piece lies"""
    U, V = np.meshgrid(x, y, indexing='ij'); F = grid(len(x), len(y)); cx, cy = (q.ravel()[F].mean(1) for q in (U, V)); k = np.ones(len(F), bool)
    for x0, x1, y0, y1 in hole: k &= ~((cx > x0) & (cx < x1) & (cy > y0) & (cy < y1))
    o = mesh(name, np.stack([U, V, z(U, V)], -1).reshape(-1, 3), F[k], [mat], True); extra and [attr(o, n_, f(U, V)) for n_, f in extra.items()]; return fine(o, edge)
CLIFF, SOIL = stone(), soil(); BASE = (TX-410, TX+290, -250, 240); NEAR = [q for q, a_, b_ in (((TX-204, TX-96, -142, -34), 34.5, 41.5), ((TX-374, TX-286, -156, -84), 20.4, 24.2)) if seen(a_, b_)]; clear = lambda x, y: np.min([np.hypot(x-px, y-py)-r_ for px, py, r_ in [(*q, 7.) for q in yard.FLAK]+[(*yard.NEST, 5.)]], 0)
bare = dict(bare=lambda x, y: np.maximum(np.maximum(ss(7., .5, out(x-TX, y)), .75*ss(5, 1.5, np.abs(out(x-TX, y)-9))), np.maximum(ss(4., -1., clear(x-TX, y)), .55*ss(.2, 1.2, yard.rise(x-TX, y)))))
GORGE = (-140, 1800, -190, 190)
def arch():
    """the natural bridge the jets fly under: one bent, swelling body of rock"""
    k = int(W(14.02)*X.HZ); p, v = X.AXIS[k], unit((X.AXIS[k+4]-X.AXIS[k])*[1, 1, 0]); r = np.array([-v[1], v[0], 0]); n, q = 150, 56; t = np.linspace(-.12, math.pi+.12, n); a_ = np.arange(q)*2*math.pi/q; c = np.stack([28.5*np.cos(t)*(1+.10*np.sin(t*3+.6)), 0*t+2.5*np.sin(t*2.3), -12+71*np.abs(np.sin(t))**.72], 1); c[np.sin(t) < 0, 2] = -12+90*np.sin(t[np.sin(t) < 0]); d = unit(np.gradient(c, axis=0)); m_ = unit(np.cross(d, [0, 1., 0])); R_ = 8.6+3.4*np.abs(np.cos(t))**2.2+.9*np.sin(t*5.2+1)+.6*np.sin(t*9.1); B_ = 10.5+4.5*np.abs(np.cos(t))**2+1.2*np.sin(t*4.1+2)
    w_ = 1+.10*np.sin(3*a_[None]+2.2*np.sin(t*4)[:, None])+.06*np.sin(5*a_[None]-t[:, None]*7); V = c[:, None]+(m_[:, None]*(np.cos(a_)[None, :, None]*R_[:, None, None])+np.array([0, 1., 0])*(np.sin(a_)[None, :, None]*B_[:, None, None]))*w_[..., None]; V = np.array([p[0], p[1], 0])+V[..., :1]*r+V[..., 1:2]*v+V[..., 2:]*np.array([0, 0, 1.]); i = np.arange((n-1)*q).reshape(n-1, q); F = np.stack([i, np.roll(i, -1, 1), np.roll(i, -1, 1)+q, i+q], -1).reshape(-1, 4); fine(mesh('Arch', V.reshape(-1, 3), F, [CLIFF], True), O('gorge', .55))
def boulders():
    m = CLIFF.copy(); m.name = 'boulder'; m.displacement_method = 'BUMP'          # real relief would grow with the size of the stone
    near_ = np.argwhere((G[3] > 21) & (G[3] < 120) & (H_ > 1) & (G[4] < 20)); r_ = np.random.default_rng(2); near_ = near_[r_.choice(len(near_), 2600)]; x, y = G[0][near_[:, 0]]+r_.uniform(-5, 5, 2600), G[1][near_[:, 1]]+r_.uniform(-5, 5, 2600); s = r_.lognormal(1.1, .62, 2600).clip(.8, 13); P = np.stack([x, y, land(x, y)-s*.12], 1); kind = r_.integers(0, 4, 2600); [scatter('Boulders%d' % j, P[kind == j], s[kind == j]*1.5, rock('Boulder%d' % j, m, 6)) for j in range(4)]
def terrain():
    far = ([BASE] if seen(4.6, 6.2) or seen(16, 48) else [])+([GORGE] if seen(8., 21.) else []); sheet('Far', G[0], G[1], lambda u, v: H_, CLIFF, O('far', 6.), far)
    if seen(8., 21.): sheet('Gorge', np.arange(GORGE[0]-5, GORGE[1]+5.1, 5.), np.arange(GORGE[2]-5, GORGE[3]+5.1, 5.), land, CLIFF, O('gorge', .55), [(BASE[0], BASE[1], BASE[2], BASE[3])]); arch(); boulders()
    near = NEAR; r = np.arange; e = O('mesh', 1.25)
    if seen(4.6, 6.2) or seen(16, 48): sheet('Base', r(BASE[0]-5, BASE[1]+5.1, e), r(BASE[2]-5, BASE[3]+5.1, e), floor, SOIL, O('yard', .35), near, bare)
    for i, q in enumerate(near): sheet('Near%d' % i, r(q[0]-1, q[1]+1.1, .5), r(q[2]-1, q[3]+1.1, .5), floor, SOIL, O('near', .06), (), bare)
    say('ground')
def road_(x, y): q = np.pad(RUN[..., 0], 1); i = np.stack([at_(q, x+u, y+v) for u in (-5, 0, 5) for v in (-5, 0, 5)]).max(0); return np.where(i > .05, 0., 99.)          # no bush on the road
def cover():
    """grass, weeds, stones, bushes and small trees"""
    global rng
    E = X.camera(np.linspace(20.5, 46., 240))[0]; low = E[(E[:, 2] < TZ+30) & (np.hypot(E[:, 0]-TX, E[:, 1]) < 700)]          # always the whole path, or every part of the film would have its plants in other places
    if seen(16, 48):
        lo, hi = low[:, :2].min(0)-170, low[:, :2].max(0)+170; n = int(min(3.4e6, np.prod(hi-lo)*14)); p = lo+rng.random((n, 2))*(hi-lo); d = np.full(n, 1e9)
        for e in low[::3]: d = np.minimum(d, np.hypot(p[:, 0]-e[0], p[:, 1]-e[1]))
        full = n/np.prod(hi-lo); want = np.interp(d, (0, 10, 28, 80, 165), (12, 11, 4., .8, .12)); o_ = out(p[:, 0]-TX, p[:, 1]); clump = np.sin(p[:, 0]*.31+2*np.sin(p[:, 1]*.17))*np.sin(p[:, 1]*.27+2*np.sin(p[:, 0]*.21))+.5*np.sin(p[:, 0]*1.1+p[:, 1]*.7)*np.sin(p[:, 1]*.9-p[:, 0]*.4); k = (rng.random(n) < want/full*np.clip(.55+.75*clump, .02, 1.3)*ss(.4, 6., o_)*ss(-1.5, 2., clear(p[:, 0]-TX, p[:, 1]))) & (o_ > .4); p = p[k]; P = np.c_[p, floor(p[:, 0], p[:, 1])]; kind = rng.integers(0, 4, len(P)); C = ((.165, .140, .074), (.120, .112, .052), (.215, .180, .104), (.070, .084, .034))
        for j in range(4): q = kind == j; scatter('Grass%d' % j, P[q], rng.uniform(.6, 1.5, q.sum())*(1.25 if j == 2 else 1), tuft('Tuft%d' % j, leafy('grass%d' % j, C[j]), 90, (.10, .34) if j != 2 else (.2, .48)))
        n2 = 16000; p = lo+rng.random((n2*6, 2))*(hi-lo); d = np.min([np.hypot(p[:, 0]-e[0], p[:, 1]-e[1]) for e in low[::6]], 0); p = p[(rng.random(len(p)) < np.interp(d, (0, 30, 165), (.6, .3, .06))) & (out(p[:, 0]-TX, p[:, 1]) > -.3)]; P = np.c_[p, floor(p[:, 0], p[:, 1])]; s = .05+.30*rng.random(len(P))**5; m_, n_ = new('pebble'); r_ = n_('ShaderNodeObjectInfo').node.outputs[5]; n_.end(n_.bsdf(Base_Color=n_.mix(r_, (.20, .165, .13), (.42, .37, .31)), Roughness=.9, Normal=n_('ShaderNodeBump', .5, .02, Height=n_.noise(9., None, 5., .7)))); kind = rng.integers(0, 3, len(P)); [scatter('Stones%d' % j, P[kind == j], s[kind == j], rock('Stone%d' % j, m_)) for j in range(3)]; say('grass and stones', k.sum(), len(P))
    rng = np.random.default_rng(31)          # bushes and little trees on slopes and plains, thin where the rock is steep
    x, y = np.meshgrid(G[0][:-1]+5, G[1][:-1]+5, indexing='ij'); z = land(x, y); gx, gy = np.gradient(H_, 10.); sl = np.hypot(gx, gy)[:-1, :-1]; patch = X.field(x.shape, 2.2, 7, .02); dens = 100*(z > 4)*np.where(sl < .85, .010*(.06+1.5*ss(-.15, 1.2, patch)**1.7+2.2*np.exp(-((at_(FREE, x, y)-6)/9.)**2)), .0022*(sl < 4)); dens = dens*np.where(np.hypot((x-4340)/430, y/330) < .84, .22, 1.); k = rng.poisson(np.clip(dens*O('green', 1.), 0, 9)); i = np.repeat(np.arange(k.size), k.ravel()); px, py = (q.ravel()[i]+rng.uniform(-5, 5, len(i)) for q in (x, y)); ok = (at_(FREE, px, py) > 1.5) & (road_(px, py) > 6) & (out(px-TX, py) > 5) & (yard.rise(px-TX, py) < .1) & (clear(px-TX, py) > 6) & (np.min([np.hypot(px-e[0], py-e[1]) for e in low[::4]], 0) > 62 if len(low) else True); px, py = px[ok], py[ok]; pz = floor(px, py)-.35; i = i[ok]; steep = sl.ravel()[i] > .85; s = np.where(steep, rng.uniform(.7, 1.7, len(i)), rng.uniform(.9, 2.6, len(i))+2.6*(rng.random(len(i)) < .22)); kind = rng.integers(0, 4, len(i))
    for j, (r, h, l, lf, c, tr) in enumerate(((1., 1.2, 1500, .11, (.088, .108, .034), 0.), (.85, 1., 1100, .10, (.140, .138, .064), 0.), (1.15, 2.1, 2200, .11, (.062, .088, .031), .55), (1.3, 1.7, 2000, .12, (.075, .102, .036), .8))): q = kind == j; scatter('Where%d' % j, np.stack([px, py, pz], 1)[q], s[q], bush('Bush%d' % j, r, h, l, lf, leafy('leaf%d' % j, c), tr))
    say('bushes', len(i))

# ------------------------------------------------------------------ light: sun, sky, fire and the shadow of its smoke
def light():
    s = scene.sky(); el, az = math.radians(14.5), math.radians(21.8); s.rotation_euler = Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el))).to_track_quat('Z', 'Y').to_euler(); nt = sc.world.node_tree; e = next(q for q in nt.nodes if q.type == 'TEX_ENVIRONMENT'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(120.)-az); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
    l = D.lights.new('Bounce', 'SUN'); l.energy = O('fill', .75); l.color = (1., .93, .84); l.angle = 1.3; o = link(D.objects.new('Bounce', l)); o.rotation_euler = Vector((-.8, -.55, .45)).to_track_quat('Z', 'Y').to_euler(); o.visible_glossy = False          # what a big white sheet beside the camera would throw back: the sides turned to us are not black
    l = D.lights.new('Gorge', 'SUN'); l.color = (1., .87, .70); l.angle = .0093; o = link(D.objects.new('Gorge', l)); q, z = math.radians(58.), math.radians(38.); o.rotation_euler = Vector((math.cos(z)*math.cos(q), math.sin(z)*math.cos(q), math.sin(q))).to_track_quat('Z', 'Y').to_euler()          # the gorge lies in the shadow of the mountain: for this part the sun stands higher, so that the jets fly through light and shadow
SUN_ = tuple(math.cos(math.radians(14.5))*q for q in (math.cos(math.radians(21.8)), math.sin(math.radians(21.8))))+(math.sin(math.radians(14.5)),)          # where the true sun stands over the island
class Fire:
    """lamps where the gas glows, and the shadow that the smoke throws: a sheet over the ground that only the sun's rays notice, as clear as the smoke is thin on the way to the sun"""
    N, HIGH = 26, 16.
    def __init__(s):
        s.K = {}; s.lamps = []; rd = lambda p: np.loadtxt(p, ndmin=2) if os.path.exists(p) else np.zeros((0, 5))
        for k, (n0, n1) in blaze.NAMES.items():
            f = '%s/8_work/simulations/fire/%s' % (HERE, k)
            if os.path.exists(f+'/grid.txt') and n0 <= PIC[-1]+(k == 'burst1')*120 and n1+(k == 'burst1')*120 > PIC[0]: s.K[k] = dict(dir=f, n=(n0, n1), L=rd(f+'/lights.txt'), g=[float(q) for q in open(f+'/grid.txt').read().split()], at=np.loadtxt(f+'/at.txt'))
        for j in range(s.N): l = D.lights.new('Fire%02d' % j, 'POINT'); o = link(D.objects.new('Fire%02d' % j, l)); o.visible_camera = o.visible_glossy = False; s.lamps.append(o)
        s.o = mesh('Shade', [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2, 3)]); s.o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); s.o.visible_camera = s.o.visible_diffuse = s.o.visible_glossy = s.o.visible_transmission = s.o.visible_volume_scatter = False; s.o.hide_render = True
        m, n = new('smokeshadow'); s.im = n('ShaderNodeTexImage', n('ShaderNodeUVMap')).node; s.im.extension = 'EXTEND'; ray = n('ShaderNodeVectorMath', n('ShaderNodeNewGeometry').node.outputs['Incoming'], tuple(-q for q in SUN_), operation='DOT_PRODUCT', out=1); to_sun = n.f('GREATER_THAN', ray, .9975); n.end(n('ShaderNodeBsdfTransparent', n.mix(to_sun, (1, 1, 1), s.im.outputs[0]))); s.o.data.materials.append(m)          # every other light passes freely
    def shade(s, k, f):
        """optical depth of the smoke for every place on the ground: all layers pushed down along the sun's rays"""
        nx, ny, nz, h, *lo = k['g']; c = tuple(int(q/4) for q in (nx, ny, nz)); d = 4*h; q = np.fromfile(f, np.float32).reshape(c); S = np.array(SUN_); sx, sy = S[0]/S[2], S[1]/S[2]; mx, my = int(sx*c[2])+2, int(sy*c[2])+2; A = np.zeros((c[0]+mx, c[1]+my), np.float32); q = 7*np.minimum(q, 1.2)**2*d/S[2]*.55
        for j in range(c[2]):
            if q[:, :, j].max() < .01: continue
            u, v = mx-1-sx*(j+.5), my-1-sy*(j+.5); a, b = int(u), int(v); u, v = u-a, v-b
            for i, t in ((0, 1-u), (1, u)):
                for l, r in ((0, 1-v), (1, v)): A[a+i:a+i+c[0], b+l:b+l+c[1]] += t*r*q[:, :, j]
        o = k['at'][:2]+lo[:2]-np.array([mx-1, my-1])*d; e = o+np.array(A.shape)*d; push = S[:2]/S[2]*s.HIGH; z = k['at'][2]+s.HIGH; V = np.array([(o[0], o[1], z), (e[0], o[1], z), (e[0], e[1], z), (o[0], e[1], z)])+[push[0], push[1], 0]; s.o.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); s.o.data.update()
        old, im = s.im.image, D.images.new('shade', *A.shape, float_buffer=True, is_data=True); T = np.exp(-A).T; im.pixels.foreach_set(np.dstack([T, T, T, np.ones_like(T)]).astype(np.float32).ravel()); im.update(); s.im.image = im; old and D.images.remove(old); return T
    def at(s, n):
        [setattr(o, 'hide_render', True) for o in s.lamps]; s.o.hide_render = True; P_, E_ = np.zeros((0, 3)), np.zeros(0)
        for name, k in s.K.items():
            if not k['n'][0] <= n < k['n'][1]: continue
            L = k['L'][k['L'][:, 0] == n]; P_ = np.concatenate([P_, L[:, 1:4]+k['at']+[0, 0, 1.5*(name in ('hit', 'pillar'))]]); E_ = np.concatenate([E_, L[:, 4]]); f = '%s/x%04d.f32' % (k['dir'], n)
            if name != 'burst1' and os.path.exists(f): s.o.hide_render = False; s.shade(k, f)
        o, q = blaze.close(n/24); L = s.K['burst1']['L'] if 'burst1' in s.K else np.zeros((0, 5)); L = L[L[:, 0] == int(q)] if q >= 611 else L[:0]; P_ = np.concatenate([P_, L[:, 1:4]+o]); E_ = np.concatenate([E_, L[:, 4]*430.])          # it bursts behind the camera, 60 m from the jet: all we see of it is its light on the belly
        p, e = P_, E_
        while len(e) > s.N: i = e.argmin(); d = np.linalg.norm(p-p[i], axis=1); d[i] = 1e9; j = d.argmin(); p[j] = (p[j]*e[j]+p[i]*e[i])/(e[j]+e[i]); e[j] += e[i]; p, e = np.delete(p, i, 0), np.delete(e, i)          # the weakest joins its neighbour
        t = blaze.T(n); hot = float(np.exp(-max(t, 0)/.10)) if n >= 864 else .8; big = n >= 864; c = np.array([1., .34+.20*hot, .07+.10*hot]) if big else np.array([1., .20+.24*hot, .012+.07*hot]); k = O('glow', 3.2)*.66*(3.5 if big else 1)          # measured on the drawn fire: this is the light it throws
        for o, q, w in zip(s.lamps, p, e): o.hide_render = False; o.location = q; o.data.energy = float(k*w); o.data.color = tuple(c); o.data.shadow_soft_size = float(np.clip(.32*w**(1/3), .3, 9.)); o.visible_glossy = big

# ------------------------------------------------------------------ everything that moves
def pose(o, p, f, u): f, u = Vector(f).normalized(), Vector(u).normalized(); l = u.cross(f).normalized(); u = f.cross(l); M = Matrix((f, l, u)).transposed().to_4x4(); M.translation = Vector(p)-u*X.CG; o.location, o.rotation_quaternion = M.translation, M.to_quaternion()
def two(o, f, set_):
    """key for shutter opens (0) and shutter closes (2)"""
    old = o.rotation_quaternion.copy(); set_(); f and o.rotation_quaternion.dot(old) < 0 and o.rotation_quaternion.negate(); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
def eye(c, m): e, a_, b_, z_ = (q[0] for q in X.camera(m)); a_, b_ = Vector(a_), Vector(b_); c.location = e; c.rotation_quaternion = Matrix((a_.cross(b_), b_, -a_)).transposed().to_quaternion(); c.data.lens = float(z_); c.data.keyframe_insert('lens', frame=0) if False else None
terrain(); cover(); light()
def spare(mod, *names):
    try: q = __import__(mod); return [getattr(q, k) for k in names]
    except ImportError as err: say('without', mod, err); return [None]*len(names)
TK, FK, JP = spare('army_tank', 'tank', 'flak', 'jeep'); B = yard.build(TK, FK, JP) if seen(4.6, 6.2) or seen(16, 48) else None; MV = yard.moving(B) if B else []; MEN = men.Men(floor, LO, HI, B['flak']) if B and 'nomen' not in opt else None; say('soldiers'); ST = (wet.Storm(floor, NEAR, out) if B else wet.Storm()) if HI > 15.4 and 'nostorm' not in opt else None; JET, ARM, SEA = strike.Jets(), strike.Arms(LO, HI), strike.Water(land); say('base', sum(len(o.data.polygons) for o in D.objects if o.type == 'MESH'), 'faces'); FL = Fire(); cam = scene.camera(); cam.rotation_mode = 'QUATERNION'
sc['ir'] = 0.
if B and seen(4.6, 6.2):          # what is warm glows for the infrared eye: people, a little the rooms behind the windows
    for k, e in [(q, 1.15) for q in D.materials if q.name.startswith('s_')]+([(D.materials['b_pane'], .11)] if ST is None and 'b_pane' in D.materials else []):
        b = next((q for q in k.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'), None)
        if b and not b.inputs['Emission Strength'].is_linked: b.inputs['Emission Color'].default_value = (1, 1, 1, 1); q = wet.more(k); k.node_tree.links.new(q.mul(wet.share(q, 'ir'), e), b.inputs['Emission Strength'])
def picture(n):
    m = n/24; sc['ir'] = float(stormy.IR[0] < m < stormy.IR[1]); q = float(ss(8.2, 10., m)*ss(17.6, 16.2, m)); D.lights['Gorge'].energy = O('gsun', 8.)*q; sc.world.light_settings.ao_factor = .035+O('gao', .22)*q; sc.frame_set(1); cam.animation_data_clear(); [two(cam, f, lambda: eye(cam, m+d*BL/2/24)) for f, d in ((0, -1), (2, 1))]; cam.data.lens = float(X.camera(m)[3][0]); dw = float(W(m+BL/2/24)-W(m-BL/2/24)); t = blaze.T(n)
    if B: B['wreck'].at(t, dt=1/960, k=dw/2*24); yard.keys(B, MV, m, BL/2/24)          # speeds are given for one picture; the shutter is two long
    FL.at(n); ST and ST.at(m, X.camera(m)[0][0]); MEN and MEN.at(m, dw/2*24)
    JET.at(m, BL/2/24); ARM.at(m, BL/2/24, lambda q: strike.jet_at(0, q)); 'dry' in opt or SEA.at(m, O('w', 1920))
    sc.frame_set(1)

# ------------------------------------------------------------------ draw
scene.settings(O('w', 1920), int(O('w', 1920)*804/1920)//2*2, O('spp', 32)); cy = sc.cycles; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 2.; cy.max_subdivisions = 12; cy.offscreen_dicing_scale = 1.; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.max_bounces = 7; cy.transparent_max_bounces = 16; cy.sample_clamp_indirect = 12.; cy.adaptive_threshold = .03; cy.use_adaptive_sampling = not O('noad', 0); cy.use_light_tree = True; sc.render.film_transparent = True
def passes():
    """besides the colour: share of flying pieces in every pixel, their distance, distance of all that stands (averaged like the colour)"""
    vl = bpy.context.view_layer
    for k in ('fly', 'near', 'far'): q = vl.aovs.add(); q.name = k; q.type = 'VALUE'
    for m in D.materials:
        if not m.node_tree or m.name in ('smokeshadow', 'cloudshadow'): continue
        N, K = m.node_tree.nodes, m.node_tree.links.new; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'fly'; cd = N.new('ShaderNodeCameraData'); mu = lambda a_, b_, op='MULTIPLY': (lambda q: (setattr(q, 'operation', op), [K(v, q.inputs[i]) if not isinstance(v, float) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a_, b_))], q.outputs[0])[-1])(N.new('ShaderNodeMath')); f, z = at.outputs['Fac'], cd.outputs['View Z Depth']
        for k, v in (('fly', f), ('near', mu(f, z)), ('far', mu(mu(1., f, 'SUBTRACT'), z))): o = N.new('ShaderNodeOutputAOV'); o.aov_name = k; K(v, o.inputs['Value'])
gpu = Turn('gpu')
def turn(s, *_):          # ship scenes and island take turns on the graphics chip
    if 'Sample' in s: gpu.take()
    elif 'Finished' in s: gpu.give()
'free' in opt or bpy.app.handlers.render_stats.append(turn)
cy.use_fast_gi = True; cy.fast_gi_method = 'ADD'; sc.world.light_settings.distance = 45.          # light that many walls throw at each other; dies out in corners
ONLY = PIC if 'only' not in opt else range(*map(int, opt['only'].split('-'))) if '-' in opt['only'] else [int(q) for q in opt['only'].split(',')]
passes(); im = sc.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; bpy.context.view_layer.use_pass_z = True; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
for n in sorted(PIC, key=lambda n: (n % 24 > 0, n)):          # one picture of every second first, so flaws show early; no picture depends on the one before
    p = '%s/i%04d.exr' % (OUT, n)
    if os.path.exists(p) and 'again' not in opt or n not in ONLY: continue
    t1 = time.time(); picture(n); t2 = time.time(); sc.render.filepath = p[:-4]+'.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p[:-4]+'.part.exr', p); print('picture %d  scene %.1fs  render %.1fs' % (n, t2-t1, time.time()-t2), flush=True)
say('done')
