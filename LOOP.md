# LOOP.md: the verification loop (Claude checks its own Reel, fixes it, renders again)

Without a check, Mads is the one who finds the caption covering the picture or the line that got cut, and every
fix waits for him. In this loop Claude watches its own render first, fixes what it finds and renders again, a few
rounds, while Mads sleeps. Idea from a Reel Mads sent on 30 Nov 2026 ("verification loop"); this is our version.

## 1. One round

```
render  ->  python3 pipeline3d/verify.py out/<id>.mp4 --script reels/NN-name/vo/vo_a.json --out reels/NN-name/loop/vN
        ->  look at loop/vN/contact.jpg once, against the checklist in section 3
        ->  write loop/vN/notes.md: what passed, what failed, the 1-3 fixes chosen for next round
        ->  fix  ->  render v(N+1)
```

`verify.py` does the parts a script can do, for free: length, loudness, black flashes, frozen picture, and a
speech-to-text pass that checks every script line is actually heard, in order, with the hook on frame 1. With voice
and background stems (`--stems ... --timeline ...`) it also runs `check-mix.py` (the voice must be in front).
The model only looks at one contact sheet per round: 8 small frames with the Instagram safe zones drawn in red.
If something looks wrong in a frame, render a still of that one second at full size; don't scan the whole video.

## 2. Rules for the loop

- **Round cap: 3 renders per Reel per night** (v1, v2, v3). Stop early when every check passes and the contact sheet
  shows nothing on the checklist. A fourth round only if Mads asks.
- **Keep every version.** `out/<id>-v1.mp4`, `-v2`, ... and `loop/vN/` (report, sheet, notes). Never overwrite.
  Videos stay out of git; the reports and notes can be committed.
- **Fix the first failing thing in this order:** facts and script, then story order, then text inside the frame,
  then the mix, then length, then looks. One round fixes at most 3 things, so a fix can't hide a new mistake.
- **Cheap by default** (Mads hits his usage limit): a small model for routine rounds, one contact sheet per round,
  no full-frame scans, no new voice takes (cut lines in the edit instead; one take per script).
- **Nothing leaves the loop.** No posting, scheduling, uploading to Buffer, deploying or spending. Mads sees the
  best version in the morning with a two-line summary per Reel: which version, what changed, what is still open.
- Brand-new Reels still need Mads's yes before they are posted. Building a draft for him to look at is fine.

## 3. Checklist for the contact sheet (what a script can't see)

1. **Hook** shows only the stake (the fine, the amount). Nobody boards in the hook.
2. **Rewind** to the start ("Du stiger på bussen/toget/metroen") comes right after the hook; the boarding shot is held until then.
3. **The right vehicle, company and amount** for this case (never 1.000 kr. by default). Matches the brief and the decision.
4. **All text inside the frame** and between the red lines (y 250-1520, right column clear at y 1100-1700).
   No word cut off, no slip text spilling over its paper (Reel 3 had this).
5. **No company logos, colours or uniforms.** Plain slips saying "Kontrolafgift". Generic navy inspector.
6. **No AI label on screen or in the caption** (Mads, 30 Nov 2026). No AI-generated video.
7. **Honest end:** if the case lost, the Reel says so. No promise of a win. Numbers only from checked sources.
8. Looks: not all-white, not the same look as the last Reel; the main subject sits where the eye was at the last cut.

## 4. Overnight queue

Tonight's jobs go in `loop/QUEUE.md` (one line per job: Reel, what to do, round cap, done/open). Whoever runs
the loop takes the top open job, runs its rounds, writes the notes, ticks it, then takes the next. If a job needs
something only Mads can give (a listen, a yes, a password), mark it "waiting for Mads" and move on.
