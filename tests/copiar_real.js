// Prueba de servidor/CopiarDesdeReal.gs con dos planillas simuladas (real y de prueba).
// Uso (desde la raíz del repo): node tests/copiar_real.js   → sale con código 0 si todo pasa.
const fs = require('fs'), path = require('path');
const { crearBackend } = require('./simulador.js');
const COPIAR = fs.readFileSync(path.join(__dirname, '..', 'servidor', 'CopiarDesdeReal.gs'), 'utf8');
const PIN = fs.readFileSync(path.join(__dirname, '..', 'servidor', 'Code.gs'), 'utf8').match(/ADMIN_PIN_INICIAL:\s*'([^']*)'/)[1];
let fallas = 0;
const check = (c, m) => { console.log((c ? 'OK    ' : 'FALLA ') + m); if (!c) fallas++; };
const post = (be, b) => JSON.parse(be.doPost({ postData: { contents: JSON.stringify(Object.assign({ version: '9.9' }, b)) } }).s);
const filas = (be, h) => be.sheets[h].data.slice(1).filter(r => r && r.some(v => v !== '' && v != null));

// planilla REAL con datos y usuarios
const real = crearBackend('Relevamiento_Vid');
let T = post(real, { action: 'login', usuario: 'admin', pin: PIN }).token;
post(real, { action: 'importar', token: T, tabla: 'Lotes', filas: [{ finca: 'Santa Ana', lote: 'L01', variedad: 'Malbec' }, { finca: 'Santa Ana', lote: 'L02', variedad: 'Syrah' }] });
post(real, { action: 'usuario_guardar', token: T, usuario: { usuario: 'juan', nombre: 'Juan', rol: 'USUARIO', fincas: 'Santa Ana', pin: '1234' } });
post(real, { action: 'importar', token: T, tabla: 'Fenologia', filas: [{ id: 'f1', finca: 'Santa Ana', lote: 'L01', fase: 'Floración', fecha_inicio: '2026-11-10' }] });
post(real, { action: 'importar', token: T, tabla: 'Equilibrio', filas: [{ id: 'e1', finca: 'Santa Ana', lote: 'L02', momento: 'Invierno', unidad: 'Claro', fecha_medicion: '2026-07-10', mts_totales: 6, yemas: 60 }] });
// una columna de más en la real (servidor distinto) no debe desalinear
real.sheets.Lotes.data[0].push('columna_rara');

// planilla de PRUEBA con datos viejos y otro usuario
const realId = real.ss.getId(), otras = { [realId]: real.ss };
const prueba = crearBackend('Relevamiento_Vid_PRUEBA', COPIAR + '\n;this.copiarDesdeReal=copiarDesdeReal;', otras);
const Tp = post(prueba, { action: 'login', usuario: 'admin', pin: PIN }).token;
post(prueba, { action: 'importar', token: Tp, tabla: 'Lotes', filas: [{ finca: 'Vieja', lote: 'X1', variedad: 'Tannat' }] });
post(prueba, { action: 'usuario_guardar', token: Tp, usuario: { usuario: 'pepe', nombre: 'Pepe', rol: 'USUARIO', fincas: 'Vieja', pin: '9999' } });
post(prueba, { action: 'pronosticos_guardar', token: Tp, filas: [{ fila: 2, finca: 'Vieja', lote: 'X1', fecha_pronostico: '2026-12-01', kg_totales: '100' }] });

// sin ID → no copia
let err = ''; try { prueba.copiarDesdeReal(); } catch (e) { err = e.message; }
check(/Falta pegar el ID/.test(err) && filas(prueba, 'Lotes').some(r => r[0] === 'Vieja'), 'sin ID no copia nada');
const ejecutar = (be, id) => be.copiarDesdeReal(id);

// en una planilla que no se llama PRUEBA no corre
const otraReal = crearBackend('Relevamiento_Vid', COPIAR + '\n;this.copiarDesdeReal=copiarDesdeReal;', otras);
err = ''; try { ejecutar(otraReal, realId); } catch (e) { err = e.message; }
check(/solo corre en la planilla de PRUEBA/.test(err), 'no corre en una planilla que no dice PRUEBA');
err = ''; try { ejecutar(prueba, prueba.ss.getId()); } catch (e) { err = e.message; }
check(/misma planilla/.test(err), 'no copia de sí misma');

const antes = JSON.stringify(real.sheets);
const res = ejecutar(prueba, realId);
check(JSON.stringify(real.sheets) === antes, 'la planilla real no se modifica');
const lot = filas(prueba, 'Lotes');
check(lot.length === 2 && lot.every(r => r[0] === 'Santa Ana') && lot.find(r => r[1] === 'L02')[2] === 'Syrah', 'Lotes: queda igual a la real (sin los datos viejos de prueba)');
check(filas(prueba, 'Fenologia').length === 1 && filas(prueba, 'Equilibrio').length === 1, 'Fenología y Equilibrio copiados');
check(filas(prueba, 'Pronosticos').length === 0 && res.some(x => /Pronosticos: 0/.test(x)), 'hojas sin datos en la real quedan vacías');
const us = filas(prueba, 'Usuarios');
check(us.length === 1 && us[0][0] === 'admin', 'Usuarios: queda solo el admin');
check(filas(prueba, 'Sesiones').length === 0, 'Sesiones: cerradas');
check(filas(prueba, 'Auditoria').some(r => r[3] === 'COPIA_DESDE_REAL'), 'Auditoría: registra la copia');
const T2 = post(prueba, { action: 'login', usuario: 'admin', pin: PIN });
check(T2.ok, 'el admin de prueba entra con su PIN');
check(!post(prueba, { action: 'login', usuario: 'juan', pin: '1234' }).ok, 'los usuarios de la real no entran en la de prueba');
const c = post(prueba, { action: 'consulta', token: T2.token, filtros: {} });
check(c.ok && c.datos.Fenologia.length === 1 && c.datos.Equilibrio[0].variedad === 'Syrah', 'la app de prueba ve los datos copiados');
console.log(fallas ? `\n${fallas} FALLAS` : '\nTODAS LAS PRUEBAS PASARON');
process.exit(fallas ? 1 : 0);
