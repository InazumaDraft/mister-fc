// Copas nacionales, supercopas y competiciones mundiales de clubes:
//  · Copa de cada país (Copa del Rey, FA Cup, DFB-Pokal…) con su formato real: los clubes de menos categoría empiezan y
//    los grandes entran más tarde (los de la Supercopa en dieciseisavos en España, la Premier en la tercera ronda en
//    Inglaterra…), con sus reglas de sorteo, de campo y de ida y vuelta, y la final en campo neutral.
//  · Copa de la Liga de Inglaterra (Carabao Cup, la EFL Cup) con su formato real: ronda preliminar o pases directos para
//    que la tercera ronda tenga 32 equipos, la Premier entrando en la segunda y la tercera, penaltis sin prórroga en las
//    cinco primeras rondas, semifinales a ida y vuelta y final en Wembley.
//  · Supercopa de cada país: campeón de liga contra campeón de copa (España e Italia, a cuatro, en enero y diciembre).
//  · Supercopa de Europa (agosto), Recopa Sudamericana (febrero, ida y vuelta), Copa Intercontinental de la FIFA
//    (diciembre: Derbi de las Américas, Copa África-Asia-Pacífico, Copa Challenger y final contra el campeón de Europa)
//    y el Mundial de Clubes de 32 equipos cada cuatro años (junio de 2029, 2033…).
// Los campeones de la temporada anterior salen de la partida; en la primera temporada, del palmarés real (FotMob).
import HON from '../../data/world/honours.json'
import { LEAGUES_BY_COUNTRY, LEAGUE_BY_ID, COUNTRIES, CLUB_BASE } from './data'
import { allContDates, addD, dow, fifaWindows } from './calendar'
import { drawGroups, GL, shuffle, fixturesOfClub } from './comps'
import { rand } from '../utils'
import { ratingValue } from './squads'

const rating = (st) => (id) => ratingValue(st, id)

// ───── palmarés real: nombre de la copa y la supercopa de cada país y sus últimos campeones ─────
const endYear = (s) => {
  const m = /^(\d{4})(?:\/(\d{2,4}))?/.exec(String(s || ''))
  if (!m) return 0
  if (!m[2]) return Number(m[1])
  return m[2].length === 2 ? Number(m[1].slice(0, 2) + m[2]) : Number(m[2])
}
let REAL = null
function realByCountry() {
  if (REAL) return REAL
  const T = HON.T
  const count = {} // país → índice de trofeo → títulos
  const last = {} // índice → [club, año] más reciente (competiciones internacionales)
  const lastC = {} // país → índice → [club, año] (hay ligas de países distintos con el mismo nombre)
  for (const [cid, list] of Object.entries(HON.C)) {
    const country = CLUB_BASE[cid]?.country
    for (const [it, csv] of list) {
      const t = T[it]
      if (!t) continue
      const seasons = String(csv).split(',')
      const y = endYear(seasons[0])
      if (!last[it] || y > last[it][1]) last[it] = [Number(cid), y]
      if (t[2] !== 'nac' || !country) continue
      const c = (count[country] = count[country] || {}); c[it] = (c[it] || 0) + seasons.length
      const lc = (lastC[country] = lastC[country] || {})
      if (!lc[it] || y > lc[it][1]) lc[it] = [Number(cid), y]
    }
  }
  REAL = {}
  for (const [country, c] of Object.entries(count)) {
    const best = (pred) => Object.entries(c).filter(([it]) => pred(T[it])).sort((a, b) => b[1] - a[1])[0]?.[0]
    const league = best((t) => t[3] === 10)
    const cup = best((t) => t[0] === 'copa' || t[0] === 'copa_rey')
    const sup = best((t) => t[0] === 'supercopa' || t[0] === 'supercopa_es' || t[0] === 'escudo')
    REAL[country] = {
      cupName: cup != null ? T[cup][1] : null, superName: sup != null ? T[sup][1] : null,
      league: league != null ? lastC[country][league] : null, cup: cup != null ? lastC[country][cup] : null,
    }
  }
  // últimos campeones continentales reales
  const contArt = { UCL: 'ucl', UEL: 'uel', UECL: 'uecl', LIB: 'lib', SUD: 'sud', CCC: 'ccc', AFC: 'afc', CAF: 'caf' }
  REAL._cont = {}
  for (const [id, art] of Object.entries(contArt)) {
    let best = null
    T.forEach((t, it) => { if (t[0] === art && last[it] && (!best || last[it][1] > best[1])) best = last[it] })
    if (best) REAL._cont[id] = best[0]
  }
  return REAL
}
export const cupNameOf = (code) => realByCountry()[code]?.cupName || `Copa de ${COUNTRIES[code]?.name || code}`
export const superNameOf = (code) => realByCountry()[code]?.superName || `Supercopa de ${COUNTRIES[code]?.name || code}`

function newComp(st, id, fields) {
  const comp = { id, stages: [], champion: null, done: false, h2h: false, drop: null, ...fields }
  st.comps[id] = comp
  st.compOrder.push(id)
  return comp
}
// ───── copas nacionales: formato real de cada copa ─────
// Los clubes de menos categoría juegan las primeras rondas y los grandes se incorporan después (en España, los cuatro de
// la Supercopa en dieciseisavos; en Inglaterra, la Premier y la Championship en la tercera ronda; en Italia, los ocho
// primeros de la última Serie A en octavos…). Los países sin formato propio siguen la regla general: la segunda división
// y las inferiores empiezan y la primera entra cuando quedan 32 (o 16) equipos.
const tierOf = (st, id) => Number(LEAGUE_BY_ID[st.clubs[id]?.league]?.tier) || 9
const ORD = ['Primera', 'Segunda', 'Tercera', 'Cuarta', 'Quinta', 'Sexta', 'Séptima', 'Octava', 'Novena', 'Décima']
const SIZE_NAME = { 2: 'Final', 4: 'Semifinales', 8: 'Cuartos de final', 16: 'Octavos de final', 32: 'Dieciseisavos de final', 64: 'Treintaidosavos de final' }
// clasificación real de la Serie A 2025/26: los ocho cabezas de serie de la Coppa Italia 2026/27
const REAL_TOP = { ITA: [100110, 100114, 100104, 102572, 100103, 100111, 100105, 100107] }

