"""Does a moving part of a game model cut through other parts somewhere in its range?
python 6_code/tools/find_collisions.py model.glb ...                                                   a table: which part, at which angle, how many faces
... -- model.glb "part;angle,angle,...;free distance from the hinge"          where exactly: the shapes it cuts, with their boxes in metres (x ahead, y left, z up)
What already touches at rest does not count, and parts that follow another part (follow in parts.json) are left out."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from computer import needs; needs('blender')
import bpy, json, math, numpy as np; from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree
def tree(L, M=None):
    V, F, W = [], [], []
    for q in L:
        if q.type == 'MESH': n = len(V); P = [(M or Matrix()) @ q.matrix_world @ v.co for v in q.data.vertices]; V.extend(P); F.extend([tuple(i+n for i in p.vertices) for p in q.data.polygons]); W += [q.name]*len(q.data.polygons)
    return (BVHTree.FromPolygons(V, F) if F else None), W
def soup(L, M=None):
    V, F, W = [], [], []
    for q in L:
        if q.type == 'MESH': n = len(V); V.extend([((M or Matrix()) @ q.matrix_world @ v.co)[:] for v in q.data.vertices]); F.extend([tuple(i+n for i in p.vertices) for p in q.data.polygons]); W += [q.name]*len(q.data.polygons)
    return np.array(V), F, W
def shapes(V, F):
    _, i = np.unique(np.round(V, 4), axis=0, return_inverse=True); i = i.ravel(); r = np.arange(i.max()+1); T = np.array([[i[k] for k in q[:3]] for q in F])
    while True:
        m = r[T].min(1); s = r.copy(); [np.minimum.at(s, T[:, j], m) for j in range(3)]; s = s[s]
        if (s == r).all(): return r[T[:, 0]]
        r = s
def table(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); J = json.load(open(os.path.dirname(os.path.abspath(f))+'/parts.json'))[os.path.basename(f)[:-4]]['parts']; n = 0
    for k, d in J.items():
        if d['range'] == 'endless' or 'follow' in d or d['axis_fbx'] is None or 'steering' in k: continue
        o = bpy.data.objects[k]; own = {o, *o.children_recursive}; root = o; late = {q for q, e in J.items() if e.get('follow', {}).get('part') == k}
        while root.parent: root = root.parent
        R, W = tree([q for q in (root, *root.children_recursive) if q not in own and q.name not in late]); own = [q for q in own if q.name not in late]; T0 = tree(own)[0]
        if not R or not T0: continue
        t0 = {i for i, _ in T0.overlap(R)}; ax = (o.matrix_world.to_3x3() @ Vector(d['axis_fbx'])).normalized(); p = o.matrix_world.translation.copy(); n += 1; bad = []
        for x in np.linspace(*map(float, d['range']), 9):
            if abs(x) < 1e-6: continue
            M = Matrix.Translation(p) @ Matrix.Rotation(math.radians(x), 4, ax) @ Matrix.Translation(-p) if d['move'] == 'turn' else Matrix.Translation(ax*float(x)); h = [(i, j) for i, j in tree(own, M)[0].overlap(R) if i not in t0]
            if h: u, c = np.unique([W[j] for _, j in h], return_counts=True); bad.append('%g: %d with %s' % (round(x, 2), len({i for i, _ in h}), u[c.argmax()]))
        if bad: print('HITS %-14s %-20s range %s  %s' % (os.path.basename(f), k, d['range'], ' | '.join(bad)[:230]), flush=True)
    print('HITS %-14s %d parts tested' % (os.path.basename(f), n), flush=True)
def where(f, asks):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); J = json.load(open(os.path.dirname(os.path.abspath(f))+'/parts.json'))[os.path.basename(f)[:-4]]['parts']
    for x in asks:
        k, A, far = x.split(';'); d = J[k]; o = bpy.data.objects[k]; own = {o, *o.children_recursive}; root = o; late = {q for q, e in J.items() if e.get('follow', {}).get('part') == k}
        while root.parent: root = root.parent
        RV, RF, RW = soup([q for q in (root, *root.children_recursive) if q not in own and q.name not in late]); R = BVHTree.FromPolygons(RV.tolist(), RF); sh = shapes(RV, RF); own = [q for q in own if q.name not in late]; OV, OF, OW = soup(own); T0 = BVHTree.FromPolygons(OV.tolist(), OF); t0 = {i for i, _ in T0.overlap(R)}; ax = (o.matrix_world.to_3x3() @ Vector(d['axis_fbx'])).normalized(); p = o.matrix_world.translation.copy()
        for w in map(float, A.split(',')):
            M = Matrix.Translation(p) @ Matrix.Rotation(math.radians(w), 4, ax) @ Matrix.Translation(-p) if d['move'] == 'turn' else Matrix.Translation(ax*w); V, F, W = soup(own, M); H = {}
            for i, j in BVHTree.FromPolygons(V.tolist(), F).overlap(R):
                if i in t0: continue
                c = Vector(RV[list(RF[j])].mean(0)); c2 = Vector(V[list(F[i])].mean(0)); q = c2-p; r = (q-ax*q.dot(ax)).length
                if r > float(far): H.setdefault(sh[j], []).append((RW[j], c2))
            print('AT %s %g: %s' % (k, w, 'free' if not H else ''))
            for s_, L in sorted(H.items(), key=lambda t: -len(t[1]))[:5]: b = RV[[v for z in np.flatnonzero(sh == s_) for v in RF[z]]]; m = np.mean([c for _, c in L], 0); print('AT      %3d in %s, shape x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f, cut near %s' % (len(L), L[0][0], *np.stack([b.min(0), b.max(0)], 1).ravel(), m.round(2)))
A = sys.argv[sys.argv.index('--')+1:]; Q = [q for q in A if ';' in q]
for f in A:
    if ';' not in f: where(f, Q) if Q else table(f)
