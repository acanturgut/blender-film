"""From drawn pictures to the finished film: clean pictures, light effects, displays, cut, sound, last test -> 8_work/6_new_film. Does only what is older than its source, so after one new scene it takes minutes.
python 6_code/run/07_finish_film.py                 everything that is out of date
python 6_code/run/07_finish_film.py again 17        every step after the drawing new for this scene, although its pictures did not change (after a change of weather, fire, colour or light effects)"""
from helpers import *
import scene_map, to_do
RAW, ISLAND, JOINED, CLEAN, CLIPS, OUT = ('8_work/'+q for q in ('1_raw_ship_pictures', '2_raw_island_pictures', '3_island_joined', '4_plates', '5_clips', '6_new_film'))
scenes = sys.argv[2:]
if sys.argv[1:2] not in ([], ['again']) or bool(scenes) != bool(sys.argv[1:]): usage()
need('Blender', 'ffmpeg', 'ffprobe', 'effectcraft-cli', 'filmcraft-cli'); gentle(); long_job(); [os.makedirs(q, exist_ok=True) for q in (JOINED, CLIPS)]
step = lambda *c: run('finish', c, tries=3); post = '6_code/post_production/'

m = to_do.missing()
if m: sys.exit('not everything is drawn yet, scenes %s:  %s' % (' '.join(map(str, m)), command('05_render_scenes', *m)))
shots, ship, island = set(), set(), set()          # what has to be made new although it is not out of date
for kind, shot, a, b, name in scene_map.jobs(*scenes) if scenes else ():
    if kind == 'black': continue
    shots.add(shot)
    if not os.path.exists(to_do.raw(shot, 0 if kind == 'ship' else a-63)): say(name+': the raw pictures are gone, only the light effects are made new')
    elif kind == 'ship': ship.add(shot)
    else: island |= set(range(a, b))

if ship: step(BPY, post+'plates.py', RAW, CLEAN, 'jobs=4', 'shots='+','.join(map(str, sorted(ship))), 'force=1')
step(BPY, post+'plates.py', RAW, CLEAN, 'jobs=4'); say('ship pictures are clean')
todo = sorted(island | set(to_do.island())); need(draw=[('island', 13, n, n+1, '') for n in todo])
while todo:
    say('island: %d pictures to join with sky, smoke and fire' % len(todo)); step(BPY, post+'isle_post.py', ISLAND, JOINED, 'only='+','.join(map(str, todo[:12]))); todo = todo[12:]
step(PY, post+'island_shot.py', JOINED); say('island pictures are joined')
for k in sorted(shots | set(to_do.clips())):
    step(BPY, post+'effects.py', 'shots=%d' % k); say('light effects of shot %d' % k)
    if k == 13: step(PY, post+'screen.py', CLIPS+'/shot_13.mov', CLIPS+'/shot_13s.mov'); say('displays')
step(PY, post+'edit.py'); say('cut and sound')
small = ('ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', OUT+'/carrier_strike_speakers.mp4', '-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-b:v', '7600k', '-maxrate', '16M', '-bufsize', '24M', '-passlogfile', LOGS+'/small', '-pass')          # measures the film first, then writes it, to fill the size as well as possible
step(*small, 1, '-an', '-f', 'null', '-'); step(*small, 2, '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', OUT+'/carrier_strike_small.mp4'); say('small film for sending')
test = subprocess.run([PY, post+'check.py', OUT], capture_output=True, text=True, encoding='utf-8', errors='replace'); lines = (test.stdout+test.stderr).splitlines()
with open(LOGS+'/check.txt', 'w') as f: f.write('\n'.join(lines))
print('\n'.join(lines[-5:])); say('new film after %.0f min: %s/carrier_strike_headphones.mp4     Happy with it? %s' % ((time.time()-BEGIN)/60, OUT, command('10_use_new_results')))
