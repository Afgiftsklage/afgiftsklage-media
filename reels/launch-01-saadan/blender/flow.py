# reels/launch-01-saadan/blender/flow.py: the phone flow of showcase v2 (Mads 11 Dec 2026: "it should be a human doing
# it, with actual taps", "the buying itself goes too fast ... make it slower, and more realistic").
# One source of truth for shots.py (finger, screens) and tools/make_screens.py (the scroll frames). Screens are site
# 48c (the launch build) captured at phone size (414 x 874 css, 2x = 828 x 1748 px) by the capture script in the
# project files (social/launch-2026-12/tools/cap48c.mjs). Every screen change is caused by a visible tap or a finger
# scroll, at a human pace: the finger hovers 0.4-0.8 s before each tap, about 1.3-1.6 s per step (ui-motion-film rules).
# Times are seconds on the voice take re-spaced for v2 (../vo/vo.json, 38.6 s).
import math
FPS = 30
W_PX, H_PX = 828, 1748                 # a phone screenshot

# taps: (time of touch, screen x px, screen y px, what) on the screen that shows just before the tap
TAPS = [(6.55, 413, 816, 'front: "Tjek min sag gratis"'),          # "gratis" 6.07-6.83
        (8.05, 330, 960, 'start: "Hurtig klage"'),
        (9.45, 238, 564, 'company: "DSB eller S-tog"'),
        (11.05, 414, 342, 'reasons: "Appen frøs, eller der var dårligt net"'),   # "tryk" 11.16
        (12.55, 413, 1180, 'summary: "Få min gratis vurdering"'),
        (18.55, 414, 1047, 'assessment end: "Jeg tager chancen (49 kr.)"'),
        (22.75, 99, 876, 'passer end: tick "Det passer"'),
        (23.40, 99, 960, 'tick "Jeg accepterer handelsbetingelserne"'),
        (24.05, 99, 1155, 'tick "Jeg vil have brevet, før fortrydelsesfristen"'),
        (24.95, 414, 1440, 'pay: "Betal 49 kr."'),
        (27.75, 229, 1141, 'letter: "Kopiér brevet"')]                # "kopierer" 27.4-27.92
# finger scrolls: (touch time, screen key prefix, full-page capture, scroll distance px, first, last screen)
SCROLLS = [(16.85, 'a', 'full-assessment.png', 1192, 'phone.assess', 'phone.assessend'),
           (21.00, 'p', 'full-passer.png', 1852, 'phone.passer', 'phone.passerend'),
           (25.95, 's', 'full-letter.png', 1376, 'phone.letter', 'phone.copy')]
TD, TM, KM = 0.30, 0.90, 4.5            # drag (finger on the glass), momentum after release, momentum decay (1/s)
SCROLL_LEN = TD + TM
TOUCH_V = 0.80                          # the finger lands at 80 % down the screen, a little right of centre
TOUCH_U = 0.60

# what shows when (screen keys = tex/<key>.png); a tap's screen change lands 0.15 s after the touch
SCREENS = [(0.0, 'phone.000'), (4.30, 'phone.front'), (6.70, 'phone.start'), (8.20, 'phone.company'),
           (9.60, 'phone.reasons'), (11.20, 'phone.summary'), (12.70, 'phone.assess'),
           (18.70, 'phone.passer'), (22.90, 'phone.tick1'), (23.55, 'phone.tick2'), (24.20, 'phone.tick3'),
           (25.15, 'phone.letter'), (27.90, 'phone.copied')]

def scroll_px(s, D):
    """content offset (px) s seconds after the finger lands: it drags (accelerating, the content moves with the pad),
    lets go at TD and the page glides on, slowing down, to exactly D at TD + TM (velocity matches at release)"""
    if s <= 0: return 0.0
    q = 1 - math.exp(-KM * TM)
    a = D / (TD * TD + 2 * TD * q / KM)
    if s <= TD: return a * s * s
    pd = a * TD * TD
    if s >= TD + TM: return float(D)
    return pd + (D - pd) * (1 - math.exp(-KM * (s - TD))) / q
def drag_px(D):
    """how far the finger itself moves on the glass (= the content during the drag)"""
    return scroll_px(TD, D)

def scroll_frames(i):
    """the video frames of scroll i that get their own cut image"""
    t0 = SCROLLS[i][0]
    return range(int(math.floor(t0 * FPS)) + 1, int(math.ceil((t0 + SCROLL_LEN) * FPS)) + 1)

def screen_key(t):
    for i, (t0, pre, _, D, first, last) in enumerate(SCROLLS):
        if t0 < t < t0 + SCROLL_LEN:
            f = int(t * FPS + 1e-6)                  # floor: one image through the whole motion-blur shutter
            fr = scroll_frames(i)
            if f < fr[0]: return first
            return 'phone.%s%04d' % (pre, min(f, fr[-1]))
        if t0 + SCROLL_LEN <= t and (i + 1 == len(SCROLLS) or t < SCROLLS[i + 1][0]):
            # after a scroll, until the next tap's screen: the scrolled end view
            nxt = min([a for a, _ in SCREENS if a > t0] + [1e9])
            if t < nxt: return last
    k = SCREENS[0][1]
    for t0, key in SCREENS:
        if t >= t0: k = key
    return k
