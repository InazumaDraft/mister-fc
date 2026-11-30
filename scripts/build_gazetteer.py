#!/usr/bin/env python3
"""Nomenclátor compacto (GeoNames cities1000) de los países con ligas por grupos regionales.

  python3 build_gazetteer.py   → scripts/gazetteer.json  {país: {nombre normalizado: [lat, lon, población]}}

Fuente: https://download.geonames.org/export/dump/cities1000.zip (CC BY 4.0), descomprimido en ~/.cache/geonames.
Lo usa build_world.py para situar a los clubes en el mapa y repartir los grupos por cercanía.
"""
import json, os, re, unicodedata

SRC = os.path.expanduser('~/.cache/geonames/cities1000.txt')
OUT = os.path.join(os.path.dirname(__file__), 'gazetteer.json')
COUNTRIES = {'ES': 'ESP', 'GB': 'ENG', 'DE': 'GER', 'FR': 'FRA', 'IT': 'ITA', 'VE': 'VEN'}
# Gales (código de la liga WAL): los topónimos de Gran Bretaña, primero los galeses (admin1 WLS)


def key(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.findall(r'[a-z0-9]+', s))


def main():
    # {país: {nombre: [[lat, lon, población, región (admin1)], …]}} — varias entradas para los topónimos repetidos
    gaz = {c: {} for c in COUNTRIES.values()}
    for line in open(SRC, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) < 15 or f[8] not in COUNTRIES:
            continue
        cc = COUNTRIES[f[8]]
        lat, lon, pop, a1 = round(float(f[4]), 3), round(float(f[5]), 3), int(f[14] or 0), f[10]
        names = [f[1], f[2]] + [a for a in f[3].split(',') if a and re.match(r"^[A-Za-zÀ-ÿ' .\-]+$", a)][:30]
        for c2 in ([cc, 'WAL'] if f[8] == 'GB' else [cc]):
            for n in set(key(x) for x in names):
                if len(n) < 3:
                    continue
                lst = gaz.setdefault(c2, {}).setdefault(n, [])
                if not any(abs(e[0] - lat) < 0.05 and abs(e[1] - lon) < 0.05 for e in lst):
                    # Gales: población ficticia mayor para los topónimos galeses (se ordenan antes que los ingleses)
                    lst.append([lat, lon, pop + (10_000_000 if c2 == 'WAL' and a1 == 'WLS' else 0), a1])
    for cc in gaz:
        for k in gaz[cc]:
            gaz[cc][k] = sorted(gaz[cc][k], key=lambda e: -e[2])[:6]
            if cc == 'WAL':
                gaz[cc][k] = [[e[0], e[1], e[2] % 10_000_000, e[3]] for e in gaz[cc][k]]
    json.dump(gaz, open(OUT, 'w'), separators=(',', ':'))
    print('gazetteer.json', {c: len(v) for c, v in gaz.items()}, os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
