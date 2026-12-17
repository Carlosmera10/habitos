"""Establo: las 4 tarjetas de arriba llevan a su sección (ratón, teclado y desde el Panel), con el foco en el título."""
import json, datetime as dt
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"
MAGIC = ["RoyalPurple", "Shimmer", "Ghost", "Rainbow", "Glass", "Aurora"]
W["user"]["items"]["pets"] = dict({f"{e}-{m}": 5 for e in ["Dragon", "Wolf"] for m in MAGIC}, **{"Fox-Red": 20, "Gryphon-Base": 45})
W["user"]["items"]["mounts"] = {f"Wolf-{m}": True for m in MAGIC}
W["user"]["items"]["food"] = {"Meat": 1, "Strawberry": 3, "Cake_Red": 2, "Milk": 30, "Honey": 5, "Saddle": 1}
SECS = [("eclosionar", "Puedes eclosionar"), ("montura", "Listas para ser montura"), ("comida", "Tu comida"), ("coleccion", "Tu colección")]
# Dónde queda la sección: su borde de arriba respecto a la cabecera pegajosa, y si el foco está en su título
POS = """sec=>{ const t=document.getElementById('st-'+sec), ph=document.querySelector('#view .page-head');
  const hb=ph.getBoundingClientRect().bottom, top=t.getBoundingClientRect().top, h=t.querySelector('h2');
  const atEnd=Math.ceil(window.scrollY+innerHeight)>=document.documentElement.scrollHeight-2;
  return {top, hb, atEnd, y:window.scrollY, focus:document.activeElement===h, view:document.querySelector('#view .page-title').textContent}; }"""
def placed(r): return r["top"] >= r["hb"] - 1 and (r["top"] <= r["hb"] + 40 or r["atEnd"])
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False, dark=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES", color_scheme="dark" if dark else "light")
        if mobile: kw.update(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}}))")
        pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.wait_for_timeout(1500); pg.wait_for_function(f"() => (!{H}.habRt.busy)", timeout=20000)
        return ctx, pg
    for mobile in (False, True):
        tag = "móvil" if mobile else "PC"
        ctx, pg = new(mobile)
        nav = pg.locator(".bottom-nav" if mobile else ".topnav")
        nav.get_by_role("button", name="Establo").click(); pg.wait_for_timeout(400)
        tiles = pg.locator(".stable-tiles .stile")
        check(f"{tag}: 4 tarjetas, cada una con su sección", tiles.count() == 4 and [tiles.nth(i).get_attribute("data-sec") for i in range(4)] == [s for s, _ in SECS], [tiles.nth(i).get_attribute("data-sec") for i in range(tiles.count())])
        for i, (sec, title) in enumerate(SECS):
            lbl = tiles.nth(i).get_attribute("aria-label") or ""
            check(f"{tag}: «{title}»: botón con nombre accesible", tiles.nth(i).evaluate("e=>e.tagName") == "BUTTON" and f"ir a «{title}» en el Establo" in lbl, lbl)
            check(f"{tag}: «{title}»: existe la sección", pg.locator(f"#st-{sec} h2").inner_text().startswith(title), pg.locator(f"#st-{sec} h2").inner_text() if pg.locator(f"#st-{sec}").count() else None)
            # Con el ratón (o el dedo)
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(150)
            (tiles.nth(i).tap() if mobile else tiles.nth(i).click()); pg.wait_for_timeout(1200)
            r = pg.evaluate(POS, sec)
            check(f"{tag}: «{title}»: al pulsar baja hasta la sección, bajo la cabecera", placed(r) and r["y"] > 0, r)
            check(f"{tag}: «{title}»: el foco pasa al título", r["focus"], r)
            if sec == "montura": pg.screenshot(path=f"{SHOTS}/tarjetas_establo_{'movil' if mobile else 'pc'}_montura.png")
            # Con el teclado: foco en la tarjeta y Enter
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(150)
            tiles.nth(i).focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(1200)
            r = pg.evaluate(POS, sec)
            check(f"{tag}: «{title}»: con Enter también", placed(r) and r["focus"], r)
        # Espacio también activa el botón
        pg.evaluate("window.scrollTo(0,0)"); tiles.nth(2).focus(); pg.keyboard.press(" "); pg.wait_for_timeout(1200)
        check(f"{tag}: con la barra espaciadora también", placed(pg.evaluate(POS, "comida")), pg.evaluate(POS, "comida"))
        # Desde el Panel: abre el Establo y baja a la sección
        nav.get_by_role("button", name="Panel").click(); pg.wait_for_timeout(400)
        pt = pg.locator(".stable-tiles .stile")
        check(f"{tag}: el Panel tiene las mismas tarjetas", pt.count() == 4, pt.count())
        (pt.nth(1).tap() if mobile else pt.nth(1).click()); pg.wait_for_timeout(1200)
        r = pg.evaluate(POS, "montura")
        check(f"{tag}: desde el Panel abre el Establo en «Listas para ser montura»", r["view"] == "Establo" and placed(r) and r["focus"], r)
        # Con movimiento reducido no hay animación de desplazamiento: llega al momento
        pg.emulate_media(reduced_motion="reduce")
        pg.evaluate("window.scrollTo(0,0)"); tiles.nth(3).click(); pg.wait_for_timeout(50)
        r = pg.evaluate(POS, "coleccion")
        check(f"{tag}: movimiento reducido: llega sin animación", placed(r), r)
        check(f"{tag}: sin desbordamiento", pg.evaluate("document.documentElement.scrollWidth") <= (390 if mobile else 1440))
        check(f"{tag}: sin escrituras en Habitica", not posts(), posts())
        check(f"{tag}: sin errores", not pg.errs, pg.errs)
        ctx.close()
    # Oscuro: el brillo de llegada se ve
    ctx, pg = new(False, dark=True)
    pg.locator(".topnav").get_by_role("button", name="Establo").click(); pg.wait_for_timeout(400)
    pg.locator(".stable-tiles .stile").nth(0).click(); pg.wait_for_timeout(500)
    check("oscuro: la sección marca la llegada", pg.evaluate("document.getElementById('st-eclosionar').classList.contains('st-target')"))
    pg.screenshot(path=f"{SHOTS}/tarjetas_establo_pc_oscuro.png")
    pg.wait_for_timeout(1500)
    check("oscuro: el brillo se quita solo", not pg.evaluate("document.getElementById('st-eclosionar').classList.contains('st-target')"))
    check("oscuro: sin errores", not pg.errs, pg.errs)
    ctx.close()
    b.close()
ok = sum(1 for r in results if r[0])
for r in results:
    if not r[0]: print("FALLO:", r[1], "→", str(r[2])[:600])
print(f"{ok}/{len(results)} correctas")
