"""What the displays draw over the mission: the pilot's infrared eye with zoom and lock, first on the display in the cockpit while the camera dives into it, then as the whole picture until it melts into the real view (4.29-5.95 s), and the lock of the missile (23.95-25.08 s). Works on the finished colours of shot 13; every other picture goes through untouched.
python 6_code/post_production/screen.py <in.mov> <out.mov>          python 6_code/post_production/screen.py test <in.mov> <first> <last> <out folder>          -> these pictures as d%04d.jpg"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, os, math, subprocess, functools, numpy as np
R = HERE; from PIL import Image, ImageFilter
import mission_join as J, stormy
X, ss = J.X, J.ss; W, H, FF, FIRST, N = 1920, 804, 'ffmpeg', 63, 1056
WIDE = R+'/8_work/5_clips/display_wide.png'          # picture 114 through a lens 2.4 times wider (6_code/tools/wide_display.py): what the display shows above and below
CW, CH = 2304, 1920; BOX = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])*W/2.
UP = np.array([.14, 0, .56])/math.hypot(.14, .56); RIGHT = np.array([0, -1., 0]); MID = np.array([5.78, 0, 2.58])-.232*RIGHT+.100*UP+.0172*np.cross(RIGHT, UP)          # the left display of hornet.cockpit, in the jet's own metres
def glass(m):
    """its corners in the picture, its middle, its width as a share of the picture; the camera stays in the cockpit here"""
    A = X.RIGS; X.RIGS = A[:1]; e, f, u, z = (q[0] for q in X.camera(m)); X.RIGS = A; r = np.cross(f, u); o = []
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1), (0, 0)): p = X.body(X.Lead, X.W(m), MID+(RIGHT*a+UP*b)*.0635)[0]-e; k = z/18*W/2/(p@f); o.append((W/2+p@r*k, H/2-p@u*k))
    o = np.array(o); return o[:4], o[4], (np.linalg.norm(o[1]-o[0])+np.linalg.norm(o[2]-o[3]))/2/W
def lens(im, out, src):
    """the source with its places src at the pixels out"""
    A = [q for (x, y), (u, v) in zip(out, src) for q in ((x, y, 1, 0, 0, 0, -u*x, -u*y), (0, 0, 0, x, y, 1, -v*x, -v*y))]; return np.asarray(im.transform((W, H), Image.PERSPECTIVE, np.linalg.solve(np.array(A, float), np.asarray(src, float).ravel()), Image.BICUBIC), np.float32)
def raw(clip, a, n=1):
    return np.frombuffer(subprocess.run([FF, '-v', 'error', '-ss', '%.5f' % max(0, (a-FIRST-.25)/24), '-i', clip, '-fps_mode', 'passthrough', '-frames:v', str(n), '-vf', 'scale=in_color_matrix=bt709:in_range=tv', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'], capture_output=True).stdout, '<u2').reshape(n, H, W, 3).astype(np.float32)/257
@functools.lru_cache(1)
def canvas(clip):
    """the first infrared picture, and round it the same view through the wide lens"""
    p = raw(clip, 114)[0]; a = Image.open(WIDE).convert('RGB').resize((round(W*2.4), round(H*2.4)), Image.LANCZOS); x, y = (a.width-CW)//2, (a.height-CH)//2; a = J.grey(np.asarray(a.crop((x, y, x+CW, y+CH)), np.float32), 4.7); x, y = (CW-W)//2, (CH-H)//2; g = J.grey(p, 4.7); c = a[y:y+H, x:x+W]; a = np.clip((a-c.mean())*g.std()/c.std()+g.mean(), 0, 255); a[:y] *= 1-.80*np.array([ss(0, 330, y-i) for i in range(y)])[:, None]          # the high sky is cold: dark
    d = lambda n: np.minimum(np.arange(n), np.arange(n)[::-1]); w = np.clip(np.minimum(d(H)[:, None], d(W)[None])/70., 0, 1)[..., None]; a = np.repeat(a[..., None], 3, 2); a[y:y+H, x:x+W] = a[y:y+H, x:x+W]*(1-w)+J.infrared(p, 114/24, 0)*w; return a
def dive(p, n, clip):
    """the display changes from the radar to the infrared eye, grows, and comes to rest as the whole picture"""
    on = {103: .35, 104: .12, 105: .8}.get(n, 1.); j = ss(107.5, 103, n); a = canvas(clip)
    if j > 0: a = np.stack([np.roll(q, int(s), 0) for q, s in zip(a, np.sin(np.arange(CH)*.021+n*2.4)*110*j)])
    a = Image.fromarray(a.astype(np.uint8)); white = Image.new('L', (256, 256), 255); L = np.zeros((H, W, 3), np.float32); M = np.zeros((H, W, 1), np.float32); A = M; T = np.linspace(n-.18, n+.18, 13 if n < 108 else 45); s1 = glass(112/24)[2]; small = None
    for t in T:
        q, mid, s = glass(t/24); k = ((s if t < 112 else s1*1.43**(t-112))**-6+1)**(-1/6); w = ss(109.5, 113.6, t); Q = mid*(1-w)+w*np.array([W/2, H/2])+k*((q-mid)/s*(1-w)+BOX*w)          # glued to the glass at first, then to the picture; never bigger than it
        if small is None: f = min(1, k*1.3); small = a.resize((round(CW*f), round(CH*f)), Image.LANCZOS)
        c = lens(white, q, (BOX/W+.5)*256)[..., None]/255; A = np.maximum(A, c); M += c/len(T); L += lens(small, Q, (BOX+[CW/2, CH/2])*f)*c/len(T)
    halo = np.asarray(Image.fromarray(np.clip(L, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), np.float32)
    if on == 1: p = p.copy(); p[..., 1] = np.where(A[..., 0] > 0, np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2])), p[..., 1])          # the green page is gone, also behind the blurred edges
    return p*(1-on*M)+on*(L+halo*.12*(1-w)*(1-M))
def draw(p, n, clip):
    """p: picture with values 0-255, n: number of the picture in the mission"""
    m = n/24; k = stormy.infra(m)
    if 102 < n < 114: return dive(p, n, clip)
    if k > 0: return p*(1-k)+J.infrared(p, m, 0)*k
    return J.seeker(p, m) if 23.9 < m < 25.1 else p
def main(src, dst):
    a = subprocess.Popen([FF, '-v', 'error', '-i', src, '-vf', 'scale=in_color_matrix=bt709:in_range=tv', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-'], stdout=subprocess.PIPE); b = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', '%dx%d' % (W, H), '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuv444p10le', '-qscale:v', '4', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', dst], stdin=subprocess.PIPE); c = 0
    while True:
        q = a.stdout.read(W*H*6)
        if len(q) < W*H*6: break
        n = FIRST+c; m = n/24
        if 102 < n < 114 or stormy.infra(m) > 0 or 23.9 < m < 25.1: q = (np.clip(draw(np.frombuffer(q, '<u2').reshape(H, W, 3).astype(np.float32)/257, n, src), 0, 255)*257).astype('<u2').tobytes()
        b.stdin.write(q); c += 1
    b.stdin.close(); assert b.wait() == 0 and c == N, c; print(dst, c, 'pictures')
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        clip, a, b, out = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; os.makedirs(out, exist_ok=True)
        for i, p in enumerate(raw(clip, a, b-a+1)): Image.fromarray(np.clip(draw(p, a+i, clip), 0, 255).astype(np.uint8)).save('%s/d%04d.jpg' % (out, a+i), quality=93)
    else: main(sys.argv[1], sys.argv[2])
