// Políticas de fichajes de la IA (como en la vida real)
//  · Athletic Club y su filial (cuando los lleva la IA): solo fichan jugadores españoles (en la realidad, de Euskadi y
//    Navarra), también agentes libres, y sus canteranos son españoles. Prefieren gastar en la cantera y el
//    entrenamiento (facilities.js) y fichan menos que los demás. Si el usuario coge el Athletic, ficha a quien quiera.
//  · Categorías modestas (de la tercera para abajo): fichan más jugadores y la gran mayoría (≈85 %) son del país de su
//    liga. En primera y segunda, el mercado sigue siendo internacional.
import { COUNTRIES, LEAGUE_BY_ID } from './world/data'

// club → bandera (nacionalidad) obligatoria de sus fichajes
export const NATIONAL_ONLY = { 621: 'es', 3161850: 'es' } // Athletic Club, Athletic Club B
export const ATHLETIC = new Set([621, 3161850])
export const LOW_TIER = 3
export const P_DOMESTIC_LOW = 0.85

export const allowedFor = (club, p) => { const f = club && NATIONAL_ONLY[club.id]; return !f || p?.flag === f }
export const lowTier = (club) => (Number(LEAGUE_BY_ID[club?.league]?.tier) || 1) >= LOW_TIER
export const flagOfClub = (club) => COUNTRIES[club?.country]?.flag || null
export const domestic = (club, p) => !!p && p.flag === flagOfClub(club)
// peso de un jugador como posible fichaje: en las categorías modestas, los de fuera cuentan mucho menos
export const natWeight = (club, p) => (lowTier(club) && !domestic(club, p) ? 0.12 : 1)
// un club modesto descarta casi siempre a un extranjero (lo que queda: alguno de vez en cuando)
export const skipForeignLow = (club, p, r) => lowTier(club) && !domestic(club, p) && r < P_DOMESTIC_LOW
