# Reel 16, "Fem billetter": how it was made and why

This Reel was made start to finish in one sitting as a quality benchmark. This file records the method and the
thinking behind each decision, so the next Reel can start from here instead of from zero.

Read this together with [README.md](README.md) (the checked facts, the script, the commands) and the shared
[PIPELINE-3D.md](../../PIPELINE-3D.md).

## The short version

- **Case:** Ankenævnet 25-0459. Five people, five tickets paid at the metro machine (120 kr.), one ticket taken,
  four fines of 750 kr. = 3.000 kr., all four upheld.
- **Length:** 32.5 s, 17 shots, 15 spoken lines, one voice take.
- **New in this Reel:** the whole thing is code and it renders in the cloud. Real 3D (three.js) runs inside Remotion,
  so there is no Blender step, no plates and no tracking file. A full render takes about 9 minutes in the cloud container,
  a test frame about 2 seconds. The sound effects are synthesised in code too, so there are no third-party sound files.
- **Order of work:** concept, facts, script, voice, voice edit, timeline, picture, sound, render, checks, post text.
  The voice edit comes before any picture, because the edited voice is the clock everything else follows.

## 1. Choosing the concept

I scored the unused ideas in the idea bank against five questions:

1. **Is the stake big enough to stop a thumb in one line?** 3.000 kr. is the largest amount in any Reel so far.
2. **Is there a paradox?** "3.000 kr. i kontrolafgift, og alle fem billetter var betalt" makes the viewer ask how.
   A hook that raises a question carries people past the first three seconds, where Reel 1 lost 34 %.
3. **Is there one moment you can see?** Here it is physical and silent: the machine keeps printing after they walk away.
   Most cases are about rules, which you have to explain. This one you can simply show.
4. **Does the viewer leave with something to do?** "Tæl billetterne, før du går" is a habit, not a rule paragraph.
5. **Is there a natural person to send it to?** Every group has the one who buys the tickets for everyone.

Also: it is a metro case (the brief asked for something other than a bus), and the decision has unusually concrete
details (print times to the second, the blinking red text), which makes it easy to stay truthful and specific.

**Rejected:**

- *Forgotten pendlerkort, 125 kr. instead of 750 (idea 3).* More useful, but it is a rule explainer with a weak story,
  and explainers use the other voice. Good next explainer, wrong benchmark.
- *Your word against the inspector's note (idea 20).* Strong feeling, but nothing to show: two people disagreeing
  is a talking Reel.
- *Steward said the ticket was fine (idea 6).* Too close to Reel 14 (wrong ticket in the metro).

## 2. Facts first

The decision PDF was read in full before a word of script. From it I wrote a fact sheet (in README.md) and marked
each fact as *stated in the decision*, *claimed by one side*, or *our inference*. Only the first kind goes on screen
as fact.

Choices this forced:

- **The buyer is one of the four fined.** The one ticket she took covered one companion. So the picture shows the
  ticket in front of another figure, and the buyer gets a slip. It would have been simpler to show "buyer safe,
  four friends fined", and it would have been wrong.
- **She said only one ticket was in the tray.** The machine log says five were printed, 3 to 4 seconds apart, and
  the board went with the log. The Reel tells the board's version, because that is what was decided, and shows the
  log times so the viewer can see where it comes from.
- **The last fact pass changed two things on screen.** With the picture nearly done I went back to the PDF and
  checked every word visible in the frame against it. Two did not hold. The log panel said tickets 2 to 5 "ligger
  i skuffen", which is our reading, not a finding; it now says "ikke taget med", which she states herself. And the
  machine screen had a second line, "Tag alle dine billetter", that I had made up to fill the screen. The decision
  only quotes "billet printes", and an invented instruction would have made her look more careless than the case
  shows. It is gone. Lesson: props are claims too. Check the text on every prop, not only the captions.
- **Time is compressed in the picture.** In the film the group has boarded before ticket 2 drops. In the log the
  five prints are 3 to 4 seconds apart. The real times are on screen in the log panel, so the viewer is not misled
  about how quick it was.
- **No home town, no names, no real machine or slip design.** The slip, ticket, screen and uniform are generic
  drawings made in code. The company appears as plain text only ("Metro").
- **No promise.** The case was lost, the Reel says so, and the takeaway is prevention, not "complain and win".

## 3. The script

**Hook.** Five hooks were written. The winner opens on the amount and adds the paradox in the second line:

