#!/usr/bin/env python3
"""Agentes libres reales, como en World Soccer Champs: jugadores que se han quedado sin club.

Fuente: el registro de traspasos de FotMob (/api/data/transfers: junio–noviembre de 2026). Candidatos: jugadores cuyo
último movimiento es «→ Free agent» (sin cesiones). Cada uno se confirma con su ficha (/api/data/playerData): sin equipo
(primaryTeam vacío), en activo, no entrenador, fútbol masculino, entre 17 y 36 años y con valor de mercado. Se descartan
los que ya están en algún club del juego (por id de FotMob o por nombre).

Los jugadores se crean igual que los del resto del mundo (scripts/build_data.py): media a partir del valor de mercado y
la edad, potencial, atributos por demarcación. Salida: src/data/world/free_agents.json
  {v, date, fields (las de world.json), players: [[...fila, club 0]], ex: {id: [último club, fecha]}}
Caché: ~/.cache/fotmob_cache/fa/ (páginas del registro y fichas).
"""
import json, math, os, random, re, subprocess, sys, time, unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_data import estimate_ovr, potential  # noqa: E402
from world_meta import nationality  # noqa: E402

ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'src/data/world/free_agents.json')
CACHE = os.path.expanduser('~/.cache/fotmob_cache/fa')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
START = '2026-08-10'  # primer día de la partida
FM_OFFSET = 100_000_000  # mismo esquema de ids que los jugadores de FotMob de world.json
random.seed(20260810)
os.makedirs(CACHE, exist_ok=True)


def get(url, name):
    path = os.path.join(CACHE, name)
    if os.path.exists(path):
        try:
            return json.load(open(path))
        except ValueError:
            pass
    for i in range(4):
        r = subprocess.run(['curl', '-s', '--max-time', '25', '-A', UA, '-H', 'Accept: application/json', url], capture_output=True)
        try:
            d = json.loads(r.stdout.decode('utf-8'))
            json.dump(d, open(path, 'w'))
            time.sleep(0.25)
            return d
        except ValueError:
            time.sleep(2 + i * 3)
    return None


def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def round_money(v):
    if v >= 10e6:
        return int(round(v / 1e6) * 1e6)
    if v >= 1e6:
        return int(round(v / 1e5) * 1e5)
    if v >= 100e3:
        return int(round(v / 1e4) * 1e4)
    return int(max(10e3, round(v / 5e3) * 5e3))


PROFILES = {"PO": dict(ATA=20, TEC=45, TAC=70, DEF=60, CRE=35), "CT": dict(ATA=35, TEC=50, TAC=68, DEF=80, CRE=40),
            "LI": dict(ATA=55, TEC=62, TAC=64, DEF=70, CRE=55), "LD": dict(ATA=55, TEC=62, TAC=64, DEF=70, CRE=55),
            "MCD": dict(ATA=45, TEC=66, TAC=75, DEF=72, CRE=58), "MC": dict(ATA=58, TEC=72, TAC=70, DEF=58, CRE=70),
            "MI": dict(ATA=62, TEC=72, TAC=64, DEF=50, CRE=70), "MD": dict(ATA=62, TEC=72, TAC=64, DEF=50, CRE=70),
            "MP": dict(ATA=70, TEC=80, TAC=62, DEF=40, CRE=80), "EI": dict(ATA=75, TEC=78, TAC=55, DEF=35, CRE=72),
            "ED": dict(ATA=75, TEC=78, TAC=55, DEF=35, CRE=72), "DC": dict(ATA=82, TEC=68, TAC=58, DEF=30, CRE=58),
            "SD": dict(ATA=78, TEC=74, TAC=58, DEF=32, CRE=70)}


def attrs_for(pos, ovr):
    base = PROFILES[pos]
    top = sorted(base.values(), reverse=True)[:3]
    shift = ovr - sum(top) / 3
    return [int(max(15, min(97, round(base[k] + shift + random.uniform(-3, 3))))) for k in ("ATA", "TEC", "TAC", "DEF", "CRE")]


