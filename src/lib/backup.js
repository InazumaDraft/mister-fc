// Copias de seguridad de la partida: un archivo .mfc (la partida empaquetada y comprimida con gzip) que se descarga y
// se puede volver a cargar en cualquier navegador o dispositivo. También la versión del juego (aviso de versión nueva).
import { gzipSync, gunzipSync, strToU8, strFromU8 } from 'fflate'
import { packState } from './save'

/* global __MFC_BUILD__ */
// Identificador de la compilación (lo pone scripts/build_web.mjs); «dev» en la vista previa
export const BUILD = typeof __MFC_BUILD__ !== 'undefined' ? __MFC_BUILD__ : 'dev'

export function saveFileName(st) {
  const club = (st.clubs?.[st.clubId]?.name || 'partida').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '')
  return `MisterFC-${club}-${st.date}.mfc`
}

export function exportSaveBlob(st) {
  // las columnas de números (Int8Array, Float64Array…) se escriben como listas normales
  const json = JSON.stringify({ format: 'misterfc-save', v: 1, build: BUILD, saved: new Date().toISOString(), date: st.date, club: st.clubs?.[st.clubId]?.name, value: packState(st) },
    (k, v) => (ArrayBuffer.isView(v) ? Array.from(v) : v))
  return new Blob([gzipSync(strToU8(json), { level: 6 })], { type: 'application/octet-stream' })
}

export function downloadBlob(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.rel = 'noopener'
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}

// Lee un archivo de copia (.mfc comprimido o .json): devuelve la partida empaquetada tal y como se guarda
export async function readSaveFile(file) {
  const u8 = new Uint8Array(await file.arrayBuffer())
  const txt = u8[0] === 0x1f && u8[1] === 0x8b ? strFromU8(gunzipSync(u8)) : new TextDecoder().decode(u8)
  let obj
  try { obj = JSON.parse(txt) } catch { throw new Error('el archivo no es una partida de Míster FC') }
  const value = obj?.format === 'misterfc-save' ? obj.value : obj?.value && obj?.key ? obj.value : obj
  if (!value || (!value.packed && !value.players) || !value.clubId) throw new Error('el archivo no es una partida de Míster FC')
  return value
}
