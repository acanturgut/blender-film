"""The strike mission that follows the deck film: clock, island, flight paths, weapons and camera. Pure numpy, no Blender: the box version (boxes.py) and later the real pictures use the same numbers.
python 6_code/scenes/mission.py <folder>  ->  checks itself (loads, speeds, clearances, camera jumps) and draws the maps.
m = seconds of film since the mission began (42.0 s of the whole film), w = seconds of the world: slower than m where the picture is in slow motion.
x = the way in, y = to the left, z = up, metres; the gorge opens to the sea at x = 0."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, sys, numpy as np
FPS, LEN, HZ, G = 24, 54., 240, 9.81; UP = np.array([0., 0., 1.])
def ss(a, b, x): q = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return q*q*(3-2*q)
def s5(a, b, x): q = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return q**3*(10-15*q+6*q*q)
def unit(v): v = np.asarray(v, float); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def blur(a, s):
    """gaussian over time, s seconds; the ends run on in a straight line"""
    k = int(4*s*HZ); g = np.exp(-.5*(np.arange(-k, k+1)/(s*HZ))**2); g /= g.sum(); a = np.asarray(a, float); b = a.reshape(len(a), -1); i = np.arange(k, 0, -1)[:, None]; p = np.concatenate([b[0]-(b[1]-b[0])*i, b, b[-1]+(b[-1]-b[-2])*i[::-1]]); return np.stack([np.convolve(p[:, j], g, 'valid') for j in range(b.shape[1])], 1).reshape(a.shape)

# ------------------------------------------------------------------ scenes and clock. One bar of the song = 1.5 s
SCENES = [(12, 0., 'CHASE', 'the camera catches the jets, up into the cloud'), (13, 3., 'TARGET', 'cockpit, the target locked on the screen'), (14, 6., 'ROLL IN', 'upside down and down to the sea'), (15, 10.5, 'THE GORGE', 'wing tips next to the rock'), (16, 16.5, 'OVER THE TOP', 'straight up the wall, weightless over the summit'),
          (17, 21., 'THEY SEE US', 'the base wakes up, missile away'), (18, 24., 'MISSILES', 'flares, barrel roll around the missile'), (19, 30., 'LOCK AND DROP', 'last dive, bomb away'), (20, 33., 'BOMB RIDE', 'the camera falls with the bomb'), (21, 36., 'IMPACT', 'silence, then everything at once'), (22, 40.5, 'VICTORY', 'out of the smoke, rolls into the sun'), (23, 46.5, 'HOME', 'the hook catches the wire'), (24, 51., 'BLACK', 'guitars and sea ring out')]
DROP, HIT, BLAST, SHOT1, SHOT2, SWAP, DECK, TRAP = 32.25, 36.0, 36.4, 23.0, 25.6, 2.62, 46.62, 49.1          # film seconds: bomb leaves, goes through the roof, blows up, missiles 1 and 2 fired, ship's world -> island (in the cloud), island -> ship (in the sun), wire
SLOW = ((19.1, 20.2, .55), (27.55, 28.65, .30), (35.35, 36.6, .22))
_M = np.arange(0, LEN+3, 1/HZ); _R = 1-sum((1-r)*ss(a, a+.25, _M)*(1-ss(b-.25, b, _M)) for a, b, r in SLOW); _W = np.r_[0., np.cumsum((_R[1:]+_R[:-1])/2)/HZ]
W = lambda m: np.interp(m, _M, _W); rate = lambda m: np.interp(m, _M, _R); T = np.arange(0, _W[-1], 1/HZ)

# ------------------------------------------------------------------ curves
def spline(t, P, q):
    """natural cubic spline: speed and turn rate never jump"""
    t, P, q = np.asarray(t, float), np.asarray(P, float), np.asarray(q, float); n = len(t); h = np.diff(t); A = np.eye(n); b = np.zeros((n, P.shape[1]))
    for i in range(1, n-1): A[i, i-1:i+2] = h[i-1], 2*(h[i-1]+h[i]), h[i]; b[i] = 6*((P[i+1]-P[i])/h[i]-(P[i]-P[i-1])/h[i-1])
    S = np.linalg.solve(A, b); i = np.clip(np.searchsorted(t, q, 'right')-1, 0, n-2); H = h[i][:, None]; a, c = (t[i+1]-q)[:, None], (q-t[i])[:, None]; return S[i]*a**3/(6*H)+S[i+1]*c**3/(6*H)+(P[i]/H-S[i]*H/6)*a+(P[i+1]/H-S[i+1]*H/6)*c
def keys(K, m):
    """(film second, value ...) -> values at m: smooth, and never beyond the values given"""
    K = np.array(K, float); m = np.clip(np.atleast_1d(np.asarray(m, float)), K[0, 0], K[-1, 0]); t, y = K[:, 0], K[:, 1:]; h = np.diff(t)[:, None]; d = np.diff(y, axis=0)/h; k = np.zeros_like(y)
    if len(t) > 2: w1, w2 = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]; ok = d[:-1]*d[1:] > 0; k[1:-1] = np.where(ok, (w1+w2)/(w1/np.where(ok, d[:-1], 1)+w2/np.where(ok, d[1:], 1)), 0)
    i = np.clip(np.searchsorted(t, m, 'right')-1, 0, len(t)-2); u = ((m-t[i])/h[i, 0])[:, None]; return (2*u**3-3*u*u+1)*y[i]+(u**3-2*u*u+u)*h[i]*k[i]+(3*u*u-2*u**3)*y[i+1]+(u**3-u*u)*h[i]*k[i+1]
class Path:
    """a flying thing: place, nose, up for every moment. It banks the way it has to: the wings lift towards the inside of every curve"""
    def __init__(s, P, soft=.10, rollsoft=.13, extra=None, aoa=1.):
        P = blur(P, soft); v = np.gradient(P, 1/HZ, axis=0); a = np.gradient(v, 1/HZ, axis=0); s.P, s.v = P, v; s.speed = np.linalg.norm(v, axis=1); f = unit(v); L = a+G*UP; L -= (L*f).sum(1, keepdims=True)*f; L = blur(L, .06); s.load = np.linalg.norm(L, axis=1)/G
        R = np.empty_like(P); r = np.cross(f[0], UP); r /= np.linalg.norm(r)                     # a frame that never twists by itself, then the bank measured in it
        for i in range(len(P)): r = r-(r@f[i])*f[i]; r /= np.linalg.norm(r); R[i] = r
        U = np.cross(R, f); k = np.unwrap(np.arctan2((L*R).sum(1), (L*U).sum(1))); k = blur(k, rollsoft)+(0 if extra is None else extra); s.uq = U*np.cos(k if extra is None else k-extra)[:, None]+R*np.sin(k if extra is None else k-extra)[:, None]; s.u0 = U*np.cos(k)[:, None]+R*np.sin(k)[:, None]; al = np.radians(np.clip(s.load*1.15, 0, 11))*aoa; al = blur(al, .1)[:, None]; s.f = f*np.cos(al)+s.u0*np.sin(al); s.u = s.u0*np.cos(al)-f*np.sin(al); s.bank = k; s.vdir = f
    def at(s, w):
        w = np.atleast_1d(w)*HZ; i = np.clip(w.astype(int), 0, len(s.P)-2); q = (w-i)[:, None]; g = lambda a: a[i]*(1-q)+a[i+1]*q; f, u = unit(g(s.f)), g(s.u); u = unit(u-(u*f).sum(1, keepdims=True)*f); return g(s.P), f, u
def route(K):
    """way points (film second or None, x, y, z); those without a time are passed at even speed"""
    P = np.array([k[1:] for k in K], float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; i = [j for j, k in enumerate(K) if k[0] is not None]; return np.interp(d, d[i], [W(K[j][0]) for j in i]), P

# ------------------------------------------------------------------ the lead jet over the island
TX, TZ = 4450., 60.                                                    # the building: how far in, height of the ground
def arc(p, g0, g1, R, n):
    """points on a circle in the vertical plane: climb angle g0 to g1 in degrees, starting at p = (x, z)"""
    g = np.radians(np.linspace(g0, g1, n)); s = np.sign(g1-g0); return [(p[0]+s*R*(math.sin(q)-math.sin(g[0])), p[1]-s*R*(math.cos(q)-math.cos(g[0]))) for q in g]
D1 = arc((-1190, 620), 0, -50, 480, 6); D2 = arc((-601, 185), -50, 0, 480, 6)                      # rolls in, pulls out over the water
U1 = arc((955, 34), 0, 78, 420, 7); U2 = arc(U1[-1], 78, -20, 200, 8)                              # up the wall, over the summit
def climbing(p, K, v):
    """way points every quarter second from (film second, climb angle in degrees) at even speed"""
    m = np.arange(K[0][0], K[-1][0]+1e-6, .05); g = np.radians(keys(K, m)[:, 0]); d = v*np.gradient(W(m)); x, z = np.cumsum(d*np.cos(g)), np.cumsum(d*np.sin(g)); return [(float(m[i]), float(p[0]+x[i]-x[0]), float(p[1]+z[i]-z[0])) for i in range(0, len(m), 5)]
POP = climbing((3195, 318), [(29.55, 0), (30.0, 10.5), (30.3, 12), (30.65, 6.5), (31.2, -12.5), (31.5, -20), (31.75, -21.5), (32.25, -21.5), (32.55, -19.5), (33.4, 0), (34.2, 9), (35.2, 17), (36.45, 25)], 213.)      # pulls up, rolls on its back, pulls the nose down on to the building, rolls level, half a second steady, drops, climbs away
OUT = climbing(POP[-1][1:], [(36.45, 25), (38.2, 60), (39.5, 79), (41.0, 82), (42.2, 66), (43.5, 26), (44.2, 9), (45.0, 5), (54.05, 4)], 207.)          # straight up out of the smoke, over the top on the back, then level into the sun
sway = lambda x: float(np.interp(x, *zip((-1190, -226), (-1050, -205), (-900, -165), (-700, -100), (-500, -45), (-300, -8), (-150, 0))))
WAY = [(0., -2310, -230, 620), (2.6, -1750, -231, 620)]+[(5.2 if i == 0 else None, x, sway(x), z) for i, (x, z) in enumerate(D1+D2)]+[(None, -90, 7, 15), (None, 125, 38, 19), (None, 345, 0, 23), (None, 560, -40, 27), (None, 770, 0, 30), (None, 880, 12, 31)]+[(15.75 if i == 0 else 21.05 if i == len(U1+U2[1:])-1 else None, x, 14-10*i/14, z) for i, (x, z) in enumerate(U1+U2[1:])]+[
       (None, 1790, 0, 446), (None, 1960, -6, 382), (24., 2160, -22, 332), (None, 2350, -46, 312), (None, 2540, -36, 308), (26.75, 2732, -12, 310), (29.55, 3195, 0, 318)]+[(DROP if abs(m-DROP) < .13 else None, x, 60*float(ss(32.8, 36.4, m)), z) for m, x, z in POP[1:]]+[(47. if abs(m-47) < .13 else 54. if m > 53.9 else 41. if abs(m-41) < .13 else None, x, float(np.interp(x, (4440, 4900, 5600, 7300), (60, 130, 118, 80))), z) for m, x, z in OUT[1:]]
def barrel(P, m0, m1, r):
    """a roll around a line r metres overhead"""
    v = unit(np.gradient(P, axis=0)); R = unit(np.cross(v, UP)); U = np.cross(R, v); a, b = W(m0), W(m1); q = np.clip((T-a)/(b-a), 0, 1); f = 2*math.pi*(q-np.sin(2*math.pi*q)/(2*math.pi)*.35); return P+r*((1-np.cos(f))[:, None]*U+np.sin(f)[:, None]*R)
ROLL = (26.75, 29.55, 9.)
_t, _P = route(WAY); _raw = spline(_t, _P, T); _raw[T > _t[-1]] = _raw[T <= _t[-1]][-1]+(T[T > _t[-1]]-_t[-1])[:, None]*np.array([205., -4, 6]); AXIS = blur(_raw, .1)
spin = lambda m0, m1, n: 2*math.pi*n*s5(W(m0), W(m1), T)                # aileron rolls
Lead = Path(barrel(_raw, *ROLL), extra=spin(41.2, 43.6, 2))
def wing(k):
    """wingmen fly the leader's line a moment later and a little to one side"""
    q = 1 if k == 1 else -1; m = np.interp(T, _W, _M); lag = keys([(0, .085), (5.0, .085), (6.6, .09), (8.1, .10), (10.8, .46*k), (21., .50*k), (29., .62*k), (36., .70*k), (40.5, .42*k), (43.8, .13), (54., .09)], m)[:, 0]
    side = keys([(0, 15), (5., 15), (6.4, 22), (8.0, 22), (10., 7), (16., 3), (19., 12), (21., 30), (24., 46), (25.8, 105), (28., 150), (31.5, 60), (36., 30), (40.5, 60), (43., 26), (45.2, 17), (54, 15)], m)[:, 0]*q; rise = keys([(0, -1.5), (5., -1.), (10., 3), (16., 5*k), (21., 10), (25., 24), (28., 12), (36., 14), (41., -10), (45.2, -2), (54., -2)], m)[:, 0]
    i = np.clip((T-lag)*HZ, 0, len(T)-1.01); j = i.astype(int); f = (i-j)[:, None]; P = AXIS[j]*(1-f)+AXIS[j+1]*f; v = blur(unit(np.gradient(AXIS, axis=0)), .25)[j]; R = unit(np.cross(v, UP)); return Path(P-R*side[:, None]+UP*rise[:, None], soft=.16)
