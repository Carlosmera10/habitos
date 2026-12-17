"""Pruebas de los casos límite de la sección 5.5 (y algunas más) sobre window.__habitos."""
import json, sys
from playwright.sync_api import sync_playwright

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
results = []

def H(id, start, schedule, **kw):
    h = {"id": id, "name": id, "startDate": start, "schedule": schedule, "kind": "check"}
    h.update(kw)
    return h

def L(hid, *dates, **kw):
    return [dict({"habitId": hid, "date": d, "value": 1, "updatedAt": "2026-01-01T00:00:00.000Z"}, **kw) for d in dates]

def rng(a, b):
    import datetime as dt
    d = dt.date.fromisoformat(a); e = dt.date.fromisoformat(b); out = []
    while d <= e:
        out.append(d.isoformat()); d += dt.timedelta(days=1)
    return out

def check(name, got, exp):
    ok = got == exp
    results.append((ok, name, got, exp))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    ctx = b.new_context(timezone_id="Europe/Madrid", locale="es-ES")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")

    def run(today, st, expr):
        return pg.evaluate("async ([t, st]) => { const X = window.__habitos; X.setToday(t); await X.setState(st); return (" + expr + "); }", [today, st])   # sin eval(): la CSP de la app lo prohíbe

    # 1 y 2
    st = {"habits": [H("d", "2026-11-10", {"type": "daily"})], "logs": L("d", "2026-11-10", "2026-11-11", "2026-11-12")}
    check("1 diario hoy=12", run("2026-11-12", st, "X.computeStreaks('d').current"), 3)
    check("2a hoy=13 sin registrar (viva)", run("2026-11-13", st, "X.computeStreaks('d').current"), 3)
    r = run("2026-11-14", st, "(()=>{const s=X.computeStreaks('d'); return [s.current,s.best]})()")
    check("2b hoy=14 sin registrar: racha 0 y mejor 3", r, [0, 3])
    # 3
    st = {"habits": [H("w", "2026-11-02", {"type": "weekdays", "days": [1, 3, 5]})], "logs": L("w", "2026-11-02", "2026-11-04", "2026-11-06", "2026-11-09")}
    check("3 L-X-V: racha 4", run("2026-11-09", st, "X.computeStreaks('w').current"), 4)
    check("3b martes no toca (isDue)", run("2026-11-09", st, "[X.isDue('w','2026-11-03'), X.isDue('w','2026-11-04')]"), [False, True])
    # 4
    logs = L("t", "2026-10-12", "2026-10-13", "2026-10-14") + L("t", "2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22") + L("t", "2026-10-26", "2026-10-27") + L("t", "2026-11-02", "2026-11-03", "2026-11-04")
    st = {"habits": [H("t", "2026-10-12", {"type": "timesPerWeek", "times": 3})], "logs": logs}
    r = run("2026-11-09", st, "(()=>{const s=X.computeStreaks('t'); return [s.current,s.best,s.kind]})()")
    check("4 3/semana 3,4,2,3: actual 1, mejor 2", r, [1, 2, "week"])
    r = run("2026-11-06", st, "(()=>{const s=X.computeStreaks('t'); return [s.current,s.best]})()")
    check("4b semana en curso ya cumplida cuenta", r, [1, 2])
    # semana en curso que aún puede cumplirse no rompe; si ya no puede, rompe
    st2 = {"habits": [H("t", "2026-10-12", {"type": "timesPerWeek", "times": 3})], "logs": L("t", "2026-10-12", "2026-10-13", "2026-10-14", "2026-10-19")}
    check("4c miércoles con 1 registro: aún puede (racha 1)", run("2026-10-21", st2, "X.computeStreaks('t').current"), 1)
    check("4d domingo con 1 registro: ya no puede (racha 0)", run("2026-10-25", st2, "X.computeStreaks('t').current"), 0)
    st3 = {"habits": [H("t", "2026-10-12", {"type": "timesPerWeek", "times": 3})], "logs": L("t", "2026-10-12", "2026-10-12", "2026-10-13")}
    check("4e varios registros el mismo día cuentan uno", run("2026-10-19", st3, "X.unitsOf('t')[0].count"), 2)
    # 5
    st = {"habits": [H("p", "2026-11-01", {"type": "daily"})], "logs": L("p", "2026-11-01", "2026-11-02", "2026-11-04"), "skips": [{"habitId": "p", "date": "2026-11-03"}]}
    check("5 pausa día 3: racha 3", run("2026-11-04", st, "X.computeStreaks('p').current"), 3)
    # 6
    st = {"habits": [H("m", "2026-09-10", {"type": "daily"})], "logs": L("m", *rng("2026-09-10", "2026-09-24"))}
    r = run("2026-10-05", st, "(()=>{const c=X.compliance('m','2026-09-01','2026-09-30'); return [c.sum,c.n,new Intl.NumberFormat('es-ES',{style:'percent',minimumFractionDigits:1,maximumFractionDigits:1}).format(c.value)]})()")
    check("6 cumplimiento del mes 15/21 = 71,4 %", r, [15, 21, "71,4 %"])
    # 7
    st = {"habits": [H("q", "2026-11-05", {"type": "timesPerWeek", "times": 3})], "logs": L("q", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10", "2026-11-11")}
    r = run("2026-11-16", st, "(()=>{const c=X.compliance('q','2026-11-01','2026-11-16'); return [c.value,c.n,X.computeStreaks('q').current]})()")
    check("7 primera semana parcial no cuenta (100 %, 1 semana, racha 1)", r, [1, 1, 1])
    # 8 cambio de hora
    st = {"habits": [H("v", "2026-03-25", {"type": "daily"})], "logs": L("v", *rng("2026-03-25", "2026-03-31"))}
    check("8a racha cruza el 29/03/2026", run("2026-03-31", st, "X.computeStreaks('v').current"), 7)
    st = {"habits": [H("v", "2026-10-22", {"type": "daily"})], "logs": L("v", *rng("2026-10-22", "2026-10-28"))}
    check("8b racha cruza el 25/10/2026", run("2026-10-28", st, "X.computeStreaks('v').current"), 7)
    st = {"habits": [H("e", "2026-03-27", {"type": "everyN", "n": 2})], "logs": L("e", "2026-03-27", "2026-03-29", "2026-03-31")}
    check("8c cada 2 días cruzando el cambio de hora", run("2026-03-31", st, "[X.computeStreaks('e').current, X.isDue('e','2026-03-30')]"), [3, False])
    # 9
    st = {"habits": [H("x", "2026-11-01", {"type": "daily"})], "logs": [
        {"habitId": "x", "date": "2026-11-02", "value": 1, "note": "vieja", "updatedAt": "2026-11-02T08:00:00Z"},
        {"habitId": "x", "date": "2026-11-02", "value": 1, "note": "nueva", "updatedAt": "2026-11-02T09:00:00Z"},
        {"habitId": "x", "date": "2026-11-20", "value": 1}]}
    r = run("2026-11-17", st, "X.state.logs.map(l=>l.date+':'+l.note)")
    check("9 duplicado queda uno (el más reciente) y fecha futura rechazada", r, ["2026-11-02:nueva"])
    # 10
    hist = [{"from": "2026-11-01", "schedule": {"type": "daily"}}, {"from": "2026-11-09", "schedule": {"type": "weekdays", "days": [1, 3, 5]}}]
    st = {"habits": [H("s", "2026-11-01", {"type": "weekdays", "days": [1, 3, 5]}, scheduleHistory=hist)], "logs": L("s", *rng("2026-11-01", "2026-11-08"), "2026-11-09", "2026-11-11", "2026-11-13", "2026-11-16")}
    r = run("2026-11-16", st, "(()=>{const c=X.compliance('s','2026-11-01','2026-11-16'); return [X.computeStreaks('s').current,c.sum,c.n]})()")
    check("10 programación de entonces (8 diarios + 4 L-X-V)", r, [12, 12, 12])
    st0 = {"habits": [H("s", "2026-11-01", {"type": "daily"})], "logs": L("s", *rng("2026-11-01", "2026-11-08"))}
    r = run("2026-11-08", st0, "X.state.habits[0].scheduleHistory.length")
    check("10b sin scheduleHistory se rellena", r, 1)
    # 11 archivado: comprobado en la interfaz (test_ui). Aquí: conserva registros
    st = {"habits": [H("a", "2026-11-01", {"type": "daily"}, archived=True)], "logs": L("a", "2026-11-01", "2026-11-02")}
    check("11 archivado conserva historial", run("2026-11-05", st, "[X.state.habits[0].archived, X.state.logs.length]"), [True, 2])
    # 12
    st = {"habits": [H("ok", "2026-11-01", {"type": "daily"}), {"name": 5}, None, {"id": "raro", "startDate": "2026-02-31", "schedule": {"type": "weekdays", "days": [9]}}],
          "logs": [{"habitId": "fantasma", "date": "2026-11-02"}, {"habitId": "ok", "date": "2026-13-01"}, {"habitId": "ok", "date": "no"}, {"habitId": "ok", "date": "2026-11-02", "value": "abc"},
                   {"habitId": "ok", "date": "2026-11-03", "value": "1,5"}, {"habitId": "ok", "date": "2026-11-04"}],
          "skips": [{"habitId": "fantasma", "date": "2026-11-02"}, {"habitId": "ok", "date": "x"}], "categories": "mal", "settings": None}
    r = run("2026-11-05", st, "(()=>{const s=X.state; return [s.habits.length, s.logs.map(l=>l.date), s.skips.length, s.habits.find(h=>h.id==='raro').schedule.type, s.categories.length]})()")
    check("12 JSON con registros huérfanos y fechas inválidas", r, [3, ["2026-11-03", "2026-11-04"], 0, "daily", 7])
    # Extra: números con coma y punto
    check("parseNum acepta , y .", pg.evaluate("['1,5','1.5','2','1.000,25','x'].map(v=>{const n=window.__habitos.parseNum(v); return isNaN(n)?'NaN':n;})"), [1.5, 1.5, 2, 1000.25, 'NaN'])
    # Extra: fusionar respeta borrados y gana el más reciente
    a = {"habits": [H("f", "2026-11-01", {"type": "daily"}, updatedAt="2026-11-05T00:00:00Z")], "logs": L("f", "2026-11-01", updatedAt="2026-11-01T10:00:00Z"),
         "deleted": {"log:f|2026-11-02": "2026-11-03T00:00:00Z"}}
    bst = {"habits": [H("f", "2026-11-01", {"type": "daily"}, name="Nuevo nombre", updatedAt="2026-11-06T00:00:00Z")], "logs": L("f", "2026-11-02", updatedAt="2026-11-02T10:00:00Z") + L("f", "2026-11-03", updatedAt="2026-11-03T10:00:00Z")}
    r = pg.evaluate("([a,b])=>{ window.__habitos.setToday('2026-11-05'); const m=window.__habitos.mergeStates(a,b); return [m.habits[0].name, m.logs.map(l=>l.date).sort()]; }", [a, bst])
    check("fusionar: gana el más reciente y lo borrado no reaparece", r, ["Nuevo nombre", ["2026-11-01", "2026-11-03"]])
    check("sin errores de JavaScript", errs, [])
    b.close()

fails = 0
for ok, name, got, exp in results:
    print(("OK   " if ok else "FALLO"), name, "" if ok else f"-> obtenido {got!r}, esperado {exp!r}")
    fails += (not ok)
print(f"\n{len(results)-fails}/{len(results)} correctas")
sys.exit(1 if fails else 0)
