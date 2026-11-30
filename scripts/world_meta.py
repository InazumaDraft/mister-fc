"""Metadatos del «Mundo»: países/asociaciones, nacionalidades y formatos de liga.

Los formatos se exportan tal cual a src/data/world/world.json y el motor JS los interpreta:

stages / phases
  {"type": "rr", "rr": 2, "groups": "conf"|"zones"|None}
  {"type": "split", "carry": "full"|"half", "groups": [{"name", "from", "to", "rr"}]}
  {"type": "ko", "name", "seeds": N, "per": "table"|"group"|"cross", "bracket": [...], "legs": [...],
   "tie": "pens"|"seed", "neutralFinal": bool, "crossFinal": {"legs": 1}}
Brackets: lista de rondas; cada ronda es una lista de cruces [A, B] con referencias "S3" (3.º cabeza
de serie) o "W1.2" (ganador del cruce 2 de la ronda 1). En eliminatorias a doble partido, A juega la
vuelta en casa; a partido único, A es local (salvo final neutral).
"""
import gettext
import pycountry

ES = gettext.translation("iso3166-1", pycountry.LOCALES_DIR, languages=["es"])

# ───────────── Asociaciones (código FIFA) ─────────────
# code: (nombre español, bandera, confederación, [nombres en inglés que usan ESPN/Wikipedia])
ASSOC = {
    # UEFA
    "ENG": ("Inglaterra", "gb-eng", "UEFA", ["England"]),
    "SCO": ("Escocia", "gb-sct", "UEFA", ["Scotland"]),
    "WAL": ("Gales", "gb-wls", "UEFA", ["Wales"]),
    "NIR": ("Irlanda del Norte", "gb-nir", "UEFA", ["Northern Ireland"]),
    "IRL": ("Irlanda", "ie", "UEFA", ["Republic of Ireland", "Ireland"]),
    "ESP": ("España", "es", "UEFA", ["Spain"]),
    "GER": ("Alemania", "de", "UEFA", ["Germany"]),
    "ITA": ("Italia", "it", "UEFA", ["Italy"]),
    "FRA": ("Francia", "fr", "UEFA", ["France"]),
    "POR": ("Portugal", "pt", "UEFA", ["Portugal"]),
    "NED": ("Países Bajos", "nl", "UEFA", ["Netherlands"]),
    "BEL": ("Bélgica", "be", "UEFA", ["Belgium"]),
    "TUR": ("Turquía", "tr", "UEFA", ["Turkey", "Türkiye"]),
    "AUT": ("Austria", "at", "UEFA", ["Austria"]),
    "SUI": ("Suiza", "ch", "UEFA", ["Switzerland"]),
    "DEN": ("Dinamarca", "dk", "UEFA", ["Denmark"]),
    "GRE": ("Grecia", "gr", "UEFA", ["Greece"]),
    "NOR": ("Noruega", "no", "UEFA", ["Norway"]),
    "SWE": ("Suecia", "se", "UEFA", ["Sweden"]),
    "ISR": ("Israel", "il", "UEFA", ["Israel"]),
    "CYP": ("Chipre", "cy", "UEFA", ["Cyprus"]),
    "ROU": ("Rumanía", "ro", "UEFA", ["Romania"]),
    "CZE": ("Chequia", "cz", "UEFA", ["Czechia", "Czech Republic"]),
    "POL": ("Polonia", "pl", "UEFA", ["Poland"]),
    "CRO": ("Croacia", "hr", "UEFA", ["Croatia"]),
    "SRB": ("Serbia", "rs", "UEFA", ["Serbia"]),
    "UKR": ("Ucrania", "ua", "UEFA", ["Ukraine"]),
    "HUN": ("Hungría", "hu", "UEFA", ["Hungary"]),
    "SVK": ("Eslovaquia", "sk", "UEFA", ["Slovakia"]),
    "SVN": ("Eslovenia", "si", "UEFA", ["Slovenia"]),
    "BUL": ("Bulgaria", "bg", "UEFA", ["Bulgaria"]),
    "AZE": ("Azerbaiyán", "az", "UEFA", ["Azerbaijan"]),
    "ARM": ("Armenia", "am", "UEFA", ["Armenia"]),
    "ALB": ("Albania", "al", "UEFA", ["Albania"]),
    "GEO": ("Georgia", "ge", "UEFA", ["Georgia"]),
    "FIN": ("Finlandia", "fi", "UEFA", ["Finland"]),
    "LVA": ("Letonia", "lv", "UEFA", ["Latvia"]),
    "LTU": ("Lituania", "lt", "UEFA", ["Lithuania"]),
    "EST": ("Estonia", "ee", "UEFA", ["Estonia"]),
    "LUX": ("Luxemburgo", "lu", "UEFA", ["Luxembourg"]),
    "MNE": ("Montenegro", "me", "UEFA", ["Montenegro"]),
    "MLT": ("Malta", "mt", "UEFA", ["Malta"]),
    "FRO": ("Islas Feroe", "fo", "UEFA", ["Faroe Islands"]),
    "MDA": ("Moldavia", "md", "UEFA", ["Moldova"]),
    "AND": ("Andorra", "ad", "UEFA", ["Andorra"]),
    "KAZ": ("Kazajistán", "kz", "UEFA", ["Kazakhstan"]),
    "GIB": ("Gibraltar", "gi", "UEFA", ["Gibraltar"]),
    "KOS": ("Kosovo", "xk", "UEFA", ["Kosovo"]),
    "SMR": ("San Marino", "sm", "UEFA", ["San Marino"]),
    "MKD": ("Macedonia del Norte", "mk", "UEFA", ["North Macedonia"]),
    "ISL": ("Islandia", "is", "UEFA", ["Iceland"]),
    "BIH": ("Bosnia y Herzegovina", "ba", "UEFA", ["Bosnia and Herzegovina"]),
    "BLR": ("Bielorrusia", "by", "UEFA", ["Belarus"]),
    "LIE": ("Liechtenstein", "li", "UEFA", ["Liechtenstein"]),
    # CONMEBOL
    "ARG": ("Argentina", "ar", "CONMEBOL", ["Argentina"]),
    "BRA": ("Brasil", "br", "CONMEBOL", ["Brazil"]),
    "COL": ("Colombia", "co", "CONMEBOL", ["Colombia"]),
    "CHI": ("Chile", "cl", "CONMEBOL", ["Chile"]),
    "PER": ("Perú", "pe", "CONMEBOL", ["Peru"]),
    "URU": ("Uruguay", "uy", "CONMEBOL", ["Uruguay"]),
    "ECU": ("Ecuador", "ec", "CONMEBOL", ["Ecuador"]),
    "PAR": ("Paraguay", "py", "CONMEBOL", ["Paraguay"]),
    "BOL": ("Bolivia", "bo", "CONMEBOL", ["Bolivia"]),
    "VEN": ("Venezuela", "ve", "CONMEBOL", ["Venezuela"]),
    # CONCACAF
    "USA": ("Estados Unidos", "us", "CONCACAF", ["USA", "United States"]),
    "MEX": ("México", "mx", "CONCACAF", ["Mexico"]),
    "CAN": ("Canadá", "ca", "CONCACAF", ["Canada"]),
    "CRC": ("Costa Rica", "cr", "CONCACAF", ["Costa Rica"]),
    "GUA": ("Guatemala", "gt", "CONCACAF", ["Guatemala"]),
    "HON": ("Honduras", "hn", "CONCACAF", ["Honduras"]),
    "SLV": ("El Salvador", "sv", "CONCACAF", ["El Salvador"]),
    "PAN": ("Panamá", "pa", "CONCACAF", ["Panama"]),
    # AFC
    "JPN": ("Japón", "jp", "AFC", ["Japan"]),
    "KSA": ("Arabia Saudí", "sa", "AFC", ["Saudi Arabia"]),
    "AUS": ("Australia", "au", "AFC", ["Australia"]),
    "CHN": ("China", "cn", "AFC", ["China", "China PR"]),
    "IND": ("India", "in", "AFC", ["India"]),
    "KOR": ("Corea del Sur", "kr", "AFC", ["South Korea", "Korea Republic"]),
    "QAT": ("Catar", "qa", "AFC", ["Qatar"]),
    "UAE": ("Emiratos Árabes Unidos", "ae", "AFC", ["United Arab Emirates"]),
    "IRN": ("Irán", "ir", "AFC", ["Iran"]),
    "IRQ": ("Irak", "iq", "AFC", ["Iraq"]),
    "UZB": ("Uzbekistán", "uz", "AFC", ["Uzbekistan"]),
    "THA": ("Tailandia", "th", "AFC", ["Thailand"]),
    "VIE": ("Vietnam", "vn", "AFC", ["Vietnam"]),
    "MAS": ("Malasia", "my", "AFC", ["Malaysia"]),
    "IDN": ("Indonesia", "id", "AFC", ["Indonesia"]),
    "NZL": ("Nueva Zelanda", "nz", "OFC", ["New Zealand"]),
    "OMA": ("Omán", "om", "AFC", ["Oman"]),
    # CAF
    "RSA": ("Sudáfrica", "za", "CAF", ["South Africa"]),
    "EGY": ("Egipto", "eg", "CAF", ["Egypt"]),
    "MAR": ("Marruecos", "ma", "CAF", ["Morocco"]),
    "TUN": ("Túnez", "tn", "CAF", ["Tunisia"]),
    "ALG": ("Argelia", "dz", "CAF", ["Algeria"]),
    "NGA": ("Nigeria", "ng", "CAF", ["Nigeria"]),
    "GHA": ("Ghana", "gh", "CAF", ["Ghana"]),
    "TAN": ("Tanzania", "tz", "CAF", ["Tanzania"]),
    "ANG": ("Angola", "ao", "CAF", ["Angola"]),
    "RWA": ("Ruanda", "rw", "CAF", ["Rwanda"]),
    "MLI": ("Malí", "ml", "CAF", ["Mali"]),
    "BOT": ("Botsuana", "bw", "CAF", ["Botswana"]),
    "TOG": ("Togo", "tg", "CAF", ["Togo"]),
    "CIV": ("Costa de Marfil", "ci", "CAF", ["Ivory Coast", "Côte d'Ivoire"]),
    "BDI": ("Burundi", "bi", "CAF", ["Burundi"]),
    "LBY": ("Libia", "ly", "CAF", ["Libya"]),
    "MTN": ("Mauritania", "mr", "CAF", ["Mauritania"]),
    "KEN": ("Kenia", "ke", "CAF", ["Kenya"]),
    "GUI": ("Guinea", "gn", "CAF", ["Guinea"]),
    "ZAM": ("Zambia", "zm", "CAF", ["Zambia"]),
    "CGO": ("Congo", "cg", "CAF", ["Congo"]),
    "COD": ("RD Congo", "cd", "CAF", ["Congo DR", "DR Congo"]),
    "MOZ": ("Mozambique", "mz", "CAF", ["Mozambique"]),
    "UGA": ("Uganda", "ug", "CAF", ["Uganda"]),
    "GAB": ("Gabón", "ga", "CAF", ["Gabon"]),
    "COM": ("Comoras", "km", "CAF", ["Comoros Islands", "Comoros"]),
    "BFA": ("Burkina Faso", "bf", "CAF", ["Burkina Faso"]),
    "SEN": ("Senegal", "sn", "CAF", ["Senegal"]),
    "LBR": ("Liberia", "lr", "CAF", ["Liberia"]),
    "CMR": ("Camerún", "cm", "CAF", ["Cameroon"]),
}
EN2ASSOC = {en: code for code, v in ASSOC.items() for en in v[3]}