POS = {'keeper': 'PO', 'goalkeeper': 'PO', 'centerback': 'CT', 'leftback': 'LI', 'rightback': 'LD', 'leftwingback': 'LI',
       'rightwingback': 'LD', 'defensivemidfielder': 'MCD', 'centralmidfielder': 'MC', 'centermidfielder': 'MC',
       'attackingmidfielder': 'MP', 'leftmidfielder': 'MI', 'rightmidfielder': 'MD', 'leftwinger': 'EI', 'rightwinger': 'ED',
       'striker': 'DC', 'centerforward': 'DC', 'secondstriker': 'SD'}
POS_SHORT = {'GK': 'PO', 'CB': 'CT', 'LB': 'LI', 'RB': 'LD', 'LWB': 'LI', 'RWB': 'LD', 'DM': 'MCD', 'CDM': 'MCD', 'CM': 'MC',
             'AM': 'MP', 'CAM': 'MP', 'LM': 'MI', 'RM': 'MD', 'LW': 'EI', 'RW': 'ED', 'ST': 'DC', 'CF': 'DC', 'SS': 'SD'}
PARTICLES = {'de', 'da', 'do', 'dos', 'das', 'del', 'van', 'von', 'der', 'den', 'di', 'la', 'le', 'el', 'al', 'ter', 'ten', 'mac', 'mc'}


def short_of(name):
    parts = name.split()
    if len(parts) <= 1:
        return name
    rest = parts[1:]
    # «Kevin De Bruyne» → «De Bruyne»; «Ruud van Nistelrooy» → «van Nistelrooy»
    return ' '.join(rest)


def age_at(birth, day=START):
    y, m, d = map(int, birth.split('-'))
    Y, M, D = map(int, day.split('-'))
    return Y - y - ((M, D) < (m, d))


