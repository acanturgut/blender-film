"""Game models of the island base, third part: its soldiers and the weapons. Five kits on five bodies, each at three levels of detail with a texture sheet of its own. One skeleton: the crew's, with four bones more for rifle, sling and radio handset, so the crew's clips fit these soldiers too.
python 6_code/game_models/export_men.py <stage ...>     stages: soldiers, weapons, clips (numbers only); env ONLY=kit,kit for a quick look"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import os, sys, math, time, collections, numpy as np, bpy, bmesh
import export_yard as Y, export_base as X, soldiers as S, crew, motion as M, strike, army_tank as K
from export_base import E, Geo, Matrix, D, TAU, new
from soldiers import IX, NB, lerp, slerp, Rz, Ry, Rx, ss, unit
FPS = E.FPS; ONLY = [k for k in os.environ.get('ONLY', '').split(',') if k]
KITS = dict(rifleman=('rifle', 0, 5), signaller=('radio', 3, 2), gunner=('gunner', 1, 4), officer=('officer', 7, 1), tanker=('tanker', 2, 3))          # kit, body type, chance
MORE = dict(weapon='hand_r', handset='spine_03', sling_front='spine_03', sling_back='spine_03'); NAMES = crew.BONES+list(MORE); PAR = {**crew.PAR, **MORE}; NO = {b: i for i, b in enumerate(NAMES)}; CH = IX['spine_03']
HARD = {'s_gun', 's_poly', 's_mag', 's_radio', 's_dark', 's_rub', 's_pad', 's_glass', 's_brass'}          # their edges stay edges

# ------------------------------------------------------------------ what hangs between rifle, body and radio
def curve(K, n):
    """n points at even distances on a smooth curve through the knots K -> points, place of each between the knots"""
    Q = np.vstack([2*K[0]-K[1], K, 2*K[-1]-K[-2]]); t = np.linspace(0, 1, 40, endpoint=False)[:, None]; C = np.vstack([.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])]+[K[-1:]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; q = np.linspace(0, L[-1], n); return np.stack([np.interp(q, L, C[:, k]) for k in range(3)], 1), np.interp(q, L, np.arange(len(C))/40)
def chest(b, R, P):
    """places on the chest of body b, given in its own standing pose, for a pose of the shared skeleton; heights as a share of the way from the hips to the neck"""
    j = b['J']; return lambda *p: P[CH]+R[CH]@(np.array(p)-j[CH]), lambda t: j[0][2]+t*(j[IX['neck_01']][2]-j[0][2])
def knots(b, R, P, o, G):
    """the sling as in soldiers.Soldier.strap: ring in front, chest, left shoulder, back, right side, ring at the stock"""
    W, z = chest(b, R, P); xf, xb, zt, xt = b['strap']; a, c = o+G@np.array([.363, .018, -.006]), o+G@np.array([-.269, 0, -.090]); return np.array([a, lerp(a, W(xf, .10, z(.62)), .55), W(xf-.005, .105, z(.76)), W(.045, .112, zt+.006), W(.0, .114, zt+.019), W(-.055, .106, zt+.008), W(xt, .080, z(.845)), W((xt+xb)/2-.004, .040, z(.74)), W(xb+.03, -.10, z(.48)), W(-.03, -.232, z(.36)), lerp(c, W(.03, -.235, z(.34)), .45), c])
def outward(R, P, C, t): a = R[CH][:, 2]; N = C-P[CH]-((C-P[CH])@a)[..., None]*a; return unit(N-t*(N*t).sum(-1, keepdims=True))
def frame(R, P, K, i): t = unit(K[i+1]-K[i-1]); N = outward(R, P, K[i], t); return np.stack([t, np.cross(t, N), N], 1)
def hung(R, P): C = R[CH]; o, a, b, c = S.GUN['hang'][:4]; return P[CH]+C@np.array(o), C@Rz(a)@Ry(-b)@Rx(c)          # rifle in front of the chest, held by the sling alone
def axes(z, x): z = unit(z); x = np.asarray(x, float); x = unit(x-z*(x@z)); return np.stack([x, np.cross(z, x), z], 1)
EAR = axes([-.70, .39, .60], [0, -1, 0])          # its axes at the ear: x towards the head, z from the mouth to the ear
def phone(b, R, P, w):
    """handset: on the left strap, or (w = 1) at the ear, or on the way between the two"""
    W, z = chest(b, R, P); H, Q = R[IX['head']], P[IX['head']]; return lerp(W(b['strap'][0]+.026, .098, z(.66)), Q+H@np.array([.064, .122, .020]), w)+R[CH][:, 0]*.05*math.sin(math.pi*w), slerp(R[CH]@Rz(math.pi+.25)@Ry(-.10), H@EAR, w)
def extra(b, R, P, gun, w):
    """places and turns of the four bones for one moment"""
    o, G = gun or hung(R, P); K = knots(b, R, P, o, G); p, Q = phone(b, R, P, w); return np.array([o, p, K[1], K[10]]), np.array([G, Q, frame(R, P, K, 1), frame(R, P, K, 10)])

# ------------------------------------------------------------------ bodies
def rest(J): return np.tile(np.eye(3), (NB+2, 1, 1)), np.vstack([J, np.zeros((2, 3))])
def body(kit, d, who, seed, J):
    """dressed soldier in the rest pose of the shared skeleton -> what crew.to_mesh wants, four bones and shares for every point"""
    b = S.equip(who, d, kit, seed); f = dict(b); j = b['J']; q = b['q']; V = crew.deform(b, np.tile(np.eye(3), (NB, 1, 1)), j, gust=0); W = b['_'][0].copy(); U = b['ui']; W[U] += b['us']*(np.einsum('nk,nkb->nb', b['uw'], W[b['ut']])-W[U]) if len(U) else 0
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w /= w.sum(1, keepdims=True); own = [(V+np.einsum('nk,nkc->nc', w, (J-j)[i]), i, w)]; R, P = rest(J); gun = hung(R, P); smooth = lambda x: x*x*(3-2*x)
    def add(g, P, a, b_, x, dust=.1): S.wear(f, g, bone='pelvis', dust=dust); own.append((P, np.stack([a, b_, 0*a, 0*a], 1), np.stack([1-x, x, 0*x, 0*x], 1)))
    if S.CARRY[kit][0]:
        n = {2: 40, 1: 28, 0: 14}[q]; C, k = curve(knots(b, R, P, *gun), n); t = unit(np.gradient(C, axis=0)); N = outward(R, P, C, t); s = np.cross(t, N)*.0115; g = Geo(); g.add([(k_*.04, y, z) for k_ in range(n) for y, z in ((-.014, 0), (.014, 0), (.014, .002), (-.014, .002))], [(4*k_+a, 4*k_+a+4, 4*k_+c+4, 4*k_+c) for k_ in range(n-1) for a, c in ((0, 1), (2, 3))], 's_strap')
        B = np.array([NB, NB+2]+[CH]*8+[NB+3, NB]); a = np.minimum(k.astype(int), 10); add(g, np.stack([C-s, C+s, C+s+N*.002, C-s+N*.002], 1).reshape(-1, 3), np.repeat(B[a], 4), np.repeat(B[a+1], 4), np.repeat(smooth(k-a), 4))
    if kit == 'radio':
        o, G = phone(b, R, P, 0.); g = S.handset(); v = np.array(g.v, float); z = np.zeros(len(v), int); add(g, v@G.T+o, z+NB+1, z+NB+1, z*0.); g = Geo(); n = 44; m = 4; g.loft([[(k*.02, .004*math.cos(TAU*i/m), .004*math.sin(TAU*i/m)) for i in range(m)] for k in range(n)], 's_poly', False, False)
        F, h = chest(b, R, P); xb = b['strap'][1]; a, e = o+G@np.array([0, 0, -.115]), F(xb+.03, .10, h(.86)); C, k = curve(np.array([a, a+G@np.array([0, 0, -.05]), lerp(a, F(.05, .20, h(.50)), .6), F(-.06, .205, h(.62)), e]), n); t = unit(np.gradient(C, axis=0)); A = unit(np.cross(t, [.3, .2, 1.])); Q = np.cross(t, A); z = np.zeros(n*m, int)
        add(g, np.stack([C+(A*math.cos(TAU*i/m)+Q*math.sin(TAU*i/m))*.0036 for i in range(m)], 1).reshape(-1, 3), z+CH, z+NB+1, np.repeat(np.interp(k, [0, 1, 2, 3], [1, 1, .4, 0]), m))
    f['V'], I, W = (np.concatenate([q_[n_] for q_ in own]) for n_ in range(3)); return f, I, W
def edges(me, angle):
    """sharp where hard things have corners; cloth and skin stay round"""
    bm = bmesh.new(); bm.from_mesh(me); H = [m.name in HARD for m in me.materials]
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and all(H[f.material_index] for f in e.link_faces) and e.calc_face_angle(0) > angle)
    bm.to_mesh(me); bm.free()
def weigh(o, I, W):
    bm = bmesh.new(); bm.from_mesh(o.data); d = bm.verts.layers.deform.verify(); [o.vertex_groups.new(name=b) for b in NAMES if b not in o.vertex_groups]
    for v, i, w in zip(bm.verts, I.tolist(), W.tolist()):
        for k, x in zip(i, w):
            if x > .002: v[d][k] = v[d].get(k, 0)+x
    bm.to_mesh(o.data); bm.free()
def fewer(o, n):
    """collapses edges until n triangles are left"""
    k = sum(len(p.vertices)-2 for p in o.data.polygons)
    if k <= n: return
    m = o.modifiers.new('few', 'DECIMATE'); m.ratio = n/k; m.use_collapse_triangulate = True; bpy.context.view_layer.objects.active = o; [q.select_set(q == o) for q in D.objects]; bpy.ops.object.modifier_apply(modifier='few')
FINE = dict(s_skin=2.1, s_glove=1.3, s_glove2=1.3, s_dark=.5)          # how much of the sheet each thing gets; the face is what people look at
def paint(o, name, px, eyes=()):
    """bakes o into its own sheet"""
    me = o.data; n = [m.name for m in me.materials]; k = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', k); f = np.array([FINE.get(q, 2.4 if q in eyes else 1.) for q in n])[k]; X.unfold(o, name, px, lambda c, N, clear: f*np.clip(.25+1.3*clear, .25, 1)); X.burn(o, None, name, max(256, px//X.DRAFT), max(1, 16//X.DRAFT))
    me.materials.clear(); me.materials.append(new(name+'_skin')[0]); me.polygons.foreach_set('material_index', np.zeros(len(k), np.int32)); U = me.uv_layers; U.remove(U['UVMap']); U['bake'].name = 'UVMap'; [me.attributes.remove(me.attributes[a]) for a in ('rest', 'tone') if a in me.attributes]; me.update()
def link(o): bpy.context.scene.collection.objects.link(o); return o
def rifle(k, name=''):
    """the rifle in its own axes: x to the muzzle, z up, origin at the top of the pistol grip"""
    g = S.rifle(1 if k == 0 else 0); o = g.obj('rifle_LOD%d' % k); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); k and fewer(o, (0, 1300, 420)[k]); n = len(me.vertices); v = np.empty(n*3, np.float32); me.vertices.foreach_get('co', v); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v); me.attributes.new('tone', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.tile(np.float32([0, 1, .1]), n))
    me.shade_smooth(); edges(me, math.radians(35)); X.EDGE, X.NEAR = .0012, .10; paint(o, name or 'rifle_LOD%d' % k, (2048, 512, 256)[k]); return o
def soldiers():
    X.FAR = 18.; S.clothes(); lib = crew.library(); ref = lib['pilot', '0', '1']; J, T = ref['J'], ref['T']; R, P = rest(J); boss = S.equip(*[KITS['rifleman'][i] for i in (1,)], 1, 'rifle', KITS['rifleman'][2]); p4, R4 = extra(boss, R, P, None, 0.); eyes = {'eye', 'eyes', 'lash', 'brow', 'teeth', 'iris', 'sclera'}
    ar = D.armatures.new('soldier_rig'); A = link(D.objects.new('Armature', ar)); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT'); e = ar.edit_bones; e.new('root').tail = (0, .2, 0)
    for i, b in enumerate(crew.BONES): q = e.new(b); q.head, q.tail, q.parent = J[i], T[i], e[crew.PAR[b] or 'root']
    for b, p, G in zip(MORE, p4, R4): q = e.new(b); q.head = p; q.tail = p+G[:, 0]*.12; q.align_roll(G[:, 2]); q.parent = e[MORE[b]]          # along the muzzle or along the strap, z up or away from the body
    bpy.ops.object.mode_set(mode='OBJECT'); made = []
    for kit, (gear, who, seed) in KITS.items():
        if ONLY and kit not in ONLY: continue
        for k, d in enumerate((1, 0, 'g')):
            f, I, W = body(gear, d, who, seed, J); name = '%s_LOD%d' % (kit, k); me = crew.to_mesh(name, f); o = link(D.objects.new(name, me)); o.color = (.2, .2, .2, crew.TONES[who]); weigh(o, I, W); k == 2 and fewer(o, 6500); X.E_solid([o], [], collections.defaultdict(lambda: dict(alpha=1)), {o}); edges(me, math.radians(42)); X.EDGE, X.NEAR = .0015, .22; paint(o, name, (4096, 1024, 512)[k], eyes); made.append(o)
    o_, G_ = hung(R, P)
    for k in range(3): o = rifle(k); o.data.transform(Matrix.Translation(o_) @ Matrix(G_).to_4x4()); n = len(o.data.vertices); weigh(o, np.full((n, 1), NB), np.ones((n, 1))); made.append(o)
    for o in made: o.parent = A; o.modifiers.new('rig', 'ARMATURE').object = A
    info = record(A, J, clips(J, boss, S.equip(KITS['signaller'][1], 1, 'radio', KITS['signaller'][2]), ['stand', *[k for k in os.environ.get('MOVES', '').split(',') if k]] if 'MOVES' in os.environ else ()))
    E.export('soldiers', [A], True, dict(bones=len(ar.bones), clips=info, two_sided='clothes and straps are single sheets: the .glb marks the materials as two-sided, after importing the .fbx switch that on in the engine', root_motion='position and heading are on the bone root, the body moves in place below it', skeleton_height=1.77, bodies={k: dict(kit=g, body='%s %s, %s' % crew.TYPES[w], real_height=crew.WHO[w]['h'], show=['%s_LOD0' % k]+['rifle_LOD0']*bool(S.CARRY[g][0])) for k, (g, w, _) in KITS.items()},
        weapon='bone weapon: y axis to the muzzle, z up, origin at the top of the pistol grip; muzzle at 0.604 m along y and 0.030 m along z. Clips named *_free and gunner_* are for bodies without a rifle', skeleton='the 53 bones of crew.glb with the same rest pose, and weapon, handset, sling_front, sling_back: the clips of the crew can be used too', seats='gunner_left and gunner_right sit on flak: put root at x -0.52, y +0.80 or -0.80, z %.3f from the pivot of flak_turn, in the axes of the whole model' % (.42-X.SIT)))

# ------------------------------------------------------------------ clips
def palm(X, J, H, n):
    """motion.palm, but the left forearm always turns the same way round: near the far side the film's version flips from one way to the other"""
    s = H.lower(); pn = crew.bones(J)['H']['palm'+s]; w = unit(X[M.AT['ha'+H]]); n = np.asarray(n, float); n = unit(n-w*(n@w)); x = 0.
    for k in range(3): X[M.AT['tw'+H]] = x; c = crew.fk(X, J)[0][0, IX['hand_'+s]]@pn; a = math.atan2(np.cross(c, n)@w, c@n); x = float(np.clip(x+(a-TAU*(H == 'L' and not k and a > 1.6))/1.35, -1.9, 1.9))
    X[M.AT['tw'+H]] = x; return X
