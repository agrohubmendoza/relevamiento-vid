/**
 * Copiar los datos de la planilla REAL a la planilla de PRUEBA (Relevamiento_Vid_PRUEBA).
 *
 * Se agrega como archivo aparte en el Apps Script de la planilla de PRUEBA (junto a Code.gs) y se ejecuta a mano:
 *   1. Pegar en ID_PLANILLA_REAL el ID de la planilla real (lo que está entre /d/ y /edit en su dirección).
 *   2. Elegir la función copiarDesdeReal arriba y tocar Ejecutar (la primera vez pide permiso para abrir la otra planilla).
 *
 * Qué hace:
 * - Lee (sin modificar nada) la planilla real y reemplaza en la de prueba los datos de: Fenologia, Equilibrio, Raleo, Lotes,
 *   Fincas, Cosechas, Poligonos, Pronosticos, Madurez y Conversiones. Las columnas se ubican por nombre. Si una hoja no existe en la real,
 *   en la de prueba queda vacía (la copia es un espejo de la real).
 * - Usuarios: en la de prueba queda SOLO el usuario admin (con el PIN que ya tenía en la de prueba). No se copia ningún usuario real.
 * - Sesiones: se cierran todas (hay que volver a ingresar en la app de prueba).
 * - Auditoria: se conserva y se agrega una línea COPIA_DESDE_REAL.
 * - Al final corre setup() (formatos, protección, variedad de cada registro según su plantación e índices calculados).
 * Seguridad: no corre si la planilla activa no tiene "PRUEBA" en el nombre o si el ID es el de la misma planilla.
 * No poner en este archivo el ID real si se sube al repositorio (es público).
 */
const ID_PLANILLA_REAL = 'PEGAR_ACA_EL_ID_DE_LA_PLANILLA_REAL';
const HOJAS_A_COPIAR = ['Fenologia', 'Equilibrio', 'Raleo', 'Lotes', 'Fincas', 'Cosechas', 'Poligonos', 'Pronosticos', 'Madurez', 'Conversiones'];

function copiarDesdeReal(idReal) {
  const ID = typeof idReal === 'string' && idReal ? idReal : ID_PLANILLA_REAL;   // el parámetro es para las pruebas; desde el editor se usa la constante
  const prueba = SpreadsheetApp.getActiveSpreadsheet();
  if (!/PRUEBA/i.test(prueba.getName())) throw new Error('Esta función solo corre en la planilla de PRUEBA (el nombre debe decir PRUEBA). No se copió nada.');
  if (!ID || /PEGAR/.test(ID)) throw new Error('Falta pegar el ID de la planilla real en ID_PLANILLA_REAL. No se copió nada.');
  if (ID === prueba.getId()) throw new Error('El ID es el de esta misma planilla de prueba. No se copió nada.');
  const real = SpreadsheetApp.openById(ID);
  if (/PRUEBA/i.test(real.getName())) throw new Error('La planilla del ID se llama "' + real.getName() + '": parece la de prueba, no la real. No se copió nada.');

  const lock = LockService.getScriptLock(); lock.waitLock(30000);   // que la app de prueba no escriba mientras se copia
  const res = [];
  try {
    HOJAS_A_COPIAR.forEach(nombre => {
      const hdr = HDR[nombre], dst = ensureSheet_(prueba, nombre, hdr), src = real.getSheetByName(nombre);
      let filas = [];
      if (src && src.getLastRow() > 1) {
        const nc = src.getLastColumn(), vals = src.getRange(1, 1, src.getLastRow(), nc).getValues();
        const cab = vals[0].map(h => String(h).trim()), pos = hdr.map(h => cab.indexOf(h));
        filas = vals.slice(1).filter(r => r.some(v => v !== '' && v !== null)).map(r => pos.map(j => j < 0 ? '' : r[j]));
      }
      borrarDatos_(dst);
      for (let i = 0; i < filas.length; i += 5000) {
        const parte = filas.slice(i, i + 5000);
        dst.getRange(2 + i, 1, parte.length, hdr.length).setValues(parte);
      }
      res.push(nombre + ': ' + filas.length + (src ? '' : ' (no existe en la real)'));
    });

    // Usuarios: queda solo el admin de la planilla de prueba (setup() lo crea con el PIN inicial si no estaba)
    const usr = prueba.getSheetByName(SH.USR), nU = usr.getLastRow() - 1;
    const admin = nU > 0 ? usr.getRange(2, 1, nU, HDR.Usuarios.length).getValues().filter(r => String(r[0]).toLowerCase() === String(CONFIG.ADMIN_USUARIO).toLowerCase()) : [];
    borrarDatos_(usr);
    if (admin.length) usr.getRange(2, 1, 1, HDR.Usuarios.length).setValues([admin[0]]);
    res.push('Usuarios: solo ' + CONFIG.ADMIN_USUARIO + (admin.length ? '' : ' (se crea con el PIN inicial de Code.gs)'));
    borrarDatos_(prueba.getSheetByName(SH.SES));
    res.push('Sesiones: cerradas');

    prueba.getSheetByName(SH.AUD).appendRow([new Date(), CONFIG.ADMIN_USUARIO, 'ADMIN', 'COPIA_DESDE_REAL', '', '', '', 'OK',
      ('Copia desde "' + real.getName() + '": ' + res.join(' · ')).slice(0, 45000), 'Apps Script', '']);
    SpreadsheetApp.flush();
  } finally { lock.releaseLock(); }

  setup();
  Logger.log('Copia terminada.\n' + res.join('\n'));
  return res;
}

function borrarDatos_(sh) {
  const n = sh.getLastRow() - 1, nc = Math.max(sh.getLastColumn(), 1);
  if (n > 0) sh.getRange(2, 1, n, nc).clearContent();
}
