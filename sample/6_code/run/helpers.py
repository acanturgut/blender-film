"""What all start scripts share: they work from the project folder, write down what happens in 8_work/temporary, and move old things aside instead of deleting them."""
import filecmp, glob, importlib.util, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from folders import HERE, BLENDER, BPY, PY, RES, NEED, WINDOWS, numbers
from computer import awake, blender, command, gentle, memory, on_card, power, show

LOGS = '8_work/temporary'
OLD = '8_work/replaced/'+time.strftime('%Y-%m-%d_%H%M%S')          # what a script replaces moves in here. Inside, the folders are the same as in the project
BEGIN = time.time()
os.chdir(HERE); os.makedirs(LOGS, exist_ok=True)
sys.excepthook = lambda kind, error, trace: print('\nstopped') if kind is KeyboardInterrupt else sys.__excepthook__(kind, error, trace)          # Ctrl+C is no error
LACKS = [q for q, module in (('numpy', 'numpy'), ('pillow', 'PIL')) if not importlib.util.find_spec(module)]
if LACKS and '00_check_setup' not in sys.argv[0]: sys.exit('This Python (%s) lacks %s:  "%s" -m pip install %s     See 2_guides/1_quick_start.md' % (sys.executable, ' and '.join(LACKS), sys.executable, ' '.join(LACKS)))

def say(*text):
    """a line with the time in front"""
    print(time.strftime('%H:%M'), *text, flush=True)

def usage():
    """wrong or missing words behind the command: shows the text at the top of the script"""
    sys.exit(sys.modules['__main__'].__doc__.replace('python ', 'python ' if WINDOWS else 'python3 '))

PARTS = {'models': '3_game_models/textures/*.*', 'sound': '4_sound/music/*.wav', 'projects': '5_projects/carrier.blend', 'textures': '7_textures/*.png'}          # what the public copy does not have at the beginning, and the files that show that it is there
def fetch(*parts):
    """how to get these parts, for messages. Only the public copy has get_downloads.py"""
    return '     Get it: %s get_downloads.py %s' % ('python' if WINDOWS else 'python3', ' '.join(parts)) if os.path.exists('get_downloads.py') else ''

def need(*names, draw=()):
    """ends the script before it begins when something is missing: programs, parts of the project (PARTS), and simulations of the scenes in draw. A scene without its bow wave or its fire would come out empty and say nothing"""
    kinds = {q[0] for q in draw}-{'black'}; names += ('textures', 'projects')*bool(kinds)          # the jets over the island come out of carrier.blend too
    miss = [n if n != 'Blender' else 'Blender 5.3 or newer' for n in names if n not in PARTS and not (RES if n == 'Blender' else shutil.which(n))]
    if miss: sys.exit('This step needs %s. See what is there: %s     How to get it: 2_guides/1_quick_start.md' % (' and '.join(miss), command('00_check_setup')))
    miss = [n for n in names if n in PARTS and not glob.glob(PARTS[n])]
    if miss: sys.exit('This step needs files that are not there: %s%s' % (', '.join(PARTS[n] for n in miss), fetch(*miss)))
    made = {'sky/sky.f32': 'sky', 'sky/env': 'sky', 'jets/vapour.bin': 'jets'} if kinds else {}          # result: its group in 02_run_simulations.py
    for kind, shot, a, b, _ in draw:
        if kind == 'ship': made.update({'steam': 'steam', **{'bow_waves/bow_%d%s' % (shot, side): 'bow' for side in 'LR' if shot in (2, 8, 9)}})          # the scenes close to the water
        if kind == 'island':
            import blaze; made.update({'fire/'+k: 'fire' for k, (c, d) in blaze.NAMES.items() for w in [120*(k == 'burst1')] if c-w < b and a < d+w})          # the first burst is used a second time, 5 seconds later
    miss = list(dict.fromkeys(group for path, group in made.items() if not os.path.exists('8_work/simulations/'+path)))
    if miss: sys.exit('This step needs simulations that are not there yet:  %s     Minutes on our computer: bow 41, fire 25, the others 1' % command('02_run_simulations', *miss))

def long_job():
    """the computer stays awake until the script ends"""
    awake()
    if not power()[0]: print('note: on battery the computer slows the graphics card down, please plug it in')

def run(log, program, tries=1, stop=True, **env):
    """starts a program and waits for it. What it says goes into 8_work/temporary/log_<log>.txt. True: all went well. After a failure the script ends, or goes on with stop=False"""
    path = log if '/' in log else '%s/log_%s.txt' % (LOGS, log)
    for i in range(tries):
        with open(path, 'ab') as f:
            f.write(('\n==== %s   %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), ' '.join(map(str, program)))).encode('utf-8')); f.flush(); start = f.tell()
            if subprocess.run(list(map(str, program)), stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, **env}).returncode == 0: return True
        if i+1 < tries: print('  try %d failed, see %s' % (i+1, path), flush=True)
    if not stop: return False
    with open(path, 'rb') as f: f.seek(start); text = [q.rstrip() for q in f.read().decode('utf-8', 'replace').splitlines() if q.strip()]
    sys.exit('\n'.join(['PROBLEM, see '+path]+['  '+q[:300] for q in [q for q in text if 'Error' in q][-3:] or text[-3:]]))

def aside(*paths, into=OLD):
    """moves what is there into 8_work/replaced/<date>"""
    for p in paths:
        p = os.path.relpath(p)
        if os.path.lexists(p): q = os.path.join(into, p); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.move(p, q)

def side_by_side(work, things):
    """work(thing) for all things at the same time"""
    with ThreadPoolExecutor(max(1, len(things))) as p: return list(p.map(work, things))
