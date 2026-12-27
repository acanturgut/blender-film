"""The weather over the island as numbers, shared by the sky, the rain, the lamps and the sound: how big the hole in the clouds is, how hard it rains, when lightning strikes; and the table of mountain shadows for the storm in clouds.glsl.
<python> 6_code/sea_sky_fire/stormy.py          -> writes 8_work/simulations/sky/shade.f32, prints the weather"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import on_card          # HERE: the project folder
import sys, os, math, numpy as np

import mission as X
from mission import ss, W
TURN = math.radians(120-21.8); R3 = np.array([[math.cos(TURN), -math.sin(TURN), 0], [math.sin(TURN), math.cos(TURN), 0], [0, 0, 1]])          # island to sky
SU = np.array([math.cos(math.radians(21.8)), math.sin(math.radians(21.8))])
def al(p): return float(np.dot(np.asarray(p)[:2]-[X.TX, 0], SU))
# second of the mission, place (metres along the sun's direction and across it, height), strength, forked bolt or only light in the clouds
IR = (4.695, 5.86)          # mission seconds in which the picture comes from the pilot's infrared eye: no haze, warm things glow
def infra(m): return float(ss(143/24, 137/24, m))*(m > IR[0])          # how much of the picture is the infrared eye's; at the end it melts into the real view, haze and all
BOLTS = [(18.05, (300, 900, 980), .8, 0), (21.45, (1800, -1700, 900), 1., 1), (24.35, (-2700, 1600, 950), .9, 1), (26.85, (900, -300, 950), 1., 1), (30.35, (1480, -1260, 950), 1., 1), (33.15, (1700, -1450, 900), .8, 1), (36.02, (2300, 700, 950), .5, 0)]
def flash(m):
    """light of a stroke at second m: three quick blinks and a short afterglow -> (number, strength 0..1)"""
    best = (-1, 0.)
    for i, (t, _, k, _) in enumerate(BOLTS):
        a = m-t; v = 0. if a < 0 or a > .75 else max(math.exp(-a/.045), .55*math.exp(-abs(a-.13)/.03), .8*math.exp(-max(a-.21, 0)/.10)*(a >= .20))
        if v*k > best[1]: best = (i, v*k)
    return best
def bolt_at(i): a, c, z = BOLTS[i][1]; n = np.array([-SU[1], SU[0]]); return np.array([*(np.array([X.TX, 0])+SU*a+n*c), z])
def bolt(i):
    """one forked stroke as short straight pieces: start, end, thickness"""
    r = np.random.default_rng(100+i); o = []; top = bolt_at(i); top[2] = 740.
    def way(a, b, rough):
        P = [a, b]
        for _ in range(6): P = sum(([p, (p+q)/2+r.normal(0, 1, 3)*np.linalg.norm(q-p)*rough] for p, q in zip(P, P[1:])), [])+[P[-1]]
        return np.array(P)
    foot = top+[r.normal(0, 130), r.normal(0, 130), 0]; foot[2] = 40.; M = way(top, foot, .105); o.append((M[:-1], M[1:], np.full(len(M)-1, 1.)))
    for k in r.choice(np.arange(6, 48), 7, False): L = r.uniform(90, 330); d = M[min(k+5, len(M)-1)]-M[k]; d = d/np.linalg.norm(d)+r.normal(0, .55, 3); q = way(M[k], M[k]+d/np.linalg.norm(d)*L, .12); q = q[:max(3, int(len(q)*r.uniform(.5, 1)))]; o.append((q[:-1], q[1:], np.linspace(.5, .12, len(q)-1)))
    return tuple(np.concatenate(z) for z in zip(*o))
def hole(m): return 760*float(ss(37.45, 40.3, m))**.8          # the blast wave tears the clouds open
def rain(m): return float(ss(16.8, 21.4, m)*ss(42.0, 38.2, m))          # strength of the curtains and of the drops round the camera
def wet(m): return float(ss(16.8, 19., m))
def hard(x, y):
    """places with concrete or tar, where drops splash and puddles stand"""
    global _P
    if _P is None:
        t = open(HERE+'/6_code/island_base/yard.py').read(); g = dict(GUNS=[(X.GUN[0]-X.TX, X.GUN[1]), (X.GUN[0]-X.TX+40, X.GUN[1]+215), (X.GUN[0]-X.TX-10, X.GUN[1]-70)]); a = t[t.index('ROADS = ['):t.index('HOUSES = [')]          # the same list from which the base is built
        exec(a, g); _P = [q for q in g['ROADS'] if q[6]]
    x, y = np.asarray(x, float)-X.TX, np.asarray(y, float); ok = np.zeros(x.shape, bool)
    for _, a, b, l, w, r, _ in _P: c, q = math.cos(math.radians(r)), math.sin(math.radians(r)); u, v = (x-a)*c+(y-b)*q, -(x-a)*q+(y-b)*c; ok |= (np.abs(u) < l/2) & (np.abs(v) < w/2)
    return ok
_P = None
def breaks():
    """where the sun finds a way through the storm: soft patches on land and sea, drawn long by the low sun; same places as the shadow maps of bake(), upside down"""
    r = np.random.default_rng(12); n = 1200; f = np.fft.fft2(r.normal(size=(n, n))); ky, kx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing='ij'); a = math.radians(120); u, v = kx*math.cos(a)+ky*math.sin(a), -kx*math.sin(a)+ky*math.cos(a); g = np.fft.ifft2(f*np.exp(-2*math.pi**2*((u*30)**2+(v*13)**2))).real; g /= g.std(); q = np.fft.ifft2(f*np.exp(-2*math.pi**2*((u*7)**2+(v*4)**2))).real; g += .30*q/q.std(); return ss(.22, .95, g)*.92
def fire(m):
    """power of the fire over the whole base, like the lamps of isle.py"""
    import blaze; n = int(round(m*24)); s = 0
    for k, (n0, n1) in blaze.NAMES.items():
        if n0 <= n < n1 and k in ('hit', 'pillar'): L = lights(k); s += L[L[:, 0] == n, 4].sum()
    return s*3.2*.66
_L = {}
def lights(k):
    if k not in _L: p = '%s/8_work/simulations/fire/%s/lights.txt' % (HERE, k); _L[k] = np.loadtxt(p, ndmin=2) if os.path.exists(p) else np.zeros((0, 5))
    return _L[k]
def values(m):
    """what the storm in clouds.glsl wants to know behind the camera: hole, gorge sun, fire, flash place, flash power, rain"""
    i, f = flash(m); p = R3@(bolt_at(i)-[X.TX, 0, 0]) if i >= 0 else (0, 0, 0); return (hole(m), float(ss(8.2, 10., m)*ss(17.6, 16.2, m)), fire(m)/.034, *p, 7.5e8*f, max(rain(m), .55*float(ss(4, 9, m)*ss(43.5, 42, m))))
def shade():
    """height under which a place lies in the shadow of the mountains, for the true sun and the gorge sun"""
    G = X.ground(); c = 20.; x, y = np.arange(-1500, 8000, c), np.arange(-4400, 4400, c); A, B = np.meshgrid(x, y); H = X.height(G, A.ravel(), B.ravel()).reshape(A.shape); H = np.where((A < G[0][0]) | (A > G[0][-1]) | (np.abs(B) > G[1][-1]), -9, H); out = [np.array([len(x), len(y), x[0]-c/2, y[0]-c/2, c], np.float32)]
    for el, az in ((14.5, 21.8), (58., 38.)):
        S = np.full(H.shape, -99.); ca, sa, tn = math.cos(math.radians(az)), math.sin(math.radians(az)), math.tan(math.radians(el))
        for t in np.arange(c, H.max()/tn+c, c): i, j = np.clip((A+ca*t-x[0])/c, 0, len(x)-1.01), np.clip((B+sa*t-y[0])/c, 0, len(y)-1.01); a, b = i.astype(int), j.astype(int); u, v = i-a, j-b; h = (H[b, a]*(1-u)+H[b, a+1]*u)*(1-v)+(H[b+1, a]*(1-u)+H[b+1, a+1]*u)*v; np.maximum(S, h-tn*t, out=S)
        out.append(S.astype(np.float32).ravel())
    np.concatenate(out).tofile(HERE+'/8_work/simulations/sky/shade.f32'); return S.shape
ENV = dict(under=(0, (0, 0, 75)), mid=(0, tuple(R3@[-1615*SU[0], -1615*SU[1], 0]+[0, 0, 320])), open=(760, (0, 0, 75)), over=(760, tuple(R3@[700*SU[0], 700*SU[1], 0]+[0, 0, 1560])))          # name: size of the hole, place: the sky that lights the scenes
def bake():
    """sky pictures for the light in Blender and the shadow of the clouds on land and sea -> 8_work/simulations/sky/env"""
    o = HERE+'/8_work/simulations/sky/env'; os.makedirs(o, exist_ok=True); sky, par, sh = (HERE+'/8_work/simulations/sky/'+q for q in ('sky.f32', 'params.txt', 'shade.f32'))
    for k, (h, p) in ENV.items(): print(k); on_card('clouds', 'storm', 'pano', 2048, 1024, sky, par, '%s/%s.f32' % (o, k), h, sh, *('%.1f' % q for q in p))
    for k, h in (('shut', 0), ('torn', 760)): print(k); on_card('clouds', 'storm', 'shadow', 1200, 12000, sky, par, '%s/%s.f32' % (o, k), h, sh)
if __name__ == '__main__':
    if 'bake' in sys.argv: bake(); sys.exit()
    print(shade()); print('  m  hole gorge   fire  flash rain')
    for m in (5, 12, 17, 18.1, 21.6, 24.4, 27, 30.4, 33.2, 36.5, 37, 38, 39, 40, 41, 43): v = values(m); print('%5.1f %5.0f %4.2f %9.0f %8.2g %4.2f' % (m, v[0], v[1], v[2], v[6], v[7]))
    i, f = flash(18.06); assert i == 0 and .5 < f <= .8 and flash(20)[1] == 0 and hole(36) == 0 and abs(hole(41)-760) < 1; print('ok')
