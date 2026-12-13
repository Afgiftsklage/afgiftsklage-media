# ALGORITHM.md: how a Reel gets out to people

Researched 30 Nov 2026 (read the pages, not just search results). **How sure:** `A` = said by the platform's own people (quote or help page), `B` = a vendor/marketing blog repeating or interpreting that, `C` = vendor claim with no source. Nobody outside Meta/Google knows the weights. Where our own numbers disagree with a claim, ours win: see `INSIGHTS.md`.

## The one-paragraph version
All three platforms do the same thing with a new short video: **show it to a small test audience, measure what they do, then widen or stop.** The test audience is strangers who watched similar things, not our followers (we have 31 followers on Instagram, and on 29 Nov 4,447 of 4,489 views came from non-followers). So what we control is whether a stranger **stays** past the first seconds and whether they **send it to someone**. Posting time, hashtags and posting every hour matter much less.

## Instagram [A for the three signals, B for the rest]
- **Top three ranking signals: watch time, likes and sends (DM shares), each measured per reach.** Adam Mosseri, Instagram's head, 2025: "pay close attention to average watch time, likes per reach, and sends per reach." Likes weigh slightly more for people who already follow you, **sends slightly more for people who do not**. Comments were not named. [A: Mosseri, via Social Media Today]
- Sends per reach = DMs of the Reel divided by reach. Mosseri: "think about creating something people want to send to a friend." [A, quoted by Influencer Marketing Hub]
- Reach is a test: if the first viewers swipe away fast (our "skipped in 3 s" metric) distribution stops; if they stay, it goes to the next, larger audience. [B]
- What this means for us: our Reels are practical and personal ("Tag en, der altid checker ind i sidste sekund"). That is exactly a "send to a friend" format. The end line already asks for the send. Measure: `shares / reach` (Instagram's "shares" in the API include sends).
- Windsor gives us `media_reel_skip_rate`, `media_reel_avg_watch_time`, `media_shares`, `media_saved`: the three signals can be tracked per Reel.

## YouTube Shorts [A for the loop, B for the dates]
- Shorts are shown to a **seed audience**; "depending on how that goes, it may get a lot more traffic or it may kind of taper off." The viewer's choice is **viewed vs swiped away** (there is no click, no thumbnail). Todd Sherman, YouTube Shorts product lead, Aug 2023: "The audience is the algorithm." [A: Creator Insider Q&A, quoted by OutlierKit]
- YouTube says there is **no ideal length, no best posting time and no daily quota**; fewer, better videos beat volume; deleting and re-posting a Short risks looking like spam. [A via B]
- Studio's Shorts report has "Shown in feed" and "How many chose to view" (% who viewed vs swiped away): the number to compare across our Shorts. Windsor does not expose it; the PC does. [A: YouTube Help, quoted by OutlierKit]
- Counting: since March 2025 a Short's view counts from the first play, so use **engaged views**. [B]
- Ranking change, Oct 2026: original Shorts rank higher, re-uploads of other people's videos get less reach. YouTube's announcement, quoted by MediaPost (2 Oct 2026): "reduce the reach of content re-uploaded from other creators without adding anything of your own." We make our own, so no risk, but don't upload the same Short several times. [A via B, checked 13 Dec 2026: https://www.mediapost.com/publications/article/418466/]
- YouTube also uses viewer satisfaction surveys and long-term viewing behaviour for recommendations in general. [A: How YouTube Works]
- First test: our Reel 1 Short has 2 Buffer-reported views after a day. Too early. Windsor shows rows 1 to 2 days late.

## Facebook Reels [mostly C, Meta's own explainer page did not load]
- Vendor guides say the same loop (test audience, then widen), with watch time and completion first, then shares/saves, and that follower relationships matter little for Reels. Claims of "a loop factor" (watched 1.5x or more) and "trending audio boosts reach" are unsourced. [B/C: Metricool, ContentStudio]
- **Our own numbers disagree with "a new page with zero followers can reach thousands":** Reel 1 got 7,421 Instagram views and **39 Facebook impressions** (Buffer). Either the Reel was not published to Facebook as a Reel (Buffer may post a video to the Page feed), or the Page has no distribution yet. To check on the PC in Meta Business Suite: is it listed under Reels, and how many plays. This is an open question, not a conclusion.

## What this changes in how we make Reels (all [hypothesis] until our numbers agree)
1. **The first 3 seconds decide the test.** Keep the stake-first opening (drawn Reel 2 with a title card lost 52 % in 3 s; the stake-first 3D Reels lose 34 to 36 %). Target: under 30 % skipped.
2. **Make the Reel send-worthy.** One concrete, personal line that names who to send it to ("Tag en, der ...") and one fact that makes the sender look helpful. Track `shares / reach`.
3. **Watch share matters more than length.** Average watch is 51 to 58 % of a 37 s Reel. A tighter cut with the same stake and tip might raise the percentage; test one 25 to 28 s Reel against the 37 s ones.
4. **Do not chase time of day or hashtag counts.** Platforms say time is not optimised for, and our 99 % non-follower share says discovery is by interest, not by who is online. Keep Mads's 1 to 3 hashtag rule.
5. **Consistent, original, one topic** helps the seed audience search: all Reels stay on kontrolafgift in public transport.

## Sources
- Social Media Today, "Instagram Shares Algorithm Insights To Inform Strategy" (Mosseri's three signals): https://www.socialmediatoday.com/news/instagram-shares-algorithm-2025/738034/
- Influencer Marketing Hub, "Instagram Sends per Reach Playbook" (Mosseri quote on sends per reach): https://influencermarketinghub.com/instagram-sends-per-reach-playbook/
- OutlierKit, "How the YouTube Shorts Algorithm Works in 2026, in YouTube's Words" (Todd Sherman Q&A, Shorts analytics terms): https://outlierkit.com/resources/youtube-shorts-algorithm/
- YouTube, How YouTube Works, recommendations: https://www.youtube.com/howyoutubeworks/product-features/recommendations/
- Metricool, Facebook Reels feed algorithm: https://metricool.com/facebook-algorithm/
- ContentStudio, Facebook Reels guide: https://contentstudio.io/blog/facebook-reels
- Meta Transparency Center, "Facebook Reels AI system" (page loads only with JavaScript, not read): https://transparency.meta.com/features/explaining-ranking/fb-reels/
