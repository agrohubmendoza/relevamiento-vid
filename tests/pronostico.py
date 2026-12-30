"""
Corrección del pronóstico de cosecha (v2.44) contra el simulador, independiente de e2e.py.
Uso:  node tests/simulador.js 8792 &   ·   python tests/pronostico.py [puerto] [carpeta capturas]
"""
import datetime, json, re, sys, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = f"http://localhost:{sys.argv[1] if len(sys.argv) > 1 else 8792}"
CAP = Path(sys.argv[2]) if len(sys.argv) > 2 else None
RAIZ = Path(__file__).resolve().parent.parent
PIN = re.search(r"ADMIN_PIN_INICIAL:\s*'([^']*)'", (RAIZ / 'servidor' / 'Code.gs').read_text(encoding='utf-8')).group(1)
VER = re.search(r"const VERSION = '([^']*)'", (RAIZ / 'index.html').read_text(encoding='utf-8')).group(1)
HOY = datetime.date.today()
dia = lambda n: (HOY - datetime.timedelta(days=n)).isoformat()
dma = lambda iso: '/'.join(reversed(iso.split('-')))


def api(action, token=None, **b):
    body = dict(action=action, token=token, version=VER, **b)
    return json.loads(urllib.request.urlopen(urllib.request.Request(BASE + '/exec', data=json.dumps(body).encode(), method='POST')).read())


def check(ok, msg):
    print(('ok     ' if ok else 'FALLA  ') + msg)
    if not ok:
        sys.exit(1)


T = api('login', usuario='admin', pin=PIN)['token']
api('finca_guardar', T, finca={'finca': 'F1', 'empresa': 'Bodega Aranjuez'}); api('finca_guardar', T, finca={'finca': 'F2', 'empresa': 'Bodega Aranjuez'})
for f, l in [('F1', 'A1'), ('F1', 'A2'), ('F2', 'B1')]:
    r = api('lote_guardar', T, lote={'finca': f, 'lote': l, 'variedad': 'Malbec', 'superficie_ha': '2', 'dist_hileras_m': '2.5', 'dist_plantas_m': '1'})
    check(r['ok'], f'lote {f}/{l}')
tok = {}
for u, rol, fincas in [('ana', 'USUARIO', 'F1'), ('beto', 'USUARIO', 'F2'), ('caro', 'USUARIO', 'F1'), ('labo', 'LABORATORIO', 'F1'), ('vista', 'CONSULTA', '')]:
    r = api('usuario_guardar', T, usuario={'usuario': u, 'nombre': u, 'rol': rol, 'fincas': fincas, 'pin': '1234', 'activo': 'SI', 'empresa': 'Bodega Aranjuez'})
    check(r['ok'], f'usuario {u} {r}')
    tok[u] = api('login', usuario=u, pin='1234')['token']
A = tok['ana']
fila = lambda f, l, d, kg: {'fila': 2, 'finca': f, 'lote': l, 'fecha_pronostico': dia(d), 'kg_totales': kg, 'calidad': 'A'}
check(api('pronosticos_guardar', A, filas=[fila('F1', 'A1', 10, '9000')])['ok'], 'primera versión')
check(api('pronosticos_guardar', A, filas=[fila('F1', 'A1', 5, '10000'), fila('F1', 'A2', 5, '4000')])['ok'], 'segunda versión')
check(api('pronosticos_guardar', T, filas=[fila('F2', 'B1', 5, '7000')])['ok'], 'pronóstico de F2')
pro = lambda t, l: next(x for x in api('pronosticos', t)['pronosticos'] if x['lote'] == l)
dump = lambda: json.loads(urllib.request.urlopen(BASE + '/__dump').read())
a1 = pro(A, 'A1')
check(a1['id'] and a1['versiones'] == 2 and float(a1['kg_totales']) == 10000, f'la lectura trae el id de la versión vigente {a1}')


def mod(t, x, **d):
    base = {k: x[k] for k in ['kg_totales', 'plantas_inventario', 'calidad', 'fecha_pronostico']}
    return api('pronostico_modificar', t, id=x['id'], fecha_modificacion=x['fecha_modificacion'], data=dict(base, **d))


for u in ['beto', 'labo', 'vista']:
    r = mod(tok[u], a1, kg_totales='1'); check(not r['ok'], f"{u} no puede corregir un cuartel de F1: {r.get('error')}")
check(float(pro(A, 'A1')['kg_totales']) == 10000, 'los rechazos no tocan el dato')
check(json.dumps(dump()['Auditoria']).count('DENEGADO') >= 3, 'los rechazos quedan en Auditoría')
check(not api('pronostico_modificar', None, id=a1['id'], data={})['ok'], 'sin sesión no corrige')
for d, q in [({'kg_totales': '-1'}, 'kilos negativos'), ({'kg_totales': 'x'}, 'kilos con letras'), ({'plantas_inventario': '1.5'}, 'plantas con decimales'), ({'fecha_pronostico': ''}, 'sin fecha'),
             ({'kg_totales': '', 'calidad': ''}, 'sin datos'), ({'fecha_pronostico': dia(20)}, 'fecha anterior a otra versión'), ({'fecha_pronostico': dia(800)}, 'fecha de otra cosecha')]:
    r = mod(A, a1, **d); check(not r['ok'], f"rechaza {q}: {r.get('error')}")
