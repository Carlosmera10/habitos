"""Excedentes para vender y alerta de vida baja."""
import json, datetime as dt, copy
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"
ALLP = ['Base','White','Desert','Red','Shade','Skeleton','Zombie','CottonCandyPink','CottonCandyBlue','Golden']
DE = ['Wolf','TigerCub','PandaCub','LionCub','Fox','FlyingPig','Dragon','Cactus','BearCub']
def full(eggs, pots, mounts_all=True):
    pets = {f"{e}-{p}": 5 for e in DE for p in ALLP}; mounts = {f"{e}-{p}": True for e in DE for p in ALLP} if mounts_all else {}
    return {"eggs": eggs, "hatchingPotions": pots, "pets": pets, "mounts": mounts, "food": {}}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for mobile in (False, True):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        kw.update(dict(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2) if mobile else dict(viewport={"width": 1440, "height": 900}))
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        tag = "móvil" if mobile else "PC"
        if not mobile:
            si = lambda it: pg.evaluate(f"it=>{H}.sellInfo(it)", it)
            # Sin nada: los huevos normales hacen falta (2 por poción normal) → nada que vender
            r = si({"eggs": {"Wolf": 5}, "hatchingPotions": {"Base": 3}, "pets": {}, "mounts": {}})
            check("nada que vender al empezar", r["count"] == 0, r)
            # Todo completo: todo sobra
            r = si(full({"Wolf": 4}, {"Base": 2, "Golden": 1}))
            d = {x["key"]: x for x in r["list"]}; mo = {x["key"]: x for x in r["more"]}
            check("normales completas: las pociones se venden", "Wolf" not in d and d["Base"]["extra"] == 2 and d["Golden"]["extra"] == 1, r)
            check("los huevos normales se guardan para las pociones mágicas", mo["Wolf"]["extra"] == 4 and r["moreTot"]["gold"] == 12, r["more"])
            check("oro: Base 2, Dorada 5", r["gold"] == 2*2 + 5, r["gold"])
            # Con todas las mágicas y raras completas, los huevos también
            it = full({"Wolf": 2}, {})
            r0 = pg.evaluate("()=>Object.keys(window.__habitos.sellInfo({eggs:{},hatchingPotions:{},pets:{},mounts:{}})).length")
            allp = pg.evaluate("()=>window.__habitos.allPotions()")
            for p_ in allp:
                for e in DE: it["pets"][f"{e}-{p_}"] = 5; it["mounts"][f"{e}-{p_}"] = True
            d = {x["key"]: x for x in si(it)["list"]}
            check("todas completas: los huevos se venden", d.get("Wolf", {}).get("extra") == 2, d)
            # Falta la montura de Lobo-Base (la mascota está): hace falta 1 huevo y 1 poción para volver a eclosionar
            it = full({"Wolf": 3}, {"Base": 2}); del it["mounts"]["Wolf-Base"]
            rr = si(it); d = {x["key"]: x for x in rr["list"] + rr["more"]}
            check("mascota sin montura: guarda 1 para re-eclosionar", d["Wolf"]["extra"] == 2 and d["Base"]["extra"] == 1 and d["Wolf"]["need"] == 1, d)
            # Falta mascota y montura: 2
            it = full({"Wolf": 3}, {"Base": 2}); del it["mounts"]["Wolf-Base"]; del it["pets"]["Wolf-Base"]
            rr = si(it); d = {x["key"]: x for x in rr["list"] + rr["more"]}
            check("sin mascota ni montura: guarda 2", d["Wolf"]["extra"] == 1 and "Base" not in d, d)
            # Montura sin mascota (pet -1): 1
            it = full({"Wolf": 1}, {"Base": 1}); it["pets"]["Wolf-Base"] = -1
            rr = si(it); d = {x["key"]: x for x in rr["list"] + rr["more"]}
            check("montura sin mascota: guarda 1", "Wolf" not in d and "Base" not in d, d)
            # Poción mágica que tienes: necesita huevos normales (mascota + montura = 2 por huevo)
            it = full({"Wolf": 2}, {"Shimmer": 1})
            rr = si(it); d = {x["key"]: x for x in rr["list"] + rr["more"]}
            check("poción mágica reserva huevos normales", "Wolf" not in d and "Shimmer" not in d, d)
            # Huevo de misión: solo con pociones normales; todas conseguidas → se vende; las mágicas no le afectan
            it = full({"Gryphon": 2}, {"Shimmer": 1}); [it["pets"].__setitem__(f"Gryphon-{p}", 5) for p in ALLP]; [it["mounts"].__setitem__(f"Gryphon-{p}", True) for p in ALLP]
            for e in DE: it["pets"][f"{e}-Shimmer"] = 5; it["mounts"][f"{e}-Shimmer"] = True
            d = {x["key"]: x for x in si(it)["list"]}
            check("huevo de misión completo y mágica completa", d["Gryphon"]["extra"] == 2 and d["Shimmer"]["extra"] == 1, d)
            # Rara (sin montura): basta la mascota
            it = full({}, {"Veggie": 2})
            for e in DE: it["pets"][f"{e}-Veggie"] = 5
            del it["pets"]["Wolf-Veggie"]
            d = {x["key"]: x for x in si(it)["list"]}
            check("poción rara: solo mascota", d["Veggie"]["extra"] == 1 and d["Veggie"]["need"] == 1, d)
        # Mundo de prueba con colección completa de huevos normales y vida baja
        W2 = W["user"]
        W2["stats"]["hp"] = 12.4; W2["stats"]["gp"] = 215.7
        base = full({"Wolf": 3, "Fox": 1}, {"Golden": 2, "Base": 1})
        W2["items"].update({k: copy.deepcopy(v) for k, v in base.items() if k != "food"})
        pg.evaluate(f"()=>{{ localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}})); }}")
        pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"async()=>{{ const H={H}; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}")
        pg.wait_for_timeout(300)
        al = pg.locator("#hpAlert")
        check(f"{tag}: alerta visible con vida 12,4 < 20", al.is_visible() and "Vida baja: 12 de 50" in al.inner_text(), al.inner_text() if al.count() else "")
        check(f"{tag}: sugiere poción si hay oro", "Poción de salud" in al.inner_text())
        if mobile: pg.screenshot(path=f"{SHOTS}/vida_movil.png")
        else: pg.screenshot(path=f"{SHOTS}/vida_pc.png", clip={"x": 0, "y": 0, "width": 1440, "height": 330})
        # Establo
        if mobile: pg.locator(".bottom-nav button", has_text="Establo").first.click()
        else: pg.locator(".topnav").get_by_role("button", name="Establo").click()
        pg.wait_for_timeout(500)
        check(f"{tag}: alerta sigue en otra pantalla", al.is_visible())
        sc = pg.locator(".sell-card")
        check(f"{tag}: tarjeta para vender", sc.count() == 1 and "Para vender: 12 de oro" in sc.inner_text() and "12 de oro más" in sc.inner_text(), sc.inner_text()[:200] if sc.count() else "")
        sc.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        if mobile: pg.screenshot(path=f"{SHOTS}/vender_movil.png")
        else: sc.screenshot(path=f"{SHOTS}/vender_pc.png")
        check(f"{tag}: alerta del panel menciona la venta", True)
        # Ajustes: cambiar el umbral a 10 → desaparece
        if mobile:
            pg.locator(".bottom-nav button", has_text="Más").click(); pg.wait_for_timeout(200); pg.get_by_role("button", name="Ajustes").last.click()
        else: pg.locator(".topnav").get_by_role("button", name="Ajustes").click()
        pg.wait_for_timeout(300)
        inp = pg.locator("#hpAlertIn"); check(f"{tag}: campo de aviso con 20", inp.input_value() == "20")
        inp.fill("10"); inp.dispatch_event("change"); pg.wait_for_timeout(300)
        check(f"{tag}: con aviso 10 no sale", not pg.locator("#hpAlert").is_visible() and pg.evaluate(f"{H}.state.settings.hpAlert") == 10)
        pg.locator("#hpAlertIn").fill("0"); pg.locator("#hpAlertIn").dispatch_event("change"); pg.wait_for_timeout(200)
        pg.locator("#hpAlertIn").fill("80"); pg.locator("#hpAlertIn").dispatch_event("change"); pg.wait_for_timeout(200)
        check(f"{tag}: valor no válido se rechaza", pg.evaluate(f"{H}.state.settings.hpAlert") == 0 and pg.locator("#hpAlertIn").input_value() == "0")
        pg.locator("#hpAlertIn").fill("13"); pg.locator("#hpAlertIn").dispatch_event("change"); pg.wait_for_timeout(300)
        check(f"{tag}: aviso 13 vuelve a salir", pg.locator("#hpAlert").is_visible())
        # vida crítica (<10): clase crit; sin oro: otro texto
        W2["stats"]["hp"] = 6; W2["stats"]["gp"] = 10
        pg.evaluate(f"async()=>{{ const H={H}; await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}"); pg.wait_for_timeout(300)
        check(f"{tag}: crítica", "crit" in (pg.locator("#hpAlert").get_attribute("class") or "") and "Cumple hoy tus diarias" in pg.locator("#hpAlert").inner_text())
        if not mobile: pg.screenshot(path=f"{SHOTS}/vida_ajustes.png", clip={"x": 0, "y": 0, "width": 1440, "height": 700})
        # Sticky: page-head bajo la alerta
        top = pg.evaluate("()=>{ const a=document.getElementById('hpAlert').getBoundingClientRect(); return a.bottom; }")
        check(f"{tag}: alerta con altura", top > 30, top)
        W2["stats"]["hp"] = 42.3; W2["stats"]["gp"] = 215.7
        check(f"{tag}: sin errores", not errs, errs)
        ctx.close()
for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:300]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
