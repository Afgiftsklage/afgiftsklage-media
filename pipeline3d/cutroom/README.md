# Cutroom: the edit stage

Built 9 Dec 2026, after Mads asked for "a good video editor... actually cut it, music, and such". The idea is borrowed from
Higgsfield (named presets and one easy flow), **without any AI-generated picture**. Every frame still comes from our
own Blender renders.

Before Cutroom, each Reel had its own copies of edit_vo, timeline, make_sound and finish, with no music and no
transitions. Cutroom does all of that from **one edit file**:

| Stage | What it does |
|---|---|
| `analyze` | finds the hard cuts in the picture, where each one sits against the nearest word, and the music tempo map through the cuts |
| `picture` | transitions on the cuts (whip, flash, punch, dip) and an optional grade, frame by frame in numpy |
| `sound` | voice, a room tone per place with J- and L-cuts, effects from the shared library, a reverb for each place, music, the house mix, and stems; `check-mix.py` must pass |
| `finish` | picture + mix, leveled to -16 LUFS with a limiter, H.264 that uploads everywhere |
| `otio` | the edit as an OpenTimelineIO file (picture cut into shots, voice / music / effects on their own tracks), for hand edits in DaVinci Resolve |

```
python3 pipeline3d/cutroom/cutroom.py <edit.json> analyze
python3 pipeline3d/cutroom/cutroom.py <edit.json> all          # picture, sound, finish, otio
```
Needs ffmpeg, numpy and scipy (plus opentimelineio for `otio`): `pip install numpy scipy opentimelineio`.
Reel 19 takes about 45 s for `picture` and 8 s for `sound` in the cloud container.

## Files
| File | What |
|---|---|
| `cutroom.py` | the command line and the edit-file reader |
| `sfx.py` | **the shared sound library**: every hit, room tone and transition sound, made in code (no licences). Add new sounds here. |
| `music.py` | the tempo map, the placeholder score, and the code that finds a real track's beats and fits them to the cuts |
| `pics.py` | transitions, grade, cut detection |
| `jobs/` | one edit file per video (`reel-19.json` = the first test) |

## The edit file (see `jobs/reel-19.json`)
- **Times** are seconds, or names: `"@fine"` (a cue from the Reel's timeline.json), `"S:kontrol"` / `"E:kontrol"` (the start or end of a shot), `"F:458"` (a frame). Each can take an offset: `"@stamp-0.35"`.
- `timeline`, `picture`, `voice` (`file` + `json` with line and word times), `out`.
- `cuts`: `{"at": "F:458", "t": "punch", "n": 9, "amount": 0.07, "why": "..."}`. Kinds: `cut`, `whip`, `flash`, `punch`, `dip`. Each kind brings its own sound unless `"sound": false`. **Default: every cut plain.** Mads, 9 Dec 2026, on the Reel 19 test: he liked the music, but missed "the natural transitions that we made the camera do in reel 18". Transitions belong in the camera, rendered in Blender (follow through the door, rack focus, the stamp's glow wiping to the platform, the slip becoming the stamp). The picture effects here are for a finished video that can't go back to the PC, and only with Mads's yes.
- `places`: one per place, with `from`, `to`, `beds` (`[name, dB, {args}]` from `sfx.BEDS`) and `room` (small / medium / hall / dry). `j` is how long the place is heard before we see it (default `j_lead`, 0.25 s). `l` is how long it is heard after we leave (default `l_tail`, 0.2 s).
- `sfx`: `[name, time, dB, {args, "pan": -1..1}]`, with names from `sfx.HITS`.
- `music`:
  - Either `file` (a licensed track): its beats are found and fitted to the cuts and `hits` (offset, plus at most 3 % stretch). An anchor that misses its beat gets an accent.
  - Or `sections` (the placeholder score): each section is `{from, to, kind, chords, v}`, and `kind` is one of hook / groove / break / tension / sparse / resolve. It is written on a tempo map that passes exactly through every cut and hit. `stops` sets silent windows, for example a beat of nothing before the stamp.
  - `gain_db` sets the level by RMS.
- `mix`: the house mix. Beds drop to 7 % under the voice and hits to 15 %. **Music drops to about 32 %** (decided 9 Dec 2026), because at 7 % it pumps in and out between lines that are only 0.1-0.4 s apart. `check-mix.py` must still pass, at least 10 dB everywhere and 14 dB median, so the voice stays in front.
- `finish`: `picture` (the overlay render, when captions are drawn in Remotion on top of `picture.mp4`), `out`, `lufs`.

## How a Reel goes through it
1. The PC renders the clean plate (and from now on **0.5 s handles** at both ends of each shot, so a cut can move without a new render).
2. `cutroom.py edit.json analyze`, then write the cuts, places, effects and music into the edit file.
3. `cutroom.py edit.json picture`, then render the Remotion overlay on top of `out/picture.mp4` (captions stay sharp: they are never blurred by a transition).
4. `cutroom.py edit.json sound finish otio`, then framediff and the speech check, then Mads.

## Music source
Not chosen yet (Mads, 9 Dec 2026). The options are royalty-free library tracks (check each licence), ElevenLabs Music
(the Creator plan allows online commercial use; follow each platform's AI-disclosure rules) and the code-made
placeholder. Third-party music files are never committed (this repo is public): keep them in the project files and
point `music.file` at them.
