#!/usr/bin/env python3
"""Selecciones nacionales del juego → src/data/world/nations.json

· Una selección por cada nacionalidad con al menos 16 jugadores en el mundo del juego (para poder convocar un equipo).
· Código FIFA, confederación y nombre en español; Rusia no (suspendida por la UEFA y la FIFA).
· Palmarés real de los grandes títulos: Mundial, Eurocopa, Copa América, Copa Africana, Copa Asiática, Copa Oro,
  Liga de Naciones (UEFA y CONCACAF) y Copa Confederaciones (hasta noviembre de 2026: Mundial 2026, España; Copa
  Africana 2025, Senegal tras el fallo del TAS).
"""
import json, os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
W = json.load(open(os.path.join(ROOT, 'src/data/world/world.json'), encoding='utf-8'))
F = W['playerFields']; ix = {k: i for i, k in enumerate(F)}
NT_BASE = 30_000_000
MIN_PLAYERS = 16

CONF = {}
for c, flags in {
    'UEFA': 'al ad am at az by be ba bg hr cy cz dk gb-eng ee fo fi fr ge de gi gr hu is ie il it kz xk lv li lt lu mt md me nl mk gb-nir no pl pt ro sm gb-sct rs sk si es se ch tr ua gb-wls',
    'CONMEBOL': 'ar bo br cl co ec py pe uy ve',
    'CONCACAF': 'ai ag aw bs bb bz bm bq vg ca ky cr cu cw dm do sv gf gd gp gt gy ht hn jm mq mx ms ni pa pr kn lc mf vc sx sr tt tc us vi',
    'CAF': 'dz ao bj bw bf bi cm cv cf td km cg cd ci dj eg gq er sz et ga gm gh gn gw ke ls lr ly mg mw ml mr mu ma mz na ne ng rw st sn sc sl so za ss sd tz tg tn ug zm zw re yt',
    'AFC': 'af au bh bd bt bn kh cn gu hk in id ir iq jp jo kp kr kw kg la lb mo my mv mn mm np om pk ps ph qa sa sg lk sy tj th tl tm ae uz vn ye',
    'OFC': 'as ck fj nc nz pg ws sb pf to vu',
}.items():
    for f in flags.split():
        CONF[f] = c
NOT_FIFA = {'gf', 'gp', 'mq', 'bq', 'mf', 'sx', 're', 'yt'}  # selecciones de la CONCACAF/CAF que no juegan el Mundial
SUSPENDED = {'ru', 'by'} & {'ru'}

