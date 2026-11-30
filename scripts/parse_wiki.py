"""Parse es.wikipedia 'Primera División de España 2026-27' into JSON:
   teams table (coach, captain, stadium, capacity, kit maker, sponsor) and the
   official 38-matchday calendar (with real results already played).
Input : /tmp/vfc_inspect/wiki_laliga.html
Output: scripts/wiki_league.json
"""
import json, re
from bs4 import BeautifulSoup

SRC = "/tmp/vfc_inspect/wiki_laliga.html"
OUT = "/home/user/mister-fc/scripts/wiki_league.json"

NAME_TO_ID = [
    ("Alavés", 1108), ("Athletic", 621), ("Atlético", 13), ("Barcelona", 131),
    ("Celta", 940), ("Deportivo de A Coruña", 897), ("Coruña", 897), ("Deportivo", 897), ("Elche", 1531),
    ("Espanyol", 714), ("Getafe", 3709), ("Levante", 3368), ("Málaga", 1084),
    ("Osasuna", 331), ("Racing", 630), ("Rayo", 367), ("Betis", 150),
    ("Real Madrid", 418), ("Real Sociedad", 681), ("Sevilla", 368),
    ("Valencia", 1049), ("Villarreal", 1050),
]
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
          "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def team_id(name):
    # 'Deportivo Alavés' must map to Alavés, not Deportivo de A Coruña
    for key, tid in NAME_TO_ID:
        if key in name:
            return tid
    raise ValueError(name)


def clean(t):
    return re.sub(r"\s*\[\s*[^\]]*\]", "", t).strip()


def main():
    soup = BeautifulSoup(open(SRC, encoding="utf-8").read(), "html.parser")
    tables = soup.select("table.wikitable")
    teams = {}
    for tr in tables[3].find_all("tr")[1:]:
        c = [clean(x.get_text(" ", strip=True)) for x in tr.find_all(["th", "td"])]
        if len(c) < 8:
            continue
        tid = team_id(c[0])
        teams[tid] = {"wikiName": c[0], "city": c[1], "coach": c[2], "captain": c[3], "stadium": c[4],
                      "capacity": int(re.sub(r"\D", "", c[5]) or 0), "kitMaker": c[6], "sponsor": c[7]}
    fixtures = []
    for t in tables:
        rows = t.find_all("tr")
        if not rows:
            continue
        head = rows[0].get_text(" ", strip=True)
        m = re.match(r"Jornada (\d+)$", head)
        if not m:
            continue
        md = int(m.group(1))
        last_date = None
        for tr in rows[2:]:
            cells = [x.get_text(" ", strip=True) for x in tr.find_all(["th", "td"])]
            if len(cells) < 3:
                continue
            home, res, away = cells[0], cells[1], cells[2]
            row_text = " ".join(cells)
            dm = re.search(r"(\d{1,2}) de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)", row_text)
            if dm:
                d, mo = int(dm.group(1)), MONTHS[dm.group(2)]
                y = 2026 if mo >= 7 else 2027
                last_date = f"{y}-{mo:02d}-{d:02d}"
            sm = re.match(r"(\d+)\s*[–-]\s*(\d+)", res)
            fixtures.append({
                "md": md, "home": team_id(home), "away": team_id(away), "date": last_date,
                "real": [int(sm.group(1)), int(sm.group(2))] if sm else None,
            })
    def leaders(t):
        out = []
        for tr in t.find_all("tr")[1:]:
            c = [x.get_text(" ", strip=True) for x in tr.find_all(["th", "td"])]
            if len(c) >= 5 and c[3].isdigit():
                out.append({"name": c[1], "club": team_id(c[2]), "n": int(c[3]), "apps": int(c[4]) if c[4].isdigit() else None})
        return out
    scorers, assists = [], []
    for t in tables:
        hdr = t.find("tr").get_text(" ", strip=True) if t.find("tr") else ""
        if hdr.startswith("Pos. Jugador Equipo Goles"):
            scorers = leaders(t)
        elif hdr.startswith("Pos. Jugador Equipo Asist"):
            assists = leaders(t)
    print("scorers", len(scorers), "assists", len(assists))
    json.dump({"teams": teams, "fixtures": fixtures, "scorers": scorers, "assists": assists}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(teams), "teams;", len(fixtures), "fixtures")
    # sanity: every team plays 38 games, 19 home
    from collections import Counter
    h = Counter(f["home"] for f in fixtures); a = Counter(f["away"] for f in fixtures)
    print("home counts", set(h.values()), "away counts", set(a.values()))
    mds = Counter(f["md"] for f in fixtures)
    print("matchdays", len(mds), set(mds.values()))
    print("played", sum(1 for f in fixtures if f["real"]))
    for md in range(1, 39):
        ds = sorted(set(f["date"] for f in fixtures if f["md"] == md and f["date"]))
        print(md, ds[:3], end=" | ")


if __name__ == "__main__":
    main()
