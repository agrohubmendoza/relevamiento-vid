"""
Prueba de punta a punta de la app contra el simulador local.

Requisitos: Node.js, Python 3, Playwright (pip install playwright && python -m playwright install chromium)
Uso (desde la raíz del repo):
    node tests/simulador.js 8790 &      # levantar el simulador
    python tests/e2e.py                 # correr las pruebas
Sale con código 0 si todo pasa; imprime FALLA y sale con 1 ante el primer error.

Además de altas/consultas/permisos, cubre:
- franja MODO PRUEBA y elección de servidor según la dirección (localhost = app real, 127.0.0.1 = preview)
- actualización automática: con un formulario a medio completar NO recarga; al guardar, sincroniza y recarga
- versión mínima en el servidor: rechazo sin perder la Cola, actualización sola y reenvío
- compatibilidad con la app anterior (v2.3) y columnas versión / última sincronización en Admin › Usuarios
"""
import json, re, sys, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = 'http://localhost:8790'
CODE = (Path(__file__).resolve().parent.parent / 'servidor' / 'Code.gs').read_text(encoding='utf-8')
ADMIN_PIN = re.search(r"ADMIN_PIN_INICIAL:\s*'([^']*)'", CODE).group(1)
APP_VERSION = re.search(r"const VERSION = '([^']*)'", (Path(__file__).resolve().parent.parent / 'index.html').read_text(encoding='utf-8')).group(1)


def api(body, version=True):
    if version:
        body = dict({'version': APP_VERSION}, **body)
    req = urllib.request.Request(BASE + '/exec', data=json.dumps(body).encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read())


def api_p(body):
    """Pedido al servidor de PRUEBA del simulador (/exec-pruebas)."""
    body = dict({'version': APP_VERSION}, **body)
    req = urllib.request.Request(BASE + '/exec-pruebas', data=json.dumps(body).encode(), method='POST')
    return json.loads(urllib.request.urlopen(req).read())


def cuadro(x, y, d):
    """Polígono cuadrado (anillo cerrado) con esquina en x, y y lado d."""
    return [[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]]


def sim(ruta):
    """Controles del simulador: /__version?v=X (publicar versión nueva), /__min?v=X (versión mínima del servidor)."""
    urllib.request.urlopen(BASE + ruta).read()


def dump(pruebas=False):
    return json.loads(urllib.request.urlopen(BASE + '/__dump' + ('?pruebas' if pruebas else '')).read())


def contiene(filas, texto):
    return any(texto in [str(x) for x in (f or [])] for f in filas)


def check(cond, msg):
    print(('OK    ' if cond else 'FALLA ') + msg)
    if not cond:
        sys.exit(1)


# ---------- datos de base vía API (como admin) ----------
r = api({'action': 'login', 'usuario': 'admin', 'pin': ADMIN_PIN})
check(r.get('ok'), 'login admin por API')
T = r['token']
api({'action': 'importar', 'token': T, 'tabla': 'Lotes', 'filas': [
    {'finca': 'Santa Ana', 'lote': 'L01', 'variedad': 'Malbec', 'seleccion': 'Clon 595'},
    {'finca': 'Santa Ana', 'lote': 'L02', 'variedad': 'Syrah'},
    {'finca': 'Chaguaya', 'lote': 'L01', 'variedad': 'Tannat', 'seleccion': 'Masal Chaguaya'}]})
api({'action': 'usuario_guardar', 'token': T, 'usuario': {
    'usuario': 'juan', 'nombre': 'Juan Pérez', 'rol': 'USUARIO', 'fincas': 'Santa Ana', 'pin': '1234'}})
api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [
    {'id': 'f-ch', 'finca': 'Chaguaya', 'lote': 'L01', 'fase': 'Floración', 'fecha_inicio': '2026-10-20'}]})

# ---------- selección del lote ----------
r = api({'action': 'catalogo', 'token': T})
check(any(c['seleccion'] == 'Clon 595' for c in r['catalogo']), 'selección: el catálogo trae la selección del lote')
api({'action': 'lote_guardar', 'token': T, 'dispositivo': 'v2.3 Mozilla', 'lote': {'finca': 'Chaguaya', 'lote': 'L01', 'variedad': 'Tannat', 'superficie_ha': '3'}}, version=False)
lt = {(l['finca'], l['lote']): l for l in api({'action': 'lotes_listar', 'token': T})['lotes']}
check(lt[('Chaguaya', 'L01')]['seleccion'] == 'Masal Chaguaya', 'selección: la app 2.3 (sin el campo) no la borra al editar un lote')
f = api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Fenologia']
check(f and f[0]['seleccion'] == 'Masal Chaguaya', 'selección: la consulta la devuelve en cada registro')

# ---------- plantaciones (replante) ----------
api({'action': 'importar', 'token': T, 'tabla': 'Lotes', 'filas': [{'finca': 'Chaguaya', 'lote': 'L02', 'variedad': 'Cabernet'}]})
api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [
    {'id': 'pl-viejo', 'finca': 'Chaguaya', 'lote': 'L02', 'fase': 'Brotación', 'fecha_inicio': '2026-09-20'},
    {'id': 'pl-nuevo', 'finca': 'Chaguaya', 'lote': 'L02', 'fase': 'Floración', 'fecha_inicio': '2026-11-05'}]})
r = api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Chaguaya', 'lote': 'L02', 'variedad': 'Merlot', 'seleccion': 'Clon 181',
                                                          'anio_plantacion': '2026', 'nueva_plantacion': True}})
check(r.get('ok') and r['resultado'] == 'alta', 'replante: se agrega una plantación nueva')
filas = [l for l in api({'action': 'lotes_listar', 'token': T})['lotes'] if l['finca'] == 'Chaguaya' and l['lote'] == 'L02']
check(len(filas) == 2 and filas[0]['variedad'] == 'Cabernet', 'replante: la plantación anterior queda como historia')
cat = [c for c in api({'action': 'catalogo', 'token': T})['catalogo'] if c['finca'] == 'Chaguaya' and c['lote'] == 'L02']
check(len(cat) == 1 and cat[0]['variedad'] == 'Merlot', 'replante: para cargar solo aparece la plantación vigente')
fen = {x['id']: x for x in api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Fenologia']}
check(fen['pl-viejo']['variedad'] == 'Cabernet' and fen['pl-viejo']['plantacion_actual'] is False, 'replante: registro antes del 1/10 queda en la plantación anterior')
check(fen['pl-nuevo']['variedad'] == 'Merlot' and fen['pl-nuevo']['plantacion_actual'] is True, 'replante: registro desde el 1/10 es del lote nuevo')
hoja = dump()['Fenologia']; h = hoja[0]
fila = next(x for x in hoja if x and x[0] == 'pl-viejo')
check(fila[h.index('variedad')] == 'Cabernet' and fila[h.index('anio_plantacion')] == '', 'replante: la planilla recalcula la variedad de los registros')
r = api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Chaguaya', 'lote': 'L02', 'variedad': 'Syrah', 'anio_plantacion': '2025', 'nueva_plantacion': True}})
check(r.get('ok') is False, 'replante: el año debe ser posterior a la plantación vigente')
r = api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Chaguaya', 'lote': 'L02', 'variedad': 'Cabernet', 'anio_plantacion': '2001', 'anio_original': ''}})
check(r.get('resultado') == 'mod', 'plantación: se puede completar el año de la plantación vieja')
api({'action': 'lote_guardar', 'token': T, 'dispositivo': 'v2.3 Mozilla', 'lote': {'finca': 'Chaguaya', 'lote': 'L02', 'variedad': 'Merlot', 'superficie_ha': '2'}}, version=False)
filas = [l for l in api({'action': 'lotes_listar', 'token': T})['lotes'] if l['finca'] == 'Chaguaya' and l['lote'] == 'L02']
check([str(x['anio_plantacion']) for x in filas] == ['2001', '2026'] and filas[1]['seleccion'] == 'Clon 181',
      'compatibilidad: la app vieja modifica la plantación vigente sin tocar el año ni la selección')

# ---------- momento Posfloración ----------
r = api({'action': 'sync', 'token': T, 'ops': [{'qid': 'pf', 'op': 'alta', 'tabla': 'Equilibrio', 'id': 'pf-1', 'data': {
    'finca': 'Santa Ana', 'lote': 'L01', 'momento': 'posfloracion', 'unidad': 'Claro', 'fecha_medicion': '2025-12-01',
    'mts_totales': 5, 'brotes_totales': 40, 'racimos_totales': 60, 'chupones': 2, 'brotes_pitones': 10, 'brotes_racimos': 35}}]})
eq = {x['id']: x for x in api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Equilibrio']}
check(r['resultados'][0]['ok'] and eq['pf-1']['momento'] == 'Posfloración' and eq['pf-1']['fertilidad_rac_brote'] == 1.5,
      'Posfloración: se guarda con las variables e índices de prefloración')
check(eq['pf-1']['fertilidad_neta'] == 1.714, 'fertilidad neta = racimos / brotes con racimos (60/35)')

# ---------- momento Posraleo y Evaluación de raleo (v2.26) ----------
r = api({'action': 'sync', 'token': T, 'ops': [{'qid': 'pr', 'op': 'alta', 'tabla': 'Equilibrio', 'id': 'pr-1', 'data': {
    'finca': 'Santa Ana', 'lote': 'L01', 'momento': 'Posraleo', 'unidad': 'Planta', 'fecha_medicion': '2025-12-20',
    'mts_totales': 1.2, 'brotes_totales': 12, 'brotes_racimos': 10, 'racimos_totales': 15}}]})
eq = {x['id']: x for x in api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Equilibrio']}
check(r['resultados'][0]['ok'] and eq['pr-1']['momento'] == 'Posraleo' and eq['pr-1']['racimos_m'] == 12.5 and eq['pr-1']['fertilidad_neta'] == 1.5,
      'Posraleo: se guarda en Equilibrio con sus índices')
r = api({'action': 'sync', 'token': T, 'ops': [{'qid': 'ra', 'op': 'alta', 'tabla': 'Raleo', 'id': 'ra-1', 'data': {
    'finca': 'Santa Ana', 'lote': 'L01', 'fecha_medicion': '2025-12-20', 'plantas_medidas': 10, 'mts_totales': 12, 'mts_cordon': 11,
    'brotes_totales': 150, 'brotes_racimos': 120, 'racimos_preraleo': 200, 'racimos_posraleo': 150}}]})
d = api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']
ra = {x['id']: x for x in d['Raleo']}
check(r['resultados'][0]['ok'] and ra['ra-1']['raleo_pct'] == 25 and ra['ra-1']['racimos_pos_planta'] == 15 and ra['ra-1']['variedad'] == 'Malbec'
      and 'ra-1' not in {x['id'] for x in d['Equilibrio']}, 'Evaluación de raleo: hoja aparte, tasa de raleo 25 % (200 → 150)')
check(any(a[3] == 'ALTA' and a[4] == 'Raleo' for a in dump()['Auditoria']), 'Evaluación de raleo: el alta queda en Auditoría')

# ---------- varias empresas ----------
r = api({'action': 'finca_guardar', 'token': T, 'finca': {'finca': 'OTR', 'empresa': 'Otra Bodega', 'nombre': 'Otra finca'}})
check(r.get('resultado') == 'alta', 'empresas: alta de finca de otra empresa')
fl = api({'action': 'fincas_listar', 'token': T})
check({'Santa Ana', 'Chaguaya'} <= {f['finca'] for f in fl['fincas'] if f['empresa'] == 'Bodega Aranjuez'} and fl['empresas'] == ['Bodega Aranjuez', 'Otra Bodega'],
      'empresas: las fincas existentes quedan en Bodega Aranjuez')
api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'OTR', 'lote': 'L1', 'variedad': 'Malbec'}})
api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [{'id': 'otr-1', 'finca': 'OTR', 'lote': 'L1', 'fase': 'Floración', 'fecha_inicio': '2026-10-15'}]})
r = api({'action': 'usuario_guardar', 'token': T, 'usuario': {'usuario': 'ana', 'nombre': 'Ana', 'rol': 'USUARIO', 'empresa': 'Otra Bodega', 'fincas': 'OTR', 'pin': '4321'}})
check(r.get('ok') is True, 'empresas: alta de usuario de otra empresa')
r = api({'action': 'usuario_guardar', 'token': T, 'usuario': {'usuario': 'mal', 'nombre': 'Mal', 'rol': 'USUARIO', 'empresa': 'Otra Bodega', 'fincas': 'Santa Ana', 'pin': '1111'}})
check(r.get('ok') is False and 'Santa Ana' in r['error'], 'empresas: no se puede asignar una finca de otra empresa')
A = api({'action': 'login', 'usuario': 'ana', 'pin': '4321'})['token']
Uj = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'})['token']
fin = lambda tok: {x['finca'] for x in api({'action': 'consulta', 'token': tok, 'filtros': {}})['datos']['Fenologia']}
check(fin(A) == {'OTR'}, 'empresas: el usuario solo ve las fincas de su empresa')
check('OTR' not in fin(Uj) and {'Santa Ana', 'Chaguaya'} & fin(Uj), 'empresas: Bodega Aranjuez no ve datos de otra empresa')
todo = api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Fenologia']
check({'OTR', 'Chaguaya'} <= {x['finca'] for x in todo} and all(x.get('empresa') for x in todo), 'empresas: el administrador general ve todas, con su empresa')
solo = api({'action': 'consulta', 'token': T, 'filtros': {'empresa': 'Otra Bodega'}})['datos']['Fenologia']
check({x['finca'] for x in solo} == {'OTR'}, 'empresas: el administrador puede filtrar por empresa')
r = api({'action': 'sync', 'token': A, 'ops': [{'qid': 1, 'op': 'alta', 'tabla': 'Fenologia', 'id': 'ana-x', 'data': {'finca': 'Santa Ana', 'lote': 'L01', 'fase': 'Envero', 'fecha_inicio': '2026-12-01'}}]})
check(r['resultados'][0]['ok'] is False, 'empresas: no puede cargar en una finca de otra empresa')
check({l['finca'] for l in api({'action': 'lotes_vigentes', 'token': A})['lotes']} == {'OTR'}, 'empresas: lotes activos solo de su empresa')
check({c['finca'] for c in api({'action': 'catalogo', 'token': A})['catalogo']} == {'OTR'}, 'empresas: para cargar solo aparecen sus fincas')

