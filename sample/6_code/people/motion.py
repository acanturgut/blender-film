"""How the flight-deck crew moves. Feet are planted in the world and roll from heel to toe without sliding; the hips travel over them, legs are solved to fit, trunk and arms follow with delay,
eyes move before the head and the head before the shoulders. clip(name, t, seed) plays a library of deck work. Pure numpy; every person is a function of time."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math
import numpy as np
import crew
from crew import vec, POSE, OFF, SIZE, AT, NP, NB, IX, TAU, HAND, ss, unit, both, rot
V = {k: vec(p) for k, p in POSE.items()}; rad = math.radians; wrap = lambda a: (a+math.pi) % TAU-math.pi
Rz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.]])

# ---- small tools: easing, blending along arcs, soft noise
DELAY = np.zeros(NP)
for k, d in dict(pelvisE=0., chestE=.02, headE=-.07, cl=.015, ua=.03, fa=.075, ha=.12, tw=.09, th=0., sh=.02, ft=.03, h=.13, sp=.13, face=-.10).items():
    for q in ([k] if k in OFF else [k+'L', k+'R']): DELAY[AT[q]] = d
def ease(x): x = np.clip(x, 0, 1); return x**3*(10-15*x+6*x*x)+.055*np.sin(math.pi*np.clip(x*1.25-.25, 0, 1))*x
LIMB = np.array([[OFF[k]+i for i in range(3)] for k in OFF if k[:-1] in crew.DIRB])
def swing(a, b, w):
    """limb directions travel along the arc between two poses; along the straight line a hand that turns over would flip within one picture"""
    a, b = unit(a), unit(b); q = np.arccos(np.clip((a*b).sum(-1, keepdims=True), -.9995, .9995)); return (np.sin((1-w)*q)*a+np.sin(w*q)*b)/np.sin(q)
def mixed(A, B, w):
    """blend of two pose vectors; w = number or one weight for every entry"""
    w = np.broadcast_to(np.asarray(w, float), (NP,)); Y = A+(B-A)*w; Y[LIMB] = swing(A[LIMB], B[LIMB], w[LIMB[:, :1]]); return Y
as_vec = lambda p: p if not isinstance(p, str) else mirror(as_vec(p[1:])) if p[0] == '-' else V[p] if p in V else more(p)
def track(keys, t, creep=0.):
    """keys: (time the move starts, pose, seconds it takes, which part of the body: '' = all of it). creep: how far a pose drifts on after it is reached, so that nobody ever freezes"""
    X = as_vec(keys[0][1]).copy()
    for t0, p, d, *part in keys[1:]:
        if t > t0-.13:
            x = (t-t0-DELAY*min(1., d/.5))/d; w = ease(x)
            if creep: w = w+creep*(1-np.exp(-np.maximum(x-1, 0)*d/.8))
            X = mixed(X, as_vec(p), w*PART[part[0]] if part and part[0] else w)
    return X.copy()
def add(X, k, v): X[AT[k]] += v; return X
def bump(t, c, w): """a short push around time c"""; return math.exp(-((t-c)/w)**2)
def smooth(t, s, f):
    """soft random curve, -1..1"""
    x = t*f+s*17.3; i = math.floor(x); w = x-i; w = w*w*w*(10-15*w+6*w*w); h = lambda n: math.modf(abs(math.sin(n*127.1+s*311.7)*43758.5453))[0]*2-1; return h(i)*(1-w)+h(i+1)*w
def wob(t, T, f, k):
    """noise of about f swings a second that repeats after T seconds"""
    n = max(1, round(f*T)); return sum(math.sin(TAU*(n+j)*t/T+k*(12.9+7.7*j)+j*j)*a for j, a in ((0, .5), (1, .4), (max(2, n//2+1), .28)))
def alive(X, t, s, still=1., wind=.05):
    """breathing, balance, weight on one leg then the other, buffeting by the wind; for poses that stand on their own (clips bring their own)"""
    br = math.sin(TAU*t*.27+s*5); w = smooth(t, s, .16)*still; q = smooth(t, s+3, .55)*still; g = smooth(t, s+5, 1.7); add(X, 'pelvisE', (.045*w+.006*q, .010*q, .05*smooth(t, s+7, .13)*still)); add(X, 'chestE', (-.05*w, -.012*br+.012*g+wind, .06*smooth(t, s+9, .2)*still)); add(X, 'thL', (0, -.035*w, 0)); add(X, 'thR', (0, -.035*w, 0)); add(X, 'shL', (-.035*max(0, w), 0, 0)); add(X, 'shR', (-.035*max(0, -w), 0, 0)); add(X, 'headE', (.02*q, .012*g, .03*smooth(t, s+11, .35)*still)); X[AT['face']] += (.12*smooth(t, s+15, .5), .05*smooth(t, s+16, .4), .06+.9*blink(t, s), 0, .05*w, -.1)
    for S, k in (('L', 11), ('R', 13)): a = smooth(t, s+k, .4); add(X, 'cl'+S, (.018*br, .01*a)); add(X, 'ua'+S, (.045*a, .02*g, .02*br)); add(X, 'fa'+S, (.06*smooth(t, s+k+1, .5), .03*a, 0)); add(X, 'h'+S, 5*smooth(t, s+k+2, .7))
    return X
def blink(t, s):
    """eyelids close for a sixth of a second every two to five seconds"""
    i = math.floor(t/3.1); u = t/3.1-i-.15-.6*(math.modf(abs(math.sin((i+1)*91.7+s*7.3)*4375.85))[0]); return max(0., 1-abs(u*3.1/.085))
def look(X, yaw, pitch=0., w=1.):
    """turn towards something: eyes first, then neck, then shoulders"""
    yaw = max(-1.5, min(1.5, yaw)); X[AT['face']][:2] += (.14*yaw*w, -.22*pitch*w); add(X, 'headE', (.06*math.sin(yaw)*w, pitch*.78*w, yaw*.56*w)); add(X, 'chestE', (0, 0, yaw*.20*w)); add(X, 'pelvisE', (0, 0, yaw*.09*w)); return X

# ---- feet and legs
_S = {}
def ref(): return crew.human_J()
def frame_of(J):
    """boots and leg measures of one skeleton"""
    k = J.tobytes()
    if k not in _S:
        b = crew.bones(J); q = {}
        for s in 'lr': a = J[IX['foot_'+s]]; fw = b['H']['fw'+s]; d = b['D']['foot_'+s]; q[s] = dict(up=np.array([0, 0, a[2]]), ax=np.cross([0, 0, 1.], fw), heel=fw*-.075, ball=J[IX['ball_'+s]]-a*[1, 1, 0], dir=d, toe=math.atan2(fw[1], fw[0]), pit=math.asin(d[2]), hip=J[IX['thigh_'+s]]-J[0], ankle=a, pts=[np.array([(a_@fw, a_[2]) for i, a_ in b['sole'][s] if i == IX[n+s]]).T for n in ('foot_', 'ball_')], bz=((J[IX['ball_'+s]]-a)@fw, (J[IX['ball_'+s]]-a)[2]))
        q['th'], q['sh'] = b['len']['th'], b['len']['sh']; q['H'] = q['th']+q['sh']+J[IX['foot_l']][2]+J[0][2]-J[IX['thigh_l']][2]; q['k'] = (q['th']+q['sh'])/.8733; _S[k] = q
    return _S[k]
def under(q, th):
    """height of the lowest point of a boot over its ankle when it is tipped by th; the toes bend as in crew.fk"""
    sn, cs = math.sin(th), math.cos(th); f = th+min(1.15, max(0., -math.asin(sn)-.03)); (fx, fz), (tx, tz) = q['pts']; return min((fx*sn+fz*cs).min(), q['bz'][0]*sn+q['bz'][1]*cs+(tx*math.sin(f)+tz*math.cos(f)).min())
def sole(q, G, psi, th):
    """ankle and direction of a boot that stands on spot G and rolls over its heel (th > 0, toes up) or its ball (th < 0)"""
    p = q['heel'] if th > 0 else q['ball']; R = rot(q['ax'], -th); Z = Rz(psi); A = np.array([G[0], G[1], 0.])+Z@(p+R@(q['up']-p)); A[2] = -under(q, th); return A, Z@(R@q['dir'])
def stance(X, J):
    """a standing, kneeling or crouching pose as hip position and foot spots (spot, heading, roll, height over the deck, where the knee points)"""
    X = crew.settle(as_vec(X), J); R, P = crew.fk(X, J); P = P[0]; Q = frame_of(J); F = {}; drop = 0.
    for s in 'lr':
        w = crew.unit(X[AT['ft'+s.upper()]]); q = Q[s]; back = w[2] < -.9 and w[0] < 0; psi = wrap(math.atan2(*(w[1::-1]*(-1 if back else 1)))-q['toe']); th = (math.atan2(w[2], (-1 if back else 1)*math.hypot(w[0], w[1])))-q['pit']; th = wrap(th); th = 0. if abs(th) < .06 else th; A, _ = sole(q, (0, 0), psi, th); a, k, o = P[IX['foot_'+s]], P[IX['calf_'+s]], P[IX['thigh_'+s]]; e = unit(a-o); e = k-o-e*((k-o)@e); F[s] = (a[:2]-A[:2], psi, th, a[2]-A[2] if abs(th) > .06 else 0., e/(np.linalg.norm(e)+.02))
        d = a-o; D = np.linalg.norm(d); drop = max(drop, D-.996*(Q['th']+Q['sh']) if D > .93*(Q['th']+Q['sh']) else 0.)
    return P[0]-[0, 0, drop], F
def boots(J, F):
    """plants (spot, heading, roll, height, knee) -> what legs() needs"""
    q = frame_of(J); return {s: (lambda K: (K[0]+[0, 0, c], K[1], c, m))(sole(q[s], G, f, th)) for s, (G, f, th, c, m) in F.items()}
def legs(X, J, p, h, F, go=1.):
    """solve both legs between the hips and the boots; F = {side: (ankle, direction, clearance, where the knee points)} in the world -> pose vector (changed in place), offsets of the body's origin. Standing (go = 0) the knees keep the direction of the stance, walking they follow the boots"""
    Q = frame_of(J); Z = Rz(-h); R0 = crew.euler(X[AT['pelvisE']][None])[0]; a, b = Q['th'], Q['sh']; low = []
    for s in 'lr':
        A, w, c, m0 = F[s]; S = s.upper(); hip = R0@Q[s]['hip']; d = Z@(A-p)-hip; D = np.linalg.norm(d); d = d/D; M = a+b; w = Z@w; D = D if D < .990*M else .990*M+.0095*M*(1-math.exp(-(D-.990*M)/(.0095*M))); f = unit(np.array([w[0], w[1], 0]) if w[2] > -.93 else np.array([1., 0, 0])); m = unit(f*.62+R0[:, 0]*.38+[0, .10 if s == 'l' else -.10, 0]); m = unit(m*(1.02 if m0 is None else go+.02)+(0 if m0 is None else Z@m0*(1-go))); m = unit(m-d*(m@d)); q = np.clip((a*a+D*D-b*b)/(2*a*D), -1, 1); u = d*q+m*math.sqrt(1-q*q); X[AT['th'+S]] = u; X[AT['sh'+S]] = unit(d*D-u*a); X[AT['ft'+S]] = w; low += [c+.05*go, p[2]+hip[2]+d[2]*D+under(Q[s], math.atan2(w[2], math.hypot(w[0], w[1])*(1 if w[0]*R0[0, 0]+w[1]*R0[1, 0] > 0 else -1))-Q[s]['pit']), p[2]+hip[2]+u[2]*a-.057]
    X[OFF['lift']] = min(low);          # the hips are where they are wanted, or a little lower when a leg is at its end
    o = p-Rz(h)@(J[0]*[1, 1, 0]); return X, o[0], o[1]
def planted(X):
    """the same pose with soft knees, exactly as the clips begin and end it"""
    J = ref(); X = X.copy(); p, F = stance(X, J); return legs(X, J, p, 0., boots(J, F), 0.)[0]
V.update({k: planted(X) for k, X in V.items()})

# ---- walking: everything is a function of the ground covered, so nothing slides whatever the speed
STYLE = dict(
    walk=dict(L=.71, v=1.35, duty=.61, wd=.082, hs=20, to=50, lift=.045, drop=.027, bob=.017, sway=.022, roll=.065, py=.085, cy=.15, lean=(.03, .03), arm=.40, bias=.03, el=(.26, .34), out=.15, hang=0., fw=0.40, ta=.75),
    jog=dict(L=1.12, v=2.9, duty=.375, wd=.050, hs=3, to=48, lift=.19, drop=.088, bob=-.034, sway=.012, roll=.055, py=.11, cy=.26, lean=(.09, .08), arm=.62, bias=-.16, el=(1.45, .22), out=.20, hang=0., fw=0.37, ta=.85),
    dash=dict(L=1.16, v=3.6, duty=.35, wd=.070, hs=0, to=50, lift=.20, drop=.185, bob=-.026, sway=.015, roll=.05, py=.13, cy=.24, lean=(.42, .34), arm=.62, bias=.10, el=(1.35, .25), out=.26, hang=.5, fw=0.36, ta=.70),
    crouch=dict(L=.50, v=1.05, duty=.63, wd=.105, hs=8, to=34, lift=.050, drop=.255, bob=.010, sway=.026, roll=.045, py=.08, cy=.12, lean=(.52, .42), arm=.26, bias=.34, el=(.62, .22), out=.22, hang=.9, fw=0.46, ta=.55),
    wind=dict(L=.54, v=.95, duty=.64, wd=.100, hs=12, to=44, lift=.040, drop=.062, bob=.012, sway=.028, roll=.055, py=.08, cy=.10, lean=(.17, .13), arm=.22, bias=.06, el=(.42, .20), out=.20, hang=.4, fw=0.42, ta=.7),
    load=dict(L=.60, v=1.10, duty=.635, wd=.095, hs=15, to=45, lift=.040, drop=.048, bob=.014, sway=.030, roll=.06, py=.07, cy=.08, lean=(.05, .06), arm=.26, bias=.03, el=(.30, .25), out=.17, hang=.2, fw=0.42, ta=.7),
    push=dict(L=.56, v=.95, duty=.66, wd=.095, hs=6, to=52, lift=.040, drop=.105, bob=.008, sway=.020, roll=.04, py=.09, cy=.05, lean=(.34, .16), arm=.05, bias=.5, el=(.5, .1), out=.15, hang=.3, fw=0.36, ta=.9),
    drag=dict(L=.48, v=.80, duty=.67, wd=.105, hs=6, to=50, lift=.040, drop=.115, bob=.008, sway=.030, roll=.05, py=.10, cy=.08, lean=(.36, .20), arm=.05, bias=.5, el=(.5, .1), out=.15, hang=.3, fw=0.38, ta=.9))
