"""The explosions as real flowing fire: what goes off where and when, the cameras, and a quick look at the result.
python 6_code/sea_sky_fire/blaze.py sim <hit|pillar|burst|launch> <folder> [dx=.5]      -> fields for every film picture, made by blaze.glsl
python 6_code/sea_sky_fire/blaze.py draw <same name> <folder> <out> [w=1920] [subs=6] [z=<folder with depths>] [only=880,890]      -> smoke and fire as pictures with coverage
python 6_code/sea_sky_fire/blaze.py look <out> <sheet.jpg> 880,890 [ev=.8]              -> over a plain sky, in the colours of the film"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, on_card          # HERE: the project folder
import sys, os, math, numpy as np

import mission as X, target
ss = target.ss; T = lambda n: float(X.W(n/24)-X.W(X.BLAST)); STEP = 1/192.
AT = np.array([X.TX, 0., X.TZ]); el, az = math.radians(14.5), math.radians(21.8); SUN = np.array([math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)])
DEPOT = ((-50., 76., 3.), (-39., 82., 3.), (-61., 71., 3.), (-44., 90., 3.)); TRUCKS = ((28., -62., 2.), (44., -66., 2.))          # small fuel store and tank lorries beside the building
NAMES, END = {'hit': (864, 978), 'pillar': (978, 1119), 'burst1': (610, 690), 'launch': (551, 584)}, 9999          # film pictures (24 a second of the mission)
CLOSE = 28.30          # the second missile blows up right behind the leader, in slow motion: only its light, its sparks and its blow reach the picture
def close(m):
    """place of that blast and the picture of the first one that looks the same at mission second m"""
    P, i0, _ = X.M2; return np.array(P[int(float(X.W(CLOSE))*X.HZ)]), 611+(float(X.W(m))-float(X.W(CLOSE)))*24
def steps(n): a, b = T(n-1), T(n); k = max(1, math.ceil((b-a)/STEP-1e-6)); return k, (b-a)/k
def hit(dx, lo=(-144., -112., 0.), sz=(256., 240., 208.), last=None, keep=0):
    """the building, its fuel tanks, everything that burns and flies"""
    w = target.wreck(); fl = target.Flight(w); r = np.random.default_rng(6); n = [int(round(q/dx/16))*16 for q in sz]; n0, n1 = NAMES['hit']; n1 = min(last or n1, END); t0 = T(n0-1); L = ['grid %d %d %d %g %g %g %g 5 1 .36 .05 3 0 1' % (*n, dx, *lo)]; L += ['solid '+' '.join('%.4f' % (q-(t0 if i == 6 and q < 1e8 else 0)) for i, q in enumerate(s)) for s in target.solids()]
    for c in ((0, 0, 7.5, 8, 11, 6.5, 60, .0005, 0, 0, 0, 2.5, 1.7, .5, .5), (0, 0, 8, 17, 24, 8, 58, .014, 0, 0, 0, 2.3, 1.8, 1.0, 1.4), (0, 0, 12, 14, 18, 11, 105, .036, 0, 0, 14, 2.3, 2.0, .8, 1.2), (-12, -18, 9, 11, 11, 9, 70, .046, -14, -16, 12, 2.1, 1.7, .9, 1.6), (-11, 19, 9, 11, 11, 9, 70, .050, -12, 18, 14, 2.1, 1.7, .9, 1.6), (13, -17, 9, 10, 10, 9, 70, .054, 16, -16, 12, 2., 1.6, .9, 1.6), (12, 18, 10, 10, 10, 9, 70, .058, 14, 16, 16, 2., 1.6, .9, 1.6), (3, 6, 22, 13, 14, 12, 120, .068, 0, 0, 22, 1.7, 2.6, .8, .8), (-6, -10, 32, 10, 10, 10, 80, .10, -8, -12, 18, 1.4, 2.6, .8, .8), (6, 12, 38, 10, 10, 10, 70, .14, 7, 12, 16, 1.3, 2.6, .8, .5),
              (*DEPOT[0][:2], 7, 10, 10, 8, 70, 1.02, -10, 6, 24, 2.7, 1.9, .2, .5), (*DEPOT[1][:2], 7, 9, 9, 8, 60, 1.36, -4, 8, 26, 2.7, 1.8, .2, .5), (*DEPOT[2][:2], 8, 12, 12, 9, 80, 1.80, -14, 2, 30, 2.8, 2.1, .2, .5), (*DEPOT[3][:2], 7, 10, 10, 8, 66, 2.12, 0, 10, 26, 2.7, 1.9, .2, .5), (*TRUCKS[0][:2], 5, 9, 8, 7, 58, .80, 6, -12, 20, 2.7, 1.8, .2, .5), (*TRUCKS[1][:2], 6, 10, 9, 8, 66, 1.55, 10, -8, 26, 2.8, 2.0, .2, .5),
              (71, 77, 9, 11, 11, 9, 60, 1.45, 0, 0, 14, 2.6, 1.3, .4, .2), (71, 77, 20, 11, 11, 10, 70, 1.52, 0, 0, 14, 2.5, 1.2, .6, .1), (82, 90, 9, 13, 13, 10, 66, 1.99, 0, 0, 14, 2.6, 1.3, .5, .1), (60, 68, 14, 11, 11, 10, 60, 2.06, 0, 0, 14, 2.5, 1.2, .5, .1), (-60, 96, 7, 6, 6, 6, 46, 2.60, 0, 0, 5, 2.6, .9, .4, .8)): L.append('charge '+' '.join('%g' % (q-t0 if i == 7 else q) for i, q in enumerate(c)))
    sp = np.linalg.norm(w['V0'], axis=1); go = np.nonzero((w['T0'] < 1e8) & (w['T0'] > 0))[0]; big = go[np.argsort(-(w['S'][go]**.8*sp[go]*(w['V0'][go, 2]/sp[go]+.6)))]; trail = big[:150][::2]; fire = set(trail[::3].tolist()); puff = go[r.permutation(len(go))[:420]]
    spots = np.c_[r.uniform(-21, 21, 16), r.uniform(-28, 28, 16), r.uniform(.5, 3, 16)]; pools = [(*DEPOT[0][:2], 1.), (*DEPOT[1][:2], 1.), (71, 77, 1.), (79, 86, 1.), (66, 88, 1.), (*DEPOT[2][:2], 1.), (*DEPOT[3][:2], 1.), (*TRUCKS[0][:2], 1.), (*TRUCKS[1][:2], 1.)]; lit = (1.2, 1.5, 1.6, 2.0, 2.1, 1.9, 2.2, .95, 1.7)
    for f in range(n0, n1):
        k, dt = steps(f); a, b = T(f-1), T(f); L.append('frame %d %d %.6f %d' % (f, k, dt, b > -.001 and f >= keep)); (p, _), (q, _) = fl.at(a), fl.at(b)
        def e(x, y, rad, soot, v, pull, heat, fuel, dust, swirl): L.append('e '+' '.join('%.3f' % z for z in (*x, *y, max(rad, .75*dx), soot, *v, pull, heat, fuel, dust, swirl)))
        if a < 0: e(np.array([0, 0, 17.4]), np.array([0, 0, 18.2]), 1.5, 6, (r.uniform(-4, 4), r.uniform(-4, 4), 34), 40, 0, 0, 60, .5)          # the bomb goes through the roof: a jet of dust shoots out of the hole
        for i in trail:
            u = b-w['T0'][i]; s = w['S'][i]; v = (q[i]-p[i])/max(b-a, 1e-4)
            if .02 < u < 3.2 and np.linalg.norm(v) > 3: j = 1-u/3.2; h = i in fire; e(p[i], q[i], .55*s**.6*(.6+.4*j), (15 if h else 2.)*j, v*.30, 7, 1.6*j if h else 0, .45*j if h else 0, (3 if h else 13)*j, .35)
        for i in puff:
            u = b-w['T0'][i]
            if 0 < u < .20: v = (q[i]-p[i])/max(b-a, 1e-4); e(p[i], q[i], 1.0+4*u, 0, v*.5, 9, 0, 0, 70*(1-u/.20), .4)
        for i, c in enumerate(spots):
            if b > .35+.03*i: g = float(ss(.35+.03*i, 1.1+.03*i, b)); c = c+[.9*math.sin(b*3+i), .9*math.cos(b*2.3+i*2), 0]; e(c, c+[0, 0, 2.5], 2.4+(i % 4)*.8, 5*g, (0, 0, 10), 5, 2.0*g, 1.5*g, 0, .6)
        for i, c in enumerate(pools):
            if b > lit[i]: g = float(ss(lit[i], lit[i]+.6, b)); e(np.array(c, float), np.array(c, float)+[0, 0, 2.5], 4.4, 7*g, (0, 0, 11), 5, 2.1*g, 1.7*g, 0, .6)
    return L, AT
def pillar(dx):
    """the same fire seen from far away, ten seconds on: a dark column over the valley"""
    global STEP; STEP = 1/96; dx = max(dx, 2.); return hit(dx, (-290., -240., 0.), (512., 480., 608.), 1119, 978)          # the smoke must never reach a wall of this room: seen from above it would end there like a box
def clock(n0, n1, L, f):
    """one block for every film picture; f(a, b) -> lines, seconds since the start of the plan"""
    t0 = T(n0-1)
    for n in range(n0, min(n1, END)): k, dt = steps(n); L.append('frame %d %d %.6f 1' % (n, k, dt)); L += f(T(n-1)-t0, T(n)-t0)
    return L
E_ = lambda x, y, rad, soot, v, pull, heat, fuel, dust, swirl: 'e '+' '.join('%.3f' % z for z in (*x, *y, rad, soot, *v, pull, heat, fuel, dust, swirl))
def burst1(dx):
    """the first missile bursts at a flare: flash, dirty ball of smoke, hot splinters that draw threads"""
    dx = min(dx, .4); n0, n1 = NAMES['burst1']; P, i1 = X.M1[0], X.M1[2]; v = (P[i1-2]-P[i1-6]); v = v/np.linalg.norm(v); t = i1/X.HZ-float(X.W((n0-1)/24)); r = np.random.default_rng(3); s = 64.; n = int(round(s/dx/16))*16; L = ['grid %d %d %d %g %g %g %g 2 0 1 .30 .10 7 0 1' % (n, n, n, dx, -s/2, -s/2, -s/2)]
    for c in ((0, 0, 0, 1.5, 1.5, 1.5, 85, 0, *(v*70), 3.0, 1.5, 1.0, 0), (*(v*2.2+[.6, 1.2, .4]), 1.3, 1.3, 1.3, 62, .012, *(v*85+[0, 16, 8]), 2.7, 1.3, 1.2, 0), (*(v*1.5+[-.5, -1.3, .8]), 1.2, 1.2, 1.2, 58, .020, *(v*60+[0, -18, 14]), 2.6, 1.2, 1.3, 0), (*(v*-1.4+[.3, .2, -1.2]), 1.2, 1.2, 1.2, 50, .030, *(v*40+[4, 0, -16]), 2.4, 1.1, 1.3, 0)): L.append('charge '+' '.join('%g' % (q+t if i == 7 else q) for i, q in enumerate(c)))
    d = r.normal(size=(26, 3)); d = d/np.linalg.norm(d, axis=1)[:, None]; u = d*r.uniform(45, 120, 26)[:, None]+v*70; k = r.uniform(1.2, 2.4, 26)
    def f(a, b):
        o = []; at = lambda i, q: u[i]*(1-math.exp(-k[i]*max(q, 0)))/k[i]-np.array([0, 0, 4.9])*max(q, 0)**2
        for i in range(26):
            q = b-t
            if .01 < q < 1.1: p0, p1 = at(i, a-t), at(i, q); o.append(E_(p0, p1, .42, 34*(1-q/1.1), (p1-p0)/(b-a)*.15, 6, 1.9*(1-q/1.1)**2, .5*(1-q/1.1)**2, 0, .25))
        return o
    return clock(n0, n1, L, f), P[i1]
def launch(dx):
    """the shot: fire out of the back of the tube, smoke and dust roll away over the ground, a white column follows the missile"""
    import wisps; dx = min(dx, .25); n0, n1 = NAMES['launch']; q, d = (np.array(z) for z in wisps.TUBE[0]); at = np.array([X.GUN[0], X.GUN[1], X.TZ]); lo, sz = (-44., -30., 0.), (76., 60., 44.); n = [int(round(z/dx/16))*16 for z in sz]; L = ['grid %d %d %d %g %g %g %g 3 1 1 .30 .05 9 0 1' % (*n, dx, *lo)]; L += ['solid -5.6 5.4 -1.5 1.5 .9 2.5 99', 'solid 2.6 5.4 -1.5 1.5 2.5 3.3 99']; t0 = float(X.W((n0-1)/24)); t1 = X.M1[1]/X.HZ-t0; back = q-d*7.6-at; r = np.random.default_rng(4); hitp = back-d*(back[2]/d[2]-.5) if d[2] > .1 else back
    def f(a, b):
        o = []; u = b-t1
        if u <= 0: return o
        g = math.exp(-u/.16)
        if g > .02: o += [E_(back, back-d*2.0, .55, 60*g, -d*165, 70, 2.7*g**.5, 2.2*g, 6*g, .5), E_(q, q+d*1.2, .60, 45*g, d*70, 40, 2.3*g**.5, 1.3*g, 0, .5) if u < .22 else E_(back, back-d*1.0, .5, 20*g, -d*90, 40, 1.2*g, .6*g, 0, .5)]          # out of both ends of the tube
        if u < .75:
            j = (1-u/.75)
            for z in range(7): w = z*2*math.pi/7+.4; s = np.array([math.cos(w), math.sin(w), .10]); c = hitp+s*(1.5+16*u); c[2] = .7; o.append(E_(c, c+s*1.5, 1.1+2.0*u, 5*j, s*34*j+np.array([0, 0, 2.]), 9, .25*j, 0, 42*j, .8))
        return o
    t_ = T(n0-1); heat, fuel, soot, dust, rad = 1.35, .30, 45, 220, .80
    for n in range(n0, min(n1, END)):          # the exhaust follows the missile in every small step, piece joins piece: with gaps every piece swells into a ball of its own
        k, dt = steps(n); a, b = T(n-1)-t_, T(n)-t_; base = f(a, b)
        for j in range(k):
            L.append('frame %d 1 %.6f %d' % (n, dt, j == k-1)); L += base; z = np.array([a+(b-a)*j/k, a+(b-a)*(j+1)/k])
            if z[1] > t1:
                p, v = wisps.sam(0, np.maximum(z, t1)+t0); p = p-at
                g = 1-float(ss(9., 45., p[1][2]))
                if p[1][2] < sz[2]+4: L.extend([E_(p[1], p[0]-v[0]*.8, rad*(.52+.48*g), soot, -v[1]*75, 60, heat*(.80+.20*g), fuel*(.30+.70*g), dust, .45), E_(p[1], p[0]-v[0]*.8, rad*.42*(.60+.40*g), 0, -v[1]*110, 70, 3.0*(.75+.25*g), fuel*.5, 0, .30)])          # a dark orange skin round a white hot core: thick at the tube, thinner on the way up, until only the trail is left
    return L, at
def camera(n, w, blur=.18):
    """both ends of the shutter: place, view, up, tangent of half the width"""
    o = []
    for d in (-blur/2, blur/2): e, f, u, z = (np.asarray(q[0], float) for q in X.camera(np.array([n/24+d/24]))); f = f/np.linalg.norm(f); u = u-f*(u@f); o += [*e, *f, *(u/np.linalg.norm(u)), 18./float(z)]
    return o
_L = {}
def lamps(n):
    """the burning base as at most twelve lamps: places, power in watts as isle.py sets it, size"""
    k = 'hit' if n < 978 else 'pillar'
    if n < NAMES['hit'][0]: return []
    if k not in _L: p = HERE+'/8_work/simulations/fire/'+k; _L[k] = np.loadtxt(p+'/lights.txt'), np.loadtxt(p+'/at.txt')
    A, at = _L[k]; q = [(A[A[:, 0] == n+j], v) for j, v in ((-1, .25), (0, .5), (1, .25))]; x = np.concatenate([b[:, 1:4] for b, v in q]); w = np.concatenate([b[:, 4]*v for b, v in q])
    if w.sum() <= 0: return []
    c = np.unique(np.floor(x/24).astype(int), axis=0, return_inverse=True)[1].ravel(); E = np.bincount(c, w); M = np.stack([np.bincount(c, w*x[:, i])/E for i in range(3)], 1); r = np.sqrt(np.bincount(c, w*((x-M[c])**2).sum(1))/E); b = np.argsort(-E)[:12]
    return list(zip(M[b]+at, E[b]*(E.sum()/E[b].sum()*3.2*.66*3.5/(.75 if n == 978 else 1)), np.hypot(r[b], 7)))
SKY, GND, SUNE = (.36, .43, .52), (.16, .13, .10), (3.79, 2.80, 1.66)          # mean light from above and below, sun: as in the scene
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if '=' not in q]; opt = dict(q.split('=', 1) for q in sys.argv[1:] if '=' in q); END = int(opt.get('end', 9999))
    if a[0] == 'sim': os.makedirs(a[2], exist_ok=True); L, at = globals()[a[1]](float(opt.get('dx', .5))); open(a[2]+'/plan.txt', 'w').write('\n'.join(L)+'\n'); np.savetxt(a[2]+'/at.txt', at); open(a[2]+'/start.txt', 'w').write('%.6f\n' % float(X.W(((NAMES['hit'] if a[1] == 'pillar' else NAMES[a[1]])[0]-1)/24))); on_card('blaze', 'sim', a[2]+'/plan.txt', a[2])
    if a[0] == 'draw':
        os.makedirs(a[3], exist_ok=True); w = int(opt.get('w', 1920)); h = int(w*804/1920)//2*2; at = np.loadtxt(a[2]+'/at.txt'); fr = [int(q) for q in opt['only'].split(',')] if 'only' in opt else range(*NAMES[a[1]]); J = []
        for n in fr:
            p = '%s/s%04d.zst' % (a[2], n)
            if os.path.exists(p): J.append('\t'.join(map(str, ['v%04d' % n, p, '%s/z%04d.f32' % (opt['z'], n) if 'z' in opt else '-', n*7 % 1000, *('%.6g' % q for q in (*at, *camera(n, w), *SUN, *(q*(2.4 if a[1] == 'pillar' else 1.) for q in SUNE), *SKY, *GND, *(float(q) for q in opt.get('haze', '.62,.56,.48,.00025').split(',')), float(opt.get('soot', 1.1)), float(opt.get('dust', 1.6 if a[1] == 'pillar' else .065 if a[1] == 'hit' else .30)), float(opt.get('glow', 1.)), .18*(T(n)-T(n-1)), float(opt.get('lite', .06 if a[1] == 'pillar' else 1.)), float(opt.get('bend', 46 if a[1] == 'pillar' else 0)), *(u for F, W, R in (lamps(n) if a[1] in ('hit', 'pillar') and 'dark' not in opt else ()) for u in (*F, R, W*float(opt.get('lamp', 1.6))))))])))
        open(a[3]+'/job.txt', 'w').write('\n'.join(J)+'\n'); on_card('blaze', 'draw', w, h, a[3]+'/job.txt', a[3], opt.get('subs', 6))
    if a[0] == 'look':
        needs('blender python'); import grade, OpenImageIO as oiio; fr = [int(q) for q in a[3].split(',') if os.path.exists('%s/v%04d.f32' % (a[1], int(q)))]; w = int(opt.get('w', 960)); h = int(w*804/1920)//2*2; grade.LOOK[99] = dict(ev=((0, float(opt.get('ev', .8))),), wb=5600, sat=1.10, glow=.14); pr = grade.curve(); R = []
        for n in fr:
            d = np.fromfile('%s/v%04d.f32' % (a[1], n), np.float32); v = d[:w*h*4].reshape(h, w, 4); c = camera(n, w); f, u, tn = np.array(c[3:6]), np.array(c[6:9]), c[9]; r = np.cross(f, u); y, x = np.mgrid[0:h, 0:w]; D = f+r*((x+.5)/w*2-1)[..., None]*tn+u*(1-(y+.5)/h*2)[..., None]*tn*h/w; D /= np.linalg.norm(D, axis=-1, keepdims=True); z = D[..., 2:]; g = np.clip(1-z*2.2, 0, 1)**2; s = D@SUN; bg = np.where(z > 0, np.array([.30, .44, .66])*(1-g)+np.array([.80, .74, .66])*g+np.array([1.6, 1.1, .6])*np.clip(s, 0, 1)[..., None]**60, np.array([.10, .085, .05])); b = grade.grade((v[..., :3]+(1-v[..., 3:])*bg).astype(np.float32), 99, 0., n, w, pr); R.append(b[:h, :w])
        k = int(opt.get('cols', 2)); R += [R[0]*0]*(-len(R) % k); im = np.concatenate([np.concatenate(R[i:i+k], 1) for i in range(0, len(R), k)]).astype(np.float32); o = oiio.ImageOutput.create(a[2]); o.open(a[2], oiio.ImageSpec(im.shape[1], im.shape[0], 3, 'uint8')); o.write_image(np.ascontiguousarray(im)); o.close(); print(im.shape)
