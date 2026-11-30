#!/usr/bin/env python3
"""Recomprime los escudos de src/data/world/crests.json (WebP de 96 px con transparencia) para aligerar el index.html.

WebP con pérdida al 75 % y la transparencia también con pérdida (alpha_quality 35), método 6: a 2× sobre fondo oscuro y
claro no se distingue del original y ocupa un tercio menos (26 MB → ~17 MB de escudos en el index.html). Solo se cambia
un escudo si el resultado es más pequeño; los alias («=id») se dejan tal cual. Se puede ejecutar varias veces: los ya
recomprimidos casi no cambian.
    python3 scripts/compact_crests.py [--quality 75] [--alpha 35]
"""
import argparse, base64, io, json, os, time
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'data', 'world', 'crests.json')

ap = argparse.ArgumentParser()
ap.add_argument('--quality', type=int, default=75)
ap.add_argument('--alpha', type=int, default=35)
args = ap.parse_args()

C = json.load(open(SRC, encoding='utf-8'))
before = os.path.getsize(SRC)
t0 = time.time()
changed = 0
for k, v in list(C.items()):
    if not isinstance(v, str) or not v.startswith('data:image/webp;base64,'):
        continue
    raw = base64.b64decode(v.split(',', 1)[1])
    im = Image.open(io.BytesIO(raw))
    im.load()
    im = im.convert('RGBA')
    b = io.BytesIO()
    im.save(b, 'WEBP', quality=args.quality, alpha_quality=args.alpha, method=6)
    if b.tell() < len(raw) * 0.97:
        C[k] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode('ascii')
        changed += 1
json.dump(C, open(SRC, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
after = os.path.getsize(SRC)
print(f'{changed} escudos recomprimidos de {len(C)} · {before / 1e6:.1f} MB → {after / 1e6:.1f} MB · {time.time() - t0:.0f} s')
