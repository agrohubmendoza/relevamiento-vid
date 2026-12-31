"""
Corrección del pronóstico de cosecha, lista de calidades e historial (v2.45) contra el simulador, independiente de e2e.py.
Uso:  node tests/simulador.js 8792 &   ·   python tests/pronostico.py [puerto] [carpeta capturas]
"""
import datetime, io, json, re, sys, urllib.request
from pathlib import Path
import openpyxl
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
cals = lambda t: api('pronosticos', t)['calidades']
check(api('pronosticos', A)['pronosticos'] == [], 'arranca sin pronósticos')
check(api('pronosticos_guardar', A, filas=[dict(fila('F1', 'A1', 800, '1'), calidad='Reserva')])['ok'], 'pronóstico de una cosecha anterior')
viejo = [r for r in json.loads(urllib.request.urlopen(BASE + '/__dump').read())['Pronosticos'] if 'Reserva' in json.dumps(r, ensure_ascii=False)][0]
r = api('pronostico_modificar', A, id=viejo['id'] if isinstance(viejo, dict) else viejo[0], data={'kg_totales': '5', 'calidad': 'A'})
check(not r['ok'] and 'Excel' in r['error'], f"sin pronóstico de la cosecha en curso exige el Excel: {r.get('error')}")
check(api('pronosticos_guardar', A, filas=[fila('F1', 'A1', 10, '9000')])['ok'], 'primera versión')
check(api('pronosticos_guardar', A, filas=[dict(fila('F1', 'A1', -30, '10000'), plantas_inventario='7900')])['ok'], 'segunda versión, con fecha futura en el Excel')
check(api('pronosticos_guardar', T, filas=[dict(fila('F2', 'B1', 5, '7000'), calidad='Ícono')])['ok'], 'pronóstico de F2')
api('finca_guardar', T, finca={'finca': 'F9', 'empresa': 'Bodega Dos'}); api('lote_guardar', T, lote={'finca': 'F9', 'lote': 'Z1', 'variedad': 'Malbec'})
check(api('pronosticos_guardar', T, filas=[dict(fila('F9', 'Z1', 5, '1'), calidad='Ajena')])['ok'], 'pronóstico de otra empresa')
pro = lambda t, l: next(x for x in api('pronosticos', t)['pronosticos'] if x['lote'] == l)
dump = lambda: json.loads(urllib.request.urlopen(BASE + '/__dump').read())
check(set(cals(A)) == {'Bodega Aranjuez'} and sorted(cals(A)['Bodega Aranjuez']) == ['A', 'Reserva', 'Ícono'], f'lista de calidades de toda la empresa, sin las de otra {cals(A)}')
check(set(cals(T)) == {'Bodega Aranjuez', 'Bodega Dos'}, 'el administrador recibe las de cada empresa')
a1 = pro(A, 'A1'); hoy = None
check(a1['versiones'] == 2 and float(a1['kg_totales']) == 10000, f'versión vigente {a1}')


def mod(t, x, **d):
    return api('pronostico_modificar', t, id=x['id'], data=dict({'kg_totales': x['kg_totales'], 'calidad': x['calidad'], 'observaciones': 'ajuste'}, **d))


for u in ['beto', 'labo', 'vista']:
    r = mod(tok[u], a1, kg_totales='1'); check(not r['ok'], f"{u} no puede corregir un cuartel de F1: {r.get('error')}")
check(json.dumps(dump()['Auditoria']).count('DENEGADO') >= 3, 'los rechazos quedan en Auditoría')
check(not api('pronostico_modificar', None, id=a1['id'], data={})['ok'], 'sin sesión no corrige')
for d, q in [({'kg_totales': '-1'}, 'kilos negativos'), ({'kg_totales': 'x'}, 'kilos con letras'), ({'kg_totales': ''}, 'sin kilos'), ({'calidad': ''}, 'sin calidad')]:
    r = mod(A, a1, **d); check(not r['ok'], f"rechaza {q}: {r.get('error')}")
for o in ['', '   ', '=']:
    r = mod(A, a1, kg_totales='1', observaciones=o); check(not r['ok'] and 'observaciones' in r['error'], f'exige observaciones ({o!r})')
check(mod(A, a1, observaciones='nada').get('resultado') == 'sin cambios' and pro(A, 'A1') == a1, 'sin cambios no escribe')
r = mod(A, a1, kg_totales='8500', observaciones='=Granizo 15%', plantas_inventario='1', fecha_pronostico=dia(3)); check(r.get('resultado') == 'modificado', f'ana corrige su cuartel {r}')
n = pro(A, 'A1')
ahora = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=4)).date().isoformat()
check(n['fecha_pronostico'] == ahora and float(n['kg_totales']) == 8500 and n['cargado_por'] == 'ana' and float(n['plantas_inventario']) == 7900,
      f'fecha = hoy (aunque el Excel tenga fecha futura), quién, y plantas sin tocar {n}')
