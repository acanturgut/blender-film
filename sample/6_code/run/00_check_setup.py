"""Looks whether everything is there that the film needs. Changes nothing. A few seconds.
python 6_code/run/00_check_setup.py"""
from helpers import *
MISSING = []
def ok(text): print('  ok       '+text, flush=True)
def no(text): print('  MISSING  '+text, flush=True); MISSING.append(text)
def ask(*c):
    """what a program answers, empty when it is not there or fails"""
    try: r = subprocess.run(c, capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL); return (r.stdout+r.stderr).strip() if r.returncode == 0 else ''
    except OSError: return ''
def version(text): v = numbers(text.split('\n')[0].replace('-', ' ')) if text else []; return '.'.join(map(str, v[:3]))

print('Programs')
v = ask(BLENDER, '--version')
if RES and numbers(v)[:2] >= [5, 3]: ok('%s: %s' % (v.split('\n')[0], BLENDER))
else: no('Blender 5.3 or newer (found: %s). Get it from blender.org' % (v.split('\n')[0] or 'nothing'))
if RES and 'yes' in ask(BPY, '-c', 'import numpy, OpenImageIO, PyOpenColorIO; print("yes")'): ok("Blender's own Python with numpy, OpenImageIO and colours")
else: no("Blender's own Python: "+BPY)
v = ask(PY, '-c', 'import sys, numpy, PIL; print(sys.version.split()[0])')
if v and numbers(v)[:2] >= [3, 9]: ok('Python %s with numpy and Pillow: %s' % (v.split('\n')[-1], PY))
else: no('numpy and Pillow for Python 3.9 or newer:  "%s" -m pip install numpy pillow' % PY)
for n in NEED:
    p = shutil.which(n)
    if p: ok('%s %s: %s' % (n, version(ask(p, '-version' if n[:2] == 'ff' else '--version')), p))
    else: no(n)
if shutil.which('ffmpeg') and 'libx264' not in ask('ffmpeg', '-hide_banner', '-encoders'): no('this ffmpeg cannot write H.264 (libx264). Take a full build, see 2_guides/1_quick_start.md')

print('Graphics card')
if not RES: print('  note     not tested, that needs Blender')
try: [ok(q) for q in (on_card('test', quiet=True) if RES else '').splitlines() if q.startswith(('our ', 'a small', 'Blender draws'))]
except (RuntimeError, OSError): no('the graphics card, or its driver, cannot run our programs for water, fire and clouds')

print('Files')
if set('[]*?') & set(HERE): no('a project folder without the signs [ ] * ? in its path: '+HERE)
def count(what, places, least):
    k = len(glob.glob(places, recursive=True)); text = '%s: %d' % (what, k); part = {'1': 'film_small', '3': 'models', '4': 'sound', '5': 'projects', '7': 'textures'}.get(places[0])
    ok(text) if k >= least else no('%s of %d   (%s)%s' % (text, least, places, fetch(part) if part else ''))
count('finished film', '1_video/*.mp4', 1); count('game models', '3_game_models/*.glb', 24); count('textures', '7_textures/*.png', 40); count('sound mix', '4_sound/mix/film_*.wav', 3); count('projects', '5_projects/carrier*', 3)
count('pictures from the ship scenes', '8_work/1_raw_ship_pictures/s*.exr', 1176); count('pictures from the island scenes', '8_work/2_raw_island_pictures/i*.exr', 1056); count('clean pictures', '8_work/4_plates/s*.exr', 2232); count('clips', '8_work/5_clips/shot_*.mov', 15)
count('simulated bow waves', '8_work/simulations/bow_waves/bow_*.log', 6); count('simulated fires', '8_work/simulations/fire/*/grid.txt', 4)

print('Computer')
ok('%d GB memory, %d GB free on this disk' % (memory(), shutil.disk_usage('.').free/1e9))
if power()[0]: ok('on the power supply')
else: print('  note     on battery: the computer slows the graphics card down. Plug it in before drawing pictures')
print('\n%d thing%s missing. Pictures, plates and clips under 8_work may be missing on purpose, see 8_work/README.md' % (len(MISSING), ' is' if len(MISSING) == 1 else 's are') if MISSING else '\nEverything is there.')
