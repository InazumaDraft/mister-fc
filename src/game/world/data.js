// Datos estáticos del «Mundo»: países, ligas, clubes y jugadores (generados por scripts/build_world.py)
import world from '../../data/world/world.json'
import FA from '../../data/world/free_agents.json'

export const COUNTRIES = world.countries
export const LEAGUES = world.leagues
export const LEAGUE_BY_ID = Object.fromEntries(world.leagues.map((l) => [l.id, l]))
export const CLUB_BASE = Object.fromEntries(world.clubs.map((c) => [c.id, c]))
export const SEASON1 = world.season1
export const COEF_BASE = world.coef // [{code, seasons:[22/23, 23/24, 24/25, 25/26]}]

const F = world.playerFields
const IDX = Object.fromEntries(F.map((k, i) => [k, i]))

// Jugador base (objeto) a partir de la fila compacta
export function basePlayers() {
  return world.players.map((r) => ({
    id: r[IDX.id], name: r[IDX.name], short: r[IDX.short], pos: r[IDX.pos], nat: r[IDX.nat], flag: r[IDX.flag],
    birth: r[IDX.birth], num: r[IDX.num], height: r[IDX.height], foot: r[IDX.foot] || 'Derecho', value: r[IDX.value],
    wage: r[IDX.wage], contract: r[IDX.contract], ovr: r[IDX.ovr], pot: [r[IDX.potLo], r[IDX.potHi]], club: r[IDX.club],
    attrs: { ATA: r[IDX.ATA], TEC: r[IDX.TEC], TAC: r[IDX.TAC], DEF: r[IDX.DEF], CRE: r[IDX.CRE] },
  }))
}

// Agentes libres reales al empezar la temporada 2026/27 (scripts/fetch_free_agents.py: jugadores que FotMob da sin club),
// como en World Soccer Champs. Mismo formato que los demás, sin club (0) y con su último club.
export const FREE_AGENTS_V = FA.v || 1
export function baseFreeAgents() {
  const ix = Object.fromEntries(FA.fields.map((k, i) => [k, i]))
  return FA.players.map((r) => ({
    id: r[ix.id], name: r[ix.name], short: r[ix.short], pos: r[ix.pos], nat: r[ix.nat], flag: r[ix.flag],
    birth: r[ix.birth], num: r[ix.num], height: r[ix.height], foot: r[ix.foot] || 'Derecho', value: r[ix.value],
    wage: r[ix.wage], contract: r[ix.contract], ovr: r[ix.ovr], pot: [r[ix.potLo], r[ix.potHi]], club: 0,
    attrs: { ATA: r[ix.ATA], TEC: r[ix.TEC], TAC: r[ix.TAC], DEF: r[ix.DEF], CRE: r[ix.CRE] },
    exClub: FA.ex?.[r[ix.id]]?.[0] || null, exDate: FA.ex?.[r[ix.id]]?.[1] || null,
  }))
}

// Plantilla base de un club (ligera, para la pantalla de nueva partida)
let byClub = null
export function basePlayersOf(clubId) {
  if (!byClub) {
    byClub = new Map()
    for (const r of world.players) {
      const c = r[IDX.club]
      if (!byClub.has(c)) byClub.set(c, [])
      byClub.get(c).push(r)
    }
  }
  return (byClub.get(clubId) || []).map((r) => ({ id: r[IDX.id], name: r[IDX.name], pos: r[IDX.pos], flag: r[IDX.flag], nat: r[IDX.nat], ovr: r[IDX.ovr], num: r[IDX.num] }))
}
export const PLAYER_COUNT = world.players.length

// Con una partida en marcha, las filas base de los 100.000 jugadores ya no hacen falta (la partida tiene los suyos): se
// sueltan para que el navegador recupere esa memoria (en iPhone, Safari cierra la página si gasta demasiada). Para
// volver a la pantalla de «Nueva partida» se recarga la página.
let released = false
export function releaseBasePlayers() {
  if (released) return
  released = true
  world.players = []
  byClub = null
  rowById = null
}
export const basePlayersReleased = () => released

// Nombre, nombre corto y club de origen de cada jugador de la base (para poner al día partidas guardadas)
let rowById = null
export function baseInfoOf(id) {
  if (!rowById) {
    rowById = new Map()
    for (const r of world.players) rowById.set(r[IDX.id], r)
  }
  const r = rowById.get(id)
  return r ? { name: r[IDX.name], short: r[IDX.short], club: r[IDX.club] } : null
}

// Ligas por país ordenadas por categoría
export const LEAGUES_BY_COUNTRY = (() => {
  const out = {}
  for (const l of world.leagues) (out[l.country] = out[l.country] || []).push(l)
  for (const k of Object.keys(out)) out[k].sort((a, b) => a.tier - b.tier)
  return out
})()

// Liga superior / inferior del mismo país
export function upperLeague(lid) {
  const l = LEAGUE_BY_ID[lid]
  return (LEAGUES_BY_COUNTRY[l.country] || []).find((x) => x.tier === l.tier - 1) || null
}
export function lowerLeague(lid) {
  const l = LEAGUE_BY_ID[lid]
  return (LEAGUES_BY_COUNTRY[l.country] || []).find((x) => x.tier === l.tier + 1) || null
}

export const CONFEDERATIONS = {
  UEFA: 'Europa', CONMEBOL: 'Sudamérica', CONCACAF: 'Norteamérica', AFC: 'Asia', CAF: 'África', OFC: 'Oceanía',
}
