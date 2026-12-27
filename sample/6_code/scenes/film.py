"""The film: launch physics, crew choreography, camera moves and the per-frame loop.
python 6_code/scenes/film.py <shot> <outdir> [first last step] [w=1920 spp=64 px=.. still]
Seconds t count from the moment catapult 2 fires; every shot covers its own stretch of t. Bow waves, steam and sky come from 8_work/simulations; helper files of a run lie in <out>/temporary."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, on_card, Turn; needs('blender', HERE+'/5_projects/carrier.blend')          # HERE: the project folder
import bpy, sys, os, math, json, time, random

import numpy as np; from concurrent.futures import ThreadPoolExecutor
from mathutils import Vector, Matrix, Quaternion
import layout as L, scene, sea, ocean, crew, motion, steam, materials, seaway, anchors, fleet, fbw, mission as X
from layout import DZ, CUT
ORDER = (*CUT, 12, 14)                                                # 12 and 14 belong to the mission: the climb away from the ship and the landing; 13, the island, has its own program (isle.py)
FPS, SHUTTER = 24, .46; rad = math.radians; TAU = 2*math.pi
ss = lambda a, b, x: (lambda q: q*q*(3-2*q))(min(1., max(0., (x-a)/(b-a)))); mix = lambda a, b, t: a+(b-a)*t; noise = motion.smooth
def spline(keys, t):
    """smooth curve through (time, value) keys, values may be tuples"""
    T = [k[0] for k in keys]; Y = [np.atleast_1d(np.asarray(k[1], float)) for k in keys]; t = min(max(t, T[0]), T[-1]); i = max(0, min(len(T)-2, np.searchsorted(T, t, 'right')-1)); h = T[i+1]-T[i]; u = (t-T[i])/h
    m = lambda j: (Y[min(j+1, len(T)-1)]-Y[max(j-1, 0)])/(T[min(j+1, len(T)-1)]-T[max(j-1, 0)]); r = (2*u**3-3*u*u+1)*Y[i]+(u**3-2*u*u+u)*h*m(i)+(-2*u**3+3*u*u)*Y[i+1]+(u**3-u*u)*h*m(i+1); return float(r[0]) if len(r) == 1 else r
ob = lambda n: bpy.data.objects[n]

# ------------------------------------------------------------------ aircraft
def put(o, pos, fwd, up=(0, 0, 1)):
    x = Vector(fwd).normalized(); y = Vector(up).cross(x).normalized(); z = x.cross(y); o.rotation_mode = 'QUATERNION'; q = Matrix((x, y, z)).transposed().to_quaternion()
    if o.rotation_quaternion.dot(q) < 0: q.negate()
    o.location, o.rotation_quaternion = pos, q
def turn(n, a): o = bpy.data.objects.get(n); o and setattr(o, 'rotation_euler', (0, rad(a), 0))
def surfaces(n, stab=0., ail=0., rud=0., flap=0., roll=0., toe=0.):
    """degrees; stab: trailing edges up, roll: right wing goes down, rud: trailing edges to port, flap: down, toe: both rudders inward (signs measured on the rig)"""
    turn(n+'_stabL', stab-roll*.6); turn(n+'_stabR', stab+roll*.6); turn(n+'_aileronL', -flap*.6-roll); turn(n+'_aileronR', -flap*.6+roll); turn(n+'_flapL', -flap); turn(n+'_flapR', -flap); turn(n+'_rudderL', toe-rud); turn(n+'_rudderR', toe+rud); [turn(n+q, .55*flap) for q in ('_slatL', '_slatR', '_slatOL', '_slatOR')]
CX, CH = scene.cat(1, 0.); UP = np.array([0., 0., 1.]); CU = np.array([math.cos(CH), math.sin(CH), 0.])
def _climb():
    """height after leaving the shuttle: the jet sinks a little before the wings take over"""
    t = np.arange(0, 14, .01); a = np.array([-4.6+12.5*ss(.12, .85, x) for x in t]); v = np.minimum(np.cumsum(a)*.01, 15.); return t, np.cumsum(v)*.01, v
_CT, _CZ, _CV = _climb()
STOP = -8.22                                                          # launch clock at which the wheels stand still: the director's arms cross at -8.4
def creep(t):
    """metres the jet still has to roll into the catapult; it brakes in the last third of a second"""
    u = STOP-t; b = .36; v = .44; return -min(.62, v*u*u/2/b if u < b else v*(u-b/2)) if u > 0 else 0.
def launch(t):
    """position of the jet's origin, nose direction, up vector"""
    s, v = steam.stroke(t); q = t-steam.TE; p = np.array([*steam.at(1.-scene.TBAR+s+creep(t)), DZ]); pitch = -.010*ss(-5.5, -4.6, t)*(1-ss(0, .3, t))+.012*ss(0, .4, t)*(1-ss(steam.TE-.1, steam.TE, t))-.0075*math.exp(-((t-STOP+.06)/.15)**2)+.0025*math.exp(-((t-STOP-.30)/.16)**2); bank = 0.
    if t < 0: p[2] += .0035*math.sin(t*95)*ss(-5.5, -4.5, t)
    p[2] += 1.45*math.sin(pitch)*(q <= 0)-.012*(1-ss(0, .15, q))              # the nose dips round the main wheels, and the tyres are a little flat under the weight
    if q > 0: z, w = np.interp(q, _CT, _CZ), np.interp(q, _CT, _CV); p[2] += z; pitch = math.atan2(w, v)+rad(9.5)*ss(0, .9, q); bank = rad(24)*ss(2.6, 4.2, q)*(1-ss(7, 9, q)); p[1] -= 2.6*max(0, q-2.8)**2*ss(2.8, 4.5, q);
    yaw = CH-.11*ss(2.6, 6.5, q)*max(0, q-2.6)*.5; f = np.array([math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)]); r = np.array([math.sin(yaw), -math.cos(yaw), 0]); u = np.cross(r, f); return p, f, u*math.cos(bank)+r*math.sin(bank), s
BURN = -4.725                                                         # launch clock at which the burners light
CLOCK = [0.]                                                          # sea clock minus launch clock of the shot
def jet(t):
    """the same measured on the ship, which goes on pitching and rolling under the jet once it has left the deck"""
    p, f, u, s = launch(t); q = t-steam.TE
    if q > 0: c = steam.TE+CLOCK[0]; A, B = seaway.matrix(c), np.linalg.inv(seaway.matrix(t+CLOCK[0])); e = launch(steam.TE)[0]; lift = (seaway.carry(e, c+.02)-seaway.carry(e, c-.02))[2]/.04; M = B[:3, :3]@A[:3, :3]; p = B[:3, :3]@(A[:3, :3]@p+A[:3, 3]+UP*lift*1.5*(1-math.exp(-q/1.5)))+B[:3, 3]; f, u = M@f, M@u
    return p, f, u, s
def key_launch(t):
    p, f, u, s = jet(t); put(ob('Launch'), p, f, u); q = t-steam.TE; o = ob('Launch_gearN'); o['z0'] = o.get('z0', o.location.z); o.location.z = o['z0']-5.96*launch(t)[1][2]*(q <= 0); w = ss(-6.9, -6.4, t)*(1-ss(-4.9, -4.5, t)); a = (t+6.9)*TAU/1.9
    surfaces('Launch', stab=5+16*w*math.sin(a)+7*ss(0, 1, q), ail=0, rud=20*w*math.sin(a+1.5)+2*noise(t, 4, 3), flap=30*(1-ss(4, 6, q)), toe=16*ss(-7.6, -7.0, t)*(1-ss(1.5, 3, q)), roll=17*w*math.cos(a)+3*noise(t, 9, 2)*ss(0, .4, q)+10*(ss(2.5, 2.9, q)-ss(3.4, 4.2, q))); up = ss(1.7, 3.7, q)
    turn('Launch_gearN', -98*up); turn('Launch_gearML', 92*up); turn('Launch_gearMR', 92*up); shut = ss(3.3, 4.3, q); [turn('Launch_door'+k, v*shut) for k, v in (('NA', -95), ('NB', 90), ('NR', 90), ('ML', -90), ('MR', 90))]
    for k, d in (('L', -.46), ('R', .46)): o = ob('Launch_gearM'+k); o['y0'] = o.get('y0', o.location.y); o.location.y = o['y0']+d*up*(1 if o['y0']*d < 0 else -1)
    o = ob('Launch_holdback'); o['x0'] = o.get('x0', o.location.x); o.location.x = o['x0']-s; o['z0'] = o.get('z0', o.location.z); o.location.z = o['z0']-.40*ss(0, .16, t); turn('Launch_holdback', 24.5*ss(0, .16, t)); o.hide_render = t > 2.4
    [turn('Launch_wheel'+k, math.degrees((s+creep(t))/(.28 if k[0] == 'N' else .405))) for k in ('NL', 'NR', 'ML', 'MR')]; b = max(t, -5.4) if SHOT == 10 else t; drop = min(1, max(0, (b+6.75)/.17))**2; turn('Launch_launchbar', -13*(1-drop)-2.2*abs(math.sin(max(0, b+6.58)*17))*math.exp(-max(0, b+6.58)*9)*(b > -6.58)-60*ss(steam.TE+.02, steam.TE+.5, t)); ab = ss(BURN+.07, BURN+.32, t); o = .02*noise(t, 3, 9)
    for k in 'LR': petals('Launch_nozzle'+k).value = 1-ab+o*2
    sh = ob('Shuttle2'); x, y = steam.at(1.-.12*(1-ss(-5.9, -5.5, b))+min(s, steam.STROKE)); sh.location = (x, y, DZ); ob('JBD2').rotation_euler[1] = rad(48)*(1-ss(4.5, 8.5, t))
    ob('Launch_canopy').rotation_euler = (0, 0, 0)

def petals(n):
    """the twelve flaps of a nozzle close by a shape key"""
    o = ob(n)
    if not o.data.shape_keys:
        o.shape_key_add(name='Basis'); k = o.shape_key_add(name='closed'); v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); q = 1-.216*np.clip(-v[:, 1:2]/.63, 0, 1.1); v[:, 0:1] *= q; v[:, 2:3] *= q; k.data.foreach_set('co', v.ravel())
    return o.data.shape_keys.key_blocks['closed']
def flame(jet):
    """two afterburner plumes, baked as light grids in 12 flickers: warm translucent body, bright shock diamonds, violet skirt at the nozzle
    (Blender 5.3 evaluates object space inside a mesh volume only where the ray enters it; grids are sampled properly)"""
    import openvdb as vdb
    d = HERE+'/8_work/simulations/jets/flame'; os.makedirs(d, exist_ok=True); h, nx, ny = .03, 196, 48; col = lambda a, c: a[..., None]*np.array(c, np.float32)
    if not os.path.exists(d+'/f11.vdb'):
        x = (np.arange(nx)-nx+4)*h; y = (np.arange(ny)-ny/2+.5)*h; X, Y, Z = np.meshgrid(x, y, y, indexing='ij'); kx, ky, kz = np.meshgrid(np.fft.fftfreq(nx, h), np.fft.fftfreq(ny, h), np.fft.rfftfreq(ny, h), indexing='ij')
        def rough(rng, lx, lr): a = np.fft.irfftn(np.fft.rfftn(rng.standard_normal(X.shape))*np.exp(-2*((kx*lx)**2+(ky**2+kz**2)*lr**2)*math.pi**2/2), X.shape); return a/a.std()
        for n in range(12):
            rng = np.random.default_rng(n); streak, puff = rough(rng, .75, .055), rough(rng, .30, .13); u = np.clip(-X/5.4, 0, 1); bend = .05*u*u*rough(rng, 1.1, 9); r = np.hypot(Y+bend, Z)*(1+.10*puff*u); W = .38-.13*u; s = -X-.42+.035*rng.standard_normal(); L = .88-.22*u; c = s/L; f = c-np.floor(c); on = (c > -.12)*np.exp(-2.1*u)
            body = np.exp(-(r/(.80*W))**2)*(1-u)**1.5*np.clip(1+.34*streak+.22*puff, .1, 3); disc = (np.exp(-(f/.05)**2)+np.exp(-((1-f)/.05)**2))*np.exp(-(r/.15)**2); tail = np.exp(-f/.34)*np.exp(-(r/(.20*(1-.80*f)))**2)*(c > 0); shell = np.exp(-((r-.27*np.abs(1-f)-.02)/.035)**2)*.22; cells = (3.2*disc+1.5*tail+shell)*on*(1+.12*streak)
            skirt = (np.exp(-(r/W)**2)-np.exp(-(r/(.68*W))**2)).clip(0)*np.exp(-4.2*u)*(1+.3*streak).clip(0); a = col(body, (.80, .25, .060))+col(cells, (1.75, .92, .36))+col(skirt, (.16, .15, .62)); a *= (np.clip((X+5.6)/.7, 0, 1)*np.clip((.70-np.hypot(Y, Z))/.12, 0, 1)*(X < .05))[..., None]; a[a.max(-1) < .004] = 0
            g = vdb.Vec3SGrid(); g.name = 'color'; g.copyFromArray(a.astype(np.float32)); g.transform = vdb.createLinearTransform([[h, 0, 0, 0], [0, h, 0, 0], [0, 0, h, 0], [x[0], y[0], y[0], 1]]); vdb.write('%s/f%02d.vdb' % (d, n), grids=[g])
    if 'Flame' in bpy.data.volumes: vo = bpy.data.volumes['Flame']; return hang(jet, vo)
    m = bpy.data.materials.new('flame'); nt = m.node_tree; nt.nodes.clear(); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'color'; em = nt.nodes.new('ShaderNodeEmission'); em.name = 'power'; ou = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(at.outputs['Color'], em.inputs[0]); nt.links.new(em.outputs[0], ou.inputs['Volume']); vo = bpy.data.volumes.new('Flame'); vo.filepath = d+'/f00.vdb'; vo.materials.append(m); hang(jet, vo)
