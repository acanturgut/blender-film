"""Shear Pin • 160 • straight 8s. Grid slots read 1 & 2 & 3 & 4 &.
- sustains the previous shape, . is an actual rest, m is a downpicked low E.
"""

TITLE='Shear Pin'
RIFF=('m m . G m m . A','m m . D - . Bb A')
HOOK=('D5 bend to E5','B4+E5','B4+E5','G4 curl','E5 with B6 pinch')
CALLS=[(.3,3.1),(3.4,4.4),(6.1,8.5),(10.7,12.4),(15.4,17.3),(19.6,20.5),(20.6,21.95),
       (24.1,25.6),(26.6,27.35),(30.7,32.5),(32.9,35.5),(36.3,38.7),(41.3,42.7)]
SYNC=[0,4,8,12,16,23,28,35,40,46,52,58,60,64,70,73,76,82,86,104,105.5,106.5,107,108]
INTRO=['m m m m m m . m','m m m m m . m .']
BURST=['E - . G E . . A','D - - A . . . .']
VERSE=[
 'm m . m m . . G','m m . m A - . .','m . m m . m . G','m m . D . . . .',
 'm m . m m . . A','m . . m G - . m','m m . G m m . A','m m . D A . . .',
 'm m . m m m . G','m . . m A - . m','m m . m . G . A','m m . D - . . .']
V2=[
 'm . . G m m . A','m m . D . . . .','m m . G m . m A','m m . D - . Bb A',
 'E - . . m . . G','m m . A - . . .','E - . . m . . G','m . . D . . A G',
 'm m . G m m . A','m m . D - . Bb A','m m . G m . . A','D - . . A . . .']
PRE=['G - . G m m . G','A - . A m . . G','A - . . B - . .',
     'E - G - A - . A','A - C - D D B B','E - . . . . . .']
CH=[
 'E - - - - - . E','E - . G A - . .','E - - - D - - -','A - . . m m . D',
 'E - - - - - . E','G - . A - . . G','D - - A - . B -','E - . G m m . A',
 'E - - - - . . E','E - . G A - . .','D - - A - . G -','E - - - . . . .']
SOLO=[
 *RIFF,RIFF[0],'m m . A - . . .',
 'A - . G m m . A','m m . G - . D .','E - . G m m . A','m . . D - . . .',
 'B - - E A - . G','A - . A m . . A','m m . G m m . A','m m . D . . . .',
 'E - . G E . . A','D - . A - . G .','E . . G m m . A','B - . . B . . .']
BREAK=[*RIFF, 'm m . G . m . A','m m . D . . . .',
        *RIFF,'m m . G m . . A','D - . A - . B .']
HITS='E . . D . A G .'
FORM=[('intro',INTRO),('burst',BURST),('riff',[*RIFF,*RIFF,RIFF[0],'m . . D - . Bb A',RIFF[0],'m m . D . . . .']),
      ('verse',VERSE),('pre',PRE),('chorus',CH),('riff',[*RIFF,RIFF[0],'m m . D . . A .']),
      ('verse2',V2),('pre',PRE[:2]+['A - . C B - . B']+PRE[3:]),('chorus',CH[:7]+['E - . . m m . A']+CH[8:]),
      ('solo',SOLO),('break',BREAK),('last',CH[:8]+['E - - . m m . E','G - . A - . Bb A',*RIFF]+CH[8:]),
      ('riff',list(RIFF)),('hits',['E . . D . G A .',HITS])]
FILM=[('intro',INTRO),('burst',BURST),('riff',[*RIFF,RIFF[0],'m . . D - . Bb A',RIFF[0],'m m . D . . A .']),
      ('verse',[VERSE[0],VERSE[1],VERSE[4],'E . . G m m . A','m m . G A - . B']),('pre',['E - - - G - . A']+PRE[-3:]),('chorus',CH[:7]),('hits',[HITS])]

