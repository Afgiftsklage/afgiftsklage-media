# Reel 24: Hunden på skødet (bus, Movia, 500 kr.)

A man takes the bus with his small dog in a dog bag on his lap. At the check the dog gets restless, he lifts it out,
and the inspector takes a photo: the dog on his lap, not in the bag. 500 kr. (the dog needed a child ticket).
He complained that the dog was only out during the check. The board: the bag counts for the whole trip, the check too.
38.53 s, 1080 x 1920, 30 fps (since 22 Dec 2026: new opening, voice as recorded). Gap Reel B3 (brief: project files `social/gap-reels-2026-12/PLAN.md`); the posting day is set after Mads approves the cut.

- **How the pipeline works:** [../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md). Read that first.
- **Status:** cloud cut 1 made 3 Dec 2026, never posted. 10 Dec 2026: rebuilt in Blender for the pro look (`blender/shots.py`, Mads: old cuts wait for their Blender rebuild). The PC renders it from [PC-BRIEF-pro.md](PC-BRIEF-pro.md) (composition `Reel24Plate`, sound `sound/mix.flac` with the calm music bed). Not posted, not scheduled. Mads reviews the cut first.
- **Pipeline:** real 3D (three.js) inside Remotion, rendered in the cloud (about 9 min). Bus, figures, dog and dog bag
  are Blender-built models from the asset kit (`pipeline3d/assets`; the dog and the bag were added for this Reel).
- **Test log:** opening changed 22 Dec 2026 (Mads, video review A1): from type 2 (the slip with "500 kr." in frame one, the pattern that lost 60-72 % in 3 s on Reels 16-19) to a moment opening: "Kontrollen kommer. Du tager hunden op af tasken. 500 kr. i kontrolafgift." over the bus at the check. Send line of the habit type.

## Checked facts (Ankenævnet for Bus, Tog og Metro, decision 26-0186, 2 Sep 2026)

- Movia, bus line 400S, 13 Mar 2026. The inspector boarded at Ishøj Station at 09:36:38; the fine was issued at 09:40:10.
- Kontrolafgift 500 kr., reason: no ticket shown for the dog. Upheld (Movia may keep the claim). The decision gives
  no vote count; the consumer members added a general remark on the size of dog fines (left out). So: "Du tabte",
  never "enstemmigt".
- His account: the dog travelled in a purpose-made bag (blanket, opening for the head) on his lap; he took it out
  during the check to calm it while he answered questions and found its ID.
- Movia's photo, taken by the inspector during the check: the dog sitting on his lap, not in a bag.
- The rule the board applied: small dogs ride free only in a bag, cage or carrier made for it for the whole journey;
  otherwise a child-rate ticket. It is the passenger's job to meet the conditions during the trip and at the check.