def hang(jet, vo):
    root = ob(jet)
    for k, y in (('L', .452), ('R', -.452)): o = bpy.data.objects.new(jet+'_flame'+k, vo); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = (-7.43, y, 2.135); o.visible_shadow = False
    l = bpy.data.lights.new('Burn', 'POINT'); l.color = (1., .46, .17); l.shadow_soft_size = .55; o = bpy.data.objects.new(jet+'_glow', l); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = (-8.5, 0, 1.85); o.visible_camera = o.visible_volume_scatter = False
def burn(jet, power, t):
    n = int(math.floor(t*FPS+.5)); bpy.data.volumes['Flame'].filepath = '%s/8_work/simulations/jets/flame/f%02d.vdb' % (HERE, (n*7+n//12*5) % 12); bpy.data.materials['flame'].node_tree.nodes['power'].inputs[1].default_value = 2.3*power*(1+.12*noise(t, 5, 21)); ob(jet+'_glow').data.energy = 190*power*(1+.25*noise(t, 8, 17)); on = power > .002
    for k in 'LR': ob(jet+'_flame'+k).hide_render = not on

# ------------------------------------------------------------------ people
CAST = scene.cast(); C2 = lambda s, o: steam.at(s, o); HC = math.degrees(CH); LINE = -16.      # launch clock at which the errands around catapult 2 begin; the two men at the nose wheel work through shots 3 and 4 and run in shot 10
JOINTS = {}
def joints(q):
    if q['who'] not in JOINTS: JOINTS[q['who']] = scene.body(q, 0)['J']
    return JOINTS[q['who']]
def officer(e, A=2.2):
    """launch officer: track clear at both ends, full power, a look round, salute given back, launch"""
    c = lambda t: t-LINE; e.wind = .9; e.body = 1.; e.free = 1.3; e.wait(2.9); motion.c_check_ends(e); e.cue(c(-7.61)).to('runup', .55).look(.15, -.05); e.during(2.3, motion.wave2)
    e.look(1.1, 0, .35).wait(.45).look(-.9, 0, .4).wait(.40).look(0, -.04, .3).to('salute3', .50, key=False).cue(c(-3.36)).key('stand', .4).cue(c(-2.92)).key('salute3', .40).cue(c(-2.06)); motion.c_shoot(e, A); e.wait(12.)
def director(e):
    """brings the jet the last half metre into the catapult and gives ground himself, stops it, hands it over to the launch officer and gets down on one knee"""
    c = lambda t: t-LINE; bump = motion.bump; e.begin('come_out'); e.wind = lambda u: .9+1.6*float(ss(15.9, 16.6, u)*(1-ss(19., 21., u))); e.body = 1.; e.free = 1.4; T, last = .64, c(-8.62)
    def come(X, t, w, e): x = t/T; k = float(motion.beat(x-.04)); e.dp += (.030*(.5-k), .016*math.sin(TAU*x/2+.6), -.030*bump((x+.5) % 1-.5, .16, .16)-.012); return motion.wag(X, 'come_out', 'come_in', x, amp=.97+.06*motion.smooth(t, 3, 1.3))
    e.wait(last-11*T).during(11*T, come, .01).look(.10, .10, .3, at=-1.0); e.cue(c(-9.30)).to('come_out', .74, key=False, stay='l', step=(-.26, .02), win={'r': (.0, .50), 'l': (.46, .97)})
    # stop: fists and elbows drop for a blink, knees give, then both arms shoot up and cross
    e.cue(last).key('cross_wind', .13, -.03).key('cross', .19, .09, 'R').key('cross', .20, .115, 'L').key('cross', .30, .05, 'PCH').look(.32, .30, .22, at=.30).look(.05, -.10, .30, at=.72)
    def halt(X, u, e):          # knees drive the stop; then his weight sinks onto one leg, the fists give once and are pulled up tight again, and sag
        t = u+LINE; k = float(ss(-8.32, -7.78, t)*(1-ss(-6.9, -6.4, t))); e.dp += (.015*k, -.048*k, -.050*bump(t, -8.53, .085)+.022*bump(t, -8.33, .08)-.022*k-.012*bump(t, -7.99, .10)); motion.add(X, 'chestE', (-.075*k, -.05*bump(t, -8.30, .12)+.03*k+.05*bump(t, -7.97, .11), .13*k)); motion.add(X, 'pelvisE', (.075*k, 0, .05*k))
        motion.reach(X, 'cross_wind', .27*bump(t, -7.98, .095)); [motion.tilt(X, S, (0, 1, 0), .06*k*q, ('ua', 'fa', 'ha')) for S, q in (('L', 1.), ('R', .5))]
    e.over.append(halt); e.cue(c(-6.95)).key('cross_wind', .30, 0, 'L').key('cross_wind', .30, .08, 'R').key('stand', .50, .24, 'L').key('stand', .50, .34, 'R').to('stand', .84, key=False).key('stand', .5, -.6, 'PCH').look(0, -.04).key('you', .34, .0, 'R').key('you', .5, 0, 'PCH').wait(.62).look(1.25, 0, .35, at=-.1).key('pass', .42, 0, 'R').key('pass', .46, .07, 'L').key('pass', .5, -.03, 'PCH').wait(1.05).look(-.1, 0, .35).key('stand', .5, 0, 'L').key('stand', .5, .1, 'R').key('stand', .6, 0, 'PCH').wait(.6)
    # gets down beside the track, one hand on the knee; watches the launch officer, ducks when the hand goes to the deck
    e.cue(c(-3.7)).to('ready', .60).look(.75, .02, .4); e.cue(c(-2.52)).to('low', .74, stay='l').look(.20, .05, .3, at=-.45).look(.95, 0, .28, at=.05); F = e.now[2]; Z = motion.Rz(e.now[1])[:2, :2]
    e.hold('L', c(-1.92), c(-1.20), (*(F['l'][0]+Z@[-.085, .0]), .685), (-.2, 1, -.3), (.90, -.16, -.30), True, .30).hold('L', c(-.86), c(9.), (*(F['l'][0]+Z@[.15, -.05]), .60), (-.5, 1, -.2), (.74, -.30, -.60), True, .36); e.cue(c(-1.34)).key('down', .46).to('down', .50, key=False, feet=False).look(.25, .18, .30, at=-.36); e.hold('R', c(-.72), c(3.), ('head', .055, -.045, .235), (.1, -1, .15), (.25, .80, .20), False, .34)
    e.cue(c(.1)).look(-.2, -.02, .45).look(-1.25, -.05, .5, at=.55).look(-.3, -.1, .8, at=5.8).cue(c(5.2)).key('kneel_up', .8).wait(17.)
def nose_man(e, run, pull=False, work=5.8, strikes=3, roll=None):
    """on one knee at the nose gear: sets the launch bar or the hold-back, bangs it home, thumb up, sprints clear, turns round on one knee, thumb up again"""
    e.begin('kneel_low'); e.body = 1.; e.effort = .7; e.wind = .8; motion.busy(e, work-2.7*pull, go=roll and (lambda u: np.array([roll[0], roll[1], 0.])*.8*creep(u+LINE+roll[2]))); e.look(.1, -.5, .35, at=work-2.6).look(0, .1, .3, at=work-1.5).wait(work-2.7*pull)
    if pull: t = e.t; q = lambda u: .5-.5*math.cos(TAU*1.1*(u-t)); [e.hold(S, t, t+2.6, lambda u, o=motion.bar(e, g*.10, .26, .58): o+[-.085*q(u), 0, .012*q(u)], (-.2, g, -.5), (.80, -.30*g, -.5), True) for S, g in (('L', 1), ('R', -1))]; e.during(2.7, lambda X, u, w, e: (e.dp.__iadd__(np.array([-.070, 0, .014])*w*q(u+t)), motion.add(X, 'chestE', (0, -.12*w*q(u+t), 0)))[1])
    motion.bang(e, strikes); e.look(-.15, -.5, .3).key('kneel_thumb', .36, .04).wait(.86).look(0, 0, .3).to('bent', .40, turn=-.95, stay='l').walk(run, 'dash', v=4.2, end='bent', lead='r').to('bent', .42, turn=1.30, stay='l').to('kneel_up', .50, turn=1.30, stay='r').look(.25, -.1, .35).key('kneel_thumb', .40).wait(2.0).key('kneel_up', .5).look(-.5, -.05, .7, at=2.4).wait(16.)
def final_check(e, way=8.): """jogs along the jet, looks under it, thumb up, then down on one knee"""; e.body = 1.; e.wait(2.27); motion.c_checker(e, way); e.to('kneel_up', .75).look(.5, 0, .5).look(-.4, 0, .8, at=3.).wait(18.)
def blast(e, at=11.0):
    """behind the deflector: waits, then the burners light and he leans into it with a hand on the helmet"""
    e.body = 1.; e.wind = lambda u: 1.4+1.*float(ss(at, at+.4, u)); e.look(.4, 0, .5, at=2.).look(-.2, 0, .5, at=6.).wait(at).to('brace', .45); t = e.t; e.hold('R', t+.1, t+30, ('head', .055, -.045, .235), (.1, -1, .15), (.25, .80, .20)); e.during(18., lambda X, t, w, e: (e.dp.__iadd__(np.array([.020*motion.wob(t, 18., .7, 2)+.006*motion.wob(t, 18., 3., 4), .010*motion.wob(t, 18., .9, 6), -.012*abs(motion.wob(t, 18., .8, 7))])*w), motion.add(X, 'pelvisE', (0, .03*motion.wob(t, 18., .7, 2)*w, 0)))[1])
def duck(e, at=11.1): """the same moment, but this one turns his back to it"""; e.body = 1.; e.look(-.3, 0, .5, at=3.).wait(at); motion.c_turn_away(e, 6.); e.wait(10.)
def bench(e, z=1.12, T=6.):
    """both hands at work on something at chest height"""
    e.begin('stand'); n = lambda u, k, f: motion.wob(u, T, f, k+e.s); [e.hold(S, -1, 99, lambda u, o=motion.bar(e, g*.10, z, .48), k=k: o+[.04*n(u, k, .7), .05*n(u, k+1, .6), .06*n(u, k+2, .5)], (-.2, g, -.6), (.80, -.3*g, .2), True) for S, g, k in (('L', 1, 1), ('R', -1, 5))]; e.view = [(-9, .05, .32, .1)]; e.ever(T, lambda X, t, w, e: motion.add(X, 'headE', (.05*n(t, 9, .3), .06*n(t, 10, .4), .10*n(t, 11, .35))))
def wire_runner(e, run, at=3.):
    """waits crouched beside the landing area and sprints to the hook as soon as the jet hangs in the wire"""
    e.begin('ready'); e.body = 1.; e.effort = .8; e.wind = 1.1; e.wait(at).walk(run, 'dash', v=5., end='bent', lead='r').key('point', .4).wait(12.)
motion.CLIPS.update({f.__name__: (f, '') for f in (officer, director, nose_man, final_check, blast, duck, bench, wire_runner)})
WALKER = [q['i'] for q in CAST if q['tag'] == 'walk']; ALONE = {q['i']: min((math.dist((q['x'], q['y']), (p['x'], p['y'])) for p in CAST if p is not q), default=9.) > 2.6 for q in CAST}
def tilt(h, t): """how the deck rises ahead of and to the left of somebody who faces h""" ; _, p, r = seaway.attitude(t+CLOCK[0]); c, s = math.cos(h), math.sin(h); return r*s-p*c, p*s+r*c
def play(q, name, u, t, J, **o):
    """a clip from the place where he stands, upright on the moving deck"""
    r = motion.clip(name, u, q['i'], tilt(q['h'], t), J, **o)
    if abs(r[3]) > .3: r = motion.clip(name, u, q['i'], tilt(q['h']+r[3], t), J, **o)
    X, f, l, d = r; c, s, k = math.cos(q['h']), math.sin(q['h']), q['sc']; return X, q['x']+(f*c-l*s)*k, q['y']+(f*s+l*c)*k, q['h']+d
def local(q, way, flip=False):
    """places on the deck as he sees them from where he starts"""
    c, s = math.cos(q['h']), math.sin(q['h']); return tuple((((x-q['x'])*c+(y-q['y'])*s)/q['sc'], ((y-q['y'])*c-(x-q['x'])*s)/q['sc']*(-1 if flip else 1)) for x, y in way)
def gaze(q, h, t):
    """everybody follows the jet with the head, a little late, and not once it is behind them -> angle, weight"""
    def one(u): p = home(u-SHOTS[14][1])[0] if SHOT == 14 else jet(u)[0]; a = motion.wrap(math.atan2(p[1]-q['y'], p[0]-q['x'])-h); return np.array([max(-1.4, min(1.4, a)), 1.])*(1. if SHOT == 14 else ss(-1.2, -.2, u))*(math.dist(p[:2], (q['x'], q['y'])) < 150)*(1-ss(1.6, 2.7, abs(a)))
    return np.mean([one(t-.045*k) for k in range(14)], 0)
def act(q, t, J=None):
    """what one person does at time t -> pose, x, y, heading"""
    i, p, job = q['i'], q['pose'], q['job']; J = joints(q) if J is None else J; u = t-LINE
    if SHOT == 14 and i in HANDS:
        w = t-SHOTS[14][1]; run = HANDS[i][3]; X_, x, y, h = play(q, 'wire_runner', w, t, J, run=local(q, [L.land(*r) for r in run[1]]), at=run[0]) if run else play(q, 'idle', w+3.1*i, t, J, pose='hips' if i == 4 else 'stand'); g, k = gaze(q, h, t); return motion.look(X_, g*k), x, y, h
    if i == 0: return play(q, 'officer', u, t, J, A=motion.wrap(q['h']-CH))
    if i == 1: return play(q, 'director', u, t, J)
    if i in (2, 3): du = {3: -3., 4: -3.83}.get(SHOT, 0); u += du; g = CH-q['h']; return play(q, 'nose_man', u, t, J, flip=i == 2, roll=(math.cos(g), math.sin(g)*(-1 if i == 2 else 1), -du), run=local(q, (C2(3.0, 4.2), C2(6.6, 9.0)) if i == 2 else (C2(1.4, -4.4), C2(4.4, -9.9)), i == 2), **(dict(pull=True, work=6.5, strikes=2) if i == 3 else {}))
    if i in (4, 5): return play(q, 'final_check', u, t, J, flip=i == 4, way=4. if i == 4 else 8.)
    if i in (20, 22, 23): return play(q, 'blast', u+.15*(i-21), t, J)
    if i == 21: return play(q, 'duck', u, t, J)
    if i in WALKER: way, v, run, _, _, arms = scene.WALK[WALKER.index(i)]; X, p, h, _ = motion.go(way, t, SHOTS[SHOT][1]-4.-i % 5 if SHOT in (1, 2, 9, 14) else -13., v, run, i, arms, J); return X, *p, h
    if p == 'sit': return motion.look(motion.alive(motion.V['sit'].copy(), t+7.3*i, i, .5), .7*noise(t, i, .3)), q['x'], q['y'], q['h']
    if p in ('push', 'carry'): return play(q, 'bench', t+1.7*i, t, J, z=1.05+.12*(i % 3))
    if p in ('kneel', 'kneel_low'): return play(q, 'work_bar' if p == 'kneel_low' or job == 'fuel' else 'squat_watch', t+1.7*i, t, J)
    if p == 'crouch' and job == 'chains': T = motion.info('tiedown')['seconds']; d, t0 = SHOTS[SHOT][:2]; return play(q, 'tiedown', (i*.618 % 1)*(T-d)+t-t0, t, J)
    if p == 'crouch': return play(q, 'squat_watch', t+1.7*i, t, J)
    if p[:5] == 'ahead': return play(q, ('ahead', 'slow', 'turn_left')[i % 3], t+1.7*i, t, J, flip=i % 2 == 1)
    n, o = ('listen', dict(pose=p)) if p in ('hips', 'arms_crossed') else ('idle', dict(pose='stand')) if ALONE[i] else ('talk', {}); a, b = play(q, n, t+1.7*i, t, J, **o), play(q, 'idle', t+1.7*i, t, J, pose=o.get('pose', 'talk_a')); X, x, y, h = motion.blend(a, b, (t+1.7)/1.1); g, w = gaze(q, h, t); return motion.look(X, g), x, y, h
PEOPLE = {}
def crowd(cam_f, dur, near=(9., 38., 110.), extra=()):
    """decide once per shot who is animated and how finely; everybody else keeps the still mesh of the scene file"""
    X = (0., .3, dur/2, dur-.3, dur); C = [cam_f(x) for x in X]; t0 = SHOTS[SHOT][1]; k = max(1., C[2][2]/38.) if near[0] else 1.
    for q in CAST:
        if SHOT == 14 and not at_home(q): ob('Crew_%03d_%s' % (q['i'], q['col'])).hide_render = True; continue
        d, seen = 1e9, False
        for x, c in zip(X, C): _, px, py, _ = act(q, t0+x); v = np.array([px, py])-np.asarray(c[0][:2]); f = np.array(c[1][:2])-np.asarray(c[0][:2]); f = f/max(np.linalg.norm(f), 1e-6); d = min(d, np.linalg.norm(v)); seen |= bool(v@f > -.15*np.linalg.norm(v)-3)
        if seen and d < near[2] and q['z'] > 15: PEOPLE[q['i']] = (q, 2 if d < near[0]*k else 1 if d < near[1]*k else 0); continue
        _, px, py, h = act(q, t0+dur/2); o = ob('Crew_%03d_%s' % (q['i'], q['col'])); o.location.x, o.location.y, o.rotation_euler.z = px, py, h          # a still figure, but where he is by then
    for i, (q, det) in PEOPLE.items():
        o = ob('Crew_%03d_%s' % (i, q['col'])); b = scene.body(q, det); o.data = crew.to_mesh('Live_%03d' % i, b); o.data.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); o.location = o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1); PEOPLE[i] = (q, det, b, o)
