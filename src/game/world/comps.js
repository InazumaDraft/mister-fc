// Motor genérico de competiciones: liguillas, eliminatorias (ida/vuelta, prórroga y penaltis),
// rondas previas escalonadas, fase liga de sistema suizo y sorteos.
import { rand } from '../utils'

// ───────────── Índices de partidos (no se guardan: se reconstruyen bajo demanda) ─────────────
const idxCache = new WeakMap()
function addToIndex(ix, f) {
  ix.byId.set(f.id, f)
  let a = ix.byComp.get(f.comp)
  if (!a) ix.byComp.set(f.comp, (a = []))
  a.push(f)
  a = ix.byDate.get(f.date)
  if (!a) ix.byDate.set(f.date, (a = []))
  a.push(f)
  for (const c of [f.h, f.a]) {
    a = ix.byClub.get(c)
    if (!a) ix.byClub.set(c, (a = []))
    a.push(f)
  }
}
// Los partidos solo se añaden al final (cada ronda nueva de una copa o una eliminatoria): el índice se completa con los
// nuevos en lugar de rehacerse entero (con decenas de copas, rehacerlo en cada ronda costaba casi un 20 % del tiempo)
function index(st) {
  const fx = st.fixtures
  let ix = idxCache.get(fx)
  if (ix && ix.n < fx.length) {
    for (let i = ix.n; i < fx.length; i++) addToIndex(ix, fx[i])
    ix.n = fx.length
  } else if (!ix || ix.n !== fx.length) {
    ix = { n: fx.length, byId: new Map(), byComp: new Map(), byDate: new Map(), byClub: new Map() }
    for (const f of fx) addToIndex(ix, f)
    idxCache.set(fx, ix)
  }
  return ix
}
// Suelta el índice de los partidos actuales (al cambiar de temporada, para que la vieja no siga ocupando memoria)
export function dropFixtureIndex(st) { if (st?.fixtures) idxCache.delete(st.fixtures) }
export const fxById = (st, id) => index(st).byId.get(id)
export const fixturesOfComp = (st, compId) => index(st).byComp.get(compId) || []
export const fixturesOnDate = (st, date) => index(st).byDate.get(date) || []
export const fixturesOfClub = (st, clubId) => index(st).byClub.get(clubId) || []

// ───────────── Utilidades ─────────────
export function shuffle(a) {
  const arr = a.slice()
  for (let i = arr.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [arr[i], arr[j]] = [arr[j], arr[i]] }
  return arr
}
export const GL = 'ABCDEFGHIJKLMNOP'

// Liguilla por el método del círculo; con número impar de equipos uno descansa en cada jornada
export function roundRobin(ids, cycles = 1, doShuffle = true) {
  const teams = doShuffle ? shuffle(ids) : ids.slice()
  if (teams.length % 2) teams.push(null)
  const n = teams.length
  const base = []
  const arr = teams.slice()
  for (let r = 0; r < n - 1; r++) {
    const pairs = []
    for (let i = 0; i < n / 2; i++) {
      const a = arr[i], b = arr[n - 1 - i]
      if (a !== null && b !== null) pairs.push(r % 2 === 0 ? [a, b] : [b, a])
    }
    base.push(pairs)
    arr.splice(1, 0, arr.pop())
  }
  const out = []
  for (let c = 0; c < cycles; c++) out.push(...base.map((ps) => (c % 2 === 0 ? ps : ps.map(([a, b]) => [b, a]))))
  return out
}
export const rrRounds = (n, cycles) => (n % 2 ? n : n - 1) * cycles

