# 4_sound: everything you hear

The sounds are a download: `python get_downloads.py sound`, one folder up. Then **double-click [listen.html](listen.html).** Your browser opens it and plays every sound in this folder.

| Folder | What is in it | Size |
|---|---|---|
| `mix/` | Finished sound of the film: stereo, headphones, 7.1.4, and every part alone (effects, radio, song, no song) | 681 MB |
| `music/` | The song of the film, its two parts, a long one for games, five other takes, the written orders | 149 MB |
| `effects/made_by_astra/` | 117 effects: sea, waves, jets, catapult, missiles, explosion, fire, rain, thunder | 239 MB |
| `effects/from_recordings/` | 33 older effects from real recordings. Four are in the film. **Names must be shown**, see [CREDITS.md](../CREDITS.md) | 73 MB |
| `radio/` | 30 radio calls, clean and without radio noise | 9 MB |
| `recordings/` | The real recordings behind the older effects, with their sources | 80 MB |
| `waves/` | Empty in the public copy, [this is why](waves/README.md) | |

**Which file do I take?** The table in [guide 4](../2_guides/4_use_the_sound.md#which-file-for-what) answers it.

**Names of the effects**

- The first word says what it is, the number says which take: `cat_launch_2.wav`.
- `m_...` was made for the flight over the island: rain, thunder, missiles, radar, the big blast. Names without `m_` belong to the ship scenes.
- `bed_...` runs for a long time under a scene and can repeat without a gap.
- `when.json` says at which second the blow, the pass or the ignition happens.
- `prompts.md`, `mission_prompts.md`, `storm_prompts.md` are the written orders for Astra. Good examples when you order your own.

**Change the mix:** `TRIM` in [sound3d.py](../6_code/sound/sound3d.py) and `LINES`, `MUSIC` in [mission_sound.py](../6_code/sound/mission_sound.py), then `python 6_code/run/06_make_sound.py` (2 minutes). How: [guide 4](../2_guides/4_use_the_sound.md#change-the-mix).

**Nobody has checked the mix by ear.** It was measured. Listen before you publish it.