JBD = np.array(steam.at(-18.5, 0.))
def blow(x, y, t):
    """the air at a place on the deck: 12 m/s over the bow, and the exhaust of the jet on catapult 2. Free behind the nozzles, thrown up and aside by the deflector while that stands -> direction it moves, steady push, flutter, how fast the cloth beats"""
    r = np.array([x, y]); hot = .30+.70*ss(BURN, BURN+.5, t); s = launch(t-.12)[3]; d = JBD*0+launch(t-.12)[0][:2]-CU[:2]*7.4-r; a = float(d@CU[:2]); l = float(d[0]*CU[1]-d[1]*CU[0]); up = 1-ss(4.5, 7., t); V = np.array([-1.15, 0.]); G = 0.
    if a > -1.5: g = 2.4*hot*math.exp(-(l/(1.7+.17*max(a, 0)))**2)*math.exp(-max(a, 0)/55)*(1-up*(float((JBD-r)@CU[:2]) > 0)); V = V-CU[:2]*g; G += g          # straight behind it
    q = r-JBD; n = np.linalg.norm(q); g = 1.25*hot*math.exp(-(n/14.)**2)*math.exp(-s/22.); V = V+q/max(n, .5)*g*.6; G += g          # what spills round the deflector
    if -20 < a < 3: g = .45*hot*math.exp(-((abs(l)-2.)/4.)**2); G += g          # the air it drags along beside itself
    v = np.linalg.norm(V); return V/v, min(v, 1.75), min(1.15+1.25*G, 2.7), 1+1.1*min(G, 1.2)
BEAT = {}
def beat(q, t):
    """clock of the flapping cloth: runs faster the harder it blows"""
    k = q['i'], SHOT
    if k not in BEAT: a, d = SHOTS[SHOT][1]-.3, SHOTS[SHOT][0]+.6; T = np.arange(a, a+d, 1/24); _, x, y, _ = act(q, a+d/2); r = np.array([blow(x, y, u)[3] for u in T]); BEAT[k] = (T, T[0]+np.concatenate([[0], np.cumsum((r[1:]+r[:-1])/48)]))
    T, B = BEAT[k]; return float(np.interp(t, T, B))
def wear(q, b, t):
    X, x, y, h = act(q, t, b['J']); c, s = math.cos(h), math.sin(h); d, g0, g1, _ = blow(x, y, t); R, P = crew.fk(X, b['J']); v = crew.deform(b, R[0], P[0], beat(q, t), (c*d[0]+s*d[1], c*d[1]-s*d[0], 0.), (g0, g1), q['i'])*q['sc']; return np.stack([v[:, 0]*c-v[:, 1]*s+x, v[:, 0]*s+v[:, 1]*c+y, v[:, 2]+q['z']], -1).astype(np.float32)
def worn(t): return {i: (v, (wear(q, b, t+.02)-v)/.02 if det else None) for i, (q, det, b, o) in PEOPLE.items() for v in (wear(q, b, t),)}
def live(t, W=None):
    for i, (v, w) in (W or worn(t)).items():
        d = PEOPLE[i][3].data; d.vertices.foreach_set('co', v.ravel()); w is not None and d.attributes['velocity'].data.foreach_set('vector', w.ravel()); d.update()
def head(i, t): """where the head of one person is, on the deck"""; _, x, y, _ = act(CAST[i], t); return np.array([x, y, DZ+1.45])
def pilot(n, detail=1, **k):
    o = ob(n); b, v = crew.pilot(detail=detail, **k)
    if len(o.data.vertices) != len(v): o.data = crew.to_mesh(n+'_live', b, v)
    o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
def shot_off(t):
    """the pilot on the catapult: wipes out the controls, salutes inside shot 11, right hand to the grip, then the shot"""
    k = motion.pilot_launch(t); w = ss(-6.9, -6.4, t)*(1-ss(-4.9, -4.5, t)); a = (t+6.9)*TAU/1.9; y, p = motion.chain([(-99, .25, .05), (-10.1, -.95, .10), (-9.1, .95, .10), (-8.2, 0, .52), (-6.9, .15, .62), (-5.9, -.65, .02), (-4.3, 0, .42), (-3.5, .72, 0), (-2.1, 0, -.02), (2.9, .05, .10), (4.3, 0, -.05), (5.6, .1, .45), (6.5, 0, -.05)], t)
    k.update(yaw=y, pitch=p, stick=(-.05*w*math.sin(a), -.055*w*math.cos(a)) if w else k['stick'], pedals=w*math.sin(a+1.5), salute=ss(-3.35, -2.97, t)*(1-ss(-2.45, -2.07, t)), grip=ss(-1.95, -1.45, t)*(1-ss(2.75, 3.25, t)), nod=k['nod']*(t > -.1)); return k

# ------------------------------------------------------------------ things that never stand still
FLAG = None
def idle(t):
    """radars, flag, anchors, rotors of anything that flies"""
    global FLAG; ob('SPS48').rotation_euler.z = -t*TAU/4.; ob('SPS49').rotation_euler.z = t*TAU/5.
    me = ob('Flag').data
    if FLAG is None: FLAG = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', FLAG); FLAG = FLAG.reshape(-1, 3).copy()
    v = FLAG.copy(); u = np.clip(-v[:, 0]/2.9, 0, 1); z = v[:, 2]; a = u**.7; v[:, 1] = a*(.20*np.sin(u*9.5-t*17+z*.8)+.09*np.sin(u*17-t*29-z*1.7)+.12*np.sin(t*5.1+u*3)); v[:, 2] = z+a*.05*np.sin(u*13-t*21); v[:, 0] *= .965; me.vertices.foreach_set('co', v.ravel()); me.update(); h = ob('Helo_rotor'); h.rotation_euler = (0, 0, 0); h.rotation_euler[1] = t*27; ob('Helo_tailrotor').rotation_euler[1] = t*124
