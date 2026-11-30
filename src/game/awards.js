// Premios individuales de fin de temporada, con el criterio de World Soccer Champs:
//  · Bota de Oro: puntos por cada gol de liga según el nivel de la liga (como la Bota de Oro europea: ×2 en las cinco
//    mejores ligas por coeficiente, ×1,5 de la 6.ª a la 22.ª y ×1 en el resto; en segunda división la mitad).
//  · Balón de Oro: favorece a los jugadores de más media de los mejores equipos y ligas; marcar muchísimos goles en una
//    gran liga casi lo asegura; los títulos (Champions, liga, Mundial…) suman y hay algo de azar.
//  · Guante de Oro: el mejor portero según su media, con algo de azar (la liga no influye).
import REAL from '../data/world/awards_real.json'
import { LEAGUE_BY_ID, COUNTRIES } from './world/data'
import { coefRanking } from './world/season'
import { rand } from './utils'

export const AWARDS = {
  bdo: { name: 'Balón de Oro', short: 'Balón de Oro' },
  bota: { name: 'Bota de Oro', short: 'Bota de Oro' },
  guante: { name: 'Guante de Oro', short: 'Guante de Oro' },
}
export const AWARD_KEYS = ['bdo', 'bota', 'guante']

// Factor de la liga para la Bota de Oro
export function leagueFactor(st, lid, rankMap) {
  const L = LEAGUE_BY_ID[lid]
  if (!L) return 0
  const tier = Number(L.tier) || 9
  if (tier >= 3) return 0
  let f = 1
  if (COUNTRIES[L.country]?.conf === 'UEFA') {
    const r = rankMap.get(L.country) || 99
    f = r <= 5 ? 2 : r <= 22 ? 1.5 : 1
  } else if (L.country === 'BRA' || L.country === 'ARG') f = 1.5
  return tier === 2 ? f * 0.5 : f
}

// Premios reales (Balón de Oro, Bota de Oro europea y Trofeo Yashin) de los jugadores que están en el juego
export function realAwards(pid) { return REAL.players?.[pid] || null }
// Todos los premios de un jugador (reales y de la partida), para su ficha
export function playerAwards(p) {
  const real = realAwards(p.id) || {}
  const mine = p.awards || {}
  return AWARD_KEYS.map((k) => {
    const r = (real[k] || []).map(String)
    const c = (mine[k] || []).map(String)
    return { key: k, name: AWARDS[k].name, real: r, career: c, n: r.length + c.length, last: c[c.length - 1] || r[r.length - 1] || null }
  }).filter((x) => x.n > 0)
}

// Cálculo al terminar la temporada
export function computeAwards(st, { label, nationalChamps = {} } = {}) {
  const rankMap = new Map(coefRanking(st).map((r, i) => [r.code, i + 1]))
  // goles de liga por jugador (todas las ligas en las que haya jugado) y puntos de Bota de Oro
  const league = new Map()
  for (const [cid, comp] of Object.entries(st.comps)) {
    if (comp.kind !== 'league') continue
    const f = leagueFactor(st, cid, rankMap)
    for (const [pid, e] of Object.entries(st.pstats[cid] || {})) {
      const x = league.get(pid) || { goals: 0, pts: 0, apps: 0, assists: 0, f: 0, lid: cid }
      x.goals += e[1]; x.assists += e[2]; x.apps += e[0]; x.pts += e[1] * f
      if (f >= x.f) { x.f = f; x.lid = cid }
      league.set(pid, x)
    }
  }
  // títulos de la temporada (club) y de selecciones
  const champ = new Set(), contChamp = new Map(), cupChamp = new Set()
  for (const comp of Object.values(st.comps)) {
    if (comp.champion == null) continue
    if (comp.kind === 'league' && Number(LEAGUE_BY_ID[comp.id]?.tier) === 1) champ.add(comp.champion)
    if (comp.kind === 'cont') contChamp.set(comp.champion, Math.max(contChamp.get(comp.champion) || 0, comp.level === 1 ? (comp.id === 'UCL' ? 18 : 9) : 5))
    if (comp.kind === 'cup') cupChamp.add(comp.champion)
  }
  // Bota de Oro
  let bota = null
  for (const [pid, x] of league) {
    if (!x.pts) continue
    const p = st.players[pid]
    if (!p) continue
    if (!bota || x.pts > bota.pts || (x.pts === bota.pts && x.apps < bota.apps)) bota = { pid: p.id, pts: x.pts, goals: x.goals, apps: x.apps, lid: x.lid }
  }
  // Balón de Oro
  const cands = []
  for (const p of Object.values(st.players)) {
    if (!p.club || p.pos === 'PO' || p.stats.apps < 15 || p.ovr < 76) continue
    const lg = league.get(String(p.id)) || { pts: 0, assists: 0, f: 1 }
    const avg = p.stats.rN >= 12 ? p.stats.rSum / p.stats.rN : null
    let sc = (p.ovr - 75) * 2.4 + lg.pts * 0.55 + lg.assists * (lg.f || 1) * 0.35 + (avg ? (avg - 6.8) * 9 : 0)
    if (champ.has(p.club)) sc += 6 + 4 * Math.min(2, lg.f || 1)
    sc += contChamp.get(p.club) || 0
    if (cupChamp.has(p.club)) sc += 3
    sc += nationalChamps[p.flag] || 0
    sc += rand() * 7
    cands.push({ pid: p.id, sc })
  }
  cands.sort((a, b) => b.sc - a.sc)
  // Guante de Oro
  let guante = null
  for (const p of Object.values(st.players)) {
    if (!p.club || p.pos !== 'PO' || p.stats.apps < 15) continue
    const sc = p.ovr + p.stats.cs * 0.18 - (p.stats.ga / Math.max(1, p.stats.apps)) * 2.5 + rand() * 4.5
    if (!guante || sc > guante.sc) guante = { pid: p.id, sc, cs: p.stats.cs, apps: p.stats.apps, ga: p.stats.ga }
  }
  const info = (pid) => { const p = st.players[pid]; return p ? { pid, name: p.name, club: p.club, flag: p.flag, pos: p.pos, ovr: p.ovr } : null }
  const out = {
    season: label,
    bdo: cands.slice(0, 3).map((c, i) => ({ ...info(c.pid), place: i + 1 })),
    bota: bota ? { ...info(bota.pid), goals: bota.goals, pts: Math.round(bota.pts * 10) / 10, lid: bota.lid } : null,
    guante: guante ? { ...info(guante.pid), cs: guante.cs, apps: guante.apps, ga: guante.ga } : null,
  }
  // cada ganador se lo apunta en su ficha
  const give = (pid, k) => { const p = st.players[pid]; if (!p) return; p.awards = p.awards || {}; (p.awards[k] = p.awards[k] || []).push(label) }
  if (out.bdo[0]) give(out.bdo[0].pid, 'bdo')
  if (out.bota) give(out.bota.pid, 'bota')
  if (out.guante) give(out.guante.pid, 'guante')
  return out
}
