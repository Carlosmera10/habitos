"""Sincronización con un GitHub simulado (dos dispositivos) y registro de días pasados."""
import sys, json, re, datetime as dt
from playwright.sync_api import sync_playwright
from datos import synthetic

URL = __import__("os").environ.get("HABITOS_URL", "http://localhost:8765/index.html?nosw")
SHOTS = __import__("os").environ.get("SHOTS", "/tmp/habitos_capturas"); __import__("os").makedirs(SHOTS, exist_ok=True)
results = []
def check(name, cond, info=""): results.append((bool(cond), name, info))

GISTS = {}; CALLS = []
TOKEN = "github_pat_PRUEBA"
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept", "Access-Control-Allow-Methods": "GET, POST, PATCH, OPTIONS"}
def gh_route(route):
    req = route.request; path = req.url.split("api.github.com", 1)[1]; m = req.method
    CALLS.append((m, path))
    if m == "OPTIONS": return route.fulfill(status=204, headers=CORS)
    if req.headers.get("authorization") != "Bearer " + TOKEN:
        return route.fulfill(status=401, headers=CORS, json={"message": "Bad credentials"})
    if m == "GET" and path.startswith("/gists?"):
        return route.fulfill(status=200, headers=CORS, json=[{"id": k, "created_at": g["created_at"], "files": {n: {"filename": n} for n in g["files"]}} for k, g in GISTS.items()])
    mm = re.match(r"^/gists/([^/?]+)$", path)
    if mm and m == "GET":
        g = GISTS.get(mm.group(1))
        if not g: return route.fulfill(status=404, headers=CORS, json={})
        return route.fulfill(status=200, headers=CORS, json={"id": mm.group(1), "files": {n: {"content": c, "truncated": False} for n, c in g["files"].items()}})
    if mm and m == "PATCH":
        body = json.loads(req.post_data); g = GISTS[mm.group(1)]
        for n, f in body["files"].items(): g["files"][n] = f["content"]
        return route.fulfill(status=200, headers=CORS, json={"id": mm.group(1)})
    if path == "/gists" and m == "POST":
        body = json.loads(req.post_data); gid = "g%d" % (len(GISTS) + 1)
        GISTS[gid] = {"created_at": "2026-11-17T10:00:00Z", "public": body["public"], "desc": body["description"], "files": {n: f["content"] for n, f in body["files"].items()}}
        return route.fulfill(status=201, headers=CORS, json={"id": gid})
    return route.fulfill(status=500, headers=CORS, json={})

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME", "/usr/bin/google-chrome"), args=["--no-sandbox"])
    def new(mobile=False):
        kw = dict(timezone_id="Europe/Madrid", locale="es-ES", accept_downloads=True)
        if mobile: kw.update(viewport={"width": 361, "height": 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
        else: kw.update(viewport={"width": 1440, "height": 900})
        ctx = b.new_context(**kw); ctx.route("https://api.github.com/**", gh_route)
        pg = ctx.new_page(); pg.clock.set_fixed_time(dt.datetime(2026, 11, 17, 10, 0, 0))
        pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (window.__habitos && window.__habitos.state)")
        return ctx, pg
    def settings(pg, mobile):
        if mobile:
            pg.locator(".bottom-nav").get_by_role("button", name="Más").click(); pg.locator("dialog").get_by_role("button", name="Ajustes").click()
        else: pg.locator(".topnav").get_by_role("button", name="Ajustes").click()
    def activate(pg, token, p1, p2=None):
        box = pg.locator("#syncBox")
        box.get_by_label("Token de GitHub").fill(token); box.get_by_label("Contraseña de cifrado").fill(p1); box.get_by_label("Repite la contraseña").fill(p2 or p1)
        box.get_by_role("button", name=re.compile("Activar sincronización|Guardar cambios")).click()
        pg.wait_for_function("() => (!document.querySelector('#syncBox [data-k=act]').disabled)", timeout=60000)
        pg.wait_for_timeout(200)
        return box.locator(".err").inner_text(), box.locator(".sync-status").inner_text()
    H = "window.__habitos"

    # ---------- Dispositivo A (PC) ----------
    A, pa = new()
    pa.evaluate("async st=>{ await window.__habitos.setState(st); }", synthetic())
    settings(pa, False)
    err, stt = activate(pa, TOKEN, "corta", "corta")
    check("contraseña de menos de 8 caracteres rechazada", "8 caracteres" in err, err)
    err, stt = activate(pa, TOKEN, "contraseña-larga", "otra-distinta")
    check("contraseñas distintas rechazadas", "no coinciden" in err, err)
    err, stt = activate(pa, "github_pat_MALO", "contraseña-larga")
    check("token no válido: aviso claro", "no es válido" in err, err)
    err, stt = activate(pa, TOKEN, "contraseña-larga")
    check("A: sincronización activada", err == "" and stt.startswith("Activa"), (err, stt))
    check("A: Gist secreto creado con su archivo", len(GISTS) == 1 and GISTS["g1"]["public"] is False and "habitos-sync.json" in GISTS["g1"]["files"], GISTS.keys())
    content = GISTS["g1"]["files"]["habitos-sync.json"]
    check("el Gist va cifrado (sin nombres de hábitos a la vista)", "Leer 20 minutos" not in content and json.loads(content)["kdf"] == "PBKDF2-SHA256", content[:80])
    check("A: el token no entra en el estado ni en la copia", TOKEN not in pa.evaluate("JSON.stringify(window.__habitos.exportData())"))
    pa.screenshot(path=f"{SHOTS}/sync_pc_ajustes.png", full_page=True)

    # ---------- Dispositivo B (móvil, vacío) ----------
    B, pb = new(True)
    settings(pb, True)
    err, stt = activate(pb, TOKEN, "contraseña-larga")
    check("B: sincronización activada", err == "" and stt.startswith("Activa"), (err, stt))
    nA = pa.evaluate(f"[{H}.state.habits.length,{H}.state.logs.length]"); nB = pb.evaluate(f"[{H}.state.habits.length,{H}.state.logs.length]")
    check("B (vacío) adopta los datos de A", nA == nB, (nA, nB))
    check("B no ha creado un segundo Gist", len(GISTS) == 1)
    pb.screenshot(path=f"{SHOTS}/sync_movil_ajustes.png", full_page=True)

    # B marca un hábito hoy; A lo recibe
    pb.evaluate(f"{H}.mark('h0','2026-11-17',1)")
    pb.evaluate(f"{H}.syncNow()"); pa.evaluate(f"{H}.syncNow()")
    got = pa.evaluate(f"!!{H}.state.logs.find(l=>l.habitId==='h0'&&l.date==='2026-11-17')")
    check("lo marcado en B llega a A", got)
    # A lo desmarca (borrado) y B lo pierde
    pa.evaluate(f"{H}.mark('h0','2026-11-17',0)")
    pa.evaluate(f"{H}.syncNow()"); pb.evaluate(f"{H}.syncNow()")
    got = pb.evaluate(f"!!{H}.state.logs.find(l=>l.habitId==='h0'&&l.date==='2026-11-17')")
    check("lo borrado en A se borra en B", not got)
    # Cambios a la vez en los dos: se conservan ambos
    pa.evaluate(f"{H}.commit('x',()=>{{ const h={H}.state.habits.find(x=>x.id==='h1'); h.name='Agua (PC)'; h.updatedAt=new Date().toISOString(); }})")
    pb.evaluate(f"{H}.mark('h5','2026-11-17',1)")
    pa.evaluate(f"{H}.syncNow()"); pb.evaluate(f"{H}.syncNow()"); pa.evaluate(f"{H}.syncNow()")
    fa = pa.evaluate(f"{H}.fingerprint({H}.state)"); fb = pb.evaluate(f"{H}.fingerprint({H}.state)")
    check("cambios en los dos dispositivos: se fusionan y quedan iguales", fa == fb and pb.evaluate(f"{H}.state.habits.find(x=>x.id==='h1').name") == "Agua (PC)" and pa.evaluate(f"!!{H}.state.logs.find(l=>l.habitId==='h5'&&l.date==='2026-11-17')"), (fa, fb))
    # La contraseña no se guarda: solo una llave AES no extraíble en IndexedDB
    for pg_, n in [(pa, "A"), (pb, "B")]:
        ls = pg_.evaluate("JSON.stringify(Object.fromEntries(Object.keys(localStorage).map(k=>[k,localStorage.getItem(k)])))")
        check(f"{n}: la contraseña no está en localStorage", "contraseña-larga" not in ls and '"pass"' not in ls, ls[:200])
        key = pg_.evaluate("""()=>new Promise(res=>{ const r=indexedDB.open('habitos_v1'); r.onsuccess=()=>{ const q=r.result.transaction('state').objectStore('state').get('syncKey'); q.onsuccess=()=>{ const v=q.result; res(v?{ext:v.key.extractable,alg:v.key.algorithm.name,usages:v.key.usages,salt:typeof v.salt,str:JSON.stringify(v)}:null); }; }; })""")
        check(f"{n}: llave AES-GCM no extraíble en IndexedDB", key and key["ext"] is False and key["alg"] == "AES-GCM" and sorted(key["usages"]) == ["decrypt", "encrypt"] and "contraseña" not in key["str"], key)
        exp = pg_.evaluate("""async()=>{ const r=indexedDB.open('habitos_v1'); await new Promise(x=>r.onsuccess=x); const v=await new Promise(x=>{ const q=r.result.transaction('state').objectStore('state').get('syncKey'); q.onsuccess=()=>x(q.result); }); try{ await crypto.subtle.exportKey('raw',v.key); return 'exportada'; }catch(e){ return 'no'; } }""")
        check(f"{n}: la llave no se puede sacar (exportKey falla)", exp == "no", exp)
    # Al reabrir, sigue sincronizando sin pedir la contraseña
    pa.reload(); pa.wait_for_function("() => (window.__habitos && window.__habitos.state)"); pa.wait_for_timeout(2500)   # deja acabar la sincronización del arranque
    pa.evaluate(f"{H}.mark('h2','2026-11-17',1)")
    r = pa.evaluate(f"{H}.syncNow().then(r=>!!r.ok)"); pb.evaluate(f"{H}.syncNow()")
    check("A reabierta: sincroniza con la llave guardada", r and pb.evaluate(f"!!{H}.state.logs.find(l=>l.habitId==='h2'&&l.date==='2026-11-17')"))
    # Migración: un dispositivo con la contraseña guardada como antes la cambia por la llave sin pedir nada
    D, pd = new()
    pd.evaluate("localStorage.setItem('habitos_v1_sync', JSON.stringify({token:'%s',pass:'contraseña-larga',gistId:'g1',synced:false}))" % TOKEN)
    pd.reload(); pd.wait_for_function("() => (window.__habitos && window.__habitos.state)"); pd.wait_for_timeout(2500)
    r = pd.evaluate(f"{H}.syncNow().then(r=>!!r.ok)")
    check("migración: sincroniza con la contraseña antigua", r)
    check("migración: la contraseña desaparece de localStorage", "contraseña-larga" not in pd.evaluate("localStorage.getItem('habitos_v1_sync')"), pd.evaluate("localStorage.getItem('habitos_v1_sync')"))
    pd.reload(); pd.wait_for_function("() => (window.__habitos && window.__habitos.state)"); pd.wait_for_timeout(2500)
    check("migración: después sigue sincronizando sin ella", pd.evaluate(f"{H}.syncNow().then(r=>!!r.ok)"))
    check("sin errores (D)", not pd.errs, pd.errs); D.close()
    # Contraseña incorrecta en un tercer dispositivo
    C, pc = new()
    settings(pc, False)
    before = GISTS["g1"]["files"]["habitos-sync.json"]
    err, stt = activate(pc, TOKEN, "otra-contraseña")
    check("contraseña incorrecta: aviso y no se activa", "no coincide" in err and "Desactivada" in stt, (err, stt))
    check("contraseña incorrecta: la copia de GitHub no se toca (y A sigue sincronizando)", GISTS["g1"]["files"]["habitos-sync.json"] == before and pa.evaluate(f"{H}.syncNow().then(r=>r.ok)"))
    # Pausa con punto rojo si la contraseña deja de coincidir
    pc.evaluate("localStorage.setItem('habitos_v1_sync', JSON.stringify({token:'%s',pass:'otra-contraseña',gistId:'g1',synced:true}))" % TOKEN)
    pc.reload(); pc.wait_for_function("() => (window.__habitos && window.__habitos.state)"); pc.wait_for_timeout(1500)
    check("sincronización en pausa: punto rojo en Ajustes", pc.evaluate("document.documentElement.classList.contains('sync-error')"))
    check("sincronización en pausa: aviso", "no coincide" in pc.locator(".toast").inner_text())
    for pg_, n in [(pa, "A"), (pb, "B"), (pc, "C")]: check(f"sin errores ({n})", not pg_.errs, pg_.errs)
    for c in (A, B, C): c.close()

    b.close()

fails = 0
for ok, name, info in results:
    print(("OK   " if ok else "FALLO"), name, "" if ok else f"-> {info}")
    fails += (not ok)
print(f"\n{len(results)-fails}/{len(results)} correctas")
sys.exit(1 if fails else 0)