// ───────────── Creación de partidos ─────────────
const dayAfter = (d) => { const t = new Date(d + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + 1); return t.toISOString().slice(0, 10) }
// (cuántos partidos se habrían quedado con una fecha pasada: para las pruebas)
export const fxGuard = { n: 0, ex: [] }
// Primer día en que se puede jugar un partido que se crea ahora: hoy o, si se está jugando el día (simDay), mañana
export function firstPlayableDate(st) {
  return st.simDate ? dayAfter(st.simDate) : st.date
}
export function addFixture(st, comp, sIdx, f) {
  st.fxSeq = (st.fxSeq || 0) + 1
  const fx = { id: st.fxSeq, comp: comp.id, stage: sIdx, r: null, ...f }
  // nunca con una fecha que ya ha pasado (una ronda que se sortea más tarde de lo previsto): ese partido no se jugaría
  // nunca y la competición —y con ella la temporada— no terminaría jamás
  if (fx.date && st.date) {
    const min = firstPlayableDate(st)
    if (fx.date < min) {
      fxGuard.n++
      if (fxGuard.ex.length < 20) fxGuard.ex.push(`${comp.id} ${fx.date}→${min}`)
      fx.date = min
    }
  }
  st.fixtures.push(fx)
  const stage = comp.stages[sIdx]
  stage.left = (stage.left || 0) + 1
  if (f.round != null) stage.rounds[f.round].left = (stage.rounds[f.round].left || 0) + 1
  return fx
}
// Se llama al registrar el resultado de un partido
export function markPlayed(st, f) {
  st.resN = (st.resN || 0) + 1
  const comp = st.comps[f.comp]
  if (!comp) return
  const stage = comp.stages[f.stage]
  stage.left--
  if (f.round != null) stage.rounds[f.round].left--
}

// Liguilla de un grupo con fechas
export function scheduleRR(st, comp, sIdx, gIdx, teams, cycles, dates, mdOffset = 0) {
  const rounds = roundRobin(teams, cycles)
  rounds.forEach((pairs, r) => {
    const date = dates[Math.min(r, dates.length - 1)]
    for (const [h, a] of pairs) addFixture(st, comp, sIdx, { group: gIdx, md: mdOffset + r + 1, date, h, a })
  })
  return rounds.length
}

// ───────────── Clasificaciones ─────────────
export function tableFrom(st, teams, fixtures, { carry = null, h2h = false, offset = 0 } = {}) {
  const rows = {}
  for (const id of teams) {
    const c = carry && carry[id]
    // c.full: la clasificación sigue de una temporada anterior (eliminatorias de selecciones), con sus partidos jugados
    rows[id] = { id, pj: c?.pj || 0, g: c?.g || 0, e: c?.e || 0, p: c?.p || 0, gf: c ? c.gf : 0, gc: c ? c.gc : 0, pts: c ? c.pts : 0, carry: c && !c.full ? c.pts : 0, form: c?.form ? c.form.slice() : [], home: { pts: 0, pj: 0 }, away: { pts: 0, pj: 0 } }
  }
  const played = fixtures.filter((f) => f.r).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.id - b.id))
  for (const f of played) {
    const h = rows[f.h], a = rows[f.a]
    if (!h || !a) continue
    const hs = f.r.hs90 ?? f.r.hs, as = f.r.as90 ?? f.r.as
    h.pj++; a.pj++; h.gf += hs; h.gc += as; a.gf += as; a.gc += hs
    h.home.pj++; a.away.pj++
    if (hs > as) { h.g++; a.p++; h.pts += 3; h.home.pts += 3; h.form.push('V'); a.form.push('D') }
    else if (hs < as) { a.g++; h.p++; a.pts += 3; a.away.pts += 3; h.form.push('D'); a.form.push('V') }
    else { h.e++; a.e++; h.pts++; a.pts++; h.home.pts++; a.away.pts++; h.form.push('E'); a.form.push('E') }
  }
  const list = Object.values(rows)
  for (const r of list) { r.dg = r.gf - r.gc; r.form = r.form.slice(-5) }
  const name = (id) => (st.clubs[id] ? st.clubs[id].name : String(id))
  list.sort((x, y) => y.pts - x.pts)
  const out = []
  let i = 0
  while (i < list.length) {
    let j = i
    while (j + 1 < list.length && list[j + 1].pts === list[i].pts) j++
    const group = list.slice(i, j + 1)
    if (group.length > 1) {
      let hh = null
      if (h2h) {
        const ids = new Set(group.map((r) => r.id))
        hh = {}
        for (const r of group) hh[r.id] = { pts: 0, dg: 0 }
        for (const f of played) {
          if (!ids.has(f.h) || !ids.has(f.a)) continue
          const hs = f.r.hs90 ?? f.r.hs, as = f.r.as90 ?? f.r.as
          hh[f.h].dg += hs - as; hh[f.a].dg += as - hs
          if (hs > as) hh[f.h].pts += 3; else if (hs < as) hh[f.a].pts += 3; else { hh[f.h].pts++; hh[f.a].pts++ }
        }
      }
      group.sort((x, y) => (hh ? hh[y.id].pts - hh[x.id].pts || hh[y.id].dg - hh[x.id].dg : 0) || y.dg - x.dg || y.gf - x.gf || name(x.id).localeCompare(name(y.id)))
    }
    out.push(...group)
    i = j + 1
  }
  out.forEach((r, k) => { r.pos = k + 1 + offset; r.gpos = k + 1 })
  return out
}

