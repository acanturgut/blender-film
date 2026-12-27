"""Makes game models new from the code -> 8_work/8_new_game_models, then reads every new file back and compares it. The finished models in 3_game_models stay until 10_use_new_results.py.
python 6_code/run/09_make_game_models.py tank jeep          these models (names as in 3_game_models)
python 6_code/run/09_make_game_models.py draft tank         small textures for a quick test, seconds instead of minutes
python 6_code/run/09_make_game_models.py all                everything, with all textures
Time on an Apple M4 Pro: vehicles 1 to 2 minutes each, headquarters 3, buildings 7, soldiers 9"""
from helpers import *
MADE_BY = {          # model: script and step
    'carrier_ship': 'game ship', 'f18': 'game aircraft', 'e2d': 'game aircraft', 'mh60': 'game aircraft', 'destroyer': 'game escorts', 'cruiser': 'game escorts', 'supply_ship': 'game escorts', 'deck_gear': 'game gear', 'crew': 'game crew',
    'launcher': 'base launcher', 'loader': 'base loader', 'radar': 'base radar', 'command_post': 'base post', 'lorry': 'base lorry', 'tank': 'base tank', 'flak': 'base flak', 'jeep': 'base jeep',
    'base_buildings': 'yard buildings', 'base_gear': 'yard gear', 'headquarters': 'yard hq', 'headquarters_ruin': 'yard hq', 'headquarters_collapse': 'yard hq', 'soldiers': 'men soldiers', 'weapons': 'men weapons'}
FIRST = ['game bake', 'game skins', 'game hull', 'game deck', 'game escort', 'yard marks', 'yard plan']          # textures that several models share, only for "all"
models = sys.argv[1:]; draft = models[:1] == ['draft']; models = models[draft:]; everything = models == ['all']; models = list(MADE_BY) if everything else models
if not models or not set(models) <= set(MADE_BY): usage()
need('Blender', 'textures', 'models'); gentle(); long_job(); out = os.path.abspath(LOGS+'/draft_models' if draft else '8_work/8_new_game_models'); os.environ.update({'EXPORT': out, **({'DRAFT': '8'} if draft else {})}); os.makedirs(out, exist_ok=True)
if not os.path.isdir(out+'/textures'):
    shutil.copytree('3_game_models/textures', out+'/textures'); [shutil.copy2('3_game_models/'+q, out) for q in os.listdir('3_game_models') if q.endswith('.json')]
for step in dict.fromkeys(FIRST*everything+[MADE_BY[m] for m in models]):          # every step once, in this order
    script, stage = step.split(); t = time.time(); run('model_'+stage, blender('6_code/game_models/export_%s.py' % script, stage)); print('%s made in %d s' % (stage, time.time()-t), flush=True)
if not draft:
    good = run('model_verify', blender('6_code/game_models/export_game.py', 'verify'), stop=False, ONLY=','.join(models))
    with open(LOGS+'/log_model_verify.txt', encoding='utf-8', errors='replace') as f: print(*(q for q in f.read().rpartition('\n====')[2].splitlines() if 'FAIL' in q or q.startswith('VERIFY')), sep='\n')
    if not good: sys.exit('PROBLEM, see %s/log_model_verify.txt' % LOGS)
print('new models: %s%s' % (os.path.relpath(out), '' if draft else '     Happy with them? '+command('10_use_new_results')))
