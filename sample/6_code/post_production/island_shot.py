"""The flight over the island as shot 13: its shot file for effects.py and links to its pictures, counted from 0
python 6_code/post_production/island_shot.py <folder with s13_0063.exr ...>          (needs 8_work/1_raw_ship_pictures and 8_work/4_plates)"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import link          # HERE: the project folder
import sys, os, json, numpy as np
import mission as X
A, N = 63, 1056; F = []
for n in range(A, A+N): e, f, u, z = (np.asarray(q[0], float) for q in X.camera(n/24)); f = f/np.linalg.norm(f); u = u-f*(u@f); u /= np.linalg.norm(u); F.append(dict(cam=e.tolist(), fwd=f.tolist(), right=np.cross(f, u).tolist(), up=u.tolist(), tan=float(18/z)))
json.dump(dict(shot=13, fps=24, n=N, t0=A/24, frames=F), open(HERE+'/8_work/1_raw_ship_pictures/shot_13.json', 'w')); src = os.path.abspath(sys.argv[1]); miss = []
for i in range(N):
    p, q = '%s/s13_%04d.exr' % (src, i+A), '%s/8_work/4_plates/s13_%04d.exr' % (HERE, i)
    if not os.path.exists(p): miss.append(i+A); continue
    link(p, q)
print('shot 13:', N-len(miss), 'pictures linked,', len(miss), 'missing', miss[:10])
