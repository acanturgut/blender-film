"""Makes the folder `sample` and the big downloads out of the complete project folder. Only for the computer on which the film was made: the complete folder has 82 GB.
    python tools/make_sample.py <carrier-strike-video-sample> <folder for the downloads>              everything, some minutes
    python tools/make_sample.py <carrier-strike-video-sample> <folder for the downloads> texts        only the folder `sample`
Every file needs a place in PLACES: in the repository, in a download, or at home, with the reason. A file without a place stops the script, so nothing is forgotten and nothing slips out.
The project folder is only read. Afterwards the script looks into every file, also into packed ones, for the name of the person and for keys."""
import hashlib, io, json, os, re, sys, urllib.parse, zipfile, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
import public_texts
sys.stdout.reconfigure(line_buffering=True); REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SAMPLE = REPO+'/sample'; SITE = 'https://github.com/acanturgut/blender-film'; TAG = 'sample-1'; FROM = '%s/releases/download/%s/' % (SITE, TAG)
HOME = os.path.expanduser('~')

HERE = 'sample'                                         # small enough for the repository
PLACES = [                                              # the first line that fits counts
    (r'(.*/)?\.DS_Store|.*__pycache__.*', 'home: of the computer, not of the film'),
    (r'8_work/README\.md|8_work/1_raw_ship_pictures/shot_\d+\.json', HERE),
    (r'8_work/.*', 'home: drawn pictures and simulations, the scripts make them again'),
    (r'5_projects/carrier_sound/.*', 'home: 06_make_sound.py makes it again in four minutes'),
    (r'4_sound/(waves/.*\.mp3|effects/from_recordings/(wave_\w+|bow_rush_loop)\.wav)', 'home: made with ElevenLabs, may be heard in a film but not given away as single sounds'),
    (r'4_sound/radio/takes/.*', 'home: raw takes of the voices'),
    (r'.*\.(md|py|glsl|html|json|txt|c)|2_guides/.*|6_code/.*|9_making_of/(\w+/)?\w+\.jpg', HERE),
    (r'1_video/carrier_strike_small\.mp4', 'film_small'), (r'1_video/\w+\.mp4', 'film'), (r'1_video/stills/\w+\.png', 'stills'),
    (r'3_game_models/.*', 'models'), (r'4_sound/.*', 'sound'), (r'7_textures/.*', 'textures'), (r'5_projects/.*', 'projects'), (r'9_making_of/.*', 'making_of')]
PARTS = {                                               # name of the ZIP (films stay single files, so that nobody has to unpack them), what it is for
    'film_small': (None, 'the film to watch now'),
    'film': (None, 'the film in best quality, once with 3D sound for headphones, once for loudspeakers'),
    'stills': ('stills.zip', '22 pictures out of the film, 3840 x 1608'),
    'models': ('game_models.zip', '24 files with ships, aircraft, vehicles, people and a base, as GLB and FBX with textures'),
    'sound': ('sound.zip', 'songs, effects, radio voices, real recordings and the finished mixes'),
    'textures': ('textures.zip', 'paint, rust, badges and sky, needed to draw or build anything'),
    'projects': ('projects.zip', 'ship and jets as a Blender file, the colours of the film, effects and cut, needed to draw any scene'),
    'making_of': ('making_of.zip', 'the two earlier films, the film made of boxes, tests')}
place = lambda p: next((w for r, w in PLACES if re.fullmatch(r, p)), None)

def content(root, p):
    """the bytes of a file, without the place on the computer where it was made"""
    b = open('%s/%s' % (root, p), 'rb').read()
    if p.endswith(('.ecproj', '.fcproj')): b = b.replace(root.encode(), b'/carrier-strike-video-sample')
    if p.endswith('.blend'): b = b.replace(HOME.encode(), bytes(len(HOME)))          # as long as before: the file remembers the last open folder
    return b