export function groupTable(st, comp, sIdx, gIdx = 0) {
  const stage = comp.stages[sIdx]
  const g = stage.groups[gIdx]
  const fx = fixturesOfComp(st, comp.id).filter((f) => f.stage === sIdx && (f.group ?? 0) === gIdx)
  return tableFrom(st, g.teams, fx, { carry: g.carry, h2h: comp.h2h, offset: g.offset || 0 })
}

// Clasificación conjunta de varias fases (tabla anual, etc.)
export function combinedTable(st, comp, stageIdxs, teams) {
  const set = new Set(stageIdxs)
  const fx = fixturesOfComp(st, comp.id).filter((f) => set.has(f.stage) && f.group != null)
  return tableFrom(st, teams, fx, { h2h: comp.h2h })
}

// ───────────── Eliminatorias ─────────────
export function resolveRef(stage, ref) {
  if (typeof ref === 'number') return ref
  if (ref == null) return null
  let m = /^S(\d+)$/.exec(ref)
  if (m) return stage.seeds?.[Number(m[1]) - 1] ?? null
  m = /^([WL])(\d+)\.(\d+)$/.exec(ref)
  if (m) {
    const t = stage.rounds[Number(m[2]) - 1]?.ties?.[Number(m[3]) - 1]
    return t ? (m[1] === 'W' ? t.w : t.l) : null
  }
  return stage.gpos?.[ref] ?? null
}

export function makeTie(st, comp, sIdx, r, t, a, b) {
  const stage = comp.stages[sIdx]
  const R = stage.rounds[r]
  let rule = R.rule || stage.rule || 'pens'
  // play-offs con equipos de la misma liga: el mejor clasificado juega la vuelta (o el partido único) en casa y, con las
  // reglas «seed»/«etseed», pasa en caso de empate; con la misma posición se decide por penaltis
  const pa = stage.seedPos?.[a], pb = stage.seedPos?.[b]
  if (pa && pb && pa[0] === pb[0]) {
    if (pb[1] < pa[1]) [a, b] = [b, a]
    else if (pa[1] === pb[1] && (rule === 'etseed' || rule === 'seed')) rule = 'pens'
  }
  const tie = { id: `${comp.id}:${sIdx}:${r}:${t}`, a, b, w: null, l: null, fx: [] }
  if (a == null || b == null) { tie.w = a ?? b; tie.bye = true; return tie }
  const isFinal = r === stage.rounds.length - 1
  if (R.legs === 2) {
    const f1 = addFixture(st, comp, sIdx, { round: r, tie: tie.id, leg: 1, date: R.dates[0], h: b, a })
    // (si la ida se ha tenido que retrasar, la vuelta va al menos tres días después)
    let d2 = R.dates[1]
    if (f1.date && (!d2 || d2 <= f1.date)) { d2 = f1.date; for (let k = 0; k < 3; k++) d2 = dayAfter(d2) }
    const f2 = addFixture(st, comp, sIdx, { round: r, tie: tie.id, leg: 2, date: d2, h: a, a: b, ko: isFinal && rule === 'seed' && comp.country !== 'ITA' ? 'pens' : rule, prev: f1.id })
    tie.fx = [f1.id, f2.id]
  } else {
    // sedes neutrales: la final (si así se juega) o toda la competición (supercopas fuera de casa, Intercontinental…)
    const neutral = (isFinal && stage.neutralFinal) || stage.allNeutral || R.neutral
    const date = R.multiDate ? (R.dates[t] ?? R.dates[0]) : R.dates[0]
    const f = addFixture(st, comp, sIdx, { round: r, tie: tie.id, leg: 0, date, h: a, a: b, ko: isFinal && rule === 'seed' ? 'pens' : rule, neutral: neutral || undefined })
    tie.fx = [f.id]
  }
  return tie
}

