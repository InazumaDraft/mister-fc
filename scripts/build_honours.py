#!/usr/bin/env python3
"""Palmarés real de los clubes → src/data/world/honours.json

Entrada: scripts/honours_raw.json (fetch_honours.py: trofeos de FotMob por club) + la Copa Intertoto (Wikipedia, FotMob
no la tiene). Se descartan amistosos/pretemporada, filiales, femenino y repescas; cada competición se clasifica en
internacional / nacional / regional, recibe un nombre en español y el dibujo que le toca (los PNG de src/assets/trophies o
los SVG de components/Palmares.jsx).

Salida compacta: {v, T: [[arte, nombre, categoría, orden, idFotMob, añoNatural]], C: {clubId: [[iT, "temporadas"]]}, L: {liga: idFotMob}}
  · temporadas: «2023/24», «2024», «2002 A» (Apertura)… separadas por «,», de la más reciente a la más antigua.
"""
import json, os, re, sys, urllib.parse, urllib.request
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fetch_honours import LEAGUE_FM, sim  # noqa: E402

ROOT = os.path.join(HERE, '..')
RAW = json.load(open(os.path.join(HERE, 'honours_raw.json'), encoding='utf-8'))
W = json.load(open(os.path.join(ROOT, 'src/data/world/world.json'), encoding='utf-8'))
CLUBS = {str(c['id']): c for c in W['clubs']}
LEAGUES = {l['id']: l for l in W['leagues']}
CN = {k: v['name'] for k, v in W['countries'].items()}
FM2L = {}
for lid, fid in LEAGUE_FM.items():
    if lid in LEAGUES: FM2L.setdefault(int(fid), lid)

# ───────────── competiciones internacionales (por id de FotMob o por nombre) ─────────────
INT_ID = {
    78: ('cwc', 'Mundial de Clubes', 1), 10703: ('intercont', 'Copa Intercontinental', 2),
    42: ('ucl', 'Champions League', 3), 45: ('lib', 'Copa Libertadores', 3), 297: ('ccc', 'Concachampions', 3),
    525: ('afc', 'Champions League de Asia', 3), 526: ('caf', 'Champions League de África', 3),
    73: ('uel', 'Europa League', 4), 299: ('sud', 'Copa Sudamericana', 4), 9469: ('cont2', 'Champions League Two de Asia', 4),
    9468: ('cont2', 'Copa Confederación CAF', 4), 10216: ('uecl', 'Conference League', 5),
    74: ('usc', 'Supercopa de Europa', 6), 491: ('supercont', 'Recopa Sudamericana', 6), 9467: ('supercont', 'Supercopa de África', 6),
    10474: ('cont2', 'Copa Árabe de Clubes', 7), 10043: ('cont2', 'Leagues Cup', 7), 9875: ('supercont', 'Campeones Cup', 8),
    9682: ('cont2', 'Copa Centroamericana de CONCACAF', 7), 11012: ('cont2', 'Campeonato de Clubes de la ASEAN', 7),
    10508: ('cont2', 'African Football League', 7), 11527: ('cont', 'OFC Pro League', 4),
}
INT_NAME = {
    'Inter Continental Cup': ('intercont', 'Copa Intercontinental', 2), "UEFA Cup Winners' Cup": ('recopa_eu', 'Recopa de Europa', 7),
    'OFC Champions League': ('cont', 'Champions League de Oceanía', 3), 'Concacaf League': ('cont2', 'Liga Concacaf', 7),
    'UNCAF Clubs Cup': ('cont2', 'Copa de Clubes UNCAF', 8), 'Cup Winners Cup': ('cont2', 'Recopa de la CONCACAF', 8),
    'AGCFF Gulf Champions League': ('cont2', 'Liga de Campeones del Golfo', 8), 'CECAFA Club Cup': ('cont2', 'Copa CECAFA', 8),
    'J.League Cup / Copa Sudamericana Championship': ('supercont', 'Copa Suruga', 8),
    'UEFA/CONMEBOL Club Challenge': ('supercont', 'Challenge UEFA-CONMEBOL', 8), 'Leagues Cup 2019-2022': ('cont2', 'Leagues Cup', 7),
    'Setanta Cup': ('cont2', 'Setanta Cup', 9), 'Copa Libertadores Play-off': None,
}
INTERTOTO = ('intertoto', 'Copa Intertoto', 8)