def arrange(film):
    notes=[]; bars=[]; sections=[]; grids=[]; stops=[]
    for section,patterns in FILM if film else FORM:
        start=len(bars)*4
        sections.append(dict(name=section,beat=start,time=start*.375,bars=len(patterns)))
        if section=='pre': stops.append((start+len(patterns)*4-3,start+len(patterns)*4))
        for bar,text in enumerate(patterns):
            pos=len(bars)*4
            bars.append(section)
            grids.append(text)
            slots=text.split()
            assert len(slots)==8,text
            for i,ch in enumerate(slots):
                if ch in ('-','.'): continue
                count=1
                while i+count<8 and slots[i+count]=='-': count+=1
                sustain=section in ('chorus','last','pre','solo')
                if ch=='m':
                    length=[.375,.306,.32,.335,.39,.302,.35,.316][i]
                    v=[1.,.79,.94,.8,.93,.84,.86,.75][i]
                    if section.startswith('verse'): length-=.047; v*=.87
                    if section=='intro': length+=.024
                else:
                    length=count*.5-(.028 if sustain and count>1 else .078 if count>1 else .098)
                    v=1.09 if i==0 else .97 if i%2 else 1.02
                    if section.startswith('verse'): length-=.055
                    if section=='hits': length=[.76,0,0,.58,0,.35,.44,0][i]
                    if section=='pre' and bar==len(patterns)-1: length=1
                    if section=='burst' and i==0: v=1.15
                notes.append((pos+i*.5,ch,round(length,3),v))
    end=len(bars)*4
    n=end*18000+(120000 if film else 172800)
    notes.append((end,'E',6.6 if film else 8.9,1.14))
    sync=set(SYNC if film else [s['beat'] for s in sections]+[end,end-2.5,end-1.5,end-1])
    sync.update(p for p,ch,d,v in notes if bars[min(len(bars)-1,int(p//4))]=='hits')
    assert not film or n==2064000
    return dict(n=n,film=film,bars=bars,sections=sections,grids=grids,notes=notes,
                sync=sync,stops=stops,final=end)

# Beat offsets, note/articulation, length in beats. All spotlight riffs end early.
SHOUT=[(0,'pull',2.72),(3,'clamp',.33),(3.5,'clamp',.36),(4,'curl',.46),(4.5,'bite',.69)]
TAG=[(0,'clamp',.32),(.5,'curl',.41),(1,'bite',.72)]
LAST=[(0,'clamp',.33),(.5,'curl',.38),(1,'lowE',1.72)]
def phrases(plan):
    result=[]
    def add(b,part,cut=None):
        result.append((b,part,cut))
    if plan['film']:
        add(12.5,[(0,'lowbend',1.67),(2,'lowE',.62)],6.06)
        add(36.5,[(0,'lowbend',1.96),(2,'bite',.63)],14.93)
        add(50.5,[(0,'slash',.31),(.5,'slash',.32)],19.45)
        add(60.5,[(0,'pull',2.72)],24.02)
        add(76,SHOUT,30.69)
        add(95,TAG[:2]+[(1,'bite',.43)],36.285)
        add(107,LAST,41.28)
        return result
    chorus=0
    for s in plan['sections']:
        b=s['beat']; name=s['name']
        if name=='burst': add(b+4.5,[(0,'lowbend',1.67),(2,'lowE',.62)])
        if name=='riff' and s['bars']==8:
            add(b+14.5,[(0,'slash',.38),(.5,'clamp',.38)])
            add(b+28.5,[(0,'lowbend',1.96),(2,'bite',.63)])
        if name=='verse':
            add(b+14.5,[(0,'slash',.31),(.5,'slash',.32)])
            add(b+29.5,[(0,'bflat',.83),(1,'A',.45)])
            add(b+45.5,[(0,'lowbend',1.28),(1.5,'lowE',.68)])
        if name=='verse2':
            add(b+5.5,[(0,'clamp',.33),(.5,'slash',.39),(1,'curl',.77)])
            add(b+16.5,[(0,'bflat',1.87),(2,'A',.51)])
            add(b+21.5,TAG)
            add(b+28.5,[(0,'D',.75),(1,'pull',1.72)])
            add(b+44.5,[(0,'clamp',.35),(.5,'clamp',.37),(1,'curl',.46)])
        if name in ('chorus','last'):
            chorus+=1
            add(b,SHOUT)
            if chorus!=2:
                add(b+11,[(0,'slash',.34),(.5,'slash',.36),(1,'lowE',1.51)])
            add(b+19,TAG)
            if chorus==2:
                add(b+26,[(0,'clamp',.34),(.5,'clamp',.39),(1.5,'slash',.41),(2.5,'slash',.32)])
            else:
                add(b+26,[(0,'bflat',1.5),(1.5,'A',.36),(2,'curl',.41),(2.5,'bite',.68)])
            if name=='last':
                add(b+32,[(0,'pull',2.26),(2.5,'clamp',.32),(3,'clamp',.33),(4,'lowE',.82)])
                add(b+43,[(0,'D',.33),(.5,'pull',2.84)])
            add(b+(48 if name=='last' else 32),SHOUT)
            if chorus!=2:
                add(b+(58 if name=='last' else 42),[(0,'slash',.42),(.5,'G',.7),(1.5,'lowE',2.15)])
        if name=='solo':
            # 4 x 4 bars: low bent call, reply at the octave, a held bend
            # against the B pedal, then short, increasingly choked interjections.
            add(b,[(0,'lowbend',2.5),(3,'lowE',.42),(3.5,'lowE',.42),(4,'curl',1),(5,'lowE',.8)])
            add(b+8,[(0,'lowbend',1.7),(2,'G',.37),(2.5,'G',.38),(3,'bflat',2.1),(5.5,'A',.42),(6,'lowE',.68)])
            add(b+16,[(0,'clamp',.4),(.5,'clamp',.36),(1.5,'lowbend',1.51),(3.5,'slash',.39),(5,'highE',1.13)])
            add(b+23,[(0,'D',.36),(.5,'B',.46),(1,'highG',1.34),(3,'D',.37),(3.5,'clamp',.38),(4,'highE',1.76)])
            add(b+31.5,[(0,'B',.41),(.5,'pull',4.2),(5,'D',.41),(5.5,'D',.33),(6,'slash',.54)])
            add(b+39,[(0,'bflat',1.78),(2,'curl',.41),(2.5,'curl',.33),(3,'E',1.45),(5,'bite',.73)])
            add(b+46,[(0,'clamp',.33),(.5,'clamp',.34),(1,'G',.42),(2,'highG',.95),(4,'highE',.8)])
            add(b+52,[(0,'pull',2.8),(3,'clamp',.39),(3.5,'clamp',.39),(4,'pull',1.83)])
            add(b+59,[(0,'slash',.42),(.5,'curl',.37),(1,'lowE',.68),(2,'bite',.93)])
        if name=='break': add(b+27.5,[(0,'clamp',.32),(.5,'bite',.64)])
    add(plan['final']-1,LAST)
    return sorted(result)
