"""Frecuencias de apellidos y nombres del INE → scripts/ine_names.json (lo usa es_names.py).

Fuente: Instituto Nacional de Estadística, «Apellidos y nombres más frecuentes» (padrón):
  https://www.ine.es/daco/daco42/nombyapel/apellidos_frecuencia.xls   (apellidos con frecuencia ≥ 20: como 1.º y 2.º)
  https://www.ine.es/daco/daco42/nombyapel/nombres_por_edad_media.xls (nombres de hombre con frecuencia ≥ 20)

Uso: python3 scripts/ine_names.py      (descarga a ~/.cache/ine si hace falta y escribe scripts/ine_names.json)
"""
import json
import os
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser("~/.cache/ine")
OUT = os.path.join(HERE, "ine_names.json")
BASE = "https://www.ine.es/daco/daco42/nombyapel/"
FILES = ["apellidos_frecuencia.xls", "nombres_por_edad_media.xls"]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return " ".join("".join(ch for ch in s if not unicodedata.combining(ch)).lower().replace("-", " ").split()).strip(" .'’\"")


def _num(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0          # «..» = dato no publicado (< 5)


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    for f in FILES:
        p = os.path.join(CACHE, f)
        if not os.path.exists(p) or os.path.getsize(p) < 100_000:
            subprocess.run(["curl", "-s", "-L", "-m", "120", "-A", UA, "-o", p, BASE + f], check=True)


def build():
    import xlrd
    fetch()
    sur = {}
    for sh in xlrd.open_workbook(os.path.join(CACHE, FILES[0])).sheets():
        for r in range(5, sh.nrows):
            row = sh.row_values(r)
            k = norm(row[1])
            if k:
                a, b = sur.get(k, (0, 0))
                sur[k] = (a + _num(row[2]), b + _num(row[3]))
    men = {}
    sh = xlrd.open_workbook(os.path.join(CACHE, FILES[1])).sheet_by_name("Hombres")
    for r in range(7, sh.nrows):
        row = sh.row_values(r)
        k = norm(row[1])
        if k:
            men[k] = men.get(k, 0) + _num(row[2])
    data = {"source": "INE, Apellidos y nombres más frecuentes (padrón)", "surnames": {k: list(v) for k, v in sur.items()},
            "men": men}
    with open(OUT, "w") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{OUT}: {len(sur)} apellidos, {len(men)} nombres de hombre, {os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    sys.exit(build())
