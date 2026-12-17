"""Frecuencias nuevas, mejoras (identidad, señal, versión mínima, momento del día, no falles dos veces, hitos, ánimo, plantillas) y diseño."""
import sys, datetime as dt
from playwright.sync_api import sync_playwright
from datos import synthetic_v2

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
def rng(a, b):
    d = dt.date.fromisoformat(a); e = dt.date.fromisoformat(b); out = []
    while d <= e: out.append(d.isoformat()); d += dt.timedelta(days=1)
    return out
def L(hid, *ds, **kw): return [dict({"habitId": hid, "date": d}, **kw) for d in ds]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False, dark=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES", color_scheme="dark" if dark else "light")
        if mobile: kw.update(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime(2026, 11, 17, 10, 0, 0))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        return ctx, pg
    def run(pg, st, expr, t="2026-11-17"):
        return pg.evaluate("async ([t,st])=>{ const X=window.__habitos; X.setToday(t); await X.setState(st); return (" + expr + "); }", [t, st])   # sin eval(): la CSP de la app lo prohíbe
    S = "(()=>{const s=X.computeStreaks('x'); return [s.current,s.best,s.kind];})()"

    # ---------- Frecuencias ----------
    ctx, pg = new()
    hab = lambda sch, start, **kw: {"habits": [dict({"id": "x", "name": "x", "startDate": start, "schedule": sch}, **kw)]}
    st = hab({"type": "timesPerMonth", "times": 4}, "2026-08-01")
    st["logs"] = L("x", *rng("2026-08-01", "2026-08-05")) + L("x", *rng("2026-09-03", "2026-09-06")) + L("x", *rng("2026-10-10", "2026-10-13")) + L("x", "2026-11-02", "2026-11-03")
    check("4 veces al mes: 3 meses seguidos (noviembre aún se puede)", run(pg, st, S) == [3, 3, "month"], run(pg, st, S))
    check("texto de la racha en meses", run(pg, st, "X.computeStats('x').kind") == "month")
    st["logs"] = [l for l in st["logs"] if not l["date"].startswith("2026-10-1")]
    check("4 veces al mes: octubre sin cumplir rompe", run(pg, st, S) == [0, 2, "month"], run(pg, st, S))
    st = hab({"type": "timesPerMonth", "times": 4}, "2026-08-10"); st["logs"] = L("x", "2026-08-11") + L("x", *rng("2026-09-01", "2026-09-04"))
    r = run(pg, st, "(()=>{const c=X.compliance('x','2026-08-01','2026-10-31'); return [c.n, X.computeStreaks('x').best];})()")
    check("mes incompleto al empezar: no cuenta en el % ni rompe", r == [2, 1], r)
    st = hab({"type": "timesPerYear", "times": 2}, "2024-01-01"); st["logs"] = L("x", "2024-03-01", "2024-09-01", "2025-02-01", "2025-05-01", "2025-08-01", "2026-04-01")
    check("2 veces al año: 2 años seguidos (2026 aún se puede)", run(pg, st, S) == [2, 2, "year"], run(pg, st, S))
    st = hab({"type": "timesPerDays", "times": 7, "days": 14}, "2026-10-06")
    st["logs"] = L("x", *rng("2026-10-06", "2026-10-12")) + L("x", *rng("2026-10-20", "2026-10-27")) + L("x", *rng("2026-11-03", "2026-11-08"))
    r = run(pg, st, "X.unitsOf('x').map(u=>u.start+':'+u.status)")
    check("7 veces cada 14 días: periodos desde el inicio", r == ["2026-10-06:done", "2026-10-20:done", "2026-11-03:missed", "2026-11-17:pending"], r)
    check("7 veces cada 14 días: racha 0, mejor 2", run(pg, st, S) == [0, 2, "block"], run(pg, st, S))
    st = hab({"type": "monthDays", "days": [1, 15, 31]}, "2026-01-01")
    r = run(pg, st, "['2026-02-28','2026-04-30','2026-03-31','2026-03-30','2026-11-15','2026-11-16'].map(d=>X.isDue('x',d))")
    check("días del mes: 31 = último día en meses cortos", r == [True, True, True, False, True, False], r)
    check("texto de días del mes", run(pg, st, "X.state.habits[0].schedule.type") == "monthDays")
    r = run(pg, hab({"type": "timesPerMonth", "times": 3}, "2026-01-01", kind="avoid"), "X.state.habits[0].schedule.type")
    check("Evitar no admite cuotas por periodo", r == "daily", r)
    st = hab({"type": "timesPerMonth", "times": 2}, "2026-01-01"); st["logs"] = L("x", *[f"2026-{m:02d}-05" for m in range(1, 11)] + [f"2026-{m:02d}-20" for m in range(1, 11)])
    check("puntuación con cuota mensual", run(pg, st, "X.scoreAt(X.scoreSeries('x'),'2026-11-17')") > 0.8)
    # ---------- Modelo de mejoras ----------
    st = {"habits": [{"id": "x", "name": "x", "startDate": "2026-10-01", "schedule": {"type": "daily"}, "tod": "raro", "cue": " Después del café ", "mini": 5, "identity": "Soy alguien que lee"},
                     {"id": "q", "name": "q", "kind": "count", "target": {"amount": 2}, "startDate": "2026-10-01", "schedule": {"type": "daily"}}],
          "logs": [{"habitId": "x", "date": "2026-11-01", "mini": True}, {"habitId": "q", "date": "2026-11-01", "value": 2, "mini": True}],
          "moods": [{"date": "2026-11-01", "value": 4}, {"date": "2026-11-02", "value": 0}, {"date": "2026-11-03", "value": 6}, {"date": "2026-11-20", "value": 3}, {"date": "x", "value": 3}]}
    r = run(pg, st, "(()=>{const s=X.state, h=s.habits[0]; return [h.tod,h.cue,h.mini,h.identity,s.logs.find(l=>l.habitId==='x').mini,s.logs.find(l=>l.habitId==='q').mini,s.moods.map(m=>m.date)];})()")
    check("normalizar: momento, señal, versión mínima, identidad y ánimo", r == ["any", "Después del café", "", "Soy alguien que lee", True, False, ["2026-11-01"]], r)
    days = rng("2026-09-01", "2026-11-16")
    st = {"habits": [{"id": "x", "name": "Entrenar", "startDate": "2026-09-01", "schedule": {"type": "daily"}}],
          "logs": L("x", *[d for i, d in enumerate(days) if i % 2 == 0]), "moods": [{"date": d, "value": 5 if i % 2 == 0 else 2} for i, d in enumerate(days)]}
    r = run(pg, st, "(()=>{ const m=window.__habitos.moodStats(X.state.habits,'2026-09-01','2026-11-17'); return [m.rel[0].with,m.rel[0].without]; })()")
    check("ánimo: correlación con el hábito (5 con, 2 sin)", r == [5, 2], r)
    a = {"habits": [], "moods": [{"date": "2026-11-01", "value": 2, "updatedAt": "2026-11-01T10:00:00Z"}]}
    bb = {"habits": [], "moods": [{"date": "2026-11-01", "value": 5, "updatedAt": "2026-11-02T10:00:00Z"}, {"date": "2026-11-02", "value": 3, "updatedAt": "2026-11-02T10:00:00Z"}]}
    r = pg.evaluate("([a,b])=>window.__habitos.mergeStates(a,b).moods.map(m=>m.date+':'+m.value).sort()", [a, bb])
    check("fusionar el ánimo (gana el más reciente)", r == ["2026-11-01:5", "2026-11-02:3"], r)
    check("sin errores (cálculo)", not pg.errs, pg.errs)
    ctx.close()

    b.close()

fails = 0
for ok, name, info in results:
    print(("OK   " if ok else "FALLO"), name, "" if ok else f"-> {info}")
    fails += (not ok)
print(f"\n{len(results)-fails}/{len(results)} correctas")
sys.exit(1 if fails else 0)
