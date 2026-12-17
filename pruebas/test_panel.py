"""Panel de Habitica: programaciones, importación automática, establo y gráficas, con un Habitica simulado."""
import sys, json, re, copy, datetime as dt
from playwright.sync_api import sync_playwright

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
UTC = dt.timezone.utc
def ms(y, m, d, hh=0, mi=0, s=0, msx=0): return int(dt.datetime(y, m, d, hh, mi, s, msx * 1000, tzinfo=UTC).timestamp() * 1000)
def iso(v): return dt.datetime.fromtimestamp(v / 1000, UTC).isoformat().replace("+00:00", "Z")

UID = "11111111-2222-3333-4444-555555555555"; TOK = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "x-api-user, x-api-key, x-client, content-type", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Expose-Headers": "X-RateLimit-Limit,X-RateLimit-Remaining,X-RateLimit-Reset,Retry-After"}

def make_world():
    crons = [ms(2026, 9, 1, 7) + i * 86400000 for i in range(0, 79)]   # 1 sep … 18 nov, 08:00 en Madrid
    assert iso(crons[-1]).startswith("2026-11-18")
    user = {"_id": UID, "profile": {"name": "Carlos"}, "lastCron": iso(crons[-1]),
            "preferences": {"dayStart": 0, "timezoneOffset": -60},
            "history": {"exp": [{"date": c, "value": 100 + i} for i, c in enumerate(crons)]},
            "party": {"_id": "p1", "quest": {"progress": {"up": 12.4, "collectedItems": 0}}},
            "stats": {"hp": 42.3, "maxHealth": 50, "exp": 120, "toNextLevel": 380, "mp": 30, "maxMP": 74, "gp": 215.7, "lvl": 18, "class": "wizard"},
            "items": {"currentPet": "Wolf-Base", "currentMount": "Fox-Red",
                      "eggs": {"Wolf": 1, "Gryphon": 2, "Fox": 0}, "hatchingPotions": {"Base": 1, "Shimmer": 1, "Veggie": 1},
                      "pets": {"Wolf-Base": -1, "Fox-Red": 20, "Gryphon-Base": 45, "Dragon-Shimmer": 40, "Cactus-Veggie": 5},
                      "mounts": {"Wolf-Base": True}, "food": {"Meat": 1, "Strawberry": 3, "Cake_Red": 2, "Saddle": 1}},
            "purchased": {"plan": {}}, "tags": [{"id": "t1", "name": "Salud"}, {"id": "t2", "name": "**Casa**"}]}
    allw = {"su": True, "m": True, "t": True, "w": True, "th": True, "f": True, "s": True}
    none = {k: False for k in allw}
    hist = [{"date": ms(2026, 6, 15), "value": 3.2}, {"date": ms(2026, 7, 1), "value": 4.1}]   # medias comprimidas
    for d in range(1, 18):
        if d in (5, 14): hist.append({"date": ms(2026, 11, d + 1, 7, 0, 0, 400), "value": 1, "isDue": True, "completed": False})
        elif d == 12: hist.append({"date": ms(2026, 11, 12, 23, 30), "value": 2, "isDue": True, "completed": True})   # 00:30 del 13, antes del cambio de día
        else: hist.append({"date": ms(2026, 11, d, 19), "value": 2, "isDue": True, "completed": True})
    hist.sort(key=lambda e: e["date"])
    d1 = {"id": "d1", "type": "daily", "text": "Leer 20 minutos", "notes": "Antes de dormir", "frequency": "weekly", "everyX": 1, "repeat": allw, "startDate": "2026-08-31T23:00:00.000Z", "completed": False, "history": hist, "value": 2, "isDue": True, "streak": 4, "priority": 1.5, "tags": ["t1"], "checklist": [{"text": "a", "completed": True}, {"text": "b", "completed": False}]}
    d2 = {"id": "d2", "type": "daily", "text": "**Revisar** presupuesto", "frequency": "monthly", "everyX": 1, "weeksOfMonth": [0], "daysOfMonth": [], "repeat": dict(none, m=True), "startDate": "2026-01-04T23:00:00.000Z", "completed": False, "isDue": False, "streak": 1, "priority": 2, "value": -12, "tags": ["t2"],
          "history": [{"date": ms(2026, 11, 2, 19), "value": 1, "isDue": True, "completed": True}]}
    d3 = {"id": "d3", "type": "daily", "text": "Correr", "frequency": "weekly", "everyX": 2, "repeat": dict(none, t=True, th=True), "startDate": "2026-11-01T23:00:00.000Z", "completed": False, "history": [], "isDue": False, "value": 0.5, "priority": 1}
    d4 = {"id": "d4", "type": "daily", "text": "Revisión médica", "frequency": "yearly", "everyX": 1, "repeat": allw, "startDate": "2025-03-13T23:00:00.000Z", "completed": False, "history": []}
    d5 = {"id": "d5", "type": "daily", "text": "En gris", "frequency": "daily", "everyX": 0, "repeat": allw, "startDate": "2026-01-01T00:00:00.000Z", "completed": False, "history": []}
    d6 = {"id": "d6", "type": "daily", "text": "Pagar *facturas* :moneybag: [banco](https://example.com/banco)", "notes": "**Antes** del día 5\n- luz\n- agua", "frequency": "monthly", "everyX": 2, "weeksOfMonth": [], "daysOfMonth": [1, 15], "repeat": allw, "startDate": "2026-09-30T22:00:00.000Z", "completed": False, "history": []}
    h1h = [{"date": ms(2026, 11, d, 10), "value": 1, "scoredUp": 3, "scoredDown": 4 if d == 15 else 1} for d in range(10, 18)] + [{"date": ms(2026, 11, 18, 8), "value": 1, "scoredUp": 1, "scoredDown": 0}]
    h1 = {"id": "h1", "type": "habit", "text": "Beber agua", "up": True, "down": True, "history": h1h, "createdAt": "2026-11-01T10:00:00.000Z"}
    h2 = {"id": "h2", "type": "habit", "text": "Comida ~~basura~~", "up": False, "down": True, "history": [{"date": ms(2026, 11, 11, 13), "value": -1, "scoredUp": 0, "scoredDown": 1}, {"date": ms(2026, 11, 16, 13), "value": -2, "scoredUp": 0, "scoredDown": 1}], "createdAt": "2026-11-01T10:00:00.000Z"}
    h1["value"] = 6.5; h2["value"] = -3; h2["tags"] = ["t1"]
    todos = [{"id": "o1", "type": "todo", "text": "Renovar el DNI", "date": "2026-11-10T23:00:00.000Z", "completed": False},
             {"id": "o2", "type": "todo", "text": "Llamar al taller", "date": "2026-11-17T23:00:00.000Z", "completed": False},
             {"id": "o3", "type": "todo", "text": "~~Ordenar~~ fotos `2025` __ya__", "completed": False}]
    return {"user": user, "dailys": [d1, d2, d3, d4, d5, d6], "habits": [h1, h2], "todos": todos, "now": ms(2026, 11, 18, 9), "fail": None,
            "party": {"_id": "p1", "name": "*Los* Constantes", "quest": {"key": "vice3", "active": True, "progress": {"hp": 420.5, "collect": {}}}}}

