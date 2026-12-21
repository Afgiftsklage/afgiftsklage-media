# chunks.py : the script of Reel "Klag selv" (v2, Mads yes 21 Dec 2026), one entry per spoken chunk, in film order.
# key, shown (caption, digits), spoken (what Isabella read in the one take), pause AFTER the chunk in the edit (s).
CHUNKS = [
    ('hook1', 'Scanneren bipper rødt.',                         'Scanneren bipper rødt.', 0.12),
    ('hook2', '1.000 kr.',                                      'Tusind kroner.', 0.45),
    ('ask',   'Kan jeg ikke bare klage selv?',                  'Kan jeg ikke bare klage selv?', 0.40),
    ('jo',    'Jo, gratis.',                                    'Jo, gratis.', 0.35),
    ('men',   'Men den første klage er din bedste chance.',     'Men den første klage er din bedste chance.', 0.55),
    ('grid',  'Hos Ankenævnet fik kun 6 af 253 medhold.',       'Hos Ankenævnet fik kun seks af to hundrede og treoghalvtreds medhold.', 0.50),
    ('what',  'Så hvad skal der stå i den?',                    'Så hvad skal der stå i den?', 0.35),
    ('site1', 'På afgiftsklage.dk',                             'På afgiftsklage.dk', 0.30),
    ('site2', 'holder vi din sag op mod dem alle.',             'holder vi din sag op mod dem alle.', 0.45),
    ('free',  'Gratis. Også når svaret er nej.',                'Gratis. Også når svaret er nej.', 0.50),
    ('buy',   'Er den værd at klage over, får du brevet for 49 kr.', 'Er den værd at klage over, får du brevet for niogfyrre kroner.', 0.30),
    ('rules', 'Med de regler, der passer, og klar til formularen.', 'Med de regler, der passer, og klar til formularen.', 0.55),
    ('send',  'Send den til en, der lige har fået en.',         'Send den til en, der lige har fået en.', 2.60),   # end card hold
]
TAKE1_TEXT = {}
