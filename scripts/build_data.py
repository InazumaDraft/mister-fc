"""Build the game database (clubs, squads, fixtures) for LaLiga EA Sports 2026/27.

Sources (scraped Nov 2026):
  - fmag.tr (Transfermarkt/Wikidata based) squads, market values, dorsal, nationality,
    birth date, height, foot, contract and attribute ratings  -> scripts/raw_players.json
  - es.wikipedia 'Primera División de España 2026-27' for coaches, captains, stadiums,
    capacities and the official 38-matchday calendar          -> scripts/wiki_league.json
Output:
  - src/data/clubs.json, src/data/fixtures.json
"""
import json, math, re, base64, random, os
from collections import Counter

ROOT = "/home/user/mister-fc"
RAW = json.load(open(f"{ROOT}/scripts/raw_players.json", encoding="utf-8"))
WIKI = json.load(open(f"{ROOT}/scripts/wiki_league.json", encoding="utf-8"))
random.seed(2627)

# ----------------------------------------------------------------------------------
# Club metadata (display names, abbreviations, kits, finances, objectives)
# kit pattern: solid | stripes | hoops | sash | halves
# ----------------------------------------------------------------------------------
CLUBS = {
    418:  dict(name="Real Madrid", short="RMA", full="Real Madrid Club de Fútbol", founded=1902,
               kit=dict(pattern="solid", primary="#ffffff", secondary="#ffffff", number="#6b21a8"),
               budget=150_000_000, rep=5, ticket=78, objective="title", fans=96000, nick="Los Blancos"),
    131:  dict(name="FC Barcelona", short="FCB", full="Futbol Club Barcelona", founded=1899,
               kit=dict(pattern="stripes", primary="#9f1239", secondary="#1e40af", number="#ffffff"),
               budget=60_000_000, rep=5, ticket=72, objective="title", fans=150000, nick="Culés"),
    13:   dict(name="Atlético de Madrid", short="ATM", full="Club Atlético de Madrid", founded=1903,
               kit=dict(pattern="stripes", primary="#dc2626", secondary="#ffffff", number="#1d4ed8"),
               budget=80_000_000, rep=5, ticket=58, objective="champions", fans=140000, nick="Colchoneros"),
    1050: dict(name="Villarreal CF", short="VIL", full="Villarreal Club de Fútbol", founded=1923,
               kit=dict(pattern="solid", primary="#facc15", secondary="#facc15", number="#1e3a8a"),
               budget=30_000_000, rep=4, ticket=40, objective="champions", fans=24000, nick="Submarino Amarillo"),
    681:  dict(name="Real Sociedad", short="RSO", full="Real Sociedad de Fútbol", founded=1909,
               kit=dict(pattern="stripes", primary="#1d4ed8", secondary="#ffffff", number="#ffffff"),
               budget=25_000_000, rep=4, ticket=42, objective="europa", fans=39000, nick="Txuri-urdin"),
    150:  dict(name="Real Betis", short="BET", full="Real Betis Balompié", founded=1907,
               kit=dict(pattern="stripes", primary="#16a34a", secondary="#ffffff", number="#ffffff"),
               budget=25_000_000, rep=4, ticket=45, objective="europa", fans=60000, nick="Verdiblancos"),
    621:  dict(name="Athletic Club", short="ATH", full="Athletic Club", founded=1898,
               kit=dict(pattern="stripes", primary="#dc2626", secondary="#ffffff", number="#111111"),
               budget=30_000_000, rep=4, ticket=48, objective="europa", fans=45000, nick="Leones"),
    940:  dict(name="Celta de Vigo", short="CEL", full="Real Club Celta de Vigo", founded=1923,
               kit=dict(pattern="solid", primary="#7dd3fc", secondary="#7dd3fc", number="#ffffff"),
               budget=15_000_000, rep=3, ticket=36, objective="top_half", fans=27000, nick="Celestes"),
    368:  dict(name="Sevilla FC", short="SEV", full="Sevilla Fútbol Club", founded=1890,
               kit=dict(pattern="solid", primary="#ffffff", secondary="#dc2626", number="#dc2626"),
               budget=10_000_000, rep=4, ticket=44, objective="top_half", fans=40000, nick="Nervionenses"),
    1049: dict(name="Valencia CF", short="VAL", full="Valencia Club de Fútbol", founded=1919,
               kit=dict(pattern="solid", primary="#ffffff", secondary="#f97316", number="#111111"),
               budget=12_000_000, rep=4, ticket=42, objective="top_half", fans=42000, nick="Ches"),
    714:  dict(name="RCD Espanyol", short="ESP", full="Reial Club Deportiu Espanyol de Barcelona", founded=1900,
               kit=dict(pattern="stripes", primary="#1d4ed8", secondary="#ffffff", number="#ffffff"),
               budget=10_000_000, rep=3, ticket=34, objective="top_half", fans=30000, nick="Pericos"),
    897:  dict(name="RC Deportivo", short="DEP", full="Real Club Deportivo de La Coruña", founded=1906,
               kit=dict(pattern="stripes", primary="#2563eb", secondary="#ffffff", number="#ffffff"),
               budget=8_000_000, rep=3, ticket=32, objective="survival", fans=31000, nick="Turcos", promoted=True),
    630:  dict(name="Racing de Santander", short="RAC", full="Real Racing Club de Santander", founded=1913,
               kit=dict(pattern="solid", primary="#ffffff", secondary="#15803d", number="#15803d"),
               budget=6_000_000, rep=2, ticket=30, objective="survival", fans=17000, nick="Racinguistas", promoted=True),
    367:  dict(name="Rayo Vallecano", short="RAY", full="Rayo Vallecano de Madrid", founded=1924,
               kit=dict(pattern="sash", primary="#ffffff", secondary="#ef4444", number="#111111"),
               budget=8_000_000, rep=3, ticket=30, objective="survival", fans=12000, nick="Franjirrojos"),
    3709: dict(name="Getafe CF", short="GET", full="Getafe Club de Fútbol", founded=1983,
               kit=dict(pattern="solid", primary="#2563eb", secondary="#2563eb", number="#ffffff"),
               budget=6_000_000, rep=3, ticket=28, objective="survival", fans=14000, nick="Azulones"),
    3368: dict(name="Levante UD", short="LEV", full="Levante Unión Deportiva", founded=1909,
               kit=dict(pattern="stripes", primary="#1e3a8a", secondary="#9f1239", number="#facc15"),
               budget=5_000_000, rep=2, ticket=28, objective="survival", fans=20000, nick="Granotas"),
    331:  dict(name="CA Osasuna", short="OSA", full="Club Atlético Osasuna", founded=1920,
               kit=dict(pattern="solid", primary="#b91c1c", secondary="#1e3a8a", number="#ffffff"),
               budget=8_000_000, rep=3, ticket=34, objective="survival", fans=21000, nick="Rojillos"),
    1531: dict(name="Elche CF", short="ELC", full="Elche Club de Fútbol", founded=1923,
               kit=dict(pattern="hoops", primary="#ffffff", secondary="#16a34a", number="#15803d"),
               budget=6_000_000, rep=2, ticket=28, objective="survival", fans=24000, nick="Franjiverdes"),
    1108: dict(name="Deportivo Alavés", short="ALA", full="Deportivo Alavés", founded=1921,
               kit=dict(pattern="stripes", primary="#1d4ed8", secondary="#ffffff", number="#ffffff"),
               budget=6_000_000, rep=2, ticket=30, objective="survival", fans=16000, nick="Babazorros"),
    1084: dict(name="Málaga CF", short="MAL", full="Málaga Club de Fútbol", founded=1994,
               kit=dict(pattern="stripes", primary="#3b82f6", secondary="#ffffff", number="#ffffff"),
               budget=5_000_000, rep=3, ticket=30, objective="survival", fans=25000, nick="Boquerones", promoted=True),
}
# Wage scale (million € per season for an 80-OVR first-team player)
WAGE_SCALE = {418: 9.0, 131: 8.0, 13: 5.6, 1050: 3.0, 681: 2.6, 150: 2.6, 621: 2.8, 940: 1.7, 368: 2.3,
              1049: 2.1, 714: 1.4, 897: 1.1, 630: 0.95, 367: 1.2, 3709: 1.3, 3368: 1.0, 331: 1.3, 1531: 1.0,
              1108: 1.15, 1084: 0.95}