Wing = [wing(1), wing(2)]; JETS = [Lead]+Wing

# ------------------------------------------------------------------ weapons
def tail_on(P): v = np.gradient(P, 1/HZ, axis=0); return unit(v)
ROOF = np.array([TX, 0., TZ+17.]); GUN = np.array([TX-320., -120., TZ+4.2]); _d = W(DROP); RACK = np.array([-.35, -2.27, 1.46])          # the inner station under the right wing, in the jet's own axes (x forward, y left)
CG = 2.1                                                              # the path is the path of the centre of gravity, this high over the wheels
def body(J, w, q): p, f, u = J.at(w); q = np.atleast_2d(q); return p+f*q[:, :1]+np.cross(u, f)*q[:, 1:2]+u*(q[:, 2:]-CG)
def fall():
    """the bomb: hangs, falls away from the wing, steers itself onto the roof"""
    n = len(T); P = np.empty((n, 3)); a, b = int(_d*HZ), int(W(HIT)*HZ); P[:] = body(Lead, T, RACK); p0 = P[a].copy(); v0 = (P[a]-P[a-2])*HZ/2; t = np.arange(0, b-a+1)/HZ; D = t[-1]; free = p0+v0*t[:, None]-UP*(.5*G*t*t+2.2*t*np.exp(-t*1.2))[:, None]; e = ROOF-free[-1]; v1 = unit(ROOF-p0-UP*-60)*np.linalg.norm(v0); g = s5(0, D*1.02, t)[:, None]; P[a:b+1] = free+e*g/g[-1]; P[b+1:] = ROOF-UP*np.minimum(8, 60*(T[b+1:]-T[b]))[:, None]; return P, a, b
