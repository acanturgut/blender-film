"""Builds the carrier with jets, crew and escort ships new from the code -> 5_projects/carrier.blend. Needed after a change in 6_code/ship, planes, people or shapes_and_materials. What was there before moves to 8_work/replaced/<date>.
python 6_code/run/01_build_ship_scene.py                 only the scene, about one minute
python 6_code/run/01_build_ship_scene.py deck hull       paints these textures first: tiles deck hull decals cockpit f18 marks e2d mh60 army_marks
Afterwards look at it with 04_look.py. The pictures of the film only change when you draw them again: 05_render_scenes.py again <scenes>"""
from helpers import *
PAINT = {**{k: ('shapes_and_materials/textures.py', k) for k in ('tiles', 'deck', 'hull', 'decals', 'cockpit')}, 'f18': ('planes/livery.py', 'f18'), 'marks': ('planes/livery.py', 'marks'), 'e2d': ('planes/support.py', 'paint', 'e2d'), 'mh60': ('planes/support.py', 'paint', 'mh60'), 'army_marks': ('island_base/army_marks.py',)}
todo = sys.argv[1:]
if not set(todo) <= set(PAINT): usage()
need('Blender', 'textures')

if todo: shutil.copytree('7_textures', OLD+'/7_textures'); print('the textures as they were: %s/7_textures' % OLD)
def paint(what, script, *words): print('painting %s ...' % what, flush=True); run('ship_scene', [PY, '6_code/'+script, *words])
for k in todo: paint(k, *PAINT[k])
if todo: paint('small textures', 'shapes_and_materials/textures.py', 'half')

print('building the scene ...', flush=True); run('ship_scene', blender('6_code/ship/scene.py', '5_projects/carrier_new.blend'))
aside('5_projects/carrier.blend'); os.replace('5_projects/carrier_new.blend', '5_projects/carrier.blend')
print('5_projects/carrier.blend is new after %d s, the old one is in %s. Look at it: %s' % (time.time()-BEGIN, OLD, command('04_look', 10)))
