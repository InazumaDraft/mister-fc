#!/usr/bin/env python3
"""Escudos que faltan: clubes cuya fuente (sobre todo ESPN) no trae logo.

ESPN no tiene escudo de muchos clubes (casi todos los rumanos, galeses, chipriotas, indios, recién ascendidos…) y el juego
mostraba en su lugar un escudo genérico con las iniciales. Este script los busca en FotMob y, si no, en TheSportsDB:

  · la tabla de FotMob de su liga (ESPN_FOTMOB, temporada actual y anterior) y las demás ligas FotMob de su país;
  · invitados (clubes sin liga): competiciones continentales de FotMob (previas y fases finales, varias temporadas);
  · TheSportsDB (clave pública de pruebas) para lo que FotMob no tiene;
  · CREST_MANUAL para los casos que el emparejamiento por nombre no resuelve.

Uso (después de build_world.py, que deja scripts/crest_urls.json):
    python3 scripts/fetch_crest_fix.py      → scripts/crest_fix.json  {clubId: {"url", "src", "name"}}
    python3 scripts/build_world.py          (aplica crest_fix.json a los clubes sin escudo)
    python3 scripts/fetch_world_assets.py   (descarga y convierte los escudos nuevos)
"""
import json, os, re, sys, time, random, unicodedata, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from world_meta import ESPN_FOTMOB, ASSOC  # noqa: E402

CACHE = os.path.expanduser('~/.cache/fotmob_crest')
os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(HERE, 'crest_fix.json')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
FM_CREST = 'https://images.fotmob.com/image_resources/logo/teamlogo/{}.png'
# Competiciones continentales de FotMob (de ahí salen los invitados)
CONTINENTAL = [10611, 10613, 10615, 42, 73, 10216,          # UEFA: previas y fases de liga
               526, 10619, 9468,                            # CAF
               525, 10622, 9469, 9470,                      # AFC
               297, 9682, 45, 299, 10623, 11527]            # CONCACAF, CONMEBOL, OFC
# Casos que el emparejamiento por nombre no resuelve: nombre del club en el juego → id de equipo en FotMob o URL directa
CREST_MANUAL = {
    "Atlètic Club d'Escaldes": 10044,     # FotMob «Atlètic Escaldes» (no confundir con Inter Club d'Escaldes)
    "Petro de Luanda": 101668,            # «Petro Atlético»
    "Al-Merrikh": 161713,                 # «Al-Merreikh» (Sudán, juega la liga de Ruanda)
    "Aberystwyth": 2190,
    "Newtown": 2188,
    "Cardiff MU": 560953,                 # Cardiff Metropolitan University = «Cardiff Met FC»
    # AS Douane (Nuakchot, Mauritania): FotMob (2161020) muestra el escudo del AS Douanes senegalés de baloncesto
    "Douanes": "https://upload.wikimedia.org/wikipedia/en/4/47/AS_Douane_%28Mauritania%29_Logo.png",
}
# Clubes que salieron del mundo base al corregir la composición de su liga (siguen existiendo en partidas guardadas
# anteriores): id antigua → (nombre, id de FotMob)
LEGACY = {
    119265: ("Hermannstadt", 864269), 230880: ("Metaloglobus", 404509), 122314: ("Unirea Slobozia", 364411),
    231460: ("Akritas Chlorakas", 184615), 231461: ("Enosis Neon Paralimni", 4126), 104045: ("Ethnikos Achnas", 8334),
}
# Pares que parecen el mismo club por el nombre y no lo son
CREST_NOT = {("ASC Kara", "ASKO Kara")}
STOP = {'fc', 'cf', 'sc', 'ac', 'afc', 'cd', 'fk', 'sk', 'nk', 'club', 'football', 'futbol', 'futebol', 'the', 'de', 'cs', 'csm', 'acs',
        'sport', 'sports', 'sporting', 'united', 'utd', 'town', 'city', 'f', 'c', 'kf', 'as', 'us', 'ud', 'cp', 'sd', 'ks', 'kv', 'fcv',
        'bk', 'if', 'ifk', 'tsv', 'sv', 'vfb', 'vfl', 'fsv', 'ofk', 'ssd', 'asd', 'calcio', '1', '03', 'a', 'al', 'sa', 'cfc'}
NO_LEAGUE = r'cup|copa|super|women|femen|qualif|playoff|play-off|reserve|youth|u19|u21|u23|premier league 2|trophy|shield|pokal|coupe|beker'


