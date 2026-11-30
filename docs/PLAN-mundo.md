# Plan «Mundo» (ligas de todo el mundo estilo World Soccer Champs)

Petición del usuario (18 nov 2026):
1. Meter todas las ligas que tiene World Soccer Champs (WSC), con el mismo formato:
   ligas, divisiones, playoffs de ascenso, descensos, promoción, fases finales…
2. Competiciones continentales (Champions, Europa League, Conference, Libertadores…).
3. Coeficientes de países: según rinden en Europa, más o menos plazas europeas (como WSC).
4. Cualquier jugador es fichable, pero sin mostrar etiquetas de «transferible».
5. Los 10 máximos goleadores de cada liga.

## Alcance real
WSC tiene ~100 países y ~200 ligas (Inglaterra hasta 6ª, España/Francia hasta 4ª, Brasil hasta 4ª).
Fuentes de datos accesibles:
- **fmag.tr** (8 ligas: ENG1, ESP1, GER1, ITA1, FRA1, POR1, NED1, TUR1) → nombre, posición detallada,
  edad, valor de mercado, id Transfermarkt (página de liga `/es/lig/{slug}`, una petición por liga).
- **ESPN API** (sin clave) → equipos (colores, escudo 500 px), plantillas (dorsal, edad, nacimiento,
  nacionalidad, altura, posición G/D/M/F, estadísticas de la temporada), clasificaciones.
  `https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/teams` y `/teams/{id}/roster`.
  Ligas con datos: eng.1-5, sco.1-4, wal.1, esp.1-2, ger.1-2, ita.1-2, fra.1-2, por.1, ned.1-2, bel.1,
  tur.1, aut.1, sui.1, den.1, gre.1, nor.1, swe.1, isr.1, cyp.1, rou.1, usa.1, usa.usl.1, usa.usl.l1,
  mex.1-2, arg.1-2, bra.1-2, col.1, chi.1, per.1, uru.1-2, ecu.1, par.1, bol.1, ven.1, crc.1, gua.1,
  hon.1, slv.1, jpn.1, ksa.1, aus.1, chn.1, ind.1-2, tha.1, idn.1, mys.1, rsa.1, nga.1, gha.1.
  (rus.1 existe pero WSC eliminó Rusia.)
- Pendiente (fase posterior, vía Wikipedia): Polonia, Chequia, Croacia, Serbia, Ucrania, Hungría,
  Corea, Egipto, Marruecos, Catar, EAU, Irán, divisiones inferiores (España 3ª/4ª, etc.).

## Decisiones
- Calendario global único agosto–mayo para todas las ligas (como WSC), también Brasil/MLS/Japón.
- LaLiga mantiene sus datos actuales (fmag + Wikipedia) y su calendario real. (El modo «Temporada en curso», con los
  resultados reales hasta el 18 nov, se quitó a petición del usuario: la partida empieza siempre el 10 de agosto.)
- Ligas sin división inferior en el juego: sin descenso.
- Medias: ligas fmag → modelo valor+edad+posición (como LaLiga). Ligas ESPN → fuerza de liga y de
  club (clasificación actual) + titularidad (partidos/suplencias de la temporada) + edad.
- Guardado: IndexedDB (la partida mundial no cabe en localStorage), con respaldo en memoria.
- Simulación rápida (Poisson + goleadores/asistentes) para todos los partidos salvo el del usuario.

## Estructura de código prevista
- `scripts/fetch_world.py` → `/tmp/world_cache` (crudo) y `scripts/world_raw.json` (compacto).
- `scripts/build_world.py` → `src/data/world/*.json` (ligas, clubes, jugadores) + escudos.
- `scripts/fetch_crest_fix.py` → `scripts/crest_fix.json` (escudos que ESPN no trae: FotMob, TheSportsDB, Wikipedia).
- `src/game/world/leagues.js` (formatos por liga), `schedule.js`, `comps.js`, `europe.js`
  (coeficientes, acceso, sistema suizo), `fastsim.js`, `season.js`.

