"""Soldiers of the island base. Bodies, faces and cloth folds come from crew.py, planted boots and springs from motion.py; helmet, vest, pouches, rifle, camouflage and the motions of soldiers are made here.
One soldier is one time line (Act): runs, slides and stances follow each other without cuts, every boot stands on its own spot of the ground. x = facing, y = left, z = up, metres, seconds, radians."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, os, sys
import numpy as np

import crew, motion as M
from crew import AT, NP, NB, IX, HAND, TAU, unit, both, ss, rot
from motion import Rz, wob, add, frame_of, tread, legs, boots, stance, mixed
try: import bpy
except ImportError: bpy = None
F32 = np.float32; wrap = M.wrap; lerp = lambda a, b, w: a+(b-a)*w
Ry = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1., 0], [-math.sin(a), 0, math.cos(a)]]); Rx = lambda a: np.array([[1., 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])

# ------------------------------------------------------------------ stances of a soldier (directions of the limbs, body axes)
LOW = {'thL': (.86, .24, .42), 'shL': (-.10, .02, -1), 'thR': (.70, -.24, -.66), 'shR': (-.99, .02, .06), 'ftR': (-.12, -.03, -.99)}          # on the right knee, sitting on the heel, left boot flat in front
UPK = {'thL': (.97, .20, .10), 'shL': (-.08, .02, -1), 'thR': (.10, -.14, -1), 'shR': (-1, -.02, .25), 'ftR': (-.259, -.03, -.966)}
SEAT = {'thL': (.93, .30, .10), 'thR': (.93, -.30, .10), 'shL': (.10, .04, -1), 'shR': (.10, -.04, -1), 'ftL': (.93, .25, -.36), 'ftR': (.93, -.25, -.36)}
ARMS = dict(both(ua=(.30, .30, -.90), fa=(.75, -.20, -.60), ha=(.80, -.20, -.50)), hL='cup', hR='grip')
M.MORE.update({k: (dict(ARMS, **v), None, None) for k, v in {
 's_guard': {'thL': (.05, .17, -1), 'shL': (-.06, .02, -1), 'thR': (.0, -.15, -1), 'shR': (-.07, -.03, -1), 'ftL': (.86, .30, -.45), 'ftR': (.86, -.32, -.45), 'pelvisE': (.02, .01, 0), 'chestE': (-.01, .03, 0), 'headE': (0, -.02, 0)},
 's_ready': {'thL': (.40, .20, -.90), 'shL': (-.22, .03, -.97), 'thR': (.04, -.22, -.98), 'shR': (-.48, -.05, -.88), 'ftR': (.76, -.40, -.50), 'pelvisE': (0, .10, -.05), 'chestE': (0, .12, .02), 'headE': (0, -.18, .03)},
 's_low': {**LOW, 'pelvisE': (0, .14, 0), 'chestE': (0, .22, .03), 'headE': (0, -.20, 0)},
 's_aim': {**LOW, 'pelvisE': (0, .12, -.30), 'chestE': (.04, .22, -.20), 'headE': (.30, .30, .46), 'clR': (.10, .10)},
 's_cover': {**LOW, 'pelvisE': (0, .40, .05), 'chestE': (-.05, .74, .02), 'headE': (0, .30, -.10), 'clL': (.12, .05), 'clR': (.12, .05)},
 's_peek': {**UPK, 'pelvisE': (0, .16, 0), 'chestE': (0, .16, .04), 'headE': (0, -.16, 0)},
 's_shout': {'thL': (.46, .22, -.88), 'shL': (-.16, .03, -.98), 'thR': (-.04, -.22, -.98), 'shR': (-.40, -.05, -.90), 'ftR': (.74, -.44, -.50), 'uaL': (.62, .34, .66), 'faL': (.66, .22, .72), 'haL': (.70, .20, .69), 'hL': 'point', 'clL': (.10, .05), 'pelvisE': (0, .02, -.04), 'chestE': (.05, -.10, -.12), 'headE': (0, -.34, .14)},
 's_wave': {'thL': (.46, .22, -.88), 'shL': (-.16, .03, -.98), 'thR': (-.04, -.22, -.98), 'shR': (-.40, -.05, -.90), 'ftR': (.74, -.44, -.50), 'uaL': (.10, .72, .70), 'faL': (.30, .10, .95), 'haL': (.35, .0, .94), 'hL': 'open', 'clL': (.10, 0), 'pelvisE': (0, .04, .10), 'chestE': (.04, .02, .22), 'headE': (0, -.08, .30)},
 's_seat': {**SEAT, **both(ua=(.42, .26, -.87), fa=(.93, -.12, .06), ha=(.96, -.08, .05)), 'hL': 'grip', 'pelvisE': (0, .04, 0), 'chestE': (0, .16, 0), 'headE': (0, -.10, 0)},
 's_crawl': {**both(th=(.42, .16, -.89), sh=(-.99, .02, .04), ft=(-.10, .02, -.99)), 'pelvisE': (0, .92, 0), 'chestE': (0, .20, 0), 'headE': (0, -.55, 0), **both(ua=(.52, .22, -.83), fa=(.40, .02, -.92), ha=(.80, 0, -.60)), 'hL': 'flat'},
}.items()})

# ------------------------------------------------------------------ where the rifle is: grip seen from the breast bone, yaw, muzzle up, roll about the bore, how much right and left hand hold it; 'level' = in front of the right eye, turned with the whole man, not with the chest; 'body' = seen from the ground under him
GUN = dict(low=((.335, -.135, .035), 1.18, -.62, -.10, 1, 1), port=((.325, -.150, -.085), 1.05, .80, .10, 1, 1), hang=((.300, -.165, -.030), .95, -1.02, 0., 1, 0), aim=((.420, -.120, .275), 0., 0., 0., 1, 1, 'level'), tuck=((.300, -.285, .375), .55, 1.22, .15, 1, 0, 'body'), knee=((.345, -.150, .010), .80, .30, -.05, 1, 1), kneer=((.345, -.150, .010), .80, .30, -.05, 1, 0), back=((-.215, -.095, .200), 1.75, -.95, 0., 0, 0), over=((.330, -.140, .020), .80, .10, 0., 1, 1), lay=((.30, -.56, .046), .08, 0., 1.5708, 0, 0, 'body'))
GRIP = np.array([-.036, 0, -.052]); GUARD = np.array([.270, 0, .034]); HR, HL = np.array(HAND['grip'], float), np.array([2, 14, 12, 34, 46, 28, 38, 50, 30, 42, 54, 32, 46, 56, 30], float); HR[3:6] = 10, 16, 10          # trigger finger straight along the receiver
def slerp(A, B, w):
    """turn from one orientation to another"""
    D = A.T@B; a = math.acos(max(-1., min(1., (np.trace(D)-1)/2)))
    if a < 1e-5: return A
    return A@rot(unit(np.array([D[2, 1]-D[1, 2], D[0, 2]-D[2, 0], D[1, 0]-D[0, 1]])), a*w) if a < 3.1 else B

# ------------------------------------------------------------------ stride at every speed: between the columns everything is blended, so a run grows out of a walk
VS = np.array([.35, 1.35, 2.9, 4.4, 5.8]); GAIT = dict(L=(.46, .71, 1.08, 1.36, 1.62), duty=(.70, .61, .385, .315, .28), wd=(.10, .082, .055, .048, .042), hs=(8, 20, 4, 2, 0), to=(34, 50, 48, 52, 54), lift=(.035, .045, .18, .25, .31), drop=(.045, .030, .092, .112, .125), bob=(.008, .017, -.032, -.036, -.036), sway=(.026, .022, .013, .011, .010), roll=(.04, .065, .055, .06, .06), py=(.05, .085, .11, .14, .16), cy=(.06, .12, .20, .22, .24), l0=(.05, .05, .14, .20, .23), l1=(.05, .06, .12, .18, .20), arm=(.2, .40, .62, .82, .95), bias=(.05, .03, -.16, -.10, -.05), e0=(.3, .26, 1.45, 1.50, 1.50), e1=(.2, .34, .22, .25, .28), out=(.15, .15, .20, .20, .18), fw=(.42, .40, .37, .36, .35)); GK = list(GAIT); GA = np.array([GAIT[k] for k in GK], float)
def gait(v):
    i = min(max(int(np.searchsorted(VS, v))-1, 0), len(VS)-2); w = min(1., max(0., (v-VS[i])/(VS[i+1]-VS[i]))); d = dict(zip(GK, (GA[:, i]*(1-w)+GA[:, i+1]*w).tolist())); d['lean'] = d.pop('l0'), d.pop('l1'); d['el'] = d.pop('e0'), d.pop('e1'); d['hang'] = 0.; d['ta'] = .8; return d
def in_reach(F, p, h, q, air, lim=.945):
    """a boot in the air is never farther from the hip than the leg is long (it comes back a little before it lands); the hips would drop towards it otherwise. air = {side: share of its flight that is left}"""
    m = q['th']+q['sh']; Z = Rz(h)
    for b, x in air.items():
        A, w, c, k = F[b]; H = p+Z@q[b]['hip']; d = A-H; D = float(np.linalg.norm(d))
        if D > lim*m: n = lim*m+.03*m*(1-math.exp(-(D-lim*m)/(.03*m))); B = lerp(A, H+d*n/D, min(1., x/.04)); F[b] = B, w, c+float(B[2]-A[2]), k
def tip(q, A, w, psi, dth, floor=-9., top=9.):
    """the same boot on the same spot, tipped a little more over its ball (dth < 0) or heel; floor, top: no farther than this"""
    d = Rz(psi+q['toe'])[:, 0]; th = math.atan2(w[2], w@d)-q['pit']; t1 = min(top, max(th+dth, floor))
    if abs(t1-th) < 1e-4: return A, w
    A0, _ = M.sole(q, (0, 0), psi, th); A1, w1 = M.sole(q, (0, 0), psi, t1); return A-A0+A1, w1
def stride(st, q, s, l, P, fast=0.):
    """motion.tread for soldiers: running, the boot arrives late and comes down on its spot instead of waiting in front of it -> ankle, direction, clearance, number of the plant, heading"""
    A, w, c, _ = tread(st, q, s, l, P); i = max([0]+[k for k in range(len(P)) if P[k][2] <= s]); psi = P[i][1]
    if i+1 < len(P) and s > P[i][3]:
        x = (s-P[i][3])/max(1e-6, P[i+1][2]-P[i][3]); psi += wrap(P[i+1][1]-psi)*x*x*x*(10-15*x+6*x*x); r = .2; g = x*x/(2*r*(1-r)) if x < r else 1-(1-x)**2/(2*r*(1-r)) if x > 1-r else (x-r/2)/(1-r); d = fast*(g-x*x*x*(10-15*x+6*x*x)); A = A+np.append((np.asarray(P[i+1][0])-np.asarray(P[i][0]))*d, 0)
    return A, w, c, i, psi
def above(F, q, fw):
    """no boot sinks into the ground, whatever way it lies"""
    for b in 'lr':
        A, w, *r = F[b]; th = math.atan2(w[2], math.hypot(w[0], w[1])*(1 if w@fw > 0 else -1))-q[b]['pit']; z = -M.under(q[b], th)
        if A[2] < z: F[b] = (A*[1, 1, 0]+[0, 0, z], w, *r)
class Act(M.Errand):
    """the time line of one soldier. Added to motion.Errand: runs of any speed along a rounded way, the slide into cover, ground of any height, a rifle that both hands hold on to"""
    def __init__(e, J, seed=0, start='s_guard', gun='low', arms=0.):
        super().__init__(J, seed, start); e.body = 1.; e.wind = .25; e.free = 1.2; e.own, e.guns, e.grips, e.base, e.ground, e.arms, e.vmax = [], [(0., gun, 0.)], [], [(0., 0.)], [], arms, 0.; k = (.94+.06*e.r(3)); e.idle = k; e.aim = lambda u: (0., 0.)
    def gun(e, mode, d=.4, at=0.): e.guns.append((e.t+at, mode, d)); return e
    def grip(e, S, t0, t1, f, ramp=.3): e.grips.append((S, t0, t1, f, ramp)); return e
    # ---- running
    def travel(e, way, T, end='s_ready', face=None, carry=False, steps=None):
        """along way points (n, 3) at the times T, from the stance he is in to the stance 'end'. carry: arrives with full speed. steps: heights of treads as (distance, height)"""
        J, q = e.J, frame_of(e.J); way = np.array(way, float); p0, h0, F0 = e.now; J0 = J[0][:2]; way[0, :2] = p0[:2]-Rz(h0)[:2, :2]@J0; a0 = math.atan2(*(way[1]-way[0])[1::-1]); d0 = wrap(a0-h0); t0 = e.t
        L0 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way[:, :2], axis=0), axis=1))]); n = max(8, int(L0[-1]/.04)); x = np.linspace(0, L0[-1], n+1); C = np.stack([np.interp(x, L0, way[:, k]) for k in range(3)], 1)
        if len(way) > 2: m = max(3, int(min(1.5, .62*np.diff(L0).min())/(x[1]-x[0]))) | 1; o = np.ones(m)/m; [C.__setitem__((slice(None), k), np.convolve(np.concatenate([2*C[0, k]-C[m//2:0:-1, k], C[:, k], 2*C[-1, k]-C[-2:-m//2-1:-1, k]]), o, 'valid')) for _ in (0, 1) for k in range(3)]          # corners are rounded, both ends stay where they are
        D = np.diff(C[:, :2], axis=0); L = np.concatenate([[0], np.cumsum(np.linalg.norm(D, axis=1))]); S = L[-1]; D = np.gradient(C[:, :2], axis=0); H = np.unwrap(np.arctan2(D[:, 1], D[:, 0])); H += h0+d0-H[0]; K = np.gradient(H)/np.gradient(L); f = H[-1] if face is None or carry else H[-1]+wrap(face-H[-1]); hd = H-d0*(1-ss(0, min(.9, S*.5), L))+(f-H[-1])*ss(max(S-1.0, S*.4), S, L)
        Si = np.interp(L0, x, L); T = np.array(T, float); v_ = S/max(.1, T[-1]-T[0]); tau = float(np.clip(v_/3.3, .5, 1.3)); tau = min(tau, .6*(T[-1]-T[0])); tq = T.copy(); tq[0] += tau/2; tq[-1] -= 0 if carry else tau/2; g = np.arange(T[0]-tau, T[-1]+tau+.01, 1/240.); r = np.interp(g, tq, Si); r = np.where(g > tq[-1], S+(g-tq[-1])*(Si[-1]-Si[-2])/(tq[-1]-tq[-2]), r) if carry else r; w = np.linspace(0, 1, int(tau*240)+2)[1:-1]; w = np.minimum(1, np.minimum(w/.34, (1-w)/.13)); w = .5-.5*np.cos(math.pi*w); w /= w.sum(); s = np.convolve(np.pad(r, len(w)//2, 'edge'), w, 'same')[len(w)//2:len(r)+len(w)//2]; i = (g >= T[0]-1e-9) & (g <= T[-1]+1e-9); g, s = g[i], np.maximum.accumulate(s[i]); s = (s-s[0])*S/(s[-1]-s[0]); v = np.gradient(s, 1/240.); e.vmax = max(e.vmax, float(v.max())); o = np.hanning(99)[1:-1]; o /= o.sum(); soft = lambda y: np.convolve(np.pad(y, 48, 'edge'), o, 'valid'); acc = soft(np.gradient(v, 1/240.)); bk = soft(.36*np.tanh(v*v*np.interp(s, L, K)/3.53))
        vs = lambda x: float(np.interp(x, s, v)); k = q['k']; sk = [0.]
        if steps: sk += [a for a, _ in steps]; sk = np.array(sk+[S] if S-sk[-1] > .12 else sk)
        else:
            while sk[-1] < S-.03: a = sk[-1]; l = np.interp(vs(a+.35), VS, GAIT['L'])*k; sk.append(a+max(.34, l*(.74 if a == 0 else 1.)))
            sk = np.array(sk)
            if not carry: sk = sk[:-1] if len(sk) > 2 and S-sk[-2] < .45*(sk[-1]-sk[-2]) else sk; sk = sk*S/sk[-1]
            else: sk = np.append(sk, sk[-1]+(sk[-1]-sk[-2]))
        qe, FE = stance(end, J); Z = Rz(hd[-1])[:2, :2]; B = (np.append(C[-1, :2]+Z@J0, qe[2]), hd[-1], {b: (C[-1, :2]+Z@G_, g_+hd[-1], th, c, Rz(hd[-1])@m) for b, (G_, g_, th, c, m) in FE.items()}); u = np.array([math.cos(a0), math.sin(a0)]); lead = 'l' if F0['l'][0]@u < F0['r'][0]@u-.02 else 'r' if F0['r'][0]@u < F0['l'][0]@u-.02 else 'l' if d0 > 0 else 'r'; oth = 'lr'[lead == 'l']; u1 = np.array([math.cos(H[-1]), math.sin(H[-1])]); fwd = {b: float((B[2][b][0]-C[-1, :2])@u1) for b in 'lr'}; near = {b: math.sqrt(max(.12, .36**2-max(0., abs(float(np.cross(u1, B[2][b][0]-C[-1, :2])))-.09)**2))*k for b in 'lr'}; front = 'l' if fwd['l'] > fwd['r']+.08 else 'r' if fwd['r'] > fwd['l']+.08 else ''
        if front and not carry and not steps and (lead if (len(sk)-1) % 2 == 0 else oth) != front: m = len(sk)-1; m_ = m+1 if m < 2 or S/m > .92*float(np.median(np.diff(sk))) else m-1; sk = np.interp(np.linspace(0, m, m_+1), np.arange(m+1), sk)          # the boot that ends up in front lands last
        n = len(sk)-1; lk = np.append(np.diff(sk), sk[-1]-sk[-2]); lk = np.append(lk[:1], (lk[:-1]+lk[1:])/2); G = [gait(vs(a)) for a in sk]; ab = [(min(.40*k, 2*g_['duty']*g_['fw']*l), min(.56*k, 2*g_['duty']*(1-g_['fw'])*l)) for g_, l in zip(G, lk)]; at = lambda a: np.array([np.interp(a, L, C[:, 0]), np.interp(a, L, C[:, 1])]); hh = lambda a: float(np.interp(a, L, hd)); z0 = e.base[-1][1]; gz = (lambda a: float(np.interp(a, [0, *[b for b, _ in steps]], [z0, *[b for _, b in steps]]))) if steps else (lambda a: float(np.interp(a, L, C[:, 2]))-C[0, 2]+z0)
        P = {lead: [(F0[lead][0], F0[lead][1], -9e9, .04*lk[0])], oth: [(F0[oth][0], F0[oth][1], -9e9, ab[0][1])]}; Zs = {lead: [z0], oth: [z0]}
        for j in range(1, n+2):
            b = lead if j % 2 else oth; sg = 1 if b == 'l' else -1; last = j >= n and not carry; j_ = min(j, n); a = sk[j_] if j <= n else sk[n]+lk[n]; Q = B[2][b][0] if last else at(min(a, S))+max(0, a-S)*np.array([math.cos(hd[-1]), math.sin(hd[-1])])+Rz(hh(a))[:2, :2]@[0, sg*G[j_]['wd']*k]; P[b].append((Q, B[2][b][1] if last else hh(a), (a-ab[j_][0] if not last else max(sk[n-1]+.08, S+min(0., fwd[b])-near[b]) if j == n else min(S-.03*lk[n], max(S+fwd[b]-near[b], S-.24*lk[n]))), 9e9 if last else a+ab[j_][1])); Zs[b].append(gz(min(a, S))); e.ground.append(Zs[b][-1])
        mk = {b: (F0[b][4], B[2][b][4]) for b in 'lr'}; off = 0 if oth == 'l' else 1; zz = (p0[2], qe[2]); T0, T1 = T[0], T[-1]
        def state(t):
            """boots and rhythm at time t, height the hips want, height that the legs under him allow"""
            a = float(np.interp(t, g, s)); vv = float(np.interp(t, g, v)); st = gait(max(vv, .55 if steps else .35)); l = float(np.interp(a, sk, lk)); st['L'] = l; ph = float(np.interp(a, sk, np.arange(n+1))) if a < sk[-1] else n+(a-sk[-1])/lk[-1]; k0 = float(ss(0, .8*lk[0], a)); k1 = 1. if carry else float(1-ss(S-.8*lk[n], S, a)); kk = k0*k1; h = hh(a); Z = Rz(h); z = gz(a-.10*float(ss(0, .3, a)*(1-ss(S-.3, S, a)))) if steps else gz(a); F = {}; top = 9.; o = np.append(at(a), 0); fast = float(ss(1.2, 2.6, vv)); air = {}
            for b in 'lr':
                A, w, c, i, psi = stride(st, q[b], a, l, P[b], fast); y = Zs[b][i]; A, w = tip(q[b], A, w, psi, 0., -.80-.75*fast)
                if i == 0: A, w = tip(q[b], A, w, psi, F0[b][2]*float(1-ss(0, .6*P[b][1][2], a)), min(F0[b][2], -.9))
                if not carry and i == len(P[b])-1: g_ = float(ss(max(P[b][i][2], S-.25), S-.004, a)); A, w = tip(q[b], A, w, psi, B[2][b][2]*g_); A = A+[0, 0, B[2][b][3]*g_]; c += B[2][b][3]*g_
                if a > P[b][i][3] and i+1 < len(P[b]):
                    x = (a-P[b][i][3])/max(1e-6, P[b][i+1][2]-P[b][i][3]); d = Zs[b][i+1]-y; y += d*float(ss(0., .62, x) if d > .02 else ss(.35, 1., x)); u_ = .05*(abs(d) > .02)*math.sin(math.pi*x)-c*.50*float(ss(.42, .75, x))*fast; A = A+[0, 0, u_]; c += u_; air[b] = 1-x          # over the edge of a step; running, the heel comes up behind, the knee does not fly up in front
                else: H_ = o+Z@(np.append(J0, 0)+q[b]['hip']); top = min(top, A[2]+y-z+math.sqrt(max(.02, (.975*(q['th']+q['sh']))**2-(A[0]-H_[0])**2-(A[1]-H_[1])**2))-q[b]['hip'][2])
                fw = Z[:, 0]; w = w if w@fw > -.28 else unit(fw*-.28-np.array([0, 0, .96])); F[b] = (A+[0, 0, y-z], w, c+y-z, mk[b][int(a > S/2)])
            want = zz[0]*(1-k0)+(zz[1]*(1-k1) if not carry else 0)+(q['H']-st['drop']*k-.045*bool(steps)+st['bob']*math.cos(TAU*(ph-.08)))*kk if carry or S > 1.6*lk.max() else zz[0]+(zz[1]-zz[0])*float(ss(0, S, a))-.012*kk
            return a, vv, st, ph, kk, h, Z, z, F, air, want, top
        tt = np.arange(T0, T1+1/80., 1/80.); hz = np.array([min(state(t)[-2:]) for t in np.minimum(tt, T1)]); hz = np.pad(hz, 10, 'edge'); hz = np.min([hz[k_:len(hz)-10+k_] for k_ in range(11)], 0); o = np.hanning(13)[1:-1]; hz = np.convolve(hz, o/o.sum(), 'valid')          # hips follow the lower of both, smoothly
        def low(t):
            a, vv, st, ph, kk, h, Z, z, F, air, want, top = state(t); bank = float(np.interp(t, g, bk))*kk; push = .34*math.tanh(float(np.interp(t, g, acc))/3.34); y = st['sway']*math.cos(math.pi*(ph+off-.04))*kk+bank*.80; x = push*.26*float(ss(T0, T0+.35, t)*(1. if carry else 1-ss(T1-.35, T1, t))); z_ = lerp(zz[0], float(np.interp(t, tt, hz)), float(ss(T0, T0+.15, t))); z_ = z_ if carry else lerp(z_, zz[1], float(ss(T1-.15, T1, t))); p = np.append(at(a), z_)+Z@np.array([J0[0]+x, y, 0]); in_reach(F, p, h, q, air)
            return p, h, F, dict(st=st, ph=ph+off, k=kk, bank=bank, push=push, v=vv, s=a, z=z)
        e.seg.append((t0, t0+T1-T0, None, e.now, B, None, '')); e.own.append((t0, t0+T1-T0, lambda t: low(t-t0+T0), 1.)); e.keys.append((e.t, 's_ready', .4)); e.t = t0+T1-T0
        if not carry: e.keys.append((e.t-.45, end, .5))
        e.now = B; e.base.append((e.t, gz(S))); e.last = low(T1), sk, lk; return e
    def slide(e, D, T, goal, end='s_low', d=None):
        """the last D metres on the right shin and the left heel, body leaning back, then up against the cover; starts from what the run left"""
        (p0, h0, F0, go), sk, lk = e.last; J, q = e.J, frame_of(e.J); J0 = J[0][:2]; qe, FE = stance(end, J); Z = Rz(h0)[:2, :2]; goal = np.asarray(goal, float); B = (np.append(goal[:2]+Z@J0, qe[2]), h0, {b: (goal[:2]+Z@G, g+h0, th, c, Rz(h0)@m) for b, (G, g, th, c, m) in FE.items()}); K = boots(J, B[2]); t0 = e.t; fw = Rz(h0)[:, 0]; lf = Rz(h0)[:, 1]; z0 = e.base[-1][1]; a, b = q['th'], q['sh']
        def low(t):
            x = min(1., max(0., (t-t0)/T)); g = 1-(1-x)**2; g = lerp(g, float(ss(0, 1, x)), .12); p = p0+(B[0]-p0)*g; z = float(np.interp(x, [0, .10, .20, .30, .40, .55, .75, 1.], [p0[2], .835, .745, .600, .475, .420, .405, qe[2]])); z = lerp(z, qe[2], float(ss(.7, 1, x))); p[2] = z; F = {}
            hl = p+[0, 0, 0]; A = hl+fw*float(np.interp(x, [0, .2, .4, 1], [.30, .62, .70, .66]))+lf*.11; fin = K['l'][0]; m = float((A-fin)@fw); A = A-fw*max(0., m); d_ = float(np.linalg.norm(A[:2]-fin[:2])); th = .50*float(ss(.10, .3, x)*(1-ss(.62, .86, x))); y, w = M.sole(q['l'], (0, 0), B[2]['l'][1], th); w1 = float(ss(0, .22, x)); zl = y[2]+.10*(1-float(ss(.0, .24, x))); al = np.append(A[:2], zl); al = F0['l'][0]*(1-w1)+al*w1; al = lerp(al, fin, float(ss(.55, .9, x))); wl = unit(F0['l'][1]*(1-w1)+w*w1); F['l'] = al, unit(lerp(wl, K['l'][1], float(ss(.7, .95, x)))), max(0., al[2]-y[2]), None
            fr = K['r'][0]; w2 = float(ss(0, .30, x)); ar = p-fw*float(np.interp(x, [0, .3, .6, 1], [.34, .20, .16, .12]))-lf*.12; ar[2] = float(np.interp(x, [0, .3, .7, 1], [.26, .12, .11, fr[2]])); ar = F0['r'][0]*(1-w2)+ar*w2; ar = lerp(ar, fr, float(ss(.5, 1, x))); dr = unit(-fw*.62-np.array([0, 0, .80])); wr = unit(F0['r'][1]*(1-w2)+dr*w2); F['r'] = ar, unit(lerp(wr, K['r'][1], float(ss(.55, 1, x)))), .2, fw+[0, 0, -.35]-lf*.12
            above(F, q, fw); ar = F['r'][0]; on = float(ss(.28, .44, x))          # the right knee rides on the ground: hips are lowered or raised until it does
            for _ in range(5):
                hip = p+Rz(h0)@(crew.euler(np.array([[0, -.16, 0]]))[0]@q['r']['hip']); d = ar-hip; dd = min(np.linalg.norm(d), .985*(a+b)); d = unit(d); m = unit(F['r'][3]-d*(F['r'][3]@d)); c = np.clip((a*a+dd*dd-b*b)/(2*a*dd), -1, 1); kz = hip[2]+(d*c+m*math.sqrt(1-c*c))[2]*a; p[2] += (.060-kz)*(.7*on if kz > .06 else .9)
            p[2] = p[2] if zz is None else lerp(p0[2], float(np.interp(t, tt, zz)), float(ss(0, .06, t-t0))*float(1-ss(T-.06, T, t-t0)))+(B[0][2]-p0[2])*float(ss(T-.06, T, t-t0))
            return p, h0, F, dict(st=go['st'], ph=go['ph']+.6*x, k=float(1-ss(0, .25, x)), bank=go['bank']*(1-x), push=0., v=0., s=0., z=z0+(goal[2]-z0)*g if len(goal) > 2 else z0, slide=x)
        zz = None; tt = np.arange(t0, t0+T+1/120., 1/120.); o = np.hanning(17)[1:-1]; zz = np.convolve(np.pad([low(min(t, t0+T))[0][2] for t in tt], 7, 'edge'), o/o.sum(), 'valid')          # weight: the fall is smooth
        e.seg.append((t0, t0+T, None, e.now, B, None, '')); e.own.append((t0, t0+T, low, 0.)); e.keys += [(t0-.05, 's_low', .5), (t0+T*.75, end, .4)]; e.t = t0+T; e.now = B; e.base.append((e.t, low(e.t)[3]['z'])); return e
    def hips(e, d, f, B):
        """a stretch of time in which f(share of the time, time) gives hips, heading and boots directly"""
        t0 = e.t; e.seg.append((t0, t0+d, None, e.now, B, None, '')); e.own.append((t0, t0+d, lambda t: f(min(1., (t-t0)/d), t-t0), 0.)); e.t = t0+d; e.now = B; return e
    def spans(e):
        """stretches in which hips and boots are led directly, without springs; neighbours belong together"""
        if e.sim.get('n') != len(e.own):
            S = []
            for a, b, *_ in sorted((q[0], q[1]) for q in e.own): S = S[:-1]+[(S[-1][0], max(b, S[-1][1]))] if S and a <= S[-1][1]+.05 else S+[(a, b)]
            e.sim['n'], e.sim['s'] = len(e.own), S
        return e.sim['s']
    def lower(e, t):
        for a, b, f, _ in e.own:
            if a <= t < b or (t >= b and f is e.own[-1][2] and b >= e.t-1e-6): return f(min(t, b))
        return super().lower(t)
    def wish(e, u, go=None):
        """goals of trunk and arms; running adds its own carriage, blasts make everybody duck"""
        t = u; r = next((f(t)[3] for a, b, f, _ in e.own if a <= t < b), None); X = super().wish(u)
        if r and r['k'] > 0:
            k = r['k']; st = r['st']; Y = M.carriage(X, st, r['ph'], k, 1., e.arms); X = Y; X[AT['pelvisE']] += (-.62*r['bank'], .50*r['push']*k, 0); X[AT['chestE']] += (-.22*r['bank'], .32*r['push']*k, 0); X[AT['headE']] += (.55*r['bank'], -.55*r['push']*k, 0)
        if r and 'slide' in r: x = r['slide']; w = float(ss(.05, .3, x)*(1-ss(.60, .95, x))); add(X, 'pelvisE', (0, -.36*w, .10*w)); add(X, 'chestE', (0, .02*w, .05*w)); add(X, 'headE', (0, .22*w, -.12*w))
        return X
    # ---- one moment
    def at(e, t):
        """pose vector, place, heading, height of the ground, rifle as (place, axes) in the body's own frame"""
        T = e.loop or e.t; u = t % T if e.loop else min(max(t, 0.), T); J = e.J; p1, h1, F, r = e.lower(u); w = max([0.]+[float((ss(a-.02, a+.22, u) if a > 0 else 1.)*(1-ss(b-.10, b+.12, u) if b < T-1e-6 else 1.)) for a, b in e.spans()])
        if w < 1: Y = e.ride(u); X, p, h = Y[:NP].copy(), Y[NP:NP+3].copy(), float(Y[NP+3])
        if w > 0:
            X1 = e.wish(u); q = p1+Rz(h1)@e.dp
            if w < 1: X = mixed(X, X1, w); p = lerp(p, q, w); h = lerp(h, h1, w)
            else: X, p, h = X1, q, h1
        W = lambda f, k: wob(u, max(T, 4.), f, k+e.s*1.7); still = 1-w; br = math.sin(TAU*(.27+.33*e.effort)*u+e.s)*(1+1.7*e.effort); p[:2] += Rz(h)[:2, :2]@np.array([.005*W(.33, 1), .010*W(.21, 3)])*still; add(X, 'pelvisE', np.array([.016*W(.21, 3), .008*W(.5, 5), .018*W(.17, 6)])*still); add(X, 'chestE', np.array([-.016*W(.21, 3), -.012*br+.01*W(1.6, 8)*e.wind, .020*W(.23, 9)])*[still, 1, still]); add(X, 'headE', np.array([.014*W(.3, 10), .009*br+.014*W(.6, 11), .02*W(.31, 12)])*(.4+.6*still)); add(X, 'clL', (.020*br, 0)); add(X, 'clR', (.020*br, 0))
        # rifle and hands
        R_, P_ = np.empty((1, NB+2, 3, 3)), np.zeros((1, NB+2, 3)); aim = e.aim(u); gun = None; eye = J[IX['head']]+[.085, -.030, .040]
        for i in range(2):
            crew.trunk(X[None], J, R_, P_); R, P = R_[0], P_[0].copy(); P[:, 2] += p[2]-P[0, 2]; C = R[3]; B = P[3]; go = r if r else dict(ph=0., k=0.); k = go['k']; ph = go['ph']
            o = G = None
            for t0, m, d in e.guns:
                if m is None: continue
                x = 1. if o is None else float(ss(t0, t0+d, u)); o1, a, b, c, wr, wl, *lv = GUN[m]
                if x <= 0: continue
                G1 = Rz(aim[0])@Ry(-aim[1]) if lv == ['level'] else Rz(a)@Ry(-b)@Rx(c) if lv else C@Rz(a)@Ry(-b)@Rx(c); o1 = P[IX['head']]+R[IX['head']]@(eye-J[IX['head']])+G1@np.array([.105, 0, -.103]) if lv == ['level'] else np.array([*o1[:2], o1[2]+0.]) if lv else B+C@np.asarray(o1, float); o, G, w_ = (o1, G1, np.array([wr, wl], float)) if o is None else (lerp(o, o1, x), slerp(G, G1, x), lerp(w_, np.array([wr, wl], float), x))
            if o is not None: s = 1-k; o = o+C@np.array([.012*math.cos(math.pi*(ph-.25))*k+.003*W(.9, 41)*s, .016*math.sin(math.pi*(ph-.15))*k+.003*W(.8, 42)*s, -.017*math.cos(TAU*(ph-.30))*k-.004*br]); G = G@Rz(.060*math.sin(math.pi*(ph-.3))*k+.012*W(.7, 43)*s)@Ry(-.055*math.cos(TAU*(ph-.22))*k-.010*W(.6, 44)*s); gun = o, G
            todo = [] if gun is None else [('R', w_[0], o+G@GRIP, G@[.94, .04, -.34], G@[.10, 1., .02], HR, (-.45, -.80, -.55), .017), ('L', w_[1], o+G@GUARD, G@unit(np.array([.66, -.72, .14])), G@[.05, -.20, 1.], HL, (-.10, .72, -.72), .026)]
            for S, a, b, f, ramp in e.grips:
                x = float(ss(a-ramp, a, u)*(1-ss(b, b+ramp, u)))
                if x > 0: c, ha, n, hand, hint, th = f(u, R, P); todo.append((S, x, np.asarray(c, float), np.asarray(ha, float), np.asarray(n, float), np.asarray(HAND[hand] if isinstance(hand, str) else hand, float), hint, th))
            for S, x, c, ha, n, hand, hint, th in todo:
                if x < .003: continue
                Y = X.copy(); s = S.lower(); lh = np.linalg.norm(J[IX['middle_01_'+s]]-J[IX['hand_'+s]]); ha, n = unit(ha), unit(n)
                for _ in range(2): n1 = unit(n-ha*(n@ha)); crew.reach(Y, P, J, S, c-n1*(.026+th)-ha*.65*lh, hint, ha); fa = Y[AT['fa'+S]]; ha = unit(ha+.38*fa) if fa@ha > -.3 else ha
                Y[AT['h'+S]] = hand; Y[AT['sp'+S]] = 0
                if i: M.palm(Y, J, S, n1)
                q = M.ARM[S]; X[q] = mixed(X, Y, x)[q] if x < 1 else Y[q]
        X, f, sd = legs(X, J, p, h, F, k if r else 0.); z = r['z'] if r else [b for a, b in e.base if a <= u+1e-9][-1]; return X, f, sd, h, z, gun

