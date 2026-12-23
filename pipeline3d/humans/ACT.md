# ACT: people who move like people (opt-in, 23 Dec 2026)

`human.pose()` / `human.sit()` blend between posed states. This layer puts whole actions from real motion capture on the
same figures instead: weight shifts, trunk lean, steps, eyes before hands. Use it for new shots; old videos stay as they are.

| file | what it gives | you get back | every frame |
|---|---|---|---|
| `travel.py` | walk, stop, turn, corner, stairs, bus step, suitcase | a Walk | `w.pose(P, t)` |
| `waiting.py` | stand and wait, sit and ride, two people talking | a Waiting (eyes and blinks included) | `w.pose(P, t)` |
| `meet.py` | sit down, stand up, approach, handover, scan | a body, or a Handover / Scan on top of two bodies | `b.pose(P, t)`, then `h.pose(t)` |
| `hands.py` | card, reader, ticket, phone | an Actor (body, arm, prop and gaze in one) | `a.pose(t)` |
| `doghand.py` | dog on a lead, picked up, on the lap | one object for person and dog | `x.pose(t)` |
| `act.py` | the engine under all of them, and `Gaze` | | |

## 1. Turning it on

There is no switch. A video that does not import these files is untouched; a figure is on the new layer only in a frame
where you posed it with one of these objects. This start runs as it is (and is what every call in the table assumes):

```python
import sys, math; sys.path.insert(0, 'pipeline3d/humans')            # from the repo root
import bpy, human, face, act, travel, meet, hands, waiting, dog, doghand
from mathutils import Vector, Matrix
R = math.radians
her, him = human.build('her', 'pax_f'), human.build('him', 'pax_m')
insp, kid = human.build('insp', 'insp_b'), human.build('kid', 'kid_7'); human.dress_inspector(insp, 'bus')
for P in (her, him, insp, kid): human.tune_poles(P)                   # once per figure, before the first pose
human.add_card(her, 'r'); human.add_card(insp, 'r'); human.add_phone(him, 'r'); human.add_scanner(insp, 'l')   # only what the shot needs
D = dog.build('dog', lead=True, lead_len=1.05)
seat = Vector((0, 0, 0.49))                                           # as for human.sit(): the top of the cushion
```

* **Environment:** only `AFK_HUMANS=/path/humans.blend`, as before. `ACT_TAKES` is NOT needed: every bench shot except the new run was built and
  posed with it unset and no take was missing. The takes are in the repo (`motions/takes/*.npz`, 3.4 MB). `ACT_TAKES` only
  matters if you cut new takes out of the full CMU clips.
* **Build once, pose every frame.** Make the object before the frame loop (0.2-9 s each), then only call `pose` for a
  time in seconds. All poses are stateless: any frame, any order, split over machines, same result (checked on a walk, a sit-down and a waiter: 0.000 mm).
* **`P['act']`** is the sign that a performance drives the figure this frame. `pose` sets it; `human.pose / sit / clip` set
  it back to None. While it is set, every kit hold (`human.hold_card`, `hold_phone`, `hand_on` ...) uses a steadier arm
  solver by itself, and `human.eye_world(P)` follows the captured head. You never set it yourself.
* **Order in a frame:** body -> prop objects (Handover, Scan, Suitcase, Rail) or kit holds -> gaze and face LAST.
  `waiting.*`, `hands.*` and `doghand.*` already include the gaze. For `travel` and `meet` bodies add your own:

```python
w = travel.go(her, [(0, 0), (3.6, 0)], seed=3)
gz = act.Gaze([(0.0, None), (2.0, (5.0, 1.0, 1.5))], head=0.8)        # None = where the body goes; the eyes jump, the head follows
def pose(t):
    w.pose(her, t)
    act.blend_to(her, 'r', lambda: human.hold_card(her, 1.0), act.bell((t - 3.0) / 0.8))   # any kit hold; the arm swings into it
    gz.pose(her, t)
    face.life(her, t)                                                 # blinks and small face life, as before
```

  A Gaze target may be a function: `(2.0, lambda t: human.eye_world(insp))`. Do not use `human.look()` on top: it
  overwrites the captured head.
* **Speed switch:** `human.ALIVE` (default 1.0, living fingers) makes phone and scanner grips fit again in every frame. See
  the scan row: set it to 0.0 round that one call.
* **Props show all the time.** A card, phone or scanner you added stays in the hand (also in a hand that holds a pole) until you
  set `P['card'].hide_render = True` (key = its name). Only `hands.*` (pocket) and `Handover` hide and show by themselves.

