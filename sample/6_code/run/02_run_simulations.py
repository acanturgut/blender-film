"""Water, steam, fire, sky and jet flames for the film -> 8_work/simulations, calculated by the graphics card. What is there stays; "again" moves it to 8_work/replaced and makes it new.
python 6_code/run/02_run_simulations.py                 what is missing
python 6_code/run/02_run_simulations.py again fire      new fires. Groups: sky jets steam fire bow"""
from helpers import *
GROUPS = ('sky', 'jets', 'steam', 'fire', 'bow'); D = '8_work/simulations/'
todo = sys.argv[1:]; again = todo[:1] == ['again']; todo = todo[again:]
if again and not todo or not set(todo) <= set(GROUPS): usage()
need('Blender', *('projects',)*('jets' in (todo or GROUPS))); long_job()          # the vapour flows around the jet out of carrier.blend

def make(name, result, program, *with_it):
    """one simulation, when its result is not there yet or shall be new"""
    if os.path.exists(D+result) and not again: return
    files = [D+q for q in (result, *with_it)]; aside(*files); os.makedirs(os.path.dirname(D+result), exist_ok=True); t = time.time()
    try: run(name, program)
    except BaseException: aside(*files, into=OLD+'_unfinished'); raise          # half a result would look like a whole one the next time
    say('%s done in %d s' % (name, time.time()-t))
def code(name, *words): return [PY, '6_code/sea_sky_fire/'+name, *words]

for group in todo or GROUPS:
    if group == 'sky':
        make('sky', 'sky/sky.f32', blender('6_code/sea_sky_fire/sky_bake.py', D+'sky'))
        make('mountain_shadows', 'sky/shade.f32', code('stormy.py'))
        make('storm_light', 'sky/env', code('stormy.py', 'bake'))
        if again: aside(D+'sky/cloud_shadow.exr', D+'sky/cumulus', D+'sky/isle_haze')          # the scenes make these three themselves when they are missing
    if group == 'jets':
        make('jets', 'jets/vapour.bin', blender('6_code/scenes/strike.py', 'bake'))
        if again: aside(D+'jets/flame')          # the flames too are made by the scenes
    if group == 'steam': make('steam', 'steam', code('steam.py', D+'steam', .2))
    if group == 'fire':
        for k, cell in (('burst1', .4), ('launch', .25), ('pillar', 2), ('hit', .5)): make('fire_'+k, 'fire/'+k, code('blaze.py', 'sim', k, D+'fire/'+k, 'dx=%s' % cell))          # cell: size of a cell in metres
    if group == 'bow':
        for k in ('2L', '2R', '9L', '9R', '8L', '8R'): make('bow_'+k, 'bow_waves/bow_'+k, blender('6_code/sea_sky_fire/bow_waves.py', k), *('bow_waves/bow_%s.%s' % (k, q) for q in ('json', 'log', 'motion')))
print('simulations are complete')
