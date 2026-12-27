"""Everything that differs between Windows, Linux and Mac, or from one graphics card to the next. The rest of the code asks here and stays the same everywhere.
python 6_code/computer.py          shows what this computer has"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from folders import HERE, CODE, BLENDER, BPY, RES, WINDOWS, MAC, find
import glob, importlib.util, re, shutil, subprocess, time
DRAWN_BY = os.environ.get('FILM_CYCLES', 'OPTIX CUDA HIP ONEAPI METAL').split()          # how Blender may use the graphics card, first choice first: OPTIX and CUDA are NVIDIA, HIP is AMD, ONEAPI is Intel, METAL is Apple. CPU: only the processor
BACKEND = os.environ.get('FILM_BACKEND', '')          # how our own calculations reach the card: vulkan, opengl or metal. Empty: as Blender likes it best
NO_BLENDER = 'Blender 5.3 or newer was not found. Get it from blender.org (a Blender out of the package store of a Linux system lacks its own Python), or write into 6_code/folders.py where it lies'
def blender(script, *args, scene=None):
    """the command that runs one of our scripts inside a quiet Blender, with a scene opened first or without"""
    RES or sys.exit(NO_BLENDER)
    return [BLENDER, '-b', *([scene] if scene else []), '--factory-startup', '--python-exit-code', '1', '-P', script, '--', *map(str, args)]
def needs(what, scene=None):
    """near the top of a script: the program in which it works. Started with plain Python it starts itself again in there. So every script is called the same way on every computer: python 6_code/.../name.py and what it takes"""
    if sys._getframe(1).f_globals.get('__name__') != '__main__': return          # only used by another script
    if what == 'blender' and 'bpy' not in sys.modules: sys.exit(subprocess.run(blender(sys.argv[0], *[q for q in sys.argv[1:] if q != '--'], scene=scene)).returncode)
    if what == 'blender python' and not all(map(importlib.util.find_spec, ('OpenImageIO', 'PyOpenColorIO'))):          # Blender's own Python reads film pictures and knows the colours
        RES or sys.exit(NO_BLENDER); os.path.samefile(BPY, sys.executable) and sys.exit('This Blender lacks OpenImageIO or OpenColorIO: '+BPY); sys.exit(subprocess.run([BPY, *sys.argv]).returncode)
def on_card(name, *args, quiet=False):
    """one of our own programs for the graphics card (6_code/sea_sky_fire: bow, fluid, clouds, wisp, blaze) in a quiet Blender. Shows its lines as they come, unless quiet, and answers with the whole text"""
    c = blender(CODE+'/sea_sky_fire/card.py', name, *args); text = []; c[1:1] = ['--gpu-backend', BACKEND]*bool(BACKEND)
    with subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace') as p:
        for q in p.stdout: text.append(q); quiet or print(q, end='', flush=True)
    if p.returncode: raise RuntimeError('%s stopped before it was ready: %s' % (name, ''.join(text)[-400:]))
    return ''.join(text)
def use_card(scene):
    """Blender draws with the best graphics card that is there; all cards of that kind work together. Without one the processor draws, many times slower"""
    import bpy; p = bpy.context.preferences.addons['cycles'].preferences
    for kind in DRAWN_BY:
        if kind == 'CPU' or not any(d.type == kind and d.meets_driver_requirement for d in p.get_devices_for_type(kind)): continue
        p.compute_device_type = kind; scene.cycles.device = 'GPU'
        for d in p.devices: d.use = d.type == kind
        return '%s: %s' % (kind, ', '.join(d.name for d in p.devices if d.use))
    scene.cycles.device = 'CPU'; return 'CPU: no graphics card that Blender can draw with, or its driver is too old'
class Turn:
    """one after the other: Turn('gpu').take() waits until nobody else has it, give() lets the next one in. A second take() or give() does no harm. Works between programs, and ends by itself when a program ends"""
    def __init__(s, name): d = HERE+'/8_work/temporary'; os.makedirs(d, exist_ok=True); s.f, s.mine = os.open('%s/%s.lock' % (d, name), os.O_RDWR | os.O_CREAT), False
    def lock(s, on):
        if not WINDOWS: import fcntl; fcntl.flock(s.f, fcntl.LOCK_EX if on else fcntl.LOCK_UN); return
        import msvcrt; os.lseek(s.f, 0, 0)
        while on:
            try: msvcrt.locking(s.f, msvcrt.LK_NBLCK, 1); return
            except OSError: time.sleep(.05)
        msvcrt.locking(s.f, msvcrt.LK_UNLCK, 1)
    def take(s, *_): s.mine or s.lock(True); s.mine = True; return s
    def give(s, *_): s.mine and s.lock(False); s.mine = False
    __enter__, __exit__ = take, give
FONTS = {          # kind of letters: files on a Mac, on Windows, on Linux. The first one that is there is taken
    'stencil': ('DIN Condensed Bold.ttf', 'impact.ttf', 'LiberationSansNarrow-Bold.ttf', 'DejaVuSansCondensed-Bold.ttf'), 'numbers': (('HelveticaNeue.ttc', 4), 'ARIALNB.TTF', 'arialbd.ttf', 'LiberationSansNarrow-Bold.ttf', 'DejaVuSansCondensed-Bold.ttf'),
    'labels': ('Arial Narrow Bold.ttf', 'ARIALNB.TTF', 'arialbd.ttf', 'LiberationSansNarrow-Bold.ttf', 'DejaVuSansCondensed-Bold.ttf'), 'signs': ('Arial Bold.ttf', 'arialbd.ttf', 'LiberationSans-Bold.ttf', 'DejaVuSans-Bold.ttf'),
    'plain': ('HelveticaNeue.ttc', 'arial.ttf', 'LiberationSans-Regular.ttf', 'DejaVuSans.ttf'), 'screen': (('Menlo.ttc', 1), 'consolab.ttf', 'LiberationMono-Bold.ttf', 'DejaVuSansMono-Bold.ttf')}
LETTERS = ['%s/' % d for d in ('/System/Library/Fonts/Supplemental', '/System/Library/Fonts', '%WINDIR%/Fonts', '%LOCALAPPDATA%/Microsoft/Windows/Fonts', '/usr/share/fonts', '/usr/share/fonts/*', '/usr/share/fonts/*/*', '~/.local/share/fonts', '~/.fonts')]
def font(kind, size=10):
    """(file, size, number inside the file) for ImageFont.truetype(*font('signs', 40)). Signs painted on another system than a Mac get other letters: the ready ones in 7_textures stay as they are until you paint them again"""
    for q in FONTS[kind]:
        name, k = q if isinstance(q, tuple) else (q, 0); p = find(*(d+name for d in LETTERS))
        if p: return p[0], size, k
    p = find(*(d+'*Bold.ttf' for d in LETTERS), *(d+'*.ttf' for d in LETTERS)); return (p or find(RES+'/datafiles/fonts/Inter*'))[0], size, 0
def power():
    """(on the charger?, battery in percent), (True, None) for a computer without a battery"""
    if MAC: t = subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True).stdout; q = re.search(r'(\d+)%', t); return 'Battery Power' not in t, int(q[1]) if q else None
    if WINDOWS: import ctypes; b = (ctypes.c_ubyte*12)(); ctypes.windll.kernel32.GetSystemPowerStatus(b); return b[0] != 0, b[2] if b[2] <= 100 else None
    r = lambda n: [open(p).read().strip() for p in glob.glob('/sys/class/power_supply/*/'+n)]; on, left = r('online'), r('capacity'); return not left or '1' in on, int(left[0]) if left else None
def gentle(much=5):
    """this script, and every program that it starts, lets others go first: you can keep on working at the computer"""
    if not WINDOWS: os.nice(much); return
    import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)          # 0x4000: below normal
def awake():
    """the computer does not fall asleep in the middle of a long job, as long as this script runs. The screen may go dark; a closed laptop sleeps all the same"""
    if WINDOWS: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); return          # keep this up (0x80000000), the system is needed (1). It ends with the script
    c = ['caffeinate', '-i', '-w', str(os.getpid())] if MAC else ['systemd-inhibit', '--what=idle', '--why=long calculation', 'tail', '--pid=%d' % os.getpid(), '-f', os.devnull]
    if shutil.which(c[0]): subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def link(p, q):
    """the same file under a second name, without using space; a copy where the disk cannot do that"""
    if os.path.lexists(q): os.remove(q)
    try: os.link(p, q)
    except OSError: shutil.copyfile(p, q)
def show(p):
    """opens a picture or film with the program that this computer uses for it"""
    if WINDOWS: os.startfile(os.path.abspath(p))
    elif shutil.which('open' if MAC else 'xdg-open'): subprocess.run(['open' if MAC else 'xdg-open', p], stderr=subprocess.DEVNULL)
def command(name, *args): return ' '.join((('python' if WINDOWS else 'python3')+' 6_code/run/%s.py' % name, *map(str, args)))          # how a start script is called on this system, for messages
def memory():
    """gigabytes of memory in this computer"""
    if not WINDOWS: return round(os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')/2**30)
    import ctypes; b = (ctypes.c_ulonglong*8)(64); ctypes.windll.kernel32.GlobalMemoryStatusEx(b); return round(b[1]/2**30)          # the first number holds the size of the table (64), the second one the memory
if __name__ == '__main__':
    print('memory %d GB, power %s' % (memory(), power())); [print('letters %-16s %s' % (k, font(k)[0])) for k in FONTS]
    with Turn('test') as a: assert a.mine; a.take()
    a.give(); on_card('test')
