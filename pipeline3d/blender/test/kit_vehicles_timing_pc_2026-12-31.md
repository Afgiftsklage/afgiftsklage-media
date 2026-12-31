# GPU timing of the new kit vehicles and places (PC "madsifr", 31 Dec 2026, media main 02c6c7a)
17 of 17 jobs ran, all on OPTIX. Blender 5.3.0, RTX 3060 Ti, driver 621.47, 1080x1920, 256 samples. Idle video memory 1,508 MB.

| job | view | off s | on s | change | peak MB off / on |
|---|---|---|---|---|---|
| bus-day | door2m | 13.4 | 14.9 | +11 % | 4267 / 4267 |
| bus-day | side | 8.9 | 9.6 | +8 % | 4267 / 4267 |
| bus-night | door2m | 15.4 | 16.5 | +7 % | 4267 / 4267 |
| bus-night | rear34 | 11.3 | 12.7 | +12 % | 4267 / 4267 |
| street-night | wait | 13.4 | 14.5 | +8 % | 4269 / 4283 |
| street-night | door | 8.8 | 10.6 | +20 % | 4269 / 4283 |
| street-day | wait | 12.3 | 12.9 | +5 % | 4269 / 4331 |
| street-day | door | 7.4 | 8.6 | +16 % | 4269 / 4331 |
| street-night, really lit fronts | wait | - | 22.3 | +54 % vs street-night on | - / 4341 |
| street-night, really lit fronts | door | - | 21.6 | +104 % vs street-night on | - / 4341 |
| halt-town | r21 | 12.7 | 18.4 | +45 % | 4413 / 4417 |
| halt-town | along | 9.6 | 17.2 | +79 % | 4413 / 4417 |
| hall | person | 16.5 | 19.8 | +20 % | 4213 / 4245 |
| hall | along | 14.6 | 19.0 | +30 % | 4213 / 4245 |
| metro | door_open | 15.4 | 18.6 | +21 % | 4247 / 4215 |
| metro | in_sit | 9.4 | 15.1 | +61 % | 4247 / 4215 |
| train | door | 12.0 | 14.6 | +22 % | 3917 / 3919 |
| train | open | 13.2 | 14.7 | +12 % | 3917 / 3919 |

- Memory is no problem (peak 4,417 MB of 8 GB). Lit fronts (sx_matte=0) work on OPTIX, but take 1.5 to 2 times as long.
- Seen on a small contact sheet only, worth a closer look at full size: street "day" stills very dark; bus sign in bus-day side unreadable; strong white glare on the bus roof at night; a white panel at the bus window in bus-night rear34.
- Stills and logs: OneDrive Afgiftsklage/Video/kit-vehicles-timing-2026-12-23.
