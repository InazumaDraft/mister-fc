#!/usr/bin/env python3
"""Segundas divisiones que FotMob no cubre y que hacen falta para el formato real de su primera:
Cymru North y Cymru South (Gales, 2026/27) y Liga FUTVE 2 (Venezuela, 2026).

  python3 fetch_lower.py   → scripts/lower_raw.json

Gales: composición 2026/27 (FAW; contrastada con Transfermarkt y la constitución publicada) y clasificación actual de
thefishy.co.uk; estadio, localidad y aforo de en.wikipedia (tabla de la liga o ficha del club); escudo de la ficha de
en.wikipedia (si falta, el de 365scores); plantilla de en.wikipedia («Current squad», con fechas de Wikidata).
Venezuela: grupos y clasificación de la fase regular, plantillas (posición, edad, nacimiento, altura, nacionalidad),
colores y escudos de 365scores; estadio, ciudad y aforo de es.wikipedia («Segunda División de Venezuela 2026»).
build_world.py los construye como las ligas de FotMob (ids estables por nombre).
"""
import hashlib, html, json, os, re, time, unicodedata, urllib.parse, urllib.request

import fetch_wiki_squads as FWS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'lower_raw.json')
CACHE = os.path.expanduser('~/.cache/lower_cache')
os.makedirs(CACHE, exist_ok=True)
UA_WEB = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
S365 = 'https://webws.365scores.com/web'
S365_Q = 'appTypeId=5&langId=29&timezoneName=UTC&userCountryId=1'


def get(url, ua=UA_WEB, tries=3, ttl_days=2):
    cp = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())
    if os.path.exists(cp) and time.time() - os.path.getmtime(cp) < ttl_days * 86400:
        return open(cp, encoding='utf-8').read()
    for k in range(tries):
        try:
            t = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=40).read().decode('utf-8', 'ignore')
            open(cp, 'w', encoding='utf-8').write(t)
            return t
        except Exception:
            time.sleep(2 * (k + 1))
    return ''


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.findall(r'[a-z0-9]+', s))


GEN = {'fc', 'afc', 'f', 'c', 'a', 'cpd', 'y', 'town', 'city', 'united', 'athletic', 'sc', 'club', 'de', 'la', 'el', 'futbol'}


def key_toks(s):
    return [t for t in norm(s).split() if t not in GEN] or norm(s).split()


def same(a, b):
    ta, tb = key_toks(a), key_toks(b)
    return bool(ta and tb) and (ta[0] == tb[0] or set(ta) <= set(tb) or set(tb) <= set(ta))


def infobox(txt):
    """Parámetros de la ficha {{Infobox football club …}} (o {{Ficha de club deportivo}})."""
    m = re.search(r'\{\{\s*(Infobox football club|Infobox club|Ficha de equipo de fútbol|Ficha de club deportivo)', txt, re.I)
    if not m:
        return {}
    i, depth, j = m.start(), 0, m.start()
    while j < len(txt):
        if txt.startswith('{{', j):
            depth += 1
            j += 2
            continue
        if txt.startswith('}}', j):
            depth -= 1
            j += 2
            if depth == 0:
                break
            continue
        j += 1
    body = txt[i + 2:j - 2]
    out = {}
    for line in re.split(r'\n\s*\|', body):
        if '=' in line:
            k, v = line.split('=', 1)
            out[k.strip().lower()] = v.strip()
    return out


def plain(v):
    v = re.sub(r'<ref[^>]*>.*?</ref>|<ref[^/>]*/>', '', v or '', flags=re.S)
    v = re.sub(r'\{\{nowrap\|([^{}]*)\}\}?', r'\1', v)
    v = re.sub(r'<br\s*/?>.*', '', v, flags=re.S)
    v = re.sub(r'\{\{(?:nowrap|lang|small)\|(?:[a-z]{2}\|)?([^{}]*)\}\}', r'\1', v)
    v = re.sub(r'\{\{[^{}]*\}\}', '', v)
    v = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', v)
    return re.sub(r"'''?", '', v).strip(' ,;')


