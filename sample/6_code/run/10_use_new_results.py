"""Brings new results to the front: film -> 1_video, stills -> 1_video/stills, sound -> 4_sound/mix, models -> 3_game_models, and writes the three ArtCraft projects in 5_projects for them. Nothing is deleted: what was there before moves to 8_work/replaced/<date>.
python 6_code/run/10_use_new_results.py             everything new
python 6_code/run/10_use_new_results.py projects    only writes the projects again, for example after you moved or renamed the whole folder"""
from helpers import *
import glob
if sys.argv[1:] not in ([], ['projects']): usage()
need('Blender', 'effectcraft-cli', 'filmcraft-cli', 'ffprobe'); new = []
def put(p, q):
    """p takes the place of q; equal files stay where they are"""
    if not os.path.exists(p) or os.path.isfile(p) and os.path.isfile(q) and filecmp.cmp(p, q, shallow=False): return
    aside(q); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.move(p, q); new.append(q); print('  new: '+q, flush=True)
if not sys.argv[1:]:
    SOUND, MODELS = '8_work/7_new_sound', '8_work/8_new_game_models'; name = os.path.basename
    for p in glob.glob('8_work/6_new_film/carrier_strike_*.mp4'): put(p, '1_video/'+name(p))
    for p in glob.glob('8_work/9_new_stills/*.png'): put(p, '1_video/stills/'+name(p))
    for p in glob.glob(SOUND+'/*.wav'): put(p, '4_sound/%s/%s' % ('music' if name(p) == 'whole_song.wav' else 'mix', name(p)))
    for p in glob.glob(SOUND+'/parts/*.wav'): put(p, '4_sound/mix/parts/'+name(p))
    for q in ('carrier_sound.scraft', 'Audio Files'): put('%s/%s' % (SOUND, q), '5_projects/carrier_sound/'+q)
    for p in glob.glob(MODELS+'/**', recursive=True):
        if os.path.isfile(p): put(p, '3_game_models'+p[len(MODELS):])
tmp = 'projects_new'          # as deep in the folder as 5_projects: FilmCraft notes the way from the project to its clips
if glob.glob('8_work/5_clips/shot_*.mov') and glob.glob('8_work/4_plates/*.exr'):
    os.makedirs(tmp, exist_ok=True)
    try:
        run('projects', [BPY, '6_code/post_production/effects.py', 'save=1', 'out='+tmp]); run('projects', [PY, '6_code/post_production/edit.py', 'project=1', 'sound=4_sound/mix', 'out='+tmp])
        for q in ('carrier_effects.ecproj', 'carrier_film.fcproj'): put('%s/%s' % (tmp, q), '5_projects/'+q)
    finally: shutil.move(tmp, LOGS+'/projects_'+time.strftime('%H%M%S'))
else: print('The projects of the light effects and of the cut stay as they are. Their pictures and clips are not in 8_work, 05_render_scenes.py and 07_finish_film.py make them')
print('%d thing%s new' % (len(new), ' is' if len(new) == 1 else 's are'))
if os.path.isdir(OLD): print('the old ones are in %s. Throw them away when you no longer need them' % OLD)
