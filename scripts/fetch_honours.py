#!/usr/bin/env python3
"""Palmarés real de cada club desde la API pública de FotMob (api/data/teams?id=… → history.trophyList).

1. id de FotMob de cada club del juego:
   · los clubes que vienen de FotMob (id − 3.000.000) y los que llevan el escudo de FotMob (el id está en la URL);
   · la tabla de FotMob de su liga (ESPN_FOTMOB / FOTMOB_LEAGUES de world_meta.py, LaLiga = 87);
   · si no, el buscador de FotMob (api/data/search/suggest), solo equipos del mismo país y con el nombre muy parecido.
2. trophyList de cada equipo → ~/.cache/honours/team_<id>.json
3. scripts/honours_raw.json → {clubId: {"fm": id, "name": nombre en FotMob, "t": [[nombre, leagueId, ganados, "temporadas"], …]}}

Uso: python3 scripts/fetch_honours.py            (lo ya descargado se reutiliza de la caché)
"""
import json, os, re, sys, time, random, unicodedata, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from world_meta import ESPN_FOTMOB, FOTMOB_LEAGUES  # noqa: E402

WORLD = os.path.join(HERE, '..', 'src', 'data', 'world', 'world.json')
CREST_URLS = os.path.join(HERE, 'crest_urls.json')
OUT = os.path.join(HERE, 'honours_raw.json')
CACHE = os.path.expanduser('~/.cache/honours')
FMC = os.path.expanduser('~/.cache/fotmob_cache')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
os.makedirs(CACHE, exist_ok=True)
LEAGUE_FM = {**ESPN_FOTMOB, **FOTMOB_LEAGUES, 'ESP1': 87}
# clubes de primera cuyo nombre en FotMob no se parece al nuestro (nombre del juego → id de FotMob)
MANUAL = {'WSG Swarovski Tirol': 1583, 'Royal Charleroi SC': 9986, 'Odense Boldklub': 8414, 'FC Cologne': 8722, 'Guadalajara': 7807,
          'ADT': 1104719, 'UTC': 425692, 'CSU Craiova': 480286, 'Amed SFK': 96498, 'LAFC': 867280, 'UCV FC': 188213,
          'Mitre (Santiago del Estero)': 568714}
YOUTH = re.compile(r'\b(u\s?1[5-9]|u\s?2[0-3]|sub-?\d\d|under|youth|juvenil|women|femenin\w*|feminin\w*|ladies|w)\b', re.I)


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            time.sleep(1.5 * (k + 1) + random.random())
        except Exception:
            time.sleep(1.5 * (k + 1) + random.random())
    return None


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[^a-z0-9 ]", ' ', s.replace('&', ' and '))
    drop = {'fc', 'cf', 'cd', 'club', 'sc', 'ac', 'afc', 'sd', 'ud', 'fk', 'sk', 'if', 'bk', 'ik', 'sv', 'vfl', 'vfb', 'tsv',
            'de', 'del', 'la', 'el', 'futbol', 'football', 'calcio', 'deportivo', 'ca', 'cs', 'as', 'us', 'ss', 'ssd', 'asd',
            'kv', 'krc', 'rsc', 'nk', 'hnk', 'gnk', 'ofk', 'fsv', 'spvgg', 'sg', 'tsg', 'cfc', 'jk', 'fbc', 'acd', 'a', 'f', 'c'}
    toks = [t for t in s.split() if t not in drop]
    return ' '.join(toks) or s.strip()


def sim(a, b):
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    r = SequenceMatcher(None, na, nb).ratio()
    ta, tb = set(na.split()), set(nb.split())
    j = len(ta & tb) / max(1, len(ta | tb))
    sub = 0.9 if (na in nb or nb in na) and min(len(na), len(nb)) >= 4 else 0
    return max(r, j, sub)


def table_rows(d):
    """Todas las filas de clasificación (id, name) de la respuesta de leagues?id= (con o sin grupos)."""
    out = {}

    def walk(x):
        if isinstance(x, dict):
            if 'id' in x and 'name' in x and ('pts' in x or 'played' in x):
                out[int(x['id'])] = x.get('name')
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(d.get('table') if isinstance(d, dict) else d)
    return out


def league_teams(fid):
    path = f'{CACHE}/league_{fid}.json'
    if os.path.exists(path):
        return {int(k): v for k, v in json.load(open(path)).items()}
    rows = {}
    cached = f'{FMC}/league_{fid}.json'
    if os.path.exists(cached):  # tablas compactas de fetch_fotmob.py
        for g in json.load(open(cached)).get('groups') or []:
            for r in g.get('table') or g.get('rows') or []:
                rows[int(r['id'])] = r['name']
    if not rows:
        d = get(f'https://www.fotmob.com/api/data/leagues?id={fid}')
        rows = table_rows(d) if d else {}
    json.dump(rows, open(path, 'w'), ensure_ascii=False)
    return rows


def search(term):
    key = re.sub(r'[^a-z0-9]+', '_', norm(term))[:80] or 'x'
    path = f'{CACHE}/search_{key}.json'
    if os.path.exists(path):
        return json.load(open(path))
    d = get('https://www.fotmob.com/api/data/search/suggest?' + urllib.parse.urlencode({'term': term, 'lang': 'en'})) or []
    out = []
    for grp in d if isinstance(d, list) else []:
        for s in grp.get('suggestions') or []:
            if s.get('type') == 'team':
                out.append({'id': int(s['id']), 'name': s.get('name'), 'lg': s.get('leagueId'), 'lgName': s.get('leagueName')})
    json.dump(out, open(path, 'w'), ensure_ascii=False)
    return out


