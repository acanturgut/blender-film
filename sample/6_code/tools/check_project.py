"""Run this after you moved, renamed or edited files. A few seconds, changes nothing.
python 6_code/tools/check_project.py
1 every script can be read by Python   2 no name is used that nobody made   3 every file, folder and start script that a script or guide speaks of exists   4 every link in the guides and pages works
5 no private path or address is left in   6 all file names work on Windows too, and only the two central files know anything that a single system has"""
import ast, builtins, glob, json, os, re, sys, urllib.parse; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; os.chdir(HERE)
bad = []; say = lambda *a: bad.append(' '.join(map(str, a))); G = lambda *q: sorted(p for e in q for p in glob.glob('6_code/**/*.'+e, recursive=True)); text = {p: open(p, encoding='utf8').read() for p in G('py', 'glsl', 'html')}
LATER = '4_sound/mix/whole_song|8_work/(1_|2_|3_|4_|5_|6_|7_|8_|9_|look|storyboard|temporary|replaced|carrier_new|mission_picture|simulations|programs)|5_projects/carrier_'          # made by the scripts themselves, may be missing
AWAY = {q for p in json.load(open('downloads.json', encoding='utf8'))['parts'].values() for f in p['files'] for q in f.get('holds') or [f['to']] if not os.path.exists(q)} if os.path.exists('downloads.json') else set(); AWAY |= {os.path.dirname(q) for q in AWAY}          # only in the public copy: what nobody has fetched yet
for p in G('py'):
    try: t = ast.parse(text[p])
    except SyntaxError as e: say(p, e); continue
    made = set(dir(builtins))|{'__file__', '__name__'}; loose = False
    for n in ast.walk(t):
        if isinstance(n, (ast.Import, ast.ImportFrom)): made |= {(a.asname or a.name).split('.')[0] for a in n.names}; loose |= any(a.name == '*' for a in n.names)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)): made.add(n.name)
        elif isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load): made.add(n.id)
        elif isinstance(n, ast.arg): made.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name: made.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)): made |= set(n.names)
    miss = {n.id for n in ast.walk(t) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in made}
    if miss and not loose and 'scenes/boxes' not in p:          # boxes.py and boxes_deck.py run as one script
         say(p, 'uses names that nobody made:', ', '.join(sorted(miss)))
GUIDES = [p for p in glob.glob('**/*.md', recursive=True)+glob.glob('*_*/*.html') if not p.startswith('8_work/replaced')]
for p, s in {**text, **{g: open(g, encoding='utf8').read() for g in GUIDES}}.items():
    for q in set(re.findall(r'(?<![\w/.-])/?((?:[1-9]_[a-z_]+)(?:/[\w.%<>$*{}:\[-]+)+)', s)):
        q = q.rstrip('.:'); r = re.sub(r'[%$<{*\[:].*', '', q); r = r if r == q else os.path.dirname(r)          # up to the first variable part
        if r and not any(os.path.exists(k) or re.match(LATER, k) or k.rstrip('/') in AWAY for k in (r, '8_work/'+r)): say(p, 'speaks of', r, 'which does not exist')
    for q in set(re.findall(r'(?<![\w/])(?:6_code/run/)?(\d\d_[a-z_]+\.(?:py|sh))\b', s)): os.path.exists('6_code/run/'+q) or say(p, 'speaks of the start script', q, 'which does not exist')
    if re.search(r'/Users/\w+|/private/tmp|[\w.]+@[\w-]+\.(com|org|net|de)\b', re.sub('noreply@anthropic.com', '', s)) and not p.endswith('check_project.py'): say(p, 'has a private path or an e-mail address in it')
for p in GUIDES:
    s = re.sub(r'```.*?```', '', open(p, encoding='utf8').read(), flags=re.S)
    for q in re.findall(r'\]\((?!<?https?:)([^)\s]+)\)', s)+re.findall(r'(?:src|href)="([^"]+)"', s):
        q, _, a = q.partition('#')
        if re.match(r'https?:|mailto:|data:', q): continue
        f = os.path.normpath(os.path.join(os.path.dirname(p), urllib.parse.unquote(q))) if q else p
        if not os.path.exists(f): f in AWAY or say(p, 'links to', q, 'which does not exist'); continue
        if a and f.endswith('.md') and a not in [re.sub(r'[^\w\- ]', '', h.lower()).strip().replace(' ', '-') for h in re.findall(r'^#+ (.+)$', open(f, encoding='utf8').read(), re.M)]: say(p, 'links to the heading', a, 'in', os.path.relpath(f), 'which does not exist')
ONE = {'only a Mac': r'/System/Library|/Applications/|/opt/homebrew|\.dylib|pmset|xcrun', 'not Windows': r'\bfcntl\b|/dev/null|/bin/|[\'"]/tmp|os\.fork|\bzsh\b', 'only Windows': r'msvcrt|windll|C:/|\.exe\b'}
for p, s in text.items():
    if p.endswith('.html') or p in ('6_code/folders.py', '6_code/computer.py', '6_code/ship/scene.py', '6_code/tools/check_project.py'): continue          # few_compilers() in scene.py asks MAC first
    for k, q in ONE.items(): [say(p, 'uses something that', k, 'has:', m) for m in set(re.findall(q, s))]
for d, F, N in os.walk('.'):
    for n in F+N:
        if re.search(r'[<>:"|?*\\\x00-\x1f]|[. ]$', n) or re.match(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\.|$)', n): say(d+'/'+n, 'is a name that Windows does not allow')
        if len(d+n) > 150: say(d+'/'+n, 'is so long that Windows may refuse it: %d letters' % len(d+n))
    low = [n.lower() for n in F+N]; [say(d, 'holds two names that are the same for Windows:', n) for n in set(low) if low.count(n) > 1]
print('\n'.join(sorted(set(bad))) or 'everything fits: %d scripts, %d guides and pages%s' % (len(text), len(GUIDES), '.  %d files are not fetched yet, see get_downloads.py' % sum('.' in os.path.basename(q) for q in AWAY) if AWAY else '')); sys.exit(bool(bad))
