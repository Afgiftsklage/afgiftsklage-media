> **Done 22 Dec 2026.** The full build follows this plan; what renders is in `blender/shots.py` and [PC-BRIEF.md](PC-BRIEF.md). Kept for the reasons behind the choices.

# Reel 25: Blender pro-look rebuild plan (10 Dec 2026)

Mads, 10 Dec 2026: every video made before the recent video changes waits for its Blender pro-look version in the PC
queue, and the current cut is not booked. Cut 1 (three.js, 3 Dec) stays as the story reference only.

**What stays:** the approved script with the new line 12 (Mads 8 Dec) and line 9 re-voiced with the board's real name (10 Dec), the voice cut `vo/vo.mp3` (35.1 s, timeline in
`remotion/src/timeline.json`), every checked fact and every word on the props (README), and the captions, chips, split
labels and end card as Remotion overlays on top of the plate.

**What changes:** the picture is rendered in Blender on the PC, and the cameras, music and sound follow the pipeline
as it stands on media repo main:
- Pro look `look=1` and Megascans pavement `mega=1` (pipeline3d/blender/LOOK.md); long-video kit `lkit.py` for the
  train platform with real rail doors, the card reader, the desk, the dark stage and Mads's hand (hand.py).
- Camera presets `cam.py` (pipeline3d/blender/CAMERA.md): one move per shot, no cut inside one place, at most one
  whip, transitions made by the camera. `cam.check(CAMS)` must pass before any render.
- Cutroom (pipeline3d/cutroom) for the edit, room tones, effects and a calm music bed (always, Mads 10 Dec). Every cut
  stays plain in Cutroom; transitions come from the camera.
- New end card for Reels 18-27 ("Flere rigtige sager om kontrolafgifter · @afgiftsklage") and the corner tag
  "Afgiftsklage · historie 25" from 3.0 s.
- Checks: frame-to-frame diff, clip check (hands and figures through solids), the Whisper speech check on the final,
  0.5 s handles on every shot.

## Camera timeline (fewer moves, places joined by camera transitions)

Cut 1 had 16 shots. In the rebuild they become 9 camera segments. A new segment only starts where the place or the time
changes.

| # | Time | Place | Lines | Camera (one move) | Out to the next place |
|---|---|---|---|---|---|
| 1 | 0.0-1.7 | dark desk | 1 "850 kr." | `push` slowly on the phone with the reminder | `through_in` the phone screen |
| 2 | 1.7-4.0 | dark stage | 2 "Fordi du troede ... ja." | `through_out`, then `hold` on her and the conductor; overlay bubble "Ja?" | `blur_in` |
| 3 | 4.0-5.9 | dark desk | 3 "Kontrolløren skrev noget andet." | `blur_out`, `push` on the handheld: NOTAT kl. 16:44 | the rewind is the Reel's ONE `whip` (back in time) |
| 4 | 5.9-16.7 | platform, day | 4-8, her version | `follow` her on a spring: she steps in, remembers, jumps out by the reader, waves; the conductor whistles further down the train (rack focus at "fløjter"); she runs and jumps on at the conductor's door | `through_in` the handheld screen |
| 5 | 16.7-17.4 | in the doorway | (end of 8) | `through_out` the handheld: IKKE CHECKET IND kl. 16:37, `hold` | `through_in` the handheld screen |
| 6 | 17.4-20.5 | dark desk | 9 the complaint | `through_out` the phone screen, `pull` back to her letter | `blur_in` |
| 7 | 20.5-23.2 | platform, split | 10 the note | `blur_out`; two plates of the same second from the same camera, `hold`: her version above, the note below | `blur_in` |
| 8 | 23.2-28.5 | dark stage | 11-13 | `blur_out`, then `handover` from the clock (16.37 to 16.44) to the scale at "Dit ord"; the scale tips at "vandt" | `into_light` the glow on the note's pan |
| 9 | 28.7-35.1 | platform, day | 14-15 | `light_out` the reader's ring, `hold`: she stays out, the train leaves, she checks in (green), the next train comes in; end card | |

