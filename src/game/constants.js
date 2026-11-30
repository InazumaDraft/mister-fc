// ───────────────────────────── Posiciones ─────────────────────────────
export const POSITIONS = ['PO', 'LD', 'CT', 'LI', 'MCD', 'MC', 'MD', 'MI', 'MP', 'ED', 'EI', 'SD', 'DC']

export const POS_GROUP = {
  PO: 'GK', CT: 'DF', LI: 'DF', LD: 'DF',
  MCD: 'MF', MC: 'MF', MI: 'MF', MD: 'MF', MP: 'MF',
  EI: 'FW', ED: 'FW', DC: 'FW', SD: 'FW',
}

export const POS_LABEL = {
  PO: 'Portero', CT: 'Defensa central', LI: 'Lateral izquierdo', LD: 'Lateral derecho',
  MCD: 'Pivote', MC: 'Mediocentro', MI: 'Medio izquierdo', MD: 'Medio derecho', MP: 'Mediapunta',
  EI: 'Extremo izquierdo', ED: 'Extremo derecho', DC: 'Delantero centro', SD: 'Segundo delantero',
}

export const GROUPS = [
  { id: 'GK', label: 'Porteros', short: 'POR', color: 'bg-accent-gold', text: 'text-accent-gold' },
  { id: 'DF', label: 'Defensas', short: 'DEF', color: 'bg-accent-sky', text: 'text-accent-sky' },
  { id: 'MF', label: 'Centrocampistas', short: 'MED', color: 'bg-accent-green', text: 'text-accent-green' },
  { id: 'FW', label: 'Delanteros', short: 'DEL', color: 'bg-accent-red', text: 'text-accent-red' },
]
export const GROUP_BY_ID = Object.fromEntries(GROUPS.map((g) => [g.id, g]))

// Compatibilidad jugador (pos. natural) -> rol del hueco táctico
const COMPAT = {
  PO: { PO: 1 },
  CT: { CT: 1, MCD: 0.78, LD: 0.72, LI: 0.72 },
  LD: { LD: 1, MD: 0.82, CT: 0.72, LI: 0.62, ED: 0.68 },
  LI: { LI: 1, MI: 0.82, CT: 0.72, LD: 0.62, EI: 0.68 },
  MCD: { MCD: 1, MC: 0.9, CT: 0.78, MP: 0.62, MI: 0.62, MD: 0.62 },
  MC: { MC: 1, MCD: 0.88, MP: 0.88, MI: 0.78, MD: 0.78 },
  MI: { MI: 1, EI: 0.9, MC: 0.8, LI: 0.72, MD: 0.7 },
  MD: { MD: 1, ED: 0.9, MC: 0.8, LD: 0.72, MI: 0.7 },
  MP: { MP: 1, MC: 0.88, SD: 0.88, EI: 0.76, ED: 0.76, MI: 0.72, MD: 0.72, DC: 0.66 },
  EI: { EI: 1, MI: 0.9, ED: 0.82, MP: 0.76, SD: 0.72, DC: 0.66, LI: 0.55 },
  ED: { ED: 1, MD: 0.9, EI: 0.82, MP: 0.76, SD: 0.72, DC: 0.66, LD: 0.55 },
  DC: { DC: 1, SD: 0.9, EI: 0.66, ED: 0.66, MP: 0.62 },
  SD: { SD: 1, DC: 0.9, MP: 0.88, EI: 0.76, ED: 0.76 },
}
export function compat(playerPos, slotRole) {
  if (playerPos === slotRole) return 1
  const row = COMPAT[playerPos]
  if (row && row[slotRole]) return row[slotRole]
  if (playerPos === 'PO' || slotRole === 'PO') return 0.25
  const g1 = POS_GROUP[playerPos], g2 = POS_GROUP[slotRole]
  if (g1 === g2) return 0.7
  return 0.5
}
// Compatibilidad teniendo en cuenta las posiciones secundarias del jugador
export function compatOf(p, role) {
  if (!p) return 1
  if (p.pos === role) return 1
  if (p.sec && p.sec.includes(role)) return 0.95
  return compat(p.pos, role)
}
// Media efectiva en un hueco: penalización en puntos (no proporcional) salvo casos extremos
export function slotPenalty(ovr, c) {
  if (c >= 0.999) return ovr
  if (c >= 0.6) return ovr - (1 - c) * 40 // adaptado/aceptable: -2 a -15 puntos
  if (c >= 0.45) return ovr * (c + 0.15) // otra línea del campo: muy penalizado
  return ovr * c * 1.2 // jugador de campo bajo palos (o portero fuera)
}
export function slotOvr(p, role) {
  return p ? slotPenalty(p.ovr, compatOf(p, role)) : 0
}
export function compatLevel(c) {
  if (c >= 0.97) return { label: 'Natural', cls: 'text-accent-green', dot: 'bg-accent-green' }
  if (c >= 0.85) return { label: 'Adaptado', cls: 'text-lime-400', dot: 'bg-lime-400' }
  if (c >= 0.7) return { label: 'Aceptable', cls: 'text-accent-gold', dot: 'bg-accent-gold' }
  return { label: 'Fuera de posición', cls: 'text-accent-red', dot: 'bg-accent-red' }
}

