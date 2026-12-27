"""Paints the unique aircraft skins in metres 
python 6_code/planes/livery.py f18|marks [out]
Panel seams, fasteners, access doors, stencils, touch-up paint, wear and oil streaks of the F/A-18E."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, types, math, random, os
for m, names in (('bpy', ()), ('bmesh', ()), ('mathutils', ('Vector', 'Matrix'))):
    sys.modules[m] = types.ModuleType(m); [setattr(sys.modules[m], n, type(n, (), {'__init__': lambda s, *a: None})) for n in names]
import numpy as np, hornet as H
H_BADGE = HERE+'/7_textures/src/badge_%d.png'
_cut = H.cut; H.cut = lambda st, y: _cut(st, min(max(y, st[0][0]), st[-1][0]))                  # stay on the panel
from skin import Painter
# block letters after the military standard: straight strokes, corners cut at 45 degrees. Strokes on a unit box, x to the right, y up
C_, M_ = .22, .53
_O = [(C_, 0), (1-C_, 0), (1, C_*.62), (1, 1-C_*.62), (1-C_, 1), (C_, 1), (0, 1-C_*.62), (0, C_*.62), (C_, 0), (1-C_, 0)]; _k = C_*.62
GL = {'0': [_O], 'O': [_O], '1': [[(.62, 0), (.62, 1), (.30, .80)]], 'I': [[(.5, 0), (.5, 1)]], '2': [[(0, .76), (0, 1-_k), (C_, 1), (1-C_, 1), (1, 1-_k), (1, .60), (0, .18), (0, 0), (1, 0)]], '3': [[(0, .78), (0, 1-_k), (C_, 1), (1-C_, 1), (1, 1-_k), (1, M_+_k*.8), (1-C_*.8, M_), (.40, M_)], [(1-C_*.8, M_), (1, M_-_k*.8), (1, _k), (1-C_, 0), (C_, 0), (0, _k), (0, .22)]],
      '4': [[(.76, 0), (.76, 1)], [(.76, 1), (0, .34), (0, .25), (1, .25)]], '5': [[(.96, 1), (0, 1), (0, .58), (1-C_, .58), (1, .58-_k), (1, _k), (1-C_, 0), (C_, 0), (0, _k), (0, .20)]], '6': [[(1, .78), (1, 1-_k), (1-C_, 1), (C_, 1), (0, 1-_k), (0, _k), (C_, 0), (1-C_, 0), (1, _k), (1, .56-_k), (1-C_, .56), (0, .56)]], '7': [[(0, 1), (1, 1), (1, .84), (.36, 0)]],
      '8': [_O, [(0, M_), (1, M_)]], '9': [[(0, .22), (0, _k), (C_, 0), (1-C_, 0), (1, _k), (1, 1-_k), (1-C_, 1), (C_, 1), (0, 1-_k), (0, .44+_k), (C_, .44), (1, .44)]], 'Z': [[(0, 1), (1, 1), (1, .85), (0, .15), (0, 0), (1, 0)]], 'D': [[(0, 0), (0, 1), (1-C_, 1), (1, 1-_k), (1, _k), (1-C_, 0), (0, 0), (0, 1)]], 'N': [[(0, 0), (0, 1)], [(0, 1), (1, 0)], [(1, 0), (1, 1)]],
      'A': [[(0, 0), (0, 1-_k), (C_, 1), (1-C_, 1), (1, 1-_k), (1, 0)], [(0, .40), (1, .40)]], 'V': [[(0, 1), (.5, 0)], [(.5, 0), (1, 1)]], 'Y': [[(0, 1), (0, .72), (.5, .46), (1, .72), (1, 1)], [(.5, .46), (.5, 0)]], 'U': [[(0, 1), (0, _k), (C_, 0), (1-C_, 0), (1, _k), (1, 1)]], 'S': [[(1, .78), (1, 1-_k), (1-C_, 1), (C_, 1), (0, 1-_k), (0, M_+_k), (C_, M_), (1-C_, M_), (1, M_-_k), (1, _k), (1-C_, 0), (C_, 0), (0, _k), (0, .22)]],
      'R': [[(0, 0), (0, 1), (1-C_, 1), (1, 1-_k), (1, .46+_k), (1-C_, .46), (0, .46)], [(.5, .46), (1, 0)]], 'E': [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, M_), (.8, M_)]], 'L': [[(0, 1), (0, 0), (1, 0)]], 'T': [[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]], 'F': [[(1, 1), (0, 1), (0, 0)], [(0, M_), (.8, M_)]], '-': [[(.1, .5), (.9, .5)]], '/': [[(0, 0), (1, 1)]], 'H': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, M_), (1, M_)]], 'C': [[(1, .78), (1, 1-_k), (1-C_, 1), (C_, 1), (0, 1-_k), (0, _k), (C_, 0), (1-C_, 0), (1, _k), (1, .22)]], 'P': [[(0, 0), (0, 1), (1-C_, 1), (1, 1-_k), (1, .42+_k), (1-C_, .42), (0, .42)]], 'G': [[(1, .78), (1, 1-_k), (1-C_, 1), (C_, 1), (0, 1-_k), (0, _k), (C_, 0), (1-C_, 0), (1, _k), (1, .45), (.55, .45)]], 'B': [_O[:0]+[(0, 0), (0, 1), (1-C_, 1), (1, 1-_k), (1, M_+_k*.8), (1-C_*.8, M_), (0, M_)], [(1-C_*.8, M_), (1, M_-_k*.8), (1, _k), (1-C_, 0), (0, 0)]], 'X': [[(0, 0), (1, 1)], [(0, 1), (1, 0)]], 'K': [[(0, 0), (0, 1)], [(0, .4), (1, 1)], [(.35, .58), (1, 0)]], 'M': [[(0, 0), (0, 1), (.5, .5), (1, 1), (1, 0)]], 'W': [[(0, 1), (0, 0), (.5, .5), (1, 0), (1, 1)]]}
def block(txt, h, w=.60, pen=.165, gap=.17):
    """text as a mask picture, h pixels high; w, pen, gap in heights"""
    from PIL import Image, ImageDraw
    q = 3; H_, W_, p, g = h*q, w*h*q, pen*h*q, gap*h*q; wide = lambda c: {' ': .5, 'I': pen/w, '1': .72}.get(c, 1.)*W_; im = Image.new('L', (int(sum(wide(c)+g for c in txt)-g)+2, int(H_)), 0); x = 0.
    for c in txt:
        t = Image.new('L', (max(1, int(wide(c))), int(H_)), 0); d = ImageDraw.Draw(t); P = lambda a: (p/2+a[0]*(W_-p) if c not in 'I1' else (wide(c)/2 if c == 'I' else a[0]/.62*(wide(c)-p/2) if a[0] > .5 else a[0]*W_*.45), H_-p/2-a[1]*(H_-p))
        for st in GL.get(c, []):
            v = [P(a) for a in st]; m = len(v)
            for i, (a, b) in enumerate(zip(v, v[1:])):
                L = math.hypot(b[0]-a[0], b[1]-a[1]) or 1; ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; e0 = p/2 if i == 0 and (abs(a[1]-p/2) < 1 or abs(a[1]-H_+p/2) < 1 or abs(a[0]-p/2) < 1) else 0; e1 = p/2 if i == m-2 and (abs(b[1]-p/2) < 1 or abs(b[1]-H_+p/2) < 1) else 0; a = (a[0]-ux*e0, a[1]-uy*e0); b = (b[0]+ux*e1, b[1]+uy*e1); d.polygon([(a[0]-uy*p/2, a[1]+ux*p/2), (b[0]-uy*p/2, b[1]+ux*p/2), (b[0]+uy*p/2, b[1]-ux*p/2), (a[0]+uy*p/2, a[1]-ux*p/2)], fill=255)
            for i in range(1, m-1):
                a, b, e = v[i-1], v[i], v[i+1]; dot = abs((b[0]-a[0])*(e[0]-b[0])+(b[1]-a[1])*(e[1]-b[1]))/((math.hypot(b[0]-a[0], b[1]-a[1])*math.hypot(e[0]-b[0], e[1]-b[1])) or 1); k = p/2
                if dot < .1: d.rectangle([b[0]-k, b[1]-k, b[0]+k, b[1]+k], fill=255)
                else: d.polygon([(b[0]+k/math.cos(math.pi/8)*math.cos(math.pi/8+j*math.pi/4), b[1]+k/math.cos(math.pi/8)*math.sin(math.pi/8+j*math.pi/4)) for j in range(8)], fill=255)
        im.paste(255, (int(x), 0), t); x += wide(c)+g
    return im.resize((max(1, im.width//q), int(h)), Image.LANCZOS)
def star5(cx, cy, r): return [(cx+r*(1 if k % 2 == 0 else .382)*math.sin(math.pi*k/5), cy+r*(1 if k % 2 == 0 else .382)*math.cos(math.pi*k/5)) for k in range(10)]
def insignia(poly, cx, cy, R, dark, light, bar):
    """national star with bars; poly(points, colour) draws; R = radius of the blue disc"""
    e = R/8; q = lambda x0, x1, y0, y1: [(cx+x0, cy+y0), (cx+x1, cy+y0), (cx+x1, cy+y1), (cx+x0, cy+y1)]; poly(q(-2*R-e, 2*R+e, -R/2+0*e-e/2, R/2+e/2), dark); poly(q(-2*R, 2*R, -R/2+e/2, R/2-e/2), light); poly(q(-2*R, 2*R, -R/12, R/12), bar)
    poly([(cx+(R+e)*math.cos(t), cy+(R+e)*math.sin(t)) for t in np.linspace(0, math.tau, 90)], dark); poly(star5(cx, cy, R), light)
def marks(out=None):
    """numbers, codes and squadron art that differ from aircraft to aircraft"""
    from PIL import Image, ImageDraw
    from layout import MARK; N = 4096; im = Image.new('RGBA', (N, N), (110, 117, 124, 0)); box = lambda c: (round(MARK[c][0]*N), round((1-MARK[c][3])*N), round(MARK[c][2]*N), round((1-MARK[c][1])*N)); INKD = (64, 70, 77)
    def put(cell, m, col, fx=.94, fy=.96):
        x0, y0, x1, y1 = box(cell); im.paste(tuple(col)+(255,), (round((x0+x1-m.width)/2), round((y0+y1-m.height)/2)), m)
    for d in '0123456789': x0, y0, x1, y1 = box(d); m = block(d, (y1-y0)-24, w=.53 if d != '1' else .53, pen=.150); m = m.resize((min(m.width, x1-x0-10), m.height)); put(d, m, INKD)
    x0, y0, x1, y1 = box('code'); put('code', block('ZD', y1-y0-24, w=.72, pen=.19, gap=.20), (52, 57, 63))
    for i in (1, 2, 3):
        x0, y0, x1, y1 = box('crest%d' % i); n = x1-x0; b = Image.open(H_BADGE % i).convert('RGB').resize((n, n), Image.LANCZOS); a = np.asarray(b, np.float32)/255; yy, xx = np.mgrid[-1:1:n*1j, -1:1:n*1j]; al = np.clip((.905-np.hypot(xx, yy))/.006, 0, 1); im.paste(Image.fromarray((np.dstack([a*.80, al])*255).astype(np.uint8)), (x0, y0))
        g = np.asarray(Image.fromarray((a*255).astype(np.uint8)).convert('L').resize((n//3, n//3), Image.BOX).resize((n, n), Image.LANCZOS), np.float32)/255; t = np.clip((g-.10)/.62, 0, 1); t = np.round(t*3)/3*.75+t*.25; c = np.array([66, 72, 79])+(np.array([156, 163, 168])-np.array([66, 72, 79]))*t[..., None]; x0, y0, x1, y1 = box('low%d' % i); im.paste(Image.fromarray(np.dstack([c, al*255]).astype(np.uint8)), (x0, y0))
        put('unit%d' % i, block('VFA-'+('205', '218', '236')[i-1], 200, w=.62, pen=.17), (196, 146, 40))
    put('navy', block('NAVY', 420, w=.74, pen=.18, gap=.2), INKD); d = ImageDraw.Draw(im)
    for c, cols in (('star', ((84, 91, 99), (158, 165, 170), (84, 91, 99))), ('starblue', ((26, 34, 62), (222, 222, 216), (150, 34, 34)))): x0, y0, x1, y1 = box(c); insignia(lambda p, col: d.polygon([(a, y0+y1-b) for a, b in p], fill=tuple(col)+(255,)), (x0+x1)/2, (y0+y1)/2, (x1-x0)*.225, *cols)
    A = np.asarray(im).copy(); rng = np.random.default_rng(3); w = np.asarray(Image.fromarray((rng.random((N//4, N//4))*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255; fine = np.asarray(Image.fromarray((rng.random((N//64, N//64))*255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32)/255; A[..., 3] = (A[..., 3]*np.clip(1.18-.42*np.clip((fine-.35)*1.6, 0, 1)*np.clip((w-.42)*4, 0, 1)-.10*w, 0, 1)).astype(np.uint8)              # thin, slightly worn paint
    Image.fromarray(A).save((out or HERE+'/7_textures/')+'marks.png', compress_level=4)
LIGHT, DARK, WALK, INK = (158, 165, 170), (128, 137, 146), (98, 104, 110), (84, 91, 99)       # light and dark ghost grey, walkway, stencil grey
def f18(out=None):
    P = Painter('f18', LIGHT, 7); r = P.r; V = P.S['v']; mix = lambda a, b, t: tuple(p+(q-p)*t for p, q in zip(a, b)); W2 = H.WING; FR = [2.62, 3.36, 4.10, 4.62, 5.45, 6.05, 6.90, 7.75, 8.60]; AFT = [9.95, 10.72, 11.62, 12.50, 13.30, 14.10, 14.90, 15.70, 16.35]
    # ---- colour fields: darker above, soft boundary along the flank
    for v in ('T', 'TL', 'TR', 'stab+', 'fin+', 'fin-'): x, y, a, b, c, d = V[v]; P.poly(v, [(a, c), (b, c), (b, d), (a, d)], 'col', DARK if v[0] == 'T' or v == 'stab+' else mix(DARK, LIGHT, .55))
    def crown(s):
        """how far the soft border has to come down on the slim nose, so that the paint is dark where the top view takes over"""
        if not 1.5 < s < 6: return 0.
        w, zm, zt = H.table(H.FUS, s)[:3]; Z = np.linspace(zm+.01, zt-.004, 160); g = -np.gradient([H.side_at(s, z) for z in Z], Z); return min(0., Z[np.argmax(g > .85)]-2.66)
    for v in 'LR':
        n = 26
        for i in range(n): z = 2.36+.26*i/n; P.poly(v, [(q, z+crown(q)+.04*math.sin(q*1.7)+(.10 if q > 9 else 0)) for q in np.linspace(-.05, 18.4, 60)]+[(18.4, 3.36), (-.05, 3.36)], 'col', mix(LIGHT, DARK, (i+1)/n))
    for q in (1, -1): P.poly('T', [(5.25, q*.70), (6.2, q*1.16), (7.3, q*1.55), (8.8, q*1.86), (9.36, q*1.90), (9.36, q*.86), (5.25, q*.62)], 'col', WALK); [P.line('T', [(5.25+.1*k, q*(.62+.03*(k % 2))), (5.3+.1*k, q*(.62+.03*(k % 2)))], .006, 90, 'dirt') for k in range(40)]
    # radome: its own shade and a raked joint
    for v in 'LRTB': J = {'L': [(1.50, 1.36), (1.60, 1.80), (1.76, 2.36)], 'T': [(1.74, -.5), (1.76, 0), (1.74, .5)], 'B': [(1.50, -.5), (1.48, 0), (1.50, .5)]}['L' if v in 'LR' else v]; P.poly(v, [(-.05, J[0][1]-.4), *[(a, b) for a, b in ([(J[0][0], J[0][1]-.4)]+J+[(J[-1][0], J[-1][1]+.4)])], (-.05, J[-1][1]+.4)], 'col', mix(LIGHT, (146, 150, 151), .9) if v != 'T' else (134, 141, 146)); P.line(v, J, .009); P.rivets(v, J, .05, .0036, .022); P.rivets(v, J, .05, .0036, -.022)
    for v in 'LRTB': [P.patch(v, r.uniform(16.15, 16.7), r.uniform(1.6, 2.6) if v in 'LR' else r.uniform(-1.0, 1.0), r.uniform(.3, .7), r.uniform(.12, .4), r.choice(((136, 130, 122), (120, 116, 112), (146, 143, 138))), r.uniform(.4, .8)) for _ in range(60)]                  # heat-stained metal in front of the nozzles
    # ---- touch-up paint: patches along seams and doors, slightly off in tone, brushed or rolled on
    def patches(v, n, a0, a1, b0, b1, base):
        for _ in range(n): t = r.random(); f = r.uniform(.90, 1.115); c = tuple(min(255, max(0, q*f+r.uniform(-3, 3))) for q in base); P.patch(v, r.uniform(a0, a1), r.uniform(b0, b1), r.uniform(.05, .34)*(2.0 if t < .12 else 1), r.uniform(.03, .16)*(2.2 if t < .12 else 1), c, r.uniform(.35, .85), r.choice((0, 0, 0, 1.57, .5)))
    patches('L', 170, 1.9, 16.4, 1.15, 2.45, LIGHT); patches('R', 170, 1.9, 16.4, 1.15, 2.45, LIGHT); patches('L', 60, 1.9, 13, 2.5, 3.1, DARK); patches('R', 60, 1.9, 13, 2.5, 3.1, DARK); patches('T', 230, 1.9, 16.4, -2, 2, DARK); patches('B', 190, 1.9, 16.4, -1.4, 1.4, LIGHT)
    for v in ('TL', 'TR', 'BL', 'BR'): q = 1 if v[1] == 'L' else -1; patches(v, 110, 9.6, 13.7, *sorted((q*2.1, q*6.3)), DARK if v[0] == 'T' else LIGHT)
    patches('stab+', 40, 14.8, 18, .9, 3.3, DARK); patches('stab-', 40, 14.8, 18, .9, 3.3, LIGHT); [patches(v, 45, 12.8, 16, 0, 2.3, mix(DARK, LIGHT, .55)) for v in ('fin+', 'fin-')]
    # ---- seams with fasteners
    def at(z): return lambda s: z+.02*math.sin(s*2)
    for k, v in enumerate('LR'):
        for s in FR: P.seam(v, [(s, 1.37), (s+.02, 1.9), (s, 2.62 if s > 3.3 else 2.50)], pitch=.036)
        for s in AFT: P.seam(v, [(s, 1.10), (s, 2.72)], pitch=.036)
        for z, a, b in ((2.10, 1.72, 4.62), (1.60, 1.58, 9.2), (2.42, 1.78, 4.0), (1.86, 4.62, 8.7), (2.02, 9.6, 16.3), (1.42, 9.9, 15.4), (2.36, 13.3, 16.5), (1.72, 9.7, 13.3)): P.seam(v, [(s, z+(.012 if s > 13.4 and z < 1.5 else 0)*(s-13.4)*6) for s in np.arange(a, b, .4)]+[(b, z)], pitch=.040, both=r.random() < .6)
        D = [(2.16, 1.86, .62, .40, 0, 5), (3.02, 1.85, .56, .42, 0, 5), (2.98, 2.27, .52, .24, 0, 0), (3.72, 1.86, .52, .40, 0, 4), (4.36, 2.27, .38, .22, 0, 0), (4.36, 1.84, .36, .38, 0, 3), (5.02, 2.04, .52, .20, 0, 0), (5.76, 1.73, .42, .20, 0, 0), (6.48, 1.74, .60, .20, 0, 3), (7.30, 1.73, .62, .20, 0, 3), (8.14, 1.73, .56, .20, 0, 0), (6.48, 2.02, .56, .20, 0, 0), (7.32, 2.02, .56, .18, 0, 0), (10.34, 1.86, .56, .22, 0, 3), (11.17, 1.86, .62, .22, 0, 3), (12.06, 1.86, .62, .22, 0, 3), (12.90, 1.70, .58, .44, 0, 4), (13.70, 1.70, .56, .46, 0, 4), (14.50, 1.74, .54, .42, 0, 4), (15.28, 1.80, .54, .32, 0, 3), (14.5, 2.18, .6, .22, 0, 0), (15.3, 2.18, .6, .22, 0, 0), (13.7, 2.18, .56, .22, 0, 0), (10.3, 1.55, .52, .18, 0, 0), (11.2, 1.56, .6, .18, 0, 0), (12.1, 1.55, .6, .18, 0, 0)]
        for a, b, w, h, g, l in D: P.panel(v, (a+(.03 if k else 0), b), (w, h), .035, .044, latch=l)
        for _ in range(64):                                             # small covers, plugs, drains
            a, b = r.uniform(1.9, 16.2), r.uniform(1.48, 2.4); w = r.choice((.06, .08, .11, .15, .20)); h = w*r.choice((1, 1, .6)); P.panel(v, (a, b), (w, h), w*r.choice((.5, .18, .18)), .030); P.dot(v, a, b, w*.10, 'cav', 160) if r.random() < .3 else None
        for a, b, w in ((3.50, 1.64, .20), (3.27, 1.64, .20)): P.poly(v, [(a-w/2, b-.05), (a+w/2, b-.05), (a+w/2, b+.05), (a-w/2, b+.05)], 'col', (38, 40, 42)); [P.line(v, [(a-w/2+.012*j, b-.05), (a-w/2+.012*j, b+.05)], .004) for j in range(int(w/.012)+1)]                       # cooling grilles below the cockpit
        for s in np.arange(4.9, 8.6, .012): (P.line(v, [(s, 2.115), (s+.006, 2.115)], .012, 120)) if (s*10 % 7) < 2.4 else None         # perforated bleed strips
        # stencils
        T = lambda a, b, z_, t, c=INK, **kw: P.text(v, a, b, z_, t, c, **kw)
        P.poly(v, [(4.56, 2.655), (4.72, 2.655), (4.64, 2.515)], 'col', (150, 40, 34)); P.poly(v, [(4.578, 2.645), (4.702, 2.645), (4.64, 2.537)], 'col', (222, 220, 212)); T(4.64, 2.625, .012, 'DANGER', (150, 40, 34)); T(4.64, 2.604, .007, 'EJECTION\nSEAT', (150, 40, 34))
        T(4.12, 2.605, .046, ('LT C. HALE\nHAVOC', 'LT J. OKORO\nROOK')[k], (60, 66, 72)); T(5.95, 2.66, .0115, 'WARNING\nTHIS AIRCRAFT CONTAINS A CARTRIDGE\nACTUATED EMERGENCY ESCAPE SYSTEM\nEQUIPPED WITH EXPLOSIVE CHARGES\nSEE APPLICABLE MAINTENANCE MANUAL\nFOR COMPLETE INSTRUCTIONS')
        T(3.72, 2.30, .020, 'RESCUE', (150, 60, 40)); P.poly(v, [(3.62, 2.255), (3.80, 2.255), (3.80, 2.245), (3.84, 2.262), (3.80, 2.28), (3.80, 2.268), (3.62, 2.268)], 'col', (150, 60, 40)); T(14.98, 1.735, .050, 'F/A-18E'); T(14.98, 1.665, .065, '169085'); P.block(v, 13.70, 1.975, .085, 'USS RESOLUTE', INK); P.block(v, 13.72, 1.70, .36, 'NAVY', (82, 89, 97), w=.74, pen=.18); insignia(lambda p, c: P.poly(v, p, 'col', c), 4.97, 1.745, .215, (92, 99, 107), (160, 167, 172), (92, 99, 107)); T(6.35, 1.93, .018, 'GROUND HERE'); T(2.92, 1.725, .014, 'STATIC PORT\nKEEP CLEAN\nDO NOT PAINT'); T(5.35, 1.535, .016, 'JACK POINT'); T(3.05, 1.735, .013, 'BATTERY'); T(7.05, 1.665, .013, 'HYD FLUID\nMIL-PRF-83282'); T(12.05, 1.665, .013, 'ENGINE OIL\nMIL-PRF-23699'); T(10.35, 1.66, .013, 'FUEL VENT'); T(11.15, 1.47, .013, 'NO HOLD')
        for a, b in ((8.98, 2.02), (9.55, 1.42)): d = (.78, -.72); n = math.hypot(*d)
        P.poly(v, [(8.86, 2.12), (9.00, 2.12), (9.98, 1.20), (9.84, 1.20)], 'col', (112, 122, 130)); [T(a, b, .062, 'DANGER', (178, 184, 188), ang=-math.degrees(math.atan2(.92, .98)) if v == 'L' else math.degrees(math.atan2(.92, .98))) for a, b in ((9.13, 1.92), (9.68, 1.405))]
        for _ in range(46): T(r.uniform(2, 16), r.uniform(1.5, 2.4), r.choice((.008, .010, .012)), r.choice(('NO STEP', 'NO PUSH', 'LIFT HERE', '1/4 TURN', 'REMOVE\nSCREWS', 'ACCESS 14L', 'ACCESS 23R', 'CAUTION\nHOT SURFACE', 'DRAIN', 'PRESS TO\nOPEN', 'TORQUE\n25 IN-LB', 'SEE T.O.', 'EXT PWR\n115 V 400 HZ')))
        # soot and oil: engine bay joints, gear bays, cooling exits
        for a in AFT: [P.streak(v, a+r.uniform(-.02, .03), r.uniform(1.2, 2.3), r.uniform(.15, .75), r.uniform(.006, .022), r.uniform(30, 105), r.uniform(-.16, .02)) for _ in range(15)]
        for a in FR: [P.streak(v, a+.01, r.uniform(1.45, 2.4), r.uniform(.08, .4), r.uniform(.004, .014), r.uniform(20, 75), r.uniform(-.25, -.02)) for _ in range(10)]
        for a, b, w, h, g, l in D: [P.streak(v, a-w/2+r.random()*w, b-h/2+r.random()*.02, r.uniform(.05, .35), r.uniform(.004, .013), r.uniform(25, 95), r.uniform(-.9, -.05)) for _ in range(5)]
        [P.streak(v, 3.62, 1.60+.02*j, 1.1, .022, 90, -.05) for j in range(5)]; [P.streak(v, r.uniform(12.4, 14), r.uniform(1.3, 1.6), r.uniform(.5, 1.6), r.uniform(.01, .03), r.uniform(50, 130), r.uniform(.0, .12)) for _ in range(26)]
    # ---- top of the body
    for s in FR+AFT: P.seam('T', [(s, y) for y in np.linspace(-min(2.05, .55+max(0, s-4.2)*.5), min(2.05, .55+max(0, s-4.2)*.5), 9)], pitch=.038)
    for q in (1, -1):
        for y, a, b in ((.36, 6.9, 14.1), (.70, 9.3, 14.6), (.98, 7.4, 12.6), (1.42, 8.5, 13.2)): P.seam('T', [(s, q*y) for s in np.arange(a, b, .4)], pitch=.040, both=False)
        P.seam('T', [(1.78, q*.18), (3.30, q*.30)], pitch=.036)
        for a, b, w, h in ((7.35, .62, .62, .36), (8.2, .62, .60, .34), (8.2, 1.18, .56, .36), (9.0, 1.42, .40, .40), (10.35, 1.18, .60, .34), (11.2, 1.18, .60, .34), (12.05, 1.14, .60, .30), (10.35, .52, .56, .24), (11.2, .52, .56, .24), (13.7, .55, .52, .30), (14.5, .55, .52, .30), (15.3, .52, .5, .28), (2.25, .16, .38, .18), (2.95, .15, .5, .2)): P.panel('T', (a, q*b), (w, h), .035, .044)
        P.poly('T', [(11.85, q*.36), (12.42, q*.36), (12.42, q*.62), (11.85, q*.62)], 'col', (52, 55, 58)); P.panel('T', (12.135, q*.49), (.61, .30), .02, .04); [P.line('T', [(11.88+.055*j, q*.37), (11.88+.055*j, q*.61)], .018) for j in range(10)]             # cooling-air louvres in front of the fins
        [P.streak('T', 12.43, q*(.38+.03*j), r.uniform(.9, 2.2), .020, r.uniform(70, 150)) for j in range(9)]
        for a, b in ((8.9, 1.62), (6.5, 1.0), (7.6, .8), (10.0, 1.75)): P.text('T', a, q*b, .030, 'NO STEP', INK)
        for j in range(8): P.poly('T', [(7.70+.055*j, q*.72), (7.727+.055*j, q*.72), (7.747+.055*j, q*.80), (7.720+.055*j, q*.80)], 'col', (168, 60, 50) if j % 2 == 0 else (205, 205, 200))
        for _ in range(170): P.streak('T', r.uniform(5, 14.5), q*r.uniform(.1, 1.8), r.uniform(.08, .7), r.uniform(.006, .035), r.uniform(18, 85), r.uniform(-.05, .05))
        for _ in range(60): P.dot('T', r.uniform(5.2, 9.4), q*r.uniform(.75, 1.75), r.uniform(.010, .035), 'dirt', r.randint(15, 55))     # boots
    for _ in range(46): a, b = r.uniform(2, 15.5), r.uniform(-1.6, 1.6); w = r.choice((.07, .10, .14, .2)); P.panel('T', (a, b), (w, w*r.choice((1, .6))), w*r.choice((.5, .2)), .03)
    P.panel('T', (2.10, 0), (.62, .22), .05, .036); P.panel('T', (2.62, 0), (.34, .30), .03, .036); [P.line('T', [(2.52+.03*j, -.10), (2.52+.03*j, .10)], .010) for j in range(7)]; P.streak('T', 1.83, 0, .9, .05, 160); [P.streak('T', 1.80, r.uniform(-.05, .05), r.uniform(.4, 1.1), r.uniform(.02, .05), 80) for _ in range(6)]                 # gun: soot
    # ---- belly: doors, oil, hydraulic fluid
    for s in FR+AFT: P.seam('B', [(s, y) for y in np.linspace(-min(2.05, .5+max(0, s-4.4)*.5), min(2.05, .5+max(0, s-4.4)*.5), 9)], pitch=.038)
    for q in (1, -1):
        for y, a, b in ((.24, 6.9, 14.6), (.60, 9.6, 15.4), (1.05, 12.6, 15.0)): P.seam('B', [(s, q*y) for s in np.arange(a, b, .4)], pitch=.040)
        for a, b, w, h in ((3.0, .24, .5, .3), (3.8, .25, .5, .3), (7.4, .12, .6, .2), (8.3, .12, .6, .2), (12.9, .45, .6, .3), (13.7, .45, .6, .3), (14.5, .42, .6, .3), (12.9, .85, .5, .3), (13.7, .82, .5, .3)): P.panel('B', (a, q*b), (w, h), .035, .044, latch=3)
        for _ in range(210): P.streak('B', r.uniform(6, 15.5), q*r.uniform(0, 1.35), r.uniform(.2, 1.7), r.uniform(.008, .032), r.uniform(35, 135), r.uniform(-.03, .03))
        for a in (12.5, 12.55): [P.streak('B', a, q*r.uniform(.72, 1.2), r.uniform(1, 3), r.uniform(.015, .04), r.uniform(80, 160)) for _ in range(14)]
    # ---- wings
    for v in ('TL', 'TR', 'BL', 'BR'):
        q = 1 if v[1] == 'L' else -1; c = lambda y, f: (H.cut(H.WING if y < 4.6 else H.TIP, y)[2]+f*(H.cut(H.WING if y < 4.6 else H.TIP, y)[3]-H.cut(H.WING if y < 4.6 else H.TIP, y)[2]), q*y)
        for f in (.165, .27, .40, .53, .66, .745): P.seam(v, [c(y, f) for y in (2.05, 3.3, 4.55)], pitch=.040); P.seam(v, [c(y, f+.02) for y in (4.68, 5.5, 6.25)], pitch=.040)
        for y in np.arange(2.45, 6.3, .47):
            if abs(y-4.62) > .10: P.seam(v, [c(y, .165), c(y, .745)], pitch=.040, both=False); P.rivets(v, [c(y, .02), c(y, .145)], .032); P.rivets(v, [c(y, .79), c(y, .985)], .036)
        for y in (2.27, 3.40, 4.22): P.panel(v, c(y, .46), (.34, .15), .05, .035)
        for y0, y1, f in ((2.06, 4.58, .152), (4.67, 6.25, .180), (1.50, 4.58, .772), (4.67, 6.24, .762)): P.rivets(v, [c(max(y0, 2.03), f+.012), c(y1, f+.012)], .030, off=0)
        for _ in range(34): y = r.uniform(2.2, 6.2); w = r.choice((.07, .10, .14)); P.panel(v, c(y, r.uniform(.2, .72)), (w, w*r.choice((1, .6))), w*r.choice((.5, .2)), .03)
        for y in (2.5, 3.6, 5.2): P.text(v, *c(y, .85), .028, 'NO STEP', INK); P.text(v, *c(y, .08), .018, 'NO STEP', INK)
        for y in np.linspace(2.06, 6.28, 160): P.dot(v, c(y, 0)[0]+r.uniform(-.01, .014), q*y, r.uniform(.002, .010), 'bare', r.randint(60, 230)); P.streak(v, *c(y, r.uniform(0, .8)), r.uniform(.05, .8), r.uniform(.006, .03), r.uniform(18, 80))
        for y in (2.27, 3.40, 4.22): [P.streak(v, *c(y+r.uniform(-.06, .06), r.uniform(.3, .75)), r.uniform(.4, 1.3), r.uniform(.01, .03), r.uniform(60, 140)) for _ in range(8)]
        P.poly(v, [c(4.585, 0), c(4.6, 0), c(4.6, 1), c(4.585, 1)], 'dirt', 120); [P.streak(v, *c(4.62+r.uniform(-.05, .05), r.uniform(.05, .9)), r.uniform(.1, .5), .015, 110) for _ in range(30)]
    # ---- fins and tailplanes
    for v in ('fin+', 'fin-'):
        c = lambda y, f: (H.cut(H.FIN, y)[2]+f*(H.cut(H.FIN, y)[3]-H.cut(H.FIN, y)[2]), y)
        for f in (.10, .26, .42, .58, .70): P.seam(v, [c(0, f), c(2.33, f)], pitch=.038)
        for y in np.arange(.13, 2.3, .29): P.seam(v, [c(y, .02), c(y, .71)], pitch=.040, both=False); P.rivets(v, [c(y, .75), c(y, .985)], .034)
        P.seam(v, [c(1.86, 0), c(1.86, 1)], .008, .034); P.panel(v, c(1.0, .5), (.34, .30), .03, .036); P.panel(v, c(.42, .34), (.42, .24), .03, .036); P.panel(v, c(1.5, .3), (.26, .22), .03, .036)
        for y in np.linspace(0, 2.36, 110): P.dot(v, c(y, 0)[0]+r.uniform(-.008, .012), y, r.uniform(.002, .009), 'bare', r.randint(60, 230)); P.streak(v, *c(y, r.uniform(0, .9)), r.uniform(.08, .7), r.uniform(.006, .022), r.uniform(20, 80), r.uniform(-.12, .02))
        P.text(v, *c(.30, .82), .020, 'NO STEP', INK)
    for v in ('stab+', 'stab-'):
        c = lambda y, f: (H.cut(H.STAB, y)[2]+f*(H.cut(H.STAB, y)[3]-H.cut(H.STAB, y)[2]), y)
        for f in (.07, .93): P.seam(v, [c(y, f) for y in (1.0, 1.45, 1.9, 2.95, 3.42)], pitch=.036)
        for y in (1.45, 2.2, 2.95): P.seam(v, [c(y, .07), c(y, .93)], pitch=.040, both=False)
        P.panel(v, c(1.25, .5), (.7, .36), .06, .036); P.text(v, *c(2.0, .7), .030, 'NO STEP', INK)
        for y in np.linspace(1.0, 3.55, 130): P.dot(v, c(y, 0)[0]+r.uniform(-.008, .012), y, r.uniform(.002, .009), 'bare', r.randint(60, 230)); P.streak(v, *c(y, r.uniform(0, .9)), r.uniform(.08, .9), r.uniform(.008, .03), r.uniform(20, 90))
    # ---- drop tank
    for v in ('tank+', 'tank-'):
        for a in (.9, 1.9, 2.75, 3.6, 4.3): P.seam(v, [(10+a, -.40), (10+a, .40)], .005, .032)
        P.seam(v, [(10.4, 0), (15.2, 0)], .004, .05); P.panel(v, (12.75, .1), (.2, .12), .03, .03); P.text(v, 11.4, .1, .035, 'NO STEP', INK); P.text(v, 13.2, -.12, .018, 'JP-5 ONLY\nCAP 480 GAL', INK); [P.streak(v, r.uniform(10.3, 14.6), r.uniform(-.33, .33), r.uniform(.2, 1.4), r.uniform(.008, .03), r.uniform(30, 120)) for _ in range(70)]; patches(v, 30, 10.4, 15, -.3, .3, LIGHT)
    # ---- paint worn off to metal: extension edges, door corners, intake lips
    for v, q in (('L', 1), ('R', 1)):
        for s in np.linspace(4.2, 9.4, 240): P.dot(v, s, H.table(H.LEX, s)[1]+r.uniform(-.012, .012), r.uniform(.002, .008), 'bare', r.randint(50, 220))
        for t in np.linspace(0, 1, 120): P.dot(v, 8.70+.95*t+r.uniform(-.01, .03), 2.10-1.0*t, r.uniform(.002, .010), 'bare', r.randint(60, 230))
        for _ in range(420): a, b = r.choice(FR+AFT)+r.gauss(0, .02), r.uniform(1.4, 2.5); P.dot(v, a, b, r.uniform(.0015, .006), 'bare', r.randint(50, 220))
    for q in (1, -1):
        for s in np.linspace(4.2, 9.4, 240): P.dot('T', s, q*(H.table(H.LEX, s)[0]-abs(r.gauss(0, .010))), r.uniform(.002, .008), 'bare', r.randint(50, 220)); P.dot('B', s, q*(H.table(H.LEX, s)[0]-abs(r.gauss(0, .010))), r.uniform(.002, .008), 'bare', r.randint(50, 200))
    for v in 'TB': [P.dot(v, r.choice(FR+AFT)+r.gauss(0, .02), r.uniform(-1.8, 1.8), r.uniform(.0015, .006), 'bare', r.randint(50, 200)) for _ in range(420)]
    # ---- squadron colour: spine and fins, switched on per aircraft
    line = lambda s: float(np.interp(s, *P.S['line'])); S = np.linspace(1.76, 13.2, 80)
    for v in 'LR': P.poly(v, [(s, line(s)) for s in S]+[(13.2, 3.36), (1.76, 3.36)], 'acc', 255); P.line(v, [(s, line(s)-.0105) for s in S], .024, 128, 'acc')
    y = [H.side_at(s, line(s)) for s in S]; P.poly('T', [(s, b) for s, b in zip(S, y)]+[(s, -b) for s, b in zip(S[::-1], y[::-1])], 'acc', 255); [P.line('T', [(s, q*(b+.0105)) for s, b in zip(S, y)], .024, 128, 'acc') for q in (1, -1)]
    for v in ('fin+', 'fin-'): P.poly(v, [(12.0, -.25), (16.7, -.25), (16.7, 1.80), (12.0, 1.80)], 'acc', 255); P.line(v, [(12.0, 1.815), (16.7, 1.815)], .03, 128, 'acc')
    insignia(lambda p, c: P.poly('TL', [(11.70-b, 3.62+a) for a, b in p], 'col', c), 0, 0, .33, (96, 104, 112), (150, 158, 165), (96, 104, 112)); insignia(lambda p, c: P.poly('BR', [(11.70-b, -3.62+a) for a, b in p], 'col', c), 0, 0, .33, (100, 107, 114), (166, 172, 176), (100, 107, 114))
    P.save(*([out] if out else []))
if __name__ == '__main__': import time; t = time.time(); globals()[sys.argv[1]](*(sys.argv[2:3])); print(sys.argv[1], 'painted in %.0f s' % (time.time()-t))
