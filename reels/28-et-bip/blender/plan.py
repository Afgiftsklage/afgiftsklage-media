# reels/28-et-bip/blender/plan.py: the clock, the places and the camera of Reel 28 "Ét bip for lidt" (Ankenævnet 26-0362,
# FynBus / Odense Letbane, 1.000 kr., upheld 3-2). Plain python (no Blender): block.py (the plain-box draft) and the
# final shots.py both read it, so the draft shows the camera and the timing the final gets.
#   python3 plan.py        prints the camera check
# The line times are ESTIMATES (beats.py, Mads Pro 3.45 words/s) until vo/vo.json exists.
import json, math, os, sys
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
import cam
F = cam.F; FPS = 30
LINES = [  # key, start, end, spoken, card on screen
 ('hook', 0.0, 1.7, 'Ét bip for lidt. Tusind kroner.', '1 bip for lidt: 1.000 kr.'),
 ('board', 2.0, 4.6, 'Du checker ind og stiger på letbanen i Odense.', 'Checket ind'),
 ('change', 4.9, 6.7, 'Ved Albani Torv skal du skifte.', 'Skift: Albani Torv, kl. 10.19'),
 ('tap', 7.0, 9.0, 'Du holder kortet op til læseren. Bip.', 'Bip'),
 ('old', 9.3, 11.6, 'På det gamle Rejsekort var ét bip nok.', 'Før: 1 bip ved skift'),
 ('new', 11.9, 14.0, 'Men Basiskortet har lige checket dig ud.', 'Nu: checket ud'),
 ('insp', 14.3, 16.0, 'Fem minutter senere står kontrolløren der.', 'Kl. 10.24: ikke checket ind'),
 ('board1', 16.3, 17.5, 'Manden klagede til Ankenævnet.', 'FynBus: 1.000 kr.'),
 ('vote', 17.8, 19.8, 'To ville droppe afgiften. Tre ville ikke.', '3 mod 2: han skal betale'),
 ('price', 20.1, 22.7, 'Et bip mere havde ikke kostet en krone ekstra.', 'Rejsen: 17,25 kr. uanset'),
 ('tip', 23.0, 25.9, 'Så når du skifter: check ud, og check ind igen.', 'Ud. Og ind igen.'),
 ('send', 26.2, 28.8, 'Send den til en, der kun bipper én gang.', '')]
DUR = 31.3
C = dict(hookBeep=0.45, boardTap=2.25, boardWalk=2.75, tapBeep=8.65, oldBeep=11.0, toNew=11.65, newBeep=13.0,
         red=14.75, green=18.15, redv=19.0, trip=20.2, tip1=24.35, tip2=25.45, go=26.4, end=28.8)
# ---- places (metres; z 0 = rail top). Track A runs to +x, track B (the opposite direction) to -x.
PT, FL = 0.30, 0.35                      # platform top, tram floor
TY = {'A': 0.0, 'B': 3.4}; HALF = 1.325   # track centres, half the tram's width
RA = (3.0, -3.2); RB = (-4.0, 6.6)        # the readers; A looks to -y, B to +y (away from their own track)
SCR_Z = PT + 1.30; RING_Z = PT + 1.155    # the reader's screen and card ring
GAP = 0.46      # old stand to new reader in the dark set: close enough that the move between them never shows an empty frame
DARK = (0.0, 200.0); CAR = (0.0, -200.0); TAB = (0.0, 300.0); MAP = (0.0, 400.0)
sA = (RA[0], RA[1] - 0.06, SCR_Z); sB = (RB[0], RB[1] + 0.06, SCR_Z)
def d_(x, y, z): return (DARK[0] + x, DARK[1] + y, z)
def c_(x, y, z): return (CAR[0] + x, CAR[1] + y, z)
def t_(x, y, z): return (TAB[0] + x, TAB[1] + y, z)
def m_(x, y, z): return (MAP[0] + x, MAP[1] + y, z)
SEG = [('hook', 0.0, 2.0), ('board', 2.0, 4.9), ('change', 4.9, 7.0), ('tap', 7.0, 9.3), ('oldnew', 9.3, 14.3),
       ('insp', 14.3, 16.3), ('vote', 16.3, 20.1), ('price', 20.1, 23.0), ('tip', 23.0, 26.2), ('send', 26.2, DUR)]
