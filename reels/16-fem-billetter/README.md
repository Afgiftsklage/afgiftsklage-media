# Reel 16: Fem billetter (metro, 4 x 750 kr.)

Five people, five tickets paid at the metro ticket machine, one ticket taken, four fines. 32.5 s, 1080 x 1920, 30 fps.

- **How and why it was made:** [METHOD.md](METHOD.md). Start there before making the next Reel.
- **Status:** made 1 Dec 2026 as a quality benchmark. Approved by Mads 1 Dec 2026. Not posted yet (planned for Fri 11 Dec 2026 19:00; check Buffer for the real slot).
- **Pipeline:** real 3D (three.js) inside Remotion, rendered in the cloud. No Blender, no plates, no sound files.

## Checked facts (Ankenævnet for Bus, Tog og Metro, decision 25-0459, 26 Feb 2026)

| Fact | Where it comes from | In the Reel |
|---|---|---|
| Company: Metroselskabet I/S v/Metro Service A/S | Decision | "Metro" as plain text |
| Trip on Saturday 25 Oct 2025, five people | Decision | Five figures, chip "Metroen · lørdag kl. 18.22" |
| She had trouble buying mobile tickets and used the machine instead | Her statement | Left out (a detour) |
| Ordered five tickets, paid 120 kr. (24 kr. each) | Her statement, bank statement, log | Screen "Voksen 5, 120,00 kr." |
| She took only the first ticket printed, "ved en fejl" | Her own claim | Line 5, log panel "taget med / ikke taget med" |
| She says only one ticket was in the tray | Her statement, NOT accepted by the board | Not shown as fact |
| The ticket was a single ticket for "1 voksen", 24 kr. | Decision (photo) | The ticket |
| Log: five tickets printed at 18:22:40, :43, :47, :50, :54 | Metro Service's technical department, accepted by the board | Log panel, lines 6-7 |
| While printing, the screen shows "billet printes" in red and the tray light blinks | Metro Service, repeated by the board | Screen and tray light |
| Inspection after Christianshavn St. | Decision | Chip |
| She and three of the four others got 750 kr. each. The one ticket covered one person | Decision | Lines 9-10, four slips, green ring around one figure |
| She complained and sent a bank statement | Decision | Line 11 |
| Impersonal tickets are valid only for the holder at the inspection; a bank statement afterwards does not count | The board's reasoning (rejseregler pkt. 2.4) | Line 12 |
| All four fines upheld, 3.000 kr. in total, complaint fee not refunded | Decision | Line 13 |

Not in the Reel on purpose: the home town, names, the complaint fee, the steward's remarks.
Style choices that differ from reality: the film shows the group boarding before ticket 2 drops (the log says
3 to 4 seconds between prints; the real times are on screen). The slip, ticket, machine and uniform are generic.

## Script (spoken by Isabella, one take, edited)

| # | Time | Line | Picture |
|---|---|---|---|
| 1 | 0.0 | 3.000 kr. i kontrolafgift. | Four slips slam onto a desk |
| 2 | 2.2 | Og alle 5 billetter var betalt. | Five tickets fan out, stamp BETALT, rewind |
| 3 | 4.3 | I er 5, der skal med metroen. | Station at night, five figures at the machine |
| 4 | 6.1 | Du køber billetterne i automaten. | Over the shoulder: 5 voksne, 120 kr., betalt |
| 5 | 8.0 | Du tager billetten, og I stiger på. | Tray: one ticket, taken. The group walks to the train |
| 6 | 10.0 | Men automaten er ikke færdig. | Doors close, train leaves, ticket 2 drops |
| 7 | 12.0 | Den printer 4 billetter mere. | Close on the tray, the log with the real times |
| 8 | 14.3 | Så kommer kontrollen. | Inside the metro, the inspector steps in |
| 9 | 15.4 | Billetten gælder for én. | The ticket: 1 VOKSEN |
| 10 | 16.7 | Det giver 4 kontrolafgifter. | Four slips, 4 x 750 kr. = 3.000 kr. |
| 11 | 18.8 | Du klager og viser, at du har betalt. | The complaint and the bank line, 120,00 |
| 12 | 21.1 | Men en billet fra automaten gælder kun for den, der har den i hånden. | The empty station, then the one covered figure |
| 13 | 24.6 | Ankenævnet lod alle 4 afgifter stå. | Stamp FASTHOLDT, source on screen |
| 14 | 27.3 | Tæl billetterne, før du går. | The tray, counted 1 to 5 |
| 15 | 29.0 | Send den til den, der altid køber billetter til hele flokken. | Same view as the boarding shot: this time all five tickets go along. End card |

## Build it

```bash
cd reels/16-fem-billetter
pip install numpy scipy faster-whisper          # once (words.py and make_sound.py)
(cd remotion && npm ci)                          # once

# 1. voice: what was heard, then the edit (pauses, speed), then the timeline
python3 tools/words.py vo/vo_raw.mp3 vo/heard_raw.json
python3 tools/edit_vo.py                         # writes vo/vo.mp3, vo/vo.wav, vo/vo.json
python3 tools/timeline.py                        # writes remotion/src/timeline.json + voice.ts

# 2. picture: look at chosen moments on one tiled sheet, then render everything
cd remotion
./sheet.sh Reel16 out/sheet.jpg 0.3 5.0 9.8 12.4 17.9 24.4 29.3 31.9
CONC=4 node render.mjs Reel16 out/Reel16.mp4     # about 9 min in the cloud container
cd ..

# 3. sound, mix check, final file
python3 tools/make_sound.py                      # writes out/voice.wav, out/bg.wav, out/mix.wav
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts   # must say OK
tools/finish.sh                                  # writes out/reel-16.mp4 at about -16 LUFS
```

`Reel16-clean` is the same film without captions and chips (for a cover image or a version in another language).

The cloud container needs nothing else: Remotion uses the Chromium that is already installed
(`/opt/pw-browsers/chromium_headless_shell`, software GL). On a PC or Mac, leave `CHROME` unset or point it at a browser.

## Voice

ElevenLabs, voice Isabella, model eleven_v4, one take (`vo/vo_raw.mp3`, 36.4 s). The edit (`vo/vo.mp3`, 32.5 s) is
what the film uses. Whisper heard every line as written.

## Sound

All effects are synthesised in `tools/make_sound.py`. No third-party sound files, nothing to credit.

## Post text

Saved with the video in the project files as `reel-16-post.txt` (caption for Instagram and Facebook, YouTube title,
description and tags).