# Nombres en español para nacionalidades frecuentes (el resto sale de pycountry)
NAT_ES = {
    "USA": ("Estados Unidos", "us"), "England": ("Inglaterra", "gb-eng"), "Scotland": ("Escocia", "gb-sct"),
    "Wales": ("Gales", "gb-wls"), "Northern Ireland": ("Irlanda del Norte", "gb-nir"),
    "Republic of Ireland": ("Irlanda", "ie"), "Türkiye": ("Turquía", "tr"), "Turkey": ("Turquía", "tr"),
    "China PR": ("China", "cn"), "Congo DR": ("RD Congo", "cd"), "Congo": ("Congo", "cg"),
    "Ivory Coast": ("Costa de Marfil", "ci"), "Cape Verde Islands": ("Cabo Verde", "cv"),
    "South Korea": ("Corea del Sur", "kr"), "Kosovo": ("Kosovo", "xk"), "Russia": ("Rusia", "ru"),
    "Iran": ("Irán", "ir"), "Syria": ("Siria", "sy"), "Palestine": ("Palestina", "ps"),
    "Chinese Taipei": ("Taiwán", "tw"), "Curaçao": ("Curazao", "cw"), "Bonaire": ("Bonaire", "bq"),
    "Sint Maarten": ("San Martín", "sx"), "St Lucia": ("Santa Lucía", "lc"),
    "St Kitts and Nevis": ("San Cristóbal y Nieves", "kn"), "St Vincent and Grenadines": ("San Vicente y las Granadinas", "vc"),
    "Comoros Islands": ("Comoras", "km"), "Martinique": ("Martinica", "mq"), "Guadeloupe": ("Guadalupe", "gp"),
    "French Guiana": ("Guayana Francesa", "gf"), "New Caledonia": ("Nueva Caledonia", "nc"), "Eswatini": ("Esuatini", "sz"),
    "Moldova": ("Moldavia", "md"), "Tanzania": ("Tanzania", "tz"), "Bolivia": ("Bolivia", "bo"), "Venezuela": ("Venezuela", "ve"),
    "Vietnam": ("Vietnam", "vn"), "Czechia": ("Chequia", "cz"), "North Macedonia": ("Macedonia del Norte", "mk"),
    "Netherlands": ("Países Bajos", "nl"), "Bosnia and Herzegovina": ("Bosnia y Herzegovina", "ba"),
    "Trinidad and Tobago": ("Trinidad y Tobago", "tt"), "Antigua and Barbuda": ("Antigua y Barbuda", "ag"),
    "Equatorial Guinea": ("Guinea Ecuatorial", "gq"), "Central African Republic": ("Rep. Centroafricana", "cf"),
    "Dominican Republic": ("Rep. Dominicana", "do"), "Guinea-Bissau": ("Guinea-Bisáu", "gw"), "Hong Kong": ("Hong Kong", "hk"),
    "United Arab Emirates": ("Emiratos Árabes Unidos", "ae"), "Saudi Arabia": ("Arabia Saudí", "sa"),
    "South Africa": ("Sudáfrica", "za"), "South Sudan": ("Sudán del Sur", "ss"), "Faroe Islands": ("Islas Feroe", "fo"),
    "Cayman Islands": ("Islas Caimán", "ky"), "Puerto Rico": ("Puerto Rico", "pr"), "Montserrat": ("Montserrat", "ms"),
    "New Zealand": ("Nueva Zelanda", "nz"), "Sierra Leone": ("Sierra Leona", "sl"), "Mali": ("Malí", "ml"),
    "Cameroon": ("Camerún", "cm"), "Japan": ("Japón", "jp"), "Gabon": ("Gabón", "ga"), "Benin": ("Benín", "bj"),
    "Belarus": ("Bielorrusia", "by"), "Kazakhstan": ("Kazajistán", "kz"), "Azerbaijan": ("Azerbaiyán", "az"),
    "Uzbekistan": ("Uzbekistán", "uz"), "Lebanon": ("Líbano", "lb"), "Jordan": ("Jordania", "jo"), "Iraq": ("Irak", "iq"),
    "Qatar": ("Catar", "qa"), "Thailand": ("Tailandia", "th"), "Malaysia": ("Malasia", "my"), "Philippines": ("Filipinas", "ph"),
    "Afghanistan": ("Afganistán", "af"), "Pakistan": ("Pakistán", "pk"), "Bangladesh": ("Bangladés", "bd"),
    "Kenya": ("Kenia", "ke"), "Rwanda": ("Ruanda", "rw"), "Botswana": ("Botsuana", "bw"), "Lesotho": ("Lesoto", "ls"),
    "Ukraine": ("Ucrania", "ua"), "Belgium": ("Bélgica", "be"), "Morocco": ("Marruecos", "ma"), "Algeria": ("Argelia", "dz"),
    "Tunisia": ("Túnez", "tn"), "Egypt": ("Egipto", "eg"), "Libya": ("Libia", "ly"), "Sudan": ("Sudán", "sd"),
    "Haiti": ("Haití", "ht"), "Panama": ("Panamá", "pa"), "Peru": ("Perú", "pe"), "Brazil": ("Brasil", "br"),
    "Mexico": ("México", "mx"), "Canada": ("Canadá", "ca"), "Germany": ("Alemania", "de"), "Spain": ("España", "es"),
    "France": ("Francia", "fr"), "Italy": ("Italia", "it"), "Switzerland": ("Suiza", "ch"), "Sweden": ("Suecia", "se"),
    "Norway": ("Noruega", "no"), "Denmark": ("Dinamarca", "dk"), "Finland": ("Finlandia", "fi"), "Iceland": ("Islandia", "is"),
    "Poland": ("Polonia", "pl"), "Hungary": ("Hungría", "hu"), "Greece": ("Grecia", "gr"), "Cyprus": ("Chipre", "cy"),
    "Romania": ("Rumanía", "ro"), "Croatia": ("Croacia", "hr"), "Slovenia": ("Eslovenia", "si"), "Slovakia": ("Eslovaquia", "sk"),
    "Lithuania": ("Lituania", "lt"), "Latvia": ("Letonia", "lv"), "Estonia": ("Estonia", "ee"), "Luxembourg": ("Luxemburgo", "lu"),
    "Suriname": ("Surinam", "sr"), "Guyana": ("Guyana", "gy"), "Jamaica": ("Jamaica", "jm"), "Grenada": ("Granada", "gd"),
    "Barbados": ("Barbados", "bb"), "Bermuda": ("Bermudas", "bm"), "Belize": ("Belice", "bz"), "Nicaragua": ("Nicaragua", "ni"),
    "Cuba": ("Cuba", "cu"), "Fiji": ("Fiyi", "fj"), "Vanuatu": ("Vanuatu", "vu"), "Nepal": ("Nepal", "np"),
    "Sri Lanka": ("Sri Lanka", "lk"), "Yemen": ("Yemen", "ye"), "Somalia": ("Somalia", "so"), "Chad": ("Chad", "td"),
    "Niger": ("Níger", "ne"), "Madagascar": ("Madagascar", "mg"), "Namibia": ("Namibia", "na"), "Malawi": ("Malaui", "mw"),
    "Burundi": ("Burundi", "bi"), "Mozambique": ("Mozambique", "mz"), "Zimbabwe": ("Zimbabue", "zw"), "Zambia": ("Zambia", "zm"),
    "Uganda": ("Uganda", "ug"), "Togo": ("Togo", "tg"), "Gambia": ("Gambia", "gm"), "Guinea": ("Guinea", "gn"),
    "Liberia": ("Liberia", "lr"), "Mauritania": ("Mauritania", "mr"), "Senegal": ("Senegal", "sn"), "Ghana": ("Ghana", "gh"),
    "Nigeria": ("Nigeria", "ng"), "Angola": ("Angola", "ao"), "Burkina Faso": ("Burkina Faso", "bf"),
    "Armenia": ("Armenia", "am"), "Georgia": ("Georgia", "ge"), "Albania": ("Albania", "al"), "Montenegro": ("Montenegro", "me"),
    "Serbia": ("Serbia", "rs"), "Bulgaria": ("Bulgaria", "bg"), "Malta": ("Malta", "mt"), "Gibraltar": ("Gibraltar", "gi"),
    "Andorra": ("Andorra", "ad"), "Liechtenstein": ("Liechtenstein", "li"), "San Marino": ("San Marino", "sm"),
    "Israel": ("Israel", "il"), "Austria": ("Austria", "at"), "Portugal": ("Portugal", "pt"), "Argentina": ("Argentina", "ar"),
    "Uruguay": ("Uruguay", "uy"), "Paraguay": ("Paraguay", "py"), "Chile": ("Chile", "cl"), "Colombia": ("Colombia", "co"),
    "Ecuador": ("Ecuador", "ec"), "Costa Rica": ("Costa Rica", "cr"), "Honduras": ("Honduras", "hn"),
    "Guatemala": ("Guatemala", "gt"), "El Salvador": ("El Salvador", "sv"), "Australia": ("Australia", "au"),
    "India": ("India", "in"), "Indonesia": ("Indonesia", "id"), "Oman": ("Omán", "om"),
}


def nationality(en):
    """Nombre en inglés (ESPN) → (nombre español, código de bandera) o None."""
    if not en:
        return None
    if en in NAT_ES:
        return NAT_ES[en]
    try:
        c = pycountry.countries.lookup(en)
        return (ES.gettext(c.name).split(",")[0], c.alpha_2.lower())
    except LookupError:
        return None


# ───────────── Formatos reutilizables ─────────────
def rr(n=2, groups=None):
    return {"type": "rr", "rr": n, "groups": groups}


def split(groups, carry="full"):
    return {"type": "split", "carry": carry, "groups": [{"name": g[0], "from": g[1], "to": g[2], "rr": g[3]} for g in groups]}


def ko(name, seeds, bracket, legs, tie="pens", neutral_final=False, per="table", cross_final=None, round_names=None, home_by=None):
    """home_by="regular": en las eliminatorias que salen de grupos, juega en casa el mejor de la fase regular del torneo."""
    d = {"type": "ko", "name": name, "seeds": seeds, "bracket": bracket, "legs": legs, "tie": tie,
         "neutralFinal": neutral_final, "per": per}
    if cross_final:
        d["crossFinal"] = cross_final
    if round_names:
        d["roundNames"] = round_names
    if home_by:
        d["homeBy"] = home_by
    return d


def draw_split(name, group_names, heads, pots, rr=2):
    """Segunda fase en grupos sorteados entre los clasificados, sin arrastrar puntos: las cabezas (posiciones) son fijas y
    de cada bombo sale un equipo para cada grupo (cuadrangulares de la Liga FUTVE)."""
    return {"type": "split", "name": name, "carry": "none", "draw": {"heads": heads, "pots": pots},
            "groups": [{"name": n, "from": 0, "to": 0, "rr": rr} for n in group_names]}


B8 = [[["S1", "S8"], ["S4", "S5"], ["S2", "S7"], ["S3", "S6"]], [["W1.1", "W1.2"], ["W1.3", "W1.4"]], [["W2.1", "W2.2"]]]
B6 = [[["S3", "S6"], ["S4", "S5"]], [["S1", "W1.2"], ["S2", "W1.1"]], [["W2.1", "W2.2"]]]
B4 = [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]]
# Play-in de la Liga MX (7.º-10.º) + liguilla
BMX = [[["S7", "S10"], ["S8", "S9"]], [["S1", "W1.2"], ["S4", "S5"], ["S2", "W1.1"], ["S3", "S6"]],
       [["W2.1", "W2.2"], ["W2.3", "W2.4"]], [["W3.1", "W3.2"]]]
# MLS por conferencia: comodín 8-9, luego cuadro de 8
BMLS = [[["S8", "S9"]], [["S1", "W1.1"], ["S4", "S5"], ["S2", "S7"], ["S3", "S6"]], [["W2.1", "W2.2"], ["W2.3", "W2.4"]],
        [["W3.1", "W3.2"]]]
# Cuadro cruzado de 16 (Argentina): A1-B8, B1-A8...
BCROSS16 = [[["A1", "B8"], ["B4", "A5"], ["B2", "A7"], ["A3", "B6"], ["B1", "A8"], ["A4", "B5"], ["A2", "B7"], ["B3", "A6"]],
            [["W1.1", "W1.2"], ["W1.3", "W1.4"], ["W1.5", "W1.6"], ["W1.7", "W1.8"]],
            [["W2.1", "W2.2"], ["W2.3", "W2.4"]], [["W3.1", "W3.2"]]]


def apcl(stages_a, stages_c=None, names=("Apertura", "Clausura")):
    return [{"id": "A", "name": names[0], "stages": stages_a}, {"id": "C", "name": names[1], "stages": stages_c or stages_a}]


# Playoffs entre categorías. Entrants: lista de {"league", "pos"}; bracket como arriba (S1 = primer
# inscrito). El ganador juega la temporada siguiente en la categoría superior.
def po(entrants, bracket, legs, tie="pens", neutral_final=False):
    return {"entrants": [{"league": l, "pos": p} for l, p in entrants], "bracket": bracket, "legs": legs, "tie": tie,
            "neutralFinal": neutral_final}


# ───────────── Ligas ─────────────
# strength: (media del once del mejor club, del peor) solo para ligas sin valores de mercado
# wage: (factor salarial, sueldo mínimo anual) ; cap: aforo medio estimado
L = []


def league(id, slug, country, tier, name, short, **kw):
    d = {"id": id, "slug": slug, "country": country, "tier": tier, "name": name, "short": short}
    d.update(kw)
    L.append(d)


# Inglaterra
league("ENG1", "eng.1", "ENG", 1, "Premier League", "Premier", stages=[rr(2)], down={"direct": 3},
       fmag=True, wage=(1.7, 900_000), cap=40000, ticket=55)
league("ENG2", "eng.2", "ENG", 2, "EFL Championship", "Championship", stages=[rr(2)], strength=(74, 67),
       up={"direct": 2, "playoff": po([("ENG2", 3), ("ENG2", 4), ("ENG2", 5), ("ENG2", 6)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 1], neutral_final=True)},
       down={"direct": 3}, wage=(0.55, 150_000), cap=21000, ticket=32)
league("ENG3", "eng.3", "ENG", 3, "EFL League One", "League One", stages=[rr(2)], strength=(68, 62),
       up={"direct": 2, "playoff": po([("ENG3", 3), ("ENG3", 4), ("ENG3", 5), ("ENG3", 6)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 1], neutral_final=True)},
       down={"direct": 4}, wage=(0.35, 60_000), cap=10000, ticket=25)
league("ENG4", "eng.4", "ENG", 4, "EFL League Two", "League Two", stages=[rr(2)], strength=(63, 58),
       up={"direct": 3, "playoff": po([("ENG4", 4), ("ENG4", 5), ("ENG4", 6), ("ENG4", 7)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 1], neutral_final=True)},
       down={"direct": 2}, wage=(0.3, 40_000), cap=6500, ticket=22)
league("ENG5", "eng.5", "ENG", 5, "National League", "National League", stages=[rr(2)], strength=(59, 54),
       up={"direct": 1, "playoff": po([("ENG5", p) for p in range(2, 8)],
                                      [[["S3", "S6"], ["S4", "S5"]], [["S1", "W1.2"], ["S2", "W1.1"]], [["W2.1", "W2.2"]]],
                                      [1, 1, 1], neutral_final=True)},
       wage=(0.25, 25_000), cap=4000, ticket=18)
# Escocia
league("SCO1", "sco.1", "SCO", 1, "Scottish Premiership", "Premiership",
       stages=[rr(3), split([("Grupo por el título", 1, 6, 1), ("Grupo por la permanencia", 7, 12, 1)])],
       down={"direct": 1}, strength=(78, 61), big={"Celtic": 1.0, "Rangers": 0.95, "Heart": 0.45, "Aberdeen": 0.4, "Hibernian": 0.4},
       wage=(0.5, 70_000), cap=12000, ticket=28)
league("SCO2", "sco.2", "SCO", 2, "Scottish Championship", "Championship (ESC)", stages=[rr(4)], strength=(62, 57),
       up={"direct": 1, "playoff": po([("SCO1", 11), ("SCO2", 2), ("SCO2", 3), ("SCO2", 4)],
                                      [[["S3", "S4"]], [["S2", "W1.1"]], [["S1", "W2.1"]]], [2, 2, 2])},
       down={"direct": 1}, wage=(0.3, 30_000), cap=4500, ticket=18)
league("SCO3", "sco.3", "SCO", 3, "Scottish League One", "League One (ESC)", stages=[rr(4)], strength=(57, 53),
       up={"direct": 1, "playoff": po([("SCO2", 9), ("SCO3", 2), ("SCO3", 3), ("SCO3", 4)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 2])},
       down={"direct": 1}, wage=(0.25, 20_000), cap=2500, ticket=15)
league("SCO4", "sco.4", "SCO", 4, "Scottish League Two", "League Two (ESC)", stages=[rr(4)], strength=(54, 50),
       up={"direct": 1, "playoff": po([("SCO3", 9), ("SCO4", 2), ("SCO4", 3), ("SCO4", 4)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 2])},
       wage=(0.2, 15_000), cap=1500, ticket=12)