check(pro(A, 'A1') == a1, 'ningún rechazo cambió el pronóstico')
check(mod(A, a1).get('resultado') == 'sin cambios', 'sin cambios no escribe')
r = mod(A, a1, kg_totales='8500'); check(r.get('resultado') == 'modificado', f'ana corrige su cuartel {r}')
n = pro(A, 'A1')
check(float(n['kg_totales']) == 8500 and n['modificado_por'] == 'ana' and n['cargado_por'] == 'ana' and n['versiones'] == 2 and n['id'] == a1['id'], f'corrige la misma versión y deja quién {n}')
r = mod(tok['caro'], a1, kg_totales='1'); check(not r['ok'] and 'ana' in r['error'], f"no pisa la corrección de otro: {r.get('error')}")
aud = json.dumps(dump()['Auditoria'], ensure_ascii=False)
check('PRONOSTICO_MOD' in aud and '10000' in aud and '8500' in aud, 'Auditoría guarda el antes y el después')
check(mod(T, pro(T, 'B1'), kg_totales='7100')['ok'], 'el administrador corrige cualquiera')

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}); pg = c.new_page()
    errores = []; pg.on('pageerror', lambda e: errores.append(str(e))); dial = []
    pg.on('dialog', lambda d: (dial.append(d.message), d.accept()))

    def entrar(u):
        pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin')
        pg.fill('#fLogin [name=usuario]', u); pg.fill('#fLogin [name=pin]', '1234'); pg.click('#fLogin button'); pg.wait_for_timeout(1000)
        pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)

    entrar('ana'); pg.click('#dPro summary')
    ops = pg.locator('#proSel option').all_text_contents()
    check(len(ops) == 2 and all(o.startswith('F1') for o in ops), f'la lista ofrece solo sus cuarteles {ops}')
    pg.click('#bProCorr'); check(pg.input_value('#fPro [name=kg_totales]') == '8500', 'el formulario viene con lo cargado')
    if CAP: pg.screenshot(path=str(CAP / 'pro_corregir.png'))
    check(pg.evaluate("trabajoEnCurso()") == '', 'abierto sin tocar no frena la actualización')
    pg.fill('#fPro [name=kg_totales]', '9200'); pg.fill('#fPro [name=calidad]', 'Premium')
    check('fPro' in pg.evaluate("trabajoEnCurso()"), 'a medio corregir no se recarga la app')
    pg.click('#proOk'); pg.wait_for_timeout(1200)
    check('8.500 → 9.200' in dial[-1] and 'A → Premium' in dial[-1], f'confirma mostrando antes → después {dial[-1:]}')
    check(pg.is_hidden('#proDlg') and float(pro(A, 'A1')['kg_totales']) == 9200, 'guarda y cierra')
    ficha = "l => proFicha(l[0], l[1], { superficie_ha: 2 })"
    h = pg.evaluate(ficha, ['F1', 'A1']); check('uProEdit' in h and '9.200' in h and 'corrigió ana' in h, 'la ficha muestra el dato nuevo, quién corrigió y el botón')
    h = pg.evaluate(ficha, ['F2', 'B1']); check('uProEdit' not in h and '7.100' in h, 'cuartel de otra finca: se ve, sin botón')
    # otro usuario corrige mientras tanto
    pg.click('#bProCorr'); mod(T, pro(T, 'A1'), kg_totales='9300')
    pg.fill('#fPro [name=kg_totales]', '1'); pg.click('#proOk'); pg.wait_for_timeout(1200)
    check('admin' in pg.text_content('#proErr') and float(pro(A, 'A1')['kg_totales']) == 9300, f"avisa y no pisa: {pg.text_content('#proErr')}")
    pg.click('#proCancel')
    c.set_offline(True); pg.click('#bProCorr'); check(pg.is_hidden('#proDlg') and 'señal' in pg.text_content('#toast'), 'sin señal avisa'); c.set_offline(False)
    # ficha real en el mapa
    pg.evaluate("""() => { polig = { fecha: Date.now(), items: [{ finca: 'F1', lote: 'A1', empresa: 'Bodega Aranjuez', geometria: { type: 'Polygon', coordinates: [[[-64.71,-21.6],[-64.709,-21.6],[-64.709,-21.599],[-64.71,-21.599],[-64.71,-21.6]]] } }] }; }""")
    pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(800)
    pg.evaluate("uFichaK = 'F1|A1'; uFicha()")
    pg.click('#uProEdit'); check(pg.is_visible('#proDlg') and pg.input_value('#fPro [name=kg_totales]') == '9300', 'se abre desde la ficha de Ubicación, con el dato actualizado')
    pg.click('#proCancel')
    if CAP: pg.locator('#uFicha').screenshot(path=str(CAP / 'pro_ficha.png'))
    for u in ['labo', 'vista']:
        pg.evaluate("localStorage.clear()"); entrar(u)
        check(pg.is_hidden('#dPro') and 'uProEdit' not in pg.evaluate(ficha, ['F1', 'A1']), f'{u}: ve el pronóstico sin poder corregirlo')
    check(not errores, f'sin errores de JavaScript {errores}')
    b.close()
print('\nTODAS LAS PRUEBAS PASARON')
