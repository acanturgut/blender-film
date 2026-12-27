"""Large still pictures with the same light effects as the film
python 6_code/post_production/stills.py <folder with s<shot>_<frame>.exr and shot_<k>.json, rendered w=3840> <where the PNGs go>  name=shot/frame ...
Pictures of the flight over the island are name=m<picture of the mission>, joined by isle_post.py into <folder>/joined. 6_code/run/08_make_stills.py draws and makes them all."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, link; needs('blender python')          # HERE: the project folder
import sys, os, json, shutil, tempfile, numpy as np
import effects as E, plates as P, grade as G
if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    for a in sys.argv[3:]:
        name, q = a.split('='); k, f = (13, int(q[1:])-63) if q[0] == 'm' else map(int, q.split('/')); J = json.load(open('%s/shot_%d.json' % (E.FR if k == 13 else src, k))); tmp = tempfile.mkdtemp(prefix='still_'); p = tmp+'/s%d_0000.exr' % k
        if k == 13: shutil.copyfile('%s/joined/s13_%04d.exr' % (src, f+63), p)
        else: P.one(src, tmp, k, f, J); os.replace('%s/s%d_%04d.exr' % (tmp, k, f), p)
        link(p, '%s/s%d_0001.exr' % (tmp, k))          # EffectCraft wants at least two pictures for a sequence
        E.PL, E.X[:], E.CUT = tmp, [], (k,); E.moves.cache_clear(); E.W, E.H = 3840, 1608; E.Z = 2.; E.J[k] = dict(n=2, fps=24, frames=[J['frames'][f]]*2); E.FX[k].update(hits=(), rumble=((0, 0), (1, 0))); t = f/24; ev = E.G.LOOK[k]['ev']; E.G.LOOK[k]['ev'] = [(0, float(np.interp(t, *zip(*ev))))]
        E.build([k]); open(tmp+'/c.json', 'w').write(json.dumps(E.X)); E.run(['--empty', '--save-as', tmp+'/s.ecproj', '--json', 'run', '--commands', tmp+'/c.json']); p = '%s/%s.png' % (out, name); E.run(['--project', tmp+'/s.ecproj', 'render-frame', '--comp', 'Shot %d' % k, '--frame', '0', '--out', p]); E.G.LOOK[k]['ev'] = ev; print(p, flush=True); shutil.rmtree(tmp, ignore_errors=True)
