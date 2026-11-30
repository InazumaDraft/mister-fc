// Si una pantalla falla al dibujarse, en vez de quedarse en blanco se ve este aviso (y el error queda en el informe)
import { Component } from 'react'
import { logEvent, diagReport } from '../lib/diag'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null, copied: false }
  }
  static getDerivedStateFromError(error) { return { error } }
  componentDidCatch(error, info) {
    logEvent('pantalla', error?.message || String(error), { stack: `${error?.stack || ''}\n${info?.componentStack || ''}`.slice(0, 900) })
  }
  render() {
    if (!this.state.error) return this.props.children
    const home = () => { try { window.location.hash = '#/inicio' } catch { /* nada */ } this.setState({ error: null }) }
    const copy = async () => {
      const txt = await diagReport()
      try { await navigator.clipboard.writeText(txt); this.setState({ copied: true }) } catch { window.prompt('Copia este informe:', txt) }
    }
    const btn = 'w-full h-11 rounded-full font-bold text-[14px]'
    return (
      <div className="min-h-[100dvh] flex items-center justify-center p-6" style={{ background: '#0b1310', color: '#e6efe9' }}>
        <div className="max-w-sm w-full text-center space-y-3">
          <div className="text-4xl">⚠️</div>
          <h1 className="text-xl font-bold">Algo ha fallado en esta pantalla</h1>
          <p className="text-sm opacity-75">Tu partida está guardada. Vuelve al inicio o recarga el juego. Si se repite, copia el informe y mándaselo al creador del juego.</p>
          <p className="text-[11px] opacity-50 break-words">{String(this.state.error?.message || this.state.error).slice(0, 160)}</p>
          <button type="button" onClick={home} className={btn} style={{ background: '#c8f23a', color: '#0b1310' }}>Volver al inicio</button>
          <button type="button" onClick={() => window.location.reload()} className={btn} style={{ background: '#1c2a24', color: '#e6efe9' }}>Recargar el juego</button>
          <button type="button" onClick={copy} className="text-[13px] underline opacity-80">{this.state.copied ? 'Informe copiado ✔' : 'Copiar informe del error'}</button>
        </div>
      </div>
    )
  }
}
