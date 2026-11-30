"""Clubes «invitados»: participantes de competiciones continentales que no están en ninguna liga del
juego (p. ej. Shakhtar, Estrella Roja, Al Sadd, Esperance). Se descargan su plantilla y su estadio
(país) a través del endpoint de la competición en ESPN.

Salida: scripts/world_guests.json
  {"comps": {slug: [teamId,...]}, "teams": {teamId: {..., "players": [...], "venue":..., "country":...}}}
"""
import json, os, sys, time, collections, concurrent.futures as cf, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_world import get, compact_athlete  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "world_raw.json")
OUT = os.path.join(HERE, "world_guests.json")
SITE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
COMPS = [
    "uefa.champions", "uefa.europa", "uefa.europa.conf",
    "uefa.champions_qual", "uefa.europa_qual", "uefa.europa.conf_qual",
    "conmebol.libertadores", "conmebol.sudamericana", "concacaf.champions_cup",
    "afc.champions", "caf.champions", "caf.confed",
]


def main():
    raw = json.load(open(RAW))
    in_league = set()
    for lg in raw.values():
        for t in lg["teams"]:
            if t["players"]:
                in_league.add(t["id"])
    out = json.load(open(OUT)) if os.path.exists(OUT) else {"comps": {}, "teams": {}}
    for slug in COMPS:
        d = get(f"{SITE}/{slug}/teams")
        if not d:
            print(slug, "sin datos")
            continue
        teams = [x["team"] for x in d["sports"][0]["leagues"][0].get("teams", [])]
        out["comps"][slug] = [t["id"] for t in teams]
        for t in teams:
            if t["id"] in in_league or t["id"] in out["teams"]:
                continue
            logo = (t.get("logos") or [{}])[0].get("href")
            out["teams"][t["id"]] = {
                "id": t["id"], "name": t.get("displayName"), "short": t.get("shortDisplayName"),
                "abbr": t.get("abbreviation"), "loc": t.get("location"), "color": t.get("color"),
                "alt": t.get("alternateColor"), "logo": logo, "slug": slug,
            }
        print(slug, len(teams), "equipos", flush=True)

    todo = [t for t in out["teams"].values() if "players" not in t]

    def one(t):
        r = get(f"{SITE}/{t['slug']}/teams/{t['id']}/roster")
        players = [compact_athlete(a) for a in (r or {}).get("athletes", [])]
        s = get(f"{SITE}/{t['slug']}/teams/{t['id']}/schedule")
        venues, info = collections.Counter(), {}
        for e in (s or {}).get("events", []):
            c = (e.get("competitions") or [{}])[0]
            home = next((x for x in c.get("competitors", []) if x.get("homeAway") == "home"), None)
            v = c.get("venue") or {}
            if home and str(home.get("team", {}).get("id")) == str(t["id"]) and v.get("fullName"):
                venues[v["fullName"]] += 1
                info[v["fullName"]] = v.get("address") or {}
        venue = venues.most_common(1)[0][0] if venues else None
        addr = info.get(venue, {}) if venue else {}
        return t["id"], players, venue, addr.get("city"), addr.get("country")

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for i, (tid, players, venue, city, country) in enumerate(ex.map(one, todo)):
            t = out["teams"][tid]
            t["players"], t["venue"], t["city"], t["country"] = players, venue, city, country
            if i % 50 == 0:
                print(i, "/", len(todo), flush=True)
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    n = sum(1 for t in out["teams"].values() if t.get("players"))
    print("OK", len(out["teams"]), "invitados,", n, "con plantilla")


if __name__ == "__main__":
    main()