POS_MAP = {
    "Portero": "PO", "Defensa central": "CT", "Lateral izquierdo": "LI", "Lateral derecho": "LD",
    "Pivote": "MCD", "Mediocentro": "MC", "Mediapunta": "MP", "Extremo izquierdo": "EI",
    "Extremo derecho": "ED", "Delantero centro": "DC", "Segundo delantero": "SD",
    "Interior izquierdo": "MI", "Interior derecho": "MD",
}
POS_FALLBACK_TR = {"Kaleci": "PO", "Stoper": "CT", "Sol Bek": "LI", "Sağ Bek": "LD", "Ön Libero": "MCD",
                   "Merkez Orta Saha": "MC", "On Numara": "MP", "Sol Kanat": "EI", "Sağ Kanat": "ED",
                   "Santrafor": "DC", "Forvet Arkası": "SD"}
# Typical secondary positions per primary position
SECONDARY = {"CT": ["LD"], "LI": ["MI"], "LD": ["MD"], "MCD": ["MC", "CT"], "MC": ["MCD", "MP"],
             "MP": ["MC", "SD"], "EI": ["MI", "ED"], "ED": ["MD", "EI"], "DC": ["SD"], "SD": ["DC", "MP"], "PO": []}

COUNTRY = {
    "Albania": ("Albania", "al"), "Alemania": ("Alemania", "de"), "Angola": ("Angola", "ao"),
    "Argelia": ("Argelia", "dz"), "Argentina": ("Argentina", "ar"), "Aruba": ("Aruba", "aw"),
    "Australia": ("Australia", "au"), "Austria": ("Austria", "at"), "Benín": ("Benín", "bj"),
    "Brasil": ("Brasil", "br"), "Bélgica": ("Bélgica", "be"), "Cabo Verde": ("Cabo Verde", "cv"),
    "Camerún": ("Camerún", "cm"), "Canadá": ("Canadá", "ca"), "Chile": ("Chile", "cl"),
    "Colombia": ("Colombia", "co"), "Corea del Sur": ("Corea del Sur", "kr"), "Croacia": ("Croacia", "hr"),
    "Cuba": ("Cuba", "cu"), "Curacao": ("Curazao", "cw"), "Côte d’Ivoire": ("Costa de Marfil", "ci"),
    "Dinamarca": ("Dinamarca", "dk"), "Egipto": ("Egipto", "eg"), "Eslovaquia": ("Eslovaquia", "sk"),
    "Eslovenia": ("Eslovenia", "si"), "España": ("España", "es"), "Estados Unidos": ("Estados Unidos", "us"),
    "Finlandia": ("Finlandia", "fi"), "Francia": ("Francia", "fr"), "Gabón": ("Gabón", "ga"),
    "Georgia": ("Georgia", "ge"), "Ghana": ("Ghana", "gh"), "Grecia": ("Grecia", "gr"),
    "Guadalupe": ("Guadalupe", "gp"), "Guinea": ("Guinea", "gn"), "Guinea-Bisáu": ("Guinea-Bisáu", "gw"),
    "Haití": ("Haití", "ht"), "Hungría": ("Hungría", "hu"), "Indonesia": ("Indonesia", "id"),
    "Irlanda": ("Irlanda", "ie"), "Islandia": ("Islandia", "is"), "Israel": ("Israel", "il"),
    "Italia": ("Italia", "it"), "Jamaica": ("Jamaica", "jm"), "Japón": ("Japón", "jp"), "Kenia": ("Kenia", "ke"),
    "Kongo": ("Congo", "cg"), "Lituania": ("Lituania", "lt"), "Macedonia del Norte": ("Macedonia del Norte", "mk"),
    "Malasia": ("Malasia", "my"), "Mali": ("Malí", "ml"), "Marruecos": ("Marruecos", "ma"), "México": ("México", "mx"),
    "Nigeria": ("Nigeria", "ng"), "Noruega": ("Noruega", "no"), "Países Bajos": ("Países Bajos", "nl"),
    "Polonia": ("Polonia", "pl"), "Portugal": ("Portugal", "pt"), "Reino Unido": ("Inglaterra", "gb-eng"),
    "República Democrática del Congo": ("RD Congo", "cd"), "República Dominicana": ("Rep. Dominicana", "do"),
    "Rumanía": ("Rumanía", "ro"), "Rusia": ("Rusia", "ru"), "Santo Tomé y Príncipe": ("Santo Tomé y Príncipe", "st"),
    "Senegal": ("Senegal", "sn"), "Serbia": ("Serbia", "rs"), "Sierra Leona": ("Sierra Leona", "sl"),
    "Siria": ("Siria", "sy"), "Suecia": ("Suecia", "se"), "Suiza": ("Suiza", "ch"), "Togo": ("Togo", "tg"),
    "Turquía": ("Turquía", "tr"), "Ucrania": ("Ucrania", "ua"), "Uruguay": ("Uruguay", "uy"),
    "Venezuela": ("Venezuela", "ve"), "Çek Cumhuriyeti": ("Chequia", "cz"),
}
SCOTS = {"Robbie Ure"}

