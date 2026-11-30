// Calendario global de una temporada (agosto–mayo): fechas continentales y huecos para las ligas.
const pad = (n) => String(n).padStart(2, '0')
export const iso = (d) => `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`
export const dt = (s) => new Date(s + 'T00:00:00Z')
export function addD(s, n) { const d = dt(s); d.setUTCDate(d.getUTCDate() + n); return iso(d) }
export const dow = (s) => dt(s).getUTCDay()

// Fechas de las competiciones continentales de la temporada Y/Y+1 (martes/miércoles; jueves para UEL/UECL)
export function contDates(Y) {
  const y1 = Y + 1
  const D = (m, d, yy = Y) => `${yy}-${pad(m)}-${pad(d)}`
  const wed = (s) => { let x = s; while (dow(x) !== 3) x = addD(x, 1); return x }
  const lp = [D(9, 16), D(9, 30), D(10, 21), D(11, 4), D(11, 25), D(12, 9), D(1, 20, y1), D(1, 27, y1)].map(wed)
  const ko = [[D(2, 17, y1), D(2, 24, y1)], [D(3, 10, y1), D(3, 17, y1)], [D(4, 7, y1), D(4, 14, y1)], [D(4, 28, y1), D(5, 5, y1)]].map((p) => p.map(wed))
  const qual = [[D(7, 8), D(7, 15)], [D(7, 22), D(7, 29)], [D(8, 5), D(8, 12)], [D(8, 19), D(8, 26)]].map((p) => p.map(wed))
  const thu = (s) => addD(s, 1)
  const tue = (s) => addD(s, -1)
  const lastSat = (m, yy) => { let x = addD(`${m === 12 ? yy + 1 : yy}-${pad(m === 12 ? 1 : m + 1)}-01`, -1); while (dow(x) !== 6) x = addD(x, -1); return x }
  return {
    lp, ko, qual, thu, tue,
    uecl: [lp[1], lp[2], lp[3], lp[4], lp[5], addD(lp[5], 7)].map(thu),
    finals: {
      UCL: lastSat(5, y1), UEL: addD(lastSat(5, y1), -10), UECL: addD(lastSat(5, y1), -3),
      LIB: addD(lastSat(5, y1), -7), SUD: addD(lastSat(5, y1), -14), AFC: addD(lastSat(5, y1), -21), CCC: addD(lastSat(5, y1), -4),
    },
    caf: { qual: [[qual[3][0], qual[3][1]], [lp[0], addD(lp[0], 7)], [addD(lp[1], 7), addD(lp[1], 14)]],
      groups: [lp[2], lp[3], lp[4], lp[5], lp[6], lp[7]], ko: [ko[1], ko[2], [ko[3][0], addD(ko[3][1], 14)]] },
  }
}

// Todas las fechas continentales (para que las ligas no programen jornadas entre semana esos días)
export function allContDates(Y) {
  const c = contDates(Y)
  const out = new Set()
  const add = (s) => { for (let k = -1; k <= 1; k++) out.add(addD(s, k)) }
  ;[...c.lp, ...c.ko.flat(), ...c.qual.flat(), ...c.uecl, ...Object.values(c.finals), ...c.caf.qual.flat(), ...c.caf.groups, ...c.caf.ko.flat()].forEach(add)
  c.lp.forEach((d) => add(c.thu(d)))
  c.ko.flat().forEach((d) => add(c.thu(d)))
  return out
}