W = make_world(); CALLS = []
CONTENT = {"eggs": {"Wolf": {"text": "Lobo"}, "Gryphon": {"text": "Grifo"}, "Fox": {"text": "Zorro"}, "Dragon": {"text": "Dragón"}},
           "hatchingPotions": {"Base": {"text": "Base"}, "Shimmer": {"text": "Brillante"}, "Red": {"text": "Roja"}, "Veggie": {"text": "Jardín"}},
           "food": {"Meat": {"text": "Carne"}, "Strawberry": {"text": "Fresa"}, "Cake_Red": {"text": "Pastel de fresa"}},
           "quests": {"vice3": {"text": "Vicio, parte 3", "boss": {"name": "Vicio, el Wyrm de las Sombras", "hp": 1500}}}}
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c63f8cfc0f01f0005000201" "a5d2a1a40000000049454e44ae426082")
ASSETS = []
def asset_route(route):
    ASSETS.append(route.request.url.rsplit("/", 1)[1])
    if "Pet-Dragon-Shimmer" in route.request.url: return route.fulfill(status=404, body="no")
    return route.fulfill(status=200, body=PNG, headers={"Content-Type": "image/png", "Access-Control-Allow-Origin": "*"})
def task(i):
    for t in W["dailys"] + W["habits"]:
        if t["id"] == i: return t
def hab_route(route):
    req = route.request; path = req.url.split("/api/v3", 1)[1]; m = req.method
    if m == "OPTIONS": return route.fulfill(status=204, headers=CORS)
    CALLS.append((m, path))
    if path.startswith("/content"):
        if req.headers.get("x-api-key"): return route.fulfill(status=400, headers=CORS, json={"success": False, "message": "sin token"})
        return route.fulfill(status=200, headers=CORS, json={"success": True, "data": CONTENT})
    if req.headers.get("x-api-user") != UID or req.headers.get("x-api-key") != TOK:
        return route.fulfill(status=401, headers=CORS, json={"success": False, "error": "NotAuthorized", "message": "Missing authentication headers."})
    if req.headers.get("x-client") != "9c7f051c-08f8-4eab-b3a7-d194cb165944-habitos": return route.fulfill(status=400, headers=CORS, json={"success": False, "message": "x-client"})
    if W["fail"] == 429:
        W["fail"] = None
        return route.fulfill(status=429, headers=dict(CORS, **{"Retry-After": "30"}), json={"success": False, "message": "Too many requests"})
    hdr = dict(CORS, **{"X-RateLimit-Remaining": "25"})
    ok = lambda d: route.fulfill(status=200, headers=hdr, json={"success": True, "data": d})
    if m == "GET" and path.startswith("/user?"): return ok(W["user"])
    if m == "GET" and path == "/tasks/user?type=dailys": return ok(W["dailys"])
    if m == "GET" and path == "/tasks/user?type=habits": return ok(W["habits"])
    if m == "GET" and path == "/tasks/user?type=todos": return ok(W["todos"])
    if m == "GET" and path == "/groups/party": return ok(W["party"])
    if m == "GET" and path == "/content?language=es": return ok(CONTENT)
    mm = re.match(r"^/tasks/([^/]+)/score/(up|down)$", path)
    if mm and m == "POST":
        t = task(mm.group(1)); up = mm.group(2) == "up"; st = W["user"]["stats"]
        if t["type"] == "daily":
            if up: t["completed"] = True; t["history"].append({"date": W["now"], "value": 3, "isDue": True, "completed": True})
            else: t["completed"] = False; t["history"].pop()
        else:
            last = t["history"][-1] if t["history"] else None
            day = lambda v: dt.datetime.fromtimestamp(v / 1000 + 3600, UTC).date()
            if last and day(last["date"]) == day(W["now"]):
                last["scoredUp" if up else "scoredDown"] += 1
            else: t["history"].append({"date": W["now"], "value": 1, "scoredUp": 1 if up else 0, "scoredDown": 0 if up else 1})
        if up: st["exp"] += 9; st["gp"] += 1.3
        else: st["hp"] -= 2
        return ok({"delta": 1, "hp": st["hp"], "mp": st["mp"], "exp": st["exp"], "gp": st["gp"], "lvl": st["lvl"], "_tmp": {"drop": {"dialog": "Has encontrado un <b>huevo de lobo</b>."}} if up else {}})
    return route.fulfill(status=404, headers=CORS, json={"success": False, "message": "No existe " + path})
posts = lambda: [c for c in CALLS if c[0] == "POST"]

