// Selecciones nacionales y sus competiciones (como en World Soccer Champs), con el calendario FIFA real:
//  · Liga de Naciones de la UEFA (años pares: 2026/27 con los grupos reales), con cuartos en marzo y final a cuatro en junio.
//  · Eurocopa (2028, 2032…): clasificación de marzo de un año a noviembre del siguiente (los grupos de cinco empiezan
//    en marzo; los ocho de los cuartos de la Liga de Naciones van a grupos de cuatro), repesca en marzo y fase final en junio.
//  · Mundial (2030, 2034…): clasificación de todas las confederaciones (UEFA, CONMEBOL, CAF, AFC, CONCACAF, OFC),
//    repesca intercontinental y fase final de 48 equipos en junio. 2030: España, Portugal y Marruecos son sede y
//    Argentina, Uruguay y Paraguay, clasificados por el centenario.
//  · Copa América (2028, 2032…), Copa Africana y Copa Oro (años impares) y Copa Asiática (enero de 2027, 2031…).
// Cada selección convoca a sus 26 mejores jugadores (3 porteros) en cada momento. Los partidos se simulan como los de la
// IA (los goles cuentan para los goleadores de cada torneo, no para las estadísticas del club).
import NAT from '../../data/world/nations.json'
import { fifaWindows, addD } from './calendar'
import { roundRobin, GL, shuffle, groupTable } from './comps'
import { ratingValue } from './squads'

export const NT_BASE = NAT.base
export const NATIONS = NAT.nations
export const NT_BY_ID = Object.fromEntries(NATIONS.map((n) => [n.id, n]))
export const NT_BY_FLAG = Object.fromEntries(NATIONS.map((n) => [n.flag, n]))
export const NT_BY_CODE = Object.fromEntries(NATIONS.map((n) => [n.code, n]))
export const isNT = (id) => !!NT_BY_ID[id]
const idOf = (code) => NT_BY_CODE[code]?.id ?? null

// Colores (camiseta) de las selecciones más conocidas; el resto, neutros
const KIT = {
  ESP: ['#c8102e', '#ffcd00'], ENG: ['#ffffff', '#1d2a5b'], FRA: ['#1d3e8a', '#ffffff'], GER: ['#ffffff', '#111111'], ITA: ['#1f4fa3', '#ffffff'],
  POR: ['#b5121b', '#0b6b3a'], NED: ['#f36c21', '#1d3e8a'], BEL: ['#d1001f', '#111111'], ARG: ['#74acdf', '#ffffff'], BRA: ['#ffdc02', '#0a8f3d'],
  URU: ['#5aa7dd', '#111111'], CRO: ['#e20e17', '#ffffff'], MAR: ['#c1272d', '#006233'], USA: ['#ffffff', '#1d2a5b'], MEX: ['#0a6b3d', '#ffffff'],
  JPN: ['#1d3e8a', '#ffffff'], KOR: ['#d1001f', '#111111'], SEN: ['#ffffff', '#0a8f3d'], NGA: ['#0a8f3d', '#ffffff'], COL: ['#fcd116', '#1d3e8a'],
}
export function ensureNations(st) {
  let n = 0
  for (const x of NATIONS) {
    if (st.clubs[x.id]) continue
    const [primary, secondary] = KIT[x.code] || ['#e5e7eb', '#334155']
    st.clubs[x.id] = {
      id: x.id, name: x.name, short: x.name, full: `Selección de ${x.name}`, abbr: x.code, country: x.country || x.code, flag: x.flag, conf: x.conf, nt: true,
      league: null, rep: 4, capacity: 60000, stadium: `Estadio nacional (${x.name})`, formation: '4-3-3', tactics: { mentality: 'balanced', style: 'mixed', pressing: 'normal', defLine: 'normal' },
      kit: { pattern: 'solid', primary, secondary, number: primary === '#ffffff' ? '#111111' : '#ffffff' }, transferBudget: 0,
    }
    n++
  }
  if (n || !st.ntSquads) refreshSquads(st)
  st.intl = st.intl || { v: 1, plans: {}, carry: {}, q: {}, unl: null, next: {} }
  return n
}

// Convocatorias: los 26 mejores de cada nacionalidad (3 porteros)
export function refreshSquads(st) {
  const by = new Map()
  for (const p of Object.values(st.players)) {
    if (!p.flag || p.age < 16) continue
    const n = NT_BY_FLAG[p.flag]
    if (!n) continue
    let a = by.get(n.id)
    if (!a) by.set(n.id, (a = []))
    a.push(p)
  }
  const out = {}
  for (const [id, list] of by) {
    list.sort((a, b) => b.ovr - a.ovr)
    const gk = list.filter((p) => p.pos === 'PO').slice(0, 3)
    const rest = list.filter((p) => p.pos !== 'PO').slice(0, 26 - gk.length)
    out[id] = [...gk, ...rest].map((p) => p.id)
  }
  st.ntSquads = out
  st.ntSquadsAt = st.date
}
// Selecciones disponibles (con al menos 16 convocables) de una confederación
function confTeams(st, conf, { fifa = true } = {}) {
  return NATIONS.filter((n) => n.conf === conf && (!fifa || n.fifa) && st.clubs[n.id] && (st.ntSquads?.[n.id]?.length || 0) >= 16)
    .map((n) => n.id).sort((a, b) => ratingValue(st, b) - ratingValue(st, a))
}
const byRating = (st, ids) => ids.slice().sort((a, b) => ratingValue(st, b) - ratingValue(st, a))

function ntComp(st, id, name, f) {
  const comp = { id, kind: 'nt', name, short: f.short || name, abbr: f.abbr || id, conf: f.conf, family: f.family, level: f.level ?? 1, edition: f.edition, qual: f.qual || null, stages: [], champion: null, done: false, h2h: false, drop: null }
  st.comps[id] = comp
  st.compOrder.push(id)
  return comp
}