Bomb, B0, B1 = fall()
def shell(m0, aim, end, w1):
    """a missile leaves its tube, tips over and flies to `aim`; w1 = world second it gets there -> track, first and last sample"""
    a, b = int(W(m0)*HZ), int(w1*HZ); t = np.linspace(0, 1, b-a+1)[:, None]; go = t**1.75*.86+t*.14; d0 = unit(np.array([-1., .15, 1.1])); D = np.linalg.norm(aim-GUN); c1 = GUN+d0*D*.34; c2 = aim-end*D*.30; P = np.repeat(GUN[None], len(T), 0); P[a:b+1] = (1-go)**3*GUN+3*(1-go)**2*go*c1+3*(1-go)*go**2*c2+go**3*aim; v = P[b]-P[b-1]; P[b+1:] = P[b]+v*np.arange(1, len(T)-b)[:, None]; return P, a, b
FL0 = 25.0                                                            # film second of the flares
_c = AXIS[int(W(28.12)*HZ)]; _v = unit(AXIS[int(W(28.12)*HZ)+5]-_c); _up = np.cross(unit(np.cross(_v, UP)), _v); PASS = _c+_up*ROLL[2]; M2 = shell(SHOT2, PASS, -_v, W(28.12))
def flares(w):
    """burning flares: thrown out in two bursts, falling and slowing down -> places, ages"""
    P, A = [], []
    for j, m0 in ((0, 24.70), (0, 24.78), (0, 24.86), (0, 24.94), (0, 25.02), (0, 25.10), (1, 24.9), (1, 25.0), (1, 25.1), (1, 25.2), (2, 25.0), (2, 25.1), (2, 25.2), (0, 27.2), (0, 27.3), (0, 27.4)):
        for q in (1, -1):
            a = w-W(m0)
            if 0 < a < 3.2: i = int(W(m0)*HZ); v = JETS[j].v[i]; r = np.cross(unit(v), UP); k = 1.5; g = (1-math.exp(-k*a))/k; P.append(JETS[j].P[i]+v*g*.86+(r*q*32-UP*24)*g-UP*2.6*a*a); A.append(a)
    return np.array(P).reshape(-1, 3), np.array(A)
