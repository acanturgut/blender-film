# 1. Quick start

From opening the folder to your first own change in about 20 minutes.

- [Watch the film](#watch-the-film)
- [Look around](#look-around)
- [Install the programs](#install-the-programs)
- [Check your computer](#check-your-computer)
- [Your first change](#your-first-change)
- [Give it to somebody](#give-it-to-somebody)
- [When something does not work](#when-something-does-not-work)

---

## Watch the film

| File | For | Size |
|---|---|---|
| [carrier_strike_headphones.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_headphones.mp4) | Headphones. The sound is 3D: jets fly over your head and behind you | 981 MB |
| [carrier_strike_speakers.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_speakers.mp4) | Loudspeakers, TV, editing | 981 MB |
| [carrier_strike_small.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_small.mp4) | Sending to somebody, phone | 94 MB |

The picture is the same in all three. Do not use the headphone version on loudspeakers: its 3D trick only works directly at the ears.

The 22 best moments are in [1_video/stills](../1_video/stills), as large pictures (3840 x 1608) after `python get_downloads.py stills`.

## Look around

This is the public copy, so fetch the heavy parts first. This line shows them, and the same line with names behind it brings them:

```
python get_downloads.py
```

| Open this | What you see |
|---|---|
| [4_sound/listen.html](../4_sound/listen.html) | A page that plays every sound, song and radio call. Double-click it, so that your browser opens it |
| [3_game_models](../3_game_models) | 24 game models. Drag a `.glb` file into an empty Blender scene |
| [9_making_of](../9_making_of) | The two earlier films, the box version of the mission, before and after |
| `5_projects/carrier.blend` | The ship with its jets, crew and escorts, in Blender 5.3 |

A map of the whole folder is in the [README](../README.md).

## Install the programs

**Only watching, listening, or taking models and sounds? Skip this.** For everything else, this is what you need. All of it is free.

| You want to | You need |
|---|---|
| Watch, listen, take pictures and models | Nothing |
| Build models, draw pictures, run simulations | Blender 5.3, and Python 3.9 or newer with `numpy` and `Pillow` |
| Finish the film: light effects, cut, sound | The same, plus `ffmpeg` and three programs called [EffectCraft](https://github.com/storytold/effectcraft), [FilmCraft](https://github.com/storytold/filmcraft), [SoundCraft](https://github.com/storytold/soundcraft) |
| Draw many pictures again | The same, a graphics card that Blender can use, 48 GB of memory for the ship scenes, 100 GB of free space |

### Windows

Windows 10 or 11, 64 bit. Put the project into a short folder like `C:\film`, **not into OneDrive**: many Windows computers keep the desktop and the documents there, and it would upload every working file.

1. Open a terminal (Start menu, type `terminal` or `powershell`) and copy these lines one after the other:

```
winget install BlenderFoundation.Blender --version 5.3.0
```

```
winget install Python.Python.3.13
```

```
winget install Gyan.FFmpeg
```

2. Close the terminal and open a new one, or it does not know the new programs. Then:

```
python -m pip install numpy pillow
```

3. The three programs for effects, cut and sound: open each page, take the newest file for **Windows x64, portable (zip)**, and unpack it into `8_work/programs` in this project. The scripts look there. If you want windows, icons and menus too, take the installer (`.msi`) instead.
   - [EffectCraft](https://github.com/storytold/effectcraft/releases/latest)
   - [FilmCraft](https://github.com/storytold/filmcraft/releases/latest)
   - [SoundCraft](https://github.com/storytold/soundcraft/releases/latest)

4. Update the driver of your graphics card, from the page of NVIDIA, AMD or Intel. Old drivers are the most common reason why Blender does not find the card.

### Linux

1. Python and ffmpeg. The line is for Ubuntu, Debian and Mint, other systems have the same parts under similar names:

```
sudo apt install python3-numpy python3-pil ffmpeg
```

2. Blender 5.3 as a `.tar.xz` file from [blender.org](https://www.blender.org/download/), unpacked into `8_work/programs` or your home folder. Do not take it from the package store of your system: that one often lacks its own Python, and our scripts need it.
3. The three programs: the same pages as above, the file for **Linux x86_64 (tar.gz)**, unpacked into `8_work/programs`.

### Mac

With [Homebrew](https://brew.sh):

```
brew install --cask blender
```

```
brew install ffmpeg effectcraft-cli filmcraft-cli soundcraft-cli
```

```
python3 -m pip install --user numpy pillow
```

If brew gives you a newer Blender than 5.3, take 5.3 from [blender.org](https://www.blender.org/download/).

### All systems

**A program lies somewhere else?** Write its place once, at the top of [6_code/folders.py](../6_code/folders.py). All scripts ask that file, and nothing else knows a place.

## Check your computer

This script only looks. It changes nothing.

```
python 6_code/run/00_check_setup.py
```

- On Linux and Mac the first word is `python3`, here and in all guides.
- How to open a terminal in this folder: [README](../README.md#windows-linux-mac).
- It lists every program with its version, lets the graphics card calculate something small, counts the files, and ends with a list of what is missing. In this public copy the pictures, clips and simulations of `8_work` are always on that list at the beginning.

## Your first change

**In this public copy the drawn pictures are missing. So take this first change, it needs only Blender and Python:** we make the gorge darker, scene 15.

**1. Fetch the textures and the Blender file with the jets (1.16 GB), then let your computer calculate sky and jet flames,** 15 seconds on our computer:

```
python get_downloads.py textures projects
```

```
python 6_code/run/02_run_simulations.py sky jets
```

**2. Look at the scene.** Three small finished pictures, about a minute:

```
python 6_code/run/04_look.py 15
```

**3. Open** [6_code/post_production/isle_post.py](../6_code/post_production/isle_post.py) and look for the line that begins with `EV = `. Each pair is *second of the mission, brightness*. One less is half as bright. Change `(12.6, 1.05), (16.4, 1.05)` into `(12.6, -.2), (16.4, -.2)`.

**4. Look again** with the same command. Every look gets its own folder in `8_work/look`, so before and after lie side by side.

The sound can be changed just as easily: `python get_downloads.py sound`, then [guide 4](4_use_the_sound.md#change-the-mix).

### The same with the whole film

This is the first change for somebody who has drawn all pictures. We make scene 10 darker, the moment when the catapult fires. Nothing can break: your new film gets a folder of its own, and the finished film stays where it is.

**1. Open** [6_code/post_production/grade.py](../6_code/post_production/grade.py) and look for `7: dict(ev=`. Scene 10 is shot 7 in the code ([scene map](2_change_the_film.md#scene-map)).

```python
7: dict(ev=((0, .75), (1.4, .7), (2.0, .25), (3.7, .35)), ...
```

Each pair is *second in the scene, brightness*. One more is twice as bright, one less is half as bright.

**2. Take 0.6 away from every pair except the first:**

```python
7: dict(ev=((0, .75), (1.4, .1), (2.0, -.35), (3.7, -.25)), ...
```

The first pair stays, so the light flows from scene 9 into scene 10 without a jump.

**3. Finish the film again.** Only scene 10 is made new. That takes two to three minutes. The last lines are a test of the whole film, and it must say `FILM OK`. If you darken the first pair too, the test finds the jump: `FAULTS: light jumps from 6 to 7`. These are shot numbers, so it means from scene 9 to 10.

```
python 6_code/run/07_finish_film.py again 10
```

**4. Compare:** the new film is `8_work/6_new_film/carrier_strike_headphones.mp4`. Go to second 30.

**5. Decide:**
- You do not like it: write the old numbers back and run step 3 again.
- You like it: bring it to the front. The old film moves to `8_work/replaced/`, it is not deleted.

```
python 6_code/run/10_use_new_results.py
```

This is how all work in this project goes: **change → look → finish → compare → use**. The next guide shows what else you can change: [2. Change the film](2_change_the_film.md).

## Give it to somebody

| Who | What to copy | Size |
|---|---|---|
| Wants to see it | `1_video/carrier_strike_small.mp4` | 94 MB |
| Wants to show it on a big screen | `1_video` | 2.2 GB |
| Builds a game | `3_game_models`, `4_sound/effects`, `2_guides`, `CREDITS.md` | 1.7 GB |
| Wants to change cut, sound or colour | Everything, but from `8_work` only `4_plates` and `5_clips` | 33 GB |
| Wants to change everything | The whole folder | 82 GB |

- **Read [CREDITS.md](../CREDITS.md) first.** Some names must be shown when you publish the film or a game.
- **After copying or renaming the folder**, run the line below. EffectCraft writes down complete paths and would not find its pictures any more. The line needs a few seconds.
- **Your user name:** the finished films, stills, models, sounds, textures, scripts and guides do not contain it. But Blender, EffectCraft and FilmCraft write the complete path of your folder into `carrier.blend`, `carrier_effects.ecproj`, `carrier_film.fcproj` and many files in `8_work`. Whoever gets these files can read it.
- **On a stick or an outside disk:** use the format exFAT, then Windows, Linux and Mac can all read it.
- **On Linux** copy with `cp -a`, not with `cp -r`. The scripts compare the dates of the pictures in `8_work`, and `cp -r` gives every file a new date.
- **From one system to another:** nothing has to be changed. No file name here is forbidden on Windows, and `10_use_new_results.py projects` writes the paths new.
- **GitHub:** it refuses files over 100 MB in a repository, but takes up to 2 GB for each file under *Releases*. That is how this copy is made: [make_sample.py](https://github.com/acanturgut/blender-film/blob/main/tools/make_sample.py).

```
python 6_code/run/10_use_new_results.py projects
```

## When something does not work

| What you see | Why | What to do |
|---|---|---|
| `python` is not found, or the Microsoft Store opens | Windows has no Python yet, or the terminal is older than the installation | Open a new terminal. Still the same? Write `py` instead of `python` |
| `This Python (...) lacks numpy and pillow` | They belong to another Python on your computer | Copy the line that the message shows. It names the right one |
| `MISSING` something although you installed it | The program lies in an unusual place | Write the place at the top of `6_code/folders.py` |
| Blender draws with the processor (`CPU: ...`), hours instead of seconds | It found no graphics card it can use | New driver. Then look in Blender under Edit, Preferences, System, whether your card is in the list |
| `the graphics card ... cannot run our programs` | The driver has no Vulkan or OpenGL 4.3 | New driver. Or try the other language: the setting `FILM_BACKEND`, see [guide 7](7_tools.md#settings-for-your-computer) |
| The first look at a scene takes up to five minutes | After an update or a change of materials the graphics card must first translate all materials | Wait once. The next look takes about a minute |
| `PROBLEM, see 8_work/temporary/log_....txt` | A step stopped | The last lines on the screen name the reason. The whole story is in that file |
| `not everything is drawn yet, scenes 4 17` | Pictures of these scenes are missing | `python 6_code/run/05_render_scenes.py 4 17` |
| EffectCraft opens the project without pictures | The folder was moved | `python 6_code/run/10_use_new_results.py projects` |
| Blender closes in the middle of a long job | It happened to us about once an hour | Nothing. The script starts it again and goes on with the missing pictures |
| Everything is very slow | Battery, a second heavy program, or full memory | Laptop on the charger, one heavy program at a time. More in [guide 8](8_make_it_faster.md) |
| I changed `effects.py`, `grade.py` or the weather, and the film looks the same | The script compares picture dates and does not see a changed setting | Say which scene: `python 6_code/run/07_finish_film.py again 17` |
| `listen.html` stays silent | Some apps show the page but block its sounds | Open it in a browser: Edge, Chrome, Firefox, Safari |
