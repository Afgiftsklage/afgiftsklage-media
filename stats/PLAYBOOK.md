# PLAYBOOK: how the scheduled stats jobs run

Read `stats/README.md` first. Keep every run **light**: no screenshots, no image reads, no long browsing. Mads's Claude usage limit is tight.
Write nothing outside `stats/` and `tools/stats_*.py` without a reason. Never change a scheduled post, create a Reel or reply to a comment in these jobs.
Times: Copenhagen (CET, UTC+1). Reels normally post at 19:00 CET.

## Job PULL (2 times a day: about 07:00 and 21:00 CET, Mads 1 Dec 2026; the morning run also does Job DAILY and its final reply is Mads morning summary)
1. `git pull`, read `stats/reels.csv` (which Reels exist).
2. **Windsor, Instagram**: `get_data` connector `instagram`, account `17841418825142546`, `date_from` = 14 days ago, `date_to` = today, fields
   `media_id, timestamp, media_views, media_reach, media_reel_avg_watch_time, media_reel_skip_rate, media_shares, media_saved, media_caption`.
   (`media_reel_avg_watch_time` is milliseconds: divide by 1000. `media_reel_skip_rate` is a fraction. Do not request `media_reposts`: it errors. Likes/comments come back null.)
   Also once a day (the morning run) the account totals: fields `date, views, views_followers, views_non_followers, reach, reach_followers, reach_non_followers, followers_count`, last 3 days.
   A media id missing from `reels.csv` that is a new Reel (permalink contains `/reel/`): add a row to `reels.csv` (key `NN-slug`, take the Buffer ids from step 4 if you have them).
3. **Windsor, YouTube**: `get_data` connector `youtube`, account `135112` (**never 131536**), `date_from` = 7 days ago, fields
   `video, video_title, published_at, views, engaged_views, average_view_duration, average_view_percentage, likes, shares, comments, subscribers_gained`.
   Empty for the first 1 to 2 days after posting: that is normal, not an error.
4. **Buffer, once a day (the morning run only)**: org `6b0d40d6a5daea04cad50ac2`, channels Instagram `6b0d417f8541f09ecbf38fb1`, Facebook `6b0d41aa8541f09ecbf3910f`, YouTube `6b0d41ca8541f09ecbf39210`.
   `list_posts` with `status: [sent]`, `includeMetrics: true`, `first: 3`, one call per channel (the output is long and is saved to a file: read it with `python3 -I` and pull out `id, sentAt, metrics`).
   Take IG `reactions` as likes, FB `impressions` as views. Buffer metrics refresh daily, so label them with `metricsUpdatedAt` in `note`.
5. Build the rows (JSON list), then `python3 tools/stats_append.py < rows.json`. Fields: `platform` (ig|fb|yt), `item_id`, `source` (windsor|buffer), `views, reach, avg_watch_s, skip_rate, likes, comments, shares, saves`, `note`.
   Use the platform's own id (IG media id, YouTube video id, Buffer post id for Buffer rows). Only the Reels in `reels.csv` plus the 4 newest non-Reel posts.
6. `git add stats && git commit -m "stats: pull <date> <hh>:00" && git push`. Push to `stats`. On a push conflict in `snapshots.csv`: fetch, merge (keep both sets of rows, it is append-only), push again.
7. Do not analyse in this job. Reply in one line: how many rows, and any Reel that jumped (views at least doubled since the last pull) or any error.

## Job DAILY (once a day, right after the morning PULL in the same session, about 07:00 CET)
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
