"""Service worker: uso sin conexión, solo guarda archivos propios en su caché (habitos-…) y no toca las cachés de otras apps."""
import os, re, datetime as dt
from playwright.sync_api import sync_playwright

URL = os.environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
BASE = re.sub(r"index\.html.*$", "", URL)            # http://localhost:8765/
APP = BASE + "index.html"                              # sin ?nosw: con service worker
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
SW_SRC = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sw.js"), encoding="utf-8").read()
CACHE = re.search(r'const CACHE = "([^"]+)"', SW_SRC).group(1)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    ctx = b.new_context(timezone_id="Europe/Madrid", locale="es-ES", viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    # Antes de la app: una caché antigua de Hábitos y otra de otra app del mismo dominio
    pg.goto(BASE + "README.md")
    pg.evaluate("""async()=>{ await (await caches.open('habitos-v1')).put('/viejo', new Response('viejo')); await (await caches.open('vacaciones-v1')).put('/vacaciones/x', new Response('de otra app')); }""")
    pg.goto(APP); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    pg.evaluate("navigator.serviceWorker.ready.then(()=>true)"); pg.wait_for_timeout(1500)
    pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    check("el service worker controla la página", pg.evaluate("!!navigator.serviceWorker.controller"))
    # Un archivo que no es de la app (otra página del dominio) no se guarda
    pg.goto(BASE + "README.md"); pg.goto(BASE + "pruebas/LEEME.md"); pg.goto(APP + "?x=1"); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    keys = pg.evaluate("caches.keys()")
    check(f"la caché de la app se llama {CACHE}", CACHE in keys, keys)
    check("la caché antigua de Hábitos se borra", "habitos-v1" not in keys or CACHE == "habitos-v1", keys)
    check("la caché de otra app del dominio no se toca", "vacaciones-v1" in keys, keys)
    urls = pg.evaluate(f"caches.open('{CACHE}').then(c=>c.keys()).then(rs=>rs.map(r=>r.url))")
    own = {BASE, BASE + "index.html", BASE + "app.webmanifest", BASE + "icon-192.png", BASE + "icon-512.png"}
    check("en la caché solo hay archivos propios de la app", set(urls) <= own and BASE + "index.html" in urls, sorted(urls))
    check("sin «?…» guardados aparte", not [u for u in urls if "?" in u], urls)
    # Sin conexión
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)", timeout=15000)
    check("sin conexión: la app abre", pg.locator("h1").first.inner_text() != "")
    pg.goto(BASE); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)", timeout=15000)
    check("sin conexión: también desde la carpeta (icono instalado)", True)
    pg.goto(APP + "?nosw&otra=1"); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)", timeout=15000)
    check("sin conexión: con parámetros en la dirección", True)
    pg.screenshot(path=os.environ.get("SHOTS", "/tmp/habitos_capturas") + "/sin_conexion_movil.png")
    try: pg.goto(BASE + "pruebas/csp.py"); r = pg.locator("body").inner_text()[:60]   # otra página del dominio, nunca visitada
    except Exception as e: r = "falla"
    check("sin conexión: otra página del dominio no se sirve con la app guardada", r == "falla" or "Hábitos" not in r, r)
    ctx.set_offline(False)
    check("sin errores de JavaScript", not errs, errs[:3])
    ctx.close(); b.close()

for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:300]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
