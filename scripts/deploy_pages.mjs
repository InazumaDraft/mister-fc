// Publica el juego en GitHub Pages: compila la versión web (build/web) y la sube a la rama gh-pages del repositorio
// como un único commit que sustituye a la versión anterior (así el repositorio no crece con cada actualización).
// La dirección del juego no cambia nunca, así que las partidas de cada jugador (guardadas en su navegador) se conservan.
//
//   GH_REPO=usuario/mister-fc GH_TOKEN=github_pat_… npm run deploy
//
//  · GH_REPO se puede omitir si el remoto «origin» es el repositorio de GitHub; GH_TOKEN, si git ya tiene credenciales.
//  · La primera vez activa GitHub Pages desde la rama gh-pages (si el token tiene los permisos Pages y Administration;
//    si no, se activa a mano en Settings → Pages → Deploy from a branch → gh-pages / (root)).
//  · DRY=1 compila y prepara la publicación sin subir nada. SKIP_BUILD=1 publica lo que ya haya en build/web.
import { execFileSync, execSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..')
const git = (args, cwd = root, inherit = false) => execFileSync('git', args, { cwd, encoding: 'utf8', stdio: inherit ? 'inherit' : ['ignore', 'pipe', 'pipe'] })?.trim?.()

let repo = process.env.GH_REPO
if (!repo) { try { repo = git(['remote', 'get-url', 'origin']).match(/github\.com[/:]([^/]+\/[^/]+?)(?:\.git)?$/)?.[1] } catch { /* sin remoto */ } }
if (!repo || !/^[\w.-]+\/[\w.-]+$/.test(repo)) { console.error('Falta el repositorio: GH_REPO=usuario/repositorio npm run deploy'); process.exit(1) }
const [owner, name] = repo.split('/')
// repositorio «usuario.github.io» (web principal de la cuenta u organización): se publica en la raíz; SITE_URL para un
// dominio propio
const site = process.env.SITE_URL ? process.env.SITE_URL.replace(/\/?$/, '/')
  : name.toLowerCase() === `${owner.toLowerCase()}.github.io` ? `https://${name.toLowerCase()}/` : `https://${owner.toLowerCase()}.github.io/${name}/`
const token = process.env.GH_TOKEN || ''
const dry = !!process.env.DRY

// 1) compilar
let build
if (process.env.SKIP_BUILD) {
  build = JSON.parse(fs.readFileSync(path.join(root, 'build/web/version.json'), 'utf8')).build
} else {
  build = new Date().toISOString().slice(0, 19).replace(/[-:]/g, '').replace('T', '-')
  execSync('node scripts/build_web.mjs', { cwd: root, stdio: 'inherit', env: { ...process.env, MFC_BUILD: build, SITE_URL: site } })
}

// 2) preparar la rama gh-pages (un único commit) en una carpeta temporal
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'mfc-pages-'))
fs.cpSync(path.join(root, 'build/web'), tmp, { recursive: true })
fs.writeFileSync(path.join(tmp, '.nojekyll'), '') // sin Jekyll: se sirven los archivos tal cual
git(['init', '-q', '-b', 'gh-pages'], tmp)
git(['add', '-A'], tmp)
git(['-c', 'user.name=Míster FC', '-c', `user.email=${owner}@users.noreply.github.com`, 'commit', '-q', '-m', `Versión ${build}`], tmp)
const files = git(['ls-files'], tmp).split('\n')
console.log(`gh-pages preparada · ${files.length} archivos · versión ${build}`)
if (dry) { console.log(`DRY: no se sube nada (${tmp})`); process.exit(0) }

// 3) subir (el token va en una cabecera, nunca en la dirección ni en los mensajes)
const auth = token ? ['-c', `http.https://github.com/.extraheader=AUTHORIZATION: basic ${Buffer.from(`x-access-token:${token}`).toString('base64')}`] : []
try {
  git([...auth, 'push', '--force', '-q', `https://github.com/${repo}.git`, 'gh-pages'], tmp, true)
} catch {
  console.error('No se ha podido subir a GitHub: revisa el token (permiso Contents: Read and write sobre este repositorio).')
  process.exit(1)
} finally { fs.rmSync(tmp, { recursive: true, force: true }) }
console.log(`Subida la versión ${build} a ${repo} (rama gh-pages)`)

// 4) activar GitHub Pages la primera vez y esperar a que la web sirva la versión nueva
const api = async (method, p, body) => {
  const r = await fetch(`https://api.github.com/repos/${repo}${p}`, {
    method,
    headers: { Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  let j = null
  try { j = await r.json() } catch { /* sin cuerpo */ }
  return { status: r.status, j }
}
const manual = 'Actívala en GitHub: Settings → Pages → Build and deployment → Source: «Deploy from a branch» → Branch: gh-pages, / (root) → Save.'
const pages = await api('GET', '/pages')
if (pages.status === 404) {
  const c = await api('POST', '/pages', { source: { branch: 'gh-pages', path: '/' } })
  // 409: GitHub ya lo ha activado solo al recibir la rama gh-pages
  console.log(c.status === 201 || c.status === 409 ? 'GitHub Pages activado (rama gh-pages)' : `No se ha podido activar GitHub Pages (${c.status}). ${manual}`)
} else if (pages.status === 200 && pages.j?.build_type !== 'workflow' && pages.j?.source?.branch !== 'gh-pages') {
  const u = await api('PUT', '/pages', { source: { branch: 'gh-pages', path: '/' } })
  console.log(u.status === 204 ? 'GitHub Pages ahora publica la rama gh-pages' : `GitHub Pages publica otra rama (${pages.j?.source?.branch}). ${manual}`)
}
const deadline = Date.now() + 8 * 60 * 1000
process.stdout.write('Esperando a que GitHub Pages publique la versión nueva')
while (Date.now() < deadline) {
  try {
    const r = await fetch(`${site}version.json?t=${Date.now()}`, { cache: 'no-store' })
    if (r.ok && (await r.json()).build === build) { console.log(`\n¡Publicado! ${site}`); process.exit(0) }
  } catch { /* aún no */ }
  process.stdout.write('.')
  await new Promise((res) => setTimeout(res, 10000))
}
console.log(`\nSubido, pero la web aún no muestra la versión ${build}. Mira la pestaña Actions del repositorio. ${site}`)