// Formatos 2026/27. Cada ronda: nombre, fecha prevista (MM-DD; dos fechas = ida y vuelta) y quién entra en ella.
// «fill» marca las rondas que completan los clubes de relleno (los de las categorías de `fill.tiers`; con «noisy», como si
// salieran de rondas previas que no están en el juego). El número de clubes de relleno se calcula para que el cuadro
// cuadre. draw: 'tier' (los de más categoría contra los de menos), 'pots' (bombo de grandes contra bombo de modestos),
// 'open' (sorteo puro) o 'bracket' (cuadro fijo por ranking). home: 'lower' (en casa el de menos categoría), 'random'
// (el primero que sale del bombo) o 'seed' (el mejor clasificado).
const CUP_SPECS = {
  // Copa del Rey: 116 clubes; partido único en campo del de menor categoría, semifinales a ida y vuelta, final en La Cartuja
  ESP: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Primera ronda', date: '10-28', enter: [{ tier: 1 }, { tier: 2 }, { tier: 3, n: 21 }, { tier: 4, n: 32 }], fill: true },
      { name: 'Segunda ronda', date: '12-02' },
      { name: 'Dieciseisavos de final', date: '12-16', enter: [{ special: 'super' }] },
      { name: 'Octavos de final', date: '01-06', draw: 'open' },
      { name: 'Cuartos de final', date: '01-13', draw: 'open' },
      { name: 'Semifinales', date: ['02-10', '03-03'], draw: 'open' },
      { name: 'Final', date: '04-24' },
    ],
    fill: { tiers: [5, 6], noisy: true },
  },
  // FA Cup (fase final): League One y League Two con los 32 de la previa en la primera ronda; Premier y Championship en la
  // tercera; sorteo puro (juega en casa el primero que sale); semifinales y final en Wembley
  ENG: {
    draw: 'open', home: 'random',
    rounds: [
      { name: 'Primera ronda', date: '11-07', enter: [{ tier: 3 }, { tier: 4 }], fill: true },
      { name: 'Segunda ronda', date: '12-05' },
      { name: 'Tercera ronda', date: '01-09', enter: [{ tier: 1 }, { tier: 2 }] },
      { name: 'Cuarta ronda', date: '02-13' },
      { name: 'Quinta ronda', date: '03-06' },
      { name: 'Cuartos de final', date: '04-03' },
      { name: 'Semifinales', date: '04-24', neutral: true },
      { name: 'Final', date: '05-22' },
    ],
    fill: { tiers: [5, 6, 7, 8], noisy: true, spread: 9 },
  },
  // DFB-Pokal: 64 equipos desde la primera ronda (Bundesliga, 2. Bundesliga, los cuatro mejores de la 3. Liga y los
  // campeones de las copas regionales); en la primera, profesionales contra modestos; el modesto juega en casa
  GER: {
    draw: 'open', home: 'lower', lowerMin: 3,
    rounds: [
      { name: 'Primera ronda', date: '08-22', enter: [{ tier: 1 }, { tier: 2 }, { tier: 3, n: 4 }], fill: true, draw: 'pots' },
      { name: 'Segunda ronda', date: '10-28' },
      { name: 'Octavos de final', date: '12-02' },
      { name: 'Cuartos de final', date: '02-03' },
      { name: 'Semifinales', date: '04-21' },
      { name: 'Final', date: '05-29' },
    ],
    fill: { tiers: [3, 4, 5], noisy: true },
  },
  // Coppa Italia: 44 equipos (Serie A, Serie B y cuatro de la Serie C) en un cuadro fijo por ranking; los ocho primeros de
  // la última Serie A entran en octavos; juega en casa el mejor clasificado; semifinales a ida y vuelta; final en Roma
  ITA: {
    draw: 'bracket', home: 'seed',
    rounds: [
      { name: 'Ronda preliminar', date: '08-09', fill: true },
      { name: 'Treintaidosavos de final', date: '08-16', enter: [{ tier: 1 }], fill: true },
      { name: 'Dieciseisavos de final', date: '09-02' },
      { name: 'Octavos de final', date: '12-02', enter: [{ special: 'seeds' }] },
      { name: 'Cuartos de final', date: '02-03' },
      { name: 'Semifinales', date: ['03-03', '04-21'] },
      { name: 'Final', date: '05-19' },
    ],
    fill: { tiers: [2, 3], caps: { 3: 4 } },
  },
  // Coupe de France: la Ligue 2 entra en la séptima ronda y la Ligue 1 después de la octava; final en el Stade de France
  FRA: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Sexta ronda', date: '10-24', fill: true },
      { name: 'Séptima ronda', date: '11-14', enter: [{ tier: 2 }], fill: true },
      { name: 'Octava ronda', date: '11-28' },
      { date: '12-20', enter: [{ tier: 1 }] },
      { date: '02-03', draw: 'open' },
      { date: '03-03', draw: 'open' },
      { date: '04-21', draw: 'open' },
      { date: '05-15' },
    ],
    fill: { tiers: [3, 4, 5] },
  },
  // Taça de Portugal: los de la Liga entran en la tercera eliminatoria y los que juegan en Europa en la cuarta;
  // semifinales a partido único en campo neutral al acabar la Liga y final en el Jamor
  POR: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Primera eliminatoria', date: '08-30', fill: true },
      { name: 'Segunda eliminatoria', date: '09-27', fill: true },
      { name: 'Tercera eliminatoria', date: '10-18', enter: [{ tier: 1 }], fill: true },
      { name: 'Cuarta eliminatoria', date: '11-22', enter: [{ special: 'euro' }] },
      { name: 'Cuartos de final', date: '02-10', draw: 'open' },
      { name: 'Semifinales', date: '05-22', draw: 'open', neutral: true },
      { name: 'Final', date: '05-30' },
    ],
    fill: { tiers: [2, 3, 4] },
  },
  // KNVB Beker: los clubes que juegan en Europa entran una ronda más tarde; final en De Kuip
  NED: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Primera ronda', date: '10-28', fill: true },
      { name: 'Segunda ronda', date: '12-02', enter: [{ tier: 1 }], fill: true },
      { name: 'Octavos de final', date: '01-13', enter: [{ special: 'euro' }], draw: 'open' },
      { name: 'Cuartos de final', date: '02-03', draw: 'open' },
      { name: 'Semifinales', date: '03-03', draw: 'open' },
      { name: 'Final', date: '04-18' },
    ],
    fill: { tiers: [2, 3] },
  },
  // Copa de Escocia: League One y League Two en la tercera ronda; Premiership y Championship en la cuarta; semifinales y
  // final en Hampden
  SCO: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Tercera ronda', date: '11-25', fill: true },
      { name: 'Cuarta ronda', date: '01-17', enter: [{ tier: 1 }], fill: true },
      { name: 'Quinta ronda', date: '02-07', draw: 'open' },
      { name: 'Cuartos de final', date: '03-07', draw: 'open' },
      { name: 'Semifinales', date: '04-18', draw: 'open', neutral: true },
      { name: 'Final', date: '05-22' },
    ],
    fill: { tiers: [2, 3, 4] },
  },
  // Copa do Brasil (formato de 2026): 126 clubes y nueve fases; la Série A entra en la quinta; a ida y vuelta desde la
  // quinta fase hasta las semifinales y final a partido único
  BRA: {
    draw: 'tier', home: 'lower',
    rounds: [
      { name: 'Primera fase', date: '08-19', fill: 28 },
      { name: 'Segunda fase', date: '09-02', enter: [{ tier: 2, skip: 4 }, { tier: 3 }], fill: true },
      { name: 'Tercera fase', date: '09-16', enter: [{ tier: 2, n: 4 }] },
      { name: 'Cuarta fase', date: '10-07' },
      { name: 'Quinta fase', date: ['10-28', '11-04'], enter: [{ tier: 1 }] },
      { name: 'Octavos de final', date: ['02-17', '02-24'], draw: 'open' },
      { name: 'Cuartos de final', date: ['03-10', '03-17'], draw: 'open' },
      { name: 'Semifinales', date: ['04-14', '04-28'], draw: 'open' },
      { name: 'Final', date: '05-19' },
    ],
    fill: { tiers: [4, 5], noisy: true },
  },
  // Copa Argentina: 64 equipos en treintaidosavos (los de la Liga Profesional, sin cruzarse entre ellos), todo en sedes
  // neutrales
  ARG: {
    draw: 'open', home: 'random', allNeutral: true,
    rounds: [
      { name: 'Treintaidosavos de final', date: '09-09', enter: [{ tier: 1 }, { tier: 2, n: 15 }], fill: true, draw: 'pots' },
      { name: 'Dieciseisavos de final', date: '10-21' },
      { name: 'Octavos de final', date: '12-02' },
      { name: 'Cuartos de final', date: '02-17' },
      { name: 'Semifinales', date: '04-14' },
      { name: 'Final', date: '05-12' },
    ],
    fill: { tiers: [3, 4], noisy: true },
  },
}