# Códigos FIFA (los que no coinciden con el ISO 3166-1 alfa-3)
FIFA = {
    'gb-eng': 'ENG', 'gb-sct': 'SCO', 'gb-wls': 'WAL', 'gb-nir': 'NIR', 'de': 'GER', 'nl': 'NED', 'pt': 'POR', 'ch': 'SUI', 'hr': 'CRO',
    'dk': 'DEN', 'gr': 'GRE', 'bg': 'BUL', 'si': 'SVN', 'sk': 'SVK', 'rs': 'SRB', 'ro': 'ROU', 'lv': 'LVA', 'lt': 'LTU', 'ie': 'IRL',
    'xk': 'KVX', 'me': 'MNE', 'mk': 'MKD', 'ba': 'BIH', 'by': 'BLR', 'md': 'MDA', 'ge': 'GEO', 'am': 'ARM', 'az': 'AZE', 'kz': 'KAZ',
    'is': 'ISL', 'fo': 'FRO', 'ad': 'AND', 'sm': 'SMR', 'mt': 'MLT', 'cy': 'CYP', 'ee': 'EST', 'li': 'LIE', 'gi': 'GIB', 'lu': 'LUX',
    'ua': 'UKR', 'cz': 'CZE', 'at': 'AUT', 'be': 'BEL', 'fi': 'FIN', 'se': 'SWE', 'no': 'NOR', 'pl': 'POL', 'hu': 'HUN', 'al': 'ALB',
    'tr': 'TUR', 'it': 'ITA', 'fr': 'FRA', 'es': 'ESP', 'il': 'ISR',
    'ar': 'ARG', 'bo': 'BOL', 'br': 'BRA', 'cl': 'CHI', 'co': 'COL', 'ec': 'ECU', 'py': 'PAR', 'pe': 'PER', 'uy': 'URU', 've': 'VEN',
    'us': 'USA', 'mx': 'MEX', 'ca': 'CAN', 'cr': 'CRC', 'hn': 'HON', 'sv': 'SLV', 'gt': 'GUA', 'pa': 'PAN', 'jm': 'JAM', 'ht': 'HAI',
    'tt': 'TRI', 'cw': 'CUW', 'sr': 'SUR', 'ni': 'NCA', 'gd': 'GRN', 'cu': 'CUB', 'do': 'DOM', 'gp': 'GLP', 'mq': 'MTQ', 'gf': 'GUF',
    'bz': 'BLZ', 'gy': 'GUY', 'pr': 'PUR', 'bm': 'BER', 'aw': 'ARU', 'bs': 'BAH', 'bb': 'BRB', 'lc': 'LCA', 'vc': 'VIN', 'kn': 'SKN',
    'ag': 'ATG', 'dm': 'DMA', 'ky': 'CAY', 'vg': 'VGB', 'tc': 'TCA', 'ms': 'MSR', 'ai': 'AIA', 'vi': 'VIR', 'bq': 'BOE', 'sx': 'SMN', 'mf': 'SMA',
    'ma': 'MAR', 'dz': 'ALG', 'tn': 'TUN', 'eg': 'EGY', 'sn': 'SEN', 'ci': 'CIV', 'ng': 'NGA', 'gh': 'GHA', 'cm': 'CMR', 'ml': 'MLI',
    'bf': 'BFA', 'gn': 'GUI', 'cd': 'COD', 'cg': 'CGO', 'za': 'RSA', 'cv': 'CPV', 'gm': 'GAM', 'gw': 'GNB', 'ga': 'GAB', 'bj': 'BEN',
    'tg': 'TOG', 'sl': 'SLE', 'lr': 'LBR', 'mr': 'MTN', 'ne': 'NIG', 'td': 'CHA', 'cf': 'CTA', 'gq': 'EQG', 'ao': 'ANG', 'zm': 'ZAM',
    'zw': 'ZIM', 'mz': 'MOZ', 'mg': 'MAD', 'na': 'NAM', 'bw': 'BOT', 'ke': 'KEN', 'tz': 'TAN', 'ug': 'UGA', 'rw': 'RWA', 'bi': 'BDI',
    'et': 'ETH', 'sd': 'SDN', 'ss': 'SSD', 'so': 'SOM', 'dj': 'DJI', 'er': 'ERI', 'ly': 'LBY', 'km': 'COM', 'mu': 'MRI', 'sc': 'SEY',
    'st': 'STP', 'ls': 'LES', 'sz': 'SWZ', 'mw': 'MWI',
    'jp': 'JPN', 'kr': 'KOR', 'kp': 'PRK', 'cn': 'CHN', 'au': 'AUS', 'ir': 'IRN', 'iq': 'IRQ', 'sa': 'KSA', 'qa': 'QAT', 'ae': 'UAE',
    'uz': 'UZB', 'jo': 'JOR', 'om': 'OMA', 'bh': 'BHR', 'kw': 'KUW', 'sy': 'SYR', 'lb': 'LBN', 'ps': 'PLE', 'ye': 'YEM', 'th': 'THA',
    'vn': 'VIE', 'id': 'IDN', 'my': 'MAS', 'sg': 'SGP', 'ph': 'PHI', 'in': 'IND', 'hk': 'HKG', 'kg': 'KGZ', 'tj': 'TJK', 'tm': 'TKM',
    'af': 'AFG', 'bd': 'BAN', 'np': 'NEP', 'mm': 'MYA', 'kh': 'CAM', 'la': 'LAO', 'mn': 'MGL', 'lk': 'SRI', 'mv': 'MDV', 'tl': 'TLS',
    'mo': 'MAC', 'gu': 'GUM', 'bn': 'BRU', 'bt': 'BHU',
    'nz': 'NZL', 'fj': 'FIJ', 'pg': 'PNG', 'sb': 'SOL', 'nc': 'NCL', 'vu': 'VAN', 'pf': 'TAH', 'ws': 'SAM', 'to': 'TGA', 'ck': 'COK', 'as': 'ASA',
}
# Nombres en español (si no, el del país en el juego o la nacionalidad más frecuente de sus jugadores)
NAME = {'gb-eng': 'Inglaterra', 'gb-sct': 'Escocia', 'gb-wls': 'Gales', 'gb-nir': 'Irlanda del Norte', 'us': 'Estados Unidos', 'nl': 'Países Bajos',
        'cd': 'RD Congo', 'cg': 'Congo', 'ci': 'Costa de Marfil', 'kr': 'Corea del Sur', 'kp': 'Corea del Norte', 'cz': 'Chequia', 'tr': 'Turquía',
        'sy': 'Siria', 'do': 'República Dominicana', 'cv': 'Cabo Verde', 'sr': 'Surinam', 'km': 'Comoras', 'ne': 'Níger', 'ps': 'Palestina',
        'ie': 'Irlanda', 'mk': 'Macedonia del Norte', 'ba': 'Bosnia y Herzegovina', 'ae': 'Emiratos Árabes Unidos', 'sa': 'Arabia Saudí',
        'bm': 'Bermudas', 'la': 'Laos', 'gp': 'Guadalupe', 'mq': 'Martinica', 'gf': 'Guayana Francesa', 'xk': 'Kosovo', 'tt': 'Trinidad y Tobago'}
