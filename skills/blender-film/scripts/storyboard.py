"""Turns storyboard.json into one page that a person can approve, and refuses while something important is missing.

    python storyboard.py storyboard.json                writes storyboard.html next to it
    python storyboard.py storyboard.json --draft        writes the page although something is missing, and marks it on the page

Python 3.8 or newer, nothing to install. An example: ../assets/storyboard.example.json"""
import html, json, os, sys

BRIEF = dict(goal='the film in one sentence', must_be_right='what must be exactly right', looks_right='films, clips or photos that the person named', music='style, example songs, singing or not',
             voices='none, radio, dialogue or narrator', effects='real, larger than life or quiet', hated='sounds, music or looks the person does not want', runs_on='Windows, Linux, Mac; game engine or only film', allowed='downloads, uploads, money: what the person said')
E = lambda s: html.escape(str(s if s is not None else ''))

def problems(P):
    """everything that a person would miss later; a list of sentences"""
    out = ['brief: "%s" is empty (%s). Ask, or write "my choice: ..."' % (k, v) for k, v in BRIEF.items() if not str(P.get('brief', {}).get(k, '')).strip()]
    S, fps, bpm = P.get('scenes', []), P.get('fps', 24), P.get('bpm'); items = {i.get('name'): i for i in P.get('items', [])}; end = 0.
    if not S: return out+['no scenes']
    if bpm and abs(60*fps/bpm-round(60*fps/bpm)) > 1e-6: out.append('at %g beats a minute one beat is %.2f pictures. Take a speed at which it is a whole number, for example %g' % (bpm, 60*fps/bpm, min((b for b in range(40, 221) if 60*fps % b == 0), key=lambda b: abs(b-bpm), default=60)))
    for s in S:
        n = 'scene %s: ' % s.get('id'); so = s.get('sound', {}); cam = s.get('camera', {})
        if abs(s.get('start', 0)-end) > 1e-3: out.append(n+'starts at %g s, but the scene before ends at %g s' % (s.get('start', 0), end))
        end = s.get('start', 0)+s.get('length', 0)
        for k, why in (('action', 'what happens? No sentence, no scene'), ('light', 'where does the light come from?'), ('join', 'how does it lead into the next scene?'), ('picture', 'no drawing')):
            if not s.get(k): out.append(n+'"%s" is empty: %s' % (k, why))
        if not (cam.get('from') and cam.get('to') and cam.get('lens_mm')): out.append(n+'the camera needs "from", "to" and "lens_mm"')
        if bpm and s is not S[0]:
            b = s['start']*bpm/60
            if abs(b-round(b)) > .02: out.append(n+'does not start on a beat. The nearest one is at %.3f s' % (round(b)*60/bpm))
        for h in so.get('hits', []):
            if not h.get('tail'): out.append(n+'the hit "%s" needs a "tail": how many seconds does it ring out?' % h.get('name'))
            if not 0 <= h.get('t', -1) <= s.get('length', 0): out.append(n+'the hit "%s" lies outside the scene' % h.get('name'))
        if 'voice' not in so: out.append(n+'"voice" is missing. Write "none" when nobody speaks')
        out += [n+'the item "%s" is not in the list of items' % i for i in s.get('items', []) if i not in items]
    if not P.get('beds'): out.append('no "beds": long sounds (wind, sea, city, engine) that run under several scenes')
    cuts = [s['start'] for s in S[1:]]
    out += ['the bed "%s" stops exactly at the scene change at %g s. Let it run on or fade later' % (b.get('name'), b['to']) for b in P.get('beds', []) if any(abs(b.get('to', 0)-c) < .05 for c in cuts)]
    for i in items.values():
        for k, why in (('size', 'the real size in metres, from a drawing or data sheet'), ('references', 'which photos and drawings?'), ('source', 'build, free library or buy?')):
            if not i.get(k): out.append('item "%s": "%s" is empty: %s' % (i.get('name'), k, why))
        if i.get('level') == 'hero' and 'moves' not in i: out.append('item "%s": which parts move? Write [] when none do' % i.get('name'))
    return out

