#!/usr/bin/env python3
"""Páginas públicas de competiciones de FotMob (HTML con __NEXT_DATA__): nombre, país, color oficial de la competición
(«leagueColor») y ligas a las que se asciende o desciende («targetLeague» de la leyenda de la clasificación).

La API JSON de FotMob pide ahora autenticación (401); las páginas web siguen siendo públicas. Caché en
~/.cache/fotmob_pages (no se sube). Uso desde otros scripts:  from fm_pages import league_info
"""
import json, os, re, time, random, urllib.request

CACHE = os.path.expanduser('~/.cache/fotmob_pages')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
os.makedirs(CACHE, exist_ok=True)


def _get(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html'})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception:
            time.sleep(1.2 * (k + 1) + random.random())
    return None


def _targets(o, out):
    if isinstance(o, dict):
        t = o.get('targetLeague')
        if isinstance(t, dict) and t.get('id'):
            out.append({'id': t['id'], 'name': t.get('name'), 'key': o.get('tKey') or t.get('tKey')})
        for v in o.values():
            _targets(v, out)
    elif isinstance(o, list):
        for v in o:
            _targets(v, out)


def league_info(fid):
    """{id, name, short, country, color, type, targets: [{id, name, key}]} o None (página que no existe)."""
    path = f'{CACHE}/league_{fid}.json'
    if os.path.exists(path):
        return json.load(open(path))
    h = _get(f'https://www.fotmob.com/leagues/{fid}/overview/x')
    info = None
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h or '', re.S)
    if m:
        pp = (json.loads(m.group(1)).get('props') or {}).get('pageProps') or {}
        d = pp.get('details') or {}
        if d.get('id'):
            tg = []
            _targets({'table': pp.get('table'), 'overview': (pp.get('overview') or {}).get('table')}, tg)
            seen, uniq = set(), []
            for t in tg:
                k = (t['id'], t['key'])
                if k not in seen:
                    seen.add(k)
                    uniq.append(t)
            info = {'id': d.get('id'), 'name': d.get('name'), 'short': d.get('shortName'), 'country': d.get('country'),
                    'color': d.get('leagueColor'), 'type': d.get('type'), 'targets': uniq}
    json.dump(info, open(path, 'w'))
    time.sleep(0.25 + random.random() * 0.25)
    return info


if __name__ == '__main__':
    import sys
    for a in sys.argv[1:]:
        print(json.dumps(league_info(int(a)), ensure_ascii=False))
