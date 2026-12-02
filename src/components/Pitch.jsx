import { FORMATIONS, POS_GROUP, compatOf, slotPenalty } from '../game/constants'
import { KitShirt, cx, ratingColor, matchRatingColor, fitnessColor } from './ui'

const GK_KIT = { pattern: 'solid', primary: '#f5b83d', secondary: '#1f2937', number: '#1c1917' }
// color de la posición en la etiqueta (mismo código que en el resto del juego: portero, defensa, medio, delantero)
const ROLE_CLS = { GK: 'bg-[#f5b83d] text-[#2b1b00]', DF: 'bg-[#4fb3ff] text-[#04213a]', MF: 'bg-[#2fcf74] text-[#052a14]', FW: 'bg-[#f2554a] text-white' }

// nombre corto para el campo: «Joaquín Muñoz» → «J. Muñoz», «Callum Riley McLeod» → «C. McLeod» (≤ 12 letras si se puede)
const SUFFIX = /^(jr\.?|júnior|junior|filho|neto|sobrinho|ii|iii)$/i
export function pitchName(p) {
  const s = (p.short || p.name || '').trim()
  if (s.length <= 11) return s
  const w = s.split(/\s+/)
  if (w.length < 2) return s
  const ini = w[0][0] + '. '
  const rest = ini + w.slice(1).join(' ')
  if (rest.length <= 12) return rest
  const last = [...w].reverse().find((x, i) => i < w.length - 1 && x.length >= 3 && !SUFFIX.test(x))
  if (!last) return rest
  return (ini + last).length <= 12 ? ini + last : last
}

export function PitchLines() {
  return (
    <>
      <div className="ln frame" />
      <div className="ln mid" /><div className="ln circle" /><div className="ln spot" />
      <div className="ln box-t" /><div className="ln box-b" /><div className="ln six-t" /><div className="ln six-b" />
      <div className="ln arc-t" /><div className="ln arc-b" />
    </>
  )
}

export default function Pitch({ formation, slots, players, kit, selected, onSlotClick, onDropOnSlot, size = 'md', showRatings = true, showFitness = false, className, ratings }) {
  const F = FORMATIONS[formation]
  const dot = size === 'sm' ? 36 : 46
  const drop = (i) => ({
    onDragOver: (e) => { if (onDropOnSlot) { e.preventDefault(); e.dataTransfer.dropEffect = 'move' } },
    onDrop: (e) => { e.preventDefault(); onDropOnSlot && onDropOnSlot(i, e.dataTransfer.getData('text/plain')) },
  })
  return (
    <div className={cx('pitch w-full aspect-[68/100] select-none', className)}>
      <PitchLines />
      {/* camisetas */}
      {F.slots.map((sl, i) => {
        const pid = slots[i]
        const p = pid ? players[pid] : null
        const c = p ? compatOf(p, sl.role) : 1
        const eff = p ? Math.round(slotPenalty(p.ovr, c)) : null
        const isSel = selected && selected.type === 'slot' && selected.index === i
        const fit = p ? p.fitness : 100
        const ring = !p ? null : c < 0.7 ? '#f2554a' : c < 0.85 ? '#f5b83d' : fit < 60 ? '#fb8c3c' : null
        const unavailable = p && (p.injury || p.susp > 0)
        const r = ratings && pid ? ratings[pid] : null
        return (
          <div key={i} className={cx('marker', isSel && 'is-selected')} style={{ left: sl.x + '%', top: sl.y + '%' }}
            draggable={!!onDropOnSlot && !!p}
            onDragStart={(e) => { e.dataTransfer.setData('text/plain', 'slot:' + i); e.dataTransfer.effectAllowed = 'move' }}
            {...drop(i)}
            onClick={() => onSlotClick && onSlotClick(i)}>
            <div className="relative cursor-pointer">
              {p ? (
                <KitShirt kit={sl.role === 'PO' ? GK_KIT : kit} number={p.num} size={dot} ring={isSel ? 'var(--accent)' : ring} className={cx(unavailable && 'opacity-50 grayscale')} />
              ) : (
                <span className="inline-flex items-center justify-center rounded-full border-2 border-dashed border-white/45 text-white/80 text-[10px] font-bold bg-black/10" style={{ width: dot, height: dot }}>{sl.role}</span>
              )}
              {p && showRatings && (
                <span className="absolute -top-1.5 -right-3 min-w-[24px] h-[19px] px-1 rounded-full bg-[#06100b]/90 ring-1 ring-white/10 font-heading font-bold text-[10.5px] flex items-center justify-center tabular-nums"
                  style={{ color: ratings ? (r ? matchRatingColor(r) : '#cbd5e1') : ratingColor(eff) }}>
                  {ratings ? (r ? r.toFixed(1) : '—') : eff}
                </span>
              )}
              {p && (p.injury || p.susp > 0) && <span className="absolute -bottom-0.5 -left-2 w-4 h-4 rounded-full bg-accent-red text-white text-[10px] font-black flex items-center justify-center">{p.injury ? '+' : '!'}</span>}
            </div>
          </div>
        )
      })}
      {/* posición (arriba a la izquierda de la camiseta, como la media a la derecha) y nombre (debajo), en una capa por
          encima de todas las camisetas: ninguna camiseta ni ninguna media las tapa */}
      {F.slots.map((sl, i) => {
        const p = slots[i] ? players[slots[i]] : null
        if (!p) return null
        const isSel = selected && selected.type === 'slot' && selected.index === i
        const at = { left: sl.x + '%', top: sl.y + '%', '--dot': dot + 'px' }
        return [
          <div key={'r' + i} className="marker-pos" style={at} {...drop(i)} onClick={() => onSlotClick && onSlotClick(i)}>
            <span data-role className={cx('marker-role', ROLE_CLS[POS_GROUP[sl.role] || 'MF'])} title={`Posición: ${sl.role}`}>{sl.role}</span>
          </div>,
          <div key={'t' + i} className={cx('marker-tag', sl.y >= 85 && 'is-low')} style={at} {...drop(i)} onClick={() => onSlotClick && onSlotClick(i)}>
            <span data-name className={cx('marker-label', isSel && 'is-selected')} title={p.short}>{pitchName(p)}</span>
            {/* forma física debajo del nombre: cuanto más corta y más roja, más cansado */}
            {showFitness && <span className="marker-fit" data-fit={Math.round(p.fitness)} title={`Forma física ${Math.round(p.fitness)}%`}><i style={{ width: Math.max(4, Math.min(100, p.fitness)) + '%', background: fitnessColor(p.fitness) }} /></span>}
          </div>,
        ]
      })}
    </div>
  )
}
