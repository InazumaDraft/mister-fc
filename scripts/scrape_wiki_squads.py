"""Scrape the official 2026/27 squads ("Plantilla 2026-27") from each club article on
es.wikipedia (dorsal, nationality, position, name, age, origin club, contract end).
Output: scripts/wiki_squads.json  {clubId: {"updated": str, "players": [...], "loans": [...]}}
"""
import json, re, time, urllib.request, urllib.parse
from bs4 import BeautifulSoup

OUT = "/home/user/mister-fc/scripts/wiki_squads.json"
PAGES = {
    418: "Real_Madrid_Club_de_Fútbol", 131: "Fútbol_Club_Barcelona", 13: "Club_Atlético_de_Madrid",
    1050: "Villarreal_Club_de_Fútbol", 681: "Real_Sociedad_de_Fútbol", 150: "Real_Betis_Balompié",
    621: "Athletic_Club", 940: "Real_Club_Celta_de_Vigo", 368: "Sevilla_Fútbol_Club",
    1049: "Valencia_Club_de_Fútbol", 714: "Reial_Club_Deportiu_Espanyol_de_Barcelona",
    897: "Real_Club_Deportivo_de_La_Coruña", 630: "Real_Racing_Club_de_Santander",
    367: "Rayo_Vallecano_de_Madrid", 3709: "Getafe_Club_de_Fútbol", 3368: "Levante_Unión_Deportiva",
    331: "Club_Atlético_Osasuna", 1531: "Elche_Club_de_Fútbol", 1108: "Deportivo_Alavés",
    1084: "Málaga_Club_de_Fútbol",
}
UA = "Mozilla/5.0 (X11; Linux x86_64) MisterFC-data-builder/1.0"
POS = {"POR": "PO", "DEF": "DF", "MED": "MD", "DEL": "DL"}


def fetch(title):
    url = "https://es.wikipedia.org/wiki/" + urllib.parse.quote(title)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    table = None
    for t in soup.find_all("table"):
        txt = t.get_text(" ", strip=True)
        if "Porteros" in txt and "N.º Nac." in txt[:220] and len(txt) < 20000:
            table = t
            break
    if table is None:
        return None
    upd = re.search(r"Actualizado el ([^P]+?\d{4})", table.get_text(" ", strip=True))
    players, loans = [], []
    section = "squad"
    for tr in table.find_all("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        txt = tr.get_text(" ", strip=True)
        if txt.startswith("Cesiones"):
            section = "loans"
            continue
        if len(cells) < 6:
            continue
        vals = [c.get_text(" ", strip=True) for c in cells]
        # find position cell (POR/DEF/MED/DEL)
        pidx = next((i for i, v in enumerate(vals) if re.fullmatch(r"(\d+\s*)?(POR|DEF|MED|DEL)", v)), None)
        if pidx is None:
            continue
        name_cell = cells[pidx + 1]
        a = name_cell.find("a")
        name = (a.get_text(" ", strip=True) if a else name_cell.get_text(" ", strip=True))
        name = re.sub(r"\s+", " ", name).strip()
        num = vals[0] if vals[0].isdigit() else None
        nat_cell = cells[1] if len(cells) > 1 else None
        nat = None
        if nat_cell is not None:
            sk = nat_cell.select_one(".sortkey")
            img = nat_cell.find("img")
            nat = (sk.get_text(" ", strip=True).replace("!", "").strip() if sk else None) or (img.get("alt") if img else None)
        rest = vals[pidx + 2:]
        age = next((int(re.match(r"(\d+)", v).group(1)) for v in rest if re.match(r"\d+ años", v)), None)
        cont = next((int(v) for v in rest if re.fullmatch(r"20\d\d", v)), None)
        origin = None
        if age is not None:
            ai = next(i for i, v in enumerate(rest) if re.match(r"\d+ años", v))
            if ai + 1 < len(rest):
                origin = rest[ai + 1]
        captain = "Capitán" in str(name_cell) or "(C)" in name_cell.get_text()
        injured = "Lesionado" in str(name_cell)
        pcode = re.search(r"(POR|DEF|MED|DEL)", vals[pidx]).group(1)
        entry = dict(num=int(num) if num else None, nat=nat, pos=POS[pcode], name=name, age=age,
                     origin=origin, contract=cont, captain=captain, injured=injured)
        (players if section == "squad" else loans).append(entry)
    return dict(updated=upd.group(1).strip() if upd else None, players=players, loans=loans)


def main():
    out = {}
    for cid, title in PAGES.items():
        try:
            html = fetch(title)
            res = parse(html)
        except Exception as e:  # noqa
            res = None
            print("ERR", cid, e)
        out[cid] = res
        print(cid, title, None if not res else (res["updated"], len(res["players"]), len(res["loans"])))
        time.sleep(0.4)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
