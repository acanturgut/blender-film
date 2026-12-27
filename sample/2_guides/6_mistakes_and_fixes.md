# 6. Mistakes and fixes

This film was made three times: 34 seconds, 44 seconds, then 96 seconds. Most of the time did not go into the good ideas. It went into repairs. This guide lists all 127 mistakes we wrote down, with the cause, the repair and the rule that would have prevented them.

"We" are the AI agent and the person who made the film together. "The viewer" is the same person, watching the result.

**How to use it:** read the [checklist](#checklist-on-one-page) before every step of your own film. When something looks or sounds wrong, look into the [table of topics](#all-mistakes-by-topic).

- [The twelve most expensive mistakes](#the-twelve-most-expensive-mistakes)
- [Before and after, in pictures](#before-and-after-in-pictures)
- [Checklist on one page](#checklist-on-one-page)
- [All mistakes by topic](#all-mistakes-by-topic)
- [What is still not right](#what-is-still-not-right)

---

## The twelve most expensive mistakes

| | Mistake | What it cost | Do this instead |
|---|---|---|---|
| 1 | **Machines built from memory.** The cockpit was 0.9 m too far back, the wheels 0.6 m too far forward, the catapult had the wrong parts | Fighter, landing gear and catapult built twice, all 11 scenes drawn again: six and a half hours | Measure drawings and photos first. Show close-ups next to photos before you draw the film |
| 2 | **Two Blenders in too little memory.** One ship scene needed up to 31 GB of the 48 GB | Two scenes started again from picture 0, everything else ran far slower than planned | Measure one job, then decide about a second one. See [guide 8](8_make_it_faster.md) |
| 3 | **Music and voices guessed.** A narrator and a soft song that nobody wanted | The song was made three times, the narrator was thrown away | Ask what the viewer hates, not only what they like. Play ten seconds before you build it in |
| 4 | **Hard cuts and a trembling camera** | The film was already delivered. About 230 new pictures and three hours for camera flights | Plan every scene change as one movement, fastest on the cut and on the beat |
| 5 | **Frozen steam.** The steam file had the same name for every picture, so Blender kept showing the first one | 36 finished pictures thrown away, the drawing started again | New file name for every picture. Look at 12 pictures in a row, not at one |
| 6 | **A gap in the wing, found late.** 6 cm of sky in the folding joint | It was in 218 finished pictures. About 300 were drawn again | Look at every joint in front of a bright sky before the final drawing |
| 7 | **One fault repaired at a time.** Lightning, flares, flames, horizon and far clouds, each on its own | 285 pictures were joined again in one night | Look at one complete scene, write down all faults, then repair them together |
| 8 | **People repaired in small steps.** First they stood still, then the boots floated, then the movement looked stiff | Several scenes drawn again. After the third complaint the whole method was changed | When the same complaint comes back, change the method and not the details |
| 9 | **A ship that did not move with the waves** | Ship, sea and bow wave built again. Two rounds of long water simulations were useless, 14 GB of broken files | One wave formula for ship, water, spray and camera. Short tests at final detail first |
| 10 | **Fire that needed many versions.** Balloons, then a fire that died, then pale colours | The big simulation ran again, 17 pictures were drawn again, 184 got new colours | Ragged sources, small turbulence, and judge fire only with the final film colours |
| 11 | **Sound made scene by scene** | Water stopped at every cut. The mix was written new, with 56 new sounds | Sea, wind and engines belong to the whole film. Only hits belong to a moment |
| 12 | **Times promised too early** | The first promise was one hour wrong, after 25 of 756 pictures | Promise only after one complete scene is drawn and checked, and add a reserve |

---

## Before and after, in pictures

**Machines.** Left the first film, right the film as it is now.

![Cockpit, catapult and blast wall before and after](pictures/mistake_machines.jpg)

**Water, people and marks.**

![Bow wave, director and deck number before and after](pictures/mistake_water_and_people.jpg)

**Fire.** Left an early test, right the film.

![Explosion before and after](pictures/mistake_fire.jpg)

More pairs: [cockpit glass, seat and frame](../9_making_of/before_and_after/cockpit.jpg), [light, shadows and wet deck](../9_making_of/before_and_after/light.jpg), [the first two films side by side](../9_making_of/before_and_after/version_one_and_two.jpg). Movement of the crew, old and new as short clips: [director](https://github.com/acanturgut/blender-film/releases/download/sample-1/crew_director.mp4), [launch officer](https://github.com/acanturgut/blender-film/releases/download/sample-1/crew_launch_officer.mp4), [all yellow jackets](https://github.com/acanturgut/blender-film/releases/download/sample-1/yellow_jackets.mp4).

---

## Checklist on one page

**Before you build**
- [ ] Asked about voices, music, effects, and about what the viewer hates
- [ ] Asked on which computers it must run: Windows, Linux, Mac
- [ ] Ten photos and one measured drawing of every main machine
- [ ] The order of all actions checked against real work steps
- [ ] The whole film shown as boxes, with sound, and approved

**Before you draw the film**
- [ ] Close-up of every main object next to a photo
- [ ] Every joint seen in front of a bright sky
- [ ] Every word and number read on every side
- [ ] Every moving part turned through its whole range, parked copies too
- [ ] A script has measured: faces inside out, parts inside each other, feet and hands, paths of people
- [ ] A script has measured for every picture: distance between lens and objects, camera under water or inside stone
- [ ] Glass, steam and fire tested at their strongest moment, with the final film colours
- [ ] One scene drawn completely: memory, time per picture and disk space measured

**While it draws**
- [ ] On the charger, with a pause at 20 % battery
- [ ] It goes on by itself after a crash
- [ ] No setting changes inside a scene
- [ ] Strips of 12 pictures in a row looked at, not only single ones

**Before you say "finished"**
- [ ] Every scene change looked at, picture by picture, and its brightness measured
- [ ] No sound stops at a cut, every hit has its whole tail, one to two seconds of black at the end
- [ ] Loudness, peaks and range measured, and somebody has listened to it
- [ ] The film test says `FILM OK`: `python 6_code/post_production/check.py 1_video`
- [ ] All game models read back, moved and played to the end
- [ ] Tried on every system that the viewer may have, or said clearly that it was not
- [ ] Every number you tell the viewer counted again

---

## All mistakes by topic

| | Topic | Mistakes |
|---|---|---|
| 1 | [Planning and talking with the viewer](#1-planning-and-talking-with-the-viewer) | 7 |
| 2 | [Machines and buildings (aircraft, ship, catapult, vehicles, base)](#2-machines-and-buildings-aircraft-ship-catapult-vehicles-base) | 7 |
| 3 | [People (crew, pilots, soldiers) and their movement](#3-people-crew-pilots-soldiers-and-their-movement) | 8 |
| 4 | [Materials, textures and markings](#4-materials-textures-and-markings) | 7 |
| 5 | [Sea, waves, steam](#5-sea-waves-steam) | 8 |
| 6 | [Fire, smoke, clouds, rain, lightning](#6-fire-smoke-clouds-rain-lightning) | 11 |
| 7 | [Light and rendering quality (noise, flicker, fireflies, glass, reflections)](#7-light-and-rendering-quality-noise-flicker-fireflies-glass-reflections) | 7 |
| 8 | [Camera and scene changes](#8-camera-and-scene-changes) | 8 |
| 9 | [Blender, memory, crashes, battery, disk](#9-blender-memory-crashes-battery-disk) | 9 |
| 10 | [Post-production and cut (compositing, EffectCraft, FilmCraft, ffmpeg)](#10-post-production-and-cut-compositing-effectcraft-filmcraft-ffmpeg) | 9 |
| 11 | [Sound and music (Astra, ElevenLabs, SoundCraft, mix)](#11-sound-and-music-astra-elevenlabs-soundcraft-mix) | 11 |
| 12 | [Game models (GLB, FBX, baking, moving parts, levels of detail)](#12-game-models-glb-fbx-baking-moving-parts-levels-of-detail) | 8 |
| 13 | [How we worked (checks that lied, good news too early, parallel jobs)](#13-how-we-worked-checks-that-lied-good-news-too-early-parallel-jobs) | 11 |
| 14 | [Keeping order in the project](#14-keeping-order-in-the-project) | 10 |
| 15 | [Working on every computer](#15-working-on-every-computer) | 6 |

### 1. Planning and talking with the viewer

#### A narrator nobody wanted

- *Seen:* There was a narrator and whispering in the film. The viewer did not want them.
- *Cause:* A narrator had been mentioned as an idea, and we built one in without playing a short sample first. Our order for the voice even said "whispering".
- *Fix:* The narrator was removed. Only radio talk stayed.
- **Rule:** Before any sound work, ask: narrator, dialogue, radio talk, or no voices at all? Then play ten seconds of the voice before you build it in.

#### Main machines shown too late

- *Seen:* The viewer said that cockpit, landing gear and catapult looked unrealistic. At that moment version one was already rendering.
- *Cause:* No close-ups of the main machines had been approved before the render.
- *Fix:* The faults went on a list for version two, with real sizes and photo links.
- **Rule:** Show a close-up of every main object next to a real photo before the final render.

#### Whole film shown only at the end

- *Seen:* Version two was delivered as finished. Then the viewer said that the sound and the scene changes were not good.
- *Cause:* The notes show no rough cut of the whole film before that.
- *Fix:* The strike mission was first shown as a complete film made of simple boxes, with sound.
- **Rule:** Show a rough cut of the whole film, with sound, before the final render.

#### Long silence

- *Seen:* The viewer had to ask what was going on.
- *Cause:* We had worked for a long time without a message.
- *Fix:* Short status lines from then on.
- **Rule:** Send one short line at every milestone and before every long job.

#### Finish time promised too early

- *Seen:* The time for version one moved from 03:30 to 04:10, 04:20 and 04:30.
- *Cause:* The first promise came after 25 of 756 pictures. Later we found frozen steam, floating boots and slow rendering.
- *Fix:* For the final film we gave one late limit, 12:00. The film was ready at 05:23.
- **Rule:** Promise a time only after one whole scene is rendered and checked, and add a reserve.

#### Actions in the wrong order

- *Seen:* In the plan, a sailor ran away from the jet before the launch bar was set in the catapult.
- *Cause:* Not known any more, because nobody wrote it down.
- *Fix:* The two scenes were swapped.
- **Rule:** Check the order of all actions against the real work steps before you build the scenes.

#### Listening page did not play

- *Seen:* The page with all sounds opened, but none of its 50 players worked.
- *Cause:* The page was opened as a local file (`file://`). The browser panel of the app could not read the sound files next to it.
- *Fix:* A small local web server. After that all 50 players worked.
- **Rule:** Test a page in the same place where the viewer will open it.

### 2. Machines and buildings (aircraft, ship, catapult, vehicles, base)

#### Fighter built from memory

- *Seen:* The cockpit was 0.9 m too far back, the wheels 0.6 m too far forward, the nose too thin and the cockpit glass too long.
- *Cause:* The jet was modelled from memory, not from references.
- *Fix:* A new jet was built from drawings and photos. The measurements are good to about 5 cm.
- **Rule:** Measure side, front and top views, and write down the real sizes before you model.

#### Wrong distance in a measured photo

- *Seen:* Sizes measured in one photo did not fit together.
- *Cause:* The distance of the camera was guessed from the size of a wheel: 13.2 m. The real distance was 18.6 m.
- *Fix:* The lens data inside the photo file (EXIF) gave the right distance.
- **Rule:** Read the EXIF data before you measure anything in a photo.

#### Catapult that could not work

- *Seen:* A flat shoe with oversized bolts and two thin tubes pulled the jet. The blast wall behind it was red-brown.
- *Cause:* The parts were built without photos of a real launch.
- *Fix:* From photos: a long, low steel block, a wide launch bar, steel plates with bolts in the track, and a grey aluminium blast wall.
- **Rule:** Learn how a machine works before you build how it looks.

#### Surfaces inside out

- *Seen:* Numbers on the hull were mirrored.
- *Cause:* All faces of the hull pointed inward (4,489 of 4,489 on one side). 20 other closed parts were also inside out.
- *Fix:* The faces were turned, and a function now corrects every new part. A test picture shows back sides in red.
- **Rule:** Check the direction of all faces by script before you add paint or letters.

#### Moving parts turned the wrong way

- *Seen:* Flaps and wheel doors moved in the wrong direction. The launch bars of parked jets went through the deck.
- *Cause:* The sign of the angle was wrong, plus instead of minus.
- *Fix:* The parts were tested in small pictures, and the signs were corrected.
- **Rule:** Move every part through its whole range once, and test parked copies too.

#### Gap in the folding wing

- *Seen:* The sky was visible through the wing, so the wing looked cut in two.
- *Cause:* The joint where the wing folds had 6 cm of open space.
- *Fix:* The joint was closed, and about 300 pictures were drawn again.
- **Rule:** Look at every joint in front of a bright sky before the final render.

#### Seat through the glass

- *Seen:* The top of the pilot's seat came 3 cm through the cockpit glass. The glass joints also looked bad.
- *Cause:* Nobody had measured the distance between seat and glass.
- *Fix:* The seat now ends 5 cm under the glass, and the frames and joints are new.
- **Rule:** Let a script measure where solid parts pass through each other.

### 3. People (crew, pilots, soldiers) and their movement

#### People without movement

- *Seen:* The crew stood still like statues.
- *Cause:* The first version had only fixed poses and no animation.
- *Fix:* Walking and running got the typical joint angles of a walking and a running person. Weight shifts, deck signals and clothes that move in the wind were added.
- **Rule:** Give every person a real task and a movement before you show the first scene.

#### Floating boots

- *Seen:* Boots stood with the toes up, 3 to 4 cm above the deck.
- *Cause:* The foot angle was wrong by 7.8°, the height by 1.2 cm, and the toes did not bend. An earlier check of the sliding had reported "feet planted".
- *Fix:* Angle, height and toes were corrected, and several scenes were rendered again.
- **Rule:** Measure the height of every foot, not only the sliding, and look at one close-up.

#### Heads snapped round

- *Seen:* When the jet passed, the heads of 11 crew members whipped round. Some hands flipped within one picture.
- *Cause:* The eyes followed the fast jet exactly in every picture.
- *Fix:* The direction of the eyes is now averaged over a short time.
- **Rule:** Measure how fast every joint turns, and smooth each value that jumps in one picture.

#### Same complaint three times

- *Seen:* The movement of the yellow jackets looked bad. It was the third complaint about the crew.
- *Cause:* The earlier repairs changed details, not the method.
- *Fix:* New method: the weight moves from leg to leg, and the arms swing and settle like springs. A script checked 43 movement clips.
- **Rule:** When a complaint comes back, change the method, not the details.

#### One pose for a whole scene

- *Seen:* The director (the person in yellow who guides the jet) held one pose for a whole scene and still stood there in a later one.
- *Cause:* The timing of the actions did not fit the scene.
- *Fix:* New timing: wave the jet in, cross the arms, hand over, kneel.
- **Rule:** Write a time table for every person, with at least one action per scene.

#### People and things in the wrong place

- *Seen:* One walker ran into a cart, another one through the nose of a parked jet. Hoses and two tractors lay in the launch path.
- *Cause:* Positions and paths had not been tested against each other.
- *Fix:* A script draws the deck from above and reports every hit. Parked jets keep 0.45 m distance.
- **Rule:** Test every position and walking path by script on a map from above.

#### Hands did not reach

- *Seen:* The pilot's arm was too short for the control stick. The hands of gunners were up to 25 cm away from their wheels.
- *Cause:* The stick was too far away, and the start angle of the wheels was wrong.
- *Fix:* The stick was moved, and the real wheel position is used. The pilot's wrists are now within 1.2 cm.
- **Rule:** Measure the distance between hand and handle in every pose.

#### Small jerks that stayed in the film (still open)

- *Seen:* A few soldiers jump for one picture: a forearm turns over, an elbow jumps, a boot moves too far.
- *Cause:* An arm angle changed from plus to minus, and one step landed right after the foot lifted.
- *Fix:* Only the game models were repaired, because the film was already finished.
- **Rule:** Measure the joint speeds of all people before the final render.

### 4. Materials, textures and markings

#### Mirrored letters

- *Seen:* Marks on the right side of the jet and letters on the engine sides were mirrored.
- *Cause:* Faces were inside out, or the rule for left and right side was wrong.
- *Fix:* Faces and rule were corrected, and both sides were checked in pictures.
- **Rule:** Read every word and number on every side in a test picture.

#### Hull with leopard spots

- *Seen:* The ship's side had dark rust spots and shiny flakes.
- *Cause:* Paint chips were spread over the whole hull, and shiny steel showed under them.
- *Fix:* Chips mostly below 6.5 m height, rusty metal without shine, and an even grey.
- **Rule:** Put rust and dirt only where water and use would make them, and compare with photos.

#### Dirt not fixed to the object

- *Seen:* Wear patterns would have slid over the moving ship. On vehicles, mud was on the wrong side of moving parts.
- *Cause:* The pattern was fixed to the world, or to the axes of one moving part.
- *Fix:* Every pattern now uses the coordinates of the whole object.
- **Rule:** Before an object moves, check that its pattern moves with it.

#### Lost paints

- *Seen:* Some parts had Blender's plain grey colour.
- *Cause:* A comment in the middle of a code line switched off two paints. A third paint, brass, was never defined.
- *Fix:* The build now lists materials that nobody defined, and stops.
- **Rule:** Let the build stop when a material is missing.

#### Ship rust on a jet

- *Seen:* In close-ups, the landing gear of the jet was rusty and lumpy.
- *Cause:* It used the same white paint as the equipment of the ship.
- *Fix:* The jets got their own smoother white paint without rust.
- **Rule:** Do not use one paint for very different things.

#### Broken lines where two texture views meet

- *Seen:* Light and dark bands on the wing, and a coloured stripe that jumped by centimetres.
- *Cause:* The paint comes from several views (side, top, bottom). Some faces lay in two views at once.
- *Fix:* Each face now uses only one view. Near the stripe this is always the side view.
- **Rule:** Keep long lines inside one texture view.

#### Doubled number

- *Seen:* The ship's number 85 looked doubled.
- *Cause:* The big number was only an outline, with other deck lines running through it. It looked like two numbers on top of each other.
- *Fix:* The bow now has one solid 85, and no line crosses it.
- **Rule:** Use one clear version of each number, because two on top of each other look like a mistake.

### 5. Sea, waves, steam

#### Ship that glided

- *Seen:* The ship seemed to slide over the sea.
- *Cause:* The ship never moved up, down or to the side. Only the water streamed past.
- *Fix:* Everything on board hangs on one invisible object that follows the waves: 0.63 m up and down, 1.1° forward and back, 1.4° to the sides.
- **Rule:** Use one wave formula for ship, water, spray and camera.

#### Bow wave like an ice wall

- *Seen:* The bow wave looked like ice, and the spray could not be seen.
- *Cause:* The wave was only a shaped surface. The 72,000 drops had a radius of 0.5 cm and were blurred by a speed of 15 m/s.
- *Fix:* A real water simulation around the hull, calculated on the graphics card.
- **Rule:** Simulate water where it breaks, and use simple wave surfaces for the open sea.

#### Water simulation exploded

- *Seen:* When the bow dived, the water flew apart, and a third of it was lost.
- *Cause:* Pressure was calculated from the density of the step before. With fine detail this adds energy. We first blamed the size of the box.
- *Fix:* The next density is now predicted before the pressure is calculated.
- **Rule:** Run a short test at the final detail before you start the long simulations.

#### Frozen steam

- *Seen:* Steam and spray stood still in the air for the whole scene.
- *Cause:* The file with the 3D steam (VDB) had the same name for every picture, so Blender kept using the first one.
- *Fix:* A new file name for every picture. The render started again.
- **Rule:** Give simulation files a new name for every picture, and compare several pictures in a row.

#### Black steam

- *Seen:* At full strength the steam turned black.
- *Cause:* The steam was too dense for the light settings.
- *Fix:* Density limited to 0.55 per metre, and 4 volume bounces (light may change direction 4 times inside the steam). The render time stayed the same.
- **Rule:** Test steam at its thickest moment, not at its thin start.

#### Line in the water beside the ship

- *Seen:* A thin zigzag line in the water, and a faint dark line at the edge of the fine water.
- *Cause:* The hull wave was cut off beside the ship, which left a step of 22 cm. The fine water had a groove at its edge.
- *Fix:* The wave runs out everywhere now (step 1.4 cm at most).
- **Rule:** Measure the height difference wherever two water surfaces meet.

#### Sea too narrow

- *Seen:* Pale corners without water in fast camera flights.
- *Cause:* The sea was only 12 % wider than the view. While the shutter was open, the camera turned and moved up to 13 m sideways.
- *Fix:* The sea now grows with the turn and the movement of the camera. Ten pictures were drawn again.
- **Rule:** Build the sea for everything the lens sees while the shutter is open.

#### Bright ring in the foam

- *Seen:* A white ring beside the anchor and white stripes in the foam.
- *Cause:* The foam was too glossy and mirrored the sun about 5 times too brightly.
- *Fix:* Roughness from 0.28 to 0.60, and foam colour from 0.84 to 0.70.
- **Rule:** Make foam matt, and check it where the sun shines on the water.

### 6. Fire, smoke, clouds, rain, lightning

#### Engine flame almost invisible

- *Seen:* The engine flame was burnt out to white, or only a blue edge was visible.
- *Cause:* In Blender 5.3 the object coordinates inside mesh volumes were wrong. Small test scenes proved it.
- *Fix:* The flame was saved as a 3D grid file (VDB), and this worked.
- **Rule:** Test a strange material in a tiny scene before you change the big one.

#### Explosion like balloons

- *Seen:* The explosion was smooth and pale, and the dust looked like cotton balls.
- *Cause:* The sources were round, and small turbulence was missing.
- *Fix:* Turbulence in three sizes, stronger charges, ragged sources, less glow (46 to 10), and dust made by the shock wave.
- **Rule:** Never start fire or smoke from smooth, round shapes.

#### Fire lost in the full-size simulation

- *Seen:* Small tests burnt well, but the fine simulation lost its fire after picture 876.
- *Cause:* The coarse and the fine pressure grids put the open edge in different places. The wind grew up to 61,240 m/s.
- *Fix:* An empty test box showed the fault in 13 seconds per try. Then the edge was corrected.
- **Rule:** Log the highest speed, and stop when it grows without reason.

#### Rocket flame like a chain of balls

- *Seen:* The missile flame was a row of round balls.
- *Cause:* The fire source stood still during each picture, so the sources were 5.9 m apart. It also had too much fuel.
- *Fix:* The source now moves in every small time step, and it gets thinner with height.
- **Rule:** Move fast sources in small steps inside one picture.

#### Fire pale in the final colours

- *Seen:* In the final colours the fire looked like skin or clay.
- *Cause:* The film curve (the last colour step) makes bright orange pale.
- *Fix:* A new colour ramp from deep orange to white. It first turned the dust yellow, so fire and dust were separated by their mix of green and red.
- **Rule:** Judge fire only with the final colours switched on.

#### Fire that lit nothing

- *Seen:* The explosion was bright, but the truck and the tree beside it stayed dark. The dust was a grey wall.
- *Cause:* The light of the fire was too weak, and the dust was too dense.
- *Fix:* Light 3.5 times stronger and golden, thinner dust, and fire light inside the dust.
- **Rule:** Check what the fire does to the ground, the dust, the vehicles and the people.

#### Building reacted at the wrong time

- *Seen:* The house had soot before the explosion, its front turned orange before the walls opened, and lamps kept burning inside the fireball.
- *Cause:* Soot, fire light and lamps were not connected to the time of the blast.
- *Fix:* Soot only on flying pieces, light step by step, and lamps go out at the blast.
- **Rule:** Write a time table for the blast, picture by picture.

#### Lightning wrong in two ways

- *Seen:* The bolt was a row of dashes, and the wet valley turned white like snow.
- *Cause:* The turning camera blurred every piece of the bolt separately. The wet ground mirrored the lamp too strongly.
- *Fix:* The bolt is drawn for one camera moment. Two lamps are used: normal light and weak mirror light.
- **Rule:** Draw lightning without motion blur, and test it on wet ground.

#### Storm like sunny rain

- *Seen:* It rained, but the light was bright, and the rain streaks were thick and white.
- *Cause:* The exposure (picture brightness) was too high, and the clouds were too bright underneath.
- *Fix:* Exposure lowered to about 0, darker clouds, thinner rain with limited highlights.
- **Rule:** Make the storm light first, and add the rain after that.

#### Clouds cut off in a straight line

- *Seen:* Far clouds ended in a straight line, and the horizon had a hard dark line.
- *Cause:* The cloud program stopped after 300 steps, used only 4 samples, and left out the air beyond 15 km.
- *Fix:* The program was corrected, and 146 pictures were joined again.
- **Rule:** Test clouds early from the highest camera position, looking at the horizon.

#### Smoke like a beige square

- *Seen:* From above, the smoke was a flat, beige square.
- *Cause:* The simulated room was only 288 m high, and the dust ended at its wall. Also, sunny haze was laid over the smoke even when the camera looked down.
- *Fix:* A much larger room, and real air calculated for each pixel.
- **Rule:** Make the simulated room much larger than the smoke, and view it from every camera direction.

### 7. Light and rendering quality (noise, flicker, fireflies, glass, reflections)

#### Cockpit glass like a mirror or fur

- *Seen:* The glass was a mirror near the top. Inside the cloud it looked like brown fur.
- *Cause:* The back side of the glass reflected all light. In the cloud, it mirrored the cloud picture all around.
- *Fix:* The glass was built in a new way, and in the cloud it reflects only soft light.
- **Rule:** Test glass with the pilot inside, in every light of the film.

#### Green hull

- *Seen:* Part of the grey hull looked olive green.
- *Cause:* The glow effect spread yellow light from the sun on the water over the hull.
- *Fix:* The glow was corrected in the colour step.
- **Rule:** Compare a grey object before and after every light effect.

#### White dots on blurred edges

- *Seen:* White dots on blurred hills and trees.
- *Cause:* The distance picture has one sample per pixel. Some rays hit the sea 30 km behind the hill and gave a wrong distance. We first blamed the transparency.
- *Fix:* Two filters correct single wrong distances. Sharp edges stay sharp.
- **Rule:** Check the distance picture first when dots appear on blurred edges.

#### More samples than needed

- *Seen:* With 64 samples (light paths per pixel) the render was too slow.
- *Cause:* The number 64 came from version one. Full memory was the bigger reason for the slow render.
- *Fix:* 24, 32, 40 and 64 were compared side by side. No difference was visible, so 24 was used.
- **Rule:** Compare several sample numbers on your most difficult picture before the final render.

#### Black squares from broken numbers

- *Seen:* Small black squares and triangles in smoke trails and at flying pieces.
- *Cause:* Two calculations failed: `tanh` got a number that was too large, and a value was divided by almost zero.
- *Fix:* The input was limited to ±8, and smoke below 0.000001 is skipped.
- **Rule:** Let a script count broken values (NaN) in every finished picture.

#### Burnt-out light

- *Seen:* A rainbow streak at the rocket flame, a jet that turned white, and one picture that was white because of a flare.
- *Cause:* Light values went up to 969.
- *Fix:* Values are rounded off at 15, the picture is limited to 60, and the glow of a flare has a fixed size.
- **Rule:** Limit extreme light values before glow and blur.

#### Settings changed inside a scene

- *Seen:* Nothing in the film, but it would have been a jump in brightness.
- *Cause:* The render method was changed to save memory. It made clear waves about 1 % brighter.
- *Fix:* The two scenes started again from picture 0.
- **Rule:** Never change render settings inside a scene, or start the whole scene again.

### 8. Camera and scene changes

#### Hard cuts between slow cameras

- *Seen:* The scene changes were not smooth at all.
- *Cause:* Slow cameras were joined by hard cuts. In two cuts, left and right also changed sides.
- *Fix:* Neighbouring scenes now share one camera flight, fastest on the cut. The shutter opens longer (0.46 to 0.80) for more blur.
- **Rule:** Plan every scene change as a movement, and put it on a beat of the music.

#### Trembling camera

- *Seen:* The picture trembled all the time.
- *Cause:* The camera shook 7 to 15 times per second. This is partly faster than 24 pictures per second can show. Two scripts both added shake.
- *Fix:* The shake was averaged over a third of a second. Only a real hit gives a soft swing that dies out.
- **Rule:** Shake slowly, and only when something really hits.

#### Wing through the lens

- *Seen:* A short flash at 4.3 seconds, and one grey and one red picture after the launch.
- *Cause:* A wing came as close as 0.2 m, and the camera passed the tail of a parked jet.
- *Fix:* New paths. The wing now passes 1.9 m below the lens. 64 and 19 pictures were drawn again.
- **Rule:** Measure the distance between the lens and every object for every picture.

#### Brightness jumped

- *Seen:* Scenes changed from light to dark in one picture. The pilot's infrared view also switched on and off in one picture.
- *Cause:* Every scene had its own exposure, and the infrared view had no transition.
- *Fix:* Both sides of a cut meet halfway in exposure, white balance and glow. The camera dives into the infrared display.
- **Rule:** Measure the brightness of the last and the first picture at every scene change.

#### Camera inside water or stone

- *Seen:* One picture was under water, others were black.
- *Cause:* The camera did not move with the waves. In the gorge, the relief of the stones grew up to 8 m, so the camera was inside a stone.
- *Fix:* The camera rides on the waves. The stones got only painted relief (bump).
- **Rule:** Test by script whether the camera is inside an object or under water, for every picture.

#### Turns that were much too hard

- *Seen:* The jets turned much too hard, and the camera whipped round.
- *Cause:* The curve between the fixed points swung too far, and the speed was uneven.
- *Fix:* Clean circle arcs: 5 to 18 g (times body weight) instead of 20 to 50 g. The fastest camera turn went from about 3,000 to 439 degrees per second.
- **Rule:** Calculate g and turning speed of every path before you render it.

#### Nothing to see at the big moment

- *Seen:* The flares and the first missile hit were not in the picture. Pictures 606 to 616 showed only blurred ground.
- *Cause:* The camera looked away at that moment.
- *Fix:* A new camera path: flares open like wings, the fireball is behind the jet, and the jet passes the camera.
- **Rule:** List the picture numbers of all big moments, and look at these pictures first.

#### Two film parts did not fit together

- *Seen:* Between ship film and mission there was a jump: 3.4° of tilt, and jets 1.5 m too low.
- *Cause:* One sign was wrong, and the second camera started from standstill.
- *Fix:* The new scene starts with the exact camera and jet values of the old one and blends into its own path.
- **Rule:** Copy position, direction, lens and speed of the last picture into the next part.

### 9. Blender, memory, crashes, battery, disk

#### Memory was full

- *Seen:* Rendering became very slow, and one test render stopped.
- *Cause:* Two ship scenes needed 31 and 26 GB, but our computer has 48 GB. It used 20.9 GB of swap (disk as slow memory).
- *Fix:* Half-size textures for far objects, `CYCLES_CONCURRENT_STATES_MAX=2097152` (29 to 24 GB per Blender), and only one ship render at a time.
- **Rule:** Measure the memory of one render before you start a second one.

#### Blender crashed by chance

- *Seen:* Blender stopped about once per hour with a memory error.
- *Cause:* not found. The crashes came at different places and could not be repeated with the same pictures.
- *Fix:* A loop starts Blender again after about 10 seconds and skips finished pictures. No picture was lost.
- **Rule:** Build every render so that it can stop at any time and continue by itself.

#### Slow start looked like a hang

- *Seen:* The first picture took 167 seconds, and once more than 11 minutes.
- *Cause:* The graphics card first had to translate (compile) the new materials.
- *Fix:* Waiting. The next pictures were much faster.
- **Rule:** Expect a slow first picture after every material change, and do not stop the program too early.

#### Too many heavy programs

- *Seen:* EffectCraft was 5 times slower beside two Blenders. A third Blender stopped the other two for about 2 minutes.
- *Cause:* All programs share one graphics card and one memory.
- *Fix:* Two Blenders take turns with a lock file (a file that says "busy"). Together they made about 6 pictures per minute, one alone 4.5.
- **Rule:** Measure one job, then two, and stop adding when the total speed no longer grows.

#### Slow previews

- *Seen:* Preview pictures in EEVEE (Blender's fast renderer) took about 3 seconds each.
- *Cause:* Shadows used 2.8 of 2.9 seconds.
- *Fix:* `shadow_resolution_scale` 0.5, and no shadows from smoke and clouds: 0.45 seconds at 960 pixels width.
- **Rule:** Measure what costs the time before you make the previews smaller.

#### Disk almost full

- *Seen:* Free space fell from 65 to 27 GB in about one hour, and later to 13 GB.
- *Cause:* Every repaired picture wrote about 0.2 GB of temporary files.
- *Fix:* Old test files were packed. This freed about 23 GB, and nothing was deleted.
- **Rule:** Before a big job, multiply the gigabytes per picture by the number of pictures.

#### Laptop without charger

- *Seen:* During the night render the charger was unplugged. On the next afternoon the work stopped at 7 % and again at 12 % battery.
- *Cause:* Under this heavy work, the battery had only about one hour left.
- *Fix:* The render pauses by itself at 20 % and continues when the charger is back.
- **Rule:** Ask for the charger before a long job, and build an automatic pause.

#### Two Pythons with different libraries

- *Seen:* Scripts stopped because `PIL`, `scipy` or `bpy` was missing.
- *Cause:* Blender has its own Python. It has other libraries than the Python of the computer.
- *Fix:* Every script runs in the Python that has its libraries. Inside Blender, pictures are read with OpenImageIO.
- **Rule:** Write at the top of every script which Python it needs.

#### Plants moved between two render parts

- *Seen:* Bushes would have jumped between two parts of a scene, and grass would have been 15 times thinner.
- *Cause:* The random positions depended on the range of pictures in each run.
- *Fix:* The plant positions are now the same in all runs.
- **Rule:** Give random things their own fixed start number (seed), so that every run makes the same scene.

### 10. Post-production and cut (compositing, EffectCraft, FilmCraft, ffmpeg)

#### EffectCraft got black pictures

- *Seen:* The picture was black, or the program did not find the picture series.
- *Cause:* Blender saves layers with special names, but EffectCraft wants plain R, G and B. It also needs a complete series and ignores soft links (shortcuts to files).
- *Fix:* Clean copies with the channels R, G and B, complete series, and hard links.
- **Rule:** Send one picture through the whole chain before you render the film.

#### Wrong colours in EffectCraft

- *Seen:* Light effects had wrong values, and Blender's film look (AgX) came out wrong.
- *Cause:* The project did not calculate with real light values (linear light). The normal colour tool (OCIO) gave a wrong AgX result.
- *Fix:* A linear 32-bit project and an own colour table (LUT).
- **Rule:** Compare the same picture in Blender and in the next program before you set any effect.

#### Clouds drawn over the jet

- *Seen:* Clouds covered the jet, and the wing edges looked torn.
- *Cause:* The distance information was missing. In Blender's EXR files (pictures with exact light values) it is stored in a later part of the file.
- *Fix:* Every part of the file is now read separately.
- **Rule:** After each new export, check that colour, transparency and distance are really there.

#### Engine flame broke in front of clouds

- *Seen:* The flame disappeared in front of clouds. Against the sky it had a thin bright line.
- *Cause:* A flame has no solid surface, so it got the distance of the far sea. At its edge, light was added twice.
- *Fix:* The flame is treated separately, and light is added once.
- **Rule:** Give flame, smoke and glow their own layer with their own distance.

#### Heat shimmer bent the wing

- *Seen:* Hot air bent the jet's own wing and tail like rubber, and the horizon looked double.
- *Cause:* The effect also moved parts that are near the engine or in front of the hot air.
- *Fix:* The shimmer grows with the distance behind the engine, and edges of near objects are protected.
- **Rule:** Use the distance in every effect that moves pixels.

#### Old files used again

- *Seen:* 12 old pictures in a folder stopped the effects of one scene. Old sky pictures would have come into the new film.
- *Cause:* The scripts skip files that exist, even when these files are old.
- *Fix:* Old files are moved away, and a picture is made again when its source is newer.
- **Rule:** Compare the dates of source and result, not only whether the file exists.

#### Test pictures one picture too early

- *Seen:* We checked the wrong pictures of the film clip.
- *Cause:* ffmpeg rounds when it jumps to a time that lies exactly at half a picture.
- *Fix:* The jump time is set 0.25 picture earlier. A test with pictures 100 to 114 proved it.
- **Rule:** Prove with a short test that your tool returns the right picture.

#### Small traps in ffmpeg and FilmCraft

- *Seen:* Commands stopped with an error.
- *Cause:* Options had changed, or the documentation was wrong.
- *Fix:* `-fps_mode passthrough` instead of `-vsync`, and `d=0.1` instead of `d=.1`. FilmCraft 0.21.1 has no `--headless` option, and it reads ProRes, PNG and TIFF, not EXR.
- **Rule:** Read the help text of the installed version before you write the script.

#### Water on the lens looked painted

- *Seen:* Spray on the lens looked like blobs and pills. It was hard and very short.
- *Cause:* The drops were painted shapes.
- *Fix:* A wall of foam covers the lens within 3 pictures, runs off for about half a second, and bends the picture behind it.
- **Rule:** Copy the real steps: water covers the lens, runs off, and leaves single drops.

### 11. Sound and music (Astra, ElevenLabs, SoundCraft, mix)

#### A rock song that was no rock song

- *Seen:* The first song sounded like an anime song.
- *Cause:* The order asked for a choir, soft keyboards and synth brass, and the guitars were thin samples.
- *Fix:* A new song from real recordings of guitars, bass and drums. In a short test, a sound recogniser gave the new guitars 0.71 of 1, the old ones 0.21.
- **Rule:** Write into the order what is forbidden, for example choir, synth and voices.

#### Tool could do more than expected

- *Seen:* The viewer asked why Astra 6.3 (an AI model) did not make the sounds itself.
- *Cause:* We believed, without a test, that Astra could only put samples together.
- *Fix:* A test tone and a 20-second wave worked. Then Astra made a new song and new sea and jet sounds.
- **Rule:** Give each tool a small test of everything you need before you plan around it.

#### Water sounds stopped at the cut

- *Seen:* The sea stopped suddenly at scene changes, for example at 15.0 seconds.
- *Cause:* Each scene had its own water sound. Waves were cut 0.42 seconds after the change.
- *Fix:* One sea sound runs under the whole film, and every hit keeps its full tail (the sound after the hit).
- **Rule:** Long sounds belong to the film, not to a scene.

#### Everything equally loud

- *Seen:* The mix was a wall of sound without quiet moments.
- *Cause:* Engine and burner sounds were constant and as loud as the song. The burner sound was almost pure noise.
- *Fix:* Every clip got its own loudness, and the song leads by 2 to 6 dB on deck. The loudness range (from quiet to loud) still stayed at 3.6 (goal 8).
- **Rule:** Plan quiet seconds before the loud ones, and measure the loudness range.

#### Music in the 3D headphone model

- *Seen:* The sound of version two was not good enough. The headphone version was one of the causes.
- *Cause:* The finished stereo song went through the head model (a calculation that places sounds around the head).
- *Fix:* Song and radio are now plain stereo. Only the effects are placed in 3D.
- **Rule:** Keep music in plain stereo, also for headphones.

#### Radio calls pushed the effects down

- *Seen:* At each of the 13 radio calls, jets and sea became quieter.
- *Cause:* The radio lowered all effects.
- *Fix:* Only the middle tones of the song go down during a call. Nothing lowers the sea.
- **Rule:** Make room for the voice only in the music, and only in the tones that cover the voice.

#### Radio silent in the 3D mix

- *Seen:* The radio voices were missing (about −100 dB).
- *Cause:* In SoundCraft the track and the bus (a group of tracks) had the same name, "Radio".
- *Fix:* The track got another name. The script now stops when two names are equal.
- **Rule:** Give every track and every bus its own name, and measure each group alone.

#### Waves like thunder

- *Seen:* The first new wave hits sounded like thunder.
- *Cause:* Too much bass, too little splash, and a start that was too hard.
- *Fix:* Less bass, more splash and a softer start.
- **Rule:** Compare every made sound with a real recording of the same thing.

#### Last chord cut off

- *Seen:* The song stopped suddenly at the end of the film.
- *Cause:* The song was exactly as long as the film (43.0 seconds), so the chord could not ring out.
- *Fix:* The end of the chord came from another take, and the film became 44.5 seconds long.
- **Rule:** Add 1 to 2 seconds of black at the end, so that the sound can ring out.

#### Sound file could not be opened

- *Seen:* Python stopped with `unknown format: 65534`. This happened at least four times.
- *Cause:* ffmpeg writes 24-bit WAV files with a special header. Python's `wave` cannot read it.
- *Fix:* The files were saved as 16-bit (`pcm_s16le`).
- **Rule:** Save working sound files as 16-bit WAV, or read them through ffmpeg.

#### One order for too many sounds

- *Seen:* A whole burst of flares failed three times. In the big order for sea and air sounds, 12 files were missing.
- *Cause:* The order asked for a series of pops in one sound.
- *Fix:* Single pops were ordered. Two of three were good.
- **Rule:** Order one simple sound at a time, ask for several takes, and build the series yourself.

### 12. Game models (GLB, FBX, baking, moving parts, levels of detail)

#### Wrong faces

- *Seen:* Some window panes were invisible from behind, and the jeep had black rectangles.
- *Cause:* 17 parts per soldier were inside out, thin parts had only one side, and two faces lay in one plane.
- *Fix:* Faces were turned, thin parts got a back, double faces were moved apart. The ruin went from 14.8 % to 0.18 % wrong faces.
- **Rule:** Count wrong faces by script, with a limit such as 0.5 %.

#### All paints grey-brown

- *Seen:* Red, green and yellow parts all had the same grey-brown colour.
- *Cause:* A cleaning step deleted the list of materials (`materials.clear()`), so every face used the first material.
- *Fix:* The step was repaired, and a test with six colours proved it. Everything baked before (baking = painting light and colour into texture files) had wrong colours.
- **Rule:** Run a test with known colours before every big bake.

#### Texture space wasted

- *Seen:* Only 26 % of the texture sheet was used.
- *Cause:* The empty border around each piece was calculated for the small draft size. The hidden inside of the headquarters was also on the sheet (36,010 m²).
- *Fix:* Border for the full size: 53 to 56 % used. Without hidden walls the headquarters needs 12,020 m².
- **Rule:** Check how much of the sheet is used before the long bake.

#### Flag with holes

- *Seen:* The flag had holes and was visible from one side only.
- *Cause:* It used the material for worn paint, and it had only one side.
- *Fix:* A cloth material of its own and two real sides.
- **Rule:** Give flags and cloth two real sides, because FBX files cannot store the setting "two-sided".

#### Movement clips with the wrong length

- *Seen:* Soldier clips were 1.25 times too long. At the end of the collapse, pieces hung in the air.
- *Cause:* The export ran at 24 pictures per second instead of 30. The collapse clip ended before the last piece landed, at 10.4 seconds.
- *Fix:* The export sets the speed itself, and the collapse clip is 11 seconds long.
- **Rule:** Load every exported clip again, and play it to the end.

#### Small letters disappeared

- *Seen:* A sign in the fighter had no text after the model was made lighter (fewer triangles).
- *Cause:* The letters were lost when the model was made lighter.
- *Fix:* The letters are added after this step, bigger and 2 mm above the surface.
- **Rule:** Add thin letters and marks only after you have made the model lighter.

#### Faults that the film camera never showed

- *Seen:* Cylinder and rod of the crane were not in line (about 32°). Gunners' boots went 20 cm through the floor plate.
- *Cause:* The film hid these places, so nobody saw the faults.
- *Fix:* The game models got a new crane and a new sitting pose. The film was not changed.
- **Rule:** Look at every film model from all sides before you use it in a game.

#### Never opened in a game engine (still open)

- *Seen:* The models load correctly in Blender. Nobody has opened them in a game engine.
- *Cause:* This test was not done.
- *Fix:* The limits are written down. For example, FBX files cannot store "two-sided", so you must switch it on after the import.
- **Rule:** Open GLB and FBX files in the real engine before you call them finished.

### 13. How we worked (checks that lied, good news too early, parallel jobs)

#### Old pictures were checked

- *Seen:* We judged a picture, but the new one was not finished yet. This happened several times.
- *Cause:* The old file was still there, or the script had stopped with an error before it could draw.
- *Fix:* Look at the time of the file and at the log first.
- **Rule:** Move the old test picture away before you make a new one.

#### Single pictures hid the faults

- *Seen:* Single pictures looked like a real film. But steam stood still, heads snapped round, and a wing flashed through the lens.
- *Cause:* The first checks looked at single pictures only.
- *Fix:* Strips of pictures in a row, and a script that compares every picture with its neighbours.
- **Rule:** Look at 12 pictures in a row for every movement and every scene change.

#### Scripts said "OK" after an error

- *Seen:* The render loop always printed "exit 0" (success). A sound mix failed, and the old files stayed in place.
- *Cause:* The loop printed the result of the command `date`, not the result of Blender.
- *Fix:* A new loop reports the real result and starts again after an error.
- **Rule:** Save the result right after the command, and check that a new file really exists.

#### The check itself was wrong

- *Seen:* The film test reported a fault, but the light only changed slowly. A preview showed black dots that were not in the film.
- *Cause:* One fixed limit was used for every scene, and the preview script had its own number error.
- *Fix:* A jump now counts only when it is much bigger than its neighbours.
- **Rule:** Test every check with one good and one bad example before you trust it.

#### Good news told too early

- *Seen:* The climb was reported with "no faults found". About 90 minutes later the wing gap was found in 218 finished pictures. Another message said 21 new pictures, but it was 17.
- *Cause:* The checks had not looked at the wing joint, and nobody had counted the pictures again.
- *Fix:* We corrected both in later messages.
- **Rule:** Say exactly what you checked, and count the files again before you write a number.

#### A repair broke something else

- *Seen:* After one sound function was deleted, the mix failed. After a stricter foot setting, straight knees jumped 2.7 cm in one picture.
- *Cause:* A needed list was deleted together with the function. The new limit (0.002) was too tight.
- *Fix:* The list was restored, and the knee got a smooth transition.
- **Rule:** After every repair, test the repaired part and everything beside it.

#### A delete command was refused

- *Seen:* The safety system of the AI tool stopped a command that would have deleted old pictures and test folders.
- *Cause:* The command (`rm`) deletes files for good, without asking.
- *Fix:* The run scripts of this project never delete. Old things move to `8_work/replaced/` with date and time.
- **Rule:** Let scripts move things aside. Deleting is a decision for a person who has seen the list.

#### Comments switched off code

- *Seen:* The same small error came back six times. Two paints were lost, and programs did not start or stopped.
- *Cause:* A comment stood in the middle of a line. Everything behind it was ignored.
- *Fix:* Comments were removed or moved to their own line.
- **Rule:** Never put a comment inside a one-line piece of code.

#### Two things with the same name

- *Seen:* The fire simulation wrote into a folder with the name of its program. A landing test and an export stopped with errors.
- *Cause:* A folder, a list (`L`) and a function (`skin`) had the name of a program or module.
- *Fix:* New names, and a script that looks for hidden names.
- **Rule:** Never use the name of a program, module or folder a second time.

#### First explanation was wrong

- *Seen:* Some repairs did not help: a bigger box for the exploding water, and more light for black pictures.
- *Cause:* The real causes were different: the pressure formula, and a camera inside a stone.
- *Fix:* Small tests and measurements found the real cause.
- **Rule:** Prove the cause with a small test before you change anything.

#### A helper found what the builder missed

- *Seen:* A second AI agent, who only had to look, found flaps that moved the wrong way, floating marks, parked wings that pointed down, and launch bars through the deck.
- *Cause:* We had not noticed these faults in our own pictures.
- *Fix:* The findings were measured or proved with pictures, and then repaired.
- **Rule:** Let somebody else check every main model, and measure the findings before you repair.

### 14. Keeping order in the project

#### Names that only we understood

- *Seen:* Folders were called `work/final`, `isle`, `zs` or `run2.sh`. Nobody else could have found anything.
- *Cause:* The names were made up quickly, in the middle of the work.
- *Fix:* Numbered folders with plain names, and a README in each of them.
- **Rule:** Name a folder after what a stranger would look for, and number the order of the work.

#### Places written into every script

- *Seen:* After the move into this folder a script still looked for the textures at the old place.
- *Cause:* The place was written into the script itself.
- *Fix:* Only one file knows the places: [folders.py](../6_code/folders.py). A test reads all scripts and guides and reports every path that leads nowhere: [check_project.py](../6_code/tools/check_project.py).
- **Rule:** Write every place down once, and let a script look for wrong ones.

#### A project file that would lose its clips

- *Seen:* The cut opened well, but it would have lost all its clips as soon as somebody moved the folder.
- *Cause:* FilmCraft notes the way from the project file to its clips. Our file had been saved two folders deeper and then moved.
- *Fix:* The file is now saved at the right depth. All its clips are found in both ways.
- **Rule:** After you move a project file, count the files it cannot find.

#### Steps that needed more than they used

- *Seen:* The cleaning step stopped when a raw picture was missing, although its clean copy was already there.
- *Cause:* It asked for every file of the step before.
- *Fix:* Every step now asks only for what it really needs, and says in one line what is missing.
- **Rule:** Test every step in a folder in which something is missing.

#### 90 GB, and nobody knew what was needed

- *Seen:* The working folder was full of pictures, tests and old versions. Nobody dared to delete anything.
- *Cause:* No list said what belongs to what.
- *Fix:* [8_work/README.md](../8_work/README.md) names for every folder its size, what needs it, whether it may go and how to make it again.
- **Rule:** Write this list on the first day, not at the end.

#### A test list that always said "good"

- *Seen:* The list of our tests showed "result 0" (no error) for every step. In one log stood an error.
- *Cause:* The script asked for the time before it wrote down the result. So it always wrote the result of the clock.
- *Fix:* The result is stored first. We read all older logs again, one by one: one step really had stopped, and it is repaired.
- **Rule:** Before you trust a test, let it fail once on purpose.

#### A space in the name of the folder

- *Seen:* In a copy of this project with the name `my film`, the step that joins sky and smoke stopped.
- *Cause:* Two lists for the drawing programs separate their fields with spaces. A path with a space fell into two pieces.
- *Fix:* The fields are separated by tabs. The new programs draw exactly the same pictures as the old ones (difference 0).
- **Rule:** Test a project once in another place, with a space in its name.

#### The small film stayed old

- *Seen:* After a change the two large films were new. The small one, the one you send to people, was still the old film.
- *Cause:* It had been made once by hand. No script knew it.
- *Fix:* [07_finish_film.py](../6_code/run/07_finish_film.py) now makes all three films, 30 seconds more.
- **Rule:** Every file that you hand out must come out of a script. What is made by hand gets old without a word.

#### A finished film at 72 percent

- *Seen:* The live page said "620 pictures are missing" for the finished film.
- *Cause:* It counted its own small copies, and those were still loading.
- *Fix:* It counts the real pictures and says in an extra sentence how many it has loaded.
- **Rule:** Count the thing itself, not your copy of it. And look at every tool once in the state "all done", not only while it works.

#### Is the tidy project still the same project?

- *Seen:* Nothing went wrong here, but it could have.
- *Cause:* Many scripts were renamed and moved at once.
- *Fix:* We made parts of the film again in the new folder and compared them with the finished ones. The cut, the sound, the steam and one of the fires came out the same to the last byte.
- **Rule:** After you tidy up, make one result again and compare it with the old one.

### 15. Working on every computer

#### One computer only

- *Seen:* "Most of the people use Windows, it should be generic." The project was tidy and tested, but it ran on nothing except a Mac.
- *Cause:* We worked on one Mac and never asked who would use the folder. The start scripts were written for its command line, six simulation programs for its graphics language (Metal), letters and programs were taken from places that only a Mac has.
- *Fix:* The start scripts are Python. The simulations are GLSL files that Blender runs on every card. Everything that differs between systems is in two files, [folders.py](../6_code/folders.py) and [computer.py](../6_code/computer.py). About 60 scripts had to be changed.
- **Rule:** Ask in the first hour on which computers it must run. Afterwards it costs an evening.

#### It worked on one graphics card by luck

- *Seen:* After the move to the other graphics language, parts of clouds and steam were "not a number", and black holes grew in the smoke.
- *Cause:* Three habits that Apple's language forgives and others do not: a soft step from high to low (`smoothstep` with exchanged edges), powers of negative numbers, and fresh memory that was read before anything was written into it.
- *Fix:* An own function for falling steps, no power without a limit at zero, every field is filled before it is read. The programs were then run on a second, very strict driver with rubbish in the fresh memory.
- **Rule:** Write for the strictest card. What works on yours may be luck.

#### A difference that was no error

- *Seen:* The new bow wave did not look like the old one in the test with coarse cells. We searched for a bug for a long time.
- *Cause:* There was none. Breaking water is like dice: the smallest rounding makes another splash. Only averages can be compared.
- *Fix:* First compare the old program with itself after a tiny change. That shows how large a harmless difference is. Then compare old and new.
- **Rule:** Before you call a difference an error, measure how much the same program differs from itself.

#### The film was no fair judge

- *Seen:* New sound, new pictures and new smoke differed a little from the finished film, and it looked as if the rewriting had broken something.
- *Cause:* The finished files were made hours before the last small changes in the code. A lamp had been added, a camera file was drawn again.
- *Fix:* The old code did the same job once more. Old and new code gave the same result: 325 of 325 sound clips byte by byte, the picture with a difference you cannot see.
- **Rule:** After rewriting, compare old code with new code on the same day. Do not compare new code with old results.

#### Three layers lost on the way to half size

- *Seen:* Newly painted textures were compared with the old ones. In the half-size picture of the deck, the marks of bare metal and rubber were nearly gone.
- *Cause:* These pictures keep four different things in red, green, blue and transparency. The picture library took the fourth one for real transparency and painted everything black that it thought invisible.
- *Fix:* The four channels are made smaller one by one. In the film nobody can see the fault, it only concerns the deck from far away. So the old picture stays, and only a newly painted deck gets the right one.
- **Rule:** Look at small copies of data pictures too, channel by channel.

#### A warning that nobody read

- *Seen:* A line in a log said that a word in one of our Pillow calls would be removed in the next version. That version was already out for two months.
- *Cause:* Our computer had an older one, so it only warned, and nobody looked.
- *Fix:* The word is gone, it was never needed. Then the scripts ran once with every such warning turned into an error: `python -W error::DeprecationWarning script.py`.
- **Rule:** Read the warnings before you give something away. Whoever installs it new gets newer versions than you have.


---

## What is still not right

Nobody has hidden these. They are small, or they can only be repaired by drawing scenes again.

**In the film**
- **Flying is film flying.** The jets pull 5 to 18 g. The real fighter is limited to about 7.5 g.
- **A few soldiers jerk** for one picture in the storm scenes: a forearm turns over, an elbow jumps, a boot moves too far. The game models are repaired.
- **Hidden faults of machines** that the camera does not show: gunners' boots go through the floor plate, the rams of the crane are bent by about 32 degrees, the rams of the launcher stand still. All three are repaired in the game models.
- **It is loud.** The loudspeaker version has -11.9 LUFS with a range of 3.7. Our goal was -14 LUFS and a range of 7 or more. Online platforms will turn it down. The version without the song is calmer, see [guide 4](4_use_the_sound.md).
- **The AI agent cannot hear.** All sound was measured: time, loudness, gaps, tone. Only a person can say whether it sounds good.
- **24 to 32 light samples per pixel.** We compared up to 64 and saw no difference in our scenes. On a very large screen you might.

**In the game models**
- **Nobody has opened them in a game engine yet.** They were read back into Blender, moved, played and compared.
- One person needs 25 to 40 draw calls. Faces do not move.
- Two crew movements (`hookup`, `holdback`) have one very fast moment in the right hand.
- With the wheels up, the nose tyres of the fighter show about 6 mm below the closed doors.

**On Windows and Linux**
- **Nobody has run the scripts on a real Windows or Linux computer yet,** and never on a card from NVIDIA, AMD or Intel. What was tested instead: [guide 7](7_tools.md#overview).

**In the tools**
- Blender crashed about once an hour in long jobs. The cause was never found. The scripts start it again and lose at most one picture.
- EffectCraft, FilmCraft and SoundCraft are free test versions. Keep copies of your projects.
