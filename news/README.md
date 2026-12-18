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

## AI + tools news (weekly "can we improve our systems?" check)

Mads (17 Dec 2026), from Aiden Johnston's Reel DhCZ3VSz37_: follow a few good sources, let a bot read the firehose for you, and don't rewrite your systems every week.

1. **Script, same morning run (free, no AI).** `news/ai_scan.py` reads `sources-ai.json`:
   - `stack`: changelogs of tools we use (Claude Code releases, Anthropic news, ElevenLabs, Remotion, Blender, Netlify, Stripe, Scaleway/Gemma, Meta for Developers, GitHub Actions, three.js, Playwright). Every new item is kept and tagged with the system it touches.
   - `curated`: Latent Space (carries AINews, a daily recap of AI Twitter/Discord/Reddit, so we never scrape X), Simon Willison, Karpathy, Matt Pocock, Theo, Nate Herk, OpenAI news, Hacker News 300+. Kept only when an item names our stack or a big AI keyword. Clickbait titles get `(HYPE?)`.
   - Writes `ai/digest/YYYY-MM-DD.md`, `ai/latest.json`, `ai/week.json` (rolling 8 days) and `ai/seen.json` on branch `news-data`. A failure here never blocks the transit scan.
2. **Claude, once a week.** A scheduled task reads `ai/week.json` and proposes at most 3 changes to our systems, each with the system, the pain it fixes, the cost and the five free-tool checks. The default answer is "change nothing". It never installs or changes anything; Mads decides.

Run by hand: `python3 -I news/ai_scan.py --state /tmp/news --days 7 --no-seen`. Run only this part on GitHub: Actions > news-scan > Run workflow > tick "Only run the AI + tools scan".
