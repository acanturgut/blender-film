"""F/A-18E built from measured photographs (side view at 18.6 m, front view, planform). Local frame: x forward, y left, z up, z = 0 on the deck; s = metres aft of the nose tip.
Every surface carries a unique skin (7_textures/f18_*.png, painted by livery.py) laid out by skin.py."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, font; needs('blender')          # HERE: the project folder
import math, os, random, sys; 
import numpy as np
from mathutils import Vector, Matrix
import meshkit, skin as sk
from meshkit import Geo, circle, TAU
from aircraft import table, ring, seg, cut, span, lay, on_wing, chordpt, foil, hinge, missile, bomb, MFD, switches, display
from layout import DECAL, MARK
R = math.radians; X = FX = 10.0; AC = 'f18skin'; ss = meshkit.smooth
FIN_Z, FIN_Y, CANT = 2.50, .90, 20.                                     # where the left fin leaves the body
sk.layout('f18', 372, [[('L', -.05, 18.45, .98, 3.36)], [('R', -.05, 18.45, .98, 3.36)], [('T', -.05, 18.45, -2.14, 2.14)], [('B', -.05, 18.45, -2.14, 2.14)], [('TL', 8.7, 13.95, 2.0, 6.75), ('TR', 8.7, 13.95, -6.75, -2.0), ('BL', 8.7, 13.95, 2.0, 6.75), ('BR', 8.7, 13.95, -6.75, -2.0)],
                         [('fin+', 12.0, 16.7, -.25, 2.55), ('fin-', 12.0, 16.7, -.25, 2.55), ('stab+', 14.4, 18.5, .75, 3.7), ('stab-', 14.4, 18.5, .75, 3.7)], [('tank+', 9.98, 15.44, -.39, .39), ('tank-', 9.98, 15.44, -.39, .39)]], 8192)
sk.VIEWS['f18']['line'] = [1.76, 2.6, 4.0, 6.0, 8.0, 13.2], [2.34, 2.455, 2.50, 2.60, 2.68, 2.72]      # lower edge of the squadron colour: metres aft, height
def paint_uv(r, n, v, c):
    """the frames of windscreen and canopy take their paint from above as a whole: a change from top view to side view would run across them in teeth"""
    s = X-c[:, 0]; k = (s > 3.3) & (s < 6.66) & (c[:, 2] > 2.727+.098*(s-4.4)) & (np.abs(c[:, 1]) < .56); return sk.uv('f18', X, r, np.where(k[:, None], (0., 0., 1.), n), v, c)
meshkit.PROJ[AC] = paint_uv

# station, half width, height of the widest place, top, bottom, exponents above and below. Under the canopy the top is the line the sills lie on
FUS = [(0, .010, 1.640, 1.650, 1.630, 2, 2), (.03, .052, 1.641, 1.694, 1.588, 2, 2), (.12, .108, 1.645, 1.756, 1.536, 2, 2), (.30, .182, 1.660, 1.845, 1.482, 2, 2), (.60, .278, 1.690, 1.972, 1.428, 2, 2), (1.0, .370, 1.750, 2.122, 1.390, 2, 2), (1.5, .448, 1.815, 2.262, 1.374, 2, 2.02), (2.0, .500, 1.878, 2.390, 1.372, 2, 2.08), (2.5, .533, 1.930, 2.522, 1.386, 2, 2.15), (3.0, .552, 1.970, 2.642, 1.404, 2.0, 2.25),
       (3.36, .562, 1.995, 2.722, 1.418, 2.0, 2.35), (3.7, .570, 2.02, 2.815, 1.428, 2, 2.5), (4.1, .578, 2.04, 2.955, 1.438, 2, 2.6), (4.5, .586, 2.05, 3.125, 1.445, 2, 2.7), (5.0, .598, 2.07, 3.272, 1.450, 2, 2.9), (5.5, .610, 2.09, 3.330, 1.450, 2, 3), (6.0, .620, 2.11, 3.290, 1.448, 2, 3.1), (6.35, .628, 2.13, 3.222, 1.445, 2.02, 3.2), (6.64, .632, 2.14, 3.152, 1.442, 2.05, 3.3), (7.2, .640, 2.15, 3.130, 1.440, 2.1, 3.4), (8.0, .650, 2.16, 3.114, 1.435, 2.1, 3.6),
       (9.0, .662, 2.17, 3.087, 1.36, 2.1, 4), (9.7, .668, 2.17, 3.066, 1.20, 2.1, 5), (11, .670, 2.17, 3.010, 1.165, 2.1, 6), (12.4, .660, 2.17, 2.930, 1.160, 2.1, 6), (13.4, .640, 2.16, 2.850, 1.180, 2.1, 5), (14.2, .610, 2.13, 2.760, 1.290, 2.1, 4), (15.0, .560, 2.09, 2.640, 1.480, 2.1, 3.4), (15.8, .44, 2.04, 2.480, 1.660, 2.1, 3), (16.4, .24, 2.05, 2.330, 1.770, 2.2, 3), (16.74, .03, 2.06, 2.20, 1.90, 2.4, 3)]
# engine trunk: station, centre y, half width, centre z, half height, lean (metres outward per metre up), exponent, how much of the raked intake plane is left
NAC = [(8.90, .984, .334, 1.640, .472, .247, 11, 1.), (9.16, .980, .350, 1.642, .486, .243, 9, .93), (9.6, .968, .382, 1.650, .498, .232, 7.5, .72), (10.2, .945, .420, 1.660, .512, .215, 6.4, .38), (11.0, .915, .452, 1.690, .540, .185, 5.4, .08), (11.8, .870, .492, 1.730, .572, .145, 4.6, 0), (12.6, .812, .534, 1.790, .606, .10, 4., 0), (13.4, .738, .566, 1.862, .636, .055, 3.4, 0), (14.2, .655, .582, 1.945, .642, .02, 2.9, 0), (15.0, .575, .566, 2.025, .606, 0, 2.5, 0), (15.8, .512, .524, 2.088, .546, 0, 2.2, 0), (16.40, .474, .478, 2.122, .486, 0, 2.05, 0), (16.64, .455, .455, 2.135, .457, 0, 2, 0)]
rake = lambda y, z: .594*(y-.95)-1.056*(z-1.64)                         # the intake lip lies in one plane, swept in both views
# duct behind the lip, turning inboard and up to the engine: station, how far it has turned upright, then like a trunk section
DUCT = [(9.3, .0, .974, 1.650, .331, .443, 8.), (9.65, .3, .965, 1.755, .350, .385, 7.), (10.0, .6, .93, 1.845, .36, .335, 5.5), (10.8, .95, .845, 1.89, .355, .360, 4.), (11.6, 1., .72, 1.96, .37, .37, 3.), (12.4, 1., .60, 1.99, .375, .38, 2.3)]
def duct_wall(s, z):
    """half width the body may have at station s and height z without showing inside the duct"""
    q = max(-1., min(1., (z-1.64)/.456)); y = .984-.318*(1-abs(q)**11)**(1/11)+.247*(z-1.64); S, Y = [8.92+rake(y, z)], [y]          # the lip itself
    for s0, f, yc, zc, w, h, e in DUCT: q = max(-1., min(1., (z-zc)/h)); sn = math.copysign(abs(q)**(e/2), q); c = math.sqrt(max(0., 1-sn*sn)); S.append(s0+(1-f)*(1-ss(8.9, 10.4, s0))*rake(yc-w*c, zc+h*sn)); Y.append(yc-w*c**(2/e)+.247*(1-f)*h*q)
    return float(np.interp(s, S, Y, left=9.))-.012
# leading-edge extension: station, edge y, edge z, root height on the body, height of the lower side at the body
LEX = [(3.98, .548, 2.385, 2.402, 2.372), (4.17, .600, 2.372, 2.420, 2.350), (4.32, .625, 2.368, 2.440, 2.330), (4.63, .690, 2.360, 2.475, 2.300), (5.01, .815, 2.346, 2.512, 2.265), (5.39, .985, 2.330, 2.540, 2.232), (5.77, 1.150, 2.314, 2.562, 2.205), (6.16, 1.302, 2.298, 2.580, 2.180), (6.54, 1.440, 2.282, 2.592, 2.160), (6.92, 1.570, 2.266, 2.602, 2.143), (7.30, 1.682, 2.250, 2.608, 2.130), (7.69, 1.785, 2.234, 2.612, 2.120), (8.07, 1.868, 2.220, 2.614, 2.112), (8.45, 1.935, 2.206, 2.614, 2.106), (8.84, 1.985, 2.194, 2.612, 2.100), (9.22, 2.018, 2.184, 2.608, 2.096), (9.44, 2.030, 2.178, 2.604, 2.094)]
# wing: y, z of the chord plane, leading edge s, trailing edge s, thickness (doubled: that is how seg() counts)
WING = [(.95, 2.300, 8.86, 13.79, .47), (2.03, 2.262, 9.44, 13.725, .41), (2.07, 2.2604, 9.4616, 13.7225, .4072), (3.3, 2.210, 10.127, 13.645, .32), (4.60, 2.158, 10.83, 13.565, .25)]
TIP = [(4.604, 2.158, 10.597, 13.5654, .25), (4.655, 2.156, 10.625, 13.562, .25), (5.5, 2.122, 11.085, 13.505, .20), (6.30, 2.090, 11.52, 13.455, .15)]
FOLD = 4.628; ZF = 2.215                                                # fold axis: y and height
FIN = [(-.12, 0, 12.62, 15.80, .24), (.30, 0, 13.02, 15.825, .21), (1.4, 0, 13.90, 15.945, .155), (2.38, 0, 14.72, 16.045, .095)]
STAB = [(.98, 0, 14.62, 17.22, .20), (1.45, 0, 14.70, 17.50, .20), (1.90, 0, 14.985, 17.74, .17), (2.95, 0, 16.34, 18.31, .10), (3.42, 0, 16.95, 18.02, .06), (3.60, 0, 17.18, 17.90, .035)]; HS, HZ = 15.95, 2.06
# canopy: station, half width at the foot of the glass, top of the glass, angle at which the section meets the body (below the widest point in the middle, flat at both tips)
CAN = [(3.355, 0, 2.7245, 25), (3.42, .135, 2.768, 20), (3.55, .215, 2.842, 12), (3.75, .285, 2.940, 3), (4.0, .345, 3.054, -6), (4.34, .412, 3.204, -15), (4.6, .439, 3.285, -16), (5.0, .448, 3.336, -16), (5.4, .438, 3.318, -14), (5.75, .408, 3.278, -6), (6.05, .348, 3.240, 10), (6.3, .262, 3.2095, 28), (6.45, .170, 3.191, 40), (6.53, 0, 3.181, 45)]
SEAM, LEAN, GAP = 4.332, .050, .008                                      # joint between windscreen bow and canopy: station at the top, how much further aft it is at the foot, width
def section(row, n):
    s, *q = row; return [(X-s, y, z) for _, y, z in ring(0, *q[:6], n=n)]
def trunk(s, n=40, grow=0.):
    yc, w, zc, h, k, e, f = table(NAC, s); out = []
    for i in range(n):
        a = TAU*(i+.5)/n; c, q = math.cos(a), math.sin(a); z = zc+(h+grow)*math.copysign(abs(q)**(2/e), q); y = yc+(w+grow)*math.copysign(abs(c)**(2/e), c)+k*(z-zc); out.append((X-s-f*rake(y, z), y, z))
    return out
def top_at(s, y): w, zm, zt, zb, nt, nb = table(FUS, s); return zm+(zt-zm)*max(0., 1-(abs(y)/w)**nt)**(1/nt)
def side_at(s, z): w, zm, zt, zb, nt, nb = table(FUS, s); n, h = (nt, zt-zm) if z >= zm else (nb, zm-zb); return w*max(0., 1-min(1., abs(z-zm)/h)**n)**(1/n)
V_ = lambda s, y, z: (X-s, y, z)
def bez(a, b, c, t): return tuple((1-t)**2*p+2*t*(1-t)*q+t*t*r for p, q, r in zip(a, b, c))
def lex_top(s, m=15):
    """(y, z) across the upper side, from the body to the edge: a fillet out of the fuselage, a gently bowed plate, a drooped edge"""
    ye, ze, z0, zl = table(LEX, min(s, 9.44)); w = ss(4.0, 5.6, s); f = .02+.20*w; za = min(z0+f, table(FUS, s)[2]-.02); ya = side_at(s, za); y0 = side_at(s, z0); span_ = ye-y0; g = min(.22*w+.01, .4*span_)
    th = .001+.011*ss(3.98, 4.5, s); plate = lambda t: (y0+t*span_, z0+(ze+th-z0)*(.30*t+.70*t**2.3)); e = g/max(span_, 1e-6); P = [bez((ya, za), (y0-.004, z0+.02*w), plate(e), i/5) for i in range(5)]+[plate(e+(1-e)*(i/(m-6))**.92) for i in range(m-5)]; return P
def lex_low(s, m=9):
    ye, ze, z0, zl = table(LEX, min(s, 9.44)); y0 = side_at(s, zl)-.012; th = .001+.011*ss(3.98, 4.5, s); return [(ye+(y0-ye)*t, ze-th+(zl-ze+th)*(1-(1-t)**2.4)) for t in [(i/(m-1))**1.25 for i in range(m)]]

def under(s, y): w, zm, zt, zb, nt, nb = table(FUS, s); return zm-(zm-zb)*max(0., 1-(abs(y)/w)**nb)**(1/nb)
def drop(g, f0, v0, n, st, inside):
    """take the quads of a loft out again where inside(station, first column, last column) holds"""
    for i in range(len(g.f)-1, f0-1, -1):
        if len(g.f[i]) == 4:
            j = [v-v0 for v in g.f[i]]; c = [v % n for v in j]
            if max(c)-min(c) == 1 and inside(sum(st[v//n] for v in j)/4, min(c), max(c)):
                del g.f[i], g.m[i], g.p[i]
                if g.r is not None: del g.w[i]
WELL = 4.32, 6.80, .225                                                  # nose-wheel bay: from, to, half width
MWEL = 10.10, 12.46                                                      # main-wheel bays: from, to
def airframe(g, fine, gear=True):
    """nose, body, extensions, trunks and intakes, wheel bays"""
    E1 = S1+.045; n = 72 if fine else 40; st = sorted({r[0] for r in FUS} | {.012, .06, .2, .45, *WELL[:2], 8.9, 9.1, 9.2, 9.5} | set(np.arange(.75, 16.7, .22 if fine else .45).round(3)) | {r[0] for r in CAN} | {3.365, 3.385, 6.55, 6.565, E1} | set(np.arange(3.0, 7.4, .07 if fine else .16).round(3)), reverse=True); rows = []; q, q3 = n//4, 3*n//4; k, k3 = n//8, n//10
    for s in st:                                                        # ring points follow the sill line above and the bay edge below
        r = section((s, *table(FUS, s)), n)
        if 3.02 <= s <= 7.38:                                           # eased in and out before and behind the opening
            h = opening(s); e = 1-ss(3.02, S0, s) if s < S0 else ss(E1, 7.38, s)
            for i in range(q-k, q+k+1): y = (q-i)/k*h*(1-e)+r[i][1]*e; r[i] = (X-s, y, top_at(s, y))
        if WELL[0] <= s <= WELL[1]:
            for i in range(q3-k3, q3+k3+1): y = (i-q3)/k3*WELL[2]; r[i] = (X-s, y, under(s, y))
        if 8.3 < s < 9.9: r = [(x, math.copysign(min(abs(y), duct_wall(s, z)), y), z) for x, y, z in r]
        rows.append(r)
    f0, v0 = len(g.f), len(g.v); g.loft(rows, AC, True, True)
    for i in range(len(g.f)-1, f0-1, -1):                               # nothing of the body may show inside the engine trunks
        c = [sum(g.v[j][k_] for j in g.f[i])/len(g.f[i]) for k_ in range(3)]; s = X-c[0]
        if s > 9.4: yc, w, zc, h, k_, e, f = table(NAC, s); d = abs((abs(c[1])-yc-k_*(c[2]-zc))/w)**e+abs((c[2]-zc)/h)**e
        if s > 9.4 and d < .86 or 9.6 < s < 12.6 and abs(c[1]) > .35 and 1.4 < c[2] < 2.5: del g.f[i], g.m[i], g.p[i], g.w[i]
    drop(g, f0, v0, n, st, lambda s, a, b: S0 < s < E1 and q-k <= a and b <= q+k or gear and WELL[0] < s < WELL[1] and q3-k3 <= a and b <= q3+k3)
    if gear:
        S = [s for s in st if WELL[0] <= s <= WELL[1]]; h = WELL[2]; top = 1.80; g.grid([[(X-s, y, z if z else under(s, y)) for y, z in ((-h, 0), (-h, 1.62), (-h+.02, top), (h-.02, top), (h, 1.62), (h, 0))] for s in S], 'jetwhite', flip=True); [g.add([V_(s, -h, 1.43), V_(s, h, 1.43), V_(s, h, top), V_(s, -h, top)], [(0, 1, 2, 3)], 'jetwhite') for s in WELL[:2]]
        for s in np.arange(WELL[0]+.22, WELL[1], .24): [g.box(X-s-.008, X-s+.008, *sorted((q_*h, q_*(h-.035))), 1.47, top, 'jetwhite') for q_ in (1, -1)]; g.box(X-s-.008, X-s+.008, -h, h, top-.04, top, 'jetwhite')
        for y, z, r, m in ((.19, 1.70, .011, 'fitting'), (.19, 1.655, .008, 'rubber'), (-.19, 1.68, .012, 'rubber'), (-.19, 1.62, .008, 'fitting'), (.10, 1.765, .010, 'rubber')): g.tube([V_(s, y+.006*math.sin(s*7+z*30), z) for s in np.arange(WELL[0]+.02, WELL[1]-.02, .15)], r, 6, m)
    for sg in (1, -1):
        with g.at(sc=(1, sg, 1)):
            # extension beside the cockpit and the wing root behind it
            S_ = [float(a) for a in [3.98, 4.07, *np.arange(4.17, 9.44, .13 if fine else .26)]]+[9.44]; T_ = [lex_top(s) for s in S_]; L_ = [[(y, z+.05*ss(8.55, 9.05, s)*ss(1.46, 1.38, y)) for y, z in lex_low(s)] for s in S_]; end = sorted(L_[-1])
            g.grid([[(X-s, y, z) for y, z in t+l] for s, t, l in zip(S_, T_, L_)], AC, flip=True)
            S_ = [9.44, 9.8, 10.3, 10.9, 11.6, 12.4, 13.1, 13.7, 14.2, 14.7]; O_ = [2.03, 2.03, 2.0, 1.95, 1.86, 1.74, 1.62, 1.50, 1.42, 1.32]; Z_ = [2.176, 2.22, 2.26, 2.29, 2.29, 2.27, 2.23, 2.17, 2.12, 2.06]; H_ = [2.604, 2.60, 2.594, 2.582, 2.565, 2.54, 2.50, 2.45, 2.39, 2.30]                      # upper deck between spine and wing, narrowing to the shelf in front of the tailplane
            def deck(s, ye, ze, z0, m=15): za = min(z0+.22, table(FUS, s)[2]-.02); ya, y0 = side_at(s, za), side_at(s, z0); g_ = .20; pl = lambda t: (y0+t*(ye-y0), z0+(ze-z0)*(.30*t+.70*t**(2.3+1.2*ss(9.44, 11, s)))); return [bez((ya, za), (y0-.004, z0+.02), pl(g_), i/5) for i in range(5)]+[pl(g_+(1-g_)*(i/(m-6))**.92) for i in range(m-5)]
            g.grid([[(X-s, y, z) for y, z in deck(s, a, b, c)]+[(lambda y, u: (X-s, y, (b-.012-.10*(i/8)**.6)*u+(1-u)*float(np.interp(y, *zip(*end)))))(a+(trunk_y(s, 2.08)-.03-a)*i/8, ss(9.44, 10.3, s)) for i in range(9)] for s, a, b, c in zip(S_, O_, Z_, H_)], AC, flip=True)
            # trunk with a sharp-edged intake: outer skin, lip, duct that turns inboard and up to the engine
            m = 48 if fine else 32; Q = sorted({r[0] for r in NAC} | set(MWEL) | set(np.arange(9.3, 16.6, .4 if fine else .9).round(2))); T = [trunk(s, m) for s in Q]; f0, v0 = len(g.f), len(g.v); g.loft(T, AC, False, False); g.f[f0:] = [f[::-1] for f in g.f[f0:]]; i0, i1 = round(.742*m-.5), round(.868*m-.5); drop(g, f0, v0, m, Q, lambda s, a, b: 9.3 < s < 12.6 and .16*m < a and b < .5*m+.5 or 10.4 < s < 12.6 and .5*m-.5 < a and b < .58*m)
            if gear:
                drop(g, f0, v0, m, Q, lambda s, a, b: MWEL[0] < s < MWEL[1] and i0 <= a and b <= i1); W_ = [[a_ := t[i0], (a_[0], a_[1], 1.40), (a_[0], a_[1]+.05, 1.50), (a_[0], t[i1][1]-.10, 1.50), (a_[0], t[i1][1]-.05, 1.40), t[i1]] for s, t in zip(Q, T) if MWEL[0] <= s <= MWEL[1]]; g.grid(W_, 'jetwhite', flip=True); [g.add(w, [tuple(range(6))], 'jetwhite') for w in (W_[0], W_[-1])]
                for w in W_[1:-1]: g.box(w[0][0]-.01, w[0][0]+.01, w[1][1], w[4][1], 1.46, 1.50, 'jetwhite'); g.box(w[0][0]-.01, w[0][0]+.01, w[1][1], w[1][1]+.04, 1.20, 1.50, 'jetwhite')
                for y, z, r_, m_ in ((.80, 1.43, .014, 'fitting'), (.84, 1.41, .010, 'rubber'), (.92, 1.44, .012, 'rubber'), (1.02, 1.44, .012, 'fitting')): g.tube([V_(s, y+.01*math.sin(s*6+y*20), z) for s in np.arange(MWEL[0]+.03, MWEL[1]-.03, .18)], r_, 6, m_)
            a, b = trunk(8.90, m), trunk(8.90, m, -.016); b = [(p[0]-.02, p[1], p[2]) for p in b]; mid = [((p[0]+q_[0])/2+.012, (p[1]+q_[1])/2, (p[2]+q_[2])/2) for p, q_ in zip(a, b)]; g.loft([b, mid, a], AC, False, False)
            duct = [b]
            for s, f, yc, zc, w, h, e in DUCT: duct.append([(X-s-(1-f)*(1-ss(8.9, 10.4, s))*rake(yc+w*math.cos(t), zc+h*math.sin(t)), yc+w*math.copysign(abs(math.cos(t))**(2/e), math.cos(t))+.247*(1-f)*h*math.copysign(abs(math.sin(t))**(2/e), math.sin(t)), zc+h*math.copysign(abs(math.sin(t))**(2/e), math.sin(t))) for t in [TAU*(i+.5)/m for i in range(m)]])
            g.loft(duct[::-1], 'intake', False, False)
            with g.at((X-12.38, .60, 1.99), ry=math.pi/2): g.add(circle(.40, 24, -.05), [tuple(range(24))], 'dark'); g.lathe([(.11, -.02), (.09, .12), (.03, .22), (0, .23)], 16, 'steel', False); [g.add([(.10*math.cos(t), .10*math.sin(t), 0), (.38*math.cos(t+.10), .38*math.sin(t+.10), .05), (.38*math.cos(t+.24), .38*math.sin(t+.24), -.02), (.10*math.cos(t+.2), .10*math.sin(t+.2), -.04)], [(0, 1, 2, 3)], 'steel') for t in [TAU*i/21 for i in range(21)]]

# ------------------------------------------------------------------ canopy and cockpit
def spline(x, y):
    """curve through points without a break in its curvature: in glass such a break shows as a bent reflection"""
    x, y = np.array(x, float), np.array(y, float); n, h = len(x), np.diff(x); A, b = np.eye(n), np.zeros(n)
    for i in range(1, n-1): A[i, i-1:i+2] = h[i-1], 2*(h[i-1]+h[i]), h[i]; b[i] = 6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
    m = np.linalg.solve(A, b)
    def f(q): i = np.clip(np.searchsorted(x, q, 'right')-1, 0, n-2); a, c, e = x[i+1]-q, q-x[i], h[i]; return (m[i]*a**3+m[i+1]*c**3)/(6*e)+(y[i]/e-m[i]*e/6)*a+(y[i+1]/e-m[i+1]*e/6)*c
    return f
_s, _w, _t, _a = np.array(CAN, float).T; S0, S1 = _s[0], _s[-1]; Z_ = spline(_s, [top_at(s, w)+.004 for s, w in zip(_s, _w)]); W2, T_, A_ = spline(_s, _w**2), spline(_s, _t), spline(_s, np.radians(_a))          # the square of the width: that makes both tips round
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0., 1.)); seam = lambda t: SEAM+LEAN*(1-np.sin(t))/1.21
def foot(s): return np.sqrt(np.maximum(0., W2(np.clip(s, S0, S1))))      # half width of the glass where it stands on the body
def shell(s):
    """section of the glass at station s: half axes, height of the centre, angle of the foot"""
    s = np.clip(s, S0, S1); a = A_(s); h = np.maximum(1e-4, T_(s)-Z_(s))/(1-np.sin(a)); return foot(s)/np.cos(a), h, T_(s)-h, a
def glass(s, t, k=0.):
    """points of the glass at station s, angle t round the section (0 left, 90 degrees top), k metres above it"""
    w, h, z, _ = shell(s); return np.stack(np.broadcast_arrays(X-s, np.maximum(w+k, .2*w)*np.cos(t), z+(h+k)*np.sin(t)), -1)
def opening(s): return max(.02, float(foot(s-.045*ss(5.9, 6.3, s)))+.003)          # half width of the hole in the body: a little larger than the glass and hidden under its frame
def on_skin(s, y, k=0.):
    """points on the body, k above it, and the normals there"""
    e = 2e-3; N = np.array([((top_at(a+e, b)-top_at(a-e, b))/(2*e), (top_at(a, b-e)-top_at(a, b+e))/(2*e), 1) for a, b in zip(s, y)]); return np.array([(X-a, b, top_at(a, b)+k) for a, b in zip(s, y)]), N/np.linalg.norm(N, axis=1)[:, None]
def beside(C, N):
    """directions on the body at right angles to a line C that runs round the glass, pointing away from the glass"""
    D = np.cross(np.gradient(C, axis=0), N); D /= np.linalg.norm(D, axis=1)[:, None]; return D*np.sign((D[:, 1]*C[:, 1]).sum())
def studs(g, P, N, step=.054, r=.0040):
    """row of countersunk screws at an even pitch along the line P with normals N: painted heads with a cross recess in a fine dark ring"""
    L = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); n = max(1, round(L[-1]/step)); q = (np.arange(n)+.5)/n*L[-1]
    for i, (p, v) in enumerate(zip(*(np.stack([np.interp(q, L, c) for c in A.T], 1) for A in (P, N)))):
        with g.at(M=Matrix.Translation(p) @ Vector(v).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(2.4*i, 4, 'Z')): g.loft([circle(r+.0006, 12, .0001), circle(r, 12, .0001)], 'dark', False, False); g.add(circle(r, 12, .0002), [tuple(range(12))], AC); [g.add([(-a, -b, .0003), (a, -b, .0003), (a, b, .0003), (-a, b, .0003)], [(0, 1, 2, 3)], 'dark') for a, b in ((.0021, .0004), (.0004, .0021))]

def pane(e, hw, hf, r, n, step):
    """painted frame round a pane, e = 1 canopy, -1 windscreen: hw and hf wide along hoop and foot, the glass rounded in the corners with radius r.
    -> loop(d, k, f): closed line of points from the top of the hoop down its left side to the tip and back, d metres in from the edge of the frame, k above the glass; f < 1 runs across the frame, out to the joint and the foot (f = 0).
    Then the index of the outer corner, the index of the tip, and for every point of the left half 1 on the hoop to 0 on the foot"""
    b = seam(A_(SEAM+LEAN))+e*GAP/2; c0, c1 = hw+r, hf+r; tip = S1 if e > 0 else S0
    def up(s, h): w, H, _, a = shell(s); return a+h/np.hypot(w*np.sin(a), H*np.cos(a))          # angle h metres up from the foot
    s = b+e*c0+(tip-b-e*c0)*(1-(1-np.linspace(0, 1, 3000))**2); y = foot(s); L = np.append(0, np.cumsum(np.hypot(np.diff(s), np.diff(y)))); q = np.linspace(0, L[-1], round(L[-1]/step)+1)[1:]; S, u, v = (np.interp(q, L, c) for c in (s, np.gradient(s, L), np.gradient(y, L))); u[-1], v[-1] = 0, -1
    T = np.linspace(math.pi/2, float(up(b+e*c0, c1)), 4*n+1)[:-1]; F = np.sort(np.append(np.linspace(0, math.pi/2, n), math.atan2(c1, c0))); flat = sm(5.6, 6.1, S) if e > 0 else 1-sm(3.5, 3.9, S); H = hf*(1-.45*sm(5.4, 6.4, S))
    def inner(d):
        dh, dc, d = np.split(np.broadcast_to(d, len(T)+len(F)+len(S)), [len(T), len(T)+len(F)]); D = c0-(r-dc)*np.cos(F); t = up(b+e*D, c1-(r-dc)*np.sin(F))
        w, h, _, a = shell(S); c = (H+d)/np.hypot(1, h/np.maximum(w, .02)/np.tan(np.maximum(a, .02))); s1 = np.clip(S+c*e*v, S0, S1); t1 = np.arccos(np.clip((foot(S)-c*e*u)/np.maximum(shell(s1)[0], 1e-5), -1, 1))          # near the flat tips the frame is laid out in plan, elsewhere up the side of the glass
        return np.concatenate([seam(T)+e*(GAP/2+hw+dh), seam(t)+e*(GAP/2+D), S+(s1-S)*flat]), np.concatenate([T, t, up(S, H+d)*(1-flat)+t1*flat])
    k = np.tan(np.minimum(F, 1.57)); low = k > c1/c0+1e-9; D = np.where(low, c0-c1/np.maximum(k, 1e-9), 0.); t = up(b+e*D, np.where(low, 0., np.maximum(0., c1-c0*k))); out = np.concatenate([seam(T)+e*GAP/2, seam(t)+e*(GAP/2+D), S]), np.concatenate([T, t, A_(S)])
    def loop(d=0., k=0., f=1.): s, t = (o+(i-o)*f for o, i in zip(out, inner(d))); return glass(np.append(s, s[-2:0:-1]), np.append(t, math.pi-t[-2:0:-1]), k)
    return loop, len(T)+int(np.argmin(np.abs(F-math.atan2(c1, c0)))), len(out[0])-1, np.concatenate([T*0+1, 1-sm(0, math.pi/2, F), S*0])
def framed(g, e, hw, hf, r, fine, deep):
    """one pane with its painted frame, sealant bead, the cut edge of the thick glass and the dark structure behind"""
    loop, i, m, c = pane(e, hw, hf, r, 14 if fine else 5, .0125 if fine else .09); n = 96 if fine else 36; rows = []
    g.loft([loop(k=k, f=f) for f, k in ((0, -.010), (0, .0010), (.05, .0030), (.5, .0032), (.84, .0032))]+[loop(-.0022, .0030), loop(-.0002, .0010)], AC, False, False); g.loft([loop(-.0014, .0021), loop(.0030, .0017), loop(.0064, .0004)], 'sealant', False, False)
    if fine: g.loft([loop(.0058, -.0008), loop(.0085, -.0040), loop(.0110, -.0165)], 'glassedge', False, False)
    else: g.loft([loop(.0064, .0004), loop(.0110, -.0166)], 'sealant', False, False)          # game version: closes the frame, or an engine shows a slit in it through the glass
    g.loft([loop(d+deep*w*c, k) for d, w, k in ((.0110, 0, -.0166), (.0125, 1, -.021), (.012, 1.15, -.028), (.010, 1.1, -.048), (-.010, 0, -.052))]+[loop(k=-.034, f=0), loop(k=-.010, f=0)], 'sealant', False, False)
    for l in 1-(1-np.linspace(0, 1, (60 if e > 0 else 36) if fine else 18))**1.5:          # the glass itself, from under the hoop to the tip
        s = SEAM+((S1 if e > 0 else S0)-SEAM)*l+np.zeros(n+1)
        for _ in range(3): a = A_(s); t = a+(math.pi-2*a)*np.linspace(0, 1, n+1); s = seam(t)+e*(GAP/2+.008); s = s+((S1-.003 if e > 0 else S0+.003)-s)*l
        rows.append(glass(s, t))
    g.grid(rows, 'canopy'); return loop, i, m
def split(O):
    """where the painted part of the canopy ends on the body: from the outer corner O[0] of the hoop slanting down, a straight line aft, an eased corner, a raked end across the spine. O = foot of the glass from corner to corner; -> the points facing O's points, normals of the body, directions away from the glass"""
    h = len(O)//2; s, y = X-O[:h+1, 0], O[:h+1, 1]; side = lambda q: side_at(q, 2.726+.098*(q-4.4)); P = np.array([(s[0], y[0])]+[(q, side(q)) for q in np.linspace(s[0]+.05, 6.38, 160)]+[(6.66-.28*q**1.5, side(6.38)*q) for q in np.linspace(1, 0, 60)[1:]])
    run = lambda P: np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); a = run(P); P = np.stack([np.interp(np.arange(0, a[-1], .005), a, c) for c in P.T], 1); P = np.concatenate([2*P[0]-P[6:0:-1], P, P[:-7:-1]*(1, -1)]); P = np.vstack([np.stack([np.convolve(c, np.ones(13)/13, 'valid') for c in P.T], 1), (6.66, 0)])
    a, f = run(P), run(np.stack([s, y], 1)); k = int(np.argmax(s > 6.0)); q = np.interp(s, P[:, 0], a); q[k:] = q[k-1]+(a[-1]-q[k-1])*(f[k:]-f[k-1])/(f[-1]-f[k-1]); s, y = (np.interp(q, a, c) for c in P.T)          # straight across the frame, fanning out round the tip
    C, N = on_skin(np.append(s, s[-2::-1]), np.append(y, -y[-2::-1])); return C, N, beside(C, N)
