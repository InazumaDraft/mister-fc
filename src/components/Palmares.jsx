// Palmarés de los clubes, en una vitrina: trofeos dibujados con el número de títulos.
// Datos reales (FotMob + Copa Intertoto de Wikipedia, scripts/build_honours.py) más los títulos ganados en la partida.
// Los trofeos con ilustración (assets/trophies/*.webp) están dibujados a partir de fotos del trofeo real (forma, asas,
// base y colores); el resto, dibujos SVG del mismo estilo (contorno oscuro, metal con brillo) con la cinta del país.
import { useId, useMemo, useState } from 'react'
import HON from '../data/world/honours.json'
import { useGame } from '../store'
import { Crest, cx } from './ui'
import { COUNTRIES, LEAGUE_BY_ID } from '../game/career'
import { cupNameOf, superNameOf, LEAGUE_CUP } from '../game/world/cups'
import { NT_BY_ID } from '../game/world/nations'
import ucl from '../assets/trophies/ucl.webp'
import uel from '../assets/trophies/uel.webp'
import uecl from '../assets/trophies/uecl.webp'
import usc from '../assets/trophies/usc.webp'
import cwc from '../assets/trophies/cwc.webp'
import intercont from '../assets/trophies/intercont.webp'
import lib from '../assets/trophies/lib.webp'
import pl from '../assets/trophies/pl.webp'
import schale from '../assets/trophies/schale.webp'
import recopaEu from '../assets/trophies/recopa_eu.webp'
import intertoto from '../assets/trophies/intertoto.webp'
import laliga from '../assets/trophies/laliga.webp'
import laliga2 from '../assets/trophies/laliga2.webp'
import copaRey from '../assets/trophies/copa_rey.webp'
import supercopaEs from '../assets/trophies/supercopa_es.webp'
import tWc from '../assets/trophies/wc.webp'
import tEuro from '../assets/trophies/euro.webp'
import tCopaAmerica from '../assets/trophies/copa_america.webp'
import tAfcon from '../assets/trophies/afcon.webp'
import tAsian from '../assets/trophies/asian.webp'
import tGold from '../assets/trophies/gold.webp'
import tUnl from '../assets/trophies/unl.webp'
import aBdo from '../assets/trophies/award_bdo.webp'
import aBota from '../assets/trophies/award_bota.webp'
import aGuante from '../assets/trophies/award_guante.webp'

export const IMG = {
  ucl, uel, uecl, usc, cwc, intercont, lib, pl, schale, recopa_eu: recopaEu, intertoto,
  laliga, laliga2, copa_rey: copaRey, supercopa_es: supercopaEs,
  // selecciones y premios individuales
  wc: tWc, euro: tEuro, copa_america: tCopaAmerica, afcon: tAfcon, asian: tAsian, gold: tGold, unl: tUnl,
  award_bdo: aBdo, award_bota: aBota, award_guante: aGuante,
}

// ───────────── títulos de la partida ─────────────
const CONT_TROPHY = {
  UCL: [42, 'ucl', 'Champions League', 3], UEL: [73, 'uel', 'Europa League', 4], UECL: [10216, 'uecl', 'Conference League', 5],
  LIB: [45, 'lib', 'Copa Libertadores', 3], SUD: [299, 'sud', 'Copa Sudamericana', 4], CCC: [297, 'ccc', 'Concachampions', 3],
  AFC: [525, 'afc', 'Champions League de Asia', 3], CAF: [526, 'caf', 'Champions League de África', 3],
}
const LEAGUE_NAME = { ESP1: 'LaLiga', ESP2: 'Segunda División' }
// competiciones mundiales de clubes de la partida (mismo nombre que en el palmarés real para sumarse a él)
const INTL_TROPHY = { USC: ['usc', 'Supercopa de Europa', 6], RECOPA: ['recopa_sud', 'Recopa Sudamericana', 6], INTERCONT: ['intercont', 'Copa Intercontinental', 2], CWC: ['cwc', 'Mundial de Clubes', 1] }
const SUPER_ART = { ESP: 'supercopa_es', ENG: 'escudo' }

