// Instalaciones de los clubes: Entrenamiento y Cantera, de 1 a 10 estrellas cada una y por separado.
//  · Cada club empieza con las estrellas que le tocan por su categoría y su nivel (y las grandes canteras, alguna más).
//  · Se mejoran pagando (del presupuesto de fichajes): el usuario cuando quiere y la IA cuando le sobra dinero y no
//    necesita fichar.
//  · Precio para el usuario (4 dic, más barato a petición): según el dinero que se mueve en su categoría
//    (leagueScale, la mediana de presupuestos): de 1 a 10 estrellas, más o menos el presupuesto de una temporada, y
//    nunca más de un tercio de lo que costaba antes (LaLiga: la 10.ª estrella 4 M; Segunda ≈ 0,8 M). La IA sigue con
//    los precios de antes (así invierte al mismo ritmo y el mundo no se llena de clubes de 10 estrellas).
//  · Al descender, cada instalación pierde 3 estrellas (mínimo 1).
//  · Entrenamiento: más estrellas, los jugadores progresan más rápido (y los veteranos caen algo más despacio).
//  · Cantera: más estrellas, más canteranos cada temporada y con más calidad y potencial.
import { LEAGUE_BY_ID } from './world/data'
import { ratingValue, squadSize } from './world/squads'
import { rand } from './utils'
import { ATHLETIC } from './policy'
import { leagueScale, prizeRound } from './prizes'

export const FAC_MAX = 10
export const FAC_KEYS = ['train', 'youth']
export const FAC_LABEL = { train: 'Entrenamiento', youth: 'Cantera' }
// Coste de subir A n estrellas (desde n − 1) para los clubes de la IA (los precios de siempre)
export const FAC_COST = [0, 0, 300_000, 500_000, 800_000, 1_300_000, 2_000_000, 3_200_000, 5_000_000, 8_000_000, 12_500_000]
// Para el usuario: una parte del nivel económico de su categoría, con un tope (un tercio del precio de la IA)
const USER_SHARE = [0, 0, 0.01, 0.015, 0.025, 0.04, 0.065, 0.1, 0.16, 0.25, 0.4]
const USER_CAP = [0, 0, 100_000, 150_000, 250_000, 400_000, 650_000, 1_000_000, 1_600_000, 2_500_000, 4_000_000]
export const RELEGATION_LOSS = 3

const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
const norm = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
function hash(id) { let h = (id * 2654435761) >>> 0; h ^= h >>> 15; return h }

// Canteras de fama mundial: una o dos estrellas más de cantera de salida
const FAMOUS_ACADEMIES = [
  ['fc barcelona', 2], ['ajax', 2], ['athletic club', 2], ['real sociedad', 1], ['sporting cp', 2], ['benfica', 2], ['villarreal', 1],
  ['dinamo zagreb', 2], ['southampton', 1], ['olympique lyonnais', 1], ['lyon', 1], ['rennes', 1], ['monaco', 1], ['manchester united', 1],
  ['chelsea', 1], ['bayern', 1], ['borussia dortmund', 1], ['atalanta', 1], ['river plate', 2], ['boca juniors', 1],
  ['independiente del valle', 2], ['santos', 1], ['sao paulo', 1], ['flamengo', 1], ['fluminense', 1], ['palmeiras', 1], ['genk', 1],
  ['anderlecht', 1], ['club brugge', 1], ['feyenoord', 1], ['psv', 1], ['salzburg', 1], ['partizan', 1], ['crvena zvezda', 1],
  ['real madrid', 1], ['valencia', 1], ['espanyol', 1], ['malaga', 1],
]
function academyBonus(club) {
  const n = norm(club.name)
  for (const [k, b] of FAMOUS_ACADEMIES) if (n === k || n.includes(k)) return b
  return 0
}

// Estrellas de salida según la categoría y el nivel del club (media de su once)
export function defaultFacilities(st, club) {
  const L = LEAGUE_BY_ID[club.league]
  const tier = Number(L?.tier) || 3
  const r = ratingValue(st, club.id) || 55
  const base = (r - 52) / 3.4 + (tier === 1 ? 0.5 : tier === 2 ? 0 : tier === 3 ? -0.5 : -1)
  const h = hash(club.id)
  const jt = ((h % 3) - 1) * 0.6, jy = (((h >> 3) % 3) - 1) * 0.6 // algo de variedad entre clubes parecidos
  const out = {
    train: clamp(Math.round(base + jt), 1, FAC_MAX),
    youth: clamp(Math.round(base + jy + academyBonus(club)), 1, FAC_MAX),
  }
  // Athletic Club: Lezama, una de las mejores canteras del mundo (vive de ella: solo ficha españoles)
  if (club.id === 621) { out.youth = FAC_MAX; out.train = Math.max(out.train, 9) }
  return out
}

// Pone las estrellas a los clubes que aún no las tienen (partidas nuevas y guardadas de antes)
export function ensureFacilities(st) {
  let n = 0
  for (const c of Object.values(st.clubs)) {
    if (c.nt || c.fac) continue
    if (!c.league && !c.guest) continue
    c.fac = defaultFacilities(st, c)
    n++
  }
  return n
}

export const facOf = (st, clubId) => st.clubs[clubId]?.fac || { train: 3, youth: 3 }
const aiCost = (cur) => (cur >= FAC_MAX ? 0 : FAC_COST[cur + 1])
// Precio de la siguiente estrella: el del usuario si es su club; si no, el de la IA
export function upgradeCost(cur, st, clubId) {
  if (cur >= FAC_MAX) return 0
  const c = st && clubId != null && clubId === st.clubId ? st.clubs[clubId] : null
  if (!c) return aiCost(cur)
  const n = cur + 1
  return prizeRound(Math.max(2000, Math.min(USER_CAP[n], leagueScale(c.league) * USER_SHARE[n])))
}

