"""Buildings and defences of the island base (gate, towers, fence, bunkers, shelters, nets, masts, signs, clutter). Metres, ground z = 0; every function takes a meshkit.Geo.
Outside of a front is -y unless said otherwise."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, random, numpy as np
from mathutils import Matrix, Vector
import army_kit as A, army_truck as T
from army_kit import bx, slant, bolts, ring_, hose, louvre, door, handle, headlamp, mark, sandbags, TAU
from army_truck import crate, jerrycan
from materials import new, flat
from meshkit import Geo
V = Vector; UPV = (0, 0, 1); FR = (1, 0, 0)
def paints():
    """concrete, corrugated tin, chain link, camouflage net, wire baskets"""
    A.paints(); T.window()
    if 'c_wall' in bpy.data.materials: return
    def conc(name, c, form=0., rough=.88):
        m, n = new(name); P = n.pos(); q = n('ShaderNodeSeparateXYZ', P).node.outputs; big, mid, fine = n.noise(.35, P, 6., .65), n.noise(2.6, P, 6., .68), n.noise(38., P, 3., .7); run = n.ss(n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], 3.2), n.mul(q[1], 3.2), n.mul(q[2], .22)), 6., .68), .50, .70); k = n.lerp(big, .72, 1.22); C = n.mix(1., c, n('ShaderNodeCombineColor', k, k, k), 'MULTIPLY'); C = n.mix(n.mul(run, .50), C, (.085, .075, .060)); C = n.mix(n.mul(n.ss(n.add(q[2], n.f('MULTIPLY_ADD', mid, .9, -.45)), .75, .02), .72), C, (.19, .148, .10)); H = n.add(n.mul(fine, .35), n.mul(mid, .55))
        pit = n.ss(n.noise(9., P, 3., .75), .70, .74); C = n.mix(n.mul(pit, .55), C, (.09, .085, .075)); H = n.add(H, n.mul(pit, -.8))
        if form: j = n.ss(n.f('ABSOLUTE', n.f('SUBTRACT', n.f('FRACT', n.mul(q[2], 1/form)), .5)), .485, .498); C = n.mix(n.mul(j, .35), C, (.09, .085, .075)); H = n.add(H, n.mul(j, -.7))
        ck = n('ShaderNodeTexVoronoi', n('ShaderNodeVectorMath', P, n.v('SCALE', n('ShaderNodeTexNoise', P, Scale=1.3, Detail=5., out=1), None)), Scale=.30, feature='DISTANCE_TO_EDGE'); cr = n.mul(n.ss(ck, .006, .0), n.ss(big, .46, .56)); C = n.mix(n.mul(cr, .8), C, (.045, .04, .035)); return n.end(n.bsdf(Base_Color=C, Roughness=rough, Normal=n('ShaderNodeBump', .55, .008, Height=H)))
    conc('c_wall', (.40, .385, .345), .62); conc('c_dark', (.23, .225, .205), .5); conc('c_floor', (.33, .315, .285)); conc('c_white', (.52, .505, .455)); conc('c_green', (.135, .150, .095), .62)
    m, n = new('c_tin'); P = n.pos(); q = n('ShaderNodeSeparateXYZ', P).node.outputs; a = n.noise(.8, P, 7., .7); run = n.ss(n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], 4.), n.mul(q[1], .35), n.mul(q[2], .35)), 6., .7), .48, .66); r = n.ss(n.add(n.mul(a, .6), n.mul(run, .30)), .46, .60); C = n.mix(r, n.mix(a, (.20, .215, .195), (.34, .345, .32)), n.mix(n.noise(7., P, 5., .7), (.10, .035, .014), (.24, .105, .042))); n.end(n.bsdf(Base_Color=C, Roughness=n.lerp(r, .42, .92), Metallic=n.lerp(r, .75, .0), Normal=n('ShaderNodeBump', .4, .004, Height=n.add(a, r))))
    m, n = new('c_link'); uv = n('ShaderNodeSeparateXYZ', n('ShaderNodeUVMap')).node.outputs; w = lambda s: n.f('ABSOLUTE', n.f('SUBTRACT', n.f('FRACT', n.mul(n.add(uv[0], n.mul(uv[1], s)), 1/.085)), .5)); l = n.f('MAXIMUM', n.ss(w(1.), .055, .035), n.ss(w(-1.), .055, .035)); d = n('ShaderNodeCameraData', out=2); al = n.mix_f(n.ss(d, 9., 26.), l, .17) if hasattr(n, 'mix_f') else n.add(n.mul(l, n.ss(d, 26., 9.)), n.mul(.17, n.ss(d, 9., 26.))); n.end(n('ShaderNodeMixShader', al, n('ShaderNodeBsdfTransparent'), n.bsdf(Base_Color=(.36, .355, .34), Metallic=.7, Roughness=.45)))
    m, n = new('c_net'); P = n.pos(); a, b = n('ShaderNodeTexVoronoi', P, Scale=9., out=0), n.noise(.8, P, 3., .5); lf = n('ShaderNodeTexVoronoi', n('ShaderNodeVectorMath', P, n.v('SCALE', n('ShaderNodeTexNoise', P, Scale=14., Detail=2., out=1), None)), Scale=7.5); hue = n('ShaderNodeSeparateXYZ', n('ShaderNodeTexVoronoi', P, Scale=7.5, out=1)).node.outputs[0]; C = n.mix(n.ss(b, .45, .56), n.mix(hue, (.040, .056, .022), (.105, .125, .052)), n.mix(hue, (.085, .058, .030), (.200, .155, .085))); al = n.ss(lf, .60, .54); n.end(n('ShaderNodeMixShader', al, n('ShaderNodeBsdfTransparent'), n('ShaderNodeAddShader', n.bsdf(Base_Color=C, Roughness=.9), n('ShaderNodeBsdfTranslucent', n.mix(.5, C, (0, 0, 0)))) if False else n.bsdf(Base_Color=C, Roughness=.9)))
    m, n = new('c_basket'); P = n.pos(); q = n('ShaderNodeSeparateXYZ', P).node.outputs; w = lambda k: n.ss(n.f('ABSOLUTE', n.f('SUBTRACT', n.f('FRACT', n.mul(q[k], 1/.076)), .5)), .035, .020); l = n.f('MAXIMUM', w(2), n.f('MAXIMUM', w(0), n.mul(w(1), 0.))); a = n.noise(1.4, P, 7., .7); C = n.mix(a, (.155, .120, .080), (.335, .270, .185)); C = n.mix(n.mul(l, .75), C, (.17, .165, .155)); n.end(n.bsdf(Base_Color=C, Roughness=.95, Normal=n('ShaderNodeBump', .7, .012, Height=n.add(n.mul(a, 2.5), n.mul(l, .8)))))
    m, n = new('c_earth'); P = n.pos(); a, b = n.noise(.9, P, 8., .68), n.noise(7., P, 6., .72); n.end(n.bsdf(Base_Color=n.mix(a, (.135, .095, .058), (.33, .25, .165)), Roughness=.97, Normal=n('ShaderNodeBump', .8, .05, Height=n.add(a, n.mul(b, .4)))))
    flat('c_lampglass', (.75, .75, .70), .12); m, n = new('c_red'); n.end(n('ShaderNodeEmission', (1., .05, .02), 30.)); m, n = new('c_lit'); n.end(n('ShaderNodeEmission', (1., .72, .38), 2.2))
def sheet(g, l, w, h0, h1, mat='c_tin', wave=.18, amp=.018, at=(0, 0, 0)):
    """corrugated sheet roof falling along y"""
    n = max(8, int(l/wave*6)); x = np.linspace(-l/2, l/2, n+1)
    with g.at(at): g.grid([[(a, y, h0+(h1-h0)*(y+w/2)/w+amp*math.sin(a/wave*TAU)+d) for y in (-w/2, 0, w/2)] for a in x for d in (0,)], mat, flip=True)
def truss(g, a, b, h=.7, n=8, r=.035, mat='a_steel'):
    a, b = V(a), V(b); g.cyl(a, b, r*1.3, n=8, mat=mat); m = a.lerp(b, .5)+V((0, 0, h)); g.cyl(a, m, r*1.3, n=8, mat=mat); g.cyl(m, b, r*1.3, n=8, mat=mat)
    for i in range(1, n): p = a.lerp(b, i/n); t = 1-abs(2*i/n-1); q = p+V((0, 0, h*t)); g.cyl(p, q, r*.7, n=6, mat=mat); p2 = a.lerp(b, (i+(1 if i < n/2 else -1))/n); g.cyl(q, p2, r*.7, n=6, mat=mat)
def window_(g, x, z, w, h, frame='c_white', bars=False):
    """window in a wall whose outside is y = 0 (looking -y)"""
    [bx(g, *q, frame, .006) for q in ((x-w/2-.06, x-w/2, .05, .14, z-h/2, z+h/2), (x+w/2, x+w/2+.06, .05, .14, z-h/2, z+h/2), (x-w/2-.06, x+w/2+.06, .05, .14, z+h/2, z+h/2+.06), (x-.025, x+.025, .06, .12, z-h/2, z+h/2), (x-w/2, x+w/2, .06, .12, z+h*.16, z+h*.16+.045))]; bx(g, x-w/2-.10, x+w/2+.10, -.06, .12, z-h/2-.07, z-h/2, 'c_wall', .01); g.add([(x-w/2, .10, z-h/2), (x+w/2, .10, z-h/2), (x+w/2, .10, z+h/2), (x-w/2, .10, z+h/2)], [(0, 1, 2, 3)], 'a_window')
    if bars: [g.cyl((x+w*(k/5-.5), -.02, z-h/2), (x+w*(k/5-.5), -.02, z+h/2), .010, n=6, mat='a_dark') for k in range(1, 5)]
def tower(g, h=7.2, seed=1):
    """steel guard tower: braced legs, ladder, boarded cabin with sandbags, tin roof, searchlight, machine gun"""
    r = random.Random(seed); b, t = 1.9, 1.35; L = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]; P = lambda sx, sy, k: V((sx*(b+(t-b)*k), sy*(b+(t-b)*k), h*k)); [g.cyl(P(*s, 0), P(*s, 1), .075, n=10, mat='a_steel') for s in L]; [bx(g, s[0]*b-.35, s[0]*b+.35, s[1]*b-.35, s[1]*b+.35, -.3, .18, 'c_floor') for s in L]
    for k in range(4):
        a, c = k/4, (k+1)/4
        for p, q in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): g.cyl(P(*p, a), P(*q, c), .030, n=6, mat='a_steel'); g.cyl(P(*q, a), P(*p, c), .030, n=6, mat='a_steel'); g.cyl(P(*p, c), P(*q, c), .040, n=8, mat='a_steel')
    w = 1.75; bx(g, -w-.45, w+.45, -w-.45, w+.45, h, h+.12, 'a_dark'); [bx(g, -w-.4+.30*k, -w-.12+.30*k, -w-.4, w+.4, h+.12, h+.16, 'a_wood', .006) for k in range(15)]; g.rail([(-w-.42, -w-.42, h+.12), (w+.42, -w-.42, h+.12), (w+.42, w+.42, h+.12), (-w-.42, w+.42, h+.12)], 1.05, 1.3, 'a_steel', 2, .018, True); g.ladder((-b-.35, .0, .1), (-t-.75, 0, h+.12), .42, 'a_steel', (-1, 0, 0)); [g.tube([(-t-.75-.62*math.sin(a)*(1 if True else 0)-.0, .36*math.cos(a), z) for a in np.linspace(0, math.pi, 9)], .012, 5, 'a_steel') for z in np.arange(2.4, h, .8)]
    z = h+.16
    for q in range(4):
        with g.at((0, 0, 0), rz=q*math.pi/2): [bx(g, -w, w, -w-.04, -w, z+.02+.19*k, z+.19+.19*k, 'a_wood' if r.random() < .8 else 'c_tin', .006) for k in range(5)]; g.cyl((-w, -w, z), (-w, -w, z+2.35), .055, n=8, mat='a_wood')
    for q in range(4):
        with g.at((0, 0, z+.16), rz=q*math.pi/2): sandbags(g, [(-w+.1, -w-.20), (w-.1, -w-.20)], 5, seed=seed+q)
    [g.cyl((-w-.3, y, z+2.30+.12*(y > 0)), (w+.3, y, z+2.30+.12*(y > 0)), .05, n=8, mat='a_wood') for y in (-w-.05, w+.05)]; sheet(g, 2*w+1.2, 2*w+1.3, z+2.40, z+2.62); [g.cyl((x, -w-.6, z+2.36), (x, w+.6, z+2.58), .045, n=8, mat='a_wood') for x in (-1.6, 0, 1.6)]
    with g.at((w+.15, -w-.15, z+1.25), rz=-.7): g.cyl((0, 0, -.35), (0, 0, .1), .04, n=8, mat='a_dark'); headlamp(g, (.10, 0, .32), .26, (1, 0, -.18), False, 'a_dark'); [g.cyl((-.05, s*.30, .05), (.05, s*.30, .45), .015, n=6, mat='a_dark') for s in (-1, 1)]
    with g.at((-.2, -w-.12, z+1.18), rz=-math.pi/2): g.cyl((-.35, 0, .12), (.35, 0, .12), .035, n=10, mat='a_dark'); g.cyl((.35, 0, .12), (1.05, 0, .12), .016, n=8, mat='a_dark'); bx(g, -.15, .22, -.05, .05, .06, .20, 'a_dark'); bx(g, .0, .2, .06, .22, -.02, .16, 'a_green'); g.cyl((0, 0, -.2), (0, 0, .08), .025, n=8, mat='a_dark')
    mark(g, 'area', (0, -b+.0, 2.2), FR, UPV, 1.1); g.tube([(w-.1, w-.1, z+2.5), (w-.1, w-.1, z+5.6)], .012, 6, 'a_dark')
def guardhouse(g):
    """gate house: windows all round, desk lamp, door, roof with aerial, lamp, sandbags"""
    l, w, h = 2.2, 1.6, 2.7; bx(g, -l-.3, l+.3, -w-.3, w+.3, -.2, .16, 'c_floor')
    for q, (a, b, H) in enumerate(((l, w, [(-1.6, -.2, 1.1, 2.15), (.1, 1.6, 1.1, 2.15)]), (w, l, [(-1.1, 1.1, 1.1, 2.15)]), (l, w, [(-1.7, -.9, .16, 2.2), (-.5, 1.5, 1.1, 2.15)]), (w, l, [(-1.1, 1.1, 1.1, 2.15)]))):
        with g.at((0, 0, 0), rz=q*math.pi/2):
            with g.at((0, -b, 0)): g.wall(-a, a, .16, h, H, 'c_white', .14); [window_(g, (x0+x1)/2, (z0+z1)/2, x1-x0-.04, z1-z0-.04) if z0 > .5 else door(g, ((x0+x1)/2, .06, (z0+z1)/2), FR, UPV, x1-x0-.03, z1-z0-.03, 'a_green', 1, 3) for x0, x1, z0, z1 in H]; bx(g, -a, a, -.02, .0, .16, .75, 'c_green', .006)
    bx(g, -l-.55, l+.55, -w-.55, w+.55, h, h+.16, 'c_wall', .02); bx(g, -1.0, .2, -.5, .3, h+.16, h+.75, 'a_white', .03); louvre(g, (-.4, -.5, h+.46), FR, UPV, .9, .4, 7, 'a_white'); g.tube([(1.6, .9, h+.16), (1.6, .9, h+3.4)], .014, 6, 'a_dark'); [headlamp(g, (x, -w-.50, h-.06), .09, (0, -1, -.8), False) for x in (-1.5, 1.5)]; bx(g, -.3, 1.9, -1.2, -.6, .9, .95, 'a_wood'); mark(g, 'badge', (-1.9, -w-.024, 1.5), FR, UPV, .42); mark(g, 'stop', (1.9, -w-.024, 1.55), FR, UPV, .40); bx(g, -.2, .2, -.05, .05, h-.03, h-.005, 'c_lit')
def barrier(g, l=7.5):
    """boom gate; part 'arm' (y) rises around the post"""
    bx(g, -.35, .35, -.30, .30, 0, 1.05, 'a_yellow', .03); door(g, (0, -.30, .55), FR, UPV, .5, .75, 'a_yellow', 1, 2); bx(g, -.6, .6, -.55, .55, -.2, .05, 'c_floor')
    with g.part('arm', (0, .42, 1.0), (0, 1, 0)):
        g.cyl((0, .30, 1.0), (0, .50, 1.0), .07, n=14, mat='a_steel'); bx(g, -.9, .2, .36, .48, .90, 1.10, 'a_dark'); bx(g, -1.0, -.6, .28, .56, .80, 1.20, 'a_dark', .03)
        for k in range(int(l/.75)): bx(g, .2+.75*k, .2+.75*(k+1), .39, .45, .95, 1.05, 'a_red' if k % 2 else 'a_white', .004)
        mark(g, 'stop', (l*.55, .385, 1.0), FR, UPV, .55)
def gatepost(g, side=1):
    """concrete pillar with rolled-back lattice gate"""
    bx(g, -.45, .45, -.45, .45, -.2, 3.4, 'c_wall', .04); bx(g, -.55, .55, -.55, .55, 3.4, 3.55, 'c_wall', .03); headlamp(g, (0, 0, 3.75), .10, (0, -1, -.5), False); mark(g, 'haz', (0, -.452, .55), FR, UPV, .85, .30); mark(g, 'area', (0, -.452, 2.2), FR, UPV, .84); s = side
    with g.at((s*.55, .25, 0)):
        [g.cyl((0 if s > 0 else -6.2, 0, z), (6.2 if s > 0 else 0, 0, z), .04, n=8, mat='a_green') for z in (.15, 1.2, 2.4)]; [g.cyl((s*x, 0, .15), (s*x, 0, 2.62), .017, n=6, mat='a_green') for x in np.arange(0, 6.25, .14)]; g.cyl((s*.1, 0, .15), (s*6.1, 0, 2.4), .03, n=6, mat='a_green'); [g.cyl((s*x, -.05, .08), (s*x, .05, .08), .08, n=14, mat='a_steel') for x in (.6, 5.6)]
def jersey(g, l=3., mat='c_wall', stripes=True):
    """concrete safety barrier"""
    P = [(-.32, 0), (-.32, .08), (-.17, .33), (-.10, .82), (.10, .82), (.17, .33), (.32, .08), (.32, 0)]; g.loft([[(x, y*k, z*k2) for y, z in P] for x, k, k2 in ((-l/2, .96, .99), (-l/2+.04, 1, 1), (l/2-.04, 1, 1), (l/2, .96, .99))], mat); [g.tube([(x+.05*math.cos(t), 0, .82+.07*math.sin(t)) for t in np.linspace(0, math.pi, 7)], .012, 6, 'a_steel') for x in (-l*.3, l*.3)]
    if stripes: [mark(g, 'haz', (0, s*.150, .60), (-s, 0, 0), (0, -s*.14, 1), l*.8, .24) for s in (-1, 1)]
def basket(g, P, rows=2, seed=1):
    """wire baskets filled with earth, in a row along P"""
    r = random.Random(seed); P = [V((*p, 0)) for p in P]
    for a, b in zip(P, P[1:]):
        n = max(1, round((b-a).length/1.07)); d = (b-a).normalized(); rz = math.atan2(d.y, d.x)
        for z in range(rows):
            for k in range(n):
                with g.at(a+d*(k+.5)*(b-a).length/n+V((0, 0, z*1.05)), rz=rz+r.uniform(-.01, .01)): e = .53; bul = lambda u, v: .095*(1-u*u)*(1-v*v)*r.uniform(.6, 1.3); [g.grid([[tuple(V(o)+V(q)*u*e+V((0, 0, (v+1)*.525))+V(m)*bul(u, v)) for u in np.linspace(-1, 1, 5)] for v in np.linspace(-1, 1, 5)], 'c_basket', flip=f) for o, q, m, f in (((0, -e, 0), (1, 0, 0), (0, -1, 0), False), ((0, e, 0), (-1, 0, 0), (0, 1, 0), False), ((e, 0, 0), (0, 1, 0), (1, 0, 0), False), ((-e, 0, 0), (0, -1, 0), (-1, 0, 0), False))]; z == rows-1 and g.grid([[(u*e, v*e, 1.03+.10*(1-u*u)*(1-v*v)+r.uniform(-.02, .02)) for v in np.linspace(-1, 1, 5)] for u in np.linspace(-1, 1, 5)], 'c_earth', flip=True)
def razor(g, l=5., R_=.42, pitch=.19, off=0.):
    """length of coiled razor wire along x with its blades, axis at z = R_"""
    n = int(l/pitch); N = 20; g.tube([(-l/2+l*i/(n*N), R_*math.cos(TAU*i/N+off)*(1+.04*math.sin(i*.7)), R_+R_*math.sin(TAU*i/N+off)*(1+.05*math.sin(i*.31))) for i in range(n*N+1)], .0045, 3, 'a_steel', False)
    for i in range(0, n*N, 2): a = TAU*i/N+off; p = V((-l/2+l*i/(n*N), R_*math.cos(a), R_+R_*math.sin(a))); o = V((0, math.cos(a), math.sin(a))); t = V((.03, -math.sin(a), math.cos(a))); g.add([tuple(p+t*.028+o*.013), tuple(p-t*.028-o*.013), tuple(p+t*.028-o*.013), tuple(p-t*.028+o*.013)], [(0, 1, 2), (0, 3, 1)], 'a_steel')
def fence(g, l=5.):
    """one bay of chain-link fence with posts, tension wires, outrigger"""
    g.cyl((-l/2, 0, -.3), (-l/2, 0, 2.5), .035, n=8, mat='a_steel'); g.cyl((-l/2, 0, 2.5), (-l/2, -.34, 2.86), .025, n=6, mat='a_steel'); [g.cyl((-l/2, 0, z), (l/2, 0, z), .005, n=4, mat='a_steel', cap=False) for z in (.05, 1.25, 2.46)]; [g.cyl((-l/2, -.34*k, 2.5+.36*k), (l/2, -.34*k, 2.5+.36*k), .004, n=4, mat='a_steel', cap=False) for k in (.33, .66, 1.)]; g.decal([(-l/2, 0, .03), (l/2, 0, .03), (l/2, 0, 2.48), (-l/2, 0, 2.48)], (0, 0, l, 2.45), 'c_link'); bx(g, -l/2-.14, -l/2+.14, -.14, .14, -.2, .06, 'c_floor', .02)
def net(g, l=9., w=7., h=3.4, seed=1, poles=((-1, -1), (0, -1), (1, -1), (-1, 1), (0, 1), (1, 1), (0, 0))):
    """camouflage net hung over poles, tied down with ropes"""
    r = random.Random(seed); ph = [r.uniform(0, 6) for _ in range(6)]; pz = {p: h*r.uniform(.92, 1.08)+(.5 if p == (0, 0) else 0) for p in poles}
    def z(x, y): d = sorted((math.hypot(x-px*l/2, y-py*w/2), pz[(px, py)]) for px, py in poles); near = max(k-.62*q**.85*(1-.12*math.sin(q)) for q, k in d); over = max(0, abs(x)-l/2, abs(y)-w/2); return max(.04, near-over*.9+.05*math.sin(x*2.3+ph[0])*math.sin(y*2.7+ph[1])+.03*math.sin(x*6+ph[2]+y*4))
    U, W_ = np.linspace(-l/2-1.9, l/2+1.9, 56), np.linspace(-w/2-1.9, w/2+1.9, 46); g.grid([[(x+.06*math.sin(y*3+ph[3]), y+.06*math.sin(x*3+ph[4]), z(x, y)) for y in W_] for x in U], 'c_net', flip=True)
    for p in poles: q = V((p[0]*l/2, p[1]*w/2, 0)); g.cyl(q, q+V((0, 0, pz[p]+.05)), .03, n=8, mat='a_steel'); g.cyl(q+V((0, 0, pz[p]+.02)), q+V((0, 0, pz[p]+.05)), .16, n=12, mat='a_wood'); d = V((p[0], p[1], 0)); d.length and [(g.tube([q+V((0, 0, pz[p])), q+d.normalized()*3.1+V((0, 0, .02))], .007, 5, 'a_rope'), g.cyl(q+d.normalized()*3.1+V((0, 0, -.2)), q+d.normalized()*3.16+V((0, 0, .22)), .018, n=6, mat='a_wood'))]
def shelter(g, bays=4, l=5.2, w=9.5, h=4.4):
    """open vehicle shelter: steel columns, trusses, tin roof, lamps"""
    L = bays*l; [bx(g, x-.3, x+.3, y-.3, y+.3, -.2, .22, 'c_floor') for x in np.linspace(-L/2, L/2, bays+1) for y in (-w/2, w/2)]
    for x in np.linspace(-L/2, L/2, bays+1): [(g.cyl((x, s*w/2, .2), (x, s*w/2, h), .10, n=10, mat='a_steel'), g.cyl((x, s*w/2, h-1.0), (x, s*(w/2-1.0), h), .05, n=8, mat='a_steel'), mark(g, 'haz', (x, s*w/2-.102, .9), FR, UPV, .14, 1.0)) for s in (-1, 1)]; truss(g, (x, -w/2-.6, h), (x, w/2+.6, h), 1.25, 10)
    for s in (-1, 1): [g.cyl((-L/2-.4, s*y, h+.10+1.25*(1-y/(w/2+.6))), (L/2+.4, s*y, h+.10+1.25*(1-y/(w/2+.6))), .045, n=6, mat='a_steel') for y in np.linspace(.3, w/2+.5, 5)]; n = int((L+1)/.18*5); X_ = np.linspace(-L/2-.5, L/2+.5, n+1); g.grid([[(x, s*y, h+.17+1.27*(1-y/(w/2+.7))+.017*math.sin(x/.18*TAU)) for y in (0, (w/2+.7)/2, w/2+.8)] for x in X_], 'c_tin', flip=s > 0); g.cyl((-L/2-.5, s*(w/2+.86), h+.06), (L/2+.5, s*(w/2+.86), h+.06), .07, n=8, mat='c_tin')
    for x in np.linspace(-L/2+l/2, L/2-l/2, bays): bx(g, x-.55, x+.55, -.08, .08, h-.10, h-.02, 'a_white'); bx(g, x-.5, x+.5, -.04, .04, h-.12, h-.10, 'c_lit')
def bunker(g, w=5.0, h=4.0, l=16.):
    """front of an earth-covered ammunition store: thick concrete face, wing walls, steel blast doors, vents, signs (earth itself is terrain)"""
    g.at; k = 1.9
    with g.at((0, 0, 0)): g.wall(-w/2-2.4, w/2+2.4, -.4, h+.6, [(-k, k, .0, 3.0)], 'c_wall', .75); bx(g, -w/2-2.6, w/2+2.6, -.12, .85, h+.6, h+.85, 'c_wall', .03)
    for s in (-1, 1):
        o = [(s*(w/2+2.4), 0), (s*(w/2+2.4)+s*.45, 0), (s*(w/2+4.4)+s*.45, -4.2), (s*(w/2+4.4), -4.2)]; o = o if s > 0 else o[::-1]; g.prism(o, -.4, h*.78, 'c_wall', poly1=o); door(g, (s*k/2, .22, 1.5), FR, UPV, k-.03, 2.94, 'a_green', -s, 4, 0, .10); [bx(g, s*k/2-.75, s*k/2+.75, .10, .16, z-.06, z+.06, 'a_dark') for z in (.6, 1.5, 2.4)]; mark(g, 'blast', (s*k/2, .085, 2.05), FR, UPV, .62); mark(g, 'warn', (s*(k+.9), -.003, 2.0), FR, UPV, .60)
    mark(g, 'area', (0, -.003, 3.75), FR, UPV, 1.7); headlamp(g, (0, -.22, 3.25), .13, (0, -1, -.6), True); bx(g, -w/2-2, w/2+2, -5.5, 0, -.3, .04, 'c_floor'); [(g.cyl((x, 6, h-.5), (x, 6, h+1.6), .22, n=16, mat='a_white'), g.lathe([(0, 0)], 3, 'a_white') if False else g.cyl((x, 6, h+1.6), (x, 6, h+1.85), .40, .10, n=18, mat='a_white')) for x in (-1.6, 1.6)]
def watertower(g, h=16.):
    P = [(3.1*math.cos(a), 3.1*math.sin(a)) for a in np.arange(6)*TAU/6]; [g.cyl((x, y, 0), (x*.72, y*.72, h), .16, .13, n=10, mat='a_steel') for x, y in P]; [bx(g, x-.5, x+.5, y-.5, y+.5, -.3, .3, 'c_floor') for x, y in P]
    for k in range(4):
        z0, z1 = h*k/4, h*(k+1)/4; s0, s1 = 1-.28*k/4, 1-.28*(k+1)/4
        for i in range(6): a, b = P[i], P[(i+1) % 6]; g.cyl((a[0]*s0, a[1]*s0, z0), (b[0]*s1, b[1]*s1, z1), .035, n=6, mat='a_steel'); g.cyl((b[0]*s0, b[1]*s0, z0), (a[0]*s1, a[1]*s1, z1), .035, n=6, mat='a_steel'); g.cyl((a[0]*s1, a[1]*s1, z1), (b[0]*s1, b[1]*s1, z1), .06, n=8, mat='a_steel')
    with g.at((0, 0, h)): g.lathe([(.5, -.9), (2.2, -.3), (3.1, .7), (3.25, 1.4), (3.25, 5.0), (2.9, 5.6), (1.4, 6.3), (.01, 6.5)], 56, 'a_white'); [g.lathe([(3.25, z), (3.30, z), (3.30, z+.08), (3.25, z+.08)], 56, 'a_steel', False, False) for z in (1.5, 2.6, 3.7, 4.8)]; Q = [(3.9*math.cos(a), 3.9*math.sin(a), .9) for a in np.arange(16)*TAU/16]; g.rail(Q, 1.05, 1.6, 'a_steel', 2, .02, True); g.lathe([(3.2, .86), (3.95, .86), (3.95, .92), (3.2, .92)], 48, 'a_dark', False, False); g.cyl((0, 0, -h), (0, 0, -.8), .22, n=14, mat='a_white')
    g.ladder((3.3, .3, .2), (2.9, .3, h+.9), .45, 'a_steel', (1, 0, 0)); mark(g, 'shock', (0, -3.27, h+3.2), FR, UPV, .1)
def mast(g, h=42., n=14):
    """guyed lattice mast with dishes, aerials, red lamps"""
    P = [(.55*math.cos(a), .55*math.sin(a)) for a in (0.3, 0.3+TAU/3, 0.3+2*TAU/3)]; [g.cyl((x, y, 0), (x, y, h), .035, n=6, mat='a_red' if False else 'a_steel') for x, y in P]
    for k in range(n*3): z0, z1 = h*k/(n*3), h*(k+1)/(n*3); m = 'a_red' if (k//6) % 2 == 0 else 'a_white'; [g.cyl((*P[i], z0 if k % 2 else z1), (*P[(i+1) % 3], z1 if k % 2 else z0), .018, n=5, mat=m) for i in range(3)]; [g.cyl((x, y, z0), (x, y, z1), .040, n=6, mat=m) for x, y in P]
    for a in np.arange(3)*TAU/3+.3:
        for z, r in ((h*.48, 14.), (h*.92, 21.)): g.tube([(.5*math.cos(a), .5*math.sin(a), z), (r*.5*math.cos(a), r*.5*math.sin(a), z*.5-.6), (r*math.cos(a), r*math.sin(a), .1)], .010, 4, 'a_steel')
    for z, a, r in ((h*.55, 2.6, .9), (h*.66, 4.0, .7), (h*.80, 3.0, .6)):
        d = V((math.cos(a), math.sin(a), 0)); p = V((0, 0, z))+d*.9; M = Matrix((d.cross(V(UPV)), V(UPV), d)).transposed().to_4x4(); M.translation = p
        with g.at(M=M): g.lathe([(.01, -.02), (r*.5, .05), (r, .22), (r, .26), (r*.5, .09), (.01, .03)], 28, 'a_white'); g.cyl((0, 0, .02), (0, 0, .42), .03, n=6, mat='a_dark')
        g.cyl((0, 0, z), p, .04, n=8, mat='a_steel')
    [g.cyl((s*.75, 0, z), (s*.75, 0, z+2.6), .025, n=6, mat='a_white') for s in (-1, 1) for z in (h*.70, h*.88)]; g.cyl((0, 0, h), (0, 0, h+3.2), .03, .012, n=6, mat='a_steel'); [g.ball((q[0]*.4, q[1]*.4, h*k+.2), .12, 8, 'c_red') for k in (.5, 1.) for q in P[:1]]; bx(g, -1.1, 1.1, -1.1, 1.1, -.2, .3, 'c_floor'); bx(g, 1.4, 3.2, -.8, .8, 0, 2.1, 'a_white', .03); door(g, (2.3, -.8, 1.0), FR, UPV, .9, 1.8, 'a_white', 1, 3, 4)
def flood(g, h=11.):
    g.cyl((0, 0, 0), (0, 0, h), .13, .07, n=12, mat='a_steel'); bx(g, -.45, .45, -.45, .45, -.2, .25, 'c_floor'); bx(g, -1.1, 1.1, -.05, .05, h-.1, h, 'a_steel'); [(bx(g, x-.24, x+.24, -.32, -.08, h-.02, h+.36, 'a_dark', .02), bx(g, x-.21, x+.21, -.335, -.315, h+.01, h+.33, 'c_lampglass', .004)) for x in (-.85, -.28, .28, .85)]; door(g, (0, -.13, 1.1), FR, UPV, .18, .5, 'a_steel', 1, 2)
def flag(t, w=3.0, h=1.9, seed=0., wind=1.):
    """(vertices, faces, uv) of a waving flag, pole edge at x = 0, top at z = 0"""
    n, m = 26, 14; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij'); p = 7.5*u-9.*t*wind+1.3*v+seed; a = .32*u**.8*(1-.3*v); y = a*np.sin(p)+.10*u*np.sin(2.3*p+1.); x = w*u*(1-.10*u*(np.cos(p)**2))-0.; z = -h*v-.35*u*u*(1.15-wind)-.06*u*np.sin(p*.7+2); V_ = np.stack([x, y, z], -1).reshape(-1, 3); F = [(i*m+j, (i+1)*m+j, (i+1)*m+j+1, i*m+j+1) for i in range(n-1) for j in range(m-1)]; return V_, F, np.stack([u, 1-v], -1).reshape(-1, 2)
def flagpole(g, h=12.): g.lathe([(.35, 0), (.35, .3), (.20, .36), (.075, .42), (.04, h), (.01, h)], 20, 'a_white'); g.ball((0, 0, h+.06), .09, 12, 'a_brass'); g.tube([(.07, 0, 1.2), (.06, 0, h-.05)], .006, 4, 'a_rope')
def board(g, cell='board', w=3.2, h=2.1, z=1.1): [g.cyl((x, .06, -.3), (x, .06, z+h+.15), .055, n=10, mat='a_steel') for x in (-w*.38, w*.38)]; bx(g, -w/2, w/2, -.03, .02, z, z+h, 'a_dark', .008); mark(g, cell, (0, -.032, z+h/2), FR, UPV, w-.08, h-.08)
def sign(g, cell='stop', s=.8): g.cyl((0, .04, -.3), (0, .04, 2.6), .035, n=8, mat='a_steel'); mark(g, cell, (0, -.004, 2.2), FR, UPV, s); mark(g, cell, (0, .0, 2.2), (-1, 0, 0), UPV, s)
def barrels(g, n=9, seed=1):
    r = random.Random(seed); P = []
    while len(P) < n:
        p = (r.uniform(-1.9, 1.9), r.uniform(-1.2, 1.2))
        if all(math.dist(p, q) > .62 for q in P): P.append(p)
    for i, (x, y) in enumerate(P):
        m = r.choice(('a_green', 'a_steel', 'a_red', 'a_green', 'a_dark')); lie = i == n-1
        with g.at((x, y, .30 if lie else 0), ry=math.pi/2 if lie else 0, rz=r.uniform(0, 6) if not lie else 0): g.lathe([(.27, .02), (.29, 0), (.29, .30), (.302, .31), (.302, .33), (.29, .34), (.29, .58), (.302, .59), (.302, .61), (.29, .62), (.29, .90), (.27, .885), (.01, .885)], 28, m); g.cyl((.17, 0, .885), (.17, 0, .915), .035, n=10, mat='a_steel'); g.cyl((-.19, 0, .885), (-.19, 0, .905), .02, n=8, mat='a_steel')
def crates(g, n=8, seed=1):
    r = random.Random(seed); k = 0; z = {}
    while k < n: i, j = r.randrange(3), r.randrange(2); h = r.choice((.45, .55)); q = z.get((i, j), 0.); (q < 1.4) and (crate(g, (1.35*i-1.35+r.uniform(-.05, .05), .95*j-.45, q), 1.15, .75, h, r.uniform(-.07, .07)), z.__setitem__((i, j), q+h+.03)); k += 1
def pile(g, seed=1):
    """old tyres, pallets, timber, jerrycans"""
    r = random.Random(seed)
    for k in range(4): 
        with g.at((-1.2+r.uniform(-.06, .06), .3+r.uniform(-.06, .06), .16+.33*k), rz=r.uniform(0, 6)): g.lathe([(.32, -.14), (.42, -.165), (.52, -.13), (.55, 0), (.52, .13), (.42, .165), (.32, .14)], 32, 'a_rubber', False, False)
    with g.at((-.2, -.5, .50), rx=1.25, rz=.4): g.lathe([(.32, -.14), (.42, -.165), (.52, -.13), (.55, 0), (.52, .13), (.42, .165), (.32, .14)], 32, 'a_rubber', False, False)
    for k in range(3):
        with g.at((1.1, .1, .15*k), rz=r.uniform(-.12, .12)): [bx(g, -.6, .6, -.5+.17*i, -.38+.17*i, .11, .135, 'a_wood', .004) for i in range(7)]; [bx(g, -.6, .6, y-.04, y+.04, 0, .11, 'a_wood', .004) for y in (-.45, 0, .45)]
    [jerrycan(g, (.75+.22*k, .1, .46), 1.57+r.uniform(-.2, .2)) for k in range(4)]; [bx(g, -1.9, 1.6, -1.35+.17*k, -1.2+.17*k, .05*(k % 2), .05*(k % 2)+.05, 'a_wood', .005) for k in range(4)]
def ringwall(g, r=4.6, a0=.5, a1=TAU-.5, rows=6, seed=1): sandbags(g, [(r*math.cos(a), r*math.sin(a)) for a in np.linspace(a0, a1, 26)], rows, seed=seed); sandbags(g, [((r+.32)*math.cos(a), (r+.32)*math.sin(a)) for a in np.linspace(a0, a1, 26)], rows-2, seed=seed+1)
def pumphouse(g):
    bx(g, -4.2, 4.2, -2.6, 2.6, -.2, .12, 'c_floor')
    for q, (a, b, H) in enumerate(((3.8, 2.2, [(-3.2, -2.0, .12, 2.3), (-1.2, .4, 1.3, 2.3), (1.2, 2.8, 1.3, 2.3)]), (2.2, 3.8, []), (3.8, 2.2, [(-2.4, -.8, 1.3, 2.3), (.8, 2.4, 1.3, 2.3)]), (2.2, 3.8, []))):
        with g.at((0, 0, 0), rz=q*math.pi/2):
            with g.at((0, -b, 0)): g.wall(-a, a, .12, 3.3, H, 'c_white', .2); [window_(g, (x0+x1)/2, (z0+z1)/2, x1-x0-.04, z1-z0-.04, bars=True) if z0 > .5 else door(g, ((x0+x1)/2, .08, (z0+z1)/2), FR, UPV, x1-x0-.03, z1-z0-.03, 'a_red', 1, 3, 5) for x0, x1, z0, z1 in H]
    bx(g, -4.1, 4.1, -2.5, 2.5, 3.3, 3.5, 'c_wall', .02); mark(g, 'fuel', (.0+2.0, -2.203, 2.75), FR, UPV, 1.3); mark(g, 'warn', (-.4, -2.203, .8), FR, UPV, .5)
    for k in range(4): x = -2.7+1.8*k; g.tube([(x, 2.2, 1.0), (x, 3.0, 1.0), (x, 3.0, .35), (x, 7.0, .35)], .11, 12, 'a_steel'); g.cyl((x, 2.55, 1.0), (x, 2.62, 1.0), .19, n=20, mat='a_steel'); g.cyl((x, 3.0, 1.0), (x, 3.0, 1.45), .05, n=8, mat='a_steel'); g.tube([(x+.22*math.cos(t), 3.0+.22*math.sin(t), 1.45) for t in np.linspace(0, TAU, 21)], .018, 6, 'a_red', False); [g.cyl((x, 3.0, 1.45), (x+.22*math.cos(t), 3.0+.22*math.sin(t), 1.45), .012, n=5, mat='a_red') for t in (0, 2.1, 4.2)]; bx(g, x-.16, x+.16, 4.9, 5.2, 0, .26, 'c_floor')
def cable(g, P, r=.022, mat='a_rubber', seed=1): q = random.Random(seed); g.tube([(x+q.uniform(-.12, .12), y+q.uniform(-.12, .12), r+(p[2] if len(p) > 2 else 0)) for p in P for x, y in [p[:2]]], r, 6, mat)
def stain(g, x, y, s, rz=0., cell='oil', z=.022): c, s_ = math.cos(rz), math.sin(rz); mark(g, cell, (x, y, z), (c, s_, 0), (-s_, c, 0), s)
# ------------------------------------------------------------------ houses and halls
def roofline(g, l, w, h, k, e=.55, mat='c_tin'):
    """gabled corrugated roof with boards, gutters, downpipes"""
    n = int(l/.19*5); X_ = np.linspace(-l/2-e, l/2+e, n+1)
    for s in (-1, 1): g.grid([[(x, s*y, h+k*(1-y/(w/2))+.02+.017*math.sin(x/.19*TAU)) for y in (0, w*.25, w/2+e)] for x in X_], mat, flip=s > 0); y = s*(w/2+e); z = h-k*e/(w/2); g.cyl((-l/2-e, y+s*.05, z-.03), (l/2+e, y+s*.05, z-.03), .075, n=10, mat='a_steel'); [g.tube([(x, y+s*.05, z-.05), (x, s*(w/2+.12), z-.55), (x, s*(w/2+.12), .15), (x, s*(w/2+.35), .06)], .045, 8, 'a_steel') for x in (-l/2+.4, l/2-.4)]
    bx(g, -l/2-e, l/2+e, -.14, .14, h+k+.02, h+k+.07, mat, .01); [g.add([(s*(l/2+e), -w/2-e, h-k*e/(w/2)-.16), (s*(l/2+e), 0, h+k-.14), (s*(l/2+e), w/2+e, h-k*e/(w/2)-.16), (s*(l/2+e), w/2+e, h-k*e/(w/2)), (s*(l/2+e), 0, h+k+.02), (s*(l/2+e), -w/2-e, h-k*e/(w/2))], [(0, 1, 4, 5), (1, 2, 3, 4)] if s > 0 else [(5, 4, 1, 0), (4, 3, 2, 1)], 'a_wood') for s in (-1, 1)]
def barrack(g, l=34., w=11., h=3.3, seed=1, wall='c_white'):
    """long hut: rows of windows with sills and shutters, doors with steps, tin roof, stove pipes, coolers, lamps, benches"""
    r = random.Random(seed); bx(g, -l/2-.5, l/2+.5, -w/2-.5, w/2+.5, -.3, .14, 'c_floor')
    for q, (a, b) in enumerate(((l/2, w/2), (w/2, l/2), (l/2, w/2), (w/2, l/2))):
        n = int(2*a/3.1); D_ = {n//4, n-1-n//4} if q % 2 == 0 else {n//2}; H = [(-a+2*a*(k+.5)/n+x0, -a+2*a*(k+.5)/n+x1, z0, z1) for k in range(n) for x0, x1, z0, z1 in [(-.55, .55, .14, 2.25) if k in D_ else (-.70, .70, 1.05, 2.25)]]
        with g.at((0, 0, 0), rz=q*math.pi/2):
            with g.at((0, -b, 0)):
                g.wall(-a, a, .14, h, H, wall, .22); bx(g, -a-.02, a+.02, -.035, .0, .14, .70, 'c_green', .008)
                for x0, x1, z0, z1 in H:
                    m = (x0+x1)/2
                    if z0 > .5: window_(g, m, (z0+z1)/2, x1-x0-.03, z1-z0-.03, bars=r.random() < .2); r.random() < .3 and [bx(g, *sorted((m+s*.74, m+s*1.36)), -.05, -.01, z0, z1, 'a_green', .008) for s in (-1, 1)]; r.random() < .22 and (bx(g, m-.42, m+.42, -.62, -.05, z0-.75, z0-.20, 'a_white', .02), louvre(g, (m, -.62, z0-.47), FR, UPV, .6, .36, 7, 'a_white'))
                    else: door(g, (m, .08, (z0+z1)/2), FR, UPV, x1-x0-.03, z1-z0-.03, 'a_green', 1, 3); bx(g, m-.9, m+.9, -1.1, -.0, -.2, .10, 'c_wall', .02); bx(g, m-1.0, m+1.0, -1.15, .02, 2.42, 2.50, 'c_tin'); headlamp(g, (m+.75, -.12, 2.32), .08, (0, -1, -.8), False)
    k = w*.24; [g.add([(s*l/2, -w/2, h), (s*l/2, w/2, h), (s*l/2, 0, h+k)], [(0, 1, 2) if s > 0 else (2, 1, 0)], wall) for s in (-1, 1)]; [louvre(g, (s*l/2, 0, h+k*.42), (0, s, 0), UPV, .8, .6, 7, 'a_white') for s in (-1, 1)]; roofline(g, l, w, h, k)
    for x in np.linspace(-l*.36, l*.36, 3): y = r.choice((-1, 1))*w*.2; g.cyl((x, y, h+k*.4), (x, y, h+k+1.0), .10, n=12, mat='a_steel'); g.cyl((x, y, h+k+1.1), (x, y, h+k+1.22), .20, .05, n=14, mat='a_steel')
    bx(g, -2, 2, -w/2-1.9, -w/2-1.5, .42, .47, 'a_wood'); [bx(g, x-.05, x+.05, -w/2-1.88, -w/2-1.52, 0, .42, 'a_wood') for x in (-1.7, 1.7)]
def container(g, mat='a_green'):
    """ten-foot-high steel sea container"""
    L, W, H = 3.03, 1.22, 2.59; bx(g, -L, L, -W, W, 0, .16, 'a_dark'); n = 72
    for s in (-1, 1): p = [(x, s*(W-.045*(1 if (i//3) % 2 else 0)-.005)) for i, x in enumerate(np.linspace(-L+.12, L-.12, n))]; g.grid([[(x, y, z) for z in (.16, H-.10)] for x, y in p], mat, flip=s < 0); bx(g, -L, L, *sorted((s*W, s*(W-.09))), H-.12, H, mat); bx(g, -L, L, *sorted((s*W, s*(W-.09))), 0, .17, mat); [bx(g, *sorted((e*L, e*(L-.16))), *sorted((s*W, s*(W-.16))), 0, H, mat) for e in (-1, 1)]; door(g, (L-.02, s*W/2, H/2), (0, 1, 0), UPV, W-.10, H-.30, mat, s, 4); [g.cyl((L+.05, s*W/2+d, .15), (L+.05, s*W/2+d, H-.1), .018, n=6, mat='a_steel') for d in (-.2, .2)]
    g.grid([[(x, y, H-.02-.03*(1 if (i//3) % 2 else 0)) for y in (-W+.05, W-.05)] for i, x in enumerate(np.linspace(-L+.1, L-.1, n))], mat, flip=False); bx(g, -L-.01, -L+.05, -W+.1, W-.1, .15, H-.1, mat); mark(g, 'plate', (L+.012, .85, 1.9), (0, 1, 0), UPV, .22); mark(g, 'n341', (-1.6, -W-.004, 2.1), FR, UPV, .8)
def hall(g, l=44., w=24., h=8.5, seed=1, doors=3, wall='c_wall'):
    """workshop or store: concrete frame, big sliding doors (one open), window band, flat roof with coolers and skylights"""
    r = random.Random(seed); bx(g, -l/2-1, l/2+1, -w/2-1, w/2+1, -.3, .10, 'c_floor')
    for q, (a, b) in enumerate(((l/2, w/2), (w/2, l/2), (l/2, w/2), (w/2, l/2))):
        n = max(2, int(2*a/6.2)); c = [(-a+2*a*(k+.5)/n) for k in range(n)]; D_ = [c[int((i+.5)*n/doors)] for i in range(doors)] if q == 0 else []; H = [(x-2.35, x+2.35, .10, 5.0) for x in D_]+[(x-2.2, x+2.2, h-2.2, h-1.1) for x in c]+([(x-.8, x+.8, 1.1, 2.4) for x in c if q and r.random() < .6])
        with g.at((0, 0, 0), rz=q*math.pi/2):
            with g.at((0, -b, 0)):
                g.wall(-a, a, .10, h, H, wall, .3); [bx(g, x-.28, x+.28, -.16, .02, -.2, h, 'c_wall', .02) for x in np.linspace(-a+.28, a-.28, n+1)]; [window_(g, (x0+x1)/2, (z0+z1)/2, x1-x0-.04, z1-z0-.04, 'a_dark') for x0, x1, z0, z1 in H if z0 > .5]
                for i, x in enumerate(D_):
                    s = 4.3 if i == doors//2 else 0.
                    for e in (-1, 1): o = x+e*1.19+e*s*.52; bx(g, o-1.17, o+1.17, -.14 if s else .05, -.06 if s else .12, .12, 4.98, 'a_green', .01); [bx(g, o-1.17+.29*k-.02, o-1.17+.29*k+.02, (-.14 if s else .05)-.03, -.14 if s else .05, .16, 4.94, 'a_green', .006) for k in range(1, 8)]
                    bx(g, x-5.0, x+5.0, -.20, -.02, 5.02, 5.18, 'a_steel'); mark(g, 'n%s' % ('214', '087', '341', '052')[(i+seed) % 4], (x, -.165, 5.75), FR, UPV, 1.5); mark(g, 'haz', (x-2.6, -.004, .9), FR, UPV, .32, 1.5); mark(g, 'haz', (x+2.6, -.004, .9), FR, UPV, .32, 1.5); headlamp(g, (x, -.35, 5.4), .16, (0, -1, -.8), True)
    bx(g, -l/2, l/2, -w/2, w/2, h-.45, h-.10, 'c_dark'); [bx(g, *q_, h-.1, h+.55, wall, .02) for q_ in ((-l/2-.12, l/2+.12, -w/2-.12, -w/2+.2), (-l/2-.12, l/2+.12, w/2-.2, w/2+.12), (-l/2-.12, -l/2+.2, -w/2, w/2), (l/2-.2, l/2+.12, -w/2, w/2))]
    for k in range(int(l*w/110)): x, y = r.uniform(-l*.42, l*.42), r.uniform(-w*.36, w*.36); t = r.random(); (bx(g, x-1.4, x+1.4, y-.9, y+.9, h-.1, h+1.35, 'a_white', .04), louvre(g, (x, y-.9, h+.65), FR, UPV, 2.2, .9, 10, 'a_white'), g.cyl((x-.6, y, h+1.35), (x-.6, y, h+1.5), .48, n=22, mat='a_dark'), g.cyl((x+.7, y, h+1.35), (x+.7, y, h+1.5), .48, n=22, mat='a_dark')) if t < .45 else (bx(g, x-2.2, x+2.2, y-.8, y+.8, h-.1, h+.25, 'c_wall', .02), g.add([(x-2.1, y-.7, h+.26), (x+2.1, y-.7, h+.26), (x+2.1, y+.7, h+.26), (x-2.1, y+.7, h+.26)], [(0, 1, 2, 3)], 'a_window')) if t < .75 else (g.cyl((x, y, h-.1), (x, y, h+1.7), .28, n=16, mat='a_steel'), g.cyl((x, y, h+1.8), (x, y, h+2.05), .5, .08, n=18, mat='a_steel'))
def fueltank(g, r=10., h=11., n=1):
    """standing tank: plates, winding stair, foam pipe, manhole, number"""
    g.lathe([(r, 0), (r, h)], 96, 'a_white', True, False); g.lathe([(r+1.1, -.3), (r+1.1, .10), (r-.1, .16)], 64, 'c_floor', False, False); [g.lathe([(r, z), (r+.012, z+.012), (r+.012, z+.05), (r, z+.062)], 96, 'a_white', False, False) for z in np.arange(1.8, h, 1.83)]; g.lathe([(r, h-.12), (r+.14, h-.12), (r+.14, h), (r, h)], 96, 'a_steel', False, False); P = []; N = 46
    for k in range(N): a = 2.6+k*.034; z = h*(k+1)/N; c, s = math.cos(a), math.sin(a); c2, s2 = math.cos(a+.036), math.sin(a+.036); g.add([((r+.08)*c, (r+.08)*s, z), ((r+.95)*c, (r+.95)*s, z), ((r+.95)*c2, (r+.95)*s2, z), ((r+.08)*c2, (r+.08)*s2, z), ((r+.08)*c, (r+.08)*s, z-.04), ((r+.95)*c, (r+.95)*s, z-.04)], [(0, 1, 2, 3), (5, 1, 0, 4)], 'a_steel'); P.append(((r+.95)*c, (r+.95)*s, z)); k % 6 == 0 and g.cyl(((r+.0)*c, (r+.0)*s, z-.7), ((r+.95)*c, (r+.95)*s, z-.03), .03, n=6, mat='a_steel')
    g.rail(P[::4], 1.05, 2., 'a_steel', 2, .02); g.tube([(r-.1, 0, .9), (r+1.3, 0, .9), (r+1.3, 0, .38), (r+4.4, 0, .38)], .16, 14, 'a_steel'); [g.cyl((r+.55+d, 0, .9), (r+.60+d, 0, .9), .27, n=22, mat='a_steel') for d in (0, .35)]; g.tube([(r+.75+0*math.cos(t), .28*math.cos(t), 1.45+.28*math.sin(t)) for t in np.linspace(0, TAU, 21)], .02, 6, 'a_red', False); g.cyl((r+.75, 0, .95), (r+.75, 0, 1.45), .04, n=8, mat='a_steel'); g.tube([(-r-.12, 0, .3), (-r-.12, 0, h-.4), (-r+.3, 0, h+.05)], .06, 9, 'a_red')
    for a, c_, s_ in ((-1.95, 'fuel', 3.6), (-1.25, 'warn', 1.5), (3.95, 'fuel', 3.6)): d = V((math.cos(a), math.sin(a), 0)); m = int(s_/.5); [mark(g, c_, (0, 0, 0), FR, UPV, .01) for _ in ()]; u0, v0, u1, v1 = A.CELLS[c_]; hh = s_*(v1-v0)/(u1-u0); [g.decal([tuple(V(((r+.018)*math.cos(a+(i+q-m/2)*s_/m/r), (r+.018)*math.sin(a+(i+q-m/2)*s_/m/r), h*.60+j*hh))) for q, j in ((0, -.5), (1, -.5), (1, .5), (0, .5))], (u0+(u1-u0)*i/m, v0, u0+(u1-u0)*(i+1)/m, v1), 'a_mark') for i in range(m)]
def fuellid(g, r=10.): g.lathe([(r+.12, -.12), (r+.12, .06), (r*.7, .55), (r*.35, .85), (.01, .95)], 96, 'a_white'); g.rail([((r-.2)*math.cos(a), (r-.2)*math.sin(a), .08) for a in np.arange(0, TAU, TAU/28)], 1.05, 3., 'a_steel', 2, .02, True); g.cyl((3, 2, .5), (3, 2, 1.35), .38, n=20, mat='a_steel'); bolts(g, ring_((3, 2, 1.35), UPV, .32, 12), UPV, .02); g.cyl((-4, 1, .5), (-4, 1, 1.2), .22, n=14, mat='a_steel'); g.cyl((-4, 1, 1.2), (-4, 1, 1.4), .36, .1, n=14, mat='a_steel'); [g.lathe([(r*k, .95*(1-k*k)+.03), (r*k+.08, .95*(1-k*k)+.02)], 64, 'a_steel', False, False) for k in (.35, .7)]
def lying(g, r=1.45, l=3.5):
    """small lying fuel tank with saddles, dome, pump cabinet and hose"""
    c = 'a_white'; g.cyl((-l, 0, 1.95), (l, 0, 1.95), r, n=44, mat=c); [g.cyl((s*l, 0, 1.95), (s*(l+.32), 0, 1.95), r, r*.62, n=44, mat=c) for s in (-1, 1)]; [(bx(g, x-.2, x+.2, -1.15, 1.15, 0, .95, 'c_wall', .02), g.cyl((x-.06, 0, 1.95), (x+.06, 0, 1.95), r+.012, n=44, mat='a_steel')) for x in (-l*.62, l*.62)]; g.cyl((0, 0, 1.95+r-.05), (0, 0, 1.95+r+.30), .32, n=22, mat='a_steel'); bolts(g, ring_((0, 0, 1.95+r+.30), UPV, .27, 10), UPV, .016); g.tube([(1.5, 0, 1.95+r-.05), (1.5, 0, 1.95+r+.5), (1.5, r+.35, 1.95+r+.5), (1.5, r+.35, .3), (1.5, r+1.6, .3)], .06, 10, 'a_steel'); g.ladder((-1.2, r+.20, .1), (-1.2, r*.72, 1.95+r*.75), .36, 'a_steel', (0, 1, 0)); g.rail([(-1.6, -.4, 1.95+r-.05), (1.1, -.4, 1.95+r-.05)], .9, 1.3, 'a_steel', 2, .018)
    for s in (-1, 1): mark(g, 'fuel', (-1.2, s*(r+.004), 2.05), (-s, 0, 0), UPV, 1.6) if s < 0 else mark(g, 'warn', (.6, r+.004, 2.05), (-1, 0, 0), UPV, .8)
    bx(g, 1.1, 1.9, r+1.6, r+2.1, .05, 1.5, 'a_red', .04); mark(g, 'gauge', (1.5, r+2.104, 1.2), (-1, 0, 0), UPV, .3); g.tube([(1.95, r+1.85, 1.1), (2.3, r+1.9, .7), (2.35, r+2.0, .25), (2.1, r+2.4, .06), (1.2, r+2.5, .05), (.7, r+2.1, .06), (.9, r+1.5, .3)], .03, 7, 'a_rubber')
