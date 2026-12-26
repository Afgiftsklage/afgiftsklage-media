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
| `clear.py` | arms that go round legs, bodies and things | your pose function, wrapped | `pose = clear.keep(pose, figures, seconds)` |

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
* **Speed:** phone and scanner grips in `meet` are fitted once per hold and kept (still stateless: any frame, any order,
  the same pose). No `human.ALIVE` switch is needed round scan and approach any more.
* **Props show all the time.** A card, phone or scanner you added stays in the hand (also in a hand that holds a pole) until you
  set `P['card'].hide_render = True` (key = its name). Only `hands.*` (pocket) and `Handover` hide and show by themselves.

### Old and new in one shot

Safe: some people old, others new. Safe: old kit holds and face calls on top of a new body. Safe: old calls after new ones on the
same figure; nothing is left behind (checked: identical to never having mixed). **Not smooth:** the frame where one figure
changes from new to OLD (`human.pose`, `human.sit`) or back, because the two stand differently (80-245 mm): do that on a cut.

### One new performance after another on the same figure: `act.Chain`

A hard cut between two new objects jumps 45-500 mm even at the same place. `act.Chain` cross-fades them (body, feet, arms,
fingers, head) and keeps what each lays on top (phone, card, looks). Stateless like everything else.

```python
w = travel.go(her, [(0, 0), (3.0, 0)], seed=3)                       # walk, then wait with the phone
x, y, f = act.where(w)                                               # where it ends: place and heading
v = waiting.stand(her, (x, y), f, 12.0, 'phone', seed=4)
act.start_at(v, w)                                                   # the last millimetres: v starts exactly where w ends
ch = act.Chain(her, [(0.0, w), (w.seconds - 0.4, v)], blend=0.6)     # (second it starts, object); ch.pose(t); ch.seconds
```

