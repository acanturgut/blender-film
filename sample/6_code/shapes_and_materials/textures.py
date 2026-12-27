"""Texture painter: turns the photographic sources into tileable, layered PBR sets and paints the unique deck, hull and decal maps.
python 6_code/shapes_and_materials/textures.py tiles|deck|hull|decals|cockpit|half     (numpy + Pillow only)
Every set: _color, _normal (OpenGL), _orm (occlusion, roughness, metal), _layers (R scratches/chips, G rust, B grime, A fresh paint or water)."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import font          # HERE: the project folder
import sys, os, math, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter
import layout as L
Image.MAX_IMAGE_PIXELS = None
SRC, OUT = HERE+'/7_textures/src/', HERE+'/7_textures/'
F32 = np.float32
lin = lambda c: np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4).astype(F32)
srgb = lambda c: np.where(c <= .0031308, c*12.92, 1.055*np.clip(c, 0, 1)**(1/2.4)-.055).astype(F32)
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
lum = lambda c: c@np.array([.2126, .7152, .0722], F32)

def resize(a, w, h, how=Image.BICUBIC): return np.asarray(Image.fromarray(np.ascontiguousarray(a, F32)).resize((w, h), how))

def blur(a, r):
    """gaussian blur of a float array, wrapping at the borders; wide radii run on a reduced copy"""
    k = max(1, int(r/2.5)); H, W = a.shape; h, w = max(8, H//k), max(8, W//k); p = min(int(r/k*3)+1, h-1, w-1); q = r/k
    s = resize(a, w, h, Image.BOX) if k > 1 else a.astype(F32); g = np.exp(-.5*(np.arange(-p, p+1)/q)**2); g /= g.sum()
    for ax in (0, 1):
        b = np.pad(s, [(p, p) if i == ax else (0, 0) for i in (0, 1)], mode='wrap'); o = 0
        for i, c in enumerate(g): o = o+F32(c)*(b[i:i+s.shape[0]] if ax == 0 else b[:, i:i+s.shape[1]])
        s = o
    if k == 1: return s
    m = 4; big = resize(np.pad(s, m, mode='wrap'), int(round((w+2*m)*W/w)), int(round((h+2*m)*H/h))); ox, oy = (big.shape[1]-W)//2, (big.shape[0]-H)//2; return big[oy:oy+H, ox:ox+W]
blur_big = blur

def fbm(w, h, cx, cy=None, octs=4, seed=0, gain=.5):
    """fractal noise in 0..1; cx, cy = size of the largest blobs in pixels"""
    r = np.random.default_rng(seed); cy = cy or cx; out = np.zeros((h, w), F32); a, tot = 1., 0.
    for o in range(octs):
        gw, gh = max(2, int(w/cx*2**o)+2), max(2, int(h/cy*2**o)+2)
        if gw > w*1.5 or gh > h*1.5: break
        out += a*resize(r.random((gh, gw), F32), w, h); tot += a; a *= gain
    out /= tot; return np.clip((out-.5)*1.9+.5, 0, 1)

def normal(h, k):
    """height (metres) -> tangent normal; k = pixels per metre (x, y)"""
    kx, ky = k if isinstance(k, tuple) else (k, k)
    gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*.5*kx; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*.5*ky
    n = np.stack([-gx, gy, np.ones_like(h)], -1); return n/np.linalg.norm(n, axis=-1, keepdims=True)

def save(name, a, q=95):
    a = np.clip(a*255+.5, 0, 255).astype(np.uint8); im = Image.fromarray(a)
    im.save(OUT+name+'.png', compress_level=3); print(name, im.size)

# ------------------------------------------------------------------ seamless tiles from photographs
def seam(im, b):
    """make an image wrap horizontally: overlap its ends and cut along the path of least difference"""
    h, w = im.shape[:2]; a, z = im[:, :b], im[:, w-b:]; e = ((a-z)**2).sum(-1)
    c = e.copy()
    for i in range(1, h):
        p = c[i-1]; c[i] += np.minimum(np.minimum(np.r_[1e9, p[:-1]], p), np.r_[p[1:], 1e9])
    j = np.empty(h, int); j[-1] = c[-1].argmin()
    for i in range(h-2, -1, -1): lo = max(0, j[i+1]-1); j[i] = lo+c[i, lo:j[i+1]+2].argmin()
    m = sm(-5, 5, np.arange(b)[None, :]-j[:, None])[..., None]              # soft cut, 10 px wide
    out = im[:, :w-b].copy(); out[:, :b] = z*(1-m)+a*m; return out

def tile(name, size=2048, b=150, flat=.85):
    im = np.asarray(Image.open(SRC+name+'.png').convert('RGB'), F32)/255
    im = im[6:-6, 6:-6]; l = lum(im); g = l.mean()/np.maximum(blur_big(l, 150), .02); im = np.clip(im*(1+(g-1)*flat)[..., None], 0, 1)      # even out the lighting
    im = seam(im, b); im = np.moveaxis(seam(np.moveaxis(im, 0, 1), b), 0, 1)
    p = 24; im = np.pad(im, ((p, p), (p, p), (0, 0)), mode='wrap'); s = size/(im.shape[0]-2*p); q = int(round(im.shape[0]*s))
    im = np.asarray(Image.fromarray((im*255+.5).astype(np.uint8)).resize((q, q), Image.LANCZOS), F32)/255; o = (q-size)//2; return im[o:o+size, o:o+size]

def split(im, rust=(.05, .20), chip=(.07, .20), grime=(.03, .16)):
    """separate a weathered-paint photograph into its layers"""
    l = lum(im); c = im[..., 0]-im[..., 2]; c = c-np.median(c); R = sm(*rust, c+.35*np.maximum(0, blur(c, 3)))
    f = l-blur(l, 5); S = sm(*chip, f*1.6)*(1-R); D = sm(*grime, blur_big(l, 60)-blur(l, 2))*(1-R); return S, R, D

def recolor(im, target, keep=.35):
    """shift the mean colour to a target (sRGB), keeping the photographic variation"""
    x = lin(im); l = lum(x); m = np.median(x.reshape(-1, 3), 0); t = lin(np.array(target, F32)/255); d = x/np.maximum(m, 1e-3); g = (l/np.median(l))[..., None]; return np.clip((g+(d-g)*keep)*t, 0, 1)

def pbr(name, col, h, rough, metal, layers, k, ao=1.0):
    save(name+'_color', srgb(col)); n = normal(h, k); save(name+'_normal', n*.5+.5); occ = np.clip(1-ao*np.maximum(0, blur(h, 6)-h)*k*.12, .35, 1); save(name+'_orm', np.stack([occ, np.clip(rough, .04, 1), np.clip(metal, 0, 1)], -1)); save(name+'_layers', np.stack(layers, -1))

def tiles():
    N = 2048; j = lambda s, x=1.: (np.random.default_rng(s).random((N, N), F32)-.5)*x
    # painted steel, 4 m
    im = tile('hull_paint'); S, R, D = split(im); l = lum(im); k = N/4.
    c = recolor(im, (134, 141, 145), .30); rust = lin(im)*np.array([1.15, .95, .8], F32); c = c*(1-R[..., None])+rust*R[..., None]*.85
    h = (l-blur(l, 14))*.022+(blur(l, 14)-blur_big(l, 60))*.030-S*.0008+R*.0012+j(1, .0002); pbr('haze', c, h, .50+.32*R-.16*S+.14*D+j(2, .05)+(.5-l)*.25, sm(.55, .95, S)*.8, (S, R, D), k)
    # bolted equipment panels, 1.2 m
    im = tile('metal_screws', b=70); S, R, D = split(im); l = lum(im); k = N/1.2
    c = recolor(im, (136, 142, 146), .2); c = c*(1-R[..., None])+lin(im)*R[..., None]; h = (l-blur(l, 10))*.0105-R*.0004+j(3, .00006); pbr('panel', c, h, .46+.35*R-.15*S+.12*D+j(4, .05), sm(.5, .95, S)*.9, (S, R, D), k)
    # bare scratched steel, 1 m
    im = tile('metal_scratched'); S, R, D = split(im, (.03, .16), (.04, .14)); l = lum(im); k = N/1.
    c = np.clip(lin(im)*1.75, 0, .8); h = (l-blur(l, 8))*.0024+j(5, .00003); pbr('steel', c, h, .36+.40*D+.35*R-.14*S+j(6, .08), 1-.75*sm(.3, .9, R)-.35*D, (S, R, D), k)
    # non-skid, 2 m
    im = tile('deck_nonskid'); S, R, D = split(im, (.035, .13), (.10, .26)); l = lum(im); k = N/2.; w = sm(.10, .30, blur(l, 6)-blur_big(l, 80))
    c = recolor(im, (70, 69, 68), .4); h = (l-blur(l, 16))*.0125*(1-.7*w)+j(7, .0006); pbr('nonskid', c, h, .86-.32*w+.05*R+j(8, .10), w*.35, (w, R, D), k, .8)
    # tyre rubber, 6 m (streaks along v)
    im = tile('deck_rubber'); l = lum(im); m = np.median(l); save('rubber_layers', np.stack([sm(.02, .22, m-l+.04), sm(.10, .32, l-blur(l, 9)), sm(.0, .25, l-m)], -1))
    # aircraft skin, 3 m
    im = tile('aircraft_skin', b=90, flat=.6); S, R, D = split(im, (.03, .12), (.05, .15), (.02, .12)); l = lum(im); k = N/3.; line = sm(.035, .13, blur(l, 5)-l)
    c = recolor(im, (142, 149, 156), .45); h = (l-blur(l, 9))*.0085+j(9, .00004); pbr('skin', c, h, .43+.25*line+.22*D-.08*S+j(10, .06), 0*l, (S, line, D), k)
    # scorched deflector, 3 m
    im = tile('jbd_panel'); S, R, D = split(im); l = lum(im); k = N/3.; h = (l-blur(l, 10))*.012+j(11, .0006); pbr('jbd', lin(im)*.9, h, .74-.25*S+j(12, .1), .35*sm(.25, .6, l), (S, R, D), k)
    # overlays: rust runs (mask + colour), foam and wake
    im = tile('rust_runs', flat=.5); S, R, D = split(im, (.10, .34)); save('rust_color', im); save('rust_layers', np.stack([R, blur(R, 14), S], -1))
    for n in ('sea_foam', 'wake_foam'): im = tile(n, flat=.7); l = lum(im); lo, hi = np.percentile(l, (3, 99)); save(n.split('_')[0]+'_foam', np.clip((l-lo)/(hi-lo), 0, 1))
    # woven cloth, 6 cm, and leather-grain rubber: procedural
    y, x = np.mgrid[0:512, 0:512].astype(F32)/512*TAU; w1, w2 = np.sin(x*24), np.sin(y*24); over = np.sin(x*12)*np.sin(y*12) > 0
    h = np.where(over, np.abs(np.sin(x*12)), np.abs(np.sin(y*12)))*.00022; h = h+(np.random.default_rng(13).random((512, 512), F32)-.5)*.00005; save('cloth_normal', normal(h, 512/.06)*.5+.5)
    # one tileable grunge set for breaking up everything else: R smudges, G fine scratches, B speckle
    r = np.random.default_rng(14); g = np.zeros((N, N), F32)
    im = Image.new('L', (N*3, N*3)); d = ImageDraw.Draw(im); rr = random.Random(5)
    for i in range(2600):
        x, y, a = rr.uniform(0, N), rr.uniform(0, N), rr.gauss(0, .5) if rr.random() < .6 else rr.uniform(0, math.pi); q = rr.expovariate(1/170)+20; b = rr.uniform(-.0012, .0012); P = [(x+q*t*math.cos(a+b*q*t), y+q*t*math.sin(a+b*q*t)) for t in np.linspace(0, 1, 9)]
        for ox in (0, N, 2*N):
            for oy in (0, N, 2*N): d.line([(px+ox, py+oy) for px, py in P], fill=rr.randint(50, 255), width=1 if rr.random() < .85 else 2)
    sc = np.asarray(im, F32)[N:2*N, N:2*N]/255
    def wrapnoise(c, s, o=5):
        q = np.random.default_rng(s); out = 0; a = 1; t = 0
        for i in range(o):
            m = c*2**i; z = q.random((m, m), F32); z = np.pad(z, 3, mode='wrap'); p = int(round(3*N/m)); out = out+a*resize(z, N+2*p, N+2*p)[p:p+N, p:p+N]; t += a; a *= .55
        return np.clip((out/t-.5)*2+.5, 0, 1)
    save('grunge', np.stack([wrapnoise(4, 1), blur(sc, .6), sm(.62, .85, wrapnoise(64, 3, 4))], -1))
TAU = math.tau

# ------------------------------------------------------------------ painter working in ship metres
class Paint:
    def __init__(s, win, w, h, ss=2): s.win, s.w, s.h, s.ss, s.m = win, w, h, ss, {}
    def px(s, p): u0, u1, v0, v1 = s.win; return ((p[0]-u0)/(u1-u0)*s.w*s.ss, (v1-p[1])/(v1-v0)*s.h*s.ss)
    def d(s, c):
        if c not in s.m: s.m[c] = Image.new('L', (s.w*s.ss, s.h*s.ss)); 
        return ImageDraw.Draw(s.m[c])
    def poly(s, P, c, v=255): s.d(c).polygon([s.px(p) for p in P], fill=v)
    def line(s, a, b, w, c, v=255):
        l = math.dist(a, b); nx, ny = -(b[1]-a[1])/l*w/2, (b[0]-a[0])/l*w/2; s.poly([(a[0]+nx, a[1]+ny), (b[0]+nx, b[1]+ny), (b[0]-nx, b[1]-ny), (a[0]-nx, a[1]-ny)], c, v)
    def path(s, P, w, c, v=255):
        for a, b in zip(P, P[1:]): s.line(a, b, w, c, v)
        for p in P[1:-1]: s.disc(p, w/2, c, v)
    def dash(s, a, b, w, cols, on, off=0):
        l = math.dist(a, b); u = ((b[0]-a[0])/l, (b[1]-a[1])/l); t = 0; i = 0
        while t < l-1e-6: e = min(l, t+on); cols[i % len(cols)] and s.line((a[0]+u[0]*t, a[1]+u[1]*t), (a[0]+u[0]*e, a[1]+u[1]*e), w, cols[i % len(cols)]); t = e+off; i += 1
    def disc(s, p, r, c, v=255): x, y = s.px(p); q = r/(s.win[1]-s.win[0])*s.w*s.ss; s.d(c).ellipse([x-q, y-q, x+q, y+q], fill=v)
    def text(s, t, p, height, ang, c, stretch=1.0, outline=0):
        """capital height in metres, ang = direction of reading; outline: width of the line if only the contour is painted"""
        k = s.w*s.ss/(s.win[1]-s.win[0]); f = ImageFont.truetype(*font('numbers', int(height*k/.72))); x0, y0, x1, y1 = f.getbbox(t); im = Image.new('L', (x1-x0+8, y1-y0+8)); ImageDraw.Draw(im).text((4-x0, 4-y0), t, fill=255, font=f)
        if stretch != 1: im = im.resize((int(im.width*stretch), im.height))
        if outline:
            q = im
            for _ in range(max(1, round(outline*k/4))): q = q.filter(ImageFilter.MinFilter(9))
            im = ImageChops.subtract(im, q)
        im = im.rotate(math.degrees(ang), expand=True, resample=Image.BICUBIC); x, y = s.px(p); s.d(c); m = s.m[c]; o = (int(x-im.width/2), int(y-im.height/2)); m.paste(255, o, im)
    def out(s, c): return np.asarray(s.m[c].reduce(s.ss), F32)/255 if c in s.m else np.zeros((s.h, s.w), F32)

def deck(W=16384, H=4096):
    P = Paint(L.DECK_UV, W, H); land, LW, wh, ye, rd = L.land, L.LAND_W, 'white', 'yellow', 'red'
    # --- landing area: ladder edge lines, alternating centreline, foul line, ramp stripe
    for s in (1, -1):
        for o in (0, .95): P.line(land(1.2, s*(LW+o)), land(246, s*(LW+o)), .28, wh)
        for k in range(10): P.line(land(4+k*24.4, s*(LW+.475)), land(7.4+k*24.4, s*(LW+.475)), 1.2, wh)
    P.dash(land(4, 0), land(243, 0), .92, [wh, ye], 3.66)
    P.line(land(1.0, -LW), land(1.0, LW), .6, wh); P.line(land(244.8, -LW), land(244.8, LW), .3, wh)
    P.dash(land(6, -LW-4.2), land(176, -LW-4.2), .34, [rd, wh], 1.22); P.dash(land(6, LW+3.4), land(40, LW+3.4), .34, [rd, wh], 1.22)
    # --- catapults: track borders, safe-shot lines, aim lines, numbers, deflector frames
    J = L.jbd_frames()
    for i, (a, b) in enumerate(L.CATS):
        d = math.dist(a, b); u = ((a[0]-b[0])/d, (a[1]-b[1])/d); n = (-u[1], u[0]); q = lambda s, t: (b[0]+u[0]*s+n[0]*t, b[1]+u[1]*s+n[1]*t); ang = math.atan2(u[1], u[0])
        for t in (-1.45, 1.45): P.line(q(-4, t), q(d+.5, t), .14, wh)
        for t in ((-4.4, 4.4) if i < 3 else (-4.4, 3.2)): P.dash(q(-2, t), q(d-1, t), .20, [wh, None], 1.8)
        P.dash(q(-16.5, 0), q(-3, 0), .24, [ye], 1.0, .6)
        for k in range(10): P.line(q(d*k/10+4, -2.1), q(d*k/10+4, -1.45), .14, wh); P.line(q(d*k/10+4, 1.45), q(d*k/10+4, 2.1), .14, wh)
        p = q(-7.5, -4.3 if i != 3 else 3.0); P.disc(p, 1.25, wh); P.disc(p, 1.05, wh, 0); P.text(str(i+1), p, 1.35, ang+math.pi/2*0, wh)
        (hx, hy), h = J[i]; w = L.JBDW[i]/2+.45; hh = L.JBD[1]; c, sn = math.cos(h), math.sin(h); f = lambda s, t: (hx+c*s-sn*t, hy+sn*s+c*t)
        for A, B in ((f(.55, -w), f(.55, w)), (f(.55, w), f(-hh-.55, w)), (f(-hh-.55, w), f(-hh-.55, -w)), (f(-hh-.55, -w), f(.55, -w))): P.line(A, B, .34, ye)
        P.poly([f(.35, -w+.2), f(.35, w-.2), f(-hh-.35, w-.2), f(-hh-.35, -w+.2)], 'pit')
        P.text('JET BLAST', f(1.6, 0), .62, h+math.pi/2, rd); P.text('KEEP CLEAR', f(-hh-1.5, 0), .62, h-math.pi/2, rd)
        for t in (-1.05, 1.05): P.line(q(-4.5, t), q(d+2, t), .75, 'plate')
    P.line((156.1, -8.5), (156.1, 7.6), .30, wh)                                                             # stop line at the bow
    # --- elevators: red/yellow frame, number, corner marks
    for i, (x0, x1, y0, y1) in enumerate(L.ELEV):
        o = .42; C = [(x0-o, y0-o), (x1+o, y0-o), (x1+o, y1+o), (x0-o, y1+o)]
        for a, b in zip(C, C[1:]+C[:1]):
            if abs((a[1]+b[1])/2) < abs((y0+y1)/2)+7: P.dash(a, b, .46, [rd, ye], .9)
        C = [(x0+.7, y0+.7), (x1-.7, y0+.7), (x1-.7, y1-.7), (x0+.7, y1-.7)]
        for a, b in zip(C, C[1:]+C[:1]): P.line(a, b, .16, wh)
        c = ((x0+x1)/2, (y0+y1)/2); P.disc(c, 2.3, wh); P.disc(c, 2.05, wh, 0); P.text(str(i+1), c, 2.4, 0 if c[1] > 0 else 0, wh)
    # --- weapons elevators, hatches, service stations
    hat = []
    for x, y, w, h in ((-8, -13.2, 6, 3.4), (50.5, -21.5, 5.2, 3.2), (-92, -12.5, 5.2, 3.2), (104, .3, 5.4, 3.2)):
        C = [(x-w/2, y-h/2), (x+w/2, y-h/2), (x+w/2, y+h/2), (x-w/2, y+h/2)]; P.poly(C, 'plate'); hat.append(C)
        for a, b in zip(C, C[1:]+C[:1]): P.dash(a, b, .30, [rd, ye], .6)
    rr = random.Random(9)
    for x in range(-150, 158, 11):
        for s in (1, -1):
            y = L.edge(s, x)-s*rr.uniform(2.2, 3.4)
            if any(e[0]-2 < x < e[1]+2 and (e[2] > 0) == (s > 0) for e in L.ELEV) or (s < 0 and abs(x-L.ISLAND[0]) < 32) or (s > 0 and 20 < x < 76): continue
            w = rr.choice((.5, .65, .9)); C = [(x-w, y-w*.7), (x+w, y-w*.7), (x+w, y+w*.7), (x-w, y+w*.7)]; P.poly(C, 'plate'); hat.append(C); col = rr.choice((ye, ye, rd, wh))
            for a, b in zip(C, C[1:]+C[:1]): P.line(a, b, .13, col)
            if rr.random() < .5: P.text(rr.choice(('JP-5', 'AFFF', 'ELEC', 'AIR', 'H2O')), (x, y+(w*.7+.45)*(-s)), .38, 0 if s < 0 else math.pi, col)
    # --- director lines, spots, parking marks, edge line
    def curve(pts, w, c): Q = [tuple((1-t)**3*pts[0][k]+3*t*(1-t)**2*pts[1][k]+3*t*t*(1-t)*pts[2][k]+t**3*pts[3][k] for k in (0, 1)) for t in np.linspace(0, 1, 60)]; P.path(Q, w, c)
    for i, st in ((0, (-6, -19)), (1, (-14, -8)), (2, (-96, 6)), (3, (-104, 17))):
        a, b = L.CATS[i]; d = math.dist(a, b); u = ((a[0]-b[0])/d, (a[1]-b[1])/d); e = (b[0]-u[0]*17, b[1]-u[1]*17); curve([st, (st[0]+26, st[1]), (e[0]-24*u[0], e[1]-24*u[1]), e], .16, ye)
    for s in (72, 112, 152, 192): p = land(s, 7.6); P.disc(p, 1.7, wh); P.disc(p, 1.48, wh, 0); P.text(str(3+int((s-72)/40)), p, 1.7, math.atan2(L.LDIR[1], L.LDIR[0]), wh)
    for x in range(-2, 150, 13): y = L.edge(-1, x)+15.5; x > 90 and P.line((x-.8, y-1.2), (x+.8, y-1.2), .14, wh); P.line((x, y-1.2), (x, y+1), .14, wh)
    for s in (1, -1): Q = [(x, L.edge(s, x)-s*.75) for x in range(-160, 163, 2)]; [P.line(a, b, .11, wh, 210) for a, b in zip(Q, Q[1:]) if not any(e[0]-2 < a[0] < e[1]+1 and (e[2] > 0) == (s > 0) for e in L.ELEV)]
    P.dash((-52, -20.6), (86, -13.0), .18, [wh, None], 2.4)
    for x, y in L.padeyes(): P.disc((x, y), .15, 'pad'); P.disc((x, y), .105, 'cup'); 
    # --- bow number, read from ahead: solid digits between the two tracks, painted last, with every other line kept clear of them
    x, y, h = 147.3, -.32, 11.8; P.poly([(x-h/2-1.4, y-5.2), (x+h/2+1., y-4.7), (x+h/2+1., y+4.7), (x-h/2-1.4, y+4.7)], wh, 0); P.text(L.HULL_NO, (x, y), h, math.pi/2, wh, stretch=.62)
    # --- resurfaced rectangles: tone index in 'patch'
    rr = random.Random(77); im = Image.new('L', (W//2, H//2), 128); d = ImageDraw.Draw(im); im2 = Image.new('L', (W//2, H//2), 0); d2 = ImageDraw.Draw(im2); k = W/2/336
    for i in range(150):
        w, h = (rr.uniform(3, 12), rr.uniform(2, 7)) if i > 40 else (rr.uniform(14, 44), rr.uniform(6, 18)); x, y = rr.uniform(-166, 160), rr.uniform(-40, 40); on = rr.random() < .4 and i < 60
        C = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)] if not on else [land((x+166)*.72, y*.5), land((x+166)*.72+w, y*.5), land((x+166)*.72+w, y*.5+h), land((x+166)*.72, y*.5+h)]
        Q = [((a+168)*k, (42-b)*k) for a, b in C]; t = int(np.clip(rr.gauss(128, 34), 40, 215)); d.polygon(Q, fill=t); d2.line(Q+Q[:1], fill=rr.randint(60, 200), width=1)
    up = lambda q: np.asarray(q.resize((W, H), Image.BICUBIC), F32)/255
    patch, pedge = up(im), up(im2); xx = np.linspace(-168, 168, W, dtype=F32)[None, :]; yy = np.linspace(42, -42, H, dtype=F32)[:, None]
    n1, n2, n3 = fbm(W, H, 900, octs=7, seed=1, gain=.55), fbm(W, H, 170, octs=6, seed=2, gain=.62), fbm(W, H, 30, 22, 4, seed=3, gain=.6)
    gr = np.asarray(Image.open(OUT+'grunge.png').convert('RGB'), F32)/255; gx = lambda c, m, q=0.: gr[(np.mod(-(yy+q)/m, 1)*2047).astype(np.int32), (np.mod((xx+q)/m, 1)*2047).astype(np.int32), c]; scr, spk = np.maximum(gx(1, 9.), gx(1, 14.3, 5.)), gx(2, 7., 2.)
    # --- tyre rubber along the landing area and the tracks
    s = (xx-L.LAND0[0])*L.LDIR[0]+(yy-L.LAND0[1])*L.LDIR[1]; t = -(xx-L.LAND0[0])*L.LDIR[1]+(yy-L.LAND0[1])*L.LDIR[0]
    tl = np.asarray(Image.open(OUT+'rubber_layers.png').convert('RGB'), F32)/255; g = lambda c, m: tl[(np.mod(-s/m, 1)*2047).astype(np.int32), (np.mod(t/m+.13, 1)*2047).astype(np.int32), c]
    env = 1.15*sm(26, 58, s)*(1-sm(112, 200, s))*np.exp(-(np.abs(t)/7.4)**3.0)+.35*sm(60, 100, s)*(1-sm(215, 246, s))*np.exp(-(t/4.2)**4); tracks = .66+.44*(np.exp(-((np.abs(t)-1.6)/.8)**2)+np.exp(-(t/.5)**2))
    rub = np.clip(env*(g(0, 6.)*.85+g(0, 11.3)*.55)*tracks*(.55+.8*n2), 0, 1); hook = env*np.maximum(g(1, 6.), g(1, 9.7))*(np.abs(t) < 5)
    for a, b in L.CATS:
        d0 = math.dist(a, b); ux, uy = (a[0]-b[0])/d0, (a[1]-b[1])/d0; sc = (xx-b[0])*ux+(yy-b[1])*uy; tc = -(xx-b[0])*uy+(yy-b[1])*ux; e = sm(-34, -12, sc)*(1-sm(d0-20, d0+4, sc)); rub = np.maximum(rub, .55*e*(np.exp(-((np.abs(tc)-1.62)/.32)**2)+.7*np.exp(-(tc/.45)**2))*(.35+.9*n3)*(.5+.8*n2))
        soot = np.exp(-((sc+27)/9)**2-(tc/5.5)**2)*(sc < -21.5); n1 = n1-.35*soot*(.6+.8*n2); steam = e*np.exp(-(tc/1.1)**2); patch = patch+.10*steam*n2
    del s, t
    # --- stains: fluid spots, long drips along x from the ship's motion, rust near edges and hatches
    rr = random.Random(31); im = Image.new('L', (W//2, H//2)); d = ImageDraw.Draw(im)
    for i in range(3200):
        x, y = rr.uniform(-160, 160), rr.uniform(-38, 39); r = min(.75, rr.expovariate(1/.13)+.04); X, Y = (x+168)*k, (42-y)*k; q = r*k; v = rr.randint(60, 230); d.ellipse([X-q*rr.uniform(1, 2.6), Y-q, X+q, Y+q], fill=v)
        if rr.random() < .2: d.line([(X, Y), (X-rr.uniform(1, 7)*k, Y+rr.uniform(-.3, .3)*k)], fill=v//2, width=max(1, int(q*.6)))
    oil = blur(up(im), 7.); oil = sm(.10, .62, oil*(.35+1.5*n3)*(.55+.9*n2))*.85
    m = {c: P.out(c) for c in ('white', 'yellow', 'red', 'plate', 'pad', 'cup', 'shade', 'pit')}; P.m.clear()
    wear = np.clip(sm(.52, .80, .50*n2+.42*n3+.16*n1+.20*rub)*.75+.55*scr+.45*spk*n2, 0, 1); keep = np.clip(1-.82*wear-.55*rub, .05, 1)
    # --- colour, linear
    base = np.array([.066, .0605, .0545], F32); C = base*(np.exp((patch-.5)*1.25+(n1-.5)*.62+(n2-.5)*.34+(n3-.5)*.22))[..., None]*(1+.55*scr[..., None])
    C *= 1+(n1[..., None]-.5)*np.array([.16, .02, -.14], F32)                                              # warm / cool drift
    dust = sm(.45, .9, n1)*(.35+.65*n3); C += dust[..., None]*np.array([.017, .015, .0125], F32); C *= (1-.35*pedge*n2)[..., None]
    pl = m['plate']; C = C*(1-pl[..., None])+pl[..., None]*np.array([.16, .145, .13], F32)*(.45+.9*n2[..., None])
    pit = m['pit'][..., None]; C = C*(1-pit)+pit*np.array([.40, .37, .30], F32)*(.25+1.15*n2[..., None])*(.5+.8*n3[..., None])
    rust = np.clip((pl*sm(.50, .80, .55*n2+.45*n3)*.75+sm(.62, .85, .5*n2+.5*n3)*sm(.55, .85, n1)*.32)*(.45+.9*spk), 0, 1); C = C*(1-rust[..., None])+rust[..., None]*np.array([.115, .052, .026], F32)*(.5+n3[..., None])
    C *= (1-.82*rub-.55*oil*(1-rub))[..., None]; C += (hook*.11)[..., None]
    sh = m['shade']*(1-m['white'])*keep; C = C*(1-.8*sh[..., None])
    for c, v in (('white', (.60, .59, .55)), ('yellow', (.58, .29, .022)), ('red', (.33, .028, .018))): a = (m[c]*keep)[..., None]; C = C*(1-a)+a*np.array(v, F32)*(.72+.42*n2[..., None])*(1-.45*oil[..., None])
    C = C*(1-m['pad'][..., None]*.45); C = C*(1-m['cup'][..., None]*.8)
    save('deck_color', srgb(C)); paint = np.clip(m['white']+m['yellow']+m['red'], 0, 1)*keep
    rough = np.clip(.80-.20*paint-.30*rub-.38*oil-.30*pl+.10*rust+(n3-.5)*.12, .18, .98)
    save('deck_layers', np.stack([np.clip(pl*.8+wear*.25*paint+hook, 0, 1), np.maximum(rub, oil*.8), rough, paint], -1))      # R bare metal, G rubber/oil, B roughness, A paint
    h = paint*.0006+(patch-.5)*.004+pedge*.002-m['cup']*.016-m['pad']*.002-pl*.004+rub*.0004+n3*.0006; save('deck_normal', normal(h, W/336.)*.5+.5)
    save('deck_orm', np.stack([1-.6*m['cup'], rough, np.clip(pl*.55*(1-rust), 0, 1)], -1))

def hull(W=16384, H=4096):
    """port half on top (bow to the left), starboard below (bow to the right)"""
    h2 = H//2; kx, ky = W/336., h2/32.; out = []
    for side in (1, -1):
        P = Paint((-168, 168, -12, 20), W, h2, 1); xx = np.linspace(-168, 168, W, dtype=F32)[None, :]; zz = np.linspace(20, -12, h2, dtype=F32)[:, None]; sd = 10+side
        n1, n2, n3, drip, fine = fbm(W, h2, 1500, 420, 7, sd, .58), fbm(W, h2, 130, 100, 6, sd+20, .6), fbm(W, h2, 26, 20, 4, sd+40, .6), fbm(W, h2, 9, 700, 4, sd+60), fbm(W, h2, 4, 260, 4, sd+80, .7)
        # plating: strakes 2.6 m, butts staggered, frames every 1.22 m with the skin dished between them
        rr = random.Random(sd); im = Image.new('L', (W, h2), 128); d = ImageDraw.Draw(im); weld = Image.new('L', (W, h2)); dw = ImageDraw.Draw(weld); z = -12.
        while z < 20:
            z1 = z+2.6; x = -168-rr.uniform(0, 9); Y0, Y1 = (20-z1)*ky, (20-z)*ky; dw.line([(0, Y0), (W, Y0)], fill=255, width=2)
            while x < 168: x1 = x+rr.uniform(8.5, 12.2); d.rectangle([(x+168)*kx, Y0, (x1+168)*kx, Y1], fill=int(np.clip(rr.gauss(128, 11), 90, 170))); dw.line([((x1+168)*kx, Y0), ((x1+168)*kx, Y1)], fill=255, width=2); x = x1
            z = z1
        for i in range(260):                                                                    # touch-up rectangles rolled on in fresher paint
            x, z, w, h = rr.uniform(-160, 160), rr.uniform(1, 19), rr.expovariate(1/2.)+.5, rr.uniform(.5, 2.4); d.rectangle([(x+168)*kx, (20-z)*ky, (x+w+168)*kx, (20-z+h)*ky], fill=int(np.clip(rr.gauss(128, 20), 70, 190)))
        plate = blur(np.asarray(im, F32)/255, .8); weld = blur(np.asarray(weld, F32)/255, 1.0)
        dish = (np.abs(np.sin(xx*math.pi/1.22))**.7)*(np.abs(np.sin((zz+12)*math.pi/2.6*2))**.6)
        # rust and salt runs: seeds pulled straight down
        seeds = Image.new('L', (W, h2)); ds = ImageDraw.Draw(seeds)
        for s, X, z, t in L.scuppers():
            if s != side: continue
            x = X+(L.stem(z)-156)*L.smooth(96, 156, X); n = rr.uniform(1.2, min(6, z+1)); w = rr.uniform(.10, .34)
            for j in range(16): zz0 = z-.1-n*j/16; ds.rectangle([(x-w*(1-.6*j/16)+168)*kx, (20-zz0)*ky, (x+w*(1-.6*j/16)+168)*kx, (20-zz0+n/16)*ky+1], fill=int(235*(1-j/16)**1.1))
        for i in range(900):
            x, z = rr.uniform(-162, 164), rr.choice((19, 18.6, 17.8, 16.6, 14.4, 11.4, 9, 6.4, 3.8, rr.uniform(1, 18))); n = rr.expovariate(1/1.4)+.2; w = rr.uniform(.02, .07); v = rr.randint(70, 220)
            for j in range(8): ds.rectangle([(x-w+168)*kx, (20-z+n*j/8)*ky, (x+w+168)*kx, (20-z+n*(j+1)/8)*ky], fill=int(v*(1-j/8)*.75))
        ax = 145.5+(L.stem(9)-156)*L.smooth(96, 156, 145.5)
        for j in range(40): z = 9.6-j*.22; ds.rectangle([(ax-1.1+j*.018+168)*kx, (20-z)*ky, (ax+1.1-j*.018+168)*kx, (20-z+.22)*ky+1], fill=int(150*min(1, j/5)*(1-j/42)))
        run = blur(np.asarray(seeds, F32)/255, 1.3)*(.25+1.15*drip)*(.45+.9*n3); edge = weld*sm(.55, .85, n2)*.8
        ph = np.asarray(Image.open(OUT+'rust_layers.png').convert('RGB'), F32)/255; phc = lin(np.asarray(Image.open(OUT+'rust_color.png').convert('RGB'), F32)/255)
        iy, ix = (np.mod(-zz/3.2, 1)*2047).astype(np.int32), (np.mod(xx/3.2, 1)*2047).astype(np.int32); prs = ph[iy, ix, 0]; prc = phc[iy, ix]
        wl = zz-1.55-.10*(n1-.5); band = np.exp(-((zz-1.25)/.8)**2)*sm(.35, .75, n2)
        rust = np.clip(run*(.55+.9*prs)*.9+edge*.22*sm(.6, .85, n3)+band*.45*prs+sm(.80, .97, n1)*prs*.16*sm(2, 15, zz), 0, 1)
        salt = np.clip(sm(.55, .9, drip)*sm(.35, .7, n1)*.42*sm(13, 2, zz)*sm(1.2, 3.2, zz)+np.exp(-((zz-2.4)/1.0)**2)*sm(.42, .85, .5*n3+.5*n2)*.30, 0, 1)*(1-rust)
        grime = np.clip(sm(.50, .95, .6*(1-n1)+.4*drip)*.34*(.35+.9*drip)+sm(.56, .80, fine)*sm(.42, .70, n1*.4+drip*.6)*.55*sm(1.5, 6, zz)+np.exp(-((zz-18.7)/.5)**2)*.4, 0, 1)
        # draft marks at stem and stern, waterline boot top, red antifouling
        for ft in range(42, 72, 2):
            z = ft/3.281-11.6
            for x in (L.stem(z)-3.2, -150.5): P.text(str(ft), (x, z), .40, 0, 'white', stretch=kx/ky)
        if side < 0 or True: P.m.setdefault('white', Image.new('L', (W, h2)))
        wtxt = P.out('white')
        if side > 0:                                                                            # lettering must survive the mirrored map
            a = Image.fromarray((wtxt*255).astype(np.uint8)); wtxt = wtxt*0
            for ft in range(42, 72, 2):
                z = ft/3.281-11.6
                for x in (L.stem(z)-3.2, -150.5): X, Y = (x+168)*kx, (20-z)*ky; bx = (int(X-30), int(Y-18), int(X+30), int(Y+18)); c = a.crop(bx).transpose(Image.FLIP_LEFT_RIGHT); wtxt[bx[1]:bx[3], bx[0]:bx[2]] = np.asarray(c, F32)/255
        C = np.array([.246, .272, .286], F32)*np.exp((plate-.5)*.62+(n1-.5)*.20+(n2-.5)*.06+(fine-.5)*.10)[..., None]*(1-.16*weld[..., None])
        boot = 1-sm(-.03, .03, wl); red = 1-sm(-.05, .05, zz+2.3+.15*(n1-.5)); C = C*(1-boot[..., None])+boot[..., None]*np.array([.018, .019, .020], F32)*(1+n2[..., None]); C = C*(1-red[..., None])+red[..., None]*np.array([.15, .022, .016], F32)*(.6+.8*n2[..., None])
        slime = np.exp(-((zz-.35)/.55)**2)*sm(.3, .7, n3); C = C*(1-.6*slime[..., None])+.6*slime[..., None]*np.array([.035, .045, .018], F32)
        C = C*(1-.45*grime[..., None]); C = C*(1-(salt*.6)[..., None])+(salt*.6)[..., None]*np.array([.50, .52, .52], F32); a = (rust*.92)[..., None]; C = C*(1-a)+a*(prc*.5+np.array([.20, .072, .024], F32)*.6)*(.55+.9*n3[..., None])
        a = (wtxt*.85*(1-.5*rust))[..., None]; C = C*(1-a)+a*.62
        wet = np.clip(sm(3.4, .8, zz+1.6*(n1-.5)+.5*(n3-.5)), 0, 1); C = C*(1-.10*wet[..., None])
        rough = np.clip(.50+.34*rust+.18*salt+.12*grime-.14*(plate-.5)-.05*wet*(1-rust*.6)+(n3-.5)*.05, .10, .95)
        ht = -dish*.0125*(.45+1.1*n1)+weld*.0045+rust*.0016*n3+(plate-.5)*.0012; nrm = normal(ht, (kx, ky))
        chip = np.clip(sm(.80, .95, n3)*sm(.5, .8, n2)+edge*.4, 0, 1); lay = np.stack([chip, rust, np.clip(grime+salt, 0, 1), wet], -1)
        if side > 0:                                                                            # u runs aft on the port half
            C, rough, nrm, lay = C[:, ::-1], rough[:, ::-1], nrm[:, ::-1]*np.array([-1, 1, 1], F32), lay[:, ::-1]
        out.append((srgb(C), nrm*.5+.5, np.stack([np.ones_like(rough), rough, .55*lay[..., 0]*(1-lay[..., 1])], -1), lay))
    for i, n in enumerate(('color', 'normal', 'orm', 'layers')): save('hull_'+n, np.concatenate([out[0][i], out[1][i]]))

def decals(N=4096):
    im = Image.new('RGBA', (N, N), (128, 134, 138, 0)); D = L.DECAL; box = lambda c: tuple(int(round(v*N)) for v in (D[c][0], 1-D[c][3], D[c][2], 1-D[c][1])); fnt = lambda s: ImageFont.truetype(*font('numbers', s))
    # US flag to the official proportions: 13 stripes, 50 stars in staggered rows
    x0, y0, x1, y1 = box('flag'); w, h = x1-x0, y1-y0; S = 2; f = Image.new('RGB', (w*S, h*S), (255, 255, 255)); d = ImageDraw.Draw(f); W2, H2 = w*S, h*S
    for i in range(0, 13, 2): d.rectangle([0, H2*i/13, W2, H2*(i+1)/13], fill=(178, 34, 52))
    cw, ch = W2*.4, H2*7/13; d.rectangle([0, 0, cw, ch], fill=(60, 59, 110)); r = H2*.0616/2; n = 0
    star = lambda cx, cy, r: [(cx+r*(1 if k % 2 == 0 else .382)*math.sin(math.pi*k/5), cy-r*(1 if k % 2 == 0 else .382)*math.cos(math.pi*k/5)) for k in range(10)]
    for row in range(9):
        for col in range(6 if row % 2 == 0 else 5): d.polygon(star(cw*(2*col+1+(row % 2))/12, ch*(row+1)/10, r), fill=(255, 255, 255)); n += 1
    assert n == 50; im.paste(f.resize((w, h), Image.LANCZOS).convert('RGBA'), (x0, y0))
    # jack: union only
    x0, y0, x1, y1 = box('jack'); im.paste(f.crop((0, 0, int(cw), int(ch))).resize((x1-x0, y1-y0), Image.LANCZOS).convert('RGBA'), (x0, y0))
    # service ribbons
    x0, y0, x1, y1 = box('ribbons'); d = ImageDraw.Draw(im); rr = random.Random(4); pal = [(150, 25, 30), (30, 50, 110), (235, 235, 230), (205, 160, 40), (40, 95, 50), (25, 25, 30), (110, 160, 205)]; cw, ch = (x1-x0)/3, (y1-y0)/7
    for j in range(7):
        for i in range(3):
            X, Y = x0+i*cw+6, y0+j*ch+6; wd = [rr.randint(1, 5) for _ in range(rr.randint(2, 4))]; wd = wd+wd[::-1]; co = [rr.choice(pal) for _ in range(len(wd)//2)]; co = co+co[::-1]; t = sum(wd); x = X
            for q, c in zip(wd, co): e = x+(cw-12)*q/t; d.rectangle([x, Y, e, Y+ch-12], fill=c+(255,)); x = e
    grey = (92, 98, 104, 255)                                                                   # low-visibility markings
    x0, y0, x1, y1 = box('star'); cx, cy = (x0+x1)/2, (y0+y1)/2; R0 = (x1-x0)*.24; d.rectangle([x0+20, cy-R0*.5, x1-20, cy+R0*.5], fill=grey); d.rectangle([x0+20+R0*.13, cy-R0*.37, x1-20-R0*.13, cy+R0*.37], fill=(150, 156, 161, 255)); d.rectangle([x0+20+R0*.13, cy-R0*.12, x1-20-R0*.13, cy+R0*.12], fill=grey)
    d.ellipse([cx-R0*1.1, cy-R0*1.1, cx+R0*1.1, cy+R0*1.1], fill=grey); d.polygon(star(cx, cy, R0), fill=(152, 158, 163, 255))
    def fit(c, t, col, pad=.10, bg=None, sx=1.):
        x0, y0, x1, y1 = box(c); w, h = x1-x0, y1-y0; F = fnt(int(h*1.3)); b = F.getbbox(t); g = Image.new('L', (b[2]-b[0], b[3]-b[1])); ImageDraw.Draw(g).text((-b[0], -b[1]), t, fill=255, font=F); s = min(w*(1-2*pad)/g.width, h*(1-2*pad)/g.height); g = g.resize((int(g.width*s*sx), int(g.height*s)), Image.LANCZOS)
        if bg: d.rectangle([x0, y0, x1-1, y1-1], fill=bg)
        im.paste(Image.new('RGBA', g.size, col), (int((x0+x1-g.width)/2), int((y0+y1-g.height)/2)), g)
    fit('navy', 'NAVY', grey); [fit(str(i), str(i), grey, pad=.06) for i in range(10)]; fit('tailcode', 'ZD', (40, 43, 48, 255), pad=.08); fit('danger', 'DANGER  JET BLAST', (250, 250, 245, 255), bg=(165, 22, 20, 255), pad=.08)
    x0, y0, x1, y1 = box('ewarn'); w = x1-x0; d.polygon([(x0+w*.04, y0+w*.08), (x1-w*.04, y0+w*.08), ((x0+x1)/2, y1-w*.04)], fill=(176, 26, 22, 255)); d.polygon([(x0+w*.13, y0+w*.135), (x1-w*.13, y0+w*.135), ((x0+x1)/2, y1-w*.15)], fill=(236, 236, 230, 255)); F = fnt(int(w*.11)); [d.text(((x0+x1)/2, y0+w*y), t, fill=(150, 20, 18, 255), font=fnt(int(w*q)), anchor='mm') for t, y, q in (('DANGER', .215, .115), ('JET INTAKE', .325, .080), ('KEEP CLEAR', .415, .058))]
    for i in (1, 2, 3):                                                                         # generated squadron patches, white background removed
        x0, y0, x1, y1 = box('badge%d' % i); b = Image.open(SRC+'badge_%d.png' % i).convert('RGB').resize((x1-x0, y1-y0), Image.LANCZOS); a = np.asarray(b, F32)/255; yy, xx = np.mgrid[-1:1:a.shape[0]*1j, -1:1:a.shape[1]*1j]; al = sm(.935, .915, np.hypot(xx, yy)); im.paste(Image.fromarray((np.dstack([a*.82, al])*255).astype(np.uint8)), (x0, y0))
    # padeye: recessed cup with a five-armed cross, seen from above
    x0, y0, x1, y1 = box('padeye'); w = x1-x0; yy, xx = np.mgrid[-1:1:w*1j, -1:1:w*1j].astype(F32); r = np.hypot(xx, yy); a = np.arctan2(yy, xx); n = fbm(w, w, 60, octs=5, seed=8); arm = (np.abs(np.sin(a*2.5))*r < .105)*(r < .80); rim = sm(.74, .78, r)*sm(.93, .89, r)
    c = np.array([.20, .165, .13], F32)*(rim*1.0)[..., None]+(np.array([.17, .14, .115], F32)*arm[..., None]+.007)*(1-rim[..., None]); shade = 1-.55*sm(.1, .75, -(xx*.7+yy*.7))*(1-arm)*(1-rim); c = c*(.45+1.0*n[..., None])*shade[..., None]; c[..., 0] *= 1+.5*sm(.55, .8, n); im.paste(Image.fromarray((np.dstack([srgb(c), sm(.94, .91, r)])*255).astype(np.uint8)), (x0, y0))
    im.save(OUT+'decal_color.png', compress_level=4)
    A = np.asarray(im, F32)/255; al = A[..., 3]; g = fbm(N, N, 24, octs=6, seed=6, gain=.62); big = fbm(N, N, 500, octs=4, seed=7); gr = np.tile(np.asarray(Image.open(OUT+'grunge.png').convert('RGB'), F32)/255, (2, 2, 1)); w = np.ones((N, N), F32)     # painted markings chip and scratch; cloth and the padeye do not
    for c in ('flag', 'jack', 'padeye'): x0, y0, x1, y1 = box(c); w[y0:y1, x0:x1] = 0
    v = .55*g+.45*big; q = np.quantile(v[::16, ::16], .968); al = al*(1-w*np.clip(.8*sm(q, q+.03, v)+.35*gr[..., 1]*sm(.45, .75, big), 0, 1)); im.putalpha(Image.fromarray((al*255).astype(np.uint8))); im.save(OUT+'decal_color.png', compress_level=4); print('decal', im.size)

def cockpit():
    """display pages and engraved switch panels for the cockpits"""
    from PIL import ImageFont
    mono = lambda s: ImageFont.truetype(*font('screen', s)); G, C, W, Y, K = (70, 255, 110), (70, 225, 255), (235, 240, 240), (255, 215, 60), (0, 5, 3); im = Image.new('RGB', (1024, 1024), (0, 0, 0)); rng = np.random.default_rng(4)
    def page(ox, oy):
        q = Image.new('RGB', (512, 512), K); return q, ImageDraw.Draw(q), lambda: im.paste(q, (ox, oy))
    # attack radar
    q, d, done = page(0, 0); [d.line([(86+68*k, 70), (86+68*k, 440)], fill=(18, 70, 30), width=2) for k in range(6)]; [d.line([(86, 70+74*k), (426, 70+74*k)], fill=(18, 70, 30), width=2) for k in range(6)]; d.rectangle((86, 70, 426, 440), outline=G, width=3); d.line([(300, 70), (300, 440)], fill=G, width=3)
    for x, y in ((212, 160), (250, 178), (330, 250)): d.rectangle((x, y, x+14, y+9), fill=G); d.line([(x+7, y), (x+16, y-26)], fill=G, width=3)
    d.arc((236, 235, 276, 275), 0, 360, fill=G, width=3); d.line([(196, 255), (236, 255)], fill=G, width=3); d.line([(276, 255), (316, 255)], fill=G, width=3); [d.text(p, s, font=mono(24), fill=G) for p, s in (((40, 14), 'RWS'), ((140, 14), 'MSL'), ((240, 14), 'SIL'), ((350, 14), 'ERASE'), ((40, 470), 'MODE'), ((170, 470), 'MENU'), ((290, 470), 'SET'), ((390, 470), 'NCTR'), ((14, 90), '4B'), ((8, 240), '140'), ((436, 90), '80'), ((436, 240), '3.2'), ((436, 400), '0.71'), ((96, 80), '253'), ((96, 405), '412'))]; done()
    # moving map with compass rose
    q, d, done = page(512, 0); n = np.asarray(Image.fromarray((rng.random((9, 9))*255).astype(np.uint8)).resize((512, 512), Image.BICUBIC), float)/255; land = n > .56; a = np.zeros((512, 512, 3), np.uint8); a[:] = (6, 30, 52); a[land] = (58, 66, 34); a[land & (n > .66)] = (84, 78, 44); q.paste(Image.fromarray(a)); d = ImageDraw.Draw(q); d.ellipse((76, 86, 436, 446), outline=W, width=3)
    for k in range(36): r0, r1, a = 180, (164 if k % 3 else 154), k*math.pi/18; d.line([(256+r0*math.sin(a), 266-r0*math.cos(a)), (256+r1*math.sin(a), 266-r1*math.cos(a))], fill=W, width=3)
    for k, s in enumerate(('N', '3', '6', 'E', '12', '15', 'S', '21', '24', 'W', '30', '33')): a = k*math.pi/6; d.text((256+136*math.sin(a), 266-136*math.cos(a)), s, font=mono(24), fill=W, anchor='mm')
    d.line([(256, 240), (256, 300)], fill=W, width=5); d.line([(226, 262), (286, 262)], fill=W, width=5); d.line([(242, 294), (270, 294)], fill=W, width=4); d.line([(256, 266), (318, 150), (372, 116)], fill=C, width=4); d.rectangle((306, 138, 330, 162), outline=C, width=4); [d.text(p, s, font=mono(24), fill=f) for p, s, f in (((24, 16), 'TCN 085', G), ((190, 16), 'HDG 012', W), ((380, 16), 'WYPT 3', C), ((24, 474), 'POS/INS', G), ((200, 474), 'MENU', G), ((350, 474), 'DCNTR', G), ((400, 52), '12.4', C))]; done()
    # touch panel: radios
    q, d, done = page(0, 512); [(d.rectangle((14+166*(k % 3), 96+82*(k//3), 166+166*(k % 3), 164+82*(k//3)), outline=C, width=3), d.text((90+166*(k % 3), 130+82*(k//3)), s, font=mono(32), fill=W, anchor='mm')) for k, s in enumerate(('1', '2 N', '3', '4 W', '5', '6 E', '7', '8 S', '9', 'CLR', '0', 'ENT'))]; d.text((20, 16), 'COMM 1', font=mono(28), fill=C); d.text((20, 48), '305.700', font=mono(36), fill=W); d.text((290, 16), 'COMM 2', font=mono(28), fill=C); d.text((290, 48), '264.325', font=mono(36), fill=W); [d.text((60+110*k, 470), s, font=mono(28), fill=G, anchor='mm') for k, s in enumerate(('AP', 'IFF', 'TCN', 'ILS', 'D/L'))]; done()
    # engines, fuel
    q, d, done = page(512, 512); d.text((256, 34), 'ENGINE / FUEL', font=mono(30), fill=C, anchor='mm')
    for k, (s, l, r) in enumerate((('N1 %', '101', '100'), ('N2 %', ' 99', ' 98'), ('EGT C', '921', '917'), ('FF PPH', '35.2', '34.8'), ('OIL', ' 88', ' 91'), ('NOZ %', ' 78', ' 79'))): d.text((256, 90+48*k), s, font=mono(27), fill=W, anchor='mm'); d.text((90, 90+48*k), l, font=mono(34), fill=G, anchor='mm'); d.text((420, 90+48*k), r, font=mono(34), fill=G, anchor='mm')
    d.rectangle((40, 392, 472, 424), outline=W, width=3); d.rectangle((44, 396, 356, 420), fill=G); d.text((256, 462), 'INT 13 900  BINGO 4 000', font=mono(25), fill=Y, anchor='mm'); done(); im.save(OUT+'/mfd.png')
    # engraved panels: main panel (bottom half), left and right consoles (strips above)
    im2 = Image.new('RGB', (2048, 2048), (45, 49, 52)); d = ImageDraw.Draw(im2); f = lambda s: ImageFont.truetype(*font('labels', s)); names = 'FCS TRIM,FLAP AUTO,LTD/R,FLIR,INS,RADAR OPR,ECS MODE,CABIN TEMP,OXY FLOW,ENG CRANK,APU ON,GEN L,GEN R,BATT,PROBE HT,DE-ICE,LAUNCH BAR,HOOK,WING FOLD,PARK BRK,FUEL DUMP,INT WING,EXT TANKS,CTR,COMM ANT,IFF MASTER,VOL,ILS,KY58,EMCON,FORMATION,POSITION,STROBE,LDG/TAXI,CONSOLES,FLOOD,WARN/CAUT,CHART,SEAT CAUTION,CANOPY,MC 1,MC 2,HYD ISOL,GND PWR,BLEED AIR,AV COOL,DEFOG,WINDSHIELD'.split(','); i = 0
    for y0, y1, cols, rows in ((0, 512, 11, 2), (512, 1024, 11, 2), (1024, 2048, 9, 6)):
        for r in range(rows):
            x = 14
            while x < 2010:
                w = int(rng.uniform(.8, 1.35)*2020/cols); w = min(w, 2034-x); h = (y1-y0)//rows; b = (x, y0+r*h+10, x+w-12, y0+(r+1)*h-10); c = int(rng.uniform(30, 52)); d.rounded_rectangle(b, 12, fill=(c, c+3, c+5), outline=(92, 97, 100), width=4)
                for q in ((b[0]+16, b[1]+16), (b[2]-16, b[1]+16), (b[0]+16, b[3]-16), (b[2]-16, b[3]-16)): d.ellipse((q[0]-8, q[1]-8, q[0]+8, q[1]+8), fill=(105, 105, 100)); d.line([(q[0]-6, q[1]-4), (q[0]+6, q[1]+4)], fill=(30, 30, 30), width=3)
                m = max(1, int(w/110)); d.text(((b[0]+b[2])/2, b[1]+26), names[i % len(names)], font=f(27), fill=(215, 218, 210), anchor='mm')
                for k in range(m): cx = b[0]+(k+.5)*(b[2]-b[0])/m; cy = (b[1]+b[3])/2+12; d.ellipse((cx-26, cy-26, cx+26, cy+26), outline=(170, 172, 168), width=3); d.text((cx, cy+46), ('OFF', 'NORM', 'ON', 'AUTO', 'BRT', 'MAN')[(i+k) % 6], font=f(21), fill=(200, 203, 196), anchor='mm'); d.text((cx, cy-42), ('ON', 'OVRD', 'RESET', 'TEST', 'HI', 'ARM')[(i*3+k) % 6], font=f(21), fill=(200, 203, 196), anchor='mm')
                x += w; i += 1
    a = np.asarray(im2, float); g = np.asarray(Image.fromarray((rng.random((256, 256))*255).astype(np.uint8)).resize((2048, 2048), Image.BICUBIC), float)/255; a = a*(.82+.3*g[..., None]); Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(OUT+'/console.png'); print('cockpit textures')

def halve(im):
    """half the size, every channel for itself: Pillow takes a fourth channel for transparency and paints black what it calls invisible, but ours holds other things there"""
    return Image.merge(im.mode, [c.reduce(2) for c in im.split()])
def half():
    """half-size copies for shots that see these things only from far away: two or three GB less on the graphics chip"""
    for f in sorted(os.listdir(OUT+'/half')): halve(Image.open(OUT+'/'+f)).save(OUT+'/half/'+f, compress_level=4) if f.endswith('.png') else None
    print('small textures')

if __name__ == '__main__':
    for a in sys.argv[1:]: {'tiles': tiles, 'deck': deck, 'hull': hull, 'decals': decals, 'cockpit': cockpit, 'half': half}[a]()
