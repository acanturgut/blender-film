"""Shared parts for everything military on the island: worn camouflage paint, chamfered plates, bolts, hoses, wheels with real tread, tools, markings.
All modelling functions take a meshkit.Geo first; metres; front of a vehicle is +x, left is +y, ground z = 0. Call paints() once before Geo.obj()/Geo.rig()."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import bpy, math, random, os, numpy as np
from mathutils import Matrix, Vector
import meshkit
from meshkit import Geo
from materials import new, flat
from army_marks import CELLS
TAU = 2*math.pi; R = random.Random(11)

# ------------------------------------------------------------------ paint
def coatpaint(name, cols, rough=.52, chips=1., dust=.55, mud=1., metal=0., scale=1., seed=0., steel=(.30, .29, .27), prime=(.115, .045, .028), edge=.012):
    """paint on steel, pattern fixed to the object: camouflage blotches (one to three tones), worn edges down to primer and metal, scratches, rust below chips, dust on what faces up, mud low down"""
    m, n = new(name); meshkit.TILE[name] = 1.; P = n.pos(); q = n('ShaderNodeSeparateXYZ', P).node.outputs; o = lambda k: n('ShaderNodeVectorMath', P, (seed*7.3+k, seed*3.1-k, seed*5.7+2*k), operation='ADD'); nz = n('ShaderNodeSeparateXYZ', n('ShaderNodeNewGeometry', out=1), out=2); g = n.rgb(n.img('grunge', n.uv(.31))); g2 = n.rgb(n.img('grunge', n.uv(1.37, (.3, .6, 0)))); c = cols[0]
    for i, k in enumerate(cols[1:]): t = n.noise((.46, .60)[i % 2]*scale, o(11.*i), 2.2, .42); c = n.mix(n.ss(t, (.505, .565)[i % 2], (.518, .578)[i % 2]), c, k)
    mac = n.lerp(n.noise(.7, o(3.), 5., .6), .80, 1.16); c = n.mix(1., c, n('ShaderNodeCombineColor', mac, mac, mac), 'MULTIPLY'); c = n.mix(n.ss(g[0], .55, .85, 0., .28), c, n.mix(.5, c, (.34, .33, .28)))          # bleached by the sun
    e = n.ss(n.v('DOT_PRODUCT', n('ShaderNodeBevel', edge, samples=2), n('ShaderNodeNewGeometry', out=1), out=1), .985, .84); f1, f2 = n.noise(7., P, 5., .7), n.noise(31., P, 4., .7); sc = n.mul(n.ss(g2[1], .55, .78), n.ss(g[1], .42, .62)); ch = n.f('MAXIMUM', n.mul(e, n.ss(n.add(n.mul(f1, .6), n.mul(f2, .4)), .40, .56, 0., chips)), n.mul(sc, .75*chips)); ch = n.f('MAXIMUM', ch, n.mul(n.ss(n.add(n.mul(f1, .55), n.mul(f2, .45)), .665, .70), .8*chips)); bare = n.ss(ch, .62, .82)
    c = n.mix(n.ss(ch, .22, .48), c, prime); c = n.mix(bare, c, steel); ru = n.mul(n.ss(n.noise(3.1, P, 7., .72), .56, .68), n.ss(n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], 5.), n.mul(q[1], 5.), n.mul(q[2], .5)), 5., .7), .47, .66)); c = n.mix(n.mul(ru, .62*chips), c, n.mix(f2, (.105, .036, .013), (.20, .085, .032)))
    d1, d2 = n.noise(1.6, P, 7., .68), n.noise(.5, P, 4., .6); du = n.f('MAXIMUM', n.mul(n.ss(nz, .25, .92), n.ss(d1, .30, .62, .35, 1.)), n.mul(n.ss(n.add(q[2], n.f('MULTIPLY_ADD', d1, 1.3, -.65)), 1.35, .15), n.ss(d2, .30, .55, .45, 1.))); du = n.mul(n.f('MAXIMUM', du, n.ss(g[2], .5, .9, .06, .30)), dust); c = n.mix(du, c, n.mix(d1, (.255, .195, .125), (.40, .325, .225)))
    mu = n.mul(n.ss(n.add(q[2], n.f('MULTIPLY_ADD', f1, 1.5, -.75)), .78, .30), n.ss(d2, .38, .58, .25, 1.)); mu = n.mul(mu, .85*mud); c = n.mix(mu, c, n.mix(f2, (.105, .078, .050), (.215, .162, .102))); wet = n.f('SUBTRACT', 1., n.f('MAXIMUM', du, mu)); r = n.lerp(wet, .93, n.f('SUBTRACT', n.lerp(g[0], rough-.05, rough+.16), n.mul(bare, .12))); H = n.add(n.add(n.mul(n.noise(140., P, 2., .6), .10), n.mul(ch, -.55)), n.add(n.mul(mu, n.lerp(f2, .4, 2.2)), n.mul(n.noise(1.9, P, 3., .5), 1.8)))
    return n.end(n.bsdf(Base_Color=c, Roughness=r, Metallic=n.f('MAXIMUM', n.mul(bare, n.mul(wet, .85)), n.mul(wet, metal)), Specular_IOR_Level=.42, Normal=n('ShaderNodeBump', .55, .0035, Height=H)))
def rubber():
    """tyres, tracks' pads, hoses: grey with dust, mud in the grooves"""
    m, n = new('a_rubber'); P = n.pos(); w = n('ShaderNodeSeparateXYZ', n('ShaderNodeNewGeometry').node.outputs['Position'], out=2); a, b = n.noise(5., P, 6., .7), n.noise(60., P, 3., .7); ao = n('ShaderNodeAmbientOcclusion', Distance=.06, samples=2, out=1); mu = n.f('MAXIMUM', n.ss(ao, .85, .45), n.ss(a, .50, .72, .10, .75)); c = n.mix(mu, (.020, .020, .019), n.mix(b, (.15, .112, .072), (.30, .235, .155))); return n.end(n.bsdf(Base_Color=c, Roughness=n.lerp(mu, .72, .97), Normal=n('ShaderNodeBump', .5, .002, Height=n.add(b, n.mul(a, .6)))))