LINKS = ['Bow_chainL%d' % k for k in range(anchors.N)]+['Bow_anchorL']
def moor(k, S, n):
    """swing of the port anchor over the whole shot"""
    r = {m: next(p for q, p in bpy.data.objects.items() if q == m) for m in LINKS}; lip = np.array(r[LINKS[0]].location); sea0 = SHOTS[k][4]; dry = lambda x, y, t: float(seaway.swell(x, y, t))-seaway.rise(x, t, y)+1.2
    def level(x, y, t):
        if not S.ships[0].bow: return dry(x, y, t)
        return float(seaway.swell(x, y, t))+float(S.ships[0].bow.sample(np.array([x], np.float32), np.array([y], np.float32), t)[0, 0])-seaway.rise(x, t, y)
    P, hits = anchors.swing(lip, sea0-1/FPS, n+3, level); T = np.arange(len(P)); print('anchor: knocks against the plating %d times, swings up to %.1f degrees' % (hits, np.degrees(np.arccos(np.clip(((P[:, 0]-P[:, -1])/np.linalg.norm(P[:, 0]-P[:, -1], axis=1)[:, None])[:, 2], -1, 1))).max()))
    for f, p in zip(range(-1, n+2), P):
        for m, M in zip(LINKS, anchors.frames(p)): o = r[m]; o.rotation_mode = 'QUATERNION'; q = Matrix(M.tolist()).to_quaternion(); f > -1 and o.rotation_quaternion.dot(q) < 0 and q.negate(); o.location, o.rotation_quaternion = M[:3, 3], q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
def wetline(t):
    """how high the sea stood on the plating during the last seconds: it runs off at about half a metre a second"""
    m = bpy.data.materials['hull'].node_tree.nodes; X = np.array([-120., -40., 40., 90., 120., 140., 152.]); D = np.arange(0, 9, .15); bow = 2.3*sea.ss(96, 138, X); lev = np.max([seaway.swell(X, 0., t-d)-seaway.rise(X, t-d)+bow*np.clip(1+.13*seaway.dig(t-d)[0]+.24*max(0., seaway.dig(t-d)[1]), .5, 2.2)-.55*d for d in D], 0); b = float(np.polyfit(X[3:]-150, lev[3:], 1)[0])
    m['wetA'].outputs[0].default_value = float((lev[3:]-b*(X[3:]-150)).mean()); m['wetB'].outputs[0].default_value = b; m['wetC'].outputs[0].default_value = float(lev[:3].max()); m['wetT'].outputs[0].default_value = t % 60; m['wetF'].outputs[0].default_value = float(np.clip(.25-.35*seaway.dig(t)[1], .10, .8))
def puff(t): H = steam.load(HERE+'/8_work/simulations/steam', t); c = mix(3., .55, ss(-.2, .5, t)); H = c*(1-np.exp(-steam.billow(H, t)/c))*(.5+.5*ss(-.3, .5, t))*(1-ss(8.2, 10.4, t))*{4: .5}.get(SHOT, 1.); return np.where(H < .006, 0, H)
def vapour(name, t, lo=None, H=None):
    H = puff(t) if H is None else H; p = '%s/temporary/vdb_%s_%s.vdb' % (OUT, SHOT, name); g = [float(x) for x in open(HERE+'/8_work/simulations/steam/grid.txt').read().split()]; o = ocean.volume(name, p, H, g[3], g[4:7] if lo is None else lo, (.965, .975, .985), .55, 1.); o.parent = ob('Ship'); return o

# ------------------------------------------------------------------ the shots: seconds, t at the start, camera(t from 0) -> eye, target, lens, f-stop, focus, roll; and what moves
MARGIN = 1.22                                                         # backdrops are wider than the picture, so the blur of a fast pan never runs out of sky
def backdrop(k):
    """clouds rendered for exactly this camera, seen by camera rays only; light and reflections keep the all-round sky"""
    d = '%s/temporary/sky%d' % (OUT, k); w = bpy.context.scene.world; nt = w.node_tree; N, Lk = nt.nodes, nt.links; o = next(n for n in N if n.type == 'OUTPUT_WORLD'); old = o.inputs[0].links[0].from_socket; im = N.new('ShaderNodeTexImage'); im.name = 'plate'; im.extension = 'EXTEND'; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.name = 'wide'; b = N.new('ShaderNodeBackground'); b.inputs[1].default_value = ocean.K; lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    Lk.new(tc.outputs['Window'], mp.inputs[0]); Lk.new(mp.outputs[0], im.inputs[0]); Lk.new(im.outputs[0], b.inputs[0]); Lk.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); Lk.new(old, mx.inputs[1]); Lk.new(b.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], o.inputs[0]); os.makedirs(d, exist_ok=True); sc = bpy.context.scene
    W, H = 2048, int(2048*sc.render.resolution_y/sc.render.resolution_x); os.path.getsize('%s/temporary/plate_%d.%d.txt' % (OUT, k, os.getpid())) and on_card('clouds', 'plates', W, H, HERE+'/8_work/simulations/sky/sky.f32', HERE+'/8_work/simulations/sky/params.txt', '%s/temporary/plate_%d.%d.txt' % (OUT, k, os.getpid()), d, 24); return W, H
def card(k):
    """shot 1 flies inside the cloud: what hangs between camera and sea is a card 80 m ahead: light of the cloud plus what it lets through; above the horizon it is the sky itself"""
    d = '%s/temporary/sky%d' % (OUT, k); os.makedirs(d, exist_ok=True); sc = bpy.context.scene; W, H = sc.render.resolution_x, sc.render.resolution_y; me = bpy.data.meshes.new('Card'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((-.01, -.01), (1.01, -.01), (1.01, 1.01), (-.01, 1.01)))]          # 1% over the edge, or bright sky leaks in along the outermost pixels
    m = bpy.data.materials.new('card'); nt = m.node_tree; nt.nodes.clear(); N, Lk = nt.nodes, nt.links; im = N.new('ShaderNodeTexImage'); im.name = 'plate'; im.extension = 'EXTEND'; em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = ocean.K; tr = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader'); o = N.new('ShaderNodeOutputMaterial'); Lk.new(im.outputs[0], em.inputs[0]); Lk.new(im.outputs[1], tr.inputs[0]); Lk.new(em.outputs[0], ad.inputs[0]); Lk.new(tr.outputs[0], ad.inputs[1]); Lk.new(ad.outputs[0], o.inputs[0]); me.materials.append(m)
    nt = sc.world.node_tree; N, Lk = nt.nodes, nt.links; o = next(n for n in N if n.type == 'OUTPUT_WORLD'); old = o.inputs[0].links[0].from_socket; lp = N.new('ShaderNodeLightPath'); fog = N.new('ShaderNodeBackground'); fog.name = 'fog'; fog.inputs[1].default_value = ocean.K; ve = N.new('ShaderNodeMath'); ve.operation = 'MULTIPLY'; ve.name = 'veil'; mx = N.new('ShaderNodeMixShader')          # glass and paint mirror the cloud around them, not the sky outside it
    Lk.new(lp.outputs['Is Glossy Ray'], ve.inputs[0]); Lk.new(ve.outputs[0], mx.inputs[0]); Lk.new(old, mx.inputs[1]); Lk.new(fog.outputs[0], mx.inputs[2]); Lk.new(mx.outputs[0], o.inputs[0])
    c = bpy.data.objects.new('Card', me); sc.collection.objects.link(c); c.parent = ob('Camera'); c.location = (0, 0, -80); c.visible_diffuse = c.visible_glossy = c.visible_transmission = c.visible_volume_scatter = c.visible_shadow = False; os.path.getsize('%s/temporary/cams_%d.%d.txt' % (OUT, k, os.getpid())) and on_card('clouds', 'frames', W, H, HERE+'/8_work/simulations/sky/sky.f32', HERE+'/8_work/simulations/sky/params.txt', '%s/temporary/cams_%d.%d.txt' % (OUT, k, os.getpid()), d, 16); return W, H
def plate(k, f, size):
    import OpenImageIO as oiio
    d = '%s/temporary/sky%d' % (OUT, k); e = '%s/p%04d.exr' % (d, f); im = (bpy.data.materials['card'] if k == 1 else bpy.context.scene.world).node_tree.nodes['plate']; ch = 4 if k == 1 else 3
    if k != 1: g = 1/wide(k, f); mp = im.id_data.nodes['wide']; mp.inputs['Scale'].default_value = (g, g, 1); mp.inputs['Location'].default_value = (.5-.5*g, .5-.5*g, 0)
    if k == 1: c = ob('Camera').data; q = c.sensor_width/2/c.lens*80; ob('Card').scale = (1.02*q, 1.02*q*size[1]/size[0], 1); a = np.fromfile('%s/c%04d.f32' % (d, f), np.float32).reshape(-1, 4).mean(0); n = bpy.context.scene.world.node_tree.nodes; n['veil'].inputs[1].default_value = v = float(1-a[3]); n['fog'].inputs[0].default_value = (*(float(c) for c in a[:3]/max(v, .02)), 1)

    if not os.path.exists(e): a = np.fromfile('%s/c%04d.f32' % (d, f), np.float32).reshape(size[1], size[0], 4)[..., :ch]; w = oiio.ImageOutput.create(e); sp = oiio.ImageSpec(size[0], size[1], ch, 'half'); w.open(e, sp); w.write_image(np.ascontiguousarray(a)); w.close()
    q = bpy.data.images.load(e, check_existing=True); q.colorspace_settings.name = 'Linear Rec.709'; q.alpha_mode = 'CHANNEL_PACKED'; old = im.image; im.image = q
    if old and old != q: bpy.data.images.remove(old)
CALM, NOW = True, [1.]                                                # CALM: no trembling of the camera at 7 to 15 Hz, which made the first films nervous
HAND = [(d, math.exp(-d*d/(2*.15**2))) for d in np.arange(-.4, .41, .1)]; HAND = [(d, w/sum(q[1] for q in HAND)) for d, w in HAND]
def tremble(t, a, s=0.): return np.array([noise(t, s+1, 2.3)+.4*noise(t, s+4, 7), noise(t, s+2, 2.1)+.4*noise(t, s+5, 7), noise(t, s+3, 2.6)+.4*noise(t, s+6, 8)])*a
def shake(t, a, s=0.):
    """a calm hand: the trembling averaged over a third of a second of film"""
    return sum(w*tremble(t+d*t/NOW[0], a, s) for d, w in HAND) if CALM else tremble(t, a, s)
# 1: out of the cloud beside the cockpit, then the ship
A0, A1 = np.array([1960., 1660., 1010.]), np.array([1225., 1040., 640.])
slow1 = lambda x: x-.5*ss(0, 3, x)                                      # a longer approach inside the cloud: it opens on beat 8
def fly1(x):
    """beside the camera; slides ahead under us until its nozzles are in the picture, lights the burners, banks hard to the left and leads the way down to the ship. Its wing passes 1.9 m below the lens"""
    d = A1-A0; f = d/np.linalg.norm(d); r = np.cross(f, UP); r /= np.linalg.norm(r); g, h, k = max(0, x-2.8), max(0, x-3.62), ss(3.62, 4.8, x); b = -1.05*ss(3.62, 4.5, x)
    p = A0+d*(x/5.5)+np.array([0, 0, 1.2*noise(x, 3, .8)])*(1-ss(1.8, 3, x))+f*(13.5*g*g)-r*(6.5*h*h)+UP*(.6*h*h); n = f+UP*(.035-.05*k)-r*.10*k; n /= np.linalg.norm(n); q = np.cross(n, UP); q /= np.linalg.norm(q); u = np.cross(q, n); bk = .045*noise(x, 7, .7)+b; return p, n, u*math.cos(bk)+q*math.sin(bk)
def cam1(x):
    x = slow1(x); p, f, u = A0+(A1-A0)*(x/5.5), (A1-A0)/np.linalg.norm(A1-A0), UP; r = np.cross(f, u); r /= np.linalg.norm(r); u = np.cross(r, f); W = lambda q: p+f*q[0]-r*q[1]+u*q[2]
    e = spline([(0, (8.5, 2.5, 3.7)), (1.4, (7.5, 3.3, 3.65)), (2.8, (4.3, 3.9, 3.85)), (3.9, (-1.4, 3.3, 4.7)), (5.5, (-2.6, 2.4, 5.0))], x); look = spline([(0, (5.25, 0, 2.95)), (1.6, (5.3, .1, 2.95)), (2.8, (6.6, 0, 2.9)), (3.7, (16, -.3, 1.9))], x); a, b = W(e), W(look); w = ss(2.9, 4.6, x); ship = np.array([20., 0, 10.])+r*190.; d = b-a; d = d/np.linalg.norm(d); q = ship-a; q = q/np.linalg.norm(q); d = d*(1-w)+q*w; k = shake(x, .010+.012*w, 1); return a+shake(x, .012), a+(d/np.linalg.norm(d)+k*.5)*3.6, spline([(0, 40), (2.8, 34), (4.2, 38), (5.5, 52)], x), None, None, .03*noise(x, 9, .6)