// Ventanas FIFA del calendario internacional 2026–2030: septiembre-octubre (una sola ventana de cuatro partidos),
// noviembre, marzo y junio (dos partidos cada una). En 2026/27: 21 sep–6 oct, 9–17 nov, 22–30 mar y 7–15 jun.
export function fifaWindows(Y) {
  const monOnAfter = (s) => { let x = s; while (dow(x) !== 1) x = addD(x, 1); return x }
  const so = monOnAfter(`${Y}-09-18`), nov = monOnAfter(`${Y}-11-08`), mar = monOnAfter(`${Y + 1}-03-20`), jun = monOnAfter(`${Y + 1}-06-01`)
  return {
    sepoct: { from: so, to: addD(so, 15), dates: [addD(so, 4), addD(so, 7), addD(so, 11), addD(so, 14)] },
    nov: { from: nov, to: addD(nov, 8), dates: [addD(nov, 4), addD(nov, 7)] },
    mar: { from: mar, to: addD(mar, 8), dates: [addD(mar, 4), addD(mar, 7)] },
    jun: { from: jun, to: addD(jun, 8), dates: [addD(jun, 4), addD(jun, 7)], sf: addD(jun, 2), sf2: addD(jun, 3), f: addD(jun, 6) },
  }
}
export function inFifaWindow(Y, d) {
  const w = fifaWindows(Y)
  return [w.sepoct, w.nov, w.mar].some((x) => d >= x.from && d <= x.to)
}
// Sábados sin liga: los de las ventanas FIFA
function intlBreaks(Y) {
  const out = new Set()
  const w = fifaWindows(Y)
  for (const x of [w.sepoct, w.nov, w.mar]) for (let d = x.from; d <= x.to; d = addD(d, 1)) if (dow(d) === 6) out.add(d)
  return out
}

// Huecos disponibles para las ligas: sábados (sin parones FIFA ni Navidad) y miércoles libres
export function leaguePool(Y, { from = null, to = null } = {}) {
  const breaks = intlBreaks(Y)
  const cont = allContDates(Y)
  const sats = [], mids = []
  let s = `${Y}-08-15`
  while (dow(s) !== 6) s = addD(s, 1)
  for (; s <= `${Y + 1}-05-22`; s = addD(s, 7)) {
    if (!breaks.has(s) && !(s >= `${Y}-12-24` && s <= `${Y + 1}-01-01`)) sats.push(s)
    const wed = addD(s, 4)
    if (wed >= `${Y}-08-26` && wed <= `${Y + 1}-05-19` && !cont.has(wed) && !inFifaWindow(Y, wed) && !(wed >= `${Y}-12-24` && wed <= `${Y + 1}-01-01`)) mids.push(wed)
  }
  mids.push(`${Y}-12-27`, `${Y}-12-30`)
  const inRange = (x) => (!from || x >= from) && (!to || x <= to)
  return { sats: sats.filter(inRange), mids: [...new Set(mids)].filter((m) => !sats.includes(m) && inRange(m)).sort() }
}

// Elige R fechas repartidas: primero sábados, después miércoles; si no bastan, añade domingos/martes
export function pickDates(R, pool) {
  const spread = (arr, k) => {
    if (k >= arr.length) return arr.slice()
    const out = new Set()
    for (let i = 0; i < k; i++) out.add(arr[Math.round((i * (arr.length - 1)) / Math.max(1, k - 1))])
    let j = 0
    while (out.size < k && j < arr.length) out.add(arr[j++])
    return [...out]
  }
  let chosen = R <= pool.sats.length ? spread(pool.sats, R) : [...pool.sats, ...spread(pool.mids, R - pool.sats.length)]
  chosen = [...new Set(chosen)].sort()
  if (chosen.length < R) {
    // ligas enormes: domingos y martes adicionales en semanas sin partido
    const used = new Set(chosen)
    const extra = []
    for (const s of pool.sats) { for (const k of [1, 3]) { const d = addD(s, k); if (!used.has(d)) extra.push(d) } }
    extra.sort()
    chosen = [...chosen, ...spread(extra, R - chosen.length)].sort()
  }
  return chosen.slice(0, R)
}

// Fechas tras el final de la liga para eliminatorias de ascenso (miércoles y sábados)
export function afterDates(from, n, skip = null) {
  const out = []
  let d = addD(from, 3)
  while (out.length < n) {
    if ((dow(d) === 3 || dow(d) === 6) && !skip?.has(d) && (!out.length || d > addD(out[out.length - 1], 2))) out.push(d)
    d = addD(d, 1)
  }
  return out
}
