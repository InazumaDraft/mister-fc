#!/usr/bin/env python3
"""Descarga de ligas y plantillas desde la API pública de FotMob (sin clave).

  python3 fetch_fotmob.py leagues   → /tmp/fotmob_cache/league_{id}.json  (tablas por grupo + leyenda)
  python3 fetch_fotmob.py teams     → /tmp/fotmob_cache/team_{id}.json    (plantilla, estadio, colores)
  python3 fetch_fotmob.py pack      → scripts/fotmob_raw.json             (todo compacto para build_world.py)

Las ligas que se descargan están en FOTMOB_LEAGUES (world_meta.py): {nuestro id: id de FotMob}.
"""
import json, os, sys, time, random, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from world_meta import FOTMOB_LEAGUES, ESPN_FOTMOB, SYNC_LEAGUES  # noqa: E402

# ligas de ESPN con la composición desfasada: se descarga su tabla de FotMob (y las plantillas de los equipos que falten)
SYNC = {lid: ESPN_FOTMOB[lid] for lid in SYNC_LEAGUES}

CACHE = os.path.expanduser('~/.cache/fotmob_cache')
OUT = os.path.join(os.path.dirname(__file__), 'fotmob_raw.json')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
os.makedirs(CACHE, exist_ok=True)


def get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(1.5 * (k + 1) + random.random())
        except Exception:
            time.sleep(1.5 * (k + 1) + random.random())
    return None


def compact_table(rows):
    out = []
    for r in rows:
        gf, ga = (r.get('scoresStr') or '0-0').split('-')[:2]
        out.append({'id': r['id'], 'name': r['name'], 'short': r.get('shortName') or r['name'], 'pj': r.get('played', 0),
                    'g': r.get('wins', 0), 'e': r.get('draws', 0), 'p': r.get('losses', 0), 'gf': int(gf or 0), 'gc': int(ga or 0),
                    'pts': r.get('pts', 0), 'pos': r.get('idx', 0), 'ded': r.get('deduction')})
    return out


def compact_legend(lg):
    return [{'key': x.get('tKey'), 'title': x.get('title'), 'idx': x.get('indices', []),
             'target': (x.get('targetLeague') or {}).get('id')} for x in (lg or [])]


def fetch_league(item):
    lid, fid = item
    path = f'{CACHE}/league_{fid}.json'
    if os.path.exists(path):
        return lid, json.load(open(path))
    d = get(f'https://www.fotmob.com/api/data/leagues?id={fid}')
    if not d:
        return lid, None
    groups = []
    for t in d.get('table') or []:
        data = t.get('data') or {}
        if 'tables' in data:
            for g in data['tables']:
                groups.append({'name': g.get('leagueName'), 'rows': compact_table(g['table']['all']), 'legend': compact_legend(g.get('legend'))})
        elif 'table' in data:
            groups.append({'name': data.get('leagueName'), 'rows': compact_table(data['table']['all']), 'legend': compact_legend(data.get('legend'))})
    det = d.get('details') or {}
    # nº de partidos por equipo programados (para deducir vueltas)
    am = ((d.get('fixtures') or {}).get('allMatches')) or []
    rounds = sorted({str(m.get('round')) for m in am if m.get('round') is not None})
    out = {'fid': fid, 'name': det.get('name'), 'short': det.get('shortName'), 'season': det.get('selectedSeason'), 'country': det.get('country'),
           'groups': groups, 'nMatches': len(am), 'nRounds': len(rounds)}
    json.dump(out, open(path, 'w'), ensure_ascii=False)
    return lid, out


def squad_of(d):
    sq = (d.get('squad') or {}).get('squad') or []
    out = []
    for g in sq:
        if g.get('title') == 'coach':
            continue
        for m in g.get('members', []):
            if (m.get('role') or {}).get('key') == 'coach':
                continue
            out.append({'id': m.get('id'), 'name': m.get('name'), 'num': m.get('shirtNumber'), 'cc': m.get('ccode'), 'cn': m.get('cname'),
                        'role': (m.get('role') or {}).get('key'), 'pos': m.get('positionIdsDesc'), 'h': m.get('height'), 'birth': m.get('dateOfBirth'),
                        'age': m.get('age'), 'value': m.get('transferValue'), 'rating': m.get('rating'), 'g': m.get('goals'), 'a': m.get('assists'),
                        'inj': bool(m.get('injured'))})
    return out


