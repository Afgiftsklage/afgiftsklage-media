# Reel 25: Ord mod notat (train, DSB, 750 + 100 kr.)

She jumps off the train to check in, can't hear what the conductor shouts, takes it as a yes and jumps back on.
The conductor's note says she never stepped off. Her word against the note: the note won. 38.0 s (voice cut, 22 Dec 2026), 1080 x 1920, 30 fps.

- **Status (22 Dec 2026):** full Blender build on branch `claude/project-thread-stq4wz`, waiting for its turn on the PC
  ([PC-BRIEF.md](PC-BRIEF.md)). Slot Wed 13 Jan 2027 19:00, IG + FB + YouTube. Script approved by Mads 3 Dec 2026, the new
  first line and the review changes 22 Dec. Booked through Cadence only after Mads approves the final cut.
- **Opening type 1** (a moment: the train whistles, the card isn't checked in). **Send line:** habit type.
- **Pipeline:** Blender plate (shared runner `pipeline3d/longform`, real people, real machines) + Remotion overlay + a mix
  made in code. The first three.js cut (3 Dec) is obsolete and never booked; its scene files are in the git history.

## Checked facts (Ankenævnet for Bus, Tog og Metro, decision 25-0462, 2 Sep 2026, read in full)

| Fact | In the Reel |
|---|---|
| DSB, Haslev st. towards Næstved st., 27 Aug 2025 | Chip on the platform, the station board "Haslev" |
| Kontrolafgift 750 kr. + one rykkergebyr of 100 kr. = 850 kr., nothing reduced | Line 2, "850 kr." over the opening platform shot |
| The reminder came by digital post, sent 3 Oct 2025 (the paper slip was blank) | The phone in the opening, dated 3. okt. 2025 |
| Her account: she boarded, remembered she hadn't checked in, stepped off, waved the card and shouted; the conductor whistled and shouted something she couldn't hear; she took it as a yes and jumped on at the conductor's door | Lines 4-8, labelled "Hendes forklaring" |
| Back-office data: no check-in before the check at 16:37 | The handheld "IKKE CHECKET IND kl. 16:37", chip "Kontrol kl. 16:37" |
| The conductor's note, 27-08-2025 16:44: she stood in the door, shouted, did not come out but went into the train | Line 10, the split screen, the handheld "NOTAT kl. 16:44" (the note's words are not shown) |
| The board: conflicting accounts; no basis to set the note aside (written right after the check, detailed, coherent, and she boarded without checking in, which was not disputed); permission not proven | Lines 11-13, the clock and the scale |
| DSB in the case: if you can't check in before the train leaves, wait for the next one | Line 14 |

Left out on purpose: her age, home town and card type, the conductor's remarks about her manner, the complaint fee,
Forbrugerrådet's remark about written notice within 24 hours (no effect on the result).

### Words on props

Every readable word inside the 3D picture is drawn in `remotion/src/tex.ts`: the reminder (Digital post, 3. okt. 2025,
Fra: DSB, Rykker, Kontrolafgift 750,00 kr., Rykkergebyr 100,00 kr., I alt 850,00 kr.), the handheld (NOTAT,
27-08-2025, kl. 16:44 / IKKE CHECKET IND, kl. 16:37), her complaint (Klage over kontrolafgift, DSB · Haslev – Næstved ·
27.08.2025) and the station board (Haslev). The mail app, the handheld and the card are generic: no logo, no company
colours, no uniform. The train is the kit train in plain green and white.

## Script (spoken by Isabella, one take, edited)