# ───────────── amistosos, pretemporada, filiales y repescas: fuera ─────────────
EXCLUDE = {
    'Audi Cup', 'International Champions Cup', 'Emirates Cup', 'Florida Cup', 'Trofeo Joan Gamper', 'Premier League Asia Trophy',
    'Premier League Summer Series', 'J.League World Challenge', 'MLS All-Star', 'Queensland Champions Cup', 'Algarve Football Cup',
    'The Atlantic Cup', 'Copa Ibérica', 'Premier League International Cup', 'Trofeo Silvio Berlusconi', 'Belazovets Friendly Tournament',
    'Medulin Cup', 'Torneo Amistoso de Verano', 'Lunar New Year Cup', 'Arena Cup', 'Tipsport Malta Cup', 'Tipsport Liga', 'Livonia Cup',
    'Winter Cup', 'Mosta Tournament', 'Summer Cup', 'Reykjavik Cup', 'Fotbolti.net Cup A', 'Fotbolti.net Cup B', 'Mobile Mini Sun Cup',
    'Carolina Challenge Cup', 'World Pro Soccer Classic', 'Timbers Preseason Tournament', 'Giants Cup', 'Copa por México',
    'Cuadrangular Bogota', 'Cuadrangular Pereira', 'Cuadrangular Vina del Mar', 'Cuadrangular Internacional - Copa 45 Anos',
    'Torneo de Verano', 'Supercopa Euroamericana', 'Black Label Cup', 'SportPesa Super Cup', 'TSYD Cup', 'Scandinavian Royal League',
    'Freiämter Cup', 'Northern Iceland Cup', 'Unite the Union Champions Cup', 'Sikkim Governors Gold Cup', 'Ultra Cup', 'Beloften',
    'First Division A Qualification', 'Westphalia DFB Pokal Play-off', 'Play-offs 1/2', 'Deprem Cup', 'Donanma Cup', 'Cemal Gürsel Cup',
    'Non League Charity Shield', 'Qatar-UAE Super Cup', 'UAE-Qatar Super Shield', 'UAE-Qatar Challenge Shield', 'Qatar-UAE Challenge Cup',
    'Kakkosen Cup', 'Ykköscup', 'League Cup B', 'Copa Bicentenaria', 'Suramadu Super Cup', 'Piala Presiden', 'NPL Finals',
    'Division 1 - Group B', 'Coppa Italia Serie D', 'Esiliiga B',
}

# ───────────── regionales: chips aparte ─────────────
REGIONAL_RE = re.compile(
    r'^(paulista|carioca|ga[uú]cho|mineiro|baiano|goiano|paraense|catarinense|paranaense|pernambucano|alagoano|matogrossense|'
    r'paraibano|brasiliense|maranhense|potiguar|amazonense|sergipano|piauiense|capixaba|cearense|acreano|tocantinense|rondoniense|'
    r'roraimense|amapaense|sul-mato|copa paulista|copa santa catarina|copa ga[uú]cha|copa rio|copa alagoas|recopa catarinense|'
    r'recopa ga[uú]cha|copa gr[aã]o par[aá]|super copa gr[aã]o par[aá]|reg\. cup|victoria |new south wales|south australia|'
    r'western australia|tasmania|sa federation|t-league|leinster|munster|county antrim|lowland league|south challenge|highland league|'
    r'east of scotland|calcutta|copa santa fe|copa catalunya|supercopa de catalunya|regional leagues|milli k[uü]me|chancellor cup|'
    r'atat[uü]rk cup|brazil state championship|primeira liga$)', re.I)
REGIONAL_ENG = re.compile(r'(senior (challenge )?cup|premier cup|challenge (cup|trophy)|alan turvey|southern league cup|'
                          r'northern premier league)', re.I)
REGIONAL_ES = {'Copa do Nordeste': 'Copa do Nordeste', 'Copa Verde': 'Copa Verde'}