def run1(x):
    x = slow1(x)
    l = ob('Sun').data; l['full'] = l.get('full', l.energy); l.energy = l['full']*mix(.16, 1., ss(2.0, 2.9, x)+.10*noise(x, 6, 3)*(x < 2.6)); p, f, u = fly1(x);                                     # little sun gets into the cloud
    put(ob('Fly0'), p, f, u); g = ss(3.52, 3.8, x)-ss(4.2, 4.55, x); surfaces('Fly0', stab=2+1.5*noise(x, 2, 2)+6*ss(4.1, 4.6, x), roll=2.2*noise(x, 5, 2.4)-20*g, rud=1.5*noise(x, 8, 2)); pilot('Pilot_Fly00', 2, **{**motion.pilot_formation(x), 'yaw': spline([(0, .55), (1.0, .95), (1.9, .9), (2.7, .1), (3.4, -.1)], x)+.55*ss(2.85, 3.4, x), 'pitch': spline([(0, -.02), (1.5, .02), (2.8, .12), (5.5, .1)], x), 'stick': (0, .03*g), 'thumb': 0.})
    for k, o in ((1, (-26, -30, -4)), (2, (-52, 22, 3))): q = A0+(A1-A0)*(x/5.5); r = np.cross(f, UP); r /= np.linalg.norm(r); e = (A1-A0)/np.linalg.norm(A1-A0); put(ob('Fly%d' % k), q+e*o[0]+np.cross(e, UP)*o[1]+UP*(o[2]+.8*noise(x, k, .5)), e+np.array([0, 0, .035])); pilot('Pilot_Fly%d0' % k, **motion.pilot_formation(x, 1 if o[1] > 0 else -1, 3.*k))
# 2: head-on at wave height, past the anchor and the bow wave, up to the deck edge
def cam2(x):
    x = x*4.8/4.5; e = spline([(0, (264, 25, 3.4)), (1.2, (240, 35, 3.0)), (2.3, (217, 45, 3.4)), (3.0, (203, 50, 4.6)), (3.9, (184, 54, 9.5)), (4.8, (163, 55, 19.))], x)+UP*afloat(x); b = spline([(0, (150, 2, 13.5)), (1.2, (148, 3, 12)), (2.3, (144, 6, 10)), (3.0, (140, 8, 9.5)), (3.9, (127, 10, 12)), (4.8, (102, 8, 18.5))], x); return e+shake(x, .16, 2), b+shake(x, .22, 5), spline([(0, 31), (2.2, 28), (3.4, 26), (4.8, 27)], x), None, None, .035*noise(x, 3, .5)
BOAT = None                                                           # height of the water under a camera that floats
def afloat(x): return float(np.interp(x*FPS, *BOAT)) if BOAT else 0.
def launch_boat(k, S, n):
    """the camera of shots 2 and 9 stands in a boat: it rides the waves, a little lazily, and never goes under"""
    global BOAT; BOAT = None
    if k in (2, 9): F = np.arange(-12, n+13, 3.); E = [fly(k, min(max(f, 0), n)/FPS)[0] for f in F]; z = np.array([float(S.tide(e[0], e[1], SHOTS[k][4]+f/FPS)[0]) for e, f in zip(E, F)]); w = np.exp(-np.arange(-4, 5)**2/6.); y = np.convolve(np.pad(z, 4, 'edge'), w/w.sum(), 'valid'); BOAT = (F, np.maximum(y*ss(12., 5., E[len(E)//2][2])+0., z+1.4-np.array([e[2] for e in E])))
# 9: between the escort and the carrier, both coming at us
def cam9(x): e = spline([(0, (346, 386, 2.6)), (4.5, (300, 382, 3.2))], x)+UP*afloat(x); return e+shake(x, .14, 21), np.array([166.-2*x, 240., 14.])+shake(x, .3, 22), 32, None, None, .03*noise(x, 7, .5)
# 10: the hook-up man runs clear, towards us
def cam10(x):
    e = np.array([*C2(11.5-.6*x, 10.8), DZ+1.25])+shake(x*1.4, .02, 31); m = head(2, SHOTS[10][1]+x); a = np.array([*C2(3.2, 3.4), DZ+1.15]); b = a+(m-a)*.55+shake(x*1.4, .03, 32); f = (b-e)/np.linalg.norm(b-e); return e, b, 40, 2.8, float((m-e)@f), .01*noise(x, 3, 1)
# 11: the pilot salutes
def cam11(x):
    p, f, u, s = jet(SHOTS[11][1]+x); l = np.cross(u, f); W = lambda q: p+f*q[0]+l*q[1]+u*q[2]; return W(spline([(0, (7.45, 2.30, 3.44)), (2.25, (7.0, 2.12, 3.40))], x))+shake(x*1.6, .006, 41), W((5.02, .02, 3.0))+shake(x*1.6, .008, 42), 66, 3.2, 3.33-.24*x, .01*noise(x, 3, 1)
# 3: long lens on the men around the jet
def cam3(x): return np.array([102.-.9*x, -7.6+.75*x, 21.0])+shake(x, .02, 3), np.array([77.6-.4*x, 1.9+.3*x, 21.15])+shake(x, .05, 8), 98, 2.8, 25.4-.4*x, 0
# 4: launch bar, shuttle, holdback
def cam4(x): e = spline([(0, (74.1, 7.55, 20.05)), (2.25, (73.35, 6.95, 19.93))], x); return e+shake(x, .006, 4), np.array([70.25, 4.72, 19.93])+shake(x, .012, 6), 42, 3.2, 3.95-.35*x, 0
# 5: burners against the deflector
def cam5(x): e = spline([(0, (63.6, 12.9, 20.25)), (2.25, (62.0, 11.8, 20.45))], x); k = .012+.05*ss(.70, .95, x); return e+shake(x*1.7, k, 5), np.array([56.0, 4.5, 21.3])+shake(x*2, k*1.4, 9), spline([(0, 40), (2.25, 37)], x), 4., 10.2-.9*x, .012*noise(x, 4, 5)
# 6: the shooter touches the deck
def cam6(x): e = spline([(0, (88.8, -8.9, 20.75)), (2.25, (86.4, -7.9, 20.2))], x); return e+shake(x*1.5, .03, 6), np.array([77.4, -1.6, 20.95-.25*ss(.5, 1.3, x)])+shake(x*1.5, .05, 12), 47, 3.5, math.dist(e[:2], (79.4, -3.4)), .02*noise(x, 3, .8)
# 7: the shot itself, camera beside the track, whip pan
def cam7(x):
    t = x-.15; e = np.array([134., -4.9, 20.75]); p, f, u, s = jet(t-.045); tg = p+f*3+u*2.0; tg = tg+np.array([0, 0, .5*ss(2.2, 3, t)]); near = math.exp(-((t-1.98)/.20)**2); return e+shake(x*2.2, .02+.17*near+.05*ss(1.4, 2, t)*(1-ss(2.4, 3.2, t)), 7), tg+shake(x*2.2, .05+.5*near, 13), spline([(0, 46), (1.2, 34), (1.9, 21), (2.5, 26), (3.6, 58)], x), None, None, .05*near
# 8: sweep round the bow from silhouette into full sun; the formation comes head-on over the ship and goes right over the camera on the last beat
def orbit(x): a = rad(-31+64*x/8.25); r = spline([(0, 262.), (4.1, 262.), (8.25, 276.)], x); return np.array([18+r*math.cos(a), r*math.sin(a), spline([(0, 13.), (3.2, 22.), (8.25, 42.)], x)])
def lead(x):
    """the formation leader: head-on, right over the camera at 8.31 s, then away on both burners, climbing"""
    E = orbit(8.25); h = np.array([E[0]-18, E[1], 0]); h /= np.linalg.norm(h); q = 8.31-x; d = 150*q-13*min(0., q)**2; return E-h*d+UP*(6.6+(.085*d if d > 0 else -.03*d+.00095*d*d)), h, d
def cam8(x):
    near = math.exp(-((x-8.3)/.28)**2); e = orbit(min(x, 8.6)); b = spline([(0, (74, -2, 19)), (4.1, (52, 0, 19)), (8.25, (30, 2, 26))], x); q = lead(min(x, 8.25))[0]-e; q = q/np.linalg.norm(q)-UP*.10; w = ss(7.45, 8.1, x); d = np.linalg.norm(b-e); b = e+((b-e)/d*(1-w)+q*w)*d; b = b+shake(x, .3, 2)+shake(x*2.2, 3.2*near, 13); l, r = spline([(0, 40), (4.1, 35), (8.25, 30), (8.75, 35), (9.3, 54), (10.25, 100)], x), .015*noise(x, 3, .4); e = e+shake(x, .22, 8)
    if x > 8.04:                                                       # they are over us: the camera whips round to the right, through the sun, and looks after them
        u = min(1., (x-8.04)/.66); s = u**3*(10-15*u+6*u*u); g = (b-e)/np.linalg.norm(b-e); p, h, _ = lead(max(x, 8.62)); a = p+h*4-UP*1.5-e; a /= np.linalg.norm(a); y0 = math.atan2(g[1], g[0]); y = y0-((y0-math.atan2(a[1], a[0])) % TAU)*s; z = mix(math.asin(g[2]), math.asin(a[2])-.015, s)+.10*4*s*(1-s); b = e+200*np.array([math.cos(y)*math.cos(z), math.sin(y)*math.cos(z), math.sin(z)])+shake(x, .5, 2)*s; r -= .30*4*s*(1-s)-.035*s
    return e, b, l, None, None, r
def run8(x):
    p, h, d = lead(x); l = np.array([-h[1], h[0], 0]); up = 0. if d > 0 else .03-.0019*d; g = max(0., x-8.95)          # behind us the two wingmen break away outwards
    for k, o in enumerate(((0, .8, 0), (-19, 17, -.6), (-19, -17, -.4))): c = np.sign(o[1])*(k > 0); a = c*1.05*ss(8.8, 9.3, x); put(ob('Fly%d' % k), p+h*o[0]+l*(o[1]+c*24*g*g)+UP*(o[2]+.6*noise(x, k, .6)*min(1, abs(d)/60)), h+l*c*.30*g+UP*(up-.045*ss(20, 60, d)+.06*ss(0, -40, d)), l*(.03*noise(x, k+4, .7)+math.sin(a))+UP*math.cos(a)); surfaces('Fly%d' % k, stab=2+noise(x, k, 2)+5*ss(8.8, 9.1, x), roll=14*c*(ss(8.75, 8.95, x)-ss(9.1, 9.3, x)))
# 12: goes on exactly where shot 8 is cut off, up behind the jets and into the cloud. 14: home, on to the third wire. Both follow the camera of the mission
CUT8, HOME = 9.75, math.ceil(X.DECK*FPS-1e-6)/FPS                     # second of shot 8 at which the mission begins; mission second at which the picture is back on deck
def cam12(x):
    E, D, U, Z = (np.asarray(q[0], float) for q in X.camera(np.array([float(x)]))); e, b, l, _, _, r = SHOTS[8][2](CUT8+x); e, b = np.asarray(e, float), np.asarray(b, float); d = (b-e)/np.linalg.norm(b-e); k = 1-float(X.s5(0, .7, x)); e = E+k*(e-np.array(X.END8['eye'])); v = D+k*(d-np.array(X.END8['dir'])/np.linalg.norm(X.END8['dir'])); v /= np.linalg.norm(v)
    q = np.cross(v, UP); q /= np.linalg.norm(q); w = np.cross(q, v); return e, e+v*100, float(Z)*(l/X.END8['lens'])**k, None, None, math.atan2(-float(U@q), float(U@w))+k*(r+X.END8['roll'])
def run12(x):
    """the three jets of shot 8 glide over into the climb of the mission"""
    run8(CUT8+x); w = float(X.s5(0, .5, x))
    for k in range(3): o = ob('Fly%d' % k); M = o.rotation_quaternion.to_matrix(); p, f, u = (q[0] for q in X.CLIMB[k].at(np.array([float(x)]))); put(o, Vector(np.array(o.location)*(1-w)+(p-u*X.CG)*w), np.array(M.col[0])*(1-w)+f*w, np.array(M.col[2])*(1-w)+u*w)
    pilot('Pilot_Fly00', 2, **motion.pilot_formation(x+3.))
def home(x):
    """the jet that comes home, measured on the ship: place, nose, up, seconds since its wheels touched, metres along the strip"""
    tm, P, f, z, s = X.GEAR; m = x+HOME; t = m-X.TRAP; q = np.array([np.interp(m, tm, P[:, i]) for i in range(3)]); g = lambda a, w: math.exp(-((t-a)/w)**2); a = rad(7.2*(1-ss(-.25, .55, t))-1.6*g(.5, .35)+1.0*g(2.45, .2)); b = .035*math.sin(m*3.1)*(1-ss(-.6, -.1, t))
    n = f*math.cos(a)+UP*math.sin(a); r = np.cross(f, UP); u = np.cross(r, n); u = u*math.cos(b)+r*math.sin(b); q = q+UP*(1.45*math.sin(a)+.22*(1-ss(0, .14, t))-.05*g(.22, .10))          # the main wheels hang down until they carry
    if t < 0: c = SHOTS[14][4]; M = np.linalg.inv(seaway.matrix(c+x))@seaway.matrix(c+x-t); q, n, u = M[:3, :3]@q+M[:3, 3], M[:3, :3]@n, M[:3, :3]@u          # the glide path stands still in the air while the ship moves under it
    return q, n, u, t, float(np.interp(m, tm, s))
def hook(x):
    """how far it hangs down (degrees) and where its point is: the deck pushes it up as soon as it touches"""
    q, n, u, t, s = home(x); l = np.cross(u, n); W = lambda a: q+n*(-4.85-2.58*math.cos(rad(a))+.33*math.sin(rad(a)))+u*(1.42+2.58*math.sin(rad(a))+.33*math.cos(rad(a))); lo, hi = -42., 10.
    if W(lo)[2] > DZ+.07: return lo, W(lo)
    for _ in range(18): c = (lo+hi)/2; lo, hi = (lo, c) if W(c)[2] > DZ+.07 else (c, hi)
    return hi, W(hi)
def cam14(x):
    E, D, U, Z = (np.asarray(q[0], float) for q in X.camera(np.array([x+HOME]))); q = home(x)[0]; k = shake(x*1.5, .004+.02*math.exp(-abs(x+HOME-X.TRAP-.1)/.25), 61); return E, E+(D+k)*30, float(Z), 4., max(3., float((q+UP*2-E)@D)), .008*noise(x, 3, .7)
def run14(x):
    q, n, u, t, s = home(x); o = ob('Land'); put(o, q, n, u); fly = 1-ss(-.1, .1, t); roll_ = max(0., s-home_s()); [turn('Land_wheel'+k, math.degrees(roll_/r)) for k, r in (('NL', .28), ('NR', .28), ('ML', .405), ('MR', .405))]
    surfaces('Land', stab=8+6*noise(x, 3, 1.6)*fly, roll=1.8*noise(x, 7, 1.8)*fly, flap=36, rud=1.2*noise(x, 5, 1.5)*fly, toe=10*(1-ss(1.5, 3, t))); turn('Land_hook', hook(x)[0]); turn('Land_launchbar', -60); turn('Land_canopy', 0)
    for k, d in (('gearML', -.22*(1-ss(0, .14, t))+.05*math.exp(-((t-.22)/.1)**2)), ('gearMR', -.22*(1-ss(0, .14, t))+.05*math.exp(-((t-.22)/.1)**2)), ('gearN', -.17*(1-ss(.42, .58, t))+.07*math.exp(-((t-.66)/.12)**2))): o = ob('Land_'+k); o['z0'] = o.get('z0', o.location.z); o.location.z = o['z0']+d
    for k in 'LR': petals('Land_nozzle'+k).value = .72+.28*ss(0, .4, t)-.5*ss(2.6, 3.4, t)+.02*noise(t, 3, 9)
    pilot('Pilot_Land0', 1, yaw=.12*noise(x, 21, .8), pitch=.10+.55*math.exp(-((t-.42)/.30)**2)*(t > -.5), lean=0., press=0., shake=.8*math.exp(-abs(t-.2)/.3), throttle=.10*ss(0, .2, t), stick=(.012*noise(x, 22, 3)*fly, .012*noise(x, 23, 3)*fly), t=x)
def home_s(): return float(np.interp(X.TRAP, X.GEAR[0], X.GEAR[4]))
HANDS = {20: (181., 5.5, 178., None), 16: (150., 16.5, -100., None), 17: (156., 17.4, -95., None), 4: (128., 17., -90., None), 6: (117., -17.3, 78., (3.0, ((124., -12.), (134., -5.), (139., -1.8)))), 7: (120.5, -18.4, 84., (3.35, ((128., -12.), (137., -6.), (143., -3.2))))}          # metres along and beside the strip, facing, (starts running at, way)
def at_home(q):
    """on deck while jets land: nobody at the catapults or inside the landing area except these few"""
    x, y = q['x']-L.LAND0[0], q['y']-L.LAND0[1]; s, t = x*L.LDIR[0]+y*L.LDIR[1], y*L.LDIR[0]-x*L.LDIR[1]; return q['i'] in HANDS or not (q['i'] < 24 or -5 < s < 245 and abs(t) < 15.)
def clear_deck():
    """turns the ship from launching to landing: catapults empty, deflectors down, one more jet"""
    c = scene.coll('Aircraft'); R = scene.hornet.f18(folded=False, crew=True, fine=True, hot=True, stores=1, modex='100', badge='badge1', tail='red').rig('Land', c); R[None].parent = ob('Ship'); b, v = crew.pilot(0., 0., 0.); o = scene.link('Pilot_Land0', crew.to_mesh('Pilot_Land0', b, v), 'Crew', (10-4.98, 0, 2.40)); o.parent = R[None]; o.color = (.1, .1, .1, crew.TONES[4])          # the same man as in Fly0
    for n in ('Launch', 'Next', 'Cat4', 'Land_holdback'):
        if n in bpy.data.objects: [setattr(q, 'hide_render', True) for q in [ob(n), *ob(n).children_recursive]]
    for k in range(1, 5): ob('JBD%d' % k).rotation_euler[1] = 0.
    A0 = math.atan2(L.LDIR[1], L.LDIR[0])
    for i, (s, t, a, _) in HANDS.items(): CAST[i].update(x=L.land(s, t)[0], y=L.land(s, t)[1], z=DZ-.001, h=A0+rad(a), tag='')
    me = ob('DeckGear').data; v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); q = v[:, :2]-np.array(L.LAND0); s, t = q@np.array(L.LDIR[:2]), q[:, 1]*L.LDIR[0]-q[:, 0]*L.LDIR[1]; w = [i for i, m in enumerate(me.materials) if m.name == 'wire']; import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); gone = {f for f in bm.faces if f.material_index in w and all(abs(s[u.index]-L.WIRES[2]) < 1. and abs(t[u.index]) < 16.6 for u in f.verts)}; assert gone, 'wire 3 not found'; bmesh.ops.delete(bm, geom=list(gone), context='FACES'); bm.to_mesh(me); bm.free()          # the wire that moves is drawn anew for every picture
    ob('Helo').location = (-430., -150., 58.)
def tube_(name, P, r, mat, W=None, n=8):
    """round line through points, rebuilt for every picture; W = the same points a fiftieth of a second later, for the blur"""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); A = np.cross(T, UP); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(A, T); c = np.arange(n)*TAU/n; V = (P[:, None]+r*(np.cos(c)[None, :, None]*A[:, None]+np.sin(c)[None, :, None]*B[:, None])).reshape(-1, 3); o = bpy.data.objects.get(name)
    if not o: me = bpy.data.meshes.new(name); m = len(P); me.from_pydata(V.tolist(), [], [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(m-1) for j in range(n)]); me.shade_smooth(); me.materials.append(bpy.data.materials[mat]); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); me.uv_layers.new(name='UVMap'); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = ob('Ship')
    me = o.data; me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.attributes['velocity'].data.foreach_set('vector', np.repeat(((W-P)*50 if W is not None else P*0), n, 0).astype(np.float32).ravel()); me.update(); return o