// Títulos ganados en esta partida: ligas (también los dos torneos cortos donde cuentan por separado y los campeones de
// grupo en las categorías por grupos) y competiciones continentales. Los play-offs de ascenso no son títulos.
export function careerTitles(st, clubId) {
  const out = []
  if (!st?.honours) return out
  for (const [cid, list] of Object.entries(st.honours)) {
    if (/^(PO|EPO|PL)-/.test(cid)) continue
    // copas y supercopas nacionales, y competiciones mundiales de clubes
    const cup = /^CUP-(.+)$/.exec(cid), sup = /^SUP-(.+)$/.exec(cid), I = INTL_TROPHY[cid], lc = /^LCUP-(.+)$/.exec(cid)
    if (cup || sup || I || lc) {
      for (const h of list) {
        if (h.champion !== clubId) continue
        // copa de la liga (Carabao Cup): se suma a la «Copa de la Liga (EFL Cup)» del palmarés real (FotMob 133)
        if (lc) out.push({ fid: LEAGUE_CUP[lc[1]]?.fid || 0, art: 'copa_liga', name: 'Copa de la Liga (EFL Cup)', cat: 'nac', order: 13, season: h.season, key: 'c' + cid })
        else if (I) out.push({ fid: 0, art: I[0], name: I[1], cat: 'int', order: I[2], season: h.season, key: 'c' + cid })
        else if (cup) out.push({ fid: 0, art: cup[1] === 'ESP' ? 'copa_rey' : 'copa', name: cupNameOf(cup[1]), cat: 'nac', order: 11, season: h.season, key: 'c' + cid })
        else out.push({ fid: 0, art: SUPER_ART[sup[1]] || 'supercopa', name: superNameOf(sup[1]), cat: 'nac', order: 12, season: h.season, key: 'c' + cid })
      }
      continue
    }
    const L = LEAGUE_BY_ID[cid]
    const C = CONT_TROPHY[cid]
    if (!L && !C) continue
    for (const h of list) {
      const labels = []
      if (C) { if (h.champion === clubId) labels.push(h.season) } else {
        const ch = h.champions || []
        const split = (L.phases?.length || 0) > 1 && !L.final
        if (h.champion == null) { if (ch.includes(clubId)) labels.push(h.season) } else if (split) {
          ch.forEach((x, i) => { if (x === clubId) labels.push(`${h.season} ${i === 0 ? 'A' : 'C'}`) })
        } else if (h.champion === clubId) labels.push(h.season)
      }
      for (const season of labels) {
        if (C) out.push({ fid: C[0], art: C[1], name: C[2], cat: 'int', order: C[3], season, key: 'c' + cid })
        else {
          const tier = Number(L.tier) || 1
          const art = cid === 'ESP1' ? 'laliga' : cid === 'ESP2' ? 'laliga2' : cid === 'ENG1' ? 'pl' : cid === 'GER1' ? 'schale' : tier === 1 ? 'liga' : tier === 2 ? 'liga2' : 'liga3'
          out.push({ fid: HON.L[cid] || 0, art, name: LEAGUE_NAME[cid] || L.short || L.name, cat: 'nac', order: tier === 1 ? 10 : tier === 2 ? 14 : 15, season, key: 'c' + cid })
        }
      }
    }
  }
  return out
}

// Palmarés completo de un club: reales + partida, ordenados por prestigio y número de títulos
export function clubHonours(st, clubId) {
  const items = (HON.C[clubId] || []).map(([ti, s]) => {
    const [art, name, cat, order, fid] = HON.T[ti]
    return { key: 't' + ti, art, name, cat, order, fid, seasons: s ? s.split(',').map((l) => ({ l })) : [], career: 0 }
  })
  for (const t of careerTitles(st, clubId)) {
    let it = (t.fid && items.find((x) => x.fid === t.fid)) || items.find((x) => x.key === t.key || (x.cat === t.cat && x.name === t.name))
    if (!it) { it = { key: t.key, art: t.art, name: t.name, cat: t.cat, order: t.order, fid: t.fid, seasons: [], career: 0 }; items.push(it) }
    it.seasons.unshift({ l: t.season, career: true })
    it.career++
  }
  for (const it of items) it.count = it.seasons.length
  items.sort((a, b) => a.order - b.order || b.count - a.count)
  const sum = (cat) => items.filter((i) => i.cat === cat).reduce((a, i) => a + i.count, 0)
  const int = items.filter((i) => i.cat === 'int'), nac = items.filter((i) => i.cat === 'nac'), reg = items.filter((i) => i.cat === 'reg')
  return { items, int, nac, reg, nInt: sum('int'), nNac: sum('nac'), nReg: sum('reg'), total: sum('int') + sum('nac'), career: items.reduce((a, i) => a + i.career, 0) }
}

// ───────────── selecciones ─────────────
const NT_TROPHY = {
  wc: ['wc', 'Mundial', 1], euro: ['euro', 'Eurocopa', 2], ca: ['copa_america', 'Copa América', 2], afcon: ['afcon', 'Copa Africana de Naciones', 2],
  asian: ['asian', 'Copa Asiática', 2], gold: ['gold', 'Copa Oro', 2], unl: ['unl', 'Liga de Naciones de la UEFA', 3], cnl: ['cnl', 'Liga de Naciones de la CONCACAF', 3],
  conf: ['confed', 'Copa Confederaciones', 3],
}
const NT_FAMILY = { WC: 'wc', EURO: 'euro', CA: 'ca', AFCON: 'afcon', ASIAN: 'asian', GOLD: 'gold', UNL: 'unl' }
export function nationHonours(st, id) {
  const n = NT_BY_ID[id]
  const items = []
  for (const [k, years] of Object.entries(n?.hon || {})) {
    const [art, name, order] = NT_TROPHY[k]
    items.push({ key: k, art, name, cat: 'int', order, seasons: years.slice().reverse().map((y) => ({ l: String(y) })), career: 0 })
  }
  for (const [cid, list] of Object.entries(st?.honours || {})) {
    const k = NT_FAMILY[cid]
    if (!k) continue
    for (const h of list) {
      if (h.champion !== id) continue
      let it = items.find((x) => x.key === k)
      if (!it) { const [art, name, order] = NT_TROPHY[k]; it = { key: k, art, name, cat: 'int', order, seasons: [], career: 0 }; items.push(it) }
      it.seasons.unshift({ l: String(Number(String(h.season).slice(0, 4)) + 1), career: true })
      it.career++
    }
  }
  for (const it of items) it.count = it.seasons.length
  items.sort((a, b) => a.order - b.order || b.count - a.count)
  const total = items.reduce((a, i) => a + i.count, 0)
  return { items, int: items, nac: [], reg: [], nInt: total, nNac: 0, nReg: 0, total, career: items.reduce((a, i) => a + i.career, 0) }
}

