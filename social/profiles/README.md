# Profile images (YouTube, Facebook, Instagram)

Made 22 Dec 2026 so the profiles look like the site: the front page's own 3D platform scene
(tactile paving, spotlight, the yellow example slip) with the share card's headline over it.

| File | Where it goes |
|---|---|
| `youtube-banner-2560x1440.jpg` | YouTube channel banner. Text and slip sit inside the 1546 x 423 px centre band that phones show. |
| `facebook-cover-1640x624.png` | Facebook page cover. Text and slip sit inside the centre two thirds that the phone app shows. |
| `profile-picture-A-512.png`, `-1024.png` | Profile picture everywhere: the site's own icon (`site/icon-512.png`). |

## Rebuilding

`tools/scene.js` serves a copy of the site folder (put it next to the script as `bsite/`), swaps the hero camera
numbers in `front3d.js` on the way out, hides everything but the 3D canvas and takes a still.
`tools/compose.js` lays the text over the stills with the site's Archivo font.

```
node scene.js yt-scene.png 2560 1440 6.2 0.5 0.45 0.166 0.0 -0.5
node scene.js fb-scene.png 1640 624 3.9 0.5 0.45 0.2 0.03 -0.5
node compose.js
```

Arguments after the size: camera distance, elevation, azimuth, screen shift x, screen shift y, slip yaw.
Needs Playwright. The wording is the site's share card wording; change both together.
