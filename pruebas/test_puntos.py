"""Punto de atributo sin asignar: aviso destacado arriba del Panel y de Personaje, etiqueta en la tarjeta del personaje y punto en la navegación."""
import json, datetime as dt
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_personaje.py")).read()
exec(src[:src.index("\nwith sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"

def sync(pg):
    pg.evaluate(f"async()=>{{ const H={H}; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}")
    pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for mobile in (False, True):
        u["stats"]["points"] = 0
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        kw.update(dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2) if mobile else dict(viewport={"width": 1440, "height": 900}))
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", route2); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"()=>{{ localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}})); }}")
        pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        sync(pg)
        tag = "móvil" if mobile else "PC"
        def nav(name):
            if mobile:
                pg.locator(".bottom-nav button", has_text="Más").click(); pg.wait_for_timeout(200); pg.locator("dialog .menu-list button", has_text=name).click()
            else: pg.locator(".topnav").get_by_role("button", name=name).click()
            pg.wait_for_timeout(400)
        # Sin puntos: nada destacado
        check(f"{tag}: sin puntos, sin aviso en el Panel", pg.locator(".pts-alert").count() == 0 and pg.locator(".hab-pts").count() == 0)
        check(f"{tag}: sin puntos, sin punto en la navegación", pg.locator(".nav-dot").count() == 0)
        nav("Personaje")
        check(f"{tag}: sin puntos, sin aviso en Personaje", pg.locator(".pts-alert").count() == 0)
        check(f"{tag}: sin puntos, la tarjeta de abajo explica cuándo llega", "No tienes puntos sin asignar" in pg.locator(".card", has_text="Puntos de atributo").inner_text())
        # Dos puntos
        u["stats"]["points"] = 2
        if mobile: pg.locator(".bottom-nav button", has_text="Panel").click()
        else: pg.locator(".topnav").get_by_role("button", name="Panel").click()
        pg.wait_for_timeout(300); sync(pg)
        check(f"{tag}: gancho habPoints", pg.evaluate(f"{H}.habPoints({{stats:{{points:2}}}})") == 2)
        a = pg.locator(".pts-alert")
        check(f"{tag}: aviso en el Panel", a.count() == 1, a.count())
        txt = a.inner_text() if a.count() else ""
        check(f"{tag}: texto del aviso", "2 puntos de atributo para asignar" in txt and "ponlos en inteligencia" in txt and "Estadísticas" in txt, txt)
        # Arriba del todo: justo después de la cabecera, antes de la tarjeta del personaje
        order = pg.evaluate("()=>{ const v=document.querySelector('.pts-alert').parentElement; const k=[...v.children]; return [k.indexOf(document.querySelector('.pts-alert')), k.indexOf(document.querySelector('.page-head')), k.indexOf(document.querySelector('.hab-grid'))]; }")
        check(f"{tag}: el aviso va justo debajo de la cabecera", order[0] == order[1] + 1 and order[0] < order[2], order)
        box = a.bounding_box()
        check(f"{tag}: el aviso se ve sin desplazar", box and box["y"] + box["height"] <= (844 if mobile else 900), box)
        check(f"{tag}: borde dorado", pg.evaluate("()=>getComputedStyle(document.querySelector('.pts-alert')).borderTopWidth") == "2px")
        chip = pg.locator(".hab-hero .hab-pts")
        check(f"{tag}: etiqueta en la tarjeta del personaje", chip.count() == 1 and chip.inner_text().strip() == "2 puntos", chip.count())
        if mobile:
            check(f"{tag}: punto en «Más»", pg.locator(".bottom-nav button", has_text="Más").locator(".nav-dot").count() == 1)
            pg.locator(".bottom-nav button", has_text="Más").click(); pg.wait_for_timeout(200)
            check(f"{tag}: «Personaje» del menú Más con los puntos", "2 puntos" in pg.locator("dialog .menu-list button", has_text="Personaje").inner_text())
            pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        else:
            pj = pg.locator(".topnav .nav-item[data-v=character]")
            check(f"{tag}: punto en «Personaje»", pj.locator(".nav-dot").count() == 1 and "2 puntos sin asignar" in (pj.get_attribute("aria-label") or ""))
            check(f"{tag}: la navegación sigue igual", pg.locator(".topnav .nav-item").all_inner_texts()[:4] == ["Panel", "Personaje", "Misión", "Establo"], pg.locator(".topnav .nav-item").all_inner_texts())
        pg.screenshot(path=f"{SHOTS}/puntos_panel{'_movil' if mobile else ''}.png")
        # Ir a Personaje desde el aviso
        a.locator(".pts-go").click(); pg.wait_for_timeout(400)
        check(f"{tag}: «Ver atributos» lleva a Personaje", pg.locator("h1.page-title").inner_text() == "Personaje")
        a = pg.locator(".pts-alert")
        check(f"{tag}: aviso en Personaje, sin botón", a.count() == 1 and a.locator(".pts-go").count() == 0)
        order = pg.evaluate("()=>{ const k=[...document.querySelector('.pts-alert').parentElement.children]; return [k.indexOf(document.querySelector('.pts-alert')), k.indexOf(document.querySelector('.char-tabs'))]; }")
        check(f"{tag}: en Personaje, encima de las pestañas", order[0] + 1 == order[1], order)
        check(f"{tag}: la tarjeta de abajo remite al aviso", "el aviso está arriba" in pg.locator(".card", has_text="Puntos de atributo").inner_text())
        pg.get_by_role("tab", name="Equipamiento").click(); pg.wait_for_timeout(300)
        check(f"{tag}: el aviso sigue en Equipamiento", pg.locator(".pts-alert").count() == 1)
        pg.get_by_role("tab", name="Atributos y habilidades").click(); pg.wait_for_timeout(300)
        pg.screenshot(path=f"{SHOTS}/puntos_personaje{'_movil' if mobile else ''}.png")
        # Un punto y objetivo oro: singular y percepción
        u["stats"]["points"] = 1
        pg.get_by_role("tab", name="Equipamiento").click(); pg.wait_for_timeout(300)
        pg.locator(".goal", has_text="Más oro").click(); pg.wait_for_timeout(300)
        sync(pg)
        txt = pg.locator(".pts-alert").inner_text()
        check(f"{tag}: un punto en singular", "un punto de atributo para asignar" in txt and "ponlo en percepción" in txt, txt)
        pg.locator(".goal", has_text="Más experiencia").click(); pg.wait_for_timeout(200)
        # Oscuro
        pg.evaluate("document.documentElement.dataset.theme='dark'")
        if mobile: pg.locator(".bottom-nav button", has_text="Panel").click()
        else: pg.locator(".topnav").get_by_role("button", name="Panel").click()
        pg.wait_for_timeout(300)
        pg.screenshot(path=f"{SHOTS}/puntos_panel_oscuro{'_movil' if mobile else ''}.png")
        # Asignado en Habitica: desaparece todo
        u["stats"]["points"] = 0; sync(pg)
        check(f"{tag}: al asignarlo desaparece el aviso", pg.locator(".pts-alert").count() == 0 and pg.locator(".nav-dot").count() == 0 and pg.locator(".hab-hero .hab-pts").count() == 0, [pg.locator(x).count() for x in (".pts-alert", ".nav-dot", ".hab-hero .hab-pts")])
        check(f"{tag}: solo lecturas", not posts())
        check(f"{tag}: sin errores", not errs, errs)
        ctx.close()
for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:400]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
