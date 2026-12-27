"""Mixes the whole sound of the film new -> 8_work/7_new_sound (stereo, headphones, 7.1.4, parts, SoundCraft project). The finished mix in 4_sound/mix stays until 10_use_new_results.py.
python 6_code/run/06_make_sound.py
Order of things: radio lines 4_sound/radio, effects 4_sound/effects, song 4_sound/music; times and loudness in 6_code/sound/sound3d.py (first 42 s) and mission_sound.py (from 42 s on)"""
from helpers import *
if sys.argv[1:]: usage()
need('ffmpeg', 'ffprobe', 'soundcraft-cli', 'sound')
run('sound', [PY, '-W', 'ignore', '6_code/sound/mission_sound.py'])
print('new sound in %d s: 8_work/7_new_sound/film_headphones.wav     Its numbers: %s/log_sound.txt' % (time.time()-BEGIN, LOGS))