// ───── sorteos ─────
// Bombos por nivel; las sedes van a la cabeza de los primeros grupos. En el Mundial, como mucho dos europeos por grupo y
// ningún otro choque de la misma confederación (si se puede).
function potDraw(st, teams, G, { hosts = [], confRule = false, sizes = null } = {}) {
  const cap = sizes || Array.from({ length: G }, () => Math.ceil(teams.length / G))
  const conf = (id) => st.clubs[id]?.conf
  const hs = hosts.filter((h) => teams.includes(h))
  const rest = byRating(st, teams.filter((t) => !hs.includes(t)))
  let best = null, bestBad = 1e9
  for (let attempt = 0; attempt < (confRule ? 80 : 1); attempt++) {
    const groups = Array.from({ length: G }, () => [])
    hs.forEach((h, i) => groups[i % G].push(h))
    const order = rest.slice()
    while (order.length) {
      const pot = order.splice(0, G)
      const gs = shuffle([...Array(G).keys()]).filter((g) => groups[g].length < cap[g])
      for (const t of shuffle(pot)) {
        const fit = (g) => groups[g].length < cap[g] && (!confRule || (conf(t) === 'UEFA' ? groups[g].filter((x) => conf(x) === 'UEFA').length < 2 : !groups[g].some((x) => conf(x) === conf(t))))
        let g = gs.find(fit)
        if (g == null) g = shuffle([...Array(G).keys()]).filter((x) => groups[x].length < cap[x]).sort((a, b) => groups[a].length - groups[b].length)[0]
        if (g == null) continue
        groups[g].push(t)
      }
    }
    let bad = 0
    if (confRule) for (const g of groups) { const c = {}; for (const x of g) c[conf(x)] = (c[conf(x)] || 0) + 1; for (const [k, v] of Object.entries(c)) bad += Math.max(0, v - (k === 'UEFA' ? 2 : 1)) }
    if (bad < bestBad) { best = groups; bestBad = bad }
    if (!bad) break
  }
  return best
}

// ───── formatos de fase final ─────
const KO24 = [['B1', 'T4'], ['A1', 'C2'], ['F1', 'T3'], ['D2', 'E2'], ['E1', 'T2'], ['D1', 'F2'], ['C1', 'T1'], ['A2', 'B2']]
const KO16 = [['A1', 'B2'], ['B1', 'A2'], ['C1', 'D2'], ['D1', 'C2']]
const KO48 = [['A1', 'T1'], ['C2', 'D2'], ['B1', 'T2'], ['E2', 'F2'], ['C1', 'T3'], ['H1', 'A2'], ['D1', 'T4'], ['J1', 'B2'], ['E1', 'T5'], ['G2', 'I2'], ['F1', 'T6'], ['K1', 'J2'], ['G1', 'T7'], ['L1', 'K2'], ['I1', 'T8'], ['H2', 'L2']]
const nextPairs = (r, n) => Array.from({ length: n / 2 }, (_, i) => [`W${r}.${2 * i + 1}`, `W${r}.${2 * i + 2}`])
function tournament(st, id, name, { conf, family, edition, short, abbr, size, md, ko, waitFor = null, pick, hosts = [], confRule = false }) {
  const comp = ntComp(st, id, name, { conf, family, edition, short, abbr })
  const fmt = size >= 48 ? 48 : size >= 24 ? 24 : 16
  comp.fmt = fmt
  comp.pick = pick; comp.hosts = hosts; comp.confRule = confRule
  const G = fmt / 4
  comp.stages.push({ type: 'rr', name: 'Fase de grupos', entrantsKey: 'tour', nGroups: G, cycles: 1, groups: [], dates: md, nRounds: 3, status: 'pending', left: 0, waitFor,
    zones: fmt === 16 ? [{ from: 1, to: 2, kind: 'up', label: 'Cuartos de final' }] : [{ from: 1, to: 2, kind: 'up', label: fmt === 48 ? 'Dieciseisavos de final' : 'Octavos de final' }, { from: 3, to: 3, kind: 'upq', label: 'Pasan los mejores terceros' }] })
  const rounds = []
  if (fmt === 48) {
    rounds.push({ name: 'Dieciseisavos de final', legs: 1, pairs: KO48, dates: [ko[0]], ties: [], left: 0 })
    rounds.push({ name: 'Octavos de final', legs: 1, pairs: nextPairs(1, 16), dates: [ko[1]], ties: [], left: 0 })
    rounds.push({ name: 'Cuartos de final', legs: 1, pairs: nextPairs(2, 8), dates: [ko[2]], ties: [], left: 0 })
    rounds.push({ name: 'Semifinales', legs: 1, pairs: nextPairs(3, 4), dates: [ko[3]], ties: [], left: 0 })
    rounds.push({ name: 'Final', legs: 1, pairs: nextPairs(4, 2), dates: [ko[4]], ties: [], left: 0 })
  } else if (fmt === 24) {
    rounds.push({ name: 'Octavos de final', legs: 1, pairs: KO24, dates: [ko[0]], ties: [], left: 0 })
    rounds.push({ name: 'Cuartos de final', legs: 1, pairs: nextPairs(1, 8), dates: [ko[1]], ties: [], left: 0 })
    rounds.push({ name: 'Semifinales', legs: 1, pairs: nextPairs(2, 4), dates: [ko[2]], ties: [], left: 0 })
    rounds.push({ name: 'Final', legs: 1, pairs: nextPairs(3, 2), dates: [ko[3]], ties: [], left: 0 })
  } else {
    rounds.push({ name: 'Cuartos de final', legs: 1, pairs: KO16, dates: [ko[0]], ties: [], left: 0 })
    rounds.push({ name: 'Semifinales', legs: 1, pairs: [['W1.1', 'W1.3'], ['W1.2', 'W1.4']], dates: [ko[1]], ties: [], left: 0 })
    rounds.push({ name: 'Final', legs: 1, pairs: nextPairs(2, 2), dates: [ko[2]], ties: [], left: 0 })
  }
  comp.stages.push({ type: 'ko', name: 'Eliminatorias', seedFrom: 'groups', seedStage: 0, thirds: fmt === 48 ? 8 : fmt === 24 ? 4 : 0, rule: 'pens', neutralFinal: true, allNeutral: true, cur: 0, status: 'pending', left: 0, rounds })
  return comp
}
// Participantes de una fase final: los clasificados (o, si no hay clasificación, por nivel), con las sedes
function tourEntrants(st, comp, sIdx) {
  const s = comp.stages[sIdx]
  let teams = (st.intl?.q?.[comp.qkey] || []).filter((id) => st.clubs[id])
  if (comp.pick) {
    const p = comp.pick
    for (const [cf, n, fifa] of p) for (const id of confTeams(st, cf, { fifa: fifa !== false })) { if (teams.filter((x) => st.clubs[x].conf === cf).length >= n) break; if (!teams.includes(id)) teams.push(id) }
  }
  for (const h of comp.hosts || []) if (st.clubs[h] && !teams.includes(h)) teams.unshift(h)
  // si faltan (confederaciones con pocas selecciones), completan los mejores que no se han clasificado
  const want = comp.fmt
  if (teams.length < want) {
    const pool = byRating(st, NATIONS.filter((n) => n.fifa && st.clubs[n.id] && (st.ntSquads?.[n.id]?.length || 0) >= 16 && !teams.includes(n.id) && (comp.conf === 'FIFA' || n.conf === comp.conf || (comp.family === 'CA' && n.conf === 'CONCACAF'))).map((n) => n.id))
    while (teams.length < want && pool.length) teams.push(pool.shift())
  }
  teams = teams.slice(0, want)
  const G = Math.max(1, Math.floor(teams.length / 4))
  const groups = potDraw(st, teams, G, { hosts: comp.hosts || [], confRule: comp.confRule })
  s.groups = groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t }))
}

