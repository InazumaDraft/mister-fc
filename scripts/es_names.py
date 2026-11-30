"""Nombres de los jugadores de Tercera Federación: nombre + primer apellido.

futbolme publica el nombre completo de registro («Daniel Pedrosa Loureiro», «Juan Manuel Blanco Bermúdez»). En el resto
del juego los jugadores aparecen como «Nombre Apellido», así que aquí se deja el nombre de pila y el PRIMER apellido:

    Daniel Pedrosa Loureiro          → Daniel Pedrosa            (en el campo: «Pedrosa»)
    Guillermo Andreu Cubells         → Guillermo Andreu          (Andreu es apellido, no segundo nombre)
    Juan Manuel Blanco Bermúdez      → Juan Manuel Blanco        (el nombre compuesto es el nombre)
    Juan de Dios Pérez Gil           → Juan de Dios Pérez
    Sergio de la Fuente González     → Sergio de la Fuente       («de la Fuente» es un apellido entero)
    Arturo Gómez del Campo Muñoz     → Arturo Gómez del Campo    (primer apellido compuesto)
    Miguel Ángel Mobellán Pacheco    → Miguel Ángel Mobellán     (aunque le llamen «Pacheco»: el primero)
    Chimezie Paul Obi                → Chimezie Paul Obi         (un solo apellido: no hay nada que quitar)

Lo difícil es saber dónde acaba el nombre y empieza el primer apellido («Álvaro Miguel Chico»: ¿Miguel es segundo nombre
o primer apellido?). Se decide con datos reales del INE (scripts/ine_names.json, ver ine_names.py): cuántas personas en
España tienen cada apellido como 1.º y como 2.º, y cuántos hombres se llaman con cada nombre o nombre compuesto
(«Luis Miguel»: 37.178; «Álvaro Miguel»: 341; Miguel como primer apellido: 26.341).

Una sola regla, palabra a palabra, de izquierda a derecha: la palabra sigue siendo nombre de pila si eso es más probable que
sea el primer apellido. Se comparan dos explicaciones del nombre completo:
  · nombre a la española (dos apellidos), con las frecuencias del INE y la estructura habitual (1-2 nombres + 2 apellidos);
  · nombre extranjero (casi siempre un solo apellido y a menudo varios nombres), que pesa más cuando el último apellido es
    de los que en España casi nunca aparecen como segundo (Diop, Obi, Oprea…), no consta en el INE o el primer nombre es
    desconocido en España. Solo aquí ayuda el apodo: si al jugador le llaman por su último apellido extranjero, ese es su
    único apellido. A los españoles el apodo no les cambia nada: siempre sale su primer apellido.
"""
import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
INE_PATH = os.path.join(HERE, "ine_names.json")

# partículas que se unen a la palabra siguiente («de la Fuente», «del Río», «San José», «Ben Ali», «Ould Eniymia»…)
PARTICLES = {"de", "del", "la", "las", "los", "da", "das", "do", "dos", "di", "du", "van", "von", "der", "den", "ten", "ter",
             "le", "el", "al", "ben", "bin", "ibn", "ould", "ait", "abu", "san", "santa", "santo", "mac", "st", "st.", "a"}
# conjunciones entre apellidos («Puig i Ferrer», «Ortega y Gasset», «de Albuquerque e Mello»)
CONJ = {"y", "i", "e"}
# no son apellidos sino sufijos («Francisco Cunha Júnior»)
SUFFIXES = {"junior", "jr", "filho", "neto", "sobrinho", "ii", "iii"}

# estructura: P(nº de apellidos) a la española; P(nº de nombres) y P(nº de apellidos) en nombres extranjeros
PS_ES = {1: 0.02, 2: 0.95, 3: 0.028, 4: 0.002}
PK_FX = {1: 0.45, 2: 0.4, 3: 0.13, 4: 0.02}
PS_FX = {1: 0.65, 2: 0.3, 3: 0.045, 4: 0.005}
PI_FX = 0.10                     # parte de jugadores con nombre extranjero


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(ch for ch in s if not unicodedata.combining(ch)).lower().strip(" .'’\"")


def units_of(full):
    """Agrupa las palabras en unidades (las partículas van con la palabra siguiente). Devuelve (unidades, índice de la
    unidad que sigue a una conjunción entre apellidos o None)."""
    toks = full.split()
    units, buf, conj = [], [], None
    for i, t in enumerate(toks):
        tl = t.lower()
        if i > 0 and tl in CONJ and units and i < len(toks) - 1:
            conj = len(units)
            continue
        if i > 0 and tl in PARTICLES and i < len(toks) - 1:
            buf.append(t)
            continue
        if buf:
            units.append(" ".join(buf + [t]))
            buf = []
        else:
            units.append(t)
    if buf:
        units[-1] = units[-1] + " " + " ".join(buf)
    # «El Hadji», «Al Hassan» como nombre de pila
    if len(units) > 2 and toks[0].lower() in ("el", "al"):
        units = [units[0] + " " + units[1]] + units[2:]
        if conj is not None:
            conj -= 1
    return units, conj


