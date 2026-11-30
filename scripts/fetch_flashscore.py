#!/usr/bin/env python3
"""Serie D (Italia, 4.ª) y National 1 (Francia, 4.ª) desde Flashscore/Soccerway + plantillas de foot-national.com.

  python3 fetch_flashscore.py   → scripts/flashscore_raw.json

Flashscore: clasificación de cada grupo (feed «to_», firma pública x-fsign) y escudo de 100 px de la ficha del equipo.
foot-national.com: plantillas (parciales, aportadas por los clubes) de los equipos de National 1.
Caché en ~/.cache/flashscore_cache.
"""
import html, json, os, re, sys, time, random, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor

CACHE = os.path.expanduser('~/.cache/flashscore_cache')
OUT = os.path.join(os.path.dirname(__file__), 'flashscore_raw.json')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
os.makedirs(CACHE, exist_ok=True)

LEAGUES = {
    'ITA4': [(f'Girone {g.upper()}', f'/italia/serie-d-grupo-{g}/') for g in 'abcdefghi'],
    'FRA4': [(f'Groupe {g.upper()}', f'/francia/national-1-group-{g}/', f'classement-national1-groupe-{g}.html') for g in 'abc'],
}


def get(url, cache_name, headers=None, tries=4):
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path):
        return open(path, encoding='utf-8').read()
    for k in range(tries):
        try:
            h = {'User-Agent': UA, 'Accept-Language': 'es-ES,es;q=0.9'}
            h.update(headers or {})
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=40) as r:
                txt = r.read().decode('utf-8', 'ignore')
            open(path, 'w', encoding='utf-8').write(txt)
            return txt
        except Exception:
            time.sleep(1.5 * (k + 1) + random.random())
    return None


def feed(name):
    return get(f'https://global.flashscore.ninja/13/x/feed/{name}', f'feed_{name}.txt',
               {'x-fsign': 'SW9D1eZo', 'Referer': 'https://www.flashscore.es/'})


def parse_rec(r):
    d = {}
    for kv in r.split('¬'):
        if '÷' in kv:
            k, v = kv.split('÷', 1)
            d.setdefault(k, v)
    return d


def standings(path):
    h = get(f'https://es.soccerway.com{path}clasificacion/', 'sw_' + path.strip('/').replace('/', '_') + '.html')
    tid = re.search(r'tournamentId:\s*"([A-Za-z0-9]+)"', h or '')
    sid = re.search(r'tournamentStageId:\s*"([A-Za-z0-9]+)"', h or '')
    if not tid or not sid:
        return []
    t = feed(f'to_{tid.group(1)}_{sid.group(1)}_1') or ''
    rows = []
    for r in t.split('~'):
        if not r.startswith('TR÷'):
            continue
        d = parse_rec(r)
        m = re.match(r'/equipo/([^/]+)/([A-Za-z0-9]+)/', d.get('TIU', ''))
        gf, gc = (d.get('TG') or '0:0').split(':')[:2]
        rows.append({'id': d.get('TI'), 'slug': m.group(1) if m else None, 'name': html.unescape(d.get('TN', '')),
                     'pos': int(d.get('TR') or 0), 'pj': int(d.get('TM') or 0), 'g': int(d.get('TW') or 0), 'e': int(d.get('TDR') or 0),
                     'p': int(d.get('TL') or 0), 'gf': int(gf or 0), 'gc': int(gc or 0), 'pts': int(d.get('TP') or 0)})
        if not rows[-1]['pj'] and rows[-1]['pts']:
            rows[-1]['pj'] = rows[-1]['g'] + rows[-1]['e'] + rows[-1]['p']
    return rows


def team_logo(row):
    h = get(f"https://www.flashscore.es/equipo/{row['slug']}/{row['id']}/", f"team_{row['id']}.html")
    m = re.search(r'class="heading__logo[^"]*"\s+src="(https://static\.flashscore\.com/res/image/data/[^"]+)"', h or '')
    return row['id'], (m.group(1) if m else None)


# ───────────── foot-national (plantillas de National 1) ─────────────
GENERIC = {'fc', 'us', 'as', 'sc', 'club', 'football', 'de', 'du', 'la', 'le', 'les', 'et', 'en', 'association', 'sportive', 'olympique',
           'stade', 'racing', 'union', 'sporting', 'avenir', 'entente', 'es', 'ac', 'cs', 'ca', 'fca', 'sa', 'jeunesse', 'b', 'ii'}