// ───────────── dibujos SVG ─────────────
// cintas con los colores de la bandera
const FLAG = {
  ESP: ['#c60b1e', '#ffc400', '#c60b1e'], ENG: ['#ffffff', '#ce1124', '#ffffff'], SCO: ['#005eb8', '#ffffff', '#005eb8'], WAL: ['#ffffff', '#00b140', '#c8102e'],
  NIR: ['#ffffff', '#d6001c', '#ffffff'], IRL: ['#169b62', '#ffffff', '#ff883e'], GER: ['#000000', '#dd0000', '#ffce00'], ITA: ['#009246', '#ffffff', '#ce2b37'],
  FRA: ['#0055a4', '#ffffff', '#ef4135'], POR: ['#006600', '#ff0000'], NED: ['#ae1c28', '#ffffff', '#21468b'], BEL: ['#000000', '#fdda24', '#ef3340'],
  AUT: ['#ed2939', '#ffffff', '#ed2939'], SUI: ['#d52b1e', '#ffffff', '#d52b1e'], TUR: ['#e30a17', '#ffffff', '#e30a17'], GRE: ['#0d5eaf', '#ffffff', '#0d5eaf'],
  DEN: ['#c8102e', '#ffffff', '#c8102e'], NOR: ['#ba0c2f', '#ffffff', '#00205b'], SWE: ['#006aa7', '#fecc00', '#006aa7'], FIN: ['#ffffff', '#003580', '#ffffff'],
  ISL: ['#02529c', '#ffffff', '#dc1e35'], POL: ['#ffffff', '#dc143c'], CZE: ['#ffffff', '#d7141a', '#11457e'], SVK: ['#ffffff', '#0b4ea2', '#ee1c25'],
  HUN: ['#ce2939', '#ffffff', '#477050'], ROU: ['#002b7f', '#fcd116', '#ce1126'], BUL: ['#ffffff', '#00966e', '#d62612'], SRB: ['#c6363c', '#0c4076', '#ffffff'],
  CRO: ['#ff0000', '#ffffff', '#171796'], SVN: ['#ffffff', '#0000ff', '#ff0000'], BIH: ['#002395', '#fecb00'], MNE: ['#c40308', '#d4af37'], MKD: ['#d20000', '#ffe600'],
  ALB: ['#e41e20', '#000000'], KOS: ['#244aa5', '#d0a650'], UKR: ['#0057b7', '#ffd700'], BLR: ['#c8313e', '#4aa657'], RUS: ['#ffffff', '#0039a6', '#d52b1e'],
  MDA: ['#0046ae', '#ffd200', '#cc092f'], GEO: ['#ffffff', '#ff0000', '#ffffff'], ARM: ['#d90012', '#0033a0', '#f2a800'], AZE: ['#0092bc', '#e4002b', '#00af66'],
  KAZ: ['#00afca', '#fec50c'], EST: ['#0072ce', '#000000', '#ffffff'], LVA: ['#9e3039', '#ffffff', '#9e3039'], LTU: ['#fdb913', '#006a44', '#c1272d'],
  CYP: ['#ffffff', '#d57800'], ISR: ['#ffffff', '#0038b8', '#ffffff'], LUX: ['#ed2939', '#ffffff', '#00a1de'], MLT: ['#ffffff', '#cf142b'],
  AND: ['#10069f', '#fedf00', '#d50032'], GIB: ['#ffffff', '#da000c'], FRO: ['#ffffff', '#0065bd', '#ed2939'], LIE: ['#002b7f', '#ce1126'], SMR: ['#ffffff', '#5eb6e4'],
  BRA: ['#009c3b', '#ffdf00', '#002776'], ARG: ['#74acdf', '#ffffff', '#74acdf'], URU: ['#ffffff', '#0038a8', '#ffffff'], CHI: ['#ffffff', '#d52b1e', '#0039a6'],
  COL: ['#fcd116', '#003893', '#ce1126'], PER: ['#d91023', '#ffffff', '#d91023'], ECU: ['#ffd100', '#034ea2', '#ef3340'], PAR: ['#d52b1e', '#ffffff', '#0038a8'],
  BOL: ['#d52b1e', '#f9e300', '#007934'], VEN: ['#ffcc00', '#00247d', '#cf142b'], MEX: ['#006847', '#ffffff', '#ce1126'], USA: ['#b22234', '#ffffff', '#3c3b6e'],
  CAN: ['#ff0000', '#ffffff', '#ff0000'], CRC: ['#002b7f', '#ffffff', '#ce1126'], HON: ['#0073cf', '#ffffff', '#0073cf'], GUA: ['#4997d0', '#ffffff', '#4997d0'],
  SLV: ['#0047ab', '#ffffff', '#0047ab'], PAN: ['#da121a', '#ffffff', '#072357'], JPN: ['#ffffff', '#bc002d', '#ffffff'], KOR: ['#ffffff', '#cd2e3a', '#0047a0'],
  CHN: ['#de2910', '#ffde00'], KSA: ['#006c35', '#ffffff'], QAT: ['#8a1538', '#ffffff'], UAE: ['#00732f', '#ffffff', '#000000'], IRN: ['#239f40', '#ffffff', '#da0000'],
  IRQ: ['#ce1126', '#ffffff', '#000000'], AUS: ['#00008b', '#ffffff', '#ff0000'], NZL: ['#00247d', '#ffffff', '#cc142b'], IND: ['#ff9933', '#ffffff', '#138808'],
  THA: ['#a51931', '#f4f5f8', '#2d2a4a'], VIE: ['#da251d', '#ffff00'], IDN: ['#ff0000', '#ffffff'], MAS: ['#cc0001', '#ffffff', '#010066'], UZB: ['#0099b5', '#ffffff', '#1eb53a'],
  EGY: ['#ce1126', '#ffffff', '#000000'], MAR: ['#c1272d', '#006233'], ALG: ['#006633', '#ffffff', '#d21034'], TUN: ['#e70013', '#ffffff'], RSA: ['#007a4d', '#ffb612', '#de3831'],
  NGA: ['#008751', '#ffffff', '#008751'], GHA: ['#ce1126', '#fcd116', '#006b3f'], CIV: ['#f77f00', '#ffffff', '#009e60'], SEN: ['#00853f', '#fdef42', '#e31b23'],
  CMR: ['#007a5e', '#ce1126', '#fcd116'], TAN: ['#1eb53a', '#fcd116', '#00a3dd'], KEN: ['#000000', '#bb0000', '#006600'], UGA: ['#000000', '#fcdc04', '#d90000'],
}
const RIB_DEFAULT = ['#b8892e', '#f6e2a0', '#b8892e']
const BAND = { UEFA: '#1d4fa3', CONMEBOL: '#c9a227', CONCACAF: '#16191c', AFC: '#0b5cad', CAF: '#138a3e', OFC: '#0f8a8a' }
const OL = '#17201b'
const S = { stroke: OL, strokeWidth: 2.4, strokeLinejoin: 'round' }