def _is_particle_unit(u):
    return " " in u and u.split()[0].lower() in PARTICLES


def _skey(u):
    return " ".join(norm(u).replace("-", " ").split())


def _key(u):
    """Clave sin partículas, como las escribe el INE en los nombres compuestos («Juan de Dios» = «juan dios»)."""
    return " ".join(w for w in _skey(u).split() if w not in PARTICLES)


def _grams(w):
    w = "^" + w.replace(" ", "_") + "$"
    return [w[i:i + 3] for i in range(len(w) - 2)]


def _sig(v):
    return 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, v))))


class NameModel:
    """Frecuencias del INE y probabilidades para separar nombre y apellidos."""

    def __init__(self, path=INE_PATH):
        d = json.load(open(path))
        self.sur = d["surnames"]                    # apellido → [veces como 1.º, veces como 2.º]
        self.men = d["men"]                         # nombre (o compuesto) de hombre → frecuencia
        self.n1 = sum(v[0] for v in self.sur.values())
        self.n2 = sum(v[1] for v in self.sur.values())
        self.nf = self.n1 - self.n2                 # personas con un solo apellido (sobre todo extranjeros)
        self.ng = sum(self.men.values())
        self.g2 = Counter()                         # veces como último nombre de un compuesto
        self.ext = defaultdict(int)                 # hombres cuyo nombre empieza por X y sigue
        words = Counter()
        for n, c in self.men.items():
            w = n.split()
            words[len(w)] += c
            if len(w) >= 2:
                self.g2[w[-1]] += c
                self.ext[" ".join(w[:-1])] += c
        self.sg2 = sum(self.g2.values())
        self.mu = {1: words[2] / words[1], 2: words[3] / words[2]}   # probabilidad de añadir otro nombre
        # aspecto de los apellidos que no constan en el INE: trigramas de letras de los españoles (aparecen igual como
        # 1.º y 2.º apellido) frente a los extranjeros (casi nunca como 2.º)
        self.ng_es, self.ng_fx = Counter(), Counter()
        for k, (s1, s2) in self.sur.items():
            if " " in k or s1 < 30:
                continue
            if s2 >= 30 and s2 / s1 >= 0.8:
                self.ng_es.update(_grams(k))
            elif s2 / s1 <= 0.35:
                self.ng_fx.update(_grams(k))
        self.ng_v = len(set(self.ng_es) | set(self.ng_fx))
        self.ng_tes, self.ng_tfx = sum(self.ng_es.values()), sum(self.ng_fx.values())

    # --- frecuencias -------------------------------------------------------------------------------------------------
    def S(self, u):
        return self.sur.get(_skey(u)) or self.sur.get(_key(u)) or [0, 0]

    def _q(self, y):
        """Probabilidad de y como segundo nombre (a la española)."""
        return (self.g2[y] + 0.2 * self.men.get(y, 0) + 1.5) / (self.sg2 + 0.2 * self.ng)

    def _particle_factor(self, y):
        # «de Dios», «de la Cruz», «de Asís» pueden ser nombre; «de Miguel», «San Martín», «del Valle», no
        if self.g2[y] == 0:
            return 1e-30
        return 0.01 if self.men.get(y, 0) > self.g2[y] else 1.0

    def _foreign_spelling(self, w):
        return sum(math.log((self.ng_fx[g] + 1) / (self.ng_tfx + self.ng_v)) -
                   math.log((self.ng_es[g] + 1) / (self.ng_tes + self.ng_v)) for g in _grams(w))

    # --- explicación a la española --------------------------------------------------------------------------------------
    def _lo_es(self, units, k):
        m = len(units)
        X, Y, rem = units[:k], units[k], m - k - 1
        x, y = " ".join(_key(u) for u in X), _key(Y)
        gx, cx, gxy = self.men.get(x, 0), self.ext.get(x, 0), self.men.get(x + " " + y, 0)
        c = (cx + 500 * self.mu[min(len(X), 2)]) / (gx + 500)                 # ¿suele llevar otro nombre detrás?
        p = (gxy + (0.3 * cx + 500) * self._q(y)) / (1.3 * cx + 500)          # ¿y justo este?
        r = c * p * (self._particle_factor(y) if _is_particle_unit(Y) else 1.0)
        prior = PS_ES.get(rem, 5e-4) / PS_ES.get(rem + 1, 5e-4)
        lo = math.log(prior) + math.log(r) - math.log((self.S(Y)[0] + 3) / self.n1)
        if rem == 1:                                                           # el último: ¿único apellido o 2.º?
            s1, s2 = self.S(units[-1])
            lo += math.log(((s1 + 3) / self.n1) / ((s2 + 3) / self.n2))
        return lo

    # --- explicación extranjera -------------------------------------------------------------------------------------------
    def _lo_fx(self, units, k, apodo):
        m = len(units)
        Y, rem, y = units[k], m - k - 1, _key(units[k])
        qf = (self.men.get(y, 0) + self.g2[y] + 6) / (self.ng + self.sg2)
        if _is_particle_unit(Y):
            qf *= self._particle_factor(y)
        pf = (self.S(Y)[0] + 10) / self.n1
        num = sum(PK_FX.get(j, 1e-3) * PS_FX.get(m - j, 5e-4) for j in range(k + 1, m))
        prior = num / (PK_FX.get(k, 1e-3) * PS_FX.get(m - k, 5e-4))
        lo = math.log(prior) + math.log(qf) - math.log(pf)
        if rem == 1 and apodo and norm(apodo) == norm(units[-1]):
            lo += math.log(3)                                                  # le llaman por su (único) apellido
        return lo

    def _odds_fx(self, units, apodo):
        s1, s2 = self.S(units[-1])
        if s1 == 0 and s2 == 0:
            unlisted = True
            lr_z = (4 / self.nf) / (3 / self.n2) * math.exp(max(-12.0, min(0.0, 0.25 * self._foreign_spelling(_skey(units[-1])))))
        else:
            unlisted = False
            excess = max(s1 - s2 * self.n1 / self.n2, 0)                       # quienes lo tienen como único apellido
            lr_z = ((excess + 0.05 * s2 + 4) / self.nf) / ((s2 + 3) / self.n2)
        lr_x = 20 if self.men.get(_key(units[0]), 0) == 0 else 1               # nombre de pila desconocido en España
        lr_a = 5 if (apodo and norm(apodo) == norm(units[-1]) and (unlisted or lr_z >= 2)) else 1
        return PI_FX * lr_z * lr_x * lr_a

    def given_prob(self, units, k, apodo, odds):
        """Probabilidad de que la unidad k siga siendo nombre de pila."""
        return (_sig(self._lo_es(units, k)) + odds * _sig(self._lo_fx(units, k, apodo))) / (1 + odds)