CUP_RE = re.compile(r'(\bcup\b|\bcopa\b|pokal|coupe|coppa|ta[cç]a|\bkupa|cupa\b|\bkup\b|puchar|cupen|beker|\btrophy\b|shield|'
                    r'norgesmesterskapet|steypid|piala|c[uú]p qu[oố]c gia|\bbikar)', re.I)
SUPER_RE = re.compile(r'(super ?cup|supercopa|super copa|supercoppa|superkupa|supercupa|superpuchar|troph[ée]e des champions|'
                      r'community shield|charity shield|campe[oó]n de campeones|supercopa mx|trofeo de campeones|'
                      r"president'?s cup|champions cup|^recopa$|sheikh jassem)", re.I)
LCUP_RE = re.compile(r'(league cup|efl cup|coupe de la ligue|j\. league cup|k league cup|liga pokal|toto cup|qsl cup|copa de la liga|'
                     r'cupa ligii|virsliga cup|copa de la superliga|^finland cup$)', re.I)
MINOR_CUP = {'EFL Trophy', 'FA Vase', 'National League Cup', 'Copa Federacion', 'Coppa Italia Serie C', 'USL Cup', 'NPSL Members Cup',
             'Challenge Cup', 'Special Competition', 'Copa Perú', 'Piala Indonesia', 'Vice President Cup', 'Crown Prince Cup', 'QFA Cup',
             'Copa Inca', 'AIFF Super Cup', 'IFA Shield', 'Federation Cup'}
MINOR_BY_COUNTRY = {('ENG', 'FA Trophy')}