### Old and new in one shot

Safe: some people old, others new. Safe: old kit holds and face calls on top of a new body. Safe: old calls after new ones on the
same figure; nothing is left behind (checked: identical to never having mixed). **Not smooth:** the frame where one figure
changes from new to old or back, because the two stand differently. Measured jumps (furthest joint):

| from -> to, same place and heading | jump |
|---|---|
| end of `travel.go` -> `waiting.stand` | about 45 mm |
| end of `travel.go` -> `human.pose(..., arms='still')` | 80-100 mm |
| end of `meet.sit_down` -> `waiting.sit` or `meet.stand_up` | 90-120 mm |
| end of `meet.sit_down` -> `human.sit` | 100 mm at the head, 245 mm at the feet |

So change over on a cut, behind something, or join the two captured motions (0.6 s cross-fade, both calls at the same place):

```python
w = travel.go(her, [(0, 0), (3.0, 0)], seed=3); x, y, f = w.at(w.seconds)              # walk, then wait
v = waiting.stand(her, (x, y), f, 12.0, 'calm', seed=4)
pf = act.Performance(her, act.join2(w.m, v.m, ta=w.seconds - 0.4, tb=0.4, blend=0.6))  # pf.pose(her, t), then your own Gaze
```
```python
a = meet.sit_down(her, seat, 0.0, t0=0.3, seconds=6.0); b = meet.stand_up(her, seat, 0.0, t0=1.5, seconds=7.0)   # sit, then stand up
pf = meet.Sitter(her, act.join2(a.m, b.m, ta=5.0, tb=0.6, blend=0.6)); t_up = b.t_up + 5.0 - 0.6
pf.lap_k = lambda t: min(act.bell((t - a.t_sit + 0.35) / 0.8), 1 - act.bell((t - t_up + 0.25) / 0.6))            # hands on the thighs while seated
```

A joined body has lost what `waiting` lays on top (phone, pocket, looks). For "walks in and reads a phone": cut.

## 2. What to call

First code = once, second code = every frame at second `t`. Every call was run as printed here. "Time" = median seconds to pose one
frame, all people in the bench shot together, without rendering; "+" = building it. Measured on the shared 4-core box
at load 10-18, so compare rows; a quiet machine is faster. Phone and scanner rows: the first frame takes 5-20 s more.
Angles are radians, 0 looks along +x.