H = "window.__habitos"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES")
        if mobile: kw.update(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        return ctx, pg
    def at(pg, mm):   # avanza el reloj de la página y del Habitica simulado
        W["now"] = mm; pg.clock.set_fixed_time(dt.datetime.fromtimestamp(mm / 1000, UTC))
    def sync(pg):
        return pg.evaluate("""async()=>{ const H=window.__habitos; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50));
            const r=await H.habSync({force:true}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); return {ok:r.ok,sent:r.sent,imported:r.imported,removed:r.removed,err:r.err?String(r.err.message):null}; }""")
    def settle(pg, ms_=3500):
        pg.wait_for_timeout(ms_); pg.wait_for_function(f"() => (!{H}.habRt.busy)", timeout=20000)
    hab = lambda pg, name: pg.evaluate(f"{H}.state.habits.find(h=>h.name==={json.dumps(name)})")
    logs = lambda pg, hid: pg.evaluate(f"Object.fromEntries({H}.state.logs.filter(l=>l.habitId==={json.dumps(hid)}).map(l=>[l.date,l.value]))")

    # ---------- 1. Programaciones con las reglas de Habitica ----------
    ctx, pg = new()
    r = pg.evaluate(f"""()=>{{ const H={H};
      const mk=(s,from)=>({{schedule:s,scheduleHistory:[{{from,schedule:s}}],startDate:from,endDate:null,archived:false,id:'x'}});
      const due=(s,from,days)=>days.map(d=>H.dueFixed({{from,schedule:H.normSchedule(s)}},d));
      return {{
        w2: due({{type:'weekdays',days:[2,4],every:2}},'2026-11-02',['2026-11-03','2026-11-05','2026-11-10','2026-11-12','2026-11-17','2026-11-19','2026-11-18']),
        m3: due({{type:'monthDays',days:[31],every:3}},'2026-01-10',['2026-01-31','2026-02-28','2026-04-30','2026-07-31','2026-03-31']),
        nth: due({{type:'nthWeekday',weeks:[0,4],days:[1],every:1}},'2026-01-01',['2026-11-02','2026-11-09','2026-11-30','2026-03-30','2026-03-02','2026-03-09']),
        nth2: due({{type:'nthWeekday',weeks:[1],days:[5],every:2}},'2026-01-01',['2026-01-09','2026-02-13','2026-03-13']),
        y: due({{type:'yearly',month:2,day:29,every:1}},'2024-02-29',['2024-02-29','2025-02-28','2026-02-28','2026-03-01']),
        y2: due({{type:'yearly',month:3,day:14,every:2}},'2025-03-14',['2025-03-14','2026-03-14','2027-03-14']),
        txt: [H.scheduleText(H.normSchedule({{type:'weekdays',days:[2,4],every:2}})), H.scheduleText(H.normSchedule({{type:'nthWeekday',weeks:[0],days:[1],every:1}})), H.scheduleText(H.normSchedule({{type:'nthWeekday',weeks:[1,3],days:[2,4],every:3}})), H.scheduleText(H.normSchedule({{type:'monthDays',days:[1,15],every:2}})), H.scheduleText(H.normSchedule({{type:'yearly',month:3,day:14,every:1}})), H.scheduleText(H.normSchedule({{type:'yearly',month:7,day:1,every:4}}))],
        norm: [H.normSchedule({{type:'weekdays',days:[0,1,2,3,4,5,6],every:1}}), H.normSchedule({{type:'weekdays',days:[0,1,2,3,4,5,6],every:2}}), H.normSchedule({{type:'weekdays',days:[1],every:1}}), H.normSchedule({{type:'nthWeekday',weeks:[7],days:[1]}}), H.normSchedule({{type:'yearly',month:13,day:1}})],
      }}; }}""")
    check("cada 2 semanas (martes y jueves) como Habitica", r["w2"] == [True, True, False, False, True, True, False], r["w2"])
    check("día 31 cada 3 meses (último día en meses cortos)", r["m3"] == [True, False, True, True, False], r["m3"])
    check("primer y quinto lunes del mes", r["nth"] == [True, False, True, True, True, False], r["nth"])
    check("segundo viernes cada 2 meses", r["nth2"] == [True, False, True], r["nth2"])
    check("29 de febrero: el 28 en años no bisiestos", r["y"] == [True, True, True, False], r["y"])
    check("cada 2 años", r["y2"] == [True, False, True], r["y2"])
    check("textos de las programaciones nuevas", r["txt"] == ["mar, jue, cada 2 semanas", "Primer lunes de cada mes", "Segundo y cuarto martes y jueves cada 3 meses", "Días 1 y 15 cada 2 meses", "Cada año el 14 de marzo", "Cada 4 años el 1 de julio"], r["txt"])
    check("normalizar programaciones nuevas", r["norm"][0] == {"type": "daily"} and r["norm"][1] == {"type": "weekdays", "days": [0,1,2,3,4,5,6], "every": 2} and r["norm"][2] == {"type": "weekdays", "days": [1]} and r["norm"][3] == {"type": "daily"} and r["norm"][4] == {"type": "daily"}, r["norm"])
    check("sin errores (programaciones)", not pg.errs, pg.errs)
    r = pg.evaluate(f"""()=>{{ const H={H};
      const hs=[{{id:'a',name:'Agua (+)',kind:'count',target:{{amount:1,unit:'veces'}},startDate:'2026-11-01'}},{{id:'b',name:'Agua (−)',kind:'avoid',startDate:'2026-11-01'}},{{id:'c',name:'Leer',startDate:'2026-11-01'}}];
      const A={{habits:hs,habitica:{{map:[{{habiticaId:'h1',habitId:'a',kind:'up',updatedAt:'2026-11-18T09:00:00Z'}},{{habiticaId:'d1',habitId:'c',kind:'daily',updatedAt:'2026-11-18T09:00:00Z'}}]}}}};
      const B={{habits:hs,habitica:{{map:[{{habiticaId:'h1',habitId:'b',kind:'down',updatedAt:'2026-11-18T09:05:00Z'}}],history:[{{habiticaId:'d1',kind:'daily',period:'2026-06',value:3}}]}},deleted:{{'hlink:d1|daily':'2026-11-18T09:10:00Z'}}}};
      const m=H.mergeStates(A,B); return [m.habitica.map.map(x=>x.habiticaId+x.kind+x.habitId).sort(), m.habitica.history.length, H.mergeStates(B,A).habitica.map.length]; }}""")
    check("fusionar enlaces: + y − de un mismo hábito, y los quitados no vuelven", r == [["h1downb", "h1upa"], 1, 2], r)
    ctx.close()

    # ---------- 2. Conectar desde el Panel: importación automática ----------
    ctx, pg = new()
    check("sin conectar: el Panel pide conectar", pg.locator("#view").get_by_role("button", name="Conectar").count() == 1)
    check("navegación del panel", pg.locator(".topnav .nav-item").all_inner_texts() == ["Panel", "Personaje", "Misión", "Establo", "Calendario", "Estadísticas", "Tablas", "Ajustes", "Ayuda"], pg.locator(".topnav .nav-item").all_inner_texts())
    pg.get_by_label("ID de usuario").fill("no-es-un-id"); pg.get_by_label("Token de la API").fill(TOK)
    pg.get_by_role("button", name="Conectar").click()
    check("ID mal escrito: aviso", "36 caracteres" in pg.locator("#habErr").inner_text())
    pg.get_by_label("ID de usuario").fill(UID); pg.get_by_label("Token de la API").fill("ffffffff-bbbb-cccc-dddd-eeeeeeeeeeee")
    pg.get_by_role("button", name="Conectar").click()
    pg.wait_for_function("() => (document.querySelector('#habErr')&&document.querySelector('#habErr').textContent.length>0)", timeout=15000)
    check("token incorrecto: aviso claro", "no son correctos" in pg.locator("#habErr").inner_text(), pg.locator("#habErr").inner_text())
    check("token incorrecto: no se guarda", pg.evaluate("localStorage.getItem('habitos_v1_hab')") is None)
    at(pg, ms(2026, 11, 18, 9, 1))
    pg.get_by_label("ID de usuario").fill(UID); pg.get_by_label("Token de la API").fill(TOK)
    pg.get_by_role("button", name="Conectar").click()
    pg.wait_for_selector(".hab-hero", timeout=15000); settle(pg, 400)
    names = pg.evaluate(f"{H}.state.habits.map(h=>[h.name,h.kind,h.archived])")
    check("importa todo solo (+ y − por separado; la gris archivada)", names == [["Leer 20 minutos", "check", False], ["Revisar presupuesto", "check", False], ["Correr", "check", False], ["Revisión médica", "check", False], ["En gris", "check", True], ["Pagar facturas 💰 banco", "check", False], ["Beber agua (+)", "count", False], ["Beber agua (−)", "avoid", False], ["Comida basura", "avoid", False]], names)
    txt = pg.locator("#view").inner_text()
    check("panel: personaje", "Carlos" in txt and "Nivel 18, Mago" in txt and "42 / 50" in txt and "120 / 380" in txt and "30 / 74" in txt and "215" in txt, txt[:300])
    check("panel: misión con la vida del jefe", "Vicio, parte 3" in txt and "Vida de Vicio, el Wyrm de las Sombras" in txt and "420 / 1500" in txt and "Tu daño acumulado hoy: 12,4" in txt, txt[:800])
    tiles = pg.locator(".stable-tiles").inner_text()
    check("panel: resumen del establo", "1\neclosionable" in tiles and "2\nmonturas posibles" in tiles and "6\ncomidas" in tiles and "4\nmascotas" in tiles and "1 montura" in tiles, tiles)
    dl = pg.locator(".hab-today").inner_text()
    check("panel: diarias de hoy (pendiente, racha, lista)", "Leer 20 minutos" in dl and "Pendiente" in dl and "Lista 1/2" in dl and "No toca hoy" in dl and "0/1" in dl.replace("\n", ""), dl)
    hbt = pg.locator(".card", has_text="Hábitos de hoy").inner_text()
    check("panel: hábitos de hoy con + y −", "Beber agua" in hbt and "Comida basura" in hbt, hbt)
    tdo = pg.locator(".card", has_text="Tareas pendientes").inner_text()
    check("panel: tareas pendientes y vencidas", "Pendientes\n3" in tdo and "Vencidas\n1" in tdo and "Para hoy\n1" in tdo and "Renovar el DNI" in tdo and "venció el" in tdo, tdo)
    check("panel: gráficas de 14 días y año", pg.locator(".chart-card", has_text="Diarias cumplidas, 14 días").locator("svg[role=img]").count() == 1 and pg.locator(".chart-card", has_text="Experiencia ganada, 14 días").locator("svg path.bar").count() >= 10 and pg.locator(".card", has_text="Tus diarias en el último año").locator(".hm").count() == 1)
    check("iconos de Habitica cargados", any(a.startswith("Pet-Wolf-Base") for a in ASSETS) and any(a.startswith("Mount_Icon_Fox-Red") for a in ASSETS), ASSETS[:10])
    check("credenciales solo en localStorage aparte", json.loads(pg.evaluate("localStorage.getItem('habitos_v1_hab')"))["token"] == TOK and TOK not in pg.evaluate(f"JSON.stringify({H}.state)") and TOK not in pg.evaluate(f"JSON.stringify({H}.exportData())"))
    pg.screenshot(path=f"{SHOTS}/panel_pc.png", full_page=True)

    # ---------- 3. Historial, etiquetas y experiencia ----------
    d1 = hab(pg, "Leer 20 minutos"); L = logs(pg, d1["id"])
    exp = [f"2026-11-{d:02d}" for d in range(1, 18) if d not in (5, 14)]
    check("diaria: días hechos (con la marca de madrugada en su día)", sorted(L) == exp, sorted(L))
    hp = hab(pg, "Beber agua (+)"); hm = hab(pg, "Beber agua (−)"); cb = hab(pg, "Comida basura")
    check("hábito +: cantidad por día", logs(pg, hp["id"]) == dict({f"2026-11-{d}": 3 for d in range(10, 18)}, **{"2026-11-18": 1}), logs(pg, hp["id"]))
    check("hábito −: veces por día", logs(pg, hm["id"]) == dict({f"2026-11-{d}": 1 for d in range(10, 18)}, **{"2026-11-15": 4}), logs(pg, hm["id"]))
    check("etiquetas de Habitica", pg.evaluate(f"{H}.state.tags.map(t=>t.id+':'+t.name).sort().join()") == "hab-t1:Salud,hab-t2:Casa" and d1["tags"] == ["hab-t1"] and cb["tags"] == ["hab-t1"], (d1["tags"], cb["tags"]))
    xp = pg.evaluate(f"{H}.state.habitica.xp")
    check("experiencia por día guardada (últimos 59 días)", len(xp) >= 55 and xp.get("2026-11-17") is not None and xp["2026-11-17"] - xp["2026-11-16"] == 1, list(xp.items())[-3:])
    sched = pg.evaluate(f"{H}.state.habits.map(h=>h.schedule)")
    check("programaciones importadas", sched[1] == {"type": "nthWeekday", "weeks": [0], "days": [1], "every": 1} and sched[2] == {"type": "weekdays", "days": [2, 4], "every": 2} and sched[3] == {"type": "yearly", "month": 3, "day": 14, "every": 1} and sched[5] == {"type": "monthDays", "days": [1, 15], "every": 2}, sched)

    # ---------- 4. Establo ----------
    pg.locator(".topnav").get_by_role("button", name="Establo").click()
    st = pg.locator("#view")
    c0 = st.locator(".card", has_text="Listas para ser montura")
    check("establo: arriba, con detalle, las que pueden ser montura", c0.locator(".feed.ready").count() == 2 and "Listas para ser montura (2)" in c0.inner_text() and "Grifo (Base)" in c0.inner_text() and "dale 1 de Carne" in c0.inner_text(), c0.inner_text()[:400])
    c1 = st.locator(".card", has_text="Puedes eclosionar")
    check("eclosionar: agrupado por huevo y plegado", c1.locator("details.grp").count() == 1 and c1.locator("details.grp[open]").count() == 0 and "Lobo ×1" in c1.locator("details.grp summary").inner_text() and "3 pociones sirven · 2 mascotas nuevas" in c1.locator("details.grp summary").inner_text(), c1.locator("details.grp summary").inner_text())
    c1.locator("details.grp summary").click()
    ht = c1.locator(".hatch-grid").inner_text()
    check("eclosionar: al desplegar, el detalle", c1.locator(".hatch").count() == 3 and "Lobo (Brillante)" in ht and "Mascota nueva" in ht and "Ya es montura: la recuperas" in ht, ht)
    c2 = st.locator(".card", has_text="Mascotas que crecen")
    gs = c2.locator("details.grp summary").inner_text()
    check("mascotas que crecen: agrupadas por la comida que les gusta", c2.locator("details.grp").count() == 1 and "Les gusta: Fresa y sus dulces" in gs and "1 mascota · necesitan 6 · tienes 5" in gs, gs)
    c2.locator("details.grp summary").click()
    fz = c2.locator(".feed").first.inner_text()
    check("mascotas que crecen: detalle de cada una", "Zorro (Roja)" in fz and "20 de 50" in fz and "×3" in fz and "×2" in fz and "Tienes 5 de 6 favoritas" in fz, fz)
    inv = st.locator(".card", has_text="Tu comida").inner_text()
    check("establo: inventario de comida", "Fresa" in inv and "×3" in inv and "Favorita de: Roja · la quieren 1 mascota" in inv and "Convierte una mascota en montura" in inv, inv)
    c4 = st.locator(".card", has_text="Huevos y pociones")
    check("huevos y pociones: plegados", c4.locator("details.grp").count() == 2 and c4.locator(".inv").count() == 5 and "3 huevos de 2 tipos" in c4.inner_text(), c4.inner_text())
    c5 = st.locator(".card", has_text="Tu colección")
    cats = c5.locator("details.grp > summary").all_inner_texts()
    check("colección por tipos y plegada", len(cats) == 4 and cats[0].startswith("Normales") and "1 mascota · 1 montura de 90" in cats[0] and cats[1].startswith("De misión") and cats[2].startswith("Mágicas") and cats[3].startswith("Raras"), cats)
    c5.locator("details.grp > summary").first.click()
    check("colección: tarjeta de cada mascota", "Zorro (Roja)" in c5.locator(".pet-grid").first.inner_text() and "Mascota · 20/50" in c5.locator(".pet-grid").first.inner_text() and "Solo montura" in c5.locator(".pet-grid").first.inner_text())
    check("colección: tabla 9 × 10 dentro de Normales", st.locator("table.coll tbody td").count() == 90 and st.locator("table.coll td.has").count() == 1 and st.locator("table.coll td.mount").count() == 1)
    check("establo: imagen que falla muestra un icono", pg.locator(".himg.noimg").count() >= 1)
    check("establo sin desbordamiento (PC)", pg.evaluate("document.documentElement.scrollWidth") <= 1440)
    pg.screenshot(path=f"{SHOTS}/establo_pc.png", full_page=True)

    # ---------- 4b. Markdown de Habitica ----------
    md = pg.evaluate(f"""[{H}.mdPlain('**Leer** _20_ minutos :books: ~~no~~ `x`'), {H}.mdHTML('**Leer** _20_ *min* :+1: [web](https://a.b/c) ~~no~~ `x*y*`'), {H}.mdHTML('[mal](javascript:alert(1)) <b>hola</b>'), {H}.mdPlain('snake_case_name y 2 * 3 * 4 y \\\\*literal\\\\*'), {H}.mdHTML('ver https://habitica.com/ y www.ejemplo.es.')]""")
    check("markdown: texto limpio con emojis", md[0] == "Leer 20 minutos 📚 no x", md[0])
    check("markdown: negrita, cursiva, emoji, enlace, tachado y código", md[1] == '<strong>Leer</strong> <em>20</em> <em>min</em> 👍 <a href="https://a.b/c" target="_blank" rel="noopener noreferrer">web</a> <s>no</s> <code>x*y*</code>', md[1])
    check("markdown: sin HTML ni enlaces peligrosos", md[2] == '[mal](javascript:alert(1)) &lt;b&gt;hola&lt;/b&gt;', md[2])
    check("markdown: guiones bajos dentro de palabras y escapes", md[3] == "snake_case_name y 2 * 3 * 4 y *literal*", md[3])
    check("markdown: direcciones web sueltas", md[4] == 'ver <a href="https://habitica.com/" target="_blank" rel="noopener noreferrer">https://habitica.com/</a> y <a href="http://www.ejemplo.es" target="_blank" rel="noopener noreferrer">www.ejemplo.es</a>.', md[4])
    pg.locator(".topnav").get_by_role("button", name="Panel").click()
    dn = pg.locator(".hab-today .dl-name", has_text="Pagar")
    check("panel: título de Habitica con formato", dn.locator("em").inner_text() == "facturas" and dn.locator("a").get_attribute("href") == "https://example.com/banco" and "💰" in dn.inner_text() and "*" not in dn.inner_text(), dn.inner_html())
    tdn = pg.locator(".todo-list li", has_text="fotos")
    check("pendientes con formato", tdn.locator("s").inner_text() == "Ordenar" and tdn.locator("code").inner_text() == "2025" and tdn.locator("strong").inner_text() == "ya", tdn.inner_html())
    pf = hab(pg, "Pagar facturas 💰 banco")
    pg.evaluate(f"{H}.commit('x',()=>{{ const h={H}.state.habits.find(x=>x.id==={json.dumps(pf['id'])}); h.name='Pagar *facturas* :moneybag: [banco](https://example.com/banco)'; }})")
    at(pg, ms(2026, 11, 18, 9, 5)); sync(pg)
    check("nombres antiguos con Markdown en bruto se limpian al importar", hab(pg, "Pagar facturas 💰 banco") is not None)
    pg.locator(".hab-today .dl", has_text="Pagar").click()
    check("ficha: nombre y notas con formato", pg.locator(".hname em").inner_text() == "facturas" and pg.locator(".hdesc strong").inner_text() == "Antes" and pg.locator(".hdesc li").count() == 2, pg.locator(".hdesc").inner_html())
    pg.get_by_role("button", name="Todos").click()
    RAW = ["*facturas*", ":moneybag:", "](https", "~~basura", "~~Ordenar", "`2025`", "__ya__", "**Revisar", "**Casa", "*Los*", "**Antes"]
    JS_ALL = "(()=>{ const out=[document.body.innerText]; for(const e of document.querySelectorAll('[title],[aria-label],[data-tip]')) out.push(e.getAttribute('title')||'',e.getAttribute('aria-label')||'',e.getAttribute('data-tip')||''); for(const t of document.querySelectorAll('svg text,option')) out.push(t.textContent); return out.join('\\n'); })()"
    seen = {}
    def sweep(where):
        txt = pg.evaluate(JS_ALL)
        for r_ in RAW:
            if r_ in txt: seen.setdefault(where, []).append(r_)
    for v_ in ["Panel", "Personaje", "Misión", "Establo", "Calendario", "Estadísticas", "Tablas", "Ajustes", "Ayuda"]:
        pg.locator(".topnav").get_by_role("button", name=v_).click(); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelectorAll('#view details').forEach(d=>d.open=true)")
        sweep(v_)
        if v_ == "Calendario":
            pg.locator(".cal-grid button, .cal button").filter(has_text="17").first.click(); sweep("Calendario: día"); pg.keyboard.press("Escape")
        if v_ == "Tablas":
            for k_ in range(pg.locator("#view .tabs [role=tab]").count()):
                t_ = pg.locator("#view .tabs [role=tab]").nth(k_); nm2 = t_.inner_text(); t_.click(); pg.wait_for_timeout(80); sweep("Tablas: " + nm2)
    for nm_ in ["Pagar facturas 💰 banco", "Revisar presupuesto", "Comida basura"]:
        pg.evaluate(f"{H}.state.habits.find(h=>h.name==={json.dumps(nm_)})&&(()=>{{}})()")
        pg.locator(".topnav").get_by_role("button", name="Estadísticas").click()
        sel = pg.locator("#view select").first; sel.select_option(label=nm_); pg.wait_for_timeout(150); sweep("Ficha " + nm_)
    csv_ = pg.evaluate(f"JSON.stringify({H}.buildTable('registros'))") if pg.evaluate(f"typeof {H}.buildTable==='function'") else ""
    for r_ in RAW:
        if r_ in csv_: seen.setdefault("CSV", []).append(r_)
    check("ningún símbolo de Markdown sin interpretar en toda la app", not seen, seen)
    pg.locator(".topnav").get_by_role("button", name="Estadísticas").click()
    if pg.get_by_role("button", name="Todos").count(): pg.get_by_role("button", name="Todos").click()

    # ---------- 5. Lo de Habitica manda ----------
    task("d1")["completed"] = True; task("d1")["history"].append({"date": ms(2026, 11, 18, 9, 9), "value": 3, "isDue": True, "completed": True})
    task("h1")["history"][-1]["scoredUp"] = 5; task("h1")["history"][-1]["scoredDown"] = 2
    at(pg, ms(2026, 11, 18, 9, 10)); r = sync(pg)
    check("marcada en Habitica aparece aquí", logs(pg, d1["id"]).get("2026-11-18") == 1, (logs(pg, d1["id"]), r))
    check("cantidades de + y − de hoy", logs(pg, hp["id"]).get("2026-11-18") == 5 and logs(pg, hm["id"]).get("2026-11-18") == 2)
    task("d1")["completed"] = False; task("d1")["history"].pop()
    at(pg, ms(2026, 11, 18, 9, 11)); sync(pg)
    check("desmarcada en Habitica se quita aquí", "2026-11-18" not in logs(pg, d1["id"]))
    W["dailys"] = [t for t in W["dailys"] if t["id"] != "d4"]; task("d5")["everyX"] = 1
    W["dailys"].append({"id": "d7", "type": "daily", "text": "Meditar", "frequency": "daily", "everyX": 1, "repeat": {}, "startDate": "2026-11-17T23:00:00.000Z", "completed": True, "history": [{"date": ms(2026, 11, 18, 8), "value": 1, "isDue": True, "completed": True}], "isDue": True})
    at(pg, ms(2026, 11, 18, 9, 12)); r = sync(pg)
    check("borrada en Habitica: archivada aquí con su historial", hab(pg, "Revisión médica")["archived"] is True)
    check("una diaria que deja de estar en gris se muestra", hab(pg, "En gris")["archived"] is False)
    check("diaria nueva en Habitica: se importa sola", hab(pg, "Meditar") is not None and logs(pg, hab(pg, "Meditar")["id"]) == {"2026-11-18": 1}, r)
    task("d3")["text"] = "Correr 5 km"; task("d3")["repeat"]["s"] = True
    at(pg, ms(2026, 11, 18, 9, 13)); sync(pg)
    d3b = hab(pg, "Correr 5 km")
    check("nombre y programación siguen a Habitica (desde hoy)", d3b and d3b["schedule"] == {"type": "weekdays", "days": [2, 4, 6], "every": 2} and d3b["scheduleHistory"][-1]["from"] == "2026-11-18")

    # ---------- 6. Solo consulta ----------
    pg.locator(".topnav").get_by_role("button", name="Calendario").click()
    pg.locator(".cal-grid button, .cal button").filter(has_text="17").first.click()
    dlg = pg.locator("dialog").inner_text() if pg.locator("dialog[open]").count() else ""
    check("calendario: el día se abre solo para consultar", "Leer 20 minutos" in dlg and "Hecha" in dlg and "Se marca en Habitica" in dlg, dlg[:300])
    pg.keyboard.press("Escape")
    check("ninguna escritura en Habitica", posts() == [] and not any("/cron" in c[1] or "/score/" in c[1] for c in CALLS), posts())

    # ---------- 7. Estadísticas ----------
    pg.locator(".topnav").get_by_role("button", name="Estadísticas").click()
    for title in ["Experiencia ganada", "A qué hora marcas las diarias", "Color de cada tarea en Habitica", "Rachas actuales en Habitica", "Cumplimiento por dificultad", "Cumplimiento por mes", "Ranking de hábitos"]:
        check(f"estadísticas: «{title}»", pg.locator(".card", has_text=title).count() >= 1)
    check("horas: puntos por día y hora", pg.locator(".chart-card", has_text="A qué hora").locator("circle.bar").count() >= 3)
    check("color de las tareas: barras a los dos lados", pg.locator(".vb").count() == 8, pg.locator(".vb").count())
    check("comparación por etiquetas", pg.get_by_role("button", name="Etiquetas").count() == 1)
    pg.screenshot(path=f"{SHOTS}/estadisticas_pc.png", full_page=True)
    pg.evaluate(f"(()=>{{ const H={H}; }})()")
    pg.locator(".hb-name", has_text="Leer 20 minutos").first.click()
    check("ficha: valor en Habitica a lo largo del tiempo", pg.locator(".chart-card", has_text="Valor en Habitica").locator("svg circle.bar").count() >= 10)
    check("ficha: sin botones para marcar ni editar", pg.get_by_role("button", name="Editar").count() == 0 and pg.get_by_role("button", name="Rellenar días").count() == 0)
    pg.locator(".topnav").get_by_role("button", name="Panel").click()
    pg.locator(".hb-list li", has_text="Beber agua").click()
    check("ficha de + y −: balance", pg.locator(".pm-card").count() == 1)

    # ---------- 8. Ajustes y límite ----------
    pg.locator(".topnav").get_by_role("button", name="Ajustes").click()
    stx = pg.locator("#view").inner_text()
    check("ajustes: conexión, copias, sincronización", "Conectado como Carlos" in stx and "Copias de seguridad" in stx and "Sincronización" in stx and "Categorías" not in stx and "Avisos" not in stx, stx[:500])
    W["fail"] = 429; at(pg, ms(2026, 11, 19, 9, 40)); r = sync(pg)
    check("límite de Habitica: error claro y pausa", not r["ok"] and "30 s" in (r["err"] or ""), r)
    pg.locator(".topnav").get_by_role("button", name="Panel").click()
    check("el Panel muestra el problema", "limita las peticiones" in pg.locator("#view .banner").first.inner_text())
    at(pg, ms(2026, 11, 19, 9, 41)); r = sync(pg)
    check("se recupera tras el límite", r["ok"])
    check("sin errores (flujo)", not pg.errs, pg.errs)
    ctx.close()

    # ---------- 9. Móvil y hábitos propios anteriores ----------
    W2 = make_world(); W.clear(); W.update(W2); CALLS.clear()
    ctx, pg = new(mobile=True)
    pg.evaluate(f"""{H}.setState({{habits:[{{id:'loop1',name:'Leer (Loop)',kind:'check',schedule:{{type:'daily'}},startDate:'2026-10-01',order:0,color:'c2',icon:'book'}}],logs:[{{habitId:'loop1',date:'2026-11-05',value:1}}]}})""")
    pg.evaluate(f"localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}}))")
    pg.reload(); pg.wait_for_function(f"() => (window.__habitos && {H}.state)"); pg.wait_for_selector(".hab-hero", timeout=15000); settle(pg, 800)
    check("móvil: barra inferior", pg.locator(".bottom-nav").inner_text().split("\n") == ["Panel", "Establo", "Calendario", "Estadísticas", "Más"], pg.locator(".bottom-nav").inner_text())
    check("móvil: Panel sin desbordamiento", pg.evaluate("document.documentElement.scrollWidth") <= 361, pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=f"{SHOTS}/panel_movil.png", full_page=True)
    pg.locator(".bottom-nav").get_by_role("button", name="Establo").click(); pg.wait_for_timeout(300)
    check("móvil: Establo sin desbordamiento", pg.evaluate("document.documentElement.scrollWidth") <= 361, pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=f"{SHOTS}/establo_movil.png", full_page=True)
    pg.locator(".bottom-nav").get_by_role("button", name="Más").click(); pg.locator("dialog").get_by_role("button", name="Ajustes").click()
    own = pg.locator(".card", has_text="Hábitos que no vienen de Habitica")
    check("ajustes: hábitos propios anteriores", own.count() == 1 and "Leer (Loop)" in own.inner_text())
    own.get_by_role("button", name="Archivar").click()
    check("archivar un hábito propio", hab(pg, "Leer (Loop)")["archived"] is True)
    pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.locator(".bottom-nav").get_by_role("button", name="Panel").click(); pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOTS}/panel_movil_oscuro.png", full_page=False)
    check("sin errores (móvil)", not pg.errs, pg.errs)
    ctx.close()
    b.close()