def stride(st, q, s, l, P, fast=0., old=S.stride):
    """soldiers.stride, but the last boot lifts early enough for the way it has to go; in the film it jumps there"""
    for i in range(1, len(P)-1):
        if P[i+1][2]-P[i][3] < math.dist(P[i][0], P[i+1][0])/2.4: P[i] = (*P[i][:3], max(P[i][2]+.02, P[i+1][2]-math.dist(P[i][0], P[i+1][0])/2.4))
    return old(st, q, s, l, P, fast)
M.palm, S.stride = palm, stride
ARM = {k: S.M.MORE['s_ready'][0][k] for k in ('thL', 'shL', 'thR', 'shR', 'ftR')}
M.MORE['s_stand'] = ({**S.ARMS, **ARM, 'pelvisE': (0, .07, -.32), 'chestE': (.03, .13, -.22), 'headE': (.28, .17, .48), 'clR': (.10, .10)}, None, None)
def aimed(pose):
    """rifle at the shoulder, follows aim(seconds) -> turn to the left, up"""
    def f(e, d, aim=lambda u: (0., 0.)): t1 = e.t+d; t0 = e.t; e.gun('aim', .40, .05); S.into(e, pose, .5); w = lambda u: float((1. if e.start == pose and t0 == 0 else ss(t0, t0+.5, u))*ss(t1+.05, t1-.35, u)); e.aim = lambda u: tuple(w(u)*q for q in aim(u-t0)); e.over.append(lambda X, u, e: (lambda k, a, b: (M.add(X, 'pelvisE', (0, -.25*b*k, .30*a*k)), M.add(X, 'chestE', (0, -.42*b*k, .45*a*k)), M.add(X, 'headE', (0, -.22*b*k, .20*a*k)))[-1])(w(u), *aim(u-t0)))
    return f
