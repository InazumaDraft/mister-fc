// Interfaz con los colores de cada competición: según la categoría en la que juegas, el próximo partido (Champions,
// Europa League, copa…), el partido en directo o la competición que estás mirando, el juego se pinta con los colores
// del logo de esa competición (los logos y sus colores los saca scripts/fetch_comp_logos.py de los logos reales).
//  · Modo oscuro: el fondo de toda la pantalla es del color del logo en un tono profundo (LaLiga roja, la Premier
//    morada, la Champions azul marino…), los textos en blanco y los botones blancos con el texto del color: «roja y
//    blanca». Modo claro: fondo pastel del color, tarjetas blancas y el color del logo en botones y resaltados.
//  · Logos en blanco y negro (Champions League…): el color oficial de la competición (FotMob) o, si no tiene, blanco y
//    negro.
//  · Se aplica cambiando las variables de color de :root (index.css), así que vale para todo: menús, tablas, ventanas y
//    el partido en directo.
import THEMES from '../data/world/comp_themes.json'
import { LEAGUE_BY_ID, LEAGUES_BY_COUNTRY } from '../game/world/data'
import { setItem, removeItem } from './storage'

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
export const countryOfKey = (key) => (!key ? null : /^(CUP|SUP|LCUP)-/.test(key) ? key.slice(key.indexOf('-') + 1) : LEAGUE_BY_ID[key]?.country || null)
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

// Fondo de cada color en modo oscuro: el color del logo en un tono profundo (que se vea de color, no negro), con los
// textos en blanco. Los naranjas oscurecidos parecen marrones: van algo más claros. Los amarillos no sirven de fondo
// con texto blanco (salen verde oliva): pasan a dorado. Los verde lima, a verde.
export function bgTone(main) {
  const H = main.H
  if (H >= 70 && H < 118) return { H: 74, L: 0.44 } // amarillo → dorado
  if (H >= 118 && H < 136) return { H: 140, L: 0.33 } // lima → verde
  if (H >= 45 && H < 70) return { H, L: 0.41 } // naranja
  return { H, L: 0.33 }
}
// texto del tono más oscuro que aún llega al contraste pedido sobre ese fondo
function textOn(bg, target, H, C) {
  let lo = 0.4, hi = 1
  for (let i = 0; i < 18; i++) { const mid = (lo + hi) / 2; if (contrast({ L: mid, C, H }, bg) >= target) hi = mid; else lo = mid }
  return hi
}
function textScale(bg, H, k) {
  const tg = [[12, 0.006], [8.5, 0.016], [6, 0.026], [4.5, 0.034], [3, 0.04]]
  const out = []
  let prev = 1.03
  for (const [t, c] of tg) {
    const L = Math.min(textOn(bg, t, H, c * k), prev - 0.035)
    out.push(hex({ L, C: c * k, H }))
    prev = L
  }
  return out
}

// Colores fijos de la interfaz (zonas de la clasificación, victorias/derrotas, lesiones…): sobre un fondo del mismo
// tono se aclaran lo justo para que se sigan distinguiendo.
const SEMANTIC = { green: '#2fcf74', gold: '#f5b83d', red: '#f2554a', orange: '#fb8c3c', sky: '#4fb3ff', violet: '#a78bfa', teal: '#2dd4bf' }
function semanticOn(card) {
  const out = {}
  for (const [name, h] of Object.entries(SEMANTIC)) {
    let c = oklch(h)
    while (contrast(c, card) < 3.2 && c.L < 0.95) c = { ...c, L: c.L + 0.02 }
    out[`--color-accent-${name}`] = hex(c)
  }
  return out
}

function darkVars(p) {
  if (p.mono) {
    // logo en blanco y negro sin color oficial: gris marengo y blanco
    const S = (L) => hex({ L, C: 0, H: 0 })
    const card = { L: 0.32, C: 0, H: 0 }
    const [t1, t2, t3, t4, t5] = textScale(card, 0, 0)
    return {
      '--surface-900': S(0.27), '--surface-800': S(0.32), '--surface-700': S(0.37), '--surface-600': S(0.44),
      '--text-primary': t1, '--text-body': t2, '--text-secondary': t3, '--text-muted': t4, '--text-faint': t5,
      '--border-default': 'rgba(255, 255, 255, 0.1)', '--border-strong': 'rgba(255, 255, 255, 0.18)', '--overlay': 'rgba(8, 8, 8, 0.72)',
      '--accent': '#f4f4f4', '--accent-strong': '#dcdcdc', '--on-accent': '#1d1d1d', '--glow': 'rgba(255, 255, 255, 0.16)',
      ...semanticOn(card),
    }
  }
  const tone = bgTone(p.main)
  const H = tone.H
  const C = clamp(p.main.C * 0.85, 0.07, 0.15)
  const at = (dL, k = 1) => ({ L: tone.L + dL, C: C * k, H })
  const bg = at(0), card = at(0.05), raised = at(0.1, 0.95), line = at(0.17, 0.85)
  const k = C / 0.12 // cuánto se tiñen los textos y bordes
  const [t1, t2, t3, t4, t5] = textScale(card, H, k)
  // resaltados y botones en blanco (con un punto del color), y su texto del color del fondo: «roja y blanca»
  const acc = { L: 0.955, C: 0.035, H }
  const deep = { L: Math.min(0.33, tone.L - 0.02), C: C * 1.05, H }
  return {
    '--surface-900': hex(bg), '--surface-800': hex(card), '--surface-700': hex(raised), '--surface-600': hex(line),
    '--text-primary': t1, '--text-body': t2, '--text-secondary': t3, '--text-muted': t4, '--text-faint': t5,
    '--border-default': rgba({ L: 0.96, C: 0.02 * k, H }, 0.11), '--border-strong': rgba({ L: 0.96, C: 0.02 * k, H }, 0.19),
    '--overlay': rgba({ L: 0.13, C: C * 0.55, H }, 0.72),
    '--accent': hex(acc), '--accent-strong': hex({ ...acc, L: acc.L - 0.07 }), '--on-accent': hex(deep), '--glow': rgba({ L: 0.97, C: 0.03, H }, 0.2),
    ...semanticOn(card),
  }
}