# ---------- cosecha en curso (inicio por finca + cultivo) ----------
api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'OTR', 'lote': 'L2', 'variedad': 'Arbequina', 'cultivo': 'olivo'}})
lt = {(l['finca'], l['lote']): l for l in api({'action': 'lotes_listar', 'token': T})['lotes']}
check(lt[('OTR', 'L2')]['cultivo'] == 'olivo' and lt[('OTR', 'L1')]['cultivo'] == 'Vid', 'cosecha: cultivo como lo escribe el administrador (vacío = Vid)')
api({'action': 'lote_guardar', 'token': T, 'dispositivo': 'v2.3 Mozilla', 'lote': {'finca': 'OTR', 'lote': 'L2', 'variedad': 'Arbequina'}}, version=False)
lt = {(l['finca'], l['lote']): l for l in api({'action': 'lotes_listar', 'token': T})['lotes']}
check(lt[('OTR', 'L2')]['cultivo'] == 'olivo', 'cosecha: la app anterior (sin el campo) no borra el cultivo')
r = api({'action': 'cosecha_guardar', 'token': T, 'cosecha': {'finca': 'OTR', 'cultivo': 'Olivo', 'inicio': '31/02'}})
check(r.get('ok') is False, 'cosecha: rechaza un inicio inválido')
r = api({'action': 'cosecha_guardar', 'token': T, 'cosecha': {'finca': 'OTR', 'cultivo': 'Olivo', 'inicio': '1/3'}})
check(r.get('resultado') == 'alta', 'cosecha: alta del inicio de finca + cultivo')
cs = {(x['finca'], x['cultivo']): x for x in api({'action': 'fincas_listar', 'token': T})['cosechas']}
check(cs[('OTR', 'Olivo')]['inicio'] == '01/03' and cs[('OTR', 'Vid')]['inicio'] == '01/07' and ('OTR', 'olivo') not in cs, 'cosecha: listado con el inicio propio y el de defecto (sin duplicar por mayúsculas)')
api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [
    {'id': 'cos-vid', 'finca': 'OTR', 'lote': 'L1', 'fase': 'Cosecha', 'fecha_inicio': '2026-05-10'},
    {'id': 'cos-oli', 'finca': 'OTR', 'lote': 'L2', 'fase': 'Cosecha', 'fecha_inicio': '2026-05-10'}]})
ids = lambda filtros: {x['id'] for x in api({'action': 'consulta', 'token': T, 'filtros': filtros})['datos']['Fenologia']}
act = ids({'cosecha': 'actual'})
check('cos-oli' in act and 'cos-vid' not in act and 'otr-1' in act, 'cosecha: la cosecha en curso depende del inicio de la finca + cultivo')
check({'cos-vid', 'cos-oli'} <= ids({'desde': '2026-01-01'}), 'cosecha: la descarga por fecha trae temporadas anteriores')
r = api({'action': 'cosecha_guardar', 'token': T, 'cosecha': {'finca': 'OTR', 'cultivo': 'Olivo', 'inicio': '01/06'}})
check(r.get('resultado') == 'mod' and 'cos-oli' not in ids({'cosecha': 'actual'}), 'cosecha: al cambiar el inicio cambia lo que se descarga')
api({'action': 'sync', 'token': T, 'ops': [{'qid': n, 'op': 'baja', 'tabla': 'Fenologia', 'id': i, 'data': {'motivo': 'prueba'}} for n, i in enumerate(['cos-vid', 'cos-oli'])]})

# ---------- exportar a Excel: período con "hasta" ----------
per = ids({'desde': '2026-01-01', 'hasta': '2026-10-19'})
check('otr-1' in per and 'f-ch' not in per, 'exportar: el período respeta la fecha "hasta"')
check(len(ids({'desde': '2026-01-01', 'exportar': True})) >= 2, 'exportar: el administrador exporta todas las fincas')
Ux = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'})['token']
fx = {x['finca'] for x in api({'action': 'consulta', 'token': Ux, 'filtros': {'desde': '2026-01-01', 'exportar': True}})['datos']['Fenologia']}
check(not fx & {'Chaguaya', 'OTR'}, 'exportar: el usuario exporta solo sus fincas habilitadas (no las demás de su empresa)')

# ---------- polígonos de cuarteles (mapa) ----------
geo = lambda x: json.dumps({'type': 'Polygon', 'coordinates': cuadro(x, -21.6, 0.001)})
it = lambda f, l, x, e='Bodega Aranjuez': {'empresa': e, 'finca': f, 'lote': l, 'geometria': geo(x)}
r = api({'action': 'poligonos_guardar', 'token': Uj, 'items': [it('Santa Ana', 'L01', -64.70)]})
check(r.get('ok') is False, 'polígonos: un usuario no puede cargarlos (solo admin)')
r = api({'action': 'poligonos_guardar', 'token': T, 'items': [it('Santa Ana', 'L01', -64.70), it('Santa Ana', 'L02', -64.69, 'Otra Bodega')]})
check(r.get('ok') is False and 'EMPRESA' not in r['error'] and 'no coincide' in r['error'] and not api({'action': 'poligonos', 'token': T})['poligonos'],
      'polígonos: con un dato incoherente no se carga nada')
r = api({'action': 'poligonos_guardar', 'token': T, 'items': [it('Santa Ana', 'L01', -64.70), it('Santa Ana', 'L02', -64.69), it('Chaguaya', 'L01', -64.60)]})
check(r.get('guardados') == 3, 'polígonos: carga de cuarteles de varias fincas')
r = api({'action': 'poligonos_guardar', 'token': T, 'items': [it('Santa Ana', 'L01', -64.71)]})
pol = {(x['finca'], x['lote']): x for x in api({'action': 'poligonos', 'token': T})['poligonos']}
check(r.get('guardados') == 1 and len(pol) == 3 and '-64.71' in pol[('Santa Ana', 'L01')]['geometria'], 'polígonos: una carga parcial se suma a los existentes (merge por cuartel)')
check(not api({'action': 'poligonos', 'token': A})['poligonos'], 'polígonos: un usuario de otra empresa no los ve')
check(all('en_cosecha' in x for x in api({'action': 'consulta', 'token': T, 'filtros': {}})['datos']['Fenologia']), 'consulta: cada registro indica si es de la cosecha en curso')

