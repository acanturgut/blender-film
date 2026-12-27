"""The building that is hit: its panels, how each of them breaks, when it lets go and where every piece flies. Pure numpy; the fire simulation and the picture share this wreck.
Metres round the foot of the building, seconds after the blast.   python 6_code/island_base/target.py -> checks it"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, numpy as np
BX, BY, BZ, FL = 23., 31., 17., 4.25; TOP = (7., 16.5, 11., 13., 8.); C0 = np.array([0., 0., 8.]); HOLE = 2.3          # half sizes, height, storey; block on the roof: centre, half sizes, height; the bomb goes off here; radius of its hole in the roof
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((np.asarray(x, float)-a)/(b-a), 0, 1))
def rnd(*k): return math.modf(abs(math.sin(sum((i+1.37)*q*(12.9898+31.7*i) for i, q in enumerate(k))+4.1)*43758.5453))[0]
def wob(p, s):
    """soft random vector field: neighbours break along the same crooked line"""
    p = np.asarray(p, float)/s; r = np.zeros_like(p)
    for o, a in ((1., 1.), (2.7, .5), (6.1, .28)): r += a*np.stack([np.sin(p@(np.array(k)*o)+f) for k, f in (((1.7, 2.3, 1.1), .3), ((2.9, -1.3, 1.9), 1.9), ((-1.1, 1.9, 2.7), 4.4))], -1)*np.stack([np.sin(p@(np.array(k)*o)+f) for k, f in (((-2.1, .9, 1.7), 2.), ((1.3, 2.7, -.9), .7), ((2.3, 1.1, -1.9), 5.1))], -1)
    return r
def panels():
    """(corner, along, up, outward, length, height, thickness, opening (a0 a1 b0 b1) or None, kind)"""
    P = []; X, Y, Z = np.eye(3); add = lambda *q: P.append(q)
    for k in range(4):
        h = FL+(1. if k == 3 else 0); win = lambda l: (1.0, l-1.0, 1.3, 2.95) if k else (1.7, l-1.7, 2.7, 3.35)
        for sx in (-1, 1):
            for j in range(12): l = 2*BY/12; gate = sx < 0 and k == 0 and j in (5, 6); add(np.array([sx*BX, -BY+j*l, k*FL]), Y, Z, X*sx, l, h, .35, ((.5, l, -.01, 3.9) if j == 5 else (0., l-.5, -.01, 3.9)) if gate else None if k == 0 and j in (1, 4, 7, 10) else win(l), 'wall')
        for sy in (-1, 1):
            for j in range(8): l = 2*BX/8; add(np.array([-BX+j*l, sy*BY, k*FL]), X, Z, Y*sy, l, h, .35, None if (j+k) % 4 == 3 else win(l), 'wall')
    for i in range(8):
        for j in range(12): add(np.array([-BX+i*2*BX/8, -BY+j*2*BY/12, BZ]), X, Y, Z, 2*BX/8, 2*BY/12, .40, None, 'roof')
    for k in range(1, 4):
        for i in range(4):
            for j in range(6): add(np.array([-BX+.4+i*(2*BX-.8)/4, -BY+.4+j*(2*BY-.8)/6, k*FL]), X, Y, Z, (2*BX-.8)/4, (2*BY-.8)/6, .28, None, 'floor')
    cx, cy, hx, hy, h = TOP
    for k in range(2):
        for s in (-1, 1):
            for j in range(5): l = 2*hy/5; add(np.array([cx+s*hx, cy-hy+j*l, BZ+k*4.]), Y, Z, X*s, l, 4.+.6*k, .30, (.35, l-.35, 1.05, 3.0) if k else (1.6, l-1.6, 1.6, 2.6), 'block')
            for j in range(4): l = 2*hx/4; add(np.array([cx-hx+j*l, cy+s*hy, BZ+k*4.]), X, Z, Y*s, l, 4.+.6*k, .30, (.35, l-.35, 1.05, 3.0) if k else None, 'block')
    for i in range(4):
        for j in range(5): add(np.array([cx-hx+i*2*hx/4, cy-hy+j*2*hy/5, BZ+h]), X, Y, Z, 2*hx/4, 2*hy/5, .35, None, 'blockroof')
    return P
def clip(q, n, c):
    """what of a polygon lies on the side n.x < c"""
    d = q@n-c; o = []
    for i in range(len(q)):
        j = (i+1) % len(q)
        if d[i] <= 0: o.append(q[i])
        if (d[i] <= 0) != (d[j] <= 0): o.append(q[i]+(q[j]-q[i])*(d[i]/(d[i]-d[j])))
    return np.array(o)
def loose(c, k): return .008+np.linalg.norm(np.asarray(c)-C0)/1500+.018*k          # the shock runs outwards; then concrete gives way
def wreck(seed=11):
    """every piece: rest corners, faces, where from, when loose, how fast"""
    r = np.random.default_rng(seed); V, F, M, I, C, S, N, T0, V0, W0, kind = [], [], [], [], [], [], [], [], [], [], []; n = 0
    jag = lambda p: 1.0+3.2*(.5+.5*math.sin(p[0]*.31+1.)*math.sin(p[1]*.23+p[0]*.17+2.))+2.2*(abs(p[0]) > 18)*(abs(p[1]) > 24)          # the stump that stays: higher at the corners
    def piece(q, o, a, b, u, th, kd, edge, k1):
        """a flat stone with crooked broken rims"""
        nonlocal n; m = len(q); A = []
        for i in range(m): j = (i+1) % m; k = max(1, int(np.linalg.norm(q[j]-q[i])/.55)); A += [q[i]+(q[j]-q[i])*s/k for s in range(k)]
        A = np.array(A); la, lb = edge; w = ss(0, .30, np.minimum.reduce([A[:, 0], la-A[:, 0], A[:, 1], lb-A[:, 1]]))[:, None]; R3 = o+A[:, :1]*a+A[:, 1:]*b; j = wob(R3, 1.1)*.16*w; R3 = R3+a*(j@a)[:, None]+b*(j@b)[:, None]; k = len(R3); mid = R3-u*th*.5+wob(R3+3, .5)*.05*w; v = np.concatenate([R3, mid, R3-u*th]); c = v.mean(0); i0 = sum(len(z) for z in V); i = np.arange(k); f = [tuple(i0+i), tuple(i0+2*k+i[::-1])]+[(i0+p+s*k, i0+p+(s+1)*k, i0+(p+1) % k+(s+1)*k, i0+(p+1) % k+s*k) for s in range(2) for p in range(k)]
        V.append(v); F.extend(f); M.extend([0, 1]+[2]*(2*k)); I.append(np.full(len(v), n)); C.append(c); size = 1.6 if kd == 'column' else math.sqrt(max(.05, (np.ptp(A[:, 0])*np.ptp(A[:, 1])))); S.append(size); N.append(np.array([1., 0, 0]) if kd == 'column' else u); kind.append(kd)
        d = c-C0+r.normal(0, 3.5, 3); d /= np.linalg.norm(d); up = {'roof': .55, 'blockroof': .55, 'block': .45, 'floor': .30}.get(kd, .26); d = d+np.array([0, 0, up+.25*r.random()]); d /= np.linalg.norm(d); sp = {'floor': 26, 'roof': 44, 'blockroof': 40, 'block': 40}.get(kd, 46)*(.45+.95*r.random()**1.3)*(1.25/max(size, .7))**.30; w = r.normal(size=3); w *= (1.2+5.5*r.random())/np.linalg.norm(w)/max(.6, size)**.6
        t = loose(o+a*la/2+b*lb/2, k1)+.012*r.random(); stay = (kd == 'wall' and c[2] < jag(c)) or (kd == 'floor' and c[2] < 5 and r.random() < .5)
        if kd == 'roof' and np.linalg.norm(c[:2]) < HOLE: t, sp, d = -.088, 9+8*r.random(), np.array([d[0]*.6, d[1]*.6, 1.])          # knocked in by the bomb itself
        T0.append(1e9 if stay else t); V0.append(d*sp); W0.append(w); n += 1
    for z, (o, a, b, u, la, lb, th, op, kd) in enumerate(panels()):
        k1 = rnd(z, 3.); parts = [(0, la, 0, lb)] if op is None else [(x0, x1, y0, y1) for x0, x1, y0, y1 in ((0, la, 0, op[2]), (0, la, op[3], lb), (0, op[0], max(0, op[2]), op[3]), (op[1], la, max(0, op[2]), op[3])) if x1-x0 > .05 and y1-y0 > .05]
        for x0, x1, y0, y1 in parts:
            w, h = x1-x0, y1-y0; k = max(1, int(round(w*h/{'wall': 2.6, 'floor': 14., 'roof': 6., 'block': 3.2, 'blockroof': 7.}[kd]+r.random()))); sd = np.c_[r.uniform(0, w, k), r.uniform(0, h, k)]+[x0, y0]
            if kd == 'roof' and np.linalg.norm(o[:2]+[la/2, lb/2]) < 6: k = 14; sd = np.c_[r.uniform(0, w, k), r.uniform(0, h, k)]
            for i in range(k):
                q = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
                for j in range(k):
                    if j != i and len(q) > 2: e = sd[j]-sd[i]; q = clip(q, e, e@(sd[i]+sd[j])/2)
                if len(q) > 2 and abs(np.sum(q[:, 0]*np.roll(q[:, 1], -1)-q[:, 1]*np.roll(q[:, 0], -1)))/2 > .02: piece(q, o, a, b, u, th, kd, (la, lb), k1)
    for sx, sy, L in [(s, None, 13) for s in (-1, 1)]+[(None, s, 9) for s in (-1, 1)]:          # columns behind the walls
        for j in range(L):
            for k in range(4):
                p = np.array([sx*(BX-.65), -BY+.65+(2*BY-1.3)*j/(L-1), k*FL]) if sx else np.array([-BX+.65+(2*BX-1.3)*j/(L-1), sy*(BY-.65), k*FL]); piece(np.array([(-.25, -.25), (.25, -.25), (.25, .25), (-.25, .25)]), p+[0, 0, FL], np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.]), FL, 'column', (0., 0.), rnd(j, k, 5.)+.4); T0[-1] = 1e9 if k == 0 and rnd(j, sx or 0, sy or 7) < .7 else T0[-1]
    return dict(V=np.concatenate(V), F=F, M=np.array(M), I=np.concatenate(I), C=np.array(C), S=np.array(S), N=np.array(N), T0=np.array(T0), V0=np.array(V0), W0=np.array(W0), kind=np.array(kind))
def turn(w, a):
    """matrices for turning round the axes w by the angles a"""
    w = w/np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9); c, s = np.cos(a), np.sin(a); x, y, z = w.T; o = 1-c; return np.stack([c+x*x*o, x*y*o-z*s, x*z*o+y*s, y*x*o+z*s, c+y*y*o, y*z*o-x*s, z*x*o-y*s, z*y*o+x*s, c+z*z*o], 1).reshape(-1, 3, 3)
class Flight:
    """where all pieces are at any moment: thrown out, slowed by the air, falling, bouncing, coming to rest flat on the ground"""
    HZ, A, B = 96, -.15, 11.
    def __init__(s, w, drag=.16):
        n = len(w['C']); K = int((s.B-s.A)*s.HZ)+1; p, v, R, om = w['C'].copy(), np.zeros((n, 3)), np.tile(np.eye(3), (n, 1, 1)), w['W0'].copy(); s.w = w; s.P, s.R = np.empty((K, n, 3), np.float32), np.empty((K, n, 3, 3), np.float32); dt = 1/s.HZ; low = np.minimum(w['S']*.32, .9); hit = np.zeros(n); k = drag*(1.6/np.maximum(w['S'], .5))**.5; out = np.zeros(n, bool)
        for i in range(K):
            t = s.A+i*dt; s.P[i], s.R[i] = p, R; new = (w['T0'] <= t+dt) & ~out; f = np.where(new, np.clip((t+dt-w['T0'])/dt, 0, 1), 1.)[:, None]*dt; out |= new; v[new] = w['V0'][new]; on = out[:, None]; v = np.where(on, v-(k[:, None]*v*(1+np.linalg.norm(v, axis=1, keepdims=True)/60)+[0, 0, 9.81])*f, v); p = np.where(on, p+v*f, p); R = np.where(on[..., None], turn(om, np.linalg.norm(om, axis=1)*f[:, 0])@R, R)
            g = out & (p[:, 2] < low) & (v[:, 2] < 0)
            if g.any(): p[g, 2] = low[g]; v[g, 2] *= -.28; v[g, :2] *= .62; om[g] *= .55; hit[g] += 1
            q = hit > 0          # it tips over until it lies flat
            if q.any(): low[q] += (np.minimum(.18, w['S'][q]*.2)-low[q])*.10; z = np.einsum('nij,nj->ni', R[q], w['N'][q]); e = np.where(z[:, 2:] < 0, -1., 1.)*[0, 0, 1.]; ax = np.cross(z, e); R[q] = turn(ax+1e-9, np.arcsin(np.clip(np.linalg.norm(ax, axis=1), 0, 1))*.10)@R[q]; om[q] *= .90
            if i % 48 == 0: u, _, vt = np.linalg.svd(R); R = u@vt
    def at(s, t):
        x = min(max((t-s.A)*s.HZ, 0), len(s.P)-1.001); i = int(x); a = x-i; P = s.P[i]*(1-a)+s.P[i+1]*a; R = s.R[i]*(1-a)+s.R[i+1]*a; return P, R
    def corners(s, t): P, R = s.at(t); w = s.w; i = w['I']; return P[i]+np.einsum('nij,nj->ni', R[i], w['V']-w['C'][i])
def solids():
    """the walls as the gas feels them: boxes with the moment they give way"""
    o = []
    for z, (c, a, b, u, la, lb, th, op, kd) in enumerate(panels()):
        if kd == 'floor': continue
        t = loose(c+a*la/2+b*lb/2, rnd(z, 3.))+.006; parts = [(0, la, 0, lb)] if op is None else [(0, la, 0, op[2]), (0, la, op[3], lb), (0, op[0], max(0, op[2]), op[3]), (op[1], la, max(0, op[2]), op[3])]
        if kd == 'roof' and np.linalg.norm((c+a*la/2+b*lb/2)[:2]) < 5: continue
        for x0, x1, y0, y1 in parts:
            if x1-x0 > .05 and y1-y0 > .05: p, q = c+a*x0+b*y0-u*.75, c+a*x1+b*y1+u*.25; lo, hi = np.minimum(p, q), np.maximum(p, q); o.append((lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], t))
    return o
if __name__ == '__main__':
    import time; t = time.time(); w = wreck(); f = Flight(w); n = len(w['C']); a, b = f.corners(0.), f.corners(9.); s = w['T0'] < 1e8; print('%d pieces, %d corners, %d stay; loose between %.3f and %.3f s; %.0f s' % (n, len(w['V']), (~s).sum(), w['T0'][(w['T0'] > 0) & s].min(), w['T0'][s].max(), time.time()-t)); P = f.at(9.)[0]; d = np.linalg.norm(P[:, :2], axis=1); print('they land %.0f m away on average, the farthest %.0f m; highest point %.0f m' % (d[s].mean(), d.max(), f.P[..., 2].max()))
    assert np.abs(a-w['V'])[~np.isin(w['I'], np.nonzero(w['T0'] < 0)[0])].max() < .01 and b[:, 2].min() > -1.5 and np.abs(b[~s[w['I']]]-w['V'][~s[w['I']]]).max() < 1e-3 and np.abs(np.linalg.det(f.R[::60])-1).max() < .05
