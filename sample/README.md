![Carrier Strike](2_guides/pictures/cover.jpg)

# Carrier Strike

**A 96-second film out of Blender, made completely with code, and everything behind it: the film, 24 game models, 150 sounds, all scripts, and guides that show how it was done and what went wrong.**

> **This is the public copy.** Guides, scripts and small pictures lie here. The heavy parts are downloads. One command shows them, and brings those you name into the right folders:
>
> ```
> python get_downloads.py
> ```
>
> ```
> python get_downloads.py film_small models sound
> ```
>
> Not online: `8_work`, 71 GB of drawn pictures and simulations. [What works without it](#what-works-in-this-copy)

Three jets leave an aircraft carrier in the evening sun, fly through a storm to an island, and hit one building. The camera never cuts. This folder is a **video sample project**: you can watch it, take parts of it for a game, change it, or use its method for a film of your own. **It works on Windows, Linux and Mac,** with the same files and the same commands.

- [Watch it](#watch-it)
- [What do you want to do?](#what-do-you-want-to-do)
- [Windows, Linux, Mac](#windows-linux-mac)
- [The folder](#the-folder)
- [The film in numbers](#the-film-in-numbers)
- [How it was made, in short](#how-it-was-made-in-short)
- [The rules of this folder](#the-rules-of-this-folder)
- [Good to know before you show it](#good-to-know-before-you-show-it)
- [Credits](#credits)

---

## Watch it

| | File |
|---|---|
| **With headphones** (3D sound, best version) | [1_video/carrier_strike_headphones.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_headphones.mp4) |
| **With loudspeakers or on a TV** | [1_video/carrier_strike_speakers.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_speakers.mp4) |
| **To send to somebody** (94 MB) | [1_video/carrier_strike_small.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_small.mp4) |

The links download the film. Every normal video player can play it.

22 pictures out of the film: [1_video/stills](1_video/stills). In 3840 x 1608 for posters: `python get_downloads.py stills`

## What do you want to do?

| I want to | Go to | Time |
|---|---|---|
| Look around and make a first small change | [1. Quick start](2_guides/1_quick_start.md) | 20 min |
| Change colours, cameras, weather, scenes | [2. Change the film](2_guides/2_change_the_film.md) | From 2 min |
| Use the ship, jets, tanks, soldiers in a game | [3. Use the game models](2_guides/3_use_the_game_models.md) | 10 min for the first model |
| Listen to all sounds, change the mix, order new ones | [4. Use the sound](2_guides/4_use_the_sound.md) | From 2 min |
| Understand the whole method | [5. How it was made](2_guides/5_how_it_was_made.md) | 15 min to read |
| Not make our mistakes again | [6. Mistakes and fixes](2_guides/6_mistakes_and_fixes.md) | 5 min for the checklist |
| Know the programs and their traps | [7. Tools](2_guides/7_tools.md) | |
| Save hours, memory, disk space, frames per second | [8. Make it faster](2_guides/8_make_it_faster.md) | |
| Make a film of my own with an AI agent | [9. Start your own film](2_guides/9_start_your_own_film.md) | |

**Only two minutes?** Read the [checklist on one page](2_guides/6_mistakes_and_fixes.md#checklist-on-one-page).

## Windows, Linux, Mac

| | |
|---|---|
| Film, pictures, sounds, models, guides | Just open them. Nothing to install |
| Scripts in `6_code` | The same commands everywhere. They find Blender and the other programs by themselves, and calculate on the graphics card you have: NVIDIA, AMD, Intel or Apple |
| The only difference | The first word of a command. Write `python` on Windows and `python3` on Linux and Mac. All guides show the Windows way |
| Install the programs | Four lines on Windows, two on Linux, two on a Mac: [Quick start](2_guides/1_quick_start.md#install-the-programs) |

**How to type a command:** open this folder, then open a terminal in it.

| | |
|---|---|
| Windows 11 | Right-click an empty place in the folder, **Open in Terminal** |
| Windows 10 | Click into the address line of the folder, type `powershell`, press Enter |
| Linux | Right-click an empty place in the folder, **Open in Terminal** |
| Mac | Open Terminal, type `cd` and a space, drag the folder into the window, press Enter |

The first command only looks around and tells you what is missing:

```
python 6_code/run/00_check_setup.py
```

**To be honest:** the film was made on a Mac, and only there everything ran for real. For Windows and Linux we tested the scripts in rebuilt folder trees of these systems, and the simulations on Vulkan, the graphics language of PCs. Nobody has run it on a real Windows or Linux computer yet. If you are the first one, start with the check above.

## The folder

```
carrier-strike-video-sample/
│
├── 1_video/            THE FILM, for headphones, speakers and phone, and 22 stills
├── 2_guides/           nine guides, read them in this order
├── 3_game_models/      24 models for Unity, Unreal, Godot, as GLB and FBX
├── 4_sound/            songs, effects, radio voices, finished mixes, a page to listen
├── 5_projects/         the files you open in Blender, EffectCraft, FilmCraft, SoundCraft
├── 6_code/             all scripts, in Python. 6_code/run has the eleven you start yourself
├── 7_textures/         paint, rust, badges, sky
├── 8_work/             nearly empty here. The scripts put their big working files into it
├── 9_making_of/        earlier films, storyboard, before and after
│
├── README.md           this page
└── CREDITS.md          who must be named, and the text for it
```

| Folder | Size | You need it to |
|---|---|---|
| [1_video](1_video) | 2.2 GB | Watch |
| [2_guides](2_guides) | 4 MB | Read |
| [3_game_models](3_game_models) | 1.3 GB | Build a game |
| [4_sound](4_sound) | 1.2 GB | Use or change sound |
| [5_projects](5_projects) | 4.3 GB | Work by hand in the programs |
| [6_code](6_code) | 3 MB | Make anything new |
| [7_textures](7_textures) | 0.9 GB | Draw or build anything new |
| [8_work](8_work) | 71 GB on our computer, not online | Change the film without drawing everything again |
| [9_making_of](9_making_of) | 0.9 GB | See how it grew |

### What works in this copy

| I want to | Fetch | Then |
|---|---|---|
| Watch the film | `film_small` or `film` | Nothing else |
| Use the models, sounds or textures | `models`, `sound`, `textures` | Nothing else. [Guide 3](2_guides/3_use_the_game_models.md), [guide 4](2_guides/4_use_the_sound.md) |
| Walk around the ship in Blender | `projects`, `textures` | Open `5_projects/carrier.blend` |
| Change the sound | `sound` | `python 6_code/run/06_make_sound.py`, 2 to 4 minutes |
| See a scene and change it | `textures`, `projects` | [Your first change](2_guides/1_quick_start.md#your-first-change). Every scene needs sky and jet flames (15 seconds of calculating), scenes 1 to 12 and 23 also steam (1 minute), scenes 16 to 23 also fire (25 minutes), scenes 2, 3 and 11 also the bow wave (41 minutes). The script tells you which command is missing |
| Build a game model new | `textures`, `models` | `python 6_code/run/09_make_game_models.py jeep` |
| Finish a whole film of your own out of it | `projects`, `textures`, `sound` | `02_run_simulations.py` (about an hour), `05_render_scenes.py` (one night), `07_finish_film.py` (an hour). Times of an Apple M4 Pro |

## The film in numbers

| | |
|---|---|
| Length | 96 seconds, 24 scenes, one flight without a visible cut |
| Picture | 1920 x 804, 24 pictures a second, 2,304 pictures |
| Drawing | 2,232 pictures with traced light, 12½ hours on one MacBook Pro |
| Ship scene | 8.8 million triangles, 51 people with their own tasks |
| Island base | 978 things in a plan that makes sense, 72,000 bushes |
| The explosion | A house of 899 pieces, fire and smoke calculated in 23 minutes |
| Sound | 3D, 160 beats a minute, every scene change on the beat |
| Code | 111 scripts, 16,200 lines |
| Game models | 24, with moving parts, 5 soldiers and 8 crew members with clips |
| From the first word to the film | 32 hours, three versions |
| Mistakes we wrote down | 127 |

![All scenes](2_guides/pictures/all_scenes.jpg)

## How it was made, in short

```
idea ─► boxes ─► photos and measures ─► models ─► simulations ─► drawing ─► sky, storm, fire ─► light effects ─► cut and sound ─► test
        approve!                                                  one night    can be changed in minutes, without drawing again
```

![One picture in steps](2_guides/pictures/one_picture_in_steps.jpg)

1. **Boxes first.** The whole mission was approved as grey boxes with sound before one real picture was drawn.
2. **Measure, then build.** Aircraft, ship and vehicles follow photos and drawings, down to the hinges.
3. **Physics instead of guessing.** Waves, bow water, steam, fire, flying, cloth and falling pieces are calculated.
4. **Layers instead of one picture.** Things, sky, storm, fire, light effects and grain lie on top of each other.
5. **Every step can be started again,** and a script tests the finished film.

The long version: [5. How it was made](2_guides/5_how_it_was_made.md).

## The rules of this folder

- **Change → look → finish → compare → use.** New results wait in `8_work`. The film in `1_video` changes only when you say so.
- **Nothing is overwritten.** What a script replaces goes to `8_work/replaced/<date>`, in the same folders as in the project.
- **One heavy program at a time,** laptop on the charger. The long scripts keep the computer awake.
- **Numbers show the order.** In the folders, in the guides, and in the scripts of `6_code/run`.
- **Moved or renamed the folder?** One line repairs the project files:

```
python 6_code/run/10_use_new_results.py projects
```

- **Is everything still in order?** This test reads all scripts, paths and links in a second:

```
python 6_code/tools/check_project.py
```

## Good to know before you show it

- **Nobody can check sound by numbers alone.** The mix was measured, not heard, by the AI agent that made it. Listen once with your own ears. It is also louder than planned (−11.9 LUFS).
- **The flying is film flying.** The jets pull up to 18 g, a real one stops at about 7.5.
- **A few soldiers jerk** for one picture in the storm scenes. In the game models this is repaired.
- **The game models were never opened in a game engine.** They were read back into Blender and compared part by part.
- **Ship 85, the squadrons, the island and the base are invented.** Nobody is shown hurt.

All open points: [What is still not right](2_guides/6_mistakes_and_fixes.md#what-is-still-not-right).

## Credits

Four sounds in the film come from recordings whose authors must be named. **Before you publish the film or a game, copy the text from [CREDITS.md](CREDITS.md).** The licences stand there too.
