"""Flight-deck crew and pilots. Body, face, hands and joint weights come from the CC0 MakeHuman base mesh; uniforms and gear are cut, sewn and draped here.
Folds are simulated once per garment in some twenty poses (--build) and blended at run time by the bend of each limb, so whole crews can be animated in plain numpy without Blender.
Skeleton: the common 53-bone game layout. x = facing, y = left, z = up."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, font          # HERE: the project folder
import math, os, sys, json, gzip, struct, tempfile, time
import numpy as np

try: import bpy, bmesh; from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree; from meshkit import Geo, circle
except ImportError: bpy = None
TAU, F32, HERE = math.tau, np.float32, HERE; rad = math.radians
MH = bpy.utils.user_resource('EXTENSIONS', path='user_default/mpfb/data')+'/' if bpy else ''          # the free add-on MPFB, only for --build and --drape
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def noise(p, seed=0):
    """vectorised 3D value noise, -1..1"""
    i = np.floor(p).astype(np.int64); f = p-i; f = f*f*(3-2*f); out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); q = i+o; h = (q[:, 0]*374761393+q[:, 1]*668265263+q[:, 2]*2147483647+seed*1274126177) & 0xffffffff
        h = ((h ^ (h >> 13))*1274126177) & 0xffffffff; w = np.where(o, f, 1-f).prod(1); out = out+w*((h ^ (h >> 16)) & 0xffff)/32767.5
    return out-1

# ------------------------------------------------------------------ skeleton
FING = ('thumb', 'index', 'middle', 'ring', 'pinky'); PAR = {'pelvis': None, 'spine_01': 'pelvis', 'spine_02': 'spine_01', 'spine_03': 'spine_02', 'neck_01': 'spine_03', 'head': 'neck_01'}
for s in 'lr':
    PAR.update({'clavicle_'+s: 'spine_03', 'upperarm_'+s: 'clavicle_'+s, 'lowerarm_'+s: 'upperarm_'+s, 'hand_'+s: 'lowerarm_'+s, 'thigh_'+s: 'pelvis', 'calf_'+s: 'thigh_'+s, 'foot_'+s: 'calf_'+s, 'ball_'+s: 'foot_'+s})
    for f in FING: PAR.update({'%s_01_%s' % (f, s): 'hand_'+s, '%s_02_%s' % (f, s): '%s_01_%s' % (f, s), '%s_03_%s' % (f, s): '%s_02_%s' % (f, s)})
BONES = list(PAR); NB = len(BONES); IX = {b: i for i, b in enumerate(BONES)}; DIRB = {'ua': 'upperarm', 'fa': 'lowerarm', 'ha': 'hand', 'th': 'thigh', 'sh': 'calf', 'ft': 'foot'}; NEXT = {'upperarm': 'lowerarm', 'lowerarm': 'hand', 'hand': 'middle_01', 'thigh': 'calf', 'calf': 'foot', 'foot': 'ball'}
TIPS = np.array([[[IX['%s_0%d_%s' % (f, k, s)] for k in (1, 2, 3)] for f in FING] for s in 'lr'])

# ------------------------------------------------------------------ poses: limb directions in the body frame, trunk turns, hand shapes
MIR = lambda d: (d[0], -d[1], d[2]) if len(d) == 3 else d
def both(**k): return {b+s: (v if s == 'L' else MIR(v)) for b, v in k.items() for s in 'LR'}
HAND = {'relax': (8, 14, 12, 16, 26, 14, 24, 32, 16, 30, 36, 18, 34, 38, 18), 'fist': (22, 34, 42, 70, 92, 55, 74, 94, 55, 76, 94, 55, 76, 92, 52), 'point': (24, 34, 40, 2, 5, 4, 72, 92, 55, 75, 94, 55, 76, 92, 52), 'flat': (2, 4, 4, 2, 5, 4, 2, 5, 4, 3, 6, 5, 6, 8, 6), 'grip': (14, 22, 20, 44, 58, 34, 46, 60, 36, 48, 62, 36, 50, 62, 34), 'thumb': (-22, -8, -4, 72, 92, 55, 75, 94, 55, 76, 94, 55, 76, 92, 52), 'two': (24, 36, 40, 2, 5, 4, 2, 6, 4, 74, 94, 55, 76, 92, 52),
        'open': (-8, 4, 6, 4, 10, 6, 6, 12, 7, 9, 14, 8, 13, 17, 9), 'cup': (6, 18, 14, 24, 34, 20, 26, 36, 22, 28, 38, 22, 30, 38, 22), 'hook': (10, 18, 16, 34, 74, 40, 36, 76, 42, 38, 78, 42, 40, 78, 40), 'loose': (12, 20, 16, 26, 38, 22, 34, 44, 24, 40, 50, 26, 44, 52, 26)}
REST = {**both(ua=(-.06, .20, -.97), fa=(.20, .05, -.97), ha=(.18, -.04, -.98), th=(.02, .045, -1), sh=(-.04, .015, -1), ft=(.8805, .1553, -.4478)), 'pelvisE': (0, 0, 0), 'chestE': (0, 0, 0), 'headE': (0, 0, 0), 'lift': 0., 'twL': 0., 'twR': 0., 'hL': HAND['relax'], 'hR': HAND['relax'],
        'clL': (0, 0), 'clR': (0, 0), 'spL': 0., 'spR': 0., 'face': (0, 0, 0, 0, 0, 0)}          # new: shoulder blades (up, forward), finger spread, face (gaze left, gaze up, lids shut, mouth open, smile, brows up)
POSE = {
 'stand': {'thR': (.03, -.09, -1), 'shR': (-.07, -.02, -1), 'pelvisE': (.03, 0, -.04), 'chestE': (-.04, .02, .05), 'headE': (.03, .06, .25)},
 'hips': {'uaL': (-.30, .72, -.62), 'faL': (.42, -.62, -.66), 'haL': (.6, -.55, -.5), 'uaR': (-.34, -.66, -.66), 'faR': (.44, .56, -.70), 'haR': (.6, .55, -.5), 'hL': 'grip', 'hR': 'grip', 'thL': (.03, .15, -1), 'thR': (.01, -.10, -1), 'pelvisE': (.05, 0, .03), 'chestE': (-.05, .03, -.04), 'headE': (0, .05, -.3)},
 'arms_crossed': {'uaL': (.30, .36, -.88), 'faL': (.66, -.74, .02), 'uaR': (.34, -.36, -.87), 'faR': (.64, .74, .12), 'haL': (.45, -.88, .05), 'haR': (.35, .92, .1), 'hL': 'grip', 'hR': 'flat', 'thL': (.03, .13, -1), 'thR': (.01, -.09, -1), 'pelvisE': (.04, 0, 0), 'chestE': (-.03, .05, .03), 'headE': (0, .08, .35)},
 'ahead_a': {**both(ua=(.30, .82, .22), fa=(.40, .12, .92), ha=(.15, -.05, 1)), 'hL': 'flat', 'hR': 'flat', 'thL': (.05, .16, -1), 'thR': (.02, -.16, -1), 'headE': (0, -.04, 0)},
 'ahead_b': {**both(ua=(.42, .78, .12), fa=(.62, -.36, .70), ha=(-.35, -.55, .75)), 'hL': 'flat', 'hR': 'flat', 'thL': (.05, .16, -1), 'thR': (.02, -.16, -1), 'headE': (0, -.04, 0)},
 'point': {'uaL': (.30, .94, .12), 'faL': (.34, .94, .10), 'haL': (.35, .93, .05), 'hL': 'point', 'uaR': (.3, -.7, .50), 'faR': (.12, .05, 1), 'haR': (0, .1, 1), 'hR': 'flat', 'thL': (.06, .18, -1), 'thR': (-.02, -.15, -1), 'chestE': (.02, .03, .12), 'headE': (0, 0, .5)},
 'hold': {**both(ua=(.15, .55, .82), fa=(.10, -.28, .95), ha=(.1, -.2, 1)), 'hL': 'fist', 'hR': 'fist', 'thL': (.04, .15, -1), 'thR': (.02, -.15, -1), 'headE': (0, -.12, 0)},
 'launch': {'chestE': (0.04, 0.22, -0.1), 'pelvisE': (0, 0.2, 0), 'headE': (0, -0.34, 0), 'uaR': (0.983, -0.172, 0.061), 'faR': (0.996, -0.02, 0.091), 'haR': (0.995, 0, 0.1), 'hR': 'two', 'uaL': (0.34, 0.26, -0.88), 'faL': (0.8, -0.1, -0.56), 'haL': (0.9, -0.1, -0.35), 'hL': 'grip', 'thL': (0.972, 0.171, -0.161), 'shL': (-0.221, 0.02, -0.975), 'thR': (-0.722, -0.12, -0.682), 'shR': (-0.975, -0.02, -0.22), 'ftR': (0.3, -0.04, -0.95)},
 'touch': {'chestE': (0.05, 0.74, -0.16), 'pelvisE': (0, 0.82, 0), 'headE': (0, -0.95, 0), 'uaR': (0.227, 0.152, -0.962), 'faR': (0.24, 0.274, -0.931), 'haR': (0.799, 0.05, -0.599), 'hR': 'flat', 'uaL': (0.3, 0.3, -0.88), 'faL': (0.62, -0.1, -0.75), 'haL': (0.8, -0.1, -0.5), 'hL': 'grip', 'thL': (0.985, 0.17, 0.02), 'shL': (-0.22, 0.02, -0.975), 'thR': (-0.83, -0.12, -0.545), 'shR': (-0.985, -0.02, -0.17), 'ftR': (0.3, -0.04, -0.95)},
 'kneel': {'chestE': (0, .40, .08), 'pelvisE': (0, .10, 0), 'headE': (0, .02, 0), 'uaL': (.62, .20, -.72), 'faL': (.90, -.10, -.10), 'uaR': (.66, -.16, -.70), 'faR': (.92, .12, .08), 'hL': 'grip', 'hR': 'fist', 'thL': (.96, .20, .089), 'shL': (-.06, .02, -1), 'thR': (.02, -.10, -1), 'shR': (-1, -.02, .279), 'ftR': (-.259, -.03, -.966)},
 'crouch': {'chestE': (0, .70, 0), 'pelvisE': (0, .35, 0), 'headE': (0, -.55, 0), 'uaL': (.55, .30, -.75), 'faL': (.75, -.2, -.45), 'uaR': (.55, -.30, -.75), 'faR': (.75, .2, -.45), 'hL': 'grip', 'hR': 'grip', 'thL': (.72, .22, -.62), 'shL': (-.55, .02, -.83), 'thR': (.60, -.22, -.70), 'shR': (-.62, -.02, -.78)},
 'salute': {'uaR': (.44, -.90, -.04), 'faR': (.15, .68, .72), 'haR': (-.10, .74, .66), 'twR': .4, 'clR': (.02, .02), 'hR': 'flat', 'chestE': (0, -.02, 0), 'headE': (0, -.03, 0)},
 'thumbsup': {'uaR': (.55, -.50, .55), 'faR': (.30, .10, .95), 'haR': (.2, .1, .97), 'hR': 'thumb', 'headE': (0, -.05, 0)},
 'carry': {'uaL': (.30, .50, -.60), 'faL': (.45, -.35, .82), 'haL': (.0, -.6, .8), 'hL': 'grip', 'hR': 'grip', 'uaR': (.05, -.25, -1), 'faR': (.45, -.05, -.85), 'chestE': (.06, .06, .05)},
 'push': {'pelvisE': (0, .35, 0), 'chestE': (0, .20, 0), 'headE': (0, -.40, 0), **both(ua=(.80, .12, -.45), fa=(.95, -.05, .1), ha=(.6, 0, .8)), 'hL': 'grip', 'hR': 'grip', 'thL': (.45, .06, -.88), 'shL': (-.30, 0, -.95), 'thR': (-.45, -.06, -.88), 'shR': (-.62, 0, -.78), 'ftR': (.55, 0, -.83)},
 'sit': {'thL': (.96, .16, -.16), 'shL': (.15, 0, -1), 'thR': (.96, -.16, -.16), 'shR': (.15, 0, -1), 'chestE': (0, -.10, 0), **both(ua=(.42, .16, -.88), fa=(.93, -.10, .10), ha=(.96, -.08, .05)), 'hL': 'grip', 'hR': 'grip'},
}
KEYS = [b+s for b in DIRB for s in 'LR']+['pelvisE', 'chestE', 'headE', 'lift', 'twL', 'twR', 'hL', 'hR', 'clL', 'clR', 'spL', 'spR', 'face']; SIZE = {**{k: 3 for k in KEYS}, 'lift': 1, 'twL': 1, 'twR': 1, 'hL': 15, 'hR': 15, 'clL': 2, 'clR': 2, 'spL': 1, 'spR': 1, 'face': 6}; OFF = dict(zip(KEYS, np.cumsum([0]+[SIZE[k] for k in KEYS])[:-1])); NP = sum(SIZE.values())
AT = {k: slice(OFF[k], OFF[k]+SIZE[k]) for k in KEYS}
def vec(P):
    """a pose dictionary as one flat vector, so that poses can be blended, delayed and layered with plain arithmetic"""
    out = np.empty(NP)
    for k in KEYS: v = P.get(k, REST[k]); v = HAND[v] if isinstance(v, str) else v; v = np.atleast_1d(np.asarray(v, float)); out[AT[k]] = v/np.linalg.norm(v) if k[:-1] in DIRB else v
    return out
get = lambda X, k: X[..., AT[k]]

def rot(ax, a):
    """axis-angle to matrices, batched"""
    ax = np.broadcast_to(ax, np.shape(a)+(3,)); c, s = np.cos(a)[..., None, None], np.sin(a)[..., None, None]; K = np.zeros(ax.shape[:-1]+(3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -ax[..., 2], ax[..., 1], ax[..., 2], -ax[..., 0], -ax[..., 1], ax[..., 0]; return np.eye(3)+s*K+(1-c)*(K@K)
def turn(a, b):
    """shortest rotation taking unit vectors a to b"""
    v = np.cross(a, b); c = (a*b).sum(-1)[..., None, None]; K = np.zeros(v.shape[:-1]+(3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]; return np.eye(3)+K+(K@K)/np.maximum(1+c, 1e-3)
def euler(e):
    """turn about x, then y, then z"""
    (a, b, c), (A, B, C) = np.moveaxis(np.cos(e), -1, 0), np.moveaxis(np.sin(e), -1, 0); return np.moveaxis(np.array([[c*b, c*B*A-C*a, c*B*a+C*A], [C*b, C*B*A+c*a, C*B*a-c*A], [-B, b*A, b*a]]), (0, 1), (-2, -1))
def frame(x, y):
    """right-handed axes with the first along x and the second as near to y as it gets"""
    y = unit(y-x*(x*y).sum(-1, keepdims=True)); return np.stack([x, y, np.cross(x, y)], -1)
mv = lambda A, v: (A@np.asarray(v, float)[..., None])[..., 0]
_REST = {}
def bones(J):
    """what fk needs to know about a skeleton at rest, worked out once"""
    k = J.tobytes()
    if k not in _REST:
        j = lambda b: J[IX[b]]; r = dict(D={b+'_'+s: unit(j(NEXT[b]+'_'+s)-j(b+'_'+s)) for b in NEXT for s in 'lr'}, H={}, sole={}, A=np.empty((2, 5, 3))); Y = np.array([0, 1., 0])
        for q, s in enumerate('lr'):
            sg = 1-2*q; D = r['D']; u, f = D['upperarm_'+s], D['lowerarm_'+s]; r['H']['arm'+s] = unit(np.cross(u, f)); u = D['thigh_'+s]; r['H']['leg'+s] = unit(Y-u*u[1]); fw = unit((j('ball_'+s)-j('foot_'+s))*[1, 1, 0]); r['H']['fw'+s] = fw; r['sole'][s] = [(IX[b], J[IX[b]]*[1, 1, 0]+fw*o-J[IX[b]]) for b, o in (('foot_'+s, -.075), ('foot_'+s, .09), ('ball_'+s, 0.), ('ball_'+s, .075))]
            a = unit(j('index_01_'+s)-j('pinky_01_'+s)); d = D['hand_'+s]; pn = unit(np.cross(d, a))*sg; r['H']['palm'+s] = pn; fd = unit(j('thumb_03_'+s)-j('thumb_01_'+s)); r['A'][q] = unit(np.cross(d, pn)); r['A'][q, 0] = unit(np.cross(fd, unit(pn*.75-a*.65)))
        r['len'] = {n: float(np.linalg.norm(j(b)-j(a))) for n, a, b in (('ua', 'upperarm_l', 'lowerarm_l'), ('fa', 'lowerarm_l', 'hand_l'), ('th', 'thigh_l', 'calf_l'), ('sh', 'calf_l', 'foot_l'))}; _REST[k] = r
    return _REST[k]

def trunk(X, J, R, P):
    """pelvis, spine, head and shoulder girdle of fk"""
    b = bones(J); go = lambda i, p: P[:, p]+mv(R[:, p], J[i]-J[p]); P[:, 0] = J[0]; R[:, 0] = euler(get(X, 'pelvisE'))
    for i, (k, w) in enumerate((('chestE', .30), ('chestE', .35), ('chestE', .35), ('headE', .40), ('headE', .60)), 1): P[:, i] = go(i, i-1); R[:, i] = R[:, i-1]@euler(get(X, k)*w)
    for s, sg in (('l', 1), ('r', -1)):                                    # shoulder blade follows an arm that is raised or reaches forward
        i, S = IX['clavicle_'+s], s.upper(); P[:, i] = go(i, 3); u = mv(R[:, 3].transpose(0, 2, 1), get(X, 'ua'+S)); c = get(X, 'cl'+S); up = np.clip(u[:, 2]+.55, 0, 1.45)*.30+c[:, 0]; fw = .20*np.clip(u[:, 0], -.6, 1)+.10*np.clip(-sg*u[:, 1], 0, 1)+c[:, 1]; R[:, i] = R[:, 3]@euler(np.stack([sg*up, 0*up, -sg*fw], -1)); P[:, i+1] = go(i+1, i)
def fk(X, J):
    """pose vectors (n, NP) -> bone rotations (n, bones+2, 3, 3) and joint positions; feet or knees rest on z = 0. The two extra rows carry the gaze and the face to deform()"""
    X = np.atleast_2d(X); n = len(X); R = np.empty((n, NB+2, 3, 3)); P = np.zeros((n, NB+2, 3)); b = bones(J); D, H = b['D'], b['H']; trunk(X, J, R, P); toes = []; go = lambda i, p: P[:, p]+mv(R[:, p], J[i]-J[p])
    def hinge(r, u, u0, h0, f, straight, lo, hi):
        """turn a limb about its own axis until its joint bends the way the next bone points"""
        r = turn(mv(r, u0), u)@r; c = np.cross(u, f); m = np.linalg.norm(c, axis=-1); w = ss(lo, hi, m); hc = mv(r, h0)
        if straight is not None: a, k = straight; a = a-u*(a*u).sum(-1, keepdims=True); hc = unit(hc*(1-k)+unit(a)*k)
        h = mv(r, h0); g = unit(c)*w[:, None]+hc*(1-w)[:, None]; g = g-u*(g*u).sum(-1, keepdims=True); return rot(u, np.arctan2((np.cross(h, g)*u).sum(-1), (h*g).sum(-1)))@r
    for q, s in enumerate('lr'):
        S, sg = s.upper(), 1-2*q; a, f, h = (IX[k+s] for k in ('upperarm_', 'lowerarm_', 'hand_')); u, v, w = (get(X, k+S) for k in ('ua', 'fa', 'ha')); u, v, w = unit(u), unit(v), unit(w); tw = get(X, 'tw'+S)[:, 0]
        R[:, a] = hinge(R[:, a-1], u, D['upperarm_'+s], H['arm'+s], v, None, .10, .42); P[:, f] = go(f, a); r = turn(mv(R[:, a], D['lowerarm_'+s]), v)@R[:, a]; R[:, f] = rot(v, tw*.45)@r; P[:, h] = go(h, f); R[:, h] = rot(w, tw)@turn(mv(R[:, f], D['hand_'+s]), w)@R[:, f]
        ang = np.radians(get(X, 'h'+S)).reshape(n, 5, 3); A = np.broadcast_to(b['A'][q], (n, 5, 3)); I = TIPS[q]; spread = rot(np.broadcast_to(unit(H['palm'+s]*sg), (n, 5, 3)), get(X, 'sp'+S)*np.array([-.5, .16, .03, -.10, -.22])*sg)
        Rp = R[:, h][:, None]; r = Rp@spread@rot(A, ang[..., 0]); p = P[:, h][:, None]+mv(Rp, J[I[:, 0]]-J[h]); R[:, I[:, 0]], P[:, I[:, 0]] = r, p
        for k in (1, 2): p = p+mv(r, J[I[:, k]]-J[I[:, k-1]]); r = r@rot(A, ang[..., k]); R[:, I[:, k]], P[:, I[:, k]] = r, p
        t, c, o, m = (IX[k+s] for k in ('thigh_', 'calf_', 'foot_', 'ball_')); u, v, w = (unit(get(X, k+S)) for k in ('th', 'sh', 'ft')); fh = w*[1, 1, 0]; P[:, t] = go(t, 0); side = np.stack([-fh[:, 1], fh[:, 0], 0*fh[:, 0]], -1); k = ss(.25, .8, np.linalg.norm(fh, axis=-1))*ss(-.2, .4, (fh*R[:, 0, :, 0]).sum(-1))*.6
        R[:, t] = hinge(R[:, 0], u, D['thigh_'+s], H['leg'+s], v, (side, k[:, None]), .16, .55); P[:, c] = go(c, t); R[:, c] = turn(mv(R[:, t], D['calf_'+s]), v)@R[:, t]; P[:, o] = go(o, c)
        flat = side*np.clip((fh*R[:, 0, :, 0]).sum(-1, keepdims=True)/.2, -1, 1)+.15*R[:, 0, :, 1]*[1, 1, 0]; flat = flat-w*(flat*w).sum(-1, keepdims=True); fw = D['foot_'+s]; R[:, o] = frame(w, flat)@frame(fw, np.cross([0, 0, 1.], H['fw'+s])).T          # soles lie level from side to side
        P[:, m] = go(m, o); ax = np.cross([0, 0, 1.], H['fw'+s]); tip = np.clip(-np.arcsin(np.clip((R[:, o]@H['fw'+s])[:, 2], -1, 1))-.03, 0, 1.15); R[:, m] = R[:, o]@rot(ax, -tip); toes.append((m, o, ax, tip))          # toes stay flat on the deck while the heel comes up
    low = np.min([P[:, i, 2]+R[:, i, 2]@a for s in 'lr' for i, a in b['sole'][s]]+[P[:, IX['calf_'+s], 2]-.057 for s in 'lr'], 0)          # what touches the deck: soles, toes and knees
    P[..., 2] += (get(X, 'lift')[:, 0]-low)[:, None]
    for i, f, ax, tip in toes: R[:, i] = R[:, f]@rot(ax, -tip*(1-np.clip((P[:, i, 2]-.05)/.08, 0, 1)))           # in the air they stretch again
    g = get(X, 'face'); R[:, NB] = euler(np.stack([0*g[:, 0], -g[:, 1], g[:, 0]], -1)); R[:, NB+1] = 0; R[:, NB+1, 0] = g[:, 2:5]; R[:, NB+1, 1, 0] = g[:, 5]; return R, P

# ------------------------------------------------------------------ the base body and mesh tools (Blender side, only needed to build the library)
def human(eth='caucasian', sex='male', build='averagemuscle-averageweight', height=1.77, face=()):
    """MakeHuman base mesh with body-type and face targets -> vertices, face groups, joint positions, weights; metres, our axes"""
    V, G, cur = [], {}, None
    for l in open(MH+'3dobjs/base.obj'):
        if l[:2] == 'v ': V.append([float(x) for x in l.split()[1:4]])
        elif l[0] == 'g': cur = l.split()[1]
        elif l[0] == 'f': G.setdefault(cur, []).append([int(q.split('/')[0])-1 for q in l.split()[1:]])
    V = np.array(V)
    for t, k in (('macrodetails/%s-%s-young' % (eth, sex), 1.), ('macrodetails/universal-%s-young-%s' % (sex, build), 1.), *face): V += target(t)*k
    V = V[:, (2, 0, 1)]; b = np.unique(np.concatenate(G['body'])); lo, hi = V[b, 2].min(), V[b, 2].max(); human.scale = height/(hi-lo); V = (V-[0, 0, lo])*human.scale+[-.03, 0, .022]
    R = json.load(open(MH+'rigs/standard/rig.game_engine.json')); pos = lambda d: V[np.unique(np.concatenate(G[d['cube_name']]))].mean(0) if d['strategy'] == 'CUBE' else V[d.get('vertex_indices', [d.get('vertex_index')])].mean(0)
    J = np.array([pos(R[b]['head']) for b in BONES]); T = np.array([pos(R[b]['tail']) for b in BONES]); W = np.zeros((len(V), NB), F32)
    for b, w in json.load(open(MH+'rigs/standard/weights.game_engine.json'))['weights'].items():
        if b in IX and w: w = np.array(w); W[w[:, 0].astype(int), IX[b]] = w[:, 1]
    return V, G, J, T, W/np.maximum(W.sum(1, keepdims=True), 1e-6)
def target(name):
    """one MakeHuman shape as vertex offsets in its own axes"""
    d = np.zeros((19158, 3))
    for l in gzip.open(MH+'targets/'+name+'.target.gz', 'rt'):
        q = l.split()
        if len(q) == 4 and q[0].isdigit(): d[int(q[0])] = [float(x) for x in q[1:]]
    return d
def near(p, v, k=5):
    """indices and weights of the nearest known points"""
    k = min(k, len(v)); I, D = [], []
    for c in np.array_split(p, max(1, len(p)//4000)): d = ((c[:, None]-v[None])**2).sum(2) if len(v) < 6000 else ((c*c).sum(1)[:, None]+(v*v).sum(1)[None]-2*c@v.T); i = np.argpartition(d, k-1, 1)[:, :k]; I.append(i); D.append(np.take_along_axis(d, i, 1))
    I, D = np.concatenate(I), np.concatenate(D); w = 1/(np.maximum(D, 0)+1e-6); return I, w/w.sum(1, keepdims=True)
def seg(v, a, b): d = b-a; t = np.clip(((v-a)@d)/(d@d), 0, 1); return np.linalg.norm(v-a-t[:, None]*d, axis=1), t
def normals(v, f):
    c = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); n = np.stack([np.bincount(f.ravel(), np.repeat(c[:, k], 3), len(v)) for k in range(3)], 1); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def tri(F): return np.array([(f[0], f[i], f[i+1]) for f in F for i in range(1, len(f)-1)], np.int64)
def pick(V, F):
    """keep only the used vertices"""
    u, inv = np.unique(np.concatenate([list(f) for f in F]), return_inverse=True); o, out = 0, []
    for f in F: out.append(tuple(inv[o:o+len(f)])); o += len(f)
    return u, out
def mesh_ev(v, F, mods):
    """run Blender modifiers over plain arrays"""
    me = bpy.data.meshes.new('t'); me.from_pydata(np.asarray(v).tolist(), [], [list(map(int, f)) for f in F]); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
    for t, k in mods:
        m = o.modifiers.new(t, t)
        for a, x in k.items(): setattr(m, a, x)
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = np.empty(len(r.vertices)*3, F32); r.vertices.foreach_get('co', q); f = [tuple(p.vertices) for p in r.polygons]; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.meshes.remove(r); return q.reshape(-1, 3).astype(float), f
def subdivide(v, F, n): return mesh_ev(v, F, [('SUBSURF', dict(levels=n, render_levels=n))]) if n else (np.asarray(v, float), F)

# ------------------------------------------------------------------ cloth: trousers and jersey are loosened body suits, the float coat is sewn from panels
LEG = ([0, .25, .6, .9, 1, 1.2, 1.5, 1.68, 1.78, 1.86], [.130, .117, .104, .097, .097, .098, .098, .092, .078, .061]); ARM = ([0, .3, .6, 1, 1.35, 1.7, 1.86, 1.96], [.081, .077, .072, .070, .065, .058, .047, .037])
class Suit: pass
def limb(v, J, legs):
    """place along a limb (0..1 first bone, 1..2 second), distance from the bone, foot of the perpendicular"""
    n = ('thigh', 'calf', 'foot') if legs else ('upperarm', 'lowerarm', 'hand'); u, r, ax = np.zeros(len(v)), np.zeros(len(v)), np.zeros((len(v), 3))
    for s, g in (('l', 1), ('r', -1)): m = v[:, 1]*g >= 0; a, b, c = (J[IX[k+'_'+s]] for k in n); d1, t1 = seg(v, a, b); d2, t2 = seg(v, b, c); up = d1 <= d2; q = np.where(up[:, None], a+t1[:, None]*(b-a), b+t2[:, None]*(c-b)); u[m] = np.where(up, t1, 1+t2)[m]; r[m] = np.linalg.norm(v-q, axis=1)[m]; ax[m] = q[m]
    return u, r, ax
def cut(H, legs, lv=2):
    """one garment on the reference body: coarse cage, fine mesh, weights"""
    V, G, J, T, W = H; TF = G['helper-tights']; dom = W.argmax(1); cen = np.array([V[f].mean(0) for f in TF]); fd = np.array([np.bincount(dom[f]).argmax() for f in TF]); hand = np.isin(fd, [i for b, i in IX.items() if b[:4] == 'hand' or b[:-5] in FING]); arm = (np.abs(cen[:, 1]) > .215) & (cen[:, 2] > .80)
    u, F = pick(V, [f for f, c, a, h in zip(TF, cen, arm, hand) if (c[2] < 1.04 and not a and c[2] > .16 if legs else c[2] > .93 and not h and (c[2] > .95 or abs(c[1]) < .3))]); v = V[u]; R, k = (LEG, lambda q: ss(.05, .40, q)) if legs else (ARM, None)
    t, r, ax = limb(v, J, legs); k = ss(.05, .40, t) if legs else ss(.17, .27, np.abs(v[:, 1])); a = v+normals(v, tri(F))*.010; b = ax+(v-ax)/np.maximum(r, 1e-6)[:, None]*np.maximum(r+.010, np.interp(t, *R))[:, None]; v0 = a+(b-a)*k[:, None]
    g = Suit(); g.v0, g.F0, g.w0 = v0, F, W[u]; g.v, g.F = subdivide(v0, F, lv); g.v1, g.F1 = subdivide(v0, F, lv-1); i, q = near(g.v, v0, 4); g.w = np.einsum('nk,nkb->nb', q, W[u][i]); g.w /= g.w.sum(1, keepdims=True); z = g.v[:, 2]
    if legs: g.pin = np.maximum(ss(1.0, 1.03, z), ss(.180, .172, z))
    else: wr = np.minimum(*(np.linalg.norm(g.v-J[IX['hand_'+s]], axis=1) for s in 'lr')); g.pin = np.maximum.reduce([ss(.070, .050, wr), ss(1.52, 1.55, z), ss(1.02, .99, z)])
    return g
def spline(P, n):
    """n points at even distances on a smooth curve through P"""
    P = np.array(P, float); Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for i in range(1, len(Q)-2):
        a, b, c, d = Q[i-1:i+3]; t = np.linspace(0, 1, 40, endpoint=False)[:, None]; out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    C = np.vstack(out+[P[-1:]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); q = np.linspace(0, L[-1], n); return np.stack([np.interp(q, L, C[:, k]) for k in range(3)], 1)
HEM = .985; NF, NK, NV, KA = 24, 12, 64, 30                                   # columns of a front half, of the back neck, rows, row of the underarm
SN, ST, UA = (-.004, .092, 1.556), (-.012, .163, 1.512), (.000, .203, 1.262)          # shoulder at the neck, shoulder tip, underarm
EDGE = dict(zipf=[(.150, 0, HEM), (.150, 0, 1.12), (.158, 0, 1.28), (.143, 0, 1.385), (.108, .046, 1.468), (.058, .080, 1.535), SN], side=[(.0, .200, HEM), (.0, .186, 1.10), UA], armf=[UA, (.058, .186, 1.312), (.083, .166, 1.385), (.058, .160, 1.463), ST], armb=[UA, (-.060, .190, 1.312), (-.092, .172, 1.385), (-.066, .163, 1.463), ST],
            hemf=[(.150, 0, HEM), (.128, .110, HEM-.004), (.0, .200, HEM)], hemb=[(-.150, 0, HEM-.01), (-.128, .110, HEM-.008), (.0, .200, HEM)], back=[(-.150, 0, HEM-.01), (-.125, 0, 1.12), (-.138, 0, 1.32), (-.112, 0, 1.47), (-.088, 0, 1.535)], neck=[(-.088, 0, 1.535), (-.082, .030, 1.539), (-.055, .067, 1.550), SN], top=[SN, ST])
def sew(skin):
    """float coat: four panels stretched between their edges, laid over the body and joined at the zip, sides, shoulders and back; ix[panel][column, row] -> vertex"""
    ts = BVHTree.FromPolygons(skin[0].tolist(), [tuple(map(int, f)) for f in skin[1]]); E = lambda *n: np.vstack([spline(EDGE[k], c+1)[i > 0:] for i, (k, c) in enumerate(n)]); P = []
    for f in (1, 0):
        nu = NF if f else NF+NK; U, Q = np.linspace(0, 1, nu+1)[:, None, None], np.linspace(0, 1, NV+1)[None, :, None]; A = E(('zipf' if f else 'back', NV)); B = E(('side', KA), ('armf' if f else 'armb', NV-KA)); C = E(('hemf' if f else 'hemb', nu)); D = E(('top', NF)) if f else E(('neck', NK), ('top', NF))
        if f: m = spline(EDGE['zipf'][:4], 200); A = np.vstack([np.stack([np.interp(np.linspace(HEM, 1.385, 47), m[:, 2], m[:, 0]), np.zeros(47), np.linspace(HEM, 1.385, 47)], 1), spline(EDGE['zipf'][3:], NV-45)[1:]])
        Q = (1-U)*A[None]+U*B[None]+(1-Q)*C[:, None]+Q*D[:, None]-((1-U)*(1-Q)*A[0]+U*(1-Q)*B[0]+(1-U)*Q*A[-1]+U*Q*B[-1])
        for _ in range(4):
            S = Q.copy(); S[1:-1, 1:-1] = (Q[:-2, 1:-1]+Q[2:, 1:-1]+Q[1:-1, :-2]+Q[1:-1, 2:]+4*Q[1:-1, 1:-1])/8; Z = S.reshape(-1, 3)
            for i, p in enumerate(Z):
                c, n, _, d = ts.find_nearest(Vector(p)); c = np.array(c); n = np.array(n); h = (p-c)@n
                if d < .024 or h < 0: Z[i] = c+n*.024
                elif d > .040: Z[i] = p+(c+n*.040-p)*.6
            Q = Z.reshape(Q.shape)
        P += [Q, Q*[1, -1, 1]]
    q = np.concatenate([p.reshape(-1, 3) for p in P]); q[np.abs(q[:, 1]) < 1e-6, 1] = 0; _, first, inv = np.unique(np.round(q+0., 5), axis=0, return_index=True, return_inverse=True); g = Suit(); g.v = q[first]; g.ix, o = [], 0
    for p in P: g.ix.append(inv.ravel()[o:o+p.shape[0]*p.shape[1]].reshape(p.shape[:2])); o += p.shape[0]*p.shape[1]
    g.F = panel_faces(g.ix, 1); return g
def panel_faces(ix, st):
    """quads of the coat, taking every st-th line"""
    out = []
    for a, I in enumerate(ix): I = I[::st, ::st]; q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); out.append(q if a in (0, 3) else q[:, ::-1])
    return [tuple(map(int, f)) for f in np.concatenate(out)]

# ------------------------------------------------------------------ folds: the clothes are simulated in these poses once; at run time every limb mixes the samples that are nearest to its own bend
def arm_leg(ua, fa, th, sh, chest=0., pel=0.): k = both(ua=ua, fa=fa, ha=fa, th=th, sh=sh, ft=(.94, .15, -.30)); return {**k, 'chestE': (0, chest, 0), 'pelvisE': (0, pel, 0), 'headE': (0, -chest*.6, 0)}
DRAPE = {'stand': arm_leg((-.04, .20, -.97), (.22, .05, -.97), (.02, .06, -1), (-.05, .01, -1)), 'reach': arm_leg((-.08, .17, -.98), (.97, -.12, .06), (.42, .05, -.90), (.24, 0, -.97)), 'front': arm_leg((.97, .16, -.06), (.98, -.10, .08), (-.34, .05, -.94), (-.66, 0, -.75)), 'up90': arm_leg((.95, .20, .02), (.14, -.06, .99), (.36, .05, -.93), (-.62, 0, -.78)), 'side': arm_leg((.10, .98, .06), (.16, .98, .06), (.05, .36, -.93), (0, .22, -.97)), 'signal': arm_leg((.20, .95, .10), (.22, -.02, .97), (.97, .20, -.04), (-.06, .03, -1)), 'high': arm_leg((.14, .36, .92), (.10, .02, .99), (-.03, .10, -1), (-1, 0, .16)), 'board': arm_leg((.25, .72, .62), (.12, -.72, .68), (.90, .34, .22), (-.74, 0, -.67), .25), 'curl': arm_leg((.18, .26, -.94), (.38, -.22, .90), (.72, .22, -.64), (-.56, .02, -.83), .45),
         'folded': arm_leg((.34, .34, -.87), (.60, -.78, .06), (.84, .08, -.52), (-.62, 0, -.78)), 'back': arm_leg((-.60, .22, -.77), (-.22, .06, -.97), (.97, .17, .06), (.50, .02, -.86)), 'work': arm_leg((.66, .22, -.72), (.88, -.12, -.46), (.68, .10, -.72), (-.30, .02, -.95), .50, .20), 'salute': arm_leg((.42, .88, -.05), (.20, -.74, .64), (-.72, .10, -.68), (-.96, 0, -.26))}
GUST = {'gfront': (-1., 0, 0), 'gback': (1., 0, 0), 'gleft': (0, -1., 0), 'gright': (0, 1., 0)}          # wind that comes from the front, back, left and right: mean shape and eight flapping modes each
MODES = 8
def quats(R):
    """rotation matrices -> unit quaternions (w, x, y, z), signs in step with the parent bone"""
    m = R.reshape(-1, 3, 3); d = m[:, [0, 1, 2], [0, 1, 2]]; q = np.sqrt(np.maximum(0, 1+np.stack([d.sum(1), d[:, 0]-d[:, 1]-d[:, 2], d[:, 1]-d[:, 0]-d[:, 2], d[:, 2]-d[:, 0]-d[:, 1]], 1)))/2; k = q.argmax(1); a = np.stack([m[:, 2, 1]-m[:, 1, 2], m[:, 0, 2]-m[:, 2, 0], m[:, 1, 0]-m[:, 0, 1]], 1); s = np.stack([m[:, 0, 1]+m[:, 1, 0], m[:, 0, 2]+m[:, 2, 0], m[:, 1, 2]+m[:, 2, 1]], 1)
    Q = np.stack([np.stack([4*q[:, 0]**2, a[:, 0], a[:, 1], a[:, 2]], 1), np.stack([a[:, 0], 4*q[:, 1]**2, s[:, 0], s[:, 1]], 1), np.stack([a[:, 1], s[:, 0], 4*q[:, 2]**2, s[:, 2]], 1), np.stack([a[:, 2], s[:, 1], s[:, 2], 4*q[:, 3]**2], 1)], 1); out = Q[np.arange(len(q)), k]; out /= np.linalg.norm(out, axis=1, keepdims=True)
    for i in range(1, NB):
        if out[i]@out[UP[i]] < 0: out[i] *= -1
    return out
UP = [IX[PAR[b]] if PAR[b] else 0 for b in BONES]
def spin(q, v):
    """rotate vectors by unit quaternions"""
    a = q[:, 1:]; t = 2*np.cross(a, v); return v+q[:, :1]*t+np.cross(a, t)
def skin(v, w, R, P, J): A = P[:NB]-np.einsum('bij,bj->bi', R[:NB], J); M = (w@R[:NB].reshape(NB, 9)).reshape(-1, 3, 3); return (M@v[:, :, None])[:, :, 0]+w@A
def resting(J):
    """the pose in which the base body was modelled"""
    X = vec({}); D = bones(J)['D']
    for k in KEYS:
        if k[:-1] in DIRB: X[AT[k]] = D[DIRB[k[:-1]]+'_'+k[-1].lower()]
    return X
def drape(H, out, only=None):
    """simulate the clothes in every sample pose and in wind from four sides -> offsets from plain skinning, in the turned frame of each point"""
    V, G, J, T, W = H; u, F = pick(V, G['helper-tights']); vb, Fb = subdivide(V[u], F, 1); i, q = near(vb, V[u], 4); wb = np.einsum('nk,nkb->nb', q, W[u][i]); wb /= wb.sum(1, keepdims=True); tr, je, ve = cut(H, 1), cut(H, 0), sew((vb, Fb)); X0 = resting(J); out['J'] = J; vb = vb-normals(vb, tri(Fb))*.003; vb = vb+normals(vb, tri(Fb))*(.012*ss(.20, .16, vb[:, 2]))[:, None]
    i, q = near(ve.v, V[u], 12); w = np.einsum('nk,nkb->nb', q, W[u][i])
    for s in 'lr': w[:, IX['upperarm_'+s]] *= .22; w[:, IX['thigh_'+s]] *= .30
    ve.w = w/w.sum(1, keepdims=True); ve.pin = .035+.22*ss(1.44, 1.52, ve.v[:, 2])+.10*np.exp(-((ve.v[:, 2]-1.075)/.018)**2); sc = bpy.context.scene; tmp = tempfile.gettempdir()
    def obj(n, v, F):
        me = bpy.data.meshes.new(n); me.from_pydata(v.tolist(), [], [list(map(int, f)) for f in F]); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); m = o.modifiers.new('pc', 'MESH_CACHE'); m.cache_format = 'PC2'; m.forward_axis = 'POS_Y'; m.up_axis = 'POS_Z'; m.frame_start = 0; return o
    def load(o, A):
        f = '%s/crew_%s_%d.pc2' % (tmp, o.name, load.n); load.n += 1; h = open(f, 'wb'); h.write(struct.pack('<12siiffi', b'POINTCACHE2\0', 1, A.shape[1], 0., 1., len(A))); h.write(A.astype('<f4').tobytes()); h.close(); old = o.modifiers['pc'].filepath; o.modifiers['pc'].filepath = f
        if old: os.remove(old)
    load.n = 0; body = obj('b', vb, Fb); body.modifiers.new('c', 'COLLISION'); k = body.collision; k.thickness_outer = .004; k.damping = .5; k.cloth_friction = 6; k.use_culling = True; S = []
    for n, g, a in (('t', tr, dict(mass=.32, bend=.12, ten=15, shrink=-.075, dist=.004, goal=.012)), ('j', je, dict(mass=.2, bend=.05, ten=15, shrink=-.09, dist=.004, goal=.02)), ('v', ve, dict(mass=.55, bend=4., ten=30, shrink=-.025, dist=.014, goal=0.))):
        o = obj(n, g.v, g.F); p = np.maximum(g.pin, a['goal']).round(3); vg = o.vertex_groups.new(name='pin'); [vg.add(np.nonzero(p == x)[0].tolist(), float(x), 'REPLACE') for x in np.unique(p)]
        m = o.modifiers.new('c', 'CLOTH'); s = m.settings; s.quality = 8; s.mass = a['mass']; s.tension_stiffness = s.compression_stiffness = a['ten']; s.shear_stiffness = a['ten']*.4; s.bending_stiffness = a['bend']; s.tension_damping = s.compression_damping = s.shear_damping = 5; s.bending_damping = .3; s.air_damping = 1.; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.; s.effector_weights.wind, s.effector_weights.turbulence = (.10, .16) if n == 'v' else (1., 1.); s.shrink_min = a['shrink']
        c = m.collision_settings; c.use_collision = True; c.distance_min = a['dist']; c.collision_quality = 4; c.use_self_collision = False; m.point_cache.frame_start = 0; m.point_cache.frame_end = 400; S.append((n, g, o))
    bpy.ops.object.effector_add(type='WIND'); e = bpy.context.object; e.name = 'wind'; e.field.flow = 0; bpy.ops.object.effector_add(type='TURBULENCE'); e2 = bpy.context.object; e2.name = 'eddy'; e2.field.size = .22; e2.field.flow = 0
    def way(p, s):
        X = X0+(p-X0)*s
        for k in KEYS:
            if k[:-1] in DIRB: X[AT[k]] = unit(X[AT[k]])
        R, P = fk(X, J); return R[0], P[0]-P[0, 0]+J[0]
    for n in (*DRAPE, *GUST):
        if only and n not in only: continue
        t0 = time.time(); blow = n in GUST; N, rec = (WINDN, WINDF) if blow else (66, 60); A = [way(vec(DRAPE['stand' if blow else n]), float(ss(4, 26 if blow else 42, f))) for f in range(N)]
        for _, g, o in S: load(o, np.array([skin(g.v, g.w, R, P, J) for R, P in A])); o.modifiers['c'].settings.time_scale = .5 if blow else 1.; o.modifiers['c'].settings.air_damping = 1.
        load(body, np.array([skin(vb, wb, R, P, J) for R, P in A])); d = GUST.get(n, (0, 0, 1.)); e.rotation_euler = Vector(d).to_track_quat('Z', 'X').to_euler(); e.field.strength = WINDS if blow else 0.; e2.field.strength = WINDS*.9 if blow else 0.; e2.animation_data_clear(); [(setattr(e2, 'location', Vector(d)*.11*f), e2.keyframe_insert('location', frame=f)) for f in range(0, N+1, 4)];          # eddies travel past at ten knots
        K = {q: [] for q, _, _ in S}; sc.frame_set(0)
        for f in range(1, N):
            sc.frame_set(f)
            if f >= rec:
                dg = bpy.context.evaluated_depsgraph_get()
                for q, g, o in S: me = o.evaluated_get(dg).data; a = np.empty(len(me.vertices)*3, F32); me.vertices.foreach_get('co', a); K[q].append(a.reshape(-1, 3))
        R, P = A[-1]; Q = quats(R[:NB])
        for q, g, o in S:
            z = g.w@Q; z /= np.linalg.norm(z, axis=1, keepdims=True); z = z*[1, -1, -1, -1]; base = skin(g.v, g.w, R, P, J); D = np.array([spin(z, a-base) for a in (K[q] if blow else [np.mean(K[q], 0)])])
            if blow:
                m = D.mean(0); E = (D-m).reshape(len(D), -1); l, y = np.linalg.eigh(E@E.T); y = y[:, ::-1][:, :MODES]; B = y.T@E; r = np.abs(B).max()+1e-9; out[q+'_'+n] = np.concatenate([[m], B.reshape(MODES, -1, 3)]).astype(np.float16); out[q+'_'+n+'_play'] = y.astype(F32); print('   ', q, 'flapping kept %.0f%%' % (100*l[::-1][:MODES].sum()/l.sum()), 'rms %.1f mm, most %.0f mm' % (1000*E.std(), 1000*np.abs(E).max()), 'lean %.0f mm' % (1000*np.abs(m-out.get(q+'_stand', m*0)).max()))
            else: out[q+'_'+n] = D[0].astype(np.float16)
        print(n, '%.0f s' % (time.time()-t0), 'offset up to %.3f %.3f %.3f' % tuple(np.abs(out[q+'_'+n]).max() for q, _, _ in S), flush=True)
    return tr, je, ve
WINDN, WINDF, WINDS = 232, 40, 3e6

# ------------------------------------------------------------------ pieces: everything a person wears, built once on the reference body
def crisp(v, F, m, ang=38):
    """cut the mesh along hard edges, so that smooth shading does not wash them out"""
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in v]
    for f, k in zip(F, m):
        try: bm.faces.new([vs[i] for i in f]).material_index = k
        except ValueError: pass
    bm.verts.index_update(); L = bm.verts.layers.int.new('o')
    for i, q in enumerate(bm.verts): q[L] = i
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > rad(ang)]); bm.verts.index_update(); o = np.array([q[L] for q in bm.verts]); F = [tuple(q.index for q in f.verts) for f in bm.faces]; m = [f.material_index for f in bm.faces]; bm.free(); return o, F, m
def thin(v, F, ratio):
    """fewer triangles, same outline"""
    return (np.asarray(v, float), F) if ratio >= 1 else mesh_ev(v, F, [('DECIMATE', dict(ratio=ratio))])
class Kit:
    """all pieces of a figure; every point knows its bones, the cloth it lies on and how it follows other body types"""
    def __init__(k, H, G, detail):
        k.V, k.G, k.J, k.T, k.W = H; k.g = G; k.d = detail; k.P = []; k.off = dict(zip('tjv', np.cumsum([0, len(G['t'].v), len(G['j'].v)]))); k.nc = sum(len(g.v) for g in G.values()); k.tf = {n: tri(g.F) for n, g in G.items()}; k.bv = {n: BVHTree.FromPolygons(g.v.tolist(), k.tf[n].tolist()) for n, g in G.items()}; k.nr = {n: normals(g.v, k.tf[n]) for n, g in G.items()}; u, F = pick(k.V, k.G['helper-tights']); k.sv, k.sw = k.V[u], k.W[u]; u, F = pick(k.V, k.G['body']); k.skin = BVHTree.FromPolygons(k.V[u].tolist(), F)
    def solid(k, n, v, F): k.bv[n] = BVHTree.FromPolygons(np.asarray(v).tolist(), [tuple(map(int, f)) for f in F])
    def stick(k, n, p):
        """points on a garment -> three cloth points and their shares"""
        I, B = np.empty((len(p), 3), int), np.empty((len(p), 3)); v, t = k.g[n].v, k.tf[n]
        for i, q in enumerate(p):
            c, _, f, _ = k.bv[n].find_nearest(Vector(q)); a, b, d = v[t[f]]; c = np.array(c); e, g, h = b-a, d-a, c-a; x, y, z, r, s = e@e, e@g, g@g, h@e, h@g; D = max(x*z-y*y, 1e-18); w1, w2 = (z*r-y*s)/D, (x*s-y*r)/D; I[i] = t[f]; B[i] = 1-w1-w2, w1, w2
        return I, B
    def cast(k, n, p, d):
        """where a ray meets a garment -> point and outward normal"""
        c, nr, f, _ = (k.bv[n] if n in k.bv else k.skin).ray_cast(Vector(p), Vector(d).normalized(), 1.5)
        if c is None: c, nr, f, _ = (k.bv[n] if n in k.bv else k.skin).find_nearest(Vector(p))
        nr = np.array(nr); return np.array(c), nr*(-1 if nr@np.asarray(d, float) > 0 else 1)
    def put(k, tag, v, F, mat, bind, fit='cloth', lod=(.4, .12, .06), uv=None, flut=0., hard=38, tone=(0., 0.)):
        """add a piece; bind = bone name, weights, garment letter (follows its surface) or (garment, point) (rigid, hung on that spot)"""
        v = np.asarray(v, float); mat = [mat]*len(F) if isinstance(mat, str) else mat; r = (1., *lod)[{2: 0, 1: 1, 0: 2, 'g': 3}[k.d]]
        if not r or not len(F): return
        for name in dict.fromkeys(mat):
            f = [q for q, m in zip(F, mat) if m == name]; u, f = pick(v, f); x = v[u]; b = bind[u] if isinstance(bind, np.ndarray) else bind; fl, tn = (q[u] if isinstance(q, np.ndarray) else q for q in (flut, tone)); y = x
            if r < 1: x, f = thin(y, f, r); i, q = near(x, y, 1); b = b[i[:, 0]] if isinstance(b, np.ndarray) else b; fl, tn = (q[i[:, 0]] if isinstance(q, np.ndarray) else q for q in (fl, tn))
            if hard: o, f, _ = crisp(x, f, [0]*len(f), hard); x = x[o]; b = b[o] if isinstance(b, np.ndarray) else b; fl, tn = (q[o] if isinstance(q, np.ndarray) else q for q in (fl, tn))
            n = len(x); si, sw = np.zeros((n, 3), int), np.zeros((n, 3))
            if isinstance(b, str) and b in IX: w = np.zeros((n, NB)); w[:, IX[b]] = 1
            elif isinstance(b, np.ndarray): w = b
            else:
                g, at = (b, None) if isinstance(b, str) else b; si, sw = k.stick(g, x if at is None else np.asarray(at, float)[None]); si, sw = (np.broadcast_to(q, (n, 3)) for q in (si, sw)); w = np.einsum('nk,nkb->nb', sw, k.g[g].w[si]); si = si+k.off[g]
            t = tri(f); k.P.append(dict(tag=tag, mat=name, v=x, f=t, w=w, si=si, sw=sw, fit=fit, uv=boxmap(x, t) if uv is None else uv(x, t), flut=np.broadcast_to(np.asarray(fl, float), (n,)).copy(), tone=np.broadcast_to(np.asarray(tn, float), (n, 2)).copy()))
    def geo(k, tag, g, bind, fit='cloth', **kw): k.put(tag, np.array(g.v), g.f, list(g.m), bind, fit, **kw)
    def pad(k, tag, n, c, U, W, size, d, lift, mat, nu=10, nw=10, bulge=0., corner=0., side=True, **kw):
        """a sewn-on panel: pocket, flap, tape or patch laid on a garment, seen along d"""
        c, U, W = (np.asarray(q, float) for q in (c, U, W)); a = np.linspace(-1, 1, nu+1); b = np.linspace(-1, 1, nw+1); a = np.concatenate([[-1.], a, [1.]]) if side else a; b = np.concatenate([[-1.], b, [1.]]) if side else b; X = np.empty((len(a), len(b), 3))
        for i, x in enumerate(a):
            for j, y in enumerate(b): s = corner*max(0, abs(y)-.6)/.4*max(0, abs(x)-.6)/.4; p, nr = k.cast(n, c+U*x*(1-s)*size[0]/2+W*y*(1-s)*size[1]/2-np.asarray(d, float)*.3, d); rim = side and (i in (0, len(a)-1) or j in (0, len(b)-1)); X[i, j] = p+nr*(-.0005 if rim else lift+bulge*(1-x*x)*(1-y**4))
        m, q = X.shape[:2]; I = np.arange(m*q).reshape(m, q); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); X = X.reshape(-1, 3); t = tri(F); F = F if (normals(X, t)@(-np.asarray(d, float))).mean() > 0 else F[:, ::-1]; k.put(tag, X, [tuple(map(int, f)) for f in F], mat, n, **kw)
def boxmap(v, f):
    n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); a = np.abs(n).argmax(1); return np.take_along_axis(v[f], np.array([(1, 2), (0, 2), (0, 1)])[a][:, None, :], 2)
def band(g, P, w, th, mat, N=None, close=False):
    """flat strap of width w along points P; N = outward directions"""
    P = np.asarray(P, float); T = np.roll(P, -1, 0)-np.roll(P, 1, 0) if close else np.gradient(P, axis=0); T = unit(T); N = unit(np.asarray(N, float)); N = unit(N-T*(N*T).sum(1, keepdims=True)); S = np.cross(T, N)*w/2; R = np.stack([P-S, P-S+N*th, P-S*.86+N*th*1.18, P+S*.86+N*th*1.18, P+S+N*th, P+S], 1); R = [[tuple(q) for q in r] for r in R]; g.loft(R+R[:1] if close else R, mat, not close, not close)
def around(k, n, z, m=64, axis=(0, 0), lift=.004, smooth=2, drop=0.):
    """level ring of points on a garment -> points, outward directions"""
    A = np.arange(m)*TAU/m; r = np.array([np.hypot(*(k.cast(n, (axis[0]+.6*math.cos(a), axis[1]+.6*math.sin(a), z-drop*math.cos(a)), (-math.cos(a), -math.sin(a), 0))[0][:2]-np.array(axis))) for a in A])
    for _ in range(smooth): r = np.maximum(r, (np.roll(r, 1)+np.roll(r, -1))/2)
    r = r+lift; return np.stack([axis[0]+r*np.cos(A), axis[1]+r*np.sin(A), z-drop*np.cos(A)], 1), np.stack([np.cos(A), np.sin(A), 0*A], 1)
def wrap(J, legs):
    """cloth texture coordinates in metres: round the limb and along it, plain panels on the trunk"""
    def uv(v, f):
        u, r, ax = limb(v, J, legs); s = (v[f].mean(1)[:, 1] >= 0).astype(int); n = ('thigh', 'foot') if legs else ('upperarm', 'hand'); L = np.empty((len(f), 3, 2))
        for i, q in enumerate('rl'):
            a, c = J[IX[n[0]+'_'+q]], J[IX[n[1]+'_'+q]]; x = unit(c-a); e1 = unit(np.array([1., 0, 0])-x*x[0]); e2 = np.cross(x, e1); d = v-ax; th = np.arctan2(d@e2, d@e1); m = s == i; T = th[f[m]]; hi = np.ptp(T, 1) > math.pi; T = T+np.where(hi[:, None] & (T < 0), TAU, 0); L[m] = np.stack([T*(.092 if legs else .062), v[f[m]]@x], 2)
        t = (v[f].mean(1)[:, 2] > .86) if legs else (np.abs(v[f].mean(1)[:, 1]) < .17); B = boxmap(v, f); return np.where(t[:, None, None], B, L)
    return uv
def loops(F):
    """ordered open edges of a sheet"""
    n = {}
    for f in F:
        for a, b in zip(f, (*f[1:], f[0])): n[a, b] = 1
    nx = {a: b for a, b in n if (b, a) not in n}; out = []
    while nx:
        a = next(iter(nx)); L = [a]
        while nx.get(L[-1]) is not None:
            b = nx.pop(L[-1])
            if b == L[0]: break
            L.append(b)
        out.append(L)
    return out
def ringed(k, a, b, axis0, m, lift, prof, ribs=0, amp=.0, on='skin', smooth=2):
    """tube laid round a limb between two points: prof = (share of the way, extra radius)"""
    a, b, X = (np.asarray(q, float) for q in (a, b, axis0)); t = unit(b-a); e = unit(X-t*(X@t)); f = np.cross(t, e); A = np.arange(m)*TAU/m; R = []
    for s, x in prof:
        c = a+(b-a)*s; r = np.array([np.linalg.norm(k.cast(on, c+(e*math.cos(q)+f*math.sin(q))*.25, -(e*math.cos(q)+f*math.sin(q)))[0]-c) for q in A[::max(1, m//40)]]); r = np.where(r > np.median(r)*1.5, np.median(r), r)
        for _ in range(smooth): r = np.maximum(r, (np.roll(r, 1)+np.roll(r, -1))/2)
        r = np.interp(A, np.append(A[::max(1, m//40)], TAU), np.append(r, r[0]))+lift+x+amp*np.cos(ribs*A)*(1 if ribs else 0); R.append(c+(np.cos(A)[:, None]*e+np.sin(A)[:, None]*f)*r[:, None])
    return R
def lofted(R, close=True):
    m = len(R[0]); return np.concatenate(R), [(j*m+i, j*m+(i+1) % m, (j+1)*m+(i+1) % m, (j+1)*m+i) for j in range(len(R)-1) for i in range(m if close else m-1)]
def near_skin(k, v, damp=(), n=6):
    i, q = near(np.asarray(v, float), k.sv, n); w = np.einsum('nk,nkb->nb', q, k.sw[i])
    for b, x in damp: w[:, IX[b]] *= x
    return w/w.sum(1, keepdims=True)
def garments(k):
    """trousers, jersey and float coat with everything sewn on to them"""
    J, d, lo = k.J, k.d, {2: 0, 1: 1, 0: 2, 'g': 3}[k.d]; coat = k.g['v']; bd = np.array([coat.v[i] for L in loops(coat.F) for i in L]); deep = near(coat.v, bd, 1)[1]*0+np.sqrt(np.min([((coat.v-b)**2).sum(1) for b in bd], 0))[:, None]
    for n, tag, mat, legs in (('t', 'trouser', 'trouser', 1), ('j', 'jersey', 'jersey', 0)):
        g = k.g[n]; v, F = (g.v, g.F) if d == 2 else (g.v1, g.F1) if d == 1 else (g.v0, g.F0); src = np.arange(len(v)) if d == 2 else near(v, g.v, 1)[0][:, 0]; v = g.v[src]; c = np.array([v[list(f)].mean(0) for f in F])
        if legs: keep = c[:, 2] < 1.03
        else: i = near(c, coat.v, 1)[0][:, 0]; keep = ~((deep[i, 0] > (.10 if d == 2 else .06 if d == 1 else .035)) & (np.linalg.norm(c-coat.v[i], axis=1) < .06)) & ~((c[:, 2] < 1.03) & (np.abs(c[:, 1]) < .25)) & (c[:, 2] < 1.60)
        F = [f for f, q in zip(F, keep) if q]; u, F = pick(v, F); x, s = v[u], src[u]
        if d == 'g': y, F2 = thin(x, F, .36); i = near(y, x, 1)[0][:, 0]; x, F, s = y, F2, s[i]
        t = tri(F); si = np.zeros((len(x), 3), int); si[:, 0] = s+k.off[n]; sw = np.zeros((len(x), 3)); sw[:, 0] = 1; k.P.append(dict(tag=tag, mat=mat, v=x, f=t, w=g.w[s], si=si, sw=sw, fit='cloth', uv=wrap(J, legs)(x, t), flut=np.zeros(len(x)), tone=np.zeros((len(x), 2))))
    st = (1, 2, 4, 4)[lo]; F = panel_faces(coat.ix, st); u, F = pick(coat.v, F); x = coat.v[u]
    if d == 'g': y, F = thin(x, F, .42); u = u[near(y, x, 1)[0][:, 0]]; x = y
    t = tri(F); si = np.zeros((len(x), 3), int); si[:, 0] = u+k.off['v']; sw = np.zeros((len(x), 3)); sw[:, 0] = 1; k.P.append(dict(tag='coat', mat='coat', v=x, f=t, w=coat.w[u], si=si, sw=sw, fit='cloth', uv=boxmap(x, t), flut=np.zeros(len(x)), tone=np.zeros((len(x), 2))))
    # bound edges, padded collar
    N = k.nr['v']; prof = ((.0135, .0006), (.0125, .0021), (.004, .0024), (-.0015, .0012), (-.0030, -.0035), (-.0015, -.0082), (.005, -.0095), (.030, -.0085))
    for L in loops(coat.F):
        P, n = coat.v[L], N[L]
        for i in range(10): n = unit(n+np.roll(n, 1, 0)+np.roll(n, -1, 0)); P = P if i > 5 else (P*2+np.roll(P, 1, 0)+np.roll(P, -1, 0))/4
        T = unit(np.roll(P, -1, 0)-np.roll(P, 1, 0)); B = unit(np.cross(n, T)); inner = np.array([coat.v[i] for i in L]); c = P.mean(0); B = B*(1 if np.mean([((k.cast('v', p+b*.02+q*.05, -q)[0]-(p+b*.02))**2).sum() < 2e-4 for p, b, q in zip(P[::6], B[::6], n[::6])]) > .5 else -1); v, F = lofted([P+B*a+n*h for a, h in prof]); m = len(k.P); k.put('coat', v, F, 'coatedge', 'v', lod=(.45, .14, 0), hard=0)
        for p in k.P[m:]: i = near(p['v'], v, 1)[0][:, 0] % len(L); p['si'] = np.stack([np.roll(L, q)[i] for q in (1, 0, -1)], 1); p['sw'] = np.tile([.25, .5, .25], (len(i), 1)); p['w'] = np.einsum('nk,nkb->nb', p['sw'], coat.w[p['si']]); p['si'] = p['si']+k.off['v']          # every ring of the binding keeps its shape and rides on the edge
    L = max((q for q in loops(coat.F) if coat.v[q][:, 2].min() > 1.30 and np.abs(coat.v[q][:, 1]).max() < .13), key=len); P = coat.v[L]; i = np.argmin(P[:, 2]); P = np.roll(P, -i, 0); n = np.roll(N[L], -i, 0); s = np.linspace(0, 1, len(P)); hgt = .012+.034*np.sin(math.pi*np.clip((s-.03)/.94, 0, 1))**1.0; P = np.vstack([P, P[:1]]); n = np.vstack([n, n[:1]])
    for _ in range(14): P[1:-1] = (P[:-2]+2*P[1:-1]+P[2:])/4; n[1:-1] = unit(n[:-2]+2*n[1:-1]+n[2:])
    s = np.append(s, 1.); hgt = np.append(hgt, hgt[0]); up = unit(np.stack([-.25*P[:, 0]/.1, -.10*P[:, 1]/.1, np.ones(len(P))], 1)); out = unit(P-[.01, 0, 0]-[0, 0, 1]*P[:, 2:]); fr = ss(.02, .16, P[:, 0])[:, None]; up = unit(up*(1-fr)+unit(-np.sign(P[:, 1:2])*np.array([[0, .85, 0]])+[0.25, 0, .35])*fr); out = unit(out*(1-fr)+n*fr); R = []
    for a, h in ((-.45, .004), (-.2, .013), (.15, .0165), (.55, .0145), (.88, .0085), (1., .001), (.88, -.005), (.4, -.006), (-.1, -.004)): R.append(P+up*(hgt*a)[:, None]+out*(h*np.clip(hgt/.03, .55, 1))[:, None])
    v, F = lofted(R, False); k.put('collar', v, F, 'coat', 'v', lod=(.4, .15, .06), hard=0)
    # float coat: zip, waist strap, tabs, tape, pockets, inflation gear
    X, Z, Y = (1, 0, 0), (0, 0, 1), (0, 1, 0); front, back = (-1, 0, 0), (1, 0, 0); pad = k.pad
    pad('coat', 'v', (0, 0, 1.185), Y, Z, (.026, .395), front, .0016, 'zip', 4, 60, lod=(.5, .2, 0)); g = Geo()
    if d == 2: [g.cbox((k.cast('v', (.5, 0, z), front)[0][0]+.0026, (.0022 if i % 2 else -.0022), z), (.0022, .0042, .0021), 'steelgear') for i, z in enumerate(np.arange(.992, 1.378, .0036))]
    p = k.cast('v', (.5, 0, 1.372), front)[0]; g.cbox((p[0]+.005, 0, p[2]), (.006, .010, .016), 'steelgear'); g.tube([(p[0]+.008, 0, p[2]-.004), (p[0]+.010, .002, p[2]-.034)], .0022, 6, 'black'); k.geo('coat', g, ('v', p), lod=(.3, 0, 0))
    pad('coat', 'v', (0, 0, 1.285), Y, Z, (.150, .030), front, .0035, 'velcro', 12, 3, lod=(.4, .15, 0)); pad('coat', 'v', (0, .046, 1.285), Y, Z, (.052, .034), front, .0050, 'strapblack', 5, 3, lod=(.4, 0, 0))
    P, n = around(k, 'v', 1.075, 72, (0, 0), .0025); g = Geo(); band(g, P, .038, .0025, 'strapblack', n, True); k.geo('coat', g, 'v', lod=(.4, .25, .15), hard=50); g = Geo(); p = k.cast('v', (.5, .028, 1.075), front)[0]; a = math.atan2(p[1], p[0]+.05)
    with g.at((p[0]+.008, p[1], p[2]), rz=a): g.cbox((0, 0, 0), (.011, .062, .046), 'plastic'); g.cbox((.0065, 0, .0), (.004, .030, .030), 'plastic'); g.cbox((.004, -.040, 0), (.006, .016, .040), 'plastic'); g.cbox((.004, .040, 0), (.006, .016, .040), 'plastic')
    k.geo('coat', g, ('v', p), lod=(.6, .5, 0)); P2 = [k.cast('v', (.5, y, 1.075-.10*max(0, y-.06)), front)[0]+[.008, 0, 0] for y in np.linspace(.06, .125, 5)]; P2 += [P2[-1]+np.array([.004, .004, -.02*i]) for i in range(1, 6)]; g = Geo(); band(g, P2, .030, .002, 'strapblack', [(1, .3, 0)]*len(P2)); k.geo('coat', g, 'v', lod=(.4, 0, 0), flut=.8)
    for s in (1, -1): pad('tape', 'v', (0, s*.088, 1.375), (0, 1, 0), (0, -s*.10, 1), (.050, .118), front, .0013, 'tape', 6, 12, lod=(.4, .2, .12))
    pad('tape', 'v', (0, 0, 1.425), Y, Z, (.270, .075), back, .0013, 'tape', 20, 7, lod=(.4, .15, .06))
    for s in (1, -1):
        c = (0, s*.098, 1.158); pad('coat', 'v', c, Y, Z, (.128, .112), front, .010, 'coat', 10, 9, .010, .06, lod=(.45, .25, .12)); pad('coat', 'v', (0, s*.098, 1.205), Y, Z, (.134, .046), front, .0215, 'coat', 10, 4, .003, .10, lod=(.45, .25, 0)); pad('coat', 'v', (0, s*.098, 1.188), Y, Z, (.030, .020), front, .0262, 'velcro', 3, 2, lod=(.5, 0, 0))
    for z, y0, y1 in ((1.245, .02, .17), (1.10, .02, .17)):
        for s in (1, -1): P2, n = zip(*[k.cast('v', (.5, s*(y+.4*max(0, y-.12)*8), z), (-1, -s*max(0, y-.12)*8, 0)) for y in np.linspace(y0, y1, 14)]); g = Geo(); band(g, np.array(P2)+np.array(n)*.0006, .0035, .0016, 'coatedge', n); k.geo('coat', g, 'v', lod=(0, 0, 0))
    g = Geo(); p = k.cast('v', (.45, .150, 1.112), (-1, 0, 0))[0]; g.tube([p+[.004, 0, .014], p+[.014, .003, .002], p+[.016, .004, -.018], p+[.015, .003, -.034]], .0016, 5, 'black')          # beaded handle that fires the gas bottle
    for i in range(3): g.ball(tuple(p+[.0155, .0035, -.040-.0125*i]), .0068, 10, 'redbead')
    k.geo('toggle', g, ('v', p), lod=(.4, .2, 0), flut=.25)
    g = Geo(); p, n = k.cast('v', (.5, .128, 1.452), front); g.cbox((p[0]+.008, p[1], p[2]-.012), (.016, .024, .056), 'black'); g.cyl((p[0]+.009, p[1], p[2]+.016), (p[0]+.009, p[1], p[2]+.024), .0125, None, 14, 'black'); g.ball((p[0]+.009, p[1], p[2]+.024), .0115, 14, 'clearplastic', 0.); g.cbox((p[0]+.0165, p[1], p[2]-.012), (.0016, .028, .020), 'velcro'); k.geo('strobe', g, ('v', p), lod=(.4, .15, 0))
    g = Geo(); p, n = k.cast('v', (.5, -.052, 1.425), front); q, _ = k.cast('v', (.5, -.060, 1.330), front); g.tube([p+[.003, .004, .01], p*.5+q*.5+[.006, 0, 0], q+[.008, 0, .02]], .0014, 5, 'black'); g.cyl(tuple(q+[.010, -.009, .004]), tuple(q+[.010, .009, .004]), .0085, None, 12, 'orangeplastic'); g.cbox(tuple(q+[.013, 0, .0145]), (.007, .015, .022), 'orangeplastic'); k.geo('whistle', g, ('v', q), lod=(.4, 0, 0), flut=.15)
    g = Geo(); p, n = k.cast('v', (.45, -.128, 1.045), (-1, 0, 0)); a = math.atan2(n[1], n[0])
    with g.at(tuple(p+n*.004+np.array([0, 0, -.050])), rz=a): g.cbox((.006, 0, 0), (.016, .078, .092), 'gearolive'); g.cbox((.0155, 0, .026), (.004, .080, .040), 'gearolive'); g.cbox((.0182, 0, .018), (.002, .018, .018), 'velcro'); g.cbox((.006, .022, .058), (.004, .014, .030), 'gearolive'); g.cbox((.006, -.022, .058), (.004, .014, .030), 'gearolive')
    k.geo('dye', g, ('v', p), lod=(.6, .3, 0))
    # trousers: cargo pockets, flaps, seams, fly
    a = k.g['t']
    for s in (1, -1):
        o = (0, -s, 0); c = np.array([.012, s*.165, .665]); W = unit(J[IX['thigh_l']]*[1, s, 1]-J[IX['calf_l']]*[1, s, 1]); U = unit(np.array([1., 0, 0])-W*W[0]); kw = dict(lod=(.45, .25, .12)); pad('pocket', 't', c, U, W, (.165, .185), o, .0075, 'trouser', 10, 11, .007, .05, **kw); pad('pocket', 't', c+W*.088, U, W, (.172, .058), o, .0150, 'trouser', 10, 4, .002, .12, **kw); pad('pocket', 't', c+W*.066+U*.055, U, W, (.014, .014), o, .0185, 'black', 1, 1, lod=(0, 0, 0)); pad('pocket', 't', c+W*.066-U*.055, U, W, (.014, .014), o, .0185, 'black', 1, 1, lod=(0, 0, 0))
        pad('pocket', 't', (0, s*.085, .872), Y, Z, (.125, .052), back, .0035, 'trouser', 8, 4, .001, .15, lod=(.45, 0, 0)); g = Geo(); P2, n = zip(*[k.cast('t', (.004+.0*z, s*.6, z), o) for z in np.linspace(.95, .20, 56)]); band(g, np.array(P2)+np.array(n)*.0004, .009, .0016, 'trouser', n); k.geo('pocket', g, 't', lod=(.3, 0, 0), hard=0)
        P2, n = zip(*[k.cast('t', (.6, s*(.075+.075*q+.175*q), .955-.10*q), (-1, -s*.35*q, 0)) for q in np.linspace(0, 1, 12)]); g = Geo(); band(g, np.array(P2)+np.array(n)*.0006, .012, .0026, 'trouser', n); k.geo('pocket', g, 't', lod=(.4, 0, 0), hard=0)
    P2, n = zip(*[k.cast('t', (.6, .012+.018*max(0, (.845-z)/.03), z), front) for z in np.linspace(.96, .835, 16)]); g = Geo(); band(g, np.array(P2)+np.array(n)*.0005, .008, .002, 'trouser', n); k.geo('pocket', g, 't', lod=(.4, 0, 0), hard=0)
    # knitted cuffs and neck
    for q, s in (('l', 1), ('r', -1)):
        a, b = J[IX['lowerarm_'+q]], J[IX['hand_'+q]]; R = ringed(k, a, b+(b-a)*.02, (1, 0, 0), 132, .0042, ((.70, .010), (.735, .0085), (.76, .0035), (.80, .0015), (.86, .0005), (.92, 0.), (.965, .0008), (.985, .0004), (.985, -.0035), (.93, -.0045)), 44, .0011); v, F = lofted(R); k.put('jersey', v, F, 'rib', near_skin(k, v), lod=(.22, .08, .025), hard=0)
    R = []
    for z, x in ((1.522, .009), (1.533, .0065), (1.545, .0045), (1.558, .0035), (1.572, .0035), (1.584, .0042), (1.590, .0030), (1.590, -.001), (1.578, -.003)): P2, n = around(k, 'skin', z, 180, (-.012+.28*(z-1.52), 0), .0045+x, 4, .016); R.append(P2+n*(np.cos(np.arange(180)*TAU/3)*.0012)[:, None])
    v, F = lofted(R); k.put('jersey', v, F, 'rib', near_skin(k, v), lod=(.2, .08, .025), hard=0)
HC = np.array([.026, 0, 1.694])                                       # middle of the head
def scalp(k):
    """radius of the padded skull in every direction, as a function of the angle from the forehead over the crown and of the angle to the side"""
    a = np.radians(np.arange(-20, 261, 10)); l = np.radians(np.arange(-90, 91, 10)); D = np.array([[(math.cos(p)*math.cos(q), math.sin(q), math.sin(p)*math.cos(q)) for q in l] for p in a]); e = (np.abs(D/[.107, .083, .104])**2.25).sum(-1)**(-1/2.25); r = np.array([[np.linalg.norm(np.array((k.skin.ray_cast(Vector(HC+d*.4), Vector(-d))[0] or HC))-HC) for d in x] for x in D]); r[np.abs(np.degrees(l))[None].repeat(len(a), 0) > 66] = 0; r = np.maximum(e, np.where(r > .135, 0, r)+.0045)
    for _ in range(3): r[1:-1, 1:-1] = np.maximum(r[1:-1, 1:-1]*.7, (r[:-2, 1:-1]+r[2:, 1:-1]+r[1:-1, :-2]+r[1:-1, 2:]+2*r[1:-1, 1:-1])/6)
    def S(p, q, lift=0.):
        x, y = (np.degrees(p)+20)/10, (np.degrees(q)+90)/10; i, j = np.clip(np.floor(x).astype(int), 0, len(a)-2), np.clip(np.floor(y).astype(int), 0, len(l)-2); u, w = np.clip(x-i, 0, 1), np.clip(y-j, 0, 1); R = (r[i, j]*(1-u)+r[i+1, j]*u)*(1-w)+(r[i, j+1]*(1-u)+r[i+1, j+1]*u)*w; d = np.stack([np.cos(p)*np.cos(q), np.sin(q)*np.ones_like(p), np.sin(p)*np.cos(q)], -1); return HC+d*(R+lift)[..., None]
    return S
def shell(S, p0, p1, q1, lift, nu, nv, round_=20.):
    """hard shell between two angles over the head, with rolled rim and thickness"""
    q = np.radians(np.linspace(-q1, q1, nv+1)); c = np.clip((np.abs(np.degrees(q))-(q1-round_))/round_, 0, 1); c = 1-np.sqrt(1-c**2*.999); w = (p1-p0)*.30*c; t = np.linspace(0, 1, nu+1)[:, None]; P = np.radians(p0+w+(p1-p0-2*w)*t); Q = np.broadcast_to(q, P.shape); e = np.minimum(np.minimum(t, 1-t)*(p1-p0-2*w)*1.85, (q1-np.abs(np.degrees(Q)))*1.6+(0 if round_ else 9)); L = lift+.0014*ss(9., 5., e); O = S(P, Q, L); I = S(P, Q, L-.0042); m, n = O.shape[:2]; ix = np.arange(m*n).reshape(m, n); F = [tuple(map(int, f)) for f in np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4)]; b = [*ix[0], *ix[1:, -1], *ix[-1, -2::-1], *ix[-2:0, 0][::1]]; N = m*n; F += [(int(x), int(y), int(y)+N, int(x)+N) for x, y in zip(b, b[1:]+b[:1])]+[tuple(int(i)+N for i in f[::-1]) for f in F[:len(F)]]
    return np.concatenate([O.reshape(-1, 3), I.reshape(-1, 3)]), F
def patch(S, p, q, w, h, lift, n=(8, 8), rot=0.):
    """tape or velcro on the helmet: centre angles, size in metres"""
    a, b = np.meshgrid(np.linspace(-.5, .5, n[0]+1), np.linspace(-.5, .5, n[1]+1), indexing='ij'); x, y = a*w*math.cos(rot)-b*h*math.sin(rot), a*w*math.sin(rot)+b*h*math.cos(rot); X = S(np.radians(p)+y/.112, np.radians(q)+x/.100, np.full(a.shape, lift)); E = S(np.radians(p)+y/.112, np.radians(q)+x/.100, np.full(a.shape, lift-.0025)); m, c = X.shape[:2]; X[0], X[-1], X[:, 0], X[:, -1] = X[0], X[-1], X[:, 0], X[:, -1]; ix = np.arange(m*c).reshape(m, c); F = [tuple(map(int, f)) for f in np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4)]; b = [*ix[0], *ix[1:, -1], *ix[-1, -2::-1], *ix[-2:0:-1, 0]]; N = m*c
    return np.concatenate([X.reshape(-1, 3), E.reshape(-1, 3)]), F+[(int(x), int(y), int(y)+N, int(x)+N) for x, y in zip(b, b[1:]+b[:1])]
def helmet(k):
    """cranial: quilted cloth cap, two hard shells, ear defenders on spring clips, chin strap, tape, goggles, headset"""
    S = scalp(k); h = 'head'; kw = dict(fit='head'); D = np.radians
    p, q = np.meshgrid(D(np.linspace(11, 236, 61)), D(np.linspace(-80, 80, 41)), indexing='ij'); v = S(p, q, .0015+.0016*np.abs(np.sin(np.degrees(p)/7.5*math.pi/2))*np.abs(np.cos(np.degrees(q)/8*math.pi/2))); m, c = v.shape[:2]; ix = np.arange(m*c).reshape(m, c); F = np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4); k.put('cranial', v.reshape(-1, 3), [tuple(map(int, f)) for f in F], 'capcloth', h, lod=(.25, .10, .022), hard=0, **kw)
    g = Geo()
    for e in (0, -1): band(g, v[e]+(v[e]-HC)*.012, .012, .003, 'capcloth', v[e]-HC)
    band(g, S(D(np.full(17, 14.)), D(np.linspace(-78, 78, 17)), np.full(17, .004)), .022, .003, 'capcloth', S(D(np.full(17, 14.)), D(np.linspace(-78, 78, 17)), np.full(17, .1))-HC); k.geo('cranial', g, h, lod=(.4, 0, 0), **kw)
    for a in (shell(S, 20, 80, 66, .0095, 26, 34), shell(S, 101, 221, 66, .0095, 44, 34)): k.put('cranial', *a, 'cranial', h, lod=(.22, .10, .035), hard=50, **kw)
    g = Geo()
    for a, b in ((27, 34), (27, -34), (71, 40), (71, -40), (110, 42), (110, -42), (170, 52), (170, -52), (211, 30), (211, -30)):
        c = S(D(np.array([float(a)])), D(np.array([float(b)])), np.array([.0095]))[0]; n = Vector(c-HC).normalized()
        with g.at(M=Matrix.Translation(Vector(c)) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4()): g.lathe([(.0072, -.002), (.0072, .0012), (.0066, .0016), (.0040, .0016), (.0036, .0030), (.0022, .0038), (.0001, .0040)], 14, 'steelgear')
    k.geo('cranial', g, h, lod=(.35, 0, 0), **kw)
    for tag, a in (('hattape', patch(S, 52, 0, .098, .052, .0112, (12, 7))), ('hattape', patch(S, 152, 0, .100, .056, .0112, (12, 7))), ('hattapes', patch(S, 48, -14, .020, .092, .0112, (3, 12))), ('hattapes', patch(S, 48, 14, .020, .092, .0112, (3, 12))), ('hattapes', patch(S, 158, -14, .020, .130, .0112, (3, 14))), ('hattapes', patch(S, 158, 14, .020, .130, .0112, (3, 14)))): k.put(tag, *a, 'cracktape', h, lod=(.5, .2, .05), **kw)
    k.put('hatvelcro', *patch(S, 186, 0, .040, .034, .0115, (5, 4)), 'velcro', h, lod=(.5, 0, 0), **kw)
    for s in (1, -1):                                                       # ear defenders
        E = np.array([.016, s*.090, 1.664]); g = Geo()
        with g.at(tuple(E), rx=-s*math.pi/2):                                # local z points outward, x forward, y = s*down
            ring = lambda r, z, e=2.6, m=36: [(.039*r*np.sign(math.cos(t))*abs(math.cos(t))**(2/e), .052*r*np.sign(math.sin(t))*abs(math.sin(t))**(2/e), z) for t in [TAU*i/m for i in range(m)]]
            g.loft([ring(.80, -.006), ring(1.02, -.005), ring(1.10, .002), ring(1.10, .008), ring(1.02, .014), ring(.90, .015)], 'softblack'); g.loft([ring(.96, .013), ring(1.02, .015), ring(1.02, .021), ring(.985, .030), ring(.93, .039), ring(.82, .0465), ring(.62, .0515), ring(.35, .0535), ring(.05, .054)], 'earcup', True, True)
            g.loft([ring(1.035, .0165), ring(1.05, .0175), ring(1.05, .0205), ring(1.03, .0215)], 'earcup', False, False)
            g.cyl((0, 0, .050), (0, 0, .0575), .0085, None, 16, 'steelgear'); g.cyl((0, 0, .057), (0, 0, .0595), .0045, None, 10, 'steelgear'); g.tube([(.0, -s*.082, .010), (.014, -s*.066, .030), (.021, -s*.040, .050), (.014, -s*.012, .0555), (0, 0, .0565), (-.014, -s*.012, .0555), (-.021, -s*.040, .050), (-.014, -s*.066, .030), (0, -s*.082, .010)], .0016, 6, 'steelgear'); g.cbox((0, -s*.082, .008), (.020, .020, .005), 'steelgear')
        k.geo('cranial', g, h, lod=(.28, .12, .035), **kw)
    g = Geo(); P = [S(D(np.array([90.])), D(np.array([float(q)])), np.array([.006]))[0] for q in np.linspace(-68, 68, 15)]; g.tube([(.016, -.104, 1.706)]+P+[(.016, .104, 1.706)], .0024, 7, 'black'); g.tube([P[8]*1+np.array([.006, 0, .001]), P[10]+[.008, 0, .001], P[12]+[.006, 0, .002]], .0018, 5, 'redcord'); k.geo('cranial', g, h, lod=(.3, 0, 0), **kw)
    # chin strap
    way = np.array([(.022, .094, 1.640), (.040, .083, 1.606), (.064, .066, 1.580), (.086, .036, 1.563), (.093, 0, 1.557)]); way = spline(np.vstack([way, way[-2::-1]*[1, -1, 1]]), 40); Q, N = [], []
    for p in way: c, n, _, d = k.skin.find_nearest(Vector(p)); c, n = np.array(c), np.array(n); Q.append(c+n*.0035 if (p-c)@n < .0035 else p); N.append(n if d < .02 else unit(p-HC))
    Q = np.array(Q); Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4; g = Geo(); band(g, Q, .020, .0024, 'capcloth', np.array(N)); band(g, Q[6:13]+np.array(N)[6:13]*.003, .024, .002, 'velcro', np.array(N)[6:13]); k.geo('cranial', g, h, lod=(.35, .15, 0), hard=50, **kw)
    for up in (0, 1): goggles(k, S, up, h)
    # headset: boom microphone on the left cup, radio box behind it
    g = Geo(); g.tube(spline([(.030, .132, 1.652), (.060, .118, 1.634), (.100, .086, 1.612), (.134, .046, 1.605), (.147, .018, 1.608)], 16), .0024, 7, 'black'); g.ball((.148, .010, 1.609), .0125, 14, 'softblack', sq=1.15); g.cyl((.030, .128, 1.652), (.030, .139, 1.652), .010, None, 14, 'black'); k.geo('mic', g, h, lod=(.35, .15, 0), **kw)
    g = Geo(); g.cbox((-.022, .118, 1.668), (.022, .020, .052), 'plastic'); g.cyl((-.024, .122, 1.694), (-.030, .124, 1.780), .0032, .0022, 8, 'black'); g.cbox((-.022, .1285, 1.676), (.012, .002, .020), 'greydark'); k.geo('mic', g, h, lod=(.5, .2, 0), **kw)
def goggles(k, S, up, h):
    """one-lens goggles with rubber frame, foam and broad strap; over the eyes or pushed up on the front shell"""
    tag = 'gogup' if up else 'gogon'; C0 = np.array([.046, 0, 1.690]); m = 56; T = np.arange(m)*TAU/m; e = 3.4
    def at(th, z, r, dz=0.): z = z+dz; a = .098+r; b = .086+r; return np.stack([C0[0]+a*np.cos(th), b*np.sin(th), C0[2]+z], -1)
    th = 1.10*np.sign(np.cos(T))*np.abs(np.cos(T))**(2/e); z = .034*np.sign(np.sin(T))*np.abs(np.sin(T))**(2/e); z = np.where(z < 0, z+.016*np.exp(-(th/.17)**2), z); z = z-.0055*np.abs(th)**2
    sec = lambda w, r: at(th*(1-w/ .098/1.10), z*(1-w/.034)-0*z, r); R = [sec(-.001, -.034 if not up else -.020), sec(-.006, -.012), sec(-.0055, .002), sec(-.002, .0065), sec(.004, .0065), sec(.006, .003), sec(.0062, -.003)]
    v, F = lofted([np.array(r) for r in R]); foam, FF = lofted([R[0], R[1]]); a, b = np.meshgrid(np.linspace(-1, 1, 29), np.linspace(-1, 1, 11), indexing='ij'); s = np.sqrt(np.maximum(1-np.abs(b)**e*.0, 0)); lt = 1.10*.945*a*s; lz = .0275*b; lz = np.where(b < 0, lz+.015*np.exp(-(lt/.18)**2)*-b, lz)-.0055*lt**2; X = at(lt, lz, .0005); i = np.arange(X.shape[0]*X.shape[1]).reshape(X.shape[:2]); LF = [tuple(map(int, f)) for f in np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)]; X = X.reshape(-1, 3)
    side = [at(np.array(s*1.14), np.array(-.006), 0.) for s in (1, -1)]; Q = np.array(Matrix.Rotation(-rad(46), 3, 'Y')) if up else np.eye(3); mv_ = lambda p: (np.asarray(p)-HC)@Q.T*(1.0 if not up else 1.)+HC+(np.array([.006, 0, .012]) if up else 0); g = Geo(); ends = [mv_(p) for p in side]
    for s, p in zip((1, -1), ends): M = Matrix.Translation(Vector(p)) @ Matrix.Rotation(s*1.35, 4, 'Z') @ Matrix.Rotation(-rad(46) if up else 0, 4, 'Y'); [None for _ in (0,)]; g.add([tuple(M @ Vector(q)) for q in ((-.010, -.004, -.016), (.006, -.004, -.016), (.006, .005, -.014), (-.010, .005, -.014), (-.010, -.004, .016), (.006, -.004, .016), (.006, .005, .014), (-.010, .005, .014))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'softblack')
    way = spline([ends[0]*1., *([(.040, .100, 1.752), (-.030, .096, 1.750), (-.085, .055, 1.728), (-.104, 0, 1.716)] if not up else [(.010, .100, 1.752), (-.045, .092, 1.742), (-.092, .050, 1.722), (-.106, 0, 1.712)]), *([(-.085, -.055, 1.728), (-.030, -.096, 1.750), (.040, -.100, 1.752)] if not up else [(-.092, -.050, 1.722), (-.045, -.092, 1.742), (.010, -.100, 1.752)]), ends[1]*1.], 72); W, N = [], []
    for p in way: d = p-HC; r = np.linalg.norm(d); d = d/r; ph, qh = math.atan2(d[2], d[0]) % TAU, math.asin(d[1]); ph = ph-TAU if ph > math.radians(300) else ph; W.append(S(np.array([ph]), np.array([qh]), np.array([.0125]))[0] if abs(d[0]) < .80 or d[0] < 0 else p); N.append(d)
    W, N = np.array(W), np.array(N); W[0], W[-1] = way[0], way[-1]
    for _ in range(4): W[1:-1] = (W[:-2]+2*W[1:-1]+W[2:])/4
    band(g, W, .036, .0022, 'elastic', N); band(g, W[52:57]+N[52:57]*.0026, .040, .003, 'plastic', N[52:57]); kw = dict(fit='head'); k.geo(tag, g, h, lod=(.4, .18, .06), hard=50, **kw); k.put(tag, mv_(v), F, 'softblack', h, lod=(.3, .16, .04), hard=45, **kw); k.put(tag, mv_(X), LF, 'lens', h, lod=(.4, .12, .05), hard=0, **kw)
def feet(k):
    """steel-toe boots: contour-line upper, welt, lugged sole, seams, tongue and laces"""
    J = k.J; n = 44; hx = -.094; d = 1
    #        height, heel, front, half width, middle of the foot (sideways), how square the front is
    C = [(.020, -.090, .214, .0520, .001, 2.6), (.030, -.0930, .2165, .0535, .001, 2.6), (.042, -.0935, .2165, .0535, .001, 2.6), (.054, -.0920, .2145, .0520, .001, 2.5), (.064, -.0895, .2085, .0485, .001, 2.4), (.0705, -.0875, .1975, .0440, .001, 2.3), (.0745, -.0860, .1820, .0405, .0, 2.2), (.0790, -.0845, .1600, .0380, -.001, 2.1), (.0855, -.0820, .1350, .0365, -.002, 2.), (.0945, -.0785, .1090, .0355, -.002, 2.), (.1060, -.0750, .0880, .0355, -.002, 2.), (.1190, -.0720, .0715, .0365, -.001, 2.), (.1330, -.0700, .0610, .0390, 0., 2.), (.1500, -.0690, .0545, .0430, .001, 2.), (.1700, -.0695, .0510, .0460, .002, 2.), (.1900, -.0710, .0495, .0480, .003, 2.), (.2100, -.0730, .0490, .0495, .004, 2.), (.2220, -.0725, .0485, .0490, .004, 2.), (.2220, -.0680, .0440, .0450, .004, 2.), (.2050, -.0660, .0430, .0440, .004, 2.)]
    def ring(z, x0, x1, w, y, e, m=n, s=1):
        """outline at one height; the ball of the foot is the widest place, the waist is drawn in"""
        a = np.arange(m)*TAU/m; c, q = np.cos(a), np.sin(a); mid = (x0+x1)/2; h = (x1-x0)/2; x = mid+h*np.sign(c)*np.abs(c)**(2/e); u = np.clip((x-x0)/(x1-x0), 0, 1); f = (.80+.20*np.cos(TAU*(u-.72))+.05*np.cos(TAU*2*(u-.70))) if z < .10 else 1.; f = f*(1-ss(.10, .07, z))+np.ones_like(u)*ss(.10, .07, z)*0+f*ss(.10, .07, z) if np.ndim(f) else f; x = x+.027*max(0, z-.095); yy = np.sign(q)*np.abs(q)**(2/2.25)*w*f+y-.102*max(0, z-.095)+(.012*np.sin(math.pi*u)*-1*ss(.09, .05, z)); return np.stack([x, s*yy, np.full(m, z)], 1)
    for q, s in (('l', 1), ('r', -1)):
        o = J[IX['foot_'+q]]*[1, 1, 0]+[.011, s*.0065, 0]; R = [ring(*c, s=1)*[1, s, 1]+o for c in C]; v, F = lofted(R); F = [f[::s] for f in F]
        def wt(p):
            p = np.asarray(p); w = np.zeros((len(p), NB)); up = ss(.085, .150, p[:, 2]); toe = ss(.095, .145, p[:, 0]-J[IX['foot_'+q]][0]); w[:, IX['calf_'+q]] = up; w[:, IX['foot_'+q]] = (1-up)*(1-toe); w[:, IX['ball_'+q]] = (1-up)*toe; return w
        x = v-o; v = v+normals(v, tri(F))*((.0022*ss(.006, .0, .150-.10*np.abs(x[:, 1])-x[:, 0]))*(x[:, 2] > .03))[:, None]; kw = dict(fit='foot_'+q); k.put('boot', v, F, 'boot', wt(v), lod=(.40, .16, .075), hard=60, **kw)
        # sole: welt, midsole and lugs, heel block
        a = [ring(z, x0, x1, w, .001, e, 88) for z, x0, x1, w, e in ((.0225, -.0965, .2185, .0555, 2.6), (.0225, -.0985, .2205, .0575, 2.6), (.0155, -.0985, .2205, .0575, 2.6), (.0140, -.0975, .2195, .0565, 2.6))]; b = ring(.0140, -.0975, .2190, .0560, .001, 2.6, 88); lug = np.where(np.arange(88)//2 % 2, 1., .965)[:, None]; c0 = np.array([.06, 0, 0]); low = (b-c0)*[1, 1, 0]*lug+c0; a += [low+[0, 0, .0125], low+[0, 0, .0]]; arch = ss(.0, .018, a[-1][:, 0]+.030)*ss(.060, .040, a[-1][:, 0]); a[-1][:, 2] += .0095*arch; a[-1][:, 2] += .010*ss(.165, .225, a[-1][:, 0]); a[-2][:, 2] += .004*ss(.165, .225, a[-2][:, 0]); a.append(a[-1]*[.5, .5, 1]+[.03, 0, 0]); v2, F2 = lofted([r*[1, s, 1]+o for r in a]); F2 = [f[::-s] for f in F2]; k.put('boot', v2, F2, 'rubber', wt(v2), lod=(.30, .12, .06), hard=40, **kw)
        # tongue, eyelet rows, laces, pull tab, seams
        top = lambda z: float(np.interp(z, [c[0] for c in C[4:17]], [c[2] for c in C[4:17]])); g = Geo(); zs = np.linspace(.0865, .205, 8); wd = lambda z: .0155+.008*ss(.08, .2, z); face = lambda z, y, l: np.array([top(z)-(abs(y)/.040)**2*.012+l*ss(.075, .13, z)+.027*max(0, z-.095), y-.102*max(0, z-.095), z+l*(1-ss(.075, .13, z))])
        with g.at(tuple(o), sc=(1, s, 1)):
            for t in (1, -1): band(g, [face(z, t*(wd(z)+.0045), .0012) for z in np.linspace(.0835, .214, 14)], .015, .0022, 'boot', [face(z, t*wd(z), .1)-face(z, t*wd(z), 0) for z in np.linspace(.0835, .214, 14)])
            band(g, [face(z, 0, .0015) for z in np.linspace(.0835, .222, 14)], .024, .0020, 'boot', [face(z, 0, .1)-face(z, 0, 0) for z in np.linspace(.0835, .222, 14)])
            for i, z in enumerate(zs):
                y = wd(z); P = [face(z, -y, .0045), face(z, -y*.5, .0072), face(z, 0, .0080), face(z, y*.5, .0072), face(z, y, .0045)]; g.tube(P, .0021, 6, 'lace')
                if i < len(zs)-1: z2 = zs[i+1]; [g.tube([face(z, t*y, .0050), face((z+z2)/2, 0, .0098), face(z2, -t*wd(z2), .0050)], .0021, 6, 'lace') for t in (1, -1)]
                for t in (1, -1): p = face(z, t*(y+.0025), .0040); g.ball(tuple(p), .0030, 8, 'steelgear')
            k0 = face(.205, 0, .010)
            for t in (1, -1): g.tube([k0, k0+[.012, t*.012, .008], k0+[.010, t*.026, -.004], k0+[.006, t*.014, -.012], k0], .0020, 6, 'lace'); g.tube([k0, k0+[.010, t*.010, -.014], k0+[.006, t*.016, -.036]], .0020, 6, 'lace')
        kv = np.array(g.v); w = wt(kv); k.put('boot', kv, g.f, list(g.m), w, lod=(.20, 0, 0), hard=50, **kw); k.solid('boot', v, F); g = Geo(); S = lambda P, out: list(zip(*[k.cast('boot', o+np.array([x, s*y, z])+np.array(d_)*.12*[1, s, 1], -np.array(d_, float)*[1, s, 1]) for (x, y, z), d_ in zip(P, out)]))
        u = np.linspace(-1, 1, 23); lines = [([(.158-.030*a*a, .055*a, .055) for a in u], [(0, .75*a, 1.02-.75*abs(a)) for a in u])]          # toe cap, then on both sides: quarter, heel counter, ankle panel
        for t in (1, -1): b_ = np.linspace(0, 1, 16); lines += [([(.112-.062*b*(1-.3*b), t*.02, .082-.052*b) for b in b_], [(.1, t, .35*(1-b)) for b in b_]), ([(-.030-.045*b**1.5, t*.02, .030+.062*b) for b in b_], [(0, t, 0) for b in b_]), ([(.050-.105*b, t*.01, .125+.012*math.sin(b*3.1)) for b in b_], [(0, t, 0) for b in b_])]
        for P, out in lines:
            for sh in (0, .0036): Q, N = S([(x-sh, y, z) for x, y, z in P], out); Q, N = np.array(Q), np.array(N); g.tube(Q+N*.0003, .0010, 5, 'boot')
        Q, N = S(*lines[0]); band(g, np.array(Q)-np.array([.0075, 0, 0]), .012, .0011, 'boot', np.array(N)); R = np.concatenate([ring(*C[16], s=1), ring(*C[16], s=1)[:1]])*[1, s, 1]+o; g.tube(R-[0, 0, .004], .0055, 8, 'boot'); g.tube(R-[0, 0, .013], .0048, 8, 'boot'); kv = np.array(g.v); k.put('boot', kv, g.f, list(g.m), wt(kv), lod=(.25, 0, 0), hard=0, **kw)
def hands(k):
    """flight-deck gloves cut from the hand itself: padded palm and knuckles, seams along the fingers, cuff with strap; wrist watch on the left"""
    V, J, W = k.V, k.J, k.W; dom = W.argmax(1)
    for q, s in (('l', 1), ('r', -1)):
        a, b = J[IX['lowerarm_'+q]], J[IX['hand_'+q]]; ax = unit(b-a); ids = [IX['hand_'+q]]+[i for x, i in IX.items() if x[:-5] in FING and x[-1] == q]; F = [f for f in k.G['body'] if (np.isin(dom[f], ids).mean() > .4 or np.isin(dom[f], [IX['lowerarm_'+q]]).any()) and ((V[f]-b)@ax).min() > -.050]; u, F = pick(V, F); v = V[u]; w = W[u]
        n = normals(v, tri(F)); d = unit(J[IX['middle_01_'+q]]-b); ac = unit(J[IX['index_01_'+q]]-J[IX['pinky_01_'+q]]); pn = unit(np.cross(d, ac))*s; v = v+n*.0022; v1, F1 = subdivide(v, F, 1); i, r = near(v1, v, 4); w1 = np.einsum('nk,nkb->nb', r, w[i]); n = normals(v1, tri(F1)); back = -(n@pn); al = (v1-b)@d; fin = np.isin(w1.argmax(1), ids[1:]); jt = np.array([J[IX['%s_0%d_%s' % (f, m, q)]] for f in FING for m in (2, 3)]); dj = np.sqrt(((v1[:, None]-jt[None])**2).sum(2)).min(1); kn = np.array([J[IX['%s_01_%s' % (f, q)]] for f in FING[1:]]); dk = np.sqrt(((v1[:, None]-kn[None])**2).sum(2)).min(1)
        rel = .0011*ss(.16, .02, np.abs(back))*fin-.0010*np.exp(-(dj/.0045)**2)*(back > .2)+.0013*np.exp(-(dj/.010)**2)*(back > .2)+.0032*ss(.022, .013, dk)*ss(.25, .6, back)+.0016*ss(-.35, -.6, back)*ss(.012, .02, al)*~fin+.0008*noise(v1*260, 3)*(1-fin*.4); v1 = v1+n*rel[:, None]
        t = tri(F1); tn = np.stack([ss(-.15, -.5, back)*ss(.0, .012, al), .8*np.exp(-(dj/.004)**2)*(back > .1)+.5*ss(.10, .02, np.abs(back))*fin], 1); k.put('glove', v1, [tuple(map(int, f)) for f in t], 'glove', w1, fit='near', lod=(.16, .045, .014), hard=0, tone=tn)
        k.solid('hand', v1, t); g = Geo(); kp = [J[IX['%s_01_%s' % (f, q)]] for f in FING[1:]]                          # knuckle guard: four ribs on a pad
        for x0, wdt, th, m_ in ((.0, .050, .0022, 'glovepad'), (-.018, .0055, .0040, 'glovepad'), (-.006, .0055, .0044, 'glovepad'), (.006, .0055, .0044, 'glovepad'), (.018, .0055, .0040, 'glovepad')):
            P, N = zip(*[k.cast('hand', c_-pn*.05+d*(x0-.008), pn) for c_ in spline([kp[0]+ac*.003, *kp, kp[-1]-ac*.003], 18)]); band(g, np.array(P), wdt*(.62 if x0 == 0 else 1), th, m_, np.array(N))
        kv = np.array(g.v); i, r = near(kv, v1, 6); k.put('glove', kv, g.f, list(g.m), np.einsum('nk,nkb->nb', r, w1[i]), fit='near', lod=(.3, 0, 0), hard=55)
        R = ringed(k, a, b+(b-a)*.09, (1, 0, 0), 40, .0052, ((.815, -.004), (.815, .0008), (.83, .0016), (.90, .0010), (.955, .0010), (.985, .0024), (1., .0020), (1., -.002)), smooth=3); vv, FF = lofted(R); k.put('glove', vv, FF, 'glove', near_skin(k, vv, n=8)*0+np.eye(NB)[IX['hand_'+q]]*ss(-.035, .012, (vv-b)@ax)[:, None]+np.eye(NB)[IX['lowerarm_'+q]]*(1-ss(-.035, .012, (vv-b)@ax))[:, None], fit='near', lod=(.4, .16, .05), hard=45)
        R = np.array(ringed(k, a, b+(b-a)*.09, (1, 0, 0), 36, .0068, ((.895, 0),), smooth=3)[0]); g = Geo(); c = R.mean(0); band(g, R, .021, .0022, 'velcro', R-c, True); kb = lambda p: np.eye(NB)[IX['hand_'+q]]*ss(-.035, .012, (np.asarray(p)-b)@ax)[:, None]+np.eye(NB)[IX['lowerarm_'+q]]*(1-ss(-.035, .012, (np.asarray(p)-b)@ax))[:, None]; k.put('glove', np.array(g.v), g.f, list(g.m), kb(np.array(g.v)), fit='near', lod=(.4, 0, 0))
        if s > 0:                                                           # watch over the cuff
            R = np.array(ringed(k, a, b, (1, 0, 0), 40, .0118, ((.795, 0),), smooth=3)[0]); c = R.mean(0); g = Geo(); band(g, R, .020, .0026, 'softblack', R-c, True); i = int(np.argmax((R-c)@unit(-pn))); p = R[i]; nn = unit(p-c)
            with g.at(M=Matrix.Translation(Vector(p+nn*.003)) @ Vector(nn).to_track_quat('Z', 'Y').to_matrix().to_4x4()): g.lathe([(.0180, 0), (.0200, .002), (.0200, .0075), (.0175, .0095), (.0160, .0095)], 28, 'plastic', True, False); g.lathe([(.0160, .0085), (.0001, .0085)], 28, 'watchface', False, False); g.cyl((.021, 0, .005), (.0245, 0, .005), .0025, None, 8, 'steelgear')
            k.put('watch', np.array(g.v), g.f, list(g.m), np.tile(np.eye(NB)[IX['lowerarm_l']], (len(g.v), 1)), fit='near', lod=(.3, .15, 0))
def belt(k):
    """web belt with radio, tool pouch, light and signal wands, all hanging on the hips"""
    J = k.J; P, N = around(k, 't', .948, 72, (0, 0), .0035, 5, .012); hip = near_skin(k, P, [('thigh_l', .12), ('thigh_r', .12), ('spine_01', .5)], 12); B = lambda p: near_skin(k, np.asarray(p), [('thigh_l', .12), ('thigh_r', .12), ('spine_01', .5)], 12); g = Geo(); band(g, P, .050, .0036, 'strapblack', N, True); k.put('belt', np.array(g.v), g.f, list(g.m), B(g.v), lod=(.35, .3, .1), hard=50)
    def hang(tag, a, z, lod, fn, tilt=0., out=.004, **kw):
        i = int(round((math.radians(a) % TAU)/TAU*72)) % 72; p = P[i]+N[i]*(.0036+out); g = Geo()
        with g.at((p[0], p[1], p[2]+z), rz=math.atan2(N[i][1], N[i][0]), ry=tilt): fn(g)
        w = np.tile(hip[i], (len(g.v), 1)); k.put(tag, np.array(g.v), g.f, list(g.m), w, lod=lod, **kw)
    def soft(g, x, y, z, m, e=5.):
        """stuffed box: x outward from the belt, y wide, z high, top at 0"""
        R = []
        for t, s in ((0, .86), (.02, .97), (.12, 1.), (.5, 1.03), (.86, 1.), (.97, .95), (1., .82)):
            A = np.arange(28)*TAU/28; c, q = np.cos(A), np.sin(A); R.append([(x/2+x/2*s*np.sign(a)*abs(a)**(2/e), y/2*s*np.sign(b)*abs(b)**(2/e), -z*t) for a, b in zip(c, q)])
        g.loft(R, m)
    def pouch(g): soft(g, .046, .118, .138, 'leather'); band(g, [(.004, 0, .006), (.030, 0, .008), (.0500, 0, -.004), (.0515, 0, -.040), (.0505, 0, -.070)], .124, .0032, 'leather', [(0, 0, 1), (.2, 0, 1), (1, 0, .6), (1, 0, 0), (1, 0, 0)]); g.cyl((.0525, 0, -.058), (.0565, 0, -.058), .0065, None, 14, 'steelgear'); g.tube([(.020, .050, .005), (.022, .052, .030), (.030, .050, .052)], .0065, 8, 'steelgear'); g.tube([(.026, .030, .004), (.028, .030, .040)], .0085, 10, 'redbead'); g.tube([(.018, .008, .004), (.018, .010, .030)], .0055, 8, 'steelgear')
    def radio(g):
        soft(g, .040, .064, .112, 'gearblack'); g.cbox((.020, 0, .022), (.032, .056, .050), 'plastic'); g.cyl((.014, .014, .046), (.014, .014, .060), .0068, None, 14, 'plastic'); g.cyl((.028, .002, .046), (.028, .002, .056), .0050, None, 12, 'orangeplastic'); g.tube([(.018, -.018, .046), (.018, -.018, .070), (.012, -.020, .165), (.004, -.022, .215)], .0042, 8, 'softblack'); band(g, [(.0, 0, -.030), (.041, 0, -.028), (.0425, 0, -.036)], .030, .002, 'strapblack', [(0, 0, 1), (.5, 0, 1), (1, 0, 0)]); g.cbox((.0375, 0, .020), (.003, .040, .028), 'greydark')
    def cord(g): T = np.linspace(0, 1, 150); g.tube([(.018+.022*math.sin(t*3.1)-.012*t+.0060*math.cos(t*TAU*14), .004+.016*t+.0060*math.sin(t*TAU*14), .040+.105*t) for t in T], .0016, 5, 'black')
    def light(g): g.cyl((.020, 0, .020), (.020, 0, -.090), .0150, None, 18, 'plastic'); g.lathe([(.015, .020), (.021, .030), (.021, .052), (.018, .054)], 18, 'plastic') if 0 else None; g.cyl((.020, 0, .020), (.020, 0, .030), .0150, .0205, 18, 'plastic'); g.cyl((.020, 0, .030), (.020, 0, .050), .0205, None, 18, 'plastic'); g.cyl((.020, 0, .0495), (.020, 0, .0510), .0175, None, 18, 'clearplastic'); band(g, [(.0, .018, -.020), (.022, .0185, -.020), (.0385, 0, -.020), (.022, -.0185, -.020), (0, -.018, -.020)], .030, .002, 'strapblack', [(0, 1, 0), (.5, 1, 0), (1, 0, 0), (.5, -1, 0), (0, -1, 0)])
    def wands(g):
        soft(g, .050, .062, .085, 'gearblack')
        for y in (.015, -.015): g.cyl((.024, y, -.05), (.024, y, .062), .0150, None, 16, 'plastic'); g.cyl((.024, y, .062), (.024, y, .070), .0190, None, 16, 'plastic'); g.cyl((.024, y, .070), (.026, y*1.1, .235), .0180, .0105, 16, 'wandlens'); g.ball((.026, y*1.1, .235), .0105, 12, 'wandlens', 0.)
    hang('pouch', -112, -.006, (.35, .22, .12), pouch); hang('radio', 118, -.012, (.4, .22, .12), radio, .05); hang('radio', 104, -.012, (.10, 0, 0), cord, hard=0); hang('light', 62, -.006, (.35, .2, 0), light); hang('wands', -62, -.010, (.35, .2, .15), wands, .06)
def extras(k):
    """knee pads, tie-down chains, neck gaiter and face mask, sound-powered phone, hair under the helmet"""
    J = k.J; h = 'head'
    for q, s in (('l', 1), ('r', -1)):
        kn = J[IX['calf_'+q]]; W = unit(J[IX['thigh_'+q]]-J[IX['foot_'+q]]); X = unit(np.array([1., s*.05, 0])-W*W[0]); Y = np.cross(W, X); w = np.zeros(NB); w[IX['thigh_'+q]] = .42; w[IX['calf_'+q]] = .58; p, n = k.cast('t', kn+X*.4-W*.012, -X); g = Geo(); a, b = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(-1, 1, 17), indexing='ij'); r2 = np.abs(a)**3.2+np.abs(b)**3.2; c = np.minimum(1, r2)**.5; a2, b2 = a*(1-.16*np.abs(b)**3), b*(1-.12*np.abs(a)**3)
        for lift, sc, m, th in ((.004, 1.14, 'gearblack', .012), (.015, .94, 'plastic', .010)):
            Q = p+X*(lift+th*(1-(np.maximum(np.abs(a), np.abs(b))**6))-.062*(a2*sc)**2*.62-.030*(b2*sc)**2*.7)[..., None]+Y*(a2*sc*.068)[..., None]+W*(b2*sc*.088)[..., None]; i = np.arange(a.size).reshape(a.shape); F = [tuple(map(int, f)) for f in np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)]; k.put('kneepad', Q.reshape(-1, 3), F, m, ('t', p), lod=(.4, .15, .1), hard=0)
        for z in (-.045, .055):
            R, N = [], []
            for t in np.linspace(-2.5, 2.5, 26): d = X*math.cos(t)+Y*math.sin(t); c0 = kn+W*(z-.012); q_, n_ = k.cast('t', c0+d*.13, -d); q_ = q_ if np.linalg.norm(q_-c0) < .125 else c0+d*.098; R.append(q_+d*.002); N.append(d)
            band(g, R, .026, .0022, 'strapblack', N)
        k.geo('kneepad', g, 't', lod=(.4, .2, 0), hard=50)
    # chains: each loop runs over one shoulder and down to the other hip, real links, each link rigid on the coat
    for tag, s, z1, sw in (('chain', 1, 1.03, .0), ('chain', 1, .985, .022), ('chain2', -1, 1.01, .0)):
        way = []
        for y, z, d in [(s*(.118-.022*sw/.022), 1.50, 'f'), (s*.098, 1.42, 'f'), (s*.066, 1.33, 'f'), (s*.020, 1.23, 'f'), (-s*.045, 1.13, 'f'), (-s*.110, z1+.045, 'f'), (-s*.170, z1, 's'), (-s*.165, z1-.005, 'r'), (-s*.100, z1+.055, 'b'), (-s*.040, 1.14, 'b'), (s*.020, 1.25, 'b'), (s*.066, 1.36, 'b'), (s*.100, 1.45, 'b'), (s*(.128), 1.505, 'b')]:
            o = {'f': (.5, y, z), 'b': (-.5, y, z), 's': (.10, -s*.5, z), 'r': (-.09, -s*.5, z)}[d]; t = {'f': (-1, 0, 0), 'b': (1, 0, 0), 's': (-.1, s, 0), 'r': (.1, s, 0)}[d]; p, n = k.cast('v', o, t); way.append(p+n*(.013+sw*.4))
        p, n = k.cast('v', (-.005, s*(.128-sw), 1.9), (0, 0, -1)); way.append(p+n*(.012+sw*.4)); C = spline(way+way[:1], 420); C[:, 2] -= sw*.6*np.sin(np.linspace(0, TAU, 420))**2
        for j in range(3): X, near_ = C.copy(), None
        for i in range(0, 420): c_, n_, _, d_ = k.bv['v'].find_nearest(Vector(C[i])); c_, n_ = np.array(c_), np.array(n_); C[i] = c_+n_*max(d_, .011+sw*.3) if (C[i]-c_)@n_ >= 0 else c_+n_*(.011+sw*.3)
        for _ in range(3): C = (np.roll(C, 1, 0)+2*C+np.roll(C, -1, 0))/4
        g = Geo(); g.links(C.tolist(), .0062, 'chain', pitch=.0270); m = 40 if k.d == 2 else 40; v = np.array(g.v); per = 40; L = len(v)//per
        si, sww = k.stick('v', v.reshape(L, per, 3).mean(1)); w = np.repeat(np.einsum('nk,nkb->nb', sww, k.g['v'].w[si]), per, 0); r = (1., .30, .11, 0.)[{2: 0, 1: 1, 0: 2, 'g': 3}[k.d]]
        if r:
            t = tri(g.f)
            if r < 1:                                                      # far away a link is a small three-sided ring
                g = Geo(); [g.links(C.tolist(), .0066, 'chain', pitch=.0270 if r > .2 else .054, arc=2 if r > .2 else 1, sec=3)]; v = np.array(g.v); per = {.30: 18, .11: 12}[r]; L = len(v)//per; si, sww = k.stick('v', v.reshape(L, per, 3).mean(1)); w = np.repeat(np.einsum('nk,nkb->nb', sww, k.g['v'].w[si]), per, 0); t = tri(g.f)
            k.P.append(dict(tag=tag, mat='chain', v=v, f=t, w=w, si=np.repeat(si, per, 0)+k.off['v'], sw=np.repeat(sww, per, 0), fit='cloth', uv=boxmap(v, t), flut=np.zeros(len(v)), tone=np.zeros((len(v), 2))))
        if sw == 0:                                                         # tensioner with hook at the hip
            e = way[6]; g = Geo(); col = 'redbead' if s > 0 else 'yellowmetal'
            with g.at(tuple(e+np.array([.006, -s*.012, -.075])), rz=-s*.5): g.cyl((0, 0, -.095), (0, 0, .060), .0165, None, 16, col); g.cyl((0, 0, .060), (0, 0, .074), .0200, None, 6, 'steelgear'); g.cyl((0, 0, -.104), (0, 0, -.095), .0195, None, 16, 'steelgear'); g.tube([(0, 0, .072), (0, 0, .100), (.012, 0, .118), (.026, 0, .110), (.027, 0, .090)], .0062, 8, 'steelgear'); g.cyl((0, 0, -.104), (0, 0, -.140), .0085, None, 10, 'steelgear'); g.tube([(0, 0, -.140), (.004, 0, -.158), (.022, 0, -.170), (.034, 0, -.154), (.030, 0, -.138)], .0070, 8, 'steelgear')
            k.geo(tag, g, ('v', e), lod=(.35, .15, 0))
    # knitted tube round the neck, worn low or drawn up over the nose
    V, G = k.V, k.G; F = [f for f in G['body'] if 1.525 < V[f].mean(0)[2] < 1.662 and (V[f].mean(0)[0] > -.075) and (abs(V[f].mean(0)[1]) < .088)]; F = [f for f in F if not (V[f].mean(0)[2] > 1.60 and V[f].mean(0)[0] < .035)]; u, F = pick(V, F); v = V[u]
    lo = Geo(); R = []
    for z, x, d in ((1.507, .024, .012), (1.514, .022, .014), (1.521, .019, .016), (1.530, .014, .018), (1.541, .0155, .020), (1.552, .0125, .022), (1.562, .0150, .024), (1.573, .0120, .025), (1.583, .0140, .026), (1.592, .0115, .026), (1.597, .0085, .026), (1.592, .006, .026)): P, N = around(k, 'skin', z, 90, (-.010+.28*(z-1.52), 0), x, 5, d); A = np.arange(90)*TAU/90; P[:, 2] += .0035*np.sin(3*A+z*90)+.002*np.sin(7*A-z*160); R.append(P+N*(.0022*np.sin(5*A+z*200))[:, None])
    v2, F2 = lofted(R); k.put('scarf', v2, F2, 'knitcloth', near_skin(k, v2, n=10), lod=(.4, .15, .1), hard=0)
    R = []; ph = np.radians(np.linspace(-108, 108, 49))
    for z, w0, c0, bulge in ((1.668, .0, .064, .0), (1.660, .0, .060, .0025), (1.646, .0, .056, .003), (1.630, .0, .050, .0035), (1.612, .0, .046, .004), (1.594, .0, .042, .004), (1.576, .0, .036, .005), (1.558, 0, .026, .007), (1.543, 0, .016, .009), (1.530, 0, .008, .012)):
        P = []
        for t in ph:
            d = np.array([math.cos(t), math.sin(t), 0]); zz = z-.030*(1-math.cos(t)) if z > 1.64 else z-.018*(1-math.cos(t))*ss(1.53, 1.64, z); o = np.array([c0-.02, 0, zz]); q_, n_ = k.cast('skin', o+d*.25, -d); r = min(np.linalg.norm(q_-o), .150); P.append(r)
        P = np.array(P)
        for _ in range(7): P = np.maximum(P*.9+.1*(np.roll(P, 1)+np.roll(P, -1))/2, np.convolve(np.pad(P, 2, 'edge'), [.06, .24, .40, .24, .06], 'valid'))
        zz = np.where(z > 1.64, z-.030*(1-np.cos(ph)), z-.018*(1-np.cos(ph))*float(ss(1.53, 1.64, z))); R.append(np.stack([c0-.02+np.cos(ph)*(P+.0042+bulge*.4), np.sin(ph)*(P+.0042+bulge*.4), zz], 1))
    R = [R[0]-np.array([.004, 0, .004])]+R; v2, F2 = lofted(R, False); k.put('mask', v2, [f[::-1] for f in F2], 'knitcloth', near_skin(k, v2, n=10), lod=(.4, .15, .1), hard=0, fit='face')
    # talker's phone: breast plate with horn on a strap round the neck
    p, n = k.cast('v', (.5, .012, 1.352), (-1, 0, 0)); g = Geo()
    with g.at(tuple(p+[.004, 0, 0])): g.cbox((.004, 0, 0), (.008, .092, .072), 'plastic'); g.cyl((.008, 0, .010), (.030, 0, .014), .016, .014, 18, 'plastic'); g.tube([(.026, 0, .012), (.040, 0, .030), (.046, 0, .062), (.046, 0, .098)], .0085, 10, 'plastic'); g.cyl((.046, 0, .098), (.050, 0, .132), .0100, .0280, 22, 'plastic'); g.cyl((.050, 0, .132), (.0502, 0, .1325), .0255, None, 22, 'gearblack')
    k.geo('phone', g, ('v', p), lod=(.35, .15, 0)); g = Geo(); W_ = []
    for y, z in ((.040, 1.385), (.060, 1.440), (.080, 1.495), (.096, 1.54)): q_, n_ = k.cast('v', (.5, y, z), (-1, 0, 0)); W_.append(q_+n_*.0035)
    for s in (1, -1): band(g, np.array(W_)*[1, s, 1], .018, .002, 'strapblack', [(1, 0, .4)]*4)
    k.geo('phone', g, 'v', lod=(.4, .2, 0))
    g = Geo(); T = np.linspace(0, 1, 40)                                    # a sailor's bun below the rear shell
    for i in range(46):
        a = i*2.399; c0 = np.array([-.066, 0, 1.606]); P = []
        for t in np.linspace(0, 1, 12): b_ = (t-.5)*2.6; d = np.array([-math.cos(b_), math.sin(b_)*math.cos(a), math.sin(b_)*math.sin(a)]); P.append(c0+d*np.array([.026, .034, .028])*(1+.05*math.sin(i*1.7)))
        band(g, P, .009, .0012, 'hair', [p_-c0 for p_ in P])
    g.ball((-.066, 0, 1.606), .0262, 16, 'hair', sq=.9); k.geo('bun', g, h, fit='head', lod=(.25, .1, .06), hard=0)
SHAPES = (('eye-left-closure', 'eye-right-closure'), ('mouth-open',), ('mouth-corner-puller',), ('eyebrows-left-up', 'eyebrows-right-up'), ('eye-left-slit', 'eye-right-slit'))          # what the five face values do: lids shut, mouth open, smile, brows up, squint
def face(k):
    """skin of face and neck, eyes that can look about, lashes, brows, teeth; vertices keep the number of the base body they come from"""
    V, G, J, W = k.V, k.G, k.J, k.W; c = lambda f: V[f].mean(0); near_ = dict(fit='near', hard=0); reg = json.loads(gzip.open(MH+'uv_layers/lips_solid.json.gz', 'rt').read()); lips = np.zeros(len(V))
    for i in reg: lips[G['body'][int(i)]] = 1 if int(i) < len(G['body']) else 0
    F = [f for f in G['body'] if 1.50 < c(f)[2] < 1.752 and abs(c(f)[1]) < .095 and not (c(f)[2] > 1.590+.55*max(0, c(f)[0]+.02) and c(f)[0] < .042) and not (c(f)[2] < 1.535 and c(f)[0] < .03)]; u, F = pick(V, F); v = V[u]; x, y, z = v.T; ay = np.abs(y); g = lambda *q: np.exp(-sum(((a-b)/s)**2 for a, b, s in q))
    brow = ss(.0085, .0045, np.abs(z-(1.7105+.0045*np.clip((ay-.012)/.028, 0, 1)-.010*ss(.040, .060, ay))))*ss(.009, .014, ay)*ss(.062, .050, ay)*(x > .09); red = np.maximum(lips[u], .42*g((x, .148, .012), (z, 1.645, .013), (y, 0, .014))+.34*g((ay, .048, .017), (z, 1.640, .020))*(x > .07)+.25*g((x, .122, .015), (z, 1.578, .010), (y, 0, .02))); beard = ss(1.640, 1.622, z+.25*(ay-.02)*(ay > .02))*ss(1.548, 1.572, z+.12*(.09-x))*ss(.045, .062, x)*(1-lips[u])*(1-.75*g((ay, .012, .010), (z, 1.600, .006))); beard = np.maximum(beard, .9*g((z, 1.6265, .0055), (ay, .010, .022))*(x > .11)*(1-lips[u])); dark = .30*g((ay, .031, .017), (z, 1.672, .009))*(x > .08)
    tone = np.stack([red, np.where(brow > .03, brow, -beard)], 1); k.put('face', v, F, 'skin', W[u].astype(float), lod=(.55, .13, .07), tone=tone, **near_)
    for q, s in (('l', 1), ('r', -1)):
        e = V[np.unique(np.concatenate(G['helper-%s-eye' % q]))]; A = np.c_[2*e, np.ones(len(e))]; o = np.linalg.lstsq(A, (e*e).sum(1), rcond=None)[0]; o, r = o[:3], math.sqrt(o[3]+o[:3]@o[:3]); k.eyes = getattr(k, 'eyes', [])+[o]; g_ = Geo(); ang = [0, 4, 7.2, 7.4, 12, 18, 21.4, 23.5, 24, 34, 48, 64, 82, 100]; R = [[tuple(o+np.array([math.cos(rad(a)), math.sin(rad(a))*math.cos(t), math.sin(rad(a))*math.sin(t)])*(r-.0002)) for t in [TAU*i/28 for i in range(28)]] for a in ang]
        for m, i0, i1 in (('pupil', 0, 2), ('iris', 3, 6), ('limbus', 6, 8), ('eye', 8, 13)): g_.loft(R[i0:i1+1], m, False, False)
        k.put('eye'+q, np.array(g_.v), g_.f, list(g_.m), 'head', fit='near', hard=0, lod=(.5, .08, .03)); g_ = Geo()
        for n, up in (('1', 1), ('2', 0)):
            F2 = G['helper-%s-eyelashes-%s' % (q, n)]; L = [q_ for q_ in F2]
            for f in L:
                p = V[f]; d = np.linalg.norm(p-o, axis=1); i = np.argsort(d); a, b = p[i[0]], p[i[1]]; t0, t1 = p[i[2]], p[i[3]]
                if np.linalg.norm(a-t0)+np.linalg.norm(b-t1) > np.linalg.norm(a-t1)+np.linalg.norm(b-t0): t0, t1 = t1, t0
                for w in (.2, .7): r0, r1 = a+(b-a)*w, t0+(t1-t0)*w; s_ = (b-a)*.16; g_.add([tuple(r0-s_), tuple(r0+s_), tuple(r0+(r1-r0)*(.75 if up else .5))], [(0, 1, 2)], 'hair')
        k.put('lash', np.array(g_.v), g_.f, 'hair', 'head', fit='near', hard=0, lod=(0, 0, 0)); g_ = Geo(); rng = np.random.default_rng(5)
        for i in range(150):
            a = rng.random(); yy = .0105+.046*a; zz = 1.7105+.0045*np.clip((yy-.012)/.028, 0, 1)-.010*ss(.040, .060, yy)+(rng.random()-.5)*.0085*(1-.55*a); p, n = k.cast('skin', (.3, s*yy, zz), (-1, 0, 0)); d = np.array([-.25*a, s*(.35+.65*a), .75-.95*a+(rng.random()-.5)*.35]); d = unit(d-n*(d@n)); w = np.cross(n, d)*.00042; l = .0062*(.75+.5*rng.random()); g_.add([tuple(p-w), tuple(p+w), tuple(p+d*l*.6+n*.0010+w*.6), tuple(p+d*l+n*.0004)], [(0, 1, 2, 3)], 'hair')
        k.put('brow', np.array(g_.v), g_.f, 'hair', 'head', fit='near', hard=0, lod=(0, 0, 0))
    for n in ('upper', 'lower'): u, F = pick(V, G['helper-%s-teeth' % n]); k.put('teeth', V[u], F, 'teeth', 'head', lod=(.3, 0, 0), **near_)
def morphs(v, tags, V, scale):
    """how the points of the face answer to the five face values -> point numbers, offsets"""
    i = np.nonzero(np.isin(tags, ('face', 'lash', 'brow', 'teeth')))[0]; D = np.stack([sum(target('expression/units/caucasian/'+n) for n in s)[:, (2, 0, 1)]*scale for s in SHAPES]); used = np.nonzero((np.abs(D).sum((0, 2)) > 0) | ((V[:, 2] > 1.5) & (np.abs(V[:, 1]) < .1)))[0]; j, w = near(v[i], V[used], 3); return i, np.einsum('nk,snkc->snc', w, D[:, used][:, j])

# ------------------------------------------------------------------ body types; the first four are those of version one
TYPES = [('caucasian', 'male', 'averagemuscle-averageweight'), ('african', 'male', 'maxmuscle-averageweight'), ('asian', 'male', 'averagemuscle-minweight'), ('caucasian', 'female', 'averagemuscle-averageweight'), ('caucasian', 'male', 'averagemuscle-maxweight'), ('african', 'female', 'averagemuscle-averageweight'), ('asian', 'female', 'averagemuscle-averageweight'), ('latin', 'male', 'averagemuscle-averageweight')]
TONES = (1., 0., .6, .9, .82, .12, .70, .42)                         # skin, for the alpha of the object colour
_m = lambda n, x: (('%s' % n, x),); _lr = lambda n, x: ((n % 'l', x), (n % 'r', x))
WHO = [dict(h=1.78, stubble=.55, face=(*_m('head/head-square', .5), *_m('nose/nose-scale-horiz-incr', .3), *_m('chin/chin-width-incr', .4), *_m('head/head-age-incr', .4))),
       dict(h=1.83, stubble=.30, face=(*_m('head/head-rectangular', .5), *_m('chin/chin-prominent-incr', .3), *_m('mouth/mouth-scale-horiz-incr', .3))),
       dict(h=1.72, stubble=.12, face=(*_m('head/head-oval', .6), *_m('head/head-fat-decr', .2), *_m('mouth/mouth-scale-vert-incr', .2))),
       dict(h=1.69, stubble=0., face=(*_m('head/head-oval', .5), *_m('mouth/mouth-lowerlip-volume-incr', .3), *_m('eyebrows/eyebrows-angle-up', .3))),
       dict(h=1.80, stubble=.80, face=(*_m('macrodetails/caucasian-male-old', .40), *_m('macrodetails/caucasian-male-young', -.40), *_m('head/head-fat-incr', .35), *_m('neck/neck-double-incr', .3), *_m('nose/nose-hump-incr', .4), *_m('eyebrows/eyebrows-trans-down', .4))),
       dict(h=1.67, stubble=0., face=(*_m('head/head-diamond', .5), *_lr('cheek/%s-cheek-bones-incr', .4), *_m('chin/chin-height-decr', .3))),
       dict(h=1.64, stubble=0., face=(*_m('head/head-round', .5), *_m('nose/nose-scale-vert-decr', .3), *_m('mouth/mouth-scale-horiz-decr', .2))),
       dict(h=1.75, stubble=.65, face=(*_m('macrodetails/african-male-young', .30), *_m('head/head-invertedtriangular', .5), *_m('nose/nose-hump-incr', .5), *_lr('eyes/%s-eye-corner2-up', .4), *_m('mouth/mouth-philtrum-volume-incr', .3)))]
def someone(i):
    e, s, b = TYPES[i]; w = WHO[i]; return human({'latin': 'caucasian'}.get(e, e), s, b, w['h'], tuple((n, x*(.7 if e == 'latin' and 'macro' not in n else 1.)) for n, x in w['face']))

# ------------------------------------------------------------------ the pilot's gear
def sheet(X, close=False):
    """grid of points -> vertices and quads"""
    m, n = X.shape[:2]; return X.reshape(-1, 3), [(i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n) for i in range(m-1) for j in range(n if close else n-1)]
def faced(v, F, out=None):
    """turn a sheet so that its front looks along 'out', a tube so that it looks outward"""
    t = tri(F); c = v-v.mean(0); return v, F if ((normals(v, t)@np.asarray(out, float)).mean() if out is not None else (c[t[:, 0]]*np.cross(c[t[:, 1]], c[t[:, 2]])).sum()) > 0 else [f[::-1] for f in F]
def aviator(k):
    """carrier pilot: flight suit, g-suit, survival vest with life preserver, parachute harness, helmet with visor, oxygen mask and hose, kneeboard"""
    garments(k); feet(k); hands(k); face(k); V, J = k.V, k.J; h = 'head'; P = []; swap = {'trouser': 'flight', 'jersey': 'flight', 'rib': 'flight', 'coat': 'vest', 'coatedge': 'strapblack', 'glove': 'glovegreen'}
    for p in k.P:
        if p['tag'] in ('tape', 'toggle', 'whistle', 'dye', 'pocket', 'lash', 'brow', 'teeth', 'watch') or p['mat'] == 'glovepad': continue
        if p['tag'] == 'coat': q = p['v'][p['f']].mean(1)[:, 2] > 1.052; p['f'], p['uv'] = p['f'][q], p['uv'][q]
        p['mat'] = 'gearblack' if p['tag'] == 'collar' else swap.get(p['mat'], p['mat']); p['tag'] = {'trouser': 'suit', 'jersey': 'suit', 'coat': 'vest', 'collar': 'vest', 'strobe': 'vest'}.get(p['tag'], p['tag']); P += [p] if len(p['f']) else []
    k.P = P; T = k.g['t']; n = normals(T.v, tri(T.F)); c = np.array([T.v[list(f)].mean(0) for f in T.F]); ay, z = np.abs(c[:, 1]), c[:, 2]; j = k.nr['t']
    # g-suit: air bladders over thigh and calf, open at the knee, laced on the outside
    thigh = (z > .585+.03*(c[:, 0] > .06)) & (z < .885-1.5*np.maximum(0, .155-ay)); calf = (z > .20) & (z < .455-.02*(c[:, 0] > .05))
    for m in (thigh, calf):
        F = [f for f, q in zip(T.F, m) if q]; u, F = pick(T.v, F); x = T.v[u]; nn = n[u]; front = ss(-.02, .06, x[:, 0]-(.0 if m is thigh else -.03)); v = x+nn*(.0065+.0060*front)[:, None]; k.put('gsuit', v, F, 'gsuit', 't', lod=(.35, .12, .06), hard=0)
        for L in loops(F):
            if len(L) < 12: continue
            R, N = v[L], nn[L]
            for _ in range(5): R = (np.roll(R, 1, 0)+2*R+np.roll(R, -1, 0))/4
            g = Geo(); band(g, R-N*.006, .016, .0085, 'strapblack', N, True); k.geo('gsuit', g, 't', lod=(.3, .15, 0), hard=0)
    for s in (1, -1):
        for z0, z1, m in ((.62, .84, 15), (.235, .43, 14)):
            g = Geo(); W = []
            for i, zz in enumerate(np.linspace(z0, z1, m)): q, nn = k.cast('t', ((.012 if z0 > .5 else -.028)+(.011 if i % 2 else -.011), s*.6, zz), (0, -s, 0)); W.append(q+nn*.0098)
            g.tube(W, .0016, 5, 'lace'); W2 = [w*[1, 1, 1]+[-.022 if i % 2 else .022, 0, 0] for i, w in enumerate(W)]; g.tube(W2, .0016, 5, 'lace'); k.geo('gsuit', g, 't', lod=(.4, 0, 0), hard=0)
    kw = dict(lod=(.45, .2, .12)); W = unit(J[IX['thigh_l']]*[1, -1, 1]-J[IX['calf_l']]*[1, -1, 1]); k.pad('gsuit', 't', (.012, .16, .70), (1, 0, 0), W*[1, -1, 1], (.13, .15), (0, -1, 0), .015, 'gsuit', 8, 9, .006, .06, **kw); k.pad('gsuit', 't', (.012, .16, .765), (1, 0, 0), W*[1, -1, 1], (.136, .046), (0, -1, 0), .021, 'gsuit', 8, 4, .002, .12, **kw)
    # life preserver: lobes along the neck opening and rolled round the waist
    for s in (1, -1):
        way = [k.cast('v', (.5, s*y, zz), (-1, 0, 0)) for y, zz in ((.075, 1.475), (.074, 1.42), (.068, 1.36), (.062, 1.30), (.060, 1.245))]; C = spline([p+q*.013 for p, q in way], 26); R = []
        for i, p in enumerate(C):
            t = unit(C[min(i+1, 25)]-C[max(i-1, 0)]); e = unit(np.array([0, s, 0])-t*t[1]*s); f = np.cross(t, e); f = f*(1 if f[0] > 0 else -1); r = (.030*min(1, ((i+.6)/4)**.5)*min(1, ((25.6-i)/4)**.5))*(1-.10*(i % 6 == 3)); R.append([p+e*r*math.cos(a)*1.12+f*r*math.sin(a)*.80 for a in np.arange(18)*TAU/18])
        v, F = lofted([np.array(r) for r in R]); k.put('vest', *faced(v, F), 'gearblack', 'v', lod=(.35, .15, .12), hard=0)
        way = [k.cast('v', (.5*math.cos(a), s*.5*math.sin(a), 1.118-.012*math.cos(a)), (-math.cos(a), -s*math.sin(a), 0)) for a in np.radians(np.linspace(38, 128, 12))]; C = spline([p+q*.016 for p, q in way], 30); N = np.array([way[int(i*11/29)][1] for i in range(30)]); R = []
        for i, p in enumerate(C): t = unit(C[min(i+1, 29)]-C[max(i-1, 0)]); f = unit(N[i]-t*(N[i]@t)); e = np.cross(t, f); r = min(1, ((i+.5)/4)**.5)*min(1, ((29.5-i)/4)**.5)*(1-.08*(i % 7 == 3)); R.append([p+e*r*.040*math.cos(a)+f*r*.027*math.sin(a) for a in np.arange(18)*TAU/18])
        v, F = lofted([np.array(r) for r in R]); k.put('vest', *faced(v, F), 'gearblack', 'v', lod=(.35, .15, .12), hard=0)
        # parachute harness: webbing over the shoulder with quick-release fitting, hip strap, thigh loop
        way = [k.cast('v', o, d) for o, d in (((.5, s*.122, 1.09), (-1, 0, 0)), ((.5, s*.118, 1.17), (-1, 0, 0)), ((.5, s*.112, 1.27), (-1, 0, 0)), ((.5, s*.112, 1.37), (-1, 0, 0)), ((.5, s*.118, 1.44), (-1, 0, 0)), ((.05, s*.122, 1.9), (0, 0, -1)), ((-.02, s*.122, 1.9), (0, 0, -1)), ((-.5, s*.110, 1.46), (1, 0, 0)), ((-.5, s*.090, 1.36), (1, 0, 0)), ((-.5, s*.060, 1.22), (1, 0, 0)), ((-.5, s*.050, 1.10), (1, 0, 0)))]; Q, N = np.array([q for q, _ in way]), np.array([q for _, q in way]); lift = np.array([.020, .024, .008, .006, .006, .006, .006, .005, .005, .005, .005])
        C = spline(Q+N*lift[:, None], 60); M = unit(np.stack([np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, 11), N[:, q]) for q in range(3)], 1)); g = Geo(); band(g, C, .044, .0032, 'strap', M); k.geo('harness', g, 'v', lod=(.4, .2, .08), hard=50); i = 20; p, q = C[i], M[i]; g = Geo()
        with g.at(M=Matrix.Translation(Vector(p+q*.006)) @ Vector(q).to_track_quat('Z', 'Y').to_matrix().to_4x4()): g.cbox((0, 0, .003), (.050, .062, .010), 'fitting'); g.cbox((0, .010, .010), (.040, .030, .010), 'fitting'); g.cyl((-.026, -.022, .006), (.026, -.022, .006), .0065, None, 14, 'fitting'); g.cbox((0, .036, .006), (.046, .012, .007), 'strap'); g.cyl((0, .010, .014), (0, .010, .0175), .0085, None, 14, 'plastic')
        k.geo('harness', g, ('v', p), lod=(.5, .3, 0))
        th, kn = J[IX['thigh_l']]*[1, s, 1], J[IX['calf_l']]*[1, s, 1]; R = np.array(ringed(k, th, kn, (1, 0, 0), 48, .012, ((.30, 0),), on='t', smooth=6)[0]); g = Geo(); band(g, R, .044, .0032, 'strap', R-R.mean(0), True); k.geo('harness', g, 't', lod=(.4, .2, .08), hard=50); p, q = k.cast('t', (.5, s*.135, .955), (-1, 0, 0)); g = Geo()
        with g.at(M=Matrix.Translation(Vector(p+q*.012)) @ Vector(q).to_track_quat('Z', 'Y').to_matrix().to_4x4()): g.cbox((0, 0, .003), (.060, .046, .010), 'fitting'); g.cbox((s*.010, 0, .010), (.028, .038, .010), 'fitting'); g.cbox((s*.050, 0, .002), (.05, .044, .0035), 'strap'); g.cbox((-s*.045, 0, .002), (.05, .044, .0035), 'strap')
        k.geo('harness', g, ('t', p), lod=(.5, .3, 0))
    way = [k.cast('v', (.5, y, 1.262), (-1, 0, 0)) for y in np.linspace(-.125, .125, 15)]; g = Geo(); C = np.array([p+q*(.010+.014*math.exp(-((abs(p[1])-.062)/.03)**2)) for p, q in way]); band(g, C, .042, .003, 'strap', [q for _, q in way]); p = C[7]; g.cbox((p[0]+.006, 0, 1.262), (.008, .064, .052), 'fitting'); g.cbox((p[0]+.011, 0, 1.262), (.005, .030, .036), 'plastic'); k.geo('harness', g, 'v', lod=(.4, .2, .08), hard=50)
    g = Geo(); p, q = k.cast('v', (.5, -.105, 1.33), (-1, 0, 0)); g.cyl((p[0]+.020, p[1]-.016, 1.285), (p[0]+.020, p[1]+.012, 1.375), .0115, None, 14, 'gearolive'); g.cyl((p[0]+.020, p[1]+.012, 1.375), (p[0]+.020, p[1]+.019, 1.397), .0145, None, 14, 'gearolive'); g.cbox((p[0]+.012, p[1], 1.33), (.018, .030, .02), 'strapblack'); k.geo('vest', g, ('v', p), lod=(.4, .15, 0))
    # helmet: shell with edge roll, visor cover, tinted visor, reflective strips
    HD = HC+[.002, 0, -.002]; ax = np.array([.107, .083, .104])+[.026, .029, .026]
    def H(a, e, lift=0.):
        a, e = np.broadcast_arrays(np.asarray(a, float), np.asarray(e, float)); d = np.stack([np.sin(e)*np.cos(a), np.sin(e)*np.sin(a), np.cos(e)], -1); r = (np.abs(d/ax)**2.25).sum(-1)**(-1/2.25); w = np.abs((a+math.pi) % TAU-math.pi); r = r+.0095*np.exp(-((w-1.52)/.42)**2-((e-1.80)/.36)**2)-.010*ss(1.9, 2.5, e)*ss(2.2, 2.9, w); return HD+d*(r+lift)[..., None]
    A = np.arange(73)*TAU/72; wa = np.abs((A+math.pi) % TAU-math.pi); cut = rad(71)+rad(63)*ss(.70, 1.22, wa)-rad(9)*ss(1.75, 2.6, wa); X = H(A[None, :], np.linspace(.004, 1, 37)[:, None]*cut[None], 0.); k.put('helmet', *faced(*sheet(X), (0, 0, 1)), 'pilothelmet', h, 'head', lod=(.30, .12, .05), hard=0); inner = X[-3:][::-1]*1-(X[-3:][::-1]-HD)*np.array([.035, .11, .11])[:, None, None]
    g = Geo(); E = [tuple(q) for q in X[-1][:-1]]; g.tube(E+E[:1], .0062, 8, 'greydark'); v, F = sheet(np.concatenate([X[-1:], inner[1:], H(A[None], cut[None]*.80, -.013)])); g.add([tuple(q) for q in v], F, 'softblack'); k.geo('helmet', g, h, 'head', lod=(.25, .10, .08), hard=0)
    def panel(a1, e0, e1, lift, th, na, ne, soft=.35, drop=None):
        """raised part of the helmet with rounded corners and a rolled rim"""
        a = np.linspace(-1, 1, na); t = np.linspace(0, 1, ne)[:, None]; q = 1-np.sqrt(1-np.clip((np.abs(a)-(1-soft))/soft, 0, 1)**2*.999); m = (e0+e1)/2; lo, up = e0+(m-e0)*q*.9, e1-(e1-m)*q*.9+(0 if drop is None else drop(a)); O = H(a*a1, lo+(up-lo)*t, lift); I = H(a*a1, lo+(up-lo)*t, lift-th); v, F = sheet(O); w, G2 = sheet(I); m_, n_ = O.shape[:2]; ix = np.arange(m_*n_).reshape(m_, n_); b = [*ix[0], *ix[1:, -1], *ix[-1, -2::-1], *ix[-2:0:-1, 0]]; F, flip = faced(v, F, (.8, 0, .6))[1], faced(v, F, (.8, 0, .6))[1] is not F; N = len(v); rim = [(x, y, y+N, x+N) if flip else (y, x, x+N, y+N) for x, y in zip(b, b[1:]+b[:1])]; return np.concatenate([v, w]), F+rim+[tuple(int(i)+N for i in f[::-1]) for f in F], O[-1], O
    v, F, _, _ = panel(1.36, rad(17), rad(67), .0135, .0125, 41, 20, .45); k.put('helmet', v, F, 'pilothelmet', h, 'head', lod=(.25, .12, .05), hard=50); vis = lambda a: .13*np.exp(-(a/.30)**2)*-1+.0*a; v, F, low, O = panel(1.40, rad(58), rad(107), .0085, .003, 49, 18, .5, vis); k.put('visor', v, F, 'pilotvisor', h, 'head', lod=(.30, .14, .05), hard=50); g = Geo(); g.tube([tuple(q) for q in low], .0022, 6, 'black'); C = H(np.zeros(16), np.radians(np.linspace(19, 64, 16)), .0135); band(g, C, .012, .005, 'greydark', C-HD); p = H(0., rad(64), .0175); g.cbox(tuple(p), (.012, .022, .014), 'black')
    for s in (1, -1): p = H(s*1.24, rad(62), .012); g.cyl(tuple(p), tuple(p+(p-HD)*.09), .0105, None, 16, 'greydark'); p = H(s*1.02, rad(118), .001); q = p-HD; g.cbox(tuple(p+q*.03), (.020, .012, .030), 'fitting')
    for a0 in (0., .62, -.62): C = H(np.where(np.linspace(-1, 1, 25) < 0, a0, math.pi+a0*.8), np.abs(np.linspace(-1, 1, 25))*rad(96)+.02, .0010); C = C[11:] if a0 == 0 else C[13:]; band(g, C, .024, .0006, 'tape', C-HD)
    k.geo('helmet', g, h, 'head', lod=(.3, .10, 0), hard=50)
    # oxygen mask: soft face piece, hard shell, valve, bayonet clips
    m = 40; A = np.arange(m)*TAU/m; cz = 1.610; ry = .0465+.004*np.exp(-((A-4.71)/1.0)**2); rz = np.where(np.sin(A) > 0, .0515, .0490); yy, zz = ry*np.sign(np.cos(A))*np.abs(np.cos(A))**.95*(1-.34*np.maximum(0, np.sin(A))**1.6), rz*np.sin(A)+cz; sx = np.array([k.cast('skin', (.4, y, z_), (-1, 0, 0))[0][0] for y, z_ in zip(yy, zz)]); sx = np.clip(sx, .078, .155)
    for _ in range(3): sx = np.maximum(sx, (np.roll(sx, 1)+2*sx+np.roll(sx, -1))/4)
    E = np.stack([sx, yy, zz], 1); C0 = np.array([.190, 0, 1.594]); ring = lambda s, b, out=1.: np.stack([E[:, 0]*(1-s)+C0[0]*s+b, E[:, 1]*(1-s)*out, (E[:, 2]-cz)*(1-s)*out+cz+(C0[2]-cz)*s], 1); v, F = lofted([ring(0, -.006, .97), ring(0, .003, 1.05), ring(.02, .010, 1.05), ring(.07, .014, 1.03)]); k.put('mask', *faced(v, F, (1, 0, 0)), 'softblack', h, 'head', lod=(.4, .16, .06), hard=0)
    v, F = lofted([ring(.03, .011, 1.045), ring(.05, .0165, 1.04), ring(.12, .021), ring(.26, .023), ring(.42, .022), ring(.58, .018), ring(.70, .012)]); k.put('mask', *faced(v, F, (1, 0, 0)), 'maskgrey', h, 'head', lod=(.4, .16, .06), hard=0); g = Geo(); d = unit(np.array([.86, 0, -.50])); o = np.array([.190, 0, 1.590]); at = lambda t: tuple(o+d*t); g.cyl(at(.0), at(.016), .0215, .0205, 28, 'maskgrey'); g.cyl(at(.016), at(.019), .0205, .0170, 28, 'greydark'); [g.cbox(tuple(np.array(at(.0195))+[0, y, 0]), (.002, .0016, .026), 'black') for y in np.linspace(-.012, .012, 6)]
    for s in (1, -1): P2 = [(.142, s*.034, 1.622), (.120, s*.062, 1.632), (.094, s*.086, 1.634), H(s*1.02, rad(118), .006)]; band(g, P2, .013, .0022, 'fitting', [(.6, s*.8, 0)]*4); g.cbox((.142, s*.036, 1.622), (.014, .012, .020), 'greydark')
    k.geo('mask', g, h, 'head', lod=(.35, .15, 0), hard=50)
    # corrugated hose to the regulator on the chest: it bends between head and breast
    p, q = k.cast('v', (.5, .062, 1.318), (-1, 0, 0)); end = p+np.array([.034, 0, 0]); C = spline([(.186, .004, 1.572), (.197, .006, 1.546), (.206, .016, 1.500), (.204, .034, 1.440), (.192, .052, 1.382), end+[.004, 0, .034], end], 88); N = len(C); g = Geo(); R = []
    for i, p_ in enumerate(C): t = unit(C[min(i+1, N-1)]-C[max(i-1, 0)]); e = unit(np.cross(t, [0, 1., 0])); f = np.cross(t, e); r = .0132+(.0020 if i % 2 else -.0004); R.append(p_+(np.cos(np.arange(14)*TAU/14)[:, None]*e+np.sin(np.arange(14)*TAU/14)[:, None]*f)*r)
    v, F = lofted(R); s_ = np.repeat(ss(.04, .92, np.linspace(0, 1, N)), 14); w = np.zeros((len(v), NB)); w[:, IX['head']] = 1-s_; w[:, IX['spine_03']] = s_; k.put('mask', *faced(v, F), 'hose', w, 'cloth', lod=(.45, .2, .08), hard=0); g = Geo(); g.cyl(tuple(end+[0, 0, .010]), tuple(end-[0, 0, .034]), .0185, None, 20, 'fitting'); g.cyl(tuple(end-[0, 0, .034]), tuple(end-[0, 0, .052]), .0150, None, 18, 'greydark'); g.cbox(tuple(end+[-.020, 0, -.018]), (.018, .044, .046), 'greydark'); g.tube([tuple(end+[.004, .012, -.050]), tuple(end+[.010, .060, -.11]), tuple(end+[-.035, .125, -.19])], .0075, 10, 'hose'); k.geo('mask', g, ('v', p), lod=(.4, .2, 0))
    C = spline([H(1.75, rad(120), .004), (.060, .122, 1.60), (.115, .080, 1.545), (.180, .040, 1.488)], 24); g = Geo(); g.tube([tuple(q) for q in C], .0026, 7, 'black'); s_ = ss(.1, 1., np.linspace(0, .5, len(g.v)))*.8; w = np.zeros((len(g.v), NB)); w[:, IX['head']] = 1-s_; w[:, IX['spine_03']] = s_; k.put('mask', np.array(g.v), g.f, list(g.m), w, lod=(.4, 0, 0), hard=0)
    # kneeboard with the launch checklist, strapped to the right thigh
    p, q = k.cast('t', (.5, -.128, .690), (-1, 0, 0)); W = unit(J[IX['thigh_r']]-J[IX['calf_r']]); X = unit(q-W*(q@W)); Y = np.cross(W, X); M = Matrix.Translation(Vector(p+X*.020)) @ Matrix(np.stack([Y, W, X], 1).tolist()).to_4x4(); g = Geo()
    with g.at(M=M): g.cbox((0, 0, 0), (.150, .205, .008), 'plastic'); g.cbox((0, -.006, .0055), (.132, .182, .004), 'paper'); g.cbox((0, .092, .009), (.070, .016, .008), 'fitting'); g.cyl((.070, -.070, .009), (.070, .060, .009), .0035, None, 10, 'black'); g.cyl((.070, -.070, .009), (.070, -.078, .009), .0033, .0008, 10, 'steelgear')
    k.geo('kneeboard', g, ('t', p), lod=(.6, .4, .3)); g = Geo(); Q, N = [], []
    for t in np.linspace(.75, TAU-.75, 36): d = X*math.cos(t)+Y*math.sin(t); a, b = k.cast('t', p-X*.085+d*.13, -d); a = a if np.linalg.norm(a-p+X*.085) < .125 else p-X*.085+d*.095; Q.append(a+d*.012); N.append(d)
    band(g, Q, .036, .0025, 'elastic', N); k.geo('kneeboard', g, 't', lod=(.4, .2, 0), hard=50)
    if k.d == 2:
        from meshkit import text_mesh
        for i, t in enumerate(('LAUNCH', 'WING  SPREAD', 'FLAPS  HALF', 'TRIM  16', 'HARNESS  LOCK', 'CONTROLS  FREE', 'LIGHTS  ON', 'CAUTION  OUT')): v, F = text_mesh(t, .0125 if i == 0 else .0092, font('labels')[0]); v = np.array(v); v[:, 0] += -v[:, 0].min()-.056; v[:, 1] += .058-.0185*i; v = np.array([M @ Vector((x, y, .0082)) for x, y, _ in v]); k.put('kneeboard', *faced(v, F, X), 'stencil', ('t', p), lod=(0, 0, 0), hard=0)

# ------------------------------------------------------------------ library: all pieces of all body types as plain arrays
LEVEL = ('2', '1', '0', 'g')
def beneath(P, o):
    """points of jersey and trousers that lie under the float coat or just beside its edge -> point, the coat triangle over it, its shares, strength"""
    sheet_ = lambda p: p['sw'].any() and p['sw'][:, 0].min() == 1; c, a = next((p, a) for p, a in zip(P, o) if sheet_(p) and p['mat'] in ('coat', 'vest')); T = BVHTree.FromPolygons(c['v'].tolist(), c['f'].tolist()); I, F, B, S = [], [], [], []
    for p, b in zip(P, o):
        if not sheet_(p) or p is c: continue
        for i, q in enumerate(p['v']):
            x, n, f, d = T.find_nearest(Vector(q), .07)
            if x is None: continue
            x, n = np.array(x), np.array(n); h = (q-x)@n; k = max(float(ss(.55, .85, -h/max(d, 1e-6))), float(h < .002)*(1-float(ss(.012, .035, math.sqrt(max(d*d-h*h, 0))))))
            if k > 0: r, s, t = c['v'][c['f'][f]].astype(float); I.append(i+b); F.append(c['f'][f]+a); w = np.linalg.lstsq(np.stack([s-r, t-r], 1), x-r, rcond=None)[0]; B.append([1-w.sum(), *w]); S.append(k)
    return dict(ui=np.array(I, np.int32), ut=np.array(F, np.int32).reshape(-1, 3), uw=np.array(B, np.float16).reshape(-1, 3), us=np.array(S, np.float16))
def under(k, P):
    """jersey four centimetres and more inside the edges of the coat is never seen: leave it away, then no fold can bring it through"""
    E = k.g['v'].v[np.concatenate(loops(k.g['v'].F))]; c = next(p for p in P if p['sw'].any() and p['sw'][:, 0].min() == 1 and p['mat'] in ('coat', 'vest')); T = BVHTree.FromPolygons(c['v'].tolist(), c['f'].tolist())
    for p in P:
        if p['tag'] != 'jersey' or not p['sw'].any() or p['sw'][:, 0].min() < 1: continue
        x = p['v']; m = np.linalg.norm(x-E[near(x, E, 1)[0][:, 0]], axis=1) > .045
        for i in np.nonzero(m)[0]: y, n, _, d = T.find_nearest(Vector(x[i]), .07); m[i] = y is not None and (y-Vector(x[i])).dot(n) > .8*d
        g = ~m[p['f']].all(1); p['uv'] = p['uv'][g]; u, f = pick(x, p['f'][g]); p['f'] = np.asarray(f, p['f'].dtype); p.update({q: p[q][u] for q in ('v', 'w', 'si', 'sw', 'flut', 'tone')})
def hidden(p):
    """tag of every triangle: what a mask or a scarf covers can be left away"""
    c = p['v'][p['f']].mean(1); x, y, z = c.T; t = np.arctan2(y, x-.03); q = np.full(len(c), p['tag'], 'U9')
    if p['tag'] == 'face': q[(np.abs(t) < 1.75) & (z < 1.660-.030*(1-np.cos(t)))] = 'facelow'
    if p['tag'] == 'jersey': q[(z > 1.524) & (np.abs(y) < .12)] = 'neck'
    return q
def pack(k):
    """all pieces of a kit in one set of arrays; the soft ones come first, sorted by garment"""
    P = sorted(k.P, key=lambda p: (0 if p['si'].max() < k.off['j'] else 1 if p['si'].max() < k.off['v'] else 2) if p['sw'].any() else 3); names = list(dict.fromkeys(p['mat'] for p in P)); under(k, P); ft = np.concatenate([hidden(p) for p in P]).tolist(); tags = list(dict.fromkeys(ft)); n = [len(p['v']) for p in P]; o = np.cumsum([0]+n); cat = lambda q: np.concatenate([p[q] for p in P]); w = cat('w'); wi = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, wi, 1)
    return dict(V=cat('v').astype(F32), F=np.concatenate([p['f']+a for p, a in zip(P, o)]).astype(np.int32), mat=np.concatenate([np.full(len(p['f']), names.index(p['mat'])) for p in P]).astype(np.int16), tag=np.array([tags.index(q) for q in ft], np.int16), names=np.array(names), tags=np.array(tags), wi=wi.astype(np.int8), ww=(ww/ww.sum(1, keepdims=True)).astype(np.float16), uv=cat('uv').astype(np.float16), si=cat('si').astype(np.int32), sw=cat('sw').astype(np.float16), flut=cat('flut').astype(np.float16), tone=cat('tone').astype(np.float16), **beneath(P, o)), [(p['fit'], p['tag'], a, a+b) for p, a, b in zip(P, o, n)]
def refit(v, parts, H, H2):
    """carry finished pieces over to another body: hard gear moves as a block, cloth follows smoothly, skin exactly"""
    V, V2 = H[0], H2[0]; d = V2-V; W = H[4]; dom = W.argmax(1); u = np.unique(np.concatenate(H[1]['helper-tights'])); b = np.unique(np.concatenate([np.concatenate(H[1][g]) for g in H[1] if g == 'body' or 'eye' in g or 'teeth' in g])); out = v.copy()
    for fit in {p[0] for p in parts}:
        m = np.concatenate([np.arange(a, c) for f, _, a, c in parts if f == fit])
        if fit in ('head', 'foot_l', 'foot_r'): s = np.nonzero((np.isin(dom, [IX['head']]) & (V[:, 2] > 1.60)) if fit == 'head' else np.isin(dom, [IX[fit], IX['ball'+fit[4:]]]) & (V[:, 2] < .16))[0]; s = s[np.isin(s, b)]; A = np.linalg.lstsq(np.c_[V[s], np.ones(len(s))], V2[s], rcond=None)[0]; out[m] = np.c_[v[m], np.ones(len(m))]@A
        else:
            s, n = (u, 28) if fit == 'cloth' else (b, 60 if fit == 'face' else 3); i, w = near(v[m].astype(float), V[s], n)
            if n > 3: w = np.sqrt(w); w /= w.sum(1, keepdims=True)
            out[m] = v[m]+np.einsum('nk,nkc->nc', w, d[s][i])
    return out
def dressmaker(H):
    """garments on the reference body, before any draping"""
    V, G, J, T, W = H; u, F = pick(V, G['helper-tights']); g = dict(t=cut(H, 1), j=cut(H, 0), v=sew(subdivide(V[u], F, 1))); i, q = near(g['v'].v, V[u], 12); w = np.einsum('nk,nkb->nb', q, W[u][i])
    for s in 'lr': w[:, IX['upperarm_'+s]] *= .22; w[:, IX['thigh_'+s]] *= .30
    g['v'].w = w/w.sum(1, keepdims=True); return g
def make(only=None):
    """build every level of the crew and of the pilot for all body types and store them"""
    H = human(); sc = human.scale; G = dressmaker(H); out = {}; H2 = [someone(i) for i in range(len(TYPES))]
    for i, h in enumerate(H2): out['J%d' % i], out['T%d' % i] = h[2], h[3]
    c = G['v'].v; out['coat'] = np.stack([refit(c.astype(F32), [('cloth', '', 0, len(c))], H, h) for h in H2]).astype(F32); out['coatF'] = tri(G['v'].F).astype(np.int32); out['coat0'] = c.astype(F32)
    for d in (2, 1, 0, 'g', 'p2', 'p1', 'p0', 'pg'):                       # p = pilot, on the reference body
        if only and str(d) not in only: continue
        fly = str(d)[0] == 'p'; k = Kit(H, G, d if not fly else 'g' if d == 'pg' else int(d[1])); [f(k) for f in ((aviator,) if fly else (garments, feet, hands, belt, extras, helmet, face))]; b, parts = pack(k); q = np.empty(len(b['V']), 'U9')
        for _, t, a, c in parts: q[a:c] = t
        mi, md = morphs(b['V'].astype(float), q, H[0], sc); out.update({'%s|%s' % (d, n): x for n, x in b.items() if n != 'V'}); out['%s|mi' % d], out['%s|md' % d] = mi.astype(np.int32), md.astype(np.float16)
        for i, h in enumerate([H] if fly else H2): out['%s|V%d' % (d, i)] = b['V'] if fly else refit(b['V'], parts, H, h).astype(F32)
        for s in 'lr': out['%s|eye%s' % (d, s)] = np.concatenate([np.arange(a, c) for _, t, a, c in parts if t == 'eye'+s] or [np.zeros(0, int)]).astype(np.int32)
        if d == 2:
            f = np.concatenate([p['f'] for p in k.P if p['tag'] in ('coat', 'tape')]); m = [p for p in k.P if p['tag'] in ('coat',) and p['mat'] in ('coat', 'coatedge', 'velcro', 'strapblack')]; o = np.cumsum([0]+[len(p['v']) for p in m]); out['frontV'], out['frontF'] = np.concatenate([p['v'] for p in m]).astype(F32), np.concatenate([p['f']+a for p, a in zip(m, o)]).astype(np.int32)
        print(d, len(b['V']), 'points', len(b['F']), 'triangles', {str(t): int((b['tag'] == j).sum()) for j, t in enumerate(b['tags'])}, flush=True)
    for i, h in enumerate(H2): out['eyes%d' % i] = np.array([h[0][np.unique(np.concatenate(H[1]['helper-%s-eye' % s]))].mean(0) for s in 'lr'])
    out['Jp'], out['Tp'], out['eyesp'] = H[2], H[3], np.array([H[0][np.unique(np.concatenate(H[1]['helper-%s-eye' % s]))].mean(0) for s in 'lr'])
    return out
_LIB = {}
def library(force=False):
    """every body type at every level of detail: 2 close, 1 middle, 0 far, g for games; needs neither Blender nor the add-on once it is built"""
    f = HERE+'/7_textures/crew_body.npz'
    if force: np.savez(f, **make()); _LIB.clear()
    if 'out' not in _LIB:
        with np.load(f) as z: z = {k: z[k] for k in z.files}
        _LIB['raw'] = z; _LIB['out'] = out = {}; lv = {d: {n[len(d)+1:]: a for n, a in z.items() if n.startswith(d+'|') and n[len(d)+1] != 'V'} for d in (*LEVEL, *('p'+q for q in LEVEL)) if d+'|F' in z}
        for d, b0 in lv.items():
            fly = d[0] == 'p'
            for i in range(1 if fly else len(TYPES)):
                w = 'p' if fly else str(i); b = dict(b0); t = b['tone'].astype(F32); t[:, 1] = np.where(t[:, 1] < 0, -t[:, 1]*(.35 if fly else WHO[i]['stubble']), t[:, 1]); b.update(V=z['%s|V%d' % (d, i)], J=z['J'+w], T=z['T'+w], eyes=z['eyes'+w], who=i, detail=d, tone=t); b['all'] = b; out['pilot' if fly else 'deck', str(i), d[-1]] = dress(b, ([str(q) for q in b['tags']], {'lens': 'lensdark'}) if fly else outfit_of(i, i))
        b = out['deck', '0', next(q for q in LEVEL if ('deck', '0', q) in out)]; b['names'] = np.array([*b['names'], *(m for m in stuff() if m not in b['names'])])          # whoever bakes materials finds all of them here
    return _LIB['out']

# ------------------------------------------------------------------ who wears what
BASIC = 'trouser jersey coat collar tape toggle strobe pocket boot glove belt face facelow neck eyel eyer lash brow teeth cranial'.split()
JOBS = {'director': ('yellow', 'V-1|DIRECTOR|V-1', 'mic whistle light wands'), 'shooter': ('yellow', 'CAT 2|SHOOTER|CAT', 'mic whistle hattapes gogon lensclear'), 'hookup': ('green', 'V-2|HOOK UP|V-2', 'kneepad gogon dye'), 'holdback': ('green', 'V-2|HOLDBACK|V-2', 'kneepad gogon scarf'), 'topside': ('green', 'V-2|TOPSIDE|V-2', 'kneepad mic gogon'), 'board': ('green', 'V-2|CAT 2|V-2', 'gogup radio'), 'arrest': ('green', 'V-2|ARREST GEAR|V-2', 'gogon mask pouch'), 'mechanic': ('green', 'VFA|AIRFRAMES|VFA', 'pouch light gogup'),
        'checker': ('white', 'FINAL|CHECKER|QA', 'light gogon pouch'), 'safety': ('white', 'SAFETY||SAFETY', 'radio gogup whistle'), 'lso': ('white', 'LSO||LSO', 'phone gogup lensdark'), 'captain': ('brown', 'PLANE|CAPTAIN|PC', 'light pouch chain mask gogup'), 'chains': ('blue', 'V-1|CHAINS|V-1', 'chain chain2 gogup scarf'), 'tractor': ('blue', 'V-1|TRACTOR|V-1', 'radio gogon'), 'elevator': ('blue', 'V-3|ELEVATOR|V-3', 'phone gogup'), 'fuel': ('purple', 'V-4|FUELS|V-4', 'gogon mask pouch'), 'crash': ('red', 'CRASH|RESCUE|V-1', 'radio light gogup'), 'ordnance': ('red', 'ORDNANCE||ORD', 'pouch kneepad gogon')}
LABEL = {'yellow': JOBS['director'][1], 'green': JOBS['hookup'][1], 'red': JOBS['ordnance'][1], 'purple': JOBS['fuel'][1], 'blue': JOBS['chains'][1], 'brown': JOBS['captain'][1], 'white': JOBS['checker'][1]}
def outfit_of(i, seed=0, job=None):
    """pieces and cloth colours of one person: what the job needs, the rest by chance but the same at every level of detail"""
    r = np.random.default_rng((i, int(seed) & 0xffff, sum(map(ord, job or '')))); q = r.random(16); need = JOBS[job][2].split() if job else []; t = BASIC+need
    if not {'gogon', 'gogup'} & set(need): t = t+['gogon' if q[0] < .55 else 'gogup']
    if not {'hattape', 'hattapes'} & set(need): t = t+['hattape' if q[1] < .68 else 'hattapes']
    t = t+[n for n, a, b in (('hatvelcro', 2, .6), ('watch', 3, .6), ('whistle', 4, .35), ('dye', 5, .55), ('pouch', 6, .35), ('radio', 7, .3), ('light', 8, .3)) if q[a] < b]+(['bun'] if TYPES[i][1] == 'female' and q[9] < .8 else [])
    if not {'mask', 'scarf', 'phone'} & set(need) and q[10] < .34: t = t+['mask' if q[10] < .13 and 'mic' not in need else 'scarf']
    t = [n for n in t if not (n in ('facelow', 'teeth') and 'mask' in t or n == 'neck' and {'mask', 'scarf'} & set(t))]
    lens = next((n for n in need if n[:4] == 'lens'), 'lensclear' if q[11] < .42 else 'lensamber' if q[11] < .62 else 'lensdark'); return t, {'lens': lens, 'trouser': ('trouser', 'khaki', 'camo')[int(q[12] > .42)+int(q[12] > .68)], 'glove': ('glove', 'glovetan', 'glovegreen')[int(q[13] > .55)+int(q[13] > .82)], 'earcup': 'earcup' if q[14] < .7 else 'earcupblack', 'knitcloth': 'knitcloth' if q[15] < .7 else 'knitolive'}
def dress(b, kit):
    """keep the pieces of one outfit; how the cloth folds is looked up when the person first moves"""
    a, (tags, swap) = b['all'], kit; F = a['F']; k = np.isin(a['tag'], [i for i, t in enumerate(a['tags']) if str(t) in tags]); F = F[k]; u, inv = np.unique(F, return_inverse=True); at = np.full(len(a['V']), -1); at[u] = np.arange(len(u)); r = {n: a[n] for n in ('J', 'T', 'who', 'detail', 'all', 'eyes', 'tags')}; r.update({n: a[n][u] for n in ('V', 'wi', 'ww', 'si', 'sw', 'flut', 'tone')}); r.update(F=inv.reshape(-1, 3).astype(np.int32), mat=a['mat'][k].astype(np.int32), uv=a['uv'][k].astype(F32), tag=a['tag'][k])
    r['wi'], r['ww'], r['sw'] = r['wi'].astype(np.int64), r['ww'].astype(F32), r['sw'].astype(F32); r['names'] = np.array([swap.get(str(n), str(n)) for n in a['names']]); m = at[a['mi']]; r['mi'], r['md'] = m[m >= 0], a['md'][:, m >= 0].astype(F32); q = (at[a['ut']] >= 0).all(1) & (at[a['ui']] >= 0); r['ui'], r['ut'], r['uw'], r['us'] = at[a['ui']][q], at[a['ut']][q], a['uw'][q].astype(F32), a['us'][q].astype(F32)[:, None]; r['eyel'], r['eyer'] = (at[a[n]][at[a[n]] >= 0] for n in ('eyel', 'eyer')); r['S'] = r['V']
    s = r['sw'].any(1); C = draped()[0][0]; r['V'] = r['S'].copy(); r['V'][s] += np.einsum('nk,nkc->nc', r['sw'][s], C[r['si'][s]]); return r
def label(body, text, seed=0):
    """the body dressed for a job, with the division stencilled on back and chest: 'BIG|small|chest'"""
    job = next((j for j, q in JOBS.items() if q[1] == text), None); return outfit(body['who'], body['detail'], job, seed, text)
def outfit(who, detail=1, job=None, seed=0, text=None):
    """one crew member: body type, level of detail, job from JOBS; the same seed gives the same clothes at every level"""
    from meshkit import text_mesh
    library(); z = _LIB['raw']; b = _LIB['out']['deck', str(who), str(detail)]; r = dress(b, outfit_of(int(who), seed, job)); w = ((text or (JOBS[job][1] if job else ''))+'||').split('|')[:3]
    if detail == 'g' and not any(w) or not any(w): return r
    if 'bvh' not in _LIB: _LIB['bvh'] = BVHTree.FromPolygons(z['frontV'].tolist(), z['frontF'].tolist()), BVHTree.FromPolygons(z['coat0'].tolist(), z['coatF'].tolist())
    top, under = _LIB['bvh']; V, F, N = [], [], 0; split = {'2': 2, '1': 1}.get(str(detail), 0); one = not w[1]
    for t, size, zc, side in ((w[0], .100 if len(w[0]) < 5 else .070 if len(w[0]) < 7 else .054, 1.302 if not one else 1.270, -1), (w[1], .056 if len(w[1]) < 9 else .043, 1.198, -1), (w[2], .034 if len(w[2]) < 5 else .025, 1.150, 1)):
        if not t: continue
        v, f = text_mesh(t, size, font('labels')[0]); v = np.array(v)[:, :2]; f = tri(f)
        for _ in range(split if size > .03 else split-1):                    # letters are cut fine enough to lie on the curve of the back
            m = {}; mid = lambda i, j: m.setdefault((min(i, j), max(i, j)), len(v)+len(m)); f = np.array([q for x, y, s in f.tolist() for q in ((x, mid(x, y), mid(s, x)), (mid(x, y), y, mid(y, s)), (mid(s, x), mid(y, s), s), (mid(x, y), mid(y, s), mid(s, x)))]); v = np.concatenate([v, [(v[i]+v[j])/2 for i, j in m]])
        P = []
        for x, y in v:
            o = (side*.6, side*x+(.098 if side > 0 else 0), zc+y); c, n, _, _ = top.ray_cast(Vector(o), Vector((-side, 0, 0))); c, n = (np.array(c), np.array(n)) if c else (np.array([side*.14, o[1], o[2]]), np.array([side, 0, 0])); P.append(c+np.array([side*.0011, 0, 0]))
        P = np.array(P); q = normals(P, f).mean(0)[0]*side; V.append(P); F.append((f if q > 0 else f[:, ::-1])+N); N += len(P)
    P, F = np.concatenate(V), np.concatenate(F); c0, cf = z['coat0'], z['coatF']; si, sw = np.empty((N, 3), int), np.empty((N, 3))
    for i, p in enumerate(P): _, _, f, _ = under.find_nearest(Vector(p)); a, e, g = c0[cf[f]].astype(float); e, g, h = e-a, g-a, p-a; x, y, t, s, u = e@e, e@g, g@g, h@e, h@g; D = max(x*t-y*y, 1e-18); q = (t*s-y*u)/D, (x*u-y*s)/D; si[i] = cf[f]; sw[i] = 1-q[0]-q[1], *q
    ct = z['coat'][int(who)]; S = (np.einsum('nk,nkc->nc', sw, ct[si])+P-np.einsum('nk,nkc->nc', sw, c0[si])).astype(F32); w4 = np.einsum('nk,nkb->nb', sw.clip(0, 1), coat_weights()[si]); wi = np.argsort(-w4, 1)[:, :4]; ww = np.take_along_axis(w4, wi, 1); ww = (ww/ww.sum(1, keepdims=True)).astype(F32); si = si+garment_offsets()[2]; n = len(r['V']); C = draped()[0][0]
    for k, x in dict(V=S+np.einsum('nk,nkc->nc', sw, C[si]).astype(F32), S=S, wi=wi, ww=ww, si=si.astype(np.int32), sw=sw.astype(F32), flut=np.zeros(N, r['flut'].dtype), tone=np.zeros((N, 2), F32), F=(F+n).astype(np.int32), mat=np.full(len(F), len(r['names']), np.int32), uv=np.stack([P[F][..., 1], P[F][..., 2]], -1).astype(F32), tag=np.full(len(F), -1, r['tag'].dtype)).items(): r[k] = np.concatenate([r[k], x])
    r['names'] = np.append(r['names'], 'stencil'); return r
def coat_weights():
    """dense weights of the coat, recovered from the close-up body"""
    if 'cw' not in _LIB: z = _LIB['raw']; si, s = z['2|si'], z['2|sw'][:, 0] == 1; o = garment_offsets()[2]; i = np.nonzero(s & (si[:, 0] >= o) & (z['2|sw'][:, 1:].max(1) == 0))[0]; w = np.zeros((len(z['coat0']), NB)); np.put_along_axis(q := np.zeros((len(i), NB)), z['2|wi'][i].astype(int), z['2|ww'][i].astype(float), 1); w[si[i, 0]-o] = q; _LIB['cw'] = w
    return _LIB['cw']

# ------------------------------------------------------------------ moving a dressed body
def draped():
    """fold library of the garments -> offsets (poses, wind from four sides, flapping modes), how the modes play, features of the sample poses"""
    if 'cloth' not in _LIB:
        z = np.load(HERE+'/7_textures/crew_cloth.npz'); P = [np.concatenate([z[g+'_'+n] for g in 'tjv']) for n in DRAPE]; W = [np.concatenate([z[g+'_'+n][0] for g in 'tjv']) for n in GUST]; M = [np.concatenate([z[g+'_'+n][1+m] for g in 'tjv']) for n in GUST for m in range(MODES)]; _LIB['off'] = np.cumsum([0]+[z[g+'_stand'].shape[0] for g in 'tjv']); Y = np.stack([[z['%s_%s_play' % (g, n)] for n in GUST] for g in 'tjv']); L = Y.shape[2]-32; w = ss(0, 32, np.arange(32))[None, None, :, None]; Y = np.concatenate([Y[:, :, :32]*w+Y[:, :, L:]*(1-w), Y[:, :, 32:L]], 2)          # the end runs into the beginning
        J = human_J(); X = np.stack([vec(p) for p in DRAPE.values()]); R, _ = fk(X, J); _LIB['cloth'] = np.stack(P+W+M).astype(F32), Y, [np.array([feature(R[i], a, s) for i in range(len(X))]) for a, s in ((0, 'l'), (0, 'r'), (1, 'l'), (1, 'r'))], {b: R[0, IX[b]] for b in ('calf_l', 'calf_r', 'lowerarm_l', 'lowerarm_r', 'spine_03')}
    return _LIB['cloth']
def garment_offsets(): draped(); return _LIB['off']
def human_J():
    if "J" not in _LIB: _LIB["J"] = np.load(HERE+"/7_textures/crew_cloth.npz")["J"]
    return _LIB["J"]
def feature(R, arm, s):
    """how a limb is bent: direction of its first bone seen from the trunk, bend of the joint, direction of the second bone"""
    a, b, c = (IX['spine_03'], IX['upperarm_'+s], IX['lowerarm_'+s]) if arm else (IX['pelvis'], IX['thigh_'+s], IX['calf_'+s]); g = 1 if s == 'l' else -1; Q = R[a].T; r1, r2 = Q@R[b], Q@R[c]; d0 = _DIR0['arm' if arm else 'leg']; d1, d2 = r1@(d0[0]*[1, g, 1]), r2@(d0[1]*[1, g, 1]); return np.array([d1[0], g*d1[1], d1[2], .62*math.acos(max(-1., min(1., d1@d2))), .45*d2[0], .45*g*d2[1], .45*d2[2]])
_DIR0 = {'arm': (unit(np.array([-.003, .169, -.194])), unit(np.array([.190, .134, -.128]))), 'leg': (unit(np.array([.035, .043, -.431])), unit(np.array([-.012, .045, -.441])))}
def sway(R, t, wind, gust, seed, n=MODES):
    """share of every stored fold pattern: trousers, jersey, vest above the waist strap, vest below it, each for the left and right half. gust: one number, or steady push and flutter apart"""
    gust, beat = gust if isinstance(gust, tuple) else (gust, gust)
    _, Y, S, R0 = draped(); w = np.asarray(wind, float); K = len(DRAPE); L = Y.shape[2]; out = []
    for g, arm, bone in ((0, 0, 'calf_'), (1, 1, 'lowerarm_'), (2, 1, 'spine_03'), (2, 0, 'spine_03')):
        for q, s in enumerate('lr'):
            f = feature(R, arm, s); d = ((f-S[arm*2+q])**2).sum(1); a = np.exp(-(d-d.min())/.30); a /= a.sum(); c = np.zeros(K+4+4*n); c[:K] = a
            if gust: b = bone+s if g < 2 else bone; u = R0[b]@(R[IX[b]].T@w); h = math.hypot(u[0], u[1])+1e-6; e = np.array([max(0, -u[0]), max(0, u[0]), max(0, -u[1]), max(0, u[1])])**2/h*gust; k = .40+.60*a[0]; c[K:K+4] = e*k; c[0] -= (e*k).sum(); x = (t*48+seed*61.7+q*83*(g < 2)+g*29) % L % L; i = int(x); m = Y[g, :, i, :n]*(1-x+i)+Y[g, :, (i+1) % L, :n]*(x-i); c[K+4:] = (m*e[:, None]*(.45+.55*k)*(beat/gust)).ravel()
            out.append(c.astype(F32))
    return out
def ready(b):
    """dense weights and fold offsets of one body, worked out when it first moves"""
    n = len(b['S']); W = np.zeros((n, NB), F32); [np.add.at(W, (np.arange(n), b['wi'][:, k]), b['ww'][:, k]) for k in range(b['wi'].shape[1])]; m = {'2': MODES, '1': 5}.get(str(b['detail']), 2); K = len(DRAPE)+4; C = draped()[0][[*range(K), *(K+MODES*q+j for q in range(4) for j in range(m))]]; off = garment_offsets(); s = b['sw'].any(1); G = []
    for g, part in ((0, 0), (1, 1), (2, 2), (2, 3)):
        i = s & (b['si'].max(1) >= off[g]) & (b['si'].max(1) < off[g+1]); hem = ss(1.115, 1.055, b['S'][:, 2]*human_J()[0][2]/b['J'][0][2]); i = np.nonzero(i & ((hem < 1) if part == 2 else (hem > 0) if part == 3 else i))[0]
        if len(i): D = sum(C[:, b['si'][i, k]]*b['sw'][i, k][None, :, None] for k in range(3))*(1. if part < 2 else (1-hem if part == 2 else hem)[i][None, :, None]); y = b['S'][i, 1]; e = .03 if g == 0 else .08; G.append((part, slice(i[0], i[-1]+1) if i[-1]-i[0]+1 == len(i) else i, D.reshape(len(C), -1).astype(F32), np.repeat(ss(-e, e, y), 3).astype(F32)))
    f = np.nonzero(b['flut'] > 0)[0]; j = np.nonzero(s & (b['si'][:, 0] >= off[1]) & (b['si'][:, 0] < off[2]) & (b['sw'][:, 0] > .99) & (str(b['detail']) in '21'))[0]; at = np.full(n, -1); at[j] = np.arange(len(j)); F = at[b['F']]; F = F[(F >= 0).all(1)]          # sleeves and shirt with their neighbours, for ironing
    e = np.unique(np.concatenate([F[:, q] for q in ([0, 1], [1, 2], [2, 0], [1, 0], [2, 1], [0, 2])]), axis=0); r = np.arange(len(e))-np.searchsorted(e[:, 0], e[:, 0]); N = np.tile(np.arange(len(j))[:, None], (1, 6)); N[e[r < 6, 0], r[r < 6]] = e[r < 6, 1]; inn = np.zeros(0, bool); o = np.ones(len(j), F32); q, c = np.unique(np.sort(np.concatenate([F[:, q] for q in ([0, 1], [1, 2], [2, 0])]), 1), axis=0, return_counts=True); o[q[c == 1].ravel()] = 0; o *= ss(.09, .13, np.abs(b['S'][j, 1])).astype(F32)          # open edges and the chest stay as they are
    if len(b['ui']): x = b['S'][b['ut']]; d = b['S'][b['ui']]-np.einsum('nk,nkc->nc', b['uw'], x); c = cross(x[:, 1]-x[:, 0], x[:, 2]-x[:, 0]); c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9); h = (d*c).sum(1); inn = (h < -.7*np.linalg.norm(d, axis=1)) & (at[b['ui']] >= 0)
    b['_'] = W, G, f, m, (j, F, N, np.bincount(F.ravel(), minlength=len(j)).clip(1).astype(F32), o, at[b['ui']] if len(b['ui']) else np.zeros(0, int), inn, np.unique(b['F'][b['tag'] == [str(q) for q in b['tags']].index('glove')])); return b['_']
def deform(body, R, P, t=0., wind=(-1., 0, 0), gust=1., seed=0.):
    """skin one person: cloth folds with the bend of each limb, bellies and flaps in the wind (direction the air moves, in the person's own frame), eyes and face follow the two extra rows of fk"""
    W, G, f, nm, (j, jf, jn, jc, jo, ju, inn, jh) = body.get('_') or ready(body); J = body['J']; V = body['S']; A = R[:NB].astype(F32); T = (P[:NB]-np.einsum('bij,bj->bi', R[:NB], J)).astype(F32)
    if len(R) > NB:
        c = R[NB+1, 0, :].tolist()+[R[NB+1, 1, 0]]; k = np.array([c[0], c[1], max(0, c[2]), c[3], max(0, -c[2])], F32); V = V.copy()
        if len(body['mi']) and np.abs(k).max() > 1e-3: V[body['mi']] += (k@body['md'].reshape(len(SHAPES), -1)).reshape(-1, 3)
        for s, e in zip(('eyel', 'eyer'), body['eyes']):
            if len(body[s]): V[body[s]] = ((V[body[s]]-e)@R[NB].T+e).astype(F32)
    M = W@np.concatenate([A.reshape(NB, 9), T], 1); v = np.stack([M[:, 3*i]*V[:, 0]+M[:, 3*i+1]*V[:, 1]+M[:, 3*i+2]*V[:, 2]+M[:, 9+i] for i in range(3)], 1); Q = quats(R[:NB]).astype(F32); C = sway(R, t, wind, gust, seed, nm)
    for g, i, D, m in G:
        l, r = C[2*g]@D, C[2*g+1]@D; d = (r+(l-r)*m).reshape(-1, 3); q = W[i]@Q; q /= np.linalg.norm(q, axis=1, keepdims=True); a, w = q[:, 1:], q[:, :1]; k = 2*cross(a, d); v[i] += d+w*k+cross(a, k)
    if len(body['ui']):                       # what is worn beneath the coat stays beneath it
        i, w = body['ui'], body['uw']; a, b, c = (v[body['ut'][:, q]] for q in range(3)); n = cross(b-a, c-a); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); r = v[i]-a*w[:, :1]-b*w[:, 1:2]-c*w[:, 2:]; h = (r*n).sum(1, keepdims=True); p = n*np.clip(h+.011, 0, .06)*body['us']*(1-ss(.06, .12, np.sqrt(np.maximum((r*r).sum(1, keepdims=True)-h*h, 0))))
        if len(j):
            v[i[ju < 0]] -= p[ju < 0]; c = np.zeros((len(j), 3), F32); q, p = ju[inn], p[inn]; c[q] = p
            for _ in range(9): c += .6*(c[jn].mean(1)-c); c[q] = p          # the sleeve rises from under the edge in one smooth curve
            v[j] -= c
        else: v[i] -= p
    if len(j):                                # crumpled spots are ironed until neighbouring faces look the same way again
        x = v[j]
        for _ in range(3):
            c = cross(x[jf[:, 1]]-x[jf[:, 0]], x[jf[:, 2]]-x[jf[:, 0]]); c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12); g = np.sqrt(sum(np.bincount(jf.ravel(), np.repeat(c[:, q], 3), len(j))**2 for q in range(3)))/jc; w = ss(.04, .22, 1-g).astype(F32); w = (np.maximum(w, .8*w[jn].max(1))*jo)[:, None]
            for _ in range(4): x += w*.8*(x[jn].mean(1)-x)
        v[j] = x
    gust = gust[1] if isinstance(gust, tuple) else gust
    if len(f) and gust: w = np.asarray(wind, F32); x = body['S'][f]@np.array([31., 17., 43.], F32)+seed; v[f] += body['flut'][f, None].astype(F32)*gust*((.012+.010*np.sin(t*23+x*.15)+.006*np.sin(t*41+x*.3))[:, None]*w+(.007*np.sin(t*31+x*.2))[:, None]*np.array([-w[1], w[0], .4], F32)).astype(F32)
    z = v[jh, 2]; v[jh, 2] = np.where(z < .006, .006*np.exp(np.clip(z-.006, -.2, 0)/.03), z)          # a hand that rests on the deck flattens out on it
    return v