def team(fm):
    path = f'{CACHE}/team_{fm}.json'
    if os.path.exists(path):
        return json.load(open(path))
    d = get(f'https://www.fotmob.com/api/data/teams?id={fm}')
    if not d:
        out = {'id': fm, 'missing': True}
    else:
        det = d.get('details') or {}
        tl = ((d.get('history') or {}).get('trophyList')) or []
        out = {'id': fm, 'name': det.get('name'), 'country': det.get('country'),
               't': [[t.get('name'), int(t.get('leagueId') or -1), int(t.get('won') or 0), t.get('seasonsWon') or ''] for t in tl if int(t.get('won') or 0) > 0]}
    json.dump(out, open(path, 'w'), ensure_ascii=False)
    return out


def main():
    W = json.load(open(WORLD))
    clubs = W['clubs']
    cu = json.load(open(CREST_URLS))
    allL = get('https://www.fotmob.com/api/data/allLeagues') or {}
    lg_country = {}
    for c in allL.get('countries') or []:
        for lg in c.get('leagues') or []:
            lg_country[int(lg['id'])] = c['ccode']
    fm = {}
    how = {}
    for c in clubs:
        cid = c['id']
        m = re.search(r'fotmob\.com/image_resources/logo/teamlogo/(\d+)', cu.get(str(cid)) or '')
        if 3_000_000 <= cid < 9_000_000:
            fm[cid], how[cid] = cid - 3_000_000, 'id'
        elif m:
            fm[cid], how[cid] = int(m.group(1)), 'escudo'
    for c in clubs:
        if c['name'] in MANUAL and c.get('league') and c['id'] not in fm:
            fm[c['id']], how[c['id']] = MANUAL[c['name']], 'manual'
    print(f'id de FotMob directo: {len(fm)} de {len(clubs)}')

    # 2) tablas de FotMob de cada liga
    by_league = {}
    for c in clubs:
        by_league.setdefault(c.get('league'), []).append(c)
    used = set(fm.values())
    for lid, cl in by_league.items():
        fid = LEAGUE_FM.get(lid)
        pend = [c for c in cl if c['id'] not in fm]
        if not fid or not pend:
            continue
        rows = {k: v for k, v in league_teams(fid).items() if k not in used}
        pairs = sorted(((max(sim(c['name'], n), sim(c.get('full') or '', n), sim(c.get('short') or '', n)), c['id'], t) for c in pend for t, n in rows.items()), reverse=True)
        for s, cid, t in pairs:
            if s < 0.72 or cid in fm or t in used:
                continue
            fm[cid], how[cid] = t, f'tabla {lid}'
            used.add(t)
    print(f'tras las tablas de liga: {len(fm)}')

    # 3) buscador (mismo país)
    pend = [c for c in clubs if c['id'] not in fm]

    def find(c):
        best = None
        terms = [c['name']] + [x for x in (c.get('full'), c.get('short')) if x and x != c['name']]
        reserve = bool(re.search(r'\b(ii|b|2|atl[eé]tico|castilla|promesas|next gen|reserves?|u2[13])\b', c['name'], re.I))
        for term in terms[:2]:
            for s in search(term):
                if YOUTH.search(s['name'] or '') and not YOUTH.search(c['name']):
                    continue
                if not reserve and re.search(r'\b(ii|b)\b$', s['name'] or '', re.I):
                    continue
                ctry = lg_country.get(int(s['lg'])) if s.get('lg') else None
                sc = max(sim(t, s['name']) for t in terms)
                if ctry and ctry != c.get('country'):
                    continue
                need = 0.8 if ctry else 0.95
                if sc >= need and (best is None or sc > best[0]):
                    best = (sc, s['id'], s['name'])
            if best and best[0] >= 0.95:
                break
        return c['id'], best

    with ThreadPoolExecutor(6) as ex:
        for cid, best in ex.map(find, pend):
            if best and best[1] not in used:
                fm[cid], how[cid] = best[1], 'buscador'
                used.add(best[1])
    print(f'tras el buscador: {len(fm)} de {len(clubs)}')

    # 4) palmarés de cada equipo
    ids = sorted(set(fm.values()))
    t0 = time.time()
    data = {}
    with ThreadPoolExecutor(6) as ex:
        for i, d in enumerate(ex.map(team, ids)):
            data[d['id']] = d
            if i % 400 == 0:
                print(f'  equipos {i}/{len(ids)} · {time.time() - t0:.0f} s', flush=True)
    out = {}
    for c in clubs:
        f = fm.get(c['id'])
        d = data.get(f) if f else None
        if not d or d.get('missing'):
            continue
        out[str(c['id'])] = {'fm': f, 'name': d.get('name'), 'country': d.get('country'), 'how': how[c['id']], 't': d.get('t') or []}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    withT = sum(1 for v in out.values() if v['t'])
    print(f'{OUT}: {len(out)} clubes con ficha de FotMob · {withT} con algún título')


if __name__ == '__main__':
    main()