BURST = flares(W(25.45))[0][0]; M1 = shell(SHOT1, BURST, unit(np.array([-1., .1, .05])), W(25.45))          # the first missile takes the first flare

# ------------------------------------------------------------------ the island
CELL, X0, X1, Y1 = 10., -300., 6500., 2300.
def field(shape, beta, seed, lo=0.):
    """rough random ground: noise with more power in the long waves"""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal(shape)); k = np.hypot(np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None]); k[0, 0] = 1; a = np.fft.irfft2(f*np.where(k < lo, 0, k**(-beta/2)), shape); return a/a.std()
def ground():
    x = np.arange(X0, X1+1, CELL); y = np.arange(-Y1, Y1+1, CELL); X, Y = np.meshgrid(x, y, indexing='ij'); n1, n2, n3 = field(X.shape, 3.4, 5, .0016), field(X.shape, 3., 8, .006), field(X.shape, 1.8, 3, .03); ridge = (1-np.abs(n1)/1.5).clip(0, 1)**1.4
    r = np.hypot((X-3050)/3090, Y/2150)+.045*n1+.02*n2; r = np.where(np.abs(Y) < 260, np.minimum(r, np.hypot((X-3050)/3090, Y/2150)+.012*n2), r); land = ss(1.02, .93, r); H = land*(130+130*ss(50, 600, X)*ridge+330*ridge*ss(300, 1100, X)*ss(6400, 5200, X)+26*n2+4*n3+230*np.exp(-((X-1500)/300)**2-(Y/900)**2)*(1+.12*n2))
    basin = np.hypot((X-4250)/np.where(X < 4250, 2450, 1500), Y/780); H = np.minimum(H, 60+3*n3*ss(.3, 1., basin)+430*ss(.72, 1.7, basin)+22*n2*ss(.7, 1.3, basin)); east = ss(5300, 6000, X)*ss(760, 420, np.abs(Y)+20*n2); H = H*(1-east)+np.minimum(H, 60-75*ss(5400, 6150, X))*east
    a, b = int(W(8.5)*HZ), int(W(40.5)*HZ); I = np.arange(a, b, 14); Q = AXIS[I]; mm = np.interp(I/HZ, _W, _M); d2 = np.full(X.shape, 1e12); near = np.zeros(X.shape, int)
    for j in range(len(Q)): e = (X-Q[j, 0])**2+(Y-Q[j, 1])**2; w = e < d2; d2[w] = e[w]; near[w] = j
    d = np.sqrt(d2); tm = mm[near]; zp = Q[near, 2]; gorge = tm < 15.9; half = np.where(gorge, 24+5*np.sin(X*.021)+3*n2.clip(-1, 1), 34+5*n2)+ss(15.9, 18.5, tm)*30*(~gorge); deep = np.where(tm < 15.3, -9., zp-24-16*ss(15.3, 18.5, tm)); H1 = deep+(d-half).clip(0)*(3.4+.7*np.sin(Y*.05+X*.013))+3*n3*ss(0, 20, d-half); H = np.where(tm < 20.4, np.minimum(H, H1), np.minimum(H, zp-55+(d-120).clip(0)*.8))
    H = np.where(land < .02, np.minimum(H, -9), H); flat = ss(1.0, .8, np.hypot((X-4340)/430, Y/330)); H = H*(1-flat)+TZ*flat; return x, y, H, d, tm
def height(g, x, y):
    X, Y, H = g[:3]; i = np.clip((np.asarray(x)-X[0])/CELL, 0, len(X)-1.01); j = np.clip((np.asarray(y)-Y[0])/CELL, 0, len(Y)-1.01); a, b = i.astype(int), j.astype(int); u, v = i-a, j-b; return (H[a, b]*(1-u)+H[a+1, b]*u)*(1-v)+(H[a, b+1]*(1-u)+H[a+1, b+1]*u)*v

# ------------------------------------------------------------------ the camera: rigs that ride on things, and flights from one to the next
END8 = dict(eye=(242.1254, 161.1221, 42.0014), dir=(.837887, .483903, .252554), lens=75.155, roll=.0294, lead=(453.2338, 282.6441, 111.9653), w1=(419.6745, 299.4354, 111.3653), w2=(454.9236, 245.1566, 111.5653), h=(.838671, .544639, 0.))          # the film at 42.0 s, ship's world
def climb():
    """the three jets go on from where the film left them, up into the cloud"""
    t = np.arange(0, 4., 1/HZ); h = np.array(END8['h']); l = np.array([-h[1], h[0], 0]); g = np.radians(26.5+8*t); v = (210+10*t)[:, None]*(h*np.cos(g)[:, None]+UP*np.sin(g)[:, None]); P = np.array(END8['lead'])+np.cumsum(v, 0)/HZ; out = [Path(P, soft=.05)]
    for c, k in ((1, 'w1'), (-1, 'w2')): u = v+c*l*(38.4+48*np.minimum(t, .9))[:, None]; J = Path(np.array(END8[k])+np.cumsum(u, 0)/HZ, soft=.05); b = c*1.05*ss(2., .9, t); J.u = l*np.sin(b)[:, None]+UP*np.cos(b)[:, None]; J.u = unit(J.u-(J.u*J.f).sum(1, keepdims=True)*J.f); out.append(J)
    return out
CLIMB = climb()
import layout as L                                                    # the deck: angled landing area, wires
def deck(s, t, z): x, y = L.land(s, t); return np.array([x, y, L.DZ+z])
STOP = 2.35                                                            # seconds from the wire to standing still
def landing():
    """down the glide path on to the third wire: 62 m/s against the deck, stopped after 73 m"""
    t = np.arange(0, 10., 1/HZ)+DECK-1.-TRAP; v = np.where(t < 0, 62., 62*(1-ss(0, STOP, t)*.0-np.clip(t/STOP, 0, 1))); s = L.WIRES[2]+8.6+np.cumsum(v)/HZ; s -= s[np.searchsorted(t, 0)]-(L.WIRES[2]+8.6); z = (-(s-68)*math.tan(math.radians(3.9))).clip(0); f = np.array([*L.LDIR, 0]); return t+TRAP, np.array([[*L.land(q, 0), L.DZ] for q in s])+UP*z[:, None], f, z, s