# ---------- 10. Markdown en el móvil ----------
W3 = make_world(); W.clear(); W.update(W3); CALLS.clear()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2, timezone_id="Europe/Madrid", locale="es-ES",
                        user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    ctx.route("https://habitica.com/**", hab_route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
    pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
    pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    pg.evaluate(f"localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}}))")
    pg.reload(); pg.wait_for_selector(".hab-today", timeout=15000); pg.wait_for_timeout(1500)
    dn = pg.locator(".hab-today .dl-name", has_text="Pagar")
    check("móvil: título con formato", dn.locator("em").inner_text() == "facturas" and dn.locator("a").count() == 1 and "💰" in dn.inner_text() and "*" not in dn.inner_text(), dn.inner_html())
    tdn = pg.locator(".todo-list li", has_text="fotos")
    check("móvil: pendientes con formato", tdn.locator("s").inner_text() == "Ordenar" and tdn.locator("code").inner_text() == "2025" and tdn.locator("strong").inner_text() == "ya", tdn.inner_html())
    pg.locator(".hab-today").screenshot(path=f"{SHOTS}/md_movil_diarias.png")
    pg.locator(".card", has_text="Tareas pendientes").screenshot(path=f"{SHOTS}/md_movil_pendientes.png")
    # Tocar el enlace no abre la ficha
    pops = []; ctx.on("page", lambda np_: pops.append(np_))
    dn.locator("a").tap(); pg.wait_for_timeout(500)
    check("móvil: tocar el enlace abre la web y no la ficha", len(pops) == 1 and pg.locator(".hdesc").count() == 0, (len(pops), pg.locator(".hdesc").count()))
    for np_ in pops: np_.close()
    pg.locator(".hab-today .dl", has_text="Pagar").locator(".dl-meta").tap(); pg.wait_for_timeout(300)
    check("móvil: ficha con notas en lista", pg.locator(".hname em").inner_text() == "facturas" and pg.locator(".hdesc li").count() == 2 and pg.locator(".hdesc strong").inner_text() == "Antes")
    check("móvil: ficha sin desbordamiento", pg.evaluate("document.documentElement.scrollWidth") <= 361, pg.evaluate("document.documentElement.scrollWidth"))
    pg.locator(".card").first.screenshot(path=f"{SHOTS}/md_movil_ficha.png")
    RAW = ["*facturas*", ":moneybag:", "](https", "~~basura", "~~Ordenar", "`2025`", "__ya__", "**Revisar", "**Casa", "*Los*", "**Antes"]
    JS_ALL = "(()=>{ const out=[document.body.innerText]; for(const e of document.querySelectorAll('[title],[aria-label],[data-tip]')) out.push(e.getAttribute('title')||'',e.getAttribute('aria-label')||'',e.getAttribute('data-tip')||''); for(const t of document.querySelectorAll('svg text,option')) out.push(t.textContent); return out.join('\\n'); })()"
    seen = {}; wide = {}
    def sweep(where):
        txt = pg.evaluate(JS_ALL)
        for r_ in RAW:
            if r_ in txt: seen.setdefault(where, []).append(r_)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        if sw > 361: wide[where] = sw
    def nav(name):
        if name in ["Panel", "Establo", "Calendario", "Estadísticas"]:
            pg.locator(".bottom-nav").get_by_role("button", name=name).click()
        else:
            pg.locator(".bottom-nav").get_by_role("button", name="Más").click(); pg.locator("dialog").get_by_role("button", name=name).click()
        pg.wait_for_timeout(200)
    for v_ in ["Panel", "Personaje", "Misión", "Establo", "Calendario", "Estadísticas", "Tablas", "Ajustes", "Ayuda"]:
        nav(v_)
        if v_ == "Estadísticas" and pg.get_by_role("button", name="Todos").count(): pg.get_by_role("button", name="Todos").click(); pg.wait_for_timeout(150)
        pg.evaluate("document.querySelectorAll('#view details').forEach(d=>d.open=true)")
        sweep(v_)
        if v_ == "Calendario":
            pg.locator(".cal-grid button, .cal button").filter(has_text="17").first.click(); pg.wait_for_timeout(200); sweep("Calendario: día")
            pg.locator("dialog").screenshot(path=f"{SHOTS}/md_movil_dia.png"); pg.keyboard.press("Escape")
        if v_ == "Tablas":
            for k_ in range(pg.locator("#view .tabs [role=tab]").count()):
                t_ = pg.locator("#view .tabs [role=tab]").nth(k_); nm2 = t_.inner_text(); t_.click(); pg.wait_for_timeout(80); sweep("Tablas: " + nm2)
    for nm_ in ["Pagar facturas 💰 banco", "Revisar presupuesto", "Comida basura"]:
        nav("Estadísticas"); pg.locator("#view select").first.select_option(label=nm_); pg.wait_for_timeout(150); sweep("Ficha " + nm_)
    check("móvil: ningún símbolo de Markdown sin interpretar", not seen, seen)
    check("móvil: ninguna pantalla más ancha que el móvil", not wide, wide)
    check("móvil: sin errores", not pg.errs, pg.errs)
    b.close()

bad = [r for r in results if not r[0]]
for ok, n, info in results: print(("OK   " if ok else "FALLO"), n, "" if ok else f"-> {info}")
print(f"\n{len(results) - len(bad)}/{len(results)} correctas")
sys.exit(1 if bad else 0)
