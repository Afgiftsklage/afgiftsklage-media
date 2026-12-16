# script.py : the 14 lines of Reel 21, as shown in the captions and as sent to the voice (numbers spelled out).
# One list, imported by tools/fake_vo.py (placeholder timing before the take exists) and tools/edit_vo.py.
# pause = the pause AFTER the line in the edit (seconds): a directing decision, set per line.
LINES = [
    # shown                                                              spoken                                                                                  pause
    ('Dit Rejsekort ligger på skrivebordet. Det ender med 950 kr.',      'Dit Rejsekort ligger på skrivebordet. Det ender med ni hundrede og halvtreds kroner.', 2.60),   # 16 Dec: room for the rewind (pull out, she leaves without the card, push back to the card)
    ('Du skal med toget fra Aalborg til Hobro.',                         'Du skal med toget fra Aalborg til Hobro.',                                            0.12),
    ('Men i pungen har du det forkerte kort.',                           'Men i pungen har du det forkerte kort.',                                              0.15),
    ('Det rigtige ligger på skrivebordet.',                              'Det rigtige ligger på skrivebordet.',                                                 0.20),
    ('Og der er kø ved automaten.',                                      'Og der er kø ved automaten.',                                                         0.15),
    ('Så du stiger på og vil købe billetten i appen.',                   'Så du stiger på og vil købe billetten i appen.',                                      0.20),
    ('Konduktøren når frem først.',                                      'Konduktøren når frem først.',                                                         0.15),
    ('750 kr. i kontrolafgift.',                                         'Syv hundrede og halvtreds kroner i kontrolafgift.',                                   0.32),
    ('Du klager. DSB siger nej.',                                        'Du klager. DSB siger nej.',                                                           0.15),
    ('Du venter med at betale. Så kommer 2 rykkere på 100 kr.',          'Du venter med at betale. Så kommer to rykkere på hundrede kroner.',                   0.30),
    ('Ankenævnet for Bus, Tog og Metro lod alle 950 kr. stå.',           'Ankenævnet for Bus, Tog og Metro lod alle ni hundrede og halvtreds kroner stå.',      0.35),
    ('Billetten skal være købt, før du stiger på. Også når du vil betale.', 'Billetten skal være købt, før du stiger på. Også når du vil betale.',            0.20),
    ('Billetten først. Så toget.',                                       'Billetten først. Så toget.',                                                          0.25),
    ('Send den til den, der altid når toget i sidste sekund.',           'Send den til den, der altid når toget i sidste sekund.',                              0.60),
]
