# reels/28-et-bip/blender/plan.py: the clock, the places and the camera of Reel 28 "Ét bip for lidt" (Ankenævnet 26-0362,
# FynBus / Odense Letbane, 1.000 kr., upheld 3-2). Plain python (no Blender): block.py (the plain-box draft) and the
# final shots.py both read it, so the draft shows the camera and the timing the final gets.
#   python3 plan.py        prints the camera check
# The line times are MEASURED on the take of 1 Jan 2027 (vo/vo.json; the film starts with the sound file, no edit).
import json, math, os, sys
_D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_D, '..', '..', '..', 'pipeline3d', 'blender'))
import cam
F = cam.F; FPS = 30
LINES = [  # key, start, end, spoken, card on screen
 ('hook', 0.0, 2.03, 'Ét bip for lidt. Tusind kroner.', '1 bip for lidt: 1.000 kr.'),
 ('board', 2.57, 5.05, 'Du checker ind og stiger på letbanen i Odense.', 'Checket ind'),
 ('change', 5.49, 7.06, 'Ved Albani Torv skal du skifte.', 'Skift: Albani Torv, kl. 10.19'),
 ('tap', 7.54, 9.66, 'Du holder kortet op til læseren. Bip.', 'Bip'),
 ('old', 10.11, 12.3, 'På det gamle Rejsekort var ét bip nok.', 'Før: 1 bip ved skift'),
 ('new', 12.7, 14.64, 'Men Basiskortet har lige checket dig ud.', 'Nu: checket ud'),
 ('insp', 15.17, 17.12, 'Fem minutter senere står kontrolløren der.', 'Kl. 10.24: ikke checket ind'),
 ('price', 17.65, 20.08, 'Et bip mere havde ikke kostet en krone ekstra.', 'Rejsen: 17,25 kr. uanset'),      # before the verdict: Mads's card 30 Dec 2026
 ('board1', 20.58, 21.99, 'Manden klagede til Ankenævnet.', 'FynBus: 1.000 kr.'),
 ('vote', 22.39, 25.09, 'To ville droppe afgiften. Tre ville ikke.', '3 mod 2: han skal betale'),
 ('tip', 25.52, 28.28, 'Så når du skifter: check ud, og check ind igen.', 'Ud. Og ind igen.'),
 ('send', 28.63, 30.64, 'Send den til en, der kun bipper én gang.', '')]
DUR = 33.2
C = dict(hookBeep=0.45, boardTap=2.90, boardWalk=3.40, tapBeep=9.12, oldBeep=11.55, toNew=12.30, newBeep=13.85,
         red=15.75, trip=17.75, green=22.55, redv=24.20, tip1=26.90, tip2=27.95, go=28.7, end=30.7)
# ---- places (metres). The kit street (streets.py) with its road lowered: the pavements are the platforms (top z 0.15), the rail
# head lies 0.30 m lower. Track A runs to +x, track B (the opposite direction) to -x. (The draft block.py used other
# coordinates: it renders with the plan.py of commit 204fa24.)
PT = FL = 0.15; RAIL = PT - 0.30         # platform top = tram floor, the rail head
EDGE = 3.475                             # the platform edges, y = -EDGE and +EDGE
TY = {'A': -(EDGE - 1.55), 'B': EDGE - 1.55}      # track middles
RA = (3.0, -4.95); RB = (-4.0, 4.95)     # the readers' posts; A looks to -y, B to +y (away from their own track)
SCR_Z = PT + 1.205; RING_Z = PT + 1.095  # middle of the yellow box's screen and its card mark (albani.reader)
SIDE, NEAR = 0.36, 0.30                  # where he stands: the reader this far to his right and ahead
MA = (RA[0] - SIDE, RA[1] - NEAR); MB = (RB[0] + SIDE, RB[1] + NEAR)
DOOR_A = MA[0]; ROOT_A = DOOR_A + 2.95   # tram A stops with a door straight ahead of him
ROOT_B = MB[0] - 2.95                    # tram B (turned round): its door at +2.95 - 2 x 2.95 in the world is ahead of him
CROSS = -21.8                            # x of the crossing between the platforms
GAP = 0.46      # old stand to new reader in the dark set: close enough that the move between them never shows an empty frame
DARK = (0.0, 200.0); CAR = (0.0, -200.0); TAB = (0.0, 300.0); MAP = (0.0, 400.0); CF = 0.45      # CF: the carriage floor
sA = (RA[0], RA[1] - 0.027, SCR_Z); sB = (RB[0], RB[1] + 0.027, SCR_Z)
def d_(x, y, z): return (DARK[0] + x, DARK[1] + y, z)
def c_(x, y, z): return (CAR[0] + x, CAR[1] + y, CF + z)
def t_(x, y, z): return (TAB[0] + x, TAB[1] + y, z)
def m_(x, y, z): return (MAP[0] + x, MAP[1] + y, z)
SEG = [('hook', 0.0, 2.5), ('board', 2.5, 5.4), ('change', 5.4, 7.4), ('tap', 7.4, 10.0), ('oldnew', 10.0, 15.1),
       ('insp', 15.1, 17.6), ('price', 17.6, 20.5), ('vote', 20.5, 25.4), ('tip', 25.4, 28.5), ('send', 28.5, DUR)]