def paints():
    """builds every material once; names all start with a_"""
    if 'a_camo' in bpy.data.materials: return
    sand, olive, brown, black = (.250, .205, .125), (.078, .088, .044), (.090, .058, .034), (.030, .030, .026); coatpaint('a_camo', (sand, olive, brown)); coatpaint('a_camo2', (olive, sand, black), seed=3.); coatpaint('a_green', (olive,), seed=5.); coatpaint('a_sand', (sand,), seed=6.); coatpaint('a_dark', ((.034, .035, .034),), rough=.5, chips=.9, seed=7., metal=.2); coatpaint('a_steel', ((.20, .195, .185),), rough=.56, chips=.5, metal=.7, seed=8., dust=.4, prime=(.16, .15, .14)); coatpaint('a_red', ((.36, .035, .022),), seed=9., mud=.4); coatpaint('a_white', ((.56, .55, .50),), seed=10., mud=.6); coatpaint('a_yellow', ((.50, .32, .03),), seed=12., mud=.4)
    rubber(); flat('a_chrome', (.62, .62, .61), .14, 1.); flat('a_glass', (.014, .020, .020), .05, 0., spec=.85); flat('a_lens', (.62, .64, .62), .08); flat('a_amber', (.60, .20, .02), .18); flat('a_redlens', (.42, .015, .01), .16); flat('a_brass', (.55, .36, .12), .32, 1.); flat('a_rope', (.24, .19, .115), .95); flat('a_skin', (.36, .215, .145), .55)
    m, n = new('a_cloth'); P = n.pos(); w = n.add(n.f('SINE', n.mul(n('ShaderNodeSeparateXYZ', P).node.outputs[0], 900.)), n.f('SINE', n.mul(n('ShaderNodeSeparateXYZ', P).node.outputs[2], 900.))); a = n.noise(2.2, P, 7., .68); n.end(n.bsdf(Base_Color=n.mix(n.ss(a, .35, .66), (.085, .082, .045), (.185, .160, .098)), Roughness=.96, Normal=n('ShaderNodeBump', .5, .004, Height=n.add(n.mul(a, 2.), n.mul(w, .05)))))          # canvas
    m, n = new('a_wood'); P = n.pos(); q = n('ShaderNodeSeparateXYZ', P).node.outputs; a = n.noise(1., n('ShaderNodeCombineXYZ', n.mul(q[0], 1.6), n.mul(q[1], 22.), n.mul(q[2], 22.)), 6., .7); n.end(n.bsdf(Base_Color=n.mix(a, (.10, .066, .036), (.34, .245, .145)), Roughness=.86, Normal=n('ShaderNodeBump', .5, .004, Height=a)))
    m, n = new('a_bag'); P = n.pos(); a = n.noise(3., P, 6., .7); b = n.noise(260., P, 1., .5); n.end(n.bsdf(Base_Color=n.mix(a, (.20, .165, .105), (.40, .335, .225)), Roughness=.97, Normal=n('ShaderNodeBump', .6, .003, Height=n.add(b, n.mul(a, 3.)))))
    m, n = new('a_mark'); im = n('ShaderNodeTexImage', n('ShaderNodeUVMap')).node; im.image = bpy.data.images.load(HERE+'/7_textures/army_marks.png', check_existing=True); im.extension = 'CLIP'; s = n('ShaderNodeMixShader', n.mul(im.outputs[1], .94), n('ShaderNodeBsdfTransparent'), n.bsdf(Base_Color=im.outputs[0], Roughness=.62)); n.end(s)
    m, n = new('a_glow'); n.end(n('ShaderNodeEmission', (1., .10, .03), 14.)); m, n = new('a_screen'); im = n('ShaderNodeTexImage', n('ShaderNodeUVMap')).node; im.image = bpy.data.images.load(HERE+'/7_textures/army_marks.png', check_existing=True); n.end(n('ShaderNodeEmission', im.outputs[0], 1.6))
