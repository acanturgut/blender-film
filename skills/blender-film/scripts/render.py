"""Draws the pictures of a scene one by one and can be stopped and started at any time: finished pictures are skipped.

    blender -b scene.blend -P render.py -- <card> <number of cards> <folder> [step=1] [spp=24]

    one graphics card:    blender -b scene.blend -P render.py -- 0 1 work/frames
    two cards, in two terminals at the same time:    ... -- 0 2 work/frames    and    ... -- 1 2 work/frames
    a first look at every tenth picture:    blender -b scene.blend -P render.py -- 0 1 work/frames step=10

Works on Windows, Linux and Mac, with cards from NVIDIA, AMD, Intel and Apple. Blender crashes now and then in long nights, so start it from a loop:

    python render.py scene.blend 0 1 work/frames          tries again as long as new pictures appear, prints time per picture"""
import os, re, sys, time

def draw(card, cards, out, step=1, spp=0):
    import bpy
    os.makedirs(out, exist_ok=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try: prefs.compute_device_type = kind
        except TypeError: continue                      # this Blender was built without it
        prefs.get_devices(); gpus = sorted((d for d in prefs.devices if d.type == kind), key=lambda d: d.id)
        if gpus: break
    else: sys.exit('no graphics card found. Drawing with the processor alone is many times slower: choose it by hand in Blender if you really want it')
    for d in prefs.devices: d.use = False
    gpus[card % len(gpus)].use = True; sc.cycles.device = 'GPU'; print('card', card, '->', gpus[card % len(gpus)].name, kind, flush=True)
    if spp: sc.cycles.samples = spp
    r = sc.render; r.use_persistent_data = True         # the scene stays loaded between two pictures
    r.use_file_extension = False; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'
    for f in range(sc.frame_start+card*step, sc.frame_end+1, cards*step):
        path = os.path.join(out, 'f_%05d.exr' % f)
        if os.path.exists(path): continue
        t = time.time(); sc.frame_set(f); r.filepath = path+'.part'; bpy.ops.render.render(write_still=True)
        os.replace(path+'.part', path)                  # a half-written picture never counts as finished
        print('picture %d  %.1f s' % (f, time.time()-t), flush=True)
    print('ALL DONE', flush=True)

def program():
    """where Blender is: the variable BLENDER, the PATH, or the usual places after an installation, the newest first"""
    import glob, shutil
    places = [os.environ.get('ProgramFiles', 'C:/Program Files')+'/Blender Foundation/Blender*/blender.exe', '/Applications/Blender*.app/Contents/MacOS/Blender', '~/Applications/Blender*.app/Contents/MacOS/Blender', '/opt/blender*/blender', '~/blender-*/blender', '~/Downloads/blender-*/blender']
    found = [p for q in places for p in sorted(glob.glob(os.path.expanduser(q)), key=lambda p: [int(n) for n in re.findall(r'\d+', p)], reverse=True)]
    return os.environ.get('BLENDER') or shutil.which('blender') or next(iter(found), None) or sys.exit('Blender was not found. Set the variable BLENDER to the full path of the program')

def loop(blend, *args):
    """starts Blender again after a crash; stops when three starts in a row bring no new picture"""
    import subprocess
    exe = program(); out = args[2]; bad = 0
    count = lambda: len([f for f in os.listdir(out) if f.endswith('.exr')]) if os.path.isdir(out) else 0
    while bad < 3:
        n, t, words, done = count(), time.time(), [], False; p = subprocess.Popen([exe, '-b', '--factory-startup', blend, '-P', os.path.abspath(__file__), '--', *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        for l in p.stdout:
            done |= l.startswith('ALL DONE')
            if l.startswith(('picture ', 'card ')): print(l, end='', flush=True)
            elif l.strip(): words = (words+[l.strip()])[-300:]
        p.wait(); new = count()-n
        if new: print('%d new pictures, %.1f s each, start of Blender included' % (new, (time.time()-t)/new), flush=True)
        if done: return print('finished: %d pictures in %s' % (count(), out))
        bad = 0 if new else bad+1; words = [l for l in words if re.search('error|cannot|no such|not found', l, re.I)] or words
        print('Blender stopped with result %s, starting again. Its last words: %s' % (p.returncode, ' | '.join(words[-3:])[-500:]), flush=True)
    sys.exit('three starts without a new picture: read the last words above')

if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]; K = {k: int(v) for k, v in (a.split('=') for a in A if '=' in a)}; W = [a for a in A if '=' not in a]
    if '--' in sys.argv: draw(int(W[0]), int(W[1]), os.path.abspath(W[2]), **K)
    elif len(W) == 4: loop(W[0], *W[1:], *(a for a in A if '=' in a))
    else: sys.exit(__doc__)
