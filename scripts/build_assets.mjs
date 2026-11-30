// Genera src/data/assets.js con los escudos y banderas incrustados (data URI WebP)
// y src/fonts.css con las fuentes necesarias (solo latin + latin-ext, solo woff2).
// Así el juego funciona como un único archivo HTML, sin servidor ni conexión.
//   Uso: node scripts/build_assets.mjs
import { readFileSync, readdirSync, writeFileSync } from 'fs'
import { dirname, join } from 'path'
import { fileURLToPath } from 'url'
import sharp from 'sharp'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')

// ───────── Escudos (180×180 PNG → WebP) ─────────
const crestDir = join(root, 'public/crests')
const crests = {}
let crestBytes = 0
for (const f of readdirSync(crestDir).filter((x) => x.endsWith('.png')).sort()) {
  const buf = await sharp(join(crestDir, f)).resize(160, 160, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } }).webp({ quality: 88, alphaQuality: 100, effort: 6 }).toBuffer()
  crestBytes += buf.length
  crests[f.replace('.png', '')] = 'data:image/webp;base64,' + buf.toString('base64')
}

// ───────── Banderas (SVG 4:3 → WebP 64×48) ─────────
const flagDir = join(root, 'public/flags')
const flags = {}
let flagBytes = 0
for (const f of readdirSync(flagDir).filter((x) => x.endsWith('.svg')).sort()) {
  const buf = await sharp(join(flagDir, f), { density: 288 }).resize(64, 48, { fit: 'fill' }).webp({ quality: 90, effort: 6 }).toBuffer()
  flagBytes += buf.length
  flags[f.replace('.svg', '')] = 'data:image/webp;base64,' + buf.toString('base64')
}

writeFileSync(join(root, 'src/data/assets.js'),
  '// Archivo generado por scripts/build_assets.mjs — no editar a mano\n' +
  `export const CRESTS = ${JSON.stringify(crests)}\n` +
  `export const FLAGS = ${JSON.stringify(flags)}\n`)
console.log(`escudos: ${Object.keys(crests).length} (${(crestBytes / 1024).toFixed(0)} KB) · banderas: ${Object.keys(flags).length} (${(flagBytes / 1024).toFixed(0)} KB)`)

// ───────── Fuentes ─────────
// [familia, pesos, estilo] — Barlow Condensed es la letra estrecha del partido en directo (marcador, eventos, «¡GOL!»)
const FONTS = [
  ['manrope', [400, 500, 600, 700, 800]],
  ['space-grotesk', [500, 600, 700]],
  ['barlow-condensed', [600, 700, 800]],
  ['barlow-condensed', [800, 900], 'italic'],
]
let css = '/* Archivo generado por scripts/build_assets.mjs — fuentes latin + latin-ext (woff2) */\n'
for (const [family, weights, style = 'normal'] of FONTS) {
  for (const w of weights) {
    // La hoja completa de cada peso incluye unicode-range por alfabeto: nos quedamos con latin-ext y latin
    const all = readFileSync(join(root, `node_modules/@fontsource/${family}/${w}${style === 'italic' ? '-italic' : ''}.css`), 'utf8')
    const blocks = all.split(/\/\*\s*([\w-]+)\s*\*\//).slice(1)
    for (let i = 0; i < blocks.length; i += 2) {
      const name = blocks[i], body = blocks[i + 1]
      if (!new RegExp(`^${family}-(latin|latin-ext)-${w}-${style}$`).test(name)) continue
      css += body
        .replace(/,\s*url\([^)]*\.woff\)\s*format\(['"]woff['"]\)/g, '')
        .replace(/url\(\.\/files\//g, `url(../node_modules/@fontsource/${family}/files/`)
        .trim() + '\n'
    }
  }
}
writeFileSync(join(root, 'src/fonts.css'), css)
console.log('fonts.css:', (css.match(/@font-face/g) || []).length, 'reglas @font-face')
