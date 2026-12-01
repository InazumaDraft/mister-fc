// Rotación de la CPU (como la actualización que prepara World Soccer Champs): los equipos de la máquina no repiten
// siempre el mismo once.
//  · Descansan los cansados y, con el calendario apretado (dos partidos en tres días) o con un partido más importante
//    a la vista, algunos titulares.
//  · En las primeras rondas de copa los grandes sacan a los suplentes (muchas veces también al «portero de copa») y dan
//    minutos a los canteranos; desde semifinales juegan con todo. Los modestos sacan lo mejor contra los grandes.
//  · De vez en cuando entra un suplente de nivel parecido a uno de los titulares.
// Las decisiones usan una semilla por partido y club: la previa muestra el mismo once que luego sale al campo.
import { seeded } from './utils'
import { LEAGUE_BY_ID } from './world/data'
import { fixturesOfClub } from './world/comps'
import { ratingValue, clubRating, availableOf, buildRating, isNTid } from './world/squads'

const tierOf = (st, id) => { const c = st.clubs[id]; return (c && LEAGUE_BY_ID[c.league]?.tier) || 9 }

function stageInfo(st, f) {
  const comp = st.comps[f.comp]
  const s = comp?.stages?.[f.stage]
  // rondas que quedan tras esta en una eliminatoria: 0 = final, 1 = semifinales, 2 = cuartos
  const left = f.round != null && s?.rounds ? s.rounds.length - 1 - f.round : null
  return { kind: comp?.kind, left }
}

// número de día de una fecha ISO (con caché: el calendario tiene unos cientos de fechas por temporada)
const DAYN = new Map()
function dayNum(s) {
  let n = DAYN.get(s)
  if (n === undefined) { n = Math.round(Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5); if (DAYN.size > 5000) DAYN.clear(); DAYN.set(s, n) }
  return n
}
// días desde el partido anterior y hasta el siguiente del club
function schedule(st, f, clubId) {
  let prev = null, next = null
  for (const g of fixturesOfClub(st, clubId)) {
    if (g === f || g.id === f.id) continue
    if (g.date < f.date) { if (!prev || g.date > prev.date) prev = g } else if (g.date > f.date) { if (!next || g.date < next.date) next = g }
  }
  const d = dayNum(f.date)
  return { gapPrev: prev ? d - dayNum(prev.date) : 99, gapNext: next ? dayNum(next.date) - d : 99, next }
}

// importancia de un partido (para reservar titulares antes de uno más importante)
function weight(st, f) {
  const { kind, left } = stageInfo(st, f)
  if (kind === 'friendly') return 0
  if (kind === 'super' || kind === 'intl' || kind === 'po') return 3
  if (kind === 'cont') return left != null ? 3 : 2
  if (kind === 'cup') return left != null && left <= 1 ? 3 : left === 2 ? 2 : 1
  return 2
}

