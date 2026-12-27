"""Thin smoke and small moving lights of the island scenes for one film picture: missile trails, flares, bomb vapour, whirls off the wing tips, tracers, sparks, vapour over the wings.
python 6_code/sea_sky_fire/wisps.py draw <out> w=1920 [subs=6] [z=<folder with depths>] only=600,601          -> <out>/w%04d.f32, three layers like blaze.py draw, drawn by wisp.glsl"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import on_card          # HERE: the project folder
import sys, os, math, functools, numpy as np

import mission as X, stormy, blaze
from mission import ss, unit, W, TX, TZ
from blaze import SUN, SUNE, SKY, GND, camera, T as after
F32 = np.float32; UP = np.array([0, 0, 1.]); HZ = X.HZ; BL = .18; r0 = lambda *k: np.random.default_rng(k)
TUBE = [np.array(q, float) for q in (((4124.3222, -120.5953, 67.6715), (-.66262, .09313, .74314)),)*2]          # opening and direction of the tubes; strike.py -- bake writes the exact ones
if os.path.exists(HERE+'/8_work/simulations/jets/tubes.txt'): TUBE = np.loadtxt(HERE+'/8_work/simulations/jets/tubes.txt').reshape(2, 2, 3)
AX, EL = math.radians(38), math.radians(58); GSUN = np.array([math.cos(AX)*math.cos(EL), math.sin(AX)*math.cos(EL), math.sin(EL)]); GSUNE = 8*np.array([1, .87, .70])
def lamp(m): q = float(ss(8.2, 10., m)*ss(17.6, 16.2, m)); return (GSUN, GSUNE*q) if q > .4 else (SUN, np.array(SUNE))
G = None
def sunny(P, s):
    """share of sun at places, blocked by the mountains"""
    global G; G = G or X.ground(); T_ = np.r_[np.arange(15, 200, 15.), np.arange(200, 2400, 60.)]; Q = np.asarray(P, float)[:, None]+T_[:, None]*s; h = X.height(G, Q[..., 0].ravel(), Q[..., 1].ravel()).reshape(Q.shape[:2]); return ss(-6, 10, (Q[..., 2]-h).min(1)).astype(float)

# ------------------------------------------------------------------ places in world time
def sam(k, w):
    """tail of missile k at world times w (as strike.sam_at)"""
    P, i0, i1 = (X.M1, X.M2)[k]; w = np.asarray(w, float); x = np.clip(w*HZ, i0, len(P)-3); i = x.astype(int); f = (x-i)[:, None]; p = P[i]*(1-f)+P[i+1]*f; v = unit(P[i+2]-P[np.maximum(i-1, i0)]); a = ((w*HZ-i0)/HZ).clip(0); s = ss(.75, .05, a)[:, None]; q, d = TUBE[k]; v = unit(d*s+v*(1-s)); return p+(q-d*3-P[i0])*s-v*2.75, v
def bomb(w): P = X.Bomb; x = np.clip(np.asarray(w, float)*HZ, X.B0, X.B1-3); i = x.astype(int); f = (x-i)[:, None]; return P[i]*(1-f)+P[i+1]*f
FL = [(j, m0, q) for j, m0 in ((0, 24.70), (0, 24.78), (0, 24.86), (0, 24.94), (0, 25.02), (0, 25.10), (1, 24.9), (1, 25.0), (1, 25.1), (1, 25.2), (2, 25.0), (2, 25.1), (2, 25.2), (0, 27.2), (0, 27.3), (0, 27.4)) for q in (1, -1)]
def flare(f, a):
    """a burning flare a seconds after its shot: every one leaves with its own speed and tumbles"""
    j, m0, q = f; a = np.asarray(a, float)[:, None]; i = int(W(m0)*HZ); v = X.JETS[j].v[i]; r = np.cross(unit(v), UP); h = np.random.default_rng(int(m0*1000)+7*j+(q > 0)).uniform(-1, 1, 8); d = 1.7+.35*h[0]; g = (1-np.exp(-d*a))/d; c = np.concatenate([np.sin(a*(3.1+h[k])+6*h[k+1]) for k in (4, 5, 6)], 1)*np.minimum(a, 1.5)*1.5; return X.JETS[j].P[i]+v*g*(.86+.10*h[1])+(r*q*(30+13*h[2])+UP*(-16+17*h[3]))*g-UP*3.4*a*a+c
def onjet(k, w, x): """places fixed to jet k (metres forward, left, up from its own origin) at world times w"""; p, f, u = X.JETS[k].at(np.atleast_1d(np.asarray(w, float))); l = np.cross(u, f); return p+f*x[0]+l*x[1]+u*(x[2]-X.CG)
GUN_ = [(-101, -41.5), (-30, 119), (158, -88)]
@functools.lru_cache(None)
def rounds():
    """every tracer that is fired: time, muzzle, direction"""
    global G; G = G or X.ground(); o = []; r = r0(5)
    for k, (x, y) in enumerate(GUN_):
        t0, t1 = float(W(30.5+.35*k)), float(W(36.3)); t = t0
        while t < t1:
            for _ in range(int(r.integers(7, 15))):
                p = np.array([TX+x, y, X.height(G, np.array([TX+x]), np.array([y]))[0]+1.42]); q = X.Lead.at(np.array([t]))[0][0]-p; q = unit(q); el = max(q[2], math.sin(math.radians(3))); s = unit(np.cross(UP, q)); o.append((t, *(p+q*3.6+s*(.27 if _ % 2 else -.27)), *unit(q+r.normal(0, .0075, 3)))); t += .055
            t += float(r.uniform(.25, .8))
    return np.array(o)
def flashes(m):
    """the shots that fall into this picture: number, mouth, direction, size. A flash is over in two thousandths of a second, so every shot is seen in one picture only"""
    R = rounds(); return [(i, R[i, 1:4], R[i, 4:7], float(r0(61, i).lognormal(0, .24))) for i in np.nonzero((R[:, 0] >= float(W(m-1/48))) & (R[:, 0] < float(W(m+1/48))))[0]]

# ------------------------------------------------------------------ building blocks for wisp.glsl
class Job:
    def __init__(s, n, w):
        s.n, s.w, s.h = n, w, int(w*804/1920)//2*2; s.m = n/24; c = camera(n, w, BL); s.c = [(np.array(c[i:i+3]), np.array(c[i+3:i+6]), np.array(c[i+6:i+9]), c[i+9]) for i in (0, 10)]; s.t = [float(W(s.m-BL/48)), float(W(s.m+BL/48))]; s.now = float(W(s.m)); s.G, s.L, s.J = [], [], []; s.sun, s.sune = lamp(s.m)
    def cam(s, P, k): e, f, u, t = s.c[k]; Q = np.asarray(P, float)-e; r = np.cross(f, u); z = Q@f; q = s.w/2/t; return Q@r*q, -(Q@u)*q, z, q
    def box(s, P, R):
        """pixels a ball can touch while the shutter is open"""
        o = np.array([1e9, 1e9, -1e9, -1e9])*np.ones((len(P), 1))
        for k in (0, 1):
            x, y, z, q = s.cam(P, k); near = z < R*1.1; back = z < -R; zz = np.maximum(z, 1e-3); x, y, g = x/zz+s.w/2, y/zz+s.h/2, q*R/np.sqrt(np.maximum(zz**2-R**2, 1e-6))*1.25+2; b = np.stack([x-g, y-g, x+g, y+g], 1); b[near] = (-1, -1, 1e5, 1e5); b[back] = (1e9, 1e9, -1e9, -1e9); o[:, :2] = np.minimum(o[:, :2], b[:, :2]); o[:, 2:] = np.maximum(o[:, 2:], b[:, 2:])
        return o
    def trail(s, P, r, tau, col=(.96, .96, .97), rag=1., seed=0., glow=0., lit=None):
        """smoke along the places P, oldest first: radius, thickness across (optical), raggedness, own glow"""
        P = np.asarray(P, float); k = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-3]; f = lambda q: np.broadcast_to(np.asarray(q, float), len(k))[k]; r, tau, glow = f(r), f(tau), f(glow); P = P[k]
        if len(P) < 2: return
        d = unit(np.diff(P, axis=0)); t = unit(np.r_[d[:1], unit(d[1:]+d[:-1]), d[-1:]]); rho = tau/(2*r*.55); a, b = P[:-1], P[1:]; R = np.maximum(r[:-1], r[1:])*(1+.3*rag); bx = s.box((a+b)/2, np.linalg.norm(b-a, axis=1)/2+R*1.05); ok = (bx[:, 0] < s.w) & (bx[:, 2] > 0) & (bx[:, 1] < s.h) & (bx[:, 3] > 0) & (np.maximum(rho[:-1], rho[1:]) > 1e-6)
        if not ok.any(): return
        sh = np.ones(len(a)); sh[ok] = sunny((a+b)[ok]/2, s.sun) if lit is None else lit; q = np.zeros((len(a), 28), F32); q[:, 0:3], q[:, 3], q[:, 4:7], q[:, 7], q[:, 8:11], q[:, 11], q[:, 12:15], q[:, 15], q[:, 16:19], q[:, 19] = a, r[:-1], b, r[1:], t[:-1], rho[:-1], t[1:], rho[1:], col, sh; q[:, 20], q[:, 21], q[:, 22], q[:, 23], q[:, 24:28] = rag/np.sqrt(1+(np.linalg.norm(s.c[1][0]-s.c[0][0])/(5*R))**2), seed, glow[:-1], glow[1:], bx; s.G.append(q[ok])
    def lights(s, A, B, rad, col, own=0., haze=.00012):
        """lights: places when the shutter opens and closes, radius in metres, brightness, own length in metres"""
        A, B = np.atleast_2d(np.asarray(A, float)), np.atleast_2d(np.asarray(B, float)); n = len(A); rad = np.broadcast_to(np.asarray(rad, float), n); col = np.broadcast_to(np.asarray(col, float), (n, 3)); own = np.broadcast_to(np.asarray(own, float), n)
        if not n: return
        x0, y0, z0, q = s.cam(A, 0); x1, y1, z1, _ = s.cam(B, 1); ok = (z0 > .4) & (z1 > .4); x0, y0, x1, y1 = x0/np.maximum(z0, .4)+s.w/2, y0/np.maximum(z0, .4)+s.h/2, x1/np.maximum(z1, .4)+s.w/2, y1/np.maximum(z1, .4)+s.h/2; g0, g1 = rad*q/np.maximum(z0, .4)/1.6, rad*q/np.maximum(z1, .4)/1.6; lo = .62; m = (g0+g1)/2; line = own > 0; f = np.minimum(1, m/lo)**np.where(line, 1, 2); g0, g1 = np.maximum(g0, lo), np.maximum(g1, lo); size = np.where(line, own*q/np.maximum((z0+z1)/2, .4)*.8, 2.507*(g0+g1)/2); g = 4*np.maximum(g0, g1)+1; bx = np.stack([np.minimum(x0, x1)-g, np.minimum(y0, y1)-g, np.maximum(x0, x1)+g, np.maximum(y0, y1)+g], 1); ok &= (bx[:, 0] < s.w) & (bx[:, 2] > 0) & (bx[:, 1] < s.h) & (bx[:, 3] > 0)
        o = np.zeros((n, 16), F32); o[:, 0], o[:, 1], o[:, 2], o[:, 3], o[:, 4], o[:, 5], o[:, 6], o[:, 7] = x0, y0, z0, g0, x1, y1, z1, g1; o[:, 8:11] = col*(f*np.exp(-haze*z0))[:, None]; o[:, 11] = size; o[:, 12:16] = bx; s.L.append(o[ok])
    def glare(s, A, B, r, c):
        """a light too bright for the lens: a small burnt-out heart in a glow that falls off with the square of the distance, no disc. The glow forms in the lens: nearer than 14 m it does not grow any more"""
        g = min(1., float(np.linalg.norm(np.asarray(A, float).reshape(-1, 3)-s.c[0][0], axis=1).min())/14); c = np.asarray(c, float); [s.lights(A, B, r*(k if k == 1 else k*g), c*q*np.array(t)) for k, q, t in ((1, 1, (1, 1, 1)), (3.4, .045, (1, .84, .62)), (10, .0042, (1, .78, .50)), (29, .00028, (1, .72, .44)))]
    def jet(s, k, g, seed, share):
        o = []
        for t in s.t: p, f, u = (q[0] for q in X.JETS[k].at(t)); l = np.cross(u, f); M = np.stack([f, l, u]); o.append(np.c_[M, -M@(p-u*X.CG)].ravel())
        s.J.append(np.r_[o[0], o[1], g, share, seed, 1.].astype(F32))
    def write(s, p, haze):
        q = []
        for e, f, u, t in s.c: q += [*e, 0, *f, 0, *np.cross(f, u), t, *u, 0]
        q += [*s.sun, 0, *s.sune, 0, *SKY, 0, *GND, 0, *haze, s.h/s.w, s.n*7 % 1000, 6, s.now*205., *[0]*8]; cat = lambda L, k: np.concatenate(L) if L else np.zeros((0, k), F32); g, l, j = cat(s.G, 28), cat(s.L, 16), np.array(s.J, F32).reshape(-1, 28); assert len(g) < 65000 and len(l) < 65000
        with open(p, 'wb') as f: [f.write(z.tobytes()) for z in (np.array(q, F32), np.array([len(g), len(l), len(j), 0], np.int32), g.astype(F32), l.astype(F32), j)]
        return len(g), len(l), len(j)

# ------------------------------------------------------------------ what there is to see
def sparks(s, plan, at, t, seed, many=1.):
    """glowing bits thrown out by every charge of a fire plan; t: seconds since the start of the plan at both ends of the shutter"""
    for i, l in enumerate(q for q in open(plan) if q.startswith('charge')):
        c = [float(q) for q in l.split()[1:]]; a = [q-c[7] for q in t]
        if a[1] < 0 or a[0] > 4.5: continue
        r = r0(seed, i); n = int(many*min(900, 60*math.sqrt(c[3]*c[4]*c[5])**.8)); d = r.normal(size=(n, 3)); d[:, 2] = np.abs(d[:, 2])*.9+.15; d = unit(d); v = d*(c[6]*r.lognormal(-.05, .55, n))[:, None]+np.array(c[8:11])*.5; k = r.uniform(.5, 2.2, n)[:, None]; life = r.lognormal(.25, .5, n).clip(.3, 4.5); p0_ = np.array(at)+c[:3]+d*np.array(c[3:6])*.8*r.uniform(.2, 1, n)[:, None]; z0 = at[2]; P = []
        for q in a: q = max(q, 0); g = (1-np.exp(-k*q))/k; P.append(p0_+v*g-UP*9.81*(q-g)/k+np.stack([np.sin(q*7+life*90), np.cos(q*6+life*70), 0*life], 1)*.25*q)
        h = (1-np.maximum(a[1], 0)/life).clip(0, 1); ok = (h > .02) & (P[1][:, 2] > z0-1.5); K = 1150+900*h[ok]**.7; b = 26*h[ok]**.5*np.exp(-15500*(1/K-1/2050)); s.lights(P[0][ok], P[1][ok], r.uniform(.025, .085, n)[ok], b[:, None]*np.stack([np.ones(len(K)), .55*np.exp(-2573*(1/K-1/2050)), .28*np.exp(-7355*(1/K-1/2050))], 1))
def rain(s, m):
    """drops round the camera, hanging in the world: near ones as clear streaks, far ones as a fine veil; bright where the sun or the fire stands behind them; splashes on hard ground"""
    k = stormy.rain(m); e = s.c[0][0]
    if k < .02 or e[2] > 700 or abs(stormy.al(e)) > 3000: return
    keep, OPEN = (s.c, s.t), .46; c = camera(s.n, s.w, OPEN); s.c = [(np.array(c[i:i+3]), np.array(c[i+3:i+6]), np.array(c[i+6:i+9]), c[i+9]) for i in (0, 10)]; t = [float(W(m-OPEN/48)), float(W(m+OPEN/48))]; now = s.now; f = s.c[0][1]; fire = stormy.fire(m); v = s.c[1][0]-s.c[0][0]; fast = min(1., np.linalg.norm(v)/2.)
    for j, (L, n, r_, own) in enumerate((((9, 9, 9), 5200, .0009, .034), ((36, 36, 26), 17000, .0014, .06))):
        L = np.array(L, float); r = r0(77, j); u = r.random((n, 3))*L; q = r.lognormal(0, .28, n); V = np.stack([2.6+r.normal(0, .35, n), -.9+r.normal(0, .35, n), -8.2*q**.5], 1); mid = (s.c[0][0]+s.c[1][0])/2+f*L*.42; P0 = (u+V*(now % 4000)-mid+L/2) % L-L/2+mid; A, B = P0+V*(t[0]-now), P0+V*(t[1]-now); d = unit(P0-e); mu = d@s.sun; g = .19/(12.57*(1.81-1.8*mu)**1.5); ok = (r.random(n) < k)&(P0[:, 2] > 60.05 if e[2] < 90 else np.full(n, True)); edge = 1-np.abs((P0-mid)/L*2).max(1); a = ss(0, .25, edge); col = (np.array([.60, .63, .68])*.30+np.array(SUNE)*(np.minimum(g, .55)*.16+.010)[:, None])*a[:, None]          # a drop is a tiny lens: it shines when the sun is behind it, but it never becomes a lamp
        if fire > 0: h = unit(np.array([TX, 0, TZ+60])-P0); R2 = ((P0-[TX, 0, TZ+60])**2).sum(1); col = col+np.array([1, .42, .10])*(fire/(12.57*R2)*(.03+.30*np.clip((h*d).sum(1), 0, 1)**6))[:, None]
        slow = float(np.clip((t[1]-t[0])/(OPEN/24), .2, 1)); ok &= r.random(n) < .45+.55*slow; s.lights(A[ok], B[ok], (r_*q)[ok], col[ok]*(2.6-1.0*fast)*(.35+.65*slow), own*(1+2.5*fast))          # in slow motion every drop hangs longer in the picture: fewer and fainter ones
    if e[2] < 75:          # splashes
        n = 5200; r = r0(5, int(now*1000//90)); r2 = r0(9)
        for h_ in (0, 1):
            r = r0(5, int(now/.09)-h_); age = now-(int(now/.09)-h_)*.09; x = e[:2]+f[:2]/np.linalg.norm(f[:2])*13+r.uniform(-15, 15, (n, 2)); life = age/.13; ph = r.uniform(0, .3, n); a = life-ph; ok = (a > 0) & (a < 1) & (r.random(n) < k*.8) & stormy.hard(x[:, 0], x[:, 1]); x, a = x[ok], a[ok]; z = np.full(len(x), 60.12); d = r.normal(0, 1, (len(x), 2)); P1 = np.c_[x+d*.012*a[:, None], z+.055*a*(1-a)*4]; mu = unit(P1-e)@s.sun; col = np.array([.6, .63, .68])*.5+np.array(SUNE)*(.19/(12.57*(1.81-1.8*mu)**1.5)*.5+.02)[:, None]; s.lights(P1-[0, 0, .012], P1+[0, 0, .012], .0045, col*(1-a)[:, None]*1.6, .024)
    s.c, s.t = keep
def guns(s, m, now):
    """a shot: a white heart at the mouth, a torn tongue of flame, thin side jets from the muzzle brake; then the gas glows out and a puff of smoke drifts off"""
    A, B, r_, c_ = [], [], [], []; put = lambda a, b, r, c: (A.append(a), B.append(b), r_.append(r), c_.append(c)); R = rounds(); hit = {i for i, *_ in flashes(m)}
    for i, p, d, k in flashes(m):
        r = r0(62, i); u = unit(np.cross(d, UP)); v = np.cross(u, d); side = lambda q: (u*math.cos(q)+v*math.sin(q)); L = k*float(r.uniform(.9, 1.7)); x = np.linspace(.05, L, 7); w = np.cumsum(r.normal(0, .045, (7, 2)), 0)*k; P = p+d*x[:, None]+u*w[:, :1]+v*w[:, 1:]
        put(p-d*.06, p+d*.30*k, .085*k, (34, 27, 17)); put(p+d*.35*L, p+d*.72*L, .34*k, (1.5, .72, .22))
        for j in range(6): q = (j+.5)/6; put(P[j], P[j+1], (.10+.20*math.sin(math.pi*min(1, q*1.25+.08)))*k*float(r.uniform(.7, 1.25)), np.array([1, .70-.34*q, .34-.26*q])*(11*(1-q)**1.1+1.2)*float(r.uniform(.6, 1.3)))
        for q in np.arange(6)*math.pi/3+r.uniform(0, 1): l = k*float(r.uniform(.16, .62)); e = unit(side(q)+d*float(r.uniform(-.25, .75))); put(p-d*.10+e*.05, p-d*.10+e*l*.55, .055*k, (9, 5, 1.8)); put(p-d*.10+e*l*.5, p-d*.10+e*l, .045*k, (3.4, 1.5, .4))
    a = now-R[:, 0]
    for i in np.nonzero((a > 0) & (a < 1.6))[0]:
        p, d, k = R[i, 1:4], R[i, 4:7], float(r0(61, i).lognormal(0, .24)); t = a[i]
        if i not in hit and t < .05: put(p+d*(.2+9*t), p+d*(.7+14*t), .17*k, np.array([2.6, 1.05, .28])*math.exp(-t/.010))          # the gas still glows
        r = r0(63, i); g = 1-math.exp(-t/.16); o = p+np.array([5.2, -1.7, .9])*t*float(r.uniform(.7, 1.3))+r.normal(0, .16, 3)*g*3; x = np.linspace(.15, .5+float(r.uniform(1.2, 3.4))*g, 5); e = 1-abs(np.linspace(-1, 1, 5))**2; s.trail(o+d*x[:, None], .07+(.16+.85*t**.6)*(.55+.45*e), .21*math.exp(-t/.34)*float(ss(0, .012, t)*ss(1.6, .8, t))*(.25+.75*e), (.80, .79, .78), 1.7, 70.+i % 97)
    if A: s.lights(np.array(A), np.array(B), np.array(r_), np.array(c_), np.linalg.norm(np.array(B)-np.array(A), axis=1))
def strokes(s, m):
    """the lightning itself: a white hot core in a violet glow"""
    i, f = stormy.flash(m)
    if f < .03 or not stormy.BOLTS[i][3] or np.linalg.norm(s.c[0][0]-stormy.bolt_at(i)) > 9000: return
    keep, s.c = s.c, [s.c[0]]*2          # a stroke is over in a thousandth of a second: one sharp line even while the camera turns
    A, B, q = stormy.bolt(i); own = np.linalg.norm(B-A, axis=1)/.8; s.lights(A, B, 1.1*q, np.array([1.9, 1.95, 2.3])*26*f*q[:, None]**.5, own, haze=.00008); s.lights(A, B, 9*q, np.array([.42, .46, .95])*.9*f*q[:, None], own, haze=.00008); s.c = keep
HOT = [(-60, 34, 92, 1.25, .55, .8), (-60, 45, 88, 1.25, .5, .5), (-58, 14, 0, 1.05, .40, .7), (-58, 22, -2, 1.05, .38, .45), (-88, -57.4, -8, 1.5, .8, 1.1), (-116, -50.6, 176, 1.25, .5, .7), (-66, -30, 85, 1.25, .5, .9), (-58, -18, 1, 1.05, .38, .3)]          # x, y, direction, height, size, heat
def picture(n, w):
    s = Job(n, w); m, now = s.m, s.now
    for k in (0, 1):          # missiles
        P, i0, i1 = (X.M1, X.M2)[k]; t0 = i0/HZ; end = i1/HZ if k == 0 else float(W(blaze.CLOSE)); life = 4.4; T_ = now-float(W(blaze.CLOSE)); O_ = blaze.close(m)[0]          # the second one bursts behind the camera: its smoke lights up
        if t0 < now < end+life:
            a = np.r_[0, .004, np.geomspace(.012, life, 88)]; t = now-a; t = t[(t > t0) & (t < end)]; t = np.r_[min(now, end), t] if now < end else t
            if len(t) > 1: t = np.unique(t); a = (now-t).clip(0); p, v = sam(k, t); d = np.linalg.norm(p-sam(k, [min(now, end)])[0], axis=1)+(0 if now < end else 99); wob = np.stack([np.sin(t*9+k), np.cos(t*7.3), np.sin(t*5.1+2)], 1)*(.10*a.clip(0, 3)**1.2)[:, None]+UP*.35*a[:, None]; s.trail(p+wob, .10+1.35*a**.55, 9*np.exp(-a/1.2)*ss(life, life*.55, a)*ss(-1, 10, d)*(ss(8, 34, np.linalg.norm(p-TUBE[k][0], axis=1)) if k == 0 and m < 24.3 else 1)*ss(6, 95, np.linalg.norm(p-s.c[0][0], axis=1))**.8, (.93, .92, .91), 1.25, 3.+k, 26*np.exp(-d/1.1)+2.2*np.exp(-(d/4)**2)+.16*np.exp(-d/10)+(26.*float(ss(0, .012, T_)*np.exp(-T_/.055))*np.exp(-(np.linalg.norm(p-O_, axis=1)/80)**2) if k and T_ > 0 else 0))          # flame for the length of the missile, then smoke
            if now < end: f = 1+.18*math.sin(n*12.9+k); (A, v0), (B, v1) = (sam(k, [q]) for q in s.t); x = np.linspace(0, 3.8, 33)[:, None]; s.lights(A-v0*x, B-v1*x, .085+.034*x[:, 0], f*(46*np.exp(-x/.5)+9*np.exp(-x/1.5))*(1+.25*np.cos(x*14))*np.concatenate([1+0*x, .82-.12*x, .58-.145*x], 1)); s.glare(A-v0*.3, B-v1*.3, .14, np.array([26, 20, 12.])*f)
    if stormy.IR[0] < m < stormy.IR[1]:          # engines that ran a moment ago, seen by the infrared eye
        for x, y, a, z, r, e in HOT: p = np.array([[TX+x+2.5*math.cos(math.radians(a)), y+2.5*math.sin(math.radians(a)), TZ+z]]); s.lights(p, p, r, np.array([1., 1., 1.])*e)
    for i, f in enumerate(FL):          # flares
        a1 = now-float(W(f[1])); burn = 2.35+.25*math.sin(i*5.1)
        if 0 < a1 < burn+1.6:
            q = [max(z-float(W(f[1])), 0) for z in s.t]; (x0, y0, z0, _), (x1, y1, z1, _) = (s.cam(flare(f, [z]), j) for j, z in enumerate(q)); go = float(np.hypot(x1/z1-x0/z0, y1/z1-y0/z0)[0]) if min(z0[0], z1[0]) > .4 else 99.          # way on the screen: in a fast pan the streak of the flare is enough, a glow in its smoke would only make dots
            a = np.linspace(max(0, a1-2.6), min(a1, burn), 34); g = a1-a; s.trail(flare(f, a), .10+.80*g**.62, 2.6*np.exp(-g/.9)*ss(2.6, 1.6, g)*ss(0, .05, g), (.95, .95, .96), 1., 20.+i, 12/(1+(go/7)**2)*np.exp(-g/.03))
            if a1 < burn: b = float(ss(0, .05, a1)*ss(burn, burn-.35, a1))*(1+.25*math.sin(n*17.3+i*3)); s.glare(flare(f, [q[0]]), flare(f, [q[1]]), .13, np.array([70, 58, 42.])*b)
    if 35.1 < m < X.HIT+.1: t = np.unique(now-np.linspace(0, .7, 40)); a = now-t; s.trail(bomb(t)+0., .10+.35*a, .55*float(ss(35.15, 35.4, m))*np.exp(-a/.3), rag=.6, seed=40.)
    e = s.c[0][0]
    for k in range(3):          # vapour over the wings and whirls off their tips
        J = X.JETS[k]; i = int(np.clip(now*HZ, 0, len(J.load)-1)); d = np.linalg.norm(J.P[i]-e)
        if d > 1500: continue
        g = float(X.blur(J.load[max(0, i-60):i+61], .04)[min(60, i)]); q = float(ss(5.6, 13.5, g)); lit = float(sunny(J.P[i][None], s.sun)[0])
        if q > .02 and d < 700: s.jet(k, q, 3.7*k, lit*1.25)          # fine drops throw more light about than smoke
        t = np.unique((now-np.r_[0, np.geomspace(.006, 1.1, 46)]).clip(0)); a = now-t; L = np.interp(t*HZ, np.arange(len(J.load)), J.load); th = ss(4.6, 9.5, L)*np.exp(-a/.42)*ss(1.1, .7, a)
        if th.max() > .02: [s.trail(P, .017+.075*a**.6, .55*th*ss(0, .012, a)*(.40+.60*(.5+.5*np.sin(t*37+k+i)*np.sin(t*13.7+2*i))**.7)*ss(3, 42, np.linalg.norm(P-e, axis=1))**.75, rag=1., seed=50.+k+i, lit=lit) for i, P in enumerate(onjet(k, t, x)-UP*a[:, None]*1.2+np.stack([np.sin(t*41+k), np.cos(t*29+1), np.sin(t*35+2)], 1)*(.055*a**.8)[:, None] for x in ((-3.6, 6.35, 2.78), (-3.6, -6.35, 2.78)))]          # thin, torn, and nearly gone close to the lens: a thread of vapour, no rope
    if 30.4 < m < 38:          # tracers
        R = rounds(); a = [q-R[:, 0] for q in s.t]; ok = (a[1] > 0) & (a[0] < 2.6); R = R[ok]
        if len(R): P = [R[:, 1:4]+R[:, 4:7]*(930*(1-np.exp(-.22*q[ok].clip(0)))/.22)[:, None]-UP*(4.9*q[ok].clip(0)**2)[:, None] for q in a]; b = ss(2.6, 1.9, a[1][ok]); s.lights(P[0]-R[:, 4:7]*5*(a[0][ok] > .01)[:, None], P[1], .05, np.array([95, 26, 5.])*b[:, None], 5.)
        guns(s, m, now)
    for name, seed in (('hit', 1), ('burst1', 2)):
        p = HERE+'/8_work/simulations/fire/'+name
        if os.path.exists(p+'/plan.txt') and os.path.exists(p+'/start.txt'): t0 = float(open(p+'/start.txt').read()); t = [q-t0 for q in s.t]; -1 < t[1] < 8 and sparks(s, p+'/plan.txt', np.loadtxt(p+'/at.txt'), t, seed)
    p = HERE+'/8_work/simulations/fire/burst1'; t = now-X.M1[2]/HZ          # the first burst starts with a hard flash at the moment the missile gets there
    if -.004 < t < .3: q = np.loadtxt(p+'/at.txt')[None]; s.glare(q, q, 1.5, np.array([85, 78, 66.])*math.exp(-max(t, 0)/.035))
    o, _ = blaze.close(m); q = HERE+'/8_work/simulations/fire/burst1/plan.txt'; t = [z-float(W(blaze.CLOSE)) for z in s.t]; -.1 < t[1] < 3 and sparks(s, q, o, t, 91, 2.5)
    rain(s, m); strokes(s, m); return s
if __name__ == '__main__':
    opt = dict(q.split('=', 1) for q in sys.argv[1:] if '=' in q); out = sys.argv[2]; os.makedirs(out, exist_ok=True); w = int(opt.get('w', 1920)); J = []; haze = [float(q) for q in opt.get('haze', '.62,.56,.48,.00012').split(',')]
    for n in (int(q) for q in opt['only'].split(',')):
        s = picture(n, w); p = '%s/j%04d.bin' % (out, n); c = s.write(p, haze)
        if sum(c): J.append('w%04d\t%s\t%s' % (n, p, '%s/z%04d.f32' % (opt['z'], n) if 'z' in opt else '-'))
    open(out+'/wisp.txt', 'w').write('\n'.join(J)+'\n'); J and on_card('wisp', w, int(w*804/1920)//2*2, out+'/wisp.txt', out, opt.get('subs', 6))