def wire3(x):
    """the third wire: at rest over its springs; then the hook drags its middle down the deck, waves run along both halves"""
    q, n, u, t, s = home(x); s0 = L.WIRES[2]; tip = hook(x)[1]; a = tip[:2]-np.array(L.LAND0); st, tt = float(a@np.array(L.LDIR[:2])), float(a[1]*L.LDIR[0]-a[0]*L.LDIR[1]); y = np.concatenate([np.linspace(-1, 0, 70)[:-1], np.linspace(0, 1, 70)]); w = 1-np.abs(y); d = max(0., st-s0); S = np.sign(y)
    if d <= 0: Q = np.stack([np.full(len(y), s0), 16.5*y, .05+.09*np.clip(1-(np.abs(16.5*y)/15)**6, 0, 1)], 1)
    else: g = math.exp(-max(t, 0)/.55); run = np.sin(w*21-t*46)*w*(1-w)*4*g; Q = np.stack([s0+d*w, 16.5*S*(1-w)+tt*w+.16*S*run, .055+(tip[2]-DZ-.05)*w**12+.10*np.abs(np.sin(w*17-t*39))*g*w*(1-w)*4], 1)
    f, l = np.array(L.LDIR[:2]), np.array([-L.LDIR[1], L.LDIR[0]]); return np.concatenate([np.array(L.LAND0)+Q[:, :1]*f+Q[:, 1:2]*l, DZ+Q[:, 2:]], 1)
FROTH = []
def tyre(x):
    """rubber smoke where both main wheels touch down and spin up: thrown forward for a moment, then the wind over the deck takes it aft"""
    if not FROTH: r = np.random.default_rng(3); n = (500, 90, 48); K = np.sqrt(sum(q*q for q in np.meshgrid(np.fft.fftfreq(n[0]), np.fft.fftfreq(n[1]), np.fft.rfftfreq(n[2]), indexing='ij'))); g = sum((lambda a: a/a.std()*w)(np.fft.irfftn(np.fft.rfftn(r.standard_normal(n))*np.exp(-.5*((K-1/c)/(.4/c))**2), s=n)) for c, w in ((9., .62), (4., .38))); FROTH.append(g.astype(np.float32)); FROTH.append(np.random.default_rng(5).uniform(-1, 1, (140, 6)))
    dx, lo = .2, np.array([18., -9., 0.]); n = FROTH[0].shape; H = np.zeros(n, np.float32); t = home(x)[3]; R = FROTH[1]
    for i in range(140):
        b = ((i//2)/70)**1.4*.55; a = t-b; sd = 1 if i % 2 else -1
        if a <= 0: continue
        c = np.array([np.interp(X.TRAP+b, X.GEAR[0], X.GEAR[4])-1.45+5*(1-math.exp(-a/.12))-7.5*max(0, a-.10)+R[i, 0]*(.5+3.*a), sd*(1.62+1.5*a*(1+.8*R[i, 4]))+R[i, 1]*(.18+2.4*a), .16+(1.5+1.3*R[i, 2])*a]); rad_ = .16+1.0*math.sqrt(a)*(1+.62*R[i, 3]); m = 1.2*math.exp(-b/.19)*math.exp(-a/1.0)*(.26/rad_)**1.2*(1+.7*R[i, 5])
        p = (c-lo)/dx; k = 2.3*rad_/dx; A = [max(0, int(q-k)) for q in p]; B = [min(z, int(q+k)+2) for q, z in zip(p, n)]
        if any(q >= z for q, z in zip(A, B)): continue
        g = [np.exp(-((np.arange(q, z)-v)*dx/rad_)**2) for q, z, v in zip(A, B, p)]; H[A[0]:B[0], A[1]:B[1], A[2]:B[2]] += (m*g[0][:, None, None]*g[1][None, :, None]*g[2][None, None, :]).astype(np.float32)
    N = np.roll(FROTH[0], (int(-7.5*t/dx), 0, int(1.0*t/dx)), (0, 1, 2)); H = np.clip(H*(1+1.05*N)-.02, 0, None)*2.6; o = ocean.volume('Tyre', '%s/temporary/tyre_%d.vdb' % (OUT, os.getpid()), H, dx, lo, (.86, .87, .89), .45, 1.); o.parent = ob('Ship'); o.location = (*L.LAND0, DZ); o.rotation_euler = (0, 0, math.atan2(L.LDIR[1], L.LDIR[0])); return o
def sparks(x):
    """the hook point grinds over the steel: hundreds of glowing grains, each a streak in the open shutter"""
    r = np.random.default_rng(8); N = 900; b = np.sort(r.uniform(-.16, 1.9, N)); b = b[(b < .25) | (r.uniform(0, 1, N) < .40)]; n = len(b); v0, vs, vu, life, size = r.uniform(.25, .85, n), r.normal(0, 2.6, n), r.uniform(.4, 4.6, n)*r.uniform(.3, 1, n), r.uniform(.10, .42, n), r.uniform(.006, .013, n); t = home(x)[3]; a = t-b; on = (a > 0) & (a < life); idx = np.nonzero(on)[0]
    f, l = np.array([*L.LDIR[:2], 0.]), np.array([-L.LDIR[1], L.LDIR[0], 0.]); C, V, G = np.full((420, 3), (0., 0., -50.)), np.zeros((420, 3)), np.zeros(420)
    for j, i in enumerate(idx[:420]):
        y = b[i]+X.TRAP-HOME; p = hook(y)[1]; sp = max(0., (home(y+.01)[4]-home(y-.01)[4])/.02); q = a[i]; w = f*(sp*v0[i]*math.exp(-2.2*q))+l*vs[i]+UP*(vu[i]-9.81*q); z = vu[i]*q-4.9*q*q; z = abs(z)*(.45 if z < 0 else 1); C[j] = p+f*(sp*v0[i]*(1-math.exp(-2.2*q))/2.2)+l*vs[i]*q+UP*(z-.03); V[j] = w; G[j] = size[i]*(1-.6*q/life[i])
    O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); W = (C[:, None]+G[:, None, None]*O[None]).reshape(-1, 3); o = bpy.data.objects.get('HookSparks')
    if not o: me = bpy.data.meshes.new('HookSparks'); me.from_pydata(W.tolist(), [], [tuple(6*k+q for q in tr) for k in range(420) for tr in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]); me.materials.append(materials.lamp('hookspark', (1., .50, .15), 420.)); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); o = bpy.data.objects.new('HookSparks', me); bpy.context.scene.collection.objects.link(o); o.parent = ob('Ship'); o.visible_shadow = False; bpy.data.materials['hookspark'].cycles.emission_sampling = 'NONE'
    me = o.data; me.vertices.foreach_set('co', W.astype(np.float32).ravel()); me.attributes['velocity'].data.foreach_set('vector', np.repeat(V, 6, 0).astype(np.float32).ravel()); me.update()
