"""Thin smoke and small lights: feeds wisp.glsl. Started by wisps.py:   wisp W H jobs.txt outdir [samples]
jobs.txt has one line for every picture: name, job.bin, depth.f32 or - (divided by tabs); the job.bin is written by wisps.py. -> name.f32: three layers W*H*4, then the depth of the smoke W*H"""
import time, numpy as np
from card import Card, HERE, texture, stock, fetch, portions, save
def main(a):
    W, H, out, subs = int(a[0]), int(a[1]), a[3], float(a[4]) if len(a) > 4 else 6.; t0 = time.time(); F4 = np.float32
    try: q = np.fromfile(HERE+'/8_work/simulations/jets/vapour.bin', F4)
    except OSError: raise SystemExit('8_work/simulations/jets/vapour.bin is missing: run 02_run_simulations.py jets')
    n = tuple(int(x) for x in q[:3]); V = texture(n, 'R32F', q[9:], edge='CLAMP_TO_BORDER'); D = texture((128,)*3, 'RGBA8', edge='REPEAT'); tw, th = (W+15)//16, (H+15)//16
    I, O, OZ = stock(tw*th*768, np.uint32), stock(W*H*12), stock(W*H); c = Card('wisp', D=D, V=V, I=I, O=O, OZ=OZ, W4=(tw, th, 0, 0)); c('knead', (128,)*3, o=D)
    for l in open(a[2], encoding='utf8'):
        name, job, z = l.rstrip('\n').split('\t'); d = np.fromfile(job, np.uint8); n = d[256:268].view(np.int32); at = np.cumsum([272, n[0]*112, n[1]*64, n[2]*112]); assert at[3] == len(d), 'job has the wrong size: '+job
        h = d[:272].copy(); f = h.view(F4); f[54] = subs; f[56:59], f[60:63] = q[3:6], q[6:9]; s, li, jet = (stock(d[i:j].view(F4) if j > i else 28) for i, j in zip(at, at[1:])); Z = np.zeros(W*H*3, F4) if z == '-' else np.fromfile(z, F4); assert Z.size == W*H*3, 'depth has the wrong size: '+z; Z = stock(Z); q_ = dict(h=h.tobytes(), s=s, l=li)
        c('sort', (tw, th), **q_); portions(H, lambda y, k: c('draw', (W, k), jet=jet, Z=Z, tile=(0, y, W, H), **q_), 16); save('%s/%s.f32' % (out, name), fetch(O), fetch(OZ)); print(name, *n, '%.1fs' % (time.time()-t0), flush=True)