# Manual rating overrides for well-known players whose market value under/over-states
# their current level (veterans, goalkeepers, injury-depressed values ...)
OVR_OVERRIDE = {
    "Kylian Mbappé": 91, "Lamine Yamal": 90, "Jude Bellingham": 89, "Vinicius Junior": 88, "Pedri": 89,
    "Federico Valverde": 88, "Rodri": 89, "Thibaut Courtois": 89, "Jan Oblak": 87, "Raphinha": 87,
    "Julián Álvarez": 87, "Antonio Rüdiger": 83, "Bernardo Silva": 85, "Frenkie de Jong": 85,
    "Trent Alexander-Arnold": 86, "Aurélien Tchouaméni": 85, "Dani Olmo": 84, "Jules Koundé": 85,
    "Joan García": 85, "Unai Simón": 85, "Koke": 80, "Iago Aspas": 79, "Isco": 81, "Nico Williams": 85,
    "Marc Cucurella": 84, "Ibrahima Konaté": 85, "Éder Militão": 83, "Arda Güler": 85, "Yan Diomande": 84,
    "Pau Cubarsí": 85, "Fermín López": 84, "Anthony Gordon": 85, "Cristian Romero": 85, "Alejandro Grimaldo": 84,
    "Mikel Oyarzabal": 83, "Takefusa Kubo": 82, "Alberto Moleiro": 83, "Gerard Moreno": 78, "Ante Budimir": 77,
    "Aymeric Laporte": 81, "Iñaki Williams": 79, "Antony": 82, "Giovani Lo Celso": 80, "Manuel Neuer": 86,
    "Andriy Lunin": 81, "Álex Remiro": 82, "Dávid Hancko": 83, "Morten Hjulmand": 84, "Pablo Barrios": 83,
    "Ademola Lookman": 84, "Robin Le Normand": 81, "Alexander Sørloth": 81, "Marcos Llorente": 82,
    "Rodrygo": 84, "Eduardo Camavinga": 84, "Dean Huijsen": 83, "Álvaro Carreras": 82, "Brahim Díaz": 81,
    "Gavi": 82, "Alejandro Balde": 82, "Eric García": 82, "Karim Adeyemi": 82, "Gabriel Jesus": 80,
    "Wojciech Szczęsny": 80, "João Cancelo": 81, "Denzel Dumfries": 81, "Endrick": 79, "Carlos Espí": 78,
    "Thomas Lemar": 75, "Pierre-Emerick Aubameyang": 76, "Adama Traoré": 75, "Sergio Canales": 77,
    "Marcos Alonso": 74, "Borja Iglesias": 76, "Dani Carvajal": 79, "Daniel Carvajal": 79, "Péter Gulácsi": 78,
    "Mathew Ryan": 76, "Jens Cajuste": 75, "Harvey Elliott": 79, "Dani Ceballos": 79, "Pablo Fornals": 79,
    "Cucho Hernández": 79, "Abde Ezzalzouli": 81, "Natan": 80, "Ayoze Pérez": 79, "Pape Gueye": 81,
    "Georges Mikautadze": 81, "Renato Veiga": 80, "Oihan Sancet": 82, "Dani Vivian": 81, "Mikel Jauregizar": 80,
    "Orri Óskarsson": 78, "Javi Guerra": 80, "Rubén Vargas": 78, "Youssouf Fofana": 79,
}