* Each part runs on its own clock from its start second; give `(t_start, obj, t_in)` to enter the object later than its
  second 0 (e.g. `(5.0, b, 0.9)` to skip a stand-up's waiting). `act.crossfade(P, a, b, t_join)` is the two-part short form.
* An object that needs more than one call per frame (a rail, a Gaze): `act.Plus(w, rail.pose, gz.pose)`.
* `ch.where(t)` / `act.where(obj, t)` = (x, y, heading). `ch.at(t)` = which part and its local second.
* Feet: where both objects have a foot planted within 15 mm it stays put; further apart it takes one small settling step
  (left first, then right); while either side walks the feet are simply mixed.
* Checked (`test/act_scene_test.py chain`, worst one-frame jump under 15 mm): `travel.go` -> `waiting.stand` (calm, phone,
  bored), -> `hands.phone_check`, -> `hands.take_ticket`, -> `hands.tap_reader`, `meet.walk_sit` -> `waiting.sit`,
  `waiting.sit` -> `meet.stand_up`, `travel.go` <-> `meet.standing`, `waiting.stand` -> `travel.go(style='run')`.
* Weak: joining INTO something that walks (`tap_reader` walks in) mixes two strides for 0.6 s; join mid-stride where they
  match (`act.best_cut`) and look at it. Sitting -> standing objects only through `meet.stand_up`. Old `human.*` calls cannot be chained.


### Arms that don't go through anything: `clear.keep` (last line of every shot)

```python
import clear
pose = clear.keep(pose, [her, him], seconds, things=[pole, bag, D['body']])   # pose(t) = your shot's own function: bodies, holds, props
```
From then on `pose(t)` puts a forearm or hand that would be inside a thigh, a shin, the trunk, the head or one of `things` beside
it. The first call poses the whole shot once (12 times a second, 20-60 s for a 10 s shot) and solves all moments together, so the arm
goes round in one calm move; after that a frame costs nothing extra and may be posed in any order. An arm that is nowhere inside
anything is not touched. `start=` if your t does not begin at 0 (a shot cut out of a long time line: give it that shot's own seconds).
* `things`: closed meshes near the arms (pole, seat back, bag, door post; the dog's `D['body']`, which may move and bend). What a hand
  holds is left out by itself. Sleeve and coat may give 12 mm.
* Hands that hold on (`Rail`, `Pole`, `Handover`, `Scan`, a dog) stay where they are and only the elbow swings out. For your own hold: after posing
  it, `P.setdefault('_pin', {})['r'] = 1.0`. Use 2.0 for the short moment a hand closes on a card or lets go: then the elbow hardly
  swings either, because a wrist at its limit would take the fingers along.
* It does not know the OTHER person's body or the figure's own other arm; keep people apart as the table says.
* Check: `checks.arm_through(P, [other_P, pole, ...])['hits']` on a posed frame, or `test/through_test.py <shot>` for the bench. Up to about
  20 mm is a hand resting on something soft; more is a fault. A hold that cannot reach its spot shows up here too: move the thing or the person.

## 2. What to call

First code = once, second code = every frame at second `t`. Every call was run as printed here. "Time" = median seconds to pose one
frame, all people in the bench shot together, without rendering; "+" = building it. Measured on the shared 4-core box
at load 10-18, so compare rows; a quiet machine is faster. Phone and scanner rows: the first frame takes 5-20 s more.
Angles are radians, 0 looks along +x.

| movement | new call | instead of | bench shot | time | known weakness |
|---|---|---|---|---|---|
| Stand and wait | `w = waiting.stand(her, (0, 0), 0.0, 20.0, 'calm', seed=4, look={'bus': (8, 3, 1.4)})` `w.pose(her, t)` | `human.pose(arms='still')`, `clip 'mx_idle_shift'` | queue_idle | 0.32 (3 people) + 7 | Moods: calm, watch, bored, phone, cold, fidget. She may shift her feet by a small step: leave 0.2 m free. A small act every 5-12 s; to direct a shot: `acts=[(1.5, 'shift', 'l', 1.3)]` ('shift', 'step', 'sleeve', 'chin') and `look={'keys': [(0, 'ahead'), (3, 'bus')], ...}`. 'sleeve' and 'chin' need a free arm (`arms='hang'`). |
| Wait with a phone | `w = waiting.stand(him, (0, 0), 0.0, 20.0, 'phone', seed=12)` `w.pose(him, t)` | `hold_phone` + `look` | queue_idle, group | as above | Add the phone first. The thumb does not scroll; for that use `hands.phone_read`. |
| Group | `ws = [(P, waiting.stand(P, xy, R(f), 20.0, m, seed=i)) for i, (P, xy, f, m) in enumerate([(her, (0, 0), 0, 'watch'), (insp, (0.9, 0.2), 20, 'bored'), (kid, (1.6, -0.3), -10, 'fidget')])]` `for P, w in ws: w.pose(P, t)` | a loop over `human.pose` | group | 0.50 (6) + 9 | Give each their own seed and mood. Nobody avoids anybody: keep 0.6 m apart. |
| Two talk | `wa, wb = waiting.talk(her, him, (0, 0), 0.0, 20.0, seed=1)` `wa.pose(her, t); wb.pose(him, t)` | `clip 'mx_talk'` | group | in group | No lip movement (`wa.turns` says who speaks when). |
| Walk and stop | `w = travel.go(her, [(0, 0), (3.6, 0)], face_end=R(90), seed=3)` `w.pose(her, t)` | `pose(walk_k, dist, arms='swing')` | walk_turn_go, walk_people (3: 0.11) | 0.04 + 0.2-0.9 | Tested from 0.3 m up. `style='brisk'` or `'slow'`; `stop=False` walks on out of shot. |
| Corner | `w = travel.go(her, [(0, 0), (3, 0), (3, 3)], seed=1)` `w.pose(her, t)` | `loc` + `face` curves | walk_turn_go | 0.04 + 0.9 | The corner is a curve over 2-3 steps: she passes about 0.3 m inside the point (`w.info['miss']`, at most 0.45). Points closer than a step are merged; a path nobody can walk raises ValueError. Nothing is avoided: keep furniture off the path. |
| Turn on the spot | `w = travel.turn(her, (0, 0), 0.0, R(120))` `w.pose(her, t)` | `face` curve | turn_52 | 0.04 + 0.6 | Small turns (under 30 deg) are better done with Gaze. |
| Run | `w = travel.go(him, [(-9, -0.4), (-3.5, -0.1), (0, 0.45)], style='run', t_go=0.6, speed=2.8, seed=2)` `w.pose(him, t)` | `pose(gait='run', speed=3.3)` | run_bus | 0.03 + 0.8 (quiet machine) | A jog for the bus, not a sprint: stands `t_go`, runs, slows over a few steps, stops. Bends up to 40 deg per point are steered; no corners. 2.0-2.3 m/s = slow jog, over 3.3 the strides get long. From standing: `act.Chain` after a `waiting.stand`. |
| Stairs up | `f = travel.stairs((1.0, 0), 0.0, 5, 0.17, 0.29); w = travel.go(her, [(0, 0), (3.6, 0)], ground=f, seed=1); gz = travel.look_steps(w, f)` `w.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` | steps_up | 0.03 + 0.8 | A hand on the rail going up fails the joint check: leave it off. |
| Stairs down | `f = travel.stairs((1.0, 0), 0.0, 5, -0.17, 0.29, z0=0.85); w = travel.go(her, [(0, 0), (3.6, 0)], ground=f, seed=1); rl = travel.Rail(her, w, 'r', [(1.0, -0.45, 1.75), (2.45, -0.45, 0.90)]); gz = travel.look_steps(w, f)` `w.pose(her, t); rl.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` + `hand_on` | steps_down | 0.03, 0.09 on the rail + 0.9 | The hand rests on the rail, it does not grip it. The rail must be about 0.45 m to the side. |
| Board a bus | `f = travel.stairs((1.0, 0), 0.0, 1, 0.30, 0.45); w = travel.go(him, [(0, 0), (3.0, 0)], ground=f, speed=1.1, seed=1); gz = travel.look_steps(w, f)` `w.pose(him, t); gz.pose(him, t)` | `pose(ground=f)` | board | 0.07 (2) + 1.6 | An adult's hand rarely finds the pole by itself. A child climbs 0.30 m slowly, trunk forward: leave it 0.5 s more, and give it the door post: `po = travel.Pole(kid, wk, 'r', (x, y), z=0.75, radius=0.035, when=(4.95, 5.3), palm=(1.0, -0.2))`, `po.pose(kid, t)` after the walk's (post about 0.3 m to its side; `when` = on the post, let go before the arm trails behind the body, or the elbow snaps). |
| Get off | `f = travel.stairs((1.0, 0), 0.0, 1, -0.30, 0.45, z0=0.30); w = travel.go(her, [(0, 0), (3.0, 0)], ground=f, speed=1.05, seed=1); gz = travel.look_steps(w, f, ahead=1.2)` `w.pose(her, t); gz.pose(her, t)` | `pose(ground=f)` | alight | 0.04 + 1.0 | As boarding: no hand on the pole. |
| Suitcase | `w = travel.go(her, [(0, 0), (4, 0), (4, 2.5)], speed=1.1, swing=0.8, seed=3, t_go=1.2, after=1.7); c = travel.Suitcase(her, w, 'r'); gz = c.look()` `w.pose(her, t); c.pose(her, t); gz.pose(her, t)` | `arms='carry_r'` + `human.carry` | suitcase | 0.08 + 0.8 | Tested on a flat floor only, not over a step. `t_go=1.2`: she reaches back for the handle with a glance (`c.look()`), then goes; with a `t_go` under 0.9 the hand is on it from the start. She lets go once the case stands (`after` 1.7 or more; `let_go=False` keeps the hand on). `obj=` takes your own model. |
| Sit down | `b = meet.sit_down(her, seat, 0.0, t0=0.5)` `b.pose(her, t)` | `human.sit(k=0..1)` | sit_down | 0.12 + 0.2 | Starts 0.67 m in front of the seat, side on (`b.xy0`, `b.face0`), and needs that floor free. Hips go back and down in one 1.5 s move, lean at most about 40 deg, then she leans back, shuffles on the seat and her hands move. A child on an adult seat: `ValueError` (see 3). |
| Walk and sit | `b = meet.walk_sit(her, [(3.2, 0.75)], seat, 0.0)` `b.pose(her, t)` | walk, then `sit(k)` | walk_sit | 0.06, 0.2 seated + 0.8 | Tested from 0.8 m up, coming from the front. Squeezing in along a seat row is not tested. |
| Stand up | `b = meet.stand_up(her, seat, 0.0, t0=1.2)` `b.pose(her, t)` | `human.sit(k=1..0)` | stand_up | 0.11 + 0.1 | Needs 0.5 m free in front: she steps 0.28 m clear of the seat (`clear=`, `b.xy1`). |
| Stand and walk | `b = meet.stand_up(her, seat, 0.0, t0=1.5, then=[(1.6, 0.4), (1.6, 3.0)])` `b.pose(her, t)` | `sit`, then `pose(walk_k)` | stand_walk | 0.05, 0.2 seated + 0.9 | A first point more than 30 deg off the seat's face adds a turn of about 1 s. |
| Ride, seated | `sw = waiting.Sway(20.0, seed=2); s = waiting.sit(her, seat, 0.0, 20.0, 'calm', seed=21, sway=sw, look={'window': (1, -3, 1.3)})` `s.pose(her, t)` | `human.sit(hands='lap')` | ride | 0.46 (4) + 22 | Same `sw` for everybody (`Sway(..., events=[(1.9, -2.0, 0.4)])` = second, forward, sideways: brakes and bends where you want them). `style=` 'window', 'apart', 'crossed'; `bag=obj`. A small act every 3-7 s, or `acts=[(2.4, 'settle', 'l', 1.6)]` ('settle', 'foot', 'hand', 'bag', 'chin'; 'chin' can jerk the elbow, look at it). A seat nobody can sit on (hips over 1.5 leg lengths up, or under 0.3) is a `ValueError`. |
| Ride, standing | `sw = waiting.Sway(20.0, seed=2); w = waiting.stand(her, (0, 0), 0.0, 20.0, seed=24, sway=sw, rail=('l', (0.32, 0.25, 1.25)))` `w.pose(her, t)` | `hand_on` + `grip` | ride | in ride | Pole up to about 0.45 m from `xy`, ahead and to that side; at 0.6 m the hand stays 0.1 m short. |
| Card out and held out | `a = hands.card_from_pocket(her, (0, 0), 0.0, show_to=human.eye_world(insp), t0=0.6)` `a.pose(t)` | `hold_card(lift)` | take_card | 0.19 (2) + 1.5 | Thumb on top, card 25-35 cm in front of the body at waist height. At `reply=` (default `marks['shown']` + 1.9; `False` = never) she nods and lowers it. The card appears at the pocket: do not go close on the hip. Leave 0.2 m free to her left. Pose `insp` before you build it. |
| Card held up to the viewer | `a = hands.card_from_pocket(her, (0, 0), 0.0, show_to=LENS, t0=0.35, viewer=True, reply=5.3)` `a.pose(t)` | `hold_card(1, aim=0)` | show_viewer | 0.19 (2) + 1.5 | LENS = the camera's world point. Palm to the viewer, the card in front of the palm: the little finger bent forward against the side edge at the bottom corner, the thumb over the other side edge, the other fingers behind it, the hand beside the shoulder, elbow down. The card is level and looks 20 degrees past the lens, to the middle of the body (`VIEWER['yaw']`). Leave room beside her. Only the hold: `hands.view_card(her, LENS)`. |
| Card stretched out to the viewer | the same with `viewer='straight'` | `hold_card(1, aim=0)` | show_straight | 0.19 (2) + 1.5 | The same hold on a nearly straight arm, up and forward; when it has been seen the arm comes in again. Put the camera low and close (about 0.95 m high, 1.5 m away, aimed at her chin, see the stage in `test/bench_card.py`): the card tips down towards it, which keeps the wrist inside its range. With the camera at eye height use `viewer=True`. |
| Answer to something held out | `a.pose(a.marks['shown']); c = tuple(her['card'].matrix_world.translation); b = hands.answer_offer(insp, (1.1, 0), math.pi, c, hands.at(her['card']), human.eye_world(her), t0=a.marks['shown'] - 0.45)` `a.pose(t); b.pose(t)` | none | take_card | with the row above | Looks, half step, lean, hand of `side='l'` up to 13 cm short of it (`gap=`), nod (`b.marks['nod']`), back. He does not take it: for that use `meet.Handover`. Pose the one who offers first. |
| Card on a reader | `a = hands.tap_reader(her, (0.23, -0.42, 1.12), stop=(0, 0), face=0.0, face_n=(math.cos(R(155)), math.sin(R(155)), 0.0))` `a.pose(t)` | `human.tap_card` | tap_reader | 0.10 + 0.6 | The card is in the hand before and after (no pocket). Keep `a.marks['reach_m']` under 0.45: at 0.55 m to the side it misses by 40-60 mm. The hand is on its own side of the reader, palm in, the card pointing in and up over it (Mads 23 Dec 2026; before, the hand turned outward). A big ring or a head tilted back (`props.stander`): reader = the middle of the ring on the glass, face_n = the way the glass faces, upward part too (test/bench_card.py, tap_stander). Film it over the shoulder of the free arm, from above: from lower down her forearm hides the card. |
| Ticket from a machine | `slip = Matrix.Translation((0.40, -0.12, 0.875)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); a = hands.take_ticket(her, (0, 0), 0.0, ticket=slip, t0=0.5)` `a.pose(t)` | `hold_card` at the slot | ticket | 0.09 + 1.0 | `ticket` = where the slip lies, print up, its y away from her, 3-4 cm of the near edge free over the tray lip. Thumb on top, reads, glances up, into the pocket at `away=` (default read + 1.75; `False` = keeps it). It moves the prop `name='card'`; for a paper slip add one with `human.add_card(..., name='slip')` and hide the card. |
| Phone out, tap, away | `a = hands.phone_check(him, (0, 0), 0.0, t0=0.4, away=6.9, glance=5.0, seconds=9.9)` `a.pose(t)` | `hold_phone` + `thumb(tap)` | phone_tap | 0.16 + 6.6 | Taps come by themselves in bursts between reading and `away` (`a.marks['taps']`; or give `taps=(...)`). One look up at `glance=`. `seconds` at least `away` + 2.8. The phone appears at the pocket. |
| Read and scroll | `a = hands.phone_read(him, (0, 0), 0.0, seconds=8.0, glances=(5.6,), other=2.75)` `a.pose(t)` | `hold_phone` + `look` | phone_read | 0.13 + 5.2 | `other=` = second at which the free hand's index finger joins for 2 s (None = never). The thumb can go a little INTO the glass while scrolling. Fine at half figure, not in a close-up of the hand. |
| Phone to the ear | not solved: use the old `human.phone_ear` on an old pose | | none | | On a new body it takes 45 s and bends the arm too far. |
| Hand a card over | `h = meet.Handover(her, insp, t0=1.0, after=meet.card_read); b1 = meet.standing(her, (0, 0), 0.0, 8.0, leans=[h], toward=(1.12, 0)); b2 = meet.standing(insp, (1.12, 0), R(180), 8.0, 'calm', leans=[h], toward=(0, 0))` `b1.pose(her, t); b2.pose(insp, t); h.pose(t)` | two `hold_card` + `hide_render` | handover | 0.17 (2) + 0.3 | Both need their own card (the new one shows after the swap: same picture on both). Stand 0.8-1.4 m apart (card jump at the swap under 3 mm): over about 0.9 m each takes a half step in, and back or up again after it (`meet.standing(..., close=False)` turns that off). The taker keeps the card up: for giving it back, a second Handover with `before=meet.card_read`. |
| Scan a phone | `sc = meet.Scan(insp, him, t0=1.0); b1 = meet.seated(him, seat, 0.0, 8.0, leans=[sc], toward=(1.12, -0.16), deg=22.0); b2 = meet.standing(insp, (1.12, -0.16), R(172), 8.0, 'calm', leans=[sc], toward=(0.3, 0), deg=9.0)` `b1.pose(him, t); b2.pose(insp, t); sc.pose(t)` | `hold_scanner` + `read_scanner` | scan | 0.13 (2) + 11 (quiet machine) | The phone is in his hand from frame 1. After the scan the inspector taps the screen with his free hand (`tap=False` turns it off; `read=` = seconds he reads). The two devices are small and hidden from behind either person: film from the side. |
| Scan a card | `sc = meet.Scan(insp, her, t0=shown - 0.3, card='card', near=0.085, over=0.012); a = hands.card_from_pocket(her, ..., reply=sc.t_press + 0.55)` `a.pose(t); b.pose(insp, t); sc.pose(t)` | `hold_scanner` | scan_card | 0.2 (2) + 11 | She holds the card out herself, Scan does only the inspector. Film it from the side of their free arms: from the other side his forearm hides the card. |
| Inspector walks up | `b1 = meet.walk_up(insp, (3.75, -0.72), (0.80, -0.62), (0.1, 0.0), 9.0); b2 = meet.seated(him, seat, 0.0, 9.0)` `b1.pose(insp, t); b2.pose(him, t); act.lap(him, 'l', 1.0); meet.scanner_hang(insp, 'l'); meet.phone_up(him, human.eye_world(insp), act.bell((t - b1.t_say - 0.9) / 0.85), 'r', t, out=0.40, tip=0.5)` | `pose(walk_k)` + `clip 'mx_talk'` | approach | 0.11 (2) + 12 (quiet machine) | He slows, turns and stands; no gesture by itself. At `b1.t_say` lay `meet.ask(insp, k, 'r', human.eye_world(him), t)` on it (open hand: your ticket?) or use `gesture=0.45` (captured forearm). Straight on to the scan: a `meet.Scan` with `t0=b1.t_say + 0.75` instead of `phone_up`, and `leans= / steps= / idle=` as in `standing` (shot approach in `test/bench_meet.py`). No speech in the face. Add a Gaze for each. |
| Dog on a lead | `x = doghand.Lead(her, D, start=(-2, 0), face=0.0)` `x.pose(t)` | `arms='carry_l'` + `dog.lead` | dog_lead | 0.13 + 5.4 | Straight and flat. Own path: `perf=travel.go(...)` (gentle curves; no weight shifts at the end then). After the stop the dog looks at her, sniffs, looks up, sits `sit=1.85` s later. |
| Pick the dog up | `x = doghand.Pickup(her, D, at=(0, 0), face=0.0)` `x.pose(t)` | `human.hands_on` | dog_pickup | 0.12 + 4.3 | The dog must stand where the call puts it. The lead is ignored: build the dog without one for this shot. 11.4 s: held from `x.t_hold`, she strokes its neck from 2 s after that. `lively=False`: no dangling legs, no strokes, 8.8 s. |
| Dog on the lap | `x = doghand.Lap(her, D, seat, 0.0)` `x.pose(t)` | `sit` + `hands_on` | dog_lap | 0.08 + 6.9 | Fingers sink up to 24 mm into the body and the skin at the folded hip stretches open; the fur hides it, a bare or wet dog would not. 12.2 s; keep `strokes=` at least 0.7 s apart; she looks out at `x.t_window`. |

Useful marks for sound, camera and cuts: `w.marks`, `w.seconds`, `w.at(t)` -> x, y, heading; `b.t_sit`, `b.t_up`, `b.t_stand`,
`b.t_arrive`, `b.t_say`; `a.marks` (a dict); `h.t_touch`, `h.t_swap`, `h.t_end`; `sc.t_press`, `sc.t_read`, `sc.t_end`; `x.t_grab`.

## 3. Putting it in a real scene

* **Points** are metres in the world: seats, readers, look targets, rails. The hips' place on the floor is `xy`, not the feet.
* **Seat:** middle of the cushion's top where the hips go, plus the way the sitter faces. Tested 0.30-0.55 m over the floor for
  adults and 0.49 for `teen_f`.
* **Children on adult seats** (seat higher than 0.875 x leg length over the floor: `kid_7` from 0.44 m, `kid_5` from 0.35 m):
  `waiting.sit` (all moods), `meet.seated` and `doghand.Lap` seat them back with the knees at the cushion's front edge
  (`edge=0.26` m ahead of the seat point), lower legs hanging, feet off the floor, and in `waiting.sit` a short leg swing now
  and then. `meet.sit_down / walk_sit / stand_up` cannot climb: they raise a `ValueError` that says so. Cut to the seated child.
* **Reader:** a point ON the glass and its normal `face_n`, pointing out towards the person. Best 0.1-0.35 m ahead of the
  stop and 0.30-0.42 m to the card hand's side.
* **A floor that is not z = 0** (bus floor 0.30 m, platform). One way for every object, given when you build it:
  * `floor_z=0.30`: the floor is at that world height. All your points stay world points (a seat 0.49 m over a 0.30 m floor
    is `(x, y, 0.79)`).
  * `base=(x, y, z)`: the whole action is moved there; places, paths and seats are given relative to it.
  * Look targets, readers, rails, poles and `show_to` are never moved by either: they are points.
  Taken by `waiting.stand / sit / talk`, all `hands.*`, `meet.standing / seated / sit_down / walk_sit / stand_up / walk_up`,
  `travel.go` (and `Rail`, `Pole`, `Suitcase` follow their walk), `doghand.Lap / Lead / Pickup`. `Handover` and `Scan` follow
  the two bodies. The old ways still work (`b.pose(P, t, base=...)`, `w.base = ...`, `ground=`), but with `w.base` set
  afterwards the look points do not move along. `floor_z=` in `waiting.sit` and `doghand.Lap` used to put the body 0.30 m too low: fixed.
  Checked exact (`test/act_scene_test.py floor`).
* **A bus that moves.** Easiest and safest is still: bus and people still at z = 0, the street moves past the windows, plus
  `waiting.Sway`. If the bus must move, parent the people to it (`human.build('her', 'pax_f', parent=bus)`) and give every
  point in the BUS's own space: places, seats, rails, poles, readers, look targets, `show_to`. That is the default for a
  parented figure (`space=None` = the figure's parent; `space='world'` or `space=some_object` to say otherwise) in
  `act.Gaze`, `waiting.*` (looks, rail), `hands.*`, `travel.Rail / Pole / Suitcase`. A target given as a FUNCTION of t always
  returns a WORLD point (`lambda t: human.eye_world(insp)`), also for `show_to`. Call `bpy.context.view_layer.update()`
  after moving the bus and before posing. Checked exact on a bus that turns, climbs and leans (`test/act_scene_test.py bus`).
  Not done: `doghand` (dog and lead) under a moving parent, and `meet.Handover / Scan` are only checked with no parent.
* **Different body sizes** work without changes (steps and reaches scale), but re-check hands and seats per figure.

First frame: pose the first frame of every process (and any frame after a jump in time) TWICE with
`bpy.context.view_layer.update()` in between. Before the first pose people and props are still parked far below, and whatever
looks at them (Gaze, a reader, a partner's hand) reads that old place: the head hung 43 degrees down for one frame. The PC
starts one process per shot, so it shows as a twitch at the start (found by the Danish long video).

Clothes: the new legs move more than the old ones, so give everybody who walks, runs or sits `human.tuck_layers(P, waist=0.10,
waist_pull=0.012)` and `human.fill_neck(P)` right after `build()` (HUMANS.md, "Skin inside the collar"): no shoe shaft through
the trouser leg, no hole in a collar when the head turns.

## 4. Checking your shot

**While building** (sheet of small pictures plus only the failing scores, 20-90 s):
`~/bpyenv/bin/python -I test/quick.py sit_down act step=6 yaw=50` -> `/tmp/bench/quick/sit_down_act.jpg`. `step=0` = scores
only, `mesh=1` = also the slow skin checks. `test/bench.py list` names the shots, `bench.py clip <shot> act` films one,
`bench.py compare <shot> old act` puts old and new side by side. One Blender process at a time.

**The real-scene cases** (child on an adult seat, raised floors, joins, a moving bus, speed, handover distances):
`~/bpyenv/bin/python -I test/act_scene_test.py [child floor chain bus speed handover] [sheet=1]`, exit code 1 on a failure; sheets in `/tmp/bench/scene/`.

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
4. Elbows and wrists from the side the camera is on; then through body, bag and seat back (`clear.keep`, section 1, and `test/through_test.py`).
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
`lap(P, side, k)` (a hand resting on the thigh), `blend_to`, `arm_state / set_arm` (blend any two arm poses, also on a chest that was leaned after the capture; `test/lean_arm_test.py`), `arm_ik`,
`Gaze`, `bell` (a reach's timing), `Chain / crossfade / where / start_at / Plus` (one object after another),
`floor_base / to_world / space_of` (floors and spaces), `hang_legs / seat_high` (legs too short for the seat). New takes: `python3 act.py convert clip.glb name [start end]`.

Living idle arm (round 7, 23 Dec): an arm with nothing to do bends, drifts and answers the busy hand by itself: `act.free_arm(P, side, t, drive=, seed=)`.
Everything in `waiting`, `meet`, `hands` and the dog lead uses it. Off: `meet.standing(..., free=False)`, `meet.walk_up(..., free=False)`, `a.idle = ''` on
a `hands` action. After an action people breathe out (`meet.sigh(m, t)`) and the inspector of `answer_offer` ends about 3/4 step further back. After
`travel.run` he stands bent and breathes hard; the rail hand goes ahead of the body; a parked `Suitcase` waits up to 14 cm further back until she takes it.

Petting on the lap: `Lap(..., strokes=[...])` takes `(start, seconds, from, to)` tuples (0 = between the ears, 1 = root of the tail); an optional fifth value `'scratch'` (fingertips behind
the ears, hand still) or `'thumb'` changes the kind. Moments: read `x.t_*` / `w.marks`, never fixed seconds: 23 Dec the scan (`settle=0.42`,
was 0.55) and the held card (`hold=0.9`, was 1.0) became shorter.

## 6. Data and licence

Data: CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (free to use, copy, modify and redistribute, also in
commercial products; the data itself may not be resold). Created with funding from NSF EIA-0196217. The skeleton clips
were taken from the Hugging Face mirror codepawl/cmu-mocap-glb (skeleton tier).

## People who stand still, stand still (24 Dec 2026)
The recorded actors rock from foot to foot and look about without a break; on screen that read as shaking. `act.settle(m)` now
runs inside `hands.stand` and `meet.standing` (so in every card, phone, ticket, handover and scan scene): while both feet stand,
only the slow drift, the breath and what is meant (a lean, a weight shift, a nod) is left. `still=0.0` gives the old restless
take back. A glance shorter than about 1.6 s is mostly the eyes' work, and waiting people settle for longer at a time. Nothing to
switch on; a video pinned to an older commit does not get it.
