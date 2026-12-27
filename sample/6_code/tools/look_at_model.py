"""Pictures of a finished game model from the places you name, with its moving parts in any position, moved the way a game does it (parts.json).
python 6_code/tools/look_at_model.py model.glb out_prefix "name;eye x,y,z;target x,y,z;lens" ...
  pose=gun_up:12,turret:40   moves parts by their names in parts.json (turret = tank_turret), the parts that follow them move too
  hide=a,b   leaves objects out      turn=object:x/y/z:degrees, slide=object:x/y/z:metres, shape=object:shape key:0-1   for everything else
  size=1600x900 spp=48 light=.12 sun=210 floor=0 cpu=1
Example: python 6_code/tools/look_at_model.py 3_game_models/tank.glb 8_work/look/tank_ "side;0,-9,2.2;0,0,1.2;45" pose=turret:40 floor=0"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from computer import needs, use_card; needs('blender')
import bpy, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--')+1:]; o = dict(x.split('=',1) for x in a if '=' in x and ';' not in x); a = [x for x in a if not ('=' in x and ';' not in x)]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); s = bpy.context.scene
for x in bpy.data.objects:
    if x.name.startswith('Icosphere') or any(x.name.startswith(h) for h in o.get('hide','').split(',') if h): x.hide_render = True
print('NODES', len(bpy.data.objects), sorted(x.name for x in bpy.data.objects)[:80])
for q in [t for t in o.get('turn','').split(',') if t]:
    n, ax, d = q.split(':'); x = bpy.data.objects[n]; x.matrix_basis = x.matrix_basis @ Matrix.Rotation(math.radians(float(d)), 4, Vector([float(c) for c in ax.split('/')]))
if 'pose' in o:          # part:value with the axes, ranges and "follow" tables of parts.json, as a game would do it
    import json, os, numpy as np; J = json.load(open(os.path.dirname(a[0])+'/parts.json'))[os.path.basename(a[0])[:-4]]['parts']; N = os.path.basename(a[0])[:-4]+'_'; W = {k if k in J else N+k: float(v) for k, v in (q.split(':') for q in o['pose'].split(','))}; assert not set(W)-set(J), 'there is no such part, the model has: '+' '.join(sorted(J))
    for k, p in J.items():
        if p.get('follow', {}).get('part') in W: W[k] = float(np.interp(W[p['follow']['part']], *zip(*sorted(map(tuple, p['follow']['table'])))))
    for k, v in W.items(): x = bpy.data.objects[k]; ax = Vector(J[k]['axis_fbx']); x.matrix_basis = x.matrix_basis @ (Matrix.Rotation(math.radians(v), 4, ax) if J[k]['move'] == 'turn' else Matrix.Translation(ax*v)); print('POSE', k, round(v, 2))
for q in [t for t in o.get('slide','').split(',') if t]: n, ax, d = q.split(':'); x = bpy.data.objects[n]; x.matrix_basis = x.matrix_basis @ Matrix.Translation(Vector([float(c) for c in ax.split('/')])*float(d))
for q in [t for t in o.get('shape','').split(',') if t]: n, k, d = q.split(':'); bpy.data.objects[n].data.shape_keys.key_blocks[k].value = float(d)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; t = w.node_tree; sky = t.nodes.new('ShaderNodeTexSky'); sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(float(o.get('sun', 210))); t.links.new(sky.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = float(o.get('light', .12))
if 'floor' in o: bpy.ops.mesh.primitive_plane_add(size=400, location=(0,0,float(o['floor']))); m = bpy.data.materials.new('f'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12,.12,.13,1); bpy.context.object.data.materials.append(m)
s.render.engine = 'CYCLES'; 'cpu' in o or use_card(s); s.cycles.samples = int(o.get('spp', 48)); s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = [int(k) for k in o.get('size', '1600x900').split('x')]; s.view_settings.view_transform = 'AgX'
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.clip_start = .02; c.data.clip_end = 5000
for x in a[2:]:
    n, e, g, l = x.split(';'); e, g = (Vector([float(k) for k in q.split(',')]) for q in (e, g)); c.location = e; c.rotation_euler = (g-e).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = float(l); s.render.filepath = a[1]+n+'.jpg'; s.render.image_settings.file_format = 'JPEG'; bpy.ops.render.render(write_still=True)