// Reparte los clubes de relleno (de más a menos fuertes) entre las rondas que lo admiten para que cada ronda tenga un
// número par de equipos y la final dos. Los más fuertes entran en las rondas más tardías. Minimiza las categorías partidas
// entre varias rondas y los clubes que se quedan fuera. fixedN[r]: clubes fijos de la ronda r; allow[r]: admite relleno;
// exact[r]: relleno exacto (o null). Devuelve { cost, fills } o null si no cuadra.
function fitFill(fixedN, allow, exact, poolTiers) {
  const R = fixedN.length
  const n = poolTiers.length
  const D = []
  for (let i = 0; i <= n; i++) {
    D[i] = new Int8Array(n + 1)
    const seen = new Set()
    for (let j = i + 1; j <= n; j++) { seen.add(poolTiers[j - 1]); D[i][j] = seen.size }
  }
  const fixedUpTo = []
  let acc = 0
  for (let r = 0; r < R; r++) { acc += fixedN[r]; fixedUpTo[r] = acc }
  const memo = new Map()
  const go = (r, T, idx) => {
    const key = (r * 1024 + T) * 512 + idx
    if (memo.has(key)) return memo.get(key)
    let best = null
    const room = T - fixedN[r]
    if (room >= 0) {
      const lo = exact[r] != null ? exact[r] : 0
      const hi = exact[r] != null ? exact[r] : allow[r] ? Math.min(room, n - idx) : 0
      for (let f = lo; f <= hi; f++) {
        if (f > room || idx + f > n) break
        const W = room - f
        let sub
        if (r === 0) {
          if (W !== 0) continue
          const end = idx + f
          sub = { cost: -10 * D[0][end] + 3 * (n - end), fills: [] }
        } else {
          if (W <= 0 || 2 * W > fixedUpTo[r - 1] + (n - idx - f)) continue
          sub = go(r - 1, 2 * W, idx + f)
          if (!sub) continue
        }
        const c = sub.cost + (f > 0 ? 10 * D[idx][idx + f] : 0)
        if (!best || c < best.cost) best = { cost: c, fills: [...sub.fills, f] }
      }
    }
    memo.set(key, best)
    return best
  }
  return go(R - 1, 2, 0)
}

// Regla general (países sin formato propio): la primera división entra cuando quedan 32 equipos (16 u 8 en los países
// pequeños) y las categorías inferiores juegan las rondas anteriores; si la primera es demasiado grande, solo su mitad
// mejor espera y el resto empieza antes
function genericSpec(st, pools) {
  const t1 = pools.get(1) || []
  const lower = [...pools.keys()].filter((t) => t !== 1).sort((a, b) => a - b).flatMap((t) => pools.get(t))
  let best = null
  for (const lateN of [t1.length, Math.ceil(t1.length / 2)]) {
    const fillPool = [...t1.slice(lateN), ...lower].slice(0, Math.max(0, 128 - lateN))
    const tiers = fillPool.map((id) => tierOf(st, id))
    for (const P of [32, 16, 8]) {
      const W = P - lateN
      if (W < Math.max(2, Math.ceil(lateN / 4)) || fillPool.length < W) continue
      for (let k = 0; k <= 3; k++) {
        const nR = k + Math.log2(P)
        const res = fitFill(Array.from({ length: nR }, (_, r) => (r === k ? lateN : 0)), Array.from({ length: nR }, (_, r) => r <= k), Array(nR).fill(null), tiers)
        if (!res) continue
        const empty = res.fills.slice(0, k).filter((f) => f === 0).length // rondas previas sin nadie nuevo
        const cost = res.cost + k + 8 * empty + (P === 32 ? 0 : P === 16 ? 2 : 6) + (lateN === t1.length ? 0 : 4)
        if (!best || cost < best.cost) best = { cost, lateN, P, k }
      }
    }
    if (best) break
  }
  if (!best) return null
  const { lateN, P, k } = best
  const nR = k + Math.log2(P)
  const firstDate = nR >= 8 ? '08-26' : nR === 7 ? '09-16' : nR === 6 ? '10-07' : '10-21'
  const rounds = []
  // final a mediados de mayo, semifinales en abril y el resto repartido entre la primera ronda y los cuartos (marzo)
  const a = new Date(`2001-${firstDate}T00:00:00Z`).getTime(), b = new Date('2002-03-03T00:00:00Z').getTime()
  for (let r = 0; r < nR; r++) {
    const e = nR - 1 - r
    let date
    if (e === 0) date = '05-12'
    else if (e === 1) date = '04-21'
    else date = new Date(a + ((b - a) * r) / Math.max(1, nR - 3)).toISOString().slice(5, 10)
    rounds.push({ date, ...(r === k ? { enter: [{ top: lateN }] } : {}), ...(r <= k ? { fill: true } : {}), draw: r <= k ? 'tier' : 'open' })
  }
  return { draw: 'tier', home: 'lower', rounds, fill: { all: true, skipTop: lateN }, generic: true }
}

// Fechas ocupadas de clubes concretos por competiciones de fecha fija (supercopas, Supercopa de Europa, Intercontinental…)
function clubFixedDates(st) {
  const m = new Map()
  for (const id of st.compOrder) {
    const c = st.comps[id]
    if (!c || (c.kind !== 'super' && c.kind !== 'intl')) continue
    for (const s of c.stages) {
      if (!s.seeds) continue
      const ds = (s.rounds || []).flatMap((R) => R.dates || [])
      for (const x of s.seeds) {
        if (x == null) continue
        const set = m.get(x) || new Set()
        for (const d of ds) set.add(d)
        m.set(x, set)
      }
    }
  }
  return m
}
// Clubes que juegan competiciones continentales esta temporada
function contClubSet(st, ent = null) {
  const out = new Set()
  const addAll = (v, depth = 0) => {
    if (depth > 4 || v == null) return
    if (Array.isArray(v)) { for (const x of v) { if (typeof x === 'number') out.add(x); else addAll(x, depth + 1) } } else if (typeof v === 'object') for (const x of Object.values(v)) addAll(x, depth + 1)
  }
  if (ent) addAll(ent)
  for (const id of st.compOrder) {
    const c = st.comps[id]
    if (c?.kind !== 'cont') continue
    for (const s of c.stages) {
      addAll(s.direct)
      addAll(s.entries)
      for (const g of s.groups || []) addAll(g.teams)
      addAll(s.seeds)
    }
  }
  return out
}

const seasonDate = (Y, mmdd) => `${Number(mmdd.slice(0, 2)) >= 7 ? Y : Y + 1}-${mmdd}`

// Fechas de cada ronda lo más cerca posible de las reales: sin jornada (ni la víspera ni el día después) de las ligas de los
// clubes que pueden jugarla, sin fechas continentales si alguno juega en Europa (o su continente), sin ventanas FIFA ni
// Navidad y sin chocar con las supercopas
function pickCupDates(st, Y, code, rounds, entries, { earliest, latest, relaxed = false, ent = null }) {
  const busyByTier = new Map()
  for (const L of LEAGUES_BY_COUNTRY[code] || []) {
    const t = Number(L.tier) || 9
    const set = busyByTier.get(t) || new Set()
    for (const s of st.comps[L.id]?.stages || []) {
      for (const d of s.dates || []) set.add(d)
      for (const R of s.rounds || []) for (const d of R.dates || []) set.add(d)
    }
    busyByTier.set(t, set)
  }
  const cont = allContDates(Y)
  const contClubs = contClubSet(st, ent)
  const fixedDates = clubFixedDates(st)
  const w = fifaWindows(Y)
  const fifa = [w.sepoct, w.nov, w.mar]
  const out = []
  let prev = null
  const possible = new Set()
  const lastEntry = entries.reduce((m, e, r) => (e.length ? r : m), 0)
  for (let r = 0; r < rounds.length; r++) {
    for (const id of entries[r]) possible.add(id)
    let tiers = new Set()
    let needCont = false
    const extra = new Set()
    for (const id of possible) {
      tiers.add(tierOf(st, id))
      if (contClubs.has(id)) needCont = true
      for (const d of fixedDates.get(id) || []) { extra.add(d); extra.add(addD(d, 1)); extra.add(addD(d, -1)) }
    }
    // pasada la última ronda con entradas, lo normal es que sigan sobre todo los de la categoría más alta (la fecha
    // definitiva se ajusta en el sorteo de cada ronda, con los equipos que de verdad la juegan)
    if (r > lastEntry) tiers = new Set([Math.min(...tiers)])
    const busy = (d) => { for (const t of tiers) if (busyByTier.get(t)?.has(d)) return true; return false }
    const blocked = (d) => {
      if (busy(d)) return true
      if (!relaxed && (busy(addD(d, -1)) || busy(addD(d, 1)))) return true
      if (needCont && cont.has(d)) return true
      if (extra.has(d)) return true
      if (!relaxed && fifa.some((x) => d >= x.from && d <= x.to)) return true
      if (d >= `${Y}-12-22` && d <= `${Y + 1}-01-03`) return true
      return false
    }
    const ds = []
    for (let l = 0; l < rounds[r].legs; l++) {
      const min = prev == null ? earliest : addD(prev, l === 0 ? 5 : 6)
      const t0 = rounds[r].targets[l] || addD(rounds[r].targets[0], 14 * l)
      const tg = t0 < min ? min : t0
      let found = null
      for (let k = 0; k <= 45 && !found; k++) {
        for (const s of k ? [-k, k] : [0]) {
          const d = addD(tg, s)
          if (d < min || d > latest) continue
          if (!blocked(d)) { found = d; break }
        }
      }
      if (!found) for (let d = tg; d <= latest; d = addD(d, 1)) if (d >= min && !blocked(d)) { found = d; break }
      if (!found) return null
      ds.push(found)
      prev = found
    }
    out.push(ds)
  }
  return out
}

