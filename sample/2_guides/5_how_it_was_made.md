# 5. How it was made

The whole method behind the film, in the order of the work: what we did, why, in which file, and what you can take over.

- [The story of the project](#the-story-of-the-project)
- [Eight principles](#eight-principles)
- [The twelve steps](#the-twelve-steps)
- [The way of one picture](#the-way-of-one-picture)
- [The ten techniques](#the-ten-techniques)
- [What the viewer said, and what changed](#what-the-viewer-said-and-what-changed)
- [How everything was tested](#how-everything-was-tested)
- [How the work was shared](#how-the-work-was-shared)
- [What we would do differently](#what-we-would-do-differently)

---

## The story of the project

One request ("an ultra realistic aircraft carrier, cinematic, in Blender"), one MacBook Pro (M4 Pro, 48 GB), 32 hours from the first word to the finished film.

| When | What was ready | Watch it |
|---|---|---|
| 25 December, 21:26 | The request | |
| 26 December, 04:33 | First film, 34 s: carrier, jets, crew, sea, a launch | [first film](https://github.com/acanturgut/blender-film/releases/download/sample-1/1_first_film_34_seconds.mp4) |
| 26 December, 12:09 | Second version, 43 s: aircraft rebuilt from photos, landing gear, catapult, escorts, 3D sound | |
| 26 December, 15:05 | New cut, 44.5 s: no hard cuts any more, new song, sea without gaps | [second film](https://github.com/acanturgut/blender-film/releases/download/sample-1/2_second_film_44_seconds.mp4) |
| 26 December, 16:46 | The strike mission as boxes, 96 s, with radio and song | [storyboard](https://github.com/acanturgut/blender-film/releases/download/sample-1/3_storyboard_film_96_seconds.mp4) |
| 26 December, about 17:00 | "Awesome, build it" | |
| 27 December, 04:37 | All 2,232 pictures drawn | |
| 27 December, 05:26 | The finished film, 96 s, 24 scenes | [the film](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_headphones.mp4) |
| 27 December, afternoon | 24 game models, this folder | [models](../3_game_models) |
| 27 December, evening | All scripts and simulations rewritten, so that they run on Windows and Linux too | [6_code](../6_code) |

![From boxes to film](pictures/from_boxes_to_film.jpg)

## Eight principles

1. **Everything is code.** Ship, jets, people, sea, base, cameras, cut and sound come out of about 16,200 lines of text. A change is one number and one command. Nothing depends on a forgotten mouse click.
2. **Look at the real thing first.** No part was built from memory after the first film. Photo, drawing, measure, then build.
3. **Real physics where the eye is strict.** Water, fire, flying, cloth, weight, light. The eye forgives a wrong bolt, but never a wrong movement.
4. **Boxes before beauty.** The whole mission was approved as grey boxes. That cost less than two hours. The final pictures cost a night.
5. **One clock for everything.** Picture, simulation, sound, lightning and shadow read the same times from the same file. When the bomb moves by half a second, the thunder moves too.
6. **Cheap test, then expensive work.** One picture, then three, then a scene, then the film.
7. **Every step can be started again.** What is finished stays. A crash costs one picture, not a night.
8. **Measure and look.** A script finds the jump nobody sees. The eye finds the ugliness no script knows.

## The twelve steps

### 1. Story and beat

The song has 160 beats a minute, so one beat lasts 0.375 seconds. **Every scene change lies on a beat**, and every scene has one sentence that says what happens. If a scene has no sentence, it goes out.

- Two halves with a clear contrast: day and order on the ship, storm and danger over the island.
- The camera never cuts. It flies from scene to scene on the beat, passes through cloud, sun, smoke, or a display.
- Loud needs quiet: half a second of near silence before the bomb hits.

*Files:* `6_code/ship/layout.py` (order), `6_code/scenes/film.py` (`SHOTS`, `JOIN`), `6_code/scenes/mission.py` (`SCENES`)

### 2. Storyboard with boxes

The mission was flown with the real flight paths and the real cameras, but everything else was plain blocks. One scene takes a minute instead of half an hour, the whole mission film some minutes.

The viewer got one film and one sheet with 24 numbered scenes. "Scene 17 is too slow" is an order you can work with.

`mission.py` checks itself: how many g the pilots feel, distance to the rock, distance of the camera from jets and water, jumps in the camera.

*Files:* `6_code/scenes/boxes.py`, `python 6_code/run/03_draw_storyboard.py`

### 3. Measure the real thing

Free photos and drawings of the U.S. Navy and others were measured in pixels, with a known length as ruler (18.3 m for the jet). Then the model was drawn from the same direction and laid over the photo.

That found what nobody sees at once but everybody feels: pilot 0.9 m too far back, wheels 0.6 m too far forward, nose too thin, a launch bar made of two thin pipes.

*Files:* the notes stand at the top of `6_code/planes/hornet.py`, `support.py`, `6_code/ship/layout.py`; the list of faults is in [plan_for_version_two.md](../9_making_of/plan_for_version_two.md)

### 4. Build the shapes

Every machine is a Python function that adds plates, pipes, bolts and glass in real metres. The ship scene has 506 objects and 8.8 million triangles, the island base 978 single things.

- Edges have a small bevel. Without it, no edge catches light and everything looks like plastic.
- Moving parts turn on their real hinges, and there is something inside when they open.
- Things that repeat (rivets, fence, bushes, bolts) are copies of one shape. 72,000 bushes cost the memory of a few.
- The base has a plan that makes sense: road, gate, headquarters in the middle, fuel away from the barracks and behind walls, launchers with free sight, guns on the corners.

*Files:* `6_code/ship`, `6_code/planes`, `6_code/island_base`, tools in `6_code/shapes_and_materials/meshkit.py`

### 5. Paint in layers

A surface is built like the real one: **bare steel, primer, paint, scratches, rust, salt, water film.** Rust runs down where water runs, tyre marks lie where the wheels touch, paint is worn off where boots walk.

Unique things are painted in real metres: the whole deck with its lines, the hull, every jet with panel lines, warnings, names and squadron badge.

*Files:* `6_code/shapes_and_materials/materials.py`, `textures.py`, `6_code/planes/livery.py`, `skin.py`, `6_code/island_base/army_marks.py`

### 6. Sea, spray, steam

- **Open sea:** a sum of many real waves, moving in the frame of the ship, with foam that lives and dies.
- **Swell and ship** come from one function, so the bow dips exactly into the crest and lifts it out again. This ended the "gliding".
- **Bow wave:** about a million water particles, calculated on the graphics card, with the real shape of the bow and its movement.
- **Steam:** flowing gas with wind and jet blast.

*Files:* `6_code/sea_sky_fire/sea.py`, `ocean.py`, `seaway.py`, `bow_waves.py`, `bow.glsl`, `steam.py`, `fluid.glsl`

### 7. People

- Bodies and faces grow out of the free MakeHuman model. Uniforms, vests, helmets and gear are cut and laid over them as cloth.
- Movement follows one order: **feet stand fixed on the ground**, the hips travel over them, the trunk answers with a delay, the arms swing as weights on springs. Before that everybody slid and looked like a doll.
- Every signal of the yellow jackets is a real flight deck signal.
- Wind and jet blast pull at the cloth.

*Files:* `6_code/people/crew.py`, `motion.py`, `soldiers.py`, `men.py`

### 8. Jets that fly by themselves

First comes the path, then the maths: from place and time follow speed, g, roll and angle to the air. From these a small "flight computer" sets elevators, ailerons, flaps, slats, rudders, nozzles, vapour over the wings and the bending of the wing tips.

Nobody animated a flap. That is why every part moves the right way in every manoeuvre, and a test proves it on the real model.

*Files:* `6_code/planes/fbw.py`, `6_code/scenes/mission.py`, `strike.py`

### 9. Fire, breaking house, storm

- **House:** 899 pieces. Every piece has a moment at which it lets go, and flies by weight, blast and gravity.
- **Fire:** hot gas, black smoke and dust, calculated as a flow around the same pieces, so smoke trails hang on them. Fuel tanks go up one after the other.
- **Light of the fire** falls on trucks, wet road, grass and dust.
- **Blast wave:** a shell of dense air that bends the light behind it.
- **Storm:** clouds, rain curtains, sun rays, lightning and thunder share one list of times.

*Files:* `6_code/island_base/target.py`, `6_code/sea_sky_fire/blaze.py` and `blaze.glsl`, `stormy.py`, `clouds.glsl`, `wet.py`, `wisps.py`

### 10. Light, camera, look tests

- One sun, one sky, everything traced as real light (Cycles). Shadows of real clouds wander over the ship.
- **The sun stands low and in front of the camera.** Edges glow, water glitters, steam shines. With the sun behind the camera everything looks flat.
- Wet surfaces double every light. Wet steel and wet concrete did more for realism than any detail.
- The camera behaves like a camera: lenses from 19 to 98 mm (only the pilot's target camera goes up to 1,800 mm), a shutter that is open for half a picture, depth of field, small shake at every blow, never through a wall.
- **Every test in the final colours.** A picture in neutral colours tells you nothing about the film.

*Files:* `6_code/scenes/light.py`, `film.py`, `6_code/post_production/grade.py`

### 11. Draw the film

2,232 pictures, 24 or 32 light samples each, then noise removal. 9 to 30 seconds a picture, 12½ hours together.

- Every picture is its own file with its own number. What exists is skipped.
- A script starts Blender again when it crashes. It crashed several times that night, and no picture was lost.
- Two jobs at most, never more memory than the machine has.
- While drawing: look at new pictures at once. 17 explosion pictures and about 300 jet pictures were drawn again in the same night, because we looked early.

*Files:* `python 6_code/run/05_render_scenes.py`, [live page](../6_code/tools/live_page)

### 12. Join, light effects, cut, sound, test

See the next chapter for the picture. The sound is built in the same way: 3D places from the real flight paths, blows from a table of hits, one sea under everything. More in [guide 4](4_use_the_sound.md).

*Files:* `6_code/post_production`, `6_code/sound`, `python 6_code/run/06_make_sound.py`, `07_finish_film.py`

## The way of one picture

![One picture in steps](pictures/one_picture_in_steps.jpg)

```
Blender (Cycles)            things, light, shadows, reflections, no sky, no smoke       8_work/2_raw_island_pictures
      │                     32-bit light values + distance of every point
      ▼
joining                     + sky and storm + haze by distance + fire, smoke, sparks    8_work/4_plates
isle_post.py                + firelight, blast wave, rain
      ▼
EffectCraft                 + glow, red halo, light streaks, sun rays, camera kick,     8_work/5_clips
effects.py                  + grain, film curve (AgX)
      ▼
displays                    + infrared picture and symbols of the pilot's screen        shot_13s.mov
screen.py
      ▼
FilmCraft                   + cut on the beat, + sound                                  8_work/6_new_film
edit.py
      ▼
check.py                    length, order, light jumps, loudness, sound in step
```

**Why so many layers?** Because a layer costs minutes and a picture costs a night. The storm, the fire and the colours of the film were changed many times after the pictures were drawn, without drawing one of them again.

**Two rules make it work:**

- Everything stays in **real light values** (linear, 32 bit) until the last step. Then a flash can be 60 times brighter than white paper and still glow correctly.
- Every picture carries its **distance map**. So smoke can go behind the truck and in front of the house.

## The ten techniques

| Technique | What it does in the film | Where |
|---|---|---|
| Procedural modeling | Ship, jets, vehicles, houses, island, trees: all from functions | `6_code/ship`, `planes`, `island_base` |
| PBR materials | Metal, roughness, normal and height in seven worn layers | `materials.py`, `textures.py` |
| Shadow mapping | Better than that: traced shadows from sun, clouds, lightning, lamps and fire | `light.py`, `wet.py` |
| GPU instancing | 72,000 bushes, fence, rivets, bolts, parked aircraft | `isle.py`, `yard.py`, `meshkit.py` |
| Emissive materials | Lamps, displays, burners, flares, alarm lights that wake up one after the other | `wet.py`, `strike.py` |
| Planar reflections | Better than that: traced mirrors in wet deck, puddles, glass and water | `light.py`, `wet.py` |
| Volumetric light | Sun shafts over the deck, light through rain, glowing steam and smoke | `light.py`, `clouds.glsl`, `fluid.glsl` |
| Rain particles | Curtains far away, drops near the camera, splashes on concrete, drops on the lens | `stormy.py`, `wet.py`, `grade.py` |
| Motion blur | Real open shutter for camera, jets, waves, clouds, fire and sparks | `film.py`, `isle.py`, `blaze.glsl` |
| Color grading | AgX film curve, brightness per scene, halo, grain | `lut.py`, `effects.py`, `grade.py` |

For a game you need the real "shadow maps" and "planar reflections" of your engine, because a game has 0.016 seconds for a picture and this film had 20.

## What the viewer said, and what changed

Honest words made the film better, every time. The quick ones hurt most and helped most.

| Said | Cause | Done |
|---|---|---|
| "Waves not looks good, characters motions not looks good" | Sea too calm, people frozen in poses | New sea with swell and breaking crests, real walking |
| "What is this music! An anime song! I hear whispers" | Our own order: choir, keyboards, narrator | No narrator, no choir, a rock band |
| "Landing gears, catapult so badly built" | Built from memory | Rebuilt from photos and drawings |
| "Ship feels like gliding" | Ship and waves did not know each other | One function moves both |
| "Two 85 like that, that's why it looks weird" | Number painted twice | One solid number, painted like on real carriers |
| "Between scenes not smooth at all" | Hard cuts, a wing through the camera | One flight, scene to scene on the beat |
| "Water effects cut off many times" | Each scene had its own water sound | One sea under the whole film |
| "Music is not flamey enough" | Song under the noises | Harder song, song leads, noises make room |
| "Seat, glass and joints look pretty bad" | Seat 3 cm through the glass | Seat 5 cm under it, new frames |
| "Yellow jacket animation is so bad" | Arms moved, bodies did not | Weight shifts from leg to leg, arms with inertia, fixed boots |
| "Placement of the base items should be logical" | | A plan like a real base, vehicles and soldiers with tasks |
| "Planes pieces should move correctly" | | Flight computer instead of animation |

## How everything was tested

| Question | Test |
|---|---|
| Is every picture there and whole? | Script counts and opens all files |
| Does the light jump between two pictures? | Every picture is compared with both neighbours |
| Is it smooth across the joins? | Pictures laid side by side and played slowly |
| Is it sharp and clean? | 100 % view of single pictures, not only the small sheet |
| Do parts cut through each other? | Every moving part is moved through its range |
| Can the pilots survive it? | g and turning speed of the path. Ours still reach 5 to 18 g, real jets stop at about 7.5 |
| Is sound in step? | Sound of the film is compared with the mix: 0.0 ms |
| Too loud, gaps, clicks? | Loudness (LUFS), peaks, level every half second |
| Do the game files work? | Every file is loaded again and compared with the original |
| Does it look real? | Only the eye can say it. Look at once, in the final colours, in motion |

The last test of the film runs by itself after every cut: `6_code/post_production/check.py`.

## How the work was shared

| Who | Did |
|---|---|
| **You** | The wish, the story, the honest verdict, the OK for the storyboard |
| **Claude Code** | All code, models, flight paths, simulations, light, cut, mix, tests, texts |
| **Blender 5.3** | Drew the pictures |
| **EffectCraft, FilmCraft, SoundCraft** | Light effects, cut, 3D sound |
| **Astra 6.3** | Songs and most sound effects, from written orders |
| **ElevenLabs** | Radio voices and some water |
| **An image generator** | Badges and texture sources |

Five things made the teamwork with AI work:

1. **Short wishes are fine, but exact places are gold.** "At 4.3 seconds something flashes" was repaired in minutes.
2. **An order needs a limit and a test.** What must never be in it, how long, how it will be checked.
3. **Ask for the storyboard first**, and say yes or no by scene number.
4. **Long jobs need a live page.** "How is it going?" is answered by a picture, not by a promise.
5. **An AI cannot hear and only half sees.** Sound was measured, never enjoyed. Your ears and eyes are the last test.

## What we would do differently

1. **Boxes on the first evening**, not after the second film. Two films were drawn that nobody uses today.
2. **Real photos before the first model.** Half of the rebuilding came from building by memory.
3. **Sound plan together with the storyboard.** One sea, one song, silence before the blow.
4. **Game models from the first day**, with their limits. Building the film model first and a game version later cost a whole day.
5. **A clean folder from the start.** 90 GB of tests lay between the good files. This folder shows how it should have looked.

All 127 mistakes with cause and repair: [guide 6](6_mistakes_and_fixes.md). The same method as an instruction for your own film: [guide 9](9_start_your_own_film.md).
