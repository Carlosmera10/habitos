"""Establo: qué mascotas pueden ser montura con la comida que tienes (mágicas, favoritas, mezcla) y cómo se presenta."""
import json, datetime as dt
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"
MAGIC = ["RoyalPurple", "Shimmer", "Ghost", "Rainbow", "Glass", "Aurora"]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        if mobile: kw.update(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("window.__habitos && window.__habitos.state")
        return ctx, pg
    ctx, pg = new()
    si = lambda it: pg.evaluate(f"it=>{{ const s={H}.stableInfo(it); return {{ready:s.mountable.map(g=>[g.key,g.mode,g.plan]),grow:s.growing.map(g=>[g.key,g.canMount,g.have]),mounted:s.mounted.map(g=>g.key),magicN:s.magicN,used:s.foodUsed,left:s.foodLeftN}}; }}", it)
    ready = lambda r: {k: (m, dict(pl)) for k, m, pl in r["ready"]}

    # 1. Todas las mágicas recién nacidas (5) con comida de sobra: todas a montura, 9 piezas cada una
    pets = {f"Dragon-{m}": 5 for m in MAGIC}
    r = si({"pets": pets, "mounts": {}, "food": {"Meat": 30, "Milk": 30}})
    check("mágicas con comida de sobra: todas", len(r["ready"]) == 6 and all(sum(pl.values()) == 9 and m == "any" for m, pl in ready(r).values()) and r["used"] == 54 and r["left"] == 6, r)
    # 2. Las que ya tienen montura no se pueden alimentar (Habitica: «Ya tienes esa montura»)
    r = si({"pets": pets, "mounts": {f"Dragon-{m}": True for m in MAGIC[:4]}, "food": {"Meat": 30}})
    check("con montura: fuera y contadas aparte", len(r["ready"]) == 2 and len(r["mounted"]) == 4 and r["magicN"] == {"growing": 2, "ready": 2, "mounted": 4}, r)
    # 3. Las mágicas no se comen la favorita de una normal que la necesita
    r = si({"pets": {"Dragon-RoyalPurple": 5, "Fox-Red": 5}, "mounts": {}, "food": {"Strawberry": 9, "Meat": 9}})
    d = ready(r)
    check("normal con su favorita y mágica con la otra", d.get("Fox-Red") == ("fav", {"Strawberry": 9}) and d.get("Dragon-RoyalPurple") == ("any", {"Meat": 9}), r)
    st = pg.evaluate(f"it=>{H}.stableInfo(it).mountable.map(g=>[g.key,g.steals])", {"pets": {"Dragon-RoyalPurple": 5, "Fox-Red": 5, "Wolf-Red": 5}, "mounts": {}, "food": {"Strawberry": 15, "Meat": 3}})
    st = dict((k, v) for k, v in st)
    check("aviso: la mágica quita 6 fresas al lobo que espera", st.get("Fox-Red") == [] and st.get("Dragon-RoyalPurple") == [{"food": "Strawberry", "n": 6, "pets": ["Wolf-Red"]}], st)
    # 3b. Aunque la mágica necesite menos, primero come lo que nadie quiere
    r = si({"pets": {"Dragon-RoyalPurple": 45, "Fox-Red": 5}, "mounts": {}, "food": {"Strawberry": 9, "Meat": 1}})
    d = ready(r)
    check("la mágica con poca necesidad no roba la fresa", d.get("Dragon-RoyalPurple") == ("any", {"Meat": 1}) and d.get("Fox-Red") == ("fav", {"Strawberry": 9}), r)
    # 3c. Una normal a la que no le llega su favorita no bloquea: la mágica usa su fresa si no hay otra
    r = si({"pets": {"Dragon-RoyalPurple": 5, "Fox-Red": 5}, "mounts": {}, "food": {"Strawberry": 9}})
    d = ready(r)
    check("si solo hay fresa, la normal la usa primero", d.get("Fox-Red") == ("fav", {"Strawberry": 9}) and "Dragon-RoyalPurple" not in d, r)
    # 4. Normal sin favoritas suficientes: completa con otra comida a +2 (5 + 2×5 + 2×18 = 51 ≥ 50)
    r = si({"pets": {"Fox-Red": 5}, "mounts": {}, "food": {"Strawberry": 2, "Meat": 30}})
    d = ready(r)
    check("normal: favorita +5 y otra comida +2", d.get("Fox-Red") == ("mix", {"Strawberry": 2, "Meat": 18}), r)
    r = si({"pets": {"Fox-Red": 5}, "mounts": {}, "food": {"Strawberry": 2, "Meat": 17}})
    check("normal: si no llega ni mezclando, espera", not r["ready"] and r["grow"][0][2] == 2, r)
    # 5. Raras y especiales no comen; las mágicas con huevo de misión no existen
    r = si({"pets": {"Dragon-Veggie": 5, "Wolf-Veteran": 5, "BearCub-Polar": 5, "Fox-Veteran": 5, "Dragon-Hydra": 5, "Cactus-Veteran": 5}, "mounts": {}, "food": {"Meat": 50}})
    check("raras y especiales no comen", not r["grow"] and not r["ready"], r)
    # 6. Sillas: no se cuentan como comida
    r = si({"pets": {"Dragon-Ghost": 5}, "mounts": {}, "food": {"Saddle": 3, "Meat": 2}})
    check("la silla no es comida", not r["ready"] and r["grow"][0][2] == 2, r)
    check("sin errores (cálculo)", not pg.errs, pg.errs)
    ctx.close()

    # 7. Presentación en el Establo, con un establo de muchas mágicas
    W["user"]["items"]["pets"] = dict({f"{e}-{m}": 5 for e in ["Dragon", "Wolf"] for m in MAGIC}, **{"Fox-Red": 20, "Gryphon-Base": 45})
    W["user"]["items"]["mounts"] = {f"Wolf-{m}": True for m in MAGIC}
    W["user"]["items"]["food"] = {"Meat": 1, "Strawberry": 3, "Cake_Red": 2, "Milk": 30, "Honey": 5, "Saddle": 1}
    for mobile in (False, True):
        ctx, pg = new(mobile)
        pg.evaluate(f"localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}}))")
        pg.reload(); pg.wait_for_function("window.__habitos && window.__habitos.state")
        pg.wait_for_timeout(1500); pg.wait_for_function(f"!{H}.habRt.busy", timeout=20000)
        pg.evaluate(f"{H}.habSync({{force:true}})"); pg.wait_for_timeout(1500); pg.wait_for_function(f"!{H}.habRt.busy", timeout=20000)
        if mobile: pg.locator(".bottom-nav").get_by_role("button", name="Establo").click()
        else: pg.locator(".topnav").get_by_role("button", name="Establo").click()
        pg.wait_for_timeout(500)
        tag = "móvil" if mobile else "PC"
        c0 = pg.locator(".card", has_text="Listas para ser montura")
        t = c0.inner_text()
        # 41 piezas: Grifo 1 carne; mágicas 36 (4 × 9, leche y miel); quedan 3 fresas + 2 pasteles para el zorro (le faltan 6)
        check(f"{tag}: listas 5 (1 normal y 4 mágicas)", "Listas para ser montura (5)" in t and c0.locator(".feed.ready").count() == 5, t[:600])
        check(f"{tag}: resumen de la comida", "pueden crecer" in t and "41\npiezas de comida" in t and "37 para las listas · sobran 4" in t, t[:900])
        check(f"{tag}: mágicas que esperan", "2 mágicas esperan comida: necesitan 18 en total y te quedan 4" in t, t[:900])
        check(f"{tag}: ya son montura, aparte", "Ya tienes su montura (6)" in t and "6 mágicas" in t and "Ya tienes esa montura" in t, t)
        check(f"{tag}: la mágica dice qué darle", "dale 9 de Leche" in t and "faltan 9 comidas, la que sea" in t and "comidas favoritas" not in t, t[:1500])
        check(f"{tag}: sillas", "silla de montar mágica" in t, t)
        i1, i2 = t.find("Con su comida favorita (1)"), t.find("Les vale cualquier comida (mágicas) (4)")
        check(f"{tag}: primero las de comida favorita y debajo las mágicas", 0 < i1 < i2 and t.find("Grifo (Base)") < i2 < t.find("Dragón"), (i1, i2))
        check(f"{tag}: la mágica que usa fresa avisa", c0.locator(".feed.ready .chip.warn").count() == 1 and "Quita la favorita a Zorro (Roja): 1 de Fresa" in t and "las que llevan" not in t and "la que lleva aviso" in t, t[:2500])
        inv = pg.locator(".card", has_text="Tu comida").inner_text()
        check(f"{tag}: la comida avisa de las mágicas", "Cualquier comida vale para tus 6 mascotas mágicas que crecen" in inv, inv[:300])
        check(f"{tag}: sin desbordamiento", pg.evaluate("document.documentElement.scrollWidth") <= (390 if mobile else 1440), pg.evaluate("document.documentElement.scrollWidth"))
        c0.locator("details.grp summary").click(); pg.wait_for_timeout(200)
        check(f"{tag}: al desplegar, las que ya son montura", c0.locator(".inv").count() == 6 and "Mágica · ya es montura" in c0.inner_text())
        pg.screenshot(path=f"{SHOTS}/monturas_{'movil' if mobile else 'pc'}.png", full_page=True)
        check(f"{tag}: sin escrituras en Habitica", not posts(), posts())
        check(f"{tag}: sin errores", not pg.errs, pg.errs)
        ctx.close()
    b.close()
ok = sum(1 for r in results if r[0])
for r in results:
    if not r[0]: print("FALLO:", r[1], "→", str(r[2])[:600])
print(f"{ok}/{len(results)} correctas")
