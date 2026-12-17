# Daily transit news scan

Mads (14 Dec 2026): find news about DSB, Movia and Metroselskabet every day, so we can explain hard topics in videos and stay relevant.

How it works, cheapest first:

1. **Script, every morning (free, no AI).** `.github/workflows/news-scan.yml` runs `news/scan.py` at 06:17 Danish time. It reads Bing News RSS (Danish market, `.dk` sites only) for the queries in `sources.json` plus 14 Danish outlet feeds (DR, TV 2, Lorry, Via Ritzau press releases, Ingeniøren, Politiken, Berlingske, B.T., Ekstra Bladet, Altinget Transport, Avisen, Børsen), keeps items that name DSB/S-tog, Movia, Metro, letbane, Rejsekort/Basiskort/Rejseplanen, kontrolafgift or Ankenævnet, drops anything already seen, and sorts the rest into three groups:
   - `rules`: tickets, prices, fines, check-in, apps, rules, compensation. These are the video candidates.
   - `disruption`: cancellations, replacement buses, timetables.
   - `other`: anything else naming a company.
   Satire and debate links (Politiken "Bagsiden"/ATS etc.) are marked `(SATIRE/DEBAT?)`.
2. **Results** go to branch `news-data`: `digest/YYYY-MM-DD.md` (readable), `latest.json` (today), `seen.json` (dedupe, 45 days).
3. **Claude, only when needed.** A scheduled Claude task reads `latest.json`; if `counts.rules` is 0 it stops. Otherwise it opens each `rules` article, checks it against the source (and our checked facts), and writes at most 3 short video angles. Nothing becomes a video without Mads's yes and the usual source check.

Why not Google News: it has no Danish edition and returns Norwegian results ("DSB" is also a Norwegian agency).

Run by hand: `python3 -I news/scan.py --state /tmp/news --days 7 --no-seen`