def came_home(x): tube_('Wire3', wire3(x), .021, 'wire', wire3(x+.02)); tyre(x); sparks(x)
# the song runs at 160 beats a minute = 9 frames a beat: every cut sits on beat 0 16 28 40 46 52 58 64 70 76 86 108, the burners light on 60 and the launch is on 76, both downbeats
HALF = {1: 'deck hull e2d mh60', 12: 'deck hull e2d mh60', 2: 'deck f18 e2d mh60', 9: 'deck hull f18 e2d mh60', 8: 'deck hull e2d mh60'}
SHOTS = {  # seconds, launch clock at the start, camera, extra motion, sea clock, what is needed
 1: (6., -40., cam1, run1, 846., dict(near=False, far=True, burn='Fly0')), 2: (4.5, -30., cam2, None, 12.17, dict(near=True, crew=True, wide=True)), 3: (2.25, -9.6, cam3, None, 49.35, dict(steam=True, crew=True)), 4: (2.25, -7.05, cam4, None, 51.9, dict(steam=True, crew=True)), 5: (2.25, -5.475, cam5, None, 53.475, dict(steam=True, crew=True, burn='Launch')),
 6: (2.25, -2.3, cam6, None, 56.65, dict(steam=True, crew=True, burn='Launch')), 7: (3.75, -.15, cam7, None, 58.8, dict(steam=True, crew=True, burn='Launch')), 8: (10.25, 3.6, cam8, run8, 62.55, dict(near=True, steam=True, burn='Launch', crew=True, wide=True)),
 9: (4.5, -34., cam9, None, 22.7, dict(near='Escort_Lead')), 10: (2.25, -7.55, cam10, None, 51.4, dict(steam=True, crew=True)), 11: (2.25, -3.6, cam11, None, 55.35, dict(steam=True, crew=True, burn='Launch')),
 12: (2.625, 13.35, cam12, run12, 72.3, dict(near=False, far=True)), 14: (4.375, -34., cam14, run14, 240., dict(crew=True))}
def began(k): return {12: 42., 14: 42.+HOME}.get(k) or sum(SHOTS[q][0] for q in ORDER[:ORDER.index(k)])          # second of the whole film

RIDE = (3, 4, 5, 6, 7, 10, 11, 14)                                                # cameras that stand on the deck
# No hard cuts: the last pictures of one shot and the first of the next are one flight of the camera, fastest on the cut. Pictures before and after the cut, places on the way
# (share of the way, x, y, z; on the deck measured on the ship), the same for the point it looks at, how much wider the lens gets, bank (rad), degrees it turns (None: it keeps looking at things)
JOIN = {(1, 9): (14, 10, ((.45, 800, 720, 250), (.8, 450, 470, 42)), (), .12, .10, None), (9, 2): (8, 8, ((.5, 296, 200, 13),), (), .15, -.12, None), (2, 3): (8, 8, ((.35, 143, 31, 24), (.7, 119, 6, 25)), (), .0, -.14, None),
        (3, 4): (7, 7, ((.4, 90.5, 3.5, 23.), (.75, 80., 9., 21.9)), (), .10, .12, None), (4, 10): (6, 6, ((.5, 77.2, 11.4, 21.1),), (), .12, -.05, None), (10, 5): (6, 6, ((.5, 72.4, 15.4, 22.9),), (), .15, .08, None),
        (5, 11): (6, 6, ((.5, 67.4, 12., 22.2),), (), .15, .07, None), (11, 6): (6, 6, ((.4, 79.8, 5.6, 22.9), (.75, 87., -2.4, 22.0)), ((.5, 71.5, 2.2, 23.1),), .15, -.10, None), (6, 7): (7, 6, ((.5, 110., -7.6, 22.8),), (), .15, .04, None),
        (7, 8): (10, 10, ((.3, 170., -7., 29.), (.7, 224., -72., 26.)), (), .12, .22, 137.4)}
FAR = {1: 1500., 9: 230.}
def pose(k, x, ship):
    """camera of shot k: place, direction, distance of what it looks at, lens, opening, focus, roll"""
    global BOAT; b_ = BOAT; BOAT = BOAT if k == SHOT else None; NOW[0] = x = x+1e-6; e, b, fl, fs, fo, ro = SHOTS[k][2](x); BOAT = b_; e, b = np.asarray(e, float), np.asarray(b, float)
    if ship and k not in RIDE: M = np.linalg.inv(seaway.matrix(SHOTS[k][4]+x)); e, b = M[:3, :3]@e+M[:3, 3], M[:3, :3]@b+M[:3, 3]
    n = np.linalg.norm(b-e); return e, (b-e)/n, max(n, FAR.get(k, 0.)), fl, fs, fo or n, ro
def leg(k, x):
    """the flight that picture belongs to: (from, to, share of the time)"""
    i = ORDER.index(k); f = x*FPS
    for a, b in [q for q in ((k, ORDER[min(i+1, len(ORDER)-1)]), (ORDER[max(i-1, 0)], k)) if q in JOIN]:
        m, n = JOIN[a, b][:2]; g = f-SHOTS[a][0]*FPS if a == k else f
        if (g > -m if a == k else g < n): return a, b, g, (g+m)/(m+n)
def speed(k, f): q = leg(k, f/FPS); return 16*(q[3]*(1-q[3]))**2 if q and 0 < q[3] < 1 else 0.          # 1 in the middle of a flight
def shut(k, f): return mix(SHUTTER, .80, speed(k, f))                          # a longer exposure while it flies: the streaks join up instead of flickering
def wide(k, f): return mix(MARGIN, 1.75, speed(k, f)**.5)                      # and more sky at the sides of the backdrop
def sweep(k, f):
    """the sea reaches as far as the view turns and the camera flies while the shutter is open: factor and metres"""
    if not speed(k, f) and k != 12: return 1., 0.
    h = shut(k, f)/2/FPS; (a, l), (b, _) = (((lambda v: v/np.linalg.norm(v))(np.array(q[1], float)-np.array(q[0], float)), q[2]) for q in (fly(k, f/FPS-h), fly(k, f/FPS+h))); tan = 18./l; p, q, r = (np.array(fly(k, f/FPS+j)[0], float)[:2] for j in (-h, 0., h)); return math.tan(min(1.3, math.atan(tan)+math.acos(max(-1., min(1., float(a@b))))/2+.03))/tan, float(max(np.linalg.norm(p-q), np.linalg.norm(r-q)))
def fly(k, x):
    """the camera of the film: eye, target, lens, opening, focus, roll"""
    q = leg(k, x)
    if not q: NOW[0] = x+1e-6; return SHOTS[k][2](x+1e-6)
    a, b, g, u = q; m, n, W, L_, dip, bank, turn_ = JOIN[a, b]; ship = a in RIDE or b in RIDE; A, B = pose(a, SHOTS[a][0]+g/FPS, ship), pose(b, g/FPS, ship); u = min(1., max(0., u)); s = u**3*(10-15*u+6*u*u); h = 4*s*(1-s)
    e = spline([(0, tuple(A[0]))]+[(w[0], w[1:]) for w in W]+[(1, tuple(B[0]))], s); t = spline([(0, tuple(A[0]+A[1]*A[2]))]+[(w[0], w[1:]) for w in L_]+[(1, tuple(B[0]+B[1]*B[2]))], s)
    if turn_ is not None: y0, y1 = (math.atan2(q[1][1], q[1][0]) for q in (A, B)); w = turn_+math.degrees(y1-y0-rad(turn_)+math.pi) % 360-180; y = y0+rad(w)*s; p = mix(math.asin(A[1][2]), math.asin(B[1][2]), s)-.10*h; t = e+100*np.array([math.cos(y)*math.cos(p), math.sin(y)*math.cos(p), math.sin(p)])
    if ship and k not in RIDE: M = seaway.matrix(SHOTS[k][4]+x); e, t = M[:3, :3]@e+M[:3, 3], M[:3, :3]@t+M[:3, 3]
    if k in (1, 2, 8, 9) and SEA: e = np.array([e[0], e[1], max(e[2], float(np.ravel(SEA.tide(e[0], e[1], SHOTS[k][4]+x))[0])+1.5)])
    op = mix(1/A[4] if A[4] else 0, 1/B[4] if B[4] else 0, s)*(1-.5*h); return e, t, math.exp(mix(math.log(A[3]), math.log(B[3]), s))*(1-dip*h), 1/op if op > .02 else None, math.exp(mix(math.log(A[5]), math.log(B[5]), s)), mix(A[6], B[6], s)+bank*h
SEA, OPEN = None, {}
FLEET = []
def sail(t):
    for h in FLEET: o = ob(h.name); M = Matrix(h.matrix(t).tolist()); q = M.to_quaternion(); o.rotation_quaternion.dot(q) < 0 and q.negate(); o.location, o.rotation_quaternion = M.translation, q
