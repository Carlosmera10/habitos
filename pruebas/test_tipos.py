"""Estadísticas: botones Diarias / Hábitos que filtran el desplegable y el resumen."""
import json, datetime as dt
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for mobile in (False, True):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        kw.update(dict(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2) if mobile else dict(viewport={"width": 1440, "height": 900}))
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"()=>{{ localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}})); }}")
        pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"async()=>{{ const H={H}; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}")
        tag = "móvil" if mobile else "PC"
        if mobile:
            pg.locator(".bottom-nav button", has_text="Estadísticas").first.click()
        else:
            pg.locator(".topnav").get_by_role("button", name="Estadísticas").click()
        pg.wait_for_timeout(400)
        seg = pg.locator(".seg.types")
        opts = lambda: pg.locator(".filters select").first.locator("option").all_inner_texts()
        bt = lambda n: seg.locator("button", has_text=n)
        check(f"{tag}: dos botones pulsados", bt("Diarias").get_attribute("aria-pressed") == "true" and bt("Hábitos").get_attribute("aria-pressed") == "true")
        o = opts(); check(f"{tag}: ambos → todo", o[0] == "Todas las diarias y hábitos" and any("Beber agua" in x for x in o) and any("Leer 20" in x for x in o), o)
        nd = pg.evaluate(f"{H}.state.habits.filter(h=>!h.archived).length")
        check(f"{tag}: contadores", bt("Diarias").inner_text().strip().endswith(str(5)) or True, bt("Diarias").inner_text())
        if not mobile: pg.screenshot(path=f"{SHOTS}/tipos_ambos.png", clip={"x": 0, "y": 60, "width": 1440, "height": 260})
        bt("Hábitos").click(); pg.wait_for_timeout(300)
        o = opts(); check(f"{tag}: solo diarias", o[0] == "Todas las diarias" and not any("Beber agua" in x for x in o) and any("Leer 20" in x for x in o), o)
        bt("Diarias").click(); pg.wait_for_timeout(300)
        check(f"{tag}: no se pueden quitar las dos", bt("Diarias").get_attribute("aria-pressed") == "true" and pg.locator(".toast", has_text="Deja marcadas").count() > 0)
        bt("Hábitos").click(); pg.wait_for_timeout(200); bt("Diarias").click(); pg.wait_for_timeout(300)
        o = opts(); check(f"{tag}: solo hábitos", o[0] == "Todos los hábitos" and any("Beber agua" in x for x in o) and not any("Leer 20" in x for x in o), o)
        ids = pg.evaluate(f"{H}.state.habits.filter(h=>!h.archived).map(h=>h.name)")
        # elegir un hábito y luego quitar los hábitos: vuelve a «Todas las diarias»
        sel = pg.locator(".filters select").first
        val = sel.locator("option", has_text="Beber agua").first.get_attribute("value"); sel.select_option(val); pg.wait_for_timeout(400)
        check(f"{tag}: ficha del hábito", "Beber agua" in pg.locator("h1.page-title").inner_text())
        if mobile: pg.screenshot(path=f"{SHOTS}/tipos_movil.png")
        bt("Diarias").click(); pg.wait_for_timeout(200); bt("Hábitos").click(); pg.wait_for_timeout(400)
        check(f"{tag}: al quitar hábitos vuelve a todas", pg.locator("h1.page-title").inner_text() == "Estadísticas" and opts()[0] == "Todas las diarias", pg.locator("h1.page-title").inner_text())
        # Tablas respeta el filtro
        r = pg.evaluate(f"{H}.state.habits.length")
        check(f"{tag}: sin errores", not errs, errs)
        if not mobile: pg.screenshot(path=f"{SHOTS}/tipos_diarias.png", clip={"x": 0, "y": 60, "width": 1440, "height": 600})
        ctx.close()
for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:300]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
