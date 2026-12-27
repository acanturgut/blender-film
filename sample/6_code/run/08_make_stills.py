"""Large pictures (3840 x 1608) of single moments of the film, with all its light effects -> 8_work/9_new_stills. Pause the film, note the second, order the picture.
python 6_code/run/08_make_stills.py poster=76.6                    second 76.6 of the film as poster.png
python 6_code/run/08_make_stills.py one=5.25 two=65.4 three=79     several at once
About 1.5 to 3 minutes a picture on an Apple M4 Pro. The 22 finished ones are in 1_video/stills"""
from helpers import *
import scene_map
OUT, tmp = '8_work/9_new_stills', LOGS+'/stills_'+time.strftime('%H%M%S'); log = tmp+'/log.txt'
orders = [q.partition('=')[::2] for q in sys.argv[1:]]
if not orders or not all(n and t for n, t in orders): usage()
orders = [(n, scene_map.jobs(t+'s')[0]) for n, t in orders]; need('Blender', 'effectcraft-cli', draw=[job for _, job in orders]); os.makedirs(OUT, exist_ok=True); os.makedirs(tmp); ready = []
for name, (kind, shot, a, b, _) in orders:
    t = time.time(); size = ('w=3840', 'spp=32'); less = dict(CYCLES_CONCURRENT_STATES_MAX='1048576')          # so large a picture leaves less memory for rays
    if kind == 'black': print(name+': the film is black there'); continue
    if kind == 'ship': run(log, blender('6_code/scenes/light.py', shot, tmp, a, b, 1, *size, 'look=caw', scene='5_projects/carrier.blend'), **less); ready.append('%s=%d/%d' % (name, shot, a))
    else:
        c, d = next(q for q in scene_map.ISLAND if q[0] <= a < q[1]); run(log, blender('6_code/scenes/isle.py', tmp+'/isle', c, d, 1, *size, 'only=%d' % a), **less)
        run(log, [BPY, '6_code/post_production/isle_post.py', tmp+'/isle', tmp+'/joined', 'only=%d' % a]); ready.append('%s=m%d' % (name, a))
    print('%s drawn in %d s' % (name, time.time()-t), flush=True)
if ready: run(log, [BPY, '6_code/post_production/stills.py', tmp, OUT, *ready]); [print('%s/%s.png' % (OUT, q.partition('=')[0])) for q in ready]
