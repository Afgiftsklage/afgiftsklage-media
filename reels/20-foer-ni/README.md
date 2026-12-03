# Reel 20: Før 9 (bus, Movia, 1.000 kr., case 25-0449)

A pensioner card, paid and in date, used at 08:25 on a weekday. Printed on the card: "Ikke gyldig hverdage kl. 7-9".
1.000 kr., she lost. Gap Reel for Fri 18 Dec 2026 19:00 (IG, FB, YouTube). Opening type 1 (everyday moment + amount
in frame one). Send-line type: habit person ("mormor, der altid tager den tidlige bus").

- **How the pipeline works:** [../16-fem-billetter/METHOD.md](../16-fem-billetter/METHOD.md). Read that first.
  Code base copied from Reel 17 (PR 12), kit bus and figures from `pipeline3d/assets`.
- **Status (3 Dec 2026):** script approved by Mads ("Yes to all", 3 Dec). Isabella take `vo/vo_raw.mp3` (one take,
  604 credits), edited by `tools/edit_vo.py` to 38.1 s (tempo 1.05). `tools/timeline.py` -> picture and sound cues;
  `tools/make_sound.py` -> out/voice.wav, out/bg.wav, out/mix.wav; mix check OK (median 27.8 dB, lowest 18.4 dB).
  Rendered in the cloud (Mads's PC is off for the weekend): `cd remotion && CONC=4 node render.mjs Reel20 out/Reel20.mp4`,
  then `bash tools/finish.sh`. Cut sent to Mads; posting waits for their yes. Booking: Fri 18 Dec 2026 19:00, IG+FB+YT.
- Opening type 1 (everyday moment + amount in frame one). Send line: habit type (mormor, the early bus).

## Checked facts (Ankenævnet for Bus, Tog og Metro, 25-0449, decided 17 Dec 2025)

- Movia, line 4A, Thursday 11 Sep 2025. The inspector boarded at 08:25:18 and saw her seated; fine issued 08:28:06. 1.000 kr.
- She showed a Pensionistkort, period 25.06.2025 - 24.09.2025. Printed on it: "Ikke gyldig hverdage kl. 7-9" (photo in the decision).
- Her complaint (her claims): new to public transport, rode one stop, did not know the time limit, got off at once.
- The board (unanimous on the result): GPS and log data put her on the bus at 08:25; being unused to public transport
  changes nothing; intent is not required. Rule: FLR pkt. 2.7.1 (not spoken, not on screen except the source).
- Consumer members: a fine over 750 kr. is too high (no effect). Left out.
- Left out on purpose: her accident, health, rehab, finances, child, home area, the stop names.
- The rulebook of 1 Sep 2026 still treats a time-limited card used outside its hours as no valid ticket (pkt. 2.7.1)
  and leaves the hours to each company. The 7-9 hours on screen are the ones printed on HER card.

## Picture choices that differ from reality

- Card, slip, letter, phone and bus are generic drawings: no company's design. The card is drawn about 2x real size.
- The figures are game pieces; she carries a bag (the decision: a heavy bag that day).
- Inside shots hide the kit's full interior and use one row of seats (`Seats` in parts.tsx), so the camera fits.
- The letter shows her two points as her own sentences, with the chip "Klagerens forklaring".

## Script

See `tools/script.py` (key, captions, spoken text, pause after each line).