GEAR = landing()
def ride(J, w, q, k=0., soft=True):
    """a place that travels with a jet: q = metres ahead, left, above its line of flight; k = how much of its bank the camera takes over"""
    w = np.atleast_1d(w); i = np.clip(w*HZ, 0, len(J.P)-1.01); j = i.astype(int); a = (i-j)[:, None]; g = lambda A: A[j]*(1-a)+A[j+1]*a
    if not hasattr(J, 'cv'): J.cv, J.cu = unit(blur(J.vdir, .11)), unit(blur(J.uq, .16))
    v, u = unit(g(J.cv)), g(J.cu); lev = UP-v*v[:, 2:]; k = np.asarray(k, float).reshape(-1, 1); up = unit(lev*(1-k)+u*(k+.02)); up = unit(up-(up*v).sum(1, keepdims=True)*v); q = np.atleast_2d(q); return g(J.P)+v*q[:, :1]+np.cross(up, v)*q[:, 1:2]+up*q[:, 2:], up
class Track:
    """camera carrier for things that have only a place: missiles, bomb"""
    def __init__(s, P): v = np.gradient(blur(P, .06), axis=0); s.P = P; s.vdir = unit(np.where(np.linalg.norm(v, axis=1, keepdims=True) > 1e-5, v, [1., 0, 0])); s.uq = unit(UP-s.vdir*s.vdir[:, 2:])
Tm1, Tm2, Tb = Track(M1[0]), Track(M2[0]), Track(Bomb)
BLD = np.array([TX, 0., TZ+8])
def rig_cockpit(m):
    w = W(m); q = keys([(2.3, -13.5, 5.6, 4.7), (3.0, -5., 5.0, 4.6), (3.55, 1.4, 2.4, 3.95), (3.95, 3.9, 1.02, 3.42), (4.3, 5.0, .33, 3.05), (4.72, 5.712, .232, 2.700)], m); t = keys([(2.3, 6, 0, 2.6), (3.3, 5.2, 0, 2.9), (3.95, 5.7, .02, 2.78), (4.3, 5.804, .20, 2.69), (4.72, 5.804, .232, 2.677)], m); return body(Lead, w, q), body(Lead, w, t), Lead.at(w)[2], keys([(2.3, 24), (3.6, 22), (4.72, 30)], m)[:, 0]
def rig_pod(m):
    w = W(m); e = ride(Lead, w, keys([(4.7, 1.5, -1, -1.5), (5.2, -4, -10, 0), (5.9, -26, -5, 4), (7., -60, -4, 9)], m))[0]+UP*(520*ss(6.05, 5.45, m))[:, None]; l = np.exp(keys([(4.7, math.log(52)), (4.95, math.log(60)), (5.08, math.log(380)), (5.24, math.log(400)), (5.36, math.log(1700)), (5.58, math.log(1850)), (6.12, math.log(23)), (7., math.log(22))], m)[:, 0]); return e, np.repeat(BLD[None], len(w), 0), np.repeat(UP[None], len(w), 0), l
def rig_chase(m):
    """behind and beside the leader from the roll-in to the summit"""
    w = W(m); q = keys([(6.0, -28, -5, 4), (7.0, -66, -3, 10), (7.8, -58, 0, 10), (9.2, -21, -4, 5), (10.4, -15, 2, 2.6), (11.4, -14, 1, 2.6), (12.2, -13, 0, 2.8), (12.75, -4, 8.5, 3.0), (13.2, 9, 8.5, 2.4), (13.7, 14.5, 3.0, 2.0), (14.2, 12., -5., 3.0), (14.7, 1., -9.5, 3.6), (15.2, -11, -4.5, 3.8), (16., -17, 2.5, 3.2), (17.2, -19, 5.5, -.5), (18.0, -15, 9.5, 1.5), (18.7, -1, 13.5, 1.5), (19.3, 10.5, 11, 1.2), (19.8, 12.5, 7.5, 2.6), (20.25, 4, 8, 4.4), (20.7, -13, 5, 5.5), (21.2, -17, 3, 6)], m)
    k = keys([(6., .25), (7.2, .12), (8.6, .2), (11., .35), (16., .5), (17.2, .5), (18.3, 0), (21., 0)], m)[:, 0]; e, up = ride(Lead, w, q, k); t = keys([(6., 6, 0, 0), (7.0, 6, 0, -1), (9.2, 14, 0, 0), (12.2, 14, 0, .4), (12.9, 3, 0, .5), (13.7, -4, 0, .5), (14.6, -1, 0, .5), (15.3, 14, 0, .8), (17.2, 9, 0, 1), (18.2, 4, 0, .5), (18.8, .5, 0, 0), (19.9, 0, 0, 0), (20.3, 3, 0, .3), (20.7, 16, 0, .5), (21.2, 24, 0, .5)], m); return e, ride(Lead, w, t, k)[0], up, keys([(6., 23), (9.5, 21), (12.2, 19), (13.2, 23), (13.9, 26), (15.2, 20), (17.2, 21), (18.7, 22), (19.5, 25), (20.7, 24)], m)[:, 0]
def rig_base(m):
    """in front of the launcher, the building behind it; the missile leaves over our heads"""
    e = GUN+keys([(20.5, -52, 26, 3), (22.0, -23, 10, -1.9), (23.0, -16., 6.4, -2.5), (24., -15, 6., -2.4)], m); t = GUN+keys([(20.5, 90, 10, 0), (22.0, 70, 3, 7), (22.95, 60, 3, 14), (23.25, -9, 1.5, 13), (23.7, -40, 10, 30), (24.2, -90, 14, 60)], m); return e, t, np.repeat(UP[None], len(e), 0), keys([(20.5, 22), (22.0, 22), (22.9, 22), (23.4, 22)], m)[:, 0]
