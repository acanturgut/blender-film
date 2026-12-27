"""The ocean, in the ship's frame: the ship sits at the origin heading +x while the water streams aft at V.
Elfouhaily wind sea plus a long swell, split over FFT cascades; whitecaps born where the real crests fold, then left behind to fade;
linear Kelvin wake of the hull; breaking bow wave, hull wash, stern boil and spray. Waves too small for the mesh become roughness."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, os
import numpy as np
import layout as L, seaway

G, V = 9.81, 15.0                                   # ship speed, about 30 knots
U10, OMEGA, WIND = 12.5, .92, math.radians(202)     # wind speed, inverse wave age, heading the waves travel to
SWELL = (2.6, 175., math.radians(160))              # significant height, wavelength, heading
# tile size, shortest and longest wave, map rotation, grid, choppiness; the tiles share no common length, so no repeat shows
BANDS = [(1913., 46., 420., .0, 512, 1.25), (463., 3.6, 46., .61, 2048, 1.28), (39.7, .92, 3.6, 1.02, 512, 1.05), (9.7, .22, .92, -.87, 512, .9), (2.31, .055, .22, .35, 256, .8)]
F32 = np.float32
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))

def spectrum(k):
    """Elfouhaily et al. 1997 omnidirectional elevation spectrum"""
    km, cm = 370., .23; k0 = G/U10**2; kp = k0*OMEGA**2; cp = U10/OMEGA; c = np.sqrt(G/k*(1+(k/km)**2)); us = U10*math.sqrt((.8+.065*U10)*1e-3)
    gam = 1.7+6*math.log10(max(OMEGA, 1)); sig = .08*(1+4*OMEGA**-3); q = np.sqrt(k/kp); Lpm = np.exp(-1.25*(kp/k)**2); Jp = gam**np.exp(-(q-1)**2/(2*sig**2))
    Bl = .5*.006*math.sqrt(OMEGA)*cp/c*Lpm*Jp*np.exp(-OMEGA/math.sqrt(10)*(q-1)); am = .01*(1+(1 if us < cm else 3)*math.log(us/cm)); Bh = .5*am*cm/c*np.exp(-.25*(k/km-1)**2)*Lpm; return (Bl+Bh)/k**3
_lam = np.geomspace(.004, 500, 600); _k = 2*math.pi/_lam; _y = _k*_k*spectrum(_k)*_k                     # slope variance per log wavelength
_ms = np.concatenate([[0], np.cumsum(.5*(_y[1:]+_y[:-1])*np.diff(np.log(_lam)))])
def mss(lam):
    """mean square slope of all waves shorter than lam"""
    return np.interp(np.log(lam), np.log(_lam), _ms)

class Band:
    def __init__(s, size, lo, hi, rot, n, chop, seed):
        s.L, s.lo, s.hi, s.rot, s.n, s.chop = size, lo, hi, rot, n, chop; r = np.random.default_rng(seed); f = np.fft.fftfreq(n, 1/n)*2*math.pi/size; kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); k[0, 0] = 1; lam = 2*math.pi/k
        ang = lambda h: (np.arctan2(ky, kx)-(h-rot)+math.pi) % (2*math.pi)-math.pi; fan = lambda a, p: np.where(np.abs(a) < math.pi/2, np.maximum(np.cos(a), 0)**(2*p)/np.sqrt(math.pi/(p+.25)), 0)
        kp = G/U10**2*OMEGA**2; p = 1+4.5*np.exp(-np.log(k/kp)**2/1.6); P = spectrum(k)/k*fan(ang(WIND), p)                  # long-crested at the peak, short-crested ripples
        if hi > SWELL[1]: ks = 2*math.pi/SWELL[1]; P = P+SWELL[0]**2/16*np.exp(-((k-ks)/(.15*ks))**2/2)/(math.sqrt(2*math.pi)*.15*ks)/k*fan(ang(SWELL[2]), 11.)
        P = np.where((lam >= lo) & (lam < hi), P, 0); P[0, 0] = 0; h0 = np.sqrt(P*(2*math.pi/size)**2/2)*(r.standard_normal((n, n))+1j*r.standard_normal((n, n)))/math.sqrt(2)
        s.var = float((np.abs(h0)**2).sum()*2); neg = np.conj(np.roll(h0[::-1, ::-1], 1, (0, 1))); s.S = (h0, neg, np.sqrt(G*k), k, kx, ky); s.C = None
        s.levels = max(1, int(math.log2(n))-3)
    def wave(s, t, S): h0, neg, w, *_ = S; e = np.exp(-1j*w*t).astype(np.complex64); return h0.astype(np.complex64)*e+neg.astype(np.complex64)*np.conj(e)
    def fields(s, t):
        """height and horizontal displacement as filtered pyramids"""
        *_, k, kx, ky = s.S; h = s.wave(t, s.S); m = s.n**2; a = np.fft.ifft2(h+1j*(1j*kx/k).astype(np.complex64)*h)*m; b = np.fft.ifft2((1j*ky/k).astype(np.complex64)*h)*m; return [pyramid(q, s.levels) for q in (a.real.astype(F32), a.imag.astype(F32)*s.chop, b.real.astype(F32)*s.chop)]
    def height(s, t): return (np.fft.ifft2(s.wave(t, s.S)).real*s.n**2).astype(F32)
    def fold(s, t):
        """Jacobian of the surface: small where a crest is folding over"""
        m = min(1024, s.n)
        if s.C is None: i = np.r_[0:m//2, s.n-m//2:s.n]; s.C = tuple(q[np.ix_(i, i)] for q in s.S)
        *_, k, kx, ky = s.C; h = s.wave(t, s.C); q = m*m*s.chop; c = np.fft.ifft2((-kx**2/k-1j*ky**2/k).astype(np.complex64)*h)*q; d = np.fft.ifft2((-kx*ky/k).astype(F32)*h).real*q; return ((1+c.real)*(1+c.imag)-d*d).astype(F32)

def pyramid(a, n=9):
    out = [a]
    while len(out) < n and out[-1].shape[0] > 8: q = out[-1]; out.append((q[::2, ::2]+q[1::2, ::2]+q[::2, 1::2]+q[1::2, 1::2])/4)
    return out
def sample(maps, u, v):
    """bilinear lookup of wrapped square maps whose texel centres sit at (i+.5)/n"""
    n = maps[0].shape[0]; x, y = u*n-.5, v*n-.5; i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = (x-i).astype(F32), (y-j).astype(F32); i %= n; j %= n; i1, j1 = (i+1) % n, (j+1) % n
    a, b, c, d = j*n+i, j*n+i1, j1*n+i, j1*n+i1; wa, wb, wc, wd = (1-fx)*(1-fy), fx*(1-fy), (1-fx)*fy, fx*fy; return [m.ravel()[a]*wa+m.ravel()[b]*wb+m.ravel()[c]*wc+m.ravel()[d]*wd for m in maps]
def mip(P, u, v, texel, spacing):
    """sample a list of pyramids at the resolution the local mesh can carry"""
    lev = np.clip(np.log2(np.maximum(spacing/texel, 1e-6))+.35, 0, len(P[0])-1.001); i0 = lev.astype(int); fr = (lev-i0).astype(F32); out = [np.zeros(len(u), F32) for _ in P]
    for k in range(int(i0.max())+2):
        for q, w in ((i0 == k, 1-fr), (i0+1 == k, fr)):
            if k < len(P[0]) and q.any():
                for o, r in zip(out, sample([p[k] for p in P], u[q], v[q])): o[q] += r*w[q]
    return out

# ------------------------------------------------------------------ Kelvin wake of the hull (thin-ship theory, solved by FFT)
KW = dict(nx=4096, ny=2048, d=.8, x0=-2500.)
def kelvin(kind=''):
    f = HERE+'/7_textures/kelvin%s.npy' % (kind and '_'+kind)
    if os.path.exists(f): return np.load(f)
    nx, ny, d, x0 = KW['nx'], KW['ny'], KW['d'], KW['x0']; x = x0+np.arange(nx)*d; kx = np.fft.fftfreq(nx, d)*2*math.pi; ky = np.fft.fftfreq(ny, d)*2*math.pi; KX, KY = np.meshgrid(kx, ky); K = np.hypot(KX, KY); K[0, 0] = 1
    zs = np.arange(-.7, -11, -1.4) if not kind else np.arange(-.35, -6.3, -.7); H = np.zeros((ny, nx), complex); ds = 1.4 if not kind else .7
    for z in zs:
        b = np.array([L.half(1, X, z)[1] if -158 <= X <= 156 else 0 for X in x]) if not kind else np.interp(x, HX, [np.interp(z, HZ, q) for q in HYZ.T], left=0, right=0); t = float(np.interp(XS-1, x, np.where(x < XS+37, np.interp(x, HX, HY), 0))) if not kind else float(np.interp(XS+2, HX, HY)); b = np.where(x < XS-1, t*ss(XS-1-172*KL, XS-1, x), b)      # dry transom: the hollow behind it closes slowly
        m = -2*V*np.gradient(b, d); H += (np.fft.fft(m)[None, :]/d*d)*np.exp(K*z)*ds
    eps = .035; w = V*KX+1j*eps*np.sqrt(G*K)                               # small damping selects waves trailing aft
    eta = -1j*KX*V*H/(G*K-w**2)*np.exp(-(K/2.6)**2); eta[0, 0] = 0; e = np.fft.ifft2(eta).real/d; e = np.fft.fftshift(e, 0)
    e *= (ss(x0, x0+500, x)*(1-ss(500, 760, x)))[None, :]; np.save(f, e.astype(F32)); return e.astype(F32)
def grid_sample(m, x, y):
    u, v = (x-KW['x0'])/KW['d'], y/KW['d']+KW['ny']/2; ok = (u > 1) & (u < KW['nx']-2) & (v > 1) & (v < KW['ny']-2); u, v = np.clip(u, 0, KW['nx']-2), np.clip(v, 0, KW['ny']-2)
    i, j = u.astype(np.int64), v.astype(np.int64); fx, fy = (u-i).astype(F32), (v-j).astype(F32); n = KW['nx']; r = m.ravel(); return np.where(ok, r[j*n+i]*(1-fx)*(1-fy)+r[j*n+i+1]*fx*(1-fy)+r[(j+1)*n+i]*(1-fx)*fy+r[(j+1)*n+i+1]*fx*fy, 0)

# ------------------------------------------------------------------ white water made by the ship
HX = np.linspace(-158, 156, 400); HZ = np.arange(-7., 9.1, 1.); HYZ = np.array([(lambda q: np.interp(HX, q[:, 0], q[:, 1], right=0))(np.array([L.half(1, X, z+.2)[:2] for X in np.linspace(-158, 156, 300)])) for z in HZ]); HY = HYZ[7].copy()
SGT = SGV = PLT = None
XS, KL, KA, KW_, OX, OY, RISE, DIG, BL = -157., 1., 1., 20., 0., 0., seaway.rise, seaway.dig, (2.6, 3.2, 70.)                  # of the ship in hand: transom, length scale, strength of the bow wave, half width of the stern wake, place in the formation, movement
def swell(x, y, t): return seaway.swell(x+OX, y+OY, t)
def use(h): globals().update(h.g)
def now(t, ships=()):
    """see tide(); with several ships every one keeps its own tables"""
    for h in ships: use(h); tide(t); h.g.update({k: globals()[k] for k in ('HY', 'BOW', 'CX', 'CY', 'SGT', 'SGV')})
    if ships: use(ships[0])
    else: tide(t)
def tide(t):
    """waterline, stem and strength of the bow wave for this moment: the ship pitches, heaves and rolls through the water"""
    global HY, BOW, CX, CY, SGT, SGV
    z = swell(HX, 0., t)-RISE(HX, t); q = np.clip(z-HZ[0], 0, len(HZ)-1.01); i = q.astype(int); f = q-i; j = np.arange(len(HX)); HY = HYZ[i, j]*(1-f)+HYZ[i+1, j]*f; e = float(z[-1]); BOW = 154.5+(1.9*(e/4.) if e > 0 else .5*e)
    CX = np.linspace(BOW, BOW-384.5, 700); CY = np.maximum.accumulate(crest(CX)); SGT = np.arange(t-24, t+3, .05); d = np.array([DIG(k) for k in SGT]); SGV = np.clip(1+.13*d[:, 0]+.24*np.maximum(d[:, 1], 0), .30, 2.5)
def hull_y(x): return np.interp(x, HX, HY, left=0, right=0)
def vnoise(x, y, seed=0):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = (x-i).astype(F32), (y-j).astype(F32); fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
    def h(a, b): q = (a*374761393+b*668265263+seed*1274126177) & 0xffffffff; q = ((q ^ (q >> 13))*1274126177) & 0xffffffff; return (((q ^ (q >> 16)) & 0xffff)/65535.).astype(F32)
    return (h(i, j)*(1-fx)+h(i+1, j)*fx)*(1-fy)+(h(i, j+1)*(1-fx)+h(i+1, j+1)*fx)*fy
def fbm(x, y, seed=0, o=4):
    s = 0; a = .5
    for k in range(o): s = s+a*vnoise(x, y, seed+k); x, y, a = x*2.03+17.1, y*2.03-9.7, a*.5
    return s/(1-.5**o)
BOW = 154.5                                                     # where the stem cuts the water
def crest(x):
    """lateral position of the breaking bow wave: hugs the hull, then peels away"""
    d = (BOW-x)/KL; return hull_y(np.minimum(x, 153))+.5+KL*np.where(d > 0, 2.4*(1-np.exp(-np.maximum(d, 0)/9))+.235*np.maximum(0, d-16)-.00020*np.maximum(0, d-16)**2, 0)
CX = np.linspace(BOW, -230, 700); CY = np.maximum.accumulate(crest(CX))
def bow_ridge(d): return KA*(3.3*(1-np.exp(-np.maximum(d, 0)/4./KL))*np.exp(-np.maximum(d, 0)/36./KL)+.85*np.exp(-np.maximum(d, 0)/120./KL))*ss(-1.5, 3., d)

def wash(x, y, t):
    """density of foam (0..1.6), bubbles below the surface, smoothing of small waves; patterns travel with the water"""
    a, wx = np.abs(y), x+V*t; s = np.where(y > 0, 0, 40); jit = fbm(wx/8., y/6.+s, 3); big = fbm(wx/44., y/30.+s, 11); fine = fbm(wx/2.6, y/2.2+s, 5)
    aa = a+(jit-.5)*4.6*ss(BOW-6, BOW-64.5*KL, x)+(fine-.5)*1.2; xs = np.interp(aa, CY, CX); age = np.maximum(0, xs-x)/V; dist = BOW-xs; inside = (aa < np.interp(x, CX[::-1], CY[::-1])+.6) & (x < BOW+1)
    power = np.exp(-np.maximum(0, dist-12)/105./KL)*np.clip(.45+.55*surge(t-dist/V-age), .5, 1.6); bow = np.where(inside, power*(1.45*np.exp(-age/1.3)+.80*np.exp(-age/5.5)*(.35+1.3*jit)+.40*np.exp(-age/16.)*(.2+1.5*big)), 0)
    dh = a-hull_y(np.clip(x, XS, 153)); wd = 1.6+.052*np.maximum(0, 153-x)*(.45+1.1*big); side = np.where((x > XS-5) & (x < BOW), np.exp(-(np.maximum(0, dh)/wd)**1.3)*(.62+.85*jit)*ss(BOW, 143, x)*np.clip(.35+.65*surge(t-(BOW-x)/V), .4, 1.5), 0)
    d = np.maximum(0, XS-x); w = KW_+.115*d**.87+(big-.5)*(3+.05*np.minimum(d, 400)); q = a/w; prof = ss(1.12, .80, q+(jit-.5)*.12); rows = .58+.42*np.cos(q*math.pi*2.05)**2+.40*np.exp(-((q-.92)/.10)**2)
    st = np.where(x < XS+7, prof*rows*(1.35*np.exp(-d/110./KL)+.78*np.exp(-d/430./KL)+.34*np.exp(-d/2000./KL)*(.35+1.3*fbm(wx/120., y/16., 23)))*(.45+1.1*fbm(wx/17., y/5.5, 21))*(1-ss(60, 500, d)*(1-ss(.30, .62, fbm(wx/38., y/11., 25)))*.75)*ss(XS+7, XS-7, x), 0)
    foam = np.clip(np.maximum(bow, side)+st, 0, 1.6); aer = np.clip(np.where(inside, power*np.exp(-age/10.)*.95, 0)+side*.75*ss(XS-33, XS+27, x)+ss(XS+22, XS-8, x)*ss(1.25, .7, q)*(.98*np.exp(-d/560.)+.45*np.exp(-d/3400.)), 0, 1)
    calm = np.clip(ss(XS+47, XS-18, x)*ss(1.35, .75, q)*np.exp(-d/6000.)*.85+np.where(inside, .40*np.exp(-age/7.)*ss(XS+7, XS+97*KL, x), 0), 0, 1); return foam.astype(F32), aer.astype(F32), calm.astype(F32)

ZT = np.arange(0., 18.); XT = np.linspace(20, 166, 293)
def _breadth(): X = np.linspace(20, 156, 300); return np.array([(lambda q: np.interp(XT, q[:, 0], q[:, 1], right=0))(np.array([L.half(1, a, z) for a in X])) for z in ZT], F32)
HT = _breadth()
def hull_at(x, z, t=None):
    """half breadth of the flared bow at a height above the sea"""
    if t is not None: z = z-RISE(np.asarray(x), t)
    u, v = np.clip((x-20)/146*292, 0, 291.99), np.clip(z, 0, 16.99); i, j = u.astype(int), v.astype(int); fx, fy = u-i, v-j; return HT[j, i]*(1-fx)*(1-fy)+HT[j, i+1]*fx*(1-fy)+HT[j+1, i]*(1-fx)*fy+HT[j+1, i+1]*fx*fy
def surge(t): return np.interp(t, SGT, SGV) if SGT is not None else np.ones(np.shape(t))          # the bow digs into swell after swell
def ridge(x, sg, t, far=False):
    """height, crest position, width and outward throw of the breaking bow wave; from far away an even band, else its lumps read as a row of teeth"""
    d = BOW-x; wx = x+V*t; s = np.where(sg > 0, 0., 40.); lump = fbm(wx/7.5, s+d/45., 51, 3); fing = fbm(wx/2.6, s*1.7+d/9., 57, 4)
    if far: lump = .36+.28*fbm(wx/19., s+d/45., 51, 2); fing = .35+.3*fing
    H = bow_ridge(d)*surge(t-np.maximum(d, 0)/V)*(.40+.95*lump+.35*fing)
    return H, crest(x)+(lump-.5)*2.2*ss(3, 30, d), .95+.045*np.maximum(d, 0), H*(.25+.65*fing)

def turmoil(x, y, t, foam, spacing, bow=None):
    """height and sideways throw of broken water: the plunging bow wave and cauliflower turbulence inside the foam"""
    a, sg, wx = np.abs(y), np.sign(y)+(y == 0), x+V*t; dz, dy, lip = (np.zeros(len(x), F32) for _ in range(3)); d = BOW-x; m = (foam > .03) | ((d > -4) & (d < 130) & (np.abs(a-crest(x)) < 16) | ((x > 58) & (x < 176) & (a < 40) & (bow is not None)))
    if not m.any(): return dz, dy, lip
    x, a, sg, wx, d, f, sp = x[m], a[m], sg[m], wx[m], d[m], foam[m], spacing[m]; s = np.where(sg > 0, 0, 40.); H, c, w, T = ridge(x, sg, t, bow is None)
    if bow is None: q = 3.4*sp; H, T, c, w, sp = H*(.62+.38*np.minimum(1, w/q)), T*np.minimum(1, w/q), c+.35*np.maximum(q-w, 0), np.maximum(w, q), sp*1.5          # wider than the mesh rows are apart, or the crest falls between them
    u = (a-c)/w
    shape = np.where(u < 0, .30+.70*np.exp(-(1.05*u)**2), np.exp(-(1.55*u)**2)); q = np.exp(-(np.where(u < 0, 1.3, 1.9)*u)**2); z = H*shape-.35*H*np.exp(-((u-1.5)/.6)**2); tear = fbm(wx/1.25, (a+z)/1.05+s+t*.5, 63, 4); throw = T*q*(.15+1.75*tear); z = z*(.80+.42*tear*q); lp = np.exp(-np.maximum(d, 0)/95.)*np.exp(-(np.where(u < 0, .75, 1.25)*u)**2)*(d > -1.5)
    boost = np.clip(q*np.exp(-np.maximum(d, 0)/60.)*1.25*(d > -2)+1.25*np.exp(-np.maximum(0, XS+2-x)/75./KL)*(x < XS+7)+.28, 0, 1.4)*np.clip(np.maximum(f, lp)*1.15, 0, 1); out = np.zeros_like(z)
    if bow:
        w_ = bow.mask(x, a, t); h_, air = bow.sample(x, sg*a, t); z = z*(1-w_)+h_*w_; throw = throw*(1-w_); lp = lp*(1-w_)+np.clip(air*1.35, 0, 1)*w_; boost_ = 1-.62*w_*(1-np.clip(air*1.2, 0, 1))
    else: boost_ = 1.
    for k, (l, A) in enumerate(((3.9, .60), (1.9, .55), (.95, .40), (.47, .24), (.23, .125), (.11, .060), (.055, .028))):
        k_ = ss(l/1.6, l/3.4, sp); i = k_ > .01
        if i.any(): n = A*(boost*boost_)[i]*k_[i]*(np.abs(2*vnoise(wx[i]/l+k*7.7, (a[i]+z[i]*.8)/l+s[i]+t*.35*(k-2), 60+k)-1)-.33); z[i] += n; out[i] += n*1.1*q[i]
    dz[m] = z; dy[m] = (throw+out)*sg; lip[m] = lp; return dz, dy, lip

# ------------------------------------------------------------------ spray: every drop follows a closed-form flight with drag, so any frame can be made alone
def spray(t, n=420000, seed=1, fine=False):
    """drops torn off the lip of the bow wave: position, velocity, radius, share of the mist"""
    r = np.random.default_rng(seed); fuzz = r.random(n) < (.50 if fine else 0.); life = np.where(fuzz, .35+.5*r.random(n), 1.1+(2.3 if fine else 1.2)*r.random(n)); ph = r.random(n)*life; age = np.mod(t+ph, life); cyc = np.floor((t+ph)/life).astype(np.int64); I = np.arange(n); rnd = lambda k: np.modf(np.abs(np.sin(I*12.9898+cyc*78.233+k*37.719+seed)*43758.5453))[0]; u1, u2, u3, u4, u5 = (rnd(k) for k in range(5)); tb = t-age
    d = -np.log(1-u1*.985)*np.where(fuzz, 26., 15.)*KL-.8; sg = np.where(r.random(n) < .5, 1., -1.); x0 = BOW-d; H, c, w, T = ridge(x0, sg, tb); e = np.sqrt(np.maximum(H, .02)/3.); wx = x0+V*tb; jet = ss(.46, .80, fbm(wx/2.3, np.where(sg > 0, 0., 40.)+tb*.6, 71, 4)); gust = np.where(fuzz, .35, .30+1.55*jet); side = np.where(fuzz, (u2-.42)*2.6*w, T*.8+(u2-.5)*.9); y0 = np.maximum(c+side, hull_at(x0, H, t)+.1); f = np.exp(-(np.where(side > 0, 1.2, .8)*side/w)**2)
    v0 = np.stack([-V*(.40+.45*u3), sg*(.8+6.6*u4*e)*np.where(fuzz, .5, 1.), (1.0+9.2*u5**1.35*e)*gust], -1); wind = np.array([-(V+7.), 0., 0.]); kind = r.random(n); rad = np.where(kind < .06, .013+.017*r.random(n), np.where(kind < .40, .006+.007*r.random(n), .0025+.0035*r.random(n))); td = (np.where(fuzz, .25, .45+1.3*r.random(n)) if fine else np.clip(rad*75., .18, 2.2))[:, None]
    g = np.array([0, 0, -G]); term = wind+g*td; ex = np.exp(-age[:, None]/td); p0 = np.stack([x0, sg*y0, H*np.where(fuzz, f, .95)], -1); p = p0+term*age[:, None]+(v0-term)*td*(1-ex); swell_ = swell(p[:, 0], p[:, 1], t); v = term+(v0-term)*ex; p[:, 2] += 0; ok = (p[:, 2] > -.4) & (np.abs(p[:, 1]) > hull_at(p[:, 0], p[:, 2]+swell_, t)+.05) & (H > .22) & (fuzz | (r.random(n) < .12+1.2*jet)); q = np.clip(1.-age/life, 0, 1); share = np.where(fuzz, 1.5*e, (.35+1.3*jet)*e*q**.7/(.5+1.5*age))
    p[:, 2] += swell_; return p[ok].astype(F32), v[ok].astype(F32), (rad*np.clip(1.2-age/life, 0, 1)**.4)[ok].astype(F32), share[ok].astype(F32)
MB = dict(dx=.2, lo=(58., -42., -5.), n=(580, 420, 130))
def mist(t, P=None, n=600000, shutter=.4/24, box=None):
    """extinction (1/m) of the spray cloud on a grid, smeared over the open shutter; P: extra drops (position, velocity, radius, share)"""
    p, v, r, w = spray(t, n, 5, True); w = w*.45
    if P: p, v, w = np.concatenate([p, P[0]]), np.concatenate([v, P[1]]), np.concatenate([w, P[3]*P[4]])
    p = p+v*(np.random.default_rng(3).random(len(p))-.5)[:, None]*shutter; dx, lo, N = (box or MB)['dx'], (box or MB)['lo'], (box or MB)['n']; w = w*(.2/dx)**3; q = ((p-np.array(lo))/dx); i = np.floor(q).astype(np.int64); ok = ((i >= 0) & (i < np.array(N))).all(1); i = i[ok]; H = np.bincount((i[:, 0]*N[1]+i[:, 1])*N[2]+i[:, 2], w[ok], N[0]*N[1]*N[2]).reshape(N).astype(F32); K = H.copy()
    for ax in range(3): H = (np.roll(H, 1, ax)+2*H+np.roll(H, -1, ax))/4
    B = H.copy()
    for d in (2, 4):                                                    # fine drops hang in the air behind the heavy ones
        for ax in range(3): B = (np.roll(B, d, ax)+2*B+np.roll(B, -d, ax))/4
        B = np.maximum(B, .8*np.roll(B, -d, 0))
    H = (.72*H+.28*B)*.105; e = [ss(0, 10, np.minimum(np.arange(k), np.arange(k)[::-1])).astype(F32) for k in N]; H = H*e[0][:, None, None]*e[1][None, :, None]*e[2][None, None, :]; return np.where(H < .010, 0, np.minimum(H, 6.)).astype(F32)

# ------------------------------------------------------------------ simulated bow wave (bow.glsl): surface, foam and torn water, 24 frames a second
def _stem():
    X = np.linspace(100, 156.5, 200); z = np.arange(-4., 16.); return z, np.array([(lambda q: q[q[:, 1] > .02, 0].max())(np.array([L.half(1, a, k)[:2] for a in X])) for k in z])
STEM = _stem()
TAIL = 14.                                                              # behind this distance from its rear face the recording is carried on aft with the stream
def chop(y, t, q): return .30*np.sin(t*1.67+1.3-.05*y+q)+.16*np.sin(t*5.1+.42*y+2*q)+.12*np.sin(t*8.3-.77*y+1+3*q)+.08*np.sin(t*13.7+1.3*y+5*q)
class Bow:
    """recordings of the plunging bow, port and starboard; the solver used a blunter bow; blunt() is that extra width, taken off again here so the water touches the real hull"""
    X1, Y1, WARM = 176., 34., 4.
    def __init__(s, base):
        import json; s.r, s.c = {}, {}
        for sg, k in ((1, 'L'), (-1, 'R')):
            k = k if os.path.exists(base+k+'.log') and 'META' in open(base+k+'.log').read() else 'L'; j = json.load(open(base+k+'.json')); m = [l for l in open(base+k+'.log') if l.startswith('META')]; m = m[-1].split() if m else j['meta'].split(); s.r[sg] = dict(path=base+k, nx=int(m[1]), ny=int(m[2]), x0=float(m[3]), y0=float(m[4]), dx=float(m[5]), n=len([f for f in os.listdir(base+k) if f[0] == 's']), t0=j['t0'], q=j['seed'], side=j['side'], mo=np.fromfile(base+k+'.motion', F32).reshape(-1, 3)[:, 0])
    def level(s, r, x, y, ts): u = ts-(s.X1-x)/V; return np.interp(u*96., np.arange(len(r['mo'])), r['mo'])+chop(y, u, r['q'])      # what the solver was fed, carried aft with the stream
    def blunt(s, x, z, t): d = np.maximum(np.interp(z-RISE(np.asarray(x), t), *STEM)-x, 0); return BL[0]*(1-np.exp(-d/BL[1]))*np.exp(-d/BL[2])
    def when(s, t, sg): r = s.r[sg]; return min(max((t-r['t0'])*24-1, 0), r['n']-1.001)
    def field(s, sg, f):
        r = s.r[sg]
        if (r['path'], f) not in s.c:
            a = np.fromfile('%s/s%04d.f32' % (r['path'], f), F32).reshape(r['nx'], r['ny'], 4); X = r['x0']+np.arange(r['nx'])*r['dx']; Y = r['y0']+np.arange(r['ny'])*r['dx']; h = a[..., 0]; bad = h < -6.4; lev = s.level(r, X[:, None], Y[None], s.WARM+(f+1)/24); d = np.where(bad, 0, h-lev); w = (~bad).astype(F32)
            for _ in range(40): q = sum(np.roll(d*w, k, 1) for k in (-1, 1))+.35*sum(np.roll(d*w, k, 0) for k in (-1, 1)); c = sum(np.roll(w, k, 1) for k in (-1, 1))+.35*sum(np.roll(w, k, 0) for k in (-1, 1)); m = (w == 0) & (c > 0); d = np.where(m, q/np.maximum(c, .3), d); w = np.where(m, 1, w)          # carry the edge value under the hull
            g = lambda q, k: q if not k else g((np.roll(q, 1, 0)+np.roll(q, -1, 0)+np.roll(q, 1, 1)+np.roll(q, -1, 1)+2*q)/6, k-1); s.c[r['path'], f] = (g(d, 4).astype(F32), g(np.where(bad, 0, a[..., 1]), 2).astype(F32)); s.c = dict(list(s.c.items())[-200:]) if len(s.c) < 230 else dict(list(s.c.items())[-150:])
        return s.c[r['path'], f]
    def mask(s, x, a, t=None):
        x0 = s.r[1]['x0']
        if t is None: return ss(s.X1-1.5, s.X1-9, x)*ss(x0+3, x0+24, x)*ss(s.Y1-.7, s.Y1-8., a)                  # drops thin out towards the rear face
        back = np.maximum(x0+TAIL-x, 0); return ss(s.X1-1.5, s.X1-9, x)*ss(s.Y1-.7, s.Y1-8., a-.235*back)*np.exp(-back/26.)*ss(48, 34, back)*ss(-.05, .5, t-s.r[1]['t0']-(x0+TAIL-x)/V)          # just after the recording starts it fades out along the stream; a cut at its rear face is a step in the water
    def sample(s, x, y, t):
        """height above the undisturbed sea and share of air, port and starboard"""
        xe = s.r[1]['x0']+TAIL; a, out = np.abs(y), np.zeros((2, len(x)), F32); m = (x > xe-48) & (x < s.X1) & (a < s.Y1+12)
        for sg in (1, -1):
            i = np.nonzero(m & ((y >= 0) if sg > 0 else (y < 0)))[0]; r = s.r[sg]
            if len(i):
                back = np.maximum(xe-x[i], 0); X = np.maximum(x[i], xe); A_ = a[i]-(hull_y(x[i])-hull_y(X))-.12*back; b = s.blunt(X, swell(X, y[i], t), t)*np.exp(-np.maximum(0, A_-hull_y(np.minimum(X, 153)))/9); u = np.clip((X-r['x0'])/r['dx'], 0, r['nx']-1.01); v = np.clip((A_+b-r['y0'])/r['dx'], 0, r['ny']-1.01); p, q = u.astype(int), v.astype(int); fx, fy = u-p, v-q; K_ = np.clip((t-back/V-r['t0'])*24-1, 0, r['n']-1.001) if back.any() else np.full(len(i), s.when(t, sg)); F_ = K_.astype(int)
                for f in np.unique(F_):
                    j = np.nonzero(F_ == f)[0]; w = (K_[j]-f).astype(F32); S0, S1 = s.field(sg, f), s.field(sg, f+1); P_, Q_, fu, fv = p[j], q[j], fx[j], fy[j]
                    for c in (0, 1): g = lambda A: A[P_, Q_]*(1-fu)*(1-fv)+A[P_+1, Q_]*fu*(1-fv)+A[P_, Q_+1]*(1-fu)*fv+A[P_+1, Q_+1]*fu*fv; out[c, i[j]] = g(S0[c])*(1-w)+g(S1[c])*w
        return out
    def drops(s, S, t, n=14, seed=0, sides=(1, -1)):
        """every torn particle becomes a cluster of drops drawn out along the local flow: position, velocity, radius, share of mist"""
        P, U, R_, Q = [], [], [], []
        for sg in sides:
            r_ = s.r[sg]; k = s.when(t, sg); f = int(k); tau = (k-f)/24; w = np.fromfile('%s/w%04d.f32' % (r_['path'], f), F32).reshape(-1, 17); x, v, air, rho = w[:, :3].copy(), w[:, 3:6], w[:, 6], w[:, 7]; C = w[:, 8:].reshape(-1, 3, 3); lev = s.level(r_, x[:, 0], x[:, 1], s.WARM+(f+1)/24); x += v*tau; b = s.blunt(x[:, 0], x[:, 2], t)*np.exp(-np.maximum(0, x[:, 1]-hull_at(np.minimum(x[:, 0], 153), x[:, 2], t))/9); keep = (s.mask(x[:, 0], x[:, 1]) > .02) & (air > .16); x, v, air, rho, C, lev, b = (q[keep] for q in (x, v, air, rho, C, lev, b)); x[:, 1] -= b; y = sg*x[:, 1]
            z = S.level(x[:, 0]+OX, y+OY, t); x[:, 2] += z-lev; r = np.random.default_rng(seed+f % 7*0+(sg > 0)); m = len(x); o = r.normal(size=(m, n, 3))*r_['dx']*np.array([.36, .30, .30])*(1+.9*np.clip(.7-rho, 0, 1))[:, None, None]; Cc = np.clip(C, -14, 14); o = o+.045*np.einsum('mij,mnj->mni', Cc, o); p = x[:, None]+o; big = r.random((m, n)); rad = np.where(big > .97, .020+.022*r.random((m, n)), np.where(big > .62, .010+.010*r.random((m, n)), .0045+.006*r.random((m, n)))); p[..., 1] = np.maximum(p[..., 1], hull_at(p[..., 0], p[..., 2], t)+.03); vv = v[:, None]+np.einsum('mij,mnj->mni', Cc, o)+r.normal(size=(m, n, 3))*.5; p[..., 1] *= sg; vv[..., 1] *= sg; on = r.random((m, n)) < np.clip(air*1.5, .15, 1)[:, None]*s.mask(x[:, 0], np.abs(x[:, 1]))[:, None]
            P.append(p[on]); U.append(vv[on]); R_.append(rad[on]); Q.append(np.broadcast_to((np.clip(1.05-rho, .035, 1)**1.4*air)[:, None], on.shape)[on])
        return tuple(np.concatenate(q).astype(F32) for q in (P, U, R_, Q))

# ------------------------------------------------------------------ slope maps of ripples too small for the mesh: tile (m), shortest and longest wave
RIPPLE = [(31.7, .5, 3.6), (5.3, .035, .5)]
def ripples(n=1024):
    out = []
    for i, (size, lo, hi) in enumerate(RIPPLE): b = Band(size, lo, hi, 0., n, 1., 90+i); h0, neg, w, k, kx, ky = b.S; h = b.wave(0., b.S); out.append(np.stack([np.fft.ifft2(1j*q*h).real*n*n for q in (kx, ky)]+[np.zeros((n, n))], -1).astype(F32))
    return out

# ------------------------------------------------------------------ the ships of the group, all on one course at one speed
SHIPDIR = HERE+'/7_textures'
def shape(kind, half, deck, x0, x1, stem):
    """tables of a hull for the sea, kept on disk so that no Blender is needed later. In its own sea frame every ship has its stem at x = 154.5, like the carrier"""
    d = 154.5-x1; xs = x0+d; hx = np.linspace(xs-1, 156, 400); low = lambda x, z: half(x, np.minimum(z, deck(x)-.02)); hyz = np.array([low(hx-d, np.full(400, z)) for z in HZ]); X = np.linspace(20, 166, 293); ht = np.array([half(X-d, np.full(293, z)) for z in ZT], F32); z = np.arange(-4., 16.); np.savez('%s/ship_%s.npz' % (SHIPDIR, kind), XS=xs, HX=hx, HYZ=hyz, HT=ht, STEMz=z, STEMx=stem(z)+d, d=d, W=float(np.max(low(hx[:30]-d, np.zeros(30)))))
class Ship:
    """one hull in the sea: kind '' = carrier. x, y = where its midships stands, measured from the carrier's"""
    def __init__(s, kind='', x=0., y=0., k=1., amp=1., bow=None, seed=0.):
        s.kind, s.x, s.y, s.bow, s.fine, s.seed = kind, x, y, bow, not kind, seed
        if not kind: s.g = {q: globals()[q] for q in ('HX', 'HYZ', 'HT', 'STEM', 'XS', 'KL', 'KA', 'KW_', 'RISE', 'DIG', 'BL')}; s.g.update(OX=0., OY=0., PX=(174., 40.)); s.d = 0.
        else: q = np.load('%s/ship_%s.npz' % (SHIPDIR, kind)); s.d = float(q['d']); s.g = dict(HX=q['HX'], HYZ=q['HYZ'], HT=q['HT'], STEM=(q['STEMz'], q['STEMx']), XS=float(q['XS']), KL=k, KA=amp, KW_=max(3., float(q['W'])), OX=x-s.d, OY=y, PX=(174., 72.), BL=(1.1, 2., 26.), RISE=s.rise, DIG=s.dig); s.T = None
        use(s); s.g['HY'] = HYZ[7].copy(); s.g['BOW'] = 154.5; use(s); s.wake = kelvin(kind)
    def at(s, t): return tuple(np.interp(t, s.T, q) for q in s.M)                                              # heave, pitch (bow down), roll (starboard down)
    def rise(s, x, t, y=0.): h, p, r = s.at(t); return h-p*(np.asarray(x)-s.d)+r*y
    def dig(s, t): return float(np.interp(t, s.T, s.D[0])), float(np.interp(t, s.T, s.D[1]))
    def matrix(s, t):
        if not s.kind: return seaway.matrix(t)
        h, p, r = s.at(t); cp, sp, cr, sr = math.cos(p), math.sin(p), math.cos(r), math.sin(r); M = np.eye(4); M[:3, :3] = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])@np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]); M[:3, 3] = [s.x, s.y, h]; return M