def canopy_(g, ang, fine):
    """windscreen with its bow, one seal, and the hinged part: glass, front hoop and sill in a single painted frame that closes behind the glass"""
    # the long straight pieces of the game version would dip under the curved skin, so its seams lie 7 mm higher
    at = lambda P, k: on_skin(X-P[:, 0], P[:, 1], k+.007*(k > 0 and not fine))[0]; loop, i, m = framed(g, -1, .072, .014, .018, fine, 0.); E = loop(k=.0010, f=0)[i:2*m-i+1]; W, N = on_skin(X-E[:, 0], E[:, 1]); B = beside(W, N)
    a = A_(SEAM+LEAN); t = np.linspace(a-.03, math.pi-a+.03, 97 if fine else 41); g.grid([glass(seam(t)+d, t, k) for d, k in ((-GAP/2-.002, -.009), (-.0024, -.0062), (0, -.0050), (.0024, -.0062), (GAP/2+.002, -.009))], 'sealant')          # the one seal between bow and canopy
    row = lambda P, k, step=.054: studs(g, *on_skin(X-P[:, 0], P[:, 1], k), step)
    if fine: P, C, U = (np.concatenate([q[4-i:], q[:i-3]]) for q in (loop(k=.0032, f=.84), loop(k=.0032, f=.6), loop(k=.02, f=.84))); N = np.cross(np.gradient(P, axis=0), C-P); studs(g, P, N*np.sign((N*(U-P)).sum(1))[:, None])
    with hinge(g, 'canopy', (X-6.62, 0, 3.12), (X-6.62, 1, 3.12), -abs(ang)):
        loop, i, m = framed(g, 1, .033, .024, .045, fine, .028); O = loop(k=.0010, f=0)[i:2*m-i+1]; C, N, D = split(O); z = np.array([p[2]-top_at(X-p[0], p[1]) for p in O])-.0016; rows = [O]; u = C-O; w = np.linalg.norm(u, axis=1)
        a, b = np.minimum(.42, .024/np.maximum(w, .001)), np.maximum(.58, 1-.014/np.maximum(w, .001)); V = [a*.25, a*.5, a*.75, a, *(a+(b-a)*q for q in (.17, .33, .5, .67, .83)), b]          # the two screw rows, 24 mm from the glass and 14 mm from the edge, lie on lines of the mesh
        for v in V: rows.append(at(O+u*v[:, None], .0016)+np.outer(z*np.maximum(0, 1-v*np.maximum(1, w/.018))**2, (0, 0, 1)))
        F = D*np.minimum(1, w/.03)[:, None]; g.grid(rows+[at(C-F*.0050, .0016), at(C-F*.0026, .0014), at(C-F*.0014, .0008), at(C-F*.0014, -.004)], AC)
        if fine:
            for v, q in ((a, .05), (b, .085)): k = np.nonzero(w > q)[0]; row((O+u*v[:, None])[k[0]:k[-1]+1], .0016)
            for q in np.nonzero(w > .115)[0][6::16]: row(O[q]+np.outer(np.linspace(a[q]+.034/w[q], b[q]-.034/w[q], 9), u[q]), .0016, .05)
        for q in (1, -1): g.tube([glass(s, R(a), k)*(1, q, 1) for s, a, k in ((4.420, 40, -.040), (4.468, 40, -.049), (4.492, 37, -.055), (4.495, 30, -.055), (4.495, 22, -.055), (4.495, 14, -.055), (4.492, 8, -.055), (4.468, 5, -.049), (4.420, 5, -.040))], .010, 10, 'panelblack')          # grab handles the pilots hold on to during the shot
        for a in (90, 40, 140):                                       # rear-view mirrors on the hoop
            t = R(a); c = glass(seam(t)+.082, t, -.075 if a == 90 else -.066)
            with g.at(c, rx=t-math.pi/2): g.loft([[(x, y*k, z*k) for y, z in ((-.05, -.018), (.05, -.018), (.055, 0), (.045, .020), (-.045, .020), (-.055, 0))] for x, k in ((.03, .7), (.012, 1), (-.004, 1))], 'panelblack'); g.box(-.0062, -.0045, -.043, .043, -.014, .015, 'chrome')
    g.grid([at(C-D*.0022, -.0015), at(C-D*.0012, .0010), at(C+D*.0030, .0010), at(C+D*.0040, -.0015)], 'sealant')          # split line all round the hinged part
    g.grid([E, at(W+B*.0022, .0014), at(W+B*.0056, .0002)], 'sealant')          # bead between windscreen and body, and the painted flange that holds it down; its ends run on until just before the split line
    def end(p, t, C): q = p+np.outer(np.arange(0, .12, .001), t); return q[np.argmax(np.interp(X-q[:, 0], X-C[:, 0], C[:, 2]) <= at(q, .0075)[:, 2])]
    h = len(C)//2; T = [q/np.linalg.norm(q) for q in (W[0]-W[1], W[-1]-W[-2])]; g.grid([at(np.vstack([end(W[0]+B[0]*d, T[0], C[:h]), W+B*d, end(W[-1]+B[-1]*d, T[1], C[:-h:-1])]), k) for d, k in ((.0052, -.003), (.0052, .0008), (.0060, .0012), (.0200, .0012), (.0330, .0012), (.0338, .0006), (.0338, -.003))], AC)
    if fine: row((W+B*.020)[1:-1], .0012)