# ---------- permisos en el servidor ----------
U = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'})['token']
r = api({'action': 'sync', 'token': U, 'ops': [{'qid': 1, 'op': 'alta', 'tabla': 'Equilibrio', 'id': 'x1', 'data': {
    'finca': 'Chaguaya', 'lote': 'L01', 'momento': 'Invierno', 'unidad': 'Claro', 'fecha_medicion': '2026-07-10', 'mts_totales': 6}}]})
check(r['resultados'][0]['ok'] is False, 'usuario NO puede cargar en finca ajena')
r = api({'action': 'lotes_listar', 'token': U})
check(r.get('ok') is False, 'usuario NO accede a funciones de admin')
r = api({'action': 'lote_inactivar', 'token': U, 'finca': 'Chaguaya', 'lote': 'L01', 'motivo': 'x'})
check(r.get('ok') is False, 'usuario NO puede inactivar lotes de finca ajena')
r = api({'action': 'lote_activar', 'token': U, 'finca': 'Santa Ana', 'lote': 'L01'})
check(r.get('ok') is False, 'usuario NO puede reactivar lotes')

# ---------- usuario de solo consulta (v2.21) ----------
r = api({'action': 'usuario_guardar', 'token': T, 'usuario': {'usuario': 'vera', 'nombre': 'Vera', 'rol': 'CONSULTA', 'empresa': 'Bodega Aranjuez', 'fincas': 'Santa Ana', 'pin': '5555'}})
check(r.get('ok') is True, 'consulta: alta de usuario de solo consulta (sin fincas)')
us = {u['usuario']: u for u in api({'action': 'usuarios_listar', 'token': T})['usuarios']}
check(us['vera']['rol'] == 'CONSULTA' and us['vera']['fincas'] == '', 'consulta: se guarda con rol CONSULTA y sin fincas')
lv = api({'action': 'login', 'usuario': 'vera', 'pin': '5555'})
V = lv['token']
check(lv['perfil']['rol'] == 'CONSULTA' and lv['catalogo'] == [], 'consulta: login sin lotes para cargar')
check({'Santa Ana', 'Chaguaya'} & fin(V) and 'OTR' not in fin(V), 'consulta: ve los datos de su empresa')
r = api({'action': 'sync', 'token': V, 'ops': [{'qid': 1, 'op': 'alta', 'tabla': 'Fenologia', 'id': 'vera-x', 'data': {'finca': 'Santa Ana', 'lote': 'L01', 'fase': 'Envero', 'fecha_inicio': '2026-12-01'}}]})
check(r.get('ok') is False and 'consulta' in r['error'], 'consulta: no puede cargar datos')
r = api({'action': 'consulta', 'token': V, 'filtros': {'exportar': True}})
check(r.get('ok') is False and 'exportar' in r['error'], 'consulta: no puede exportar')
r = api({'action': 'lote_inactivar', 'token': V, 'finca': 'Santa Ana', 'lote': 'L01', 'motivo': 'x'})
check(r.get('ok') is False, 'consulta: no puede inactivar lotes')
check(all(not l.get('puede') for l in api({'action': 'lotes_vigentes', 'token': V})['lotes']), 'consulta: lotes activos sin permiso de edición')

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
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)
    check('Cosecha en curso' in pg.inner_text('#espejoInfo') and pg.locator('#cLista .card').count() >= 1,
          'consulta: al entrar descarga sola la cosecha en curso')
    pg.click('#dDesc summary'); pg.fill('#dDesde', '2026-01-01')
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

    # filtros Variedad y Selección
    pg.select_option('#cTabla', 'Fenologia'); pg.wait_for_timeout(200)
    vals = lambda s: pg.eval_on_selector_all(s + ' option', 'o => o.map(x => x.value).filter(Boolean)')
    check(vals('#cCul') == ['Vid'], 'consulta: filtro Cultivo (solo los cultivos de los datos)')
    check('Tannat' in vals('#cVar'), 'consulta: filtro Variedad')
    pg.select_option('#cVar', 'Tannat'); pg.wait_for_timeout(200)
    check(vals('#cSel') == ['Masal Chaguaya'], 'consulta: filtro Selección (según la variedad elegida)')
    pg.select_option('#cSel', 'Masal Chaguaya'); pg.wait_for_timeout(200)
    check(pg.locator('#cLista .card').count() == 1 and 'Masal Chaguaya' in pg.inner_text('#cLista'), 'consulta: filtra por variedad y selección')
    pg.select_option('#cVar', ''); pg.wait_for_timeout(100); pg.select_option('#cSel', ''); pg.wait_for_timeout(100)
    check(pg.locator('#cLista .st:text-is("plantación anterior")').count() == 1, 'consulta: marca los registros de la plantación anterior')
    pg.select_option('#cLote', 'L02'); pg.wait_for_timeout(200)
    check(pg.locator('#cLista .card').count() == 1 and 'Merlot' in pg.inner_text('#cLista'), 'consulta: filtrando por lote no entra la plantación anterior')
    pg.select_option('#cLote', ''); pg.select_option('#cVar', 'Cabernet'); pg.wait_for_timeout(200)
    check(pg.locator('#cLista .card').count() == 1, 'consulta: la plantación anterior sí cuenta para su variedad')
    pg.select_option('#cVar', ''); pg.wait_for_timeout(100)
    check(pg.inner_text('nav button[data-tab=cola]') == 'Sincronización', 'pestaña Sincronización (antes Cola)')

    # lotes activos en Consulta: tabla, filtros e inactivar con la llave
    pg.click('nav button[data-tab=con]'); pg.click('#dVig summary'); pg.wait_for_timeout(1000)
    fila = lambda f, l: pg.locator(f'#vTabla input[data-lote="{f}|{l}"]')
    check(fila('Chaguaya', 'L02').count() == 1 and 'Merlot' in pg.inner_text('#vTabla') and 'Cabernet' not in pg.inner_text('#vTabla'),
          'lotes activos: tabla con la plantación vigente de cada cuartel')
    pg.select_option('#vFinca', 'Santa Ana'); pg.wait_for_timeout(200)
    check(fila('Chaguaya', 'L02').count() == 0 and fila('Santa Ana', 'L01').count() == 1, 'lotes activos: filtro por finca')
    pg.select_option('#vVar', 'Syrah'); pg.wait_for_timeout(200)
    check(pg.locator('#vTabla input[data-lote]').count() == 1, 'lotes activos: filtro por variedad')
    pg.select_option('#vFinca', ''); pg.wait_for_timeout(100); pg.select_option('#vVar', ''); pg.wait_for_timeout(100)
    check(fila('Chaguaya', 'L02').is_disabled() and fila('Santa Ana', 'L02').is_enabled(), 'lotes activos: solo puede inactivar en sus fincas')
    check(pg.locator('#vInacL').is_hidden(), 'lotes activos: el usuario no ve "Incluir inactivos"')
    fila('Santa Ana', 'L02').evaluate('c => c.click()'); pg.wait_for_timeout(1500)
    check(fila('Santa Ana', 'L02').count() == 0, 'lotes activos: apagar la llave inactiva el lote')
    check(pg.evaluate("cat.every(c => c.lote !== 'L02' || c.finca !== 'Santa Ana')"), 'lotes activos: inactivado no aparece para cargar')
    pg.click('#dVig summary')
    check(pg.evaluate('pref.accMax') == 2, 'GPS: error horizontal máximo por defecto 2 m')
    check(pg.locator('#cEmp').is_hidden(), 'empresas: el usuario no ve el filtro Empresa')
    pg.click('nav button[data-tab=equ]'); pg.click('#fEqu span:text-is("Posfloración")'); pg.wait_for_timeout(200)
    vis = pg.eval_on_selector_all('#vars [data-m]:not(.hide) input', 'els => els.map(e => e.name)')
    check(vis == ['mts_totales', 'brotes_totales', 'chupones', 'brotes_pitones', 'brotes_racimos', 'racimos_totales'],
          'Posfloración: el formulario muestra las mismas variables que Prefloración')
    pg.click('#fEqu span:text-is("Posraleo")'); pg.wait_for_timeout(200)
    vis = pg.eval_on_selector_all('#vars [data-m]:not(.hide) input', 'els => els.map(e => e.name)')
    check(vis == ['mts_totales', 'brotes_totales', 'brotes_racimos', 'racimos_totales'], 'Posraleo: metros, brotes, brotes con racimos y racimos')
    # Evaluación de raleo por la interfaz: muestra la tasa mientras se carga y va a Consulta con sus tarjetas
    pg.click('nav button[data-tab=ral]'); pg.select_option('#fRal [name=lote]', 'L01')
    for k, v in [('plantas_medidas', '8'), ('mts_totales', '10'), ('mts_cordon', '9.5'), ('brotes_totales', '120'), ('brotes_racimos', '100'), ('racimos_preraleo', '160'), ('racimos_posraleo', '120')]:
        pg.fill(f'#fRal [name={k}]', v)
    check('25 %' in pg.inner_text('#ralTasa') and 'Racimos quitados: 40' in pg.inner_text('#ralTasa'), 'Raleo: la ventana muestra la tasa de raleo (160 → 120 = 25 %)')
    pg.click('#fRal button[type=submit]'); pg.wait_for_timeout(1500)
    check(pg.input_value('#fRal [name=racimos_preraleo]') == '' and pg.input_value('#fRal [name=lote]') == 'L01', 'Raleo: guarda y deja finca/lote para el siguiente')
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(800); pg.select_option('#cTabla', 'Raleo'); pg.wait_for_timeout(300)
    res = pg.inner_text('#cResumen')
    check('Tasa de raleo %' in res and 'Racimos/planta posraleo' in res and pg.is_hidden('#cSub'), 'Consulta: tarjetas de Evaluación de raleo (sin filtro Momento)')
    check(pg.locator('#cLista .card', has_text='Evaluación de raleo').count() >= 1, 'Consulta: lista los registros de raleo')
    check('Tasa de raleo %' in pg.inner_text('#cInd'), 'Consulta: el filtro Indicador ofrece los de raleo')
    pg.select_option('#cTabla', 'Equilibrio'); pg.wait_for_timeout(200)
    check('Posraleo' in pg.inner_text('#cSub') and 'Tasa de raleo %' not in pg.inner_text('#cInd'), 'Consulta: Equilibrio vuelve a sus indicadores y suma el momento Posraleo')
    pg.click('nav button[data-tab=equ]'); pg.click('#fEqu span:text-is("Invierno")'); pg.wait_for_timeout(100)
    check('fuera de rango' in pg.evaluate("rangoMts('Claro', '120')") and pg.evaluate("rangoMts('Claro', '5.5')") == ''
          and 'fuera de rango' in pg.evaluate("rangoMts('Planta', '12')") and pg.evaluate("rangoMts('Planta', '1,2')") == '',
          'Equilibrio: avisa mts totales fuera de rango (Claro 2–12 m, Planta 0,5–3 m)')
    cj = pg.evaluate("caja([1, 2, 2, 3, 3, 4, 20])")
    check(cj['med'] == 3 and cj['q1'] == 2 and cj['q3'] == 3.5 and cj['out'] == [20] and cj['bSup'] == 4,
          'Consulta: diagrama de cajas (cuartiles, bigotes 1,5·RIC y atípicos)')
    rv = pg.evaluate('''(() => {
      const base = (id, mts, bt) => derivar('Equilibrio', { id, estado: 'ACTIVO', momento: 'Prefloración', unidad: 'Claro', lote: '001', fecha_medicion: '2026-11-20',
        mts_totales: mts, brotes_totales: bt, chupones: 8, brotes_pitones: 50, brotes_racimos: 55, racimos_totales: 100 });
      const rows = [base('a', 5, 70), base('b', 5.5, 72), base('c', 6, 68), base('d', 5.2, 75), base('e', 5.8, 71), base('x', 120, 70), base('f', 5.4, '')];
      const r = revisarEquilibrio(rows), i = r.info, bm = r.kpis.find(k => k.k === 'brotes_m');
      return { faltaF: i.get('f').faltan, atipX: [...i.get('x').atip.keys()], kpisX: i.get('x').kpis, sinBm: bm.sin, causa: bm.outs.map(o => [o.r.id, o.causa]) };
    })()''')
    check(rv['faltaF'] == ['brotes_totales'] and rv['sinBm'] == 1, 'Consulta: marca la variable que falta y cuántos registros quedan afuera del índice')
    check(rv['atipX'] == ['mts_totales'] and 'Brotes/m' in rv['kpisX'] and ['x', ['mts_totales']] in rv['causa'],
          'Consulta: identifica el registro atípico y la variable que lo causa')
    ah = pg.evaluate('''(() => {
      const bak = espejo.Equilibrio, reg = (id, lote, mts, bt) => derivar('Equilibrio', { id, estado: 'ACTIVO', finca: 'Santa Ana', lote, momento: 'Prefloración',
        unidad: 'Claro', mts_totales: mts, brotes_totales: bt, chupones: 8, brotes_pitones: 50, brotes_racimos: 55, racimos_totales: 100 });
      espejo.Equilibrio = [reg('h1', 'L01', 5, 70), reg('h2', 'L01', 5.5, 72), reg('h3', 'L01', 6, 68), reg('h4', 'L01', 5.2, 75), reg('h5', 'L01', 5.8, 71),
        reg('o1', 'L02', 120, 70), reg('o2', 'L02', 121, 70), reg('o3', 'L02', 119, 70), reg('o4', 'L02', 122, 70), reg('o5', 'L02', 118, 70)];
      const d = { finca: 'Santa Ana', momento: 'Prefloración', unidad: 'Claro', mts_totales: '120', brotes_totales: '70', chupones: '8', brotes_pitones: '50', brotes_racimos: '55', racimos_totales: '100' };
      const r = { mismo: atipicosHistoricos(Object.assign({ lote: 'L01' }, d)).map(a => a.msg), otro: atipicosHistoricos(Object.assign({ lote: 'L02' }, d)).map(a => a.msg),
        sinHist: atipicosHistoricos(Object.assign({ lote: 'L03' }, d)).length };
      espejo.Equilibrio = bak; return r;
    })()''')
    check(any('Brotes/m' in m and 'cuartel L01' in m for m in ah['mismo']) and ah['otro'] == [] and ah['sinHist'] == 0,
          'carga: atípico comparado solo con el historial del mismo cuartel')
    pg.click('nav button[data-tab=fen]')
    check('Clon 595' in pg.inner_text('#fFen [name=lote]'), 'formulario: la lista de lotes muestra la selección')

    # exportar a Excel (usuario: solo sus fincas habilitadas)
    api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [{'id': 'sa-exp', 'finca': 'Santa Ana', 'lote': 'L02', 'fase': 'Brotación', 'fecha_inicio': '2026-09-15'}]})
    import io, datetime, openpyxl
    pg.click('nav button[data-tab=con]'); pg.click('#dExp summary'); pg.fill('#xDesde', '2026-01-01'); pg.wait_for_timeout(200)
    with pg.expect_download() as dl:
        pg.click('#bExcel')
    xl = openpyxl.load_workbook(io.BytesIO(Path(dl.value.path()).read_bytes()))
    check(xl.sheetnames == ['Fenologia', 'Equilibrio', 'Raleo', 'Madurez', 'Info'] and dl.value.suggested_filename.endswith('.xlsx'), 'exportar: archivo .xlsx con Fenología, Equilibrio, Raleo, Madurez e Info')
    wf = xl['Fenologia']; hdr = [c.value for c in wf[1]]
    from_der = {'duracion_dias', 'fertilidad_rac_brote', 'fertilidad_neta', 'brotes_m', 'kg_m', 'raleo_pct', 'peso_racimo_g', 'estado', 'en_cosecha', 'cultivo'}
    check(all(not from_der & {c.value for c in xl[h][1]} for h in xl.sheetnames) and {'mts_totales', 'racimos_totales'} <= {c.value for c in xl['Equilibrio'][1]}, 'exportar: datos crudos, sin índices ni calculados')
    fincas_xl = {r[hdr.index('finca')] for r in wf.iter_rows(min_row=2, values_only=True)}
    check(fincas_xl == {'Santa Ana'} and vals('#xFinca') == ['Santa Ana'], 'exportar: archivo y lista de fincas solo con sus fincas habilitadas')
    fi = [r[hdr.index('fecha_inicio')] for r in wf.iter_rows(min_row=2, values_only=True)]
    check(fi and all(isinstance(v, datetime.datetime) for v in fi), 'exportar: las fechas quedan como fechas de Excel')
    check('juan' in str([c.value for c in xl['Info']['B']]), 'exportar: hoja Info con usuario y período')
    pg.click('nav button[data-tab=cola]')
    with pg.expect_download() as dl:
        pg.click('#bCsv')
    check(dl.value.suggested_filename.endswith('.csv'), 'Sincronización: Exportar pendientes a CSV sigue funcionando')

    # mapa de cuarteles en Consulta. Santa Ana: L01 Malbec (con Brotación), L02 inactivo (no se dibuja), L03 Syrah sin datos
    api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Santa Ana', 'lote': 'L03', 'variedad': 'Syrah'}})
    api({'action': 'poligonos_guardar', 'token': T, 'items': [it('Santa Ana', 'L03', -64.68)]})
    api({'action': 'importar', 'token': T, 'tabla': 'Fenologia', 'filas': [{'id': 'map-1', 'finca': 'Santa Ana', 'lote': 'L01', 'fase': 'Brotación', 'fecha_inicio': '2026-09-20'}]})
    est = lambda: pg.eval_on_selector_all('#mapa path', 'ps => Object.fromEntries(ps.map(p => [p.dataset.lote, p.dataset.est]))')
    pg.click('nav button[data-tab=con]'); pg.evaluate("cargarVigentes(); cargarPoligonos(true); $('#dDesc').open = true"); pg.click('#bCosecha'); pg.wait_for_timeout(1200)
    pg.select_option('#cTabla', 'Fenologia'); pg.select_option('#cFinca', ''); pg.wait_for_timeout(300)
    check(pg.is_hidden('#cMapa'), 'mapa: no se muestra sin elegir finca')
    pg.select_option('#cFinca', 'Santa Ana'); pg.wait_for_timeout(500)
    e = est(); check(e == {'L01': 'dato', 'L03': 'vacio'}, 'mapa: con datos lleno, sin datos solo borde, inactivo no se dibuja')
    pg.select_option('#cVar', 'Malbec'); pg.wait_for_timeout(500)
    e = est(); check(e.get('L01') == 'dato' and e.get('L03') == 'fuera' and 'Avance 100%' in pg.inner_text('#mapaLey'), 'mapa: fuera de la selección en gris punteado, avance 100%')
    vb = pg.get_attribute('#mapa', 'viewBox').split()
    pg.select_option('#cSub', 'Floración'); pg.wait_for_timeout(500)
    check(est().get('L01') == 'vacio' and 'Avance 0%' in pg.inner_text('#mapaLey'), 'mapa: los filtros de fase cambian lo que cuenta como dato')
    pg.select_option('#cVar', ''); pg.select_option('#cSub', ''); pg.wait_for_timeout(600)
    check(pg.get_attribute('#mapa', 'viewBox').split() != vb, 'mapa: el zoom se ajusta a la selección')
    pg.select_option('#cFinca', '')
    pg.fill('#dDesde', '2026-01-01'); pg.click('#bDescargar'); pg.wait_for_timeout(1000)   # deja la descarga como estaba


    # rutas tipo Cloudflare y recursos
    pg.goto(BASE + '/index.html'); check(pg.url.rstrip('/') == BASE, '/index.html redirige a /')
    pg.goto(BASE + '/una/subruta'); check(pg.title() == 'Relevamiento Viñedo', 'subruta carga la app')
    for res in ['/sw.js', '/manifest.webmanifest', '/logo.png', '/icon-192.png', '/icon-512.png']:
        r = pg.request.get(BASE + res); check(r.status == 200, f'recurso {res} responde 200')

    # ---------- actualización automática ----------
    pg.goto(BASE + '/')
    pg.wait_for_function('navigator.serviceWorker.controller !== null')
    check(pg.is_hidden('#modoPrueba'), 'app real: sin franja MODO PRUEBA')
    pg.click('nav button[data-tab=fen]'); f = '#fFen '
    pg.select_option(f + '[name=lote]', 'L01'); pg.fill(f + '[name=hilera]', '7')
    pg.select_option(f + '[name=fase]', 'Envero')
    pg.fill(f + '[name=observaciones]', 'a medio completar')       # formulario a medio completar
    pg.evaluate('window.__marca = 1')
    sim('/__version?v=9.1')                                         # se publica la 9.1
    pg.evaluate("dispatchEvent(new Event('online'))")               # vuelve la señal -> busca versión nueva
    pg.wait_for_function('actualizacionPendiente === true', timeout=10000)
    pg.wait_for_timeout(6000)                                       # más que el reintento de 5 s
    check(pg.evaluate('window.__marca') == 1, 'actualización: con formulario a medio completar NO recarga')
    check(pg.input_value(f + '[name=observaciones]') == 'a medio completar', 'actualización: el formulario sigue intacto')
    with pg.expect_navigation(timeout=20000):
        pg.click(f + 'button[type=submit]')                         # al guardar: sincroniza y recarga
    pg.wait_for_load_state()
    pg.wait_for_function("document.querySelector('#toast').textContent.includes('App actualizada a la versión 9.1')", timeout=5000)
    check(True, 'actualización: aviso "App actualizada a la versión 9.1"')
    check(pg.evaluate('window.__marca') is None and pg.evaluate('VERSION') == '9.1', 'actualización: recargó con la versión nueva')
    check(pg.is_hidden('#login'), 'actualización: conserva la sesión')
    check(pg.input_value(f + '[name=lote]') == 'L01' and pg.input_value(f + '[name=hilera]') == '7'
          and pg.input_value(f + '[name=fase]') == 'Envero', 'actualización: conserva finca/lote/hilera/fase')
    pg.wait_for_timeout(800)
    check('0 pendientes' in pg.inner_text('#pend') and contiene(dump()['Fenologia'], 'a medio completar'),
          'actualización: el registro se envió antes de recargar')
    check(pg.evaluate('espejo.Equilibrio.length + espejo.Fenologia.length') >= 1, 'actualización: conserva los datos descargados')

    # ---------- versión mínima en el servidor ----------
    c.set_offline(True); pg.evaluate("dispatchEvent(new Event('offline'))")
    pg.fill(f + '[name=observaciones]', 'cargado con version vieja'); pg.click(f + 'button[type=submit]'); pg.wait_for_timeout(600)
    check('1 pendiente' in pg.inner_text('#pend'), 'versión mínima: registro sin señal queda pendiente')
    sim('/__min?v=9.2')                                             # el servidor ahora exige 9.2 (la app tiene 9.1)
    c.set_offline(False); pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(2500)
    check('1 pendiente' in pg.inner_text('#pend') and pg.evaluate("cola.every(o => o.estado === 'pendiente')"),
          'versión mínima: rechazo sin perder nada (sigue pendiente en la Cola, no "rechazada")')
    aud = [a for a in api({'action': 'auditoria', 'token': T, 'version': '9.2'}, version=False)['auditoria'] if a['accion'] == 'RECHAZO_VERSION']
    check(aud and aud[0]['usuario'] == 'juan' and '9.1' in aud[0]['detalle'], 'versión mínima: rechazo registrado en Auditoría')
    sim('/__version?v=9.2')                                         # se publica la 9.2
    pg.evaluate('window.__marca = 2')
    pg.click('nav button[data-tab=cola]')
    with pg.expect_navigation(timeout=20000):
        pg.click('#bSync')                                          # rechazo -> se actualiza sola
    pg.wait_for_load_state()
    pg.wait_for_function("document.querySelector('#toast').textContent.includes('App actualizada a la versión 9.2')", timeout=5000)
    check(pg.evaluate('window.__marca') is None and pg.evaluate('VERSION') == '9.2', 'versión mínima: la app se actualizó sola a 9.2')
    pg.wait_for_function("document.querySelector('#pend').textContent.startsWith('0 pendientes')", timeout=8000)
    check(contiene(dump()['Fenologia'], 'cargado con version vieja'), 'versión mínima: después de actualizar reenvió el registro')
    check(pg.locator('#cola.tab.on').count() == 1, 'actualización: vuelve a la misma pestaña (Cola)')
    check(not errores, 'sin errores de JavaScript')

    # ---------- MODO PRUEBA (preview) ----------
    Tp = api_p({'action': 'login', 'usuario': 'admin', 'pin': ADMIN_PIN})['token']
    api_p({'action': 'importar', 'token': Tp, 'tabla': 'Lotes', 'filas': [{'finca': 'LAN', 'lote': '025', 'variedad': 'Tannat'}, {'finca': 'LAN', 'lote': '026', 'variedad': 'Tannat'}]})
    pp = c.new_page()
    pp.on('pageerror', lambda e: errores.append(str(e)))
    pedidos = []
    pp.on('request', lambda r: pedidos.append(r.url) if r.method == 'POST' else None)
    pp.goto('http://127.0.0.1:8790/')
    check(pp.is_visible('#modoPrueba') and 'MODO PRUEBA' in pp.inner_text('#modoPrueba'), 'preview: franja MODO PRUEBA en el ingreso')
    pp.fill('#fLogin [name=usuario]', 'admin'); pp.fill('#fLogin [name=pin]', ADMIN_PIN); pp.click('#fLogin button')
    pp.wait_for_timeout(1200)
    check(pp.is_hidden('#login'), 'preview: ingreso contra el servidor de prueba')
    check(pedidos and all(u.endswith('/exec-pruebas') for u in pedidos), 'preview: usa API_URL_PRUEBAS (nunca el servidor real)')
    check(contiene(dump(pruebas=True)['Auditoria'], 'LOGIN') and pp.title().startswith('PRUEBA'), 'preview: el ingreso quedó en la planilla de prueba')
    for tab in ['fen', 'equ', 'con', 'cola', 'adm', 'cta']:
        pp.click(f'nav button[data-tab={tab}]')
        hb, bb = pp.locator('header').bounding_box(), pp.locator('#modoPrueba').bounding_box()
        check(pp.is_visible('#modoPrueba') and bb['y'] == 0 and hb['y'] >= bb['height'] - 1, f'preview: franja visible y sin tapar el encabezado ({tab})')
    check('servidor de PRUEBA' in pp.inner_text('#verTxt'), 'preview: Cuenta indica servidor de PRUEBA')
    pp.click('nav button[data-tab=adm]'); pp.click('#dLotes summary'); pp.wait_for_timeout(1000)
    check('seleccion' in pp.inner_text('#tLotes tr:first-child') and pp.locator('#fLote [name=seleccion]').count() == 1, 'Admin › Lotes: campo Selección')
    pp.click('#dFin summary'); pp.wait_for_timeout(1000)
    check('empresa' in pp.inner_text('#tFin tr:first-child') and pp.locator('#fUsr [name=empresa]').count() == 1, 'Admin › Fincas y empresas, y empresa del usuario')
    check(pp.locator('#cEmp').count() == 1, 'empresas: el administrador tiene el filtro Empresa')
    pp.click('#dImp summary')
    with pp.expect_download() as dl:
        pp.click('#bPlantilla')
    check('cultivo' in Path(dl.value.path()).read_text(encoding='utf-8-sig'), 'Admin › Importar: plantilla CSV (con cultivo)')
    # Admin › Polígonos: plantilla, rechazo sin campos, carga UTM con polígonos unidos
    pp.click('#dPol summary')
    with pp.expect_download() as dl:
        pp.click('#bPolPlant')
    pl = json.loads(Path(dl.value.path()).read_text(encoding='utf-8'))
    check({tuple(sorted(f['properties'])) for f in pl['features']} == {('EMPRESA', 'FINCA', 'LOTE')} and all(f['geometry'] is None for f in pl['features'])
          and {f['properties']['LOTE'] for f in pl['features']} == {'025', '026'}, 'polígonos: plantilla GeoJSON con EMPRESA, FINCA y LOTE de cada cuartel')
    utm = {'type': 'name', 'properties': {'name': 'urn:ogc:def:crs:EPSG::32720'}}
    fe = lambda pr, g: {'type': 'Feature', 'properties': pr, 'geometry': g}
    mp = lambda x: {'type': 'MultiPolygon', 'coordinates': [cuadro(x, 7590000, 100)]}
    def subir(nombre, fc):
        Path('/tmp/' + nombre).write_text(json.dumps(fc)); pp.set_input_files('#pFile', '/tmp/' + nombre); pp.wait_for_timeout(500)
    subir('sin_empresa.geojson', {'type': 'FeatureCollection', 'crs': utm, 'features': [fe({'FINCA': 'LAN', 'LOTE': '025'}, mp(320000))]})
    check('Faltan los campos EMPRESA' in pp.inner_text('#pPrev') and pp.is_disabled('#bPolCargar'), 'polígonos: sin el campo EMPRESA se rechaza')
    subir('incoherente.geojson', {'type': 'FeatureCollection', 'crs': utm, 'features': [fe({'EMPRESA': 'Bodega Aranjuez', 'FINCA': 'LAN', 'LOTE': '999'}, mp(320000))]})
    check('inexistente' in pp.inner_text('#pPrev') and pp.is_disabled('#bPolCargar'), 'polígonos: cuartel inexistente se rechaza')
    E = 'Bodega Aranjuez'
    subir('ok.geojson', {'type': 'FeatureCollection', 'crs': utm, 'features': [
        fe({'EMPRESA': E, 'FINCA': 'LAN', 'LOTE': '025', 'Variedad': 'Tannat'}, mp(320000)), fe({'EMPRESA': E, 'FINCA': 'LAN', 'LOTE': '025', 'Variedad': 'Tannat'}, mp(320200)),
        fe({'EMPRESA': E, 'FINCA': 'LAN', 'LOTE': '026'}, None)]})
    check('1 cuarteles' in pp.inner_text('#pPrev') and '1 polígonos unidos' in pp.inner_text('#pPrev') and '1 filas sin geometría' in pp.inner_text('#pPrev'), 'polígonos: vista previa (une repetidos, ignora filas sin geometría)')
    pp.click('#bPolCargar'); pp.wait_for_timeout(1200)
    gp = api_p({'action': 'poligonos', 'token': Tp})['poligonos']
    g = json.loads(gp[0]['geometria']) if gp else {}
    c0 = g.get('coordinates', [[[[0, 0]]]])[0][0][0]
    check(len(gp) == 1 and g.get('type') == 'MultiPolygon' and len(g['coordinates']) == 2 and -66 < c0[0] < -63 and -23 < c0[1] < -20,
          'polígonos: UTM 32720 convertido a lat/long y los dos polígonos unidos en un cuartel')
    pp.fill('#fLote [name=finca]', 'zzz'); pp.wait_for_timeout(100)
    check(pp.locator('#dlCulL option').count() == 0, 'cultivo: sin lista fija (finca sin cultivos cargados = sin sugerencias)')
    pp.click('#dUsr summary'); pp.wait_for_timeout(1000)
    th = pp.inner_text('#tUsr tr:first-child')
    check('versión' in th and 'última sincronización' in th, 'Admin › Usuarios: columnas versión y última sincronización')
    check(pp.inner_text('#tUsr tr[data-i] td:nth-child(3)') == '9.2', 'Admin › Usuarios: muestra la versión usada')
    with pp.expect_download() as dl:
        pp.click('#bUsrXls')
    hu = openpyxl.load_workbook(io.BytesIO(Path(dl.value.path()).read_bytes()))['Usuarios']
    fu = [[c.value for c in f] for f in hu.iter_rows()]
    lu = api_p({'action': 'usuarios_listar', 'token': Tp})['usuarios']
    check(fu[0] == ['usuario', 'nombre', 'empresa', 'rol', 'fincas', 'activo', 'bloqueado', 'version_app', 'ultima_sync', 'ultimo_acceso'] and
          [f[0] for f in fu[1:]] == [u['usuario'] for u in lu], 'usuarios en Excel: columnas (sin PIN) y todos los usuarios')
    fa = next(f for f in fu[1:] if f[0] == 'admin')
    check(fa[5] == 'SI' and fa[6] == 'NO' and fa[7] == '9.2' and hasattr(fa[9], 'year'), 'usuarios en Excel: activo, versión como texto y último acceso como fecha')
    check(not errores, 'sin errores de JavaScript (preview)')
    b.close()

