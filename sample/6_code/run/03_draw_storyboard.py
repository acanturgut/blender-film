"""The mission as plain boxes: every flight path and camera of the real film, drawn in minutes instead of hours. Change the story here first (6_code/scenes/mission.py).
python 6_code/run/03_draw_storyboard.py             the whole storyboard film and the board
python 6_code/run/03_draw_storyboard.py 17 20       only these scenes as pictures (12 to 23)"""
from helpers import *
import scene_map
PLACES = (('A', 0, 63), ('B', 63, 1119), ('C', 1119, 1224))          # over the ship, over the island, landing: first and last + 1 picture of the mission
OUT = '8_work/storyboard'; os.makedirs(OUT, exist_ok=True)
if set(sys.argv[1:]) - set(map(str, range(12, 24))): usage()
need('Blender', 'textures', 'projects', *() if sys.argv[1:] else ('ffmpeg', 'ffprobe', 'soundcraft-cli', 'sound'))
run('mission', [PY, '6_code/scenes/mission.py']); print('flight paths checked')          # speeds, g-loads, distance to the rock, camera jumps

def draw(part):
    """pictures a to b of the mission, in as many Blenders as they touch places"""
    for place, c, d in PLACES:
        a, b = max(part[0], c), min(part[1], d)
        if a < b and not run('boxes_%s_%d' % (place, a), blender('6_code/scenes/boxes.py', place, OUT, a, b, 1, 'w=1920', 'spp=16'), stop=False): print('PROBLEM: %s/log_boxes_%s_%d.txt' % (LOGS, place, a), flush=True)
if sys.argv[1:]:
    first = lambda x: [a-scene_map.SHIP for a in scene_map.find(x)[1:]]          # film pictures -> pictures of the mission
    side_by_side(draw, [first(x) for x in sys.argv[1:]]); print('pictures: %s/b....jpg' % OUT)
else:
    side_by_side(draw, [(0, 63), (63, 416), (416, 768), (768, 1119), (1119, 1224)])          # five Blenders at the same time
    run('storyboard', [PY, '6_code/scenes/mission_join.py', 'video', 'sound', 'board']); print('storyboard: %s/storyboard_headphones.mp4 and storyboard_board.jpg' % OUT)