## Estado
- [x] Descarga de datos ESPN + fmag
- [x] Construcción de datos del mundo (59 ligas, 1.234 clubes, 33.146 jugadores; duplicados eliminados)
- [x] Motor multi-competición (rr, split, ko, suizo, rondas previas, Apertura/Clausura, play-offs)
- [x] Competiciones UEFA + coeficientes (plazas por ranking, +1 plaza a los 2 mejores países del año)
- [x] Otras continentales (Libertadores, Sudamericana, CONCACAF, AFC, CAF)
- [x] UI (nueva partida por país/liga, competiciones, goleadores, coeficientes, mundo)
- [x] Quitar etiquetas «transferible»
- [x] Filiales sin ascenso (Real Sociedad B, Jong …)
- [x] Pruebas (Node + Playwright: temporada completa, cambio de temporada, negociaciones, alineación) + index.html
- [x] 78 ligas más vía FotMob + Wikipedia (inferiores y países nuevos): 137 ligas, 2.552 clubes, 66.297 jugadores
- [x] Ligas por grupos, play-offs con varios ganadores, filiales con club principal
- [x] Siguiente categoría de las cinco grandes con su formato 2026/27: Tercera Federación (futbolme), Step 3 y Regionalliga
      (FotMob + Wikipedia), National 1 (Flashscore + foot-national) y Serie D (Flashscore, plantillas generadas).
      Play-offs de varias rondas, torneo por la permanencia, play-out de Serie C, rotación de la Regionalliga y reparto
      geográfico de los grupos (GeoNames): 142 ligas, 3.265 clubes, 81.849 jugadores
- [x] `build:standalone` con inyección de datos (`scripts/inject_data.mjs`) para no compilar el JSON con Vite
- [x] Escudos reales para todos los clubes (`fetch_crest_fix.py`) y composición 2026/27 de las ligas de ESPN desfasadas
      (`SYNC_LEAGUES`): Rumanía, Suiza, Chipre, Escocia 2.ª–4.ª, Gales y Venezuela
- [x] Formato real completo de Gales y Venezuela: play-off de la Conference League y play-off de permanencia galeses,
      Cymru North/South y Liga FUTVE 2 (`fetch_lower.py`) con ascensos y descensos, cuadrangulares de la Liga FUTVE 2026
      y su formato de 2027 desde la segunda temporada: 144 ligas, 3.317 clubes, 83.034 jugadores
- [x] Filiales con el escudo de su primer equipo (alias `=id`; escudo propio solo Sevilla Atlético, CD Ilicitano,
      Atlético Onubense, Cádiz Mirandilla y Juventus Next Gen) y fondo blanco quitado en 24 escudos (`strip_bg`)
- [x] «Últimos traspasos» de todo el mundo (registro de 3000 operaciones con posición, edad y media; filtros, balance por
      club), «Jornada» en el informe tras cada partido y página «Resultados» con todas las competiciones por día
- [x] Fuera el apartado «Club» (finanzas, estadio, información) y la masa salarial
- [x] Partido en directo al estilo OSM: marcador azul marino con cronómetro, línea de tiempo vertical con píldoras a cada
      lado, balón hacia la red en las ocasiones claras (sin jugadores), ✖ cian/roja, lluvia de «¡GOL!» / «¡NOOO!», VAR y
      comentarios en un bocadillo de texto (sin personaje)
- [x] Todo en vertical: diseño del móvil en cualquier pantalla; en pantallas anchas, columna centrada de 440 px
- [x] Partido con los colores del menú; más fallos en las jugadas con balón (unas 9 por partido, 1 de cada 3 es gol)
- [x] Segunda división en los 49 países que solo tenían una (FotMob, 365scores, Flashscore, Wikipedia), con descensos en
      su primera; 193 ligas, 4.182 clubes
- [x] Fuera salarios, cláusulas y contratos de toda la interfaz (negociación solo por el traspaso)
- [x] Mercado de la IA con volumen realista (≈110 intentos/día en verano, 45 en invierno; ventas a clubes menores)
- [x] Alineación: posición (píldora de color arriba a la izquierda de la camiseta) y nombre (debajo) en una capa propia,
      sin solapes en ninguna de las 10 formaciones ni en móvil/escritorio; fuera los porcentajes de victoria/empate/derrota