def make_texts(root, F):
    """the part that lies in the repository, with links to the downloads where a file is not here"""
    single = {p: FROM+os.path.basename(p) for p, w in F.items() if w in PARTS and p.endswith('.mp4')}; left = dict(public_texts.CHANGES); n = 0
    for p, w in F.items():
        if w != HERE: continue
        b = open('%s/%s' % (root, p), 'rb').read()
        if p.endswith(('.md', '.html')):
            s = b.decode('utf8')
            for old, new in left.pop(p, []):
                if isinstance(old, re.Pattern): assert old.search(s), old.pattern; s = old.sub(new, s); continue
                assert s.count(old) == 1, '%s: %d times: %s' % (p, s.count(old), old[:90]); s = s.replace(old, new.replace('{SITE}', SITE))
            def link(m): f = os.path.normpath(os.path.join(os.path.dirname(p), m[2])); return m[1]+single.get(f, m[2])+m[3]
            b = re.sub(r'(\]\()([^)\s#:]+\.mp4)(\))', link, s).encode('utf8')
        q = SAMPLE+'/'+p; os.makedirs(os.path.dirname(q), exist_ok=True); n += 1
        if not os.path.exists(q) or open(q, 'rb').read() != b: open(q, 'wb').write(b)
    assert not left, 'texts for files that are not there: %s' % list(left)
    for p, s in public_texts.NEW.items(): os.makedirs(os.path.dirname(SAMPLE+'/'+p), exist_ok=True); open(SAMPLE+'/'+p, 'w', encoding='utf8', newline='\n').write(s.replace('{SITE}', SITE))
    for p, w in F.items():
        q = '%s/%s.jpg' % (SAMPLE, os.path.splitext(p)[0])
        if w == 'stills' and not os.path.exists(q): os.makedirs(os.path.dirname(q), exist_ok=True); Image.open('%s/%s' % (root, p)).convert('RGB').resize((1280, 536), Image.LANCZOS).save(q, quality=84)
    old = [os.path.relpath(d+'/'+f, SAMPLE).replace(os.sep, '/') for d, _, N in os.walk(SAMPLE) for f in N if '__pycache__' not in d]; old = [p for p in old if F.get(p) != HERE and p not in (*public_texts.NEW, 'get_downloads.py', 'downloads.json') and F.get(p[:-4]+'.png') != 'stills']
    if old: print('LOOK: these lie in sample but no longer in the project:', old)
    print('sample: %d files' % n)

