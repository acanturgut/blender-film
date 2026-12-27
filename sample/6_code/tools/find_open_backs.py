"""Finds faces that a player would see from behind (they are invisible in a game): how many of 60,000 views from outside end on a back, and on which shapes.
python 6_code/tools/find_open_backs.py model.glb [number of views]          less than 0.5 % is fine"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, collections, numpy as np
sys.argv, a = ['x'], sys.argv[sys.argv.index('--')+1:]
import export_game as E
M = E.json.load(open(os.path.dirname(a[0])+'/materials.json')); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update(); G = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]; n = int((a+['60000'])[1])
F = [(o, *E.facets(o)) for o in G]; keep = [~E.clear(o, M)[k][p] for o, T, p, k in F]; T = np.concatenate([t[1][q] for t, q in zip(F, keep)]); W = np.concatenate([np.full(q.sum(), i) for i, q in enumerate(keep)]); cull = np.concatenate([np.array([m.use_backface_culling for m in o.data.materials])[k][p][q] for (o, _, p, k), q in zip(F, keep)])
N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); A = np.linalg.norm(N, axis=1); r = np.random.default_rng(2); i = np.r_[r.choice(len(T), n//2, p=A/A.sum()), r.integers(0, len(T), n//2)]; d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; cast = E.soup(T)
H = [j for (_, _, j, _), b in ((cast(p, b), b) for p, b in zip((T[i].mean(1)-d*600).tolist(), d.tolist())) if j is not None and cull[j] and N[j]@b > 1e-3*A[j]]
print('BACK %d of %d views = %.2f%%' % (len(H), n, 100*len(H)/n)); C = collections.Counter(G[W[j]].name for j in H); print('BACK by part', C.most_common(12))
q = np.round(T.reshape(-1, 3), 4); _, v = np.unique(q, axis=0, return_inverse=True); v = v.ravel().reshape(-1, 3); r = np.arange(v.max()+1)
while True:
    m = r[v].min(1); s = r.copy(); [np.minimum.at(s, v[:, k], m) for k in range(3)]; s = s[s]
    if (s == r).all(): break
    r = s
isl = r[v[:, 0]]; C = collections.Counter(isl[H])
for s, c in C.most_common(16): w = isl == s; b = T[w].reshape(-1, 3); print('BACK %4d views  %-14s %5d tris  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f  area %.4f m2' % (c, G[W[np.flatnonzero(w)[0]]].name, w.sum(), *np.stack([b.min(0), b.max(0)], 1).ravel(), A[w].sum()/2))
print('BACK shapes hit', len(C), 'single hits', sum(c == 1 for c in C.values()))