- [x] Píldoras del directo con el dorsal siempre visible (distintivos en la esquina, marcador junto al nombre) y hueco final
      para que la última píldora quede por encima del panel del resultado
- [x] Revisión de todos los escudos: 44 que faltaban (365scores, Sofascore, ysscores, ligikuu.co.tz, Wikipedia, PSL), Maysan
      y Mbeya Kwanza corregidos, 15 que estaban a 50 px rehechos más grandes, placa blanca para INFOP, halo para los
      escudos casi negros/blancos (`crest_tone.json`), nombres reales (Kigamboni United, NWU Mafikeng) y limpieza de los
      nombres de jugadores que traían restos de Wikipedia
- [x] Fichajes como en World Soccer Champs (valor de mercado y listo; 1 de cada 10, el club sube hasta 10 M€), nombres
      completos en el directo, sin confianza de la directiva ni destituciones, y sonido de la afición local (CC0) en
      lugar de la voz de los comentarios
- [x] Palmarés de cada club con trofeos dibujados y número de títulos (FotMob + Intertoto de Wikipedia, sin amistosos),
      desde la ficha del club (tablas) y la plantilla; los títulos de la partida se suman en verde
- [x] Trofeos fieles a los reales (ilustraciones a partir de fotos): LaLiga, LaLiga Hypermotion, Copa del Rey,
      Supercopa de España, Europa League, Supercopa de Europa, Intercontinental, Mundial de Clubes, Intertoto y Recopa
- [ ] Siguientes trofeos reales (10 por tanda): Serie A, Coppa Italia, FA Cup, EFL Cup, Community Shield, Ligue 1,
      Coupe de France, DFB-Pokal, Eredivisie, Liga Portugal, Sudamericana, Concachampions, Asia, África…
- [x] Copas nacionales (86), supercopas, Supercopa de Europa, Recopa Sudamericana, Copa Intercontinental y Mundial de
      Clubes 2029
- [x] Selecciones (146) y sus competiciones con el calendario FIFA real: Liga de Naciones, Eurocopa, Mundial (con todas
      las clasificaciones y la repesca intercontinental), Copa América, Copa Africana, Copa Asiática y Copa Oro
- [x] Instalaciones (entrenamiento y cantera, 1–10 estrellas, mejoras con dinero, −3 al descender, inversión de la IA),
      cantera con canteranos que se suben al primer equipo
- [x] Ofertas de trabajo al acabar la temporada y cambio de club
- [x] Balón de Oro, Bota de Oro y Guante de Oro (criterio WSC) y premios reales en las fichas
- [x] Cambios automáticos en el directo; «Ver jugadores» en el mercado; nombres completos en los resultados
- [x] Índice de partidos incremental (la temporada se simula en ~25–30 s pese a las competiciones nuevas)
- [ ] Entrenar una selección (ofertas de selecciones, como en WSC)
- [x] Vista previa sin recarga en caliente (el corte del websocket recargaba la página) y registro de visitas
- [x] «Vender» directo como en WSC (valor de mercado, a veces +3/5/8 M, nunca más de 10), sin «poner a la venta» ni
      «dejar libre»; ventas con el mercado cerrado que se ejecutan al abrir la ventana (también tras el cambio de temporada)
- [x] Agentes libres como en WSC: equipo «Agentes libres», cuestan su valor, sin regateos; 72 reales de FotMob al empezar
- [x] Reacciones de la grada en el instante del tiro (inicio de cada grabación recortado, baja latencia)
- [x] Selectores propios del juego en lugar de `<select>`; resultados del resto de categorías del país tras el partido y
      en «Resultados»; volver al mismo punto de la lista tras abrir un partido
- [x] Sonido de la afición audible en móviles: desbloqueo con el toque, aviso «Toca para activar el sonido», MP3
      decodificados sin `fetch`, sesión de audio de iOS; probado sin `--autoplay-policy` (≈ −22 dBFS a la salida)
- [x] Temporadas infinitas comprobadas: 10 temporadas seguidas sin errores, jerarquía estable, memoria estable; fuera la
      lista fija de ventanas de fichajes hasta 2028 (no se usaba: las ventanas se calculan para cualquier año)
- [ ] Fase posterior: copas nacionales, Poule Scudetto, descensos a ligas regionales
