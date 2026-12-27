# Known faults in the shared Blender kit

A fault is closed only when main has the fix and it works by default. A repair in one video does not close it: put it in the kit,
or change the row here in the same commit. `ready.py` reads this table, so a new row stops every video until it is covered:
- **on main**: "by default" and a sha = every video whose commit holds that sha has it. "asked for" = the video must switch it on. "no" = still open.
- **check**: a name in backticks is the check of `ready.py` that sees it. "look" = nothing measures it: look at the stills and say what
  you saw under `looked` in the video's `ready.json`. "only with x" = the row counts only when a figure, mesh or material with x in its name is in the video.

Checked in the code of main a38f77f on 25 Dec 2026, not copied from notes. Line references go out of date; the function names don't.

| id | fault | how it looks | found in | on main | check |
|---|---|---|---|---|---|
| KF-01 | too few blur steps for a surface that fills the picture, a person, a small prop alone, a train at the edge | text, hands or props twice in a fast frame | Danish long, R23, R24, R25, R26, Kortet, Kontrollør, English long | by default `b3faebb` (blursteps.py) | `blur` |
| KF-02 | the camera cut on the raw voice time, the set on the rounded frame | one black frame or an empty table at a cut | R21 f799, R26 f297 + f606 | by default `b3faebb` (cam.seg, cam.snap); cuts you write yourself need cam.snap | `edges`, `blur` |
| KF-03 | the lens cuts away a sheet or screen it dives into (near clip 10 cm) | a black or grey frame at the cut | R24 f693, R26 f475 | by default `b3faebb` (kit.aim_camera) | `edges` |
| KF-04 | the thing a shot opens on slides in after the cut | the first 1 to 4 frames show an empty desk | R24 f694-696 | no: each video's own shots.py | `edges`, look at the first still of every shot |
| KF-05 | a fast camera turn taken for a cut | sharp frames between smeared ones | R22 3.47 s, R24 4.87 s, R26 f606 | by default `deeef62` | `blur` |
| KF-06 | the first pose of a process is wrong (others are still parked) | a twitch at the start of a shot, e.g. the head hangs 43 degrees | Danish long | by default `d0e6949` (lkit.settled) | `first` |
| KF-07 | the contact check skipped everyone whose feet are out of the picture | hands through readers in close-ups, though clip says 0 | R22 | by default `c47aca6` | `arms` |
| KF-08 | a holding finger tips between two answers of the fit | a finger or thumb flicks in one frame | R20, R21, R23 | asked for: human.kept_grip (3f5b588) | `fingers` |
| KF-09 | a forearm takes the other way round when two arm poses are half a turn apart | the forearm spins in one frame while the hand stays | Danish long 2:59, English long | no: only the hand's half (act.set_arm); the forearm's is armblend.py on the Danish branch | `turns` |
| KF-10 | arms through legs, bodies, the other arm | a forearm inside a chest or thigh | Danish long, English long | asked for: clear.keep (ba800a4) | `arms` |
| KF-11 | shoes through trouser legs, waistband through the sweater | pale ovals above the heel, dark marks above the hem | R22, R25 | asked for: human.tuck_layers(P, waist=0.10, waist_pull=0.012) (986a564, ffa3c65) | `clothes` |
| KF-12 | a gap under the hem when tuck_layers runs with its default 3 cm | the background shows between sweater and trousers | R22, R23, R25 | asked for: waist=0.10; the default is still 3 cm | look at a hem crop of everyone who walks, only with `afk_tuck` |
| KF-13 | the red T-shirt ends above the trousers | a strip you look through at the waist | R26, English long | no: hum_en.tuck_in (English branch), waist.py (R26 branch) | look, only with `pax_f2` |
| KF-14 | the trousers come through the back of the blue T-shirt while he walks | dark patches at the back | English long | no: needs waist_pull=0.028 | look, only with `pax_m2` |
| KF-15 | no skin inside the cuff | a black hole between sleeve and wrist when a hand is held up | R20 | asked for: human.CUFFS = True (3633968, thumb root f3aa3f9) | look at every raised hand, only with `(person)` |
| KF-16 | no skin inside the collar | a black band in the collar seen from above or behind | R22 | asked for: human.fill_neck (189cf00) | look, only with `(person)` |
| KF-17 | the knit's normal map used as a height | black jagged marks on a sweater near the lens | R21 | by default `84ec324` (human.PRO) | look, only with `fisherman` |
| KF-18 | black eyes | eyes without white | R20 and older | by default `84ec324` | `faces` |
| KF-19 | the bus windows are one solid sheet of glass | the driver shows twice, seen from outside | R22 | no: thin_glass() in R22's shots.py | look at the driver from outside, only with `bus_glass` |
| KF-20 | sitters lean 13 to 24 degrees back, shins in the cushion, hands hover | seen from the side | Danish long | no: acting.py _sit, _sit_back and sets_da.py bus_seat_master (Danish branch) | look at one side view of a sitter, only with `seat` |
| KF-21 | the picture rolls when the lens passes straight down | it turns 60 degrees in 0.2 s into or out of a sheet | Danish long, R26 15.83 s | no: keep the sheet level through the move | `camera`, `blur` |
| KF-22 | an image swaps inside the shutter | two screens on top of each other in one frame | Danish long f2329 | no: name the frame in SEQMB_ONCE | look at the frames where a screen or sign changes, only with `tx_` |
| KF-23 | the scenery is placed with one random series, so it depends on which shots are loaded | a one-frame jump of trees and houses | Danish long add7, buy5 | no: load one shot per process for frames that stay | `brief` |
| KF-24 | text runs off the paper | the last letters are cut | R20 | asked for: textfit.draw (afad801) | `text` |
| KF-25 | figures who stand still rock | restless swaying | Danish long | by default `5acc9be` | look, only with `(person)` |
| KF-26 | a failed run looked finished, settings differed from the brief | hours of wrong frames | R20 v6 | by default `9364425` (exit 1, LKIT_EXPECT) | `brief` |
| KF-27 | the arm solver or the wrist limit gives another answer for one or a few frames | an elbow or a hand flicks out or trembles, a scanner jerks | Kontrollør 1.8, 2.5, 26.6-27.7 and 35.7 s, R25 18.3 s | asked for: `jitter.py fix` writes steady.json (humans/JITTER.md) | `jitter` |
| KF-28 | the hips tremble as a walk comes to a stop | the whole body trembles for half a second | R25 14 s | asked for: `jitter.py fix` | `jitter` |
| KF-29 | the camera's own drift starts again where a transition takes over from the shot (cam.seg with an exit or enter) | the whole picture jumps 5 to 21 px in one frame, about half a second before or after a cut | R26 4.13 s and 9.47 s | by default `6998ab8` (cam.seg) | `jitter` |
| KF-30 | act.set_arm and act.blend_to hang the arm on the chest as it was captured, though it has leaned since | the whole arm drops 1 to 3 cm in the first and the last frame of a gesture | English long 164.3, 182.2 and 184.2 s | by default `ebb13b9` (act.set_arm) | `jitter` |
| KF-31 | grasp.thumb_at puts the pad on the back of the phone and says 0 mm off | the thumb vanishes behind the phone at a tap | English long, four taps | by default `ebb13b9` (grasp.thumb_at) | look at every phone tap, only with `_phone` |
| KF-32 | the lit rooms behind shop windows lie in the walls' plane | walls and ceilings of the shops flicker | English long | by default `ebb13b9` (streets.py) | look at the shops, only with `sx_front` |
