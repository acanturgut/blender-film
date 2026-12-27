"""Picked Squier Jazz Bass. One player, with a parallel dUg preamp return."""
import random
from functools import lru_cache

import numpy as np

from dsp import SR, B, F, eq, read, rms, tune, fade

# These are concert pitches. The field recordings label low E "e2".
KEY = {'m': 28, 'E': 28, 'F#': 30, 'G': 31, 'A': 33, 'Bb': 34,
       'B': 35, 'C': 36, 'D': 38, 'e': 40, 'g': 43}
SOURCE = {28: 'e2', 30: 'gb2', 33: 'a2', 36: 'c3', 39: 'eb3', 42: 'gb3'}
MODEL = 'Tech21 dUg DP3X'


def _part(plan):
    """Track the riff, drive under long strums and leave air for snare answers."""
    notes = sorted(q for q in plan['notes'] if q[0] >= 8)
    bars = plan['bars']
    for j, (beat, pitch, dur, accent) in enumerate(notes):
        if beat == plan['final']:
            yield beat, 'E', (plan['n'] - beat*B)/B, 1.14, 'final'
            break
        section = bars[int(beat//4)]
        nextbeat = notes[j+1][0]
        for stop, restart in plan['stops']:
            if beat < stop <= nextbeat:
                nextbeat = stop
        span = nextbeat-beat
        bar = int(beat//4)
        ringing = section in ('chorus', 'last', 'solo')
        # A clipped two-note turn into the next downbeat, in pentatonic
        # shapes that can be grabbed in one position. No runs over the cut.
        answer = None
        if (nextbeat % 4 == 0 and span >= 1.5 and
                nextbeat < plan['final'] and bars[bar+1] != 'hits'):
            if section == 'break':
                answer = [('D','B'), ('e','G'), ('Bb','A'), ('B','D')][bar%4]
            elif section == 'verse2' and bar%2:
                answer = ('D','B') if bar%4 == 1 else ('A','G')
            elif ringing and (bar%4 == 2 or bars[bar+1] != section):
                answer = ('D','B') if bar%2 else ('G','A')
            elif section == 'verse' and bars[bar+1] == 'pre':
                answer = ('G','Bb')
            elif section == 'verse' and pitch=='A' and bar%4==0:
                answer = ('A','G')
        length = span-1 if answer else span
        if ringing and length >= 1 and dur >= .9:
            # Keep the first accented strike long enough to hear the bottom.
            off = 0.
            while off < length-.05 and off < dur-.1:
                step = 1. if off == 0 and length >= 1.5 and bar%3 != 1 else .5
                force = accent if not off else (.90 if off%1 == 0 else .78)
                yield beat+off, pitch, min(step, length-off, dur-off)*.94, force, section
                off += step
        else:
            gate = max(.38, dur) if pitch == 'm' else dur
            yield beat, pitch, min(length, gate), accent, section
        if answer:
            for i, note in enumerate(answer):
                yield nextbeat-1+.5*i, note, .44, .91-.09*i, section


def _correct(x, key):
    # The pitch of the low string settles as it rings. Follow the moving
    # partials instead of applying one tuning offset across an entire take.
    half = 5760
    centers = np.arange(half, len(x)-half+1, 3840)
    offsets = [tune(x[c-half:c+half], key) for c in centers]
    samples = np.arange(len(x))
    cents = np.interp(samples, centers, offsets)
    time = np.cumsum(np.exp2(cents/1200))
    return np.interp(samples, time-time[0], x, right=0).astype(F)


def render(root, plan, used, amp):
    folder = root/'song/dl/growly/x/Growlybass'
    rng = random.Random(9017 + int(plan['film']))
    dry = np.zeros(plan['n'], F)
    output = []
    rounds = {}

    def pick(label, n):
        # Shuffle without immediate repetitions across hands of takes.
        key = (label, n)
        previous, bag = rounds.setdefault(key, (0, []))
        if not bag:
            bag.extend(range(1, n+1))
            rng.shuffle(bag)
            if previous == bag[-1]:
                bag.reverse()
        rr = bag.pop()
        rounds[key] = (rr, bag)
        return rr

    @lru_cache(None)
    def get(key, layer, rr):
        name = SOURCE[key]
        sub = {'rel': 'release', 'staccato': 'staccato'}.get(layer, 'sustain')
        path = folder/sub/f'{name}_{layer}_rr{rr}.wav'
        used.add(str(path.relative_to(root)))
        if layer == 'f':
            seconds = (plan['n']-plan['final']*B)/SR+.3 if key == 28 else 2.8
            x = read(path, duration=max(seconds, 2.8))
        else:
            x = read(path, duration=1.4)
        if sub == 'sustain':
            x = _correct(x, key)
        elif sub == 'staccato':
            offset = tune(x[:8100], key)
            x = np.interp(np.arange(len(x))*2**(offset/1200),
                          np.arange(len(x)), x, right=0).astype(F)
        if sub == 'release':
            return x
        x = eq(x, 'hp', 28)
        x = eq(x, 'peak', 75, .74, 7.)
        x = eq(x, 'peak', 194, 1.15, -2.6)
        x = eq(x, 'lp', 4700)
        x *= F(.121/rms(x[:8250]))
        return x

    notes = list(_part(plan))
    for i, (beat, pitch, duration, level, section) in enumerate(notes):
        key = KEY[pitch]
        center = min(SOURCE, key=lambda a: abs(a-key))
        ratio = 2**((key-center)/12)
        final = section == 'final'
        timing = rng.uniform(.25, 1.8) if beat in plan['sync'] or final else rng.uniform(-3., 6.6)
        start = round(beat*B + timing*SR/1000)
        nextbeat = notes[i+1][0] if not final else plan['n']/B
        end = min(start+round(duration*B), round(nextbeat*B)-205)
        for stop, restart in plan['stops']:
            if beat < stop <= nextbeat:
                end = min(end, round(stop*B)-120)
        if final:
            end = plan['n']
        n = end-start
        if n <= 0:
            raise ValueError(f'Overlapping bass attacks at {beat}')
        if duration < .47 and section in ('verse', 'verse2', 'break') and rng.random() < .28:
            layer = 'staccato'
        elif duration < 1 and rng.random() < (.36 if level >= .97 else .13):
            layer = 'ff'
        else:
            layer = 'f'
        rr = pick((center, layer), 5 if layer == 'staccato' else 4)
        source = get(center, layer, rr)
        take_length = min(n, int(len(source)/ratio))
        x = np.interp(np.arange(take_length)*ratio, np.arange(len(source)), source).astype(F)
        # Measure the corrected held region before the left hand stops it.
        held = tune(x[4000:min(n-1200, 46500)], key) if n >= 18000 else None
        weight = (.48 + .52*level)*rng.uniform(.93, 1.04)
        if section == 'break':
            weight *= 1.11
        if section == 'verse':
            weight *= .94
        release_time = round(.65*SR) if final else round(rng.uniform(.016,.039)*SR)
        fade(x, 26, min(take_length//3, release_time))
        dry[start:start+take_length] += F(weight)*x
        if (not final and nextbeat*B-end > .105*SR and rng.random() < .57
                and not any(beat < stop <= nextbeat for stop, _ in plan['stops'])):
            tail = get(center, 'rel', pick((center,'rel'), 5))
            where = end-370
            length = min(len(tail), round(nextbeat*B)-where-400)
            release = fade(tail[:length].copy(), 85, 610)
            dry[where:where+length] += F(.32)*release
        event = dict(beat=beat, pitch=('E' if pitch=='m' else pitch), midi=key,
                     timing_ms=round((start-beat*B)/48,3), duration=round(n/B,4),
                     take=f'{SOURCE[center]}_{layer}_rr{rr}')
        if held is not None:
            event['tuned_cents'] = round(float(held),2)
        output.append(event)

    # Keep the DI in charge below 300 Hz. The narrow parallel return adds
    # the preamp's pick rasp without washing out the space between strokes.
    get.cache_clear()
    np.tanh(dry*F(1.95), out=dry)
    dry *= F(.51)
    driven = amp.play(dry, MODEL, .88)
    driven = eq(eq(driven, 'hp', 330), 'lp', 3600)
    driven = eq(driven, 'peak', 1550, .8, 1.7)
    start = B*8
    driven[:start] = 0
    dry += driven*F(.285*rms(dry[start:])/max(1e-8,rms(driven[start:])))
    del driven
    for stop, restart in plan['stops']:
        where = round(stop*B)
        fade(dry[where-470:where], 0, 470)
        dry[where:round(restart*B)] = 0
    fade(dry, 0, min(round(SR*.82), (len(dry)-int(plan['final']*B))//2))
    dry *= F(min(.10/rms(dry[start:]), .765/max(abs(dry.max()),abs(dry.min()))))
    return dry, output
