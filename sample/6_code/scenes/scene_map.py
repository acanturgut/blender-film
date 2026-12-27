"""The 24 scenes of the film and the files behind them.
python 6_code/scenes/scene_map.py                 the whole table
python 6_code/scenes/scene_map.py 4 17 75.4s      only these: a number is a scene, a number with s is a second of the film. Drawn by, shot, first picture, last picture + 1, name
The start scripts in 6_code/run ask jobs() what there is to draw."""
import os, re, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
from mission import SCENES as MISSION
from layout import CUT
FPS, SHIP, END = 24, 1008, 2304          # pictures a second, pictures of the first eleven scenes, pictures of the film with its black end
FILM = [(0., 'IN THE CLOUD', 'three jets, wing to wing'), (6., 'DIVE', 'down to the ship'), (10.5, 'BOW', 'the wave goes over us'), (15., 'YELLOW JACKET', 'the jet is waved to the catapult'), (17.25, 'HOOK UP', 'launch bar into the shuttle'), (19.5, 'RUN CLEAR', 'the crew gets out of the way'), (21.75, 'BURNERS', 'full power'), (24., 'SALUTE', 'the pilot is ready'), (26.25, 'LAUNCH OFFICER', 'hand to the deck'), (28.5, 'SHOT', 'the catapult fires'), (32.25, 'FLY-BY', 'round the ship, three jets over our heads')]
SCENES = [(i+1, t, n, w) for i, (t, n, w) in enumerate(FILM)]+[(n, SHIP/FPS+t, a, b) for n, t, a, b in MISSION]
START = [round(q[1]*FPS) for q in SCENES]+[END]          # first picture of every scene
PARTS = [('ship', k, START[i], START[i+1]) for i, k in enumerate(CUT)]+[('ship', 12, 1008, 1071), ('island', 13, 1071, 2127), ('ship', 14, 2127, 2232), ('black', 0, 2232, END)]          # what each picture of the film is drawn by
ISLAND = [(63, 396), (396, 700), (700, 864), (864, 1119)]          # one run of isle.py each: it builds only what these pictures show, and the same bushes stand in the same places every time
NAME = {'ship': 's%d_%04d.exr', 'island': 'i%04d.exr'}
def files(a, b):
    """pictures a to b of the film -> the parts they are drawn by; island files carry the number of the mission picture (film picture - 1008), ship files count from 0 in every shot"""
    return [(q, k, max(a, c)-(c if q == 'ship' else SHIP), min(b, d)-(c if q == 'ship' else SHIP)) for q, k, c, d in PARTS if a < d and b > c]
def find(x):
    """'4' = scene 4, '75.4s' = this second of the film -> scene number, first picture, last picture + 1"""
    if re.fullmatch(r'\d+', x) and 1 <= int(x) <= len(SCENES): n = int(x); return n, START[n-1], START[n]
    if re.fullmatch(r'\d*\.?\d+s', x) and round(float(x[:-1])*FPS) < END: a = round(float(x[:-1])*FPS); return sum(q <= a for q in START), a, a+1
    sys.exit('%s: the film has the scenes 1 to %d and the seconds 0s to %.1fs. All scenes: 6_code/scenes/scene_map.py' % (x, len(SCENES), (END-1)/FPS-.05))
def jobs(*x):
    """what there is to draw, for scenes and seconds like in find(), or for the whole film, the island in its fixed parts: ship, island or black, shot, first picture, last picture + 1, name"""
    if x: return [(*q, SCENES[n-1][2]) for n, a, b in map(find, x) for q in files(a, b)]
    return [(q, k, a, b, 'ISLAND %d-%d' % (a, b) if q == 'island' else SCENES[START.index(c)][2] if c in START else 'LANDING') for q, k, c, d in PARTS[:-1] for a, b in (ISLAND if q == 'island' else [(0, d-c)])]
if __name__ == '__main__':
    if sys.argv[1:]: [print(*q) for q in jobs(*sys.argv[1:])]; sys.exit()
    assert sum(d-c for q, k, c, d in PARTS) == END and all(p[3] == q[2] for p, q in zip(PARTS, PARTS[1:])) and files(1008, 1080) == [('ship', 12, 0, 63), ('island', 13, 63, 72)] and sum(q[3]-q[2] for q in jobs()) == 2232 and find('75.4s') == (20, 1810, 1811)
    for n, t, name, what in SCENES:
        a, b = START[n-1], START[n]; print('%2d  %5.2f - %5.2f s  %-15s %-52s %s' % (n, t, b/FPS, name, what, ', '.join(q == 'black' and 'black, no files' or '%s to %s' % (NAME[q] % ((k, c) if q == 'ship' else c), (NAME[q] % ((k, d-1) if q == 'ship' else (d-1)))) for q, k, c, d in files(a, b))))
