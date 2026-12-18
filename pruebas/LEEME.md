# Pruebas

Pruebas automáticas con **Playwright (Python) y Chrome**, contra la app servida en local. Habitica está simulado: ninguna prueba llama a la API real.

## Preparar

```sh
pip install playwright --break-system-packages      # si falta
# Chrome: por defecto /usr/bin/google-chrome; otro con CHROME=/ruta/al/navegador
cd <repositorio> && python3 -m http.server 8765 &   # sirve index.html en http://localhost:8765
```

Variables opcionales: `CHROME` (navegador), `HABITOS_URL` (por defecto `http://localhost:8765/index.html?nosw`), `SHOTS` (carpeta de capturas, por defecto `/tmp/habitos_capturas`).

## Ejecutar

```sh
cd pruebas
for t in test_*.py; do printf "%s: " $t; python3 $t 2>&1 | tail -1; done
```

Cada archivo imprime `N/N correctas`; si falla algo, las líneas `FALLO` dicen qué y con qué datos.

| Archivo | Qué comprueba (correctas a 1-12-2026) |
|---|---|
| `test_core.py` | Programaciones, cumplimiento, rachas, casos límite (24) |
| `test_sync.py` | Fusión y sincronización con el Gist simulado; la contraseña no se guarda (llave no extraíble) y migración (31) — usa `datos.py` |
| `test_fase2.py`, `test_fase3.py`, `test_fase4.py` | Calendario, estadísticas, tablas, cálculos (12, 11, 15) |
| `test_panel.py` | Mundo de Habitica simulado: conexión, importación, historial, etiquetas, experiencia, establo, Markdown, solo lecturas, estadísticas, ajustes, 429, móvil (94). Los demás reutilizan su mundo (`exec` de la parte de arriba). |
| `test_listas.py` | Diarias con lista como cuota por ciclo (29) |
| `test_tipos.py` | Botones Diarias / Hábitos de Estadísticas (18) |
| `test_venta.py` | Para vender y alerta de vida baja (35) |
| `test_monturas.py` | Establo: reparto de comida (mágicas, favoritas, mezcla, con montura, especiales) y su presentación en PC y móvil, con las de favorita primero (37) |
| `test_tarjetas_establo.py` | Las 4 tarjetas del Establo (y las del Panel) llevan a su sección: ratón, toque, Enter, Espacio, foco en el título, bajo la cabecera, movimiento reducido, oscuro (59) |
| `test_simulador.py` | Establo contra un simulador independiente de Habitica (pieza a pieza): un establo como el de Carlos, 2000 al azar y, en establos pequeños, «a la vez» frente a todos los órdenes posibles (11) |
| `test_personaje.py` | Personaje, equipamiento, misión (53) |
| `test_puntos.py` | Aviso de puntos de atributo sin asignar: arriba del Panel y de Personaje, etiqueta, punto en la navegación, singular/plural, objetivo, oscuro (44) |
| `test_animo.py` | Ventana del ánimo, día anterior, nota con emojis, ajustes (50) |
| `test_api.py` | `X-Client` y llamadas automáticas espaciadas (3) |
| `test_seguridad.py` | CSP (huellas al día, qué bloquea), enlaces peligrosos del Markdown, un Habitica con textos maliciosos en todas las vistas (PC y móvil), token fuera de copias y almacenamiento, CSV a salvo de fórmulas; secretos falsos (token de Habitica, contraseña de «Vacaciones», datos de otras apps en localStorage, IndexedDB y caché): no se leen ni salen; la app dentro de un iframe no arranca (69). También en GitHub Actions. |
| `test_sin_conexion.py` | Service worker: uso sin conexión, solo guarda archivos propios, caché `habitos-v2`, no toca cachés de otras apps (11). También en GitHub Actions. |

El simulador de Habitica de `test_panel.py` comprueba que **toda** llamada lleve `x-client` = `9c7f051c-08f8-4eab-b3a7-d194cb165944-habitos` (si no, responde 400) y registra cualquier escritura (`posts()` debe quedar vacío).

## Markdown frente a Habitica (`md/`)

Compara el intérprete de la app (la sección «Markdown de Habitica» de `index.html`, leída tal cual) con `habitica-markdown` 4.1.0 en jsdom:

```sh
mkdir -p /tmp/hmd && cd /tmp/hmd && npm install jsdom habitica-markdown@4.1.0
cd <repositorio>/pruebas/md
node harness.js cases.json     # 73 casos escritos a mano → 73/73 iguales
node harness.js real.json      # 64 títulos y notas realistas → 64/64
node fuzz.js 3000 1            # cadenas aleatorias (semilla 1); solo difiere, raras veces, el href de enlaces con caracteres no ingleses
```

`HMD` cambia la carpeta de `node_modules`.

## Ganchos `window.__habitos`

`state`, `normalizeState`, `normalizeItem`, `isDue`, `isScheduled`, `moodStats`, `scoreSeries`, `scoreAt`, `relations`, `weekdayRates`, `buildTable`, `dayGlobal`, `habitDay`, `monthCompliance`, `globalCompliance`, `computeStreaks`, `computeStats`, `compliance`, `unitsOf`, `mergeStates`, `undo`, `commit`, `exportData`, `parseNum`, `syncNow`, `syncCfg`, `fingerprint`, `mark(id, día, valor)` (solo pruebas), `mdPlain`, `mdHTML`, `openMoodDialog`, `maybeAskMood`, `moodDue`, `stableInfo`, `sellInfo`, `allPotions`, `pmStats`, `habAlerts`, `habSync`, `habRt`, `habCfg`, `scheduleText`, `habSchedule`, `habDailyDays`, `habHabitDays`, `habDayOf`, `habOpenDay`, `dueFixed`, `normSchedule`, `setToday(día)`, `setState(json)`, `flush`. Con `?nosw` no se registra el service worker.

## CSP

`index.html` lleva una política CSP que solo ejecuta sus scripts por huella. Tras cambiar el JavaScript: `python3 pruebas/csp.py --fix` (sin `--fix`, solo comprueba). Por la CSP, en las pruebas `wait_for_function` va con función flecha (`"() => (…)"`) y no se usa `eval()` dentro de `evaluate`.

## Consejos

- Fija la hora con `page.clock.set_fixed_time(...)` y la zona `Europe/Madrid`; los temporizadores siguen funcionando.
- Prueba siempre en PC (1440 × 900) y móvil (390 × 844, táctil) y mira las capturas.
- Para un estado de partida: `__habitos.setState(json)` y recargar.