def watch(e, d): t1 = e.t+d; S.into(e, 's_guard', .8).gun('low', .5); S.glance(e, t1, 1.9, .9); e.over.append(lambda X, u, e: (e.dp.__iadd__(np.array([0, .024*M.smooth(u, e.s+3, .23), -.006*abs(M.smooth(u, e.s+3, .23))])), X)[1])          # guard who stays on his spot
def talk(stand):
    """fetches the handset from the strap, talks, hangs it up again; the hand holds it all the way"""
    def f(e, d):
        t0, t1 = e.t, e.t+d; n = len(e.view); S.a_radio(e, d, stand); e.view[n:] = [(t, -.22+.45*a, *r) for t, a, *r in e.view[n:]]; e.over.append(lambda X, u, e: M.add(X, 'headE', (.07*e.phone(u), 0, 0))); e.phone = lambda u: float(ss(t0+.55, t0+1.10, u)*(1-ss(t1-1., t1-.45, u)))
        def hold(u, R, P): o, G = phone(CALLER, R, P, e.phone(u)); return o, G@np.array([0, .72, .69]), G[:, 0], 'grip', R[CH]@np.array([.35, .85, -.75]), .016
        e.grips[-1] = ('L', t0+.50, t1-.40, hold, .45)
    return f
def serve(side):
    """gunner of the anti-aircraft gun: one hand on the big wheel beside the seat, one on the small wheel in front. In 10 s the big one turns 3 times round its axis, the small one 4 times the other way"""
    def handle(c, d, r, turns):
        """middle of the wheel's handle, seen from the gunner's root, for a second of the clip"""
        d, a, b = K.frame_of(d); c = np.array(c)-[-.52, side*.80, .42-X.SIT]; return lambda u: c+np.array(Matrix.Rotation(TAU*turns*(u-1.2)/10, 3, d) @ (a*math.cos(1.2)+b*math.sin(1.2)))*r+np.array(d)*.047
    big, small = handle((-.12, side*.97, .60), (0, side, 0), .11, 3), handle((-.24, side*.70, .50), (-1, 0, 0), .085, -4)
    def f(e, d):
        S.a_gunner(e, d, seat=X.SIT); t0, t1 = e.t-d-9, e.t+9; e.over.append(lambda X, u, e: M.add(X, 'chestE', (0, .11, 0))); q = S.frame_of(e.J); hip = np.array([e.J[0][0], 0, X.SIT+.115])
        F = {b: (*M.sole(q[b], (.70, g*.24), g*.16, 0.), 0., np.array([.22, g*1., .34])) for b, g in (('l', 1), ('r', -1))}; e.own[-1] = (*e.own[-1][:2], lambda t: (hip.copy(), 0., F, None), 0.)          # boots on the floor plate, legs over the foot bar, knees beside the wheels
        e.grips = [('L' if side > 0 else 'R', t0, t1, lambda u, R, P: (big(u), [.90, -.12*side, .10], [.10, -.15*side, -.98], 'grip', (-.30, .80*side, -.50), .014), .1), ('R' if side > 0 else 'L', t0, t1, lambda u, R, P: (small(u), [.80, .45*side, .18], [.30, .20*side, -.93], 'grip', (-.25, -.80*side, -.55), .014), .1)]
    return f
