#!/usr/bin/env python3
"""Plantillas de Wikipedia para los equipos que FotMob no cubre (ni plantilla ni alineaciones).

  python3 fetch_wiki_squads.py   → scripts/wiki_squads.json

es.wikipedia: {{Jugador de fútbol|num|nac|nombre|pos|edad={{edad|d|m|a}}|contrato}}
en.wikipedia: {{Fs player|no|nat|pos|name}} (+ fecha de nacimiento vía Wikidata si el jugador tiene artículo)
Emparejamiento: búsqueda por nombre + validación por similitud de nombre y liga del infobox.
"""
import hashlib, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(__file__)
RAW = os.path.join(HERE, 'fotmob_raw.json')
OUT = os.path.join(HERE, 'wiki_squads.json')
CACHE = os.path.expanduser('~/.cache/wiki_cache')
os.makedirs(CACHE, exist_ok=True)
UA = 'MisterFCAssetFetcher/1.0 (https://github.com/misterfc; misterfc.dev@gmail.com) curl/8.5'
SPANISH = {'ESP', 'ARG', 'URU', 'PAN', 'CHI', 'COL', 'PAR', 'PER', 'BOL', 'ECU', 'VEN', 'MEX', 'CRC', 'HON', 'GUA', 'SLV'}

# palabras de la liga esperada en el infobox (validación del emparejamiento)
LEAGUE_KW = {
    'ESP3': ['primera federaci', 'primera rfef'], 'ESP4': ['segunda federaci', 'segunda rfef'],
    'ENG6': ['national league north', 'national league south'], 'ARG3': ['primera b', 'federal a', 'torneo federal'],
    'POR3': ['liga 3'], 'GRE2': ['super league 2', 'super league greece 2'], 'ROU2': ['liga ii'], 'POL2': ['i liga'],
    'HUN2': ['nemzeti bajnoks', 'nb ii'], 'BUL2': ['second professional', 'second league'], 'ISR2': ['liga leumit'],
    'URU2': ['segunda divisi'], 'CHN2': ['league one'], 'IRN2': ['azadegan'], 'TUR2': ['1. lig', 'first league'],
    'ENG7': ['northern premier', 'southern football league', 'southern league', 'isthmian'], 'GER4': ['regionalliga'],
    'WAL1': ['cymru premier', 'cymru north', 'cymru south'],
    'VEN2': ['segunda división', 'segunda division', 'liga futve 2'],
    # segundas divisiones nuevas
    'ALB2': ['kategoria e par', 'first division'], 'ARM2': ['first league', 'armenian first'], 'AZE2': ['first league', 'first division', 'birinci'],
    'BIH2': ['first league of the federation', 'first league of the republika', 'prva liga'], 'BLR2': ['first league', 'pershaya'],
    'CRO2': ['first football league', 'prva nl', 'first nl', 'prva hnl'], 'CYP2': ['second division', 'cypriot second'], 'EST2': ['esiliiga'],
    'GEO2': ['erovnuli liga 2', 'liga 2'], 'IRL2': ['first division', 'league of ireland first'], 'ISL2': ['1. deild', 'first division', 'lengjudeild'],
    'KAZ2': ['first league', 'first division'], 'LTU2': ['i lyga', 'pirma lyga', 'first league'], 'LVA2': ['1. līga', '1. liga', 'first league', 'latvian first'],
    'MDA2': ['liga 1', 'divizia a'], 'MKD2': ['second league', 'vtora', 'second macedonian'], 'SRB2': ['first league', 'prva liga'],
    'SVK2': ['2. liga', 'second league', 'ii. liga'], 'SVN2': ['second league', '2. snl', 'slovenian second'], 'UKR2': ['first league', 'persha'],
    'BOL2': ['simón bolívar', 'simon bolivar'], 'ECU2': ['serie b'], 'PAR2': ['intermedia'], 'PER2': ['liga 2', 'segunda división'],
    'CRC2': ['liga de ascenso', 'segunda división'], 'GUA2': ['primera división', 'ascenso'], 'SLV2': ['segunda división', 'liga de ascenso'],
    'PAN2': ['liga prom'], 'ALG2': ['ligue 2', 'ligue professionnelle 2'], 'EGY2': ['second division'], 'GHA2': ['division one'],
    'MAR2': ['botola 2'], 'NGA2': ['national league', 'nnl'], 'RSA2': ['championship', 'first division', 'motsepe'],
    'TUN2': ['ligue 2', 'ligue professionnelle 2'], 'IDN2': ['championship', 'liga 2'], 'THA2': ['thai league 2'],
    'UAE2': ['first division', 'division 1'], 'UZB2': ['pro league', 'pro liga'], 'VIE2': ['v.league 2'], 'AUS2': ['national premier', 'npl', 'championship'],
    'QAT2': ['second division'], 'FIN2': ['ykk'],
}
GENERIC = {'fc', 'cf', 'cd', 'ud', 'sd', 'club', 'de', 'del', 'la', 'el', 'futbol', 'football', 'afc', 'sc', 'ac', 'as', 'fk', 'sk',
           'nk', 'kf', 'ks', 'cs', 'ca', 'ad', 'sad', 'atletico', 'deportivo', 'f', 'c', 'u', 'd', 's', 'a', 'and', 'the', 'city', 'town',
           'united', 'sporting', 'clube', 'real', 'cp', 'ce', 'ue', 'cdf', 'rcd', 'scd', 'pfc', 'ofc', 'bk', 'if', 'ik', 'fbc', 'sv', 'tsv',
           'vfb', 'vfl', 'cfr', 'csm', 'acs', 'mks', 'gks', 'zks', 'lks', 'tj', 'mfk', 'msk', 'ofk', 'nk', 'hnk', 'gnk', 'jk', 'bc',
           'fudbalski', 'klub', 'klubi', 'sportiv', 'sociedad', 'deportiva', 'union', 'unio', 'esportiva', 'centre', 'esports', 'cultural',
           'sociedade', 'associacao', 'associazione', 'sportiva', 'ssd', 'asd', 'us', 'ss', 'calcio', 'fotbal', 'pfk', 'futebol', 'balompie', 'esporte'}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\(.*?\)', ' ', s)
    # siglas con puntos como una sola palabra: «B.G.C.» → «bgc» (Trefelin B.G.C. = Trefelin BGC)
    s = re.sub(r'\b(?:[a-z]\.){2,}', lambda m: m.group(0).replace('.', '') + ' ', s)
    return re.findall(r'[a-z0-9]+', s)