# Cymru Premier 2026/27 (FAW): 16 clubes, ida y vuelta (30 jornadas) y después tres grupos a una vuelta: 1.º-6.º por el
# título (jornada 35), 7.º-10.º por la última plaza del play-off europeo (jornada 33) y 11.º-16.º por la permanencia
league("WAL1", "wal.1", "WAL", 1, "Cymru Premier", "Cymru Premier",
       stages=[rr(2), split([("Grupo por el título", 1, 6, 1), ("Grupo europeo", 7, 10, 1), ("Grupo por la permanencia", 11, 16, 1)])],
       strength=(55, 48), big={"New Saints": 1.0}, wage=(0.15, 10_000), cap=1500, ticket=10)
# España
league("ESP1", "esp.1", "ESP", 1, "LaLiga EA Sports", "LaLiga", stages=[rr(2)], down={"direct": 3}, fmag=True, existing=True,
       wage=(1.0, 300_000), cap=30000, ticket=45)
league("ESP2", "esp.2", "ESP", 2, "LaLiga Hypermotion", "LaLiga 2", stages=[rr(2)], strength=(72, 66),
       up={"direct": 2, "playoff": po([("ESP2", 3), ("ESP2", 4), ("ESP2", 5), ("ESP2", 6)],
                                      [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]], [2, 2])},
       wage=(0.35, 100_000), cap=12000, ticket=25)
# Alemania
league("GER1", "ger.1", "GER", 1, "Bundesliga", "Bundesliga", stages=[rr(2)],
       down={"direct": 2, "playoff": True}, fmag=True, wage=(1.1, 400_000), cap=45000, ticket=40)
league("GER2", "ger.2", "GER", 2, "2. Bundesliga", "2. Bundesliga", stages=[rr(2)], strength=(72, 66),
       up={"direct": 2, "playoff": po([("GER1", 16), ("GER2", 3)], [[["S1", "S2"]]], [2])},
       wage=(0.4, 120_000), cap=25000, ticket=28)
# Italia
league("ITA1", "ita.1", "ITA", 1, "Serie A", "Serie A", stages=[rr(2)], down={"direct": 3}, fmag=True,
       wage=(1.0, 300_000), cap=30000, ticket=35)
league("ITA2", "ita.2", "ITA", 2, "Serie B", "Serie B", stages=[rr(2)], strength=(71, 65),
       up={"direct": 2, "playoff": po([("ITA2", p) for p in range(3, 9)],
                                      [[["S3", "S6"], ["S4", "S5"]], [["S2", "W1.1"], ["S1", "W1.2"]], [["W2.1", "W2.2"]]],
                                      [1, 2, 2], tie="seed")},
       wage=(0.3, 80_000), cap=10000, ticket=20)
# Francia
league("FRA1", "fra.1", "FRA", 1, "Ligue 1", "Ligue 1", stages=[rr(2)], down={"direct": 2, "playoff": True}, fmag=True,
       wage=(0.9, 250_000), cap=28000, ticket=30)
league("FRA2", "fra.2", "FRA", 2, "Ligue 2", "Ligue 2", stages=[rr(2)], strength=(70, 64),
       up={"direct": 2, "playoff": po([("FRA1", 16), ("FRA2", 3), ("FRA2", 4), ("FRA2", 5)],
                                      [[["S3", "S4"]], [["S2", "W1.1"]], [["S1", "W2.1"]]], [1, 1, 2])},
       wage=(0.3, 80_000), cap=9000, ticket=18)
# Resto de Europa
league("POR1", "por.1", "POR", 1, "Liga Portugal Betclic", "Liga Portugal", stages=[rr(2)], fmag=True,
       wage=(0.55, 60_000), cap=12000, ticket=20)
league("NED1", "ned.1", "NED", 1, "Eredivisie", "Eredivisie", stages=[rr(2)], down={"direct": 2, "playoff": True}, fmag=True,
       wage=(0.55, 80_000), cap=18000, ticket=25)
league("NED2", "ned.2", "NED", 2, "Keuken Kampioen Divisie", "Eerste Divisie", stages=[rr(2)], strength=(65, 58),
       up={"direct": 2, "playoff": po([("NED1", 16), ("NED2", 3), ("NED2", 4), ("NED2", 5)],
                                      [[["S3", "S4"]], [["S2", "W1.1"]], [["S1", "W2.1"]]], [2, 2, 2])},
       wage=(0.2, 30_000), cap=6000, ticket=15)
league("BEL1", "bel.1", "BEL", 1, "Jupiler Pro League", "Pro League",
       stages=[rr(2), split([("Play-off por el título", 1, 6, 2), ("Play-off europeo", 7, 12, 2), ("Play-off de descenso", 13, 18, 2)], carry="half")],
       strength=(78, 66), big={"Brugge": 1.0, "Anderlecht": 0.85, "Union": 0.85, "Genk": 0.75, "Gent": 0.7, "Antwerp": 0.65, "Standard": 0.55},
       wage=(0.5, 70_000), cap=15000, ticket=25)
league("TUR1", "tur.1", "TUR", 1, "Trendyol Süper Lig", "Süper Lig", stages=[rr(2)], fmag=True,
       wage=(0.9, 150_000), cap=20000, ticket=20)
league("AUT1", "aut.1", "AUT", 1, "Admiral Bundesliga", "Bundesliga (AUT)",
       stages=[rr(2), split([("Grupo por el título", 1, 6, 2), ("Grupo de clasificación", 7, 12, 2)], carry="half")],
       strength=(75, 63), big={"Salzburg": 1.0, "Sturm": 0.8, "LASK": 0.6, "Rapid": 0.6, "Austria": 0.5},
       wage=(0.4, 50_000), cap=9000, ticket=22)
league("SUI1", "sui.1", "SUI", 1, "Super League", "Super League",
       stages=[rr(3), split([("Grupo por el título", 1, 6, 1), ("Grupo por la permanencia", 7, 12, 1)])],
       strength=(74, 63), big={"Young Boys": 1.0, "Basel": 0.9, "Lugano": 0.6, "Servette": 0.55, "Thun": 0.45},
       wage=(0.5, 60_000), cap=11000, ticket=28)
league("DEN1", "den.1", "DEN", 1, "Superliga", "Superliga",
       stages=[rr(2), split([("Grupo por el título", 1, 6, 2), ("Grupo por la permanencia", 7, 12, 2)])],
       strength=(75, 63), big={"København": 1.0, "Copenhagen": 1.0, "Midtjylland": 0.95, "Brøndby": 0.7, "Nordsjælland": 0.6, "AGF": 0.6},
       wage=(0.4, 50_000), cap=10000, ticket=22)
league("GRE1", "gre.1", "GRE", 1, "Super League", "Super League (GRE)",
       stages=[rr(2), split([("Play-off por el título", 1, 4, 2), ("Play-off europeo", 5, 8, 2), ("Play-off de descenso", 9, 14, 1)])],
       strength=(78, 63), big={"Olympiacos": 1.0, "PAOK": 0.9, "Panathinaikos": 0.85, "AEK": 0.85},
       wage=(0.45, 50_000), cap=15000, ticket=20)
league("NOR1", "nor.1", "NOR", 1, "Eliteserien", "Eliteserien", stages=[rr(2)], strength=(72, 61),
       big={"Bodø": 1.0, "Bodo": 1.0, "Molde": 0.65, "Viking": 0.6, "Brann": 0.6, "Rosenborg": 0.55},
       wage=(0.35, 40_000), cap=8000, ticket=20)
league("SWE1", "swe.1", "SWE", 1, "Allsvenskan", "Allsvenskan", stages=[rr(2)], strength=(70, 60),
       big={"Malmö": 1.0, "Malmo": 1.0, "Hammarby": 0.65, "AIK": 0.6, "Djurgården": 0.6, "Mjällby": 0.5},
       wage=(0.3, 35_000), cap=9000, ticket=18)
league("CYP1", "cyp.1", "CYP", 1, "Cyprus League", "Liga de Chipre",
       stages=[rr(2), split([("Grupo por el título", 1, 6, 2), ("Grupo por la permanencia", 7, 14, 1)])],
       strength=(71, 58), big={"Pafos": 1.0, "APOEL": 0.75, "Omonia": 0.8, "AEK Larnaca": 0.7, "Aris": 0.55, "Apollon": 0.55},
       wage=(0.3, 30_000), cap=5000, ticket=15)
league("ROU1", "rou.1", "ROU", 1, "Superliga", "Superliga (ROU)",
       stages=[rr(2), split([("Play-off por el título", 1, 6, 2), ("Play-out", 7, 16, 1)], carry="half")],
       strength=(69, 60), big={"FCSB": 1.0, "CFR": 0.8, "Craiova": 0.75, "Rapid": 0.6, "Universitatea Cluj": 0.6},
       wage=(0.25, 30_000), cap=9000, ticket=12)
# Norteamérica
league("USA1", "usa.1", "USA", 1, "Major League Soccer", "MLS", stages=[rr(2, "conf"),
       ko("Playoffs de la MLS", 9, BMLS, [1, 1, 1, 1], per="group", cross_final={"legs": 1})],
       strength=(74, 65), big={"Inter Miami": 1.0, "LAFC": 0.8, "Los Angeles FC": 0.8, "Columbus": 0.65, "Cincinnati": 0.65,
                               "Seattle": 0.6, "LA Galaxy": 0.6, "Philadelphia": 0.6},
       wage=(0.6, 120_000), cap=21000, ticket=40)
league("USA2", "usa.usl.1", "USA", 2, "USL Championship", "USL Championship", stages=[rr(2, "conf"),
       ko("Playoffs de la USL", 8, B8, [1, 1, 1], per="group", cross_final={"legs": 1})],
       strength=(63, 57), wage=(0.2, 40_000), cap=6000, ticket=22)
league("USA3", "usa.usl.l1", "USA", 3, "USL League One", "USL League One", stages=[rr(2),
       ko("Playoffs", 8, B8, [1, 1, 1])], strength=(58, 53), wage=(0.15, 25_000), cap=3500, ticket=18)
league("MEX1", "mex.1", "MEX", 1, "Liga MX", "Liga MX",
       phases=apcl([rr(1), ko("Liguilla", 10, BMX, [1, 2, 2, 2], tie="seed")]),
       strength=(75, 66), big={"América": 1.0, "Monterrey": 0.9, "Tigres": 0.9, "Cruz Azul": 0.85, "Toluca": 0.85,
                               "Guadalajara": 0.7, "Pumas": 0.6, "Pachuca": 0.65},
       wage=(0.6, 100_000), cap=35000, ticket=20)
league("MEX2", "mex.2", "MEX", 2, "Liga de Expansión MX", "Expansión MX",
       phases=apcl([rr(1), ko("Liguilla", 8, B8, [2, 2, 2], tie="seed")]),
       strength=(63, 57), wage=(0.2, 25_000), cap=8000, ticket=10)
league("CRC1", "crc.1", "CRC", 1, "Liga Promérica", "Liga de Costa Rica",
       phases=apcl([rr(2), ko("Fase final", 4, B4, [2, 2])]),
       strength=(64, 55), big={"Saprissa": 1.0, "Alajuelense": 1.0, "Herediano": 0.85, "Cartaginés": 0.6},
       wage=(0.15, 15_000), cap=8000, ticket=10)
league("GUA1", "gua.1", "GUA", 1, "Liga Nacional", "Liga de Guatemala",
       phases=apcl([rr(2), ko("Fase final", 8, B8, [2, 2, 2])]),
       strength=(59, 52), big={"Comunicaciones": 1.0, "Municipal": 1.0, "Xelajú": 0.7, "Antigua": 0.7},
       wage=(0.1, 10_000), cap=7000, ticket=8)
league("HON1", "hon.1", "HON", 1, "Liga Nacional", "Liga de Honduras",
       phases=apcl([rr(2), ko("Fase final", 4, B4, [2, 2])]),
       strength=(60, 53), big={"Olimpia": 1.0, "Motagua": 0.95, "Real España": 0.85},
       wage=(0.1, 10_000), cap=8000, ticket=8)
league("SLV1", "slv.1", "SLV", 1, "Primera División", "Liga de El Salvador",
       phases=apcl([rr(2), ko("Fase final", 8, B8, [2, 2, 2])]),
       strength=(57, 50), big={"Alianza": 1.0, "Águila": 0.85, "FAS": 0.8},
       wage=(0.08, 8_000), cap=6000, ticket=6)
# Sudamérica
league("BRA1", "bra.1", "BRA", 1, "Brasileirão Série A", "Brasileirão", stages=[rr(2)], down={"direct": 4},
       strength=(79, 69), big={"Flamengo": 1.0, "Palmeiras": 1.0, "Botafogo": 0.8, "Cruzeiro": 0.8, "Fluminense": 0.75,
                               "Atlético-MG": 0.75, "São Paulo": 0.7, "Corinthians": 0.7, "Internacional": 0.7, "Grêmio": 0.65,
                               "Bahia": 0.65, "Mirassol": 0.5},
       wage=(0.5, 80_000), cap=30000, ticket=15)
league("BRA2", "bra.2", "BRA", 2, "Brasileirão Série B", "Série B", stages=[rr(2)], up={"direct": 4},
       strength=(69, 63), wage=(0.2, 30_000), cap=12000, ticket=8)
league("ARG1", "arg.1", "ARG", 1, "Liga Profesional", "Liga Profesional",
       phases=apcl([rr(1, "zones"), ko("Fase final", 8, BCROSS16, [1, 1, 1, 1], per="cross", neutral_final=True)]),
       ranking="annual", down={"direct": 2},
       strength=(76, 66), big={"River": 1.0, "Boca": 1.0, "Racing": 0.85, "Estudiantes": 0.8, "Vélez": 0.75, "Talleres": 0.7,
                               "Independiente": 0.7, "Rosario Central": 0.7, "Lanús": 0.7, "San Lorenzo": 0.6, "Argentinos": 0.65},
       wage=(0.3, 40_000), cap=30000, ticket=12)
league("ARG2", "arg.2", "ARG", 2, "Primera Nacional", "Primera Nacional", stages=[rr(2, "zones")],
       up={"direct": 2, "zoneWinners": True}, strength=(65, 58), wage=(0.12, 12_000), cap=10000, ticket=6)
league("COL1", "col.1", "COL", 1, "Liga BetPlay", "Liga BetPlay",
       phases=apcl([rr(1), ko("Fase final", 8, B8, [2, 2, 2])], names=("Apertura", "Finalización")), ranking="annual",
       strength=(69, 61), big={"Nacional": 1.0, "Millonarios": 0.85, "América": 0.8, "Junior": 0.8, "Santa Fe": 0.75,
                               "Medellín": 0.75, "Tolima": 0.7},
       wage=(0.15, 15_000), cap=20000, ticket=8)