// Plan de rotación de un club de la CPU para un partido:
// k titulares que descansan · gk: juega el portero suplente · youth: premio a los sub-21 · swap: un cambio de nivel parecido
export function rotationPlan(st, f, clubId) {
  const plan = { k: 0, gk: false, youth: 0, swap: false, rnd: seeded(`${f?.id}:${clubId}`), kind: null }
  if (!f || isNTid(clubId) || !st.clubs[clubId]) return plan
  const R = plan.rnd
  const { kind, left } = stageInfo(st, f)
  plan.kind = kind
  // amistoso de pretemporada: se prueba a medio equipo, al portero suplente y a los jóvenes
  if (kind === 'friendly') { plan.k = 2 + Math.floor(R() * 4); plan.gk = R() < 0.5; plan.youth = 3; return plan }
  if (!kind || kind === 'super' || kind === 'intl' || kind === 'po' || kind === 'nt') return plan
  const opp = f.h === clubId ? f.a : f.h
  const myR = ratingValue(st, clubId), opR = st.clubs[opp] ? ratingValue(st, opp) : myR
  const myT = tierOf(st, clubId), opT = tierOf(st, opp)
  const gap = myR - opR
  const big = myT === 1 && ((st.clubs[clubId].rep || 0) >= 4 || myR >= 76)
  if (kind === 'cup') {
    if (left === 0 || left === 1) return plan // semifinales y final: lo mejor
    if (opT < myT || gap <= -3) return plan // el modesto saca lo mejor contra el grande
    const lower = opT > myT
    // en agosto (primera ronda antes o al empezar la liga) se rota menos: la plantilla está fresca
    const early = f.date.slice(5, 7) === '07' || f.date.slice(5, 7) === '08'
    if (myT === 1) {
      if (left === 2) {
        if (lower || gap >= 8) { plan.k = 2 + Math.floor(R() * 3); plan.gk = R() < 0.35; plan.youth = 2 } else if (R() < 0.4) plan.k = 1
      } else if (lower) {
        // primeras rondas contra un rival de menos categoría: juegan los suplentes (y muchas veces el portero de copa)
        if (early) { plan.k = 2 + Math.floor(R() * 3); plan.gk = R() < 0.3; plan.youth = 2 } else { plan.k = 5 + Math.floor(R() * 4); plan.gk = R() < 0.7; plan.youth = 4 }
      } else {
        // entre equipos de Primera: rotación parcial, más en los grandes
        plan.k = (big ? 2 : 1) + Math.floor(R() * 3) + (gap >= 8 ? 1 : 0); plan.gk = R() < (big ? 0.45 : 0.25); plan.youth = 2
      }
    } else if (myT === 2) {
      if (left !== 2 && (opT - myT >= 2 || gap >= 8)) { plan.k = 1 + Math.floor(R() * 3); plan.gk = R() < 0.3; plan.youth = 1 } else plan.k = Math.floor(R() * 2)
    } else plan.k = R() < 0.3 ? 1 : 0 // los modestos se toman la copa en serio
  } else {
    // liga y competiciones continentales: calendario y algún cambio para dar minutos
    // (en una eliminatoria continental apenas se rota: solo si se jugó hace dos días)
    const sch = schedule(st, f, clubId)
    const w = weight(st, f)
    if (sch.gapPrev <= 3) plan.k += w >= 3 ? (sch.gapPrev <= 2 ? 1 : 0) : 1 + Math.floor(R() * 2) + (sch.gapPrev <= 2 ? 1 : 0)
    if (w < 3 && sch.next && sch.gapNext <= 3 && weight(st, sch.next) > w) plan.k += 1 + Math.floor(R() * 2)
    if (kind === 'cont' && left == null && gap >= 8) plan.k += 1
    if (R() < 0.35) plan.swap = true
  }
  plan.k = Math.min(plan.k, 8)
  return plan
}

export const hasRotation = (plan) => !!(plan && (plan.k || plan.gk || plan.swap))

// Quiénes del once de gala descansan (xi: ids de los titulares habituales; gkId: el portero titular)
export function restSet(st, plan, xi, gkId) {
  const rest = new Set()
  let swap = null
  if (!hasRotation(plan)) return { rest, swap }
  const R = plan.rnd
  const field = xi.filter((id) => id && id !== gkId).map((id) => st.players[id]).filter(Boolean)
  // primero los más cansados y los veteranos; cuando la copa lo permite, también las figuras
  const scored = field.map((p) => ({ id: p.id, w: (100 - (p.fitness ?? 100)) * 0.06 + (p.age >= 31 ? 0.8 : 0) + (plan.youth ? p.ovr / 25 : 0) + R() * 1.6 }))
  scored.sort((a, b) => b.w - a.w)
  for (let i = 0; i < Math.min(plan.k, scored.length); i++) rest.add(scored[i].id)
  if (plan.gk && gkId) rest.add(gkId)
  if (plan.swap) {
    const cand = field.filter((p) => !rest.has(p.id))
    if (cand.length) swap = cand[Math.floor(R() * cand.length)].id
  }
  return { rest, swap }
}

// Penalización por cansancio al elegir titulares (la misma que el once automático) y media efectiva en el partido
export const fitFactor = (p) => { const f = p.fitness ?? 100; return f < 55 ? 0.72 : f < 70 ? 0.88 : f < 82 ? 0.97 : 1 }
export const effOvr = (p) => p.ovr * (0.86 + 0.14 * Math.min(1, (p.fitness ?? 100) / 85))
// Valor de selección de un jugador con el plan de rotación
export function rotationValue(p, base, { rest, swap }, youth) {
  let v = base
  if (rest?.has(p.id)) v *= 0.55
  else if (swap === p.id) v *= 0.94
  if (youth && p.age <= 21) v += youth
  return v
}

// Fuerza de un club de la CPU en un partido del simulador rápido: el once de gala (en caché) o, si rota o hay
// titulares cansados, el once del día
export function matchRating(st, f, clubId) {
  const base = clubRating(st, clubId)
  if (isNTid(clubId) || !f) return base
  const plan = rotationPlan(st, f, clubId)
  let tired = false
  for (const id of base.xi) { const p = st.players[id]; if (p && (p.fitness ?? 100) < 85) { tired = true; break } }
  // (el cambio «de nivel parecido» no altera la fuerza del simulador rápido: solo se nota en el motor completo)
  if (!plan.k && !plan.gk && !tired) return base
  const rs = restSet(st, plan, base.xi, base.gk)
  return buildRating(availableOf(st, clubId), { sel: (p) => rotationValue(p, effOvr(p) * fitFactor(p), rs, plan.youth), eff: effOvr })
}
