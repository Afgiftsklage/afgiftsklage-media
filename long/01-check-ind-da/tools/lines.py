# lines.py : script.md -> vo/lines.json. One entry per SENTENCE (the subtitle unit), with the text as shown (digits)
# and as spoken (number words), its chapter, and whether it ends a script line or a chapter (sets the pause).
import json, re
REP = [('punkt 2.4.3','punkt to, fire, tre'),('punkt 2.4.2','punkt to, fire, to'),('Punkt 2.7.1','Punkt to, syv, et'),('Punkt 2.6','Punkt to, seks'),('Punkt 2.4.1','Punkt to, fire, et'),('Punkt 2.7.5','Punkt to, syv, fem'),('Punkt 2.7.6','Punkt to, syv, seks'),('Punkt 16','Punkt seksten'),
('1.000 til 125 kroner','tusind til hundrede og femogtyve kroner'),('1.000 kroner','tusind kroner'),('750 kroner','syv hundrede og halvtreds kroner'),('125 kroner','hundrede og femogtyve kroner'),('160 kroner','hundrede og tres kroner'),
('I 63 af de 216','I treogtres af de to hundrede og seksten'),('I 62 af','I toogtres af'),('12 af de 63','Tolv af de treogtres'),('5 af 216','fem af to hundrede og seksten'),
('41 sekunder','enogfyrre sekunder'),('16-årig','sekstenårig'),('8 sekunder','otte sekunder'),('4 sekunder','fire sekunder'),
('I 11 afgørelser','I elleve afgørelser'),('alle 11','alle elleve'),('I 29 af','I niogtyve af'),('I 15 afgørelser','I femten afgørelser'),('ned i 2.','ned i to.'),('I 14 afgørelser','I fjorten afgørelser'),('alle 14','alle fjorten'),('inden 14 dage','inden fjorten dage'),('de 14 dage','de fjorten dage'),('op til 6 gange','op til seks gange'),('I 22 afgørelser','I toogtyve afgørelser'),('alle 22','alle toogtyve'),
('39 procent','niogtredive procent'),('64 procent','fireogtres procent'),('i 2025','i tyve femogtyve'),('fx at','for eksempel at'),('"Starter"','Starter')]
t = open('script.md').read()
body = t[t.index('## 1. Reglen'):t.index('**On screen at the end')]
out = []; ch = 0; title = ''
PROTECT = [('2.4.3', '2§4§3'), ('2.4.2', '2§4§2'), ('2.4.1', '2§4§1'), ('2.7.1', '2§7§1'), ('2.7.5', '2§7§5'), ('2.7.6', '2§7§6'), ('2.6', '2§6'), ('1.000', '1§000'), ('afgiftsklage.dk', 'afgiftsklage§dk')]
for raw in body.split('\n'):
    if raw.startswith('## '):
        m = re.match(r'## (\d+)\. (.*)', raw); ch = int(m.group(1)); title = m.group(2)
        if out: out[-1]['end'] = 'chapter'
        continue
    l = raw.replace('**NYT** ', '').strip()
    if not l: continue
    for a, b in PROTECT: l = l.replace(a, b)
    sents = [s.strip().replace('§', '.') for s in re.split(r'(?<=[.?!])\s+', l) if s.strip()]
    for i, s in enumerate(sents):
        sp = s
        for a, b in REP: sp = sp.replace(a, b)
        assert not re.search(r'\d', sp), sp
        out.append({'key': f'c{ch}_{len([o for o in out if o["ch"] == ch]) + 1}', 'ch': ch, 'title': title, 'shown': s, 'spoken': sp, 'end': 'line' if i == len(sents) - 1 else 'sent'})
out[-1]['end'] = 'last'
json.dump(out, open('vo/lines.json', 'w'), ensure_ascii=False, indent=1)
print(len(out), 'sentences,', len({o['ch'] for o in out}), 'chapters,', sum(len(o['spoken'].split()) for o in out), 'spoken words')
for o in out[:6]: print(o['key'], o['end'], '|', o['shown'])