function star(cx, cy, r1, r2, n = 5) {
  const pts = []
  for (let i = 0; i < n * 2; i++) {
    const r = i % 2 ? r2 : r1, a = (-90 + i * 180 / n) * Math.PI / 180
    pts.push(`${(cx + r * Math.cos(a)).toFixed(2)},${(cy + r * Math.sin(a)).toFixed(2)}`)
  }
  return `M${pts.join('L')}Z`
}

function Defs({ u, ribbon }) {
  const rs = ribbon || RIB_DEFAULT
  const n = rs.length
  return (
    <defs>
      <linearGradient id={u + 's'} x1="0" x2="1"><stop offset="0" stopColor="#66727b" /><stop offset=".18" stopColor="#c9d3d9" /><stop offset=".4" stopColor="#ffffff" /><stop offset=".6" stopColor="#bcc6cc" /><stop offset=".84" stopColor="#87939b" /><stop offset="1" stopColor="#5d6871" /></linearGradient>
      <linearGradient id={u + 'g'} x1="0" x2="1"><stop offset="0" stopColor="#7c4f0f" /><stop offset=".2" stopColor="#dca83c" /><stop offset=".42" stopColor="#fff0b3" /><stop offset=".62" stopColor="#e3a935" /><stop offset=".85" stopColor="#a56d17" /><stop offset="1" stopColor="#704509" /></linearGradient>
      <linearGradient id={u + 'b'} x1="0" x2="1"><stop offset="0" stopColor="#5e3416" /><stop offset=".22" stopColor="#c07a45" /><stop offset=".42" stopColor="#f6cba4" /><stop offset=".64" stopColor="#b8703d" /><stop offset="1" stopColor="#552d12" /></linearGradient>
      <linearGradient id={u + 'd'} x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#4c555c" /><stop offset=".5" stopColor="#30373c" /><stop offset="1" stopColor="#1c2125" /></linearGradient>
      <linearGradient id={u + 'r'} x1="0" x2="1">{rs.flatMap((c, i) => [<stop key={i + 'a'} offset={i / n} stopColor={c} />, <stop key={i + 'b'} offset={(i + 1) / n} stopColor={c} />])}</linearGradient>
      <clipPath id={u + 'c'}><circle cx="50" cy="20" r="12.5" /></clipPath>
    </defs>
  )
}
const Shine = ({ d }) => <path d={d} fill="none" stroke="#fff" strokeOpacity=".75" strokeWidth="2.6" strokeLinecap="round" />
function Plinth({ u, y = 112, w = 38 }) {
  const x = 50 - w / 2
  return (
    <g>
      <rect x={x + 3} y={y} width={w - 6} height={6} rx={2} fill={`url(#${u}s)`} {...S} />
      <path d={`M${x} ${y + 6} H${x + w} L${x + w + 4} 146 H${x - 4} Z`} fill={`url(#${u}d)`} {...S} />
      <path d={`M${x - 1.2} ${y + 20} H${x + w + 1.2} L${x + w + 1.8} ${y + 25} H${x - 1.8} Z`} fill={`url(#${u}g)`} stroke={OL} strokeWidth="1.3" strokeLinejoin="round" />
    </g>
  )
}
function Handle({ d, metal = '#d3dbe0', w = 5 }) {
  return (
    <g fill="none" strokeLinecap="round">
      <path d={d} stroke={OL} strokeWidth={w + 3.4} />
      <path d={d} stroke={metal} strokeWidth={w} />
      <path d={d} stroke="#fff" strokeOpacity=".5" strokeWidth={w * 0.32} transform="translate(-.6,-.6)" />
    </g>
  )
}
function Ribbon({ u, x, y, len = 34, dir = 1 }) {
  const w = 8, dx = dir * 6
  return <path d={`M${x - w / 2} ${y} L${x + w / 2} ${y} L${x + w / 2 + dx} ${y + len} L${x + dx} ${y + len - 5} L${x - w / 2 + dx} ${y + len} Z`} fill={`url(#${u}r)`} stroke={OL} strokeWidth="1.8" strokeLinejoin="round" />
}
function Bow({ u, x, y }) {
  return (
    <g>
      <path d={`M${x} ${y} l-8.5 -5.5 v11 Z M${x} ${y} l8.5 -5.5 v11 Z`} fill={`url(#${u}r)`} stroke={OL} strokeWidth="1.6" strokeLinejoin="round" />
      <circle cx={x} cy={y} r="2.8" fill={`url(#${u}r)`} stroke={OL} strokeWidth="1.4" />
    </g>
  )
}