| movement | new call | instead of | bench shot | time | known weakness |
|---|---|---|---|---|---|
| Stand and wait | `w = waiting.stand(her, (0, 0), 0.0, 20.0, 'calm', seed=4, look={'bus': (8, 3, 1.4)})` `w.pose(her, t)` | `human.pose(arms='still')`, `clip 'mx_idle_shift'` | queue_idle | 0.32 (3 people) + 7 | Moods: calm, watch, bored, phone, cold, fidget. She may shift her feet by a small step: leave 0.2 m free. |
| Wait with a phone | `w = waiting.stand(him, (0, 0), 0.0, 20.0, 'phone', seed=12)` `w.pose(him, t)` | `hold_phone` + `look` | queue_idle, group | as above | Add the phone first. The thumb does not scroll; for that use `hands.phone_read`. |
| Group | `ws = [(P, waiting.stand(P, xy, R(f), 20.0, m, seed=i)) for i, (P, xy, f, m) in enumerate([(her, (0, 0), 0, 'watch'), (insp, (0.9, 0.2), 20, 'bored'), (kid, (1.6, -0.3), -10, 'fidget')])]` `for P, w in ws: w.pose(P, t)` | a loop over `human.pose` | group | 0.50 (6) + 9 | Give each their own seed and mood. Nobody avoids anybody: keep 0.6 m apart. |
| Two talk | `wa, wb = waiting.talk(her, him, (0, 0), 0.0, 20.0, seed=1)` `wa.pose(her, t); wb.pose(him, t)` | `clip 'mx_talk'` | group | in group | No lip movement (`wa.turns` says who speaks when). |
| Walk and stop | `w = travel.go(her, [(0, 0), (3.6, 0)], face_end=R(90), seed=3)` `w.pose(her, t)` | `pose(walk_k, dist, arms='swing')` | walk_turn_go, walk_people (3: 0.11) | 0.04 + 0.2-0.9 | Tested from 0.3 m up. `style='brisk'` or `'slow'`; `stop=False` walks on out of shot. |
| Corner | `w = travel.go(her, [(0, 0), (3, 0), (3, 3)], seed=1)` `w.pose(her, t)` | `loc` + `face` curves | walk_turn_go | 0.04 + 0.9 | The corner is rounded: she passes about 0.13 m inside the point. Nothing is avoided: keep furniture off the path. |
| Turn on the spot | `w = travel.turn(her, (0, 0), 0.0, R(120))` `w.pose(her, t)` | `face` curve | turn_52 | 0.04 + 0.6 | Small turns (under 30 deg) are better done with Gaze. |
| Run | TODO-RUN: `travel.go(..., style='run')` | `pose(gait='run', speed=3.3)` | run_bus | TODO-RUN | TODO-RUN |
| Stairs up | `f = travel.stairs((1.0, 0), 0.0, 5, 0.17, 0.29); w = travel.go(her, [(0, 0), (3.6, 0)], ground=f, seed=1); gz = travel.look_steps(w, f)` `w.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` | steps_up | 0.03 + 0.8 | A hand on the rail going up fails the joint check: leave it off. |
| Stairs down | `f = travel.stairs((1.0, 0), 0.0, 5, -0.17, 0.29, z0=0.85); w = travel.go(her, [(0, 0), (3.6, 0)], ground=f, seed=1); rl = travel.Rail(her, w, 'r', [(1.0, -0.45, 1.75), (2.45, -0.45, 0.90)]); gz = travel.look_steps(w, f)` `w.pose(her, t); rl.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` + `hand_on` | steps_down | 0.03, 0.09 on the rail + 0.9 | The hand rests on the rail, it does not grip it. The rail must be about 0.45 m to the side. |
| Board a bus | `f = travel.stairs((1.0, 0), 0.0, 1, 0.30, 0.45); w = travel.go(him, [(0, 0), (3.0, 0)], ground=f, speed=1.1, seed=1); gz = travel.look_steps(w, f)` `w.pose(him, t); gz.pose(him, t)` | `pose(ground=f)` | board | 0.07 (2) + 1.6 | No hand on the pole (`travel.Pole` almost never finds it). A child's step up 0.30 m looks heavy. |
| Get off | `f = travel.stairs((1.0, 0), 0.0, 1, -0.30, 0.45, z0=0.30); w = travel.go(her, [(0, 0), (3.0, 0)], ground=f, speed=1.05, seed=1); gz = travel.look_steps(w, f, ahead=1.2)` `w.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` | alight | 0.04 + 1.0 | As boarding: no hand on the pole. |
| Suitcase | `w = travel.go(her, [(0, 0), (4, 0), (4, 2.5)], speed=1.1, swing=0.8, seed=3); c = travel.Suitcase(her, w, 'r')` `w.pose(her, t); c.pose(her, t)` | `arms='carry_r'` + `human.carry` | suitcase | 0.08 + 0.8 | Tested on a flat floor only, not over a step. She lets go at the stop (`let_go=False` keeps the hand on). `obj=` takes your own model. |
| Sit down | `b = meet.sit_down(her, seat, 0.0, t0=0.5)` `b.pose(her, t)` | `human.sit(k=0..1)` | sit_down | 0.12 + 0.2 | Starts 0.67 m in front of the seat, side on (`b.xy0`, `b.face0`), and needs that floor free. Not for children on adult seats (see 3). |
| Walk and sit | `b = meet.walk_sit(her, [(3.2, 0.75)], seat, 0.0)` `b.pose(her, t)` | walk, then `sit(k)` | walk_sit | 0.06, 0.2 seated + 0.8 | Tested from 0.8 m up, coming from the front. Squeezing in along a seat row is not tested. |
| Stand up | `b = meet.stand_up(her, seat, 0.0, t0=1.2)` `b.pose(her, t)` | `human.sit(k=1..0)` | stand_up | 0.11 + 0.1 | Needs 0.3 m free in front (`b.xy1`). |
| Stand and walk | `b = meet.stand_up(her, seat, 0.0, t0=1.5, then=[(1.6, 0.4), (1.6, 3.0)])` `b.pose(her, t)` | `sit`, then `pose(walk_k)` | stand_walk | 0.05, 0.2 seated + 0.9 | A first point more than 30 deg off the seat's face adds a turn of about 1 s. |
| Ride, seated | `sw = waiting.Sway(20.0, seed=2); s = waiting.sit(her, seat, 0.0, 20.0, 'calm', seed=21, sway=sw, look={'window': (1, -3, 1.3)})` `s.pose(her, t)` | `human.sit(hands='lap')` | ride | 0.46 (4) + 22 | Same `sw` for everybody. `style=` 'window', 'apart', 'crossed'; `bag=obj`. |
| Ride, standing | `sw = waiting.Sway(20.0, seed=2); w = waiting.stand(her, (0, 0), 0.0, 20.0, seed=24, sway=sw, rail=('l', (0.32, 0.25, 1.25)))` `w.pose(her, t)` | `hand_on` + `grip` | ride | in ride | Pole up to about 0.45 m from `xy`, ahead and to that side; at 0.6 m the hand stays 0.1 m short. |
| Card out and shown | `a = hands.card_from_pocket(her, (0, 0), 0.0, show_to=human.eye_world(insp), t0=0.6)` `a.pose(t)` | `hold_card(lift)` | take_card | 0.19 (2) + 1.5 | The card appears at the pocket: do not go close on the hip. Her hips sway up to 0.2 m to her left of `at` as the weight shifts: leave room. Shown at waist height, not at the other's face. Pose `insp` before you build it. |
| Card on a reader | `a = hands.tap_reader(her, (0.23, -0.42, 1.12), stop=(0, 0), face=0.0, face_n=(math.cos(R(155)), math.sin(R(155)), 0.0))` `a.pose(t)` | `human.tap_card` | tap_reader | 0.10 + 0.6 | The card is in the hand before and after (no pocket). Keep `a.marks['reach_m']` under 0.45: at 0.55 m to the side it misses by 40-60 mm. |
| Ticket from a machine | `slip = Matrix.Translation((0.40, -0.12, 0.875)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); a = hands.take_ticket(her, (0, 0), 0.0, ticket=slip, t0=0.5)` `a.pose(t)` | `hold_card` at the slot | ticket | 0.09 + 1.0 | `ticket` = where the slip lies, print up, its y away from her. It moves the prop `name='card'`; for a paper slip add one with `human.add_card(..., name='slip')` and hide the card. The hand passes through a deep tray's front edge if it is higher than the slip. |
| Phone out, tap, away | `a = hands.phone_check(him, (0, 0), 0.0, t0=0.4, taps=(4.3, 4.78), away=5.7)` `a.pose(t)` | `hold_phone` + `thumb(tap)` | phone_tap | 0.16 + 6.6 | The phone appears at the pocket. The rhythm is fixed: move `taps` and `away` together. |
| Read and scroll | `a = hands.phone_read(him, (0, 0), 0.0, seconds=8.0, glances=(5.4,))` `a.pose(t)` | `hold_phone` + `look` | phone_read | 0.13 + 5.2 | The thumb goes a little INTO the glass while scrolling (99 of 192 frames in the skin check). Fine at half figure, not in a close-up of the hand. |
| Phone to the ear | not solved: use the old `human.phone_ear` on an old pose | | none | | On a new body it takes 45 s and bends the arm too far. |
| Hand a card over | `h = meet.Handover(her, insp, t0=1.0, after=meet.card_read); b1 = meet.standing(her, (0, 0), 0.0, 8.0, leans=[h], toward=(1.12, 0)); b2 = meet.standing(insp, (1.12, 0), R(180), 8.0, 'calm', leans=[h], toward=(0, 0))` `b1.pose(her, t); b2.pose(insp, t); h.pose(t)` | two `hold_card` + `hide_render` | handover | 0.17 (2) + 0.3 | Both need their own card (the new one shows after the swap: same picture on both). Stand 0.8-1.2 m apart: at 1.3 m the card jumps 45 mm at the swap, at 1.5 m 185 mm. The taker keeps the card up: for giving it back, a second Handover with `before=meet.card_read`. |
| Scan a phone | `sc = meet.Scan(insp, him, t0=1.0); b1 = meet.seated(him, seat, 0.0, 8.0, leans=[sc], toward=(1.12, -0.16), deg=22.0); b2 = meet.standing(insp, (1.12, -0.16), R(172), 8.0, 'calm', leans=[sc], toward=(0.3, 0), deg=9.0)` `b1.pose(him, t); b2.pose(insp, t); human.ALIVE = 0.0; sc.pose(t); human.ALIVE = 1.0` | `hold_scanner` + `read_scanner` | scan | 0.46 (2) + 11; **3.2 without the ALIVE switch** | The phone is in his hand from frame 1. The two devices are small and hidden from behind either person: film from the side. |
| Inspector walks up | `b1 = meet.walk_up(insp, (3.75, -0.72), (0.80, -0.62), (0.1, 0.0), 9.0); b2 = meet.seated(him, seat, 0.0, 9.0)` `b1.pose(insp, t); b2.pose(him, t); act.lap(him, 'l', 1.0); human.ALIVE = 0.0; meet.scanner_hang(insp, 'l'); meet.phone_up(him, human.eye_world(insp), act.bell((t - b1.t_say - 0.9) / 0.85), 'r', t, out=0.40, tip=0.5); human.ALIVE = 1.0` | `pose(walk_k)` + `clip 'mx_talk'` | approach | 0.28 (2) + 12; **3.4 without the ALIVE switch** | One small hand gesture at `b1.t_say`, no speech in the face. Add a Gaze for each. |
| Dog on a lead | `x = doghand.Lead(her, D, start=(-2, 0), face=0.0)` `x.pose(t)` | `arms='carry_l'` + `dog.lead` | dog_lead | 0.13 + 5.4 | Straight and flat. Own path: `perf=travel.go(...)` (gentle curves). |
| Pick the dog up | `x = doghand.Pickup(her, D, at=(0, 0), face=0.0)` `x.pose(t)` | `human.hands_on` | dog_pickup | 0.12 + 4.3 | The dog must stand where the call puts it. The lead is ignored: build the dog without one for this shot. |
| Dog on the lap | `x = doghand.Lap(her, D, seat, 0.0)` `x.pose(t)` | `sit` + `hands_on` | dog_lap | 0.08 + 6.9 | Fingers sink up to 24 mm into the body; the fur hides it, a bare or wet dog would not. |