# ---------- auditoría ----------
sim('/__min?v=2.3')          # vuelve a la versión mínima normal
aud = api({'action': 'auditoria', 'token': T})['auditoria']
acciones = {a['accion'] for a in aud}
ina = [a for a in aud if a['accion'] == 'LOTE_INACTIVAR']
check(ina and ina[0]['usuario'] == 'juan' and 'duplicado' in ina[0]['detalle'], 'auditoría registra LOTE_INACTIVAR con usuario y motivo')
r = api({'action': 'lote_activar', 'token': T, 'finca': 'Santa Ana', 'lote': 'L02'})
check(r.get('resultado') == 'reactivado' and any(c['finca'] == 'Santa Ana' and c['lote'] == 'L02' for c in api({'action': 'catalogo', 'token': U})['catalogo']),
      'admin reactiva el lote y vuelve a aparecer para cargar')
check(any(a['accion'] == 'LOTE_REACTIVAR' for a in api({'action': 'auditoria', 'token': T})['auditoria']), 'auditoría registra LOTE_REACTIVAR')
for a in ['ALTA', 'MODIFICACION', 'BAJA', 'RECHAZO_ALTA', 'DENEGADO', 'LOGIN', 'RECHAZO_VERSION']:
    check(a in acciones, f'auditoría registra {a}')

