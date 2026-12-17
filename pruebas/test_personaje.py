"""Personaje (atributos, habilidades, equipo) y Misión (batalla) con un Habitica simulado."""
import json, datetime as dt, copy
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"
G = {}
def gear(k, name, typ, klass="armoire", two=False, value=100, **s): G[k] = dict(text=name, type=typ, klass=klass, twoHanded=two, value=value, key=k, str=s.get("str", 0), int=s.get("int", 0), con=s.get("con", 0), per=s.get("per", 0))
for t in ["weapon", "shield", "armor", "head", "eyewear", "headAccessory", "body", "back"]: gear(f"{t}_base_0", "Nada", t, klass="base", value=0)
gear("weapon_wizard_3", "Bastón de Hierro", "weapon", "wizard", True, 80, int=9, per=3)
gear("weapon_wizard_4", "Bastón de Latón", "weapon", "wizard", True, 120, int=12, per=5)
gear("weapon_wizard_5", "Bastón del Archimago", "weapon", "wizard", True, 160, int=15, per=7)
gear("armor_wizard_2", "Túnica de Hechicero", "armor", "wizard", value=45, int=4)
gear("armor_wizard_3", "Túnica de Misterios", "armor", "wizard", value=65, int=6)
gear("head_wizard_2", "Sombrero Cónico", "head", "wizard", value=25, per=3)
gear("head_wizard_3", "Sombrero de Astrólogo", "head", "wizard", value=40, per=5)
gear("weapon_armoire_forestFungusStaff", "Bastón de Hongo de Bosque", "weapon", int=8, per=9)
gear("shield_armoire_softYellowPillow", "Almohada Amarillo Suave", "shield", int=9, per=9)
gear("armor_armoire_jesterCostume", "Disfraz de bufón", "armor", int=15)
gear("armor_armoire_lamplightersGreatcoat", "Gabán de Farolero", "armor", per=14)
gear("head_armoire_blackCat", "Sombrero de Gato Negro", "head", int=9, per=9)
gear("head_armoire_greenFloppy", "Sombrero verde caído", "head", int=8, per=8, con=8)
gear("eyewear_armoire_goofyGlasses", "Gafas ridículas", "eyewear", per=10)
gear("eyewear_armoire_tragedyMask", "Máscara de la Tragedia Melpómene", "eyewear", int=10)
gear("headAccessory_armoire_comicalArrow", "Flecha Cómica", "headAccessory", str=10)
gear("body_armoire_lifeguardWhistle", "Silbato de socorrista", "body", int=12)
gear("body_armoire_cozyScarf", "Bufanda Cómoda", "body", con=5, per=5)
gear("back_armoire_harpsichord", "Clavicémbalo", "back", int=6, per=6)
CONTENT["gear"] = {"flat": G}
CONTENT["spells"] = {"wizard": {"fireball": {"text": "Estallido de llamas", "mana": 10, "lvl": 11, "notes": "x"}, "mpheal": {"text": "Corriente etérea", "mana": 30, "lvl": 12, "notes": "x"},
                                "earth": {"text": "Terremoto", "mana": 35, "lvl": 13, "notes": "x"}, "frost": {"text": "Frío escalofriante", "mana": 40, "lvl": 14, "notes": "x"}},
                     "warrior": {}, "rogue": {}, "healer": {}}
CONTENT["quests"]["vice3"]["boss"]["str"] = 2.5
u = W["user"]
owned = [k for k in G if not k.startswith(("weapon_wizard_4", "weapon_wizard_5", "armor_wizard_3", "head_wizard_3"))]
u["items"]["gear"] = {"owned": {k: True for k in owned}, "equipped": {"weapon": "weapon_wizard_3", "armor": "armor_wizard_2", "head": "head_wizard_2", "eyewear": "eyewear_armoire_goofyGlasses", "shield": "shield_base_0", "back": "back_base_0"}, "costume": {}}
u["preferences"]["costume"] = False
u["stats"].update({"mp": 96, "maxMP": 128, "str": 0, "int": 9, "con": 3, "per": 5, "points": 0, "toNextLevel": 400, "exp": 280, "buffs": {"str": 0, "int": 5, "con": 0, "per": 0, "stealth": 0, "streaks": False}})
W["party"]["quest"]["members"] = {UID: True, "u-ana": True, "u-luis": True, "u-marta": True}
MEMBERS = [{"_id": UID, "profile": {"name": "Carlos"}, "stats": {"class": "wizard", "lvl": 18, "hp": 42.3}},
           {"_id": "u-ana", "profile": {"name": "Ana"}, "stats": {"class": "wizard", "lvl": 30, "hp": 50}},
           {"_id": "u-luis", "profile": {"name": "Luis"}, "stats": {"class": "healer", "lvl": 15, "hp": 18}},
           {"_id": "u-marta", "profile": {"name": "Marta"}, "stats": {"class": "rogue", "lvl": 20, "hp": 38}}]