// copa clásica de dos asas (FA Cup, Copa del Rey con corona, copas de la liga en oro, continentales con banda de color)
function Copa({ u, metal = 's', lid = true, crown = false, band = null, ribbon = true }) {
  const M = `url(#${u}${metal})`, hm = metal === 'g' ? '#e9b84d' : '#d3dbe0'
  return (
    <g>
      {ribbon && <><Ribbon u={u} x={37} y={68} len={36} dir={-1} /><Ribbon u={u} x={63} y={68} len={36} dir={1} /></>}
      <Plinth u={u} y={113} w={38} />
      <path d="M35 113 Q35 99 50 97 Q65 99 65 113 Z" fill={M} {...S} />
      <path d="M44 77 H56 L54 97 H46 Z" fill={M} {...S} />
      <ellipse cx="50" cy="87" rx="7.5" ry="3.4" fill={M} {...S} />
      <Handle d="M32 40 C12 37 11 66 39 69" metal={hm} />
      <Handle d="M68 40 C88 37 89 66 61 69" metal={hm} />
      <path d="M30 34 H70 Q70 65 57 77 H43 Q30 65 30 34 Z" fill={M} {...S} />
      {band && <path d="M30.5 44 H69.5 L68.9 51 H31.1 Z" fill={band} stroke={OL} strokeWidth="1.4" />}
      <rect x="27" y="28" width="46" height="7" rx="3.5" fill={M} {...S} />
      {lid && <path d={crown ? 'M37 28.5 Q37 20.5 50 20.5 Q63 20.5 63 28.5 Z' : 'M36 28.5 Q36 16 50 16 Q64 16 64 28.5 Z'} fill={M} {...S} />}
      {lid && !crown && <circle cx="50" cy="11" r="4.6" fill={M} {...S} />}
      {crown && (
        <g>
          <path d="M39 19 L36.5 7.5 L44 12 L50 4.5 L56 12 L63.5 7.5 L61 19 Z" fill={`url(#${u}g)`} {...S} />
          {[[36.5, 7], [50, 4], [63.5, 7]].map(([x, y]) => <circle key={x} cx={x} cy={y} r="2.3" fill={`url(#${u}g)`} stroke={OL} strokeWidth="1.4" />)}
          <rect x="38" y="16.5" width="24" height="5" rx="1.5" fill={`url(#${u}g)`} {...S} />
          <circle cx="50" cy="19" r="1.5" fill="#c8102e" />
        </g>
      )}
      <Shine d="M38 39 Q38 60 46 71" />
      {ribbon && <><Bow u={u} x={37} y={69} /><Bow u={u} x={63} y={69} /></>}
    </g>
  )
}
// trofeo de liga (alto, con tapa, banda dorada y lazo con los colores del país)
function Liga({ u }) {
  const M = `url(#${u}s)`
  return (
    <g>
      <Ribbon u={u} x={46} y={97} len={30} dir={-1} />
      <Ribbon u={u} x={54} y={97} len={30} dir={1} />
      <Plinth u={u} y={109} w={34} />
      <path d="M45 91 H55 L57.5 109 H42.5 Z" fill={M} {...S} />
      <Handle d="M35.5 43 C23 45 23 65 42 74" w={4} />
      <Handle d="M64.5 43 C77 45 77 65 58 74" w={4} />
      <path d="M34 36 H66 Q67 63 57 81 Q54.5 86 55 91 H45 Q45.5 86 43 81 Q33 63 34 36 Z" fill={M} {...S} />
      <path d="M34.3 42 H65.7 L65.5 48 H34.5 Z" fill={`url(#${u}g)`} stroke={OL} strokeWidth="1.4" />
      <rect x="31" y="31" width="38" height="6" rx="3" fill={M} {...S} />
      <path d="M37 31 Q37 20 50 20 Q63 20 63 31 Z" fill={M} {...S} />
      <rect x="47" y="14" width="6" height="7" fill={`url(#${u}g)`} {...S} />
      <circle cx="50" cy="10" r="5.6" fill={`url(#${u}g)`} {...S} />
      <Shine d="M40.5 53 Q41 68 47 80" />
      <Bow u={u} x={50} y={98} />
    </g>
  )
}
// copa sin asas con medalla (ligas de segunda en plata, de tercera para abajo en bronce)
function Goblet({ u, metal = 's' }) {
  const M = `url(#${u}${metal})`
  return (
    <g>
      <Ribbon u={u} x={46} y={86} len={28} dir={-1} />
      <Ribbon u={u} x={54} y={86} len={28} dir={1} />
      <Plinth u={u} y={110} w={34} />
      <path d="M37 110 Q37 98 50 96 Q63 98 63 110 Z" fill={M} {...S} />
      <path d="M45 72 H55 L53 97 H47 Z" fill={M} {...S} />
      <ellipse cx="50" cy="84" rx="7" ry="3.2" fill={M} {...S} />
      <path d="M31 30 H69 Q69 60 56 72 H44 Q31 60 31 30 Z" fill={M} {...S} />
      <rect x="28" y="24" width="44" height="7" rx="3.5" fill={M} {...S} />
      <circle cx="50" cy="47" r="8.5" fill={`url(#${u}g)`} {...S} />
      <path d={star(50, 47, 5.4, 2.3)} fill="#fff6cf" stroke={OL} strokeWidth="1" />
      <Shine d="M37 35 Q37 54 44 66" />
      <Bow u={u} x={50} y={86} />
    </g>
  )
}
// supercopa: jarrón esbelto con una estrella dorada arriba
function SuperCopa({ u, metal = 's' }) {
  const M = `url(#${u}${metal})`
  return (
    <g>
      <Plinth u={u} y={108} w={34} />
      <path d="M40 108 Q40 96 50 94 Q60 96 60 108 Z" fill={M} {...S} />
      <path d="M37 31 H63 Q66 46 59 58 Q53 70 55.5 94 H44.5 Q47 70 41 58 Q34 46 37 31 Z" fill={M} {...S} />
      <path d="M37.4 36 H62.6 L63.3 41 H36.7 Z" fill={`url(#${u}${metal === 'g' ? 's' : 'g'})`} stroke={OL} strokeWidth="1.4" />
      <rect x="34" y="26" width="32" height="6" rx="3" fill={M} {...S} />
      <rect x="47" y="20" width="6" height="7" fill={M} {...S} />
      <path d={star(50, 12, 11, 4.7)} fill={`url(#${u}g)`} {...S} />
      <Shine d="M41.5 45 Q44 56 46.5 64" />
    </g>
  )
}
// escudo (Community Shield, Charity Shield)
function Escudo({ u }) {
  return (
    <g>
      <path d="M42 118 H58 L62 146 H38 Z" fill={`url(#${u}d)`} {...S} />
      <path d="M50 8 C61 13 72 15 84 14 V60 C84 92 68 111 50 121 C32 111 16 92 16 60 V14 C28 15 39 13 50 8 Z" fill={`url(#${u}s)`} {...S} />
      <path d="M50 17 C59 21 68 23 77 22 V60 C77 86 64 102 50 111 C36 102 23 86 23 60 V22 C32 23 41 21 50 17 Z" fill="none" stroke={`url(#${u}g)`} strokeWidth="3.4" />
      <circle cx="50" cy="60" r="15" fill={`url(#${u}g)`} {...S} />
      <path d={star(50, 60, 8.6, 3.6)} fill="#fff6cf" stroke={OL} strokeWidth="1.2" />
      <Shine d="M27 27 Q27 70 40 95" />
    </g>
  )
}
// trofeo continental con un balón arriba (Sudamericana, Concachampions…)
function Bola({ u, band }) {
  const M = `url(#${u}s)`
  const pent = (x, y, s, rot) => Array.from({ length: 5 }, (_, i) => { const a = (rot + i * 72) * Math.PI / 180; return `${(x + s * Math.cos(a)).toFixed(2)},${(y + s * Math.sin(a)).toFixed(2)}` }).join(' ')
  return (
    <g>
      <Plinth u={u} y={110} w={34} />
      <path d="M40 110 Q40 98 50 96 Q60 98 60 110 Z" fill={M} {...S} />
      <path d="M37 40 H63 Q61 72 55.5 96 H44.5 Q39 72 37 40 Z" fill={M} {...S} />
      <path d="M37.4 50 H62.6 L62.1 57 H37.9 Z" fill={band} stroke={OL} strokeWidth="1.4" />
      <path d="M31 24 Q34 42 50 44 Q66 42 69 24 L64 26 Q60 37 50 38 Q40 37 36 26 Z" fill={M} {...S} />
      <circle cx="50" cy="20" r="12.5" fill="#f7f8f6" />
      <g clipPath={`url(#${u}c)`} fill="#1d2420">
        <polygon points={pent(50, 20, 4.6, -90)} />
        {[0, 1, 2, 3, 4].map((i) => { const a = (-90 + i * 72) * Math.PI / 180; return <polygon key={i} points={pent(50 + Math.cos(a) * 11, 20 + Math.sin(a) * 11, 3.6, -54 + i * 72)} /> })}
      </g>
      <circle cx="50" cy="20" r="12.5" fill="none" {...S} />
      <Shine d="M41.5 60 Q43 78 46.5 90" />
    </g>
  )
}
const SVG_ART = {
  liga: (u) => <Liga u={u} />, laliga: (u) => <Liga u={u} />,
  liga2: (u) => <Goblet u={u} metal="s" />, laliga2: (u) => <Goblet u={u} metal="g" />, liga3: (u) => <Goblet u={u} metal="b" />,
  copa: (u) => <Copa u={u} />, copa_rey: (u) => <Copa u={u} crown />, copa_corona: (u) => <Copa u={u} crown />,
  copa_liga: (u) => <Copa u={u} metal="g" lid={false} />,
  supercopa: (u) => <SuperCopa u={u} />, supercopa_es: (u) => <SuperCopa u={u} />, supercont: (u) => <SuperCopa u={u} metal="g" />,
  escudo: (u) => <Escudo u={u} />,
  intertoto: (u) => <Copa u={u} lid={false} band="#1d4fa3" ribbon={false} />,
  cont: (u, o) => <Bola u={u} band={o.band} />, sud: (u) => <Bola u={u} band={`url(#${u}g)`} />, ccc: (u) => <Bola u={u} band="#16191c" />,
  cont2: (u, o) => <Copa u={u} lid={false} band={o.band} ribbon={false} />,
  afc: (u) => <Copa u={u} band="#0b5cad" ribbon={false} />, caf: (u) => <Copa u={u} metal="g" band="#138a3e" ribbon={false} />,
  recopa_sud: (u) => <Copa u={u} lid={false} band="#c9a227" ribbon={false} />,
  wc: (u) => <Bola u={u} band="#c9a227" />, euro: (u) => <Copa u={u} lid={false} ribbon={false} />, copa_america: (u) => <Copa u={u} ribbon={false} />,
  afcon: (u) => <Copa u={u} metal="g" ribbon={false} lid={false} />, asian: (u) => <Goblet u={u} metal="s" />, gold: (u) => <Goblet u={u} metal="g" />,
  unl: (u) => <SuperCopa u={u} metal="s" />, cnl: (u) => <SuperCopa u={u} metal="g" />, confed: (u) => <Copa u={u} metal="g" lid={false} ribbon={false} />,
}

