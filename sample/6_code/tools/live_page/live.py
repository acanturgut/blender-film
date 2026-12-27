"""Live page while the film is drawn, only for this computer: the newest pictures, every picture of the film as one line in its real colours, what is done and when it will be ready.
python 6_code/tools/live_page/live.py [port]          then open http://localhost:8123
It only reads the picture folders. Small copies and the colours of the bar lie in 8_work/temporary/live_page. The first start needs a few minutes until all lines are there."""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); from folders import HERE; from computer import needs, gentle, power; needs('blender python')          # HERE: the project folder
import http.server, json, re, threading, time, numpy as np, OpenImageIO as oiio
PAGE = os.path.dirname(os.path.abspath(__file__))+'/index.html'; PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8123; sys.argv = sys.argv[:1]; W = HERE+'/8_work/'; KEPT = W+'temporary/live_page'; os.makedirs(KEPT+'/p', exist_ok=True)
import grade as G, isle_post as I, to_do, scene_map as M
from layout import CUT
LEN = {1: 144, 9: 108, 2: 108, 7: 90, 8: 234, 12: 63, 13: 1056, 14: 105}; ORDER = [(k, f) for k in (*CUT, 12, 13, 14) for f in range(LEN.get(k, 54))]; N = len(ORDER)
assert N == 2232 and ORDER[1008] == (12, 0) and ORDER[2127] == (14, 0)
NAME = ['s%d_%04d' % q for q in ORDER]; JOIN = ['s13_%04d' % (f+63) if k == 13 else '' for k, f in ORDER]          # joined island pictures carry the number of the mission picture, clean ones count from 0
ISLE = np.array([k == 13 for k, f in ORDER]); SHIP = {n for n, q in zip(NAME, ISLE) if not q}
TIME, BAR = np.zeros(N, np.uint32), np.zeros((N, 12, 3), np.uint8); KEEP = KEPT+'/bar.npz'
if os.path.exists(KEEP):
    with np.load(KEEP) as z: TIME[:] = z['t']*np.array([os.path.exists(KEPT+'/p/%04d.jpg' % i) for i in range(N)]); BAR[:] = z['b']
def files(d, pat=r'(s\d+_\d{4})\.exr'): r = re.compile(pat); return {m[1]: e.stat().st_mtime for e in os.scandir(W+d) if (m := r.fullmatch(e.name))} if os.path.isdir(W+d) else {}
def small(i, path):
    """a picture at half size with the film colours, and its colours from top to bottom for the bar"""
    k, f = ORDER[i]; x = oiio.ImageBuf(path).get_pixels(oiio.FLOAT)[..., :3]; assert x.shape[:2] == (804, 1920), x.shape
    x = np.nan_to_num(x).clip(0, 30).reshape(402, 2, 960, 2, 3).mean((1, 3)); L = dict(ev=I.EV, wb=5600) if k == 13 else G.LOOK.get(k, dict(ev=((0, .75),), wb=5600)); t = (f+63*(k == 13))/24
    y = x*2**float(np.interp(t, *zip(*L['ev'])))*G.white(L['wb'])*.86; y = ((y*(2.51*y+.03))/(y*(2.43*y+.59)+.14)).clip(0, 1)**(1/2.2); y = (y*255+.5).astype(np.uint8); p = KEPT+'/p/%04d.jpg' % i
    s = oiio.ImageSpec(960, 402, 3, 'uint8'); s.attribute('Compression', 'jpeg:88'); o = oiio.ImageOutput.create(p); assert o.open(p+'.new.jpg', s) and o.write_image(np.ascontiguousarray(y)) and o.close(); os.replace(p+'.new.jpg', p); BAR[i] = [b.mean((0, 1)) for b in np.array_split(y, 12)]