# ------------------------------------------------------------------ what soldiers do: every act takes d seconds from now on, first gets into its stance and starts from whatever came before
def into(e, pose, d=.7, **k):
    """steps into a stance unless he is in it already"""
    if getattr(e, 'pose', e.start) != pose: e.to(pose, d, **k)
    e.pose = pose; return e
def glance(e, t1, every=1.6, yaw=.9, pitch=0., up=.12):
    """eyes, then head, then shoulders go to new places until t1"""
    t, i = e.t+.35, int(e.t*7)
    while t < t1-.7: a, b = e.r(i), e.r(i+50); e.view.append((t, yaw*(a if abs(a) > .25 else math.copysign(.6, a)), pitch+up*b, .32+.16*abs(b))); t += every*(.62+.55*abs(e.r(i+90))); i += 1
def helmet_hand(side=1, x=-.085, z=.168, y=.030):
    """hand clamped over the helmet, elbow in front"""
    return lambda u, R, P: (P[IX['head']]+R[IX['head']]@[x, side*y, z], R[IX['head']]@[-.78, -.42*side, -.28], R[IX['head']]@[.62, -.15*side, -.75], 'cup', R[3]@np.array([.95, .55*side, -.15]), .008)
def a_guard(e, d):
    """stands guard, rifle low, shifts his weight and looks round; now and then he turns to another side"""
    t1 = e.t+d; into(e, 's_guard', .8).gun('low', .5); t0 = e.t; glance(e, t1, 1.9, 1.0); n = int((t1-t0)/6.5)
    for i in range(n): a = .55*(1 if e.r(i+7) > 0 else -1)*(1 if i % 2 == 0 else -1); e.cue(t0+2.2+6.5*i); (e.to('s_guard', 1.0, turn=a, stay='l' if a > 0 else 'r') if e.t+1.1 < t1 else e)
    e.over.append(lambda X, u, e: (e.dp.__iadd__(np.array([0, .022*M.smooth(u, e.s+3, .23), -.006*abs(M.smooth(u, e.s+3, .23))])*float(ss(t0, t0+.8, u)*ss(t1+.1, t1-.4, u))), X)[1])
