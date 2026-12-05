// Simulador rápido (Poisson) para los partidos que no se juegan con el motor completo:
// goleadores y asistentes ponderados por posición y media, prórroga y penaltis en eliminatorias.
import { rand, poisson } from '../utils'
import { clubRating } from './squads'
import { matchRating } from '../rotation'

export const QUICK = { BASE: 1.16, SCALE: 24, HOME: 1.14, AWAY: 0.9, PEN: 0.15 }

function pickW(list) {
  let tot = 0
  for (const [, w] of list) tot += w
  let r = rand() * tot
  for (const [id, w] of list) { r -= w; if (r <= 0) return id }
  return list.length ? list[list.length - 1][0] : null
}

export function quickXG(st, h, a, neutral = false, sides = null) {
  const H = sides ? sides[0] : clubRating(st, h), A = sides ? sides[1] : clubRating(st, a)
  const hf = neutral ? 1.02 : QUICK.HOME, af = neutral ? 1.02 : QUICK.AWAY
  const lh = QUICK.BASE * Math.exp((H.att - A.def) / QUICK.SCALE) * hf + QUICK.PEN
  const la = QUICK.BASE * Math.exp((A.att - H.def) / QUICK.SCALE) * af + QUICK.PEN
  return { lh: Math.min(lh, 6), la: Math.min(la, 6), H, A }
}

function goalsFor(R, n, side, from = 1, to = 90) {
  const out = []
  for (let i = 0; i < n; i++) {
    const pid = pickW(R.scorers)
    if (pid == null) continue
    let assist = 0
    const pen = rand() < 0.1 ? 1 : 0
    if (!pen && rand() < 0.74) assist = pickW(R.assisters.filter(([id]) => id !== pid)) || 0
    out.push([side, pid, assist, from + Math.floor(rand() * (to - from + 1)), pen, 0])
  }
  return out
}

function shootout(H, A) {
  const conv = (R) => 0.74 + (R.avg - 70) * 0.004
  let h = 0, a = 0
  for (let k = 0; k < 5; k++) {
    if (rand() < conv(H)) h++
    if (rand() < conv(A)) a++
    const left = 4 - k
    if (h > a + left || a > h + left) break
  }
  let guard = 0
  while (h === a && guard++ < 20) { if (rand() < conv(H)) h++; if (rand() < conv(A)) a++ }
  if (h === a) { if (rand() < 0.5) h++; else a++ }
  return [h, a]
}

// Prórroga y penaltis si la eliminatoria sigue igualada (r: resultado compacto ya registrado a 90')
// agg: goles previos de la eliminatoria [local, visitante] desde el punto de vista del local de f
export function extraTime(st, f, r, agg, sides = null) {
  // «pens»: prórroga y penaltis · «etseed»: prórroga y, si sigue el empate, pasa el mejor clasificado (sin penaltis) ·
  // «pk»: penaltis directamente, sin prórroga (Carabao Cup)
  if (f.ko !== 'pens' && f.ko !== 'etseed' && f.ko !== 'pk') return r
  const th = r.hs + (agg ? agg[0] : 0), ta = r.as + (agg ? agg[1] : 0)
  if (th !== ta) return r
  const { lh, la, H, A } = quickXG(st, f.h, f.a, !!f.neutral, sides)
  if (f.ko === 'pk') { r.pens = shootout(H, A); return r }
  r.hs90 = r.hs; r.as90 = r.as
  const eh = poisson(lh * 0.3), ea = poisson(la * 0.3)
  const g = [...goalsFor(H, eh, 0, 91, 120), ...goalsFor(A, ea, 1, 91, 120)]
  for (const x of g) x[5] = 2 // gol en la prórroga (se muestra «105'», no «90+15'»)
  r.g = [...(r.g || []), ...g].sort((x, y) => x[3] - y[3])
  r.hs += eh; r.as += ea; r.et = 1
  if (th + eh === ta + ea && f.ko === 'pens') r.pens = shootout(H, A)
  return r
}

// Los clubes de la CPU rotan (descansos, suplentes en la copa…): cada lado juega con su once del día
export function quickSim(st, f, { agg = null } = {}) {
  const sides = [matchRating(st, f, f.h), matchRating(st, f, f.a)]
  const { lh, la, H, A } = quickXG(st, f.h, f.a, !!f.neutral, sides)
  const hs = poisson(lh), as = poisson(la)
  const g = [...goalsFor(H, hs, 0), ...goalsFor(A, as, 1)].sort((x, y) => x[3] - y[3])
  const res = { hs: g.filter((x) => x[0] === 0).length, as: g.filter((x) => x[0] === 1).length, g, q: 1 }
  extraTime(st, f, res, agg, sides)
  return { res, H, A }
}
