// Diagnóstico para móviles (sobre todo iPhone, donde no se puede ver la consola): guarda los últimos errores y avisa si
// la página se cerró de golpe (Safari la cierra y la vuelve a abrir cuando se queda sin memoria). El informe se puede
// copiar desde «Más → Copia de seguridad» para mandárselo al creador del juego.
import { BUILD } from './backup'

const KEY = 'misterfc:diag'
const MAX = 30
let log = []
try { log = JSON.parse(localStorage.getItem(KEY) || '[]') || [] } catch { log = [] }
const listeners = new Set()
function store() { try { localStorage.setItem(KEY, JSON.stringify(log.slice(-MAX))) } catch { /* sin espacio: solo en memoria */ } }

// errores que no son del juego (extensiones, avisos inofensivos del navegador)
const IGNORE = /ResizeObserver loop|Script error\.?$|extension:\/\/|Non-Error promise rejection captured/i

export function logEvent(kind, msg, extra) {
  const m = String(msg ?? '').slice(0, 500)
  if (kind !== 'cierre' && IGNORE.test(m)) return
  const last = log[log.length - 1]
  if (last && last.kind === kind && last.msg === m) { last.n = (last.n || 1) + 1; last.t = new Date().toISOString(); store(); return }
  log.push({ t: new Date().toISOString(), kind, msg: m, page: typeof location !== 'undefined' ? location.hash : '', build: BUILD, ...(extra || {}) })
  log = log.slice(-MAX)
  store()
  listeners.forEach((f) => { try { f(log) } catch { /* nada */ } })
}
export const getDiag = () => log
export function clearDiag() { log = []; store(); listeners.forEach((f) => f(log)) }
export function onDiag(f) { listeners.add(f); return () => listeners.delete(f) }

// ¿la carga anterior de esta pestaña terminó de golpe? (lo lee la app para avisar)
export let crashedBefore = null

let installed = false
export function installDiag() {
  if (installed || typeof window === 'undefined') return
  installed = true
  window.addEventListener('error', (e) => {
    logEvent('error', e.message || e.error?.message || 'Error', { at: e.filename ? `${String(e.filename).split('/').pop()}:${e.lineno}:${e.colno}` : undefined, stack: e.error?.stack ? String(e.error.stack).slice(0, 700) : undefined })
  })
  window.addEventListener('unhandledrejection', (e) => {
    const r = e.reason
    logEvent('promesa', r?.message || r, { stack: r?.stack ? String(r.stack).slice(0, 700) : undefined })
  })
  // Marca de «página abierta»: se quita al cerrar o recargar la página y al pasar a segundo plano. Si al abrir sigue
  // puesta, la página anterior terminó de golpe estando delante (cierre por memoria) y Safari la ha vuelto a abrir.
  try {
    const prev = sessionStorage.getItem('mfc-alive')
    if (prev) {
      const [page, at] = prev.split('|')
      crashedBefore = { page, at }
      logEvent('cierre', 'La página se cerró de golpe y se volvió a abrir (seguramente el navegador se quedó sin memoria)', { last: page, at })
    }
    const mark = () => { try { sessionStorage.setItem('mfc-alive', `${location.hash}|${new Date().toISOString()}`) } catch { /* nada */ } }
    const unmark = () => { try { sessionStorage.removeItem('mfc-alive') } catch { /* nada */ } }
    mark()
    document.addEventListener('visibilitychange', () => (document.visibilityState === 'hidden' ? unmark() : mark()))
    window.addEventListener('pagehide', unmark)
    window.addEventListener('pageshow', mark)
    window.addEventListener('hashchange', mark)
  } catch { /* sin sessionStorage */ }
}

// Informe para copiar y enviar
export async function diagReport() {
  const nav = typeof navigator !== 'undefined' ? navigator : {}
  let storage = ''
  try { const e = await nav.storage?.estimate?.(); if (e) storage = `${Math.round((e.usage || 0) / 1e6)} MB de ${Math.round((e.quota || 0) / 1e6)} MB` } catch { /* nada */ }
  let persisted = ''
  try { persisted = (await nav.storage?.persisted?.()) ? 'sí' : 'no' } catch { /* nada */ }
  const standalone = (typeof matchMedia !== 'undefined' && matchMedia('(display-mode: standalone)').matches) || nav.standalone ? 'sí' : 'no'
  const lines = [
    'Informe de Míster FC',
    `Versión: ${BUILD} · ${new Date().toISOString()}`,
    `Navegador: ${nav.userAgent || '?'}`,
    `Pantalla: ${typeof screen !== 'undefined' ? `${screen.width}x${screen.height}` : '?'} · ventana ${typeof innerWidth !== 'undefined' ? `${innerWidth}x${innerHeight}` : '?'} · densidad ${typeof devicePixelRatio !== 'undefined' ? devicePixelRatio : '?'}`,
    `Memoria del aparato: ${nav.deviceMemory ? nav.deviceMemory + ' GB' : 'no la dice'} · Guardado: ${storage || '?'} · protegido: ${persisted || '?'} · instalado como app: ${standalone}`,
    `Página: ${typeof location !== 'undefined' ? location.hash : ''}`,
    '',
    log.length ? `Últimos sucesos (${log.length}):` : 'Sin errores registrados.',
    ...log.slice().reverse().map((e) => `· ${e.t.replace('T', ' ').slice(0, 19)} [${e.kind}${e.n ? ` ×${e.n}` : ''}] ${e.msg}${e.at ? ` (${e.at})` : ''}${e.page ? ` en ${e.page}` : ''}${e.last ? ` · estaba en ${e.last}` : ''}${e.stack ? `\n    ${e.stack.split('\n').slice(0, 4).join('\n    ')}` : ''}`),
  ]
  return lines.join('\n')
}
