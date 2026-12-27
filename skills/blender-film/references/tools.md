# Tools, numbers, traps

- [Programs](#programs)
- [What to measure on the first day](#what-to-measure-on-the-first-day)
- [Plan the night](#plan-the-night)
- [Memory](#memory)
- [Blender: traps](#blender-traps)
- [Effects, cut, sound programs: traps](#effects-cut-sound-programs-traps)
- [ffmpeg: useful lines](#ffmpeg-useful-lines)
- [Windows, Linux, Mac with the same files](#windows-linux-mac-with-the-same-files)
- [Generated sounds, songs, voices](#generated-sounds-songs-voices)
- [Free sources and licences](#free-sources-and-licences)

All numbers were measured on a MacBook Pro M4 Pro with 48 GB shared memory and Blender 5.3. On another computer the times differ, but what is slow and what is fast stays the same. **Measure yours.**

## Programs

| Job | Program | Free |
|---|---|---|
| Models, movement, light, drawing (Cycles), simulation, game files | [Blender](https://www.blender.org) | yes |
| Read, convert, measure film and sound | [FFmpeg](https://ffmpeg.org) | yes |
| Scripts | Python with numpy and Pillow | yes |
| Glow, streaks, grain, colour | [EffectCraft](https://github.com/storytold/effectcraft) or DaVinci Resolve, or numpy | yes |
| Cut | [FilmCraft](https://github.com/storytold/filmcraft), DaVinci Resolve, or ffmpeg | yes |
| 3D sound, mix | [SoundCraft](https://github.com/storytold/soundcraft), Reaper, or numpy and ffmpeg | mostly |

The three "Craft" programs have a command line and a connection for agents (MCP). They are young. Ask before you install anything.

## What to measure on the first day

1. System, graphics card and its memory, main memory, free disk, charger.
2. One **heavy** picture in final size: the fullest scene, steam or skin close to the camera. Time, memory, size of the file.
3. The first picture after a change of materials is slow (the card translates them, up to five minutes). Measure the second one.

## Plan the night

Pictures × seconds per picture ÷ 3,600 = hours. **Add a sixth** for starts and crashes. Gigabytes per picture × pictures = disk space. Promise a time only after one complete scene is drawn and checked.

| Light samples, then noise removal | Seconds | Differs visibly from 64 samples |
|---|---|---|
| 8 | 4.4 | 2.8 % of the pixels |
| 16 | 7.7 | 1.3 % |
| 24 | 11.7 | 0.7 % |
| 32 | 16.7 | 0.3 % |
| 64 | 32 | |

So: 12 samples at half size to look, 24 for wide scenes, 32 for close ones. Draw 12 pictures in a row before you go below 24. More samples do not help against flicker from changing random numbers or missing files.

What costs most: steam, and skin and glass close to the camera. A small step back with the camera is often the best optimisation. What costs nothing to change later: everything in its own layer (sky, smoke, fire, rain, glow, colour, cut, sound).

## Memory

- One big scene needed 10 to 31 GB. **Two Blenders at once made one picture take 45 seconds instead of 8**, because the memory was full. Measure one, then decide about the second.
- A full memory gives no error. It only gets five times slower.
- Smaller: half-size textures for things far away; repeat a shape instead of copying it; leave out what no camera sees; `use_texture_cache` where your Blender has it (it saved 5 GB); the environment variable `CYCLES_CONCURRENT_STATES_MAX=1048576` (it saved 6 GB, no time lost).
- `render.use_persistent_data = True` keeps the scene loaded between two pictures: about 40 seconds saved for each.
- A PC card has its own memory. The whole scene must fit in, with 4 GB to spare. Two cards do not add up: each holds its own copy.
- Laptops: charger in, lid open, pause below 20 % battery.

## Blender: traps

| Seen | Do |
|---|---|
| Smoke or steam stands still in every picture | Blender keeps a simulation file in memory. Give every picture **a new file name** |
| It crashes about once an hour in long jobs | Every picture is its own file, a loop starts it again (`scripts/render.py`) |
| Colours look different from what the numbers say | Set the film colours (AgX) on the first day, judge only finished colours. Good fire looks bad in neutral colours |
| Textures are gone after moving the folder | Save with relative paths |
| Grass or stones jump between two parts of a job | Random positions must not depend on the range of pictures. Fixed start number for each thing |
| Numbers on the hull are mirrored | Faces inside out. Check the direction of all faces by script before you paint |
| Small black squares | Broken numbers (NaN). `scripts/check_film.py` counts them |
| Thick steam turns black | Less density, 4 volume bounces |
| White dots at blurred edges of far things | One sample of the distance picture hit something behind. Repair the distance, not the colour |
| `PIL` or `bpy` is missing | Three Pythons: the normal one, the one inside a running Blender, Blender's own one. Write at the top of every script which one it needs |
| Your own settings disturb | Start with `--factory-startup` |

## Effects, cut, sound programs: traps

| Program | Seen | Do |
|---|---|---|
| EffectCraft | No colours in an EXR file | The channels must be called exactly R, G, B |
| | A series of pictures stops in the middle | All pictures must be there before the import. Real files, no links |
| | The film look is wrong | Work in linear light. Bring your own colour table (LUT) and compare one picture with Blender |
| FilmCraft | Does not import EXR | ProRes 4444, PNG or TIFF |
| | Clips are lost after moving the folder | Save the project at its final place, then count what it cannot find |
| SoundCraft | A track is silent | It has the same name as a bus. Different names for all, and no track called "Master" |
| | No deep sound in stereo made from 7.1.4 | Put the deep hits into the front channels too |

## ffmpeg: useful lines

| I want | Command |
|---|---|
| Length and size | `ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate -of default=nw=1 film.mp4` |
| Loudness | `ffmpeg -nostdin -i film.mp4 -vn -af ebur128=peak=true -f null -` |
| 12 pictures in a row on one sheet, from second 78.4 | `ffmpeg -ss 78.4 -i film.mp4 -frames:v 1 -vf "scale=480:-1,tile=4x3" strip.png` |
| Small file to send | `ffmpeg -i film.mp4 -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart small.mp4` |

Without `-pix_fmt yuv420p` many phones show nothing. A jump to a time exactly between two pictures lands on the wrong one: go a quarter of a picture earlier. Python's `wave` cannot read 24-bit files from ffmpeg: use `-c:a pcm_s16le` for working files.

## Windows, Linux, Mac with the same files

- Scripts in Python, not in a shell. `pathlib` or `/`, never `C:\` or `/Applications` in a script. One file knows all places.
- Commands: `python` on Windows, `python3` on Linux and Mac.
- Simulations: Blender's own ones, or compute shaders in GLSL that Blender runs through its module `gpu` on every card. Write for the strictest card: no `smoothstep` with exchanged edges, no power of a negative number, fill every buffer before you read it.
- File names: plain letters, never two that differ only in capital letters. Open text with `encoding='utf8'`.
- Test once in a folder with a space in its name.
- Say which systems you did not test.

## Generated sounds, songs, voices

- **One sound per order.** Length, moment of the hit, distance, what comes first and what after, and what must *not* be in it. Three versions. A series (flares, shots) is built from single ones.
- Order for a song: beats a minute, instruments one by one, the seconds of the big moments, and what is forbidden (choir, synth, voices, a soft ending). Play ten seconds to the person before you build it in.
- Measure what came back: length, moment of the hit, loudness, a gap, a voice that slipped in.
- Radio talk: order the clean voice only and add the radio sound yourself. Never imitate a real person.
- Read the terms before you give files away. Some makers allow their sounds inside a film, but not as single files.
- Never upload the person's film, sound or song without a clear yes.

## Free sources and licences

| What | From | Name it? |
|---|---|---|
| Textures, skies, models | [Poly Haven](https://polyhaven.com), [ambientCG](https://ambientcg.com) | No (CC0) |
| Bodies | [MakeHuman](http://www.makehumancommunity.org) | No (CC0), look at each piece of clothing |
| Real sounds, photos for measuring | [Freesound](https://freesound.org), [Wikimedia Commons](https://commons.wikimedia.org) | Look at every file. CC BY: yes. NC: not for anything you sell |

Write source, author, licence and link into `CREDITS.md` at the moment you download it, not at the end.
