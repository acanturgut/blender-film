"""Test clip from finished island pictures: python 6_code/post_production/clip.py <out.mp4> <first> <last> <folder> [<folder> ..] [w=1280]   (the sound comes from the mission mix, same second)"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os, subprocess; 
import numpy as np, OpenImageIO as oiio, grade as G, isle_post as I; from multiprocessing import Pool
def one(q):
    n, src, dst = q; G.LOOK[13] = dict(ev=I.EV, wb=5600, sat=1.10, glow=.16); a = oiio.ImageBuf(src).get_pixels(oiio.FLOAT)[..., :3]; h, w = a.shape[:2]; bad = int((~np.isfinite(a)).sum()); a = np.nan_to_num(np.ascontiguousarray(a)); im = G.grade(a, 13, n/24, n, w, G.curve())[:h, :w]; o = oiio.ImageOutput.create(dst); o.open(dst, oiio.ImageSpec(w, h, 3, 'uint8')); o.write_image(np.ascontiguousarray(im.astype(np.float32))); o.close(); return bad
if __name__ == '__main__':
    out, n0, n1, *src = [q for q in sys.argv[1:] if '=' not in q]; n0, n1 = int(n0), int(n1); T = out[:-4]+'_png'; os.makedirs(T, exist_ok=True); find = lambda n: next('%s/s13_%04d.exr' % (d, n) for d in src if os.path.exists('%s/s13_%04d.exr' % (d, n)))
    with Pool(6) as p: bad = p.map(one, [(n, find(n), '%s/%04d.png' % (T, n)) for n in range(n0, n1+1)])
    print('pictures', len(bad), 'broken numbers', sum(bad)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-start_number', str(n0), '-i', T+'/%04d.png', '-ss', '%.4f' % (42+n0/24), '-t', '%.4f' % ((n1-n0+1)/24), '-i', HERE+'/4_sound/mix/film_stereo.wav', '-c:v', 'libx264', '-crf', '15', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True)
