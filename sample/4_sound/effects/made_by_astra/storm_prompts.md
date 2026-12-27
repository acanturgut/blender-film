# Order: storm and fuel explosion sound effects

Make the sound effects below with your sound generator. They are for an ultra-realistic film scene: a thunderstorm over a dry mountain valley, wet concrete, exploding fuel tanks. They must sound like the best location recordings of a feature film: real, close, strong, full bass, full dynamics, natural air.

Never in any file: music, voices, breathing, radio, sirens, birds, insects, traffic, engines, synthetic or video game sounds, clicks, hum, a fade at the start.

Write every final file into the folder `out/` as WAV, 48 kHz, 24 bit, stereo, highest peak at -1 dBFS, no clipping.

| file | length | what |
|---|---|---|
| rain_concrete | 30 s | Heavy steady rain on wet concrete and steel right around the microphones: dense splashes, single fat drops, small streams of water. Even level from the first to the last moment, no thunder, no wind gusts. |
| rain_valley | 30 s | The same storm from high above a wide valley: broad soft roar of rain on bushes and stone, no single drops, even level. |
| rain_glass | 20 s | Rain hammering on a thick aircraft windscreen and on thin metal at high speed: fast hard uneven patter with rushing air. Even level. |
| storm_wind | 30 s | Strong gusty storm wind through a rocky valley and dry bushes, deep and wide, no whistling. |
| thunder_crack_1 | 8 s | Lightning strikes very near. A dry ripping tear, then an enormous crack, then heavy thunder that rolls away between mountains. The crack comes 0.40 s after the start. |
| thunder_crack_2 | 8 s | Another near strike, clearly different: two violent cracks close together, then deep rolling. First crack 0.40 s after the start. |
| thunder_roll_1 | 9 s | Thunder from about one kilometre: a deep blow, then long uneven rolling with echoes from mountain walls. The blow comes 0.50 s after the start. |
| thunder_roll_2 | 9 s | Another one, longer and darker, with several separate rolls. Begins within 0.50 s. |
| tank_blast_1 | 4 s | A steel tank full of jet fuel explodes 150 m away: a very deep short punch, then a huge rushing ball of burning fuel. Punch 0.25 s after the start. |
| tank_blast_2 | 4 s | The same kind, clearly different: bigger body, metal torn open. Punch 0.25 s after the start. |
| tank_blast_3 | 5 s | The biggest one: double punch, long roaring fireball that rises. First punch 0.25 s after the start. |
| fire_rain | 20 s | Big fuel fire in heavy rain: fluttering low flames, water that hisses and steams on hot steel. Even level. |
| floodlights_on | 2.5 s | Four big outdoor floodlights are switched on one after the other: heavy relay clunks, each with a short electric buzz of the lamp. First clunk 0.20 s after the start. |

How to work:
1. Generate at least two takes for every file. Listen to every take. Give each a mark from 1 to 10 for realism and power. Use only takes with 8 or more; if none reaches 8, change the wording and try again, at most five takes for a file.
2. For the files with even level (rain, wind, fire): cut away weak starts and ends, so that the file can be played again and again without a hole.
3. For the files with a hit: move the start so that the hit comes at the ordered moment.
4. Measure every finished file: length, peak, moment of the hit.
5. Write `out/report.md` with one short line for each file: chosen take, mark, honest weak points. Write `out/when.json` with the moment of the main hit in seconds for the files that have one.

Work only inside this folder. Do not read other folders and do not send anything from this computer anywhere except your written prompts for the generator.