> 3.000 kr. i kontrolafgift. Og alle 5 billetter var betalt.

Runner-up, worth trying later as a variant: "Hun købte fem billetter. Og fik fire kontrolafgifter." It is a better
riddle, but the money comes later, and our stats say to open on the stake.

**Structure**, following the house story rule (stake, then rewind to boarding):

| Part | Lines | Job |
|---|---|---|
| Stake + paradox | 1-2 | Stop the scroll, plant the question "how?" |
| Rewind, set-up | 3-5 | "I er 5, der skal med metroen." Second person, present tense: it happens to you |
| The moment | 6-7 | "Men automaten er ikke færdig." The answer to the hook, shown, not told |
| Consequence | 8-10 | Inspection, one ticket covers one person, four fines |
| The fight | 11-13 | You complain and show you paid. It does not help. Ankenævnet upholds all four |
| Takeaway | 14 | Five words you can remember at a machine |
| Send line | 15 | Names a person everyone knows |

**Rules I held the script to:**

- One thought per line, and every line has to earn its seconds. The narrator runs at about 15.6 characters a second,
  so the budget for 30 s is about 470 characters. The first draft was over; what went out were the app trouble
  (true, but a detour), the station name and the date (moved to small on-screen chips), and the complaint fee.
- The answer to the hook lands at about 10 s, not at the end. The second question ("can she get out of it?")
  carries the middle. One question at a time.
- Numbers are written as digits on screen and spoken as words. "3.000 kr." is the only thing on screen in the first
  second.
- Last pass: read it aloud and strip anything that sounds written (no "dog", no "imidlertid", no lists of three).

**The send line.** DISTRIBUTION.md says: make it worth sending, never ask for it. The brief for this Reel asked for
a closing "send this to ..." line, because shares are our gap. I resolved it as one line that names a specific,
familiar person and nothing else: no "send til 5 venner", no counting, no reward. If Mads prefers the stricter
reading, cut line 15 and end on line 14 with the end card (the edit script makes that a one-line change).

## 4. The voice, and the edit as a directing step

One take (house rule), Isabella, eleven_v4. The raw take was 36.4 s with about 7 s of pauses, and the pauses were
not where the story needs them. So the take was not used as recorded:

1. Whisper (word timestamps) confirmed every line was spoken as written.
2. `tools/edit_vo.py` cuts the take into the 15 sentences at the silences.
3. The pause after each sentence is **set by hand, per line**, as a directing decision: 0.12 s inside a thought,
   0.3 to 0.4 s where the picture needs room, 0.7 s before "Så kommer kontrollen" (the longest pause is the turn of
   the story).
4. A gentle speed-up (x 1.08, pitch kept) brings it to 32.5 s without sounding rushed.

Why this matters: retention is lost in dead air, and the voice file decides every cut. Editing the pauses moved
about 4 seconds from silence to nothing. The same edit script, with other numbers, will do this for any take.

The edited voice (`vo/vo.json`: lines and words with times) is the only clock. `tools/timeline.py` turns it into
shot starts and named cues ("drop2 lands on the word *færdig*"). Picture and sound both read that one file, so
nothing drifts when a pause changes.

## 5. Direction

Written before any scene code:

- **The one moment** (11.6 to 13.7 s): they have left, the train pulls out, and the machine prints tickets 2, 3, 4
  and 5 into an empty tray. Everything before sets it up, everything after pays it off. If only one shot is right,
  it has to be this one.
- **Look:** a night-time station in deep blue-green with one warm light (the tray). Dark because our earlier
  Reels were criticised for looking white and all the same. The warm tray light is where the eye should go, so it is
  the brightest warm thing in every station shot.
- **Figures, not people:** five game pieces in five colours, the buyer in coral. Game pieces need no faces, no
  walk cycles and no uniforms, they read at phone size, and five of them make "a group" at a glance. The inspector
  is the same piece in navy with a generic cap.
- **Three sets, reused:** the desk (hook, paid, complaint, verdict), the station (machine and train), the metro car.
  Seventeen shots from three sets keeps the world small and the build cheap.
- **Cut just before the line** (0.05 to 0.12 s), so the picture leads and the voice confirms.
- **Parallel cutting for the moment:** wide (the group boards, the doors close), close (the tray, ticket 2 lands),
  wide (the train leaves), close (3, 4, 5). The viewer knows something the characters do not. That gap is the
  feeling the whole Reel runs on.
