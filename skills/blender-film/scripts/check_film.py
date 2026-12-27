"""Tests drawn pictures or a finished film. First numbers, then sheets that somebody has to look at.

    python check_film.py film.mp4 [storyboard.json]      length, black, frozen and flashing pictures, sound that stops, loudness; sheets around every scene change
    python check_film.py work/frames [first last]        missing, broken and black pictures, broken numbers (NaN), flashes
    python check_film.py --prove                         makes a good and a broken film and shows that this test can tell them apart

Needs ffmpeg and numpy. EXR files with several layers are read by OpenImageIO, which Blender brings along:
    blender -b -P check_film.py -- work/frames"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
try: import OpenImageIO as oiio
except ImportError: oiio = None
SMALL = (96, 40)                                        # size of the small grey pictures that are compared

def run(*a, **k): return subprocess.run([str(x) for x in a], capture_output=True, **k)
def grey(path, extra=()):
    d = run('ffmpeg', '-v', 'error', '-nostdin', '-i', path, *extra, '-vf', 'scale=%d:%d:flags=area,format=gray' % SMALL, '-f', 'rawvideo', '-').stdout; return np.frombuffer(d, np.uint8).reshape(-1, SMALL[1], SMALL[0]).astype(np.float32)
def flashes(G, limit=9.):
    """pictures that differ from both neighbours, while the neighbours agree with each other: a wing through the lens, a white or black picture, a broken file"""
    B = G[:, :40, :].reshape(len(G), 5, 8, 8, 12).mean((2, 4)); out = []
    for i in range(1, len(G)-1):
        odd = np.abs(B[i]-(B[i-1]+B[i+1])/2); near = np.abs(B[i+1]-B[i-1]); usual = np.median([np.abs(B[j]-B[j-1]).mean() for j in range(max(1, i-8), min(len(B), i+9)) if j not in (i, i+1)] or [0])
        if odd.mean() > limit and odd.mean() > 1.5*near.mean()+3*usual: out.append(i)
    return out

def film(path, plan=None, sheets=True):
    """-> list of faults"""
    bad = []; note = lambda ok, text: ok or bad.append(text)
    q = json.loads(run('ffprobe', '-v', 'error', '-count_packets', '-show_entries', 'stream=codec_type,width,height,r_frame_rate,nb_read_packets,duration', '-of', 'json', path).stdout or '{}').get('streams', []); v = next((s for s in q if s['codec_type'] == 'video'), None); a = next((s for s in q if s['codec_type'] == 'audio'), None)
    if not v: return ['there is no picture in this file']
    x, y = map(int, v['r_frame_rate'].split('/')); fps = x/y; n = int(v['nb_read_packets']); T = n/fps; print('film      %s x %s, %d pictures, %g a second, %.3f s' % (v['width'], v['height'], n, fps, T))
    with ThreadPoolExecutor(3) as ex:
        G = ex.submit(grey, path); S = ex.submit(run, 'ffmpeg', '-v', 'error', '-nostdin', '-i', path, '-vn', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-')
        L = ex.submit(run, 'ffmpeg', '-hide_banner', '-nostdin', '-i', path, '-vf', 'blackdetect=d=0.08:pix_th=0.04,freezedetect=n=0.0003:d=0.5', *(['-af', 'ebur128=peak=true'] if a else []), '-f', 'null', '-', text=True, errors='replace'); G, S, log = G.result(), np.frombuffer(S.result().stdout, '<f4'), L.result().stderr
    cuts = []
    if plan:
        P = json.load(open(plan, encoding='utf8')) if isinstance(plan, str) else plan; end = P['scenes'][-1]['start']+P['scenes'][-1]['length']; cuts = [round(s['start']*fps) for s in P['scenes'][1:]]; note(n == round(end*fps), 'the plan has %d pictures, the film %d' % (round(end*fps), n))
    span = lambda k: [(float(s), float(e)) for s, e in re.findall(k, log)]; dark = span(r'black_start:([\d.]+) black_end:([\d.]+)'); black = [(s, e) for s, e in dark if s > .3 and e < T-.3]
    note(not black, 'black pictures in the middle at %s s' % ', '.join('%.2f' % s for s, _ in black))
    still = [s for s, e in zip(map(float, re.findall(r'freeze_start: ([\d.]+)', log)), [*map(float, re.findall(r'freeze_end: ([\d.]+)', log)), T]) if not any(b-.3 <= s <= c for b, c in dark)]; note(not still, 'the picture stands still at %s s' % ', '.join('%.2f' % s for s in still))
    f = [i for i in flashes(G) if all(abs(i-c) > 1 for c in cuts)]; note(not f, 'pictures that flash (look at them): %s' % ', '.join('%d (%.2f s)' % (i, i/fps) for i in f[:30]))
    m = G.mean((1, 2)); steps = [(c, abs(m[c]-m[c-1])) for c in cuts if 0 < c < len(m)]; big = [(c, d) for c, d in steps if d > 25]; print('light     largest step at a scene change %.0f of 255' % max(d for _, d in steps) if steps else 'light     scene changes not compared, because no storyboard.json was given'); note(not big, 'light jumps at the scene change at %s s' % ', '.join('%.2f' % (c/fps) for c, _ in big))
    if not a: note(False, 'there is no sound in this file')
    else:
        d = len(S)/48000; note(abs(d-T) < .06, 'the picture lasts %.2f s, the sound %.2f s' % (T, d)); w = 480; R = 10*np.log10((S[:len(S)//w*w].reshape(-1, w)**2).mean(1)+1e-10); k = np.convolve(R, np.ones(5)/5, 'valid')          # loudness every hundredth of a second
        quiet = np.flatnonzero(R < -60); gaps = [g for g in np.split(quiet, np.flatnonzero(np.diff(quiet) > 1)+1) if len(g) > 12 and g[0] > 20 and g[-1] < len(R)-100]; note(not gaps, 'no sound at all from %s s' % ', '.join('%.2f to %.2f' % (g[0]/100, g[-1]/100) for g in gaps))
        fall = [i for i in range(5, len(k)-8) if k[i-5]-k[i+2] > 20 and k[i-5] > -45 and i < len(k)-60]; fall = [i for j, i in enumerate(fall) if j == 0 or i-fall[j-1] > 10]; near = [i for i in fall if any(abs((i+2)/100-c/fps) < .12 for c in cuts)]
        note(not near, 'the sound breaks off at the scene change at %s s' % ', '.join('%.2f' % (i/100) for i in near)); others = [i for i in fall if i not in near]
        if others: print('listen    the sound falls by 20 dB or more within a moment at %s s' % ', '.join('%.2f' % (i/100) for i in others[:20]))
        t = log.split('Summary:')[-1]; I, LRA, peak = (float((re.search(z+r':\s+(-?[\d.]+)', t) or [0, '-99'])[1]) for z in ('I', 'LRA', 'Peak')); print('sound     %.1f LUFS (online platforms want about -14), range %.1f, highest peak %.1f dB' % (I, LRA, peak)); note(peak < -.3, 'peaks at %.1f dB: they will crackle' % peak)
    if sheets:
        out = os.path.join(os.path.dirname(os.path.abspath(path)), 'check'); os.makedirs(out, exist_ok=True); rows = [range(max(0, c-6), max(0, c-6)+12) for c in cuts] or [range(s, s+12) for s in np.linspace(0, max(0, n-13), 8).astype(int)]
        for i in range(0, len(rows), 8):
            part = rows[i:i+8]; p = os.path.join(out, 'rows_%d.jpg' % (i//8+1)); run('ffmpeg', '-v', 'error', '-nostdin', '-y', '-i', path, '-vf', "select='%s',scale=320:-2,tile=12x%d:padding=3" % ('+'.join('eq(n,%d)' % j for r in part for j in r), len(part)), '-frames:v', '1', '-q:v', '3', p)
            print('look at   %s   each row 12 pictures, %s: %s s' % (p, 'the change is in the middle' if cuts else 'from', ', '.join('%.2f' % ((r[6] if cuts else r[0])/fps) for r in part)))
    return bad

def picture(path):
    """-> height x width x colours as light values, whatever the file is"""
    if oiio:
        i = 0; b = oiio.ImageBuf(path)
        while i < b.nsubimages:                         # Blender writes every layer as an own part
            b = oiio.ImageBuf(path, i, 0); names = [c.split('.')[-1] for c in b.spec().channelnames]
            if {'R', 'G', 'B'} <= set(names): return b.get_pixels(oiio.FLOAT)[..., [names.index(c) for c in 'RGB']]
            i += 1
        raise ValueError('no colours in it')
    q = run('ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,pix_fmt', '-of', 'csv=p=0', path, text=True).stdout.strip().split(','); w, h, f = int(q[0]), int(q[1]), q[2]; n = {'gbrapf32le': 4, 'gbrpf32le': 3, 'grayf32le': 1}.get(f)
    d = run('ffmpeg', '-v', 'error', '-nostdin', '-i', path, '-f', 'rawvideo', '-pix_fmt', f if n else 'rgb24', '-').stdout
    return np.frombuffer(d, '<f4').reshape(n, h, w)[:3].transpose(1, 2, 0) if n else np.frombuffer(d, np.uint8).reshape(h, w, 3)/255.

def folder(path, first=None, last=None):
    bad = []; F = {}
    for f in sorted(os.listdir(path)):
        x = re.match(r'(.*?)(\d+)\.(exr|png|tiff?|jpe?g)$', f, re.I)
        if x: F.setdefault(x[1], {})[int(x[2])] = os.path.join(path, f)
    if not F: return ['no pictures in '+path]
    def one(p):
        try:
            if not os.path.getsize(p): raise ValueError('empty file')
            a = picture(p); nan = int((~np.isfinite(a)).any(-1).sum()); a = np.nan_to_num(np.clip(a.mean(-1), 0, 4)); h, w = a.shape; b = a[:h//40*40, :w//96*96].reshape(40, h//40, 96, w//96).mean((1, 3)); return nan, np.sqrt(b)*180, float(a.max())
        except Exception as e: return e
    for name, S in F.items():
        lo, hi = (int(first), int(last)) if last else (min(S), max(S)); lost = [i for i in range(lo, hi+1) if i not in S]; K = sorted(S)
        with ThreadPoolExecutor(6) as ex: R = dict(zip(K, ex.map(one, (S[k] for k in K))))
        broken = [k for k in K if isinstance(R[k], Exception)]; good = [k for k in K if k not in broken]; nan = [k for k in good if R[k][0]]; black = [k for k in good if R[k][2] < .004]; G = np.array([R[k][1] for k in good]); odd = [good[i] for i in flashes(G) if good[i+1]-good[i-1] == 2] if len(G) > 2 else []
        print('%s  %d pictures from %d to %d' % (name or path, len(K), lo, hi))
        for what, l in (('missing', lost), ('cannot be read', broken), ('broken numbers (NaN)', nan), ('completely black', black), ('flash, look at them', odd)): l and bad.append('%s%s: %d, %s%s' % (name, what, len(l), ' '.join(map(str, l[:20])), ' ...' if len(l) > 20 else ''))
    return bad

def prove():
    import tempfile
    D = tempfile.mkdtemp(prefix='check_film_'); W, H, N = 384, 160, 144; x, y = np.meshgrid(np.linspace(0, 6, W), np.linspace(0, 3, H)); V = np.stack([[(90+60*np.sin(x*1.1+t*.05+c)*np.cos(y+t*.03)) for c in (0, .6, 1.2)] for t in range(N)]).transpose(0, 2, 3, 1).astype(np.uint8); r = np.random.default_rng(1); s = np.convolve(r.normal(size=6*48000+99), np.ones(100)/100, 'valid').astype('<f4')*1.5
    def make(name, V, s): open(D+'/s', 'wb').write(s.tobytes()); run('ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '24', '-i', '-', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', D+'/s', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', D+'/'+name, input=V.tobytes()); return D+'/'+name
    plan = dict(scenes=[dict(start=0, length=2), dict(start=2, length=2), dict(start=4, length=2)]); good = film(make('good.mov', V, s), plan, False); assert good == [], good
    B = V.copy(); B[30] = 250; B[70:74] = 0; B[96:] = np.minimum(B[96:]+70., 255); B[110:128] = B[110]; z = s.copy(); z[48000*2:48000*2+24000] = 0; z = z[:48000*5]; bad = film(make('bad.mov', B, z), plan, False)
    for word in ('black pictures', 'stands still', 'flash', 'light jumps', 'breaks off', 'no sound at all', 'the sound 5.00'): assert any(word in b for b in bad), (word, bad)
    os.makedirs(D+'/p'); run('ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-i', '-', D+'/p/f_%03d.png', input=V[:24].tobytes()); assert folder(D+'/p') == [], folder(D+'/p')
    os.rename(D+'/p/f_009.png', D+'/lost.png'); open(D+'/p/f_015.png', 'wb').close(); run('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=%dx%d' % (W, H), '-frames:v', '1', D+'/p/f_020.png'); bad = folder(D+'/p')
    for word in ('missing: 1, 9', 'cannot be read: 1, 15', 'black: 1, 20', 'flash, look at them: 1, 20'): assert any(word in b for b in bad), (word, bad)
    print('PROVED: the good film passes, all planted faults are found. The two films lie in', D)

if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if not A: sys.exit(__doc__)
    if A == ['--prove']: prove(); sys.exit()
    bad = folder(*A) if os.path.isdir(A[0]) else film(*A); [print('FAULT    ', b) for b in bad]; print('%d faults' % len(bad) if bad else 'NO FAULTS FOUND. Now look at the sheets and let a person listen'); sys.exit(bool(bad))