# ---------- versión por usuario y compatibilidad hacia atrás ----------
us = {u['usuario']: u for u in api({'action': 'usuarios_listar', 'token': T})['usuarios']}
check(us['juan']['version_app'] == '9.2' and us['juan']['ultima_sync'] != '', 'servidor: guarda versión y última sincronización de cada usuario')
r = api({'action': 'login', 'usuario': 'juan', 'pin': '1234', 'dispositivo': 'v2.3 Mozilla/5.0'}, version=False)
check(r.get('ok') is True, 'compatibilidad: la app 2.3 (sin campo version) sigue funcionando')
r = api({'action': 'login', 'usuario': 'juan', 'pin': '1234', 'version': '2.2'}, version=False)
check(r.get('ok') is False and r.get('actualizar') and 'Actualizá la app' in r['error'], 'versión mínima: app 2.2 recibe "Actualizá la app"')
sim('/__min?v=')
r = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'}, version=False)
check(r.get('ok') is True, 'VERSION_MIN vacío: acepta cualquier versión')
# ---------- interfaz del usuario de consulta y precisión de las tarjetas (v2.21) ----------
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 844})
    pg = c.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.goto(BASE + '/'); pg.wait_for_timeout(600)
    # CV / error / n necesario contra valores calculados aparte (t de Student 95%)
    pr = pg.evaluate("precision([10, 12, 9, 11, 13, 8, 10, 12, 11, 9])")
    check(abs(pr['cv'] - 15.06) < 0.01 and abs(pr['err'] - 10.77) < 0.01 and pr['req'] == 12, f"precisión: CV 15,1%, error ±10,8%, n para ±10% = 12 ({pr})")
    pr = pg.evaluate("precision(Array.from({length: 40}, (_, i) => 1 + (i % 5) * 0.1))")
    check(pr['n'] >= pr['req'], 'precisión: con datos homogéneos alcanza el n necesario')
    pg.fill('#fLogin [name=usuario]', 'vera'); pg.fill('#fLogin [name=pin]', '5555'); pg.click('#fLogin button')
    pg.wait_for_timeout(1500)
    check(pg.is_visible('#con') and all(pg.is_hidden(f'nav button[data-tab="{t}"]') for t in ['fen', 'equ', 'cola', 'adm']),
          'consulta: solo ve las pestañas Consulta y Cuenta')
    check(pg.is_hidden('#dExp') and pg.is_hidden('#cLista'), 'consulta: sin Exportar a Excel ni lista de registros')
    pg.select_option('#cTabla', 'Equilibrio'); pg.wait_for_timeout(300)
    check(pg.is_visible('#cInd') and pg.locator('#cInd option').count() == 11, 'filtro Indicador en Equilibrio')
    pg.select_option('#cInd', 'fertilidad_neta'); pg.wait_for_timeout(300)
    check(pg.locator('#cResumen .kpi > div').count() <= 1, 'indicador elegido: una sola tarjeta')
    check(not errores, f'consulta: sin errores de JavaScript {errores}')
    b.close()