def roll(st, u, first=False, last=False):
    """pitch of the boot over the stance (0..1): heel strike, flat, heel off"""
    a = 0. if first else rad(st['hs'])*max(0., 1-u/.17)**1.5; b = 0. if last else rad(st['to'])*max(0., (u-.58)/.42)**2.1; return a-b
def tread(st, q, s, l, P):
    """one boot at travelled distance s; P = its plants (spot, heading, distance at landing, at lift-off) -> ankle, direction, clearance"""
    i = max([0]+[k for k in range(len(P)) if P[k][2] <= s]); W = 2*st['duty']*l; k = min(1., l/st['L'])
    def th(p, x): f, e = p[2] == -9e9, p[3] == 9e9; return k*roll(st, 1-(min(p[3], 9e3)-x)/W if f else (x-p[2])/W, f, e)*(ss(0, min(p[3], .3*l), x) if f else 1.)
    G, psi, s0, s1 = P[i]
    if s <= s1 or i == len(P)-1: A, w = sole(q, G, psi, th(P[i], s)); return A, w, 0., None
    N = P[i+1]; D = max(N[2]-s1, 1e-6); x = (s-s1)/D; e = .01*l; t1, t2 = th(P[i], s1), th(N, N[2]); w1, w2 = (t1-th(P[i], s1-e))/e*D, (th(N, N[2]+e)-t2)/e*D; g = x*x*x*(10-15*x+6*x*x); far = min(1., math.dist(G, N[0])/(1.2*l)+.12)
    a = t1*(1-g)+t2*g+.42*w1*(x-x**3*(6-8*x+3*x*x))+w2*(-x**3*(4-7*x+3*x*x)); c = (st['lift']*k*(5.6*x*(1-x)**1.5)**1.3+.014*(4*x*(1-x))**2)*far; A, w = sole(q, np.asarray(G)*(1-g)+np.asarray(N[0])*g, psi+wrap(N[1]-psi)*g, a); return A+[0, 0, c], w, c, None          # the spot itself travels from rest to rest: nothing drags
def carriage(X, st, ph, w=1., k=1., arms=1., head=1.):
    """trunk and arms at step phase ph (left boot under the body at even numbers), laid over pose X with weight w"""
    c, f, f2, f3 = math.cos(math.pi*ph), -math.sin(math.pi*ph), -math.sin(math.pi*(ph-.10)), -math.sin(math.pi*(ph-.20)); Y = X.copy(); lp, lc = st['lean']; pit = lp+lc; b2 = math.cos(TAU*(ph-.12))
    Y[AT['pelvisE']] = (st['roll']*c*k, lp+.012*b2*k, -st['py']*f*k); Y[AT['chestE']] = (-st['roll']*1.05*c*k, lc-.016*b2*k, (st['py']+st['cy'])*f2*k); Y[AT['headE']] = (.02*c*k, -pit*head+.010*b2*k, -(st['cy'])*f2*k*.9)
    if arms:
        both_ = arms if isinstance(arms, tuple) else (arms, arms)
        for S, sg, g, arms in (('L', 1, -f3, both_[0]), ('R', -1, f3, both_[1])):
            a = st['bias']+st['arm']*k*g*(1.12 if g < 0 else .92); e = a+st['el'][0]+st['el'][1]*k*max(0., g)**1.2+.10*k*(1-abs(g)); h = st['hang']; o = st['out']; run = st['el'][0] > 1; Y[AT['ua'+S]] = unit(np.array([math.sin(a)-.02, sg*(o+.03*abs(g)), -math.cos(a)])); Y[AT['fa'+S]] = unit(np.array([math.sin(e), sg*(-.12-.20*max(0, g) if run else .02-.10*max(0, g)), -math.cos(e)])); Y[AT['ha'+S]] = unit(np.array([math.sin(e+.10-.25*g), sg*-.07, -math.cos(e+.10-.25*g)])); Y[AT['h'+S]] = np.array(HAND['relax'])*(1.75 if run else 1.15+.12*g); Y[AT['tw'+S]] = 0; Y[AT['cl'+S]] = (.03 if run else 0., .10*g*k)
            if arms < 1: q = [i for n in ('ua', 'fa', 'ha', 'h', 'tw', 'cl') for i in range(*AT[n+S].indices(NP))]; m = np.zeros(NP); m[q] = 1-arms; Y = mixed(Y, X, m)
    return mixed(X, Y, w) if w < 1 else Y
def steady(style, s, J, sway=True):
    """endless straight walk after s metres -> pose vector, offset ahead, offset to the side"""
    st = STYLE[style] if isinstance(style, str) else style; Q = frame_of(J); l = st['L']*Q['k']; ph = s/l; a, b = 2*st['duty']*st['fw'], 2*st['duty']*(1-st['fw']); F = {}; n = math.floor(ph)
    for o, sd in ((0, 'l'), (1, 'r')): sg = 1-2*o; P = [((k*l-Q[sd]['ankle'][0]*0, sg*st['wd']*Q['k']), 0., (k-a)*l, (k+b)*l) for k in range(n-3, n+5) if (k-o) % 2 == 0]; F[sd] = tread(st, Q[sd], s, l, P)
    X = carriage(V['stand']*0+vec({}), st, ph); p = np.array([s+.35*st['duty']*.08*l*0-.010*math.sin(TAU*ph), st['sway']*math.cos(math.pi*(ph-.04)) if sway else 0., Q['H']-st['drop']*Q['k']+st['bob']*math.cos(TAU*(ph-.08))]); return legs(X, J, p, 0., F)
def gait(u, run=False, amp=1., J=None):
    """pose vectors for phases u of the two-step cycle (left boot under the body at 0)"""
    st = dict(STYLE['jog' if run else 'walk']); J = ref() if J is None else J; st = st if amp == 1. else {**st, **{k: st[k]*amp for k in ('arm', 'roll', 'py', 'cy', 'bob')}, 'L': st['L']*max(.2, amp)}; return np.array([steady(st, 2*st['L']*frame_of(J)['k']*x, J, False)[0] for x in np.atleast_1d(u)])
def cycle(run=False): return 2*STYLE['jog' if run else 'walk']['L']*frame_of(ref())['k']
def phase(dist, run=False):
    """phase of the step cycle after walking a distance"""
    return np.asarray(dist)/cycle(run)

# ---- more poses; the last two entries say where the palms look
def palm(X, J, S, n):
    """twist forearm and hand until the palm looks along n"""
    s = S.lower(); pn = crew.bones(J)['H']['palm'+s]; w = unit(X[AT['ha'+S]]); n = np.asarray(n, float); n = unit(n-w*(n@w)); X[AT['tw'+S]] = 0
    for _ in range(3): c = crew.fk(X, J)[0][0, IX['hand_'+s]]@pn; X[AT['tw'+S]] = np.clip(X[AT['tw'+S]]+math.atan2(np.cross(c, n)@w, c@n)/1.35, -1.9, 1.9)
    return X