def cross(a, b): return np.stack([a[:, 1]*b[:, 2]-a[:, 2]*b[:, 1], a[:, 2]*b[:, 0]-a[:, 0]*b[:, 2], a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]], 1)

# ------------------------------------------------------------------ arms that reach, legs that stand, the seated pilot
def reach(X, P, J, S, target, hint, hand=None):
    """bend one arm so that the wrist arrives at a point (two-bone solution); edits a single pose vector in place"""
    L = bones(J)['len']; a, b = L['ua'], L['fa']; o = P[IX['upperarm_'+S.lower()]]; d = np.asarray(target, float)-o; D = np.linalg.norm(d); d = d/max(D, 1e-6); m = a+b; D = D if D < .94*m else .94*m+.058*m*(1-math.exp(-(D-.94*m)/(.058*m))); h = np.asarray(hint, float); h = unit(h-d*(h@d)); q = np.clip((a*a+D*D-b*b)/(2*a*D), -1, 1); u = d*q+h*math.sqrt(1-q*q); X[AT['ua'+S]] = u; X[AT['fa'+S]] = unit(d*D-u*a)
    if hand is not None: X[AT['ha'+S]] = unit(np.asarray(hand, float))
    return X
def support(R, P, J, s):
    """height of the lowest point of one leg (heel, ball, toe or knee) for a single pose"""
    return min([P[IX['calf_'+s], 2]-.057]+[P[i, 2]+R[i, 2]@a for i, a in bones(J)['sole'][s]])