// ───────────────────────────── Formaciones ─────────────────────────────
// Coordenadas sobre el campo vertical (x: 0 izq → 100 dcha, y: 0 portería rival → 100 portería propia)
const BACK4 = [['LD', 84, 72], ['CT', 62.5, 76], ['CT', 37.5, 76], ['LI', 16, 72]]
const BACK3 = [['CT', 73, 76], ['CT', 50, 76], ['CT', 27, 76]]
const BACK5 = [['LD', 86, 61], ['CT', 73, 76], ['CT', 50, 76], ['CT', 27, 76], ['LI', 14, 61]]
const GK = [['PO', 50, 91]]
const mk = (rows) => rows.map(([role, x, y]) => ({ role, x, y }))

export const FORMATIONS = {
  '4-4-2': { slots: mk([...GK, ...BACK4, ['MD', 84, 46], ['MC', 62.5, 50], ['MC', 37.5, 50], ['MI', 16, 46], ['DC', 62, 19], ['DC', 38, 19]]), att: 1, def: 1, profile: 'Equilibrio base' },
  '4-3-3': { slots: mk([...GK, ...BACK4, ['MC', 70, 50], ['MCD', 50, 57], ['MC', 30, 50], ['ED', 82, 23], ['DC', 50, 16], ['EI', 18, 23]]), att: 1.08, def: 1.06, profile: 'Atacante, algo abierto' },
  '4-2-3-1': { slots: mk([...GK, ...BACK4, ['MCD', 62, 58], ['MCD', 38, 58], ['ED', 82, 35], ['MP', 50, 37], ['EI', 18, 35], ['DC', 50, 14]]), att: 1.04, def: 0.97, profile: 'Sólido y creativo' },
  '4-1-2-3': { slots: mk([...GK, ...BACK4, ['MCD', 50, 60], ['MC', 66, 45], ['MC', 34, 45], ['ED', 82, 22], ['DC', 50, 15], ['EI', 18, 22]]), att: 1.07, def: 1.03, profile: 'Ataque amplio y creativo' },
  '4-3-2-1': { slots: mk([...GK, ...BACK4, ['MC', 70, 54], ['MCD', 50, 58], ['MC', 30, 54], ['MP', 64, 32], ['MP', 36, 32], ['DC', 50, 14]]), att: 1.05, def: 1.01, profile: 'Ataque estrecho y escalonado' },
  '4-1-4-1': { slots: mk([...GK, ...BACK4, ['MCD', 50, 60], ['MD', 84, 41], ['MC', 62, 45], ['MC', 38, 45], ['MI', 16, 41], ['DC', 50, 15]]), att: 0.94, def: 0.92, profile: 'Escudo en mediocampo' },
  '3-4-3': { slots: mk([...GK, ...BACK3, ['MD', 86, 47], ['MC', 63, 52], ['MC', 37, 52], ['MI', 14, 47], ['ED', 78, 22], ['DC', 50, 15], ['EI', 22, 22]]), att: 1.12, def: 1.12, profile: 'Muy atacante, expuesto' },
  '3-5-2': { slots: mk([...GK, ...BACK3, ['MD', 86, 45], ['MC', 69, 51], ['MCD', 50, 58], ['MC', 31, 51], ['MI', 14, 45], ['DC', 62, 18], ['DC', 38, 18]]), att: 1.0, def: 0.96, profile: 'Control del mediocampo' },
  '5-3-2': { slots: mk([...GK, ...BACK5, ['MC', 70, 47], ['MCD', 50, 52], ['MC', 30, 47], ['DC', 62, 18], ['DC', 38, 18]]), att: 0.9, def: 0.86, profile: 'Defensivo, difícil de superar' },
  '5-4-1': { slots: mk([...GK, ...BACK5, ['MD', 84, 43], ['MC', 62, 47], ['MC', 38, 47], ['MI', 16, 43], ['DC', 50, 16]]), att: 0.84, def: 0.8, profile: 'Autobús aparcado' },
}
export const FORMATION_KEYS = Object.keys(FORMATIONS)