# ---------- botón Instalar la app (v2.25) ----------
AND_UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36'
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=AND_UA)
    pg = c.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin')
    check(pg.is_visible('#fLogin .bInst'), 'instalar: botón en el ingreso (navegador)')
    pg.click('#fLogin .bInst')
    check(pg.is_visible('#instAyuda') and 'tres puntitos' in pg.text_content('#instPasos'), 'instalar: sin aviso del navegador muestra los pasos (Android)')
    pg.click('#instOk')
    pg.evaluate("""() => { const e = new Event('beforeinstallprompt'); e.prompt = () => { window._pr = 1; };
                   e.userChoice = Promise.resolve({ outcome: 'accepted' }); dispatchEvent(e); }""")
    pg.click('#fLogin .bInst'); pg.wait_for_timeout(200)
    check(pg.evaluate('window._pr') == 1 and pg.is_hidden('#instAyuda'), 'instalar: con aviso del navegador instala en un toque')
    pg.evaluate("dispatchEvent(new Event('appinstalled'))"); pg.wait_for_timeout(100)
    check(pg.is_hidden('#fLogin .bInst') and pg.is_hidden('#instBar'), 'instalar: instalada, se ocultan botón y franja')
    c2 = b.new_context(viewport={'width': 390, 'height': 844})
    c2.add_init_script("Object.defineProperty(navigator, 'standalone', { get: () => true })")
    pg2 = c2.new_page(); pg2.goto(BASE + '/'); pg2.wait_for_selector('#fLogin')
    check(pg2.is_hidden('#fLogin .bInst') and pg2.is_hidden('#instCta'), 'instalar: abierta desde el ícono no muestra nada')
    check(not errores, f'instalar: sin errores de JavaScript {errores}')
    b.close()

