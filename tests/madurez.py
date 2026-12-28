"""
Pruebas del seguimiento de madurez (v2.39) y de la proyección a 14 días (v2.40) contra el simulador local. Independiente de e2e.py: puede correr a la vez en otro puerto.
    node tests/simulador.js 8791 &
    python tests/madurez.py 8791 [carpeta para capturas]
"""
import datetime as dt, io, json, re, sys, urllib.request
from pathlib import Path
import openpyxl
from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else '8791'
SHOTS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
BASE = f'http://localhost:{PORT}'
RAIZ = Path(__file__).resolve().parent.parent
VER = re.search(r"const VERSION = '([^']*)'", (RAIZ / 'index.html').read_text(encoding='utf-8')).group(1)
PIN = re.search(r"ADMIN_PIN_INICIAL:\s*'([^']*)'", (RAIZ / 'servidor' / 'Code.gs').read_text(encoding='utf-8')).group(1)


def api(token, action, **k):
    b = json.dumps(dict({'version': VER, 'action': action, 'token': token}, **k)).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request(BASE + '/exec', data=b, method='POST')).read())


def check(cond, msg):
    print(('OK    ' if cond else 'FALLA ') + msg)
    if not cond:
        sys.exit(1)


hoy = dt.date.today()
lunes = hoy - dt.timedelta(days=hoy.weekday()) - dt.timedelta(days=7)       # semana pasada completa: siempre hay lunes y domingo ya transcurridos
domingo = lunes + dt.timedelta(days=6)
F = lambda d: d.isoformat()
DMA = lambda d: d.strftime('%d/%m/%Y')

T = api('', 'login', usuario='admin', pin=PIN)['token']
api(T, 'finca_guardar', finca={'finca': 'Santa Ana', 'empresa': 'Bodega Aranjuez'})
api(T, 'finca_guardar', finca={'finca': 'Otra', 'empresa': 'Bodega Dos'})
for fin in ('Santa Ana', 'Otra'):   # cosecha en curso iniciada hace ~100 días: la prueba no depende de la fecha en que se corre
    ini = hoy - dt.timedelta(days=100)
    r = api(T, 'cosecha_guardar', cosecha={'finca': fin, 'cultivo': 'Vid', 'inicio': f'{min(ini.day, 28):02d}/{ini.month:02d}'})
    check(r.get('ok'), f'base: inicio de cosecha {fin} {r}')
r = api(T, 'importar', tabla='Lotes', filas=[{'finca': 'Santa Ana', 'lote': f'M{i}', 'variedad': 'Malbec', 'cultivo': 'Vid', 'activo': 'SI'} for i in range(1, 6)]
        + [{'finca': 'Santa Ana', 'lote': 'S1', 'variedad': 'Syrah', 'cultivo': 'Vid'}, {'finca': 'Otra', 'lote': 'O1', 'variedad': 'Malbec', 'cultivo': 'Vid'}])
check(r['altas'] == 7, f'base: lotes {r}')
api(T, 'usuario_guardar', usuario={'usuario': 'juan', 'nombre': 'Juan', 'rol': 'USUARIO', 'fincas': 'Santa Ana', 'empresa': 'Bodega Aranjuez', 'pin': '1234'})
api(T, 'usuario_guardar', usuario={'usuario': 'vero', 'nombre': 'Vero', 'rol': 'CONSULTA', 'empresa': 'Bodega Aranjuez', 'pin': '1234'})
api(T, 'usuario_guardar', usuario={'usuario': 'dos', 'nombre': 'Dos', 'rol': 'USUARIO', 'fincas': '*', 'empresa': 'Bodega Dos', 'pin': '1234'})
for u, e, f in (('lara', 'Bodega Aranjuez', 'Santa Ana'), ('lab2', 'Bodega Dos', '*')):
    check(api(T, 'usuario_guardar', usuario={'usuario': u, 'nombre': u.title(), 'rol': 'LABORATORIO', 'fincas': f, 'empresa': e, 'pin': '1234'}).get('ok'), f'base: usuario de laboratorio {u}')
J, V, D, L, D2 = (api('', 'login', usuario=u, pin='1234')['token'] for u in ('juan', 'vero', 'dos', 'lara', 'lab2'))