Open choice for Mads when the build starts (from the "One picture, brought back" rule): put a small frame of each half
of the split on the two pans of the scale, so the split screen comes back at the verdict and the tip.

## Sound and music
A calm bed under the whole Reel (source per the current Cutroom rule). It goes almost quiet in the beat before the scale
tips and resolves on "Hørte du ikke et ja? Så tag næste tog." Room tones per place (desk, platform with distant birds,
inside the doorway). Effects from the shared `sfx.py`: the whistle, the doors, steps, the handheld's buzz, the clock
ticking from 37 to 44, the two weights and the tip, the train leaving and arriving. Voice in front (check-mix passes).

## When it is built
The Blender `shots.py` and the PC brief are written when Reel 25 comes near its turn in the PC queue (the Reels go in
slot order, one at a time), so they use the newest kit, presets and rules at that moment. Before the full render:
a still test of the key frames and a short look test for Mads, as with the Reels before it.

## The PC brief must cover /mnt/project-files/pc-queue/BRIEF-CHECKLIST.md (10 Dec version)
Pro look + OPTIX (log: `look.device`, no `look.missing`), `mega=1`, cam presets + Cutroom, one move per place, hand.py
v2.1 with the per-frame hand vs phone overlap check (the hook and complaint shots have phones), dim display-glass
screens (the phone and the handheld), real glass in the train, end card + "historie 25" tag as Remotion overlays,
captions at most 2 lines and never on the paper's text, calm music bed, plate from a numbered image sequence at
`-framerate 30` (N/N frames), smoke test + `-- check` 0 errors, framediff/YDIF strips per shot, Whisper speech check,
resumable detached runs writing `Video\render-status\current.json`, outputs under `OneDrive\Afgiftsklage\Video\reel-25-pro\`
with version numbers, a worktree (never switch the main checkout's branch). Re-read the checklist when the brief is
written: it gets a new line whenever the method improves.

## Reference added 10 Dec 2026 (BRIEF-CHECKLIST "References (not hard rules)")
Instagram Reel DgH54vPB7ob (3D fusion reactor explainer), for two things only: one plain, surprising truth that people
repeat in the comments (here: "Dit ord mod notatet. I den her sag vandt notatet."), and realistic 3D with real-looking
materials and one unbroken camera trip (segment 4 on the platform is that trip). Its silent format does not apply.
Never share or engage with that post.

## Phone screens (BRIEF-CHECKLIST, Mads 10 Dec 2026, corrected the same day)
Whenever a phone screen is shown, its content is sharp and readable. A slight natural tilt is fine and looks better than
dead square; the phone must never tilt down or away so the screen is awkward to read. In Reel 25 that covers segment 1
(the reminder with 850 kr.), segment 6 (the phone beside her letter), the handheld (NOTAT kl. 16:44, IKKE CHECKET IND
kl. 16:37) and every `through_in` / `through_out` on a screen. Segment 1 pushes in on a phone turned towards the camera
with a small natural tilt, focus on the screen.

## Stills round 2 (Mads 10 Dec 2026: "the sky and environment can still be more detailed"; "the split brought back sounds like a good idea")
- Sky: a CC0 cloudy pure-sky photo (Poly Haven `kloofendal_48d_partly_cloudy_puresky`, no ground, no city). Ground, grass,
  track gravel, brick and roof tiles from Poly Haven scans; Haslev gets a brick station house, a street of brick houses
  behind the hedge, farms across the fields, a tactile strip, a bin, a timetable board and leafier trees (`build_town`).
  On the PC this needs a one-time download of about 45 MB: `python tools/fetch_assets_r25.py C:\Users\madso\afk-assets 4k`
  (ask Mads first, as with the first asset step).
- Round 3 (Mads 10 Dec 20:28): the note's half of the split is seen through the conductor's eyes (her hand with the
  handheld, NOTAT kl. 16:44, at the bottom of the frame; she stands in her door and leans out, 6 m down the train), so it is
  clear whose version it is. The conductor's door is now car 1's front door.
- Round 4 (Mads 10 Dec 21:04): both halves are POVs. Her half: her eyes, her hand holding the card up towards the
  conductor at her door down the train with the whistle. The note's half: the handheld is tilted up to the conductor's eye
  (`face_ph` turns the screen to the camera and re-runs the arm IK) and held at f/22, so "NOTAT 27-08-2025 kl. 16:44"
  reads while she stays readable in her door. Split labels sit at the top of each half (the hands are at the bottom).
- The conductor is a WOMAN (her complaint: "hun står i toget ... hun råbte"; the note itself is written as "jeg"). The
  human cast has only a male train inspector (`insp`), so ask "Make the Reel figures more human" for a female train
  inspector in the same generic navy uniform + cap before the PC turn. Her account also puts the conductor IN the open
  door when she whistles ("Alle døre er lukkede på nær hvor hun står"): use that in her half of the video.
- READY from the figures thread (10 Dec 21:44, commit fedcaf9 on claude/project-thread-3jfe8l = main d6a7e04, PR 20;
  re-copy /mnt/project-files/humans/humans.blend): cast `insp_f` (female conductor, navy suit, tie, hair tied back; cap via
  dress_inspector(P,'train')); lean_out(P, loc, face, t, k, frame_pt, frame_normal, side, yaw) with k 1 -> 0 to pull back
  in; add_card + wave_card(P, t, k, aim); tap_card(P, reader_pt, k) (shoulder distance < ~0.6 m); run with
  pose(..., gait='run', speed=3.3, dist=d, ground=f) where f lifts the stride over the sill onto the train floor;
  add_whistle + whistle(P, k); add_scanner + read_scanner(P, k); POV via hide_head(P) + camera at eye_world(P).
  Note: bend= now leans the whole upper body; a shown card uses Mads's grip by default. Only quick tests there, no Cycles:
  check every action in motion in our shots.
- Grip fit (media main PR 23, 36c66ea): take main before the PC turn; every hold call ends in grasp.grasp(). Add
  human.hand_check(P) per frame to `-- check` for both figures (BRIEF-CHECKLIST rule 11 Dec: hits must be 0).
- Craft (account skill video-craft, saved by Mads 11 Dec): load it before the full build and the cut. Every camera move
  gets one written meaning or the shot stays static; cut only for a new place, time or piece of info; J/L cuts on every
  narration join with the picture landing on the word; one music motif re-coloured per beat + a mute test on the bed;
  dip the sound at the stake (no riser); one soft signature sound for the case object (the handheld's NOTAT).
- Joint limits (Mads 11 Dec 08:52, PR 27 on main): pull main, read "Joints stay in human range" in
  pipeline3d/humans/HUMANS.md; limits.check(P) must report 'over' = 0 on every frame, beside hand_check. Finger animation
  comes later from "Make the Reel figures more human".
- Living fingers (Mads approved PR 28, main 1a3a7a5): pull main; call pose()/sit() first each frame (they set P['t']);
  human.ALIVE = 0 off / 0.5 calmer (consider 0.5 in the two POV halves, where the hands fill the frame). +1.5-2 s/frame
  grip fitting on cloud CPU. See "Living fingers" in HUMANS.md.
- Holds (PR 29 + 30, main e0fd433): scanners held across the palm (human.SCANNER_HOLD='phone' default), the thumb wraps
  over the near edge (human.THUMB_WRAP). Check in the conductor's POV that the thumb doesn't cover "NOTAT kl. 16:44"
  or "IKKE CHECKET IND kl. 16:37"; first frame of each shot is 3-9 s slower.
- HUMANS IN (17 Dec, Mads asked "What about the humans?"): shots.py now uses the real people from pipeline3d/humans
  (branch merged with media main 3568755): her = pax_f (yellow sweater), the conductor = insp_f + dress_inspector 'train',
  waiting travellers pax_m + old_f, her small figure on the scale = pax_f at 0.3 scale. Holds: hold_card / wave_card /
  tap_card (plain card), the handheld = human.add_scanner with our own screen plane (hand.scan / hand.note), whistle in
  the conductor's left fist. The scan beat is now over the conductor's shoulder (read_scanner), the passenger soft in
  front. The note half: her lean is pose(bend 0.48) + hand_on (left palm on the door post) + hold_card at rest (lean_out
  itself leaves the card hand free; 0.55 put spine_01 over its 30 deg). R25_HCHECK=1 logs hand_check + limits.check per
  posed figure: all 0/0 on the 9 still plates. R25_ALIVE=0 for cloud dry runs only. Still to do in the full build: the
  props swap (stander + upgrade_scanner), cam.py segments, the run + jump on, the lean animated 1 -> 0 on "gik ind".
- Review 22 Dec ("Improve the videos waiting to render", /mnt/project-files/video-review-2026-12-22/reel-25.md).
  DONE 22 Dec (Mads 04:17 CET "yes to all changes"): new first line "Toget fløjter. Du er ikke checket ind." before
  "850 kr." (one take vo/vo_line0.mp3, spliced; voice cut 38.0 s; every later line number +1). The first shot is now
  'open' = s_whistle with the 'openWhistle' cue (the whistle framing on the platform); the dark-desk hook is gone (s_hook
  is now s_desk, still used by note + complaint). In the cam.py build: one platform shot carries line 1, "850 kr." (card)
  and line 3's "sagde ja" (bubble over the conductor, rack focus to her), so the dark thought stage and one through-screen
  move leave the opening; someone is on the platform in frame one and the first 6 s visit two places, not four. Keep the
  NOTAT handheld insert for line 4. The whistle is the first sound (make_sound.py). Caption opener + YouTube title are in
  reel-25-post.txt. The 45 MB asset download (tools/fetch_assets_r25.py) is APPROVED (Mads 22 Dec 04:21 CET: "anything you recommend is a
  go"); it runs only at Reel 25's PC turn, through the PC queue thread. Still open for Mads: a new slot. KIT PINNED: media main 84ec324
  (PR 67; lit eyes, cloth sheen, glass lets light through), merged into this branch 22 Dec; smoke stills of all 9 plates:
  hand_check + limits 0/0 on 23 posed figures (stills/contact-sheet-kit84.jpg). Build on 84ec324, no newer main. For the build regardless: in the split, keep the note's handheld above the y 1520 safe line
  and make her bigger in the note half (she was ~150 px tall); replace wave_card with human.clip_arm('mx_wave_b', ...)
  (main 71b6803, test/lean_wave.py) in s_whistle and the her-POV half; overlay gets the "historie 25" tag and the new
  end-card line (no old badge); the PC brief gets the fast settings and a steady grip from the start (Reel 21's
  R21_STEADY=1 pattern).
- Plain card (Mads 17 Dec, decision "Fix site and Reels now"): the plastic Rejsekort closed 29 Jun 2026, so the card in her
  hand is a plain light card (no chip, no logo, no Rejsekort blue). The spoken line already says "Kortet". With the human
  figures, add_card(P) must use the same plain look.
- Machine props (Mads approved 10 Dec 22:06): media repo pipeline3d/props (PROPS.md; branch claude/project-thread-cu7c1u
  until PR 22 merges). Swap our build_reader box for the classic `stander` (check-in pole) on the Haslev platform and use
  props.tap(R) as the card point for human.tap_card; props.upgrade_scanner(P) after human.add_scanner for the conductor's
  handheld, keeping our own screens (hand.scan "IKKE CHECKET IND kl. 16:37", hand.note "NOTAT kl. 16:44"). No logos.
  Do this with the human figures before the PC turn, then rerun the checks.
- Leaning (Mads 10 Dec 21:04, for the video build): when the pawns become human figures, the note's half animates her
  leaning out of her door (hand on the door frame, upper body out, then back in on "gik ind"), not a figure standing.
- The scale (Mads preferred round 1's): her word as a speech bubble beside a small figure of her on the left pan, the note
  as the handheld on the right pan; it tips to the note on "vandt". (Round 2's framed split pictures were dropped.)
- Figures: before the PC turn, swap the pawns for the new human figures (pipeline3d/humans on branch
  claude/project-thread-3jfe8l, cast pax_f for her, insp + dress_inspector(P, 'train') for the conductor); ask the thread
  "Make the Reel figures more human" for the poses this Reel needs (card up and waving, card to reader, leaning out of a
  door and back in, jumping on, holding a handheld, whistle), then rerun the checks.