h = n['historial']
check(len(h) == 3 and h[0]['correccion'] and h[0]['observaciones'] == 'Granizo 15%' and [float(x['kg_totales']) for x in h] == [8500, 10000, 9000] and not h[1]['correccion'], f'historial completo {h}')
r = mod(tok['caro'], a1, kg_totales='1'); check(not r['ok'] and 'ana' in r['error'], f"no pisa la corrección de otro: {r.get('error')}")
aud = json.dumps(dump()['Auditoria'], ensure_ascii=False)
check('PRONOSTICO_MOD' in aud and '10000' in aud and '8500' in aud and 'Granizo' in aud, 'Auditoría guarda antes, después y motivo')
check(mod(tok['caro'], n, calidad='  icono ')['ok'] and pro(A, 'A1')['calidad'] == 'Ícono', 'una calidad escrita distinto toma la forma de la lista')
check(mod(A, pro(A, 'A1'), calidad='Gran Reserva')['ok'] and 'Gran Reserva' in cals(tok['beto'])['Bodega Aranjuez'], 'calidad nueva: la ve otro usuario de la empresa')
check(api('pronosticos_guardar', T, filas=[dict(fila('F2', 'B1', 1, '7100'), calidad='GRAN  RESERVA')])['ok'] and pro(T, 'B1')['calidad'] == 'Gran Reserva', 'el Excel también usa la lista')