export function TrophyArt({ art, country, className = 'h-20', title }) {
  const u = 't' + useId().replace(/[^a-zA-Z0-9]/g, '')
  if (IMG[art]) return <img src={IMG[art]} alt={title || ''} className={cx('w-auto object-contain select-none', className)} draggable={false} />
  const draw = SVG_ART[art] || SVG_ART.copa
  const ribbon = art === 'laliga' ? FLAG.ESP : FLAG[country]
  return (
    <svg viewBox="0 0 100 150" className={cx('select-none', className)} style={{ aspectRatio: '2 / 3' }} role={title ? 'img' : undefined} aria-label={title || undefined} aria-hidden={title ? undefined : true}>
      <Defs u={u} ribbon={ribbon} />
      {draw(u, { band: BAND[COUNTRIES[country]?.conf] || BAND.UEFA })}
    </svg>
  )
}

// ───────────── vitrina ─────────────
const plural = (n, a, b) => `${n} ${n === 1 ? a : b}`

function TrophyCard({ it, country, active, onClick }) {
  return (
    <button type="button" onClick={onClick} aria-expanded={active} data-testid="trophy"
      className={cx('relative flex flex-col items-center rounded-2xl border px-1.5 pt-2.5 pb-2 text-center transition-colors',
        active ? 'border-accent bg-accent/10' : 'border-border-default bg-surface-700/45 hover:bg-surface-700/80')}>
      <div className="relative w-full h-[96px] flex items-end justify-center">
        <span aria-hidden="true" className="absolute inset-x-1 top-0 bottom-2 rounded-xl" style={{ background: 'radial-gradient(58% 60% at 50% 42%, color-mix(in srgb, var(--accent) 16%, transparent), transparent 72%)' }} />
        <span aria-hidden="true" className="absolute left-1/2 -translate-x-1/2 bottom-0 w-[64%] h-2.5 rounded-[50%] bg-black/40 blur-[3px]" />
        {/* los trofeos anchos (LaLiga, la Meisterschale…) se encogen para no quedar debajo del contador; siempre apoyados abajo */}
        <TrophyArt art={it.art} country={country} title={it.name} className="relative h-[88px] max-w-[calc(100%-3rem)] object-bottom drop-shadow-[0_5px_8px_rgba(0,0,0,0.4)]" />
        <span className="absolute -top-1 -right-0.5 min-w-[34px] h-[26px] px-1.5 rounded-full bg-accent text-on-accent font-osm text-[17px] font-bold leading-[26px] tabular-nums shadow-[0_4px_10px_-4px_rgba(0,0,0,0.6)]">×{it.count}</span>
      </div>
      <div className="mt-2 w-full text-[12px] font-bold leading-tight text-text-primary [overflow-wrap:anywhere] line-clamp-2 min-h-[2.4em]">{it.name}</div>
      <div className="mt-0.5 text-[10.5px] text-text-muted tabular-nums">Último: {it.seasons[0]?.l}</div>
      {it.career > 0 && <div className="mt-1 rounded-full bg-accent/14 px-2 py-px text-[10px] font-bold text-accent">+{it.career} en tu partida</div>}
    </button>
  )
}