# nombres en español para copas y supercopas conocidas (las genéricas se nombran con el país)
CUP_NAMES = {
    'FA Cup': 'FA Cup', 'Copa del Rey': 'Copa del Rey', 'DFB Pokal': 'DFB-Pokal', 'Coppa Italia': 'Coppa Italia',
    'Coupe de France': 'Copa de Francia', 'KNVB Cup': 'Copa de los Países Bajos', 'Taça de Portugal': 'Copa de Portugal',
    'Scottish Cup': 'Copa de Escocia', 'Welsh Cup': 'Copa de Gales', 'Irish Cup': 'Copa de Irlanda del Norte', 'FAI Cup': 'Copa de Irlanda',
    'Copa do Brasil': 'Copa de Brasil', 'Copa MX': 'Copa MX', 'Open Cup': 'US Open Cup', 'Canadian Championship': 'Campeonato Canadiense',
    'Emperor Cup': 'Copa del Emperador', "King's Cup": 'Copa del Rey de Arabia', 'Amir of Qatar Cup': 'Copa del Emir', 'Qatar Cup': 'Copa del Príncipe (Catar)',
    'Presidents Cup': 'Copa del Presidente (EAU)', 'State Cup': 'Copa de Israel', 'Hazfi Cup': 'Copa Hazfi', 'Nedbank Cup': 'Nedbank Cup',
    'Australia Cup': 'Copa de Australia', 'Chatham Cup': 'Chatham Cup', 'Malaysia Cup': 'Malaysia Cup', 'Copa Presidente': 'Copa Presidente (Honduras)',
    'Norgesmesterskapet': 'Copa de Noruega', 'Svenska Cupen': 'Copa de Suecia', 'DBU Pokalen': 'Copa de Dinamarca', 'Suomen Cup': 'Copa de Finlandia',
    'Magyar Kupa': 'Copa de Hungría', 'Cupa României': 'Copa de Rumanía', 'Kup Srbije': 'Copa de Serbia', 'Cupa Moldova': 'Copa de Moldavia',
    'Coupe de Luxembourg': 'Copa de Luxemburgo', 'Coupe Nationale': 'Copa de Argelia', 'Rock Cup': 'Copa de Gibraltar',
    'Copa Constitució': 'Copa de Andorra', 'Løgmanssteypid': 'Copa de las Islas Feroe', 'David Kipiani Cup': 'Copa de Georgia',
    'FA Trophy': 'Copa de Malta', 'South Africa 8 Cup': 'MTN 8', 'Shield Cup': 'Copa de Kenia', 'Cúp Quốc gia': 'Copa de Vietnam',
    'Chinese FA Cup': 'Copa de China', 'Belgian Cup': 'Copa de Bélgica', 'Turkish Cup': 'Copa de Turquía', 'Greece Cup': 'Copa de Grecia',
    'Czech Cup': 'Copa de Chequia', 'Croatian Cup': 'Copa de Croacia', 'Icelandic Cup': 'Copa de Islandia', 'Cyprus Cup': 'Copa de Chipre',
    'Egypt Cup': 'Copa de Egipto', 'Slovenia Cup': 'Copa de Eslovenia', 'Ukraine Cup': 'Copa de Ucrania', 'Belarusian Cup': 'Copa de Bielorrusia',
    'Macedonian Cup': 'Copa de Macedonia del Norte', 'Swiss Cup': 'Copa de Suiza', 'Copa Argentina': 'Copa Argentina', 'Copa Chile': 'Copa Chile',
    'Copa Colombia': 'Copa Colombia', 'Copa Ecuador': 'Copa Ecuador', 'Copa Paraguay': 'Copa Paraguay', 'Copa Bolivia': 'Copa Bolivia',
    'Copa Venezuela': 'Copa Venezuela', 'Copa Uruguay': 'Copa Uruguay', 'Copa Costa Rica': 'Copa Costa Rica', 'Copa Bicentenario': 'Copa Bicentenario',
    'EFL Trophy': 'EFL Trophy', 'FA Vase': 'FA Vase', 'National League Cup': 'Copa de la National League', 'Copa Federacion': 'Copa RFEF',
    'Coppa Italia Serie C': 'Coppa Italia Serie C', 'USL Cup': 'USL Cup', 'Special Competition': 'Special Competition (Ghana)',
    'Copa Perú': 'Copa Perú', 'Piala Indonesia': 'Copa de Indonesia', 'IFA Shield': 'IFA Shield', 'Federation Cup': 'Federation Cup',
    'AIFF Super Cup': 'Super Cup (India)', 'Crown Prince Cup': 'Copa del Príncipe Heredero', 'QFA Cup': 'Copa QFA', 'Copa Inca': 'Copa Inca',
    'Vice President Cup': 'Copa del Vicepresidente', 'Challenge Cup': 'Challenge Cup', 'NPSL Members Cup': 'NPSL Members Cup',
    'Toto Cup Ligat Al': 'Copa Toto', 'Toto Cup Ligat Leumit': 'Copa Toto (Leumit)', 'EFL Cup': 'Copa de la Liga (EFL Cup)',
    'Coupe de la Ligue': 'Copa de la Liga de Francia', 'Liga Pokal': 'Copa de la Liga de Alemania', 'J. League Cup': 'Copa de la J. League',
    'K League Cup': 'Copa de la K League', 'QSL Cup': 'Copa de la QSL', 'Copa de la Liga': 'Copa de la Liga', 'Cupa Ligii': 'Copa de la Liga de Rumanía',
    'Virsliga Cup': 'Copa de la Virsliga', 'Copa de la Superliga': 'Copa de la Superliga', 'Finland Cup': 'Copa de la Liga de Finlandia',
}
SUPER_NAMES = {
    'Supercopa de España': 'Supercopa de España', 'Community Shield': 'Community Shield', 'Charity Shield': 'Charity Shield',
    'Trophée des champions': 'Trofeo de Campeones (Francia)', 'Campeón de Campeones': 'Campeón de Campeones', 'Supercopa MX': 'Supercopa MX',
    'Trofeo de Campeones': 'Trofeo de Campeones (Argentina)', 'Supercopa Internacional': 'Supercopa Internacional',
    "FAI President's Cup": 'President’s Cup (Irlanda)', 'Thai Champions Cup': 'Supercopa de Tailandia', 'Sheikh Jassem Cup': 'Copa Sheikh Jassem',
}
# ligas: nombre a mostrar para las de nuestro juego
LEAGUE_NAMES = {'ESP1': 'LaLiga', 'ESP2': 'Segunda División', 'ESP3': 'Primera Federación', 'ESP4': 'Segunda Federación', 'ESP5': 'Tercera Federación'}
# ligas sin id de FotMob en nuestro juego: categoría a mano (las demás, por el nombre)
TIER_BY_NAME = {
    ('MAS', 'Premier League'): 2, ('GRE', 'Football League'): 2, ('ARG', 'Prim B Metro'): 3, ('ARG', 'Torneo Federal A'): 3,
    ('ARG', 'Primera C'): 4, ('ARG', 'Primera D'): 5, ('POR', 'Campeonato de Portugal Prio'): 4, ('SUI', '1. Liga Promotion'): 3,
    ('JPN', 'Japan Football League'): 4, ('USA', 'NASL'): 2, ('FIN', 'Ykkönen'): 2, ('UZB', 'Pro League A'): 2, ('GRE', 'Gamma Ethniki'): 3,
    ('ALB', '2nd Division'): 3, ('ENG', 'National League'): 5, ('USA', 'NISA'): 3, ('USA', 'NPSL'): 4, ('USA', 'USL 2'): 4,
    ('CHI', 'Tercera A'): 3, ('KSA', 'Division 2'): 3, ('BRA', 'Serie D'): 4, ('AUS', 'Championship'): 2, ('NZL', 'National League'): 1,
}
T2_RE = re.compile(r'(\b2\b|\bII\b|\bB\b|2a\b|2nd|\bsecond|segunda|segundo|zweite|seconda|ascenso|expansi|nacional b|primera b|'
                   r'\bi liga\b|1 lyga|persha|first league|birinci|liga prom|1st division|first division|1\. division|1\. deild|ykk|'
                   r'obos|superettan|eerste|challenge league|leumit|azadegan|league one|china league|saudi first|division 1|'
                   r'championship|liga 2|ligue 2|serie b|s[ée]rie b|super league 2|nb ii|fnl|croatia 2|peru 2|1\. liga)', re.I)