export function createKORound(st, comp, sIdx, r) {
  const stage = comp.stages[sIdx]
  const R = stage.rounds[r]
  R.ties = R.pairs.map(([ra, rb], t) => makeTie(st, comp, sIdx, r, t, resolveRef(stage, ra), resolveRef(stage, rb)))
  stage.cur = r
}

// Ganador de una eliminatoria ya disputada
export function resolveTie(st, tie) {
  if (tie.w != null) return true
  const fs = tie.fx.map((id) => fxById(st, id))
  if (fs.some((f) => !f || !f.r)) return false
  let ga = 0, gb = 0
  for (const f of fs) { if (f.h === tie.a) { ga += f.r.hs; gb += f.r.as } else { ga += f.r.as; gb += f.r.hs } }
  tie.agg = [ga, gb]
  const last = fs[fs.length - 1]
  if (ga !== gb) tie.w = ga > gb ? tie.a : tie.b
  else if (last.r.pens) tie.w = last.r.pens[0] > last.r.pens[1] ? last.h : last.a
  else tie.w = tie.a // ventaja del mejor clasificado
  tie.l = tie.w === tie.a ? tie.b : tie.a
  return true
}

// Marcador global previo al partido decisivo (desde el punto de vista del local de f)
export function aggregateBefore(st, f) {
  if (!f.prev) return null
  const p = fxById(st, f.prev)
  if (!p || !p.r) return null
  return p.h === f.h ? [p.r.hs, p.r.as] : [p.r.as, p.r.hs]
}

// ───────────── Sorteos ─────────────
export function drawPairs(st, teams, rating) {
  const sorted = teams.slice().sort((a, b) => rating(b) - rating(a))
  const half = Math.floor(sorted.length / 2)
  const seeded = sorted.slice(0, half)
  const unseeded = shuffle(sorted.slice(half))
  const pairs = []
  for (const a of seeded) {
    let k = unseeded.findIndex((b) => st.clubs[b]?.country !== st.clubs[a]?.country)
    if (k < 0) k = 0
    pairs.push([a, unseeded.splice(k, 1)[0]])
  }
  for (const x of unseeded) pairs.push([x, null])
  return pairs
}

// Grupos por bombos (evitando rivales del mismo país cuando se puede)
export function drawGroups(st, teams, G, rating) {
  const sorted = teams.slice().sort((a, b) => rating(b) - rating(a))
  const size = Math.ceil(sorted.length / G)
  let best = null, bestBad = 1e9
  for (let attempt = 0; attempt < 60; attempt++) {
    const groups = Array.from({ length: G }, () => [])
    for (let p = 0; p < size; p++) {
      const pot = shuffle(sorted.slice(p * G, (p + 1) * G))
      const order = shuffle([...Array(G).keys()])
      for (const t of pot) {
        let gi = order.find((g) => groups[g].length === p && !groups[g].some((x) => st.clubs[x]?.country === st.clubs[t]?.country))
        if (gi == null) gi = order.find((g) => groups[g].length === p)
        if (gi == null) gi = order[0]
        groups[gi].push(t)
      }
    }
    let bad = 0
    for (const g of groups) for (let i = 0; i < g.length; i++) for (let j = i + 1; j < g.length; j++) if (st.clubs[g[i]]?.country === st.clubs[g[j]]?.country) bad++
    if (bad < bestBad) { best = groups; bestBad = bad }
    if (!bad) break
  }
  return best
}

