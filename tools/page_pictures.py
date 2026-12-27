"""Makes the pictures of the front page out of the real film: its pictures, its sound, its flight path and its game models. Only for the computer on which the film was made (Mac fonts, complete project folder).
    python tools/page_pictures.py <carrier-strike-video-sample> [preview line island plate moments table]"""
import math, os, re, subprocess, sys, tempfile
MEDIA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/media/'; TEMP = tempfile.gettempdir()+'/blender_film_page/'

# what lies on the plate, all rows to scale: pixels per metre, then (model, part in the file, name)
PLATE = [
    (2.42, [('supply_ship', '', 'Supply ship'), ('carrier_ship', '', 'Carrier'), ('cruiser', '', 'Cruiser'), ('destroyer', '', 'Destroyer')]),
    (40, [('f18', '', 'F/A-18E fighter'), ('crew', 'pilot_LOD0@idle_arms_crossed', 'Pilot'), ('e2d', '', 'E-2D radar plane'), ('mh60', '', 'MH-60R helicopter')]),
    (40, [('launcher', '', 'Missile launcher'), ('soldiers', 'rifleman_LOD0@stand', 'Soldier'), ('radar', '', 'Radar'), ('loader', '', 'Loader'), ('lorry', 'lorry', 'Lorry')]),
    (40, [('tank', '', 'Tank'), ('flak', 'flak', 'Twin gun'), ('jeep', '', 'Jeep')]+[('crew', 'crew_%s_LOD0@%s' % q, 'Deck crew' if q[0] == 'yellow' else '') for q in (('yellow', 'idle_hips'), ('green', 'idle'), ('brown', 'idle_arms_crossed'), ('blue', 'idle'), ('purple', 'idle_hips'), ('red', 'idle'), ('white', 'idle_arms_crossed'))]+[('deck_gear', 'firetruck', 'Fire truck'), ('deck_gear', 'crane', 'Deck crane')])]

