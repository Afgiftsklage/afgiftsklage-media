# chunks.py : the script of Reel 22, one entry per spoken chunk (a sentence or a short phrase), in film order.
# key, shown (caption, digits), spoken (what Isabella reads), pause AFTER the chunk in the edit (s, a directing choice).
# Used by tools/edit_vo.py (the real take) and tools/placeholder_vo.py (estimated times, to build picture before the voice exists).
CHUNKS = [
    ('hook1', 'Du har tre børn med i bussen.',                  'Du har tre børn med i bussen.', 0.15, 3),   # 22 Dec 2026, Mads yes: open on the moment, not a bare amount; take 3
    ('hook2', 'Det ender med 500 kr.',                          'Det ender med fem hundrede kroner.', 0.60, 3),
    ('set1',  'Din datter skal lege med to venner.',            'Din datter skal lege med to venner.', 0.18),
    ('set2',  'I tager bussen.',                                'I tager bussen.', 0.45),
    ('tap1',  'Du checker dit kort ind.',                       'Du checker dit kort ind.', 0.15, 2),   # 17 Dec: plastic Rejsekort ended 29 Jun 2026; take 2
    ('tap2',  'Én voksen.',                                     'Én voksen.', 0.45, 2),
    ('think', 'Tre børn under 12 kører gratis, tænker du.',     'Tre børn under tolv kører gratis, tænker du.', 0.80),
    ('ctrl',  'Ved samme stoppested stiger kontrollen på.',     'Ved samme stoppested stiger kontrollen på.', 0.50),
    ('rule1', 'En voksen må tage to børn under 12 med gratis.', 'En voksen må tage to børn under tolv med gratis.', 0.25),
    ('rule2', 'Ikke tre.',                                      'Ikke tre.', 0.65),
    ('slip1', 'Det tredje barn skal have billet.',              'Det tredje barn skal have billet.', 0.20),
    ('slip2', 'Afgiften får du.',                               'Afgiften får du.', 0.55),
    ('pay1',  'Du vil betale med det samme.',                   'Du vil betale med det samme.', 0.20),
    ('pay2',  'For sent.',                                      'For sent.', 0.60),
    ('klage', 'Du klager til Ankenævnet for Bus, Tog og Metro.', 'Du klager til Ankenævnet for Bus, Tog og Metro.', 0.40, 2),   # the board's real name
    ('lose1', 'Du taber.',                                      'Du taber.', 0.25),
    ('lose2', 'Det er lige meget, at det var en fejl.',         'Det er lige meget, at det var en fejl.', 0.60),
    ('tip1',  'Tre børn med?',                                  'Tre børn med?', 0.25, 2),
    ('tip2',  'Check det tredje barn ind, før du checker dig selv ind.', 'Check det tredje barn ind, før du checker dig selv ind.', 0.50, 2),   # Basiskort: add extra travellers yourself at the checkpoint, before your own check-in
    ('send',  'Send den til den, der altid henter hele flokken.', 'Send den til den, der altid henter hele flokken.', 0.90),
]
# what take 1 (3 Dec) says in the chunks take 2 replaced: edit_vo.py still aligns take 1 against these, so the
# kept chunks' edges stay where they were (the old words are cut away, never used)
TAKE1_TEXT = {'hook1': 'Fem hundrede kroner i kontrolafgift.', 'hook2': 'For ét barn under tolv.', 'tap1': 'Du checker dit Rejsekort ind.', 'tap2': 'Én voksen.', 'klage': 'Du klager til klagenævnet for bus, tog og metro.',
              'tip1': 'Tre børn med?', 'tip2': 'Bed chaufføren checke et barn ekstra ind.'}