def toks(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return [t for t in re.findall(r'[a-z0-9]+', s) if t not in GENERIC and len(t) > 1]


def fn_clubs(page):
    h = get(f'https://www.foot-national.com/data/{page}', 'fn_' + page) or ''
    out = {}
    for m in re.finditer(r'href="(\d+)-club-([^"]+?)\.html"[^>]*>(.*?)</a>', h, flags=re.S):
        if '-club-statistique' in m.group(0) or 'effectif' in m.group(2):
            continue
        name = html.unescape(re.sub(r'<[^>]+>', ' ', m.group(3))).strip()
        out.setdefault(m.group(1), {'id': m.group(1), 'slug': m.group(2), 'name': re.sub(r'\s+', ' ', name) or m.group(2).replace('-', ' ')})
    return list(out.values())


POS = {'G': 'G', 'D': 'D', 'DC': 'D', 'DD': 'D', 'DG': 'D', 'L': 'D', 'M': 'M', 'MC': 'M', 'MD': 'M', 'MG': 'M', 'MO': 'M', 'MDF': 'M',
       'A': 'F', 'AT': 'F', 'AC': 'F', 'AG': 'F', 'AD': 'F', 'BU': 'F'}


def fn_squad(club):
    h = get(f"https://www.foot-national.com/data/{club['id']}-club-effectif-{club['slug']}.html", f"fn_eff_{club['id']}.html") or ''
    i = h.find('<th class="min-font">Pos</th>')
    j = h.find('</table>', i)
    out = []
    for tr in re.findall(r'<tr>\s*<td></td>(.*?)</tr>', h[i:j], flags=re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, flags=re.S)
        if len(tds) < 5:
            continue
        pos = re.sub(r'<[^>]+>', '', tds[0]).strip().upper()
        nm = re.search(r'joueur-football-[^"]+\.html">\s*([^<]+)</a>', tds[1])
        flag = re.search(r'drapeaux/([a-z]{2})\.png', tds[1])
        age = re.search(r'(\d+)\s*<span', tds[4])
        hgt = re.search(r'(\d\.\d\d)\s*m', tds[2])
        if not nm:
            continue
        parts = html.unescape(nm.group(1)).split()
        # «Apellido(s) Nombre» → «Nombre Apellido(s)»
        name = ' '.join(parts[-1:] + parts[:-1]) if len(parts) >= 2 else ' '.join(parts)
        name = ' '.join(w if not w.isupper() or len(w) <= 3 else w.capitalize() for w in name.split())
        out.append({'name': name, 'pos': POS.get(pos, 'M'), 'flag': flag.group(1) if flag else None,
                    'age': int(age.group(1)) if age else None, 'h': float(hgt.group(1)) if hgt else None})
    return out


def main():
    res = {'leagues': {}, 'teams': {}}
    for lid, groups in LEAGUES.items():
        res['leagues'][lid] = {'groups': []}
        for g in groups:
            rows = standings(g[1])
            res['leagues'][lid]['groups'].append({'name': g[0], 'rows': rows})
            print(f'{lid} {g[0]}: {len(rows)} equipos', flush=True)
            # plantillas de foot-national (Francia)
            if len(g) > 2:
                cl = fn_clubs(g[2])
                # emparejamiento uno a uno: cobertura + coincidencia de la primera palabra + Jaccard
                pairs = []
                for ri, r in enumerate(rows):
                    a = toks(r['name'])
                    for ci, c in enumerate(cl):
                        bl = toks(c['slug'].replace('-', ' '))
                        b = set(bl + toks(c['name']))
                        if not a or not b:
                            continue
                        cov = len(set(a) & b) / len(set(a))
                        if cov < 0.5:
                            continue
                        first = 0.3 if bl and bl[0] == a[0] else 0
                        pairs.append((cov + first + 0.1 * len(set(a) & b) / len(set(a) | b), ri, ci))
                used_r, used_c = set(), set()
                for sc, ri, ci in sorted(pairs, reverse=True):
                    if ri in used_r or ci in used_c:
                        continue
                    used_r.add(ri); used_c.add(ci)
                    rows[ri]['fn'] = cl[ci]
    allrows = [r for L in res['leagues'].values() for gr in L['groups'] for r in gr['rows']]
    with ThreadPoolExecutor(6) as ex:
        for tid, logo in ex.map(team_logo, allrows):
            res['teams'].setdefault(tid, {})['logo'] = logo
    fn_rows = [r for r in allrows if r.get('fn')]
    with ThreadPoolExecutor(4) as ex:
        for r, sq in zip(fn_rows, ex.map(lambda r: fn_squad(r['fn']), fn_rows)):
            res['teams'][r['id']]['players'] = sq
            res['teams'][r['id']]['fn'] = r['fn']['name']
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    nl = sum(1 for t in res['teams'].values() if t.get('logo'))
    ns = [len(t.get('players') or []) for t in res['teams'].values() if 'players' in t]
    print('flashscore_raw.json', len(allrows), 'equipos', nl, 'con escudo', len(ns), 'plantillas FN', sum(ns), 'jugadores',
          os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