def sim(a, b):
    ta = [t for t in norm(a) if t not in GENERIC] or norm(a)
    tb = [t for t in norm(b) if t not in GENERIC] or norm(b)
    if not ta or not tb:
        return 0
    sa, sb = set(ta), set(tb)
    inter = len(sa & sb)
    # coincidencia por prefijo (abreviaturas: «Gimnàstic» ~ «Gimnastic», «Ath.» …)
    for x in sa - sb:
        if any(len(x) >= 4 and (y.startswith(x) or x.startswith(y)) for y in sb - sa):
            inter += 0.8
    return inter / max(len(sa), 1) * 0.6 + inter / max(len(sb), 1) * 0.4


def coverage(a, b):
    """Fracción de palabras distintivas de «a» presentes en «b» (con prefijos para abreviaturas)."""
    ta = [t for t in norm(a) if t not in GENERIC] or norm(a)
    tb = set(t for t in norm(b) if t not in GENERIC) or set(norm(b))
    if not ta:
        return 0
    hit = 0
    for x in ta:
        if x in tb or any(len(x) >= 4 and len(y) >= 4 and (y.startswith(x) or x.startswith(y)) for y in tb):
            hit += 1
    return hit / len(ta)


WOMEN = re.compile(r'femenin|women|ladies|feminin|féminin|frauen|kobiet|\(w\)', re.I)
B_MARK = re.compile(r'"B"|\bB\b|\bII\b|\b2\b|Promesas|Mestalla|Atl[eè]tic\b|Bilbao Athletic|Reserves?|Castilla|Fabril|Vetusta|Imperial|Recreativo|'
                    r'Ilicitano|Arag[oó]n|Sanse|Cantabria|Mirandilla|Malague[ñn]o|Madrile[ñn]o|Deportivo\b|Fortuna|filial', re.I)
B_BAD = re.compile(r'\((?:MG|SP|RJ|RS|PR|BA)\)')
OTHER_SPORT = re.compile(r'futsal|f\.?\s?sala|baloncesto|basket|rugby|juvenil|youth|academy|u-?19|u-?21|sub-?19', re.I)
B_STRICT = re.compile(r'"B"|\bB\b|\bII\b|Imperial|Promesas|Mestalla|Castilla|Vetusta|Fabril|Reserves?', re.I)
try:
    from world_meta import ASSOC
except Exception:
    ASSOC = {}


def country_names(cc):
    a = ASSOC.get(cc)
    if not a:
        return []
    names = [a[0]] + list(a[3] if len(a) > 3 else [])
    return [unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().lower() for n in names if n]


