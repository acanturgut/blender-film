# 8. Make it faster

How to save hours, memory, battery, disk space and frames per second. All numbers were measured on the computer of this project, a MacBook Pro with M4 Pro chip and 48 GB. On another one the times are different, but what is slow and what is fast stays the same.

- [The ten biggest savings](#the-ten-biggest-savings)
- [Do you have to draw again at all?](#do-you-have-to-draw-again-at-all)
- [How long everything takes](#how-long-everything-takes)
- [Quality against time](#quality-against-time)
- [Memory](#memory)
- [Battery and heat](#battery-and-heat)
- [Disk space](#disk-space)
- [Smaller films](#smaller-films)
- [Models in a game, on a phone, in a browser](#models-in-a-game-on-a-phone-in-a-browser)
- [Another computer](#another-computer)

---

## The ten biggest savings

| | Do this | What it saves |
|---|---|---|
| 1 | **Change the last possible layer.** Colour, fire, rain, glow, cut and sound do not need new pictures | 2 to 9 minutes instead of 15 to 50 for a scene |
| 2 | **Look small first:** three small pictures with `04_look.py` | 2 minutes instead of an evening |
| 3 | **One heavy program at a time.** With two Blenders the memory was full, and one picture took 45 seconds instead of 8 | Up to five times faster |
| 4 | **Load only what the camera sees** of the big textures (`use_texture_cache` in [light.py](../6_code/scenes/light.py)) | 5 GB of memory, same picture |
| 5 | **Smaller work buffer** for the graphics card (`CYCLES_CONCURRENT_STATES_MAX`, set in the scripts) | 6 GB of memory, no time lost |
| 6 | **24 light samples** for wide scenes, 32 for close ones, then noise removal | See [the table](#quality-against-time) |
| 7 | **Smoke, storm, fire, sparks in an own step** after the drawing, not in Blender | 4 seconds a picture, and you can change them later |
| 8 | **Keep the scene loaded** between two pictures (`use_persistent_data`) | About 40 seconds of loading for every picture |
| 9 | **Skip what is finished.** Every script looks which files exist | A crash costs one picture |
| 10 | **Light copies of the game models** with [smaller_textures.py](../6_code/tools/smaller_textures.py) | A quarter of the graphics memory |

All of them are already switched on in the scripts, except 2 and 10. Those are up to you.

## Do you have to draw again at all?

Go down this list and stop at the first line that fits.

1. **Only the sound?** `06_make_sound.py`, then `07_finish_film.py`: 4 minutes.
2. **Colour, brightness, glow, rain, smoke, fire in the air?** `07_finish_film.py again <scene>`: 2 to 3 minutes for a ship scene, 9 for an island scene.
3. **One bad picture?** Move this one file out of the raw folder and out of `4_plates`. `05_render_scenes.py <scene>` draws only what is missing.
4. **One moment in a scene?** The same with these pictures.
5. **The whole scene?** `04_look.py`, then `05_render_scenes.py again <scene>`.
6. **Everything?** One night, laptop on the charger.

## How long everything takes

From an empty working folder to the finished film:

| Step | Time | Mostly needs |
|---|---|---|
| `01` Build the ship scene | 41 s, with a new deck 86 s | Processor |
| `02` Simulations | 67 min: bow waves 41, fire 25, steam 1 | Graphics card |
| `05` Draw 2,232 pictures | 12½ h | Graphics card, memory |
| `06` Sound | 2 min 4 s | Processor |
| `07` Clean, join, light effects, cut, test | About 1 h | Both |
| `08` One large still | 79 s to 3 min | Graphics card |
| `09` One game model | 1 to 9 min, as a draft 5 to 13 s | Processor |

**Plan your own scene:** pictures × seconds ÷ 3,600 = hours. Then add a sixth for starts, crashes and waiting. Our 10.7 hours of pure drawing became 12½.

How long one picture takes, and why:

| Scene | Seconds | Why |
|---|---|---|
| 1, 2: clouds, dive | 9 | Much sky, few things |
| 11, 12: fly-by, chase | 12 to 13 | Everything far away |
| 3: bow | 16 | A million drops of water |
| 13 to 22: island | 16 to 19 | Many things, but no people close by |
| 4, 5, 6, 8: deck crew | 18 to 24 | People, cloth, steam |
| 10: launch | 23 | Steam in the light |
| 7, 9: burners, launch officer | 29 to 30 | Close to skin, glass and hot air |

So: **steam and skin close to the camera cost most.** A small step back with the camera is often the best optimisation.

## Quality against time

The same picture of scene 4 with different numbers of light samples (rays per pixel), after noise removal:

| Samples | Seconds | Pixels that differ visibly from 64 samples |
|---|---|---|
| 8 | 4.4 | 2.8 % |
| 16 | 7.7 | 1.3 % |
| 24 | 11.7 | 0.7 % |
| 32 | 16.7 | 0.3 % |
| 64 | 32 | |
| 12 at half the size | 2.5 | only for looking |

![Quality against time](pictures/quality_against_time.jpg)

**What this means:** from 32 to 64 samples you pay double and win nothing you can see. In a still picture even 16 are hard to tell apart. In motion, few samples can make skin and dark corners crawl. So draw 12 pictures in a row before you go below 24.

What we use:

| For | Size | Samples |
|---|---|---|
| Look at an idea | 960 wide | 12 |
| Film, wide scenes | 1920 | 24 |
| Film, close scenes and island | 1920 | 32 |
| Large stills | 3840 | 32 |

Order a finer look of one scene:

```
python 6_code/run/04_look.py 17 w=1920 spp=32
```

Three things look like missing samples, but are not:

- **Flicker** from picture to picture: a random number that changes, or a file that is missing. More samples do not help.
- **Smeared faces and letters:** the noise removal had too little to work with. Here more samples help, or a camera closer to it.
- **Glittering dots on water:** very small, very bright reflections. Limit them (`sample_clamp_indirect`).

## Memory

| Program | Needs |
|---|---|
| Blender, ship scene | 10 to 31 GB, scene 4 for example 25 GB |
| EffectCraft, export | Up to 13 GB |
| FilmCraft, SoundCraft | Little |
| Our simulation programs | A few GB, the bow waves most |

**The rule for 48 GB: one Blender, and nothing heavy beside it.** The scripts keep to it: a lock (`8_work/temporary/gpu.lock`) lets only one Blender draw at a time.

**A PC has two memories.** Everything above is one shared memory, as Macs have it. In a PC the graphics card has its own, often 8 to 24 GB. The textures and shapes of a scene must fit in there, or the card borrows from the main memory and gets slow. We have not measured this. The list below helps in both cases.

How to see that the memory is full:

| | |
|---|---|
| Windows | Task Manager (Ctrl + Shift + Esc), Performance. Look at "Memory", and at "Dedicated GPU memory" under GPU |
| Linux | System Monitor, or `free -h`. For NVIDIA cards `nvidia-smi` |
| Mac | Activity Monitor, Memory. "Memory Pressure" yellow or red, or "Swap Used" grows |

A full memory does not stop the work. It only makes it five times slower, and nobody tells you. Stop one program.

When the memory is too small for a scene:

1. Half-size textures: `7_textures/half` holds them for everything that is far away.
2. Take things out that the camera never sees.
3. Repeat one shape instead of copying it (instancing).
4. Lower `CYCLES_CONCURRENT_STATES_MAX`, for example 524288.

## Battery and heat

- Under full load the battery of our laptop lasts about an hour and a half, and many laptops slow the graphics card down without a charger. **Draw only with the charger in.**
- **The long scripts keep the computer awake** by themselves, as long as they run. The screen may go dark, that does no harm.
- Leave the lid open. A closed laptop sleeps all the same, and the drawing stops until you open it. Nothing is lost.
- Leave air under a laptop. On a blanket it gets hot and slow.
- Windows installs updates at night and starts again. Pause them (Settings, Windows Update) before a long job. If it happens: start the script again, it goes on with the next missing picture.

## Disk space

The whole folder has 82 GB, and 71 of them are in `8_work`. When you work, it grows. **You do not need them to watch the film or to use models and sounds.**

| You want to | Keep | Size |
|---|---|---|
| Watch, show, use models and sounds, read | Everything except `8_work` | 11 GB |
| Also change cut, sound, light effects | Also `8_work/4_plates` and `5_clips` | 33 GB |
| Also change fire, rain, storm | Also `2_raw_island_pictures` and `simulations` | 68 GB |
| Everything | The whole folder | 82 GB |

What each working folder holds, what needs it and how to make it again: [8_work/README.md](../8_work/README.md).

**Clean up:** delete folders by hand, so that they go to the recycle bin (the trash), not with a command. Then you can still bring them back. `8_work/temporary`, `look`, `storyboard`, `texture_cache` and `replaced` may always go.

**Try something without risk:** copy the folder `6_code` first (3 MB). If your idea was bad, copy it back. Everything else is safe by itself, because the scripts move old results to `8_work/replaced` and delete nothing.

On a Mac you can even copy the whole project in a minute and without using space, as long as nothing changes in it: select the folder and choose Duplicate. Windows and Linux really copy all 82 GB.

## Smaller films

| For | File or command | Size |
|---|---|---|
| Cinema, television, archive | `1_video/carrier_strike_speakers.mp4` | 981 MB |
| YouTube, Vimeo | The same file. They make it smaller themselves, so give them the best | 981 MB |
| Phone, messenger, website | `1_video/carrier_strike_small.mp4` | 94 MB |
| Mail (limit often 25 MB) | See below | 24 MB |

```
ffmpeg -i 1_video/carrier_strike_headphones.mp4 -vf scale=1280:-2 -c:v libx264 -preset medium -pix_fmt yuv420p -b:v 1850k -maxrate 3700k -bufsize 7400k -c:a aac -b:a 128k -movflags +faststart mail.mp4
```

**Any other size:** megabytes × 8,000 ÷ seconds = kilobits per second for picture and sound together. For 10 MB and 96 seconds: 833, so about 700 for the picture and 128 for the sound. That is too little for this film. Send a [short clip](2_change_the_film.md#6-cut-a-short-clip-for-a-post) instead.

Rain, smoke, waves and film grain are the hardest things for video compression. That is why this film needs more space than a talk of the same length.

## Models in a game, on a phone, in a browser

**1. Smaller pictures first.** They are the biggest part, and nobody sees the difference from some metres away.

```
python 6_code/tools/smaller_textures.py light_models 2 3_game_models/*.glb
```

| All 24 models | Files | Graphics memory |
|---|---|---|
| As they are, for a strong PC | 842 MB | 3,361 MB |
| `2` = half size, for normal PCs and consoles | 349 MB | 841 MB |
| `4` = a quarter, for phones and browsers | 216 MB | 212 MB |

![The same tank with large and small pictures](pictures/light_copy_compared.jpg)

The price: rivets, scratches and dirt get softer. The picture above was taken from 9 metres with a 45 mm lens. How much of the whole picture changes visibly:

| Distance to the tank | Half size | A quarter |
|---|---|---|
| 9 m | 0.3 % | 1.7 % |
| 20 m | 0.03 % | 0.2 % |
| 40 m | 0.01 % | 0.03 % |

So half size is good for nearly everything, and a quarter for things that stay 20 metres away or more.

Shapes, moving parts, names and clips stay exactly the same, so you can mix: the player's jet in full size, the ships on the horizon in a quarter. `parts.json` is copied too, so the folder with the light copies is complete.

> The memory is counted for pictures that the engine packs (BC7, ASTC). A web page that shows a GLB file without packing needs **four times as much**. There, always take the light copies.

**2. Then the draw calls.** Every material of every thing costs one. People, parked aircraft and fences are the first to repair. How: [guide 3](3_use_the_game_models.md#make-them-fast-in-the-game).

**3. Then distance.** People have three versions of themselves (`_LOD0`, `_LOD1`, `_LOD2`). For everything else let the engine make simpler versions.

**A budget to start with**, for 60 pictures a second on a normal PC. These are common values, not measured with these models:

| | Aim for |
|---|---|
| Draw calls | Below 2,000 |
| Triangles in view | Below 5 million |
| Graphics memory for models | Below 2 GB |
| People with moving skeletons near the camera | 20 to 30 |

**Order of work:** build the scene, look at the profiler of your engine, repair the biggest number, look again. Never optimise by feeling.

## Another computer

| Computer | What works |
|---|---|
| Mac with Apple chip and 48 GB or more | Everything. This is what we used |
| Windows or Linux PC with a graphics card for games | The scripts are made for it: they find Blender, take OptiX or CUDA (NVIDIA), HIP (AMD) or oneAPI (Intel) by themselves, and run our simulations on the same card. **Not tested on a real one.** Begin with `00_check_setup.py`, then `04_look.py 17` |
| How much memory for a PC? | We measured only shared memory: 10 to 31 GB for a ship scene. A good guess: 32 GB or more in the PC, 16 GB or more on the card. With less, start with half-size textures and the island scenes |
| Any computer with 24 to 36 GB shared memory | Not tested. From the numbers above: everything except the largest ship scenes |
| 16 GB, or no graphics card | Not tested. Watching, sound, cut and single game models should work. Drawing with the processor alone is many times slower |
| Several graphics cards | Blender uses all cards of the same maker together. The simulations use one |
| Two computers | Share the scenes: `05_render_scenes.py 1 2 3` here, `05_render_scenes.py 4 5 6` there. Copy the raw pictures together, then finish on one |
