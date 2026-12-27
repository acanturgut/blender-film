"""String edits and amp passes for Shear Pin. All musical audio starts at a pickup."""
import random
import numpy as np
from dsp import SR,B,F,read,fade,tune,rms,eq
from chart import phrases,CALLS

BASE={6:40,5:45,4:50,3:55,2:59,1:64}
PITCH={'E':40,'F#':42,'G':43,'A':45,'Bb':46,'B':47,'C':48,'D':50}
SINGLE='allsinglenotes'
PALM='PalmMute'
AMPS=[('Bug1990-Lead-NoDrive-Cab',4.05),('JVM-OD2-RD-NoDrive-Cab',3.92),
      ('Bug333-Crunch-NoDrive-Cab',4.5),('Bug6262-Crunch-NoDrive-Cab',4.2)]
SOLO=('JVM-OD2-RD-NoDrive-Cab',5.7)
GAME_SOLO=('Bug1990-Lead-NoDrive-Cab',4.65)
SPOTLIGHT_GAIN=.92

def onset(x):
    # Find the jump in the first few ms, rejecting a dying previous note.
    y=x[:round(.58*SR)]
    d=np.diff(y,prepend=0)
    env=(y/(max(abs(y))+1e-10))**2+.32*(d/(max(abs(d))+1e-10))**2
    c=np.cumsum(np.r_[0.,env],dtype=float)
    a=c[240:]-c[:-240]
    increase=a-.92*np.r_[np.zeros(240),a][0:len(a)]
    strong=np.flatnonzero((a>np.max(a)*.29)&(increase>np.max(increase)*.29))
    j=strong[0] if len(strong) else int(increase.argmax())
    low=max(0,j-36)
    point=np.argmax(np.abs(y[low:j+370])>.19*np.max(np.abs(y)))
    return low+int(point)

def path(root,p,k):
    folder=f"P{p}_"+('singlenotes' if k==SINGLE else 'techniques')
    return root/'rock/dl/guitars'/folder/'audio/directinput'/('directinput_'+k+'.wav')

def align(x,key):
    # Follow the slow settling of the note without flattening the pick attack.
    centers=np.arange(6600,len(x)-6600,6240)
    diffs=[np.clip(tune(x[t-6600:t+6600],key),-40,40) for t in centers]
    index=np.arange(len(x))
    warped=np.cumsum(2**(np.interp(index,centers,diffs)/1200))
    return np.interp(index,warped-warped[0],x).astype(F)

class Takes:
    def __init__(self,root,used):
        self.root=root
        self.used=used
        self.files=set()
        self.takes={}
    def sample(self,p,k,t,duration):
        src=path(self.root,p,k)
        self.used.add(str(src.relative_to(self.root)))
        start=max(0,t-.205)
        x=read(src,start,duration)
        o=onset(x)
        assert abs(start+o/SR-t)<.198,(p,k,t,start+o/SR)
        self.files.add((p,k,round(start+o/SR,5)))
        return x[o:],round(start+o/SR,5)
    def string(self,p,s,f,mute):
        key=(p,s,f,mute)
        if key in self.takes: return self.takes[key]
        k=PALM if mute else SINGLE
        t=((6-s)*23+f)*4
        x,sec=self.sample(p,k,t,.72 if mute else 3.78)
        m=BASE[s]+f
        x=align(x,m)
        peak=rms(x[:4600])
        x*=F(np.clip((.026 if mute else .022)/peak,.32,4))
        # Keep natural pick contact, wire noise and a little pickup floor.
        src=path(self.root,p,k)
        noise=read(src,max(0,sec-.034),min(.034,sec))
        noise=fade(noise,160,20)
        self.takes[key]=(x,sec,noise)
        return x,sec,noise