// ───────────── Plan de rondas previas ─────────────
// N equipos deben producir S clasificados en R rondas; todos juegan al menos una eliminatoria.
// Devuelve d[0..R-1]: entrantes en cada ronda (los más fuertes entran más tarde).
function planRounds(N, S, R, memo = new Map()) {
  const key = `${N},${S},${R}`
  if (memo.has(key)) return memo.get(key)
  let res = null
  if (S <= 0 || N <= 0) res = null
  else if (R === 1) res = N === 2 * S ? [N] : null
  else if (N <= S * Math.pow(2, R) && N >= 2 * S + 1) {
    for (let dR = 2 * S - 1; dR >= 0 && !res; dR--) {
      const rest = planRounds(N - dR, 2 * S - dR, R - 1, memo)
      if (rest) res = [...rest, dR]
    }
  }
  memo.set(key, res)
  return res
}
// Reparte N equipos (ordenados de más a menos fuertes) entre pase directo y rondas previas.
// Devuelve { direct: k, plan: [d1..dR] } o null.
export function ladderPlan(N, S, Rmax, minDirect = 0) {
  if (N <= S) return { direct: N, plan: [] }
  const tryK = (k) => {
    for (let R = Rmax; R >= 1; R--) {
      const p = planRounds(N - k, S - k, R)
      if (p) return { direct: k, plan: p }
    }
    return null
  }
  for (let k = Math.min(minDirect, S - 1); k < S; k++) { const r = tryK(k); if (r) return r }
  for (let k = Math.min(minDirect, S - 1) - 1; k >= 0; k--) { const r = tryK(k); if (r) return r }
  return null
}

// ───────────── Fase liga (sistema suizo) ─────────────
// Orientación euleriana: cada equipo juega la mitad de partidos en casa
function orientEuler(n, edges) {
  const adj = Array.from({ length: n }, () => [])
  edges.forEach(([a, b], i) => { adj[a].push(i); adj[b].push(i) })
  const used = new Array(edges.length).fill(false)
  const out = new Array(edges.length)
  const ptr = new Array(n).fill(0)
  for (let s = 0; s < n; s++) {
    // Hierholzer iterativo
    const stack = [[s, -1]]
    while (stack.length) {
      const [v] = stack[stack.length - 1]
      while (ptr[v] < adj[v].length && used[adj[v][ptr[v]]]) ptr[v]++
      if (ptr[v] === adj[v].length) { stack.pop(); continue }
      const ei = adj[v][ptr[v]]
      used[ei] = true
      const [a, b] = edges[ei]
      const w = a === v ? b : a
      out[ei] = [v, w]
      stack.push([w, ei])
    }
  }
  return out
}

// Coloreado de aristas con D colores (cada color = una jornada) con cadenas de Kempe
function colorEdges(n, edges, D) {
  for (let attempt = 0; attempt < 60; attempt++) {
    const color = new Array(edges.length).fill(-1)
    const at = Array.from({ length: n }, () => new Map())
    const order = shuffle([...edges.keys()])
    let ok = true
    for (const ei of order) {
      const [u, v] = edges[ei]
      const freeU = [], freeV = []
      for (let c = 0; c < D; c++) { if (!at[u].has(c)) freeU.push(c); if (!at[v].has(c)) freeV.push(c) }
      const common = freeU.filter((c) => !at[v].has(c))
      if (common.length) {
        const c = common[Math.floor(rand() * common.length)]
        color[ei] = c; at[u].set(c, ei); at[v].set(c, ei)
        continue
      }
      let done = false
      for (const a of shuffle(freeU)) {
        for (const b of shuffle(freeV)) {
          // camino alternado a/b desde v
          const path = []
          let cur = v, col = a
          const seen = new Set()
          while (at[cur].has(col)) {
            const e = at[cur].get(col)
            if (seen.has(e)) break
            seen.add(e)
            path.push(e)
            const [x, y] = edges[e]
            cur = x === cur ? y : x
            col = col === a ? b : a
          }
          if (cur === u) continue
          for (const e of path) { const [x, y] = edges[e]; at[x].delete(color[e]); at[y].delete(color[e]) }
          for (const e of path) { color[e] = color[e] === a ? b : a; const [x, y] = edges[e]; at[x].set(color[e], e); at[y].set(color[e], e) }
          if (!at[u].has(a) && !at[v].has(a)) { color[ei] = a; at[u].set(a, ei); at[v].set(a, ei); done = true; break }
        }
        if (done) break
      }
      if (!done) { ok = false; break }
    }
    if (ok) return color
  }
  return null
}

