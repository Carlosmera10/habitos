# Arquitectura y código

## Archivos del repositorio

| Archivo | Qué es |
|---|---|
| `index.html` | Toda la app (≈5.300 líneas): HTML, CSS y JavaScript en un solo archivo. |
| `sw.js` | Service worker: primero red (`no-store`), caché solo sin conexión y solo de los archivos de `FILES`. `CACHE = "habitos-v2"`: subirlo si cambia `sw.js`. |
| `.github/workflows/seguridad.yml` | GitHub Actions: CSP, `test_seguridad.py` y `test_sin_conexion.py` en cada cambio (y a mano). |
| `app.webmanifest`, `icon-192.png`, `icon-512.png` | Instalación como PWA. |
| `README.md` | Funcionamiento detallado, instalación, datos, sincronización, Habitica, privacidad. |
| `THIRD_PARTY_NOTICES.md` | Arte de Habitica (CC BY-NC-SA 3.0) y licencias MIT de markdown-it, linkify-it y markdown-it-emoji. |
| `docs/` | Estos documentos del proyecto. |
| `pruebas/` | Pruebas automáticas (Playwright + Chrome) y comparación del Markdown con Habitica (`pruebas/md`). |

## Mapa de `index.html` (secciones `/* ================= … */`)

Las líneas son aproximadas; busca el título de la sección.

| Sección | Contenido |
|---|---|
| `<style>` (≈14–1100) | Variables CSS (`:root` claro y `:root[data-theme=dark]`), «cuaderno de puntos», componentes, y al final bloques por función (Panel de Habitica, Personaje, Misión, Ánimo…). |
| Sprite de iconos | `<svg>` con `<symbol id="i-nombre">`; se usan con `ic('nombre')`. |
| Constantes (≈1103) | `TOMBSTONE_DAYS=180`, `MOODS`, colores, iconos, `QUOTA`… |
| Utilidades (≈1144) | `el`, `btn`, `field`, `opt`, `ic`, fechas (`today`, `ymd`, `parseYMD`, `addDaysS`, `daysBetween`, `fmtDate`), `fmtNum`, `pl`, `cap`, `pad`. |
| Estado (≈1220) | `defaultState`, `normSchedule`, `normalizeItem`, `normalizeState`. |
| Índices y cálculos (≈1380) | `I()` (caché por revisión), `isDue`, `isScheduled`, `evalPeriod`, `unitsOf`, `habitDay`, `compliance`, `scoreSeries`, rachas, `getMood`, `moodDue`, `openMoodDialog`. |
| Mutaciones (≈1604) | `commit(msg, fn)` (con deshacer y aviso), `setLog`, borrados con lápida en `state.deleted`. `mergeStates` (fusión elemento a elemento). |
| Guardado (≈1667) | IndexedDB `habitos_v1` (almacén `state`, documento único); emergencia en `localStorage` (`habitos_v1_state`). |
| Interfaz (≈1716) | `ui` por dispositivo en `localStorage` `habitos_v1_ui` (vista, tema, filtros, `statTypes`, `gearGoal`, `charTab`…). `saveUI()`. |
| Avisos y deshacer (≈1736) | `showToast`, pila de deshacer. |
| Sincronización (≈1778) | Gist secreto cifrado (PBKDF2-SHA256 600 000 + AES-GCM 256), `syncPart`, `syncNow`; credenciales en `habitos_v1_sync`. |
| Markdown de Habitica (≈2035) | `EMOJI_DATA`, adaptación de markdown-it/linkify-it: `mdPlain`, `mdFrag` (títulos de una línea), `mdEl` (notas). Nunca inserta HTML del texto. |
| Habitica (≈2494) | `hab()` (fetch con `X-Client`, 401/429), `habSync`, `reconcile`, `habImport`, `habCycleSchedule`, `habCycleSync`, `habSnap`, `habNames` (catálogo `/content`), `stableInfo`, `sellInfo`, `habAlerts`, `pmStats`, guía de frecuencias. |
| Panel de Habitica (≈3135) | `heroCard`, `renderPanel`, `renderStable`, `openDayInfo`, tarjetas del Panel. |
| Personaje (≈3615) | `charStats`, `bestGear`, `nextClassGear`, `skillEffect`, `renderCharacter` / `renderAttrs` / `renderGear`. |
| Misión (≈3881) | `battleEvents` (chat), `battleInfo`, `renderQuest`, `bossChart`. |
| Navegación (≈4045) | `VIEWS`, `renderHpAlert`, `renderNav` (barra superior en PC; barra inferior + «Más» en móvil). |
| Repintado (≈4081) | `renderApp`, `go(vista)`, ánimo (`openMoodDialog`), `renderSettings`. |
| Fase 2 (≈4289) | Calendario (`renderCalendar`, `openDay`), mapas de calor (`heatmap`), `dayTip`. |
| Fase 3 (≈4632) | Estadísticas (`renderStats`, `renderGlobalStats`, `renderHabitStats`, `moodCard`), gráficas (`chartCard`, `barChart`…), `renderTables` (CSV con «;» y coma decimal), `renderHelp`. |
| Arranque (≈5232) | Instalación, teclado, `boot()`, temporizadores (`checkDayChange` cada minuto: cambio de día y ánimo). |
| Ganchos de prueba (≈5268) | `window.__habitos` (ver `pruebas/LEEME.md`). |

