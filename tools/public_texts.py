"""What the texts of the project say differently in the public copy. Used by make_sample.py: CHANGES = {file: [(old, new), ...]}, every old text must stand in the file exactly once. NEW = files that only the public copy has."""
import re

CHANGES = {
'README.md': [
    ('the film, 24 game models, 155 sounds, all scripts, and guides that show how it was done and what went wrong.**',
     """the film, 24 game models, 150 sounds, all scripts, and guides that show how it was done and what went wrong.**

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
> Not online: `8_work`, 71 GB of drawn pictures and simulations. [What works without it](#what-works-in-this-copy)"""),
    ('Double-click the file. Every normal video player can play it.', 'The links download the film. Every normal video player can play it.'),
    ('22 large pictures for posters and posts: [1_video/stills](1_video/stills)', '22 pictures out of the film: [1_video/stills](1_video/stills). In 3840 x 1608 for posters: `python get_downloads.py stills`'),
    ('├── 8_work/             big working files in numbered steps. Can be made again', '├── 8_work/             nearly empty here. The scripts put their big working files into it'),
    ('| [8_work](8_work) | 71 GB | Change the film without drawing everything again |', '| [8_work](8_work) | 71 GB on our computer, not online | Change the film without drawing everything again |'),
    ('**Is 82 GB too much?** (A Mac counts in another way and shows 88 GB.) `8_work` may go when you are happy with the film. The rest has 11 GB. What exactly you lose: [8_work/README.md](8_work/README.md).',
     """### What works in this copy

| I want to | Fetch | Then |
|---|---|---|
| Watch the film | `film_small` or `film` | Nothing else |
| Use the models, sounds or textures | `models`, `sound`, `textures` | Nothing else. [Guide 3](2_guides/3_use_the_game_models.md), [guide 4](2_guides/4_use_the_sound.md) |
| Walk around the ship in Blender | `projects`, `textures` | Open `5_projects/carrier.blend` |
| Change the sound | `sound` | `python 6_code/run/06_make_sound.py`, 2 to 4 minutes |
| See a scene and change it | `textures`, `projects` | [Your first change](2_guides/1_quick_start.md#your-first-change). Every scene needs sky and jet flames (15 seconds of calculating), scenes 1 to 12 and 23 also steam (1 minute), scenes 16 to 23 also fire (25 minutes), scenes 2, 3 and 11 also the bow wave (41 minutes). The script tells you which command is missing |
| Build a game model new | `textures`, `models` | `python 6_code/run/09_make_game_models.py jeep` |
| Finish a whole film of your own out of it | `projects`, `textures`, `sound` | `02_run_simulations.py` (about an hour), `05_render_scenes.py` (one night), `07_finish_film.py` (an hour). Times of an Apple M4 Pro |"""),
    ('**Before you publish the film or a game, copy the text from [CREDITS.md](CREDITS.md).**', '**Before you publish the film or a game, copy the text from [CREDITS.md](CREDITS.md).** The licences stand there too.')],

'CREDITS.md': [
    ('## 1. Text for the film', """## Licences

| What | Licence | In short |
|---|---|---|
| Scripts: `6_code`, `get_downloads.py` | [MIT](../LICENSE) | Do what you like with them, keep the licence text |
| Film, pictures, guides, game models, textures, songs, sound effects | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Use and change them, also in things you sell. Say where they come from: *Carrier Strike, {SITE}* |
| Real recordings (`4_sound/recordings`) and what is made out of them (`4_sound/effects/from_recordings`) | Each recording has its own | Texts 1 and 2 below, details in [4_sound/recordings/CREDITS.md](4_sound/recordings/CREDITS.md) |
| Radio voices (`4_sound/radio`) | For films, videos and games | Library voices of ElevenLabs. Not for training or copying a voice, not as part of a sound collection |

- **Made with AI:** an AI agent wrote the scripts, and the scripts built the pictures. Songs, 117 effects, the squadron badges and the originals of some textures come out of AI tools, named in the table below. Where the law gives nobody a copyright in such things, you need no licence for them.
- **Invented:** the ship, its squadrons, the island and the base. There is no connection with the U.S. Navy or with any maker of aircraft, ships or vehicles, and none of them has approved this film.

## 1. Text for the film"""),
    ('| Texture sources and the four squadron badges | `7_textures/src` | OpenAI\'s image tool, through Codex, then painted into layers here | No, see below |', '| Texture sources and the four squadron badges | `7_textures/src` | OpenAI\'s image tool, through Codex, then painted into layers here | No |'),
    ('| Songs | `4_sound/music` | Astra 6.3 with OpenAI\'s Sound tool | No, see below |', '| Songs | `4_sound/music` | Astra 6.3 with OpenAI\'s Sound tool | No |'),
    ('| 117 sound effects | `4_sound/effects/made_by_astra` | Astra 6.3 with OpenAI\'s Sound tool | No, see below |', '| 117 sound effects | `4_sound/effects/made_by_astra` | Astra 6.3 with OpenAI\'s Sound tool | No |'),
    ('| 38 older sound effects |', '| 33 older sound effects |'),
    ('| Older waves (`wave_*`, `bow_rush_loop`) | `4_sound/effects/from_recordings`, `4_sound/waves` | The surf recording by Luftrum, mixed with water sounds made with ElevenLabs | **Yes**, text 2 |', '| Older waves (`wave_*`, `bow_rush_loop`) | Not online, see [4_sound/waves](4_sound/waves/README.md). You hear them in the second film | The surf recording by Luftrum, mixed with water sounds made with ElevenLabs | **Yes**, text 2 |'),
    ('Penfist (deck crew), Jonathan (helicopter) | No, see below |', 'Penfist (deck crew), Jonathan (helicopter) | No |'),
    ('**See below** means: these were generated with an account of the owner of this project. The terms of that OpenAI or ElevenLabs plan decide how you may use them, for example in a product you sell. Look there before you publish.', 'Songs, effects, badges and voices were made with paid accounts whose terms allow commercial use of the results.')],

'2_guides/1_quick_start.md': [
    ('Double-click one. The picture is the same in all three.', 'The picture is the same in all three.'),
    ('The 22 best moments are in [1_video/stills](../1_video/stills) as large pictures (3840 x 1608).', 'The 22 best moments are in [1_video/stills](../1_video/stills), as large pictures (3840 x 1608) after `python get_downloads.py stills`.'),
    ('## Look around\n', '## Look around\n\nThis is the public copy, so fetch the heavy parts first. This line shows them, and the same line with names behind it brings them:\n\n```\npython get_downloads.py\n```\n'),
    ('and it would upload 82 GB.', 'and it would upload every working file.'),
    ('- It lists every program with its version, lets the graphics card calculate something small, counts the files, and ends with `Everything is there.` or with a list of what is missing.', '- It lists every program with its version, lets the graphics card calculate something small, counts the files, and ends with a list of what is missing. In this public copy the pictures, clips and simulations of `8_work` are always on that list at the beginning.'),
    ('We make scene 10 darker, the moment when the catapult fires. Nothing can break: your new film gets a folder of its own, and the finished film stays where it is.', """**In this public copy the drawn pictures are missing. So take this first change, it needs only Blender and Python:** we make the gorge darker, scene 15.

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

This is the first change for somebody who has drawn all pictures. We make scene 10 darker, the moment when the catapult fires. Nothing can break: your new film gets a folder of its own, and the finished film stays where it is."""),
    ('- **GitHub:** it refuses files over 100 MB. Put only `6_code`, `2_guides`, `README.md` and `CREDITS.md` there (about 5 MB) and the film somewhere else.', '- **GitHub:** it refuses files over 100 MB in a repository, but takes up to 2 GB for each file under *Releases*. That is how this copy is made: [make_sample.py]({SITE}/blob/main/tools/make_sample.py).')],

'2_guides/3_use_the_game_models.md': [('The `.fbx` files need the folder [textures](../3_game_models/textures) next to them', 'The `.fbx` files need the folder `textures` next to them')],
'2_guides/4_use_the_sound.md': [
    ('| The terms of that account decide how you may use them |', '| [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use and change them, also in things you sell, and name this project |'),
    ('| ElevenLabs library voices | The terms of that account |', '| ElevenLabs library voices | For films, videos and games. Not for copying a voice, not as part of a sound collection |'),
    ('For the files made by Astra there is nobody to name.', 'For the files made by Astra this project is enough.'),
    ('| [effects/from_recordings](../4_sound/effects/from_recordings) |', '| `effects/from_recordings` |'),
    ('| [waves](../4_sound/waves) | Raw waves from the first film | MP3 |', '| [waves](../4_sound/waves/README.md) | Not online, the page says why | |'),
    ('| 38 sounds from free recordings: engine loops, horn, alarm, chains, boots, steam, helicopter, tractor | WAV 48 kHz, 24 of them mono |', '| 33 sounds from free recordings: engine loops, horn, alarm, chains, boots, steam, helicopter, tractor | WAV 48 kHz, most of them mono |')],

'4_sound/README.md': [
    ('**Double-click [listen.html](listen.html).** Your browser opens it and plays every sound in this folder.', 'The sounds are a download: `python get_downloads.py sound`, one folder up. Then **double-click [listen.html](listen.html).** Your browser opens it and plays every sound in this folder.'),
    ('| 38 older effects from real recordings.', '| 33 older effects from real recordings.'),
    ('30 radio calls, clean and without radio noise, and the raw takes', '30 radio calls, clean and without radio noise'),
    ('| `waves/` | Water sounds for the older waves | 2 MB |', '| `waves/` | Empty in the public copy, [this is why](waves/README.md) | |')],
'4_sound/radio/README.md': [('Raw takes are in `takes/`, [voices.py](../../6_code/sound/voices.py) cuts the lines `r1` to `r14` out of them.', 'The raw takes are not online. [voices.py](../../6_code/sound/voices.py) cut the lines `r1` to `r14` out of them and shows how that works.')],
'4_sound/listen.html': [
    (re.compile(r'<li><span>[^<]*(?:<small>[^<]*</small>)?</span><audio [^>]*from_recordings/(?:wave_\w+|bow_rush_loop)\.wav"[^>]*></audio></li>'), ''),
    ('src="../1_video/carrier_strike_headphones.mp4"', 'src="../1_video/carrier_strike_small.mp4"')],
'5_projects/README.md': [
    ('# 5_projects: files to open by hand\n', '# 5_projects: files to open by hand\n\nThese files are a download: `python get_downloads.py projects textures`, one folder up.\n'),
    ('The mix in 7.1.4: song, radio, sea, effects. The sounds lie next to it in `Audio Files` (3.7 GB), keep both together', 'The mix in 7.1.4: song, radio, sea, effects. **Not online** (3.7 GB). `python 6_code/run/06_make_sound.py` and then `python 6_code/run/10_use_new_results.py` write it on your computer'),
    ('Without these folders they open empty.', 'In the public copy these folders are missing, so both open without pictures until you have drawn them.')],
'7_textures/README.md': [('# 7_textures: paint, rust, badges, sky\n', '# 7_textures: paint, rust, badges, sky\n\nThe pictures are a download: `python get_downloads.py textures`, one folder up.\n')],
'3_game_models/README.md': [],
'8_work/README.md': [('# 8_work: big working files\n', '# 8_work: big working files\n\n> **In the public copy this folder is nearly empty.** It holds only the camera files (`.json`) that the sound needs. The sizes below are those of our computer. The scripts fill the folder on yours.\n')],
}

NEW = {'4_sound/waves/README.md': """# Why this folder is empty

The older waves (`wave_slam`, `wave_burst`, `wave_over_camera`, `wave_side`, `bow_rush_loop`) contain water sounds that were made with ElevenLabs. Its [terms for sound effects](https://elevenlabs.io/sound-effects-terms) allow them in a film, but not as single files for others. You hear them in the second film in `9_making_of`.

**You lose nothing for the finished film.** Its water comes from `effects/made_by_astra` (`bed_`, `hit_wave`, `hit_bow`, `hit_spray`), and these files are here.

[build_waves.py](../../6_code/sound/build_waves.py) shows how the older waves were built: real surf, slowed down for weight, under two or three slams and bursts. With your own water recordings in this folder it works again. The names it looks for stand in the script.
"""}
