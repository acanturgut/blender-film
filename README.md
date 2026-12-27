<a href="https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_small.mp4"><img src="media/preview.webp" width="100%" alt="Moving preview of the film: a jet over a group of warships, a wave at the bow, the deck crew, a launch from the catapult, a flight through a gorge, a missile, an explosion, the landing"></a>

# Carrier Strike

A 96-second film about a flight from an aircraft carrier, made in Blender. With it come the agent skill that grew out of the work, 24 models, 150 sounds and all of the code.

Every picture came out of Blender and Python scripts: the ship, the jets, the people, the island, the water and the fire. The song, the radio voices and most of the sounds came out of AI sound tools, the others are real recordings. "We" on this page are one person and an AI agent. The agent wrote the scripts, the person said what looked wrong, and one laptop drew (rendered) the pictures in twelve and a half hours.

The preview above is silent. The film has sound: [small file, 94 MB](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_small.mp4), [full quality for headphones](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_headphones.mp4) or [for loudspeakers](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_speakers.mp4), 981 MB each. A click saves the file on your computer, and you open it from there.

Where to go from here:

- [Make a film of your own](#make-a-film-of-your-own) with the agent skill
- [See how this one was made](#this-film-second-by-second), including the pictures that went wrong
- [Take the ships, jets, vehicles and soldiers](#models-for-your-game) into a game or into your own film
- [Change this film](#change-this-film). All scripts are here, and the first change takes a few minutes

<p>
<picture>
<source media="(prefers-color-scheme: dark)" srcset="media/line_dark.webp">
<img src="media/line_light.webp" width="100%" alt="The whole film as one horizontal strip, 2,304 columns wide, with the names of the main scenes, and below it the loudness of song, noises and radio over 96 seconds">
</picture>
</p>

The whole film in one line. Every column is the middle of one of its 2,304 pictures, and below it lies the sound of the same moment. The gap before the hit is there on purpose: for half a second you hear almost nothing.

## Make a film of your own

The skill teaches your agent to make a film together with you. Ours was made three times. Twice the agent guessed what was wanted, drew for hours, and guessed wrong. Now it asks first, shows the whole film as boxes, and draws only what you have seen and agreed to.

For a film of 30 to 90 seconds we expect one to three days, most of it drawing at night, and about two hours of your own time.

### Install

You need Blender 5.3, Python 3.9 or newer, ffmpeg, Git, a graphics card that Blender can use, and an agent. We work with [Claude Code](https://claude.com/claude-code). All of this was made on a Mac, and nobody has tried it on a real Windows or Linux computer yet. If a step fails there, [tell us](https://github.com/acanturgut/blender-film/issues).

<details open>
<summary>Windows 10 and 11</summary>

Open a terminal (Start menu, type `terminal` or `powershell`) and run these lines one after the other:

```
winget install BlenderFoundation.Blender --version 5.3.0
winget install Python.Python.3.13
winget install Gyan.FFmpeg
winget install Git.Git
winget install Anthropic.ClaudeCode
```

Close that terminal and open a new one, because the old one does not know the new programs yet. Then:

```
python -m pip install numpy pillow
```

Now update the driver of your graphics card, from the page of NVIDIA, AMD or Intel. When Blender does not find a card, an old driver is the usual reason.

</details>

<details>
<summary>Mac</summary>

With [Homebrew](https://brew.sh):

```
brew install --cask blender claude-code
brew install ffmpeg git
python3 -m pip install --user numpy pillow
```

In all commands on this page, write `python3` where you read `python`.

</details>

<details>
<summary>Linux</summary>

For Ubuntu, Debian and Mint. Other systems have the same packages under similar names:

```
sudo apt install python3-numpy python3-pil ffmpeg git
```

Take Blender 5.3 as a `.tar.xz` file from [blender.org](https://www.blender.org/download/) and unpack it in your home folder. The version in the package store of your system often comes without its own Python, and the scripts need that one. Claude Code has [its own installer](https://code.claude.com/docs/en/setup).

In all commands on this page, write `python3` where you read `python`.

</details>

Type `claude` and sign in. The free Claude plan is not enough for Claude Code, it needs a paid one or a Console account. Leave it with `/exit` and give it the skill. These two lines are the same everywhere:

```
claude plugin marketplace add acanturgut/blender-film
claude plugin install blender-film@blender-film
```

For another agent, or without the plugin, copy the folder [skills/blender-film](skills/blender-film) to the place where your agent looks for skills. For Claude Code that is `.claude/skills` in your home folder. The skill consists of text and Python, so other agents can read it too, but we have only tried it with Claude Code.

### Say what you want to see

Make an empty folder, start your agent in it and write one sentence:

> Make me a 30-second film: a night train crosses a mountain bridge in a snowstorm.

We gave exactly this sentence to a fresh agent that had the skill. After one minute it answered, here a little shortened:

> What must be exactly right, and do you have a photo or film that looks right to you? I suggest an older electric locomotive with four coaches on a high stone viaduct, with no real company names. The weight of the train and the snow matter most.
>
> Music? One slow, low cello, with the train and storm in front.
>
> Voices? None. No narrator.
>
> Is there a sound, look or kind of music you hate?
>
> May I download free photos, textures and real sound recordings? I suggest yes. Without them I have to build from general knowledge and make the sounds by script, which will look and sound more artificial.
>
> I'll wait for your yes before building the detailed models and before drawing the final film. Answer in your own words, or write "all as you suggest".

With the answer came this page, made by [storyboard.py](skills/blender-film/scripts/storyboard.py):

![The storyboard page of the film Night train: a timeline with scenes, hits and long sounds, below it the scenes as drawings made of boxes, with camera, light, sound, music and the buttons OK and Change](media/storyboard_page.webp)

### What happens next

The agent stops at six points. It goes on when you say yes, and it does not take silence for a yes.

1. You answer the questions. "All as you suggest" is enough, but do say what you hate. Nobody asked us, so our first film had a narrator, whispers and a choir, and the song was made three times.
2. You look at the storyboard. Click OK or Change under every scene, press *Copy my answer* and paste it back.
3. You watch the film as boxes, in its real length, with the real cameras and rough sound. A scene made of boxes is drawn in one or two minutes, so this is the time to change your mind.
4. You get three to five finished pictures, each next to a photo of the real thing.
5. You watch the whole film in small, with all of its sound.
6. You get the finished film and a list of what was checked and what nobody could check. An agent cannot hear, so somebody has to listen.

Point 3 for our film, and the same two moments when it was finished:

![Left the film made of boxes, right the finished film. Above: the jet in the gorge. Below: the bomb falls towards the base](media/boxes_and_film.webp)

The skill is plain text, so you can read what your agent reads. [SKILL.md](skills/blender-film/SKILL.md) holds the rule and the six stops. The [workflow](skills/blender-film/references/workflow.md) goes through the whole work in fifteen chapters, from the first question to tidying up. The [mistakes](skills/blender-film/references/mistakes.md) are sorted by topic, one line each, and the [tools](skills/blender-film/references/tools.md) come with their traps, free sources and numbers for planning a night of drawing.

## This film, second by second

![The carrier with aircraft on deck, a breaking bow wave, two escort ships behind it and three jets above](sample/1_video/stills/12_whole_group.jpg)

Three jets leave an aircraft carrier in the evening sun, fly through a storm to an island and hit one building. The camera never cuts. It flies on through cloud, sun, smoke, or the display of a cockpit, and always on a beat of the song.

Above is second 39. This ship has 8.8 million triangles and 51 people on it, each with their own task. In the pairs of pictures below, the left one is from our first film and the right one from the finished one. The numbers were measured during the work.

### Second 3, the cockpit

![Left, first film: a dark figure sits far back in a simple cockpit. Right, finished film: the pilot sits further forward, with a proper seat, display and window frame](media/cockpit.webp)

We built the first jet from memory. It looked wrong, and nobody could say why. Then we took drawings and photos, used the known length of the jet as a ruler, and measured. The pilot sat 0.9 metres too far back, and the wheels stood 0.6 metres too far forward.

### Second 14, the bow

![Left, first film: a small stiff wave in front of the carrier. Right, finished film: the bow has dipped in, spray flies up to the anchor and water runs over the lens](media/bow.webp)

"Feels like gliding" was the comment on the first film. Ship and sea did not know about each other, and the wave at the bow was only a shape that moved. Now both read the same wave formula, so the bow dips into a crest that is really there. The water it throws up consists of about a million drops, pushed aside by the real form of the bow, and took 41 minutes to calculate.

### Seconds 15 to 30, on the catapult

![Left, first film: a man in a yellow jacket stands in front of the jet with raised arms. Right, finished film: he waves the jet forward on a wet deck, a helicopter flies behind](media/director.webp)

The man in yellow used to be a statue with moving arms. Now his boots stay where they are on the deck, his hips travel over them, and trunk and arms follow a moment later. His signs are the real ones of a flight deck.

![Left, first film: a nose wheel in front of a flat metal shoe. Right, finished film: a man in green hooks the launch bar into the shuttle](media/catapult.webp)

The first catapult was a flat shoe with two thin tubes. In photos you see what belongs there: a shuttle, a launch bar, a holdback, and a man in green who hooks them together.

![An officer in yellow kneels and touches the deck, behind him the fighter waits in steam and low sun](sample/1_video/stills/09_launch_signal.jpg)

At second 28 the launch officer touches the deck. We put the sun low and almost in front of the camera and made the deck wet, so every light is there twice.

### Seconds 45 to 88, the flight

![Map of the island from above with the path of the leading jet and the seconds of the film, and below it the same flight from the side with its heights](media/map.webp)

Map and path are drawn from the files that made the film. We drew only the path. A script calculates speed, turn and force from it, and a small flight computer moves flaps, rudders, nozzles and wing tips to fit. Please do not try it yourself: the leading jet pulls up to 18 g, and a real one stops at about 7.5.

![The leading jet from behind, tilted between a rock wall and turquoise water](sample/1_video/stills/13_gorge.jpg)

This is second 52.9, the tightest moment, with 7.7 metres between the jet and rock or water.

### Second 64, the launcher

![The same picture four times: the launcher as yellow boxes, as Blender draws it with a black sky, with storm and rain, and with lens and film colours](media/launcher.webp)

One picture on its way. First the boxes. Then what Blender draws: things, light and reflections, and nothing where the sky should be. In the third picture sky, storm, haze and rain have joined, and in the fourth glow, lens, grain and the colours of film.

We keep these apart because Blender needs 9 to 30 seconds for a picture, while the weather of a whole scene can be changed in minutes. The storm was changed many times without drawing a single picture again.

### Second 78.4, the hit

![Six moments: the headquarters in the rain, light in all windows, the walls fly apart, the fire is higher than the hill, a fuel tank goes up, black smoke swallows the fire](media/hit.webp)

From second 78.1 to 80.4. The house consists of 899 pieces. Each one lets go at its own moment and then flies by weight, blast and gravity. Fire and smoke are calculated around the same pieces, so the trails hang on them, which took 23 minutes. The first pictures were still not right, and 17 of them were drawn again the same night.

### Second 92, home

![The leading jet with a red nose and red tails has landed on the wet deck, in front of the island of the ship](sample/1_video/stills/22_landing.jpg)

This and 21 other pictures are in [sample/1_video/stills](sample/1_video/stills). [stills.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/stills.zip) has them with 3840 × 1608 pixels.

### What it took

<table>
<tr><td>From the first sentence to the finished film</td><td>32 hours, three versions</td></tr>
<tr><td>Drawing</td><td>2,232 pictures, 12½ hours</td></tr>
<tr><td>Calculating water, steam and fire</td><td>67 minutes</td></tr>
<tr><td>The base on the island</td><td>978 things, and 72,000 bushes around it</td></tr>
<tr><td>Sound</td><td>150 sounds and 30 radio calls</td></tr>
<tr><td>Code</td><td>111 scripts, 16,200 lines</td></tr>
<tr><td>Computer</td><td>One MacBook Pro with M4 Pro chip and 48 GB of memory</td></tr>
</table>

To read more: [how it was made](sample/2_guides/5_how_it_was_made.md) takes about 15 minutes. [What went wrong](sample/2_guides/6_mistakes_and_fixes.md) lists 127 mistakes with their cause and their repair. If you only have five minutes, read its [checklist](sample/2_guides/6_mistakes_and_fixes.md#checklist-on-one-page).

## Get this repository

For the skill you do not need it. For the models, the sounds, the programs and the code you do.

Click the green *Code* button at the top of this page, then *Download ZIP*, and unpack the file. On Windows, unpack it into a short folder like `C:\film` and not into OneDrive. With Git it is one line:

```
git clone https://github.com/acanturgut/blender-film
```

Then open the folder in which you see `README.md`, and open a terminal there. In Windows 11, right-click an empty place in the folder and choose *Open in Terminal*. In Windows 10, hold Shift while you right-click and choose the line with PowerShell. On a Mac, right-click the folder itself and choose *New Terminal at Folder*. The commands from here on run in that terminal.

## Models for your game

<p>
<picture>
<source media="(prefers-color-scheme: dark)" srcset="media/plate_dark.webp">
<img src="media/plate_light.webp" width="100%" alt="All machines of the film from the side, in their real sizes: supply ship, carrier, cruiser and destroyer, F/A-18E, E-2D, MH-60R, missile launcher, radar, loader, lorry, tank, twin gun, jeep, deck crew in seven colours, fire truck and deck crane">
</picture>
</p>

The ships share one scale, everything below them another. The tiny jet above the carrier is the same jet as in the second row.

There are 24 files, each as GLB and as FBX with textures: ships, aircraft, vehicles, two crews with 87 movement clips, and a complete base. The headquarters is there three times: whole, falling apart, and as a ruin. All sizes are real, one unit is one metre, every nose points along +X. Doors, flaps, wheels, turrets and rotors turn on their real hinges.

You may use them in games that you sell. Write somewhere, for example in the credits, where they come from: *Carrier Strike, github.com/acanturgut/blender-film*.

### Get them

```
python sample/get_downloads.py models
```

This fetches 1.26 GB into `sample/3_game_models`. When your connection breaks, type the same line again and it goes on where it stopped. You can also load [game_models.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/game_models.zip) by hand and unpack it where you like.

### Bring them into your engine

These steps come from the makers of the engines. We have read every file back into Blender, moved every part and played every clip, but nobody has opened them in a game engine yet. Try one model before you plan with all of them.

Put each model under an empty object, turn it once until its nose points where your engine expects the front, and from then on move only the empty object.

#### Blender

*File, Import, glTF 2.0,* then choose a `.glb` file.

#### Godot 4

Drag the `.glb` file into the project. For people, switch off the automatic simpler versions in the import settings, because `crew` and `soldiers` bring their own. Switch looping on for the clips that have `"loop": true` in [parts.json](sample/3_game_models/parts.json).

#### Unity

Open the Package Manager, click its install button (a plus sign), choose *Install package by name* and type `com.unity.cloud.gltfast`. The package is free. Then drag the `.glb` file into the Project window, and from there into the scene. Without the package, take the FBX file, put the folder `textures` next to it, and connect the pictures that end in `_orm` by hand.

#### Unreal Engine 5

Import the `.glb` file. Unreal counts in centimetres, so check that a soldier is about 180 units tall. If rivets look like holes, open the normal map and switch on *Flip Green Channel*.

### Move a part

[parts.json](sample/3_game_models/parts.json) lists every part that moves. This is the canopy of the fighter:

```json
"f18_canopy": {
  "parent": "f18", "move": "turn",
  "axis_glb": [0.0, 0.0, -1.0], "axis_fbx": [0.0, 1.0, 0.0],
  "range": [-38, 0], "unit": "degrees", "positive": "down"
}
```

So you turn the node `f18_canopy` around `axis_glb`. At −38 degrees it is open, at 0 it is closed. The hinge is already in the right place. The axis is the part's own one, so turn in local space: the turret of the tank has the same three numbers, and there they point straight up.

[Guide 3](sample/2_guides/3_use_the_game_models.md) goes on from here: wheels up, a complete launch from the catapult, running tank tracks, walking people, building the whole base from one file, and blowing up the headquarters.

<details>
<summary>All 24 files with triangles, moving parts and sizes</summary>

<!-- models: written by tools/page_pictures.py -->
| File | What | Triangles | Moving parts | MB (GLB / FBX) |
|---|---|--:|--:|--:|
| `carrier_ship` | Carrier 85: hull, deck, island, radars, elevators, catapults, blast deflectors, guns, anchors | 410,023 | 28 | 122 / 13 |
| `f18` | F/A-18E fighter: wings fold, gear, doors, flaps, hook, canopy, nozzles | 79,390 | 37 | 72 / 3 |
| `e2d` | E-2D radar plane with folding wings and turning dish | 62,960 | 47 | 42 / 2 |
| `mh60` | MH-60R helicopter with folding blades and tail | 64,715 | 18 | 44 / 3 |
| `destroyer` | Destroyer 163 | 56,964 | 16 | 47 / 2 |
| `cruiser` | Cruiser 87 | 70,146 | 19 | 45 / 3 |
| `supply_ship` | Supply ship 12 | 68,794 | 9 | 42 / 2 |
| `deck_gear` | Tractors, fire truck, crane, ladders, carts, bombs, missiles, chocks, chains | 55,746 | 44 | 24 / 2 |
| `crew` | Deck crew in seven jersey colours and a pilot, one skeleton | 555,638 | 0 | 67 / 47 |
| `launcher` | Missile launcher with six tubes, on a lorry | 61,220 | 23 | 14 / 2 |
| `loader` | Lorry with a crane that brings new missiles | 43,013 | 23 | 12 / 2 |
| `radar` | Radar lorry, the antenna folds flat for driving | 45,378 | 23 | 13 / 2 |
| `command_post` | Command cabin and generator on a trailer | 7,203 | 3 | 11 / 0.3 |
| `tank` | Battle tank with running tracks | 76,034 | 29 | 17 / 4 |
| `lorry` | Army lorry with bed, canvas and crates, and the same lorry as `fuel_lorry` | 58,441 | 19 | 11 / 2 |
| `flak` | Twin anti-aircraft gun with two seats, and its generator | 36,214 | 12 | 14 / 2 |
| `jeep` | Jeep with machine gun | 26,182 | 10 | 11 / 1 |
| `soldiers` | Five soldiers and their rifle, one skeleton | 374,339 | 0 | 54 / 32 |
| `weapons` | Missile, bomb and rifle, each on its own | 7,428 | 0 | 8 / 0.3 |
| `base_buildings` | 13 houses and tanks: barracks, workshop, guardhouse, pump house, watchtower, bunker, radar tower, shelter, water tower, mast, fuel tanks | 47,304 | 3 | 39 / 2 |
| `base_gear` | 27 things: fence, gates, razor wire, sandbags, camouflage net, signs, containers, crates, barrels, lamps, power poles | 56,934 | 4 | 22 / 2 |
| `headquarters` | Headquarters, whole | 18,073 | 0 | 24 / 0.7 |
| `headquarters_collapse` | The same house falls after the bomb: 899 pieces on bones, one clip | 150,520 | 0 | 52 / 19 |
| `headquarters_ruin` | What is left of it | 150,520 | 0 | 36 / 6 |
<!-- end models -->

</details>

## Sounds, song and radio

150 sounds, the song of the film with a longer version for a game, and 30 radio calls: jets, burners, catapult, sea, wind, rain, thunder, missiles, flares, explosions, falling rubble.

```
python sample/get_downloads.py sound
```

Then open `sample/4_sound/listen.html` in your browser. The page plays every sound and shows its name. [Guide 4](sample/2_guides/4_use_the_sound.md) tells you which one fits what, and how to change the mix of the film.

## Three programs for any film

They belong to the skill, but you can use them without an agent. They need Python, ffmpeg and Blender.

[storyboard.py](skills/blender-film/scripts/storyboard.py) turns a plan into a page like the one of the night train. It refuses as long as something is missing that people forget: the light, the way into the next scene, how long a sound rings out, the real size of a thing. Try it with our example, then copy the example for your own plan:

```
python skills/blender-film/scripts/storyboard.py skills/blender-film/assets/storyboard.example.json
```

[render.py](skills/blender-film/scripts/render.py) draws a Blender file picture by picture. When Blender crashes at night, it starts it again and goes on with the next missing picture. The two numbers are your graphics card, counted from 0, and how many cards you have. With two cards you start it twice, as `0 2` and `1 2`:

```
python skills/blender-film/scripts/render.py scene.blend 0 1 work/frames
```

[check_film.py](skills/blender-film/scripts/check_film.py) looks for missing, black, frozen and flashing pictures, jumps in the light, and sound that breaks off. You can try it with the small version of our film:

```
python sample/get_downloads.py film_small
python skills/blender-film/scripts/check_film.py sample/1_video/carrier_strike_small.mp4
```

After five seconds it says:

```
film      1920 x 804, 2304 pictures, 24 a second, 96.000 s
light     scene changes not compared, because no storyboard.json was given
listen    the sound falls by 20 dB or more within a moment at 77.75 s
sound     -12.0 LUFS (online platforms want about -14), range 3.8, highest peak -0.9 dB
look at   …/rows_1.jpg   each row 12 pictures, from: 0.00, 13.62, 27.25, 40.88, 54.54, 68.17, 81.79, 95.46 s
NO FAULTS FOUND. Now look at the sheets and let a person listen
```

The third line is the silence before the hit. The program cannot know that we wanted it, so it asks you to listen.

## Change this film

Here is a first change that cannot break anything: we make the gorge darker. You need the programs from [Install](#install) and [this repository](#get-this-repository).

1. Open a terminal in the folder `sample`.

2. Fetch the textures and the Blender file with the jets, together 1.16 GB. Then calculate the sky and the flames of the jets, which took 15 seconds on our computer:

   ```
   python get_downloads.py textures projects
   python 6_code/run/02_run_simulations.py sky jets
   ```

3. Look at scene 15. This takes about a minute, the very first time up to five. Then a picture opens that shows three moments of the scene, and the last line tells you where it lies:

   ```
   python 6_code/run/04_look.py 15
   ```

4. Open [6_code/post_production/isle_post.py](sample/6_code/post_production/isle_post.py) in a text editor (in Windows 11, right-click it and choose *Edit in Notepad*) and find the line that begins with `EV = `. Each pair in it is a second of the flight and a brightness. The flight begins at second 42 of the film, and one less is half as bright. Change `(12.6, 1.05), (16.4, 1.05)` into `(12.6, -.2), (16.4, -.2)`, save, and run step 3 again. The first of the three moments stays as it was, the other two are darker.

![Left the gorge before the change, right after it: rock and jet are darker](media/change.webp)

These two pictures come from our own test of the four steps, in a fresh copy of this repository. Every look gets its own folder, so you can always compare.

For a new version of the whole film, your computer first draws all of its pictures. They have 71 GB together with the simulations and are not online. Our laptop needed a night for them. Light effects, cut and sound need three more free programs, and [guide 1](sample/2_guides/1_quick_start.md#install-the-programs) says how to install them. From then on, changes took us this long:

| You want to change | It took us |
|---|---|
| Brightness, colour, glow, rain, haze of a scene | 2 to 9 minutes |
| The mix of the sound | 4 minutes |
| A large still picture from any second | 1½ to 3 minutes |
| A camera, a flight path, houses, soldiers, badges | 15 to 50 minutes for each scene, because it must be drawn again |
| The sea or the explosion | 25 to 41 minutes of calculating, then the scene |

[Guide 2](sample/2_guides/2_change_the_film.md) names the file and the line for each of them, and the scripts tell you what is missing before they start.

## Which computer

To watch, listen and use the models you need nothing special. To make films, the graphics card decides, and then the memory. The scripts calculate on cards from NVIDIA, AMD, Intel and Apple.

Our heaviest scene, the ship with everything on it, wanted 10 to 31 GB. On our laptop processor and graphics card share one memory. For a PC we guess 32 GB of memory and a card with 16 GB. With less, begin with small sets. When the memory is full there is no error, everything only gets five times slower, so run one heavy program at a time. Keep 100 GB of disk space free for a whole film, and plug the laptop in.

Your agent will also use a good number of tokens. We did not count ours.

## If something does not work

| You see | Do this |
|---|---|
| `python` is not found, or the Microsoft Store opens | Open a new terminal. If that does not help, write `py` instead of `python` |
| Blender draws with the processor and needs hours | It found no graphics card. Install a new driver, then look in Blender under *Edit, Preferences, System* whether your card is in the list |
| A program is installed, but the scripts do not find it | Write its place at the top of [sample/6_code/folders.py](sample/6_code/folders.py). All scripts in `sample` ask that one file. For `render.py`, set the variable `BLENDER` to that place |
| The first look at a scene takes five minutes | The graphics card translates all materials once. The next look takes a minute |
| Blender disappears in the middle of a long job | That happened to us about once an hour. Do nothing, the script starts it again |
| The download stopped | Type the same command again. It goes on where it stopped and checks every file at the end |

More of these are in [guide 1](sample/2_guides/1_quick_start.md#when-something-does-not-work). If yours is missing, [open an issue](https://github.com/acanturgut/blender-film/issues) with the last twenty lines from your terminal and the name of your graphics card.

## What nobody has tried yet

The film was made on a Mac. We rewrote all scripts for Windows and Linux and tested them in copies of their folder trees and with Vulkan, the graphics language they use there, but we did not have a real Windows or Linux computer. If you have one, your report helps this project more than anything else, whether it worked or not.

Nobody has made a second complete film with the skill yet. We gave the same order to agents with it and without it and compared their plans. Without it, three of three guessed the music and planned to draw the final film the same evening. With it, five of five asked and waited.

Look closely and you will find faults in our film too. Some soldiers jerk for one picture, and the jets survive turns that no pilot would. The agent that mixed the sound has never heard it.

## Big files

GitHub does not take large files into a repository, so they lie in [Releases](https://github.com/acanturgut/blender-film/releases/tag/sample-1). The script brings any of them to its place. Without a name it only shows the list:

```
python sample/get_downloads.py
python sample/get_downloads.py film_small stills
```

<!-- downloads: written by tools/make_sample.py -->
| | Size | By hand | Name for the script |
|---|---|---|---|
| The film to watch now | 94&nbsp;MB | [carrier_strike_small.mp4](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_small.mp4) | `film_small` |
| The film in best quality, once with 3D sound for headphones, once for loudspeakers | 1.96&nbsp;GB | [headphones](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_headphones.mp4), [loudspeakers](https://github.com/acanturgut/blender-film/releases/download/sample-1/carrier_strike_speakers.mp4) | `film` |
| 22 pictures out of the film, 3840 x 1608 | 253&nbsp;MB | [stills.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/stills.zip) | `stills` |
| 24 files with ships, aircraft, vehicles, people and a base, as GLB and FBX with textures | 1.26&nbsp;GB | [game_models.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/game_models.zip) | `models` |
| Songs, effects, radio voices, real recordings and the finished mixes | 1.12&nbsp;GB | [sound.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/sound.zip) | `sound` |
| Paint, rust, badges and sky, needed to draw or build anything | 882&nbsp;MB | [textures.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/textures.zip) | `textures` |
| Ship and jets as a Blender file, the colours of the film, effects and cut, needed to draw any scene | 276&nbsp;MB | [projects.zip](https://github.com/acanturgut/blender-film/releases/download/sample-1/projects.zip) | `projects` |
| The two earlier films, the film made of boxes, tests | 976&nbsp;MB | [first film](https://github.com/acanturgut/blender-film/releases/download/sample-1/1_first_film_34_seconds.mp4), [second film](https://github.com/acanturgut/blender-film/releases/download/sample-1/2_second_film_44_seconds.mp4), [made of boxes](https://github.com/acanturgut/blender-film/releases/download/sample-1/3_storyboard_film_96_seconds.mp4), [explosion](https://github.com/acanturgut/blender-film/releases/download/sample-1/4_explosion_test.mp4), [director](https://github.com/acanturgut/blender-film/releases/download/sample-1/crew_director.mp4), [launch officer](https://github.com/acanturgut/blender-film/releases/download/sample-1/crew_launch_officer.mp4), [deck crew](https://github.com/acanturgut/blender-film/releases/download/sample-1/yellow_jackets.mp4), [pictures](https://github.com/acanturgut/blender-film/releases/download/sample-1/making_of.zip) | `making_of` |
<!-- end -->

If you load a ZIP file by hand, unpack it into the folder `sample`. Its folders are already right.

## What is where

```
skills/blender-film    the skill: rules, workflow, mistakes, tools, three programs
sample                 the project behind the film
  1_video                22 pictures, and the film after you fetched it
  2_guides               nine guides
  3_game_models          parts.json, base_layout.json, and the models after you fetched them
  4_sound                listen.html, and the sounds after you fetched them
  5_projects             the ship as a Blender file, effects and cut, after you fetched them
  6_code                 all scripts. The eleven that you start lie in 6_code/run
  7_textures             paint, rust, badges and sky, after you fetched them
  8_work                 where the scripts put what they make
  9_making_of            plans, tests, earlier versions
  get_downloads.py       fetches the big files
tools                  how we make this repository out of the project
```

## Licence and credits

The skill and all scripts are under the [MIT licence](LICENSE). Film, pictures, guides, models, textures, songs and effects are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): use and change them, also in things you sell, and write where they come from, for example *Carrier Strike, github.com/acanturgut/blender-film*. Real recordings and the radio voices have their own rules, which stand in [CREDITS.md](sample/CREDITS.md).

Four sounds in the film contain recordings by Robert Scoble, Dsw4, Boštjan Troha and Monika Widzicka. If you show the film, please copy [these lines](sample/CREDITS.md#1-text-for-the-film).

Claude Code wrote the scripts and the guides. Songs, most effects, the badges and the originals of some textures came out of AI tools too, and [CREDITS.md](sample/CREDITS.md) names each of them. Light effects, cut and 3D sound were done with [EffectCraft](https://github.com/storytold/effectcraft), [FilmCraft](https://github.com/storytold/filmcraft) and [SoundCraft](https://github.com/storytold/soundcraft). The bodies of the people grew out of [MakeHuman](http://www.makehumancommunity.org).

The ship, its squadrons, the island and the base are invented. This project has no connection with the U.S. Navy or with any maker of aircraft, ships or vehicles.
