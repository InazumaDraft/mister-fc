// Compilación en un único index.html autocontenido (JS, CSS, fuentes, escudos y banderas en línea).
// Se abre con doble clic, sin servidor y sin conexión a internet.
//   npm run build:standalone  →  ../index.html
//
// Los datos grandes del «Mundo» (world.json ~17 MB y crests.json ~25 MB) no pasan por el empaquetador: se importan como
// módulos virtuales que leen un <script> del HTML y scripts/inject_data.mjs inserta esos bloques en el HTML ya compilado.
// Así la compilación necesita muy poca memoria. world.json va comprimido (gzip + base64, ~4 MB): se descomprime al
// cargar con fflate (síncrono, sin esperar a nada); los escudos ya son WebP y van tal cual.
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

const DATA = { 'world/world.json': 'mfc-world', 'world/crests.json': 'mfc-crests' }
function inlineData() {
  return {
    name: 'mfc-inline-data',
    enforce: 'pre',
    resolveId(src) {
      for (const [k, id] of Object.entries(DATA)) if (src.endsWith(k)) return '\0' + id
      return null
    },
    load(id) {
      if (!id.startsWith('\0mfc-')) return null
      const el = JSON.stringify(id.slice(1))
      return `import { gunzipSync } from 'fflate'
const el = document.getElementById(${el})
let txt = el.textContent
if (el.dataset.enc === 'gzip-base64') {
  const bin = atob(txt.trim())
  const u8 = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i)
  txt = new TextDecoder().decode(gunzipSync(u8))
}
const data = JSON.parse(txt)
if (data.playerCols) {
  // jugadores guardados por columnas: se rehacen las filas (con el nombre corto deducido cuando falta)
  const F = data.playerFields, C = data.playerCols, n = C[F[0]].length
  const rows = new Array(n)
  const iName = F.indexOf('name'), iShort = F.indexOf('short')
  for (let r = 0; r < n; r++) {
    const row = new Array(F.length)
    for (let i = 0; i < F.length; i++) row[i] = C[F[i]][r]
    if (iShort >= 0 && row[iShort] == null) { const parts = String(row[iName]).split(' '); row[iShort] = parts.length === 1 ? row[iName] : parts.slice(1).join(' ') }
    rows[r] = row
  }
  data.players = rows
  delete data.playerCols
}
el.remove()
export default data
`
    },
  }
}

export default defineConfig({
  // identificador de la compilación: la versión web lo compara con version.json para avisar de que hay una nueva
  define: { __MFC_BUILD__: JSON.stringify(process.env.MFC_BUILD || 'local') },
  base: './',
  publicDir: false,
  plugins: [inlineData(), react(), tailwindcss(), viteSingleFile({ removeViteModuleLoader: true })],
  build: {
    outDir: 'build/standalone',
    emptyOutDir: true,
    assetsInlineLimit: () => true,
    chunkSizeWarningLimit: 100000,
    cssCodeSplit: false,
    modulePreload: false,
    reportCompressedSize: false,
  },
})