PEL = 4.98, 2.40                                                        # the pilot's hip joint: station, height
def cockpit(g, on=True, seat=True, fine=True):
    """office of the single-seater: tub, main panel, consoles, glare shield, head-up display, stick, throttles, ejection seat"""
    P = lambda s, y, z: (X-s, y, z); edge = lambda s: opening(max(3.45, s))-.002; sill = lambda s: top_at(s, edge(s)); S = [3.80, 3.95, 4.1, 4.3, 4.6, 4.9, 5.2, 5.5, 5.72]; cz = 2.375; fl = 1.925
    for q in (1, -1):
        g.grid([[P(s, q*(edge(s)+.006), top_at(s, edge(s)+.006)-.003) for s in S], [P(s, q*(edge(s)-.020), sill(s)-.008) for s in S], [P(s, q*(edge(s)-.022), sill(s)-.05) for s in S], [P(s, q*min(.455, edge(s)+.05), 2.60) for s in S], [P(s, q*.462, cz) for s in S], [P(s, q*.225, cz-.012) for s in S], [P(s, q*.215, cz-.03) for s in S], [P(s, q*.21, fl) for s in S], [P(s, 0, fl) for s in S]], 'cockpit', flip=q < 0)
        with g.at(M=Matrix.Translation(P(4.90, q*.342, cz-.003)) @ Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Rotation(R(2.9*q), 4, 'Y')):        # x to the right, y forward, z up
            for k in range(3): c = (k/3, .75, (k+1)/3, 1) if q > 0 else (k/3, .5, (k+1)/3, .75); y0 = -.58+k*.39; g.decal([(-.106, y0, 0), (.106, y0, 0), (.106, y0+.385, 0), (-.106, y0+.385, 0)], (c[0], c[1], c[0]+.13, c[3]), 'console')
            switches(g, .195, 1.12, 5+q, 70)
        g.tube([P(4.40, q*.43, 2.58), P(4.7, q*.445, 2.52), P(5.2, q*.44, 2.60)], .008, 6, 'black'); g.tube([P(4.45, q*.425, 2.70), P(4.9, q*.432, 2.66), P(5.35, q*.40, 2.74)], .006, 6, 'panelblack'); g.cbox(P(5.10, q*.437, 2.72), (.22, .02, .10), 'panelblack'); g.cyl(P(4.52, q*.425, 2.74), P(4.52, q*.39, 2.74), .022, n=12, mat='panelblack')
        g.cbox(P(4.13, q*.11, 2.06), (.035, .10, .14), 'panelblack'); [g.cbox(P(4.150, q*.11, 2.01+.035*k), (.006, .085, .010), 'fitting') for k in range(4)]; g.tube([P(4.12, q*.11, 2.06), P(4.02, q*.13, 2.2), P(3.95, q*.13, 2.42)], .012, 6, 'panelblack')
    # shelf behind the seat with its black boxes, bulkhead, canopy ram
    g.grid([[P(5.44, y, fl), P(5.700, y*.86, sill(5.7)-.055)] for y in (-.46, .46)], 'cockpit'); S = [5.70, 5.8, 5.9, 6.1, 6.3, 6.45, 6.53, 6.56]; g.grid([[P(s, q*(edge(s)+.006), top_at(s, edge(s)+.006)-.003) for s in S] if abs(q) == 1 else [P(s, q*max(.004, edge(s)-.03), sill(s)-.055) for s in S] for q in (1, .97, -.97, -1)], 'cockpit')
    for s, y, d in ((5.86, .17, (.20, .19, .06)), (5.86, -.17, (.20, .19, .06)), (6.09, .12, (.18, .14, .04)), (6.09, -.12, (.18, .14, .04))): g.cbox(P(s, y, sill(s)-.055+d[2]/2), d, 'panelblack'); [g.cyl(P(s+u*d[0]*.4, y+v*d[1]*.4, sill(s)-.055+d[2]), P(s+u*d[0]*.4, y+v*d[1]*.4, sill(s)-.051+d[2]), .006, n=6, mat='fitting') for u in (-1, 1) for v in (-1, 1)]
    g.cyl(P(5.75, 0, 2.985), P(6.36, 0, 3.110), .020, n=14, mat='fitting'); g.cyl(P(5.75, 0, 2.985), P(6.08, 0, 3.053), .030, n=14, mat='panelblack')
    # main panel, leaning away from the pilot
    a = Vector(P(4.29, 0, 2.30)); b = Vector(P(4.15, 0, 2.86)); v = (b-a).normalized(); u = Vector((0, -1, 0)); M = Matrix((u, v, u.cross(v))).transposed().to_4x4(); M.translation = (a+b)/2
    with g.at(M=M):
        half = [(.17, -.288), (.215, -.175), (.445, -.165), (.445, .0), (.395, .10), (.335, .19), (.27, .262)]; Q = half+[(-x, y) for x, y in half[::-1]]; g.prism(Q, -.02, 0, 'cockpit'); display(g, -.232, .100, .127, .127, MFD[0], on); display(g, .232, .100, .127, .127, MFD[3], on); display(g, 0, .150, .145, .100, MFD[2], on); display(g, 0, -.050, .185, .165, MFD[1], on); display(g, -.245, -.088, .12, .085, MFD[3], on)
        for k, (x, y) in enumerate(((.165, -.060), (.245, -.060), (.325, -.060), (.205, -.128), (.285, -.128))): g.cyl((x, y, 0), (x, y, .012), .034, .032, n=22, mat='panelblack'); g.cyl((x, y, .012), (x, y, .0125), .028, n=22, mat='dark'); g.cbox((x, y+.008, .0135), (.0025, .020, .001), 'jetwhite'); [g.cbox((x+.024*math.cos(q), y+.024*math.sin(q), .0132), (.0026, .0026, .0008), 'jetwhite') for q in [TAU*i/12 for i in range(12)]]
        with g.at((-.375, -.02, 0)): switches(g, .10, .15, 3, 8)
        with g.at((.375, .02, 0)): switches(g, .09, .10, 4, 6)
        with g.at((0, -.215, 0)): switches(g, .28, .10, 8, 14)
        for k in range(8): g.cbox((-.133+.038*k, .238, .006), (.032, .016, .008), ('lampamber', 'panelblack', 'panelblack', 'lampgreen', 'panelblack', 'panelblack', 'lampred', 'panelblack')[k] if on else 'panelblack')
        g.cbox((-.37, .075, .02), (.045, .014, .03), 'yellow'); g.tube([(.36, -.14, 0), (.37, -.15, .05), (.37, -.19, .05), (.36, -.20, 0)], .006, 6, 'yellow')
    g.grid([[P(s, w*math.cos(t), z+h*math.sin(t)) for t in [math.pi*k/16 for k in range(17)]] for s, w, z, h in ((3.60, .16, 2.735, .03), (3.80, .235, 2.752, .045), (3.98, .285, 2.775, .062), (4.11, .315, 2.800, .072), (4.185, .325, 2.812, .070), (4.195, .322, 2.806, .064), (4.17, .312, 2.80, .050))], 'coaming', flip=True)
    # head-up display: projector, tilted combiner glasses, symbology
    g.cbox(P(4.10, 0, 2.885), (.26, .17, .06), 'panelblack'); g.cyl(P(4.13, 0, 2.914), P(4.13, 0, 2.922), .058, n=24, mat='lens'); g.cbox(P(4.235, 0, 2.905), (.05, .17, .075), 'panelblack'); g.box(X-4.2625, X-4.2605, -.07, .07, 2.885, 2.932, 'glassdark')
    for ds, dz in ((0, 0), (.045, .010)): g.add([P(4.085+ds, -.090, 2.93+dz), P(4.085+ds, .090, 2.93+dz), P(4.205+ds, .080, 3.090+dz), P(4.205+ds, -.080, 3.090+dz)], [(0, 1, 2, 3)], 'hudglass')
    for q in (1, -1): g.tube([P(4.05, q*.094, 2.90), P(4.085, q*.095, 2.935), P(4.215, q*.086, 3.098), P(4.250, q*.086, 3.102), P(4.255, q*.086, 3.07), P(4.17, q*.094, 2.93)], .005, 6, 'panelblack'); g.cbox(P(4.15, q*.1, 2.91), (.10, .014, .05), 'panelblack')
    if on:
        L = lambda y, h: P(4.085+.120*h+.004, y*.92, 2.932+.160*h); ln = lambda y0, h0, y1, h1: g.cyl(L(y0, h0), L(y1, h1), .0007, n=4, mat='hudgreen', cap=False)
        for h in (.22, .38, .70, .86): [ln(q*.016, h, q*.042, h) for q in (1, -1)]
        ln(-.05, .54, -.012, .54); ln(.05, .54, .012, .54); [ln(.006*math.cos(t), .54+.034*math.sin(t), .006*math.cos(t+.8), .54+.034*math.sin(t+.8)) for t in [TAU*k/8 for k in range(8)]]; ln(.006, .54, .014, .54); ln(-.006, .54, -.014, .54); [ln(-.045+.015*k, .95, -.045+.015*k, .985) for k in range(7)]
        for y in (-.066, .066): ln(y-.010, .5, y+.010, .5); ln(y-.010, .58, y+.010, .58); ln(y-.010, .5, y-.010, .58); ln(y+.010, .5, y+.010, .58)
    # stick and throttles where the pilot's hands are
    s0, z0 = PEL; g.tube([P(s0-.57, 0, fl+.01), P(s0-.55, 0, 2.12), P(s0-.46, 0, 2.31), P(s0-.38, 0, 2.42)], .014, 10, 'panelblack'); g.cyl(P(s0-.58, 0, fl), P(s0-.56, 0, 2.06), .060, .02, n=14, mat='black')
    with g.at(P(s0-.377, 0, 2.42), ry=R(-10)):
        g.loft([[(r*1.25*math.cos(t)+x, r*.85*math.sin(t), z) for t in [TAU*k/14 for k in range(14)]] for x, z, r in ((0, -.02, .016), (0, 0, .024), (.004, .04, .021), (0, .085, .022), (.010, .125, .027), (.012, .150, .025), (.012, .160, .012))], 'panelblack'); g.cbox((-.018, .012, .150), (.014, .012, .018), 'red'); g.cyl((-.016, -.010, .150), (-.030, -.010, .156), .006, n=8, mat='chrome'); g.cbox((.036, 0, .10), (.012, .008, .026), 'chrome')
    for y in (.285, .335): x = X-s0+.38; g.prism([(x-.05, y-.021), (x+.05, y-.021), (x+.05, y+.021), (x-.05, y+.021)], 2.44, 2.525, 'panelblack', poly1=[(x-.04, y-.018), (x+.03, y-.018), (x+.03, y+.018), (x-.04, y+.018)]); g.cyl((x, y, 2.37), (x, y, 2.45), .012, n=8, mat='fitting'); g.cbox((x, y, 2.376), (.22, .012, .006), 'dark')
    if seat: eject(g, X-s0, z0, fine)

