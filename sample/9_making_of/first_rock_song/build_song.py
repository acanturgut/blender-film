#!/usr/bin/python3
"""Build Shear Pin from the kept recordings, using only the supplied libraries.
    /usr/bin/python3 build_song.py ../../work/song_sources
Optional --film-only stops after checking the film. The default build creates
both masters, five stems, the alternate guitar split, score and session notes.
"""
import os
os.environ['VECLIB_MAXIMUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
import sys
sys.dont_write_bytecode=True
import argparse, datetime, re, json, subprocess, tempfile, wave, gc
from pathlib import Path
import numpy as np
import amp, chart, dsp, guitars, bass, drums
from dsp import SR,B,F,rms,db,eq,write

OUT=Path(__file__).resolve().parent
FF='ffmpeg'
PARTS=('drums','bass','guitars','lead','fx')
def log(text):
    stamp=datetime.datetime.now().astimezone().strftime('%H:%M:%S %Z')
    with (OUT/'progress.md').open('a') as f: f.write(f'- {stamp} {text}\n')
    print(stamp,text,flush=True)

def meter(path):
    txt=subprocess.run([FF,'-hide_banner','-nostdin','-threads','1','-filter_threads','1',
            '-i',str(path),'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],
            capture_output=True,check=True,text=True).stderr.split('Summary:')[-1]
    return {key:float(re.search(tag+r':\s+([-\d.]+)',txt)[1])
            for key,tag in [('LUFS','I'),('dBTP','Peak'),('LRA','LRA')]}

def master(pre,path):
    # Small voicing moves before the linked peak stage. Calibrate on the
    # actual 24-bit file and rerender from the unmodified sum if necessary.
    for i in [0,1]:
        y=eq(pre[:,i],'hp',27)
        y=eq(y,'peak',282,.77,-.72)
        y=eq(y,'peak',3640,1.15,-.82)
        y=eq(y,'peak',8550,.73,1.15)
        pre[:,i]=y
    gain=2.96
    ceiling=.842
    for attempt in range(6):
        y=np.ascontiguousarray(pre*F(gain))
        # Smooth the highest transients only. No detector on another track.
        for i in range(0,len(y),SR*5):
            z=y[i:i+SR*5]
            a=np.abs(z)
            sel=a>.54
            z[sel]=np.sign(z[sel])*(.54+.485*np.tanh((a[sel]-.54)/.485))
        dsp.lib.limit(y.ctypes.data,len(y),ceiling)
        y[-1200:]*=np.cos(np.linspace(0,np.pi/2,1200))[:,None]**2
        write(path,y)
        del y
        reading=meter(path)
        if abs(reading['LUFS']+10)<=.21 and reading['dBTP']<=-1.1: break
        if reading['dBTP']> -1.1:
            ceiling*=10**((-1.26-reading['dBTP'])/20)
        gain*=10**((-10-reading['LUFS'])/17.2)
    assert reading['dBTP']<=-1 and abs(reading['LUFS']+10)<.5,reading
    reading.update(input_gain_db=round(db(gain),4),sample_ceiling=round(ceiling,5))
    return reading

def recognise(root,files):
    scores={}
    for seconds,name in [('2.0','judge'),('1.0','hear')]:
        paths=files if name=='judge' else [f for f in files if f.parent==OUT]
        tool=root/'hear'/name
        result=subprocess.run([str(tool),seconds]+list(map(str,paths)),check=True,capture_output=True,text=True)
        print(result.stdout,flush=True)
        assert 'ERROR' not in result.stdout
        if name=='judge':
            for p in paths:
                part=result.stdout.split(p.name+' (mean/highest)')[1].split(' (mean/highest)')[0]
                scores[p.stem]={k:[float(m),float(h)] for k,m,h in
                            re.findall(r'([a-z_]+) ([\d.]+)/([\d.]+)',part)}
        else:
            for path in paths:
                line=next(l for l in result.stdout.splitlines() if path.name in l)
                scores[path.stem]['hear_1s']=line.split('|',1)[1].strip()
    return scores

VOICE=['singing','choir_singing','whispering','speech','humming','breathing']
def passed(scores):
    problems=[]
    for stem,q in scores.items():
        def check(k,bound,idx=0,low=False):
            val=q[k][idx]
            if (val<bound if low else val>bound): problems.append(f'{stem} {k} {val}')
        if stem in ['film_guitars','film_lead']:
            check('electric_guitar',.60,low=True)
            check('keyboard_musical',.25)
            check('synthesizer',.25)
            check('piano',.15)
        if stem=='film_drums':
            check('drum_kit',.70,low=True)
            check('drum',.70,low=True)
        if stem in ('film_cut','song_full'):
            for k in VOICE: check(k,.15,1)
            for k in ('synthesizer','keyboard_musical'): check(k,.20)
            for k,v in re.findall(r'([a-z_]+) ([\d.]+) at',q['hear_1s']):
                if k in VOICE and float(v)>.15: problems.append(f'{stem} {k} 1s {v}')
    return problems

def inspect_file(path,plan):
    # Compare complete stereo PCM measures, ignoring the release after the hit.
    blocks=set()
    with wave.open(str(path),'rb') as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels(),f.getnframes())==(SR,3,2,plan['n'])
        for i in range(len(plan['bars'])):
            bar=f.readframes(4*B)
            assert bar not in blocks, (path,i)
            blocks.add(bar)
        tail=f.readframes(plan['n'])
        assert not any(tail[-600:]),path

def notation(plan,perf):
    # Keep both the readable bar chart and sample-accurate drum/guitar detail.
    events={k:v for k,v in perf.items()}
    offsets=[abs(q['timing_ms']) for part in ('guitars','bass','drums','spotlight')
             for q in perf[part] if q['beat'] in plan['sync'] and not q.get('piece','').endswith('CHK')]
    pitches=[abs(q['tuned_cents']) for part in ('bass','spotlight','fx')
             for q in perf[part] if 'tuned_cents' in q]
    pitches+=[abs(r['tuned_cents']) for q in perf['guitars'] for r in q['strings'] if 'tuned_cents' in r]
    stats=dict(max_sync_offset_ms=max(offsets),held_centers_checked=len(pitches),
            max_abs_cents=max(pitches),unique_mix_bars=len(plan['bars']))
    assert max(offsets)<=5 and max(pitches)<=5,stats
    chartlines=[dict(bar=i+1,beat=i*4,section=s,grid=grid)
            for i,(s,grid) in enumerate(zip(plan['bars'],plan['grids']))]
    return dict(seconds=plan['n']/SR,frames=plan['n'],sections=plan['sections'],
            chords=chartlines,stops=plan['stops'],sync_beats=sorted(plan['sync']),
            final_hit={'beat':plan['final'],'chord':'E5'},checks=stats,performance=events)

def game_faders(plan,parts,voice):
    # Leave space for the high strings in the longer mix. Bring up the
    # second verse's rhythm guitar to answer the first verse's palm mutes.
    kit=parts['drums']
    for channel in (0,1):
        kit[:,channel]=eq(kit[:,channel],'peak',5600,.75,-2.5)
    kit*=.975
    parts['bass']*=.92
    parts['guitars']*=1.21
    parts['lead']*=1.21
    voice*=.72
    verse=next(s for s in plan['sections'] if s['name']=='verse2')
    a=verse['beat']*B
    b=a+verse['bars']*4*B
    shape=dsp.fade(np.ones(b-a,F),2400,2400)[:,None]
    for key,trim in [('drums',-.06),('bass',.10),('guitars',.18),('lead',.18)]:
        parts[key][a:b]*=1+trim*shape
    voice[a:b]*=1-.14*shape
    parts['lead']+=voice

def render(root,film,used):
    plan=chart.arrange(film)
    title='Film' if film else 'Game'
    perf={}
    parts={}
    parts['drums'],perf['drums']=drums.render(root,plan,used)
    for channel in (0,1):
        x=parts['drums'][:,channel]
        x[:]=eq(eq(x,'peak',196,.74,1.8),'peak',3650,.9,-1.7)
    for stop,restart in plan['stops']:
        parts['drums'][stop*B:round((restart-.5)*B)]=0
    log(f"{title} kit rendered from the matched mics, {len(perf['drums'])} strokes.")
    low,perf['bass']=bass.render(root,plan,used,amp)
    parts['bass']=np.repeat((low*.84)[:,None],2,axis=1)
    del low
    log(f"{title} bass printed with DI and parallel dUg grit.")
    sources=guitars.Takes(root,used)
    lanes=[]; perf['guitars']=[]
    for i in range(4):
        x,events=guitars.rhythm(plan,sources,amp,i)
        lanes.append(x)
        perf['guitars'].extend(events)
        log(f"{title} guitar pass {i+1} re-amped through {guitars.AMPS[i][0]}.")
    voice,perf['spotlight']=guitars.lead(plan,sources,amp)
    parts['fx'],perf['fx']=guitars.noises(plan,sources,amp)
    parts['guitars'],parts['lead']=guitars.pan_tracks(plan,lanes,voice)
    if not film:
        game_faders(plan,parts,voice)
    # Keep premaster peaks safe even when the editor sums in fixed point.
    for arr in parts.values():
        arr*=F(.5)
        if film:
            np.rint(arr*F(8388608),out=arr)
            arr/=F(8388608)
    if film:
        folder=OUT/'alternate'
        folder.mkdir(exist_ok=True)
        spotlight=np.rint(voice*F(guitars.SPOTLIGHT_GAIN*.5*8388608))/F(8388608)
        write(folder/'film_spotlight.wav',spotlight)
        write(folder/'film_all_rhythm.wav',parts['guitars']+parts['lead']-spotlight)
        del spotlight
    del lanes,x,sources,voice
    log(f"{title} lead, natural harmonic and amp floor mixed. Verified the foreground guitar gates." if film
        else f"{title} solo, chorus answers and harmonic stops mixed.")
    result=notation(plan,perf)
    pre=np.zeros((plan['n'],2),F)
    files=[]
    for key in PARTS:
        arr=parts.pop(key)
        if film:
            if key!='fx':
                assert not np.any(arr[73*B:round(75.5*B)]),key
            path=OUT/'stems'/('film_'+key+'.wav')
            # Store first and sum at the printed resolution.
            write(path,arr)
            files.append(path)
        pre+=arr
        del arr
    result['premaster_sample_peak_dbfs']=round(db(np.max(np.abs(pre))),2)
    if film:
        assert result['premaster_sample_peak_dbfs'] < -1
        log('Five stereo film buses printed at 24 bits. Checked headroom and silence through the choke to the first pickup.')
    name='film_cut' if film else 'song_full'
    path=OUT/(name+'.wav')
    result['mix']=master(pre,path)
    del pre
    inspect_file(path,plan)
    log(f"{title} master verified at {result['mix']['LUFS']} LUFS, {result['mix']['dBTP']} dBTP. Checked format, unique bars and tail.")
    scores=recognise(root,files+[path])
    result['recognition']=scores
    issues=passed(scores)
    log(f"{title} recogniser checks completed. "+('Review '+', '.join(issues) if issues else 'All specified thresholds passed.'))
    return result

def score():
    return dict(title=chart.TITLE,bpm=160,metre='4/4',key='E blues, standard tuning',beat_samples=B,
             sample_rate=SR,grid='Eight straight eighths per bar. m = muted E2, pitch = power chord, - = hold, . = rest. Beats count from zero.',
             riff=chart.RIFF,hook=[dict(beat=b,note=note,duration=d) for (b,_,d),note in zip(chart.SHOUT,chart.HOOK)],
             radio_seconds=chart.CALLS,film_spotlight_windows_seconds=[[b*.375,cut] for b,part,cut in chart.phrases(chart.arrange(True))],
             amps=guitars.AMPS,lead_amp={'film':guitars.SOLO,'game':guitars.GAME_SOLO},bass_preamp=bass.MODEL)

def save(result,used):
    (OUT/'score.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=float)+'\n')
    (OUT/'used_samples.txt').write_text(''.join(f'{p}\n' for p in sorted(used)))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('samples',type=Path)
    parser.add_argument('--film-only',action='store_true')
    args=parser.parse_args()
    root=args.samples.resolve()
    used=set()
    (OUT/'stems').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='shear-pin-') as tmp:
        dsp.init(tmp)
        amp.setup(root,tmp,used)
        result=score()
        result['film']=render(root,True,used)
        save(result,used)
        if not args.film_only:
            gc.collect()
            result['game']=render(root,False,used)
            save(result,used)
            from notes import write_notes
            write_notes(OUT,result,used)
            log('Wrote the score, source manifest, credits and measured session report.')
        issues=[q for key in ('film','game') if key in result for q in passed(result[key]['recognition'])]
        if issues: raise SystemExit('Review: '+', '.join(issues))
if __name__=='__main__': main()
