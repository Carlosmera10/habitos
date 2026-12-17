"""Diarias de Habitica con lista que hacen de cuota (semanal, mensual, anual), con un Habitica simulado."""
import sys, json, datetime as dt
from playwright.sync_api import sync_playwright

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
UTC = dt.timezone.utc
def ms(y, m, d, hh=0, mi=0): return int(dt.datetime(y, m, d, hh, mi, tzinfo=UTC).timestamp() * 1000)
def iso(v): return dt.datetime.fromtimestamp(v / 1000, UTC).isoformat().replace("+00:00", "Z")
UID = "11111111-2222-3333-4444-555555555555"; TOK = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Expose-Headers": "Retry-After"}
NONE = {k: False for k in ["su", "m", "t", "w", "th", "f", "s"]}

def items(n, done=0, prefix="Día "): return [{"id": f"i{k}", "text": f"{prefix}{k + 1}", "completed": k < done} for k in range(n)]
def world():
    crons = [ms(2026, 8, 25, 7) + i * 86400000 for i in range(0, 91)]   # 25 ago … 23 nov, 08:00 en Madrid
    assert iso(crons[-1]).startswith("2026-11-23")
    user = {"_id": UID, "profile": {"name": "Carlos"}, "lastCron": iso(crons[-1]), "preferences": {"dayStart": 0, "timezoneOffset": -60},
            "history": {"exp": [{"date": c, "value": 100 + i} for i, c in enumerate(crons)]}, "stats": {"hp": 50, "maxHealth": 50, "exp": 1, "toNextLevel": 100, "mp": 1, "maxMP": 10, "gp": 1, "lvl": 5},
            "items": {}, "tags": []}
    gym = {"id": "gym", "type": "daily", "text": "# **🏋️ Gimnasio**", "notes": "", "frequency": "weekly", "everyX": 1, "repeat": dict(NONE, su=True),
           "startDate": "2026-09-05T22:00:00.000Z", "checklist": items(3, 1), "completed": False, "isDue": False, "updatedAt": "2026-11-23T08:30:00.000Z",
           "history": [
               {"date": ms(2026, 11, 2, 7, 0), "value": -1, "isDue": True, "completed": False},     # 1 nov: sin hacer
               {"date": ms(2026, 11, 8, 18), "value": 1, "isDue": True, "completed": True},         # 8 nov: a tiempo
               {"date": ms(2026, 11, 16, 7, 0), "value": 0, "isDue": True, "completed": False},     # 15 nov: sin hacer al cerrar…
               {"date": ms(2026, 11, 16, 9, 0), "value": 1, "isDue": False, "completed": True},     # …y marcada el lunes 16 (tarde)
               {"date": ms(2026, 11, 23, 6, 30), "value": 2, "isDue": True, "completed": True},     # 22 nov: «Registrar la actividad de ayer»
           ]}
    pomo = {"id": "pomo", "type": "daily", "text": "## 🧠 Concentración Semanal", "notes": "> Concentrarme ininterrumpidamente durante **10 pomodoros 🍅**",
            "frequency": "weekly", "everyX": 1, "repeat": dict(NONE, f=True), "startDate": "2026-08-30T22:00:00.000Z", "checklist": items(10, 0, "pomodoro "),
            "completed": False, "isDue": False, "updatedAt": "2026-11-21T10:00:00.000Z", "history": [{"date": ms(2026, 11, 20, 17), "value": 1, "isDue": True, "completed": True}]}
    fin = {"id": "fin", "type": "daily", "text": "🔎📈 Revisar Finanzas", "frequency": "weekly", "everyX": 1, "repeat": dict(NONE, su=True), "startDate": "2026-02-28T23:00:00.000Z",
           "checklist": items(1, 0, "Revisado"), "completed": False, "isDue": False, "history": [{"date": ms(2026, 11, 22, 18), "value": 1, "isDue": True, "completed": True}]}
    walk = {"id": "walk", "type": "daily", "text": "🏆🚶 6 km caminando esta semana", "notes": "Acumula 5 bloques de 1 km (o equivalente). Ve tachando de la lista. Marca el Daily solo el día previsto.",
            "frequency": "weekly", "everyX": 1, "repeat": dict(NONE, f=True), "startDate": "2026-09-10T22:00:00.000Z", "checklist": items(6, 3, "1 km "),
            "completed": False, "isDue": False, "updatedAt": "2026-11-22T12:00:00.000Z", "history": []}
    mon = {"id": "mon", "type": "daily", "text": "Revisión del mes", "frequency": "monthly", "everyX": 1, "daysOfMonth": [1], "weeksOfMonth": [], "repeat": dict(NONE),
           "startDate": "2026-08-31T22:00:00.000Z", "checklist": items(4, 2, "Paso "), "completed": False, "isDue": False, "updatedAt": "2026-11-23T08:00:00.000Z",
           "history": [{"date": ms(2026, 11, 1, 10), "value": 1, "isDue": True, "completed": True}]}
    year = {"id": "year", "type": "daily", "text": "Papeles del año", "frequency": "yearly", "everyX": 1, "repeat": dict(NONE), "startDate": "2025-12-30T23:00:00.000Z",
            "checklist": items(2, 0, "Papel "), "completed": False, "isDue": False, "history": []}
    return {"user": user, "dailys": [gym, pomo, fin, walk, mon, year], "habits": [], "now": ms(2026, 11, 23, 9)}

