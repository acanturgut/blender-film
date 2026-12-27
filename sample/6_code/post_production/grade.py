"""Layered EXR -> finished picture: cloud in front, heat haze, water on the lens, glow, colour, grain.
python 6_code/post_production/grade.py <outdir> <shot> [first last step] [w=1920] [jobs=8] [raw]  ->  <outdir>/png/s<shot>_%04d.png
Everything up to the film curve happens in scene light; colour toning, sharpening and grain on the finished picture."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE, OCIO; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os, json, math, subprocess
import numpy as np, OpenImageIO as oiio, PyOpenColorIO as O
F32 = np.float32; K = .034
CFG = OCIO
ss = lambda a, b, x: (lambda q: q*q*(3-2*q))(np.clip((x-a)/(b-a), 0, 1))
#      exposure at seconds, white point (K), saturation, glow, haze jets
LOOK = {1: dict(wisps=3.35, ev=((0, 1.0), (3.1, 1.0), (4.1, .95), (6., 1.15)), wb=5500, sat=1.10, glow=.10), 2: dict(ev=((0, .75), (4.8, .70)), wb=5500, sat=1.12, glow=.09, top=5., drops=2.58), 3: dict(ev=((0, .55),), wb=5700, sat=1.08, glow=.16, haze=1.), 4: dict(ev=((0, .75),), wb=5600, sat=1.08, glow=.12, haze=.5),
        5: dict(ev=((0, .55), (.76, .55), (1.02, -.25), (2.25, -.25)), wb=5600, sat=1.12, glow=.20, haze=1.), 6: dict(ev=((0, .75),), wb=5600, sat=1.10, glow=.14, haze=1.), 7: dict(ev=((0, .75), (1.4, .7), (2.0, .25), (3.7, .35)), wb=5600, sat=1.10, glow=.13, haze=1.), 8: dict(ev=((0, .0), (.38, .0), (1.4, 1.0), (3.5, .9), (5.5, .85), (8.25, .8)), wb=5500, sat=1.12, glow=.10, pale=.5),
        9: dict(ev=((0, .85),), wb=5500, sat=1.12, glow=.10, top=5.), 10: dict(ev=((0, .75),), wb=5600, sat=1.09, glow=.13, haze=.6), 11: dict(ev=((0, .80),), wb=5600, sat=1.08, glow=.12),
        12: dict(ev=((0, .80), (2.6, .80)), wb=5500, sat=1.12, glow=.10, pale=.5), 13: dict(ev=((0, .8),), wb=5500, sat=1.10, glow=.10), 14: dict(ev=((0, .75),), wb=5600, sat=1.10, glow=.13)}

def load(p):
    """colour (premultiplied), coverage, distance along the view; every pass is a part of its own in the file"""
    D = {}
    for i in range(oiio.ImageBuf(p).nsubimages): b = oiio.ImageBuf(p, i, 0); a = b.get_pixels(oiio.FLOAT); D.update({c.split('.', 1)[-1]: a[..., k] for k, c in enumerate(b.spec().channelnames)})
    z = next(v for k, v in D.items() if k.startswith('Depth')); return np.nan_to_num(np.stack([D['Combined.'+c] for c in 'RGB'], -1), posinf=0).astype(F32), D['Combined.A'].clip(0, 1), z
def smooth(a, n=1):
    for _ in range(n):
        for ax in (0, 1): q = np.pad(a, [(1, 1) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); s = lambda i, j: q[tuple(slice(i, j) if k == ax else slice(None) for k in range(a.ndim))]; a = (s(0, -2)+2*s(1, -1)+s(2, None))/4
    return a
def half(a): h, w = a.shape[0]//2*2, a.shape[1]//2*2; return (a[:h:2, :w:2]+a[1:h:2, :w:2]+a[:h:2, 1:w:2]+a[1:h:2, 1:w:2])/4
def twice(a, h, w): q = np.repeat(np.repeat(a, 2, 0), 2, 1); q = np.pad(q, ((0, max(0, h-q.shape[0])), (0, max(0, w-q.shape[1])))+((0, 0),)*(a.ndim-2), mode='edge')[:h, :w]; return smooth(q)
def glow(a, amount, top=60., pale=.2):
    """light scattered in the lens: every size of halo adds a little, strong lights also draw a faint horizontal streak"""
    P = [np.minimum(a, top)]
    while min(P[-1].shape[:2]) > 12: P.append(half(smooth(P[-1])))
    g = P[-1]*.9
    for q in P[-2:0:-1]: g = twice(g, *q.shape[:2])*.80+smooth(q)*.42
    g = twice(g, *a.shape[:2]); g /= 1.9; g = g*(1-pale)+(g@np.array([.2126, .7152, .0722], F32))[..., None]*np.array([1.08, 1., .92], F32)*pale          # low sun would tint the haze yellow, and a blue-grey hull olive
    s = P[2]*np.maximum(0, 1-4/np.maximum(P[2]@np.array([.2126, .7152, .0722], F32), 1e-3))[..., None]; n = s.shape[1]; k = np.exp(-np.abs(np.arange(-n, n+1))/(n*.085)); k /= k.sum(); f = np.fft.irfft(np.fft.rfft(s, 4*n, axis=1)*np.fft.rfft(k, 4*n)[None, :, None], 4*n, axis=1)[:, n:2*n].astype(F32); f = twice(twice(smooth(f), *P[1].shape[:2]), *a.shape[:2])
    return a*(1-amount)+g*amount+f*np.array([.55, .75, 1.], F32)*amount*.55
def warp(a, dx, dy):
    """bilinear look-up at a displaced position"""
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(F32); x = np.clip(x+dx, 0, w-1.001); y = np.clip(y+dy, 0, h-1.001); i, j = x.astype(int), y.astype(int); u, v = (x-i)[..., None], (y-j)[..., None]; return (a[j, i]*(1-u)+a[j, i+1]*u)*(1-v)+(a[j+1, i]*(1-u)+a[j+1, i+1]*u)*v
def field(h, w, cell, seed):
    """smooth random field, one bump per 'cell' pixels"""
    r = np.random.default_rng(seed); n, m = int(h/cell)+4, int(w/cell)+4; g = r.normal(size=(n, m)).astype(F32); y, x = np.mgrid[0:h, 0:w].astype(F32)/cell; i, j = y.astype(int), x.astype(int); u, v = y-i, x-j; u, v = u*u*(3-2*u), v*v*(3-2*v); return (g[i, j]*(1-v)+g[i, j+1]*v)*(1-u)+(g[i+1, j]*(1-v)+g[i+1, j+1]*v)*u
def see(q, p, h, w):
    """world position -> pixel, distance along the view, pixels per metre"""
    d = np.asarray(p)-q['cam']; z = float(d@q['fwd']); f = w/2/q['tan']/max(z, 1e-3); return w/2+float(d@q['right'])*f, h/2-float(d@q['up'])*f, z, f
def sample2(g, u, v):
    """smooth lookup in a small periodic grid of numbers"""
    n, m = g.shape; i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, e = (u-i).astype(F32), (v-j).astype(F32); f = f*f*(3-2*f); e = e*e*(3-2*e); i0, i1, j0, j1 = i % n, (i+1) % n, j % m, (j+1) % m; return (g[i0, j0]*(1-f)+g[i1, j0]*f)*(1-e)+(g[i0, j1]*(1-f)+g[i1, j1]*f)*e
def nearest(z, n):
    """distance of the nearest thing within n pixels, so soft edges count as part of the thing in front"""
    for _ in range(max(1, n)): z = np.minimum(np.minimum(z, np.roll(z, 1, 0)), np.roll(z, -1, 0)); z = np.minimum(np.minimum(z, np.roll(z, 1, 1)), np.roll(z, -1, 1))
    return z
def haze(a, z, q, t, amount, f):
    """hot exhaust bends the light: far things behind the plume shimmer, the aircraft's own wing right beside it does not"""
    h, w = a.shape[:2]; s = w/1920; M = np.zeros((h//4, w//4), F32); B = M+0; y, x = np.mgrid[0:h//4, 0:w//4].astype(F32)*4
    p, n = np.array(q['jets']['Launch']), np.array(q['nose']['Launch']); hot = .45+1.*float(ss(-4.8, -4.5, t)); P = [(p-n*(7.4+e)+np.array([0, 0, 1.9-.02*e+(max(0, e-4.)*.85 if t < .4 else 0)]), .55+.11*e, math.exp(-e/11)) for e in np.arange(0, 26 if t > .4 else 13, 1.3)]
    for c, r, k in P:
        u, v, d, m = see(q, c, h, w)
        if d > .5 and m*r < w: G_ = k*np.exp(-((x-u)**2+(y-v)**2)/(1.6*m*r)**2); M += G_; B += G_*d
    if M.max() < .01: return a
    D = twice(twice(B/np.maximum(M, 1e-6), h//2, w//2), h, w); M = twice(twice(np.minimum(M, 1.2), h//2, w//2), h, w); Z = nearest(np.nan_to_num(z, posinf=1e6).clip(.1, 1e6), round(3*s)); M = M*ss(D+.5, D+2.5, Z)*(1-D/Z).clip(0, 1)          # the shift grows with the way from the hot air to the thing behind it
    if M.max() < .01: return a
    m = see(q, p-n*9, h, w); C = min(1., max(.4, .35*m[3]/26/s)) if m[2] > .5 else 1.; dx = field(h, w, 26*C*s, f*7+1)+.4*field(h, w, 11*C*s, f*7+2); dy = field(h, w, 22*C*s, f*7+3)+.4*field(h, w, 10*C*s, f*7+4); g = M*amount*hot*1.5*s          # eddies of about 35 cm, seen from far away they are small
    (u, v, d, _), (U, V, E, _) = (see(q, p-n*k, h, w) for k in (8, 11)); r = np.array([V-v, U-u]) if min(d, E) > .5 else np.array([60*s, 0]); r *= min(1, 130*s/max(np.hypot(*r), 1e-3)); R = [np.rint(r*i/8).astype(int) for i in range(9)]          # the exhaust streams about 3 m past while the shutter is open: a soft shimmer, no hard ripples
    y, x = np.mgrid[0:h, 0:w]; out = 0
    for i in R:
        X, Y = (np.roll(e, i, (0, 1))*g for e in (dx, dy)); near = Z[np.clip(np.rint(y+Y).astype(int), 0, h-1), np.clip(np.rint(x+X).astype(int), 0, w-1)] < .8*Z; X[near] = Y[near] = 0; out = out+warp(a, X, Y)          # never drag the edge of something nearer into the background
    return out/9
def soft(h, w, cx, cy, seed):
    """perfectly smooth random field (band-limited noise), about cx by cy pixels per bump, periodic so it can run down the picture"""
    g = np.fft.rfft2(np.random.default_rng(seed).standard_normal((h//4, w//4))); y, x = np.fft.fftfreq(h//4)[:, None]*4, np.fft.rfftfreq(w//4)*4; f = np.fft.irfft2(g*np.exp(-2*((x*cx)**2+(y*cy)**2)/16*9.87), s=(h//4, w//4)).astype(F32); f /= np.abs(f).max(); return twice(twice(f, h//2, w//2), h, w)
def wisps(a, z, q, x, end):
    """shreds of the cloud rush past while the jet is still inside it: one layer behind the jet, two in front of it, along the line of flight"""
    k = 1-float(ss(end-.55, end, x))
    if k <= 0: return a
    h, w = a.shape[:2]; d = -np.array(q['nose']['Fly0']); u, v = float(d@q['right']), -float(d@q['up']); l = math.hypot(u, v); u, v = u/l, v/l; Y, X = np.mgrid[0:h, 0:w].astype(F32)/w; X, Y = X-.5, Y-h/w/2; s, c = X*u+Y*v, Y*u-X*v; C = np.median(a[z > 60][::97], 0) if (z > 60).any() else a.mean((0, 1)); M = smooth((z > 60).astype(F32)[..., None], 5)          # distance flickers behind glass: soften the mask
    for i, (speed, lx, ly, amount) in enumerate(((.55, .26, .050, .42), (1.8, .50, .11, .30), (3.9, 1.1, .24, .46))):
        g = np.random.default_rng(90+i).random((61, 64)).astype(F32); U, W_ = c/ly+30, (s-speed*x)/lx+400; m = .66*sample2(g, U, W_)+.34*sample2(g, U*2.7+9, W_*2.3+5); al = k*amount*ss(.50, .86, m)
        if i == 0: b = a*(1-k*.30*ss(.50, .12, m))[..., None]; a = a*(1-M)+(b*(1-al[..., None])+C*1.7*al[..., None])*M
        else: a = a*(1-al[..., None])+C*1.25*al[..., None]
    return a.astype(F32)
def water(a, t, t0, s, seed=5, off=1e9):
    """the bow wave reaches the camera: a wall of foam, a film of water running off the glass, then drops that hold the whole scene upside down; at second off the camera flies on and the wind takes them away"""
    h, w = a.shape[:2]; q = t-t0; rng = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(F32); lv = [a]
    for _ in range(4): lv.append(half(smooth(lv[-1])))
    up = lambda n: (lambda b: [b := twice(b, *z.shape[:2]) for z in lv[n-1::-1]][-1])(lv[n])
    if q > 0:                                                              # film and drops need time on the glass
        A = 30*s*math.exp(-q/.30); g = np.roll(soft(h, w, 260*s, 420*s, 3)+.5*soft(h, w, 110*s, 300*s, 4), int(q*1100*s), 0); gy, gx = np.gradient(g); wet = min(1, q/.06)*math.exp(-q/.42); b = up(2); b = a*(1-.75*wet)+b*.75*wet; a = warp(b, gx*A*60, gy*A*60)
        far = up(3); D = rng.random((64, 10))
        for c in D[np.argsort(D[:, 3])]:
            age = q-.02-.45*c[2]**1.3; gone = ss(0, .13, t-off-.10*c[9])
            if age < 0 or gone >= 1: continue
            R = (5+30*c[3]**2.4)*s*min(1, .55+age*9)*(1-.35*ss(.5, 2.2, age)); u, v = c[0]*w, c[1]*h*1.05+(max(0, age-.12)**1.6*210*c[3]**1.5+6*c[8])*s; u, v = u+(u-w/2)*.35*gone**2, v+(v-h/2)*.35*gone**2; k = int(R*1.6)+2; i0, i1, j0, j1 = max(0, int(v)-k), min(h, int(v)+k), max(0, int(u)-k), min(w, int(u)+k)
            if i0 >= i1 or j0 >= j1: continue
            I = np.s_[i0:i1, j0:j1]; X, Y = (x[I]-u)/R, (y[I]-v)/(R*(1.0+.30*c[4])); th = np.arctan2(Y, X); d = np.hypot(X, Y)/(1+.13*c[6]*np.cos(2*th+6.3*c[5])+.09*c[8]*np.cos(3*th+6.3*c[7])+.04*np.cos(5*th+6.3*c[9])); m = (1-gone)*ss(1.06, .74, d)[..., None]; n = np.clip(d, 0, 1); e = n/np.sqrt(np.maximum(1.12-n*n, .12)); th_x, th_y = np.cos(th), np.sin(th)
            px, py = np.clip(u-th_x*e*w*.16, 0, w-2).astype(int), np.clip(v-th_y*e*h*.30, 0, h-2).astype(int); c_ = far[py, px]*(1-.55*ss(.72, 1.02, n)*ss(.3, -.9, Y))[..., None]*(1+.35*ss(.6, .95, n)*ss(0, .9, Y))[..., None]; n_ = int(7*s)+1; m = smooth(m, n_); a[I] = a[I]*(1-m)+smooth(c_, n_)*m          # the glass is far too near to be sharp
    p = (q+.125)/.85                                                       # the burst itself: a wall of foam sweeps in from the ship's side within three pictures, covers the glass and runs off it for half a second
    if 0 < p < 1:
        l = a@np.array([.2126, .7152, .0722], F32); hi = float(np.percentile(l, 93)); run = 1.-(1.-min(1., p/.42))**2.2; dx, dy = -(1.25*w*run+.10*w*p), -(.34*h*run)+1.05*h*max(0., p-.30)**1.5; c, s_ = math.cos(.24), math.sin(.24); X, Y = (x*c+y*s_-dx*c)/s, (-x*s_+y*c-dy)/s; f = np.zeros((h, w), F32); k0 = 3.4-1.9*min(1., p/.5)
        for cell, amp, sd in ((520, 1., 1), (230, .75, 2), (100, .50, 3), (44, .32, 4), (19, .17, 5)): f += amp*sample2(np.random.default_rng(seed+20+sd).standard_normal((64, 64)).astype(F32), Y/cell, X/(cell*k0))          # lumps of foam, drawn out along their flight while they are fast
        f = f/1.35; u = x/w*.80+(1-y/h)*.20; come = 1.32-1.75*ss(0, .24, p); al = ss(come-.10, come+.34, u+.13*f); thin = ss(.26, .98, p+.13*f-.10*(y/h-.5)); al = al*(1-thin)**1.15; al = smooth(al.astype(F32), int(5*s)+1)
        gy, gx = np.gradient(smooth(f.astype(F32), int(6*s)+1)); m = al[..., None]; a = warp(a, gx*1500*s*al, gy*1500*s*al); base = up(4); foam = ss(-.9, 1.5, smooth(f.astype(F32), int(3*s)+1))[..., None]; col = base*(.58+.42*foam)+np.array([.94, 1., .985], F32)*hi*(.24+.86*foam**1.5)          # it glows with the light of the scene behind it
        a = a*(1-m*.96)+col*m*.96
    return a
def white(k):
    """gains that make daylight of this colour temperature neutral"""
    x = -4.6070e9/k**3+2.9678e6/k**2+.09911e3/k+.244063 if k < 7000 else .3127; y = -3*x*x+2.87*x-.275; X = np.array([x/y, 1, (1-x-y)/y]); g = 1/(np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]])@X); return (g/g[1]).astype(F32)
def curve():
    t = O.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX'); lk = O.LookTransform(src='Linear Rec.709', dst='Linear Rec.709', looks='AgX - Medium High Contrast'); c = O.Config.CreateFromFile(CFG)
    v = O.LegacyViewingPipeline(); v.setDisplayViewTransform(t); v.setLooksOverrideEnabled(True); v.setLooksOverride('AgX - Medium High Contrast'); return v.getProcessor(c).getDefaultCPUProcessor()

def grade(a, k, x, f, W, pr, sc=1.):
    L = LOOK[k]; h, w = a.shape[:2]; s = w/1920; a = glow(a, L['glow'], L.get('top', 60.), L.get('pale', .2)); y, u = np.mgrid[0:h, 0:w].astype(F32); r = np.hypot((u/w-.5)*2, (y/h-.5)*2*h/w)
    a = a*(1-.30*ss(.35, 1.25, r))[..., None]*white(L['wb'])*2**np.interp(x, *zip(*L['ev'])); a = np.stack([warp(a[..., i:i+1], (u-w/2)*q, (y-h/2)*q)[..., 0] if q else a[..., i] for i, q in enumerate((.0006, 0, -.0006))], -1)
    a = np.ascontiguousarray(a.astype(F32)); pr.applyRGB(a); a = np.clip(a, 0, 1); l = (a@np.array([.2126, .7152, .0722], F32))[..., None]
    a = l+(a-l)*L['sat']; a = a+(1-ss(0, .45, l))*np.array([-.012, .002, .014], F32)+ss(.5, 1, l)*np.array([.014, .003, -.016], F32); a = np.clip(a, 0, 1); a = a+.16*(a*a*(3-2*a)-a)
    if w != W: H = int(round(W*h/w/2))*2; b = oiio.ImageBuf(np.ascontiguousarray(a.astype(F32))); a = oiio.ImageBufAlgo.resize(b, filtername='lanczos3', roi=oiio.ROI(0, W, 0, H, 0, 1, 0, 3)).get_pixels(oiio.FLOAT)
    a = a+.34*(a-smooth(a)); r = np.random.default_rng(f+1000*k); g = smooth(r.normal(size=(*a.shape[:2], 1)).astype(F32))*.030+r.normal(size=a.shape).astype(F32)*.0035; l = a.mean(-1, keepdims=True); return np.clip(a+g*(.35+l*(1-l)*2.2), 0, 1)*sc

def one(out, k, f, W, J, pr, raw=False):
    p = '%s/s%d_%04d.exr' % (out, k, f); d = out+'/png'; q = J['frames'][f]; q = {i: np.array(v) if isinstance(v, list) else v for i, v in q.items()}; a, al, z = load(p); h, w = a.shape[:2]; x = f/J['fps']; L = LOOK[k]
    if 'haze' in L: a = haze(a, z, q, J['t0']+x, L['haze'], f)
    if 'drops' in L and x > L['drops']-.085: a = water(a, x, L['drops'], w/1920)
    if 'wisps' in L: a = wisps(a, z, q, x, L['wisps'])
    fade = 1. if k > 1 else float(ss(0, .5, x)); b = grade(a, k, x, f, W, pr, fade); o = oiio.ImageOutput.create('%s/s%d_%04d.png' % (d, k, f)); sp = oiio.ImageSpec(b.shape[1], b.shape[0], 3, 'uint8'); sp['png:compressionLevel'] = 3; o.open('%s/s%d_%04d.png' % (d, k, f), sp); o.write_image(np.ascontiguousarray(b.astype(F32))); o.close()

if __name__ == '__main__':
    opt = dict(q.split('=') for q in sys.argv[1:] if '=' in q); a = [q for q in sys.argv[1:] if '=' not in q]; out, k = a[0], int(a[1]); J = json.load(open('%s/shot_%d.json' % (out, k))); fr = range(*(int(q) for q in a[2:5])) if len(a) > 4 else range(J['n']); os.makedirs(out+'/png', exist_ok=True); fr = [f for f in fr if os.path.exists('%s/s%d_%04d.exr' % (out, k, f))]; jobs = int(opt.get('jobs', 1)); W = int(opt.get('w', 1920))
    if jobs > 1 and len(fr) > 1:
        ps = [subprocess.Popen([sys.executable, __file__, out, str(k), 'list='+','.join(map(str, fr[i::jobs])), 'w=%d' % W]) for i in range(min(jobs, len(fr)))]; sys.exit(max(p.wait() for p in ps))
    if 'list' in opt: fr = [int(q) for q in opt['list'].split(',')]
    pr = curve()
    for f in fr: one(out, k, f, W, J, pr)