S.ACTS.update(watch=(watch, 's_guard', 12.), stand=(aimed('s_stand'), 's_stand', 8.), level=(aimed('s_aim'), 's_aim', 8.), talk=(talk(False), 's_low', 12.), call=(talk(True), 's_ready', 12.), wheel_left=(serve(1), 's_seat', 12.), wheel_right=(serve(-1), 's_seat', 12.))
SHOTS = [.50+.09*i for i in range(3)]+[1.45+.09*i for i in range(3)]+[2.30+.09*i for i in range(4)]
def kick(u): x = sum(math.exp(-(u-t)/.055)*(1-math.exp(-(u-t)/.008)) for t in SHOTS if u > t); return .004*math.sin(u*31.)*x, .017*x          # the muzzle jumps with every shot
def clips(J, boss, caller, only=()):
    """name -> turns and places of the bones, place (ahead, left, up) and heading of the root, facts; 30 pictures a second. only: beginnings of the names wanted"""
    global CALLER; CALLER = caller; out = {}; sway = lambda u: (.012*M.smooth(u, 5, .25), .009*M.smooth(u, 9, .31))
    def act(way, kit='rifle', seed=3, last=20.): e = S.line(way, J, seed, kit, last=last)[0]; e.kit = kit; return e
    def one(e, t): X, f, sd, h, z, gun = e.at(t); return X, np.array([f, sd, z], float), float(h), gun, getattr(e, 'phone', lambda u: 0.)(t)
    def mix(a, b, w): return M.mixed(a[0], b[0], w), lerp(a[1], b[1], w), lerp(a[2], b[2], w), None if a[3] is None else (lerp(a[3][0], b[3][0], w), slerp(a[3][1], b[3][1], w)), lerp(a[4], b[4], w)
    def keep(name, Q, loop, props='', marks={}):
        p, h = Q[0][1], Q[0][2]; Z = Rz(-h); P = np.array([Z@(q[1]-p) for q in Q]); out[name] = np.array([q[0] for q in Q]), P, np.unwrap([q[2]-h for q in Q]), [q[3] for q in Q], [q[4] for q in Q], dict(loop=loop, metres=round(float(np.linalg.norm(P[-1])), 2), marks={k.replace('_', ' '): round(v, 2) for k, v in marks.items()}, props=props)
    def cut(name, e, a, b, props='', slow=None, **marks):
        """seconds a to b; slow = (from, to, times): this stretch takes so many times longer"""
        c, d, k = slow or (a, a, 1.); T = np.cumsum([0, c-a, (d-c)*k, b-d]); n = round(T[-1]*FPS); keep(name, [one(e, float(np.interp(i/FPS, T, [a, c, d, b]))) for i in range(n+1)], False, props, marks)
    def loop(name, e, a, T, fade=.8, props='', go=0.):
        """T seconds from a on; the end melts into what came just before the beginning"""
        n = round(T*FPS); Q = []
        for k in range(n+1):
            t = a+k*T/n; q = one(e, t); w = float(ss(T-fade, T, t-a))
            if w > 0: b = list(one(e, t-T)); b[1] = b[1]+[go, 0, 0]; q = mix(q, b, w)
            Q.append(q)
        Q[-1] = (Q[0][0], *Q[-1][1:3], *Q[0][3:]); keep(name, Q, True, props)
    def gait(name, kit, how, way, v, cycles, near, stop=False):
        """a stretch of even running, a whole number of double steps long, and what leads into it and out of it"""
        end = way/v+1.1; e = act([(0, 0, 0, 0, how), (end, way, 0, 0, 'ready' if kit == 'rifle' else 'watch', 0.)], kit, last=1.2); ph = lambda t: e.lower(t)[3]['ph']
        def when(x, a, b):
            for _ in range(50): m = (a+b)/2; a, b = (m, b) if ph(m) < x else (a, m)
            return a
        k = 2*math.ceil(ph(near)/2); a = when(k, 0, end); b = when(k+2*cycles, 0, end); loop(name, e, a, b-a, min(.5, .3*(b-a)), go=one(e, b)[1][0]-one(e, a)[1][0]); stop and (cut(name+'_start', e, 0., a), cut(name+'_stop', e, b, end+.7))
    q = lambda c, *o: [(0, 0, 0, 0, c, 0., *o)]; go = lambda a, b, d=9., t=.5: [(0, 0, 0, 0, a, 0.), (t, 0, 0, 0, b, 0.), (t+d, 0, 0, 0, a, 0.)]; free = 'officer'
    def dive():
        cut('dive', act(go('ready', 'prone')[:2]), .4, 2.4, knees=.9, flat=1.7); X, P, h, g, *_ = out['dive']; m = len(X); t = np.linspace(m-1, 0, round(1.55*m)); i = np.minimum(t.astype(int), m-2); keep('get_up', [mix(*[(X[k+j], P[k+j], h[k+j], g[k+j], 0.) for j in (0, 1)], f) for k, f in zip(i, t-i)], False)
    def radio(n, act_, rest_): e = act([(0, 0, 0, 0, rest_, 0.), (.5, 0, 0, 0, act_, 0.), (12., 0, 0, 0, rest_, 0.)], 'radio'); cut(n+'_start', e, .4, 2.4, 'left hand takes the handset from the strap', at_the_ear=1.2); loop(n, e, 2.4, 7., props='handset at the left ear'); cut(n+'_end', e, 10.9, 12.9, 'handset back on the strap', on_the_strap=.65)
    todo = dict(ready=lambda n: loop(n, act(q(n)), 1.2, 7.), stand=lambda n: loop(n, act(q('watch')), 1.2, 11.), kneel=lambda n: (loop(n, act(q(n)), 1.2, 7.), cut('kneel_down', act(go('ready', n)[:2]), .4, 1.6), cut('stand_up', act(go(n, 'ready')[:2]), .4, 1.6)),
        aim=lambda n: loop(n, act(q('stand', dict(aim=sway))), 1.2, 6.), aim_kneel=lambda n: loop(n, act(q('level', dict(aim=sway))), 1.2, 6.), aim_sky=lambda n: loop(n, act(q('aim')), 1.2, 7.),
        fire=lambda n: [cut(m, act(q(p, dict(aim=lambda u: tuple(np.add(sway(u+1.2), kick(u))))), last=8.), 0., 3.4, **{'shot_%d' % (i+1): t for i, t in enumerate(SHOTS)}) for m, p in ((n, 'stand'), (n+'_kneel', 'level'))],
        cover=lambda n: loop(n, act(q(n)), 1.4, 6.), peek=lambda n: cut(n, act(q(n)), 0., 2.6, up=.75, down=1.7), prone=lambda n: loop(n, act(q(n)), 1.4, 6., props='the rifle lies beside him'), dive=lambda n: dive(),
        walk=lambda n: gait(n, 'rifle', n, 13., 1.35, 4, 3., True), run=lambda n: gait(n, 'rifle', n, 34., 4.6, 4, 2.6, True), run_to_cover=lambda n: cut(n, act(S.CLIPS['slide'][1], last=3.), 0., 5.2, slide=1.9, down=3.6), climb=lambda n: cut(n, act(S.CLIPS[n][1], last=2.), 0., 4.4, 'steps up to 1.14 m'),
        shout=lambda n: cut(n, act(go('ready', n, 6.)), .4, 7., slow=(.5, 1.05, 1.7)), radio=lambda n: radio(n, 'talk', 'kneel'), call=lambda n: radio(n, n, 'ready'),
        stand_free=lambda n: loop(n, act(q('watch'), free, 4), 1.2, 11.), kneel_free=lambda n: loop(n, act(q('kneel'), free, 4), 1.2, 7.), cover_free=lambda n: loop(n, act(q('cover'), free, 4), 1.4, 6.), walk_free=lambda n: gait(n, free, 'walk', 13., 1.35, 4, 3.), run_free=lambda n: gait(n, free, 'run', 34., 4.6, 4, 2.6), shout_free=lambda n: cut(n, act(go('ready', 'shout', 6.), free, 4), .4, 7., slow=(.5, 1.05, 1.5)),
        gunner_left=lambda n: loop(n, act(q('wheel_left'), 'gunner', 5, last=14.), 1.2, 10., props=WHEELS), gunner_right=lambda n: loop(n, act(q('wheel_right'), 'gunner', 6, last=14.), 1.2, 10., props=WHEELS))
    [f(n) for n, f in todo.items() if not only or n in only]
    for n, (X_, P_, h_, g_, w_, i_) in out.items():
        R, P = crew.fk(X_, J); p, Q = map(np.array, zip(*[extra(caller if n[:4] in ('radi', 'call') else boss, r, a, g, w) for r, a, g, w in zip(R, P, g_, w_)])); out[n] = np.concatenate([R[:, :NB], Q], 1), np.concatenate([P[:, :NB], p], 1), P_, h_, i_
    return out