with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}); pg = c.new_page()
    errores = []; pg.on('pageerror', lambda e: errores.append(str(e))); dial = []
    pg.on('dialog', lambda d: (dial.append(d.message), d.accept()))

    def entrar(u):
        pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin')
        pg.fill('#fLogin [name=usuario]', u); pg.fill('#fLogin [name=pin]', '1234'); pg.click('#fLogin button'); pg.wait_for_timeout(1000)
        pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)

    entrar('ana'); pg.click('#dPro summary'); pg.wait_for_timeout(300)
    ops = pg.locator('#proSel option').all_text_contents()
    check(len(ops) == 1 and ops[0].startswith('F1 · A1'), f'la lista ofrece solo sus cuarteles con pronóstico {ops}')
    check('carga inicial' in pg.text_content('#proFalta') and 'F1 A2' in pg.text_content('#proFalta') and 'B1' not in pg.text_content('#proFalta'), 'avisa qué cuarteles propios necesitan la carga inicial')
    if CAP: pg.locator('#dPro').screenshot(path=str(CAP / 'pro_carga.png'))
    pg.click('#bProCorr')
    nom = pg.evaluate("[...document.querySelectorAll('#fPro input,#fPro select,#fPro textarea')].map(x => x.name)")
    check(nom == ['kg_totales', 'calidad', 'calidad_otra', 'observaciones'], f'solo kilos, calidad y observaciones {nom}')
    ops = pg.locator('#proCal option').all_text_contents()
    check(sorted(ops[:-1]) == ['A', 'Gran Reserva', 'Reserva', 'Ícono'] and ops[-1] == 'Otra…' and pg.input_value('#proCal') == 'Gran Reserva', f'lista de calidades + Otra {ops}')
    check(pg.evaluate("trabajoEnCurso()") == '', 'abierto sin tocar no frena la actualización')
    tx = pg.text_content('#proAct'); check('8.500 kg' in tx and 'Gran Reserva' in tx and tx.count(dma(ahora)) == 2, f'el encabezado muestra kilos y calidad actuales con su fecha {tx}')
    d = pg.evaluate("[proDesde({ historial: [{ fecha: '2026-12-20', c: 'A', k: 2 }, { fecha: '2026-12-10', c: 'A', k: 1 }, { fecha: '2026-12-01', c: 'B', k: 1 }] }, x => x.c), proDesde({ historial: [{ fecha: '2026-12-20', k: 2 }, { fecha: '2026-12-10', k: 1 }] }, x => x.k)]")
    check(d == ['10/12/2026', '20/12/2026'], f'cada dato con la fecha en que se asignó {d}')
    antes = len(dump()['Pronosticos']); nd = len(dial); pg.fill('#fPro [name=observaciones]', 'solo comento'); pg.click('#proOk'); pg.wait_for_timeout(500)
    check('no se guardó' in pg.text_content('#proErr') and len(dump()['Pronosticos']) == antes and len(dial) == nd, 'sin cambios no guarda, aunque haya observaciones')
    pg.fill('#fPro [name=observaciones]', '')
    pg.fill('#fPro [name=kg_totales]', '9200'); pg.select_option('#proCal', label='Otra…')
    pg.click('#proOk'); check('Escribí' in pg.text_content('#proErr'), 'Otra vacía no guarda')
    pg.fill('#fPro [name=calidad_otra]', 'Parcela Única')
    nd = len(dial); pg.click('#proOk'); check('Faltan las observaciones' in pg.text_content('#proErr') and len(dial) == nd, 'la pantalla exige observaciones')
    pg.fill('#fPro [name=observaciones]', 'Reconteo de racimos')
    if CAP: pg.screenshot(path=str(CAP / 'pro_corregir.png'))
    check('fPro' in pg.evaluate("trabajoEnCurso()"), 'a medio corregir no se recarga la app')
    pg.click('#proOk'); pg.wait_for_timeout(1500)
    check('8.500 → 9.200' in dial[-1] and 'es una calidad nueva' in dial[-1], f'confirma y avisa la calidad nueva {dial[-1:]}')
    check(pg.is_hidden('#proDlg') and pro(A, 'A1')['calidad'] == 'Parcela Única', 'guarda y cierra')
    pg.click('#bProCorr'); check('Parcela Única' in pg.locator('#proCal option').all_text_contents(), 'la nueva ya está en la lista')
    # otro usuario corrige mientras tanto
    mod(T, pro(T, 'A1'), kg_totales='9300')
    pg.fill('#fPro [name=kg_totales]', '1'); pg.fill('#fPro [name=observaciones]', 'x'); pg.click('#proOk'); pg.wait_for_timeout(1500)
    check('admin' in pg.text_content('#proErr') and float(pro(A, 'A1')['kg_totales']) == 9300, f"avisa y no pisa: {pg.text_content('#proErr')}")
    pg.click('#proCancel')
    c.set_offline(True); pg.click('#bProCorr'); check(pg.is_hidden('#proDlg') and 'señal' in pg.text_content('#toast'), 'sin señal avisa'); c.set_offline(False)
    # ficha en el mapa
    pg.evaluate("""() => { const g = d => ({ type: 'Polygon', coordinates: [[[-64.71 + d,-21.6],[-64.709 + d,-21.6],[-64.709 + d,-21.599],[-64.71 + d,-21.599],[-64.71 + d,-21.6]]] });
        polig = { fecha: Date.now(), items: [['F1', 'A1', 0], ['F1', 'A2', .002], ['F2', 'B1', .004]].map(x => ({ finca: x[0], lote: x[1], empresa: 'Bodega Aranjuez', geometria: g(x[2]) })) }; }""")
    pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(3000)
    ver = lambda k: (pg.evaluate("k => { uFichaK = k; uFicha() }", k), pg.text_content('#uFicha'))[1]
    tx = ver('F1|A1')
    check('Historial de cambios' in tx and 'Reconteo de racimos' in tx and '9.200 kg → 9.300 kg' in tx and 'Ver 4 más' in tx, f'la tarjeta muestra el historial {tx}')
    if CAP: pg.locator('#uFicha').screenshot(path=str(CAP / 'pro_ficha.png'))
    pg.click('#uProEdit'); check(pg.input_value('#fPro [name=kg_totales]') == '9300', 'se corrige desde la ficha'); pg.click('#proCancel')
    tx = ver('F2|B1'); check('Historial' in tx and pg.locator('#uProEdit').count() == 0, 'cuartel de otra finca: se ve el historial, sin botón')
    tx = ver('F1|A2'); check('carga inicial con el Excel' in tx, 'cuartel sin pronóstico exige el Excel')
    pg.click('#uProIni'); pg.wait_for_timeout(300); check(pg.is_visible('#proFile'), 'y lleva a la carga')
    # Excel del pronóstico vigente (v2.48): todos los roles, toda la empresa
    uni = ['kg', 'kgha', 'qq', 'qqha', 'qqb', 'qqbha', 'kgpl']

    def bajar():
        pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(300)
        if not pg.is_visible('#bProXls'): pg.click('#dProX summary')
        for x in uni: pg.check(f'#xpUni input[value={x}]')
        if CAP: pg.locator('#dProX').screenshot(path=str(CAP / 'pro_unidades.png'))
        with pg.expect_download() as dl: pg.click('#bProXls')
        f = dl.value.path(); return dl.value.suggested_filename, f, openpyxl.load_workbook(io.BytesIO(Path(f).read_bytes()))

    def revisar(u):
        nom, f, wb = bajar(); v, hh = wb['Vigente'], wb['Historial']
        check(wb.sheetnames == ['Vigente', 'Historial'] and nom.startswith('pronostico_vigente_') and v.auto_filter.ref.startswith('A5:') and v.freeze_panes == 'A6', f'{u}: baja las dos hojas {nom}')
        for w in (v, hh):
            check('SOLO para la fecha de descarga' in w['A2'].value and dma(datetime.date.today().isoformat()) in w['A2'].value and f'({u})' in w['A3'].value and 'Fecha de descarga' in w['A3'].value, f"{u}: rótulo, fecha y usuario {w['A3'].value}")
        t = lambda w: [dict(zip([c.value for c in w[5]], [c.value for c in r])) for r in w.iter_rows(min_row=6)]
        return f, t(v), t(hh)
    pg.click('nav button[data-tab=con]'); pg.click('#dProX summary'); pg.click('#bProXls')
    check('al menos una unidad' in pg.text_content('#toast'), 'pide elegir la unidad antes de descargar')
    f, v, hh = revisar('ana')
    u = {k[14:]: x for k, x in v[0].items() if k.startswith('Pronóstico en ')}
    check(u == {'kg': 9300, 'kg/ha': 4650, 'qq': 93, 'qq/ha': 46.5, 'qq bolivianos': 202.2, 'qq bolivianos/ha': 101.1, 'kg/planta': 1.18}, f'cada unidad en su columna {u}')
    check([(x['Finca'], x['Cuartel']) for x in v] == [('F1', 'A1'), ('F2', 'B1')], f'todas las fincas de su empresa, sin las de otra {v}')
    check(v[0]['Registro'] == 'Última modificación' and v[0]['Usuario'] == 'admin' and v[0]['Observaciones'] == 'ajuste' and v[0]['Plantas teóricas'] == 8000
          and isinstance(v[0]['Fecha del pronóstico'], datetime.datetime), f'vigente: tipo, usuario, observaciones, kilos y fecha {v[0]}')
    check([x['Cuartel'] for x in hh] == ['A1'] * 7 + ['B1'] * 2 and [x['Versión'] for x in hh][:7] == list(range(1, 8)) and hh[0]['Registro'] == 'Original' and hh[6]['Vigente'] == 'SÍ'
          and hh[2]['Anterior en kg'] == 10000 and hh[2]['Pronóstico en kg'] == 8500 and hh[2]['Anterior en qq/ha'] == 50 and hh[2]['Observaciones'] == 'Granizo 15%', f'historial ordenado por finca, cuartel y fecha {hh}')
    pg.set_input_files('#proFile', str(f)) if pg.locator('#proFile').count() else None
    pg.wait_for_timeout(500); check('Faltan columnas' in pg.text_content('#proPrev') and pg.is_disabled('#bProCargar'), 'el archivo descargado no se puede volver a cargar por error')
    for x in uni: pg.uncheck(f'#xpUni input[value={x}]')
    uni = ['qqbha']; _, v1, h1 = revisar('ana')
    check([k for k in v1[0] if k.startswith('Pronóstico en')] == ['Pronóstico en qq bolivianos/ha'] and 'Anterior en qq bolivianos/ha' in h1[0] and 'Anterior en kg' not in h1[0], 'solo la unidad elegida')
    if CAP: Path(CAP / 'vigente.xlsx').write_bytes(Path(f).read_bytes())
    c.set_offline(True); pg.click('#bProXls'); check('señal' in pg.text_content('#toast'), 'sin señal no descarga'); c.set_offline(False)
    api('pronosticos_guardar', A, filas=[dict(fila('F1', 'A2', 3, '4000'), calidad='007')])
    for u in ['labo', 'vista']:
        pg.evaluate("localStorage.clear()"); entrar(u)
        h = pg.evaluate("proFicha('F1', 'A1', {}) + proFicha('F1', 'A2', {})")
        check(pg.is_hidden('#dPro') and 'uProEdit' not in h and 'uProIni' not in h and 'Reconteo' in h, f'{u}: ve el historial sin poder corregir ni cargar')
        _, v, hh = revisar(u); check(len(v) == 3 and v[1]['Registro'] == 'Original' and v[1]['Calidad'] == '007' and not v[1]['Observaciones'] and {x['Cuartel'] for x in hh} == {'A1', 'B1'}, f'{u}: el cuartel sin cambios no va al historial; descarga toda la empresa; el original figura como tal {v[1]}')
    def soloA2(r):
        if '"pronosticos"' not in (r.request.post_data or ''): return r.continue_()
        j = r.fetch().json(); j['pronosticos'] = [x for x in j['pronosticos'] if x['lote'] == 'A2']; r.fulfill(json=j)
    pg.route('**/exec*', soloA2); _, v, hh = revisar('vista')
    check(len(v) == 1 and hh == [] and 'ningún cuartel' in openpyxl.load_workbook(bajar()[1].open('rb'))['Historial']['A1'].value, 'sin ningún cambio, el historial sale vacío y lo dice')
    check(not errores, f'sin errores de JavaScript {errores}')
    b.close()
print('\nTODAS LAS PRUEBAS PASARON')
