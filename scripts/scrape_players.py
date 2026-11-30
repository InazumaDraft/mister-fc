"""Scrape detailed player data (dorsal, nationality, birth date, height, foot,
contract, attributes) from fmag.tr player pages for the 20 LaLiga 2026/27 squads.

Input : /tmp/vfc_inspect/fmag_parsed.json (club list + player hrefs)
Output: scripts/raw_players.json
"""
import json, re, sys, time, concurrent.futures as cf
import urllib.request
from bs4 import BeautifulSoup

BASE = "https://fmag.tr"
SRC = "/tmp/vfc_inspect/fmag_parsed.json"
OUT = "/home/user/mister-fc/scripts/raw_players.json"

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa
            time.sleep(1.5 * (i + 1))
    return None


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    d = {}
    for div in soup.select("dl div"):
        dt, dd = div.find("dt"), div.find("dd")
        if dt and dd:
            d[dt.get_text(strip=True)] = dd.get_text(" ", strip=True)
    text = soup.get_text(" ", strip=True)
    out = {
        "birth": d.get("Fecha de nacimiento"),
        "birthplace": d.get("Lugar de nacimiento"),
        "nat": d.get("Nacionalidad"),
        "dorsal": d.get("Dorsal"),
    }
    m = re.search(r"juega como ([A-Za-zÁÉÍÓÚáéíóúñÑ ]+?) y tiene", text)
    out["posLong"] = m.group(1).strip() if m else None
    m = re.search(r"Contrato vigente hasta el (\d{2}\.\d{2}\.\d{4})", text)
    out["contract"] = m.group(1) if m else None
    m = re.search(r"desde (\d{4})", text)
    out["since"] = m.group(1) if m else None
    m = re.search(r"Altura:? ?(\d,\d{2})", text)
    out["height"] = m.group(1) if m else None
    m = re.search(r"Pie:? ?(Izquierdo|Derecho|Ambidiestro|Ambos)", text)
    out["foot"] = m.group(1) if m else None
    m = re.search(r"Valoración (\d{1,3}) ([A-ZÁÉÍÓÚ]{2,4})", text)
    if m:
        out["fmRating"] = int(m.group(1))
        out["fmPos"] = m.group(2)
    attrs = {}
    for k in ["ATA", "TEC", "TÁC", "DEF", "CRE"]:
        mm = re.search(k + r" (\d{1,3})", text)
        if mm:
            attrs[k] = int(mm.group(1))
    out["attrs"] = attrs
    m = re.search(r"Temporada (\d{4}/\d{4}) de ([^:]+): (\d+) partidos, (\d+) goles y (\d+) asistencias", text)
    if m:
        out["lastSeason"] = {"season": m.group(1), "comp": m.group(2), "apps": int(m.group(3)), "goals": int(m.group(4)), "assists": int(m.group(5))}
    # average match rating in meta description
    meta = soup.find("meta", attrs={"name": "description"})
    if meta:
        mm = re.search(r"Valoración (\d+,\d+)", meta.get("content", ""))
        if mm:
            out["avgRating"] = float(mm.group(1).replace(",", "."))
    og = soup.find("meta", attrs={"property": "og:image"})
    out["img"] = og["content"] if og else None
    return out


def work(item):
    club_id, p = item
    if not p.get("href"):
        return club_id, p, None
    html = fetch(BASE + p["href"])
    if not html:
        return club_id, p, None
    try:
        return club_id, p, parse(html)
    except Exception as e:  # noqa
        return club_id, p, {"error": str(e)}


def main():
    clubs = json.load(open(SRC, encoding="utf-8"))
    items = [(c["id"], p) for c in clubs for p in c["players"]]
    results = {}
    done = 0
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for club_id, p, det in ex.map(work, items):
            results.setdefault(club_id, []).append({**p, "detail": det})
            done += 1
            if done % 50 == 0:
                print("done", done, "/", len(items), flush=True)
    json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    miss = sum(1 for c in results.values() for p in c if not p["detail"])
    print("finished", done, "missing", miss)


if __name__ == "__main__":
    main()
