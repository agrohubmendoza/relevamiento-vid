"""
Prueba de punta a punta de la app contra el simulador local.

Requisitos: Node.js, Python 3, Playwright (pip install playwright && python -m playwright install chromium)
Uso (desde la raíz del repo):
    node tests/simulador.js 8790 &      # levantar el simulador
    python tests/e2e.py                 # correr las pruebas
Sale con código 0 si todo pasa; imprime FALLA y sale con 1 ante el primer error.
"""
import json, re, sys, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8790'
CODE = (Path(__file__).resolve().parent.parent / 'servidor' / 'Code.gs').read_text(encoding='utf-8')
ADMIN_PIN = re.search(r"ADMIN_PIN_INICIAL:\s*'([^']*)'", CODE).group(1)


def api(body):
    req = urllib.request.Request(BASE + '/exec', data=json.dumps(body).encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read())


def check(cond, msg):
    print(('OK    ' if cond else 'FALLA ') + msg)
    if not cond:
        sys.exit(1)


# ---------- datos de base vía API (como admin) ----------
r = api({'action': 'login', 'usuario': 'admin', 'pin': ADMIN_PIN})
check(r.get('ok'), 'login admin por API')
T = r['token']
api({'action': 'importar', 'token': T, 'tabla': 'Lotes', 'filas': [
    {'finca': 'Santa Ana', 'lote': 'L01', 'variedad': 'Malbec'},
    {'finca': 'Santa Ana', 'lote': 'L02', 'variedad': 'Syrah'},
    {'finca': 'Chaguaya', 'lote': 'L01', 'variedad': 'Tannat'}]})
api({'action': 'usuario_guardar', 'token': T, 'usuario': {
    'usuario': 'juan', 'nombre': 'Juan Pérez', 'rol': 'USUARIO', 'fincas': 'Santa Ana', 'pin': '1234'}})
api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [
    {'id': 'f-ch', 'finca': 'Chaguaya', 'lote': 'L01', 'fase': 'Floración', 'fecha_inicio': '2026-10-20'}]})

# ---------- permisos en el servidor ----------
U = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'})['token']
r = api({'action': 'sync', 'token': U, 'ops': [{'qid': 1, 'op': 'alta', 'tabla': 'Equilibrio', 'id': 'x1', 'data': {
    'finca': 'Chaguaya', 'lote': 'L01', 'momento': 'Invierno', 'unidad': 'Claro', 'fecha_medicion': '2026-07-10', 'mts_totales': 6}}]})
check(r['resultados'][0]['ok'] is False, 'usuario NO puede cargar en finca ajena')
r = api({'action': 'lotes_listar', 'token': U})
check(r.get('ok') is False, 'usuario NO accede a funciones de admin')

# ---------- interfaz ----------
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(geolocation={'latitude': -21.6, 'longitude': -64.7, 'accuracy': 4},
                      permissions=['geolocation'], viewport={'width': 390, 'height': 844})
    pg = c.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.on('dialog', lambda d: d.accept('duplicado' if d.type == 'prompt' else None))

    pg.goto(BASE + '/')
    check(pg.locator('text=Avanzado').count() == 0, 'no existe "Avanzado" en el ingreso')
    pg.fill('#fLogin [name=usuario]', 'juan'); pg.fill('#fLogin [name=pin]', '1234'); pg.click('#fLogin button')
    pg.wait_for_timeout(1200)
    check(pg.is_hidden('#login'), 'login de usuario por interfaz')
    check(pg.is_hidden('#navAdm'), 'usuario no ve la pestaña Admin')

    # alta sin señal
    c.set_offline(True); pg.evaluate("dispatchEvent(new Event('offline'))")
    pg.click('nav button[data-tab=equ]'); f = '#fEqu '
    pg.select_option(f + '[name=lote]', 'L01')
    pg.click('#fEqu span:text-is("Invierno")'); pg.click('#fEqu span:text-is("Claro")')
    for k, v in [('mts_totales', '6'), ('mts_cubiertos', '5.5'), ('pitones', '8'), ('yemas', '18')]:
        pg.fill(f + f'[name={k}]', v)
    pg.click(f + 'button[type=submit]'); pg.wait_for_timeout(500)
    check('1 pendiente' in pg.inner_text('#pend'), 'registro guardado sin señal queda pendiente')

    # vuelve la señal
    c.set_offline(False); pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1500)
    check('0 pendientes' in pg.inner_text('#pend'), 'se sincroniza al volver la señal')

    # consulta, edición y baja
    pg.click('nav button[data-tab=con]'); pg.click('#con summary'); pg.fill('#dDesde', '2026-01-01')
    pg.click('#bDescargar'); pg.wait_for_timeout(1000)
    check(pg.locator('#cLista .card').count() >= 1, 'consulta muestra registros de otras fincas')
    check(pg.locator('#cLista [data-editar]').count() == 0, 'sin botones de edición en finca ajena')
    pg.select_option('#cTabla', 'Equilibrio'); pg.wait_for_timeout(200)
    pg.click('#cLista [data-editar]'); pg.fill('#fEqu [name=yemas]', '20'); pg.click('#fEqu button[type=submit]')
    pg.wait_for_timeout(1200)
    pg.click('nav button[data-tab=con]'); pg.select_option('#cTabla', 'Equilibrio'); pg.wait_for_timeout(200)
    check('yemas: 20' in pg.inner_text('#cLista'), 'modificación aplicada')
    pg.click('#cLista [data-baja]'); pg.wait_for_timeout(1200)
    check(pg.locator('#cLista .card').count() == 0, 'baja aplicada (no se muestra sin "Incluir bajas")')

    # rutas tipo Cloudflare y recursos
    pg.goto(BASE + '/index.html'); check(pg.url.rstrip('/') == BASE, '/index.html redirige a /')
    pg.goto(BASE + '/una/subruta'); check(pg.title() == 'Relevamiento Viñedo', 'subruta carga la app')
    for res in ['/sw.js', '/manifest.webmanifest', '/logo.png', '/icon-192.png', '/icon-512.png']:
        r = pg.request.get(BASE + res); check(r.status == 200, f'recurso {res} responde 200')
    check(not errores, 'sin errores de JavaScript')
    b.close()

# ---------- auditoría ----------
aud = api({'action': 'auditoria', 'token': T})['auditoria']
acciones = {a['accion'] for a in aud}
for a in ['ALTA', 'MODIFICACION', 'BAJA', 'RECHAZO_ALTA', 'DENEGADO', 'LOGIN']:
    check(a in acciones, f'auditoría registra {a}')
print('\nTODAS LAS PRUEBAS PASARON')