def rig_missile(m):
    w = W(m); e, up = ride(Tm1, w-keys([(23., .06), (24., .012), (25.5, .006)], m)[:, 0], keys([(23., -9, 3.4, 2.5), (24.2, -5.5, 2.3, 1.5), (25.4, -7, 3.2, 1.6)], m)); t = ride(Tm1, w, (20, 0, 0))[0]; a = (ss(23.9, 24.5, m)*ss(25.05, 24.75, m))[:, None]; return e, t*(1-a)+(e+unit(Lead.at(w)[0]-e)*24)*a, up, keys([(23., 24), (24.3, 22), (25.2, 30)], m)[:, 0]
def rig_pass(m):
    """stands still above the leader's line and looks back: the missile runs into the flares behind the jet, the jet shoots past, then the camera turns after it"""
    p, f, u = (q[0] for q in Lead.at(W(25.70))); a = ss(25.15, 25.55, m)[:, None]*.4; t = BURST*(1-a)+Lead.at(W(m))[0]*a; n = len(t); return np.repeat((p+u*8)[None], n, 0), t, np.repeat(UP[None], n, 0), keys([(24.9, 22), (25.4, 27), (25.8, 24)], m)[:, 0]
def rig_roll(m):
    """on the axis of the barrel roll: the jet circles round us, the missile comes down the middle"""
    w = W(m); e, up = ride(Line, w, keys([(24.8, 6, -17, 3), (25.4, -8, -15, 4), (26.1, -20, -7, 5), (27.0, -17, -3.5, 7.5), (28.1, -13.5, -2.6, 7.6), (28.9, -15, -2, 6), (29.8, -14, -3, 3.4)], m), .15); a = ss(26.6, 27.3, m)*ss(29.6, 28.9, m)*.55; t = body(Lead, w, (1., 0, 2.1))*(1-a)[:, None]+ride(Line, w, (4, 0, 9), .15)[0]*a[:, None]; return e, t, up, keys([(25.3, 30), (26.2, 22), (28.1, 19), (29.8, 22)], m)[:, 0]
def rig_wing(m):
    """under the right wing, next to the bomb, the building dead ahead"""
    w = W(m); e = body(Lead, w, keys([(29.4, -14, -4, 4.), (30.5, -8.6, -5.4, 1.2), (31.5, -5.8, -3.2, .45), (32.3, -5.5, -3.0, .42), (33., -5.5, -3.0, .42)], m)); a = ss(31.2, 31.95, m)[:, None]; t = body(Lead, w, keys([(29.4, 8, 0, 2), (30.5, 6, -2.2, 1.4), (31.5, 30, -2.4, .6), (33., 30, -2.4, .6)], m)); return e, t*(1-a)+(e+unit(BLD-e)*34)*a, Lead.at(w)[2], keys([(29.4, 22), (31.5, 24), (32.3, 27)], m)[:, 0]
def rig_bomb(m):
    w = W(m); e, up = ride(Tb, w, keys([(32.2, -5.2, -1.6, .6), (33.2, -4.6, -1.3, 1.25), (34.4, -4.2, .9, 1.2), (35.4, -5.5, 1.6, 1.6)], m)); return e, np.repeat(ROOF[None], len(w), 0), up, keys([(32.2, 27), (33.5, 24), (35.3, 21)], m)[:, 0]
def rig_ground(m):
    """low beside the road, 160 m from the building; the blast pushes the camera back"""
    e = keys([(35., TX-128, -96, TZ+2.4), (36.4, TX-134, -98, TZ+2.3), (36.9, TX-136, -99, TZ+2.4), (37.6, TX-150, -106, TZ+3.6), (40., TX-168, -112, TZ+7), (41., TX-160, -90, TZ+40)], m); t = keys([(35., TX-8, 6, TZ+32), (36.0, TX, 0, TZ+20), (36.6, TX, 0, TZ+22), (38.0, TX, 0, TZ+52), (40., TX+20, 10, TZ+120), (41., TX+60, 40, TZ+400)], m); return e, t, np.repeat(UP[None], len(e), 0), keys([(35., 26), (36.3, 30), (38., 24), (41., 20)], m)[:, 0]
def rig_sun(m):
    """climbs with the jets, slides past the wing to the front, looks back at the burning island, turns with them into the sun"""
    w = W(m); q = keys([(39.8, -30, 6, 4), (40.9, -21, 5, 3), (42.0, -14, 9, 4), (42.9, 4, 14, 8), (43.6, 14, 6, 25), (44.4, 15, -2, 30), (45.1, 9, -12, 17), (45.7, -8, -13, 7), (46.3, -25, -5, 5), (47., -30, 0, 5)], m); e, up = ride(Lead, w, q, keys([(39.8, 0), (41., .0), (47., 0)], m)[:, 0]); t = body(Lead, w, keys([(39.8, 6, 0, 2), (43.6, -3, 0, 1.5), (44.6, -4, 0, 1.5), (45.4, 4, 0, 2), (46.3, 30, 0, 4), (47., 40, 0, 6)], m)); return e, t, up, keys([(39.8, 22), (43., 24), (44.4, 22), (46., 26), (47., 30)], m)[:, 0]
