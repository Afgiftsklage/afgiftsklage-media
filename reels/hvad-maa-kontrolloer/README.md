# Reel "Hvad må en kontrollør?"

Case frame: Ankenævnet for Bus, Tog og Metro, sag 25-0340 (Midttrafik, bus 100, 10 June 2025, 1.000 kr., upheld
22 April 2026). Rules: Fælles landsdækkende rejseregler pkt. 2.7.4, lov om trafikselskaber § 29 stk. 2.
Script (script A, Mads's yes 22 Dec 2026 19:55 CET): `tools/chunks.py`, 13 spoken lines, about 40 s.

## Direction brief

- **Look:** daytime city bus on the shared kit (`look=1 glbbus=1 glbstop=1 mega=1 seats=1`), teal seats, grey floor,
  yellow poles. One warm accent: the yellow of the terminal's key and of the keyword in each caption. The table shot is
  the only place outside the bus: dark room, one warm lamp on a wooden table.
- **Case object:** the inspector's handheld terminal with an EMPTY name field. It is in frame one, and it comes back at
  every beat: empty (hook), far in the aisle (reader), alone and filling its four tools (rules), with the amount
  (argue), as the amount on the letter (table), empty again (uncle = the loop).
- **The one moment:** 0:00, the terminal held up between you and the man: "Kontrolløren vil vide, hvem du er."
- **Rules are not events of the case.** Lines 5-8 (ID, CPR, photo, police) play in an EMPTY bus with the terminal and
  things floating beside it. The decision does not say the man showed ID, was looked up or was photographed, so no
  person does any of it on screen.
- **Never shown or said:** holding a passenger back, a blocked door, a hand on an arm, walking away, police in any
  picture, a readable ID or CPR number, a Midttrafik logo or uniform, the words "Rejsekort" or "Basiskort".
- **Camera:** one eased move per shot, a cut only for a new place or time, no whip. `shots.py -- camcheck` enforces it.
- **Eye path:** terminal (low centre) -> his face (upper centre) -> reader screen -> terminal and the things beside it
  -> his gesture -> the amount (centre) -> the amount on the letter (centre) -> phone -> uncle's finger -> terminal.
- **Loop:** the last frame is the opening framing (over the terminal, empty name field), the uncle where the man stood.
- **Defaults avoided:** people acting out the rules, a police car or officer, a title card, a frozen hold, white plastic.

## Shot list (40.0 s on the voice take of 22 Dec 2026; frames and cue times are in PC-BRIEF.md section 3)

| id | place | what | camera |
|---|---|---|---|
| hook | aisle by the front door | Over the terminal (empty name field) at the man with his card; the two seated passengers look up. | handover: over the terminal -> his face |
| reader | at the card reader | Flashback: his card on the ring, the screen turns red, "For lav saldo". | slow push |
| rules | empty bus, mid door | The terminal alone. The ID card glides in (tool 1 lights), the name is typed and searched in CPR (tool 2), the ticket joins and a frame closes with a flash (tool 3), a phone comes up and lights (tool 4), the rule sheet rises behind them. | slow push |
| argue | aisle | He argues, phone in hand; the terminal turns to "Kontrolafgift 1.000 kr." | handover: from a seat on the door side -> the terminal |
| table | at home | The decision letter ("Midttrafik får medhold"), then his phone: a complaint to Midttrafik being typed. | handover: letter -> phone |
| uncle | aisle | The uncle in the man's place, finger raised; pull back to the opening framing; end card. | pull back |

## Folders

- `blender/shots.py` the scenes (shared runner, `pipeline3d/longform/RUNNER.md`), `blender/tex/` screens and print
  (drawn by `tools/make_tex.py`), `blender/make_plate.py` joins the PC's frames to `remotion/public/plate.mp4`.
- `tools/` chunks (the script), draft_vo (a timeline before the voice exists), words + edit_vo (the voice take),
  timeline (shots and cues from the voice), make_tex.
- `remotion/` the flat overlay: hook line, captions, source tags, end card, grade.
- `PC-BRIEF.md` the render job for the PC (plate only).

## Facts on screen and their source

- 1.000 kr., Midttrafik, bus 100, 10. juni 2025, "Ingen gyldig billet", saldo 20 kr., minimum 25 kr.: decision 25-0340.
- "Midttrafik får medhold", 22. april 2026: decision 25-0340.
- ID on request without a valid ticket: lov om trafikselskaber (LBK 537 of 19/05/2025) § 29 stk. 2.
- CPR lookup, photo of ID and ticket, police may be called: rejsereglerne pkt. 2.7.4 (same words in the versions of
  22 Oct 2026 and 1 Jan 2027).
- The caption says the Midttrafik fee is 1.100 kr. for fees from 1 Jan 2027 (rejsereglerne pkt. 2.7.2, 2027 version).
