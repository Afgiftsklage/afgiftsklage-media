# The shot runner (`pipeline3d/longform/`)

One copy of the runner every video uses: `lkit.py` (sets, figures, `run_long`), `lf.py`, `hand.py`, the frame checks
(`framediff.py`, `motioncheck.py`, `framecheck.py`) and `preview.py`. It lives on main since 22 Dec 2026.

Before that it existed only on the video branches, in seven nearly identical copies. Each copy had one or two
switches the others lacked, so a fix on one video never reached the next: Reel 20's sixth render ran 41 hours because
three of four speed settings did nothing on its branch. This copy is Reel 20's (the same file as on four other
branches) plus every switch the other copies added. `blender/metro.py` and `blender/rail.py` (identical on all
branches) came along because `lkit.py` imports them.

## What is new compared with the copies

| | before | now |
|---|---|---|
| A run that fails | exit code 0, the error only inside `log_<mode>.json` | prints `RUN FAILED` and the traceback, writes `FAILED` into `progress.json`, exit code 1. The same in `kit.run`. |
| Settings | whatever the branch and the shell happened to hold | one `SETTINGS key=value ...` line per run, also in the log. `LKIT_EXPECT="kit=<sha> alive=0 sub=2 device=OPTIX"` stops the run with exit code 2 before anything renders when one differs. |
| A fault late in the video | found after hours | `sentinel` renders the first, middle and last frame of every render id through the real `seqmb` path, prints seconds per frame and an ETA per id, and fails on a dark frame. The three frames are real final frames and stay in `out/`. |
| Fingers | nothing looked | `steady` poses every frame and counts finger-tip jumps of the figures in `lkit.FIGURES` (`humans/checks.py`). |
| Shaking | up to 26 Dec 2026 only finger jumps and single big jumps were looked for; a trembling elbow or a scanner that jerks went through | `humans/jitter.py check` finds what shakes, twitches or pops, `fix` repairs it into `steady.json`, `run_long` puts it on in every mode (`lkit.steadied`, setting `steady=<id>`). Guide: `../humans/JITTER.md`. |
| Eyes and lens | by eye | every `still` prints a `FACE` line per visible figure: eyes lit or black, lens and angle right for the size of the head. |
| `clip` in close-ups | skipped a real person whose feet were outside the picture (it looked at the figure's origin), so hands in close-ups were never tested | counts a person when any part is in the picture. More hits can show in close-ups that passed before: look at them (Reel 22: fingertips 6 mm into the reader, hidden behind the card). |
| Switches from the copies | on one branch each | `SEQMB_PNGCOMP`, `SEQMB_PLAN`, `CHECK_T0` / `CHECK_T1` / `CHECK_STEP`, `CLIP_OUT`, `CLIP_OWNERS`, `FRAME_CHECKS`, the `.body` rule in the clip check, the `framecheck` mode. |
| Fast camera turns | up to 23 Dec 2026 the fastest frames of a whip were taken for a camera cut and rendered without motion blur | a cut is one jump inside the shutter; an even fast turn gets up to `SEQMB_MAX` sub-frames. Test: `test/blurplan_test.py` (renders nothing). |
| First frame of a shot | up to 23 Dec 2026 the first frame a process posed could be wrong (people still parked below when others read where they are): a twitch at the start of a shot | `lkit.settled`: the runner poses a new shot, a new process or a jump of more than 0.1 s twice. Test: `test/first_pose_test.py`. |
| Steps of the motion blur | up to 25 Dec 2026 counted from three corners of every object's box, without the fastest 2 %: dives into a sheet, people and small props came out with double edges, and eight videos carried their own `subs.py` | `blursteps.py`: rays, joints and every object that moves by itself. Never fewer steps than before, so a calm frame stays the same. The log prints `SUBS on` and SETTINGS `subs=1`; `LKIT_SUBS=0` goes back and prints `SUBS OFF`. A video that merges main deletes its own `subs.py` and the `import subs` line (it stops with an error otherwise). |
| Cuts | the camera cut on the raw voice time, the set on the rounded frame: a black or empty frame now and then | `cam.seg` cuts on the whole frame like the set; `cam.snap(t)` does the same for a cut you write yourself. In a dive the near clip follows the lens (`kit.aim_camera`). Test: `test/cuts_test.py`. |
| `SEQMB_ONCE` | default `caseC:2329` (a frame of the Danish long video) | default empty. The long video passes its own value. |

## Modes (`<python> shots.py -- <mode> <size %> <samples> ...`)

`list`, `spans`, `still id@t ...`, `check id|all`, `steady id|all`, `clip id|all`, `motion id|all`,
`framecheck id|all`, `bake id|all`, `bakecheck id|all`, `sentinel id|all`, `seq id|all`, `seqmb id|all`, `anim id`. The docstring of `run_long` has the
details and every environment switch.

## Adopting it in a video

A video keeps its own copy until its thread chooses to switch; nothing changes for a branch that does not merge main.
To switch: merge main, drop the branch's own changes to `pipeline3d/longform/` (they are all in here), and add one
line where the figures are built:

```python
HUMS = []; lkit.FIGURES = HUMS      # the list human.build() results are appended to
```

Then re-run `check`, `clip` and two stills and compare with the last approved stills before anything goes to the PC.
The two long videos have their own set geometry in `lf.py` (and the Danish one in `lkit.py`: vestibule depth, door
and pole positions). Their threads compare before they switch; until then they keep their copies.

## The order before the PC

`python3 pipeline3d/ready.py reels/<video>` runs steps 1 and 2 and more on the commit, and writes the PASS (../READY.md). By hand:

1. `check all` and `clip all` (as before), `steady all` (0 hits), `textfit.py` on the video's `tex/*.png`.
   If `steady` finds a finger of a holding hand tipping between two answers, keep ONE grip in a file instead of
   fitting every frame: `human.kept_grip` (HUMANS.md, "One kept grip per hold"). The SETTINGS line then prints
   `grips=<id>`; put it in `LKIT_EXPECT`.
   `python3 pipeline3d/humans/jitter.py check reels/<video>` (nothing shakes; else `fix`, and commit `steady.json`).
2. Stills of every shot with a face: every `FACE` line says `eyes OK` and `lens OK` (or `lens BACK TO THE LENS` for a figure seen from behind, which is not judged), or the brief says why not.
3. `preview.py` (below): Mads approves story, pace and camera on the full-length preview.
4. In the PC brief: `LKIT_EXPECT` with the values the checks ran with, then `sentinel <size> <samples> all`, a look
   at its frames and its ETA, and only then `seqmb <size> <samples> all`.

## The full-length preview

```
R20_ALIVE=0 python3 pipeline3d/longform/preview.py reels/20-foer-ni
```

Cycles at a quarter of the size with 8 samples, every frame, split over as many workers as the memory holds (one
Reel 20 scene takes 5.5 GB, so two on a 16 GB cloud machine), into `blender/preview/`
(never `out/`). It then joins the frames, renders the video's own Remotion overlay over them, adds `sound/mix.flac`
and writes `preview/preview.mp4` and `preview/sheet.jpg`. `--step 2` renders every second frame and holds it twice.
A stopped run resumes. See the head of `preview.py` for the flags and the time it takes.

## Solve once, replay everywhere (`bake.py`)

```
shots.py -- bake 10 1 all                  solves every frame once, writes blender/bake/<id>.npz
shots.py -- bakecheck 25 8 all             first, middle and last frame of each id: replayed against solved
LKIT_REPLAY=1 shots.py -- steady 10 1 all  (or check, clip, sentinel, seq, seqmb, preview.py): frames come from the bake
```

Posing the people is Python on one CPU core, repeated for every sub-frame of the motion blur, and the same pose solved
twice is not exactly the same pose. A bake stores the scene at each frame and at the end of its shutter (everything
that differs from the freshly built scene: object and bone transforms, visibility, parents, materials, constraints,
lights, cameras, node values). A replay puts it back without the solver; inside the shutter it blends between the two
stored states. The check, the preview and the final then show the one pose that was solved, in any order.

Rules: bake with the settings of the final (living fingers as the PC would have them); the replay refuses a scene that
is not the baked one (other kit commit, other people library, other ids built), so a replayed run builds the ids the
bake built; run `bakecheck` after every bake, it is the net for anything a pose function touches that the bake does not
hold; a frame missing from the bake stops the run (only `still` falls back to the solver). The bake file has to reach
the PC with the brief (it is a few MB a Reel; commit it on the video's branch or put it in the OneDrive folder).

Measured on Reel 20's `paid` (card in the hand) and `sit` shots, cloud CPU, living fingers on: solving took 5.3 s and
1.4 s per stored state; the bake of both shots is 1.8 MB for 138 frames; a blurred frame at quarter size took 13.8 s
replayed against 37.7 s solved (`paid`) and 13.4 s against 21.9 s (`sit`), with the same sub-frame counts; the six
frames differ from the solved ones by 0.09 to 0.50 of 255 on average (under 0.8 % of pixels by more than 4), which is
the size of the solver's own repeat noise. `steady` over all 138 replayed frames took seconds instead of minutes. Not
measured: the PC, where the render is on the graphics card and the solver's share of a frame is larger.

## One render per frame with Cycles' own motion blur (`SEQMB_NATIVE=1`, a trial)

```
LKIT_REPLAY=1 SEQMB_NATIVE=1 shots.py -- sentinel 100 256 all     (or seqmb)
```

`seqmb` makes the blur by rendering each frame 2 to 24 times at points inside the shutter and averaging. It was built
that way because the pose function must not run while Cycles renders. With a bake there is no solver to run: the
replay stays attached as the frame handler and, while Cycles asks for the scene at the start, middle and end of the
shutter, moves only object and bone transforms between the two stored states (`bake.Replay.movers`). Everything else
(materials, visibility, lights, camera settings) stays at the frame's value. A transform that jumps inside the shutter
instead of travelling (more than 0.5 m, a scale to nothing or by more than half, a turn of more than 60 degrees: a
screen swapped by scaling a plane, a prop parked away) holds its frame value too, so it cannot render as a streak. A
frame with a camera cut inside the shutter, or one named in `SEQMB_ONCE`, is rendered without blur as before. It needs
`LKIT_REPLAY=1` and stops without it. The `SETTINGS` line prints `native=1`; `log_*.json` lists per frame how many
transforms were held (third value under `subs`). Test of the hold rule: `test/native_test.py`.

What it changes in the picture (Reel 20 `paid` and `sit`, six frames at half size, 64 samples, cloud CPU):
- Same framing, no offset, the same amount of blur on a slow move; the pictures differ by 1.7 to 2.1 of 255 on
  average, which is render noise: the sub-renders of `seqmb` share one noise pattern and each gets only its share of
  the samples, the single render gets them all.
- On the fast move at the end of `paid` the averaged frame shows two stepped copies of the seat (the sub-frame count
  is picked from points on screen, and none was in view), the single render a smooth smear. Stills:
  `/mnt/project-files/blender-review-2026-12-22/stills/native-blur/` (project folder).

What it costs is **not known for the PC**. On the cloud CPU, both runs side by side: `paid` (calm, two sub-renders)
213.9 s a frame against 167.1 s averaged, so 28 % slower; `sit` (one frame with 4 and one with 5 sub-renders) 140.5 s
against 168.0 s, so 16 % faster. On the graphics card the fixed cost of every sub-render is larger and blurred
geometry needs more video memory, so measure before using it for a final:

```
$env:LKIT_REPLAY='1'      # PowerShell, in the video's blender folder, with the fast settings of the final
$env:LKIT_OUTDIR='out_ab_avg'; $env:LKIT_TAG='_ab_avg'; $env:SEQMB_NATIVE='';  blender -b --python shots.py -- sentinel 100 256 all
$env:LKIT_OUTDIR='out_ab_one'; $env:LKIT_TAG='_ab_one'; $env:SEQMB_NATIVE='1'; blender -b --python shots.py -- sentinel 100 256 all
```

Three frames per shot each, into folders of their own (never `out/`). Compare the `SENTINEL` seconds per frame, the
peak video memory, and the frames side by side. Until that has been done on the PC and Mads has seen the frames,
finals use `seqmb` as before.

## What was tested (22 Dec 2026, cloud, CPU)

Reel 20's `shots.py` from its branch, on this runner and main's kit: `list`, two stills (the face lines read 0.35 and
0.48, lens OK), `sentinel` on two shots (six frames, an ETA, no dark frame), `steady` on 12 frames (0 hits, 10
figures), a wrong still argument (exit 1 with the traceback), `LKIT_EXPECT` with three wrong values (exit 2, the three
named, nothing rendered), and `preview.py` end to end at one frame a second (`--step 30`: 45 frames, the overlay
and the sound; a worker that ran out of memory with three at once was replaced as described above). A frame took
about 12 s in a worker with `R20_ALIVE=0`, so a whole Reel is about 1.5 to 2 hours with two workers and half of that
with `--step 2`. That figure is an estimate from those 45 frames, not a measured full run. Not tested: the PC (OptiX), the other videos' scenes, and the
`framecheck` mode on real people (it was written for the long video's token figures).
