"""Our own calculations on the graphics card, through Blender: Metal on a Mac, Vulkan or OpenGL on Windows and Linux. Nothing to build, nothing to install.
In any script:   from computer import on_card; on_card('fluid', ...)          starts a quiet Blender with this file; it runs fluid_card.py, which feeds the kernels of fluid.glsl
A .glsl file here has parts that begin with a line //@
  //@ types            structs that Python fills too
  //@ shared           what every kernel may use. #ifdef HAS_N ... #endif: only for kernels that get something called N
  //@ back 8 4 4 | tex3 v q | write RGBA16F o | block U u | in vec4 E | io int G | float s
                       a kernel: name, size of a working group, what it gets: textures to read, textures to write (rw: both), a struct, lists to read (io: and write), single numbers
Write it for the strictest card: whole numbers stay whole numbers (1.f, not 1, where a float is meant in a call), no arrays in braces, no words like in, out, half, sample as names. tools/check_card.py tests that for all systems."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import re, time, numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__)); CELL = '#define CELL ivec3 g = ivec3(gl_GlobalInvocationID); if (any(greaterThanEqual(g, grid))) return\n'
def parts(name):
    """types, shared code, {kernel: (group size, [(kind, type, name)], code)}"""
    q = re.split(r'^//@ (.*)\n', open('%s/%s.glsl' % (ROOT, name), encoding='utf8').read(), flags=re.M); text = dict(types='', shared=''); K = {}
    for head, body in zip(q[1::2], q[2::2]):
        h = [w.split() for w in head.split('|')]
        if h[0][0] in text: text[h[0][0]] += body; continue
        R = []
        for w in h[1:]: R += [(w[0], '', n) for n in w[1:]] if w[0] in ('tex3', 'tex2') else [(w[0], w[1], n) for n in w[2:]] if w[0] in ('write', 'rw', 'in', 'io', 'block') else [('push', w[0], n) for n in w[1:]]
        K[h[0][0]] = tuple(map(int, h[0][1:])), R+[('push', 'ivec3', 'grid')], body
    return text['types'], text['shared'], K
class Card:
    """c = Card('fluid', N=noise); c('back', (nx, ny, nz), v=texture, s=1.) runs one kernel. What is given to Card itself goes to every kernel that asks for it"""
    def __init__(s, name, define=(), /, **always): s.types, s.shared, s.K = parts(name); s.name, s.define, s.always, s.ready, s.blocks = name, dict(define), always, {}, {}
    def build(s, name):
        size, R, body = s.K[name]; i = T.GPUShaderCreateInfo(); i.local_group_size(*size); t = m = b = u = 0
        for k, v in {**s.define, **{'HAS_'+n: 1 for _, _, n in R}}.items(): i.define(k, str(v))
        if s.types: i.typedef_source(s.types)
        for kind, ty, n in R:
            if kind in ('tex3', 'tex2'): i.sampler(t, 'FLOAT_3D' if kind == 'tex3' else 'FLOAT_2D', n); t += 1
            elif kind in ('write', 'rw'): i.image(m, ty, 'FLOAT_3D', n, qualifiers={'WRITE'} if kind == 'write' else {'READ', 'WRITE'}); m += 1
            elif kind in ('in', 'io'): i.storage_buf(b, ty, n+'[]', qualifiers={'READ'} if kind == 'in' else {'READ', 'WRITE'}); b += 1
            elif kind == 'block': i.uniform_buf(u, ty, n); u += 1
            else: i.push_constant(ty.upper(), n)
        i.compute_source(CELL+s.shared+body); return gpu.shader.create_from_info(i)
    def __call__(s, name, grid, /, **given):
        if name not in s.ready: s.ready[name] = s.build(name)
        sh = s.ready[name]; size, R, _ = s.K[name]; grid = tuple(grid)+(1,)*(3-len(grid)); sh.bind()
        for kind, ty, n in R:
            v = grid if n == 'grid' else given[n] if n in given else s.always[n]
            try:
                if kind in ('tex3', 'tex2'): sh.uniform_sampler(n, v)
                elif kind in ('write', 'rw'): sh.image(n, v)
                elif kind == 'block': sh.uniform_block(n, s.block(n, v))
                elif kind == 'push': (sh.uniform_int if ty[0] == 'i' else sh.uniform_float)(n, v)
                else:
                    try: sh.storage_block(n+'[]', v)
                    except BufferError: sh.storage_block(n, v)          # the systems name lists differently
            except ValueError: pass          # a card may throw away what a kernel does not use
        gpu.compute.dispatch(sh, *[(a+b-1)//b for a, b in zip(grid, size)])
    def block(s, n, v):
        """bytes of a struct -> the card, only when something changed"""
        v = bytes(v); v += b'\0'*(-len(v) % 16); old = s.blocks.get(n)
        if old is None or len(old[1]) != len(v): s.blocks[n] = T.GPUUniformBuf(np.frombuffer(v, np.uint8)), v
        elif old[1] != v: old[0].update(np.frombuffer(v, np.uint8)); s.blocks[n] = old[0], v
        return s.blocks[n][0]
def texture(size, form, data=None, smooth=True, edge='EXTEND'):
    """edge: EXTEND the last value, REPEAT, or CLAMP_TO_BORDER (nothing outside)"""
    t = T.GPUTexture(size, format=form, data=None if data is None else T.Buffer('FLOAT', data.size, np.ascontiguousarray(data, np.float32).ravel())); t.filter_mode(smooth); t.extend_mode(edge); return t
WIPE = {}
def wipe(n, *tt):
    """zero in every cell of these textures, all n = (nx, ny, nz) large"""
    for t in tt:
        if t.format not in WIPE: i = T.GPUShaderCreateInfo(); i.local_group_size(8, 4, 4); i.image(0, t.format, 'FLOAT_3D', 'o', qualifiers={'WRITE'}); i.push_constant('IVEC3', 'grid'); i.compute_source(CELL+'void main() { CELL; imageStore(o, g, vec4(0.0)); }'); WIPE[t.format] = gpu.shader.create_from_info(i)
        q = WIPE[t.format]; q.bind(); q.image('o', t); q.uniform_int('grid', n); gpu.compute.dispatch(q, (n[0]+7)//8, (n[1]+3)//4, (n[2]+3)//4)
def stock(n, kind=np.float32): return T.GPUStorageBuf(n if isinstance(n, np.ndarray) else np.zeros(n, kind))          # a list on the card, from an array or empty
def fetch(b, kind=np.float32): return np.frombuffer(b.read(), kind)
TICK = []
def wait():
    """until the card has done everything so far. Windows stops a program whose single job runs for more than two seconds, so long work goes in small portions"""
    TICK or TICK.append(stock(4)); TICK[0].read()
def portions(total, job, first=8, most=256, low=.06, high=.25):
    """job(start, count) for all rows of a picture, in portions that fit the speed of this card"""
    y, k = 0, first
    while y < total: n = min(k, total-y); t = time.time(); job(y, n); wait(); t = time.time()-t; y += n; k = min(most, k*2) if t < low else max(1, k//2) if t > high else k
def save(path, *arrays):
    """whole or not at all: a file that is there is complete"""
    with open(path+'.part', 'wb') as f: [f.write(memoryview(np.ascontiguousarray(q)).cast('B')) for q in arrays]
    os.replace(path+'.part', path)
try: import gpu; gpu.init(); T = gpu.types
except ImportError: gpu = T = None          # outside Blender only parts() works
except SystemError as e: sys.exit('Blender finds no graphics card that it can use here (%s). Update the driver of the card, or draw on another computer' % e)
def test():
    """can this card do what our programs need? Its name, one small calculation with a list and a texture, and what Blender draws with"""
    import bpy, computer; print('our programs run on %s, through %s' % (gpu.platform.renderer_get(), gpu.platform.backend_type_get()))
    i = T.GPUShaderCreateInfo(); i.local_group_size(4); i.define('N', '4'); i.storage_buf(0, 'float', 'a[]', qualifiers={'READ', 'WRITE'}); i.image(0, 'RGBA16F', 'FLOAT_3D', 'o', qualifiers={'WRITE'}); i.push_constant('FLOAT', 's'); i.compute_source('void main() { ivec3 g = ivec3(gl_GlobalInvocationID); a[g.x] = a[g.x]*s+1.f; imageStore(o, ivec3(g.x, 0, 0), vec4(s, 0, 0, 1)); }')
    q, b, t = gpu.shader.create_from_info(i), stock(np.arange(16, dtype=np.float32)), texture((16, 1, 1), 'RGBA16F'); q.bind(); q.image('o', t); q.uniform_float('s', 2.)
    try: q.storage_block('a[]', b)
    except (BufferError, ValueError): q.storage_block('a', b)
    gpu.compute.dispatch(q, 4, 1, 1); assert (fetch(b) == np.arange(16)*2+1).all(), 'the graphics card gives wrong numbers'; print('a small calculation gives the right numbers'); print('Blender draws with %s' % computer.use_card(bpy.context.scene))
if __name__ == '__main__': a = sys.argv[sys.argv.index('--')+1:]; test() if a[0] == 'test' else __import__(a[0]+'_card').main(a[1:])
