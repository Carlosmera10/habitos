"""Pruebas de la fase 3: «Evitar», puntuación, ficha del hábito, análisis, tablas y varios días."""
import sys, json, datetime as dt
from playwright.sync_api import sync_playwright
from datos import synthetic

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
def rng(a, b):
    d = dt.date.fromisoformat(a); e = dt.date.fromisoformat(b); out = []
    while d <= e: out.append(d.isoformat()); d += dt.timedelta(days=1)
    return out

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False, dark=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES", color_scheme="dark" if dark else "light", accept_downloads=True)
        if mobile: kw.update(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); pg = ctx.new_page()
        pg.clock.set_fixed_time(dt.datetime(2026, 11, 17, 10, 0, 0))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        return ctx, pg
    def run(pg, st, expr, t="2026-11-17"):
        return pg.evaluate("async ([t,st])=>{ const X=window.__habitos; X.setToday(t); await X.setState(st); return (" + expr + "); }", [t, st])   # sin eval(): la CSP de la app lo prohíbe

    # ---------- Cálculo ----------
    ctx, pg = new()
    av = {"habits": [{"id": "e", "name": "Sin dulces", "kind": "avoid", "startDate": "2026-11-10", "schedule": {"type": "daily"}}],
          "logs": [{"habitId": "e", "date": "2026-11-13"}]}
    r = run(pg, av, "(()=>{const s=X.computeStreaks('e'), c=X.compliance('e','2026-11-10','2026-11-16'); return [s.current,s.best,c.sum,c.n];})()")
    check("Evitar: racha limpia 3 (hoy no cuenta aún), mejor 3, 6 de 7 días limpios", r == [3, 3, 6, 7], r)
    r = run(pg, {"habits": av["habits"], "logs": av["logs"] + [{"habitId": "e", "date": "2026-11-17"}]}, "X.computeStreaks('e').current")
    check("Evitar: una recaída hoy rompe la racha", r == 0, r)
    r = run(pg, {"habits": av["habits"], "logs": av["logs"], "skips": [{"habitId": "e", "date": "2026-11-14"}]}, "X.computeStreaks('e').current")
    check("Evitar: la pausa ni suma ni rompe", r == 2, r)
    r = run(pg, {"habits": [{"id": "e", "name": "x", "kind": "avoid", "startDate": "2026-11-10", "schedule": {"type": "timesPerWeek", "times": 3}}]}, "X.state.habits[0].schedule.type")
    check("Evitar no admite «X veces por semana» (pasa a diario)", r == "daily", r)
    r = run(pg, {"habits": [{"id": "e", "name": "x", "kind": "avoid", "startDate": "2026-11-02", "schedule": {"type": "weekdays", "days": [1, 2, 3, 4]}}], "logs": [{"habitId": "e", "date": "2026-11-07"}]},
            "[X.computeStreaks('e').current, X.dayGlobal('2026-11-07',X.state.habits).st]")
    check("Evitar: una recaída en un día que no toca no rompe", r == [9, "off"], r)
    # Puntuación
    one = lambda logs, start="2026-08-01": {"habits": [{"id": "s", "name": "s", "startDate": start, "schedule": {"type": "daily"}}], "logs": [{"habitId": "s", "date": d} for d in logs]}
    r = run(pg, one(rng("2026-11-04", "2026-11-16"), "2026-11-04"), "X.scoreAt(X.scoreSeries('s'),'2026-11-17')")
    check("puntuación: 13 días cumplidos desde cero ≈ 50 % (vida media de 13 días)", abs(r - 0.5) < 0.01, r)
    r = run(pg, one(rng("2026-08-01", "2026-11-16")), "X.scoreAt(X.scoreSeries('s'),'2026-11-17')")
    check("puntuación: todo cumplido durante meses ≈ 100 %", r > 0.99, r)
    r = run(pg, one([]), "X.scoreAt(X.scoreSeries('s'),'2026-11-17')")
    check("puntuación: nada cumplido = 0 %", r == 0, r)
    # Relaciones
    days = rng("2026-09-01", "2026-11-16")
    sel = [d for i, d in enumerate(days) if i % 3 != 0]
    st = {"habits": [{"id": "a", "name": "A", "startDate": "2026-09-01", "schedule": {"type": "daily"}}, {"id": "b", "name": "B", "startDate": "2026-09-01", "schedule": {"type": "daily"}}],
          "logs": [{"habitId": "a", "date": d} for d in sel] + [{"habitId": "b", "date": d} for d in sel]}
    r = run(pg, st, "(()=>{ const r=X.relations(X.state.habits,'2026-09-01','2026-11-17')[0]; return [r.p1,r.p0]; })()")
    check("relaciones: dos hábitos que siempre van juntos (100 % frente a 0 %)", r == [1, 0], r)
    r = run(pg, st, "(()=>{ const t=X.buildTable('resumen'); return [t.rows.length, t.cols.length]; })()")
    check("tabla resumen: una fila por hábito", r[0] == 2, r)
    check("sin errores (cálculo)", not pg.errs, pg.errs)
    ctx.close()

    b.close()

fails = 0
for ok, name, info in results:
    print(("OK   " if ok else "FALLO"), name, "" if ok else f"-> {info}")
    fails += (not ok)
print(f"\n{len(results)-fails}/{len(results)} correctas")
sys.exit(1 if fails else 0)
