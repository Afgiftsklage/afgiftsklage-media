# Reel 17: Sekundmåleren (bus, 5 x 1.000 kr.)

A seconds dial counts how late five passengers were with the check-in in the app: 41, 13, 8, 6 and 4 seconds after
the bus had left the stop. All five fines stood. Then the field: 63 of 216 decisions are about the same thing.
40.1 s, 1080 x 1920, 30 fps.

Three cuts on 1 Dec 2026, all from the same voice take. Mads on the first (33.4 s, voice 12 % faster, all daylight):
"too fast, closer to 45 seconds", and "mix in the dark and glow of the earlier Reels". On the second (45.5 s, voice
as recorded, pauses of 0.5 to 0.9 s): "perhaps 40 seconds, it felt a bit too dragging and it has to hold the
attention". This is the third: the voice 5 % faster than recorded, pauses of 0.2 to 0.5 s, every recorded line used.
Dark and daylight take turns: the stake (0 to 5.7 s) and the verdict with the 216 (25.9 to 34.3 s) are dark with
glow, the cases and the ending are daylight.

- **How the pipeline works:** [../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md). Read that first.
- **Status:** made 1 Dec 2026. Not posted, not scheduled. Mads reviews first.
- **Pipeline:** real 3D (three.js) inside Remotion, rendered in the cloud, about 14 min. The bus is the Blender-built
  model from the asset kit (`pipeline3d/assets`), painted a plain petrol colour.

## Checked facts (Ankenævnet for Bus, Tog og Metro, five decisions, all Movia, all 1.000 kr., all upheld)

