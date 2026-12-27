"""A quick look at a scene in the colours of the film: three small pictures in one or two minutes, before you draw for hours. Every look gets its own folder, so before and after lie side by side.
python 6_code/run/04_look.py 4              scene 4 (all numbers: python 6_code/scenes/scene_map.py)
python 6_code/run/04_look.py 75.4s          the picture at this second of the film
python 6_code/run/04_look.py 17 w=1920 spp=32          full size and full quality"""
from helpers import *
import scene_map
size = {'w': 960, 'spp': 12, **{k: int(v) for k, v in (q.split('=') for q in sys.argv[1:] if '=' in q)}}; scenes = [q for q in sys.argv[1:] if '=' not in q]
if not scenes or len(size) > 2: usage()
jobs = {x: scene_map.jobs(x) for x in scenes}; need('Blender', draw=[q for x in scenes for q in jobs[x]]); size = ['%s=%d' % q for q in size.items()]
for x in scenes:
    out = '8_work/look/scene_%s_%s' % (x, time.strftime('%H%M%S')); log = out+'/log.txt'; os.makedirs(out); t = time.time(); made = []
    print('scene %s: drawing. One or two minutes, the very first time up to five, because the graphics card translates all materials' % x, flush=True)
    for kind, shot, a, b, name in jobs[x]:
        if kind == 'black': print('scene %s is black' % x); continue
        n, step = b-a, (b-a)*2//5; f = [a+n//10+step*i for i in range(3)] if step else [a]; only = ','.join(map(str, f))          # near the beginning, in the middle, near the end
        if kind == 'ship':
            run(log, blender('6_code/scenes/light.py', shot, out, f[0], f[-1]+1, step or 1, *size, 'look=caw', scene='5_projects/carrier.blend')); run(log, [BPY, '6_code/post_production/grade.py', out, shot, 0, 9999, 1, size[0]]); made += ['%s/png/s%d_%04d.png' % (out, shot, i) for i in f]
        else:
            for c, d in scene_map.ISLAND:
                g = [i for i in f if c <= i < d]
                if g: run(log, blender('6_code/scenes/isle.py', out, c, d, 1, *size, 'only='+','.join(map(str, g))))
            run(log, [BPY, '6_code/post_production/isle_post.py', out, out+'/joined', 'only='+only, 'jpg=%s/island.jpg' % out, 'cols=1']); made.append(out+'/island.jpg')
    if not made: continue
    run(log, [PY, '-c', "import sys; from PIL import Image; I = [Image.open(p).convert('RGB') for p in sys.argv[2:]]; o = Image.new('RGB', (I[0].width, sum(i.height for i in I))); y = 0\nfor i in I: o.paste(i, (0, y)); y += i.height\no.save(sys.argv[1], quality=94)", out+'/look.jpg', *made])
    print('scene %s in %d s: %s/look.jpg' % (x, time.time()-t, out), flush=True)
    if sys.stdout.isatty(): show(out+'/look.jpg')          # you started it by hand