Line = Path(AXIS, soft=.02)                                            # the leader's line without the barrel roll
RIGS = [(rig_cockpit, None, None), (rig_pod, 4.70, 4.705), (rig_chase, 5.80, 6.40), (rig_base, 20.55, 21.75), (rig_missile, 23.1, 23.95), (rig_pass, 24.90, 25.35), (rig_roll, 25.58, 26.50, 1), (rig_wing, 29.5, 30.7), (rig_bomb, 32.25, 33.05), (rig_ground, 35.05, 35.98), (rig_sun, 39.6, 40.7)]          # rig, flight to it from .. to .. (4.70: straight into the screen, nobody sees the step); a fourth number: the head turns round that way (1 left, -1 right) instead of aiming at things on the way
def yawpitch(F): return np.unwrap(np.arctan2(F[:, 1], F[:, 0])), np.arcsin(np.clip(F[:, 2], -1, 1))
def noise(t, s, f):
    """soft random curve, -1..1"""
    x = np.asarray(t, float)*f+s*17.3; i = np.floor(x); u = x-i; u = u**3*(10-15*u+6*u*u); h = lambda n: np.modf(np.abs(np.sin(n*127.1+s*311.7)*43758.5453))[0]*2-1; return h(i)*(1-u)+h(i+1)*u
def shaking(m): return .0016+.0035*ss(10, 11, m)*ss(16.5, 15.5, m)+.004*ss(16, 17, m)*ss(19, 18.6, m)+.010*np.exp(-((m-23.15)/.35)**2)+.022*ss(25.45, 25.52, m)*np.exp(-np.maximum(0, m-25.52)/.22)+.012*np.exp(-((m-28.2)/.2)**2)+.03*ss(BLAST+.2, BLAST+.3, m)*np.exp(-np.maximum(0, m-BLAST-.3)/.55)+.004*ss(33, 35, m)*ss(35.4, 35.2, m)+.02*ss(TRAP-.02, TRAP+.03, m)*np.exp(-np.maximum(0, m-TRAP)/.3)
def camera(m):
    """eye, direction, up, lens for film seconds m, in the world that is showing then (ship's world before SWAP and after DECK)"""
    m = np.atleast_1d(np.asarray(m, float)); n = len(m); E, F, U, Z = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n); a, c = m < SWAP, m >= DECK; b = ~a & ~c
    if a.any():
        q = m[a]; s = s5(0, 2.0, q)[:, None]; p, f, u = CLIMB[0].at(q); l = np.cross(u, f); bd = lambda k: p+f*k[:, :1]+l*k[:, 1:2]+u*(k[:, 2:]-CG); e1 = bd(keys([(0, -34, 2, 7), (1.8, -24, 4, 6), (2.3, -13.5, 5.6, 4.7), (3., -5, 5, 4.6)], q)); t1 = bd(np.repeat([[6., 0, 2.6]], len(q), 0)); e0 = np.array(END8['eye']); t0 = e0+np.array(END8['dir'])*np.linalg.norm(p-e0, axis=1, keepdims=True); aim = p+UP*.0; w = s5(0, .9, q)[:, None]
        E[a] = e0*(1-s)+e1*s; tt = (t0*(1-w)+aim*w)*(1-s)+t1*s; F[a] = unit(tt-E[a]); r = END8['roll']*(1-s[:, 0]); lev = unit(UP-F[a]*F[a][:, 2:]); U[a] = unit((lev*np.cos(r)[:, None]+np.cross(F[a], lev)*np.sin(r)[:, None])*(1-s)+u*s); Z[a] = np.exp(np.log(END8['lens'])*(1-s[:, 0])+np.log(24)*s[:, 0])
    if b.any():
        q = m[b]; st = [r(q) for r, *_ in RIGS]; e, t, u, z = st[0]; z = np.log(z)
        for (r, s0, s1, *way), (e2, t2, u2, z2) in zip(RIGS[1:], st[1:]):
            s = s5(s0, s1, q)[:, None]; e0, t0 = e, t; e, t, u, z = e*(1-s)+e2*s, t*(1-s)+t2*s, unit(u*(1-s)+u2*s), z*(1-s[:, 0])+np.log(z2)*s[:, 0]
            if way:
                (y0, p0), (y1, p1) = yawpitch(unit(t0-e0)), yawpitch(unit(t2-e2)); d = (y1-y0)*way[0] % (2*np.pi)*way[0]; y, p = y0+d*s[:, 0], p0+(p1-p0)*s[:, 0]; on = (s[:, 0] > 0) & (s[:, 0] < 1); far = np.linalg.norm(t2-e2, axis=1); t = np.where(on[:, None], e+np.stack([np.cos(y)*np.cos(p), np.sin(y)*np.cos(p), np.sin(p)], 1)*far[:, None], t)
        E[b], F[b], U[b], Z[b] = e, unit(t-e), u, np.exp(z)
    if c.any():
        q = m[c]; tm, P, f, z, s = GEAR; J = np.stack([np.interp(q, tm, P[:, i]) for i in range(3)], 1); e = np.array([deck(*k) for k in keys([(46.6, 214, 34, 30), (47.6, 184, 20, 9), (48.5, 171, 9.5, 2.1), (49.6, 168.5, 7.6, 1.55), (51., 167.6, 7.0, 1.5), (54., 167, 6.8, 1.5)], q)]); E[c] = e; F[c] = unit(J+f*3+UP*2.2-e); U[c] = UP; Z[c] = keys([(46.6, 30), (47.8, 58), (48.8, 60), (50.2, 34), (54., 30)], q)[:, 0]
    k = shaking(m)[:, None]; R = np.cross(F, U); F = unit(F+k*(R*(noise(m, 1, 5.)+.5*noise(m, 4, 11.))[:, None]+U*(noise(m, 2, 5.5)+.5*noise(m, 5, 12.))[:, None])); U = unit(U-(U*F).sum(1, keepdims=True)*F); return E, F, U, Z