// ───────────────────────────── Tácticas ─────────────────────────────
export const MENTALITIES = {
  defensive: { label: 'Defensiva', att: 0.85, def: 0.8, color: 'text-accent-blue', summary: 'Prioriza la solidez defensiva sobre el ataque.' },
  balanced: { label: 'Equilibrada', att: 1, def: 1, color: 'text-text-body', summary: 'Equilibrio entre ataque y defensa.' },
  attacking: { label: 'Ofensiva', att: 1.15, def: 1.18, color: 'text-accent-red', summary: 'Prioriza el ataque asumiendo más riesgo defensivo.' },
}
export const STYLES = {
  possession: { label: 'Posesión', att: 0.95, def: 0.86, poss: 7, fatigue: -0.05, summary: 'Controlar el balón para anular al rival. Ahorra energía pero limita tu ataque.' },
  balanced: { label: 'Equilibrado', att: 1, def: 1, poss: 0, fatigue: 0, summary: 'Juego equilibrado sin bonificaciones.' },
  counter_attack: { label: 'Contraataque', att: 0.93, def: 0.88, poss: -7, fatigue: 0, summary: 'Ceder territorio y golpear a la contra. Ocasiones de mayor calidad ante equipos volcados.' },
  direct: { label: 'Juego Directo', att: 1.1, def: 1.1, poss: -4, fatigue: 0.02, summary: 'Balones largos y transiciones rápidas. Más goles en ambas porterías.' },
}
export const PRESSING = {
  high_press: { label: 'Presión Alta', att: 1.1, def: 0.9, fatigue: 0.09, summary: 'Asfixiar al rival desde el inicio. Dominante pero agotadora: pierde efecto tras el minuto 65.' },
  standard: { label: 'Estándar', att: 1, def: 1, fatigue: 0, summary: 'Presión equilibrada sin bonificaciones.' },
  low_block: { label: 'Bloque Bajo', att: 0.85, def: 0.8, fatigue: -0.03, summary: 'Defender atrás en bloque. Muy difícil de superar pero limita tu ataque.' },
}
export const DEFLINES = {
  high_line: { label: 'Línea Alta', att: 1.1, def: 1.08, summary: 'Comprimir el campo. Gran impulso ofensivo pero deja espacio a la espalda.' },
  normal: { label: 'Normal', att: 1, def: 1, summary: 'Línea defensiva equilibrada.' },
  deep: { label: 'Línea Profunda', att: 0.9, def: 0.85, summary: 'Profundidad y compacidad. Muy difícil de batir, pero limita tu ataque.' },
}
export const DEFAULT_TACTICS = { mentality: 'balanced', style: 'balanced', pressing: 'standard', defLine: 'normal' }

export function pct(mult) {
  const v = Math.round((mult - 1) * 100)
  return (v > 0 ? '+' : '') + v + '%'
}

