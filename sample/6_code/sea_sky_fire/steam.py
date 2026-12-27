"""Catapult steam: where it leaks, when it bursts, what the jet blast does to it. Writes the emitter file for fluid.glsl and reads the result.
python 6_code/sea_sky_fire/steam.py <outdir> [cell size]      seconds count from the moment catapult 2 fires"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import on_card          # HERE: the project folder
import sys, os, math
import numpy as np

import layout as L
A, B = L.CATS[1]; D = math.dist(A, B); UX, UY = (A[0]-B[0])/D, (A[1]-B[1])/D; Z = L.DZ
ACC, STROKE = 34., 92.; TE = math.sqrt(2*STROKE/ACC); VE = ACC*TE; T0, T1, WARM = -8., 10.5, 3.
LO, HI = (49., -8., Z), (171., 19., Z+13.)
at = lambda s, t=0.: (B[0]+UX*s-UY*t, B[1]+UY*s+UX*t)
def stroke(t): return (0., 0.) if t <= 0 else (.5*ACC*t*t, ACC*t) if t < TE else (STROKE+VE*(t-TE)+4*(t-TE)**2, VE+8*(t-TE))
def wob(k, t): return .5+.5*math.sin(t*(.9+.37*(k*7 % 5))+k*2.4)*math.sin(t*.53+k*1.7)
def emitters(t):
    """capsules: start, end, radius, steam per second, heat per second, velocity, how hard the velocity is imposed"""
    E = []; P = lambda s, z, o=0.: (*at(s, o), Z+z); add = lambda a, b, r, d, h, v, k: E.append((*a, *b, r, d, h, *v, k)); s0, v0 = stroke(t)
    for k in range(0, 93, 3):
        ps = math.sqrt(2*(k+1.5)/ACC); age = t-ps; d = 1.3*wob(k, t)**3*(6. if k % 9 == 0 else .5); up = 1.7
        if age > 0: q = 105*math.exp(-age/.42)+11*math.exp(-age/1.5); add(P(k, .45), P(k+3, .45), .52, q, min(.12*q, 3.), (-2., 1.6*math.sin(k*1.9+t*2), 1.2+6.5*math.exp(-age/.38)), 11)                          # the slot blows off behind the shuttle
        if d > .02: add(P(k, .16), P(k+3, .16), .26, d, min(.35*d, 3.5), (-1., .5*math.sin(k+t), up), 7)
    if t < .1: [add(P(q, .2, o), P(q+1.6, .2, o), .30, 16*wob(i+40, t*1.7)+2.5, 3., (-1.5, 1.1*math.copysign(1, o), 1.6), 6) for i, (q, o) in enumerate(((-1.5, .3), (.8, -.3), (3.2, .25)))]
    if TE < t < TE+1.1: add(P(91., .6), P(94.5, .6), 1.0, 190*math.exp(-(t-TE)/.4), 5., (5., 0., 9.), 14)       # water brake
    if t > -6 and s0 < 260:                                                                                           # exhaust of both engines
        n = s0-4.84-7.6; hot = min(1, (t+6)/1.5); far = min(7.5+s0*.5, 22.); w = 1 if n < 100 else 0
        for o in (-.55, .55): add((*at(n, o), Z+1.95+(0 if s0 < STROKE else 9)), (*at(n-far, o), Z+1.75+(0 if s0 < STROKE else 9)), .62, .05*hot*w, 26*hot*w, (-62*UX*hot, -62*UY*hot, 0.), 34*w)
    return E
def write(path, dx):
    n = [int(round((b-a)/dx)) for a, b in zip(LO, HI)]; (x, y), h = L.jbd_frames()[1]; w, l = L.JBDW[1], 4.2; p = math.radians(48); f = open(path, 'w'); f.write('b %f %f %f %f %f %f %f %f\n' % (x-math.cos(p)*l/2*math.cos(h), y-math.cos(p)*l/2*math.sin(h), Z+math.sin(p)*l/2, l/2, w/2, max(.14, dx*.7), p, h))
    for k in range(int(-WARM*24), int((T1-T0)*24)):
        t = T0+k/24; f.write('frame %d %d\n' % (max(k, 0), k >= 0)); [f.write('e '+' '.join('%.4f' % q for q in e)+'\n') for e in emitters(t)]
    f.close(); return n
def load(folder, t):
    """density grid (1/m) at a time, blended between two frames"""
    n = [int(q) for q in open(folder+'/grid.txt').read().split()[:3]]; k = min(max((t-T0)*24, 0), (T1-T0)*24-1.001); i = int(k); g = lambda j: (np.fromfile('%s/d%04d.u8' % (folder, j), np.uint8).reshape(n).astype(np.float32)/255)**2*12
    return g(i) if k-i < .02 else g(i)*(1-k+i)+g(i+1)*(k-i)
NOISE = []
def billow(H, t):
    """turbulence finer than the solver's cells: pushes the steam about by up to a metre, so no front stays flat, and frays its thin edges. Drifts aft with the wind, rises and changes shape as it goes"""
    if not NOISE:
        r = np.random.default_rng(4); k = np.sqrt(sum(q*q for q in np.meshgrid(np.fft.fftfreq(H.shape[0]), np.fft.fftfreq(H.shape[1]), np.fft.rfftfreq(H.shape[2]), indexing='ij')))
        for c in (11., 4.): g = np.fft.irfftn(np.fft.rfftn(r.standard_normal(H.shape).astype(np.float32))*np.exp(-.5*((k-1/c)/(.45/c))**2), s=H.shape).astype(np.float32); NOISE.append(g/g.std())          # bumps of 2.2 m and 80 cm
    top = min(H.shape[2], int(np.nonzero(H.max((0, 1)) > .004)[0].max(initial=0))+7); H = H[..., :top]; n = H.shape; roll = lambda g, *o: np.roll(g, tuple(int(round(q)) for q in o), (0, 1, 2))[..., :top]
    def turb(c, o, v): w = t*v; return roll(NOISE[c], o-45*t, o, 9*t)*np.float32(math.cos(w))+roll(NOISE[c], 300+o-45*t, 60+o, 30+9*t)*np.float32(math.sin(w))
    z = np.arange(top, dtype=np.float32); lift = np.clip((z-1)/6, 0, 1); i, j, k = np.ogrid[:n[0], :n[1], :top]; f = [np.clip(q+lift*(a*turb(0, o, 3.)+b*turb(1, o, 7.)), 0, m-1.001) for q, o, a, b, m in ((i, 0, 3.6, 1.2, n[0]), (j, 90, 1.6, .7, n[1]), (k, 180, 1.5, .7, top))]
    I = [q.astype(np.int32) for q in f]; u = [q-p for q, p in zip(f, I)]; at_ = (I[0]*n[1]+I[1])*top+I[2]; h = H.ravel(); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): out = out+h[at_+(a*n[1]+b)*top+c]*(u[0] if a else 1-u[0])*(u[1] if b else 1-u[1])*(u[2] if c else 1-u[2])
    e = np.clip(.62+.38*turb(1, 40, 5.)+out*.35, 0, 1.25); G = np.zeros((*n[:2], NOISE[0].shape[2]), np.float32); G[..., :top] = out*e; return G
if __name__ == '__main__':
    out = sys.argv[1]; dx = float(sys.argv[2]) if len(sys.argv) > 2 else .22; os.makedirs(out, exist_ok=True); n = write(out+'/emit.txt', dx); open(out+'/grid.txt', 'w').write('%d %d %d %f %f %f %f\n' % (*n, dx, *LO)); print(n, 'cells', n[0]*n[1]*n[2], flush=True)
    on_card('fluid', *n, dx, *LO, 16, out+'/emit.txt', out, 2)
