# REEL-CRAFT.md: how a Reel is written, directed and judged

Lessons from the Instagram Reels Mads sent on 29-30 Nov 2026, in our own words.
[PIPELINE-3D.md](PIPELINE-3D.md) says how a Reel is built. This file covers what goes in it and how to tell if it worked.
The honesty rules in PIPELINE-3D.md still come first.

## 1. Script

- Write with the **content-principles** skill by Remy Gaskell: <https://github.com/aiwithremy/content-principles>.
  It has no licence file, so it is not copied into this public repo. A private copy with our house rules added
  is in the project files at `skills/content-principles/SKILL.md`.
- The core test: **does line 1 make the viewer want line 2?** Then line 2 for line 3, and so on.
- Specific beats vague: a case number, an amount, a date, a rule number. **Every number must come from a checked
  source** (the checked Ankenævnet spreadsheet, the aktindsigt answers, the travel rules). Never round up or invent one.
- The first useful fact lands by 5-10 seconds. Cut any line that doesn't serve what the hook promised.
- Never promise a win. If a type of case usually loses, the Reel says so.

## 2. Hook

- Write **5 opening lines** for every Reel and pick the best. Keep the runner-up for a Trial Reel test (section 5).
- **Layer the hook.** Start plain and add true layers: the specific thing, a real number, real proof, the time it takes.
  For example:
  1. "Sådan klager du over en kontrolafgift"
  2. "Sådan klager du over en kontrolafgift fra DSB"
  3. "I 2025 endte 64 % af klagerne over DSB's egne kontrolafgifter med, at afgiften blev annulleret eller sat ned."
  The 64 % covers everyone who complained, not one person's chance. The Reel has to say that.

## 3. Direction brief (before any animating)

Give direction, not a description. Write a short brief per Reel:

- the look and the palette (vary it between batches)
- **the one moment** and the second it lands
- anticipation, release, settle; smear frames and animating on twos where they suit
- where the eye goes, and the empty space around it
- whether it loops
- a list of what to avoid

## 4. Cuts: keep the eye where it was

Each new shot starts with its main subject **where the viewer was looking at the end of the last shot**: the same spot
on screen. In Blender, frame the camera so the phone, card reader or inspector sits there. Remotion text appears there too.
(A check could project the subject into each camera with `bpy_extras.object_utils.world_to_camera_view`. Not built yet.)

## 5. Testing: Trial Reels

Instagram Trial Reels are shown only to people who don't follow the account. Post two versions of one Reel with
different openings, then keep the one that holds people longer. Public posts still need Mads's yes. One yes can cover
a weekly batch.

## 6. Reading the stats: four checks in order

1. **Reach**: were we seen? (views)
2. **Hook**: did people stop scrolling? (the first 3 seconds)
3. **Retention**: did they stay? (average watch time, the retention curve)
4. **Conversion**: did they act? (profile visits, link clicks)

Fix the first check that fails. Reel 2 failed at 2-3: half the Facebook viewers were gone by 6 seconds.

## 7. Tools from Reels: verdicts

| Tool or tip | Verdict |
|---|---|
| Higgsfield Virality Predictor (`higgsfield-ai/skills`) | Skip. Paid credits, accuracy unpublished, 15 s clips only, trains on uploads, bundles AI-video tools. |
| Brism (faceless long-form plugin) | Skip. Only handed out by DM, no public code to check. |
| content-principles skill | **Use** (section 1). |
| "Studio" (science_in_8bit) | Skip the product. The direction idea is kept (section 3). |
| apple-design skill (`emilkowalski/skills`) | Not needed now. Read its typography and reduced-motion parts at the next site polish. |
| Copy a foreign creator's top videos | No. That's copying someone else's work. |
| "Zero usage": have Claude write scripts for repeated jobs | Yes, we already do. Skip the mass-posting model. |
| Daily posting, hashtags, posting time | Matter less than quality. Keep 1-3 hashtags and 5 Reels a week while quality holds. |
