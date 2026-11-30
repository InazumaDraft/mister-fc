// Almacenamiento seguro: usa localStorage cuando está disponible (juego abierto en el navegador)
// y recurre a memoria en entornos donde está bloqueado (iframes aislados, vistas previas,
// modos privados estrictos…). Así el juego nunca se rompe por no poder guardar.
const mem = new Map()
let ls = null
try {
  ls = window.localStorage
  const k = '__misterfc_test__'
  ls.setItem(k, '1')
  ls.removeItem(k)
} catch {
  ls = null
}

export const persistentStorage = !!ls

export function getItem(key) {
  if (mem.has(key)) return mem.get(key)
  try { return ls ? ls.getItem(key) : null } catch { return null }
}

export function setItem(key, value) {
  try {
    if (ls) { ls.setItem(key, String(value)); mem.delete(key); return true }
  } catch { /* cuota excedida o bloqueado: se guarda en memoria */ }
  mem.set(key, String(value))
  return false
}

export function removeItem(key) {
  mem.delete(key)
  try { if (ls) ls.removeItem(key) } catch { /* nada */ }
}