league("CHI1", "chi.1", "CHI", 1, "Liga de Primera", "Liga de Chile", stages=[rr(2)],
       strength=(68, 60), big={"Colo-Colo": 1.0, "Universidad de Chile": 0.9, "Universidad Católica": 0.85, "Coquimbo": 0.6},
       wage=(0.2, 20_000), cap=15000, ticket=10)
league("PER1", "per.1", "PER", 1, "Liga 1", "Liga 1 (PER)", phases=apcl([rr(1)]), ranking="annual",
       final={"legs": 2}, strength=(66, 58), big={"Universitario": 1.0, "Alianza Lima": 0.95, "Sporting Cristal": 0.9, "Melgar": 0.6},
       wage=(0.12, 12_000), cap=15000, ticket=8)
league("URU1", "uru.1", "URU", 1, "Liga AUF Uruguaya", "Liga uruguaya", phases=apcl([rr(1)]), ranking="annual",
       final={"legs": 2}, strength=(67, 59), big={"Peñarol": 1.0, "Nacional": 1.0, "Liverpool": 0.6, "Defensor": 0.6},
       wage=(0.12, 12_000), cap=10000, ticket=8)
league("ECU1", "ecu.1", "ECU", 1, "LigaPro", "LigaPro",
       stages=[rr(2), split([("Hexagonal por el título", 1, 6, 2), ("Grupo por la permanencia", 7, 16, 1)])],
       strength=(70, 60), big={"Independiente del Valle": 1.0, "LDU": 0.95, "Liga de Quito": 0.95, "Barcelona": 0.85, "Emelec": 0.65},
       wage=(0.15, 15_000), cap=15000, ticket=8)
league("PAR1", "par.1", "PAR", 1, "Primera División", "Liga paraguaya", phases=apcl([rr(2)]), ranking="annual",
       strength=(67, 60), big={"Olimpia": 1.0, "Cerro Porteño": 1.0, "Libertad": 0.95, "Guaraní": 0.7},
       wage=(0.12, 12_000), cap=10000, ticket=8)
league("BOL1", "bol.1", "BOL", 1, "División Profesional", "Liga boliviana", stages=[rr(2)],
       strength=(64, 56), big={"Bolívar": 1.0, "Always Ready": 0.85, "The Strongest": 0.85},
       wage=(0.1, 10_000), cap=10000, ticket=6)
# Liga FUTVE 2026 (normas de la temporada): Apertura y Clausura a una vuelta (14 clubes, 13 fechas); los 8 primeros juegan
# dos cuadrangulares de ida y vuelta (1.º y 2.º, cabezas; el resto, sorteados por parejas de puestos) y sus ganadores, la
# final del torneo a partido único en casa del mejor de la fase regular. Los dos campeones juegan la Final Absoluta (partido
# único). Libertadores: campeón, subcampeón y dos mejores de la tabla acumulada; Sudamericana: finalistas derrotados de
# cada torneo y los dos siguientes de la acumulada; desciende el último de la acumulada.
# Desde 2027 (aprobado el 17-11-2026): cuartos (1-8, 2-7, 3-6, 4-5), semifinales y final a ida y vuelta, cerrando en casa
# del mejor clasificado, y Final Absoluta a ida y vuelta (vuelta en casa del mejor de la acumulada).
_ven_cuad = [rr(1), draw_split("Cuadrangulares", ["Cuadrangular A", "Cuadrangular B"], [1, 2], [[3, 4], [5, 6], [7, 8]]),
             ko("Final", 2, [[["A1", "B1"]]], [1], per="cross", home_by="regular")]
league("VEN1", "ven.1", "VEN", 1, "Liga FUTVE", "Liga venezolana", phases=apcl(_ven_cuad), ranking="annual", final={"legs": 1},
       sudRunnersUp=True,
       formats=[{"from": 2027, "phases": apcl([rr(1), ko("Fase final", 8, B8, [2, 2, 2])]), "final": {"legs": 2}}],
       strength=(63, 56), big={"Caracas": 0.9, "Táchira": 0.9, "Carabobo": 0.85, "Universidad Central": 0.8, "UCV": 0.8},
       wage=(0.08, 8_000), cap=8000, ticket=5)
# Asia
league("JPN1", "jpn.1", "JPN", 1, "J1 League", "J1 League", stages=[rr(2)], strength=(72, 65),
       big={"Kashima": 0.9, "Vissel": 0.9, "Kashiwa": 0.8, "Sanfrecce": 0.85, "Urawa": 0.8, "Kawasaki": 0.75, "Gamba": 0.7},
       wage=(0.4, 50_000), cap=20000, ticket=25)
league("KSA1", "ksa.1", "KSA", 1, "Saudi Pro League", "Saudi Pro League", stages=[rr(2)], strength=(80, 63),
       big={"Al Hilal": 1.0, "Al Nassr": 0.95, "Al Ittihad": 0.9, "Al Ahli": 0.9, "Al Qadsiah": 0.75, "Al Taawoun": 0.55,
            "Al Ettifaq": 0.55, "Al Shabab": 0.55},
       wage=(2.2, 400_000), cap=18000, ticket=10)
league("AUS1", "aus.1", "AUS", 1, "A-League Men", "A-League", stages=[rr(2), ko("Series final", 6, B6, [1, 2, 1])],
       strength=(65, 58), wage=(0.25, 60_000), cap=10000, ticket=25)
league("CHN1", "chn.1", "CHN", 1, "Chinese Super League", "Superliga china", stages=[rr(2)], strength=(68, 59),
       big={"Shanghai Port": 1.0, "Shanghai Shenhua": 0.9, "Chengdu": 0.85, "Beijing": 0.8, "Shandong": 0.75},
       wage=(0.6, 60_000), cap=25000, ticket=10)
league("IND1", "ind.1", "IND", 1, "Indian Super League", "ISL", stages=[rr(2), ko("Playoffs", 6, B6, [1, 2, 1], neutral_final=True)],
       down={"direct": 1}, strength=(61, 55), big={"Mohun Bagan": 1.0, "Bengaluru": 0.8, "Goa": 0.8, "Mumbai": 0.7},
       wage=(0.25, 25_000), cap=15000, ticket=4)
league("IND2", "ind.2", "IND", 2, "I-League", "I-League", stages=[rr(2)], up={"direct": 1}, strength=(55, 49),
       wage=(0.1, 8_000), cap=5000, ticket=2)
# África
league("RSA1", "rsa.1", "RSA", 1, "Betway Premiership", "Premiership (RSA)", stages=[rr(2)], strength=(67, 57),
       big={"Mamelodi Sundowns": 1.0, "Orlando Pirates": 0.85, "Kaizer Chiefs": 0.65, "Stellenbosch": 0.6},
       wage=(0.2, 20_000), cap=12000, ticket=5)

# Relegation playoffs que el «down» de la categoría superior delega en el «up.playoff» de la inferior
# (GER1 16.º, FRA1 16.º, NED1 16.º, SCO1 11.º…) se resuelven en el motor a partir de las entrants.

# Fuerza de clubes invitados por confederación/país (media del once del mejor y del peor)
GUEST_STRENGTH = {
    "UKR": (73, 64), "CZE": (73, 64), "CRO": (73, 63), "SRB": (73, 62), "POL": (71, 64), "HUN": (70, 61),
    "ISR": (69, 61), "SVK": (68, 60), "SVN": (67, 59), "BUL": (68, 59), "AZE": (68, 58), "KAZ": (66, 58),
    "ARM": (64, 56), "ALB": (62, 55), "GEO": (63, 56), "FIN": (63, 56), "LVA": (61, 54), "LTU": (60, 54),
    "EST": (59, 53), "LUX": (57, 51), "MNE": (60, 54), "MLT": (58, 52), "FRO": (57, 51), "MDA": (63, 54),
    "AND": (54, 48), "GIB": (54, 48), "KOS": (61, 54), "SMR": (50, 45), "MKD": (60, 53), "ISL": (61, 54),
    "BIH": (64, 56), "BLR": (64, 56), "LIE": (58, 50), "NIR": (59, 53), "IRL": (62, 56), "ROU": (66, 60),
    "POR": (66, 62), "ENG": (60, 55), "VEN": (60, 56),
    "KOR": (71, 66), "QAT": (73, 64), "UAE": (73, 64), "IRN": (68, 63), "IRQ": (64, 60), "UZB": (66, 61),
    "THA": (65, 59), "VIE": (62, 58), "MAS": (66, 60), "OMA": (60, 56),
    "EGY": (70, 62), "MAR": (69, 62), "TUN": (68, 61), "ALG": (67, 60), "NGA": (59, 54), "GHA": (59, 54),
    "TAN": (63, 56), "ANG": (61, 55), "RWA": (58, 53), "MLI": (58, 53), "BOT": (55, 50), "TOG": (55, 50),
    "CIV": (61, 55), "BDI": (54, 49), "LBY": (60, 55), "MTN": (55, 50), "KEN": (57, 52), "GUI": (57, 52),
    "ZAM": (59, 53), "CGO": (57, 52), "COD": (63, 56), "MOZ": (55, 50), "UGA": (57, 52), "GAB": (55, 50),
    "COM": (52, 47), "BFA": (56, 51), "SEN": (58, 53), "LBR": (53, 48), "CMR": (58, 53),
}
GUEST_COUNTRY_FIX = {
    "Gornik Zabrze": "Poland", "Györi ETO FC": "Hungary", "Shamrock Rovers": "Republic of Ireland",
    "Maccabi Tel-Aviv": "Israel", "Bohemians": "Republic of Ireland", "Dukagjini": "Kosovo", "LNZ Cherkasy": "Ukraine",
    "Paksi SE": "Hungary", "Panevezys": "Lithuania", "Stjarnan": "Iceland", "Yelimay": "Kazakhstan",
    "Zeleznicar Pancevo": "Serbia", "CR Belouizdad": "Algeria", "Lincoln Red Imps": "Gibraltar",
    "Shakhtar Donetsk": "Ukraine", "Dynamo Kyiv": "Ukraine", "Polissya Zhitomir": "Ukraine", "Hapoel Be'er": "Israel",
    "Beitar Jerusalem": "Israel", "Hapoel Tel Aviv": "Israel",
    # ESPN los da como de otro país y quedaban duplicados (invitado + club de su liga, con el mismo escudo)
    "BATE Borisov": "Belarus", "Dinamo Minsk": "Belarus", "Esteghlal FC": "Iran",
}
GUEST_BIG = {"Shakhtar": 1.0, "Dynamo Kyiv": 0.95, "Slavia": 1.0, "Sparta": 0.95, "Plzen": 0.8, "Dinamo Zagreb": 1.0,
             "Hajduk": 0.8, "Rijeka": 0.7, "Red Star": 1.0, "Partizan": 0.8, "Ferencvaros": 1.0, "Lech": 0.9, "Raków": 0.85,
             "Jagiellonia": 0.8, "Legia": 0.85, "Maccabi Tel-Aviv": 1.0, "Hapoel Be'er": 0.85, "Slovan": 1.0, "Ludogorets": 1.0,
             "Qarabag": 1.0, "Sabah": 0.75, "Kairat": 0.9, "Astana": 0.85, "Celje": 0.9, "Olimpija": 0.85, "Al Hilal": 1.0,
             "Al Sadd": 1.0, "Al Ain": 0.95, "Shabab Al Ahli": 0.95, "Al Wasl": 0.75, "Al-Gharafa": 0.8, "Al Duhail": 0.85,
             "Esteghlal": 0.9, "Persepolis": 0.95, "Tractor": 0.8, "Pakhtakor": 0.9, "Ulsan": 0.95, "Jeonbuk": 1.0,
             "Pohang": 0.8, "Buriram": 1.0, "Johor": 1.0, "Al Ahly": 1.0, "Pyramids": 0.95, "Zamalek": 0.85,
             "Esperance": 1.0, "Wydad": 0.9, "Raja": 0.85, "Berkane": 0.85, "MC Alger": 0.8, "Mazembe": 0.85,
             "Simba": 0.8, "Young Africans": 0.8, "Petro de Luanda": 0.75, "Sundowns": 1.0}

# Jugadores destacados cuyo valor de mercado no refleja su nivel actual
OVR_OVERRIDE_WORLD = {
    "Erling Haaland": 91, "Mohamed Salah": 87, "Harry Kane": 89, "Kevin De Bruyne": 84, "Luka Modric": 82,
    "Virgil van Dijk": 86, "Alisson Becker": 87, "Bukayo Saka": 87, "Martin Ødegaard": 86,
    "Declan Rice": 87, "William Saliba": 87, "Cole Palmer": 86, "Phil Foden": 85, "Florian Wirtz": 87,
    "Jamal Musiala": 88, "Joshua Kimmich": 87, "Michael Olise": 87, "Ousmane Dembélé": 89, "Vitinha": 88,
    "Achraf Hakimi": 87, "Khvicha Kvaratskhelia": 87, "Gianluigi Donnarumma": 87, "Lautaro Martínez": 87,
    "Nicolò Barella": 86, "Alessandro Bastoni": 86, "Hakan Calhanoglu": 84, "Mike Maignan": 86, "Rafael Leão": 85,
    "Scott McTominay": 84, "Victor Osimhen": 85, "Alexander Isak": 87, "Bruno Fernandes": 86, "Son Heung-min": 82,
    "Cristiano Ronaldo": 82, "Karim Benzema": 81, "N'Golo Kanté": 80, "Riyad Mahrez": 80,
    "Sadio Mané": 80, "Aleksandar Mitrovic": 79, "Lionel Messi": 84, "Luis Suárez": 74, "Sergio Busquets": 76,
    "Jordi Alba": 75, "Thomas Müller": 76, "Antoine Griezmann": 82, "Ángel Di María": 76, "Edinson Cavani": 72,
    "Arturo Vidal": 70, "Memphis Depay": 78, "Marco Reus": 73, "Olivier Giroud": 74, "Hugo Lloris": 74,
    "Pierre-Emerick Aubameyang": 76, "Paulo Dybala": 81, "Romelu Lukaku": 81, "Kingsley Coman": 80,
    "Ivan Toney": 80, "Marcelo Brozovic": 78, "Fabinho": 78, "Roberto Firmino": 76, "Yannick Carrasco": 77,
    "Moussa Diaby": 79, "Jhon Durán": 79, "Theo Hernández": 82, "João Félix": 80,
    "Rúben Dias": 87, "Josko Gvardiol": 86, "Leroy Sané": 82, "Serge Gnabry": 80, "Manuel Neuer": 84,
    "Jonathan David": 82, "Dusan Vlahovic": 82, "Federico Chiesa": 79, "Ciro Immobile": 76, "Edin Dzeko": 75,
    "Dries Mertens": 72, "Mauro Icardi": 76, "Allan Saint-Maximin": 77,
}