def cuad(x, y, d=.004):
    return json.dumps({'type': 'Polygon', 'coordinates': [[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]]})


r = api(T, 'poligonos_guardar', items=[{'empresa': 'Bodega Aranjuez', 'finca': 'Santa Ana', 'lote': l, 'geometria': cuad(-64.71 + .005 * (i % 3), -21.6 + .005 * (i // 3))}
                                       for i, l in enumerate(['M1', 'M2', 'M3', 'M4', 'M5', 'S1'])])
check(r.get('ok'), 'base: polígonos')

# ---------- servidor: registros ----------
n = 0


def mad(tok, lote, fecha, finca='Santa Ana', id=None, **d):
    global n
    n += 1
    return api(tok, 'sync', ops=[{'qid': n, 'op': 'alta', 'tabla': 'Madurez', 'id': id or f'm{n}', 'data': dict({'finca': finca, 'lote': lote, 'fecha_medicion': fecha, 'cantidad_racimos': 9}, **d)}])['resultados'][0]


check(mad(J, 'M1', F(lunes - dt.timedelta(28)), id='m-a', brix=16, acidez_total=9, acidez_malica=4, ph=3.1, indice_fenolico=30, peso_racimos_g=1350)['ok'], 'servidor: guarda una muestra')
x = next(z for z in api(J, 'consulta', filtros={})['datos']['Madurez'] if z['id'] == 'm-a')
check(x['peso_racimo_g'] == 150 and x['variedad'] == 'Malbec' and x['ph'] == 3.1 and x['en_cosecha'], 'servidor: peso medio de racimo y variedad del cuartel')
check(not mad(J, 'O1', F(lunes), finca='Otra', brix=20)['ok'], 'servidor: rechaza fincas no habilitadas')
check(not mad(J, 'M1', F(lunes))['ok'], 'servidor: rechaza una muestra sin parámetros')
check(not mad(J, 'M1', F(hoy + dt.timedelta(5)), brix=20)['ok'], 'servidor: rechaza una fecha futura')
check(not mad(J, 'M1', F(lunes), brix=20, cantidad_racimos=8.5)['ok'], 'servidor: rechaza una cantidad de racimos con decimales')
check(not api(V, 'sync', ops=[]).get('ok'), 'servidor: el usuario de consulta no carga')

# ---------- servidor: tabla de conversión ----------
TAB = [{'brix': '10', 'baume': '5,6', 'alcohol': '5'}, {'brix': '20', 'baume': '11,1', 'alcohol': '11'}, {'brix': '30', 'baume': '16,6', 'alcohol': '17'}]
check(not api(V, 'conversiones_guardar', cultivo='Vid', filas=TAB).get('ok'), 'conversión: el usuario de consulta no la carga')
check('laboratorio' in api(J, 'conversiones_guardar', cultivo='Vid', filas=TAB).get('error', ''), 'conversión: USUARIO no la carga (solo laboratorio y administrador)')
check(not api(L, 'conversiones_guardar', cultivo='Olivo', filas=TAB).get('ok'), 'conversión: rechaza un cultivo que la empresa no tiene')
check(not api(L, 'conversiones_guardar', cultivo='Vid', filas=TAB + [TAB[0]]).get('ok') and api(J, 'conversiones')['conversiones'] == [], 'conversión: todo o nada (Brix repetido)')
r = api(D2, 'conversiones_guardar', empresa='Bodega Aranjuez', cultivo='Vid', filas=TAB)
check(r.get('empresa') == 'Bodega Dos' and api(J, 'conversiones')['conversiones'] == [] and len(api(T, 'conversiones')['conversiones']) == 1,
      'conversión: el usuario solo la carga para su empresa y las demás no la ven')

# muestras: 4 semanas anteriores + semana pasada (M1 el lunes, M2 y M3 el domingo; M4 solo semanas antes; M5 nunca)
for s in range(3, 0, -1):
    for i, l in enumerate(['M1', 'M2', 'M3', 'M4']):
        for k in range(2):
            check(mad(J, l, F(lunes - dt.timedelta(7 * s)), brix=22 - 2 * s + i * .6 + k * .3, ph=3.2 + .05 * (3 - s))['ok'], f'muestra {l} {s} semanas antes') if k else mad(J, l, F(lunes - dt.timedelta(7 * s)), brix=22 - 2 * s + i * .6)
mad(J, 'M1', F(lunes), brix=22)
mad(J, 'M2', F(domingo), brix=23)
mad(J, 'M3', F(domingo), brix=24)

# ---------- rol LABORATORIO en el servidor (v2.42) ----------
check(not api(T, 'usuario_guardar', usuario={'usuario': 'sinf', 'nombre': 'S', 'rol': 'LABORATORIO', 'empresa': 'Bodega Aranjuez', 'pin': '1234'}).get('ok'), 'laboratorio: exige al menos una finca')
op = lambda tabla, id, **k: {'qid': id, 'op': 'alta', 'tabla': tabla, 'id': id, 'data': dict({'finca': 'Santa Ana', 'lote': 'S1'}, **k)}
r = api(L, 'sync', ops=[op('Fenologia', 'lf', fase='Envero', fecha_inicio=F(lunes)), op('Madurez', 'lm', fecha_medicion=F(lunes - dt.timedelta(20)), brix=15), op('Madurez', 'lo', finca='Otra', lote='O1', fecha_medicion=F(lunes), brix=15)])['resultados']
check([z['ok'] for z in r] == [False, True, False], f'laboratorio: carga Madurez en sus fincas y nada más {r}')
check(api(L, 'sync', ops=[{'qid': 2, 'op': 'baja', 'tabla': 'Madurez', 'id': 'lm', 'data': {'motivo': 'prueba'}}])['resultados'][0]['ok'], 'laboratorio: da de baja una muestra')
check(all(not api(L, a, finca='Santa Ana', lote='S1', motivo='x', filas=[], items=[]).get('ok') for a in ('lote_inactivar', 'pronosticos_guardar', 'usuarios_listar', 'importar', 'poligonos_guardar')), 'laboratorio: sin lotes, pronósticos ni administración')
check(api(L, 'consulta', filtros={'exportar': True}).get('ok') and api(L, 'poligonos')['poligonos'] and not any(z['puede'] for z in api(L, 'lotes_vigentes')['lotes']), 'laboratorio: exporta, ve los mapas y no edita lotes')

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True, device_scale_factor=2 if SHOTS else 1)
    pg = c.new_page(); errores = []; dial = []; aceptar = [True]
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.on('dialog', lambda d: (dial.append(d.message), d.accept() if aceptar[0] else d.dismiss()))

    def foto(n):
        if SHOTS:
            pg.wait_for_timeout(450); pg.screenshot(path=str(SHOTS / f'{n}.png'), full_page=True)

    def entrar(u, pin):
        pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin'); pg.fill('#fLogin [name=usuario]', u); pg.fill('#fLogin [name=pin]', pin)
        pg.click('#fLogin button[type=submit]'); pg.wait_for_selector('#login', state='hidden'); pg.wait_for_timeout(500)

    entrar('juan', '1234'); pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)
    check(pg.is_hidden('#cnvCarga') and pg.is_visible('#dPro') and pg.evaluate("$('#cnvCarga').classList.contains('hide') && espejo.Madurez.length > 0"), 'USUARIO: ve la tabla de conversión y no la carga')
    pg.evaluate("ses = null; localStorage.removeItem('ses')")
    entrar('lara', '1234')
    vis = pg.eval_on_selector_all('nav button', 'o => o.filter(x => !x.classList.contains("hide")).map(x => x.dataset.tab)')
    check(vis == ['mad', 'ubi', 'con', 'cola', 'cta'] and pg.is_visible('#mad') and pg.evaluate("espejo.fecha === null && !polig.items.length"), f'laboratorio: pestañas y copias del usuario anterior en blanco {vis}')
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)
    check(pg.is_hidden('#dPro') and pg.is_visible('#dExp') and pg.is_visible('#dCnv'), 'laboratorio: Consulta sin pronóstico, con Excel y tabla de conversión')
    pg.evaluate("espejo.Fenologia.push({ id: 'ff', finca: 'Santa Ana', lote: 'M1', variedad: 'Malbec', fase: 'Envero', fecha_inicio: '%s', estado: 'ACTIVO' })" % F(lunes))
    pg.select_option('#cTabla', 'Fenologia'); pg.wait_for_timeout(200)
    check(pg.locator('#cLista .card').count() >= 1 and pg.locator('#cLista [data-editar], #cLista [data-baja], #cLista [data-cerrar]').count() == 0, 'laboratorio: ve Fenología sin botones de edición')
    # ---------- formulario ----------
    pg.click('nav button[data-tab=mad]')
    q = lambda k: f'#fMad [name={k}]'
    check(pg.input_value(q('cantidad_racimos')) == '9' and not pg.is_checked(q('confirma_racimos')), 'formulario: propone 9 racimos sin confirmar')
    pg.select_option(q('finca'), 'Santa Ana'); pg.select_option(q('lote'), 'S1'); pg.fill(q('brix'), '21.5'); pg.fill(q('peso_racimos_g'), '1350')
    check('150 g por racimo' in pg.inner_text('#madVivo') and '°Bé' not in pg.inner_text('#madVivo'), 'formulario: peso medio de racimo; sin tabla no convierte')
    pg.click('#fMad button[type=submit]'); pg.wait_for_timeout(200)
    check('Confirmá la cantidad' in pg.inner_text('#fMad') and pg.evaluate('cola.length') == 0, 'formulario: no guarda sin confirmar la cantidad de racimos')
    foto('form')
    pg.check(q('confirma_racimos')); aceptar[0] = False; pg.fill(q('ph'), '35')
    pg.click('#fMad button[type=submit]'); pg.wait_for_timeout(200)
    check(any('pH 35 fuera de rango' in m for m in dial) and pg.input_value(q('brix')) == '21.5', 'formulario: pregunta si el pH está fuera de rango')
    dial.clear(); aceptar[0] = True; pg.fill(q('ph'), '3.5'); pg.click('#fMad button[type=submit]'); pg.wait_for_timeout(700)
    check(dial == [] and pg.input_value(q('brix')) == '' and pg.input_value(q('cantidad_racimos')) == '9' and not pg.is_checked(q('confirma_racimos')) and pg.evaluate('!formSucio(fMad)'),
          'formulario: guarda sin preguntar por el GPS y vuelve a pedir la confirmación')
    pg.fill(q('cantidad_racimos'), '12')
    check(pg.is_checked(q('confirma_racimos')), 'formulario: escribir otra cantidad ya la confirma')
    pg.evaluate("racimosPorDefecto(); marcarLimpio(fMad)")
    s1 = [z for z in api(J, 'consulta', filtros={})['datos']['Madurez'] if z['lote'] == 'S1']
    check(len(s1) == 1 and s1[0]['cantidad_racimos'] == 9 and s1[0]['peso_racimo_g'] == 150, 'formulario: el registro llega a la planilla')

    # ---------- consulta ----------
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1500)
    pg.select_option('#cTabla', 'Madurez'); pg.wait_for_timeout(200)
    par = pg.eval_on_selector_all('#cInd option', 'o => o.map(x => x.value)')
    check(par[0] == 'brix' and 'baume' not in par and 'alcohol' not in par, 'consulta: sin tabla de conversión ofrece solo Brix')
    check(pg.locator('#madSvg').count() == 0 and 'Elegí una finca' in pg.inner_text('#cResumen'), 'consulta: el gráfico pide finca y variedad')
    pg.select_option('#cFinca', 'Santa Ana'); pg.select_option('#cVar', 'Malbec'); pg.wait_for_timeout(500)
    tj = pg.inner_text('#madCard')
    check(DMA(domingo) in tj and '23,5' in tj and '2 muestras en 2 cuarteles' in tj, f'consulta: tarjeta con la fecha de la última medición y la media {tj!r}')
    filas = pg.eval_on_selector_all('#madTab tr', 't => t.slice(1).map(r => [...r.cells].map(c => c.textContent))')
    check(len(filas) == 6 and filas[-1][0] == DMA(domingo) and filas[-1][5] == '23,5' and filas[1][1] == '8', f'consulta: una caja por fecha {filas}')
    ptos = pg.get_attribute('#madLin', 'points').split()
    xs = [float(z.split(',')[0]) for z in ptos]
    check(len(ptos) == 6 and xs == sorted(xs) and abs((xs[2] - xs[1]) - (xs[3] - xs[2])) < .5 and (xs[5] - xs[4]) < (xs[4] - xs[3]), f'consulta: la línea une las medianas a escala de tiempo {ptos}')
    est = lambda: pg.evaluate("Object.fromEntries([...document.querySelectorAll('#mapa path')].map(p => [p.dataset.lote, p.dataset.est]))")
    check(est() == {'M1': 'dato', 'M2': 'dato', 'M3': 'dato', 'M4': 'rojo', 'M5': 'rojo', 'S1': 'fuera'}, f'mapa: rojo sin muestra en la semana (el lunes y el domingo cuentan) {est()}')
    check('M4, M5' in pg.inner_text('.madRojo') and DMA(lunes) in pg.inner_text('#mapaLey') and DMA(domingo) in pg.inner_text('#mapaLey'), 'mapa: semana de lunes a domingo y lista de cuarteles en rojo')
    check('Última muestra ' + DMA(lunes - dt.timedelta(7)) in pg.get_attribute('#mapa path[data-lote=M4]', 'data-tip'), 'mapa: la etiqueta dice la última muestra')
    pg.select_option('#cInd', 'ph'); pg.wait_for_timeout(200)
    check(DMA(lunes - dt.timedelta(7)) in pg.inner_text('#madCard') and 'pH' in pg.inner_text('#madG'), 'consulta: con otro parámetro, su última medición')
    pg.select_option('#cInd', 'brix'); pg.wait_for_timeout(200)

    # ---------- tabla de conversión por la interfaz ----------
    pg.click('#dCnv summary'); pg.wait_for_timeout(600)
    with pg.expect_download() as d:
        pg.click('#bCnvPlant')
    wb = openpyxl.load_workbook(io.BytesIO(Path(d.value.path()).read_bytes())); ws = wb['Conversion']
    check([z.value for z in ws[1]] == ['brix', 'baume', 'alcohol'] and ws.max_row > 30, 'conversión: baja la planilla')
    for f in range(2, ws.max_row + 1):
        z = ws.cell(f, 1).value
        if z % 5 == 0:
            ws.cell(f, 2, round(z * .55, 2)); ws.cell(f, 3, z * .6 - 1)
    out = io.BytesIO(); wb.save(out)
    pg.set_input_files('#cnvFile', {'name': 'conv.xlsx', 'mimeType': 'application/octet-stream', 'buffer': out.getvalue()}); pg.wait_for_timeout(400)
    check('5 filas' in pg.inner_text('#cnvPrev'), 'conversión: lee el Excel completado')
    pg.click('#bCnvCargar'); pg.wait_for_timeout(1200)
    check('Bodega Aranjuez' in pg.inner_text('#cnvLista') and '10 a 30' in pg.inner_text('#cnvLista'), 'conversión: muestra la tabla vigente')
    pg.click('#dCnv summary')
    tj = pg.inner_text('#madCard')
    check('12,9 °Bé' in tj and '13,1 % vol' in tj, f'conversión: la tarjeta de Brix muestra Baumé y alcohol {tj!r}')   # 23,5·0,55 = 12,925 · 23,5·0,6−1 = 13,1
    foto('consulta')
    pg.select_option('#cInd', 'alcohol'); pg.wait_for_timeout(300)
    check('13,1' in pg.inner_text('#madCard b.v') and '% vol' in pg.inner_text('#madG h4'), 'conversión: alcohol potencial como parámetro del gráfico')
    check(pg.evaluate("[convertir(conv.items[0], 9, 1), convertir(conv.items[0], 31, 1), convertir(conv.items[0], 10, 1), convertir(conv.items[0], 30, 2)]") == ['', '', 5.5, 17], 'conversión: fuera del rango de la tabla no convierte')
    pg.set_input_files('#cnvFile', {'name': 'mala.csv', 'mimeType': 'text/csv', 'buffer': 'brix;baume\n20;11\n20;12\n'.encode()}); pg.wait_for_timeout(200)
    check('repetido' in pg.text_content('#cnvPrev') and pg.evaluate("document.querySelector('#bCnvCargar').disabled"), 'conversión: rechaza un archivo con Brix repetidos')

    # ---------- proyección a 14 días (v2.40) ----------
    pg.select_option('#cInd', 'brix'); pg.wait_for_timeout(200)
    check(pg.is_hidden('#cCalD'), 'calidad: sin pronóstico de cosecha cargado el filtro no aparece')
    tx = pg.inner_text('.madPro')
    check(pg.locator('.madPro').count() == 1 and 'Malbec' in tx and (domingo + dt.timedelta(14)).strftime('%d/%m') in tx and pg.locator('#madProV').count() == 1, f'proyección: finca + variedad a 7 y 14 días de la última muestra {tx!r}')
    pg.select_option('#cInd', 'alcohol'); pg.wait_for_timeout(200)
    check('% vol' in pg.inner_text('.madPro') and pg.locator('#madProV').count() == 1, 'proyección: alcohol sale del Brix con la tabla')
    pg.select_option('#cInd', 'peso_racimo_g'); pg.wait_for_timeout(200)
    check(pg.locator('.madPro').count() == 0, 'proyección: peso de racimo no se proyecta')
    pg.select_option('#cInd', 'brix'); pg.select_option('#cVar', 'Syrah'); pg.wait_for_timeout(200)
    check('sin proyección' in pg.inner_text('.madPro') and pg.locator('#madProV').count() == 0, 'proyección: con pocas muestras no se genera')
    pg.select_option('#cVar', 'Malbec'); pg.select_option('#cLote', 'M1'); pg.wait_for_timeout(200)
    check(pg.locator('.madPro').count() == 2 and 'Cuartel M1' in pg.inner_text('.madPro >> nth=0') and pg.locator('#madProL').count() == 1
          and pg.locator('#madTab tr').count() == 7 and len(pg.get_attribute('#madLinL', 'points').split()) == 5, 'cuartel: su curva y su proyección, con las cajas de la variedad atrás')
    foto('cuartel')
    pg.select_option('#cVar', ''); pg.select_option('#cLote', 'M1'); pg.wait_for_timeout(200)
    check('Malbec' in pg.inner_text('#madG h4') and pg.locator('#madTab tr').count() == 7, 'cuartel: sin variedad elegida usa la del cuartel')
    pg.select_option('#cLote', 'M5'); pg.wait_for_timeout(200)
    check('Sin muestras' in pg.inner_text('#cResumen'), 'cuartel: sin muestras lo dice')
    pg.select_option('#cLote', ''); pg.select_option('#cVar', 'Malbec')
    r = api(J, 'pronosticos_guardar', filas=[{'finca': 'Santa Ana', 'lote': l, 'fecha_pronostico': F(hoy), 'kg_totales': 1000, 'calidad': k} for l, k in (('M1', '10'), ('M2', '10'), ('M3', '9'), ('M4', '9'))])
    check(r.get('guardados') == 4, f'base: pronóstico de cosecha {r}')
    pg.evaluate('cargarPronosticos(true)'); pg.wait_for_timeout(600)
    check(pg.is_visible('#cCal') and pg.eval_on_selector_all('#cCal option', 'o => o.map(x => x.value)') == ['', '9', '10'], 'calidad: el filtro aparece con el pronóstico cargado')
    pg.select_option('#cCal', '9'); pg.wait_for_timeout(200)
    check(pg.eval_on_selector_all('#cLote option', 'o => o.map(x => x.value)') == ['', 'M3', 'M4'] and 'calidad 9' in pg.inner_text('.madPro') and est()['M1'] == 'fuera' and est()['M4'] == 'rojo'
          and pg.locator('#madTab tr').last.locator('td').nth(1).text_content() == '1', 'calidad: gráfico, proyección, mapa y lotes solo con los cuarteles de esa calidad')
    foto('calidad')
    pg.select_option('#cTabla', 'Equilibrio'); check(pg.is_hidden('#cCalD') and pg.input_value('#cCal') == '', 'calidad: solo en Madurez')
    pg.select_option('#cTabla', 'Madurez'); pg.select_option('#cFinca', 'Santa Ana'); pg.select_option('#cVar', 'Malbec'); pg.wait_for_timeout(200)
    # modelo: recupera una curva conocida, la tasa baja al acercarse a la meseta y la meseta se corrige con muestras nuevas
    m = pg.evaluate("""() => { const f = (A, k, n) => [0, 1, 2, 3].map(l => Array.from({ length: n }, (_, i) => [i * 7, A - (A - 15 - l * .5) * Math.exp(-k * i)]));
        const a = proyMad('brix', f(24, .35, 6)), b = proyMad('brix', f(28, .3, 3)), c = proyMad('brix', f(28, .3, 7)), t = proyMad('acidez_total', [[[0, 18], [7, 14.2], [14, 11.5], [21, 9.6]]]);
        return { A: a.A, x14: a.v(14), real: 24 - (24 - 15.75) * Math.exp(-.35 * 7), t1: a.v(7) - a.v(0), t2: a.v(14) - a.v(7), est: a.est, b: b.A, c: c.A, at: [t.v(0), t.v(14), t.est],
          dos: proyMad('brix', [[[0, 18], [14, 21]]]).falta, seguidas: proyMad('brix', [[[0, 18], [3, 19], [6, 20]]]).falta }; }""")
    check(abs(m['A'] - 24) < .8 and abs(m['x14'] - m['real']) < .3 and m['t1'] > m['t2'] > 0 and m['est'] == 'meseta', f'modelo: recupera la meseta y se frena {m}')
    check(m['b'] < m['c'] and abs(m['c'] - 28) < 1 and m['at'][1] < m['at'][0] and m['dos'] and m['seguidas'], 'modelo: la meseta se corrige con cada muestra, la acidez baja y exige 3 fechas en 10 días')
    m = pg.evaluate("""() => { const v = espejo.Madurez, viejas = [0, 1, 2, 3].map(i => ({ id: 'v' + i, finca: 'Santa Ana', lote: 'M1', variedad: 'Malbec', cultivo: 'Vid', empresa: 'Bodega Aranjuez', en_cosecha: false,
        fecha_medicion: diaISO(diaN(v[0].fecha_medicion) - 365 + i * 7), brix: 10 })), antes = $('.madPro').innerText; espejo.Madurez = [...v, ...viejas]; renderConsulta();
        const desp = $('.madPro').innerText, n = $$('#madTab tr').length; espejo.Madurez = v; renderConsulta(); return [antes === desp, n]; }""")
    check(m == [True, 7], f'cosechas: las de otros años no entran en el gráfico ni en la proyección {m}')

    # ---------- editar, baja y Excel ----------
    pg.select_option('#cInd', 'brix'); pg.locator('#cLista [data-editar]').first.click(); pg.wait_for_timeout(300)
    check(pg.is_visible('#mad') and pg.is_checked(q('confirma_racimos')) and '°Bé' in pg.inner_text('#madVivo'), 'editar: abre la muestra en Madurez')
    pg.fill(q('acidez_total'), '6.2'); pg.click('#fMad button[type=submit]'); pg.wait_for_timeout(800)
    check(any(z['acidez_total'] == 6.2 for z in api(J, 'consulta', filtros={})['datos']['Madurez']), 'editar: completa un dato que faltaba')
    pg.click('nav button[data-tab=con]'); pg.click('#dExp summary'); pg.fill('#xDesde', F(lunes - dt.timedelta(60)))
    with pg.expect_download() as d:
        pg.click('#bExcel')
    ws = openpyxl.load_workbook(io.BytesIO(Path(d.value.path()).read_bytes()))['Madurez']; H = [z.value for z in ws[1]]
    check(H == ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'variedad', 'seleccion', 'anio_plantacion', 'fecha_medicion', 'brix', 'acidez_total', 'acidez_malica', 'ph', 'indice_fenolico', 'cantidad_racimos', 'peso_racimos_g', 'observaciones'] and ws.max_row > 20, f'exportar: hoja Madurez solo con los datos cargados {H}')
    pg.click('#dExp summary')

    # ---------- sin señal ----------
    pg.click('nav button[data-tab=mad]'); c.set_offline(True); pg.evaluate("dispatchEvent(new Event('offline'))")
    pg.select_option(q('lote'), 'M5'); pg.fill(q('brix'), '20'); pg.fill(q('fecha_medicion'), F(domingo)); pg.check(q('confirma_racimos')); pg.click('#fMad button[type=submit]'); pg.wait_for_timeout(300)
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(500)
    check(est()['M5'] == 'dato' and 'M5' not in pg.inner_text('.madRojo'), 'sin señal: la muestra pendiente ya cuenta en el mapa y el gráfico')
    c.set_offline(False); pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1000)
    check(pg.evaluate('cola.length') == 0, 'sin señal: al volver la señal se sincroniza')
    check(not errores, f'sin errores de JavaScript {errores}')
    # muchas fechas seguidas: el gráfico se desplaza de costado
    pg.evaluate("""() => { for (let i = 0; i < 60; i++) for (let j = 0; j < 5; j++) espejo.Madurez.push({ id: 'z' + i + '-' + j, finca: 'Santa Ana', lote: 'M1', variedad: 'Malbec', cultivo: 'Vid', empresa: 'Bodega Aranjuez',
        fecha_medicion: diaISO(diaN('%s') - i), brix: 24 - i * .15 + j * .4 }); renderConsulta(); }""" % F(domingo)); pg.wait_for_timeout(300)
    d = pg.evaluate("(() => { const s = document.querySelector('#madSc'); return [s.scrollWidth, s.clientWidth, s.scrollLeft, document.documentElement.scrollWidth]; })()")
    check(d[0] > d[1] and d[2] > 0 and d[3] <= 390, f'gráfico: con muchas fechas se desplaza y arranca en la última {d}')
    foto('muchas')
    c.close()

    # ---------- rol CONSULTA y admin ----------
    for u, pin in (('vero', '1234'), ('admin', PIN)):
        c = b.new_context(viewport={'width': 390, 'height': 844}); pg = c.new_page(); pg.on('pageerror', lambda e: errores.append(str(e)))
        entrar(u, pin); pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1500)
        pg.select_option('#cTabla', 'Madurez'); pg.select_option('#cFinca', 'Santa Ana'); pg.select_option('#cVar', 'Malbec'); pg.wait_for_timeout(300)
        pg.click('#dCnv summary'); pg.wait_for_timeout(500)
        if u == 'vero':
            check(pg.is_hidden('nav button[data-tab=mad]') and pg.is_hidden('#cnvCarga') and pg.is_visible('#madSvg') and '°Bé' in pg.inner_text('#madCard'), 'rol CONSULTA: ve gráfico y tabla, no carga')
        else:
            # importar y consultar enseguida (v2.41): la descarga es reciente y aun así aparece lo importado
            pg.evaluate("$('#iTabla').value = 'Madurez'; $('#iTabla').onchange()"); pg.on('dialog', lambda d: d.accept())
            pg.set_input_files('#iFile', {'name': 'm.csv', 'mimeType': 'text/csv', 'buffer': f'id;finca;lote;fecha_medicion;brix\nimp1;Santa Ana;M5;{F(lunes)};21,7\n'.encode()}); pg.wait_for_timeout(300)
            pg.evaluate("$('#bImportar').onclick()"); pg.wait_for_timeout(1500)
            check(pg.evaluate("vista('Madurez').some(r => r.id === 'imp1' && r.brix === 21.7)"), 'importar: los datos aparecen en Consulta sin esperar')
            api(T, 'importar', tabla='Madurez', filas=[{'id': 'imp2', 'finca': 'Santa Ana', 'lote': 'M5', 'fecha_medicion': F(domingo), 'brix': '22'}])
            pg.click('#bRefr'); pg.wait_for_timeout(1000)
            check(pg.evaluate("vista('Madurez').some(r => r.id === 'imp2')"), 'consulta: el botón Actualizar baja lo último')
            if SHOTS: pg.locator('#con').screenshot(path=str(SHOTS / 'actualizar.png'))
            check(pg.is_visible('#cnvEmp') and pg.locator('#cnvEmp option').count() == 2 and pg.locator('#cnvLista .card').count() == 2, 'admin: elige la empresa de la tabla')
            pg.select_option('#cTabla', 'Equilibrio'); pg.wait_for_timeout(200)
            check('Yemas/m' in pg.inner_text('#cInd') and pg.inner_text('#lblCInd') == 'Indicador', 'consulta: Equilibrio recupera sus indicadores')
        c.close()
    check(not errores, f'sin errores de JavaScript {errores}')
    b.close()
print('\nTODAS LAS PRUEBAS DE MADUREZ PASARON')
