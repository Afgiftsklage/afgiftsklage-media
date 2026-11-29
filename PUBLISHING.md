# PUBLISHING.md: titles, descriptions and tags (YouTube Shorts + Instagram/Facebook Reels)

Read this before naming and posting a Reel, and **update it after every batch** (results table + anything learned).
The method is borrowed from the Bloxcity repo's PUBLISHING.md (scrape our niche, compare title formats, check against our own numbers),
but the rules below are Afgiftsklage's own: Danish audience, a serious subject, and the brand rule that nothing we post is untrue.

## Channel results
| Reel | YouTube title | Posted | Views (YT / IG / FB) | Checked |
|---|---|---|---|---|
| Reel 2: Telefonen døde (silent, drawn) | not on YouTube yet | IG+FB 25 Nov 2026 | – / 169 / 83 | 26 Nov 2026 |
| Reel 1 in 3D: Kender du det? | 3 sekunder for SENT i appen = 1.000 kr. 😳 | IG+FB 29 Nov 2026, YT planned 1 Dec | | |

Read YouTube numbers through Windsor.ai (account 135112) and Instagram through Windsor.ai or Meta Business Suite. Use `engaged_views` for Shorts:
YouTube's plain `views` also counts replays with no minimum watch time.

## What the niche data says (29 Nov 2026)
Data: 668 public YouTube results (428 Shorts) from 35 searches in Danish and English about kontrolafgift, billetkontrol, Rejsekort, bus/metro,
consumer rights and money tips, scraped with `tools/research-titles.py`. Raw rows: `research/2026-11-dk-shorts-titles.csv`, searches: `research/queries.txt`.
Numbers are public view counts from search results: **direction, not proof**. Search favours videos that already won, and channel size matters more than wording.

1. **Nobody makes kontrolafgift Shorts.** The search "kontrolafgift" returned 0 Shorts (18 long videos, mostly parking). "billetkontrol bus" 5, "kontrollør bus" 10.
   The niche is empty, so every Short we post competes with almost nothing on its own search words.
2. **Danish Shorts are small.** The 128 Danish-language Shorts in the set have a median of about 800 views; 1,000 to 10,000 is a good result for a Danish Short.
   Don't compare our numbers with the English or Indian ones below.
3. **What wins in Danish is "what changes for you" and "how to", with the search word in the title.**
   Top Danish transport Shorts: "Rejsekortet lukker 28. maj" 190K, "Sidste check ind med fysisk rejsekort 28. maj." 147K,
   "Rejsekort - Check ind ekstra" 62K, "Sådan rejser du med Rejsekort som app" 35K, "Rejsekort VS Basiskort" 11K.
   Danish titles with "Sådan …"/how-to had a median of 1,300 vs 690 for the rest; titles of 8 words or fewer 1,100 vs 520 for longer ones.
4. **Danish money creators** (Daniels Pengetips and others) use short, concrete titles with one CAPS word and a number in kroner:
   "Daniels Pengetips har 3,3 MILLIONER kr i aktier" 21K, "Aktiesparekonto: Det her SKAL du tjekke først 📈" 7.5K, "Kender du dine rettigheder?" 24K.
5. **Abroad, the same topic is huge as a question with a consequence:** "Penalty for Train Travel Without a Ticket?" 16M,
   "What Happens If You Travel on a Train Without a Ticket?" 8.1M (mostly Indian audiences). The format, a plain question a commuter has asked
   themselves, is worth borrowing in Danish.
6. **The "fight the ticket" genre** (traffic lawyers getting fines dismissed) is big in English. We can use its framing (the rule nobody told you,
   what the board actually decided) but never its promise: at Ankenævnet only about 2-3 % of passengers win. Never imply a complaint usually works.

## Title rules
1. Danish, at most 8 words before the emoji, and the main search word in the title: **kontrolafgift, Rejsekort/appen, check ind, bus, metro, tog**.
2. Pick one of these formats, best first:
   - **The stake as a number:** `3 sekunder for SENT i appen = 1.000 kr. 😳` (the case's own time and amount)
   - **A commuter's question:** `Kan du få kontrolafgift, hvis appen er langsom?`
   - **"Det her SKAL du vide"/"Sådan …":** `Sådan undgår du kontrolafgift med Rejsekort-appen`
   - **"Kender du det?"** is our series name: keep it on the video's first card, not as the title, because it says nothing searchable.
3. One CAPS word for the key idea and at most one emoji (😳 😬 🚌). No clickbait we can't back up: the number in the title must be in the case.
4. Say **kontrolafgift**, not "bøde", in titles: it is the correct word and our brand is accuracy. "bøde i bussen" is fine as a search tag.
5. No company logos or names used as bait (DSB, Movia, Metro) unless the case is theirs, and then only as a fact.

## Descriptions and tags
Most Shorts views come from the feed, so the first 2 seconds and the title matter far more than the description.

**YouTube Shorts**
- First line: one sentence with the search words that says what happened (case, amount, outcome).
- Then 1-3 short sentences: the rule and the tip. Then `Guide: afgiftsklage.dk/<page>` and a short `Kilde:` line (Ankenævnet case number, rejseregler point).
- Hashtags: **at most 3, in the description** (Mads's rule, 26 Nov 2026): `#kontrolafgift` + one or two of `#rejsekort #danmark #bus #metro #københavn`
  (a place tag only when the case happened there).
- Tags field: 6-8 search phrases people type: `kontrolafgift, rejsekort, rejsekort app, check ind, billetkontrol, bøde i bussen, Ankenævnet, offentlig transport`.
- Category 27 (Education), not made for kids.

**Instagram / Facebook Reels**: unchanged, see the Reels plan doc. Max 3 hashtags; Instagram allows 5 at most.

## publish.md template (one per Reel, in `reels/<id>/publish.md`)
```
# <id>: <working title>
Case: <Ankenævnet number>, <amount>, <outcome>. Checked against the full decision: yes/no
## Titles (best first)
1. …
2. …
## YouTube
Title: …
Description:
<one sentence with the search words>
<rule + tip>
Guide: afgiftsklage.dk/…
Kilde: …
#kontrolafgift #… #…
Tags: …
## Instagram / Facebook
Caption: (from the Reels plan doc)
Cover frame: …
```

## Refreshing the research
`python3 -I tools/research-titles.py research/out.json research/queries.txt` (output file FIRST, then the queries; the Bloxcity README has them the other way round,
which would overwrite the queries file). Then redo the tables above. Every 4-6 weeks is enough.