def in_blender(root):
    """what only Blender can do: every model from its side, without perspective, transparent; and one picture of the film on its way from Blender to the cut"""
    import bpy, numpy as np, OpenImageIO as oiio
    sys.path[:0] = [root+'/6_code']; import folders
    for name, f in (('2_blender', '2_raw_island_pictures/i0526.exr'), ('3_weather', '4_plates/s13_0463.exr')):
        D = {}
        for i in range(oiio.ImageBuf(root+'/8_work/'+f).nsubimages): b = oiio.ImageBuf(root+'/8_work/'+f, i, 0); a = b.get_pixels(oiio.FLOAT); D.update({c: a[..., k] for k, c in enumerate(b.spec().channelnames)})
        n = next(k[:-1] for k in D if k in ('R', 'Combined.R') or k.endswith('.Combined.R')); a = np.nan_to_num(np.stack([D[n+c] for c in 'RGB'], -1), posinf=60).clip(0, 60)*2**.05; h, w, _ = a.shape
        b = oiio.ImageBuf(oiio.ImageSpec(w, h, 3, oiio.FLOAT)); b.set_pixels(oiio.ROI(), np.ascontiguousarray(a.astype(np.float32))); oiio.ImageBufAlgo.ociodisplay(b, 'sRGB', 'AgX', 'Linear Rec.709', colorconfig=folders.OCIO).write(TEMP+name+'.png', oiio.UINT8)
    from mathutils import Vector
    top = lambda o: top(o.parent) if o.parent else o
    for ppm, row in PLATE:
        for model, part, _ in row:
            part, _, move = part.partition('@')
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='%s/3_game_models/%s.glb' % (root, model)); sc = bpy.context.scene; bpy.context.view_layer.update()
            M = [o for o in bpy.data.objects if o.type == 'MESH']; keep = [o for o in M if part in ('', top(o).name.split('.')[0], o.name)]
            for o in M: o.hide_render = o not in keep
            if move:                                   # people stand in a clip of the model, not in the pose of the tailor
                a = next(o for o in bpy.data.objects if o.type == 'ARMATURE').animation_data; act = bpy.data.actions[move]; [setattr(t, 'mute', True) for t in a.nla_tracks]; a.action = act; a.action_slot = act.slots[0]; sc.frame_set(12)
            G = bpy.context.evaluated_depsgraph_get(); P = [e.matrix_world@v.co for o in keep for e in [o.evaluated_get(G)] for v in e.data.vertices] if move else [o.matrix_world@Vector(c) for o in keep for c in o.bound_box]; lo, hi = Vector(map(min, zip(*P))), Vector(map(max, zip(*P))); lo.z = -14 if ppm < 10 else 0          # all ships float at the same height, all wheels stand on the same ground
            w, h = (math.ceil(q*ppm)+8 for q in (hi.y-lo.y if move else hi.x-lo.x, hi.z-lo.z))
            cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(w, h)/ppm; cam.data.clip_end = 3000; cam.location = (hi.x+60 if move else (lo.x+hi.x)/2, (lo.y+hi.y)/2 if move else lo.y-60, (lo.z+hi.z)/2); cam.rotation_euler = (math.pi/2, 0, math.pi/2 if move else 0)          # machines from the side, people from the front
            sun = bpy.data.objects.new('S', bpy.data.lights.new('S', 'SUN')); sun.data.energy = 4.2; sun.data.angle = .05; sun.rotation_euler = [math.radians(q) for q in (48, -18, 62 if move else -28)]; sc.collection.objects.link(sun)
            sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background'].inputs; b[0].default_value = (.60, .68, .80, 1); b[1].default_value = .75
            sc.render.engine = 'CYCLES'; sc.render.film_transparent = True; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .35
            p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in p.devices]; sc.cycles.device = 'GPU'
            sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = '%s%s_%s.png' % (TEMP, model, part); bpy.ops.render.render(write_still=True); print('SIDE', model, part, w, h, 'length %.1f m' % (hi.x-lo.x), flush=True)

if 'bpy' in sys.modules: in_blender(sys.argv[-1]); sys.exit()

import numpy as np
from PIL import Image, ImageDraw, ImageFont
W = 2304                                               # one column for every picture of the film
INK = {'dark': ((230, 237, 243), (145, 152, 161), (247, 129, 62)), 'light': ((31, 35, 40), (89, 99, 110), (196, 72, 4))}          # text, quiet text, the one colour: readable on GitHub's dark and light page
font = lambda s: ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', s)

