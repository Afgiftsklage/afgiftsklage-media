# Using public transport in Denmark? Know this first (English, 16:9, 6:43)

The first long-form YouTube video: six rules for visitors, what an inspection looks like, what a fine costs and what to do
with one. Horizontal 1920x1080, 3D (three.js inside Remotion, the asset kit in `pipeline3d/assets`), voice Isabella (ElevenLabs),
burned-in English captions, chapters. Same method as `reels/16-fem-billetter/METHOD.md`; what is different here:

- **The script is the source.** `vo/lines.txt` holds one caption sentence per line under `# id | Chapter title` headers;
  `750{seven hundred and fifty}` means shown{spoken}. `vo/spoken.txt` is what was sent to ElevenLabs (in two parts: one
  speech prompt takes at most 5,000 characters).
- **The voice is the only clock.** `tools/words.py` (Whisper) hears the take, `tools/edit_vo.py` cuts it per sentence and
  writes `vo/vo.json`, `tools/timeline.py` turns that plus its SHOTS list into `remotion/src/timeline.json`. Shots never
  carry seconds: every cue is a spoken word, `W('r1', 6, 'finished')`.
- **2027 re-voice (Mads yes 22 Dec 2026).** Line 78 (1,000/1,100 kr. fines) comes from the Isabella take `vo/raw_f.mp3`; lines 19 and 110
  (90 and 6 of 299 decisions) and 77 ("on Copenhagen's metro and light rail": Aarhus and Odense cost 1,100 kr. from 2027) from
  `vo/raw_h.mp3` (31 Dec 2026, after the decision sheet grew to 299). `raw_g.mp3` (72 of 253) is no longer used. Line 79 (children's
  fines) is cut. `tools/splice_vo.py` lays them into `vo.wav` at the old places, so no other line moves; to rebuild the voice run
  `tools/edit_vo.py`, then `tools/splice_vo.py`, then `tools/soft_edges.py` (the clipped first and last sounds of 46 places, laid into the pauses), `tools/timeline.py` and `tools/make_sound.py`.
- **One shot = one entry** in `remotion/src/shotsA.tsx` / `shotsB.tsx`: `look`, `cam(t, k)`, `three({t})`, `flat({t})`.
  Captions, the chapter badge and the "Section x" chip (top right, whenever the voice says a section) come by themselves from the timeline.
- **"Section x.y." lines are silent** (Mads, 2 Dec 2026): they were recorded but are cut from the voice by `edit_vo.py`;
  they stay in `lines.txt` and show as a chip top right while the rule is said.
- **Daylight shots stand in a town** (`Town` in `props.tsx`: sky dome, house fronts, trees), dark shots have pools of warm and cool light.
- **Music**: an instrumental bed from ElevenLabs Music, about 19 dB under the voice. The file is not in this repo
  (`/mnt/project-files/youtube-long/music/bed-en-v1.mp3`, or `MUSIC=path`); `sound/mix.flac` is the finished mix.
- **Sound** is synthesised by `tools/make_sound.py` (v2, video-craft, 11 Dec 2026) from the same timeline: a room-tone bed
  per place that starts 0.5 s before the cut (J), silent cuts, a soft bell on chapter starts, a short dip of beds and
  music under the stakes (750, 1,000, 3,000 kr. and 299), and a soft phone chime when a ticket arrives.

## Build
    ../../pipeline3d/assets/install.sh remotion        # the kit (git-ignored here)
    cd remotion && npm i
    ./sheet.sh Film out/sheet.jpg 9 40 62 ...          # test frames in one image
    ./render_all.sh                                    # whole picture in pieces of 1,500 frames, restartable
    cd .. && python3 tools/make_sound.py && python3 ../../pipeline3d/check-mix.py out/voice.wav out/bg.wav remotion/src/voice.ts
    tools/finish.sh                                    # out/public-transport-en.mp4, -16 LUFS

31 Dec 2026, before the PC run: a real steering wheel under the bus driver's hands (`bus_en.wheel`), screens change with whole frames
(shots.py, `lf.set_image`), short sleeves show skin up to the hem and the inspector's ID card hangs clear of the jacket (`hum_en.build`,
`hang_card`; off with EN_SLEEVES=0, EN_CARD=0).

1 Jan 2027, paper and screens compared with the voice and the decisions: every slip carries the date of the case being told (25-0459: 25 Oct 2025; 26-0169:
10 Mar 2026 14:15; 26-0182/0183: 14 Mar 2026 08:18, receipt for two City Passes of 11 Mar; 25-0119: 5 Sep 2025 09:12). "What does a fine cost" and the to-do list
use January 2027 (1,100 kr. only exists since 1 Jan 2027), and slip, note, receipt, phone ticket and letter there tell one story: bought 17:36, valid 75 minutes
to 18:51 (two zones, m.dk), fined 18:24. The inspector's reader is in English (`hum_en.english_scanner`, drawn by `tools/scanner_en.py`).

## Sources for every number on screen
Fælles landsdækkende rejseregler (valid from 1 Jan 2027): sections 2.4.1, 2.4.2, 2.4.3, 2.6, 2.7.1, 2.7.2, 2.7.3, 2.7.3.1, 2.7.4, 2.7.6.
Ankenævnet for Bus, Tog og Metro, 299 decisions, board meetings 20 Aug 2025 to 16 Dec 2026: 90 late app check-ins, 6 won fully or partly
(Kontrolafgift_Decisions_checked_2026-12-29.xlsx);
cases 26-0169, 26-0182, 26-0183, 25-0459, 25-0119. Movia 39 % and DSB 64 % from their access-to-documents replies (Oct 2026).
Airport zone 4, centre zone 1, three-zone ticket: the Metro's own guide (m.dk).
Nothing is published without Mads's yes.

## Cut 3 (2 Dec 2026, council list)

- Cold open: the group of five (case 25-0459) as a story with an open loop; rule 6 pays it off. The rule number is not spoken there.
- Ending: one card "Before you board" (not read aloud), one spoken action line, then about 12 s of clean plate for the YouTube end screen.
- Honesty: Movia 39 % and DSB 64 % are shown one at a time with "For those who complained. Not your chance."; the won cases are labelled as decisions at the complaints board (Ankenævnet).
- Phone shots: `Hold` swings the camera in over her shoulder and the phone in her hand becomes the readable one. With no traveller in the scene it falls back to a phone held at the right of the frame.
- Zones: a simplified map of the real trip (airport zone 4, zone 3, city centre zone 1), same drawing style as the Danish video. Not to scale and it says so.
- Music falls away under 750, 1,000, 3,000 and 299 (`drops` in tools/make_sound.py).
