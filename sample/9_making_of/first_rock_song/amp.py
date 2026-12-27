"""Small wrapper for the supplied Accelerate NAM player. All conversion files are temporary."""
import os, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from functools import lru_cache

def setup(root, temp, used):
    global folder, cache, manifest, base
    base, cache, manifest = root, Path(temp), used
    folder = root/'rock/dl/nam'
    model.cache_clear()
    subprocess.run(['clang','-O3','-ffast-math',str(Path(__file__).with_suffix('.c')),
                    '-framework','Accelerate','-o',str(cache/'amp')],check=True)

@lru_cache(None)
def find(name):
    return str(next(p for p in sorted(folder.rglob('*.nam')) if name.lower() in p.name.lower()))

@lru_cache(None)
def model(name):
    p = Path(find(name))
    manifest.add(str(p.relative_to(base)))
    m = json.loads(p.read_bytes())
    assert m['architecture']=='WaveNet'
    layers = m['config']['layers']
    lines = ['%d %d'%(len(layers),len(m['weights']))]
    for q in layers:
        assert q['activation']=='Tanh' and not q['gated'] and q['channels']<=32
        lines.append('%d %d %d %d %d %d %s'%(q['input_size'],q['channels'],q['head_size'],
              q['kernel_size'],q['head_bias'],len(q['dilations']),' '.join(map(str,q['dilations']))))
    tmp = cache/(p.name+'.txt')
    tmp.write_text('\n'.join(lines)+'\n'+' '.join('%.9g'%w for w in m['weights']))
    return str(tmp)

def play(x,name,gain=1.):
    with tempfile.TemporaryDirectory(dir=cache) as d:
        a,b = d+'/a',d+'/b'
        np.asarray(x,np.float32).tofile(a)
        subprocess.run([str(cache/'amp'),model(name),a,b,str(float(gain))],check=True)
        return np.fromfile(b,np.float32)