function lightVars(p) {
  const H = p.mono ? 0 : p.main.H
  const t = p.mono ? 0 : clamp(p.main.C * 0.36, 0.028, 0.058) // fondo pastel del color
  const S = (L, k = 1) => hex({ L, C: t * k, H })
  const white = { L: 1, C: 0, H: 0 }
  let acc
  if (p.mono) acc = { L: 0.24, C: 0, H: 0 }
  else {
    acc = { ...p.main }
    // sobre blanco: se oscurece lo justo para que se lea (y para que el texto blanco de los botones también)
    while (contrast(acc, white) < 4.2 && acc.L > 0.3) acc = { ...acc, L: acc.L - 0.02 }
  }
  const onAcc = acc.L > 0.66 ? hex({ L: 0.2, C: Math.min(0.06, acc.C * 0.35), H: acc.H }) : '#ffffff'
  const tt = Math.min(0.05, t * 0.9)
  return {
    '--surface-900': S(0.93), '--surface-800': '#ffffff', '--surface-700': S(0.905, 1.1), '--surface-600': S(0.855, 1.2),
    '--text-primary': hex({ L: 0.21, C: tt, H }), '--text-body': hex({ L: 0.31, C: tt, H }), '--text-secondary': hex({ L: 0.42, C: tt, H }),
    '--text-muted': hex({ L: 0.52, C: tt, H }), '--text-faint': hex({ L: 0.68, C: tt, H }),
    '--border-default': rgba({ L: 0.3, C: t, H }, 0.09), '--border-strong': rgba({ L: 0.3, C: t, H }, 0.16),
    '--overlay': rgba({ L: 0.2, C: t, H }, 0.42),
    '--accent': hex(acc), '--accent-strong': hex({ ...acc, L: acc.L - 0.05 }), '--on-accent': onAcc, '--glow': rgba(acc, 0.14),
  }
}

// Logos del mismo color que el fondo (el rojo de LaLiga sobre su fondo rojo…): en modo oscuro van sobre una ficha
// blanca para que se vean. Se hace con una regla CSS por logo (data-logo), sin volver a pintar la pantalla.
const hueGap = (a, b) => { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d }
function clashCss(key) {
  const p = paletteOf(key)
  if (!p || p.mono) return ''
  const tone = bgTone(p.main)
  const sel = []
  for (const [k, t] of Object.entries(THEMES)) {
    if (t.m || !t.c?.length || t.d || t.k || t.w) continue
    const c = oklch(t.c[0])
    if (c.C >= 0.05 && hueGap(c.H, tone.H) < 34) sel.push(`[data-logo="${k}"]`)
  }
  if (!sel.length) return ''
  const all = `:root:not(.light) :is(${sel.join(',')})`
  return `${all}{background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25)}${all}>img{width:78%;height:78%}`
}

// ───────────── Aplicar ─────────────
const VARS = ['--surface-600', '--surface-700', '--surface-800', '--surface-900', '--text-primary', '--text-body', '--text-secondary', '--text-muted',
  '--text-faint', '--border-default', '--border-strong', '--overlay', '--accent', '--accent-strong', '--on-accent', '--glow',
  ...['green', 'gold', 'red', 'orange', 'sky', 'violet', 'teal'].map((n) => `--color-accent-${n}`)]
let applied = null
export function applyCompTheme(key, mode) {
  if (typeof document === 'undefined') return
  const k = themeKey(key)
  const id = `${k}|${mode}`
  if (applied === id) return
  applied = id
  const root = document.documentElement
  const vars = k ? themeVars(k, mode) : null
  // se quitan todas antes (al pasar de oscuro a claro no debe quedar ninguna del otro modo)
  for (const name of VARS) root.style.removeProperty(name)
  if (vars) {
    for (const [name, v] of Object.entries(vars)) root.style.setProperty(name, v)
    root.setAttribute('data-comp', k)
  } else root.removeAttribute('data-comp')
  let st = document.getElementById('mfc-logo-clash')
  if (!st) { st = document.createElement('style'); st.id = 'mfc-logo-clash'; document.head.appendChild(st) }
  st.textContent = k ? clashCss(k) : ''
  // para el próximo arranque (index.html los pone antes de pintar nada: sin ver un momento la interfaz de antes)
  if (vars) setItem('misterfc:themevars', JSON.stringify({ m: mode, v: vars }))
  else removeItem('misterfc:themevars')
  // barra del sistema en Android (y en navegadores que la usan): del color del fondo
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', vars ? vars['--surface-900'] : mode === 'light' ? '#f3f6ef' : '#0b1310')
}