| # | Line | Picture |
|---|---|---|
| 1 | Toget fløjter. Du er ikke checket ind. | On the platform: the conductor whistles at her door; she is out with the card, not checked in (new first line 22 Dec 2026) |
| 2 | 850 kr. | "850 kr." lands in yellow on the same platform shot |
| 3 | Fordi du troede, kontrolløren sagde ja. | The conductor alone, a bubble: "Ja?" |
| 4 | Kontrolløren skrev noget andet. | The handheld: NOTAT kl. 16:44. Rewind |
| 5 | Du stiger på toget i Haslev. | Daylight platform, she steps in |
| 6 | Så husker du: Kortet er ikke checket ind. | "!" and the card reader out on the platform |
| 7 | Du springer ud igen og vifter med kortet. | She hops out and waves the card |
| 8 | Kontrolløren fløjter og råber noget, du ikke kan høre. | Along the train: the whistle, a scrambled bubble; the conductor gets on, the other doors close |
| 9 | Du tror, det er et ja, og hopper på. | She runs to the one open door, where the conductor stands, and jumps on. The handheld: IKKE CHECKET IND |
| 10 | Du klager til Ankenævnet for Bus, Tog og Metro. | Desk: her complaint |
| 11 | Men i notatet står du i døren og går ind. | Split screen: her version above, the note below |
| 12 | Det blev skrevet minutter efter. | A clock: 16:37 to 16:44 |
| 13 | Dit ord mod notatet. | A scale: her word, the note |
| 14 | I den her sag vandt notatet. | The scale tips to the note |
| 15 | Hørte du ikke et ja? Så tag næste tog. | She stays out, the train leaves, she checks in (green) |
| 16 | Send den til den, der altid når toget i sidste sekund. | She has checked in; somebody comes running too late. End card: Læs mere på afgiftsklage.dk |

## Build it

```bash
cd reels/25-ord-mod-notat
pip install numpy scipy                            # once (make_sound.py)
(cd remotion && npm ci)                            # once
python3 tools/fetch_assets_r25.py <asset folder>   # once: sky, grass, gravel, brick, roof tiles (Poly Haven, CC0)

# 1. voice: the edit, then the timeline (one entry per camera shot + the cues)
python3 tools/edit_vo.py                           # vo/vo.mp3, vo/vo.wav, vo/vo.json
python3 tools/timeline.py                          # remotion/src/timeline.json + voice.ts

# 2. picture (cloud: ~/bpyenv/bin/python with AFK_HUMANS and AFK_ASSETS; PC: blender -b --python)
cd blender
python shots.py -- camcheck                        # one move per shot, one whip
python shots.py -- pins                            # after any camera change: where the bubbles sit
python shots.py -- still 25 8 open@0.5 scan@20.4
python shots.py -- check 10 1 all                  # then steady, clip, motion (RUNNER.md)
cd ..

# 3. sound
python3 tools/make_sound.py                        # out/*.wav + sound/mix.flac
python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts   # must say OK

# 4. the whole Reel small, or the final on the PC (PC-BRIEF.md)
python3 ../../pipeline3d/longform/preview.py reels/25-ord-mod-notat
```

`Reel25-clean` is the plate without captions and chips (for a cover).

## Voice

ElevenLabs, voice Isabella, one take (`vo/vo_raw.mp3`, 37.1 s), cut into lines and run 4 % faster (`vo/vo.mp3`, 38.0 s with the new first line).
Line 14 was rewritten on 8 Dec 2026 (Mads approved "Hørte du ikke et ja? Så tag næste tog." so the ending answers the
hook's "kontrolløren sagde ja"). It is one new take of that line alone (`vo/vo_line12.mp3`, word times in
`vo/el_words_line12.json`), levelled to the main take and spliced in by `tools/edit_vo.py`. Cut 1 (3 Dec) has the old line.
Line 9 got one new take on 10 Dec 2026 (`vo/vo_line9.mp3`, +1.9 dB): the main take said "klagenævnet", the board's
real name is "Ankenævnet for Bus, Tog og Metro" (Whisper heard the new take word for word).
A new FIRST line came on 22 Dec 2026 (Mads, "yes to all changes" on the 22 Dec review): "Toget fløjter. Du er ikke
checket ind." opens on the moment instead of the bare amount. One take (`vo/vo_line0.mp3`, -29.5 LUFS like the main take,
word times `vo/el_words_line0.json`); Whisper heard it word for word. Every later line number moved up by one.
Whisper misheard two words ("850" and "notatet"), so the cut uses ElevenLabs' own word timing (`vo/el_words.json`).

## Sound

`tools/make_sound.py`: the whistle is the first thing heard; each place is heard 0.25 s before it is seen; a calm music bed
(Cutroom's own score) with one six-note motif that is plain when the note is held up, broken off when the scale tips and
warm when the check-in works. The handheld has one soft two-tone chirp, used every time the note comes back. Bed, room and
music dip under "850 kr." and when the scale lands. The doors, the chime and some street air are ElevenLabs sound effects
(`sfx/`, not in git); the rest is made in code. Voice 17.5 dB in front in the median, 12.2 dB at the lowest (14 and 10 required).

## Post text

In the project files as `reel-25-post.txt` (caption for Instagram and Facebook, YouTube title, description, tags).
