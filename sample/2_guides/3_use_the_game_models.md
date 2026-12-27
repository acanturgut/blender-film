# 3. Use the game models

24 models: ships, aircraft, vehicles, people, and a complete military base. They lie in [3_game_models](../3_game_models), each as `.glb` and as `.fbx`.

- [The five facts you need first](#the-five-facts-you-need-first)
- [All models](#all-models)
- [Bring them into your engine](#bring-them-into-your-engine)
- [Make parts move](#make-parts-move)
- [Tank tracks and wheels](#tank-tracks-and-wheels)
- [People](#people)
- [Build the whole base](#build-the-whole-base)
- [Blow up the headquarters](#blow-up-the-headquarters)
- [Make them fast in the game](#make-them-fast-in-the-game)
- [Make a model new](#make-a-model-new)
- [Known limits](#known-limits)

---

## The five facts you need first

1. **Take the `.glb` files** if your engine reads them. Everything is inside: textures, metal map, two-sided cloth. The `.fbx` files need the folder `textures` next to them and some work by hand, see below.
2. **1 unit = 1 metre.** Every model looks along **+X**. Up is Z in the FBX files and Y in the GLB files, as that format requires.
3. **[parts.json](../3_game_models/parts.json) is the instruction book.** It lists every part that moves, its axis, its range and which way is plus, every movement clip with its length and its important moments.
4. **[base_layout.json](../3_game_models/base_layout.json) is the map.** 978 things and 41 soldiers of the film's base with place and direction.
5. **Nobody has opened them in a game engine yet.** We read every file back into Blender, moved every part, played every clip and compared it with the original. Try one model first before you plan with all of them.

## All models

![Aircraft and vehicles](pictures/models_vehicles.jpg)

![Ships](pictures/models_ships.jpg)

![People](pictures/models_people.jpg)

![Houses and things of the base](pictures/models_base.jpg)

![Deck gear and weapons](pictures/models_deck_gear_and_weapons.jpg)

**Ship group**

<!-- ship -->
| File | What | Triangles | Draw calls | Moving parts | Graphics memory | MB (GLB / FBX) |
|---|---|---|---|---|---|---|
| `carrier_ship` | Carrier 85: hull, deck, island, radars, elevators, catapults, blast deflectors, guns, anchors | 410,023 | 202 | 28 | 377 MB | 122 / 13 |
| `f18` | F/A-18E fighter: wings fold, gear, doors, flaps, hook, canopy, nozzles | 79,390 | 179 | 37 | 252 MB | 72 / 3 |
| `e2d` | E-2D radar plane with folding wings and turning dish | 62,960 | 184 | 47 | 158 MB | 42 / 2 |
| `mh60` | MH-60R helicopter with folding blades and tail | 64,715 | 144 | 18 | 159 MB | 44 / 3 |
| `destroyer` | Destroyer 163 | 56,964 | 58 | 16 | 138 MB | 47 / 2 |
| `cruiser` | Cruiser 87 | 70,146 | 68 | 19 | 131 MB | 45 / 3 |
| `supply_ship` | Supply ship 12 | 68,794 | 37 | 9 | 124 MB | 42 / 2 |
| `deck_gear` | Tractors, fire truck, crane, ladders, carts, bombs, missiles, chocks, chains | 55,746 | 156 | 44 | 57 MB | 24 / 2 |
| `crew` | Deck crew in seven jersey colours and a pilot, one skeleton | 555,638 | 805 | 0 | 102 MB | 67 / 47 |
<!-- end -->

**Island base**

<!-- base -->
| File | What | Triangles | Draw calls | Moving parts | Graphics memory | MB (GLB / FBX) |
|---|---|---|---|---|---|---|
| `launcher` | Missile launcher with six tubes, on a lorry | 61,220 | 43 | 23 | 56 MB | 14 / 2 |
| `loader` | Lorry with a crane that brings new missiles | 43,013 | 33 | 23 | 56 MB | 12 / 2 |
| `radar` | Radar lorry, the antenna folds flat for driving | 45,378 | 28 | 23 | 56 MB | 13 / 2 |
| `command_post` | Command cabin and generator on a trailer | 7,203 | 9 | 3 | 69 MB | 11 / 0.3 |
| `tank` | Battle tank with running tracks | 76,034 | 35 | 29 | 56 MB | 17 / 4 |
| `lorry` | Army lorry with bed, canvas and crates, and the same lorry as `fuel_lorry` | 58,441 | 32 | 19 | 56 MB | 11 / 2 |
| `flak` | Twin anti-aircraft gun with two seats, and its generator | 36,214 | 19 | 12 | 59 MB | 14 / 2 |
| `jeep` | Jeep with machine gun | 26,182 | 13 | 10 | 56 MB | 11 / 1 |
| `soldiers` | Five soldiers and their rifle, one skeleton | 374,339 | 18 | 0 | 285 MB | 54 / 32 |
| `weapons` | Missile, bomb and rifle, each on its own | 7,428 | 6 | 0 | 43 MB | 8 / 0.3 |
| `base_buildings` | 13 houses and tanks: barracks, workshop, guardhouse, pump house, watchtower, bunker, radar tower, shelter, water tower, mast, fuel tanks | 47,304 | 31 | 3 | 345 MB | 39 / 2 |
| `base_gear` | 27 things: fence, gates, razor wire, sandbags, camouflage net, signs, containers, crates, barrels, lamps, power poles | 56,934 | 46 | 4 | 109 MB | 22 / 2 |
| `headquarters` | Headquarters, whole | 18,073 | 1 | 0 | 201 MB | 24 / 0.7 |
| `headquarters_collapse` | The same house falls after the bomb: 899 pieces on bones, one clip | 150,520 | 5 | 0 | 207 MB | 52 / 19 |
| `headquarters_ruin` | What is left of it | 150,520 | 10 | 0 | 207 MB | 36 / 6 |
<!-- end -->

- *Draw calls*: how many single pieces the engine must draw for the whole file. For `crew` and `soldiers` that is all people in all levels of detail together. One person needs 25 to 42 in the crew, 1 or 2 among the soldiers.
- *Graphics memory*: when the engine packs the pictures as BC7 or ASTC 4x4, smaller copies included. Several army vehicles share the same pictures, so ten vehicles need far less than ten times 56 MB.
- The numbers are measured in the files. After you made models new: `python 6_code/tools/model_table.py write` puts the new numbers into this guide.

Files with several things inside: `deck_gear` has 16, `base_gear` 27, `base_buildings` 13, `weapons` 3, `lorry` 2. Every thing is one node on the top level with its name (`tractor`, `forklift`, `fence`, `tower` ...). They all stand at the same place in the file, so show only the one you need.

## Bring them into your engine

These notes come from the makers of the engines and from general practice. We have not tried them with these files.

**Godot 4**
- Drag the `.glb` file into the project. Godot makes simpler versions for the distance by itself when it imports a scene ([documentation](https://docs.godotengine.org/en/stable/tutorials/3d/mesh_lod.html)). Switch that off for people: it can break bodies with a skeleton, and ours bring their own levels.
- Clips only repeat by themselves if their name begins or ends with `loop` or `cycle` ([documentation](https://docs.godotengine.org/en/latest/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html)). Ours have plain names. Switch looping on for all clips with `"loop": true` in `parts.json`.

**Unity**
- Unity does not read `.glb` by itself. Open the Package Manager, click its install button (a plus sign), choose *Install package by name* and type `com.unity.cloud.gltfast`. The package is free ([Unity glTFast](https://github.com/Unity-Technologies/com.unity.cloud.gltfast)). Then drag the `.glb` file into the Project window, and from there into the scene.
- To turn a part by hand: click it in the scene, press E, switch the handle from *Global* to *Local*, and pull the ring of its axis. An axis of `[0, 0, -1]` is the blue ring. Unity counts some directions the other way round, so begin with a small angle.
- With FBX: put `textures` next to the files, and connect the `_orm` pictures by hand.

**Unreal Engine 5**
- Import the `.glb` or the `.fbx`. Unreal also looks along +X with Z up, but counts in centimetres. Check that a soldier is about 180 units tall.
- Unreal expects normal maps in DirectX style, ours are in OpenGL style ([discussion](https://forums.unrealengine.com/t/opengl-or-directx-for-normal-maps/1931367)). If rivets look like holes, open the normal map and switch on "Flip Green Channel".

**Every engine**
- Put each model under an empty parent and turn the model once, so that its nose points where your engine expects "forward". Then only ever move the parent.
- `_orm` pictures hold three things: red = shadow in corners, green = roughness, blue = metal. Mark them and the normal maps as *data*, not as colour (sRGB off).
- FBX cannot store "two-sided". Switch it on for glass, clothes, nets and flags.

## Make parts move

Example from `parts.json`, the canopy of the fighter:

```json
"f18_canopy": {
  "parent": "f18", "move": "turn",
  "axis_glb": [0.0, 0.0, -1.0], "axis_fbx": [0.0, 1.0, 0.0],
  "range": [-38, 0], "unit": "degrees", "positive": "down"
}
```

So: turn the node `f18_canopy` around `axis_glb` by an angle between −38 (open) and 0 (closed). The hinge is already in the right place. The axis is the part's own one, so turn in local space, not in the space of the world: the turret of the tank has the same three numbers, and there they point straight up. The whole logic for all 24 models fits into a few lines. Written so that you can move it into any language:

```python
def set_part(model, name, value):
    p = parts[model]["parts"][name]
    node, rest = scene[name], rest_pose[name]            # rest_pose: what every node looked like after loading
    axis = p["axis_glb"]                                 # axis_fbx if you use the FBX files
    if p["move"] == "turn":
        node.rotation = rest.rotation * quaternion(axis, radians(value))
    elif p["move"] == "slide":
        node.position = rest.position + rest.rotation * (axis * value)          # metres
    elif p["move"] == "scale":
        node.scale = value on the two directions across the axis, 1 along it     # exhaust nozzles
    for other, q in parts[model]["parts"].items():       # rams, rods and wheels that hang on this part
        if q.get("follow", {}).get("part") == name:
            set_part(model, other, interpolate(q["follow"]["table"], value))
```

| Word in `parts.json` | Meaning |
|---|---|
| `range` | Smallest and largest value. `endless` = wheels, rotors, radars |
| `positive` | Which way a plus value goes |
| `follow` | This part is pushed by another one. The table says which value belongs to which. Do not move it yourself |
| `switch` | Parts you can hide: an empty launch tube, the canvas of the lorry, the planks under the support legs |
| `optional` | Things you can leave out, with their triangles. For example the pilot |
| `note` | What you must know about this part |

**Three recipes**

| I want | Do this |
|---|---|
| Fighter: wheels up | In this order: `f18_launchbar` to −75, then `f18_linkN`, `f18_braceN`, `f18_gearN`, `f18_gearML`, `f18_gearMR` and all doors to the far end of their range, then slide the three `f18_lid` parts to −0.4 |
| Launcher: ready to fire | It stands on its support legs. Turn `launcher_turn` to the target and `launcher_tubes` to −50, the rams follow. To drive: tubes to 0, the four `launcher_jack...` to 0.2 (legs up), hide `launcher_planks`. Hide `launcher_can1` to `launcher_can6` for empty places |
| Carrier: launch a jet | `JBD2` to 48 (blast deflector up), show `f18_holdback`, `f18_launchbar` to 60, move `Shuttle2` from 0 to 92 metres in about two seconds and carry the jet with it, `JBD2` back to 0 |

Look at any position without an engine (this needs Blender and Python, see [Quick start](1_quick_start.md#install-the-programs)):

```
python 6_code/tools/look_at_model.py 3_game_models/launcher.glb 8_work/look/launcher_ "side;0,-12,3;0,0,2;40" pose=tubes:-50 floor=0
```

## Tank tracks and wheels

**Wheels:** degrees = metres driven ÷ `wheel_radius` × 57.3. The tank has four sizes, they stand in `tracks.wheel_radius`.

**Tracks:** the links do not turn as bones. Four shapes (`run1` to `run4`) show the track at four positions between one link and the next, and you slide through them:

```python
f = metres_driven / 0.16551          # length of one link
x = 4 * (f - floor(f));  k = floor(x)
all four shapes = 0
if k > 0: shape["run%d" % k]       = 1 - (x - k)
if k < 4: shape["run%d" % (k + 1)] = x - k
```

After one link the picture is the same as at the start, so the track runs for ever. Give the left and the right side their own metres and the tank turns correctly.

## People

| | `crew` (ship) | `soldiers` (base) |
|---|---|---|
| Who | Seven jersey colours and a pilot | Rifleman, signaller, gunner, officer, tank driver |
| Bones | 53 | The same 53, and four more for weapon and radio |
| Clips that repeat | 30 | 19 |
| Clips that play once | 19 | 19 |

- **One skeleton for all.** The soldiers can use the crew's clips.
- **Three bodies each:** `_LOD0` close, `_LOD1` middle, `_LOD2` far away (crew: about 5,000 triangles).
- **Own height:** scale a person by `real_height / skeleton_height`, both are in `parts.json`. Without it everybody is 1.77 m tall.
- **The body walks by itself:** place and direction are on the bone `root`. `metres` says how far a clip goes, `turn_degrees` how much it turns. Use the root motion of your engine, or take the movement of `root` away and move the person yourself with `metres / seconds`.
- **Marks:** `"marks": {"touch": 0.94, "launch": 1.62}` in the clip `shoot` means: the hand touches the deck after 0.94 seconds. Start sound and catapult at these moments.
- **Rifle:** hangs on the bone `weapon` and can be left out (`rifle_LOD0`). The muzzle is 0.604 m along the y axis of that bone. Clips that end in `_free` are for empty hands.
- **Gunners:** `gunner_left` and `gunner_right` sit on the two seats of `flak`. Both files say where (`seats`) and how fast the hand wheels turn (`crank_speed`).

Clips of the crew that repeat: `idle`, `ahead`, `turn_left`, `turn_right`, `slow`, `runup`, `work_bar`, `board_hold`, `carry`, `hose`, `push_cart`, `guide_cart`, `polish`, `walk`, `jog`, `dash`, `crouch_walk`, `wind_walk`, `talk`, `listen`, `jetblast`, `lookout`, `wave`, `kneel_watch`, `squat_watch`, `idle_hips`, `idle_arms_crossed`, `idle_hold`, `sit`, `pilot_formation`. Once: `stop`, `brakes_on`, `brakes_off`, `handover`, `check_ends`, `look_round`, `salute`, `shoot`, `shooter`, `hookup`, `checker`, `board`, `holdback`, `tiedown`, `captain`, `turn_away`, `point_sky`, `thumbs_up`, `pilot_launch`.

Clips of the soldiers that repeat: `ready`, `stand`, `kneel`, `aim`, `aim_kneel`, `aim_sky`, `cover`, `prone`, `walk`, `run`, `radio`, `call`, `stand_free`, `kneel_free`, `cover_free`, `walk_free`, `run_free`, `gunner_left`, `gunner_right`. Once: `kneel_down`, `stand_up`, `fire`, `fire_kneel`, `peek`, `dive`, `get_up`, `walk_start`, `walk_stop`, `run_start`, `run_stop`, `run_to_cover`, `climb`, `shout`, `radio_start`, `radio_end`, `call_start`, `call_end`, `shout_free`.

See a person in the middle of a clip:

```
python 6_code/tools/look_at_soldier.py 3_game_models/soldiers.glb 8_work/look/run_ "a;rifleman:run:0.4;-60;.1;3.2;spine_02;50"
```

## Build the whole base

`base_layout.json` places everything as in the film:

```json
"units": "metres and degrees; x to the east, y to the north, z up; the middle of the headquarters is 0, 0, 0",
"things":   [{"file": "headquarters", "model": "headquarters", "at": [0, 0, 0], "turn": 0}, ...],
"soldiers": [{"name": "tower0", "kit": "rifleman", "clip": "stand", "at": [-207.02, -25.75, 7.36], "turn": 166.2}, ...],
"roads":    [{"name": "Road0", "at": [-190, -52], "length": 330, "width": 11, "turn": -4, "surface": "asphalt"}, ...]
```

```python
for t in layout["things"]:
    node = copy_of(t["file"], t["model"])          # the thing "model" in the file "file".glb
    x, y, z = t["at"]
    node.position = (x, z, -y)                     # Y-up engines and GLB files; (x, y, z) where Z is up
    node.rotation_up = radians(t["turn"])          # anticlockwise, seen from above
```

- 692 of the 978 things are fence and razor wire. Draw them as instances (one call for all), not as 692 objects.
- Roads and earth walls are only described as shapes. The island itself is not a model: use your engine's ground tool.

## Blow up the headquarters

1. Show `headquarters` until the bomb hits.
2. In the same picture hide it, show `headquarters_collapse` at the same place, and play its clip `collapse` once.
3. After 11 seconds you may replace it by `headquarters_ruin`. It looks like the last picture of the clip and costs no bones.

| Second in the clip | What happens | Use it for |
|---|---|---|
| 0.06 | The bomb goes through the roof | Dust from the hole |
| 0.15 | Blast | Fire ball, sound, camera kick |
| 8.0 | Most pieces lie still | Switch off the physics of small things |
| 11.1 | All pieces lie still | Change to the ruin |

The house has 899 pieces, each on its own bone. The pieces fall on flat ground at height 0 and fly up to 190 m. In `headquarters_ruin` the part `hq_ruin_far` holds everything that lies more than 45 m away, so you can leave it out. Fire and smoke are not in the models: they were simulated for the film.

## Make them fast in the game

What costs most, in this order:

| Problem | What to do | What you win |
|---|---|---|
| **Many people on deck.** One crew member has up to 42 draw calls | `_LOD1` from about 10 m, `_LOD2` from about 30 m. Merge the materials of the crew into one picture in your engine or in Blender | From about 40 calls to 1 or 2 per person |
| **Fences, lamps, barrels** | Instancing, see above | Hundreds of calls become 1 |
| **Parked aircraft.** 179 draw calls each | Fold the wings once, join everything to one mesh, keep the moving version only for the jet the player uses | About 60 calls instead of 179, because 61 materials stay. Less if you merge them too |
| **Graphics memory.** All 24 files loaded together: 3.4 GB | Light copies, see below. Half the size of a picture is a quarter of the memory | All 24: 0.8 GB, for phones 0.2 GB. One escort ship: 35 MB instead of 138 |
| **Collapse.** 899 bones | Show it only for its 11 seconds, then the ruin | One skinned mesh less |
| **Triangles** | Rarely the problem: carrier, three escorts, 20 fighters and 60 people in the distance have about 2.5 million together | |

**Light copies in one line.** `2` means pictures at half size, `4` a quarter. Shapes, names, moving parts and clips stay the same, so a light model takes the place of the big one without any other change:

```
python 6_code/tools/smaller_textures.py light_models 2 3_game_models/destroyer.glb 3_game_models/cruiser.glb
```

A good mix: the jet of the player in full size, everything on the horizon with `4`.

- **Collision shapes** are not in the files. Use boxes for houses and vehicles, and the simple hull of the deck for people.
- **Automatic simplification** (Godot, Unreal's Nanite, Unity's LOD tools) works well on houses, ships and vehicles. Check wires, fences and antennas: thin things disappear first.
- **Shadows:** let fences and small gear throw no shadow beyond about 50 m.

## Make a model new

The models are built by the same code as the film. Change the code, then:

```
python 6_code/run/09_make_game_models.py draft tank
```

That makes a quick version with small pictures in seconds, in `8_work/temporary/draft_models`. The real one:

```
python 6_code/run/09_make_game_models.py tank
```

The script reads the new file back and compares triangles, size, every moving part and every clip with the original. Then `python 6_code/run/10_use_new_results.py` brings it to the front.

| Model | Code |
|---|---|
| Carrier, deck gear | `6_code/ship/hull.py`, `island.py`, `gear.py` |
| Aircraft | `6_code/planes/hornet.py` (fighter), `support.py` (radar plane, helicopter) |
| Escort ships | `6_code/ship/escort.py` |
| Vehicles and base | `6_code/island_base/army_*.py`, `base.py`, `yard.py`, `target.py` |
| People and movements | `6_code/people/crew.py`, `motion.py`, `soldiers.py` |
| How it becomes a file | `6_code/game_models/export_*.py` |

Check a model for typical faults:

| Fault | Command |
|---|---|
| Faces that are invisible because they look the wrong way | `python 6_code/tools/find_open_backs.py 3_game_models/jeep.glb` |
| Moving parts that cut through others | `python 6_code/tools/find_collisions.py 3_game_models/jeep.glb` |
| Single pictures in which a body jumps | `python 6_code/tools/find_jerks.py 3_game_models/soldiers.glb` |

## Known limits

- Never opened in a game engine, only in Blender.
- Faces do not move: no blinking, no speech.
- Two crew clips (`hookup`, `holdback`) have one very fast moment in the right hand. Blend into them if you see it.
- With the wheels up, the nose tyres of the fighter show about 6 mm below the closed doors.
- Houses and things that stand on the ground have no underside. Their windows are dark panes; you can look into the guardhouse, the open gate of the workshop, the shelter and the watchtower.
- Ship, squadrons, badges and numbers are invented. The base bodies of the people come from MakeHuman, see [CREDITS.md](../CREDITS.md).