def seat_print(g, x, z, game=False):
    """the print on the placards of the seat, readable from the wing; the game version has two big lines instead of five"""
    T = (('WARNING', .027, 'red', .0085), ('EJECTION SEAT', .020, 'black', .0375)) if game else (('WARNING', .0125, 'red', 0), ('EJECTION SEAT', .0088, 'black', .0135), ('CONTAINS EXPLOSIVE CHARGES', .0066, 'black', .0255), ('INSTALL SAFETY PINS BEFORE', .0066, 'black', .0360), ('ENTERING OR LEAVING COCKPIT', .0066, 'black', .0465))
    for w, h, m, d in T:
        v, f = meshkit.text_mesh(w, h, font('labels')[0])
        for q in (1, -1):
            with g.at((x-.112, 0, z), ry=R(-15)), g.at((-.090, q*(.1875 if game else .1853), .7235-d), rz=math.pi if q > 0 else 0, rx=math.pi/2): g.add(v, f, m)
def eject(g, x, z, near=True):
    """ejection seat round a hip joint at (x, z): bucket, cushions, main beams, parachute box with head pads and low canopy breakers, launch tubes behind it, firing handle, belts, placards"""
    V = lambda s, y, h: (x-s, y, z+h); oct_ = ((1, .8), (.85, 1), (-.85, 1), (-1, .8), (-1, -.8), (-.85, -1), (.85, -1), (1, -.8))
    pad = lambda x0, y0, h0, w, h, mat, rows: g.loft([[(a, y0+w*b*c, h0+h*d*c) for d, b in oct_] for a, c in rows], mat)          # cushion with bevelled edges, facing forward
    for q in (1, -1): g.prism([(x+.34, q*.196-.013), (x-.10, q*.196-.013), (x-.10, q*.196+.013), (x+.34, q*.196+.013)], z-.36, z-.02, 'seat', poly1=[(x+.28, q*.196-.013), (x-.19, q*.196-.013), (x-.19, q*.196+.013), (x+.28, q*.196+.013)]); g.tube([V(-.28, q*.206, -.10), V(-.30, q*.210, -.03), V(-.24, q*.210, -.01)], .009, 6, 'yellow' if q < 0 else 'fitting')
    g.cbox(V(-.07, 0, -.26), (.50, .38, .20), 'seat'); g.loft([[(x+.07+.25*a*c, .182*b*c, z+h) for a, b in oct_] for h, c in ((-.19, 1), (-.135, 1), (-.115, .9))], 'gearolive')
    with g.at((x-.112, 0, z), ry=R(-15)):                                # x forward, z up along the back; the cushion's face is x = 0
        g.cbox((-.055, 0, .19), (.05, .41, .74), 'seat'); pad(0, 0, .28, .172, .25, 'gearolive', ((-.032, 1), (-.010, 1), (.002, .90))); [g.box(.0015, .0045, -.150, .150, h-.004, h+.004, 'black') for h in (.16, .28, .40)]
        # parachute box: flat front face, top edge a little lower at the back, chamfered foot
        prof = [(.025, .612), (.025, .846), (.013, .858), (-.232, .895), (-.244, .885), (-.244, .600), (-.232, .588), (-.028, .560)]; g.loft([[(-.11+(a+.11)*k, y, .72+(h-.72)*k) for a, h in prof] for y, k in ((-.182, .965), (-.174, 1), (.174, 1), (.182, .965))], 'seat')
        pad(0, 0, .727, .046, .098, 'gearblack', ((.020, 1), (.028, 1), (.034, .8))); g.cyl((-.285, -.15, .72), (-.285, .15, .72), .020, n=14, mat='seat'); [g.box(-.362, -.345, -.10, .10, h, h+.05, 'greydark') for h in (.1, .4, .66)]
        for q in (1, -1):
            y = lambda a, b: sorted((q*a, q*b)); g.box(-.17, -.03, *y(.205, .230), -.02, .44, 'seat'); g.box(-.15, -.05, *y(.230, .234), .04, .30, 'panelblack'); [g.cyl((-.10+u, q*.233, h), (-.10+u, q*.237, h), .006, n=8, mat='fitting') for u in (-.04, .04) for h in (.06, .17, .28)]
            g.box(-.368, -.330, *y(.080, .140), -.36, .74, 'greydark')          # rail on the bulkhead
            for h0, h1, r, m in ((-.36, .60, .040, 'panelblack'), (.60, .845, .031, 'panelblack'), (.585, .615, .046, 'seat'), (.300, .322, .045, 'fitting'), (.02, .042, .045, 'fitting'), (.790, .804, .036, 'fitting'), (.845, .887, .037, 'seat'), (.887, .897, .017, 'fitting')): g.cyl((-.285, q*.115, h0), (-.285, q*.115, h1), r, n=20, mat=m)          # launch tube: thick lower half, collars, thin upper half, end housing with its bolt
            g.cyl((-.265, q*.150, .835), (-.265, q*.178, .835), .015, n=12, mat='fitting'); g.tube([(-.265, q*.165, .82), (-.240, q*.180, .74), (-.235, q*.182, .60), (-.255, q*.170, .48)], .0055, 8, 'black')
            pad(0, q*.103, .727, .050, .108, 'gearblack', ((.020, 1), (.046, 1), (.056, .84))); [g.box(.0545, .0565, *y(.062, .144), h-.002, h+.002, 'black') for h in (.665, .705, .745, .785)]          # quilted head pads either side of a hollow
            g.prism([(.018, q*.163-.010), (-.060, q*.163-.010), (-.060, q*.163+.010), (.018, q*.163+.010)], .845, .874, 'seat', poly1=[(.012, q*.163-.005), (-.020, q*.163-.005), (-.020, q*.163+.005), (.012, q*.163+.005)])          # canopy breaker
            g.box(-.232, .012, *y(.181, .1845), .640, .800, 'panelblack'); [g.cyl((a, q*.184, h), (a, q*.187, h), .0050, n=8, mat='fitting') for a, h in ((-.222, .650), (-.150, .650), (-.075, .650), (.002, .650), (-.222, .790), (-.150, .790), (-.075, .790), (.002, .790), (-.222, .720), (.002, .720))]
            P = [(-.205, .744), (-.125, .744), (-.125, .778), (-.205, .778)]; g.decal([(a, q*.1850, h) for a, h in (P if q < 0 else [P[k] for k in (1, 0, 3, 2)])], (.535, .650, .716, .728)); g.box(-.158, -.022, *y(.1844, .1850), .664, .734, 'greylight')          # placards
            [g.box(a, a+.034, *y(.182, .1835), .812, .838, 'dark') for a in (-.20, -.15, -.10, -.05)]          # cut-outs in the flange of the lid
            g.grid([[(a, q*(b+w), h) for w in (-.022, .022)] for a, b, h in ((.020, .080, .600), (.046, .084, .560), (.050, .094, .500), (.034, .100, .440))], 'strap', flip=q > 0)
    if near: seat_print(g, x, z)
    H = [V(-.33, .072*math.cos(t), -.135+.12*math.sin(t)) for t in [math.pi*k/12 for k in range(13)]]
    for k, (p0, p1) in enumerate(zip(H, H[1:])): g.cyl(p0, p1, .0100, n=8, mat='yellow' if k % 2 else 'black')