_s = {k: (a, b) for k, a, b in SEG}
OLD_S, NEW_S = d_(0, 0.0, 1.20), d_(GAP, 0.0, 1.205)
def S(k, place, preset, subj): a, b = _s[k]; return cam.seg(place, a, b, preset, name=k, subject=subj)
def A_(x, y, z): return (RA[0] + x, RA[1] + y, PT + z)      # from reader A's foot
def B_(x, y, z): return (RB[0] + x, RB[1] + y, PT + z)
IN = (1.34, -0.30)                       # where the two stand in the carriage: clear of the poles at x 0 and 2.4
def i_(x, y, z): return c_(IN[0] + x, IN[1] + y, z)
TERM = i_(0.26, 0.04, 1.36); EYE = i_(-0.55, 0.02, 1.62)     # the inspector's terminal, the man's eyes (tuned on stills)
CAMS = [
 S('hook', 'albani', cam.push(F(A_(0.17, -0.70, 1.43), A_(-0.01, 0.0, 1.135), 40, 2.8, sA, 0.1), F(A_(0.13, -0.60, 1.39), A_(-0.01, 0.0, 1.14), 40, 2.8, sA, 0.1)), sA),
 S('board', 'vesterbro', cam.push(F(A_(1.05, -3.9, 1.62), A_(-0.36, 0.7, 1.08), 32, 5.6, sA, 0.2), F(A_(0.10, -3.05, 1.62), A_(-0.30, 1.3, 1.18), 32, 5.6, sA, 0.2)), A_(-0.2, 0.2, 1.2)),
 S('change', 'albani', cam.truck(F((-35.0, -2.6, 5.4), (-17.0, 0.4, 0.75), 36, 8.0, (CROSS, 0, 1), 0.1), F((-33.6, -2.2, 4.9), (-17.0, 0.7, 0.85), 36, 8.0, (CROSS, 0, 1), 0.1)), (CROSS, -0.5, 1.0)),
 S('tap', 'platformB', cam.push(F(B_(-0.52, 1.30, 1.62), B_(0.05, -0.05, 1.18), 38, 4.0, sB, 0.15), F(B_(-0.38, 0.98, 1.52), B_(0.04, -0.03, 1.17), 40, 4.0, sB, 0.12)), sB),
 S('oldnew', 'dark', cam.handover(F(d_(0.03, -1.25, 1.50), d_(0, 0, 1.12), 45, 3.5, OLD_S, 0.08), F(d_(GAP + 0.03, -1.15, 1.50), d_(GAP, 0, 1.15), 45, 3.5, NEW_S, 0.08), t0=C['toNew'] - _s['oldnew'][0], t1=C['toNew'] - _s['oldnew'][0] + 0.8), OLD_S),
 S('insp', 'tram', cam.push(F(i_(0.64, 0.03, 1.67), i_(-0.55, 0.05, 1.42), 30, 9.0, TERM, 0.12), F(i_(0.58, 0.02, 1.66), i_(-0.55, 0.05, 1.44), 31, 9.0, TERM, 0.12)), TERM),
 S('price', 'map', cam.truck(F(m_(-0.10, -1.55, 1.40), m_(0, 0.02, 0.0), 42, 8.0, m_(0, 0, 0), 0.05), F(m_(0.16, -1.50, 1.42), m_(0, 0.08, 0.0), 42, 8.0, m_(0, 0.1, 0), 0.05)), m_(0, 0.0, 0)),
 S('vote', 'table', cam.push(F(t_(-0.08, -0.45, 0.74), t_(0, 0.050, 0.0), 40, 4.0, t_(0, 0, 0), 0.05), F(t_(0.0, -0.42, 0.70), t_(0, 0.03, 0.0), 40, 4.0, t_(0, -0.05, 0), 0.05)), t_(0, 0.05, 0)),
 S('tip', 'albani', cam.push(F(A_(0.78, -1.14, 1.58), A_(-0.09, -0.10, 1.18), 38, 4.0, sA, 0.15), F(A_(0.58, -0.92, 1.50), A_(-0.07, -0.06, 1.17), 40, 4.0, sA, 0.12)), sA),
 S('send', 'albani_end', cam.pull(F(A_(-0.42, -1.25, 1.42), A_(0.04, 0.2, 1.17), 35, 5.6, sA, 0.15), F(A_(-2.4, -4.5, 2.0), A_(0.2, 1.6, 1.75), 30, 5.6, sA, 0.15), t1=4.2), sA)]
if __name__ == '__main__':
    print(cam.check(CAMS))
    for s in CAMS:
        for p, t in (('first', s.a), ('last', s.b - 1e-3)): print(s.name, p, [round(float(v), 2) for v in (cam.project(s(t), s.subject) or (9, 9))[:2]])