# ---------- Ubicación: finca y cuartel según el GPS (v2.27) ----------
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(geolocation={'latitude': -21.5995, 'longitude': -64.7095, 'accuracy': 3},
                      permissions=['geolocation'], viewport={'width': 390, 'height': 844})
    pg = c.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin')
    pg.fill('#fLogin [name=usuario]', 'juan'); pg.fill('#fLogin [name=pin]', '1234'); pg.click('#fLogin button')
    pg.wait_for_timeout(1200)
    pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(1500)
    check('Santa Ana' in pg.text_content('#uFin') and 'L01' in pg.text_content('#uLot'), 'ubicación: dentro de un cuartel muestra finca y cuartel')
    check(pg.locator('#uMapa path').count() >= 2 and pg.locator('#uYo').count() == 1, 'ubicación: mapa de la finca con el punto del GPS')
    check(pg.is_visible('#uIr'), 'ubicación: botones para cargar en ese cuartel')
    pg.click('#uIr [data-ir=fen]'); pg.wait_for_timeout(300)
    check(pg.is_visible('#fen') and pg.input_value('#fFen [name=finca]') == 'Santa Ana' and pg.input_value('#fFen [name=lote]') == 'L01',
          'ubicación: "Cargar Fenología acá" completa finca y cuartel')
    c.set_geolocation({'latitude': -21.5995, 'longitude': -64.7075, 'accuracy': 3})
    pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(1500)
    check(pg.get_attribute('#uCard', 'class') == 'fuera' and 'L01' in pg.text_content('#uDet') and 'oeste' in pg.text_content('#uLot'),
          'ubicación: fuera de los cuarteles indica el más cercano, distancia y rumbo')
    check(pg.is_hidden('#uIr'), 'ubicación: fuera de un cuartel no ofrece cargar')
    c.set_geolocation({'latitude': -21.5995, 'longitude': -64.7091, 'accuracy': 15})
    pg.wait_for_timeout(1500)
    check('L01' in pg.text_content('#uLot') and 'borde' in pg.text_content('#uAviso'), 'ubicación: avisa si el borde está más cerca que el error del GPS')
    pg.screenshot(path='/tmp/claude-0/s/206542302508/scratchpad/ubi.png')
    w0 = float(pg.get_attribute('#uMapa', 'viewBox').split()[2])
    pg.click('#uMas'); pg.wait_for_timeout(200); w1 = float(pg.get_attribute('#uMapa', 'viewBox').split()[2])
    pg.click('#uMenos'); pg.click('#uMenos'); pg.wait_for_timeout(200); w2 = float(pg.get_attribute('#uMapa', 'viewBox').split()[2])
    check(w1 < w0 < w2, f'ubicación: botones + y − acercan y alejan el mapa {w0} {w1} {w2}')
    bx = pg.locator('#uMapa').bounding_box(); v0 = pg.get_attribute('#uMapa', 'viewBox')
    pg.mouse.move(bx['x'] + 100, bx['y'] + 100); pg.mouse.down(); pg.mouse.move(bx['x'] + 160, bx['y'] + 140, steps=5); pg.mouse.up(); pg.wait_for_timeout(200)
    check(pg.get_attribute('#uMapa', 'viewBox') != v0 and pg.is_hidden('#uFicha'), 'ubicación: arrastrar mueve el mapa sin abrir la ficha')
    pg.click('#uZoom'); pg.wait_for_timeout(300)
    pg.locator('#uMapa path[data-lote="L02"]').dispatch_event('click'); pg.wait_for_timeout(300)
    check(pg.is_visible('#uFicha') and 'L02' in pg.text_content('#uFicha') and 'Variedad' in pg.text_content('#uFicha'), 'ubicación: tocar un cuartel muestra su ficha varietal')
    check('Portainjerto' in pg.text_content('#uFicha') and 'Marco' in pg.text_content('#uFicha') and pg.locator('#uFichaAv').count() == 0,
          'ubicación: la ficha muestra portainjerto y marco (aunque falten en Lotes)')
    pg.evaluate("vigentes = vigentes.map(({portainjerto, dist_hileras_m, dist_plantas_m, ...r}) => r); renderUbi()"); pg.wait_for_timeout(200)
    check(pg.is_visible('#uFichaAv'), 'ubicación: con un servidor o una lista vieja avisa que no llegan portainjerto y marco')
    pg.click('#uFichaAct'); pg.wait_for_timeout(1500)
    check(pg.locator('#uFichaAv').count() == 0 and not pg.evaluate('uListaVieja()'), 'ubicación: "Actualizar datos" vuelve a pedir la lista al servidor')
    pg.click('#uFicha .x'); pg.wait_for_timeout(200)
    check(pg.is_hidden('#uFicha'), 'ubicación: la ficha se cierra')
    vs = pg.eval_on_selector_all('#uVar option', 'o => o.map(x => x.value).filter(Boolean)')
    v1 = pg.evaluate("uInfoLote('Santa Ana', 'L01').variedad")
    pg.select_option('#uVar', v1); pg.wait_for_timeout(300)
    est = pg.evaluate("""() => [...document.querySelectorAll('#uMapa path')].map(p => [p.dataset.lote, p.getAttribute('fill'), p.getAttribute('stroke-dasharray')])""")
    azul = {l for l, f, d in est if f == '#1f6fd1'}; punt = {l for l, f, d in est if d}
    check(len(vs) >= 1 and 'L01' in azul and not (azul & punt) and len(azul) + len(punt) == len(est) and pg.is_visible('#uVarLey'),
          f'ubicación: buscar variedad pinta en azul sus cuarteles y el resto punteado {est}')
    pg.locator(f'#uMapa path[data-lote="{next(iter(punt))}"]').click(); pg.wait_for_timeout(300)
    check(pg.is_visible('#uFicha'), 'ubicación: la ficha se abre también tocando un cuartel punteado (sin relleno)')
    pg.click('#uFicha .x'); pg.select_option('#uVar', ''); pg.wait_for_timeout(200)
    c.set_geolocation({'latitude': -21.5995, 'longitude': -64.5995, 'accuracy': 3})
    pg.wait_for_timeout(1500)
    check('Chaguaya' in pg.text_content('#uCard') and pg.is_hidden('#uIr') and pg.is_visible('#uFinD'), 'ubicación: muestra todas las fincas de la empresa y carga solo en las habilitadas (v2.42)')
    c.set_geolocation({'latitude': -21.5995, 'longitude': -64.59, 'accuracy': 3}); pg.wait_for_timeout(1200)
    pg.select_option('#uFinca', 'Santa Ana'); pg.wait_for_timeout(400)
    vb = [float(x) for x in pg.get_attribute('#uMapa', 'viewBox').split()]
    check(not (vb[0] <= 0 <= vb[0] + vb[2]) and pg.is_hidden('#uZoom') and 'km al' in pg.text_content('#uLot'),
          f'ubicación: lejos de la finca muestra la distancia y no achica la finca para incluir el punto {vb}')
    pg.select_option('#uFinca', '')
    c.set_geolocation({'latitude': -21.5995, 'longitude': -64.7091, 'accuracy': 15})
    c.set_offline(True); pg.evaluate("dispatchEvent(new Event('offline'))")
    pg.reload(); pg.wait_for_timeout(1500); pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(1500)
    check('L01' in pg.text_content('#uLot'), 'ubicación: funciona sin señal con lo guardado en el equipo')
    check(not errores, f'ubicación: sin errores de JavaScript {errores}')
    b.close()

# ---------- pronóstico de cosecha (v2.34) ----------
import datetime, openpyxl
SC = '/tmp/claude-0/s/206542302508/scratchpad/' if Path('/tmp/claude-0/s/206542302508/scratchpad').exists() else '/tmp/'
api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Santa Ana', 'lote': 'L02', 'variedad': 'Syrah', 'superficie_ha': '2', 'dist_hileras_m': '2.5', 'dist_plantas_m': '1'}})
U = api({'action': 'login', 'usuario': 'juan', 'pin': '1234'})['token']
r = api({'action': 'pronosticos_guardar', 'token': U, 'filas': [
    {'fila': 2, 'finca': 'Santa Ana', 'lote': 'L02', 'fecha_pronostico': '2026-12-01', 'kg_totales': '10000', 'calidad': 'B'},
    {'fila': 3, 'finca': 'Chaguaya', 'lote': 'L01', 'fecha_pronostico': '2026-12-01', 'kg_totales': '5000'},
    {'fila': 4, 'finca': 'Santa Ana', 'lote': 'L99', 'fecha_pronostico': '2026-12-01', 'kg_totales': '5000'},
    {'fila': 5, 'finca': 'Santa Ana', 'lote': 'L01', 'fecha_pronostico': '', 'kg_totales': '5000'}]})