def mark(g, cell, o, right, up, w, h=None, mat='a_mark', lift=.003):
    """sticks a marking on a flat place: centre, direction of its right side, its upper side, width"""
    u0, v0, u1, v1 = CELLS[cell]; o, a, b = Vector(o), Vector(right).normalized(), Vector(up).normalized(); h = h or w*(v1-v0)/(u1-u0); o = o+a.cross(b)*lift; g.decal([tuple(o+a*(i*w/2)+b*(j*h/2)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], CELLS[cell], mat)

# ------------------------------------------------------------------ shapes
def bx(g, x0, x1, y0, y1, z0, z1, mat, c=.012):
    """box with chamfered edges, so that every edge catches light"""
    c = min(c, (x1-x0)*.45, (y1-y0)*.45, (z1-z0)*.45); r = lambda k, z: [(x0+k, y0+k+c, z), (x0+k+c, y0+k, z), (x1-k-c, y0+k, z), (x1-k, y0+k+c, z), (x1-k, y1-k-c, z), (x1-k-c, y1-k, z), (x0+k+c, y1-k, z), (x0+k, y1-k-c, z)]; q = lambda z: [(x0+c, y0+c, z)]*0+[(x0+c, y0+2*c, z), (x0+2*c, y0+c, z), (x1-2*c, y0+c, z), (x1-c, y0+2*c, z), (x1-c, y1-2*c, z), (x1-2*c, y1-c, z), (x0+2*c, y1-c, z), (x0+c, y1-2*c, z)]; g.loft([q(z0), r(0, z0+c), r(0, z1-c), q(z1)], mat)
def slant(g, base, top, z0, z1, mat, c=.012):
    """like meshkit's prism between two four-cornered outlines, with chamfered edges"""
    def ring(p, z, k):
        p = [Vector((*q, 0)) for q in p]; m = sum(p, Vector())/len(p); p = [q+(m-q).normalized()*k for q in p]; o = []
        for i, q in enumerate(p): a, b = p[i-1], p[(i+1) % len(p)]; o += [tuple(q+(a-q).normalized()*c)[:2]+(z,), tuple(q+(b-q).normalized()*c)[:2]+(z,)]
        return o
    mix = lambda t: [tuple(np.array(a)*(1-t)+np.array(b)*t) for a, b in zip(base, top)]; t = c/(z1-z0); g.loft([ring(base, z0, c), ring(mix(t), z0+c, 0), ring(mix(1-t), z1-c, 0), ring(top, z1, c)], mat)
def frame_of(d): d = Vector(d).normalized(); a = d.orthogonal().normalized(); return d, a, d.cross(a)
def bolt(g, p, d, r=.012, mat='a_steel'):
    """hexagon head on a washer, pointing along d"""
    d, *_ = frame_of(d); p = Vector(p); g.cyl(p, p+d*r*.3, r*1.7, n=10, mat=mat); g.cyl(p+d*r*.3, p+d*r*1.35, r, r*.92, n=6, mat=mat)
def bolts(g, P, d, r=.012, mat='a_steel'): [bolt(g, p, d, r, mat) for p in P]
def ring_(p, d, R_, n, a0=0.): d, a, b = frame_of(d); return [tuple(Vector(p)+(a*math.cos(a0+TAU*i/n)+b*math.sin(a0+TAU*i/n))*R_) for i in range(n)]
def row(a, b, n): return [tuple(Vector(a).lerp(Vector(b), i/max(1, n-1))) for i in range(n)]
def hose(g, a, b, r=.012, sag=.12, mat='a_rubber', n=12, ends=True, out=None, seed=None):
    """hose or cable hanging between two fittings; out: directions in which it leaves them"""
    a, b = Vector(a), Vector(b); L = (b-a).length; da, db = (Vector(q)*L*.45 for q in (out or ((0, 0, 0), (0, 0, 0)))); P = [a*(1-t)**3+(a+da)*3*t*(1-t)**2+(b+db)*3*t*t*(1-t)+b*t**3-Vector((0, 0, sag*4*t*(1-t))) for t in np.linspace(0, 1, n)]; g.tube(P, r, 7, mat, False)
    if ends: [(g.cyl(p, p+(q-p).normalized()*r*4.5, r*1.55, n=8, mat='a_steel'), g.cyl(p+(q-p).normalized()*r*4.5, p+(q-p).normalized()*r*6, r*1.3, n=8, mat='a_brass')) for p, q in ((P[0], P[1]), (P[-1], P[-2]))]
def louvre(g, o, right, up, w, h, n, mat='a_dark', depth=.025):
    """slats in a frame, standing in front of a dark hole"""
    o, a, b = Vector(o), Vector(right).normalized(), Vector(up).normalized(); d = a.cross(b); M = Matrix((a, d, b)).transposed().to_4x4(); M.translation = o
    with g.at(M=M):
        g.add([(-w/2, .002, -h/2), (w/2, .002, -h/2), (w/2, .002, h/2), (-w/2, .002, h/2)], [(3, 2, 1, 0)], 'a_rubber'); [bx(g, *q, mat, .004) for q in ((-w/2-.03, -w/2, 0, depth+.012, -h/2-.03, h/2+.03), (w/2, w/2+.03, 0, depth+.012, -h/2-.03, h/2+.03), (-w/2, w/2, 0, depth+.012, h/2, h/2+.03), (-w/2, w/2, 0, depth+.012, -h/2-.03, -h/2))]
        for i in range(n): z = -h/2+h*(i+.5)/n; s = h/n*.55; g.add([(-w/2, .004, z+s), (w/2, .004, z+s), (w/2, depth, z-s*.5), (-w/2, depth, z-s*.5), (-w/2, depth, z-s*.5-.006), (w/2, depth, z-s*.5-.006), (w/2, .004, z+s-.008), (-w/2, .004, z+s-.008)], [(3, 2, 1, 0), (4, 5, 2, 3), (7, 6, 5, 4)], mat)
def door(g, o, right, up, w, h, mat, handle=1, hinges=3, vents=0, t=.02):
    """steel door or locker lid: raised panel with pressed rim, hinges, latch, bolts"""
    o, a, b = Vector(o), Vector(right).normalized(), Vector(up).normalized(); M = Matrix((a, a.cross(b), b)).transposed().to_4x4(); M.translation = o
    with g.at(M=M):
        bx(g, -w/2, w/2, 0, t, -h/2, h/2, mat, .006); k = min(w, h)*.12; bx(g, -w/2+k, w/2-k, t-.004, t+.007, -h/2+k, h/2-k, mat, .006); s = -1 if handle > 0 else 1
        for i in range(hinges): z = -h/2+h*(i+.5)/hinges if hinges > 1 else 0; g.cyl((s*w/2, t, z-min(.07, h*.12)), (s*w/2, t, z+min(.07, h*.12)), .013, n=8, mat=mat); bx(g, *sorted((s*w/2, s*(w/2-.09))), t, t+.008, z-.022, z+.022, mat, .003); bolts(g, [(s*(w/2-.035), t+.008, z), (s*(w/2-.07), t+.008, z)], (0, 1, 0), .006)
        x = -s*(w/2-.07); g.cyl((x, t, 0), (x, t+.03, 0), .020, n=12, mat='a_steel'); bx(g, x-.012, x+.012, t+.022, t+.036, -.075, .02, 'a_steel', .004)
        if vents: louvre(g, (0, t+.003, h*.12), (1, 0, 0), (0, 0, 1), w*.55, h*.35, vents, mat)
def handle(g, a, b, d, r=.011, off=.055, mat='a_steel'): a, b, d = Vector(a), Vector(b), Vector(d).normalized()*off; k = (b-a).normalized()*off*.5; g.tube([a, a+d*.8, a+d+k*.4, a+d+k, b+d-k, b+d-k*.4, b+d*.8, b], r, 7, mat, False); [g.cyl(p, p+d*.12, r*2., n=8, mat=mat) for p in (a, b)]
def headlamp(g, p, r=.11, d=(1, 0, 0), guard=True, mat='a_dark', lens='a_lens'):
    """lamp in a bucket with rim, glass and a bar guard"""
    d, a, b = frame_of(d); p = Vector(p); g.cyl(p-d*r*.9, p, r*.7, r*1.05, n=20, mat=mat); g.cyl(p, p+d*.02, r*1.08, n=20, mat=mat); g.cyl(p+d*.012, p+d*.030, r*.93, r*.80, n=20, mat=lens)
    if guard: [g.tube([p+q*r*1.25-d*.03, p+q*r*1.2+d*r*.5, p+q*r*.5+d*r*.85, p-q*r*.5+d*r*.85, p-q*r*1.2+d*r*.5, p-q*r*1.25-d*.03], .007, 6, mat, False) for q in (a, b)]
def jerrycan(g, p, rz=0., mat='a_green'):
    with g.at(p, rz=rz): bx(g, -.17, .17, -.08, .08, 0, .42, mat, .025); [g.tube([(-.10, y, .41), (-.09, y, .455), (.03, y, .455), (.04, y, .41)], .011, 6, mat, False) for y in (-.045, 0, .045)]; g.cyl((.11, 0, .40), (.13, 0, .455), .032, n=12, mat=mat); [g.add([(-.12, s*.0805, .06), (.12, s*.0805, .32), (.10, s*.0855, .34), (-.14, s*.0855, .08)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)], mat) for s in (-1, 1)]; bx(g, -.18, .18, -.088, .088, .18, .205, 'a_cloth', .003)
