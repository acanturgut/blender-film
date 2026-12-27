"""Second light for the film: the shadows of the real clouds wander over sea and ships, sun shafts hang in the air over the deck, the deck is wet and mirrors, light bounces further.
python 6_code/scenes/light.py <what film.py takes> [look=cawb]   c clouds' shadows, a air, b sunbeams, w wet deck   ->  6_code/scenes/film.py with this light"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs, on_card; needs('blender', HERE+'/5_projects/carrier.blend')          # HERE: the project folder
import sys, os, math
import numpy as np, bpy

SUN = np.array((-.484074, .83844, .25038)); KM, PX, TOP, WIND = 48000, 4096, 600., 10.
PLACE = (-11602., -20414.)                                           # this spot of the map lies over the ship: she stands in the sun, dark sea begins right behind her
def shadow_map():
    """how much sun gets through the clouds to every place on the sea: the same clouds that stand in the sky of the film"""
    p = HERE+'/8_work/simulations/sky/cloud_shadow.exr'
    if not os.path.exists(p):
        import OpenImageIO as oiio
        on_card('clouds', 'shadow', PX, KM, HERE+'/8_work/simulations/sky/sky.f32', HERE+'/8_work/simulations/sky/params.txt', HERE+'/8_work/simulations/sky/cloud_shadow.f32'); a = np.fromfile(HERE+'/8_work/simulations/sky/cloud_shadow.f32', np.float32).reshape(PX, PX, 1)
        o = oiio.ImageOutput.create(p); s = oiio.ImageSpec(PX, PX, 1, 'half'); o.open(p, s); o.write_image(a); o.close(); os.remove(HERE+'/8_work/simulations/sky/cloud_shadow.f32')
    return p
def clouds(t0, n, fps=24., least=.06):
    """a sheet high above the ships that only sunbeams notice: any other ray goes through as if it were not there"""
    me = bpy.data.meshes.new('CloudShadow'); h = 1.5*KM; me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((-1, -1), (2, -1), (2, 2), (-1, 2)))]
    m = bpy.data.materials.new('cloudshadow'); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links; im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(shadow_map(), check_existing=True); im.image.colorspace_settings.name = 'Non-Color'; im.extension = 'REPEAT'
    g = N.new('ShaderNodeNewGeometry'); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = tuple(SUN); a = N.new('ShaderNodeMath'); a.operation = 'ABSOLUTE'; c = N.new('ShaderNodeMath'); c.operation = 'GREATER_THAN'; c.inputs[1].default_value = math.cos(math.radians(.6)); lo = N.new('ShaderNodeMath'); lo.operation = 'MAXIMUM'; lo.inputs[1].default_value = least
    mx = N.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs[2].default_value = 1.; t = N.new('ShaderNodeBsdfTransparent'); o = N.new('ShaderNodeOutputMaterial')
    for p, q in ((g.outputs['Incoming'], d.inputs[0]), (d.outputs['Value'], a.inputs[0]), (a.outputs[0], c.inputs[0]), (c.outputs[0], mx.inputs[0]), (im.outputs[0], lo.inputs[0]), (lo.outputs[0], mx.inputs[3]), (mx.outputs[0], t.inputs[0]), (t.outputs[0], o.inputs[0])): L.new(p, q)
    me.materials.append(m); s = bpy.data.objects.new('CloudShadow', me); bpy.context.scene.collection.objects.link(s); s.visible_camera = False; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    for f in (0, n): s.location = (SUN[0]/SUN[2]*TOP-PLACE[0]-WIND*(t0+f/fps), SUN[1]/SUN[2]*TOP-PLACE[1], TOP); s.keyframe_insert('location', frame=f)          # they drift aft with the clock of the film, so the light goes on from scene to scene
    return s
def air(dens=.00032, size=(520., 300., 46.), at=(20., 0., 41.)):
    """thin salt haze over the deck: where a wing or the tower cuts the sun off, the shaft of shadow is seen in the air"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.object; o.name = 'Air'; o.scale = size; m = bpy.data.materials.new('air'); nt = m.node_tree; nt.nodes.clear(); v = nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = (.97, .98, 1., 1); v.inputs['Density'].default_value = dens; v.inputs['Anisotropy'].default_value = .72; q = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(v.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
def beams(dens=4.5e-5, wide=22000., high=590.):
    """sea air over the whole view: where the sun gets through the clouds it draws beams down to the water, and far ships stand back in the haze"""
    o = air(dens, (wide, wide, high), (0, 0, high/2+.5)); o.name = 'Beams'; return o
def wet(more=.085):
    """rain and spray have left more water: bigger puddles that mirror jets, crew and sky"""
    nt = bpy.data.materials['deck'].node_tree; r = [q for q in nt.nodes if q.type == 'MAP_RANGE' and abs(q.inputs[1].default_value-.585) < 1e-4]; assert len(r) == 1; r[0].inputs[1].default_value -= more; r[0].inputs[2].default_value -= more*.75
    b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'); k = b.inputs['Coat Weight'].links[0].from_node; k.inputs[1].default_value = .97
    # only the deepest water is a mirror: over the grit of the deck the film is thin and the reflections smear
    new = lambda t, **a: (lambda q: ([q.inputs[i.replace('_', ' ')].__setattr__('default_value', v) for i, v in a.items()], q)[1])(nt.nodes.new(t)); g, z, m = new('ShaderNodeNewGeometry'), new('ShaderNodeTexNoise', Scale=.55, Detail=6., Roughness=.62), new('ShaderNodeMapRange', From_Min=.36, From_Max=.66, To_Min=.045, To_Max=.21); nt.links.new(g.outputs['Position'], z.inputs['Vector']); nt.links.new(z.outputs[0], m.inputs['Value']); nt.links.new(m.outputs[0], b.inputs['Coat Roughness'])
def apply(k, opt, t0, n):
    look = opt.get('look', 'caw'); cy = bpy.context.scene.cycles
    if look == '0': return
    if 'c' in look: clouds(t0, n)
    if 'a' in look and k in (3, 4, 5, 6, 7, 10, 11, 14): air(float(opt.get('dens', .00032)))
    if 'b' in look and k in (1, 2, 8, 9, 12): beams(float(opt.get('bdens', 4.5e-5)))
    if 'w' in look: wet()
    if opt.get('tx', '1') != '0':                                     # only those parts of the big textures that the camera sees are loaded: a third of the memory
        os.makedirs(HERE+'/8_work/texture_cache', exist_ok=True); bpy.context.preferences.filepaths.texture_cache_directory = HERE+'/8_work/texture_cache'; bpy.context.scene.render.use_texture_cache = bpy.context.scene.render.use_auto_generate_texture_cache = True
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.sample_clamp_indirect, cy.blur_glossy, cy.transparent_max_bounces = 10, 5, 6, 16., .2, 16
if __name__ == '__main__':
    s = open(HERE+'/6_code/scenes/film.py').read(); a = "    if 'thr' in opt:"; assert s.count(a) == 1; exec(compile(s.replace(a, "    import light; light.apply(k, opt, began(k), n)\n"+a), HERE+'/6_code/scenes/film.py', 'exec'), {'__name__': '__main__', '__file__': HERE+'/6_code/scenes/film.py'})
