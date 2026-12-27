"""The port anchor hangs from its hawsepipe on a few links of chain: a swinging weight of 27 tonnes, carried up and down by the ship, pushed by the water the bow throws up and by the wind, stopped by the plating.
Everything is measured on the ship; the ship's own motion enters as moving gravity."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math
import numpy as np
import layout as L, seaway
N, PITCH, LEN, HZ = 5, .5, 3.45, 1920                                   # links; distance shackle -> centre of mass of the anchor; steps a second
def half(x, z, _t={}):
    """half breadth of the hull at a point, from a small table"""
    if not _t:
        X = np.linspace(100, 156.5, 220); _t['z'] = Z = np.arange(-2., 16.1, .5); _t['x'] = xs = np.arange(120., 166., .25); T = []
        for q in Z: P = np.array([L.half(1, a, q)[:2] for a in X]); o = np.argsort(P[:, 0]); T.append(np.interp(xs, P[o, 0], P[o, 1], right=-2.))
        _t['y'] = np.array(T).T
    u = min(max((x-120)/.25, 0), len(_t['x'])-1.01); v = min(max((z+2)/.5, 0), len(_t['z'])-1.01); i, j = int(u), int(v); f, g = u-i, v-j; Y = _t['y']; return (Y[i, j]*(1-g)+Y[i, j+1]*g)*(1-f)+(Y[i+1, j]*(1-g)+Y[i+1, j+1]*g)*f
def gravity(p, t, h=.02):
    """acceleration felt on the ship at p"""
    c = [seaway.carry(p, t+k*h) for k in (-1, 0, 1)]; a = (c[0]-2*c[1]+c[2])/h**2; return seaway.matrix(t)[:3, :3].T@(np.array([0, 0, -9.81])-a)
def swing(lip, t0, frames, level=None, fps=24, warm=14.):
    """joints (link ends, then the anchor's shackle, last its centre of mass) for every frame, in ship coordinates; level(x, y, t) = water surface above the ship's resting waterline"""
    lip = np.asarray(lip, float); p = lip-np.array([0, 0, 1.])*np.r_[np.arange(N+1)*PITCH, N*PITCH+LEN][:, None]; v = np.zeros_like(p); L_ = np.r_[np.full(N, PITCH), LEN]; w = np.r_[0., np.full(N, 1/1500.), 1/27000.]; dt = 1/HZ; out = []; n = int((warm+frames/fps)*HZ); every = HZ//fps; G = gravity(lip, t0-warm); wet = np.zeros(len(p)); W = np.zeros((len(p), 3)); hits = 0
    for s in range(n+1):
        t = t0-warm+s*dt; k = s-int(warm*HZ)
        if k >= 0 and k % every == 0: out.append(p.copy())
        if s % 20 == 0:
            G = gravity(lip, t); wet[:] = 0
            if level is not None and t > t0-3:
                for i, r in ((N, 1.), (N+1, 1.1)):
                    a, b = level(p[i, 0], p[i, 1], t), level(p[i, 0], p[i, 1], t+.04); wet[i] = min(1., max(0., (a-p[i, 2])/r+.5)); W[i] = (-11., 2.2, max(-6., min(9., (b-a)/.04)))
        f = np.zeros_like(p); f[1:] = G; u = v[N+1]-np.array([-21., 0, 0]); f[N+1] -= .5*1.2*5.*np.linalg.norm(u)*u/27000
        for i, A, m in ((N, .9, 6000.), (N+1, 2.4, 27000.)):
            if wet[i]: u = W[i]-v[i]; f[i] += wet[i]*(.5*450*1.1*A*np.linalg.norm(u)*u/m+np.array([0, 0, 1.1]))          # half water, half air
        v += f*dt; v *= 1-.10*dt; q = p+v*dt; q[0] = lip
        for _ in range(3):
            for i in range(N, -1, -1): d = q[i+1]-q[i]; l = math.sqrt(d@d); c = (l-L_[i])/(l*(w[i]+w[i+1])); q[i] += w[i]*c*d; q[i+1] -= w[i+1]*c*d
        for i, r in ((N+1, .80), (N, .22), (N-2, .16)):
            y = half(q[i, 0], q[i, 2])+r
            if q[i, 1] < y: hits += (i == N+1 and v[i, 1] < -.15); q[i, 1] = y+max(0., -.22*v[i, 1]*dt); q[i, 0] = p[i, 0]+.7*(q[i, 0]-p[i, 0])
        v = (q-p)/dt; p = q
    return np.array(out), hits
def frames(P):
    """4x4 matrices for every link and the anchor of one frame: origin at the upper end, local -z along the link"""
    M = []
    for i in range(N+1): z = P[i]-P[i+1]; z = z/np.linalg.norm(z); x = np.array([1., 0, 0]); y = np.cross(z, x); y /= np.linalg.norm(y); x = np.cross(y, z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, P[i]; M.append(m)
    return M
if __name__ == '__main__':
    import time; c = time.time(); lip = (147.6, 13.2, 10.4); a, h = swing(lip, 12.17, 108); e = a[:, -1]-a[:, 0]; print('free: %.1f s, swing fore-aft %.1f..%.1f deg, sideways %.1f..%.1f deg' % (time.time()-c, *np.degrees(np.arctan2(e[:, 0], -e[:, 2]))[[0, -1]], *np.degrees(np.arctan2(e[:, 1], -e[:, 2]))[[0, -1]]))
    assert abs(np.linalg.norm(np.diff(a, axis=1), axis=2)-np.r_[np.full(N, PITCH), LEN]).max() < .02 and abs(np.linalg.norm(gravity(lip, 3.))-9.81) < 3; print('hull half breadth', round(half(147, 8), 2), round(L.half(1, 145.5, 8)[1], 2))