def api(host, params, tries=4):
    key = host + '|' + urllib.parse.urlencode(sorted(params.items()))
    cp = os.path.join(CACHE, hashlib.md5(key.encode()).hexdigest() + '.json')
    if os.path.exists(cp):
        try:
            c = json.load(open(cp))
            if c.get('_k') == key:
                return c['d']
        except Exception:
            pass
    u = f'https://{host}/w/api.php?' + urllib.parse.urlencode({**params, 'format': 'json', 'formatversion': 2})
    for k in range(tries):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=40).read())
            json.dump({'_k': key, 'd': d}, open(cp, 'w'))
            return d
        except Exception:
            time.sleep(2 * (k + 1))
    return {}


def search(host, q, n=5):
    d = api(host, {'action': 'query', 'list': 'search', 'srsearch': q, 'srlimit': n, 'srnamespace': 0})
    return [h['title'] for h in (d.get('query') or {}).get('search', [])]


def wikitext(host, titles):
    out = {}
    for i in range(0, len(titles), 40):
        d = api(host, {'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'titles': '|'.join(titles[i:i + 40]), 'redirects': 1})
        q = d.get('query') or {}
        redir = {r['from']: r['to'] for r in q.get('redirects', [])}
        norm_ = {r['from']: r['to'] for r in q.get('normalized', [])}
        pages = {p['title']: p for p in q.get('pages', [])}
        for t in titles[i:i + 40]:
            tt = redir.get(norm_.get(t, t), norm_.get(t, t))
            p = pages.get(tt)
            if p and 'revisions' in p:
                out[t] = (tt, p['revisions'][0]['slots']['main']['content'])
    return out


def strip_wiki(s):
    s = re.sub(r'<ref[^>]*/>|<ref[^>]*>.*?</ref>', '', s or '', flags=re.S)
    s = re.sub(r'\{\{(?:sortname|sort name)\|([^|}]*)\|([^|}]*)[^}]*\}\}', r'\1 \2', s, flags=re.I)
    s = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', s)
    s = re.sub(r'\{\{[^}]*\}\}', '', s)
    s = s.replace("'''", '').replace("''", '').replace('"', '')
    s = re.sub(r'<[^>]+>', '', s)
    return re.sub(r'\s+', ' ', s).strip(' ,')


def link_target(s):
    m = re.search(r'\[\[([^|\]#]+)', s or '')
    return m.group(1).strip() if m else None


def tpl_params(body):
    # separa por «|» de primer nivel (respetando {{ }} y [[ ]])
    out, depth, cur = [], 0, ''
    i = 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ('{{', '[['):
            depth += 1; cur += two; i += 2; continue
        if two in ('}}', ']]'):
            depth -= 1; cur += two; i += 2; continue
        if body[i] == '|' and depth == 0:
            out.append(cur); cur = ''; i += 1; continue
        cur += body[i]; i += 1
    out.append(cur)
    kv = {}
    for p in out[1:]:
        if '=' in p:
            k, v = p.split('=', 1)
            kv[k.strip().lower()] = v.strip()
    return kv


def find_templates(txt, names):
    res = []
    pat = re.compile(r'\{\{\s*(' + '|'.join(names) + r')\s*\|', re.I)
    for m in pat.finditer(txt):
        i, depth = m.start(), 0
        j = i
        while j < len(txt):
            if txt.startswith('{{', j):
                depth += 1; j += 2; continue
            if txt.startswith('}}', j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        res.append((i, txt[i + 2:j - 2]))
    return res


def sections(txt):
    # [(pos, nivel, título)]
    return [(m.start(), len(m.group(1)), m.group(2).strip()) for m in re.finditer(r'^(=+)\s*(.*?)\s*=+\s*$', txt, re.M)]


def section_of(secs, pos):
    cur = []
    for p, lvl, t in secs:
        if p > pos:
            break
        cur = [x for x in cur if x[0] < lvl] + [(lvl, t)]
    return ' / '.join(t for _, t in cur).lower()


OTHER = {}
ES_POS = {'POR': 'GK', 'DEF': 'DF', 'MED': 'MF', 'DEL': 'FW'}


def parse_es(txt, want_b=False):
    secs = sections(txt)
    players = []
    for pos, body in find_templates(txt, ['Jugador de fútbol', 'Jugador de futbol']):
        sec = section_of(secs, pos)
        if 'cedid' in sec or 'préstamo' in sec or 'prestamo' in sec or 'baja' in sec or 'histor' in sec:
            continue
        if want_b != bool(re.search(r'filial|\bb\b|reserv', sec)) and ('filial' in sec or 'juvenil' in sec):
            continue
        kv = tpl_params('x|' + body)
        name = strip_wiki(kv.get('nombre', ''))
        if not name:
            continue
        birth = None
        m = re.search(r'\{\{\s*edad\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d{4})', kv.get('edad', ''), re.I)
        if m:
            birth = f'{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}'
        ct = re.search(r'(20\d\d)', kv.get('contrato', ''))
        players.append({'name': name, 'num': (re.sub(r'\D', '', kv.get('num', '')) or None), 'nat': (kv.get('nac') or '').strip()[:3].upper() or None,
                        'pos': ES_POS.get((kv.get('pos') or '').strip().upper()[:3], 'MF'), 'birth': birth,
                        'contract': int(ct.group(1)) if ct else None, 'link': link_target(kv.get('nombre', ''))})
    return players


def parse_en(txt, want_b=False):
    secs = sections(txt)
    players = []
    for pos, body in find_templates(txt, ['Fs player', 'Football squad player', 'Fs player2']):
        sec = section_of(secs, pos)
        if 'loan' in sec or 'former' in sec or 'notable' in sec or 'retired' in sec or 'youth' in sec or 'academy' in sec or 'women' in sec:
            continue
        is_res = bool(re.search(r'reserve|\bb team|\bii\b|under-2[13]|u2[13]', sec))
        if want_b != is_res:
            continue
        kv = tpl_params('x|' + body)
        name = strip_wiki(kv.get('name', ''))
        if not name:
            continue
        p = (kv.get('pos') or 'MF').strip().upper()[:2]
        players.append({'name': name, 'num': (re.sub(r'\D', '', kv.get('no', '')) or None), 'nat': (kv.get('nat') or '').strip() or None,
                        'pos': p if p in ('GK', 'DF', 'MF', 'FW') else 'MF', 'birth': None, 'contract': None, 'link': link_target(kv.get('name', ''))})
    return players


def infobox_league(txt):
    m = re.search(r'\|\s*(?:league|liga|torneo|categoría|categoria|division)\s*=\s*([^\n]*)', txt, re.I)
    return strip_wiki(m.group(1)).lower() if m else ''


def resolve(team):
    lid, tid, name, cc = team
    want_b = bool(re.search(r'\s(B|II|2)$', name.strip()))
    hosts = ['es.wikipedia.org', 'en.wikipedia.org'] if cc in SPANISH else ['en.wikipedia.org', 'es.wikipedia.org']
    kw = LEAGUE_KW.get(lid, [])
    best = None
    for host in hosts:
        q = f'{name} ' + ('club de fútbol' if host.startswith('es') else 'football club')
        cands = search(host, q, 5)
        if want_b:
            base = re.sub(r'\s(B|II|2)$', '', name.strip())
            cands = search(host, f'{base} B', 3) + cands
        if not cands:
            continue
        texts = wikitext(host, list(dict.fromkeys(cands)))
        for t, (real, txt) in texts.items():
            if WOMEN.search(real) or OTHER_SPORT.search(real):
                continue
            # artículos de una temporada concreta («2016–17 X season»): la plantilla es de aquel año
            if re.search(r'^\d{4}\s*[–-]\s*\d{2,4}\s|^\d{4}\s|\bseason\b|\btemporada\b', real, re.I):
                continue
            # (las siglas con puntos no son un filial: «Trefelin B.G.C.»)
            if not want_b and B_STRICT.search(re.sub(r'\b(?:[A-Za-z]\.){2,}', '', real)) and not B_STRICT.search(name):
                continue
            base = re.sub(r'\s(B|II|2)$', '', name.strip())
            lg = infobox_league(txt)
            lg_ok = any(k in lg for k in kw) if kw else False
            head = unicodedata.normalize('NFKD', txt[:6000]).encode('ascii', 'ignore').decode().lower()
            ctry_ok = any(n in head for n in country_names(cc)) if country_names(cc) else True
            if want_b:
                if not B_MARK.search(real) or B_BAD.search(real) or coverage(base, real) < 0.99:
                    continue
                cov = 1.0
            else:
                cov = coverage(name, real)
                if not ((cov >= 0.99 and (ctry_ok or lg_ok)) or (cov >= 0.66 and lg_ok)):
                    continue
                mine = set(t for t in norm(name) if t not in GENERIC)
                extra = [t for t in norm(real) if t not in GENERIC and not t.isdigit() and t not in mine
                         and not any(len(t) >= 4 and len(y) >= 4 and (y.startswith(t) or t.startswith(y)) for y in mine)]
                # el título contiene palabras distintivas de otro club de la misma liga → es otro club
                if any(t in OTHER.get(lid, {}).get(tid, set()) for t in extra):
                    continue
                if len(mine) <= 1 and len(extra) > 1:
                    continue
            pl = parse_es(txt, want_b and not B_MARK.search(real)) if host.startswith('es') else parse_en(txt, want_b and not B_MARK.search(real))
            if len(pl) < 14:
                continue
            score = cov + (0.35 if lg_ok else 0) + 0.1 * coverage(real, name)
            if not best or score > best['score']:
                best = {'score': round(score, 2), 'host': host, 'title': real, 'players': pl, 'sim': round(cov, 2), 'league_ok': lg_ok}
        if best and best['score'] >= 0.8:
            break
    return tid, best


def wikidata_births(links):
    """Fechas de nacimiento (P569) de jugadores con artículo en en.wikipedia."""
    out = {}
    titles = sorted(set(links))
    qids = {}
    for i in range(0, len(titles), 50):
        d = api('en.wikipedia.org', {'action': 'query', 'prop': 'pageprops', 'ppprop': 'wikibase_item', 'titles': '|'.join(titles[i:i + 50]), 'redirects': 1})
        q = d.get('query') or {}
        back = {}
        for r in q.get('normalized', []) + q.get('redirects', []):
            back[r['to']] = back.get(r['from'], r['from'])
        for p in q.get('pages', []):
            qid = (p.get('pageprops') or {}).get('wikibase_item')
            if qid:
                qids[qid] = back.get(p['title'], p['title'])
    ids = sorted(qids)
    for i in range(0, len(ids), 50):
        u = 'https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(ids[i:i + 50]), 'props': 'claims', 'format': 'json'})
        cp = os.path.join(CACHE, 'wd_' + hashlib.md5(u.encode()).hexdigest() + '.json')
        if os.path.exists(cp):
            d = json.load(open(cp))
        else:
            try:
                d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60).read())
                json.dump(d, open(cp, 'w'))
            except Exception:
                continue
        for qid, e in (d.get('entities') or {}).items():
            try:
                t = e['claims']['P569'][0]['mainsnak']['datavalue']['value']['time']
                out[qids[qid]] = t[1:11]
            except Exception:
                pass
    return out


def main():
    raw = json.load(open(RAW))
    T, LU = raw['teams'], raw.get('lineups', {})
    # filtro opcional de ligas (python3 fetch_wiki_squads.py ENG7,GER4): se añaden al wiki_squads.json existente
    only = set(sys.argv[1].split(',')) if len(sys.argv) > 1 else None
    miss = {}
    for lid, L in raw['leagues'].items():
        if only and lid not in only:
            continue
        for g in L['groups']:
            for r in g['rows']:
                k = str(r['id'])
                n = max(len(T.get(k, {}).get('squad', [])), len(LU.get(k, {}).get('players', [])))
                if n < 18 and k not in miss:
                    miss[k] = (lid, r['id'], r['name'], T.get(k, {}).get('country') or L.get('country'))
    for lid, L in raw['leagues'].items():
        rows = [r for g in L['groups'] for r in g['rows']]
        for r in rows:
            mine = set(t for t in norm(r['name']) if t not in GENERIC)
            OTHER.setdefault(lid, {})[r['id']] = set(t for o in rows if o['id'] != r['id'] for t in norm(o['name']) if t not in GENERIC and len(t) >= 4) - mine
    print('equipos a buscar en Wikipedia:', len(miss), flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(resolve, miss.values()))
    found = {str(k): v for k, v in res.items() if v}
    print('encontrados', len(found), 'de', len(miss), 'en', round(time.time() - t0), 's', flush=True)
    links = [p['link'] for v in found.values() if v['host'].startswith('en') for p in v['players'] if p.get('link') and not p.get('birth')]
    births = wikidata_births(links)
    nb = 0
    for v in found.values():
        if v['host'].startswith('en'):
            for p in v['players']:
                if p.get('link') in births:
                    p['birth'] = births[p['link']]; nb += 1
    print('fechas de nacimiento vía Wikidata:', nb, flush=True)
    by_league = {}
    for k, (lid, *_r) in miss.items():
        by_league.setdefault(lid, [0, 0])
        by_league[lid][1] += 1
        if k in found:
            by_league[lid][0] += 1
    print(' '.join(f'{l}:{a}/{b}' for l, (a, b) in sorted(by_league.items())))
    if only and os.path.exists(OUT):
        prev = json.load(open(OUT))
        prev.update(found)
        found = prev
    json.dump(found, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('wiki_squads.json', len(found), 'equipos', os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__':
    main()
