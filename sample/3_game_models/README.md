# 3_game_models: 24 models for games

Ships, aircraft, vehicles, people and a complete military base. Every model exists twice: `.glb` (take this one first) and `.fbx`.

![Ships](../2_guides/pictures/models_ships.jpg)

## Two minutes to the first model

1. Drag `jeep.glb` into your engine, or into an empty Blender scene.
2. It must be about as long as a car. 1 unit = 1 metre.
3. Its front looks along **+X**. Turn it once under an empty parent, then only move the parent.
4. Open `parts.json`, look for `jeep`. There you find every part that moves, its axis and its range.

Everything else, with tables and code: **[guide 3, Use the game models](../2_guides/3_use_the_game_models.md)**.

## What lies here

| Group | Files |
|---|---|
| Ships | `carrier_ship`, `destroyer`, `cruiser`, `supply_ship` |
| Aircraft | `f18`, `e2d`, `mh60` |
| Deck | `deck_gear`, `crew` |
| Vehicles | `launcher`, `loader`, `radar`, `command_post`, `lorry`, `tank`, `flak`, `jeep` |
| Base | `base_buildings`, `base_gear`, `headquarters`, `headquarters_collapse`, `headquarters_ruin` |
| Soldiers | `soldiers`, `weapons` |

| File | What it is for |
|---|---|
| `parts.json` | Every moving part: axis, range, what follows what. Every clip: length, repeat, moments for sound |
| `base_layout.json` | The map of the film's base: 978 things and 41 soldiers with place and direction |
| `materials.json` | Every material: pictures, two-sided or not, glass or not |
| `textures/` | Only the `.fbx` files need it. The `.glb` files carry their pictures inside |

## Too heavy?

All 24 together need 3.4 GB of graphics memory. Light copies with half-size pictures need 0.8 GB:

```
python 6_code/tools/smaller_textures.py light_models 2 3_game_models/*.glb
```

More: [guide 8](../2_guides/8_make_it_faster.md#models-in-a-game-on-a-phone-in-a-browser).

**Not tested:** nobody has opened these files in a game engine yet. They were read back into Blender and compared part by part.