function Seasons({ it, country, onClose }) {
  return (
    <div className="col-span-full rounded-2xl border border-border-strong bg-surface-900/50 p-3 osm-bubble-in" data-testid="trophy-seasons">
      <div className="flex items-center gap-3">
        {it.art && <TrophyArt art={it.art} country={country} className="h-14 shrink-0" />}
        <div className="flex-1 min-w-0">
          <div className="font-heading text-[15px] font-bold text-text-primary leading-tight">{it.name}</div>
          <div className="text-xs text-text-muted">{plural(it.count, 'título', 'títulos')}{it.career ? ` · ${it.career} en tu partida` : ''}</div>
        </div>
        <button type="button" onClick={onClose} className="shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold text-text-secondary hover:bg-surface-700">Cerrar</button>
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {it.seasons.map((s, i) => <span key={i} className={cx('rounded-full px-2 py-0.5 text-[11.5px] font-semibold tabular-nums', s.career ? 'bg-accent text-on-accent' : 'bg-surface-700 text-text-secondary')}>{s.l}</span>)}
      </div>
    </div>
  )
}

function Section({ title, n, items, country, sel, setSel }) {
  if (!items.length) return null
  const open = items.find((i) => i.key === sel)
  return (
    <section className="mt-5">
      <h4 className="mb-2 flex items-baseline gap-2 text-[11px] font-extrabold uppercase tracking-[0.12em] text-text-muted">{title}<span className="font-osm text-[15px] tracking-normal text-text-secondary">{n}</span></h4>
      <div className="grid grid-cols-3 gap-2">
        {items.map((it) => <TrophyCard key={it.key} it={it} country={country} active={sel === it.key} onClick={() => setSel(sel === it.key ? null : it.key)} />)}
        {open && <Seasons it={open} country={country} onClose={() => setSel(null)} />}
      </div>
    </section>
  )
}