def a_kneel(e, d): """low on one knee, rifle ready, looks about"""; t1 = e.t+d; e.effort = .5; into(e, 's_low', .65).gun('knee', .4); glance(e, t1, 1.3, .8, -.05)
def a_cover(e, d, hand='L'):
    """down behind the cover: head between the shoulders, one arm over the helmet, rifle upright against the chest"""
    t1 = e.t+d; e.gun('tuck', .35); into(e, 's_cover', .42); t0 = e.t-.12; e.grip(hand, t0, t1-.05, helmet_hand(1 if hand == 'L' else -1), .34); e.effort = .75; t = e.t+.8; i = 0
    while t < t1-1.: e.view.append((t, .55*e.r(i+20), -.10+.12*e.r(i+30), .25)); e.view.append((t+.55+.3*abs(e.r(i+40)), 0., .05, .22)); t += 1.5+1.2*abs(e.r(i+60)); i += 1
    e.over.append(lambda X, u, e: (e.dp.__iadd__(np.array([.010*M.smooth(u, e.s+5, .9), .012*M.smooth(u, e.s+6, .7), -.010*abs(M.smooth(u, e.s+7, 1.1))])*float(ss(t0, t0+.5, u)*ss(t1+.1, t1-.3, u))), add(X, 'chestE', (.03*M.smooth(u, e.s+8, .8), .05*M.smooth(u, e.s+9, .6), 0)))[1])
def a_peek(e, d):
    """comes up behind the cover and looks over it for a moment, down again"""
    t1 = e.t+d; into(e, 's_low', .5).gun('knee', .35); t = e.t+.3; e.effort = .5
    while t+1.6 < t1: e.cue(t).to('s_peek', .45); e.view += [(t+.2, .5*e.r(int(t)), -.06, .3), (t+.8, -.6*e.r(int(t)), -.04, .3), (t+1.3, 0, 0, .25)]; e.cue(t+1.35).to('s_low', .36); t += 2.6
def a_aim(e, d, aim=None):
    """on one knee, rifle at the shoulder, follows something with the muzzle. aim(seconds) -> turn to the left, up; or a pair of numbers"""
    t1 = e.t+d; t0 = e.t; e.gun('aim', .45, .10); into(e, 's_aim', .6); f = aim if callable(aim) else (lambda u, q=aim: q) if aim else (lambda u: (.22*M.smooth(u, e.s+2, .22), .30+.12*M.smooth(u, e.s+3, .17))); old = e.aim; on = e.start == 's_aim' and t0 == 0; w = lambda u: float((1. if on else ss(t0, t0+.6, u))*ss(t1+.05, t1-.35, u)); e.aim = lambda u: tuple(w(u)*q+(1-w(u))*o for q, o in zip(f(u-t0), old(u)))
    e.over.append(lambda X, u, e: (lambda k, a, b: (add(X, 'pelvisE', (0, -.25*b*k, .30*a*k)), add(X, 'chestE', (0, -.42*b*k, .45*a*k)), add(X, 'headE', (0, -.22*b*k, .20*a*k)))[-1])(w(u), *f(u-t0)))
def a_shout(e, d):
    """sees the jets: points at the sky and shouts, then drives the others on with a sweeping arm"""
    t1 = e.t+d; t0 = e.t; e.gun('hang', .35); into(e, 's_shout', .5); e.view.append((t0+.05, .10, -.25, .25)); e.effort = .8; t = e.t+1.15; i = 0
    while t+.9 < t1: e.cue(t).key('s_wave', .34).cue(t+.30); e.during(min(1.5, t1-e.t-.35), lambda X, x, w, e: (M.tilt(X, 'L', (0, 0, 1), -.75*w*math.sin(TAU*1.35*x), ('ua', 'fa', 'ha')), M.tilt(X, 'L', (0, 1, 0), .50*w*(.5-.5*math.cos(TAU*1.35*x)), ('ua', 'fa', 'ha')), add(X, 'chestE', (0, .05*w*math.sin(TAU*1.35*x), -.12*w*math.sin(TAU*1.35*x))))[2], .22); e.view += [(t+.05, 1.0*(1 if i % 2 == 0 else -1), .05, .3), (t+1.45, .05, -.22, .3)]; e.key('s_shout', .42); t = e.t+1.2; i += 1
    e.over.append(lambda X, u, e: M.mouth(X, u*1.35, e.s, 2.3*float(ss(t0+.1, t0+.3, u)*ss(t1, t1-.25, u)))); e.over.append(lambda X, u, e: add(X, 'face', (0, 0, 0, 0, -.35*float(ss(t0, t0+.3, u)*ss(t1, t1-.3, u)), .5*float(ss(t0, t0+.3, u)*ss(t1, t1-.3, u)))))
