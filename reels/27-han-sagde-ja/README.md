# Reel 27: Han sagde ja (Metro, DSB Orange, 2 x 750 kr.)

Four travellers, cancelled airport trains, a DSB Orange ticket. They ask a Metro steward if "DSB-billetter" are valid,
he says yes, then the same man checks them on the train: two fines of 750 kr. Upheld 3-2. 35.5 s, 1080 x 1920, 30 fps.

- **Method:** the same as Reel 16: [../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md).
- **Status:** made 3 Dec 2026 for the gap plan (13 Dec-3 Jan). Script approved by Mads 3 Dec 2026. Cut waiting for
  Mads. Planned slot: Sun 3 Jan 2027 19:00 on IG, FB and YouTube (booked only after Mads approves the cut).
- **Log (A/B):** opening type 1 (an everyday moment, with the amount on screen in frame one). Send-line type: habit
  ("den, der altid køber Orange-billetter").
- **Pipeline:** real 3D (three.js) inside Remotion, the asset kit (`pipeline3d/assets`), rendered in the cloud.
  No Blender, no sound files.

## Checked facts (Ankenævnet for Bus, Tog og Metro, cases 25-0497 and 25-0500, one decision, 22 Apr 2026)

| Fact | Where it comes from | In the Reel |
|---|---|---|
| Company: Metroselskabet I/S v/Metro Service A/S | Decision | "metroen" |
| Sat 8 Nov 2025, four travellers at Københavns Lufthavn, no DSB trains to or from the airport that day | Decision | Chip "Københavns Lufthavn · lør. 8. nov. 2025", board "AFLYST" |
| Their ticket was one DSB Orange ticket for 4 people, airport to Odense, for the 15:27 train | Decision | The ticket on the phone ("4 personer", generic design) |
| At about 15:10 they asked a uniformed steward on the Metro platform if "DSB-billetter" were valid. He said yes | Decision (Metro does not dispute the yes) | Lines 1-2 and 5, the JA bubble |
| The same steward checked them on the train. Orange is not valid in the Metro | Decision | Lines 6, the red scanner, chip "Gælder ikke i metroen" |
| Two of the four got 750 kr. each | Decision | Line 7, two pins |
| Orange is a discounted ticket, valid only with DSB and GoCollective | Majority's reasoning | Footer "Gælder kun i tog", line 4 |
| Majority (3): the customer must clearly name the ticket type; they only said "DSB-billet" | Decision | Line 9, chip "3: afgiften står" |
| Minority (2): staff should see the ticket before they advise; Metro Service should cancel the fines | Decision | Chip "2: ville frafalde den" |
| Result: upheld by majority vote | Decision | Stamp FASTHOLDT, "I tabte" |

Not in the Reel on purpose: names, home towns, the travellers' jobs, the dispute about the steward's behaviour, the
offer to buy a ticket on the spot, and the board's remark about DSB's notice. "Vis billetten, når du spørger" is our
habit tip (it matches the minority's reasoning, but it is not the board's ruling) and promises no result.
Style choices: game-piece figures, a generic ticket screen, scanner, slip and uniform. The time on the phone (15:10)
is from the decision.

## Script (spoken by Isabella, one take, edited to 35.5 s)

Voice: the 3 Dec take with a 22 Dec retake (Mads yes): a faster opening and "Ankenævnet for Bus, Tog og Metro" in line 8. 32.9 s.

| # | Time | Line | Picture |
|---|---|---|---|
| 1 | 0.0 | Du spørger en ansat først. Han siger ja. | Platform, you ask the steward; "Kontrolafgift 750 kr." from frame one |
| 2 | 2.3 | 750 kr. alligevel. | The slip slams onto the desk. Rewind |
| 3 | 4.8 | I er fire, og togene fra lufthavnen er aflyst. | Airport hall, the board flips to AFLYST |
| 4 | 7.8 | Jeres billet er en DSB Orange. Den gælder kun i toget. | The ticket on the phone, the footer turns red |
| 5 | 11.4 | I spørger en ansat: Gælder DSB-billetter her? Ja, siger han. | The same moment from the group's side; they board |
| 6 | 15.2 | Samme mand tjekker jeres billet i metroen. Orange gælder ikke her. | Inside the car: scan, then red |
| 7 | 19.0 | To af jer får 750 kr. hver. | Two 750 kr. pins |
| 8 | 21.5 | I klager til Ankenævnet for Bus, Tog og Metro. | The complaint letter on the desk |
| 9 | 24.6 | 3 mod 2: I skulle have sagt, at det var en Orange. I tabte. | Five pieces: three red, two white. Stamp FASTHOLDT, source |
| 10 | 28.3 | Vis billetten, når du spørger. | The platform again |
| 11 | 29.8 | Send den til den, der altid køber Orange-billetter. | The train leaves without them. End card |

## Build it

```bash
cd reels/27-han-sagde-ja
pip install numpy scipy faster-whisper          # once
(cd remotion && npm ci) && ../../pipeline3d/assets/install.sh remotion   # once

python3 tools/words.py vo/vo_raw.mp3 vo/heard_raw.json
python3 tools/words.py vo/vo_retake.mp3 vo/heard_retake.json   # 22 Dec retake: lines 1-3 + 13 (Mads yes)
python3 tools/edit_vo.py                         # vo/vo.mp3, vo/vo.wav, vo/vo.json
python3 tools/timeline.py                        # remotion/src/timeline.json + voice.ts

cd remotion
./sheet.sh Reel27 out/sheet.jpg 0.0 4.15 9.0 13.6 15.8 19.6 23.0 28.0 31.4 34.5
CONC=4 node render.mjs Reel27 out/Reel27.mp4     # about 15 min in the cloud container
cd ..

python3 tools/make_sound.py                      # out/voice.wav, out/bg.wav, out/mix.wav
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts   # must say OK
tools/finish.sh                                  # out/reel-27.mp4 at about -16 LUFS
```

`Reel27-clean` is the same film without captions, chips or bubbles.

## Voice and sound

ElevenLabs, voice Isabella, one take (`vo/vo_raw.mp3`). Whisper heard every line as written. All effects are
synthesised in `tools/make_sound.py`; nothing to credit.

## Post text

Saved with the video in the project files as `social/gap-reels-2026-12/reel-27/reel-27-post.txt`.
