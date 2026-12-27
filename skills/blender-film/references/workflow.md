# Workflow, chapter by chapter

Read the chapter before you begin its step. The gates and the first message stand in [SKILL.md](../SKILL.md), traps of the programs and numbers for planning in [tools.md](tools.md), everything that went wrong once in [mistakes.md](mistakes.md).

0. Rules for the whole project
1. Questions (gate 1)
2. Storyboard page (gate 2)
3. Tools, computer, folders
4. Grey-box film (gate 3)
5. Build the items
6. Fire, smoke, storm, things that break
7. Light and look test (gate 4)
8. Final drawing
9. Joining, light effects, cut
10. Sound
11. Rough cut and delivery (gates 5 and 6)
12. Game models
13. Tidy up
14. A live page for long jobs

---

## 0. Rules for the whole project

1. **Ask first, then show, then build.** The person approves a picture of the plan, not a wall of text.
2. **Stop at every gate.** A gate is passed only when the person says yes. Silence is not a yes.
3. **Reference before modelling.** Never build a real machine, building or animal from memory. Collect drawings and photos, measure, build, compare side by side.
4. **Look at your own work.** Open the pictures. For movement, look at strips of consecutive pictures. One still hides bad motion.
5. **Cheap before expensive.** Boxes, then small previews, then full size.
6. **Everything by script, everything can go on.** After a crash, the same command continues with the missing pictures.
7. **One clock.** Picture, simulation, sound and lightning read their times from the same file.
8. **Prove that a test can fail** before you trust it. Break something on purpose once.
9. **Be honest.** Say what you could not check. You may not be able to hear sound: say so and ask the person to listen.
10. **Ask before** installing, spending money or credits, creating accounts, uploading the person's files, or deleting anything you did not make. Never type passwords or keys.
11. **Keep a `CREDITS.md` from day one:** source and licence of every model, texture, photo, sound and font.
12. **Send a short status line** at each milestone and whenever a long job starts, with a time estimate based on measured speed.

---

## 1. Questions (gate 1)

