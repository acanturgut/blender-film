"""Clouds over the sea and the storm over the island: feeds clouds.glsl. All files are plain 32-bit numbers, rows from the top.
  clouds plates W H sky.f32 params.txt cams.txt outdir [samples]      the sky as a backdrop -> c%04d.f32 (W*H*4)
  clouds frames W H sky.f32 params.txt cams.txt outdir [samples]      shot 1, inside the clouds: light and what gets through. z%04d.f32 beside the output (depth, coverage of the scene) puts the clouds in front of it and behind it
  clouds pano W H sky.f32 params.txt out.f32            all-round picture (W*H*3)
  clouds shadow N metres sky.f32 params.txt out.f32            how much sun reaches places at sea level (N*N)
  clouds storm plates W H sky.f32 params.txt cams.txt outdir samples shade.f32 [zdir]      -> W*H*4 sky, then W*H*4 air in front of the scene (light, clearness)
  clouds storm pano W H sky.f32 params.txt out.f32 hole shade.f32 [x y z]   |   clouds storm shadow N metres sky.f32 params.txt out.f32 hole shade.f32
params: sun direction (3), sun light (3), ambient (3), drift (2), seed, coverage, base, top. cams: picture, then two of (place, forward, right, up), tan of half the view, seconds; storm: also radius of the hole, share of the gorge sun, fire, flash place (3), flash power, rain. shade: nx ny x0 y0 cell, then for both suns the height under which a place lies in the shadow of the mountains; zdir: z%04d.f32 (near, far) in metres along the view"""
import os, time, math, numpy as np
from card import Card, texture, stock, fetch, portions, save
F4 = np.float32; read = lambda p: np.fromfile(p, F4); row = lambda *q: [float(x) for x in q]+[0.]*(4-len(q))
def main(a):
    bad = a[0] == 'storm'; a = a[bad:]; mode, t0 = a[0], time.time(); W = int(a[1]); H = W if mode == 'shadow' else int(a[2]); sky = read(a[3]); pr = [float(q) for q in open(a[4]).read().split()]; h = int(round(math.sqrt(sky.size/6))); par = lambda *q: np.array(q, F4).tobytes()
    P = [row(*pr[:3]), row(*pr[3:6]), row(*pr[6:9]), row(*pr[9:13]), row(pr[13], pr[14], mode != 'frames')]+[row(0)]*5; tab = np.zeros(5+2, F4); tab[:2] = 1
    if bad:
        el, gz = math.radians(58), math.radians(38+98.2); tab = read(a[8 if mode == 'plates' else 7]); nx, ny = int(tab[0]), int(tab[1])          # the gorge sun, turned like the sky
        P[5:] = row(0 if mode == 'plates' else a[6], 0, 0, 1), row(*a[8:11]) if mode == 'pano' and len(a) > 10 else row(0, 0, 75), row(math.cos(el)*math.cos(gz), math.cos(el)*math.sin(gz), math.sin(el)), row(235, 205, 165), row(tab[2], tab[3], 1/(tab[4]*nx), 1/(tab[4]*ny))
    size = int(tab[0]), int(tab[1]); S = texture((2*h, h), 'RGBA32F', np.concatenate([sky.reshape(-1, 3), np.ones((sky.size//3, 1), F4)], 1), edge='REPEAT'); S.extend_mode_y('EXTEND'); Q = texture(size, 'RG32F', tab[5:].reshape(2, -1).T); B, D = (texture((128,)*3, 'RGBA16F', edge='REPEAT') for _ in range(2))
    c = Card('clouds', dict(STORM=int(bad)), B=B, D=D, S=S, Q=Q); c('gen', (128,)*3, c=par(*P), t=B, d=D); O = stock(W*H*dict(pano=3, shadow=1).get(mode, 4))
    def image(kernel, out, z, **q): portions(H, lambda y, n: c(kernel, (W, n), c=par(*P), O=O, sz=(W, H, z, y), **q)); save(out, *(fetch(b) for b in (O, q.get('O2')) if b))
    if mode in ('plates', 'frames'):
        O2 = stock(W*H*4) if bad else None; none = stock(4); zd = a[9] if len(a) > 9 else a[6] if mode == 'frames' and not bad else None
        for l in open(a[5]):
            v = [float(q) for q in l.split()]; n = int(v[0]); m = par(*(row(*v[1+3*i:4+3*i]) for i in range(8)), row(v[25], H/W, n, a[7] if len(a) > 7 else 8)); P[3][0] = pr[9]+15*v[26]; zf = '%s/z%04d.f32' % (zd, n); Z = none
            if bad: P[5], P[6] = row(v[27], v[28], v[29], v[34]), row(*v[30:34])
            if zd and (bad or os.path.exists(zf)): z = read(zf); assert z.size == W*H*2, 'depth has the wrong size: '+zf; Z = stock(z)
            image('plate' if bad else 'frame', '%s/c%04d.f32' % (a[6], n), int(Z is not none) if bad or mode == 'frames' else 2, m=m, Z=Z, **(dict(O2=O2) if bad else {}))
    else: image(mode, a[5], int(a[2]) if mode == 'shadow' else 0)
    print('storm' if bad else 'clouds', mode, W, H, '%.1fs' % (time.time()-t0), flush=True)