def check(verbose=True):
    """loads, speeds, room between wings and rock"""
    g = ground(); out = []
    for n, J in zip(('lead', 'wing 1', 'wing 2'), JETS):
        a, b = int(W(5)*HZ), int(W(46)*HZ); q = slice(a, b); P = J.P[q]; r = np.cross(J.f, J.u)[q]; tips = [P+r*7*k for k in (-1, 0, 1)]; room = np.min([p[:, 2]-np.maximum(height(g, p[:, 0], p[:, 1]), 0) for p in tips], 0); i = room.argmin(); side = [np.min([np.hypot(*(P[j, :2]+np.array(o)-P[j, :2])) for o in ((0, 0),)]) for j in (0,)]
        out.append((n, J.load[q].max(), J.speed[q].min(), J.speed[q].max(), room.min(), np.interp((a+i)/HZ, _W, _M))); verbose and print('%-7s up to %.1f g, %.0f to %.0f m/s, never nearer than %.1f m to ground or water (at %.1f s)' % out[-1])
    m = np.arange(SWAP+.01, DECK-.01, 1/96); E, F, U, Z = camera(m); h = E[:, 2]-np.maximum(height(g, E[:, 0], E[:, 1]), 0); i = h.argmin(); verbose and print('camera  never nearer than %.1f m to ground or water (at %.1f s)' % (h[i], m[i]))
    for n, J in zip(('lead', 'wing 1', 'wing 2'), JETS):
        p, f, u = J.at(W(m)); d = E-p; q = np.stack([(d*f).sum(1), (d*np.cross(u, f)).sum(1), (d*u).sum(1)], 1); hull = np.hypot(np.hypot(q[:, 1], q[:, 2]), np.maximum(0, np.abs(q[:, 0]-.8)-8.8))-1.4; wingp = np.sqrt(np.maximum(0, np.abs(q[:, 1])-6.9)**2+np.maximum(0, np.abs(q[:, 0]+1.5)-2.5)**2+(q[:, 2]-.1)**2); r = np.minimum(hull, wingp); r[(m > 3.6) & (m < 6.2)] = 99; i = r.argmin(); verbose and print('camera  passes %s at %.1f m (at %.2f s)' % (n, r[i], m[i]))
    a = np.degrees(np.arccos(np.clip((F[1:]*F[:-1]).sum(1), -1, 1)))*96; e = np.linalg.norm(np.diff(E, axis=0), axis=1)*96; out.append((a, e))
    if verbose:
        for n, m0, name, _ in SCENES[1:11]: q = (m[1:] >= m0) & (m[1:] < m0+SCENES[n-11][1]-m0); i = np.where(q)[0]; j = i[a[q].argmax()]; print('  %d %-14s turns up to %4.0f deg/s (at %.2f s), moves up to %5.0f m/s' % (n, name, a[j], m[j+1], e[q].max()))
        p = Lead.at(W(m))[0]-E; R = np.cross(F, U); z = (p*F).sum(1); off = (z < 0) | (np.abs((p*R).sum(1)/np.maximum(z, 1e-6))*Z/18 > 1) | (np.abs((p*U).sum(1)/np.maximum(z, 1e-6))*Z/18 > .42); e_ = np.flatnonzero(np.diff(np.r_[0, off.astype(int), 0])); print('  leader not in the picture:', ', '.join('%.1f-%.1f' % (m[a_], m[min(b_, len(m)-1)]) for a_, b_ in zip(e_[::2], e_[1::2]) if b_-a_ > 12))
    return g, out
def chart(g, p):
    """the island from above and the flight from the side"""
    from PIL import Image, ImageDraw
    x, y, H = g[:3]; h = H.T[::-1]; gx, gy = np.gradient(h); sh = np.clip(.62+.10*(gx-gy), .15, 1.1)[..., None]; c = np.where(h[..., None] <= 0, np.array([.13, .25, .36]), (np.array([.40, .42, .40])+np.array([.5, .46, .40])*np.clip(h/900, 0, 1)[..., None])*sh); im = Image.fromarray((np.clip(c, 0, 1)*255).astype(np.uint8)).resize((2040, 1380)); d = ImageDraw.Draw(im); S = 2040/(x[-1]-x[0]); q = lambda P: [((a-x[0])*S, (y[-1]-b)*S) for a, b in P[:, :2]]
    for P, col in ((M1[0][M1[1]:M1[2]], 'orange'), (M2[0][M2[1]:M2[2]+240], 'orange'), (Bomb[B0:B1], 'yellow'), (Wing[1].P, '#7fb0ff'), (Wing[0].P, '#7fb0ff'), (Lead.P, 'red')): d.line(q(P[::12]), fill=col, width=3)
    d.rectangle([*q(np.array([[TX-30, 20]]))[0], *q(np.array([[TX+30, -20]]))[0]], outline='white', width=3); s2 = Image.new('RGB', (2040, 620), (20, 28, 36)); e = ImageDraw.Draw(s2); z = lambda P: [((a-x[0])*S, 600-b*S) for a, b in P]; e.line(z(np.stack([x, np.maximum(H[:, len(y)//2], 0)], 1)), fill='gray', width=3)
    for P, col in ((Bomb[B0:B1], 'yellow'), (Lead.P, 'red'), (M2[0][M2[1]:M2[2]], 'orange')): e.line(z(P[::12][:, [0, 2]]), fill=col, width=3)
    for n, m0, name, _ in SCENES:
        if 3 <= m0 < 46: k = int(W(m0)*HZ); (a, b), = q(Lead.P[k][None]); d.ellipse([a-6, b-6, a+6, b+6], fill='white'); d.text((a+8, b-22), str(n), fill='white'); (a, b), = z(Lead.P[k][None][:, [0, 2]]); e.ellipse([a-6, b-6, a+6, b+6], fill='white'); e.text((a+8, b-22), str(n), fill='white')
    o = Image.new('RGB', (2040, 2010)); o.paste(im, (0, 0)); o.paste(s2, (0, 1390)); o.save(p)
if __name__ == '__main__':
    g, _ = check(); len(sys.argv) > 1 and chart(g, sys.argv[1]+'/mission_map.png')