def move(x,step,n,slide=0,glide=0):
    if not slide and not glide:
        z=np.arange(n)*step
    else:
        curve=np.zeros(n)
        if slide:
            end=min(n,int(.104*SR))
            curve[-end:]=slide*np.linspace(0,1,end)**1.43
        if glide:
            a=min(round(.09*SR),n//2)
            curve[:a]+=glide*(1-np.linspace(0,1,a))**1.7
        z=np.cumsum(step*2**(curve/12))-step
    return np.interp(z,np.arange(len(x)),x,right=0).astype(F)

def level90(x):
    win=4320
    m=x[:len(x)//win*win].reshape(-1,win)
    e=np.sqrt(np.mean(m*m,axis=1))
    return float(np.percentile(e[e>max(e)*.07],87))

def cabinet(dry,amp,setting,lead=False):
    # Run a single capture after summing the strings of the player's DI.
    # Bypass tape blanks and let the amp's finite impulse response die out.
    y=np.zeros_like(dry)
    blocks=(len(dry)+4799)//4800
    active=np.flatnonzero(np.max(np.abs(np.pad(dry,(0,blocks*4800-len(dry))).reshape(-1,4800)),axis=1)>1.e-8)
    if not len(active): return y
    for part in np.split(active,np.flatnonzero(np.diff(active)>12)+1):
        a=max(0,int(part[0])*4800-12000)
        b=min(len(y),int(part[-1]+1)*4800+12000)
        live=amp.play(np.pad(dry[a:b],(9000,9000)),*setting)
        live=eq(live,'hp',115 if lead else 87)
        live=eq(live,'peak',325 if lead else 236,.84,-1.7 if lead else .7)
        if setting==AMPS[1] or setting==AMPS[3]:
            live=eq(live,'hp',125)
            live=eq(live,'peak',194,.86,-4.)
            live=eq(live,'peak',2200,.68,3.8)
        live=eq(live,'peak',1660,.75,1.35 if lead else .85)
        live=eq(live,'peak',3900,1.24,-2.35 if lead else -2.85)
        live=eq(live,'lp',8500 if lead else 7900)
        y[a:b]=fade(live[9000:-9000],16 if a==0 else 480,800)
    y*=F(.141/level90(y))
    return y

def room(x,seed):
    """Short, dark early reflections. Only a delayed copy of the input is returned."""
    src=eq(eq(x,'hp',132),'lp',5800)
    rng=np.random.default_rng(seed)
    output=np.zeros_like(src)
    for i in range(72):
        delay=round((.0085+rng.uniform(-.001,.001)+i*.0031)*SR)
        coeff=rng.choice([-1,1])*rng.uniform(.68,1.1)*np.exp(-delay/(.058*SR))
        output[delay:]+=src[:-delay]*F(coeff)
    return output*F(rms(x)/(1.e-10+rms(output)))

def rhythm(plan,takes,amp,lane):
    r=random.Random(741+lane*417+int(plan['film'])*61)
    n=plan['n']
    p=lane%2+1
    extra=lane>=2
    right=lane%2==1
    dry=np.zeros(n,F)
    events=[]
    mute_pass=0
    for b,ch,d,v in plan['notes']:
        final=b==plan['final']
        section=plan['bars'][int(b//4)] if not final else 'final'
        chorus=section in ('chorus','last')
        if section=='intro' and lane: continue
        if extra and (not chorus or ch=='m'): continue
        if section=='break':
            since=b-max(s['beat'] for s in plan['sections'] if s['name']=='break')
            if since<21 or (since<28 and (ch=='m' or lane==1)): continue
        muted=ch=='m'
        if muted:
            mute_pass+=1
            shape=[(6,0)]
        else:
            root=PITCH[ch]
            string=6 if root<45 else 5
            if root>=45 and root<50 and (right!=extra) and (r.random()<.78): string=6
            if extra and root<=43: # the high E and G shapes, two adjacent strings
                shape=[(5,root+7-45),(4,root+12-50),(3,root+19-55)]
            else:
                fret=root-BASE[string]
                shape=[(string,fret),(string-1,fret+2),(string-2,fret+2)]
                if d<.45 and r.random()<.32: shape=shape[:2]
        up=b%1==.5 and (not muted or r.random()<.25)
        if up: shape=shape[::-1]
        if b in plan['sync'] or final:
            ms=(.0 if b==0 else r.uniform(.04,1.67)+.39*lane)
        else:
            ms=r.uniform(-4.3,4.)+right*2.7+extra*1.35
        start=max(0,round(b*B+ms*48))
        dur=round(d*B*(1 if final or d>=.82 else r.uniform(.907,1.031)))
        end=min(start+dur,n)
        choke=any(b<stop and b+d>=stop for stop,restart in plan['stops'])
        if choke: end=round((b+d)*B)
        stroke=r.uniform(.00265,.00485)*SR
        strings=[]
        for i,(s,f) in enumerate(shape):
            a=start+round(stroke*i+(r.uniform(-23,23) if i else 0))
            # The hand damps the string after the scored gate. A short
            # residual string decay and the next attack share the amp.
            ring=0 if final or choke else round(SR*r.uniform(.047,.088))
            count=end-a+ring
            # One-fret neighbours and shifted positions for hand variation.
            if muted:
                shift=(0,1,0,1,0,0,1,0,1,0,0,1,0)[(mute_pass+3*lane)%13]
            elif final or choke: shift=0
            else:
                shift=r.choice(([0,1,1,1,0] if extra else [0,0,0,0,1]) + ([-1] if f else []))
            x,sec,contact=takes.string(p,s,f+shift,muted)
            cents=r.uniform(-1.35,1.35)
            slide=-r.uniform(4.5,8) if b+d>=plan['final']-5 and not final and ch=='G' and not right else 0
            y=move(x,2**((-100*shift+cents)/1200),count,slide=slide)
            held=None
            if d>=.91 and not muted:
                sl=slice(2800,min(51000,count-1000))
                held=tune(y[sl],BASE[s]+f)
                if abs(held)>2.7:
                    y=move(x,2**((-100*shift+cents-held)/1200),count)
                    held=tune(y[sl],BASE[s]+f)
            tail=int(r.uniform(.008,.015)*SR)
            if ring:
                # The last few dB stay under the pick with the hand down.
                ramp=np.linspace(0,1,ring+tail)
                y[-len(ramp):]*=(.94*np.exp(-6.3*ramp)+.06*(1-ramp))*(1-ramp**3)
            if final: tail=round(SR*(1.1 if plan['film'] else 1.33))
            if choke: tail=round(.035*SR)
            fade(y,18,min(len(y)//2,tail))
            factor=1.0 if muted else (.98,.84,.71)[len(shape)-1-i if up else i]
            factor*=v*r.uniform(.93,1.08)
            if i==0 and b not in plan['sync'] and a>len(contact):
                dry[a-len(contact):a]+=contact*F(min(.67,.0018/(rms(contact)+1.e-9)))
            dry[a:end+ring]+=y*F(factor)
            item=dict(string=s,fret=f,source_fret=f+shift,source_s=sec,offset_ms=round((a-start)/48,3))
            if held is not None: item['tuned_cents']=round(held,2)
            strings.append(item)
        events.append(dict(beat=b,chord=ch,player=p,lane=lane+1,duration=round((end-start)/B,4),
                           pick='up' if up else 'down',timing_ms=round((start-b*B)/48,3),strings=strings))
    y=cabinet(dry,amp,AMPS[lane])
    del dry
    fade(y,0,round(SR*(1.15 if plan['film'] else 1.58)))
    if not lane:
        intro=y[:8*B]
        low=eq(intro,'lp',1650)
        strength=np.linspace(0,1,len(intro),dtype=F)
        intro[:]=((1-strength)*low+strength*intro)*(.20+.80*strength)
    for s in plan['sections']:
        a=s['beat']; b=a+4*s['bars']
        if s['name'].startswith('verse'): y[a*B:b*B]*=.80
        if s['name']=='burst': y[a*B:b*B]*=1.015
        if s['name'] in ('chorus','last'):
            y[a*B:b*B]*=1.075
    if extra: y*=.425
    for a,b in plan['stops']:
        fade(y[:a*B],0,880)
        y[a*B:b*B]=0
    return y,events

# These addresses are individual attacks, checked against the session MIDI.
# Notes in the bend files do not follow the regular four-second fret grid.
VOICES={
    'pull':    (2,'Bendings',15,74,'D5 bend to E5'),
    'lowbend': (2,'Bendings',28,62,'D4 bend to E4 and release'),
    'bflat':   (1,'Bendings',36.63,58,'Bb3 bent to B3'),
    'curl':    (1,'Vibrato',308,67,'G4 blues curl'),
    'G':       (1,'Vibrato',308,67,'G4'),
    'E':       (1,'Vibrato',296,64,'E4'),
    'lowE':    (1,'Vibrato',228,64,'E4 on D string'),
    'A':       (2,'Vibrato',228,69,'A4'),
    'B':       (2,'Vibrato',308,71,'B4'),
    'D':       (1,'Vibrato',408,74,'D5'),
    'highE':   (1,'Vibrato',416,76,'E5'),
    'highG':   (1,'Vibrato',496,79,'G5'),
    'bite':    (1,'PinchHarmonics',284,95,'E5 pinched to B6'),
    'whoop':   (1,'PinchHarmonics',188,91,'G6 squeal'),
}
def lead(plan,takes,amp):
    r=random.Random(2223+int(plan['film']))
    n=plan['n']
    dry=np.zeros(n,F)
    cues=phrases(plan)
    events=[]
    for base,part,cut in cues:
        for i,(off,name,d) in enumerate(part):
            b=base+off
            ms=r.uniform(.2,2.1) if b in plan['sync'] else r.uniform(-2.2,7.7)
            a=round(b*B+ms*48)
            dur=round(d*B)
            held=None
            if name in ('clamp','slash'):
                # One finger across two strings at fret 12 or 14.
                f=12 if name=='clamp' else 14
                strings=[2,1] if f==12 else [3,2]
                if b%1: strings=strings[::-1]
                desc='B4 + E5' if f==12 else 'A4 + D5 (B string fret 15)'
                sample=SINGLE
                p=2 if i%2 else 1
                src=[]
                y=np.zeros(dur,F)
                for idx,s in enumerate(strings):
                    lag=round(idx*SR*r.uniform(.003,.0056))
                    fret=15 if f==14 and s==2 else f
                    x,sec,_=takes.string(p,s,fret,False)
                    src.append(sec)
                    y[lag:]+=move(x,2**(r.uniform(-1.5,1.5)/1200),dur-lag)
            else:
                p,sample,t,key,desc=VOICES[name]
                x,sec=takes.sample(p,sample,t,2.36)
                src=[sec]
                uniform=r.uniform(-1.,1.)
                if name=='pull':
                    # The second-string whole step is physically played.
                    # Ease its arrival forward to sit just ahead of beat three.
                    j=np.arange(dur)/SR
                    adjust=np.interp(j,[0,.08,.28,.54,.75,.9,1.25,1.7],[0,0,20,46,19,3,-2,-2])
                    curve=np.cumsum(2**((adjust+uniform)/1200))
                    y=np.interp(curve-curve[0],np.arange(len(x)),x).astype(F)
                    if d>2.65:
                        held=tune(y[round(.81*SR):],76)
                        curve=np.cumsum(2**((adjust+uniform-np.clip((j-.68)/.11,0,1)*held)/1200))
                        y=np.interp(curve-curve[0],np.arange(len(x)),x).astype(F)
                        held=tune(y[round(.81*SR):],76)
                elif name in ('bflat','lowbend'):
                    y=move(x,2**(uniform/1200),dur)
                elif name=='curl':
                    curve=np.cumsum(2**((np.linspace(0,r.uniform(38,59),dur)+14)/1200))
                    y=np.interp(curve-curve[0],np.arange(len(x)),x).astype(F)
                else:
                    # Centre a held vibrato on the intended pitch while
                    # retaining the player's individual cycles and attack.
                    center=tune(x[900:dur],key)
                    slide=-3.4 if name=='whoop' else 0
                    glide=-1.05 if name=='highG' else 0
                    y=move(x,2**((uniform-center)/1200),dur,slide,glide)
                    if d>=1:
                        held=tune(y[1200:dur],key)
                        if abs(held)>3.:
                            y=move(x,2**((uniform-center-held)/1200),dur,slide,glide)
                            held=tune(y[1200:dur],key)
            y*=F(.035*r.uniform(.88,1.15)/max(.001,rms(y[:4200])))
            fade(y,16,min(dur//3,round(.043*SR)))
            dry[a:a+dur]+=y
            evt=dict(beat=b,timing_ms=round((a-b*B)/48,3),duration=d,notes=desc,
                     player=p,source=sample,source_s=src)
            if held is not None: evt['tuned_cents']=round(held,2)
            events.append(evt)
    x=cabinet(dry,amp,SOLO if plan['film'] else GAME_SOLO,True)
    del dry
    # Lower the short pinch harmonics a touch after saturation.
    for e in events:
        a=round(e['beat']*B+e['timing_ms']*48)
        b=a+round(e['duration']*B)
        fade(x[a:b],45,700)
        if e['source']=='PinchHarmonics': x[a:b]*=.73
    stereo=np.empty((n,2),F)
    repeat=eq(eq(x,'hp',460),'lp',4350)
    for ch in [0,1]:
        stereo[:,ch]=x*(.96 if ch==0 else 1.0)+room(x,411+ch)*.14
        for delay,amount in [(.281,.183 if ch==0 else .094),(.562,.033 if ch==0 else .074)]:
            lag=round(delay*SR)
            stereo[lag:,ch]+=repeat[:-lag]*F(amount)
    if plan['film']:
        # Commit only the actual editorial windows. Fade the effects sends
        # along with the dry performance, before the next transmission.
        gate=np.zeros(n,F)
        for base,part,cut in cues:
            a=round(base*B)-470
            b=round(cut*SR)
            gate[a:b]=1.
            fade(gate[a:b],290,round(.088*SR))
        stereo*=gate[:,None]
        for a,b in CALLS: assert np.max(abs(stereo[round(SR*a):round(SR*b)]))==0
    else:
        for a,b in plan['stops']: stereo[B*a:B*b]=0
    return stereo,events

def noises(plan,takes,amp):
    # The pickup between takes is the noise floor. No oscillator, stock
    # noise or reversed recording. E5 natural harmonic blooms out of E5.
    dest=np.zeros(plan['n'],F)
    src=path(takes.root,1,PALM)
    takes.used.add(str(src.relative_to(takes.root)))
    idle_1=read(src,102.145,1.63)
    idle_2=read(src,106.080,1.63)
    overlap=round(.075*SR)
    hiss=np.r_[fade(idle_1,0,overlap),np.zeros(len(idle_2)-overlap,F)]
    hiss[-len(idle_2):]+=fade(idle_2,overlap,0)
    hiss=eq(hiss,'hp',39)
    hiss=eq(hiss,'lp',1800)
    x=cabinet(fade(hiss.copy(),1900,5200),amp,AMPS[0])
    x*=F(.0036/rms(x))
    dest[:len(x)]+=x
    harmonic,ts=takes.sample(1,'Harmonics',92,2.36)
    harmonic=align(harmonic,76)
    events=[dict(beat=0,source='P1 PalmMute pickup floor',source_s=[102.145,106.080])]
    for j,(s,e) in enumerate(plan['stops']):
        a=s*B
        u=e*B
        hum=x[38000:38000+u-a+3000].copy()
        dest[a-3000:u]+=fade(hum,1200,2400)*1.12
        h=harmonic[:u-a+10400].copy()
        h*=F(.026/rms(h[:4000]))
        z=cabinet(h,amp,SOLO)
        curve=np.interp(np.arange(len(z)),[0,10400,len(z)-9000,len(z)-1500,len(z)],
                        [0,.007,.035,.057,0]).astype(F)
        dest[a-10400:u]+=fade(z,1600,3700)*curve/F(level90(z))
        events.append(dict(beat=s,source='P1 E5 natural harmonic swell',source_s=ts,
                           tuned_cents=round(tune(h[12000:46000],76),2)))
    return np.column_stack((dest,dest*.84+room(dest,700)*.13)),events

def pan_tracks(plan,lanes,voice):
    """P1, P2, then the lower-level pair on the open sections.
    The second player's tape is a stem: comping when he isn't taking a break.
    """
    n=plan['n']
    main=np.zeros((n,2),F)
    second=voice*SPOTLIGHT_GAIN if plan['film'] else np.zeros_like(voice)
    # Keep a time-coded split between backing and foreground guitar so
    # the dialogue-safe spotlight can also be exported alone on request.
    backing=np.zeros((n,2),F)
    for i,x in enumerate(lanes):
        ch=i%2
        dest=backing if i==1 else main
        y=x.copy()
        if i==0:
            # Pan from just left of centre out to the wall at band entry.
            y[:8*B]*=.89
            dest[:8*B,1]+=x[:8*B]*np.linspace(.52,0,8*B,dtype=F)
        dest[:,ch]+=y
        amb=room(x,90+i)
        cross=room(x,109+i)
        for sec in plan['sections']:
            a=sec['beat']*B; b=a+sec['bars']*4*B
            depth={'intro':.29,'verse':.084,'verse2':.10,'chorus':.17,'last':.18}.get(sec['name'],.134)
            dest[a:b,ch]+=F(depth)*amb[a:b]
            dest[a:b,1-ch]+=F(depth*.64)*cross[a:b]
        last=plan['final']*B
        dest[last:,ch]+=.156*amb[last:]
        dest[last:,1-ch]+=.095*cross[last:]
    for y in (main,backing):
        for a,b in plan['stops']:
            y[a*B-1100:a*B]*=np.cos(np.linspace(0,np.pi/2,1100))[:,None]**2
            y[a*B:b*B]=0
        y[-8200:]*=np.cos(np.linspace(0,np.pi/2,8200))[:,None]**2
    if plan['film']:
        # When the player steps forward, his overdubbed comp sits
        # with the other rhythm part, keeping each lick independently editable.
        mask=np.zeros(n,F)
        for b,part,cut in phrases(plan):
            a=round(b*B)-1400
            c=round(cut*SR)+1100
            mask[a:c]=1.
            fade(mask[a:c],850,1000)
        main+=backing*mask[:,None]
        backing*=1-mask[:,None]
    second+=backing
    return main,second