rad_ = math.radians
def ride(S, ships, t0, secs, rate=10, warm=26.):
    """how the escorts answer the sea: the long waves under each hull push it up and down, and it swings in its own rhythm"""
    ships = [h for h in ships if h.kind]; T = np.arange(t0-warm, t0+secs+1.5, 1/rate); b = S.b[0]; c, q = math.cos(b.rot), math.sin(b.rot); G_ = []
    if not ships: return
    for h in ships: n = 154.5-h.g['XS']; u, v = np.meshgrid(np.linspace(-.47, .47, 11)*n, np.array([-.42, 0, .42])*2*h.g['HYZ'][7].max(), indexing='ij'); G_.append((np.append(u.ravel(), 154.5-h.d), np.append(v.ravel(), 0.)))
    X = np.concatenate([g[0]+h.x for g, h in zip(G_, ships)]); Y = np.concatenate([g[1]+h.y for g, h in zip(G_, ships)]); E = np.empty((len(T), len(X)))
    for i, t in enumerate(T): wx = X+V*t; E[i] = sample([b.height(t)], (wx*c+Y*q)/b.L, (-wx*q+Y*c)/b.L)[0]+seaway.swell(X, Y, t)
    for j, h in enumerate(ships):
        e = E[:, j*34:j*34+34]; u, v = G_[j]; A = np.linalg.pinv(np.stack([np.ones(33), -u[:33], v[:33]], 1)); F = e[:, :33]@A.T; n = 154.5-h.g['XS']; M = np.zeros_like(F)
        for a, (P, z, g) in enumerate(((.048*n, .34, 1.), (.040*n, .30, 1.05), (.085*n, .16, .55))):
            w = 2*math.pi/P; y = F[0, a]*g; vy = 0.; dt = 1/rate/8
            for i in range(len(T)):
                M[i, a] = y; f0, f1 = F[i, a]*g, F[min(i+1, len(T)-1), a]*g
                for m in range(8): vy += dt*(w*w*(f0+(f1-f0)*m/8-y)-2*z*w*vy); y += dt*vy
        M[:, 2] += rad_(1.9)*np.sin(2*math.pi*T/(.083*n)+h.seed)*(.7+.3*np.sin(T/9.+h.seed))+rad_(.8)*np.sin(2*math.pi*T/(.055*n)+2.3*h.seed+1); h.T, h.M = T, M.T; d = e[:, 33]-(M[:, 0]-M[:, 1]*(154.5-h.d)); h.D = np.stack([d, np.gradient(d, 1/rate)])
    return ships