- **Bookends:** the last shot is the same camera as the boarding shot, but this time the buyer holds up all five
  tickets before the group walks to the train. Same place, other ending. It gives the send line a picture and
  leaves the viewer on the fix, not on the loss.
- **Eye trace:** the thing to look at stays in the same part of the frame across a cut (tray, ticket, slip), so
  nobody has to search after each cut at this pace.
- **Text:** captions word by word at the top, inside the safe zone, numbers in yellow, "betalt" green, "stå" red.
  Facts that are not spoken (time, station, the log, the source) sit on small chips. The source is on screen.

## 6. Tooling: real 3D inside Remotion

Blender gives the nicest light, but in the cloud container it takes about a minute a frame, and the PC that renders
fast was off. Instead of waiting, the 3D scene is drawn with three.js inside Remotion (`@remotion/three`):

- Every position, light and camera is a **pure function of time**. Any frame can be rendered alone and always looks
  the same, which is what makes cheap test frames and parallel rendering safe.
- Text inside the 3D picture (slip, ticket, screens, stamps) is drawn on a canvas in code (`src/tex.ts`) and used as
  a texture. A wording change is one line.
- The 2D layer (captions, chips, grade, grain) is ordinary Remotion on top. It can pin things to 3D points because
  it calls the same camera function as the 3D scene (`project()` in `src/story.tsx`). No tracking file.
- Glow is done with soft additive sprites and the grade with gradients and grain, so no heavy post-processing.

**Speeds in the cloud container (4 cores, software GL):** half-size test frame about 2 s, eight frames tiled into
one contact sheet about 25 s, the full 975-frame render about 9 minutes (measured: 522 s).

**Re-rendering one shot:** `FRAMES=737-815 node render.mjs Reel16 out/seg.mp4` renders only those frames (30 s for
a shot). Because every frame is a pure function of time, the piece can be spliced into the master with ffmpeg and is
identical to a full render. The last fix to this Reel was made that way.

**Working loop:** change code, render 4 to 8 chosen moments into ONE tiled image (`remotion/sheet.sh`), look at that
one image, fix, repeat. Fourteen contact sheets were looked at for this Reel, the last one cut from the finished file. One small sheet instead of many big
frames keeps the review cheap, and looking at the actual picture is what catches the real problems (see section 9).

**When to use which pipeline:** this one for anything that must be made in the cloud or changed fast, and for
stylised scenes. The Blender kit when the PC is on and the scene needs soft global light, reflections or the
existing vehicle models.

## 7. How the animation is made

There is no timeline editor and no keyframes. Every moving thing is a small formula of time, built from about ten
helpers in `remotion/src/lib.ts`. This is the whole toolbox:

| Helper | What it does | Used for |
|---|---|---|
| `seg(t, a, b)` | Progress 0 to 1 between two times | The base of everything |
| `E.out` | Fast start, soft landing | Camera moves, things arriving |
| `E.in` | Slow start, fast end | Things leaving, lifting, the rewind pull-away |
| `E.inOut` | Soft at both ends | Walks, doors, the pull-back from the tray |
| `E.back` | Overshoots a little, then settles | Pop-ins: chips, the ticket fan, the count pips, the green ring |
| `E.bounce` | Lands and bounces | A ticket dropping into the tray |
| `tw(t, t0, t1, a, b, ease)` | A value going from a to b | Any single move in one line |
| `ring(t, t0, amp, freq, decay)` | A wobble that dies out | Impacts: camera shake on a slam, a figure flinching when its slip lands |
| `pulse(t, t0, len)` | Up and back down once | A button press, a reach, a startle |
| `hop(t, t0, t1, n)` | n little jumps | How the figures walk |
| `drift(t, seed, amp)` | Slow, never-repeating sway | Hand-held life on the camera |
| `rnd(n)` | The same "random" number every time | Variation that is identical on every render |

**The rules behind the motion**

1. **Times come from the voice, never from guessing.** A move starts at a named cue (`CUE.drop2`, `CUE.stamp`), and
   the cue is a word in the voice file. Ticket 2 lands on the word "færdig". The stamp hits on "stå". When a pause
   changes, every move follows.
2. **Nothing moves at constant speed.** Arrivals ease out, departures ease in. Linear motion is what makes code
   animation look like code.
