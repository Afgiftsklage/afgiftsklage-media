# stats/: Reel numbers, log and learnings

Everything about how our Reels/Shorts perform lives here, so any session (cloud, PC, Mac) starts from the same facts.

| File | What it is | Who writes it |
|---|---|---|
| `reels.csv` | Registry: one row per Reel with its IG media id, Buffer post ids, YouTube id, posting time, vehicle, company, hook type | whoever posts a Reel (add the row the same day) |
| `snapshots.csv` | Append-only log of numbers, one row per item per pull (`tools/stats_append.py` writes it, never edit by hand) | the scheduled pulls |
| `INSIGHTS.md` | What the numbers say and what we should change. Newest first. Every claim has its evidence | the daily analysis |
| `ALGORITHM.md` | How IG, Facebook and YouTube decide who sees a Reel (sourced, with how sure we are) | research, update when something changes |
| `PLAYBOOK.md` | The exact steps the scheduled pulls/analyses follow (so the task prompt stays tiny) | edit when the method changes |
| `weekly/YYYY-Www.md` | One short summary per week | the weekly job |

Tools: `tools/stats_append.py` (validate + append rows, computes the Reel's age in hours) and `tools/stats_report.py`
(latest per Reel and same-age comparison, so a 3-hour-old Reel is never compared with a 28-hour-old one).

## Where the numbers come from (checked 30 Nov 2026)
| Platform | Source | What we get | Gaps |
|---|---|---|---|
| Instagram | Windsor.ai, account 17841418825142546 | per Reel: views, reach, average watch time, skip rate (left in 3 s), shares, saves; per day: views and reach from followers vs non-followers, follower count | likes and comments come back empty; Windsor data is cached; trial plan = no forced refresh |
| Instagram | Buffer (`get_post`/`list_posts` with metrics) | likes, comments, shares, saves, reach, views | refreshed about once a day, so it can be 10+ hours old; output is very long |
| Facebook | Buffer only (Windsor has no Facebook) | reactions, comments, impressions, reach, shares, clicks | no video plays, no retention curve: those need Meta Business Suite on the PC |
| YouTube | Windsor.ai, account **135112 only** (never 131536 = Mads's personal channel) | per video: views, engaged views, average view duration and percentage, likes, shares, comments, subscribers, retention curve, traffic source | lags 1 to 2 days; Buffer only shows views/likes |

Use YouTube **engaged views**, not plain views: since March 2025 a Shorts view counts from the first play with no minimum watch time.

## Rules
- Compare Reels **at the same age**. Use `tools/stats_report.py`.
- One Reel is an anecdote. Do not turn a single result into a rule. Write it as a hypothesis with the evidence and the sample size, and say what the next Reel should test.
- Only change how we make Reels when a pattern shows up in at least 3 Reels, or the cause is clear (for example the skip rate in the first 3 seconds). Anything that changes a scheduled post or makes a new Reel needs Mads's yes.
- Never write a secret, a password, a phone number or a private account detail here. This repo is public.
- Brand rule applies to the analysis too: never write "viral" or "it works" when it does not. Say plainly when a Reel flopped.

## Branch
Branch: **`stats`** (Mads approved this on 30 Nov 2026). Scheduled runs push only to `stats`, never to `main`. Mads merges `stats` into `main` when he likes.
A fresh clone starts on `main`: run `git fetch origin stats && git checkout stats` first (if `stats` does not exist yet, create it from `main`).