def drawing(shapes, w=100, h=42):
    """a picture made of boxes. Everything in units of a frame 100 wide; [kind, numbers..., name]"""
    o = []
    for k, *a in shapes or []:
        name = a.pop() if a and isinstance(a[-1], str) else ''; t = lambda x, y: '<text x="%g" y="%g">%s</text>' % (x, y, E(name)) if name else ''
        if k == 'horizon': o.append('<rect class="ground" x="0" y="%g" width="%g" height="%g"/>' % (a[0], w, h-a[0]))
        elif k == 'light': o.append('<circle class="light" cx="%g" cy="%g" r="%g"/>' % (a[0], a[1], a[2] if len(a) > 2 else 3))
        elif k == 'person': x, y, q = a; o.append('<g class="person"><circle cx="%g" cy="%g" r="%g"/><rect x="%g" y="%g" width="%g" height="%g" rx="%g"/></g>%s' % (x, y+q*.12, q*.12, x-q*.15, y+q*.27, q*.3, q*.73, q*.08, t(x+q*.25, y+q*.5)))
        elif k == 'move': o.append('<path class="move" d="M%g %gL%g %g" marker-end="url(#tip)"/>%s' % (*a, t((a[0]+a[2])/2, (a[1]+a[3])/2-1.5)))
        else: x, y, bw, bh = a; o.append('<rect class="%s" x="%g" y="%g" width="%g" height="%g"/>%s' % ('hero' if k == 'hero' else 'box', x, y, bw, bh, t(x+1, y+bh/2+1)))
    return '<svg viewBox="0 0 %g %g" role="img" aria-label="drawing made of boxes">%s</svg>' % (w, h, ''.join(o))