def tools(g, o, right, up, mat='a_dark'):
    """shovel, pickaxe, crowbar strapped on a board"""
    o, a, b = Vector(o), Vector(right).normalized(), Vector(up).normalized(); M = Matrix((a, a.cross(b), b)).transposed().to_4x4(); M.translation = o
    with g.at(M=M):
        g.cyl((-.55, .035, .14), (.35, .035, .14), .017, n=8, mat='a_wood'); g.grid([[(x, .035+.03*abs(s)**1.5-.02, .14+s*w) for s in np.linspace(-1, 1, 7)] for x, w in ((.33, .035), (.38, .10), (.56, .11), (.64, .075), (.68, .02))], 'a_steel'); g.cyl((-.5, .035, -.02), (.45, .035, -.02), .019, .015, n=8, mat='a_wood'); g.tube([(.42, .035, -.26), (.46, .035, -.12), (.465, .035, -.02), (.46, .035, .08), (.42, .035, .20)], .017, 6, 'a_steel'); g.tube([(-.55, .03, -.16), (.45, .03, -.16), (.52, .06, -.16)], .012, 6, 'a_red'); [bx(g, x-.015, x+.015, 0, .062, -.20, .20, 'a_cloth', .004) for x in (-.3, .2)]
def spare(g, p, d, r, w): 
    d, a, b = frame_of(d); M = Matrix((a, b, d)).transposed().to_4x4(); M.translation = Vector(p)
    with g.at(M=M): tyre(g, r, w)
