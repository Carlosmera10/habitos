"""Pruebas de la fase 2: calendario y estadísticas."""
import sys, os, datetime as dt
from playwright.sync_api import sync_playwright
from datos import synthetic

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))
def L(hid, *dates): return [{"habitId": hid, "date": d} for d in dates]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False, dark=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES", color_scheme="dark" if dark else "light")
        if mobile: kw.update(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); pg = ctx.new_page()
        pg.clock.set_fixed_time(dt.datetime(2026, 11, 17, 10, 0, 0))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        return ctx, pg

    # ---------- Cálculo ----------
    ctx, pg = new()
    st = {"habits": [
            {"id": "a", "name": "A", "startDate": "2026-11-02", "schedule": {"type": "daily"}},
            {"id": "b", "name": "B", "startDate": "2026-11-02", "schedule": {"type": "weekdays", "days": [1, 3, 5]}},
            {"id": "c", "name": "C", "startDate": "2026-11-02", "schedule": {"type": "timesPerWeek", "times": 2}},
            {"id": "q", "name": "Q", "kind": "count", "target": {"amount": 8}, "startDate": "2026-11-02", "schedule": {"type": "daily"}}],
          "logs": L("a", "2026-11-02", "2026-11-03", "2026-11-04") + L("b", "2026-11-02") + L("c", "2026-11-03") +
                  [{"habitId": "q", "date": "2026-11-02", "value": 8}, {"habitId": "q", "date": "2026-11-03", "value": 3}],
          "skips": [{"habitId": "a", "date": "2026-11-05"}, {"habitId": "b", "date": "2026-11-06"}, {"habitId": "q", "date": "2026-11-05"}, {"habitId": "q", "date": "2026-11-06"}]}
    pg.evaluate("async st=>{ window.__habitos.setToday('2026-11-17'); await window.__habitos.setState(st); }", st)
    G = lambda d: pg.evaluate(f"(()=>{{const X=window.__habitos; const r=X.dayGlobal('{d}',X.state.habits); return [r.st,r.done,r.due,r.paused];}})()")
    check("día con todos cumplidos (lun 2: A, B, Q)", G("2026-11-02") == ["all", 3, 3, 0], G("2026-11-02"))
    check("día con algunos (mar 3: A y C sí, Q parcial)", G("2026-11-03") == ["some", 2, 3, 0], G("2026-11-03"))
    check("día con ninguno (vie 13)", G("2026-11-13") == ["none", 0, 3, 0], G("2026-11-13"))
    check("día con pausa total (vie 6: A sin pausa → ninguno)", G("2026-11-06")[0] == "none", G("2026-11-06"))
    check("pausas cuentan aparte (jue 5: A y Q en pausa)", G("2026-11-05") == ["pause", 0, 0, 2], G("2026-11-05"))
    check("hoy sin hacer = pendiente", G("2026-11-17")[0] == "pending", G("2026-11-17"))
    check("día futuro", G("2026-11-20")[0] == "future")
    check("día anterior al inicio = no tocaba", G("2026-11-01")[0] == "off")
    H = lambda h, d: pg.evaluate(f"window.__habitos.habitDay(window.__habitos.state.habits.find(x=>x.id==='{h}'),'{d}').st")
    check("habitDay: hecho / parcial / no cumplido / pausa / no tocaba / libre",
          [H("q", "2026-11-02"), H("q", "2026-11-03"), H("q", "2026-11-04"), H("q", "2026-11-05"), H("b", "2026-11-03"), H("c", "2026-11-04")] ==
          ["done", "partial", "missed", "pause", "off", "free"])
    mc = pg.evaluate("(()=>{const X=window.__habitos; const c=X.monthCompliance(X.state.habits.filter(h=>h.id==='a'),2026,10); return [c.sum,c.n];})()")
    check("cumplimiento de noviembre de A: 3 de 14 (sin la pausa ni hoy)", mc == [3, 14], mc)
    check("mes futuro sin datos", pg.evaluate("window.__habitos.monthCompliance(window.__habitos.state.habits,2026,11)") is None)
    check("sin errores (cálculo)", not pg.errs, pg.errs)
    ctx.close()

    b.close()

fails = 0
for ok, name, info in results:
    print(("OK   " if ok else "FALLO"), name, "" if ok else f"-> {info}")
    fails += (not ok)
print(f"\n{len(results)-fails}/{len(results)} correctas")
sys.exit(1 if fails else 0)
