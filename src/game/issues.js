// Red de seguridad del juego: un paso que falla (una partida guardada con algún dato raro, un caso que no se había
// previsto…) no puede dejar a nadie atascado sin poder seguir jugando. El paso se salta, se sigue con los demás y el fallo
// queda apuntado (en la consola y en el informe de errores de «Más → Copia de seguridad → Copiar informe»).
let reporter = null
const seen = new Map()

export function onGameIssue(fn) { reporter = fn }

export function reportIssue(label, e) {
  const msg = `${label}: ${e?.message || e}`
  const n = (seen.get(msg) || 0) + 1
  seen.set(msg, n)
  if (n > 3) return // el mismo fallo repetido (p. ej. en cada partido de un día) se apunta solo las primeras veces
  try { console.warn(`[Míster FC] ${msg}`, e) } catch { /* nada */ }
  try { reporter?.(label, e) } catch { /* nada */ }
}

// Ejecuta un paso; si falla, avisa y devuelve el valor de reserva (o lo que devuelva la función de reserva)
export function safeStep(label, fn, fallback) {
  try {
    return fn()
  } catch (e) {
    reportIssue(label, e)
    if (typeof fallback === 'function') {
      try { return fallback() } catch (e2) { reportIssue(`${label} (reserva)`, e2); return undefined }
    }
    return fallback
  }
}
