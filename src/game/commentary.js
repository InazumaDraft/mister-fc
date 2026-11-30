import { pick } from './utils'

// Plantillas de comentarios en directo (español de España)
const T = {
  kickoff: [
    '¡Arranca el partido en {venue}! Rueda el balón entre {home} y {away}.',
    '¡Comienza el encuentro! {home} y {away} ya están sobre el césped de {venue}.',
    'Pita el colegiado y echa a rodar el balón en {venue}. ¡Que empiece el espectáculo!',
  ],
  goal: [
    '¡GOOOL de {team}! {player} define con frialdad ante la salida del portero.',
    '¡GOL! {player} la manda al fondo de la red tras un gran pase de {assist}.',
    '¡GOLAZO de {player}! Disparo desde la frontal que se cuela junto al palo.',
    '¡Gol de {team}! {player} aparece en el segundo palo y empuja a placer el centro de {assist}.',
    '¡GOOOL! Jugada colectiva de {team} que culmina {player} con un remate cruzado.',
    '¡Gol de cabeza de {player}! Imponente en el salto tras el centro de {assist}.',
    '¡GOL! {player} recorta al central y bate al portero por bajo. ¡Qué calidad!',
  ],
  goalSolo: [
    '¡GOOOL de {team}! {player} se inventa una jugada individual y la clava en la escuadra.',
    '¡GOL! {player} aprovecha un rechace dentro del área y no perdona.',
    '¡GOLAZO! {player} engancha un zapatazo imparable desde fuera del área.',
  ],
  penaltyAwarded: [
    '¡Penalti a favor de {team}! Derribo dentro del área sobre {player}.',
    '¡Pena máxima! El árbitro señala el punto de penalti tras revisar la acción en el VAR.',
  ],
  penaltyGoal: [
    '¡GOL de penalti! {player} engaña al portero y no perdona desde los once metros.',
    '¡GOOOL! {player} lanza el penalti a lo Panenka. ¡Sangre fría!',
    '¡Gol! {player} ajusta el lanzamiento al palo y el portero no llega.',
  ],
  penaltyMissed: [
    '¡LO PARA {keeper}! Gran estirada para detener el penalti de {player}.',
    '¡Paradón de {keeper}! Adivina la intención de {player} y saca el penalti.',
  ],
  penaltyPost: ['¡Penalti fallado! {player} estrella el balón en el poste.', '¡AL PALO! El penalti de {player} se estrella en la madera.'],
  penaltyOver: ['¡Fuera! {player} manda el penalti por encima del larguero.', '¡Increíble! {player} lanza el penalti a las nubes.'],
  saved: [
    'Disparo de {player} que atrapa {keeper} sin problemas.',
    '¡Paradón de {keeper}! Vuela para evitar el gol de {player}.',
    '{player} prueba fortuna con un tiro raso; {keeper} se estira y la desvía a córner.',
    'Cabezazo de {player} que obliga a {keeper} a intervenir con reflejos.',
  ],
  blocked: [
    'El disparo de {player} es bloqueado por la defensa.',
    '{player} intenta el remate, pero un defensor se cruza a tiempo.',
  ],
  off: [
    '{player} lo intenta desde la frontal, pero el balón se marcha desviado.',
    '¡Uy! El remate de {player} roza el palo.',
    'Tiro lejano de {player} que se va muy alto.',
    '{player} remata de cabeza un córner, pero el balón sale por encima del larguero.',
  ],
  bigChance: [
    '¡Qué ocasión! {player} la tenía en el área pequeña y la manda fuera.',
    '¡Increíble lo que ha fallado {player}! Solo ante el portero, la echa al lateral de la red.',
    '¡Se marcha rozando! {player} cruzó demasiado el remate con todo a favor.',
  ],
  bigChancePost: [
    '¡AL PALO! {player} estuvo a centímetros del gol.',
    '¡Larguero! El remate de {player} se estrella en la madera.',
    '¡Uyyy! El balón de {player} repele en el poste y sale fuera.',
  ],
  // VAR
  varGoal: [
    'El VAR revisa el gol de {player} por un posible {reason}…',
    'Atención: el árbitro espera la confirmación del VAR. Se revisa un posible {reason} en el gol de {player}.',
  ],
  varGoalOk: ['¡El VAR da validez al gol! Sube al marcador el tanto de {player}.', '¡Gol válido! Tras la revisión del VAR, el tanto de {player} sube al marcador.'],
  varGoalNo: ['¡GOL ANULADO! El VAR señala {reason} en la jugada de {player}.', '¡Se anula el gol! El VAR ve {reason} y el tanto de {player} no sube al marcador.'],
  varPen: ['El árbitro acude al monitor del VAR para revisar un posible penalti sobre {player}…'],
  varPenNo: ['¡No hay penalti! El colegiado rectifica tras ver la jugada en el monitor.', '¡Rectifica el árbitro! El VAR no ve penalti sobre {player}.'],
  corner: ['Saque de esquina para {team}.', 'Córner a favor de {team}.', '{team} gana un nuevo córner.'],
  foul: ['Falta de {player} sobre {victim}.', '{player} corta la contra de {victim} con falta.', 'Falta en el centro del campo de {player}.'],
  yellow: [
    'Tarjeta amarilla para {player} por una entrada a destiempo.',
    'Amonestado {player} ({team}) por protestar.',
    'Amarilla para {player}, que frena un contragolpe con falta táctica.',
  ],
  secondYellow: ['¡Segunda amarilla para {player}! {team} se queda con diez.', '¡Expulsado {player}! Doble amarilla y a la caseta.'],
  red: ['¡Roja directa para {player}! Entrada durísima y {team} se queda con uno menos.', '¡Expulsión! {player} ve la roja directa tras revisión del VAR.'],
  offside: ['{player} estaba en fuera de juego. El asistente levanta la bandera.', 'Fuera de juego de {player}. Se anula la jugada.'],
  injury: ['{player} se duele y pide asistencia. Parece una {injury}.', 'Mala noticia para {team}: {player} cae lesionado ({injury}).'],
  sub: ['Cambio en {team}: entra {in} y se retira {out}.', 'Movimiento desde el banquillo de {team}: {in} sustituye a {out}.'],
  halfTime: ['¡Descanso en {venue}! {home} {hs}–{as} {away}.', 'Final de la primera parte: {home} {hs}–{as} {away}.'],
  secondHalf: ['¡Comienza la segunda parte!', 'Arranca el segundo tiempo en {venue}.'],
  fullTime: ['¡Final del partido! {home} {hs}–{as} {away}.', '¡Pitido final! {home} {hs}–{as} {away}.'],
  tactic: ['{team} cambia su planteamiento: {what}.'],
  flowHome: [
    '{team} domina la posesión y busca espacios.', '{team} aprieta arriba y encierra a su rival.', 'Fase de dominio de {team}, que mueve el balón con paciencia.',
    '{team} se instala en campo contrario y empieza a acumular llegadas.', 'Mucho balón para {team}, que lo intenta por las bandas.', '{team} tiene la pelota y espera su momento.',
    'Llega con peligro {team} por la banda; el centro lo despeja la defensa.', '{team} roba arriba y sale rápido al contragolpe, pero el último pase se va largo.',
  ],
  flowEven: [
    'Partido muy disputado en el centro del campo.', 'Fase de imprecisiones; ninguno de los dos equipos logra hilar jugadas.', 'Ritmo alto en {venue}, con idas y venidas constantes.',
    'Se juega mucho en la medular, con mucho contacto y pocas ocasiones.', 'Partido de ajedrez: los dos equipos se estudian y no arriesgan.', 'La grada aprieta en {venue}: la afición quiere ver goles.',
    'Balón largo buscando la espalda de la defensa… se la queda el portero.', 'Duelo táctico: los dos entrenadores dan instrucciones sin parar desde la banda.',
  ],
  flowLate: ['Últimos minutos y la tensión se nota en {venue}.', '¡Se acaba el tiempo! {team} lo intenta con todo.', 'Recta final del partido; cada balón vale oro.'],
  stoppage: ['El cuarto árbitro indica {n} minutos de añadido.'],
}

export function say(type, ctx = {}) {
  const list = T[type]
  if (!list) return ''
  let s = pick(list)
  return s.replace(/\{(\w+)\}/g, (_, k) => (ctx[k] ?? ''))
}

export function matchSummary({ home, away, hs, as, venue }) {
  const diff = hs - as
  if (hs === 0 && as === 0) return `Empate sin goles en ${venue}. Ninguno de los dos equipos encontró el camino del gol.`
  if (diff === 0) return `Reparto de puntos en ${venue}: ${home} y ${away} firman un empate a ${hs}.`
  const winner = diff > 0 ? home : away
  const loser = diff > 0 ? away : home
  const m = Math.abs(diff)
  if (m >= 3) return `Exhibición de ${winner}, que golea ${Math.max(hs, as)}-${Math.min(hs, as)} a ${loser} en ${venue}.`
  if (m === 2) return `Victoria sólida de ${winner} ante ${loser} (${hs}-${as}).`
  return diff > 0
    ? `${home} se impone por la mínima a ${away} y suma tres puntos en casa.`
    : `${away} asalta ${venue} y se lleva la victoria por ${as}-${hs}.`
}
