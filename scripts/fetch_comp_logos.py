#!/usr/bin/env python3
"""Logos reales de todas las competiciones del juego (las ligas de cada categoría, copas, supercopas, competiciones
continentales y de selecciones) y los colores de cada logo, con los que el juego pinta su interfaz.

  python3 scripts/fetch_comp_logos.py          → src/data/world/comp_logos.json  (logos WebP en data URI)
                                                  src/data/world/comp_themes.json (colores de cada logo)
  python3 scripts/fetch_comp_logos.py sheets   → además, hojas de revisión en /tmp/logos_review/*.png

Lista de competiciones: scripts/comp_list.json (sale de una partida nueva). Fuentes, por orden:
  · FotMob (imágenes públicas de images.fotmob.com, 192 px, con versión para fondo oscuro) si se conoce su id:
    ligas de world_meta.py y la tabla FM de aquí abajo (comprobadas con fm_pages.py);
  · 365scores (imagecache.365scores.com, hasta 256 px): ids de fetch_second.py, la lista de competiciones de cada país
    o su buscador. Las correcciones a mano van en S365_FIX.
Caché de imágenes y respuestas en ~/.cache/comp_logos (no se sube).
"""
import base64, colorsys, difflib, io, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import world_meta as M  # noqa: E402
from fm_pages import league_info  # noqa: E402

