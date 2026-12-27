"""Naked Drums. Read the actual mic group assignments from the kit's SFZ files."""
import tempfile
import subprocess
import random
import re
from collections import defaultdict
import numpy as np

RATE, BEAT = 48000, 18000
# Batch identical rates/channel layouts through a single FLAC decoder. Read
# native frame counts from STREAMINFO. Resample after mixing the matched mics.
def _decode(paths):
    by_channel = defaultdict(list)
    for path in paths:
        with path.open('rb') as f:
            b = f.read(26)
        assert b[:4]==b'fLaC'
        v = int.from_bytes(b[18:], 'big')
        assert v >> 44 == 44100
        by_channel[1+((v>>41)&7)].append((path,v%2**36))
    for nch, files in by_channel.items():
        with tempfile.NamedTemporaryFile('w',suffix='.ffconcat') as listing:
            for p,n in files:
                listing.write("file '" + str(p.resolve()).replace("'", "'\\''") + "'\n")
            listing.flush()
            args = ['ffmpeg','-nostdin','-v','error','-threads','1',
                    '-f','concat','-safe','0','-i',listing.name,'-threads','1','-f','f32le','-']
            with subprocess.Popen(args,stdout=subprocess.PIPE) as proc:
                for p,n in files:
                    b = proc.stdout.read(n*nch*4)
                    assert len(b)==n*nch*4, p
                    yield p,np.frombuffer(b,dtype='<f4').reshape(n,nch)
                assert not proc.stdout.read() and proc.wait()==0