def wiki_file_url(fname, host='en.wikipedia.org', width=256):
    fname = re.sub(r'^(File|Image|Archivo|Imagen):', '', plain(fname).strip(), flags=re.I).strip()
    if not fname or not re.search(r'\.(png|svg|jpg|jpeg|gif|webp)$', fname, re.I):
        return None
    d = FWS.api(host, {'action': 'query', 'titles': 'File:' + fname, 'prop': 'imageinfo', 'iiprop': 'url|size', 'iiurlwidth': width})
    for p in (d.get('query') or {}).get('pages', []):
        ii = (p.get('imageinfo') or [{}])[0]
        if ii.get('url'):
            # las miniaturas no amplían: con originales pequeños, thumburl es el propio original
            return re.sub(r'\?utm_.*$', '', ii.get('thumburl') or ii['url'])
    return None


def s365_logo(cid, ver=1):
    return f'https://imagecache.365scores.com/image/upload/f_png,w_256,h_256,c_limit,q_auto:eco,dpr_1,d_Competitors:default1.png/v{ver}/Competitors/{cid}'


def tsdb(name, country='Wales'):
    """Equipo en TheSportsDB (escudo y estadio)."""
    url = 'https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t=' + urllib.parse.quote(name)
    if not os.path.exists(os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())):
        time.sleep(2.2)  # la clave pública limita las peticiones por minuto
    d = json.loads(get(url) or '{}')
    for x in d.get('teams') or []:
        if x.get('strSport') == 'Soccer' and x.get('strCountry') == country and same(x.get('strTeam', ''), name):
            return x
    return None


def s365_search(name, country):
    d = json.loads(get(f'{S365}/search/?{S365_Q}&query={urllib.parse.quote(name)}&filter=all') or '{}')
    for c in d.get('competitors', []):
        if c.get('countryId') == country and c.get('sportId', 1) == 1 and same(c.get('name', ''), name):
            return c
    return None


# ───────────── Gales ─────────────
# (nombre, título de en.wikipedia, localidad)
WAL = {
    'Cymru North': [
        ('Bala Town', 'Bala Town F.C.', 'Bala'), ('Bangor 1876', 'Bangor 1876 F.C.', 'Bangor'),
        ('Brickfield Rangers', 'Brickfield Rangers F.C.', 'Wrexham'), ('Buckley Town', 'Buckley Town F.C.', 'Buckley'),
        ('Caersws', 'Caersws F.C.', 'Caersws'), ('Denbigh Town', 'Denbigh Town F.C.', 'Denbigh'),
        ('Gresford Athletic', 'Gresford Athletic F.C.', 'Gresford'), ('Guilsfield', 'Guilsfield F.C.', 'Guilsfield'),
        ('Holyhead Hotspur', 'Holyhead Hotspur F.C.', 'Holyhead'), ('Llanuwchllyn', 'Llanuwchllyn F.C.', 'Llanuwchllyn'),
        ('Mold Alexandra', 'Mold Alexandra F.C.', 'Mold'), ('Newtown', 'Newtown A.F.C.', 'Newtown'),
        ('Penrhyncoch', 'Penrhyncoch F.C.', 'Penrhyn-coch'), ('Porthmadog', 'Porthmadog F.C.', 'Porthmadog'),
        ('Rhyl 1879', 'C.P.D. Y Rhyl 1879', 'Rhyl'), ('Ruthin Town', 'Ruthin Town F.C.', 'Ruthin'),
    ],
    'Cymru South': [
        ('Aberystwyth Town', 'Aberystwyth Town F.C.', 'Aberystwyth'), ('Afan Lido', 'Afan Lido F.C.', 'Port Talbot'),
        ('Baglan Dragons', 'Baglan Dragons F.C.', 'Baglan'), ('Caerau (Ely)', 'Caerau (Ely) A.F.C.', 'Cardiff'),
        ('Caerphilly Athletic', 'Caerphilly Athletic F.C.', 'Caerphilly'), ('Cardiff Draconians', 'Cardiff Draconians F.C.', 'Cardiff'),
        ('Carmarthen Town', 'Carmarthen Town A.F.C.', 'Carmarthen'), ('Llanelli Town', 'Llanelli Town A.F.C.', 'Llanelli'),
        ('Llantwit Major', 'Llantwit Major F.C.', 'Llantwit Major'), ('Newport City', 'Newport City F.C.', 'Newport'),
        ('Pontardawe Town', 'Pontardawe Town F.C.', 'Pontardawe'), ('Pontypridd United', 'Pontypridd United A.F.C.', 'Pontypridd'),
        ('Pure Swansea', 'Pure Swansea F.C.', 'Swansea'), ('Treowen Stars', 'Treowen Stars F.C.', 'Newbridge'),
        ('Trethomas Bluebirds', 'Trethomas Bluebirds A.F.C.', 'Ystrad Mynach'), ('Ynyshir Albions', 'Ynyshir Albions F.C.', 'Ynyshir'),
    ],
}
FISHY = {'Cymru North': 332, 'Cymru South': 333}
FISHY_ALIAS = {'Pure Swansea': 'Swansea University'}  # antiguo nombre del club en thefishy
# estadio y aforo de las tablas de los artículos de la liga (los que no estén, de la ficha del club)
LEAGUE_ART = {'Cymru North': 'Cymru North', 'Cymru South': 'Cymru South'}


