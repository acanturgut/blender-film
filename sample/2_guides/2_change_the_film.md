# 2. Change the film

What to open, what to run, and how long it takes. All commands are typed in a terminal that stands in the project folder ([how to open one](../README.md#windows-linux-mac)). On Linux and Mac write `python3` instead of `python`. The times are from our computer, a MacBook Pro with M4 Pro chip.

- [The idea in one minute](#the-idea-in-one-minute)
- [What do you want to change?](#what-do-you-want-to-change)
- [Scene map](#scene-map)
- [What must be made new after which change](#what-must-be-made-new-after-which-change)
- [Six examples, step by step](#six-examples-step-by-step)
- [The eleven scripts](#the-eleven-scripts)
- [Work by hand in the three editing programs](#work-by-hand-in-the-three-editing-programs)
- [Safe working](#safe-working)

---

## The idea in one minute

```
code and textures ─► simulations ─► raw pictures ─► clean pictures ─► clips ─► film
     6_code            8_work/          8_work/1, 2      8_work/4        8_work/5   8_work/6
     7_textures        simulations      Blender          weather, fire   light      cut and
                       67 minutes       12½ hours        joined          effects    sound
```

- **The further left you change something, the longer it takes.** Colour, light effects, weather in the air, cut and sound cost minutes. Shapes, movement, cameras and materials must be drawn again: 10 to 30 seconds for every picture, and a second has 24 of them.
- **Every step only makes new what is older than its source.** You can start any script again at any time. It goes on where it stopped.
- **New results never replace the finished film by themselves.** They wait in `8_work/6_new_film`, `7_new_sound`, `8_new_game_models` and `9_new_stills` until you run `10_use_new_results.py`.

## What do you want to change?

The letters stand for these commands. `17` is always the number of a scene, see the [scene map](#scene-map).

| | Run this | Time |
|---|---|---|
| **A** finish again | `python 6_code/run/07_finish_film.py again 17` | 2 to 3 min for a ship scene, 9 for an island scene (13 to 22) |
| **B** draw again | `python 6_code/run/04_look.py 17`, happy? then `python 6_code/run/05_render_scenes.py again 17` and `python 6_code/run/07_finish_film.py` | 15 to 50 min for one scene |
| **C** build the ship new | `python 6_code/run/01_build_ship_scene.py`, then B for every ship scene in which you see it | 1 min, then B |
| **D** mix again | `python 6_code/run/06_make_sound.py`, then `python 6_code/run/07_finish_film.py` | 4 min |

### Picture: minutes

| I want to | Open | Change | Then |
|---|---|---|---|
| Make a ship scene brighter, darker, warmer | [grade.py](../6_code/post_production/grade.py) | `LOOK`: `ev` = (second, brightness), `wb` = white point in kelvin, a higher number is warmer | A |
| Make an island scene brighter or darker | [isle_post.py](../6_code/post_production/isle_post.py) | `EV` = (second of the mission, brightness) | A |
| More or less glow, light streaks, sun rays | [effects.py](../6_code/post_production/effects.py) | `FX`: `glow`, `hal`, `streak`, `rays`. 1 is normal, 0 is off | A |
| A stronger or weaker kick of the camera | [effects.py](../6_code/post_production/effects.py) | `hits` = (second, pixels), `rumble` = (second, strength) | A |
| More haze, no drops on the lens | [grade.py](../6_code/post_production/grade.py) | `haze`, `drops` (second at which they hit) of a ship scene | A |
| More rain in the air | [stormy.py](../6_code/sea_sky_fire/stormy.py) | `rain` | A |
| Change the look of the whole film | [lut.py](../6_code/post_production/lut.py) | `LOOK`, one of Blender's AgX looks. Then run `python 6_code/post_production/lut.py` | A for every scene |
| A large still picture | nothing | `python 6_code/run/08_make_stills.py poster=76.6` | 1½ to 3 min |

### Picture: must be drawn again

| I want to | Open | Change | Then |
|---|---|---|---|
| Another camera on the island | [mission.py](../6_code/scenes/mission.py) | `rig_...`: places of the camera (second, ahead, left, up) and lens | `03_draw_storyboard.py 17`, then B |
| Another flight path or other times | [mission.py](../6_code/scenes/mission.py) | `WAY`, `SHOT1`, `DROP`, `BLAST`, `SLOW` ... | `python 6_code/scenes/mission.py` checks it, then `03_draw_storyboard.py`, B, D |
| Another camera on the ship | [film.py](../6_code/scenes/film.py) | `cam1` to `cam14`, joins between scenes: `JOIN` | B |
| Move houses, tanks, roads, walls | [yard.py](../6_code/island_base/yard.py) | `HOUSES`, `ROADS`, `BUNKERS`, `FLAK`, `WALLS` at the top; tanks, lorries and jeeps in `build`, search for `'Panzer`, `'Lorry`, `'Jeep` | B, scenes 13 and 17 to 22 |
| Other tasks for the soldiers | [men.py](../6_code/people/men.py) | `people`: name, kit, way, movement | B |
| Lightning at another moment | [stormy.py](../6_code/sea_sky_fire/stormy.py) | `BOLTS` = (second, place, strength, ...). It lights the wet ground and calls the thunder too | B and D |
| Another number on the ship | [layout.py](../6_code/ship/layout.py) | `HULL_NO` | `01_build_ship_scene.py deck`, then B |
| Other badges and marks on the jets | [livery.py](../6_code/planes/livery.py) | `marks`, `f18` | `01_build_ship_scene.py f18 marks`, then B |
| Other jersey colours, other people on deck | [scene.py](../6_code/ship/scene.py) | `JERSEY`, `JOB`, `people`, `WALK` | C |
| Other escort ships | [fleet.py](../6_code/ship/fleet.py) | `GROUP` = name, kind, number, place | C |
| Higher or calmer sea | [seaway.py](../6_code/sea_sky_fire/seaway.py) | `LONG`: height, length and direction of the swell, how the ship answers | `02_run_simulations.py again bow` (41 min), then B |
| Another explosion | [blaze.py](../6_code/sea_sky_fire/blaze.py) | `hit` for the building, `burst1` for the first missile: places, sizes and speeds of the fire | `02_run_simulations.py again fire` (25 min), then A. The fire also lights the base: when it moves to another place or gets much bigger, do B for scenes 17, 18, 21 and 22 |

### Sound: minutes

| I want to | Open | Change |
|---|---|---|
| Song louder or softer, whole film | [sound3d.py](../6_code/sound/sound3d.py) | `TRIM`: `Music`, `Radio`, `Sea`, `FX` in dB. 3 more is clearly louder, 10 more is twice as loud |
| Song softer at one moment | [mission_sound.py](../6_code/sound/mission_sound.py) | `MUSIC` = (second, dB) |
| Move a radio call or make it louder | Both | `RADIO` and `LIFT` for the first 42 seconds, `LINES` and `UPS` for the mission |
| Remove a radio call | Both | Delete its entry in `RADIO` or `LINES` |
| Another song | Folder [4_sound/music](../4_sound/music) | Replace `song_part_1_ship.wav` (0 to 42 s) or `song_part_2_mission.wav` (from 42 s). 160 beats a minute, or the cuts miss the beat |
| Another effect | [sound3d.py](../6_code/sound/sound3d.py), [mission_sound.py](../6_code/sound/mission_sound.py) | The name of the recording in `hit(...)`, `bed(...)` or `rush(...)` |

Then always **D**. More about sound in [guide 4](4_use_the_sound.md).

## Scene map

Shot numbers are the numbers in the code. They are not in order, because the story was moved around while we worked.

| Scene | Second | What happens | Shot in the code | Draw again |
|---|---|---|---|---|
| 1 In the cloud | 0 | Three jets, wing to wing | 1 | 22 min |
| 2 Dive | 6 | Down to the ship | 9 | 19 min |
| 3 Bow | 10.5 | The wave goes over us | 2 | 35 min |
| 4 Yellow jacket | 15 | The jet is waved to the catapult | 3 | 19 min |
| 5 Hook up | 17.25 | Launch bar into the shuttle | 4 | 20 min |
| 6 Run clear | 19.5 | The crew gets out of the way | 10 | 21 min |
| 7 Burners | 21.75 | Full power | 5 | 26 min |
| 8 Salute | 24 | The pilot is ready | 11 | 22 min |
| 9 Launch officer | 26.25 | Hand to the deck | 6 | 27 min |
| 10 Shot | 28.5 | The catapult fires | 7 | 36 min |
| 11 Fly-by | 32.25 | Round the ship, three jets over our heads | 8 | 49 min |
| 12 Chase | 42 | The camera catches the jets, up into the cloud | 12, island 63 to 71 | 17 min |
| 13 Target | 45 | Cockpit, the target locked on the screen | island 72 to 143 | 20 min |
| 14 Roll in | 48 | Upside down and down to the sea | island 144 to 251 | 29 min |
| 15 The gorge | 52.5 | Wing tips next to the rock | island 252 to 395 | 39 min |
| 16 Over the top | 58.5 | Straight up the wall, weightless over the summit | island 396 to 503 | 31 min |
| 17 They see us | 63 | The base wakes up, missile away | island 504 to 575 | 21 min |
| 18 Missiles | 66 | Flares, barrel roll round the missile | island 576 to 719 | 42 min |
| 19 Lock and drop | 72 | Last dive, bomb away | island 720 to 791 | 21 min |
| 20 Bomb ride | 75 | The camera falls with the bomb | island 792 to 863 | 21 min |
| 21 Impact | 78 | Silence, then everything at once | island 864 to 971 | 33 min |
| 22 Victory | 82.5 | Out of the smoke, rolls into the sun | island 972 to 1115 | 44 min |
| 23 Home | 88.5 | The hook catches the wire | island 1116 to 1118, 14 | 30 min |
| 24 Black | 93 | Guitars and sea ring out | no pictures | |

![All scenes](pictures/all_scenes.jpg)

- **Mission second** in the code = film second − 42. The bomb hits at mission second 36.4, that is film second 78.4.
- **Island pictures** are numbered in mission pictures: number = mission second × 24.
- The same table with all file names: `python 6_code/scenes/scene_map.py`. Which scene is at second 75.4? `python 6_code/scenes/scene_map.py 75.4s`

## What must be made new after which change

| You changed | Simulation | Drawing | Joining, light effects | Sound | Game model |
|---|---|---|---|---|---|
| Colour, brightness, glow, camera kick | | | yes | | |
| Rain, haze, fire in the air | fire only | | yes | | |
| Camera | | yes | yes | yes, the sound follows the camera | |
| Movement of people | | yes | yes | | yes, if you use it in the game |
| Shape or paint of a machine | | yes | yes | | yes |
| Height of the waves | bow | yes | yes | | |
| Times of the story | fire, if the blast moves | yes | yes | yes | |
| Song, radio, effects | | | only cut | yes | |

Game models: `python 6_code/run/09_make_game_models.py tank`, see [guide 3](3_use_the_game_models.md#make-a-model-new).

## Six examples, step by step

### 1. Make one scene darker

See [Your first change](1_quick_start.md#your-first-change) in guide 1.

### 2. Move a radio call

The call "All clear!" (`r9`) comes at second 26.65. It shall come a little later.

1. Open [6_code/sound/sound3d.py](../6_code/sound/sound3d.py), find `RADIO`, write `'r9': 27.0`.
2. Mix again. The script tells you if two calls would talk over each other.

```
python 6_code/run/06_make_sound.py
```

3. Put the new sound under the film. No picture is drawn again.

```
python 6_code/run/07_finish_film.py
```

Which call has which name? [4_sound/radio/README.md](../4_sound/radio/README.md) has the list.

### 3. Give the ship another number

1. Open [6_code/ship/layout.py](../6_code/ship/layout.py) and write `HULL_NO = "77"`. Take an invented number. 85 is not in use, that is why we took it.
2. Paint the deck and build the ship. The old files move to `8_work/replaced`.

```
python 6_code/run/01_build_ship_scene.py deck
```

3. Look at two scenes that show the number, on the deck and on the tower.

```
python 6_code/run/04_look.py 10 11
```

4. Happy? Draw all ship scenes again. That takes about six hours, so do it over night, on the charger.

```
python 6_code/run/05_render_scenes.py again 1 2 3 4 5 6 7 8 9 10 11 12 23
```

5. Finish the film: `python 6_code/run/07_finish_film.py`. The game model has the number too: `python 6_code/run/09_make_game_models.py carrier_ship`.

### 4. Another camera for the explosion

1. Open [6_code/scenes/mission.py](../6_code/scenes/mission.py) and find `rig_ground`. The last list is the lens: `keys([(35., 26), (36.3, 30), ...` means 26 mm at mission second 35. A smaller number shows more, a larger one comes closer.
2. Check the flight and the camera. The check measures distances to rock, water and jets, and tells you when the camera jumps.

```
python 6_code/scenes/mission.py
```

3. See it with boxes, in about a minute:

```
python 6_code/run/03_draw_storyboard.py 21
```

4. See three real pictures, then draw the scene:

```
python 6_code/run/04_look.py 21
```

```
python 6_code/run/05_render_scenes.py again 21
```

5. The sound follows the camera, so mix it again and finish: `06_make_sound.py`, then `07_finish_film.py`.

### 5. Order a poster

Pause the film, note the second, order the picture. It is drawn in twice the size of the film and gets all its light effects.

```
python 6_code/run/08_make_stills.py poster=76.6
```

### 6. Cut a short clip for a post

Ten seconds from the launch, small enough for every platform:

```
ffmpeg -ss 28.5 -t 10 -i 1_video/carrier_strike_speakers.mp4 -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart clip.mp4
```

The same for phones held upright (1080 x 1920). The whole wide picture stays in the middle, a blurred copy fills the rest:

```
ffmpeg -ss 28.5 -t 10 -i 1_video/carrier_strike_speakers.mp4 -filter_complex "[0:v]split[a][b];[a]scale=-2:1920,crop=1080:1920,boxblur=30[c];[b]scale=1080:-2[d];[c][d]overlay=0:(H-h)/2" -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart upright.mp4
```

## The eleven scripts

They lie in [6_code/run](../6_code/run) and are numbered in the order of the work. Every script explains itself in its first lines.

| Script | What it does | Writes to | Time on our computer |
|---|---|---|---|
| `00_check_setup.py` | Looks whether programs and files are there | nothing | seconds |
| `01_build_ship_scene.py` | Ship, jets, crew, escorts from the code. With names: paints textures first | `5_projects/carrier.blend` | 1 min |
| `02_run_simulations.py` | Bow waves, fire, steam, sky, jet flames | `8_work/simulations` | 67 min for all |
| `03_draw_storyboard.py` | The mission as boxes | `8_work/storyboard` | 1 to 2 min for a scene |
| `04_look.py` | Three small finished pictures of a scene | `8_work/look` | 1 to 2 min |
| `05_render_scenes.py` | Draws the film | `8_work/1_raw...`, `2_raw...` | 12½ h for all |
| `06_make_sound.py` | Mixes all sound in 3D | `8_work/7_new_sound` | 2 min |
| `07_finish_film.py` | Weather, light effects, displays, cut, sound, small film for sending, test | `8_work/6_new_film` | 2½ min after a ship scene, 9½ after an island scene |
| `08_make_stills.py` | Large pictures | `8_work/9_new_stills` | 1½ to 3 min each |
| `09_make_game_models.py` | GLB and FBX files, then a test | `8_work/8_new_game_models` | 1 to 9 min each |
| `10_use_new_results.py` | Brings new results to the front, writes the three editing projects | `1_video`, `3_`, `4_`, `5_` | seconds |

## Work by hand in the three editing programs

| Open | In | Good for |
|---|---|---|
| `5_projects/carrier_film.fcproj` | FilmCraft | Cut, order, titles, export |
| `5_projects/carrier_effects.ecproj` | EffectCraft | Glow, streaks, grain, colour of every scene |
| `5_projects/carrier_sound/carrier_sound.scraft` | SoundCraft | Every sound on its own track, 3D places, faders |
| `5_projects/carrier.blend` | Blender 5.3 | Ship, jets, crew |

- **Work on a copy** (`File > Save as`). The scripts write these files new and do not know your changes by hand. What you want to keep for ever belongs into the code.
- The projects read their pictures from `8_work/4_plates` and `8_work/5_clips`. Without these two folders they open empty.
- The film curve lies next to the projects as `film_curve.cube`. Load it in any other program (input: ACEScct) and you get the same colours.

## Safe working

1. **One change at a time.** With two you never know which one helped.
2. **Look before you draw.** `04_look.py` costs one minute, a wrong night costs a night. Every look gets its own folder, so old and new lie side by side.
3. **Compare in motion.** Many faults only show when pictures follow each other. A strip of twelve pictures shows them:

```
ffmpeg -ss 28.5 -i 1_video/carrier_strike_speakers.mp4 -frames:v 1 -vf "scale=480:-1,tile=4x3" strip.png
```

4. **Never start two heavy programs together** on 48 GB: no two Blenders, and no EffectCraft export while Blender draws.
5. **The test at the end** reads every picture of the new film: length, order, light, flashes, loudness, sound at the right moment. It must say `FILM OK`. If it says that something flashes and you want that flash, add the picture to `SEEN` in [check.py](../6_code/post_production/check.py). The test names it like `13.0449`: shot 13, picture 449.
6. **Nothing is lost.** What a script replaces lies in `8_work/replaced/<date>`, in the same folders as in the project. To get something back, copy it from there to its old place. Empty that folder yourself when you no longer need it.
