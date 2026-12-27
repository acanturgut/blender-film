"""Postproduction, step 3: the cut in FilmCraft. Fourteen clips on the beat, joined by camera flights: eleven from the ship, then the strike mission (climb, island, landing); three seconds of black at the end, in which sea and guitars ring out, the SoundCraft mix under it
python 6_code/post_production/edit.py [clips=<folder with shot_<k>.mov>] [sound=<folder with film_stereo.wav>] [out=<folder>] [project=1: only the project]  ->  8_work/6_new_film: carrier_strike_speakers.mp4, carrier_strike_headphones.mp4, carrier_film.fcproj (opens in FilmCraft)
The sound is the new mix in 8_work/7_new_sound when there is one, else the finished one in 4_sound/mix. The finished film in 1_video stays as it is until 6_code/run/10_use_new_results.py"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import sys, os, json, subprocess
import layout; CUT = (*layout.CUT, 12, 13, 14)          # 13 comes with the displays of 6_code/post_production/screen.py: shot_13s.mov
FC, FF, FP = 'filmcraft-cli', 'ffmpeg', 'ffprobe'; FPS, FILM = 24, 2304
def sh(a): r = subprocess.run(a, capture_output=True, text=True); assert r.returncode == 0, (r.stderr+r.stdout)[-1500:]; return r.stdout
def frames(p): return int(sh([FP, '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p]).strip().strip(','))
if __name__ == '__main__':
    o = dict(q.split('=') for q in sys.argv[1:]); D = os.path.abspath(o.get('clips', HERE+'/8_work/5_clips')); V = ['%s/shot_%s.mov' % (D, '13s' if k == 13 else k) for k in CUT]; N = [frames(p) for p in V]; total = FILM; BLACK = FILM-sum(N); O = os.path.abspath(o.get('out', HERE+'/8_work/6_new_film')); TMP = HERE+'/8_work/temporary'; [os.makedirs(q, exist_ok=True) for q in (O, TMP)]; prj = O+'/carrier_film.fcproj'; X = []; do = lambda i, **p: X.append(dict(id=i, params=p)); t = 0
    S = os.path.abspath(o['sound']) if 'sound' in o else next(q for q in (HERE+'/8_work/7_new_sound', HERE+'/4_sound/mix') if os.path.exists(q+'/film_stereo.wav')); A = {'speakers': S+'/film_stereo.wav', 'headphones': S+'/film_headphones.wav'}; print('sound from', S)
    for k, a in A.items(): A[k] = a.replace('.wav', '_96s.wav'); os.path.exists(A[k]) and os.path.getmtime(A[k]) >= os.path.getmtime(a) or sh([FF, '-v', 'error', '-y', '-i', a, '-t', '%.6f' % (FILM/FPS), '-af', 'afade=t=out:st=%.3f:d=0.1' % (FILM/FPS-.1), '-c:a', 'pcm_s24le', A[k]])          # exactly as long as the picture: the longest track decides the length of the film
    do('file.newSequence', name='Carrier', width=1920, height=804, fps=FPS, sampleRate=48000, video=1, audio=1, mix='Stereo'); do('file.import', paths=V+list(A.values())); do('file.newBlackVideo', seconds=BLACK/FPS)
    open(TMP+'/edit.jsonl', 'w').write(''.join(json.dumps(x)+'\n' for x in X)); [os.remove(prj) for _ in (1,) if os.path.exists(prj)]; r = sh([FC, '--save-as', prj, 'run', TMP+'/edit.jsonl']); tree = json.loads(sh([FC, '--project', prj, 'inspect', 'project']))
    ids = {}
    def walk(q):
        if isinstance(q, dict):
            if 'item' in q and 'name' in q: ids[q['name']] = q['item']
            for v in q.values(): walk(v)
        elif isinstance(q, list): [walk(v) for v in q]
    walk(tree); X = []
    for k, p, n in zip(CUT, V, N): do('timeline.place', item=ids[os.path.basename(p)], track='V1', frame=t, insert=False, audio=False); t += n
    do('timeline.place', item=ids[next(q for q in ids if 'lack' in q)], track='V1', frame=t, insert=False); do('timeline.place', item=ids['film_stereo_96s.wav'], track='A1', frame=0, insert=False); out = {}
    open(TMP+'/edit.jsonl', 'w').write(''.join(json.dumps(x)+'\n' for x in X)); print(sh([FC, '--project', prj, '--save', 'run', TMP+'/edit.jsonl'])[-300:])
    if 'project' in o: sys.exit()
    p = TMP+'/film_picture.mp4'; print(sh([FC, '--project', prj, 'export', p, '--format', 'h264', '--settings', json.dumps(dict(bitrateMode='crf', crf=13, h264Profile='high', hardwareEncoding='off'))])[-400:]); assert frames(p) == total, (frames(p), total)
    for n, a in A.items(): q = '%s/carrier_strike_%s.mp4' % (O, n); sh([FF, '-v', 'error', '-y', '-i', p, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0', '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', q]); print(q, '%.1f MB' % (os.path.getsize(q)/1e6))
