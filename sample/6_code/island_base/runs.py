"""River beds with their side arms, the dirt road from the gate through the valley and foot paths, as a map with one point a metre. isle.py paints the ground with it, digs the beds and lets bushes grow along them.
python 6_code/island_base/runs.py <picture>  draws the map"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, os, math, numpy as np
import mission as X
from mission import ss, unit, TX
X0, X1, Y0, Y1 = 1750, 6150, -760, 760
def curve(P, step=2.):
    """smooth line through the points, one place every step metres"""
    P = np.array(P, float); Q = np.r_[[2*P[0]-P[1]], P, [2*P[-1]-P[-2]]]; o = []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): n = max(2, int(math.dist(b, c)/step)); t = np.linspace(0, 1, n, False)[:, None]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.concatenate(o+[P[-1:]])
def lines(land):
    """main bed where the valley is lowest, side arms down the slopes into it, road, paths -> [(kind, points, half width)]"""
    r = np.random.default_rng(12); xs = np.arange(1960, 6150, 90.); ys = np.arange(-430, 431, 10.); h = np.array([land(np.full_like(ys, x), ys) for x in xs]); h[(xs > 3880) & (xs < 4900)] += 60*(ys > -292)+0*ys; C, B = h[0].copy(), []
    for k in range(1, len(xs)): q = C[None]+((ys[:, None]-ys[None])/90)**2*9; b = q.argmin(1); B.append(b); C = q.min(1)+h[k]
    j = [int(C.argmin())]; [j.append(int(b[j[-1]])) for b in reversed(B)]; y = ys[j[::-1]]+34*np.sin(xs/171)+17*np.sin(xs/67+1); y = np.where((xs > 3880) & (xs < 4900), np.minimum(y, -286), y); M = curve(np.c_[xs, y]); L = [('bed', M, 9+5*np.sin(np.arange(len(M))*.011)+3*np.sin(np.arange(len(M))*.043))]
    for i in range(26):
        x = 2050+4000*r.random(); s = 1 if i % 2 else -1; p = np.array([x, s*r.uniform(430, 720)]); v = np.array([0, -s*1.]); P = [p]
        for _ in range(260):
            e = 14.; g = np.array([float(np.ravel(land(np.array([p[0]+e]), np.array([p[1]])))[0]-np.ravel(land(np.array([p[0]-e]), np.array([p[1]])))[0]), float(np.ravel(land(np.array([p[0]]), np.array([p[1]+e])))[0]-np.ravel(land(np.array([p[0]]), np.array([p[1]-e])))[0])])/(2*e); d = M-p; k = np.hypot(*d.T).argmin(); t = unit(d[k]+[60, 0]); q = min(1, np.hypot(*g)/.10); a = math.sin(len(P)*.31+i)*.55; f = unit(unit(-g)*q+t*(1.05-q)+np.array([-v[1], v[0]])*a); v = unit(v*.55+f*.45); p = p+v*7; P.append(p); o = np.hypot(*(np.array(P[:-14] or [[1e9, 1e9]])-p).T)          # who runs in a circle has reached a hollow: the water ends there
            if o.min() < 13: P = P[:int(o.argmin())+1]; break
            if np.hypot(*(M[k]-p)) < 9 or (abs(p[0]-TX+60) < 395 and -262 < p[1] < 262): break
        len(P) > 22 and L.append(('bed', curve(P[::3]), np.linspace(1.4, 4.6, len(curve(P[::3])))))
    L.append(('road', curve([(4100, -45), (3990, -36), (3860, 6), (3700, 34), (3520, 118), (3330, 126), (3120, 58), (2930, 92), (2740, 176), (2560, 150), (2380, 92), (2200, 148), (2010, 170)]), 2.9)); L.append(('road', curve([(3860, 6), (3790, -60), (3770, -150), (3700, -222), (3560, -280), (3380, -262), (3200, -330)]), 2.1)); L.append(('road', curve([(4735, 118), (4840, 150), (4960, 140), (5120, 190), (5300, 170), (5520, 240)]), 2.6)); return L
def draw(land):
    """-> map (y, x, 4): road, wheel tracks, bed, water; and metres to the nearest bed"""
    n, m = Y1-Y0, X1-X0; D = {k: np.full((n, m), 99., np.float32) for k in ('road', 'bed', 'free')}
    for kind, P, w in lines(land):
        for (x, y), q in zip(P, np.broadcast_to(w, len(P))):
            R = 26; i, j = int(y-Y0), int(x-X0); a, b, c, d = max(i-R, 0), min(i+R, n), max(j-R, 0), min(j+R, m)
            if a >= b or c >= d: continue
            u = np.hypot(np.arange(c, d)+X0+.5-x, (np.arange(a, b)+Y0+.5-y)[:, None]); np.minimum(D[kind][a:b, c:d], u if kind == 'road' else u/q, out=D[kind][a:b, c:d]); kind == 'bed' and np.minimum(D['free'][a:b, c:d], u-q, out=D['free'][a:b, c:d])
    road, b = D['road'], D['bed']; return np.stack([ss(3.4, 2.2, road), np.exp(-((road-1.0)/.55)**2), ss(1.12, .78, b), ss(.52, .36, b)], -1).astype(np.float32), D['free']
if __name__ == '__main__':
    import time; from PIL import Image; G = X.ground(); t = time.time(); f = lambda x, y: X.height(G, x, y); a, free = draw(f); print('%.1fs' % (time.time()-t), a.shape, 'share of bed', a[..., 2].mean().round(3)); x, y = np.meshgrid(np.arange(X0, X1)+.5, np.arange(Y0, Y1)+.5); h = f(x.ravel(), y.ravel()).reshape(x.shape); gy, gx = np.gradient(h); s = np.clip((-gx*.8-gy*.3+.5)/np.sqrt(1+gx*gx+gy*gy), 0, 1.4)/1.4; c = np.dstack([s*190+30]*3)
    for k, q in ((2, (215, 190, 140)), (3, (90, 70, 45)), (0, (235, 205, 160)), (1, (250, 230, 190))): c = c*(1-a[..., k:k+1])+np.array(q)*a[..., k:k+1]
    Image.fromarray(np.clip(c, 0, 255).astype('uint8')[::-1]).resize((1500, 507)).save(sys.argv[1]); assert a[..., 2].max() > .9 and a[..., 0].max() > .9; print('ok')
