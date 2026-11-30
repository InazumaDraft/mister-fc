// Servidor de desarrollo (vista previa en el puerto 5173).
// Para que la vista previa cargue rápido también en el móvil:
//  · todas las respuestas van comprimidas con gzip (los datos del «Mundo» pasan de ~19 MB a ~3 MB);
//  · los escudos no se descargan en bloque (crests.json, ~25 MB): cada escudo se sirve aparte en /__crest/<id>.webp y el
//    navegador solo pide los que aparecen en pantalla (y los guarda en caché).
// La versión autocontenida (index.html) sigue llevando todo dentro: ver vite.standalone.config.js.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import compression from 'compression'

const ROOT = path.dirname(fileURLToPath(import.meta.url))
const CRESTS = path.join(ROOT, 'src/data/world/crests.json')
const VIRTUAL = '\0mfc-crests-dev'

function devCrests() {
  let data = null
  let mtime = 0
  const load = () => {
    const m = fs.statSync(CRESTS).mtimeMs
    if (!data || m !== mtime) { data = JSON.parse(fs.readFileSync(CRESTS, 'utf8')); mtime = m }
    return data
  }
  return {
    name: 'mfc-dev-crests',
    apply: 'serve',
    enforce: 'pre',
    resolveId(src) {
      return src.endsWith('world/crests.json') ? VIRTUAL : null
    },
    load(id) {
      if (id !== VIRTUAL) return null
      // mismo formato que crests.json, pero con la URL del escudo en lugar de la imagen («=<id>» se mantiene: filiales)
      const out = {}
      const v = Math.round(load() && mtime)
      for (const [k, src] of Object.entries(data)) out[k] = src[0] === '=' ? src : `/__crest/${k}.webp?v=${v}`
      return `export default ${JSON.stringify(out)}\n`
    },
    configureServer(server) {
      // registro mínimo de la vista previa en /tmp/mfc-preview.log (documentos, errores y peticiones lentas), para poder
      // ver si el navegador del usuario llega al servidor cuando la vista previa «no carga»
      server.middlewares.use((req, res, next) => {
        const t0 = Date.now()
        res.on('finish', () => {
          const ms = Date.now() - t0
          const doc = req.headers['sec-fetch-dest'] === 'document' || req.url === '/' || req.url?.startsWith('/?')
          if (!doc && res.statusCode < 400 && ms < 3000) return
          const ua = String(req.headers['user-agent'] || '').slice(0, 90)
          fs.appendFile('/tmp/mfc-preview.log', `${new Date().toISOString()} ${res.statusCode} ${ms}ms ${req.method} ${String(req.url).slice(0, 120)} · ${ua}\n`, () => {})
        })
        next()
      })
      // gzip para todo lo que lo admita (módulos, JSON, CSS…); va antes de los middlewares internos de Vite
      server.middlewares.use(compression({ threshold: 1024 }))
      server.middlewares.use('/__crest/', (req, res) => {
        const m = /^\/?(\d+)\.webp/.exec(req.url || '')
        const all = load()
        let src = m ? all[m[1]] : null
        if (src && src[0] === '=') src = all[src.slice(1)]
        if (!src) { res.statusCode = 404; res.end(); return }
        res.setHeader('Content-Type', 'image/webp')
        res.setHeader('Cache-Control', 'public, max-age=31536000, immutable')
        res.end(Buffer.from(src.slice(src.indexOf(',') + 1), 'base64'))
      })
      // si se regeneran los escudos, la lista de URL se actualiza y la página se recarga
      server.watcher.add(CRESTS)
      server.watcher.on('change', (f) => {
        if (path.resolve(f) !== CRESTS) return
        const mod = server.moduleGraph.getModuleById(VIRTUAL)
        if (mod) server.moduleGraph.invalidateModule(mod)
        server.ws.send({ type: 'full-reload' })
      })
    },
  }
}

// Con server.ws desactivado, el cliente de Vite sigue intentando abrir el websocket y llena la consola de errores:
// en la vista previa se le quita ese intento (si otra versión de Vite cambia el código, simplemente no se toca nada).
function noHmrSocket() {
  return {
    name: 'mfc-no-hmr-socket',
    apply: 'serve',
    transform(code, id) {
      if (!id.includes('vite/dist/client/client.mjs')) return null
      const out = code.replace('transport.connect(createHMRHandler(handleMessage));', '/* sin websocket: server.ws = false */')
      return out === code ? null : { code: out, map: null }
    },
  }
}

export default defineConfig({
  define: { __MFC_BUILD__: JSON.stringify('dev') },
  plugins: [devCrests(), noHmrSocket(), react(), tailwindcss()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true,
    strictPort: true,
    // sin websocket de recarga en caliente: si el proxy de la vista previa corta la conexión (p. ej. por inactividad),
    // el cliente de Vite recarga la página y la partida vuelve a empezar; además, así la vista previa del usuario no se
    // recarga sola mientras se editan archivos. Para ver cambios basta con recargar la página.
    hmr: false,
    ws: false,
    // los datos intermedios, la compilación autocontenida y la documentación no forman parte de la app
    watch: { ignored: ['**/scripts/**', '**/build/**', '**/docs/**', '**/*.md'] },
  },
  preview: { host: '0.0.0.0', port: 4173, allowedHosts: true },
})