def get_json(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return None
            time.sleep(1.5 * (k + 1) + random.random())
        except Exception:  # noqa
            time.sleep(1.5 * (k + 1) + random.random())
    return None


def fm_league(fid, season=None):
    tag = '' if not season else '_' + season.replace('/', '-')
    p = f'{CACHE}/league_{fid}{tag}.json'
    if os.path.exists(p):
        return json.load(open(p))
    url = f'https://www.fotmob.com/api/data/leagues?id={fid}' + (f'&season={urllib.parse.quote(season)}' if season else '')
    d = get_json(url)
    if d is not None:
        json.dump(d, open(p, 'w'))
    return d


def fm_teams(d):
    """[(id, nombre, nombre corto)] de las tablas, partidos y eliminatorias de una liga/competición de FotMob."""
    out = {}

    def walk_tables(x):
        if isinstance(x, dict):
            if isinstance(x.get('id'), int) and x.get('name') and ('pts' in x or 'idx' in x):
                out[x['id']] = (x['id'], x['name'], x.get('shortName') or x['name'])
            for v in x.values():
                walk_tables(v)
        elif isinstance(x, list):
            for v in x:
                walk_tables(v)

    def walk_matches(x):
        if isinstance(x, dict):
            for side in ('home', 'away'):
                t = x.get(side)
                if isinstance(t, dict) and t.get('id') is not None and t.get('name'):
                    try:
                        tid = int(t['id'])
                    except (TypeError, ValueError):
                        continue
                    out.setdefault(tid, (tid, t['name'], t.get('shortName') or t['name']))
            for v in x.values():
                walk_matches(v)
        elif isinstance(x, list):
            for v in x:
                walk_matches(v)
    if not d:
        return []
    walk_tables(d.get('table') or [])
    for k in ('fixtures', 'playoff', 'matches', 'overview'):
        walk_matches(d.get(k) or {})
    return list(out.values())


def norm(s):
    s = (s or '').replace('ı', 'i').replace('ș', 's').replace('ț', 't').replace('ş', 's').replace('ţ', 't')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return re.sub(r'[^a-z0-9 ]+', ' ', s)


def toks(s):
    t = norm(s).split()
    return [x for x in t if x not in STOP] or t


def sim(a, b):
    ta, tb = toks(a), toks(b)
    if not ta or not tb:
        return 0.0
    sa, sb = set(ta), set(tb)
    inter = len(sa & sb)
    pref = sum(1 for x in sa for y in sb if x != y and len(x) >= 4 and len(y) >= 4 and (x.startswith(y) or y.startswith(x)))
    score = (inter + 0.8 * pref) / max(1, min(len(sa), len(sb)))
    na, nb = ''.join(ta), ''.join(tb)
    if na == nb:
        score = max(score, 1.2)
    elif len(na) >= 5 and len(nb) >= 5 and (na in nb or nb in na):
        score = max(score, 0.9)
    return score


def club_sim(c, name):
    s = max(sim(c['name'], name), sim(c.get('full') or '', name))
    if len(toks(c.get('short') or '')) >= 2:
        s = max(s, sim(c['short'], name))
    return s


def main():
    world = json.load(open(os.path.join(ROOT, 'src', 'data', 'world', 'world.json')))
    clubs = world['clubs'] if isinstance(world['clubs'], list) else list(world['clubs'].values())
    urls = json.load(open(os.path.join(HERE, 'crest_urls.json')))
    prev = json.load(open(OUT)) if os.path.exists(OUT) else {}
    # sin escudo en su fuente (o con el que puso una pasada anterior de este script, que se vuelve a evaluar)
    need = [c for c in clubs if c.get('league') != 'ESP1'   # LaLiga: escudos propios
            and (str(c['id']) not in urls or urls[str(c['id'])] == (prev.get(str(c['id'])) or {}).get('url'))]
    print('clubes sin escudo:', len(need), flush=True)
    al = get_json('https://www.fotmob.com/api/data/allLeagues') or {}
    by_cc = {c['ccode']: c for c in al.get('countries') or []}

    def country_leagues(code):
        c = by_cc.get(code)
        return [l['id'] for l in (c or {}).get('leagues', []) if not re.search(NO_LEAGUE, l['name'], re.I)]
    # temporadas: actual + anterior de ligas; actual + 3 anteriores de las continentales
    jobs = set()
    for c in need:
        if c.get('league') in ESPN_FOTMOB:
            jobs.add(ESPN_FOTMOB[c['league']])
        jobs.update(country_leagues(c['country']))
    jobs.update(CONTINENTAL)
    with ThreadPoolExecutor(6) as ex:
        cur = dict(zip(sorted(jobs), ex.map(fm_league, sorted(jobs))))

    def seasons(fid, n):
        ss = (cur.get(fid) or {}).get('allAvailableSeasons') or []
        return [(fid, s) for s in ss[1:1 + n]]
    pjobs = [j for fid in jobs for j in seasons(fid, 3 if fid in CONTINENTAL else 1)]
    with ThreadPoolExecutor(6) as ex:
        old = dict(zip(pjobs, ex.map(lambda j: fm_league(*j), pjobs)))
    teams_cur = {fid: fm_teams(d) for fid, d in cur.items()}
    teams_old = {}
    for (fid, s), d in old.items():
        teams_old.setdefault(fid, []).extend(fm_teams(d))
    # nombre → mejor club del juego (para no dar a un club el escudo de otro con nombre parecido)
    all_clubs = clubs

    def owner_ok(c, cand_name, score):
        for o in all_clubs:
            if o['id'] != c['id'] and club_sim(o, cand_name) > score + 1e-9 and (o['country'] == c['country'] or not c.get('league')):
                return False
        return True
    out = dict(prev)
    found = {}
    for c in need:
        key = str(c['id'])
        if c['name'] in CREST_MANUAL:
            m = CREST_MANUAL[c['name']]
            url = FM_CREST.format(m) if isinstance(m, int) else m
            found[key] = {'url': url, 'src': f'fotmob:{m}' if isinstance(m, int) else 'wikipedia' if 'wikimedia' in m else 'manual',
                          'name': c['name']}
            continue
        pools = []
        if c.get('league') in ESPN_FOTMOB:
            fid = ESPN_FOTMOB[c['league']]
            pools += [teams_cur.get(fid, []), teams_old.get(fid, [])]
        for fid in country_leagues(c['country']):
            pools += [teams_cur.get(fid, []), teams_old.get(fid, [])]
        if not c.get('league'):
            pools += [teams_cur.get(fid, []) for fid in CONTINENTAL] + [teams_old.get(fid, []) for fid in CONTINENTAL]
        best = None
        for pool in pools:
            for t in pool:
                if (c['name'], t[1]) in CREST_NOT:
                    continue
                s = max(club_sim(c, t[1]), club_sim(c, t[2]))
                if not best or s > best[0]:
                    best = (s, t)
        if best and best[0] >= 0.9 and owner_ok(c, best[1][1], best[0]):
            found[key] = {'url': FM_CREST.format(best[1][0]), 'src': f'fotmob:{best[1][0]}', 'name': best[1][1]}
    # TheSportsDB para lo que FotMob no tiene
    for c in need:
        key = str(c['id'])
        if key in found:
            continue
        d = get_json(f"https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t={urllib.parse.quote(c['name'])}") or {}
        ts = [t for t in (d.get('teams') or []) if (t.get('strSport') or 'Soccer') == 'Soccer' and t.get('strBadge')]
        ts = [t for t in ts if sim(c['name'], t.get('strTeam') or '') >= 1.0]
        ens = ASSOC[c['country']][3] if c.get('country') in ASSOC else []
        if len(ts) > 1 and ens:
            ts = [t for t in ts if t.get('strCountry') in ens] or ts
        if ts:
            t = ts[0]
            found[key] = {'url': t['strBadge'], 'src': f"thesportsdb:{t.get('idTeam')}", 'name': t.get('strTeam')}
    for c in need:
        key = str(c['id'])
        f = found.get(key)
        print(f"  {'OK ' if f else '-- '}{str(c.get('league') or 'invitado'):8} {c['country']} {c['name'][:30]:30} → {(f or {}).get('name', '')[:30]:30} {(f or {}).get('src', '')}")
    out.update(found)
    for cid, (name, fid) in LEGACY.items():
        out.setdefault(str(cid), {'url': FM_CREST.format(fid), 'src': f'fotmob:{fid}', 'name': name, 'legacy': True})
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0, sort_keys=True)
    print(f'crest_fix.json: {len(out)} escudos ({len(found)} nuevos en esta pasada); sin encontrar: {len(need) - len(found)}')


if __name__ == '__main__':
    main()
