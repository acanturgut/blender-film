"""Fire, black smoke and dust: feeds blaze.glsl. Started by blaze.py:
blaze sim plan.txt outdir            -> s%04d.zst (all fields of a picture), lights.txt (where it glows), x%04d.f32 (coarse smoke: the shadow it throws in Blender), grid.txt
blaze draw W H job.txt outdir [subs]   -> v%04d.f32 (W*H RGBA premultiplied three times: all smoke, in front of the standing things, in front of the flying pieces; then W*H mean distance), light as in the scene
A .zst file: 16 numbers (nx ny nz cell x0 y0 z0 weight time ...), then four packed lists: soot, heat, dust, fuel (a byte each) of every cell; where the gas came from, two sets, on half the cells; its speed on a quarter of them (half floats)"""
import time, math, struct, zstandard, numpy as np
from card import Card, texture, wipe, stock, fetch, wait, portions, save
F4 = np.float32; half = lambda n: tuple(q//2 for q in n)
def store(path, head, lists):
    pack = zstandard.ZstdCompressor(level=1, threads=-1).compress; q = [np.array(head, F4)]
    for b in lists: k = pack(b); q += [np.array([b.nbytes, len(k)], np.uint64), np.frombuffer(k, np.uint8)]
    save(path, *q)
def load(path):
    """the 16 numbers and the four lists"""
    with open(path, 'rb') as f: head = np.frombuffer(f.read(64), F4); return head, [np.frombuffer(zstandard.ZstdDecompressor().decompress(f.read(k), n), np.uint32) for n, k in (struct.unpack('QQ', f.read(16)) for _ in range(4))]
def noise(n, s):
    """the same random numbers on every computer"""
    a = np.empty(n**3*4, F4); M = 2**64-1
    for i in range(len(a)): s ^= s << 13 & M; s ^= s >> 7; s ^= s << 17 & M; a[i] = (s >> 33) % 255-127
    return texture((n,)*3, 'RGBA16F', a/127, edge='REPEAT')
def simulate(plan, out):
    t0 = time.time(); L = [l.split() for l in open(plan, encoding='utf8') if l.strip()]; num = lambda l: [float(q) for q in l[1:]]; G = num(L[0]); n = tuple(int(q) for q in G[:3]); h, lo = G[3], np.array(G[4:7]); ground = int(G[8]); shift, shock = (G[12:]+[0, 0])[:2]          # grid nx ny nz h x0 y0 z0 wind ground eps fade seed [seconds since the blast] [shock wave]
    v, v1, v2, v3, d, d1 = (texture(n, 'RGBA16F') for _ in range(6)); sw = texture(n, 'R16F'); A = [texture(half(n), 'RGBA16F') for _ in range(3)]; S, ps, bs, ms = [n], [], [], []
    while not any(q % 2 for q in S[-1]) and min(S[-1]) >= 8: S.append(half(S[-1]))
    for q in S: ps.append(texture(q, 'R32F')); bs.append(texture(q, 'R32F')); ms.append(texture(q, 'R8'))
    cells = n[0]*n[1]*n[2]; small = tuple(q//4 for q in n); O, OA, OB, OV, OC = stock(cells, np.uint32), stock(cells//4, np.uint32), stock(cells//4, np.uint32), stock(cells//32+4, np.uint32), stock(cells//16)
    c = Card('blaze', N=noise(64, 88172645463325252), ground=ground); state = lambda t, dt: struct.pack('4f4i4fi3f', *lo, h, *n, int(shock), dt, G[7], t, G[9], ground, G[10], G[11], shift)
    def box(a, b): i = [max(0, math.floor((a[k]-lo[k])/h)) for k in range(3)]; s = [min(n[k], math.ceil((b[k]-lo[k])/h))-i[k] for k in range(3)]; return (i, s) if min(s) > 0 else None
    walls = [num(l) for l in L if l[0] == 'solid']; charges = np.array([num(l) for l in L if l[0] == 'charge'] or [[0]*7+[9e9]+[0]*7]); B = stock(np.c_[charges[:, :3], charges[:, 0]*0, charges[:, 3:6], charges[:, 6], charges[:, 8:11], charges[:, 0]*0, charges[:, 11:15]].astype(F4)); gone = np.zeros(len(charges), bool)          # solid x0 x1 y0 y1 z0 z1 until      charge x y z rx ry rz speed second vx vy vz heat fuel soot dust
    u = state(0, .005); c('start', n, u=u, v=v, d=d); c('start', n, u=u, v=v1, d=d1); wipe(half(n), *A); wipe(n, sw); [wipe(q, a, b) for q, a, b in zip(S, ps, bs)]; standing, phase, t, kept, lights = -1, 0., 0., 0, []
    def relax(l, k):
        for i in range(k*2): c('relax', ((S[l][0]+1)//2, *S[l][1:]), p=ps[l], b=bs[l], m=ms[l], n=S[l], odd=i & 1)
    F = []
    for l in L:          # frame picture steps dt keep     e x0 y0 z0 x1 y1 z1 radius soot vx vy vz pull heat fuel dust swirl
        if l[0] == 'frame': F.append((int(l[1]), int(l[2]), float(l[3]), l[4] == '1', []))
        elif l[0] == 'e': F[-1][4].append(num(l))
    for frame, steps, dt, keep, em in F:
        em = np.array(em or np.zeros((0, 16))); E = stock(np.c_[em[:, :3], em[:, 6], em[:, 3:6], em[:, 7:]].astype(F4)) if len(em) else None; r = em[:, 6:7]*1.6; boxes = [(k, box(a, b)) for k, (a, b) in enumerate(zip(np.minimum(em[:, :3], em[:, 3:6])-r, np.maximum(em[:, :3], em[:, 3:6])+r))]
        for _ in range(steps):
            on = [w for w in walls if w[6] > t]
            if len(on) != standing:
                standing = len(on); wipe(n, ms[0])
                for w in on:
                    q = box(w[0:6:2], w[1:6:2])
                    if q: c('fill', q[1], m=ms[0], o=(*q[0], 0))
                for l in range(1, len(S)): c('shrink', S[l], m=ms[l-1], o=ms[l])
            now = np.nonzero(~gone & (charges[:, 7] < t+dt*.5))[0]; gone[now] = True; old = phase; phase += dt/min(.05+.12*(t+shift), .5); u = state(t, dt)
            for q, o in ((v, v3), (d, d1)): c('back', n, u=u, v=v, q=q, o=v1, s=1.); c('back', n, u=u, v=v, q=v1, o=v2, s=-1.); c('correct', n, u=u, v=v, q=q, f=v1, r=v2, o=o); wait()
            c('force', n, u=u, v=v3, d=d1, vt=v, m=ms[0], vo=v1, dn=d, sw=sw); wait()
            for k in now:
                p, r, q = charges[k, :3], charges[k, 3:6]*2.6, None; q = box(p-r, p+r)
                if q: c('ignite', q[1], u=u, m=ms[0], B=B, v=v1, d=d, o=(*q[0], int(k)), z=float((~gone).sum()*4.7+3+charges[k, 7]*31))
            for k, q in boxes:
                if q: c('splat', q[1], u=u, E=E, v=v1, d=d, o=(*q[0], k))
            c('dive', n, u=u, v=v1, sw=sw, o=bs[0])
            for _ in range(2):          # the pressure, from the fine grid to the coarse ones and back
                for l in range(len(S)-1): relax(l, 2); c('down', S[l+1], p=ps[l], b=bs[l], m=ms[l], bo=bs[l+1], po=ps[l+1], n=S[l])
                relax(len(S)-1, 24)
                for l in range(len(S)-2, -1, -1): c('up', S[l], q=ps[l+1], m=ms[l], p=ps[l], n=S[l+1]); relax(l, 2)
                wait()
            c('project', n, u=u, v=v1, p=ps[0], m=ms[0], o=v2)
            for k, s in ((0, 0.), (1, .5)): c('carry', half(n), u=u, c=A[k], v=v2, o=A[2], fresh=int(math.floor(phase+s) > math.floor(old+s))); A[k], A[2] = A[2], A[k]
            v, v2 = v2, v; t += dt; wait()
        if not keep: continue
        u = state(t, dt); c('dump', n, u=u, d=d, v=v, O=O); wait(); c('dump2', half(n), u=u, d=d, v=v, A=A[0], B=A[1], OA=OA, OB=OB, OV=OV); wait(); c('coarse', small, u=u, d=d, v=v, O=OC); m = math.sin(math.pi*(phase % 1))**2
        store('%s/s%04d.zst' % (out, frame), [*n, h, *lo, m, t]+[0]*7, [fetch(b, np.uint32)[:k] for b, k in ((O, cells), (OA, cells//4), (OB, cells//4), (OV, cells//32))])
        q = fetch(OC)[:cells//16].reshape(*small, 4); H = 4*h; save('%s/x%04d.f32' % (out, frame), q[..., 0]+.5*q[..., 1]); at = np.argwhere(q[..., 2] > .004); e = q[..., 2][tuple(at.T)].astype(float)*H**3; b = at//max(1, round(14/H)); kept += 1          # what glows, gathered in blocks of 14 metres
        for k in np.unique(b, axis=0): i = (b == k).all(1); lights.append('%d %.2f %.2f %.2f %.2f\n' % (frame, *((at[i]+.5)*H*e[i][:, None]).sum(0)/e[i].sum()+lo, e[i].sum()) if e[i].sum() > 1 else '')
        print('picture %d  t %.3f  %.0fs' % (frame, t, time.time()-t0), flush=True)
    open(out+'/lights.txt', 'w').write(''.join(lights)); open(out+'/grid.txt', 'w').write('%d %d %d %g %g %g %g\n' % (*n, h, *lo)); print('sim', *n, 'pictures', kept, '%.0fs' % (time.time()-t0), flush=True)
def draw(W, H, jobs, out, subs):
    t0 = time.time(); D = texture((128,)*3, 'RGBA8', edge='REPEAT'); O, OZ = stock(W*H*12), stock(W*H); c = Card('blaze', D=D, O=O, OZ=OZ); c('knead', (128,)*3, o=D); have = path = None; cut = lambda n, f: texture(n, f, edge='CLAMP_TO_BORDER')
    for l in open(jobs, encoding='utf8'):          # name fields.zst depth.f32|- seed   then 48 numbers: shift(3) e0 f0 u0 tan0 e1 f1 u1 tan1 sun(3) sunE(3) sky(3) ground(3) haze(3) sigma soot dust glow shutter lite bend, then five for every lamp
        name, file, z, seed, *a = l.rstrip('\n').split('\t'); a = np.array(a, float); s = lambda i: a[i:i+3]; full = lambda q, w=0.: [*q, w]
        if file != path:
            path = file; hd, X = load(path); n = tuple(int(q) for q in hd[:3]); h, k = half(n), half(half(n)); b = tuple((q+7)//8 for q in n)
            if n != have: have = n; F, A, B, V = cut(n, 'RGBA8'), cut(h, 'RGBA16F'), cut(h, 'RGBA16F'), cut(k, 'RGBA16F'); X2, X4, L1 = cut(h, 'RG16F'), cut(k, 'RG16F'), cut(h, 'R16F'); L2, L4, E4, G1, G2 = (cut(k, 'RGBA16F') for _ in range(5)); M, M2 = cut(b, 'R8'), cut(b, 'R8'); wipe(k, G1)
            for i, (t, q, kernel) in enumerate(((F, n, 'load'), (A, h, 'load2'), (B, h, 'load2'), (V, k, 'load2'))): c(kernel, q, I=stock(X[i]), o=t); wait()
            del X
        lamps = a[45:45+(len(a)-45)//5*5]; q = np.array([full(hd[4:7]+s(0), hd[3]), [0]*4, full(s(3), a[43] if len(a) > 43 else 1), full(s(6)), full(np.cross(s(6), s(9)), a[12]), full(s(9)), full(s(13), a[44] if len(a) > 44 else 0), full(s(16)), full(np.cross(s(16), s(19)), a[22]), full(s(19)), full(s(23)), full(s(26)), full(s(29)), full(s(32)), full(s(35), a[38]), a[39:43], [hd[7], H/W, float(seed), subs]], F4); q[1] = np.array([*n, len(lamps)//5], np.int32).view(F4); q = q.tobytes()
        Z = np.zeros(W*H*2, F4) if z == '-' else np.fromfile(z, F4)
        if Z.size != W*H*2: raise SystemExit('depth has the wrong size: '+z)
        c('thin', h, F=F, o=X2); c('thin2', k, X=X2, o=X4); wait(); c('sunlight', h, q=q, X=X2, o=L1); wait(); c('skylight', k, q=q, X=X4, o=L2); wait(); c('lamplight', k, q=q, X=X4, B=stock((lamps if len(lamps) else np.zeros(5)).astype(F4)), o=L4); wait(); c('ember', k, q=q, F=F, o=E4); c('blocks', b, F=F, o=M2, n=n); c('grow', b, a=M2, o=M); wait()
        for i in range(140):
            c('spread', k, q=q, a=(G1, G2)[i & 1], X=X4, E=E4, o=(G2, G1)[i & 1])
            if i % 20 == 19: wait()
        Z = stock(Z); portions(H, lambda y, m: c('march', (W, m), q=q, F=F, A=A, B=B, V=V, L1=L1, L2=L2, L3=G1, L4=L4, M=M, Z=Z, tile=(0, y, W, H), nb=b), 8); save('%s/%s.f32' % (out, name), fetch(O), fetch(OZ)); print(name, '%.1fs' % (time.time()-t0), flush=True)
def main(a):
    if len(a) > 2 and a[0] == 'sim': simulate(*a[1:3])
    elif len(a) > 4 and a[0] == 'draw': draw(int(a[1]), int(a[2]), a[3], a[4], float(a[5]) if len(a) > 5 else 6.)
    else: raise SystemExit(__doc__)
