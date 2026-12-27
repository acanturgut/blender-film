"""Are our calculations for the graphics card correct for every system? Compiles each kernel of 6_code/sea_sky_fire/*.glsl for Vulkan and for OpenGL (Windows, Linux) the way Blender does it, on any computer. About 10 seconds. Metal (Mac) is tested by running them.
python 6_code/tools/check_card.py [glslc]          needed only after you changed a .glsl file. glslc is a part of the Vulkan SDK (vulkan.lunarg.com) and of the NDK in Android Studio"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import glob, shutil, subprocess, re, tempfile, card
from concurrent.futures import ThreadPoolExecutor
SDK = [os.path.expanduser(p) for p in ('~/Library/Android/sdk', '~/AppData/Local/Android/Sdk', '~/Android/Sdk')]
GLSLC = next(iter(sys.argv[1:] or [p for p in [shutil.which('glslc')] if p] or sorted((p for s in SDK for p in glob.glob(s+'/ndk/*/shader-tools/*/glslc*')), reverse=True)), None)
NAMES = ''.join('#define %s%d %s%d\n' % (a, n, b, n) for a, b in (('float', 'vec'), ('int', 'ivec'), ('uint', 'uvec'), ('bool', 'bvec')) for n in (2, 3, 4))+''.join('#define %s %s\n' % q for q in (('half', 'float'), ('char', 'int'), ('short', 'int'), ('uchar', 'uint'), ('ushort', 'uint'), ('constexpr', 'const'), ('static', ''), ('constant', ''), ('device', ''), ('thread', ''), ('threadgroup', ''), ('saturate(a)', 'clamp(a, 0.f, 1.f)')))          # Blender puts these in front, so the words cannot be used for anything else
VARIANTS = {'clouds': (({'STORM': 0}, 'plate'), ({'STORM': 1}, 'frame'))}          # two ways to compile a file, each with the kernel that is not used there
def source(types, shared, size, R, body, define, vulkan):
    o = ['#version %d\n' % (450 if vulkan else 430)]+['#define %s %s\n' % q for q in define.items()]+['#define HAS_%s 1\n' % n for _, _, n in R]+[NAMES, types, 'layout(local_size_x = %d, local_size_y = %d, local_size_z = %d) in;\n' % size]; push = []
    for i, (kind, ty, n) in enumerate(R):
        at = 'layout(binding = %d' % i
        if kind in ('tex3', 'tex2'): o.append(at+') uniform sampler%dD %s;\n' % (3 if kind == 'tex3' else 2, n))
        elif kind in ('write', 'rw'): o.append(at+', %s) uniform restrict %s image3D %s;\n' % (ty.lower(), 'writeonly' if kind == 'write' else '', n))
        elif kind in ('in', 'io'): o.append(at+', std430) restrict %s buffer _%s { %s %s[]; };\n' % ('readonly' if kind == 'in' else '', n, ty, n))
        elif kind == 'block': o.append(at+', std140) uniform _%s { %s %s; };\n' % (n, ty, n))
        else: push.append('%s %s;' % (ty, n))
    o.append('layout(push_constant, std430) uniform constants { %s };\n' % ' '.join(push) if vulkan else ''.join('layout(location = %d) uniform %s\n' % (i, q) for i, q in enumerate(push))); return ''.join(o)+card.CELL+'#line 1\n'+shared+body
def one(job):
    file, kernel, src, env = job; p = tempfile.mktemp('.comp')
    with open(p, 'w', encoding='utf8') as f: f.write(src)
    r = subprocess.run([GLSLC, '-fshader-stage=compute', '--target-env='+env, '-o', p+'.spv', p], capture_output=True, text=True); [os.path.exists(q) and os.remove(q) for q in (p, p+'.spv')]
    return ['%s.glsl, %s, %s: %s' % (file, kernel, env, re.sub(r'^.*?\.comp:', '', l)) for l in r.stderr.splitlines() if 'error' in l or 'warning' in l][:6]
if __name__ == '__main__':
    if not GLSLC: sys.exit(__doc__)
    J, bad = [], []
    for p in sorted(glob.glob(HERE+'/6_code/sea_sky_fire/*.glsl')):
        file = os.path.basename(p)[:-5]; types, shared, K = card.parts(file)
        for name, (size, R, body) in K.items():
            n = lambda *k: sum(q[0] in k for q in R)
            if size[0]*size[1]*size[2] > 1024 or n('in', 'io') > 8 or n('write', 'rw') > 8 or n('tex2', 'tex3') > 16: bad.append('%s.glsl, %s: too large for small cards (groups of 1024, 8 lists, 8 pictures to write, 16 to read)' % (file, name))
            for d, no in VARIANTS.get(file, (({}, ''),)): J += [(file, name, source(types, shared, size, R, body, d, v), e) for v, e in ((1, 'vulkan1.2'), (0, 'opengl4.5')) if name != no]
    with ThreadPoolExecutor(os.cpu_count()) as T: bad += [l for q in T.map(one, J) for l in q]
    print('\n'.join(bad) or 'all fine: %d kernels compiled for Vulkan and OpenGL' % (len(J)//2)); sys.exit(bool(bad))
