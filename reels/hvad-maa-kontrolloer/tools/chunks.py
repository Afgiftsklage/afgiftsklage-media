# chunks.py : the script of Reel "Hvad må en kontrollør?" (script A, Mads yes 22 Dec 2026 19:55 CET), one entry per
# spoken chunk, in film order.
# key, shown (caption, digits), spoken (what Isabella reads in the one take), pause AFTER the chunk in the edit (s).
CHUNKS = [
    ('hook',   'Kontrolløren vil vide, hvem du er.',                              'Kontrolløren vil vide, hvem du er.', 0.30),
    ('polit',  'Ellers ringer han til politiet, fik en mand at vide.',            'Ellers ringer han til politiet, fik en mand at vide.', 0.40),
    ('maa',    'Må han det?',                                                     'Må han det?', 0.55),
    ('saldo',  'Manden manglede penge på kortet.',                                'Manden manglede penge på kortet.', 0.45),
    ('id',     'Uden gyldig billet må kontrolløren kræve ID.',                    'Uden gyldig billet må kontrolløren kræve ID.', 0.345),   # 0.35 less what tools/fix_id.py adds to this line, so every later line keeps its time
    ('cpr',    'Siger du bare et navn, må han tjekke det i CPR-registret.',       'Siger du bare et navn, må han tjekke det i CPR-registret.', 0.35),
    ('foto',   'Dit ID og din billet må han fotografere.',                        'Dit ID og din billet må han fotografere.', 0.378),   # 0.35 plus what tools/fix_id.py takes off this line
    ('ring',   'Siger du ingenting, kan han vælge at ringe til politiet.',        'Siger du ingenting, kan han vælge at ringe til politiet.', 0.45),
    ('ja',     'Ja, det hele står i rejsereglerne.',                              'Ja, det hele står i rejsereglerne.', 0.50),
    ('afgift', 'Manden diskuterede og fik alligevel 1.000 kr. i kontrolafgift.',  'Manden diskuterede og fik alligevel tusind kroner i kontrolafgift.', 0.40),
    ('anke',   'Han klagede, og Ankenævnet gav Midttrafik ret.',                  'Han klagede, og Ankenævnet gav Midttrafik ret.', 0.45),
    ('klage',  'Er du uenig, så skriv en klage til selskabet bagefter.',          'Er du uenig, så skriv en klage til selskabet bagefter.', 0.50),
    ('send',   'Send den til onklen, der altid vil diskutere.',                   'Send den til onklen, der altid vil diskutere.', 2.60),   # end card hold
]
TAKE1_TEXT = {}
