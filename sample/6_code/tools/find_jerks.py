"""Finds single pictures in which a body jumps: every clip of a model with a skeleton is played, and each joint may not move much further in one picture than in the pictures round it.
python 6_code/tools/find_jerks.py 3_game_models/soldiers.glb
A run or a jump is fast but even, so it gives small numbers. More than 3 times its neighbours and more than 6 cm: look at that picture."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from computer import needs; needs('blender')
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1]); s = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in list(bpy.data.objects):
    if o.type == 'MESH': bpy.data.objects.remove(o)          # only the skeleton is needed, that is 20 times faster
arm.animation_data_create(); [setattr(n, 'mute', True) for n in arm.animation_data.nla_tracks]; names = [b.name for b in arm.pose.bones]; out = []
for act in bpy.data.actions:
    arm.animation_data.action = act
    if getattr(act, 'slots', None): arm.animation_data.action_slot = act.slots[0]
    a, b = map(round, act.frame_range); P = []
    for f in range(a, b+1): s.frame_set(f); P.append([b_.head[:] for b_ in arm.pose.bones])
    if len(P) < 4: continue
    d = np.linalg.norm(np.diff(np.array(P), axis=0), axis=2); n = np.maximum(d[:-2], d[2:]); r = np.where(d[1:-1] > .06, d[1:-1]/np.maximum(n, .01), 0); i, j = np.unravel_index(r.argmax(), r.shape); out.append((r.max(), act.name, a+int(i)+1, names[j], d[i+1, j]))
for r, n, f, j, m in sorted(out, reverse=True)[:12]: print('%-6s %-24s %.1f times its neighbours   picture %d, %s, %.0f cm' % ('LOOK' if r > 3 else 'fine', n, r, f, j, m*100))
print('%d clips, %d to look at' % (len(out), sum(q[0] > 3 for q in out)))
