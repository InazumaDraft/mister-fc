// Lleva un elemento justo debajo de la cabecera (en el móvil se desplaza la página; en pantallas anchas, la columna
// central #app-scroll). Respeta «reducir movimiento».
export function scrollToEl(el, extra = 8) {
  if (!el) return
  const header = document.querySelector('header')
  const head = header && getComputedStyle(header).position === 'sticky' ? header.getBoundingClientRect().height : 0
  const sc = document.getElementById('app-scroll')
  const inner = sc && sc.scrollHeight > sc.clientHeight + 1 && /(auto|scroll)/.test(getComputedStyle(sc).overflowY)
  const behavior = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
  if (inner) sc.scrollTo({ top: Math.max(0, sc.scrollTop + el.getBoundingClientRect().top - sc.getBoundingClientRect().top - head - extra), behavior })
  else window.scrollTo({ top: Math.max(0, window.scrollY + el.getBoundingClientRect().top - head - extra), behavior })
}
// después de que React haya pintado el cambio
export const afterPaint = (fn) => requestAnimationFrame(() => requestAnimationFrame(fn))
