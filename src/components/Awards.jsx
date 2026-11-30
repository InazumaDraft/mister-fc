// Premios individuales: Balón de Oro, Bota de Oro y Guante de Oro (dibujos, vitrina del jugador y podio de la temporada)
import { useGame } from '../store'
import { Crest, Flag, cx } from './ui'
import { playerAwards, AWARDS } from '../game/awards'
import { IMG } from './Palmares'

// Dibujos de respaldo (si no hay ilustración): oro con contorno oscuro, como los trofeos del palmarés
function GoldDefs({ id }) {
  return (
    <defs>
      <linearGradient id={`g-${id}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff3b0" /><stop offset="0.35" stopColor="#f2c94c" /><stop offset="0.7" stopColor="#c8961e" /><stop offset="1" stopColor="#8a5f0c" /></linearGradient>
      <linearGradient id={`b-${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3a3f46" /><stop offset="1" stopColor="#14171b" /></linearGradient>
    </defs>
  )
}
function BallArt() {
  return (
    <svg viewBox="0 0 100 120" className="h-full w-auto" aria-hidden="true">
      <GoldDefs id="bdo" />
      <path d="M30 100h40l6 14H24z" fill="url(#b-bdo)" stroke="#0b0d10" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M40 84h20l4 16H36z" fill="url(#g-bdo)" stroke="#3b2a06" strokeWidth="2.5" strokeLinejoin="round" />
      <circle cx="50" cy="46" r="38" fill="url(#g-bdo)" stroke="#3b2a06" strokeWidth="3" />
      <path d="M50 30l12 9-4.6 14H42.6L38 39z" fill="#b07d14" stroke="#3b2a06" strokeWidth="2" strokeLinejoin="round" />
      <path d="M50 30V12M62 39l17-6M57.4 53l10 14M42.6 53l-10 14M38 39l-17-6" stroke="#3b2a06" strokeWidth="2" />
      <ellipse cx="36" cy="26" rx="10" ry="6" fill="#fffbe0" opacity="0.55" transform="rotate(-30 36 26)" />
    </svg>
  )
}
function BootArt() {
  return (
    <svg viewBox="0 0 120 120" className="h-full w-auto" aria-hidden="true">
      <GoldDefs id="bota" />
      <path d="M22 100h76l6 14H16z" fill="url(#b-bota)" stroke="#0b0d10" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M30 22h26l4 34c10 6 26 10 38 14 7 2 10 9 8 16l-2 8H24c-4 0-6-3-5-7z" fill="url(#g-bota)" stroke="#3b2a06" strokeWidth="3" strokeLinejoin="round" />
      <path d="M33 34h22M34 44h24M36 54h22" stroke="#3b2a06" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M28 94l4 6M44 94l3 6M60 94l2 6M76 94l1 6M92 94v6" stroke="#3b2a06" strokeWidth="3" strokeLinecap="round" />
      <path d="M38 26c-4 14-4 34 0 52" stroke="#fffbe0" strokeWidth="4" strokeLinecap="round" opacity="0.5" />
    </svg>
  )
}
function GloveArt() {
  return (
    <svg viewBox="0 0 100 120" className="h-full w-auto" aria-hidden="true">
      <GoldDefs id="guante" />
      <path d="M28 100h44l6 14H22z" fill="url(#b-guante)" stroke="#0b0d10" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M32 98V62l-10-14c-3-4 2-9 6-6l8 8V22c0-5 8-5 8 0v24-30c0-5 8-5 8 0v30-27c0-5 8-5 8 0v28-20c0-5 8-5 8 0v40c0 12-6 22-14 27v8z" fill="url(#g-guante)" stroke="#3b2a06" strokeWidth="3" strokeLinejoin="round" />
      <path d="M32 84h36" stroke="#3b2a06" strokeWidth="3" />
      <path d="M40 24v22M48 18v26" stroke="#fffbe0" strokeWidth="3" strokeLinecap="round" opacity="0.5" />
    </svg>
  )
}
const ART = { bdo: BallArt, bota: BootArt, guante: GloveArt }
export function AwardArt({ k, className = 'h-16' }) {
  const src = IMG[`award_${k}`]
  if (src) return <img src={src} alt={AWARDS[k]?.name || ''} className={cx('object-contain drop-shadow-[0_4px_8px_rgba(0,0,0,0.4)]', className)} draggable={false} />
  const A = ART[k]
  return <span className={cx('inline-flex items-end justify-center drop-shadow-[0_4px_8px_rgba(0,0,0,0.4)]', className)}>{A ? <A /> : null}</span>
}

// Vitrina de premios en la ficha del jugador (reales + los de la partida, en verde)
export function PlayerAwards({ p }) {
  const list = playerAwards(p)
  if (!list.length) return null
  return (
    <div data-testid="premios" className="px-5 py-4 border-t border-border-default">
      <h4 className="font-heading text-xs font-semibold text-text-secondary mb-3">Premios individuales</h4>
      <div className="grid grid-cols-3 gap-2.5">
        {list.map((a) => (
          <div key={a.key} data-testid="premio" className="relative rounded-2xl border border-border-default bg-surface-700/40 px-2 pt-3 pb-2.5 flex flex-col items-center text-center">
            <span className="absolute top-1.5 right-1.5 rounded-full bg-accent text-on-accent font-heading text-[12px] font-extrabold px-1.5 leading-5 tabular-nums">×{a.n}</span>
            <AwardArt k={a.key} className="h-14" />
            <div className="mt-1.5 text-[12px] font-bold text-text-primary leading-tight">{a.name}</div>
            <div className="text-[10px] text-text-muted leading-tight mt-0.5">Último: {a.last}</div>
            {a.career.length > 0 && <div className="text-[10px] font-semibold text-accent-green leading-tight mt-0.5">{a.career.length} en la partida</div>}
          </div>
        ))}
      </div>
    </div>
  )
}

// Premios de una temporada (podio del Balón de Oro, Bota de Oro y Guante de Oro)
export function SeasonAwards({ aw }) {
  const { state, openPlayer } = useGame()
  if (!aw) return null
  const Row = ({ w, extra, k }) => w ? (
    <button type="button" onClick={() => openPlayer(w.pid)} className="w-full flex items-center gap-3 text-left rounded-2xl border border-border-default bg-surface-800 hover:border-border-strong p-3">
      <AwardArt k={k} className="h-14 w-12" />
      <span className="min-w-0 flex-1">
        <span className="block text-[11px] font-semibold uppercase tracking-wide text-accent-gold">{AWARDS[k].name}</span>
        <span className="flex items-center gap-1.5 min-w-0"><Flag code={w.flag} /><span className="font-heading text-[15px] font-bold text-text-primary truncate">{w.name}</span></span>
        <span className="flex items-center gap-1.5 text-[11px] text-text-muted min-w-0">{w.club ? <Crest id={w.club} className="w-4 h-4" /> : null}<span className="truncate">{state.clubs[w.club]?.name || 'Sin equipo'}{extra ? ` · ${extra}` : ''}</span></span>
      </span>
    </button>
  ) : null
  return (
    <div data-testid="premios-temporada" className="space-y-2.5">
      <Row k="bdo" w={aw.bdo[0]} extra={aw.bdo[1] ? `2.º ${aw.bdo[1].name}${aw.bdo[2] ? ` · 3.º ${aw.bdo[2].name}` : ''}` : ''} />
      <Row k="bota" w={aw.bota} extra={aw.bota ? `${aw.bota.goals} goles de liga (${String(aw.bota.pts).replace('.', ',')} puntos)` : ''} />
      <Row k="guante" w={aw.guante} extra={aw.guante ? `${aw.guante.cs} porterías a cero en ${aw.guante.apps} partidos` : ''} />
    </div>
  )
}