def settle(X, J, up=(0., 0.)):
    """bend the legs until both of them stand on the deck; 'up' = height a stepping foot (left, right) may have"""
    X, X0, e0 = X.copy(), X, None; q = bones(J)['len']; L = q['th'], q['sh']
    for _ in range(5):
        R, P = fk(X, J); R, P = R[0], P[0]; h = [support(R, P, J, s)-u for s, u in zip('lr', up)]; k = int(h[1] > h[0]); e = h[k]-h[1-k]; e0 = e if e0 is None else e0
        if e < .001: break
        for i, share in ((k, 1.), (1-k, 0.)):
            s = 'lr'[i]; S = s.upper(); o, n, f = P[IX['thigh_'+s]], P[IX['calf_'+s]], P[IX['foot_'+s]].copy(); f[2] -= e*share-(0 if share else left); d = f-o; D = np.linalg.norm(d); M = .996*(L[0]+L[1])
            if share: q = math.sqrt(max(M*M-d[0]**2-d[1]**2, .01)); left = max(0., -d[2]-q); d[2] = max(d[2], -q); D = np.linalg.norm(d)                 # what a straight leg cannot reach is taken from the other one
            elif left < .002: break
            d = d/D; m = unit(n-o-d*((n-o)@d)+np.array([1e-4, 0, 0])); c = np.clip((L[0]**2+D*D-L[1]**2)/(2*L[0]*D), -1, 1); u = d*c+m*math.sqrt(1-c*c); X[AT['th'+S]] = u; X[AT['sh'+S]] = unit(d*D-u*L[0])
    return X0+(X-X0)*ss(.003, .009, e0)                                       # fades in, or a straight knee would snap when a pose drifts over a hard limit
