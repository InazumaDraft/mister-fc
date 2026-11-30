// Guardado de la partida en IndexedDB (las partidas del «Mundo» ocupan varios MB y no caben en
// localStorage). Los jugadores se empaquetan en filas compactas para reducir el tamaño.
// Si IndexedDB no está disponible (iframes aislados, modos privados estrictos…) se guarda en memoria.

const DB = 'misterfc'
const STORE = 'saves'
const mem = new Map()
let dbPromise = null

// Algunos navegadores, en vistas previas aisladas, nunca responden al abrir IndexedDB: a los 3 s se sigue sin guardado
// (en memoria) para que el juego no se quede en «Cargando partida…»
function openDB() {
  if (dbPromise) return dbPromise
  dbPromise = new Promise((resolve) => {
    const timer = setTimeout(() => resolve(null), 3000)
    const done = (v) => { clearTimeout(timer); resolve(v) }
    try {
      if (typeof indexedDB === 'undefined' || !indexedDB) { done(null); return }
      const req = indexedDB.open(DB, 1)
      req.onupgradeneeded = () => { req.result.createObjectStore(STORE) }
      req.onsuccess = () => done(req.result)
      req.onerror = () => done(null)
      req.onblocked = () => done(null)
    } catch { done(null) }
  })
  return dbPromise
}

export async function idbGet(key) {
  if (mem.has(key)) return mem.get(key)
  const db = await openDB()
  if (!db) return null
  return new Promise((resolve) => {
    setTimeout(() => resolve(null), 8000) // tampoco se espera para siempre a leer la partida
    try {
      const tx = db.transaction(STORE, 'readonly')
      const r = tx.objectStore(STORE).get(key)
      r.onsuccess = () => resolve(r.result ?? null)
      r.onerror = () => resolve(null)
    } catch { resolve(null) }
  })
}

export async function idbSet(key, value) {
  const db = await openDB()
  if (!db) { mem.set(key, value); return false }
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE, 'readwrite')
      tx.objectStore(STORE).put(value, key)
      tx.oncomplete = () => { mem.delete(key); resolve(true) }
      tx.onerror = () => { mem.set(key, value); resolve(false) }
      tx.onabort = () => { mem.set(key, value); resolve(false) }
    } catch { mem.set(key, value); resolve(false) }
  })
}

export async function idbDel(key) {
  mem.delete(key)
  const db = await openDB()
  if (!db) return
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(STORE, 'readwrite')
      tx.objectStore(STORE).delete(key)
      tx.oncomplete = () => resolve()
      tx.onerror = () => resolve()
    } catch { resolve() }
  })
}

// ───────────── Empaquetado de jugadores ─────────────
const PF = ['id', 'name', 'short', 'pos', 'nat', 'flag', 'birth', 'num', 'height', 'foot', 'value', 'wage', 'contract', 'ovr', 'club', 'age', 'fitness', 'morale', 'susp', 'yAcc', 'clause', 'scouted', 'joined', 'prevOvr']
const SF = ['apps', 'starts', 'mins', 'goals', 'assists', 'yel', 'red', 'rSum', 'rN', 'cs', 'ga', 'motm']
const AF = ['ATA', 'TEC', 'TAC', 'DEF', 'CRE']
const KNOWN = new Set([...PF, 'pot', 'attrs', 'stats'])

export function packState(st) {
  const rows = []
  const extra = {}
  for (const p of Object.values(st.players)) {
    const row = PF.map((k) => p[k] ?? null)
    row.push(p.pot?.[0] ?? p.ovr, p.pot?.[1] ?? p.ovr)
    for (const k of AF) row.push(p.attrs?.[k] ?? 50)
    for (const k of SF) row.push(p.stats?.[k] ?? 0)
    rows.push(row)
    let ex = null
    for (const k of Object.keys(p)) {
      if (KNOWN.has(k) || p[k] == null) continue
      ex = ex || {}
      ex[k] = p[k]
    }
    if (ex) extra[p.id] = ex
  }
  const { players, ...rest } = st
  void players
  return { ...rest, packed: { pf: PF, sf: SF, af: AF, rows, extra } }
}

export function unpackState(obj) {
  if (!obj || !obj.packed) return obj
  const { packed, ...rest } = obj
  const { pf, sf, af, rows, extra } = packed
  const players = {}
  const n = pf.length
  for (const row of rows) {
    const p = {}
    for (let i = 0; i < n; i++) p[pf[i]] = row[i]
    p.pot = [row[n], row[n + 1]]
    p.attrs = {}
    for (let i = 0; i < af.length; i++) p.attrs[af[i]] = row[n + 2 + i]
    p.stats = {}
    for (let i = 0; i < sf.length; i++) p.stats[sf[i]] = row[n + 2 + af.length + i]
    const ex = extra[p.id]
    if (ex) Object.assign(p, ex)
    if (p.injury === undefined) p.injury = null
    players[p.id] = p
  }
  return { ...rest, players }
}
