"""The water that the bows throw up, as real flowing water: the shape of the bow as a table, the way the ship moves in the sea, then the flowing water itself (bow.glsl).
python 6_code/sea_sky_fire/bow_waves.py [2L 2R 8L 8R 9L 9R] [out=<folder>] [check=1: only compares shape and motion with those in the folder]
2 = scene BOW, 8 = scene FLY-BY, 9 = the destroyer in scene DIVE; L = port side, R = starboard. All six take about 41 minutes on an M4 Pro.   ->  bow_<name>/ (surface s*.f32, spray w*.f32), .motion, .json, .log"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, on_card; needs('blender')          # HERE: the project folder
import json, time, numpy as np, layout, seaway, escort, sea
#      cell size, first second, seconds, side, seed: the camera side has the smallest cells
RUN = {'2L': (.2, 12., 4.9, 1, 0), '9L': (.25, 22.6, 4.9, 1, .7), '2R': (.3, 12., 4.9, -1, 2.3), '9R': (.3, 22.6, 4.9, -1, 3.1), '8L': (.3, 62.5, 8.7, 1, 0), '8R': (.35, 62.5, 8.7, -1, 2.3)}; WARM = 4.          # seconds of water before the first picture
LEAD = (300., 214.)          # where the destroyer sailed when the film's wave was made; fleet.py moved it later. Put its new place here before you make 9L and 9R again
xs, zs = 88+np.arange(313)*.25, -13+np.arange(129)*.25          # the table: half the width of the ship every 25 cm along and up
fuller = lambda H, stem, a, b, c: (lambda d: a*(1-np.exp(-np.maximum(d, 0)/b))*np.exp(-np.maximum(d, 0)/c))(stem[None]-xs[:, None])          # a little blunter than the real one, or the water slips past in cells of this size; sea.Bow takes it off again
def carrier():
    X = np.linspace(60, 156.5, 420); H = np.zeros((313, 129), np.float32)
    for j, z in enumerate(zs): q = np.array([layout.half(1, a, min(15.4, max(-10.5, z)))[:2] for a in X]); q = q[np.argsort(q[:, 0])]; e = q[q[:, 1] > .02, 0].max(); H[:, j] = np.where(xs <= e, np.interp(xs, q[:, 0], q[:, 1]), -(xs-e)*.6-.02)
    return H+fuller(H, np.array([xs[H[:, j] > 0].max() for j in range(129)]), 2.6, 3.2, 70.).astype(np.float32)
def destroyer():
    h = escort.HULLS['destroyer']; d = 154.5-h['x1']; H = np.zeros((313, 129), np.float32); X = np.linspace(-20, h['x1']+20, 1500)
    for j, z in enumerate(zs):
        q = h['half'](X, np.full(1500, max(-5.9, float(z)))); ok = q > .02; H[:, j] = np.where(xs-d <= X[ok].max(), np.interp(xs-d, X, q), -(xs-d-X[ok].max())*.6-.02) if ok.any() else -1.
        H[z > h['deck'](xs-d)+.05, j] = -1.
    return np.where(H > -.5, H+fuller(H, np.array([xs[H[:, j] > 0].max() if (H[:, j] > 0).any() else 88 for j in range(129)]), 1.1, 2., 26.), H).astype(np.float32)
def motion(name, path):
    dx, t0, secs, side, seed = RUN[name]
    if name[0] != '9': return seaway.table(path, t0-WARM, secs+4.5, side)
    S, s = sea.Sea(), sea.Ship('destroyer', *LEAD, .62, .95, seed=0.); sea.ride(S, [s], t0-5, 12.); sea.table(S, s, path, t0-WARM, secs+4.5, side)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; o = dict(q.split('=') for q in a if '=' in q); out = os.path.abspath(o.get('out', HERE+'/8_work/simulations/bow_waves')); todo = [q for q in a if '=' not in q] or list(RUN); os.makedirs(out, exist_ok=True); shape = {}
    for n in todo:
        dx, t0, secs, side, seed = RUN[n]; b = '%s/bow_%s' % (out, n); k = n[0] == '9'
        if k not in shape: shape[k] = '%s/hull_%s.f32' % (out, ('carrier', 'destroyer')[k]); (destroyer if k else carrier)().tofile(shape[k])
        if 'check' in o: motion(n, b+'.check'); x, y = (np.fromfile(b+e, np.float32) for e in ('.motion', '.check')); os.remove(b+'.check'); print(n, 'motion of the ship: largest difference %.6f' % (abs(x-y).max() if x.shape == y.shape else np.inf), json.load(open(b+'.json')) == dict(t0=t0, secs=secs, side=side, seed=seed), flush=True); continue
        motion(n, b+'.motion'); json.dump(dict(t0=t0, secs=secs, side=side, seed=seed), open(b+'.json', 'w')); os.makedirs(b, exist_ok=True); t = time.time()
        r = on_card('bow', shape[k], b, dx, WARM, secs, b+'.motion', seed); assert 'META' in r, r[-600:]; open(b+'.log', 'w').write(r); print('bow_%s done in %.0f s' % (n, time.time()-t), flush=True)          # the line META in the log (size and place of the grid) is read by sea.Bow