// ───── fases de clasificación por grupos (ida y vuelta) ─────
// Plan persistente (para las que duran dos temporadas): grupos y jornadas; cada temporada se juegan las suyas y la
// clasificación sigue con lo acumulado
function makePlan(st, key, groups) {
  const plan = { key, groups: groups.map((g) => ({ name: g.name, teams: g.teams, rounds: roundRobin(g.teams, 2) })) }
  st.intl.plans[key] = plan
  return plan
}
function fixedFromPlan(plan, roundIdx, dates) {
  const out = []
  plan.groups.forEach((g, gi) => {
    roundIdx.forEach((r, k) => {
      const pairs = g.rounds[r]
      if (!pairs || !dates[k]) return
      for (const [h, a] of pairs) out.push({ group: gi, md: r + 1, date: dates[k], h, a })
    })
  })
  return out
}
function carryOf(st, key) {
  return st.intl?.carry?.[key] || []
}
// Guarda (al acabar la temporada) la clasificación de las fases que siguen la temporada siguiente
export function saveNationalState(st) {
  if (!st.intl) return
  for (const comp of Object.values(st.comps)) {
    if (comp.kind !== 'nt' || !comp.carryKey) continue
    const sIdx = comp.stages.findIndex((s) => s.type === 'rr')
    const s = comp.stages[sIdx]
    if (!s?.groups?.length) continue
    st.intl.carry[comp.carryKey] = s.groups.map((g, gi) => {
      const rows = groupTable(st, comp, sIdx, gi)
      return Object.fromEntries(rows.map((r) => [r.id, { pts: r.pts, gf: r.gf, gc: r.gc, pj: r.pj, g: r.g, e: r.e, p: r.p, form: r.form, full: true }]))
    })
  }
}

// ───── Liga de Naciones ─────
const UNL_2026 = [
  ['A', [['FRA', 'ITA', 'BEL', 'TUR'], ['GER', 'NED', 'SRB', 'GRE'], ['ESP', 'CRO', 'ENG', 'CZE'], ['POR', 'DEN', 'NOR', 'WAL']]],
  ['B', [['SCO', 'SUI', 'SVN', 'MKD'], ['HUN', 'UKR', 'GEO', 'NIR'], ['ISR', 'AUT', 'IRL', 'KVX'], ['POL', 'BIH', 'ROU', 'SWE']]],
  ['C', [['ALB', 'FIN', 'BLR', 'SMR'], ['MNE', 'ARM', 'CYP', 'LVA'], ['KAZ', 'SVK', 'FRO', 'MDA'], ['ISL', 'BUL', 'EST', 'LUX']]],
  ['D', [['GIB', 'MLT', 'AND'], ['LTU', 'AZE', 'LIE']]],
]
function unlLeagues(st, Y) {
  if (Y === 2026) return UNL_2026.map(([L, gs]) => [L, gs.map((g) => g.map(idOf).filter((id) => id && st.clubs[id]))])
  // ediciones siguientes: las ligas que salieron de la anterior (ascensos y descensos), sorteadas por bombos
  const all = confTeams(st, 'UEFA')
  const lv = st.intl.unl || { A: all.slice(0, 16), B: all.slice(16, 32), C: all.slice(32, 48), D: all.slice(48) }
  const placed = new Set(Object.values(lv).flat())
  for (const id of all) if (!placed.has(id)) lv.D.push(id)
  return ['A', 'B', 'C', 'D'].map((L) => {
    const ids = lv[L].filter((id) => st.clubs[id])
    if (!ids.length) return [L, []]
    const G = L === 'D' ? Math.max(1, Math.round(ids.length / 3)) : Math.max(1, Math.round(ids.length / 4))
    return [L, potDraw(st, ids, G)]
  }).filter(([, gs]) => gs.length)
}
function buildUNL(st, Y, W) {
  const leagues = unlLeagues(st, Y)
  const comp = ntComp(st, 'UNL', `Liga de Naciones de la UEFA ${Y}/${String((Y + 1) % 100).padStart(2, '0')}`, { conf: 'UEFA', family: 'UNL', short: 'Liga de Naciones', abbr: 'UNL', edition: Y })
  const groups = []
  for (const [L, gs] of leagues) gs.forEach((teams, i) => { if (teams.length >= 2) groups.push({ name: `Liga ${L} · Grupo ${L}${i + 1}`, teams, league: L }) })
  comp.leagues = leagues.map(([L, gs]) => [L, gs.length])
  comp.stages.push({ type: 'rr', name: 'Fase de liga', cycles: 2, groups, dates: [...W.sepoct.dates, ...W.nov.dates], nRounds: 6, status: 'pending', left: 0,
    zones: [{ from: 1, to: 1, kind: 'up', label: 'Cuartos de final (Liga A) · Ascenso' }, { from: 2, to: 2, kind: 'upq', label: 'Cuartos de final (Liga A)' }, { from: 4, to: 4, kind: 'down', label: 'Descenso' }] })
  comp.stages.push({ type: 'ko', name: 'Cuartos de final', seedFrom: 'groups', seedStage: 0, rule: 'pens', neutralFinal: false, noChampion: true, cur: 0, status: 'pending', left: 0,
    rounds: [{ name: 'Cuartos de final', legs: 2, pairs: KO16, dates: W.mar.dates, ties: [], left: 0 }] })
  comp.stages.push({ type: 'ko', name: 'Fase final', seedFrom: 'list', seedsKey: 'unlF4', rule: 'pens', neutralFinal: true, allNeutral: true, cur: 0, status: 'pending', left: 0,
    rounds: [{ name: 'Semifinales', legs: 1, pairs: [['S1', 'S2'], ['S3', 'S4']], dates: [W.jun.sf, W.jun.sf2], multiDate: true, ties: [], left: 0 }, { name: 'Final', legs: 1, pairs: [['W1.1', 'W1.2']], dates: [W.jun.f], ties: [], left: 0 }] })
}
function unlF4(st, comp, sIdx) {
  const qf = comp.stages[1]
  comp.stages[sIdx].seeds = shuffle(qf.rounds[0].ties.map((t) => t.w).filter((x) => x != null))
}
// Ascensos y descensos para la siguiente edición
function unlNextLeagues(st, comp) {
  const s = comp.stages[0]
  const tables = s.groups.map((g, gi) => ({ L: g.league, rows: groupTable(st, comp, 0, gi) }))
  const lv = { A: [], B: [], C: [], D: [] }
  for (const t of tables) lv[t.L].push(...t.rows.map((r) => r.id))
  const up = { B: 'A', C: 'B', D: 'C' }, down = { A: 'B', B: 'C', C: 'D' }
  for (const t of tables) {
    const first = t.rows[0]?.id, last = t.rows[t.rows.length - 1]?.id
    if (up[t.L] && first != null) { lv[t.L] = lv[t.L].filter((x) => x !== first); lv[up[t.L]].push(first) }
    if (down[t.L] && last != null && t.rows.length >= 4) { lv[t.L] = lv[t.L].filter((x) => x !== last); lv[down[t.L]].push(last) }
  }
  st.intl.unl = lv
}

