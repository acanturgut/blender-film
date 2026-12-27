"""One picture of the mission through a lens 2.4 times wider: what the targeting display on the pilot's screen shows above and below the film picture. Only picture 114 is needed (display_wide.png, used by screen.py).
python 6_code/tools/wide_display.py 8_work/look/wide 63 396 1 w=1920 spp=32 only=114"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import CODE; from computer import needs; needs('blender')
import runpy
import mission as X; c = X.camera
def wide(m): e, f, u, z = c(m); return e, f, u, z/2.4
X.camera = wide; q = CODE+'/scenes/isle.py'; sys.argv[0] = q; runpy.run_path(q, run_name='__main__')
