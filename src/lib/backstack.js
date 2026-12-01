// Botón «atrás» del móvil (y gesto de volver): cierra la ventana o el selector que esté abierto en lugar de cambiar de
// pantalla o salir del juego. Cada capa abierta (ventana, selector) añade una entrada al historial; al pulsar «atrás» se
// cierra la de arriba. Si la capa se cierra desde la propia interfaz (✕, fondo, una opción), su entrada se quita del
// historial para que «atrás» siga funcionando a la primera.
import { useEffect, useRef } from 'react'

const layers = [] // capas abiertas, la última es la de arriba: { id, close }
let seq = 0
let skip = 0 // popstate que provocamos nosotros al quitar una entrada (no deben cerrar nada)
let pending = null // capa cerrada desde la interfaz cuya entrada aún no se ha quitado (se reutiliza si se abre otra)

const W = typeof window !== 'undefined' ? window : null
const stateId = () => { try { return W.history.state?.mfcLayer ?? null } catch { return null } }

if (W) {
  W.addEventListener('popstate', () => {
    if (skip > 0) { skip--; return }
    const top = layers.pop()
    if (top) { try { top.close() } catch { /* nada */ } }
  })
}

function pushLayer(close) {
  const id = ++seq
  layers.push({ id, close })
  try {
    // una ventana que sustituye a otra (de la ficha de un jugador a la de su club…) reutiliza su entrada: así no se
    // mezclan un «atrás» y un «adelante» del historial en el mismo instante
    if (pending != null && stateId() === pending) { pending = null; W.history.replaceState({ ...(W.history.state || {}), mfcLayer: id }, '') } else W.history.pushState({ ...(W.history.state || {}), mfcLayer: id }, '')
  } catch { /* navegador sin historial */ }
  return id
}

function popLayer(id) {
  const i = layers.findIndex((l) => l.id === id)
  if (i < 0) return // ya la cerró el botón «atrás»
  layers.splice(i, 1)
  if (stateId() !== id) return // entretanto se cambió de pantalla: su entrada ya no es la actual
  pending = id
  Promise.resolve().then(() => {
    if (pending !== id) return // la reutilizó otra ventana
    pending = null
    if (stateId() === id) { skip++; try { W.history.back() } catch { skip-- } }
  })
}

// ¿la entrada actual del historial es de una ventana? (al cambiar de pantalla se sustituye en vez de añadir otra)
export const onLayerEntry = () => stateId() != null

// Registra una capa mientras `active` sea verdadero; `onClose` se llama si el usuario pulsa «atrás»
export function useBackLayer(active, onClose) {
  const ref = useRef(onClose)
  ref.current = onClose
  useEffect(() => {
    if (!active || !W) return undefined
    const id = pushLayer(() => ref.current?.())
    return () => popLayer(id)
  }, [active])
}