const RESERVE_RE = /\bNXT\b|\bJong\b|Next Gen|\bU-?2[13]\b|Sub-?2[13]|\bReserves\b|\bFutures\b/
const isReserve = (c) => !!c.reserve || RESERVE_RE.test(c.name || '')
function cupPools(st, code) {
  const pools = new Map()
  const leagues = new Set((LEAGUES_BY_COUNTRY[code] || []).map((L) => L.id))
  for (const c of Object.values(st.clubs)) {
    if (!c.league || isReserve(c) || !leagues.has(c.league)) continue
    const t = tierOf(st, c.id)
    if (!pools.has(t)) pools.set(t, [])
    pools.get(t).push(c.id)
  }
  for (const arr of pools.values()) arr.sort((a, b) => ratingValue(st, b) - ratingValue(st, a))
  return pools
}
const noisyOrder = (st, ids, spread = 6) => ids.map((id) => [id, ratingValue(st, id) + (rand() * 2 - 1) * spread]).sort((a, b) => b[1] - a[1]).map((x) => x[0])

function buildDomesticCup(st, Y, code, { from = null, start = null, prev = null, ent = null } = {}) {
  const pools = cupPools(st, code)
  if ([...pools.values()].reduce((a, p) => a + p.length, 0) < 8) return false
  let spec = CUP_SPECS[code] || genericSpec(st, pools)
  let built = spec && makeCup(st, Y, code, spec, pools, { from, start, prev, ent })
  if (!built && spec && !spec.generic) {
    // el formato real no cuadra con los clubes de esta temporada: regla general
    spec = genericSpec(st, pools)
    built = spec && makeCup(st, Y, code, spec, pools, { from, start, prev, ent })
  }
  return !!built
}

function makeCup(st, Y, code, spec, pools, { from, start, prev, ent }) {
  const used = new Set()
  const t1 = pools.get(1) || []
  // ranking de la primera división: clasificación de la temporada anterior (la real en 2026/27) y, después, el nivel
  const prevTable = (Y === 2026 && REAL_TOP[code]) || prev?.table?.[code] || []
  const rank1 = [...prevTable.filter((id) => t1.includes(id)), ...t1.filter((id) => !prevTable.includes(id))]
  const special = {
    super: (() => {
      const sup = (st.comps[`SUP-${code}`]?.stages[0]?.seeds || []).filter((id) => id != null && st.clubs[id] && [...pools.values()].some((p) => p.includes(id)))
      return sup.length ? sup : t1.slice(0, 4)
    })(),
    euro: (() => { const cs = contClubSet(st, ent); return t1.filter((id) => cs.has(id)) })(),
    seeds: rank1.slice(0, 8),
  }
  const R = spec.rounds.length
  const fixed = spec.rounds.map(() => [])
  // primero los grupos especiales (Supercopa, Europa, cabezas de serie), después las categorías
  spec.rounds.forEach((sr, r) => {
    for (const g of sr.enter || []) {
      if (!g.special) continue
      for (const id of special[g.special]) if (!used.has(id)) { used.add(id); fixed[r].push(id) }
    }
  })
  spec.rounds.forEach((sr, r) => {
    for (const g of sr.enter || []) {
      if (g.special) continue
      let ids
      if (g.top != null) ids = t1.slice(0, g.top)
      else ids = (pools.get(g.tier) || []).slice(g.skip || 0)
      ids = ids.filter((id) => !used.has(id))
      if (g.n != null) ids = ids.slice(0, g.n)
      for (const id of ids) { used.add(id); fixed[r].push(id) }
    }
  })
  // relleno
  let fillPool = []
  if (spec.fill?.all) fillPool = [...t1, ...[...pools.keys()].filter((t) => t !== 1).sort((a, b) => a - b).flatMap((t) => pools.get(t))].filter((id) => !used.has(id)).slice(0, Math.max(0, 128 - used.size))
  else for (const t of spec.fill?.tiers || []) {
    let ids = pools.get(t) || []
    if (spec.fill.caps?.[t] != null) ids = ids.filter((id) => !used.has(id)).slice(0, spec.fill.caps[t])
    fillPool.push(...ids)
  }
  fillPool = fillPool.filter((id) => !used.has(id))
  if (spec.fill?.noisy) fillPool = noisyOrder(st, fillPool, spec.fill.spread || 6)
  fillPool = fillPool.slice(0, 160)
  const fit = fitFill(fixed.map((a) => a.length), spec.rounds.map((sr) => !!sr.fill), spec.rounds.map((sr) => (typeof sr.fill === 'number' ? sr.fill : null)), fillPool.map((id) => tierOf(st, id)))
  if (!fit) return false
  const entries = fixed.map((a) => a.slice())
  let idx = 0
  for (let r = R - 1; r >= 0; r--) { entries[r].push(...fillPool.slice(idx, idx + fit.fills[r])); idx += fit.fills[r] }
  // nombres: los del formato o, si no, por los equipos que quedan
  const lastEntry = entries.reduce((m, e, r) => (e.length ? r : m), 0)
  let alive = 0
  const rounds = spec.rounds.map((sr, r) => {
    alive = alive / 2 + entries[r].length
    const name = sr.name || (r >= lastEntry && SIZE_NAME[alive] ? SIZE_NAME[alive] : `${ORD[r] || `${r + 1}.ª`} ronda`)
    const dates = Array.isArray(sr.date) ? sr.date : [sr.date]
    return { name, legs: dates.length, targets: dates.map((d) => seasonDate(Y, d)), draw: sr.draw, neutral: sr.neutral, size: alive }
  })
  // fechas (si no caben, primero sin ida y vuelta y luego con menos restricciones)
  const earliest = from ? addD(from, 2) : start && start > `${Y}-07-01` ? addD(start, 1) : `${Y}-07-20`
  const latest = `${Y + 1}-06-05` // antes de la ventana FIFA de junio
  let dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent })
  if (!dates && rounds.some((x) => x.legs > 1)) {
    for (const x of rounds) if (x.legs > 1) { x.legs = 1; x.targets = [x.targets[0]] }
    dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent })
  }
  if (!dates) dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent, relaxed: true })
  if (!dates) return false
  const stageRounds = rounds.map((x, r) => ({ name: x.name, legs: x.legs, dates: dates[r], want: x.targets, ties: [], left: 0, ...(x.draw ? { draw: x.draw } : {}), ...(x.neutral ? { neutral: true } : {}) }))
  const name = cupNameOf(code)
  const comp = newComp(st, `CUP-${code}`, { kind: 'cup', name, short: name, abbr: 'Copa', country: code, conf: COUNTRIES[code]?.conf, level: 2, fmt: 2 })
  const stage = {
    type: 'ladder', name: 'Eliminatorias', fmt: 2, entries, cur: 0, status: 'pending', left: 0, draw: spec.draw || 'tier', home: spec.home || 'lower',
    neutralFinal: true, rounds: stageRounds,
  }
  if (spec.lowerMin) stage.lowerMin = spec.lowerMin
  if (spec.allNeutral) stage.allNeutral = true
  if (spec.draw === 'bracket') {
    // plazas del cuadro: cabezas de serie por la última liga, luego el resto de la primera y las demás categorías
    const order = [...rank1, ...[...pools.keys()].filter((t) => t !== 1).sort((a, b) => a - b).flatMap((t) => pools.get(t))]
    stage.slot = {}
    const all = new Set(entries.flat())
    let k = 0
    for (const id of order) if (all.has(id)) stage.slot[id] = ++k
  }
  comp.stages.push(stage)
  return true
}

