"""Unique aircraft skins: panel lines, fasteners, stencils, repair patches and stains are painted in metres on flat views (left, right, top, bottom, ...) that share one picture.
Blender side: VIEWS + uv().  Painting side (plain Python, needs Pillow): Painter.  s = metres aft of the nose, y = left, z = up."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import font          # HERE: the project folder
import math, os, random
import numpy as np
VIEWS = {}

def layout(name, ppm, rows, size=8192, gap=6):
    """rows of views (name, s0, s1, b0, b1): L/R show s, z; every other view shows s, y. A name starting with T or ending in + is seen from above, B or - from below"""
    out, y = {}, gap
    for row in rows:
        x = gap; h = 0
        for n, s0, s1, b0, b1 in row: w_, h_ = (s1-s0)*ppm, (b1-b0)*ppm; out[n] = (x, y, s0, s1, b0, b1); x += w_+gap; h = max(h, h_)
        assert x <= size, (name, 'row too wide', x); y += h+gap
    assert y <= size, (name, 'too high', y); VIEWS[name] = dict(ppm=ppm, size=size, v=out); return VIEWS[name]
def px(S, n, a, b):
    """metres in a view -> pixel (column, row)"""
    x, y, s0, s1, b0, b1 = S['v'][n]; k = S['ppm']; up = n[0] in 'T' or n[-1] == '+'; return x+((s1-a) if n == 'R' else (a-s0))*k, y+((b-b0) if up else (b1-b))*k
def uv(name, X, r, n, view, c=None):
    """r: rest positions per loop (x forward), n: rest normals, c: centre of the loop's face (a face must not be torn between two views), view: name of a separate view or '' -> texture coordinates"""
    S = VIEWS[name]; out = np.zeros((len(r), 2), np.float32); s = X-r[:, 0]; side = np.abs(n[:, 1]) > np.abs(n[:, 2]); own = view == ''; c = r if c is None else c; L = S.get('line'); side |= own & (np.abs(c[:, 2]-np.interp(X-c[:, 0], *L)) < .13) & (np.abs(c[:, 1]) < .80) & (np.abs(X-c[:, 0]-7.6) < 5.9) if L else False; pick = np.where(own, np.where(side, np.where(n[:, 1] > 0, 'L', 'R'), np.where(n[:, 2] > 0, 'T', 'B')), np.char.add(view, np.where(n[:, 2] > 0, '+', '-'))).astype('U8')
    if 'TL' in S['v']:
        lim = (S['v']['T'][5]+S['v']['TL'][4])/2
        for q in 'TB': pick[own & (pick == q) & (c[:, 1] > lim)] = q+'L'; pick[own & (pick == q) & (c[:, 1] < -lim)] = q+'R'
    for q in np.unique(pick): k = pick == q; a, b = px(S, q, s[k], r[k, 2] if q in 'LR' else r[k, 1]); out[k] = np.stack([a/S['size'], 1-b/S['size']], -1)
    return out

