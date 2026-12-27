"""The storyboard: finished deck film + mission in boxes as one flight of 96 s, with scene numbers and the radio written under it, and the board of all scenes. Made before anything is drawn in full, so that the story can still change.
python 6_code/scenes/mission_join.py [video] [board]  ->  8_work/storyboard/storyboard_speakers.mp4, storyboard_headphones.mp4, storyboard_board.jpg
Pictures: 0-1007 from the finished film in 1_video, then 8_work/storyboard/b0000.jpg ... and black."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import font          # HERE: the project folder
import sys, os, re, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import mission as X
FF = 'ffmpeg'; W, H, N0, NM = 1920, 804, 1008, int(X.LEN*X.FPS); DONE = HERE+'/1_video/carrier_strike_headphones.mp4'
from scene_map import FILM, SCENES
SAY = dict(m1=('GHOST ONE', "Ghost flight, on me. Target's on the island."), m2=('CARRIER', "Ghost One, target confirmed. You're cleared hot."), m3=('GHOST ONE', 'Rolling in!'), m4=('GHOST TWO', 'That gap is way too small!'), m5=('GHOST ONE', 'Burners! Going vertical!'), m6=('GHOST ONE', 'There it is ...'), m7=('GHOST TWO', 'They see us! Missile! Missile!'), m8=('GHOST ONE', 'Break left! Flares! Flares!'), m9=('GHOST TWO', 'Did you just roll around a missile?!'), m10=('GHOST ONE', 'Locked ... weapon away!'), m11a=('GHOST ONE', 'Three ...'), m11b=('GHOST ONE', 'Two ...'), m11c=('GHOST ONE', 'One.'), m12=('GHOST TWO', 'Direct hit! Wooo!'), m13=('CARRIER', 'Target destroyed! I say again, target destroyed!'), m14=('GHOST ONE', "Ghost flight ... let's go home."), m15=('DECK', 'On the ball, Ghost One. Looking good.'), r14=('CARRIER', 'Welcome home, Ghost.'))
ss = lambda a, b, x: float(X.ss(a, b, x))
F = lambda s, bold=True: ImageFont.truetype(*font('stencil' if bold else 'plain', s))
def spoken():
    """start and end of every radio line, as mission_sound.py plays them"""
    import wave; src = open(HERE+'/6_code/sound/mission_sound.py').read(); L = eval(re.search(r'^LINES = (\{.*?\})', src, re.M)[1]); d = lambda n: (lambda w: w.getnframes()/w.getframerate())(wave.open('%s/4_sound/radio/%s.wav' % (HERE, n))); return [(n, 42+t, 42+t+d(n)) for n, t in L.items()]
def plate(size, draw):
    """text with a soft shadow -> colour, alpha, ready to lay over a picture"""
    im = Image.new('L', size, 0); draw(ImageDraw.Draw(im)); a = np.asarray(im, np.float32)/255; sh = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32)/255; return a[..., None], np.clip(sh*1.5, 0, .75)[..., None]
def lay(p, pl, x, y, k=1., col=(255, 255, 255)):
    a, s = pl; h, w = a.shape[:2]; r = p[y:y+h, x:x+w]; r *= 1-s*k; r += (np.array(col, np.float32)-r)*a*k
def label(n, name, what, boxes):
    def d(q): q.text((8, 4), str(n), font=F(66), fill=255); w = q.textlength(str(n), font=F(66)); q.text((22+w, 6), name, font=F(38), fill=255); q.text((22+w, 45), what+('' if not boxes else '   \u00b7   BOX VERSION'), font=F(19, False), fill=205)
    return plate((820, 80), d)
def sub(who, text):
    def d(q): f, g = F(23), F(27, False); a, b = q.textlength(who+'  ', font=f), q.textlength(text, font=g); x = 550-(a+b)/2; q.text((x, 13), who, font=f, fill=190); q.text((x+a, 6), text, font=g, fill=255)
    return plate((1100, 48), d)
def project(P, m):
    """a place in the mission's world -> pixel, half size of one metre"""
    E, D, U, Z = (q[0] for q in X.camera(m)); d = np.asarray(P, float)-E; z = d@D; k = Z/18*W/2/max(z, 1e-3); return W/2+d@np.cross(D, U)*k, H/2-d@U*k, k, z
def corners(q, x, y, r, col, w=2, l=.38):
    for a in (-1, 1):
        for b in (-1, 1): q.line([(x+a*r, y+b*r*(1-l*2)), (x+a*r, y+b*r), (x+a*r*(1-l*2), y+b*r)], fill=col, width=w)
def grey(p, m, j=0.):
    """the infrared eye's picture without its signs; j: how much the lines still jump"""
    g = p[..., 0]*.30+p[..., 1]*.59+p[..., 2]*.11; r = np.random.default_rng(int(m*1000)); g = np.clip((g-28)*1.22, 0, 255)+r.normal(0, 5., g.shape); g[::3] *= .86
    if j > 0: s = (np.sin(np.arange(len(g))*.9+m*400)*40*j).astype(int); g = np.stack([np.roll(a, b) for a, b in zip(g, s)])
    return np.clip(g, 0, 255)