# Palmarés real (años)
HON = {
    'wc': {'br': [1958, 1962, 1970, 1994, 2002], 'de': [1954, 1974, 1990, 2014], 'it': [1934, 1938, 1982, 2006], 'ar': [1978, 1986, 2022],
           'fr': [1998, 2018], 'uy': [1930, 1950], 'gb-eng': [1966], 'es': [2010, 2026]},
    'euro': {'de': [1972, 1980, 1996], 'es': [1964, 2008, 2012, 2024], 'it': [1968, 2020], 'fr': [1984, 2000], 'pt': [2016], 'nl': [1988],
             'dk': [1992], 'gr': [2004], 'cz': [1976]},
    'ca': {'ar': [1921, 1925, 1927, 1929, 1937, 1941, 1945, 1946, 1947, 1955, 1957, 1959, 1991, 1993, 2021, 2024],
           'uy': [1916, 1917, 1920, 1923, 1924, 1926, 1935, 1942, 1956, 1959, 1967, 1983, 1987, 1995, 2011],
           'br': [1919, 1922, 1949, 1989, 1997, 1999, 2004, 2007, 2019], 'py': [1953, 1979], 'cl': [2015, 2016], 'pe': [1939, 1975], 'co': [2001], 'bo': [1963]},
    'afcon': {'eg': [1957, 1959, 1986, 1998, 2006, 2008, 2010], 'cm': [1984, 1988, 2000, 2002, 2017], 'gh': [1963, 1965, 1978, 1982],
              'ng': [1980, 1994, 2013], 'ci': [1992, 2015, 2023], 'dz': [1990, 2019], 'sn': [2021, 2025], 'ma': [1976], 'cd': [1968, 1974],
              'za': [1996], 'tn': [2004], 'zm': [2012], 'sd': [1970], 'cg': [1972], 'et': [1962]},
    'asian': {'jp': [1992, 2000, 2004, 2011], 'sa': [1984, 1988, 1996], 'ir': [1968, 1972, 1976], 'kr': [1956, 1960], 'qa': [2019, 2023],
              'au': [2015], 'iq': [2007], 'kw': [1980]},
    'gold': {'mx': [1965, 1971, 1977, 1993, 1996, 1998, 2003, 2009, 2011, 2015, 2019, 2023, 2025], 'us': [1991, 2002, 2005, 2007, 2013, 2017, 2021],
             'ca': [1985, 2000], 'cr': [1963, 1969, 1989], 'ht': [1973], 'hn': [1981], 'gt': [1967]},
    'unl': {'pt': [2019, 2025], 'fr': [2021], 'es': [2023]},
    'cnl': {'us': [2020, 2023, 2024], 'mx': [2025]},
    'conf': {'br': [1997, 2005, 2009, 2013], 'fr': [2001, 2003], 'mx': [1999], 'ar': [1992], 'dk': [1995], 'de': [2017]},
}

country_by_flag = {v['flag']: (k, v) for k, v in W['countries'].items()}
by = defaultdict(list)
names = defaultdict(Counter)
for p in W['players']:
    f = p[ix['flag']]
    by[f].append(p[ix['ovr']])
    names[f][p[ix['nat']]] += 1
nations = []
for f in sorted(by):
    if f in SUSPENDED or f not in CONF:
        continue
    if len(by[f]) < MIN_PLAYERS:
        continue
    code = FIFA.get(f) or f.upper()
    cc = country_by_flag.get(f)
    name = NAME.get(f) or (cc[1]['name'] if cc else names[f].most_common(1)[0][0])
    top = sorted(by[f], reverse=True)[:23]
    hon = {k: v[f] for k, v in HON.items() if f in v}
    nations.append({'flag': f, 'code': code, 'name': name, 'conf': CONF[f], 'country': cc[0] if cc else None, 'fifa': f not in NOT_FIFA,
                    'n': len(by[f]), 'top': round(sum(top) / len(top), 1), **({'hon': hon} if hon else {})})
nations.sort(key=lambda x: x['flag'])
for i, n in enumerate(nations):
    n['id'] = NT_BASE + i + 1
dst = os.path.join(ROOT, 'src/data/world/nations.json')
json.dump({'v': 1, 'base': NT_BASE, 'nations': nations}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
cnt = Counter(n['conf'] for n in nations)
print(f'{len(nations)} selecciones · {dict(cnt)} · {os.path.getsize(dst) // 1024} KB')
print('con palmarés:', sum(1 for n in nations if n.get('hon')), '· sin selección (pocos jugadores) de los grandes:', [f for f in ['et', 'kw', 'cg', 'sd', 'cz'] if f not in {n['flag'] for n in nations}])
print('mejores:', [(n['code'], n['top']) for n in sorted(nations, key=lambda x: -x['top'])[:12]])
