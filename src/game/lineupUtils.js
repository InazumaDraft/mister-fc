export { fmtDateWeek } from './utils'

function pois(k, l) {
  let f = 1
  for (let i = 2; i <= k; i++) f *= i
  return Math.exp(-l) * Math.pow(l, k) / f
}

// Probabilidades de victoria/empate/derrota a partir de dos xG (Poisson independiente)
export function poissonProbs(a, b) {
  let w = 0, d = 0, l = 0
  for (let i = 0; i <= 9; i++) {
    for (let j = 0; j <= 9; j++) {
      const p = pois(i, a) * pois(j, b)
      if (i > j) w += p; else if (i === j) d += p; else l += p
    }
  }
  const t = w + d + l
  const W = Math.round((w / t) * 100), D = Math.round((d / t) * 100)
  return { w: W, d: D, l: 100 - W - D }
}