WIDE = {'thL': (.04, .15, -1), 'shL': (-.06, .02, -1), 'thR': (.02, -.14, -1), 'shR': (-.07, -.02, -1)}; UP2 = (.0, .0, .0)
KNEEL = {k: v for k, v in POSE['kneel'].items() if k[:2] in ('th', 'sh', 'ft')}; SQUAT = {'thL': (.90, .36, -.10), 'thR': (.82, -.44, -.22), 'shL': (-.50, -.02, -.86), 'shR': (-.62, .04, -.78), 'ftR': (.66, -.10, -.74)}; BENT = {'thL': (.62, .20, -.76), 'shL': (-.42, .02, -.90), 'thR': (.50, -.22, -.84), 'shR': (-.52, -.02, -.85)}
PADDLE = (8, 12, 8, 5, 9, 6, 5, 10, 7, 7, 13, 8, 11, 17, 9)              # fingers together, not quite straight, thumb alongside
STAG = {'thL': (.46, .22, -1), 'shL': (-.14, .04, -1), 'thR': (.10, -.26, -1), 'shR': (-.52, -.06, -1), 'ftR': (.78, -.45, -.43)}          # left boot ahead, right one turned out behind it, both knees soft
LUNGE = {'thR': (.985, -.17, .02), 'shR': (-.27, .02, -.963), 'ftR': (.90, -.08, -.44), 'thL': (-.72, .19, -.67), 'shL': (-.93, .02, -.36), 'ftL': (.38, .18, -.91)}; REAR = {**LUNGE, 'thR': (.95, -.17, -.17), 'shR': (-.20, .02, -.98)}          # long and low, right boot flat in front, left one on its ball far behind
MORE = {
 'salute3': ({**STAG, 'uaR': (.44, -.90, -.04), 'faR': (.15, .68, .72), 'haR': (-.10, .74, .66), 'twR': .4, 'hR': 'flat', 'clR': (.03, .02), 'pelvisE': (0, .01, .05), 'chestE': (0, -.03, -.05), 'headE': (0, -.03, 0), 'uaL': (.02, .20, -.98), 'faL': (.22, .05, -.97), 'haL': (.20, .0, -.98), 'hL': 'loose'}, None, (.15, .25, -1)),
 'high': ({**STAG, 'uaR': (.14, -.38, .92), 'faR': (.05, .07, 1.), 'haR': (.08, .08, 1.), 'hR': PADDLE, 'spR': .9, 'clR': (.20, .02), 'pelvisE': (.03, -.02, -.05), 'chestE': (.03, -.07, -.10), 'headE': (0, .04, 0), 'uaL': (.10, .42, -.90), 'faL': (.42, .20, -.88), 'haL': (.52, .14, -.84), 'hL': 'loose'}, (0, -.6, -.7), (1, 0, 0)),
 'sweep': ({**LUNGE, 'uaR': (.70, -.62, .36), 'faR': (.815, -.43, .39), 'haR': (.90, -.37, .24), 'hR': PADDLE, 'clR': (.05, .10), 'pelvisE': (.05, .40, .0), 'chestE': (.12, .30, .10), 'headE': (0, -.40, -.34), 'uaL': (-.30, .62, -.72), 'faL': (-.10, .30, -.95), 'haL': (.0, .2, -.98), 'hL': 'loose'}, (0, -.6, -.7), (0, .3, -1)),
 'deck': ({**LUNGE, 'uaR': (.30, -.36, -.88), 'faR': (.34, -.14, -.93), 'haR': (.42, -.10, -.90), 'hR': (4, 10, 6, 6, 12, 8, 4, 10, 7, 6, 12, 8, 10, 16, 10), 'spR': -.5, 'clR': (-.12, .08), 'pelvisE': (.14, .72, -.02), 'chestE': (.28, .60, .16), 'headE': (-.12, -.86, -.40), 'uaL': (-.52, .55, -.60), 'faL': (-.2, -.45, -.85), 'haL': (-.4, -.6, -.6), 'hL': 'cup'}, None, (-.3, .3, -1)),
 'aim': ({**REAR, 'uaR': (.90, -.42, .09), 'faR': (.92, -.375, .115), 'haR': (.915, -.365, .17), 'spR': 1., 'hR': (-8, 12, 8, 2, 5, 4, 2, 5, 4, 3, 7, 5, 5, 9, 6), 'clR': (.03, .14), 'pelvisE': (.04, .34, -.04), 'chestE': (.08, .30, .16), 'headE': (0, -.46, -.50), 'uaL': (-.52, .60, -.60), 'faL': (.0, -.55, -.84), 'haL': (-.3, -.7, -.6), 'hL': 'cup'}, None, (0, .1, -1)),
 'low': ({**KNEEL, 'pelvisE': (.02, .24, .06), 'chestE': (.05, .34, .04), 'headE': (0, -.36, 0), 'uaL': (.62, .22, -.75), 'faL': (.70, -.10, -.70), 'haL': (.72, -.1, -.68), 'hL': 'cup', 'uaR': (.12, -.36, -.92), 'faR': (.34, -.04, -.94), 'haR': (.3, 0, -.95), 'hR': 'loose'}, (0, 0, -1), (0, .8, -.4)),
 'down': ({**KNEEL, 'pelvisE': (.05, .40, .02), 'chestE': (.10, .48, .06), 'headE': (0, -.46, 0), 'uaL': (.62, .30, -.72), 'faL': (.72, -.12, -.68), 'haL': (.72, -.1, -.68), 'hL': 'cup', 'uaR': (.26, -.24, -.93), 'faR': (.28, .02, -.96), 'haR': (.3, 0, -.95), 'hR': 'fist'}, (0, 0, -1), (0, .8, -.4)),
 'ready': ({**BENT, 'pelvisE': (0, .34, .04), 'chestE': (.03, .36, .02), 'headE': (0, -.52, 0), 'uaL': (.36, .30, -.88), 'faL': (.56, -.16, -.81), 'haL': (.60, -.2, -.77), 'hL': 'cup', 'uaR': (.30, -.34, -.89), 'faR': (.52, .14, -.84), 'haR': (.6, .2, -.77), 'hR': 'cup'}, (0, -.5, -1), (0, .5, -1)),
 'come_out': ({**STAG, **both(ua=(.62, .76, -.12), fa=(.82, .06, .57), ha=(.95, .06, .30), cl=(.03, .08)), 'hL': PADDLE, 'hR': PADDLE, 'pelvisE': (0, .07, .05), 'chestE': (0, .11, -.03), 'headE': (0, -.14, 0)}, (-1, 0, .3), (-1, 0, .3)),
 'come_in': ({**STAG, **both(ua=(.10, .90, .40), fa=(-.34, -.30, .89), ha=(-.74, -.36, .56), cl=(.13, -.05)), 'hL': PADDLE, 'hR': PADDLE, 'pelvisE': (0, .02, .05), 'chestE': (0, -.02, -.03), 'headE': (0, -.03, 0)}, (-.8, 0, -.6), (-.8, 0, -.6)),
 'cross': ({**STAG, **both(ua=(.16, .20, .97), fa=(.10, -.68, .72), ha=(.04, -.60, .80), cl=(.20, .02)), 'uaL': (.24, .22, .95), 'faL': (.26, -.66, .70), 'haL': (.22, -.56, .80), 'hL': 'fist', 'hR': 'fist', 'pelvisE': (0, .01, .05), 'chestE': (0, -.03, -.03), 'headE': (0, -.10, 0)}, (1, 0, 0), (1, 0, 0)),
 'cross_wind': ({**STAG, **both(ua=(.34, .62, .10), fa=(.42, -.30, .86), ha=(.40, -.34, .85), cl=(.02, .06)), 'hL': 'fist', 'hR': 'fist', 'pelvisE': (0, .10, .05), 'chestE': (0, .16, -.03), 'headE': (0, -.18, 0)}, (-.2, -1, .1), (-.2, 1, .1)),
 'beckon_a': ({**WIDE, **both(ua=(.40, .80, .06), fa=(.74, .08, .66), ha=(.80, 0, .60)), 'hL': 'flat', 'hR': 'flat', 'headE': (0, -.04, 0)}, (-1, 0, .3), (-1, 0, .3)),
 'beckon_b': ({**WIDE, **both(ua=(.28, .82, .28), fa=(-.22, -.24, .94), ha=(-.66, -.34, .66)), 'hL': 'flat', 'hR': 'flat', 'headE': (0, -.04, 0)}, (-.8, 0, -.6), (-.8, 0, -.6)),
 'turn_a': ({**WIDE, 'uaL': (.40, .80, .06), 'faL': (.74, .08, .66), 'haL': (.80, 0, .60), 'uaR': (.38, -.88, -.26), 'faR': (.42, -.88, -.22), 'haR': (.42, -.89, -.18), 'hL': 'flat', 'hR': 'point', 'chestE': (.03, .02, -.10), 'headE': (0, -.03, .06)}, (-1, 0, .3), (.2, 0, -1)),
 'turn_b': ({**WIDE, 'uaL': (.28, .82, .28), 'faL': (-.22, -.24, .94), 'haL': (-.66, -.34, .66), 'uaR': (.38, -.88, -.30), 'faR': (.42, -.88, -.28), 'haR': (.42, -.89, -.24), 'hL': 'flat', 'hR': 'point', 'chestE': (.03, .02, -.06), 'headE': (0, -.03, .06)}, (-.8, 0, -.6), (.2, 0, -1)),
 'slow_a': ({**WIDE, **both(ua=(.36, .82, -.34), fa=(.66, .62, .10), ha=(.76, .58, -.12)), 'hL': 'flat', 'hR': 'flat'}, (0, 0, -1), (0, 0, -1)), 'slow_b': ({**WIDE, **both(ua=(.32, .72, -.64), fa=(.62, .56, -.56), ha=(.76, .56, -.14)), 'hL': 'flat', 'hR': 'flat'}, (0, 0, -1), (0, 0, -1)),
 'stop': ({**WIDE, **both(ua=(.20, .14, .97), fa=(.10, -.70, .71), ha=(.02, -.66, .75), cl=(.14, 0)), 'faL': (.24, -.69, .68), 'haL': (.18, -.64, .74), 'hL': 'fist', 'hR': 'fist', 'headE': (0, -.10, 0)}, (1, 0, 0), (1, 0, 0)),
 'palms_up': ({**WIDE, **both(ua=(.20, .56, .80), fa=(.20, -.08, .97), ha=(.10, -.04, .99), cl=(.05, 0)), 'hL': 'open', 'hR': 'open', 'spL': .5, 'spR': .5, 'headE': (0, -.08, 0)}, (1, 0, 0), (1, 0, 0)), 'fists_up': ({**WIDE, **both(ua=(.20, .56, .80), fa=(.20, -.08, .97), ha=(.12, -.04, .99), cl=(.05, 0)), 'hL': 'fist', 'hR': 'fist', 'headE': (0, -.08, 0)}, (1, 0, 0), (1, 0, 0)),
 'pass': ({**WIDE, 'pelvisE': (0, 0, .22), 'chestE': (-.03, .04, .42), 'headE': (0, 0, .42), 'uaL': (.10, .98, .12), 'faL': (.12, .98, .10), 'haL': (.12, .98, .05), 'uaR': (.66, .60, .10), 'faR': (.34, .93, .06), 'haR': (.28, .95, 0), 'hL': 'flat', 'hR': 'flat'}, (.2, 0, -1), (.2, 0, -1)),
 'you': ({**WIDE, 'uaR': (.82, -.30, -.22), 'faR': (.96, .04, .10), 'haR': (.98, .04, .02), 'hR': 'point', 'headE': (0, 0, 0)}, None, (0, .5, -.8)),
 'runup': ({**WIDE, 'uaR': (.16, -.46, .87), 'faR': (.10, .02, .99), 'haR': (.08, .04, .99), 'hR': 'two', 'spR': .5, 'clR': (.10, 0), 'uaL': (.28, .52, -.80), 'faL': (.72, .34, -.46), 'haL': (.84, .28, -.32), 'hL': 'loose', 'chestE': (.05, .02, .06), 'headE': (0, -.06, 0)}, (0, -.4, -1), (1, .1, 0)),
 'ends': ({**WIDE, 'uaL': (.24, .94, .10), 'faL': (.30, .92, .20), 'haL': (.30, .94, .12), 'hL': 'flat', 'chestE': (0, .02, .28), 'headE': (0, 0, .60)}, (0, .2, -1), None),
 'salute2': ({'uaR': (.44, -.90, -.04), 'faR': (.15, .68, .72), 'haR': (-.10, .74, .66), 'twR': .4, 'hR': 'flat', 'clR': (.02, .02), 'chestE': (0, -.04, 0), 'headE': (0, -.02, 0), 'uaL': (-.03, .13, -.99), 'faL': (.06, .02, -1), 'haL': (.04, 0, -1), 'hL': 'loose'}, None, (.15, .25, -1)),
 'thumb': ({**WIDE, 'uaR': (.46, -.36, -.78), 'faR': (.90, .12, .40), 'haR': (.93, .06, .34), 'hR': 'thumb', 'headE': (0, -.04, 0)}, None, (.1, 1, 0)), 'thumb_high': ({'uaR': (.44, -.36, .82), 'faR': (.42, .02, .91), 'haR': (.62, .06, .78), 'hR': 'thumb', 'clR': (.12, .04), 'chestE': (.05, -.05, .05), 'headE': (0, -.16, 0)}, None, (0, 1, .1)),
 'kneel_low': ({**KNEEL, 'pelvisE': (0, .22, 0), 'chestE': (.02, .62, .06), 'headE': (0, -.34, 0), **both(ua=(.62, .20, -.74), fa=(.80, -.16, -.52), ha=(.86, -.10, -.46)), 'hL': 'cup', 'hR': 'cup'}, (0, -.6, -.7), (0, .6, -.7)), 'kneel_up': ({**KNEEL, 'pelvisE': (0, .04, 0), 'chestE': (0, .06, .03), 'headE': (0, -.10, 0), 'uaL': (.42, .24, -.86), 'faL': (.86, -.05, -.42), 'haL': (.9, 0, -.3), 'hL': 'loose', 'uaR': (.10, -.26, -.96), 'faR': (.40, -.02, -.90), 'haR': (.4, 0, -.9), 'hR': 'loose'}, (0, 0, -1), (0, 1, 0)),
 'kneel_thumb': ({**KNEEL, 'pelvisE': (0, .02, 0), 'chestE': (.05, 0, .05), 'headE': (0, -.14, 0), 'uaL': (.42, .24, -.86), 'faL': (.86, -.05, -.42), 'haL': (.9, 0, -.3), 'hL': 'loose', 'uaR': (.44, -.36, .82), 'faR': (.42, .02, .91), 'haR': (.62, .06, .78), 'hR': 'thumb', 'clR': (.12, .04)}, (0, 0, -1), (0, 1, .1)),
 'squat': ({**SQUAT, 'pelvisE': (0, .34, 0), 'chestE': (.03, .34, .05), 'headE': (0, -.50, 0), 'uaL': (.70, .24, -.66), 'faL': (.86, -.22, -.40), 'haL': (.88, -.2, -.40), 'hL': 'loose', 'uaR': (.60, -.20, -.77), 'faR': (.62, .10, -.78), 'haR': (.72, .05, -.68), 'hR': 'loose'}, (0, 0, -1), (0, 0, -1)),
 'squat_deep': ({'thL': (.82, .44, .36), 'thR': (.86, -.40, .26), 'shL': (-.44, -.03, -.90), 'shR': (-.60, .03, -.80), 'ftL': (.86, .22, -.46), 'ftR': (.70, -.10, -.70), 'pelvisE': (0, .34, 0), 'chestE': (.04, .52, -.10), 'headE': (0, -.70, .06), 'uaL': (.80, .40, -.44), 'faL': (.52, -.62, -.58), 'haL': (.5, -.7, -.5), 'hL': 'loose', 'uaR': (.36, -.10, -.93), 'faR': (.22, .04, -.97), 'haR': (.6, 0, -.8), 'hR': 'open'}, (0, 0, -1), None),
 'peer': ({**BENT, 'pelvisE': (0, .50, 0), 'chestE': (.10, .52, .10), 'headE': (.10, -.62, .10), 'uaL': (.42, .34, -.84), 'faL': (.66, -.16, -.73), 'haL': (.60, -.1, -.8), 'hL': 'cup', 'uaR': (.36, -.36, -.86), 'faR': (.62, .10, -.78), 'haR': (.62, .1, -.8), 'hR': 'cup'}, (0, -.5, -1), (0, .5, -1)),
 'bent': ({**BENT, 'pelvisE': (0, .46, 0), 'chestE': (0, .40, 0), 'headE': (0, -.55, 0), **both(ua=(.40, .22, -.88), fa=(.80, -.08, -.58), ha=(.85, -.1, -.5)), 'hL': 'loose', 'hR': 'loose'}, (0, -.7, -.6), (0, .7, -.6)),
 'cower': ({**{'thL': (.80, .24, -.55), 'shL': (-.52, .02, -.85), 'thR': (.66, -.26, -.70), 'shR': (-.66, -.02, -.75), 'ftR': (.74, -.12, -.66)}, 'pelvisE': (0, .52, 0), 'chestE': (0, .52, 0), 'headE': (0, .10, 0), **both(ua=(.62, .56, -.46), fa=(.12, -.34, .93), ha=(-.30, -.42, .85), cl=(.10, .08)), 'hL': 'cup', 'hR': 'cup'}, (0, -1, 0), (0, 1, 0)),
 'brace': ({'thL': (.42, .14, -.90), 'shL': (-.10, .02, -1), 'thR': (-.34, -.14, -.93), 'shR': (-.52, -.02, -.85), 'ftR': (.80, -.18, -.58), 'pelvisE': (0, .22, 0), 'chestE': (.03, .16, 0), 'headE': (0, .02, 0), 'uaR': (.40, -.60, .68), 'faR': (-.12, .62, .76), 'haR': (-.40, .80, .40), 'hR': 'cup', 'clR': (.08, 0), 'uaL': (.20, .62, -.74), 'faL': (.52, .44, -.72), 'haL': (.62, .42, -.6), 'hL': 'open'}, (0, 0, -1), (0, 0, -1)),
 'glasses': ({**WIDE, **both(ua=(.52, .46, -.70), fa=(.20, -.42, .88), ha=(.34, -.60, .72), cl=(.02, .04)), 'hL': 'cup', 'hR': 'cup', 'chestE': (0, -.02, 0), 'headE': (0, .02, 0)}, (.1, -1, 0), (.1, 1, 0)),
 'sky': ({**WIDE, 'uaL': (.62, .42, .62), 'faL': (.66, .36, .66), 'haL': (.68, .34, .65), 'hL': 'point', 'clL': (.08, .04), 'uaR': (.52, -.78, .10), 'faR': (.10, .70, .70), 'haR': (.0, .90, .42), 'hR': 'flat', 'chestE': (0, -.10, .12), 'pelvisE': (0, -.03, .06), 'headE': (0, -.42, .22)}, (.3, 0, -1), (.3, 0, -1)),
 'wave_a': ({**WIDE, 'uaR': (.16, -.62, .77), 'faR': (.08, -.42, .90), 'haR': (.05, -.52, .85), 'hR': 'open', 'spR': .4, 'clR': (.10, 0), 'chestE': (.05, 0, 0), 'headE': (0, -.06, 0)}, None, (1, 0, 0)), 'wave_b': ({**WIDE, 'uaR': (.18, -.40, .90), 'faR': (.10, .42, .90), 'haR': (.06, .30, .95), 'hR': 'open', 'spR': .4, 'clR': (.10, 0), 'chestE': (.05, 0, 0), 'headE': (0, -.06, 0)}, None, (1, 0, 0)),
 'board': ({**WIDE, **both(ua=(.34, .46, .82), fa=(.16, -.16, .97), ha=(.10, -.1, .99), cl=(.14, .03)), 'hL': 'hook', 'hR': 'hook', 'chestE': (0, -.06, 0), 'headE': (0, -.12, 0)}, (0, -1, .1), (0, 1, .1)), 'board_low': ({**WIDE, **both(ua=(.22, .24, -.94), fa=(.92, -.10, -.05), ha=(.96, -.08, .10)), 'hL': 'hook', 'hR': 'hook', 'chestE': (0, .0, 0), 'headE': (0, .10, 0)}, (0, -1, .2), (0, 1, .2)),
 'shoulder': ({'uaR': (.44, -.20, -.87), 'faR': (.52, .20, .83), 'haR': (.10, .20, .97), 'hR': 'hook', 'uaL': (.06, .20, -.98), 'faL': (.30, .02, -.95), 'haL': (.3, 0, -.95), 'hL': 'loose', 'chestE': (.05, .05, 0), 'headE': (-.05, 0, 0)}, None, (0, .8, -.4)),
 'haul': ({'uaR': (.52, -.24, -.82), 'faR': (.42, .32, .85), 'haR': (.16, .36, .92), 'hR': 'grip', 'uaL': (.50, .02, -.86), 'faL': (.56, -.62, .55), 'haL': (.30, -.70, .64), 'hL': 'grip', 'chestE': (.08, .06, .06), 'headE': (-.05, 0, 0)}, (-.6, -.3, 0), (-.4, .6, 0)), 'haul_hip': ({'uaR': (-.30, -.20, -.93), 'faR': (-.16, .06, -.98), 'haR': (-.40, .1, -.9), 'hR': 'grip', 'uaL': (.10, .05, -.99), 'faL': (.20, -.72, -.66), 'haL': (-.1, -.8, -.6), 'hL': 'grip', 'chestE': (.05, .05, -.22), 'headE': (0, 0, .15)}, (0, 0, -1), (0, 1, 0)),
 'spin': ({**WIDE, 'uaR': (.30, -.52, .78), 'faR': (.22, .02, .97), 'haR': (.30, .06, .95), 'hR': 'two', 'clR': (.08, 0), 'uaL': (.52, .40, -.76), 'faL': (.92, .10, .18), 'haL': (.96, .05, .10), 'hL': 'point', 'headE': (0, -.08, 0)}, (0, 0, -1), (0, 1, 0)), 'polish': ({**WIDE, 'thL': (.22, .12, -.97), 'shL': (-.18, .02, -.98), 'pelvisE': (0, .10, 0), 'chestE': (0, .16, -.10), 'headE': (0, .02, .05), 'uaR': (.80, -.34, .10), 'faR': (.92, .10, .30), 'haR': (.80, .10, .58), 'hR': 'flat', 'uaL': (.62, .40, -.60), 'faL': (.94, -.05, .15), 'haL': (.85, 0, .45), 'hL': 'flat'}, (.6, 0, -.8), (.6, 0, -.8)),
 'talk_a': ({'uaR': (.30, -.26, -.92), 'faR': (.86, .10, -.30), 'haR': (.90, .10, .02), 'hR': 'loose', 'uaL': (.24, .24, -.94), 'faL': (.70, -.18, -.62), 'haL': (.78, -.2, -.4), 'hL': 'loose', 'thR': (.03, -.11, -1), 'pelvisE': (.04, 0, -.04)}, (0, -.7, .5), (0, .5, .8)), 'talk_b': ({'uaR': (.42, -.44, -.79), 'faR': (.80, -.34, .30), 'haR': (.78, -.40, .40), 'hR': 'open', 'uaL': (.20, .22, -.95), 'faL': (.62, -.10, -.74), 'haL': (.7, -.1, -.6), 'hL': 'loose', 'thR': (.03, -.11, -1), 'pelvisE': (.04, 0, .02), 'chestE': (0, .03, .04)}, (0, -.7, .5), (.0, .4, .9)), 'talk_c': ({'uaR': (.50, -.32, -.80), 'faR': (.94, .02, .06), 'haR': (.97, .02, -.05), 'hR': 'point', 'uaL': (.30, .34, -.88), 'faL': (.80, .10, -.30), 'haL': (.84, .1, -.1), 'hL': 'open', 'thR': (.03, -.11, -1), 'pelvisE': (-.03, .02, .02), 'chestE': (0, .08, .04)}, (0, -.2, 1), (0, .8, -.4)),
 'helmet': ({**WIDE, 'uaR': (.44, -.52, .72), 'faR': (-.10, .52, .84), 'haR': (-.42, .78, .44), 'hR': 'cup', 'clR': (.08, 0), 'chestE': (.03, .10, 0), 'headE': (0, .16, 0)}, None, (0, .1, -1))}
