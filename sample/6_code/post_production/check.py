"""The last test of the finished film, about half a minute. python 6_code/post_production/check.py [folder of the film: 1_video] [folder of the clips] [folder of the shot files]
Length and order of the shots, black end, light across the scene changes, single pictures that flash or things that go through the lens, sound in step with the mix, loudness.
Contact sheets of every scene change go into 8_work/check."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import subprocess, json, re, sys, os, numpy as np
from concurrent.futures import ThreadPoolExecutor as Pool
from PIL import Image
R = HERE+'/'; from layout import CUT; CUT = (*CUT, 12, 13, 14); import stormy
OUT, FF, W, H, FPS = R+'8_work/check/', 'ffmpeg', 480, 201, 24; os.makedirs(OUT, exist_ok=True); bad = []
WANTED = {'2.0061', '2.0062', '2.0063'}                                # the wave that hits the lens
BANG = [(22.95, 23.6), (25.40, 25.9), (28.2, 29.0), (31.9, 32.4), (35.95, 39.2), *((t-.05, t+.6) for t, *_ in stormy.BOLTS)]          # seconds of the mission in which light may jump: missiles, lightning, the explosion
SEEN = {8: '3 198', 12: '54-57', 13: '7-9 47-49 56-58 64-66 88-90 249 452 522 566 612-613 786-787 892-896 1030', 14: '5'}          # fast and right, looked at one by one: through the cloud, into the pilot's display and its zoom, quick turns, lightning, a missile past the lens, the falling bomb, a hill top in front of the lens, out of the cloud above the ship. A new film with other scenes needs its own list
SEEN = {'%d.%04d' % (k, f) for k, v in SEEN.items() for q in v.split() for f in range(int(q.split('-')[0]), int(q.split('-')[-1])+1)}
def wanted(k): s, f = k.split('.'); return k in WANTED or k in SEEN or s == '13' and any(a <= (63+int(f))/24 <= b for a, b in BANG)
def fail(ok, what): ok or (bad.append(what), print('   !!', what))
def pictures(p, n=None): return np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p]+(['-frames:v', str(n)] if n else [])+['-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3)
def sound(p): return np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True).stdout, '<f4').reshape(-1, 2)
def loud(p): t = subprocess.run([FF, '-hide_banner', '-nostdin', '-i', p, '-map', 'a', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[-1]; return [float(re.search(k+r':\s+(-?[\d.]+)', t)[1]) for k in ('I', 'LRA', 'Peak')]
if __name__ == '__main__':
    FD, CL, SH = [os.path.abspath(q)+'/' for q in sys.argv[1:4]]+[R+'1_video/', R+'8_work/5_clips/', R+'8_work/1_raw_ship_pictures/'][len(sys.argv)-1:]; F1, F2 = FD+'carrier_strike_speakers.mp4', FD+'carrier_strike_headphones.mp4'; J = [json.load(open(SH+'shot_%d.json' % k)) for k in CUT]; at = np.cumsum([0]+[j['n'] for j in J]); end = int(at[-1])
    with Pool(8) as ex:
        jobs = [ex.submit(*q) for q in ((pictures, F1), (pictures, F2), (loud, F1), (loud, F2), (sound, F1), (sound, F2), (sound, R+'4_sound/mix/film_stereo.wav'), (sound, R+'4_sound/mix/film_headphones.wav'))]; first = [ex.submit(pictures, CL+'shot_%s.mov' % ('13s' if k == 13 else k), 1) for k in CUT]
        V, V2, L1, L2, A1, A2, B1, B2 = (q.result() for q in jobs); first = [q.result()[0] for q in first]
    def name(f): i = int(np.searchsorted(at, f, 'right'))-1; return '%d.%04d' % (CUT[i], f-at[i])
    print('FILM   %d and %d pictures, sound %.2f and %.2f s, film %.2f s' % (len(V), len(V2), len(A1)/48000, len(A2)/48000, len(V)/FPS)); fail(len(V) == len(V2) == end+72, 'length'); fail(np.array_equal(V, V2), 'the two films differ in the picture'); del V2
    d = max(float(np.abs(q.astype(float)-V[i]).mean()) for q, i in zip(first, at)); print('ORDER  first picture of every shot against its clip: differs by %.1f of 255 at most' % d); fail(d < 4, 'a shot is in the wrong place')
    G = np.concatenate([V[i:i+48].astype(np.float32)@np.array([.2126, .7152, .0722], np.float32) for i in range(0, len(V), 48)]); m = G.mean((1, 2)); dark = [name(i) for i in range(12, end-24) if m[i] < 18 and not 4.2 < (i-1008)/24 < 4.6]; print('BLACK  brightest value after the end %d; dark pictures inside the film: %s' % (V[end:].max(), dark or 'none')); fail(V[end:].max() < 14 and not dark, 'black')
    print('LIGHT  mean brightness around every scene change, | = the change')
    for c, a, b in zip(at[1:-1], CUT, CUT[1:]):
        s = np.abs(np.diff(m[c-9:c+9])); j, s[8] = s[8], 0; near = s[5:12].max(); print('  %2d > %-2d %s | %s   step %.1f, its neighbours up to %.1f' % (a, b, ' '.join('%3.0f' % q for q in m[c-6:c]), ' '.join('%3.0f' % q for q in m[c:c+6]), j, near)); fail(j < max(8, 1.15*near), 'light jumps from %d to %d' % (a, b))          # a jump is a step that its neighbours do not make
    # blocks of the picture that stand out of the picture before and after far more than usual there; fast flights are left out, everything changes in them
    flown = {int(at[i])+f for i, j in enumerate(J) for f in j.get('flown', ())}; B = G[:end, :200].reshape(end, 10, 20, 20, 24).mean((2, 4)); s = np.zeros_like(B); s[1:-1] = np.abs(B[1:-1]-(B[:-2]+B[2:])/2); base = np.median(np.stack([np.roll(s, d, 0) for d in (-6, -5, -4, -3, 3, 4, 5, 6)]), 0)+1.5
    flight = {f for i, k in enumerate(CUT) for f in range(int(at[i]), int(at[i+1])) if f in flown and (f-at[i] < 16 or at[i+1]-f < 16)}; pop = {name(i): int((s[i]/base[i] > 6).sum()) for i in range(12, end-2) if i not in flight}; pop = {k: v for k, v in pop.items() if v >= 25}; print('FLASH  pictures in which an eighth of the picture or more stands out:', {k: v for k, v in pop.items() if not wanted(k)} or 'none', '(%d more where light may jump)' % sum(map(wanted, pop))); fail(all(wanted(q) for q in pop), 'something flashes')
    q = np.abs(m[1:-1]-(m[:-2]+m[2:])/2); f = {name(i+1): round(float(q[i]), 1) for i in range(12, end-3) if q[i] > 14 and not wanted(name(i+1))}; print('       whole picture brighter or darker than both neighbours, more than 14 of 255:', f or 'none')
    for n, A, B, L in (('loudspeakers', A1, B1, L1), ('headphones', A2, B2, L2)):
        x, y = A[48000*7:48000*13].mean(1), B[48000*7:48000*13].mean(1); c = np.fft.irfft(np.fft.rfft(x, 2**20)*np.conj(np.fft.rfft(y, 2**20))); o = int(c.argmax()); o -= 2**20*(o > 2**19); r = np.corrcoef(A[48000*7+max(0, o):][:200000].mean(1), B[48000*7+max(0, -o):][:200000].mean(1))[0, 1]
        print('SOUND  %-12s offset %.1f ms, likeness to the mix %.3f, %.1f LUFS, range %.1f, peak %.1f dB, last tenth %.0f dB' % (n, o/48, r, *L, 20*np.log10(np.abs(A[-4800:]).max()+1e-6))); fail(abs(o) < 480 and r > .97, 'sound'); fail(L[2] < -.3, 'peak')
    for k in range(0, len(CUT)-1, 2):
        im = Image.new('RGB', (8*(W//2+4), 4*(H//2+4)+4))
        for r, c in enumerate(at[1:-1][k:k+2]): [im.paste(Image.fromarray(V[int(c)-8+j]).resize((W//2, H//2), Image.LANCZOS), ((j % 8)*(W//2+4), (r*2+j//8)*(H//2+4)+4*r)) for j in range(16)]
        im.save(OUT+'changes_%d.jpg' % (k//2), quality=92)
    print('FILM OK' if not bad else 'FAULTS: '+', '.join(bad)); sys.exit(bool(bad))