T3_RE = re.compile(r'(\b[3-9]\b|third|tercera|terceira|dritte|serie c|s[ée]rie c|serie d|league two|national 1|tweede|ii liga|'
                   r'division 2|2\. (division|deild|divisjon|lig|snl|liga)|primera c|primera d)', re.I)


def season_label(s):
    s = s.strip().replace('  ', ' ')
    s = re.sub(r'\*.*$', '', s).strip()
    s = re.sub(r'\s*\(\d+\)$', '', s)
    s = re.sub(r'\s*-\s*Copa de Honor$', ' Honor', s)
    m = re.match(r'^(?:M[ée]xico|Prode)\s+(\d{2,4})$', s)
    if m:
        y = m.group(1); return y if len(y) == 4 else ('19' + y)
    m = re.match(r'^(\d{4})\s*[/-]\s*(\d{2,4})(?:\s+(.*))?$', s)
    suf = ''
    if m:
        a, b, rest = m.group(1), m.group(2), (m.group(3) or '')
        lab = f'{a}/{b[-2:]}' if len(b) >= 2 and len(b) != 1 else a
        if len(b) == 1: lab = a  # «2003-2»: segunda edición del año
    else:
        m = re.match(r'^(\d{4})s?(?:\s+(.*))?$', s)
        if not m: return s[:14]
        lab, rest = m.group(1), (m.group(2) or '')
    rest = rest.strip().lower()
    for k, v in (('apertura', 'A'), ('clausura', 'C'), ('verano', 'V'), ('invierno', 'I'), ('inverno', 'I'), ('metropolitano', 'M'),
                 ('nacional', 'N'), ('adecuación', 'Ad'), ('copa', 'Copa'), ('honor', 'Honor'), ('supplementary', 'Supl.')):
        if k in rest: suf = v; break
    return lab + (' ' + suf if suf else '')


def year_of(lab):
    m = re.match(r'(\d{4})', lab)
    return int(m.group(1)) if m else 0