def more(n):
    """a pose of this file as a vector, worked out when it is first needed"""
    d, a, b = MORE[n]; X = vec(d); J = ref(); [palm(X, J, S, q) for S, q in (('L', a), ('R', b)) if q is not None]; V[n] = planted(X); return V[n]
MIX = np.arange(NP); MSG = np.ones(NP)
for k in AT:
    q = np.arange(NP)[AT[k]]
    if k[-1] in 'LR' and k[:-1] in ('ua', 'fa', 'ha', 'th', 'sh', 'ft', 'tw', 'h', 'cl', 'sp'): MIX[q] = np.arange(NP)[AT[k[:-1]+('R' if k[-1] == 'L' else 'L')]]; MSG[q] = (1, -1, 1) if k[:-1] in crew.DIRB else -1 if k[:-1] == 'tw' else 1
    elif k[-1] == 'E': MSG[q] = (-1, 1, -1)
    elif k == 'face': MSG[q[0]] = -1
mirror = lambda X: X[..., MIX]*MSG

# ---- a body with weight: springs pull every joint towards its goal, so that it starts late, runs a little past it and settles; swings a second and damping of each
HZ = 120; SPRING = dict(pelvisE=(2.8, .80), chestE=(3.2, .60), headE=(4., .70), cl=(4.2, .70), ua=(4.4, .60), fa=(5.2, .54), ha=(5.6, .46), tw=(5., .70), h=(6., .70), sp=(6., .90), face=(11., 1.)); W2, ZW = np.zeros(NP+4), np.zeros(NP+4)
for k, (f, z) in SPRING.items():
    for q in ([k] if k in OFF else [k+'L', k+'R']): W2[AT[q]] = (TAU*f)**2; ZW[AT[q]] = 2*z*TAU*f
for i, (f, z) in enumerate(((2.1, .74), (2.1, .74), (2.5, .60), (2.5, .78))): W2[NP+i] = (TAU*f)**2; ZW[NP+i] = 2*z*TAU*f          # hips ahead, aside, up; heading
FIRM = np.concatenate([np.arange(NP)[AT[k+S]] for k in ('th', 'sh', 'ft') for S in 'LR']+[np.arange(NP)[AT['lift']]])          # legs are solved between hips and boots, they need no springs
LEAD = .055, .095                                                       # the goals run ahead by what the springs lag behind: limbs, hips