export function TrophyCabinet({ clubId }) {
  const { state } = useGame()
  const club = state.clubs[clubId]
  const nt = !!club?.nt
  const h = useMemo(() => (nt ? nationHonours(state, clubId) : clubHonours(state, clubId)), [state, clubId, nt])
  const [sel, setSel] = useState(null)
  const country = club?.country
  const regOpen = h.reg.find((i) => i.key === sel)
  return (
    <div data-testid="palmares">
      <div className="flex items-center gap-3 rounded-2xl border border-border-default bg-surface-700/40 p-3">
        <Crest id={clubId} className="w-14 h-14 shrink-0" />
        <div className="flex-1 min-w-0">
          <div className="font-heading text-lg font-bold text-text-primary leading-tight truncate">{club?.name}</div>
          <div className="text-xs text-text-muted mt-0.5">{nt ? (h.total ? 'Grandes títulos de selecciones' : 'Vitrina vacía') : h.total ? `${plural(h.nInt, 'internacional', 'internacionales')} · ${plural(h.nNac, 'nacional', 'nacionales')}${h.nReg ? ` · ${h.nReg} regionales` : ''}` : 'Vitrina vacía'}</div>
        </div>
        <div className="text-right shrink-0">
          <div className="font-osm text-[42px] font-bold leading-none text-accent tabular-nums" data-testid="palmares-total">{h.total}</div>
          <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">{h.total === 1 ? 'título' : 'títulos'}</div>
        </div>
      </div>

      <Section title={nt ? 'Títulos' : 'Internacionales'} n={h.nInt} items={h.int} country={country} sel={sel} setSel={setSel} />
      {!nt && <Section title="Nacionales" n={h.nNac} items={h.nac} country={country} sel={sel} setSel={setSel} />}
      {h.reg.length > 0 && (
        <section className="mt-5">
          <h4 className="mb-2 flex items-baseline gap-2 text-[11px] font-extrabold uppercase tracking-[0.12em] text-text-muted">Regionales<span className="font-osm text-[15px] tracking-normal text-text-secondary">{h.nReg}</span></h4>
          <div className="flex flex-wrap gap-1.5">
            {h.reg.map((it) => (
              <button key={it.key} type="button" onClick={() => setSel(sel === it.key ? null : it.key)} className={cx('rounded-full border px-2.5 py-1 text-[12px] font-semibold', sel === it.key ? 'border-accent text-accent bg-accent/10' : 'border-border-strong text-text-secondary hover:text-text-primary')}>
                {it.name} <span className="font-osm text-[14px]">×{it.count}</span>
              </button>
            ))}
          </div>
          {regOpen && <div className="mt-2"><Seasons it={regOpen} country={country} onClose={() => setSel(null)} /></div>}
        </section>
      )}
      {h.total === 0 && h.reg.length === 0 && (
        <div className="mt-4 flex flex-col items-center py-6 text-center">
          <div className="opacity-30 grayscale"><TrophyArt art="copa" country={country} className="h-28" /></div>
          <div className="mt-3 font-heading text-base font-bold text-text-primary">Sin títulos oficiales</div>
          <p className="mt-1 max-w-[290px] text-sm text-text-muted">{clubId === state.clubId ? 'La vitrina está vacía: el primer título lo puedes ganar tú.' : nt ? 'Esta selección aún no ha ganado ningún gran torneo.' : 'Este club no tiene títulos oficiales registrados.'}</p>
        </div>
      )}
      <p className="mt-5 text-[11px] leading-snug text-text-faint">Palmarés oficial real (sin amistosos ni torneos de pretemporada). Los títulos que se ganen en esta partida se suman al momento y salen en verde.</p>
    </div>
  )
}

// botón con los trofeos principales en miniatura (ficha del club y plantilla)
export function PalmaresButton({ clubId, onClick, className }) {
  const { state } = useGame()
  const h = useMemo(() => (state.clubs[clubId]?.nt ? nationHonours(state, clubId) : clubHonours(state, clubId)), [state, clubId])
  const top = h.items.filter((i) => i.cat !== 'reg').slice(0, 4)
  const country = state.clubs[clubId]?.country
  return (
    <button type="button" onClick={onClick} data-testid="ver-palmares" className={cx('w-full flex items-center gap-3 rounded-2xl border border-border-strong bg-surface-700/50 hover:bg-surface-700 px-3 py-2.5 text-left transition-colors', className)}>
      <span className="flex items-end gap-1 shrink-0">
        {top.length ? top.map((i) => (
          <span key={i.key} className="relative">
            <TrophyArt art={i.art} country={country} className="h-10" />
            <span className="absolute -bottom-1 -right-1.5 rounded-md bg-surface-900/90 px-1 font-osm text-[12px] font-bold leading-[15px] text-text-primary tabular-nums">{i.count}</span>
          </span>
        )) : <span className="opacity-35 grayscale"><TrophyArt art="copa" country={country} className="h-10" /></span>}
      </span>
      <span className="flex-1 min-w-0">
        <span className="block text-[13.5px] font-bold text-text-primary">Ver palmarés</span>
        <span className="block text-[11.5px] text-text-muted truncate">{h.total ? `${plural(h.total, 'título oficial', 'títulos oficiales')}` : 'Sin títulos oficiales'}</span>
      </span>
      <svg viewBox="0 0 24 24" className="w-4 h-4 shrink-0 text-text-muted" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"><path d="M9 6l6 6-6 6" /></svg>
    </button>
  )
}