def money(v):
    if not v or v in ("-", "—"):
        return 0
    v = v.replace("€", "").strip()
    mult = 1
    if v.endswith("bn"):
        mult, v = 1e9, v[:-2]
    elif v.endswith("m"):
        mult, v = 1e6, v[:-1]
    elif v.endswith("k"):
        mult, v = 1e3, v[:-1]
    return int(float(v) * mult)


def age_factor(age):
    table = {15: 3.2, 16: 3.0, 17: 2.7, 18: 2.5, 19: 2.25, 20: 2.0, 21: 1.75, 22: 1.55, 23: 1.4, 24: 1.25,
             25: 1.12, 26: 1.05, 27: 1.0, 28: 1.0, 29: 0.9, 30: 0.78, 31: 0.65, 32: 0.53, 33: 0.42,
             34: 0.33, 35: 0.26, 36: 0.2, 37: 0.17, 38: 0.15, 39: 0.13, 40: 0.12}
    return table.get(age, 0.12 if age > 40 else 3.2)


def estimate_ovr(value, age, pos):
    v = max(value, 50_000) / 1e6
    gk = 0.6 if pos == "PO" else 1.0
    base = v / (age_factor(age) * gk)
    ovr = 68 + math.log(base) / 0.235
    return ovr


def potential(ovr, age):
    if age <= 18:
        g = random.randint(9, 15)
    elif age <= 20:
        g = random.randint(6, 12)
    elif age <= 22:
        g = random.randint(4, 8)
    elif age <= 24:
        g = random.randint(2, 5)
    elif age <= 27:
        g = random.randint(0, 2)
    else:
        g = 0
    top = min(95, ovr + g)
    spread = 0 if g == 0 else random.randint(2, 4)
    return [max(ovr, top - spread), top]