Useful marks for sound, camera and cuts: `w.marks`, `w.seconds`, `w.at(t)` -> x, y, heading; `b.t_sit`, `b.t_up`, `b.t_stand`,
`b.t_arrive`, `b.t_say`; `a.marks` (a dict); `h.t_touch`, `h.t_swap`, `h.t_end`; `sc.t_press`, `sc.t_read`, `sc.t_end`; `x.t_grab`.

## 3. Putting it in a real scene

* **Points** are metres in the world: seats, readers, look targets, rails. The hips' place on the floor is `xy`, not the feet.
* **Seat:** middle of the cushion's top where the hips go, plus the way the sitter faces. Tested 0.30-0.55 m over the floor for
  adults and 0.49 for `teen_f`. **Children on adult seats crash** (`IndexError` in `act.seat_fit`) once the seat is higher
  than about 0.77 x `P['leg']`: `kid_7` from 0.42, `kid_5` from 0.36. Use the old `human.sit` for them (feet hang).
* **Reader:** a point ON the glass and its normal `face_n`, pointing out towards the person. Best 0.1-0.35 m ahead of the
  stop and 0.30-0.42 m to the card hand's side.
* **A floor that is not z = 0** (bus floor 0.30 m, platform). It differs per call:

| object | how to lift it |
|---|---|
| `travel`, `meet` bodies | `b.pose(P, t, base=(0, 0, 0.30))`; seat height given from that floor. `travel.go` also takes `ground=lambda x, y: 0.30` |
| `waiting.stand / sit` | `w.base = (0, 0, 0.30)` once; seat height from that floor. Do NOT use `floor_z=`: the body ends up 0.30 m too low |
| `Suitcase` | `c.pose(P, t, base=...)`, the same base as the body |
| `Handover`, `Scan` | nothing: they follow the two bodies |
| `hands.*` | no argument. `import functools; a.pf.pose = functools.partial(a.pf.pose, base=(0, 0, 0.30))`; card, reader and ticket points stay in the world |
| `Pickup` | `base=` when you build it |
| `Lap`, `Lead` | no argument, and `floor_z=` has the same fault: parent the figure and the dog to an Empty at floor height |