# ---- errands: what one person does, as a time line of walks and stances
class Errand:
    """built once per clip and person; at(t) gives the pose. Hips lead, one boot carries the weight while the other steps, hands may hold on to points in the world"""
    def __init__(e, J, seed=0, start='stand'):
        e.J, e.s = J, seed; e.begin(start)
    def begin(e, start):
        J = e.J; e.start = start; e.dp = np.zeros(3); e.t, e.loop, e.pace, e.effort, e.wind, e.free, e.body, e.sim = 0., 0., None, 0., .35, 1., 0., {}; e.seg, e.over, e.grab, e.marks, e.keys, e.view = [], [], [], {}, [(0., start, 0.)], [(0., 0., 0., .1)]; p, F = stance(start, J); e.o = p[:2].copy(); e.now = e.first = (p, 0., F); return e
    def r(e, k): return math.modf(abs(math.sin(e.s*78.233+k*37.719+1.3)*43758.5453))[0]*2-1
    def mark(e, n): e.marks[n] = round(e.t, 2); return e
    def wait(e, d): e.t += d; return e
    def during(e, d, f, ramp=.25):
        """let f(X, seconds since now, weight, e) work on the pose for the next d seconds"""
        a, b = e.t, e.t+d; e.over.append(lambda X, u, e: f(X, u-a, float(ss(a, a+ramp, u)*(1-ss(b-ramp, b, u))), e) if a < u < b else None); e.t = b; return e
    def ever(e, T, f): e.loop = e.t = T; e.over.append(lambda X, u, e: f(X, u, 1., e)); return e
    def key(e, pose, d=.5, at=0., part=''): e.keys.append((e.t+at, pose, d, part)); return e
    def cue(e, t): e.t = t; return e                                      # go on from this moment, also back in time: movements may overlap
    def look(e, yaw, pitch=0., d=.45, at=0.): e.view.append((e.t+at, yaw, pitch, d)); return e
    def hold(e, S, t0, t1, at, hint=None, hand=None, world=False, ramp=.28): e.grab.append((S, t0, t1, at, hint, hand, world, ramp)); return e
    def to(e, pose, d=.6, turn=0., stay='l', key=True, step=(0., 0.), feet=True, pivot=False, win=None):
        """change into a stance; the boot named 'stay' keeps its place (pivot: turns on its ball there), the other one steps. win: when each boot is in the air, as parts of the time"""
        (_, h0, F0), (q, F) = e.now, stance(pose, e.J); h = h0+turn; Z = Rz(h)[:2, :2]; b = frame_of(e.J)[stay]['ball'][:2]; o = F0[stay][0]-Z@F[stay][0]+Z@np.array(step)+(Rz(F0[stay][1])[:2, :2]@b-Rz(F[stay][1]+h)[:2, :2]@b if pivot else 0); B = (np.append(o+Z@q[:2], q[2]), h, {s: (o+Z@G, f+h, th, c, Rz(h)@m) for s, (G, f, th, c, m) in F.items()}) if feet else (np.append(o+Z@q[:2], q[2]), h, {s: (F0[s][0], F0[s][1], F[s][2], F[s][3], Rz(h)@F[s][4]) for s in 'lr'}); e.seg.append((e.t, e.t+d, None, e.now, B, win, stay if pivot else '')); e.keys += [(e.t, pose, d)] if key else []; e.t += d; e.now = B; return e
    def walk(e, way, style='walk', v=None, end='stand', face=None, lead='r', arms=1., head=1.):
        """follow way points (metres, seen from where the clip started), planting every boot; ends in a stance"""
        st = STYLE[style]; J = e.J; q = frame_of(J); p0, h0, F0 = e.now; J0 = J[0][:2]; o = p0[:2]-Rz(h0)[:2, :2]@J0; C = np.array([o, *way], float); C = crew.spline(np.c_[C, np.zeros(len(C))], 240)[:, :2] if len(C) > 2 else C[0]+(C[-1]-C[0])*np.linspace(0, 1, 240)[:, None]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); S = L[-1]; D = np.gradient(C, axis=0); H = np.unwrap(np.arctan2(D[:, 1], D[:, 0])); d0 = wrap(h0-H[0]); H = H+(h0-d0-H[0]); f = H[-1] if face is None else H[-1]+wrap(face-H[-1]); H = H+d0*(1-ss(0, min(.8, S*.6), L))+(f-H[-1])*ss(max(S-.9, S*.35), S, L)
        l0 = st['L']*q['k']*min(1.25, max(.55, ((v or st['v'])/st['v'])**.45)); n = max(1, round(S/l0)); l = S/n; a, b = 2*st['duty']*st['fw'], 2*st['duty']*(1-st['fw']); at = lambda s: np.array([np.interp(s, L, C[:, 0]), np.interp(s, L, C[:, 1])]); hd = lambda s: float(np.interp(s, L, H)); qe, FE = stance(end, J); Z = Rz(H[-1])[:2, :2]; B = (np.append(C[-1]+Z@J0, qe[2]), H[-1], {s: (C[-1]+Z@G, g+H[-1], th, c, Rz(H[-1])@m) for s, (G, g, th, c, m) in FE.items()}); f1, f2 = lead, 'lr'[lead == 'l']; P = {f1: [(F0[f1][0], F0[f1][1], -9e9, .05*l)], f2: [(F0[f2][0], F0[f2][1], -9e9, b*l)]}
        for k in range(1, n+2):
            s = f1 if k % 2 else f2; sg = 1 if s == 'l' else -1; last = k >= n; G = B[2][s][0] if last else at(k*l)+Rz(hd(k*l))[:2, :2]@[0, sg*st['wd']*q['k']]; P[s].append((G, B[2][s][1] if last else hd(k*l), (k-a)*l if k <= n else S-.03*l, 9e9 if last else (k+b)*l))
        v = min(v or st['v'], S/st['ta']); T = S/v+st['ta']; e.seg.append((e.t, e.t+T, dict(st=st, P=P, l=l, S=S, v=v, T=T, ta=st['ta'], at=at, hd=hd, off=0 if f2 == 'l' else 1, z=(p0[2], qe[2]), arms=arms, head=head, H=q['H']-st['drop']*q['k']), e.now, B)); e.t += T; e.now = B; return e
    def steady(e, style, T_cycles=4, v=None, pose=None, arms=1., head=1.):
        """walk on for ever at one speed; the clip repeats after a whole number of cycles"""
        st = STYLE[style]; l = st['L']*frame_of(e.J)['k']*min(1.25, max(.55, ((v or st['v'])/st['v'])**.45)); e.pace = (style, v or st['v'], arms, head, l); e.loop = e.t = T_cycles*2*l/e.pace[1]; e.keys = [(0., vec({}) if pose is None else pose, 0.)]; return e
    def lower(e, t):
        """hips, heading, boots and walking rhythm at time t"""
        q = frame_of(e.J)
        if e.pace:
            st = STYLE[e.pace[0]]; s = e.pace[1]*t; l = e.pace[4]; ph = s/l; a, b = 2*st['duty']*st['fw'], 2*st['duty']*(1-st['fw']); n = math.floor(ph); F = {sd: tread(st, q[sd], s, l, [((k*l, (1-2*o)*st['wd']*q['k']), 0., (k-a)*l, (k+b)*l) for k in range(n-3, n+5) if (k-o) % 2 == 0]) for o, sd in ((0, 'l'), (1, 'r'))}; J0 = e.J[0]
            return np.array([s+J0[0]-.008*math.sin(TAU*ph), st['sway']*math.cos(math.pi*(ph-.04)), q['H']-st['drop']*q['k']+st['bob']*math.cos(TAU*(ph-.08))]), 0., F, (st, ph, 1., 1., e.pace[2], e.pace[3])
        now = e.first
        for a, b, w, A, B, *o_ in e.seg:
            if t >= b: now = B; continue
            if t < a: break
            if w:
                u = t-a; ta, v, S, l, st = w['ta'], w['v'], w['S'], w['l'], w['st']; f = lambda x: v*ta*(x**3-x**4/2); s = f(u/ta) if u < ta else S-f((w['T']-u)/ta) if u > w['T']-ta else v*(u-ta/2); s = min(max(s, 0), S); ph = s/l; k = float(ss(0, .9*l, s)*(1-ss(S-.9*l, S, s))); kk = min(1., l/st['L']); h = w['hd'](s); F = {sd: (*tread(st, q[sd], s, l, w['P'][sd])[:3], (A if s < S/2 else B)[2][sd][4]) for sd in 'lr'}; sw = float(ss(0, .15*l, s)*(1-ss(S-.12*l, S, s))); Z = Rz(h)
                z = w['z'][0]*(1-ss(0, .9*l, s))+w['z'][1]*ss(S-.9*l, S, s)+(w['H']+st['bob']*math.cos(TAU*(ph-.08)))*k if S > 1.8*l else w['z'][0]+(w['z'][1]-w['z'][0])*ss(0, S, s)-.012*k; y = st['sway']*math.cos(math.pi*(ph-.04))*(1 if not w['off'] else -1)*sw; p = np.append(w['at'](s), z)+Z@np.append(e.J[0][:2]+[0, y], 0); return p, h, F, (st, ph+w['off'], min(1., 1.15*k), kk, w['arms'], w['head'])
            x = (t-a)/(b-a); g = float(ease(x)); (p0, h0, F0), (p1, h1, F1) = A, B; dd = {s: math.dist(F0[s][0], F1[s][0]) for s in 'lr'}; mv = sorted([s for s in 'lr' if dd[s] > .012 or abs(F1[s][1]-F0[s][1]) > .2 or abs(F1[s][3]-F0[s][3]) > .03], key=lambda s: -dd[s]); win, piv = o_; mv = [s for s in mv if s != piv]; win = {s: win[s] for s in mv} if win else {mv[0]: (.05, .72)} if len(mv) == 1 else dict(zip(mv, ((.02, .50), (.46, .96)))); p = p0+(p1-p0)*g; F = {}
            for s in 'lr':
                (G0, f0, t0, c0, m0), (G1, f1, t1, c1, m1) = F0[s], F1[s]; u = min(1., max(0., (x-win[s][0])/(win[s][1]-win[s][0]))) if s in win else x; y = u*u*u*(10-15*u+6*u*u); far = min(1., dd[s]/.45); c = c0+(c1-c0)*y; v_ = min(1., max(0., u+.16/(win[s][1]-win[s][0])*(x < win[s][1]))) if s in win and e.body else u
                if s in win: hump = math.sin(math.pi*u)**(2. if e.body and u < .5 else 1.); c += (.022+.085*far)*(hump if e.body else hump**1.3); o = 'r' if s == 'l' else 'l'; d = np.append(F0[o][0], 0)-p*[1, 1, 0]; p = p+d/max(np.linalg.norm(d), .05)*min(.045, np.linalg.norm(d)*.4)*(math.sin(math.pi*v_)*float(ss(0, .2, x)) if e.body else hump)          # weight goes over to the other leg before this one lifts
                else: hump = 0.
                f = f0+(f1-f0)*y; b_ = q[s]['ball'][:2]; G = G0+Rz(f0)[:2, :2]@b_-Rz(f)[:2, :2]@b_ if s == piv else np.asarray(G0)*(1-y)+np.asarray(G1)*y; K, w_ = sole(q[s], G, f, t0+(t1-t0)*y-(.18*math.sin(math.pi*u) if s == piv else .45*far*hump*(1-u)*1.6)); F[s] = (K+[0, 0, c], w_, c, m0*(1-g)+m1*g)
            return p, h0+(h1-h0)*g, F, None
        p, h, F = now; return p.copy(), h, boots(e.J, F), None
    def wish(e, u, go=None):
        """pose he is after at time u: keys, walking, what the clip adds, where he looks (eyes first, then head, then shoulders); e.dp = shift of the hips"""
        T = e.loop or e.t; X = track(e.keys, u, .035*bool(e.body)) if len(e.keys) > 1 else as_vec(e.keys[0][1]).copy(); e.dp[:] = 0
        if go: X = carriage(X, go[0], go[1], go[2], go[3], go[4], go[5])
        for f in e.over: r = f(X, u, e); X = X if r is None else r
        y = np.zeros((3, 2)); view = e.view[1:] or e.view; view = [(q[0]-T, *q[1:]) for q in view]+view if e.loop else e.view          # a loop begins with the last look of the round before
        for t0, a, b, d in view:
            for i, (dl, dr) in enumerate(((0., .13), (.05, d), (.14, d*1.5))): w = float(ss(0, 1, (u-t0-dl)/dr)); y[i] += (np.array([a, b])-y[i])*w
        hd, ch = y[1]*[.66, .80], y[2]*[.24, .06]; ey = np.clip(y[0]-hd-ch, -.55, .55); X[AT['headE']] += (.07*math.sin(hd[0]), hd[1], hd[0]); X[AT['chestE']] += (0, ch[1], ch[0]); X[AT['face']] += (ey[0]+.05*wob(u, T, .7, 14+e.s*1.7), -ey[1]*.8+.03*wob(u, T, .6, 15+e.s*1.7), .05+.9*blink(u+e.s*1.3, e.s), 0, 0, -.08); return X
    def ride(e, u):
        """the goals as a body with weight carries them out. Every joint hangs on a spring; forearm and hand trail behind the joint they hang on, trunk and hips are pushed back by what the arms do and lean out of a change of speed, gusts shove every part in its own time.
        Worked out in blocks of one second, each with a second of run-up, so that any picture can be asked for alone"""
        n = math.floor(u)
        if n not in e.sim:
            T = e.loop; own = (lambda t: t % T) if T else (lambda t: min(max(t, 0.), e.t)); L = crew.bones(e.J)['len']; la, lf, lh = L['ua'], L['fa'], .125; dt = 1./HZ; out = []; g0 = g1 = None; N = (lambda t, f, k: wob(t % T, T, f, k+e.s)) if T else (lambda t, f, k: smooth(t, e.s+k*3.1, f)); A = [(AT['ua'+S], AT['fa'+S], AT['ha'+S]) for S in 'LR']; hips = AT['pelvisE'], AT['chestE']
            def goal(t): X = e.wish(own(t+LEAD[0])); d = e.dp.copy(); p, h, _, _ = e.lower(own(t+LEAD[1])); return np.concatenate([X, p+Rz(h)@d, [h]])
            y = goal(n-1.); v = np.zeros(NP+4)
            for i in range(2*HZ+1):
                t = n-1.+i*dt
                if i >= HZ: out.append(y.copy())
                if i % 2 == 0: g0 = goal(t) if g1 is None else g1; g1 = goal(t+2*dt); g = g0
                else: g = (g0+g1)/2
                a = W2*(g-y)-ZW*v; wd = (e.wind(t) if callable(e.wind) else e.wind)*(1. if T else float(ss(0, .4, t)*(1-ss(e.t-.4, e.t, t)))); ah = a[NP+3]; ap = Rz(-y[NP+3])@a[NP:NP+3]; push = np.zeros(3)
                for k, (U, F, H) in enumerate(A):
                    d = y[U]; a[U] += -.45*ah*np.array([-d[1], d[0], 0])-.35*ap/la+wd*30*np.array([N(t, .9, 3+k), N(t, .8, 5+k), .6*N(t, 1.1, 7+k)]); a[F] += -.35*la*a[U]/lf+wd*22*np.array([N(t, 1.7, 9+k), N(t, 1.5, 11+k), 0]); a[H] += -.75*(la*a[U]+lf*a[F])/lh*.6+wd*70*np.array([N(t, 2.6, 13+k), N(t, 2.3, 15+k), N(t, 2.9, 17+k)]); push += .8*la*a[U]+.45*lf*a[F]
                a[hips[1]] += np.array([.55*push[1]+1.1*ap[1], -.55*push[0]-1.1*ap[0], -.45*ah])*e.body+wd*np.array([2.*N(t, .6, 19), 4.5*N(t, .8, 20), 2.5*N(t, .5, 21)]); a[NP:NP+3] += Rz(y[NP+3])@(-.10*push*e.body)+wd*np.array([.9*N(t, .5, 22), .8*N(t, .45, 23), 0])
                v += a*dt; y = y+v*dt; y[FIRM] = g[FIRM]
                for q in (r for S_ in A for r in S_): y[q] /= math.sqrt(y[q]@y[q]); v[q] -= y[q]*(v[q]@y[q])
            e.sim[n] = np.array(out)
        x = (u-n)*HZ; i = min(int(x), HZ-1); x -= i; return e.sim[n][i]*(1-x)+e.sim[n][i+1]*x
    def at(e, t, lean=(0., 0.)):
        T = e.loop or e.t; u = t % T if e.loop else min(max(t, 0.), T); p, h, F, go = e.lower(t if e.pace else u); e.x = p[0] if e.pace else 0.; env = 1. if e.loop else float(ss(0, .4, u)*(1-ss(T-.4, T, u))); s = e.s; J = e.J
        if e.body: Y = e.ride(u); X, p, h = Y[:NP].copy(), Y[NP:NP+3].copy(), float(Y[NP+3])
        else: X = e.wish(u, go); p = p+Rz(h)@e.dp
        # breathing, balance, wind
        m = e.free*env; W = lambda f, k: wob(u, T, f, k+s*1.7); br = math.sin(TAU*max(1, round((.26+.30*e.effort)*T))*u/T+s)*(1+1.6*e.effort)*env; still = 0. if go and go[2] > .5 else 1.; wd = e.wind(u) if callable(e.wind) else e.wind; p[:2] += Rz(h)[:2, :2]@np.array([.006*W(.33, 1)+.004*W(1.1, 2)*wd, .013*W(.21, 3)])*m*still; X[AT['pelvisE']] += np.array([.020*W(.21, 3), .008*W(.5, 5), .018*W(.17, 6)])*m*still; X[AT['chestE']] += np.array([-.020*W(.21, 3)*still+.010*W(.45, 7), -.011*br+(.03*wd+.012*W(1.6, 8)*wd), .022*W(.23, 9)*still])*[m, 1 if e.loop else env, m]; X[AT['headE']] += np.array([.014*W(.3, 10), .008*br+.012*W(.6, 11), .02*W(.31, 12)])*m
        for S, k in (('L', 20), ('R', 30)): X[AT['cl'+S]] += np.array([.020*br+.010*W(.3, k), .008*W(.4, k+1)])*env; X[AT['ua'+S]] += np.array([.022*W(.35, k+2), .016*W(.3, k+3), 0])*m; X[AT['fa'+S]] += np.array([.028*W(.45, k+4), .022*W(.4, k+5), .02*W(.5, k+6)])*m; X[AT['h'+S]] += 3.5*W(.6, k+7)*m
        # a deck that tilts: he stays upright over his boots
        if lean[0] or lean[1]: a, b = lean; p[:2] += Rz(h)[:2, :2]@np.array([p[2]*math.sin(a)*.86, p[2]*math.sin(b)*.86]); p[2] -= .05*(abs(a)+abs(b)); X[AT['pelvisE']] += (-b*.80, a*.80, 0); X[AT['chestE']] += (-b*.16, a*.16, 0); X[AT['headE']] += (-b*.1, a*.05, 0)
        J0 = J[0]*[1, 1, 0]; g_ = [g for g in e.grab if g[1]-g[7] < u < g[2]+g[7]] if not (e.loop and e.grab and e.grab[0][1] < 0) else e.grab
        if g_:
            R_, P_ = np.empty((1, NB+2, 3, 3)), np.zeros((1, NB+2, 3))
            for _ in range(2):
                crew.trunk(X[None], J, R_, P_); P1 = P_[0].copy(); P1[:, 2] += p[2]-P1[0, 2]
                for S, t0, t1, at, hint, hand, world, ramp in g_:
                    w = float(ss(t0-ramp, t0, u)*(1-ss(t1, t1+ramp, u))); a = at(u) if callable(at) else at; n_ = IX[a[0]] if isinstance(a[0], str) else 0; RH = R_[0, n_]; a, hd_ = (P1[n_]+RH@np.asarray(a[1:4], float), RH@np.asarray(hand, float)) if n_ or isinstance(a[0], str) else (a, hand); a = Rz(-h)@(np.asarray(a, float)-p*[1, 1, 0])+J0 if world else np.asarray(a, float); sg = 1 if S == 'L' else -1; Y = crew.reach(X.copy(), P1, J, S, a, hint or (-.35, sg*.62, -.70), hd_); q = [AT['ua'+S], AT['fa'+S], AT['ha'+S]]
                    for k in q: X[k] = swing(X[k][None], Y[k][None], w)[0] if w < 1 else Y[k]
        X, f, sd = legs(X, J, p, h, F, float(go[2]) if go else 0.); return X, float(f), float(sd), float(h)

# ---- deck work
ARM = {S: np.concatenate([np.arange(NP)[AT[k+S]] for k in ('ua', 'fa', 'ha', 'h', 'tw', 'cl', 'sp')]) for S in 'LR'}
PART = {k: np.isin(np.arange(NP), np.concatenate([ARM[q] if q in 'LR' else np.arange(NP)[AT[dict(P='pelvisE', C='chestE', H='headE')[q]]] for q in k])).astype(float) for k in ('L', 'R', 'LR', 'P', 'C', 'H', 'PC', 'PCH')}          # keys can move one arm, the trunk or the head alone
def beat(x, pull=.42):
    """one beat of a signal, 0..1..0: a quick pull, a slower way back"""
    x = np.asarray(x) % 1; return .5-.5*np.cos(TAU*np.where(x < pull, .5*x/pull, .5+.5*(x-pull)/(1-pull)))
def wag(X, a, b, ph, w=1., sides='LR', amp=1., lag=1.):
    """arms go to and fro between two poses; ph = beats so far. The left arm comes a little after the right one and not as far; shoulder first, then elbow, hand and fingers; the trunk gives with every pull"""
    a, b = as_vec(a), as_vec(b)
    for S in sides: o = S == 'L' and len(sides) > 1; Y = mixed(X, mixed(a, b, beat(ph-.075*o-DELAY*lag*1.5)*amp*(1-.12*o)+.05*o), w); X[ARM[S]] = Y[ARM[S]]
    k = (float(beat(ph-.05))-.5)*w*len(sides)/2; add(X, 'chestE', (.012*k, -.085*k, -.05*k)); add(X, 'pelvisE', (0, .025*k, .015*k)); add(X, 'headE', (0, .055*k, .03*k)); return X