_MODEL = None


def load_model(path=INE_PATH):
    global _MODEL
    if _MODEL is None:
        _MODEL = NameModel(path)
    return _MODEL


def split_name(full, apodo=None, model=None):
    """(nombre + primer apellido, primer apellido)."""
    model = model or load_model()
    full = re.sub(r"\s+", " ", (full or "").strip())
    toks = full.split()
    if len(toks) <= 1:
        return full, full
    units, conj = units_of(full)
    while len(units) > 2 and norm(units[-1]) in SUFFIXES:
        units = units[:-1]
    m = len(units)
    if conj is not None and conj >= m:
        conj = None
    if m <= 2:
        return " ".join(units), units[-1]
    # con «y/i/e» la unidad anterior a la conjunción ya es apellido
    kmax = m - 2 if conj is None or conj < 2 else min(m - 2, conj - 2)
    odds = model._odds_fx(units, apodo)
    k = 1
    while k <= kmax and model.given_prob(units, k, apodo, odds) > 0.5:
        k += 1
    sur = list(units[k:])
    # con más de dos piezas, las partículas (y la conjunción) forman apellidos compuestos con la anterior:
    # «Fernández · de Corres · Martínez · de Aguirre» → «Fernández de Corres» + «Martínez de Aguirre»
    cj = None if conj is None else conj - k
    if len(sur) > 2 and cj is not None and 1 <= cj < len(sur):
        sur[cj - 1] = sur[cj - 1] + " " + sur[cj]
        del sur[cj]
    i = 1
    while len(sur) > 2 and i < len(sur):
        if _is_particle_unit(sur[i]):
            sur[i - 1] = sur[i - 1] + " " + sur[i]
            del sur[i]
        else:
            i += 1
    surname = sur[0]
    if len(surname) <= 1:                  # por si acaso («Zom a Zom» mal agrupado…)
        return " ".join(units[:2]), units[1]
    return " ".join(units[:k][:2] + [surname]), surname


def display_name(full, apodo=None, model=None):
    return split_name(full, apodo, model)[0]
