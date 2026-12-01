// Versión para publicar en la web (GitHub Pages): el index.html autocontenido más
//  · version.json: el juego lo consulta y, si hay una versión nueva, avisa para actualizar (la partida se conserva);
//  · manifiesto e iconos: se puede añadir a la pantalla de inicio del móvil como una app;
//  · etiquetas para la vista previa del enlace al compartirlo (WhatsApp, Telegram, redes).
// Resultado en build/web.
//   npm run build:web            (SITE_URL=https://usuario.github.io/repositorio/ para la imagen de la vista previa)
import { execSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..')
const build = process.env.MFC_BUILD || new Date().toISOString().slice(0, 16).replace(/[-:]/g, '').replace('T', '-')
const run = (cmd) => execSync(cmd, { cwd: root, stdio: 'inherit', env: { ...process.env, MFC_BUILD: build, MFC_DATA: 'fetch' } })
const out = path.join(root, 'build/web')
// los datos van aparte (data/world.bin con los jugadores y data/crests.json con los escudos) y el juego los descarga al
// arrancar: el HTML pesa ~4 MB y Safari no guarda 20 MB de texto de la página en memoria toda la partida
run('npx vite build --config vite.standalone.config.js')
fs.rmSync(out, { recursive: true, force: true })
fs.mkdirSync(out, { recursive: true })
fs.cpSync(path.join(root, 'web'), out, { recursive: true })
run(`node scripts/inject_data.mjs build/web-html/index.html --external build/web/data${process.env.MFC_CRESTS === 'files' ? ' --crests-dir build/web/crests' : ''}`)

const site = process.env.SITE_URL ? process.env.SITE_URL.replace(/\/?$/, '/') : ''
const desc = 'Mánager de fútbol con 193 ligas reales de todo el mundo, copas, Champions y selecciones. Gratis en el navegador; tu partida se guarda en tu dispositivo.'
// Sin apple-mobile-web-app-status-bar-style: es lo que pide Apple desde iOS 26 («the status bar should automatically
// appear in the same color as the webpage»). Con «black-translucent» (las instalaciones hasta el 30 nov) la página va por
// debajo de la hora y iOS desenfoca la parte de arriba sin remedio; sin la etiqueta, la página empieza bajo la hora y la
// franja #mfc-edge le da el color del juego, sin desenfoque. iOS guarda la etiqueta al añadir el icono a la pantalla de
// inicio: para las instalaciones antiguas, index.css baja el contenido por debajo de la franja desenfocada (--top-inset).
const head = [
  `<meta name="description" content="${desc}" />`,
  '<link rel="manifest" href="manifest.webmanifest" />',
  '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png" />',
  '<meta name="mobile-web-app-capable" content="yes" />',
  '<meta name="apple-mobile-web-app-capable" content="yes" />',
  '<meta name="apple-mobile-web-app-title" content="Míster FC" />',
  '<meta property="og:type" content="website" />',
  '<meta property="og:title" content="Míster FC · Mánager de fútbol" />',
  `<meta property="og:description" content="${desc}" />`,
  ...(site ? [`<meta property="og:url" content="${site}" />`, `<meta property="og:image" content="${site}og-image.png" />`, '<meta property="og:image:width" content="1200" />', '<meta property="og:image:height" content="630" />', '<meta name="twitter:card" content="summary_large_image" />'] : []),
  `<meta name="mfc-build" content="${build}" />`,
]
let html = fs.readFileSync(path.join(root, 'build/web-html/index.html'), 'utf8')
const h = html.indexOf('</head>')
if (h < 0) throw new Error('Sin </head>')
html = html.slice(0, h) + '  ' + head.join('\n    ') + '\n  ' + html.slice(h)
fs.writeFileSync(path.join(out, 'index.html'), html)
fs.writeFileSync(path.join(out, 'version.json'), JSON.stringify({ build, date: new Date().toISOString() }) + '\n')
const size = fs.statSync(path.join(out, 'index.html')).size
const dsize = fs.readdirSync(path.join(out, 'data')).reduce((a, f) => a + fs.statSync(path.join(out, 'data', f)).size, 0)
console.log(`build/web listo · versión ${build} · index.html ${(size / 1e6).toFixed(1)} MB + datos ${(dsize / 1e6).toFixed(1)} MB${site ? ` · ${site}` : ''}`)
