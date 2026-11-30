"""Descarga equipos, plantillas y clasificaciones de las ligas del «Mundo» desde la API pública de ESPN.

Salida:
  /tmp/world_cache/{slug}.json  (por liga, compacto)
  scripts/world_raw.json         (todas las ligas juntas)

Uso: python3 scripts/fetch_world.py [slug ...]
"""
import json, os, sys, time, re, concurrent.futures as cf
import urllib.request, urllib.error

LEAGUES = [
    # Europa
    "eng.1", "eng.2", "eng.3", "eng.4", "eng.5",
    "sco.1", "sco.2", "sco.3", "sco.4", "wal.1",
    "esp.1", "esp.2", "ger.1", "ger.2", "ita.1", "ita.2", "fra.1", "fra.2",
    "por.1", "ned.1", "ned.2", "bel.1", "tur.1", "aut.1", "sui.1", "den.1", "gre.1",
    "nor.1", "swe.1", "isr.1", "cyp.1", "rou.1",
    # América
    "usa.1", "usa.usl.1", "usa.usl.l1", "mex.1", "mex.2",
    "arg.1", "arg.2", "bra.1", "bra.2", "col.1", "chi.1", "per.1", "uru.1", "uru.2",
    "ecu.1", "par.1", "bol.1", "ven.1", "crc.1", "gua.1", "hon.1", "slv.1",
    # Asia
    "jpn.1", "ksa.1", "aus.1", "chn.1", "ind.1", "ind.2", "tha.1", "idn.1", "mys.1",
    # África
    "rsa.1", "nga.1", "gha.1",
]

CACHE = "/tmp/world_cache"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "world_raw.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
SITE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
STAND = "https://site.api.espn.com/apis/v2/sports/soccer"


def get(url, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa
            last = e
            time.sleep(1.2 * (i + 1))
    print("  ! fallo", url, last, file=sys.stderr)
    return None


STAT_KEYS = {
    "appearances": "apps", "subIns": "subs", "totalGoals": "g", "goalAssists": "a",
    "yellowCards": "yc", "redCards": "rc", "saves": "sv", "goalsConceded": "gc", "shotsOnTarget": "sot",
}


def compact_athlete(a):
    st = {}
    try:
        for cat in a.get("statistics", {}).get("splits", {}).get("categories", []):
            for s in cat.get("stats", []):
                k = STAT_KEYS.get(s.get("name"))
                if k and s.get("value") is not None:
                    st[k] = int(s["value"])
    except Exception:  # noqa
        pass
    flag = (a.get("flag") or {})
    dob = (a.get("dateOfBirth") or "")[:10]
    pos = a.get("position") or {}
    return {
        "id": a.get("id"),
        "name": a.get("displayName"),
        "short": a.get("shortName"),
        "first": a.get("firstName"),
        "last": a.get("lastName"),
        "age": a.get("age"),
        "dob": dob,
        "num": a.get("jersey"),
        "pos": pos.get("abbreviation"),
        "posName": pos.get("name"),
        "nat": a.get("citizenship"),
        "flag": flag.get("href"),
        "flagAlt": flag.get("alt"),
        "h": a.get("height"),
        "w": a.get("weight"),
        "inj": bool(a.get("injuries")),
        "st": st,
    }


def fetch_league(slug):
    path = os.path.join(CACHE, slug.replace("/", "_") + ".json")
    if os.path.exists(path):
        return json.load(open(path))
    d = get(f"{SITE}/{slug}/teams")
    if not d:
        return None
    lg = d["sports"][0]["leagues"][0]
    teams = []
    for t in lg.get("teams", []):
        t = t["team"]
        logo = (t.get("logos") or [{}])[0].get("href")
        teams.append({
            "id": t["id"], "name": t.get("displayName"), "short": t.get("shortDisplayName"),
            "abbr": t.get("abbreviation"), "loc": t.get("location"), "color": t.get("color"),
            "alt": t.get("alternateColor"), "logo": logo,
        })

    def roster(t):
        r = get(f"{SITE}/{slug}/teams/{t['id']}/roster")
        if not r:
            return t["id"], [], None
        season = (r.get("season") or {}).get("displayName") or (r.get("season") or {}).get("year")
        return t["id"], [compact_athlete(a) for a in r.get("athletes", [])], season

    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(roster, teams))
    by = {tid: (ath, season) for tid, ath, season in res}
    for t in teams:
        t["players"], t["season"] = by.get(t["id"], ([], None))

    stand = get(f"{STAND}/{slug}/standings")
    table = []
    if stand:
        groups = stand.get("children") or [stand]
        for g in groups:
            entries = (g.get("standings") or {}).get("entries", [])
            for e in entries:
                s = {x["name"]: x.get("value") for x in e.get("stats", [])}
                table.append({
                    "team": e["team"]["id"], "group": g.get("name"), "rank": s.get("rank"),
                    "pj": s.get("gamesPlayed"), "w": s.get("wins"), "d": s.get("ties"), "l": s.get("losses"),
                    "gf": s.get("pointsFor"), "ga": s.get("pointsAgainst"), "pts": s.get("points"),
                })
    out = {"slug": slug, "name": lg.get("name"), "abbr": lg.get("abbreviation"), "teams": teams, "table": table,
           "standSeason": ((stand or {}).get("seasons") or [{}])[0].get("displayName") if stand else None}
    json.dump(out, open(path, "w"), ensure_ascii=False)
    return out


def main():
    os.makedirs(CACHE, exist_ok=True)
    slugs = sys.argv[1:] or LEAGUES
    allout = {}
    if os.path.exists(OUT):
        try:
            allout = json.load(open(OUT))
        except Exception:  # noqa
            allout = {}
    for slug in slugs:
        t0 = time.time()
        lg = fetch_league(slug)
        if not lg:
            print(f"{slug}: SIN DATOS", flush=True)
            continue
        n = sum(len(t["players"]) for t in lg["teams"])
        print(f"{slug}: {len(lg['teams'])} equipos, {n} jugadores, tabla {len(lg['table'])} ({time.time()-t0:.1f}s)", flush=True)
        allout[slug] = lg
    json.dump(allout, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("OK", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
