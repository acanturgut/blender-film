"""Reproduce the session's credits and measured delivery notes."""
from pathlib import Path

CREDITS="""# Shear Pin

Original instrumental composition, arrangement, sample editing and mix by OpenAI Codex for this film and game. The two edits use the same original riff and hook.

## Recordings

- Hegel Emmanuel Pedroza Villalobos, Termeh Taheri, Wallace Abreu, Ryan Corey and Iran R. Roman (2025). [Guitar-TECHS — An Electric Guitar Dataset Covering Techniques, Musical Excerpts, Chords and Scales Using a Diverse Array of Hardware](https://zenodo.org/records/14963133). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The P1 and P2 direct guitar recordings were excerpted, tuned, resampled, combined as strums, re-amped and mixed. The playing includes palm mutes, bends, vibrato and harmonics.
- Wilkinson Audio. [Naked Drums](https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums), SFZ mapping and FLAC conversion by kinwie. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The Yamaha Recording Custom kit, snare and cymbal microphone recordings were selected by articulation, velocity and take, then sequenced, balanced, resampled, equalised and compressed.
- Karoryfer Lecolds / Karoryfer Samples (2014). [Growlybass](https://github.com/sfzinstruments/karoryfer.growlybass). [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Direct Squier Jazz Bass sustain, staccato and release recordings were excerpted, tuned and mixed with a driven preamp return.

## Processing

Neural Amp Modeler community, [NAM_models collection maintained by pelennor2170](https://github.com/pelennor2170/NAM_models), [GNU GPL v3](https://www.gnu.org/licenses/gpl-3.0.html). The following captures were used as processing tools. Their model files remain in the source library.

"""

def write_notes(out,result,used):
    models=sorted(Path(s).stem for s in used if s.endswith('.nam'))
    (out/'CREDITS.md').write_text(CREDITS+''.join(f'- {model}\n' for model in models))
    f,g=result['film'],result['game']
    r=f['recognition']
    a,b=r['film_cut'],g['recognition']['song_full']
    fm,gm=f['mix'],g['mix']
    def voice(q):
        return max(q[k][1] for k in ('singing','choir_singing','whispering','speech','humming','breathing'))
    def mean(k,m):
        return f'{r[k][m][0]:.2f}'
    def hear(q):
        t=q['hear_1s']
        return t.split('>>> VOICE:')[-1].strip().replace('; ', ', ') if '>>> VOICE:' in t else 'no voice flag above 0.08'
    report=f"""# Shear Pin

160 BPM, straight eighths, open E. Two muted strikes leave the backbeat exposed. The offbeat G and A chords return as a longer D and a B♭–A snap. The launch hook bends D up to E, repeats a clipped double stop, curls G and ends on a pinch harmonic.

| Master | Time | Integrated | True peak | Guitar mean | Synth mean | Keyboard mean | Highest voice class |
|---|---:|---:|---:|---:|---:|---:|---:|
| Film | {f['seconds']:.3f} s | {fm['LUFS']:.1f} LUFS | {fm['dBTP']:.1f} dBTP | {a['guitar'][0]:.2f} | {a['synthesizer'][0]:.2f} | {a['keyboard_musical'][0]:.2f} | {voice(a):.2f} |
| Game | {g['seconds']:.3f} s | {gm['LUFS']:.1f} LUFS | {gm['dBTP']:.1f} dBTP | {b['guitar'][0]:.2f} | {b['synthesizer'][0]:.2f} | {b['keyboard_musical'][0]:.2f} | {voice(b):.2f} |

FFmpeg ebur128 measured both masters. The macOS judge used 2 s windows. The voice column takes the highest singing, choir, whisper, speech, humming or breathing score. The 1 s hear check returned {hear(a)} for the film and {hear(b)} for the game.

| Film stem | Electric guitar | Synth | Keyboard | Piano |
|---|---:|---:|---:|---:|
| Guitars | {mean('film_guitars','electric_guitar')} | {mean('film_guitars','synthesizer')} | {mean('film_guitars','keyboard_musical')} | {mean('film_guitars','piano')} |
| Lead player | {mean('film_lead','electric_guitar')} | {mean('film_lead','synthesizer')} | {mean('film_lead','keyboard_musical')} | {mean('film_lead','piano')} |

Drum kit and drum means were {mean('film_drums','drum_kit')} and {mean('film_drums','drum')}. Numbers reflect classifier estimates. All sounds came from edited instrument recordings. These are assembled performances, with a natural guitar harmonic faded up for the feedback sound. Growlybass provides a hard attack but its documentation does not identify the picking method of every note.

## Editing

Sum the five `stems/` files at unity for the pre-master. Its sample peak is {f['premaster_sample_peak_dbfs']:.2f} dBFS. The lead player also plays right-channel rhythm between spotlight cues. For separate control, **replace** both guitar stems with the two files in `alternate/`. The spotlight, including echoes, is silent in every specified radio window. Only pickup noise and the harmonic remain at 18.375 s until the two snare pickups. The hits at 30 s lead to the last E at 31.500 s.

The largest scheduled film offset at a picture cue was {f['checks']['max_sync_offset_ms']:.2f} ms. Across both edits, {sum(t['checks']['held_centers_checked'] for t in (f,g))} held-note centres measured within {max(t['checks']['max_abs_cents'] for t in (f,g)):.2f} cents on isolated takes. Bends, slides and vibrato move around the targets. All complete mix bars have distinct PCM within each edit. I checked the written bars, waveforms and recogniser results without a speaker audition.

## Rebuild

Run `/usr/bin/python3 build_song.py ../../work/song_sources` beside these sources on the supplied Mac. The root must contain `rock/`, `song/` and `hear/`. The build compiles the bundled C sources in a temporary directory, prints 48 kHz stereo PCM24 and runs the checks. The score uses zero-based beats. During the breakdown the grid guides bass and drums, and the guitar events show when the players return.
"""
    (out/'report.md').write_text(report)
