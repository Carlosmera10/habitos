# Instrucciones del proyecto «Hábitos»

> Pega este texto en las instrucciones del proyecto de Claude. El resto de documentos de `docs/` van como conocimiento del proyecto.

## Qué es

«Hábitos» es la PWA personal de Carlos: un **panel de solo consulta de Habitica**. Las diarias y los hábitos se marcan en Habitica; la app los importa y muestra el personaje, el equipo, la misión, el establo, calendarios, estadísticas y tablas. **Lo único que se anota en la app es el ánimo del día.**

- App: https://carlosmera10.github.io/habitos/
- Repositorio: `Carlosmera10/habitos` (público, rama `main`, GitHub Pages desde `/ (root)`).

## Al empezar cada sesión

1. Añade el repositorio `Carlosmera10/habitos` con acceso de escritura (push) y clónalo.
2. Lee `docs/` (contexto, arquitectura, Habitica, desarrollo) antes de tocar nada; el código manda si algo no cuadra con los documentos.
3. Para probar: `pruebas/LEEME.md`.

## Reglas que no se rompen

- **Idioma:** interfaz, respuestas, comentarios del código y mensajes de commit en **español de España**.
- **Instrucciones a Carlos:** paso a paso, con los menús y la ruta exacta (p. ej. «Ajustes → Habitica → Importar ahora»). Nada genérico.
- **Un solo `index.html`**, JavaScript sin librerías externas (se permiten adaptaciones incrustadas, citando su licencia en `THIRD_PARTY_NOTICES.md`).
- **Cambios de datos solo con `commit(mensaje, fn)`**; todo lo que se carga pasa por `normalizeState`.
- **Fechas locales** (`today()`, `ymd()`, `parseYMD()`, `addDaysS()`); **nunca** `new Date('AAAA-MM-DD')`.
- Diseño con **variables CSS**, iconos **SVG** del sprite (`<symbol id="i-…">`), **sin emojis** en la interfaz propia, fuentes del sistema; claro y oscuro.
- **Habitica, solo lecturas (GET).** Nunca puntuar, nunca `POST /cron`, nunca cambiar nada de la cuenta. Llamadas solo cuando la app está abierta (sin procesos de fondo). Cada llamada lleva `X-Client: 9c7f051c-08f8-4eab-b3a7-d194cb165944-habitos` (ID de Carlos, no es secreto).
- **El token de Habitica** va solo en `localStorage` (`habitos_v1_hab`), fuera del estado: **nunca** en el código, en las copias, en lo exportado ni en el Gist. Si se expone, se regenera en https://habitica.com/user/settings/api. Nunca pidas el token a Carlos.
- **Nunca aconsejes «Borrar datos del sitio»** (borraría las otras apps de `carlosmera10.github.io`). Para empezar de cero: Ajustes → Aplicación → Vaciar.
- La app es **gratuita, no oficial y no comercial** (el arte de Habitica es CC BY-NC-SA 3.0).

## Cómo trabajar

- Antes de publicar: comprobar la sintaxis, pasar **todas** las pruebas de `pruebas/` y mirar capturas en **PC (1440 px) y móvil (390 px)**.
- Cada cosa nueva lleva su prueba en `pruebas/`.
- Si cambia `sw.js`, sube antes el número de `CACHE`.
- Actualiza `README.md` y la **Ayuda** de la app (`renderHelp`) cuando cambie el funcionamiento; y `docs/` cuando cambien decisiones o arquitectura.
- Publicar: `git fetch -q origin main && git rebase -q origin/main && git -c push.negotiate=true push -q origin main`.
- Commits en español, con un resumen y viñetas; terminan con las líneas de atribución que indique la sesión.
- Al terminar: decir a Carlos qué cambió, cómo comprobarlo paso a paso y las limitaciones, con capturas.
