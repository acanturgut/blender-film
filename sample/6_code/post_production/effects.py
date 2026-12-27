"""Postproduction, step 2: light effects in EffectCraft. Clean frames in, one ProRes 4444 XQ clip per shot out, and a project that opens in the app
python 6_code/post_production/effects.py [shots=1,2,..] [still=5/30,7/50] [out=<folder>] [cpu=1] [save=1: only the project carrier_effects.ecproj, into out]
Everything happens in real light (32 bit, linear): glow, red halation of film, blue anamorphic streaks, sun rays, camera shake on the hits, then log, crispness, grain and the film curve."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE, OCIO; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os, json, math, subprocess, numpy as np, functools
import grade as G, layout, blaze, isle_post, mission as M
PL, FR = HERE+'/8_work/4_plates', os.environ.get('SHOTS', HERE+'/8_work/1_raw_ship_pictures'); W, H, FPS = 1920, 804, 24; SUNS = {13: blaze.SUN}; SUN = np.array([-.484074, .83844, .25038]); CUT = (*layout.CUT, 12, 13, 14); B0 = 63/24          # the island begins at this second of the mission
G.LOOK[13] = dict(G.LOOK[13], ev=tuple((t-B0, v) for t, v in isle_post.EV), wb=5600); J = {k: json.load(open('%s/shot_%d.json' % (FR, k))) for k in CUT if os.path.exists('%s/shot_%d.json' % (FR, k))}
#         glow, halation, streaks, sun rays, hits (second, pixels), rumble (second, pixels)
FX = {1: dict(glow=1., hal=1., streak=1.1, rays=0., hits=((4.50, 6),), rumble=((0, .3), (4.5, .3), (4.6, 1.2), (6, .4))),
      2: dict(glow=.8, hal=.7, streak=.35, rays=0., hits=((1.50, 7), (2.56, 15), (3.30, 5)), rumble=((0, 0), (4.5, 0))),
      3: dict(glow=1.2, hal=1., streak=.6, rays=.8, hits=(), rumble=((0, 0), (2.25, 0))),
      4: dict(glow=1., hal=1.1, streak=.9, rays=0., hits=((1.55, 4),), rumble=((0, 0), (2.25, 0))),
      5: dict(glow=1.3, hal=1.5, streak=1.6, rays=0., hits=((.75, 10),), rumble=((0, 0), (.74, 0), (.84, 1.5), (2.25, .5))),
      6: dict(glow=1.2, hal=1.1, streak=.8, rays=1., hits=(), rumble=((0, .5), (2.25, .5))),
      7: dict(glow=1., hal=1.3, streak=1.4, rays=0., hits=((.17, 6), (1.93, 7)), rumble=((0, .5), (1.5, .7), (1.95, 1.8), (2.7, .4), (3.75, .2))),
      8: dict(glow=1., hal=.9, streak=.7, rays=.7, hits=((7.95, 6),), rumble=((0, 0), (7.2, 0), (8.2, 1.8), (9., .4), (11., 0))),
      9: dict(glow=.9, hal=.7, streak=.35, rays=.4, hits=((2.30, 3),), rumble=((0, 0), (4.5, 0))), 10: dict(glow=1.1, hal=1., streak=.7, rays=.5, hits=(), rumble=((0, 0), (2.25, 0))),
      11: dict(glow=1.1, hal=1.1, streak=1., rays=0., hits=(), rumble=((0, .5), (2.25, .5))),
      12: dict(glow=1., hal=.9, streak=.8, rays=.4, hits=(), rumble=((0, .2), (.3, 1.6), (2.6, 1.6))), 14: dict(glow=1.1, hal=1., streak=.8, rays=.5, hits=((M.TRAP-46.625, 13), (M.TRAP-46.625+.34, 5)), rumble=((0, .8), (2.4, .8), (2.6, 2.), (3.6, .3), (4.4, 0)))}
# the flight over the island, in seconds of the mission: missile leaves the tube, bursts at a flare, the second one bursts behind the jet, bomb goes, the blast wave reaches the camera, tanks and lorries go up one after the other
FX[13] = dict(glow=1.05, hal=1.1, streak=.6, rays=.35, hits=tuple((m-B0, p) for m, p in ((M.SHOT1+.04, 6), (25.50, 7), (28.36, 13), (M.DROP+.04, 4), (37.04, 20), (37.42, 6), (37.70, 6), (38.02, 7), (38.32, 8), (38.70, 6))), rumble=tuple((m-B0, p) for m, p in ((2.62, 1.6), (4.5, 1.), (4.7, 0), (5.86, 0), (6.4, 1.), (10., 1.4), (16.4, 1.5), (16.7, 2.4), (19., 1.6), (20.6, .3), (21.7, 0), (22.9, .1), (23.05, 1.8), (24.1, .9), (25.6, 1.2), (30., 1.1), (32.2, 1.2), (33.2, .9), (35., .8), (35.1, 0), (36.9, .2), (37.1, 3.2), (38.4, 1.4), (39.6, .8), (40.8, 1.9), (44., .9), (46.6, .5))))
X, Z = [], 1.                                             # Z: picture width / 1920, for large stills
def do(c, **p): X.append(dict(command=c, params=p))
def comp(n, k, **q): do('comp.new', name=n, width=W, height=H, frameRate=FPS, duration=J[k]['n']/FPS, background=[0, 0, 0], **q)
def layer(item, mode=None, opacity=None):
    do('layer.addItem', item=item, time=0); layer.n = 0
    if mode: do('layer.setBlendMode', mode=mode)
    if isinstance(opacity, dict): [do('prop.addKey', path='transform/opacity', time=t, value=v) for t, v in opacity.items()]
    elif opacity is not None: do('layer.setTransform', prop='opacity', value=opacity)
def fx(name, **v):
    layer.n += 1; do('effect.apply', effect=name)
    for a, b in v.items():
        if a in ('blurriness', 'radius'): b *= Z
        a = 'effects/#%d/%s' % (layer.n, a.replace('__', '/'))
        if isinstance(b, dict): [do('prop.addKey', path=a, time=t, value=x) for t, x in b.items()]
        else: do('prop.set', path=a, value=b)
gain = lambda r, g, b: dict(channels=1, red__redExposure=r, green__greenExposure=g, blue__blueExposure=b, bypassLinearLight=True)
def sun(k): S = SUNS.get(k, SUN); return {f/FPS: (lambda q: (lambda z: [.5+float(S@q['right'])/z/q['tan']/2, .5-float(S@q['up'])/z/q['tan']/2*W/H])(max(float(S@q['fwd']), .02)))({a: np.array(b) for a, b in q.items() if a in ('fwd', 'right', 'up', 'tan')}) for f, q in enumerate(J[k]['frames'])}
def noise(n, seed, hz):
    """smooth random movement between -1 and 1"""
    r = np.random.default_rng(seed); t = np.arange(n)/FPS*hz; g = r.uniform(-1, 1, int(t[-1])+4); i = t.astype(int); u = t-i; u = u*u*(3-2*u); return g[i]*(1-u)+g[i+1]*u
def swing(t):
    """a hit: the camera gives way within two pictures, swings back once and is still again after half a second"""
    return np.where(t > 0, np.exp(-np.maximum(t, 0)/.16)*np.sin(2*math.pi*2.6*np.maximum(t, 0)), 0)/.505
@functools.lru_cache(None)
def moves(k):
    """second, shift, turn in degrees, and how much larger the picture has to be so that no edge shows"""
    n = J[k]['n']; t = np.arange(n)/FPS; a = np.interp(t, *zip(*FX[k]['rumble'])); x, y, r = (a*noise(n, 100*k+i, hz) for i, hz in enumerate((5.5, 6., 4.)))
    for h, p in FX[k]['hits']: q = p*swing(t-h+.02); x += .35*q; y -= q; r += .10*q
    y = y*.8; r = r*.012; z = np.maximum(np.abs(x)/W, np.abs(y)/H)*2+np.abs(np.radians(r))*W/H; z = np.array([z[max(0, i-10):i+11].max() for i in range(n)]); w = np.hanning(23)[1:-1]; z = np.convolve(np.pad(z, 10, "edge"), w/w.sum(), "valid"); return t, x, y, r, z
def shake(k):
    """soft kicks and a little life while engines burn. The picture is larger where it moves; at a seam both scenes have the same size"""
    t, x, y, r, z = moves(k); i, d = CUT.index(k), np.clip(np.arange(len(t))/14, 0, 1); d = 1-d*d*(3-2*d); z0 = z
    if i: z = np.maximum(z, max(z0[0], moves(CUT[i-1])[4][-1])*d)
    if i+1 < len(CUT): z = np.maximum(z, max(z0[-1], moves(CUT[i+1])[4][0])*d[::-1])
    s = 1+z+.0008; assert (np.abs(y)+np.abs(np.radians(r))*W/2 <= (s-1)*H/2+.02).all() and (np.abs(x)+np.abs(np.radians(r))*H/2 <= (s-1)*W/2+.02).all(), 'an edge would show in scene %d' % k; return t, x, y, r, 100*s
def meet(k, own):
    """a value over the shot. Where the camera flies from one scene to the next, both sides meet halfway, like an eye that gets used to the light; own(shot, second) is the scene's own value"""
    n, i, new = J[k]['n'], CUT.index(k), set(J[k].get('flown', ())); v = np.array([own(k, f/FPS) for f in range(n)], float); s = lambda u: u*u*(3-2*u)
    a = next((f for f in range(n) if f not in new), 0) if i else 0; b = next((f for f in range(n) if n-1-f not in new), 0) if i+1 < len(CUT) else 0
    if a: p = CUT[i-1]; v[:a] += (own(p, J[p]['n']/FPS)-v[0])/2*(1-s(np.arange(a)/a))
    if b: v[n-b:] += (own(CUT[i+1], 0)-v[-1])/2*s(np.arange(1, b+1)/b)
    return {f/FPS: float(v[f]) for f in range(n)} if np.ptp(v) > 1e-6 else float(v[0])
