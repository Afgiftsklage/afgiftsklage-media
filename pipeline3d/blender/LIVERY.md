# LIVERY.md: the real colours of the transport companies (26 Dec 2026)

`livery.py` holds one colour set per company for the kit's vehicles. It is off by default: nothing imports it, and
without a call every vehicle keeps the neutral paint it had. For new videos; an approved or rendering video keeps its look.

```python
import livery
livery.use('lokaltog')      # before the vehicle is built. Trains: train.py. Buses: look=1 glbbus=1 busx=1. Metro: metrox=1
livery.for_company('GoCollective', '2026-03-01')    # ['gocollective']: the sets that fit a company on the day of the case
livery.use(None)            # the kit's own colours again
```
Only vehicles built after the call get the colours. The box train of `lkit.set_rail`, the box bus and the old metro
train do not take a set.

## The rules
1. Real colours only for the company the case is about. Any other vehicle keeps the neutral paint.
2. Never a logo, a company name, a line or fleet number, lettering, or a copied pattern (Lokaltog's yellow dots, FynBus's
   curves, Movia's green electric panes with the dot circle). Our own generic vehicle shapes, never a copy of a real one.
3. Go by the date of the case: GoCollective's trains became DSB Vores Tog on 1 September 2026.
4. Never word or stage a video so that it seems to come from the company.
5. No press photos as texture or background. DSB does not allow its press photos to be edited or put in a montage.

## The sets
| Set | Vehicle | Colours | Source |
|---|---|---|---|
| `dsb` | train | red, light grey doors, black window band | [DSB on the IC5](https://www.dsb.dk/om-dsb/presse/nyheder/nye-ic5-tog-vinder-international-designpris/) (in service from 2027); photos of the locomotives and double-deckers |
| `dsb_stog` | train | red, white doors | photos, railorama.dk |
| `dsb_ic3` | train | silver grey, blue window band, black front | photo of 25 May 2026, railorama.dk |
| `lokaltog` | train | white, yellow cab | [lokaltog.dk](https://lokaltog.dk) |
| `lokaltog_roed` | train | white and grey, red cab | photos on lokaltog.dk of some trains on Zealand |
| `gocollective` | train | turquoise, cream cab | photo of 29 Aug 2026, railorama.dk |
| `vorestog` | train | white, dark blue window band | [vorestog.dk](https://vorestog.dk/nyheder/velkommen-i-vores-tog/) |
| `metro` | metro | white, dark windows | photo of 1 Mar 2026, railorama.dk |
| `movia` | bus | RAL 1028 | [Movia's contract A23, requirement 4.2.27](https://www.moviatrafik.dk/media/r4pnhkk3/samlet-version-af-kontrakt-og-kontraktbilag-a23x.pdf) |
| `midttrafik_by`, `midttrafik_regional` | bus | RAL 1005, RAL 5012 | [Midttrafik's bus design manual, Jan 2026](https://www.midttrafik.dk/media/36563/designmanual_busser_2026_01.pdf) |
| `fynbus` | bus | bright green, white front and rear | photos, myldretid.dk |
| `sydtrafik_by`, `sydtrafik_regional` | bus | yellow, dark blue | photos, myldretid.dk |
| `nt` | bus | off-white, light blue roof, thin yellow line | [TV2 Nord on the 2019 design](https://www.tv2nord.dk/nordjylland/makeover-busser-og-tog-i-nordjylland-far-nye-farver-og-indretning) |

- The RAL codes are the companies' own; their screen values come from [a RAL table](https://www.w3schools.com/colors/colors_ral.asp).
  Every other colour is judged by eye from photos, so it is close, not exact.
- Lokaltog is not green, and has no single look: its lines differ, and a dotted test design is planned for the battery
  trains ([kollektivtrafik.dk](https://www.kollektivtrafik.dk/lokaltog-med-nyt-design-koerer-foerst-paa-lolland/2121)).
  Green is the light rail in Greater Copenhagen
  ([sn.dk, 2019](https://www.sn.dk/art1935993/lyngby-taarbaek-kommune/gule-busser-roede-s-tog-og-en-hvid-metro-letbanen-faar-groenne-tog/)).
- Light rail: colours in `livery.TRAMS`, the vehicle is `tram.py` (TRAM.md). NT's trains and Midtjyske Jernbaner have no set yet.

## Why colours are fine and logos are not (read by us, not by a lawyer)
- A colour can be a trademark, but rarely is on its own: the EU court says a single colour normally cannot tell companies
  apart and that colours should stay free for others, unless long use has made it a sign of one company
  ([Libertel, C-104/01](https://www.ippt.eu/sites/default/files/2003/IPPT20030506_ECJ_Libertel.pdf)).
- The owner of a mark can stop others from using it for goods and services where people may be confused, or where a
  well-known mark is exploited or harmed (varemærkeloven § 4). Naming the company to talk about the company's own service
  is allowed when it is done fairly (§ 10) ([LBK 88 of 29 Jan 2019](https://www.retsinformation.dk/eli/lta/2019/88/pdf)).
- Markedsføringsloven § 22 forbids using other companies' business marks
  ([law 426 of 2017](https://www.retsinformation.dk/eli/lta/2017/426/pdf)).
- The shape of a train and a drawn pattern can be protected as a design, and since the EU reform of 2025 that covers
  digital pictures and animation too, with exceptions for referring to the product and for comment and critique
  ([EU summary](https://eur-lex.europa.eu/EN/legal-content/summary/european-union-designs.html)). Hence rule 2.
- NOT checked: whether DSB or another company has registered a colour as a trademark. The registers could not be searched
  from here. The rules above are chosen so that they hold either way as far as we can judge.

## Test
`test/livery_test.py -- <out> all 75 32` renders every set in the same daylight; `-- <out> check` renders nothing and
exits 1 on a fault. The vehicle tests take a set through the environment: `AFK_LIVERY=movia`.
New style keys, both off by default: `nose` in `train.py` (the cab in its own paint) and `zones` in `busx.py` (a roof,
front or line in another paint, by place).