# ------------------------------------------------------------------ small building blocks
def plate(g, P, y, th, mat, ch=.02, sides=None):
    """flat part cut along an outline of (s, z), chamfered all round, th = thickness"""
    n = len(P); a = sum(P[i][0]*P[(i+1) % n][1]-P[(i+1) % n][0]*P[i][1] for i in range(n)); sg = 1 if a > 0 else -1; Q = []
    for i in range(n):
        p, q, r = (Vector(P[k % n]) for k in (i-1, i, i+1)); u, v = (q-p).normalized(), (r-q).normalized(); m = Vector((-(u.y+v.y), u.x+v.x))*sg; m = m.normalized() if m.length > 1e-6 else Vector((-u.y, u.x))*sg; c = max(.45, m.dot(Vector((-u.y, u.x))*sg)); Q.append(q+m*ch/c)
    rows = [[(X-p[0], y+h, p[1]) for p in O] for O, h in ((Q, -th/2), (P, -th*.28), (P, th*.28), (Q, th/2))]; g.loft(rows, mat, False, False); g.add(rows[0], [tuple(range(n))], mat); g.add(rows[3], [tuple(reversed(range(n)))], sides or mat)
def V(s, y, z): return (X-s, y, z)
def rod(g, a, b, r, r2=None, n=16, mat='jetwhite'): g.cyl(V(*a), V(*b), r, r2, n=n, mat=mat)
def bands(g, a, b, W, n=20):
    """collars along a strut: (from, to, radius, material)"""
    A, B = Vector(V(*a)), Vector(V(*b)); [g.cyl(A.lerp(B, p), A.lerp(B, q), r, n=n, mat=m) for p, q, r, m in W]
def bolts(g, c, r, k, ax, d=.007, h=.008, mat='fitting', a0=0.):
    """ring of bolt heads round c = (s, y, z) on a face looking along ax ('y' or 'x')"""
    for i in range(k):
        t = a0+TAU*i/k; p = (c[0]+r*math.cos(t), c[1], c[2]+r*math.sin(t)) if ax[-1] == 'y' else (c[0], c[1]+r*math.cos(t), c[2]+r*math.sin(t)); q = list(p); q[1 if ax[-1] == 'y' else 0] += h*(-1 if ax[0] == '-' else 1); rod(g, p, q, d, n=6, mat=mat)
def eye(g, c, r=.026, w=.007, ax='y'): g.tube([V(c[0]+r*math.cos(k*TAU/16), c[1], c[2]+r*math.sin(k*TAU/16)) if ax == 'y' else V(c[0], c[1]+r*math.cos(k*TAU/16), c[2]+r*math.sin(k*TAU/16)) for k in range(17)], w, 6, 'steel')
def hose(g, P, r=.008, mat='rubber', n=6):
    P = [Vector(V(*p)) for p in P]; out = []
    for i in range(len(P)-1):
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, len(P)-1)]
        for k in range(6): t = k/6; out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    g.tube(out+[P[-1]], r, n, mat)
def spring(g, a, b, r, w, turns, mat='jetwhite'):
    a, b = Vector(V(*a)), Vector(V(*b)); d = (b-a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); n = turns*10; g.tube([a.lerp(b, i/n)+(u*math.cos(TAU*i/10)+v*math.sin(TAU*i/10))*r for i in range(n+1)], w, 5, mat)

def wheel(g, p, r, w, out=1, fine=False, name='wheel#', main=False):
    """tyre with circumferential grooves on a cast hub; out = side the hub faces"""
    x, y, z = p; n = 64 if fine else 26; m = 'rubber'
    with g.part(name, p), g.at((x, y-out*w/2, z), rx=-out*math.pi/2):       # local z runs from the inner to the outer face
        half = [(r*.60, w*.13), (r*.625, w*.045), (r*.70, w*.004), (r*.78, -w*.006), (r*.80, -w*.014), (r*.815, -w*.004), (r*.875, w*.030), (r*.94, w*.095), (r*.982, w*.20)]; gr = (.30, .43, .57, .70) if fine else (.36, .64); tread = [q for c in gr for q in ((r, w*(c-.022)), (r*.966, w*(c-.014)), (r*.966, w*(c+.014)), (r, w*(c+.022)))]
        g.lathe(half+tread+[(a, w-b) for a, b in half[::-1]], n, m, False, False)
        k = 8 if main else 10; Z = lambda q: w-q*w; rim = [(r*.615, .10), (r*.605, .055), (r*.585, .045), (r*.565, .055), (r*.555, .10), (r*.545, .20)]
        if main: hub = rim+[(r*.50, .26), (r*.42, .235), (r*.20, .215), (r*.17, .10), (r*.13, .085), (r*.125, .06), (0, .055)]
        else: hub = rim+[(r*.515, .33), (r*.44, .36), (r*.24, .30), (r*.215, .10), (r*.12, .085), (r*.11, .03), (0, .03)]
        g.lathe([(a, Z(b)) for a, b in hub][::-1], n, 'jetwhite', False, False); g.lathe([(r*.60, w*.14), (r*.57, w*.18), (r*.5, w*.22), (r*.2, w*.22), (0, w*.22)], n, 'fitting', False, False)
        if not fine: return
        for i in range(k):
            a = TAU*i/k; c, s_ = math.cos(a), math.sin(a); c2, s2 = math.cos(a+math.pi/k), math.sin(a+math.pi/k)
            if main: g.cyl((r*.345*c, r*.345*s_, Z(.22)), (r*.345*c, r*.345*s_, Z(.26)), r*.062, n=20, mat='dark', cap=True); g.tube([(r*.345*c+r*.066*math.cos(t), r*.345*s_+r*.066*math.sin(t), Z(.222)) for t in [TAU*j/16 for j in range(17)]], r*.010, 5, 'jetwhite'); g.cyl((r*.47*c2, r*.47*s2, Z(.25)), (r*.47*c2, r*.47*s2, Z(.19)), r*.024, n=6, mat='fitting')
            else:                                                     # spokes between dished pockets
                u = Vector((c, s_, 0)); v = Vector((-s_, c, 0)); q = lambda rr, t, h: tuple(u*r*rr+v*r*t+Vector((0, 0, Z(h)))); g.loft([[q(.225, .034, .30), q(.225, .034, .115), q(.225, -.034, .115), q(.225, -.034, .30)], [q(.36, .026, .36), q(.36, .024, .20), q(.36, -.024, .20), q(.36, -.026, .36)], [q(.53, .040, .32), q(.53, .036, .10), q(.53, -.036, .10), q(.53, -.040, .32)]], 'jetwhite'); g.cyl((r*.40*c2, r*.40*s2, Z(.35)), (r*.40*c2, r*.40*s2, Z(.22)), r*.030, n=8, mat='panelblack'); g.cyl((r*.40*c2, r*.40*s2, Z(.22)), (r*.40*c2, r*.40*s2, Z(.19)), r*.016, n=6, mat='fitting')
        h0 = .055 if main else .03; g.cyl((0, 0, Z(h0)), (0, 0, Z(h0-.06)), r*.135 if not main else r*.10, n=24, mat='panelblack' if not main else 'gearolive'); g.cyl((0, 0, Z(h0-.06)), (0, 0, Z(h0-.06-(.06 if main else .13))), r*.098, n=6, mat='steel'); g.cyl((0, 0, Z(h0-.10)), (0, 0, Z(h0-(.15 if main else .22))), r*.05, n=16, mat='fitting'); g.cyl((r*.58, 0, Z(.06)), (r*.58, 0, Z(-.02)), r*.014, n=8, mat='panelblack')

# ------------------------------------------------------------------ wings and tails
def wings(g, fine, folded, flap, slat, ail, tail):
    """one side (built for the left): fixed box, leading-edge flaps, trailing-edge flap, folding panel with aileron and missile rail"""
    n = 12 if fine else 8; W, O = WING, TIP; c0, c1 = .150, .765; I = span(W, 1.44, 4.598)
    seg(g, W[:2], X, AC, 0, 1, n); seg(g, I, X, AC, c0+.004, c1-.006, n)
    J = span(W, 2.05, 4.598); K = span(W, 1.47, 4.590)
    with hinge(g, 'slat.', chordpt(J, X, c0+.004, 0), chordpt(J, X, c0+.004, -1), slat): seg(g, J, X, AC, 0, c0, n)
    with hinge(g, 'flap.', Vector(chordpt(K, X, c1+.012, 0))-Vector((0, 0, .05)), Vector(chordpt(K, X, c1+.012, -1))-Vector((0, 0, .03)), -flap): seg(g, K, X, AC, c1+.004, 1, n)
    for y in (2.27, 3.40, 4.22):                                      # hinge fairings below the trailing edge
        _, z, le, te, t = cut(W, y); s0 = le+.55*(te-le); L = te-s0-.05; z0 = z-t*.21
        g.loft([[(X-(s0+L*u), y+.055*k*math.cos(a), z0+.03*(1-u)-.115*k*max(0, -math.sin(a))*(1-.25*u)+.02*max(0, math.sin(a))) for a in [TAU*i/14 for i in range(14)]] for u, k in ((0, .05), (.08, .45), (.22, .8), (.45, 1), (.68, .9), (.88, .5), (1, .08))], AC)
    with hinge(g, 'fold.', (X-13.4, FOLD, ZF), (X-10.7, FOLD, ZF), 98 if folded else 0):
        y0 = 4.655 if folded else 4.604; P = span(O, y0, 6.27); seg(g, P, X, AC, .182, .752, n)          # spread wings: only a narrow joint is left at the fold
        with hinge(g, 'slatO.', chordpt(P, X, .182, 0), chordpt(P, X, .182, -1), slat): seg(g, span(O, y0+(.010 if folded else 0), 6.26), X, AC, 0, .176, n)
        with hinge(g, 'aileron.', chordpt(P, X, .758, 0), chordpt(P, X, .758, -1), -ail-flap*.75): seg(g, span(O, y0+(.015 if folded else 0), 6.24), X, AC, .760, 1, n)
        seg(g, [(6.27, 2.0912, 11.50, 13.457, .15), (6.40, 2.086, 11.30, 13.44, .12), (6.47, 2.083, 11.2, 13.42, .09)], X, AC)
        g.loft([[(X-s, 6.50+.055*k*q, 2.072+.062*k*h) for q, h in ((1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7), (-.7, -1), (.7, -1), (1, -.7))] for s, k in ((10.36, .30), (10.42, .75), (10.52, 1), (13.02, 1), (13.16, .8), (13.24, .45))], AC)                                                          # launch rail
        g.cbox(V(11.95, 6.565, 2.07), (.55, .006, .050), 'lampform'); g.cbox(V(10.95, 6.548, 2.105), (.14, .03, .035), 'lampred'); [g.cbox(V(s, 6.50, 2.008), (.16, .05, .012), 'steel') for s in (10.8, 11.75, 12.6)]
        if folded: rib(g, O[1], .010)
    if folded: rib(g, cut(W, 4.598), -.012)
    return I
def rib(g, st, dy):
    """inside of the wing fold: end rib with hinge lugs, pipes and wires, seen when the wings are up"""
    y, z, le, te, t = st; y -= dy; c = lambda q: X-(le+q*(te-le)); h = lambda q: foil(q)*t/2; Q = [.19+.055*k for k in range(11)]; g.add([(c(q), y, z+h(q)*.93) for q in Q]+[(c(q), y, z-h(q)*.93) for q in Q[::-1]], [tuple(range(22)), tuple(reversed(range(22)))], 'jetwhite')
    for q in (.24, .33, .42, .51, .60, .69): [g.cyl((c(q)+k*.022-.012, y, z+h(q)*.45), (c(q)+k*.022+.004, y, z+h(q)*.45), h(q)*.50, n=14, mat='steel') for k in (-1, 0, 1)]; g.cyl((c(q)-.05, y-dy*1.5, z+h(q)*.45), (c(q)+.05, y-dy*1.5, z+h(q)*.45), .009, n=8, mat='fitting')
    for q, m in ((.285, 'rubber'), (.375, 'fitting'), (.465, 'rubber'), (.555, 'fitting')): g.tube([(c(q)+.012*k, y-dy*(1+k*k), z-h(q)*(.1+.18*k)) for k in range(5)], .009, 6, m)

