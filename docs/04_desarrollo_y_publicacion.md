# Desarrollo, pruebas y publicación

## Flujo de una petición de Carlos

1. Entender qué pide; si hay ambigüedad de verdad, preguntar una sola cosa. Si pide maqueta, hacerla en el lienzo de diseño (tipo Design) con el estilo de la app; si pide desarrollar, ir al código.
2. Leer la parte del código afectada (buscar por la sección o la función; ver `02_arquitectura.md`).
3. Cambiar `index.html` con ediciones precisas (Python `str.replace` con comprobación de que el texto aparece una sola vez funciona bien en un archivo tan grande).
4. Si has tocado el JavaScript, actualizar las huellas de la CSP (si no, la app no arranca): `python3 pruebas/csp.py --fix`. Después, comprobar la sintaxis:
   ```sh
   node -e "const s=require('fs').readFileSync('index.html','utf8'); const m=s.match(/<script>\n'use strict';([\s\S]*?)<\/script>/); new Function(m[1]); console.log('ok')"
   ```
5. Añadir o ajustar pruebas en `pruebas/`, pasarlas todas (`pruebas/LEEME.md`) y mirar capturas de PC y móvil.
6. Actualizar `README.md`, la Ayuda (`renderHelp`) y `docs/` si cambia el funcionamiento o una decisión.
7. Commit en español y publicar:
   ```sh
   git add -A && git commit -F mensaje.txt
   git fetch -q origin main && git rebase -q origin/main && git -c push.negotiate=true push -q origin main
   ```
   GitHub Pages publica en uno o dos minutos. El service worker sirve primero de la red, así que basta recargar.
8. Contar a Carlos: qué cambió, cómo comprobarlo paso a paso (menús exactos), limitaciones; adjuntar capturas.

## Mensajes de commit

Primera línea con el resumen en español; después viñetas con lo importante; al final las líneas de atribución que indique la sesión. Ejemplo:

```text
Ánimo del día: ventana a partir de una hora, nota corta y ajustes

- Es lo único que se anota en la app: …
- Si el día anterior quedó sin anotar, pregunta primero por ese; …
```

## Puntos delicados

- **Fechas**: todo en días locales `AAAA-MM-DD` con las utilidades de la app; el día de Habitica se calcula aparte (`habDayOf`, `openDayAt`, `closedDayAt`).
- **Estado**: añadir un campo nuevo = valor por defecto en `defaultState` + saneado en `normalizeState` (+ `syncPart` y `mergeStates` si se sincroniza, con lápida en `deleted` si se puede borrar).
- **Habitica**: un campo nuevo del usuario hay que pedirlo en `userFields`; los datos de la instantánea van en `habSnap` (para verlos sin conexión). Nada de escribir en Habitica.
- **Catálogo**: si se necesita algo nuevo de `/content`, añadirlo en `habLoadNames` y exigirlo en la condición de caché para que se vuelva a descargar.
- **Texto de Habitica** (títulos, notas, nombres, chat): siempre por `mdPlain` / `mdFrag` / `mdEl` o `textContent`; nunca `innerHTML`.
- **Pruebas que dependen de la hora**: el ánimo se abre solo a partir de las 20:00 si hay estado de días anteriores; las pruebas existentes arrancan con estado nuevo a las 11:00 de Madrid.
- **Service worker**: si se cambia `sw.js`, subir `CACHE`.
- **CSP**: nada de `eval`, `new Function`, `setTimeout('texto')`, `onclick=` ni scripts de otras webs; un dominio nuevo se añade a la etiqueta CSP. En las pruebas, `wait_for_function` con función flecha (`"() => (…)"`) y sin `eval()` dentro de `evaluate`, porque la CSP los bloquea.
- **Móvil**: la barra superior se oculta; la alerta de vida y la cabecera de página son pegajosas (`--alert-h`).

## Herramientas útiles en la sesión

- Servidor local: `python3 -m http.server 8765` en la raíz del repositorio.
- Capturas: las pruebas guardan PNG en `$SHOTS` (por defecto `/tmp/habitos_capturas`); enviarlas a Carlos con la herramienta de archivos.
- Datos reales de Habitica para comprobar fórmulas: el código está en https://github.com/HabitRPG/habitica (`website/common/script/...`; se puede descargar desde `raw.githubusercontent.com`).
- Maquetas anteriores: lienzo https://claude.ai/artifact/FwEBWvGPfcPM6HUihSHL6u (Equipamiento, Personaje, Batalla; ya desarrolladas).
