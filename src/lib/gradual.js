// Dibujar por partes: de una lista larga (las 18 tablas de «Todos los grupos»…) se dibujan primero unas pocas y el resto
// de `step` en `step`, una parte por fotograma. Mientras tanto la pantalla responde (tocar, desplazarse, el botón
// «atrás»); dibujarlo todo de golpe la dejaba bloqueada varios segundos en un móvil modesto. `key`: al cambiar
// (otra competición, otro grupo…) se vuelve a empezar por las primeras.
import { useEffect, useState } from 'react'

export function useGradual(total, key, first = 2, step = 2) {
  const [st, setSt] = useState({ key, n: first })
  const n = st.key === key ? st.n : first
  useEffect(() => {
    if (n >= total) return undefined
    let t = 0
    const r = requestAnimationFrame(() => { t = setTimeout(() => setSt({ key, n: n + step }), 0) })
    return () => { cancelAnimationFrame(r); clearTimeout(t) }
  }, [n, total, key, step])
  return Math.min(n, total)
}
