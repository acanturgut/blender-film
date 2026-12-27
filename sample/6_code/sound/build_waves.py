"""Waves hitting the ship. Real surf ("Oceanwavescrushing", 4_sound/recordings) slowed down for weight, under slams and bursts made with ElevenLabs (4_sound/waves/*.mp3).
python 6_code/sound/build_waves.py  ->  wave_slam, wave_burst, wave_over_camera, wave_side and bow_rush_loop in 4_sound/effects/from_recordings. In every wave file the water hits HIT seconds after the start."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, os, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(HERE)); import mix
from mix import secs, filt, db, SR
HIT = .30; _C = {}
def src(n):
    """any recording as 48 kHz stereo"""
    if n not in _C: p = '%s/4_sound/waves/%s.mp3' % (HERE, n) if n != 'surf' else HERE+'/4_sound/recordings/water_waves_01.ogg'; _C[n] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
    return _C[n]
def put(B, n, peak, at, g, a=0., b=99., rate=1., lo=None, hi=None, pan=0., fi=.01, fo=.4):
    """layer n: the moment `peak` of the source lands `at` seconds after the hit; a..b is the part of the source that is used"""
    x = src(n)[secs(a):secs(b)]; i = np.arange(int(len(x)/rate)-1)*rate; k = i.astype(int); u = (i-k)[:, None].astype(np.float32); x = x[k]*(1-u)+x[np.minimum(k+1, len(x)-1)]*u if rate != 1 else x; B.add(filt(x, lo, hi) if lo or hi else x, HIT+at-(peak-a)/rate, g, pan, fi, fo)
def done(B, name, lo=-9, hi=7, top=.75):
    """lo, hi: dB below 150 Hz once the first push is over, and above 1200 Hz; with more bass than this a wave sounds like thunder"""
    x = filt(B.a, 30, None, 2); m = np.arange(len(x))/SR-HIT; x = x+(db(np.interp(m, (.06, .40), (lo+6, lo)))[:, None]-1)*filt(x, None, 150, 1)+(db(hi)-1)*filt(x, 1200, None, 1); f = secs(1.2); x[-f:] *= (np.linspace(1, 0, f)**1.5)[:, None]; x[:48] *= np.linspace(0, 1, 48)[:, None]; mix.wr('%s/4_sound/effects/from_recordings/%s.wav' % (HERE, name), mix.limit(x*top*1.35/np.abs(x).max(), top)); return x
def spray(B, at, g, n=3.6): put(B, 'spray4', .5, at, g, .5, 4.9, lo=1100, fi=.35, fo=n*.5, pan=-.35); put(B, 'spray4', 1.3, at+.06, g-1, 1.3, 4.9, rate=.93, lo=1100, fi=.45, fo=n*.5, pan=.4)

def build():                                                                          # the second number of put() is where the layer begins in its source: all beginnings meet on the hit
    B = mix.Bus(5.6); put(B, 'slam1', .05, 0, 1); put(B, 'slam4', .19, .01, 1); put(B, 'slam2', .54, .02, 3, hi=150); put(B, 'burst2', .04, .03, -1, lo=80, fo=2.5); put(B, 'surf', 92.6, .05, 2, 92.35, 95.6, .72, hi=7000, fi=.25, fo=1.6); spray(B, .5, 13); done(B, 'wave_slam')                    # the bow falls into the sea
    B = mix.Bus(6.2); put(B, 'slam4', .19, 0, 0); put(B, 'slam2', .54, .01, 2, hi=170); put(B, 'burst1', .53, .02, -2, fo=2.); put(B, 'burst3', 1.13, .50, 1, fo=2.); put(B, 'surf', 21.2, .25, 5, 20.9, 24.2, .8, hi=8000, fi=.3, fo=1.6); spray(B, 1., 14); done(B, 'wave_burst')                    # digs in, half a second later the plume stands
    B = mix.Bus(4.6); put(B, 'lens1', .13, 0, 1, a=.11, fi=.035); put(B, 'slam1', .05, 0, -3, a=.03, fi=.04); put(B, 'burst2', .04, .02, 1, lo=60, fo=2.2); put(B, 'burst3', 1.13, .10, 0, a=.95, fi=.12, fo=1.8); put(B, 'under2', 1.42, .06, -4, a=1.3, b=5., hi=1200, fo=1.5); put(B, 'surf', 73.9, .05, 3, 73.8, 77., .85, fi=.1, fo=1.4); spray(B, .7, 15); done(B, 'wave_over_camera')     # a sheet of water right over the listener
    B = mix.Bus(5.0); put(B, 'burst1', .53, 0, 0, fo=2.); put(B, 'surf', 51.7, .05, 7, 51.5, 54.6, 1., fi=.2, fo=1.4); put(B, 'slam2', .54, 0, -4, hi=220); spray(B, .4, 13); done(B, 'wave_side', -12, 8)                                                                                                         # smaller plume along the hull
    n, f = secs(16.), secs(2.); x = filt(src('plough4')[secs(5.):secs(5.)+n+f], 32, None); y = mix.loop('bow_wave_loop', n+f, .9, 2.); r = lambda q: np.sqrt((q**2).mean()); x = x/r(x)+.7*y/r(y); w = np.linspace(0, np.pi/2, f)[:, None]; x[:f] = x[:f]*np.sin(w)+x[n:]*np.cos(w); x = x[:n]; mix.wr(HERE+'/4_sound/effects/from_recordings/bow_rush_loop.wav', mix.limit(x*.12/r(x), .8))

def check():
    for n in ('wave_slam', 'wave_burst', 'wave_over_camera', 'wave_side'):
        x = mix.rd('%s/4_sound/effects/from_recordings/%s.wav' % (HERE, n)); low = np.abs(filt(x, 30, 160).mean(1)); e = np.convolve(low[::48], np.ones(20)/20, 'same'); t = np.nonzero(e > .4*e.max())[0][0]/1000; assert abs(t-HIT) < .06, (n, t); assert np.abs(x).max() < .9 and np.abs(x[-200:]).max() < .003; print('%-18s %.2f s, hits at %.2f s, peak %.2f' % (n, len(x)/SR, t, np.abs(x).max()))
    x = mix.rd(HERE+'/4_sound/effects/from_recordings/bow_rush_loop.wav'); j = np.abs(np.diff(np.concatenate([x[-2400:], x[:2400]]), axis=0)); assert j[2399].max() < 3*j.mean(0).max()+.01; a = [20*np.log10(np.sqrt((x[k:k+SR]**2).mean())) for k in range(0, len(x), SR)]; print('bow_rush_loop      %.2f s, level %.1f..%.1f dB, no step at the seam' % (len(x)/SR, min(a), max(a)))
if __name__ == '__main__': build(); check()
