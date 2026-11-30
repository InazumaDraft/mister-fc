// Índice club → jugadores y valoración rápida de equipos (para el simulador rápido y los sorteos).
// Las cachés no se guardan en la partida: se reconstruyen a partir de st.players.
import { POS_GROUP } from '../constants'

const cache = new WeakMap() // st.players → { map, dirty, ratings: Map(clubId → { date, ... }) }

function entry(st) {
  let e = cache.get(st.players)
  if (!e) { e = { map: null, dirty: true, ratings: new Map() }; cache.set(st.players, e) }
  if (e.dirty || !e.map) {
    const map = new Map()
    const all = Object.values(st.players)
    for (const p of all) {
      if (!map.has(p.club)) map.set(p.club, [])
      map.get(p.club).push(p)
    }
    e.map = map
    e.all = all
    e.dirty = false
    e.ratings.clear()
  }
  return e
}
// Lista de todos los jugadores (cacheada: el avance diario no reserva memoria)
export const allPlayers = (st) => entry(st).all
// Cambios incrementales del índice (sin reconstruirlo entero)
export function setClub(st, p, to) {
  const e = cache.get(st.players)
  const from = p.club
  p.club = to
  if (!e || e.dirty || !e.map) return
  if (from === to) return
  const a = e.map.get(from)
  if (a) { const i = a.indexOf(p); if (i >= 0) a.splice(i, 1) }
  if (!e.map.has(to)) e.map.set(to, [])
  e.map.get(to).push(p)
  e.ratings.delete(from); e.ratings.delete(to)
}
export function addPlayer(st, p) {
  st.players[p.id] = p
  const e = cache.get(st.players)
  if (!e || e.dirty || !e.map) return
  e.all.push(p)
  if (!e.map.has(p.club)) e.map.set(p.club, [])
  e.map.get(p.club).push(p)
  e.ratings.delete(p.club)
}
export function removePlayer(st, pid) {
  const p = st.players[pid]
  if (!p) return
  const e = cache.get(st.players)
  delete st.players[pid]
  if (!e || e.dirty || !e.map) return
  const k = e.all.indexOf(p)
  if (k >= 0) { e.all[k] = e.all[e.all.length - 1]; e.all.pop() }
  const a = e.map.get(p.club)
  if (a) { const i = a.indexOf(p); if (i >= 0) a.splice(i, 1) }
  e.ratings.delete(p.club)
}
export function invalidateSquads(st) {
  const e = cache.get(st.players)
  if (e) { e.dirty = true; e.ratings.clear() }
}
export function invalidateRating(st, clubId) {
  const e = cache.get(st.players)
  if (e) e.ratings.delete(clubId)
}
export const squadOf = (st, clubId) => (entry(st).map.get(clubId) || []).slice()
export const squadSize = (st, clubId) => (entry(st).map.get(clubId) || []).length
export const allSquads = (st) => entry(st).map

// Peso de cada demarcación como goleador / asistente (simulador rápido)
const SCORE_W = { PO: 0, CT: 0.5, LD: 0.55, LI: 0.55, MCD: 0.7, MC: 1.4, MD: 1.6, MI: 1.6, MP: 2.6, ED: 3, EI: 3, SD: 3.6, DC: 4.2 }
const ASSIST_W = { PO: 0.02, CT: 0.4, LD: 1.3, LI: 1.3, MCD: 1, MC: 2, MD: 2.2, MI: 2.2, MP: 3, ED: 2.6, EI: 2.6, SD: 2, DC: 1.6 }

// Once probable (4-3-3 genérico) y fuerza de ataque/defensa
// Selecciones nacionales (ids desde 30.000.000): su plantilla es la convocatoria del momento
export const NT_MIN = 30_000_000, NT_MAX = 31_000_000
export const isNTid = (id) => id > NT_MIN && id < NT_MAX
// Jugadores disponibles (sin lesionados ni sancionados) de un club o de una selección
export function availableOf(st, clubId) {
  const base = isNTid(clubId) ? (st.ntSquads?.[clubId] || []).map((id) => st.players[id]).filter(Boolean) : (entry(st).map.get(clubId) || [])
  return base.filter((p) => !p.injury && !(p.susp > 0))
}
// Once (4-3-3 genérico) y fuerza de ataque/defensa a partir de una lista de disponibles.
// sel: valor para elegir titulares (por defecto la media); eff: media efectiva en el partido (cansancio)
export function buildRating(sq, { sel = null, eff = null } = {}) {
  const by = { GK: [], DF: [], MF: [], FW: [] }
  for (const p of sq) by[POS_GROUP[p.pos] || 'MF'].push(p)
  let sv = null
  if (sel) { sv = new Map(); for (const p of sq) sv.set(p.id, sel(p)) }
  const cmp = sv ? (a, b) => sv.get(b.id) - sv.get(a.id) : (a, b) => b.ovr - a.ovr
  const ef = eff || ((p) => p.ovr)
  for (const k of Object.keys(by)) by[k].sort(cmp)
  const need = { GK: 1, DF: 4, MF: 3, FW: 3 }
  const xi = []
  const used = new Set()
  const vals = { GK: [], DF: [], MF: [], FW: [] }
  for (const g of ['GK', 'DF', 'MF', 'FW']) {
    for (const p of by[g].slice(0, need[g])) { xi.push(p); used.add(p.id); vals[g].push(ef(p)) }
  }
  // huecos: mejores restantes con penalización
  for (const g of ['GK', 'DF', 'MF', 'FW']) {
    while (vals[g].length < need[g]) {
      const rest = sq.filter((p) => !used.has(p.id)).sort(cmp)[0]
      if (!rest) { vals[g].push(g === 'GK' ? 35 : 45); continue }
      used.add(rest.id); xi.push(rest)
      vals[g].push(g === 'GK' ? ef(rest) * 0.55 : ef(rest) - 8)
    }
  }
  const avg = (a) => a.reduce((x, y) => x + y, 0) / a.length
  const gk = avg(vals.GK), df = avg(vals.DF), mf = avg(vals.MF), fw = avg(vals.FW)
  const all = [...vals.GK, ...vals.DF, ...vals.MF, ...vals.FW]
  const scorers = xi.map((p) => [p.id, (SCORE_W[p.pos] ?? 1) * Math.pow(Math.max(40, p.ovr) / 70, 4) * ((p.attrs?.ATA ?? 60) / 70)])
  const assisters = xi.map((p) => [p.id, (ASSIST_W[p.pos] ?? 1) * Math.pow(Math.max(40, p.ovr) / 70, 3) * Math.pow((p.attrs?.CRE ?? 60) / 70, 2)])
  // suplentes que suelen entrar
  const bench = sq.filter((p) => !used.has(p.id) && p.pos !== 'PO').sort((a, b) => b.ovr - a.ovr).slice(0, 5).map((p) => p.id)
  return {
    att: 0.12 * df + 0.4 * mf + 0.48 * fw,
    def: 0.28 * gk + 0.5 * df + 0.22 * mf,
    avg: avg(all), xi: xi.map((p) => p.id), scorers, assisters, bench, gk: by.GK[0]?.id || null,
  }
}
function computeRating(st, clubId) {
  return buildRating(availableOf(st, clubId))
}

export function clubRating(st, clubId) {
  const e = entry(st)
  let r = e.ratings.get(clubId)
  if (!r || r.date !== st.date) {
    r = computeRating(st, clubId)
    r.date = st.date
    e.ratings.set(clubId, r)
  }
  return r
}
export const ratingValue = (st, clubId) => clubRating(st, clubId).avg
