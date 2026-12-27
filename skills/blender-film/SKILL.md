---
name: blender-film
description: Use when a person wants a realistic or cinematic film, trailer, animation or game models out of Blender, from a first idea to the finished video with sound, also when they say "just do it" or need it today. Also when such a project goes wrong - smoke that stands still, sliding feet, ships or cars that glide, flicker, hard scene changes, sound that stops at a cut, memory full, Blender crashing in the night, an agent that rendered for hours and the person says "that is not what I meant".
---

# Blender film

An agent can build and draw a film alone. It cannot know what the person sees in their head. **A question costs two minutes, a wrong guess costs a night.** This method comes from a finished 96-second film that had to be made three times.

## The rule

**No detailed model before the yes to the storyboard. No final drawing before the yes to the film made of boxes and to the first finished pictures.**

- Silence is not a yes. A deadline is not a yes. An idle graphics card is not a yes. "Do it" and "I trust you" are a yes to the wish, not to something the person has not seen.
- Sending something and going on "unless you object" is not asking.

While you wait there are hours of work that cannot be wrong: [the open list](#while-you-wait).

## Your first message

It goes out in the first ten minutes and has exactly these five parts:

1. **Understood.** One sentence: what, how long, which shape, for what.
2. **Questions, each with your suggestion behind it,** so that "all as you suggest" is a complete answer:
   - What must be exactly right? Which film, clip or photo looks right to you?
   - Music: which style, which example song, singing or not?
   - Voices: none, radio, dialogue, narrator?
   - **Which music, sound or look do you hate?**
   - Which computers or game engines must it run on? May I download free files, upload yours, spend money?
3. **What you will see, and when.** Today: the storyboard, then the whole film as boxes with rough sound, and one or two finished pictures. The finished film: a number of hours *after your yes*, which you name once one heavy picture is measured. When the person's deadline is earlier, say what they get by then.
4. **What I do until you answer** (from the open list).
5. **What I need:** "Answer, or write: all as you suggest."

## Gates

Write the yes, word for word, into `brief.md`. No yes there, the gate is closed.

| | The person sees | Closed until the yes |
|---|---|---|
| 1 | The first message | Money, uploads, downloads, orders for songs and voices |
| 2 | The storyboard page: `scripts/storyboard.py` | Detailed models, materials, first tests of water and smoke |
| 3 | The whole film as grey boxes: real cameras, real timing, rough sound | Final simulations, final song and voices, the set of finished pictures |
| 4 | 3 to 5 finished pictures, every main thing next to its photo | Drawing the film |
| 5 | The whole film, small, with all sound | Final size, delivery |
| 6 | The finished film and what `scripts/check_film.py` says | The word "finished" |

Gates 1 to 3 fit into one afternoon. A change goes back only to the earliest gate it touches.

### While you wait

Measure the computer with one heavy picture. Collect photos and drawings, write down real sizes. Fill in `storyboard.json`, make the page. Boxes in true size, cameras, the rough cut. Folders, `CREDITS.md`. One look test of the main thing.

### When the person does not want to be asked

They wrote "you decide" or "don't ask me": decide, and write each decision into `brief.md` as *my choice*. For sound take the plain option: no narrator, no singing, real effects. Go on without a pause up to gate 4, show each result as soon as it is there, then wait for the yes before the film is drawn. They also wrote that nobody can answer until it is done: draw it, and begin your last message with the list of your guesses.

## Thoughts that mean stop

| Thought | What happened |
|---|---|
| "I carry on unless they say otherwise" | A whole film was drawn like that. Every scene was drawn again, six and a half hours |
| "They said do it, and they look tonight" | Tonight they look at the box film. That is the evening on which changes are cheap |
| "The card is idle and they sleep, so I start" | Eleven hours of drawing with a wrong camera cost the next day too. Draw stills and 12 pictures in a row, prepare the morning message |
| "I send a still and go on" | A still hides movement, scene changes and sound: the three things that were wrong |
| "I'll make an epic orchestral score" | Nobody had said so. The song was made three times, the narrator was thrown away |
| "I know what a boat looks like" | The cockpit was 0.9 m too far back, the wheels 0.6 m too far forward. Photo and size first |
| "If time runs out I lower the quality" | That is their decision. Name both ways and ask |
| "The same complaint again, I turn the number up" | The second time, change the method |
| "The check says OK" | Did it ever fail? Break something on purpose once |

## The plan is one file

`storyboard.json` drives the page, the cameras, the cut and the sound: one clock for everything. Start from [assets/storyboard.example.json](assets/storyboard.example.json). The script refuses while one of these is missing, because each of them was forgotten once:

- the brief, with music, voices and what they hate
- for every scene: what happens, light, camera, **how it leads into the next scene**, hits with their **ringing out**
- **beds**: wind, sea, engine, one long sound under several scenes
- for every thing: **real size and photos**

```
python scripts/storyboard.py storyboard.json
```

(`python3` on Linux and Mac. The folder `scripts` lies next to this file.)

## What makes it look real

1. Sun low and in front of the camera or from the side. Wet surfaces. Haze.
2. Measured sizes, small bevels, moving parts on real hinges, seven thin layers instead of one paint.
3. Weight: slow start, lean, settle. **Ship and water read the same wave formula.**
4. People: feet stand still in the world, hips travel over them, trunk and arms follow late.
5. Machines: calculate the path, then speed, turn and force move the small parts.
6. Fire, smoke, rain and storm in an own layer with the distance of every pixel. They change in minutes, a drawn picture costs the night.
7. Scene changes as one camera movement, fastest on the cut, on a beat of the music.
8. Everything judged in the final colours, in motion, 12 pictures in a row.

## Before every step

| Step | Read | Run |
|---|---|---|
| Any | The chapter in [references/workflow.md](references/workflow.md), and its topic in [references/mistakes.md](references/mistakes.md) | |
| Something looks or sounds wrong | Search the symptom: `grep -i "flicker" references/mistakes.md` | |
| Install, measure, plan the night | [references/tools.md](references/tools.md) | |
| Draw | Workflow, chapter 8 | `python scripts/render.py scene.blend 0 1 work/frames` goes on after every crash |
| Pictures are there | | `python scripts/check_film.py work/frames` |
| Film is cut | | `python scripts/check_film.py film.mp4 storyboard.json`, then look at every sheet it makes |

Working code of a complete film (sea, fire, storm, people, aircraft, cut, 3D sound): folder `sample` two levels above this skill, or https://github.com/acanturgut/blender-film/tree/main/sample

## Before you say "finished"

- [ ] `check_film.py` finds no faults, and you looked at every scene change it printed. It cannot see sliding feet, smoke that stands still in a moving picture, wrong shapes or bad taste: look at 12 pictures in a row for these
- [ ] Every wish in `brief.md` is ticked or named as missing
- [ ] You said which things you could not check. You cannot hear: **a person has listened**, or you say that nobody has
- [ ] `CREDITS.md` names every source, and the licences fit the use
- [ ] Numbers in your message were counted again