def table(S, h, path, t0, secs, side=1, rate=96):
    """for bow.glsl, like seaway.table but for an escort: the long waves at the inflow, height and slope of its bow"""
    T = np.arange(t0, t0+secs+.3, .1); b = S.b[0]; c, q = math.cos(b.rot), math.sin(b.rot); X, Y = np.array([176.+h.x-h.d]), np.array([h.y+side*8.]); Z = np.array([float(sample([b.height(t)], ((X+V*t)*c+Y*q)/b.L, (-(X+V*t)*q+Y*c)/b.L)[0][0])+float(seaway.swell(X, Y, t)[0]) for t in T]); d = np.gradient(Z, .1); q = t0+np.arange(int(secs*rate)+3)/rate; i = np.clip(np.searchsorted(T, q)-1, 0, len(T)-2); u = (q-T[i])/.1
    z = (2*u**3-3*u*u+1)*Z[i]+(u**3-2*u*u+u)*.1*d[i]+(-2*u**3+3*u*u)*Z[i+1]+(u**3-u*u)*.1*d[i+1]; np.stack([z, [h.rise(150., t, side*5.) for t in q], [(h.rise(155., t)-h.rise(145., t))/10 for t in q]], 1).astype(F32).tofile(path)

# ------------------------------------------------------------------ assembled surface
class Sea:
    def __init__(s, seed=7): s.b = [Band(*b, seed+i) for i, b in enumerate(BANDS)]; s.ships = [Ship()]; s.q = [np.quantile(s.b[i].fold(0.), q) for i, q in ((1, (.024, .0035)), (2, (.013, .0018)))]; s.hs = 4*math.sqrt(sum(b.var for b in s.b))
    def caps(s, t, i=1):
        """whitecaps of one wave band on its own tile: what is breaking now, and the foam left behind over the last seconds"""
        new = old = 0; life = (3.4, 1.5)[i-1]
        for tau in np.array((0, .22, .5, .9, 1.4, 2.1, 3.0, 4.2, 5.8, 8.0))*(1, .5)[i-1]:
            F = ss(*s.q[i-1], s.b[i].fold(t-tau))
            if tau < 1: new = np.maximum(new, F*(1-tau*(.75, 1.3)[i-1]))
            old = np.maximum(old, F*math.exp(-tau/life))
        return new, old
    def tide(s, x, y, t):
        """the same without the ripples, quicker: what lifts a boat"""
        z = seaway.swell(x, y, t)
        for b in s.b[:2]: c, q = math.cos(b.rot), math.sin(b.rot); wx = x+V*t; z = z+sample([b.height(t)], np.atleast_1d((wx*c+y*q)/b.L), np.atleast_1d((-wx*q+y*c)/b.L))[0]
        return z
    def level(s, x, y, t):
        """height of the open sea (waves longer than a metre)"""
        wx, z = x+V*t, seaway.swell(x, y, t)
        for b in s.b[:3]: c, q = math.cos(b.rot), math.sin(b.rot); z += mip(b.fields(t), ((wx*c+y*q)/b.L).astype(F32), ((-wx*q+y*c)/b.L).astype(F32), b.L/b.n, np.full(len(x), .5, F32))[0]
        return z
    def surface(s, x, y, spacing, t, hole=False):
        """x, y: undisturbed ship-frame positions; spacing: local mesh size -> everything the shader needs"""
        wx = x+V*t; P = np.stack([x, y, np.zeros_like(x)], -1).astype(F32); fo, ae, calm, kz, near, bz, by, lip = (np.zeros(len(x), F32) for _ in range(8)); hb = []
        for h in s.ships:                                               # foam, wake and broken water of every ship, each in its own frame
            use(h); X, Y = x-OX, y-OY; i = np.nonzero((X > KW['x0']) & (X < 776) & (np.abs(Y) < 820))[0]; kz[i] += grid_sample(h.wake, X[i], Y[i])          # everywhere: cut off beside the hull it leaves a step in the water
            d = BOW-X; m = (d > -70) & (d < 6200) & (np.abs(Y) < 45+.46*np.maximum(d, 0)*(d < 2400)+.13*np.maximum(d, 0)); i = np.nonzero(m)[0]
            if not len(i): continue
            X, Y = X[i], Y[i]; f, a_, c_ = wash(X, Y, t); j = (np.abs(Y) < 130+.05*np.maximum(XS-X, 0)) & (X > XS-900); z_, y_, l_ = (np.zeros(len(i), F32) for _ in range(3)); z_[j], y_[j], l_[j] = turmoil(X[j], Y[j], t, f[j], spacing[i[j]], h.bow)
            fo[i], ae[i], calm[i] = np.maximum(fo[i], np.maximum(f, 1.5*l_)), np.maximum(ae[i], np.maximum(a_, l_*.9)), np.maximum(calm[i], c_); bz[i] += z_; by[i] += y_; lip[i] = np.maximum(lip[i], l_)
            near[i] = np.maximum(near[i], .7*np.clip(1-np.hypot(np.maximum(np.maximum(X-153, XS-X), 0), np.maximum(np.abs(Y)-hull_y(X), 0))/9, 0, 1)*(X > XS-11))
        use(s.ships[0]); ex, ey = seaway.drift(x, y, t); P[:, 0] += ex; P[:, 1] += ey; P[:, 2] += seaway.swell(x, y, t)
        for i, b in enumerate(s.b):
            m = spacing < b.hi*1.1
            if not m.any(): hb.append(0); continue
            c, q = math.cos(b.rot), math.sin(b.rot); X, Y = wx[m], y[m]; u, v = (X*c+Y*q)/b.L, (-X*q+Y*c)/b.L; h, dx, dy = mip(b.fields(t), u, v, b.L/b.n, spacing[m]); g = 1-(0, .35, .7, .8, .8)[i]*calm[m]; P[m, 0] += g*(dx*c-dy*q); P[m, 1] += g*(dx*q+dy*c); P[m, 2] += g*h; z = np.zeros(len(x), F32); z[m] = g*h; hb.append(z)
            if i == 0: cap, lace = np.zeros(len(x), F32), np.zeros(len(x), F32)
            if i in (1, 2):                                             # big breakers, and small ones that ride on the crests of the big waves
                new, old = mip([pyramid(k) for k in s.caps(t, i)], u, v, b.L/min(1024, b.n), spacing[m]); H = sum(q[m] if np.ndim(q) else 0 for q in hb[:2]); up = .45+.75*ss(-.8, 1.4, H) if i == 1 else .15+.85*ss(.1, 1.5, H); cap[m], lace[m] = np.maximum(cap[m], new*up), np.maximum(lace[m], old*up)
        P[:, 2] += kz+bz; P[:, 1] += by; sm = (1-.7*calm)**2; s2 = 2.6*spacing; far = ss(1100, 350, np.hypot(x-s.eye[0], y-s.eye[1])); al = mss(np.full(len(x), RIPPLE[1][1]))+np.maximum(mss(s2)-mss(RIPPLE[0][2]), 0); rw = []
        for size, lo, hi in RIPPLE: v = np.clip(mss(np.minimum(s2, hi))-mss(lo), 0, None); al = al+v*(1-far); rw.append(np.sqrt(v*far/(mss(hi)-mss(lo))*sm).astype(F32))
        q = 1-np.clip(fo*2, 0, 1)
        if hole: use(hole); X, Y = x-OX, y-OY; e = np.minimum(np.minimum(outer(X)-np.abs(Y), PX[0]-X), X-PX[1]); P[:, 2] -= (np.maximum(e-.6, 0)*.25+7*ss(3, 9, e)).astype(F32); use(s.ships[0])
        return dict(near=near.astype(F32), co=P, alpha=np.sqrt(np.maximum(np.maximum(al*sm, .0004), .055*np.clip(np.abs(bz)/1.4, 0, 1))).astype(F32), foam=fo, aer=ae.astype(F32), cap=cap*q, lace=lace*q, rip0=rw[0], rip1=rw[1], kz=kz, h1=hb[1] if np.ndim(hb[1]) else np.zeros(len(x), F32))
    eye = (0., 0., 0.)