def short_name(full):
    special = {"Vinicius Junior": "Vinícius Jr.", "Luiz Júnior": "Luiz Júnior", "Kang-in Lee": "Kang-in Lee",
               "Trent Alexander-Arnold": "Alexander-Arnold", "Iñigo Ruiz de Galarreta": "R. de Galarreta",
               "Pierre-Emerick Aubameyang": "Aubameyang", "José María Giménez": "Giménez",
               "Urko González de Zárate": "Urko González", "Juan Carlos Arana": "Arana",
               "Íñigo Sainz-Maza": "Sainz-Maza", "Jon Ander Olasagasti": "Olasagasti",
               "Gnangoro Bouare": "Bouare", "Facundo Bernal": "F. Bernal", "Jean Ives Valou": "Valou",
               "Ángel Ortiz": "Á. Ortiz", "Pablo García": "Pablo García", "Pablo Marín": "Pablo Marín",
               "Iván Martín": "Iván Martín", "Andrés Martín": "Andrés Martín", "Aarón Martín": "Aarón Martín",
               "Mario Martín": "Mario Martín", "Sergio Gómez": "Sergio Gómez", "Carlos Romero": "C. Romero",
               "Cristian Romero": "Cuti Romero", "Dani Olmo": "Dani Olmo", "Dani Ceballos": "Ceballos",
               "Frenkie de Jong": "De Jong", "Justin de Haas": "De Haas", "Kayne van Oevelen": "Van Oevelen",
               "Jorge de Frutos": "De Frutos", "Romain Del Castillo": "Del Castillo", "Álex Baena": "Baena",
               "Bernardo Silva": "Bernardo", "Gabriel Jesus": "Gabriel Jesus", "Marc Casadó": "Casadó",
               "Dani Vivian": "Vivian", "Unai Simón": "Unai Simón", "Jon Martín": "Jon Martín",
               "Jon Aramburu": "Aramburu", "Rodrigo Riquelme": "Riquelme", "Rodrigo Mendoza": "Mendoza",
               "Joan García": "Joan García", "Eric García": "Eric García", "Raúl García": "Raúl García",
               "Rubén García": "Rubén García", "Víctor García": "Víctor García", "Álvaro García": "Álvaro García",
               "Andrés García": "Andrés García", "Fran García": "Fran García", "Gerard Martín": "Gerard Martín",
               "Mikel Rodriguez": "Mikel Rodríguez", "Miguel Rodríguez": "Miguel Rodríguez",
               "Adrián Rodríguez": "Adrián Rodríguez", "Javi Rodríguez": "Javi Rodríguez",
               "Riki Rodríguez": "Riki", "Rafa Rodríguez": "Rafa Rodríguez", "Guido Rodríguez": "Guido Rodríguez",
               "Hugo González": "Hugo González", "Fran González": "Fran González", "Facundo González": "Facundo González",
               "Fermín López": "Fermín", "Yeremay Hernández": "Yeremay", "Cucho Hernández": "Cucho",
               "Julián Álvarez": "Julián Álvarez", "Giuliano Simeone": "Giuliano", "Ayoze Pérez": "Ayoze",
               "Gerard Moreno": "Gerard Moreno", "Borja Iglesias": "Borja Iglesias", "Iago Aspas": "Aspas",
               "Lamine Yamal": "Lamine Yamal", "Nico Williams": "Nico Williams", "Iñaki Williams": "Iñaki Williams",
               "Isi Palazón": "Isi", "Kike García": "Kike García", "Kike Salas": "Kike Salas", "Peque Fernández": "Peque",
               "Moi Gómez": "Moi Gómez", "Pape Gueye": "Pape Gueye", "Unai López": "Unai López", "Diego López": "Diego López",
               "Brahim Díaz": "Brahim", "Pedro Díaz": "Pedro Díaz", "Julio Díaz": "Julio Díaz", "Dani Raba": "Raba",
               "Javi Guerra": "Javi Guerra", "Hugo Duro": "Hugo Duro", "Toni Martínez": "Toni Martínez",
               "Pablo Martínez": "Pablo Martínez", "Dani Martínez": "Dani Martínez", "Marcos Llorente": "Llorente",
               "Diego Llorente": "Diego Llorente", "José Ángel Carmona": "Carmona", "Valentín Gómez": "Valentín Gómez",
               "Leo Román": "Leo Román", "Miguel Román": "Miguel Román", "Álvaro Valles": "Valles",
               "Abde Ezzalzouli": "Abde", "Abde Rebbach": "Rebbach", "Jon Moncayola": "Moncayola",
               "Rubén Vargas": "Rubén Vargas", "Obed Vargas": "Obed Vargas", "Joaquín Muñoz": "Joaquín Muñoz",
               "Juan Cruz": "Juan Cruz", "Carlos Soler": "Soler", "Carlos Espí": "Espí", "Raúl Asencio": "Asencio",
               "Youssef Enríquez": "Y. Enríquez", "Ramón Enríquez": "R. Enríquez"}
    if full in special:
        return special[full]
    parts = full.split()
    if len(parts) == 1:
        return full
    return " ".join(parts[1:]) if len(" ".join(parts[1:])) <= 13 else parts[-1]