# ───────────── Ligas que vienen de FotMob (las que ESPN no cubre) ─────────────
# nuestro id → id de liga en FotMob (api/data/leagues?id=…)
FOTMOB_LEAGUES = {
    # Categorías inferiores de países ya incluidos
    'ENG6': 8944, 'ESP3': 8968, 'ESP4': 9138, 'FRA3': 8970, 'GER3': 208, 'ITA3': 147,
    'POR2': 185, 'POR3': 9112, 'BEL2': 264, 'TUR2': 165, 'AUT2': 119, 'SUI2': 163, 'DEN2': 85,
    'GRE2': 8815, 'SWE2': 168, 'NOR2': 203, 'ROU2': 9113,
    # Europa: países nuevos
    'POL1': 196, 'POL2': 197, 'CZE1': 122, 'CZE2': 253, 'CRO1': 252, 'SRB1': 182, 'UKR1': 441,
    'HUN1': 212, 'HUN2': 9117, 'BUL1': 270, 'BUL2': 9096, 'ISR1': 127, 'ISR2': 128, 'KAZ1': 225,
    'ALB1': 260, 'ARM1': 118, 'AZE1': 262, 'BLR1': 263, 'BIH1': 267, 'EST1': 248, 'FIN1': 51,
    'GEO1': 439, 'ISL1': 215, 'LVA1': 226, 'LTU1': 228, 'MDA1': 231, 'MKD1': 249, 'IRL1': 126,
    'SVK1': 176, 'SVN1': 173,
    # Norte y Centroamérica
    'CAN1': 9986, 'PAN1': 9039,
    # Sudamérica
    'BRA3': 8971, 'BRA4': 9464, 'ARG3': 9213, 'CHI2': 9126, 'COL2': 9125, 'URU2': 9122,
    # África
    'EGY1': 519, 'MAR1': 530, 'ALG1': 516, 'GHA1': 522, 'NGA1': 533, 'TAN1': 9066, 'TUN1': 544,
    # Asia
    'KOR1': 9080, 'KOR2': 9116, 'JPN2': 8974, 'CHN2': 9137, 'KSA2': 10721, 'IRN1': 523, 'IRN2': 9372,
    'IRQ1': 524, 'MAS1': 8985, 'QAT1': 535, 'THA1': 8984, 'UAE1': 538, 'UZB1': 540, 'VIE1': 9088, 'IDN1': 8983,
    # Oceanía
    'NZL1': 8870,
    # Segundas divisiones de países que solo tenían una (las demás vienen de 365scores/Flashscore: fetch_second.py)
    'CYP2': 9100, 'FIN2': 251, 'IRL2': 218, 'ISL2': 216, 'QAT2': 11030, 'SVK2': 8973, 'THA2': 9498, 'AUS2': 8938,
    # Quinta/séptima categoría de las grandes ligas (Regionalliga y Step 3 inglés)
    'GER4': 512, 'ENG7': 8947,
}

# ───────────── Ligas de ESPN ↔ FotMob ─────────────
# Equivalente en FotMob de cada liga que viene de ESPN. Sirve para dos cosas:
#  · escudos: ESPN no tiene logo de muchos clubes (casi todos los rumanos, galeses, chipriotas…) → fetch_crest_fix.py
#    busca ese club en la tabla de FotMob y usa su escudo;
#  · composición: en algunas ligas ESPN mantiene la lista de equipos de la temporada pasada (SYNC_LEAGUES).
ESPN_FOTMOB = {
    'ENG1': 47, 'ENG2': 48, 'ENG3': 108, 'ENG4': 109, 'ENG5': 117, 'SCO1': 64, 'SCO2': 123, 'SCO3': 124, 'SCO4': 125, 'WAL1': 116,
    'ESP2': 140, 'GER1': 54, 'GER2': 146, 'ITA1': 55, 'ITA2': 86, 'FRA1': 53, 'FRA2': 110, 'POR1': 61, 'NED1': 57, 'NED2': 111,
    'BEL1': 40, 'TUR1': 71, 'AUT1': 38, 'SUI1': 69, 'DEN1': 46, 'GRE1': 135, 'NOR1': 59, 'SWE1': 67, 'CYP1': 136, 'ROU1': 189,
    'USA1': 130, 'USA2': 8972, 'USA3': 9296, 'MEX1': 230, 'MEX2': 8976, 'CRC1': 121, 'GUA1': 336, 'HON1': 337, 'SLV1': 335,
    'BRA1': 268, 'BRA2': 8814, 'ARG1': 112, 'ARG2': 8965, 'COL1': 274, 'CHI1': 273, 'PER1': 131, 'URU1': 161, 'ECU1': 246,
    'PAR1': 199, 'BOL1': 144, 'VEN1': 339, 'JPN1': 223, 'KSA1': 536, 'AUS1': 113, 'CHN1': 120, 'IND1': 9478, 'IND2': 8982, 'RSA1': 537,
}
# Ligas de ESPN cuya lista de equipos está desfasada (descendidos que siguen y ascendidos que faltan, a veces el mismo club
# también en la categoría inferior que viene de FotMob). Su composición 2026/27 se toma de la tabla de FotMob: los equipos
# de ESPN que siguen conservan id y plantilla; los que faltan se construyen con los datos de FotMob (fetch_fotmob.py).
SYNC_LEAGUES = ('ROU1', 'SUI1', 'CYP1', 'SCO2', 'SCO3', 'SCO4', 'WAL1', 'VEN1')
# Invitados (sin liga) que en realidad juegan una de esas ligas: Vaduz (Liechtenstein) en la Super League suiza
SYNC_GUEST_COUNTRIES = {'SUI1': ('LIE',)}
# Nombres ESPN → FotMob que el emparejamiento automático no resuelve
# Ligas sincronizadas cuyas plantillas de ESPN también están desfasadas (Gales: listas de 2024). Los clubes que siguen
# conservan su id (escudo, partidas), pero la plantilla se rehace como la de los nuevos: FotMob, alineaciones o Wikipedia
SYNC_FRESH = ('WAL1',)
# estadio, ciudad y aforo de clubes sincronizados que FotMob no trae (id de equipo FotMob; fichas de en.wikipedia)
SYNC_VENUE_FIX = {
    560953: ("Cyncoed Stadium", "Cardiff", 1620), 2200: ("Hollingsworth Group Stadium", "Broughton", 1600),
    949644: ("The Rec", "Ammanford", None), 525403: ("Bartons North Wales Stadium", "Holywell", 2000),
    316361: ("The M&P 3G Stadium", "Clydach Vale", 1000), 1265280: ("Ynys Park", "Port Talbot", 1500),
}
SYNC_ALIAS = {'CSU Craiova': 'Universitatea Craiova', 'Cardiff MU': 'Cardiff Met FC', 'UCV FC': 'Universidad Central'}


# ───────────── Formatos de las ligas FotMob ─────────────
# Grupos con miembros de los datos: {"type": "rr", "rr": n, "groups": "data"} (build_world rellena nombres y tamaños)
def grr(n=2):
    return {"type": "rr", "rr": n, "groups": "data"}


def gpo(entrants, bracket, legs, tie="pens", neutral_final=False, rules=None, name=None, round_names=None):
    """Play-off con inscritos (liga, posición[, grupo]). Ganadores: los de cruces que no alimentan rondas posteriores.
    Inscrito especial {"league", "worst": {"pos", "rank"}}: el rank-ésimo peor de los clasificados en «pos» de todos los grupos.
    rules: desempate por ronda — "pens" (prórroga y penaltis), "etseed" (prórroga y, si sigue el empate, pasa el mejor
    clasificado; con la misma posición, penaltis) o "seed" (sin prórroga, pasa el mejor clasificado)."""
    ent = []
    for e in entrants:
        if isinstance(e, dict):
            ent.append(e)
            continue
        d = {"league": e[0], "pos": e[1]}
        if len(e) > 2:
            d["group"] = e[2]
        ent.append(d)
    out = {"entrants": ent, "bracket": bracket, "legs": legs, "tie": tie, "neutralFinal": neutral_final}
    if rules:
        out["rules"] = rules
    if name:
        out["name"] = name
    if round_names:
        out["roundNames"] = round_names
    return out


def sf_final(n=4):
    # semifinales 1-4 / 2-3 y final
    return [[["S1", "S4"], ["S2", "S3"]], [["W1.1", "W1.2"]]]


def ladder_vs_upper(k):
    # k equipos de la inferior (S2..S{k+1}) + equipo de la superior (S1) que espera en la final
    if k == 4:
        return [[["S2", "S5"], ["S3", "S4"]], [["W1.1", "W1.2"]], [["S1", "W2.1"]]]
    raise ValueError(k)


def fm_league(id, country, tier, name, short, strength, wage, cap, ticket, fm_groups=None, **kw):
    league(id, f"fotmob:{FOTMOB_LEAGUES[id]}", country, tier, name, short, strength=strength, wage=wage, cap=cap,
           ticket=ticket, fotmob=FOTMOB_LEAGUES[id], fm_groups=fm_groups, **kw)


P2 = lambda up_lid, up_pos, lid, pos: gpo([(up_lid, up_pos), (lid, pos)], [[["S1", "S2"]]], [2])
SPLIT_6 = lambda n, r1=2, r2=1: split([("Grupo por el título", 1, 6, r1), ("Grupo por la permanencia", 7, n, r2)])

# Inglaterra 6.ª: Norte y Sur (campeón de cada grupo + play-off 2.º-7.º de cada grupo)
_eng6 = [("ENG6", p, g) for g in (0, 1) for p in range(2, 8)]
fm_league("ENG6", "ENG", 6, "National League North & South", "National League N/S", (52, 46), (0.08, 6_000), 1800, 12,
          fm_groups=[0, 1], stages=[grr(2)], down={"direct": 4, "perGroup": True}, geo=True,
          up={"direct": 1, "perGroup": True, "playoff": gpo(_eng6,
              [[["S3", "S6"], ["S4", "S5"], ["S9", "S12"], ["S10", "S11"]],
               [["S1", "W1.2"], ["S2", "W1.1"], ["S7", "W1.4"], ["S8", "W1.3"]],
               [["W2.1", "W2.2"], ["W2.3", "W2.4"]]], [1, 1, 1], neutral_final=True)})
# España 3.ª y 4.ª
_esp3 = [("ESP3", 2, 0), ("ESP3", 3, 0), ("ESP3", 4, 0), ("ESP3", 5, 0), ("ESP3", 2, 1), ("ESP3", 3, 1), ("ESP3", 4, 1), ("ESP3", 5, 1)]
fm_league("ESP3", "ESP", 3, "Primera Federación", "1.ª Federación", (64, 57), (0.12, 14_000), 5500, 12,
          fm_groups=[0, 1], stages=[grr(2)], down={"direct": 5, "perGroup": True}, geo=True,
          up={"direct": 1, "perGroup": True, "playoff": gpo(_esp3, [[["S1", "S8"], ["S2", "S7"], ["S5", "S4"], ["S6", "S3"]],
                                                                   [["W1.1", "W1.2"], ["W1.3", "W1.4"]]], [2, 2],
                                                            round_names=["Semifinales", "Finales"])})
_esp4 = [("ESP4", p, g) for g in range(5) for p in (2, 3, 4, 5)]  # índice: g*4 + (p-2) + 1
_e4 = lambda g, p: f"S{(g % 5) * 4 + (p - 2) + 1}"
# 1.ª eliminatoria: 2.º contra 5.º y 3.º contra 4.º de grupos distintos; 2.ª: ganadores de grupos distintos (ida y vuelta,
# prórroga y, si persiste el empate, pasa el mejor clasificado)
fm_league("ESP4", "ESP", 4, "Segunda Federación", "2.ª Federación", (58, 50), (0.08, 9_000), 2500, 8,
          fm_groups=[0, 1, 2, 3, 4], stages=[grr(2)], geo=True,
          up={"direct": 1, "perGroup": True, "playoff": gpo(_esp4,
              [[[_e4(g, 2), _e4(g + 1, 5)] for g in range(5)] + [[_e4(g, 3), _e4(g + 2, 4)] for g in range(5)],
               [[f"W1.{g + 1}", f"W1.{5 + (g + 2) % 5 + 1}"] for g in range(5)]], [2, 2], rules=["etseed", "etseed"],
              round_names=["Semifinales", "Finales"])},
          down={"direct": 5, "perGroup": True,
                "playout": gpo([{"league": "ESP4", "worst": {"pos": 13, "rank": k}} for k in (1, 2, 3, 4)],
                               [[["S1", "S4"], ["S2", "S3"]]], [2], name="Torneo por la permanencia")})
# Francia 3.ª, Alemania 3.ª, Italia 3.ª
fm_league("FRA3", "FRA", 3, "Ligue 3", "Ligue 3", (63, 56), (0.15, 18_000), 4500, 10, stages=[rr(2)], down={"direct": 3}, geo=True,
          up={"direct": 2, "playoff": gpo([("FRA2", 16), ("FRA3", 3), ("FRA3", 4), ("FRA3", 5), ("FRA3", 6)],
                                          ladder_vs_upper(4), [1, 1, 2])})
fm_league("GER3", "GER", 3, "3. Liga", "3. Liga", (66, 59), (0.2, 30_000), 11000, 18, stages=[rr(2)], down={"direct": 4}, geo=True,
          up={"direct": 2, "playoff": P2("GER2", 16, "GER3", 3)})
