# 8_work: big working files

> **In the public copy this folder is nearly empty.** It holds only the camera files (`.json`) that the sound needs. The sizes below are those of our computer. The scripts fill the folder on yours.

**You do not need this folder to watch the film or to use the models and sounds.** You need it to change the film without drawing everything again. The numbers show the way of the pictures from step to step.

| Folder | Size | What is in it | Needed for | May it go? | Make it again |
|---|---|---|---|---|---|
| `1_raw_ship_pictures` | 14.4 GB | The ship scenes as Blender drew them, with camera files (`.json`) | Changing haze, hot air or drops on the lens | Pictures yes. **Keep the `.json` files**, sound and light effects read them | `05_render_scenes.py`, 6 h |
| `2_raw_island_pictures` | 16.7 GB | The island scenes, no sky, no fire, with distance | Changing sky, rain, fire, smoke | Yes, but then the weather is fixed | `05_render_scenes.py`, 6½ h |
| `3_island_joined` | empty | Island pictures while sky and fire are put in | Only while `07` works | Yes | By itself |
| `4_plates` | 17.6 GB | All 2,232 clean pictures in film order | Light effects, colour, EffectCraft project | **Keep it as long as you want to change anything** | `07_finish_film.py`, about 1 h, needs folders 1, 2 and `simulations` |
| `5_clips` | 4.7 GB | One clip per shot with light effects (ProRes) | The cut, FilmCraft project | The same | `07_finish_film.py`, 15 min |
| `simulations` | 17.4 GB | Fire 10.4, bow waves 4.6, steam 2.2, sky 0.15 | Drawing, and changing fire and storm | Yes, together with folders 1 and 2 | `02_run_simulations.py`, 67 min |
| `programs` | empty | A place for programs that need no installation: unpack Blender, ffmpeg or the three "Craft" programs in here, and the scripts find them | See [Quick start](../2_guides/1_quick_start.md#install-the-programs) | Yes, when it is empty | |

These appear when you work, and they may always go when you have looked at them:

| Folder | Comes from |
|---|---|
| `temporary` | All scripts: log files and half-finished things. Leave it alone while a script runs. 2.8 GB after the sound was mixed |
| `texture_cache` | Blender: small copies of the textures, 0.7 GB. They save 5 GB of memory on the graphics card. The first start makes them by itself and takes a little longer |
| `look` | `04_look.py` |
| `storyboard` | `03_draw_storyboard.py` |
| `6_new_film` | `07_finish_film.py` |
| `7_new_sound` | `06_make_sound.py` |
| `8_new_game_models` | `09_make_game_models.py` |
| `9_new_stills` | `08_make_stills.py` |
| `check` | The test of the film: sheets with the largest changes between two pictures |
| `replaced` | Everything that a script moved aside, sorted by date. Inside, the folders are the same as in the project: `replaced/2027-01-05_201500/5_projects/carrier.blend` was `5_projects/carrier.blend`. **Look inside before you throw it away** |

## Three good moments to clean up

1. **The film is finished and you like it:** `texture_cache`, `temporary`, `look`, `storyboard`, `check`, `replaced`.
2. **Weather and fire stay as they are:** also `2_raw_island_pictures`, `simulations`, and the `.exr` files in `1_raw_ship_pictures`. That frees about 48 GB. Colour, cut and sound can still be changed.
3. **Nothing will change any more:** the whole folder `8_work`, 71 GB. To change something later you must draw again: one night.

Delete folders by hand, so that they go to the recycle bin (the trash), and empty it some days later. What is deleted there cannot come back. Very large folders are sometimes deleted at once, without the recycle bin: Windows asks before it does that.
