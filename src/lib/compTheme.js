// Interfaz con los colores de cada competición: según la categoría en la que juegas, el próximo partido (Champions,
// Europa League, copa…), el partido en directo o la competición que estás mirando, el juego se pinta con los colores
// del logo de esa competición (los logos y sus colores los saca scripts/fetch_comp_logos.py de los logos reales).
//  · Modo oscuro: fondos muy oscuros teñidos del color de la competición, textos casi blancos y botones/resaltados del
//    color del logo (aclarado si es muy oscuro, como el morado de la Premier). Modo claro: fondos blancos teñidos y el
//    color del logo algo oscurecido para que se lea sobre blanco.
//  · Logos en blanco y negro (Champions League…): el color oficial de la competición (FotMob) o, si no tiene, blanco y
//    negro.
//  · Se aplica cambiando las variables de color de :root (index.css), así que vale para todo: menús, tablas, ventanas y
//    el partido en directo.
import THEMES from '../data/world/comp_themes.json'
import { LEAGUE_BY_ID, LEAGUES_BY_COUNTRY } from '../game/world/data'

// ───────────── Claves ─────────────
// Clave del logo y de los colores de una competición (la liga en los play-offs; la familia en las de selecciones)
export function compKey(comp) {
  if (!comp) return null
  switch (comp.kind) {
    case 'league': return comp.league || comp.id
    case 'po': return comp.league || comp.of || null
    case 'cup': case 'super': case 'cont': case 'intl': return comp.id
    case 'nt': return comp.family || comp.id
    default: return null
  }
}
export const compKeyOf = (state, compId) => compKey(state?.comps?.[compId])
export const countryOfKey = (key) => (!key ? null : /^(CUP|SUP)-/.test(key) ? key.slice(4) : LEAGUE_BY_ID[key]?.country || null)
// Colores para una clave: los suyos o, si no hay logo real (copas y supercopas muy pequeñas), los de la primera
// división de su país
export function themeKey(key) {
  if (!key) return null
  if (THEMES[key]) return key
  const c = countryOfKey(key)
  const top = c ? (LEAGUES_BY_COUNTRY[c] || []).find((L) => THEMES[L.id]) : null
  return top ? top.id : null
}

// ───────────── Color (OKLCH) ─────────────
const toLin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const toSrgb = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)
export function oklch(hex) {
  const n = parseInt(String(hex).slice(1, 7), 16)
  const r = toLin(((n >> 16) & 255) / 255), g = toLin(((n >> 8) & 255) / 255), b = toLin((n & 255) / 255)
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
  return { L, C: Math.hypot(A, B), H: ((Math.atan2(B, A) * 180) / Math.PI + 360) % 360 }
}
function linRgb({ L, C, H }) {
  const a = C * Math.cos((H * Math.PI) / 180), b = C * Math.sin((H * Math.PI) / 180)
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]
}
const inGamut = (v) => v.every((x) => x >= -0.0005 && x <= 1.0005)
// color dentro de sRGB: si se sale, se le quita croma (se conserva la luminosidad y el tono)
function rgbOf(c) {
  let v = linRgb(c)
  if (!inGamut(v)) {
    let lo = 0, hi = c.C
    for (let i = 0; i < 20; i++) { const mid = (lo + hi) / 2; if (inGamut(linRgb({ ...c, C: mid }))) lo = mid; else hi = mid }
    v = linRgb({ ...c, C: lo })
  }
  return v.map((x) => Math.min(1, Math.max(0, x)))
}
const hex = (c) => '#' + rgbOf(c).map((x) => Math.round(toSrgb(x) * 255).toString(16).padStart(2, '0')).join('')
const rgba = (c, a) => `rgba(${rgbOf(c).map((x) => Math.round(toSrgb(x) * 255)).join(', ')}, ${a})`
const lum = (c) => { const [r, g, b] = rgbOf(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b }
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05) }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v))

// ───────────── Paleta de una competición ─────────────
// { main, second } en OKLCH, o { mono: true } si el logo es blanco y negro y no hay color oficial
function paletteOf(key) {
  const t = THEMES[key]
  if (!t) return null
  if (t.m || !t.c?.length) {
    const fm = t.fm ? oklch(t.fm) : null
    if (fm && fm.C > 0.04 && fm.L > 0.12) return { main: fm, second: null }
    return { mono: true }
  }
  const main = oklch(t.c[0])
  const second = t.c[1] ? oklch(t.c[1]) : null
  return { main, second }
}

// Variables de color (las mismas que index.css) para una competición y un modo
const cache = new Map()
export function themeVars(key, mode = 'dark') {
  const id = `${key}|${mode}`
  if (cache.has(id)) return cache.get(id)
  const p = paletteOf(key)
  let out = null
  if (p) out = mode === 'light' ? lightVars(p) : darkVars(p)
  cache.set(id, out)
  return out
}

