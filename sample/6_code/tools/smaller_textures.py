"""Light copies of game models for phones, browsers or things far away: the same shapes, parts and clips, smaller pictures. Half the size is a quarter of the graphics memory.
python 6_code/tools/smaller_textures.py <folder for the copies> <2 = half size, 4 = a quarter> model.glb ...          the originals stay as they are; pictures of 256 points and less keep their size. parts.json, the instruction book, comes along"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import folders          # it understands *.glb on Windows too
import io, json, os, shutil, struct, sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; out, k, *files = sys.argv[1:]; k = int(k); os.makedirs(out, exist_ok=True); total = [0, 0, 0, 0]
for f in files:
    dst = out+'/'+os.path.basename(f); assert f.endswith('.glb') and os.path.abspath(dst) != os.path.abspath(f), 'choose another folder for the copies'
    b = open(f, 'rb').read(); assert b[:4] == b'glTF'; n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); data = b[28+n:]; pics = {m['bufferView'] for m in J.get('images', [])}; new = bytearray(); mem = [0, 0]
    for i, v in enumerate(J['bufferViews']):
        a = v.get('byteOffset', 0); d = data[a:a+v['byteLength']]
        if i in pics:
            p = Image.open(io.BytesIO(d)); s = tuple(max(q//k, min(q, 256)) for q in p.size); mem[0] += p.size[0]*p.size[1]*4/3; mem[1] += s[0]*s[1]*4/3          # compressed as engines do it: 1 byte a point, and a third more for the small steps. A browser that does not compress needs four times as much
            if s != p.size: o = io.BytesIO(); p.resize(s, Image.LANCZOS).save(o, p.format, **({'quality': 90, 'subsampling': 0} if p.format == 'JPEG' else {})); d = o.getvalue()
        v['byteOffset'] = len(new); v['byteLength'] = len(d); new += d+bytes(-len(d) % 4)
    J['buffers'][0]['byteLength'] = len(new); h = json.dumps(J, separators=(',', ':')).encode(); h += b' '*(-len(h) % 4)
    with open(dst, 'wb') as o: o.write(struct.pack('<4sII', b'glTF', 2, 28+len(h)+len(new))+struct.pack('<I4s', len(h), b'JSON')+h+struct.pack('<I4s', len(new), b'BIN\0')+new)
    q = (len(b)/1e6, os.path.getsize(dst)/1e6, mem[0]/1e6, mem[1]/1e6); total = [x+y for x, y in zip(total, q)]; print('%-24s file %4.0f -> %3.0f MB    graphics memory %4.0f -> %3.0f MB' % (os.path.basename(f), *q))
for d in {os.path.dirname(os.path.abspath(f)) for f in files}: os.path.exists(d+'/parts.json') and shutil.copy(d+'/parts.json', out)
print('%-24s file %4.0f -> %3.0f MB    graphics memory %4.0f -> %3.0f MB' % ('all', *total))
