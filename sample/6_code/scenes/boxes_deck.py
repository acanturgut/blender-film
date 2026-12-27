# the landing: the real ship in plain paint with its painted deck, wires, a few box people; runs inside boxes.py
sea(); clouds(20, ((-9000, 9000), (-9000, 9000)), (900, 1300), 5)
KEEP = ('Deck', 'Hull', 'Stern', 'Catwalks', 'Island', 'Mast', 'AftTower', 'SPS', 'Bow', 'JBD', 'F18_', 'E2D_', 'crane', 'Weapons', 'Elevator')
with bpy.data.libraries.load(HERE+'/5_projects/carrier.blend', link=False) as (src, dst): dst.objects = [o for o in src.objects if o.startswith(KEEP) and not o.startswith(('DeckGear', 'Bow_chain'))]
m_ = mat('painted', (.5, .5, .5), .8); nt = m_.node_tree; N, K = nt.nodes, nt.links.new; g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeMapping'); u0, u1, v0, v1 = L.DECK_UV; mp.vector_type = 'POINT'; mp.inputs['Location'].default_value = (-u0/(u1-u0), -v0/(v1-v0), 0); mp.inputs['Scale'].default_value = (1/(u1-u0), 1/(v1-v0), 1); im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(HERE+'/7_textures/deck_color.png'); K(g.outputs['Position'], mp.inputs[0]); K(mp.outputs[0], im.inputs[0]); K(im.outputs[0], next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']); MAT['painted'] = m_
for o in dst.objects:
    if o is None: continue
    o.name not in sc.collection.objects and link(o); o.parent = None if o.parent and o.parent.name == 'Ship' else o.parent
    if o.type == 'MESH':
        for s in o.material_slots: q = s.material.name.split('.')[0] if s.material else ''; s.material = MAT['painted' if q == 'deck' else 'hull' if o.name.startswith(('Hull', 'Island', 'Mast', 'AftTower', 'SPS')) else 'jet' if o.name.startswith(('F18', 'E2D')) and q.startswith('f18') else 'glass' if q == 'canopy' else 'dark' if q in ('rubber', 'black', 'dark') else 'hull']
J = jets(['Launch'], {}); JET = J['Launch']; J2 = jets(['Fly0'], {}); red = next(s.material for s in J2['Fly0'].material_slots if s.material.name.startswith('f18skin_red')); [setattr(s, 'material', red) for o in [JET]+list(JET.children_recursive) if o.type == 'MESH' for s in o.material_slots if s.material and s.material.name.split('.')[0] == 'f18skin']; [setattr(o, 'hide_render', True) for o in [J2['Fly0']]+list(J2['Fly0'].children_recursive)]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith(('Launch_holdback', 'Launch_launchbar'))]
wire = [mesh('Wire%d' % k, np.zeros((24*6, 3)), [(6*i+j, 6*i+(j+1) % 6, 6*i+6+(j+1) % 6, 6*i+6+j) for i in range(23) for j in range(6)], 'dark') for k in range(4)]
def person(n, s, t, face, m, arms=False):
    """a box figure on the landing area, looking along `face` degrees"""
    x, y, z = X.deck(s, t, 0); B = [(0, .11, 0, .20, .17, .86, 0), (0, -.11, 0, .20, .17, .86, 0), (0, 0, .86, .27, .46, .62, 0), (0, 0, 1.50, .24, .22, .27, 0)]+([(0, .34, 1.32, .13, .13, .72, 0), (0, -.34, 1.32, .13, .13, .72, 0)] if arms else [(0, .31, .84, .13, .13, .60, 0), (0, -.31, .84, .13, .13, .60, 0)]); o = boxes(n, B, m); o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(face)); return o
A0 = math.degrees(math.atan2(L.LDIR[1], L.LDIR[0])); YEL = person('Yellow', 181, 5.5, A0+185, 'yellow', True); [person('Crew%d' % k, s, t, A0+a_, c) for k, (s, t, a_, c) in enumerate(((150, 16.5, -100, 'green2'), (156, 17.4, -95, 'green2'), (128, 17, -90, 'white'), (171, 15, -120, 'yellow')))]
def landing(m):
    tm, P, f, z, s = X.GEAR; q = np.array([np.interp(m, tm, P[:, i]) for i in range(3)]); t = m-X.TRAP; h = float(np.interp(m, tm, z)); pitch = math.radians(7.2*(1-ss(-.25, .55, t))-1.6*math.exp(-((t-.5)/.35)**2)+1.0*math.exp(-((t-2.45)/.2)**2)); roll = .035*math.sin(m*3.1)*(1-ss(-.6, -.1, t)); fw = f*math.cos(pitch)+UP*math.sin(pitch); r = np.cross(f, UP); u = np.cross(np.cross(fw, UP)/np.linalg.norm(np.cross(fw, UP)), fw); u = unit(u+r*roll)
    pose(JET, q+u*X.CG+UP*(-.10*float(ss(-.1, .15, t))), fw, u); turn('Launch_hook', -42+7*ss(-.05, .1, t)+22*float(ss(2.5, 3., t))); on = float(1-ss(2.6, 3.4, t)); [turn('Launch'+k, -38) for k in ('_flapL', '_flapR')]; [turn('Launch'+k, 18) for k in ('_slatL', '_slatR')]; e = 6*math.sin(m*9)*(1-ss(-.2, 0, t))+8; [turn('Launch'+k, e) for k in ('_stabL', '_stabR')]
    # the wire runs out behind the hook in a sharp V
    tip = float(np.interp(m, tm, s))-8.6 if t > 0 else L.WIRES[2]
    for k, o in enumerate(wire):
        s0 = L.WIRES[k]; a_ = np.linspace(-15.5, 15.5, 24); d = max(0., tip-s0) if k == 2 and t < 2.75 else 0.; V = np.array([X.deck(s0+d*(1-abs(b)/15.5), b, .10+(.16 if d else 0)) for b in a_]); c = np.arange(6)*math.pi/3; o.data.vertices.foreach_set('co', (V[:, None]+.035*np.stack([np.cos(c)*0+np.cos(c), 0*c, np.sin(c)], 1)[None]).astype(np.float32).ravel()); o.data.update()
    # tyre smoke, sparks of the hook, heat behind
    Q = []; n = np.arange(60); g = t+.30-n*.012
    for side in (1, -1): a_ = np.clip(g, 0, None); p = np.array([X.deck(62+62*(x_-0), side*1.6, .3) for x_ in (n*.012)]); Q.append((p+UP*(a_*1.1)[:, None], np.where(g > 0, .25+1.5*np.sqrt(a_), 0), (.62, .62, .64), 0., .8*np.exp(-a_/.8)))
    if -.12 < t < 2.2: q_ = RND[:70]; a_ = (q_[:, 0]*.5+m*2.) % .5; b_ = X.deck(tip, 0, .12); Q.append((b_-f*(a_*(30+25*q_[:, 1]))[:, None]*(1-t/2.6)+np.cross(f, UP)*((q_[:, 2]-.5)*9*a_)[:, None]+UP*(q_[:, 3]*5*a_-9.81*a_**2/2).clip(0)[:, None], .035+.03*q_[:, 4], (1., .62, .22), 30*np.clip(1-a_*2, 0, 1), 3.))
    puffs(Q); k = .5+.5*math.sin(m*7); YEL.rotation_euler.x = 0.