// Fecha definitiva de una ronda al sortearla: la libre más cercana a la prevista para los equipos que de verdad la juegan
// (sin partido suyo ese día, ni la víspera ni el día siguiente, ni fecha continental si alguno juega en Europa)
export function cupRoundDates(st, comp, s, r, teams) {
  const R = s.rounds[r]
  if (!R?.dates?.length) return
  const Y = st.seasonYear
  const prevR = s.rounds[r - 1]
  const nextR = s.rounds[r + 1]
  let min = addD(st.date, 1)
  if (prevR?.dates?.length) { const p = addD(prevR.dates[prevR.dates.length - 1], 3); if (p > min) min = p }
  const max = nextR?.dates?.length ? addD(nextR.dates[0], -3) : `${Y + 1}-06-05`
  const ids = new Set(teams)
  const busy = new Set()
  for (const id of ids) for (const f of fixturesOfClub(st, id)) if (f.comp !== comp.id && !f.r) for (const k of [-1, 0, 1]) busy.add(addD(f.date, k))
  // fechas previstas de sus ligas aunque aún no tengan partido (fases finales de Apertura y Clausura, liguillas…)
  for (const lid of new Set([...ids].map((id) => st.clubs[id]?.league).filter(Boolean))) {
    for (const x of st.comps[lid]?.stages || []) {
      if (x.status === 'done') continue
      for (const d of [...(x.dates || []), ...(x.rounds || []).flatMap((rr) => rr.dates || [])]) for (const k of [-1, 0, 1]) busy.add(addD(d, k))
    }
  }
  const fixedDates = clubFixedDates(st)
  for (const id of ids) for (const d of fixedDates.get(id) || []) for (const k of [-1, 0, 1]) busy.add(addD(d, k))
  const contClubs = contClubSet(st)
  const cont = [...ids].some((id) => contClubs.has(id)) ? allContDates(Y) : null
  const w = fifaWindows(Y)
  const fifa = [w.sepoct, w.nov, w.mar]
  const ok = (d) => !busy.has(d) && !cont?.has(d) && !fifa.some((x) => d >= x.from && d <= x.to) && !(d >= `${Y}-12-22` && d <= `${Y + 1}-01-03`)
  const out = []
  let lo = min
  for (let l = 0; l < R.dates.length; l++) {
    // lo más cerca posible de la fecha real de la ronda (la prevista puede haberse movido por clubes que ya no están)
    const target = R.want?.[l] && R.want[l] >= lo && R.want[l] <= max ? R.want[l] : R.dates[l]
    const want = target < lo ? lo : target
    let found = null
    if (want <= max && ok(want)) found = want
    for (let k = 1; k <= 40 && !found; k++) {
      for (const d of [addD(want, k), addD(want, -k)]) if (d >= lo && d <= max && ok(d)) { found = d; break }
    }
    if (!found) return // sin hueco: se queda la fecha prevista
    out.push(found)
    lo = addD(found, 6)
  }
  R.dates = out
}

// Emparejamientos de una ronda de copa (formato real). Devuelve pares [local, visitante] (en ida y vuelta, el primero
// juega la vuelta en casa)
export function cupPairs(st, s, r, teams) {
  const R = s.rounds[r]
  const mode = R.draw || s.draw || 'tier'
  const home = R.home || s.home || 'lower'
  const T = (id) => tierOf(st, id)
  const rv = (id) => ratingValue(st, id)
  const strongFirst = (a, b) => T(a) - T(b) || rv(b) - rv(a)
  let pairs = []
  if (mode === 'bracket') {
    s.slot = s.slot || {}
    if (r > 0) for (const t of s.rounds[r - 1].ties || []) if (t.w != null) s.slot[t.w] = Math.min(s.slot[t.a] ?? 999, s.slot[t.b] ?? 999)
    const sorted = teams.slice().sort((a, b) => (s.slot[a] ?? 999) - (s.slot[b] ?? 999))
    for (let i = 0; i < Math.floor(sorted.length / 2); i++) pairs.push([sorted[i], sorted[sorted.length - 1 - i]])
    if (sorted.length % 2) pairs.push([sorted[Math.floor(sorted.length / 2)], null])
  } else if (mode === 'open') {
    let sh = shuffle(teams)
    // equipos que no pueden cruzarse entre ellos (Champions y Europa League en la Carabao Cup): primero, cada uno
    // contra uno de los demás; luego, sorteo puro
    if (R.sep?.length) {
      const sep = new Set(R.sep)
      const S = sh.filter((id) => sep.has(id)), O = sh.filter((id) => !sep.has(id))
      while (S.length && O.length) pairs.push([S.pop(), O.pop()])
      sh = [...S, ...O]
    }
    for (let i = 0; i + 1 < sh.length; i += 2) pairs.push([sh[i], sh[i + 1]])
    if (sh.length % 2) pairs.push([sh[sh.length - 1], null])
  } else {
    const sorted = teams.slice().sort(strongFirst)
    const half = Math.floor(sorted.length / 2)
    const top = sorted.slice(0, half)
    const pool = sorted.slice(half)
    if (mode === 'pots') {
      const sh = shuffle(pool)
      top.forEach((a, i) => pairs.push([a, sh[i]]))
      for (const x of sh.slice(top.length)) pairs.push([x, null])
    } else {
      // los de más categoría, contra los de menos (al azar dentro de cada categoría)
      for (const a of top) {
        let maxT = -1
        for (const id of pool) maxT = Math.max(maxT, T(id))
        const cands = pool.filter((id) => T(id) === maxT)
        const b = cands[Math.floor(rand() * cands.length)]
        pool.splice(pool.indexOf(b), 1)
        pairs.push([a, b])
      }
      for (const x of pool) pairs.push([x, null])
    }
  }
  const coin = () => rand() < 0.5
  return pairs.map(([a, b]) => {
    if (b == null) return [a, b]
    if (home === 'seed') return (s.slot?.[a] ?? 999) <= (s.slot?.[b] ?? 999) ? [a, b] : [b, a]
    if (R.legs === 2) return coin() ? [a, b] : [b, a]
    if (home === 'lower') {
      const ta = T(a), tb = T(b)
      if (ta !== tb && Math.max(ta, tb) >= (s.lowerMin || 1)) return ta > tb ? [a, b] : [b, a]
    }
    return coin() ? [a, b] : [b, a]
  })
}

