"""Ship layout in metres, shared by the Blender build and the texture painter.
x = forward, y = port, z = up, waterline z = 0, midships x = 0.
Deck outline measured from USGS orthophotos of two Nimitz-class carriers."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math, random
CUT = (1, 9, 2, 3, 4, 10, 5, 11, 6, 7, 8)                             # order of the shots in the film

HULL_NO = "85"            # fictional; change it here and rebuild
DZ = 19.5                 # flight deck height above the waterline
HANGAR = (7.4, 14.4)      # hangar floor / door head

# deck edge from bow to stern, elevators filled in
PORT = [(166.0, 12.4), (164.6, 13.4), (110, 18.2), (89, 20.6), (66, 38.6), (62, 39.4), (-124, 39.4), (-124.2, 23.4), (-166.4, 22.6)]
STBD = [(166.0, -12.4), (164.6, -13.4), (100, -19.8), (86, -22.0), (69.4, -34.4), (60, -36.2), (-14, -37.6),
        (-110.6, -37.4), (-122.8, -36.6), (-125, -33.6), (-143.5, -30.4), (-149.6, -26.2), (-159.3, -25.8), (-162.8, -19)]

# elevators: x0, x1, y0, y1
ELEV = [(14.5, 35.5, -37.4, -22.4), (-30.5, -9.5, -37.6, -22.4), (-110.5, -89.5, -37.5, -22.4), (-123.8, -102.8, 24.2, 39.4)]

# catapult tracks: launch end, aft end
CATS = [((163.4, -6.6), (69.5, -11.6)), ((163.4, 6.9), (69.5, 4.6)), ((75.6, 29.6), (-18, 24.8)), ((59.6, 35.4), (-34, 34.6))]
JBD = (11.0, 4.3)         # width, height
JBDW = (11.0, 11.0, 11.0, 8.6)   # the outboard waist deflector is narrower

LAND0, LAND1 = (-165.8, -6.4), (79.0, 28.8)   # landing area centreline, ramp to angle front
LAND_W = 12.2                                  # half width
_l = math.dist(LAND0, LAND1)
LDIR = ((LAND1[0]-LAND0[0])/_l, (LAND1[1]-LAND0[1])/_l)
def land(s, t):
    """point s metres up the landing area from the ramp, t metres to port of its centreline"""
    return (LAND0[0]+LDIR[0]*s-LDIR[1]*t, LAND0[1]+LDIR[1]*s+LDIR[0]*t)
WIRES = [52, 64.5, 77, 89.5]                   # arresting wires, metres from the ramp

ISLAND = (-58.0, -31.0)
TOWER = (-83.0, -32.5)                         # aft radar tower

def lerp_x(line, x):
    """y of a bow-to-stern polyline at x"""
    if x >= line[0][0]: return line[0][1]
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        if xb <= x <= xa:
            return ya+(yb-ya)*(xa-x)/(xa-xb) if xa != xb else yb
    return line[-1][1]

def edge(side, x):
    return lerp_x(PORT if side > 0 else STBD, x)

def outline():
    """flight deck polygon, counter-clockwise, with the elevator wells notched out"""
    e1, e2, e3, e4 = ELEV
    p = PORT[:6]+[(e4[1], 39.4), (e4[1], e4[2]), (-124.2, e4[2])]+PORT[7:]
    s = list(reversed(STBD))
    def notch(e): return [(e[0], edge(-1, e[0])), (e[0], e[3]), (e[1], e[3]), (e[1], edge(-1, e[1]))]
    out = [q for q in s if q[0] < e3[0]]+notch(e3)+[q for q in s if e3[1] < q[0] < e2[0]]+notch(e2) \
        + [q for q in s if e2[1] < q[0] < e1[0]]+notch(e1)+[q for q in s if q[0] > e1[1]]
    return p+out

# texture windows (metres) for the two uniquely mapped surfaces
DECK_UV = (-168, 168, -42, 42)
HULL_UV = (-168, 168, -12, 20)

# decal atlas cells: u0, v0, u1, v1 (v up)
DECAL = {'padeye': (.5, 0, .6875, .1875), 'flag': (0, .75, .5, 1), 'ribbons': (.5, .75, .75, 1), 'star': (.75, .75, 1, 1), 'navy': (0, .625, .5, .75), 'danger': (.5, .625, 1, .75),
         'badge1': (0, .375, .25, .625), 'badge2': (.25, .375, .5, .625), 'badge3': (.5, .375, .75, .625), 'ewarn': (.75, .375, 1, .625),
         **{str(d): (d*.1, .1875, d*.1+.1, .375) for d in range(10)}, 'tailcode': (0, 0, .5, .1875), 'jack': (.6875, 0, 1, .1875)}

# second sheet: markings painted onto aircraft skins (livery.py marks)
MARK = {**{str(d): (d*.0625, .8125, (d+1)*.0625, 1.) for d in range(10)}, 'code': (.625, .8125, 1., 1.), **{'low%d' % i: ((i-1)*.25, .5625, i*.25, .8125) for i in (1, 2, 3)}, **{'crest%d' % i: ((i-1)*.25, .3125, i*.25, .5625) for i in (1, 2, 3)}, **{'unit%d' % i: (.0, .3125-.0625*i, .5, .375-.0625*i) for i in (1, 2, 3)}, 'navy': (.5, .1875, 1., .3125), 'star': (.75, .5625, 1., .8125), 'starblue': (.75, .3125, 1., .5625)}

# ---------------------------------------------------------------- hull form (metres; X = waterline station)
def smooth(a, b, x):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)

ZL = [-11.5, -8, -4, -1.5, 0, 1.0, 2.2, 3.4, 4.6, 5.8, 6.6, 7.4, 8.8, 10.2, 11.6, 13.0, 14.4, 15.6, 16.8, 17.9, 18.9]
TOPZ = 16.8
R90 = math.pi/2
# dark openings in the sponson sides: side, x0, x1, z0, z1
PORTS = [(s, x, x+w, 11.6, z1) for s, x, w, z1 in (
    (1, 44, 6, 14.4), (1, 30, 4, 13.0), (1, 12, 9, 14.4), (1, -12, 4, 13.0), (1, -30, 10, 14.4), (1, -56, 5, 13.0), (1, -74, 8, 14.4),
    (-1, 52, 6, 14.4), (-1, 2, 5, 14.4), (-1, -42, 8, 14.4), (-1, -58, 4, 13.0), (-1, -72, 9, 14.4), (-1, -118, 6, 14.4), (-1, -134, 5, 13.0))]
DOORS = [(-1 if e[2] < 0 else 1, e[0], e[1]) for e in ELEV]

def stem(z): return 156+(9.4*(z/TOPZ)**1.15 if z > 0 else z*.5)

def wl(X):
    """waterline half breadth"""
    if X > 30: return 20.4*math.sin(math.pi/2*max(0, (156-X)/126)**1.12)
    if X < -105: return 20.4-4.4*min(1, (-105-X)/53)**2
    return 20.4

def bow_top(x):
    return lerp_x([(165.4, 12.2), (110, 17.2), (89, 19.6), (62, 20.6)], x)

def clear(side, x):
    """0 across an elevator opening, 1 where the sponson is full"""
    w = 1
    for s, a, b in DOORS:
        if s == side: w = min(w, 1-smooth(a-9, a-1.2, x)*(1-smooth(b+1.2, b+9, x)))
    return w

def half(side, X, z):
    """hull surface point (x, half-breadth) for waterline station X at height z"""
    x = X+(stem(z)-156)*smooth(96, 156, X)
    if X < -140: x -= .35*max(0, z)*smooth(-140, -158, X)
    d, y0 = 156-X, wl(X)
    if z <= 0:
        k = -z/11.5
        return x, y0*(1-k**3)**.5*(1-.35*k*smooth(60, 150, X)-.5*k*smooth(-90, -158, X))+.01
    blunt = (1-(1-min(d/3.0, 1))**2.6)**.5
    y = y0+(bow_top(x)*blunt-y0)*min(1, z/TOPZ)**1.9*smooth(40, 70, X) if X > 40 else y0
    if X < -105: y = y0+(20.4-y0)*min(1, z/9)
    if X < -150: y *= .80+.20*(1-min(1, (-150-X)/8)**2.6)**.5
    w = clear(side, x)*smooth(-160, -140, x)
    w *= smooth(100, 78, x) if side > 0 else smooth(84, 66, x)
    if side > 0: w *= smooth(-125.5, -123, x)
    out = abs(edge(side, x))-.8
    if out > y and w > 0 and z > 5.8:
        y += (out-y)*w*(.92*((min(z, 14.4)-5.8)/8.6)**1.05 + .08*smooth(14.4, 16.8, z))
    if z >= TOPZ: y = max(y, out if w > .02 or out < y+.1 else y)
    return x, y


def scuppers():
    """overboard discharges and small hull fittings: side, X, z, kind (0..1); the painter hangs its rust runs here"""
    r = random.Random(11); out = []
    for s in (1, -1):
        for k in range(64):
            X = r.uniform(-150, 128); z = r.choice([2.0, 2.6, 3.3, 4.2, 5.2, 9.5, 12.4, 15.2]); t = r.random()
            if any(q == s and a-2 < X < b+2 for q, a, b in DOORS) and z > 4: continue
            if any(q == s and a-1 < X < b+1 for q, a, b, *_ in PORTS) and z > 10: continue
            out.append((s, X, z, t))
    return out

def jbd_frames():
    """hinge point, heading of each blast deflector (it lies aft of the hinge)"""
    out = []
    for a, b in CATS:
        d = math.dist(a, b); u = ((a[0]-b[0])/d, (a[1]-b[1])/d); out.append(((b[0]-u[0]*17.5, b[1]-u[1]*17.5), math.atan2(u[1], u[0])))
    return out

def padeyes():
    """flush tie-down points over the whole deck, clear of tracks, deflectors and elevator edges"""
    out = []; J = jbd_frames()
    for i in range(-82, 82):
        for j in range(-24, 25):
            x, y = i*2.0+(j % 2), j*1.62
            if not (edge(-1, x)+1.2 < y < edge(1, x)-1.2) or x > 163.5 or x < -163: continue
            if any(e[0]-1 < x < e[1]+1 and e[2]-1 < y < e[3]+1 and not (e[0]+1 < x < e[1]-1 and e[2]+1 < y < e[3]-1) for e in ELEV): continue
            if ISLAND[0]-19 < x < ISLAND[0]+19 and ISLAND[1]-8 < y < ISLAND[1]+7 or TOWER[0]-6 < x < TOWER[0]+6 and y < TOWER[1]+5: continue
            ok = True
            for (a, b), (p, h) in zip(CATS, J):
                d = math.dist(a, b); ux, uy = (a[0]-b[0])/d, (a[1]-b[1])/d; s = (x-b[0])*ux+(y-b[1])*uy; t = -(x-b[0])*uy+(y-b[1])*ux
                if -3 < s < d+4 and abs(t) < 1.5 or -23 < s < -16 and abs(t) < 6.4: ok = False
            if ok: out.append((x, y))
    return out

if __name__ == "__main__":
    P = outline()
    area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(P, P[1:]+P[:1]))/2
    assert area > 0, "outline must be counter-clockwise"
    assert 16000 < area < 21000, area       # real flight deck is about 18,200 m2
    for c in CATS:
        for (x, y) in c: assert edge(-1, x) < y < edge(1, x), c
    print("layout ok, deck area", round(area), "m2")