def fetch_team(tid):
    path = f'{CACHE}/team_{tid}.json'
    if os.path.exists(path):
        return tid, json.load(open(path))
    d = get(f'https://www.fotmob.com/api/data/teams?id={tid}')
    if not d:
        return tid, None
    det = d.get('details') or {}
    ov = d.get('overview') or {}
    venue = (ov.get('venue') or {}).get('widget') or {}
    vstats = (ov.get('venue') or {}).get('statPairs') or []
    cap = None
    for p in vstats:
        if isinstance(p, list) and len(p) >= 2 and str(p[0]).lower() in ('capacity', 'capacidad'):
            try:
                cap = int(str(p[1]).replace(',', '').replace('.', ''))
            except Exception:
                cap = None
    colors = (ov.get('teamColors') or {})
    out = {'id': tid, 'name': det.get('name'), 'short': det.get('shortName'), 'country': det.get('country'),
           'venue': venue.get('name'), 'city': venue.get('city'), 'cap': cap,
           'color': colors.get('darkMode') or colors.get('color'), 'color2': colors.get('fontDarkMode'), 'squad': squad_of(d)}
    json.dump(out, open(path, 'w'), ensure_ascii=False)
    return tid, out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'leagues'
    # filtro opcional de ligas: python3 fetch_fotmob.py teams GER4,ENG7
    only = None
    for a in sys.argv[2:]:
        if not a.isdigit():
            only = set(a.split(','))
    LG = {k: v for k, v in {**FOTMOB_LEAGUES, **SYNC}.items() if not only or k in only}
    if cmd == 'leagues':
        with ThreadPoolExecutor(6) as ex:
            res = list(ex.map(fetch_league, LG.items()))
        tot = 0
        for lid, d in res:
            if not d:
                print('FALLO', lid); continue
            n = sum(len(g['rows']) for g in d['groups'])
            tot += n
            print(f"{lid:6} {d['fid']:>6} {d['name'][:34]:34} {d['season']} grupos={len(d['groups'])} equipos={n} partidos={d['nMatches']}")
        print('TOTAL equipos', tot)
    elif cmd == 'teams':
        tids = []
        for lid, fid in LG.items():
            p = f'{CACHE}/league_{fid}.json'
            if not os.path.exists(p):
                continue
            for g in json.load(open(p))['groups']:
                tids += [r['id'] for r in g['rows']]
        tids = sorted(set(tids))
        todo = [t for t in tids if not os.path.exists(f'{CACHE}/team_{t}.json')]
        print('equipos', len(tids), 'pendientes', len(todo), flush=True)
        t0 = time.time()
        done = 0
        with ThreadPoolExecutor(8) as ex:
            for tid, d in ex.map(fetch_team, todo):
                done += 1
                if not d:
                    print('FALLO equipo', tid, flush=True)
                if done % 100 == 0:
                    print(f'  {done}/{len(todo)} en {time.time() - t0:.0f}s', flush=True)
        print('hecho en', round(time.time() - t0), 's')
    elif cmd == 'lineups':
        # equipos sin plantilla publicada: se reconstruye con las alineaciones de sus últimos partidos de liga
        LAST = next((int(a) for a in sys.argv[2:] if a.isdigit()), 7)
        need = {}
        for lid, fid in LG.items():
            p = f'{CACHE}/league_{fid}.json'
            if not os.path.exists(p):
                continue
            for g in json.load(open(p))['groups']:
                for r in g['rows']:
                    tp = f'{CACHE}/team_{r["id"]}.json'
                    t = json.load(open(tp)) if os.path.exists(tp) else None
                    if not t or len(t['squad']) < 18:
                        need.setdefault(fid, set()).add(r['id'])
        print('ligas', len(need), 'equipos sin plantilla completa', sum(len(v) for v in need.values()), flush=True)
        mids = set()
        team_matches = {}
        for fid, teams in need.items():
            mp = f'{CACHE}/matches_{fid}.json'
            if os.path.exists(mp):
                am = json.load(open(mp))
            else:
                d = get(f'https://www.fotmob.com/api/data/leagues?id={fid}') or {}
                am = [{'id': m.get('id'), 'h': (m.get('home') or {}).get('id'), 'a': (m.get('away') or {}).get('id'),
                       't': (m.get('status') or {}).get('utcTime'), 'fin': bool((m.get('status') or {}).get('finished'))}
                      for m in ((d.get('fixtures') or {}).get('allMatches') or [])]
                json.dump(am, open(mp, 'w'))
            fin = sorted([m for m in am if m['fin']], key=lambda m: m['t'] or '')
            for tid in teams:
                mine = [m['id'] for m in fin if str(m['h']) == str(tid) or str(m['a']) == str(tid)][-LAST:]
                team_matches[tid] = mine
                mids.update(mine)
        todo = [m for m in mids if not os.path.exists(f'{CACHE}/match_{m}.json')]
        print('partidos', len(mids), 'pendientes', len(todo), flush=True)

        def fetch_match(mid):
            md = get(f'https://www.fotmob.com/api/data/matchDetails?matchId={mid}')
            out = {'id': mid, 'sides': []}
            lu = ((md or {}).get('content') or {}).get('lineup') or {}
            for side in ('homeTeam', 'awayTeam'):
                t = lu.get(side) or {}
                pl = []
                for k, lst in (('s', t.get('starters') or []), ('b', t.get('subs') or [])):
                    for x in lst:
                        pl.append({'id': x.get('id'), 'name': x.get('name'), 'age': x.get('age'), 'num': x.get('shirtNumber'),
                                   'posId': x.get('positionId'), 'usual': x.get('usualPlayingPositionId'), 'cc': x.get('countryCode'),
                                   'cn': x.get('countryName'), 'mv': x.get('marketValue'), 'k': k})
                out['sides'].append({'team': t.get('id'), 'players': pl})
            json.dump(out, open(f'{CACHE}/match_{mid}.json', 'w'), ensure_ascii=False)
            return mid
        t0 = time.time()
        with ThreadPoolExecutor(10) as ex:
            for i, _ in enumerate(ex.map(fetch_match, todo)):
                if (i + 1) % 250 == 0:
                    print(f'  {i + 1}/{len(todo)} en {time.time() - t0:.0f}s', flush=True)
        tmp = f'{CACHE}/team_matches.json'
        old = json.load(open(tmp)) if os.path.exists(tmp) else {}
        old.update({str(k): v for k, v in team_matches.items()})
        json.dump(old, open(tmp, 'w'))
        print('hecho en', round(time.time() - t0), 's')
    elif cmd in ('pack', 'pack-add'):
        # pack-add: añade/actualiza solo las ligas filtradas sobre el fotmob_raw.json existente
        out = {'leagues': {}, 'teams': {}}
        if cmd == 'pack-add' and os.path.exists(OUT):
            out = json.load(open(OUT))
        for lid, fid in LG.items():
            p = f'{CACHE}/league_{fid}.json'
            if os.path.exists(p):
                out['leagues'][lid] = json.load(open(p))
                for g in out['leagues'][lid]['groups']:
                    for r in g['rows']:
                        tp = f'{CACHE}/team_{r["id"]}.json'
                        if os.path.exists(tp):
                            out['teams'][str(r['id'])] = json.load(open(tp))
        # plantillas reconstruidas a partir de alineaciones
        tm = json.load(open(f'{CACHE}/team_matches.json')) if os.path.exists(f'{CACHE}/team_matches.json') else {}
        out.setdefault('lineups', {})
        lg_tids = set()
        for lid in LG:
            for g in (out['leagues'].get(lid) or {}).get('groups', []):
                lg_tids.update(str(r['id']) for r in g['rows'])
        for tid, mids in tm.items():
            if cmd == 'pack-add' and str(tid) not in lg_tids:
                continue  # pack-add no toca las plantillas reconstruidas de otras ligas
            seen = {}
            for mid in mids:
                mp = f'{CACHE}/match_{mid}.json'
                if not os.path.exists(mp):
                    continue
                for sd in json.load(open(mp))['sides']:
                    if str(sd['team']) != str(tid):
                        continue
                    for x in sd['players']:
                        if not x.get('id'):
                            continue
                        e = seen.setdefault(x['id'], {**x, 'starts': 0, 'bench': 0})
                        e['starts' if x['k'] == 's' else 'bench'] += 1
                        for f in ('age', 'num', 'mv', 'cc', 'cn'):
                            if x.get(f) is not None:
                                e[f] = x[f]
            if seen:
                out['lineups'][tid] = {'n': len(mids), 'players': list(seen.values())}
        json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
        print('fotmob_raw.json', len(out['leagues']), 'ligas', len(out['teams']), 'equipos', os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