_ita3 = [("ITA3", p, g) for g in range(3) for p in (2, 3, 4, 5)]
# Play-out de la Serie C: 16.º-19.º y 17.º-18.º de cada grupo a ida y vuelta (con empate se salva el mejor clasificado);
# los perdedores y el último de cada grupo bajan a la Serie D
fm_league("ITA3", "ITA", 3, "Serie C", "Serie C", (63, 55), (0.15, 20_000), 5000, 12, fm_groups=[0, 1, 2], stages=[grr(2)], geo=True,
          down={"direct": 1, "perGroup": True,
                "playout": gpo([("ITA3", p, g) for g in range(3) for p in (16, 19, 17, 18)],
                               [sum([[[f"S{4 * g + 1}", f"S{4 * g + 2}"], [f"S{4 * g + 3}", f"S{4 * g + 4}"]] for g in range(3)], [])],
                               [2], tie="seed", name="Play-out")},
          up={"direct": 1, "perGroup": True, "playoff": gpo(_ita3,
              [[["S1", "S4"], ["S2", "S3"], ["S5", "S8"], ["S6", "S7"], ["S9", "S12"], ["S10", "S11"]],
               [["W1.1", "W1.2"], ["W1.3", "W1.4"], ["W1.5", "W1.6"]], [["W2.1", "W2.2"]], [["W3.1", "W2.3"]]], [1, 2, 2, 2])})
# Portugal 2.ª y 3.ª
fm_league("POR2", "POR", 2, "Liga Portugal 2", "Liga Portugal 2", (64, 57), (0.18, 20_000), 4500, 10, stages=[rr(2)],
          down={"direct": 2}, up={"direct": 2, "playoff": P2("POR1", 16, "POR2", 3)})
fm_league("POR3", "POR", 3, "Liga 3", "Liga 3", (57, 50), (0.08, 9_000), 2000, 6, fm_groups=[0, 1], stages=[grr(2)],
          up={"direct": 0, "playoff": gpo([("POR3", 1, 0), ("POR3", 2, 0), ("POR3", 1, 1), ("POR3", 2, 1)],
                                          [[["S1", "S4"], ["S3", "S2"]]], [2])})
# Segundas divisiones europeas
fm_league("BEL2", "BEL", 2, "Challenger Pro League", "Challenger Pro League", (63, 56), (0.2, 25_000), 4500, 12, stages=[rr(2)],
          up={"direct": 1, "playoff": gpo([("BEL1", 15), ("BEL2", 2), ("BEL2", 3), ("BEL2", 4), ("BEL2", 5)],
                                          ladder_vs_upper(4), [2, 2, 2])})
fm_league("TUR2", "TUR", 2, "1. Lig", "1. Lig", (65, 57), (0.25, 30_000), 9000, 10, stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("TUR2", p) for p in range(3, 8)],
                                          [[["S2", "S5"], ["S3", "S4"]], [["S1", "W1.2"]], [["W2.1", "W1.1"]]], [1, 2, 1], neutral_final=True)})
fm_league("AUT2", "AUT", 2, "2. Liga", "2. Liga (AUT)", (60, 53), (0.15, 18_000), 3000, 10, stages=[rr(2)], up={"direct": 1})
fm_league("SUI2", "SUI", 2, "Challenge League", "Challenge League", (61, 54), (0.2, 30_000), 3500, 15, stages=[rr(4)],
          up={"direct": 1, "playoff": P2("SUI1", 11, "SUI2", 2)})
fm_league("DEN2", "DEN", 2, "1. Division", "1. Division", (61, 54), (0.18, 25_000), 3000, 12,
          stages=[rr(2), split([("Grupo de ascenso", 1, 6, 2), ("Grupo de descenso", 7, 12, 2)])], up={"direct": 2})
fm_league("GRE2", "GRE", 2, "Super League 2", "Super League 2", (59, 51), (0.12, 12_000), 3000, 8, stages=[rr(2)], up={"direct": 2})
fm_league("SWE2", "SWE", 2, "Superettan", "Superettan", (61, 54), (0.15, 20_000), 3500, 12, stages=[rr(2)],
          up={"direct": 2, "playoff": P2("SWE1", 14, "SWE2", 3)})
fm_league("NOR2", "NOR", 2, "OBOS-ligaen", "OBOS-ligaen", (61, 54), (0.15, 22_000), 3500, 12, stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("NOR1", 14), ("NOR2", 3), ("NOR2", 4), ("NOR2", 5), ("NOR2", 6)], ladder_vs_upper(4), [1, 1, 2])})
fm_league("ROU2", "ROU", 2, "Liga 2", "Liga 2 (ROU)", (58, 50), (0.1, 10_000), 3000, 6,
          stages=[rr(1), split([("Play-off de ascenso", 1, 6, 2), ("Play-out", 7, 22, 1)])], up={"direct": 2})
# Europa: países nuevos
fm_league("POL1", "POL", 1, "Ekstraklasa", "Ekstraklasa", (71, 62), (0.35, 50_000), 15000, 15, stages=[rr(2)], down={"direct": 3})
fm_league("POL2", "POL", 2, "I Liga", "I Liga", (64, 57), (0.15, 20_000), 5000, 8, stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("POL2", p) for p in range(3, 7)], sf_final(), [1, 1])})
fm_league("CZE1", "CZE", 1, "Chance Liga", "Chance Liga", (72, 60), (0.3, 40_000), 9000, 12,
          stages=[rr(2), split([("Grupo por el título", 1, 6, 2), ("Grupo intermedio", 7, 10, 2), ("Grupo por la permanencia", 11, 16, 1)])],
          down={"direct": 1})
fm_league("CZE2", "CZE", 2, "Chance Národní liga", "Národní liga", (61, 54), (0.12, 12_000), 2500, 6, stages=[rr(2)],
          up={"direct": 1, "playoff": gpo([("CZE1", 15), ("CZE1", 14), ("CZE2", 2), ("CZE2", 3)], [[["S1", "S4"], ["S2", "S3"]]], [2])})
fm_league("CRO1", "CRO", 1, "SuperSport HNL", "HNL", (72, 60), (0.3, 40_000), 10000, 12, stages=[rr(4)])
fm_league("SRB1", "SRB", 1, "Mozzart Bet SuperLiga", "SuperLiga (SRB)", (71, 56), (0.25, 30_000), 9000, 8, stages=[rr(2), SPLIT_6(14)])
fm_league("UKR1", "UKR", 1, "Ukrainian Premier League", "UPL", (72, 58), (0.3, 40_000), 8000, 6, stages=[rr(2)])
fm_league("HUN1", "HUN", 1, "NB I", "NB I", (70, 59), (0.3, 40_000), 8000, 12, stages=[rr(3)], down={"direct": 2})
fm_league("HUN2", "HUN", 2, "NB II", "NB II", (60, 53), (0.12, 12_000), 2500, 6, stages=[rr(2)], up={"direct": 2})
fm_league("BUL1", "BUL", 1, "efbet Liga", "efbet Liga", (67, 55), (0.2, 25_000), 7000, 8,
          stages=[rr(2), split([("Grupo por el título", 1, 4, 2), ("Grupo europeo", 5, 8, 1), ("Grupo por la permanencia", 9, 14, 1)])],
          down={"direct": 2})
fm_league("BUL2", "BUL", 2, "Vtora Liga", "Vtora Liga", (57, 49), (0.08, 8_000), 2000, 4, stages=[rr(2)],
          up={"direct": 1, "playoff": P2("BUL1", 12, "BUL2", 2)})
fm_league("ISR1", "ISR", 1, "Ligat ha'Al", "Ligat ha'Al", (69, 58), (0.3, 40_000), 9000, 15, stages=[rr(2), SPLIT_6(14)], down={"direct": 2})
fm_league("ISR2", "ISR", 2, "Liga Leumit", "Liga Leumit", (60, 52), (0.12, 12_000), 2500, 8,
          stages=[rr(2), split([("Grupo de ascenso", 1, 8, 1), ("Grupo de descenso", 9, 16, 1)])], up={"direct": 2})
fm_league("KAZ1", "KAZ", 1, "Premier Liga", "Premier Liga (KAZ)", (65, 54), (0.25, 30_000), 7000, 6, stages=[rr(2)])
fm_league("ALB1", "ALB", 1, "Kategoria Superiore", "Kategoria Superiore", (60, 51), (0.15, 15_000), 4000, 5, stages=[rr(4)])
fm_league("ARM1", "ARM", 1, "Premier League (ARM)", "Premier League (ARM)", (60, 50), (0.15, 15_000), 3000, 4, stages=[rr(3)])
fm_league("AZE1", "AZE", 1, "Premyer Liqa", "Premyer Liqa", (66, 53), (0.25, 30_000), 6000, 5, stages=[rr(3)])
fm_league("BLR1", "BLR", 1, "Vysheyshaya Liga", "Vysheyshaya Liga", (61, 51), (0.15, 15_000), 4000, 4, stages=[rr(2)])
fm_league("BIH1", "BIH", 1, "Premijer liga BiH", "Premijer liga", (62, 53), (0.15, 15_000), 6000, 5, stages=[rr(4)])
fm_league("EST1", "EST", 1, "Meistriliiga", "Meistriliiga", (58, 47), (0.12, 12_000), 1500, 5, stages=[rr(4)])
fm_league("FIN1", "FIN", 1, "Veikkausliiga", "Veikkausliiga", (62, 53), (0.15, 18_000), 3500, 12, fm_groups=[2],
          stages=[rr(2), split([("Grupo por el título", 1, 6, 2), ("Grupo por la permanencia", 7, 12, 1)])])
fm_league("GEO1", "GEO", 1, "Erovnuli Liga", "Erovnuli Liga", (61, 51), (0.15, 15_000), 4000, 4, stages=[rr(4)])
fm_league("ISL1", "ISL", 1, "Besta deild", "Besta deild", (60, 51), (0.12, 15_000), 1500, 12, fm_groups=[2],
          stages=[rr(2), split([("Grupo por el título", 1, 6, 1), ("Grupo por la permanencia", 7, 12, 1)])])
fm_league("LVA1", "LVA", 1, "Virslīga", "Virslīga", (60, 48), (0.12, 12_000), 2000, 4, stages=[rr(4)])
fm_league("LTU1", "LTU", 1, "A Lyga", "A Lyga", (59, 49), (0.12, 12_000), 2500, 4, stages=[rr(4)])
fm_league("MDA1", "MDA", 1, "Super Liga (MDA)", "Super Liga (MDA)", (60, 47), (0.12, 10_000), 3000, 3, stages=[rr(4)])
fm_league("MKD1", "MKD", 1, "Prva Liga (MKD)", "Prva Liga (MKD)", (59, 49), (0.12, 10_000), 3000, 3, stages=[rr(3)])
fm_league("IRL1", "IRL", 1, "Premier Division", "Premier Division (IRL)", (62, 53), (0.18, 20_000), 4000, 15, stages=[rr(4)])
fm_league("SVK1", "SVK", 1, "Niké liga", "Niké liga", (66, 55), (0.2, 25_000), 5000, 8, stages=[rr(2), SPLIT_6(12, 2, 2)])
fm_league("SVN1", "SVN", 1, "PrvaLiga", "PrvaLiga", (66, 54), (0.2, 25_000), 4000, 8, stages=[rr(4)])
# Norte y Centroamérica
fm_league("CAN1", "CAN", 1, "Canadian Premier League", "CPL", (60, 54), (0.15, 25_000), 6000, 20,
          stages=[rr(4), ko("Play-offs", 4, sf_final(), [1, 1])])
fm_league("PAN1", "PAN", 1, "Liga Panameña de Fútbol", "LPF", (60, 52), (0.1, 10_000), 2500, 5, fm_groups=[0, 1],
          phases=apcl([grr(2), ko("Fase final", 3, [[["S2", "S3"]], [["S1", "W1.1"]]], [1, 2], per="group", cross_final={"legs": 1})]))
# Sudamérica
fm_league("BRA3", "BRA", 3, "Brasileirão Série C", "Série C", (63, 57), (0.12, 15_000), 6000, 6, fm_groups=[2], stages=[rr(1)],
          down={"direct": 4},
          up={"direct": 0, "playoff": gpo([("BRA3", p) for p in range(1, 9)],
                                          [[["S1", "S8"], ["S2", "S7"], ["S3", "S6"], ["S4", "S5"]]], [2])})
_bra4 = [("BRA4", p, g) for g in range(16) for p in (1, 2)]  # S(2g+1)=1.º del grupo g, S(2g+2)=2.º
fm_league("BRA4", "BRA", 4, "Brasileirão Série D", "Série D", (58, 50), (0.06, 6_000), 2500, 4, fm_groups=list(range(16)),
          stages=[grr(2)],
          up={"direct": 0, "playoff": gpo(_bra4,
              [sum([[[f"S{4 * k + 1}", f"S{4 * k + 4}"], [f"S{4 * k + 3}", f"S{4 * k + 2}"]] for k in range(8)], []),
               [[f"W1.{2 * k + 1}", f"W1.{2 * k + 2}"] for k in range(8)],
               [[f"W2.{2 * k + 1}", f"W2.{2 * k + 2}"] for k in range(4)]], [2, 2, 2])})
fm_league("ARG3", "ARG", 3, "Primera B Metropolitana y Federal A", "B Metro / Federal A", (59, 51), (0.08, 8_000), 3500, 5,
          fm_groups=[0, 1, 2, 3, 4], stages=[grr(2)],
          up={"direct": 1, "perGroup": True, "groups": [0],
              "playoff": gpo([("ARG3", 2, 0), ("ARG3", 3, 0), ("ARG3", 4, 0), ("ARG3", 5, 0), ("ARG3", 1, 1), ("ARG3", 1, 2), ("ARG3", 1, 3), ("ARG3", 1, 4)],
                             [[["S1", "S4"], ["S2", "S3"], ["S5", "S6"], ["S7", "S8"]], [["W1.1", "W1.2"]]], [2, 2])})
fm_league("CHI2", "CHI", 2, "Liga de Ascenso", "Ascenso (CHI)", (60, 53), (0.1, 10_000), 4000, 6, stages=[rr(2)],
          up={"direct": 1, "playoff": gpo([("CHI2", p) for p in range(2, 9)],
                                          [[["S2", "S7"], ["S3", "S6"], ["S4", "S5"]], [["S1", "W1.3"], ["W1.1", "W1.2"]], [["W2.1", "W2.2"]]], [2, 2, 2])})
fm_league("COL2", "COL", 2, "Primera B", "Primera B (COL)", (60, 53), (0.1, 10_000), 5000, 5, fm_groups=[2], stages=[rr(2)], up={"direct": 2})
fm_league("URU2", "URU", 2, "Segunda División", "Segunda (URU)", (59, 52), (0.08, 8_000), 2500, 4, fm_groups=[0], stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("URU2", p) for p in range(3, 7)], sf_final(), [2, 2])})
# África
fm_league("EGY1", "EGY", 1, "Egyptian Premier League", "Premier League (EGY)", (68, 56), (0.25, 30_000), 15000, 4,
          stages=[rr(1), split([("Grupo por el título", 1, 6, 2), ("Grupo por la permanencia", 7, 20, 1)])])