def classify(name, lid, country):
    """→ (arte, nombre, categoría, orden) o None para descartar."""
    lid = int(lid) if str(lid).lstrip('-').isdigit() else -1
    if name in EXCLUDE or re.search(r'\((W|U\d+)\)|women|youth|qualification|play-?off', name, re.I): return None
    if lid in INT_ID: a, n, o = INT_ID[lid]; return (a, n, 'int', o)
    if name in INT_NAME:
        v = INT_NAME[name]
        return None if v is None else (v[0], v[1], 'int', v[2])
    if name == 'Super Liga' and country in ('MEX', 'USA'): return ('cont2', 'SuperLiga', 'int', 8)
    if name in REGIONAL_ES: return (None, REGIONAL_ES[name], 'reg', 50)
    if REGIONAL_RE.search(name) or (country == 'ENG' and REGIONAL_ENG.search(name) and name not in ('FA Trophy',)): return (None, name, 'reg', 60)
    pais = CN.get(country, country)
    # ligas de nuestro juego (por id de FotMob)
    if lid in FM2L:
        L = LEAGUES[FM2L[lid]]
        tier = int(L['tier'])
        nm = LEAGUE_NAMES.get(L['id']) or name
        if lid == 47: return ('pl', nm, 'nac', 10)
        if lid == 54: return ('schale', nm, 'nac', 10)
        if lid == 87: return ('laliga', nm, 'nac', 10)
        if lid == 140: return ('laliga2', nm, 'nac', 14)  # LaLiga Hypermotion: el mismo trofeo que LaLiga, en oro
        return ('liga' if tier == 1 else 'liga2' if tier == 2 else 'liga3', nm, 'nac', 10 if tier == 1 else 14 if tier == 2 else 15)
    is_super = bool(SUPER_RE.search(name)) and name not in ('Presidents Cup', 'CONCACAF Champions Cup')
    if name == 'Superliga' and country == 'COL': is_super = True
    if name == 'Recopa' and country != 'CRC': is_super = False
    if is_super:
        nm = SUPER_NAMES.get(name) or f'Supercopa de {pais}'
        art = 'supercopa_es' if lid == 139 else 'escudo' if 'shield' in name.lower() else 'supercopa'
        return (art, nm, 'nac', 12)
    if LCUP_RE.search(name) and name not in ('FA Trophy',):
        return ('copa_liga', CUP_NAMES.get(name) or ('Copa de la Liga' if name == 'League Cup' else name), 'nac', 13)
    if name in MINOR_CUP or (country, name) in MINOR_BY_COUNTRY:
        return ('copa_liga', CUP_NAMES.get(name, name), 'nac', 16)
    if CUP_RE.search(name):
        nm = CUP_NAMES.get(name) or (f'Copa de {pais}' if re.fullmatch(r'(FA )?Cup', name) else name)
        # la Copa del Rey española tiene su ilustración; la de Arabia (King's Cup) usa la copa genérica con corona
        art = 'copa_rey' if lid == 138 or (name == 'Copa del Rey' and country == 'ESP') else 'copa_corona' if name in ('Copa del Rey', "King's Cup") else 'copa'
        return (art, nm, 'nac', 11)
    # liga que no está en el juego: categoría a mano o por el nombre
    tier = TIER_BY_NAME.get((country, name))
    if tier is None: tier = 3 if T3_RE.search(name) else 2 if T2_RE.search(name) else 1
    return ('liga' if tier == 1 else 'liga2' if tier == 2 else 'liga3', name, 'nac', 10 if tier == 1 else 14 if tier == 2 else 15)


# ───────────── Copa Intertoto (1995–2008) desde Wikipedia ─────────────
WIKI_FLAG = {'SLO': 'SVN', 'SCG': 'SRB', 'FRY': 'SRB', 'GER': 'GER', 'NED': 'NED', 'SUI': 'SUI', 'CRO': 'CRO', 'DEN': 'DEN', 'POR': 'POR'}


