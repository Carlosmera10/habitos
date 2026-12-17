"""Normas de la API: X-Client y llamadas automáticas espaciadas."""
import json, datetime as dt, time
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_panel.py")).read()
exec(src[:src.index("with sync_playwright() as p:")])
from playwright.sync_api import sync_playwright
H = "window.__habitos"; SEEN = []
def route2(route):
    SEEN.append((time.time(), route.request.url.split("/api/v3", 1)[1], route.request.headers.get("x-client")))
    return hab_route(route)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    ctx = b.new_context(timezone_id="Europe/Madrid", locale="es-ES"); ctx.route("https://habitica.com/**", route2); ctx.route("https://habitica-assets.s3.amazonaws.com/**", asset_route)
    pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime.fromtimestamp(W["now"] / 1000, UTC))
    pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    pg.evaluate(f"()=>{{ localStorage.setItem('habitos_v1_hab',JSON.stringify({{userId:{json.dumps(UID)},token:{json.dumps(TOK)},lastPull:''}})); }}")
    pg.reload(); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
    pg.evaluate(f"async()=>{{ const H={H}; for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); await H.habSync({{force:true}}); for(let i=0;i<200&&H.habRt.busy;i++) await new Promise(r=>setTimeout(r,50)); }}")
    check("X-Client en todas las llamadas", SEEN and all(x[2] == "9c7f051c-08f8-4eab-b3a7-d194cb165944-habitos" for x in SEEN), set(x[2] for x in SEEN))
    n0 = len(SEEN)
    pg.evaluate(f"async()=>{{ await {H}.habSync({{quiet:true,auto:true}}); }}")
    auto = SEEN[n0:]
    gaps = [round(auto[i][0] - auto[i - 1][0], 2) for i in range(1, len(auto))]
    check("automática: llamadas espaciadas 2,5 s", len(auto) >= 4 and min(gaps) >= 2.3, gaps)
    t0 = time.time(); n1 = len(SEEN)
    pg.evaluate(f"async()=>{{ await {H}.habSync({{force:true}}); }}")
    check("manual: sin esperas", time.time() - t0 < 2.5 and len(SEEN) > n1, round(time.time() - t0, 2))
    ctx.close()
for ok, n, i in results: print(("OK   " if ok else "FALLO") + " " + n + ("" if ok else "  " + str(i)[:300]))
print(f"{sum(1 for r in results if r[0])}/{len(results)} correctas")