fm_league("MAR1", "MAR", 1, "Botola Pro", "Botola Pro", (67, 56), (0.2, 25_000), 12000, 5, stages=[rr(2)])
fm_league("ALG1", "ALG", 1, "Ligue 1 Mobilis", "Ligue 1 (ALG)", (64, 55), (0.18, 20_000), 12000, 3, stages=[rr(2)])
fm_league("GHA1", "GHA", 1, "Ghana Premier League", "Premier League (GHA)", (60, 52), (0.08, 6_000), 6000, 3, stages=[rr(2)])
fm_league("NGA1", "NGA", 1, "Nigeria Premier Football League", "NPFL", (59, 51), (0.08, 6_000), 8000, 3, stages=[rr(2)])
fm_league("TAN1", "TAN", 1, "Ligi Kuu Bara", "Ligi Kuu Bara", (62, 52), (0.1, 8_000), 10000, 3, stages=[rr(2)])
fm_league("TUN1", "TUN", 1, "Ligue Professionnelle 1", "Ligue 1 (TUN)", (65, 55), (0.18, 20_000), 10000, 4, stages=[rr(2)])
# Asia
fm_league("KOR1", "KOR", 1, "K League 1", "K League 1", (70, 62), (0.35, 50_000), 12000, 12, fm_groups=[0],
          stages=[rr(3), split([("Final A", 1, 6, 1), ("Final B", 7, 12, 1)])], down={"direct": 1})
fm_league("KOR2", "KOR", 2, "K League 2", "K League 2", (63, 56), (0.15, 20_000), 4000, 8, stages=[rr(2)],
          up={"direct": 1, "playoff": P2("KOR1", 11, "KOR2", 2)})
fm_league("JPN2", "JPN", 2, "J2 League", "J2 League", (66, 60), (0.25, 35_000), 8000, 15, stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("JPN2", p) for p in range(3, 7)], sf_final(), [1, 1])})
fm_league("CHN2", "CHN", 2, "China League One", "China League One", (60, 53), (0.15, 20_000), 8000, 6, stages=[rr(2)], up={"direct": 2})
fm_league("KSA2", "KSA", 2, "Saudi First Division", "First Division (KSA)", (63, 55), (0.25, 30_000), 5000, 5, stages=[rr(2)],
          up={"direct": 2, "playoff": gpo([("KSA2", p) for p in range(3, 7)], sf_final(), [1, 1])})
fm_league("IRN1", "IRN", 1, "Persian Gulf Pro League", "Pro League (IRN)", (66, 56), (0.2, 25_000), 15000, 3, stages=[rr(2)], down={"direct": 2})
fm_league("IRN2", "IRN", 2, "Azadegan League", "Azadegan League", (58, 51), (0.08, 8_000), 4000, 2, stages=[rr(2)], up={"direct": 2})
fm_league("IRQ1", "IRQ", 1, "Iraq Stars League", "Stars League (IRQ)", (63, 53), (0.15, 15_000), 10000, 3, stages=[rr(2)])
fm_league("MAS1", "MAS", 1, "Liga Super", "Liga Super", (61, 52), (0.15, 15_000), 8000, 4, stages=[rr(2)])
fm_league("QAT1", "QAT", 1, "Qatar Stars League", "Stars League (QAT)", (70, 58), (0.45, 60_000), 5000, 5, stages=[rr(2)])
fm_league("THA1", "THA", 1, "Thai League 1", "Thai League", (63, 54), (0.18, 20_000), 7000, 5, stages=[rr(2)])
fm_league("UAE1", "UAE", 1, "UAE Pro League", "UAE Pro League", (70, 58), (0.45, 60_000), 6000, 6, stages=[rr(2)])
fm_league("UZB1", "UZB", 1, "Superliga (UZB)", "Superliga (UZB)", (64, 54), (0.2, 20_000), 8000, 3, stages=[rr(2)])
fm_league("VIE1", "VIE", 1, "V.League 1", "V.League", (60, 52), (0.12, 10_000), 9000, 3, stages=[rr(2)])
fm_league("IDN1", "IDN", 1, "Super League (IDN)", "Super League (IDN)", (61, 52), (0.12, 10_000), 12000, 3, stages=[rr(2)])
# Oceanía
fm_league("NZL1", "NZL", 1, "National League (NZL)", "National League (NZL)", (55, 46), (0.05, 4_000), 1500, 8,
          stages=[rr(2), ko("Final", 2, [[["S1", "S2"]]], [1], neutral_final=True)])

# ───────────── Siguiente categoría de las cinco grandes ligas ─────────────
def ext_league(id, src, country, tier, name, short, strength, wage, cap, ticket, **kw):
    """Liga con datos de otra fuente (futbolme, Flashscore) en el mismo formato que las de FotMob."""
    league(id, f"{src}:{id}", country, tier, name, short, strength=strength, wage=wage, cap=cap, ticket=ticket, fotmob=src, **kw)


# España 5.ª: Tercera Federación (18 grupos autonómicos de 18). Ascienden los 18 campeones y los 9 ganadores de un
# play-off de tres eliminatorias a ida y vuelta entre los clasificados del 2.º al 5.º (normas RFEF 2026/27).
_e5 = lambda g, p: f"S{(g % 18) * 4 + (p - 2) + 1}"
ext_league("ESP5", "futbolme", "ESP", 5, "Tercera Federación", "3.ª Federación", (54, 46), (0.04, 4_000), 1200, 6,
           fm_groups=list(range(18)), stages=[grr(2)], geo=True,
           up={"direct": 1, "perGroup": True, "playoff": gpo([("ESP5", p, g) for g in range(18) for p in (2, 3, 4, 5)],
               [[[_e5(g, 2), _e5(g + 1, 5)] for g in range(18)] + [[_e5(g, 3), _e5(g + 2, 4)] for g in range(18)],
                [[f"W1.{g + 1}", f"W1.{18 + (g + 5) % 18 + 1}"] for g in range(18)],
                [[f"W2.{k + 1}", f"W2.{k + 10}"] for k in range(9)]], [2, 2, 2], rules=["etseed", "etseed", "pens"],
               round_names=["Primera eliminatoria", "Segunda eliminatoria", "Tercera eliminatoria"])})
# Inglaterra 7.ª (Step 3): cuatro divisiones de 22. Asciende el campeón de cada una y el ganador del play-off 2.º-7.º.
_eng7 = [("ENG7", p, g) for g in range(4) for p in range(2, 8)]
fm_league("ENG7", "ENG", 7, "Northern Premier, Southern e Isthmian League", "Step 3", (48, 42), (0.05, 3_500), 900, 10,
          fm_groups=[0, 1, 2, 3], stages=[grr(2)], geo=True,
          up={"direct": 1, "perGroup": True, "playoff": gpo(_eng7,
              [sum([[[f"S{6 * g + 3}", f"S{6 * g + 6}"], [f"S{6 * g + 4}", f"S{6 * g + 5}"]] for g in range(4)], []),
               sum([[[f"S{6 * g + 1}", f"W1.{2 * g + 2}"], [f"S{6 * g + 2}", f"W1.{2 * g + 1}"]] for g in range(4)], []),
               [[f"W2.{2 * g + 1}", f"W2.{2 * g + 2}"] for g in range(4)]], [1, 1, 1])})
# Alemania 4.ª: Regionalliga (West, Nord, Nordost, Südwest, Bayern). West y Südwest ascienden siempre; la tercera plaza
# directa rota entre Nord, Nordost y Bayern y los otros dos campeones juegan una eliminatoria a ida y vuelta.
fm_league("GER4", "GER", 4, "Regionalliga", "Regionalliga", (60, 52), (0.1, 12_000), 2500, 12, fm_groups=[0, 1, 2, 3, 4],
          stages=[grr(2)], geo=True,
          up={"direct": 1, "perGroup": True, "groups": [0, 2, 3], "playoff": gpo([("GER4", 1, 1), ("GER4", 1, 4)], [[["S1", "S2"]]], [2]),
              "rotation": {"base": 2026, "cycle": [{"groups": [0, 2, 3], "playoff": [1, 4]}, {"groups": [0, 3, 4], "playoff": [1, 2]},
                                                   {"groups": [0, 1, 3], "playoff": [2, 4]}]}})
# Francia 4.ª: National 1 (antiguo National 2, tres grupos). Asciende a la Ligue 3 el mejor clasificado con derecho de cada grupo.
ext_league("FRA4", "flashscore", "FRA", 4, "National 1", "National 1", (57, 50), (0.07, 7_000), 1800, 8,
           fm_groups=[0, 1, 2], stages=[grr(2)], geo=True, up={"direct": 1, "perGroup": True})
# Italia 4.ª: Serie D (nueve grupos de 18). Asciende a la Serie C el campeón de cada grupo.
ext_league("ITA4", "flashscore", "ITA", 4, "Serie D", "Serie D", (56, 49), (0.06, 6_000), 1500, 8,
           fm_groups=list(range(9)), stages=[grr(2)], geo=True, up={"direct": 1, "perGroup": True})

# ───────────── Segundas divisiones de Gales y Venezuela (fetch_lower.py → lower_raw.json) ─────────────
# Gales 2.ª: Cymru North y Cymru South (16 cada una, ida y vuelta). Sube el campeón de cada una; los subcampeones juegan
# una semifinal y el ganador se mide al 14.º de la Cymru Premier por la última plaza (partidos únicos).
ext_league("WAL2", "lower", "WAL", 2, "Cymru North y Cymru South", "Cymru North/South", (48, 41), (0.03, 2_500), 450, 6,
           fm_groups=[0, 1], stages=[grr(2)], geo=True, fixedGroups=True,
           big={"Bala": 0.9, "Newtown": 0.85, "Aberystwyth": 0.85, "Bangor 1876": 0.8, "Llanelli": 0.6, "Carmarthen": 0.65, "Pontypridd": 0.75},
           up={"direct": 1, "perGroup": True,
               "playoff": gpo([("WAL1", 14), ("WAL2", 2, 0), ("WAL2", 2, 1)], [[["S2", "S3"]], [["S1", "W1.1"]]], [1, 1],
                              name="Play-off de la Cymru Premier", round_names=["Semifinal", "Final"])})
# Venezuela 2.ª: Liga FUTVE 2 (2026: grupo Centro Occidental de 9 y Centro Oriental de 8, cuatro vueltas). Fase final:
# repechaje (5.º occidental-4.º oriental), cuartos y semifinales a ida y vuelta y final a partido único. Asciende el campeón
# (los filiales no pueden).
ext_league("VEN2", "lower", "VEN", 2, "Liga FUTVE 2", "Liga FUTVE 2", (57, 50), (0.04, 3_000), 2000, 4,
           fm_groups=[0, 1], geo=True,
           stages=[grr(4), ko("Fase final", 8, [[["A5", "B4"]], [["A1", "W1.1"], ["A3", "B3"], ["B1", "A4"], ["A2", "B2"]],
                                                [["W2.1", "W2.2"], ["W2.3", "W2.4"]], [["W3.1", "W3.2"]]], [1, 2, 2, 1], per="cross",
                                   round_names=["Repechaje", "Cuartos de final", "Semifinales", "Final"])],
           big={"Deportivo Lara": 0.9, "Aragua": 0.75, "Mineros": 0.7},
           up={"direct": 1, "byKO": True})

# ───────────── Segundas divisiones de los países que solo tenían una ─────────────
# Datos de FotMob (FOTMOB_LEAGUES) o de fetch_second.py → second_raw.json (365scores, Flashscore o en.wikipedia).
# Formatos 2026/27 (o 2026 en las ligas de año natural) simplificados al lenguaje de formatos del juego: ascensos directos
# y play-offs contra el equipo de la superior; los filiales nunca suben a la categoría de su primer equipo.
QF_TABLE = [[["S1", "S8"], ["S4", "S5"], ["S2", "S7"], ["S3", "S6"]], [["W1.1", "W1.2"], ["W1.3", "W1.4"]], [["W2.1", "W2.2"]]]
QF_CROSS2 = [[["A1", "B4"], ["B2", "A3"], ["B1", "A4"], ["A2", "B3"]], [["W1.1", "W1.2"], ["W1.3", "W1.4"]], [["W2.1", "W2.2"]]]
QF_CROSS4 = [[["A1", "B2"], ["C1", "D2"], ["B1", "A2"], ["D1", "C2"]], [["W1.1", "W1.2"], ["W1.3", "W1.4"]], [["W2.1", "W2.2"]]]
QF_NAMES = ["Cuartos de final", "Semifinales", "Final"]
SECOND_DOWN = {}


def sec(id, country, name, short, strength, wage, cap, ticket, down1=None, src="second", **kw):
    """Segunda división nueva; down1 = descensos directos que tendrá la primera de ese país."""
    if src == "fotmob":
        fm_league(id, country, 2, name, short, strength, wage, cap, ticket, **kw)
    else:
        ext_league(id, "second", country, 2, name, short, strength, wage, cap, ticket, **kw)
    if down1:
        SECOND_DOWN[f"{country}1"] = {"direct": down1}


def fase_final(bracket=QF_TABLE, legs=(2, 2, 2), per="table"):
    return ko("Fase final", 8, bracket, list(legs), per=per, round_names=QF_NAMES)


# Europa
sec("ALB2", "ALB", "Kategoria e Parë", "Kategoria e Parë", (50, 43), (0.05, 5_000), 1500, 3, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("ALB1", 9, "ALB2", 2)})
sec("ARM2", "ARM", "First League (ARM)", "First League (ARM)", (51, 43), (0.05, 5_000), 1000, 2, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("ARM1", 11, "ARM2", 2)})
sec("AZE2", "AZE", "Birinci Liqa", "Birinci Liqa", (54, 46), (0.08, 8_000), 2000, 3, 1, stages=[rr(3)],
    up={"direct": 1, "playoff": P2("AZE1", 11, "AZE2", 2)})
# Bosnia: dos segundas divisiones paralelas (Federación y República Srpska); sube el campeón de cada una
sec("BIH2", "BIH", "Prva liga FBiH y Prva liga RS", "Prva liga (BIH)", (53, 45), (0.05, 5_000), 2000, 3, 2, fm_groups=[0, 1],
    stages=[grr(2)], fixedGroups=True, up={"direct": 1, "perGroup": True})
sec("BLR2", "BLR", "Pershaya Liga", "Pershaya Liga", (55, 47), (0.06, 6_000), 2000, 3, 2, stages=[rr(2)],
    up={"direct": 2, "playoff": P2("BLR1", 14, "BLR2", 3)})