def a_radio(e, d, stand=False):
    """talks on the radio: handset at the left ear, eyes on the sky and on the others"""
    t1 = e.t+d; t0 = e.t; e.gun('hang' if stand else 'kneer', .4); into(e, 's_ready' if stand else 's_low', .65); f = lambda u, R, P: (P[IX['head']]+R[IX['head']]@[.022, .118, -.018], R[IX['head']]@[.10, .22, .95], R[IX['head']]@[-.02, -1., -.10], 'grip', R[3]@np.array([.35, .85, -.75]), .022); f.phone = 1; e.grip('L', t0+.35, t1-.05, f, .4); e.effort = .5
    glance(e, t1, 1.5, .55, -.10, .22); e.over.append(lambda X, u, e: M.mouth(X, u, e.s, 1.25*float(ss(t0+.7, t0+1., u)*ss(t1-.2, t1-.5, u))*float(M.smooth(u, e.s+77, .35) > -.35))); e.over.append(lambda X, u, e: add(X, 'headE', (-.10*float(ss(t0+.2, t0+.7, u)*ss(t1, t1-.4, u)), .07*float(ss(t0+.2, t0+.7, u)*ss(t1, t1-.4, u)), 0)))
WHEELS = dict(L=(.50, .20, .90), R=(.50, -.20, .90), r=.070, axis='x', turn=None)          # hand wheels seen from the ground under the seat
def a_gunner(e, d, wheels=None, seat=.55, look=(0., -.35)):
    """sits behind a gun, both hands on the cranks of the hand wheels. turn(seconds) -> angles of the left and right crank; look: turn to the left, up of the sight line"""
    w = {**WHEELS, **(wheels or {})}; J = e.J; q = frame_of(J); t1 = e.t+d; t0 = e.t; p0, h0, F0 = e.now; Z = Rz(h0); on = getattr(e, 'pose', e.start) == 's_seat'; o = np.append(p0[:2], 0)-Z@(J[0]*[1, 1, 0])-(0 if on else Z@np.array([.40, 0, 0])); hip = o+Z@np.array([J[0][0], 0, seat+.115]); K0 = boots(J, F0); F1 = {b: (*M.sole(q[b], (o+Z@np.array([.50, g*.19, 0]))[:2], h0+g*.12, 0.), 0., Z@np.array([.7, g*.25, .7])) for b, g in (('l', 1), ('r', -1))}; B = hip, h0, {b: ((o+Z@np.array([.50, g*.19, 0]))[:2], h0+g*.12, 0., 0., F1[b][3]) for b, g in (('l', 1), ('r', -1))}
    if not on:
        def f(x, t):
            g = float(ss(.18, 1., x)); p = lerp(p0, hip, g); p[2] = lerp(p0[2], hip[2], float(ss(.25, .95, x))); F = {}
            for b, (a, c) in dict(l=(0., .42), r=(.36, .80)).items(): y = min(1., max(0., (x-a)/(c-a))); y = y*y*y*(10-15*y+6*y*y); hop = .10*math.sin(math.pi*y); F[b] = (lerp(K0[b][0], F1[b][0], y)+[0, 0, hop], unit(lerp(K0[b][1], F1[b][1], y)), hop, unit(lerp(K0[b][3], F1[b][3], y)))
            return p, h0, F, None
        e.hips(1.15, f, B); e.keys.append((t0+.1, 's_seat', .9)); e.guns.append((t0-9., None, 0.))
    e.pose = 's_seat'; turn = w['turn'] or (lambda u: (1.9*TAU*.28*u+.8*M.smooth(u, e.s, .5)*TAU*.30, -1.3*TAU*.25*u-.9*M.smooth(u, e.s+4, .4)*TAU*.3+1.)); up = np.array([0, 0, 1.]); side = np.array([0, 1., 0]) if w['axis'] == 'x' else np.array([1., 0, 0])
    for i, S in enumerate('LR'): g = 1-2*i; c = np.array(w[S], float)-[J[0][0]*0, 0, 0]; e.grip(S, t0+(0 if on else .9), t1+(.31 if e.more else 0), (lambda u, R, P, c=c, i=i, g=g: (c+w['r']*(side*math.cos(turn(u)[i])+up*math.sin(turn(u)[i])), [.93, -.10*g, .22], [.22, -.25*g, -.95], 'grip', (-.15, .75*g, -.65), .014)), .4)
    e.hips(max(.01, t1-e.t), lambda x, t: (hip.copy(), h0, F1, None), B); e.keys.append((e.t-.01, 's_seat', .1)); e.view.append((t0+(-9 if on else .8), look[0], look[1], .5)); t = t0+2.2; k = 0
    while t < t1-1.4: e.view += [(t, look[0]+.5*e.r(k+3), look[1]+.2*e.r(k+8), .3), (t+.9, look[0], look[1], .3)]; t += 2.8+1.5*abs(e.r(k)); k += 1
    s0 = lambda u: float(ss(t0+(-1 if on else .9), t0+(0 if on else 1.4), u)); e.over.append(lambda X, u, e: (add(X, 'chestE', (0, .02*s0(u)*math.sin(turn(u)[0]), .05*s0(u)*math.cos(turn(u)[1]))), add(X, 'face', (0, 0, 0, 0, -.3*s0(u), 0)))[1])
def a_prone(e, d):
    """throws himself on the ground and stays there, both hands over the helmet, legs apart"""
    J = e.J; q = frame_of(J); p0, h0, F0 = e.now; t0 = e.t; Z = Rz(h0); K0 = boots(J, F0); on = getattr(e, 'pose', e.start) == 's_prone'; o = np.append(p0[:2], 0); fin = o+Z@np.array([.86 if not on else 0., 0, .178]); L = q['th']+q['sh']; F1 = {b: (fin-Z@np.array([.985*L, -g*.175, .085]), Z@unit(np.array([-.52, .42*g, -.74])), .3, Z@np.array([.1, g*.5, -1.])) for b, g in (('l', 1), ('r', -1))}; above(F1, q, Z[:, 0]); e.pose = 's_prone'; e.effort = .8; on and e.gun('lay', .1)
    if not on:
        T = 1.25; mid = {b: (lerp(K0[b][0], F1[b][0], .30)*[1, 1, 0]+[0, 0, .105], Z@unit(np.array([-.12, 0, -.99])), .3, Z@np.array([1., g*.15, 0])) for b, g in (('l', 1), ('r', -1))}
        def f(x, t):
            a, b_ = float(ss(0., .42, x)), float(ss(.36, .92, x)); p = o+Z@np.array([.86*(.30*a+.70*b_)-.10*math.sin(math.pi*a)*(1-b_), 0, 0]); p[2] = lerp(lerp(p0[2], .475, a), fin[2], b_)+.012*math.sin(math.pi*float(ss(.88, 1., x))); F = {}
            for b in 'lr': m = lerp(K0[b][0], mid[b][0], a); m[2] += .05*math.sin(math.pi*a); y = lerp(m, F1[b][0], b_); F[b] = (y, unit(lerp(lerp(K0[b][1], mid[b][1], a), F1[b][1], b_)), .3, unit(lerp(lerp(K0[b][3], mid[b][3], a), F1[b][3], b_)))
            above(F, q, Z[:, 0]); return p, h0, F, None
        e.gun('lay', .75, .28); e.hips(T, f, e.now); e.keys += [(t0, 's_crawl', .46), (t0+.42, 's_prone', .62)]
    t1 = t0+d; e.hips(max(.01, t1-e.t), lambda x, t: (fin.copy(), h0, F1, None), (fin, h0, F0)); e.keys.append((e.t-.01, 's_prone', .1)); [e.grip(S, t0+(-9 if on else 1.25), t1, helmet_hand(g, -.055, .165, .050), .35) for S, g in (('L', 1), ('R', -1))]; e.over.append(lambda X, u, e: (e.dp.__iadd__(np.array([0, .006*M.smooth(u, e.s+5, .8), .004*M.smooth(u, e.s+6, 1.1)])*float(ss(t0+1.2, t0+1.6, u)) if not on else np.zeros(3)), add(X, 'headE', (.05*M.smooth(u, e.s+3, .6), .04*M.smooth(u, e.s+8, .7), 0)))[1])
M.MORE['s_prone'] = ({**both(th=(-1., .10, -.05), sh=(-1., .12, .02), ft=(-.52, .42, -.74)), 'pelvisE': (0, 1.50, 0), 'chestE': (0, -.06, 0), 'headE': (0, -.05, .55), **both(ua=(.62, .74, -.10), fa=(.10, -.80, .58), ha=(-.20, -.90, .30)), 'hL': 'cup', 'hR': 'cup'}, None, None)
ACTS = dict(guard=(a_guard, 's_guard', 14.), kneel=(a_kneel, 's_low', 8.), cover=(a_cover, 's_cover', 8.), peek=(a_peek, 's_low', 8.), aim=(a_aim, 's_aim', 8.), shout=(a_shout, 's_shout', 6.), radio=(a_radio, 's_low', 9.), call=(lambda e, d, **k: a_radio(e, d, True, **k), 's_ready', 9.), gunner=(a_gunner, 's_seat', 12.), prone=(a_prone, 's_prone', 8.), ready=(lambda e, d: (into(e, 's_ready', .6).gun('low', .3), glance(e, e.t+d, 1.2, .9)), 's_ready', 8.))
MOVES = 'run', 'walk', 'slide', 'climb'          # clips that lead from one place to the next
CARRY = dict(rifle=('low', 0.), gunner=(None, 1.), radio=('low', 0.), officer=(None, 1.), tanker=(None, 1.))          # how each of them carries the rifle, how much the arms swing

def line(way, J, seed=0, kit='rifle', shocks=(), last=20.):
    """time line of one soldier from (t, x, y, z, clip, heading[, options]) -> Act, place and heading where it starts, time when it starts"""
    way = [(float(w[0]), np.array(w[1:4], float), w[4], w[5] if len(w) > 5 else None, dict(w[6]) if len(w) > 6 else {}) for w in way]; P0 = way[0][1]; far = next((w[1] for w in way if np.linalg.norm(w[1][:2]-P0[:2]) > .2), P0+[1, 0, 0]); h0 = way[0][3] if way[0][3] is not None else math.atan2(*(far-P0)[1::-1]); t0 = way[0][0]; loc = lambda p: Rz(-h0)@(p-P0); first = way[0][2]; g, arms = CARRY[kit]
    e = Act(J, seed, 's_ready' if first in MOVES else ACTS[first][1], g, arms); e.pose = e.start; i = 0
    if g is None: e.gun = lambda *a, **k: e          # nothing in the hands
    while i < len(way):
        t, p, c, h, opt = way[i]; e.t = t-t0
        if c not in MOVES:
            end = way[i+1][0]-t0 if i+1 < len(way) else e.t+last
            assert i+1 == len(way) or np.linalg.norm((way[i+1][1]-p)[:2]) < .3, ('"%s" does not lead anywhere: use run, walk, slide or climb between two places' % c, way[i][:3])
            assert i+1 == len(way) or c not in ('gunner', 'prone') or way[i+1][2] == c, 'nobody gets up from "%s" again' % c; e.more = i+1 < len(way) and way[i+1][2] == c; ACTS[c][0](e, end-e.t, **opt); e.t = end; i += 1; e.guns = e.guns if i > 1 or len(e.guns) < 2 or e.guns[1][0] > .2 else [(0., e.guns[1][1], 0.)]+e.guns[2:]; continue          # whoever starts in a stance has the rifle where it belongs
        j = i+1
        while j < len(way)-1 and way[j][2] in MOVES and way[j][2] != 'climb' and c != 'climb': j += 1
        assert j < len(way), 'a way ends with a stance, not with "%s"' % c
        pts = [loc(w[1]) for w in way[i:j+1]]; T = [w[0]-t0 for w in way[i:j+1]]; nx, h1 = way[j][2], way[j][3]; face = None if h1 is None else h1-h0
        if nx == 'gunner' and h1 is not None: pts[-1] = pts[-1]+Rz(h1-h0)@np.array([.40, 0, 0])
        if c == 'climb': st = way[i][4].get('steps') or max(1, round(abs(pts[1][2]-pts[0][2])/.19)); S = float(np.linalg.norm((pts[1]-pts[0])[:2])); go = way[i][4].get('going', S/(st+.6)); e.gun('port', .35); e.travel(pts, T, 's_ready', face, steps=[(S-go*(st-k)*1.-.0, pts[0][2]+(pts[1][2]-pts[0][2])*k/st) for k in range(1, st+1)]); e.pose = 's_ready'
        elif way[j-1][2] == 'slide':
            d = pts[-1]-pts[-2]; n = float(np.linalg.norm(d[:2])); D = min(1.95, .45*n); v = (n+.92*D)/(T[-1]-T[-2]-(.35 if j-1 == i else 0.)); ts = 1.92*D/v; q = pts[-1]-d*(D/n); e.travel(pts[:-1]+[q], T[:-1]+[T[-1]-ts], carry=True); e.gun('port', .3, -.10); e.slide(D, ts, pts[-1]); e.pose = 's_low'
            if face is not None and abs(wrap(face-e.now[1])) > .12: e.to('s_low', .5, turn=wrap(face-e.now[1]))
        else: end = {'guard': 's_guard', 'kneel': 's_low', 'aim': 's_low', 'cover': 's_low', 'radio': 's_low', 'peek': 's_low'}.get(nx, 's_ready'); e.travel(pts, T, end, face); e.pose = end          # the last step leads down on the knee
        i = j
    for ts, k in shocks:          # a blast: everybody jerks together and comes up again slowly
        u = ts-t0; e.over.append(lambda X, x, e, u=u, k=k: (lambda w: (e.dp.__iadd__(np.array([0, 0, -.05*w])), add(X, 'chestE', (.05*w*e.r(5), .16*w, 0)), add(X, 'headE', (0, .22*w, 0)), add(X, 'clL', (.16*w, 0)), add(X, 'clR', (.16*w, 0)), add(X, 'face', (0, 0, .9*w, 0, 0, 0)))[-1])(k*float(ss(u+.04, u+.16, x))*math.exp(-max(0., x-u-.2)/.55)) if x > u else X)
    return e, P0, h0, t0

