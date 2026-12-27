# 4. Use the sound

Everything you hear in the film lies open in [4_sound](../4_sound): the finished mix, every part of it, 117 recordings made for this film, the songs, the radio calls.

- [Listen to everything](#listen-to-everything)
- [Which file for what](#which-file-for-what)
- [Loudness](#loudness)
- [Change the mix](#change-the-mix)
- [Use the effects in a game](#use-the-effects-in-a-game)
- [Order new sounds or a new song](#order-new-sounds-or-a-new-song)
- [New radio voices](#new-radio-voices)
- [Ten rules we paid for](#ten-rules-we-paid-for)
- [Who owns what](#who-owns-what)

---

## Listen to everything

Double-click `4_sound/listen.html`. Your browser opens one page with a play button for the mixes, the songs, the radio calls and every effect. It works without internet, on Windows, Linux and Mac.

## Which file for what

| I need | Take |
|---|---|
| The film for television, computer, cinema room | `1_video/carrier_strike_speakers.mp4` |
| The film for headphones. Jets fly round your head | `1_video/carrier_strike_headphones.mp4` |
| Only the sound, for another cut | `4_sound/mix/film_stereo.wav` or `film_headphones.wav` |
| The film without song, to put your own music in | `4_sound/mix/film_no_song.wav` |
| One part alone | `4_sound/mix/effects_only.wav`, `radio_only.wav`, `song_only.wav` |
| Sound all around and above (7.1.4), for a studio | `4_sound/mix/film_714.wav`, 12 channels: FL FR FC LFE BL BR SL SR TFL TFR TBL TBR |
| The song alone, 96 s | `4_sound/music/whole_song.wav` |
| A long song for a game, 2 min 46 s | `4_sound/music/long_song_for_the_game.wav` |
| Songs that were not taken | `4_sound/music/other_takes` |

The files in `mix` are 98 seconds long: two seconds more than the film, so that the last note can ring out. The two files with `96s` in the name are cut to the length of the film.

**Film without song, in one line:**

```
ffmpeg -i 1_video/carrier_strike_speakers.mp4 -i 4_sound/mix/film_no_song.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -t 96 film_without_song.mp4
```

## Loudness

Measured with the usual scale (LUFS, higher = louder; range = distance between quiet and loud moments).

| | Loudness | Range | Highest peak |
|---|---|---|---|
| Loudspeakers | −11.9 | 3.7 | −0.7 dB |
| Headphones | −12.0 | 4.0 | −1.0 dB |
| Without song | −14.9 | 5.6 | −0.6 dB |
| Effects alone | −16.9 | 8.1 | |
| Radio alone | −16.9 | 6.6 | |
| Song alone | −14.6 | 4.5 | |
| 7.1.4 | −15.4 | 3.3 | |

- **The film is louder and flatter than we planned.** The plan was −14 with a range of 7 or more. The rock song fills nearly every second. If you want more air, make the song softer (see below), not the whole film.
- **Video platforms** turn loud films down by themselves, most of them to about −14. You lose nothing, but you also win nothing by being louder.
- **Quieter version for television**, picture untouched, in two seconds:

```
ffmpeg -i 1_video/carrier_strike_speakers.mp4 -c:v copy -af volume=-4dB -c:a aac -b:a 320k quieter.mp4
```

That gives −16.0 with peaks at −4.8 dB.

## Change the mix

All times and levels stand in two files. After every change: `python 6_code/run/06_make_sound.py` (2 minutes), then `python 6_code/run/07_finish_film.py` (it only changes the sound track).

| I want | File | Place |
|---|---|---|
| More song, less noise | [sound3d.py](../6_code/sound/sound3d.py) | `TRIM = dict(FX=-4.5, Sea=-4., Radio=-2., Music=0.)`: for example `Music=-3.` |
| Song down for one moment | [mission_sound.py](../6_code/sound/mission_sound.py) | `MUSIC`: pairs (second, dB). `T0` is second 42 of the film |
| Radio call earlier, later | [sound3d.py](../6_code/sound/sound3d.py) `RADIO`, [mission_sound.py](../6_code/sound/mission_sound.py) `LINES` | Film seconds in the first, mission seconds (film − 42) in the second |
| One call louder | `LIFT` and `UPS` in the same files | dB |
| Another recording for a sound | The line that starts with `hit(`, `bed(`, `rush(` or `fly(` | Name of the file without `.wav` |
| Remove a sound | The same line | Put `#` in front of it |

**The words in the code**

| Word | What it does |
|---|---|
| `bed` | A long recording that runs under everything and never stops: sea, wind, rain |
| `hit` | One event at one moment. The code knows from `when.json` where the blow is in the recording and puts exactly that point on the picture |
| `rush` | Something that sweeps past the camera |
| `fly` | A thing that moves. Its place comes from the real flight path, 200 times a second: direction, distance, and the pitch that falls when it has passed |
| `boom` | Only for the bass loudspeaker of the 7.1.4 version |

**Mixing again without a change** gives the first 46 seconds a tiny bit different from the film, never more than 0.2 dB. The film was mixed on 26 December, and six ship scenes got new camera paths afterwards, so the 3D places moved by centimetres. From second 46 on, every sample is the same.

After mixing, the script checks itself and stops when something is wrong: radio calls must not overlap, the moment before the blast must be 20 dB quieter than the blast, the length must fit. Then it prints the loudness. The line `offset 0.0 ms` in the film test means that sound and picture still fit exactly.

**By hand:** open `5_projects/carrier_sound/carrier_sound.scraft` in SoundCraft. 71 tracks with real names (Catapult, Missile 1, Shock wave, Rain glass, Sea wind ...), one group each for effects, sea, radio and music, and a marker for every shot. Work on a copy, because the script writes the project new.

## Use the effects in a game

| Folder | What | Format |
|---|---|---|
| [effects/made_by_astra](../4_sound/effects/made_by_astra) | 117 recordings, 22 minutes: jets, burners, catapult, sea, waves, wind, rain, thunder, missiles, flares, bomb, explosions, falling rubble, fire, landing | WAV 48 kHz stereo, up to 60 s |
| `effects/from_recordings` | 33 sounds from free recordings: engine loops, horn, alarm, chains, boots, steam, helicopter, tractor | WAV 48 kHz, most of them mono |
| [waves](../4_sound/waves/README.md) | Not online, the page says why | |

1. **Put the blow on the event.** [when.json](../4_sound/effects/made_by_astra/when.json) says at which second of the file the hit comes: `"cat_launch_2": 1.07`. Start the file 1.07 seconds before the catapult fires, or jump to 1.07 when you cannot know the event before.
2. **Change every repetition a little.** Most hits have two to four versions (`m_thunder_crack_1`, `_2`). Take one by chance, never the same twice, and change pitch by ±3 % and loudness by ±2 dB.
3. **Mono for things with a place, stereo for the surroundings.** Mix `fly_...`, `m_missile_...` and `hit_...` down to one channel when you hang them on a 3D object. Leave `bed_...` and rain in stereo and do not place them.
4. **Distance takes away the high notes, not only the loudness.** A low-pass that closes from 20 kHz near you to about 1 kHz at 2 km does more than any volume curve. Beyond 100 m, let the sound come late: 343 metres need one second.
5. **Loops:** files with `_loop` in the name repeat without a gap. The `bed_...` files are 60 seconds long and not cut as loops: lay the end over the beginning for 5 seconds.
6. **Memory:** the beds as streamed Ogg at about 128 kbit/s, the hits loaded and unpacked. All 117 files as Ogg need about 21 MB instead of 239.

What every file was ordered as, with the marks of the generator: [prompts.md](../4_sound/effects/made_by_astra/prompts.md), [mission_prompts.md](../4_sound/effects/made_by_astra/mission_prompts.md), [storm_prompts.md](../4_sound/effects/made_by_astra/storm_prompts.md).

**The long song as game music:** 160 beats a minute, so one bar lasts exactly 1.5 seconds. Change between calm and fight only at a multiple of 1.5 seconds and nobody hears the cut.

## Order new sounds or a new song

Astra 6.3 generates sounds and songs through the Codex program in the terminal. It needs an OpenAI account with that model.

**1. Write the order into a file `order.md`** in an empty folder. This shape worked every time:

```markdown
# Order: three waves for an aircraft carrier film

Make the sounds below with your sound generator. They must sound like the best location recordings of a feature film: real, close, strong, full bass, natural air.

Never in any file: music, voices, breathing, synthetic or video game sounds, clicks, a fade at the start.

Write every file into `out/` as WAV, 48 kHz, 24 bit, stereo, highest peak at -1 dBFS.

| file | length | what |
|---|---|---|
| wave_1 | 8 s | A huge wave breaks over a steel bow. Dull blow 0.40 s after the start, then heavy spray falls on steel for five seconds. |

Make at least two takes of each, listen to them, give marks out of ten for "real" and "strong", keep the best. Write `report.md` with the marks and the weak points, honestly.
```

**2. Start it.** About 30 sounds or three songs take 10 to 25 minutes.

```
codex exec --ignore-user-config --skip-git-repo-check -m gpt-6.3-astra -s workspace-write -c sandbox_workspace_write.network_access=true -c model_reasoning_effort=medium -C . -o last.md "Read the file order.md in this folder and do what it says."
```

**3. Use it.** Copy the file into `4_sound/effects/made_by_astra`, write the second of its hit into `when.json`, and name it in a `hit(...)` line.

**What makes an order good**

- Give every sound a length, a moment for the blow in seconds, and one sentence of picture: where the microphone stands, what happens first, what happens after.
- Name what must *not* be in it. Without this you get voices, whispers and music.
- For a song: tempo, style in words a band would use, and a table with the exact second of every accent. Ours came back on the beat within a few milliseconds. Order it without a singer (the word is *instrumental*).
- Ask for an honest report. It told us itself which takes were weak.
- One piece can be 180 seconds long at most.
- **Send only written orders.** Do not upload the finished film or its song to any service, unless the owner of the project says so. That is the rule of this project.

The orders we used are worth copying: [prompts_ship_song.md](../4_sound/music/prompts_ship_song.md), [prompts_mission_song.md](../4_sound/music/prompts_mission_song.md).

## New radio voices

The calls were spoken by library voices of ElevenLabs.

1. Write **short** calls: two to seven words, as in real radio. Put several into one order with pauses between them, that is cheaper and the voice stays the same person.
2. Choose a different voice for each role and stay with it: leader, second jet, tower, deck.
3. Put the take into `4_sound/radio/takes`. Cut it in [voices.py](../6_code/sound/voices.py): name of the call, take, start and end of every phrase.
4. The radio sound (narrow band, slight distortion, click) is added while mixing. Do not order "radio voice", or you get it twice.
5. **No narrator.** The first film had one. It was the first thing the viewer wanted gone.

Never imitate the voice of a real person.

## Ten rules we paid for

1. **The sea never stops.** One long recording under everything. If the water starts again at every cut, the film falls apart.
2. **Every sound rings out to its end**, also across a cut. Cutting tails is the fastest way to sound cheap.
3. **A sound may start before its picture.** A radio call across the cut ties two scenes together.
4. **Silence is the loudest effect.** 0.6 seconds of nearly nothing before the bomb hits make the explosion twice as big: −32 LUFS, then −8.
5. **Real recordings and generated sounds together** beat each of them alone.
6. **Guitars and jets live at the same height.** Take 2 to 4 dB out of the noises between 400 Hz and 2.5 kHz where the guitars bite. Louder does not help.
7. **Cut the film to the song, not the song to the film.** Every cut on a beat: 160 beats a minute, 0.375 seconds each.
8. **A sound needs a reason in the picture.** Whispers, risers and mystery noises were all thrown out.
9. **Measure, because ears get tired:** loudness, peaks, gaps, offset. The numbers found a radio group that was silent in the 3D mix (−100 dB), and a bass channel that disappears when 7.1.4 is turned into stereo.
10. **Then listen anyway.** A sound can have perfect numbers and still be wrong.

## Who owns what

| Part | From | What you must do |
|---|---|---|
| Effects made by Astra, both songs, long song | Generated with OpenAI's sound tool on the owner's account | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use and change them, also in things you sell, and name this project |
| Radio calls | ElevenLabs library voices | For films, videos and games. Not for copying a voice, not as part of a sound collection |
| `effects/from_recordings`, `recordings` | Free recordings of real people | **Name them**, see [CREDITS.md](../CREDITS.md) |

If you take a file from `from_recordings` into your game, its line from the credits must come along. For the files made by Astra this project is enough.