def msg(y, m, d, hh, typ, user=None, ud=None, bd=None):
    info = {"type": typ, "quest": "vice3"}
    if user: info["user"] = user
    if ud is not None: info["userDamage"] = str(ud)
    if bd is not None: info["bossDamage"] = str(bd)
    return {"id": f"m{y}{m}{d}{hh}{user}", "timestamp": ms(y, m, d, hh), "text": "`x`", "info": info, "uuid": "system"}
CHAT = [msg(2026, 11, 12, 8, "quest_start"), msg(2026, 11, 10, 8, "boss_damage", "Ana", 99, 0)]
for d, vals in [(16, [("Ana", 40, 0), ("Carlos", 31, 0), ("Marta", 25, 0), ("Luis", 12, 0)]), (17, [("Ana", 41, 0), ("Carlos", 33, 0), ("Marta", 28, 0), ("Luis", 14, 0)]), (18, [("Ana", 34, 0), ("Marta", 28, 0), ("Carlos", 20, 0), ("Luis", 10, 3)])]:
    for i, (n, ud, bd) in enumerate(vals): CHAT.append(msg(2026, 11, d, 6 + i, "boss_damage", n, ud, bd))
base_route = hab_route
def route2(route):
    path = route.request.url.split("/api/v3", 1)[1]
    if route.request.method == "GET" and path.startswith("/groups/party/chat"): CALLS.append(("GET", path)); return route.fulfill(status=200, headers=CORS, json={"success": True, "data": list(reversed(CHAT))})
    if route.request.method == "GET" and path.startswith("/groups/party/members"): CALLS.append(("GET", path)); return route.fulfill(status=200, headers=CORS, json={"success": True, "data": MEMBERS})
    return base_route(route)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    for mobile in (False, True):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        kw.update(dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2) if mobile else dict(viewport={"width": 1440, "height": 900}))
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", route2); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"()=>{{ localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}})); }}")
        pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        pg.evaluate(f"async()=>{{ const H={H}; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}")
        pg.wait_for_timeout(300)
        tag = "móvil" if mobile else "PC"
        def nav(name):
            if mobile:
                pg.locator(".bottom-nav button", has_text="Más").click(); pg.wait_for_timeout(200); pg.locator("dialog .menu-list button", has_text=name).click()
            else: pg.locator(".topnav").get_by_role("button", name=name).click()
            pg.wait_for_timeout(500)
        if not mobile:
            check("navegación con Personaje y Misión", pg.locator(".topnav .nav-item").all_inner_texts()[:4] == ["Panel", "Personaje", "Misión", "Establo"], pg.locator(".topnav .nav-item").all_inner_texts())
            check("llamadas al chat y a los miembros", any(c[1].startswith("/groups/party/chat") for c in CALLS) and any(c[1].startswith("/groups/party/members") for c in CALLS))
            check("solo lecturas", not posts())
        nav("Personaje")
        big = pg.locator(".st-big").all_inner_texts()
        check(f"{tag}: atributos INT 49, PER 36, CON 12, FUE 9", big == ["49", "36", "12", "9"], big)
        eff = pg.locator(".st-eff").all_inner_texts()
        check(f"{tag}: efecto de la inteligencia", "+123 % de experiencia" in eff[0] and "128 de maná" in eff[0], eff)
        sk = pg.locator(".sk").all_inner_texts()
        check(f"{tag}: cuatro habilidades con sus cifras", len(sk) == 4 and "5 de daño al jefe" in sk[0] and "+6 de inteligencia" in sk[2] and "Te llega para 9" in sk[0], sk)
        plan = pg.locator(".sk-plan").inner_text()
        check(f"{tag}: plan de maná", "Terremoto (35)" in plan and "6 Estallidos de llamas (60)" in plan and "30 de vida" in plan and "sobra 1" in plan, plan)
        bf = pg.locator(".bf-list").inner_text()
        check(f"{tag}: buff de inteligencia y rachas", "+5 de inteligencia" in bf and "Rachas sin proteger" in bf, bf)
        of = pg.locator(".offer-list").inner_text()
        check(f"{tag}: lo que da el grupo", "Ana, mago: Terremoto" in of and "Luis, sanador: Aura Protectora" in of and "Marta, pícaro: Herramientas del Oficio" in of and "Carlos" not in of, of)
        if mobile: pg.screenshot(path=f"{SHOTS}/pj_atributos_movil.png", full_page=True)
        else: pg.screenshot(path=f"{SHOTS}/pj_atributos.png", full_page=True)
        wb = pg.evaluate("()=>[...document.querySelectorAll('.st-stack')].map(s=>[...s.children].filter(x=>!x.classList.contains('p-buff')).map(x=>x.style.width))")
        pg.get_by_role("button", name="Sin buffs").click(); pg.wait_for_timeout(300)
        check(f"{tag}: sin buffs INT 44", pg.locator(".st-big").first.inner_text() == "44")
        wa = pg.evaluate("()=>[...document.querySelectorAll('.st-stack')].map(s=>[...s.children].map(x=>x.style.width))")
        check(f"{tag}: al quitar buffs las barras no cambian de escala", wb == wa, (wb, wa))
        pg.get_by_role("button", name="Con los buffs de hoy").click(); pg.wait_for_timeout(200)
        # Equipamiento
        pg.get_by_role("tab", name="Equipamiento").click(); pg.wait_for_timeout(400)
        ch = pg.locator(".gq-row.ch").count()
        check(f"{tag}: objetivo inteligencia: 6 cambios", ch == 6 and "6 cambios" in pg.locator(".card", has=pg.locator(".gq-rows")).inner_text(), ch)
        tot = pg.locator(".stat-x").first.inner_text()
        check(f"{tag}: INT 49 → 93", "49" in tot and "93" in tot and "+44" in tot, tot)
        rows = pg.locator(".gq-row.ch").all_inner_texts()
        check(f"{tag}: propuesta con Disfraz de bufón y Silbato", any("Disfraz de bufón" in r for r in rows) and any("Silbato de socorrista" in r for r in rows), rows)
        buy = pg.locator(".buy").all_inner_texts()
        check(f"{tag}: comprar Bastón de Latón mejora", "Bastón de Latón" in buy[0] and "+6 INT" in buy[0] and "+4 PER" in buy[0] and "No mejora" in buy[1], buy)
        if mobile: pg.screenshot(path=f"{SHOTS}/pj_equipo_movil.png", full_page=True)
        else: pg.screenshot(path=f"{SHOTS}/pj_equipo.png", full_page=True)
        pg.locator(".goal", has_text="Más oro").click(); pg.wait_for_timeout(300)
        rows = pg.locator(".gq-row").all_inner_texts()
        check(f"{tag}: objetivo oro: bastón de una mano y almohada", "Bastón de Hongo de Bosque" in rows[1] and "Almohada Amarillo Suave" in rows[2], rows[1:3])
        check(f"{tag}: objetivo oro: compra el sombrero", "Sombrero de Astrólogo" in pg.locator(".buy").first.inner_text())
        pg.locator(".goal", has_text="Golpear al jefe").click(); pg.wait_for_timeout(300)
        check(f"{tag}: nota de mago para el jefe", pg.locator(".gear-note").count() == 1)
        pg.locator(".goal", has_text="Más experiencia").click(); pg.wait_for_timeout(200)
        # Misión
        nav("Misión")
        st = pg.locator(".bt-stage").inner_text()
        check(f"{tag}: escenario del jefe", "Vicio, el Wyrm de las Sombras" in st and "421" in st and "1500" in st.replace(".", "") and "Tu golpe pendiente: 12,4" in st and "Día 7 de batalla" in st, st[:300])
        w0 = pg.evaluate("()=>document.querySelector('.bt-fill').style.width")
        check(f"{tag}: barra de vida al 28 %", abs(float(w0.rstrip('%')) - 420.5 / 1500 * 100) < 0.01, w0)
        mem = pg.locator(".bt-mem").inner_text()
        check(f"{tag}: quién pega más", mem.index("Ana") < mem.index("Carlos") and "115" in mem and "84" in mem and "Vida 18 de 50: vigílalo" in mem and "(tú)" in mem, mem)
        fc = pg.locator(".card", has_text="Previsión").inner_text()
        check(f"{tag}: previsión", "al día" in fc and "unos" in fc, fc)
        fd = pg.locator(".bt-feed").inner_text()
        check(f"{tag}: golpe a golpe con el ataque del jefe", "Hoy" in fd and "Ayer" in fd and "El jefe ataca: Luis" in fd and "−3 de vida a todos" in fd and "−99" not in fd, fd[:300])
        if mobile: pg.screenshot(path=f"{SHOTS}/mision_movil.png", full_page=True)
        else: pg.screenshot(path=f"{SHOTS}/mision.png", full_page=True)
        pg.locator(".bt-go", has_text="Ver tu golpe").click(); pg.wait_for_timeout(1700)
        w1 = pg.evaluate("()=>document.querySelector('.bt-fill').style.width")
        check(f"{tag}: el golpe baja la barra", abs(float(w1.rstrip('%')) - (420.5 - 12.4) / 1500 * 100) < 0.01 and "409" in pg.locator(".bt-hp-num").inner_text(), w1)
        if not mobile: pg.locator(".bt-stage").screenshot(path=f"{SHOTS}/mision_golpe.png")
        pg.locator(".bt-go", has_text="Volver a ahora").click(); pg.wait_for_timeout(300)
        check(f"{tag}: volver a ahora", "421" in pg.locator(".bt-hp-num").inner_text())
        # Panel: enlaces
        if mobile: pg.locator(".bottom-nav button", has_text="Panel").click()
        else: pg.locator(".topnav").get_by_role("button", name="Panel").click()
        pg.wait_for_timeout(300)
        pg.locator(".hero-go").click(); pg.wait_for_timeout(300)
        check(f"{tag}: del panel al personaje", pg.locator("h1.page-title").inner_text() == "Personaje")
        # Recargar en Misión: se recuerda la vista y funciona sin conexión con lo guardado
        nav("Misión"); pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)"); pg.wait_for_timeout(500)
        check(f"{tag}: recarga en Misión", pg.locator("h1.page-title").inner_text() == "Misión" and pg.locator(".bt-feed .bt-ev").count() >= 8)
        check(f"{tag}: sin errores", not errs, errs)
        ctx.close()
for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:400]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