## Vistas (`VIEWS`)

Panel (`today`), Personaje (`character`, pestañas «Atributos y habilidades» / «Equipamiento»), Misión (`quest`), Establo (`stable`), Calendario, Estadísticas, Tablas, Ajustes, Ayuda. En el móvil, abajo: Panel, Establo, Calendario, Estadísticas y «Más» (Personaje, Misión, Tablas, Ajustes, Ayuda).

## Modelo de datos (`state`, se sincroniza salvo `settings`)

```text
habits[]   id, name (texto limpio), kind ('check'|'count'|'avoid'), target {amount, unit},
           scheduleHistory [{from, schedule}], schedule, startDate, endDate, archived, source ('habitica'|'app'),
           tags[], categoryId, color, icon, updatedAt…
logs[]     {habitId, date, value, note, source, updatedAt}     clave habitId|date
skips[]    pausas {habitId, date, reason}
moods[]    {date, value 1–5, note (≤140 al anotar), updatedAt}  ← lo único que se anota a mano
categories[], tags[]   (las etiquetas de Habitica son «hab-<id>»)
habitica   map [{habiticaId, habitId, kind 'daily'|'up'|'down', …}], history (valores comprimidos),
           xp {día: experiencia total}, checks {"tarea|elemento|finCiclo": [día, visto]}, done {"hábito|finCiclo": [día, cuándo]}
settings   weekStart, backupDays, notifyPending, hpAlert (0–49, 20), mood (true), moodHour (0–23, 20), createdAt…
deleted    lápidas «tipo:clave» → fecha (180 días): mood:, hchk:, hdone:, hlink:…
```

Programaciones (`normSchedule`): `daily`, `weekdays {days, every}`, `monthDays {days, every}`, `nthWeekday {weeks, days, every}`, `yearly {month, day, every}`, `everyN {n}`, `timesPerWeek/Month/Year {times}`, `timesPerDays {times, days}` y `cycle {base, times}` (lista de Habitica por ciclo).

## Fuera del estado (por dispositivo, nunca en copias ni Gist)

| Clave `localStorage` | Contenido |
|---|---|
| `habitos_v1_hab` | `{userId, token, lastPull, snap}`: credenciales de Habitica y la última instantánea (`habSnap`) para ver el panel sin conexión. |
| `habitos_v1_habnames2` | Catálogo de `/content?language=es` (30 días): nombres, valores de venta, jefes, equipo (`gear`), habilidades (`spells`). |
| `habitos_v1_sync` | Token de GitHub y estado de la sincronización. La contraseña **no** (si queda una de versiones antiguas, se usa una vez y se borra). |
| IndexedDB `habitos_v1` → `syncKey` | Llave AES-GCM **no extraíble** derivada de la contraseña, con la sal y las vueltas del Gist. |
| `habitos_v1_ui` | Preferencias de interfaz. |
| `habitos_v1_moodask` | «Ahora no» del ánimo por día. |

## Convenciones de interfaz

- Todo se construye con `el(tag, clase, texto)`; nada de `innerHTML` con texto de usuario o de Habitica.
- **CSP** en `<meta>` al principio de `<head>`: `script-src` solo con las huellas SHA-256 de los dos `<script>` (sin `unsafe-inline` ni `eval`), `connect-src` Habitica y GitHub, `img-src` la app y Habitica, `style-src 'unsafe-inline'` (los `style=` que pone el código). Tras tocar el JavaScript: `python3 pruebas/csp.py --fix`. Un dominio nuevo (API o imágenes) hay que añadirlo a la CSP.
- Enlaces del Markdown: `mdValidLink` (igual que Habitica, para el análisis) y `mdSafeHref` al pintar (solo `http`, `https`, `mailto` según `new URL`).
- Diálogos: `openDialog(dlg => …)`, `modalHeader(título)`, `closeDialog()`. Tarjetas: `section.card` con `h2i(título, icono)`. Grupos desplegables: `grp(icono, título, subtítulo, cuerpo, abierto)`.
- Gráficas propias en SVG con tabla alternativa (`chartCard`, `miniTable`); colores por variables CSS; leyenda y texto alternativo.
- Paleta: papel `--paper`, `--panel`, `--ink`, acento verde `--accent`, rotulador amarillo `--mark` (pestaña activa subrayada), Habitica `--hab-hp/xp/mp`, atributos `--st-int/per/con/str`, escenario de batalla `--stage`.
- Móvil a partir de 760 px hacia abajo; objetivos táctiles ≥ 44 px; respeta `prefers-reduced-motion`.
