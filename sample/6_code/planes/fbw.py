"""Fly-by-wire: the real motion of a jet decides where every moving part stands, as the flight computer would do it.
law(): path -> angles of stabilators, ailerons, flaps, slats, rudders, bending of the wings, stick.  dress()/show(): puts them on the model.
python 6_code/planes/fbw.py   -> measures on the real model that every part moves to the right side in every manoeuvre"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import sys, os, math, numpy as np

G_ = np.array([0, 0, 9.81]); PARTS = ('stabL', 'stabR', 'aileronL', 'aileronR', 'flapL', 'flapR', 'slatL', 'slatR', 'slatOL', 'slatOR', 'rudderL', 'rudderR')
def soft(a, s):
    """smooths over s samples (bell curve)"""
    if s < .4: return a
    k = np.arange(-int(3*s)-1, int(3*s)+2); g = np.exp(-.5*(k/s)**2); g /= g.sum(); a = np.asarray(a, float); f = lambda q: np.convolve(np.pad(q, len(k)//2, mode='reflect', reflect_type='odd'), g, 'valid'); return f(a) if a.ndim == 1 else np.stack([f(q) for q in a.T], 1)
def law(P, F, U, dt):
    """places, noses, up vectors at equal steps of real time -> angles in degrees (trailing edge up is plus, slats: leading edge down is plus, rudders: trailing edge inwards is plus), load, roll rate"""
    D = lambda a: np.gradient(a, dt, axis=0); v = D(soft(P, .03/dt)); acc = D(soft(v, .04/dt)); V = np.linalg.norm(v, axis=1).clip(60); n = ((acc+G_)*U).sum(1)/9.81; p = np.degrees((np.cross(U, D(soft(U, .02/dt)))*F).sum(1)); pd = D(soft(p, .035/dt)); nd = D(soft(n, .05/dt)); k = (210/V).clip(.7, 2.2); alpha = (n*3250/(.6125*V**2*.078)).clip(-6, 27)
    R = soft((k*(.075*p+.020*pd)).clip(-25, 25), .025/dt); S = soft((1.2+k*(.80*(n-1)+.26*nd)).clip(-9, 23), .02/dt); fl = (.95*(alpha-3)).clip(0, 15); sl = (1.35*alpha).clip(0, 31); rd = R*(alpha/12).clip(.12, .9)*.55
    o = dict(stabL=S-.42*R, stabR=S+.42*R, aileronL=-.35*fl-R, aileronR=-.35*fl+R, flapL=-fl-.30*R, flapR=-fl+.30*R, slatL=sl, slatR=sl, slatOL=(sl+.22*R).clip(0, 33), slatOR=(sl-.22*R).clip(0, 33), rudderL=rd, rudderR=-rd); return dict(o, n=n, p=p, alpha=alpha, R=R, S=S, flex=soft((.036*(n-1)).clip(-.08, .42), .05/dt))
def bend(name):
    """shape key that lifts the wing tip by one metre, for the wing and all that hangs on it (once per mesh)"""
    import bpy; from mathutils import Matrix
    root = bpy.data.objects[name]
    for o in [root]+list(root.children_recursive):
        if o.type != 'MESH' or 'Pilot' in o.name or 'canopy' in o.name or 'nozzle' in o.name or 'stab' in o.name or 'rudder' in o.name or 'hook' in o.name: continue
        if o.data.shape_keys and 'flex' in o.data.shape_keys.key_blocks: continue
        M = Matrix.Identity(4); q = o
        while q is not None and q != root: M = (Matrix.Translation(q.location) @ q.delta_rotation_euler.to_matrix().to_4x4()) @ M if q.parent_type == 'OBJECT' and q.matrix_parent_inverse == Matrix.Identity(4) else (q.matrix_parent_inverse @ Matrix.Translation(q.location) @ q.delta_rotation_euler.to_matrix().to_4x4()) @ M; q = q.parent
        A = np.array(M); c = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); w = c@A[:3, :3].T+A[:3, 3]; y = np.abs(w[:, 1]); j = (np.abs(y-4.6625) < .009) & any(q in o.name for q in ('_fold', '_slatO', '_aileron'))
        if j.any():          # jets saved with a gap of six centimetres at the wing fold: the folding part grows inwards to the fixed wing, along its own edges
            e = 4.604-y[j]; u = (10-w[j, 0]-10.625-.5444*(y[j]-4.655))/(2.937-.6119*(y[j]-4.655)); w[j] += np.stack([-e*(.5444-.6119*u), e*np.sign(w[j, 1]), -.0402*e], 1); c = ((w-A[:3, 3])@np.linalg.inv(A[:3, :3]).T).astype(np.float32); o.data.vertices.foreach_set('co', c.ravel())
        h = ((np.abs(w[:, 1])-1.7).clip(0)/4.6)**2*((w[:, 0] < 4) & (w[:, 0] > -7))
        if h.max() < .002: continue
        if not o.data.shape_keys: o.shape_key_add(name='Basis')
        s = o.shape_key_add(name='flex'); s.slider_min, s.slider_max = -1, 1; s.data.foreach_set('co', (c+h[:, None]*(np.linalg.inv(A[:3, :3])@[0, 0, 1.])).astype(np.float32).ravel())
def show(name, q):
    """q: one moment of law()"""
    import bpy
    for k in PARTS: o = bpy.data.objects.get(name+'_'+k); o and setattr(o, 'rotation_euler', (0, math.radians(float(q[k])), 0))
    for o in [bpy.data.objects[name]]+list(bpy.data.objects[name].children_recursive):
        if o.type == 'MESH' and o.data.shape_keys and 'flex' in o.data.shape_keys.key_blocks: o.data.shape_keys.key_blocks['flex'].value = float(q['flex'])
def moment(L, i): i = np.clip(i, 0, len(L['n'])-1.001); j = int(i); f = i-j; return {k: float(v[j]*(1-f)+v[j+1]*f) for k, v in L.items()}
def watch(names, pose, ts, clock=lambda t: t):
    """film scenes: pose(t) puts the jets where they are at film second t; ts: equal film steps; clock: film second -> real second. -> {name: law}, on the steps ts"""
    import bpy; from mathutils import Vector
    Q = {n: [] for n in names}
    for t in ts:
        pose(t)
        for n in names: o = bpy.data.objects[n]; R = o.rotation_quaternion.to_matrix(); Q[n].append([*o.location, *R.col[0], *R.col[2]])
    w = np.array([clock(t) for t in ts], float); e = np.linspace(w[0], w[-1], len(w)); r = {}
    for n in names: a = np.array(Q[n]); b = np.stack([np.interp(e, w, q) for q in a.T], 1); L = law(b[:, :3], b[:, 3:6], b[:, 6:9], e[1]-e[0]); r[n] = {k: np.interp(w, e, v) for k, v in L.items()}
    return r

if __name__ == '__main__':
    import bpy, strike, mission as X; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; J = strike.Jets(); sc = bpy.context.scene; bend('Fly0'); ob = bpy.data.objects; root = ob['Fly0']
    def edge(k, ang):
        """how far the free edge of a part moves, in the frame of the jet (forward, left, up)"""
        o = ob['Fly0_'+k]; c = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); r = []
        for a in (0, ang): o.rotation_euler = (0, math.radians(a), 0); bpy.context.view_layer.update(); M = np.array(root.matrix_world.inverted() @ o.matrix_world); r.append(c@M[:3, :3].T+M[:3, 3])
        i = np.argsort(r[0][:, 0]*(-1 if 'slat' in k else 1))[:max(8, len(c)//50)]; return (r[1]-r[0])[i].mean(0)
    for k in PARTS: d = edge(k, 10.); print('%-9s +10 deg: free edge moves forward %+.3f left %+.3f up %+.3f m' % (k, *d)); assert (d[2] < -.01 if 'slat' in k else d[1]*(1 if k[-1] == 'L' else -1) < -.01 if 'rudder' in k else d[2] > .01), k+' turns to the wrong side'
    dt = 1/240; t = np.arange(0, 6, dt); ss = X.ss
    def fly(load, roll):          # jet at 210 m/s: turns with the wanted load and roll rate (degrees a second, plus: right wing down)
        p, v, u = np.zeros(3), np.array([210., 0, 0]), np.array([0, 0, 1.]); P, F, U = [], [], []
        for x in t: f = v/np.linalg.norm(v); u = u-f*(u@f); u /= np.linalg.norm(u); l = np.cross(u, f); a = math.radians(roll(x))*dt; u = u*math.cos(a)-l*math.sin(a); g = u*load(x)*9.81-G_; v = v+(g-f*(g@f))*dt; p = p+v*dt; P.append(p); F.append(f); U.append(u)
        return law(np.array(P), np.array(F), np.array(U), dt)
    a = fly(lambda x: 1+5.5*ss(2, 2.5, x)*ss(4, 3.6, x), lambda x: 0); i, j, k = 480+60, 720, 1300; print('pull   start stab %+.1f  held %+.1f  load %.1f  slats %+.1f  flaps %+.1f  wing tips up %.2f m' % (a['stabL'][i], a['stabL'][j], a['n'][j], a['slatL'][j], a['flapL'][j], a['flex'][j])); assert a['stabL'][i] > a['stabL'][j] > a['stabL'][k]+3 and a['slatL'][j] > 8 and abs(a['stabL'][j]-a['stabR'][j]) < .3 and 5.8 < a['n'][j] < 7
    for sg, nm in ((1, 'right'), (-1, 'left')):
        b = fly(lambda x: 1., lambda x: sg*200*ss(2, 2.3, x)*ss(3.5, 3.25, x)); i, j, k = 480+35, 650, 780+20; print('roll %-5s start aileronR %+.1f L %+.1f  held %+.1f  stop %+.1f   stab R-L %+.1f  rate %.0f' % (nm, b['aileronR'][i], b['aileronL'][i], b['aileronR'][j], b['aileronR'][k], b['stabR'][j]-b['stabL'][j], b['p'][j])); assert sg*b['aileronR'][i] > 15 and sg*b['aileronL'][i] < -10 and sg*b['aileronR'][k] < 3 and sg*(b['stabR'][j]-b['stabL'][j]) > 5 and sg*b['rudderL'][j] > .3 and sg*b['rudderR'][j] < -.3 and abs(b['p'][j]-sg*200) < 12
    print('mission: largest load %s, roll %s' % ([round(float(s.max()), 1) for s in [x.load for x in X.JETS]], '')); print('ok')
