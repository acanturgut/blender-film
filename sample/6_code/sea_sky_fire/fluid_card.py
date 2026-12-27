"""Steam over the deck: feeds fluid.glsl. Started by steam.py:   fluid nx ny nz dx x0 y0 z0 wind emitters.txt outdir steps [swirl]
Writes d%04d.u8 (nx*ny*nz, x slowest; density = (v/255)^2 * 12) for every frame of the emitter file: "frame N keep", then lines "e x0 y0 z0 x1 y1 z1 radius density heat vx vy vz pull"; "b cx cy cz hx hy hz pitch heading" at the top is a solid plate"""
import time, struct, numpy as np
from math import cos, sin
from card import Card, texture, wipe, stock, fetch, wait, save
def main(a):
    n = tuple(map(int, a[:3])); dx, x0, y0, z0, wind = map(float, a[3:8]); emit, out, steps = a[8], a[9], int(a[10]); eps = float(a[11]) if len(a) > 11 else .3; t0 = time.time(); dt = 1/(24*steps)
    v, v1, v2, v3 = (texture(n, 'RGBA16F') for _ in range(4)); d, d1, d2, d3 = (texture(n, 'R16F') for _ in range(4)); p, p1, dv = (texture(n, 'R32F') for _ in range(3)); wipe(n, d, d1, p, p1)
    L = [l.split() for l in open(emit)]; plates = [[*q[:3], 0, *q[3:6], 0, cos(q[6]), sin(q[6]), cos(q[7]), sin(q[7])] for q in ([float(x) for x in l[1:]] for l in L if l[0] == 'b')]; B = stock(np.array(plates or [[0]*12], np.float32)); O = stock(n[0]*n[1]*n[2]); c = Card('fluid', B=B); t = 0.; kept = 0; first = True
    F = []
    for l in L:
        if l[0] == 'frame': F.append((int(l[1]), l[2] == '1', []))
        elif l[0] == 'e': q = [float(x) for x in l[1:]]; F[-1][2].append([*q[:3], q[6], *q[3:6], q[7], *q[9:12], q[12], q[8], 0, 0, 0])
    for frame, keep, em in [(0, False, [])]+F:          # one empty picture first: the wind gets going
        E = stock(np.array(em or [[0]*16], np.float32))
        for _ in range(steps):
            u = struct.pack('4f4i4f2i2f', x0, y0, z0, dx, *n, 0, dt, wind, t, eps, len(em), len(plates), 2.6, .34); go = lambda k, **q: c(k, n, u=u, **q)
            if first: go('start', o=v); first = False
            go('back', v=v, q=v, o=v1, s=1.); go('back', v=v, q=v1, o=v2, s=-1.); go('correct', v=v, q=v, f=v1, r=v2, o=v3); go('back1', v=v, q=d, o=d1, s=1.); go('back1', v=v, q=d1, o=d2, s=-1.); go('correct1', v=v, q=d, f=d1, r=d2, o=d3)
            go('force', v=v3, d=d3, vt=v, E=E, vo=v1, dn=d1); go('dive', v=v1, o=dv)
            for k in range(30): go('jacobi', p=p, d=dv, o=p1); go('jacobi', p=p1, d=dv, o=p)
            go('project', v=v1, p=p, d=dv, o=v2); v, v2 = v2, v; d, d1 = d1, d; t += dt; wait()
        if keep: c('dump', n, u=u, d=d, O=O); save('%s/d%04d.u8' % (out, frame), fetch(O)[:n[0]*n[1]*n[2]].astype(np.uint8)); kept += 1
    print('steam', *n, 'frames kept', kept, '%.0fs' % (time.time()-t0), flush=True)
