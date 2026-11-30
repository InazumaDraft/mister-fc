import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './fonts.css'
import './index.css'
import { GameProvider } from './store'
import App from './App'

// tras actualizar a una versión nueva se entra con «?v=…» (para saltarse la caché): se quita de la dirección
try { if (/[?&]v=/.test(window.location.search)) window.history.replaceState(null, '', window.location.pathname + window.location.hash) } catch { /* nada */ }

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <div id="app-scroll">
      <GameProvider>
        <App />
      </GameProvider>
    </div>
  </StrictMode>,
)