3. **Anticipation, action, reaction.** Before the reveal the tray light blinks once in the pause (anticipation). The
   ticket drops and bounces (action). The camera gives a small shake (reaction). A slam without
   a reaction looks weightless.
4. **Weight comes from squash and from shake.** The figures squash a little when they land from a hop and lean into
   the direction they walk. A slip that lands gives the camera a 2 cm shake that dies in a quarter of a second
   (`ring(t, cue, 0.02, 11, 12)`). Small numbers: the shake should be felt, not seen.
5. **Stagger everything that comes in a group.** Five tickets, four slips and five figures never move at the same
   instant. Each starts 0.09 to 0.27 s after the last (`cue + i * 0.09`), and the walkers leave one after another, the
   buyer last. One line of code, and a group stops looking like a copy-paste.
6. **The camera is always moving, a little.** Every shot is a slow push from one framing to a slightly tighter one
   with `E.out`, plus `drift` of about 1 cm. A locked-off 3D camera looks dead on a phone. The moves are small on
   purpose: at 17 shots in 32 seconds the cuts give the energy, the camera only keeps the frame alive.
7. **Two special camera moves carry the story.** The rewind: the camera is pulled up and away with `E.in` and the
   next shot whips in and settles in 0.4 s with `E.out5`, so the jump back in time reads without a spoken "spol
   tilbage". The moment and its echo (the empty station) are the only slow `E.inOut` camera moves in the film, so they feel different from everything around them.
8. **Figures act with three things only:** hop (walk), lean (intent) and squash (weight), plus a `pulse` for a
   press or a reach. No arms, no faces. If an action cannot be read with those, the shot is changed, not the figure.
9. **Light is animated like an object.** The tray light is the main actor in the station: it blinks while printing,
   and is the only warm thing in the empty station. Intensity is just another value with
   a cue and an easing.
10. **Text moves less than the picture.** Captions appear word by word in time with the voice and do not fly.
    Chips pop once with `E.back` and then stand still. Moving text plus moving picture is unreadable at this pace.

**What one move looks like in code** (the camera for the hook shot, from `story.tsx`):

```ts
// a slow push-in over the whole shot, soft landing
c = mix(cs([0, 2.42, 0.84], [0, 0, -0.14], 30), cs([0, 2.24, 0.8], [0, 0, -0.14], 30), E.out(k));
// plus a small shake for each of the four slips that slam down
const sk = SLAMS.reduce((a, s) => a + ring(t, s, 0.02, 11, 12), 0);
c.p[1] += sk; c.roll += sk * 0.8;
```

`cs(position, lookAt, lens)` is one camera state, `mix` blends two, `k` is the progress through the shot. Every one
of the 17 shots is a line like this in `camAt(t)`, and every object's pose is written the same way in the shot
components below it. To change a move you change a number and render one test frame.

**How to build a shot, in order:** place the camera on the end framing and check a still. Add the start framing and
the easing. Add the action on its cue. Add the reaction (shake, light, squash). Stagger anything that is plural. Look
at three frames of the shot: first, middle, last. Only then move to the next shot.

## 8. Sound

`tools/make_sound.py` builds every sound from sine waves and noise (slap, boom, printer, bell, door chime, train,
room tone, a low pad) and places them on the same cue names the picture uses. Then it applies the house mix rule in
code: beds at 7 % and hits at 15 % while the voice speaks, with 0.2 s ramps.

- No downloaded sound files, so nothing third-party in the repo and no licence questions.
- The sound design follows the story: the printer sound continues *after* the group has left, and the mix goes
  almost silent for the 0.7 s before the inspection.
- `pipeline3d/check-mix.py` passed: voice 24.8 dB above the rest in the median, 13.0 dB at the lowest point
  (required 14 and 10).

## 9. Mistakes made on the way, and what they teach