# ------------------------------------------------------------------ cloth, webbing, metal: every texture hangs on the attribute 'rest', so it moves with the body
def clothes():
    """materials of soldiers, all names start with s_"""
    if 's_camo' in bpy.data.materials: return
    crew.wardrobe(); from materials import new, flat
    def start(name):
        m, n = new(name); i = n('ShaderNodeObjectInfo').node; r = i.outputs['Random']; at = lambda k: n('ShaderNodeAttribute', out=1, attribute_name=k); T = n('ShaderNodeSeparateXYZ', at('tone')).node.outputs; w = n('ShaderNodeVectorMath', at('rest'), n('ShaderNodeCombineXYZ', n.mul(r, 37.), n.mul(r, 91.), n.mul(r, 53.)), operation='ADD'); return n, r, w, T[0], T[2]
    off = lambda n, w, *k: n('ShaderNodeVectorMath', w, k, operation='ADD'); DUST = (.33, .255, .165)
    def cloth(name, c, spots=(), k=.03, relief=.5, rough=.92, dirt=.4, fade=.25, crumple=.0014, sheen=.10):
        """woven cloth: camouflage printed on it, bleached by the sun, dark in the folds, dust where knees, elbows and boots touch the ground"""
        n, r, w, cav, du = start(name); q = n.mix(r, tuple(x*.90 for x in c), tuple(x*1.12 for x in c)); big, mid, fine = n.noise(3.1, w, 5., .62), n.noise(12., w, 5., .68), n.noise(85., w, 3., .6); edge = n.f('MULTIPLY_ADD', n.noise(48., w, 2., .5), .030, -.015)
        for j, (col, sc, lim) in enumerate(spots): q = n.mix(n.ss(n.add(n.noise(sc, off(n, w, 5.*j, 3.*j, 9.*j), 2.4, .48), edge), lim, lim+.010), q, col)
        q = n.mix(n.mul(n.ss(big, .42, .72), fade), q, n.mix(.55, q, (.40, .37, .29))); q = n.mix(n.mul(n.ss(fine, .35, .75), .20), q, n.mix(.6, q, (.02, .02, .018))); st = n.sat(n.mul(n.mul(n.ss(n.add(n.mul(mid, .60), n.mul(big, .40)), .505, .64), n.ss(fine, .25, .6, .5, 1.)), dirt)); q = n.mix(st, q, n.mix(.75, q, (.045, .035, .024))); q = n.mix(n.mul(cav, .70), q, n.mix(.85, q, (.012, .011, .009)))
        d = n.sat(n.mul(n.add(du, .10), n.ss(n.add(n.mul(mid, .65), n.mul(fine, .35)), .30, .58, .25, 1.25))); q = n.mix(n.mul(d, .85), q, n.mix(fine, tuple(x*.75 for x in DUST), DUST)); wr = n.add(n.mul(n.noise(21., w, 4., .55), .7), n.mul(n.noise(66., w, 3., .55), .3)); h = n('ShaderNodeBump', .55, crumple*6, Height=wr, Normal=n.nmap(n.img('cloth_normal', n.uv(1/k)), relief))
        b = n.bsdf(Base_Color=q, Roughness=n.lerp(d, rough, .98), Normal=h); i = b.node.inputs; i['Sheen Weight'].default_value = sheen; i['Sheen Roughness'].default_value = .45; i['Specular IOR Level'].default_value = .20; n.end(b)
    def hard(name, c, rough=.5, metal=0., worn=.4, under=(.30, .29, .27), dust=.35, spec=.5):
        """metal, plastic, rubber: rubbed bright at random places, finger marks, dust in the corners"""
        n, r, w, cav, du = start(name); a, f, g = n.noise(16., w, 5., .65), n.noise(140., w, 3., .6), n.noise(42., w, 4., .7); q = n.mix(n.mul(n.ss(a, .50, .68), worn*.5), c, n.mix(.4, c, (.13, .12, .105))); ch = n.mul(n.ss(n.add(n.mul(g, .6), n.mul(f, .4)), .585, .625), worn); q = n.mix(ch, q, under); d = n.sat(n.mul(n.add(dust, du), n.ss(n.add(n.mul(a, .6), n.mul(f, .4)), .44, .66))); q = n.mix(d, q, tuple(x*.8 for x in DUST)); q = n.mix(n.mul(cav, .7), q, (.010, .010, .009)); b = n.bsdf(Base_Color=q, Roughness=n.f('MAXIMUM', n.lerp(a, rough-.10, rough+.12), n.mul(d, .95)), Metallic=n.mul(n.f('MAXIMUM', ch, metal), n.f('SUBTRACT', 1., d)), Normal=n('ShaderNodeBump', .3, .0010, Height=n.add(f, n.mul(ch, -.8)))); b.node.inputs['Specular IOR Level'].default_value = spec; n.end(b)
    m = bpy.data.materials['skin'].copy(); m.name = 's_skin'; t = m.node_tree; b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'); q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value, q.inputs[2].default_value = .7, .31; t.links.new(b.inputs['Roughness'].links[0].from_socket, q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .27          # dry, dusty skin
    tan, olive, brown, dark = (.205, .172, .104), (.070, .080, .042), (.098, .062, .036), (.026, .027, .021); spots = ((olive, 5.6, .475), (brown, 6.8, .555), (dark, 9.5, .625)); cloth('s_camo', tan, spots); cloth('s_camo2', tan, spots, k=.022, crumple=.0006, fade=.15); cloth('s_cover', tan, spots, k=.026, crumple=.0020, fade=.35, dirt=.5)
    for q, c, k in (('s_vest', (.098, .092, .056), .036), ('s_pouch', (.112, .100, .060), .032), ('s_web', (.080, .076, .046), .016), ('s_band', (.040, .043, .028), .014), ('s_over', (.066, .070, .046), .030), ('s_tank', (.030, .031, .029), .026), ('s_strap', (.052, .052, .036), .014)): cloth(q, c, (), k, .75 if k < .02 else .55, crumple=.0006 if k < .02 else .0012, dirt=.55)
    cloth('s_boot', (.150, .104, .062), (), .018, .30, .84, .5, .2, .0012, .12); cloth('s_lace', (.085, .065, .042), (), .012, .8, crumple=.0003); cloth('s_glove', (.120, .098, .062), (), .02, .4, .80, .6, .25, .0008); cloth('s_glove2', (.036, .038, .032), (), .02, .4, .78, .5, .2, .0008)
    hard('s_gun', (.017, .017, .018), .40, .55, .40, dust=.03); hard('s_poly', (.020, .020, .019), .56, 0., .30, (.06, .06, .055), .08); hard('s_mag', (.036, .036, .033), .50, .3, .45, dust=.10); hard('s_pad', (.082, .078, .052), .66, 0., .45, (.15, .14, .10), .5); hard('s_radio', (.050, .055, .033), .55, .1, .5, (.16, .155, .14)); hard('s_dark', (.010, .010, .010), .8, 0., .1); hard('s_rub', (.016, .016, .016), .74, 0., .3, (.06, .055, .045), .6); hard('s_brass', (.42, .27, .09), .36, .9, .3); flat('s_glass', (.012, .018, .030), .05, 0., spec=.9, Coat_Weight=1.)