_s = {k: (a, b) for k, a, b in SEG}
OLD_S, NEW_S = d_(0, -0.06, 1.24), d_(GAP, -0.06, SCR_Z - PT)
def S(k, place, preset, subj): a, b = _s[k]; return cam.seg(place, a, b, preset, name=k, subject=subj)
CAMS = [
 S('hook', 'albani', cam.push(F((2.74, -3.98, 1.72), (3.03, -3.2, 1.50), 42, 2.8, sA, 0.1), F((2.80, -3.86, 1.70), (3.02, -3.2, 1.52), 42, 2.8, sA, 0.1)), sA),
 S('board', 'vesterbro', cam.push(F((-0.4, -7.4, 1.75), (3.7, -2.4, 1.30), 32, 5.6, sA, 0.2), F((0.1, -6.7, 1.75), (4.4, -2.2, 1.40), 32, 5.6, sA, 0.2)), (3.6, -3.6, 1.4)),
 S('change', 'albani', cam.truck(F((-33.0, -8.0, 8.6), (-17.0, 2.0, 0.2), 32, 8.0, (-20.2, 2, 1), 0.1), F((-32.0, -5.6, 7.9), (-17.0, 2.6, 0.4), 32, 8.0, (-20.2, 2, 1), 0.1)), (-20.2, 2.0, 1.2)),
 S('tap', 'platformB', cam.push(F((-4.72, 8.35, 2.10), (-4.0, 6.4, 1.55), 38, 4.0, sB, 0.15), F((-4.52, 7.95, 2.00), (-4.0, 6.5, 1.56), 40, 4.0, sB, 0.12)), sB),
 S('oldnew', 'dark', cam.handover(F(d_(0.0, -1.25, 1.42), d_(0, 0, 1.16), 45, 3.5, OLD_S, 0.08), F(d_(GAP, -1.15, 1.42), d_(GAP, 0, 1.20), 45, 3.5, NEW_S, 0.08), t0=C['toNew'] - 9.3, t1=C['toNew'] - 9.3 + 0.8), OLD_S),
 S('insp', 'tram', cam.push(F(c_(-0.95, -0.42, 1.98), c_(0.55, 0.02, 1.42), 32, 4.0, c_(0.42, 0, 1.4), 0.2), F(c_(-0.70, -0.36, 1.92), c_(0.50, 0.02, 1.42), 34, 4.0, c_(0.42, 0, 1.4), 0.2)), c_(0.36, 0.0, 1.40)),
 S('vote', 'table', cam.push(F(t_(-0.10, -0.46, 0.72), t_(0, 0.055, 0.0), 40, 4.0, t_(0, 0, 0), 0.05), F(t_(0.0, -0.42, 0.70), t_(0, 0.03, 0.0), 40, 4.0, t_(0, -0.05, 0), 0.05)), t_(0, 0.05, 0)),
 S('price', 'map', cam.truck(F(m_(-0.40, -1.55, 1.30), m_(0, -0.06, 0.0), 42, 5.6, m_(0, 0, 0), 0.05), F(m_(0.28, -1.50, 1.36), m_(0, 0.04, 0.0), 42, 5.6, m_(0, 0.1, 0), 0.05)), m_(0, 0.0, 0)),
 S('tip', 'albani', cam.push(F((4.65, -4.75, 1.80), (2.95, -3.45, 1.50), 38, 4.0, sA, 0.15), F((4.25, -4.55, 1.74), (2.95, -3.42, 1.52), 40, 4.0, sA, 0.12)), sA),
 S('send', 'albani_end', cam.pull(F((2.2, -5.2, 1.70), (3.0, -2.8, 1.52), 35, 5.6, sA, 0.15), F((0.6, -9.2, 2.30), (3.2, -1.6, 2.15), 30, 5.6, sA, 0.15), t1=4.2), sA)]
if __name__ == '__main__':
    print(cam.check(CAMS))
    for s in CAMS:
        for p, t in (('first', s.a), ('last', s.b - 1e-3)): print(s.name, p, [round(float(v), 2) for v in (cam.project(s(t), s.subject) or (9, 9))[:2]])
