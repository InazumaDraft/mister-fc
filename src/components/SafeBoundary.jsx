// Si una pantalla (o una parte de ella) falla al dibujarse, se ve lo de reserva en lugar de que se caiga toda la app: la
// barra de arriba («Continuar», «Resumen») y el menú siguen funcionando y nadie se queda atascado sin poder seguir
import { Component } from 'react'
import { logEvent } from '../lib/diag'

export default class SafeBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }
  static getDerivedStateFromError(error) { return { error } }
  // al cambiar de pantalla (o de temporada) se vuelve a intentar dibujar
  componentDidUpdate(prev) {
    if (this.state.error && prev.resetKey !== this.props.resetKey) this.setState({ error: null })
  }
  componentDidCatch(error, info) {
    logEvent('pantalla', `${this.props.name || 'pantalla'}: ${error?.message || error}`, { stack: `${error?.stack || ''}\n${info?.componentStack || ''}`.slice(0, 900) })
  }
  render() {
    const { error } = this.state
    if (!error) return this.props.children
    const fb = this.props.fallback
    return typeof fb === 'function' ? fb(error, () => this.setState({ error: null })) : (fb ?? null)
  }
}