def reach(X, pose, w, sides='LR'):
    """the arms go a part w of the way to another pose"""
    Y = mixed(X, as_vec(pose), w); q = np.concatenate([ARM[S] for S in sides]); X[q] = Y[q]; return X
def tilt(X, S, ax, a, parts=('fa', 'ha')):
    """turn parts of an arm about an axis of the body"""
    R = rot(np.array(ax, float), a)
    for k in parts: X[AT[k+S]] = R@X[AT[k+S]]
    return X
def nod(X, x, a=.16): add(X, 'headE', (0, a*math.sin(math.pi*min(1, max(0, x)))**2, 0)); return X
def c_idle(e, pose='stand', T=12.):
    e.begin(pose); e.free = 1.9; e.loop = e.t = T
    for k in range(4): e.look(.75*e.r(k), .10*e.r(k+9), .4+.2*abs(e.r(k+5)), at=T*(k+.25)/4-T)
    e.look(0, 0, .5, at=-.95)
def c_ahead(e, rate=1.05): e.begin('beckon_a'); e.body = 1.; e.wind = .6; e.ever(4/rate, lambda X, t, w, e: (e.dp.__setitem__(2, -.010+.008*math.cos(TAU*rate*t)), wag(X, 'beckon_a', 'beckon_b', rate*t, amp=.94+.08*wob(t, 4/rate, .5, e.s)))[1])
def c_turn_left(e, rate=1.15): e.begin('turn_a'); e.body = 1.; e.wind = .6; e.look(-.35, .06, .3); e.view = [(-9., -.35, .06, .1)]; e.ever(4/rate, lambda X, t, w, e: wag(X, 'turn_a', 'turn_b', rate*t, amp=.94+.08*wob(t, 4/rate, .5, e.s)))
def c_slow(e, rate=1.15): e.begin('slow_a'); e.body = 1.; e.wind = .6; e.ever(4/rate, lambda X, t, w, e: (e.dp.__setitem__(2, -.012*(.5-.5*math.cos(TAU*(rate*t-.05)))), wag(X, 'slow_a', 'slow_b', rate*t))[1])
def c_stop(e, hold=2.2): e.body = 1.; e.look(0, -.05).to('stop', .46).mark('stop').wait(hold).to('stand', .95)
def c_brakes_on(e, hold=1.0): e.body = 1.; e.to('palms_up', .5).mark('open').wait(.75).key('fists_up', .17).mark('set').wait(hold+.17).to('stand', .95)
def c_brakes_off(e, hold=1.0): e.body = 1.; e.to('fists_up', .5).mark('fists').wait(.75).key('palms_up', .20).mark('off').wait(hold+.2).to('stand', .95)
def c_handover(e): e.body = 1.; e.look(0, -.04).to('you', .48).wait(.55).look(1.25, 0, .4, at=-.12).to('pass', .60).mark('pass').wait(.95).look(-.1, 0, .4).wait(.55); e.during(.6, lambda X, t, w, e: nod(X, t/.55), .05); e.look(0, 0, .5).to('stand', .9)
def c_check_ends(e): e.body = 1.; e.look(1.2, 0, .42).wait(.22).to('ends', .62).mark('one end').wait(.75).look(-1.2, 0, .55).to('-ends', .85).mark('other end').wait(.75).look(0, 0, .5).to('stand', .85)
def wave2(X, t, w, e):
    """two fingers held high and wagged fast: full power"""
    a = .27*math.sin(TAU*2.9*t); tilt(X, 'R', (1, 0, 0), a*w, ('fa',)); tilt(X, 'R', (1, 0, 0), .40*math.sin(TAU*2.9*(t-.045))*w, ('ha',)); tilt(X, 'R', (1, 0, 0), .05*math.sin(TAU*2.9*(t+.03))*w, ('ua',)); add(X, 'chestE', (.012*math.sin(TAU*2.9*(t-.02))*w, 0, 0)); e.dp[2] -= .035*w; return X
def c_runup(e): e.begin('runup'); e.body = 1.; e.wind = 1.; e.ever(60/29., wave2)
def c_look_round(e): e.look(1.35, .02, .42).wait(.95).look(.4, .30, .35).wait(.45).look(-1.35, .0, .55).wait(1.05).look(-.3, -.30, .4).wait(.5).look(0, 0, .45).wait(.65)
def c_salute(e, hold=.8): e.body = 1.; e.key('salute2', .36).wait(.36).mark('salute').wait(hold).key('stand', .46).wait(.6)
def c_shoot(e, A=2.2, hold=2.2):
    """the launch: one last look down the track, arm high, down into a long lunge with the fingertips on the deck, and the same arm out along the track, held while the jet goes by, up again. A: how far he turns to his right from the pilot to the bow. The jet goes 2.06 s after the start.
    Hips first, then the chest, the arm last and longest; the right boot swings low towards the bow, the left one turns on its ball"""
    t0 = e.t+2.06; c = lambda x: t0+x; w0 = e.wind; e.body = 1.; e.wind = lambda u: w0+1.7*float(ss(c(-.1), c(.6), u)*(1-ss(c(3.), c(5.), u))); e.look(-1.30, .02, .24).key('high', .30 if e.keys[-1][1] == 'salute3' else .46, .02).key('high', .34, -.04, 'PC')
    e.cue(c(-1.70)).to('deck', .56, turn=.38-A, stay='l', pivot=True, win={'r': (.10, .74)}, key=False).look(0, .12, .30, at=-.62); q = e.now[2]['r'][0]+Rz(e.now[1])[:2, :2]@[.27, -.05]
    e.cue(c(-1.68)).key('sweep', .30, .02, 'R').key('deck', .30, .22, 'R').key('deck', .50, .02, 'PCH').key('deck', .40, .06, 'L').hold('R', c(-1.12), c(-.86), (*q, .188), (-.3, -1, .1), (.44, .06, -.90), True, .16).cue(c(-1.12)).mark('touch').look(.36, -.10, .34, at=.10)
    e.cue(c(-.84)).to('aim', .42, stay='r', feet=False, key=False).cue(c(-.86)).key('aim', .36, .02, 'R').key('aim', .40, -.02, 'PCH').key('aim', .5, 0, 'L').cue(c(-.44)).mark('launch').hold('L', c(-1.22), c(hold-.2), ('pelvis', -.06, .20, .10), (-.6, .8, .2), (-.55, -.50, -.45), False, .20)
    def lean(X, u, e): x = u-t0; k = float(ss(-.50, .25, x)*(1-ss(hold-.6, hold+.2, x))); b = float(ss(.0, .5, x)*(1-ss(hold-.8, hold, x))); e.dp += (.055*k-.03*b, 0, .018*bump(x, -1.74, .13)-.022*bump(x, -1.02, .16)-.016*k-.02*b); add(X, 'chestE', (0, .07*k-.05*bump(x, -1.74, .16)+.05*b, .03*k)); add(X, 'pelvisE', (0, .03*k, 0))
    e.over.append(lean); e.cue(c(.05)).look(1.25, -.10, .30).look(.75, -.12, .35, at=.45).look(.36, -.10, .35, at=.90).cue(c(hold)).look(.2, -.2, .5).to('stand', 1.05, stay='r').look(0, 0, .6).wait(.5)          # looks round for the jet as it goes by, then follows it out
def c_shooter(e):
    """launch officer, start to finish: both ends clear, full power, a look round, salute returned, launch"""
    c_check_ends(e); e.to('runup', .55).mark('run-up').look(.15, -.05); e.during(2.6, wave2); e.look(1.2, 0, .4).wait(.9).look(-1.0, 0, .5).wait(.95).look(0, -.04, .4).to('stand', .6).wait(.3); e.key('salute3', .40).wait(.40).mark('salute').wait(.7); c_shoot(e)
def bar(e, y, z, x=.60):
    """a point in front of the man, where he works now, as seen from the start of the clip"""
    p, h, _ = e.now; return np.append(p[:2], 0)+Rz(h)@np.array([x, y, z])
def busy(e, d, z=.36, x=.60, gap=.075, amp=.030, go=None):
    """both hands fiddle with something in front of him"""
    a, b = bar(e, gap, z, x), bar(e, -gap, z, x); t = e.t; n = lambda u, k, f: wob(u, 7.3, f, k+e.s); go = go or (lambda u: 0.); e.hold('L', t+.05, t+d-.1, lambda u: a+go(u)+[amp*n(u, 1, .9), amp*.8*n(u, 2, .8), amp*n(u, 3, .7)], (-.2, 1, -.5), (.80, -.35, -.45), True); e.hold('R', t+.05, t+d-.1, lambda u: b+go(u)+[amp*1.5*n(u, 4, 1.3), amp*n(u, 5, 1.1), amp*1.3*n(u, 6, 1.2)], (-.2, -1, -.5), (.80, .35, -.45), True); return e
def c_work_bar(e, z=.36):
    """kneeling, both hands on the launch bar or the hold-back"""
    e.begin('kneel_low'); a, b = bar(e, .075, z), bar(e, -.075, z); T = 6.; n = lambda u, k, f: wob(u, T, f, k+e.s); e.hold('L', -1, 99, lambda u: a+[.03*n(u, 1, .9), .02*n(u, 2, .8), .03*n(u, 3, .7)], (-.2, 1, -.5), (.80, -.35, -.45), True); e.hold('R', -1, 99, lambda u: b+[.045*n(u, 4, 1.3), .03*n(u, 5, 1.1), .04*n(u, 6, 1.2)], (-.2, -1, -.5), (.80, .35, -.45), True); e.ever(T, lambda X, t, w, e: add(X, 'headE', (.05*n(t, 7, .3), .05*n(t, 8, .4), .10*n(t, 9, .35))))
def bang(e, n=3, z=.36, x=.60, f=2.3):
    """strikes with the right fist, trunk behind it"""
    a, b, t = bar(e, .075, z, x), bar(e, -.05, z, x), e.t; d = n/f; k = lambda u: (lambda x: float(ss(0, .55, x)) if x < .62 else max(0., 1-((x-.62)/.20)**2))((u-t)*f % 1)*(0 < u-t < d); e.hold('L', t-.1, t+d, a, (-.2, 1, -.5), (.80, -.35, -.45), True); e.hold('R', t-.05, t+d, lambda u: b+[-.10*k(u), -.05*k(u), .20*k(u)], (-.4, -1, .1), (.75, .2, -.62), True); e.during(d, lambda X, u, w, e: (X.__setitem__(AT['hR'], HAND['fist']), add(X, 'chestE', (0, -.05*k(u+t), -.05*k(u+t))))[1], .02); return e
def c_hookup(e, way=3., out=(2.4, 6.6)):
    """hook-up man: bent under the jet to the nose gear, sets the launch bar, bangs it home, thumb up, sprints clear to the side, kneels, thumb up"""
    e.begin('bent'); e.body = 1.; e.effort = .5; e.walk([(way, 0)], 'crouch', end='bent').look(0, .15).to('kneel_low', .55).mark('kneel'); busy(e, 2.9).look(.1, -.42, .3, at=-1.5).look(0, .1, .3, at=-.8); bang(e); e.mark('banged').look(-.15, -.55, .3).key('kneel_thumb', .38, .05).wait(.42).mark('thumb').wait(.75); x = e.now[0][:2]; e.look(0, 0, .3).to('bent', .42, turn=-.55, stay='l'); e.walk([x+[out[0]*.35, -out[1]*.35], x+[out[0], -out[1]]], 'dash', end='bent', lead='r').mark('clear').to('kneel_up', .50, turn=1.45, stay='l').look(.35, -.1, .35).key('kneel_thumb', .40).wait(.42).mark('thumb 2').wait(1.3).key('kneel_up', .5).wait(.6)
def c_checker(e, way=8.):
    """final checker: jogs along the jet, stoops and looks under it, then a thumb raised high"""
    e.body = 1.; e.effort = .6; e.look(.7, .05, .5, at=.9).walk([(way*.5, .12), (way, 0)], 'jog').look(.5, 0).to('peer', .55, turn=.75, stay='l').mark('look under').look(-.35, .05, .5).wait(.75).look(.45, -.05, .55).wait(.85).look(0, -.2, .3).to('squat', .50).wait(.55).look(-.3, -.1, .4).to('stand', .62, turn=-.35).key('thumb_high', .42, -.18).wait(.30).mark('thumb').wait(1.7).look(0, 0, .5).key('stand', .6).wait(.7)
def c_board(e):
    """weight board: up over the head, shown to the pilot, turned to the catapult crew, wait for the nod, nod back, down"""
    e.begin('board_low'); e.wind = .7; e.look(0, -.15).to('board', .85).mark('up').wait(1.5).look(-.2, -.05, .4).to('board', .75, turn=-.55, stay='l').to('board', .70, turn=-.55, stay='r').mark('turned').wait(1.4).to('board', .75, turn=.55, stay='r').to('board', .70, turn=.55, stay='l').look(0, -.15, .4).wait(.9); e.during(.9, lambda X, t, w, e: nod(nod(X, t/.42), (t-.45)/.42, .12), .05); e.mark('nod').look(0, .05, .5).to('board_low', .85)
def c_board_hold(e): e.begin('board'); e.wind = 1.4; e.view = [(-9, 0, -.12, .1)]; e.ever(6., lambda X, t, w, e: (e.dp.__setitem__(0, .012*wob(t, 6., .8, 3)), add(X, 'chestE', (.02*wob(t, 6., .7, 5), 0, .10*wob(t, 6., .33, 6))))[1])
def c_holdback(e):
    """hold-back man: guides the bar into the deck fitting, leans on it, checks, slaps it, thumb up to the side"""
    e.begin('stand'); e.body = 1.; e.look(0, .4, .4).to('bent', .55).to('kneel_low', .55).mark('kneel'); busy(e, 2.4, .26, .58, .10); t = e.t; a, b = bar(e, .10, .26, .58), bar(e, -.10, .26, .58); q = lambda u: .5-.5*math.cos(TAU*1.1*(u-t)); [e.hold(S, t, t+2.6, lambda u, o=o: o+[-.075*q(u), 0, .012*q(u)], (-.2, g, -.5), (.80, -.30*g, -.5), True) for S, o, g in (('L', a, 1), ('R', b, -1))]
    e.during(2.7, lambda X, u, w, e: (e.dp.__iadd__(np.array([-.060, 0, .012])*w*q(u+t)), add(X, 'chestE', (0, -.10*w*q(u+t), 0)))[1]); e.mark('pulled'); bang(e, 2, .28, .58).look(.9, -.35, .35).key('-kneel_thumb', .58, .05).wait(.62).mark('thumb').wait(.9).look(0, .1, .4).to('bent', .5).to('stand', .6)