function darkVars(p) {
  const H = p.mono ? 0 : p.main.H
  const t = p.mono ? 0 : clamp(p.main.C, 0, 0.14) // cuánto color llevan los fondos
  const S = (L, k) => hex({ L, C: t * k, H })
  const bg = { L: 0.215, C: t * 0.34, H }
  // resaltados y botones: el color del logo, aclarado si es muy oscuro (o el segundo color, si se ve mejor)
  let acc
  if (p.mono) acc = { L: 0.95, C: 0, H: 0 }
  else {
    const cands = [p.main, p.second].filter(Boolean).filter((c) => c.L >= 0.6 && c.C >= 0.05)
    acc = cands.length ? cands.sort((a, b) => b.C - a.C)[0] : { L: 0.74, C: Math.min(p.main.C, 0.17), H: p.main.H }
    while (contrast(acc, bg) < 3.2 && acc.L < 0.92) acc = { ...acc, L: acc.L + 0.02 }
  }
  const second = p.second && !p.mono ? { ...p.second, L: clamp(p.second.L, 0.55, 0.85) } : acc
  const onAcc = acc.L > 0.62 ? hex({ L: 0.2, C: Math.min(0.06, acc.C * 0.35), H: acc.H }) : '#ffffff'
  return {
    '--surface-900': S(0.17, 0.3), '--surface-800': S(0.212, 0.34), '--surface-700': S(0.255, 0.38), '--surface-600': S(0.315, 0.4),
    '--text-primary': hex({ L: 0.97, C: Math.min(0.012, t * 0.08), H }), '--text-body': S(0.87, 0.1), '--text-secondary': S(0.77, 0.12),
    '--text-muted': S(0.63, 0.12), '--text-faint': S(0.49, 0.12),
    '--border-default': rgba({ L: 0.92, C: t * 0.3, H }, 0.07), '--border-strong': rgba({ L: 0.92, C: t * 0.3, H }, 0.13),
    '--overlay': rgba({ L: 0.1, C: t * 0.25, H }, 0.74),
    '--accent': hex(acc), '--accent-strong': hex({ ...acc, L: acc.L - 0.06 }), '--on-accent': onAcc, '--glow': rgba(acc, 0.18),
    '--accent-2': hex(second),
  }
}

function lightVars(p) {
  const H = p.mono ? 0 : p.main.H
  const t = p.mono ? 0 : clamp(p.main.C, 0, 0.14)
  const S = (L, k) => hex({ L, C: t * k, H })
  const white = { L: 1, C: 0, H: 0 }
  let acc
  if (p.mono) acc = { L: 0.24, C: 0, H: 0 }
  else {
    acc = { ...p.main }
    // sobre blanco: se oscurece lo justo para que se lea (y para que el texto blanco de los botones también)
    while (contrast(acc, white) < 4.2 && acc.L > 0.3) acc = { ...acc, L: acc.L - 0.02 }
  }
  const second = p.second && !p.mono ? { ...p.second, L: clamp(p.second.L, 0.4, 0.7) } : acc
  const onAcc = acc.L > 0.66 ? hex({ L: 0.2, C: Math.min(0.06, acc.C * 0.35), H: acc.H }) : '#ffffff'
  return {
    '--surface-900': S(0.965, 0.1), '--surface-800': '#ffffff', '--surface-700': S(0.935, 0.13), '--surface-600': S(0.885, 0.16),
    '--text-primary': S(0.2, 0.18), '--text-body': S(0.31, 0.16), '--text-secondary': S(0.42, 0.15), '--text-muted': S(0.53, 0.14),
    '--text-faint': S(0.7, 0.12),
    '--border-default': rgba({ L: 0.25, C: t * 0.3, H }, 0.08), '--border-strong': rgba({ L: 0.25, C: t * 0.3, H }, 0.15),
    '--overlay': rgba({ L: 0.2, C: t * 0.3, H }, 0.42),
    '--accent': hex(acc), '--accent-strong': hex({ ...acc, L: acc.L - 0.05 }), '--on-accent': onAcc, '--glow': rgba(acc, 0.14),
    '--accent-2': hex(second),
  }
}

// ───────────── Aplicar ─────────────
const VARS = ['--surface-600', '--surface-700', '--surface-800', '--surface-900', '--text-primary', '--text-body', '--text-secondary', '--text-muted',
  '--text-faint', '--border-default', '--border-strong', '--overlay', '--accent', '--accent-strong', '--on-accent', '--glow', '--accent-2']
let applied = null
export function applyCompTheme(key, mode) {
  if (typeof document === 'undefined') return
  const k = themeKey(key)
  const id = `${k}|${mode}`
  if (applied === id) return
  applied = id
  const root = document.documentElement
  const vars = k ? themeVars(k, mode) : null
  if (vars) {
    for (const [name, v] of Object.entries(vars)) root.style.setProperty(name, v)
    root.setAttribute('data-comp', k)
  } else {
    for (const name of VARS) root.style.removeProperty(name)
    root.removeAttribute('data-comp')
  }
  // barra del sistema en Android (y en navegadores que la usan): del color del fondo
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', vars ? vars['--surface-900'] : mode === 'light' ? '#f3f6ef' : '#0b1310')
}
