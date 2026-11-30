#!/usr/bin/env python3
"""Premios individuales reales de los jugadores que están en el juego → src/data/world/awards_real.json

· Balón de Oro (año de la gala), Bota de Oro europea (año en que acaba la temporada) y Trofeo Yashin al mejor portero
  (en el juego, «Guante de Oro»). Datos hasta 2026: Balón de Oro y Bota de Oro 2026, Harry Kane; Yashin 2026, Unai Simón.
· Cada jugador se busca por nombre y fecha de nacimiento (hay muchos «Luis Suárez» o «Emiliano Martínez»).
"""
import json, os, unicodedata, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
W = json.load(open(os.path.join(ROOT, 'src/data/world/world.json'), encoding='utf-8'))
F = W['playerFields']; ix = {k: i for i, k in enumerate(F)}

def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

# nombre(s) posibles, fecha de nacimiento, premios
REAL = [
    (['Lionel Messi'], '1987-06-24', {'bdo': [2009, 2010, 2011, 2012, 2015, 2019, 2021, 2023], 'bota': [2010, 2012, 2013, 2017, 2018, 2019]}),
    (['Cristiano Ronaldo'], '1985-02-05', {'bdo': [2008, 2013, 2014, 2016, 2017], 'bota': [2008, 2011, 2014, 2015]}),
    (['Luka Modrić', 'Luka Modric'], '1985-09-09', {'bdo': [2018]}),
    (['Karim Benzema'], '1987-12-19', {'bdo': [2022]}),
    (['Rodri', 'Rodrigo Hernández', 'Rodri Hernández'], '1996-06-22', {'bdo': [2024]}),
    (['Ousmane Dembélé', 'Ousmane Dembele'], '1997-05-15', {'bdo': [2025]}),
    (['Harry Kane'], '1993-07-28', {'bdo': [2026], 'bota': [2024, 2026]}),
    (['Luis Suárez', 'Luis Suarez'], '1987-01-24', {'bota': [2014, 2016]}),
    (['Ciro Immobile'], '1990-02-20', {'bota': [2020]}),
    (['Robert Lewandowski'], '1988-08-21', {'bota': [2021, 2022]}),
    (['Erling Haaland', 'Erling Braut Haaland'], '2000-07-21', {'bota': [2023]}),
    (['Kylian Mbappé', 'Kylian Mbappe'], '1998-12-20', {'bota': [2025]}),
    (['Alisson', 'Alisson Becker'], '1992-10-02', {'guante': [2019]}),
    (['Gianluigi Donnarumma'], '1999-02-25', {'guante': [2021, 2025]}),
    (['Thibaut Courtois'], '1992-05-11', {'guante': [2022]}),
    (['Emiliano Martínez', 'Emiliano Martinez'], '1992-09-02', {'guante': [2023, 2024]}),
    (['Unai Simón', 'Unai Simon'], '1997-06-11', {'guante': [2026]}),
]
byname = {}
for p in W['players']:
    byname.setdefault(norm(p[ix['name']]), []).append(p)
out, miss = {}, []
for names, birth, aw in REAL:
    cands = [p for n in names for p in byname.get(norm(n), [])]
    exact = [p for p in cands if str(p[ix['birth']])[:10] == birth]
    same_year = [p for p in cands if str(p[ix['birth']])[:4] == birth[:4]]
    pick = (exact or same_year or [])
    if not pick:
        miss.append(names[0]); continue
    p = max(pick, key=lambda r: r[ix['ovr']])
    out[str(p[ix['id']])] = {k: v for k, v in aw.items()}
    print(f"{names[0]:22s} → {p[ix['id']]} ({p[ix['name']]}, {p[ix['birth']]}, media {p[ix['ovr']]})")
dst = os.path.join(ROOT, 'src/data/world/awards_real.json')
json.dump({'v': 1, 'players': out}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('sin encontrar:', miss, '·', dst)
