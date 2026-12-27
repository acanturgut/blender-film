#!/usr/bin/env python3
"""Rebuild the 33 carrier effects with Python 3 and NumPy.

Run python build_fx.py FOLDER, where FOLDER holds the recordings as .wav files (48 kHz, stereo, 16 bit):
ffmpeg -i wind_howl_01.ogg -ar 48000 -ac 2 -c:a pcm_s16le FOLDER/wind_howl_01.wav   and the same for the others.
For credit generation, place sfx_packs.json alongside the recwav directory.
All source times are seconds. Signal arrays use frames first and float64 samples.
The build runs serially. No network access or audio device is required.
"""
import os

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

from pathlib import Path
import argparse
import hashlib
import json
import wave
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'wav'
S = 48000
T = 2*np.pi
SPECS = [
    ('ocean_ambience_loop', 2, 30), ('bow_wave_loop', 2, 20),
    ('wake_churn_loop', 2, 20), ('wind_altitude_loop', 2, 20),
    ('cloud_punch', 2, 4), ('hull_hum_loop', 1, 20),
    ('ship_horn', 1, 9), ('jet_idle_loop', 1, 15),
    ('jet_spool_up', 1, 6), ('afterburner_light', 1, 3),
    ('afterburner_loop', 1, 10), ('catapult_launch', 1, 6),
    ('catapult_steam_loop', 1, 10), ('jbd_raise', 1, 5),
    ('jet_flyby_low', 2, 8), ('formation_flyover', 2, 12),
    ('helicopter_loop', 1, 12), ('turboprop_idle_loop', 1, 12),
    ('deck_ambience_loop', 2, 30), ('tow_tractor_loop', 1, 10),
    *[(f'chain_clank_{i}', 1, 1.5) for i in range(1, 4)],
    *[(f'boots_nonskid_{i}', 1, .5) for i in range(1, 5)],
    ('arresting_trap', 1, 6), ('elevator_move', 1, 10),
    ('flight_deck_klaxon', 1, 4), ('flag_flap_loop', 1, 10),
    ('ciws_burst', 1, 3), ('reveal_boom', 2, 6),
]
ids = dict(
    N='jet_nimitz', L='jet_lincoln', F='jet_f16', D='deck_stennis', H='heli_blackhawk',
    S='steam_release', W='water_waves', R='water_rocks', J='water_fjord', A='wind_howl',
    M='metal_impact', B='thunder', O='ship_horn', K='ship_telegraph', Q='ship_alarm',
)

mute_sources = False


def count(s):
    return round(S*s)


def rms(x):
    return np.sqrt(np.mean(x*x) + 1e-20)


def u(x):
    return x/rms(x)


def peak(x):
    return np.max(abs(x))


def band(x, lo, hi):
    f = np.maximum(np.fft.rfftfreq(len(x), 1/S), .01)
    g = 1/np.sqrt((1 + (lo/f)**8)*(1 + (f/hi)**8))
    g[0] = 0
    return np.fft.irfft(np.fft.rfft(x)*g, len(x))


def smooth(x):
    z = np.clip(x, 0, 1)
    return z*z*(3 - 2*z)


def gate(t, a, b, r=.02, f=.1):
    return smooth((t - a)/r)*smooth((b - t)/f)


def pulse(t, a, decay, r=.002):
    y = np.maximum(t - a, 0)
    return smooth(y/r)*np.exp(-y/decay)


def osc(freq):
    return np.sin(T/S*np.cumsum(freq))


def put(x, y, a):
    i = count(a)
    n = min(len(x) - i, len(y))
    if n > 0:
        x[i:i + n] += y[:n]


def echo(x, wet=.22, tail=2.2):
    # Dark, discrete image returns followed by sparse, decaying scatter.
    h = np.zeros(count(tail))
    for j, d in enumerate([.067, .113, .182, .276, .419]):
        h[count(d + rng.uniform(-.01, .01))] = (-.76)**j
    k = rng.integers(count(.15), len(h), 4200)
    h[k] += rng.normal(size=len(k))*.055*np.exp(-4*k/len(h))
    h /= np.linalg.norm(h)
    n = 1 << (len(x) + len(h) - 1).bit_length()
    return x + wet*np.fft.irfft(np.fft.rfft(band(x, 32, 3900), n)*np.fft.rfft(h, n), n)[:len(x)]


def path(key):
    return rec/(ids[key] + '_01.wav')


def raw(key, a, d, ch=0):
    if mute_sources:
        return np.zeros(count(d))
    used.add(key)
    with wave.open(str(path(key))) as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (S, 2, 2)
        w.setpos(count(a))
        return np.frombuffer(w.readframes(count(d)), '<i2').reshape(-1, 2)[:, ch]/32768.


def at(x, q):
    # Four-point Lagrange interpolation. Sources are band limited before acceleration.
    i = np.clip(q.astype(int), 1, len(x) - 3)
    f = q - i
    return (x[i]*(1 + f)*(1 - f)*(2 - f)/2 + x[i + 1]*(1 + f)*f*(2 - f)/2
            - x[i - 1]*f*(1 - f)*(2 - f)/6 - x[i + 2]*(1 + f)*f*(1 - f)/6)


