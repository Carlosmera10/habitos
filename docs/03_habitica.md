# Integración con Habitica: reglas, datos y fórmulas

## Normas (https://github.com/HabitRPG/habitica/wiki/API-Usage-Guidelines)

- Cabecera `X-Client` en **todas** las llamadas: `HAB_CREATOR_ID-HAB_APP` = `9c7f051c-08f8-4eab-b3a7-d194cb165944-habitos`. Habitica empezó a exigirla en julio de 2025.
- Código público (el repositorio lo es). Solo `GET`. Nunca `POST /cron`, nunca puntuar.
- Importación: al abrir la app, con «Importar ahora» (inmediata), cada **10 minutos** con la app a la vista y al volver a ella si hace más de 5 minutos. En las automáticas (`habSync({auto:true})`) las llamadas van separadas **2,5 s** (`habRt.pace`). 429 → espera `Retry-After`.

## Llamadas de cada importación

| Llamada | Para qué |
|---|---|
| `GET /user?userFields=profile.name,stats,lastCron,history.exp,party._id,party.quest,items.currentPet,items.currentMount,items.eggs,items.hatchingPotions,items.food,items.pets,items.mounts,items.gear,preferences.dayStart,preferences.timezoneOffset,preferences.costume,tags` | Personaje, establo, equipo, día de Habitica. |
| `GET /tasks/user?type=dailys`, `?type=habits`, `?type=todos` | Tareas. |
| `GET /groups/party` | Grupo y misión. |
| `GET /groups/party/chat?limit=200` | Solo con misión **activa**: golpes de la batalla. |
| `GET /groups/party/members?includeAllPublicFields=true` | Clase, nivel y vida de los compañeros, cada 30 minutos (o al forzar). |
| `GET /content?language=es` (anónima) | Catálogo, guardado 30 días en `habitos_v1_habnames2`. |

Chat y miembros fallan sin romper la importación (salvo 401/429). Imágenes: `https://habitica-assets.s3.amazonaws.com/mobileApp/images/` (`Pet-`, `Mount_Icon_`, `Pet_Egg_`, `Pet_HatchingPotion_`, `Pet_Food_`, `shop_<equipo>`, `quest_<clave>`), con icono propio si fallan.

## Qué se importa y cómo

- **Todo automático**: cada diaria y hábito nuevo crea su hábito con historial. Lo borrado en Habitica o «en gris» (cada 0) se archiva (y vuelve si se reactiva). El **nombre siempre** sigue a Habitica (`habLocalName` → `mdPlain`), y también la programación y las etiquetas (`hab-<id>`).
- **Diarias** → sí/no con su programación. **Hábitos** → «+» como cantidad (veces al día) y «−» como «Evitar»; los que tienen los dos botones se importan como dos, «(+)» y «(−)», y su ficha muestra el balance (`pmPair`, `pmStats`).
- **Día de Habitica**: zona horaria y `dayStart` de `preferences`; cada marca cuenta para el día que Habitica tenía abierto (`openDayAt`, cambios de día de `history.exp` y `lastCron`, límite 48 h); cada fallo, para el día que se cerró (`closedDayAt`). Lo comprimido en medias va a `habitica.history`.
- **Experiencia**: `habitica.xp` guarda la experiencia total al cerrar cada día; `xpByDay()` da las diferencias.

## Diarias con lista como cuota (`cycle`)

- Se aplica a diarias con **un solo día fijo por periodo** (semanal de un día, mensual de un día, N-ésimo día de la semana, anual o cada N ≥ 2 días) y **2 o más elementos** en la lista. Con 1 elemento, diaria normal.
- Programación `{type:'cycle', base, times}`; texto como «3 de la lista por semana (cierra el domingo)». El ciclo va del día siguiente al anterior día fijo hasta el día fijo, incluido.
- Elementos marcados: `habitica.checks["tarea|elemento|finCiclo"] = [día, visto]`. El día es el de `openDayAt(updatedAt)` si la tarea cambió después de la importación anterior (o en la primera), limitado al ciclo; si no, el día en que se ve. Desmarcar en el ciclo actual lo quita.
- Ciclo cumplido si se completa la lista o si la diaria se marca (`habitica.done`). **Regla de gracia**: marcarla 1–3 días después del día fijo, sin haber cerrado ese ciclo, cuenta para el anterior (también con «Registrar la actividad de ayer»).
- Calendarios: periodo cumplido en claro (`pq`/`h-pdone`, 28 %), días con elementos en oscuro con degradado (`q1..q3`), día fijo de ciclo no cumplido en rojo. Gráfica «Lista por ciclo».

## Establo

