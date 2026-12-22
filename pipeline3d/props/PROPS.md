# Real-looking transit machines (props.py), Dec 2026

Mads, 10 Dec 2026, after the real human figures got a motion-capture walk: "Walk is a lot better now. Perhaps make the
machines more real too then? like the ticket machine and the ticket checker?" This folder is the shared set of
machines for every Blender Reel and long video, built to sit next to the MakeHuman people (`pipeline3d/humans`) in the
pro look (`look=1`, `pipeline3d/blender/LOOK.md`). **Status: test stills shown to Mads; no Reel uses them until he says yes.**

## What there is
| call | what | modelled on |
|---|---|---|
| `stander(loc, face, kind='in'\|'out'\|'both')` | free-standing check-in pole, ~1.35 m: dark blue-grey powder coat, a light strip down the front, the head tilted back, a small colour display, a printed `ind` / `ud` label, the big lit card ring under a lens, bolted foot plate | the blue check-in / check-out poles on Danish platforms (2011 on) |
| `stander(..., style='touch')` | the newer slim stand: graphite post, portrait touch screen, a white-lit card ring; one stand for in and out | the slimmer touch-screen stands that replaced the pairs (2025-26) |
| `pole_reader(loc, face, z=1.32, pole=True)` | the bus reader: grey shell, dark face, display at the top, card ring, speaker grille, two clamp collars on a yellow grab pole (`pole=False` = clamp only, for a bus model that has its own pole) | the readers on the grab pole behind a bus's front door |
| `wall_reader(loc, face, z=1.25)` | the same reader on a brushed-steel wall plate | readers on station and metro walls |
| `ticket_machine(loc, face)` | ~1.9 m cabinet: graphite body, brushed-steel front with seams, two chrome grab handles, a lit header with a ticket pictogram and "Billetter", a hooded touch screen, the card ring on a steel boss (left), a payment terminal with LCD, PIN pad, coloured keys, card slot and privacy shield (right), ticket slot, lit tray, side vents | the stainless ticket machines at Danish stations |
| `scanner()` / `upgrade_scanner(P)` | the inspector's rugged handheld: black shell, rubber bumpers, thicker scan head with a red window, 4.5" screen behind glass, keys, yellow side triggers, lanyard loop | the rugged Android handhelds inspectors carry |

Generic on purpose: no logos, no brand or operator names, no operator colour schemes on the machines. Screen and label
words are plain Danish ("Hold kortet her", "Check ind", "God rejse", "Køb billet", "Gyldig", "Ikke gyldig").

## Using it
```python
sys.path.insert(0, '<repo>/pipeline3d/props'); import props
R = props.stander((x, y, floor_z), face, 'in')          # face = the way the front looks (radians, 0 = +x, like human.pose)
props.state(R, 'idle' | 'in' | 'out' | 'error', k)      # every frame: screen image + ring flash (green / orange), k 0..1
human.tap_card(P, props.tap(R), k)                      # the card target's world point for the human figures
M = props.ticket_machine((x, y, floor_z), face)
props.screen(M, 'machine_home' | 'machine_pay' | '<path to a Reel PNG>')
props.ticket_out(M, u)                                  # a ticket slides out of the slot, u 0..1
human.add_scanner(P); props.upgrade_scanner(P)          # the detailed scanner rides on the figure's plain one
props.screen(P['props_scanner'], 'idle' | 'ok' | 'bad')
```
- Front faces +X before `face` turns the root; width along Y; the root empty stands on the floor. Metres.
- Every material is flagged `afk_pro`, so `look.py` leaves it alone (the look still sets the world, lights and finish).
- Screens are light behind black glass with fingerprints on the coat; labels are matte print; the card ring is lit with
  a small point light (no shadow, invisible in reflections) so a hand near it picks up the glow.
- A Reel's own screen: draw it like `bake_tex.py` does (in the cloud, Pillow) into the Reel's `tex/` and pass the full path.
- No Pillow at render time (the PC's Blender has none): `bake_tex.py` pre-draws `tex/*.png` (committed). Redraw:
  `python3 pipeline3d/props/bake_tex.py`.
- **Every text is measured (22 Dec 2026, `textfit.py`).** Reel 20's fine said KONTROLAFGIFT with the last letters off the
  slip, and that cost a night of re-rendering. Draw with `d = textfit.draw(im, name)` in place of `ImageDraw.Draw(im)`:
  each `d.text()` is measured against the image minus a 2 % margin (or `box=(x0, y0, x1, y1)`), `textfit.fit(text, F,
  size, max_w)` returns the largest font that fits, and `textfit.report()` at the end exits 1 on any overflow. For
  textures drawn elsewhere (a Reel's Remotion `tex.ts`): `python3 pipeline3d/props/textfit.py reels/<reel>/blender/tex/*.png
  --sheet sheet.jpg` flags anything cut off by an image edge (it fails Reel 20's old slip and passes the fixed one) and
  writes one sheet of all textures to look at. Run it on every Reel's `tex/` before any render.

## Materials (all procedural, own-made, nothing to download)
powder coat with orange peel and patchy wear, brushed steel (streaks along the face), chrome with smudges, ABS plastic
with fine grain and dirt in the corners (Cycles AO), rubber, clear lens (transmission), frosted lit disc, paper.

## Test stills
`test/scene.py` puts everything at the template bus stop in the day photo, with the real people (humans=1 needs
`HUMANS_CODE` = the folder with human.py from the figures branch and `AFK_HUMANS` = humans.blend):
```
AFK_ASSETS=/tmp/ph/dl AFK_HUMANS=/tmp/hum/humans.blend HUMANS_CODE=<humans folder> \
  ~/bpyenv/bin/python -I pipeline3d/props/test/scene.py -- still 60 64 0.5 1.5 2.5 3.5 4.5 5.5 6.5 7.5 pworld=2
```
Cloud: ~1-3 min per still at 60 % / 64 samples. Reference photos for the comparison sheets are kept privately in the
project folder (free-licence Flickr photos, not in this public repo).

## Rules kept
- Before a Reel adopts a prop: Mads approves the stills. Then each Reel's thread swaps its own boxes for these calls.
- Every hand that taps a card or holds the scanner gets the same overlap check as phones (hand, forearm vs body).