SEAT = {**POSE['sit'], 'thL': (.97, .17, .06), 'thR': (.97, -.17, .06), 'shL': (.50, .02, -.86), 'shR': (.50, -.02, -.86), 'hL': 'grip', 'hR': 'grip', 'clL': (-.02, .02), 'clR': (-.02, .02)}
STICK, THROTTLE, FRAME = (.283, -.050, .115), (.245, .305, .115), (.405, -.345, .515)          # where the wrists are when the hands hold stick, throttles and the grip on the canopy frame, seen from the hip point
SALUTE = np.array([.142, -.272, -.002])                                  # wrist seen from the head joint while saluting
def pilot(yaw=0., pitch=0., t=0., stick=(0., 0.), nod=0., salute=0., throttle=0., pedals=0., thumb=0., grip=0., press=0., lean=0., shake=0., detail=1, eyes=(0., 0.), idle=1.):
    """seated aviator, the pelvis joint sits at the origin -> body, points.
    yaw, pitch: where he looks (left and down positive), spread over eyes, head and shoulders; a triple (eyes, head, shoulders) drives them one by one. stick: hand (forward, left) in metres; throttle: metres forward; pedals: -1..1 (right..left foot forward)
    salute, grip: 0..1 right hand to the helmet, on the canopy frame; thumb: 0..1 left, 0..-1 right thumb up; press: 0..1 pushed into the seat by the catapult; lean: radians to the left; shake: 0..1 buffeting"""
    if bpy and 'crew3' not in _LIB:                                       # a scene file that was saved with an older crew: its pilots get today's body, or the film could not move them
        _LIB['crew3'] = 1; n = {len(q['V']) for k, q in library().items() if k[0] == 'pilot'}
        for o in bpy.data.objects:
            if o.name[:6] == 'Pilot_' and o.type == 'MESH' and len(o.data.vertices) not in n: o.data = to_mesh(o.name, *pilot(t=len(o.name)))
    b = library()['pilot', '0', str(detail)]; J = b['J']; s_ = lambda f, k: math.sin(t*f+k)+.5*math.sin(t*f*2.3+k*3.1); br = math.sin(t*1.55)*idle; q = shake*.02
    ey, hy, cy = yaw if np.ndim(yaw) else (.20*yaw, .64*yaw, .16*yaw+.30*math.copysign(max(0, abs(yaw)-1.1), yaw)); ep, hp, cp = pitch if np.ndim(pitch) else (.22*pitch, .74*pitch, .04*pitch); bx, by = (q*s_(47, 1)+.5*q*s_(71, 2), q*s_(53, 4)+.5*q*s_(83, 5)) if shake else (0., 0.); hy = max(-1.3, min(1.3, hy))
    X = vec({**SEAT, 'pelvisE': (lean*.10, -.16-.085*press, 0), 'chestE': (.010*s_(.7, 0)*idle+lean*.38+bx, .03+.010*br-.05*press+cp+by, cy), 'headE': (.06*math.sin(hy)-lean*.42-bx*1.6, .20+hp+nod-.17*press-.35*by-.008*br, hy+.012*s_(.9, 2)*idle), 'twR': .9, 'twL': -.5, 'face': (ey+eyes[0], -ep+eyes[1], ss(.955, .985, math.sin(t*1.9)*.5+.5)*idle*.9, 0, 0, -.25*press)})
    a = pedals*.075; X[AT['shL']] = unit(X[AT['shL']]+[a, 0, 0]); X[AT['shR']] = unit(X[AT['shR']]-[a, 0, 0]); X[AT['ftL']] = unit(X[AT['ftL']]+[0, 0, .25-1.6*a]); X[AT['ftR']] = unit(X[AT['ftR']]+[0, 0, .25+1.6*a]); mix = lambda u, v, w: np.asarray(u, float)*(1-w)+np.asarray(v, float)*w; w3 = ss(0, 1, salute); g = ss(0, 1, grip); th = ss(0, 1, max(0, thumb)); tr = ss(0, 1, max(0, -thumb)); H = {k: np.array(v, float) for k, v in HAND.items()}
    R = [(np.add(STICK, (stick[0], stick[1], -.35*abs(stick[0]))), (-.5, -.9, -.5), (.80, .34, .10), .9, 'grip'), (FRAME, (-.30, -.30, -1.), (.55, -.10, .83), -.25, 'grip'), ((.330, -.215, .400), (-.25, -.8, -.7), (.15, .10, 1.), .35, 'thumb'), ((0, 0, 0), (.75, -.35, -.80), (0, 1, 0), .40, 'flat')]; c = R[0]
    for n, w in ((1, g), (2, tr), (3, w3)): c0 = c; u = R[n]; c = (mix(c[0], u[0], w)+np.array([.03, -.075, 0])*4*w*(1-w), mix(c[1], u[1], w), mix(c[2], u[2], w), c[3]*(1-w)+u[3]*w, mix(H[c[4]] if isinstance(c[4], str) else c[4], H[u[4]], w))
    L = (np.add(THROTTLE, (throttle, 0, .18*throttle)), (-.6, .6, -.7), (.95, -.02, -.12), -.5, H['grip']); u = ((.340, .235, .400), (-.25, .8, -.7), (.15, -.10, 1.), -.35, H['thumb']); L = (mix(L[0], u[0], th)+np.array([.03, .05, 0])*4*th*(1-th), mix(L[1], u[1], th), mix(L[2], u[2], th), L[3]*(1-th)+u[3]*th, mix(L[4], u[4], th)); X[AT['twR']], X[AT['twL']] = c[3], L[3]; X[AT['hR']], X[AT['hL']] = H[c[4]] if isinstance(c[4], str) else c[4], L[4]
    for _ in range(3):
        Q, P = fk(X, J); P = P[0]; o = P[IX['pelvis']]
        if w3: q = Q[0, IX['head']]; hd = q@np.array([-.10, .74, .66]); c = (mix(c0[0], np.maximum(P[IX['head']]+q@SALUTE-o, (.03, -.295, 0)), w3)+np.array([.03, -.075, 0])*4*w3*(1-w3), c[1], mix(c0[2], hd, w3), *c[3:])          # fingertips to the right edge of the visor; the elbow stays clear of the canopy
        reach(X, P, J, 'R', o+c[0], c[1], c[2]); reach(X, P, J, 'L', o+L[0], L[1], L[2])
    R, P = fk(X, J); o = P[0, IX['pelvis']]; pilot.wrists = [(P[0, IX['hand_'+s]]-o).round(3).tolist() for s in 'rl']; pilot.fists = [((P[0, IX['middle_01_'+s]]*.6+P[0, IX['middle_03_'+s]]*.4)-o).round(3).tolist() for s in 'rl']; pilot.head = (P[0, IX['head']]-o).round(3).tolist(); return b, deform(b, R[0], P[0], t, (-1., 0, 0), .02, 0.)-o.astype(F32)