def tyre(g, r, w, rim='a_green', nuts=10, face=1):
    """tyre with chevron lugs, writing ring, steel rim with holes, nuts and hub; lies in the local xy plane, outer side +z"""
    p = [(r*.60, -w*.46), (r*.66, -w*.50), (r*.84, -w*.52), (r*.93, -w*.49), (r*.965, -w*.40), (r*.970, 0), (r*.965, w*.40), (r*.93, w*.49), (r*.84, w*.52), (r*.66, w*.50), (r*.60, w*.46)]; g.lathe(p, 48, 'a_rubber', False, False); [g.lathe([(r*k, w*.505), (r*(k+.008), w*.53), (r*(k+.016), w*.505)], 48, 'a_rubber', False, False) for k in (.70, .80)]
    N_ = 22
    for i in range(N_):
        for s in (-1, 1):
            a = TAU*(i+.25*s)/N_; o = []
            for z, h, t in ((.03*w*s, r, 0.), (.26*w*s, r*.998, .055), (.44*w*s, r*.985, .085), (.515*w*s, r*.925, .09)):
                for e, k in ((-1, .0), (1, .0)): b = a+t+e*.040; o.append((h*math.cos(b), h*math.sin(b), z, e))
            top = [q[:3] for q in o]; low = [(x*.955/(math.hypot(x, y)/r), y*.955/(math.hypot(x, y)/r), z) if j < 6 else (x*.985, y*.985, z*.94) for j, (x, y, z) in enumerate(top)]; F = []
            for j in range(3): F += [(2*j, 2*j+1, 2*j+3, 2*j+2), (2*j+8, 2*j, 2*j+2, 2*j+10), (2*j+1, 2*j+9, 2*j+11, 2*j+3)]
            F.append((1, 0, 8, 9)); g.add(top+low, [tuple(reversed(f)) if s < 0 else f for f in F], 'a_rubber')
    g.lathe([(r*.60, -w*.42), (r*.63, -w*.47), (r*.65, -w*.44), (r*.60, -w*.30), (r*.57, w*.05), (r*.57, w*.30), (r*.62, w*.42), (r*.645, w*.475), (r*.625, w*.485), (r*.595, w*.44), (r*.545, w*.31), (r*.54, w*.12), (r*.44, w*.02), (r*.34, w*.02), (r*.30, w*.10), (r*.19, w*.13), (r*.18, w*.32), (r*.15, w*.37), (.004, w*.38)], 40, rim, False, True)
    for i in range(nuts): a = TAU*i/nuts; bolt(g, (r*.255*math.cos(a), r*.255*math.sin(a), w*.115), (0, 0, 1), r*.028)
    for i in range(8): a = TAU*(i+.5)/8; g.cyl((r*.44*math.cos(a), r*.44*math.sin(a), w*.028), (r*.44*math.cos(a), r*.44*math.sin(a), w*.040), r*.055, n=12, mat='a_rubber')
    bolts(g, ring_((0, 0, w*.37), (0, 0, 1), r*.10, 6), (0, 0, 1), r*.013); g.tube([(r*.50, 0, w*.34), (r*.47, 0, w*.40), (r*.52, 0, w*.43)], .006, 5, 'a_brass')
