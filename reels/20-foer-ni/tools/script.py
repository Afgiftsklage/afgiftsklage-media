# script.py : the Reel 20 script in one place. key, shown text (captions), spoken text (what Isabella reads), pause after (s).
# Read by tools/fake_vo.py (placeholder timing before the take exists) and tools/edit_vo.py (the real take).
LINES = [
    ('hook1',  '1.000 kr. for ét stop med bussen.',                     'Tusind kroner for ét stop med bussen.', 0.18),
    ('hook2',  'Og kortet var betalt.',                                 'Og kortet var betalt.', 0.40),
    ('board',  'Du stiger på bussen en torsdag morgen.',                'Du stiger på bussen en torsdag morgen.', 0.25),
    ('sit',    'Du har dit pensionistkort, og du sætter dig.',          'Du har dit pensionistkort, og du sætter dig.', 0.45),
    ('ctrl',   'Så stiger kontrollen på. Klokken er 08:25.',            'Så stiger kontrollen på. Klokken er otte femogtyve.', 0.30),
    ('look',   'Kortet er betalt. Men se, hvad der står nederst.',      'Kortet er betalt. Men se, hvad der står nederst.', 0.35),
    ('rule',   'Ikke gyldig hverdage kl. 7-9.',                         'Ikke gyldig hverdage klokken syv til ni.', 0.55),
    ('fine',   '1.000 kr. i kontrolafgift.',                            'Tusind kroner i kontrolafgift.', 0.40),
    ('klage',  'Du klager. Du er ny med bus, og du kørte kun ét stop.', 'Du klager. Du er ny med bus, og du kørte kun ét stop.', 0.30),
    ('naevn',  'Klagenævnet, der afgør klager over kontrolafgifter, siger: Det ændrer ikke noget.', 'Klagenævnet, der afgør klager over kontrolafgifter, siger: Det ændrer ikke noget.', 0.25),
    ('lost',   'I den rigtige sag tabte hun.',                          'I den rigtige sag tabte hun.', 0.50),
    ('tip',    'Kører du før 9 på en hverdag, så køb en billet til turen.', 'Kører du før ni på en hverdag, så køb en billet til turen.', 0.30),
    ('send',   'Send den til mormor, der altid tager den tidlige bus.', 'Send den til mormor, der altid tager den tidlige bus.', 0.80),
]