def fishy_table(tid):
    """Clasificación general (último bloque de la página: P W D L F A GD … Pts)."""
    t = get(f'https://thefishy.co.uk/leaguetable.php?table={tid}', ttl_days=1)
    rows = []
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
        if len(c) >= 12 and c[0].isdigit() and re.match(r'^[+-]?\d+$', c[8] or 'x'):
            rows.append({'pos': int(c[0]), 'name': c[1], 'pj': int(c[2]), 'g': int(c[3]), 'e': int(c[4]), 'p': int(c[5]),
                         'gf': int(c[6]), 'gc': int(c[7]), 'pts': int(c[11])})
    # la general es el último bloque completo (antes van las de local y visitante)
    n = max((r['pos'] for r in rows), default=0)
    return rows[-n:] if n else []


def league_article_rows(title):
    t = FWS.wikitext('en.wikipedia.org', [title]).get(title, (None, ''))[1]
    m = re.search(r'\{\| class="wikitable sortable"(.*?)\n\|\}', t, re.S)
    out = {}
    if not m:
        return out
    for r in re.split(r'\n\|-', m.group(1))[1:]:
        cells = [c.strip() for c in re.split(r'\n\|\s*', '\n' + r.strip()) if c.strip()]
        link = re.search(r'\[\[([^|\]]+)', cells[0]) if cells else None
        if link and len(cells) >= 4:
            out[link.group(1)] = {'city': plain(cells[1]), 'venue': plain(cells[2]), 'cap': int(re.sub(r'\D', '', cells[3]) or 0) or None}
    return out


