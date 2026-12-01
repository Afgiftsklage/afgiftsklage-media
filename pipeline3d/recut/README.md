# recut: improve a finished Reel without its source project

Made 1 Dec 2026, when the Blender sources of Reels 7 to 15 were on a PC that was switched off and ten Reels were
already queued. Everything here works on the finished mp4 (picture and sound baked together).

What it can do:

1. **Take dead air out** at shot changes (the quiet half second before the next line), picture and sound together.
2. **Take a whole spoken line out**, if the line sits between two silent gaps and the picture survives the jump.
3. **Replace the spoken end line** with a new one (the "Send den til ..." line), on the Reel's own room tone, and
   lay the new line as a word-by-word caption under the existing end card.
4. **Patch a prop** that an overlay drew badly (Reel 13: a caption line ran across a white sign).

What it cannot do: move the camera, re-time an animation, change a word in the middle of a line or fix a 3D model.
For that the source project is needed.

## Files

| File | Job |
|---|---|
| `analyze.py` | finds quiet stretches, shot changes, and the trims where the two meet |
| `build.py` | one job file in, one finished Reel out (calls the two below) |
| `recut.py` | does the edit from an edit list (EDL): trims, new ending, overlays, one encode |
| `track_sign.py` | finds a flat-coloured sign in every frame, for a patch |
| `remotion/` | the overlays: `SendCap` (end caption) and `SignPatch`, rendered as PNG frames with alpha |
| `jobs/` | the job file and the resulting edit list of every Reel recut on 1 Dec 2026 |

## Run it

```
cd pipeline3d/recut/remotion && npm install     # or link node_modules from reels/16-fem-billetter/remotion (same versions)
cd <a working folder with the mp4s, send/*.wav and the job files>
python3 <repo>/pipeline3d/recut/build.py reel-07-v2.json
```

Needs ffmpeg, Python with numpy, Node 20+, and a headless Chromium (the cloud container has
`/opt/pw-browsers/chromium_headless_shell`; elsewhere set `CHROME`). A Reel takes about a minute.

The sound files (`send/*.wav`, cut from one ElevenLabs take per voice) are not in this public repo. They are in the
project files under `social/voice-send-lines/`; the clip boundaries and word times are in each job file.

## Job file

```
{ "src": "reel-09.mp4", "out": "reel-09-v2.mp4",
  "end_from": 45.19,                      second where the old spoken end line starts (or "asr": a transcript with word times, to find it)
  "send": { "wav": "send/r09.wav", "words": [["Send", 0.03], ...], "hi": [7, 9], "dur": 2.5 },
  "cut_lines": [[539, 609, 17.84, 20.173, 0.12], [678, 718, 22.45, 23.783]],
                                          whole lines out: first frame, frame after the last, sound from, sound to, optional fade in s
  "lead": 0.1, "tail": 0.5,               silence before and after the new line
  "cap_top": 900,                         y of the caption (1010 for the 2D explainers, whose end card sits lower)
  "gain_db": 1.2,                         nudge the new line if it sits under the rest
  "patches": [{ "dir": "work/reel-13-v3_patch", "from": 201, "n": 72 }]   PNG frames laid over the picture from a source frame
}
```

## Rules learned on the first ten

- **Look at every join.** `analyze.py` only proposes; a trim is right when the three frames before and after the join
  could be neighbours. Cut a contact sheet of the joins from the FINISHED file, not from the plan.
- **A caption fades over 4 frames.** A line cut that starts 2 frames early leaves the ghost of the removed caption.
  Step through the frames around both ends (Reel 7 moved by two frames, Reel 9 by one).
- **Sound and picture can be cut at slightly different places** (a J-cut) as long as both lose the same length.
  Where the join lands inside a soft effect, give that join a longer fade (fifth value).
- **Only cut lines the script marked as optional**, and read the script's "never go" list first. The honesty lines
  (how many cases were won) are never optional.
- **The pause before the new end line** should be about half a second after the last word; measure it in the sound,
  the speech-to-text word times are up to 0.2 s off.
- **Match loudness by ear-level, not by file level:** the new line is matched to the Reel's own loudness, then checked
  as speech level against the body (within 1 dB).
- **Check the finished file with speech-to-text**: every remaining line heard, the removed ones gone.
- **A patch must cover, not blend.** Half-transparent cover over a half-transparent original shows both. Cover the
  old prop fully from the first frame it is visible, and redraw what the cover hides (the caption) with the original
  type, times and motion so the seam can't be seen.

## What was done on 1 Dec 2026

| Reel | Was | Now | What changed |
|---|---|---|---|
| 7 Pendlerkortet udløb | 40.1 s | 35.2 s | optional line "Passageren klagede: Kortet var ellers blevet købt hver måned." out, 6 trims, new ending |
| 2 Telefonen døde | 34.6 s | 33.2 s | 4 trims, new ending |
| 9 Kun ét kort i appen | 48.7 s | 44.0 s | lines "Du viser kvitteringen for begge kort." and "Passageren klagede." out (the chip still says it), 3 trims, new ending |
| 8 Én station uden check-ind | 37.7 s | 37.6 s | new ending only (no clean place to cut) |
| 13 Kontant i Aarhus | 37.5 s | 36.2 s | sign patch in the boarding shot, 2 trims, new ending |
| 11 Lader den ligge | 32.2 s | 32.5 s | new ending |
| 14 Afgift som billet | 38.5 s | 37.2 s | 4 trims, new ending |
| 12 Sådan klager du | 44.3 s | 44.7 s | new ending |
| 15 68 kroner | 42.5 s | 37.3 s | optional line "Passageren klagede: Turen ville have kostet mindre end 68 kr." out (the chip still says it), 4 trims, new ending |
| 6 Check-ind | 31.6 s | 31.2 s | 1 trim, new ending |