// ───────────────────────────── Objetivos ─────────────────────────────
export const OBJECTIVES = {
  title: { label: 'Ganar la Liga', short: 'Campeón', target: 1 },
  champions: { label: 'Clasificarse para la Champions League', short: 'Top 4', target: 4 },
  europa: { label: 'Clasificarse para competiciones europeas', short: 'Top 6', target: 6 },
  top_half: { label: 'Terminar en la mitad superior', short: 'Top 10', target: 10 },
  survival: { label: 'Evitar el descenso', short: 'Permanencia', target: 17 },
  promotion: { label: 'Lograr el ascenso', short: 'Ascenso', target: 2 },
  playoff: { label: 'Pelear por el play-off de ascenso', short: 'Play-off', target: 6 },
}

// Zonas de la clasificación LaLiga 2026/27
export const ZONES = [
  { from: 1, to: 4, color: 'bg-accent-sky', ring: 'ring-accent-sky text-accent-sky', text: 'text-accent-sky', label: 'Liga de Campeones' },
  { from: 5, to: 5, color: 'bg-accent-orange', ring: 'ring-accent-orange text-accent-orange', text: 'text-accent-orange', label: 'Liga Europa' },
  { from: 6, to: 6, color: 'bg-accent-green', ring: 'ring-accent-green text-accent-green', text: 'text-accent-green', label: 'Liga Conferencia (previa)' },
  { from: 18, to: 20, color: 'bg-accent-red', ring: 'ring-accent-red text-accent-red', text: 'text-accent-red', label: 'Descenso a Segunda División' },
]
export function zoneFor(pos) {
  return ZONES.find((z) => pos >= z.from && pos <= z.to) || null
}

// ───────────────────────────── Economía ─────────────────────────────
// Ingresos anuales aproximados (TV LaLiga y comerciales) en €
export const TV_INCOME = {
  418: 170e6, 131: 165e6, 13: 125e6, 1050: 72e6, 681: 68e6, 150: 72e6, 621: 72e6, 940: 58e6, 368: 70e6, 1049: 70e6,
  714: 55e6, 897: 48e6, 630: 45e6, 367: 52e6, 3709: 52e6, 3368: 46e6, 331: 52e6, 1531: 46e6, 1108: 50e6, 1084: 46e6,
}
export const COMMERCIAL_INCOME = {
  418: 460e6, 131: 410e6, 13: 180e6, 1050: 45e6, 681: 40e6, 150: 55e6, 621: 45e6, 940: 25e6, 368: 50e6, 1049: 45e6,
  714: 22e6, 897: 20e6, 630: 10e6, 367: 12e6, 3709: 12e6, 3368: 12e6, 331: 15e6, 1531: 10e6, 1108: 12e6, 1084: 14e6,
}
export const PRIZE_BY_POS = [26e6, 22e6, 19e6, 17e6, 15e6, 13.5e6, 12e6, 11e6, 10e6, 9e6, 8.4e6, 7.8e6, 7.2e6, 6.6e6, 6e6, 5.4e6, 4.8e6, 4.2e6, 3.6e6, 3e6]

export const INJURIES = [
  { name: 'Sobrecarga muscular', min: 3, max: 8, w: 30 },
  { name: 'Contusión', min: 2, max: 6, w: 22 },
  { name: 'Esguince de tobillo', min: 8, max: 21, w: 16 },
  { name: 'Rotura fibrilar', min: 14, max: 35, w: 14 },
  { name: 'Lesión de isquiotibiales', min: 18, max: 42, w: 9 },
  { name: 'Lesión de rodilla', min: 25, max: 60, w: 6 },
  { name: 'Fractura de metatarsiano', min: 45, max: 90, w: 2 },
  { name: 'Rotura del ligamento cruzado', min: 150, max: 230, w: 1 },
]

export const MONTHS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
export const MONTHS_SHORT = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
export const WEEKDAYS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
export const WEEKDAYS_SHORT = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb']

// Ventanas de fichajes: se calculan para cualquier año en utils.js (windowsOfYear), sin límite de temporadas