| Seconds | Decision | Line | Bus left the stop | Check-in | Passenger's own explanation (shown as "Klagerens forklaring") |
|---|---|---|---|---|---|
| 41 | 25-0294 | 7A | 09:06:15 | 09:06:56 | He was on the phone with his mother and had to end the call first |
| 13 | 25-0331 | 202A | 12:45:00 | 12:45:13 | She said she had checked in before boarding and blamed the system's clock |
| 8 | 25-0352 | 600S | 13:38:23 | 13:38:31 | A 16-year-old, used to the physical card (the parent's complaint) |
| 6 | 26-0119 | 350S | 11:28:39 | 11:28:45 | Delay in the app, the network or the server |
| 4 | 25-0411 | 2A | 13:38:25 | 13:38:29 | He came running to a bus that was already at the stop |

- The dial shows one thing only: seconds from when the bus left the stop to the check-in, as the board counted them.
  No chance, no percent, no green zone, never 0.
- "63 af 216": 63 of the 216 decisions in the checked case list (decided 20 Aug 2025 to 2 Sep 2026) are about a
  late check-in in an app. 62 were upheld (2 of them with the complaint fee refunded), 1 was cancelled (25-0353,
  on procedure). On screen: "62 fastholdt", "1 annulleret", the period and "For sent check-in i app".
- Rule: Fælles landsdækkende rejseregler (1 Sep 2026) pkt. 2.4.3: the check-in in an app must be done before boarding.
- The last phone screen (08:14) is not a case.

Not in the Reel on purpose: names, home towns, which app each passenger used, the consumer members' 750 kr. statement.
Style choices that differ from reality: the first count (1 to 41) runs fast; only the 4-second case runs in real
time. Bus, stop, phone, app and slip are generic: no company's colours, logo or design. The five cases are shown in
daylight, because all five happened between 09:06 and 13:38 and their clock times are on screen. The dark shots are
not cases at a time of day: a desk with the slip (the stake, the verdict) and the crowd of 216. During the silent
count the picture closes in around the dial (a vignette, not a night).

## Script (spoken by Isabella, one take, 5 % faster than recorded, every line used)

| # | Time | Line | Picture |
|---|---|---|---|
| 1 | 0.0 | 41 sekunder for sent. | DARK. A slip (Movia, bus, 1.000 kr.) on the desk, the phone beside it: "Checket ind kl. 09:06:56". The dial glows on 41 |
| 2 | 1.8 | 1.000 kr. i kontrolafgift. | Stamp on the dial: Movia 1.000 kr. The light turns red |
| 3 | 4.0 | Hvor få sekunder skal der til? | The dial winds back to "?", rewind |
| 4 | 5.8 | Du stiger på bussen. | DAYLIGHT. The stop, your figure steps on |
| 5 | 7.1 | Bussen kører. | Doors close, the bus leaves, the dial starts |
| 6 | 8.2 | Først nu checker du ind i appen. | Inside the bus: the swipe. The dial stops at 41 |
| 7 | 10.4 | (41:) Han talte i telefon med sin mor. | Line 7A, 41, stamp |
| 8 | 13.3 | (13:) Hun mente, hun havde nået det. | Line 202A, the dial rolls to 13, stamp |
| 9 | 15.8 | (8:) En 16-årig. | Line 600S, 8, stamp |
| 10 | 17.8 | (6:) Appen var langsom. | Line 350S, 6, stamp |
| 11 | 20.1 | Han løb for at nå bussen. | Line 2A: he runs, jumps on, the bus leaves |
| 12 | 21.2 | (silence) ... 4. | THE moment: 1, 2, 3, 4 on the stopwatch in real time, the picture closes in, the swipe on "fire", stamp |
| 13 | 26.0 | 5 forklaringer. Ankenævnet lod alle 5 afgifter stå. | DARK. Five slips, five small glowing dials, stamp FASTHOLDT |
| 14 | 30.0 | 63 af 216 sager i Ankenævnet handler om det samme. | 216 figures, 63 light up; 62 turn red, 1 stays white |
| 15 | 34.4 | Check ind i appen, før du stiger på. | DAYLIGHT. The same stop: phone first, then on board |
| 16 | 36.7 | Send den til en, der først checker ind, når bussen kører. | The bus drives off. End card |

The numbers in brackets are spoken but not shown as captions: the dial shows them.

## Build it

```bash
cd reels/17-sekundmaaleren
pip install numpy scipy faster-whisper          # once
(cd remotion && npm ci)                          # once
../../pipeline3d/assets/install.sh remotion      # once: the kit bus (bus.glb + kit.tsx), not kept in this folder

python3 tools/edit_vo.py                         # vo/vo_raw.mp3 + vo/heard_raw.json -> vo/vo.mp3, vo.wav, vo.json
python3 tools/timeline.py                        # -> remotion/src/timeline.json + voice.ts

cd remotion
./sheet.sh Reel17 out/sheet.jpg 0.1 2.4 6.3 9.6 12.9 15.6 21.0 23.5 29.8 33.0 35.5 38.5
CONC=4 node render.mjs Reel17 out/Reel17.mp4     # about 14 min in the cloud container
cd ..

python3 tools/make_sound.py                      # -> out/voice.wav, out/bg.wav, out/mix.wav
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts   # must say OK
tools/finish.sh                                  # -> out/reel-17.mp4 at about -16 LUFS
```

`Reel17-clean` is the same film without captions, dial and chips.

## What is new against Reel 16

- **The voice edit can re-order and drop chunks** (`tools/edit_vo.py`: `ORDER`, per-chunk tempo and pause; the pace
  of the whole Reel is set there: 33 s, 45 s and 40 s came from the same take by changing `TEMPO` and the pause
  column), and one pause is computed: the word "fire" lands exactly 4.0 s after the bus leaves (`marks.T0` in `vo/vo.json`).
- **The dial** (`<Dial>` in `remotion/src/overlay.tsx`) is reusable: a number, a fraction of the ring, a size.
  `dialAt(t)` is the one function that decides what it shows.
- **Daylight street** with a stop (`Street`, `Daylight` in `parts.tsx`), a world that scrolls for the riding shots,
  and the inside of the same bus for the phone shots (`BusInside`).
- **Layout rule for portrait:** captions on top, the dial in the middle, the action in the lower half.
- **Dark and daylight in one Reel:** `SET` in `story.tsx` picks the set per shot, `Grade` in `overlay.tsx` the scrim.
  The dial takes `glow` (0 to 1): a halo in its own colour, strong on the dark sets, a hint in daylight.

## Sound

Voice: ElevenLabs, Isabella (`gIfqD5jrnhkFu8ENVbXC`), eleven_v4, one take, 1 Dec 2026.
Effects: eight ElevenLabs sound effects (model eleven_text_to_sound_v3, made 1 Dec 2026 on the Creator plan):
bus pulling away, doors closing, doors opening (not used), stopwatch ticking, stamp, check-in chime, street, inside
a bus. They are not in this repo (`**/sfx/` is ignored): copies are in the project files under
`social/case-meter/sfx/`. Put them in `sfx/` before `make_sound.py`; without them the script uses synthesised
stand-ins. Steps, ticks, booms and bells are synthesised in `tools/make_sound.py`.
