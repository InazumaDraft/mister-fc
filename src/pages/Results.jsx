// Resultados: todos los partidos de un día en todas las competiciones del mundo: la tuya primero, debajo todas las demás
// categorías de tu país y luego el resto (continentales y demás países)
import { useMemo, useState } from 'react'
import { useGame } from '../store'
import { PageTitle, Card, CardLink, Flag, Chip, cx, Button, Segmented, Empty, ChevronLeft, ChevronRight, BallIcon, TrophyIcon, Picker } from '../components/ui'
import { ResultRow } from '../components/RoundResults'
import { CompLogo } from '../components/CompLogo'
import { clubFixtures, compName, roundLabel, userLeague, friendlyCircle, COUNTRIES, LEAGUES, LEAGUE_BY_ID } from '../game/career'
import { PRE_ID } from '../game/world/season'
import { ratingValue } from '../game/world/squads'
import { fixturesOnDate } from '../game/world/comps'
import { CONFEDERATIONS } from '../game/world/data'
import { fmtDateWeek, fmtDateLong } from '../game/utils'

const CONT_ORDER = ['UCL', 'UEL', 'UECL', 'LIB', 'SUD', 'CCC', 'AFC', 'CAF']
const INTL_ORDER = ['CWC', 'INTERCONT', 'USC', 'RECOPA']
const NT_ORDER = ['WC', 'EURO', 'CA', 'AFCON', 'ASIAN', 'GOLD', 'UNL', 'WCQ-IC', 'WCQ-UEFA', 'WCQ-CONMEBOL', 'WCQ-CAF', 'WCQ-AFC', 'WCQ-AFC4', 'WCQ-CONCACAF', 'WCQ-OFC', 'EUROQ', 'AFCONQ']
const LG_IDX = Object.fromEntries(LEAGUES.map((L, i) => [L.id, i]))
const TOP_OF = Object.fromEntries(LEAGUES.filter((L) => Number(L.tier) === 1).map((L) => [L.country, L.id]))

// país, confederación y orden de cada competición (continentales primero, luego las ligas por país y categoría)
function compMeta(state, id) {
  const c = state.comps[id]
  if (!c) return null
  const lid = c.kind === 'league' ? c.league : c.kind === 'po' ? c.league || c.of : null
  const L = lid ? LEAGUE_BY_ID[lid] : null
  // copas y supercopas: con su país, detrás de su primera división
  const cupLike = c.kind === 'cup' || c.kind === 'super'
  const country = L?.country || (cupLike ? c.country : null)
  const conf = c.kind === 'cont' || c.kind === 'intl' || c.kind === 'nt' ? c.conf : country ? COUNTRIES[country]?.conf : null
  const order = c.kind === 'cont' ? CONT_ORDER.indexOf(id) + 1 || 50
    : c.kind === 'intl' ? 10 + (INTL_ORDER.indexOf(id) + 1 || 9)
    : c.kind === 'nt' ? 30 + (NT_ORDER.indexOf(id) + 1 || 40)
    : cupLike ? 100 + (LG_IDX[TOP_OF[country]] ?? 900) * 2 + (c.kind === 'cup' ? (c.lc ? 0.5 : 0.4) : 0.6)
    : 100 + (LG_IDX[lid] ?? 900) * 2 + (c.kind === 'po' ? 1 : 0)
  return { country, conf, order, lid }
}