WHEELS = 'on the two hand wheels of flak: the big one turns 3 times, the small one 4 times'
def record(A, J, C):
    """writes the clips as actions of the skeleton -> facts for parts.json, with places of some joints for the check"""
    ar = A.data; Q0 = {b: np.array(ar.bones[b].matrix_local.to_3x3()) for b in NAMES}; H = {b: np.array(ar.bones[b].head_local) for b in NAMES}; F0 = {b: np.array(G) for b, G in zip(MORE, extra_rest(J))}; info = {}
    for name, (R, P, place, turn, facts) in C.items():
        n = len(R); R = R.copy(); K = {'pose.bones["root"].location': place, 'pose.bones["root"].rotation_quaternion': np.stack([np.cos(turn/2), 0*turn, 0*turn, np.sin(turn/2)], 1)}
        for b in MORE: R[:, NO[b]] = R[:, NO[b]]@F0[b].T          # turned from the rest pose
        for i, b in enumerate(NAMES):
            a = PAR[b]; Q = Q0[b]; Rp = R[:, NO[a]] if a else np.tile(np.eye(3), (n, 1, 1)); K['pose.bones["%s"].rotation_quaternion' % b] = Y.quats(Q.T@Rp.transpose(0, 2, 1)@R[:, i]@Q)
            if not a or b in MORE: d = P[:, i]-(np.einsum('nij,j->ni', Rp, H[b]-(H[a] if a else 0))+(P[:, NO[a]] if a else 0)); K['pose.bones["%s"].location' % b] = np.einsum('nji,nj->ni', Rp@Q, d)
        Y.act(A, name, K); m = n//2; Z = Rz(turn[m]); info[name] = dict(seconds=round((n-1)/FPS, 3), **facts, turn_degrees=round(math.degrees(turn[-1]), 1), test=[m, {b: (Z@P[m, NO[b]]+place[m]).round(3).tolist() for b in ('head', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'weapon', 'sling_back')}])
    a = D.actions['stand']; A.animation_data.action = a; A.animation_data.action_slot = a.slots[0]; bpy.context.scene.frame_set(0); return info