def infrared(p, m, j=None):
    """what the targeting camera sees: grey, sharp, with a lock"""
    g = grey(p, m, ss(4.86, 4.70, m) if j is None else j); x, y, k, _ = project((X.TX, 0, X.TZ+9), m); im = Image.fromarray(g.astype(np.uint8)).convert('RGB'); q = ImageDraw.Draw(im); c = (232, 240, 232); q.line([(W/2-300, H/2), (W/2-44, H/2)], fill=c, width=2); q.line([(W/2+44, H/2), (W/2+300, H/2)], fill=c, width=2); q.line([(W/2, H/2-210), (W/2, H/2-34)], fill=c, width=2); q.line([(W/2, H/2+34), (W/2, H/2+210)], fill=c, width=2)
    corners(q, W/2, H/2, 330, c, 3, .06); lock = m > 5.36; blink = int(m*16) % 2 == 0
    if m > 4.98: r_ = min(max(k*24, 26)*(1+1.6*(1-ss(4.98, 5.36, m))), 270); corners(q, x, y, r_, (255, 70, 50) if lock else c, 4 if lock else 2)
    q.text((120, 90), 'IR   WHITE HOT', font=F(34), stroke_width=2, stroke_fill=(16, 20, 18), fill=c); q.text((120, 130), 'ZOOM  %dx' % max(1, round(float(X.camera(m)[3][0])/56)), font=F(34), stroke_width=2, stroke_fill=(16, 20, 18), fill=c); q.text((W-420, 90), 'GHOST ONE', font=F(34), stroke_width=2, stroke_fill=(16, 20, 18), fill=c); q.text((W-420, 130), 'RANGE  %.1f km' % ((6.5-(m-4.7)*.25)), font=F(34), stroke_width=2, stroke_fill=(16, 20, 18), fill=c); q.text((W-420, 170), 'LASER ARMED', font=F(34), stroke_width=2, stroke_fill=(16, 20, 18), fill=c)
    if lock and blink: q.text((W/2-58, H/2+236), 'LOCK', font=F(72), stroke_width=2, stroke_fill=(16, 20, 18), fill=(255, 70, 50))
    return np.asarray(im, np.float32).copy()
def seeker(p, m):
    """the missile looks at the leader"""
    k = ss(23.95, 24.15, m)*ss(25.08, 24.94, m)
    if k <= 0: return p
    x, y, s, z = project(X.Lead.at(X.W(m))[0][0]+np.array([0, 0, 0.]), m)
    if z < 1: return p
    im = Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)); q = ImageDraw.Draw(im); j = 6*(1-ss(24.2, 24.8, m)); r = max(s*9, 30); x += j*math.sin(m*90); y += j*math.cos(m*77); corners(q, x, y, r, (255, 60, 40), 3); int(m*14) % 2 == 0 and q.text((x+r+12, y-r), 'SEEKER LOCK', font=F(26), fill=(255, 60, 40)); return p*(1-k)+np.asarray(im, np.float32)*k
def box(n):
    """mission picture n with everything that is laid over it"""
    m = n/X.FPS
    if m >= 51: return np.zeros((H, W, 3), np.float32)
    p = np.asarray(Image.open('%s/8_work/storyboard/b%04d.jpg' % (HERE, n)).convert('RGB'), np.float32).copy()
    if 4.695 < m < 5.86: p = infrared(p, m)
    p = seeker(p, m)
    for a, b, c, d, col in ((2.26, 2.56, 2.72, 3.02, (214, 220, 228)), (46.22, 46.56, 46.70, 47.02, (255, 246, 226))): k = ss(a, b, m)*ss(d, c, m); p = p*(1-k)+np.array(col, np.float32)*k if k else p
    return p*ss(51.0, 50.55, m)
