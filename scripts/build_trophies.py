#!/usr/bin/env python3
"""Ilustraciones de trofeos (scripts/trophy_src/*.webp|png, fondo blanco) → src/assets/trophies/<arte>.webp con transparencia.

El fondo se quita con un relleno desde los bordes (los dibujos llevan contorno oscuro, así que el relleno no entra en el
metal aunque tenga brillos blancos); el borde se suaviza y la imagen se recorta y escala a 240 px de alto.
"""
import os, sys, glob
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'trophy_src')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'src', 'assets', 'trophies')
H = 240


def cutout(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.int16)
    h, w, _ = a.shape
    # distancia al blanco: el fondo es casi blanco y uniforme
    d = (255 - a).max(axis=2)
    bg_like = d < 30
    mask = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if bg_like[y, x] and not mask[y, x]: mask[y, x] = True; q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if bg_like[y, x] and not mask[y, x]: mask[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not mask[ny, nx] and bg_like[ny, nx]:
                mask[ny, nx] = True; q.append((ny, nx))
    # huecos cerrados (dentro de las asas, entre las varillas, la base calada…): también son fondo si son blanco puro y
    # están rodeados casi del todo por el contorno oscuro. Los brillos del metal no se tocan: su borde es metal claro.
    holes = 0
    lab, n = ndimage.label(bg_like & ~mask)
    if n:
        lum = a.mean(axis=2)
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            y0, y1 = max(0, sl[0].start - 4), min(h, sl[0].stop + 4)
            x0, x1 = max(0, sl[1].start - 4), min(w, sl[1].stop + 4)
            comp = lab[y0:y1, x0:x1] == i
            area = int(comp.sum())
            if area < 60: continue
            if d[y0:y1, x0:x1][comp].mean() > 6: continue  # no es blanco liso
            ring = ndimage.binary_dilation(comp, iterations=4) & ~ndimage.binary_dilation(comp, iterations=1)
            dark = (lum[y0:y1, x0:x1][ring] < 110).mean() if ring.any() else 0
            if dark >= 0.55:
                mask[y0:y1, x0:x1] |= comp; holes += 1
    cutout.holes = holes
    # alfa: 0 en el fondo; en el borde, transición suave según lo claro que sea el píxel (antialiasing del contorno)
    alpha = np.where(mask, 0, 255).astype(np.float32)
    m = Image.fromarray((~mask).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))
    edge = (np.asarray(m) > 0) & mask  # anillo de 1 px de fondo pegado al dibujo
    alpha[edge] = np.clip(d[edge] * 255.0 / 60.0, 0, 255)
    alpha = np.asarray(Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))).astype(np.float32)
    alpha[~mask] = 255
    rgba = np.dstack([a.astype(np.uint8), alpha.astype(np.uint8)])
    out = Image.fromarray(rgba, 'RGBA')
    ys, xs = np.where(alpha > 8)
    pad = 6
    box = (max(0, xs.min() - pad), max(0, ys.min() - pad), min(w, xs.max() + pad + 1), min(h, ys.max() + pad + 1))
    out = out.crop(box)
    s = H / out.height
    out = out.resize((max(1, round(out.width * s)), H), Image.LANCZOS)
    return out


os.makedirs(OUT, exist_ok=True)
for f in sorted(glob.glob(os.path.join(SRC, '*.png')) + glob.glob(os.path.join(SRC, '*.webp'))):
    name = os.path.splitext(os.path.basename(f))[0]
    im = cutout(f)
    dst = os.path.join(OUT, name + '.webp')
    im.save(dst, 'WEBP', quality=86, method=6)
    print(f'{name:12s} {im.size} {os.path.getsize(dst) // 1024} KB · huecos quitados: {cutout.holes}')
