# chunks.py : the script of Reel "Kortet i skuffen" (v1, Mads yes 22 Dec 2026), one entry per spoken chunk, in film order.
# key, shown (caption, digits), spoken (what Isabella read in the one take), pause AFTER the chunk in the edit (s).
CHUNKS = [
    ('hook',   'Ligger dit gamle Rejsekort stadig i skuffen?',   'Ligger dit gamle Rejsekort stadig i skuffen?', 0.45),
    ('penge',  'Så kan der være penge på det.',                  'Så kan der være penge på det.', 0.50),
    ('vend',   'Vend det om.',                                   'Vend det om.', 0.70),                              # the hand turns the card
    ('kort',   'Er der et Danmarkskort bagpå?',                  'Er der et Danmarkskort bagpå?', 0.45),
    ('anonym', 'Så er det anonymt,',                             'Så er det anonymt,', 0.15),
    ('selv',   'og pengene kommer ikke af sig selv.',            'og pengene kommer ikke af sig selv.', 0.50),
    ('mio',    'I november lå der 128 millioner på de kort.',    'I november lå der hundrede og otteogtyve millioner på de kort.', 0.60),
    ('frist',  'Hent dem senest den 29. juni 2027.',             'Hent dem senest den niogtyvende juni, tyve syvogtyve.', 0.50),
    ('ellers', 'Ellers går de til trafikselskaberne.',           'Ellers går de til trafikselskaberne.', 0.50),
    ('smidt',  'Og er kortet smidt ud,',                         'Og er kortet smidt ud,', 0.15),
    ('faa',    'kan du ikke få dem.',                            'kan du ikke få dem.', 0.50),
    ('endnu',  'Har du det endnu,',                              'Har du det endnu,', 0.12),
    ('net',    'så søg på nettet.',                              'så søg på nettet.', 0.50),
    ('med',    'Eller tag det med, fem steder i landet.',        'Eller tag det med, fem steder i landet.', 0.50),
    ('send',   'Send den til en, der aldrig rydder op i skuffen.', 'Send den til en, der aldrig rydder op i skuffen.', 2.60),   # drawer shuts, end card
]
TAKE1_TEXT = {}