def page(P, missing):
    S = P['scenes']; T = S[-1]['start']+S[-1]['length']; pc = lambda t: '%.3f%%' % (100*t/T); say = lambda v: ', '.join(map(str, v)) if isinstance(v, list) else str(v)
    bars = ''.join('<a href="#s%s" class="bar" style="left:%s;width:%s" title="%s"><b>%s</b></a>' % (E(s['id']), pc(s['start']), pc(s['length']), E(s.get('action')), E(s['id'])) for s in S)
    beds = ''.join('<div class="bed"><i style="left:%s;width:%s">%s</i></div>' % (pc(b.get('from', 0)), pc(b.get('to', T)-b.get('from', 0)), E(b['name'])) for b in P.get('beds', []))
    hits = ''.join('<i style="left:%s;width:%s" title="%s"></i>' % (pc(s['start']+h['t']), pc(h.get('tail', .3)), E(h['name'])) for s in S for h in s.get('sound', {}).get('hits', []))
    cards = ''
    for s in S:
        so = s.get('sound', {}); c = s.get('camera', {}); row = lambda k, v: '<dt>%s</dt><dd>%s</dd>' % (k, E(v)) if v else ''
        cards += '<article id="s%s" data-id="%s"><div class="frame">%s</div><div class="text"><h2><b>%s</b> %s</h2><p class="time">%.2f to %.2f s</p><p>%s</p><dl>%s</dl><div class="say"><button type="button" data-v="OK" aria-pressed="false">OK</button><button type="button" data-v="Change" aria-pressed="false">Change</button><input aria-label="Comment on scene %s" placeholder="What should be different?"></div></div></article>' % (
            E(s['id']), E(s['id']), drawing(s.get('picture')), E(s['id']), E(s.get('name', '')), s['start'], s['start']+s['length'], E(s.get('action')),
            row('Camera', c.get('words') or 'lens %s mm, looks at %s' % (c.get('lens_mm', '?'), c.get('look_at', '?')))+row('Light', s.get('light'))+row('Into the next', s.get('join'))+row('Sound', ', '.join('%s (at %.2f s)' % (h['name'], s['start']+h['t']) for h in so.get('hits', [])))+row('Voice', so.get('voice') if so.get('voice') not in (None, 'none') else '')+row('Music', so.get('music'))+row('Things', ', '.join(s.get('items', []))), E(s['id']))
    items = ''.join('<tr><th scope="row">%s</th><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(E(say(i.get(k, ''))) for k in ('name', 'level', 'size', 'moves', 'materials', 'references', 'source')) for i in P.get('items', []))
    brief = ''.join('<dt>%s</dt><dd>%s</dd>' % (E(k.replace('_', ' ').capitalize()), E(P.get('brief', {}).get(k) or 'MISSING')) for k in BRIEF)
    warn = '<section class="warn"><h2>Still missing</h2><ul>%s</ul></section>' % ''.join('<li>%s</li>' % E(m) for m in missing) if missing else ''
    plan = '<section><h2 class="big">Map from above</h2><div class="map">%s</div></section>' % drawing(P['map'], 100, 60) if P.get('map') else ''
    return TEMPLATE % dict(title=E(P.get('title', 'Storyboard')), facts='%g seconds, %d scenes, %s x %s, %g pictures a second%s' % (T, len(S), *P.get('size', ['?', '?']), P.get('fps', 24), ', %g beats a minute' % P['bpm'] if P.get('bpm') else ''), goal=E(P.get('brief', {}).get('goal')), bars=bars, beds=beds, hits=hits, cards=cards, items=items, brief=brief, warn=warn, plan=plan, n=len(S))

TEMPLATE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s</title>
<style>
:root{--paper:#f4f1ea;--ink:#1b1d1f;--soft:#5d6166;--line:#cfc9bc;--card:#fffdf8;--a:#c2410c;--sky:#dfe5e8;--ground:#b9bfae;--box:#8d97a0;--on:#fff}
@media(prefers-color-scheme:dark){:root{--paper:#14171a;--ink:#ece8df;--soft:#a3a8ac;--line:#343a40;--card:#1c2125;--a:#fb8a4c;--sky:#2a333b;--ground:#39423a;--box:#56626c;--on:#14171a}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 Charter,"Bitstream Charter",Cambria,Georgia,serif;padding:0 clamp(16px,4vw,56px) 110px}
h1,h2,.time,.bar,.bed,button,th,dt,footer{font-family:"Avenir Next Condensed","Bahnschrift","Roboto Condensed","Arial Narrow",sans-serif}
header{padding:44px 0 20px}h1{font-size:clamp(38px,7vw,84px);line-height:.95;margin:0 0 12px;letter-spacing:-.01em}header p{margin:0;max-width:62ch;font-size:19px}header .facts{color:var(--soft);margin-top:8px;font-size:16px}
.track{position:sticky;top:0;background:var(--paper);padding:12px 0 14px;z-index:2;border-bottom:1px solid var(--line)}.row{position:relative;height:38px}.bar{position:absolute;top:0;bottom:0;background:var(--box);color:#fff;border-right:2px solid var(--paper);text-decoration:none;padding:7px 8px;overflow:hidden;font-size:18px}
.bar.ok{background:#2f7d4f}.bar.change{background:var(--a)}.bed,.hits{position:relative;height:18px;margin-top:4px}.bed i,.hits i{position:absolute;top:0;bottom:0;font-style:normal;font-size:13px;line-height:18px;padding:0 6px;overflow:hidden;white-space:nowrap;background:var(--sky);border-radius:9px}.hits i{background:linear-gradient(90deg,var(--a),transparent);border-radius:0;padding:0}
article{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:clamp(16px,3vw,40px);padding:34px 0;border-bottom:1px solid var(--line);scroll-margin-top:120px}
@media(max-width:820px){article{grid-template-columns:minmax(0,1fr)}}.frame,.map{background:var(--sky);line-height:0;align-self:start}.map{max-width:820px}.frame svg,.map svg{width:100%%;height:auto;display:block}
.ground{fill:var(--ground)}.box{fill:var(--box)}.hero{fill:var(--a)}.light{fill:#ffd873}.person{fill:var(--ink)}.move{stroke:var(--ink);stroke-width:.7;fill:none;stroke-dasharray:2 1.2}svg text{font:600 3px "Avenir Next Condensed","Arial Narrow",sans-serif;fill:var(--ink)}svg .hero+text{fill:var(--on)}
.text h2{font-size:30px;line-height:1.05;margin:0}.text h2 b{color:var(--a);margin-right:6px}.time{color:var(--soft);margin:2px 0 10px}dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;margin:14px 0}dt{color:var(--soft)}dd{margin:0}
.say{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}button{font-size:18px;padding:9px 18px;border:1.5px solid var(--ink);background:transparent;color:var(--ink);border-radius:3px;cursor:pointer}button[aria-pressed=true]{background:#2f7d4f;border-color:#2f7d4f;color:#fff}button[data-v=Change][aria-pressed=true]{background:var(--a);border-color:var(--a)}
.say input{flex:1 1 180px;font:inherit;padding:9px 12px;border:1.5px solid var(--line);background:var(--card);color:var(--ink);border-radius:3px}:focus-visible{outline:3px solid var(--a);outline-offset:2px}
section{padding:34px 0;border-bottom:1px solid var(--line)}.big{font-size:34px;margin:0 0 14px}.scroll{overflow-x:auto}table{border-collapse:collapse;min-width:760px;width:100%%}th,td{text-align:left;vertical-align:top;padding:9px 14px 9px 0;border-top:1px solid var(--line)}thead th{color:var(--soft);font-weight:400}
.warn{border-left:6px solid var(--a);padding:18px 22px;margin:24px 0}.warn h2{margin:0 0 6px}footer{position:fixed;left:0;right:0;bottom:0;background:var(--ink);color:var(--paper);display:flex;gap:18px;align-items:center;justify-content:space-between;padding:12px clamp(16px,4vw,56px);font-size:20px}footer button{border-color:var(--paper);color:var(--paper)}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><marker id="tip" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" fill="currentColor"/></marker></defs></svg>
<header><h1>%(title)s</h1><p>%(goal)s</p><p class="facts">%(facts)s</p></header>
<div class="track"><div class="row">%(bars)s</div><div class="hits" aria-hidden="true">%(hits)s</div>%(beds)s</div>
%(warn)s<main>%(cards)s</main>
%(plan)s<section><h2 class="big">Things to build</h2><div class="scroll"><table><thead><tr><th>Thing</th><th>How important</th><th>Real size</th><th>Moving parts</th><th>Materials</th><th>Photos and drawings</th><th>From</th></tr></thead><tbody>%(items)s</tbody></table></div></section>
<section><h2 class="big">What we agreed</h2><dl>%(brief)s</dl></section>
<footer><span id="count" role="status">0 of %(n)d scenes OK</span><button type="button" id="copy">Copy my answer</button></footer>
<script>
const cards=[...document.querySelectorAll('article')],count=document.getElementById('count'),val=a=>a.querySelector('[aria-pressed=true]')?.dataset.v||'';
const show=()=>{cards.forEach((a,i)=>document.querySelectorAll('.bar')[i].className='bar '+val(a).toLowerCase());count.textContent=cards.filter(a=>val(a)=='OK').length+' of '+cards.length+' scenes OK'};
document.querySelectorAll('.say button').forEach(b=>b.onclick=()=>{const on=b.getAttribute('aria-pressed')=='true';b.parentNode.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed','false'));b.setAttribute('aria-pressed',String(!on));show()});
document.getElementById('copy').onclick=async e=>{const t='My answer to the storyboard "'+document.title+'":\\n'+cards.map(a=>'Scene '+a.dataset.id+': '+(val(a)||'no answer')+(a.querySelector('input').value?' - '+a.querySelector('input').value:'')).join('\\n');try{await navigator.clipboard.writeText(t);e.target.textContent='Copied. Paste it into the chat'}catch(_){prompt('Copy this text and paste it into the chat:',t)}};
</script></html>"""

if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if a[:2] != '--']
    if not A: sys.exit(__doc__)
    P = json.load(open(A[0], encoding='utf8')); miss = problems(P)
    for m in miss: print('  missing:', m)
    if miss and '--draft' not in sys.argv: sys.exit('%d things are missing. Fill them in, or write the page anyway with --draft' % len(miss))
    out = os.path.splitext(os.path.abspath(A[0]))[0]+'.html'; open(out, 'w', encoding='utf8', newline='\n').write(page(P, miss)); print('%d scenes, %g seconds: %s' % (len(P['scenes']), P['scenes'][-1]['start']+P['scenes'][-1]['length'], out))