def intertoto():
    ua = 'MisterFCAssetFetcher/1.0 (personal project) curl/8.5'
    out = []
    for sec, all_winners in ((14, False), (15, True)):
        url = 'https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'parse', 'page': 'UEFA_Intertoto_Cup', 'prop': 'wikitext', 'section': sec, 'format': 'json'})
        cache = os.path.expanduser(f'~/.cache/honours/wiki_intertoto_{sec}.json')
        if os.path.exists(cache): t = json.load(open(cache))
        else:
            req = urllib.request.Request(url, headers={'User-Agent': ua})
            t = json.loads(urllib.request.urlopen(req, timeout=40).read())['parse']['wikitext']['*']
            os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(t, open(cache, 'w'))
        year = None
        for row in t.split('|-'):
            m = re.search(r'\[\[(\d{4}) UEFA Intertoto Cup', row)
            if m: year = int(m.group(1))
            teams = re.findall(r'\{\{flagicon\|([A-Z]{3})(?:\|[^}]*)?\}\}\s*\'*\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', row)
            if not teams or year is None: continue
            for flag, target, label in (teams if all_winners else teams[:1]):
                out.append((year, WIKI_FLAG.get(flag, flag), target.strip(), (label or target).strip()))
    return out


def match_club(country, *names):
    best, bs = None, 0
    for c in W['clubs']:
        if c['country'] != country or not c.get('league'): continue
        if re.search(r'\b(B|II|2|Next Gen|Atlètic|Mirandilla|Ilicitano|Onubense|U\d\d)\b', c['name']): continue
        for n in names:
            n2 = re.sub(r'\b(F\.?C\.?|C\.?F\.?|S\.?C\.?|A\.?F\.?C\.?)\b', '', n).strip()
            for cn in (c['name'], c.get('full') or ''):
                s = max(sim(cn, n), sim(cn, n2))
                if s > bs: best, bs = c, s
    return (best, bs) if bs >= 0.74 else (None, bs)


def main():
    T, TI = [], {}
    C = defaultdict(list)
    dropped, regional = Counter(), Counter()

    def tindex(art, nm, cat, order, fid, cal):
        key = (art, nm, cat)
        if key not in TI:
            TI[key] = len(T); T.append([art, nm, cat, order, fid, cal])
        return TI[key]

    for cid, v in RAW.items():
        c = CLUBS.get(cid)
        if not c: continue
        acc = defaultdict(list)
        for name, lid, won, seasons in v['t']:
            k = classify(name, lid, c['country'])
            if k is None: dropped[name] += won; continue
            art, nm, cat, order = k
            if cat == 'reg': regional[nm] += 1
            labs = [season_label(s) for s in (seasons or '').split(',') if s.strip()]
            cal = 1 if labs and all('/' not in x for x in labs) else 0
            fid = int(lid) if str(lid).lstrip('-').isdigit() and int(lid) > 0 else 0
            ti = tindex(art, nm, cat, order, fid, cal)
            acc[ti] += labs
        for ti, labs in acc.items():
            labs = sorted(set(labs), key=lambda x: (-year_of(x), x))
            C[cid].append([ti, ','.join(labs)])

    # Intertoto
    found, miss = 0, []
    by_club = defaultdict(list)
    for year, country, target, label in intertoto():
        c, s = match_club(country, label, target)
        if not c: miss.append((year, country, label, round(s, 2))); continue
        by_club[str(c['id'])].append(str(year)); found += 1
    ti = tindex(*INTERTOTO[:2], 'int', INTERTOTO[2], 0, 1)
    for cid, ys in by_club.items():
        C[cid].append([ti, ','.join(sorted(set(ys), reverse=True))])
    print(f'Intertoto: {found} títulos enlazados · sin club en el juego: {len(miss)}')
    for m in miss: print('   ', m)

    # orden dentro de cada club: categoría, prestigio, número de títulos
    for cid in C:
        C[cid].sort(key=lambda e: (T[e[0]][3], -len(e[1].split(','))))
    L = {lid: int(fid) for lid, fid in LEAGUE_FM.items() if lid in LEAGUES}
    out = {'v': 1, 'T': T, 'C': dict(C), 'L': L}
    dst = os.path.join(ROOT, 'src/data/world/honours.json')
    s = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    open(dst, 'w', encoding='utf-8').write(s)
    print(f'{dst}: {len(C)} clubes con títulos · {len(T)} trofeos distintos · {len(s) // 1024} KB')
    print('descartados (amistosos, etc.):', sum(dropped.values()), 'títulos ·', ', '.join(f'{k} {v}' for k, v in dropped.most_common(12)))
    arts = Counter(t[0] for t in T)
    print('dibujos:', dict(arts))


if __name__ == '__main__':
    main()
