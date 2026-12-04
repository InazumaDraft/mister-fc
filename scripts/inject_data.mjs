// Inserta los datos del «Mundo» en el index.html autocontenido (ver vite.standalone.config.js).
//   node scripts/inject_data.mjs [build/standalone/index.html]
// Con --external <carpeta> (versión web) los datos no van dentro del HTML: se escriben en <carpeta>/world.bin (gzip) y
// <carpeta>/crests.json, que el juego descarga al arrancar.
import fs from 'node:fs'
import path from 'node:path'
import zlib from 'node:zlib'
import crypto from 'node:crypto'

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..')
const args = process.argv.slice(2)
const ext = args.includes('--external') ? path.resolve(root, args[args.indexOf('--external') + 1]) : null
const crestDir = args.includes('--crests-dir') ? path.resolve(root, args[args.indexOf('--crests-dir') + 1]) : null
const file = path.resolve(root, args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--external' && args[i - 1] !== '--crests-dir') || 'build/standalone/index.html')
if (ext) fs.mkdirSync(ext, { recursive: true })
// world.json va comprimido (gzip + base64: ~17 MB → ~4 MB); los escudos ya son WebP comprimidos y van como JSON
// [id, archivo, gzip, nombre en la versión web]; los logos de las competiciones: scripts/fetch_comp_logos.py
const blocks = [['mfc-world', 'src/data/world/world.json', true, 'world.bin'], ['mfc-crests', 'src/data/world/crests.json', false, 'crests.json'], ['mfc-logos', 'src/data/world/comp_logos.json', false, 'logos.json']]
let html = fs.readFileSync(file, 'utf8')
if (html.includes('id="mfc-world"')) throw new Error('El HTML ya contiene los datos')
let tags = ''
for (const [id, rel, gz, outName] of blocks) {
  let txt = fs.readFileSync(path.join(root, rel), 'utf8')
  const obj = JSON.parse(txt) // validación
  if (obj.playerFields && Array.isArray(obj.players)) {
    // jugadores por columnas (comprime un 17 % mejor) y el nombre corto solo cuando no es «el resto del nombre»;
    // el cargador del index.html reconstruye las filas (vite.standalone.config.js)
    const F = obj.playerFields, iName = F.indexOf('name'), iShort = F.indexOf('short')
    const cols = {}
    F.forEach((f, i) => { cols[f] = obj.players.map((p) => p[i]) })
    const rest = (name) => { const parts = String(name).split(' '); return parts.length === 1 ? name : parts.slice(1).join(' ') }
    if (iName >= 0 && iShort >= 0) cols.short = obj.players.map((p) => (p[iShort] === rest(p[iName]) ? null : p[iShort]))
    obj.players = null
    obj.playerCols = cols
    txt = JSON.stringify(obj)
  }
  if (ext && crestDir && id === 'mfc-crests') {
    // un archivo por escudo (las direcciones las pone vite.standalone.config.js)
    fs.mkdirSync(crestDir, { recursive: true })
    let n = 0, bytes = 0
    for (const [k, src] of Object.entries(obj)) {
      if (src[0] === '=') continue
      const buf = Buffer.from(src.slice(src.indexOf(',') + 1), 'base64')
      fs.writeFileSync(path.join(crestDir, `${k}.webp`), buf)
      n++; bytes += buf.length
    }
    console.log(`  ${rel} → ${path.relative(root, crestDir)}/ (${n} escudos, ${(bytes / 1e6).toFixed(1)} MB)`)
    continue
  }
  if (ext) {
    const out = path.join(ext, outName)
    const buf = gz ? zlib.gzipSync(Buffer.from(txt, 'utf8'), { level: 9 }) : Buffer.from(txt, 'utf8')
    fs.writeFileSync(out, buf)
    // huella del contenido en la dirección (vite.standalone.config.js, dataMark): data/world.bin?v=<huella>
    const mark = `__MFC_V_${id.replace(/-/g, '_')}__`
    const parts = html.split(mark)
    if (parts.length < 2) throw new Error(`Falta ${mark} en el HTML`)
    const hash = crypto.createHash('sha256').update(buf).digest('hex').slice(0, 16)
    html = parts.join(hash)
    console.log(`  ${rel} → ${path.relative(root, out)} (${(fs.statSync(out).size / 1e6).toFixed(1)} MB · ?v=${hash})`)
    continue
  }
  if (gz) {
    const b64 = zlib.gzipSync(Buffer.from(txt, 'utf8'), { level: 9 }).toString('base64')
    tags += `<script type="application/octet-stream" id="${id}" data-enc="gzip-base64">${b64}</script>\n`
    console.log(`  ${rel}: ${(txt.length / 1e6).toFixed(1)} MB → ${(b64.length / 1e6).toFixed(1)} MB comprimido`)
    continue
  }
  // «<» solo puede aparecer dentro de cadenas JSON: \u003c evita cerrar el <script> por accidente
  tags += `<script type="application/json" id="${id}">${txt.replace(/</g, '\\u003c')}</script>\n`
}
// el módulo del juego (unos 3 MB) va en la cabecera: se pasa al final del body, detrás de los datos. Es un módulo, así
// que se ejecuta igual al terminar de leer el HTML, pero el navegador pinta antes la pantalla de carga
const ms = html.indexOf('<script type="module"')
const me = ms >= 0 ? html.indexOf('</script>', ms) : -1
let moduleTag = ''
if (ms >= 0 && me > ms && ms < html.indexOf('<body')) {
  moduleTag = html.slice(ms, me + '</script>'.length)
  html = html.slice(0, ms) + html.slice(me + '</script>'.length)
}
const i = html.lastIndexOf('</body>')
if (i < 0) throw new Error('Sin </body>')
html = html.slice(0, i) + tags + moduleTag + '\n' + html.slice(i)
fs.writeFileSync(file, html)
console.log(ext ? 'datos aparte:' : 'datos insertados:', path.relative(root, file), (fs.statSync(file).size / 1e6).toFixed(1), 'MB')