W = world()
def task(i): return next(t for t in W["dailys"] if t["id"] == i)
def route(r):
    req = r.request; path = req.url.split("/api/v3", 1)[1]
    if req.method == "OPTIONS": return r.fulfill(status=204, headers=CORS)
    ok = lambda d: r.fulfill(status=200, headers=CORS, json={"success": True, "data": d})
    if path.startswith("/content"): return ok({"eggs": {}, "hatchingPotions": {}, "food": {}, "quests": {}})
    if req.method != "GET": return r.fulfill(status=400, headers=CORS, json={"success": False, "message": "solo lectura"})
    if path.startswith("/user?"): return ok(W["user"])
    if path == "/tasks/user?type=dailys": return ok(W["dailys"])
    if path == "/tasks/user?type=habits": return ok(W["habits"])
    if path == "/tasks/user?type=todos": return ok([])
    return r.fulfill(status=404, headers=CORS, json={"success": False, "message": "no"})

H = "window.__habitos"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, timezone_id="Europe/Madrid", locale="es-ES")
    ctx.route("https://habitica.com/**", route); ctx.route("https://habitica-assets.s3.amazonaws.com/**", lambda r: r.fulfill(status=404, body=""))
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    def at(v): W["now"] = v; pg.clock.set_fixed_time(dt.datetime.fromtimestamp(v / 1000, UTC))
    at(W["now"])
    def sync():
        return pg.evaluate("""async()=>{ const H=window.__habitos; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50));
            const r=await H.habSync({force:true,quiet:true}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); return {ok:r.ok,err:r.err?String(r.err.message):null}; }""")
    hab = lambda name: pg.evaluate(f"{H}.state.habits.find(h=>h.name==={json.dumps(name)})")
    logs = lambda hid: pg.evaluate(f"Object.fromEntries({H}.state.logs.filter(l=>l.habitId==={json.dumps(hid)}).map(l=>[l.date,l.value]))")
    units = lambda hid: pg.evaluate(f"{H}.unitsOf({json.dumps(hid)}).filter(u=>u.kind==='period').map(u=>[u.start,u.end,u.status,u.count,u.required,!!u.marked])")
    pg.goto(URL); pg.wait_for_function(f"() => ({H} && {H}.state)")
    # Un nombre guardado con el analizador antiguo («# 🏋 Gimnasio») se corrige solo
    pg.evaluate(f"localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}}))")
    pg.reload(); pg.wait_for_function(f"() => ({H} && {H}.state)"); pg.wait_for_function(f"() => ({H}.state.habits.length>=6)", timeout=15000); pg.wait_for_timeout(800)

    names = pg.evaluate(f"{H}.state.habits.map(h=>[h.name,h.kind,h.schedule.type,{H}.scheduleText(h.schedule)])")
    check("nombres sin «#» ni asteriscos", [n[0] for n in names] == ["🏋️ Gimnasio", "🧠 Concentración Semanal", "🔎📈 Revisar Finanzas", "🏆🚶 6 km caminando esta semana", "Revisión del mes", "Papeles del año"], names)
    check("listas como cuota por ciclo; la de un elemento, diaria normal", [n[1:3] for n in names] == [["count", "cycle"], ["count", "cycle"], ["check", "weekdays"], ["count", "cycle"], ["count", "cycle"], ["count", "cycle"]], names)
    check("textos de la programación", names[0][3] == "3 de la lista por semana (cierra el domingo)" and names[1][3] == "10 de la lista por semana (cierra el viernes)" and names[4][3] == "4 de la lista al mes (cierra el día 1)" and names[5][3] == "2 de la lista al año (cierra el 31 de diciembre)", [n[3] for n in names])
    g = hab("🏋️ Gimnasio")
    U = {u[1]: u for u in units(g["id"])}
    check("semana del 8 nov cumplida (marcada a tiempo)", U["2026-11-08"][2] == "done" and U["2026-11-08"][5], U.get("2026-11-08"))
    check("semana del 15 nov cumplida aunque se marcó el lunes 16", U["2026-11-15"][2] == "done", U.get("2026-11-15"))
    check("semana del 22 nov cumplida con «Registrar la actividad de ayer»", U["2026-11-22"][2] == "done", U.get("2026-11-22"))
    check("semana del 1 nov no cumplida", U["2026-11-01"][2] == "missed", U.get("2026-11-01"))
    check("ciclo de lunes a domingo", U["2026-11-15"][0] == "2026-11-09" and U["2026-11-29"][0] == "2026-11-23", (U["2026-11-15"], U["2026-11-29"]))
    check("semana en curso: 1 de 3, pendiente", U["2026-11-29"][2:5] == ["pending", 1, 3], U["2026-11-29"])
    L = logs(g["id"])
    check("días anotados: el de la marca en semanas sin lista vista, y lo marcado hoy", L == {"2026-11-08": 1, "2026-11-15": 1, "2026-11-22": 1, "2026-11-23": 1}, L)
    st = pg.evaluate(f"{H}.computeStreaks({json.dumps(g['id'])})")
    check("racha de 3 semanas", st["current"] == 3 and st["kind"] == "week", st)
    w = hab("🏆🚶 6 km caminando esta semana")
    check("6 km: los 3 ya marcados se anotan el día de la última modificación", logs(w["id"]) == {"2026-11-22": 3}, logs(w["id"]))
    m_ = hab("Revisión del mes")
    Um = {u[1]: u for u in units(m_["id"])}
    check("mensual: ciclo del 2 nov al 1 dic con 2 de 4", Um["2026-12-01"][0] == "2026-11-02" and Um["2026-12-01"][2:5] == ["pending", 2, 4] and Um["2026-11-01"][2] == "done", Um)
    fn = hab("🔎📈 Revisar Finanzas")
    check("lista de un elemento: sigue como diaria normal", logs(fn["id"]) == {"2026-11-22": 1})

    # Martes: se marca el «Día 2»
    at(ms(2026, 11, 24, 9)); W["user"]["lastCron"] = iso(ms(2026, 11, 24, 7)); W["user"]["history"]["exp"].append({"date": ms(2026, 11, 24, 7), "value": 300})
    task("gym")["checklist"][1]["completed"] = True; task("gym")["updatedAt"] = "2026-11-24T08:50:00.000Z"
    # Miércoles (visto el miércoles): 3 pomodoros en un día
    sync()
    at(ms(2026, 11, 25, 18)); W["user"]["lastCron"] = iso(ms(2026, 11, 25, 7)); W["user"]["history"]["exp"].append({"date": ms(2026, 11, 25, 7), "value": 320})
    for k in range(3): task("pomo")["checklist"][k]["completed"] = True
    task("pomo")["updatedAt"] = "2026-11-25T17:40:00.000Z"
    sync()
    check("gimnasio: Día 2 anotado el martes", logs(g["id"]).get("2026-11-24") == 1, logs(g["id"]))
    pm = hab("🧠 Concentración Semanal")
    check("pomodoros: 3 en el mismo día", logs(pm["id"]).get("2026-11-25") == 3, logs(pm["id"]))
    Up = {u[1]: u for u in units(pm["id"])}
    check("pomodoros: semana del sábado al viernes, 3 de 10", Up["2026-11-27"][0] == "2026-11-21" and Up["2026-11-27"][2:5] == ["pending", 3, 10], Up["2026-11-27"])
    # Desmarcar en Habitica dentro del ciclo lo quita
    task("gym")["checklist"][1]["completed"] = False; at(ms(2026, 11, 25, 18, 5)); sync()
    check("desmarcar un elemento lo quita", "2026-11-24" not in logs(g["id"]), logs(g["id"]))
    task("gym")["checklist"][1]["completed"] = True; task("gym")["updatedAt"] = "2026-11-25T17:06:00.000Z"; at(ms(2026, 11, 25, 18, 7)); sync()

    # Calendario anual de la ficha
    pg.locator(".topnav").get_by_role("button", name="Estadísticas").click()
    pg.locator("#view select").first.select_option(label="🏋️ Gimnasio"); pg.wait_for_timeout(300)
    cell = lambda d: pg.evaluate(f"(()=>{{ const c=[...document.querySelectorAll('.hm-grid b')].find(b=>(b.getAttribute('data-tip')||'').startsWith({json.dumps(d)})); return c?c.className+' | '+c.getAttribute('data-tip'):null; }})()")
    def tipdate(d):
        y, m, dd = map(int, d.split("-")); return pg.evaluate(f"(()=>{{ const s={H}.__fmt? '' : ''; return ''; }})()")
    cls = pg.evaluate("""(()=>{ const out={}; for(const b of document.querySelectorAll('.hm-grid b')){ const t=b.getAttribute('data-tip')||''; const m=/(\\d+) de (\\w+)/.exec(t); if(m) out[m[1]+' de '+m[2]]=b.className.trim(); } return out; })()""")
    check("calendario: semana cumplida en claro y día anotado en oscuro", cls.get("9 de noviembre") == "pq" and cls.get("15 de noviembre") == "hd q1" and cls.get("22 de noviembre") == "hd q1" and cls.get("17 de noviembre") == "pq", {k: cls.get(k) for k in ["9 de noviembre", "15 de noviembre", "17 de noviembre", "22 de noviembre"]})
    check("calendario: semana no cumplida, el domingo en rojo", cls.get("1 de noviembre") == "l0" and cls.get("29 de octubre", "") == "", (cls.get("1 de noviembre"), cls.get("29 de octubre")))
    check("calendario: semana en curso sin color de cumplida", cls.get("23 de noviembre") == "hd q1" and cls.get("26 de noviembre") is not None, (cls.get("23 de noviembre"), cls.get("26 de noviembre")))
    tip = pg.evaluate("""(()=>{ for(const b of document.querySelectorAll('.hm-grid b')){ const t=b.getAttribute('data-tip')||''; if(/17 de noviembre/.test(t)) return t; } })()""")
    check("aviso del día: semana cumplida y recuento", "Semana cumplida" in tip and "Semana del 16 nov al 22 nov: 1 de 3 (dada por hecha en Habitica)" in tip, tip)
    lg = pg.locator(".hm + .legend, .legend").first.inner_text()
    check("leyenda de cuotas", "Periodo cumplido" in pg.locator("#view").inner_text() and "Días anotados" in pg.locator("#view").inner_text())
    pg.screenshot(path=f"{SHOTS}/listas_gimnasio.png", full_page=False)
    pg.locator("#view select").first.select_option(label="🧠 Concentración Semanal"); pg.wait_for_timeout(300)
    cls2 = pg.evaluate("""(()=>{ const out={}; for(const b of document.querySelectorAll('.hm-grid b')){ const t=b.getAttribute('data-tip')||''; const m=/(\\d+) de (\\w+)/.exec(t); if(m) out[m[1]+' de '+m[2]]=b.className.trim(); } return out; })()""")
    check("degradado: 3 en un día más oscuro", cls2.get("25 de noviembre","").startswith("hd q3") and cls2.get("20 de noviembre") == "hd q1" and cls2.get("16 de noviembre") == "pq", {k: cls2.get(k) for k in ["16 de noviembre", "20 de noviembre", "25 de noviembre"]})
    pg.locator(".chart-card", has_text="Lista por ciclo").screenshot(path=f"{SHOTS}/listas_ciclos.png")
    pg.locator(".card", has_text="Calendario").filter(has=pg.locator(".hm")).first.screenshot(path=f"{SHOTS}/listas_pomodoros_anual.png")
    # Calendario mensual
    pg.locator(".topnav").get_by_role("button", name="Calendario").click(); pg.wait_for_timeout(200)
    sel = pg.locator("#view select").first; sel.select_option(label="🏋️ Gimnasio"); pg.wait_for_timeout(300)
    mc = pg.evaluate("""(()=>{ const o={}; for(const b of document.querySelectorAll('.cday')){ const n=b.querySelector('.n'); if(n&&!b.classList.contains('empty')) o[n.textContent]=[...b.classList].filter(c=>c.startsWith('h-')).join(' '); } return o; })()""")
    check("calendario del mes: claro y oscuro", mc.get("17") == "h-pdone" and mc.get("15") == "h-done h-q1" and mc.get("25") == "h-done h-q1" and mc.get("24") == "h-free" and mc.get("1") == "h-missed", {k: mc.get(k) for k in ["1", "15", "17", "24", "25"]})
    pg.screenshot(path=f"{SHOTS}/listas_calendario.png", full_page=False)
    # Fin del ciclo: Habitica vacía la lista; lo anotado se queda
    at(ms(2026, 11, 30, 9)); W["user"]["lastCron"] = iso(ms(2026, 11, 30, 7)); W["user"]["history"]["exp"].append({"date": ms(2026, 11, 30, 7), "value": 400})
    for it in task("gym")["checklist"]: it["completed"] = False
    task("gym")["history"].append({"date": ms(2026, 11, 30, 7), "value": 1, "isDue": True, "completed": False})
    sync()
    L = logs(g["id"]); U = {u[1]: u for u in units(g["id"])}
    check("al cambiar de semana se conserva lo anotado", L.get("2026-11-23") == 1 and L.get("2026-11-25") == 1, L)
    check("semana del 29 nov: 2 de 3, no cumplida", U["2026-11-29"][2:5] == ["missed", 2, 3], U["2026-11-29"])
    # Fusión de dos dispositivos
    mg = pg.evaluate(f"""(()=>{{ const H={H}; const s=H.state; const A=JSON.parse(JSON.stringify(s)), B=JSON.parse(JSON.stringify(s));
      A.habitica.checks['gym|i0|2026-12-06']=['2026-11-28','2026-11-28T10:00:00.000Z'];
      B.habitica.checks['gym|i0|2026-12-06']=['2026-11-29','2026-11-29T10:00:00.000Z'];
      B.habitica.checks['gym|i1|2026-12-06']=['2026-11-29','2026-11-29T11:00:00.000Z'];
      const k=Object.keys(A.habitica.checks).find(k=>k.startsWith('gym|i0|2026-11-29')); B.deleted['hchk:'+k]='2030-01-01T00:00:00.000Z';
      const m=H.mergeStates(A,B); return [m.habitica.checks['gym|i0|2026-12-06'],!!m.habitica.checks['gym|i1|2026-12-06'],k in m.habitica.checks]; }})()""")
    check("dos dispositivos: gana lo visto antes y lo quitado no vuelve", mg == [["2026-11-28", "2026-11-28T10:00:00.000Z"], True, False], mg)
    check("sin errores", not errs, errs)
    b.close()

bad = [r for r in results if not r[0]]
for ok, n, info in results: print(("OK   " if ok else "FALLO"), n, "" if ok else f"-> {info}")
print(f"\n{len(results) - len(bad)}/{len(results)} correctas")
sys.exit(1 if bad else 0)
