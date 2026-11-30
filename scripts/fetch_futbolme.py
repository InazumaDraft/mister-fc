#!/usr/bin/env python3
"""Tercera Federación (5.ª categoría española) desde futbolme.com.

  python3 fetch_futbolme.py   → scripts/futbolme_raw.json

Por grupo: clasificación actual (equipos, escudo, puntos…). Por equipo: plantilla (nombre completo,
nombre deportivo y goles) y ficha (estadio, localidad, aforo). Caché en ~/.cache/futbolme_cache.
"""
import html, json, os, re, sys, time, random, urllib.request
from concurrent.futures import ThreadPoolExecutor

CACHE = os.path.expanduser('~/.cache/futbolme_cache')
OUT = os.path.join(os.path.dirname(__file__), 'futbolme_raw.json')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
BASE = 'https://futbolme.com'
os.makedirs(CACHE, exist_ok=True)

# Grupo → id de torneo en futbolme (temporada en curso)
GROUPS = {1: 3076, 2: 3067, 3: 3063, 4: 3064, 5: 3070, 6: 3078, 7: 3073, 8: 3068, 9: 3079, 10: 3080,
          11: 3065, 12: 3077, 13: 3074, 14: 3069, 15: 3075, 16: 3081, 17: 3071, 18: 3066}
REGION = {1: 'Galicia', 2: 'Asturias', 3: 'Cantabria', 4: 'País Vasco', 5: 'Cataluña', 6: 'C. Valenciana', 7: 'Madrid',
          8: 'Castilla y León', 9: 'Andalucía Oriental y Melilla', 10: 'Andalucía Occidental y Ceuta', 11: 'Islas Baleares',
          12: 'Canarias', 13: 'Región de Murcia', 14: 'Extremadura', 15: 'Navarra', 16: 'La Rioja', 17: 'Aragón',
          18: 'Castilla-La Mancha'}


def get(url, cache_name, tries=4):
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path):
        return open(path, encoding='utf-8').read()
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'es-ES,es;q=0.9'})
            with urllib.request.urlopen(req, timeout=40) as r:
                txt = r.read().decode('utf-8', 'ignore')
            open(path, 'w', encoding='utf-8').write(txt)
            return txt
        except Exception:
            time.sleep(1.5 * (k + 1) + random.random())
    return None


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(s or '')).strip()


def parse_group(h):
    i = h.find('id="latabla"')
    j = h.find('</table>', i)
    rows = []
    for tr in re.findall(r'<tr data-bk.*?</tr>', h[i:j], flags=re.S):
        m = re.search(r'href="/resultados-directo/equipo/([^/"]+)/(\d+)', tr)
        if not m:
            continue
        crest = re.search(r'src="(/static/img/club/escudo\d+\.png)"', tr)
        short = re.search(r'd-inline-block d-sm-none">([^<]*)<', tr)
        name = re.search(r'd-none d-sm-inline-block">([^<]*)<', tr)
        nums = [int(x) for x in re.findall(r'>\s*(?:<b>)?\s*(-?\d+)\s*(?:</b>)?\s*</(?:a|td)>', tr)]
        # orden de columnas: P, Pts, Ju, Ga, Em, Pe, Fv, Cn, Di
        if len(nums) < 9:
            continue
        pos, pts, pj, g, e, p, gf, gc = nums[:8]
        rows.append({'id': int(m.group(2)), 'slug': m.group(1), 'name': clean(name.group(1) if name else m.group(1)),
                     'short': clean(short.group(1) if short else ''), 'crest': BASE + crest.group(1) if crest else None,
                     'pos': pos, 'pts': pts, 'pj': pj, 'g': g, 'e': e, 'p': p, 'gf': gf, 'gc': gc})
    return rows


