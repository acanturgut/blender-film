"""Cuts the ElevenLabs takes in 4_sound/radio/takes into the lines of the film: python 6_code/sound/voices.py  ->  4_sound/radio/r*.wav
line: take, speed, phrases (start, end in the take) and the pauses between them"""
import os, sys; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from folders import HERE          # HERE: the project folder
import subprocess
D = HERE+'/4_sound/radio/'
LINES = {
 'r1': ('ghost_c', 1.00, (.12, 1.18), .20, (1.56, 3.01)),            # Tower, Ghost One. Flight of three, ten miles.
 'r2': ('ghost_b', 1.00, (1.17, 2.06)),                             # Mother in sight.
 'r3': ('boss_c', 1.00, (.06, 1.12), .18, (1.49, 2.45)),            # Ghost flight, Tower. Cleared for the flyby.
 'r4': ('angel_b', 1.00, (.60, 1.37), .14, (1.73, 2.40)),           # Angel six one. On station.
 'r5': ('crew_d', 1.00, (.13, 1.96)),                               # Three oh one on cat two!
 'r6': ('crew_b', 1.00, (.92, 1.73)),                               # Take tension!
 'r7': ('eryn_b', 1.00, (.09, .81), .12, (1.28, 1.86)),             # Three oh one. Good to go.
 'r8': ('boss_a', 1.00, (4.08, 4.68), .15, (4.95, 5.57)),           # Green deck. Launch 'em!
 'r9': ('crew_d', 1.00, (7.80, 8.41)),                              # All clear!
 'r10': ('eryn_b', 1.00, (3.51, 4.48), .15, (4.76, 5.43)),          # Three oh one... airborne!
 'r11': ('boss_c', 1.00, (4.69, 5.35), .15, (5.74, 7.30)),          # Good shot! Three oh one, cleared to switch.
 'r12': ('ghost_b', 1.00, (3.35, 4.23), .16, (4.40, 5.54)),                                   # Ghost flight... let's wake her up.
 'r14': ('boss_c', 1.00, (8.35, 9.56))}                             # Welcome home, Ghost.
if __name__ == '__main__':
    for n, (take, speed, *P) in LINES.items():
        f, c = [], ''
        for i, p in enumerate(P):
            if isinstance(p, tuple): f.append('[0:a]atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st=%.3f:d=0.05[a%d]' % (max(0, p[0]-.03), p[1]+.05, p[1]-max(0, p[0]-.03), i))
            else: f.append('anullsrc=r=44100:cl=mono,atrim=0:%.3f[a%d]' % (p, i))
            c += '[a%d]' % i
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', D+'takes/%s.mp3' % take, '-filter_complex', ';'.join(f)+';%sconcat=n=%d:v=0:a=1,atempo=%.3f[o]' % (c, len(P), speed), '-map', '[o]', '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', D+n+'.wav'], check=True)