def _paths(folder):
    takes = 'one two three four five six seven eight nine ten'.split()
    groups = {}
    for path in sorted((folder/'Data/group').glob('*.txt')):
        mic = path.stem.split('_')[-1]
        for group in path.read_text().split('<group>')[1:]:
            tag = re.search(r'key=\$KEY_(\w+)',group)
            table = re.search(r'/file/(\w+)\.txt',group)
            if not tag or not table:
                continue
            key = tag[1].replace('_EDG','_CHK') if 'group_label=$choke' in group else tag[1]
            data = (folder/'Data/file'/(table[1]+'.txt')).read_text()
            codes = re.findall(r'\$CODE_\d+\s+(\w+)',data)
            assert len(codes) in (10,20,30,50), path
            attrs = dict(re.findall(r'#define \$(\w+)\s+(\S+)',data))
            for i, code in enumerate(codes):
                rr, layer = divmod(i,len(codes)//10)
                name = f"{attrs['MIC']}_{attrs['ART']}_{attrs['VEL'+str(layer+1)]}_{takes[rr]}-{code}.flac"
                groups.setdefault((key,layer+1,rr),{})[mic] = folder/'Samples'/name
    return groups

# A fill takes the right hand off the timekeeping cymbal. Each character
# occupies a sixteenth, read from the right edge of the measure.
def _performance(plan):
    rng = random.Random(160328)
    bars = plan['bars']
    film = plan['film']
    end = plan['final']
    starts = {s for s,e in plan['stops']}
    returns = {e for s,e in plan['stops']}
    notes = defaultdict(list)
    for t,p,d,v in plan['notes']:
        notes[int(t//4)].append((t,p,d,v))
    fills = {}
    crashes = set(returns) | {8,12,16,end}
    if film:
        crashes.update([23,28,35,40,46,52,58,60,64,70,84,86,92,100,104])
        fills.update({16:'1.22S.45',28:'S.35',40:'s.2.S.44',52:'S1.4',60:'1.34S55.',72:'2.4.S55s',84:'2.23S.5s',92:'S.15',100:'1.3.S4.5',104:'S355'})
    else:
        routes = ['1.22S.45','S.35','S1.4','s.2.S.44','1.34S55.','S.15','1.3.S4.5',
                  'S355','11.2S.4.','S.54','S25.','3..5S.21','Ss.5','2.3.S.54',
                  'S2.1','11.4S5.4','S1.5','4.5.S.15','S2s3','2..3S.54','S.14',
                  '1.23S4.5','S..4','55.2S.4.','S.24','3.14S5..','S.1s','22.5S.4s',
                  'S2.4','3.55S4..','S4.1','2.51S5.5','S.2s','2.54S..5','S1.2','2.4.S55s']
        # A few section boundaries are deliberately dry.
        count = 0
        for i,k in enumerate(bars):
            a = i*4
            if i==0 or bars[i-1]!=k:
                count = 0
                if k not in ('intro','verse','verse2'):
                    crashes.add(a)
            if k in ('intro','hits'):
                continue
            count += 1
            q = a+4
            if q in returns:
                continue
            change = i==len(bars)-1 or bars[i+1]!=k
            if change or count%4==0 or q+1 in starts:
                if routes:
                    fills[q] = routes.pop(0)
                crashes.add(q)
            if k=='pre' and count==1:
                crashes.add(a+1)
            if k in ('chorus','last') and count%4==3:
                crashes.add(a+2)
            if k=='riff' and count==2:
                crashes.add(a+3)

    # Kicks and hands are independent. In the endings the snare and crash
    # occupy both hands. The only other simultaneous strokes are time+snare.
    hands = defaultdict(list)
    boots = {}
    def strike(t,key,level):
        hands[t].append((key,level))
    for j,key in enumerate(bars):
        b = j*4
        if key=='intro':
            if b==4:
                for i in range(8):
                    strike(b+i*.5,'HH_HLF' if i<7 else 'HH_OPN',.46+.05*i+.12*(i%2==0))
            continue
        if key=='hits':
            for h,(t,p,d,v) in enumerate(notes[j]):
                boots[t] = 1.06
                strike(t,'SNR1',1.04)
                strike(t,'CRS1_EDG' if h%2==0 else 'CRS2_EDG',.99 if t==b else .71)
            continue
        if b+1 in starts:
            boots[b] = 1.07
            strike(b,'SNR1',1.0)
            strike(b,'CRS1_EDG',1.08)
            strike(b+1,'CRS1_CHK',.52)
            continue
        verse = key in ('verse','verse2')
        open_section = key in ('chorus','last','solo')
        # Play the stabs and selected E strokes, leaving room for the backbeat.
        for t,p,d,v in notes[j]:
            if p!='m' or t%2==0 or (t%1 and rng.random()<.42):
                boots[t] = min(1.05, .37+.63*v) if p!='m' else (.96 if t%1==0 else .83)
        if key=='break' and notes[j] and j%2==0:
            boots[b+.5]=.83
        if key=='break' and not notes[j]:
            for x in rng.choice([(0,1.5,2.5),(0,.5,2,3.5),(0,1.5,3),(0,2,2.5)]):
                boots[b+x] = .98 if x%1==0 else .84
        if open_section:
            for x in rng.choice([(2,),(0,2.5),(0,.5,2),(0,2,3.5)]):
                if not any(abs(t-b-x)<.48 for t in boots):
                    boots[b+x] = .95 if x%1==0 else .85
        fill = fills.get(b+4,'')
        fillbeat = b+4-len(fill)/4
        for x in (1,3):
            if b+x<fillbeat:
                strike(b+x,'SNR1',1.0 if x==3 else .97)
        for i,s in enumerate(fill):
            if s!='.':
                name = 'SNR1' if s in 'Ss' else 'TOM'+s
                strike(fillbeat+i*.25,name,{'S':1.01,'s':.65}.get(s,.84+.14*(i%2==0)))
        if rng.random()<(.76 if verse else .44):
            g=b+rng.choice([.75,1.75,2.25,2.75,3.75])
            if g+.25<=fillbeat:
                strike(g,'SNR1',rng.uniform(.17,.30))
        for i in range(8):
            t=b+i*.5
            if t>=fillbeat:
                break
            if t in crashes:
                cym='CHN1' if film and t in (23,35) else ('CRS1_EDG' if (j+i//2)%2==0 else 'CRS2_EDG')
                strike(t,cym,1.17 if t in returns else (.61 if verse and t==b else 1.))
                if not any(abs(s-t)<.48 for s in boots):
                    boots[t]=1.06
            elif open_section:
                if i%2==0 or rng.random()<.78:
                    strike(t,'RD_BOW',.95 if i%2==0 else .69)
            elif key=='pre' and i%2==0:
                strike(t,'HH_OPN',.99)
            elif key=='break' and j%4 in (0,1) and i in (0,4,5):
                strike(t,'TOM5',.82 if i!=5 else .65)
            else:
                sound = 'HH_HLF'
                if i==7 and (j%2 or rng.random()<.34):
                    sound='HH_OPN'
                elif key=='break' or verse and i%2==1 and rng.random()<.27:
                    sound='HH_CLS'
                strike(t,sound,.98 if i%2==0 else .72)

    for t in returns:
        strike(t-.5,'SNR1',.71)
        strike(t-.25,'SNR1',.99)
    boots[end]=1.09
    strike(end,'SNR1',1.10)
    strike(end,'CRS2_EDG',1.20)
    streams = []
    for t,arr in hands.items():
        assert len(arr)<=2, (t,arr)
        streams.extend((t,k,v) for k,v in arr)
    last=-1
    for t,v in sorted(boots.items()):
        if t-last>=.49:
            streams.append((t,'KICK',v))
            last=t
    rr=defaultdict(list)
    last_take={}
    events=[]
    for t,k,v in sorted(streams):
        v*=rng.uniform(.956,1.035)
        if not rr[k]:
            rr[k]=rng.sample(range(10),10)
            if rr[k][-1] == last_take.get(k):
                rr[k][0],rr[k][-1]=rr[k][-1],rr[k][0]
        num=rr[k].pop()
        last_take[k]=num
        if k in ('KICK','SNR1'):
            layer=5 if v>=.895 else 4 if v>=.57 else 2
        elif k.endswith('_CHK'):
            layer=1
        else:
            layer=3 if v>=.79 else 2
        ms = rng.uniform(.0,1.35) if t in plan['sync'] or t in crashes else (
            rng.uniform(2.2,5.9) if k=='SNR1' else rng.uniform(.0,4.2))
        if k.endswith('_CHK'):
            ms=0.
        events.append(dict(beat=t,piece=k,timing_ms=round(ms,3),
                           layer=layer,take=num+1,level=round(v,4)))
    return events

# Post fader, first 105ms. High crest kick and snare, quieter metal.
# The 147 * n input blocks become 160 * n at delivery rate.
_TONES = {
    # length, level, room relative to main, frequency / gain points
    'K': (256,.134,.26, [(0,-90),(25,-10),(43,0),(67,2),(96,0),(240,-4.8),
                          (500,-3),(1300,-1),(3600,4.0),(7400,1.8),(16000,-5)]),
    'S': (384,.15,.65, [(0,-90),(60,-15),(120,-1),(194,1.5),(470,-2),(950,-1),
                          (2200,1.7),(4800,3.2),(8400,2),(16000,-2)]),
    'T': (384,.125,.47,[(0,-90),(31,-9),(63,1.5),(170,.5),(405,-3.3),(1100,-2),
                         (3400,3.5),(8000,1.5),(16000,-3)]),
    'H': (192,.024,.20,[(0,-90),(175,-13),(450,-4),(1100,-2),(4000,0),
                         (9500,-1.7),(15500,-3.5),(20000,-7)]),
    'R': (512,.024,.28,[(0,-90),(195,-9),(500,-4),(1700,0),(4600,.3),
                         (11000,-1.4),(18000,-4.5)]),
    'C': (1024,.037,.39,[(0,-90),(140,-22),(350,-5),(1700,-1),(5000,0),
                          (11000,-1.6),(18000,-4)])
}

def _rms(x):
    return float(np.mean(x[:5000]**2))**.5+1e-10

def _eq(x,blocks,tone):
    # A single FFT for EQ and bandlimited 44.1 -> 48 conversion across
    # both channels. The faded ends sit in a short zero guard.
    n=147*blocks
    f=np.fft.rfftfreq(n,1/44100)
    gain=10**(np.interp(f,*zip(*tone,(22050,-88)))/20)
    a=np.fft.rfft(x,axis=0,n=n)*gain[:,None]
    y=np.fft.irfft(a,axis=0,n=160*blocks).astype('f')
    # A finite FFT treats the end as adjacent to the beater attack. Remove
    # its wrapped pre-ringing in the existing silent guard, after resampling.
    y[-544:-64]*=np.cos(np.linspace(0,np.pi/2,480))[:,None]**2
    y[-64:]=0
    y[:10]*=np.sin(np.linspace(0,np.pi/2,10))[:,None]**2
    return y

def _blend(k,raw):
    family=k[0]
    blocks,target,ratio,tone=_TONES[family]
    if k.endswith('CHK'):
        blocks,target=128,.035
    n=min(147*blocks-512,min(map(len,raw.values())))
    mic={name:a[:n] for name,a in raw.items()}
    if k=='KICK':
        primary=mic['in']+.57*mic['sub']+.36*mic['oh']
    elif k=='SNR1':
        primary=mic['top1']+.51*mic['top2']+.43*mic['bot']+.78*mic['oh']
    elif family=='C':
        primary=mic['oh']+.40*mic['ch']
    else:
        pan=([-0.42,-.22,.08,.28,.46][int(k[3])-1] if family=='T' else
             -.32 if family=='H' else .29)
        direct=mic['di']*np.sqrt(np.array([[1.-pan,1.+pan]],np.float32))
        primary=direct + (1.7 if family in 'HR' else .85)*mic['oh']
    room=mic['fr']+.45*mic['cr']+.46*mic['ms']
    # Preserve the physical arrival offset between direct and ambient mics.
    # A fast, linked room compressor lifts the decay behind the beater.
    win=441
    power=np.sqrt(np.mean(room[:n//win*win].reshape(-1,win*2)**2,axis=1))
    env=np.maximum(power, .14*power.max()+1.e-7)
    for i in range(1,len(env)):
        env[i]=max(env[i],env[i-1]*.886)
    room*=np.interp(np.arange(n),np.arange(len(env))*win+win//2,env**(-.61)).astype('f')[:,None]
    y=np.concatenate((primary,room),axis=1)
    y[:8]*=np.linspace(.0,1,8)[:,None]
    fade=int(n*(.45 if family in 'TRC' else .39))
    y[-fade:]*=np.cos(np.linspace(0,np.pi/2,fade))[:,None]**2
    y=_eq(y,blocks,tone)
    direct,room=y[:,:2].copy(),y[:,2:].copy()
    room*=ratio*_rms(direct)/_rms(room)
    scale=target/_rms(direct+room)
    return direct*scale,room*scale

def render(root,plan,used):
    events=_performance(plan)
    folder=next((root/'rock/dl/naked').glob('*/*/*/Data')).parent
    groups=_paths(folder)
    schedule=defaultdict(list)
    for hit in events:
        schedule[hit['piece'],hit['layer'],hit['take']-1].append(hit)
    out=np.zeros((plan['n'],2),np.float32)
    queue=sorted(schedule)
    # Decode only used takes in bounded groups, discarding the unmixed
    # mics before starting the next batch.
    for i in range(0,len(queue),8):
        batch=queue[i:i+8]
        paths=list(dict.fromkeys(p for key in batch for p in groups[key].values()))
        used.update(str(p.relative_to(root)) for p in paths)
        source=dict(_decode(paths))
        for key in batch:
            k=key[0]
            direct,room=_blend(k,{mic:source[p] for mic,p in groups[key].items()})
            for ev in schedule[key]:
                t=ev['beat']
                a=round(t*BEAT+48*ev['timing_ms'])
                dry=plan['bars'][int(t//4)] if t<plan['final'] else 'ending'
                space={'verse':.53,'verse2':.69,'intro':.72,'chorus':1.16,'last':1.19,
                       'solo':1.06,'ending':1.14}.get(dry,1.)
                maxlen=len(direct)
                if k.startswith('HH'):
                    maxlen=round((.315 if k=='HH_HLF' else .44)*RATE)
                if k=='RD_BOW':
                    maxlen=round(.69*RATE)
                n=min(len(out)-a,maxlen,len(direct))
                # Choke starts just before the hand lands. Nothing after
                # that picture frame until the sticks pick up again.
                if k.endswith('CHK'):
                    n=round(.039*RATE)
                    a-=n
                x=direct[:n]+room[:n]*space
                if n<len(direct):
                    fade=min(n,int(.095*RATE),n//2)
                    x[-fade:]*=np.cos(np.linspace(0,np.pi/2,fade))[:,None]**2
                out[a:a+n]+=ev['level']*x
        del source
    for s,e in plan['stops']:
        a=round(s*BEAT)
        fade=round(.026*RATE)
        out[a-fade:a]*=np.cos(np.linspace(0,np.pi/2,fade))[:,None]**2
        out[a:round((e-.5)*BEAT)]=0
    out[-24000:]*=np.cos(np.linspace(0,np.pi/2,24000))[:,None]**2
    out*=1/.775
    np.tanh(out,out=out)
    out*=.775
    main=out[8*BEAT:plan['final']*BEAT]
    gain=.108/(np.mean(main*main)**.5)
    out*=min(gain,.93/np.max(np.abs(out)))
    return out,events