# ------------------------------------------------------------------ Blender side
def stuff():
    """every material name a person can wear"""
    return 'jersey rib coat coatedge trouser khaki camo zip velcro strapblack plastic steelgear black redbead clearplastic orangeplastic gearolive tape cracktape capcloth cranial softblack earcup earcupblack redcord elastic greydark lensclear lensamber lensdark lace rubber boot glove glovetan glovegreen glovepad watchface leather gearblack wandlens yellowmetal chain knitcloth knitolive hair skin eye limbus iris pupil teeth stencil flight vest gsuit strap fitting pilothelmet pilotvisor maskgrey hose paper'.split()
def wardrobe():
    """materials of skin, cloth and gear; made when the first person becomes a mesh, and again after somebody has reset the plain ones"""
    M = bpy.data.materials; j = M.get('jersey')
    if j and 'rib' in M and (j.node_tree.nodes.get('crew2') or not any(q.type == 'ATTRIBUTE' for q in j.node_tree.nodes)): return
    import meshkit; from materials import new, flat
    def start(name):
        m, n = new(name); meshkit.TILE[name] = 1.; i = n('ShaderNodeObjectInfo').node; i.name = 'crew2'; r = i.outputs['Random']; at = lambda k: n('ShaderNodeAttribute', out=1, attribute_name=k); T = n('ShaderNodeSeparateXYZ', at('tone')).node.outputs; w = n('ShaderNodeVectorMath', at('rest'), n('ShaderNodeCombineXYZ', n.mul(r, 37.), n.mul(r, 91.), n.mul(r, 53.)), operation='ADD'); return n, i.outputs['Color'], i.outputs['Alpha'], r, w, n.mul(T[0], T[1]), n.mul(T[2], T[1])
    def cloth(name, c=None, k=.03, relief=.5, rough=.9, dirt=.5, fade=.25, sheen=.12, crumple=.0010, shade=1., sat=(.80, 1.), val=(.70, 1.), rib=0., spec=.22, blot=None):
        """woven or knitted fabric: sun-bleached, greasy where hands and deck touch it, dark along seams, finely crumpled; colour of the person when c is missing"""
        n, col, _, r, w, cav, grime = start(name); q = n('ShaderNodeHueSaturation', n('ShaderNodeMath', .487, n.mul(r, .026), operation='ADD'), n.lerp(r, *sat), n.lerp(n.f('FRACT', n.mul(r, 7.31)), *val), 1., col) if c is None else n.mix(r, tuple(x*.88 for x in c), tuple(x*1.18 for x in c)); q = q if shade == 1. else n.mix(1., q, (shade,)*3, 'MULTIPLY')
        big, mid, fine = n.noise(3.1, w, 5., .62), n.noise(12., w, 5., .68), n.noise(85., w, 3., .6)
        if blot: p1, p2 = n.noise(9., w, 3., .5), n.noise(13., n('ShaderNodeVectorMath', w, (5., 3., 9.), operation='ADD'), 3., .5); q = n.mix(n.ss(p1, .50, .53), q, blot[0]); q = n.mix(n.ss(p2, .56, .585), q, blot[1])
        q = n.mix(n.mul(n.ss(big, .42, .72), fade), q, n.mix(.60, q, (.46, .45, .42))); q = n.mix(n.mul(n.ss(fine, .35, .75), .16), q, n.mix(.6, q, (.02, .02, .02))); st = n.mul(n.ss(n.add(n.mul(mid, .60), n.mul(big, .40)), .505, .64), n.ss(fine, .25, .6, .5, 1.)); sp = n.ss(n.noise(31., w, 2., .5), .705, .75, 0., .7); gr = n.mul(grime, n.ss(mid, .28, .62)); st = n.sat(n.add(n.mul(n.f('MAXIMUM', st, sp), dirt), n.mul(gr, .85)))
        q = n.mix(st, q, n.mix(.80, q, (.020, .017, .014))); q = n.mix(n.mul(cav, .72), q, n.mix(.85, q, (.010, .009, .008))); wr = n.add(n.mul(n.noise(21., w, 4., .55), .7), n.mul(n.noise(66., w, 3., .55), .3)); h = n('ShaderNodeBump', .55, crumple*6, Height=wr, Normal=n.nmap(n.img('cloth_normal', n.uv(1/k)), relief))
        if rib: u = n('ShaderNodeSeparateXYZ', n('ShaderNodeUVMap', uv_map='UVMap')).node.outputs; h = n('ShaderNodeBump', .5, .0012, Height=n.f('SINE', n.mul(u[1], TAU/rib)), Normal=h)
        b = n.bsdf(Base_Color=q, Roughness=n.lerp(st, rough, rough-.20), Normal=h); i = b.node.inputs; i['Sheen Weight'].default_value = sheen; i['Sheen Roughness'].default_value = .45; i['Specular IOR Level'].default_value = spec; n.end(b)
    def hard(name, c, rough=.45, metal=0., worn=.35, under=None, spec=.5, scale=1., coat=0.):
        """plastic, rubber, leather or metal with finger marks, scuffs and dust"""
        n, _, _, r, w, cav, grime = start(name); a, f = n.noise(16.*scale, w, 5., .65), n.noise(120.*scale, w, 3., .6); q = n.mix(n.mul(n.ss(a, .48, .70), worn), c, n.mix(.55, c, under or (.16, .15, .13))); q = n.mix(n.mul(n.ss(f, .62, .72), worn*.8), q, under or n.mix(.5, c, (.30, .28, .25))); q = n.mix(n.mul(n.f('MAXIMUM', cav, grime), .7), q, (.012, .011, .010)); b = n.bsdf(Base_Color=q, Roughness=n.lerp(a, rough-.10, min(1, rough+.14)), Metallic=metal, Normal=n('ShaderNodeBump', .25, .0010, Height=f)); b.node.inputs['Specular IOR Level'].default_value = spec
        if coat: b.node.inputs['Coat Weight'].default_value = coat; b.node.inputs['Coat Roughness'].default_value = .15
        n.end(b)
    cloth('jersey', k=.022, relief=.30, dirt=.30, fade=.16, sheen=.22, crumple=.0012); cloth('rib', k=.022, relief=.30, dirt=.35, shade=.80, fade=.12, sheen=.22, crumple=.0004); cloth('coat', k=.035, relief=.45, rough=.80, dirt=.62, fade=.24, sheen=.06, crumple=.0014, sat=(.88, 1.02), val=(.66, .94), spec=.32); cloth('coatedge', shade=.58, k=.02, relief=.4, dirt=.45, sat=(.5, .8), val=(.5, .8), sheen=.05, crumple=.0004)
    cloth('trouser', (.020, .024, .038), relief=.45, dirt=.42, fade=.30, crumple=.0014); cloth('khaki', (.150, .122, .080), relief=.45, dirt=.55, fade=.30, crumple=.0014); cloth('camo', (.072, .082, .062), relief=.45, dirt=.35, crumple=.0014, blot=((.030, .038, .036), (.125, .118, .088))); cloth('flight', (.062, .072, .046), relief=.40, dirt=.22, fade=.22, crumple=.0014); cloth('vest', (.050, .052, .036), relief=.6, dirt=.35, k=.045, crumple=.0010); cloth('gsuit', (.046, .054, .036), relief=.45, dirt=.28, rough=.72, spec=.4, crumple=.0016)
    for q, c, k in (('capcloth', (.022, .024, .030), .02), ('knitcloth', (.020, .021, .024), .016), ('knitolive', (.060, .058, .040), .016), ('gearblack', (.015, .015, .016), .03), ('gearolive', (.056, .054, .036), .035)): cloth(q, c, k, .55, crumple=.0008, rib=.0045 if q[:4] == 'knit' else 0.)
    for q, c in (('strapblack', (.013, .013, .014)), ('strap', (.105, .098, .070)), ('elastic', (.018, .018, .020)), ('lace', (.012, .012, .012)), ('velcro', (.010, .010, .011)), ('redcord', (.34, .018, .014))): cloth(q, c, .018, .8, .85, .3, .2, .05, .0003)
    cloth('glove', (.024, .024, .026), .02, .5, .72, .35, .2, .05, .0008, spec=.35); cloth('glovetan', (.27, .165, .075), .02, .25, .66, .75, .25, .05, .0010, spec=.35); cloth('glovegreen', (.072, .078, .048), .02, .5, .78, .45, .2, .08, .0008); hard('glovepad', (.018, .018, .019), .55); hard('leather', (.115, .052, .022), .50, worn=.5, under=(.22, .13, .07)); hard('boot', (.012, .011, .010), .56, worn=.42, under=(.075, .068, .058)); hard('rubber', (.014, .014, .014), .72, worn=.5)
    for q, c, r in (('plastic', (.016, .016, .017), .38), ('black', (.012, .012, .013), .45), ('softblack', (.013, .013, .014), .68), ('zip', (.014, .014, .015), .55), ('greydark', (.050, .052, .055), .45), ('hose', (.032, .034, .036), .55), ('earcup', (.50, .43, .29), .42), ('earcupblack', (.020, .020, .021), .42), ('maskgrey', (.24, .25, .25), .42), ('orangeplastic', (.80, .13, .010), .35), ('redbead', (.46, .016, .014), .32)): hard(q, c, r, worn=.45 if q[:6] == 'earcup' else .3)
    hard('steelgear', (.42, .41, .39), .36, .9, .4, (.12, .09, .07)); hard('fitting', (.105, .105, .100), .36, .75, .5, (.45, .44, .42)); hard('yellowmetal', (.62, .36, .02), .42, 0., .8, (.12, .10, .09)); hard('chain', (.185, .165, .145), .50, .8, .9, (.105, .046, .020), scale=2.); flat('clearplastic', (.55, .56, .56), .08, Coat_Weight=1.); flat('wandlens', (.90, .26, .015), .22, emit=.35, Coat_Weight=.6); flat('watchface', (.010, .012, .014), .06, Coat_Weight=1.); flat('paper', (.66, .65, .58), .8)
    for q, c, big in (('tape', (.60, .61, .60), 1.), ('cracktape', (.66, .67, .66), 1.)):          # reflective tape: silver, cracked and rubbed grey, not a mirror
        n, _, _, r, w, _, gr = start(q); a, f = n.noise(9., w, 5., .7), n('ShaderNodeTexVoronoi', w, Scale=95., feature='DISTANCE_TO_EDGE'); k = n.mul(n.ss(f, .055, .015), n.ss(a, .42, .60)); g = n.ss(n.noise(28., w, 5., .7), .50, .74); c = n.mix(n.f('MAXIMUM', n.mul(k, .85), n.mul(g, .60)), c, (.085, .080, .072)); b = n.bsdf(Base_Color=c, Roughness=n.lerp(g, .34, .62), Metallic=n.lerp(g, .55, .15), Normal=n('ShaderNodeBump', .5, .0016, Height=n.add(n.noise(34., w, 4., .6), n.mul(k, -.5)))); n.end(b)
    n, col, _, r, w, _, _ = start('cranial'); g = n.rgb(n.img('grunge', n.uv(3.))); a, f = n.noise(14., w, 6., .72), n.noise(70., n('ShaderNodeVectorMath', w, (1., 1., .22), operation='MULTIPLY'), 3., .6); q = n.mix(.12, col, (.30, .29, .26)); q = n.mix(n.ss(g[0], .42, .88, 0., .50), q, n.mix(.8, q, (.035, .030, .024))); chip = n.f('MAXIMUM', n.ss(a, .625, .640), n.mul(n.ss(f, .66, .68), n.ss(a, .45, .55))); q = n.mix(n.mul(chip, .80), q, (.34, .32, .28)); q = n.mix(n.mul(n.ss(n.noise(5., w, 4., .6), .52, .70), .30), q, (.050, .044, .036)); b = n.bsdf(Base_Color=q, Roughness=n.f('MAXIMUM', n.lerp(g[0], .30, .58), n.mul(chip, .6)), Coat_Weight=.18, Coat_Roughness=.25, Normal=n('ShaderNodeBump', .4, .0012, Height=n.add(n.mul(chip, -1.), n.mul(a, .35)))); n.end(b)
    n, _, _, r, w, _, _ = start('pilothelmet'); g = n.rgb(n.img('grunge', n.uv(3.))); b = n.bsdf(Base_Color=n.mix(n.ss(g[0], .45, .9, 0., .40), (.36, .37, .37), (.16, .16, .155)), Roughness=n.lerp(g[0], .30, .55), Coat_Weight=.25, Coat_Roughness=.18); n.end(b); flat('pilotvisor', (.010, .011, .014), .025, Coat_Weight=1., Coat_Roughness=.015, Coat_Tint=(1., .86, .62, 1.))
    n, _, tone, r, w, red, hair = start('skin'); a, f, p = n.noise(30., w, 4., .6), n.noise(230., w, 3., .6), n('ShaderNodeTexVoronoi', w, Scale=620.); c = n.mix(tone, n.mix(a, (.050, .023, .013), (.094, .047, .029)), n.mix(a, (.375, .190, .124), (.500, .280, .192))); c = n.mix(n.mul(red, .50), c, n.mix(tone, (.085, .026, .018), (.46, .125, .085))); c = n.mix(n.mul(n.ss(n.noise(75., w, 3., .5), .63, .72), .22), c, n.mix(.6, c, (.16, .06, .03))); c = n.mix(n.mul(hair, n.ss(f, .30, .62, .45, 1.)), c, n.mix(.80, c, (.020, .013, .010))); b = n.bsdf(Base_Color=c, Roughness=n.lerp(a, .38, .52), Subsurface_Weight=.16, Subsurface_Radius=(1., .35, .2), Subsurface_Scale=.008, Normal=n('ShaderNodeBump', .35, .0010, Height=n.add(n.mul(p, .6), n.mul(f, .5)))); b.node.inputs['Specular IOR Level'].default_value = .42; n.end(b)
    n, _, _, r, w, _, _ = start('iris'); k = n.noise(900., w, 2., .6); c = n.mix(n.f('GREATER_THAN', r, .55), (.095, .042, .016), (.10, .17, .22)); c = n.mix(n.f('GREATER_THAN', r, .82), c, (.09, .12, .06)); n.end(n.bsdf(Base_Color=n.mix(n.ss(k, .35, .65), c, n.mix(.55, c, (.012, .010, .010))), Roughness=.08, Coat_Weight=1., Coat_Roughness=.01))
    for q, c in (('eye', (.60, .55, .50)), ('limbus', (.060, .048, .042)), ('pupil', (.002, .002, .002))): flat(q, c, .10, Coat_Weight=1., Coat_Roughness=.01)
    flat('teeth', (.62, .56, .46), .22, Coat_Weight=.5); flat('hair', (.020, .012, .008), .48); n, _, _, r, w, _, _ = start('stencil'); a = n.noise(60., w, 4., .7); n.end(n.bsdf(Base_Color=n.mix(n.ss(a, .54, .66, 0., .55), (.012, .012, .013), (.075, .068, .055)), Roughness=.82))
    for q, tint, k, ref in (('lensclear', (.90, .92, .91), 1.5, .02), ('lensamber', (.80, .42, .09), 1.6, .04), ('lensdark', (.045, .045, .050), 1.9, .10)): m, n = new(q); f = n.f('MINIMUM', n.add(n('ShaderNodeFresnel', n.lerp(n('ShaderNodeNewGeometry', out=6), k, 1/k)), ref), 1.); n.end(n('ShaderNodeMixShader', f, n('ShaderNodeBsdfTransparent', (*tint, 1)), n('ShaderNodeBsdfGlossy', (1, 1, 1, 1), Roughness=.03)))