def setup(k, w, spp, S=None):
    global SHOT, W_, SEA; SEA, SHOT, W_ = S, k, w; dur, t0, cam_f, extra, sea0, need = SHOTS[k]; cam_f = lambda x: fly(k, x); CLOCK[0] = sea0-t0; sc = bpy.context.scene; scene.settings(w, int(w*804/1920)//2*2, spp); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = SHUTTER; sc.render.film_transparent = False; n = int(round(dur*FPS)); sc.frame_start, sc.frame_end = 0, n-1
    for i in [i for i in bpy.data.images if i.name.split('_')[0] in HALF.get(k, 'hull e2d mh60').split() and os.path.exists(HERE+'/7_textures/half/'+i.name)]:          # far away in this shot: half-size pictures, two or three GB less on the graphics chip
        q = bpy.data.images.load(HERE+'/7_textures/half/'+i.name); q.colorspace_settings.name = i.colorspace_settings.name; q.alpha_mode = i.alpha_mode; i.user_remap(q)
    im = sc.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'ZIP'; bpy.context.view_layer.use_pass_z = True; c = scene.camera(); c.parent = ob('Ship') if k in RIDE else None; c.rotation_mode = 'QUATERNION'; c.data.clip_start = .03
    if need.get('burn'): [flame(j) for j in (need['burn'], 'Fly0', 'Fly1', 'Fly2')[:4 if k == 8 else 1]]
    if k == 12: [flame('Fly%d' % j) for j in range(3)]; [setattr(o, 'hide_render', True) for o in ob('Ship').children_recursive]; import cloud; cloud.climb()
    if k == 14: clear_deck()
    FLEET[:] = [h for h in S.ships if bpy.data.objects.get(h.name)]; sea.ride(S, S.ships, sea0, dur); launch_boat(k, S, n)
    for o in bpy.data.objects:
        if o.name.startswith('Escort_') and o.parent is None and o.name not in [h.name for h in FLEET]: [setattr(c_, 'hide_render', True) for c_ in o.children_recursive]
    for o in bpy.data.objects:                                         # what a shot cannot see is not rendered
        if k not in (1, 8, 12) and o.name.startswith('Fly') and o.parent is None: o.location = (-4000, 0, 900)
        if k == 6 and o.name.startswith('Helo'): o.hide_render = True          # it would sit right on top of the canopy
    if k == 3: ob('Helo').location = (-126.7, 118., 35.6)                  # whole in the picture, not cut by its corner
    AUTO.clear(); k in (1, 8, 12) and AUTO.update(fbw.watch(['Fly0', 'Fly1', 'Fly2'], extra, np.arange(-1/24, dur+.09, 1/40), {1: slow1, 12: lambda q: float(X.W(q))}.get(k, lambda q: q))); [fbw.bend(q) for q in AUTO]
    pc = None
    for f in range(-1, n+2):                                           # rigid things and the camera are keyed over the whole shot, so motion blur sees them move
        x = f/FPS; key_launch(t0+x) if k not in (1, 2, 9, 12, 14) else None
        if k in (1, 2, 9, 12) and f == -1: key_launch(-20.)
        if extra: extra(x); auto(x)
        idle(sea0+x); sail(sea0+x); e, b, fl, fs, fo, ro = cam_f(x); OPEN[f] = fs; scene.aim(c, Vector(e), Vector(b), fl, fs, fo, ro); q = (Vector(b)-Vector(e)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), ro); pc and q.dot(pc) < 0 and q.negate(); pc = q.copy(); c.rotation_quaternion = q
        for o in [c]+[ob(m) for m in KEYED(k)]:
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
            if 'nozzle' in o.name and o.data.shape_keys: o.data.shape_keys.key_blocks['closed'].keyframe_insert('value', frame=f)
        c.data.keyframe_insert('lens', frame=f); c.data.dof.keyframe_insert('focus_distance', frame=f)
    if need.get('crew'): crowd(cam_f, dur, (0, 0, 330.) if need.get('wide') else (9., 38., 110.))
    if k in (1, 2, 8, 9): moor(k, S, n)
    cams(k, n, c, sc); return n
AUTO = {}
def auto(x):
    """flaps, slats, tails, rudders and wings of the flying jets answer to their real motion"""
    for n, L in AUTO.items(): fbw.show(n, fbw.moment(L, (x+1/24)*40))
def KEYED(k):
    r = {1: ['Fly0', 'Fly1', 'Fly2'], 8: ['Fly0', 'Fly1', 'Fly2', 'Helo_rotor', 'Helo_tailrotor'], 12: ['Fly0', 'Fly1', 'Fly2'], 14: ['Land']}.get(k, []); r = r+[h.name for h in FLEET]+['SPS48', 'SPS49']
    for j in r[:]+(['Launch', 'Shuttle2', 'JBD2'] if k not in (1, 2, 9, 12, 14) else []):
        if j not in r: r.append(j)
        r += [o.name for o in bpy.data.objects if o.name.startswith(j+'_') and o.type == 'MESH' and 'flame' not in o.name] if j in ('Launch', 'Fly0', 'Land') else []
    return r
def cams(k, n, c, sc):
    """camera at shutter opening and closing for the cloud renderer, and everything the sound mix needs"""
    L_, PL, J = [], [], dict(shot=k, fps=FPS, n=n, t0=SHOTS[k][1], frames=[], flown=[f for f in range(n) if speed(k, f)])
    for f in range(n):
        v = [f]; h = shut(k, f)/2
        for d in (-h, h): sc.frame_set(f, subframe=0.) if d < 0 and h == 0 else sc.frame_set(int(math.floor(f+d)), subframe=(f+d) % 1); M = c.matrix_world; R = M.to_3x3(); v += [*M.translation, *(R @ Vector((0, 0, -1))), *(R @ Vector((1, 0, 0))), *(R @ Vector((0, 1, 0)))]
        sc.frame_set(f); ocean.WIDE, ocean.TRAVEL = sweep(k, f); LENS[f] = ocean.lens(c, sc); M = c.matrix_world; tan = c.data.sensor_width/2/c.data.lens; v += [tan, SHOTS[k][4]+f/FPS]; L_.append(' '.join('%.6f' % q for q in v)); R = M.to_3x3(); q = [*M.translation, *(R @ Vector((0, 0, -1))), *(R @ Vector((1, 0, 0))), *(R @ Vector((0, 1, 0)))]; PL.append(' '.join('%.6f' % z for z in [f, *q, *q, tan*wide(k, f), SHOTS[k][4]+f/FPS])); J['frames'].append(dict(cam=[*M.translation], fwd=[*(M.to_3x3() @ Vector((0, 0, -1)))], right=[*(M.to_3x3() @ Vector((1, 0, 0)))], up=[*(M.to_3x3() @ Vector((0, 1, 0)))], tan=tan, jets={m: [*ob(m).matrix_world.translation] for m in ('Launch', 'Fly0', 'Fly1', 'Fly2', 'Helo', *(['Land'] if k == 14 else []))}, nose={m: [*(ob(m).matrix_world.to_3x3() @ Vector((1, 0, 0)))] for m in ('Launch', 'Fly0', *(['Land'] if k == 14 else []))}))
    open('%s/temporary/cams_%d.txt' % (OUT, k), 'w').write('\n'.join(L_)+'\n'); open('%s/temporary/plate_%d.txt' % (OUT, k), 'w').write('\n'.join(PL)+'\n'); json.dump(J, open('%s/shot_%d.json' % (OUT, k), 'w'))

LENS = {}
def near_(k, S): n = SHOTS[k][5].get('near'); return next((h for h in S.ships if h.name == n), S.ships[0]) if n else None
def ahead(k, f, S, px=None):
    """the slow sums for one picture: water, people, steam. They do without Blender, so they run while the picture before is still being drawn"""
    t, need = SHOTS[k][1]+f/FPS, SHOTS[k][5]; return LENS[f], ocean.wet(S, SHOTS[k][4]+f/FPS, LENS[f], px or max(1000, W_), 10, near_(k, S)), worn(t) if need.get('crew') else None, puff(t) if need.get('steam') else None
def frame(k, f, S, px=None, A=None):
    """everything that is rebuilt for one frame"""
    dur, t0, cam_f, extra, sea0, need = SHOTS[k]; sc = bpy.context.scene; sc.frame_set(f); x = f/FPS; t = t0+x; idle(sea0+x); c = ob('Camera'); c.data.dof.use_dof = bool(OPEN[f]); c.data.dof.aperture_fstop = OPEN[f] or 32; sc.render.motion_blur_shutter = shut(k, f); t1 = time.time()
    if extra: extra(x); auto(x); sc.frame_set(f)
    ocean.WIDE, ocean.TRAVEL = sweep(k, f); e = ocean.lens(c, sc); A = A if A and np.abs(np.hstack(A[0])-np.hstack(e)).max() < 1e-4 else (e, None, None, None); wetline(sea0+x); n = ocean.water(S, sea0+x, c, sc, '%s/temporary/mist_%d.vdb' % (OUT, k), px, 10, near_(k, S), A[1])
    for q in ('sea', 'deep'):                                        # the glow of the water lights things by bounces; as 4.6 million lamps it only cost time and memory
        if q in bpy.data.materials and bpy.data.materials[q].cycles.emission_sampling != 'NONE': bpy.data.materials[q].cycles.emission_sampling = 'NONE'
    if need.get('steam'): vapour('steam', t, H=A[3])
    if k == 1: u = slow1(x)-4.; burn('Fly0', ss(0, .08, u)*(1+.9*math.exp(-max(0, u-.08)/.12)), t)            # beat 12
    elif need.get('burn'): burn(need['burn'], ss(BURN, BURN+.14, t)*(1+.9*math.exp(-max(0, t-BURN-.12)/.12))*(1 if t < 9 else .8), t)
    if k == 8: [burn('Fly%d' % j, 1.*ss(8.2, 8.3, x), t) for j in range(3)]
    if k == 12: [burn('Fly%d' % j, 1., t) for j in range(3)]
    if k == 14: came_home(x)
    if need.get('crew'): live(t, A[2])
    if k not in (1, 2, 9, 12, 14): pilot('Pilot_Launch0', 2 if k == 11 else 1, **shot_off(t)); pilot('Pilot_Next0', yaw=.8*noise(t, 61, .35), pitch=.05+.1*noise(t, 62, .3), t=t)
    return time.time()-t1, n

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; opt = dict(q.split('=') for q in a if '=' in q); a = [q for q in a if '=' not in q]; k, OUT = int(a[0]), a[1]; os.makedirs(OUT+'/temporary', exist_ok=True); w = int(opt.get('w', 1920)); S = sea.Sea(); S.ships = fleet.ships(k); wave = next((h for h in S.ships if h.name == SHOTS[k][5].get('near')), S.ships[0]); wave.bow = sea.Bow(HERE+'/8_work/simulations/bow_waves/bow_%d' % k) if os.path.isdir(HERE+'/8_work/simulations/bow_waves/bow_%dL' % k) and any(q.startswith('w') for q in os.listdir(HERE+'/8_work/simulations/bow_waves/bow_%dL' % k)) else None; n = setup(k, w, int(opt.get('spp', 64)), S); fr = range(*(int(q) for q in a[2:5])) if len(a) > 3 else [f for f in range(n) if 'fly' not in opt or speed(k, f) or k == 8 and f > 192]; sc = bpy.context.scene
    if 'thr' in opt: sc.cycles.adaptive_threshold = float(opt['thr'])
    if 'vb' in opt: sc.cycles.volume_bounces = int(opt['vb'])
    size = (1920, 804, 1) if k == 1 else (2048, 857, 0); size_ok = lambda p: os.path.exists(p) and os.path.getsize(p) == size[0]*size[1]*16
    todo = lambda f: f in fr and not (os.path.exists('%s/s%d_%04d.exr' % (OUT, k, f)) and 'again' not in opt) and not size_ok('%s/temporary/sky%d/c%04d.f32' % (OUT, k, f))
    for q in ('cams', 'plate'): q = '%s/temporary/%s_%d.txt' % (OUT, q, k); open(q[:-4]+'.%d.txt' % os.getpid(), 'w').writelines([l for l in open(q) if todo(int(float(l.split()[0])))])      # clouds only for the frames asked for
    size = card(k) if k == 1 else backdrop(k)
    print('shot %d: %d frames, %d people animated' % (k, n, len(PEOPLE)), flush=True)
    gpu = Turn('gpu')
    def turn(s, *_):                                                   # two shots at once take turns on the graphics chip, but only while it draws: the next picture gets ready while the other one is drawn
        if 'Sample' in s: gpu.take()
        elif 'Finished' in s: gpu.give()
    bpy.app.handlers.render_stats.append(turn)
    name = lambda f: '%s/s%d_%04d.exr' % (OUT, k, f); fr = [f for f in fr if 'again' in opt or not (os.path.exists(name(f)) and os.path.getsize(name(f)) > 20000)]; px = int(opt['px']) if 'px' in opt else None; pool, job = ThreadPoolExecutor(1), None
    for f, g in zip(fr, fr[1:]+[None]):
        p = name(f); t2 = time.time(); A = job.result() if job else None
        if 'again' not in opt and os.path.exists(p): job = None; continue                          # the other process, working from the far end, was here first
        sc.frame_set(f); plate(k, f, size); frame(k, f, S, px, A); a_ = time.time()-t2; job = pool.submit(ahead, k, g, S, px) if g is not None and 'alone' not in opt else None; sc.render.filepath = p[:-4]+'.part.exr'; t = time.time(); bpy.ops.render.render(write_still=True); gpu.give(); os.replace(p[:-4]+'.part.exr', p); [os.path.exists(q) and os.remove(q) for q in ('%s/temporary/sky%d/%s' % (OUT, k, e % f) for e in ('c%04d.f32', 'p%04d.exr'))]; print('frame %d.%04d  scene %.1fs  render %.1fs' % (k, f, a_, time.time()-t), flush=True)