// ───── copa de la liga: Carabao Cup (EFL Cup) ─────
// Formato real (2026/27): los 92 clubes de la Premier League y la EFL. Los de la Premier que juegan en Europa entran en la
// tercera ronda; el resto de la Premier, en la segunda; los 72 de la EFL (Championship, League One y League Two), en la
// primera. Todo se ajusta para que la tercera ronda tenga 32 equipos: con 8 clubes en Europa cuadra solo; con 7, dos de la
// Championship pasan directamente a la segunda ronda (con 6, cuatro…); con 9, como en 2026/27, hay una ronda preliminar
// entre cuatro de la League Two (los dos recién ascendidos y los dos peores que no bajaron; con 10, ocho…). En la tercera
// ronda los de la Champions y la Europa League no pueden cruzarse entre ellos. Partido único con penaltis sin prórroga si
// hay empate (rondas 1 a 5), semifinales a ida y vuelta (prórroga y penaltis en la vuelta) y final en Wembley.
// Fechas 2026/27: preliminar 1 ago, primera ronda 7-9 ago, segunda 25-27 ago, tercera 8-17 sep, cuarta 27-28 oct,
// cuartos 15-16 dic, semifinales 12-13 ene y 2-3 feb, final el domingo 21 de marzo de 2027.
export const LEAGUE_CUP = { ENG: { id: 'LCUP-ENG', name: 'Carabao Cup', abbr: 'Carabao', fid: 133 } }
// la ronda preliminar real de 2026/27: Tranmere Rovers-Rochdale y York City-Crawley Town
const REAL_PRELIM = { ENG: { 2026: [100345, 100303, 100315, 102594] } }
// todas las copas de un país (copa, copa de la liga y supercopa), en el orden en que se muestran
export const cupIdsOf = (code) => [`CUP-${code}`, `LCUP-${code}`, `SUP-${code}`]
// clubes que juegan una competición continental concreta esta temporada (de los participantes o de la competición)
function clubsInCont(st, ids, ent = null) {
  const out = new Set()
  const add = (v, d = 0) => {
    if (d > 4 || v == null) return
    if (Array.isArray(v)) { for (const x of v) { if (typeof x === 'number') out.add(x); else add(x, d + 1) } } else if (typeof v === 'object') for (const x of Object.values(v)) add(x, d + 1)
  }
  for (const id of ids) {
    if (ent?.[id]) add(ent[id])
    for (const s of st.comps[id]?.stages || []) { add(s.direct); add(s.entries); for (const g of s.groups || []) add(g.teams); add(s.seeds) }
  }
  return out
}
function buildLeagueCup(st, Y, code, { from = null, start = null, ent = null } = {}) {
  const spec = LEAGUE_CUP[code]
  if (!spec || st.comps[spec.id]) return false
  const pools = cupPools(st, code)
  const pl = pools.get(1) || []
  const t2 = pools.get(2) || [], t4 = pools.get(4) || []
  const efl = [...t2, ...(pools.get(3) || []), ...t4]
  if (pl.length < 8 || efl.length < 16) return false
  const cont = contClubSet(st, ent)
  const euro = pl.filter((id) => cont.has(id))
  // 2·(pases directos) − (clubes de la preliminar), para que la tercera ronda tenga 32 equipos
  const D = 256 - 4 * euro.length - 4 * pl.length - 2 * efl.length
  const B = D > 0 ? D / 2 : 0, P = D < 0 ? -D : 0
  if (!Number.isInteger(B) || P % 4 || B > t2.length || P > t4.length) return false
  // pases directos a la segunda ronda: los mejores de la Championship (suelen ser los que bajaron de la Premier)
  const byes = t2.slice(0, B)
  // ronda preliminar: la real en 2026/27; después, los más flojos de la League Two (los recién ascendidos y los últimos)
  let prelim = []
  if (P) {
    const real = (REAL_PRELIM[code]?.[Y] || []).filter((id) => t4.includes(id))
    prelim = real.length === P ? real : t4.slice(-P)
  }
  const skip = new Set([...byes, ...prelim])
  const plan = [
    ...(P ? [{ name: 'Ronda preliminar', date: '08-01', ids: prelim }] : []),
    { name: 'Primera ronda', date: '08-08', ids: efl.filter((id) => !skip.has(id)) },
    { name: 'Segunda ronda', date: '08-26', ids: [...pl.filter((id) => !cont.has(id)), ...byes] },
    { name: 'Tercera ronda', date: '09-16', ids: euro, sep: true },
    { name: 'Cuarta ronda', date: '10-28' },
    { name: 'Cuartos de final', date: '12-16' },
    { name: 'Semifinales', date: ['01-13', '02-03'], rule: 'pens' },
    { name: 'Final', date: '03-21', rule: 'pens' },
  ]
  // cada ronda con un número par de equipos y la final con dos
  let alive = 0
  for (const x of plan) { alive = alive / 2 + (x.ids?.length || 0); if (alive % 2) return false }
  if (alive !== 2) return false
  const entries = plan.map((x) => (x.ids || []).slice())
  const rounds = plan.map((x) => { const ds = Array.isArray(x.date) ? x.date : [x.date]; return { name: x.name, legs: ds.length, targets: ds.map((d) => seasonDate(Y, d)) } })
  const earliest = from ? addD(from, 2) : start && start > `${Y}-07-01` ? addD(start, 1) : `${Y}-07-20`
  const latest = `${Y + 1}-06-05`
  let dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent })
  if (!dates) {
    for (const x of rounds) if (x.legs > 1) { x.legs = 1; x.targets = [x.targets[0]] }
    dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent })
  }
  if (!dates) dates = pickCupDates(st, Y, code, rounds, entries, { earliest, latest, ent, relaxed: true })
  if (!dates) return false
  // los de la Champions y la Europa League (no se cruzan entre ellos en la tercera ronda)
  const uclUel = clubsInCont(st, ['UCL', 'UEL'], ent)
  const sep = euro.filter((id) => uclUel.has(id))
  const stageRounds = rounds.map((x, r) => ({
    name: x.name, legs: x.legs, dates: dates[r], want: x.targets, ties: [], left: 0, rule: plan[r].rule || 'pk',
    ...(plan[r].sep && sep.length > 1 ? { sep } : {}),
  }))
  const comp = newComp(st, spec.id, { kind: 'cup', lc: true, name: spec.name, short: spec.name, abbr: spec.abbr, country: code, conf: COUNTRIES[code]?.conf, level: 2, fmt: 2 })
  comp.stages.push({ type: 'ladder', name: 'Eliminatorias', fmt: 2, entries, cur: 0, status: 'pending', left: 0, draw: 'open', home: 'random', neutralFinal: true, rounds: stageRounds })
  return true
}

// ───── supercopas nacionales ─────
function firstLeagueSat(st, code) {
  const L = (LEAGUES_BY_COUNTRY[code] || [])[0]
  const ds = (st.comps[L?.id]?.stages || []).flatMap((s) => s.dates || []).sort()
  return ds[0] || null
}
function buildSuperCup(st, Y, code, prev, from = null) {
  const p = prev?.league?.[code], q = prev?.cup?.[code]
  if (!p?.champ || !q?.champ) return
  const ok = (id) => id != null && st.clubs[id]?.league && (LEAGUE_BY_ID[st.clubs[id].league]?.country === code)
  const name = superNameOf(code)
  const base = { kind: 'super', name, short: name, abbr: 'Supercopa', country: code, conf: COUNTRIES[code]?.conf, level: 3 }
  if (code === 'ESP' || code === 'ITA') {
    // a cuatro: campeón y subcampeón de liga y los finalistas de copa (en campo neutral)
    const four = []
    for (const id of [p.champ, q.champ, p.runner, q.runner]) if (ok(id) && !four.includes(id)) four.push(id)
    const tier1 = Object.values(st.clubs).filter((c) => c.league === (LEAGUES_BY_COUNTRY[code] || [])[0]?.id).map((c) => c.id).sort((a, b) => ratingValue(st, b) - ratingValue(st, a))
    for (const id of tier1) { if (four.length >= 4) break; if (!four.includes(id)) four.push(id) }
    if (four.length < 4) return
    const [sf1, sf2, f] = code === 'ESP' ? [`${Y + 1}-01-07`, `${Y + 1}-01-08`, `${Y + 1}-01-11`] : [`${Y}-12-17`, `${Y}-12-18`, `${Y}-12-21`]
    if (from && sf1 <= from) return
    const comp = newComp(st, `SUP-${code}`, base)
    comp.stages.push({
      type: 'ko', name: 'Final a cuatro', seedFrom: 'list', seeds: four, rule: 'pens', neutralFinal: true, allNeutral: true, cur: 0, status: 'pending', left: 0,
      rounds: [{ name: 'Semifinales', legs: 1, pairs: [['S1', 'S4'], ['S2', 'S3']], dates: [sf1, sf2], ties: [], left: 0, multiDate: true }, { name: 'Final', legs: 1, pairs: [['W1.1', 'W1.2']], dates: [f], ties: [], left: 0 }],
    })
    return
  }
  let a = p.champ, b = q.champ
  if (a === b) b = p.runner
  if (!ok(a) || !ok(b) || a === b) return
  const sat = firstLeagueSat(st, code)
  const date = sat ? addD(sat, 1) : `${Y}-08-16`
  if (from && date <= from) return
  const comp = newComp(st, `SUP-${code}`, base)
  comp.stages.push({ type: 'ko', name: 'Final', seedFrom: 'list', seeds: [a, b], rule: 'pens', neutralFinal: true, cur: 0, status: 'pending', left: 0, rounds: [{ name: 'Final', legs: 1, pairs: [['S1', 'S2']], dates: [date], ties: [], left: 0 }] })
}