check(r.get('ok') and r['guardados'] == 1 and len(r['rechazadas']) == 3, f'pronóstico: el usuario carga solo cuarteles de sus fincas, el resto se rechaza {r}')
check(any('Chaguaya' in x for x in r['rechazadas']), 'pronóstico: rechaza la finca no habilitada')
r = api({'action': 'pronosticos_guardar', 'token': U, 'filas': [{'fila': 2, 'finca': 'Chaguaya', 'lote': 'L01', 'fecha_pronostico': '2026-12-01', 'kg_totales': '1'}]})
check(r.get('ok') is False, 'pronóstico: si no queda nada válido, no carga nada')
r = api({'action': 'pronosticos_guardar', 'token': V, 'filas': [{'fila': 2, 'finca': 'Santa Ana', 'lote': 'L02', 'fecha_pronostico': '2026-12-01', 'kg_totales': '1'}]})
check(r.get('ok') is False, 'pronóstico: el usuario de consulta no puede cargar')
pv = api({'action': 'pronosticos', 'token': V})
check(pv.get('ok') and any(x['lote'] == 'L02' and x['finca'] == 'Santa Ana' for x in pv['pronosticos']), 'pronóstico: el usuario de consulta lo ve')
check(contiene(dump()['Auditoria'], 'PRONOSTICO_CARGA'), 'pronóstico: la carga queda en Auditoría')

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(geolocation={'latitude': -21.5995, 'longitude': -64.7095, 'accuracy': 3},
                      permissions=['geolocation'], viewport={'width': 390, 'height': 844}, accept_downloads=True)
    pg = c.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.goto(BASE + '/'); pg.wait_for_selector('#fLogin')
    pg.fill('#fLogin [name=usuario]', 'juan'); pg.fill('#fLogin [name=pin]', '1234'); pg.click('#fLogin button')
    pg.wait_for_timeout(1200)
    pg.click('nav button[data-tab=con]'); pg.wait_for_timeout(1200)
    pg.click('#dPro summary')
    with pg.expect_download() as d:
        pg.click('#bProPlant')
    xp = SC + 'plantilla_pro.xlsx'; d.value.save_as(xp)
    wb = openpyxl.load_workbook(xp); ws = wb['Pronostico']
    H = [x.value for x in ws[1]]
    filas = [dict(zip(H, [x.value for x in row])) for row in ws.iter_rows(min_row=2)]
    check(H[:3] == ['empresa', 'finca', 'lote'] and all(c in H for c in ['plantas_inventario', 'kg_totales', 'calidad', 'fecha_pronostico']),
          f'pronóstico: la planilla trae las columnas a completar {H}')
    check(filas and all(f['finca'] == 'Santa Ana' for f in filas) and {'L01', 'L02'} <= {str(f['lote']) for f in filas},
          'pronóstico: la planilla trae en filas los cuarteles activos de las fincas habilitadas')
    l2 = next(f for f in filas if str(f['lote']) == 'L02')
    check(int(l2['plantas_teoricas']) == 8000 and not l2['kg_totales'], f'pronóstico: plantas teóricas según el marco, datos vacíos {l2}')
    # completar como en Excel (archivo comprimido, textos compartidos, fecha de Excel)
    j = {h: i + 1 for i, h in enumerate(H)}
    for i, row in enumerate(ws.iter_rows(min_row=2), start=2):
        if str(row[j['lote'] - 1].value) == 'L02':
            ws.cell(i, j['kg_totales'], 20000); ws.cell(i, j['calidad'], 'Premium')
            ws.cell(i, j['fecha_pronostico'], datetime.datetime(2026, 12, 18)).number_format = 'dd/mm/yyyy'
    xc = SC + 'pronostico_completo.xlsx'; wb.save(xc)
    pg.set_input_files('#proFile', xc); pg.wait_for_timeout(800)
    check('1' in pg.text_content('#proPrev') and pg.is_enabled('#bProCargar'), f"pronóstico: lee el Excel completado ({pg.text_content('#proPrev')})")
    pg.click('#bProCargar'); pg.wait_for_timeout(1500)
    check('Cargados 1' in pg.text_content('#proRes'), f"pronóstico: carga desde la app ({pg.text_content('#proRes')})")
    pg.click('nav button[data-tab=ubi]'); pg.wait_for_timeout(1500)
    pg.locator('#uMapa path[data-lote="L02"]').dispatch_event('click'); pg.wait_for_timeout(400)
    tx = pg.text_content('#uFicha')
    check('Premium' in tx and '20.000' in tx and '8.000' in tx and '18/12/2026' in tx and 'Historial de cambios' in tx and '10.000 kg → 20.000 kg' in tx,
          f'pronóstico: la ficha muestra calidad, kilos, plantas teóricas y la última versión {tx}')
    pg.screenshot(path=SC + 'pro_ficha.png', full_page=True)
    vals = {}
    for u in ['kgha', 'qqha', 'qqbha', 'kgpl']:
        pg.select_option('#uUni', u); pg.wait_for_timeout(150)
        vals[u] = pg.locator('#uFicha tr', has=pg.locator('#uUni')).locator('td').nth(1).text_content()
    check(vals['kgha'].startswith('10.000') and vals['qqha'].startswith('100,0') and vals['qqbha'].startswith('217,4') and vals['kgpl'].startswith('2,50'),
          f'pronóstico: rendimiento en kg/ha, qq/ha, qq bolivianos/ha y kg/planta {vals}')
    pg.locator('#uMapa path[data-lote="L01"]').dispatch_event('click'); pg.wait_for_timeout(300)
    check('Sin pronóstico' in pg.text_content('#uFicha'), 'pronóstico: cuartel sin pronóstico lo dice')
    # ---------- resumen de la finca, filtro de calidad y diagrama de cajas (v2.35) ----------
    pg.click('#uFicha .x'); pg.wait_for_timeout(200)
    check(pg.is_visible('#uResu') and 'Toda la finca' in pg.text_content('#uResu') and '20.000' in pg.text_content('#uResu'),
          f"resumen: con una finca muestra la producción total ({pg.text_content('#uResu')})")
    vg = {l['lote']: l for l in api({'action': 'lotes_vigentes', 'token': U})['lotes'] if l['finca'] == 'Santa Ana'}
    for lo, sup in [('L01', '1.5'), ('L03', '1')]:
        api({'action': 'lote_guardar', 'token': T, 'lote': {'finca': 'Santa Ana', 'lote': lo, 'variedad': vg[lo]['variedad'], 'superficie_ha': sup}})
    r = api({'action': 'pronosticos_guardar', 'token': U, 'filas': [
        {'fila': 2, 'finca': 'Santa Ana', 'lote': 'L01', 'fecha_pronostico': '2026-12-10', 'kg_totales': '15000', 'calidad': 'A'},
        {'fila': 3, 'finca': 'Santa Ana', 'lote': 'L03', 'fecha_pronostico': '2026-12-10', 'kg_totales': '3000', 'calidad': 'A'}]})
    check(r.get('guardados') == 2, 'resumen: más pronósticos cargados')
    pg.evaluate("refrescarVigentes(true).then(() => cargarPronosticos(true)).then(renderUbi)"); pg.wait_for_timeout(1500)
    pg.select_option('#uUniR', 'kgha'); pg.wait_for_timeout(200)
    tx = pg.text_content('#uResu')
    check('38.000' in tx and '8.444' in tx and '3 de 3' in tx and pg.locator('#uResu .cj svg').count() == 1,
          f'resumen: total, rendimiento medio ponderado y diagrama de cajas de los cuarteles {tx}')
    check('Por calidad' in tx and 'Premium' in tx, 'resumen: reparto por calidad')
    pg.select_option('#uUniR', 'qqbha'); pg.wait_for_timeout(200)
    tx = pg.text_content('#uResu')
    check('826 qq bolivianos' in tx and '183,6' in tx, f'resumen: en qq bolivianos {tx}')
    check('qq bol' in pg.text_content('#uResu .cj'), 'resumen: el diagrama usa la unidad elegida')
    pg.select_option('#uCal', 'A'); pg.wait_for_timeout(300)
    tx = pg.text_content('#uResu')
    est = pg.evaluate("""() => [...document.querySelectorAll('#uMapa path')].filter(p => p.getAttribute('fill') === '#1f6fd1').map(p => p.dataset.lote).sort()""")
    check('Calidad A' in tx and '391 qq bolivianos' in tx and est == ['L01', 'L03'], f'resumen: filtro de calidad en la tarjeta y en el mapa {est} {tx}')
    pg.select_option('#uCal', ''); pg.select_option('#uVar', 'Syrah'); pg.wait_for_timeout(300)
    tx = pg.text_content('#uResu')
    check('Syrah' in tx and '500 qq bolivianos' in tx and '2 de 2' in tx and 'al menos 3' in tx, f'resumen: con variedad, solo sus cuarteles {tx}')
    pg.select_option('#uVar', ''); pg.select_option('#uUniR', 'kgha'); pg.wait_for_timeout(300)
    pg.locator('#uResu').scroll_into_view_if_needed()
    pg.screenshot(path=SC + 'resu.png')
    # ---------- peso de racimo estimado con racimos/m medidos (v2.37) ----------
    ops = [{'qid': i + 1, 'op': 'alta', 'tabla': 'Equilibrio', 'id': f'pr-{i}', 'data': {'finca': 'Santa Ana', 'lote': 'L02', 'momento': 'Posraleo', 'unidad': 'Claro',
            'fecha_medicion': '2026-12-05', 'mts_totales': 4, 'brotes_totales': 60, 'brotes_racimos': 30, 'racimos_totales': rac}} for i, rac in enumerate([40, 48, 44, 36, 52])]
    ops.append({'qid': 9, 'op': 'alta', 'tabla': 'Equilibrio', 'id': 'pr-pre', 'data': {'finca': 'Santa Ana', 'lote': 'L02', 'momento': 'Prefloración', 'unidad': 'Claro',
                'fecha_medicion': '2026-11-01', 'mts_totales': 4, 'brotes_totales': 60, 'chupones': 2, 'brotes_pitones': 5, 'brotes_racimos': 40, 'racimos_totales': 80}})
    r = api({'action': 'sync', 'token': U, 'ops': ops})
    check(all(x['ok'] for x in r['resultados']), f'peso de racimo: mediciones de racimos cargadas {r}')
    pg.evaluate("bajarDatos('cosecha', true)"); pg.wait_for_timeout(1500)
    pg.evaluate("LS.set('uUni', 'kgha')")
    pg.locator('#uMapa path[data-lote="L02"]').dispatch_event('click'); pg.wait_for_timeout(400)
    tx = pg.text_content('#uFicha')
    check('Peso de racimo estimado' in tx and '227 g' in tx and '±17,8%' in tx and 'Posraleo · n = 5' in tx and '8.000 m' in tx and '88.000' in tx,
          f'peso de racimo: kilos ÷ (racimos/m del último momento × metros de hilera), con el error de la media {tx}')
    check(pg.locator('#uFicha .cj svg circle').count() >= 1 and '193' in tx and '277' in tx, 'peso de racimo: intervalo de confianza 95% con su marca')
    pg.screenshot(path=SC + 'peso.png', full_page=True)
    pg.click('#uFicha .x'); pg.wait_for_timeout(200)
    # ---------- cuartil del cuartel por variedad y calidad (v2.36) ----------
    pg.locator('#uMapa path[data-lote="L03"]').dispatch_event('click'); pg.wait_for_timeout(300)
    check(pg.is_visible('#uFicha') and pg.is_hidden('#uResu'), 'cuartil: con un cuartel tocado se ve solo su ficha')
    check('al menos 3 cuarteles de Syrah calidad A' in pg.text_content('#uFicha'), f"cuartil: con pocos cuarteles de la misma variedad y calidad lo avisa {pg.text_content('#uFicha')}")
    pg.evaluate("""() => { [['X1', 1000], ['X2', 2000], ['X3', 4000]].forEach(([l, kg]) => {
        vigentes.push({ finca: 'Santa Ana', lote: l, variedad: 'Syrah', superficie_ha: 1, activo: 'SI' });
        pronos.items.push({ finca: 'Santa Ana', lote: l, kg_totales: kg, calidad: 'A', fecha_pronostico: '2026-12-10' }); });
        vigentes.push({ finca: 'Santa Ana', lote: 'X4', variedad: 'Malbec', superficie_ha: 1, activo: 'SI' });
        pronos.items.push({ finca: 'Santa Ana', lote: 'X4', kg_totales: 9000, calidad: 'A', fecha_pronostico: '2026-12-10' });
        LS.set('uUni', 'kgha'); renderUbi(); }"""); pg.wait_for_timeout(300)
    tx = pg.text_content('#uFicha')
    check('Cuartil 3' in tx and 'Entre 4 cuarteles de Syrah calidad A' in tx and pg.locator('#uFicha .cj svg path').count() == 1,
          f'cuartil: la ficha marca en qué cuartil cae entre los de su variedad y calidad {tx}')
    pg.screenshot(path=SC + 'cuartil.png', full_page=True)
    pg.click('#uFicha .x'); pg.wait_for_timeout(200)
    check(pg.is_visible('#uResu'), 'cuartil: al cerrar la ficha vuelve la tarjeta de la finca')
    # ---------- mapa pintado por cuartil del rendimiento (v2.38) ----------
    fills = pg.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#uMapa path')].map(p => [p.dataset.lote, p.getAttribute('fill')]))""")
    check(fills.get('L03') == '#f2c500' and fills.get('L01') == '#2b5fb4' and fills.get('L02') == '#2b5fb4' and pg.is_visible('#uCuaLey'),
          f'mapa: cada cuartel con el color de su cuartil (rojo, amarillo, verde, azul) y leyenda {fills}')
    pg.select_option('#uCal', 'Premium'); pg.wait_for_timeout(300)
    check(pg.is_hidden('#uCuaLey'), 'mapa: con menos de 3 cuarteles en la selección no pinta por cuartil')
    pg.select_option('#uCal', ''); pg.wait_for_timeout(200)
    check(not errores, f'pronóstico: sin errores de JavaScript {errores}')
    b.close()

print('\nTODAS LAS PRUEBAS PASARON')