export default function Results() {
  const { state, setModal, navigate } = useGame()
  const me = state.clubs[state.clubId]
  const [scope, setScope] = useState('world')
  const [conf, setConf] = useState('')
  const [country, setCountry] = useState('')
  const [date, setDate] = useState(null)
  const [limit, setLimit] = useState(12)
  const [preLimit, setPreLimit] = useState(30) // amistosos de pretemporada: hay unos 2.000 cada sábado en todo el mundo
  const meta = useMemo(() => Object.fromEntries(Object.keys(state.comps).map((id) => [id, compMeta(state, id)])), [state])
  const mine = useMemo(() => new Set(clubFixtures(state, state.clubId).map((f) => f.comp)), [state])
  // amistosos de pretemporada (no son una competición): se filtran partido a partido. «Tus competiciones»: el tuyo y
  // los de los equipos de tu liga (o de tu grupo); «Tu país»: los de clubes de tu país; en el mundo, por país o
  // confederación de cualquiera de los dos clubes
  const circle = useMemo(() => friendlyCircle(state), [state])
  const passFriendly = useMemo(() => (f) => {
    if (scope === 'mine') return circle.has(f.h) || circle.has(f.a)
    const cs = [state.clubs[f.h]?.country, state.clubs[f.a]?.country]
    if (scope === 'country') return cs.includes(me.country)
    if (country) return cs.includes(country)
    if (conf) return cs.some((x) => COUNTRIES[x]?.conf === conf)
    return true
  }, [state, scope, circle, me, country, conf])
  const pass = useMemo(() => (id) => {
    if (id === PRE_ID) return true
    const m = meta[id]
    if (!m) return false
    if (scope === 'mine') return mine.has(id)
    if (scope === 'country') return mine.has(id) || m.country === me.country
    if (country) return m.country === country
    if (conf) return m.conf === conf
    return true
  }, [meta, mine, scope, conf, country, me])
  const dates = useMemo(() => [...new Set(state.fixtures.filter((f) => pass(f.comp) && (f.comp !== PRE_ID || passFriendly(f))).map((f) => f.date))].sort(), [state, pass, passFriendly])
  // por defecto, el último día con partidos jugados (o el próximo con partidos si aún no ha empezado nada)
  const def = useMemo(() => {
    for (let i = dates.length - 1; i >= 0; i--) if (dates[i] <= state.date && fixturesOnDate(state, dates[i]).some((f) => f.r && pass(f.comp) && (f.comp !== PRE_ID || passFriendly(f)))) return dates[i]
    return dates.find((d) => d >= state.date) || dates[dates.length - 1] || state.date
  }, [state, dates, pass])
  const d = date && dates.includes(date) ? date : def
  const k = dates.indexOf(d)
  const groups = useMemo(() => {
    const m = new Map()
    for (const f of fixturesOnDate(state, d)) {
      if (!pass(f.comp) || !state.clubs[f.h] || !state.clubs[f.a]) continue
      if (f.comp === PRE_ID && !passFriendly(f)) continue
      if (!m.has(f.comp)) m.set(f.comp, [])
      m.get(f.comp).push(f)
    }
    // amistosos: el tuyo primero y luego los de los clubes más fuertes
    const isMine = (f) => (f.h === state.clubId || f.a === state.clubId ? 1 : 0)
    const str = new Map()
    const strength = (f) => {
      if (!str.has(f.id)) str.set(f.id, Math.max(ratingValue(state, f.h), ratingValue(state, f.a)))
      return str.get(f.id)
    }
    const order = (id, fs) => (id === PRE_ID ? fs.sort((a, b) => isMine(b) - isMine(a) || strength(b) - strength(a) || a.id - b.id) : fs.sort((a, b) => (a.group ?? 0) - (b.group ?? 0) || a.id - b.id))
    return [...m.entries()]
      .map(([id, fs]) => ({ id, fs: order(id, fs), mine: mine.has(id), home: meta[id]?.country === me.country, order: meta[id]?.order ?? 999 }))
      .sort((a, b) => b.mine - a.mine || b.home - a.home || a.order - b.order)
  }, [state, d, pass, passFriendly, mine, meta, me])
  const nMatches = groups.reduce((a, g) => a + g.fs.length, 0)
  const nPlayed = groups.reduce((a, g) => a + g.fs.filter((f) => f.r).length, 0)
  const nGoals = groups.reduce((a, g) => a + g.fs.reduce((x, f) => x + (f.r ? f.r.hs + f.r.as : 0), 0), 0)
  const countries = useMemo(() => {
    const set = new Set(Object.values(meta).map((m) => m?.country).filter(Boolean))
    return [...set].filter((c) => COUNTRIES[c] && (!conf || COUNTRIES[c].conf === conf)).sort((a, b) => COUNTRIES[a].name.localeCompare(COUNTRIES[b].name, 'es'))
  }, [meta, conf])
  const go = (tab, id) => navigate('competiciones/' + tab, id !== userLeague(state) ? { c: id } : undefined)
  const pick = (v) => { setDate(v); setLimit(12); setPreLimit(30) }
  const sel = 'rounded-lg bg-surface-800 border border-border-strong text-xs text-text-body px-2.5 py-2 min-w-0 max-w-full'
  const MONTHS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
  const dayOptions = dates.map((x) => ({ value: x, label: fmtDateWeek(x) + (x === state.date ? ' · hoy' : ''), group: `${MONTHS[Number(x.slice(5, 7)) - 1]} ${x.slice(0, 4)}` }))
  const confOptions = [{ value: '', label: 'Todas las confederaciones' }, ...Object.entries(CONFEDERATIONS).map(([c, v]) => ({ value: c, label: v }))]
  const countryOptions = [{ value: '', label: 'Todos los países' }, ...countries.map((c) => ({ value: c, label: COUNTRIES[c].name, icon: <Flag code={COUNTRIES[c].flag} className="w-5 h-3.5" /> }))]
  return (
    <div className="max-w-7xl mx-auto px-4 pb-8">
      <PageTitle sub="Todas las competiciones del mundo, día a día">
        <span className="inline-flex items-center gap-3">
          <span className="w-10 h-10 rounded-2xl bg-accent/12 text-accent inline-flex items-center justify-center shrink-0"><BallIcon className="w-5 h-5" /></span>
          Resultados
        </span>
      </PageTitle>
      <div className="rounded-3xl border border-border-default bg-surface-800 p-3 flex flex-col gap-3 mb-4">
        <div className="flex items-center justify-between gap-3">
          <button type="button" disabled={k <= 0} onClick={() => pick(dates[k - 1])} className="w-10 h-10 rounded-xl border border-border-strong flex items-center justify-center text-text-secondary hover:bg-surface-700 disabled:opacity-30" aria-label="Día anterior"><ChevronLeft className="w-4 h-4" /></button>
          <div className="text-center min-w-0">
            <Picker value={d} onChange={pick} options={dayOptions} label="Día" title="Elegir día" search={false}
              className="justify-center max-w-[60vw] mx-auto" valueClassName="font-heading text-lg md:text-xl font-bold text-text-primary" />
            <div className="text-xs text-text-muted">{fmtDateLong(d)}{d > state.date ? ' · por jugar' : d === state.date && nPlayed < nMatches ? ' · hoy' : ''}</div>
          </div>
          <button type="button" disabled={k < 0 || k >= dates.length - 1} onClick={() => pick(dates[k + 1])} className="w-10 h-10 rounded-xl border border-border-strong flex items-center justify-center text-text-secondary hover:bg-surface-700 disabled:opacity-30" aria-label="Día siguiente"><ChevronRight className="w-4 h-4" /></button>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Segmented size="sm" value={scope} onChange={(v) => { setScope(v); setDate(null); setLimit(12); setPreLimit(30) }} options={[{ id: 'mine', label: 'Tus competiciones' }, { id: 'country', label: 'Tu país' }, { id: 'world', label: 'Todo el mundo' }]} />
          {scope === 'world' && <>
            <Picker label="Confederación" title="Confederación" value={conf} options={confOptions} onChange={(v) => { setConf(v); setCountry(''); setDate(null); setLimit(12); setPreLimit(30) }} className={sel} />
            <Picker label="País" title="País" value={country} options={countryOptions} onChange={(v) => { setCountry(v); setDate(null); setLimit(12); setPreLimit(30) }} className={sel} />
          </>}
          {date && date !== def && <Button size="sm" variant="secondary" onClick={() => pick(null)}>Última jornada</Button>}
          <span className="ml-auto text-[11px] text-text-muted">{nMatches} partidos · {groups.length} competiciones{nPlayed ? ` · ${nGoals} goles` : ''}</span>
        </div>
      </div>
      {groups.length === 0 ? <Empty>{scope === 'mine' ? 'Tus competiciones no tienen partidos este día.' : 'No hay partidos este día.'}</Empty> : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 items-start">
          {groups.slice(0, limit).map((g) => {
            const m = meta[g.id]
            const comp = state.comps[g.id]
            const subs = []
            const friendly = comp.kind === 'friendly'
            const shown = friendly ? g.fs.slice(0, preLimit) : g.fs
            for (const f of shown) {
              const label = roundLabel(state, f)
              if (!subs.length || subs[subs.length - 1].label !== label) subs.push({ label, fs: [] })
              subs[subs.length - 1].fs.push(f)
            }
            return (
              <Card key={g.id} flush
                title={<span className="flex items-center gap-2 min-w-0">
                  {friendly ? <TrophyIcon className="w-4 h-4 text-accent shrink-0" /> : <CompLogo comp={comp} className="w-7 h-7" />}
                  {m?.country && !friendly && <Flag code={COUNTRIES[m.country]?.flag} className="w-4 h-3 shrink-0 opacity-90" />}
                  <span className="font-heading text-[15px] font-semibold text-text-primary truncate">{compName(state, g.id)}</span>
                  {g.mine && !friendly && <Chip color="green">Tu competición</Chip>}
                </span>}
                action={friendly ? <span className="text-[11px] text-text-muted shrink-0" data-testid="amistosos-total">{g.fs.length.toLocaleString('es-ES')} partidos</span> : <span className="flex items-center gap-3 shrink-0">
                  {comp.kind !== 'po' && <CardLink onClick={() => go('clasificacion', g.id)}>{comp.kind === 'league' ? 'Clasificación' : comp.kind === 'cup' || comp.kind === 'super' ? 'Cuadro' : 'Fases'}</CardLink>}
                  <CardLink onClick={() => go('resultados', g.id)}>Jornadas</CardLink>
                </span>}>
                {subs.map((s, i) => (
                  <div key={i}>
                    <div className={cx('px-4 pt-2 pb-1 text-[10px] font-semibold uppercase tracking-wide text-text-faint', i > 0 && 'border-t border-border-default')}>{s.label}</div>
                    <div className="divide-y divide-border-default">{s.fs.map((f) => <ResultRow key={f.id} f={f} onOpen={(x) => setModal({ type: 'report', fixtureId: x.id })} />)}</div>
                  </div>
                ))}
                {friendly && g.fs.length > shown.length && (
                  <div className="p-3 text-center border-t border-border-default"><Button size="sm" variant="secondary" onClick={() => setPreLimit(preLimit + 60)} data-testid="mas-amistosos">Ver más amistosos ({(g.fs.length - shown.length).toLocaleString('es-ES')})</Button></div>
                )}
              </Card>
            )
          })}
          {groups.length > limit && <div className="text-center xl:col-span-2"><Button variant="secondary" onClick={() => setLimit(limit + 12)}>Ver más competiciones ({groups.length - limit})</Button></div>}
        </div>
      )}
    </div>
  )
}
