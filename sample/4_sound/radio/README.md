# Radio voices

ElevenLabs library voices, made for this film. Names and call signs are fictional. Times are mission seconds (film time = 42.0 + time).
The files are clean voices. The radio noise is added in the mix (`6_code/sound/mix.py`). The raw takes are not online. [voices.py](../../6_code/sound/voices.py) cut the lines `r1` to `r14` out of them and shows how that works.

| File | Second | Speaker | Voice | Words |
|---|---|---|---|---|
| m1.wav | 0.45 | Ghost One | Jacob L. | Ghost flight, on me. Target's on the island. |
| m2.wav | 3.62 | Carrier | Jerry B. | Ghost One, target confirmed. You're cleared hot. |
| m3.wav | 6.45 | Ghost One | Jacob L. | Rolling in! |
| m4.wav | 11.95 | Ghost Two | Eryn | That gap is way too small! |
| m5.wav | 15.75 | Ghost One | Jacob L. | Burners! Going vertical! |
| m6.wav | 19.45 | Ghost One | Jacob L. | There it is ... |
| m7.wav | 21.70 | Ghost Two | Eryn | They see us! Missile! Missile! |
| m8.wav | 24.30 | Ghost One | Jacob L. | Break left! Flares! Flares! |
| m9.wav | 28.60 | Ghost Two | Eryn | Did you just roll around a missile?! |
| m10.wav | 31.32 | Ghost One | Jacob L. | Locked ... weapon away! |
| m11a.wav | 33.20 | Ghost One | Jacob L. | Three ... |
| m11b.wav | 34.10 | Ghost One | Jacob L. | Two ... |
| m11c.wav | 34.98 | Ghost One | Jacob L. | One. |
| m12.wav | 37.75 | Ghost Two | Eryn | Direct hit! Wooo! |
| m13.wav | 40.55 | Carrier | Jerry B. | Target destroyed! I say again, target destroyed! |
| m14.wav | 44.45 | Ghost One | Jacob L. | Ghost flight ... let's go home. |
| m15.wav | 47.05 | Deck | Penfist | On the ball, Ghost One. Looking good. |
| r14.wav | 50.05 | Carrier | Jerry B. | Welcome home, Ghost. |

`r1` to `r12` are spoken in the ship scenes. Their seconds stand in `RADIO` in [sound3d.py](../../6_code/sound/sound3d.py), the ones of the mission in `LINES` in [mission_sound.py](../../6_code/sound/mission_sound.py).
