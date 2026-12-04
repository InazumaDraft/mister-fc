import { useEffect } from 'react'
import { useGame } from './store'
import { AppBar, Sidebar, TopBar, BottomNav, Toasts, Footer, MoreSheet } from './components/Layout'
import NewGame from './pages/NewGame'
import Dashboard from './pages/Dashboard'
import Squad from './pages/Squad'
import Lineup from './pages/Lineup'
import LiveMatch from './pages/LiveMatch'
import Transfers from './pages/Transfers'
import Calendar from './pages/Calendar'
import Results from './pages/Results'
import Facilities from './pages/Facilities'
import Competition from './pages/Competition'
import Season from './pages/Season'
import PlayerModal from './modals/PlayerModal'
import PreMatchModal from './modals/PreMatchModal'
import MatchReportModal from './modals/MatchReportModal'
import NegotiationModal from './modals/NegotiationModal'
import { InboxModal, MessageModal, ConfirmResetModal, ClubModal } from './modals/Misc'
import { PalmaresModal } from './modals/PalmaresModal'
import BackupModal from './modals/BackupModal'
import UpdateBanner from './components/UpdateBanner'
import { ThemeController } from './components/CompLogo'
import { crashedBefore } from './lib/diag'

function Modals() {
  const { modal, setModal } = useGame()
  if (!modal) return null
  const close = () => setModal(null)
  switch (modal.type) {
    case 'player': return <PlayerModal pid={modal.pid} onClose={close} />
    case 'prematch': return <PreMatchModal fixtureId={modal.fixtureId} onClose={close} />
    case 'report': return <MatchReportModal key={`${modal.fixtureId}-${modal.tab || ''}`} fixtureId={modal.fixtureId} fresh={modal.fresh} back={modal.back} tab={modal.tab} scroll={modal.scroll} onClose={close} />
    case 'negotiate': return <NegotiationModal {...modal} onClose={close} />
    case 'inbox': return <InboxModal onClose={close} />
    case 'message': return <MessageModal id={modal.id} onClose={close} />
    case 'confirmReset': return <ConfirmResetModal onClose={close} />
    case 'club': return <ClubModal clubId={modal.clubId} onClose={close} />
    case 'palmares': return <PalmaresModal clubId={modal.clubId} onClose={close} onBack={modal.from === 'club' ? () => setModal({ type: 'club', clubId: modal.clubId }) : null} />
    case 'more': return <MoreSheet onClose={close} />
    case 'backup': return <BackupModal onClose={close} />
    default: return null
  }
}

// Capa de espera mientras el motor trabaja (crear el mundo, simular jornadas, nueva temporada)
function BusyOverlay() {
  const { busy } = useGame()
  if (!busy) return null
  return (
    <div className="fixed inset-0 z-[90] flex items-center justify-center bg-surface-900/80" role="status" aria-live="polite">
      <div className="mx-6 max-w-sm rounded-2xl border border-border-strong bg-surface-800 px-6 py-5 text-center shadow-2xl">
        <div className="mx-auto mb-3 h-9 w-9 animate-spin rounded-full border-[3px] border-surface-600 border-t-accent" />
        <div className="font-heading text-sm font-semibold text-text-primary">{busy}</div>
      </div>
    </div>
  )
}

// Si Safari cerró la página de golpe (falta de memoria) y la ha vuelto a abrir, se avisa una vez de que la partida
// sigue desde el último guardado
function CrashNotice() {
  const { loaded, toast } = useGame()
  useEffect(() => {
    if (!loaded || !crashedBefore) return
    toast('El juego se cerró de golpe (el navegador se quedó sin memoria). Sigues desde el último guardado. Si pasa a menudo, cierra otras pestañas.', 'info')
  }, [loaded]) // eslint-disable-line react-hooks/exhaustive-deps
  return null
}

export default function App() {
  const { state, loaded, route, live, navigate } = useGame()
  useEffect(() => {
    if (!loaded) return
    if (!state && route.path !== 'nueva') navigate('nueva')
    if (state && route.path === 'nueva') navigate('inicio')
    if (route.path === 'partido' && !live && state) navigate('inicio')
  }, [state, loaded, route.path, live, navigate])

  if (!loaded) return (
    <div className="min-h-dvh-safe flex items-center justify-center">
      <div className="text-center"><div className="mx-auto mb-3 h-9 w-9 animate-spin rounded-full border-[3px] border-surface-600 border-t-accent" /><div className="text-sm text-text-muted">Cargando partida…</div></div>
    </div>
  )
  if (!state) return (<><ThemeController /><AppBar /><NewGame /><Footer /><Modals /><Toasts /><BusyOverlay /><UpdateBanner /><CrashNotice /></>)
  if (route.path === 'partido' && live) return (<><ThemeController /><LiveMatch /><Modals /><Toasts /></>)

  const [top, sub] = route.path.split('/')
  let page
  switch (top) {
    case 'plantilla': page = <Squad />; break
    case 'alineacion': page = <Lineup />; break
    case 'fichajes': page = <Transfers tab={sub || 'mercado'} />; break
    case 'calendario': page = <Calendar />; break
    case 'resultados': page = <Results />; break
    case 'instalaciones': page = <Facilities />; break
    case 'competiciones': page = <Competition tab={sub || 'clasificacion'} />; break
    case 'temporada': page = <Season />; break
    default: page = <Dashboard />
  }
  return (
    <div className="min-h-dvh-safe pb-[calc(6rem+env(safe-area-inset-bottom))] lg:pb-0 lg:pl-[248px]">
      <ThemeController />
      <Sidebar />
      <TopBar />
      <main className="text-text-body lg:[&>div]:px-8">{page}</main>
      <Footer />
      <BottomNav />
      <Modals />
      <Toasts />
      <BusyOverlay />
      <UpdateBanner />
      <CrashNotice />
    </div>
  )
}
