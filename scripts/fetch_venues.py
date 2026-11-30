"""Estadio y ciudad de cada club (partidos como local del calendario ESPN).
Salida: scripts/world_venues.json  {teamId: {"venue": str, "city": str, "country": str}}
"""
import json, os, sys, time, collections, concurrent.futures as cf, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "world_raw.json")
OUT = os.path.join(HERE, "world_venues.json")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def get(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:  # noqa
            time.sleep(1 + i)
    return None


def main():
    raw = json.load(open(RAW))
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    jobs = []
    for slug, lg in raw.items():
        for t in lg["teams"]:
            if t["id"] not in out and t["players"]:
                jobs.append((slug, t["id"]))

    def one(job):
        slug, tid = job
        d = get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams/{tid}/schedule")
        if not d:
            return tid, None
        venues = collections.Counter()
        info = {}
        for e in d.get("events", []):
            c = (e.get("competitions") or [{}])[0]
            home = next((x for x in c.get("competitors", []) if x.get("homeAway") == "home"), None)
            v = c.get("venue") or {}
            if home and str(home.get("team", {}).get("id")) == str(tid) and v.get("fullName"):
                venues[v["fullName"]] += 1
                info[v["fullName"]] = v.get("address") or {}
        if not venues:
            return tid, None
        name = venues.most_common(1)[0][0]
        addr = info.get(name, {})
        return tid, {"venue": name, "city": addr.get("city"), "country": addr.get("country")}

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for i, (tid, v) in enumerate(ex.map(one, jobs)):
            if v:
                out[tid] = v
            if i % 100 == 0:
                print(i, "/", len(jobs), flush=True)
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=0)
    print("OK", len(out), "estadios")


if __name__ == "__main__":
    main()
