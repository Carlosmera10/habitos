# Contexto y decisiones

## Para qué sirve

Carlos usa **Habitica** y no quiere dejarlo: le gustan las recompensas, mascotas, equipo, poderes, misiones y la parte social. Pero prefiere las estadísticas al estilo de Loop. «Hábitos» nació como app propia de hábitos (para sustituir Habitica, Streaks y Loop) y acabó convertida en **panel de solo consulta de Habitica** con todas las gráficas y calendarios posibles.

Usa la app en el **PC (Chrome)** y en el **móvil Android**, instalada como PWA. Quiere compartirla con **su grupo de Habitica** (y quizá se difunda más).

## Cronología de decisiones

| Fase | Decisión |
|---|---|
| 1 | PWA de hábitos con pantalla «Hoy», rachas, pausas; hábitos de cantidad desde el principio. Separada de su app de entrenamiento. |
| 2 | Calendario y estadísticas. |
| 3 | Tipo «Evitar» (sin límites máximos en los de cantidad), ficha del hábito al estilo de Loop, análisis y tablas. |
| — | Sincronización PC ↔ móvil con un **Gist secreto cifrado** (mismo token de GitHub que su app «Revisor de Tareas»). Diseño propio, distinto al del Revisor. |
| 4 | Integración con Habitica. Primero se hizo en los dos sentidos; Carlos eligió **«Solo en Habitica, y Hábitos solo importa»**. Pidió panel del personaje, avisos de comida y huevos eclosionables, análisis de hábitos con + y −, y una guía para crear cada frecuencia en Habitica. |
| — | **Solo panel (dashboard)**: se quitaron las pantallas de anotar y editar hábitos. Establo ordenado (eclosionables, mascotas que crecen con comida), iconos grandes. |
| — | **Markdown de Habitica** fiel a su intérprete (títulos y notas con formato), comprobado contra `habitica-markdown` 4.1.0, también en el móvil. Establo: solo con detalle las que pueden ser montura; el resto en grupos desplegables. |
| — | **Diarias con lista como cuota por ciclo** (p. ej. «Gimnasio», semanal en domingo con «Día 1–3»): semana en claro y días con elementos marcados en oscuro, con degradado. Nombres siempre los de Habitica. |
| — | Estadísticas: botones **Diarias / Hábitos** (uno o los dos) para el desplegable, el resumen y las tablas. |
| — | **Para vender** (Establo) y **alerta fija de vida baja** (umbral en Ajustes). |
| — | Maquetas (lienzo de diseño https://claude.ai/artifact/FwEBWvGPfcPM6HUihSHL6u) y desarrollo de **Personaje** (atributos, habilidades, buffs), **Equipamiento** (mejor combinación por objetivo) y **Misión** (batalla animada). |
| — | Para vender: los huevos normales se guardan **también para todas las pociones mágicas y raras que existen**; lo que sobraría sin comprarlas va aparte. |
| — | **Ánimo del día**: lo único que se anota. Ventana a partir de una hora (20:00 por defecto), con nota corta (emojis); si falta ayer, pregunta primero por ayer; ajustes para activarlo y la hora. Al pulsar un día de su estadística se ven ánimo y nota. |
| — | **Normas de la API**: `X-Client` con el ID de Carlos; importación automática cada 10 min con llamadas espaciadas; apartado de privacidad, créditos y licencias; `THIRD_PARTY_NOTICES.md`. |
| — | Atributos: la escala de las barras no cambia al quitar los buffs. |
| — | **Revisión de seguridad** (diciembre de 2026): enlaces del Markdown comprobados con `new URL` (un `java&#9;script:` se colaba), CSV a salvo de fórmulas de Excel, vueltas de PBKDF2 del Gist acotadas y **política CSP** con huellas de los scripts (`pruebas/csp.py`). Prueba `test_seguridad.py`. |
| — | **Segunda revisión** (18-12-2026): contraseña del Gist fuera de localStorage (llave AES no extraíble en IndexedDB, migración sin volver a escribirla), la app se detiene dentro de un iframe, service worker que solo guarda sus archivos (`habitos-v2`), `no-referrer`, prueba con secretos falsos de otras apps y **GitHub Actions** (`.github/workflows/seguridad.yml`). README con apartado «Seguridad». |

## Preferencias de Carlos

- Todo en español; instrucciones con menús y rutas exactas.
- Le gustan: iconos grandes y vistosos, muchas gráficas y calendarios, orden claro (lo importante arriba, lo demás desplegable), detalle de cada mascota.
- Respuestas breves cuando pregunta algo concreto («responde brevemente»).
- Correos que le prepares: listos para Outlook (viñetas reales, negritas), asunto aparte y también en un archivo HTML.

## Estado legal y de privacidad (revisado en noviembre de 2026)

- Sin servidor ni estadísticas de uso: los datos de cada persona quedan en su navegador. Solo salen a Habitica (lecturas) y, si se activa, a su propio Gist cifrado.
- Cumple las normas de la API de Habitica: `X-Client` del autor, código público, solo lecturas, llamadas automáticas espaciadas. **No es obligatorio** avisar a Habitica; hay un borrador de correo en inglés para admin@habitica.com si algún día quiere darla a conocer (y se podría añadir a la lista de herramientas de la wiki: habitica.fandom.com → «Extensions, Add-Ons, and Customizations»).
- Si se quitara de GitHub o se hiciera privado el repositorio, la web dejaría de funcionar (Pages gratis solo con repositorios públicos), y las normas de Habitica exigen código público si la usan otros.
- Riesgo principal: que alguien entre en la cuenta de GitHub de Carlos y cambie el código para robar tokens → verificación en dos pasos activada y sin colaboradores.
- Las apps de `carlosmera10.github.io` comparten `localStorage`: un fallo de seguridad en cualquiera de ellas podría leer el token de Habitica. La CSP protege «Hábitos», no a las demás.
- Habitica rechaza código hecho con IA **en contribuciones a su propio repositorio**; no afecta a herramientas externas.

## Limitaciones conocidas (explicadas a Carlos)

- Habitica no guarda **cuándo** se marca cada elemento de una lista: se anota el día en que la app lo ve (o la última modificación de la tarea). Para días exactos, abrir la app el día que se marca.
- En ciclos antiguos de diarias con lista solo se sabe que la diaria se marcó: ese día en oscuro y el periodo en claro.
- En la misión no se ve el golpe pendiente de los compañeros; solo aparece en el chat del grupo cuando cierran su día.
- El catálogo de Habitica (nombres, equipo, habilidades) se guarda 30 días; algo recién salido puede tardar en aparecer hasta que se renueve.
- «Ahora no» del ánimo se recuerda por dispositivo.
- Las imágenes se cargan de los servidores de Habitica; si una falla, se ve un icono propio.

## Ideas aún no hechas

- Enviar el correo a Habitica o añadir la app a la wiki (opcional).
- Nada más pendiente de lo pedido a 1 de diciembre de 2026.