PX = (174., 40.)                                                       # the fine bow mesh runs from ahead of the stem to here
def outer(x): return crest(np.minimum(x, 153.5))+9.+12.*ss(96, 118, x)
def bow_grid(sg, nx=1040, ny=360):
    """mesh that follows the bow wave: fine at the crest and along the hull"""
    x = PX[0]-(PX[0]-PX[1])*np.linspace(0, 1, nx)**1.2; q = np.linspace(0, 1, 300); A = np.empty((nx, ny))
    for i, X in enumerate(x): lo, hi, c = max(0., hull_y(X)-.9), outer(X), crest(X); a = lo+(hi-lo)*q; r = 1+7*np.exp(-((a-c-.4)/(.9+.05*max(BOW-X, 0)))**2)+2*np.exp(-((a-lo-1.2)/1.2)**2); C = np.concatenate([[0], np.cumsum((r[1:]+r[:-1])/2)]); A[i] = np.interp(np.linspace(0, C[-1], ny), C, a)
    sp = np.maximum(np.gradient(A, axis=1), -np.gradient(x)[:, None])*.75; return np.repeat(x, ny), sg*A.ravel(), sp.ravel(), (nx, ny)

DRIFT = 5.                                                              # metres a swell carries the water sideways: the mesh must reach that far past the picture
def view_grid(cam, look, tanx, aspect, px=1920, cols=1250, far=70000., alpha=1.4, margin=1.12, maxrows=1500, travel=0.):
    """mesh rows laid out along the camera's ground track so that every quad covers a similar patch of the image; travel = metres the camera flies to either side of cam while the shutter is open"""
    cam, f = np.asarray(cam, float), np.asarray(look, float); f = f/np.linalg.norm(f); h = max(1.5, cam[2]); g = np.array([f[0], f[1]]); gl = np.linalg.norm(g); g = g/gl if gl > 1e-4 else np.array([1., 0]); cp, sp = gl, -f[2]
    pix = 2*tanx/px; half = math.atan(tanx/aspect*margin+.10); a0 = math.atan2(sp, cp)+half; D0 = h/math.tan(a0) if a0 < math.pi/2 else -h*math.tan(a0-math.pi/2); D = [(D0*.6 if D0 > 0 else D0)-DRIFT-travel]; a = alpha
    while True:
        D = D[:1]
        while D[-1] < far and len(D) <= maxrows: d = D[-1]; s2 = math.hypot(d, h); D.append(d+max(a*pix*s2*min(s2/h, 4.5), .025*(d < D0)))
        if len(D) <= maxrows: break
        a *= 1.12
    D = np.array(D); Z = D*cp+h*sp; Z = np.maximum(Z, h*.05); W = tanx*margin*Z+DRIFT+travel; u = np.linspace(-1, 1, cols); n = np.array([-g[1], g[0]])
    X = cam[0]+g[0]*D[:, None]+n[0]*W[:, None]*u; Y = cam[1]+g[1]*D[:, None]+n[1]*W[:, None]*u; sp_ = np.maximum(np.gradient(D)[:, None]*.55, W[:, None]*2/cols)*np.ones_like(X); return X.ravel(), Y.ravel(), sp_.ravel(), (len(D), cols)