// ───── Eurocopa: clasificación (dos temporadas), repesca y fase final ─────
// Grupos: tantos de cinco como haga falta para 12 grupos; los ocho de los cuartos de la Liga de Naciones, en grupos de cuatro
function uefaQualDraw(st, key, { exclude = [] } = {}) {
  const teams = confTeams(st, 'UEFA').filter((id) => !exclude.includes(id))
  const G = 12
  const n5 = Math.max(0, Math.min(G, teams.length - 4 * G))
  const sizes = Array.from({ length: G }, (_, i) => (i < G - n5 ? 4 : 5))
  const unl = st.comps.UNL
  const qf = unl ? [0, 1, 2, 3].flatMap((gi) => (unl.stages[0].groups[gi] ? groupTable(st, unl, 0, gi).slice(0, 2).map((r) => r.id) : [])).filter((id) => teams.includes(id)) : []
  const groups = Array.from({ length: G }, () => [])
  qf.forEach((id, i) => groups[i % (G - n5)].push(id))
  const rest = byRating(st, teams.filter((t) => !qf.includes(t)))
  while (rest.length) {
    const pot = shuffle(rest.splice(0, G))
    for (const t of pot) {
      const g = shuffle([...Array(G).keys()]).filter((x) => groups[x].length < sizes[x]).sort((a, b) => groups[a].length - groups[b].length)[0]
      if (g != null) groups[g].push(t)
    }
  }
  return makePlan(st, key, groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t })))
}
function euroQual1(st, comp, sIdx) {
  const s = comp.stages[sIdx]
  const plan = uefaQualDraw(st, comp.carryKey)
  s.groups = plan.groups.map((g) => ({ name: g.name, teams: g.teams }))
  const W = fifaWindows(st.seasonYear)
  // los grupos de cinco juegan las jornadas 1–4 (marzo y junio); los de cuatro empiezan la temporada que viene
  s.fixed = fixedFromPlan({ groups: plan.groups.map((g) => (g.teams.length === 5 ? g : { ...g, rounds: [] })) }, [0, 1, 2, 3], [...W.mar.dates, ...W.jun.dates])
}
function buildEuroQualPart1(st, Y, edition) {
  const comp = ntComp(st, 'EUROQ', `Clasificación para la Eurocopa ${edition}`, { conf: 'UEFA', family: 'EUROQ', short: `Clasif. Eurocopa ${edition}`, abbr: 'EUROQ', edition, level: 2 })
  comp.carryKey = `EUROQ${edition}`
  comp.stages.push({ type: 'rr', name: 'Fase de grupos (jornadas 1–4)', entrantsKey: 'euroq1', cycles: 2, groups: [], dates: [], nRounds: 10, status: 'pending', left: 0,
    waitFor: st.comps.UNL ? [['UNL', 0]] : null, zones: [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Clasificado o repesca' }] })
}
function buildEuroQualPart2(st, Y, edition) {
  const key = `EUROQ${edition}`
  const plan = st.intl.plans[key]
  if (!plan) return
  const W = fifaWindows(Y)
  const carry = carryOf(st, key)
  const comp = ntComp(st, 'EUROQ', `Clasificación para la Eurocopa ${edition}`, { conf: 'UEFA', family: 'EUROQ', short: `Clasif. Eurocopa ${edition}`, abbr: 'EUROQ', edition, level: 2, qual: { key: `EURO${edition}`, kind: 'euro' } })
  const fixed = []
  plan.groups.forEach((g, gi) => {
    const rIdx = g.teams.length === 5 ? [4, 5, 6, 7, 8, 9] : [0, 1, 2, 3, 4, 5]
    rIdx.forEach((r, k) => { for (const [h, a] of g.rounds[r] || []) fixed.push({ group: gi, md: r + 1, date: [...W.sepoct.dates, ...W.nov.dates][k], h, a }) })
  })
  comp.stages.push({ type: 'rr', name: 'Fase de grupos', cycles: 2, groups: plan.groups.map((g, gi) => ({ name: g.name, teams: g.teams, carry: carry[gi] || null })), fixed, dates: [], nRounds: 10, status: 'pending', left: 0,
    zones: [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Clasificado (8 mejores) o repesca' }] })
  comp.stages.push({ type: 'ko', name: 'Repesca', seedFrom: 'list', seedsKey: 'euroPO', rule: 'pens', neutralFinal: false, noChampion: true, cur: 0, status: 'pending', left: 0,
    rounds: [{ name: 'Repesca', legs: 2, pairs: [['S1', 'S8'], ['S2', 'S7'], ['S3', 'S6'], ['S4', 'S5']], dates: W.mar.dates, ties: [], left: 0 }] })
}
// segundos de grupo ordenados por puntos por partido (los grupos tienen distinto tamaño)
function runnersUp(st, comp, sIdx) {
  const s = comp.stages[sIdx]
  return s.groups.map((g, gi) => groupTable(st, comp, sIdx, gi)[1]).filter(Boolean)
    .sort((a, b) => b.pts / Math.max(1, b.pj) - a.pts / Math.max(1, a.pj) || b.dg / Math.max(1, b.pj) - a.dg / Math.max(1, a.pj))
}
function euroPO(st, comp, sIdx) {
  const ru = runnersUp(st, comp, 0)
  const thirds = comp.stages[0].groups.map((g, gi) => groupTable(st, comp, 0, gi)[2]).filter(Boolean)
    .sort((a, b) => b.pts / Math.max(1, b.pj) - a.pts / Math.max(1, a.pj) || b.dg - a.dg)
  const teams = [...ru.slice(8).map((r) => r.id), ...thirds.map((r) => r.id)].slice(0, 8)
  comp.stages[sIdx].seeds = byRating(st, teams)
}

// ───── Mundial: clasificación por confederaciones, repesca intercontinental y fase final ─────
const WC_HOSTS = { 2030: ['ESP', 'POR', 'MAR'], 2034: ['KSA'] }
const WC_AUTO = { 2030: ['ARG', 'URU', 'PAR'] } // centenario: un partido en Sudamérica
const WC_SLOTS = { UEFA: 16, CAF: 9, AFC: 8, CONMEBOL: 6, CONCACAF: 6, OFC: 1 }
const wcPre = (st, edition) => [...(WC_HOSTS[edition] || []), ...(WC_AUTO[edition] || [])].map(idOf).filter((id) => id && st.clubs[id])
const slotsLeft = (st, edition, conf) => WC_SLOTS[conf] - wcPre(st, edition).filter((id) => st.clubs[id].conf === conf).length
function addQualified(st, key, ids) {
  const q = (st.intl.q[key] = st.intl.q[key] || [])
  for (const id of ids) if (id != null && !q.includes(id)) q.push(id)
}
function addIC(st, edition, id) {
  if (id == null) return
  const k = `IC${edition}`
  const l = (st.intl.next[k] = st.intl.next[k] || [])
  if (!l.includes(id)) l.push(id)
}

// Grupos de una confederación jugados en una temporada (ida y vuelta, todas las ventanas: hasta 10 jornadas)
function confGroups(st, id, name, { conf, family, edition, teams, G, qual, W, short }) {
  const comp = ntComp(st, id, name, { conf, family, edition, qual, short, abbr: 'WCQ', level: 2 })
  const groups = potDraw(st, teams, G)
  comp.stages.push({ type: 'rr', name: 'Fase de grupos', cycles: 2, groups: groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t })), dates: [...W.sepoct.dates, ...W.nov.dates, ...W.mar.dates, ...W.jun.dates], nRounds: 10, status: 'pending', left: 0,
    zones: qual?.top === 2 ? [{ from: 1, to: 2, kind: 'up', label: 'Clasificado' }, { from: 3, to: 3, kind: 'upq', label: 'Repesca (el mejor tercero)' }] : [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Repesca (el mejor segundo)' }] })
  return comp
}
function buildWCQualPart1(st, Y, edition, W) {
  const pre = wcPre(st, edition)
  // UEFA: sorteo tras la fase de liga de la Liga de Naciones; los grupos de cinco juegan marzo y junio
  const uq = ntComp(st, 'WCQ-UEFA', `Clasificación para el Mundial ${edition} · UEFA`, { conf: 'UEFA', family: 'WCQ', short: `Clasif. Mundial ${edition} (UEFA)`, abbr: 'WCQ', edition, level: 2 })
  uq.carryKey = `WCQU${edition}`
  uq.stages.push({ type: 'rr', name: 'Fase de grupos (jornadas 1–4)', entrantsKey: 'wcqU1', cycles: 2, groups: [], dates: [], nRounds: 10, status: 'pending', left: 0,
    waitFor: st.comps.UNL ? [['UNL', 0]] : null, zones: [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Repesca' }] })
  // CONMEBOL: liga de todos contra todos (jornadas 1–10 esta temporada)
  const sa = confTeams(st, 'CONMEBOL').filter((id) => !pre.includes(id))
  if (sa.length >= 2) {
    const plan = makePlan(st, `WCQS${edition}`, [{ name: 'Liga sudamericana', teams: sa }])
    const comp = ntComp(st, 'WCQ-CONMEBOL', `Clasificación para el Mundial ${edition} · CONMEBOL`, { conf: 'CONMEBOL', family: 'WCQ', short: `Clasif. Mundial ${edition} (CONMEBOL)`, abbr: 'WCQ', edition, level: 2 })
    comp.carryKey = `WCQS${edition}`
    const dates = [...W.sepoct.dates, ...W.nov.dates, ...W.mar.dates, ...W.jun.dates]
    const n = Math.min(10, plan.groups[0].rounds.length)
    comp.stages.push({ type: 'rr', name: 'Liga sudamericana', cycles: 2, groups: [{ name: 'Liga sudamericana', teams: sa }], fixed: fixedFromPlan(plan, [...Array(n).keys()], dates), dates: [], nRounds: plan.groups[0].rounds.length, status: 'pending', left: 0,
      zones: [{ from: 1, to: slotsLeft(st, edition, 'CONMEBOL'), kind: 'up', label: 'Clasificado' }, { from: slotsLeft(st, edition, 'CONMEBOL') + 1, to: slotsLeft(st, edition, 'CONMEBOL') + 1, kind: 'upq', label: 'Repesca intercontinental' }] })
  }
  // CAF, CONCACAF y AFC (tercera ronda): grupos en una temporada
  const caf = confTeams(st, 'CAF').filter((id) => !pre.includes(id))
  const cafSlots = slotsLeft(st, edition, 'CAF')
  if (caf.length >= cafSlots * 2) confGroups(st, 'WCQ-CAF', `Clasificación para el Mundial ${edition} · CAF`, { conf: 'CAF', family: 'WCQ', edition, teams: caf.slice(0, cafSlots * 6), G: cafSlots, qual: { key: `WC${edition}`, kind: 'groups', top: 1, ic: 'runner' }, W, short: `Clasif. Mundial ${edition} (CAF)` })
  const cc = confTeams(st, 'CONCACAF').filter((id) => !pre.includes(id)).slice(0, 18)
  if (cc.length >= 6) confGroups(st, 'WCQ-CONCACAF', `Clasificación para el Mundial ${edition} · CONCACAF`, { conf: 'CONCACAF', family: 'WCQ', edition, teams: cc, G: 3, qual: { key: `WC${edition}`, kind: 'groups', top: 2, ic: 'third' }, W, short: `Clasif. Mundial ${edition} (CONCACAF)` })
  const afc = confTeams(st, 'AFC').filter((id) => !pre.includes(id)).slice(0, 18)
  if (afc.length >= 6) confGroups(st, 'WCQ-AFC', `Clasificación para el Mundial ${edition} · AFC (3.ª ronda)`, { conf: 'AFC', family: 'WCQ', edition, teams: afc, G: 3, qual: { key: `WC${edition}`, kind: 'groups', top: 2, next: 'AFC4' }, W, short: `Clasif. Mundial ${edition} (AFC)` })
  // OFC: si solo hay una selección, pasa directamente
  const ofc = confTeams(st, 'OFC')
  if (ofc.length === 1) addQualified(st, `WC${edition}`, ofc)
  else if (ofc.length >= 2) confGroups(st, 'WCQ-OFC', `Clasificación para el Mundial ${edition} · OFC`, { conf: 'OFC', family: 'WCQ', edition, teams: ofc, G: 1, qual: { key: `WC${edition}`, kind: 'groups', top: 1, ic: 'runner' }, W, short: `Clasif. Mundial ${edition} (OFC)` })
}
function wcqU1(st, comp, sIdx) {
  const s = comp.stages[sIdx]
  const plan = uefaQualDraw(st, comp.carryKey, { exclude: wcPre(st, comp.edition) })
  s.groups = plan.groups.map((g) => ({ name: g.name, teams: g.teams }))
  const W = fifaWindows(st.seasonYear)
  s.fixed = fixedFromPlan({ groups: plan.groups.map((g) => (g.teams.length === 5 ? g : { ...g, rounds: [] })) }, [0, 1, 2, 3], [...W.mar.dates, ...W.jun.dates])
}
function buildWCQualPart2(st, Y, edition, W) {
  // UEFA: jornadas restantes y repesca (dos caminos: semifinal y final a partido único)
  const plan = st.intl.plans[`WCQU${edition}`]
  if (plan) {
    const carry = carryOf(st, `WCQU${edition}`)
    const comp = ntComp(st, 'WCQ-UEFA', `Clasificación para el Mundial ${edition} · UEFA`, { conf: 'UEFA', family: 'WCQ', short: `Clasif. Mundial ${edition} (UEFA)`, abbr: 'WCQ', edition, level: 2, qual: { key: `WC${edition}`, kind: 'uefa' } })
    const fixed = []
    plan.groups.forEach((g, gi) => {
      const rIdx = g.teams.length === 5 ? [4, 5, 6, 7, 8, 9] : [0, 1, 2, 3, 4, 5]
      rIdx.forEach((r, k) => { for (const [h, a] of g.rounds[r] || []) fixed.push({ group: gi, md: r + 1, date: [...W.sepoct.dates, ...W.nov.dates][k], h, a }) })
    })
    comp.stages.push({ type: 'rr', name: 'Fase de grupos', cycles: 2, groups: plan.groups.map((g, gi) => ({ name: g.name, teams: g.teams, carry: carry[gi] || null })), fixed, dates: [], nRounds: 10, status: 'pending', left: 0,
      zones: [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Repesca (8 mejores segundos)' }] })
    comp.stages.push({ type: 'ko', name: 'Repesca', seedFrom: 'list', seedsKey: 'wcqUPO', rule: 'pens', neutralFinal: false, noChampion: true, cur: 0, status: 'pending', left: 0,
      rounds: [{ name: 'Semifinales de la repesca', legs: 1, pairs: [['S1', 'S8'], ['S4', 'S5'], ['S2', 'S7'], ['S3', 'S6']], dates: [W.mar.dates[0]], ties: [], left: 0 }, { name: 'Finales de la repesca', legs: 1, pairs: [['W1.1', 'W1.2'], ['W1.3', 'W1.4']], dates: [W.mar.dates[1]], ties: [], left: 0 }] })
  }
  // CONMEBOL: jornadas restantes
  const sp = st.intl.plans[`WCQS${edition}`]
  if (sp) {
    const total = sp.groups[0].rounds.length
    if (total > 10) {
      const carry = carryOf(st, `WCQS${edition}`)
      const comp = ntComp(st, 'WCQ-CONMEBOL', `Clasificación para el Mundial ${edition} · CONMEBOL`, { conf: 'CONMEBOL', family: 'WCQ', short: `Clasif. Mundial ${edition} (CONMEBOL)`, abbr: 'WCQ', edition, level: 2, qual: { key: `WC${edition}`, kind: 'conmebol' } })
      const dates = [...W.sepoct.dates, ...W.nov.dates, ...W.mar.dates]
      const rIdx = [...Array(total - 10).keys()].map((k) => 10 + k)
      const s = slotsLeft(st, edition, 'CONMEBOL')
      comp.stages.push({ type: 'rr', name: 'Liga sudamericana', cycles: 2, groups: [{ name: 'Liga sudamericana', teams: sp.groups[0].teams, carry: carry[0] || null }], fixed: fixedFromPlan(sp, rIdx, dates), dates: [], nRounds: total, status: 'pending', left: 0,
        zones: [{ from: 1, to: s, kind: 'up', label: 'Clasificado' }, { from: s + 1, to: s + 1, kind: 'upq', label: 'Repesca intercontinental' }] })
    }
  }
  // AFC: cuarta ronda (dos grupos de tres: el primero pasa; el mejor segundo, a la repesca)
  const a4 = (st.intl.next[`AFC4${edition}`] || []).filter((id) => st.clubs[id])
  if (a4.length >= 4) {
    const comp = ntComp(st, 'WCQ-AFC4', `Clasificación para el Mundial ${edition} · AFC (4.ª ronda)`, { conf: 'AFC', family: 'WCQ', short: `Clasif. Mundial ${edition} (AFC, 4.ª)`, abbr: 'WCQ', edition, level: 2, qual: { key: `WC${edition}`, kind: 'groups', top: 1, ic: 'runner' } })
    const groups = potDraw(st, a4, 2)
    comp.stages.push({ type: 'rr', name: 'Cuarta ronda', cycles: 2, groups: groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t })), dates: [...W.sepoct.dates, ...W.nov.dates], nRounds: 6, status: 'pending', left: 0,
      zones: [{ from: 1, to: 1, kind: 'up', label: 'Clasificado' }, { from: 2, to: 2, kind: 'upq', label: 'Repesca (el mejor segundo)' }] })
  }
  // Repesca intercontinental (marzo): los dos mejores esperan en la final
  const ic = ntComp(st, 'WCQ-IC', `Repesca intercontinental del Mundial ${edition}`, { conf: 'FIFA', family: 'WCQ', short: `Repesca Mundial ${edition}`, abbr: 'WCQ', edition, level: 2, qual: { key: `WC${edition}`, kind: 'ic' } })
  const wait = ['WCQ-UEFA', 'WCQ-CONMEBOL', 'WCQ-AFC4'].filter((id) => st.comps[id]).map((id) => [id, 0])
  ic.stages.push({ type: 'ko', name: 'Repesca intercontinental', seedFrom: 'list', seedsKey: 'wcqIC', rule: 'pens', neutralFinal: true, allNeutral: true, noChampion: true, cur: 0, status: 'pending', left: 0, waitFor: wait,
    rounds: [{ name: 'Semifinales', legs: 1, pairs: [['S3', 'S6'], ['S4', 'S5']], dates: [W.mar.dates[0]], ties: [], left: 0 }, { name: 'Finales', legs: 1, pairs: [['S1', 'W1.2'], ['S2', 'W1.1']], dates: [W.mar.dates[1]], ties: [], left: 0 }] })
}
function wcqUPO(st, comp, sIdx) {
  comp.stages[sIdx].seeds = byRating(st, runnersUp(st, comp, 0).slice(0, 8).map((r) => r.id))
}
function wcqIC(st, comp, sIdx) {
  const ed = comp.edition
  // los que vienen de la temporada anterior (CAF, CONCACAF, OFC) y los de esta (CONMEBOL, AFC)
  const list = (st.intl.next[`IC${ed}`] || []).filter((id) => st.clubs[id] && !(st.intl.q[`WC${ed}`] || []).includes(id))
  const ranked = byRating(st, list)
  while (ranked.length < 6) {
    const extra = byRating(st, NATIONS.filter((n) => n.fifa && n.conf !== 'UEFA' && st.clubs[n.id] && (st.ntSquads?.[n.id]?.length || 0) >= 16 && !ranked.includes(n.id) && !(st.intl.q[`WC${ed}`] || []).includes(n.id)).map((n) => n.id))[0]
    if (extra == null) break
    ranked.push(extra)
  }
  comp.stages[sIdx].seeds = ranked.slice(0, 6)
}
function buildWorldCup(st, Y, edition) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  const waitFor = Object.values(st.comps).filter((c) => c.kind === 'nt' && c.family === 'WCQ').map((c) => [c.id, c.stages.length - 1])
  const comp = tournament(st, 'WC', `Mundial ${edition}`, { conf: 'FIFA', family: 'WC', edition, short: `Mundial ${edition}`, abbr: 'Mundial', size: 48, md: [D(6, 5), D(6, 9), D(6, 13)], ko: [D(6, 17), D(6, 20), D(6, 23), D(6, 26), D(6, 30)], waitFor,
    hosts: (WC_HOSTS[edition] || []).map(idOf).filter((id) => id && st.clubs[id]), confRule: true })
  comp.qkey = `WC${edition}`
  addQualified(st, comp.qkey, wcPre(st, edition))
}

// ───── torneos continentales ─────
const EURO_HOSTS = { 2028: ['ENG', 'SCO', 'WAL', 'IRL'], 2032: ['ITA', 'TUR'] }
function buildEuro(st, Y, edition) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  const comp = tournament(st, 'EURO', `Eurocopa ${edition}`, { conf: 'UEFA', family: 'EURO', edition, short: `Eurocopa ${edition}`, abbr: 'EURO', size: 24, md: [D(6, 9), D(6, 13), D(6, 17)], ko: [D(6, 21), D(6, 24), D(6, 27), D(6, 30)],
    waitFor: st.comps.EUROQ ? [['EUROQ', st.comps.EUROQ.stages.length - 1]] : null, hosts: [] })
  comp.qkey = `EURO${edition}`
  comp.hostsInfo = EURO_HOSTS[edition] || []
}
function buildCopaAmerica(st, Y, edition) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  tournament(st, 'CA', `Copa América ${edition}`, { conf: 'CONMEBOL', family: 'CA', edition, short: `Copa América ${edition}`, abbr: 'CA', size: 16, md: [D(6, 12), D(6, 16), D(6, 20)], ko: [D(6, 23), D(6, 26), D(6, 29)],
    pick: [['CONMEBOL', 10], ['CONCACAF', 6]] })
}
const AFCON_HOSTS = { 2027: ['KEN', 'TAN', 'UGA'] }
function buildAfcon(st, Y, edition, W, { qual = true } = {}) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  const hosts = (AFCON_HOSTS[edition] || []).map(idOf).filter((id) => id && st.clubs[id])
  const caf = confTeams(st, 'CAF')
  // clasificación (septiembre–noviembre): grupos de cuatro, pasan los dos primeros (y las sedes)
  if (caf.length > 24 && qual) {
    const teams = caf.filter((id) => !hosts.includes(id))
    const G = Math.min(12, Math.floor(teams.length / 4))
    const q = ntComp(st, 'AFCONQ', `Clasificación para la Copa Africana ${edition}`, { conf: 'CAF', family: 'AFCONQ', short: `Clasif. Copa Africana ${edition}`, abbr: 'CANQ', edition, level: 2, qual: { key: `AFCON${edition}`, kind: 'groups', top: 2 } })
    const groups = potDraw(st, teams.slice(0, G * 4), G)
    q.stages.push({ type: 'rr', name: 'Fase de grupos', cycles: 2, groups: groups.map((t, i) => ({ name: `Grupo ${GL[i]}`, teams: t })), dates: [...W.sepoct.dates, ...W.nov.dates], nRounds: 6, status: 'pending', left: 0,
      zones: [{ from: 1, to: 2, kind: 'up', label: 'Clasificado' }] })
  }
  const comp = tournament(st, 'AFCON', `Copa Africana de Naciones ${edition}`, { conf: 'CAF', family: 'AFCON', edition, short: `Copa Africana ${edition}`, abbr: 'CAN', size: 24, md: [D(6, 5), D(6, 9), D(6, 13)], ko: [D(6, 17), D(6, 21), D(6, 25), D(6, 29)],
    waitFor: st.comps.AFCONQ ? [['AFCONQ', 0]] : null, hosts, pick: st.comps.AFCONQ ? null : [['CAF', 24]] })
  comp.qkey = `AFCON${edition}`
}
const ASIAN_HOSTS = { 2027: ['KSA'] }
function buildAsianCup(st, Y, edition) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  tournament(st, 'ASIAN', `Copa Asiática ${edition}`, { conf: 'AFC', family: 'ASIAN', edition, short: `Copa Asiática ${edition}`, abbr: 'AFC', size: 24, md: [D(1, 8), D(1, 12), D(1, 16)], ko: [D(1, 20), D(1, 24), D(1, 28), D(2, 1)],
    hosts: (ASIAN_HOSTS[edition] || []).map(idOf).filter((id) => id && st.clubs[id]), pick: [['AFC', 24]] })
}
function buildGoldCup(st, Y, edition) {
  const y = Y + 1
  const D = (m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`
  tournament(st, 'GOLD', `Copa Oro de la CONCACAF ${edition}`, { conf: 'CONCACAF', family: 'GOLD', edition, short: `Copa Oro ${edition}`, abbr: 'Oro', size: 16, md: [D(6, 15), D(6, 19), D(6, 22)], ko: [D(6, 25), D(6, 27), D(6, 30)],
    pick: [['CONCACAF', 16, false]] })
}

// ───── al terminar cada competición: clasificados, repescas y ligas de la siguiente edición ─────
export function ntCompDone(st, comp) {
  if (comp.kind !== 'nt' || !st.intl) return []
  const q = comp.qual
  const out = []
  if (comp.family === 'UNL') unlNextLeagues(st, comp)
  if (!q) return out
  const ed = comp.edition
  const s0 = comp.stages[0]
  if (q.kind === 'euro') {
    const direct = s0.groups.map((g, gi) => groupTable(st, comp, 0, gi)[0]?.id)
    const ru = runnersUp(st, comp, 0).slice(0, 8).map((r) => r.id)
    const po = (comp.stages[1]?.rounds?.[0]?.ties || []).map((t) => t.w)
    out.push(...direct, ...ru, ...po)
  } else if (q.kind === 'uefa') {
    out.push(...s0.groups.map((g, gi) => groupTable(st, comp, 0, gi)[0]?.id))
    const fin = comp.stages[1]?.rounds?.[1]?.ties || []
    out.push(...fin.map((t) => t.w))
  } else if (q.kind === 'conmebol') {
    const t = groupTable(st, comp, 0, 0)
    const s = slotsLeft(st, ed, 'CONMEBOL')
    out.push(...t.slice(0, s).map((r) => r.id))
    addIC(st, ed, t[s]?.id)
  } else if (q.kind === 'groups') {
    const tables = s0.groups.map((g, gi) => groupTable(st, comp, 0, gi))
    for (const t of tables) out.push(...t.slice(0, q.top).map((r) => r.id))
    if (q.ic) {
      const pos = q.ic === 'third' ? 2 : 1
      const cand = tables.map((t) => t[pos]).filter(Boolean).sort((a, b) => b.pts / Math.max(1, b.pj) - a.pts / Math.max(1, a.pj) || b.dg - a.dg)[0]
      addIC(st, ed, cand?.id)
    }
    if (q.next === 'AFC4') st.intl.next[`AFC4${ed}`] = tables.flatMap((t) => t.slice(q.top, q.top + 2).map((r) => r.id))
  } else if (q.kind === 'ic') {
    out.push(...(comp.stages[0].rounds[1]?.ties || []).map((t) => t.w))
  }
  addQualified(st, q.key, out.filter((x) => x != null))
  return out.filter((x) => x != null)
}

export const NT_ENTRANTS = { tour: tourEntrants, euroq1: euroQual1, wcqU1, unlF4, euroPO, wcqUPO, wcqIC }

// ───── temporada: qué se juega cada año ─────
// from: partidas empezadas antes de que hubiera selecciones; solo se añade lo que aún no ha empezado
export function buildNational(st, Y, { from = null } = {}) {
  ensureNations(st)
  refreshSquads(st)
  const W = fifaWindows(Y)
  const ok = (d) => !from || d > from
  const c = ((Y - 2026) % 4 + 4) % 4 // 0: 2026/27 · 1: 2027/28 · 2: 2028/29 · 3: 2029/30
  if (Y % 2 === 0 && ok(W.sepoct.dates[0])) buildUNL(st, Y, W)
  if (c === 0 && ok(W.mar.dates[0])) buildEuroQualPart1(st, Y, Y + 2)
  if (c === 1 && ok(W.sepoct.dates[0])) buildEuroQualPart2(st, Y, Y + 1)
  if (c === 2 && ok(W.sepoct.dates[0])) buildWCQualPart1(st, Y, Y + 2, W)
  if (c === 3 && ok(W.sepoct.dates[0])) buildWCQualPart2(st, Y, Y + 1, W)
  if (c === 0 && ok(`${Y + 1}-01-08`)) buildAsianCup(st, Y, Y + 1)
  if ((Y + 1) % 2 === 1 && ok(`${Y + 1}-06-05`)) buildAfcon(st, Y, Y + 1, W, { qual: ok(W.sepoct.dates[0]) })
  if ((Y + 1) % 2 === 1 && ok(`${Y + 1}-06-15`)) buildGoldCup(st, Y, Y + 1)
  if (c === 1 && ok(`${Y + 1}-06-09`)) { buildEuro(st, Y, Y + 1); buildCopaAmerica(st, Y, Y + 1) }
  if (c === 3 && ok(`${Y + 1}-06-05`)) buildWorldCup(st, Y, Y + 1)
  void addD
}
