# Shear Pin

160 BPM, straight eighths, open E. Two muted strikes leave the backbeat exposed. The offbeat G and A chords return as a longer D and a B♭–A snap. The launch hook bends D up to E, repeats a clipped double stop, curls G and ends on a pinch harmonic.

| Master | Time | Integrated | True peak | Guitar mean | Synth mean | Keyboard mean | Highest voice class |
|---|---:|---:|---:|---:|---:|---:|---:|
| Film | 34.000 s | -10.1 LUFS | -1.3 dBTP | 0.83 | 0.15 | 0.20 | 0.04 |
| Game | 183.600 s | -9.8 LUFS | -1.1 dBTP | 0.80 | 0.15 | 0.20 | 0.10 |

FFmpeg ebur128 measured both masters. The macOS judge used 2 s windows. The voice column takes the highest singing, choir, whisper, speech, humming or breathing score. The 1 s hear check returned no voice flag above 0.08 for the film and singing 0.10 at 122.0s, speech 0.09 at 143.0s for the game.

| Film stem | Electric guitar | Synth | Keyboard | Piano |
|---|---:|---:|---:|---:|
| Guitars | 0.79 | 0.11 | 0.14 | 0.04 |
| Lead player | 0.75 | 0.16 | 0.18 | 0.06 |

Drum kit and drum means were 0.76 and 0.75. Numbers reflect classifier estimates. All sounds came from edited instrument recordings. These are assembled performances, with a natural guitar harmonic faded up for the feedback sound. Growlybass provides a hard attack but its documentation does not identify the picking method of every note.

## Editing

Sum the five `stems/` files at unity for the pre-master. Its sample peak is -2.73 dBFS. The lead player also plays right-channel rhythm between spotlight cues. For separate control, **replace** both guitar stems with the two files in `alternate/`. The spotlight, including echoes, is silent in every specified radio window. Only pickup noise and the harmonic remain at 18.375 s until the two snare pickups. The hits at 30 s lead to the last E at 31.500 s.

The largest scheduled film offset at a picture cue was 2.25 ms. Across both edits, 1260 held-note centres measured within 2.43 cents on isolated takes. Bends, slides and vibrato move around the targets. All complete mix bars have distinct PCM within each edit. I checked the written bars, waveforms and recogniser results without a speaker audition.

## Rebuild

Run `/usr/bin/python3 build_song.py ../work/song_sources` beside these sources on the supplied Mac. The root must contain `rock/`, `song/` and `hear/`. The build compiles the bundled C sources in a temporary directory, prints 48 kHz stereo PCM24 and runs the checks. The score uses zero-based beats. During the breakdown the grid guides bass and drums, and the guitar events show when the players return.
