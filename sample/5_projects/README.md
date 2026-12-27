# 5_projects: files to open by hand

These files are a download: `python get_downloads.py projects textures`, one folder up.

| File | Program | What you see |
|---|---|---|
| `carrier.blend` | [Blender](https://www.blender.org) 5.3 | The whole ship with aircraft, crew, vehicles and escorts. 720 MB, so give it a minute |
| `carrier_effects.ecproj` | [EffectCraft](https://github.com/storytold/effectcraft) | Light effects: 14 shots with glow, streaks, sun rays, grain |
| `carrier_film.fcproj` | [FilmCraft](https://github.com/storytold/filmcraft) | The cut: 14 clips and the sound |
| `carrier_sound/carrier_sound.scraft` | [SoundCraft](https://github.com/storytold/soundcraft) | The mix in 7.1.4: song, radio, sea, effects. **Not online** (3.7 GB). `python 6_code/run/06_make_sound.py` and then `python 6_code/run/10_use_new_results.py` write it on your computer |
| `film_curve.cube` | Any video program | The look of the film as a colour table (LUT). Input: ACEScct, output: sRGB |
| `film_curve_light.cube` | EffectCraft | The same look for programs that add the screen curve themselves |

**Good to know**

- **Waves, smoke, sky and moving people are not in `carrier.blend`.** The scripts add them for every picture. The file shows the ship as it stands.
- EffectCraft and FilmCraft read their pictures from `8_work/4_plates` and `8_work/5_clips`. In the public copy these folders are missing, so both open without pictures until you have drawn them.
- **After moving or renaming the project folder**, run `python 6_code/run/10_use_new_results.py projects`. EffectCraft writes down complete paths. **Do it once on every new computer,** because `C:\film\...` on Windows and `/home/...` on Linux are other paths than ours.
- **Save your own version under another name.** The scripts write these files new, and a change by hand would move to `8_work/replaced`.

How to work by hand: [guide 2](../2_guides/2_change_the_film.md#work-by-hand-in-the-three-editing-programs).