def to_mesh(name, body, v=None):
    """body as a Blender mesh with its materials; the attributes 'rest' and 'tone' carry cloth coordinates and stains"""
    wardrobe(); me = bpy.data.meshes.new(name); F = body['F']; k = len(body['V']); u, mi = np.unique(body['mat'], return_inverse=True); me.vertices.add(k); me.vertices.foreach_set('co', np.asarray(body['V'] if v is None else v, F32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F)*3, 3, dtype=np.int32))
    for m in u: m = str(body['names'][m]); me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv', body['uv'].ravel())
    for a, x in (('rest', body.get('S', body['V'])), ('tone', np.stack([body['tone'][:, 0], np.ones(k), body['tone'][:, 1]], 1))): me.attributes.new(a, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(x, F32).ravel())
    me.shade_smooth(); return me

if __name__ == '__main__':                                                 # nothing: self-check; --build: bodies and gear again (1 min); --drape: cloth simulation first (45 min)
    if {'--build', '--drape'} & set(sys.argv): needs('blender')
    t = time.time()
    if '--drape' in sys.argv: H = human(); out = {'J': H[2]}; drape(H, out); np.savez_compressed(HERE+'/7_textures/crew_cloth.npz', **out); print('draped in %.0f s' % (time.time()-t))
    if {'--build', '--drape'} & set(sys.argv): _LIB.clear(); L = library(True); [print(k, len(v['V']), 'points', len(v['F']), 'triangles') for k, v in L.items()]; print('built in %.0f s' % (time.time()-t))
    L = library(); size = lambda b: len(b['F']); assert max(size(outfit(w, 'g', j, 3)) for w in (1, 4, 5) for j in JOBS) < 5600
    for w in range(len(TYPES)):                                            # every pose on every body: bones only rotate, both boots on the deck, all levels equally tall
        J = L['deck', str(w), '1']['J']; X = np.stack([settle(vec(p), J) for n, p in POSE.items() if n != 'sit']); R, P = fk(X, J); assert np.allclose(np.linalg.det(R[:, :NB]), 1, atol=1e-2); low = np.array([[support(R[i], P[i], J, s) for s in 'lr'] for i in range(len(X))]); assert np.abs(low).max() < .02, (w, [n for n in POSE if n != 'sit'][int(np.abs(low).max(1).argmax())], np.abs(low).max())
        tall = [np.ptp(deform(L['deck', str(w), d], R[0], P[0], gust=0.)[:, 2]) for d in LEVEL]; assert np.ptp(tall) < .02, tall
    for d in LEVEL:
        b = outfit(1, d, 'chains', 2); t = time.time(); [deform(b, R[i % len(R)], P[i % len(R)], i*.04) for i in range(24)]; print('level %s: %d triangles, %.1f ms a person and frame' % (d, size(b), (time.time()-t)/24*1000)); assert np.isfinite(deform(b, R[1], P[1], 1.)).all()
    for kw in ({}, dict(yaw=.9, press=1.), dict(lean=.4, pitch=.4)): pilot(**kw); assert np.allclose(pilot.wrists, [STICK, THROTTLE], atol=.012), pilot.wrists
    pilot(grip=1.); assert np.allclose(pilot.wrists[0], FRAME, atol=.02), pilot.wrists; print('pilot holds stick, throttles and the grip on the canopy frame; feet of all types on the deck')