def c_carry(e): e.steady('load', 4, pose=as_vec('shoulder'), arms=(1., 0.)); e.over.append(lambda X, u, e: add(X, 'chestE', (-.03, 0, 0)))
def c_tiedown(e):
    """chain man: kneels, hooks into the deck, up to the jet, takes up the slack, ratchets it tight, tests it"""
    e.begin('shoulder'); e.body = 1.; e.look(.1, .5, .4).to('kneel_low', .75).mark('kneel'); t = e.t; d, j = bar(e, -.10, .070, .50), bar(e, .10, .95, .52); e.hold('R', t+.25, t+1.35, lambda u: d+[.02*wob(u, 5., 1.4, 2), .02*wob(u, 5., 1.2, 4), .012*max(0, wob(u, 5., 1.5, 6))], (-.1, -1, .2), (.55, .1, -.83), True); e.hold('L', t+.1, t+1.35, bar(e, .12, .34, .46), (-.2, 1, -.5), (.8, -.3, -.5), True); e.wait(1.6).mark('deck hook').look(.15, -.55, .35).key('kneel_up', .5); t = e.t; e.hold('L', t+.45, t+1.35, lambda u: j+[.02*wob(u, 5., 1.3, 3), 0, .02*wob(u, 5., 1.1, 5)], (-.3, 1, -.4), (.5, -.2, .85), True); e.hold('R', t+.45, t+1.35, j+[-.02, -.11, -.10], (-.3, -1, -.4), (.5, .3, .8), True); e.wait(1.65).mark('jet hook').look(.05, .35, .35).key('kneel_low', .5); t = e.t; m = bar(e, .02, .46, .50); ph = lambda u: TAU*1.55*(u-t); e.hold('L', t+.4, t+3.2, lambda u: m+[0, .07, -.05], (-.2, 1, -.5), (.75, -.4, -.5), True); e.hold('R', t+.4, t+3.2, lambda u: m+[.055*math.cos(ph(u)), -.09, .075*math.sin(ph(u))+.03], (-.2, -1, -.4), (.75, .45, -.35), True); e.during(3.4, lambda X, u, w, e: add(X, 'chestE', (0, .03*math.sin(ph(u+t)-.5)*w, .035*math.cos(ph(u+t)-.5)*w))).mark('tight')
    t = e.t; q = lambda u: max(0, math.sin(TAU*1.4*(u-t)))**.7; [e.hold(S, t, t+1.35, lambda u, g=g: m+[-.07*q(u), .06*g, .02*q(u)], (-.2, g, -.5), (.75, -.4*g, -.4), True) for S, g in (('L', 1), ('R', -1))]; e.during(1.43, lambda X, u, w, e: (e.dp.__iadd__(np.array([-.045, 0, .01])*q(u+t)*w), add(X, 'chestE', (0, -.10*q(u+t)*w, 0)))[1]); e.look(.2, -.5, .4).wait(.35).look(0, 0, .5).to('bent', .55).to('stand', .65)
def c_hose(e, hip=False): e.steady('drag', 4, pose=as_vec('haul_hip' if hip else 'haul'), arms=(0., 0.)); e.effort = .7; e.over.append(lambda X, u, e: (add(X, 'chestE', (0, .035*math.sin(TAU*e.x/e.pace[4]), .06*math.sin(math.pi*e.x/e.pace[4]))), add(X, 'clR', (.10, .02)))[1])
def c_push_cart(e, height=.98, width=.36):
    e.steady('push', 4, pose=as_vec('push'), arms=(0., 0.)); e.effort = .5; [e.hold(S, -1, 99, lambda u, g=g: (e.pace[1]*0+.52+e.J[0][0]*0+(e.gap if hasattr(e, 'gap') else 0.), g*width/2, height), (-.3, g*.7, -.7), (.72, 0, .69)) for S, g in (('L', 1), ('R', -1))]; e.over.append(lambda X, u, e: (setattr(e, 'gap', .008*math.sin(TAU*e.x/e.pace[4])), X)[1])
def c_guide_cart(e, height=.92): e.steady('load', 4, v=.95, pose=as_vec('stand'), arms=(0., .8)); e.hold('L', -1, 99, lambda u: (.18+.008*math.sin(TAU*e.x/e.pace[4]), .46, height), (-.4, .5, -.7), (.75, .45, -.45)); e.view = [(-9, .25, .12, .1)]
def c_captain(e):
    """plane captain: start engines (two fingers turning, other hand counts the engine), thumbs, crisp salute"""
    f = lambda X, t, w, e: tilt(tilt(X, 'R', (1, 0, 0), .20*math.sin(TAU*1.9*t)*w), 'R', (0, 1, 0), .20*math.cos(TAU*1.9*t)*w); e.look(0, -.08).to('spin', .55).mark('start'); e.during(2.8, f); e.look(.5, 0, .4).to('beckon_a', .6).look(0, -.05); e.during(1.9, lambda X, t, w, e: wag(X, 'beckon_a', 'beckon_b', 1.05*t, w)); e.to('palms_up', .5).wait(.35).key('fists_up', .18).wait(.6).to('thumb', .6).mark('thumb').wait(.9).to('stand', .6).wait(.2); c_salute(e, 1.)
def c_polish(e):
    """wipes a canopy at chest height, one hand resting on the frame"""
    e.begin('polish'); T = 5.; q = lambda u: (.575+.025*math.sin(TAU*u*.8), -.08+.15*math.cos(TAU*u*1.2)+.05*math.sin(TAU*u*.4), 1.40+.085*math.sin(TAU*u*1.2)+.05*math.sin(TAU*u*.2)); e.hold('R', -1, 99, q, (-.3, -.9, -.4), (.62, .20, .76)); e.hold('L', -1, 99, (.50, .30, 1.24), (-.3, .8, -.6), (.6, -.1, .8)); e.view = [(-9, -.05, .10, .1)]; e.ever(T, lambda X, t, w, e: (e.dp.__iadd__(np.array([.012*math.sin(TAU*t*.4), .02*math.cos(TAU*1.2*t), 0])), add(X, 'chestE', (.02*math.sin(TAU*1.2*t), .02*math.sin(TAU*1.2*t), .06*math.cos(TAU*1.2*t))))[1])
def mouth(X, t, s, w=1.): X[AT['face']][3] += w*max(0., .10+.42*smooth(t, s+31, 5.3)*max(0, .4+smooth(t, s+33, .7))); return X
def c_talk(e, T=10.):
    e.begin('talk_a'); e.body = 1.; e.free = 1.5; k = [e.r(i) for i in range(12)]; e.loop = e.t = T
    for i, (u, n) in enumerate(((1.2, 'talk_b'), (2.4, 'talk_a'), (3.9, 'talk_c'), (5.0, 'talk_b'), (6.4, 'talk_c'), (7.3, 'talk_a'), (8.4, 'talk_a'))): e.keys.append((u+.25*k[i], n, .55+.12*k[i+4]))
    for i, a in enumerate((.45, -.40, .10, .50, 0.)): e.look(a+.1*k[i], .03*k[i+1], .38, at=[.8, 2.9, 5.2, 7.0, 8.9][i]-T)
    e.over.append(lambda X, u, e: nod(nod(mouth(X, u, e.s, float(ss(0, .3, u)*ss(T, T-.3, u))), (u-2.6)/.5, .10), (u-6.3)/.5, .12))
def c_listen(e, pose='arms_crossed', T=10.):
    e.begin(pose); e.body = 1.; e.free = 1.6; e.loop = e.t = T
    for i, a in enumerate((.35, -.35, .55, 0.)): e.look(a+.15*e.r(i), .04*e.r(i+1), .45, at=[1.1, 3.8, 6.2, 8.7][i]-T)
    e.over.append(lambda X, u, e: (add(X, 'face', (0, 0, 0, 0, .5*float(ss(4.6, 5., u)*ss(6.6, 6., u)), 0)), nod(nod(X, (u-2.2)/.5, .13), (u-7.4)/.55, .13))[1])
def c_jetblast(e):
    """leans into the blast, one hand clamps the helmet, the other keeps the balance"""
    e.begin('brace'); e.wind = 2.6; e.effort = .4; e.free = 1.5; e.view = [(-9, .15, .18, .1)]; e.hold('R', -1, 99, ('head', .055, -.045, .235), (.1, -1, .15), (.25, .80, .20)); e.ever(5., lambda X, t, w, e: (e.dp.__iadd__(np.array([.020*wob(t, 5., .7, 2)+.006*wob(t, 5., 3., 4), .010*wob(t, 5., .9, 6), -.012*abs(wob(t, 5., .8, 7))])), add(X, 'pelvisE', (0, .03*wob(t, 5., .7, 2)+.012*wob(t, 5., 3.2, 3), 0)))[1])
def c_turn_away(e, hold=2.2):
    """flinches from exhaust: turns his back to it, crouches with both hands on the ear cups, waits, turns back"""
    e.body = 1.; e.wind = 1.2; e.look(.2, .1, .2).wait(.12).to('bent', .42, turn=1.05, stay='l').to('cower', .48, turn=1.15, stay='r').mark('down'); [e.hold(S, e.t-.12, e.t+hold-.1, ('head', .030, g*.150, .035), (.4, g*.6, -.8), (-.30, -g*.15, .94)) for S, g in (('L', 1), ('R', -1))]; e.during(hold, lambda X, t, w, e: (e.dp.__iadd__(np.array([.018*wob(t, 9., 1.1, 2), .008*wob(t, 9., 1.6, 3), -.01*abs(wob(t, 9., 1., 4))])*w), add(X, 'chestE', (0, .03*wob(t, 9., 1.3, 5)*w, 0)))[1]); e.look(-.8, 0, .4).to('bent', .60, turn=-1.10, stay='r').look(0, 0, .5).to('stand', .72, turn=-1.10, stay='l')
def c_point_sky(e, sweep=1.1, hold=2.6):
    """sees a jet, points at it and follows it across the sky, other hand shades the eyes"""
    e.body = 1.; e.look(-.45, -.45, .3).wait(.25).to('sky', .62).mark('point'); t0 = e.t; f = lambda X, t, w, e: (lambda a: ([tilt(X, S, (0, 0, 1), a, ('ua', 'fa', 'ha')) for S in 'LR'], add(X, 'chestE', (0, 0, a*.55)), add(X, 'headE', (0, 0, a*.30)), add(X, 'pelvisE', (0, 0, a*.25)), X)[-1])(w*(-.35+sweep*float(ss(.1, hold-.2, t)))); e.during(hold, f, .55); e.view.append((e.t-hold-.3, -.1, -.05, .4)); e.look(0, 0, .5).to('stand', .85)
def c_lookout(e):
    """binoculars at the eyes, sweeps the horizon in slow stages"""
    e.begin('glasses'); T = 12.; e.view = [(-9, 0, 0, .1)]; [e.hold(S, -1, 99, ('head', .092, g*.112, .004), (.40, g*.42, -1.), (.28, -g*.62, .73)) for S, g in (('L', 1), ('R', -1))]; f = lambda t: .50*sum(float(ss(a, a+1.2, t))*d for a, d in ((.4, .5), (2.6, .5), (5.0, -.9), (7.4, -.8), (10., .7))); e.ever(T, lambda X, t, w, e: (add(X, 'pelvisE', (0, 0, .30*f(t))), add(X, 'chestE', (0, 0, .75*f(t))), add(X, 'headE', (0, .02*wob(t, T, .4, 3), .25*f(t))), [tilt(X, S, (0, 0, 1), 1.05*f(t), ('ua', 'fa', 'ha')) for S in 'LR'], X)[-1])
def c_wave(e): e.begin('wave_a'); e.body = 1.; e.ever(3.2, lambda X, t, w, e: (e.dp.__iadd__(np.array([0, .010*math.sin(TAU*1.25*t), 0])), wag(X, 'wave_a', 'wave_b', 1.25*t, sides='R', lag=1.2))[1])
def c_thumbs_up(e, high=False): e.body = 1.; e.look(-.1, -.05, .3).key('thumb_high' if high else 'thumb', .42).wait(.42).mark('thumb').wait(1.1).look(0, 0, .5).key('stand', .55).wait(.65)
def c_kneel_watch(e, pose='kneel_up', T=9.):
    e.begin(pose); e.loop = e.t = T; e.free = 1.2
    for k in range(3): e.look(.8*e.r(k), -.12+.15*e.r(k+4), .4, at=T*(k+.3)/3.4-T)
    e.look(0, 0, .5, at=-.95)
def c_squat_watch(e, T=8.):
    """topside petty officer: low squat, one hand on the deck, eyes on the launch bar"""
    e.begin('squat_deep'); F = e.now[2]; q = (F['l'][0]+F['r'][0])/2; e.hold('R', -1, 99, (q[0]+.30, q[1]-.06, .085), (-.1, -1, .1), (.72, .1, -.68), True); e.loop = e.t = T; [e.look(.5*e.r(k), -.1+.1*e.r(k+3), .4, at=T*(k+.3)/3.4-T) for k in range(3)]; e.look(0, 0, .5, at=-.95)
