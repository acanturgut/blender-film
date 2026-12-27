"""Tiny mesh accumulator: primitives in, one Blender object out, UVs in real metres."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, bmesh, math, random
import numpy as np
from contextlib import contextmanager
from mathutils import Vector, Matrix
from layout import DECK_UV, HULL_UV

TAU = math.tau
TILE = {}                       # material -> metres per texture tile (filled by materials.py)
PROJ = {}                       # material -> function(rest positions, rest normals, view names) -> texture coordinates on a unique skin (see skin.py)

def circle(r, n, z=0, a0=0, ry=None):
    return [(r*math.cos(a0+TAU*i/n), (ry or r)*math.sin(a0+TAU*i/n), z) for i in range(n)]

def smooth(a, b, x):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)

class Geo:
    def __init__(s, rest=False): s.v, s.f, s.m, s.M, s.uv = [], [], [], Matrix(), {}; s.p, s.cur, s.piv = [], None, {}; s.r, s.w, s.MR, s.vw = [] if rest else None, [], Matrix(), ''      # rest: also remember where every point sits before flaps, doors and folds move

    @contextmanager
    def view(s, name):
        """what is added inside has its own place on the skin, laid out in the local frame"""
        old = s.MR, s.vw; s.MR, s.vw = Matrix(), name; yield s; s.MR, s.vw = old

    @contextmanager
    def part(s, name, pivot=(0, 0, 0), axis=(0, 1, 0)):
        """faces added inside become a separate object in rig(); it turns about its local Y = axis.
        '.' becomes L/R on mirrored halves, '#' a running number; equal angles mirror each other"""
        sg = -1 if s.M.determinant() < 0 else 1
        name = name.replace('.', 'L' if sg > 0 else 'R').replace('#', str(1+sum(k.startswith(name.split('#')[0]) for k in s.piv)))
        y = (s.M.to_3x3() @ Vector(axis)).normalized()*sg; x = Vector((1, 0, 0)); x = x-y*x.dot(y); x = (x if x.length > .1 else Vector((0, 0, 1))).normalized(); z = x.cross(y).normalized(); x = y.cross(z)
        F = Matrix((x, y, z)).transposed().to_4x4(); F.translation = s.M @ Vector(pivot); s.piv[name] = (s.cur, F)
        old, s.cur = s.cur, name; yield s; s.cur = old

    @contextmanager
    def at(s, p=(0, 0, 0), rz=0, ry=0, rx=0, sc=(1, 1, 1), M=None, rest=True):
        old, oldr = s.M, s.MR; Q = M or Matrix.Translation(p) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Diagonal((*sc, 1)); s.M = old @ Q
        if rest: s.MR = oldr @ Q
        yield s
        s.M, s.MR = old, oldr

    def add(s, vs, fs, mat):
        o, M = len(s.v), s.M
        s.v.extend((M @ Vector(p))[:] for p in vs)
        rev = M.determinant() < 0
        s.f.extend([tuple(i+o for i in (reversed(f) if rev else f)) for f in fs])
        s.m.extend([mat]*len(fs)); s.p.extend([s.cur]*len(fs))
        if s.r is not None: R = s.MR; s.r.extend((R @ Vector(p))[:] for p in vs); s.w.extend([(s.vw, -1 if rev != (R.determinant() < 0) else 1)]*len(fs))

    def decal(s, quad, cell, mat='decal'):
        """quad: 4 corners (bottom-left, bottom-right, top-right, top-left) mapped to an atlas cell (u0,v0,u1,v1)"""
        u0, v0, u1, v1 = cell; q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; s.uv[len(s.f)] = q[2:]+q[:2] if s.M.determinant() < 0 else q      # add() turns faces of a mirrored half round
        s.add(quad, [(0, 1, 2, 3)], mat)

    # --- solids
    def box(s, x0, x1, y0, y1, z0, z1, mat):
        s.add([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
              [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)

    def cbox(s, c, d, mat):
        s.box(c[0]-d[0]/2, c[0]+d[0]/2, c[1]-d[1]/2, c[1]+d[1]/2, c[2]-d[2]/2, c[2]+d[2]/2, mat)

    def prism(s, poly, z0, z1, mat, top=None, bot=None, poly1=None):
        n, q = len(poly), poly1 or poly
        s.add([(*p, z0) for p in poly]+[(*p, z1) for p in q], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], mat)
        s.add([(*p, z1) for p in q], [tuple(range(n))], top or mat)
        s.add([(*p, z0) for p in poly], [tuple(reversed(range(n)))], bot or mat)

    def loft(s, rings, mat, cap0=True, cap1=True, close=True):
        n, k = len(rings[0]), len(rings)
        e = n if close else n-1
        s.add([p for r in rings for p in r],
              [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(k-1) for i in range(e)]
              + ([tuple(reversed(range(n)))] if cap0 else [])+([tuple(range((k-1)*n, k*n))] if cap1 else []), mat)

    def cyl(s, a, b, r, r2=None, n=12, mat='haze', cap=True):
        a, b = Vector(a), Vector(b); d = b-a
        if d.length < 1e-6: return
        Q = d.to_track_quat('Z', 'Y').to_matrix()
        ring = lambda c, q: [tuple(c+Q @ Vector(p)) for p in circle(q, n)]
        s.loft([ring(a, r), ring(b, r if r2 is None else r2)], mat, cap, cap)

    def tube(s, pts, r, n=6, mat='haze', cap=True):
        P = [Vector(p) for p in pts]; rings, prev = [], None
        for i, p in enumerate(P):
            d = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized()
            up = prev if prev is not None else (Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0)))
            u = d.cross(up); u = u.normalized() if u.length > 1e-5 else d.orthogonal().normalized()
            w = u.cross(d); prev = w
            rings.append([tuple(p+(u*math.cos(TAU*k/n)+w*math.sin(TAU*k/n))*r) for k in range(n)])
        s.loft([list(reversed(q)) for q in rings], mat, cap, cap)

    def lathe(s, prof, n=24, mat='haze', cap0=True, cap1=True):
        s.loft([circle(max(r, 1e-4), n, z) for r, z in prof], mat, cap0, cap1)

    def ball(s, c, r, n=20, mat='white', z0=-1, sq=1):
        k = n//2; a0 = math.asin(z0)
        with s.at(c):
            s.lathe([(r*math.cos(a0+(math.pi/2-a0)*i/k), sq*r*math.sin(a0+(math.pi/2-a0)*i/k)) for i in range(k+1)], n, mat)

    def grid(s, rows, mat, skip=None, flip=False):
        n = len(rows[0]); fs = []
        for j in range(len(rows)-1):
            for i in range(n-1):
                if skip and skip(j, i): continue
                q = (j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i)
                fs.append(tuple(reversed(q)) if flip else q)
        s.add([p for r in rows for p in r], fs, mat)

    def wall(s, u0, u1, z0, z1, holes, mat, thick=.12, reveal=None):
        """vertical wall in the local xz plane (outside = -y) with rectangular holes (u0,u1,z0,z1)"""
        us = sorted({u0, u1, *[min(u1, max(u0, h[k])) for h in holes for k in (0, 1)]})
        zs = sorted({z0, z1, *[min(z1, max(z0, h[k])) for h in holes for k in (2, 3)]})
        hole = lambda u, z: any(h[0]-1e-6 < u < h[1]+1e-6 and h[2]-1e-6 < z < h[3]+1e-6 for h in holes)
        for a, b in zip(us, us[1:]):
            for c, d in zip(zs, zs[1:]):
                if not hole((a+b)/2, (c+d)/2):
                    s.add([(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)], [(0, 1, 2, 3)], mat)
        for a, b, c, d in holes:
            s.add([(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), (a, thick, c), (b, thick, c), (b, thick, d), (a, thick, d)],
                  [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], reveal or mat)

    def links(s, pts, d, mat='chain', stud=False, arc=3, sec=5, pitch=None, roll=0.):
        """chain of real links laid along a path, neighbours turned a quarter; d = bar thickness"""
        P = [Vector(p) for p in pts]; A = [0.]; [A.append(A[-1]+(b-a).length) for a, b in zip(P, P[1:])]; pitch = pitch or 4*d; n = max(1, round(A[-1]/pitch)); pitch = A[-1]/n; h, w = pitch/2+.5*d, (1.32 if stud else 1.12)*d; e = max(0., h-w)
        def at(q):
            q = min(max(q, 0), A[-1]); i = max(k for k in range(len(A)-1) if A[k] <= q+1e-9); return P[i].lerp(P[i+1], (q-A[i])/max(1e-9, A[i+1]-A[i]))
        C = [(e+w*math.cos(t), w*math.sin(t), t) for t in [-math.pi/2+math.pi*k/arc for k in range(arc+1)]]; C += [(-x, -y, t+math.pi) for x, y, t in C]; m = len(C); V = [(x+d/2*math.cos(q)*math.cos(t), y+d/2*math.cos(q)*math.sin(t), d/2*math.sin(q)) for x, y, t in C for q in [TAU*k/sec for k in range(sec)]]; F = [(i*sec+k, (i+1) % m*sec+k, (i+1) % m*sec+(k+1) % sec, i*sec+(k+1) % sec) for i in range(m) for k in range(sec)]
        for i in range(n):
            a, b = at((i+.0)*pitch), at((i+1.)*pitch); t = (b-a).normalized(); Q = t.to_track_quat('X', 'Z').to_matrix().to_4x4(); k = mat[min(i, len(mat)-1)] if isinstance(mat, (list, tuple)) else mat
            with s.at(M=Matrix.Translation((a+b)/2) @ Q @ Matrix.Rotation(roll+math.pi/2*(i % 2), 4, 'X')):
                s.add(V, F, k)
                if stud: s.loft([[(d*.36*z*math.cos(q), y, d*.36*z*math.sin(q)) for q in [TAU*j/10 for j in range(10)]] for y, z in ((-w+d*.3, 1.7), (-w+d*.62, 1.05), (0, .92), (w-d*.62, 1.05), (w-d*.3, 1.7))], k, False, False)

    def rope(s, pts, R, strands=3, lay=None, mat='rope', sec=5, div=9):
        """laid rope or wire: strands wound round each other along a path"""
        P = np.array([tuple(p) for p in pts], float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); lay = lay or 7.*R; n = max(3, int(L[-1]/lay*div)+1); a = np.linspace(0, L[-1], n); C = np.stack([np.interp(a, L, P[:, k]) for k in range(3)], 1)
        for _ in range(3): C[1:-1] = (C[:-2]+2*C[1:-1]+C[2:])/4
        T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-12; U = np.empty_like(T); u = np.cross(T[0], (0, 0, 1) if abs(T[0, 2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u)
        for i in range(n): u = u-T[i]*(u@T[i]); u /= np.linalg.norm(u); U[i] = u
        W = np.cross(T, U); q = math.sin(math.pi/strands); r = R*q/(1+q)*1.06; o = R-r
        for k in range(strands):
            f = TAU*(k/strands+a/lay); c = C+o*(np.cos(f)[:, None]*U+np.sin(f)[:, None]*W); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-12; e = np.cos(f)[:, None]*U+np.sin(f)[:, None]*W; e = e-t*(e*t).sum(1)[:, None]; e /= np.linalg.norm(e, axis=1, keepdims=True); g = np.cross(t, e); h = np.arange(sec)*TAU/sec; V = c[:, None]+r*(np.cos(h)[None, :, None]*e[:, None]+np.sin(h)[None, :, None]*g[:, None])
            s.add([Vector(v) for v in V.reshape(-1, 3).tolist()], [(i*sec+j, (i+1)*sec+j, (i+1)*sec+(j+1) % sec, i*sec+(j+1) % sec) for i in range(n-1) for j in range(sec)], mat)

    def coil(s, r0, turns, R, mat='rope', layers=1, **k):
        """flemished coil lying flat, its end led away"""
        pts = []
        for q in range(layers):
            m = int(turns*26); T = [(r0+2.05*R*turns*(i/m if q % 2 == 0 else 1-i/m), TAU*i/26, R+1.9*R*q) for i in range(m+1)]; pts += [(r*math.cos(a), r*math.sin(a), z) for r, a, z in T]
        s.rope(pts, R, mat=mat, **k); return pts[-1]

    # --- ship furniture
    def rail(s, pts, h=1.1, step=1.7, mat='haze', bars=3, r=.022, close=False):
        P = [Vector(p) for p in pts]+([Vector(pts[0])] if close else [])
        for k in range(1, bars+1):
            s.tube([p+Vector((0, 0, h*k/bars)) for p in P], r, 5, mat)
        for a, b in zip(P, P[1:]):
            n = max(1, round((b-a).length/step))
            for i in range(n+(b is P[-1])):
                p = a.lerp(b, i/n); s.cyl(p, p+Vector((0, 0, h)), r*1.25, n=5, mat=mat)

    def ladder(s, a, b, w=.45, mat='haze', out=(0, 0, 0)):
        a, b, o = Vector(a), Vector(b), Vector(out)
        d = b-a; u = d.cross(o if o.length else d.orthogonal()).normalized()*w/2
        for k in (-1, 1): s.cyl(a+u*k, b+u*k, .025, n=5, mat=mat)
        for i in range(int(d.length/.32)):
            p = a+d*(i+.5)*.32/d.length; s.cyl(p-u, p+u, .014, n=4, mat=mat, cap=False)

    def rig(s, name, col=None, **k):
        """one object per moving part, parented at its hinge -> {part: object}, None = the body"""
        out = {}
        for q in [None]+list(s.piv):
            ids = [i for i, c in enumerate(s.p) if c == q]; used = sorted({v for i in ids for v in s.f[i]}); ix = {v: i for i, v in enumerate(used)}
            h = Geo(); h.v = [s.v[v] for v in used]; h.f = [tuple(ix[v] for v in s.f[i]) for i in ids]; h.m = [s.m[i] for i in ids]; h.uv = {n: s.uv[i] for n, i in enumerate(ids) if i in s.uv}
            if s.r is not None: h.r = [s.r[v] for v in used]; h.w = [s.w[i] for i in ids]
            par, F = s.piv[q] if q else (None, Matrix()); o = h.obj(name+('_'+q if q else ''), col, frame=F, **k); out[q] = o
            if q:
                L = (s.piv[par][1] if par else Matrix()).inverted() @ F; o.parent = out[par]; o.location = L.translation; o.rotation_mode = 'XYZ'; o.delta_rotation_euler = L.to_euler()
        return out

    def obj(s, name, col=None, sharp=35, bevel=0, seg=2, origin=None, frame=None):
        me = bpy.data.meshes.new(name)
        v = np.array(s.v, dtype=np.float32).reshape(-1, 3)
        if origin is not None: v = v-np.array(origin, dtype=np.float32)
        me.from_pydata(v.tolist(), [], s.f)
        names = list(dict.fromkeys(s.m)); idx = {m: i for i, m in enumerate(names)}
        for m in names: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set('material_index', np.array([idx[m] for m in s.m], dtype=np.int32))
        me.update(); orient(me, s.uv)
        box_uv(me, names, origin, s.r, s.w)
        if s.uv:
            lay = me.uv_layers[0].data; own = {i for i, m in enumerate(names) if m in PROJ}; mk = (me.uv_layers.new(name='Mark') if own else None); mk = mk and mk.data                # markings on a unique skin keep the skin's coordinates; their place on the marking sheet goes into a layer of its own
            for f, q in s.uv.items():
                w = mk if me.polygons[f].material_index in own else me.uv_layers[0].data
                for li, c in zip(me.polygons[f].loop_indices, q): w[li].uv = c
        if frame is not None: me.transform(frame.inverted())
        me.validate(clean_customdata=False); me.update()       # after the UVs: it drops degenerate faces
        if sharp is None: me.shade_flat()
        else: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me)
        if origin is not None: o.location = origin
        (col or bpy.context.scene.collection).objects.link(o)
        if bevel:
            b = o.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
            b.angle_limit = math.radians(50); b.harden_normals = True; b.use_clamp_overlap = True
        return o

def orient(me, keep=()):
    """neighbouring faces agree, closed parts face outward, open sheets face the side from which they can be seen"""
    from mathutils.bvhtree import BVHTree
    if len(me.polygons) < 2: return
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); F = [f for f in bm.faces if f.index not in keep]; old = {f: f.normal.copy() for f in F}
    bmesh.ops.recalc_face_normals(bm, faces=F); seen, back, tree = set(), [], None
    for f in F:
        if f in seen: continue
        isl, todo, sheet, agree = [], [f], False, 0.; seen.add(f)
        while todo:
            q = todo.pop(); isl.append(q); agree += q.calc_area()*(1 if q.normal.dot(old[q]) >= 0 else -1)
            for e in q.edges:
                sheet |= len(e.link_faces) == 1
                for k in e.link_faces:
                    if k not in seen and k in old: seen.add(k); todo.append(k)
        if not sheet:                                                                  # recalc_face_normals goes by one outer corner and errs where a cap has no area: the volume tells
            o = isl[0].calc_center_median(); back += isl if sum((q.calc_center_median()-o).dot(q.normal)*q.calc_area() for q in isl) < -3e-10 else []; continue
        if me.materials and me.materials[isl[0].material_index].name in ('intake', 'nozzlein'):       # ducts are seen from inside
            if agree < 0: back += isl
            continue
        tree = tree or BVHTree.FromBMesh(bm); free = 0
        for q in isl[::max(1, len(isl)//48)]:                                          # which side looks into the open?
            c, n = q.calc_center_median(), q.normal; t = n.orthogonal().normalized(); u = n.cross(t)
            for d in (n, n+t*.6, n-t*.6, n+u*.6, n-u*.6): free += (tree.ray_cast(c+n*2e-4, d, 60.)[0] is None)-(tree.ray_cast(c-n*2e-4, d-2*n*d.dot(n), 60.)[0] is None)
        if free < 0 or (free == 0 and agree < 0): back += isl
    if back: bmesh.ops.reverse_faces(bm, faces=back)
    bm.to_mesh(me); bm.free(); me.update()

def box_uv(me, names, origin=None, rest=None, views=()):
    """box projection in metres / TILE; 'deck' and 'hull' get their unique planar maps"""
    nl, npo = len(me.loops), len(me.polygons)
    if not nl: me.uv_layers.new(name='UVMap'); return
    co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if origin is not None: co = co+np.array(origin, dtype=np.float32)
    vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    nr = np.empty(npo*3, np.float32); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
    tot = np.empty(npo, np.int32); me.polygons.foreach_get('loop_total', tot)
    mi = np.empty(npo, np.int32); me.polygons.foreach_get('material_index', mi)
    pl = np.repeat(np.arange(npo), tot); p = co[vi]; n = nr[pl]; ax = np.abs(n).argmax(1); m = mi[pl]
    uv = np.empty((nl, 2), np.float32)
    for a, (u, w) in enumerate(((1, 2), (0, 2), (0, 1))):
        k = ax == a; uv[k] = p[k][:, (u, w)]
        if a < 2: uv[k, 0] *= np.sign(n[k][:, a])*(1 if a == 0 else -1)
    uv /= np.array([TILE.get(x, 4.0) for x in names], np.float32)[m][:, None]
    for x, (u0, u1, v0, v1), c in (('deck', DECK_UV, 1), ('hull', HULL_UV, 2)):
        if x in names:
            k = m == names.index(x); X = np.where((ax[k] == 0) & (c == 2), p[k][:, 1]-112, p[k][:, 0]); u, v = (X-u0)/(u1-u0), (p[k][:, c]-v0)/(v1-v0)          # walls facing fore or aft (transom) borrow plain side plating
            if c == 2: port = n[k][:, 1] > 0; u = np.where(port, 1-u, u); v = np.where(port, .5+v/2, v/2)
            uv[k] = np.stack([u, v], 1)
    if rest is not None:                                                               # unique skins; the plain metre map stays as second layer for fine detail
        plain = uv.copy(); r = np.array(rest, np.float32).reshape(-1, 3); a = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', r.ravel()); q = r[vi]; st = np.concatenate([[0], np.cumsum(tot)[:-1]]); nx = np.arange(nl)+1; nx[st+tot-1] = st; c0 = np.repeat(np.add.reduceat(q, st)/tot[:, None], tot, 0); N = np.add.reduceat(np.cross(q-c0, q[nx]-c0), st)*np.array([w[1] for w in views], np.float32)[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-12; V = np.array([w[0] for w in views])
        for x in names:
            if x in PROJ: k = m == names.index(x); uv[k] = PROJ[x](q[k], N[pl[k]], V[pl[k]], c0[k])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel()); me.uv_layers.new(name='Tile').data.foreach_set('uv', plain.ravel()); return
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel())

def text_mesh(txt, size, font=None, extrude=0):
    """font outline as (verts, faces) in the local xy plane, centred"""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.extrude = extrude; cu.resolution_u = 4
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    r = [tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    return r