def extra_rest(J): R, P = rest(J); return extra(S.equip(KITS['rifleman'][1], 1, 'rifle', KITS['rifleman'][2]), R, P, None, 0.)[1]

# ------------------------------------------------------------------ weapons
def weapons():
    """bomb of the jets, missile of the launcher, the soldiers' rifle"""
    Y.paints(); S.clothes(); X.FAR = 18.; r = rifle(0, 'rifle'); r.name = r.data.name = 'rifle'; Y.X.lighter(); X.EDGE, X.NEAR = .004, .30; R = [X.press(n, Y.built(f), 2048) for n, f in (('missile', strike.sam), ('bomb', strike.bomb))]; [setattr(o, 'location', (0, y, .5)) for o, y in zip(R, (0, 1.6))]; r.location = (0, 2.6, .5); bpy.context.view_layer.update()
    E.export('weapons', [*R, r], more=dict(note='all point to +X. missile fits the tubes of launcher and loader, bomb hangs under f18, rifle is the one of the soldiers: origin at the top of the pistol grip, muzzle 0.604 m ahead'))
E.MOVES['soldiers'] = {}
def check():
    """every loop closes, no bone jumps, both hands stay on the rifle"""
    J = crew.library()['pilot', '0', '1']['J']; k = KITS; C = clips(J, S.equip(k['rifleman'][1], 1, 'rifle', 5), S.equip(k['signaller'][1], 1, 'radio', 2), ONLY)
    for n, (R, P, p, h, i) in C.items():
        d = np.linalg.norm(np.diff(P, axis=0), axis=2).max(0); e = np.linalg.norm(P[-1]-P[0], axis=1).max() if i['loop'] else 0; w = P[:, NO['weapon']]; g = [np.linalg.norm(P[:, NO['hand_r']]-(w+np.einsum('nij,j->ni', R[:, NO['weapon']], q)), axis=1) for q in (S.GRIP,)][0]
        print('CLIP %-14s %3d pictures loop %-5s closes %.4f  fastest joint %.1f m/s (%s)  strap knot %.1f m/s  metres %.2f  up %.2f  turn %.0f  hand to grip %.2f..%.2f m' % (n, len(R), i['loop'], e, d.max()*FPS, NAMES[int(d.argmax())], d[NO['sling_back']]*FPS, i['metres'], p[-1, 2], math.degrees(h[-1]), g.min(), g.max()), flush=True); assert e < 1e-6
STAGE = dict(soldiers=soldiers, weapons=weapons, clips=check)
if __name__ == '__main__':
    for s in sys.argv[sys.argv.index('--')+1:]: t = time.time(); STAGE[s](); print('STAGE %s done in %.0fs' % (s, time.time()-t), flush=True)