def roam(style, n=4, **k): return lambda e: e.steady(style, n, **k)
CLIPS = {k: (globals().get('c_'+k), p) for k, p in dict(idle='', ahead='', turn_left='', turn_right='', slow='', stop='', brakes_on='', brakes_off='', handover='', check_ends='', runup='', look_round='', salute='', shoot='right palm on the deck at "touch"', shooter='right palm on the deck at "touch"', work_bar='both hands on the bar', hookup='both hands on the launch bar from "kneel" to "banged"', checker='', board='board between the hands, all the time', board_hold='board between the hands', holdback='both hands on the hold-back bar from "kneel" to "pulled"', carry='chain over the right shoulder, right hand holds it', tiedown='right hand at the deck hook, left hand at the jet hook, both on the tensioner', hose='hose over the right shoulder, both hands hold it', push_cart='both hands on the handle', guide_cart='left hand on the load', captain='', polish='cloth in the right hand', walk='', jog='', dash='', crouch_walk='', wind_walk='', talk='', listen='', jetblast='right hand on the helmet', turn_away='hands on the ear cups', point_sky='', lookout='binoculars between the hands', wave='', thumbs_up='', kneel_watch='', squat_watch='right palm on the deck').items()}
CLIPS.update(turn_right=(c_turn_left, ''), walk=(roam('walk'), ''), jog=(roam('jog'), ''), dash=(roam('dash'), ''), crouch_walk=(roam('crouch', head=.92), ''), wind_walk=(lambda e: (e.steady('wind', 4, arms=(1., 1.)), setattr(e, 'wind', 1.8), e.view.__setitem__(0, (-9, .1, .10, .1))), ''))
_P = {}
def plan(name, seed=0, J=None, **o):
    J = ref() if J is None else J; k = (name, seed, J.tobytes(), tuple(sorted(o.items())))
    if k not in _P: e = Errand(J, seed); CLIPS[name][0](e, **o); _P[k] = e
    return _P[k]
def clip(name, t, seed=0, lean=(0., 0.), J=None, flip=False, **o):
    """one frame of a clip -> pose vector, metres ahead, metres to the left, turn to the left (radians), all seen from where and how he stood at the start.
    lean = (deck rises ahead of him, deck rises on his left) in radians; J = joints of the body that will wear it (body['J']), so that its boots stay put; flip = left and right exchanged"""
    flip ^= name == 'turn_right'; X, f, s, h = plan(name, seed, J, **o).at(t, (lean[0], -lean[1]) if flip else lean); return (mirror(X), f, -s, -h) if flip else (X, f, s, h)
def info(name, **o):
    """length in seconds, whether it loops, metres covered, first and last pose, moments worth knowing, what the hands hold"""
    e = plan(name, **o); a, b = e.at(0.), e.at(e.t-1e-6); d = e.pace[1]*e.t if e.pace else math.hypot(b[1]-a[1], b[2]-a[2]); return dict(seconds=round(float(e.t), 2), loop=bool(e.loop), metres=round(float(d), 2), start=e.start if isinstance(e.start, str) else '', end='same' if e.loop else e.keys[-1][1], marks={k: round(float(v), 2) for k, v in e.marks.items()}, props=CLIPS[name][1])
def blend(a, b, w): """cross-fade between two results of clip()"""; return mixed(a[0], b[0], float(ss(0, 1, w))), *(a[k]+(b[k]-a[k])*float(ss(0, 1, w)) for k in (1, 2, 3))
def hands(X, J, frames=False):
    """middle of the left and right palm in metres (body's own axes, z from the deck); frames: also their axes as columns (along the fingers, across the hand, out of the palm), both right-handed"""
    R, P = crew.fk(X, J); b = crew.bones(J); out, F = [], []
    for s in 'lr': i, k = IX['hand_'+s], IX['middle_01_'+s]; pn = b['H']['palm'+s]; d = b['D']['hand_'+s]; out.append(P[0, i]*.35+P[0, k]*.65+R[0, i]@pn*.028); F.append(R[0, i]@np.stack([d, np.cross(pn, d), pn], 1))
    return (*out, *F) if frames else tuple(out)
_G = {}
def go(way, t, t0, speed, run=False, s=0., arms=None, J=None):
    """follow way points at a speed, starting at t0 from a stand -> pose, position, heading, how much is walking"""
    J = ref() if J is None else J; k = (np.round(way, 3).tobytes(), speed, run, arms if isinstance(arms, str) else None if arms is None else np.asarray(arms).tobytes(), J.tobytes(), s)
    if k not in _G:
        P = np.array(way, float); a = math.atan2(*(P[1]-P[0])[::-1]); q = (P[1:]-P[0])@Rz(a)[:2, :2]; e = Errand(J, s); e.effort = .7*run
        if arms is not None: e.keys = [(0., arms, 0.)]
        e.walk([tuple(x) for x in q], 'jog' if run else 'walk', speed, arms=1. if arms is None else .1); _G[k] = e, P[0], a
    e, o, a = _G[k]; u = min(max(t-t0, 0.), e.t); X, f, sd, h = e.at(u); g = e.lower(u)[3]; return X, o+Rz(a)[:2, :2]@[f, sd], a+h, float(g[2]) if g else 0.

# ---- pilots
def chain(keys, t):
    """head turns as (time, yaw, pitch): the eyes jump, the head follows, the shoulders come last -> triples for crew.pilot"""
    y = np.zeros((3, 2)); share = np.array([[0, 0], [.72, .84], [.20, .04]])
    for t0, a, b in keys:
        for i, (dl, dr) in enumerate(((0., .12), (.05, .20+.38*min(1.2, abs(a-y[0, 0]))), (.12, .9))): y[i] += (np.array([a, b])-y[i])*float(ss(0, 1, (t-t0-dl)/dr))
    v = y*share; v[0] = np.clip(y[0]-v[1]-v[2], -.5, .5); return tuple(v[:, 0]), tuple(v[:, 1])
def pilot_launch(t):
    """what the pilot does around a catapult shot, t = 0 when it fires -> keywords for crew.pilot; good from -16 to +9 seconds"""
    w = lambda a, b, d=.45: float(ss(a, a+d, t)*(1-ss(b, b+d, t))); y, p = chain([(-99, .25, .05), (-15.2, -.75, 0), (-14., .85, .02), (-12.7, 0, .55), (-11.7, -.25, .50), (-10.8, 0, -.05), (-10.1, -.95, .10), (-9.1, .95, .10), (-8.2, 0, .52), (-6.9, .15, .62), (-5.9, -.65, .02), (-3.2, -.12, -.02), (-2.2, 0, 0), (2.9, .05, .10), (4.3, 0, -.05), (5.6, .1, .45), (6.5, 0, -.05)], t)
    wipe = w(-10.4, -8.0, .3); a = TAU*(t+10.4)/1.5; ped = wipe*math.sin(a*.9); sh = float(ss(0., .06, t)*(1-ss(2.1, 2.5, t))); pr = .92*float(ss(0, .10, t))*(1-float(ss(2.15, 2.55, t)))-.32*float(ss(2.2, 2.5, t)*(1-ss(2.6, 3.4, t)))+.16*float(ss(2.9, 3.6, t)); fly = float(ss(3.0, 3.6, t))
    return dict(yaw=y, pitch=p, t=t, stick=(wipe*.055*math.cos(a)+fly*(.012*smooth(t, 4, 1.1)-.018*float(ss(3.1, 3.5, t)*(1-ss(4.2, 5., t)))), wipe*.060*math.sin(a)+fly*.012*smooth(t, 6, 1.3)), throttle=.045*float(ss(-7.4, -6.2, t)), pedals=ped, salute=w(-4.55, -3.55, .38), grip=float(ss(-2.95, -2.35, t)*(1-ss(2.75, 3.25, t))), press=pr, shake=.30*float(ss(-6.4, -5.8, t)*(1-ss(0, .1, t)))+.7*sh, nod=.05*w(-3.1, -2.9, .15)+.10*float(ss(0, .07, t)*(1-ss(.10, .5, t))))
def pilot_formation(t, side=1., s=0.):
    """flying close to another jet: eyes on the leader (side 1 = to the left), small quick corrections, a glance at the panel every seven seconds; a thumb up now and then"""
    k = math.floor(t/7.); keys = [(-99, side*.95, -.06)]
    for i in range(k-1, k+1): r = .8*smooth(i*3.7, s+2, 1.); keys += [(i*7+4.6+r, 0., .50), (i*7+5.5+r, side*(.95+.06*smooth(i, s, 1.7)), -.06+.05*smooth(i, s+1, 1.3))]
    y, p = chain(keys, t); n = lambda k_, f: smooth(t, s+k_, f); u = t % 28.; th = float(ss(11., 11.5, u)*(1-ss(13., 13.6, u))); return dict(yaw=y, pitch=p, t=t+s, stick=(.010*n(1, 1.4)+.005*n(2, 3.1), .012*n(3, 1.2)+.006*n(4, 2.9)), throttle=.016*n(5, .8), pedals=.10*n(6, .5), thumb=th, lean=.05*n(7, .23), press=.05+.05*n(8, .35), shake=.05+.04*n(9, .4))

def check():
    """every clip, those of the film too: starts and ends where it says, planted boots stay put, joints keep to what a body can do and, where the body has weight, to the speed of a person; nobody ever stands frozen"""
    import time, sys; src = open(HERE+'/6_code/scenes/film.py').read(); own = dict(motion=sys.modules[__name__], math=math, np=np, TAU=TAU, LINE=-16., ss=ss); exec(src[src.index('def officer(e'):src.index('motion.CLIPS.update(')], own); CLIPS.update({k: (own[k], '') for k in ('officer', 'director', 'final_check', 'blast', 'duck')})
    J = ref(); t0 = time.time(); n = 0; fps = 48.; angle = lambda a, b: np.degrees(np.arccos(np.clip((unit(a)*unit(b)).sum(-1), -1, 1))); LIMIT = dict(trunk=350, neck=500, shoulder=1000, elbow=1000, wrist=1000, hip=700, knee=850)          # degrees a second, a brisk but not a sporting movement
    part = [q for q in sys.argv[1:] if '/' in q]; a_, b_ = map(int, part[0].split('/')) if part else (0, 1); only = [q for q in sys.argv[1:] if q in CLIPS] or list(CLIPS)[a_::b_]
    for name in only:
        i = info(name); e = plan(name, 1); T = np.arange(0, i['seconds'], 1/fps); F = [clip(name, t, 1) for t in T]; n += len(T); X = np.array([f[0] for f in F]); R, P = crew.fk(X, J); a, b = X[0], clip(name, e.t-1e-6, 1)[0]; err = np.abs(a-b)[:84].max() if i['loop'] else np.abs(a-as_vec(e.start))[:84].max(); assert err < .03, (name, 'ends', err)
        c, s = np.cos([f[3] for f in F])[:, None], np.sin([f[3] for f in F])[:, None]; O = np.array([f[1:3] for f in F])[:, None]; world = lambda v: np.concatenate([c[..., None]*v[..., :1]-s[..., None]*v[..., 1:2]+O[..., :1], s[..., None]*v[..., :1]+c[..., None]*v[..., 1:2]+O[..., 1:], v[..., 2:]], -1); slip = 0.
        for q in 'lr':          # how far the point of the sole that moves least has crept while the boot was down; a boot may turn on its ball
            v = np.stack([P[:, k]+R[:, k]@o for k, o in crew.bones(J)['sole'][q]], 1); on = v[..., 2] < .004; on = on[1:] & on[:-1]; d = np.where(on, np.linalg.norm(np.diff(world(v), axis=0), axis=2), 9.).min(1); m = on.any(1); slip = max([slip]+[d[r].sum() for r in np.split(np.arange(len(m)), np.nonzero(np.diff(m.astype(int)))[0]+1) if m[r[0]] and len(r) > 4])
        g = lambda k: X[:, AT[k]]; knee, elbow, wrist = (np.array([angle(g(p+S), g(q+S)) for S in 'LR']) for p, q in (('th', 'sh'), ('ua', 'fa'), ('fa', 'ha'))); assert knee.max() < 155 and elbow.max() < 152 and wrist.max() < 80, (name, knee.max(), elbow.max(), wrist.max()); assert slip < (.03 if e.body else .06), (name, 'slides', slip)
        inn = lambda b, k: np.einsum('nji,nj->ni', R[:, IX[b]], unit(g(k))); turn = lambda d: angle(d[1:], d[:-1]).max()*fps; fast = dict(trunk=turn(np.einsum('nji,njk->nik', R[:, IX['pelvis']], R[:, IX['spine_03']])[..., 0]), neck=turn(np.einsum('nji,njk->nik', R[:, IX['spine_03']], R[:, IX['head']])[..., 0]), shoulder=max(turn(inn('spine_03', 'ua'+S)) for S in 'LR'), hip=max(turn(inn('pelvis', 'th'+S)) for S in 'LR'), **{k: np.abs(np.diff(q)).max()*fps for k, q in (('knee', knee), ('elbow', elbow), ('wrist', wrist))})
        go_ = np.linalg.norm(np.diff(world(P[:, [IX[k] for k in ('pelvis', 'spine_03', 'head', 'middle_01_l', 'middle_01_r')]]), axis=0), axis=2).max(1)*fps < .02; still = max([0]+[len(r) for r in np.split(go_, np.nonzero(np.diff(go_.astype(int)))[0]+1) if r[0]])/fps
        runs = any(q[2] and q[2]['st'] in (STYLE['jog'], STYLE['dash']) for q in e.seg); most = {**LIMIT, **(dict(knee=1700, hip=1100) if runs else {}), **(dict(elbow=1700) if e.grab else {})}          # running legs and a fist that bangs a bar home are quicker than the rest
        if e.body: assert all(fast[k] < most[k] for k in LIMIT) and still < (.2 if i['seconds'] < 25 else .4), (name, 'too quick or frozen', fast, still)
        k = max(LIMIT, key=lambda k: fast[k]/LIMIT[k]); print('%-12s %5.2f s  %s  %5.2f m   slip %.1f cm   still %.2f s   %s %3.0f deg/s%s' % (name, i['seconds'], 'loop' if i['loop'] else 'once', i['metres'], slip*100, still, k, fast[k], '' if e.body else '   (no springs)'))
    for f in (pilot_launch, pilot_formation): K = [f(t) for t in np.arange(-16, 9, .1)]; assert all(np.isfinite(np.hstack([np.ravel(v) for v in k.values()])).all() for k in K)
    print('%d frames, %.1f ms each' % (n, (time.time()-t0)/n*1000))
if __name__ == '__main__': check()
