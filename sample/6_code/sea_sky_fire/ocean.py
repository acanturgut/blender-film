"""Puts the sea.py surface into Blender: camera-fitted sea, fine bow-wave meshes, spray drops and mist rebuilt for every frame, plus the water and foam material."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, os
import numpy as np
from mathutils import Vector
import sea, materials
from materials import N, new
K = .034                                                    # same light scale as scene.py
UP = tuple(K*x for x in (.030, .170, .245))                 # light coming back up out of deep, clear water
ATTR = ('alpha', 'foam', 'aer', 'cap', 'lace', 'crest', 'near', 'rip0', 'rip1')

def pixels(name, a):
    h, w = a.shape[:2]; im = bpy.data.images.get(name)
    if im and tuple(im.size) != (w, h): bpy.data.images.remove(im); im = None
    im = im or bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True); q = np.ones((h, w, 4), np.float32); q[..., :3] = a; im.pixels.foreach_set(q.ravel()); im.update(); im.pack(); return im

def material():
    m, n = new('sea'); at = lambda k, o=2: n('ShaderNodeAttribute', attribute_name=k, out=o); w = at('wuv', 1); wind = n('ShaderNodeMapping', w, None, (0, 0, -sea.WIND))          # x runs downwind
    def tex(name, size, rot=0., sx=1., src=None): return n.rgb(n.img(name, n('ShaderNodeMapping', n('ShaderNodeMapping', src or w, None, (0, 0, rot)), None, None, (1/(size*sx), 1/size, 1/size))))[0]
    cut = lambda t, k, a, b: n.ss(t, n.f('SUBTRACT', a, k), n.f('SUBTRACT', b, k)); d, cap, old, aer, al, near, crest, r0, r1 = (at(k) for k in ('foam', 'cap', 'lace', 'aer', 'alpha', 'near', 'crest', 'rip0', 'rip1'))
    heavy = n.add(n.mul(tex('wake_foam', 17., 0.), .36), n.add(n.mul(tex('wake_foam', 5.3, .7), .34), n.mul(tex('wake_foam', 1.45, 1.9), .30))); web = n.f('MAXIMUM', n.mul(tex('sea_foam', 9.7, .3), .95), n.mul(tex('sea_foam', 2.7, 1.2), .82))
    torn = n.add(n.mul(tex('wake_foam', 1.9, 0., 3.4, wind), .52), n.add(n.mul(tex('wake_foam', .62, 0., 2.6, wind), .28), n.mul(tex('sea_foam', 1.3, .4, 1.6, wind), .20)))                     # crest foam torn downwind into threads
    rag = n.noise(1., n('ShaderNodeMapping', wind, None, None, (1/7., 1/3.1, 1.)), 5., .62); rag2 = n.noise(1., n('ShaderNodeMapping', wind, None, None, (1/1.9, 1/.8, 1.)), 3., .6); cap = n.mul(cap, n.f('MULTIPLY_ADD', n.ss(rag, .36, .60), 1.02, .10)); old = n.mul(old, n.f('MULTIPLY_ADD', n.ss(n.add(n.mul(rag, .62), n.mul(rag2, .38)), .38, .62), 1.05, .10))          # no breaker is an even patch: gaps, ragged edges, fingers
    f1 = cut(heavy, n.mul(d, .92), .98, 1.26); f2 = n.mul(cut(web, n.mul(d, 1.45), 1.04, 1.52), .85); f3 = n.mul(cut(torn, n.mul(cap, .62), .86, 1.12), .97); f4 = n.mul(cut(n.f('MULTIPLY_ADD', web, .62, n.mul(torn, .55)), n.mul(old, .95), 1.02, 1.42), .74)
    band = n.ss(n.noise(1., n('ShaderNodeMapping', wind, None, None, (1/110., 1/6.5, 1.)), 3., .55), .61, .80); f5 = n.mul(n.mul(band, n.ss(web, .52, .95)), .30)                               # wind rows
    foam = n.f('MAXIMUM', n.f('MAXIMUM', f1, f2), n.f('MAXIMUM', n.f('MAXIMUM', f3, f4), f5)); under = n.sat(n.add(n.mul(aer, .95), n.mul(n.f('MAXIMUM', old, cap), .38)))                        # bubbles turn the water turquoise under and around foam
    turq = n.mix(under, (.004, .024, .034), (.055, .270, .290)); em = n.mix(n.mul(under, .8), UP, (0., 0., 0.)); em = n.mix(1., em, n.mix(crest, (0., 0., 0.), tuple(K*x for x in (.30, 3.6, 3.3))), 'ADD')
    # ripples below the mesh size, turned with each map so that nothing repeats in line
    sl, maps = None, sea.ripples()
    for k, ((size, lo, hi), amp, rot) in enumerate(zip(sea.RIPPLE, (r0, r1), (0., .9))):
        i = n.t.nodes.new('ShaderNodeTexImage'); i.image = pixels('ripple%d' % k, maps[k]); n.t.links.new(n('ShaderNodeMapping', w, None, (0, 0, rot), (1/size,)*3), i.inputs[0]); q = n('ShaderNodeVectorRotate', i.outputs[0], None, None, -rot, rotation_type='Z_AXIS'); q = n.v('SCALE', q, None); q.node.inputs['Scale'].default_value = 1.; n.t.links.new(amp, q.node.inputs['Scale']); sl = n.v('ADD', sl, q) if sl else q
    nrm = n.v('NORMALIZE', n.v('SUBTRACT', n('ShaderNodeNewGeometry', out=1), sl))
    level = n.ss(n.f('ABSOLUTE', n('ShaderNodeSeparateXYZ', nrm).node.outputs[2]), .80, .95)                # a steep wave face is a sheet without water behind it here: the sun would shine right through
    clear = n.mul(n.mul(near, level), n.f('POWER', n.f('SUBTRACT', 1., under, clamp=True), 2.)); rr = n.f('SQRT', al)
    water = n('ShaderNodeMixShader', clear, n.bsdf(Base_Color=turq, Roughness=rr, IOR=1.333, Emission_Color=em, Emission_Strength=1., Normal=nrm), n('ShaderNodeBsdfGlass', (.86, .97, .98), rr, IOR=1.333, Normal=nrm, distribution='BECKMANN'))        # clear water beside the hull really refracts
    fb = n('ShaderNodeBump', .9, .14, Height=n.add(n.mul(heavy, .6), n.add(n.mul(torn, .35), n.mul(web, .25)))); white = n('ShaderNodeMixShader', .32, n('ShaderNodeBsdfDiffuse', (.70, .73, .745), .4, fb), n('ShaderNodeBsdfTranslucent', (.66, .84, .86), fb)); white = n('ShaderNodeMixShader', .05, white, n('ShaderNodeBsdfGlossy', (1, 1, 1), .60, Normal=fb)); sh = n('ShaderNodeMixShader', n.mul(foam, .97), water, white)
    # air between the camera and distant water takes the colour of the horizon in that direction
    lp = n('ShaderNodeLightPath').node.outputs; I = n('ShaderNodeSeparateXYZ', n('ShaderNodeNewGeometry', out=4)).node.outputs; e = n.t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(materials.T+'/horizon.exr', check_existing=True); e.image.colorspace_settings.name = 'Linear Rec.709'
    n.t.links.new(n('ShaderNodeCombineXYZ', n.mul(I[0], -1.), n.mul(I[1], -1.), .035), e.inputs[0]); hz = n.f('SUBTRACT', 1., n.f('EXPONENT', n.mul(lp['Ray Length'], -1/24000.))); hz = n.mul(hz, lp['Is Camera Ray']); sh = n('ShaderNodeMixShader', hz, sh, n('ShaderNodeEmission', e.outputs[0], K*.92)); return n.end(sh)

def deep():
    """what refracted rays meet below the clear water beside the hull"""
    m, n = new('deep'); n.end(n('ShaderNodeEmission', UP, 1.)); me = bpy.data.meshes.new('Deep'); me.from_pydata([(-260, -90, -9.), (240, -90, -9.), (240, 90, -9.), (-260, 90, -9.)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = bpy.data.objects.new('Deep', me)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_shadow = False; return o

def to_blender(F):
    """write one frame into the sea objects"""
    for name, D in F.items():
        o = bpy.data.objects.get(name); r, c = (int(v) for v in D['shape']); nv = r*c; nf = (r-1)*(c-1); sc = bpy.context.scene.collection
        if not o:
            o = bpy.data.objects.new(name, bpy.data.meshes.new(name)); sc.objects.link(o); o.data.materials.append(bpy.data.materials.get('sea') or material()); o.visible_shadow = name != 'Sea'
            if not bpy.data.objects.get('Deep'): sc.objects.link(deep())
        me = o.data
        if len(me.vertices) != nv or len(me.polygons) != nf or me.get('cols') != c:
            me.clear_geometry(); me.vertices.add(nv); me.loops.add(nf*4); me.polygons.add(nf); i = (np.arange(r-1)[:, None]*c+np.arange(c-1)).ravel(); f = np.stack([i, i+c, i+c+1, i+1] if name != 'SeaStbd' else [i+1, i+c+1, i+c, i], -1); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.foreach_set('loop_start', np.arange(0, nf*4, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); me['cols'] = c
        me.vertices.foreach_set('co', D['co'].ravel())
        for k in ATTR: a = me.attributes.get(k) or me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', D[k])
        for k, v in (('wuv', D['wuv']), ('velocity', np.tile(np.array([-sea.V, 0, 0], np.float32), (nv, 1)))): a = me.attributes.get(k) or me.attributes.new(k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.ravel())
        me.update()

def drops(p, v, r, *_):
    """spray as a point cloud with motion blur"""
    o = bpy.data.objects.get('Spray')
    if not o:
        o = bpy.data.objects.new('Spray', bpy.data.pointclouds.new('Spray')); bpy.context.scene.collection.objects.link(o); m, n = new('spray'); n.end(n('ShaderNodeMixShader', .45, n('ShaderNodeBsdfDiffuse', (.88, .91, .92)), n('ShaderNodeBsdfTranslucent', (.85, .92, .93)))); o.data.materials.append(m)
    pc = o.data; pc.resize(len(p))
    for k, t, q, w in (('position', 'FLOAT_VECTOR', 'vector', p), ('radius', 'FLOAT', 'value', r), ('velocity', 'FLOAT_VECTOR', 'vector', v)): a = pc.attributes.get(k) or pc.attributes.new(k, t, 'POINT'); a.data.foreach_set(q, w.ravel())
    pc.update_tag(); return o

def volume(name, path, H, dx, lo, color=(.95, .97, .98), aniso=.6, dens=1.):
    """a density grid on disk shown as a volume object. Every call writes a new file name: Blender goes on showing the first grid when a file is overwritten"""
    COUNT[0] += 1; path = '%s.%d_%d.vdb' % (path[:-4], os.getpid(), COUNT[0])
    import openvdb as vdb
    g = vdb.FloatGrid(); g.copyFromArray(H); g.name = 'density'; g.gridClass = vdb.GridClass.FOG_VOLUME; g.transform = vdb.createLinearTransform([[dx, 0, 0, 0], [0, dx, 0, 0], [0, 0, dx, 0], [lo[0]+dx/2, lo[1]+dx/2, lo[2]+dx/2, 1]]); g.saveFloatAsHalf = True; g.prune(); vdb.write(path, grids=[g]); o = bpy.data.objects.get(name)
    if not o:
        o = bpy.data.objects.new(name, bpy.data.volumes.new(name)); bpy.context.scene.collection.objects.link(o); m, n = new(name.lower()); q = n.t.nodes.new('ShaderNodeOutputMaterial'); s = n('ShaderNodeVolumePrincipled', Color=color, Density=dens, Anisotropy=aniso); n.t.links.new(s, q.inputs[1]); o.data.materials.append(m)
    old = o.data.filepath; o.data.filepath = path; old and os.path.exists(old) and os.remove(old); return o
COUNT = [0]
FAR = dict(dx=.6, lo=(40., -36., -5.), n=(212, 120, 34))
def wet(S, t, eye, px, n=14, near=None):
    """the sums for everything wet in one frame; they do without Blender, so they can run while the frame before is drawn"""
    F = sea.frame(S, t, *eye, px=px, near=near); D, V = None, []
    if near:
        sea.use(near); A = sea.spray(t, 160000); B = near.bow.drops(S, t, n) if near.bow else None; D = [np.concatenate([a, b]) for a, b in zip(A, B)] if B else list(A); D[0] = D[0]+np.array([sea.OX, sea.OY, 0], np.float32); b = sea.MB; V.append(('Mist', '', sea.mist(t, (*B, 9./n) if B else None), b['dx'], (b['lo'][0]+sea.OX, b['lo'][1]+sea.OY, b['lo'][2])))
    for i, h in enumerate(S.ships):                                     # the others are far away: a coarse cloud of spray each
        if h is not near and (h.kind or eye[0][2] < 12 or t == 0): sea.use(h); V.append(('Mist%d' % i, '_%d' % i, sea.mist(t, None, 150000, box=FAR), FAR['dx'], (FAR['lo'][0]+sea.OX, FAR['lo'][1]+sea.OY, FAR['lo'][2])))
    sea.use(S.ships[0]); return F, D, V
def water(S, t, cam, sc, vdb, px=None, n=14, near=None, W=None):
    """everything wet for one frame: surface, torn water from the simulation, ballistic spray and the mist clouds; near = the ship whose bow is close to the camera; W = sums made ahead by wet()"""
    F, D, V = W or wet(S, t, lens(cam, sc), px or max(1000, sc.render.resolution_x), n, near); to_blender(F); D and drops(*D)
    for a, b, g, dx, lo in V: volume(a, vdb[:-4]+b+'.vdb', g, dx, lo)
    return len(D[0]) if D else 0

WIDE, TRAVEL = 1., 0.                                                    # how much wider than the picture the sea has to be, because the view sweeps and the camera flies some metres while the shutter is open (film.py)
def lens(cam, sc):
    M = cam.matrix_world; return tuple(M.translation), tuple(-(M.to_3x3() @ Vector((0, 0, 1)))), cam.data.sensor_width/2/cam.data.lens*WIDE, sc.render.resolution_x/sc.render.resolution_y, TRAVEL
