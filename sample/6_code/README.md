# 6_code: all scripts

**You only start the eleven scripts in `run/`.** Everything else is called by them. They are plain Python and work the same way on Windows, Linux and Mac:

```
python 6_code/run/00_check_setup.py
```

(On Linux and Mac the first word is `python3`.) To change the film, open the file that [guide 2](../2_guides/2_change_the_film.md) names, change a number, then run the script it tells you.

## run/: the eleven you start, in this order

| Script | What it does | Time |
|---|---|---|
| `00_check_setup.py` | Is everything there? Changes nothing | 1 s |
| `01_build_ship_scene.py` | Paints textures, builds ship, jets, crew into `5_projects/carrier.blend` | 41 s |
| `02_run_simulations.py` | Bow waves, fire, steam, sky, jet flames | 67 min |
| `03_draw_storyboard.py` | The mission as grey boxes | 1 to 2 min a scene |
| `04_look.py` | Three small finished pictures of a scene | 1 to 2 min |
| `05_render_scenes.py` | Draws the film. Goes on where it stopped | 12½ h for all |
| `06_make_sound.py` | Mixes all sound in 3D | 2 min |
| `07_finish_film.py` | Weather, light effects, displays, cut, sound, small film for sending, test | 2½ to 9½ min a scene |
| `08_make_stills.py` | Large pictures | 1½ to 3 min each |
| `09_make_game_models.py` | GLB and FBX files, then a test | 1 to 9 min each |
| `10_use_new_results.py` | Brings new results to the front, old ones move aside | seconds |

Every script explains itself: open it, the first lines say how to use it. Started with wrong words behind it, it shows the same text. `helpers.py` holds what they all share.

## The map

Two files hold everything that differs from computer to computer. All others ask them.

| File | Knows |
|---|---|
| `folders.py` | Where folders and programs lie |
| `computer.py` | Which graphics card there is, how Blender is started, which letters exist, battery, sleep |