def wheel(g, x, y, r, w, a=0., rim='a_green', steer=0.):
    """one road wheel, outer side away from the middle"""
    s = 1 if y > 0 else -1
    with g.at((x, y, r), rz=steer):
        with g.at((0, 0, 0), rx=-math.pi/2*s, rz=0):
            with g.at((0, 0, 0), rz=a): tyre(g, r, w, rim)
def axle(g, x, r, half, z=None, zf=None, steer=False):
    """drive axle: housing with ball, leaf springs, dampers, brake chambers, hoses"""
    z = z or r; zf = zf or z+.42; g.cyl((x, -half+.12, z), (x, half-.12, z), .085, n=14, mat='a_dark'); g.ball((x, 0, z), .21, 18, 'a_dark'); g.lathe([(0, 0)], 3, 'a_dark') if False else None; g.cyl((x-.16, 0, z), (x-.27, 0, z), .13, .07, n=14, mat='a_dark'); bolts(g, ring_((x+.17, 0, z), (1, 0, 0), .13, 10), (1, 0, 0), .010)
    for s in (-1, 1):
        ys = s*(half-.42)
        for k in range(7): l = .62-.075*k; g.grid([[(x+t*l, ys+q*.045, z+.12+.022*k+(1-(t*l/.62)**2)*-.0+.10*(t*l/.62)**2) for q in (-1, 1)] for t in np.linspace(-1, 1, 9)], 'a_dark', flip=True); bx(g, x-l, x+l, ys-.045, ys+.045, z+.10+.022*k, z+.118+.022*k, 'a_dark', .003) if k > 4 else None
        [g.tube([(x+e*.06, ys-.06, z+.28), (x+e*.06, ys-.06, z-.08), (x+e*.06, ys+.06, z-.08), (x+e*.06, ys+.06, z+.28)], .012, 6, 'a_steel', False) for e in (-1, 1)]; g.cyl((x+.18, ys+s*.10, z), (x+.30, ys+s*.05, zf+.12), .038, n=10, mat='a_dark'); g.cyl((x+.24, ys+s*.075, z+.22), (x+.30, ys+s*.05, zf+.14), .048, n=10, mat='a_yellow'); g.cyl((x-.20, ys+s*.14, z+.10), (x-.34, ys+s*.14, z+.13), .085, n=16, mat='a_dark'); g.cyl((x-.27, ys+s*.14, z+.115), (x-.29, ys+s*.14, z+.12), .095, n=16, mat='a_steel'); hose(g, (x-.34, ys+s*.14, z+.14), (x-.30, s*.40, zf+.05), .011, .05); g.cyl((x, s*(half-.30), z), (x, s*(half-.16), z), .20, n=20, mat='a_dark')
        if steer: g.cyl((x+.24, 0, z-.02), (x+.24, s*(half-.24), z-.02), .022, n=8, mat='a_steel')