# ------------------------------------------------------------------ painting
class Painter:
    """layers: cav (grooves, dark lines), up (raised heads), col (paint), dirt, bare (worn to metal); drawn at twice the size"""
    def __init__(s, name, base, seed=1):
        from PIL import Image, ImageDraw
        s.I, s.D, s.S, s.n, s.k = Image, ImageDraw, VIEWS[name], name, 2; N = s.S['size']; s.N = N; s.r = random.Random(seed); s.soft = []
        s.im = {q: Image.new('L', (N*2, N*2), 0) for q in ('cav', 'up', 'dirt', 'bare', 'acc')}; s.im['col'] = Image.new('RGB', (N*2, N*2), tuple(base)); s.d = {q: ImageDraw.Draw(i) for q, i in s.im.items()}
    def p(s, v, a, b): x, y = px(s.S, v, a, b); return x*2, y*2
    def line(s, v, pts, w=.0032, dark=255, layer='cav'): s.d[layer].line([s.p(v, *q) for q in pts], fill=dark, width=max(1, round(w*s.S['ppm']*2)), joint='curve')
    def dot(s, v, a, b, r=.0032, layer='up', val=255): x, y = s.p(v, a, b); q = max(.8, r*s.S['ppm']*2); s.d[layer].ellipse((x-q, y-q, x+q, y+q), fill=val)
    def rivets(s, v, pts, pitch=.034, r=.0030, off=0., val=150):
        """row of flush fasteners along a path, set off to one side"""
        P = np.array(pts, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); n = max(1, int(L[-1]/pitch))
        for q in (np.arange(n)+.5)*L[-1]/n:
            i = min(np.searchsorted(L, q, 'right')-1, len(P)-2); t = (q-L[i])/max(1e-9, L[i+1]-L[i]); c = P[i]+(P[i+1]-P[i])*t; d = P[i+1]-P[i]; d = d/max(1e-9, np.hypot(*d)); c = c+off*np.array([-d[1], d[0]]); s.dot(v, *c, r, 'up', val+s.r.randint(-40, 40)); s.r.random() < .30 and s.dot(v, *c, r*1.5, 'dirt', s.r.randint(20, 90))
    def seam(s, v, pts, w=.0032, pitch=.034, both=True):
        """butt joint of two skins with fasteners along it"""
        s.line(v, pts, w); s.rivets(v, pts, pitch, off=.013); both and s.rivets(v, pts, pitch, off=-.013)
    def panel(s, v, c, d, rnd=.02, pitch=.045, w=.0032, latch=0, ang=0.):
        """removable panel: rounded rectangle centred at c with size d, screws inside its edge, optional latches"""
        a, b = d[0]/2, d[1]/2; q = min(rnd, a, b); K = [(sx*(a-q)+q*math.cos(t), sy*(b-q)+q*math.sin(t)) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [math.radians(t0+30*i) for i in range(4)]]; co, si = math.cos(ang), math.sin(ang); R = lambda k: [(c[0]+x*k_*co-y*l_*si, c[1]+x*k_*si+y*l_*co) for x, y in K+K[:1] for k_, l_ in [((a-k)/a, (b-k)/b)]]
        s.line(v, R(0), w); min(d) > .09 and pitch and s.rivets(v, R(.013), pitch)
        for i in range(latch): t = (i+.5)/latch*2-1; x, y = (t*a*.8, -b+.022) if d[0] > d[1] else (-a+.022, t*b*.8); s.poly(v, [(c[0]+x*co-y*si+u, c[1]+x*si+y*co+q) for u, q in ((-.018, -.008), (.018, -.008), (.018, .008), (-.018, .008))], 'cav', 110)
    def poly(s, v, pts, layer='col', val=0): s.d[layer].polygon([s.p(v, *q) for q in pts], fill=tuple(int(c) for c in val) if layer == 'col' else val)
    def text(s, v, a, b, size, txt, val=(70, 74, 78), ang=0., align='mm'):
        """size = letter height in metres; ang turns it counter-clockwise as seen in the view"""
        from PIL import ImageFont
        f = ImageFont.truetype(*font('stencil', max(6, round(size*s.S['ppm']*2*1.38)))); w, h = s.d['cav'].multiline_textbbox((0, 0), txt, font=f, spacing=4)[2:]; m = s.I.new('L', (int(w)+8, int(h)+8), 0); s.D.Draw(m).multiline_text((4, 4), txt, 255, font=f, align='center', spacing=4); m = m.rotate(ang, expand=True, resample=s.I.BICUBIC); x, y = s.p(v, a, b); s.im['col'].paste(s.I.new('RGB', m.size, tuple(val)), (round(x-m.width/2), round(y-m.height/2)), m)
    def block(s, v, a, b, h, txt, val, **k):
        """centred block letters, h metres high"""
        from livery import block; m = block(txt, round(h*s.S['ppm']*2), **k); x, y = s.p(v, a, b); s.im['col'].paste(tuple(int(c) for c in val), (round(x-m.width/2), round(y-m.height/2)), m)
    def streak(s, v, a, b, L, w, k=110, ang=0.):
        """oil or soot drawn out by the airflow behind a point (towards larger s)"""
        n = 26
        for i in range(n): t = i/n; q = w*(.35+.65*t**.6); da, db = L*t*math.cos(ang), L*t*math.sin(ang); s.soft.append((v, a+da, b+db, q, k*(1-t)**1.5/n*5.2))
    def patch(s, v, a, b, w, h, val, alpha=.8, ang=0.):
        """touch-up paint: brushed on rectangle with ragged edges in a slightly different grey"""
        n = 26; r = s.r; q = [(math.copysign(abs(math.cos(t))**.35, math.cos(t))*w/2*(1+r.uniform(-.06, .06)), math.copysign(abs(math.sin(t))**.35, math.sin(t))*h/2*(1+r.uniform(-.08, .08))) for t in [math.tau*i/n for i in range(n)]]; c, z = math.cos(ang), math.sin(ang); P = [s.p(v, a+x*c-y*z, b+x*z+y*c) for x, y in q]; X, Y = [int(min(p[i] for p in P))-6 for i in (0, 1)], [int(max(p[i] for p in P))+6 for i in (0, 1)]
        m = s.I.new('L', (Y[0]-X[0], Y[1]-X[1]), 0); s.D.Draw(m).polygon([(x-X[0], y-X[1]) for x, y in P], fill=int(255*alpha)); from PIL import ImageFilter; s.im['col'].paste(s.I.new('RGB', m.size, tuple(int(c) for c in val)), tuple(X), m.filter(ImageFilter.GaussianBlur(2.5)))
    def save(s, out=HERE+'/7_textures/', depth=1.):
        """reduce to final size; writes <name>_color.png, <name>_data.png (R grime, G bare metal, B groove) and <name>_normal.png"""
        from PIL import ImageFilter
        N = s.N; A = {q: np.asarray(i.reduce(2), np.float32)/255 for q, i in s.im.items()}; g = A['dirt'].copy()
        for v, a, b, w, k in s.soft:                                     # soft spots are splatted directly
            x, y = px(s.S, v, a, b); q = w*s.S['ppm']; r = int(q*2.4)+1; X0, X1, Y0, Y1 = max(0, int(x)-r), min(N, int(x)+r+1), max(0, int(y)-r), min(N, int(y)+r+1)
            if X1 > X0 and Y1 > Y0: u = (np.arange(X0, X1)-x)/q; w_ = (np.arange(Y0, Y1)-y)/q; g[Y0:Y1, X0:X1] += k/255*np.exp(-(u[None]**2+w_[:, None]**2))
        blur = lambda a, r: np.asarray(s.I.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)/255
        A['acc'] = blur(A['acc'], 1.6)                                                                  # soft mask: the shader cuts a clean edge out of it, finer than a texel
        near = blur(A['cav'], 3.2); g = np.clip(g+near*.85+blur(A['cav'], 9)*.7, 0, 1); h = -A['cav']*1.+.22*A['up']; gy, gx = np.gradient(np.asarray(h, np.float32)); k = 1.1*depth; nx, ny = -gx*k, gy*k; nz = 1/np.sqrt(1+nx*nx+ny*ny); nm = np.stack([nx*nz, ny*nz, nz], -1)*.5+.5
        P = lambda a, n: s.I.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8)).save(out+s.n+n+'.png', compress_level=4); P(np.concatenate([A['col'], A['acc'][..., None]], -1) if A['acc'].any() else A['col'], '_color'); P(np.stack([g, A['bare'], A['cav']], -1), '_data'); P(nm, '_normal'); s.soft.clear(); return A
