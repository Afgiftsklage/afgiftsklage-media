# chunks.py : the script of Reel 22, one entry per spoken chunk (a sentence or a short phrase), in film order.
# key, shown (caption, digits), spoken (what Isabella reads), pause AFTER the chunk in the edit (s, a directing choice).
# Used by tools/edit_vo.py (the real take) and tools/placeholder_vo.py (estimated times, to build picture before the voice exists).
CHUNKS = [
    ('hook1', '500 kr. i kontrolafgift.',                       'Fem hundrede kroner i kontrolafgift.', 0.15),
    ('hook2', 'For ét barn under 12.',                          'For ét barn under tolv.', 0.60),
    ('set1',  'Din datter skal lege med to venner.',            'Din datter skal lege med to venner.', 0.18),
    ('set2',  'I tager bussen.',                                'I tager bussen.', 0.45),
    ('tap1',  'Du checker dit Rejsekort ind.',                  'Du checker dit Rejsekort ind.', 0.15),
    ('tap2',  'Én voksen.',                                     'Én voksen.', 0.45),
    ('think', 'Tre børn under 12 kører gratis, tænker du.',     'Tre børn under tolv kører gratis, tænker du.', 0.80),
    ('ctrl',  'Ved samme stoppested stiger kontrollen på.',     'Ved samme stoppested stiger kontrollen på.', 0.50),
    ('rule1', 'En voksen må tage to børn under 12 med gratis.', 'En voksen må tage to børn under tolv med gratis.', 0.25),
    ('rule2', 'Ikke tre.',                                      'Ikke tre.', 0.65),
    ('slip1', 'Det tredje barn skal have billet.',              'Det tredje barn skal have billet.', 0.20),
    ('slip2', 'Afgiften får du.',                               'Afgiften får du.', 0.55),
    ('pay1',  'Du vil betale med det samme.',                   'Du vil betale med det samme.', 0.20),
    ('pay2',  'For sent.',                                      'For sent.', 0.60),
    ('klage', 'Du klager til klagenævnet for bus, tog og metro.', 'Du klager til klagenævnet for bus, tog og metro.', 0.40),
    ('lose1', 'Du taber.',                                      'Du taber.', 0.25),
    ('lose2', 'Det er lige meget, at det var en fejl.',         'Det er lige meget, at det var en fejl.', 0.60),
    ('tip1',  'Tre børn med?',                                  'Tre børn med?', 0.25),
    ('tip2',  'Bed chaufføren checke et barn ekstra ind.',      'Bed chaufføren checke et barn ekstra ind.', 0.50),
    ('send',  'Send den til den, der altid henter hele flokken.', 'Send den til den, der altid henter hele flokken.', 0.90),
]