sec("CRO2", "CRO", "Prva NL", "Prva NL", (61, 53), (0.1, 10_000), 2500, 5, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("CRO1", 9, "CRO2", 2)})
sec("CYP2", "CYP", "Second Division", "2.ª División (CYP)", (57, 49), (0.1, 10_000), 2000, 6, 3, src="fotmob", stages=[rr(2)],
    up={"direct": 3})
sec("EST2", "EST", "Esiliiga", "Esiliiga", (51, 43), (0.04, 4_000), 800, 3, 1, stages=[rr(4)],
    up={"direct": 1, "playoff": P2("EST1", 9, "EST2", 2)})
sec("FIN2", "FIN", "Ykkösliiga", "Ykkösliiga", (56, 48), (0.06, 8_000), 1500, 8, 1, src="fotmob", stages=[rr(3)],
    up={"direct": 1, "playoff": P2("FIN1", 11, "FIN2", 2)})
sec("GEO2", "GEO", "Erovnuli Liga 2", "Erovnuli Liga 2", (52, 44), (0.05, 5_000), 2000, 3, 1, stages=[rr(4)],
    up={"direct": 1, "playoff": P2("GEO1", 9, "GEO2", 2)})
sec("IRL2", "IRL", "First Division", "First Division (IRL)", (55, 48), (0.08, 10_000), 2500, 12, 1, src="fotmob", stages=[rr(4)],
    up={"direct": 1, "playoff": gpo([("IRL1", 9), ("IRL2", 2), ("IRL2", 3), ("IRL2", 4), ("IRL2", 5)], ladder_vs_upper(4), [2, 1, 1])})
sec("ISL2", "ISL", "1. deild karla", "1. deild", (55, 47), (0.05, 6_000), 1000, 8, 2, src="fotmob", stages=[rr(2)],
    up={"direct": 1, "playoff": gpo([("ISL2", p) for p in range(2, 6)], sf_final(), [2, 1], neutral_final=True)})
sec("KAZ2", "KAZ", "First League (KAZ)", "First League (KAZ)", (53, 45), (0.08, 8_000), 2500, 3, 2, stages=[rr(2)],
    up={"direct": 2})
sec("LTU2", "LTU", "Pirma lyga", "I lyga", (50, 42), (0.04, 4_000), 1000, 3, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("LTU1", 8, "LTU2", 2)})
sec("LVA2", "LVA", "1. līga", "1. līga", (51, 43), (0.04, 4_000), 1000, 3, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("LVA1", 9, "LVA2", 2)})
sec("MDA2", "MDA", "Liga 1", "Liga 1 (MDA)", (48, 41), (0.04, 3_500), 1000, 2, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("MDA1", 7, "MDA2", 2)})
sec("MKD2", "MKD", "Vtora liga", "Vtora liga", (50, 42), (0.04, 4_000), 1500, 2, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("MKD1", 9, "MKD2", 2)})
sec("SRB2", "SRB", "Prva Liga Srbije", "Prva Liga (SRB)", (59, 51), (0.08, 8_000), 2500, 4, 2,
    stages=[rr(2), split([("Grupo de ascenso", 1, 8, 1), ("Grupo de descenso", 9, 16, 1)])], up={"direct": 2})
sec("SVK2", "SVK", "2. liga", "2. liga (SVK)", (57, 49), (0.07, 8_000), 2000, 5, 1, src="fotmob", stages=[rr(2)],
    up={"direct": 1, "playoff": P2("SVK1", 11, "SVK2", 2)})
sec("SVN2", "SVN", "2. SNL", "2. SNL", (55, 47), (0.06, 6_000), 1500, 5, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("SVN1", 9, "SVN2", 2)})
sec("UKR2", "UKR", "Persha Liha", "Persha Liha", (60, 52), (0.1, 10_000), 3000, 4, 2, stages=[rr(2)],
    up={"direct": 2, "playoff": P2("UKR1", 14, "UKR2", 3)})
# Sudamérica
sec("BOL2", "BOL", "Copa Simón Bolívar", "Copa Simón Bolívar", (55, 47), (0.04, 4_000), 5000, 3, 1, fm_groups=list(range(6)),
    fixedGroups=True, stages=[grr(2), fase_final()], up={"direct": 1, "byKO": True})
sec("ECU2", "ECU", "Serie B", "Serie B (ECU)", (59, 52), (0.06, 6_000), 5000, 4, 2,
    stages=[rr(2), split([("Grupo de ascenso", 1, 6, 2), ("Grupo de descenso", 7, 12, 2)])], up={"direct": 2})
sec("PAR2", "PAR", "División Intermedia", "División Intermedia", (58, 51), (0.05, 5_000), 4000, 4, 2, stages=[rr(2)],
    up={"direct": 2})
sec("PER2", "PER", "Liga 2", "Liga 2 (PER)", (57, 50), (0.05, 5_000), 5000, 4, 2, stages=[rr(2)],
    up={"direct": 1, "playoff": gpo([("PER2", p) for p in range(2, 6)], sf_final(), [2, 1], neutral_final=True)})
# Norte y Centroamérica: grupos y fase final; sube el campeón
sec("CRC2", "CRC", "Liga de Ascenso", "Liga de Ascenso (CRC)", (55, 47), (0.05, 5_000), 2000, 4, 1, fm_groups=[0, 1], fixedGroups=True,
    stages=[grr(3), fase_final(QF_CROSS2, per="cross")], up={"direct": 1, "byKO": True})
sec("GUA2", "GUA", "Primera División", "Primera División (GUA)", (52, 45), (0.04, 4_000), 2000, 3, 1, fm_groups=[0, 1], fixedGroups=True,
    stages=[grr(2), fase_final(QF_CROSS2, per="cross")], up={"direct": 1, "byKO": True})
sec("SLV2", "SLV", "Liga de Ascenso", "Liga de Ascenso (SLV)", (50, 43), (0.03, 3_000), 2000, 3, 1, fm_groups=[0, 1], fixedGroups=True,
    stages=[grr(2), fase_final(QF_CROSS2, per="cross")], up={"direct": 1, "byKO": True})
sec("PAN2", "PAN", "Liga Prom", "Liga Prom", (49, 42), (0.03, 3_000), 1500, 2, 1, fm_groups=[0, 1, 2, 3], fixedGroups=True,
    stages=[grr(2), fase_final(QF_CROSS4, per="cross")], up={"direct": 1, "byKO": True})
# África
sec("ALG2", "ALG", "Ligue 2", "Ligue 2 (ALG)", (55, 47), (0.06, 6_000), 5000, 2, 2, fm_groups=[0, 1], fixedGroups=True, stages=[grr(2)],
    up={"direct": 1, "perGroup": True})
sec("EGY2", "EGY", "Second Division A", "Second Division (EGY)", (56, 48), (0.06, 6_000), 5000, 2, 3, stages=[rr(2)],
    up={"direct": 3})
# Ghana: tres zonas (la primera, partida en 1A y 1B, se decide en una eliminatoria entre sus dos campeones)
sec("GHA2", "GHA", "Division One League", "Division One (GHA)", (50, 42), (0.02, 2_500), 3000, 2, 3, fm_groups=[0, 1, 2, 3],
    fixedGroups=True, stages=[grr(2)],
    up={"direct": 1, "perGroup": True, "groups": [0, 1], "playoff": gpo([("GHA2", 1, 2), ("GHA2", 1, 3)], [[["S1", "S2"]]], [2])})
sec("MAR2", "MAR", "Botola 2", "Botola 2", (59, 51), (0.06, 6_000), 5000, 3, 2, stages=[rr(2)], up={"direct": 2})
sec("NGA2", "NGA", "Nigeria National League", "NNL", (51, 43), (0.02, 2_500), 3000, 2, 4, fm_groups=[0, 1, 2, 3], fixedGroups=True,
    stages=[grr(2)], up={"direct": 1, "perGroup": True})
sec("RSA2", "RSA", "Motsepe Foundation Championship", "Championship (RSA)", (56, 48), (0.06, 6_000), 3000, 3, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": gpo([("RSA1", 15), ("RSA2", 2), ("RSA2", 3)], [[["S2", "S3"]], [["S1", "W1.1"]]], [2, 2],
                                    name="Play-off de ascenso", round_names=["Semifinal", "Final"])})
sec("TUN2", "TUN", "Ligue Professionnelle 2", "Ligue 2 (TUN)", (55, 47), (0.05, 5_000), 4000, 3, 2, fm_groups=[0, 1], fixedGroups=True,
    stages=[grr(2)], up={"direct": 1, "perGroup": True})
# Asia
sec("IDN2", "IDN", "Championship", "Championship (IDN)", (55, 47), (0.04, 4_000), 5000, 2, 3, fm_groups=[0, 1], fixedGroups=True,
    stages=[grr(2)], up={"direct": 1, "perGroup": True, "playoff": gpo([("IDN2", 2, 0), ("IDN2", 2, 1)], [[["S1", "S2"]]], [1], neutral_final=True)})
sec("QAT2", "QAT", "Qatari Second Division", "2.ª División (QAT)", (60, 51), (0.15, 15_000), 1500, 3, 1, src="fotmob", stages=[rr(2)],
    up={"direct": 1, "playoff": P2("QAT1", 11, "QAT2", 2)})
sec("THA2", "THA", "Thai League 2", "Thai League 2", (54, 46), (0.06, 6_000), 3000, 3, 3, src="fotmob", stages=[rr(2)],
    up={"direct": 2, "playoff": gpo([("THA2", p) for p in range(3, 7)], sf_final(), [2, 2])})
sec("UAE2", "UAE", "UAE First Division", "First Division (UAE)", (59, 51), (0.15, 15_000), 2000, 3, 2, stages=[rr(2)], up={"direct": 2})
sec("UZB2", "UZB", "Pro Liga", "Pro Liga (UZB)", (53, 45), (0.06, 6_000), 3000, 2, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("UZB1", 15, "UZB2", 2)})
sec("VIE2", "VIE", "V.League 2", "V.League 2", (54, 46), (0.04, 4_000), 5000, 2, 1, stages=[rr(2)],
    up={"direct": 1, "playoff": P2("VIE1", 13, "VIE2", 2)})
# Australia: la A-League es una liga cerrada; el Australian Championship (cuatro grupos de cuatro y fase final) no da ascenso
sec("AUS2", "AUS", "Australian Championship", "Australian Championship", (55, 48), (0.06, 8_000), 3000, 10, src="fotmob",
    fm_groups=[0, 1, 2, 3], fixedGroups=True, stages=[grr(2), fase_final(QF_CROSS4, legs=(1, 1, 1), per="cross")])
# Ligas sin datos en las fuentes habituales: artículo de la temporada en Wikipedia (fetch_second.py)
# Canadá: la Canadian Premier League es cerrada; la Ontario Premier League (antigua League1 Ontario) no da ascenso
sec("CAN2", "CAN", "Ontario Premier League", "Ontario Premier League", (50, 43), (0.02, 2_000), 1500, 5, stages=[rr(2)])
sec("HON2", "HON", "Liga de Ascenso", "Liga de Ascenso (HON)", (52, 45), (0.03, 3_000), 2000, 3, 1, fm_groups=[0, 1, 2], fixedGroups=True,
    stages=[grr(2), fase_final()], up={"direct": 1, "byKO": True})
sec("IRQ2", "IRQ", "Iraqi Premier Division League", "Premier Division (IRQ)", (52, 45), (0.05, 5_000), 3000, 2, 2, stages=[rr(2)],
    up={"direct": 2, "playoff": P2("IRQ1", 18, "IRQ2", 3)})
sec("MAS2", "MAS", "Liga A1 Semi-Pro", "A1 Semi-Pro (MAS)", (52, 45), (0.04, 4_000), 3000, 2, 1, stages=[rr(2)], up={"direct": 1})
# Nueva Zelanda: las ligas regionales (Northern, Central y Southern League) sin los clubes que ya juegan la National League
sec("NZL2", "NZL", "Northern, Central y Southern League", "Ligas regionales (NZL)", (46, 40), (0.02, 2_000), 800, 5, 3, fm_groups=[0, 1, 2],
    fixedGroups=True, stages=[grr(2)], up={"direct": 1, "perGroup": True})
sec("TAN2", "TAN", "Championship League", "Championship (TAN)", (48, 41), (0.02, 2_000), 3000, 2, 2, stages=[rr(2)], up={"direct": 2})
# equipos de las fuentes que no son clubes (selecciones sub-23 que juegan en segunda)
SKIP_TEAMS = {"Qatar U23"}

# Play-off por la plaza de la Conference League (Cymru Premier): del 2.º al 7.º, a partido único en casa del mejor
# clasificado; cuartos 4.º-7.º y 5.º-6.º, semifinales con el 2.º y el 3.º. El ganador ocupa la segunda plaza europea
EURO_PO = {"WAL1": gpo([("WAL1", p) for p in range(2, 8)], B6, [1, 1, 1], name="Play-off de la Conference League",
                       round_names=["Cuartos de final", "Semifinales", "Final"])}
for _l in L:
    if _l["id"] in EURO_PO:
        _l["euroPlayoff"] = EURO_PO[_l["id"]]

# Descensos que aparecen al existir ya la categoría inferior en el juego
DOWN_UPDATE = {
    "ENG5": {"direct": 4}, "ESP2": {"direct": 4}, "FRA2": {"direct": 2}, "GER2": {"direct": 2}, "ITA2": {"direct": 4},
    "POR1": {"direct": 2}, "BEL1": {"direct": 1}, "TUR1": {"direct": 3}, "AUT1": {"direct": 1}, "SUI1": {"direct": 1},
    "DEN1": {"direct": 2}, "GRE1": {"direct": 2}, "SWE1": {"direct": 2}, "NOR1": {"direct": 2}, "ROU1": {"direct": 2},
    "BRA2": {"direct": 4}, "ARG2": {"direct": 2, "perGroup": True}, "CHI1": {"direct": 2}, "COL1": {"direct": 2},
    "URU1": {"direct": 3}, "JPN1": {"direct": 3}, "KSA1": {"direct": 3}, "CHN1": {"direct": 2},
    "WAL1": {"direct": 2}, "VEN1": {"direct": 1},
}
DOWN_UPDATE.update(SECOND_DOWN)
for _l in L:
    if _l["id"] in DOWN_UPDATE:
        _l["down"] = DOWN_UPDATE[_l["id"]]
