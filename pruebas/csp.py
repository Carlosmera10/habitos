"""Política de seguridad de contenido (CSP) de index.html.

La etiqueta <meta http-equiv="Content-Security-Policy"> solo deja ejecutar los <script> de index.html
cuya huella SHA-256 figura en ella. Si cambias el JavaScript, la huella cambia y la app dejaría de funcionar,
así que después de editar index.html ejecuta:

    python3 pruebas/csp.py --fix     # recalcula las huellas y las escribe en la etiqueta
    python3 pruebas/csp.py           # solo comprueba (lo usa test_seguridad.py)
"""
import base64, hashlib, os, re, sys

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "index.html")
META = re.compile(r'(<meta http-equiv="Content-Security-Policy" content=")([^"]*)(">)')

def huellas(html):
    """Huellas SHA-256 de cada <script> en línea, en el orden en que aparecen."""
    return ["'sha256-" + base64.b64encode(hashlib.sha256(m.encode("utf-8")).digest()).decode() + "'"
            for m in re.findall(r"<script>([\s\S]*?)</script>", html)]

def comprobar(html):
    m = META.search(html)
    if not m: return False, "falta la etiqueta CSP"
    puestas = re.findall(r"'sha256-[^']+'", m.group(2)); reales = huellas(html)
    if puestas != reales: return False, f"huellas distintas: en la etiqueta {puestas}, en el código {reales}"
    return True, f"{len(reales)} huellas correctas"

if __name__ == "__main__":
    html = open(RUTA, encoding="utf-8").read()
    if "--fix" in sys.argv:
        m = META.search(html); assert m, "falta la etiqueta CSP"
        pol = re.sub(r"script-src [^;]*", "script-src " + " ".join(huellas(html)), m.group(2))
        html = html[:m.start(2)] + pol + html[m.end(2):]
        open(RUTA, "w", encoding="utf-8").write(html)
    ok, msg = comprobar(html); print(("OK: " if ok else "FALLO: ") + msg); sys.exit(0 if ok else 1)
