# PLAYBOOK: how the scheduled stats jobs run

Read `stats/README.md` first. Keep every run **light**: no screenshots, no image reads, no long browsing. Mads's Claude usage limit is tight.
Write nothing outside `stats/` and `tools/stats_*.py` without a reason. Never change a scheduled post, create a Reel or reply to a comment in these jobs.
Times: Copenhagen (CET, UTC+1). Reels normally post at 19:00 CET.

## Job PULL (a script, once each morning)
Since 28 Dec 2026 Windsor pauses our reads (6 accounts connected, its free plan allows 1), so the GitHub run `stats-pull` fails and saves nothing. The numbers now come from Cadence: a script outside this repo reads them each morning before Job DAILY and pushes to this branch. Nobody pulls by hand.
Rows from Cadence have `source` = `cadence`, older ones `windsor` (and `buffer`). `tools/stats_report.py` reads both. What to know when you compare:
- Views, likes, comments, shares, saves, 3-second skip and average watch are the same Instagram numbers. A reading can be up to 3 hours old (posts under 7 days) or a day old, so an early view count can be slightly low. Rows noted "Cadence's own reading at 3 / 24 / 72 h" are exact: compare those first.
- No `reach`. Sends per 1,000 reach stand in the note (`sends_per_1000`). Saves per 1,000 reach can't be worked out.
- No account day totals (views per day, non-followers, followers).
- YouTube: views, not `engaged_views`. Never compare the two.
- Facebook is left out: Cadence can't read it reliably.
- Instagram Reels 7, 8 and 11 to 17 went out through Buffer, so Cadence doesn't know them. They stay at their last Windsor number.
- A new Reel gets a row in `reels.csv` by itself (key `NN-auto-<link code>`, and `ig_media_id` holds the link code).

## Job DAILY (once a day, after the morning pull, about 07:35 CET)
1. `python3 tools/stats_report.py` and read the last 3 days of `stats/INSIGHTS.md`.
2. Answer, in this order, with numbers: (a) which Reel is moving and at what rate compared with the others **at the same age**; (b) first-3-second skip rate and average watch share (avg watch / length) per Reel; (c) shares and saves per 1,000 reach (sends are Instagram's strongest signal for people who do not follow us, see `ALGORITHM.md`); (d) share of views from non-followers; (e) Facebook and YouTube against Instagram; (f) one thing to try on the next Reel and one thing to stop. Only if the data supports it.
3. Add a dated entry at the top of `stats/INSIGHTS.md` (max 15 lines). Mark each claim `[seen]` (in our numbers, n = how many Reels), `[hypothesis]` or `[source]` (from the algorithm research).
4. If a finding changes how Reels should be made, also add it under "Proposed changes" in `INSIGHTS.md` for Mads. **Do not apply it.**
5. Commit and push. Final reply to Mads: 3 to 5 lines, the biggest number, the one suggestion. Open with the result.

## Job WEEKLY (Sunday 20:00 CET)
`stats/weekly/YYYY-Www.md`: posts of the week (key, vehicle, company, hook, length), the table from `tools/stats_report.py` at ~28 h and ~72 h, what repeated across at least 3 Reels, what did not, and the top 3 suggestions for the next week. Re-check `ALGORITHM.md` against anything new Meta or YouTube announced. Max 40 lines.

## When the cloud tools are not enough (the PC)
Windsor and Buffer do not show Facebook video plays/retention or YouTube Studio's "How many chose to view". Ask Mads before using the PC's Remote Control for that, and only weekly: Meta Business Suite (signed in) for the FB Reels table, YouTube Studio for Shorts "Shown in feed" and "How many chose to view".

## Branch
Always work on and push to branch `stats` (see `stats/README.md`). `git fetch origin stats && git checkout stats && git pull` before anything else.
