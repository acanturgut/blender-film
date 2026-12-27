"""Puts the island pictures together: sky and clouds behind, haze by distance, fire and smoke of the simulations with the right things in front of and inside them.
python 6_code/post_production/isle_post.py <folder of isle.py> <out> [fire=<folder of blaze.py sim hit>] [subs=6] [only=868,882] [jpg=1]   ->  <out>/s13_%04d.exr (R G B half, Z = metres)"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE, PY; from computer import needs, on_card; needs('blender python')          # HERE: the project folder
import sys, os, math, subprocess, tempfile, numpy as np

import OpenImageIO as oiio, grade as G, mission as X, blaze, stormy, veil, wisps
F32 = np.float32; K = .034; AZ = 21.8; TURN = math.radians(120-AZ); R3 = np.array([[math.cos(TURN), -math.sin(TURN), 0], [math.sin(TURN), math.cos(TURN), 0], [0, 0, 1]]); SIG = .00012          # the sky was baked for a sun at 120 degrees
def line(n, e, f, u, tn, t): r = np.cross(f, u); v = np.concatenate([R3@(np.asarray(e, float)-[X.TX, 0, 0]), R3@f, R3@r, R3@u]); return ' '.join('%.6f' % q for q in (n, *v, *v, tn, t))
def sky(rows, w, h, d, samples=24):
    os.makedirs(d, exist_ok=True); rows = [q for q in rows if not os.path.exists('%s/c%04d.f32' % (d, int(float(q.split()[0]))))]
    if rows: open(d+'/cams.txt', 'w').write('\n'.join(rows)+'\n'); on_card('clouds', 'plates', w, h, HERE+'/8_work/simulations/sky/sky.f32', HERE+'/8_work/simulations/sky/params.txt', d+'/cams.txt', d, samples)
def weather(P, C, w, h, out, samples):
    """sky with clouds, storm, rain curtains and sunbeams behind the picture, and the air between the camera and everything that stands: n -> (sky, light of the air, clearness)"""
    d = out+'/sky'; os.makedirs(d, exist_ok=True); L = [line(n, C[n][0], C[n][1], C[n][2], 18/C[n][3], 60+n/24*.3)+' '+' '.join('%.6g' % q for q in stormy.values(n/24)) for n in P if not os.path.exists('%s/c%04d.f32' % (d, n))]
    if L: open(d+'/cams.txt', 'w').write('\n'.join(L)+'\n'); on_card('clouds', 'storm', 'plates', w, h, HERE+'/8_work/simulations/sky/sky.f32', HERE+'/8_work/simulations/sky/params.txt', d+'/cams.txt', d, samples, HERE+'/8_work/simulations/sky/shade.f32', out+'/zs')
    def get(n): a = np.fromfile('%s/c%04d.f32' % (d, n), F32).reshape(2, h, w, 4); return a[0][..., :3]*K, a[1][..., :3]*K, a[1][..., 3:]
    return get
def horizon():
    """colour of the haze for every direction round the compass, 2 degrees below the horizon"""
    d = HERE+'/8_work/simulations/sky/isle_haze'; B = [k*30. for k in range(12)]; sky([line(k, (X.TX, 0, 100.), np.array([math.cos(math.radians(b)), math.sin(math.radians(b)), -.035]), np.array([0, 0, 1.]), math.tan(math.radians(15.)), 60.) for k, b in enumerate(B)], 64, 8, d); T = np.zeros((360, 3))
    for k, b in enumerate(B): a = np.fromfile('%s/c%04d.f32' % (d, k), F32).reshape(8, 64, 4)[4, :, :3]; x = b-np.degrees(np.arctan((np.arange(64)+.5)/32-1)*1.)*1.; q = b-np.degrees(np.arctan(((np.arange(64)+.5)/32-1)*math.tan(math.radians(15.)))); i = np.rint(q).astype(int); [T.__setitem__(j % 360, a[i == j].mean(0)) for j in np.unique(i) if (i == j).any()]
    for _ in range(3): T = (np.roll(T, 1, 0)+2*T+np.roll(T, -1, 0))/4
    return T*K
def rays(n, w, h):
    e, f, u, z = (q[0] for q in X.camera(n/24)); r = np.cross(f, u); tn = 18/z; y, x = np.mgrid[0:h, 0:w]; D = f+r*((x+.5)/w*2-1)[..., None]*tn+u*(1-(y+.5)/h*2)[..., None]*tn*h/w; return e, D, np.linalg.norm(D, axis=-1)
def haze(D, T):
    """colour of the air in every direction"""
    d = D/np.linalg.norm(D, axis=-1, keepdims=True); s = stormy.SU; mu = (d[..., :2]@s[:2]*math.cos(math.radians(14.5))+d[..., 2]*math.sin(math.radians(14.5)))/math.cos(math.radians(14.5)); az = (AZ+np.degrees(np.arccos(mu.clip(-1, 1)))*np.where(s[0]*d[..., 1]-s[1]*d[..., 0] > 0, 1, -1)) % 360          # as far from the sun as the ray itself, or looking down there would be a bright stripe under the sun
    i = az.astype(int) % 360; t = (az-np.floor(az))[..., None]; return T[i]*(1-t)+T[(i+1) % 360]*t
def calm(q):
    """the share of a fast blurred edge is grainy (one of 32 rays that hits the bright sky is a white dot, and the denoiser leaves the share alone): smooth it everywhere but near sharp edges"""
    a = G.smooth(q[..., None], 1)[..., 0]; g = np.maximum(np.abs(np.gradient(a, axis=0)), np.abs(np.gradient(a, axis=1)))
    for ax in (0, 1): p = np.pad(g, [(4, 4) if k == ax else (0, 0) for k in (0, 1)], mode='edge'); g = np.max([p[k:k+q.shape[0]] if ax == 0 else p[:, k:k+q.shape[1]] for k in range(9)], 0)
    t = ss(.24, .13, g); return (q+(G.smooth(q[..., None], 8)[..., 0]-q)*t).astype(F32)
def least(z):
    """nearest distance within two pixels"""
    for ax in (0, 1): p = np.pad(z, [(2, 2) if k == ax else (0, 0) for k in (0, 1)], mode='edge'); z = np.min([p[k:k+z.shape[0]] if ax == 0 else p[:, k:k+z.shape[1]] for k in range(5)], 0)
    return z
def parts(p):
    """colour, coverage, share of flying pieces, their distance, distance of all that stands; the shares are averaged over the open shutter, so nothing is grainy"""
    D = {}
    for i in range(oiio.ImageBuf(p).nsubimages): b = oiio.ImageBuf(p, i, 0); a = b.get_pixels(oiio.FLOAT); D.update({c.split('.', 1)[-1]: a[..., k] for k, c in enumerate(b.spec().channelnames)})
    g = lambda k: next(np.nan_to_num(v, posinf=0) for q, v in D.items() if q.startswith(k)); al = calm(D['Combined.A'].clip(0, 1)); m, n, f = (G.smooth(g(k)[..., None], 1)[..., 0] for k in ('fly', 'near', 'far')); w = np.maximum(G.smooth(al[..., None], 1)[..., 0]-m, 0); Z = g('Depth.Z'); Z = least(Z); f = np.where((al > .99) & (m < .003) & (f < .8*Z) & (Z < 9e4), Z, f)          # a ray that died in the dark left no distance; the nearest of the neighbours, because a single ray past a blurred ridge may end on the sea 30 km behind it
    return np.nan_to_num(np.stack([D['Combined.'+c] for c in 'RGB'], -1), posinf=0).astype(F32), al, np.minimum(calm(np.where(g('fly') > 0, g('fly'), 0)), al), np.where(m > .003, n/np.maximum(m, 1e-6), 0), np.where(w > .003, f/np.maximum(w, 1e-6), 0)          # 0: nothing there
def save(p, a, z):
    h, w = a.shape[:2]; s = oiio.ImageSpec(w, h, 4, 'half'); s.channelnames = ('R', 'G', 'B', 'Z'); s.channelformats = (oiio.HALF,)*3+(oiio.FLOAT,); s['compression'] = 'zip'; o = oiio.ImageOutput.create(p+'.part.exr'); o.open(p+'.part.exr', s); o.write_image(np.dstack([a, z]).astype(F32)); o.close(); os.replace(p+'.part.exr', p)
EV = ((0, .75), (9.6, .75), (10.4, .52), (11.2, .80), (12.6, 1.05), (16.4, 1.05), (17.4, .75), (19.6, .6), (20.8, .05), (23.4, .05), (24.4, .7), (32., .6), (34.6, .05), (39.6, .1), (41.2, .15), (46., .3))          # the gorge is dark: the picture opens a little
ss = X.ss
FIRES = {'hit': (864, 978), 'pillar': (978, 1119), 'burst1': (610, 690), 'launch': (551, 584)}          # film pictures of the simulated fires
def over(A, B):
    """two smokes in one picture, pixel by pixel the nearer one in front: (three layers, mean distance)"""
    if A is None or B is None: return A or B
    (V, d), (U, e) = A, B; f = ((d > 0) & ((d <= e) | (e <= 0)))[None, ..., None]; X_, Y = np.where(f, V, U), np.where(f, U, V); return X_+(1-X_[..., 3:])*Y, np.where(d <= 0, e, np.where(e <= 0, d, np.minimum(d, e)))
def ember(c, dusty=False):
    """the film look turns bright orange into the colour of skin: pull glowing gas back to fire, deep orange at the edge, then yellow, then white; smoke and sunlit dust stay as they are. dusty: dust with fire light on it stays dust too, its green lies well above the line of fire"""
    r = np.maximum(c[..., 0], 1e-6); g = c[..., 1]/r; f = ss(.45, .80, 1-c[..., 2]/r)*(ss(.16, .06, g-np.interp(r, (.3, .8, 1.5, 3, 6, 12, 30), (.265, .285, .305, .335, .37, .42, .48))) if dusty else ss(.60, .46, g))*ss(.06, .45, r); t = np.clip(np.log(r/.5)/math.log(12), 0, 1); c[..., 1] *= 1+f*(.90+.20*t-1); c[..., 2] *= 1+f*(.25+.50*t-1)
def smoke(P, src, out, w, h, opt):
    """draws every fire and all trails, sparks, flares for the pictures P; answer: n -> (three layers, distance)"""
    Z = out+'/z'; have = {}; read = lambda p: (lambda q: (q[:w*h*12].reshape(3, h, w, 4), q[w*h*12:].reshape(h, w)))(np.fromfile(p, F32)); go = lambda *c: subprocess.run([PY, *c], check=True, stdout=subprocess.DEVNULL)
    for k, (n0, n1) in FIRES.items():
        f = '%s/8_work/simulations/fire/%s' % (HERE, k); q = [n for n in P if n0 <= n < n1 and os.path.exists('%s/s%04d.zst' % (f, n))]
        if q: go(HERE+'/6_code/sea_sky_fire/blaze.py', 'draw', k, f, out+'/fire_'+k, 'w=%d' % w, 'only=%s' % ','.join(map(str, q)), 'z='+Z, 'subs='+opt.get('subs', '6'), 'haze=0,0,0,0', 'glow='+opt.get('glow', '3.2')); [have.setdefault(n, []).append('%s/fire_%s/v%04d.f32' % (out, k, n)) for n in q]
    def fires(n):
        A = None
        for p in have.get(n, []):
            B = read(p)
            ember(B[0][..., :3], n > 863)
            A = over(A, B)
        return A
    Z3 = out+'/z3'; os.makedirs(Z3, exist_ok=True)
    for n in P: A = fires(n); z = np.fromfile('%s/z%04d.f32' % (Z, n), F32).reshape(h, w, 2); np.dstack([z, np.zeros((h, w)) if A is None else np.where((A[0][0][..., 3] > .5) & (A[1] > 0) & (n > 583), A[1], 0)]).astype(F32).tofile('%s/z%04d.f32' % (Z3, n))
    os.makedirs(out+'/wisp', exist_ok=True); go(HERE+'/6_code/sea_sky_fire/wisps.py', 'draw', out+'/wisp', 'w=%d' % w, 'only=%s' % ','.join(map(str, P)), 'z='+Z3, 'subs='+opt.get('wsubs', '32'), 'haze=0,0,0,0')
    def get(n):
        A = fires(n); p = '%s/wisp/w%04d.f32' % (out, n); B = read(p) if os.path.exists(p) else None
        if B is not None: t = B[0][..., :3].max(-1, keepdims=True); B[0][..., :3] *= np.where(t > 4, 4+(t-4)/(1+(t-4)/11), t)/np.maximum(t, 1e-6)          # a rocket's flame outshines everything, but a lens would drown in it: round it off above 4, never over 15
        if B is None or A is None: return A or B
        C = B[0]+(1-B[0][..., 3:])*A[0]          # what lies behind the fire was left out when it was drawn
        if n < 584: C = C+G.smooth(ss(-1.5, 1.5, B[1]-A[1])[..., None], 6)*(A[0]+(1-A[0][..., 3:])*B[0]-C)          # the shot: flame and white smoke are one column, so whichever is nearer comes forward softly
        return C, np.where(A[1] > 0, A[1], B[1])
    return get
FLOOD = np.array([(-32, -52), (-74, 58), (-200, -61), (4, -118), (118, -118), (40, 48), (102, 110), (150, 44), (-104, 60), (-176, 34), (-296, -86), (200, 118), (-74, -50.5)], float)
def dark(c, n, e):
    """the blast puts the flood lamps out (Blender was not told that they changed): their glass becomes grey"""
    _, f, u, z = (q[0] for q in X.camera(n/24)); h, w = c.shape[:2]; r = np.cross(f, u); v = np.column_stack([FLOOD+[X.TX, 0], np.full(len(FLOOD), X.TZ+11.2)])-e; d = v@f; k = w/2/(18/z)          # pixels a metre, one metre away
    for q, t in zip(v, d):
        if t < 5 or t > 900: continue
        x, y, s = w/2+q@r/t*k, h/2-q@u/t*k, 1.9*k/t+12*w/1920; a = c[max(int(y-s), 0):max(int(y+s), 0), max(int(x-s), 0):max(int(x+s), 0)]; b = a.max(-1, initial=0, keepdims=True); a *= np.where(b > 1., .12/np.maximum(b, 1e-6), 1)
    return c
def firelight(n, e, D, L, z, zs, ground=2.4, air=1.3e-5):
    """what the fire does to everything around it: how much brighter each thing gets (its far side stays darker, the grass glows through), and the glow of the wet air in front of z. zs: distance of thick smoke"""
    d = (D/L[..., None]).astype(F32); s, s2 = (z*L).astype(F32), (zs*L).astype(F32); g, a = np.zeros_like(s), np.zeros_like(s)
    for F, W, R in blaze.lamps(n):
        v = (F-e).astype(F32); m = d@v; h2 = np.maximum(v@v-m*m, 0)+F32(R*R); h = np.sqrt(h2); a += F32(W)/h*np.exp(-h/F32(60))*(np.arctan((s2-m)/h)+np.arctan(m/h)); r2 = h2+(s-m)**2; r = np.sqrt(r2); g += F32(W/(4*math.pi))/r2*(.30+.70*((1-(m-s)/r)/2)**1.5)*ss(14, 40, r)          # pieces of the house in front of the fire stay dark shapes
    return 1+(g*ground).clip(0, 3)[..., None]*np.array([1, .42, .12], F32), (a*air)[..., None]*np.array([1, .55, .22], F32)
def gunlight(n, e, D, L, z):
    """every shot of the guns lights up its crew, the sandbags and the wet ground for one picture"""
    o = np.ones((*z.shape, 1), F32); d, s = (D/L[..., None]).astype(F32), (z*L).astype(F32)
    for _, p, q, k in wisps.flashes(n/24): v = (p+q*.6-e).astype(F32); m = d@v; r = np.sqrt(np.maximum(v@v-m*m, 0)+(s-m)**2+.6); o = o+(27*k/r**2*(.30+.70*((1-(m-s)/r)/2)**1.5)).clip(0, 2.6)[..., None]*np.array([1, .66, .34], F32)
    return o
def burners(n, w, h, g=8):
    """how far away the engine flames are, pixel by pixel (inf: none there). They are light without a body, so Blender counts them to the land or sea far behind them"""
    m, Z, (y, x) = n/24, np.full((-(-h//g), -(-w//g)), np.inf, F32), (np.mgrid[0:-(-h//g), 0:-(-w//g)]+.5)*g
    for t in np.linspace(-.0075, .0075, 5) if 16.1 < m < 20 or 35.5 < m < 46.7 else ():          # burners on (strike.power), shutter open
        e, f, u, z = (q[0] for q in X.camera(m+t)); r = np.cross(f, u); k = w/2/(18/z)
        for J in X.JETS:
            for p in X.body(J, X.W(m+t), [(-7.3-.3*i, s, 2.135) for i in range(21) for s in (-.452, .452)])-e:
                d = p@f
                if d > .5: a = np.hypot(x-w/2-p@r/d*k, y-h/2+p@u/d*k) < .75/d*k+g; Z[a] = np.minimum(Z[a], d)
    return Z.repeat(g, 0).repeat(g, 1)[:h, :w]
def behind(a, q):
    """colours a count where q is 1; the holes between are filled from around them, coarse to fine"""
    if min(q.shape) < 6: return np.broadcast_to((a*q[..., None]).sum((0, 1))/max(q.sum(), 1e-6), a.shape)
    s = G.half(q[..., None]); return a*q[..., None]+(1-q[..., None])*G.twice(behind(G.half(a*q[..., None])/np.maximum(s, 1e-6), (s[..., 0] > 0).astype(F32)), *q.shape)
def shock(a, z, n, e, D, L):
    """the blast wave: a shell of dense air that runs out from the building, bends the light and drags a short white mist behind it"""
    import blaze; t = blaze.T(n); R = 338*t+11*(1-math.exp(-max(t, 0)/.035)); C = np.array([X.TX, 0, X.TZ+8.])-e; far = float(np.linalg.norm(C))
    if t <= 0 or R > far-6: return a
    h, w = a.shape[:2]; d = D/L[..., None]; m = d@C; b = np.sqrt(np.maximum(far**2-m**2, 0)); b = np.where(m > 0, b, 1e6); gy, gx = np.gradient(b); g = np.sqrt(gx**2+gy**2)+1e-6; th = .55+.022*R; q = np.exp(-((R-b)/th)**2*np.where(b > R, 9, 1))*(z*L > far-R); A = w/1920*17*(26/max(R, 26))**.45; a = G.warp(a, -gx/g*q*A, -gy/g*q*A)
    a = a*(1+.16*q-.10*np.exp(-((R-b)/th-1.6)**2)*(z*L > far-R))[..., None]; k = max(0, 1-abs(R-52)/40.); T_ = .13*R; path = (np.sqrt(np.maximum(R*R-b*b, 0))-np.sqrt(np.maximum((R-T_)**2-b*b, 0)))/math.sqrt(R*R-(R-T_)**2); v = .40*k*path**1.4*(z*L > far-R)*ss(-2, 5, e[2]+d[..., 2]*m-X.TZ); return (a*(1-v[..., None])+v[..., None]*np.array([.50, .47, .44])).astype(F32)
if __name__ == '__main__':
    opt = dict(q.split('=', 1) for q in sys.argv[1:] if '=' in q); src, out = [q for q in sys.argv[1:] if '=' not in q]; os.makedirs(out, exist_ok=True); T_ = tempfile.TemporaryDirectory(dir=out, prefix='helper_files_', ignore_cleanup_errors=True); tmp = T_.name; fire = opt.get('fire', HERE+'/8_work/simulations/fire/hit')
    P = sorted(int(q[1:5]) for q in os.listdir(src) if q.startswith('i') and q.endswith('.exr') and 'part' not in q); P = [int(q) for q in opt['only'].split(',')] if 'only' in opt else P; a0 = G.load('%s/i%04d.exr' % (src, P[0]))[0]; h, w = a0.shape[:2]; T = horizon()
    C = {n: [q[0] for q in X.camera(n/24)] for n in P}; [os.makedirs(tmp+q, exist_ok=True) for q in ('/z', '/zs')]
    for n in P: a, al, m, zn, zf = parts('%s/i%04d.exr' % (src, n)); np.stack([zn, zf], -1).astype(F32).tofile('%s/z/z%04d.f32' % (tmp, n)); np.stack([np.where(al > .9985, -1, 0), zf], -1).astype(F32).tofile('%s/zs/z%04d.f32' % (tmp, n))          # -1: nothing of the sky shows here, the storm in clouds.glsl skips it
    wx = weather(P, C, w, h, tmp, int(opt.get('air', 12)))
    get = smoke(P, src, tmp, w, h, opt)
    for n in P:
        a, al, m, zn, zf = parts('%s/i%04d.exr' % (src, n)); e, D, L = rays(n, w, h); air = haze(D, T)*(1-.55*min(1, stormy.rain(n/24))); s, La, Ta = wx(n); k = 1-stormy.infra(n/24); q = float(np.interp(n/24, (9., 10., 11.4, 12.6, 16., 17.), (1, .36, .42, .62, .62, 1))); La, Ta, SG = La*q*k, 1-(1-Ta)*q*k, SIG*k;          # the air of the gorge glows, but the rock stays rock
        o = np.zeros((h, w, 3)); c = a/np.maximum(al, 1e-4)[..., None]; V, d = get(n) or (None, None)
        if V is not None: f = np.exp(-SG*.6*np.maximum(d, 0))[None, ..., None]; V = np.concatenate([V[..., :3]*f+air[None]*(1-f)*V[..., 3:], V[..., 3:]], -1)          # the same air lies before smoke and fire
        glow = 0
        if n >= 876: c = dark(c, n, e)
        if 730 < n < 874: z = np.where(al > .02, np.where(m > .5*al, zn, zf), 1e5); c = c*gunlight(n, e, D, L, z)
        if n >= 874: z = np.where(al > .02, np.where(m > .5*al, zn, zf), 1e5); q, glow = firelight(n, e, D, L, z, np.where((V[0][..., 3] > .5) & (d > 0), np.minimum(z, d), z) if V is not None else z, float(opt.get('ground', 2.4)), float(opt.get('airglow', 1.3e-5))); p = np.clip(m/np.maximum(al, 1e-4), 0, 1); S = e+D*z[..., None]; out_ = 1-((abs(S[..., 0]-X.TX-1) < 27) & (abs(S[..., 1]) < 38) & (S[..., 2] < X.TZ+24) & (S[..., 2] > X.TZ+.4)) if n < 877 else 1; k = float(ss(874, 879, n)); p = out_*(1-p)*k+.6*float(ss(875, 882, n))*p; c = c*(1+(q-1)*p[..., None]); glow = glow*k          # the light gets out only as the walls open; the front of the house stays dark
        Q = np.minimum(burners(n, w, h), np.where(m > .003, zn, np.inf)); hole = np.isfinite(Q); own = (al > .9) & ~hole; f1 = np.maximum(c-1.25*behind(c, own.astype(F32))-.02, 0)*hole[..., None] if (hole & (al-m > .003)).any() and own.any() else 0.          # light that is not of the land behind: flames, blurred edges of the jets
        for part, z, k in ((al-m, zf, 1), (m, zn, 2)):          # standing things, flying pieces: haze on the way to them, then the smoke before them
            f = np.exp(-SG*z*L)[..., None]; x = c*f+air*(1-f) if k == 2 else (c-f1)*Ta+La; o += part[..., None]*(V[k][..., :3]+(1-V[k][..., 3:])*x if V is not None else x)
        o += (1-al[..., None])*(V[0][..., :3]+(1-V[0][..., 3:])*s if V is not None else s); o += ((al-m)[..., None]*f1+a*np.maximum(1-al/1e-4, 0)[..., None])*(1-V[1][..., 3:]*((d > 0) & (d < Q))[..., None] if V is not None else 1); a = o; z = np.where(al > .02, np.where(m > .5*al, zn, zf), 1e5); z = np.where((V[0][..., 3] > .5) & (d > 0), np.minimum(z, d), z) if V is not None else z
        a = shock(a+glow, z, n, e, D, L)
        q = float(np.interp(n/24, (9.4, 10.6, 16.6, 18.), (0, 1, 1, 0)))          # sun in the gorge: deeper shadows, fuller colours
        if q > 0: Y = np.maximum(a@np.array([.2126, .7152, .0722]), 1e-5)[..., None]; a = np.maximum(Y+(a-Y)*(1+.22*q), 0)*np.clip(Y*2**float(np.interp(n/24, *zip(*EV)))/.20, .05, 4)**(.20*q)
        a = np.clip(veil.over(a, n/24, float(np.interp(n/24, *zip(*EV))), 5600), 0, 60.); save('%s/s13_%04d.exr' % (out, n), a, z)
    if 'jpg' in opt:
        G.LOOK[13] = dict(ev=((0, float(opt['ev'])),) if 'ev' in opt else EV, wb=5600, sat=1.10, glow=.16); pr = G.curve(); J = []
        for n in P: q = oiio.ImageBuf('%s/s13_%04d.exr' % (out, n)).get_pixels(oiio.FLOAT)[..., :3]; J.append(G.grade(np.ascontiguousarray(q), 13, n/24, n, w, pr)[:h, :w])
        k = int(opt.get('cols', 2)); J += [J[0]*0]*(-len(J) % k); im = np.concatenate([np.concatenate(J[i:i+k], 1) for i in range(0, len(J), k)]).astype(F32); o = oiio.ImageOutput.create(opt['jpg']); sp = oiio.ImageSpec(im.shape[1], im.shape[0], 3, 'uint8'); sp.attribute('CompressionQuality', 92); o.open(opt['jpg'], sp); o.write_image(np.ascontiguousarray(im)); o.close(); print(im.shape)