# ------------------------------------------------------------------ gear: built once on the standing body, then it moves with the skin next to it
def wear(r, g, at=None, bone=None, near=None, dust=0., cav=0., S=None):
    """adds a model to a dressed body. at: number of the skin point it is sewn to (stiff); near: numbers of skin points, every point follows its neighbour (soft); bone: fixed to a bone"""
    V = np.array(g.v, float); F = [(f[0], f[i], f[i+1], m) for f, m in zip(g.f, g.m) for i in range(1, len(f)-1)]; T = np.array([q[:3] for q in F], np.int64); names = [str(q) for q in r['names']]; new_ = [q for q in dict.fromkeys(q[3] for q in F) if q not in names]; names += new_; no = {q: i for i, q in enumerate(names)}; n, k = len(r['V']), len(V)
    if bone is not None: wi, ww, si, sw = np.tile([IX[bone], 0, 0, 0], (k, 1)), np.tile([1., 0, 0, 0], (k, 1)), np.zeros((k, 3), int), np.zeros((k, 3))
    else: i = np.full(k, at) if near is None else near[np.concatenate([((q[:, None]-r['S'][near][None])**2).sum(2).argmin(1) for q in np.array_split(V, max(1, k//400))])]; wi, ww, si, sw = (r[q][i] for q in ('wi', 'ww', 'si', 'sw'))
    S = V if S is None else S; o = np.einsum('nk,nkc->nc', sw, crew.draped()[0][0][si]) if np.any(sw) else 0.
    for q, x in dict(V=(V+o).astype(F32), S=S.astype(F32), wi=wi.astype(np.int64), ww=ww.astype(F32), si=si.astype(np.int32), sw=sw.astype(F32), flut=np.zeros(k, r['flut'].dtype), tone=np.tile(np.array([cav, dust], F32), (k, 1)), F=(T+n).astype(np.int32), mat=np.array([no[q[3]] for q in F], np.int32), uv=crew.boxmap(S, T).astype(F32), tag=np.full(len(T), -1, r['tag'].dtype)).items(): r[q] = np.concatenate([r[q], x])
    r['names'] = np.array(names); return slice(n, n+k)
def pouch(g, w, h, d, mat='s_pouch', flap=True, tops=0, rows=2):
    """bag of cloth lying on the plane x = 0: soft edges, flap with a tab, webbing, or open with magazines looking out"""
    from army_kit import bx
    bx(g, -.004, d, -w/2, w/2, -h/2, h/2, mat, min(.012, d*.35)); [bx(g, d-.002, d+.0022, -w/2+.004, w/2-.004, z-.009, z+.009, 's_web', .002) for z in np.linspace(-h/2+.030, h/2-(.055 if flap else .035), rows)]
    if flap: bx(g, -.002, d+.005, -w/2-.003, w/2+.003, h/2-.040, h/2+.007, mat, .008); bx(g, d+.003, d+.008, -.010, .010, h/2-.062, h/2-.020, 's_web', .002)
    for i in range(tops):
        y = (i-(tops-1)/2)*w/tops; a = w/tops*.40; bx(g, .006, d-.010, y-a, y+a, h/2-.01, h/2+.034, 's_mag', .004); bx(g, .004, d-.008, y-a-.001, y+a+.001, h/2+.028, h/2+.038, 's_poly', .003); g.tube([(0, y, h/2-.02), (.002, y, h/2+.030), (d*.5, y, h/2+.043), (d+.001, y, h/2+.026), (d+.003, y, h/2-.03)], .0024, 5, 's_strap', False)
def rifle(q=1):
    """assault rifle in its own axes: x = muzzle, y = left, z = up, origin at the top of the pistol grip"""
    from meshkit import Geo; from army_kit import bx; g = Geo(); G = 's_gun'; P = 's_poly'; sec = lambda x, w, z0, z1: [(x, -w, z0), (x, w, z0), (x, w, z1), (x, -w, z1)]
    bx(g, -.078, .168, -.0160, .0160, -.046, .014, G, .005); bx(g, -.080, .196, -.0175, .0175, .012, .053, G, .007); bx(g, .052, .122, -.0195, .0195, -.066, -.030, G, .004); bx(g, -.078, -.052, -.013, .013, -.036, .046, G, .006)
    bx(g, -.070, .440, -.0105, .0105, .050, .0575, G, .002)
    for x in np.arange(-.064, .436, .0205 if q else .041): g.box(x, x+.0105, -.0112, .0112, .0565, .0610, G)
    ring = lambda x, r: [(x, r*math.cos(TAU*(i+.5)/8), .030+r*math.sin(TAU*(i+.5)/8)) for i in range(8)]; g.loft([ring(.194, .024), ring(.197, .0275), ring(.436, .0265), ring(.440, .0225)], P)
    for x in np.arange(.222, .420, .036): [bx(g, x, x+.022, sy*.0245-.003, sy*.0245+.003, .023, .037, 's_dark', .002) for sy in (-1, 1)]; bx(g, x, x+.022, -.007, .007, .0015, .006, 's_dark', .002)
    C = lambda a, b, r, r2=None, m=G, z=.030: g.cyl((a, 0, z), (b, 0, z), r, r2, 12 if q else 8, m); C(.438, .556, .0088, .0078); C(.470, .492, .0140); g.cyl((.480, 0, .041), (.480, 0, .064), .0045, n=6, mat=G); bx(g, .466, .494, -.009, .009, .058, .064, G, .002); C(.552, .562, .0105); C(.562, .604, .0112, .0118); C(.6035, .6045, .0062, m='s_dark')
    for a in np.arange(6)*TAU/6: g.cbox((.584, .0114*math.cos(a), .030+.0114*math.sin(a)), (.026, .003, .003), 's_dark')
    R_ = [(z, x, l) for z, x, l in ((-.030, .087, .060), (-.075, .088, .061), (-.120, .093, .061), (-.160, .102, .061), (-.196, .113, .060))]; g.loft([[(x-l/2, -.0112, z), (x+l/2, -.0112, z-.004), (x+l/2, .0112, z-.004), (x-l/2, .0112, z)] for z, x, l in R_], 's_mag'); bx(g, .080, .148, -.0135, .0135, -.206, -.194, P, .003); [g.loft([[(x-l/2+f*l, sy*.0112, z), (x-l/2+f*l+.007, sy*.0112, z), (x-l/2+f*l+.007, sy*.0135, z), (x-l/2+f*l, sy*.0135, z)] for z, x, l in R_[1:]], 's_mag') for f in (.22, .60) for sy in (-1, 1)]
    sl = lambda z, x, a, b: [(x+a*math.cos(TAU*i/10), b*math.sin(TAU*i/10), z) for i in range(10)]; g.loft([sl(-.044, -.022, .024, .0145), sl(-.070, -.031, .021, .0155), sl(-.100, -.042, .021, .0160), sl(-.132, -.053, .023, .0155), sl(-.140, -.055, .018, .012)], P); g.tube([(.008, 0, -.045), (.012, 0, -.072), (.040, 0, -.078), (.056, 0, -.064)], .0032, 5, G, False); g.tube([(.018, 0, -.045), (.016, 0, -.056), (.022, 0, -.067)], .0030, 5, G)
    C(-.230, -.076, .0145, m=G, z=.022); C(-.092, -.080, .0185, m=G, z=.022); A_ = [(-.140, -.004, .043), (-.150, -.024, .045), (-.235, -.040, .046), (-.296, -.078, .047), (-.306, -.080, .046)]; g.loft([[(x, -w, a+.006), (x, -w*.6, a), (x, w*.6, a), (x, w, a+.006), (x, w, b-.008), (x, w*.5, b), (x, -w*.5, b), (x, -w, b-.008)] for (x, a, b), w in zip(A_, (.0185, .0205, .0205, .0205, .0195))], P); bx(g, -.319, -.304, -.0195, .0195, -.083, .047, 's_rub', .005); bx(g, -.262, -.196, -.0212, .0212, -.022, -.002, 's_dark', .003)
    bx(g, -.012, .066, -.0135, .0135, .0600, .0720, G, .003); g.cyl((-.028, 0, .094), (.080, 0, .094), .0205, n=14, mat=G); g.cyl((-.044, 0, .094), (-.026, 0, .094), .0225, n=14, mat=P); g.cyl((.074, 0, .094), (.104, 0, .094), .0240, n=14, mat=P); [g.cyl((x, 0, .094), (x+.0012, 0, .094), .0185, n=14, mat='s_glass') for x in (-.0452, .1042)]; g.cyl((.022, 0, .112), (.022, 0, .126), .0095, n=8, mat=P); g.cyl((.022, -.018, .094), (.022, -.034, .094), .0095, n=8, mat=P)
    bx(g, .036, .104, -.0192, -.0165, .020, .042, 's_dark', .001); bx(g, .012, .034, -.0245, -.0165, .024, .040, G, .003); g.cyl((-.006, .015, -.014), (-.006, .0215, -.014), .0065, n=8, mat=G); bx(g, -.010, .016, .0195, .0225, -.018, -.010, G, .001); bx(g, .330, .392, -.0420, -.0250, .018, .044, P, .004); g.cyl((.390, -.0335, .031), (.398, -.0335, .031), .0095, n=10, mat='s_glass'); [g.tube([(x, y, z), (x, y, z-.016), (x+.014, y, z-.016), (x+.014, y, z)], .0022, 5, G, False) for x, y, z in ((.356, .018, .012), (-.276, 0, -.072))]
    return g
def skull(r):
    """where the helmet sits: middle, half length, half width, top, height of the eyes; taken from the skull of this very body"""
    a = r['all']; names = [str(q) for q in a['names']]; b = crew._LIB['out']['deck', str(r['who']), '1' if ('deck', str(r['who']), '1') in crew._LIB['out'] else r['detail']]; v = b['S'][np.unique(b['F'][b['mat'] == [str(q) for q in b['names']].index('capcloth')])]; v = v[v[:, 2] > b['eyes'][0][2]-.02]; return (v[:, 0].min()+v[:, 0].max())/2, (v[:, 0].max()-v[:, 0].min())/2+.022, np.abs(v[:, 1]).max()+.030, v[:, 2].max()+.022, float(b['eyes'][0][2]), float(b['eyes'][0][0])
def helmet(r, q, rnd, tank=False):
    """ballistic helmet with cloth cover, rubber rim, elastic band, mount for night glasses, pads and chin strap; or the padded helmet of a tank crew with ear cups"""
    from meshkit import Geo; from army_kit import bx, bolt; g = Geo(); cx, ax, by, zt, ez, ex = skull(r); cz = ez+.004; hz = zt-cz; ax += .010*tank; by += .008*tank; nf, nt = {2: (64, 16), 1: (44, 12), 0: (22, 7)}[q]; deg = math.pi/180; dy = by/.121
    K, Z_ = ([0, 24, 40, 62, 104, 132, 180], [.040, .040, .020, -.014, -.016, -.044, -.050]) if not tank else ([0, 30, 48, 70, 100, 140, 180], [.044, .042, -.020, -.072, -.076, -.066, -.070]); rim = lambda f: ez+float(np.interp(abs(wrap(f))/deg, K, Z_)); rim_ = lambda f: np.mean([rim(f+k*6*deg) for k in range(-2, 3)])
    def at(f, t, o=0.):
        """point on the shell: angle around (0 = front), share of the way from the top to the rim, distance from the shell"""
        zr = rim_(f); tm = math.acos(min(1., (zr-cz)/hz)) if zr > cz else math.pi/2+(cz-zr)/hz; a = t*tm; c = max(0., math.cos(a)); k = (1-c**2.25)**(1/2.25) if a < math.pi/2 else 1.; z = cz+hz*c if a < math.pi/2 else cz-hz*(a-math.pi/2); fl = 0. if tank else .010*max(0., (t-.80)/.20)**2*(.4+.6*min(1., abs(wrap(f))/(60*deg))); x, y = (ax+o)*k*math.cos(f), (by+o)*k*math.sin(f); d = fl
        if tank: d += .0085*abs(math.sin(math.pi*3.5*(y/by)))**.6*(k < .995)*min(1, 3*(1-t)+.25)+.002
        else: d += .0010*math.sin(9*f+7*t)*math.sin(14*t+2*f)*(o > 0)
        n = math.hypot(math.cos(f), math.sin(f)); return cx+x+d*math.cos(f)*k, y+d*math.sin(f)*k, z+(o+d*.8)*c
    fs = np.arange(nf)*TAU/nf; ts = np.linspace(0, 1, nt+1)[1:]; top = [at(0, .001, .003)]; m = 's_tank' if tank else 's_cover'
    for o, mat, inside in ((.003, m, 0), (-.008, 's_dark', 1)): V = [at(0., 1e-4, o)]+[at(f, t, o) for t in ts for f in fs]; L = lambda j, i: 1+j*nf+i % nf; F = [(0, L(0, i), L(0, i+1)) for i in range(nf)]+[(L(j, i), L(j+1, i), L(j+1, i+1), L(j, i+1)) for j in range(nt-1) for i in range(nf)]; g.add(V, [f[::-1] for f in F] if inside else F, mat)
    E = np.array([at(f, 1., -.0025) for f in fs]); N_ = np.array([(math.cos(f), math.sin(f), 0) for f in fs]); tb = [[tuple(p+n_*.0068*math.cos(a)+np.array([0, 0, .0062*math.sin(a)])) for a in np.arange(6)*TAU/6] for p, n_ in zip(E, N_)]; g.loft(tb+tb[:1], 's_rub' if not tank else 's_strap', False, False)
    if not tank:
        zb = lambda f, dz: next((at(f, t, .0052) for t in np.linspace(1., .3, 60) if at(f, t)[2] >= rim_(f)+dz), at(f, .7, .0052)); B0, B1 = [zb(f, .016) for f in fs], [zb(f, .040) for f in fs]; g.loft([B0+B0[:1], B1+B1[:1]], 's_band', False, False, False)
        def on(f, dz, o): t = next((t for t in np.linspace(1., .3, 90) if at(f, t)[2] >= rim_(f)+dz), .6); return at(f, t, o)
        if rnd.random() < .45:          # dust goggles pushed up on the front of the helmet, rubber band to the back
            fg = np.linspace(-1, 1, 23); hw = lambda u: .0225*(1-.62*abs(u)**5)-.004*math.exp(-(u/.13)**2); lo, hi = [[on(u*50*deg, .064+k*hw(u)-.006*math.exp(-(u/.13)**2)*(k < 0), .003+o) for u in fg] for k, o in ((-1.22, .0), (1.22, .0))]; LO, HI = [[on(u*50*deg, .064+k*hw(u), .016) for u in fg] for k in (-1.12, 1.12)]; li_, hi_ = [[on(u*47*deg, .064+k*hw(u), .0168) for u in fg] for k in (-.80, .80)]
            g.loft([lo, LO, li_], 's_rub', False, False, False); g.loft([hi_, HI, hi], 's_rub', False, False, False); [g.add([a_[i], b_[i], c_[i], d_[i], e_[i], f_[i]], [(0, 1, 2, 5), (5, 2, 3, 4)] if not i else [(5, 2, 1, 0), (4, 3, 2, 5)], 's_rub') for i in (0, -1) for a_, b_, c_, d_, e_, f_ in [(lo, LO, li_, hi_, HI, hi)]]; m_ = [on(u*47*deg, .064, .0205) for u in fg]; g.loft([li_, m_, hi_], 's_glass', False, False, False)
            fb = np.linspace(48, 312, 40)*deg; P_ = [on(f, .064-.014*ss(48*deg, 120*deg, f)*ss(312*deg, 240*deg, f), .0062) for f in fb]; crew.band(g, P_, .024, .0022, 's_strap', [(math.cos(f), math.sin(f), .25) for f in fb])
        else:
            p = np.array(zb(0., .052)); g_ = np.array(zb(0., .085)); ti = math.atan2(p[0]-g_[0], g_[2]-p[2])
            with g.at(p=tuple(p), ry=-ti): bx(g, -.002, .007, -.021, .021, -.022, .024, 's_poly', .004); bx(g, .005, .015, -.012, .012, -.012, .014, 's_gun', .003); [bolt(g, (.007, y, z), (1, 0, 0), .0032, 's_gun') for y, z in ((-.015, .018), (.015, .018), (0, -.017))]
        for s_ in (-1, 1): p = np.array(at(s_*92*deg, .80, .004)); bx(g, p[0]-.034, p[0]+.034, *sorted((p[1], p[1]+s_*.006)), p[2]-.007, p[2]+.007, 's_poly', .002)
    else:
        for s_ in (-1, 1): c = (cx-.012, s_*(by-.004), ez-.018); g.cyl(c, (c[0], c[1]+s_*.022, c[2]), .044, .040, 18, 's_poly'); g.cyl((c[0], c[1]+s_*.022, c[2]), (c[0], c[1]+s_*.027, c[2]), .030, .026, 16, 's_radio')
        g.tube([(cx+.01, by+.012, ez-.040), (cx+.060, by*.86, ez-.085), (ex+.010, by*.40, ez-.092), (ex+.022, .012, ez-.080)], .0036, 6, 's_poly'); g.cyl((ex+.022, .014, ez-.080), (ex+.022, -.012, ez-.078), .0085, n=8, mat='s_poly')
        pd = [at(f, .93, .006) for f in np.linspace(-34, 34, 9)*deg]; crew.band(g, pd, .034, .010, 's_tank', [(math.cos(f), math.sin(f), .2) for f in np.linspace(-34, 34, 9)*deg])
    d = np.array([ex-.103, 0, ez-1.697]); W = np.array([(.022, .094, 1.640), (.040, .083, 1.606), (.064, .066, 1.580), (.086, .036, 1.563), (.095, 0, 1.557)])+d
    fv = r['S'][np.unique(r['F'][np.isin(r['tag'], [i for i, t in enumerate(r['tags']) if str(t) in ('facelow', 'face')])])]; mid_ = np.array([ex-.055, 0, ez-.09])          # the strap lies on this face, whatever its shape
    def skin(p): v = p-mid_; u_ = v/np.linalg.norm(v); w_ = fv-mid_; a = w_@u_; b_ = np.linalg.norm(w_-a[:, None]*u_, axis=1); k = (b_ < .012) & (a > 0); return mid_+u_*((a[k].max() if k.any() else np.linalg.norm(v))+.0035)
    for s_ in (-1, 1):
        S_ = np.array([1, s_, 1]); W_ = np.array([skin(p*S_) for p in W[1:]]); a, b_ = np.array(at(s_*46*deg, .985, -.010)), np.array(at(s_*116*deg, .985, -.010)); out = lambda P: P-np.array([ex-.09, 0, 0])-np.array([0, 0, 1])*P[:, 2:3]+[0, 0, .001]
        for A_ in (a, b_): P_ = np.array([A_, lerp(A_, W_[0], .5)+[0, s_*.002, 0], W_[0]]); P_[1] = skin(P_[1]) if np.linalg.norm(P_[1]-mid_) < np.linalg.norm(skin(P_[1])-mid_) else P_[1]; crew.band(g, P_, .013, .0022, 's_strap', out(P_))
        crew.band(g, W_, .015, .0026, 's_strap', out(W_)); bx(g, W_[0][0]-.009, W_[0][0]+.009, *sorted((W_[0][1], W_[0][1]+s_*.006)), W_[0][2]-.010, W_[0][2]+.010, 's_poly', .002)
    wear(r, g, bone='head', dust=.10)

def equip(who, detail, kit, seed=0):
    """body, field uniform and everything that is sewn, buckled or strapped to it"""
    from meshkit import Geo; from army_kit import bx
    crew.library(); rnd = np.random.default_rng((int(who), int(seed) & 0xffff, sum(map(ord, kit)))); u = rnd.random(12); q = int(detail) if str(detail) in '012' else 0; tank = kit == 'tanker'; cl = 's_over' if tank else 's_camo'; gl = 's_glove2' if tank else ('s_glove', 's_glove2', 's_skin')[int(u[0] > .45)+int(u[0] > .78)]
    r = crew.dress(crew._LIB['out']['deck', str(who), str(detail)], ('trouser pocket jersey neck coat boot glove face facelow eyel eyer lash brow teeth belt'.split()+['kneepad']*(kit in ('rifle', 'radio', 'gunner')), dict(trouser=cl, camo=cl, khaki=cl, jersey=cl, rib=cl, coat='s_over' if tank else 's_vest', coatedge='s_web', strapblack='s_web', velcro='s_strap', zip='s_strap', black='s_poly', plastic='s_poly', softblack='s_pad', steelgear='s_gun', boot='s_boot', lace='s_lace', rubber='s_rub', glove=gl, glovepad=gl, skin='s_skin', gearblack='s_pad', gearolive='s_pouch', tape='s_strap')))
    if gl == 's_skin' and 'glovepad' in r['all']['names']: k = r['mat'] != [str(n) for n in r['all']['names']].index('glovepad'); r.update({n: r[n][k] for n in ('F', 'mat', 'uv', 'tag')})          # bare hands have no pads
    J = r['J']; pel, nk = J[0][2], J[IX['neck_01']][2]; zz = lambda t: pel+t*(nk-pel); no = {str(t): i for i, t in enumerate(r['tags'])}; part = lambda *t: np.unique(r['F'][np.isin(r['tag'], [no[k] for k in t])]); S = r['S'].astype(float); ci, li = part('coat', 'collar'), part('coat', 'belt', 'trouser', 'pocket'); deg = math.pi/180
    def cast(f, z, idx=ci, dz=.024, w=.030):
        """how far the clothes reach from the middle of the body in one direction -> distance, number of the point there"""
        P = S[idx]; d = np.array([math.cos(f), math.sin(f)]); v = P[:, :2]-[.005, 0]; a, b = v@d, np.abs(v@[-d[1], d[0]])
        for k in (1, 1.6, 2.6, 5): m = (np.abs(P[:, 2]-z) < dz*k) & (b < w*k) & (a > .03)
        for k in (5, 2.6, 1.6, 1): m_ = (np.abs(P[:, 2]-z) < dz*k) & (b < w*k) & (a > .03); m = m_ if m_.any() else m
        return float(a[m].max()), int(idx[m][a[m].argmax()])
    def hang(f, z, build, idx=ci, gap=.001, rx=0., ry=0., dust=.12):
        """puts a model on the clothes: x of the model points away from the body"""
        d, i = cast(f, z, idx); g = Geo()
        with g.at(p=(.005+(d+gap)*math.cos(f), (d+gap)*math.sin(f), z), rz=f, ry=ry, rx=rx): build(g)
        wear(r, g, at=i, dust=dust)
    if not tank:
        mid = {}
        for sd in (1, -1):          # plates in front and behind: stiff, slightly curved, rounded edges, rows of webbing
            z0, z1, w0 = (zz(.13), zz(.765), .275) if sd > 0 else (zz(.10), zz(.84), .285); Y, Z = (k.ravel() for k in np.meshgrid(np.linspace(-.115, .115, 7), np.linspace(z0+.02, z1-.02, 8))); sf = lambda y, z: sd*cast(0. if sd > 0 else math.pi, z, w=.02)[0]
            def surf(y, z): P = S[ci]; m = (np.abs(P[:, 1]-y) < .024) & (np.abs(P[:, 2]-z) < .026) & (sd*P[:, 0] > 0); return (sd*P[m, 0]).max() if m.any() else np.nan
            X = np.array([surf(y, z) for y, z in zip(Y, Z)]); ok = np.isfinite(X); zc = (z0+z1)/2; base = lambda y, z, zc=zc: np.stack([np.ones_like(y), y*y, z-zc, (z-zc)**2, y*y*(z-zc)], -1); c = np.linalg.lstsq(base(Y[ok], Z[ok]), X[ok], rcond=None)[0]; lift = float(np.quantile(X[ok]-base(Y[ok], Z[ok])@c, .90)); xs = lambda y, z, o=0., c=c, lift=lift, sd=sd, base=base: sd*(base(np.asarray(y, float), np.asarray(z, float))@c+lift+o); th = .027; g = Geo()
            U = np.array([-1, -.985, -.95, -.88, -.7, -.45, -.2, 0, .2, .45, .7, .88, .95, .985, 1]); W_ = lambda v: w0/2*(1-.30*np.clip((v-.50)/.50, 0, 1)-.10*np.clip((-.75-v)/.25, 0, 1)); G_ = [[(lambda y, z, o: (float(xs(y, z, o)), y, z))(a*W_(b), zc+b*(z1-z0)/2, -.006+(th+.006)*min(1, ((1-abs(a))/.10))**.45*min(1, ((1-abs(b))/.08))**.45) for a in U] for b in U]; n = len(U); g.add([p_ for q_ in G_ for p_ in q_], [(k*n+j, k*n+j+1, (k+1)*n+j+1, (k+1)*n+j) if sd > 0 else (k*n+j, (k+1)*n+j, (k+1)*n+j+1, k*n+j+1) for k in range(n-1) for j in range(n-1)], 's_vest')
            for z in np.arange(z0+.040, z1-.03, .0381 if q else .076): b = (z-zc)/(z1-z0)*2; hw = float(W_(b))-.016; y = np.linspace(-hw, hw, 41 if q else 13); o = th+.0012+.0024*np.abs(np.sin(math.pi*y/.0381)); g.loft([[(float(xs(a, z+dz, e if k else th-.002)), a, z+dz) for dz, k in ((-.0127, 0), (-.0122, 1), (.0122, 1), (.0127, 0))] for a, e in zip(y, o)], 's_web', False, False, False)
            def box(y, z, build, o=.001):
                x = float(xs(y, z, th+o)); t = math.atan2(-float(xs(y+.01, z)-xs(y-.01, z)), .02*1.)*sd; k = math.atan2(float(xs(y, z+.01)-xs(y, z-.01)), .02)*sd
                with g.at(p=(x, y, z), rz=(t if sd > 0 else math.pi+t), ry=k): build(g)
            if sd > 0:
                if kit != 'officer': [box(y, zz(.255), lambda g: pouch(g, .080, .128, .040, 's_pouch', u[1] > .55, 0 if u[1] > .55 else 2)) for y in (-.0865, 0, .0865)]
                else: [box(y, zz(.255), lambda g: pouch(g, .074, .120, .034)) for y in (-.0865, .0865)]
                box(.030*(1 if u[2] > .5 else -1), zz(.60), lambda g: (pouch(g, .125, .080, .020, 's_pouch', True, 0, 1), g.cyl((.012, .066, -.035), (.012, .066, .052), .0065, n=8, mat='s_poly'), g.cyl((.012, .066, .052), (.012, .066, .060), .0085, n=8, mat='s_gun')))
                if kit == 'officer':
                    def glass(g):
                        for y in (-.034, .034): g.cyl((.030, y, -.058), (.030, y, .010), .0245, .0225, 14, 's_poly'); g.cyl((.030, y, .010), (.030, y, .050), .0170, .0150, 12, 's_poly'); g.cyl((.030, y, .050), (.030, y, .060), .0185, n=12, mat='s_rub'); g.cyl((.030, y, -.0595), (.030, y, -.058), .021, n=12, mat='s_glass')
                        bx(g, .018, .042, -.034, .034, -.010, .008, 's_poly', .004); g.cyl((.030, 0, -.014), (.030, 0, .018), .009, n=10, mat='s_rub')
                    box(0, zz(.44), glass, .004)
            elif kit == 'radio':
                def set_(g):
                    bx(g, .004, .100, -.130, .130, -.175, .150, 's_radio', .010); bx(g, -.002, .108, -.136, .136, -.182, .085, 's_pouch', .016); [bx(g, .106, .113, y-.014, y+.014, -.18, .105, 's_web', .003) for y in (-.075, .075)]; [bx(g, .100, .1125, y-.016, y+.016, .070, .086, 's_poly', .003) for y in (-.075, .075)]
                    for y, x, rr in ((-.095, .030, .013), (-.060, .030, .010), (-.025, .030, .013), (-.095, .072, .008), (-.060, .072, .008)): g.cyl((x, y, .150), (x, y, .166), rr, rr*.88, 10, 's_poly')
                    bx(g, .020, .060, .005, .070, .148, .154, 's_glass', .002); g.tube([(.012, -.13, .13), (.012, -.13, .185), (.012, .13, .185), (.012, .13, .13)], .006, 6, 's_radio', False); g.cyl((.075, .100, .150), (.075, .100, .180), .012, .010, 10, 's_poly'); g.cyl((.075, .100, .180), (.075, .100, .235), .0065, n=8, mat='s_gun'); L = np.linspace(0, 1, 16); g.tube([(.075+.16*t**2.2, .100+.03*t**2, .235+1.02*t) for t in L], .0026, 5, 's_poly')
                box(0, zz(.50), set_)
            elif u[3] < .42 and kit == 'rifle': box(0, zz(.44), lambda g: (pouch(g, .250, .330, .105, 's_pouch', True, 0, 4), bx(g, .100, .128, -.095, .095, -.130, .010, 's_pouch', .012), g.cyl((.050, -.150, -.190), (.050, .150, -.190), .048, n=14, mat='s_vest'), [bx(g, .000, .102, y-.012, y+.012, -.241, -.139, 's_web', .010) for y in (-.09, .09)]))
            else: g.tube([(float(xs(y, z, th+o)), y, z) for y, z, o in ((-.055, z1-.035, 0), (-.050, z1-.012, .016), (0, z1-.004, .022), (.050, z1-.012, .016), (.055, z1-.035, 0))], .0065, 6, 's_web')
            mid[sd] = (xs, z1, th); d, i = cast(0. if sd > 0 else math.pi, zz(.52)); wear(r, g, at=i, dust=.12)
        g = Geo(); vi = part('coat'); P = S[vi]
        for s_ in (-1, 1):          # padded straps over the shoulders: narrow at the plates, further out on top
            y0, y1 = s_*.62*abs(J[IX['upperarm_l']][1]), s_*.076; (xf, zf, th), (xb, zb, _) = mid[1], mid[-1]; a, b = float(xf(y1, zf)), float(xb(y1, zb)); L = [(float(xf(y1, zf-.030, th+.002)), y1, zf-.030), (float(xf(y1, zf, .014)), y1, zf+.004)]
            for x in np.linspace(a-.030, b+.036, 8): y = y1+(y0-y1)*math.sin(math.pi*(a-x)/(a-b)); m = (np.abs(P[:, 1]-y) < .026) & (np.abs(P[:, 0]-x) < .018) & (P[:, 2] > zf); L += [(x, y, P[m, 2].max()+.004)] if m.any() else []
            L += [(float(xb(y1, zb, .014)), y1, zb+.004), (float(xb(y1, zb-.030, th+.002)), y1, zb-.030)]; L = crew.spline(np.array(L), 26); c = np.array([(a+b)/2, y0*.55, min(zf, zb)-.06]); crew.band(g, L, .050, .009, 's_vest', L-c); crew.band(g, L+unit(L-c)*.0100, .025, .0016, 's_web', L-c)
        wear(r, g, near=ci, dust=.15); tz = P[(np.abs(P[:, 1]-.108) < .02) & (np.abs(P[:, 0]) < .08), 2].max(); r['strap'] = np.array([float(mid[1][0](.07, zz(.70), .034)), float(mid[-1][0](.0, zz(.66), .036 if kit != 'radio' else .125)), tz, float(mid[-1][0](.08, zz(.84), .034))])
        hang(-74*deg, zz(.235), lambda g: pouch(g, .098, .125, .048)); hang(72*deg, zz(.225), lambda g: pouch(g, .084, .110, .040, 's_pouch', True))
        if kit != 'radio':
            def small(g): pouch(g, .066, .115, .036, 's_pouch', False); bx(g, .004, .032, -.028, .028, .02, .088, 's_poly', .005); g.cyl((.012, -.014, .088), (.012, -.014, .102), .0065, n=8, mat='s_poly'); g.cyl((.022, .012, .088), (.022, .012, .112), .0060, .0050, 8, 's_poly'); g.tube([(.022, .012, .112), (.020, .014, .22), (.012, .018, .36), (-.004, .024, .47)], .0030, 5, 's_poly'); g.tube([(.028, -.01, .075), (.05, -.05, .11), (.03, -.10, .12), (.005, -.13, .08)], .0024, 5, 's_poly', False)
            hang(122*deg, zz(.50), small)
    r.setdefault('strap', np.array([.19, -.18, S[ci][:, 2].max(), -.14])); zb = pel-.030
    def bottle(g): g.lathe([(0, -.092), (.030, -.092), (.041, -.082), (.043, -.02), (.043, .052), (.036, .074), (.018, .084)], 14, 's_pouch', c=(.040, 0, 0), sx=.80) if False else g.loft([[(.036+rr*.78*math.cos(TAU*i/14), rr*1.15*math.sin(TAU*i/14), z) for i in range(14)] for rr, z in ((.030, -.095), (.040, -.086), (.043, -.02), (.043, .050), (.036, .072), (.017, .084))], 's_pouch'); g.cyl((.036, 0, .082), (.036, 0, .108), .0155, .0145, 12, 's_poly'); bx(g, .066, .074, -.012, .012, -.06, .085, 's_web', .003); [bx(g, .000, .0715, -.0515, .0515, z-.010, z+.010, 's_web', .012) for z in (-.045, .030)]
    def aid(g): pouch(g, .125, .098, .058, 's_pouch', True, 0, 1)
    if not tank: hang(-132*deg, zb-.030, bottle, li); hang(140*deg, zb-.012, aid, li)
    if kit in ('officer', 'tanker', 'gunner'):
        def holster(g): g.loft([[(x0, -w, z), (x1, -w*.8, z), (x1, w*.8, z), (x0, w, z)] for x0, x1, w, z in ((.004, .020, .020, -.105), (.002, .030, .030, -.085), (.002, .036, .036, .020), (.004, .034, .030, .040))], 's_poly'); bx(g, .008, .030, -.050, -.016, .030, .105, 's_gun', .006); bx(g, .006, .032, -.030, .040, .034, .062, 's_gun', .004); bx(g, .034, .040, -.012, .012, -.03, .09, 's_web', .002)
        hang(-88*deg, pel-.215, holster, part('trouser', 'pocket'), dust=.15)
    if kit == 'officer': hang(92*deg, pel-.200, lambda g: (bx(g, 0, .020, -.105, .105, -.130, .120, 's_pouch', .007), bx(g, .018, .025, -.107, .107, .010, .124, 's_pouch', .005), bx(g, .024, .030, -.012, .012, -.020, .030, 's_web', .002), g.tube([(.010, -.10, .12), (.004, -.06, .22), (.004, .06, .22), (.010, .10, .12)], .005, 6, 's_web', False)), part('trouser', 'pocket'))
    helmet(r, q, rnd, tank)
    # dust and dirt where the ground was touched; printed on the skin points
    V = r['S']; t = r['tone']; k = np.isin(np.arange(len(V)), part('trouser', 'pocket', 'jersey', 'boot', *(['kneepad'] if kit in ('rifle', 'radio', 'gunner') else []))); a = u[4]*.5+.6; kn, el = [J[IX['calf_'+b]] for b in 'lr'], [J[IX['lowerarm_'+b]] for b in 'lr']; bump = lambda p, w: np.exp(-((V-p)**2).sum(1)/w**2); d = .70*ss(.40, .08, V[:, 2])+.85*sum(bump(p+[.05, 0, -.02], .095) for p in kn)+.75*sum(bump(p+[-.02, 0, -.02], .085) for p in el)+.35*np.exp(-((V[:, 2]-(pel-.10))/.09)**2)*(V[:, 0] < -.05); t[k, 1] = np.clip(d[k]*a, 0, 1.2); r['kit'], r['q'] = kit, q
    c = V-np.array([-.01, 0, .5*(J[IX['thigh_l']][2]+pel)-.13]); w = ss(.17, .08, np.sqrt((c*c*[.8, 1, 1]).sum(1))); w[np.setdiff1d(np.arange(len(V)), part('trouser'))] = 0; i = np.flatnonzero(w > .01); n = {a: set() for a in i.tolist()}          # between the legs the cloth is ironed after each pose, or it would cross itself in a wide stance
    for f in r['F'][np.isin(r['F'], i).any(1)].tolist(): [n[a].update(f) for a in f if a in n]
    n = [sorted(n[a]-{a}) or [a] for a in i.tolist()]; r['iron'] = i, np.array([(q*8)[:8] if len(q) < 8 else q[:8] for q in n], np.int64).reshape(-1, 8), w[i, None]; return r

# ------------------------------------------------------------------ one soldier in Blender
class Soldier:
    """body, clothes and gear as one object. at(): a clip on its own; put(): a moment of a time line. Object location = first place in the world, points of the mesh are relative to it"""
    def __init__(s, name, kit='rifle', seed=0, detail=1, who=None, coll=None):
        from meshkit import Geo
        clothes(); assert kit in CARRY, kit; s.name, s.kit, s.seed = name, kit, seed; R_ = np.random.default_rng((seed & 0xffff, 77)); s.who = int(R_.choice([0, 1, 2, 3, 4, 5, 6, 7], p=[.16, .16, .15, .08, .16, .07, .07, .15])) if who is None else who; s.body = b = equip(s.who, detail, kit, seed); s.J = b['J']; s.n = len(b['V']); s.acts = {}; f = dict(b); s.rifle = s.sling = s.phone = None; s.wind = np.array([-1., .25, 0])
        if CARRY[kit][0]: g = rifle(b['q']); s.rifle = np.array(g.v, float); wear(f, g, bone='root' if 'root' in IX else 'pelvis', dust=.10); s.ns = {2: 40, 1: 28, 0: 14}[b['q']]; g = Geo(); g.add([(k*.04, y, z) for k in range(s.ns) for y, z in ((-.014, 0), (.014, 0), (.014, .002), (-.014, .002))], [(4*k+a, 4*k+a+4, 4*k+b+4, 4*k+b) for k in range(s.ns-1) for a, b in ((0, 1), (2, 3))], 's_strap'); wear(f, g, bone='pelvis')
        if kit == 'radio': g = handset(); s.phone = np.array(g.v, float); wear(f, g, bone='pelvis'); g = Geo(); g.loft([[(k*.02, .004*math.cos(TAU*i/4), .004*math.sin(TAU*i/4)) for i in range(4)] for k in range(44)], 's_poly', False, False); wear(f, g, bone='pelvis')
        s.faces = len(f['F']); s.points = len(f['V']); s.me = crew.to_mesh(name, f); s.me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); s.ob = bpy.data.objects.new(name, s.me); (coll or bpy.context.scene.collection).objects.link(s.ob); s.ob.color = (.2, .2, .2, float(R_.uniform(.15, .85)))
    def shape(s, e, u, heading=0.):
        """all points at second u of a time line, seen from its first place"""
        X, f, sd, h, z, gun = e.at(u); R, P = crew.fk(X, s.J); R, P = R[0], P[0]; H = heading+h; v = np.asarray(crew.deform(s.body, R, P, u+s.seed*3.7, tuple(Rz(-H)@s.wind), .55, s.seed), float); out = [v]; i, n, w = s.body['iron']
        for _ in range(12): v[i] += .75*w*(v[n].mean(1)-v[i])
        if s.rifle is not None: o, G = gun; out += [s.rifle@G.T+o, s.strap(R, P, o, G)]
        if s.phone is not None: out += s.call(e, u, R, P)
        out = np.concatenate(out)
        if P[0][2] < .5: out[:, 2] = np.maximum(out[:, 2], .002)          # who lies down squeezes the pouches flat
        return out@Rz(h).T+[f, sd, z]
    def strap(s, R, P, o, G):
        """sling: front ring, chest, left shoulder, back, right side, ring at the stock"""
        T, B, J3 = R[3], P[3], s.J[3]; xf, xb, zt, xt = s.body['strap']; W = lambda *p: B+T@(np.array(p)-J3); z = lambda t: s.J[0][2]+t*(s.J[IX['neck_01']][2]-s.J[0][2]); a, b = o+G@np.array([.363, .018, -.006]), o+G@np.array([-.269, 0, -.090]); K = np.array([a, lerp(a, W(xf, .10, z(.62)), .55), W(xf-.005, .105, z(.76)), W(.045, .112, zt+.006), W(.0, .114, zt+.019), W(-.055, .106, zt+.008), W(xt, .080, z(.845)), W((xt+xb)/2-.004, .040, z(.74)), W(xb+.03, -.10, z(.48)), W(-.03, -.232, z(.36)), lerp(b, W(.03, -.235, z(.34)), .45), b])
        C = crew.spline(K, s.ns); C[:, 2] = np.maximum(C[:, 2], .008); t = unit(np.gradient(C, axis=0)); N = C-(B+(((C-B)@T[:, 2])[:, None])*T[:, 2]); N = unit(N-t*(N*t).sum(1, keepdims=True)); S = np.cross(t, N)*.0115; return np.stack([C-S, C+S, C+S+N*.002, C-S+N*.002], 1).reshape(-1, 3)
    def call(s, e, u, R, P):
        """handset of the radio: hangs on the left strap, or lies in the left hand at the ear; its cord goes to the set on the back"""
        w = max([0.]+[float(ss(a-.05, a+.12, u)*(1-ss(b, b+.25, u))) for S, a, b, f, _ in e.grips if S == 'L' and getattr(f, 'phone', 0)]); T, B, J3 = R[3], P[3], s.J[3]; xf, xb, zt, xt = s.body['strap']; W = lambda *p: B+T@(np.array(p)-J3); z = lambda t: s.J[0][2]+t*(s.J[IX['neck_01']][2]-s.J[0][2]); H, Q = R[IX['head']], P[IX['head']]
        o0, G0 = W(xf+.012, .098, z(.66)), T@Rz(.3)@Ry(.12); o1, G1 = Q+H@np.array([.040, .110, -.022]), H@Rx(-.10)@Ry(-.42)@Rz(math.pi/2-.15)@Rz(0.); o, G = lerp(o0, o1, w), slerp(G0, G1, w); a, b = o+G@np.array([0, 0, -.115]), W(xb-.02+.05, .10, z(.86)); m = lerp(a, W(.05, .20, z(.50)), .6); C = crew.spline(np.array([a, a+G@np.array([0, 0, -.05]), m, W(-.06, .205, z(.62)), b]), 44); t = unit(np.gradient(C, axis=0)); A = unit(np.cross(t, [.3, .2, 1.])); D = np.cross(t, A); k = np.arange(44)*2.4; C = C+(A*np.cos(k)[:, None]+D*np.sin(k)[:, None])*.007; C[:, 2] = np.maximum(C[:, 2], .008); return [s.phone@G.T+o, np.stack([C+(A*math.cos(TAU*i/4)+D*math.sin(TAU*i/4))*.0036 for i in range(4)], 1).reshape(-1, 3)]
    def put(s, e, u, place, heading=0., k=1., dt=1/960.):
        """the moment u of the time line e that starts at place; velocity = metres a second times k"""
        Z = Rz(heading).T; a = s.shape(e, u, heading)@Z; b = s.shape(e, u+dt, heading)@Z if u+dt <= e.t and u >= 0 else a; s.ob.location = [float(q) for q in place]; s.me.vertices.foreach_set('co', a.astype(F32).ravel()); s.me.attributes['velocity'].data.foreach_set('vector', ((b-a)/dt*k).astype(F32).ravel()); s.me.update(); return s.ob
    def at(s, clip, t, place=(0, 0, 0), heading=0., k=1., dt=1/960., **opt):
        """second t of one clip on its own; clips that lead somewhere (run, walk, slide, climb) start at place and go straight on in the direction of heading"""
        key = clip, repr(sorted(opt.items()))
        if key not in s.acts: s.acts[key] = line(CLIPS[clip][1] if clip in MOVES else [(0, 0, 0, 0, clip, 0., opt)], s.J, s.seed, s.kit, last=CLIPS[clip][0])[0]
        return s.put(s.acts[key], t, place, heading, k, dt)
CLIPS = {**{n: (T, None) for n, (f, p, T) in ACTS.items()}, 'run': (4.6, [(0, 0, 0, 0, 'run'), (4., 14, 0, 0, 'ready')]), 'walk': (6., [(0, 0, 0, 0, 'walk'), (5.5, 6.6, 0, 0, 'guard')]), 'slide': (6., [(0, 0, 0, 0, 'run'), (1.9, 6.5, 0, 0, 'slide'), (3.6, 12.5, 0, 0, 'cover')]), 'climb': (4.5, [(0, 0, 0, 0, 'climb'), (3.6, 1.9, 0, 1.14, 'guard')])}
def handset():
    from meshkit import Geo; from army_kit import bx; g = Geo(); g.loft([[(x+rr*.8*math.cos(TAU*i/10), rr*math.sin(TAU*i/10), z) for i in range(10)] for x, rr, z in ((.004, .012, -.112), (.004, .020, -.106), (.006, .021, -.076), (0, .0145, -.060), (-.004, .0140, 0), (0, .0145, .060), (.006, .021, .072), (.004, .020, .100), (.004, .012, .106))], 's_poly'); g.cyl((.018, 0, .088), (.026, 0, .088), .0165, n=12, mat='s_rub'); g.cyl((.018, 0, -.090), (.026, 0, -.090), .0150, n=12, mat='s_rub'); bx(g, -.018, -.010, -.008, .008, -.02, .03, 's_rub', .002); return g
class Troop:
    """men: list of dicts(name, kit, seed, detail, way = [(t, x, y, z, clip, heading or None[, options])]). shocks: blasts as (time, (x, y, z), strength); everybody ducks when the sound arrives"""
    def __init__(s, men, shocks=(), coll=None):
        s.men = []
        for m in men:
            q = Soldier(m['name'], m.get('kit', 'rifle'), m.get('seed', 0), m.get('detail', 1), m.get('who'), coll); w = list(m['way']); w = [(w[0][0]-4., *w[0][1:4], 'ready', w[0][5] if len(w[0]) > 5 and w[0][5] is not None else math.atan2(w[1][2]-w[0][2], w[1][1]-w[0][1]))]+w if w[0][4] in MOVES else w; far = lambda t, p: math.dist(p, next((v[1:4] for v in reversed(w) if v[0] <= t), w[0][1:4])); hit = [(t+far(t, p)/343., min(1.3, k*45/(far(t, p)+20))) for t, p, k in shocks]
            e, P0, h0, t0 = line(w, q.J, q.seed, q.kit, hit, last=m.get('last', 25.)); s.men.append((q, e, P0, h0, t0)); e.vmax > 6.2 and print('%s runs at %.1f m/s: give more time (metres/4.6 + 1.1 s)' % (m['name'], e.vmax))
    def at(s, t, dt=1/960., k=1.):
        """everybody at world second t"""
        for q, e, P0, h0, t0 in s.men: q.put(e, min(max(t-t0, 0.), e.t), P0, h0, k, dt)

def sheet_ways():
    """ways of the self-check: straight, round corners, short hops, up a slope and up steps, with every ending"""
    return dict(straight=[(0, 0, 0, 0, 'guard', 0.), (1., 0, 0, 0, 'run'), (5.2, 14, 0, 0, 'aim', .3), (8., 14, 0, 0, 'cover')], corners=[(0, 0, 0, 0, 'run'), (2.3, 7, 0, 0, 'run'), (4.4, 9, 8, .4, 'run'), (7., 2, 12, .4, 'radio', 2.), (10., 2, 12, .4, 'peek', 2.)], hop=[(0, 0, 0, 0, 'kneel', 0.), (1.5, 0, 0, 0, 'run'), (3.4, 3.2, 1., 0, 'kneel', 0.), (6., 3.2, 1., 0, 'shout')], slide=[(0, 0, 0, 0, 'run'), (2., 7, 0, 0, 'slide'), (4.2, 13, 4, 0, 'cover'), (7., 13, 4, 0, 'aim')], back=[(0, 0, 0, 0, 'guard', 2.6), (1.2, 0, 0, 0, 'run'), (4.2, 8, 0, 0, 'guard', 0.)], climb=[(0, 0, 0, 0, 'walk'), (3., 3.6, 0, 0, 'climb'), (6., 5.2, 0, .95, 'guard')], gun=[(0, 0, 0, 0, 'run'), (3.2, 9, 0, 0, 'gunner', 1.), (8., 9, 0, 0, 'gunner', 1.)], down=[(0, 0, 0, 0, 'run'), (3., 8, 0, 0, 'prone')])
def walked(name, J=None, fps=24.):
    """one way of the check -> seconds, speed of the boots that bear weight, hardest jolt of hips and head, lowest point, distance of grip and palm"""
    np.seterr(all='ignore'); J = crew.human_J() if J is None else J; e, P0, h0, t0 = line(sheet_ways()[name], J, 3, 'gunner' if name in ('gun', 'down') else 'rifle', [(8.2, 1.)], last=3.); d = 1/120.; B = crew.bones(J)['sole']; pts = [np.array([o for _, o in B[b]]) for b in 'lr']; bn = [[k for k, _ in B[b]] for b in 'lr']; gnd = np.unique(np.round([0., *[z for _, z in e.base], *e.ground], 4)); out = []; loose = [(a, b) for a, b, f, fast in e.own if not fast]
    def one(u): X, f, s, h, z, g = e.at(u); R, P = crew.fk(X, J); R, P = R[0], P[0]; Q = Rz(h); W = lambda v: v@Q.T+[f, s, z]; return [W(P[bn[i]]+np.einsum('nij,nj->ni', R[bn[i]], pts[i])) for i in (0, 1)], W(P[0]), W(P[IX['head']]), R, P, g
    for u in np.arange(d, e.t-d-.01, 1/fps):
        A, B_, C = one(u-d), one(u), one(u+d); slip = 0.
        for i in (0, 1):
            z = B_[0][i][:, 2]; k = z < z.min()+.004; still = np.abs(gnd-z.min()).min() < .0012 and abs(C[0][i][:, 2].min()-A[0][i][:, 2].min()) < .0008
            if still and not any(a-.05 < u < b+.05 for a, b in loose): slip = max(slip, min((np.linalg.norm(p_[0][i]-q_[0][i], axis=1)/d)[k].min() for p_, q_ in ((C, B_), (B_, A))))
        o = B_[5]; out.append((u, slip, *[np.linalg.norm(C[j]-2*B_[j]+A[j])/d/d for j in (1, 2)], min(q[:, 2].min() for q in B_[0])-gnd.min(), 0. if o is None else np.linalg.norm(o[0]+o[1]@GRIP-(B_[4][IX['hand_r']]*.35+B_[4][IX['middle_01_r']]*.65))))
    return name, e.t, np.array(out)
def check():
    """boots that bear weight stand still, nothing jumps, hands keep hold of the rifle"""
    from multiprocessing import Pool
    bad = 0
    with Pool(4) as pool:
        for name, T, o in pool.imap(walked, sheet_ways()): m = o.max(0); w = o[o.argmax(0), 0]; ok = m[1] < .15 and m[2] < 60 and m[3] < 65 and o[:, 4].min() > -.03; bad += not ok; print('%-9s %5.2f s  boot that stands %.3f m/s (%.2f)   hips %3.0f (%.2f)  head %3.0f m/s2 (%.2f)   lowest %.3f (%.2f)   grip to palm %.3f (%.2f) %s' % (name, T, m[1], w[1], m[2], w[2], m[3], w[3], o[:, 4].min(), o[o[:, 4].argmin(), 0], m[5], w[5], '' if ok else '  <--'))
    return bad
if __name__ == '__main__' and not bpy: np.seterr(all='ignore'); sys.exit(check())
