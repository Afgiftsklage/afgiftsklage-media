# Reel 23: Data slået fra

Gap Reel (Instagram, Facebook, YouTube; slot not set). About 37.9 s, 1080x1920, 30 fps.

**Case:** Ankenævnet for Bus, Tog og Metro, afgørelse 25-0350 (17 Dec 2025, upheld). Metro, 750 kr.
On 22 Aug 2025 a passenger travelled from Havneholmen to Nordhavn with two colleagues. The battery was low. He swiped
check-in in the Rejsekort app while the colleagues watched, then turned off mobile data and GPS "for at spare på
strømmen". Without data and location the app could not follow the trip and checked him out automatically, with no
notification. At the check after Østerport the app showed no check-in. The board pointed to the app terms: location
data must be on for the whole trip. He lost.

The "For a better experience" pop-up was the phone's own system dialog (Metro's statement), so the voice says
"Telefonen skriver", not "appen".

**Opening type 1** (everyday moment, the amount on screen in frame one). **Send line: habit type**
("Send den til den, der altid kører på 2 procent strøm.").

## How it is built

Built from Reel 17's code (`reels/17-*`, PR 12) and the asset kit (`pipeline3d/assets`, metro platform, train, car).
Read `reels/16-fem-billetter/METHOD.md` first: the method is the same.

1. `tools/lines.py` holds the 15 lines (shown and spoken text).
2. Voice: ElevenLabs Isabella (gIfqD5jrnhkFu8ENVbXC), eleven_v4, one take 3 Dec 2026 -> `vo/vo_raw.mp3`; lines 1 and 11 re-voiced in one take on 22 Dec 2026 (Mads yes: new opening, "Ankenævnet") -> `vo/take2_raw.mp3` + `vo/words_take2.json`, spliced by edit_vo.py.
   The ElevenLabs word alignment of the take is in `vo/words_el.json`. `tools/words.py` (faster-whisper) was run as the
   check that every line was read as written (`vo/heard_raw.json`).
3. `python3 tools/edit_vo.py` cuts the take at the silences, sets the pause after each line by hand (0.45 s after
   "Uden besked." and "Du taber.", the two beats that must land) and speeds it up 5 %. Writes `vo/vo.mp3`, `vo/vo.wav`, `vo/vo.json`.
4. `python3 tools/timeline.py` turns the voice into shots and cues (`remotion/src/timeline.json`, `voice.ts`).
   Every time in picture and sound comes from here.
5. Picture: `cd remotion && ../../../pipeline3d/assets/install.sh remotion` (kit models), then
   `CONC=4 node render.mjs Reel23 out/Reel23.mp4` (cloud, about 5-10 min). Check frames with `./sheet.sh Reel23 out/x.jpg <secs>`.
6. Sound: `python3 tools/make_sound.py` (needs `sfx/`, see below), then
   `python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts` (must say OK),
   then `tools/finish.sh` -> `out/reel-23.mp4` at about -16 LUFS.

## Pro look: Blender rebuild (10 Dec 2026, for the PC queue)

Cut 1 above was made before the newer video methods, so Mads put it in the PC queue for a Blender Cycles rebuild
(after Reels 20-22). Same voice, script and timings. The PC follows `PC-BRIEF.md` (self-contained).
- `remotion/bake.mjs` (with `src/bake.ts`) draws cut 1's screens, slip, letter, terms, stamp and station sign to
  `blender/tex/*.png`: `NODE_PATH=$(npm root -g) node bake.mjs`.
- `blender/shots.py`: the 15 shots on the long-video kit (`pipeline3d/longform`), Mads's hand, the metro station with
  glass screen doors and the white closed carriage (from Reel 19 v5). Cloud: `~/bpyenv/bin/python shots.py -- <mode>`
  after `pipeline3d/setup-cloud.sh`; PC: `blender -b --python shots.py -- <mode>`.
- `blender/make_plate.py` -> `remotion/public/plate.mp4`; composition `Reel23Plate` = plate + the same overlay.
- Sound: `sound/mix.flac` (voice + effects, from make_sound.py after the boarding cue moved) + the calm music bed from
  `pipeline3d/cutroom/jobs/reel-23.json`, laid under it by `tools/add_music.py` (runs check-mix).

## Sound

`sfx/` is not in the repo. The ElevenLabs sound effects (metro_station, metro_doors, metro_leave, metro_inside; made
3 Dec 2026) and the stamp and chime are in the project folder `social/gap-reels-2026-12/reel-23/sfx/` and
`social/case-meter/sfx/`. Without them `make_sound.py` uses synthesised stand-ins.
THE moment ("Så den checker dig ud. Uden besked.") is told by what you do not hear: the ride drops away and no
notification sound comes.

## Shots

hook (phone in the dark, Mobildata flicks off, 750 kr.) -> para (green "Checket ind", rewind) -> crew (platform, you and
two colleagues) -> batt -> swipe (the colleagues lean in) -> off (Mobildata, then Placering) -> popup (the phone's dialog)
-> lost (doors close, the route line stops while the train goes on) -> out (inside the car: green turns into the empty
check-in screen) -> check (inspector, the slip) -> klage (letter to the board) -> terms (the line marked) -> lose (TABT) ->
tip (toggles on) -> send (they board, end card "Læs mere på afgiftsklage.dk").

Generic phone screens, train and inspector: no Metro livery, no real app screens, no uniform, no logos.