def finish(D, x, y, t, cam, sun):
    P = D['co']; kz = D.pop('kz'); h1 = D.pop('h1'); wx = x+V*t; vd = P-np.asarray(cam, F32); vd /= np.linalg.norm(vd, axis=1)[:, None]; back = np.clip(vd[:, 0]*sun[0]+vd[:, 1]*sun[1], 0, 1)**2.5
    D['crest'] = (np.clip((h1-.45)/1.3, 0, 1)**1.5*(.08+.92*back)*.5).astype(F32);                       # thin crests glow when the low sun stands behind them
    P[:, 2] -= ((x*x+y*y)/(2*6371000.)).astype(F32); D['wuv'] = np.stack([np.mod(wx, 22000.), y, np.zeros_like(x)], -1).astype(F32); return D
def frame(S, t, cam, fwd, tanx, aspect, travel=0., px=1920, sun=(-.484, .838, .25), near=None, **k):
    """every array one film frame needs; runs without Blender, so frames can be prepared ahead by other processes"""
    now(t, S.ships); S.eye = cam; x, y, sp, sh = view_grid(cam, fwd, tanx, aspect, px, travel=travel, **k); D = finish(S.surface(x, y, sp, t, near), x, y, t, cam, sun); D['shape'] = np.array(sh); out = {'Sea': D}
    if near:                                                            # near: the ship whose bow gets the fine mesh
        for n, sg in (('SeaPort', 1), ('SeaStbd', -1)): use(near); x, y, sp, sh = bow_grid(sg); e = np.minimum(np.minimum(outer(x)-np.abs(y), PX[0]-x), x-PX[1]); x, y = x+OX, y+OY; D = S.surface(x, y, sp, t); D['co'][:, 2] -= (.03*(1-ss(0, 1.2, e))).astype(F32); D = finish(D, x, y, t, cam, sun); D['shape'] = np.array(sh); C = D['co'].reshape(*sh, 3); C = (np.roll(C, 1, 1)+2*C+np.roll(C, -1, 1))/4; arc = np.linalg.norm(np.diff(C, axis=1), axis=2)[:, ::-1].cumsum(1)[:, ::-1]; D['wuv'].reshape(*sh, 3)[:, :-1, 1] = y.reshape(sh)[:, -1:]-sg*arc; out[n] = D
    return out