def rays(k):
    """sun rays only while the sun is in front of the camera; behind it their centre would jump across the picture"""
    u = np.clip([(SUNS.get(k, SUN)@np.array(q['fwd'])-.05)/.25 for q in J[k]['frames']], 0, 1); return {f/FPS: 16*FX[k]['rays']*float(v*v*(3-2*v)) for f, v in enumerate(u)} if u.max() > 0 and FX[k]['rays'] else {}
def build(shots, still=False):
    do('file.projectSettings', bitDepth=32, workingSpace='srgb', linearize=True); item = 0
    for k in shots:
        n = J[k]['n']; at = lambda what, m, c=0: meet(k, lambda q, t: c+m*FX[q][what]); B, HOT, L = 'S%d frames' % k, 'S%d highlights' % k, 'S%d light' % k
        do('file.import', paths=['%s/s%d_0000.exr' % (PL, k)], sequence=True, frameRate=FPS); p = 's%d_[0000-%04d].exr' % (k, n-1); do('file.interpretFootage', alpha='ignore', colorProfile='srgb', linearLight=True, frameRate=FPS)
        comp(B, k); layer(p); fx('Exposure', **gain(*(meet(k, lambda q, t: np.log2(G.white(G.LOOK[q]['wb'])[c])) for c in range(3)))); fx('Exposure', bypassLinearLight=True, master__exposure=meet(k, lambda q, t: np.interp(t, *zip(*G.LOOK[q]['ev']))))
        comp(HOT, k); layer(B); fx('Levels', inBlack=1.15, inWhite=2., clipToOutputBlack=1, clipToOutputWhite=0)
        comp(L, k); layer(B, opacity=at('glow', -6, 100)); layer(B, 'Add', at('glow', 3.6)); fx('Gaussian Blur', blurriness=16, repeatEdge=True); layer(B, 'Add', at('glow', 2.4)); fx('Gaussian Blur', blurriness=90, repeatEdge=True)
        layer(HOT, 'Add', at('glow', 5)); fx('Gaussian Blur', blurriness=300, repeatEdge=True)
        layer(HOT, 'Add', at('hal', 9)); fx('Gaussian Blur', blurriness=22, repeatEdge=True); fx('Exposure', **gain(0, -2.3, -4.2))
        layer(HOT, 'Add', at('streak', 5.5)); fx('Gaussian Blur', blurriness=520, dimensions=1); fx('Gaussian Blur', blurriness=3, dimensions=2); fx('Exposure', **gain(-1.5, -.55, .2))
        layer(HOT, 'Add', at('streak', 3.5)); fx('Gaussian Blur', blurriness=130, dimensions=1); fx('Gaussian Blur', blurriness=1.5, dimensions=2); fx('Exposure', **gain(-.9, -.35, .1))
        if rays(k): layer(HOT, 'Add', rays(k)); fx('Gaussian Blur', blurriness=45, repeatEdge=True); fx('Fast Radial Blur', center=sun(k), amount=88); fx('Gaussian Blur', blurriness=5, repeatEdge=True); fx('Exposure', **gain(.05, -.12, -.45))
        comp('Shot %d' % k, k, shutterAngle=180, motionBlurSamples=16); layer(L); fx('Motion Tile', outputWidth=108, outputHeight=108, mirrorEdges=True); t, x, y, r, s = shake(k)
        for i in range(n): [do('prop.addKey', path='transform/'+a, time=float(t[i]), value=b) for a, b in (('position', [W/2+float(x[i]), H/2+float(y[i])]), ('rotation', float(r[i])), ('scale', [float(s[i])]*2))]
        do('layer.setSwitch', switch='motionBlur', value=True)
        if k == 1 and n > 2: [do('prop.addKey', path='transform/opacity', time=a, value=b) for a, b in ((0, 0), (.125, 16), (.25, 50), (.375, 84), (.5, 100))]
        do('layer.newAdjustment', name='Film'); layer.n = 0; fx('OCIO Color Space Transform', source=3, destination=2); fx('Unsharp Mask', amount=16, radius=48); fx('Unsharp Mask', amount=55, radius=1.1)
        fx('Add Grain', preset=1, tweaking__intensity=.42, tweaking__size=.8, color__monochromatic=False, color__saturation=.25, animation__randomSeed=k); fx('Apply Color LUT', lut=HERE+'/5_projects/film_curve_light.cube')