def wales(espn_ids):
    leagues, teams = {}, {}
    titles = [t for g in WAL.values() for _, t, _ in g]
    texts = FWS.wikitext('en.wikipedia.org', titles)
    art = {}
    for g in WAL:
        art.update(league_article_rows(LEAGUE_ART[g]))
    for gname, clubs in WAL.items():
        table = fishy_table(FISHY[gname])
        rows = []
        for name, title, city in clubs:
            real, txt = texts.get(title, (title, ''))
            ib = infobox(txt)
            a = art.get(title) or art.get(real) or {}
            tr = next((r for r in table if same(r['name'], FISHY_ALIAS.get(name, name))), None)
            if not tr:
                print('  !! sin fila en la clasificación:', gname, name)
            key = f'wal:{norm(name).replace(" ", "-")}'
            crest = wiki_file_url(ib.get('image') or ib.get('logo') or '')
            src_crest = 'wiki' if crest else None
            ts = tsdb(name) if not crest or not (art.get(title) or {}).get('venue') and not ib.get('ground') else None
            if not crest and ts and ts.get('strBadge'):
                crest, src_crest = ts['strBadge'], 'thesportsdb'
            if not crest:
                c3 = s365_search(name, 100)
                if c3 and c3.get('imageVersion'):
                    crest, src_crest = s365_logo(c3['id'], c3['imageVersion']), '365scores'
            cap = a.get('cap') or (int(re.sub(r'\D', '', plain(ib.get('capacity', '')).split('(')[0]) or 0) or None)
            venue = a.get('venue') or plain(ib.get('ground', '')).split(',')[0] or (ts or {}).get('strStadium') or None
            pl = FWS.parse_en(txt) if txt else []
            teams[key] = {'name': name, 'short': name, 'country': 'Wales', 'city': city or a.get('city'), 'venue': venue, 'cap': cap,
                          'crest': crest, 'crestSrc': src_crest, 'wiki': real, 'players': pl, 'src': 'wiki' if pl else None}
            if name in espn_ids:
                teams[key]['espn'] = espn_ids[name]
            rows.append({'id': key, 'name': name, **({k: tr[k] for k in ('pj', 'g', 'e', 'p', 'gf', 'gc', 'pts', 'pos')} if tr else
                                                      {'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'pts': 0, 'pos': 99})})
        rows.sort(key=lambda r: r['pos'])
        leagues.setdefault('WAL2', {'groups': []})['groups'].append({'name': gname, 'rows': rows})
    # fechas de nacimiento de los jugadores con artículo
    links = [p['link'] for t in teams.values() for p in t['players'] if p.get('link')]
    births = FWS.wikidata_births(links)
    for t in teams.values():
        for p in t['players']:
            if p.get('link') in births:
                p['birth'] = births[p['link']]
    return leagues, teams


# ───────────── Venezuela ─────────────
VEN_NAME = {'Mineros De Guayana': 'Mineros de Guayana', 'Maritimo': 'Marítimo de La Guaira', 'Atletico Ávila FC': 'Atlético Ávila',
            'Atletico El Vigia': 'Atlético El Vigía', 'Puerto Cabello B': 'Academia Puerto Cabello B',
            'Club Atletico Barinas': 'Atlético Barinas', 'Yaracuyanos': 'Yaracuyanos FC', 'Real Frontera': 'Real Frontera SC'}
VEN_GROUP = {1: 'Centro Oriental', 2: 'Centro Occidental'}
POS365 = {1: 'GK', 2: 'DF', 3: 'MF', 4: 'FW'}
WIKI_SKIP = {'Atlético Barinas'}


VEN_GEN = {'deportivo', 'atletico', 'fc', 'sc', 'club', 'de', 'la', 'el', 'b', 'futbol', 'academia'}


def ven_toks(s):
    return set(norm(s.replace('"', '')).split()) - VEN_GEN


def same_ven(a, b):
    ta, tb = ven_toks(a), ven_toks(b)
    reserve = lambda x: bool(re.search(r'(\s|")B"?$', x.strip()))
    return bool(ta and tb) and (ta <= tb or tb <= ta) and reserve(a) == reserve(b)


def ven_venues():
    t = FWS.wikitext('es.wikipedia.org', ['Segunda División de Venezuela 2026']).get('Segunda División de Venezuela 2026', (None, ''))[1]
    out = {}
    i = t.find('== Información ==')
    for tb in re.findall(r'\{\| class="wikitable"(.*?)\n\|\}', t[i:], re.S):
        for r in re.split(r'\n\|-', tb)[1:]:
            r = re.sub(r'<ref[^>]*>.*?</ref>|<ref[^/>]*/>', '', r, flags=re.S)
            cells = [c.strip() for c in re.split(r'\n\|\s*', '\n' + r.strip()) if c.strip() and not c.strip().startswith('!')]
            if len(cells) >= 5:
                links = re.findall(r'\[\[(?!Archivo:|File:)(?:[^|\]]*\|)?([^\]]*)\]\]', cells[1])
                city = links[-1] if links else re.sub(r'\{\{[Bb]andera\|[^}]*\}\}|borde\|\S+', '', cells[1]).strip()
                capc = re.sub(r'\{\{formatnum\|(\d+)[^}]*\}\}', r'\1', cells[4]).split('|')[-1]
                cap = re.sub(r'\D', '', capc)
                out[plain(cells[0])] = {'city': plain(city), 'venue': plain(cells[3]), 'cap': int(cap) if cap else None}
    return out


def merge_players(base, extra):
    """Añade a la plantilla de 365scores los jugadores de Wikipedia que no estén (mismo nombre o inicial + apellido)."""
    def k(n):
        t = norm(n).split()
        return (t[0][:1] + ' ' + t[-1]) if len(t) > 1 else ' '.join(t)
    have = {norm(p['name']) for p in base} | {k(p['name']) for p in base}
    out = list(base)
    for p in extra:
        if norm(p['name']) in have or k(p['name']) in have:
            continue
        out.append({'name': p['name'], 'pos': p.get('pos') or 'MF', 'num': p.get('num'), 'nat': p.get('nat'), 'birth': p.get('birth'),
                    'age': p.get('age'), 'h': None})
    return out


def venezuela():
    d = json.loads(get(f'{S365}/standings/?{S365_Q}&competitions=5602', ttl_days=1) or '{}')
    st = d['standings'][0]
    venues = ven_venues()
    groups = {}
    teams = {}
    cty = {}
    for r in st['rows']:
        c = r['competitor']
        name = VEN_NAME.get(c['name'], c['name'])
        key = f'ven:{c["id"]}'
        v = next((x for k, x in venues.items() if same_ven(k, name)), None) or {}
        sq = json.loads(get(f'{S365}/squads/?{S365_Q}&competitors={c["id"]}') or '{}')
        for x in sq.get('countries', []):
            cty[x['id']] = x['name']
        ath = (sq.get('squads') or [{}])[0].get('athletes') or []
        pl = []
        for a in ath:
            pos = POS365.get((a.get('position') or {}).get('id'))
            if not pos or not a.get('name'):
                continue  # cuerpo técnico
            pl.append({'name': a['name'], 'pos': pos, 'num': a['jerseyNum'] if (a.get('jerseyNum') or -1) > 0 else None,
                       'nat': cty.get(a.get('nationalityId')), 'birth': (a.get('birthdate') or '')[:10] or None,
                       'age': a.get('age'), 'h': round(a['height'] / 100, 2) if a.get('height') else None})
        # más jugadores reales: la plantilla de es.wikipedia, si la hay
        # (filiales: la de Wikipedia sería la del primer equipo; Atlético Barinas: Wikipedia lo confunde con el Inter de Barinas)
        _, wk = (None, None) if re.search(r'\sB$', name) or name in WIKI_SKIP else FWS.resolve(('VEN2', key, name, 'VEN'))
        for p_ in pl:
            p_['imp'] = 1
        if wk and wk.get('players'):
            n0 = len(pl)
            pl = merge_players(pl, wk['players'])[:max(26, n0)]
            if len(pl) > n0:
                print(f'   {name}: +{len(pl) - n0} jugadores de {wk["host"]} ({wk["title"]})')
        teams[key] = {'name': name, 'short': name, 'country': 'Venezuela', 'city': v.get('city'), 'venue': v.get('venue'), 'cap': v.get('cap'),
                      'crest': s365_logo(c['id'], c.get('imageVersion') or 1) if c.get('imageVersion') else None, 'crestSrc': '365scores',
                      'color': c.get('color'), 'color2': c.get('awayColor'), 'players': pl, 'src': '365scores' if pl else None, 's365': c['id']}
        groups.setdefault(r.get('groupNum'), []).append({'id': key, 'name': name, 'pj': r.get('gamePlayed', 0), 'g': r.get('gamesWon', 0),
                                                          'e': r.get('gamesEven', 0), 'p': r.get('gamesLost', 0), 'gf': int(r.get('for', 0)),
                                                          'gc': int(r.get('against', 0)), 'pts': int(r.get('points', 0)), 'pos': r.get('position', 0)})
    # grupo A = Centro Occidental (9 equipos), B = Centro Oriental (8): así lo usa el cuadro de la fase final
    order = sorted(groups, key=lambda g: -len(groups[g]))
    return {'VEN2': {'groups': [{'name': VEN_GROUP.get(g, f'Grupo {g}'), 'rows': sorted(groups[g], key=lambda r: r['pos'])} for g in order]}}, teams


def main():
    raw = json.load(open(os.path.join(HERE, 'world_raw.json')))
    espn = {t['name']: int(t['id']) for t in (raw.get('wal.1') or {}).get('teams', [])}
    espn_ids = {'Bala Town': espn.get('Bala Town'), 'Newtown': espn.get('Newtown'), 'Aberystwyth Town': espn.get('Aberystwyth')}
    espn_ids = {k: v for k, v in espn_ids.items() if v}
    lw, tw = wales(espn_ids)
    lv, tv = venezuela()
    out = {'leagues': {**lw, **lv}, 'teams': {**tw, **tv}}
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    for lid, L in out['leagues'].items():
        for g in L['groups']:
            ts = [out['teams'][r['id']] for r in g['rows']]
            print(f"{lid} · {g['name']}: {len(ts)} clubes · con escudo {sum(1 for t in ts if t['crest'])} · con plantilla "
                  f"{sum(1 for t in ts if len(t['players']) >= 14)} · con estadio {sum(1 for t in ts if t['venue'])}")
            for t, r in zip(ts, g['rows']):
                print(f"   {r['pos']:>2} {t['name']:28} pj={r['pj']:>2} pts={r['pts']:>2} jug={len(t['players']):>2} {t.get('crestSrc') or '—':9} "
                      f"{(t['venue'] or '—')[:28]:28} {t['city'] or '—'} {t.get('cap') or ''} {'espn=' + str(t['espn']) if t.get('espn') else ''}")
    print('lower_raw.json', os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