What they found on your computer: `python 6_code/folders.py` and `python 6_code/computer.py`. How to change it: [guide 7](../2_guides/7_tools.md#settings-for-your-computer).

### scenes/: story, cameras, light, drawing

| File | What |
|---|---|
| `film.py` | The ship scenes: launch, crew, cameras, joins from scene to scene |
| `light.py` | The final light of the ship scenes: cloud shadows, sun shafts, wet deck. Draws them |
| `mission.py` | The strike: clock, flight paths, weapons, cameras, checked for g and distances |
| `isle.py` | Draws the island scenes |
| `strike.py` | What flies there: jets, bomb, missiles, burners |
| `boxes.py`, `boxes_deck.py` | The mission as grey boxes |
| `mission_join.py` | The storyboard film and the board with all scenes |
| `scene_map.py` | Which scene has which second, shot and pictures |

### ship/

| File | What |
|---|---|
| `layout.py` | All measures of the deck, the hull number, the order of the shots |
| `hull.py`, `island.py`, `gear.py`, `anchors.py` | Hull and deck, tower with radars, vehicles on deck, anchor on its chain |
| `escort.py`, `fleet.py` | Destroyer, cruiser, supply ship, and who sails where |
| `scene.py` | Puts everything together and saves `carrier.blend` |

### planes/

| File | What |
|---|---|
| `hornet.py` | The fighter, measured from photos |
| `support.py` | Radar plane and helicopter |
| `aircraft.py` | Wheels, weapons, flames, parked jets |
| `fbw.py` | The flight computer: path in, flaps and rudders out. Started alone, it tests itself |
| `livery.py`, `skin.py` | Paint, panel lines, badges |

### people/

| File | What |
|---|---|
| `crew.py` | Bodies, uniforms, gear of the deck crew and pilots |
| `motion.py` | How they walk, signal, brace, run |
| `soldiers.py` | Soldiers, their gear and movements |
| `men.py` | Who is on the base and what they do |

### island_base/

| File | What |
|---|---|
| `yard.py` | The plan: what stands where |
| `base.py`, `army_base.py` | Houses, towers, fences, nets, signs |
| `army_truck.py`, `army_tank.py`, `army_kit.py` | Launcher, loader, radar, tank, flak, jeep, and their shared parts |
| `army_marks.py` | Numbers and warning signs |
| `target.py` | The headquarters and how each of its 899 pieces breaks and flies |
| `runs.py` | River beds, dirt road, paths |

### sea_sky_fire/

| File | What |
|---|---|
| `sea.py`, `ocean.py`, `seaway.py` | Open sea, its surface in Blender, how ships move in it |
| `bow_waves.py` with `bow_card.py`, `bow.glsl` | Bow waves |
| `steam.py` with `fluid_card.py`, `fluid.glsl` | Steam of the catapult |
| `blaze.py` with `blaze_card.py`, `blaze.glsl` | Explosions |
| `stormy.py`, `wet.py` | Weather as numbers, sky of the island, wet ground and lamps |
| `cloud.py`, `sky_bake.py` with `clouds_card.py`, `clouds.glsl` | Clouds and sky of the ship scenes, storm of the island |
| `wisps.py` with `wisp_card.py`, `wisp.glsl` | Missile trails, flares, sparks, vapour |
| `card.py` | What all programs for the graphics card share. Started inside Blender, on every card that Blender knows |

A `.glsl` file is the calculation on the graphics card, the `_card.py` file next to it feeds it with numbers.

### shapes_and_materials/

| File | What |
|---|---|
| `meshkit.py` | Plates, pipes, bolts, glass: the building blocks of every machine |
| `materials.py` | Steel, paint, rust, salt, water in layers |
| `textures.py` | Paints the big textures |

### post_production/

| File | What |
|---|---|
| `plates.py` | Cleans ship pictures, adds hot air and drops on the lens |
| `isle_post.py`, `veil.py`, `island_shot.py` | Joins island pictures with sky, storm, fire |
| `grade.py`, `lut.py` | Brightness and colour of the scenes, the film curve |
| `effects.py` | Light effects in EffectCraft |
| `screen.py` | The displays of the pilot |
| `edit.py` | The cut in FilmCraft |
| `check.py` | Tests the finished film |
| `stills.py`, `clip.py`, `to_do.py` | Large pictures, test clips, what is out of date |

### sound/

| File | What |
|---|---|
| `sound3d.py` | Tools of the 3D mix, sound of the first 42 seconds |
| `mission_sound.py` | Sound of the mission, puts the whole mix together |
| `mix.py` | Filters, loops, radio sound, limiter |
| `voices.py`, `build_waves.py` | Cuts the radio takes, builds the older waves |

### game_models/

| File | What |
|---|---|
| `export_game.py` | Carrier, aircraft, escorts, deck gear, crew. Also the reader that tests every file |
| `export_base.py`, `export_yard.py`, `export_men.py` | Vehicles, houses and gear, soldiers and weapons |

### tools/

Small helpers for looking and testing. The commands are in [guide 7](../2_guides/7_tools.md#small-helpers).

| File | What |
|---|---|
| `check_project.py` | Tests all scripts, paths and links in this folder, and whether all file names are allowed on Windows |
| `check_card.py` | Tests whether our programs for the graphics card can be translated for Windows, Linux and Mac |
| `smaller_textures.py` | Light copies of game models |
| `look_at_model.py`, `look_at_soldier.py`, `look_at_each_part.py` | Pictures of game models |
| `find_collisions.py`, `find_open_backs.py`, `find_jerks.py` | Search for typical faults |
| `model_table.py`, `contact_sheet.py`, `wide_display.py` | Tables of guide 3, picture sheets, one special picture for the display |
| `live_page/` | Watch the drawing in the browser |

## If you write your own script here

- Metres, seconds, degrees. Ships and vehicles look along +x, left is +y, up is +z.
- Start it like the others: the second line finds `folders.py`, and `HERE` is the project folder. Never write a complete path.
- Does it need Blender? Write `from computer import needs; needs('blender')` near the top. Then `python your_script.py` starts itself again inside Blender, on every system.
- Nothing that only one system has: no `open`, `cp`, `/tmp` or `.exe`. Ask `computer.py`, or add it there, for all three systems.
- Open text files with `encoding='utf8'`, or Windows reads other letters. Do not use `: ? * " < > |` in file names.
- Results go to `8_work`, never directly to the front.
- Then run `python 6_code/tools/check_project.py`.
