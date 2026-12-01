# DISTRIBUTION.md: how Reels and Shorts reach people

How Instagram Reels, Facebook Reels and YouTube Shorts decide **who sees a video**, and what that means for Afgiftsklage.
This is about distribution, not craft: how to make the video itself good is in `REEL-CRAFT.md` (PR #1) and the content-principles skill.

Researched 30 Nov 2026. Read the official sources again before relying on a detail; the platforms change these often.

**How to read the tags**
- **[OFFICIAL]**: the platform said it, in its own help page, system card, creator blog or a named employee. Link given.
- **[PRESS]**: an official statement as relayed by trade press, where we did not open the primary video/post.
- **[INFERRED]**: our reading or an industry claim. Treat as a hypothesis to test, not a rule.
- **[OUR DATA]**: our own numbers.

---

## 1. Short version

1. **All three platforms test every video on a small group of strangers first, then widen it if that group watches.** Follower count matters little. What decides reach is what the first few hundred viewers do in the first seconds. [OFFICIAL]
2. **The signals are watching, sending and liking, roughly in that order of usefulness for reaching new people.** Instagram's head named watch time, likes and sends as the top three, with sends counting most for people who don't follow you. Facebook's system card is built almost entirely on "watched to completion". YouTube measures "viewed vs swiped away". [OFFICIAL]
3. **Meta's rule on AI voices.** Meta's help centre lists "a reel narrated with a realistic AI-generated voiceover" as content that requires an AI label, and says there may be penalties without it. [OFFICIAL] **Decision (Mads, 30 Nov 2026): no AI label on our Reels.** The risk is recorded in section 4.
4. **Originality is rewarded and re-uploads are punished on all three**, and we are on the right side of it: everything we post is our own animation and script. The traps for us are smaller ones: re-posting the same file, and visible third-party watermarks. [OFFICIAL]
5. **Hashtags, posting time and scheduling tools hardly matter.** Hashtags "don't improve visibility" (Mosseri); YouTube says posting time is "not something that we think about optimizing for"; scheduling through a tool like Buffer does not cost reach. [OFFICIAL / PRESS]

---

## 2. Instagram Reels

### 2.1 How a Reel is distributed
- **The ladder.** "Among non-followers, your reel is initially recommended and shown to a small audience of people we think will enjoy it… the best-performing reels are then shown to a slightly wider audience, then the best of those are shown to an even wider group, and so on." Distribution is "based on its engagement, not just the creator's follower count." [OFFICIAL, Instagram creators blog, 26 Feb 2025](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through)
- **Small creators get an extra push.** Since April 2024 there is "a new input to ranking that will give smaller creators more distribution", and every eligible Reel ("original, does not violate our community guidelines, has no visible watermarks and satisfies our recommendation guidelines") is shown to a small audience "regardless of whether they follow the account". [OFFICIAL, 30 Apr 2024](https://creators.instagram.com/blog/recommendations-and-originality)
- **Top signals.** "The top three signals that matter most for ranking are watch time, likes and sends." Watch "average watch time, likes per reach, and sends per reach." "Likes are slightly more important for connected content, and sends are slightly more important for unconnected content." [PRESS: Mosseri video, Jan 2025, via Social Media Today](https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-2025/738034/)
- The Feb 2025 creators post lists: "watch time, retention, shares, likes, and comments", and tells creators to watch **View Rate** (share of viewers still watching after 3 seconds). [OFFICIAL](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through)

### 2.2 What the Reels ranking system predicts (Meta's own system card)
Meta's "Instagram Reels Chaining AI system" card (updated 11 Nov 2025) lists the predictions it ranks on. The ones that matter for us, with the signals Meta names: [OFFICIAL](https://transparency.meta.com/features/explaining-ranking/ig-reels-chaining/)

| Prediction | Signals Meta names (abridged) | What it means for us |
|---|---|---|
| How likely you are to **watch less than three seconds** | how many watched at least 3 s; how often it was dismissed; "how many times this reel has been viewed with the sound on"; "how many times the post has been skipped within two seconds of being opened" | The first 2 seconds are judged on their own. Sound-on viewing counts, so the voice matters, but text must work silently too. |
| How likely you are to **watch more of a reel than 95% of users who watched reels of the same length** | length of the reel; time people spent viewing it | Watch time is compared **against Reels of the same length**. A long Reel isn't punished for being long, only for losing people. Dead seconds cost us. |
| How likely you are to **reshare** / **share off Instagram** | posts reshared before; how often this post was shared externally | Sends to a DM, a story or WhatsApp all count. |
| How likely you are to **comment** | past comments; "how much time viewers from your country spent on this reel" | Country appears as a signal: a Danish Reel is judged by how Danes watch it. |
| How likely you are to **follow the author** | "the amount of followers the author received through the reel" | A Reel that wins follows is pushed further. |
| How likely you are to click **"Interested"** | likes, saves, past reshares | Saves and likes feed this. |

### 2.3 Trial Reels
- A Trial Reel is "shown to non-followers first", is not shown to followers in Feed/Reels or on the grid, shows metrics after about 24 hours, and can be auto-shared to followers "if we determine it's performing well based on the views it receives within the first 72 hours." [OFFICIAL, Dec 2024](https://creators.instagram.com/blog/instagram-trial-reels)
- The Instagram API supports it (`trial_params` with `graduation_strategy` `MANUAL` or `SS_PERFORMANCE` = auto-share if it performs well). [OFFICIAL, API reference](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)
- **Buffer supports Trial Reels** (Off / Manual / Auto) for professional accounts, but can't check eligibility: open the Reel composer in the Instagram app and see if the **Trial** toggle is there. [OFFICIAL, Buffer help](https://support.buffer.com/article/657-scheduling-instagram-posts-and-reels)
- There are said to be limits on how many Trial Reels per 30 days. [INFERRED, agency roundup, no primary source]

### 2.4 Originality and what stops recommendation
- "When we find two or more identical pieces of content on Instagram, we will only recommend the original one." Accounts that "repeatedly post content from other Instagram users that they didn't create or enhance in a material way" are removed from recommendations. [OFFICIAL, Apr 2024](https://creators.instagram.com/blog/recommendations-and-originality)
- 2026: "If most of what you post to Instagram is someone else's content, your account is no longer going to be recommendable", now for photos and carousels too. [PRESS: Mosseri, via PetaPixel, 30 Apr 2026](https://petapixel.com/2026/04/30/new-instagram-policies-target-reposted-content/)
- Content that is allowed but **not recommended** includes: "clickbait or engagement bait", "unoriginal content that is largely repurposed", sensitive or low-quality finance content "attempting to sell products or services" on exaggerated claims, and "political content, potentially related to things like laws, elections, or social topics". [OFFICIAL, recommendation guidelines in the Apr 2024 post](https://creators.instagram.com/blog/recommendations-and-originality)
- Check **Account status** in the Instagram app to see if any post was made non-recommendable.

### 2.5 Hashtags, captions, search
- Instagram caps hashtags at 5 per post (Dec 2025): "using fewer (up to 5) more targeted hashtags, rather than many generic ones, can improve both your content's performance and people's experience." [PRESS: Instagram on Threads, via Social Media Today, 18 Dec 2025](https://www.socialmediatoday.com/news/instagrams-implementing-new-limits-on-hashtag-use/808309/)
- Mosseri, 2025: hashtags "don't improve visibility", but are "a great way to let people know what a post is about". [PRESS, same article]
- Since July 2025, public posts from professional accounts can appear in Google search, so the caption's words are searchable outside Instagram. [PRESS, widely reported, e.g. [Metricool](https://metricool.com/instagram-indexing-on-google/)]
- The words in the caption and on screen help Instagram understand the topic. [INFERRED]

### 2.6 Posting frequency, time, scheduling
- Mosseri: there is no single answer (some succeed with one post a month, others five Reels a day); in general **posting more gives more reach**, but pick a pace you can sustain. [PRESS: Mosseri Reel, Dec 2024, via RouteNote](https://routenote.com/blog/how-often-you-should-post-on-instagram/)
- Buffer's study of 2.1 M posts from 102 K accounts: 3-5 posts a week lifts reach per post about 12 % over 1-2, and reach per post keeps rising with frequency (diminishing returns). [INFERRED: vendor data, correlation](https://buffer.com/library/how-often-to-post-on-instagram/)
- Scheduling: "if you use something like scheduled posts, it will not affect your reach in one way or another." [PRESS: Mosseri Q&A quoted by Planoly, undated](https://planoly.com/blog/does-scheduling-your-posts-affect-your-post-reach) No official source says a scheduler costs reach.
- Posting time: no official statement that a time slot matters for Reels. Followers see a Reel first in roughly chronological order; recommendations to strangers don't depend on the clock. [INFERRED]

---

## 3. Facebook Reels

- **System card** (updated 19 Jun 2026): Facebook Reels "may be cross-app recommended content from Instagram". The predictions are almost all about watching: "how long you're likely to watch a reel", "watch a reel rather than skip past it", "watch a reel to completion", "like a reel", plus negative ones: "ask to see less content like this", "hide a reel". The most repeated signal is **"how many times the reel has been watched to completion by others"**. [OFFICIAL](https://transparency.meta.com/features/explaining-ranking/fb-reels/)
- **Unoriginal content** (July 2025): accounts that "improperly reuse someone else's videos, photos or text posts repeatedly" lose monetisation and get "reduced distribution on everything they share". "If our systems detect duplicate videos on Facebook, we will reduce the distribution of the copies." "Avoid using visible third party watermarks." But: "You can share the same content across any of your Pages or profiles." [OFFICIAL](https://creators.facebook.com/blog/combating-unoriginal-content)
- **Captions:** Meta has "found" that "captions with no links, minimal use of capital letters, and no more than five hashtags perform best." [OFFICIAL, same post; observed performance, not a stated ranking rule]
- **Engagement bait** ("comment YES", "share this with 5 friends") is demoted on Facebook and not recommended on Instagram. [OFFICIAL, see 2.4]

## 4. AI labels (Instagram + Facebook)

- "Meta may require an AI label when content has photorealistic video or **realistic-sounding audio** that was digitally created, modified or altered, including with AI." Examples that **require** a label include "**A reel narrated with a realistic AI-generated voiceover**". Example that does not: a video "created in a style resembling a cartoon". "There may be penalties for content shared without a label when it is required." [OFFICIAL, Meta help centre](https://www.meta.com/en-gb/help/artificial-intelligence/1783222608822690/)
- By that wording, our **animation** needs no label, and our **ElevenLabs voice** (Isabella, and the Mads clone) falls under the rule.
- **Decision (Mads, 30 Nov 2026): we do not switch on the AI label.** His reason: he has listened to the clone, and it stands in for his own voice only because he lacks the time and the recording equipment to record himself.
- **Risk we accept:** Meta's systems can detect AI audio and add a label themselves, and Meta says there "may be penalties" for content posted without a required label. It does not say what the penalties are. Isabella is not Mads's own voice, so his reason covers the clone Reels more clearly than the Isabella case Reels. If Account status ever shows a warning, or a Reel gets an automatic AI label, note it here and take it back to Mads.
- The caption line "Stemme: AI-version af Mads" on clone Reels stays (house rule since 30 Nov 2026).
- For reference, if the decision changes: the Instagram API has `is_ai_generated` ("a self-disclosure of AI usage in the post"). [OFFICIAL, API reference] Whether Buffer exposes it is not documented; check the composer. If it doesn't, add the label in the Instagram/Facebook app (post via Buffer's "Notify me", or edit after posting).
- A label is a disclosure, not a demotion: no official source says it reduces reach. [INFERRED for Meta; YouTube says so explicitly, see 5.4]

## 5. YouTube Shorts

### 5.1 How a Short is distributed
- Todd Sherman (Shorts product lead, Creator Insider, Aug 2023): the system tries to "find a set of people that may enjoy your video"; "the audience is the algorithm". A new channel's early views are exploratory. [PRESS: transcript quoted by OutlierKit](https://outlierkit.com/resources/youtube-shorts-algorithm/)
- Studio's Shorts analytics show **"Shown in feed"** and **"How many chose to view"** = "the percentage of times that viewers viewed your Shorts versus swiped away". This is the Shorts equivalent of Instagram's 3-second rate. [OFFICIAL, YouTube Help, quoted by OutlierKit]
- Retention reports: watch for **dips** (where people leave) and **spikes** (rewatched or shared moments). [OFFICIAL, YouTube Help](https://support.google.com/youtube/answer/12942217)

### 5.2 Views vs engaged views
- Since 31 Mar 2025 a Shorts view counts when it starts to play or replay, with no minimum. [OFFICIAL via TechCrunch](https://techcrunch.com/2025/03/26/youtube-is-changing-how-youtube-shorts-views-are-counted) Since 24 Aug 2026 that applies to all formats. An **engaged view** is "clicking to watch or watching past the initial seconds". "The vast majority of analytics remain anchored on engaged views… there's no change to recommendations." [OFFICIAL, YouTube blog, 19 Aug 2026](https://blog.youtube/inside-youtube/engaged-views-youtube-explained/)
- **Compare our Shorts on engaged views**, never on plain views.

### 5.3 Originality, reposting, frequency, metadata
- 1 Oct 2026: YouTube updated Shorts recommendations "to further prioritize original content and reduce the reach of content re-uploaded from other creators without adding anything of your own." It also warns against "minor technical edits or template-based changes simply to alter a video". [OFFICIAL, TeamYouTube](https://support.google.com/youtube/blog/470890423)
- Monetisation policy (renamed 15 Jul 2025): content must not be "mass-produced, generic, repetitive, or manipulative". Only matters once the channel is in the Partner Program, but a series that looks identical every time is the risk. [OFFICIAL](https://support.google.com/youtube/answer/1311392)
- Sherman: deleting and re-uploading a Short carries "a risk… that that gets seen as spam"; posting time is "not something that we think about optimizing for"; there is no daily quota that "unlocks" anything; hashtags: "Are they required? No, of course not." [PRESS: OutlierKit transcript]
- Titles and descriptions mainly matter for **search** and outside the feed (the feed shows no thumbnail and barely any title). [INFERRED, vidIQ; fits our own niche finding in PUBLISHING.md: nobody makes kontrolafgift Shorts, so search is open]

### 5.4 AI disclosure on YouTube
- Disclosure is required for realistic AI content that "makes a real person appear to say or do something they didn't do", alters real footage, or generates a realistic scene that didn't happen. Animation and a non-person narrator voice are not on that list. "Disclosing AI content alone won't limit a video's audience." [OFFICIAL](https://support.google.com/youtube/answer/14328491)
- For the **Mads voice clone**, Mads wrote or approved the words and stands behind them, so it isn't "something they didn't do". **Decision (Mads, 30 Nov 2026): AI use = No.** Isabella narrating an animation is not on YouTube's list either.

---

## 6. What our own numbers say [OUR DATA]

Instagram, read 30 Nov 2026 ~22:10 CET via Windsor (cached):

| Reel | Age | Views | Reach | Avg watch | Skipped in 3 s | Sends per reach | Saves per reach |
|---|---|---|---|---|---|---|---|
| 3D Reel 1 "Kender du det?" (37 s) | ~28 h | 7,348 | 5,799 | 21.7 s (58 %) | 33.7 % | 39 / 5,799 = **0.67 %** | 0.29 % |
| Reel 3 "Kortlæseren" (38 s) | ~3 h | 2,410 | 1,735 | 19.4 s (51 %) | 30.6 % | 2 / 1,735 = 0.12 % | 0.23 % |
| Drawn Reel 2, silent (29 s) | 5 days | 337 | 254 | 14.1 s | 52.5 % | 0 | 0 |

- The voiced 3D Reels have 7-22x the reach of the silent drawn one. That fits the system card: the "under 3 seconds" prediction and sound-on viewing both moved.
- Reel 1's sends per reach are much higher than Reel 3's so far. Reel 1 is the everyday "it happened to me" situation (late app check-in); that is what people send to a friend. Re-read Reel 3 at 24 h before concluding.
- A third of viewers still leave in the first 3 seconds. That is our biggest single loss and the signal Instagram names first.
- These are two Reels. Treat every pattern as a guess until we have ten.

---

## 7. Changes for Afgiftsklage

Checked against our rules: honest, no promise of a win, no clickbait, 1-3 hashtags, about 1 Reel a day, animated only.

**Do now** (item 1 is a recorded decision, not an action)
1. **AI label: decided against (Mads, 30 Nov 2026).** No AI label on Instagram, Facebook or YouTube. Keep the caption line "Stemme: AI-version af Mads" on clone Reels. Check Account status now and then, and bring any warning or automatic AI label back to Mads (risk in section 4).
2. **Judge the first 2 seconds on their own.** First frame = the stake, already moving, with the amount and company on screen (Instagram measures "skipped within two seconds"). No logo, title card or slow camera move first. This is already the story rule; the system card is the reason.
3. **Make it worth sending, never ask for it.** The send is the strongest signal for reaching strangers. What gets sent: the everyday situation someone recognises in a friend ("he always checks in on the platform") plus a rule they didn't know. **No share bait** ("send til 5 venner", "kommentér BREV"): Meta demotes engagement bait and it clashes with our tone.
4. **Cut dead seconds.** Completion is compared with Reels of the same length, and Facebook ranks almost entirely on completion. Keep 28-35 s only while every second earns its place; keep the end card short (about 1.5 s) or fold "afgiftsklage.dk" into the last spoken line.
5. **On YouTube, compare Shorts on engaged views and "viewed vs swiped away"**, not views. Update the PUBLISHING.md results table that way.

**Try (one experiment at a time)**
6. **Trial Reels for hooks.** NOT AVAILABLE YET: Mads found no Trial toggle on @afgiftsklage on 30 Nov 2026 (Instagram rolls it out to "eligible" professional accounts; check again each month). Once the Trial toggle shows in the Instagram app: post a Reel's alternative opening as a Trial Reel with auto-share, and compare its 24-72 h numbers with the normal post. Use it for new formats too (the Mads-voice explainers) before they reach followers. Buffer can schedule trials. Never post two identical files; the trial must differ in the hook.
7. **Facebook captions without the link.** Meta found link-free captions perform best. Test putting afgiftsklage.dk in the first comment on Facebook instead of the caption for two weeks, then compare.
8. **Search words in caption and on screen.** First caption line: the plain words people search ("kontrolafgift", "Rejsekort-appen", "check ind", "metro"). Helps Instagram/Google search and YouTube search, where our niche is empty. Hashtags stay 1-3 (they help categorise, not reach).
9. **A reason to follow.** Instagram predicts follows from "followers the author received through the reel". A consistent series identity ("en rigtig sag fra Ankenævnet") and a calm last line about what we do give strangers a reason to follow. No follower-bait.

**Keep / don't bother**
10. **Originality: keep everything self-made.** No visible third-party watermarks (no TikTok/CapCut/stock marks). When a shelved Reel is reposted (Reel 4 next year), re-cut it: new opening and a new voice line, not the same file. On YouTube, never delete and re-upload a Short that flopped; make a new one.
11. **Vary the series.** All three platforms are suspicious of "template-based" or "mass-produced" output. Our rules already vary vehicle, company and case; also vary camera, opening shot and music so no two Reels look like the same template.
12. **Stay practical, not political.** Instagram doesn't recommend political content "related to laws… or social topics" to people who haven't opted in. Keep Reels on "what the rule says and what happened in this case", not attacks on politicians or calls for law changes. [INFERRED: transport rules are probably not "political", but don't drift there]
13. **Cadence and time:** about 1 Reel a day is supported by Mosseri's "more posting, more reach". The time of day barely matters to recommendations; keep 19:00 for routine. Scheduling via Buffer does not cost reach.
14. **Cross-posting:** posting the same video as separate Instagram and Facebook Reels via Buffer is allowed ("share the same content across any of your Pages or profiles"). Facebook can also recommend Instagram Reels cross-app.
15. **Comments:** "how likely you are to comment" is a ranking prediction, so quick, real replies help keep a thread going. Keep the comment-reply rules as they are (no spam replies, angry ones to Mads first). A pinned comment that says we're independent of DSB/Movia answers the most common question once.
16. **Danish niche:** the pools are small. Meta uses "time viewers from your country spent on this reel", so the Danish audience is our test group, and a good Danish result is 1,000-10,000 views, not millions (see PUBLISHING.md). Don't chase #denmark/#copenhagen tourist tags.

---

## 8. What to measure and when

For each Reel, read these at about **+3 h, +24 h and +72 h** after posting (Trial Reels: +24 h and +72 h, matching Instagram's windows). Hourly reads after the first day mostly measure noise, Windsor's data is cached on the trial plan, and YouTube data lags 1-2 days.

| Platform | Read | Why |
|---|---|---|
| Instagram | views, reach, skipped in 3 s (or View rate), average watch time, **sends per reach**, likes per reach, saves, follows from the Reel | The signals Instagram names (sections 2.1-2.2) |
| Facebook | 3-second views, average watch, retention curve, completion | The FB card ranks on completion |
| YouTube | engaged views, "viewed vs swiped away", average % viewed, retention dips | Section 5 |
| All | Account status / any "not recommendable" warning | Section 2.4 |

Log each read in PUBLISHING.md's results table, and compare Reels of similar length at the same age.

---

## 9. Sources read (30 Nov 2026)
- Meta Transparency Center: [Instagram Reels Chaining system card](https://transparency.meta.com/features/explaining-ranking/ig-reels-chaining/) (upd. 11 Nov 2025), [Facebook Reels system card](https://transparency.meta.com/features/explaining-ranking/fb-reels/) (upd. 19 Jun 2026)
- Instagram creators blog: [Helping creators of all sizes break through](https://creators.instagram.com/blog/helping-creators-of-all-sizes-break-through) (26 Feb 2025), [Recommendations and originality](https://creators.instagram.com/blog/recommendations-and-originality) (30 Apr 2024), [Trial Reels](https://creators.instagram.com/blog/instagram-trial-reels) (10 Dec 2024)
- Facebook for Creators: [Combating unoriginal content](https://creators.facebook.com/blog/combating-unoriginal-content) (14 Jul 2025)
- Meta help: [How to identify AI content](https://www.meta.com/en-gb/help/artificial-intelligence/1783222608822690/); Instagram API [IG User Media](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)
- YouTube: [Engaged views explained](https://blog.youtube/inside-youtube/engaged-views-youtube-explained/) (19 Aug 2026), [Prioritizing original content on Shorts](https://support.google.com/youtube/blog/470890423) (1 Oct 2026), [Monetization policies](https://support.google.com/youtube/answer/1311392), [GenAI disclosure](https://support.google.com/youtube/answer/14328491), [Content tab analytics](https://support.google.com/youtube/answer/12942217)
- Press/secondary: [Social Media Today on Mosseri's signals](https://www.socialmediatoday.com/news/instagram-shares-algorithm-insights-2025/738034/) (22 Jan 2025), [SMT on the hashtag cap](https://www.socialmediatoday.com/news/instagrams-implementing-new-limits-on-hashtag-use/808309/) (18 Dec 2025), [PetaPixel on 2026 originality](https://petapixel.com/2026/04/30/new-instagram-policies-target-reposted-content/), [TechCrunch on Shorts views](https://techcrunch.com/2025/03/26/youtube-is-changing-how-youtube-shorts-views-are-counted), [OutlierKit transcript of Todd Sherman](https://outlierkit.com/resources/youtube-shorts-algorithm/), [RouteNote on Mosseri's frequency Reel](https://routenote.com/blog/how-often-you-should-post-on-instagram/), [Buffer frequency study](https://buffer.com/library/how-often-to-post-on-instagram/), [Buffer help: scheduling Reels and Trial Reels](https://support.buffer.com/article/657-scheduling-instagram-posts-and-reels), [Planoly on scheduling and reach](https://planoly.com/blog/does-scheduling-your-posts-affect-your-post-reach)
- Not used: guru "secret algorithm" posts, and anything we couldn't trace to a platform statement or data.
