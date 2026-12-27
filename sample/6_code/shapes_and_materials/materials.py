"""Layered surfaces: bare steel > primer > paint > scratches and chips > rust > salt and grime > water film.
Each layer has its own colour, roughness, metalness and relief. Import before building geometry: it fills meshkit.TILE."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, os, sys, math

import meshkit
T = os.path.join(HERE, '7_textures')
SIZE = {'haze': 4., 'panel': 1.2, 'steel': 1., 'nonskid': 2., 'skin': 3., 'jbd': 3.}                 # metres per tile
MEAN = {'haze': (.242, .266, .281), 'panel': (.247, .271, .286), 'steel': (.312, .293, .271), 'nonskid': (.064, .062, .060), 'skin': (.266, .295, .328), 'jbd': (.079, .059, .044)}

class N:
    """node shorthand: N(material)('MixRGB', a, b) -> output socket"""
    def __init__(s, m): s.t = m.node_tree; s.t.nodes.clear(); s.m = m
    def __call__(s, kind, *ins, out=0, **kw):
        n = s.t.nodes.new(kind); named = {k: kw.pop(k) for k in list(kw) if not hasattr(n, k)}
        for k, v in kw.items(): setattr(n, k, v)
        for i, v in list(enumerate(ins))+list(named.items()):
            if v is None: continue
            sk = n.inputs[i if isinstance(i, int) else i.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sk)
            else: sk.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and sk.type == 'RGBA' else v
        return n.outputs[out]
    def f(s, op, a, b=None, c=None, clamp=False): return s('ShaderNodeMath', a, b, c, operation=op, use_clamp=clamp)
    def mul(s, a, b): return s.f('MULTIPLY', a, b)
    def add(s, a, b): return s.f('ADD', a, b)
    def sat(s, a): return s.f('ADD', a, 0., clamp=True)
    def ss(s, x, a, b, lo=0., hi=1.): return s('ShaderNodeMapRange', x, a, b, lo, hi, interpolation_type='SMOOTHSTEP')
    def mix(s, t, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; I = [i for i in n.inputs if i.enabled]
        for sk, v in zip(I, (t, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sk)
            else: sk.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return [o for o in n.outputs if o.enabled][0]
    def lerp(s, t, a, b): return s('ShaderNodeMapRange', t, 0., 1., a, b)
    def v(s, op, a, b=None, c=None, out=0): return s('ShaderNodeVectorMath', a, b, c, operation=op, out=out)
    def uv(s, k=1., off=(0, 0, 0), rot=0.):
        u = s('ShaderNodeUVMap'); k = k if isinstance(k, tuple) else (k, k, 1)
        return s('ShaderNodeMapping', u, off, (0, 0, rot), k) if k != (1, 1, 1) or rot or any(off) else u
    def img(s, name, uv=None, data=True, ext='REPEAT', out=0, interp='Linear'):
        f = name if '.' in name else name+'.png'; i = bpy.data.images.load(os.path.join(T, f), check_existing=True)
        if data and i.colorspace_settings.name != 'Non-Color': i.colorspace_settings.name = 'Non-Color'
        return s('ShaderNodeTexImage', uv, image=i, extension=ext, interpolation=interp, out=out)
    def rgb(s, c): n = s.t.nodes.new('ShaderNodeSeparateColor'); s.t.links.new(c, n.inputs[0]); return n.outputs[:3]
    def noise(s, k, vec=None, detail=4., rough=.6, out=0): return s('ShaderNodeTexNoise', vec, Scale=k, Detail=detail, Roughness=rough, out=out)
    def pos(s): return s('ShaderNodeTexCoord', out=3)                                          # on the object itself: the ship moves, a pattern in world space would slide over it
    def nmap(s, c, k=1.): return s('ShaderNodeNormalMap', k, c)
    def bsdf(s, **kw): return s('ShaderNodeBsdfPrincipled', **kw)
    def end(s, sh, disp=None):
        o = s.t.nodes.new('ShaderNodeOutputMaterial'); s.t.links.new(sh, o.inputs[0]); return s.m

def new(name): m = bpy.data.materials.get(name) or bpy.data.materials.new(name); return m, N(m)

STEEL, PRIMER = (.46, .44, .41), (.235, .085, .05)
def wear(n, col, nrm, rough, metal, chips, rust, grime, uvm, primer=None, bare=STEEL):
    """stack the shared upper layers on a paint colour; chips/rust/grime are 0..1 masks. Returns colour, roughness, metal"""
    edge = n.ss(chips, .10, .45); core = n.ss(chips, .42, .80)
    c = n.mix(edge, col, primer or PRIMER); c = n.mix(core, c, bare); rc = n.img('rust_color', uvm(3.1), data=False); c = n.mix(rust, c, n.mix(.55, rc, (.16, .060, .026)))
    c = n.mix(n.mul(grime, .8), c, (.030, .026, .022)); r = n.lerp(edge, rough, .62); r = n.lerp(core, r, .34); r = n.lerp(rust, r, .90); r = n.lerp(grime, r, .74); k = n.mul(core, n.f('SUBTRACT', 1., rust, clamp=True))
    return c, r, n.f('MAXIMUM', metal, k) if metal else k

def paint(name, tile, tint, rough=.48, chips=1., rust=1., grime=1., streak=0., relief=1., metal=0., spec=.5, coat=0., scale=None, objcol=False, bevel=0.):
    """painted plate from one tile set"""
    S = scale or SIZE[tile]; meshkit.TILE[name] = S; m, n = new(name); at = lambda k, r=0., o=(0, 0, 0): n.uv(S/k, o, r)
    lay = n.rgb(n.img(tile+'_layers', n.uv())); orm = n.rgb(n.img(tile+'_orm', n.uv())); g = n.rgb(n.img('grunge', at(9.7, .5))); g2 = n.rgb(n.img('grunge', at(2.3, 1.1)))
    raw = n.img(tile+'_color', n.uv(), data=False); base = n.v('MULTIPLY', raw, tuple(t*1./q for t, q in zip(tint, MEAN[tile])))
    if objcol: base = n.v('MULTIPLY', base, n('ShaderNodeObjectInfo', out=1))
    macro = n.lerp(g[0], .80, 1.13); base = n.mix(1., base, n('ShaderNodeCombineColor', macro, macro, macro), 'MULTIPLY')
    ch = n.mul(lay[0], chips); ch = n.f('MAXIMUM', ch, n.mul(n.mul(g2[1], n.ss(g[0], .45, .8)), .55*chips))
    if bevel:
        nb = n('ShaderNodeBevel', bevel, samples=2); d = n.v('DOT_PRODUCT', nb, n('ShaderNodeNewGeometry', out=1), out=1); e = n.ss(d, .985, .86); ch = n.f('MAXIMUM', ch, n.mul(e, n.ss(n.add(g2[0], n.mul(g2[2], .5)), .38, .75, 0., .95*chips)))
    ru = n.mul(lay[1], rust)
    if streak:                                                                         # long rust runs on vertical plate, broken up by a slow mask
        st = n.rgb(n.img('rust_layers', at(3.4, 0., (.37, .11, 0)))); up = n.f('ABSOLUTE', n('ShaderNodeSeparateXYZ', n('ShaderNodeNewGeometry', out=1), out=2)); mk = n.ss(n.rgb(n.img('grunge', at(23., .2)))[0], .60, .86); ru = n.f('MAXIMUM', ru, n.mul(n.mul(st[1], mk), n.ss(up, .5, .2, 0., streak)))
    gr = n.mul(n.add(lay[2], n.ss(g[0], .62, .25, 0., .30)), grime); r0 = n.add(n.mul(n.f('SUBTRACT', orm[1], .45), .5), n.lerp(g2[0], rough-.07, rough+.10))
    c, r, mt = wear(n, base, None, r0, metal, ch, n.sat(ru), n.sat(gr), at, None if rust else tuple(.62*q+.02 for q in tint)); c = n.mix(1., c, n('ShaderNodeCombineColor', orm[0], orm[0], orm[0]), 'MULTIPLY')
    b = n.bsdf(Base_Color=c, Roughness=r, Metallic=mt, Normal=n.nmap(n.img(tile+'_normal', n.uv()), relief), IOR=1.5)
    if coat: b.node.inputs['Coat Weight'].default_value = coat; b.node.inputs['Coat Roughness'].default_value = .08
    b.node.inputs['Specular IOR Level'].default_value = spec; return n.end(b)

def pane(n, ior):
    """reflectance of a thin sheet, equal from both sides (a plain Fresnel node would treat the way out as total reflection)"""
    return n('ShaderNodeFresnel', n.lerp(n('ShaderNodeNewGeometry', out=6), ior, 1/ior))

def jbdface():
    """tiles of the blast deflector: bare aluminium under soot, scuffed crosswise by years of cleaning and exhaust; darkest where the burners hit"""
    m, n = new('jbdface'); P = n('ShaderNodeTexCoord', out=3); q = n('ShaderNodeSeparateXYZ', P).node.outputs; at = lambda a, b, o=0.: n('ShaderNodeCombineXYZ', n.f('MULTIPLY_ADD', q[0], a, o), n.mul(q[1], b), 0.)
    s1, s2, s3, big = n.noise(1., at(7., .42), 5., .62), n.noise(1., at(46., 1.1, 7.), 4., .65), n.noise(1., at(120., 5., 3.), 2., .6), n.noise(1., at(.8, .55, 11.), 3., .55); cell = n('ShaderNodeTexWhiteNoise', n('ShaderNodeCombineXYZ', n.f('FLOOR', n.mul(q[0], 7/4.3)), n.f('FLOOR', n.mul(q[1], 6/11.)), 0.))
    burn = lambda y: n.f('EXPONENT', n.mul(n.add(n.f('POWER', n.mul(n.add(q[0], 2.6), .62), 2.), n.f('POWER', n.mul(n.f('SUBTRACT', q[1], y), .75), 2.)), -1.)); hot = n.f('MAXIMUM', burn(-.55), burn(.55)); t = n.add(n.add(n.mul(s1, .52), n.mul(s2, .34)), n.add(n.mul(big, .34), n.mul(cell, .10))); t = n.ss(n.f('SUBTRACT', t, n.mul(hot, .16)), .46, .86)
    c = n.mix(t, (.030, .029, .028), (.40, .395, .38)); c = n.mix(n.mul(n.ss(s3, .60, .72), n.mul(t, .8)), c, (.62, .61, .59)); c = n.mix(n.mul(hot, n.mul(n.ss(s1, .35, .7), .45)), c, (.115, .070, .045)); r = n.add(n.lerp(t, .74, .40), n.lerp(s2, -.08, .08)); return n.end(n.bsdf(Base_Color=c, Roughness=r, Metallic=n.mul(t, .55), Normal=n('ShaderNodeBump', .25, .004, Height=n.add(s2, s3)), IOR=1.5))

def flat(name, c, rough=.5, metal=0., emit=0., spec=.5, **kw):
    m, n = new(name); b = n.bsdf(Base_Color=c, Roughness=rough, Metallic=metal).node; b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = emit
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return n.end(b.outputs[0])

def unique(name, tile, wet=False):
    """hull and deck: 16K painted maps plus a tiling close-up relief, wear layers and a water film"""
    m, n = new(name); hull = name == 'hull'; u = n.uv(); S = SIZE[tile]; k = (336/S, 64/S, 1) if hull else (336/S, 84/S, 1); at = lambda s, r=0., o=(0, 0, 0): n.uv((336/s, (64 if hull else 84)/s, 1), o, r)
    col = n.img(name+'_color', u, data=False); lay = n.t.nodes.new('ShaderNodeTexImage'); lay = n.img(name+'_layers', u); A = lay.node.outputs[1]; lay.node.image.alpha_mode = 'CHANNEL_PACKED'; L = n.rgb(lay); orm = n.rgb(n.img(name+'_orm', u))
    d = n.img(tile+'_color', n.uv(k), data=False); dl = n.rgb(n.img(tile+'_layers', n.uv(k))); do = n.rgb(n.img(tile+'_orm', n.uv(k))); g = n.rgb(n.img('grunge', at(7.3, .4))); g2 = n.rgb(n.img('grunge', at(1.9, 1.3)))
    f = n.v('MULTIPLY', d, tuple(1/q for q in MEAN[tile])); c = n.mix(.75 if not hull else .62, col, f, 'MULTIPLY')
    pos = n.pos(); z = n('ShaderNodeSeparateXYZ', pos).node.outputs[2]; big = n.noise(.055, pos, 5., .62)
    # a cared-for hull: paint is knocked off by tugs and fenders low down, higher up only here and there
    ch = n.f('MAXIMUM', n.mul(L[0], n.f('MAXIMUM', n.ss(z, 6.5, 1.8, 0., .8), n.ss(big, .60, .70, 0., .5))), n.mul(dl[0], n.ss(n.noise(.11, pos, 4.), .64, .76, 0., .45))) if hull else n.mul(dl[0], .5); ch = n.f('MAXIMUM', ch, n.mul(n.mul(g2[1], n.ss(g[0], .5, .85)), .42)); ru = n.mul(dl[1], .55 if hull else .35)
    if hull: ru = n.f('MAXIMUM', ru, L[1])
    r = n.add(n.mul(orm[1], .82), n.mul(n.f('SUBTRACT', do[1], .5 if hull else .8), .55)); r = n.add(r, n.lerp(g[0], -.05, .07)); c, r, mt = wear(n, c, None, r, 0., n.mul(ch, .9 if hull else .55), n.sat(ru), n.mul(g[2], .10), at, bare=(.150, .072, .036) if hull else STEEL)
    if hull: mt = 0.
    nm = n.v('ADD', n.img(name+'_normal', u), n.v('MULTIPLY', n.v('SUBTRACT', n.img(tile+'_normal', n.uv(k)), (.5, .5, 1.)), (1., 1., 0.) if hull else (2.3, 2.3, 0.)))
    if hull:                                                                           # wet, darker plating just above the water, dry salt higher up
        val = lambda k, v: (lambda o: (setattr(o.node, 'name', k), setattr(o, 'default_value', v), o)[2])(n('ShaderNodeValue'))          # the film sets these for every frame: how high the sea has just been, along the bow and along the rest of the hull
        O = n('ShaderNodeSeparateXYZ', pos).node.outputs; T_ = val('wetT', 0.); lev = n.f('MAXIMUM', n.f('MULTIPLY_ADD', n.add(O[0], -150.), val('wetB', .02), val('wetA', 2.2)), val('wetC', 1.6)); hi = n.f('SUBTRACT', O[2], lev)
        run = n.noise(1., n('ShaderNodeCombineXYZ', n.mul(n.f('SUBTRACT', O[0], O[1]), 2.6), n.f('MULTIPLY_ADD', T_, 2.4, n.mul(O[2], .30)), n.mul(T_, .15)), 4., .62); w = n.ss(n.add(hi, n.add(n.lerp(g[0], -.5, .5), n.lerp(run, 1.9, -1.9))), .9, -.7)          # its upper edge hangs down in runs
        c = n.mix(n.mul(w, .75), c, n.mix(1., c, (.40, .43, .455), 'MULTIPLY')); white = n.mul(n.mul(n.ss(run, .60, .74), n.mul(n.ss(hi, .2, -.5), n.ss(hi, -7., -.8))), val('wetF', .0)); c = n.mix(white, c, (.66, .72, .74)); film, fr = n.mul(w, .92), n.lerp(run, .03, .14)
    else:                                                                              # damp patches along the catapults and in low spots
        w = n.ss(n.add(big, n.mul(L[1], .10)), .585, .66); hf = n.ss(do[0], .93, 1.); w = n.mul(w, n.ss(z, 17., 19.)); c = n.mix(n.mul(w, .5), c, n.mix(1., c, (.45, .45, .46), 'MULTIPLY')); film, fr = n.mul(w, .62), .13
    if not hull: mt = n.f('MAXIMUM', mt, n.mul(L[0], .55))
    b = n.bsdf(Base_Color=c, Roughness=r, Metallic=mt, Normal=n.nmap(nm, 1.), Coat_Weight=film, Coat_Roughness=fr, Coat_IOR=1.333); return n.end(b)

def cloth(name, rough=.92, obj=True, c=(.1, .1, .1), k=.06, relief=.8, dirt=.35, fade=.2, sheen=.14):
    """woven cloth: colour from the object or fixed (three colours = picked per person), faded by sun, stained by grease where hands and deck touch it"""
    meshkit.TILE[name] = 1.; m, n = new(name); info = n('ShaderNodeObjectInfo').node.outputs; rnd = info[5]; at = n('ShaderNodeAttribute', out=1, attribute_name='rest'); w = n('ShaderNodeVectorMath', at, n('ShaderNodeCombineXYZ', n.mul(rnd, 37.), n.mul(rnd, 91.), n.mul(rnd, 53.)), operation='ADD')
    if obj: q = n('ShaderNodeHueSaturation', n('ShaderNodeMath', .485, n.mul(rnd, .03), operation='ADD'), n.lerp(rnd, .74, .96), n.lerp(n.f('FRACT', n.mul(rnd, 7.31)), .60, .92), 1., info[1])
    elif isinstance(c[0], tuple): q = n.mix(n.f('GREATER_THAN', rnd, .45), c[0], c[1]); q = n.mix(n.f('GREATER_THAN', rnd, .78), q, c[2])
    else: q = n.mix(rnd, c, tuple(x*1.35 for x in c))
    big = n.noise(3.4, w, 5., .62); mid = n.noise(11., w, 5., .68); fine = n.noise(75., w, 3., .6); q = n.mix(n.mul(n.ss(big, .45, .70), fade), q, n.mix(.55, q, (.42, .41, .38))); q = n.mix(n.mul(n.ss(fine, .35, .75), .22), q, n.mix(.6, q, (.02, .02, .02)))
    st = n.mul(n.ss(n.add(n.mul(mid, .62), n.mul(big, .38)), .50, .66), n.ss(fine, .25, .6, .45, 1.)); sp = n.ss(n.noise(26., w, 2., .5), .70, .76, 0., .8); st = n.f('MAXIMUM', st, sp); q = n.mix(n.mul(st, dirt), q, (.022, .019, .016))
    b = n.bsdf(Base_Color=q, Roughness=n.lerp(st, rough, rough-.22), Normal=n('ShaderNodeBump', .35, .004, Height=n.noise(48., w, 4., .6), Normal=n.nmap(n.img('cloth_normal', n.uv(1/k)), relief))); b.node.inputs['Sheen Weight'].default_value = sheen; b.node.inputs['Sheen Roughness'].default_value = .4; b.node.inputs['Specular IOR Level'].default_value = .25; return n.end(b)

def aircraft(name, skin, accent=None, trim=(.62, .36, .025), grime=1., rough=.44, tone=(1., 1., 1.), mark=False):
    """unique painted skin (livery.py): colour with squadron mask in alpha, grime, bare metal and grooves, real relief; aged by noise that sticks to the airframe and differs per aircraft"""
    meshkit.TILE[name] = SIZE['skin']; m, n = new(name); u = n('ShaderNodeUVMap', uv_map='UVMap'); tile = lambda k=1.: n('ShaderNodeMapping', n('ShaderNodeUVMap', uv_map='Tile'), (0, 0, 0), (0, 0, 0), (k, k, 1)); col = n.img(skin+'_color', u, data=False); A = col.node.outputs[1]; col.node.image.alpha_mode = 'CHANNEL_PACKED'; D = n.rgb(n.img(skin+'_data', u)); calm = lambda a: a
    if skin == 'f18': q = n('ShaderNodeSeparateXYZ', n('ShaderNodeAttribute', out=1, attribute_name='rest')).node.outputs; rim = n.mul(n.f('COMPARE', q[0], 5.02, 1.68), n.ss(n.f('MULTIPLY_ADD', q[0], .098, n.add(q[2], -3.2752)), -.11, -.05)); D = [D[0], *(n.mul(d, n.f('SUBTRACT', 1., rim)) for d in D[1:])]; calm = lambda a: n.mix(rim, a, (.5, .5, 1.))          # the frames of windscreen and canopy: no plate joints or rivets of the body run across them, and those below fade out
    rnd = n('ShaderNodeObjectInfo').node.outputs[5]; w = n.v('ADD', n('ShaderNodeAttribute', out=1, attribute_name='rest'), n('ShaderNodeCombineXYZ', n.mul(rnd, 61.), n.mul(rnd, 23.), n.mul(rnd, 47.))); big = n.noise(.42, w, 5., .62); mid = n.noise(2.7, w, 6., .66); fine = n.noise(38., w, 4., .62); flow = n.noise(1., n.v('MULTIPLY', w, (.55, 7.5, 7.5)), 6., .68)
    c = n.v('MULTIPLY', col, tone); al = None
    if mark: t = n.img('marks', n('ShaderNodeUVMap', uv_map='Mark'), data=False, ext='CLIP'); c = t; al = n.mul(t.node.outputs[1], n.f('SUBTRACT', 1., n.mul(D[2], .85)))                                    # paint does not fill the grooves
    if accent: c = n.mix(n.ss(A, .60, .85), n.mix(n.ss(A, .25, .45), c, trim), accent)
    k = n.add(n.lerp(big, .86, 1.12), n.lerp(mid, -.09, .09)); c = n.mix(1., c, n('ShaderNodeCombineColor', k, k, n.mul(k, 1.005)), 'MULTIPLY'); c = n.mix(n.ss(big, .52, .72, 0., .20), c, (.40, .41, .41))                                       # sun-bleached fields
    g = n.mul(D[0], n.lerp(mid, .45, 1.35)); g = n.add(g, n.mul(n.ss(flow, .50, .78), n.lerp(big, .05, .55))); g = n.add(g, n.ss(n.add(n.mul(mid, .6), n.mul(fine, .4)), .56, .74, 0., .16)); g = n.sat(n.mul(g, grime)); c = n.mix(n.mul(g, .70), c, n.mix(mid, (.052, .046, .038), (.085, .078, .068)))
    c = n.mix(n.mul(D[2], .62), c, (.022, .021, .020)); b = n.ss(n.add(D[1], n.lerp(fine, -.35, .25)), .30, .55); c = n.mix(b, c, n.mix(fine, (.40, .39, .37), (.60, .59, .57))); r = n.add(n.lerp(fine, rough-.05, rough+.06), n.mul(g, .16)); r = n.add(r, n.lerp(big, .06, -.06)); r = n.lerp(b, r, .34)
    nm = n.v('ADD', n.img(skin+'_normal', u), n.v('MULTIPLY', n.v('SUBTRACT', n.img('skin_normal', tile()), (.5, .5, 1.)), (.28, .28, 0.))); q = n.nmap(calm(nm), .85); q.node.uv_map = 'UVMap'; q = n('ShaderNodeBump', .05, .002, Height=n.noise(5.5, w, 3., .5), Normal=q)                                             # the sheet is never quite flat
    s = n.bsdf(Base_Color=c, Roughness=r, Metallic=b, Normal=q); s.node.inputs['Specular IOR Level'].default_value = .42
    if mark: n.t.links.new(n.mul(al, n.f('SUBTRACT', 1., n.mul(n.ss(n.add(D[1], n.mul(n.f('SUBTRACT', fine, .5), 1.6)), .42, .62), .9))), s.node.inputs['Alpha'])
    return n.end(s)

def burnt(name, a, b, rough=.42, metal=.9, streak=(.7, 26., 26.)):
    """heat-stained engine metal, streaked along the gas flow"""
    m, n = new(name); rnd = n('ShaderNodeObjectInfo').node.outputs[5]; w = n.v('ADD', n('ShaderNodeAttribute', out=1, attribute_name='rest'), n('ShaderNodeCombineXYZ', n.mul(rnd, 31.), n.mul(rnd, 13.), n.mul(rnd, 17.))); f = n.noise(1., n.v('MULTIPLY', w, streak), 6., .7); g = n.noise(5., w, 5., .65); h = n.noise(60., w, 3., .6)
    c = n.mix(n.ss(f, .34, .66), a, b); c = n.mix(n.ss(g, .48, .70, 0., .55), c, (.23, .175, .125)); c = n.mix(n.ss(n.add(n.mul(f, .5), n.mul(g, .5)), .54, .66, 0., .8), c, (.018, .017, .017)); s = n.bsdf(Base_Color=c, Roughness=n.add(n.lerp(g, rough-.08, rough+.16), n.lerp(h, -.05, .05)), Metallic=metal, Normal=n('ShaderNodeBump', .25, .002, Height=n.add(h, f))); return n.end(s)

def lamp(name, c, e): return flat(name, c, .3, emit=e)

def build():
    unique('hull', 'haze'); unique('deck', 'nonskid')
    P = lambda name, tile, tint, **k: paint(name, tile, tint, **k); hz = (.232, .250, .258)
    P('haze', 'haze', hz, streak=.85, bevel=.02); P('haze2', 'haze', (.33, .35, .355), streak=.4); P('edge', 'haze', (.105, .108, .11), rust=1.4); P('ramp', 'steel', (.16, .15, .14), rough=.5, chips=.4); P('inside', 'haze', (.50, .49, .44), rust=.5, grime=.8)
    P('white', 'haze', (.62, .62, .60), rust=.8, grime=.9, streak=.35); P('raft', 'panel', (.66, .66, .64), rust=.3); P('elev', 'haze', (.13, .135, .14)); P('yellow', 'haze', (.62, .36, .025), chips=1.6, bevel=.02); P('red', 'haze', (.42, .028, .020), chips=1.3); P('green', 'haze', (.03, .20, .055)); P('orange', 'haze', (.72, .16, .015), chips=1.3)
    P('greydark', 'haze', (.040, .041, .043), rough=.52, rust=.6); P('nonskid', 'nonskid', (.060, .058, .056), rough=.86, relief=2.); P('anchor', 'haze', (.050, .050, .050), rust=2., chips=1.6, rough=.6); P('jbd', 'jbd', (.095, .070, .052), rough=.68, chips=.7, bevel=.02); P('gun', 'steel', (.045, .045, .047), rough=.38, chips=.4)
    P('cockpit', 'haze', (.060, .066, .070), rough=.58, rust=0., chips=.12, bevel=0., relief=.12, grime=.5); P('seat', 'haze', (.020, .021, .022), rough=.52, rust=0., chips=.4, bevel=0., relief=.12, grime=.5); cloth('coaming', .95, False, (.012, .012, .013), relief=.4, dirt=.1); flat('panelblack', (.016, .016, .017), .42); flat('fitting', (.34, .34, .33), .34, .85); flat('lens', (.02, .04, .10), .02, Coat_Weight=1.); flat('hudgreen', (.10, 1., .25), .5, emit=1.6)
    m, n = new('mfd'); q = n.img('mfd', n('ShaderNodeUVMap'), False); n.end(n.bsdf(Base_Color=(.004, .004, .005), Roughness=.16, Emission_Color=q, Emission_Strength=.16, Coat_Weight=.6, Coat_Roughness=.03))
    m, n = new('console'); q = n.img('console', n('ShaderNodeUVMap'), False); n.end(n.bsdf(Base_Color=q, Roughness=.55, Normal=n('ShaderNodeBump', .25, .001, Height=n('ShaderNodeRGBToBW', q))))
    m, n = new('hudglass'); q = pane(n, 1.5); n.end(n('ShaderNodeMixShader', n.add(n.mul(q, .9), .05), n('ShaderNodeBsdfTransparent', (.80, .95, .84)), n('ShaderNodeBsdfGlossy', (.75, 1., .80), .01)))
    paint('anchorchain', 'steel', (.20, .165, .14), rough=.46, metal=.55, rust=3., grime=1.6, scale=.6); cloth('rope', .92, False, (.30, .25, .165), k=.05, dirt=.5); cloth('ropelight', .9, False, (.55, .52, .45), k=.05, dirt=.45)
    paint('steel', 'steel', (.40, .385, .36), rough=.40, metal=.92, rust=1.2); jbdface(); paint('catplate', 'steel', (.125, .088, .062), rough=.36, metal=.62, rust=1.5, grime=2.2, chips=.5, scale=1.4); paint('track', 'steel', (.115, .108, .10), rough=.40, metal=.8, rust=.9, grime=3.); paint('wire', 'steel', (.10, .095, .09), rough=.44, metal=.85, scale=.3); paint('chain', 'steel', (.34, .32, .30), rough=.42, metal=.9, rust=2., scale=.35); burnt('nozzle', (.30, .27, .235), (.52, .475, .41)); burnt('nozzlering', (.060, .057, .054), (.12, .112, .102), .5); burnt('nozzlein', (.020, .018, .017), (.045, .040, .036), .62, .5); flat('ceramic', (.50, .47, .41), .7)
    P('acframe', 'skin', (.045, .048, .051), rough=.48, chips=.5, relief=.5, rust=0., bevel=0.); P('acgrey', 'skin', (.255, .275, .295), rough=.46, relief=.7, grime=1.35, rust=0., bevel=0.); P('greylight', 'skin', (.40, .415, .42), rough=.42, relief=.5, grime=1.2, rust=0., bevel=0.); P('acwhite', 'skin', (.46, .48, .49), rough=.36, rust=0.); P('heligrey', 'skin', (.155, .166, .175), rough=.50, rust=0., grime=1.4); P('intake', 'skin', (.55, .55, .54), rough=.4, rust=0.); P('blade', 'skin', (.055, .057, .060), rough=.55, rust=0.)
    if os.path.exists(os.path.join(T, 'marks.png')): aircraft('f18mark', 'f18', mark=True, rough=.46)
    if os.path.exists(os.path.join(T, 'f18_color.png')): [aircraft('f18skin'+k, 'f18', c, t) for k, c, t in (('', None, (0, 0, 0)), ('_red', (.20, .010, .010), (.62, .60, .56)), ('_dark', (.014, .015, .017), (.62, .33, .02)), ('_green', (.012, .070, .032), (.60, .58, .52)))]
    P('gearwhite', 'haze', (.60, .60, .57), chips=1.6, rust=.9, grime=1.4, bevel=.015); P('jetwhite', 'skin', (.60, .61, .60), rough=.36, chips=.35, rust=0., grime=2.4, relief=.35, spec=.5)          # landing gear of aircraft: oil and brake dust, never rust
    P('gearyellow', 'haze', (.62, .37, .02), chips=1.7, rust=.9, grime=1.4, bevel=.015); P('olive', 'haze', (.085, .092, .045), chips=.8, rust=.3, scale=1.6)
    flat('chrome', (.72, .72, .70), .12, 1.); flat('brass', (.52, .34, .11), .30, 1.); flat('dark', (.006, .006, .006), .9); flat('grate', (.055, .055, .056), .6, .5); flat('net', (.045, .045, .042), .85); flat('screen', (.03, .22, .12), .2, emit=1.4)
    flat('glassdark', (.004, .005, .006), .05); flat('visor', (.010, .010, .012), .04, Coat_Weight=1., Coat_Roughness=.03); flat('burner', (1., .42, .12), .6, emit=60.)
    lamp('lamp', (1, .80, .52), 3.); lamp('lampwarm', (1, .72, .42), 1.6); lamp('lampedge', (.42, .62, 1.), .35); lamp('lampgreen', (.10, 1., .42), 5.); lamp('lampamber', (1., .58, .10), 9.); lamp('lampred', (1., .045, .02), 1.6); lamp('lampform', (.55, .80, .40), .05)
    # window glass: dark room behind, coated pane; canopy: a thin gold-tinted shell that bends nothing but reflects by Fresnel
    m, n = new('glass'); r = n.noise(.9, n.pos(), 2.); n.end(n.bsdf(Base_Color=(.012, .017, .017), Roughness=.03, IOR=1.52, Specular_Tint=(.80, .95, .92), Normal=n('ShaderNodeBump', .04, .02, Height=r)))
    m, n = new('bridgeglass'); n.end(n('ShaderNodeMixShader', n.sat(n.add(n.mul(pane(n, 1.52), 1.3), .03)), n('ShaderNodeBsdfTransparent', (.52, .62, .59)), n('ShaderNodeBsdfGlossy', (.92, 1., .97), n.lerp(n.rgb(n.img('grunge', n.uv(.5)))[0], .01, .07))))
    m, n = new('canopy'); n.end(n('ShaderNodeMixShader', n.mul(pane(n, 1.5), .55), n('ShaderNodeBsdfTransparent', (.90, .915, .885)), n('ShaderNodeBsdfGlossy', (1., .985, .95), .028)))          # clear acrylic with a breath of smoke; reflections soft, even, and dimmed as by the polarising filter in front of a film camera
    m, n = new('glassedge'); n.end(n('ShaderNodeMixShader', .38, n('ShaderNodeBsdfTransparent', (.72, .84, .80)), n.bsdf(Base_Color=(.30, .38, .37), Roughness=.16)))          # cut and polished edge of the thick pane
    flat('sealant', (.010, .010, .011), .78, Specular_IOR_Level=.22)          # rubber seals and beads round the panes
    m, n = new('rubber'); meshkit.TILE['rubber'] = .5; g = n.rgb(n.img('grunge', n.uv())); n.end(n.bsdf(Base_Color=n.mix(n.ss(g[0], .4, .9, 0., .5), (.012, .012, .012), (.040, .037, .034)), Roughness=n.lerp(g[0], .62, .86)))
    # printed markings and cloth flag
    for name, flag in (('decal', 0), ('flag', 1)):
        m, n = new(name); t = n.img('decal_color', n.uv(), data=False, ext='EXTEND'); a = t.node.outputs[1]
        if flag: s = n('ShaderNodeMixShader', .42, n.bsdf(Base_Color=t, Roughness=.75, Sheen_Weight=.3, Normal=n.nmap(n.img('cloth_normal', n.uv(30.)), .3)), n('ShaderNodeBsdfTranslucent', t)); n.end(s)
        else: n.end(n.bsdf(Base_Color=t, Alpha=a, Roughness=n.lerp(n.rgb(n.img('grunge', n.uv(3.)))[0], .42, .62)))
    m, n = new('hazard'); p = n('ShaderNodeSeparateXYZ', n('ShaderNodeTexCoord', out=3)).node.outputs; w = n.f('FRACT', n.mul(n.add(p[0], p[2]), 5.)); n.end(n.bsdf(Base_Color=n.mix(n.f('GREATER_THAN', w, .5), (.60, .36, .02), (.02, .02, .02)), Roughness=.5))
    m, n = new('tape'); n.end(n.bsdf(Base_Color=(.62, .64, .62), Roughness=.32, Metallic=.35))
    cloth('jersey', fade=.16); cloth('coat', .80, relief=.55, dirt=.60, fade=.30, sheen=.08); cloth('trouser', obj=False, c=((.022, .026, .040), (.050, .047, .040), (.135, .108, .070)), dirt=.40); cloth('glove', .8, False, (.085, .072, .048), dirt=.6); cloth('canvas', .9, False, (.052, .052, .044)); flat('boot', (.012, .011, .010), .42)
    cloth('flight', .85, False, (.060, .064, .040), dirt=.25); cloth('gearolive', .8, False, (.052, .050, .034), relief=.5, dirt=.35); cloth('gearblack', .8, False, (.016, .016, .017), relief=.5); cloth('strap', .75, False, (.115, .100, .068), k=.03, relief=.5); cloth('strapblack', .7, False, (.014, .014, .015), k=.03, relief=.5); flat('black', (.014, .014, .015), .46); flat('eye', (.55, .52, .48), .15); flat('stencil', (.012, .012, .012), .8)
    flat('pilotvisor', (.012, .013, .016), .03, Coat_Weight=1., Coat_Roughness=.02, Coat_Tint=(1., .86, .62, 1.)); meshkit.TILE['pilothelmet'] = 1.; m, n = new('pilothelmet'); g = n.rgb(n.img('grunge', n.uv(3.))); n.end(n.bsdf(Base_Color=n.mix(n.ss(g[0], .45, .9, 0., .35), (.40, .41, .41), (.20, .20, .19)), Roughness=n.lerp(g[0], .30, .55), Coat_Weight=.2, Coat_Roughness=.2))
    meshkit.TILE['cranial'] = 1.; m, n = new('cranial'); g = n.rgb(n.img('grunge', n.uv(3.))); q = n.mix(.18, n('ShaderNodeObjectInfo', out=1), (.30, .29, .26)); q = n.mix(n.ss(g[0], .40, .85, 0., .55), q, (.05, .045, .04)); q = n.mix(n.ss(g[1], .55, .75, 0., .6), q, (.32, .31, .29)); n.end(n.bsdf(Base_Color=q, Roughness=n.lerp(g[0], .38, .62), Coat_Weight=.12, Coat_Roughness=.25))
    m, n = new('skin'); tone = n('ShaderNodeObjectInfo', out=2); fine = n.noise(140., n('ShaderNodeTexCoord', out=3)); q = n.mix(tone, n.mix(fine, (.060, .028, .016), (.105, .052, .032)), n.mix(fine, (.38, .200, .135), (.50, .285, .200))); n.end(n.bsdf(Base_Color=q, Roughness=n.lerp(fine, .40, .56), Subsurface_Weight=.22, Subsurface_Radius=(1., .35, .2), Subsurface_Scale=.012, Normal=n('ShaderNodeBump', .25, .002, Height=n.noise(420., n('ShaderNodeTexCoord', out=3)))))

if __name__ == '__main__':
    build(); bad = [m.name for m in bpy.data.materials if m.node_tree and not any(n.type == 'OUTPUT_MATERIAL' and n.inputs[0].is_linked for n in m.node_tree.nodes)]
    print(len(bpy.data.materials), 'materials,', len(bpy.data.images), 'images, unlinked:', bad); assert not [b for b in bad if b not in ('Material', 'Dots Stroke')]
