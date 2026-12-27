"""How ships move in the sea. A long swell comes from ahead; the carrier answers slowly, digs its bow into every crest and lifts it out again.
Everything is a closed function of the sea clock, so simulation, sea surface, ship, crew and cameras agree. No Blender needed."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import math
import numpy as np
G, V = 9.81, 15.0                                                     # ship speed: the water streams aft
rad = math.radians
T_PLUNGE = 14.77                                                      # sea clock at which all swells meet at the bow: the heaviest plunge
# long swell: height above mean (m), wavelength (m), heading; answer of the ship: pitch (degrees), heave (m); the ship is lowest a moment before the crest arrives
LONG = [(1.15, 330., rad(172), .75, .36), (.50, 430., rad(176), .25, .22), (.40, 255., rad(166), .12, .05)]
LEAD, XC, XB = .32, -10., 150.
W = []
for a, l, h, p, z in LONG: k = 2*math.pi/l; W.append((a, k*math.cos(h), k*math.sin(h), k*V*math.cos(h)-math.sqrt(G*k), rad(p), z, math.cos(h), math.sin(h)))
W = [(*w, -(w[1]*XB+w[3]*T_PLUNGE)) for w in W]
def swell(x, y, t): return sum(a*np.cos(kx*x+ky*y+w*t+f) for a, kx, ky, w, _, _, _, _, f in W)
def drift(x, y, t):
    """horizontal displacement of the surface in the same waves: crests are sharper than troughs"""
    s = [-a*np.sin(kx*x+ky*y+w*t+f) for a, kx, ky, w, _, _, _, _, f in W]; return sum(q*w[6] for q, w in zip(s, W)), sum(q*w[7] for q, w in zip(s, W))
def attitude(t):
    """heave of the midship point (m), pitch (rad, bow down positive), roll (rad, starboard down positive)"""
    e = [math.cos(kx*XB+w*t+f-LEAD) for _, kx, _, w, _, _, _, _, f in W]; heave = -sum(q*w[5] for q, w in zip(e, W)); pitch = sum(q*w[4] for q, w in zip(e, W))
    return heave, pitch, rad(1.05)*math.sin(2*math.pi*t/16.9+.9)+rad(.38)*math.sin(2*math.pi*t/10.7+2.2)
def rise(x, t, y=0.):
    """how far the ship stands above its still-water place at x, y"""
    h, p, r = attitude(t); return h-p*(x-XC)+r*y
def matrix(t):
    """4x4 matrix that carries the resting ship to where it is at time t; it turns about the waterline a little aft of midships"""
    h, p, r = attitude(t); cp, sp, cr, sr = math.cos(p), math.sin(p), math.cos(r), math.sin(r); P = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]); R = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]); M = np.eye(4); M[:3, :3] = P@R; c = np.array([XC, 0, 0.]); M[:3, 3] = c-M[:3, :3]@c+[0, 0, h]; return M
def carry(p, t): M = matrix(t); return M[:3, :3]@np.asarray(p, float)+M[:3, 3]
def turn(v, t): return matrix(t)[:3, :3]@np.asarray(v, float)
def dig(t): """water level at the stem measured on the ship, and how fast it rises there"""; f = lambda q: float(swell(XB, 0., q))-rise(XB, q); return f(t), (f(t+.02)-f(t-.02))/.04
def table(path, t0, secs, side=1, rate=96):
    """for bow.glsl: swell at the inflow, height and slope of the ship at the bow"""
    T = t0+np.arange(int(secs*rate)+3)/rate; np.array([(swell(176., side*8., t), rise(XB, t, side*13.), (rise(XB+5, t)-rise(XB-5, t))/10) for t in T], np.float32).tofile(path)
def group(a, b):
    """best moment between two clock readings for a heavy plunge"""
    T = np.arange(a, b, .02); D = np.array([dig(t)[0] for t in T]); i = D.argmax(); return float(T[i]), float(D[i])

if __name__ == '__main__':
    T = np.arange(0, 120, .05); A = np.array([attitude(t) for t in T]); D = np.array([dig(t) for t in T]); Z = np.array([rise(XB, t) for t in T])
    print('heave %.2f m, pitch %.2f deg, roll %.2f deg, bow moves %.1f..%.1f m, water on the stem %.1f..%.1f m, up to %.1f m/s' % (abs(A[:, 0]).max(), math.degrees(abs(A[:, 1]).max()), math.degrees(abs(A[:, 2]).max()), Z.min(), Z.max(), D[:, 0].min(), D[:, 0].max(), D[:, 1].max()))
    m = matrix(14.); assert np.allclose(m[:3, :3]@m[:3, :3].T, np.eye(3)) and abs(carry((XB, 0, 0), 14.)[2]-rise(XB, 14.)) < .05; print('plunges:', [tuple(round(q, 2) for q in group(a, a+9)) for a in range(8, 100, 9)])