// ───── competiciones internacionales de clubes ─────
function secondWed(y, m) { let d = `${y}-${String(m).padStart(2, '0')}-01`; let n = 0; while (true) { if (dow(d) === 3 && ++n === 2) return d; d = addD(d, 1) } }
function buildUefaSuper(st, Y, prev, from = null) {
  const a = prev?.cont?.UCL, b = prev?.cont?.UEL
  if (!a || !b || !st.clubs[a] || !st.clubs[b] || a === b) return
  if (from && secondWed(Y, 8) <= from) return
  const comp = newComp(st, 'USC', { kind: 'intl', name: 'Supercopa de Europa', short: 'Supercopa de Europa', abbr: 'USC', conf: 'UEFA', level: 2 })
  comp.stages.push({ type: 'ko', name: 'Final', seedFrom: 'list', seeds: [a, b], rule: 'pens', neutralFinal: true, cur: 0, status: 'pending', left: 0, rounds: [{ name: 'Final', legs: 1, pairs: [['S1', 'S2']], dates: [secondWed(Y, 8)], ties: [], left: 0 }] })
}
function buildRecopa(st, Y, prev) {
  const a = prev?.cont?.LIB, b = prev?.cont?.SUD
  if (!a || !b || !st.clubs[a] || !st.clubs[b] || a === b) return
  const cont = allContDates(Y)
  const weds = []
  for (let d = `${Y + 1}-02-01`; d <= `${Y + 1}-02-28` && weds.length < 2; d = addD(d, 1)) if (dow(d) === 3 && !cont.has(d)) weds.push(d)
  if (weds.length < 2 || (st.recopaFrom && weds[0] <= st.recopaFrom)) return
  const comp = newComp(st, 'RECOPA', { kind: 'intl', name: 'Recopa Sudamericana', short: 'Recopa Sudamericana', abbr: 'Recopa', conf: 'CONMEBOL', level: 2 })
  comp.stages.push({ type: 'ko', name: 'Final', seedFrom: 'list', seeds: [a, b], rule: 'pens', neutralFinal: false, cur: 0, status: 'pending', left: 0, rounds: [{ name: 'Final', legs: 2, pairs: [['S1', 'S2']], dates: weds, ties: [], left: 0 }] })
}
function buildIntercontinental(st, Y, prev) {
  const c = prev?.cont || {}
  const ok = (id) => id != null && st.clubs[id]
  if (!ok(c.UCL)) return
  const ofc = prev?.ofc
  const seeds = [c.UCL, c.LIB, c.CCC, c.CAF, c.AFC, ofc].map((x) => (ok(x) ? x : null))
  if (seeds.slice(1, 5).some((x) => x == null)) return
  if (st.recopaFrom && `${Y}-12-09` <= st.recopaFrom) return
  const rounds = []
  const D = (m, d) => `${m === 1 ? Y + 1 : Y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  let aap = 'S5'
  if (seeds[5] != null) { rounds.push({ name: 'Copa del Pacífico', legs: 1, pairs: [['S5', 'S6']], dates: [D(12, 9)], ties: [], left: 0 }); aap = 'W1.1' }
  const r2 = rounds.length + 1
  rounds.push({ name: 'Derbi de las Américas y Copa África-Asia-Pacífico', legs: 1, pairs: [['S2', 'S3'], ['S4', aap]], dates: [D(12, 13)], ties: [], left: 0 })
  rounds.push({ name: 'Copa Challenger', legs: 1, pairs: [[`W${r2}.1`, `W${r2}.2`]], dates: [D(12, 17)], ties: [], left: 0 })
  rounds.push({ name: 'Final', legs: 1, pairs: [['S1', `W${r2 + 1}.1`]], dates: [D(12, 20)], ties: [], left: 0 })
  const comp = newComp(st, 'INTERCONT', { kind: 'intl', name: 'Copa Intercontinental de la FIFA', short: 'Intercontinental', abbr: 'FIFA', conf: 'FIFA', level: 1 })
  comp.stages.push({ type: 'ko', name: 'Eliminatorias', seedFrom: 'list', seeds, rule: 'pens', neutralFinal: true, allNeutral: true, cur: 0, status: 'pending', left: 0, rounds })
}

// Mundial de Clubes (cada cuatro años, en junio): 12 de la UEFA, 6 de la CONMEBOL, 4 de AFC, CAF y CONCACAF, 1 de la OFC
// y una plaza más (la sede se queda sin decidir: el mejor de los que quedan). Campeones de las cuatro últimas temporadas y,
// hasta completar, los mejores del ranking (coeficiente de club en Europa, nivel en el resto).
const CWC_SLOTS = { UEFA: [12, 'UCL'], CONMEBOL: [6, 'LIB'], AFC: [4, 'AFC'], CAF: [4, 'CAF'], CONCACAF: [4, 'CCC'] }
function cwcEntrants(st, comp, sIdx) {
  const s = comp.stages[sIdx]
  const out = []
  const real = realByCountry()._cont
  const lastChamps = (id) => {
    const list = (st.honours[id] || []).map((h) => h.champion).filter((x) => x != null)
    if (st.comps[id]?.champion != null) list.push(st.comps[id].champion)
    if (real[id] && !list.includes(real[id])) list.unshift(real[id])
    return [...new Set(list.reverse())].slice(0, 4)
  }
  const ofConf = (cf) => Object.values(st.clubs).filter((c) => c.league && !c.reserve && (c.conf || COUNTRIES[c.country]?.conf) === cf && (LEAGUE_BY_ID[c.league]?.tier || 9) === 1)
  for (const [cf, [n, cid]] of Object.entries(CWC_SLOTS)) {
    const picked = lastChamps(cid).filter((id) => st.clubs[id]).slice(0, n)
    const perCountry = {}
    for (const id of picked) perCountry[st.clubs[id].country] = (perCountry[st.clubs[id].country] || 0) + 1
    const rank = ofConf(cf).map((c) => ({ id: c.id, v: cf === 'UEFA' ? (st.clubCoefHist?.[c.id] || 0) + ratingValue(st, c.id) * 0.2 : ratingValue(st, c.id) })).sort((a, b) => b.v - a.v)
    for (const r of rank) {
      if (picked.length >= n) break
      const cc = st.clubs[r.id].country
      if (picked.includes(r.id) || (perCountry[cc] || 0) >= 2) continue
      picked.push(r.id); perCountry[cc] = (perCountry[cc] || 0) + 1
    }
    out.push(...picked)
  }
  const ofc = ofConf('OFC').sort((a, b) => ratingValue(st, b.id) - ratingValue(st, a.id))[0]
  if (ofc) out.push(ofc.id)
  const rest = Object.values(st.clubs).filter((c) => c.league && !c.reserve && !out.includes(c.id) && (LEAGUE_BY_ID[c.league]?.tier || 9) === 1)
    .sort((a, b) => ratingValue(st, b.id) - ratingValue(st, a.id))
  while (out.length < 32 && rest.length) out.push(rest.shift().id)
  const groups = drawGroups(st, out.slice(0, 32), 8, rating(st))
  s.groups = groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t }))
}
function buildClubWorldCup(st, Y) {
  const y = Y + 1
  const comp = newComp(st, 'CWC', { kind: 'intl', name: `Mundial de Clubes de la FIFA ${y}`, short: 'Mundial de Clubes', abbr: 'CWC', conf: 'FIFA', level: 1 })
  const waitFor = ['UCL', 'LIB', 'CCC', 'AFC', 'CAF'].filter((id) => st.comps[id]).map((id) => [id, st.comps[id].stages.length - 1])
  comp.stages.push({ type: 'rr', name: 'Fase de grupos', entrantsKey: 'cwc', cycles: 1, groups: [], dates: [`${y}-06-13`, `${y}-06-17`, `${y}-06-21`], nRounds: 3, status: 'pending', left: 0, waitFor,
    zones: [{ from: 1, to: 2, kind: 'up', label: 'Octavos de final' }] })
  comp.stages.push({
    type: 'ko', name: 'Eliminatorias', seedFrom: 'groups', seedStage: 0, rule: 'pens', neutralFinal: true, allNeutral: true, cur: 0, status: 'pending', left: 0,
    rounds: [
      { name: 'Octavos de final', legs: 1, pairs: [['A1', 'B2'], ['C1', 'D2'], ['E1', 'F2'], ['G1', 'H2'], ['B1', 'A2'], ['D1', 'C2'], ['F1', 'E2'], ['H1', 'G2']], dates: [`${y}-06-24`], ties: [], left: 0 },
      { name: 'Cuartos de final', legs: 1, pairs: [['W1.1', 'W1.2'], ['W1.3', 'W1.4'], ['W1.5', 'W1.6'], ['W1.7', 'W1.8']], dates: [`${y}-06-26`], ties: [], left: 0 },
      { name: 'Semifinales', legs: 1, pairs: [['W2.1', 'W2.2'], ['W2.3', 'W2.4']], dates: [`${y}-06-28`], ties: [], left: 0 },
      { name: 'Final', legs: 1, pairs: [['W3.1', 'W3.2']], dates: [`${y}-06-30`], ties: [], left: 0 },
    ],
  })
}
export const CUP_ENTRANTS = { cwc: cwcEntrants }

// Campeones de la temporada que acaba (para las supercopas y las competiciones de campeones de la siguiente)
export function realPrev() {
  const R = realByCountry()
  const prev = { league: {}, cup: {}, cont: { ...R._cont } }
  for (const [code, r] of Object.entries(R)) {
    if (code === '_cont') continue
    if (r.league && r.league[1] >= 2025) prev.league[code] = { champ: r.league[0] }
    if (r.cup && r.cup[1] >= 2025) prev.cup[code] = { champ: r.cup[0] }
  }
  return prev
}

export function buildCups(st, Y, { first = false, prev = null, from = null, start = null, ent = null } = {}) {
  const P = prev || (first ? realPrev() : null)
  if (P && !P.ofc) {
    const ofcL = Object.keys(LEAGUES_BY_COUNTRY).find((code) => COUNTRIES[code]?.conf === 'OFC')
    if (ofcL) P.ofc = P.league?.[ofcL]?.champ ?? null
  }
  const n0 = st.compOrder.length
  // primero las competiciones de fecha fija (supercopas, Supercopa de Europa, Recopa, Intercontinental): las copas
  // necesitan saber quién juega la Supercopa (en España entran en dieciseisavos) y qué fechas tienen ocupadas
  for (const code of Object.keys(LEAGUES_BY_COUNTRY)) if (COUNTRIES[code]) buildSuperCup(st, Y, code, P, from)
  buildUefaSuper(st, Y, P, from)
  st.recopaFrom = from
  buildRecopa(st, Y, P)
  buildIntercontinental(st, Y, P)
  delete st.recopaFrom
  if ((Y + 1) % 4 === 1) buildClubWorldCup(st, Y)
  for (const code of Object.keys(LEAGUES_BY_COUNTRY)) if (COUNTRIES[code]) buildDomesticCup(st, Y, code, { from, start, prev: P, ent })
  for (const code of Object.keys(LEAGUE_CUP)) if (COUNTRIES[code]) { try { buildLeagueCup(st, Y, code, { from, start, ent }) } catch (e) { console.warn('Copa de la liga', code, e) } }
  // mismo orden de siempre en la lista de competiciones: copa, copa de la liga y supercopa de cada país y después las
  // internacionales
  const codes = Object.keys(LEAGUES_BY_COUNTRY)
  const key = (id) => {
    const m = /^(CUP|LCUP|SUP)-(.+)$/.exec(id)
    if (m) return codes.indexOf(m[2]) * 3 + (m[1] === 'CUP' ? 0 : m[1] === 'LCUP' ? 1 : 2)
    return 1e6 + ['USC', 'RECOPA', 'INTERCONT', 'CWC'].indexOf(id)
  }
  const added = st.compOrder.slice(n0).sort((a, b) => key(a) - key(b))
  st.compOrder.splice(n0, added.length, ...added)
}

// Partidas empezadas antes de la Carabao Cup: se añade a la temporada en curso si todavía cabe en el calendario (las
// rondas cuya fecha ya ha pasado se juegan en las siguientes fechas libres); si no cabe, llega la temporada que viene
export function addLeagueCups(st) {
  if (st.seasonOver) return 0
  let n = 0
  for (const code of Object.keys(LEAGUE_CUP)) {
    if (st.comps[LEAGUE_CUP[code].id] || !COUNTRIES[code]) continue
    // pasada la mitad de enero ya no da tiempo a jugarla entera
    if (st.date > `${st.seasonYear + 1}-01-15`) continue
    const pos = st.compOrder.indexOf(`CUP-${code}`)
    let ok = false
    try { ok = buildLeagueCup(st, st.seasonYear, code, { from: st.date }) } catch (e) { console.warn('Copa de la liga', code, e); ok = false }
    if (!ok) { if (st.comps[LEAGUE_CUP[code].id]) { delete st.comps[LEAGUE_CUP[code].id]; st.compOrder = st.compOrder.filter((x) => x !== LEAGUE_CUP[code].id) } continue }
    // justo detrás de la copa del país
    if (pos >= 0) { st.compOrder.splice(st.compOrder.indexOf(LEAGUE_CUP[code].id), 1); st.compOrder.splice(pos + 1, 0, LEAGUE_CUP[code].id) }
    n++
  }
  return n
}

// Partidas guardadas con las copas antiguas (todos desde la primera ronda): si la copa todavía no ha empezado, se rehace
// con su formato real (las rondas cuya fecha ya ha pasado se juegan en las siguientes fechas libres)
export function upgradeCups(st) {
  if (st.seasonOver) return 0
  let n = 0
  for (const id of st.compOrder.slice()) {
    const c = st.comps[id]
    if (c?.kind !== 'cup' || c.fmt) continue
    const mine = st.fixtures.filter((f) => f.comp === id)
    if (mine.some((f) => f.r)) continue
    const pos = st.compOrder.indexOf(id)
    st.fixtures = st.fixtures.filter((f) => f.comp !== id)
    delete st.comps[id]
    st.compOrder.splice(pos, 1)
    let ok = false
    try { ok = buildDomesticCup(st, st.seasonYear, c.country, { from: st.date }) } catch (e) { console.warn('Copa', id, e); ok = false }
    if (ok) {
      const i = st.compOrder.indexOf(id)
      st.compOrder.splice(i, 1)
      st.compOrder.splice(pos, 0, id)
      n++
    } else {
      // no cabe: se queda la copa antigua esta temporada
      if (st.comps[id]) { st.compOrder.splice(st.compOrder.indexOf(id), 1) }
      st.comps[id] = c
      st.compOrder.splice(pos, 0, id)
      st.fixtures = st.fixtures.filter((f) => f.comp !== id).concat(mine)
    }
  }
  return n
}
