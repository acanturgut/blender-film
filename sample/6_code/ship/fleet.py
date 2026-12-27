"""The group: which ship steams where, measured from the carrier (x ahead, y to port). All hold one course and speed; every hull moves in its own rhythm (sea.ride)."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math
import numpy as np
import sea
# name, kind, number, x, y, length scale and strength of the bow wave, fine model
GROUP = [('Lead', 'destroyer', '163', 150., 300., .62, .95, True), ('Port', 'destroyer', '171', -760., 455., .62, .95, False), ('Beam', 'cruiser', '87', -390., 640., .66, .95, False), ('Stbd', 'destroyer', '158', -560., -430., .62, .95, False), ('Oiler', 'supply', '12', -1230., -330., .72, .80, False)]
SEEN = {1: 'Lead Port Beam Stbd Oiler', 2: 'Port Beam', 3: 'Port', 5: '', 6: 'Beam Port', 7: 'Beam', 8: 'Port Beam Stbd Oiler', 9: 'Lead Port Beam', 10: 'Port Beam', 11: ''}          # who can come into view
def ships(k):
    """the hulls that disturb the water of a shot: carrier first"""
    want = SEEN.get(k, '').split(); H = [sea.Ship()]; H[0].name = 'Ship'
    for i, q in enumerate(GROUP):
        if q[0] in want: h = sea.Ship(q[1], q[3], q[4], q[5], q[6], seed=i*1.7); h.name = 'Escort_'+q[0]; H.append(h)
    return H
def tables():
    import escort
    for kind, h in escort.HULLS.items():
        X = np.linspace(h['x1']-25, h['x1']+22, 1200); stem = lambda z: np.maximum.accumulate([X[(lambda y: np.nonzero(y > .02)[0].max() if (y > .02).any() else 0)(h['half'](X, np.full(len(X), float(q))))] for q in np.atleast_1d(z)])          # above the deck the stem stays where it was last
        sea.shape(kind, h['half'], h['deck'], h['x0'], h['x1'], stem); print('table', kind, 'stem at -4..15 m', stem(np.array([-4., 0, 5, 9])).round(1))
def build(coll):
    """the models, each hanging on an empty that sails"""
    import bpy, escort, time
    escort.materials_()
    for name, kind, no, x, y, *_ , fine in GROUP:
        f = getattr(escort, kind, None)
        if not f: print('no model yet:', kind); continue
        t = time.time(); r = bpy.data.objects.new('Escort_'+name, None); coll.objects.link(r); r.rotation_mode = 'QUATERNION'; r.location = (x, y, 0); g = f(no, fine); R = g.rig('Escort_%s_' % name, coll); R[None].parent = r; print('%s %s %.1fs, %d triangles' % (name, kind, time.time()-t, sum(len(p.vertices)-2 for o in r.children_recursive if o.type == 'MESH' for p in o.data.polygons)), flush=True)
