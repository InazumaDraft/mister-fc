import { useGame } from '../store'
import { PageTitle, Crest, cx, Chip } from '../components/ui'
import { clubFixtures, compName, roundLabel } from '../game/career'
import { fixtureTag, scoreNote } from '../components/widgets'
import { MONTHS } from '../game/constants'
import { parseISO, fmtWeekday, capitalize, windowsForSeason } from '../game/utils'

export default function Calendar() {
  const { state, setModal, derived } = useGame()
  const fx = clubFixtures(state, state.clubId)
  const next = derived.next
  const groups = []
  for (const f of fx) {
    const d = parseISO(f.date)
    const key = `${d.getUTCFullYear()}-${d.getUTCMonth()}`
    let g = groups.find((x) => x.key === key)
    if (!g) { g = { key, label: `${capitalize(MONTHS[d.getUTCMonth()])} ${d.getUTCFullYear()}`, items: [] }; groups.push(g) }
    g.items.push(f)
  }
  // récord y goles: solo partidos oficiales (los amistosos de pretemporada no cuentan)
  const rec = fx.filter((f) => f.r && state.comps[f.comp]?.kind !== 'friendly').reduce((a, f) => {
    const home = f.h === state.clubId
    const gf = home ? f.r.hs : f.r.as, ga = home ? f.r.as : f.r.hs
    a[gf > ga ? 'w' : gf === ga ? 'd' : 'l']++
    a.gf += gf; a.ga += ga
    return a
  }, { w: 0, d: 0, l: 0, gf: 0, ga: 0 })

  return (
    <div className="max-w-5xl mx-auto px-4 pb-8">
      <PageTitle sub={`${fx.filter((f) => f.r).length} de ${fx.length} partidos programados disputados · ${rec.w}V ${rec.d}E ${rec.l}D · ${rec.gf}-${rec.ga} en goles`}>Calendario</PageTitle>
      <div className="flex flex-wrap gap-2 mb-5">
        {windowsForSeason(state.seasonYear).map((w) => (
          <Chip key={w.from} color={state.date >= w.from && state.date <= w.to ? 'green' : state.date > w.to ? 'gray' : 'blue'}>{w.label} {w.year}: {parseISO(w.from).getUTCDate()} {MONTHS[parseISO(w.from).getUTCMonth()].slice(0, 3)} – {parseISO(w.to).getUTCDate()} {MONTHS[parseISO(w.to).getUTCMonth()].slice(0, 3)}{state.date >= w.from && state.date <= w.to ? ' · abierto' : state.date > w.to ? ' · cerrado' : ''}</Chip>
        ))}
      </div>
      <div className="space-y-6">
        {groups.map((g) => (
          <section key={g.key}>
            <h3 className="font-heading text-sm font-semibold text-text-secondary mb-2">{g.label}</h3>
            <div className="rounded-3xl border border-border-default bg-surface-800 divide-y divide-border-default overflow-hidden">
              {g.items.map((f) => {
                const home = f.h === state.clubId
                const opp = home ? f.a : f.h
                const d = parseISO(f.date)
                let res = null, gf, ga
                if (f.r) { gf = home ? f.r.hs : f.r.as; ga = home ? f.r.as : f.r.hs; res = gf > ga ? 'V' : gf === ga ? (f.r.pens ? (f.r.pens[home ? 0 : 1] > f.r.pens[home ? 1 : 0] ? 'V' : 'D') : 'E') : 'D' }
                const cont = state.comps[f.comp]?.kind !== 'league'
                const isNext = next && next.id === f.id
                return (
                  <button key={f.id} type="button" onClick={() => f.r ? setModal({ type: 'report', fixtureId: f.id }) : setModal({ type: 'club', clubId: opp })}
                    className={cx('w-full flex items-center gap-3 sm:gap-4 px-4 py-3 text-left hover:bg-surface-700/40', isNext && 'bg-accent/[0.07] border-l-2 border-l-accent')}>
                    <div className="w-12 text-center shrink-0">
                      <div className="text-[10px] text-text-muted">{fmtWeekday(f.date)}</div>
                      <div className="font-heading text-xl font-bold text-text-primary leading-none">{d.getUTCDate()}</div>
                    </div>
                    <span className={cx('w-12 text-[10px] font-heading font-semibold truncate', cont ? 'text-accent-sky' : 'text-text-muted')}>{fixtureTag(state, f)}</span>
                    <span className={cx('w-6 h-6 rounded text-[10px] font-bold flex items-center justify-center shrink-0', f.neutral ? 'bg-surface-600 text-text-secondary' : home ? 'bg-accent/15 text-accent' : 'bg-surface-600 text-text-secondary')}>{f.neutral ? 'N' : home ? 'L' : 'V'}</span>
                    <Crest id={opp} className="w-8 h-8" />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium text-text-primary truncate">{state.clubs[opp].name}</div>
                      <div className="text-[11px] text-text-muted truncate">{compName(state, f.comp, true)} · {roundLabel(state, f)}</div>
                    </div>
                    {f.r ? (
                      <div className="flex items-center gap-2">
                        <span className="font-heading text-lg font-bold tabular-nums text-text-primary">{f.r.hs}-{f.r.as}</span>
                        {scoreNote(f) && <span className="text-[10px] text-text-muted hidden sm:inline">{scoreNote(f)}</span>}
                        <span className={cx('w-6 h-6 rounded text-[11px] font-bold flex items-center justify-center', res === 'V' ? 'bg-accent-green text-[#04230f]' : res === 'E' ? 'bg-surface-600 text-text-body' : 'bg-accent-red text-white')}>{res}</span>
                      </div>
                    ) : isNext ? <Chip color="blue">Próximo</Chip> : <span className="text-xs text-text-faint">—</span>}
                  </button>
                )
              })}
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