def finger(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return dict(name=os.path.basename(path), size=os.path.getsize(path), sha256=h.hexdigest())

def pack(root, out, name, files):
    """one ZIP, the same bytes every time as long as the files are the same"""
    q = '%s/%s' % (out, name); texts = sorted(p for p in ('CREDITS.md', *(os.path.relpath(d+'/'+f, SAMPLE).replace(os.sep, '/') for d, _, N in os.walk(SAMPLE+'/'+files[0].split('/')[0]) for f in N)) if name != 'stills.zip' or p == 'CREDITS.md')
    with zipfile.ZipFile(q+'.part', 'w') as z:
        for p in sorted({*files, *texts}):
            b = open(SAMPLE+'/'+p, 'rb').read() if p in texts else content(root, p); i = zipfile.ZipInfo(p, (2026, 12, 27, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_STORED if p.endswith(('.png', '.jpg', '.mp4', '.ogg', '.ogv', '.webm')) else zipfile.ZIP_DEFLATED; z.writestr(i, b, compresslevel=1)
    os.replace(q+'.part', q); return dict(finger(q), holds=sorted(files))

SECRET = [re.compile(q) for q in (re.escape(os.path.basename(HOME).encode()), rb'/Users/\w', rb'/private/(?:tmp|var)/', rb'@[\w-]{2,40}\.(?:com|de|net|org|io)\b', rb'-----BEGIN [A-Z ]*PRIVATE', rb'[spr]k_(?:live|test)_\w{8}', rb'sk-[\w-]{20}', rb'gh[pousr]_\w{20}', rb'AKIA[0-9A-Z]{16}')]          # each begins with fixed letters, so that 7 GB take a minute
FINE = re.compile(rb'acanturgut|noreply@anthropic\.com|users\.noreply\.github\.com|/Users/(?:somebody|<|\\w)')          # the public name of the account, and examples in texts
def look(name, b):
    """every place in these bytes that must not be public"""
    F = []
    for m in (m for r in SECRET for m in r.finditer(b)):
        t = b[max(0, m.start()-30):m.end()+30]
        if not FINE.search(t) and (m[0][:1] != b'@' or re.search(rb'[\w.+-]{2,}$', b[max(0, m.start()-30):m.start()])): F.append('%s: %s' % (name, t))
    if name.endswith('.npz') or b[:4] == b'PK\3\4':
        with zipfile.ZipFile(io.BytesIO(b)) as z: F += [q for i in z.namelist() for q in look(name+'/'+i, z.read(i))]
    if b[:8] == b'\x89PNG\r\n\x1a\n':                    # words inside a picture may be packed
        i = 8
        while i < len(b):
            n = int.from_bytes(b[i:i+4], 'big'); k, d = b[i+4:i+8], b[i+8:i+8+n]; i += 12+n
            if k in (b'zTXt', b'iTXt'): F += look(name+'/'+k.decode(), b''.join(zlib.decompressobj().decompress(d[j+2:]) for j in [d.find(b'\0')] if k == b'zTXt'))
    return F

def package(q):
    """a finished file from the outside, exactly as a stranger gets it"""
    if not q.endswith('.zip'): return look(os.path.basename(q), open(q, 'rb').read())
    with zipfile.ZipFile(q) as z: return [t for i in z.namelist() for t in look(os.path.basename(q)+'/'+i, z.read(i))]          # read() compares the checksums too
def links():
    """every link and picture of every page leads somewhere: to a file (upper and lower case as on GitHub), to a heading, to a download that exists"""
    F = [os.path.relpath(d+'/'+f, REPO).replace(os.sep, '/') for d, _, N in os.walk(REPO) for f in N if '/.git' not in d+'/']; ALL = {'.', *F, *(p[:i] for p in F for i, c in enumerate(p) if c == '/')}
    text = {p: re.sub(r'^ *```.*?^ *```', '', open(REPO+'/'+p, encoding='utf8').read(), flags=re.S | re.M) for p in F if p.endswith('.md')}; dead = []
    known = {f['name'] for p in json.load(open(SAMPLE+'/downloads.json', encoding='utf8'))['parts'].values() for f in p['files']}
    slug = lambda h: re.sub(r'[^\w\- ]', '', re.sub(r'!?\[([^]]*)\]\([^)]*\)', r'\1', h).lower()).strip().replace(' ', '-')
    heads = {p: {slug(h) for h in re.findall(r'^#{1,6} +(.+)', s, re.M)} for p, s in text.items()}
    for p, s in text.items():
        dead += ['%s: Markdown inside HTML stays plain text: %s' % (p, m[:60]) for q in re.findall(r'^<(?:p|picture|table)\b.*?^(?=\s*$)', s, re.S | re.M) for m in re.findall(r'!?\[[^]]*\]\([^)]*\)', q)]
        for t in (a or b for a, b in re.findall(r'\]\(<?([^)>\s]+)[^)]*\)|\b(?:src|srcset|href)="([^"]+)"', re.sub(r'`[^`\n]*`', 'x', s))):
            if t.startswith(FROM): ok = t[len(FROM):] in known
            elif re.match(r'\w+:', t): continue
            else: f, _, a = t.partition('#'); q = os.path.normpath(os.path.join(os.path.dirname(p), urllib.parse.unquote(f))).replace(os.sep, '/') if f else p; ok = q in ALL and (not a or a in heads.get(q, ()))
            if not ok: dead.append('%s: %s' % (p, t))
    print('%d pages, %d dead links' % (len(text), len(dead)), *dead[:40], sep='\n  '); return dead

def look_everywhere(out):
    """every download and every file of the repository"""
    R = [os.path.join(d, f) for d, D, N in os.walk(REPO) for f in N if '.git/' not in d+'/' and '__pycache__' not in d]
    with ProcessPoolExecutor(6) as ex: return [t for r in ex.map(package, sorted((out+'/'+f for f in os.listdir(out)), key=os.path.getsize, reverse=True)+R) for t in r]

if __name__ == '__main__':
    root, out = map(os.path.abspath, sys.argv[1:3]); F = {}
    for d, D, N in os.walk(root):
        for f in N: p = os.path.relpath(d+'/'+f, root).replace(os.sep, '/'); F[p] = place(p)
    lost = [p for p, w in F.items() if w is None]; assert not lost, 'no place for: %s' % lost[:20]
    make_texts(root, F); size = lambda w: sum(os.path.getsize(root+'/'+p) for p, q in F.items() if q == w)/1e6
    for w in sorted(set(F.values())): print('%9.1f MB  %5d files  %s' % (size(w), list(F.values()).count(w), w))
    if sys.argv[3:] == ['texts']: sys.exit(bool(links()))
    os.makedirs(out, exist_ok=True); W = {}
    with ThreadPoolExecutor(3) as ex:
        for k, (name, what) in PARTS.items():
            G = sorted(p for p, w in F.items() if w == k); one = [p for p in G if p.endswith('.mp4')]; W[k] = []
            for p in one:
                q = out+'/'+os.path.basename(p)
                if not os.path.exists(q) or os.path.getsize(q) != os.path.getsize(root+'/'+p): os.system('cp -c "%s/%s" "%s" 2>/dev/null || cp "%s/%s" "%s"' % (root, p, q, root, p, q))
                W[k].append(ex.submit(lambda q=q, p=p: dict(finger(q), to=p)))
            if name: W[k].append(ex.submit(pack, root, out, name, [p for p in G if p not in one]))
        J = {'from': FROM, 'parts': {k: dict(what=PARTS[k][1], files=[f.result() for f in W[k]]) for k in PARTS}}
    big = [f['name'] for p in J['parts'].values() for f in p['files'] if f['size'] >= 2**31]; assert not big, 'GitHub takes no file of 2 GB or more: %s' % big
    json.dump(J, open(SAMPLE+'/downloads.json', 'w', encoding='utf8', newline='\n'), indent=1, ensure_ascii=False)
    for k, p in J['parts'].items(): print('%-11s %8.1f MB  %s' % (k, sum(f['size'] for f in p['files'])/1e6, ', '.join(f['name'] for f in p['files'])))
    mb = lambda n: '%.2f GB' % (n/1e9) if n > 995e6 else '%.0f MB' % (n/1e6)
    NAMES = {'carrier_strike_headphones.mp4': 'headphones', 'carrier_strike_speakers.mp4': 'loudspeakers', '1_first_film_34_seconds.mp4': 'first film', '2_second_film_44_seconds.mp4': 'second film', '3_storyboard_film_96_seconds.mp4': 'made of boxes', '4_explosion_test.mp4': 'explosion', 'yellow_jackets.mp4': 'deck crew', 'crew_director.mp4': 'director', 'crew_launch_officer.mp4': 'launch officer', 'making_of.zip': 'pictures'}          # shorter words for the links of the front page
    T = ['| | Size | By hand | Name for the script |', '|---|---|---|---|', *('| %s | %s | %s | `%s` |' % (p['what'][0].upper()+p['what'][1:], mb(sum(f['size'] for f in p['files'])).replace(' ', '&nbsp;'), ', '.join('[%s](%s%s)' % (NAMES.get(f['name'], f['name']), FROM, f['name']) for f in p['files']), k) for k, p in J['parts'].items())]
    s = open(REPO+'/README.md', encoding='utf8').read(); s, n = re.subn(r'(<!-- downloads: [^>]*-->\n).*?(<!-- end -->)', lambda m: m[1]+'\n'.join(T)+'\n'+m[2], s, flags=re.S); assert n == 1; open(REPO+'/README.md', 'w', encoding='utf8', newline='\n').write(s)
    bad = links()+look_everywhere(out); print('\n'.join(sorted(set(bad))[:40]) or 'no dead link, no name, no path, no key in %d downloads and the repository' % len(os.listdir(out))); sys.exit(bool(bad))
