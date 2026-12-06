# Website renders (afgiftsklage.dk), site 41 and later

Blender jobs for the website. They run on the PC "madsifr" as **filler jobs**, only when the PC render-queue thread hands
over the turn. Nothing here is deployed from the PC: a cloud thread turns the results into site files, and Mads deploys.

| Folder | Job | Brief |
|---|---|---|
| `w1-materials/` | W1: seamless concrete paving texture set (colour, roughness, normal) for the live three.js front page and the W2 stills | [PC-BRIEF-W1-W2.md](PC-BRIEF-W1-W2.md) |
| `w2-stills/` | W2: 13 page stills (4 guides, Om, buying flow, each wide + phone, plus the share card picture) | [PC-BRIEF-W1-W2.md](PC-BRIEF-W1-W2.md) |

Run order: W1 first (W2 uses its textures), then W2.

**Obsolete since site 41 (6 Dec 2026):** the koncept 40 slip hero and the pre-rendered 3D scroll story (branch
`claude/project-thread-u9buh8`). The front page now draws its slip and its story live in three.js, so neither is needed.
