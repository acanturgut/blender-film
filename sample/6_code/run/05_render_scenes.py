"""Draws the pictures of the film with Blender -> 8_work/1_raw_ship_pictures and 2_raw_island_pictures. Goes on where it stopped; a crash costs one picture, not the night.
python 6_code/run/05_render_scenes.py               every picture that is missing
python 6_code/run/05_render_scenes.py 4 17          only these scenes (all numbers: python 6_code/scenes/scene_map.py)
python 6_code/run/05_render_scenes.py again 4       draws them new; the old pictures move to 8_work/replaced
On an Apple M4 Pro one picture takes 9 to 30 seconds, all 2,232 together 12.5 hours. Watch it: python 6_code/tools/live_page/live.py"""
from helpers import *
import scene_map, to_do
SHIP, ISLAND = '8_work/1_raw_ship_pictures', '8_work/2_raw_island_pictures'
RAYS = {1: 24, 2: 24, 7: 24, 8: 24, 9: 24}          # samples a pixel by shot; all others take 32: close scenes on the deck need more than wide ones
scenes = sys.argv[1:]; again = scenes[:1] == ['again']; scenes = scenes[again:]
if again and not scenes: usage()
jobs = [q for q in scene_map.jobs(*scenes) if q[0] != 'black']; need('Blender', draw=jobs); long_job(); os.makedirs(SHIP, exist_ok=True); os.makedirs(ISLAND, exist_ok=True)

def missing(kind, shot, a, b): o = 63 if kind == 'island' else 0; return [f for f in range(a, b) if not to_do.drawn(shot, f-o)]          # the island counts the pictures of the mission, it begins at 63
if again:
    for kind, shot, a, b, name in jobs:
        o = 63 if kind == 'island' else 0; aside(*(p for f in range(a, b) for p in (to_do.raw(shot, f-o), to_do.clean(shot, f-o), *[to_do.joined(f-o)]*bool(o))), *['%s/temporary/sky%d' % (SHIP, shot)]*(not o))
for kind, shot, a, b, name in jobs:
    m = missing(kind, shot, a, b); t = time.time()
    if not m: print('%s: all %d pictures are there' % (name, b-a)); continue
    say('%s: %d of %d pictures to draw' % (name, len(m), b-a))
    for i in range(3):          # Blender may crash once in a while: start it again, it goes on where it stopped
        if kind == 'ship': run('render_%d' % shot, blender('6_code/scenes/light.py', shot, SHIP, a, b, 1, 'w=1920', 'spp=%d' % RAYS.get(shot, 32), 'look=caw', scene='5_projects/carrier.blend'), stop=False, CYCLES_CONCURRENT_STATES_MAX='2097152')
        else:
            for c, d in scene_map.ISLAND:          # fixed parts: they decide where every bush stands
                c_, d_ = max(a, c), min(b, d)
                if missing(kind, shot, c_, d_): run('render_island', blender('6_code/scenes/isle.py', ISLAND, c, d, 1, 'w=1920', 'spp=32', 'only=%d-%d' % (c_, d_)), stop=False, CYCLES_CONCURRENT_STATES_MAX='1048576')
        m = missing(kind, shot, a, b)
        if not m: break
        print('  try %d: %d pictures are still missing' % (i+1, len(m)), flush=True)
    if m: print('PROBLEM with %s, see %s/log_render_%s.txt' % (name, LOGS, 'island' if kind == 'island' else shot))
    else: say('%s: done in %.0f min' % (name, (time.time()-t)/60))