- `stableInfo`: eclosionar (las pociones mágicas y raras solo con huevos normales; no si ya tienes la mascota, `pets[clave] > 0`). Alimentar (comprobado en `website/common/script/ops/feed.js`): comida favorita +5, otra +2, mascotas mágicas (`type: premium`) +5 con cualquiera; a 50 pasa a montura; raras, especiales (`SPECIAL_PETS`, p. ej. `Wolf-Veteran`, `BearCub-Polar`) y las que ya tienen su montura no comen («Ya tienes esa montura»). Cada mascota se calcula **por separado con toda la comida** (`planFor`): normal con su favorita (`mode: fav`), mágica con cualquiera (`any`, propone primero comida que no es favorita de ninguna normal) o normal con su favorita más otra comida a +2 (`mix`). **A la vez** (`together`): voraz que en cada paso convierte la que menos piezas gasta con lo que queda (a igualdad, la normal), tocando antes la comida que no quiere ninguna normal pendiente, y que prueba a empezar por cada tipo de mascota (`sig`: poción y progreso); comprobado contra un simulador independiente pieza a pieza (`pruebas/test_simulador.py`). `mounted` son las que ya tienen montura y `magicN` resume las mágicas. El resultado se guarda en `stableMemo` mientras no cambien huevos, pociones, comida, mascotas ni monturas. Sufijos de comida `Cake_`, `Candy_`, `Pie_`.
- **Para vender** (`sellInfo`): cada combinación compatible reserva **2** (ni mascota ni montura), **1** (solo una: criar la mascota obliga a volver a eclosionarla) o **0**; las raras (sin montura) reservan 1 si falta la mascota. Los huevos normales se reservan para **todas** las pociones mágicas y raras que existen (`allMagicPotions`); lo que sobraría sin comprarlas va en un desplegable aparte. Huevos de misión y pociones mágicas cuentan si los tienes o tienes alguna de sus mascotas o monturas. Oro = `value` del catálogo (huevos 3; pociones normales 2–5).

## Personaje (fórmulas del código de Habitica)

- Atributo = `floor(min(nivel,100)/2)` + puntos asignados + equipo + **bonus de clase** (el equipo de tu clase cuenta doble) + buffs.
- INT: experiencia ×(1 + 0,025·INT), maná máximo 2·INT + 30. PER: oro ×(1 + 0,02·PER). CON: vida perdida ×(1 − CON/250), mínimo 0,1. FUE: crítico 3 %×(1 + FUE/100), daño al jefe ×(1 + FUE/200).
- `DR(b, max, mitad) = max·b/(b + mitad)`. Habilidades: Estallido de llamas `ceil(INT·0,1)` al jefe; Corriente etérea `ceil(DR(INT,25,125))` de maná a no magos; Terremoto `ceil(DR(INT−buff,30,200))` de INT al grupo; Golpe brutal `ceil(DR(FUE,55,70))`; Postura defensiva `DR(CON−buff,40,200)`; Presencia valerosa `DR(FUE−buff,20,200)`; Mirada intimidante `DR(CON−buff,24,200)`; Herramientas del oficio `DR(PER−buff,100,50)`; Curación `(CON+INT+5)·0,075`; Resplandor `4·INT/(INT+40)`; Aura protectora `DR(CON−buff,200,200)`; Bendición `(CON+INT+5)·0,04`. Los buffs duran hasta el cambio de día.
- Compañeros que pueden darte buffs según clase y nivel (`partyOffers`).
- Poción de salud: +15 de vida por 25 de oro (alerta de vida baja, `settings.hpAlert`).

## Equipamiento

- Objetivos: experiencia y maná (INT), oro (PER), equilibrio (INT+PER), aguantar (CON), golpear al jefe (FUE). Pesos pequeños para desempatar.
- `bestGear`: la mejor pieza por hueco entre las que tienes; arma a dos manos frente a arma de una mano + mano secundaria; a igualdad, la que ya llevas; huecos sin nada útil conservan lo puesto. `*_base_0` = vacío.
- Tienda: la siguiente pieza de tu clase por hueco (`<hueco>_<clase>_<n>`), y si mejora la propuesta. Pasos en Habitica: Inventario → Equipamiento; «Usar disfraz» para no cambiar el aspecto.

## Misión

- Golpe pendiente: `user.party.quest.progress.up`. Vida del jefe: `party.quest.progress.hp`; máximo, fuerza y furia del catálogo.
- `battleEvents` lee del chat los mensajes de sistema `boss_damage` (`info.user`, `userDamage`, `bossDamage`: daño al grupo por diarias sin hacer de esa persona), `boss_dont_attack`, `user_found_items`, `boss_rage`, `boss_defeated`/`all_items_found` y `quest_start` (marca el día 1). Habitica escribe uno por persona al cerrar su día.
- Previsión: media de daño por día de los últimos 7 días con golpes. La barra se anima al entrar y con «Ver tu golpe de hoy».

## Ánimo del día

- `moodDue()`: si `settings.mood` y falta ayer (desde el día de `settings.createdAt`) → ayer; si son ≥ `moodHour` y falta hoy → hoy. «Ahora no» pospone ese día 60 min (`habitos_v1_moodask`). Se comprueba al arrancar, cada minuto y al volver a la app; nunca con otro diálogo abierto.
- Con `settings.mood` en falso se ocultan la estadística, la tabla «Ánimo» y la relación con el ánimo en las fichas.