def parse_squad(h):
    i = h.find('contenedorCentral')
    seg = h[i:] if i >= 0 else h
    out = []
    cur = None
    # recorremos encabezados (demarcación) y fichas de jugador en orden
    for m in re.finditer(r'<h2 class="subtitulo">\s*([^<]+?)\s*</h2>|<a href=\'https://futbolme\.com/resultados-directo/jugador/[^/]+/(\d+)\' style="float:left">(.*?)<div class="col-2 text-center">(.*?)</div>', seg, flags=re.S):
        if m.group(1):
            cur = clean(m.group(1))
            continue
        pid = int(m.group(2))
        body = m.group(3)
        full = re.search(r"<span style='font-size: 15px'>\s*([^<]+?)\s*</span>", body)
        short = re.search(r'<a style="color: #7bdb00;float:left"[^>]*>\s*([^<]+?)\s*</a>', body)
        num = re.search(r'<span class="badge"[^>]*>\s*(\d*)\s*</span>', body)
        goals = re.findall(r'(\d+)\s*$', re.sub(r'<[^>]+>', ' ', m.group(4)).strip())
        if not full:
            continue
        out.append({'pid': pid, 'name': clean(full.group(1)), 'short': clean(short.group(1)) if short else None,
                    'num': int(num.group(1)) if num and num.group(1) else None, 'goals': int(goals[0]) if goals else 0,
                    'dem': cur if cur and cur not in ('Senior Masculino',) else None})
    # sin duplicados
    seen, res = set(), []
    for p in out:
        if p['pid'] in seen:
            continue
        seen.add(p['pid'])
        res.append(p)
    return res


def parse_datos(h):
    i = h.find('contenedorCentral')
    seg = h[i:i + 20000] if i >= 0 else h
    t = re.sub(r'<script.*?</script>', ' ', seg, flags=re.S)
    t = re.sub(r'<[^>]+>', '|', t)
    t = re.sub(r'\s+', ' ', html.unescape(t))
    t = re.sub(r'(\| ?)+', '|', t)
    parts = [x.strip() for x in t.split('|') if x.strip()]
    out = {'stadium': None, 'address': None, 'city': None, 'cap': None, 'full': None, 'kit': None}
    for k, x in enumerate(parts):
        if x.startswith('Capacidad:'):
            try:
                out['cap'] = int(re.sub(r'[^\d]', '', x) or 0) or None
            except ValueError:
                pass
        if x.startswith('Año de inauguración') and k >= 2:
            out['address'] = parts[k - 1]
            out['stadium'] = parts[k - 2]
        if x == 'Datos del club' and k + 1 < len(parts):
            out['full'] = parts[k + 1]
        if x.startswith('Equipación:'):
            out['kit'] = x.split(':', 1)[1].strip()
    if out['address'] and ' - ' in out['address']:
        out['city'] = out['address'].rsplit(' - ', 1)[1].strip()
    elif out['address'] and len(out['address']) <= 45 and not re.search(r'\d', out['address']) and out['address'] not in ('Senior Masculino',):
        out['city'] = out['address'].strip()  # solo la localidad
    if out['stadium'] and out['stadium'] in ('Senior Masculino',):
        out['stadium'] = None
    return out


def fetch_team(row):
    tid, slug = row['id'], row['slug']
    sq = get(f'{BASE}/resultados-directo/equipo/{slug}/{tid}/plantilla', f'squad_{tid}.html')
    dt = get(f'{BASE}/resultados-directo/equipo/{slug}/{tid}/datos', f'datos_{tid}.html')
    return tid, {'players': parse_squad(sq) if sq else [], **(parse_datos(dt) if dt else {})}


def main():
    groups = []
    for g, tid in GROUPS.items():
        h = get(f'{BASE}/resultados-directo/torneo/tercera-federacion-grupo-{g}/{tid}/', f'group_{g}.html')
        rows = parse_group(h or '')
        groups.append({'n': g, 'name': f'Grupo {g}', 'region': REGION[g], 'rows': rows})
        print(f'Grupo {g:2} {REGION[g]:30} {len(rows)} equipos', flush=True)
    allrows = [r for gr in groups for r in gr['rows']]
    teams = {}
    t0 = time.time()
    with ThreadPoolExecutor(6) as ex:
        for i, (tid, d) in enumerate(ex.map(fetch_team, allrows)):
            teams[str(tid)] = d
            if (i + 1) % 50 == 0:
                print(f'  {i + 1}/{len(allrows)} en {time.time() - t0:.0f}s', flush=True)
    json.dump({'groups': groups, 'teams': teams}, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    n = [len(t['players']) for t in teams.values()]
    print('futbolme_raw.json', len(groups), 'grupos', len(teams), 'equipos', 'jugadores/equipo', min(n), sum(n) / len(n), max(n),
          os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
