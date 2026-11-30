"""Descarga las páginas de liga de fmag.tr (una por liga) y extrae, por club, los jugadores con
posición detallada, edad, valor de mercado e id de Transfermarkt.

Salida: scripts/fmag_leagues.json  {slug: [{id (TM), name, players:[{name, tm, pos, age, value}]}]}
"""
import base64, json, os, re, sys, time, urllib.request
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
LEAGUES = {
    "eng.1": "premier-league", "esp.1": "la-liga", "ger.1": "bundesliga", "ita.1": "serie-a",
    "fra.1": "ligue-1", "por.1": "primeira-liga", "ned.1": "eredivisie", "tur.1": "super-lig",
}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fmag_leagues.json")


def fetch(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa
            print("retry", url, e, file=sys.stderr)
            time.sleep(2 * (i + 1))
    return None


def money(s):
    s = (s or "").replace("€", "").strip().lower()
    m = re.match(r"([\d.,]+)\s*(bn|m|k)?", s)
    if not m:
        return 0
    v = float(m.group(1).replace(",", ""))
    mult = {"bn": 1e9, "m": 1e6, "k": 1e3}.get(m.group(2) or "", 1)
    return int(round(v * mult))


def tm_id(href):
    b = href.rsplit("_", 1)[-1]
    b += "=" * (-len(b) % 4)
    try:
        return int(base64.b64decode(b).decode())
    except Exception:  # noqa
        return None


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    clubs = []
    for div in soup.select('div[id^="kulup-"]'):
        cid = int(div["id"].split("-")[1])
        a = div.select_one("h3 a")
        name = re.sub(r"^Plantilla del?\s+", "", a.get_text(strip=True)) if a else str(cid)
        players = []
        for tr in div.select("tbody tr"):
            tds = tr.find_all("td")
            if len(tds) < 4:
                continue
            pa = tds[0].find("a")
            players.append({
                "name": tds[0].get_text(strip=True),
                "tm": tm_id(pa["href"]) if pa else None,
                "pos": tds[1].get_text(strip=True),
                "age": int(tds[2].get_text(strip=True) or 0),
                "value": money(tds[3].get_text(strip=True)),
            })
        clubs.append({"id": cid, "name": name, "players": players})
    return clubs


def main():
    out = {}
    for slug, path in LEAGUES.items():
        html = fetch(f"https://fmag.tr/es/lig/{path}")
        if not html:
            print(slug, "SIN DATOS")
            continue
        clubs = parse(html)
        out[slug] = clubs
        print(slug, len(clubs), "clubes", sum(len(c["players"]) for c in clubs), "jugadores", flush=True)
        time.sleep(1)
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("OK", OUT)


if __name__ == "__main__":
    main()
