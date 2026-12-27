"""What is missing or older than its source, for the scripts in 6_code/run.
python 6_code/post_production/to_do.py missing     scenes with pictures that nobody has drawn yet
python 6_code/post_production/to_do.py island      pictures of the mission that have to be joined with sky, smoke and fire
python 6_code/post_production/to_do.py clips       shots whose light effects are out of date
A raw picture may be gone when its clean copy in 4_plates is there: that is all the film needs."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
from layout import CUT; import scene_map as M
W = HERE+'/8_work/'; age = lambda p: os.path.getmtime(p) if os.path.exists(p) and os.path.getsize(p) else 0          # when a file was written, 0 = it is not there or empty
raw = lambda k, f: W+('2_raw_island_pictures/i%04d.exr' % (f+63) if k == 13 else '1_raw_ship_pictures/s%d_%04d.exr' % (k, f))
clean = lambda k, f: W+'4_plates/s%d_%04d.exr' % (k, f); joined = lambda f: W+'3_island_joined/s13_%04d.exr' % (f+63)          # joined island pictures carry the number of the mission picture
drawn = lambda k, f: age(raw(k, f)) or age(clean(k, f))
ALL = [(k, f) for q, k, a, b in M.PARTS[:-1] for f in range(b-a)]          # every picture before the black end: shot, picture from 0
def missing(): return sorted({M.find('%fs' % (i/M.FPS))[0] for i, q in enumerate(ALL) if not drawn(*q)})
def island(): return [f+63 for k, f in ALL if k == 13 and age(raw(k, f)) > max(age(joined(f)), age(clean(k, f)))]
def clips(): return [k for k in (*CUT, 12, 13, 14) if max(age(clean(*q)) for q in ALL if q[0] == k) > age(W+'5_clips/shot_%d.mov' % k)]
if __name__ == '__main__': print(*{'missing': missing, 'island': island, 'clips': clips}[sys.argv[1]]())
