"""What lies over the whole picture between two scenes of the mission: the cloud the jets punch through (around second 2.6), the glare of the sun before the landing (46.6), the end (51).
Works on light values before the film curve, so the scenes on both sides of a change meet in the same white. Used by plates.py (shots 12, 14) and isle_post.py (13).
python 6_code/post_production/veil.py   self-check"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE; from computer import needs; needs('blender python')          # HERE: the project folder
import sys, os, math, numpy as np
import grade as G
from mission import ss
CLOUD, GLARE, END = (2.12, 2.56, 2.70, 3.12), (46.10, 46.56, 46.70, 47.10), (50.50, 50.95); F32 = np.float32
def share(m, q): return float(ss(q[0], q[1], m)*ss(q[3], q[2], m))
def over(a, m, ev=0., wb=6500.):
    """a: light values; m: mission second; ev, wb: what the look stage will do to this picture"""
    c, g = share(m, CLOUD), share(m, GLARE); h, w = a.shape[:2]; back = 1/(G.white(wb)*2**ev)
    if c > 0:
        y, x = np.mgrid[0:h, 0:w].astype(F32); x, y = (x-w*.5)/w, (y-h*.46)/w; r = np.hypot(x, y); an = np.arctan2(y, x)/(2*math.pi)*64; n = 0
        for i, (f, k, v, q) in enumerate(((.25, 1.1, 5., .55), (.5, 1.9, 10., .30), (1., 3.2, 19., .15))): n = n+q*G.sample2(np.random.default_rng(40+i).random((64, max(4, int(64*f)))).astype(F32).T, an*f, np.log(r+.16)*k-m*v)          # soft banks of mist stream out of the point the jets fly to, no lines
        n = .5+((n-.5)*2.2).clip(-.5, .5)*ss(.02, .30, r); al = ss(0, 1, c*1.75-.75*(1-n))[..., None]; a = a*(1-al)+al*(np.array([.93, .97, 1.02], F32)*(.98+.42*n[..., None]))*back
    if g > 0: k = float(ss(.55, 1, g)); a = a*(1+26*g**2.5)*(1-k)+k*np.array([5.2, 4.7, 4.0], F32)*back          # the picture burns out like film, dark things last
    return (a*float(ss(END[1], END[0], m))**2).astype(F32)
if __name__ == '__main__':
    a = np.random.default_rng(1).random((201, 480, 3)).astype(F32); assert np.array_equal(over(a, 10.), a); q = over(a, 2.62, .5, 5600); r = over(a*0, 2.62, .5, 5600); assert np.abs(q-r).max() < 1e-4 and over(a, 46.62).std((0, 1)).max() < .05 and over(a, 51).max() == 0; print('ok', q.min().round(2), q.max().round(2))