def save(im, name, q=86): im.save(MEDIA+name, quality=q, **({'method': 6} if name.endswith('.webp') else {})); print('%-28s %4d x %4d  %5d KB' % (name, *im.size, os.path.getsize(MEDIA+name)//1024))
def pipe(film, *how, start=None): return np.frombuffer(subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', *(['-ss', str(start[0]), '-t', str(start[1])] if start else []), '-i', film, *how, '-'], check=True, capture_output=True).stdout, np.uint8)
def frame(film, t, w=1148):
    a = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', '%.4f' % max(0, t-.0104), '-i', film, '-frames:v', '1', '-vf', 'scale=%d:-2:flags=lanczos' % w, '-f', 'image2pipe', '-c:v', 'png', '-'], check=True, capture_output=True).stdout
    import io; return Image.open(io.BytesIO(a)).convert('RGB')

def preview(root, w=1200, fps=16, q=65, out='preview.webp'):          # 7 MB; below q=60 the sky gets blocks, method=6 needs minutes and saves little
    """the moving picture at the top: thirteen short pieces of the film, without sound"""
    P = [(3.7, 1.3), (13.1, 1.3), (16.6, .9), (26.6, 1), (28.9, .75), (35.6, 1.2), (53.4, 1.5), (59.4, 1.2), (67.2, 1.1), (75.3, .9), (78.45, 2), (82.6, 1), (91.2, 1.4)]; h = round(w*.42/2)*2; I = []
    for a, d in P: I += [Image.fromarray(k) for k in pipe(root+'/1_video/carrier_strike_headphones.mp4', '-an', '-vf', 'fps=%d,scale=%d:%d:flags=lanczos' % (fps, w, h), '-f', 'rawvideo', '-pix_fmt', 'rgb24', start=(a, d)).reshape(-1, h, w, 3)]
    I[0].save(MEDIA+out, save_all=True, append_images=I[1:], duration=round(1000/fps), loop=0, quality=q, method=4); print('%s: %d pictures of %d x %d, %.1f s, %.1f MB' % (out, len(I), w, h, len(I)/fps, os.path.getsize(MEDIA+out)/1e6))

def line(root):
    """the whole film as one line: the middle column of all 2,304 pictures side by side, below it song, noises and radio"""
    H = 402; a = pipe(root+'/1_video/carrier_strike_headphones.mp4', '-vf', 'crop=8:804:956:0,scale=1:%d:flags=area' % H, '-f', 'rawvideo', '-pix_fmt', 'rgb24').reshape(-1, H, 3); assert len(a) == W, len(a); slit = Image.fromarray(a.transpose(1, 0, 2).copy())
    def loud(n): s = pipe(root+'/4_sound/mix/%s.wav' % n, '-ac', '1', '-ar', '48000', '-f', 'f32le').view(np.float32)[:W*2000].reshape(W, 2000); q = np.sqrt((s**2).mean(1)); return np.clip(q/np.percentile(q, 99.5), 0, 1.1)**.8
    lanes = [('Song', loud('song_only')), ('Jets, sea, weapons', loud('effects_only')), ('Radio', loud('radio_only'))]
    marks = [(0, 'In the cloud'), (10.5, 'The bow'), (17.25, 'On the catapult'), (28.5, 'Launch'), (34, 'Round the ship'), (45, 'Target'), (52.5, 'The gorge'), (59, 'Over the top'), (66.5, 'Missiles'), (74, 'Bomb'), (78.4, 'Hit'), (88.5, 'Home')]
    say = [(5.8, 'Cleared for the flyby.'), (15.45, 'Three oh one on cat two!'), (33.35, 'Good shot!'), (45.6, "You're cleared hot."), (53.95, 'That gap is way too small!'), (70.6, 'Did you just roll around a missile?!'), (92.05, 'Welcome home.')]
    for mode, (ink, quiet, hot) in INK.items():
        im = Image.new('RGBA', (W, 948), (0, 0, 0, 0)); d = ImageDraw.Draw(im); im.paste(slit, (0, 0)); at = lambda t, s, f: min(t*24, W-d.textlength(s, f)); A, B = font(40), font(33)
        for t, s in marks: d.text((at(t, s, A), 420), s, font=A, fill=hot if s == 'Hit' else ink)
        for t in range(0, 97, 12): s = '%d s' % t; d.text((at(t, s, B), 464), s, font=B, fill=quiet)
        for k, (name, v) in enumerate(lanes):
            y = 590+k*132; h = 48; d.text((0, y-h-34), name, font=B, fill=quiet)
            for i in range(W): q = max(1, v[i]*h); d.line([(i, y-q), (i, y+q)], fill=hot if k == 2 else ink)
        for t, s in say: d.text((at(t, s, B), 912), s, font=B, fill=ink)
        save(im, 'line_%s.webp' % mode, 88)

def island(root):
    """the real terrain from above with the real flight of the lead jet, seconds of the film, and the same flight from the side"""
    sys.path[:0] = [root+'/6_code']; import folders, mission as X
    g = X.ground(); x0, x1, y1 = -2420., 7000., 1900.; w, h = W, round(W*2*y1/(x1-x0)); s = (x1-x0)/w; px = lambda x, y: ((np.asarray(x)-x0)/s, (y1-np.asarray(y))/s)
    gx, gy = np.meshgrid(x0+(np.arange(w)+.5)*s, y1-(np.arange(h)+.5)*s); in_ = (gx > g[0][0]) & (gx < g[0][-1]) & (abs(gy) < g[1][-1]); Z = np.where(in_, X.height(g, np.clip(gx, g[0][0], g[0][-1]), np.clip(gy, g[1][0], g[1][-1])), -9.)
    from PIL import ImageFilter
    soft = Z
    for ax in (0, 1): soft = sum(c*np.roll(soft, i, ax) for i, c in zip(range(-3, 4), (1, 6, 15, 20, 15, 6, 1)))/64
    dy, dx = np.gradient(soft, s); n = np.stack([-dx, dy, np.ones_like(Z)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); L = np.array([-.55, .50, .67]); light = np.clip((n*L).sum(2), 0, 1)/.67          # light from the upper left, as on printed maps
    ramp = lambda z, *P: np.stack([np.interp(z, [p[0] for p in P], [p[1][c] for p in P]) for c in range(3)], 2); land = ramp(Z, (0, (196, 178, 140)), (60, (150, 142, 104)), (180, (128, 116, 86)), (360, (150, 132, 108)), (600, (206, 196, 180)))*(.46+.56*light[..., None])
    shore = np.asarray(Image.fromarray(np.where(Z > 0, 255, 0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), float)[..., None]/255; sea = np.array((13, 58, 77.))*(1-shore)+np.array((52, 142, 150.))*shore; C = np.where((Z > 0)[..., None], land, sea)
    for z in range(100, 700, 100): e = (Z > z) ^ np.roll(Z > z, 1, 0) | (Z > z) ^ np.roll(Z > z, 1, 1); C[e] = C[e]*.72
    side = 470; im = Image.new('RGB', (w, h+side), (10, 30, 41)); im.paste(Image.fromarray(np.clip(C, 0, 255).astype(np.uint8)), (0, 0)); k = 2; big = im.resize((w*k, (h+side)*k), Image.LANCZOS); d = ImageDraw.Draw(big)
    import re; yard = ''.join(open('%s/6_code/island_base/%s.py' % (root, n)).read() for n in ('base', 'yard')); lists = {'X': X, 'TX': X.TX}
    for n in ('GUNS', 'ROADS', 'HOUSES'): exec(re.search(r'\b%s = ([\[(].*?[\])])(?=$|;)' % n, yard, re.M | re.S)[0], lists)
    for n, c in (('ROADS', (186, 176, 140)), ('HOUSES', (60, 54, 44))):
        for _, x, y, l, b, a, *_ in lists[n]: q = math.radians(a); d.polygon([tuple(float(e)*k for e in px(X.TX+x+i*l/2*math.cos(q)-j*b/2*math.sin(q), y+i*l/2*math.sin(q)+j*b/2*math.cos(q))) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], fill=c)
    white, hot, quiet = (255, 255, 255), (255, 138, 60), (168, 196, 206)
    m = np.arange(3.0, 46.5, 1/48); P = X.JETS[0].at(X.W(m))[0]; u, v = px(P[:, 0], P[:, 1]); base = h+side-64; zy = lambda z: base-np.asarray(z)/s*1.
    prof = X.height(g, np.clip(gx[0], g[0][0], g[0][-1]), np.interp(gx[0], P[:, 0], P[:, 1])); prof = np.where((gx[0] > g[0][0]) & (gx[0] < g[0][-1]), prof, -9); top = np.array([Z[:, i].max() for i in range(w)])
    d.polygon([(0, base*k)]+[(i*k, float(zy(max(z, 0)))*k) for i, z in enumerate(top)]+[(w*k, base*k)], fill=(24, 56, 66)); d.polygon([(0, base*k)]+[(i*k, float(zy(max(z, 0)))*k) for i, z in enumerate(prof)]+[(w*k, base*k)], fill=(120, 110, 84)); d.rectangle([0, base*k, w*k, (h+side)*k], fill=(13, 58, 77))
    on = u < w-4
    for a, b, wd in ((u, v, 9), (u, zy(P[:, 2]), 7)): d.line([(q*k, r*k) for q, r in zip(a[on], b[on])], fill=white, width=wd*k//2, joint='curve')
    T, Q = font(46*k), font(36*k)
    for t, words, dx_, dy_, sx_, sy_ in ((48, 'rolls in, upside down', -8, 24, 12, -56), (54, 'into the gorge', -30, 38, -30, -66), (59, 'straight up the wall', -60, -92, -84, -58), (64, 'seen by the base', -70, 30, 8, -64), (70, 'round the missile', -90, -84, -26, -68), (74.25, 'bomb away', -128, 28, -10, -70), (78.4, 'hit', 16, 14, 18, -58), (84.5, 'out of the smoke', -60, -84, 26, -14)):
        p = X.JETS[0].at(X.W(np.array([t-42])))[0][0] if words != 'hit' else np.array([X.TX, 0., X.TZ]); a, b = px(p[0], p[1]); c = hot if words == 'hit' else white
        for q, r, ox, oy in ((float(a), float(b), dx_, dy_), (float(a), float(zy(p[2])), sx_, sy_)):
            if q > w-10: continue
            d.ellipse([(q-9)*k, (r-9)*k, (q+9)*k, (r+9)*k], fill=c, outline=(10, 30, 41), width=3*k)
            lab = '%g s' % t; d.text(((q+ox)*k, (r+oy)*k), lab, font=T, fill=c, stroke_width=3*k, stroke_fill=(10, 30, 41))
            if (ox, oy) == (dx_, dy_): d.text(((q+ox+d.textlength(lab, T)/k+12)*k, (r+oy+8)*k), words, font=Q, fill=c, stroke_width=3*k, stroke_fill=(10, 30, 41))
    for q, z, ox, oy in ((P[0, 0], P[0, 2], 0, 14), (P[on][-1, 0], P[on][-1, 2], 14, -16)): d.text(((float(px(q, 0)[0])+ox)*k, (float(zy(z))+oy)*k), '{:,.0f} m high'.format(z), font=Q, fill=quiet)
    km = 1000/s; d.line([(40*k, (h-40)*k), ((40+km)*k, (h-40)*k)], fill=white, width=4*k); d.text((44*k, (h-90)*k), '1 km', font=Q, fill=white); d.text((40*k, (h+24)*k), 'The same flight from the side, heights not stretched', font=Q, fill=quiet)
    save(big.resize((w, h+side), Image.LANCZOS), 'map.webp', 84)

def blender(root):
    """starts the part above once; to do it again, throw TEMP away"""
    if not os.path.exists(TEMP+'done'): os.makedirs(TEMP, exist_ok=True); sys.path[:0] = [root+'/6_code']; import folders; subprocess.run([folders.BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', os.path.abspath(__file__), '--', root], check=True, stdout=open(TEMP+'log.txt', 'w'), stderr=subprocess.STDOUT); open(TEMP+'done', 'w').close()

def plate(root):
    """all machines of the film in their real sizes, ships in one scale and everything else in another"""
    blender(root); rows = []
    for ppm, row in PLATE: rows.append((ppm, [(Image.open('%s%s_%s.png' % (TEMP, m, q.partition('@')[0])), n) for m, q, n in row]))
    metres = {l.split()[1]+' '+(l.split()[2] if not l.split()[2].isdigit() else ''): l.split()[-2] for l in open(TEMP+'log.txt') if l.startswith('SIDE')}; jet = rows[1][1][0][0]; tiny = jet.resize((round(jet.width*2.42/40), round(jet.height*2.42/40)), Image.LANCZOS)
    for mode, (ink, quiet, hot) in INK.items():
        im = Image.new('RGBA', (W, 1700), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 0; A, B = font(38), font(33)
        for k, (ppm, row) in enumerate(rows):
            gap = (W-sum(i.width for i, _ in row))/(len(row)-1); y += max(i.height for i, _ in row); x = 0
            for (i, n), (m, q, _) in zip(row, PLATE[k][1]):
                im.alpha_composite(i, (round(x), y-i.height)); s = metres[m+' '+q.partition('@')[0]]; people = '@' in q; d.text((x+(i.width-d.textlength(n, A))/2 if people else x, y+10), n, font=A, fill=ink)
                if n and not people: d.text((x, y+50), '%s m' % s, font=B, fill=quiet)
                if m == 'carrier_ship': im.alpha_composite(tiny, (round(x+i.width*.80), y-i.height+18))
                x += i.width+gap
            y += 118
        save(im.crop((0, 0, W, y-10)), 'plate_%s.webp' % mode, 88)

def sheet(name, G, gap=12):
    """several pictures as one, so that they fill the page exactly. The gaps are see-through and take the colour of the page"""
    n = len(G[0]); w = (W-gap*(n-1))//n; h = round(w*480/1148); o = Image.new('RGBA', (W, (h+gap)*len(G)-gap))
    for j, R in enumerate(G):
        for i, im in enumerate(R): o.paste(im.convert('RGB').resize((w, h), Image.LANCZOS), (i*(w+gap), j*(h+gap)))
    save(o, name+'.webp', 84)

def moments(root):
    """the same thing in the first and in the last film, the hit in six moments, one picture in its four steps, boxes and film"""
    blender(root); first, boxes, film = (root+q for q in ('/9_making_of/1_first_film_34_seconds.mp4', '/9_making_of/3_storyboard_film_96_seconds.mp4', '/1_video/carrier_strike_headphones.mp4')); t = 42+526/24
    for n, a, b in (('cockpit', 2.6, 2.6), ('bow', 6.3, 13.8), ('director', 12.2, 16.2), ('catapult', 14.3, 18.75)): sheet(n, [[frame(first, a), frame(film, b)]])
    sheet('boxes_and_film', [[frame(boxes, k), frame(film, k)] for k in (53.6, 75.6)])
    sheet('launcher', [[frame(boxes, t), Image.open(TEMP+'2_blender.png')], [Image.open(TEMP+'3_weather.png'), frame(film, t)]])
    sheet('hit', [[frame(film, k) for k in R] for R in ((78.1, 78.5, 78.7), (79, 79.6, 80.4))])

def table(root):
    """the list of all game models on the front page, with the numbers of guide 3"""
    repo = os.path.dirname(os.path.dirname(MEDIA)); s = open(repo+'/sample/2_guides/3_use_the_game_models.md', encoding='utf8').read(); page = open(repo+'/README.md', encoding='utf8').read()
    R = [[c.strip() for c in l.strip('|').split('|')] for k in ('ship', 'base') for l in re.search(r'<!-- %s -->\n(.*?)<!-- end -->' % k, s, re.S)[1].splitlines()[2:]]; assert len(R) == 24, len(R)
    T = '\n'.join(['| File | What | Triangles | Moving parts | MB (GLB / FBX) |', '|---|---|--:|--:|--:|', *('| %s | %s | %s | %s | %s |' % (q[0], q[1], q[2], q[4], q[6]) for q in R)])
    page, n = re.subn(r'(<!-- models: [^>]*-->\n).*?(<!-- end models -->)', lambda m: m[1]+T+'\n'+m[2], page, flags=re.S); assert n == 1; open(repo+'/README.md', 'w', encoding='utf8', newline='\n').write(page); print('table of', len(R), 'files')

if __name__ == '__main__':
    root = os.path.abspath(sys.argv[1]); os.makedirs(MEDIA, exist_ok=True)
    for n in sys.argv[2:]: globals()[n](root)
