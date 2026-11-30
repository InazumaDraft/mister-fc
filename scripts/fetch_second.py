#!/usr/bin/env python3
"""Segundas divisiones de los países que solo tenían una (temporada 2026/27, o 2026 en las ligas de año natural).

  python3 fetch_second.py   → scripts/second_raw.json   (mismo formato que lower_raw.json)

Fuentes, por orden de preferencia (las de FotMob van aparte, en FOTMOB_LEAGUES de world_meta.py):
  · 365scores: clasificación y grupos, plantillas (posición, dorsal, edad, nacimiento, altura, nacionalidad), colores
    y escudo de 256 px.
  · Flashscore/Soccerway: clasificación y escudo de 100 px de la ficha del equipo (sin plantilla: se genera).
  · en.wikipedia (ligas que no cubre nadie más): equipos de la tabla «Teams»/«Stadiums and locations» del artículo
    de la temporada y escudo de la ficha de cada club (sin plantilla: se genera).
build_world.py los construye como las ligas de FotMob (ids estables a partir de la clave de cada equipo).
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch_lower as FL  # noqa: E402  (get con caché, logos y posiciones de 365scores)
import fetch_flashscore as FF  # noqa: E402  (clasificaciones y escudos de Flashscore)
from world_meta import ASSOC  # noqa: E402

OUT = os.path.join(HERE, 'second_raw.json')

# nuestro id → competición de 365scores
S365 = {
    'ALB2': 7540, 'ALG2': 5802, 'BLR2': 5671, 'BOL2': 5833, 'CRC2': 7514, 'CRO2': 5515, 'ECU2': 5497, 'EGY2': 6994,
    'EST2': 5605, 'GEO2': 8263, 'GUA2': 7610, 'LTU2': 5818, 'MAR2': 5651, 'PAN2': 8124, 'PAR2': 5667, 'PER2': 584,
    'RSA2': 5822, 'SLV2': 9121, 'SRB2': 5522, 'TUN2': 555, 'UKR2': 397, 'UAE2': 5449,
}
# nuestro id → [(nombre del grupo, ruta de Flashscore/Soccerway)]
FS = {
    'ARM2': [('First League', '/armenia/first-league/')],
    'AZE2': [('Birinci Liqa', '/azerbaiyan/i-liqa/')],
    'BIH2': [('Prva liga FBiH', '/bosnia-y-herzegovina/prva-liga-fbih/'), ('Prva liga RS', '/bosnia-y-herzegovina/prva-liga-rs/')],
    'GHA2': [('Division One League', '/ghana/division-one-league/')],
    'KAZ2': [('First League', '/kazajistan/first-league/')],
    'LVA2': [('1. līga', '/letonia/1-liga/')],
    'MDA2': [('Liga 1', '/moldavia/liga-1/')],
    'MKD2': [('Vtora liga', '/macedonia-del-norte/2-mfl/')],
    'NGA2': [('Nigeria National League', '/nigeria/nnl/')],
    'SVN2': [('2. SNL', '/eslovenia/2-snl/')],
    'UZB2': [('Pro Liga', '/uzbekistan/pro-liga/')],
    'VIE2': [('V.League 2', '/vietnam/v-league-2/')],
    'IDN2': [('Championship', '/indonesia/championship/')],
}
POS365 = {1: 'GK', 2: 'DF', 3: 'MF', 4: 'FW'}


def country_en(lid):
    a = ASSOC[lid[:3]]
    return a[1]


# siglas que las fuentes escriben con minúsculas («Js Azazga», «Usm Oujda», «Fk Neptunas»)
ABBR = {'js', 'jsm', 'jsk', 'mo', 'nrb', 'cr', 'irb', 'mc', 'kf', 'em', 'as', 'oc', 'us', 'co', 'usm', 'fk', 'fc', 'sc', 'cd', 'ad', 'ca', 'cs',
        'ac', 'rc', 'wa', 'na', 'asm', 'es', 'mca', 'ss', 'sk', 'nk', 'hnk', 'ofk', 'fa', 'ii', 'iii', 'bfa', 'jk', 'jfk', 'cf', 'ud', 'pfc',
        'fcm', 'vc', 'kac', 'ada', 'abs', 'ucsa', 'jrb', 'cdf', 'aff', 'sd', 'udelas', 'umecit', 'pfa', 'bp', 'nfa', 'vh', 'cdj', 'pac', 'adet',
        'uni', 'ues', 'sesa', 'nwu', 'fdu', 'fsv', 'tsc', 'ofi', 'pvf', 'cand', 'hcmc', 'scc', 'kenitra', 'jsk', 'ksk', 'gosk', 'tosk', 'bkma',
        'rfs', 'jdfs', 'ppk', 'fcsb', 'fcm', 'rsb', 'wac', 'olm', 'csm', 'sp', 'eg', 'egs', 'bs', 'ca', 'jsmb', 'umc', 'cfc', 'afc'}
LOWER = {'de', 'del', 'da', 'do', 'dos', 'das', 'y', 'e', 'du', 'des'}
FIX = {'WA Power': 'Wa Power', 'Bate Borisov II': 'BATE Borisov II'}


def norm_name(n):
    """Nombre limpio: filiales reconocibles por build_world («RFS-2» → «RFS 2», «Tauro FC Sub20» → «Tauro FC II»,
    «Sport Huancayo (Reserva)» → «Sport Huancayo II», «Dinamo Minsk II Reserve» → «Dinamo Minsk II») y siglas en mayúsculas."""
    n = re.sub(r'\s+', ' ', n or '').strip()
    n = re.sub(r'\s*\((Reserva|Reserves?)\)$', ' II', n, flags=re.I)
    n = re.sub(r'\s+(II|2|B)\s+Reserves?$', r' \1', n, flags=re.I)
    n = re.sub(r'\s+Reserves?$', ' II', n, flags=re.I)
    n = re.sub(r'\s+Under-2[13]$', ' II', n, flags=re.I)
    n = re.sub(r'\s+Sub[- ]?20$', ' II', n, flags=re.I)
    n = re.sub(r'-(2|II|B|M)$', r' \1', n)
    n = re.sub(r'\bC\.\s?D\.\s', 'CD ', n)
    n = re.sub(r'\bF\.\s?C\.(?=\s|$)', 'FC', n)
    out = []
    for i, w in enumerate(n.split(' ')):
        lw = w.lower()
        if lw in ABBR and w.isalpha():
            w = w.upper()
        elif i > 0 and lw in LOWER:
            w = lw
        elif len(w) > 3 and w.isalpha() and any(ch.isupper() for ch in w[1:]) and any(ch.islower() for ch in w):
            w = w[0].upper() + w[1:].lower()  # «KASserine» → «Kasserine»
        out.append(w)
    n = ' '.join(out)
    return FIX.get(n, n)


MERGE = {'ECU2', 'PER2', 'MDA2'}  # segunda fase dividida en grupos: se usa la tabla completa


def s365_league(lid, comp):
    d = json.loads(FL.get(f'{FL.S365}/standings/?{FL.S365_Q}&competitions={comp}', ttl_days=3) or '{}')
    sts = d.get('standings') or []
    if not sts:
        print(f'!! {lid}: 365scores sin clasificación ({comp})')
        return None, {}
    st = max(sts, key=lambda s: len(s.get('rows') or []))
    gname = {g.get('num'): g.get('name') for g in (st.get('groups') or [])}
    groups, teams = {}, {}
    comps = [r['competitor'] for r in st['rows']]

    def squad(c):
        sq = json.loads(FL.get(f'{FL.S365}/squads/?{FL.S365_Q}&competitors={c["id"]}', ttl_days=7) or '{}')
        cty = {x['id']: x['name'] for x in sq.get('countries', [])}
        pl = []
        for a in ((sq.get('squads') or [{}])[0].get('athletes') or []):
            pos = POS365.get((a.get('position') or {}).get('id'))
            if not pos or not a.get('name'):
                continue  # cuerpo técnico
            pl.append({'name': a['name'], 'pos': pos, 'num': a['jerseyNum'] if (a.get('jerseyNum') or -1) > 0 else None,
                       'nat': cty.get(a.get('nationalityId')), 'birth': (a.get('birthdate') or '')[:10] or None,
                       'age': a.get('age'), 'h': round(a['height'] / 100, 2) if a.get('height') else None, 'imp': 1})
        return c['id'], pl
    with ThreadPoolExecutor(6) as ex:
        squads = dict(ex.map(squad, comps))
    for r in st['rows']:
        c = r['competitor']
        key = f's365:{c["id"]}'
        name = norm_name(c['name'])
        teams[key] = {'name': name, 'short': norm_name(c.get('shortName') or c['name']), 'country': country_en(lid), 'city': None,
                      'venue': None, 'cap': None,
                      'crest': FL.s365_logo(c['id'], c.get('imageVersion') or 1) if c.get('imageVersion') else None, 'crestSrc': '365scores',
                      'color': c.get('color'), 'color2': c.get('awayColor'), 'players': squads.get(c['id']) or [],
                      'src': '365scores' if squads.get(c['id']) else None, 's365': c['id']}
        g = r.get('groupNum') or 0
        groups.setdefault(g, []).append({'id': key, 'pj': r.get('gamePlayed', 0), 'g': r.get('gamesWon', 0), 'e': r.get('gamesEven', 0),
                                         'p': r.get('gamesLost', 0), 'gf': int(r.get('for', 0) or 0), 'gc': int(r.get('against', 0) or 0),
                                         'pts': int(r.get('points', 0) or 0), 'pos': r.get('position', 0)})
    if lid in MERGE and len(groups) > 1:
        allr = [r for rows in groups.values() for r in rows]
        allr.sort(key=lambda x: (-x['pts'], -(x['gf'] - x['gc']), -x['gf']))
        for i, r in enumerate(allr):
            r['pos'] = i + 1
        groups = {0: allr}
    out = [{'name': gname.get(g) or (f'Grupo {g}' if len(groups) > 1 else ''), 'rows': sorted(rows, key=lambda x: x['pos'])}
           for g, rows in sorted(groups.items())]
    return {'groups': out}, teams


def fs_groups(path):
    """Clasificación de Flashscore separada por grupos (registros «TD/TE» del feed, p. ej. las zonas de Ghana)."""
    import html as _html
    h = FF.get(f'https://es.soccerway.com{path}clasificacion/', 'sw_' + path.strip('/').replace('/', '_') + '.html')
    tid = re.search(r'tournamentId:\s*"([A-Za-z0-9]+)"', h or '')
    sid = re.search(r'tournamentStageId:\s*"([A-Za-z0-9]+)"', h or '')
    if not tid or not sid:
        return []
    t = FF.feed(f'to_{tid.group(1)}_{sid.group(1)}_1') or ''
    groups, cur = [], None
    for rec in t.split('~'):
        if rec.startswith('TD÷'):
            d = FF.parse_rec(rec)
            cur = {'name': d.get('TE') or '', 'rows': []}
            groups.append(cur)
            continue
        if not rec.startswith('TR÷'):
            continue
        if cur is None:
            cur = {'name': '', 'rows': []}
            groups.append(cur)
        d = FF.parse_rec(rec)
        m = re.match(r'/equipo/([^/]+)/([A-Za-z0-9]+)/', d.get('TIU', ''))
        gf, gc = (d.get('TG') or '0:0').split(':')[:2]
        r = {'id': d.get('TI'), 'slug': m.group(1) if m else None, 'name': _html.unescape(d.get('TN', '')), 'pos': int(d.get('TR') or 0),
             'pj': int(d.get('TM') or 0), 'g': int(d.get('TW') or 0), 'e': int(d.get('TDR') or 0), 'p': int(d.get('TL') or 0),
             'gf': int(gf or 0), 'gc': int(gc or 0), 'pts': int(d.get('TP') or 0)}
        if not r['pj'] and r['pts']:
            r['pj'] = r['g'] + r['e'] + r['p']
        cur['rows'].append(r)
    return [g for g in groups if g['rows']]


def fs_league(lid, paths):
    groups, teams = [], {}
    for gname, path in paths:
        sub = fs_groups(path)
        if not sub:
            print(f'!! {lid}: Flashscore sin clasificación ({path})')
            continue
        rows = [r for g in sub for r in g['rows']]
        with ThreadPoolExecutor(6) as ex:
            logos = dict(ex.map(FF.team_logo, rows))
        for g in sub:
            out_rows = []
            for r in g['rows']:
                key = f'fs:{r["id"]}'
                teams[key] = {'name': norm_name(r['name']), 'short': norm_name(r['name']), 'country': country_en(lid), 'city': None, 'venue': None,
                              'cap': None, 'crest': logos.get(r['id']), 'crestSrc': 'flashscore', 'color': None, 'color2': None, 'players': [],
                              'src': None}
                out_rows.append({'id': key, **{k: r[k] for k in ('pj', 'g', 'e', 'p', 'gf', 'gc', 'pts', 'pos')}})
            name = g['name'] if len(sub) > 1 else (gname if len(paths) > 1 else '')
            groups.append({'name': name, 'rows': out_rows})
    if lid in MERGE and len(groups) > 1:
        allr = [r for g in groups for r in g['rows']]
        allr.sort(key=lambda x: (-x['pts'], -(x['gf'] - x['gc']), -x['gf']))
        for i, r in enumerate(allr):
            r['pos'] = i + 1
        groups = [{'name': '', 'rows': allr}]
    return ({'groups': groups} if groups else None), teams


RESERVE = re.compile(r'\s(B|II|2|U2[13]|M)$')

# Ligas que no cubre ninguna de las fuentes anteriores: artículo de la temporada en Wikipedia (tablas «sports table»;
# Honduras, tabla de participantes por grupos de es.wikipedia). Grupos que se usan de cada artículo.
WIKI = {
    'CAN2': ('en.wikipedia.org', '2026 Ontario Premier League season', [0], None),
    'IRQ2': ('en.wikipedia.org', '2026–27 Iraqi Premier Division League', [0], None),
    'MAS2': ('en.wikipedia.org', '2026–27 Malaysia A1 Semi-Pro League', [0], None),
    'NZL2': ('en.wikipedia.org', '2026 New Zealand National League', [0, 1, 2], ['Northern League', 'Central League', 'Southern League']),
    'TAN2': ('en.wikipedia.org', '2025–26 Tanzanian Championship League', [0], None),
    'HON2': ('es.wikipedia.org', 'Liga de Ascenso de Honduras', 'grupos', None),
}
S365_COUNTRY = {'CAN2': 'Canada', 'IRQ2': 'Iraq', 'MAS2': 'Malaysia', 'NZL2': 'New Zealand', 'TAN2': 'Tanzania', 'HON2': 'Honduras'}


def _blocks(txt, start):
    out, i = [], 0
    while True:
        i = txt.find(start, i)
        if i < 0:
            return out
        depth, j = 0, i
        while j < len(txt):
            if txt.startswith('{{', j):
                depth += 1; j += 2; continue
            if txt.startswith('}}', j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        out.append((i, txt[i:j]))
        i = j


def _link(v):
    m = re.search(r'\[\[([^|\]]+)(?:\|([^\]]+))?\]\]', v or '')
    if m:
        return m.group(1).strip(), (m.group(2) or m.group(1)).strip()
    return None, FL.plain(v or '').strip()


def sports_tables(txt):
    """Grupos de los {{#invoke:sports table}} del artículo: [[(código, enlace, nombre, {pj, g, e, p, gf, gc})]]."""
    groups = []
    blocks = sorted(_blocks(txt, '{{#invoke:sports table') + _blocks(txt, '{{#invoke:Sports table'))
    for _, b in blocks:
        b = re.sub(r'<!--.*?-->', '', b, flags=re.S)
        params = {}
        for part in re.split(r'\n\s*\||\|(?=\s*[A-Za-z_0-9]+\s*=)', b):
            if '=' in part:
                k, v = part.split('=', 1)
                params[k.strip().lower()] = v.strip()
        order = [x.strip() for x in re.split(r'[,\s]+', params.get('team_order', '')) if x.strip()]
        if not order:
            order = [params[k] for k in sorted((k for k in params if re.fullmatch(r'team\d+', k)), key=lambda k: int(k[4:]))]
        rows = []
        for code in order:
            nm = params.get(f'name_{code.lower()}') or code
            link, name = _link(nm)
            num = lambda k: int(re.sub(r'\D', '', params.get(f'{k}_{code.lower()}', '') or '0') or 0)
            w, d, l = num('win'), num('draw'), num('loss')
            rows.append((code, link, name, {'pj': w + d + l, 'g': w, 'e': d, 'p': l, 'gf': num('gf'), 'gc': num('ga'), 'pts': 3 * w + d}))
        if rows:
            groups.append(rows)
    return groups


def hon_groups(txt):
    i = txt.find('Temporada 2026-2027')
    j = txt.find('\n|}', i)
    body = txt[i:j]
    groups, cur = [], None
    for chunk in re.split(r'\n\|-[^\n]*', body):
        g = re.search(r'Grupo\s+([A-Z])', chunk)
        if g and '[[' not in chunk.split('Grupo')[0][-5:] and chunk.strip().startswith('!'):
            cur = []
            groups.append((f'Grupo {g.group(1)}', cur))
            continue
        cells = [c.strip() for c in re.split(r'\|\||\n\|', '\n' + chunk.strip()) if c.strip() and not c.strip().startswith('!')]
        cells = [c.lstrip('|').strip() for c in cells]
        cells = [c for c in cells if c]
        if cur is None or not cells or '[[' not in cells[0]:
            continue
        link, name = _link(cells[0])
        city = _link(cells[1])[1] if len(cells) > 1 else None
        venue = _link(cells[2])[1] if len(cells) > 2 else None
        cap = int(re.sub(r'\D', '', cells[3]) or 0) or None if len(cells) > 3 else None
        cur.append((None, link, name, {'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'pts': 0}, city, venue, cap))
    return groups


def fs_crest(name, country):
    """Escudo de Flashscore buscando el equipo por nombre (mismo país y nombre equivalente)."""
    import urllib.request, urllib.parse
    ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
    for q in dict.fromkeys([name, re.sub(r'^(CD|KF|FK|FC|Club Deportivo)\s+|\s+(FC|SC)$', '', name).strip()]):
        try:
            req = urllib.request.Request('https://s.livesport.services/api/v2/search/?q=' + urllib.parse.quote(q) + '&lang-id=1&type-ids=1,2,3,4&project-id=2&project-type-id=1',
                                         headers={'User-Agent': ua, 'Accept': 'application/json', 'Referer': 'https://www.flashscore.com/'})
            res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        except Exception:
            res = []
        for x in res:
            typ = x.get('type', {}).get('name') if isinstance(x.get('type'), dict) else x.get('type')
            # el nombre tiene que ser el mismo (sin siglas genéricas), no basta con la primera palabra («Western» ≠ «Western Springs»)
            a = [t for t in FL.norm(x.get('name', '')).split() if t not in FL.GEN]
            b = [t for t in FL.norm(q).split() if t not in FL.GEN]
            if typ == 'Team' and (x.get('defaultCountry') or {}).get('name') == country and x.get('images') and a and b and (set(a) <= set(b) or set(b) <= set(a)):
                return 'https://static.flashscore.com/res/image/data/' + x['images'][0]['path']
    return None


def wiki_team(host, link, name, lid):
    """Escudo, estadio, ciudad y plantilla de la ficha del club en Wikipedia (si tiene artículo)."""
    import fetch_wiki_squads as FWS
    info = {'crest': None, 'venue': None, 'city': None, 'players': []}
    if link:
        real, txt = FWS.wikitext(host, [link]).get(link, (None, ''))
        ib = FL.infobox(txt or '')
        logo = ib.get('image') or ib.get('logo') or ib.get('escudo') or ib.get('imagen')
        if logo:
            info['crest'] = FL.wiki_file_url(logo, host)
        info['venue'] = FL.plain(ib.get('ground') or ib.get('stadium') or ib.get('estadio') or '') or None
        info['city'] = FL.plain(ib.get('location') or ib.get('ciudad') or '') or None
        try:
            pl = FWS.parse_es(txt or '') if host.startswith('es') else FWS.parse_en(txt or '')
        except Exception:
            pl = []
        if len(pl) >= 14:
            info['players'] = [{'name': p['name'], 'pos': p.get('pos') or 'MF', 'num': p.get('num'), 'nat': p.get('nat'), 'birth': p.get('birth'),
                                'age': p.get('age'), 'h': None, 'link': p.get('link')} for p in pl]
    return info


def wiki_league(lid):
    import fetch_wiki_squads as FWS
    host, title, sel, names = WIKI[lid]
    real, txt = FWS.wikitext(host, [title]).get(title, (None, ''))
    if sel == 'grupos':
        raw = hon_groups(txt)
    else:
        tabs = sports_tables(txt)
        raw = [((names[k] if names else ''), [r + (None, None, None) for r in tabs[i]]) for k, i in enumerate(sel) if i < len(tabs)]
    # los clubes que ya juegan la primera no entran (las ligas regionales de Nueva Zelanda incluyen a los de la National
    # League; los artículos de la temporada anterior, a los que acaban de ascender, p. ej. en Tanzania)
    skip = set()
    wpath = os.path.join(os.path.dirname(HERE), 'src/data/world/world.json')
    if os.path.exists(wpath):
        w = json.load(open(wpath))
        cl = {c['id']: c for c in w['clubs']}
        first = next((L for L in w['leagues'] if L['id'] == lid[:3] + '1'), None)
        if first:
            skip = {' '.join(t for t in FWS.norm(cl[t]['name']) if t not in FWS.GENERIC) for t in first['teams']}
    cid = None
    try:
        cc = json.load(open('/tmp/s365_comps.json'))
        cid = next((c['id'] for c in cc['countries'] if c['name'] == S365_COUNTRY[lid]), None)
    except Exception:
        pass
    groups, teams = [], {}
    for gname, rows in raw:
        out_rows = []
        for i, (code, link, name, st, city, venue, cap) in enumerate(rows):
            key_name = ' '.join(t for t in FWS.norm(name) if t not in FWS.GENERIC)
            if key_name in skip or any(key_name and len(x.split()) >= 2 and len(key_name.split()) >= 2 and (key_name in x or x in key_name) for x in skip):
                continue
            info = wiki_team(host, link, name, lid)
            crest, csrc = info['crest'], 'wikipedia'
            if not crest and cid:
                c3 = FL.s365_search(name, cid)
                if c3 and c3.get('imageVersion'):
                    crest, csrc = FL.s365_logo(c3['id'], c3['imageVersion']), '365scores'
            if not crest:
                crest = fs_crest(name, S365_COUNTRY[lid])
                csrc = 'flashscore'
            key = f'wk:{lid}:{FWS.norm(link or name) and "-".join(FWS.norm(link or name))}'
            teams[key] = {'name': norm_name(name), 'short': norm_name(name), 'country': country_en(lid), 'city': city or info['city'],
                          'venue': venue or info['venue'], 'cap': cap, 'crest': crest, 'crestSrc': csrc if crest else None, 'color': None,
                          'color2': None, 'players': info['players'], 'src': 'wiki' if info['players'] else None}
            out_rows.append({'id': key, 'pos': len(out_rows) + 1, **st})
        groups.append({'name': gname if len(raw) > 1 else '', 'rows': out_rows})
    return ({'groups': groups} if any(g['rows'] for g in groups) else None), teams


def wiki_fill(out, lids):
    """Plantillas de Wikipedia (es/en) para los equipos sin plantilla de la fuente (no para filiales)."""
    import fetch_wiki_squads as FWS
    todo = []
    for lid in lids:
        L = out['leagues'].get(lid)
        if not L:
            continue
        rows = [r for g in L['groups'] for r in g['rows']]
        for r in rows:
            t = out['teams'][r['id']]
            mine = set(x for x in FWS.norm(t['name']) if x not in FWS.GENERIC)
            FWS.OTHER.setdefault(lid, {})[r['id']] = set(x for o in rows if o['id'] != r['id'] for x in FWS.norm(out['teams'][o['id']]['name'])
                                                          if x not in FWS.GENERIC and len(x) >= 4) - mine
            if len(t['players']) < 14 and not RESERVE.search(t['name']):
                todo.append((lid, r['id'], t['name'], lid[:3]))
    print('equipos a buscar en Wikipedia:', len(todo), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(FWS.resolve, todo))
    found = {k: v for k, v in res.items() if v}
    links = [p['link'] for v in found.values() if v['host'].startswith('en') for p in v['players'] if p.get('link') and not p.get('birth')]
    births = FWS.wikidata_births(links) if links else {}
    per = {}
    for lid, k, name, _ in todo:
        per.setdefault(lid, [0, 0])[1] += 1
        v = found.get(k)
        if not v:
            continue
        per[lid][0] += 1
        for p in v['players']:
            if p.get('link') in births:
                p['birth'] = births[p['link']]
        t = out['teams'][k]
        n0 = len(t['players'])
        t['players'] = FL.merge_players(t['players'], v['players'])
        t['src'] = t.get('src') or 'wiki'
        print(f'   {lid} {name}: +{len(t["players"]) - n0} jugadores de {v["host"]} ({v["title"]})', flush=True)
    print('Wikipedia:', len(found), 'de', len(todo), 'en', round(time.time() - t0), 's ·', ' '.join(f'{l}:{a}/{b}' for l, (a, b) in sorted(per.items())))


def main():
    if sys.argv[1:2] == ['--wiki']:
        out = json.load(open(OUT))
        wiki_fill(out, sys.argv[2:] or list(out['leagues']))
        json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
        print('second_raw.json', os.path.getsize(OUT) // 1024, 'KB')
        return
    out = {'leagues': {}, 'teams': {}}
    if os.path.exists(OUT):
        prev = json.load(open(OUT))
        out = {'leagues': prev.get('leagues', {}), 'teams': prev.get('teams', {})}
    only = set(sys.argv[1:])
    jobs = [(lid, 's365', v) for lid, v in S365.items()] + [(lid, 'fs', v) for lid, v in FS.items()] + [(lid, 'wiki', None) for lid in WIKI]
    for lid, kind, v in jobs:
        if only and lid not in only:
            continue
        L, T = s365_league(lid, v) if kind == 's365' else fs_league(lid, v) if kind == 'fs' else wiki_league(lid)
        if not L:
            continue
        # se sustituyen los equipos de esa liga
        old = {r['id'] for g in (out['leagues'].get(lid) or {}).get('groups', []) for r in g['rows']}
        for k in old:
            out['teams'].pop(k, None)
        out['leagues'][lid] = L
        out['teams'].update(T)
        n = sum(len(g['rows']) for g in L['groups'])
        npl = sum(1 for g in L['groups'] for r in g['rows'] if len(T[r['id']]['players']) >= 14)
        ncr = sum(1 for g in L['groups'] for r in g['rows'] if T[r['id']]['crest'])
        print(f"{lid}: {n} clubes en {len(L['groups'])} grupo(s) {[len(g['rows']) for g in L['groups']]} · escudo {ncr} · plantilla {npl}")
        for g in L['groups']:
            print('   ', (g['name'] + ': ') if g['name'] else '', ', '.join(T[r['id']]['name'] for r in g['rows']))
        json.dump(out, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('second_raw.json', os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
