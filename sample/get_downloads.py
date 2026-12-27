"""Fetches the heavy parts of the film project and puts every file in its place. Needs nothing but Python.
    python get_downloads.py                     shows the parts and their sizes
    python get_downloads.py sound textures      fetches these two
    python get_downloads.py all                 everything
Files that are already here stay as they are. A line that breaks goes on where it stopped."""
import hashlib, json, os, shutil, sys, tempfile, time, urllib.request, zipfile
os.chdir(os.path.dirname(os.path.abspath(__file__))); D = json.load(open('downloads.json', encoding='utf8')); FROM = os.environ.get('DOWNLOADS_FROM', D['from']); PARTS = D['parts']
places = lambda f: f.get('holds') or [f['to']]
missing = lambda f: [p for p in places(f) if not os.path.exists(p)]

def fetch(f, out):
    """writes one file into out and compares its fingerprint"""
    h = hashlib.sha256(); n = 0; tries = 0; why = ''
    while n < f['size']:
        if tries > 5: sys.exit('\n%s\nThe download does not work from here. Open this address in a browser: %s\n%s' % (why, FROM+f['name'], 'Then unpack it into this folder: '+os.getcwd() if 'holds' in f else 'Then put it here: '+os.path.abspath(f['to'])))
        if tries: time.sleep(2**tries)
        tries += 1
        try:
            with urllib.request.urlopen(urllib.request.Request(FROM+f['name'], headers={'Range': 'bytes=%d-' % n}), timeout=60) as r:
                if n and r.status != 206: h = hashlib.sha256(); n = 0; out.seek(0); out.truncate()          # this server cannot go on in the middle
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    out.write(b); h.update(b); n += len(b); tries = 1; print('\r  %-40s %5.0f of %.0f MB' % (f['name'], n/1e6, f['size']/1e6), end='', flush=True)
        except OSError as e: why = str(e)
    print()
    if n != f['size'] or h.hexdigest() != f['sha256']: sys.exit('%s is not the file that was published. Nothing was changed. Please try again' % f['name'])

def get(part):
    for f in PARTS[part]['files']:
        if not missing(f): print('  %-40s is already here' % f['name']); continue
        if shutil.disk_usage('.').free < 2.2*f['size']+1e9: sys.exit('%s needs %.1f GB of free space for a moment' % (f['name'], 2.2*f['size']/1e9+1))
        with tempfile.TemporaryFile(dir='.') as t:          # the system throws it away by itself
            fetch(f, t); t.seek(0)
            if 'holds' in f:
                with zipfile.ZipFile(t) as z: [z.extract(p) for p in z.namelist() if not os.path.exists(p)]
            else:
                os.makedirs(os.path.dirname(f['to']), exist_ok=True)
                with open(f['to']+'.part', 'wb') as o: shutil.copyfileobj(t, o, 1 << 20)
                os.replace(f['to']+'.part', f['to'])
        if missing(f): sys.exit('after unpacking %s these are missing: %s' % (f['name'], missing(f)[:5]))

if __name__ == '__main__':
    want = list(PARTS) if sys.argv[1:] == ['all'] else sys.argv[1:]
    if not want or not set(want) <= set(PARTS):
        print(__doc__+'\n'); [print('  %-11s %8.1f MB  %-8s %s' % (k, sum(f['size'] for f in p['files'])/1e6, 'here' if not any(map(missing, p['files'])) else '', p['what'])) for k, p in PARTS.items()]; sys.exit(bool(want))
    [get(k) for k in want]; print('done')
