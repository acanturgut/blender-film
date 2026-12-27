"""Sound of the deck film and the strike mission as one piece, 96 s: the first 42 s are the film's own sound (sound3d.py), then the mission.
Engines, missiles, bomb and base move round the listener with the real camera path of mission.py; in slow motion they drop in pitch.
python 6_code/sound/mission_sound.py [folder with shot_<k>.json: 8_work/1_raw_ship_pictures]  ->  8_work/7_new_sound: film_*.wav, parts/, whole_song.wav, carrier_sound.scraft (opens in SoundCraft)
Times below: film seconds = 42 + mission seconds."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, os, json, math, numpy as np
import sound3d as Z, mission as X, layout, mix as M
from sound3d import clip, bed, hit, rush, boom, engine, curve, part, gains, walk, around, mono, tone, lufs, st, ss, filt, sfx, loop, secs, SR, F, FPS, WHEN, SEAT, thump
T0 = 42.; NEW = Z.HERE+'/4_sound/effects/made_by_astra/'
LINES = {'m1': .45, 'm2': 3.62, 'm3': 6.45, 'm4': 11.95, 'm5': 15.75, 'm6': 19.45, 'm7': 21.70, 'm8': 24.30, 'm9': 28.60, 'm10': 31.32, 'm11a': 33.20, 'm11b': 34.10, 'm11c': 34.98, 'm12': 37.75, 'm13': 40.55, 'm14': 44.45, 'm15': 47.05, 'r14': 50.05}          # who says what: 4_sound/radio/README.md
UPS = {'m1': 1.5, 'm2': 1.5, 'm3': 2.5, 'm4': 3., 'm5': 3.5, 'm6': .5, 'm7': 3., 'm8': 3.5, 'm9': 2.5, 'm10': 3., 'm11a': 1.5, 'm11b': 1.5, 'm11c': 1.5, 'm12': 4.5, 'm13': 4., 'm14': 2., 'm15': 1.5, 'r14': 2.}

def frames(last):
    """the camera and everything that makes noise, picture by picture, in the form sound3d.Way reads; last = the last two pictures of the film (jet 301 flies on)"""
    m = np.arange(int(X.LEN*FPS))/FPS; E, D, U, _ = X.camera(m); R = np.cross(D, U); a, c = m < X.SWAP, m >= X.DECK; b = ~a & ~c; w = X.W(m); far = E+np.array([0, 0, 6000.]); P, N = {}, {}
    for k in range(3):
        n = 'Fly%d' % k; P[n], N[n] = far.copy(), D.copy(); P[n][a], N[n][a] = X.CLIMB[k].at(m[a])[:2]; P[n][b], N[n][b] = X.JETS[k].at(w[b])[:2]
        if k == 0: P[n][c] = np.stack([np.interp(m[c], X.GEAR[0], X.GEAR[1][:, i]) for i in range(3)], 1); N[n][c] = X.GEAR[2]
    p1, p0 = (np.array(q['jets']['Launch'], float) for q in (last[1], last[0])); P['Launch'] = np.where(a[:, None], p1+(p1-p0)*np.arange(1, len(m)+1)[:, None], far); i = np.clip((w*X.HZ).astype(int), 0, len(X.Bomb)-1)
    for n, q in (('M1', X.M1[0]), ('M2', X.M2[0]), ('Bomb', X.Bomb)): P[n] = np.where(b[:, None], q[i], far)
    for n, q in (('Base', X.BLD), ('Gun', X.GUN)): P[n] = np.where(b[:, None], q, far)
    return [dict(cam=E[j], fwd=D[j], right=R[j], up=U[j], jets={n: P[n][j] for n in P}, nose={n: N[n][j] for n in N}) for j in range(len(m))]

def mission(J):
    """all noises after 42 s"""
    t = lambda m: T0+m; way = lambda what, a, b, **q: Z.Way(part(J, t(a), t(b)), what, secs(b-a), **q); C = lambda *P: tuple((t(a), v) for a, v in P)
    def at(what, m):
        """direction and distance of a thing, seen from the camera"""
        q = J['m']['frames'][int(m*FPS)]; d = np.asarray(q['jets'][what], float)-q['cam']; r = np.linalg.norm(d); return math.degrees(math.atan2(d@q['right'], d@q['fwd'])), math.degrees(math.asin(np.clip(d@q['up']/r, -1, 1))), r
    def fly(track, what, src, a, b, lu, P, ref=40., tail=.3, pw=.8, off=0., dop=60., fi=.05, fo=.05):
        """a jet or a rocket along its path; slow motion pulls the pitch down"""
        w = way(what, a, b, back=7. if 'Fly' in what else 0., dop=dop); w.speed = w.speed*X.rate(a+np.arange(w.m)/SR)**.75; Y = w.put(engine(w, src, off, ref, tail, pw)); clip(track, t(a), Y*curve(w.m, t(a), C(*P)), lu, fi, fo, ref=lufs(Y))
    # the three jets, all the way: with burners in the chase, up the wall and out of the smoke
    lead = ((0, -34), (.5, -8), (1.2, -1), (2.2, 2), (2.7, 1), (3.3, -4), (4.0, -13), (4.62, -16), (4.70, -60), (5.86, -60), (6.0, -12), (6.9, -5), (8., -6), (10.3, -7), (15.9, -7), (16.2, 1), (18.6, 1), (19.1, -9), (20.1, -12), (20.6, -10), (21.6, -22), (24.6, -26), (25.3, -9), (25.62, 3), (25.8, 3), (26.4, -6), (29.4, -7), (30.6, -9), (32.2, -10), (32.6, -20), (34.2, -40), (35.3, -60), (39.2, -60), (39.9, -8), (40.4, 2), (42.2, 2), (43.6, 1), (45.6, 0), (46.35, -4), (46.62, -40))
    fly('Ghost 1', 'Fly0', 'roar', 0, 46.7, -12.5, lead); fly('Ghost 1 air', 'Fly0', 'new/jet_idle_close', 5.86, 46.7, -20., ((5.86, -20), (6.4, 0), (10., 1), (15.9, 0), (19.1, -3), (21., -20), (24.8, -20), (25.6, 2), (26.2, 0), (32.2, 0), (32.8, -18), (35.2, -60), (39.5, -60), (40.2, 0), (46., 0), (46.7, -30)), ref=25., tail=.2)
    for k in (1, 2): fly('Ghost %d' % (k+1), 'Fly%d' % k, 'roar', 0, 46.7, -15.5, [(a, v-(1 if v > -30 else 0)) for a, v in lead], off=2.7*k)
    # 12-13: into the cloud and out over the island; then we are the targeting camera
    hit('Cloud', 'jet_burst_1', t(2.88), -10.5, 0, 12, .5, fi=.25, fo=.8, P=C((1.6, -8), (2.4, -5), (2.88, 0), (3.3, -4), (4.3, -20))); hit('Deep hits', 'sub_hit_1', t(2.88), -16, bass=1.); hit('Camera flight', 'fly_9', t(3.55), -16, -30, 10, .3, fi=.1, fo=.3)
    bed('Canopy', 'cockpit_side', -16.5, *C((3.75, -40), (4.1, -3), (4.6, 0), (4.74, -7), (5.7, -8), (5.9, -40)), bus='FX')
    b0 = mono(sfx('new/m_alarm_tone')); pip = lambda m, lu: clip('Screen', t(m), filt(b0[secs(.02):secs(.115)], 500, 5200), lu, .003, .02, pan=(0, 0)); [pip(q, -24) for q in (4.72, 5.06, 5.14, 5.42, 5.50)]; x = mono(sfx('new/m_lock_tone'))[secs(.2):secs(.62)]; clip('Screen', t(5.40), filt(x, 350, 4200), -23, .01, .03, pan=(0, 0))
    hit('Screen motor', 'm_pod_move', t(5.02), -23, 0, -10, .2, fo=.1)
    # 14: over on the back and down to the sea, the pull-out presses the air off the wings
    hit('Turns', 'm_turn_2', t(6.35), -10.5, *at('Fly0', 6.35)[:2], .35, bass=-3.); hit('Turns', 'dive_to_sea_1', t(8.75), -13, 0, 20, .5, fi=1., fo=.6); hit('Turns', 'm_turn_3', t(8.95), -9., *at('Fly0', 8.95)[:2], .35, bass=-2.); hit('Deep hits', 'sub_hit_2', t(8.95), -15, bass=1.)
    sea_ = ('bed_open_sea_3', 'bed_open_sea_2', 'bed_open_sea_3'); bed('Open sea', sea_, -20.5, *C((6.9, -45), (8.2, -7), (9.2, 1), (10.6, 0), (11.3, -5), (15.2, -7), (16.6, -40)), at=20.); bed('Sea wind', 'bed_wind_sea', -23., *C((7., -40), (8.8, 0), (10.8, 0), (15.6, -2), (17., -40)), at=11.)
    # 15: the gorge. The engine's thunder comes back from the rock; every wall that comes close slaps
    for n, h, lu in (('m_gorge_run_2', 10.35-1.56, -11.), ('m_gorge_run_1', 14.02-6.15, -13.)): x = st(sfx('new/'+n)); x = x[:secs(16.6-h)] if h+10 > 16.6 else x; y = np.zeros((len(x), 12), F); y[:, :2] = x*.75; y[:, 6:8] = x*.7; y[:, 8:10] = x[:, ::-1]*.35; y[:, 4:6] = x[:, ::-1]*.45; clip('Gorge', t(h), y*curve(len(y), t(h), C((8.6, -30), (9.6, -14), (10.6, 0), (15.6, 0), (16.5, -30))), lu, .3, .3, ref=lufs(y))
    for m, side, n, lu in ((11.50, -1, 1, -11.5), (12.40, 1, 2, -11.), (13.05, -1, 2, -14.), (13.71, 1, 3, -11.5), (14.02, 0, 3, -7.), (14.06, 0, 1, -9.), (15.05, 1, 2, -11.), (15.38, -1, 1, -11.)): hit('Rock', 'm_rock_pass_%d' % n, t(m), lu, side*75, 45 if side == 0 else 12, .45 if side == 0 else .12, fo=.3, bass=0. if side == 0 else -5.)
    rush('fly_big_3', t(14.02), -11., 1, .1, .3, el=35); hit('Turns', 'm_turn_1', t(12.75), -14, -50, 5, .25)
    # 16: burners on, straight up the wall, and then nothing weighs anything
    hit('Burners', 'burner_light_1', t(16.2), -8., *at('Fly0', 16.2)[:2], .4, bass=1., P=C((15.2, 0), (16.9, 0), (18.5, -8), (19.2, -30))); hit('Burners', 'm_burner_climb', t(16.35), -10.5, 0, 25, .5, fi=.4, fo=1., P=C((14.6, -20), (15.9, -6), (16.4, 0), (18.6, -1), (19.2, -10), (20.4, -16), (22., -30))); hit('Deep hits', 'sub_hit_3', t(16.2), -11., bass=3.)
    y = around('new/m_weightless', secs(2.6), 0.); clip('Weightless', t(18.7), y*curve(len(y), t(18.7), C((18.7, -30), (19.2, 0), (20.2, 1), (20.7, -8), (21.3, -40))), -19., .3, .3); boom(t(19.12), thump(38, .5), -13)
    rush('fly_big_2', t(21.15), -9.5, 1, .1, .3); hit('Camera flight', 'fly_4', t(20.62), -14, 0, 20, .5)
    # 17-18: the base wakes up; two missiles, flares, a barrel roll round the second one
    m0, m1 = 21.45, 23.3; g = way('Gun', m0, m1); x = loop('new/m_alarm_tone', g.m)[:, 0]; clip('Base alarm', t(m0), g.put(filt(x, 380, 3600)), -19.5, .12, .25, hall=-9, ref=lufs(g.put(filt(x, 380, 3600)))); hit('Launcher', 'm_radar_servo', t(22.86), -13.5, *at('Gun', 22.8)[:2], .2, fi=.5, fo=.3, P=C((21.3, -30), (21.7, 0), (24, 0)))
    hit('Missile 1', 'm_missile_launch_3', t(23.0), -5.5, *at('Gun', 23.0)[:2], .35, bass=1., fo=1., P=C((22, 0), (23.5, 0), (24.4, -9), (27, -20))); hit('Missile 1', 'm_missile_launch_1', t(23.0), -9., -20, 25, .4, P=C((22, 0), (24., -3), (25., -30))); hit('Deep hits', 'sub_hit_1', t(23.0), -10., bass=2.)
    a, b = 23.2, 25.46; w = way('M1', a, b, dop=120.); y = filt(mono(loop('new/m_missile_launch_2', w.m, 1., .5)), 120, None); y = w.put(y*np.minimum(1.4, 14/(w.r+6))); clip('Rocket 1', t(a), y*curve(w.m, t(a), C((23.2, -20), (23.7, -2), (24.6, 0), (25.44, 2))), -11., .1, .02, ref=lufs(y))
    pops = [(0, 24.70), (0, 24.78), (1, 24.86), (0, 24.94), (1, 25.0), (2, 25.04), (0, 25.12), (2, 25.2), (0, 27.2), (0, 27.3), (0, 27.4)]
    for i, (k, m) in enumerate(pops): hit('Flares', 'm_flare_pop_%d' % (2+i % 2), t(m), -13.5-1.5*(k > 0), *at('Fly%d' % k, m)[:2], .2, fi=.004, fo=.6, bass=-5.)
    hit('Bursts', 'm_missile_burst_2', t(25.45), -5.5, *at('M1', 25.42)[:2], .5, bass=2., fo=1.2, P=C((24, 0), (27., -3), (28.5, -12), (30.5, -24))); hit('Deep hits', 'sub_hit_2', t(25.45), -10., bass=2.); rush('fly_big_2', t(25.70), -7.5, -1, .05, .3, el=5); hit('Turns', 'm_turn_2', t(25.72), -7., -70, 5, .3, bass=0., P=C((24.2, -10), (25.5, -3), (25.7, 0), (27., -4), (28., -20)))
    hit('Missile 2', 'm_missile_launch_1', t(25.62), -15., *at('Gun', 25.7)[:2], .3, fo=1.); a, b = 26.2, 29.2; w = way('M2', a, b, dop=250.); w.speed = w.speed*X.rate(a+np.arange(w.m)/SR)**.75; y = filt(mono(loop('new/m_missile_launch_2', w.m, w.speed, .5)), 90, None); y = w.put(y*np.minimum(1.6, 10/(w.r+5))**.8); clip('Rocket 2', t(a), y*curve(w.m, t(a), C((26.2, -20), (27.2, -4), (28.12, 2), (28.5, -2), (29.2, -30))), -9., .1, .1, ref=lufs(y))
    n = 'm_missile_near_1'; r = .55; x = st(sfx('new/'+n)); y = loop('new/'+n, int(len(x)/r)-2, r); u = np.linspace(0, 1, len(y)//240+2); az = 10+165*ss(.30, .52, u); y = walk(y[:, 0], gains(az-22, 6, .25))+walk(y[:, 1], gains(az+22, 6, .25)); clip('Missile 2', t(28.12)-WHEN[n]/r, y*curve(len(y), t(28.12)-WHEN[n]/r, C((25, -20), (26.8, -10), (27.7, 0), (28.5, 0), (29.6, -14), (31, -30))), -5., .2, .4, ref=lufs(y)); boom(t(28.05), thump(33, .7), -10)
    hit('Turns', 'm_turn_1', t(27.35), -13, 40, 30, .3); m, lu = 28.30, -6.; x = st(sfx('new/m_missile_burst_1')); r = .62; j = secs(WHEN['m_missile_burst_1']/r); x = loop('new/m_missile_burst_1', int(len(x)/r)-2, r)          # the second one goes off right behind us, in slow motion: lower and longer, first a blow, then its light and splinters roll past
    h = gains([140, -140], 8, .5); y = x[:, :1]*h[:1]+x[:, 1:2]*h[1:]; clip('Bursts', t(m)-j/SR, y*curve(len(y), t(m)-j/SR, C((27., -40), (28.2, -12), (28.29, 0), (29.2, -3), (31., -16), (33., -40))), lu, .01, .6); boom(t(m)-j/SR, x.mean(1), lu+2.)
    # 19: last dive through the tracers; the bomb falls off its hook
    a, b = 30.3, 35.45; w = way('Base', a, b); y = w.put(mono(loop('new/m_aa_far', w.m))); clip('Guns', t(a), y*curve(w.m, t(a), C((30.3, -20), (31., -3), (33., 0), (34.6, 2), (35.38, 2), (35.45, -40))), -15., .1, .03, hall=-12, ref=lufs(y))
    x = filt(mono(sfx('new/m_rock_pass_1')), 900, None); i = secs(WHEN['m_rock_pass_1']); x = x[i-secs(.03):i+secs(.14)]; x = np.interp(np.arange(0, len(x)-1, 1.7), np.arange(len(x)), x).astype(F); rnd = np.random.default_rng(4)          # shells crack past: the sharp edge of one recording, faster, in short runs
    for m, k, az in ((31.05, 7, 40), (32.80, 9, -45), (33.95, 8, 55), (34.72, 7, -35)):
        for j in range(k): q = az+rnd.uniform(-18, 18); clip('Shells', t(m+j*.085+rnd.uniform(-.015, .015)), x[:, None]*gains([q], rnd.uniform(0, 30), .15), -18.+rnd.uniform(-4, 1), .001, .03)
    hit('Turns', 'm_turn_3', t(30.75), -11., *at('Fly0', 30.75)[:2], .35); x = mono(sfx('new/m_lock_tone')); clip('Lock', t(31.05), filt(x[secs(.2):secs(1.35)], 350, 4200), -25, .02, .02, pan=(0, 0)); hit('Bomb', 'm_bomb_release', t(32.25), -9., *at('Bomb', 32.25)[:2], .2, fi=.03, fo=.6, bass=1., P=C((31, -10), (32.1, 0), (33.2, -4), (34.2, -20)))
    # 20-21: we fall with it; the band stops, the bomb goes through the roof, and then everything at once
    hit('Bomb', 'm_bomb_fall_1', t(35.52), -8.5, 0, 0, .55, half=40, fi=.01, fo=.012, P=C((30.6, -60), (32.2, -40), (32.9, -7), (34., -3), (35.52, 2))); hit('Bomb', 'm_bomb_fall_2', t(35.52), -12., 0, 25, .6, half=60, fi=.01, fo=.012, P=C((30.6, -60), (32.6, -40), (33.6, -5), (35.52, 2)))
    clip('Roof', t(36.0)-WHEN['m_bomb_hit'], mono(sfx('new/m_bomb_hit'))[:secs(WHEN['m_bomb_hit']+.38)], -13., .3, .06, pan=(0, 5), hall=-10)
    ring = lambda c: (at('Base', 36.5)[0]+c, 8); hit('Blast', 'm_blast_4', t(36.4), -2.5, *ring(0), .55, half=35, fi=.01, fo=3., bass=2., P=C((36.30, -60), (36.38, 0), (38.6, 0), (41., -5), (45., -20), (48, -40))); hit('Blast', 'm_blast_2', t(36.41), -5., *ring(0), .6, half=55, fi=.01, fo=3., bass=1., P=C((36.30, -60), (36.38, 0), (39., 0), (42., -7), (46., -22), (48.4, -40))); hit('Deep hits', 'sub_hit_3', t(36.4), -6., bass=4.); boom(t(36.4), thump(29, 1.3), -5)
    hit('Shock wave', 'm_blast_1', t(36.93), -4.5, 0, 0, .7, half=60, fi=.01, fo=2., bass=3., P=C((36.6, -60), (36.86, -6), (36.93, 0), (38.2, -3), (40., -12), (43., -30))); hit('Shock wave', 'm_rock_pass_3', t(36.93), -8., 0, 0, .8, fo=.3)
    # tank after tank: lorry, small store, the big fuel farm, lorry, store, farm again (blaze.py lists the same moments)
    for m, n, lu, c in ((37.26, 'm_tank_blast_2', -12.5, 20), (37.48, 'm_tank_blast_1', -10., -28), (37.95, 'm_tank_blast_3', -5.5, -8), (38.26, 'm_blast_small_1', -10.5, -24), (38.50, 'm_tank_blast_2', -8.5, 30), (39.08, 'm_blast_small_3', -8., -4)): hit('Fuel', n, t(m), lu, at('Base', m)[0]+c, 5, .35, bass=1., fo=1., P=C((36, 0), (m+1.5, 0), (m+4., -16)))
    hit('Debris', 'm_debris', t(37.55), -15., 0, 30, .6, half=60, P=C((36, 0), (40.2, 0), (41.4, -30))); w = way('Base', 36.7, 46.3); y = mono(loop('new/m_fire_bed', w.m)); Y = w.put(filt(y*np.minimum(1.3, 180/(w.r+40)), None, 7000)); clip('Fire', t(36.7), Y*curve(w.m, t(36.7), C((36.7, -20), (37.8, 0), (39.9, 0), (41.2, -7), (44., -7), (46.2, -30))), -14.5, .2, .2, ref=lufs(Y))
    storm(J, t, C)
    # 22: out of the smoke, rolls, over the top and level into the sun
    rush('fly_big_3', t(40.05), -8.5, -1, .1, .3); hit('Burners', 'burner_light_3', t(40.05), -8., 0, 20, .5, half=45, bass=1., fo=2., P=C((39, -20), (39.8, -4), (40.1, 0), (41., -6), (43., -20)))
    for m, n, lu in ((41.55, 1, -11.), (42.75, 3, -10.5), (44.55, 2, -11.)): hit('Turns', 'm_turn_%d' % n, t(m), lu, *at('Fly0', m)[:2], .35)
    rush('fly_7', t(46.5), -12.5, 1, .2, .2)
    # 23-24: home. Sea, wind, the jet comes down on the wire; the sea is the last thing we hear
    bed('Sea below the deck', 'bed_deck_edge', -21.5, *C((46.2, -45), (46.9, -1), (48.6, 0), (51., 1.5), (52.4, 1.5), (53.2, -5), (53.9, -45)), at=30.); bed('Open sea', sea_, -22., *C((46.2, -45), (47., -1), (51., 0), (52.4, 0), (53.2, -7), (53.9, -45)), at=33.); bed('Sea wind', 'bed_wind_sea', -24., *C((46.2, -40), (46.9, 0), (52., 0), (53.8, -45)), at=24.); bed('Deck', 'deck_bed', -24., *C((46.4, -40), (47.2, 0), (51., -1), (53., -40)), at=9., bus='FX')
    m0 = 46.6; fly('Landing', 'Fly0', 'new/jet_idle_close', m0, 53.6, -14.5, ((46.6, -24), (47.4, -6), (48.6, -1), (48.9, 3), (50.4, 2), (51.4, -4), (53.5, -40)), ref=30., tail=.3); fly('Landing', 'Fly0', 'roar', m0, 52., -15., ((46.6, -40), (48.7, -14), (48.95, 0), (50.6, -1), (51.3, -12), (52., -40)), ref=30.)
    hit('Wire', 'm_trap_3', t(49.10), -6., -8, 0, .3, bass=1., fo=1.5, P=C((47.6, -14), (48.7, -4), (48.85, 0), (51.6, 0), (53., -10), (55., -40))); hit('Wire', 'm_trap_2', t(48.92), -9., 4, 0, .3, bass=0., P=C((47.4, -20), (48.8, 0), (49.2, -2), (49.7, -12), (51., -30))); hit('Deep hits', 'sub_hit_2', t(48.92), -11, bass=2.); boom(t(49.1), thump(36, .5), -11)

def storm(J, t, C):
    """rain comes in behind the gorge, thunder follows every stroke, the lamps of the base burn up one after the other"""
    import stormy
    bed('Rain far', 'm_rain_valley', -21., *C((16.9, -45), (18.8, -9), (20.6, -2), (21.6, 0), (34.6, 0), (35.3, -30), (36.45, -30), (37.6, -6), (39.8, -3), (41.2, -14), (42.2, -45)), bus='FX', at=3.)
    bed('Rain glass', 'm_rain_glass', -22.5, *C((17.2, -45), (18.4, -8), (19.2, -16), (20.6, -14), (21.4, -30), (23.9, -20), (24.8, -3), (27.3, -2), (28.2, -14), (28.8, -10), (29.6, -2), (32.4, -3), (33.2, -20), (35., -40), (39.8, -30), (40.3, -5), (41.4, -12), (42.2, -45)), bus='FX')
    for P in (((20.4, -45), (21.2, -8), (21.7, 0), (23.4, 0), (24.2, -12), (24.7, -45)), ((36.4, -45), (37.2, -16), (38.6, -3), (39.7, -2), (40.1, -30))): bed('Rain close', 'm_rain_concrete', -18.5, *C(*P), bus='FX', at=P[0][0]-20)
    bed('Storm wind', 'm_storm_wind', -22.5, *C((17., -45), (18.9, -3), (21., 0), (24., -2), (33., -3), (35.3, -30), (36.5, -30), (37.8, -5), (40., -3), (41.6, -45)), bus='FX', at=2.); bed('Fire in the rain', 'm_fire_rain', -19.5, *C((36.9, -45), (37.9, -8), (38.9, 0), (39.8, 0), (40.3, -14), (41., -45)), bus='FX')
    hit('Lamps', 'm_floodlights_on', t(21.22), -16., -25, 12, .3, fi=.005, fo=.3)
    for i, dt, n, lu in ((0, .9, 'm_thunder_roll_2', -17.), (1, .55, 'm_thunder_crack_1', -12.), (2, .45, 'm_thunder_roll_1', -14.5), (3, .40, 'm_thunder_crack_2', -10.5), (4, .60, 'm_thunder_roll_2', -12.), (5, .70, 'm_thunder_roll_1', -15.5)):          # in truth it would be heard eight seconds later: closer, or nobody would connect the two
        m = stormy.BOLTS[i][0]; q = J['m']['frames'][int(m*FPS)]; d = np.asarray(stormy.bolt_at(i), float)-q['cam']; hit('Thunder', n, t(m+dt), lu, math.degrees(math.atan2(d@q['right'], d@q['fwd'])), 35, .5, half=40, fi=.01, fo=1.5, bass=1., P=C((m, 0), (34.9, 0), (35.4, -26), (36.35, -40), (36.42, -60)))

MUSIC = [(T0-.05, .5), (T0, 1.), (T0+3.3, .5), (T0+4.3, -1.5), (T0+5.9, -1.), (T0+6.5, .5), (T0+18.8, 1.), (T0+19.2, -1.5), (T0+20.4, -1.), (T0+21., .5), (T0+31.5, .5), (T0+33., -.5), (T0+35.5, .5), (T0+36.4, 1.), (T0+46.4, 1.), (T0+47.3, -.5), (T0+48.8, -.5), (T0+49.1, .5), (T0+51.2, .5), (T0+52.5, 1.)]
HITS = [(T0+a, v) for a, v in ((2.88, 1.5), (8.95, 2.), (14.02, 3.), (16.2, 2.5), (23., 4.), (25.45, 4.), (28.12, 4.), (32.25, 2.5), (36.4, 3.), (36.95, 3.), (37.95, 2.), (39.1, 2.), (48.95, 3.))]

def check(got, T):
    """voices never talk over each other; the second before the blast is quiet; everything ends inside the film"""
    for (n, a, b), (k, c, d) in zip(got, got[1:]): assert c > b-.05, 'radio lines %s and %s overlap: %.2f, %.2f' % (n, k, b, c)
    x = Z.read(Z.OUT+'/film_stereo.wav', 2); l = lambda a, b: lufs(x[secs(a):secs(b)], True); print('loudness: gap %.1f, blast %.1f, chase %.1f, gorge %.1f, landing %.1f, last second %.1f LUFS' % (l(T0+35.62, T0+35.95), l(T0+36.4, T0+37.4), l(T0, T0+2.5), l(T0+11, T0+15), l(T0+48.8, T0+50.5), l(95, 96))); assert l(T0+35.62, T0+35.95) < l(T0+36.4, T0+37.4)-20, 'no silence before the blast'; assert abs(len(x)/SR-98.) < .1

def ring(b, t0=51.9, slope=16., room=2.6):
    """the last chord dies away by itself in a big hall instead of being turned down in half a second"""
    i = secs(t0); t = np.arange(len(b)-i)/48000; dry = b[i:]*(10**(-t*slope/20))[:, None]; u = np.arange(secs(room))/48000; ir = np.random.default_rng(5).normal(size=(len(u), 2))*(10**(-u*20/20)*np.minimum(1, u/.02))[:, None]
    f = np.fft.rfftfreq(len(u), 1/48000); ir = np.fft.irfft(np.fft.rfft(ir, axis=0)*(1/np.sqrt(1+(f/3800)**4)*(f/(f+110)))[:, None], len(u), axis=0); ir /= np.sqrt((ir**2).sum(0)); src = np.r_[b[i-secs(1.5):i], dry]; n = 2**21; wet = np.fft.irfft(np.fft.rfft(src, n, axis=0)*np.fft.rfft(ir, n, axis=0), n, axis=0)[secs(1.5):secs(1.5)+len(dry)]
    o = b.copy(); o[i:] = dry+.5*wet*np.minimum(1, t/.7)[:, None]; e = secs(.3); o[-e:] *= np.cos(np.linspace(0, math.pi/2, e))[:, None]; return o
if __name__ == '__main__':
    Z.self_test(); Z.OUT, Z.CL = Z.HERE+'/8_work/7_new_sound', Z.HERE+'/8_work/temporary/sound_clips'; [os.makedirs(d, exist_ok=True) for d in (Z.CL, Z.OUT, Z.OUT+'/parts')]; [os.remove(Z.CL+'/'+f) for f in os.listdir(Z.CL) if f.endswith('.wav')]
    os.makedirs(HERE+'/8_work/temporary', exist_ok=True); J = {k: json.load(open('%s/shot_%d.json' % ((sys.argv+[HERE+'/8_work/1_raw_ship_pictures'])[1], k))) for k in layout.CUT}; C = {}; now = 0.
    for k in layout.CUT: C[k] = now; now += J[k]['n']/FPS
    n8 = round((T0-C[8])*FPS); J[8]['frames'] = J[8]['frames'][:n8]; J[8]['n'] = n8; J['m'] = dict(n=int(X.LEN*FPS), t0=0., frames=frames(J[8]['frames'][-2:])); layout.CUT = (*layout.CUT, 'm'); C['m'] = T0; end = T0+X.LEN; Z.END[0] = end
    j = J[8]['frames'][-1], J['m']['frames'][0]; d = [np.asarray(q['jets']['Fly0'], float)-np.asarray(q['cam'], float) for q in j]; print('join: the lead jet is %.1f m and %.1f m away from the camera' % tuple(np.linalg.norm(q) for q in d))
    Z.RADIO = {**{k: v for k, v in Z.RADIO.items() if k != 'r14'}, **{k: T0+v for k, v in LINES.items()}}; Z.LIFT = {**Z.LIFT, **UPS}; got = Z.talk(C, end); Z.effects(J, C, 42.9); mission(J)
    # one song: the film's until the downbeat at 42 s, there the mission's, equally loud
    a, b = M.rd(Z.HERE+'/4_sound/music/song_part_1_ship.wav'), ring(M.rd(Z.HERE+'/4_sound/music/song_part_2_mission.wav')); g = Z.db(lufs(a[secs(27):secs(41)], True)-lufs(b[:secs(18)], True)); k, i = secs(.012), secs(T0); u = np.sin(np.linspace(0, math.pi/2, k))[:, None]; y = np.zeros((secs(end), 2)); y[:i] = a[:i]; y[i-k:i] *= u[::-1]; y[i:i+len(b)] = b[:len(y)-i]*g; y *= min(1, .99/np.abs(y).max()); M.wr(Z.OUT+'/whole_song.wav', y); Z.song(C, got, Z.OUT+'/whole_song.wav'); print('mission song %+.1f dB' % (20*math.log10(g)))
    print('%d tracks, %d sounds, film %.2f s; radio %s' % (len(Z.T), sum(len(q['clips']) for q in Z.T.values()), end, ', '.join('%s %.2f-%.2f' % q for q in got))); Z.session(C, end, got, 'carrier_sound', MUSIC, HITS); Z.ears(); Z.finish(); check(got, Z.T)
