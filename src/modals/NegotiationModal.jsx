import { useState } from 'react'
import { useGame } from '../store'
import { Modal, ModalHeader, Button, Crest, RatingBadge, PosBadge, Flag, cx, FreeAgentCrest, FREE_AGENTS } from '../components/ui'
import { clubRespond, playerAgree, completeSigning, userPrice, talkKey, transferWindowOpen } from '../game/career'
import { money } from '../game/utils'

// Fichajes como en World Soccer Champs: el precio es su valor de mercado y, si lo pagas, el jugador es tuyo. Muy de vez
// en cuando el club sube el precio (unos millones, nunca más de 10) y decides si lo pagas o lo dejas. Los agentes libres
// también cuestan su valor (prima de fichaje, sueldo y comisiones en un solo precio), pero nunca piden más.
export default function NegotiationModal({ kind, pid, onClose }) {
  const { state, actSync, toast } = useGame()
  const p = state.players[pid]
  const club = p.club ? state.clubs[p.club] : null
  const me = state.clubs[state.clubId]
  const free = kind === 'free' || !club
  const base = userPrice(state, pid)
  // si el club ya había subido el precio de este jugador, se ve desde el principio (no cambia por volver a abrir la ficha)
  const known = free ? null : state.talks[talkKey('ask', pid)]
  const [counter, setCounter] = useState(() => (known && known.extra && known.base === base && known.club === p.club && state.date <= known.until
    ? { price: known.price, extra: known.extra, text: `El ${club.name} sube el precio: quiere ${money(known.extra)} más y deja a ${p.name} en ${money(known.price)}.` }
    : null))
  const [done, setDone] = useState(null)
  const price = !free && counter ? counter.price : base
  const open = transferWindowOpen(state)
  const afford = me.transferBudget >= price

  const sign = (fee) => {
    const r = actSync((s) => playerAgree(s, pid))
    const res = actSync((s) => completeSigning(s, pid, fee, r.wage, r.years))
    setDone(res.pending ? `Acuerdo cerrado. ${p.name} se incorporará cuando se abra el mercado.` : `¡${p.name} es nuevo jugador del ${me.name}!`)
    toast(res.pending ? `Acuerdo cerrado con ${p.name}.` : `¡Fichaje completado: ${p.name}!`, 'success')
  }
  const buy = () => {
    if (free) { if (me.transferBudget >= price) sign(price); else toast(`No tienes presupuesto suficiente (${money(me.transferBudget)} disponibles).`, 'warn'); return }
    const r = actSync((s) => clubRespond(s, pid, price))
    if (r.status === 'accepted') sign(price)
    else if (r.status === 'counter') setCounter({ price: r.counter, extra: r.extra, text: r.text })
    else if (r.text) toast(r.text, 'warn')
  }

  return (
    <Modal onClose={onClose} maxWidth="max-w-xl">
      <ModalHeader onClose={onClose} sub={free ? FREE_AGENTS : `Traspaso desde el ${club.name}`}>Fichaje</ModalHeader>
      <div className="px-5 py-4 border-b border-border-default flex items-center gap-3">
        <PosBadge pos={p.pos} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2"><Flag code={p.flag} /><span className="font-semibold text-text-primary truncate">{p.name}</span><span className="text-xs text-text-muted">{p.age} años</span></div>
          <div className="text-xs text-text-muted flex items-center gap-1.5 mt-0.5">{club ? <><Crest id={club.id} className="w-4 h-4" />{club.name}</> : <><FreeAgentCrest className="w-4 h-4" /><span className="text-accent-green font-semibold">{FREE_AGENTS}</span></>}</div>
        </div>
        <RatingBadge value={p.ovr} />
      </div>

      <div className="px-5 py-5 space-y-3">
        <div className="flex items-end justify-between gap-3">
          <div>
            <div className="text-[11px] text-text-muted">{free ? 'Agente libre · prima, sueldo y comisiones' : counter ? 'Precio que pide el club' : 'Valor de mercado'}</div>
            <div data-testid="precio" className="font-heading text-3xl font-bold text-text-primary tabular-nums">{money(price)}</div>
          </div>
          {counter && <div className="text-right text-xs text-text-muted">Valor de mercado<br /><span className="line-through tabular-nums">{money(base)}</span></div>}
        </div>
        {counter && !done && (
          <div data-testid="contraoferta" className="flex items-start gap-2.5 rounded-2xl bg-surface-700 px-3.5 py-2.5 text-sm text-text-body ring-1 ring-accent-gold/40 animate-slide-up">
            <Crest id={club.id} className="w-6 h-6 mt-0.5" />
            <span>{counter.text}</span>
          </div>
        )}
        {free && !done && <div className="text-[12px] text-text-muted">Sin club con el que negociar: pagas ese precio y el jugador es tuyo, sin regateos.</div>}
        <div className="text-[12px] text-text-muted">Presupuesto disponible: <b className={afford ? 'text-accent-green' : 'text-accent-red'}>{money(me.transferBudget)}</b>{!afford && !done && ' · no te llega'}</div>
        {!open && !done && <div className="text-[12px] text-accent-gold">Mercado cerrado: el jugador se incorporará al abrirse la ventana.</div>}
      </div>

      <div className="px-5 py-4 border-t border-border-default">
        {done ? (
          <div className="text-center">
            <div className="font-heading text-lg font-bold text-accent-green">{done}</div>
            <Button className="mt-3" size="sm" onClick={onClose}>Cerrar</Button>
          </div>
        ) : (
          <div className={cx('flex items-center gap-2', 'justify-end')}>
            <Button size="sm" variant="secondary" onClick={onClose}>{counter ? 'Dejarlo' : 'Cancelar'}</Button>
            <Button size="sm" disabled={!afford} onClick={buy}>{counter && !free ? `Pagar ${money(price)}` : `Fichar por ${money(price)}`}</Button>
          </div>
        )}
      </div>
    </Modal>
  )
}
