# 7_textures: paint, rust, badges, sky

The pictures are a download: `python get_downloads.py textures`, one folder up.

All pictures that Blender puts on the shapes. They are painted by scripts, so you can make them again with other numbers, colours or badges. The game models have their own pictures in `3_game_models/textures`.

## What the ends of the names mean

| Ending | What |
|---|---|
| `_color` | Colour |
| `_normal` | Small bumps and dents (OpenGL, green up) |
| `_orm` | Shadow in corners, roughness, metal, in red, green, blue |
| `_layers`, `_data` | Masks: where scratches, rust, salt and paint lie |

## Which file is what

| Files | What | Painted by |
|---|---|---|
| `deck_*` | The whole flight deck with all lines and the number 85 | `textures.py deck` |
| `hull_*` | The hull with rust runs and water lines | `textures.py hull` |
| `nonskid_*`, `panel_*`, `haze_*`, `rust_*`, `steel_*`, `jbd_*`, `skin_*`, `rubber_layers`, `cloth_normal`, `grunge`, `sea_foam`, `wake_foam` | Surfaces that repeat | `textures.py tiles` |
| `decal_color` | Signs and letters | `textures.py decals` |
| `mfd`, `console` | Displays and switches in the cockpit | `textures.py cockpit` |
| `f18_*`, `marks` | Fighter: panel lines, warnings, names, squadron badges | `livery.py f18`, `livery.py marks` |
| `e2d_*`, `mh60_*` | Radar plane, helicopter | `support.py` |
| `army_marks` | Numbers and warning signs of the base | `army_marks.py` |
| `sky.exr`, `horizon.exr` | Light of the sky | `6_code/ship/scene.py` |
| `half/` | The largest ones at half size, for things far away | `textures.py half` |

These are not pictures but numbers:

| Files | What | Made by |
|---|---|---|
| `crew_body.npz`, `crew_cloth.npz` | Bodies of the crew, folds of their clothes | `crew.py`. The cloth takes 45 minutes, so do not delete it |
| `kelvin*.npy`, `ship_*.npz` | Wake behind the ships, shape of the hulls at the water | `sea.py` |

**`src/` holds the originals:** metal, rust, paint, foam, and the four squadron badges. The scripts read them and never change them. **These cannot be made again by a script. Do not delete them.**

## Change something

| I want | Do this |
|---|---|
| Another ship number | `HULL_NO` in [layout.py](../6_code/ship/layout.py), then `python 6_code/run/01_build_ship_scene.py deck` |
| Another squadron badge | A square picture as `src/badge_1.png`. The script cuts the round badge out of its middle, then `python 6_code/run/01_build_ship_scene.py marks` |
| Other marks on the jets | [livery.py](../6_code/planes/livery.py), then `python 6_code/run/01_build_ship_scene.py f18 marks` |
| Everything new | `python 6_code/run/01_build_ship_scene.py tiles deck hull decals cockpit f18 marks e2d mh60 army_marks` |

The old files move to `8_work/replaced`.

**Letters:** the names, numbers and warnings were painted with letters (fonts) that come with a Mac. When you paint them again on Windows or Linux, the scripts take the most similar letters of that system, so they look a little different. The finished pictures here stay as they are until you paint them again. Which letters are used: `python 6_code/computer.py`.