// Mejora de una instalación (devuelve el coste o un error)
export function upgradeFacility(st, clubId, key, { ledger } = {}) {
  const c = st.clubs[clubId]
  if (!c?.fac || !FAC_KEYS.includes(key)) return { ok: false, text: 'Instalación desconocida.' }
  const cur = c.fac[key]
  if (cur >= FAC_MAX) return { ok: false, text: `${FAC_LABEL[key]} ya tiene las 10 estrellas.` }
  const cost = upgradeCost(cur, st, clubId)
  if ((c.transferBudget || 0) < cost) return { ok: false, text: `No hay presupuesto suficiente: hacen falta ${(cost / 1e6).toLocaleString('es-ES', { maximumFractionDigits: 2 })} M€.` }
  c.transferBudget -= cost
  c.fac[key] = cur + 1
  ledger?.(st, `Mejora de ${FAC_LABEL[key].toLowerCase()} (${cur + 1} estrellas)`, -cost, 'facilities')
  return { ok: true, cost, stars: cur + 1 }
}

// Descenso: cada instalación pierde 3 estrellas
export function relegationPenalty(st, moves) {
  const hit = []
  for (const m of moves) {
    if (m.kind !== 'down') continue
    const c = st.clubs[m.club]
    if (!c?.fac) continue
    const before = { ...c.fac }
    for (const k of FAC_KEYS) c.fac[k] = Math.max(1, c.fac[k] - RELEGATION_LOSS)
    hit.push({ club: c.id, before, after: { ...c.fac } })
  }
  return hit
}

// La IA invierte cuando le sobra dinero y no necesita fichar: deja siempre margen para el mercado (el triple del coste)
// y no toca las instalaciones si su plantilla está corta o por debajo del nivel de su liga. El Athletic Club (como en
// la vida real) gasta sobre todo en cantera y entrenamiento: invierte siempre que puede, más mejoras de golpe y con
// poco margen para fichajes (solo ficha españoles: policy.js).
export function aiInvestFacilities(st, { maxPerClub = 2 } = {}) {
  const byLeague = new Map()
  for (const c of Object.values(st.clubs)) {
    if (!c.league || c.nt) continue
    if (!byLeague.has(c.league)) byLeague.set(c.league, [])
    byLeague.get(c.league).push(c)
  }
  let n = 0
  for (const clubs of byLeague.values()) {
    const avg = clubs.reduce((a, c) => a + ratingValue(st, c.id), 0) / clubs.length
    for (const c of clubs) {
      if (c.id === st.clubId || !c.fac) continue
      const focus = ATHLETIC.has(c.id)
      const needSignings = squadSize(st, c.id) < 20 || ratingValue(st, c.id) < avg - 2.5
      if (needSignings && !focus && rand() < 0.85) continue
      for (let k = 0; k < (focus ? Math.max(3, maxPerClub) : maxPerClub); k++) {
        // primero la más baja; a igualdad, al azar (el Athletic, a igualdad, la cantera)
        const key = c.fac.train === c.fac.youth ? (focus || rand() < 0.5 ? 'youth' : 'train') : c.fac.train < c.fac.youth ? 'train' : 'youth'
        const cur = c.fac[key]
        if (cur >= FAC_MAX) break
        const cost = aiCost(cur)
        if ((c.transferBudget || 0) < cost * (focus ? 1.2 : 3)) break
        c.transferBudget -= cost
        c.fac[key] = cur + 1
        n++
      }
    }
  }
  return n
}

// Athletic Club: antes de fichar, mejora cantera y entrenamiento siempre que le llegue el dinero (con un pequeño margen)
export function focusInvest(st, clubId) {
  const c = st.clubs[clubId]
  if (!c?.fac || clubId === st.clubId) return 0
  let n = 0
  for (let k = 0; k < 4; k++) {
    const key = c.fac.youth < FAC_MAX && c.fac.youth <= c.fac.train ? 'youth' : c.fac.train < FAC_MAX ? 'train' : c.fac.youth < FAC_MAX ? 'youth' : null
    if (!key) break
    const cost = aiCost(c.fac[key])
    if ((c.transferBudget || 0) < cost * 1.2) break
    c.transferBudget -= cost
    c.fac[key] += 1
    n++
  }
  return n
}

// Efectos
// · Entrenamiento: probabilidad de progresar cada mes (1★ ×0,76 · 5★ ×1 · 10★ ×1,3)
export const trainMonthly = (st, clubId) => 0.7 + 0.06 * facOf(st, clubId).train
// · Entrenamiento: crecimiento de los jóvenes en el cambio de temporada (1★ ×0,8 · 5★ ×1 · 10★ ×1,25)
export const trainSeason = (st, clubId) => 0.75 + 0.05 * facOf(st, clubId).train
// · Entrenamiento: los veteranos de clubes con 8 estrellas o más pierden algo menos
export const trainVeteranRelief = (st, clubId) => (facOf(st, clubId).train >= 8 ? 0.35 + 0.1 * (facOf(st, clubId).train - 8) : 0)
// · Cantera: canteranos nuevos por temporada (la cantera se renueva entera cada año): 1★ 4 · 5★ 6 · 10★ 8
export const academyIntake = (stars) => 3 + Math.ceil(stars / 2)