def run(a, **q): r = subprocess.run(['effectcraft-cli']+a, capture_output=True, text=True, **q); assert r.returncode == 0, (r.stderr+r.stdout)[-1500:]; return r.stdout+r.stderr
if __name__ == '__main__':
    o = dict(q.split('=') for q in sys.argv[1:]); still = [tuple(map(int, s.split('/'))) for s in o['still'].split(',')] if 'still' in o else []; shots = sorted({k for k, f in still}) or (list(map(int, o['shots'].split(','))) if 'shots' in o else list(CUT)); out = o.get('out', HERE+'/8_work/5_clips'); os.makedirs(out, exist_ok=True); TMP = HERE+'/8_work/temporary'; os.makedirs(TMP, exist_ok=True); name = out+'/carrier_effects.ecproj' if 'save' in o else TMP+'/effects_%s.ecproj' % '_'.join(map(str, shots))
    build(shots); open(TMP+'/effects.json', 'w').write(json.dumps(X)); gpu = [] if 'cpu' in o else ['--gpu']; run(['--empty', '--save-as', name, '--json', 'run', '--commands', TMP+'/effects.json']); print(name, len(X), 'commands'); 'save' in o and sys.exit()
    for k, f in still: print(run(['--project', name]+gpu+['render-frame', '--comp', 'Shot %d' % k, '--frame', str(f), '--out', '%s/s%d_%04d.png' % (out, k, f)])[-200:])
    if not still:
        for k in shots: print([l for l in run(['--project', name]+gpu+['render', '--comp', 'Shot %d' % k, '--out', '%s/shot_%d.mov' % (out, k), '--format', 'prores', '--prores', '4444xq']).splitlines() if 'timing' in l or 'warn' in l.lower()])