if __name__ == '__main__':
    import time
    t0 = time.time(); s = Sea(); print('setup %.1fs, significant wave height %.1f m, slope variance %.4f (Cox-Munk %.4f)' % (time.time()-t0, s.hs, mss(500.), .003+.00512*U10)); k = s.ships[0].wake; col = lambda x: int((x-KW['x0'])/KW['d']); ahead, astern = np.abs(k[:, col(230):col(480)]).max(), np.abs(k[:, col(-480):col(-230)]).max(); assert ahead < .25*astern, 'waves must trail the ship'
    t0 = time.time(); D = frame(s, 3., (290, 150, 55), (-270, -150, -40), .4, 2.39, near=s.ships[0]); print('frame %.1fs' % (time.time()-t0)); D = D['Sea']; print(D['shape'], 'z', D['co'][:, 2].min().round(1), D['co'][:, 2].max().round(1), 'whitecaps %.3f lace %.3f' % ((D['cap'] > .5).mean(), (D['lace'] > .3).mean())); assert all(np.isfinite(v).all() for v in D.values())
    t0 = time.time(); p, v, r, w = spray(3.); print('spray %.1fs, %d drops, up to %.1f m high' % (time.time()-t0, len(p), p[:, 2].max())); assert len(p) > 20000; t0 = time.time(); M = mist(3.); print('mist %.1fs, thickest %.1f /m, 99%% %.2f, filled %.2f%%' % (time.time()-t0, M.max(), np.quantile(M[M > 0], .99), 100*(M > 0).mean()))