| What went wrong | Why | Rule for next time |
|---|---|---|
| The tray in the foreground and the train in the background would not fit in one frame | A portrait frame is very narrow: at a 30 degree lens you see about 8.6 degrees to each side. Things side by side fall out | In portrait, stack depth on ONE axis (behind each other) or vertically. Plan this before building the set |
| First edit of the voice ran 34.5 s | Pads around each cut add up over 15 cuts | Measure the total after the edit, not the sum of the lines |
| "3.000 kr." overflowed the frame on frame 0 | It scaled DOWN into place, so the first frame was the biggest | Check frame 0 and the biggest frame of every animated text, not only the resting state |
| Ticket landed and was taken in the same instant | Two cues 0.05 s apart | Keep at least 0.3 s between two things the viewer must read |
| A figure's head filled the over-the-shoulder shot | The camera stood inside the group | For a close shot, hide what is between camera and subject. Nobody notices |
| Captions sat on bright figure heads in the metro car | Heads are light and at caption height | Frame faces and heads BELOW the caption block, or darken the top for that shot |
| A pole cut the ticket in half | Wider lens brought a foreground pole into frame | After any lens or camera change, look at the first, middle and last frame of the shot |
| The ticket fan covered the last caption | It was held above the head, where the caption is | The top third belongs to the captions. Props go in the middle |
| The green "betalt" light flooded the whole frame | Light strength set by guess | Start lights low and raise them while looking at a frame |
| The finished file showed a caption on top of the letter's heading, and the end card on top of the tickets | Both shots had only been checked at one moment | Cut one frame per shot from the FINISHED file and look at that sheet before calling it done |
| The stamp read "ASTHOLD": the word was wider than its texture | The stamp was sized for "BETALT" (6 letters), then reused for "FASTHOLDT" (9) | Text drawn in code must measure itself and shrink to fit. `stampTex` now does. Found only on the finished-file sheet, zoomed in |
| The first final file was 80 MB | The render is near-lossless on purpose | `tools/finish.sh` re-encodes once (about 11 MB) |
| An invented line of text on the machine screen, and an inference worded as a fact in the log panel | Props were written while building, after the fact check of the script | Do a last fact pass on every word visible in the frame, against the PDF, before the final render |

Most of these were found by looking at contact sheets, not by reading the code.

## 10. What to reuse

Everything is in this folder. For the next Reel, copy the folder and change:

| File | What it gives you | Change for a new Reel |
|---|---|---|
| `tools/words.py` | Word timestamps from the voice take (Whisper, Danish) | Nothing |
| `tools/edit_vo.py` | Cut one take into sentences, set every pause, speed up, write `vo.json` | The line list and the pauses |
| `tools/timeline.py` | Shots and cues from the edited voice, one source for picture and sound | The shot list and the cues |
| `tools/make_sound.py` | Synthesised effects, placement on cues, ducking under the voice, stems | Which sound goes on which cue |
| `tools/finish.sh` | Sound under picture, level to -16 LUFS, web-ready mp4 | Nothing |
| `remotion/src/lib.ts` | Easing, timing helpers, palette | Palette if the look changes |
| `remotion/src/tex.ts` | Canvas textures: slip, ticket, screens, letter, bank line, stamps | The wording |
| `remotion/src/parts.tsx` | Figure, card, ticket machine, metro train, station, metro car, desk | Add a bus or a train platform here |
| `remotion/src/story.tsx` | Cameras per shot and what happens in each | The story |
| `remotion/src/overlay.tsx` | Word-by-word captions, chips, log panel, end card, grade, grain | Chips and end card text |
| `remotion/sheet.sh`, `stills.mjs`, `render.mjs` | Contact sheet, single frames, full render | Nothing |

Habits worth keeping:

- Read the PDF, write the fact sheet, mark what is fact, claim and inference.
- Write five hooks, pick with the stats in hand, keep the runner-up for a variant.
- Edit the voice before any picture, and set the pauses on purpose.
- Name the one moment before building anything, and build that shot first.
- One timeline file. Never type a time in two places.
- Review on tiled contact sheets.

## 11. Open questions for Mads

1. **The send line** (line 15): answered by Mads on 1 Dec 2026. Keep it as the ending, with "Læs mere på afgiftsklage.dk" on the end card.
2. **"Efter Christianshavn St."** is on a chip. It is in the decision. Fine to keep, easy to drop.
3. **The cloud look as the new standard?** It is faster to make and change. The Blender Reels have softer light.
   Worth comparing the two on stats before deciding.

## 12. What I would do next with more time

- A bus and a train platform in `parts.tsx`, so the next Reels in other vehicles start from the same kit.
- A second hook variant (the runner-up) as a Trial Reel, when Trial Reels become available.
- Soft shadows under the figures in the metro car (they sit a little flat there).
- Move the shared parts of this folder (`tools/`, `lib.ts`, `overlay.tsx` basics, the render scripts) into
  `pipeline3d/` once a second Reel has used them, not before.
