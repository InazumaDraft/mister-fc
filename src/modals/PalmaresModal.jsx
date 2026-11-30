import { useGame } from '../store'
import { Modal, ModalHeader } from '../components/ui'
import { TrophyCabinet } from '../components/Palmares'
import { compName, COUNTRIES } from '../game/career'

// Vitrina de trofeos de un club. Se abre desde la ficha del club (tocando un equipo en cualquier tabla) y desde la plantilla.
export function PalmaresModal({ clubId, onClose, onBack }) {
  const { state } = useGame()
  const c = state.clubs[clubId]
  return (
    <Modal onClose={onClose} maxWidth="max-w-xl">
      <ModalHeader onClose={onClose} sub={c ? (c.nt ? 'Selección nacional' : c.league ? compName(state, c.league) : COUNTRIES[c.country]?.name || '') : ''}>Palmarés</ModalHeader>
      <div className="px-4 sm:px-5 pt-3 pb-5">
        {onBack && (
          <button type="button" onClick={onBack} className="mb-3 inline-flex items-center gap-1 rounded-full px-2.5 py-1 -ml-1 text-xs font-semibold text-text-secondary hover:text-text-primary hover:bg-surface-700">
            <svg viewBox="0 0 24 24" className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M15 6l-6 6 6 6" /></svg>{c?.nt ? 'Volver a la selección' : 'Volver a la ficha del club'}
          </button>
        )}
        <TrophyCabinet clubId={clubId} />
      </div>
    </Modal>
  )
}
