# Reel 19: Plus én (metro, 750 kr.)

A couple on the metro. The day before, he checked them both in with "+1" in the app. The extra traveller resets at every check-out, so today only one is checked in, and she is fined. 36.6 s, 1080 x 1920, 30 fps.

- **Brief:** gap Reel M3 in `/mnt/project-files/social/gap-reels-2026-12/PLAN.md`. Slot Tue 15 Dec 2026 19:00, IG + FB + YouTube.
- **Test log:** opening type 2 (the slip with 750 kr. in frame one). Send line: habit type ("den, der altid checker ind for jer begge").
- **Status:** script approved by Mads 3 Dec 2026. Final cut sent for approval 3 Dec 2026. Not booked.
- **Pipeline:** the cloud 3D pipeline from Reel 16 (three.js inside Remotion), read `../16-fem-billetter/METHOD.md`. Kit models: Platform, Trainset (metro), RailCar interior, Person, Phone.

## Checked facts (Ankenævnet for Bus, Tog og Metro, decision 25-0323, 17 Dec 2025)

| Fact | Where it comes from | In the Reel |
|---|---|---|
| Company: Metro, fine 750 kr. to her | Decision | Slip "Metro · 28. juni 2025", 750 kr. |
| Saturday 28 June 2025, Enghave Brygge St. to Rådhuspladsen St. | Decision | Chip "Metroen lørdag 28. juni 2025", station name on the platform |
| Inspection about 10:25 between København H and Rådhuspladsen | Metro's statement | Chip "Billetkontrol kl. 10.25" |
| Her husband checked in on his phone in the Rejsekort app; only one traveller was checked in | Both parties agree | Lines 5, 8; the phone shows "1 voksen" |
| The day before (27 June, morning and late afternoon) they had checked in as two | Her complaint, confirmed by Metro's back-office log | Line 4, the log with yellow marks |
| The extra traveller is reset at check-out and must be chosen before every trip | Metro Service, accepted by the board | Line 6, the badge flies off at check-out |
| An extra traveller is shown with a red "+1" symbol; tapping it shows the choice | The board's majority | The red badge and the sheet "Ekstra rejsende" |
| Metro's log: yellow = the two-person trips, purple frame = the check-in at the control | Metro's statement | Yellow marks and a purple frame on the log |
| Majority (3): the missing "+1" should have made her check; fine stands | Decision | Line 11, verdict 3 against 2 |
| Minority (2): the fine was right at the control, but should have been dropped afterwards | Decision | "3 mod 2" only (in the caption) |
| Fine upheld | Decision | Line 12 "Hun tabte", stamp FASTHOLDT |

Not in the Reel on purpose: nationality (brief), their age, the complaint fee, names. The app, its layout and wording are made up (same made-up app as Reel 17); only the "+1" badge, the extra-traveller button and the reset come from the decision. The PLAN line "paid for two on the way in" was not accurate; the script tells the day-before version.

## Script (Isabella, one take, played 5 % faster with tightened pauses)

| # | Time | Line | Picture |
|---|---|---|---|
| 1 | 0.0 | 750 kr. i kontrolafgift. | The slip slams onto a dark desk |
| 2 | 2.8 | For et rødt +1, der manglede. | The phone: a dashed red ring where the badge should be; rewind |
| 3 | 5.0 | I er to, der skal med metroen. | The two hop onto the platform |
| 4 | 6.8 | I går checkede du jer begge ind. Med +1. | Warm flashback: sheet, Voksne 1, the red badge pops on, swipe |
| 5 | 9.8 | I dag swiper du bare. Appen husker det vel. | Over his shoulder, the train arrives |
| 6 | 12.4 | Men +1 nulstilles, hver gang du checker ud. | Flashback: check-out, the badge flies off |
| 7 | 15.4 | Så kommer kontrollen. | In the car, the inspector walks in |
| 8 | 16.5 | Appen viser kun én rejsende. | Close on the phone: "1 voksen" |
| 9 | 18.4 | 750 kr. til hende. | The slip lands on her |
| 10 | 20.6 | I klager. Metro bekræfter selv, at I var to i går. | The letter, then Metro's log with yellow marks |
| 11 | 23.7 | Men klagenævnet siger: Manglede det røde +1, skulle I have tjekket. | The phone on the desk, a marker ring round the missing badge |
| 12 | 27.7 | Det endte 3 mod 2. Hun tabte. | Five tokens (3 STÅ, 2 DROP), stamp FASTHOLDT |
| 13 | 30.3 | Kig efter +1, før du swiper. | Tap, the badge pops on in green glow, swipe |
| 14 | 32.6 | Send den til den, der altid checker ind for jer begge. | Both hop on the train, "+1" above her, doors close; end card |

## Build

```bash
cd reels/19-plus-en
bash ../../pipeline3d/assets/install.sh remotion   # kit models (git-ignored)
python3 tools/edit_vo.py      # vo/vo_raw.mp3 -> vo/vo.mp3 + vo/vo.json (the one take, cut and timed)
python3 tools/timeline.py     # vo.json -> remotion/src/timeline.json (shots + cues)
python3 tools/make_sound.py   # out/voice.wav, out/bg.wav, out/mix.wav
cd remotion && npm install && CONC=4 node render.mjs Reel19 out/Reel19.mp4 && cd ..
tools/finish.sh               # out/reel-19.mp4 at -16 LUFS
```

Review: `cd remotion && ./sheet.sh Reel19 out/x.jpg 0.3 3.3 7.6 ...` (frames side by side). `AppTest` is a 2D test of the phone screens.