* **A bus that moves.** Easiest and safest: keep bus and people still at z = 0 and move the street past the windows; add
  `waiting.Sway`. If the bus must move, parent the people to it (`human.build('her', 'pax_f', parent=bus)`) and give all
  points in the bus's own space. Bodies and hands are then exact, also in a curve. Three things to know: call
  `bpy.context.view_layer.update()` after moving the bus and before posing; LOOK targets stay world points, so give
  `act.Gaze` a function (`lambda t: bus.matrix_world @ Vector(p)`); `Rail`, `Pole` and `Suitcase` do not work under a moving parent.
  Straight ahead only, `base=(x_bus(t), 0, 0.30)` every frame does it too.
* **Different body sizes** work without changes (steps and reaches scale), but re-check hands and seats per figure.

## 4. Checking your shot

**While building** (sheet of small pictures plus only the failing scores, 20-90 s):
`~/bpyenv/bin/python -I test/quick.py sit_down act step=6 yaw=50` -> `/tmp/bench/quick/sit_down_act.jpg`. `step=0` = scores
only, `mesh=1` = also the slow skin checks. `test/bench.py list` names the shots, `bench.py clip <shot> act` films one,
`bench.py compare <shot> old act` puts old and new side by side. One Blender process at a time.

**On your own figures**, inside your scene script:

```python
import motion_score
rec = motion_score.Recorder({'her': her}, fps=24, props={'card': [her['card']]}, mesh=True)   # ground=f on stairs; mesh=False is much faster
for i in range(int(8 * 24)):
    t = i / 24; pose(t); bpy.context.view_layer.update(); rec.add(t)
rep = rec.report(); print(motion_score.table(rep)); print(rep['fail'])                         # [] = everything inside the band
```

The bands come from the same measures on real captured people (`motion_score.py`: BANDS, REAL). They catch faults; they do
not say that a shot is good.

| score | good | what a fail looks like |
|---|---|---|
| `foot_slide_mm` | up to 120 | skating: usually `base` or the root was moved during a step |
| `foot_sink_mm`, `foot_float_mm` | up to 10, 15 | feet in or over the floor. All feet off by the same height: the recorder needs `ground=` |
| `pops`, `rot_pops` | up to 2 per 10 s | a one-frame snap: a hard change of performance, or a hold switched on without `blend_to` |
| `frozen_share`, `still_longest_s` | up to 0.10 | a doll: a held last frame. Make the performance longer than the shot |
| `reach_peak_mean` | 1.25-2.1 | 1.0 = the hand moves like a robot: use `act.bell`, not a straight ramp |
| `lead_spread_ms`, `torso_share` | from 20, from 0.025 | eyes, head and hand all start together, or only the arm moves |
| `sit_lean_deg`, `stand_lean_deg` | 35-75, 28-70 | sits or rises like a lift |
| `hand_hits`, `grip_gap_mm` | 0, up to 5 | hand through the prop, or the prop floating beside it |
| `joints_over`, `finger_jumps` | 0 | an arm or finger bent too far, or flickering |
| `prop_jump_mm` | up to 60 | a prop that teleports |

**By eye, in this order** (at real speed first, then frame by frame):
1. Feet: does any planted foot move against a floor line? On stairs: is the whole foot on the step?
2. The two seconds round every contact: hand on card, card on reader, hips on seat. Look from the shot's own camera.
3. Eyes: do they get there before the hand, and do two people look at each other's face, not the chest?
4. Elbows and wrists from the side the camera is on; then through body, bag and seat back.
5. The first and last ten frames, and every cut between two performances.
6. Groups: does anyone move in step with a neighbour, or stand inside one?

## 5. The engine (for a movement the table does not have)

```python
L = act.Geom(her).leg                                    # Motion positions are in units of the figure's leg length
m = act.load('83_37').mirror().cut(0.55, 6.0)            # a take, seconds; mirror() swaps left and right
m = m.place((0.0, 0.0), 0.0, at=0.0)                     # pelvis over x/L, y/L, heading (rad), at that second
m = m.steer((2.0 / L, 0.0), 0.0, a=0.3, b=4.3)           # bend the travel so it ends there (a planted foot is not moved)
pf = act.Performance(her, m, ground=None)                # feet locked to one print per step, legs kept in reach; pf.pose(her, t)
```

Pieces: `load / cut / mirror / resample / speed / place / steer / overlay / add_turn` (Motion methods), `join2 / join /
best_cut` (one take into the next at the best-matching moment), `seated / seat_fit` (a sit or stand take onto our seat),
`lap(P, side, k)` (a hand resting on the thigh), `blend_to`, `arm_state / set_arm` (blend any two arm poses), `arm_ik`,
`Gaze`, `bell` (a reach's timing). New takes: `python3 act.py convert clip.glb name [start end]`.

## 6. Data and licence

Data: CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (free to use, copy, modify and redistribute, also in
commercial products; the data itself may not be resold). Created with funding from NSF EIA-0196217. The skeleton clips
were taken from the Hugging Face mirror codepawl/cmu-mocap-glb (skeleton tier).