def ride(x, seconds=.14, limit=1.48):
    # Smooth clip gain for isolated close splashes and gusts. No peak limiter.
    n = count(seconds)
    y = x[:len(x)//n*n].reshape(-1, n)
    g = np.sqrt(np.mean(y*y, axis=1))
    g = np.maximum(g, np.maximum(np.roll(g, 1), np.roll(g, -1))*.68)
    gain = np.minimum(1, limit*rms(x)/(g + 1e-10))**.81
    return u(x*np.interp(np.arange(len(x)), np.arange(len(g))*n + n/2, gain))


def clip(key, a, q, lo=40, hi=15500, ch=0):
    """Read time curve q relative to a, filter at playback pitch and set unit RMS."""
    z = raw(key, a, q[-1] + .05, ch)
    if len(z) < q[-1]*S:
        raise ValueError((key, a, q[-1]))
    if len(q) > 1:
        speed = np.max(np.diff(q))*S
        if speed > 1.015:
            z = band(z, 12, 19000/speed)
    return u(band(at(z, q*S), lo, hi))


def drift(t, hz):
    k = np.arange(0, t[-1] + 2/hz, 1/hz)
    return np.interp(t, k, rng.uniform(-1, 1, len(k)))


def noise(t, lo, hi):
    return u(band(rng.normal(size=len(t)), lo, hi))


def sub(t):
    return noise(t, 25, 66) + .22*noise(t, 42, 99)


def shock(t, a, level=1):
    y = np.maximum(t - a, 0)
    return level*(np.sin(T*(39*y + 1.84*(1 - np.exp(-y*32))))*pulse(t, a, .206, .0009)
                  +.45*noise(t, 50, 203)*pulse(t, a, .115))


def tear(t):
    # Randomly clustered shock fronts. Positive compression, falling ramp, rarefaction.
    y = np.zeros(len(t))
    for ms, rate in [(.42, 174), (1.2, 87), (3.1, 50)]:
        k = rng.integers(0, len(t), int(rate*t[-1]))
        p = np.zeros_like(y)
        p[k] = rng.uniform(.24, 1, len(k))*(1 + .44*drift(t, 19)[k])
        w = np.linspace(0, 1, count(ms*.001))
        front = (1 - 1.6*w)*np.exp(-1.5*w)
        front = .77*front + .23*(1 - 2*w)
        y += np.convolve(p, front, 'full')[:len(t)]
    return u(band(y, 110, 14800))


def roar(t, a=4):
    x = clip('N', a, t, 51, 13200)
    chest = u(band(x, 85, 365))
    return x + .56*chest + .5*sub(t) + .43*tear(t)


def air(t, a=3):
    # Reduce the outdoor recording's prominent 700–1050 Hz wind howl.
    x = raw('A', a, t[-1] + .01)[:len(t)]
    n = 4096
    w = np.hanning(n)
    v = np.pad(x, n)
    frames = np.lib.stride_tricks.sliding_window_view(v, n)[::n//4]
    y = np.zeros_like(v)
    # Track narrow tones instead of cutting an entire octave out of the air bed.
    for i, frame in enumerate(frames):
        f = np.fft.rfft(frame*w)
        amp = abs(f[:360])
        ref = np.median(amp[28:258])
        cap = ref*2.7
        f[39:360] *= 1/np.sqrt(1 + (amp[39:360]/(cap + 1e-10))**2)
        start = i*n//4
        y[start:start + n] += np.fft.irfft(f)*w
    return ride(band(y[n:-n], 55, 7300))


def sea(t, c, kind):
    # Avoid identical swells when ambience, wake and bow play together in game.
    a, speed = {'ocean':([28, 165], .91), 'bow':([45, 193], .77), 'wake':([11, 212], 1.07)}[kind]
    return ride(clip('W', a[c], t*speed, 65, 11200, c), .11, 1.3)


def idle(t, c=0):
    # Two distinct Stennis shots. Keep compressor blade tones close to original pitch.
    a = clip('D', 11.24, np.minimum(t, 9.3)*.96, 110, 11700, c)
    b = clip('D', 26.35, np.maximum(t - 7.47, 0)*1.01, 100, 12400, 1 - c)
    f = smooth((t - 7.6)/1.52)*T/4
    return .55*(ride(a)*np.cos(f) + ride(b)*np.sin(f)) + .66*ride(clip('L', 1.8, t*.59, 52, 5300))


def hit(d, rate=1, boot=False):
    v = np.arange(count(d))/S
    m = raw('M', rng.choice([.063, .381, .71]), .29, 1)
    start = max(0, np.argmax(abs(m) > .21*peak(m)) - 45)
    z = at(np.pad(m, (0, count(d*rate) + 2)), start + v*rate*S)
    z = band(z, 75, 2400 if boot else 13400)*gate(v, 0, d, .0007, d*.36)
    z *= smooth((.271 - v*rate)/.056)
    z = z/(peak(z) + 1e-10)
    if not boot:
        off = rng.choice([1.15, 2.93, 12.78, 17.59, 20.35])
        k = raw('K', off, 1.42)
        start = max(0, np.argmax(abs(k) > .14) - 24)
        k = at(np.pad(k, (0, count(d*rate) + 2)), start + v*rate*.67*S)
        k = band(k, 180, 13600)*gate(v, 0, d, .0005, d*.45)
        k *= smooth((1.36 - v*rate*.67)/.17)
        z = .45*z + 1.02*k/(peak(k) + 1e-10)
        for i, f in enumerate([474, 786, 1310, 2284, 3620, 6061]):
            z += .072*np.sin(T*v*f*rate*rng.uniform(.96, 1.04))*pulse(v, 0, .33/(1 + i*.36))
    return z


def moving(t, group):
    out = np.zeros((len(t), 2))
    for j, center in enumerate([7.19, 6.59, 7.65] if group else [3.70]):
        v, h = (174, 118 + 18*j) if group else (189, 51)
        # Exact retarded emission time with t=0 at reception of overhead event.
        b = v/343
        y = t - center + h/343
        e = (y - np.sqrt((b*y)**2 + (1 - b*b)*(h/343)**2))/(1 - b*b)
        dist = np.hypot(v*e, h)
        side = v*e/dist
        q = e - e[0] + .12
        src = np.arange(count(q[-1] + .15))/S
        x = roar(src, [2.8, 5.3, 7.6][j])
        x += .53*clip('L', 1.79 + .33*j, src*(.47 - .019*j), 112, 6700)
        x += .33*clip('D', 11.26, src*.413, 450, 7300, j%2)
        x = band(x, 24, 9280)
        low = band(x, 24, 410)
        mid = band(x, 410, 2200)
        close = h/dist
        rear = (1 + side)/2
        env = close**(.96 if group else .98)*(.75 + .46*rear)
        env *= 1 + (.34 if group else .19)*np.exp(-((t - center)/(.29 if group else .17))**2)
        # Keep a real moving intake and nozzle transition under the image-source model.
        near = (t - center)*(.77 if group else 1.03)
        source_time = np.clip(near + 5.88, .18, 9.85)
        passby = clip('F', [0, 10.05, 18.42][j], source_time, 67, 12600)
        passby *= gate(near, -5.43, 3.8, 1.43, 1.02)
        pan = side*(.57 if group else .92) + [0, -.38, .38][j]
        delta = (np.sqrt(dist**2 + 4*h*9) - dist)/343
        for c, sign in enumerate([-1, 1]):
            pos = S*(q + sign*pan*.00031)
            z = at(low, pos) + at(mid, pos)*close**.35 + at(x - low - mid, pos)*close**.6*(.45 + 1.14*rear)
            z += .38*at(x, pos - delta*S)
            z += .71*passby*(.92 + .19*side)
            z += .19*at(mid, pos - S*(.012 + .006*c + .003*rear))
            out[:, c] += z*env*np.sqrt(1 + pan*sign)*[1, .53, .49][j]
    for c in range(2):
        center = 7.19 if group else 3.70
        rumble = clip('N', 12 + c*4, t*.62, 45, 465)
        thunder = ride(clip('B', 1.08 + 2.55*c, t*.81, 39, 311))
        trail = gate(t, center - .15, t[-1], 1.02, t[-1] - center - .95)
        env = np.exp(-np.abs(t - center)/(3.6 if group else 2.26))
        z = echo(out[:, c], .35, 3.8) + .35*rumble*env + .39*thunder*trail
        if not group:
            z *= 1 + .34*smooth((np.abs(t - center) - .18)/.79)
        z *= 1 + .17*np.exp(-((t - center)/(.105 if group else .085))**2)
        out[:, c] = z*gate(t, 0, t[-1], .82, 1.37)
    return out


def horn_partials(t, pitch, offset):
    # Extract the recorded horn's changing complex partials by synchronous detection.
    # Reject wind/overload products outside narrow lines, replace the pitch reference.
    m = raw('O', 20.25, 4.8)
    w = np.hanning(6240)
    k = np.arange(0, len(m) - len(w), 480)
    frames = np.lib.stride_tricks.sliding_window_view(m, len(w))[k]
    v = np.arange(len(w))/S
    out = np.zeros_like(t)
    for j in range(2, 33):
        a = np.einsum('ij,j->i', frames, w*np.exp(-1j*T*115.74*j*v))*2/w.sum()
        a *= np.exp(-1j*T*115.74*j*k/S)
        # Retain phase motion, subtract the common detuning of the recorded blast.
        a *= np.exp(1j*T*.068*j*k/S)
        z = np.interp(t + offset, k/S, a)
        out += np.real(z*np.exp(1j*T*pitch*j*t))
    return out


def horn(t):
    out = horn_partials(t, 75.1, -.3)
    x = u(out)*gate(t, .45, 4.55, .24, .22)
    x += .18*clip('S', 12, t*.53, 130, 4800)*(.38*gate(t, .45, 4.55) + gate(t, .12, .85, .12, .4))
    # Keep the tuning reference independent of the moving phases of the reflections.
    fundamental = gate(t, .45, 4.55, .24, .22) + .23*pulse(t, 4.28, .97, .26)
    return echo(x, .40, 4.4) + .94*fundamental*np.sin(T*75.1*t)


def rotor(t):
    # Track blade phase at the second harmonic, then correct long-term phase drift.
    m = raw('H', 16.25, 15)
    g = np.arange(0, len(m), 96)
    tt = g/S
    base = 34.42
    a = np.convolve(m[g]*np.exp(-1j*T*base*tt), np.hanning(321), 'same')
    ph = base*tt + np.unwrap(np.angle(a))/T
    q = np.interp(34*t + ph[100], ph, tt)
    x = at(m, q*S)
    slap = np.maximum(0, np.cos(T*17*t + .3))**6
    wash = u(band(x, 210, 8400))
    whine = clip('D', 11.24, t*.66, 890, 5500, 1)
    return (u(band(x, 19, 9500)) + (.34 + .68*slap)*wash
            +.21*u(band(x, 1450, 8200)) + .13*whine + .28*u(band(x, 26, 65)))


def loops(name, t):
    d = drift(t, .55)
    if name.startswith(('bow', 'ocean', 'wake', 'wind', 'deck')):
        channels = []
        low = sub(t)
        for c in range(2):
            if name.startswith('wind'):
                x = air(t, 48 + 23*c)
                z = .55*x + .22*ride(band(x, 1650, 6400)) + .52*ride(band(x, 93, 430))
                z += .31*clip('S', 9 + 18*c, t*.42, 550, 4500)
                z += .36*low + .36*sub(t)
                z *= 1 + .34*d + .23*drift(t, 1.3)
            elif name.startswith('deck'):
                z = .46*clip('L', 1.75, t*.31, 50, 3200) + .42*air(t, 46 + 31*c)
                z += .19*clip('S', 3 + 23*c, t*.71, 1200, 8300)
                for off, shot, speed in [(.5, 11.38, .95), (8.2, 26.61, 1.02), (17.2, 11.16, .85), (23, 26.3, .96)]:
                    v = np.arange(count(8.35))/S
                    turbine = clip('D', shot, v*speed, 200, 8800, c)
                    put(z, .48*turbine*gate(v, 0, 8.35, 2.1, 2.6), off)
                z += .27*low
                z += .5*clip('N', 2 + 6*c, t*.55, 80, 2650)*(.62 + .52*d)
                for a in [3.3, 3.54, 10.4, 18.3, 23.5, 23.68, 27.7]:
                    put(z, .85*hit(1.3, .73), a + c*.003)
            else:
                kind = name.split('_')[0]
                z = sea(t, c, kind)
                offset = {'bow':3, 'ocean':0, 'wake':-6}[kind]
                foam = ride(clip('J', 14 + 41*c + offset, t*.94, 310, 12500, c))
                deep = ride(clip('R', 31 + 24*c - offset, t*.71, 44, 280, c))
                if name.startswith('ocean'):
                    z = .64*z + .43*deep + .47*foam + .24*low
                    z += .24*ride(clip('J', 3 + 60*c, t*.65, 210, 10800, 1 - c))
                elif name.startswith('bow'):
                    swell = sum(gate(t, a, a + b, b*.37, b*.63) for a, b in [(0, 4.5), (3.8, 6), (8.2, 5.2), (12, 6.4), (17.2, 5)])
                    z = (.68*z + .65*deep + .65*low + .26*sub(t))*(.45 + .84*swell) + foam*(.23 + .72*np.interp(t - .42, t, swell))
                else:
                    screw = sum(np.cos(T*f*t) for f in (8.3, 8.48, 8.18, 8.59))
                    z = .53*z + .62*foam + .62*deep + (.52*low + .35*sub(t))*(1 + .13*screw)
                    z += .31*clip('J', 31 + 24*c, t*.42, 94, 340)*(1 + .11*screw)
                    for k in range(4):
                        bubbles = ride(clip('J', 4 + 19*k + 1.6*c, t*(.69 + k*.076), 133, 12100, c))
                        z += .24*bubbles*(1 + .29*np.cos(T*t*[8.3, 8.48, 8.18, 8.59][k]))
            channels.append(z)
        return np.stack(channels, 1)
    if name == 'afterburner_loop':
        x = roar(t, 7)*(1 + .12*d) + .52*clip('L', 1.78, t*.86, 86, 9400)
        # Nonlinear steepening of recorded pressure waves. DC removed after the splice.
        return x + .046*band(x*x, 80, 12700)
    if name == 'helicopter_loop':
        return rotor(t)
    if name == 'jet_idle_loop':
        return idle(t) + .23*clip('N', 1, t*.84, 130, 7900) + .31*sub(t)
    if name == 'catapult_steam_loop':
        x = clip('S', 3, t*.89, 320, 15400)
        breath = clip('S', 25, t*.49, 173, 2400)
        return (.71*x*(.86 + .22*d + .13*drift(t, 11)) + .66*breath*(1 + .33*drift(t, 2))
                +.27*clip('S', 42, t*.63, 194, 780)*(1 + .37*drift(t, 5)))
    if name == 'flag_flap_loop':
        x = .29*air(t, 72) + .14*clip('N', 3, t*.66, 74, 365)
        for a in np.cumsum(rng.exponential(.16, 100)):
            if a > t[-1]:
                break
            v = np.arange(count(.19))/S
            snap = clip('N', rng.uniform(1, 24), v*.59, 85, 4500)*pulse(v, 0, rng.uniform(.012, .053), .001)
            put(x, snap*rng.uniform(.35, 1.52), a)
        return x
    if name == 'hull_hum_loop':
        return (.67*clip('H', 16, t*.59, 28, 192) + .38*clip('L', 1.77, t*.46, 98, 1500)
                +.31*sub(t) + .51*np.sin(T*37.1*t) + .21*np.sin(T*74.35*t))
    if name == 'tow_tractor_loop':
        p = T*np.cumsum(28 + 1.1*d + .23*drift(t, 7))/S
        return (clip('H', 2, t*.69, 38, 1950)*(.61 + 1.17*np.maximum(np.sin(p), 0)**5)
                +.47*np.sin(2*p) + .31*clip('D', 11.5, t*.68, 190, 4900))
    if name == 'turboprop_idle_loop':
        return clip('H', 7, t*1.58, 36, 8600) + .49*clip('D', 26.5, t*.78, 300, 7700) + .26*sub(t)
    raise ValueError(name)


def make(name, t):
    if name.endswith('_loop'):
        return loops(name, t)
    if name == 'ship_horn':
        return horn(t)
    if name in ('jet_flyby_low', 'formation_flyover'):
        return moving(t, name.startswith('formation'))
    if name == 'reveal_boom':
        hit1 = hit(2.6, .41)
        body = shock(t, .002, 5.2) + 3.15*osc(29 + 29*np.exp(-t*5))*pulse(t, .004, 1.21)
        ch = []
        for c in range(2):
            thunder = ride(clip('B', 1.03 + c*1.46, t*.73, 38, 6700))
            z = body + thunder*(1.52*pulse(t, .004, 1.53) + .33*gate(t, .03, 6, .2, 2))
            z += .76*sub(t)*pulse(t, .011, 1.82, .024)
            put(z, hit1*4.85, .003 + c*.001)
            z += .67*clip('N', 18 + c*3, t*.72, 121, 8600)*pulse(t, .004, .71)
            z += .4*u(band(thunder, 450, 5800))*pulse(t, .005, 1.7)
            z *= 1 + .4*pulse(t, .002, .055, .003)
            ch.append(echo(z, .33, 4))
        return np.stack(ch, 1)
    if name == 'cloud_punch':
        opening = smooth((t - 2.13)/.007)
        thump = shock(t, 2.13, 2.8)
        channels = []
        for c in range(2):
            rush = .54*air(t, 53 + c*12) + .48*sub(t) + .45*clip('N', 2 + c*5, t*.81, 98, 490)
            exhaust = roar(t, 7 + c*6)*opening*(1.23 - .44*smooth((t - 2.13)/1.6))
            channels.append(echo(rush*gate(t, 0, 3.1, 2.3, .87) + thump + exhaust))
        return np.stack(channels, 1)
    if name == 'catapult_launch':
        drive = smooth((t - .85)/2.2)
        q = np.cumsum(.85 + .32*drive - .47*smooth((t - 2.98)/.55))/S
        x = roar(q, 9)*(.16 + gate(t, .85, 6, .022, 2.96)*(.74 + .7*drive))
        x += clip('L', 15.84, t*.81, 79, 15500)*gate(t, .85, 4.9, .05, 1.85)*.73
        x += clip('F', 2.93, t, 61, 12800)*gate(t, .85, 5.84, .14, 2.72)*.66
        x += clip('D', 11.26, q, 210, 10600)*gate(t, 0, 4.65, .24, 1.55)*.34
        x += clip('S', 17, t, 240, 16000)*gate(t, .85, 5.93, .014, 2.77)*(.51 + .37*drive)
        x += .55*clip('S', 22, q*.46, 213, 2600)*gate(t, .85, 5, .008, 1.9)
        x += .62*clip('L', 2.52, q, 73, 276)*gate(t, .85, 4.9, .012, 1.4)
        x += shock(t, .85, 3.4) + shock(t, 3.043, 4.8)
        put(x, hit(1.5, .87)*5.7, .85)
        put(x, hit(1.6, .54)*2.65, 3.05)
        x += roar(t, 3)*gate(t, 2.83, 3.61, .21, .56)*1.12
        away = smooth((t - 3.13)/2.23)
        x = x*(1 - .83*away) + .78*away*band(x, 28, 1350)
    elif name == 'afterburner_light':
        x = roar(t, 12)*(.1 + gate(t, .26, 3.3, .24, .19)) + shock(t, .26, 4.7) + shock(t, .423, 3.7)
        x += clip('L', 16.8, t, 83, 11500)*gate(t, .26, 2.2, .03, 1.5)*.62
    elif name == 'jet_spool_up':
        p = (t/6)**1.37
        q = np.cumsum(.72 + .75*p)/S
        x = clip('D', 11.4, q, 90, 14500)*(.36 + .51*p) + roar(t, 8)*(.08 + 1.4*p)
        x += clip('L', 2, t*1.04, 65, 360)*(.24 + .54*p)
    elif name.startswith('boots'):
        i = int(name[-1]) - 1
        a = [.04, .03, .08, .05][i]
        x = shock(t, a, .22)
        put(x, 1.19*hit(.29, [1.34, .98, 1.16, 1.48][i], True), a)
        put(x, .69*hit(.17, 1.67, True), a + [.083, .062, .105, .05][i])
        x += clip('J', 10 + i*8, t*1.35, 890, 11100)*pulse(t, a, .079)*(.51 + .31*drift(t, 140))
        x += clip('N', 2 + i*4, t*.67, 205, 1730)*pulse(t, a, .057, .0008)*.59
        x += clip('R', 26.58 + i*.015, t*1.38, 1220, 10600)*pulse(t, a + .042, .048)*.22
    elif name.startswith('chain'):
        i = int(name[-1]) - 1
        a = [.14, .04, .10][i]
        x = shock(t, a, .097)
        for j in range(6):
            put(x, hit(1.29, [.86, 1.13, .68][i] if j == 0 else rng.uniform(.72, 1.54))*.63**(j*.64), a)
            a += rng.uniform(.024, .104)
    elif name == 'flight_deck_klaxon':
        x = np.zeros_like(t)
        for start, end, off in [(.08, 1.48, 1.1), (1.83, 3.35, 4.88)]:
            v = t[t < end - start]
            z = .73*clip('Q', off, v*.73, 150, 10500)
            # Sample only upper reed harmonics for rasp under the alarm strikes.
            reed = u(horn_partials(v, 154, start))
            z += .77*reed
            put(x, (z + .69*osc(308 - 52*np.exp(-v*22)) + .3*np.sin(T*616*v))*gate(v, 0, end - start, .076, .12), start)
    elif name == 'arresting_trap':
        q = np.cumsum(1.09 - .46*smooth((t - 1.09)/4.3))/S
        x = roar(q, 5)*(.21 + .65*gate(t, 0, 5, .12, 3.8)) + shock(t, .19, 3.2)
        put(x, hit(1.3, .71)*5, .19)
        put(x, hit(1, .95)*2, .27)
        x += clip('S', 12, t*.67, 270, 9200)*gate(t, .19, 3.1, .03, .82)*.53
        x += osc(740 + 285*drift(t, 12))*gate(t, .19, .92, .035, .43)*.46
        wire = osc((270 + 620*smooth((t - .3)/2.3))*(1 + .025*drift(t, 32)))
        x += (wire + .31*(2*wire*wire - 1))*gate(t, .28, 2.98, .16, .41)*.37
        x += clip('D', 11.4, np.cumsum(.48 + .65*smooth(t/2.5))/S, 530, 6800)*gate(t, .3, 3.1, .32, .6)*.44
    elif name in ('jbd_raise', 'elevator_move'):
        j = name == 'jbd_raise'
        a = 4.12 if j else 8.57
        env = gate(t, .21, a, .64, .48)
        x = clip('H', 21, t*.52, 39, 320)*.6 + clip('S', 15, t*.37, 180, 4300)*.47
        x += .38*clip('D', 11.3, t*.47, 280, 1180)
        x += .49*osc((194 if j else 87)*(1 + .034*drift(t, 3))*(.72 + .28*env))
        x = x*env + shock(t, a, 3.5)
        for b in np.arange(.21, a, 1.37 if j else 2.67):
            put(x, hit(.7, .57), b)
        put(x, hit(1.4, .74 if j else .42)*4, a)
    elif name == 'ciws_burst':
        x = .088*clip('D', 12, t*.81, 300, 5500)*gate(t, .03, 2.66, .19, 1.02)
        v = np.arange(count(.06))/S
        for a in np.arange(.22, 1.62, 1/75):
            z = clip('N', rng.uniform(1, 26), v, 100, 13200)*pulse(v, 0, .005, .00018)
            put(x, (z + 2.6*(1 - v/.00063)*np.exp(-v/.00063))*rng.uniform(.76, 1.21), a + rng.uniform(-.00016, .00016))
        x += .22*clip('N', 9, t*.77, 3600, 15200)*gate(t, .22, 1.67, .008, .065)
        put(x, .72*hit(.59, 1.61), 1.661)
        return echo(x, .54, 1.48)
    else:
        raise ValueError(name)
    return echo(x, .11 if name.startswith('boots') else .24)


def seam_curve(x):
    """Changes at every 50 ms using adjacent 200 ms windows, including wrap."""
    hop = count(.05)
    v = x.reshape(-1, hop, x.shape[1])

    def blocks(a):
        return sum(np.roll(a, -i, axis=0) for i in range(4))

    def change(a):
        return abs(a - np.roll(a, 4, axis=0))

    p = blocks(np.mean(v*v, axis=(1, 2)))
    level = change(10*np.log10(p + 1.e-16))
    f = np.mean(abs(np.fft.rfft(v*np.hanning(hop)[None, :, None], axis=1))**2, axis=2)
    bands = blocks(np.add.reduceat(f, [1, 3, 6, 12, 25, 50, 100, 200, 400, 800], axis=1))
    proportion = bands/(bands.sum(1, keepdims=True) + 1e-16)
    spectrum = np.linalg.norm(change(np.sqrt(proportion)), axis=1)/np.sqrt(2)
    width = change(np.sqrt(blocks(np.mean((v[:, :, 0] - v[:, :, -1])**2, axis=1))/(4*p + 1e-16)))
    step = np.max(np.abs(x[::hop] - np.roll(x[hop - 1::hop], 1, axis=0)), axis=1)
    return np.stack((level, spectrum, width, step), axis=1)


def choose_boundary(x):
    # Rotate only. Keep both seam and half-turn within ordinary local variation.
    m = seam_curve(x)
    scaled = m/(np.percentile(m, 90, axis=0) + 1e-10)
    score = np.maximum(scaled, np.roll(scaled, len(m)//2, axis=0)).max(1)
    k = np.argmin(score[:len(m)//2])
    return np.roll(x, -k*count(.05), axis=0)


def align_peak(x):
    """Where necessary, put an intersample crest on the sample grid.

    One common phase shift for both channels, at most half a sample.
    This leaves the transient shape and stereo time differences intact.
    """
    offsets = np.arange(-24, 25)
    phases = np.arange(-8, 9)/16
    weights = np.sinc(offsets[None, :] - phases[:, None])*np.kaiser(49, 9)
    weights /= weights.sum(1, keepdims=True)
    loc, c = np.where(abs(x) > .60*peak(x))
    points = x[(loc[:, None] + offsets)%len(x), c[:, None]]
    detail = abs(np.einsum('ij,kj->ik', points, weights))
    shift = phases[detail.max(0).argmax()]
    if detail.max() > 1.011*peak(x):
        f = np.fft.rfftfreq(len(x))
        x = np.fft.irfft(np.fft.rfft(x, axis=0)*np.exp(1j*T*f*shift)[:, None], len(x), axis=0)
    return x


def finish(x, n, loop):
    if x.ndim == 1:
        x = x[:, None]
    if loop:
        m = len(x) - n
        a = x[:m]
        b = x[n:]
        phase = np.linspace(0, T/4, m)[:, None]
        la, lb = rms(a), rms(b)
        corr = np.mean(a*b)/(la*lb)
        # Normalise both takes, cross at equal power, restore level continuously.
        level = lb*np.cos(phase)**2 + la*np.sin(phase)**2
        x[:m] = (a*np.sin(phase)/la + b*np.cos(phase)/lb)*level/np.sqrt(1 + corr*np.sin(2*phase))
        x = np.roll(x[:n], n//2, axis=0)
        x = choose_boundary(x)
        x -= x.mean(0)
    else:
        t = np.arange(n)/S
        e = gate(t, 0, n/S, .003, min(.17, n/S*.18))[:, None]
        x *= e
        x[-1] = 0
        # Apply the DC correction under the signal, leaving silent pre-roll untouched.
        weights = (x*x).reshape(n//480, 480, -1).mean((1, 2))**.35
        weights = np.interp(t, (np.arange(len(weights)) + .5)*.01, weights)[:, None]*e
        weights[-1] = 0
        x -= weights*(x.sum(0)/weights.sum())
    # A soft shoulder for occasional isolated peaks. Leave normal dynamics intact.
    crest = peak(x)/rms(x)
    if crest > 7:
        knee = .37*peak(x)
        excess = np.maximum(abs(x) - knee, 0)
        x -= np.sign(x)*(excess - knee*np.arcsinh(excess/knee))
        if loop:
            x -= x.mean(0)
        else:
            x -= weights*(x.sum(0)/weights.sum())
    x = align_peak(x)
    if not loop:
        x[:12] *= smooth(np.arange(12)/11)[:, None]
        x[-12:] *= smooth(np.arange(11, -1, -1)/11)[:, None]
        x -= weights*(x.sum(0)/weights.sum())
    return x*(.86/peak(x))


def premix(name, d, muted=False):
    global rng, used, mute_sources
    mute_sources = muted
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(('carrier-76' + name).encode()).digest()[:8], 'little'))
    used = set()
    n = count(d) + (count(1.5) if name.endswith('_loop') else 0)
    return make(name, np.arange(n)/S)


def source_share(full, synthetic):
    def power(x):
        return np.mean([rms(band(y, 150, 6000))**2 for y in x.reshape(len(x), -1).T])
    recorded = power(full - synthetic)
    return 100*recorded/(recorded + power(synthetic))


def render(name, c, d):
    full = premix(name, d)
    keys = sorted(used)
    share = source_share(full, premix(name, d, True))
    n = count(d)
    x = finish(full, n, name.endswith('_loop'))
    assert x.shape == (n, c) and np.isfinite(x).all()
    z = np.rint(x*8388608).astype('<i4').view('u1').reshape(-1, 4)[:, :3].tobytes()
    with wave.open(str(OUT/(name + '.wav')), 'wb') as w:
        w.setparams((c, 3, S, 0, 'NONE', 'not compressed'))
        w.writeframes(z)
    print(f'{name:24s}  crest {20*np.log10(peak(x)/rms(x)):4.1f} dB  '
          f'peak at {np.argmax(abs(x))//c/S:.4f} s  source-dependent {share:.1f}%', flush=True)
    return keys, share


# Delivery checks operate on decoded PCM, including final 24-bit rounding.


def read_master(name, channels, duration):
    with wave.open(str(OUT / (name + '.wav'))) as w:
        assert w.getparams()[:4] == (channels, 3, S, count(duration))
        assert w.getcomptype() == 'NONE'
        b = np.frombuffer(w.readframes(w.getnframes()), 'u1').reshape(-1, 3).astype('i4')
    z = ((b[:, 2] << 24) | (b[:, 1] << 16) | (b[:, 0] << 8)) / 2**31
    x = z.reshape(-1, channels)
    assert .84 <= peak(x) <= .88
    assert peak(x.mean(0)) < 1e-7
    if not name.endswith('_loop'):
        assert not np.any(x[[0, -1]])
    return x


def octave_db(x):
    # Hann-weighted power, 250 ms frames, 50% overlap. Sum channels incoherently.
    n = count(.25)
    frames = np.lib.stride_tricks.sliding_window_view(x, n, axis=0)[::n//2]
    p = np.mean(abs(np.fft.rfft(frames * np.hanning(n)))**2, axis=(0, 1))
    edges = np.round(1000 * 2.**(np.arange(-5, 6) - .5) * n / S).astype(int)
    return [10*np.log10(1e-18 + p[a:b].sum()/p.sum()) for a, b in zip(edges, edges[1:])]


def loudest(x):
    n = count(.05)
    energy = np.cumsum(np.r_[0, (x*x).mean(1)])
    return (np.argmax(energy[n:] - energy[:-n]) + n/2) / S


def tone_frequency(x, frequency, start, end):
    y = x[count(start):count(end), 0]
    t = np.arange(len(y)) / S
    n = count(.2)
    a = (y * np.exp(-1j*T*frequency*t)).reshape(-1, n)
    angles = np.unwrap(np.angle((a*np.hanning(n)).sum(1)))
    return frequency + np.polyfit(t[::n], angles, 1)[0]/T


def credits(sources):
    metadata = rec.parent / 'sfx_packs.json'
    if not metadata.is_file():
        print('No adjacent sfx_packs.json. Keeping existing credits.')
        return
    packs = {p['id']: p for p in json.loads(metadata.read_text(encoding='utf-8'))['packs']}
    lines = ['# Sound recording credits', '']
    extra = {'L':'DVIDS 1001546', 'F':'DVIDS 1023753', 'H':'DVIDS 1028586',
             'J':'Freesound 48412', 'M':'PDSounds 163'}
    for key in ids:
        if not any(key in keys for keys in sources.values()):
            continue
        p = packs[ids[key] + '_01']
        author = p['author']
        if key in extra:
            author += ', ' + extra[key]
        title = p['name']
        licence = p['licence'].replace('CC-BY-', 'CC BY ').replace('CC0-', 'CC0 ')
        lines.append(f"- [{title}](<{p['page_url']}>) — {author}. "
                     f"[{licence}](<{p['licence_url']}>), via Wikimedia Commons. "
                     "Audio edited, layered and processed.")
    (ROOT / 'CREDITS.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


def report(sources,shares):
    lines = ['# Carrier sound effects', '',
        'Output measurements use the delivered 48 kHz, 24-bit PCM files. Frames count samples per channel. '
        'Peak is absolute sample amplitude. RMS is full-file dBFS across all channels. '
        'Loudest gives the centre of the loudest sliding 50 ms window, followed by the time of the highest sample.',
        '',
        'Octave values are dB relative to total power, ordered from 31.5 Hz through 16 kHz '
        '(31.5, 63, 125, 250, 500, 1k, 2k, 4k, 8k, 16k). '
        'The seam columns show the larger change across the wrap and the wrap after a half-length rotation. '
        'Each value is followed by the 95th percentile of changes elsewhere. The join uses a level-matched 1.5 s equal-power crossfade. '
        'The tests compare adjacent 200 ms windows every 50 ms. '
        'Colour is the Hellinger distance between normalised band powers, from 0 to 1. '
        'Width compares the ratio of side RMS to total RMS in the two windows. '
        'Step is the largest absolute single-sample jump across channels. Source names omit `_01.wav`.',
        '',
        'Source % estimates the recording-dependent share in the 150 Hz–6 kHz band. '
        'The same seeded mix runs twice, once with all recordings replaced by zeros. '
        'The estimate divides the power of the difference by that power plus the muted mix power. '
        'It includes processing driven by the recordings, ignores cross terms and is measured before final gain and loop editing. '
        'It cannot tell whether a recording depicts the intended object.',
        '',
        '| Effect | Seconds | Frames | Ch | Peak | RMS | Crest dB | Loudest / peak s | Octaves dB | Level Δ dB / p95 | Colour Δ / p95 | Width Δ / p95 | Step / p95 | Source % | Recordings |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|']
    max_dc = 0
    for name, channels, duration in sorted(SPECS):
        x = read_master(name, channels, duration)
        max_dc = max(max_dc, peak(x.mean(0)))
        pk = peak(x)
        crest = 20*np.log10(pk/rms(x))
        assert crest >= (9 if name.endswith('_loop') else 12), name
        moment = np.argmax(abs(x))//channels/S
        octaves = ' '.join(f'{v:.0f}' for v in octave_db(x))
        seams = ['—']*4
        if name.endswith('_loop'):
            curve = seam_curve(x)
            h = len(curve)//2
            both = np.maximum(curve[0], curve[h])
            rest = np.percentile(np.delete(curve, [0, h], axis=0), 95, axis=0)
            assert np.all(both <= rest + 1e-6), (name, both, rest)
            seams = [f'{v:.3f} / {q:.3f}' for v, q in zip(both, rest)]
            if channels == 1:
                seams[2] = '—'
        keys = ', '.join(ids[k] for k in sources[name])
        lines.append(f'| `{name}` | {len(x)/S:.3f} | {len(x)} | {channels} | {pk:.4f} | '
                     f'{20*np.log10(rms(x)):.2f} | {crest:.2f} | {loudest(x):.4f} / {moment:.4f} | '
                     f'{octaves} | ' + ' | '.join(seams) + f' | {shares[name]:.1f} | {keys} |')
        if name == 'ship_horn':
            fundamental = tone_frequency(x, 75.1, 1, 4)
            assert abs(fundamental - 75.1) < .001
        if name == 'afterburner_loop':
            skew = np.mean((x/rms(x))**3)
            assert skew > 0
        if name == 'helicopter_loop':
            rotor_hz = tone_frequency(x, 34, 0, 12)/2
        if name == 'jet_flyby_low':
            pan = [20*np.log10(rms(v[:,1])/rms(v[:,0])) for v in
                   (x[count(3.1):count(3.6)], x[count(4):count(4.5)])]
            assert pan[0] < 0 < pan[1]
    lines += ['', '## Checks and limits', '',
        f'The horn uses a fixed 75.1 Hz oscillator. A phase fit from 1 to 4 s gives {fundamental:.4f} Hz. '
        f'The measured second rotor harmonic implies {rotor_hz:.3f} blade passes per second. '
        'The phase correction targets 204 blade passes in 12 s. '
        f'Afterburner loop skewness is {skew:+.3f}. '
        f'The low flyby moves from {pan[0]:+.1f} dB to {pan[1]:+.1f} dB right relative to left '
        '(3.1–3.6 s and 4.0–4.5 s). '
        f'The largest channel mean is {max_dc:.2g} full scale. Every one-shot starts and ends at zero.',
        '',
        'The model puts the nearest fighter overhead at 3.70 s and the formation leader at 7.19 s. '
        'Exhaust radiation, the other aircraft and sea reflections can move the energy peak away from closest approach. '
        'The two klaxon blasts occupy 0.08–1.48 and 1.83–3.35 s. The supplied reference measured as continuous across that interval. '
        'The CIWS pressure train starts at 0.22 s, after a quieter mechanical lead-in.',
        '',
        '**Nobody has listened to these files.** Waveforms, spectrograms and numerical tests cannot rule out every camera artefact, voice, bird or noticeable loop, '
        'or establish the mix balance against the film. The effects share the requested peak range but differ in perceived loudness.',
        '',
        'Nimitz has baked-in saturation. The horn source overloads, so both horns use tracked overtones from the recording. The long blast has a new fundamental. '
        'The turbine, steam, water and Black Hawk beds come from recordings. Low-frequency weight, exhaust pressure fronts and echoes are designed. '
        'The tractor, turboprop, hydraulics, boots, flag, cable and CIWS are approximations assembled from other recordings and synthesis. '
        'The bow and wake use open-water layers and filtered near-shore recordings. No isolated carrier wake or four-propeller recording was supplied.',
        '',
        '## Source selections', '',
        'Seconds refer to the supplied recordings. These are selection notes, including candidate material and exclusions. '
        'The table lists the takes in each render. The build script contains the exact offsets and playback curves.',
        '',
        '- **Aircraft.** Nimitz 1–26 s supplies exhaust. Lincoln 1.7–11.8 s supplies engine body and 15.8–20.8 s covers the launch. '
        'The F-16 takeoffs near 6, 16 and 24 s add real moving exhaust. Stennis 11.1–20.3 and 26.3–37.2 s supply turbines. '
        'Washington was excluded for overload and abrupt changes. The main Black Hawk bed starts at 16.25 s and stays clear of the dropout near 39 s.',
        '- **Air and sea.** Wind 46–109 s provides gusts with narrow whistles reduced. Steam uses separate sections between 3 and 51 s. '
        'Waves 11–62 and 165–236 s supply independent sides. Fjord 3–85 s provides foam. Rocks 26–77 s is mostly low-passed for water weight.',
        '- **Transients and signals.** The drop near 0.07, 0.39 and 0.74 s provides thuds. Telegraph strikes around 1.17, 2.95, 12.8, 17.6 and 20.36 s provide steel. '
        'Alarm 1.1–2.2 and 4.88–6 s supplies the warning attacks. Horn 20.25–25.05 s supplies the long blast. Thunder from 1.03–13.4 s supplies rolling returns.',
        '',
        '## Rebuild', '',
        'Turn the recordings into .wav files (48 kHz, stereo, 16 bit) in one folder, then run `python build_fx.py FOLDER` with NumPy installed. '
        'Keep the supplied `sfx_packs.json` next to the recording directory to refresh the credits. '
        'The render runs serially with a fixed seed per filename.']
    (ROOT/'report.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


def main():
    global rec
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path, help='Directory containing the 48 kHz stereo source WAVs')
    args = parser.parse_args()
    rec = args.recordings.resolve()
    missing = [path(k).name for k in ids if not path(k).is_file()]
    if missing:
        parser.error('Missing recordings ' + ', '.join(missing))
    OUT.mkdir(exist_ok=True)
    sources, shares = {}, {}
    for spec in SPECS:
        sources[spec[0]], shares[spec[0]] = render(*spec)
    credits(sources)
    report(sources, shares)
    print(f'Checked {len(sources)} 24-bit masters in {OUT}')


if __name__ == '__main__':
    main()
