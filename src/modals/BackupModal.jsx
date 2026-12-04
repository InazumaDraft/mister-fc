// Copia de seguridad de la partida: la partida se guarda sola en el navegador; aquí se descarga en un archivo para no
// perderla (o para seguirla en otro móvil u ordenador) y se carga desde un archivo
import { useEffect, useRef, useState } from 'react'
import { useGame } from '../store'
import { Modal, ModalHeader, Button, cx } from '../components/ui'
import { getDiag, onDiag, clearDiag, diagReport } from '../lib/diag'
import { offlineSupported, offlineStatus, OFFLINE_EVENT } from '../lib/offline'

export function SaveFilePicker({ children, onFile, className }) {
  const ref = useRef(null)
  return (
    <>
      <button type="button" className={className} onClick={() => ref.current?.click()}>{children}</button>
      <input ref={ref} type="file" accept=".mfc,.json,application/octet-stream,application/json" className="hidden"
        onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) onFile(f) }} data-testid="save-file-input" />
    </>
  )
}

export default function BackupModal({ onClose }) {
  const { state, exportCareer, importCareer } = useGame()
  const [persisted, setPersisted] = useState(null)
  const [usage, setUsage] = useState(null)
  const [pending, setPending] = useState(null) // archivo a la espera de confirmar (sustituye la partida actual)
  const [offline, setOffline] = useState(offlineStatus) // jugar sin conexión (src/lib/offline.js)
  useEffect(() => {
    try { navigator.storage?.persisted?.().then(setPersisted).catch(() => {}) } catch { /* sin API */ }
    try { navigator.storage?.estimate?.().then(setUsage).catch(() => {}) } catch { /* sin API */ }
    const upd = () => setOffline(offlineStatus())
    window.addEventListener(OFFLINE_EVENT, upd)
    return () => window.removeEventListener(OFFLINE_EVENT, upd)
  }, [])
  const protect = async () => { try { setPersisted(!!(await navigator.storage?.persist?.())) } catch { setPersisted(false) } }
  const club = state ? state.clubs[state.clubId]?.name : null
  const load = (f) => { if (state) setPending(f); else { onClose(); importCareer(f) } }

  return (
    <Modal onClose={onClose} maxWidth="max-w-lg">
      <ModalHeader onClose={onClose} sub="Tu partida se guarda sola en este dispositivo">Copia de seguridad</ModalHeader>
      <div className="p-5 space-y-4 text-sm text-text-body">
        <p className="leading-relaxed">Cada vez que juegas, la partida se guarda automáticamente en este navegador. Si vas a borrar los datos del navegador, cambiar de móvil o seguir en otro dispositivo, descarga una copia y cárgala allí.</p>
        <div className="grid gap-2">
          <Button onClick={() => exportCareer()} disabled={!state} data-testid="backup-export">Descargar copia de la partida</Button>
          <SaveFilePicker onFile={load} className="inline-flex items-center justify-center rounded-full font-bold h-10 px-4 text-[13px] bg-surface-700 hover:bg-surface-600 text-text-primary border border-border-strong">Cargar una copia…</SaveFilePicker>
        </div>
        {pending && (
          <div className="rounded-2xl border border-accent-gold/40 bg-accent-gold/10 px-4 py-3" data-testid="backup-confirm">
            <div className="text-[13px] text-text-primary">Se sustituirá tu partida actual{club ? ` (${club})` : ''} por la del archivo <b className="break-all">{pending.name}</b>. Si no tienes copia de la actual, se perderá.</div>
            <div className="mt-2.5 flex justify-end gap-2">
              <Button size="sm" variant="ghost" onClick={() => setPending(null)}>Cancelar</Button>
              <Button size="sm" variant="amber" onClick={() => { const f = pending; setPending(null); onClose(); importCareer(f) }}>Cargar la copia</Button>
            </div>
          </div>
        )}
        <div className="rounded-2xl bg-surface-700/50 px-4 py-3 text-[12px] space-y-1">
          <div className="flex items-center justify-between gap-2">
            <span className="text-text-muted">Guardado protegido</span>
            <span className={cx('font-semibold', persisted ? 'text-accent-green' : 'text-text-secondary')}>{persisted == null ? '—' : persisted ? 'Sí' : 'No'}</span>
          </div>
          {persisted === false && <button type="button" onClick={protect} className="text-accent underline text-[12px]">Pedir al navegador que no lo borre</button>}
          {offlineSupported() && (
            <div className="flex items-center justify-between gap-2" data-testid="sin-internet">
              <span className="text-text-muted">Jugar sin internet</span>
              <span className={cx('font-semibold text-right', offline?.ok ? 'text-accent-green' : 'text-text-secondary')}>{offline?.ok ? 'Listo' : offline ? 'Se preparará al abrirlo con internet' : 'Preparando…'}</span>
            </div>
          )}
          {usage?.usage > 0 && <div className="flex items-center justify-between gap-2"><span className="text-text-muted">Espacio que ocupa el juego</span><span className="text-text-secondary">{Math.round(usage.usage / 1e6)} MB</span></div>}
        </div>
        <DiagBox />
        <ul className="text-[11.5px] text-text-muted leading-relaxed list-disc pl-4 space-y-1">
          <li>En iPhone o iPad, añade el juego a la pantalla de inicio (Compartir → «Añadir a pantalla de inicio») y juega desde ese icono: Safari borra los datos de las webs que no se abren en una semana.</li>
          {offlineSupported() && <li>Se puede jugar sin internet (sin wifi ni datos), también desde el icono o el acceso directo: basta con haber abierto el juego una vez con conexión. Las versiones nuevas llegan cuando vuelves a tener internet.</li>}
          <li>No juegues en modo incógnito o privado: al cerrarlo se pierde la partida.</li>
          <li>Cada navegador y cada dispositivo tienen su propia partida.</li>
        </ul>
      </div>
    </Modal>
  )
}

// Informe para el creador: errores y cierres de golpe registrados en este aparato, listo para copiar y enviar
function DiagBox() {
  const [log, setLog] = useState(getDiag())
  const [msg, setMsg] = useState('')
  useEffect(() => onDiag((l) => setLog([...l])), [])
  const crashes = log.filter((e) => e.kind === 'cierre').length
  const errors = log.length - crashes
  const copy = async () => {
    const txt = await diagReport()
    try { await navigator.clipboard.writeText(txt); setMsg('Informe copiado: pégalo en un mensaje para el creador del juego.') } catch {
      try { window.prompt('Copia este informe:', txt) } catch { /* nada */ }
    }
  }
  return (
    <div className="rounded-2xl border border-border-default px-4 py-3 text-[12px]" data-testid="diag-box">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-text-primary">¿Algo no funciona bien?</span>
        <span className="text-text-muted">{log.length ? `${errors} error${errors === 1 ? '' : 'es'} · ${crashes} cierre${crashes === 1 ? '' : 's'}` : 'Sin errores'}</span>
      </div>
      <p className="text-text-muted mt-1 leading-snug">Copia el informe (aparato, navegador y últimos errores) y mándaselo al creador del juego junto con lo que pasó.</p>
      <div className="mt-2 flex gap-2">
        <Button size="sm" variant="secondary" onClick={copy} data-testid="diag-copy">Copiar informe</Button>
        {log.length > 0 && <Button size="sm" variant="ghost" onClick={() => { clearDiag(); setMsg('') }}>Borrar</Button>}
      </div>
      {msg && <div className="mt-2 text-accent-green">{msg}</div>}
    </div>
  )
}
