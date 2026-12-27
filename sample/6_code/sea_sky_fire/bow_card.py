"""Bow wave: feeds bow.glsl. Started by bow_waves.py:   bow hull.f32 outdir dx warmup seconds motion.f32 seed
motion: swell at the inflow, height and slope of the bow, 96 readings a second. -> s%04d.f32 (every column: height, air, two speeds) and w%04d.f32 (drops and white water, 17 numbers each); the last line META tells size and place of the grid"""
import time, struct, math, numpy as np
from card import Card, stock, fetch, wait, save
F4 = np.float32; R = np.random.default_rng(9); rnd = lambda n: R.random(n); ROW = 65536
def main(a):
    out, dx, warm, secs, seed = a[1], *map(float, a[2:5]), float(a[6]); table, mv = np.fromfile(a[0], F4).reshape(313, 129), np.fromfile(a[5], F4).reshape(-1, 3).astype(float)
    x0, x1, y1, zb, z1, sp, C = 102., 176., 34., -7., 19., dx/2, 75.; whole = lambda x: int(x+1e-4); n = whole((x1-x0)/dx)+7, whole(y1/dx)+7, whole((z1-zb)/dx)+6; lo = x0-3*dx, -3*dx, zb-2*dx; cap = int((x1-x0)*y1*(-zb+2.6)/sp**3*1.15); ny, nz = whole(y1/sp), whole((-zb+3.4)/sp); steps = math.ceil(1/24/(.42*dx/(C+20))); dt = 1/24/steps
    def ship(t, k): q = max(0, min(len(mv)-1.01, t*96)); i = int(q); return mv[i, k]*(1-q+i)+mv[i+1, k]*(q-i)
    def level(y, t): s = np.sin; return ship(t, 0)+.30*s(t*1.67+1.3-.05*y+seed)+.16*s(t*5.1+.42*y+2*seed)+.12*s(t*8.3-.77*y+1+3*seed)+.08*s(t*13.7+1.3*y+5*seed)          # the bow meets swell after swell, with chop on top
    def u(t): e = 1/48; w = t+e if t < e else 2*e; v = lambda k: (ship(t+e, k)-ship(max(0, t-e), k))/w; return struct.pack('4f4i11f2i9f', *lo, 0, *n, 0, dx, 1/dx, dt, 8, C*C, 15, t, 7, 88, -13, .25, 313, 129, y1, x1-3*dx, x0, ship(t, 1), ship(t, 2), v(1), v(2), ship(t, 0), v(0))
    Y, Z = (q.ravel() for q in np.meshgrid((np.arange(ny)+.5)*sp, zb+(np.arange(nz)+.5)*sp, indexing='ij'))
    def layer(x, t):
        """one sheet of new water at the front, where there is no hull"""
        i, j = max(0, min(311, int((x-88)/.25))), ((Z-ship(t, 1)-ship(t, 2)*(x-150)+13)/.25).astype(int).clip(0, 127); ok = (Z <= level(Y, t)) & (Y >= table[i, j]+.3*sp); y, z = Y[ok], Z[ok]; r = (rnd(3*len(y)).reshape(-1, 3)-.5)*sp*.5; return np.stack([x+r[:, 0], np.maximum(.02, y+r[:, 1]), z+r[:, 2], 0*y], 1).astype(F4)
    front, L = x0+sp, []
    while front < x1: L.append(layer(front, -(x1-front)/15)); front += sp
    front -= sp; L = np.concatenate(L)[:cap]; used = len(L); p = np.full((cap, 4), -1e6, F4); p[:used] = L; w = np.zeros((cap, 4), F4); w[:] = -15, 0, 0, 8; X, W, A, B, E = stock(p), stock(w), *(stock(cap*4) for _ in range(3)); del p, w, L
    most, spare = 600000, 1 << 20; cells = n[0]*n[1]*n[2]; G, H, S, Q, O, D = stock(cells*4, np.int32), stock(table), stock(n[0]*n[1]*4), stock(n[0]*n[1]*2, np.int32), stock(1+most*18, np.int32), stock(1+spare, np.int32); c = Card('bow', X=X, W=W, A=A, B=B, E=E, G=G, H=H, S=S, Q=Q, O=O, D=D); rows = lambda k: (ROW, (k+ROW-1)//ROW); box = n[::-1]; none = np.zeros(1, np.int32)
    frames = int((warm+secs)*24); print('grid %dx%dx%d, %d particles, %d steps a frame' % (*n, used, steps), flush=True); clock = time.time(); t = 0.; free = np.arange(cap-1, used-1, -1)
    for f in range(frames):
        new = []
        for k in range(steps):
            q = u(t); t += dt; c('empty', box, u=q); c('give', rows(cap), u=q, count=cap); c('grid', box, u=q); c('take', rows(cap), u=q, count=cap); wait(); front -= 15*dt
            if k % 6 == 5 or k == steps-1:
                while front+sp < x1: front += sp; new.append(layer(front, t))
                P = np.concatenate(new)[:len(free)] if new else []; k = len(P); new = []
                if k: c('pour', rows(k), P=stock(P), slot=stock(free[-k:].astype(np.int32)), count=k); wait(); free = free[:-k]
        D.update(np.zeros(1+spare, np.int32)); c('dead', rows(cap), count=cap, most=spare); d = fetch(D, np.int32); free = np.sort(d[1:1+min(int(d[0]), spare)]); fr = f-int(warm*24)
        if f % 12 == 0: print('frame %d  %.0fs  water %d' % (fr, time.time()-clock, cap-d[0]), flush=True)
        if fr < 0: continue
        O.clear_to_zero(); c('top', n[:2], u=q); c('look', rows(cap), u=q, count=cap, most=most); s = fetch(S)[:n[0]*n[1]*4].reshape(-1, 4).copy(); air = fetch(Q, np.int32)[:n[0]*n[1]*2].reshape(-1, 2); s[:, 1] = air[:, 0]/4096/np.maximum(4, air[:, 1]); o = fetch(O, np.int32); m = min(int(o[0]), most); o = o[1:1+m*18].reshape(-1, 18); o = o[np.argsort(o[:, 0])]
        if m == most: print('more than %d drops in picture %d: the rest is left out' % (most, fr), flush=True)
        save('%s/s%04d.f32' % (out, fr), s); save('%s/w%04d.f32' % (out, fr), o[:, 1:].copy())
    print('META %d %d %f %f %f' % (n[0], n[1], lo[0], lo[1], dx), flush=True)
