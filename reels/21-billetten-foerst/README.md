# Reel 21: Billetten først (train, DSB, 950 kr.)

She left her Rejsekort on the desk at home, met a queue at the ticket machine, boarded to buy the ticket in the app, and the conductor came first. 750 kr. plus two 100 kr. reminder fees. 37.8 s, 1080 x 1920, 30 fps.

- **Status (10 Dec 2026):** script approved by Mads 3 Dec 2026. The 3 Dec cloud cut is NOT booked: Mads (10 Dec) sent every older cut back for a Blender pro-look rebuild in the PC queue. The rebuild is ready for the PC: [PC-BRIEF-pro.md](PC-BRIEF-pro.md) (blender/shots.py, Reel21Plate overlay, Cutroom mix in sound/). Voice take 2 (10 Dec) fixes line 11: take 1 said "Klagenævnet", the board is Ankenævnet for Bus, Tog og Metro. Slot Sun 20 Dec 2026 19:00 (IG + FB + YT), only after Mads's yes on the Blender cut.
- **Test log:** opening type 1 (everyday moment: the card on the desk; since 16 Dec "950 kr." only on its word at 2.8 s, not in frame one). Send line: habit type.
- **Pipeline:** the cloud pipeline from Reel 16 ([METHOD.md](../16-fem-billetter/METHOD.md)) with the asset kit (train, platform, person, phone). Sound synthesised in code on the shared cues.

## Checked facts (Ankenævnet for Bus, Tog og Metro, decision 25-0413, 26 Feb 2026, unanimous)

| Fact | Where it comes from | In the Reel |
|---|---|---|
| DSB, lyntog Aalborg St. -> Hobro St., Tue 22 Jul 2025 | Decision | Platform chip |
| Youth card not renewed for July; blue Rejsekort left on the desk at home | Her account | Wallet chip, desk shots |
| Queue at the ticket machine; boarded to buy in the DSB app | Her account, not disputed | Queue and app shots |
| Conductor came before the purchase: 750 kr. | Decision | Slip |
| DSB kept the fine (answers 6 Aug and 3 Sep 2025, 10-day payment deadline) | Decision | Reply papers |
| Reminder fees 100 kr. on 18 Sep and 2 Oct 2025 | Decision | RYKKER papers, total 750 -> 850 -> 950 |
| The board let all 950 kr. stand | Decision | Verdict, source chip |
| A mobile ticket must be bought before boarding, also when you meant to pay | The board's reasoning | Lines 12-13 |

Not in the Reel on purpose: her health, appointment, pension, school, home town, the conductor's tone, the ticket price (her estimate), the complaint fee, rule numbers.
Generic on purpose: the train, platform, machine and app (no DSB livery or real app screens).

## Script (Isabella, take 2 of 10 Dec 2026, edited by tools/edit_vo.py; times below are take 1's except line 11)

| # | Time | Line |
|---|---|---|
| 1 | 0.0 | Dit Rejsekort ligger på skrivebordet. Det ender med 950 kr. (new opening, Mads 16 Dec 2026) |
| 2 | 4.3 | Du skal med toget fra Aalborg til Hobro. |
| 3 | 6.3 | Men i pungen har du det forkerte kort. |
| 4 | 8.2 | Det rigtige ligger på skrivebordet. |
| 5 | 10.0 | Og der er kø ved automaten. |
| 6 | 11.5 | Så du stiger på og vil købe billetten i appen. |
| 7 | 14.0 | Konduktøren når frem først. |
| 8 | 15.6 | 750 kr. i kontrolafgift. |
| 9 | 18.4 | Du klager. DSB siger nej. |
| 10 | 20.3 | Du venter med at betale. Så kommer 2 rykkere på 100 kr. |
| 11 | 23.7 | Ankenævnet for Bus, Tog og Metro lod alle 950 kr. stå. |
| 12 | 28.6 | Billetten skal være købt, før du stiger på. Også når du vil betale. |
| 13 | 32.4 | Billetten først. Så toget. |
| 14 | 34.3 | Send den til den, der altid når toget i sidste sekund. |

## Build

```
python3 tools/edit_vo.py                 # vo/vo_raw.mp3 -> vo/vo.mp3/.wav/.json (pauses, tempo 1.09)
python3 tools/timeline.py                # vo.json -> remotion/src/timeline.json + voice.ts
(cd remotion && npm ci && ../../../pipeline3d/assets/install.sh . && CONC=4 node render.mjs Reel21 out/Reel21.mp4)
python3 tools/make_sound.py              # out/voice.wav, out/bg.wav, out/mix.wav
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts
tools/finish.sh                          # out/reel-21.mp4 at -16 LUFS
```
