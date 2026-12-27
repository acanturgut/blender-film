"""Bakes the film curve (AgX, medium high contrast) into a LUT both ArtCraft apps can load: ACEScct in, sRGB picture out
python 6_code/post_production/lut.py  ->  5_projects/film_curve.cube, film_curve_light.cube (same picture as light values, for EffectCraft, which adds the screen gamma itself)"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE, OCIO; from computer import needs; needs('blender python')          # HERE: the project folder
import os, numpy as np, PyOpenColorIO as O
CFG = OCIO; N = 65; LOOK = 'AgX - Medium High Contrast'
def cct(x): return np.where(x <= .0078125, 10.5402377416545*x+.0729055341958355, (np.log2(np.maximum(x, 1e-10))+9.72)/17.52)          # ACEScct curve
def lin(y): return np.where(y > .155251141552511, 2.**(y*17.52-9.72), (y-.0729055341958355)/10.5402377416545)
def proc(look=LOOK):
    c = O.Config.CreateFromFile(CFG); v = O.LegacyViewingPipeline(); v.setDisplayViewTransform(O.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX')); v.setLooksOverrideEnabled(True); v.setLooksOverride(look); return c, v.getProcessor(c).getDefaultCPUProcessor()
if __name__ == '__main__':
    c, film = proc(); g = np.linspace(0, 1, N); a = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1)[..., ::-1].reshape(-1, 3); a = np.ascontiguousarray(lin(a).astype(np.float32))          # red runs fastest
    c.getProcessor('ACEScg', 'Linear Rec.709').getDefaultCPUProcessor().applyRGB(a); film.applyRGB(a); here = HERE+'/5_projects'; a = a.clip(0, 1)
    for n, b in (('film_curve', a), ('film_curve_light', np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4))): open('%s/%s.cube' % (here, n), 'w').write('TITLE "Carrier film curve"\nLUT_3D_SIZE %d\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n' % N+''.join('%.7f %.7f %.7f\n' % tuple(p) for p in b)); print(n, b.shape, b.min(), b.max())