- The driver saying nothing at boarding did not help (drivers don't check tickets systematically): caption only.

Not in the Reel on purpose: his health and money, the dog's health, his home town, whose dog it was, the consumer
members' 375 kr. remark. The photo in the Reel is our own drawing, never the real one, and is labelled so twice
("Foto fra kontrollen (tegnet af os)" on the frozen frame, "Tegnet af os" on the drawing on the desk).
Style choices that differ from reality: bus, stop, inspector, scanner and slip are generic (no Movia colours, logo or
uniform); the inspector steps in at the middle door; the bag goes on the seat beside you when the dog comes out.

## Script (spoken by Isabella: the 3 Dec take as recorded, a new take of the hook on 22 Dec, the line-12 pickup at 1.04)

Since 22 Dec 2026 lines 1-2 below are replaced by one new take: "Kontrollen kommer. Du tager hunden op af tasken. Fem hundrede kroner i kontrolafgift." over the bus at the check (the dog comes out of its bag on "op"); then the rewind to line 3. The table keeps the old rows for the record.

| # | Line | Picture |
|---|---|---|
| 1 | 500 kr. i kontrolafgift. For en lille hund. | DARK desk: the slip (Movia, bus 400S, 500 kr.) under the dog bag; a small yip |
| 2 | Og den havde sin egen taske med. | Push in to the bag, its opening lights up. Rewind |
| 3 | Du stiger på bussen med hunden i tasken. | DAYLIGHT: you step on, the bag at your side, the dog's head out. Chip: Movia · linje 400S |
| 4 | Små hunde i taske kører gratis. | Inside: you on the seat, the bag on your lap. Chip: Lille hund i taske = gratis |
| 5 | Tasken ligger på dit skød. | Closer: the bag, the dog looks around |
| 6 | Så kommer kontrollen. | Behind you: the bus stops, the middle door opens, the inspector steps in. Chip: Ishøj St. kl. 09.36 |
| 7 | Hunden bliver urolig. Du tager den op. | The bag wriggles, the flap opens, the dog hops onto your lap, the bag goes on the seat |
| 8 | Kontrolløren tager et billede. | The scanner comes up; click, flash |
| 9 | Hunden sidder på dit skød. Ikke i tasken. | The inspector's view freezes into a print "Foto fra kontrollen (tegnet af os)", rings on the dog and the bag |
| 10 | Uden taske skal hunden have børnebillet. 500 kr. | The slip prints and lands; stamp MOVIA 500 kr. Chip: Hund uden taske = børnebillet |
| 11 | Du klager: Den var kun ude under kontrollen. | DARK desk: the complaint letter and our drawing. Chip: Klagerens forklaring · sag 26-0186 |
| 12 | Ankenævnet for bus, tog og metro (new take of this line 10 Dec 2026; the first take said "Klagenævnet"): Tasken gælder hele turen. Også under kontrollen. | Chip: Ankenævnet ... afgør klager, når selskabet har sagt nej. A route bar: Påstigning, Kontrol, Afstigning |
| 13 | Du tabte. | Stamp TABT on the slip. Chip: Afgørelse 26-0186 · 2. september 2026 |
| 14 | Hunden bliver i tasken, til I står af. | DAYLIGHT: another stop, you step off with the dog still in its bag. Chip: I tasken, til I står af |
| 15 | Send den til en, der altid har hunden med i bussen. | The bus drives off. End card "Læs mere på afgiftsklage.dk" |

## Build it

```bash
cd reels/24-hunden
pip install numpy scipy faster-whisper          # once
(cd remotion && npm ci)                          # once
../../pipeline3d/assets/install.sh remotion      # once: the kit models + kit.tsx, not kept in this folder

python3 tools/edit_vo.py                         # vo/vo_raw.mp3 + vo/heard_raw.json -> vo/vo.mp3, vo.wav, vo.json
python3 tools/timeline.py                        # -> remotion/src/timeline.json + voice.ts

cd remotion
./sheet.sh Reel24 out/sheet.jpg 0.3 2.7 5.8 8.5 10.2 11.9 12.8 14.1 15.3 17.5 20.5 23.5 28.5 30.6 32.4 34.8
CAM=-3.4,2.2,-1.7,-6.0,0.9,-0.5,55 ./sheet.sh Reel24 out/look.jpg 12.4   # a free camera on the set (x,y,z, look-at x,y,z, fov)
CONC=4 node render.mjs Reel24 out/Reel24.mp4     # about 9 min in the cloud container
cd ..

python3 tools/make_sound.py                      # -> out/voice.wav, out/bg.wav, out/mix.wav
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts   # must say OK
tools/finish.sh                                  # -> out/reel-24.mp4 at about -16 LUFS
```

## What is new against Reel 17

- **The dog and the dog bag** (kit `Dog`, `DogBag`): the dog's head moves all the time (`dogHead` in `story.tsx`),
  the bag wriggles, its flap opens, the dog hops out in an arc while the bag slides onto the seat.
- **A freeze into a print:** from the flash the picture holds still (`freezeT`), the camera cuts to the inspector's
  view under the white flash (`FREEZE`), and `PhotoFrame` in `overlay.tsx` turns it into a print with rings that
  are pinned to the dog and the bag through `project()`.
- **A free debug camera** for looking around a set while building: `CAM=...` on `stills.mjs` / `sheet.sh`.

## Sound

Voice: ElevenLabs, Isabella (`gIfqD5jrnhkFu8ENVbXC`), one take, 3 Dec 2026. Effects: ElevenLabs sound effects
(eleven_text_to_sound_v3, Creator plan): Reel 17's set (bus pulling away, doors, stamp, chime, street, inside a bus)
plus four made for this Reel on 3 Dec 2026: `dog` (whines and a yip), `shutter`, `printer`, `bagout` (zip and hop).
They are not in this repo (`sfx/` is ignored): copies are in the project files under
`social/gap-reels-2026-12/reel-24/sfx/` (Reel 17's also under `social/case-meter/sfx/`). Put them in `sfx/` before
`make_sound.py`; without them the script uses synthesised stand-ins.