# First-team players registered in the official 2026/27 squads (es.wikipedia, updated
# Sept-Nov 2026) that are missing from the fmag listing. Values are estimates.
EXTRA = {
    1108: [dict(name="Lucas Boyé", pos="Delantero centro", age=30, value="€4.00m", nat="Argentina", dorsal="15", contract="30.06.2029", birth="28.02.1996", height="1,80", foot="Derecho")],
    940: [dict(name="Sebastián Cáceres", pos="Defensa central", age=27, value="€5.00m", nat="Uruguay", dorsal="21", contract="30.06.2030", birth="18.08.1999", height="1,80", foot="Derecho"),
          dict(name="Stefan Bajčetić", pos="Pivote", age=22, value="€5.00m", nat="España / Serbia", dorsal="29", contract="30.06.2029", birth="22.10.2004", height="1,85", foot="Derecho")],
    367: [dict(name="Raúl de Tomás", pos="Delantero centro", age=32, value="€1.50m", nat="España", dorsal=None, contract="30.06.2027", birth="17.10.1994", height="1,80", foot="Derecho")],
    3368: [dict(name="Pablo Cuñat", pos="Portero", age=24, value="€500k", nat="España", dorsal="1", contract="30.06.2027", birth="01.04.2002", height="1,90", foot="Derecho")],
}
for _cid, _lst in EXTRA.items():
    for i, e in enumerate(_lst):
        RAW[str(_cid)].append({
            "name": e["name"], "href": None, "pos": "", "age": str(e["age"]), "value": e["value"],
            "_id": 90_000_000 + _cid * 10 + i,
            "detail": {"birth": e["birth"], "nat": e["nat"], "dorsal": e["dorsal"], "posLong": e["pos"],
                       "contract": e["contract"], "height": e["height"], "foot": e["foot"], "attrs": {}}})