def tail_(g, fine, tail, stab, rud, s):
    """one side: canted fin with rudder and aerials, all-moving tailplane, boom fairing"""
    n = 12 if fine else 8; c = .728; U = [(.0, 0, 12.735, 15.807, .22)]
    with g.view('fin'), g.at((0, FIN_Y, FIN_Z), rx=R(90-CANT)):
        F = FIN; seg(g, span(F, -.12, .13), X, tail, 0, 1, n); Q = span(F, .13, 1.86); seg(g, Q, X, tail, 0, c, n); seg(g, span(F, 1.86, 2.38), X, tail, 0, 1, n)
        with hinge(g, 'rudder.', chordpt(Q, X, c+.006, 0), chordpt(Q, X, c+.006, -1), rud*s): seg(g, span(F, .145, 1.848), X, tail, c+.008, 1, n)
        for y, d in ((1.965, .27), (2.115, .31), (2.265, .33)):          # aerial pods on the trailing edge
            _, z, le, te, t = cut(F, y); g.loft([[(X-(te-.42+(.42+d)*u), y+.040*k*math.cos(a), .040*k*math.sin(a)) for a in [TAU*i/14 for i in range(14)]] for u, k in ((0, .15), (.12, .6), (.3, .95), (.5, 1), (.85, .92), (.95, .7), (1, .3))], tail)
        g.loft([[(X-(12.9+1.5*u), .22+.02*u+.05*k*math.cos(a), .075*k*math.sin(a)) for a in [TAU*i/12 for i in range(12)]] for u, k in ((0, .05), (.1, .5), (.35, 1), (.7, .8), (1, .1))], tail)
        for q in (1, -1): _, z, le, te, t = cut(F, 2.0); g.cbox((X-(le+.55), 2.0, q*(foil(.4)*t/2+.003)), (.50, .055, .006), 'lampform')
        y, z, le, te, t = cut(F, .42); g.cyl((X-te-.0, .02, 0), (X-te-.26, .02, 0), .028, n=10, mat='fitting')
    yb = 1.0; g.loft([[(X-s, yb-.06+w*math.cos(a), HZ+h*math.sin(a)-.02) for a in [TAU*i/16 for i in range(16)]] for s, w, h in ((14.1, .02, .03), (14.5, .07, .10), (15.2, .10, .16), (16.0, .11, .18), (16.6, .085, .12), (17.05, .05, .065), (17.32, .015, .018), (17.36, .002, .002))], AC)
    with g.view('stab'), hinge(g, 'stab.', (X-HS, .98, HZ), (X-HS, 3.0, HZ), stab), g.at((0, .98, HZ), rx=R(-2.5)), g.at((0, -.98, 0)): seg(g, STAB, X, AC, 0, 1, n)

def nozzle(g, x, y, z, hot, fine):
    """variable nozzle: twelve overlapping flaps with stepped ends, seals between them, inner flaps with cooling holes, liner and flame holder"""
    with g.at((x, y, z), ry=-math.pi/2):                              # local z = aft
        K = 12; L = .63; r0, r1 = .425, .392; seg_ = [(-12.4, .000), (-12.0, .007), (-6, .010), (6, .010), (12.0, .007), (12.4, .000), (12.6, -.009), (17.4, -.009)] if fine else [(-12, .006), (0, .010), (12, .006), (15, -.009)]; prof = lambda t: r0+(r1-r0)*t+.030*math.sin(math.pi*min(1, t*1.05))*.55
        def ringz(t, end=False, k=0.): return [((prof(t)+d+k)*math.cos(R(30*i+a)), (prof(t)+d+k)*math.sin(R(30*i+a)), L*t-(0 if not end else (.030 if a > 12.4 else .022 if (a > 0) == (i % 2 == 0) else 0))) for i in range(K) for a, d in seg_]
        g.loft([ringz(0), ringz(.18), ringz(.36), ringz(.55), ringz(.75), ringz(.92), ringz(1, True), ringz(1, True, -.016), ringz(.90, k=-.022)], 'nozzle', False, False)
        g.lathe([(r0+.006, .035), (r0+.026, .030), (r0+.028, -.02), (r0+.024, -.13), (r0+.026, -.17), (r0+.012, -.20)][::-1], 72, 'nozzlering', False, False); [g.add([((r0+.0275)*math.cos(R(q)), (r0+.0275)*math.sin(R(q)), h) for q, h in ((a, .028), (a+1.2, .028), (a+1.2, -.165), (a, -.165))], [(0, 1, 2, 3)], 'dark') for a in range(0, 360, 15)]
        inner = [(r1-.020, L*.93), (r1-.008, L*.70), (r1+.004, L*.40), (r1+.002, L*.05), (r1-.015, -.10)]; g.lathe(inner, 48, 'nozzlein', False, False)
        for i in range(K):
            for j, (h, d) in enumerate(((.50, 0), (.36, -7), (.36, 7), (.20, 0), (.06, -7), (.06, 7))):
                a = R(30*i+d); r = np.interp(h, [L*.05, L*.40, L*.70, L*.93], [r1+.002, r1+.004, r1-.008, r1-.020])-.0012; u = Vector((math.cos(a), math.sin(a), 0)); v = Vector((-u.y, u.x, 0)); c = u*r+Vector((0, 0, h)); g.add([tuple(c+v*.013*math.cos(t)+Vector((0, 0, .013*math.sin(t)))) for t in [TAU*k/10 for k in range(10)]], [tuple(range(10))], 'ceramic')
            a = R(30*i+15); u = Vector((math.cos(a), math.sin(a), 0)); g.cyl(tuple(u*(r1-.026)+Vector((0, 0, L*.90))), tuple(u*(r1-.004)+Vector((0, 0, .0))), .006, n=6, mat='nozzlein')
        g.lathe([(r1-.015+.006*(k % 2), -.10-.045*k) for k in range(24)], 48, 'nozzlein', False, False); g.add(circle(.40, 32, -1.15), [tuple(range(32))], 'burner' if hot else 'dark'); g.lathe([(.15, -1.14), (.12, -1.05), (.05, -.98), (0, -.97)], 20, 'nozzlein', False)
        for r in (.17, .29): g.tube([(r*math.cos(TAU*k/40), r*math.sin(TAU*k/40), -1.02) for k in range(41)], .014, 6, 'nozzlein')
        [g.cyl((.10*math.cos(a), .10*math.sin(a), -1.02), (.38*math.cos(a), .38*math.sin(a), -1.0), .011, n=6, mat='nozzlein') for a in [TAU*k/12 for k in range(12)]]