CACHE = os.path.expanduser('~/.cache/comp_logos')
os.makedirs(CACHE, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
S365 = 'https://webws.365scores.com/web'
S365_Q = 'appTypeId=5&langId=1&timezoneName=UTC&userCountryId=1'
SIZE = 96  # px del lado mayor (se ven a 24-44 px: así se ven nítidos en pantallas 2x y 3x)

# ───────────── ids de FotMob (comprobados con fm_pages.py) ─────────────
FM = {
    'ESP1': 87,
    # continentales y mundiales de clubes
    'UCL': 42, 'UEL': 73, 'UECL': 10216, 'LIB': 45, 'SUD': 299, 'CCC': 297, 'AFC': 525, 'CAF': 526,
    'USC': 74, 'CWC': 78, 'INTERCONT': 10703,
    # selecciones (las clasificaciones del Mundial y de la Copa Africana llevan el logo del torneo)
    'WC': 77, 'WCQ': 77, 'EURO': 50, 'EUROQ': 10607, 'CA': 44, 'AFCON': 289, 'AFCONQ': 289, 'ASIAN': 290, 'GOLD': 298,
    'UNL': 9806,
    # copas
    'CUP-ENG': 132, 'LCUP-ENG': 133, 'CUP-ESP': 138, 'CUP-GER': 209, 'CUP-ITA': 141, 'CUP-FRA': 134, 'CUP-POR': 186, 'CUP-NED': 235,
    'CUP-BEL': 149, 'CUP-SCO': 137, 'CUP-TUR': 151, 'CUP-GRE': 145, 'CUP-SWE': 171, 'CUP-ROU': 190, 'CUP-BRA': 9067,
    'CUP-ARG': 9305, 'CUP-MEX': 9345, 'CUP-CHI': 9091, 'CUP-COL': 9490, 'CUP-ECU': 10046, 'CUP-ISL': 217, 'CUP-FIN': 143,
    # supercopas
    'SUP-ESP': 139, 'SUP-ENG': 247, 'SUP-ITA': 222, 'SUP-GER': 8924, 'SUP-FRA': 207, 'SUP-NED': 11029, 'SUP-ARG': 9381,
    'SUP-BRA': 10077, 'SUP-ECU': 11035, 'SUP-UAE': 11026,
    'CUP-CAN': 9837,
}
for k, v in {**M.ESPN_FOTMOB, **M.FOTMOB_LEAGUES}.items():
    FM.setdefault(k, v)

# ───────────── 365scores ─────────────
try:
    from fetch_second import S365 as S365_LEAGUES  # nuestro id → competición de 365scores
except Exception:  # noqa: BLE001
    S365_LEAGUES = {}
# correcciones a mano (revisadas en las hojas): clave → id de competición de 365scores, o None si lo que da 365scores
# no es esa competición (logo de otra liga, trofeo genérico o un torneo distinto)
S365_FIX = {'ITA4': None, 'CUP-ISR': 51, 'LVA2': None, 'VIE2': None, 'VEN2': None, 'BOL2': None, 'SUP-TUR': None,
            'SUP-SUI': None, 'CUP-PER': None, 'CUP-BOL': None, 'CUP-CRO': None, 'CUP-VIE': None}
# último recurso: imagen principal del artículo de Wikipedia en inglés (logo del recuadro)
WIKI = {
    'WAL2': 'Cymru North', 'ESP5': 'Tercera Federación', 'ITA4': 'Serie D', 'FRA4': 'Championnat National 2', 'ALB2': 'Kategoria e Parë',
    'AZE2': 'Azerbaijan First League', 'BLR2': 'Belarusian First League', 'BIH2': 'First League of the Federation of Bosnia and Herzegovina',
    'EST2': 'Esiliiga', 'GEO2': 'Erovnuli Liga 2', 'LTU2': 'LFF I Lyga', 'MDA2': 'Moldovan Liga 1', 'MKD2': 'Macedonian Second Football League',
    'SVN2': 'Slovenian Second League', 'GHA2': 'Ghana Division One League', 'NGA2': 'Nigeria National League',
    'TAN2': 'Tanzanian Championship League', 'UZB2': 'Uzbekistan Pro League', 'IDN2': 'Liga 2 (Indonesia)', 'NZL2': 'Northern League (New Zealand)',
    'LVA2': 'Latvian First League', 'VIE2': 'V.League 2', 'VEN2': 'Liga FUTVE 2', 'BOL2': 'Copa Simón Bolívar (Bolivia)',
    'SUP-GRE': 'Greek Super Cup', 'SUP-NOR': 'Mesterfinalen', 'SUP-CYP': 'Cypriot Super Cup', 'SUP-POL': 'Polish Super Cup',
    'SUP-HUN': 'Hungarian Super Cup', 'SUP-AZE': 'Azerbaijan Supercup', 'SUP-ISL': 'Icelandic Men\'s Football Super Cup',
    'SUP-MDA': 'Moldovan Super Cup', 'SUP-MKD': 'Macedonian Football Super Cup', 'SUP-IRL': "President of Ireland's Cup",
    'SUP-SVK': 'Slovak Super Cup', 'SUP-SVN': 'Slovenian Supercup', 'SUP-TUN': 'Tunisian Super Cup', 'SUP-IRN': 'Iranian Super Cup',
    'SUP-QAT': 'Sheikh Jassim Cup', 'SUP-TUR': 'Turkish Super Cup', 'RECOPA': 'Recopa Sudamericana',
    'CUP-GUA': 'Copa de Guatemala', 'CUP-HON': 'Honduran Cup', 'CUP-SLV': 'Copa El Salvador', 'CUP-IND': 'Super Cup (India)',
    'CUP-BUL': 'Bulgarian Cup', 'CUP-KAZ': 'Kazakhstan Cup', 'CUP-ALB': 'Albanian Cup', 'CUP-ARM': 'Armenian Cup', 'CUP-GEO': 'Georgian Cup',
    'CUP-LTU': 'Lithuanian Football Cup', 'CUP-MKD': 'Macedonian Football Cup', 'CUP-SVK': 'Slovak Cup', 'CUP-PAN': 'Copa Rommel Fernández',
    'CUP-GHA': 'Ghanaian FA Cup', 'CUP-NGA': 'Nigeria Federation Cup', 'CUP-TAN': 'Tanzania FA Cup', 'CUP-IRN': 'Hazfi Cup',
    'CUP-MAS': 'Malaysia Cup', 'CUP-UAE': "UAE President's Cup", 'CUP-UZB': 'Uzbekistan Cup', 'CUP-IDN': 'Piala Indonesia',
    'CUP-NZL': 'Chatham Cup', 'CUP-PER': 'Copa Bicentenario', 'CUP-CRO': 'Croatian Football Cup', 'CUP-VIE': 'Vietnamese National Cup',
    'CUP-BOL': 'Copa de la División Profesional',
}
# logos de Wikipedia descartados al revisarlos (fotos, escudos de federación que no son de la competición…)
WIKI_SKIP = {'SUP-POL', 'CUP-SVK'}
# nombre del país en 365scores cuando no coincide con los de world_meta.ASSOC
COUNTRY_ALIAS = {'USA': ['USA', 'United States'], 'KOR': ['South Korea', 'Korea Republic', 'Korea'], 'CZE': ['Czech Republic', 'Czechia'],
                 'BIH': ['Bosnia & Herzegovina', 'Bosnia and Herzegovina'], 'MKD': ['North Macedonia', 'Macedonia'],
                 'UAE': ['United Arab Emirates', 'UAE'], 'TUR': ['Turkey', 'Türkiye'], 'IRN': ['Iran'], 'KSA': ['Saudi Arabia'],
                 'RSA': ['South Africa'], 'NZL': ['New Zealand'], 'CIV': ['Ivory Coast', "Cote d'Ivoire"], 'VIE': ['Vietnam'],
                 'MDA': ['Moldova'], 'IRL': ['Ireland', 'Republic of Ireland'], 'NIR': ['Northern Ireland'], 'CHN': ['China'],
                 'TAN': ['Tanzania'], 'SLV': ['El Salvador'], 'CRC': ['Costa Rica']}
CUP_WORDS = ('cup', 'copa', 'pokal', 'coupe', 'beker', 'taca', 'taça', 'kupa', 'puchar', 'cupa', 'kup', 'pokalen', 'cupen',
             'bokar', 'kupok', 'cupe', 'kubok', 'trophy', 'shield', 'hazfi', 'emir', 'nedbank', 'chatham', 'malaysia cup')
SUPER_WORDS = ('super', 'shield', 'supercopa', 'supercoppa', 'supercup', 'trophee', 'trophée', "president", 'sheikh jassem',
               'charity', 'champions trophy', 'cruijff', 'cruyff')
BAD_WORDS = ('(w)', 'women', 'woman', 'femen', 'feminin', 'reina', 'u19', 'u20', 'u21', 'u23', 'u17', 'youth', 'junior',
             'reserve', 'amateur', 'futsal', 'beach', 'catalunya', 'federacion', 'regional', 'league cup', 'liga cup', 'efl trophy',
             'friendly', 'club friendlies', 'qualification', 'playoff', 'play-off')


def wiki_logo(title):
    q = urllib.parse.urlencode({'action': 'query', 'titles': title, 'prop': 'pageimages', 'piprop': 'thumbnail|name',
                                'pithumbsize': 256, 'pilicense': 'any', 'format': 'json', 'redirects': 1})
    t = http(f'https://en.wikipedia.org/w/api.php?{q}', cache_key='wiki_' + norm(title).replace(' ', '_')[:60] + '.json')
    try:
        pages = (json.loads(t).get('query') or {}).get('pages') or {}
    except Exception:  # noqa: BLE001
        return b''
    for pg in pages.values():
        th = (pg.get('thumbnail') or {}).get('source')
        if th:
            return http(th, binary=True, cache_key='wikiimg_' + norm(title).replace(' ', '_')[:60] + '.png', ttl_days=120)
    return b''


def norm(s):
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def http(url, binary=False, cache_key=None, ttl_days=30):
    path = os.path.join(CACHE, cache_key) if cache_key else None
    if path and os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl_days * 86400:
        data = open(path, 'rb').read()
        return data if binary else data.decode('utf-8')
    for k in range(3):
        try:
            ua = 'MisterFC-logos/1.0 (https://misterfcfc.github.io; juego de fútbol)' if 'wiki' in url else UA
            req = urllib.request.Request(url, headers={'User-Agent': ua, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            if path:
                open(path, 'wb').write(data)
            return data if binary else data.decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                if path:
                    open(path, 'wb').write(b'')
                return b'' if binary else ''
            time.sleep(1 + k)
        except Exception:  # noqa: BLE001
            time.sleep(1 + k)
    return b'' if binary else ''


def s365_json(path, key):
    t = http(f'{S365}/{path}{"&" if "?" in path else "?"}{S365_Q}', cache_key=f's365_{key}.json')
    try:
        return json.loads(t) if t else {}
    except Exception:  # noqa: BLE001
        return {}


_countries = None


def s365_country(code):
    global _countries
    if _countries is None:
        d = s365_json('countries/?sports=1', 'countries')
        _countries = {norm(c['name']): c['id'] for c in d.get('countries') or []}
    names = COUNTRY_ALIAS.get(code, []) + list((M.ASSOC.get(code) or ('', '', '', []))[3])
    for n in names:
        if norm(n) in _countries:
            return _countries[norm(n)]
    return None


def s365_comps(cid):
    return s365_json(f'competitions/?sports=1&countries={cid}', f'comps_{cid}').get('competitions') or []


def s365_search(q):
    return s365_json(f'search/?query={urllib.parse.quote(q)}&filter=all', 'search_' + norm(q).replace(' ', '_')[:60]).get('competitions') or []


def pick365(item):
    """Competición de 365scores para una clave sin id de FotMob: (id, versión de imagen) o None."""
    key, kind, name, country = item['key'], item['kind'], item['name'], item.get('country')
    if key in S365_FIX:
        fx = S365_FIX[key]
        return (fx, None) if fx else None
    cid = s365_country(country) if country else None
    pool = s365_comps(cid) if cid else []
    if kind == 'league':
        want = S365_LEAGUES.get(key)
        if want:
            for c in pool:
                if c['id'] == want:
                    return (c['id'], c.get('imageVersion'))
            for c in s365_search(name):
                if c['id'] == want:
                    return (c['id'], c.get('imageVersion'))
            return (want, None)
        cands = [c for c in pool + [x for x in s365_search(name) if x.get('countryId') == cid] if not any(b in norm(c['name']) for b in BAD_WORDS)]
        best, score = None, 0
        for c in cands:
            r = difflib.SequenceMatcher(None, norm(name), norm(c['name'])).ratio()
            if r > score:
                best, score = c, r
        return (best['id'], best.get('imageVersion')) if best and score >= 0.55 else None
    if kind in ('cup', 'super'):
        words = SUPER_WORDS if kind == 'super' else CUP_WORDS
        cands = []
        for c in pool:
            n = norm(c['name'])
            if any(b in n for b in BAD_WORDS):
                continue
            is_super = any(w in n for w in ('super', 'shield', 'trophee', 'cruijff', 'charity', 'president', 'jassem'))
            if kind == 'cup' and is_super:
                continue
            if any(norm(w) in n for w in words):
                sim = difflib.SequenceMatcher(None, norm(name), n).ratio()
                cands.append((sim + (c.get('popularityRank') or 0) / 1e9, c))
        if cands:
            c = max(cands, key=lambda x: x[0])[1]
            return (c['id'], c.get('imageVersion'))
        return None
    if kind in ('intl', 'cont', 'nt'):
        for c in s365_search(name):
            return (c['id'], c.get('imageVersion'))
    return None


# ───────────── imágenes ─────────────
def fm_logo(fid, dark=False):
    url = f'https://images.fotmob.com/image_resources/logo/leaguelogo/{"dark/" if dark else ""}{fid}.png'
    return http(url, binary=True, cache_key=f'fm_{"d" if dark else "l"}_{fid}.png', ttl_days=120)


_placeholder = None


def s365_logo(cid, ver):
    global _placeholder
    if _placeholder is None:
        _placeholder = http('https://imagecache.365scores.com/image/upload/f_png,w_256,h_256,c_limit,q_auto:eco,dpr_1,d_Competitions:default1.png/v1/Competitions/999999999',
                            binary=True, cache_key='s365_placeholder.png', ttl_days=120)
    for v in ([ver] if ver else []) + [1, 2, 3, 4, 5, 6]:
        b = http(f'https://imagecache.365scores.com/image/upload/f_png,w_256,h_256,c_limit,q_auto:eco,dpr_1,d_Competitions:default1.png/v{v}/Competitions/{cid}',
                 binary=True, cache_key=f's365_{cid}_v{v}.png', ttl_days=120)
        if b and b != _placeholder:
            return b
    return b''


def load(b):
    try:
        im = Image.open(io.BytesIO(b))
        im.load()
        return im.convert('RGBA')
    except Exception:  # noqa: BLE001
        return None


def trim(im):
    a = np.array(im)[:, :, 3]
    ys, xs = np.where(a > 8)
    if not len(xs):
        return im
    return im.crop((max(0, xs.min() - 1), max(0, ys.min() - 1), min(im.width, xs.max() + 2), min(im.height, ys.max() + 2)))


def webp_uri(im):
    im = trim(im)
    im.thumbnail((SIZE, SIZE), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=86, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()


def differs(a, b):
    """¿La versión oscura es de verdad distinta (no la misma imagen)?"""
    if a is None or b is None:
        return False
    if a.size != b.size:
        b = b.resize(a.size)
    x, y = np.asarray(a, dtype=np.int16), np.asarray(b, dtype=np.int16)
    m = (x[:, :, 3] > 40) | (y[:, :, 3] > 40)
    return bool(m.any() and np.abs(x[m] - y[m]).mean() > 6)


def hexc(rgb):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in rgb)


def palette(im):
    """Colores del logo: [principal, secundario] entre los píxeles con color (ni blanco, ni negro, ni gris) y si es
    un logo «monocromo» (negro/gris/blanco)."""
    a = np.asarray(im.resize((96, 96), Image.LANCZOS) if max(im.size) > 96 else im, dtype=np.float32)
    px = a[a[:, :, 3] > 200][:, :3] / 255.0
    if len(px) < 30:
        return {'c': [], 'm': 1}
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in px])
    chrom = (hsv[:, 1] >= 0.28) & (hsv[:, 2] >= 0.22)
    share = float(chrom.mean())
    out = {'m': 0 if share >= 0.05 else 1}
    # logo casi todo blanco (pensado para fondo oscuro): se enseña sobre una ficha oscura
    if share < 0.1 and float(((hsv[:, 2] > 0.86) & (hsv[:, 1] < 0.16)).mean()) > 0.62 and float((hsv[:, 2] < 0.45).mean()) < 0.06:
        out['w'] = 1
    # con partes negras u oscuras: sobre fondo oscuro necesita una ficha clara (si no tiene versión oscura)
    if float((hsv[:, 2] < 0.34).mean()) > 0.03:
        out['k'] = 1
    if out['m']:
        dark = px[hsv[:, 2] < 0.5]
        out['c'] = [hexc((dark.mean(0) if len(dark) else px.mean(0)) * 255)]
        return out
    cp, ch = px[chrom], hsv[chrom]
    # cubos de tono (24) y, dentro de cada uno, el color medio: los más poblados primero
    bins = (ch[:, 0] * 24).astype(int) % 24
    groups = []
    for b in range(24):
        sel = bins == b
        if sel.sum():
            groups.append((int(sel.sum()), b, cp[sel].mean(0)))
    # junta cubos vecinos con mucho peso (un rojo que cae entre dos cubos)
    groups.sort(reverse=True)
    merged = []
    for n, b, col in groups:
        for g in merged:
            if min(abs(g['b'] - b), 24 - abs(g['b'] - b)) <= 1:
                g['col'] = (g['col'] * g['n'] + col * n) / (g['n'] + n)
                g['n'] += n
                break
        else:
            merged.append({'n': n, 'b': b, 'col': col})
    merged.sort(key=lambda g: -g['n'])
    main = merged[0]
    cols = [hexc(main['col'] * 255)]
    for g in merged[1:]:
        if g['n'] >= 0.12 * main['n'] and min(abs(g['b'] - main['b']), 24 - abs(g['b'] - main['b'])) >= 3:
            cols.append(hexc(g['col'] * 255))
            break
    out['c'] = cols
    out['share'] = round(share, 2)
    return out


def main():
    items = json.load(open(os.path.join(HERE, 'comp_list.json')))
    logos_l, logos_d, themes, report = {}, {}, {}, []
    for it in items:
        key = it['key']
        light = dark = None
        src = None
        fm_color = None
        fid = FM.get(key)
        if fid:
            light = load(fm_logo(fid))
            dk = load(fm_logo(fid, dark=True))
            if light is not None:
                src = f'fotmob:{fid}'
                dark = dk if differs(light, dk) else None
                # color oficial de FotMob: para las copas y continentales, y para los logos en blanco y negro (con él se
                # pinta el fondo de su interfaz)
                info = league_info(fid) if it['kind'] != 'league' or key in ('ESP1',) or palette(light).get('m') else None
                fm_color = (info or {}).get('color')
        if light is None:
            p = pick365(it)
            if p:
                light = load(s365_logo(*p))
                if light is not None:
                    src = f'365:{p[0]}'
        if light is None and key in WIKI and key not in WIKI_SKIP:
            light = load(wiki_logo(WIKI[key]))
            if light is not None:
                src = f'wiki:{WIKI[key]}'
        if light is None:
            report.append(f'SIN LOGO {key} · {it["name"]} ({it.get("country")})')
            continue
        logos_l[key] = webp_uri(light)
        if dark is not None:
            logos_d[key] = webp_uri(dark)
        th = palette(light)
        th['src'] = src
        if dark is not None:
            th['d'] = 1
        if fm_color:
            th['fm'] = fm_color
        themes[key] = th
    json.dump({'v': 1, 'l': logos_l, 'd': logos_d}, open(os.path.join(ROOT, 'src/data/world/comp_logos.json'), 'w'), separators=(',', ':'))
    json.dump(themes, open(os.path.join(ROOT, 'src/data/world/comp_themes.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    size = os.path.getsize(os.path.join(ROOT, 'src/data/world/comp_logos.json'))
    print(f'{len(logos_l)}/{len(items)} logos ({len(logos_d)} con versión oscura) · {size / 1e6:.2f} MB')
    for r in report:
        print(r)
    if 'sheets' in sys.argv:
        sheets(items, logos_l, logos_d, themes)
    if 'review' in sys.argv:
        pick = [it for it in items if it['key'] in logos_l and (str(themes[it['key']].get('src', '')).startswith('wiki') or it['key'] in S365_FIX or themes[it['key']].get('w'))]
        sheets(pick, logos_l, logos_d, themes, name='review')


def sheets(items, logos_l, logos_d, themes, name='sheet'):
    os.makedirs('/tmp/logos_review', exist_ok=True)
    cell, cols = 132, 10
    keys = [it['key'] for it in items]
    for s in range(0, len(keys), 60):
        part = keys[s:s + 60]
        rows = (len(part) + cols - 1) // cols
        out = Image.new('RGB', (cell * cols, rows * (cell + 22)), (60, 60, 60))
        d = ImageDraw.Draw(out)
        for i, k in enumerate(part):
            x, y = (i % cols) * cell, (i // cols) * (cell + 22)
            th = themes.get(k) or {}
            c = (th.get('c') or ['#888888'])[0]
            d.rectangle([x + 2, y + 2, x + cell - 3, y + cell - 3], fill=(250, 250, 250))
            d.rectangle([x + 2, y + cell - 14, x + cell // 2, y + cell - 3], fill=c)
            c2 = (th.get('c') or [None, None])[1] if len(th.get('c') or []) > 1 else None
            if c2:
                d.rectangle([x + cell // 2, y + cell - 14, x + cell - 3, y + cell - 3], fill=c2)
            if k in logos_l:
                im = Image.open(io.BytesIO(base64.b64decode(logos_l[k].split(',')[1]))).convert('RGBA')
                im.thumbnail((cell - 30, cell - 34))
                out.paste(im, (x + (cell - im.width) // 2, y + 6 + (cell - 34 - im.height) // 2), im)
            d.text((x + 4, y + cell + 4), f'{k} {"m" if th.get("m") else ""}{"D" if k in logos_d else ""}{"W" if th.get("w") else ""}', fill=(255, 255, 255))
        out.save(f'/tmp/logos_review/{name}_{s // 60 + 1}.png')
    print('hojas en /tmp/logos_review')


if __name__ == '__main__':
    main()