The first message asks the most important questions at once ([SKILL.md](../SKILL.md#your-first-message)). The rounds below are for what is still open afterwards: in the person's language, in simple words, **two to four questions at a time**, each round built on the last answers, with a recommended choice where that helps. Skip what is already answered. If they say "you decide", decide, and write it into the brief as *my choice*.

**Round 1: the idea**
- What do you want to build? Describe it as if I could see it.
- What is it for: film, game, both, advert, portfolio?
- What should people feel when it ends?
- Which films, games or clips look or feel right? Which look wrong? What exactly do you like in them?

**Round 2: the content**
- What is the main thing in the picture? What must be exactly right, down to small parts?
- What else is there: vehicles, people, animals, buildings, weather, water, smoke, fire?
- What happens? Beginning, big moment, end.
- What moves, and what must be able to move later in a game?
- Which place, time of day, weather and season?
- Real or invented names, numbers, badges and logos? (Recommend invented ones.)

**Round 3: look and camera**
- Realistic, stylised or something else?
- Length and shape: 16:9, wide cinema 2.39:1, upright 9:16? Which size: HD or 4K?
- Camera: calm, hand-held, flying, one long take, fast cuts?
- How should one scene lead into the next: hard cut, camera flight, matching movement?

**Round 4: sound.** Never guess here; taste differs most in sound.
- Music: which style and which example songs? With singing or without?
- Voices: narrator, dialogue, radio talk or no voices at all?
- Effects: realistic, larger than life, or quiet?
- **Is there a sound you hate?**

**Round 5: limits**
- By when? What budget for paid tools (zero is fine)?
- May files be uploaded to online AI services, or must everything stay on this computer? Ask separately for pictures, sound and voices.
- Where will it be shown, and will it be sold?
- For games: engine, platform, view distance, triangle and texture limits?

**Then write `brief.md`:** the goal in one sentence, what must be perfect, what is out, length, format, sound taste, limits, and your own choices. Show it and ask: *Is this what you mean?*

---

## 2. Storyboard page (gate 2)

The plan is data in `storyboard.json`. One script checks it and draws **one page with boxes** out of it, a single file that opens in every browser without internet:

```
python scripts/storyboard.py storyboard.json
```

Copy [assets/storyboard.example.json](../assets/storyboard.example.json) and replace what is in it. If you can publish private pages for the person, publish it. Otherwise give them the file.

What the person sees: the timeline with all scenes, hits and long sounds; for every scene a drawing made of boxes, time, action, camera, light, the way into the next scene, sound, the buttons **OK** and **Change** and a field for a comment; a map from above; the list of things to build; what was agreed. **Copy my answer** at the bottom puts all answers into the clipboard, to be pasted into the chat. Clicks do not reach you by themselves.

What you have to think about:

- **`picture`**: shapes in a frame 100 wide and 42 high (for 2.39:1): `["horizon", y]`, `["hero", x, y, width, height, "name"]`, `["box", ...]`, `["person", x, y, height, "name"]`, `["light", x, y]`, `["move", x1, y1, x2, y2]` for the camera or a thing that moves.
- **`action`**: one or two sentences. No sentence, no scene.
- **`camera`**: `from`, `to`, `look_at`, `lens_mm` in metres of the scene, and `words` for the person. The same numbers drive the real camera later.
- **`join`**: how it leads into the next scene.
- **`map`**: a place needs logic. Roads lead somewhere, fuel lies away from people, guards can see the gate.

The script refuses while something important is missing. Do not silence it with `--draft` before you show the page: ask, or write *my choice*.

**Let scenes change on the beat of the music.** At 160 beats a minute one beat is 0.375 seconds, or 9 pictures at 24 a second. Choose a tempo at which a beat is a whole number of pictures.

Change the boxes until every scene is OK. Then ask one clear question: *May I start building this?*

---

## 3. Tools, computer, folders

### Check the computer first

Operating system, graphics card and its memory, main memory, free disk space, charger. Then draw one heavy picture and measure time and memory. Decide after that, not before.

| | Rule |
|---|---|
| Mac with shared memory | One Blender at a time. A big scene needs 20 to 30 GB |
| PC with one card | The whole scene must fit into the card. Keep it 4 GB below its size |
| PC with two cards, for example 2 × RTX 3090 with 24 GB each | The memory does not add up: every card holds its own copy. One Blender per card, each with other pictures (script below). Both cards together only for a single huge still |
| Main memory | Every Blender holds its own copy too. Measure one, then start the second |
| Disk | 100 to 200 GB on a fast SSD. A film of 96 seconds left 80 GB of working files |
| Heat and power | Long jobs run for hours. Charger in, look at the temperature during the first one |

**A PC with two RTX 3090 cards and 128 GB of memory** is a good machine for this:
- Look at the cards with `nvidia-smi` first. Do not trust a description, this one included.
- Keep a scene **below 20 GB on the card**. When it is larger: half-size textures, repeat shapes instead of copying them, leave out what the camera never sees.
- 128 GB carry two Blenders easily. Our heaviest scenes needed 10 to 31 GB each.
- Two such cards make a lot of heat for hours. Watch the temperature, and limit the power if they get too hot.
- Draw first and run local AI models afterwards, or give each its own card.

### Programs

| Job | Tool | Notes |
|---|---|---|
| Models, movement, simulation, drawing | [Blender](https://www.blender.org) (Cycles) | Scripted with Python |
| Light effects, colour | [EffectCraft](https://github.com/storytold/effectcraft) | Free, command line and MCP |
| Cut | [FilmCraft](https://github.com/storytold/filmcraft) | Free, command line and MCP |
| Mix, 3D sound | [SoundCraft](https://github.com/storytold/soundcraft) | Free, command line and MCP |
| Convert and measure video and sound | [FFmpeg](https://ffmpeg.org) | |
| Pictures from scripts | Python with numpy, Pillow, OpenImageIO | |
| Free textures, skies, models | [Poly Haven](https://polyhaven.com), [ambientCG](https://ambientcg.com) | Check the licence of each file |
| Base bodies for people | [MakeHuman](http://www.makehumancommunity.org) | |
| Real sounds | [Freesound](https://freesound.org) | Licence differs per file |
| Generated music, effects, voices | A generator the person approves | Ask first: cost, uploads, right to sell |

The three "Craft" apps run on Windows and Linux too, but they are young and their makers say these systems are tested less than macOS. Test them on a small example first. DaVinci Resolve and Reaper are solid replacements.

Known traps of all of them: [tools.md](tools.md).

### Draw script

[scripts/render.py](../scripts/render.py) draws picture by picture, skips what is finished, and starts Blender again after a crash. It takes cards from NVIDIA, AMD, Intel and Apple.

```
python scripts/render.py scene.blend 0 1 work/frames
```

The two numbers are the card, counted from 0, and how many cards you have. With two cards, in two terminals: `0 2` and `1 2`. A first look at every tenth picture: add `step=10`. It finds an installed Blender by itself. If yours lies in an unusual place, set the variable `BLENDER` to the full path of the program. A frame loop inside your own scene script needs the same three things: skip what exists, write to `.part` first and rename, count the files afterwards.

### Folders

Clear from the first day. Numbers show the order, names say what a stranger would look for:

```
1_video/          the finished film, always the newest good one
2_guides/         brief, storyboard, notes, mistakes
3_game_models/    only if there is a game
4_sound/          music, voices, effects, mixes, each with its order text
5_projects/       files of Blender, effects, cut, sound program
6_code/           all scripts, by topic
7_textures/
8_work/           everything big that can be made again, in numbered steps
9_making_of/      old versions, tests, storyboard film
README.md  CREDITS.md
```

- **Only one script knows the places** of folders and programs. All others ask it.
- **Build it for Windows, Linux and Mac from the first day,** also when only one of them is on the desk. It costs nothing at the beginning and a whole evening afterwards: scripts in Python and not in a shell, no program that exists on one system only, simulations through Blender and not in the language of one graphics card, plain file names, everything that differs in one file. In the sample project: [folders.py](https://github.com/acanturgut/blender-film/blob/main/sample/6_code/folders.py) and [computer.py](https://github.com/acanturgut/blender-film/blob/main/sample/6_code/computer.py).
- `8_work/README.md` says for every folder: size, needed for what, may it go, how to make it again.
- Nothing is overwritten. New results wait in `8_work` until the person likes them.

---

## 4. Grey-box film (gate 3)

1. Put a **simple box in the true size** for every item. Units are metres.
2. Build the real cameras and the real timing from `storyboard.json`.
3. Draw small and fast with the workstation view or Eevee, not Cycles.
4. Add rough music and single test sounds at the big moments.
5. Cut the whole film together and show it, with one sheet of all scenes and their numbers.

Check before showing:
- The camera never passes through anything. **Measure** the distance to the nearest object along the path, also at the edges of the picture.
- The viewer always knows what to look at, and left and right do not swap between scenes.
- No sudden jump in speed, direction or brightness at a scene change.
- Vehicles can really do this. For aircraft: how many g, how fast do they turn, how near is the ground? Film may do more than reality, but decide it.

**Smooth joins.** Hard cuts between slow cameras feel rough. What worked:
- Let the camera **fly** from scene to scene. The last 6 to 14 pictures of one scene and the first of the next are one movement, fastest exactly on the cut.
- Put the cut on a beat of the music.
- Pass through something: cloud, smoke, sun, a display, a dark door.
- Open the shutter further during the flight for more motion blur.
- Let both sides meet at the same brightness.
- Let sound begin before the cut and end after it.

**Camera shake:** slow and soft. Shaking above roughly 5 Hz looks like trembling at 24 pictures a second. Kick the camera only when something really hits, and let it swing out.

---

## 5. Build the items

Order: hero items, then what touches them, then the middle distance, then the background. Finish one completely before you copy its style.

**For each item**
1. Collect 10 or more references: side, front, top, close-ups, in use.
2. Write down real sizes. Place the reference drawings behind the model.
3. Build the main shape, compare from the same angle, correct, and only then add details.
4. Build moving parts as separate objects with the hinge in the right place, and test the whole range. Look at the joints in front of a bright sky: gaps show at once.
5. Compare close-ups with photos. List the differences and repair the largest ones.

**What people notice first:** wrong proportions, parts in the wrong place, machines that could not work, things that float or slide, copied people, empty cockpits and windows, badly placed numbers and logos.

**Materials in layers:** base material, primer, paint, panel lines, screws, welds, roughness that changes, scratches and worn edges, dirt, rust, water marks and oil where they would really appear. Large and small variation together. No surface is perfectly clean, straight or even.

**Marks and letters:** use one clear version. Two numbers on top of each other look like a mistake.

**People**
- Several different bodies, heights and faces, with correct clothes and tools.
- Real tasks instead of idle loops. Offset the timing so nobody moves in step.
- **Feet first:** a foot that stands does not move at all. The hips travel over it, the trunk follows late, arms swing like weights on springs. Then hands, then head and eyes.
- Hands touch what they hold, eyes look at something. Wind pulls at the cloth.

**Machines that move:** do not animate the small parts by hand. Give the machine a path, calculate speed, turn and force from it, and let these decide where flaps, wheels, springs and nozzles stand. Then they are right in every manoeuvre.

**Vehicles and water**
- Show weight: slow start, lean, suspension, settling. A ship pitches, rolls and digs into the waves; it never glides.
- **Ship and water must read the same wave formula.** Water needs large swell, small ripples, foam, spray and wet surfaces.
- In fast pans, objects and sea must reach well beyond the picture edge, because the open shutter sees further than one picture.

**Air:** haze, dust, steam, smoke, heat shimmer. Without it, even good models look like toys.

---

## 6. Fire, smoke, storm, things that break

- **Which program?** Blender's own smoke works on every computer. For very fine fire we wrote small programs for the graphics card ([sea_sky_fire](https://github.com/acanturgut/blender-film/tree/main/sample/6_code/sea_sky_fire) in the sample project). Blender runs them through its Python module `gpu` (compute shaders in GLSL), so the same file works on NVIDIA, AMD, Intel and Apple cards, and nothing has to be installed. On NVIDIA cards [Warp](https://github.com/NVIDIA/warp) is another way, on most cards [Taichi](https://github.com/taichi-dev/taichi). We have not tried those two. Ask for one small puff of smoke first.
- **Own layer.** Draw fire, smoke, rain and lightning apart from the solid things, with a distance for every pixel. Then you can change them in minutes without drawing the scene again.
- **An explosion has an order:** flash, blast wave, dust from all openings, fire, black smoke, pieces that rain down, a long smoke column. Give each its own moment.
- **Ragged beginnings.** Fire that starts as a clean ball stays a balloon. Start with many small, uneven sources at different times.
- **Fire lights everything:** walls, wet ground, smoke, faces. Without this light it looks glued on.
- **Things that break** need a pattern before: large pieces, small pieces, dust. Every piece has a moment at which it lets go, and falls with real weight. Smoke hangs on the pieces.
- **Storm:** clouds, rain curtains far away, drops close by, splashes on the ground, wet surfaces, wind in plants and cloth. Lightning lights the clouds from inside *and* the ground, and thunder comes later: distance in metres ÷ 340 = seconds.
- **Judge only in the final colours of the film.** In neutral colours good fire looks bad and bad fire looks good.
- Test the big simulation small first. Then calculate the disk space: size of one picture × number of pictures.

---

## 7. Light and look test (gate 4)

- One clear main light. Sky and sun match in direction and colour.
- **Sun low, in front of the camera or from the side.** Edges glow, water glitters, smoke shines. Light from behind the camera makes everything flat.
- Wet surfaces double every light. They do more for realism than small details.
- Use real lens lengths, real depth of field and real shutter (about half the picture time).
- Start with 32 to 64 samples, adaptive sampling and noise removal. Raise samples only where strips show flicker.
- Save half-float EXR with distance, so colour can be changed later without drawing again.
- Set the film colours (for example AgX) before the first test, and use them for every test.

Show 3 to 5 stills at full size plus close-ups of the hero items. Put each beside its photo reference. **Do not draw the film before these are approved.**

---

## 8. Final drawing

1. Draw one short scene completely, look at the strip and measure time, memory and disk space per picture.
2. Tell the person the estimate: *pictures × seconds ÷ number of cards*, plus a sixth for crashes and starts.
3. Draw every tenth picture of every scene first. Faults show up early.
4. Then draw the rest. Look at new pictures while it runs. Stop as soon as you see a fault; do not finish bad pictures.
5. When you find one fault, look for all others in the same scene before you draw again.
6. Things placed by chance (grass, stones) must get the same random number in every part of the job, or they jump.
7. Check for missing, black or broken files and for sudden jumps between neighbours: `python scripts/check_film.py work/frames`.
8. Give the person a [live page](#14-a-live-page-for-long-jobs).

---

## 9. Joining, light effects, cut

Order: clean pictures, weather and fire, light effects, colour, cut.

- Keep real light values (linear, half or full float) until the last step.
- **Effects:** glow only on very bright light, a little haze by distance, drops on the lens only when there is a reason, slight grain at the end.
- **Colour:** first match all scenes to each other, then add one common look. Keep detail in black and white areas.
- **Smoothness:** `python scripts/check_film.py film.mp4 storyboard.json` measures the light at every join and lays the 12 pictures around each one side by side. Look at all of them.
- Take off anything that shows as an effect. The viewer should see the scene, not the filter.

---

## 10. Sound

Plan sound together with the picture, never at the end.

**Layers**
1. **Beds** (wind, sea, city, engines): long recordings that run under several scenes and cross over. A bed never stops at a cut.
2. **Hits** (impact, door, launch): on the exact picture, with their **whole tail**, even across a scene change.
3. **Movement:** what moves in the picture moves in the sound; level and pitch change with distance and speed.
4. **Details:** steps, cloth, metal, breath.
5. **Voices:** only as the person wanted.
6. **Music:** its strong points sit on the big moments.

**Order generated sound like this**, one sound per line:

> Wave hits a steel bow, heard from 20 metres. 6 seconds. The hit is at 1.0 second. Deep body first, then hissing spray that falls for 4 seconds. Mono, 48 kHz, 24 bit, not louder than −3 dB, no fade at the start. Not in it: music, voices, wind, birds, a second hit. Three versions.

Reject music, voices or loops that slipped in. Measure the moment of the hit yourself.

**Mix**
- Leave quiet moments. If everything is loud, nothing is big. Take the sound away for about a second before the largest hit.
- For big hits, lower the music for a moment. For voices, lower only the middle of the music. Do not press the whole mix down.
- Music stays plain stereo. Do not send it through 3D headphone processing.
- Starting point for online films: around −14 LUFS overall, peaks below −1 dBTP, loudness range of 7 or more.
- Deliver one version for loudspeakers and, if useful, one for headphones.

**Check** for gaps, sudden stops, clicks, loudness jumps at each scene change, and hits that miss their picture. Numbers do not prove that it sounds good: **ask the person to listen to the rough cut**, on headphones and on loudspeakers. For songs, play ten seconds of three different ones before you build one in.

---

## 11. Rough cut and delivery (gates 5 and 6)

For the rough cut, ask for comments by time: "at 0:12, the wave is too quiet". Put them in a table with cause, repair and status. Find the **cause** before changing anything, repair one thing at a time, then check the same place again. When the same complaint comes a second time, change the method, not the number.

**Before you say "finished"**
- [ ] Watched as picture strips from start to end, every join at full size
- [ ] No missing pictures, flicker, trembling, floating or passing through objects
- [ ] Hero items compared with photos once more
- [ ] Sound and picture have the same length, hits measured on the picture
- [ ] No sound breaks off, peaks are within limits
- [ ] The person has listened to it
- [ ] Every wish from `brief.md` ticked or openly named as missing
- [ ] `CREDITS.md` complete, all licences fit the planned use
- [ ] `README.md` explains each folder and how to build it again

---

## 12. Game models

If the things will be used in a game, say so on the first day. Then film and game share the same shapes and hinges.

- Keep the film model and make a lighter one from it by script. Bake normal, roughness, metal and shadow maps.
- One file per thing. Clear names, real metres, zero point on the ground, hinges in the right place, all parts at rest at angle 0.
- A list (`parts.json`) with every moving part: name, axis, smallest and largest angle, which part follows which.
- People: one skeleton, several levels of detail, clips that loop without a jump.
- Every material costs a draw call. Put small things on common sheets.
- Offer light copies with half-size pictures: a quarter of the graphics memory.
- Export GLB and FBX. **Read every file back** and compare size, parts, clips and pictures with the original. Open both in the target engine, and say if you could not.

---

## 13. Tidy up

1. Finished film to the front. Old versions to `9_making_of`.
2. Write the README for a stranger: what is it, how do I watch it, where is what, how do I change it.
3. **Copy the folder to another place, with a space in its name, and make one scene, one sound and one model there.** This finds every forgotten path.
4. **Run every line of the README in another new copy that holds only what the README told its reader to fetch.** Ours named one download too few, so nobody could have made the first change. In our own folder everything was there, and we saw nothing.
5. Compare the new results with the old ones.
6. List what is not needed any more, with sizes. Ask the person before you delete. Deleting cannot be undone.

---

## 14. A live page for long jobs

A long job needs a window. Give this order to the agent, and fill in the brackets:

```text
Build me a live progress page for a long job that is running on this computer.

THE JOB
- What is being made: [a 96-second film, 2,232 pictures]
- Where the finished files appear: [folder and file names]
- Order and names: [scenes in film order, with the number of pictures in each]
- Steps after that and their log file: [light effects, cut, check; path of the log]
Look into the project first and find these yourself. Ask me only what you cannot find.

HOW IT WORKS
- One small Python server and one HTML file. No framework, no new packages, no internet.
- It listens only on localhost. Nothing is uploaded.
- It only reads the job's files and never changes them. It runs with low priority, so it does not slow down the job.
- Every 3 seconds it looks for new or changed files and makes a small JPG with the final colours, newest first. A picture that is deleted and made again must disappear and come back.

WHAT I SEE, FROM TOP TO BOTTOM
1. The newest finished picture, very large, with scene name, number and time. If two jobs run, show the second one small in the corner.
2. The film bar: one thin vertical line for every picture, in film order, painted with that picture's real colours from top to bottom. Not finished means dark. Small marks show where the work is now. Hovering shows the scene name. Click, drag or arrow keys show any picture.
3. Two buttons: "Play what is finished" (24 pictures per second, skips gaps) and "Back to live".
4. Three large facts: percent done, expected time, battery and charger.
5. All steps as a list with a thin progress line and real numbers: done, running or waiting.

BE HONEST
- Calculate the expected time from the real speed of the last 30 files. If several jobs run at once, use the slowest. Round to 10 minutes.
- If nothing new came for 15 minutes, show "Paused" and the reason. Never show an invented number.
- Show "Ready" only after the last check is really done.

LOOK
- Dark and calm. The pictures are the star, with no decoration around them.
- One accent colour, used only for "working now" and warnings. Large condensed numbers, a clean text font, short simple words.
- It must also work in a narrow window and with the keyboard.

TEST BEFORE YOU SHOW ME
- Compare the numbers with the real files, play the film, look for errors in the console, and check a narrow and a wide window with screenshots. Fix what is wrong, then open the page.
```

A finished one to copy from: [live_page](https://github.com/acanturgut/blender-film/tree/main/sample/6_code/tools/live_page).