def reader(f, a, b):
    """pictures a to b of a film"""
    r = subprocess.Popen([FF, '-v', 'error', '-i', f, '-vf', "select='between(n,%d,%d)',scale=in_color_matrix=bt709:in_range=tv" % (a, b), '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    for _ in range(b-a+1): q = r.stdout.read(W*H*3); assert len(q) == W*H*3, f; yield np.frombuffer(q, np.uint8).reshape(H, W, 3).astype(np.float32)
    r.stdout.close(); r.wait()
def pictures():
    o = reader(DONE, 0, N0+5)
    for _ in range(N0): yield next(o)
    for n in range(NM):
        p = box(n)
        if n < 6: k = ss(-1, 6, n); p = next(o)*(1-k)+p*k                 # the last film pictures melt into the first boxes
        yield p
def video():
    L = {n: label(n, a, b, 12 <= n < 24) for n, t, a, b in SCENES}; S = [(a, b, sub(*SAY[n])) for n, a, b in spoken()]; T = [t for _, t, _, _ in SCENES]+[96.]; out = HERE+'/8_work/mission_picture.mp4'
    e = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE); c = 0
    for i, p in enumerate(pictures()):
        t = i/24; j = max(k for k in range(len(SCENES)) if T[k] <= t+1e-6)
        if SCENES[j][0] < 24: lay(p, L[SCENES[j][0]], 34, H-100, .92*ss(0, .15, t-T[j]+.05)*ss(0, .15, T[j+1]-t))
        for a, b, q in S:
            if a <= t <= b+.25: lay(p, q, (W-1100)//2, H-150, ss(a, a+.08, t)*ss(b+.25, b+.1, t))
        e.stdin.write(np.clip(p+.5, 0, 255).astype(np.uint8).tobytes()); c += 1
    e.stdin.close(); assert e.wait() == 0 and c == 2304, c
def sound():
    for n, a in (('speakers', 'stereo'), ('headphones', 'headphones')):
        a = '%s/4_sound/mix/film_%s.wav' % (HERE, a); q = '%s/8_work/storyboard/storyboard_%s.mp4' % (HERE, n); subprocess.run([FF, '-v', 'error', '-y', '-i', HERE+'/8_work/mission_picture.mp4', '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-t', '96', '-movflags', '+faststart', q], check=True); print(q, '%.0f MB' % (os.path.getsize(q)/1e6))
SHOW = {12: (.3, 1.75, 2.2), 13: (3.75, 5.2, 5.6), 14: (6.7, 8.6, 9.6), 15: (11.2, 13.4, 14.2), 16: (17.1, 18.4, 19.7), 17: (22.1, 22.9, 23.04), 18: (24.25, 25.5, 28.1), 19: (30.3, 31.6, 32.4), 20: (33.5, 34.7, 35.6), 21: (36.0, 36.55, 38.6), 22: (40.8, 42.6, 44.2), 23: (47.9, 49.3, 50.4)}
def board():
    """all scenes on one sheet: the finished ones small, the new ones with three pictures each"""
    A = 40; w = 616; h = round(w*H/W); G = 10; cw = 3*w+2*G; TW = 2*cw+3*A; fw = (TW-2*A-5*G)//6; fh = round(fw*H/W); R1 = 2*(fh+58); y0 = 150; R2 = 6*(h+74); im = Image.new('RGB', (TW, y0+R1+70+R2+50), (17, 20, 24)); q = ImageDraw.Draw(im); q.text((A, 34), 'GHOST FLIGHT  -  ALL SCENES', font=F(76), fill=(245, 245, 245)); q.text((A+cw+A, 58), '1 to 11 are finished pictures. 12 to 23 are the new mission as boxes. 24 is black: guitars and sea ring out.', font=F(30, False), fill=(170, 178, 188))
    f = DONE; T = [t for t, _, _ in FILM]+[41.6]
    for i, (t, n, what) in enumerate(FILM): m = t+(T[i+1]-t)*.52; p = Image.fromarray(next(reader(f, round(m*24), round(m*24))).astype(np.uint8)).resize((fw, fh), Image.LANCZOS); x, y = A+(i % 6)*(fw+G), y0+(i//6)*(fh+58); im.paste(p, (x, y+44)); q.text((x, y), str(i+1), font=F(44), fill=(255, 190, 60)); q.text((x+46, y+6), n, font=F(32), fill=(235, 235, 235)); q.text((x+46+q.textlength(n, font=F(32))+12, y+13), what, font=F(19, False), fill=(150, 158, 168))
    for i, (n, ms) in enumerate(SHOW.items()):
        _, t, name, what = next(s for s in SCENES if s[0] == n); t1 = next(s[1] for s in SCENES if s[0] == n+1); x, y = A+(i % 2)*(cw+A), y0+R1+70+(i//2)*(h+74); q.text((x, y), str(n), font=F(60), fill=(255, 190, 60)); q.text((x+66, y+4), name, font=F(44), fill=(245, 245, 245)); q.text((x+66+q.textlength(name, font=F(44))+18, y+17), what+'   (%.1f s)' % (t1-t), font=F(26, False), fill=(165, 173, 183))
        for j, m in enumerate(ms): im.paste(Image.fromarray(np.clip(box(round(m*24)), 0, 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), (x+j*(w+G), y+56))
    im.save(HERE+'/8_work/storyboard/storyboard_board.jpg', quality=92); print('board', im.size)
if __name__ == '__main__':
    miss = [n for n in range(NM) if n/24 < 51 and not os.path.exists('%s/8_work/storyboard/b%04d.jpg' % (HERE, n))]; assert not miss, ('missing pictures', miss[:5], len(miss)); a = sys.argv[1:] or ['video', 'sound', 'board']; [dict(video=video, sound=sound, board=board)[q]() for q in a]
