"""Clear-sky radiance (equirectangular) and sun irradiance from Blender's multiple-scattering atmosphere, in the environment-texture orientation."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender')          # HERE: the project folder
import bpy, sys, math, os
import numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1]; EL, AZ = math.radians(14.5), math.radians(120.0)      # sun: elevation, bearing from the bow towards port
sun = Vector((math.cos(EL)*math.cos(AZ), math.cos(EL)*math.sin(AZ), math.sin(EL)))
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
W = bpy.data.worlds.new('w'); sc.world = W; nt = W.node_tree; bg = [n for n in nt.nodes if n.type == 'BACKGROUND'][0]; sk = nt.nodes.new('ShaderNodeTexSky'); nt.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1
sk.sky_type = 'MULTIPLE_SCATTERING'; sk.sun_elevation = EL; sk.altitude = 40; sk.air_density = 1.0; sk.aerosol_density = 1.35; sk.ozone_density = 1.6; sk.sun_disc = False
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'; sc.view_settings.view_transform = 'Raw'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
def shot(path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = path; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(path, check_existing=False); a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3]
# find how the texture's sun_rotation maps to a bearing, then aim it: look straight at the expected direction and measure
def disc(rot):
    sk.sun_rotation = rot; sk.sun_disc = True; sk.sun_size = math.radians(.545); cam.data.type = 'PERSP'; cam.data.angle = math.radians(2.0); cam.location = (0, 0, 0); cam.rotation_euler = sun.to_track_quat('-Z', 'Y').to_euler(); a = shot(OUT+'/_s.exr', 200, 200); return a
best = max((math.pi/2-AZ, math.pi/2+AZ, AZ, -AZ), key=lambda r: disc(r).max()); a = disc(best); px = (2*math.tan(math.radians(1.0))/200)**2; core = a.max(-1) > .3*a.max(); E = (a[core]*px).sum(0); print('rotation', round(math.degrees(best), 1), 'disc pixels', core.sum(), 'sun irradiance', E.round(2)); assert core.sum() > 1000, 'sun not where expected'
sk.sun_disc = False; sk.sun_rotation = best; cam.data.type = 'PANO'; cam.data.panorama_type = 'EQUIRECTANGULAR'; cam.rotation_euler = (math.pi/2, 0, -math.pi/2); sky = shot(OUT+'/_p.exr', 2048, 1024)
u, v = np.meshgrid((np.arange(2048)+.5)/2048, (np.arange(1024)+.5)/1024); az = 2*math.pi*(.5-u); el = math.pi/2-math.pi*v; d = np.stack([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)], -1)
for flip in (0, 1):                                                                  # settle handedness by the glow around the sun
    s2 = sky[:, ::-1] if flip else sky
    for r in range(4):
        s3 = np.roll(s2, r*512, 1); m = (d@np.array(sun) > .995); val = s3[m].mean()
        if (flip, r) == (0, 0) or val > top[0]: top = (val, flip, r, s3)
sky = top[3]; print('orientation flip %d roll %d' % top[1:3]); up = d[..., 2] > 0; w = np.cos(el)*(math.pi/1024)*(2*math.pi/2048); hor = (sky*(w*np.maximum(d[..., 2], 0))[..., None]).sum((0, 1)); amb = (sky*(w*up)[..., None]).sum((0, 1))/(2*math.pi)
sky = sky.copy(); lo = sky[511]; sky[512:] = lo[None]*np.linspace(1, .25, 512)[:, None, None]
sky.astype(np.float32).tofile(OUT+'/sky.f32'); open(OUT+'/params.txt', 'w').write(' '.join('%.6g' % x for x in [*sun, *E, *amb, 0, 0, 11, .60, 720, 1750])); print('sky irradiance', hor.round(2), 'mean radiance', amb.round(3))