def shaft(g, a, b, r=.045): a, b = Vector(a), Vector(b); d = (b-a).normalized(); g.cyl(a+d*.10, b-d*.10, r, n=12, mat='a_dark'); [(g.cyl(p, p+q*.05, r*1.7, n=12, mat='a_steel'), g.ball(p+q*.075, r*1.15, 10, 'a_steel')) for p, q in ((a, d), (b, -d))]
def sandbags(g, P, rows=5, l=.56, w=.30, h=.145, seed=1, mat='a_bag'):
    """a wall of filled bags along a path, every bag a little different, laid like bricks"""
    r = random.Random(seed); P = [Vector((*p[:2], p[2] if len(p) > 2 else 0)) for p in P]; A = [0.]; [A.append(A[-1]+(b-a).length) for a, b in zip(P, P[1:])]
    def at(q): q = min(max(q, 0), A[-1]-1e-4); i = max(k for k in range(len(A)-1) if A[k] <= q); return P[i].lerp(P[i+1], (q-A[i])/(A[i+1]-A[i])), (P[i+1]-P[i]).normalized()
    for z in range(rows):
        n = int(A[-1]/l)
        for k in range(n+(z % 2 == 0)):
            p, d = at((k+.5*(z % 2))*l+l*.25); f = r.uniform(.92, 1.06); t = r.uniform(-.09, .09); e = [r.uniform(.94, 1.06) for _ in range(12)]
            with g.at(p+Vector((r.uniform(-.012, .012), r.uniform(-.012, .012), z*h+h*.5)), rz=math.atan2(d.y, d.x)+t, ry=r.uniform(-.05, .05)): g.loft([[(u*l*.52*f, w*.5*s*e[j % 12]*math.copysign(abs(math.cos(a))**.72, math.cos(a)), h*.56*s2*math.copysign(abs(math.sin(a))**.62, math.sin(a))-(.012 if abs(u) < .4 else 0)) for j, a in enumerate(np.arange(12)*TAU/12)] for u, s, s2 in ((-1.02, .52, .10), (-.97, .74, .42), (-.86, .93, .86), (-.45, 1.02, 1.), (0, 1.0, .97), (.45, 1.02, 1.), (.86, .93, .86), (.97, .74, .42), (1.02, .52, .10))], mat)
def test(name, build, views, w=1100, h=620, spp=24, ground=True):
    """small studio for one model: build() makes the objects; views: list of (eye, target, lens). Writes name_0.png .. ; call it from a script run with --factory-startup"""
    import scene; sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; paints(); build()
    if ground: m, n = new('testground'); n.end(n.bsdf(Base_Color=n.mix(n.noise(.9, None, 7., .65), (.20, .15, .10), (.36, .29, .20)), Roughness=.95, Normal=n('ShaderNodeBump', .6, .05, Height=n.noise(4., None, 7., .7)))); bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(m)
    scene.sky(); c = scene.camera(); scene.settings(w, h, spp); sc.render.film_transparent = False; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EV', .6)); im = sc.render.image_settings; im.media_type = 'IMAGE'; im.file_format = 'JPEG'; im.color_mode = 'RGB'; im.color_depth = '8'; im.quality = 92
    for i, (e, t, z) in enumerate(views): c.location = e; c.rotation_euler = (Vector(t)-Vector(e)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = z; sc.render.filepath = '%s_%d.jpg' % (name, i); bpy.ops.render.render(write_still=True)
