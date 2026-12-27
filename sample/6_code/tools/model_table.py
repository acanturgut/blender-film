"""The tables of 2_guides/3_use_the_game_models.md, measured in the files: triangles, draw calls, graphics memory, moving parts.
python 6_code/tools/model_table.py            shows them
python 6_code/tools/model_table.py write      puts them into the guide, between the marks <!-- ship --> and <!-- base -->"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import json, re, struct
F = HERE+'/3_game_models/'; J = json.load(open(F+'parts.json')); GUIDE = HERE+'/2_guides/3_use_the_game_models.md'
SHIP = dict(carrier_ship='Carrier 85: hull, deck, island, radars, elevators, catapults, blast deflectors, guns, anchors', f18='F/A-18E fighter: wings fold, gear, doors, flaps, hook, canopy, nozzles', e2d='E-2D radar plane with folding wings and turning dish', mh60='MH-60R helicopter with folding blades and tail',
    destroyer='Destroyer 163', cruiser='Cruiser 87', supply_ship='Supply ship 12', deck_gear='Tractors, fire truck, crane, ladders, carts, bombs, missiles, chocks, chains', crew='Deck crew in seven jersey colours and a pilot, one skeleton')
BASE = dict(launcher='Missile launcher with six tubes, on a lorry', loader='Lorry with a crane that brings new missiles', radar='Radar lorry, the antenna folds flat for driving', command_post='Command cabin and generator on a trailer', tank='Battle tank with running tracks', lorry='Army lorry with bed, canvas and crates, and the same lorry as `fuel_lorry`',
    flak='Twin anti-aircraft gun with two seats, and its generator', jeep='Jeep with machine gun', soldiers='Five soldiers and their rifle, one skeleton', weapons='Missile, bomb and rifle, each on its own', base_buildings='%d houses and tanks: barracks, workshop, guardhouse, pump house, watchtower, bunker, radar tower, shelter, water tower, mast, fuel tanks',
    base_gear='%d things: fence, gates, razor wire, sandbags, camouflage net, signs, containers, crates, barrels, lamps, power poles', headquarters='Headquarters, whole', headquarters_collapse='The same house falls after the bomb: %d pieces on bones, one clip', headquarters_ruin='What is left of it')
def size(b):
    """width and height of a PNG or JPEG picture"""
    if b[:4] == b'\x89PNG': return struct.unpack('>II', b[16:24])
    i = 2
    while b[i+1] not in (0xC0, 0xC1, 0xC2): i += 2+struct.unpack('>H', b[i+2:i+4])[0]
    return struct.unpack('>HH', b[i+5:i+9])[::-1]
def look(k):
    """draw calls (every material of every thing is one) and megabytes on the graphics card when the engine packs the pictures as BC7 or ASTC 4x4, small copies included"""
    d = open(F+k+'.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; g = json.loads(d[20:20+n]); b = d[28+n:]; px = 0
    for i in g.get('images', []): v = g['bufferViews'][i['bufferView']]; w, h = size(b[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]); px += w*h
    return sum(len(g['meshes'][o['mesh']]['primitives']) for o in g['nodes'] if 'mesh' in o), px*4/3/1e6
def table(W):
    R = ['| File | What | Triangles | Draw calls | Moving parts | Graphics memory | MB (GLB / FBX) |', '|---|---|---|---|---|---|---|']; mb = lambda x: '%.0f' % x if x >= 1 else '%.1f' % x
    for k, t in W.items(): e = J[k]; c, m = look(k); R.append('| `%s` | %s | %s | %s | %d | %s MB | %s / %s |' % (k, t % (e['bones']-1 if 'bones' in e else len(e['roots'])) if '%d' in t else t, format(e['triangles'], ','), format(c, ','), len(e['parts']), mb(m), mb(e['megabytes']['glb']), mb(e['megabytes']['fbx'])))
    return '\n'.join(R)
if __name__ == '__main__':
    assert set(SHIP) | set(BASE) == set(J), set(J) ^ (set(SHIP) | set(BASE)); T = dict(ship=table(SHIP), base=table(BASE))
    if 'write' in sys.argv:
        s = open(GUIDE).read()
        for k, t in T.items(): s, n = re.subn(r'<!-- %s -->.*?<!-- end -->' % k, lambda m: '<!-- %s -->\n%s\n<!-- end -->' % (k, t), s, flags=re.S); assert n == 1, k
        open(GUIDE, 'w').write(s); print('written into', GUIDE)
    else: print(T['ship'], T['base'], sep='\n\n')
