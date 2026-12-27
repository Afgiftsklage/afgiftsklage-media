# Real people in the Blender Reels (test, 10 Dec 2026)

Mads, 10 Dec 2026: "could you make the chess pieces more human? You made legs for the dog, we now have an arm for the
phone, so I feel like we should try to go more into actual humans." This folder is the test: one shared cast of real
human figures that any Reel or long video can use instead of the vinyl pawns. **Mads picked the real people (option A)
on 10 Dec 2026** and asked for a natural walk and a correct-looking inspector: both done below (mocap walk, two
inspector looks). Reels switch over one by one (each Reel's own thread).

## What it is
- **Bodies, clothes, hair, skin, eyes:** MakeHuman assets, all **CC0 1.0** (the `*_cc0` asset packs and MakeHuman's
  system assets: commercial use, no credit, may be shared). Made with **MPFB 2.0.18** (MakeHuman plugin for Blender,
  GPL-3.0 code from extensions.blender.org). MPFB runs only in the cloud to *make* the people; it is never installed on
  the PC and none of its code is in a render.
- **Rig:** MPFB's game-engine rig (pelvis, spine, neck, head, arms, legs, all fingers).
- **Output:** `humans.blend` (~80 MB, textures packed), one collection `H_<name>` per character. It lives in
  `afk-assets/humans/humans.blend` (PC: `C:\Users\madso\afk-assets\humans\`), not in git (size). Point elsewhere with
  `AFK_HUMANS=<file>`.

## The cast (make_humans.py, CAST)
| name | who | clothes (all CC0) |
|---|---|---|
| `pax_f` | woman, ~30 | fisherman sweater (tint it: the travelling yellow `#f6c419`), wool trousers, ankle boots, hair bun |
| `pax_m` | man, ~35 | plaid shirt + jeans, trainers, short hair |
| `insp_b` | bus / metro inspector, ~40 | quilted jacket recoloured black, black trousers, light-blue shirt (RECOLOUR in make_humans.py); `dress_inspector(P, 'bus')` adds a yellow ID card and a body camera; no cap |
| `insp` | train inspector, ~45 | navy suit, light-blue shirt, navy tie (was red, recoloured 10 Dec); `dress_inspector(P, 'train')` adds a plain navy peaked cap |
| `insp_f` | female train inspector, ~45 (Reel 25) | the women's trouser suit in the same navy / light-blue / navy tie (shares the men's suit atlas), black shoes, hair tied back under the cap; `dress_inspector(P, 'train')` |
| `old_f` | pensioner, ~75 | trouser suit recoloured slate `#5d6b7e` (a skirt tore when she sat), flats, grey bob |
| `kid_10` | girl, ~10 | sweater (tint it, e.g. coral `#ff7a5c`), trousers, trainers, ponytail |
| `kid_7` | boy, ~7 | grey polo (tint it, e.g. light blue `#8fc3ea`), cargo trousers, trainers |
| `kid_5` | girl, ~5 | white tee (tint it, e.g. warm yellow `#f2c14e`), trousers, trainers, bob |
| `teen_m` | boy, ~16, slim | denim shirt + jeans, trainers, messy short hair (looks young enough for a child ticket) |
| `teen_f` | girl, ~15 | white tee (tint), cargo trousers, trainers, ponytail (no CC0 hoodie exists in the packs) |
| `com_f` | woman, ~42 | double-breasted trouser suit (reads as a coat; tint it, e.g. camel `#a8814f`), ankle boots |
| `com_m` | man, ~30 | dark suit, brown shoes |
| `pax_f2` | woman, ~30 | white tee (tint), cargo trousers, ankle boots, afro |
| `pax_m2` | man, ~28 | white tee (tint), wool trousers, trainers |
| `driver` | bus driver, ~50 | grey polo (tint it navy `#1f2b3d`), cargo trousers |
Add people by adding a recipe (phenotype sliders 0..1 + asset names from the packs) and re-running make_humans.py.
Shirts with the MakeHuman logo (casualsuit02/04, female_casualsuit01/02) are not used (no logos rule).

## Using it (human.py)
```python
import human                                   # pipeline3d/humans on sys.path
P = human.build('her', 'pax_f', 'real', tints={'sweater': '#f6c419', 'pants': '#283040'})
human.tune_poles(P)                            # once after build (knee/elbow direction)
human.add_phone(P)                             # real-size phone (7.5 x 15.5 cm) in the right hand
# every frame:
human.pose(P, loc, face, t, walk_k=1.0, speed=1.25)   # root at the feet, face 0 = +x like pose_pawn; walk_k 0..1
human.hold_phone(P, lift=0.4, reach=0.0)               # screen square to her eyes, fingers round the far edge
human.look(P, pitch, yaw)                              # head turn (pitch > 0 looks down)
```
- **Walk = real motion capture** (CMU Graphics Lab Motion Capture Database, subject 07 trial 01; their FAQ: "may be
  copied, modified, or redistributed without permission"). `mocap.py` turns an ASF/AMC take into one seamless cycle of
  segment directions (`motions/walk.json`; `walk_b.json` = subject 08, a longer stride). Each frame the legs, arms,
  spine, clavicles and pelvis are posed by FK from it; the phase follows the distance walked, stride scaled to our leg
  length, so the planted foot stays put (measured: ~3 cm drift per step); the body drops onto the lowest heel / ball /
  toe (smoothed, so no jolt). Palms face the thighs, fingers rest curled. `walk_k` blends standing <-> walking.
  **Pass `dist=` (the distance the root has moved) whenever the walk speed changes along a path**, else speed*t is used.
  `gait='walk_b'` switches the take. More takes: `python3 mocap.py walk <subject>.asf <trial>.amc motions/<name>.json`
  (short takes: add `0.02 0.98 30` = trim start/end and the shortest strike gap; that is how `run.json` was made).
- **Arms:** `arms='swing'` (the actor's swing), `'still'` (hanging relaxed), `'keep'` (IK, after `hold_phone`).
- **Phone hand:** the phone's back lies on the palm across the hand, fingers reach round the far long edge, thumb on
  the near edge (how people hold a phone to read); grasp.py fits the fingers to it. Screen = `P['screen']` (swap its material for the Reel's screen image).
- **Styles:** `'real'` (MakeHuman skin with subsurface, real fabric textures, tints keep the weave) and `'vinyl'`
  (one smooth colour per surface: skin, hair, clothes; reads as people but stays a designer-toy world).
- **Clothes fit:** make_humans.py hides body skin under (and poking through) garments, and inner garments that poke
  through outer ones; outer layers sit 7 mm out so a waistband never shows through a sweater.

## Actions (all called every frame, after pose() or sit())
```python
human.sit(P, seat, face, t, floor_z, k=1.0, hands='lap'|'keep'|'still')  # seat = world point on the cushion under
        # the hips (z = cushion top); feet flat in front of the knees or dangling (children); k 0..1 sits down
human.pose(P, loc, face, t, walk_k, ground=f, bend=0.15, arms='keep_r'|'carry_l'|...)  # ground f(x,y)->z: steps
        # (a bus door step, kerb, stairs); bend leans in; keep_r = right arm on IK for a hold, left still swings
human.add_card(P, size=human.CARD, color='#e8c35a', grip='show')   # card / card holder (size w,h,thickness); P['card_face'] = print plane
        # grip 'show' (default, Mads 10 Dec): card deep in the hand at one end, palm on its back, fingers up behind it
        # with only the tips over the top edge, a little space between the fingers, thumb flat up the print from the
        # lower corner; 'pinch' = a paper slip, held the same way a little lower (the old tips-only pinch went through)
human.hold_card(P, lift, aim)        # 0 = resting (lap or waist, print up), 1 = held out at chest towards aim (rad, + = left)
human.wave_card(P, t, k, aim)        # card up high, waved at someone a few metres away (k raises it)
human.tap_card(P, reader_world_pt, k) # card flat on a reader; returns the shoulder-reader distance (keep it under ~0.6 m)
human.add_scanner(P); human.hold_scanner(P, raise_, target=world_pt); human.scanner_slip(P, out)   # slip prints out
human.phone_ear(P, k); human.thumb(P, tap=0..1, swipe=-1..1)       # after add_phone / hold_phone; at rest the thumb
        # lies on the phone's near long edge, tip up, off the screen (POV readable screens); tap brings it onto the screen
human.hands_on(P, center_world, width)   # both palms on an object (bag on the lap, lifting a dog); animate center
human.grip_point(P, 'l') + pose(arms='carry_l') + carry(P, 'l')     # a bag hanging from the hand (parent it to the empty)
human.look(P, pitch, human.shake_no(t, t0))                          # head shake "no"
human.hide_head(P, True)              # POV: head skin, hair, eyes, brows (and cap) hidden; neck, arms, hands stay
cam.location = human.eye_world(P)     # POV camera at her eyes
human.pose(P, loc, face, t, walk_k, speed=3.3, dist=d, gait='run', ground=f)   # run (CMU 35_17, ~3.3 m/s, whole-body
        # lean); with ground= the last stride lands up on a train floor / step: running and jumping up into a door
human.hand_on(P, 'l', world_pt, normal, along)   # palm flat on a surface (door frame, pole, wall); arms='keep_l'
human.lean_out(P, loc, face, t, k, frame_pt, frame_normal, side='l', yaw)   # lean out of an open train door, hand
        # on the frame, look along the platform; animate k 1 -> 0 to pull back in
human.add_whistle(P); human.whistle(P, k)        # conductor's whistle to the lips (fist, mouthpiece in the lips)
human.add_scanner(P); human.read_scanner(P, k)   # hold the handheld up to read it: screen to her eyes, head tips down
human.fist(P, side)                               # a loose fist
```
## Holding things: fingers touch, never go through (grasp.py, 11 Dec 2026)
Mads (10 Dec): "holding something doesn't look right ... fingers going through everything". Every hold call above
(hold_phone, thumb, phone_ear, hold_card, tap_card, wave_card, hold_scanner, read_scanner, whistle) now ends with
`grasp.grasp()`, which keeps the hand-set shape as the target and fits it to the object on the real skin:
1. **Place** (once per object): the held prop shifts by the smallest move (max 12 mm) that takes it out of the palm
   and the hand-set fingers. Prop spots inside the hand also scale with hand size (`_in_hand`, from pax_f's hand), and
   the phone's far edge sits at the middle finger's last joint for every hand (kids and men no longer miss it).
2. **Close**: phone, scanner and card fingers close from nearly straight and each joint stops when its segment
   touches (GraspIt!-style AutoGrasp: the base joint freezes on contact, the outer joints keep curling); the thumb
   swings in from its rest pose until it touches.
3. **Settle**: the evaluated, deformed skin is tested against the prop (BVH triangle overlap) and the finger or thumb
   that still crosses it turns by the smallest step that clears it. Needed for thin cards: a finger can straddle a
   0.8 mm card with every vertex outside it. Side lock: on a thin prop (card, ticket) no finger or thumb may swap to
   the other face, so the thumb stays on the print and the fingers stay behind.
Results are cached per hand-set pose and prop placement, so a held prop costs ~0.3-1 s once, then nothing.
```python
human.AUTO_GRASP = True            # default; False = the old hand-set angles only (for comparison)
rep = human.hand_check(P)          # per frame: rep['hits'] = hand skin triangles crossing what the hands hold (want 0)
grasp.grasp(P, 'l', bag_handle, 'hook')   # anything else in a hand (styles: phone show pinch wrap cup hook fist flat)
```
Measured 11 Dec (pax_f, com_m, kid_7, insp_b, insp_f x phone, shown card, paper ticket, scanner, whistle): 30-270
crossing triangles before, 0 after on 24 of 25 pairs; kid_7 + whistle still has 21 (no child blows one). Cards and
tickets ('show', 'pinch') retry once if anything still crosses: the thumb opens while the card is placed and then
closes onto the print from rest (fixes the thumb base on wide slips, left or right hand, and on a card held low;
Reel 22). 4 people x 2 hands x 3 card/slip sizes x both grips: 47 of 48 clean (insp_f, left, 75 mm slip, pinch: 9).
Hidden meshes (hide_render or hide_viewport) are left out of the fit and of hand_check; a prop with nothing visible is
skipped (stale matrices), so unhide it before the hold call. props.upgrade_scanner hides the plain box for the render
only, so the pro scanner gets the fit. Shown card spot moved (SHOW x -0.006, y 0.080) so the thumb root clears the card; the
'pinch' grip is now held like 'show', 12 mm lower; finger spread SHOW_SPREAD 4/-6/-15/-24 (Mads via Reel 20).
Card and phone corners: bevel profile 0.5 (the default concave profile made notched, stacked-looking edges). Grip styles follow the GRASP taxonomy (Feix et al. 2016): medium wrap = scanner, palmar hold = shown card or
ticket, hook = bag handle, small wrap = whistle.

`bend=` leans the whole upper body from the lower spine (since 10 Dec; before, only the lowest spine bone turned).
Several copies of one cast member are fine (names get .001; handled).

## Joints stay in human range (limits.py, 11 Dec 2026)
Mads (11 Dec, Reel 20): "the wrist looks broken ... make a rule for a maximum bend for all joints, it has to look
human". Every joint is measured against the bind pose (= anatomical neutral) as swing (bend) + twist (roll):
- **Wrist** (limits.WRIST, deg): flexion 65, extension 55, towards the thumb 18, towards the little finger 28,
  roll 45 (the wrist skin can't twist further; there is no twist bone). A little inside the medical maximum
  (80 / 70 / 20 / 30), so nothing reads as strained.
- **Fingers** (FINGER / THUMB): base joint -20..90, middle -5..110, tip -10..85; thumb base cone 100.
  `_curl()` clamps to these, and `grasp.grasp()` ends with `limits.clamp_fingers()`, so a fit never over-bends.
- **Body** (CONE: max swing / twist): elbow 150/60, shoulder 130/80, collar 30/30, neck 40/45, head 45/50, each
  spine bone 25-30/20, knee 150/25, hip 125/45, ankle 50/30. `look()` clamps pitch -60..70 and yaw +-80.

**Automatic wrist fix.** Every arm target (`_arm_to`, `hold_phone`, so every hold / tap / wave / scanner / ear
action) runs `limits.fix_wrist()`: if the wrist would bend past its range it searches, like a person would, for the
nearest pose that doesn't: elbow dropped or raised round the shoulder-wrist line, forearm rolled (pronation /
supination, up to 60), hand brought in up to 14 cm and, where the action says a turn doesn't change the shot, the hand
and prop turned about that axis (`free=`: a shown card spins in its own plane so the print still faces the viewer; the
phone at the ear turns on the cheek but never leaves it). Whatever is still past the limit is clamped (hand and prop
turn back). Deterministic (same input, same pose, no frame memory); ~0.3 s per hold, up to ~5 s on badly placed
targets. `phone_ear` now turns the phone in the hand on the way up (top to the fingertips), so the hand comes from
below with the elbow down in front, as people hold a phone to the ear.
```python
import limits
limits.AUTO = True                 # default; False = old behaviour (for comparison)
rep = limits.check(P)              # per frame, after posing: rep['over'] = joints past their range (want 0),
                                   # rep['joints'] = {bone: 'flex .. radial .. twist ..'}
human._arm_to(P, 'r', wrist, r3, elbow, free=(axis, centre, max_deg[, max_pull_cm]))   # own arm targets
```
Measured 11 Dec: hold_card held out had the wrist 120+ deg past range (Reel 20's "broken wrist"), phone_ear and
wave_card 100+; now every test pose (5 people x phone / card at 4 aims / slip / scanner / read_scanner / ear /
whistle / wave, walk + run cycles, sit, look) reports 0, and hand_check is unchanged (24 of 25 clean). Own poses
that set bones directly (not via `_arm_to`) are not fixed automatically: run `limits.check(P)` on them.
Before/after: /mnt/project-files/humans/2026-12-11-joint-limits/.

## Living fingers (11 Dec 2026)
Mads (11 Dec, Reel 24): the fingers should move in the actual videos, not stay frozen. Every hand-set finger angle
(`_curl`: relax, phone / card / scanner grips, fist, thumb joints) now gets a small, slow, never-repeating motion at
the frame's time (`P['t']`, set by `pose()` and `sit()`, so call those first each frame, as before):
- a shared hand wave plus a smaller per-finger wave (0.13 / 0.31 / 0.57 Hz, phases fixed per figure + finger, so a
  re-render gives the same motion); ring and little finger move together, as in a real hand. Amplitude 5 / 6 / 4
  deg per joint (thumb 70 %).
- a small re-grip every 5-9 s: the fingers open ~8 deg and settle back over 0.7 s.
- holds still get the grip fit after it: fingers that touch the prop close back onto it, the others keep moving.
```python
human.ALIVE = 1.0      # default; 0 = frozen hand-set shapes (old behaviour), 0.5 = calmer
```
Cost: the grip fit can no longer reuse last frame's result for a moving hand: ~1.5-2 s per frame per holding hand on
the cloud CPU (renders on the PC take far longer per frame anyway). Test (insp_b scanner + pax_f free hand, 6 s):
hand_check 0 and limits.check 0 on every frame. kid_7 + whistle crosses a little more (21 -> 45): keep it out of
close-ups as before.
Last resort for thin props (card, slip, phone; 12 Dec 2026, from the Danish long video): when the living thumb still
crosses after the thumb backoff and the settle, the grip is fitted again with the thumb's living motion half, then
fully, taken out (the rest of the hand keeps moving). pax_f's card as her hand turns to the reader: 8 crossings on
4 frames -> 0, half was enough. `grasp.grasp(..., report=True)['still_thumb']` says how much was taken out.

## Tighter grip on the phone and the scanner (11 Dec 2026)
Mads (11 Dec): "the grip is loose, not only on the scanner".
- **Scanner**: now held like a rugged handheld terminal, the way inspectors hold one. `human.SCANNER_HOLD = 'phone'`
  is the default. The scanner sits across the palm like a big phone, its far long edge at the last finger joint, and
  the fingers wrap round that edge. The thumb lies along the near side, off the screen. The grip style is the new
  'terminal'. Before this the fingers lay flat under the scanner, or curled in the air beside it.
  `SCANNER_HOLD = 'remote'` gives back the old hold. `hold_scanner` and `read_scanner` still aim the scan window and
  the screen as before.
- **Phone**: the thumb now lies along the near long edge (PHONE_T swing -20, flat -20; before it was -80 / -40,
  hovering over the screen). It closes from rest until it touches, with a retry from an open thumb.
  On big men's hands it can still end on the screen's near margin.
- **Wrapped props** (style 'wrap') are lowered onto the palm before the fingers close (snug), and every fit ends
  by closing fingers that still float, until they touch (tighten). If a closed finger would cross the prop, the
  fit falls back to the previous pose.

Checks on 5 people x phone, shown card, slip, scanner and whistle: hand_check 0 and limits.check 0 everywhere,
except kid_7 + whistle as before. Stills: /mnt/project-files/humans/2026-12-11-tighter-grip/.

## The thumb wraps round the phone and the scanner (11 Dec 2026)
Mads (11 Dec): "the thumb has to wrap around the device tho, otherwise nothing is really held".
- `hold_phone`, `phone_ear`, `hold_scanner` and `read_scanner` now end with `_wrap_thumb`. The thumb turns over
  the near long edge, and its last segment touches the front face 3-14 mm in from the edge, lying flat on it. The
  phone and the scanner are clamped between the fingers on the far edge and the thumb on the near one.
- On the scanner, the thumb presses the rounded top edge and the strip just inside it (9-20 mm in, or up to 12 mm
  down the side). The solver knows the scanner narrows towards its bottom and that every one of its edges is
  rounded.
- On women's hands the thumb runs up along the edge. On big men's hands it lies across the screen's near part,
  the way a man rests his thumb on a phone. That is wanted: it touches and holds, and it no longer stands up.
- Solver: `grasp.thumb_at(..., wrap=dict(...))` (5 thumb turns, exact skin model, rounded-box test). Thumb turns stay
  under limits.py's range (95 / 72 / 86 deg). The real-mesh check must give 0 crossings, otherwise the fitted thumb
  is kept. Kid hands can't reach over the 3 cm scanner and keep the fitted thumb.
- Speed: about 3-9 s once per hold, then cached per shot. The start is the hand-set thumb without living motion, so
  every frame of a shot reuses the answer, and s/frame is unchanged after the first frame.
- Switches: `human.THUMB_WRAP = False` gives the old thumb. `human.WRAP` holds the touch strip and the turn limits.
- `thumb_at` taps and swipes still start from the resting thumb, which is now the wrapped one.
  Since 26 Dec 2026 the pad only counts in front of the glass: before, it could end on the back of the phone with `err` 0.
  Read `err`: above about 2 mm the thumb does not reach that place with this grip; hold the phone lower in the hand instead.
- Also fixed in limits.fix_wrist: the IK alone could twist the upper arm 1-2 deg past its cone (insp_b with a
  raised scanner). The arm search now runs when the shoulder is out of range too, and ends with a fine local nudge,
  so the arm doesn't jump between frames.

Checks on 5 people x phone, shown card, slip, scanner and whistle: hand_check 0 and limits.check 0 everywhere,
except kid_7 + whistle as before. Thumb gap is 0.9-1.2 mm on the phone and 1.9-2.7 mm on the scanner (it was 3.5-6 mm).
jl_meas poses on 5 people: 0 over. A 24-frame run with living fingers (phone + scanner): 0 crossings, 0 joint flags.
Stills: /mnt/project-files/humans/2026-12-11-thumb-wrap/.

## Ankles on steps, thumbs on placed slips (11 Dec 2026, from Reel 22's dry run)
- **Ankle on a kerb or bus step**: `pose(..., ground=)` plants the foot flat while the IK knee bends, so the ankle
  could bend past CONE['foot'] (pax_f 53/50 kerb to bus; kids too). `limits.clamp_ankle` now runs after every
  stepping pose (up to 3 passes). At the ankle's limit the foot rolls about its ball, like a heel lifting, so the
  toes never dig into the step. Test walk kerb 15 cm + bus floor 42 cm: pax_f / insp_b / kid_5 went from 12-18
  flagged frames to 0 ankle flags. A kid's thigh twist on the kerb (2 frames, kid_5) was there before and is left.
- **Thumb on a placed thin prop** (styles with retry: pinch, show, phone): the living fingers could turn the thumb's
  base into a slip on a later frame, and a placed prop gets no retry. pax_f had 9 hits on frames 15 and 22. The fit
  now ends with `_thumb_backoff`: if the real skin still crosses, the thumb takes the smallest step (2-16 deg) that
  clears it: its base turned out of the palm plane or to the side, or its two outer joints uncurled. It costs
  nothing when there is no crossing. This also covers a card whose spot in the hand came from an earlier frame
  (Reel 22: a resting card crossed thumb_02 only when frames were posed in one order).

## Lap hands start in range (11 Dec 2026, from Reel 26)
`sit(hands='lap')` used to put the palm down with no forearm roll. That started 84-107 deg past the wrist range
(twist 110-130), so fix_wrist searched about 1-5 s per hand on every seated frame. Now `_lap_hand` starts the
forearm pronated 55 deg (`_arm_to(..., roll=)`, which fix_wrist builds on) and tilts the palm to follow the thigh
(LAP_ROLL / LAP_Y / LAP_Z). On old_f, pax_f, pax_m2, kid_5, kid_10, insp_b, com_f and teen_m it starts at 0 over, so
there is no search: about 0.03 s per seated figure instead of 1-1.5 s. It looks the same in a side-by-side still.
A steering-wheel grip is not a kit call: `hands_on` is for a bag or a small dog. Reel 26 has its own driver grip
(fingers along the forearm line, palm to the hub, lowerarm roll 30 deg, elbow pole low and out).

## A held prop sits in the same spot whatever the frame order (11 Dec 2026, from Reel 22)
A prop settles into the hand once (`grasp.place`, up to 12 mm), on the first frame it is held. With living fingers
that first frame's finger motion decided where it sat, so a resting card in Reel 22 crossed thumb_02 on one frame
(stop3 37.33 s) only when posing started at frame 965, not at 967 or near 36.8 s. Two changes:
- `_curl` / `_turn` also keep a still twin of every hand-set bone (the grip without living motion, `P['still']`).
  On the frame a prop is first held, `_fit` settles it on that still grip, then fits the living fingers. Test
  (pax_f, card resting then tap then walk, every 5th frame from 965 / 967 / 1104): the card now sits at the same
  spot to 0.01 mm in all three orders (it was up to 4 mm apart before), 0 hits in all three (8 before, from 965).
- For thin props (show, pinch, phone, terminal) the fit ends every frame with a real-skin check: if anything still
  crosses after the cache, the finger clamp and `_thumb_backoff`, every digit settles on it there and then.

## The wrist fix runs on a probe rig (11 Dec 2026, from the Danish long video)
`limits.fix_wrist` tries 50-200 arm poses per fix, and every try used to end in a full `view_layer.update()`: the
whole set re-evaluated, with this figure's skin and garments deformed again, just to read three arm bones. In a
2,700-object set that was 10-37 s per frame. Now each figure gets a probe: a bare armature object that shares the
figure's armature data, with its own hand and elbow targets and the same arm constraints, in a scene of its own
(`afk_ik_probe`, never rendered). fix_wrist copies the figure's pose onto the probe, runs the whole search and clamp
there, then gives the real rig the result (hand + elbow targets, forearm roll) and updates the real scene once.
Same answer to 0.1 mm on every test frame. fix_wrist time: 24.6 s -> 1.1 s (8 frames, 2 figures), 71 s -> 6 s
(4 frames, 2,700 extra objects + 3 more figures). `limits.PROBE = False` gives the old way.

## The wrist answer moves smoothly from frame to frame (11 Dec 2026, from Reel 22's motion check)
The old fix_wrist search (5-degree pattern steps, a coarse look round only when the wrist was > 10 deg over, L1
costs with flat faces) could land on a different, equally good elbow / roll / spin answer on the next frame, so a held
card jumped: seated pax_f lifting her card had 46-52 mm one-frame steps among ~11 mm neighbours; a card leaving a
reader jumped 215 mm. Now (`limits.SMOOTH`, default on):
- One start, worked out from the pose: the forearm rolls by as much of the wrist's twist as the elbow allows (60),
  and the hold's free spin takes the rest (a card turned in its own plane). Then Nelder-Mead to 0.05 deg on a cost
  with quadratic terms (one clear nearest pose). The shoulder is weighed in (WU) instead of a separate pass.
- Where the asked hand is turned nearly half round (wrist twist within WRAP = 30 deg of 180), rolling either way is
  about as good and the winner flips at 180: both answers are blended (equal shares at 180), so the arm swings over
  in a few frames instead of popping. Such a pose asks more than a wrist can do; better to change the hold.
- No history: the same pose in gives the same answer in any frame order.
Results: seated lifts (aim 90 / 45) smooth; joint table, holds on 5 people, frame order, lap hands unchanged (0).
A fix takes 0.07-0.25 s on the probe (0.02-0.11 s before). `limits.SMOOTH = False` gives the old search.

## A hand at a contact never reaches in (11 Dec 2026, from the launch showcase)
fix_wrist may bring the hand in towards the shoulder (up to PULL_MAX 14 cm) to spare the wrist. For a hand that is
placed on something that is wrong, and it gave a second, nearly-as-good answer: seated pax_f with her palm on a
desk (`hand_on`) hopped every frame between (pole -77, pull 2 cm) and (pole -51, pull 9.7 cm) as she breathed,
and the pull pushed the arm into the desk. Now `hand_on` passes `free=(normal, palm point, 20 deg x k, no pull
once placed)`: the palm may turn up to HAND_ON_SPIN = 20 deg about the surface normal, round the palm point, but
never comes in. `tap_card` does the same on the reader (no pull at the touch). Test (her desk, recline -0.07 to
0.05): one answer, moving smoothly (pole -0.2 to -4.6), 0 over. Holds, joint table, frame order unchanged.

## A palm on a surface lies really flat (11 Dec 2026, from the launch showcase desk)
- The hand bone's own z is ~40 deg off the palm plane, so hand_on laid the palm thumb-side down: thumb tip ~5 cm
  into the desk, little-finger side lifted, even where the wrist was in range. `HAND_ON_PALM` (default on):
  hand_on lays the palm frame (wrist / index knuckle / little knuckle plane, `_palm_off`) flat, with the palm skin
  `PALM_SKIN` x knuckle length out of it (measured on pax_f, pax_m, kid_5), and `_flat_fingers` (rest-hand forward
  kinematics, cached per figure) solves each finger's first joint so it rests on the surface and turns the thumb so
  its tip rests there too, tucked in, clear of the index finger.
- Seated, hand low and close, fingers asked to point inwards: the forearm can't roll that far, and the clamp used to
  roll the palm over. The palm may now turn about the surface normal freely up to `HAND_ON_SPIN` (20) and, at a
  growing cost (`limits.SPIN_SOFT_COST`, free[4] = soft limit), up to `HAND_ON_SPIN_MAX` (80): the fingers point a
  little off the asked way but the palm stays flat.
- Showcase desk spots (x 0.505 / 0.565, five finger directions) on pax_f, pax_m, old_f, kid_10: 0 skin vertices
  under the desk (was up to ~600), joints over 0; kid_10 at the far-in, inward spot 58 verts at 4 mm. lean_out's
  door-frame hand: 1 cm into the frame at most (was 4.4 cm). Moving palm: elbow <= 11 mm per frame.

## Both hands on an object turn on its sides instead of sinking in (11 Dec 2026, from Reel 24)
- hands_on (bag on the lap, the dog being lifted) passes the same free turn as hand_on: each palm may turn in the
  object's side plane round its contact (soft 20, max 80 deg) and never comes in towards the shoulder. With PR 36's
  search the forearms hit their 60 deg roll stop as the dog landed on his lap and the wrist clamp turned both hands
  2 cm into it (461 hand-check hits); now 0, joints over 0 (Reel 24's own check, 13.9-14.4 s).

## One-hand phone hold: the hand holds its lower corner (11 Dec 2026, from the Danish long video)
- `phone_grip(P, 'corner')` before hold_phone: the phone turns `PHONE_CORNER['turn']` (50) degrees in the palm, top
  towards the fingers, and slides 3.5 cm (x hand size) along its top. The hand holds its lower corner, the thumb
  rests on the lower screen and the forearm comes up from below, instead of in from the side. Use it for shots from
  her own eyes and edge-on views (with 'read' the phone seemed to float behind a thumb lying across the glass, and an
  edge-on forearm read as a thin noodle). 'read' stays the default. hold_phone keeps the screen square to the eyes.
- pax_f, pax_m at lift 0 / 0.6 / 1: hand_check 0, joints over 0. Stills: /mnt/project-files/humans/2026-12-11-phone-corner/.

## Living eyes, standing weight and breath (12 Dec 2026, from a study of 48 animation tutorials)
Mads asked for ~50 tutorials on making animated people look, move and act human. 48 transcripts were read (body
mechanics, posing, hands, face and eyes, acting, mocap realism); source list and method:
/mnt/project-files/yt-skills-3-humans/ (SOURCES.md), digests in OneDrive Afgiftsklage/Research/yt-skills-3-humans/digests/.
Tags like [lgqQ 06:25] are the first 4 characters of the video id + the minute.

**Eyes move and blink (face.py).** The top giveaway of CG people is a dead face and dead eyes (7 of 48 videos,
e.g. [qeZD 12:38]); our MPFB rig had no face bones, so nobody ever blinked or moved their eyes. build() now adds
eye_l/eye_r (at each eyeball's fitted centre) and lid_l/lid_r (upper lid, same pivot) under 'head', with falloff
weights on the upper-lid skin and the upper lashes; turning a lid bone slides the lid down over the eyeball.
`human.FACE = False` before build() gives the old figures.
- Every pose()/sit() frame runs `face.life(P, t)`: a blink every ~3-4 s (2.4-4.8 s, seeded per person; 1 in 7 is a
  half blink), close 2 frames, hold 1.5, open 3.5 [lgqQ 06:25]; a 1-2 frame dart of 1-3.5 deg every 0.7-2.6 s.
- In the shot, aim the eyes at a REAL point: `face.life(P, t, look_at=world_point)` (before or after the holds: since
  12 Dec 2026 it runs no view-layer update, so it can't disturb a grip fit; before, Reel 24's scanner fingers crossed
  on the first frame of a run when it came after `hold_scanner`). The eyes then
  hold the target while the head moves [lDGC 22:21] and converge on a phone (both eyes aim at the screen)
  [lDGC 03:29]. `reading=True` blinks less (4.5-8 s) and steps the darts along a line. The upper lid follows a
  downward look (35 %), lifts a little on an upward one.
- Eyes lead, head follows: switch look_at first, start the head (look()) 2-4 frames later and ease it.
- Blink on a head turn over ~25 deg and as a beat before acting: `blinks=(t_start, ...)` [eIgI 03:15, 3Mik 05:17].
- `face.eyes(P, yaw, pitch, blink)` sets them by hand (degrees). Eye range: yaw 30, up 18, down 28.

**Standing people shift their weight (human.IDLE, pose(idle=)).** A held figure is never frozen (8 videos), and
the core idle is a slow weight shift with the weight over one foot (10 videos). When standing (walk_k 0, with or
without ground=), pose() puts the legs on planted feet (a two-bone solve that adds no thigh twist; with ground= the
steps' floor heights stay) and, every 5-11 s (seeded), moves the pelvis 4.5 cm over the support
foot in ~1.4 s; the support hip rises 4 deg, the chest counter-rolls about half that and the head comes back near
level [vihI 31:20, CDqp 02:12, tSyG 17:35]. Both knees keep a soft bend (hip within 98.5 % of leg length) [MzJZ 05:13].
Each person has an asymmetric stance: feet turned out 4-13 deg by different amounts, one foot up to 4.5 cm forward,
2.5 cm narrower than MakeHuman's wide A-pose stance [p8Bi 21:50]. It fades out smoothly over walk_k 0..1 (no pop
when walking starts or stops, 12 Dec 2026). `human.IDLE = 0` or `pose(..., idle=0)` gives the old still stance; idle=0.5 halves it.
Hands on IK targets move with the body (a held phone follows the chest, which is right [JnkA 02:03]); hand_on /
tap_card targets are set after pose() each frame, so they still land on the world point.

**Breath is uneven and travels.** The in-breath takes 42 % of a cycle and the out-breath 58 %, depth varies a little
from breath to breath, and the clavicles rise with the chest at 40 % [P05q 03:38, 06:45]. Amplitude stays "felt, not
seen" [P05q 05:39].

**Rules for shots (no code; the video threads apply them):**
1. Thought before action: breath, look off, sink 1-2 cm, a short still pause, then act [7lNk 06:09, Z1xc 05:18].
2. Never move the whole body at once: core first, then upper arm +1 frame, forearm +2, hand +3 [MzJZ 33:41, i0i3 04:07].
3. Ease every move (no linear tweens); overshoot at most 5-10 %, settle over 2-4 frames; after a tap or a card show,
   relax only 30-60 % back and hold 2 frames [qQKL 04:17].
4. A grip starts on the frame of contact, not before [qeZD 05:13]; IK reaches ramp in over ~1 s [UL2E 06:41].
5. One tension level per beat: tense = straighter elbows, raised shoulders, spread fingers; calm = soft curls,
   dropped wrist [m0SU 02:06, oBwb 03:07]. Shock is tension plus a tiny twitch, not stillness [eanv 05:50].
6. Stress without a face (Navarro): hand to the neck, palms down the thighs, arms crossed as a self-hug, hands and
   feet pull back 2-5 cm when the inspector arrives [4jwU 02:04-12:07].
7. 3-4 storytelling poses per shot, sizes small, small, big; one idea per 3-5 s beat [-IRH 06:19, p8Bi 05:41].
8. Background people: never the same clip at the same phase (offset >= 0.5 s, speed +-5-10 %), no twins near each
   other, react differently (some look up, some ignore) [hqIa 04:16, ok9f 15:38].
9. Faces stay small, or the eyes must have a target; shoot people at 35-50 mm, never 18-24 mm [qeZD 08:29].

## Arms: the shoulder follows a high hand (12 Dec 2026, from a study of 50 arm tutorials)
After the eyes round, Mads asked for the next 50 videos on arms only: reaches, holds, elbows, shoulders and gestures.
Source list and method: /mnt/project-files/yt-skills-4-arms/ (SOURCES.md, RULES.md is our summary). Digests are in
OneDrive Afgiftsklage/Research/yt-skills-4-arms/.

**The clavicle follows the hand (human.SHOULDER).** In a real arm the shoulder blade and collarbone take part of
any reach above shoulder height. Our IK only bent the shoulder joint, so a phone at the ear or a whistle at the
mouth left the shoulder flat, with a kink at the top of the arm. Every IK hold (`_arm_to` -> `_limit_wrist`: phone,
card, scanner, ear, whistle, hand_on, tap_card) now turns the clavicle on top of the frame's FK and breath pose,
before the wrist check:
- up: 35 % of the arm's elevation above 70 deg (0 = hanging, 90 = level), at most 20 deg;
- forward: 25 % of the reach's angle past 60 deg from straight out to the side (90 = straight ahead, more = across
  the body), at most 12 deg, faded in between 30 and 80 deg elevation.
Typical values: phone to the ear up 19-20 deg / forward 3-12; whistle up 14-17 / forward 11-12; a card shown or a
phone read at chest height forward 3-5, no lift. Swinging and hanging (FK) arms are unchanged. limits.check stays 0
on 6 cast x 6 holds. `human.SHOULDER = None` turns it off; `P['shoulder'][side]` = (up, forward) degrees this frame.

**Rules for shots (no code; the video threads apply them):**
1. FK for swings and hanging arms, IK only for a hand that is planted on something (a pole, a reader, a desk). The
   IK hold starts on the frame of contact.
2. Overlap down the chain: the forearm moves about 2 frames after the upper arm, the hand about 4, the fingers after
   that. On a stop the hand settles last, and the wrist trails a swing.
3. A pick-up starts with the palm tilted about 40 deg towards the object; the grip closes as the hand arrives. After
   putting something down, the hand stays about 1 s before it moves away.
4. Weight shows in the arm: a straight arm and a dropped shoulder read heavy (a bag); a light thing (card, phone) is
   carried with a bent elbow, close to the body.
5. Hand shape: the knuckles make a diagonal line (index least curled, little finger most), fingers in groups (not
   evenly spread), the thumb rests against the side of the index finger. No flat "spatula" hands, and never both
   hands in the same shape at the same time (twinning). relax() already does the ladder and the thumb.
6. A gesture starts a few frames before the word it goes with, never on or after it.
7. Arm positions read as feelings: arms crossed = closed or stressed, a hand to the neck = stress, palms up = open
   or explaining, hands on hips = authority (an inspector, not a passenger).
8. Two arms in a move never mirror each other in time: offset one by 2-4 frames.
9. Standing idle: the breath moves the chest first and the hands about 5 frames later (keep IDLE on; don't freeze
   held hands).

## Hands: groups, a soft thumb and a wrist break (12 Dec 2026, from a study of 50 hand tutorials)
The last of the three study rounds (Mads: "aight now one last run, on hands"): 53 of 54 videos read (hand animation,
grips, hand poses, gestures, finger mocap / rigs). Source list and our summary: /mnt/project-files/yt-skills-5-hands/
(SOURCES.md, RULES.md); digests in OneDrive Afgiftsklage/Research/yt-skills-5-hands/.

**The free hand (relax(), human.RELAX).** The old resting hand had evenly spread fingers that curled mostly in the two
end joints (a claw), the thumb pressed flat along the index and a wrist bent back ~23 deg by the stand pose. Now:
- a soft curl ladder, index 12/18/9 -> little finger 21/27/13 deg (knuckle / middle / end joint): the curl starts
  at the knuckle and the end joint bends about half the middle one (the old 26 deg end joints read as a claw);
- fingers in groups ("1-2-1"): middle and ring together, index and little finger a little apart (RELAX['spread'],
  in-palm turns towards the middle finger); the fingers converge as they curl;
- the thumb hangs just in front of the index with a small web, tip soft (RELAX['thumb']). Its nail already faces
  sideways in the rest pose, so it never lies flat with the fingernails (the classic fake-hand mistake);
- a hanging (FK) wrist breaks a little more: +6 deg flexion and +4 deg towards the little finger on top of the
  stand / walk pose, so the hand sits a step below the forearm (pose() and sit(hands='still'); IK holds keep their
  own wrist). More than ~10 deg tucks the fingers out of sight and tears the wrist skin at the cuff;
- the two hands never twin: each figure + side has its own curl (+-10 %) and thumb (+-4 deg).
Held hands are unchanged (grasp.py still fits them); lap hands and hands_on use the new shape. Checks on 12 Dec: 16 cast
standing / walking + a phone hold limits 0 hand 0; 6 cast x 6 holds unchanged; 8 cast seated (lap + still) limits 0;
Reel 24 lap + check shots LIMITS 0 / HAND_CHECK 0; finger motion at most 1.7 deg per frame (same as before).

**Tension.** `relax(P, side, tense=0..1)`, or `P['tense'] = 0.6` for a figure, or `human.TENSE` for everyone: a tense
hand opens and fans (fingers straighter and apart, thumb out, wrist straight). Use it for a stressed passenger at
the check; a calm hand is the default. Change it slowly (over ~0.5 s), never in one frame.

**Shapes for free hands: `hand_shape(P, side, name)`**, after pose(): 'relaxed', 'tense', 'fist' (closed with no gaps,
little finger deepest, thumb across the middle phalanges, FIST_FREE_T; held fists (whistle) still use fist() + grasp), 'point' (index out and slightly bent, the rest in a soft fist, thumb tucked onto the side of the curled middle finger: POINT, POINT_T; 18 Dec, Reel 22: the old thumb stood up like a thumbs-up), 'open' (palm-up explaining
hand: nearly straight, a soft fan, thumb out). The arm is yours (FK or `_arm_to`).

**Re-grips follow one another.** In the living-finger re-grip the index moves first and the little finger ~2.5
frames later (human.STAGGER), and the left hand's re-grips sit half a period after the right's (>= 2.5 s apart).

**Rules for shots (no code; the video threads apply them):**
1. A hand is never fully still and never perfectly symmetric with the other one. Keep ALIVE on.
2. Contact on the finger pads, not the nails or fingertips; a card is held in a key grip (thumb pad on the face,
   side of the index behind), a phone in a power grip, a slip pinched pad to pad.
3. When a prop moves in the hand, the hand re-grips: open a little, shift, close (about 6-10 frames), fingers
   staggered 1-2 frames.
4. A fist closes in 4-8 frames, little finger first in, thumb last over the top.
5. Palm up = open, offering, explaining; palm down = calming or ordering (an inspector); never point a finger at
   a person (point at the slip, the reader, the screen); a steeple (fingertips together) = confident.
6. Hands in pockets or on hips read as relaxed or authority; a hand to the face or neck reads as doubt or stress
   (we found no source on hand-to-neck: use it sparingly, and only when the beat is stress).
7. Turn the hand about 3/4 to the camera: a hand seen edge-on or flat palm-on reads as a paddle.
8. Close-ups of hands get the same check as everything else: no finger through a prop (hand_check 0), joints in
   range (limits.check 0), and no finger jump over ~15 deg in one frame on a held pose (motion check).
9. Tension changes with the story: calm hands in the set-up, a tense or fiddling hand at the stake beat, relaxed
   again after the answer.

## Gestures from Mixamo + the three-angle check sheet (18 Dec 2026)
Mads (18 Dec): hands, standing and waving still miss small details. Gestures posed by code (wave_card, the plain
stance) read stiff; Mixamo (Adobe, free, royalty-free for commercial videos, raw files may not be redistributed)
has real motion-capture gestures. Only the converted direction data goes into git (`motions/mx_*.json`), never an FBX.
- **Get a clip:** Mads's Adobe login in Chrome, mixamo.com, X Bot, Download: FBX Binary, 30 fps, no keyframe reduction.
  `~/bpyenv/bin/python -I mixamo.py <clip.fbx> motions/mx_<name>.json [start_s end_s] [loop=1]` stores per frame the
  segment directions (same format as the CMU walk), each palm's facing and each finger's curl.
- **Play it:** `human.clip(P, loc, face, t, 'mx_wave', k=1.0, t0=start)` (instead of pose(); actions after it as
  usual). k blends from the plain stance (ease it over ~0.4 s); a one-shot clip holds its last frame; `arms='r'` takes
  only that arm from the clip. The feet stay planted on the stance's own spots (our legs bend to follow the actor's
  hips), the body never rises above the stance, wrists are pulled back inside limits.py's range.
- **Used vs hanging arm:** an arm the clip raises takes the actor's arm, palm and fingers; an arm that just hangs keeps
  half our relaxed hang, our palm-to-thigh and our relaxed hand (the X Bot's idle hand is splayed and turned out).
- **Palm turn:** `P['palm_turn'] = {'r': deg}` (or `"palm_turn"` in the clip's json) turns the clip's palm about the
  forearm. mx_wave carries r 20: the raw clip turned the hand too far outward (Mads: "much better").
- **Clips so far** (all 0 frames over joint range on pax_f, feet still):
  | clip | from Mixamo | length | verdict |
  |---|---|---|---|
  | mx_wave | Waving (loop) | 0.57 s loop | good, palm turn r 20 |
  | mx_wave_b | Waving Gesture | 1.5 s one-shot | good wave, hand up by the shoulder; use for the train-door wave |
  | mx_shrug | Shrugging | 2.0 s | good |
  | mx_idle_shift | Weight Shift Idle | 16.7 s loop | natural, a waiting passenger |
  | mx_idle_breath | Breathing Idle | 10 s loop | natural, calmer than idle_shift |
  | mx_talk | Talking (finding something funny) | 6 s | expressive; ends elbows out, hands on hips (laughing): cut before ~4.5 s |
  | mx_point | Aj Pointing Gesture | 1.9 s | NOT usable whole: a big crouch, knees wide. Use `clip_arm` (arm only) or pick a calmer point |
- **One arm on any pose:** `human.clip_arm(P, t, 'mx_wave_b', 'r', k, t0, upright=, lift=, out=)` after pose(),
  lean_out(), sit() or a walk. It takes the actor's arm, palm and fingers relative to the actor's chest and solves
  them on our IK arm (wrist fix + shoulder follow as usual). `upright` 0..1 keeps the clip's world-up direction
  when our body leans (0 = the arm tilts down with a forward lean); `lift` (deg) raises the arm, `out` (deg) swings it
  out to its own side. Both only act while the clip's arm is up, so the hang before and after stays put.
  Train-door wave (test/lean_wave.py): lean_out side 'l' + clip_arm mx_wave_b 'r', upright 0.6, lift 25, out 20:
  hand at head height, clear of her face (without them the hand stayed at chest height in front of her).
- **Check sheet (sheet.py):** `sheet.render(P, pose_fn, times, out)` renders front, 3/4 and side at key frames into
  one PNG and reports frames over joint range and planted-foot slide (mm/s). Look at it before any move goes to Mads:
  numbers can't see a stiff stance or a robotic wave. `test/clip_sheet.py` (MOVE=stand | old_wave | mx_<clip>,
  PALM=, FRAMES=1 for a 24 fps clip) is the ready-made run.

## Eyes, cloth and hair under the pro look (22 Dec 2026)
`look.py` skips every figure material, so what MPFB ships is what renders. `human.pro_materials(P)` runs at the end of
`build()` and repairs three defaults (`human.PRO = False` or `AFK_HUMAN_PRO=0` gives the old materials for an A/B):
- **Eyes were black in every Cycles render.** The eyeball sits inside a clear refractive shell, and with refractive
  caustics off (look.enable) no light reaches the iris or the white. The shell is now Transparent plus a sharp glossy
  highlight (Fresnel, IOR 1.376), so the eye is lit by every lamp whatever the render settings. Never fix black eyes by
  turning refractive caustics on: it adds fireflies on all glass and makes the eyes depend on a render setting.
- **One iris colour per cast member** (`human.EYES`: grey, blue, green, hazel, brown, dark; all 16 shipped the same
  bright blue) and an off-white sclera (`human.SCLERA`). Add a line to `EYES` when the cast grows.
- **Cloth**: roughness 0.85 for wool and knit, 0.8 for other cloth, a little sheen (0.15 / 0.08; more looks frosted
  under a cabin light), shoes untouched. A normal-map image wired into a Bump node's Height (the fisherman sweater's
  black speckle, pax_f and kid_10) goes through a Normal Map node.
- **Hair**: roughness 0.5, anisotropy 0.7 and a strand bump from the hair texture. This does not cure the helmet shape.
A Reel that swaps a figure's material after build (Klag selv's own eye shader) is not affected.
Checked on all 16 people in both styles; face sheet: `/mnt/project-files/blender-review-2026-12-22/stills/kit-fixes/`.
Shot rules that go with it: a face that must be read gets its own light (no light follows a figure by itself), and a
close-up uses 35-50 mm from about eye height, not a wide lens from above.

## Checks before the PC, a face light and the lens rule (22 Dec 2026)
The process review of Reels 19-21 found that 61 % of their PC hours were re-renders, mostly for faults a pose-only pass or
one cheap cloud still would have shown. `checks.py` measures four of them (bpy + numpy only, so it also runs on the PC):
- **Finger steadiness**: `st = checks.Steady(fps=30)`; after posing each frame `st.add(P, frame)`; `st.report()`.
  It follows the five finger tips in the frame of what the hand holds (or of the hand bone for a free hand) and counts
  every one-frame move over 5 mm (`JUMP_MM`). Living fingers reach about 3.6 mm; Reel 20's flipping ring finger did 57.
  Run it over every frame of every shot in the settings that will render (same `human.ALIVE`), with `limits.check`
  and `hand_check`. `hits` must be 0. A prop counts as held only while some part of it shows in the render: once a
  slip is put away (`hide_render` on it and its children, or scaled to nothing) the hand is a free hand again, and the
  frame where the prop appears or goes is not compared. (Before 22 Dec 2026 a hidden prop still counted, which gave
  Reel 22 about 1,090 false hits on a walking hand.) A shot no longer needs to pop `P['held']` itself.
- **Floating hand**: `checks.rest_gap(P, side, [table])` or `(P, side, 'lap')` gives the gap in mm between the hand's
  skin and what it should lie on. Over 5 mm (`GAP_MM`) reads as hovering in a close-up. `hand_check` only finds a hand
  that goes through a prop, never one that hangs above it.
- **Black eyes**: `checks.eye_material(P)` needs no render: False means the eyes will go black (a refractive eye
  shell with refractive caustics off). `checks.eye_lum(P, cam, 'still.jpg')` measures a rendered still: it finds the
  pixels that show the white of the eye by ray, compares them with the cheek and takes the skin tone out. Lit eyes read
  0.20-0.58, the black-eye fault 0.03-0.18; `ok` is False under 0.19 (`EYE_MIN`). The margin is thin for dark skin
  under top light, so read a value under 0.25 as "look at this still". Eyes that face away, are hidden or are under
  about 6 px wide are reported as not seen, not as a pass.
- **Lens rule**: `checks.face_lens(P, cam)` fails when the head is taller than 12 % of the picture and the lens is
  under 35 mm or looks down on the eye line by more than 15 degrees (rule 9 above, now a number). A figure whose head
  is turned more than about 110 degrees from the lens (`facing` under -0.34: an over-the-shoulder foreground figure)
  shows no face to distort, so it passes and the result says `away`. A profile is still judged.

`human.face_light(P, cam, k=1.0)`, called every frame after the figure and the camera are posed, gives a figure two
small lamps of its own: a soft key 35 degrees off the lens axis and 20 degrees above the eye line, on the side the face
is turned to, and a weak eye light beside the lens. Both light only that figure (light linking to its collection), are
hidden from the camera and keep the same strength on the face at any camera distance. The default (5 W key, 2.2 W
eye) is a gentle lift that suits a lit bus cabin or a room; `k` scales it (a face in real shade wants 2-3, `k=0` is
off). In a test room that was already bright, 14 W and more washed the face flat, so raise it by eye, per shot.
Texts in textures have their own check: `pipeline3d/props/textfit.py` (see PROPS.md).
Test: `humans/test/checks_test.py` (`mode=steady | gap | eye`). Stills: `/mnt/project-files/blender-review-2026-12-22/stills/checks/`.

## One kept grip per hold (22 Dec 2026, opt-in)
The grip fit gives the same answer from a fresh start (Reel 23's phone grip: the same from five different frames and on
a repeat), but inside one run it carries history: where the prop settled on the first frame posed, what is cached,
the living finger drift. So a frame posed alone and the same frame in a full run can differ, a finger can tip between
two close answers from one frame to the next (Reel 20: 57 mm and back; Reel 23: thumb on the glass or under the phone),
and the cloud and the PC only agree when they pose the same frames in the same order. Reel 20 (`cardgrip.json`) and
Reel 23 (`povgrip.json`) each fixed that by fitting once and keeping the answer in a file. `human.kept_grip` is that
for any hold:

    human.GRIP_FILE = os.path.join(HERE, 'grips.json')        # once, in shots.py. Commit the file.
    with human.kept_grip(P, 'r', 'phone'): human.hold_phone(P, lift, reach)

- The first time, the hold is fitted with still fingers and the finger rotations, and where the prop sits in the hand,
  are written to the file under `<figure> <side> <tag>` (it prints `GRIP kept ...`). After that the hold only poses
  the arm and the kept fingers are put on: no fit runs, nothing can flip, and that hand has no living finger drift.
- Use it where the prop does not move in the hand (a card, a slip, a phone that is simply held). A tap or a swipe is
  solved per frame, outside the `with`. A second hand shape for the same prop is a second tag; `human.kept(P, side,
  tag)` returns the rotations for a video that blends between two.
- Look at a still after the first fit: the kept grip is whatever that one fit gave. To fit again, delete the key.
- The runner prints `grips=<id>` in its SETTINGS line (`-` no file set, `0` nothing kept yet). Put the id in
  `LKIT_EXPECT` in the PC brief, so a PC that lacks the file stops before rendering instead of fitting its own grip.
- `hand_check` in the video's `check` run still tells you if a kept grip no longer fits (people library or prop changed).
- With `GRIP_FILE` unset the `with` changes nothing, so no video changes until it sets the line.

Test (`humans/test/grip_keep_test.py`, cloud CPU, a phone hold over 40 frames): live fit 0 finger hits, tips drift up to
2.2 mm, 306 s of posing; kept grip 0.0 mm, nothing through the phone, and a second run from a clean start with the
frames in reverse order gives the same fingers to 5e-7; 4 s of posing. Not tested: a card or a scanner, the PC.

## Skin inside the cuffs (22 Dec 2026, opt-in)
The library hides all skin that lies under a garment, so skin never pokes through cloth. It hides it right up to the
edge of every sleeve, and a cuff is wider than a wrist. A camera that looks along a raised forearm, which is the
card-in-hand shot every Reel now opens on, saw a black hole with a jagged skin edge between cuff and wrist.

`human.fill_openings(P)` shows the forearm skin within 7 cm of the visible wrist again (measured along the surface, on
both arms), pulls it 4 mm inwards so it keeps clear of the cloth, and leaves it hidden where a sleeve is tighter than
the arm. `build()` calls it when `human.CUFFS = True` (set it in the video's `shots.py`, so the cloud and the PC
agree) or `AFK_HUMAN_CUFFS=1`. It is off by default because the waiting videos were approved without it. It changes no
pose and no hand position. The runner's `SETTINGS` line prints `cuffs=`.

- Ten of the sixteen cast members wear long sleeves and get 195 to 296 skin points back; the six in short sleeves are
  untouched.
- `checks.cuff_poke(P)` counts shown skin points that have cloth beneath them in the current pose;
  `checks.cuff_poke(P, cam=camera)` returns `(all, seen)`, where `seen` are the ones the camera has a clear line to.
  The runner's `steady` mode runs it on every sixth frame and fails when three or more points of one figure are in
  view (forearm skin through a sleeve). Points out of view are a bent wrist pressing on the cuff's lining inside the
  sleeve; they are listed, not failed.
- Measured on Reel 20's `paid` and `sit` shots (138 frames, ten figures): no figure over the limit; one background
  figure had a single point in view in three frames. Render time on the card-in-hand still: 55.0 s without, 56.5 s with
  (cloud CPU, 540 x 960, 48 samples).
- Not done: collars and trouser hems (no hole was seen there), and no other video's shots have been checked.
- Test: `humans/test/cuff_test.py`. Stills: `/mnt/project-files/blender-review-2026-12-22/stills/cuffs/`.

23 Dec 2026: the root of the thumb is shown again too, and where a stiff suit cuff stands off the wrist (`insp_b`) the skin is pulled in
two or three times as far instead of staying hidden: the hole beside the thumb is gone on com_m, insp, insp_b, insp_f, old_f and pax_m.
Only videos with `human.CUFFS = True` change.

## People who move like people: act.py and friends (23 Dec 2026, opt-in)
Mads, 22 Dec 2026: "Make our humans act, walk, grab as naturally as possible ... grabbing cards, phones, sitting down,
dogs, etc." Whole recorded actions (CMU motion capture, free licence) on these same figures: walk, stop, turn, run,
stairs, board, sit down, stand up, wait, talk, card, ticket, phone, reader, handover, scan, dog. Nothing changes for a
video that does not import them. **Start with ACT.md**: one copy-paste line per movement and the old call it replaces.

## Skin inside the collar, clothes under clothes (23 Dec 2026, opt-in, from Reel 22)
- `human.fill_neck(P)` after `build()`: a camera that looks down into a collar sees neck and shoulders, not a black hole.
- `human.tuck_layers(P)` after `build()`: on walking people the shaft of a shoe came through the trouser leg (pale ovals above the heel) and the waistband through the sweater (dark marks above the hem). It hides what lies deep under the next garment and draws in the last 3 cm. `human.tuck_show(P, on)` switches it per shot.
- A figure that WALKS OR RUNS: `tuck_layers(P, waist=0.10, waist_pull=0.012)`. With the default 3 cm the sweater lifts off the hidden waistband and the background shows through the gap (Reel 25 running, Reel 22 and 23 walking, 23 Dec). `waist` keeps 10 cm of the trousers, hides only their lining and switches off the library's own cut, which left a notch at the hip. `layer_poke` does not see gaps: look at a crop of the hem.
- `checks.layer_poke(P, cam)` counts the points the camera sees (needs `tuck_layers`; 3 or more is a visible mark). Reel 22 raises it in its `check` mode.
- Test for every cast member: `humans/test/tuck_test.py`.
- Bus glass from the outside: one sheet shaded as solid glass bends the view, so a driver can show twice. Set the Principled input "Thin Wall" on `bus_glass` (Reel 22 `thin_glass()`). Set its Base Color to the square root of the old colour at the same time: a thin pane tints by the full colour, solid glass by the square root, so the kit's dark tint (0.02) turns almost black without it.

## Inspectors (generic Danish look, no logos)
Researched from photos of DSB, Metro and Movia staff (Dec 2026): Movia bus controllers wear black padded or softshell
jackets, black trousers, a light-blue shirt, a yellow ID card on the chest and a body camera with a yellow tag, carry a
handheld scanner, no cap. Metro stewards: light-blue shirt, black vest, no cap. DSB train staff: navy jacket,
light-blue shirt, navy tie, some in a navy peaked cap. We copy no logo, colour scheme detail or exact garment:
`insp_b` + `dress_inspector(P, 'bus')` for buses and the metro, `insp` + `dress_inspector(P, 'train')` for trains.
The ID card is a plain yellow card with a photo field and name lines; the body camera has a lens, a red light and a
plain yellow tag (no text). Use the case's real company in the story, never its logo on the figure.

## Test scene
`test/scene.py` (the template bus stop in the day photo): `figs=0` pawns, `figs=1` real, `figs=2` vinyl;
`insp=0` bus inspector, `insp=1` train inspector; shot s03 = 2 s walk clip, s04 = the inspector chest-up.
```
AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python -I test/scene.py -- still 50 64 1.0 3.0 figs=1 pworld=2
AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend ~/bpyenv/bin/python -I test/scene.py -- anim 30 16 s03 figs=1 pworld=2
```

## Still to do as Reels need it
- Swap each Reel's `figure()`/`pose_pawn` calls for `human.build`/`human.pose` (Reels poke into pawn parts, so it is
  a per-Reel change, not a global switch). Rule kept: hand/forearm/head vs phone overlap check on every phone frame.
- PC smoke test: s/frame with people vs pawns on the 3060 Ti (VRAM ~0.5 GB of textures for four people).
- Later option (Mads, Dec 2026): MetaHuman (free under USD 1M revenue, made in Unreal) if these aren't real enough.
