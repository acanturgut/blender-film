"""The one place that knows where everything lies, on Windows, Linux and Mac. Every script starts with it: it finds the project folder (HERE), Blender and the small programs, and makes all code groups importable.
python 6_code/folders.py          shows what it found
A program lies somewhere else on your computer? Say so here, in the three lines below, and nowhere else. Or set FILM_BLENDER, FILM_PYTHON, FILM_TOOLS before you start a script."""
import os, sys, glob, re, shutil, subprocess
BLENDER = os.environ.get('FILM_BLENDER', '')          # Blender 5.3 or newer, the program itself, like C:/Program Files/Blender Foundation/Blender 5.3/blender.exe. Empty: look for it
PY = os.environ.get('FILM_PYTHON', '')                # a Python 3.9 or newer with numpy and Pillow. Empty: the one that started the script
TOOLS = os.environ.get('FILM_TOOLS', '')              # the folder with ffmpeg, ffprobe, effectcraft-cli, filmcraft-cli, soundcraft-cli. Empty: look for them
WINDOWS, MAC = sys.platform == 'win32', sys.platform == 'darwin'; EXE = '.exe' if WINDOWS else ''; NEED = ('ffmpeg', 'ffprobe', 'effectcraft-cli', 'filmcraft-cli', 'soundcraft-cli')
if WINDOWS and not sys.flags.utf8_mode and 'bpy' not in sys.modules: os.environ['PYTHONUTF8'] = '1'; sys.exit(subprocess.run([sys.executable, *getattr(sys, 'orig_argv', ['']+sys.argv)[1:]]).returncode)          # the same start again, now with the letters that Blender writes: a folder called Müller stays readable
os.environ['PYTHONUTF8'] = '1'; slash = lambda p: p.replace('\\', '/') if WINDOWS else p          # one kind of slash everywhere
if WINDOWS: _look = glob.iglob; glob.iglob = lambda *a, **k: map(slash, _look(*a, **k)); glob.glob = lambda *a, **k: list(glob.iglob(*a, **k))
if WINDOWS: sys.argv[1:] = [q for a in sys.argv[1:] for q in ('*' in a and sorted(glob.glob(a)) or [a])]          # other systems turn models/*.glb into the names of the files before a program starts, Windows does not
CODE = slash(os.path.dirname(os.path.abspath(__file__))); HERE = os.path.dirname(CODE); NOT_CODE = ('run', 'tools', '__pycache__')
sys.path[:0] = [p for p in (CODE+'/'+d for d in sorted(os.listdir(CODE)) if d not in NOT_CODE) if os.path.isdir(p) and p not in sys.path]
numbers = lambda p: [int(q) for q in re.findall(r'\d+', p)]          # so that 5.10 comes after 5.9
def find(*places):
    """everything that is really there, place by place, the newest version first"""
    return [slash(q) for p in places for q in sorted(glob.glob(os.path.expandvars(os.path.expanduser(p))), key=numbers, reverse=True)]
def resources(blender):
    """the folder with the version number that belongs to this Blender: its own Python and its colours lie in there"""
    d = slash(os.path.dirname(os.path.realpath(blender))); return max((p for p in glob.glob(d+'/[0-9]*')+glob.glob(os.path.dirname(d)+'/Resources/[0-9]*') if os.path.isdir(p+'/python/bin')), key=lambda p: numbers(os.path.basename(p)), default='')
def blenders():
    """every Blender that we know how to find, the best guess first"""
    p = [slash(BLENDER)] if BLENDER else []
    if 'bpy' in sys.modules: import bpy; p.append(slash(bpy.app.binary_path))
    return p+[q for q in [shutil.which('blender')] if q]+find(HERE+'/8_work/programs/blender*/blender'+EXE, *(('%ProgramFiles%/Blender Foundation/Blender */blender.exe', '%ProgramFiles(x86)%/Steam/steamapps/common/Blender/blender.exe', '~/Downloads/blender-*/blender.exe', '~/Downloads/blender-*/blender-*/blender.exe') if WINDOWS else ('/Applications/Blender.app/Contents/MacOS/Blender', '/Applications/Blender*.app/Contents/MacOS/Blender', '~/Applications/Blender*.app/Contents/MacOS/Blender') if MAC else ('/opt/blender*/blender', '/usr/local/blender*/blender', '~/blender*/blender', '~/Applications/blender*/blender', '~/Downloads/blender-*/blender', '/snap/blender/current/blender', '~/.steam/steam/steamapps/common/Blender/blender')))
_all = blenders(); BLENDER = next((p for p in _all if numbers(os.path.basename(resources(p))) >= [5, 3]), _all[0] if _all else 'blender'); RES = resources(BLENDER)
BPY = next(iter(find(RES+('/python/bin/python.exe' if WINDOWS else '/python/bin/python3.[0-9]*[0-9]'))), 'python')          # Blender's own Python: numpy, OpenImageIO, OpenColorIO
OCIO = RES+'/datafiles/colormanagement/config.ocio'          # Blender's own colours
if not PY: PY = slash(sys.executable) if not RES or not slash(os.path.realpath(sys.executable or RES)).startswith(slash(os.path.realpath(RES))) else next((q for q in map(shutil.which, ('python', 'py') if WINDOWS else ('python3', 'python')) if q), 'python')
_has = lambda *p: [d for d in find(*p) if any(os.path.exists('%s/%s%s' % (d, n, EXE)) for n in NEED)]; _path = os.environ.get('PATH', '').split(os.pathsep); _new = lambda D: [d for d in map(os.path.normpath, D) if d not in _path]
_first = _has(*[TOOLS]*bool(TOOLS), HERE+'/8_work/programs', HERE+'/8_work/programs/*', HERE+'/8_work/programs/*/*')          # programs that need no installation may simply be unpacked into 8_work/programs
_last = _has(*(('%LOCALAPPDATA%/Microsoft/WinGet/Links', '%LOCALAPPDATA%/Programs/ArtCraft/*', '%ProgramFiles%/ArtCraft/*', '%ProgramFiles%/ffmpeg*/bin', 'C:/ffmpeg*/bin', '%ProgramData%/chocolatey/bin', '~/scoop/shims') if WINDOWS else ('/opt/homebrew/bin', '/usr/local/bin', '/home/linuxbrew/.linuxbrew/bin', '~/.local/bin')))
os.environ.update(FILM_BLENDER=BLENDER, FILM_PYTHON=PY, PATH=os.pathsep.join(_new(_first)+_path+_new(_last)))          # what this script starts need not look again
if WINDOWS:          # parts of Windows that Blender brings along and its own Python needs too, a new computer may lack them
    for d in _new(find(os.path.dirname(BLENDER)+'/blender.crt')): os.environ['PATH'] += os.pathsep+d; os.add_dll_directory(d)
if __name__ == '__main__': [print('%-16s %s' % q) for q in (('project', HERE), ('Blender', '%s   version %s' % (BLENDER, os.path.basename(RES) or 'unknown')), ('Blender\'s Python', BPY), ('Python', PY), *((n, shutil.which(n) or 'NOT FOUND') for n in NEED))]