def work():
    while True:
        F, P, C, R = files('1_raw_ship_pictures'), files('4_plates'), files('3_island_joined'), files('2_raw_island_pictures', r'(i\d{4})\.exr'); jobs = []
        for i, n in enumerate(NAME):          # the newest clean picture that is not older than what Blender drew; a ship picture is shown before it is cleaned too
            raw = R.get('i'+JOIN[i][4:], 0) if ISLE[i] else F.get(n, 0); L = [(q.get(m, 0), d+'/'+m) for q, m, d in ((P, n, '4_plates'), (C, JOIN[i], '3_island_joined')) if q.get(m, 0) >= raw]+([] if ISLE[i] else [(raw, '1_raw_ship_pictures/'+n)]); t, d = L[0] if L and L[0][0] else max(L, default=(0, ''))
            if not t: TIME[i] = 0          # not there yet, or taken away to be drawn again
            elif int(t) != TIME[i] and time.time()-t > 2: jobs.append((t, i, W+d+'.exr'))
        for t, i, p in sorted(jobs, reverse=True)[:30]:
            try: small(i, p); TIME[i] = int(t)
            except Exception as e: print(p, e, flush=True)
        if jobs: np.savez(KEEP[:-4]+'_new.npz', t=TIME, b=BAR); os.replace(KEEP[:-4]+'_new.npz', KEEP)
        time.sleep(.2 if len(jobs) > 30 else 3)
def state():
    now = time.time(); A = [max(to_do.age(to_do.raw(*q)), to_do.age(to_do.clean(*q))) for q in ORDER]; F, Q = ([t for t, i in zip(A, ISLE) if i == w and t] for w in (False, True)); a, c = np.where(ISLE, 0, TIME), np.where(ISLE, TIME, 0); C, left, film = sum(0 < max(to_do.age(to_do.clean(k, f)), to_do.age(to_do.joined(f))) >= to_do.age(to_do.raw(k, f)) for k, f in ORDER if k == 13), 0, W+'6_new_film/carrier_strike_headphones.mp4'
    for t, n in ((sorted(F), len(SHIP)), (sorted(Q), int(ISLE.sum()))): k = t[-31:]; left = max(left, (n-len(t))*((k[-1]-k[0])/(len(k)-1) if len(k) > 5 and now-k[-1] < 1200 else 25))          # seconds a picture, from the last thirty
    cable, left_ = power(); late = to_do.clips(); clip = max((os.path.getmtime(W+'5_clips/shot_%d.mov' % k) for k in (*CUT, 12, 13, 14) if os.path.exists(W+'5_clips/shot_%d.mov' % k)), default=0)
    return dict(total=N, all=len(F)+C, loaded=int((TIME > 0).sum()), ship=[len(F), len(SHIP)], mission=[len(Q), int(ISLE.sum())], joined=[C, int(ISLE.sum())], light=[14-len(late), 14], cut=not late and clip > 0 and (os.path.getmtime(film) > clip if os.path.exists(film) else to_do.age(HERE+'/1_video/carrier_strike_headphones.mp4') > clip),
        eta=time.strftime('%H:%M', time.localtime((now+left+420)//600*600)) if left else '', battery=100 if left_ is None else left_, cable=cable, still=int((now-max(F+Q+[0]))/60), newShip=int(a.argmax()), newMission=int(c.argmax()), scenes=[[M.START[n-1], t[0]+t[1:].lower()] for n, _, t, _ in M.SCENES if M.START[n-1] < N])
class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        p = s.path.split('?')[0]; c = 'application/octet-stream'
        if p == '/': b, c = open(PAGE, 'rb').read(), 'text/html; charset=utf-8'
        elif p == '/state': b, c = json.dumps(state()).encode(), 'application/json'
        elif p == '/bar': b = TIME.tobytes()+BAR.tobytes()
        elif re.fullmatch(r'/p/\d{4}\.jpg', p) and os.path.exists(KEPT+p): b, c = open(KEPT+p, 'rb').read(), 'image/jpeg'
        else: return s.send_error(404)
        s.send_response(200); s.send_header('Content-Type', c); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'max-age=86400' if c == 'image/jpeg' else 'no-store'); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
if __name__ == '__main__': gentle(12); threading.Thread(target=work, daemon=True).start(); print('http://localhost:%d' % PORT, flush=True); http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Page).serve_forever()
