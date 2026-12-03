# Reel 18, "Bestilt er ikke gyldigt" (the youth card ordered as a plastic card)

Gap Reel for Sunday 13 December 2026, 19:00, Instagram + Facebook + YouTube Shorts. Train. Opening type 2 (the slip
with the amount in frame one). Built with the cloud pipeline of Reel 16 (three.js inside Remotion, read
[../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md)) and the asset kit (`pipeline3d/assets`: train, platform,
figures). Layout and tools as in Reel 17.

## Facts (Ankenævnet for Bus, Tog og Metro, 26-0002, decided 2 September 2026)

| Fact | Kind | Where in the decision |
|---|---|---|
| Lokaltog A/S, kontrolafgift 1.000 kr., upheld | stated | Afgørelse |
| 8 December 2025 (a Monday), Maribo – Nykøbing Falster, check at 07:40 | stated | Sagens omstændigheder |
| Her Ungdomskort in the DSB app had expired; the renewal from 4 Dec was not paid by the deadline 3 Dec | stated | Sagens omstændigheder |
| On 6 Dec a new Ungdomskort was ordered as a physical card, 14 days' delivery, valid from 20 Dec | stated | Sagens omstændigheder |
| Who chose the plastic card: the father says the website led them to it by error; DSB says she changed the delivery form herself | claims, disputed | Klageren / DSB's answer |
| DSB credited the plastic card on 9 Dec as an exception, so a new app card could be ordered | stated (DSB, not disputed) | Sagens omstændigheder |
| The board: the passenger must make sure the ordered card has arrived and is valid before the trip; the ordering confusion and the later credit change nothing | stated | Begrundelse |
| The inspector noted "manglende gyldig billet" | stated (Lokaltog) | Indklagede |
| The father complained for his daughter; the decision mentions her disability | stated | left out on purpose (brand guardrail) |
| The consumer members' remark on fines over 750 kr. | minority remark, changes nothing | left out of the Reel |

Time of day: 07:40 on 8 December is before sunrise (about 08:30 on Lolland), so the station and the train are dark.
Only the last three shots, which show the habit and not the case, are in daylight.

## Script

See `tools/script.py` (one place for the lines) and /mnt/project-files/social/gap-reels-2026-12/reel-18/script.md
for the line-by-line source check sent to Mads.

## Shots

| Shot | Set | What happens |
|---|---|---|
| hook | dark desk | The slip (Lokaltog · tog · 1.000 kr.) is on frame 0. The phone slides in: "Nyt kort · BESTILT". Rewind. |
| board | station, before sunrise | Maribo. The train stands with the doors open; you step on; the doors close; it leaves. Chip: date and route. |
| expired | inside the train, POV | The phone: the card goes UDLØBET, then the new card's row: BESTILT. Chip: the renewal was not paid in time. |
| control | inside the train | The inspector comes down the aisle. Chip: 07.40. |
| scan | inside the train, POV | Your phone held up, the inspector right behind it: "Intet gyldigt kort". |
| plastic | dark desk | The order as it went through: Plastikkort, 14 dage, gyldig fra 20.12. An envelope drops in. |
| days | the calendar | THE MOMENT. December 2025 as tiles. The 8th (you, the check) lights red. The envelope hops a day at a time from the 6th to the 20th; every day it passes goes dark red. The 20th turns green. |
| complain | dark desk | The letter to the board lands on the slip. |
| fixed | the calendar | The 9th: "Rettet". The slip lands on the 8th, the stamp AFGIFTEN STÅR. Source chip. |
| rule | station, daylight | Same door, same framing as boarding. Phone first: GYLDIGT. |
| tip | station, daylight | Then you step on. |
| send | station, daylight | The train leaves. End card "Læs mere på afgiftsklage.dk" with the source. |

## Build

```bash
cd reels/18-plastikkortet/remotion && npm ci && bash ../../../pipeline3d/assets/install.sh .   # once
cd .. && python3 tools/timeline.py                    # after any change to vo/vo.json
cd remotion && bash sheet.sh Reel18 out/sheet.jpg 0 5.5 9 12   # test frames, one image
CONC=4 node render.mjs Reel18 out/Reel18.mp4          # the picture (about 10 min in the cloud)
```

Before the voice take exists, `tools/placeholder_vo.py` writes a stand-in `vo/vo.json` with estimated times, so the
picture can be built and timed roughly. The real take replaces it through `tools/edit_vo.py`.
