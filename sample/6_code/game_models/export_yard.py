"""Game models of the island base, second part: houses, defences, stores, weapons. Textures are pressed by export_base.py; one sheet carries one big thing or many small ones.
Every thing stands on the ground at its own origin, its front looks towards -y.   python 6_code/game_models/export_yard.py <stage ...>"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import os, sys, math, random, re, time, numpy as np, bpy
import export_base as X, base, strike, yard, target
from mathutils.bvhtree import BVHTree
from export_base import E, A, T, K, C, Geo, V, Matrix, D, TAU, UP, HI, built, carve, pieces, new
from meshkit import Geo
FR = (1, 0, 0); X.FAR = 150.; os.environ.setdefault('PACK', 'CONCAVE'); X.LOOSE |= {'y_wire', 'y_flag', 'c_link', 'c_net', 'c_red', 'c_lit', 's_glow'}

# ------------------------------------------------------------------ lighter shapes of what only the base has
def bags(g, P, rows=5, l=.56, w=.30, h=.145, seed=1, mat='a_bag'):
    """a wall of filled bags along a path, laid like bricks"""
    r = random.Random(seed); P = [V((*p[:2], p[2] if len(p) > 2 else 0)) for p in P]; S = [0.]; [S.append(S[-1]+(b-a).length) for a, b in zip(P, P[1:])]
    def at(q): q = min(max(q, 0), S[-1]-1e-4); i = max(k for k in range(len(S)-1) if S[k] <= q); return P[i].lerp(P[i+1], (q-S[i])/(S[i+1]-S[i])), (P[i+1]-P[i]).normalized()
    for z in range(rows):
        n = int(S[-1]/l)
        for k in range(n+(z % 2 == 0)):
            p, d = at((k+.5*(z % 2))*l+l*.25); f, t, e = r.uniform(.92, 1.06), r.uniform(-.09, .09), [r.uniform(.93, 1.07) for _ in range(8)]
            with g.at(p+V((r.uniform(-.012, .012), r.uniform(-.012, .012), z*h+h*.5)), rz=math.atan2(d.y, d.x)+t, ry=r.uniform(-.05, .05)): g.loft([[(u*l*.52*f, w*.5*s*e[j]*math.copysign(abs(math.cos(a))**.7, math.cos(a)), h*.56*s2*math.copysign(abs(math.sin(a))**.6, math.sin(a))-(.012 if abs(u) < .4 else 0)) for j, a in enumerate((np.arange(8)+.5)*TAU/8)] for u, s, s2 in ((-1.02, .60, .22), (-.88, .95, .88), (0, 1.02, 1.), (.88, .95, .88), (1.02, .60, .22))], mat+'~')
def lighter():
    X.lighter(); grid = Geo.grid
    def grid_(s, rows, mat, skip=None, flip=False):          # waves of corrugated sheet are pressed into a flat one
        if mat != 'c_tin' or len(rows) < 30 or HI[0]: return grid(s, rows, mat, skip, flip)
        z = np.array([[p[2] for p in r] for r in rows]).mean(0)-.020; grid(s, rows, 'c_tin#', skip, flip); grid(s, [[(*p[:2], float(q)) for p, q in zip(r, z)] for r in (rows[0], rows[-1])], mat, None, flip)
    Geo.grid = grid_; A.sandbags = T.sandbags = C.sandbags = bags
def paints():
    X.paints(); base.materials_(); strike.paints()
    m, n = new('y_pane'); P = n.pos(); a, b = n.noise(1.7, P, 5., .6), n.noise(14., P, 4., .7); d = n.ss(n.add(n.mul(a, .7), n.mul(b, .3)), .46, .66); n.end(n.bsdf(Base_Color=n.mix(n.mul(d, .55), (.012, .017, .019), (.105, .095, .075)), Roughness=n.lerp(d, .05, .42), Normal=n('ShaderNodeBump', .12, .01, Height=a)))          # window with nothing behind it
    new('y_flag'); m, n = new('y_wire'); n.end(n.bsdf(Base_Color=(.035, .034, .033), Roughness=.55, Metallic=.4)); m, n = new('s_glow'); n.end(n('ShaderNodeEmission', (1., .62, .30), 60.))
def marks():
    """materials of the base that need no bake: wire mesh, camouflage net, lamps"""
    X.marks(); paints(); N = 512; u, v = np.meshgrid((np.arange(N)+.5)/N*4, (np.arange(N)+.5)/N*4); w = lambda s: np.abs(np.abs((u+s*v) % 1-.5))/.050; r = np.minimum(w(1), w(-1)); al = np.clip((1.12-r)/.24, 0, 1); q = np.sqrt(np.clip(1-r*r, 0, 1)); s = np.where(w(1) < w(-1), 1., -1.); t = np.clip(np.where(w(1) < w(-1), (u+v) % 1-.5, (u-v) % 1-.5)/.050, -1, 1)*.7; nx, ny = t, t*s; nz = np.sqrt(np.clip(1-nx*nx-ny*ny, .05, 1))
    J = {'y_wire': dict(color=[.035, .034, .033], rough=.55, metal=.4, alpha=1., spec=.5), 'c_link': E.keep('c_link', dict(color=[.36, .355, .34], alpha=al.astype(np.float32), rough=.45, metal=.7, spec=.5, normal=np.dstack([nx, ny, nz]).astype(np.float32)*.5+.5)), 'c_red': dict(color=[.5, .02, .01], rough=.4, metal=0., alpha=1., spec=.5, emit=[1., .05, .02], strength=20.), 'c_lit': dict(color=[.8, .7, .5], rough=.4, metal=0., alpha=1., spec=.5, emit=[1., .72, .38], strength=2.2), 's_glow': dict(color=[.5, .3, .15], rough=.5, metal=0., alpha=1., spec=.5, emit=[1., .62, .30], strength=30.)}
    i = D.images.load(HERE+'/7_textures/army_marks.png'); w, h = i.size; a = np.empty(w*h*4, np.float32); i.pixels.foreach_get(a); u0, v0, u1, v1 = A.CELLS['flag']; a = a.reshape(h, w, 4)[round(v0*h):round(v1*h), round(u0*w):round(u1*w), :3].astype(np.float32); a = np.where(a < .04045, a/12.92, ((a+.055)/1.055)**2.4); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w]/np.float32(w)          # cloth: sewn hems, faded towards the free end, creases
    rim = np.minimum(np.minimum(x, 1-x), np.minimum(y, h/w-y)); hem = np.clip(1-np.abs(rim-.016)/.0025, 0, 1); q = np.sin(x*31+np.sin(y*9)*2)*np.sin(y*23+x*7); a = (a*(1-.22*x[..., None])+.008*x[..., None]**2)*(1-.35*hem-.05*q)[..., None]; gx, gy = np.gradient(q*.0022-hem*.0012, 1/w)[::-1]; nz = 1/np.sqrt(gx*gx+gy*gy+1); J['y_flag'] = E.keep('y_flag', dict(color=np.clip(a, 0, 1), rough=.86, metal=0., spec=.25, alpha=1., normal=(np.dstack([-gx*nz, -gy*nz, nz])*.5+.5).astype(np.float32)))
    m = D.materials['c_net']; t = m.node_tree; x = next(q for q in t.nodes if q.type == 'MIX_SHADER'); b = next(l.from_node for l in x.inputs[2].links); t.links.new(x.inputs[0].links[0].from_socket, b.inputs['Alpha']); o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL' and q.is_active_output); t.links.new(b.outputs[0], o.inputs[0]); E.cycles(); S, k, n = 4., 1.125, 1024; r = E.bake('c_net', [(0, 5, 0), (S*k, 5, 0), (S*k, 5, S*k), (0, 5, S*k)], [(0, 0), (k, 0), (k, k), (0, k)], int(n*k), int(n*k), 16); J['c_net'] = {**E.keep('c_net', {q: E.seamless(a, n) if isinstance(a, np.ndarray) else a for q, a in r.items()}), 'metres_per_tile': S}; E.merge('materials.json', J)

# ------------------------------------------------------------------ many things on one sheet
def sheet(name, px, items, dense=lambda part, c, n: 1.):
    """items = {name: builder}: each becomes a root of its own, its moving parts hang on it -> roots"""
    X.GAP = 200.; g = Geo()
    for k, f in items.items():
        h = built(f); n, m = len(g.v), len(g.f); q = lambda p: k if p is None else k+'|'+p; g.v += h.v; g.f += [tuple(i+n for i in c) for c in h.f]; g.m += h.m; g.p += [q(p) for p in h.p]; g.uv.update({i+m: c for i, c in h.uv.items()}); g.piv[k] = None, Matrix(); g.piv.update({q(p): (q(par), F) for p, (par, F) in h.piv.items()})
    link = [i for i, m in enumerate(g.m) if m == 'c_link' and i in g.uv]; g.uv.update({i: [(a/.34, b/.34) for a, b in g.uv[i]] for i in link}); o = X.press(name, g, px, dense); R = []
    for q in list(o.children): q.parent = None; R.append(q); [(setattr(c, 'name', c.name[len(name)+1:].replace('|', '_')), setattr(c.data, 'name', c.name)) for c in (q, *q.children_recursive)]
    D.objects.remove(o); X.GAP = 40.; return R
def closed(f, *a, **k):
    """house nobody looks into: its panes are dark"""
    def b(g): i = len(g.m); f(g, *a, **k); g.m[i:] = [m.replace('a_window', 'y_pane') for m in g.m[i:]]
    return b
def shift(g, pick, d):
    """moves some shapes"""
    P = np.array(g.v, float).reshape(-1, 3); q = {v for j, a, b, lo, hi, m in pieces(g) if pick(j, lo, hi, m) for i in range(a, b) for v in g.f[i]}
    for v in q: g.v[v] = tuple(P[v]+d)
def radio(g):
    """concrete tower of the search radar; the dish turns"""
    g.prism([(-3.2, -3.2), (3.2, -3.2), (3.2, 3.2), (-3.2, 3.2)], -.3, 12.5, 'c_wall', poly1=[(-2.5, -2.5), (2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)]); C.bx(g, -3.6, 3.6, -3.6, 3.6, 12.5, 13., 'c_wall', .04); g.rail([(-3.5, -3.5, 13), (3.5, -3.5, 13), (3.5, 3.5, 13), (-3.5, 3.5, 13)], 1.1, 1.4, 'a_steel', 2, .022, True); g.ladder((-3.35, .6, .1), (-2.72, .6, 13.), .5, 'a_steel', (-1, 0, 0)); g.cyl((0, 0, 13), (0, 0, 14.6), .7, n=24, mat='a_green'); C.door(g, (0, -3.14, 1.2), FR, (0, .058, 1), 1., 2.2, 'a_green', 1, 3)
    for q in range(4):          # slits with panes, a stain board, cable duct
        with g.at((0, 0, 0), rz=q*math.pi/2): [(C.bx(g, x-.42, x+.42, -3.2+.056*z-.05, -3.2+.056*z+.02, z-.45, z+.45, 'a_dark', .01), g.add([(x-.34, -3.2+.056*z-.055, z-.37), (x+.34, -3.2+.056*z-.055, z-.37), (x+.34, -3.2+.056*z-.055, z+.37), (x-.34, -3.2+.056*z-.055, z+.37)], [(0, 1, 2, 3)], 'y_pane')) for x, z in ((-1.2, 5.2), (1.2, 5.2), (-1., 9.4), (1., 9.4))]
    g.tube([(2.9, 1.0, .2), (2.62, .9, 6.), (2.42, .8, 12.4)], .06, 8, 'a_steel')
    with g.at((0, 0, 14.6)), g.part('dish', (0, 0, 0), UP): base.dish(g)
def mound(g):
    """soil over the ammunition store, held by the wing walls"""
    x, y = np.linspace(-11.2, 11.2, 33), np.r_[np.linspace(-4.4, .5, 8), np.linspace(1.6, 21., 18)]; u, v = np.meshgrid(x, y, indexing='ij'); w = .28*np.sin(u*.9+1.7*np.sin(v*.7))*np.sin(v*.8+u*.3); wing = np.where(v < .5, 5.45+np.clip(-v, 0, 4.2)/4.2*2., 0.); z = 4.75*E.crew.ss(11., 6.2, np.abs(u)+w)*E.crew.ss(20.8, 14., v+w)*np.where(v < .5, E.crew.ss(-5.2, .3, v), 1.)+.05*w; z[np.abs(np.abs(u)-11.2) < .01] = -.15; z[:, -1] = -.15; z[:, 0] = -.15
    for s in (-1, 1):
        k = [i for i in range(len(x)) if s*x[i] > 0]; rows = [[(float(s*max(s*u[i, j], wing[i, j])), float(v[i, j]), float(min(z[i, j], 3.05 if v[i, j] < -.4 else 9.))) for j in range(8)] for i in k]; e = rows[0 if s > 0 else -1]; e[:7] = [(p[0]-s*.28, *p[1:]) for p in e[:7]]; g.grid(rows, 'c_earth~', flip=True)          # the soil ends inside the wing wall; a cheek of concrete closes the front above it
        a, b, c = e[5], e[6], (s*4.80, .06, 4.70); g.add([(*q[:2], 2.6) for q in (a, b, c)]+[c, b, a], [(0, 1, 4, 5), (1, 2, 3, 4)], 'c_wall')
    g.grid([[(float(u[i, j]), float(v[i, j]) if j > 7 else .5, float(z[i, j])) for j in range(7, len(y))] for i in range(len(x))], 'c_earth~', flip=True)
def razor(g, l=5., r=.42, turns=22, N=12):
    """one bay of coiled wire with blades, lies on the arms of the fence at z = 2.5"""
    P = lambda i: V((-l/2+l*i/(turns*N), r*math.cos(TAU*i/N)*(1+.04*math.sin(i*.7)), r+r*math.sin(TAU*i/N)*(1+.05*math.sin(i*.31)))); g.tube([P(i) for i in range(turns*N+1)], .0050, 3, 'a_steel', False)
    for i in range(1, turns*N, 2): p, a = P(i), TAU*i/N; o, t = V((0, math.cos(a), math.sin(a))), V((.03, -math.sin(a), math.cos(a))); g.add([tuple(p+t*.034+o*.015), tuple(p-t*.034-o*.015), tuple(p+t*.034-o*.015), tuple(p-t*.034+o*.015)], [(0, 1, 2), (0, 3, 1)], 'a_steel')
def bunker(g): C.bunker(g); mound(g)
def tower(g):
    C.tower(g); h = 7.36; me = g.cur; carve(g, 'light', ((1.34, -2.5, h+.80), (2.6, -1.3, h+2.)), (1.9, -1.9, h+1.25), UP, of=me); carve(g, 'gun', ((-.6, -3.1, h+.93), (.3, -1.45, h+1.5)), (-.2, -1.87, h+1.2), UP, of=me)
def tank11(g):
    """standing fuel tank, its roof can fly off"""
    C.fueltank(g); t = 1.19-3.95          # the second name goes to the other side
    for v in {v for i in [i for i, m in enumerate(g.m) if m == 'a_mark'][-7:] for v in g.f[i]}: x, y, z = g.v[v]; g.v[v] = (x*math.cos(t)-y*math.sin(t), x*math.sin(t)+y*math.cos(t), z)
    with g.at((0, 0, 11.)), g.part('lid'): C.fuellid(g)
def gate(side):
    """concrete pillar with its lattice gate, which rolls past it"""
    def b(g): i = len(getattr(g, 'log', ())); C.gatepost(g, side); f = lambda j, lo, hi, m: j >= i and max(abs(lo[0]), abs(hi[0])) > .5 and lo[1] > .1 and lo[0]*side > -.2 and hi[0]*side > -.2 and m not in X.LOOSE and m != 'c_wall'; shift(g, f, (0, .32, 0)); carve(g, 'leaf', f, (side*.55, .57, 0), of=g.cur)
    return b
def flagpole(g):
    C.flagpole(g); Q, F, U = C.flag(0.); i = len(g.f)
    with g.at((0, 0, 11.9)), g.part('flag', (0, 0, 0), UP): g.add([tuple(map(float, v)) for v in Q], F, 'y_flag')
    g.uv.update({i+k: [tuple(map(float, U[v])) for v in f] for k, f in enumerate(F)})
def pole(g, wires=True, box=False):
    """power pole; its three wires hang to the next one, 40 m along x"""
    g.cyl((0, 0, -.3), (0, 0, 9.4), .16, .11, n=12, mat='a_wood'); C.bx(g, -.06, .06, -1.15, 1.15, 8.75, 8.90, 'a_wood'); [g.lathe_at((0, o, 8.9), g) if 0 else g.cyl((0, o, 8.9), (0, o, 9.1), .055, .03, n=10, mat='a_white') for o in (-1., 0, 1.)]; [g.cyl((-.02, o*.62, 8.80), (-.02, 0, 8.15), .018, n=6, mat='a_steel') for o in (-1, 1)]
    if wires: [g.tube([(40*t, o, 9.1-40*.13*t*(1-t)) for t in np.linspace(0, 1, 15)], .012, 4, 'y_wire', False) for o in (-1., 0, 1.)]
    if box: C.bx(g, .2, 1.0, -.4, .4, 6.2, 7.4, 'a_green', .04); [g.cyl((.6, o, 7.4), (.6, o, 7.75), .05, n=10, mat='a_white') for o in (-.25, 0, .25)]; [C.bx(g, .12, .22, -.3, .3, z, z+.08, 'a_steel') for z in (6.3, 7.2)]; [C.louvre(g, (.6, s*.40, 6.8), (-s, 0, 0) if s > 0 else FR, UP, .55, .8, 9, 'a_green') for s in (-1, 1)]
def wires(g): [C.cable(g, [(10*t+.5*math.sin(5*t+k), .22*k+.45*math.sin(4*t+2*k)) for t in np.linspace(0, 1, 18)], r, m, k) for k, (r, m) in enumerate(((.028, 'a_rubber'), (.022, 'a_rubber'), (.018, 'a_yellow')))]
def mast(g):
    C.mast(g)
    for j, a, b, lo, hi, m in pieces(g):
        if max(hi-lo) > 13 and min(hi-lo) < 14.5 and lo[2] > -.7 and abs(hi[0]+lo[0]) > 6: g.m[a:b] = ['y_wire']*(b-a)          # the ropes that hold it
def container(g, mat='a_green'):
    """the film's container with a beam over both ends, where it is open under the roof, and with its number painted on the ribs: in the film it floats in front of them"""
    put, C.mark = C.mark, lambda g, k, *a, **q: k == 'n341' or put(g, k, *a, **q); C.container(g, mat); C.mark = put; X_ = np.linspace(-2.91, 2.91, 72); Y_ = -1.22+.045*((np.arange(72)//3) % 2)+.001; u0, v0, u1, v1 = A.CELLS['n341']; h = .4*abs(v1-v0)/abs(u1-u0); x = np.r_[-2., X_[(X_ > -2) & (X_ < -1.2)], -1.2]; y = np.interp(x, X_, Y_); i = len(g.f)
    g.add([(a, b, 2.1+z) for a, b in zip(x, y) for z in (-h, h)], [(2*k, 2*k+2, 2*k+3, 2*k+1) for k in range(len(x)-1)], 'a_mark'); U = u0+(u1-u0)*(x+2)/.8; g.uv.update({i+k: [(U[k], v0), (U[k+1], v0), (U[k+1], v1), (U[k], v1)] for k in range(len(x)-1)})
    [A.bx(g, *sorted((e*3.03, e*2.87)), -1.07, 1.07, 2.42, 2.59, mat) for e in (-1, 1)]
def basin(g, sign=False):
    """5.8 m of the concrete wall round the fuel tanks"""
    C.bx(g, -2.9, 2.9, -.2, .2, -.3, 1.7, 'c_wall', .03); C.bx(g, -2.88, 2.88, -.26, .26, -.3, .12, 'c_wall', .03); [C.bx(g, x-.012, x+.012, -.206, .206, .1, 1.71, 'a_dark') for x in (-2.888, 2.888)]
    if sign: A.mark(g, 'warn', (0, -.203, 1.1), (1, 0, 0), (0, 0, 1), .8)
def basin_pipe(g):
    """suction pipe through that wall, with flanges and a valve"""
    g.tube([(0, -2.3, .43), (0, 2.2, .43), (3, 5.2, .43)], .11, 14, 'a_steel'); [g.cyl((0, y-.02, .43), (0, y+.02, .43), .17, n=20, mat='a_steel') for y in (-2.28, -.9, -.86, .55)]; g.cyl((0, -1.2, .43), (0, -1.2, .86), .045, n=12, mat='a_steel'); X.K.handwheel(g, (0, -1.2, .90), (0, 0, 1), .16, 'a_red'); C.bx(g, -.14, .14, -1.36, -1.04, .27, .60, 'a_steel', .03)
    for y in (-2.0, 1.2): C.bx(g, -.09, .09, y-.06, y+.06, -.2, .33, 'c_wall', .01)
B = lambda f, *a, **k: lambda g: f(g, *a, **k)
eye = lambda part, c, n: .35 if part == 'fuel_tank' and .1 < c[2] < 11 and math.hypot(c[0], c[1]) < 9.93 else (.6 if n[2] > .6 and c[2] > 2.6 else 1.)*(1. if c[2] < 5 else .8)          # what people stand next to gets more pixels than roofs
HOUSES = {'barrack_long': (4096, dict(barrack=closed(C.barrack, 34., 11., seed=1))), 'barrack_short': (2048, dict(barrack_small=closed(C.barrack, 16., 8., seed=5, wall='c_wall'))), 'workshop': (4096, dict(hall=closed(C.hall, 44., 24., seed=6))), 'gatehouse': (2048, dict(guardhouse=C.guardhouse)), 'pumps': (2048, dict(pumphouse=closed(C.pumphouse))), 'watch': (2048, dict(tower=tower)), 'store': (4096, dict(bunker=bunker)), 'radarhouse': (2048, dict(radar_tower=radio)),
          'carport': (4096, dict(shelter=B(C.shelter, bays=5))), 'water': (2048, dict(water_tower=C.watertower)), 'aerial': (2048, dict(mast=mast)), 'fuel': (4096, dict(fuel_tank=tank11, depot_tank=C.lying))}
GEAR = {'defence': (4096, dict(fence=C.fence, razor_wire=razor, gate_left=gate(1), gate_right=gate(-1), barrier=B(C.barrier, l=11.), jersey=C.jersey, baskets=B(C.basket, [(0, 0), (6.4, 0)], 2), gun_ring=C.ringwall, nest=B(C.ringwall, 2.5, -2.2, 2.4, 6, 3), net=B(C.net, l=9.5, w=7., h=3.5), board=C.board, area_sign=B(C.board, cell='area', w=1.9, h=1.25, z=1.0), stop_sign=C.sign)),
        'supply': (4096, dict(container=container, container_red=B(container, mat='a_red'), barrels=C.barrels, crates=C.crates, crates_big=B(C.crates, n=12, seed=4), pile=C.pile, flood_light=C.flood, flagpole=flagpole, power_pole=pole, power_pole_box=B(pole, wires=False, box=True), cables=wires, basin_wall=basin, basin_wall_sign=B(basin, sign=True), basin_pipe=basin_pipe))}
E.MOVES.update(base_buildings={'light': (-180, 180), 'gun': (-70, 70), 'dish': None}, base_gear={'arm': (-85, 0), 'leaf': ('slide', 'X', -7.1, 7.1), 'flag': (-180, 180)}, weapons={}, headquarters={}, headquarters_collapse={}, headquarters_ruin={})
E.NOTE.update({'fuel_tank_lid': 'the roof: a part of its own so that it can fly off', 'barrier_arm': '-85 = open', '_flag': 'waving shape, turns with the wind', 'gate_left_leaf': '-7.1 = closed; it only rolls to the negative side', 'gate_right_leaf': '7.1 = closed; it only rolls to the positive side'})
def rows(R, wide=60.):
    """things of one file side by side, in rows"""
    x = y = deep = 0.
    for o in R:
        bpy.context.view_layer.update(); q = E.points(o); lo, hi = q.min(0), q.max(0)
        if y and y+hi[1]-lo[1] > wide: x += deep+2; y = deep = 0.
        o.location = (x-lo[0], y-lo[1], 0); y += hi[1]-lo[1]+1.5; deep = max(deep, hi[0]-lo[0])
    return R
def export(name, S, only=()):
    paints(); R = [r for k, (px, items) in S.items() if not only or k in only for r in sheet(k, px, items, eye)]; rows(R); more = {**GROUND, **({'switch': {'fuel_tank_lid': 'roof of the tank'}} if any(r.name == 'fuel_tank' for r in R) else {})}; E.export(name, R, more=more)
# ------------------------------------------------------------------ the headquarters: whole, falling, fallen
GROUND = dict(ground='stands on the ground: undersides that nobody can see are left out')
T0, T1 = -.15, 11.          # seconds round the blast that the clip shows; the last length of the mast lands after 10.4 s
NEAR = 45.          # metres: what flies farther is an object of its own in the ruin
def furnish(w):
    """windows, pipes, roof units and mast of base.dress() without its reinforcing steel -> corners, faces, material names, piece of the wreck that carries every face; the lengths of the mast are pieces of their own; the same as one Geo"""
    d = base.dress(w); Q = [(d['V'][list(f)], d['names'][m], int(d['I'][f[0]])) for f, m in zip(d['F'], d['M']) if d['names'][m][:5] != 'b_bar']; n = len(w['C']); return Q+[(np.array([g.v[i] for i in f]), m, n+j) for g, _, j in d['mast'] for f, m in zip(g.f, g.m)], [c for _, c, _ in d['mast']], [([tuple(v) for v in d['V'].tolist()], *zip(*[(f, d['names'][m]) for f, m in zip(d['F'], d['M']) if d['names'][m][:5] != 'b_bar']))]+[(g.v, g.f, g.m) for g, *_ in d['mast']]
def whole(bodies):
    """the building before the bomb: dark behind every window, a loading bay behind the gate"""
    g = Geo(); [base.panel_box(g, p, base.KIND[p[-1]]) for p in target.panels()]
    for v, f, m in bodies: k = len(g.v); g.v += v; g.f += [tuple(i+k for i in q) for q in f]; g.m += m; g.p += [None]*len(f)
    for o, a, b, u, la, lb, th, op, kd in target.panels():
        if op is not None and op[1]-op[0] < 5 and op[2] > .5: g.add([tuple(o+a*s+b*t-u*.29) for s, t in ((op[0]-.02, op[2]-.02), (op[1]+.02, op[2]-.02), (op[1]+.02, op[3]+.02), (op[0]-.02, op[3]+.02))], [(0, 1, 2, 3)], 'y_pane')
    x0, x1, y = -target.BX+.33, -target.BX+6.6, 4.70; bx = lambda *q: g.box(*q); bx(x0, x1, -y, y, -.10, .05, 'b_pad'); bx(x1, x1+.2, -y-.2, y+.2, -.1, 4.2, 'b_in'); bx(x0, x1, -y, y, 3.93, 4.1, 'b_in'); [bx(x0, x1, min(s*y, s*(y+.2)), max(s*y, s*(y+.2)), -.1, 4.1, 'b_in') for s in (-1, 1)]
    [bx(x1-.07, x1, -2.7, 2.7, .06+.2*j, .245+.2*j, 'b_steel') for j in range(17)]; [bx(x1-.16, x1, s-.12, s+.12, .05, 3.6, 'b_dark') for s in (-2.8, 2.8)]; bx(x1-.42, x1, -2.95, 2.95, 3.46, 3.86, 'b_dark'); bx(x1-.08, x1, 3.35, 4.3, .05, 2.15, 'b_green'); bx(x1-.13, x1-.08, 3.45, 3.60, 1.05, 1.09, 'b_steel')
    for s in (-1, 1): bx(x0+1.5, x0+3.9, s*2.4-.11, s*2.4+.11, 3.85, 3.93, 'b_lens'); [bx(x1-.30, x1, s*q-.2, s*q+.2, .35, .85, 'b_tyre') for q in (1.5, 2.3)]; bx(x0+.1, x1-.4, min(s*(y-.02), s*(y-.16)), max(s*(y-.02), s*(y-.16)), .05, .30, 'b_stripe'); g.cyl((x0+.4, s*(y-.12), 2.9), (x1-.2, s*(y-.12), 2.9), .055, n=8, mat='b_steel')
    return g
def groups(w, most=5):
    """neighbouring pieces of one wall that fly as one -> leader of every piece, -1 for those that stay"""
    n = len(w['C']); C, N, S = w['C'], w['N'], w['S']; lead = np.where(w['T0'] < 1e8, n, -1); hole = w['T0'] < 0
    for i in np.argsort(-S):
        if lead[i] != n: continue
        d = np.linalg.norm(C-C[i], axis=1); j = np.flatnonzero((lead == n) & (w['kind'] == w['kind'][i]) & (N@N[i] > .99) & (np.abs((C-C[i])@N[i]) < .25) & (hole == hole[i]) & (d < .72*(S+S[i])+.1) & (d > 0)) if w['kind'][i] != 'column' else []; lead[i] = i
        lead[sorted(j, key=lambda k: d[k])[:most-1]] = i
    return lead
class Sheet:
    """finds the place on a pressed sheet for a face that lies on the pressed body"""
    def __init__(s, o):
        me = o.data; q = len(me.polygons); v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); i = np.empty(q*3, np.int32); me.loops.foreach_get('vertex_index', i); u = np.empty(q*6, np.float32); me.uv_layers[0].data.foreach_get('uv', u)
        s.P = v.reshape(-1, 3)[i].reshape(-1, 3, 3).astype(float); s.U = u.reshape(-1, 3, 2).astype(float); k = X.islands(i, u.reshape(-1, 2), np.repeat(np.arange(q), 3)); s.lo = np.full((k.max()+1, 2), 9.); s.hi = -s.lo; [(np.minimum.at(s.lo, k, s.U[:, j]), np.maximum.at(s.hi, k, s.U[:, j])) for j in range(3)]; s.k = k; s.tree = BVHTree.FromPolygons(s.P.reshape(-1, 3).tolist(), np.arange(q*3).reshape(-1, 3).tolist())
    def __call__(s, P, n):
        c = P.mean(0); hit = [(d, i) for _, m, i, d in s.tree.find_nearest_range(c.tolist(), .03) if abs(m.dot(n)) > .99]
        if not hit: return None
        i = min(hit)[1]; A, U = s.P[i], s.U[i]; e = np.stack([A[1]-A[0], A[2]-A[0]], 1); return np.clip(U[0]+(np.linalg.lstsq(e, (P-A[0]).T, rcond=None)[0].T)@(U[1:]-U[0]), s.lo[s.k[i]], s.hi[s.k[i]])
def ring(P, e=.045):
    """corners of a closed outline that matter"""
    a = max(range(len(P)), key=lambda i: np.linalg.norm(P[i]-P[0])); keep = {0, a}
    def cut(i, j):
        if j-i < 2: return
        q = P[np.arange(i, j+1) % len(P)]; d = q[-1]-q[0]; L = max(np.linalg.norm(d), 1e-9); r = np.linalg.norm(np.cross(q[1:-1]-q[0], d/L), axis=1); k = int(r.argmax())
        if r[k] > e: keep.add((i+1+k) % len(P)); cut(i, i+1+k); cut(i+1+k, j)
    cut(0, a); cut(a, len(P)); return sorted(keep)
def broken(w, Q, at):
    """the same building in pieces: outsides read the sheet of the whole one, insides and broken rims have paint of their own -> list of (corners, material, uv or None, piece)"""
    R = []; r = np.random.default_rng(3); burnt = r.random(len(w['C'])) < .35; first = np.r_[0, np.cumsum(np.bincount(w['I']))]; k3 = np.diff(first)//3; tile = lambda P, n: P[:, [(1, 2), (0, 2), (0, 1)][int(np.abs(n).argmax())]]/4
    for i, (a, k) in enumerate(zip(first, k3)):
        V_ = w['V'][a:a+3*k]; top, low = V_[:k], V_[2*k:]; j = ring(top) if k > 4 else list(range(k)); j = j if len(j) > 2 else list(range(k)); top, low = top[j], low[j]; top, low = (top[::-1], low[::-1]) if np.cross(top, np.roll(top, -1, 0)).sum(0)@(top.mean(0)-low.mean(0)) < 0 else (top, low); n = w['N'][i] if w['kind'][i] != 'column' else np.array([0., 0, 1]); c = w['C'][i]; m = len(j); kd = w['kind'][i]
        uv = at(top, V(n)) if kd in ('wall', 'block', 'roof', 'blockroof') and not burnt[i] else None; R.append((top, 'hq_skin', uv, i) if uv is not None else (top, 'b_in' if kd in ('floor', 'column') else 'b_soot', tile(top, n), i)); R.append((low[::-1], 'b_in', tile(low[::-1], n), i))
        for p in range(m): q = np.array([top[p], low[p], low[(p+1) % m], top[(p+1) % m]]); s = np.linalg.norm(q[3]-q[0]); t = p*.37+i*.11; h = np.linalg.norm(q[1]-q[0]); R.append((q, 'b_in' if kd == 'column' else 'b_break', np.array([(t, 0), (t, h/4), (t+s/4, h/4), (t+s/4, 0)]), i))
        b = [a_ for a_ in (np.cross(n, [0, 0, 1.]) if abs(n[2]) < .9 else np.array([1., 0, 0]),)][0]; b /= np.linalg.norm(b); e = np.cross(n, b)
        if w['S'][i] > 2.6 and kd != 'column':          # reinforcing steel sticks out of the rims of big pieces
            for d, s in ((b, e), (e, b)):
                for f in (-.45, 0., .45):
                    if r.random() > .42: continue
                    y = c+s*f*np.abs((top-c)@s).max(); hit = [((top[p]-y)@s, (top[(p+1) % m]-y)@s, p) for p in range(m)]
                    for g in (-1, 1):
                        x = [((top[p]+(top[(p+1) % m]-top[p])*(u/(u-v)))-y)@d for u, v, p in hit if u*v < 0]; x = [z for z in x if z*g > 0]
                        if not x: continue
                        z = g*max(abs(z) for z in x); L = r.uniform(.15, .75); o = y+d*(z-g*.06); t = o+d*g*(L+.06)+n*r.uniform(-.25, .25)*L+s*r.uniform(-.12, .12)*L; T = [np.array([p+(s*math.cos(h)+n*math.sin(h))*.013 for h in (0, 2.1, 4.2)]) for p in (o-n*.05, t-n*.05)]; T = T if np.cross(s, n)@(t-o) > 0 else T[::-1]; R += [(np.array([T[0][h], T[0][(h+1) % 3], T[1][(h+1) % 3], T[1][h]]), 'b_bar', np.array([(0, 0), (.05, 0), (.05, 1), (0, 1)]), i) for h in range(3)]
    up, W = {}, {}          # loose panes and plates are single sheets: they get a back
    def root(k):
        while up.setdefault(k, k) != k: k = up[k]
        return k
    key = [[(i, *np.round(p, 3).tolist()) for p in P] for P, _, i in Q]; [up.__setitem__(root(k), root(K_[0])) for K_ in key for k in K_[1:]]; nor = [np.cross(P[1]-P[0], P[2]-P[1]) for P, *_ in Q]; nor = [x/max(np.linalg.norm(x), 1e-12) for x in nor]; [W.setdefault(root(K_[0]), []).append(j) for j, K_ in enumerate(key)]
    lone = [j for J_ in W.values() if all(abs(nor[j]@nor[J_[0]]) > .99 and abs((Q[j][0][0]-Q[J_[0]][0][0])@nor[J_[0]]) < .01 for j in J_) for j in J_ if np.linalg.norm(nor[j]) > .5]; print('single sheets with a back: %d of %d faces' % (len(lone), len(Q))); Q = Q+[(Q[j][0][::-1]-nor[j]*.003, Q[j][1], Q[j][2]) for j in lone]
    for P, m, i in Q:
        n = np.cross(P[1]-P[0], P[2]-P[1]); L = np.linalg.norm(n)
        if L < 1e-9: continue
        uv = at(P, V(n/L)); R.append((P, 'hq_skin', uv, i) if uv is not None else (P, 'b_in', tile(P, n), i))
    return R
def solid_of(name, R, move=lambda P, i: P):
    """mesh of such a list -> object, piece of every corner"""
    names = list(dict.fromkeys(m for _, m, _, _ in R)); me = D.meshes.new(name); n = np.cumsum([0]+[len(P) for P, *_ in R]); me.from_pydata(np.concatenate([move(P, i) for P, _, _, i in R]).tolist(), [], [tuple(range(a, b)) for a, b in zip(n, n[1:])]); [me.materials.append(new(m)[0] if m not in D.materials else D.materials[m]) for m in names]; me.polygons.foreach_set('material_index', np.array([names.index(m) for _, m, _, _ in R], np.int32)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate([u for _, _, u, _ in R]).astype(np.float32).ravel()); me.update()
    o = D.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o, np.concatenate([np.full(len(P), i) for P, _, _, i in R])
def act(A, name, K):
    """clip from {channel: values, one row per picture}"""
    A.animation_data or A.animation_data_create(); a = D.actions.new(name); s = a.slots.new(id_type='OBJECT', name=A.name); cb = a.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(s, ensure=True)
    for path, Y in K.items():
        for j in range(Y.shape[1]): f = cb.fcurves.new(path, index=j); f.keyframe_points.add(len(Y)); f.keyframe_points.foreach_set('co', np.stack([np.arange(len(Y)), Y[:, j]], 1).astype(np.float32).ravel()); f.update()
    A.animation_data.action = a; A.animation_data.action_slot = s; return a
def quats(R):
    """turns as quaternions without a jump of sign"""
    q = np.array([Matrix(m).to_quaternion() for m in R]); s = np.cumprod(np.r_[1, np.where((q[1:]*q[:-1]).sum(1) < 0, -1, 1)]); return q*s[:, None]
def hq():
    """three models: the building, its fall as a clip on one bone per piece, and what is left of it"""
    paints(); base.grit('b_soot', (.075, .068, .060)); w = target.wreck(); Q, tops, bodies = furnish(w); g = whole(bodies); X.GAP = 200.; o = X.press('hq', g, 8192, lambda part, c, n: (1.45 if c[2] < 4.3 else 1.)*(.6 if n[2] > .6 else 1.)); X.GAP = 40.; o.name = o.data.name = 'headquarters'; at = Sheet(o); E.export('headquarters', [o], more=dict(**GROUND, note='the gate is on the -X side; windows are dark panes, there are no rooms behind them')); D.objects.remove(o)
    E.tiles(only=('b_in', 'b_break', 'b_soot', 'b_bar')); paints(); base.grit('b_soot', (.075, .068, .060)); n = len(w['C']); r = np.random.default_rng(4)          # the mast breaks into its five lengths as in the film
    M = [(c, .05+.012*j, [r.uniform(-14, 14), r.uniform(-14, 14), 20+7*j], r.normal(size=3)*2.2) for j, c in enumerate(tops)]; full = dict(C=np.r_[w['C'], [m[0] for m in M]], T0=np.r_[w['T0'], [m[1] for m in M]], V0=np.r_[w['V0'], [m[2] for m in M]], W0=np.r_[w['W0'], [m[3] for m in M]], S=np.r_[w['S'], [3.]*5], N=np.r_[w['N'], [[1., 0, 0]]*5], V=w['V'], I=w['I'])
    lead = np.r_[groups(w), n+np.arange(5)]; fl = target.Flight(full); R = broken(w, Q, at); B = sorted(set(lead.tolist())-{-1}); C = full['C']; K = round((T1-T0)*E.FPS)+1; soft = lambda t, d=.5: t if t < T1-d else T1-d+d*((t-T1+d)/d-((t-T1+d)/d)**2/2); P, T = map(np.array, zip(*[fl.at(soft(T0+k/E.FPS)) for k in range(K)])); name = {i: 'piece_%03d' % j for j, i in enumerate(B)}
    own = lead[np.r_[w['I'], n+np.concatenate([np.full(len(v), j) for j, (v, *_) in enumerate(bodies[1:])])]]; pts = np.r_[w['V'], np.concatenate([np.array(v) for v, *_ in bodies[1:]])]
    for i in B: z = pts[own == i]-C[i]; P[:, i, 2] += np.maximum(0, -.12-(P[:, i, 2]+np.einsum('kj,nj->kn', T[:, i, 2], z).min(1)))          # nothing sinks into the ground: it rolls over its corners
    ar = D.armatures.new('hq_rig'); A = D.objects.new('Armature', ar); bpy.context.scene.collection.objects.link(A); bpy.context.view_layer.objects.active = A; bpy.ops.object.mode_set(mode='EDIT'); q = ar.edit_bones; q.new('root').tail = (0, .5, 0)
    for i in B: e = q.new(name[i]); e.head = C[i]; e.tail = C[i]+[0, .5, 0]; e.parent = q['root']
    bpy.ops.object.mode_set(mode='OBJECT'); assert max(np.abs(np.array(b.matrix_local.to_3x3())-np.eye(3)).max() for b in ar.bones) < 1e-5
    o, own = solid_of('hq_collapse', R); own = lead[own]
    for i in [-1]+B: o.vertex_groups.new(name=name.get(i, 'root')).add(np.flatnonzero(own == i).tolist(), 1., 'REPLACE')
    o.parent = A; o.modifiers.new('rig', 'ARMATURE').object = A; act(A, 'collapse', {p % name[i]: y for i in B for p, y in (('pose.bones["%s"].location', P[:, i]-C[i]), ('pose.bones["%s"].rotation_quaternion', quats(T[:, i])))}); m = K//3; show = B[::max(1, len(B)//12)]; bpy.context.scene.frame_set(0)
    E.export('headquarters_collapse', [A], True, dict(**GROUND, bones=len(ar.bones), clips={'collapse': dict(seconds=round((K-1)/E.FPS, 3), loop=False, metres=0., marks={'bomb goes through the roof': round(-.0885-T0, 3), 'blast': -T0, 'most pieces lie still': 8., 'all lie still': round(T1-T0, 2)}, props='none', test=[m, {name[i]: P[m, i].round(3).tolist() for i in show}])}, note='stands exactly where headquarters stands: show it instead of that model when the bomb goes through the roof; every bone carries up to five pieces of one wall. The ground is flat, at height 0; pieces fly up to 190 m')); D.objects.remove(o); D.objects.remove(A)
    e = lambda Z, i: C[lead[i]] if lead[i] >= 0 else np.zeros(3); far = lambda i: lead[i] >= 0 and np.hypot(*P[-1, lead[i], :2]) > NEAR; L = [solid_of(k, [q for q in R if far(q[3]) == f], lambda Z, i: Z if lead[i] < 0 else P[-1, lead[i]]+(Z-C[lead[i]])@T[-1, lead[i]].T)[0] for k, f in (('hq_ruin', False), ('hq_ruin_far', True))]; E.export('headquarters_ruin', L, more=dict(**GROUND, switch={'hq_ruin_far': 'pieces that lie more than %d m from the middle: hide them where houses or hills are in their place' % NEAR}, note='last picture of the clip collapse as a fixed model')); tr = {}; [tr.__setitem__(m, tr.get(m, 0)+len(p)-2) for p, m, _, _ in R]; print('HQ %d pieces on %d bones, %d pictures; triangles' % (n, len(B), K), tr, flush=True)
# ------------------------------------------------------------------ what stands where
class Stand:
    """yard.build gets this instead of an object: it only remembers what was put where"""
    def __init__(s, name, kind, opt): s.name, s.kind, s.opt, s.location, s.rotation_euler = name, kind, opt, V((0, 0, 0)), (0, 0, 0); Stand.all.append(s)
    def copy(s): return Stand(s.name, s.kind, s.opt)
def plan():
    """base_layout.json: every place of the film's base with the model that belongs there"""
    import json, yard, men, mission as M; from types import SimpleNamespace as N
    paints(); Stand.all = []; O = V((yard.TX, 0, yard.TZ)); no = lambda *a, **k: None
    def put(name, f, x, y, rz=0., up=.08, rig=False, **k): o = Stand(name, f.__name__.strip('_') if f.__name__ != '<lambda>' else name, k); o.location, o.rotation_euler = O+V((x, y, up)), (0, 0, math.radians(rz)); return {None: o}
    def twin(name, d, x, y, rz=0., z=.08): return put(name, N(__name__=d[None].kind), x, y, rz, z, **d[None].opt)[None]
    old = {(m, k): getattr(m, k) for m, k in ((yard, 'put'), (yard, 'twin'), (yard, 'put_rig'), (yard, 'slab_'), (yard, 'bpy'), (base, 'slab'), (base, 'Wreck'), (base, 'materials_'), (T, "join"))}
    yard.put, yard.twin, yard.put_rig, yard.slab_, base.slab, base.Wreck, base.materials_, T.join = put, twin, lambda n, d, x, y, rz, z: {None: twin(n, d, x, y, rz, z)}, no, no, no, no, lambda d: d
    yard.bpy = N(context=N(scene=N(collection=N(objects=N(link=no)))), data=D); yard.build(X.K.tank, X.K.flak, X.K.jeep); [setattr(m, k, f) for (m, k), f in old.items()]
    one = lambda f, r=None, **k: lambda o: dict(file=f, model=r or f, **k); gear = lambda r: one('base_gear', r); house = lambda r: one('base_buildings', r); hide = ['lorry_canvas']
    WHAT = dict(barrack=lambda o: dict(file='base_buildings', model='barrack' if o.opt['l'] > 25 else 'barrack_small', film_size=[o.opt['l'], o.opt['w']]), hall=lambda o: dict(file='base_buildings', model='hall', film_size=[o.opt['l'], o.opt['w']]), pumphouse=house('pumphouse'), launcher=one('launcher'), loader=one('loader'), radar=one('radar'), cabin=one('command_post', 'cabin'), genset=one('command_post', 'genset'), net=gear('net'), wires=gear('cables'),
        ringwall=gear('gun_ring'), flak=one('flak'), crates=lambda o: dict(file='base_gear', model='crates_big' if o.opt.get('n', 8) > 8 else 'crates'), fence=gear('fence'), razor=gear('razor_wire'), tower=house('tower'), guardhouse=house('guardhouse'), barrier=gear('barrier'), gatepost=lambda o: dict(file='base_gear', model='gate_left' if o.opt['side'] > 0 else 'gate_right'), jersey=gear('jersey'), sign=gear('stop_sign'), board=lambda o: dict(file='base_gear', model='area_sign' if o.opt.get('cell') == 'area' else 'board'),
        flagpole=gear('flagpole'), flood=gear('flood_light'), fueltank=house('fuel_tank'), lying=house('depot_tank'), lorry=lambda o: dict(file='lorry', model='fuel_lorry') if o.opt.get('load') == 'tank' else dict(file='lorry', model='lorry', **({'hide': hide} if o.opt.get('load') == 'open' else {})), shelter=house('shelter'), tank=one('tank'), jeep=one('jeep'), container=lambda o: dict(file='base_gear', model='container_red' if o.opt['mat'] == 'a_red' else 'container'),
        bunker=house('bunker'), watertower=house('water_tower'), mast=house('mast'), Radio=house('radar_tower'), Nest=gear('nest'), Baskets=gear('baskets'), barrels=gear('barrels'), pile=gear('pile'))
    skip = {'fuellid', 'dish', 'dirt', 'bund', 'poles'}; L = [dict(file='headquarters', model='headquarters', at=[0, 0, 0], turn=0)]; add = lambda d, x, y, z, a: L.append(dict(**d, at=[round(x, 2), round(y, 2), round(z, 2)], turn=round((a+180) % 360-180, 1)))
    for o in Stand.all: o.kind in skip or add(WHAT[o.kind](o), *(V(o.location)-O), math.degrees(o.rotation_euler[2]))
    for x0, y0, x1, y1 in ((42, 49.8, 100, 49.8), (42, 108.2, 100, 108.2), (42, 79, 100, 79), (41.8, 50, 41.8, 108), (100.2, 50, 100.2, 108), (71, 50, 71, 108)):          # walls round the fuel tanks
        for k in range(10): f = (k+.5)/10; add(gear('basin_wall_sign' if y0 == 49.8 and k % 2 == 0 else 'basin_wall')(0), x0+(x1-x0)*f, y0+(y1-y0)*f, .05, 90. if x0 == x1 else 0.)
    for x in (68.3, 70.1): add(gear('basin_pipe')(0), x, 49.8, .05, 0.)
    P = [(-215+40*k, -115.5) for k in range(9)]; [add(gear('power_pole')(0), x, y, 0., 0.) for x, y in P[:-1]]; add(gear('power_pole_box')(0), *P[-1], 0., 0.); clip = dict(guard='stand', ready='ready', kneel='kneel', aim='aim_sky', shout='shout', radio='radio', peek='peek', cover='cover'); kit = dict(rifle='rifleman', radio='signaller', gunner='gunner', officer='officer', tanker='tanker'); F = []
    for name, k, seed, d, way in men.people(4.6, 6.2)+men.people(20.4, 24.2):
        w = way[0] if name[:5] in ('tower', 'gate0', 'gate1') else way[-1]; h = [q for q in w[1:] if not isinstance(q, dict)]; i = next(j for j, q in enumerate(h) if isinstance(q, str)); x, y = h[:2]; z = h[2] if i == 3 else .08; a = h[i+1] if len(h) > i+1 and h[i+1] is not None else 0.
        if h[i] in clip and not any(q['name'] == name for q in F): F.append(dict(name=name, kit=kit[k], clip=clip[h[i]], at=[round(float(x), 2), round(float(y), 2), round(float(z), 2)], turn=round((math.degrees(a)+180) % 360-180, 1)))
    for i, (x, y) in enumerate(yard.FLAK):          # both gunners on every anti-aircraft gun: roots seen from the gun
        a = math.radians((200, 250, 180)[i]); [F.append(dict(name='gunner%d%s' % (i, s), kit='gunner', clip='gunner_'+s, at=[round(x+math.cos(a)*-.52-math.sin(a)*q, 2), round(y+math.sin(a)*-.52+math.cos(a)*q, 2), round(.60+.42-X.SIT, 3)], turn=round((math.degrees(a)+180) % 360-180, 1))) for s, q in (('left', .8), ('right', -.8))]
    KIND = dict(b_road='asphalt', c_slab='concrete'); C_ = {}; [C_.__setitem__(q['model'], C_.get(q['model'], 0)+1) for q in L]
    J = dict(units='metres and degrees; x to the east (from the main gate to the ammunition area), y to the north, z up; the middle of the headquarters is 0, 0, 0; turn = anticlockwise seen from above. In a glTF scene that is x, z, -y', note='the island itself, its roads and earth walls are not models: they are described here as simple shapes. film_size = length and width of the house in the film where the model has another size', count=C_, things=L, soldiers=F,
             roads=[dict(name=n, at=[x, y], length=l, width=w, turn=a, surface=KIND.get(m, 'beaten earth')) for n, x, y, l, w, a, m in yard.ROADS], earth_walls=[dict(line=[[round(float(x), 1), round(float(y), 1)] for x, y in P_], height=h) for P_, h in yard.WALLS])
    t = json.dumps(J, indent=1); t = __import__('re').sub(r'\[\s+([-\d.]+),\s+([-\d.]+)(?:,\s+([-\d.]+))?\s+\]', lambda m: '['+', '.join(q for q in m.groups() if q)+']', t); open(E.OUT+'/base_layout.json', 'w').write(t); assert all(o.kind in skip or o.kind in WHAT for o in Stand.all); print('PLAN %d things of %d kinds, %d soldiers, %d roads' % (len(L), len(C_), len(F), len(J['roads'])), C_, flush=True)
def count():
    from collections import Counter
    paints()
    for S in (HOUSES, GEAR):
        for k, (px, items) in S.items():
            for n, f in items.items(): g = built(f); t = np.array([len(q)-2 for q in g.f]); m = np.array([x[-1] == '#' for x in g.m]); print('COUNT %-10s %-16s %6d triangles %6d pressed  parts %s' % (k, n, t[~m].sum(), t[m].sum(), {p: int(sum(a for a, b, c in zip(t, g.p, m) if b == p and not c)) for p in g.piv}), flush=True)
ONLY = [k for k in os.environ.get('ONLY', '').split(',') if k]
STAGE = dict(count=count, marks=marks, plan=plan, buildings=lambda: export('base_buildings', HOUSES, ONLY), gear=lambda: export('base_gear', GEAR, ONLY), hq=hq)
if __name__ == '__main__':
    lighter()
    for s in sys.argv[sys.argv.index('--')+1:]: t = time.time(); STAGE[s](); print('STAGE %s done in %.0fs' % (s, time.time()-t), flush=True)
