# 7. Tools

Every program behind the film: what it does here, which version, how to get it, and the traps we stepped into.

- [Overview](#overview)
- [Settings for your computer](#settings-for-your-computer)
- [Blender](#blender)
- [EffectCraft, FilmCraft, SoundCraft](#effectcraft-filmcraft-soundcraft)
- [ffmpeg and Python](#ffmpeg-and-python)
- [Our own simulation programs](#our-own-simulation-programs)
- [Small helpers](#small-helpers)
- [The live page](#the-live-page)
- [AI tools](#ai-tools)
- [Free sources](#free-sources)

---

## Overview

| Program | Version | Job in this project | Price | Needed for |
|---|---|---|---|---|
| [Blender](https://www.blender.org) | 5.3.0 | Shapes, light, drawing (Cycles), simulations, game files | Free | Everything except sound |
| [EffectCraft](https://github.com/storytold/effectcraft) | 0.27.0 | Glow, streaks, grain, film colours | Free | Finishing |
| [FilmCraft](https://github.com/storytold/filmcraft) | 0.21.1 | Cut and export | Free | Finishing |
| [SoundCraft](https://github.com/storytold/soundcraft) | 0.21.0 | 3D sound, mix, 7.1.4 | Free | Sound |
| [ffmpeg](https://ffmpeg.org) | 9.0.2 | Read, convert, measure video and sound | Free | Everything |
| Python with numpy and Pillow | 3.9.6 with 2.0.2 and 11.3.0 | All scripts | Free | Everything |
| Codex with the model Astra 6.3 | 0.180.0 | Songs and sound effects | OpenAI account | Only new sounds |
| [ElevenLabs](https://elevenlabs.io) | | Radio voices, some water | Account | Only new voices |
| Claude Code | | Wrote and ran all of it | Account | Nothing. The scripts run without it |

**To watch the film or use the models and sounds you need none of these.**

All of them exist for Windows, Linux and Mac. How to install them: [Quick start](1_quick_start.md#install-the-programs). Take exactly Blender 5.3: other versions may name nodes and settings differently, and we have not tried any.

**What was tested where**

| | |
|---|---|
| The whole film, every script | macOS 27.2, MacBook Pro M4 Pro with 48 GB. Nowhere else |
| The simulations on Vulkan, which Windows and Linux use | On a Vulkan driver without a graphics card, small examples. The results differ from the Mac by 0.4 % at most |
| How the scripts find programs, folders, letters and paths on Windows and Linux | In rebuilt folder trees of these systems, on the Mac |
| The new scripts against the finished film | Cut again on the Mac: 2,292 of 2,304 pictures and the whole sound are the same bit by bit. The other 12 lie around two pictures that we drew again on purpose |
| File names with big and small letters, as Linux reads them | On a disk that tells them apart, on the Mac: sound, ship scene, looks, finishing one scene |
| All 24 game models with the new scripts | Built in draft quality in 28 minutes, no fault |
| A real Windows or Linux computer, a real NVIDIA, AMD or Intel card | **Not yet** |

The makers of the three "Craft" programs write that macOS is the system they test most, and that Windows and Linux users have met small faults in the windows and buttons. Our scripts only use their command line, without windows.

## Settings for your computer

Two files hold everything that differs from computer to computer. All other scripts ask them.

| File | Knows |
|---|---|
| [6_code/folders.py](../6_code/folders.py) | Where Blender, Python and the small programs lie. It looks in all usual places. Yours is unusual? Write it into the three lines at the top |
| [6_code/computer.py](../6_code/computer.py) | Which graphics card is there and how to use it, which letters (fonts) exist, battery, sleep, priorities |

See what they found:

```
python 6_code/folders.py
```

```
python 6_code/computer.py
```

You can also set these names before you start a script. Then nothing in the files changes:

| Name | Meaning | Example |
|---|---|---|
| `FILM_BLENDER` | The Blender program | `D:/tools/blender-5.3.0/blender.exe` |
| `FILM_PYTHON` | The Python with numpy and Pillow | `C:/Python313/python.exe` |
| `FILM_TOOLS` | The folder with ffmpeg and the three "Craft" programs | `D:/tools/film` |
| `FILM_CYCLES` | How Blender draws: `OPTIX` or `CUDA` (NVIDIA), `HIP` (AMD), `ONEAPI` (Intel), `METAL` (Apple), `CPU` (no card, very slow) | `CUDA` when `OPTIX` makes trouble |
| `FILM_BACKEND` | How our simulations reach the card: `vulkan`, `opengl` or `metal` | `opengl` when `vulkan` makes trouble |

| | How to set one, for this terminal only |
|---|---|
| Windows (PowerShell) | `$env:FILM_CYCLES = "CUDA"` |
| Linux, Mac | `export FILM_CYCLES=CUDA` |

## Blender

Used without its window. You never have to start it yourself: **every script is started with Python, and looks for the right program by itself.** For example, one picture of scene 10:

```
python 6_code/scenes/light.py 7 8_work/look/test 40 41 1 w=1280 spp=16 look=caw
```

What happens then: the script sees that it needs Blender, and starts `blender -b 5_projects/carrier.blend --factory-startup -P 6_code/scenes/light.py -- 7 ...`. Here `-b` = no window, `--factory-startup` = none of your own settings can disturb, `-P` = run this script, and everything after `--` belongs to the script.

Three kinds of Python work here, and the scripts keep them apart: the normal one (numpy, Pillow), the one inside a running Blender (it knows the scene), and Blender's own one started alone (it can read EXR pictures).

| Trap | What to do |
|---|---|
| It crashes now and then, always while drawing with the graphics card. We never found the cause | Every picture is its own file, and a loop starts Blender again. Costs one picture |
| Smoke and steam stand still: Blender keeps the first file in memory | A new file name for every picture |
| The first picture after a change of materials takes up to 5 minutes | The materials are translated for the graphics card once. Wait, it is not stuck |
| The ship scene needs 10 to 31 GB | Never two Blenders together on 48 GB |
| `CYCLES_CONCURRENT_STATES_MAX` | We set it to 2,097,152 for the ship and 1,048,576 for the island. That saves several GB and costs little time |
| Colours look different from what the numbers say | Set the view transform once (AgX, Medium High Contrast), and judge only finished colours |
| `carrier.blend` lost its textures in a moved folder | Its paths are relative now. Save it with "Relative Path" switched on |
| Random plants change places when you draw fewer pictures | The island is drawn in four fixed parts: 63, 396, 700, 864, 1119. The scripts care for it |

## EffectCraft, FilmCraft, SoundCraft

Three free programs for effects, cut and sound. Each has a window, a command line tool (`...-cli`) and a connection for AI agents (MCP). They are young (alpha versions), so save copies.

**Render something from the command line:**

```
effectcraft-cli render --help
```

**Connect them to Claude Code**, so that you can say "make scene 7 darker" in words. In the project folder:

```
claude mcp add effectcraft -- effectcraft-cli mcp --headless --gpu --automation-read-root "$PWD" --automation-write-root "$PWD"
```

```
claude mcp add soundcraft -- soundcraft-cli mcp --automation-read-root "$PWD" --automation-write-root "$PWD"
```

```
claude mcp add filmcraft -- filmcraft-cli mcp
```

These lines work in PowerShell, on Linux and on a Mac. On Windows the program must be in your PATH, or you write its full path instead of `effectcraft-cli`.

The first two can only touch files in this folder. **FilmCraft has no such limit**: through it, an agent could open every file that you can open.

| Program | Trap | What to do |
|---|---|---|
| EffectCraft | Finds no colours in an EXR file | The channels must be called exactly R, G, B |
| | A picture series stops in the middle | All pictures must be there before you import them |
| | Does not see linked files | Use real files or hard links, not soft links |
| | Stores the full path of every file | After moving the folder: `python 6_code/run/10_use_new_results.py projects` |
| | An export of large EXR files needs up to 13 GB | Not while Blender draws |
| | Adds the screen gamma by itself | Use `film_curve_light.cube` here, `film_curve.cube` everywhere else |
| FilmCraft | Does not import EXR | Give it ProRes 4444, PNG or TIFF |
| | Loses its clips when the project moves | The project must be saved at the right depth. Our script does it |
| SoundCraft | A track with the same name as a bus is silent | Different names for all tracks and buses |
| | A main track called "Master" makes trouble | Call it something else |
| | Stereo made from 7.1.4 has no bass channel | Mix the bass into the front for stereo |
| | Looks for its sounds in `Audio Files` next to the project | Move both together |

## ffmpeg and Python

Not every ffmpeg has a text function (`drawtext`), ours has none. For sheets with names we use [contact_sheet.py](../6_code/tools/contact_sheet.py).

Useful lines:

| I want | Command |
|---|---|
| Length and size of a film | `ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate -of default=nw=1 film.mp4` |
| Loudness | `ffmpeg -nostdin -i film.mp4 -vn -af ebur128=peak=true -f null -` |
| One picture at second 78.4 | `ffmpeg -ss 78.4 -i film.mp4 -frames:v 1 picture.png` |
| 12 pictures in a row on one sheet | `ffmpeg -ss 78.4 -i film.mp4 -frames:v 1 -vf "scale=480:-1,tile=4x3" strip.png` |
| Small file to send | `ffmpeg -i film.mp4 -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart small.mp4` |

`-pix_fmt yuv420p` matters: without it many phones and browsers show nothing.

## Our own simulation programs

Small programs for the graphics card, in [6_code/sea_sky_fire](../6_code/sea_sky_fire). Each has two parts: a `.glsl` file with the calculation, and a `_card.py` file that feeds it. **Blender runs them**, so they work on every card that Blender supports, and there is nothing to build or to install.

| Program | Makes | Method |
|---|---|---|
| `bow` | The water at the bows | About a million particles that push each other (MLS-MPM) |
| `fluid` | Steam and smoke on the deck | Flowing gas on a grid |
| `blaze` | Fire, black smoke, dust, and draws them without noise | Hot gas on a grid with fuel, soot and dust |
| `clouds` | The clouds of the ship scenes, and the sky of the island: storm front, rain curtains, sun rays, lightning | Light goes step by step through a cloud field, with weather that changes |
| `wisp` | Missile trails, flares, tracers, sparks, vapour | Thin smoke and moving lights |

[card.py](../6_code/sea_sky_fire/card.py) is the part that they share: it loads a program, moves numbers to the card and back, and checks the sizes. Want to write one of your own? Copy the smallest pair, `fluid.glsl` and `fluid_card.py`, and read [guide 6](6_mistakes_and_fixes.md#one-computer-only) first.

Why our own? We wanted very fine fire, soot and dust round a whole building, drawn without noise, and changed in minutes. The big explosion, 255 pictures, is calculated in 19 minutes, the smoke column after it in 4. We did not compare the time with Blender's own simulation.

## Small helpers

Most of them are in [6_code/tools](../6_code/tools). All are started the same way.

| Question | Command |
|---|---|
| Does every script, path and link in this folder work? | `python 6_code/tools/check_project.py` |
| Which files belong to scene 17, or to second 75.4? | `python 6_code/scenes/scene_map.py 17` or `75.4s` |
| Many pictures on one sheet | `python 6_code/tools/contact_sheet.py sheet.jpg 4 480 pictures...` |
| Is the finished film right? | `python 6_code/post_production/check.py` |
| Can the pilots survive the flight? Does the camera touch anything? | `python 6_code/scenes/mission.py` |
| Move the jet, does every flap follow correctly? | `python 6_code/planes/fbw.py` |
| Look at a game model with moved parts | `python 6_code/tools/look_at_model.py 3_game_models/tank.glb 8_work/look/tank_ "side;0,-9,2.2;0,0,1.2;45" pose=turret:40 floor=0` |
| Look at a person in the middle of a movement | `python 6_code/tools/look_at_soldier.py 3_game_models/soldiers.glb 8_work/look/run_ "a;rifleman:run:0.4;-60;.1;3.2;spine_02;50"` |
| A picture of every single thing in a file | `python 6_code/tools/look_at_each_part.py 3_game_models/base_gear.glb 8_work/look/gear_` |
| Faces that are invisible from behind | `python 6_code/tools/find_open_backs.py 3_game_models/jeep.glb` |
| Parts that cut through each other | `python 6_code/tools/find_collisions.py 3_game_models/jeep.glb` |
| Single pictures in which a body jumps | `python 6_code/tools/find_jerks.py 3_game_models/soldiers.glb` |
| Triangles, draw calls, memory of all models | `python 6_code/tools/model_table.py` |
| Light copies of game models for phones and browsers | `python 6_code/tools/smaller_textures.py light_models 2 3_game_models/*.glb` |
| A test clip of an island scene with sound, before the light effects | First `07_finish_film.py again 17`, then `python 6_code/post_production/clip.py 8_work/look/clip.mp4 504 575 8_work/3_island_joined` |
| Another film look | `python 6_code/post_production/lut.py` after a change of `LOOK` in it |

## The live page

While the film is drawn, one page shows the newest pictures, every picture of the film as a thin line in its real colours, how much is done, and when it will be ready.

```
python 6_code/tools/live_page/live.py
```

Then open `http://localhost:8123`. The first start needs about two minutes until all pictures are loaded. The page works only on this computer and only reads files. Stop it with Ctrl + C in the terminal.

The order with which you can get such a page for any long job is in [guide 9](9_start_your_own_film.md#a-live-page-for-long-jobs).

## AI tools

| Tool | Good at | Weak at | Give it |
|---|---|---|---|
| **Claude Code** | Code, maths, order, long chains of steps, patience | Cannot hear. Sees single pictures well, movement badly | Honest words, exact seconds, a limit, a test |
| **Astra 6.3** | Songs on the beat, sound effects, honest marks for its own work | Many things in one sound | One sound per line, length, moment of the blow, what is forbidden |
| **ElevenLabs** | Voices | Radio with real stress, very short lines | Several lines in one order, the voice only, no radio effect |
| **Image generators** | Badges, signs, dirt, paint | Letters and numbers, seamless tiles | Flat light, no shadow, one motif, plain background |

How to order sounds: [guide 4](4_use_the_sound.md#order-new-sounds-or-a-new-song).

**Safety**

- Keys and passwords never go into a script or a guide. This folder has none.
- A program that an agent starts can show its keys in the list of running programs. Ours showed part of a test key once.
- Nothing of the finished film, its sound or its song was uploaded anywhere. Only written orders were.

## Free sources

| What | From | Name it? |
|---|---|---|
| Bodies and faces | MakeHuman, CC0 | No |
| Photos for measuring | Wikimedia Commons, U.S. Navy | They are not in the film |
| Recordings | Wikimedia Commons and others | Yes, see [CREDITS.md](../CREDITS.md) |
| Outline of the flight deck | Air photos of the USGS, public domain | No |