# ------------------------------------------------------------------ landing gear
BAR0, BART = (5.275, .625), (4.735, .095)                             # launch bar: hinge, end when it lies in the shuttle
def nose_gear(g, fine, bar, holdback):
    """nose leg after close-up photographs: trunnion, steering collar, launch-bar yoke, drag brace, holdback fitting, light box, hoses, twin wheels"""
    n = 32 if fine else 16; S = 5.43; W_, F_, K_ = 'jetwhite', 'fitting', 'panelblack'
    rod(g, (S, 0, 1.50), (S, 0, 1.05), .060, n=n); rod(g, (S, -.222, 1.515), (S, .222, 1.515), .048, n=n); rod(g, (S, 0, 1.12), (S, 0, .80), .078, n=n); [rod(g, (S, 0, a), (S, 0, b), r, n=n, mat=m) for a, b, r, m in ((1.30, 1.335, .068, F_), (1.09, 1.14, .090, W_), (.835, .86, .100, W_), (.735, .82, .150, W_), (.742, .752, .156, W_), (.805, .815, .156, W_), (.700, .735, .118, K_), (.620, .700, .134, W_), (.632, .642, .139, W_), (.582, .620, .112, W_))]
    rod(g, (S, 0, .60), (S, 0, .37), .052, n=n, mat='chrome'); rod(g, (S+.012, 0, .39), (S+.045, 0, .22), .070, .062, n=n); rod(g, (5.49, -.275, .28), (5.49, .275, .28), .034, n=n, mat=F_)
    for q in (1, -1): plate(g, [(5.45, 1.09), (5.53, 1.08), (5.735, .925), (5.745, .84), (5.70, .805), (5.60, .815), (5.45, .815)], q*.050, .030, W_, .010); plate(g, [(5.36, .69), (5.44, .70), (5.52, .66), (5.30, .56), (5.235, .585), (5.235, .655)], q*.118, .026, W_, .008); plate(g, [(5.50, .64), (5.60, .61), (5.87, .505), (5.87, .455), (5.80, .445), (5.52, .56)], q*.052, .024, W_, .008); plate(g, [(5.52, .47), (5.60, .48), (5.875, .505), (5.86, .455), (5.62, .40), (5.53, .40)], q*.030, .018, W_, .006)
    rod(g, (5.68, -.085, .873), (5.68, .085, .873), .056, n=n); rod(g, (5.68, -.092, .873), (5.68, .092, .873), .040, n=n, mat='steel'); rod(g, (5.68, -.100, .873), (5.68, .100, .873), .020, n=6, mat=F_); bolts(g, (5.68, .085, .873), .046, 12, 'y', .0045, .006)
    # drag brace: two-stage strut up and aft, cover strip beneath
    a, b = (5.70, 0, .885), (6.76, 0, 1.52); rod(g, a, b, .050, n=n); bands(g, a, b, ((.10, .16, .062, W_), (.16, .56, .076, W_), (.20, .215, .080, K_), (.30, .33, .080, F_), (.36, .47, .083, W_), (.42, .43, .085, F_), (.54, .575, .082, F_), (.575, .93, .064, W_), (.90, .93, .070, F_)), n)
    A, B = Vector((5.98, .965)), Vector((6.74, 1.425)); g.add([V(p.x, q*.055, p.y+h) for p in (A, B) for h in (0, .012) for q in (-1, 1)], [(0, 1, 5, 4), (3, 2, 6, 7), (0, 4, 6, 2), (1, 3, 7, 5), (0, 2, 3, 1)], AC); [g.cbox(V(6.03+.12*k, .068, 1.052+.063*k), (.055, .006, .03), K_) for k in range(2)]; hose(g, [(5.75, .07, .93), (6.0, .085, 1.05), (6.3, .08, 1.21), (6.6, .06, 1.37)], .008); hose(g, [(5.75, -.07, .93), (6.05, -.085, 1.08), (6.6, -.06, 1.37)], .006, F_)
    # steering motors, valve blocks and the round housing behind the collar
    for y, r, z0, z1 in ((.050, .043, .83, 1.00), (-.052, .036, .84, 1.03)): rod(g, (5.325, y, z0), (5.325, y, z1), r, n=20); rod(g, (5.325, y, z1), (5.325, y, z1+.04), r*.6, n=14, mat=F_); rod(g, (5.325, y, z0-.012), (5.325, y, z0), r*1.12, n=20, mat=F_)
    g.cbox(V(5.36, .0, 1.045), (.075, .15, .050), W_); g.cbox(V(5.352, .085, .925), (.05, .03, .085), K_); [g.cbox(V(5.37, q*.09, .98), (.04, .035, .05), F_) for q in (1, -1)]; rod(g, (5.665, -.055, .707), (5.665, .112, .707), .083, n=n); rod(g, (5.665, .112, .707), (5.665, .122, .707), .070, n=n); rod(g, (5.665, .122, .707), (5.665, .140, .707), .024, n=6, mat=F_); bolts(g, (5.665, .112, .707), .073, 10, 'y', .0055, .008)
    rod(g, (5.33, .150, .605), (5.63, .135, .690), .013, n=12); rod(g, (5.42, .146, .631), (5.55, .139, .667), .019, n=12, mat=F_); [rod(g, (s, .120, z), (s, .165, z), .016, n=10, mat=F_) for s, z in ((5.33, .605), (5.63, .690))]
    # holdback fitting and its damper
    g.cbox(V(5.93, 0, .478), (.115, .075, .050), 'steel'); rod(g, (5.845, -.075, .478), (5.845, .075, .478), .034, n=20, mat=W_); rod(g, (5.845, -.085, .478), (5.845, .085, .478), .017, n=6, mat=F_); plate(g, [(5.97, .505), (6.055, .492), (6.055, .462), (5.97, .452)], 0, .050, 'steel', .006); rod(g, (5.74, .035, .565), (5.90, .035, .545), .012, n=10, mat=F_); spring(g, (5.755, .035, .563), (5.875, .035, .548), .020, .0045, 9, K_)
    # lights: three-colour angle-of-attack box, taxi light above it
    g.loft([[(X-5.345+.045*k, y*c, 1.215+zz*c) for y, zz in ((-.052, -.115), (.052, -.115), (.060, -.10), (.060, .10), (.052, .115), (-.052, .115), (-.060, .10), (-.060, -.10))] for k, c in ((-1.1, .9), (-.9, 1), (.8, 1), (1, .95))], W_)
    for z, m in ((1.285, 'lampgreen'), (1.215, 'lampamber'), (1.145, 'lampred')): g.cyl(V(5.301, 0, z), V(5.285, 0, z), .034, n=20, mat=K_); g.cyl(V(5.2848, 0, z), V(5.2835, 0, z), .027, n=20, mat=m); g.grid([[V(5.285-.03*max(0, math.sin(t))**.5-.004, .036*math.cos(t), z+.036*math.sin(t)) for t in [math.pi*k/10 for k in range(11)]], [V(5.300, .036*math.cos(t), z+.036*math.sin(t)) for t in [math.pi*k/10 for k in range(11)]]], K_)
    with g.at(V(5.30, .115, 1.375), ry=math.pi/2): g.lathe([(.022, -.075), (.046, -.03), (.056, .02), (.056, .032), (.050, .032)], 24, F_, True, False); g.lathe([(.050, .028), (.03, .036), (0, .039)], 24, 'lampwarm', False, False)
    # hoses, wires, placards, tie-down rings, strap
    hose(g, [(5.40, .07, 1.44), (5.36, .10, 1.28), (5.37, .095, 1.10), (5.33, .10, .97), (5.36, .115, .84), (5.38, .150, .74), (5.41, .13, .56), (5.46, .10, .40), (5.49, .11, .31)], .0085); hose(g, [(5.40, -.07, 1.44), (5.37, -.10, 1.25), (5.34, -.10, 1.05), (5.40, -.10, .87), (5.43, -.150, .77), (5.46, -.12, .56), (5.48, -.10, .40), (5.49, -.11, .31)], .0085); hose(g, [(5.48, .06, 1.42), (5.51, .075, 1.2), (5.50, .085, .98), (5.56, .075, .92)], .006, F_); hose(g, [(5.35, .03, 1.09), (5.29, .05, 1.06), (5.29, .06, 1.0), (5.33, .05, 1.0)], .010, K_)
    [eye(g, (5.46, q*.165, .775), .028, .008) for q in (1, -1)]; [g.cbox(V(s, y, z), d, K_) for s, y, z, d in ((5.52, .0665, 1.00, (.055, .003, .032)), (5.40, .1365, .668, (.05, .004, .018)), (5.62, .0655, .578, (.055, .003, .020)))]; g.grid([[V(5.735+.006*k % .01, y, .83-.045*k) for y in (-.012, .012)] for k in range(7)], 'red'); g.grid([[V(5.739, y, .83-.045*k) for y in (.012, -.012)] for k in range(7)], 'red')
    for q in (1, -1): wheel(g, V(5.49, q*.190, .28), .28, .172, q, fine, 'wheelN'+('L' if q > 0 else 'R'))
    # launch bar: lowered to the shuttle at 0 degrees
    a, b = BAR0, BART; d = Vector((b[0]-a[0], b[1]-a[1])); L = d.length; d /= L; up = Vector((d.y, -d.x)) if d.x < 0 else Vector((-d.y, d.x)); up = up if up.y > 0 else -up
    with hinge(g, 'launchbar', V(a[0], 0, a[1]), V(a[0], 1, a[1]), bar):
        P = lambda q, y, h: V(a[0]+d.x*q*L+up.x*h, y, a[1]+d.y*q*L+up.y*h)
        def beam(q0, q1, w0, w1, h0, h1, m, e=0.): T = [(q0, w0, h0), (q1, w1, h1)]; g.loft([[P(q, y*w/2, z*h/2+e) for y, z in ((-1, -.7), (-.8, -1), (.8, -1), (1, -.7), (1, .7), (.8, 1), (-.8, 1), (-1, .7))] for q, w, h in T], m)
        for y in (1, -1): g.loft([[P(q, y*c+u*.013, h*z) for u, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, c, h in ((-.04, .092, .030), (.10, .088, .034), (.24, .045, .030))], W_); rod(g, (a[0], y*.070, a[1]), (a[0], y*.145, a[1]), .030, n=20); rod(g, (a[0], y*.145, a[1]), (a[0], y*.155, a[1]), .016, n=6, mat=F_)
        beam(.18, .72, .098, .072, .062, .050, W_); beam(.72, .845, .0725, .068, .0505, .048, K_); beam(.845, .965, .068, .062, .048, .044, W_); g.box(*sorted((P(.3, 0, 0)[0], P(.4, 0, 0)[0])), .046, .0485, P(.4, 0, 0)[2], P(.3, 0, 0)[2], K_) if 0 else None
        g.cyl(P(1., -.075, 0), P(1., .075, 0), .027, n=20, mat='steel'); [g.cyl(P(1., y*.075, 0), P(1., y*.088, 0), .033, n=20, mat='steel') for y in (1, -1)]; [g.cyl(P(q, -.052, 0), P(q, .052, 0), .008, n=8, mat=F_) for q in (.24, .30)]
    if holdback:                                                      # bar that holds the jet until the catapult fires; stays on the deck
        with hinge(g, 'holdback', V(6.03, 0, .478), V(6.03, 1, .478)):
            a, b = (6.03, 0, .478), (6.98, 0, .045); rod(g, a, b, .021, n=16, mat='steel'); bands(g, a, b, ((.0, .07, .036, 'steel'), (.12, .16, .032, F_), (.18, .60, .031, 'red'), (.60, .64, .035, F_), (.64, .90, .027, 'steel'), (.90, 1., .038, 'steel')), 18); g.cbox(V(7.0, 0, .040), (.13, .075, .055), 'steel'); eye(g, (6.40, .040, .312), .022, .005)
def nose_doors(g, fine):
    """left: the short door with the plane captain's name, right: two long doors, white inside with red edges"""
    a, b = 3.49, 4.24; zt, zb = 1.62, 1.355
    with g.part('doorNA', V((a+b)/2, .43, zt), (1, 0, 0)):
        P = [(a, .425, zt), (b, .425, zt), (b, .475, zb), (a, .475, zb)]; g.add([V(*p) for p in P]+[V(s, y+.022, z) for s, y, z in P], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'jetwhite'); g.add([V(s, y+.0225, z) for s, y, z in P], [(3, 2, 1, 0)], AC); g.add([V(s, y+.024, z) for s, y, z in ((a, .4735, zb+.012), (b, .4735, zb+.012), (b, .476, zb-.002), (a, .476, zb-.002))], [(3, 2, 1, 0)], 'red')
    for nm, a, b in (('NB', 3.84, 4.44), ('NR', 4.46, 5.72)):
        with g.part('door'+nm, V((a+b)/2, -.24, 1.45), (1, 0, 0)):
            y = -.245; z0, z1 = 1.155, 1.47; hole = [(4.62+.135*k, 4.735+.135*k) for k in range(7) if 4.735+.135*k < b-.05] if nm == 'NR' else []; g.box(X-b, X-a, y-.012, y-.008, z0, z1, AC) if not hole else [g.box(X-b, X-a, y-.012, y-.008, z0, z0+.035, AC), g.box(X-b, X-a, y-.012, y-.008, z0+.115, z1, AC)]
            f = lambda s0, s1, u, v, d=.012, m='jetwhite': g.box(X-s1, X-s0, y-.008, y+d, u, v, m); f(a, b, z0, z0+.018, .022); f(a, b, z1-.02, z1, .022); f(a, a+.02, z0, z1, .022); f(b-.02, b, z0, z1, .022); f(a, b, z0-.004, z0+.004, .024, 'red'); f(a-.003, a+.006, z0, z1, .024, 'red')
            if hole: f(a, b, z0+.115, z0+.135, .024); f(a, b, z0+.135, z1, .004); [f(s-.012, s+.012, z0, z0+.13, .020) for s in [hole[0][0]-.012]+[h[1]+.010 for h in hole]]; f(4.70, 4.92, z0+.17, z0+.24, .016); f(5.08, 5.35, z0+.18, z0+.25, .016)
            else: f(a, b, z0, z1, .004); g.cyl(V(4.12, y, 1.305), V(4.12, y+.022, 1.305), .112, n=32, mat='jetwhite'); g.cyl(V(4.12, y+.022, 1.305), V(4.12, y+.024, 1.305), .098, n=32, mat='greydark'); f(a+.05, a+.14, z0+.06, z0+.24, .018)
            for s in np.arange(a+.04, b-.02, .06): [g.cyl(V(s, y+.022, z), V(s, y+.0255, z), .004, n=6, mat='fitting') for z in (z0+.009, z1-.010)]
            for s in (a+.12, b-.12): rod(g, (s, y+.01, z1-.05), (s, y+.10, z1+.03), .011, n=8, mat='fitting')
def main_gear(g, fine, k):
    """left main gear: trunnion and leg, knuckle, trailing arm, shock strut, brake, wheel, linkage, inner door"""
    n = 28 if fine else 14; W_, F_, K_ = 'jetwhite', 'fitting', 'panelblack'; T, N, A = (10.52, .96, 1.36), (10.84, 1.23, .575), (11.45, 1.40, .405)
    with g.part('gearM.', V(10.52, .96, 1.33)):
        rod(g, (10.52, .74, 1.36), (10.52, 1.18, 1.36), .062, n=n); rod(g, T, N, .092, .080, n=n); bands(g, T, N, ((.16, .20, .104, W_), (.48, .54, .100, W_), (.80, .86, .096, W_), (.62, .635, .092, F_)), n); rod(g, (10.84, 1.09, .575), (10.84, 1.36, .575), .098, n=n); rod(g, (10.84, 1.075, .575), (10.84, 1.375, .575), .052, n=n, mat='steel'); bolts(g, (10.84, 1.36, .575), .075, 10, 'y', .008, .01)
        rod(g, N, A, .076, .070, n=n); bands(g, N, A, ((.52, .56, .086, F_), (.56, .60, .084, K_), (.84, .97, .088, W_)), n); rod(g, (11.45, 1.32, .405), (11.45, 1.78, .405), .042, n=n, mat=F_); rod(g, (11.45, 1.45, .405), (11.45, 1.60, .405), .200, n=n, mat='greydark'); rod(g, (11.45, 1.42, .405), (11.45, 1.45, .405), .16, n=n, mat=F_); [rod(g, (11.45+.135*math.cos(t), 1.405, .405+.135*math.sin(t)), (11.45+.135*math.cos(t), 1.45, .405+.135*math.sin(t)), .024, n=10, mat=F_) for t in [TAU*i/7 for i in range(7)]]
        a, b = (11.03, 1.02, 1.36), (11.24, 1.335, .56); rod(g, a, b, .040, n=n, mat='chrome'); bands(g, a, b, ((0, .60, .078, W_), (.30, .47, .0795, K_), (.58, .63, .088, W_), (.90, 1., .055, F_)), n); rod(g, (11.24, 1.25, .54), (11.24, 1.42, .54), .036, n=16, mat=F_)
        rod(g, (10.62, 1.06, 1.22), (10.80, 1.33, .72), .020, n=12); rod(g, (10.80, 1.33, .72), (11.02, 1.41, .62), .017, n=12); [rod(g, (s, y-.03, z), (s, y+.03, z), .030, n=14, mat=F_) for s, y, z in ((10.62, 1.06, 1.22), (10.80, 1.33, .72), (11.02, 1.41, .62))]; eye(g, (10.90, 1.30, .93), .040, .013); eye(g, (10.70, 1.16, .92), .032, .010)
        hose(g, [(10.60, .90, 1.32), (10.66, 1.10, 1.05), (10.78, 1.32, .80), (10.93, 1.38, .65), (11.15, 1.42, .56), (11.36, 1.46, .55)], .011); hose(g, [(10.58, .88, 1.30), (10.72, 1.00, 1.0), (10.95, 1.14, .74), (11.12, 1.28, .52), (11.34, 1.40, .30)], .009); hose(g, [(10.60, .98, 1.3), (10.75, 1.18, 1.0), (10.88, 1.28, .78), (11.0, 1.36, .70)], .007, F_)
        spring(g, (10.90, 1.40, .66), (11.10, 1.43, .60), .024, .005, 12); spring(g, (11.12, 1.44, .60), (11.30, 1.46, .545), .020, .005, 10, K_); g.cbox(V(10.72, 1.075, 1.04), (.10, .05, .07), W_); g.cbox(V(10.70, 1.09, .90), (.055, .06, .003), K_); g.cbox(V(11.12, 1.215, .98), (.05, .004, .06), 'red')
        wheel(g, V(11.45, 1.65, .405), .405, .285, 1, fine, 'wheelM.', True)
    P = [(10.17, 1.20), (10.17, 1.06), (10.27, .98), (10.18, .90), (10.28, .82), (10.20, .74), (10.42, .58), (10.62, .56), (10.72, .66), (10.84, .62), (12.42, .62), (12.50, .72), (12.42, .82), (12.50, .92), (12.40, 1.02), (12.40, 1.20)]
    with g.part('doorM.', V(11.2, .80, 1.19), (1, 0, 0)):
        plate(g, P, .775, .035, AC, .004, 'jetwhite'); m = len(P)
        for i in range(m-1):
            p, q = P[i], P[i+1]; c = (11.2, .92); u = Vector((c[0]-p[0], c[1]-p[1])).normalized()*.020; w = Vector((c[0]-q[0], c[1]-q[1])).normalized()*.020; g.add([V(p[0], .7945, p[1]), V(q[0], .7945, q[1]), V(q[0]+w.x, .7945, q[1]+w.y), V(p[0]+u.x, .7945, p[1]+u.y)], [(0, 1, 2, 3)], 'red'); g.add([V(p[0], .7945, p[1]), V(q[0], .7945, q[1]), V(q[0], .7570, q[1]), V(p[0], .7570, p[1])], [(0, 1, 2, 3)], 'red')
        for z in (.78, 1.06): g.box(X-12.30, X-10.36, .792, .812, z-.008, z+.008, 'jetwhite')
        for s in (10.55, 10.95, 11.35, 11.75, 12.15): g.box(X-s-.008, X-s+.008, .792, .806, .68, 1.16, 'jetwhite')
        for s in (10.45, 12.2): g.cbox(V(s, .82, .92), (.10, .05, .05), 'jetwhite'); rod(g, (s, .83, .92), (s, .98, 1.18), .014, n=10, mat=F_)

# ------------------------------------------------------------------ stores and small parts
def pylon(g, s0, y, toe, outer=False):
    with g.at(V(s0+1.2, y, 0), rz=R(-toe)), g.at((-(X-s0-1.2), -y, 0)):
        P = [(s0+.35, 2.20), (s0+.02, 1.98), (s0-.02, 1.90), (s0+.14, 1.80), (s0+.70, 1.735), (s0+2.10, 1.735), (s0+2.42, 1.86), (s0+2.62, 2.12), (s0+2.4, 2.20)] if not outer else [(s0+.30, 2.18), (s0+.10, 1.98), (s0+.22, 1.86), (s0+.7, 1.80), (s0+1.75, 1.80), (s0+2.05, 2.0), (s0+2.1, 2.18)]
        plate(g, P, y, .125 if not outer else .095, AC, .035); z = P[4][1]; [g.cbox(V(s0+q, y, z-.012), (.07, .035, .05), 'steel') for q in (.95, 1.70)]; [g.cyl(V(s0+q, y+e*.062, z-.02), V(s0+q, y+e*.062, z+.03), .012, n=8, mat='steel') for q in (.85, 1.80) for e in (-1, 1)]
def tank(g, s, y, z):
    """480-gallon drop tank, 5.4 m, nose at s"""
    T = [(0, .004), (.05, .035), (.2, .095), (.5, .178), (.9, .258), (1.4, .328), (1.9, .366), (2.3, .378), (3.3, .378), (3.8, .355), (4.3, .300), (4.8, .205), (5.15, .115), (5.38, .035), (5.42, .004)]
    with g.at((X-s, y, z)), g.view('tank'): g.loft([[(-a, r*math.cos(t), r*math.sin(t)) for t in [TAU*i/36 for i in range(36)]] for a, r in T], AC, True, True)
def pod(g):
    """targeting pod on the left cheek"""
    c = (1.47, 1.135); g.loft([[(X-s, c[0]+r*math.cos(t), c[1]+r*math.sin(t)) for t in [TAU*i/28 for i in range(28)]] for s, r in ((9.64, .02), (9.655, .07), (9.70, .115), (9.78, .150), (9.88, .165), (11.2, .165), (11.42, .150), (11.55, .12))], 'greylight'); [g.lathe_ if 0 else g.tube([V(s, c[0]+.1665*math.cos(t), c[1]+.1665*math.sin(t)) for t in [TAU*i/28 for i in range(29)]], .003, 5, 'panelblack') for s in (9.98, 10.32, 11.0)]; g.cbox(V(9.80, c[0], c[1]-.12), (.14, .17, .06), 'panelblack'); g.cyl(V(11.55, *c), V(11.60, *c), .10, n=20, mat='panelblack')
    plate(g, [(9.40, 1.42), (9.55, 1.31), (9.9, 1.27), (11.2, 1.27), (11.5, 1.32), (11.62, 1.42), (11.4, 1.50), (9.7, 1.52)], c[0]-.09, .16, AC, .045)
def blade(g, s, z, h, c0, c1, sweep, mat=AC, y=0., th=.022):
    P = [(s, z), (s+sweep, z+h), (s+sweep+c1, z+h), (s+c0, z)]; plate(g, P if h > 0 else P[::-1], y, th, mat, .010)
def details(g, fine, gear, ladder):
    """probes, aerials, gun port, vents, lights"""
    for q in (1, -1):
        y = q*side_at(2.60, 1.60); g.cyl(V(2.62, y*.98, 1.60), V(2.56, y+q*.085, 1.545), .020, .013, n=12, mat='panelblack'); g.cyl(V(2.60, y+q*.085, 1.545), V(2.40, y+q*.085, 1.545), .0125, .009, n=12, mat='panelblack'); g.cyl(V(2.40, y+q*.085, 1.545), V(2.34, y+q*.085, 1.545), .008, .005, n=10, mat='steel')
        y = q*side_at(2.36, 1.86); g.cyl(V(2.36, y*.99, 1.86), V(2.36, y+q*.012, 1.86), .055, n=24, mat='fitting'); g.cyl(V(2.36, y+q*.012, 1.86), V(2.36, y+q*.055, 1.86), .018, .010, n=12, mat='steel'); g.cyl(V(2.36, y+q*.05, 1.86), V(2.42, y+q*.05, 1.855), .008, n=8, mat='steel')
        y = q*(side_at(2.3, 2.03)+.003); g.grid([[V(s, q*(side_at(s, z)+.004), z) for s in (2.05, 2.2, 2.35, 2.52)] for z in (2.005, 2.055)], 'lampform', flip=q > 0); g.grid([[V(s, q*(trunk_y(s, z)+.004), z) for s in (13.85, 14.0, 14.2, 14.35)] for z in (2.10, 2.15)], 'lampform', flip=q > 0)
        g.cbox(V(6.95, q*1.575, 2.245), (.12, .012, .030), 'lampred' if q > 0 else 'lampgreen')
    f = lambda s, u, w, h: V(s, u*w, top_at(s, u*w)+h*(1-u*u)); G = ((1.80, .040, .022), (1.83, .062, .048), (1.95, .080, .060), (2.2, .082, .054), (2.5, .060, .024), (2.75, .03, .001)); g.grid([[f(s, -1+i/6, w, h) for i in range(13)] for s, w, h in G], AC, flip=True); g.add([f(1.797, -1+i/6, .036, .020) for i in range(13)], [tuple(range(13))], 'dark'); g.cyl(V(1.79, 0, top_at(1.8, 0)+.004), V(1.9, 0, top_at(1.9, 0)+.004), .016, n=12, mat='steel')
    for y in (-.15, -.075, 0, .075, .15): blade(g, 2.90, top_at(2.95, y)-.006, .040, .27, .20, .05, y=y, th=.007)
    blade(g, 10.75, 2.995, .30, .36, .17, .16); blade(g, 7.9, 3.10, .10, .22, .13, .06); blade(g, 6.94, 1.455, -.31, .24, .19, .05, 'panelblack'); blade(g, 13.0, 1.19, -.16, .24, .14, .08)
    g.ball(V(9.3, 0, 3.065), .055, 16, 'greylight', 0, .5); g.cyl(V(8.6, 0, 3.095), V(8.6, 0, 3.125), .035, .028, n=16, mat='lampred')
    if ladder:                                                       # folds out of the left extension
        a0, a1, b0, b1 = V(6.10, 1.05, 2.20), V(6.42, 1.05, 2.20), V(5.98, 1.62, .06), V(6.54, 1.62, .06); [g.cyl(a, b, .020, n=10, mat='jetwhite') for a, b in ((a0, b0), (a1, b1))]
        for k in range(8): t = (k+.6)/8; p, q = Vector(a0).lerp(Vector(b0), t), Vector(a1).lerp(Vector(b1), t); g.cyl(p, q, .017, n=8, mat='yellow'); 
        g.cyl(V(6.26, 1.0, 1.55), V(6.26, .62, 1.52), .014, n=8, mat='jetwhite'); [g.cbox(tuple(Vector(b)+Vector((0, 0, -.03))), (.07, .07, .05), 'rubber') for b in (b0, b1)]
def trunk_y(s, z): yc, w, zc, h, k, e, f = table(NAC, s); return yc+w*max(0., 1-min(1., abs(z-zc)/h)**e)**(1/e)+k*(z-zc)
def side(g, half, s0, s1, z0, z1, cell, q, eps=.0035, n=5):
    """marking on a flank; half(s, z) = distance of the skin from the centre plane; reads correctly from outside on both sides"""
    def f(a, b): s, z = s0+(s1-s0)*(a if q > 0 else 1-a), z0+(z1-z0)*b; return V(s, q*(half(s, z)+eps), z)
    lay(g, f, cell, n, n)
SKINS = {'acgrey': AC, 'red': AC+'_red', 'greydark': AC+'_dark', 'green': AC+'_green'}
MK = 'f18mark'                                                           # markings: same surface, other paint
for m_ in (*SKINS.values(), MK): meshkit.PROJ[m_] = meshkit.PROJ[AC]

def f18(fine=False, folded=False, gear=True, hot=False, flap=0, slat=0, ail=0, stab=0, rud=0, stores=1, tail='acgrey', modex='301', crew=True, badge='badge1', chains=False, canopy=0, hook=0, bar=None, ladder=False):
    """angles in degrees; flap: trailing edge down, slat: leading edge down, stab: trailing edge up; bar: launch bar, 0 = down in the shuttle"""
    g = Geo(rest=True); airframe(g, fine, gear); canopy_(g, canopy, fine); cockpit(g, crew, fine=fine); details(g, fine, gear, ladder); bar = (0 if fine else -60) if bar is None else bar          # negative = up
    if gear:
        with g.part('gearN', V(5.43, 0, 1.515), (0, 1, 0)): nose_gear(g, fine, bar, fine)
        nose_doors(g, fine)
    for q in (1, -1):
        with g.at(sc=(1, q, 1)):
            I = wings(g, fine, folded, flap, slat, ail, tail); tail_(g, fine, AC, stab, rud, q); [pylon(g, a, y, t, o) for a, y, t, o in ((10.35, 2.27, 4, False), (10.75, 3.40, 4, False))]
            with g.part('nozzle.', V(16.80, .452, 2.135), (1, 0, 0)): nozzle(g, X-16.80, .452, 2.135, hot, fine)
            if gear: main_gear(g, fine, q)
            if stores:
                with g.at((0, 0, 0)):
                    if not folded: missile(g, V(11.75, 6.50, 1.945), 3.0, .0635, .125, 'greylight')
                if stores in (1, 2): missile(g, V(12.0, 3.40, 1.60), 3.66, .089, .17, 'greylight')
                if stores == 2: bomb(g, V(11.75, 2.27, 1.52))
                if stores == 3: tank(g, 9.0, 2.27, 1.33)
    pod(g) if stores in (1, 2) else None
    tank(g, 6.12, 0, .80); plate(g, [(7.15, 1.46), (7.35, 1.30), (7.5, 1.15), (10.6, 1.15), (10.9, 1.24), (7.6, 1.46)], 0, .13, AC, .03) if gear else plate(g, [(7.3, 1.46), (7.5, 1.15), (10.6, 1.15), (10.9, 1.24), (7.6, 1.46)], 0, .13, AC, .03)
    with hinge(g, 'hook', V(14.85, 0, 1.42), V(14.85, 1, 1.42), -hook):
        a, b = (14.85, 0, 1.44), (17.36, 0, 1.775); rod(g, a, b, .040, .034, n=20, mat='greylight'); bands(g, a, b, ((0, .06, .062, 'jetwhite'), (.40, .42, .046, 'fitting'), (.72, .77, .0425, 'orange'), (.95, .985, .052, 'jetwhite')), 20); g.ball(V(17.38, 0, 1.775), .062, 18, 'jetwhite'); g.loft([[(X-17.36-.09*u, y*.062, 1.775+z*.05*(1-.3*u)-.04*u) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for u in (0, .5, 1)], 'steel')
    # markings that differ per aircraft (star, NAVY and ship's name are painted on the skin)
    n0 = len(g.f); sq = badge[-1]; cag = tail != 'acgrey'
    for q in (1, -1):
        for i, d in enumerate(modex): k = i if q > 0 else len(modex)-1-i; side(g, side_at, 2.66+k*.228, 2.873+k*.228, 1.885, 2.311, MARK[d], q, n=10)
        with g.at(sc=(1, q, 1)), g.view('fin'), g.at((0, FIN_Y, FIN_Z), rx=R(90-CANT)):
            on = lambda s0, s1, y0, y1, cell, u, lean=.24: lay(g, lambda a, b: on_wing(FIN, X, (s1-(s1-s0)*a if u > 0 else s0+(s1-s0)*a)+lean*(y1-y0)*b*2.2, y0+(y1-y0)*b, u, .0025), cell, 10, 8)
            for u in (1, -1):
                on(14.18, 15.24, 1.20, 1.75, MARK['code'], u)
                if u < 0 or cag: on(13.62, 14.82, .10, 1.12, MARK[('crest' if cag else 'low')+sq], u, .10)
                for i, d in enumerate(modex[1:]): k = i if (u < 0) == (q > 0) else 1-i; on(15.02+k*.115, 15.125+k*.115, 2.01, 2.21, MARK[d], u)
        if cag: side(g, side_at, 7.7, 9.3, 2.75, 2.94, MARK['unit'+sq], q, n=12)
    for f in range(n0, len(g.f)): g.m[f] = MK
    if chains:                                                       # tie-down chains to the deck, chocks
        from aircraft import chain
        for q in (1, -1):
            for a, b in ((V(10.70, q*1.2, .92), V(8.9, q*2.9, .02)), (V(10.90, q*1.32, .93), V(13.2, q*2.9, .02)), (V(5.46, q*.19, .775), V(3.9, q*1.5, .02)), (V(5.46, q*.19, .775), V(7.1, q*1.5, .02))): chain(g, a, b); d = (Vector(b)-Vector(a)).normalized(); c = Vector(b)-d*.45; g.cyl(c-d*.13, c+d*.13, .035, n=8, mat='gearyellow')
            for s in (11.00, 11.90): g.prism([(X-s-.10, q*1.65-.24), (X-s+.10, q*1.65-.24), (X-s+.10, q*1.65+.24), (X-s-.10, q*1.65+.24)], 0, .17, 'gearyellow', poly1=[(X-s-.05, q*1.65-.24), (X-s+.05, q*1.65-.24), (X-s+.05, q*1.65+.24), (X-s-.05, q*1.65+.24)])
            [g.cyl(V(10.9, q*1.65+e, .07), V(12.0, q*1.65+e, .07), .018, n=6, mat='steel') for e in (-.27, .27)]
    if tail != 'acgrey': g.m = [SKINS[tail] if m == AC else m for m in g.m]
    return g

if __name__ == '__main__':                                                 # python 6_code/planes/hornet.py: fails when seat, fittings or pilot come too near to the glass, or out of it
    import itertools, crew, motion; from mathutils.bvhtree import BVHTree
    g = Geo(); canopy_(g, 0, True); T = BVHTree.FromPolygons(g.v, [f for f, m in zip(g.f, g.m) if m == 'canopy']); worst = {}
    def near(what, V, least):
        """smallest distance from the points V to the glass, negative outside it"""
        V = np.array(V, float); V = V[(X-V[:, 0] > S0) & (X-V[:, 0] < S1) & (V[:, 2] > Z_(X-V[:, 0])-.02)]; w, h, z, _ = shell(X-V[:, 0]); d = np.array([T.find_nearest(v)[3] for v in V])*np.where((V[:, 1]/w)**2+((V[:, 2]-z)/h)**2 < 1, 1, -1)
        i = int(np.argmin(d)); worst[what] = min(worst.get(what, (1e9,)), (d[i]*1000, least, *(round(q, 3) for q in (X-V[i, 0], *V[i, 1:]))))
    s0, z0 = PEL; g = Geo(); eject(g, X-s0, z0); near('seat', [v for v in g.v if v[2] < 3.2 or abs(v[1]) < .15], 40); near('canopy breakers', [v for v in g.v if v[2] >= 3.2 and abs(v[1]) >= .15], 40)
    g = Geo(); cockpit(g, True, False); V = np.array(g.v); near('fittings behind the seat', V[(V[:, 0] < X-5.7) & (np.abs(V[:, 1]) < foot(X-V[:, 0])-.02)], 8); near('head-up display and panel', V[(V[:, 0] > X-4.8) & (np.abs(V[:, 1]) < .30)], 20)
    def fly(what, **k): v = crew.pilot(**k)[1]; near('pilot '+what, v+(X-s0, 0, z0), 30)
    for y, p, r, l in itertools.product((-1.3, 0, 1.3), (-.35, 0, .6), (-.3, 0, 1.12), (-.4, 0, .4)): fly('looking about', yaw=y, pitch=p, press=r, lean=l, shake=1., t=y+3*p)
    for k in ('salute', 'grip', 'thumb'): [fly(k, **{k: q}) for q in (.25, .5, .75, 1.)+((-.5, -1.) if k == 'thumb' else ())]
    [fly('on the catapult', **motion.pilot_launch(t)) for t in np.arange(-16, 9, .25)]; [fly('in formation', **motion.pilot_formation(t, q)) for t in np.arange(0, 28, .5) for q in (-1, 1)]
    A, B = (loop(k=.001, f=0)[:i+1] for loop, i, _, _ in (pane(-1, .072, .014, .018, 14, .0125), pane(1, .033, .024, .045, 14, .0125))); u = np.linspace(0, len(B)-1, 20000); B = np.stack([np.interp(u, np.arange(len(B)), c) for c in B.T], 1); d = [np.linalg.norm(B-p, axis=1).min()*1000 for p in A]
    print('seal gap between bow and canopy: %.1f to %.1f mm from the top to the foot' % (min(d), max(d))); assert max(d)-min(d) < 1.5 and min(d) > 6, 'the seal gap is not even'
    for k, q in worst.items(): print('%-28s %6.1f mm (at least %d)   station %.3f  y %.3f  z %.3f' % (k, *q))
    bad = [k for k, q in worst.items() if q[0] < q[1]]; assert not bad, ('too near to the glass', bad); print('everything in the cockpit is clear of the glass')
