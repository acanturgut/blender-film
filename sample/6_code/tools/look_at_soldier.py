"""Pictures of a person in the middle of a movement clip (soldiers.glb, crew.glb).
python 6_code/tools/look_at_soldier.py model.glb out_prefix "name;kit:clip:second;azimuth;height;distance;bone;lens" ...
  kit = which body, - hides it, kit! leaves the rifle out, kit/1 takes the lighter body LOD1      size=520x640 spp=24 cpu=1
Example: ... -- 3_game_models/soldiers.glb 8_work/look/run_ "a;rifleman:run:0.4;-60;.1;3.2;spine_02;50\""""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from computer import needs, use_card; needs('blender')
import bpy, math, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; O = dict(x.split('=') for x in a[2:] if ';' not in x and '=' in x); t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); s = bpy.context.scene; fps = s.render.fps
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); M = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm]; print('MESHES', sorted(o.name for o in M)); print('ACTIONS', len(bpy.data.actions), 'fps', fps)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; t = w.node_tree; sky = t.nodes.new('ShaderNodeTexSky'); sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(float(O.get('sun', 210))); t.links.new(sky.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = float(O.get('light', .12))
bpy.ops.mesh.primitive_plane_add(size=60); m = bpy.data.materials.new('f'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .13, 1); bpy.context.object.data.materials.append(m)
s.render.engine = 'CYCLES'
'cpu' in O or use_card(s)
s.cycles.samples = int(O.get('spp', 24)); s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = map(int, O.get('size', '520x640').split('x')); s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 88; s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = float(O.get('exp', 0))
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.clip_start = .01
for x in a[2:]:
    if ';' not in x: continue
    name, who, az, up, dist, bone, lens = x.split(';'); b, clip, sec = who.split(':'); act = next(q for q in bpy.data.actions if q.name == clip or q.name.startswith(clip+'_Arm') or q.name.startswith(clip+'.')); arm.animation_data_create(); [setattr(n, 'mute', True) for n in arm.animation_data.nla_tracks]; arm.animation_data.action = act
    if getattr(act, 'slots', None): arm.animation_data.action_slot = act.slots[0]
    f = float(sec)*fps; s.frame_set(int(f), subframe=f % 1); gun = not b.endswith('!'); b, _, l = b.rstrip('!').partition('/'); l = l or '0'
    for o in M: o.hide_render = not (o.name == '%s_LOD%s' % (b, l) or gun and o.name == 'rifle_LOD%s' % l)
    g = (arm.matrix_world @ arm.pose.bones[bone].head).copy(); r = math.radians(float(az)); c.location = g+Vector((float(dist)*math.cos(r), float(dist)*math.sin(r), float(up))); c.rotation_euler = (g-c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = float(lens); s.render.filepath = a[1]+name+'.jpg'; bpy.ops.render.render(write_still=True)
print('DONE %.0fs' % (time.time()-t0))