// Cruces de la fase liga: P bombos, `perPot` rivales de cada bombo. Devuelve jornadas [[ [h,a], ...], ...]
export function swissSchedule(teams, pots, perPot, countryOf) {
  const n = teams.length
  const P = n / pots
  const D = pots * perPot
  let best = null
  for (let attempt = 0; attempt < 400; attempt++) {
    const potIdx = []
    for (let i = 0; i < pots; i++) potIdx.push(shuffle([...Array(P).keys()].map((x) => i * P + x)))
    const edges = []
    const seen = new Set()
    let bad = 0
    const add = (x, y) => {
      const k = x < y ? `${x}-${y}` : `${y}-${x}`
      if (seen.has(k) || x === y) return false
      seen.add(k)
      edges.push([x, y])
      if (countryOf(teams[x]) === countryOf(teams[y])) bad++
      return true
    }
    let valid = true
    for (let i = 0; i < pots && valid; i++) {
      for (let j = i; j < pots && valid; j++) {
        if (i === j) {
          if (perPot === 2) {
            const d = 1 + Math.floor(rand() * (P - 1))
            for (let x = 0; x < P; x++) if (!add(potIdx[i][x], potIdx[i][(x + d) % P])) valid = false
          } else {
            const h = P / 2
            for (let x = 0; x < h; x++) if (!add(potIdx[i][x], potIdx[i][x + h])) valid = false
          }
        } else {
          const offs = shuffle([...Array(P).keys()]).slice(0, perPot)
          for (let x = 0; x < P; x++) for (const c of offs) if (!add(potIdx[i][x], potIdx[j][(x + c) % P])) valid = false
        }
      }
    }
    if (!valid) continue
    // máximo dos rivales del mismo país por equipo
    const cnt = {}
    for (const [x, y] of edges) {
      const kx = `${x}:${countryOf(teams[y])}`, ky = `${y}:${countryOf(teams[x])}`
      cnt[kx] = (cnt[kx] || 0) + 1; cnt[ky] = (cnt[ky] || 0) + 1
    }
    bad += Object.values(cnt).filter((v) => v > 2).length * 0.5
    if (best && bad >= best.bad) continue
    const oriented = orientEuler(n, edges)
    const colors = colorEdges(n, oriented, D)
    if (!colors) continue
    const days = Array.from({ length: D }, () => [])
    oriented.forEach(([h, a], i) => days[colors[i]].push([teams[h], teams[a]]))
    best = { bad, days }
    if (bad === 0) break
  }
  return best ? best.days : null
}

// Liguilla parcial (cada equipo juega `games` partidos contra rivales distintos): grafo circulante
export function partialSchedule(teams, games, countryOf) {
  const n = teams.length
  let best = null
  for (let attempt = 0; attempt < 200; attempt++) {
    const order = shuffle(teams)
    const edges = []
    const half = games / 2
    for (let x = 0; x < n; x++) for (let d = 1; d <= half; d++) {
      const y = (x + d) % n
      if (d === n / 2 && x >= n / 2) continue
      edges.push([x, y])
    }
    let bad = 0
    for (const [x, y] of edges) if (countryOf(order[x]) === countryOf(order[y])) bad++
    if (best && bad >= best.bad) continue
    const oriented = orientEuler(n, edges)
    const colors = colorEdges(n, oriented, games)
    if (!colors) continue
    const days = Array.from({ length: games }, () => [])
    oriented.forEach(([h, a], i) => days[colors[i]].push([order[h], order[a]]))
    best = { bad, days }
    if (bad === 0) break
  }
  return best ? best.days : null
}