def main():
    W = json.load(open(os.path.join(ROOT, 'src/data/world/world.json'), encoding='utf-8'))
    F = W['playerFields']
    ix = {k: i for i, k in enumerate(F)}
    in_world_ids = {p[ix['id']] for p in W['players']}
    # nombre → fechas de nacimiento de los que se llaman así en el juego (un mismo nombre no basta: hay muchos Adama Traoré)
    in_world_names = defaultdict(set)
    for p in W['players']:
        in_world_names[norm(p[ix['name']])].add(str(p[ix['birth']] or '')[:10])

    # 1) el registro completo de traspasos
    events = defaultdict(list)
    page = 1
    while True:
        d = get(f'https://www.fotmob.com/api/data/transfers?lang=en&page={page}', f'transfers_p{page}.json')
        T = (d or {}).get('transfers') or []
        if not T:
            break
        for t in T:
            events[t['playerId']].append(t)
        page += 1
        if page > 400:
            break
    print(f'registro: {page - 1} páginas · {sum(len(v) for v in events.values())} traspasos · {len(events)} jugadores', flush=True)

    # 2) candidatos: su último movimiento es «→ Free agent»
    cands = []
    for pid, ev in events.items():
        ev.sort(key=lambda t: t.get('transferDate') or '')
        last = ev[-1]
        if last.get('toClubId') == 2 and not last.get('onLoan'):
            cands.append((pid, last))
    print(f'candidatos (último movimiento: sin club): {len(cands)}', flush=True)

    # 3) confirmar con la ficha de cada uno
    rows, ex, skip = [], {}, defaultdict(int)
    for k, (fid, last) in enumerate(sorted(cands, key=lambda x: -(x[1].get('marketValue') or 0))):
        gid = FM_OFFSET + int(fid)
        if gid in in_world_ids:
            skip['ya en un club del juego (id)'] += 1
            continue
        d = get(f'https://www.fotmob.com/api/data/playerData?id={fid}', f'player_{fid}.json')
        if not d or not d.get('name'):
            skip['sin ficha'] += 1
            continue
        births = in_world_names.get(norm(d.get('name'))) or in_world_names.get(norm(last.get('name')))
        bd0 = ((d.get('birthDate') or {}).get('utcTime') or '')[:10]
        # mismo nombre y misma fecha de nacimiento (o el juego no la sabe con exactitud: 1 de enero de ese año) → es él
        if births and (bd0 in births or any(b[:4] == bd0[:4] and b[5:] == '01-01' for b in births)):
            skip['ya en un club del juego (nombre y fecha)'] += 1
            continue
        if d.get('primaryTeam'):
            skip['ya tiene equipo'] += 1
            continue
        if d.get('isCoach') or (d.get('status') and d.get('status') != 'active') or (d.get('gender') and d.get('gender') != 'male'):
            skip['retirado, entrenador o femenino'] += 1
            continue
        bd = ((d.get('birthDate') or {}).get('utcTime') or '')[:10]
        if not re.match(r'\d{4}-\d\d-\d\d', bd):
            skip['sin fecha de nacimiento'] += 1
            continue
        age = age_at(bd)
        if age < 17 or age > 36:
            skip['edad'] += 1
            continue
        info = {x.get('title'): x for x in d.get('playerInformation') or []}
        val = ((info.get('Market value') or {}).get('value') or {}).get('numberValue') or last.get('marketValue')
        if not val or val < 25_000:
            skip['sin valor de mercado'] += 1
            continue
        pd = d.get('positionDescription') or {}
        key = ((pd.get('primaryPosition') or {}).get('key') or '').lower()
        pos = POS.get(key)
        if not pos:
            main_pos = next((p for p in pd.get('positions') or [] if p.get('isMainPosition')), None)
            lab = (((main_pos or {}).get('strPosShort') or {}).get('label') or (last.get('position') or {}).get('label') or '').upper()
            pos = POS_SHORT.get(lab)
        if not pos:
            skip['sin demarcación'] += 1
            continue
        cname = ((info.get('Country') or {}).get('value') or {}).get('fallback')
        nat = nationality(cname)
        if not nat:
            skip['nacionalidad desconocida'] += 1
            continue
        h = ((info.get('Height') or {}).get('value') or {}).get('numberValue')
        foot_en = (((info.get('Preferred foot') or {}).get('value') or {}).get('fallback') or '').lower()
        foot = 'Izquierdo' if foot_en.startswith('left') else 'Ambidiestro' if foot_en.startswith('both') else 'Derecho'
        ovr = int(round(max(40, min(86, estimate_ovr(val, age, pos)))))
        pot = potential(ovr, age)
        value = round_money(max(val, 50_000))
        wage = round_money(max(30_000, value * 0.12, 30_000 * math.exp((ovr - 60) * 0.06)))
        name = d['name'].strip()
        rows.append([gid, name, short_of(name), pos, nat[0], nat[1], bd, None, int(h) if h else None, foot, value, wage, 0, ovr,
                     pot[0], pot[1], 0] + attrs_for(pos, ovr))
        ex[gid] = [last.get('fromClub') or '', (last.get('transferDate') or '')[:10]]
        if (k + 1) % 50 == 0:
            print(f'  … {k + 1}/{len(cands)} revisados · {len(rows)} agentes libres', flush=True)

    rows.sort(key=lambda r: -r[ix['ovr']])
    out = {'v': 1, 'date': time.strftime('%Y-%m-%d'), 'fields': F, 'players': rows, 'ex': {str(k): v for k, v in ex.items()}}
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{OUT}: {len(rows)} agentes libres · {os.path.getsize(OUT) // 1024} KB')
    print('descartados:', dict(skip))
    print('los mejores:', [(r[1], r[ix["age"]] if "age" in ix else age_at(r[6]), r[ix['ovr']], r[ix['value']], ex[r[0]][0]) for r in rows[:12]])


if __name__ == '__main__':
    main()