def main():
    clubs_out = []
    all_names = Counter()
    for cid_s, plist in RAW.items():
        cid = int(cid_s)
        meta = CLUBS[cid]
        wiki = WIKI["teams"][str(cid)]
        players = []
        used_numbers = set()
        for p in plist:
            det = p["detail"] or {}
            if p.get("_id"):
                tmid = p["_id"]
            else:
                code = p["href"].split("_")[-1]
                tmid = int(base64.b64decode(code + "=" * (-len(code) % 4)).decode())
            pos = POS_MAP.get(det.get("posLong") or "", POS_FALLBACK_TR.get(p["pos"], "MC"))
            age = int(p["age"]) if p["age"].isdigit() else 25
            value = money(p["value"])
            if value == 0:
                value = 1_500_000
            ovr = OVR_OVERRIDE.get(p["name"])
            if ovr is None:
                ovr = estimate_ovr(value, age, pos)
                # small nudge from the real average match rating (fmag/Sofascore-like)
                ar = det.get("avgRating")
                if ar:
                    ovr += max(-1.5, min(1.5, (ar - 6.85) * 4))
                ovr = int(round(max(56, min(90, ovr))))
            pot = potential(ovr, age)
            # nationality
            nats = [n.strip() for n in (det.get("nat") or "España").split(" / ")]
            prim = COUNTRY.get(nats[0], (nats[0], "es"))
            if p["name"] in SCOTS:
                prim = ("Escocia", "gb-sct")
            second = COUNTRY.get(nats[1]) if len(nats) > 1 else None
            # contract
            con = det.get("contract")
            if con:
                cyear = int(con.split(".")[-1])
            else:
                cyear = 2027 if age >= 30 else 2028
            # birth date ISO
            b = det.get("birth")
            birth = None
            if b and re.match(r"\d{2}\.\d{2}\.\d{4}", b):
                dd, mm, yy = b.split(".")
                birth = f"{yy}-{mm}-{dd}"
            else:
                birth = f"{2026 - age}-01-01"
            h = det.get("height")
            height = int(round(float(h.replace(",", ".")) * 100)) if h else None
            foot = {"Izquierdo": "Izquierdo", "Derecho": "Derecho", "Ambidiestro": "Ambidiestro"}.get(det.get("foot") or "", "Derecho")
            # wage estimate (€/season)
            scale = WAGE_SCALE[cid]
            wage = scale * 1e6 * math.exp((ovr - 80) * 0.12)
            if age <= 21:
                wage *= 0.45
            elif age <= 23:
                wage *= 0.75
            if age >= 31:
                wage *= 1.15
            wage = max(wage, 210_000)
            wage = int(round(wage / 10_000) * 10_000)
            # attributes (ATA, TEC, TAC, DEF, CRE) -> scaled around OVR keeping the real profile
            fa = det.get("attrs") or {}
            prof = {"PO": dict(ATA=20, TEC=45, TAC=70, DEF=60, CRE=35), "CT": dict(ATA=35, TEC=50, TAC=68, DEF=80, CRE=40),
                    "LI": dict(ATA=55, TEC=62, TAC=64, DEF=70, CRE=55), "LD": dict(ATA=55, TEC=62, TAC=64, DEF=70, CRE=55),
                    "MCD": dict(ATA=45, TEC=66, TAC=75, DEF=72, CRE=58), "MC": dict(ATA=58, TEC=72, TAC=70, DEF=58, CRE=70),
                    "MP": dict(ATA=70, TEC=80, TAC=62, DEF=40, CRE=80), "EI": dict(ATA=75, TEC=78, TAC=55, DEF=35, CRE=72),
                    "ED": dict(ATA=75, TEC=78, TAC=55, DEF=35, CRE=72), "DC": dict(ATA=82, TEC=68, TAC=58, DEF=30, CRE=58),
                    "SD": dict(ATA=78, TEC=74, TAC=58, DEF=32, CRE=70)}[pos]
            src = {"ATA": fa.get("ATA"), "TEC": fa.get("TEC"), "TAC": fa.get("TÁC"), "DEF": fa.get("DEF"), "CRE": fa.get("CRE")}
            base = {k: (src[k] if src[k] is not None else prof[k]) for k in prof}
            mean_top = sorted(base.values(), reverse=True)[:3]
            shift = ovr - sum(mean_top) / 3
            attrs = {k: int(max(15, min(97, round(v + shift + random.uniform(-2, 2))))) for k, v in base.items()}
            num = det.get("dorsal")
            num = int(num) if num and num.isdigit() else None
            if num in used_numbers:
                num = None
            if num:
                used_numbers.add(num)
            ls = det.get("lastSeason")
            players.append(dict(
                id=tmid, name=p["name"], short=short_name(p["name"]), pos=pos, sec=SECONDARY.get(pos, []),
                num=num, birth=birth, age=age, nat=prim[0], flag=prim[1],
                nat2=second[0] if second else None, flag2=second[1] if second else None,
                height=height, foot=foot, value=value, wage=wage, contract=cyear, ovr=ovr, pot=pot,
                attrs=attrs, last=ls, avg=det.get("avgRating")))
            all_names[p["name"]] += 1
        # assign free dorsals
        for pl in players:
            if not pl["num"]:
                n = 13 if pl["pos"] == "PO" else 26
                while n in used_numbers:
                    n += 1
                pl["num"] = n
                used_numbers.add(n)
        # disambiguate short names inside a squad
        sc = Counter(pl["short"] for pl in players)
        for pl in players:
            if sc[pl["short"]] > 1:
                first = pl["name"].split()[0]
                pl["short"] = f"{first[0]}. {pl['short']}"
        players.sort(key=lambda x: (["PO", "LD", "CT", "LI", "MCD", "MC", "MI", "MD", "MP", "ED", "EI", "SD", "DC"].index(x["pos"]), -x["ovr"]))
        wage_bill = sum(pl["wage"] for pl in players)
        squad_value = sum(pl["value"] for pl in players)
        stadium = wiki["stadium"]
        if cid == 150:
            stadium = "La Cartuja"
        club = dict(id=cid, name=meta["name"], short=meta["short"], full=meta["full"], founded=meta["founded"],
                    nick=meta["nick"], city=wiki["city"], stadium=stadium, capacity=wiki["capacity"],
                    captain=wiki["captain"], kitMaker=wiki["kitMaker"], sponsor=wiki["sponsor"],
                    kit=meta["kit"], budget=meta["budget"], wageBill=wage_bill,
                    wageBudget=int(round((wage_bill + max(1.5e6, wage_bill * 0.18)) / 1e5) * 1e5), squadValue=squad_value,
                    rep=meta["rep"], ticket=meta["ticket"], objective=meta["objective"], fans=meta["fans"],
                    promoted=meta.get("promoted", False), players=players)
        clubs_out.append(club)

    # fixtures with a single game date per matchday (most common date)
    fx = WIKI["fixtures"]
    md_dates = {}
    for md in range(1, 39):
        ds = Counter(f["date"] for f in fx if f["md"] == md and f["date"])
        best = sorted(ds.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        md_dates[md] = best
    # calendario real (jornadas y emparejamientos); los resultados ya no se usan: el juego empieza siempre el 10 de agosto
    fixtures = [dict(md=f["md"], h=f["home"], a=f["away"]) for f in fx]
    os.makedirs(f"{ROOT}/src/data", exist_ok=True)
    json.dump(clubs_out, open(f"{ROOT}/src/data/clubs.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"dates": md_dates, "fixtures": fixtures}, open(f"{ROOT}/src/data/fixtures.json", "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    # report
    for c in clubs_out:
        top = sorted(c["players"], key=lambda x: -x["ovr"])[:16]
        avg11 = sum(x["ovr"] for x in top[:11]) / 11
        print(f"{c['short']} {c['name']:<22} n={len(c['players'])} avg11={avg11:.1f} wage={c['wageBill']/1e6:.0f}M value={c['squadValue']/1e6:.0f}M")
        print("   ", ", ".join(f"{x['short']}({x['pos']},{x['ovr']})" for x in top[:14]))
    flags = sorted({p["flag"] for c in clubs_out for p in c["players"]} | {p["flag2"] for c in clubs_out for p in c["players"] if p["flag2"]})
    json.dump(flags, open(f"{ROOT}/scripts/flags_needed.json", "w"))
    print(len(flags), "flags")


if __name__ == "__main__":
    main()
