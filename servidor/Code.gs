/**
 * Relevamiento Viñedo — Backend Apps Script (vinculado a la planilla de Drive) · servidor para la app v2.47
 * (si cambia el servidor, actualizar este número para saber qué versión está pegada en cada planilla)
 * Roles: ADMIN / USUARIO / LABORATORIO / CONSULTA · Sesiones por usuario+PIN · Auditoría de todas las gestiones
 *
 * 1) Planilla nueva > Extensiones > Apps Script > pegar este archivo.
 * 2) Cambiar ADMIN_PIN_INICIAL. Ejecutar setup() una vez (autorizar).
 * 3) Implementar > Nueva implementación > Aplicación web
 *    Ejecutar como: Yo · Quién tiene acceso: Cualquier usuario → copiar URL /exec
 *
 * Actualizar: pegar el código nuevo › Guardar › ejecutar setup() si cambiaron columnas ›
 *   Implementar › Gestionar implementaciones › lápiz › Versión: Nueva versión › Implementar.
 * Primero en la planilla de PRUEBA (Relevamiento_Vid_PRUEBA), después en la real.
 */

const CONFIG = {
  TZ: 'America/La_Paz',
  ADMIN_USUARIO: 'admin',
  ADMIN_PIN_INICIAL: '000000',   // SOLO instalación nueva: cambiar ANTES de ejecutar setup(). Nunca subir el PIN real al repo
  SESION_DIAS: 120,              // duración de la sesión en el equipo (permite trabajar offline)
  MAX_INTENTOS: 5,               // PIN erróneos antes de bloquear el usuario
  MAX_CONSULTA: 2500,            // filas máximas por tabla en una consulta
  MAX_EXPORTAR: 20000,           // filas máximas por tabla al exportar a Excel
  // Versión mínima de la app que se acepta. Una app más vieja recibe "Actualizá la app" (no pierde nada:
  // los registros quedan en su Cola), se actualiza sola y reenvía. Subirla SOLO cuando la versión nueva
  // ya está publicada en la app. Vacío = acepta cualquier versión.
  VERSION_MIN: '2.3',
  // Empresa a la que se asignan las fincas y usuarios existentes al migrar (setup) y las fincas nuevas
  // cuando todavía no hay ninguna empresa cargada.
  EMPRESA_INICIAL: 'Bodega Aranjuez',
  // Cosecha (temporada): del día/mes de inicio hasta el día anterior del año siguiente. Se define por finca + cultivo
  // en la hoja Cosechas; sin fila, este inicio. Cuartel sin cultivo = CULTIVO_DEFECTO.
  INICIO_COSECHA: '01/07',
  CULTIVO_DEFECTO: 'Vid'
};

const SH = { FEN: 'Fenologia', EQU: 'Equilibrio', LOT: 'Lotes', USR: 'Usuarios', SES: 'Sesiones', AUD: 'Auditoria', FIN: 'Fincas', COS: 'Cosechas', POL: 'Poligonos', RAL: 'Raleo', PRO: 'Pronosticos', MAD: 'Madurez', CNV: 'Conversiones',
  RFEN: 'Resumen_Fenologia', REQU: 'Resumen_Equilibrio' };

const FASES = ['Brotación', 'Floración', 'Cuaje', 'Envero', 'Cosecha', 'Caída de hojas'];
const MOMENTOS = ['Invierno', 'Prefloración', 'Posfloración', 'Posraleo', 'Cosecha'];   // Posraleo desde v2.26
const UNIDADES = ['Claro', 'Planta'];
const NUM_EQU = ['mts_totales', 'mts_cubiertos', 'pitones', 'yemas', 'brotes_totales', 'chupones', 'brotes_pitones',
  'brotes_racimos', 'racimos_totales', 'racimos_cosechados', 'peso_cosecha_kg'];
const DER_EQU = ['cobertura_pct', 'yemas_m', 'yemas_piton', 'brotes_m', 'fertilidad_rac_brote', 'brotes_fertiles_pct',
  'chupones_pct', 'racimos_m', 'peso_racimo_kg', 'kg_m'];
// Evaluación de raleo (v2.26, hoja Raleo aparte de Equilibrio): una fila = un grupo de plantas medidas antes y después del raleo
const NUM_RAL = ['plantas_medidas', 'mts_totales', 'mts_cordon', 'brotes_totales', 'brotes_racimos', 'racimos_preraleo', 'racimos_posraleo'];
const DER_RAL = ['raleo_pct', 'racimos_pre_m', 'racimos_pos_m', 'brotes_m', 'brotes_m_cordon', 'fertilidad_bruta', 'fertilidad_neta',
  'brotes_fertiles_pct', 'racimos_pre_planta', 'racimos_pos_planta', 'cordon_pct'];
// Seguimiento de madurez (v2.39, hoja Madurez): una fila = una muestra de racimos de un cuartel. Sin GPS (los datos suelen cargarse desde el laboratorio)
const NUM_MAD = ['brix', 'acidez_total', 'acidez_malica', 'ph', 'indice_fenolico', 'cantidad_racimos', 'peso_racimos_g'];
const GPS = ['lat', 'lon', 'error_h_m', 'altitud_m', 'fecha_hora_gps'];
const META = ['estado', 'origen', 'creado_por', 'modificado_por', 'fecha_modificacion'];
const BASE = ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'variedad', 'hilera', 'planta'];

const HDR = {
  Fenologia: [...BASE, 'fase', 'fecha_inicio', 'fecha_fin', 'duracion_dias', ...GPS, 'observaciones', 'dispositivo', 'recibido_servidor', ...META, 'seleccion', 'anio_plantacion'],
  Equilibrio: [...BASE, 'momento', 'unidad', 'fecha_medicion', ...NUM_EQU, ...DER_EQU, ...GPS, 'observaciones', 'dispositivo', 'recibido_servidor', ...META, 'seleccion', 'anio_plantacion',
    'fertilidad_neta'],
  Raleo: [...BASE, 'fecha_medicion', ...NUM_RAL, ...DER_RAL, ...GPS, 'observaciones', 'dispositivo', 'recibido_servidor', ...META, 'seleccion', 'anio_plantacion'],
  Madurez: ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'variedad', 'fecha_medicion', ...NUM_MAD, 'peso_racimo_g', 'observaciones', 'dispositivo', 'recibido_servidor', ...META, 'seleccion', 'anio_plantacion'],
  Lotes: ['finca', 'lote', 'variedad', 'portainjerto', 'superficie_ha', 'dist_hileras_m', 'dist_plantas_m', 'activo', 'actualizado_por', 'fecha_actualizacion', 'seleccion', 'anio_plantacion', 'cultivo'],
  Usuarios: ['usuario', 'nombre', 'rol', 'fincas', 'pin_hash', 'sal', 'activo', 'intentos_fallidos', 'ultimo_acceso', 'actualizado_por', 'fecha_actualizacion',
    'version_app', 'ultima_sync', 'empresa'],
  Fincas: ['finca', 'empresa', 'nombre', 'activo', 'actualizado_por', 'fecha_actualizacion'],
  Cosechas: ['finca', 'cultivo', 'inicio', 'actualizado_por', 'fecha_actualizacion'],
  Poligonos: ['finca', 'lote', 'geometria', 'actualizado_por', 'fecha_actualizacion'],
  // Pronóstico de cosecha (v2.34): una fila por cuartel y carga; se conservan todas las versiones (la app muestra la última de la cosecha en curso)
  Pronosticos: ['id', 'finca', 'lote', 'fecha_pronostico', 'plantas_inventario', 'kg_totales', 'calidad', 'cargado_por', 'fecha_carga', 'archivo', 'observaciones', 'origen'],
  // Conversión °Brix → °Baumé / alcohol potencial por empresa + cultivo (v2.39): cada carga agrega filas; rige la última carga
  Conversiones: ['carga', 'empresa', 'cultivo', 'brix', 'baume', 'alcohol', 'cargado_por', 'fecha_carga', 'archivo'],
  Sesiones: ['token_hash', 'usuario', 'creada', 'expira', 'dispositivo', 'activa'],
  Auditoria: ['fecha_hora_servidor', 'usuario', 'rol', 'accion', 'tabla', 'id_registro', 'finca', 'resultado', 'detalle', 'dispositivo', 'version_app']
};

// Campos que se aceptan desde la app o la importación (el resto lo fija el servidor)
const INPUT = {
  Fenologia: ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'hilera', 'planta', 'fase', 'fecha_inicio', 'fecha_fin', ...GPS, 'observaciones', 'dispositivo'],
  Equilibrio: ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'hilera', 'planta', 'momento', 'unidad', 'fecha_medicion', ...NUM_EQU, ...GPS, 'observaciones', 'dispositivo'],
  Raleo: ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'hilera', 'planta', 'fecha_medicion', ...NUM_RAL, ...GPS, 'observaciones', 'dispositivo'],
  Madurez: ['id', 'fecha_hora_registro', 'relevador', 'finca', 'lote', 'fecha_medicion', ...NUM_MAD, 'observaciones', 'dispositivo'],
  Lotes: ['finca', 'lote', 'variedad', 'seleccion', 'anio_plantacion', 'portainjerto', 'superficie_ha', 'dist_hileras_m', 'dist_plantas_m', 'activo', 'cultivo']
};
const F_DATE = ['fecha_inicio', 'fecha_fin', 'fecha_medicion', 'fecha_pronostico'];
// Plantaciones: cada fila de Lotes es una plantación (finca + lote + año). La nueva rige desde el 1° de octubre de su año.
const INICIO_PLANTACION = '-10-01';
const F_DATETIME = ['fecha_hora_registro', 'fecha_hora_gps', 'recibido_servidor', 'fecha_modificacion', 'fecha_actualizacion', 'ultimo_acceso', 'creada', 'expira', 'fecha_hora_servidor', 'ultima_sync'];

/* =================================================================== SETUP */
function setup() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  ss.setSpreadsheetTimeZone(CONFIG.TZ);
  Object.keys(HDR).forEach(n => ensureSheet_(ss, n, HDR[n]));

  // Formatos
  [SH.FEN, SH.EQU, SH.RAL, SH.MAD, SH.LOT, SH.USR, SH.SES, SH.AUD, SH.FIN, SH.COS, SH.POL, SH.PRO, SH.CNV].forEach(n => {
    const sh = ss.getSheetByName(n), h = HDR[n];
    h.forEach((c, i) => {
      const r = sh.getRange(2, i + 1, sh.getMaxRows() - 1, 1);
      if (F_DATE.includes(c)) r.setNumberFormat('yyyy-mm-dd');
      else if (F_DATETIME.includes(c) || c === 'fecha_carga') r.setNumberFormat('yyyy-mm-dd hh:mm:ss');
      else if (c === 'lat' || c === 'lon') r.setNumberFormat('0.0000000');
      else if (c === 'anio_plantacion') r.setNumberFormat('0');            // si no, una columna vecina con formato fecha muestra 2026 como 1905-07-18
      else if (c === 'fertilidad_neta') r.setNumberFormat('0.000');         // columna agregada al final: heredaba formato de fecha (v2.20)
      else if (['id', 'hilera', 'planta', 'lote', 'usuario', 'fincas', 'version_app', 'seleccion', 'inicio', 'geometria', 'calidad', 'carga'].includes(c) || (n === SH.PRO && (c === 'observaciones' || c === 'origen'))) r.setNumberFormat('@');
    });
  });

  // Admin inicial
  const usr = ss.getSheetByName(SH.USR);
  if (usr.getLastRow() < 2) {
    const sal = Utilities.getUuid();
    usr.appendRow([CONFIG.ADMIN_USUARIO, 'Administrador', 'ADMIN', '*', hash_(sal + CONFIG.ADMIN_PIN_INICIAL), sal, 'SI', 0, '', 'setup', new Date()]);
  }

  resumenes_(ss);
  recalcPlantaciones_();     // variedad / selección / año de plantación de cada registro según su fecha
  migrarEmpresas_();         // fincas y usuarios sin empresa → CONFIG.EMPRESA_INICIAL
  recalcDerivados_();        // índices calculados de Equilibrio (completa fertilidad_neta en registros viejos)

  // Protección: solo el propietario edita a mano; la app escribe vía script (que corre como propietario)
  Object.keys(HDR).concat([SH.RFEN, SH.REQU]).forEach(n => {
    const sh = ss.getSheetByName(n);
    sh.getProtections(SpreadsheetApp.ProtectionType.SHEET).forEach(p => p.remove());
    const p = sh.protect().setDescription('Relevamiento: solo vía app / propietario');
    p.removeEditors(p.getEditors());
    if (p.canDomainEdit()) p.setDomainEdit(false);
  });
  [SH.USR, SH.SES].forEach(n => ss.getSheetByName(n).hideSheet());
  SpreadsheetApp.flush();
}

function resumenes_(ss) {
  const L = (t, n) => colLetter_(HDR[t].indexOf(n) + 1);
  const F = SH.FEN, E = SH.EQU;
  const rf = ensureSheet_(ss, SH.RFEN, null); rf.clear();
  rf.getRange('A1').setFormula(
    `=IFERROR(QUERY(${F}!A:${colLetter_(HDR[F].length)},"select ${L(F, 'finca')}, ${L(F, 'lote')}, ${L(F, 'anio_plantacion')}, ${L(F, 'variedad')}, ${L(F, 'seleccion')}, ${L(F, 'fase')}, count(${L(F, 'id')}), min(${L(F, 'fecha_inicio')}), max(${L(F, 'fecha_inicio')}), min(${L(F, 'fecha_fin')}), max(${L(F, 'fecha_fin')}), avg(${L(F, 'duracion_dias')}) where ${L(F, 'id')} is not null and (${L(F, 'estado')} is null or ${L(F, 'estado')} <> 'BAJA') group by ${L(F, 'finca')}, ${L(F, 'lote')}, ${L(F, 'anio_plantacion')}, ${L(F, 'variedad')}, ${L(F, 'seleccion')}, ${L(F, 'fase')} label count(${L(F, 'id')}) 'n', min(${L(F, 'fecha_inicio')}) 'inicio_min', max(${L(F, 'fecha_inicio')}) 'inicio_max', min(${L(F, 'fecha_fin')}) 'fin_min', max(${L(F, 'fecha_fin')}) 'fin_max', avg(${L(F, 'duracion_dias')}) 'duracion_media_d'",1),"Sin datos todavía")`);

  const re = ensureSheet_(ss, SH.REQU, null); re.clear();
  const avgs = ['mts_totales', ...DER_EQU, 'fertilidad_neta', 'error_h_m'];
  const g = ['finca', 'lote', 'anio_plantacion', 'variedad', 'seleccion', 'momento', 'unidad'].map(n => L(E, n));
  const sel = g.join(', ') + ', count(' + L(E, 'id') + '), ' + avgs.map(n => 'avg(' + L(E, n) + ')').join(', ');
  const lab = `count(${L(E, 'id')}) 'n', ` + avgs.map(n => `avg(${L(E, n)}) '${n}_media'`).join(', ');
  re.getRange('A1').setFormula(
    `=IFERROR(QUERY(${E}!A:${colLetter_(HDR[E].length)},"select ${sel} where ${L(E, 'id')} is not null and (${L(E, 'estado')} is null or ${L(E, 'estado')} <> 'BAJA') group by ${g.join(', ')} label ${lab}",1),"Sin datos todavía")`);
}

function ensureSheet_(ss, name, hdr) {
  let sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
  if (hdr) {
    sh.getRange(1, 1, 1, hdr.length).setValues([hdr]).setFontWeight('bold').setBackground('#efe6ea');
    sh.setFrozenRows(1);
  }
  return sh;
}

function colLetter_(n) {
  let s = '';
  while (n > 0) { const m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); }
  return s;
}

/* =================================================================== ROUTER */
const ACCIONES = {
  login: { pub: true, write: true, fn: aLogin_ },
  logout: { write: true, fn: aLogout_ },
  cambiar_pin: { write: true, fn: aCambiarPin_ },
  catalogo: { fn: aCatalogo_ },
  sync: { write: true, fn: aSync_ },
  consulta: { write: true, fn: aConsulta_ },
  lotes_listar: { admin: true, fn: aLotesListar_ },
  lotes_vigentes: { fn: aLotesVigentes_ },
  lote_inactivar: { write: true, fn: aLoteInactivar_ },
  lote_activar: { admin: true, write: true, fn: aLoteActivar_ },
  lote_guardar: { admin: true, write: true, fn: aLoteGuardar_ },
  usuarios_listar: { admin: true, fn: aUsuariosListar_ },
  usuario_guardar: { admin: true, write: true, fn: aUsuarioGuardar_ },
  importar: { admin: true, write: true, fn: aImportar_ },
  auditoria: { admin: true, fn: aAuditoria_ },
  fincas_listar: { admin: true, fn: aFincasListar_ },
  finca_guardar: { admin: true, write: true, fn: aFincaGuardar_ },
  cosecha_guardar: { admin: true, write: true, fn: aCosechaGuardar_ },
  poligonos: { fn: aPoligonos_ },
  poligonos_guardar: { admin: true, write: true, fn: aPoligonosGuardar_ },
  pronosticos: { fn: aPronosticos_ },
  pronosticos_guardar: { write: true, fn: aPronosticosGuardar_ },
  pronostico_modificar: { write: true, fn: aPronosticoModificar_ },
  conversiones: { fn: aConversiones_ },
  conversiones_guardar: { write: true, fn: aConversionesGuardar_ }
};

let AUD_BUF = [];
let REQ_DISP = '';
let REQ_VER = '';     // versión de la app que hizo el pedido
let REQ_USR = null;   // {fila, version_app, ultima_sync} del usuario autenticado (para registrar versión / última sync)

function doGet() { return out_({ ok: true, app: 'Relevamiento Viñedo', servidor: '2.47' }); }

function doPost(e) {
  AUD_BUF = []; REQ_USR = null; FIN_CACHE = undefined; COS_CACHE = undefined;
  let lock = null;
  try {
    const body = JSON.parse(e.postData.contents);
    REQ_DISP = String(body.dispositivo || '').slice(0, 120);
    REQ_VER = versionDe_(body);
    const acc = ACCIONES[body.action];
    if (!acc) return out_({ ok: false, error: 'acción inválida' });
    if (acc.write) { lock = LockService.getScriptLock(); lock.waitLock(30000); }

    // Versión mínima: la app vieja no pierde nada (la Cola queda pendiente), se actualiza sola y reenvía
    if (CONFIG.VERSION_MIN && cmpVer_(REQ_VER, CONFIG.VERSION_MIN) < 0) {
      let pv = null;
      try { pv = body.token ? auth_(body.token) : null; } catch (x) { }
      aud_(pv || { usuario: String(body.usuario || '').trim().toLowerCase(), rol: '' }, 'RECHAZO_VERSION', '', '', '', 'ERROR',
        { action: body.action, version: REQ_VER || 'desconocida', version_min: CONFIG.VERSION_MIN });
      return out_({ ok: false, actualizar: true, version_min: CONFIG.VERSION_MIN,
        error: `Actualizá la app: se necesita la versión ${CONFIG.VERSION_MIN} o superior (este equipo tiene la ${REQ_VER || 'anterior'}). Tus registros quedan guardados en el equipo (pestaña Sincronización).` });
    }

    let perfil = null;
    if (!acc.pub) {
      perfil = auth_(body.token);
      if (!perfil) return out_({ ok: false, error: 'Sesión vencida o inválida', relogin: true });
      if (acc.admin && perfil.rol !== 'ADMIN') {
        aud_(perfil, 'DENEGADO', '', '', '', 'ERROR', { action: body.action });
        return out_({ ok: false, error: 'Acción reservada al administrador' });
      }
      const nl = soloLectura_(perfil, body);
      if (nl) { aud_(perfil, 'DENEGADO', '', '', '', 'ERROR', { action: body.action, motivo: nl }); return out_({ ok: false, error: nl }); }
    }
    const r = acc.fn(perfil, body) || {};
    if (acc.write) registrarUso_(body.action);
    return out_(Object.assign({ ok: true }, r));
  } catch (err) {
    return out_({ ok: false, error: String(err.message || err) });
  } finally {
    try { flushAud_(); } catch (x) { }
    if (lock) lock.releaseLock();
  }
}

function out_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

/* Versión de la app: campo "version" (desde v2.4) o, en apps anteriores, el "v2.3 …" al inicio de "dispositivo" */
function versionDe_(b) {
  const v = String(b.version || '').trim() || ((String(b.dispositivo || '').match(/^v(\d+(?:\.\d+)*)/) || [])[1] || '');
  return /^\d+(\.\d+)*$/.test(v) ? v : '';
}
function cmpVer_(a, b) {
  const x = String(a || '0').split('.').map(Number), y = String(b || '0').split('.').map(Number);
  for (let i = 0; i < Math.max(x.length, y.length); i++) { const d = (x[i] || 0) - (y[i] || 0); if (d) return d < 0 ? -1 : 1; }
  return 0;
}

/* Última versión usada y última sincronización de cada usuario (columnas del panel Admin › Usuarios).
   Solo escribe si cambió la versión o si fue una sincronización. Corre con el bloqueo tomado. */
function registrarUso_(accion) {
  if (!REQ_USR || !REQ_VER) return;
  const sinc = accion === 'sync';
  if (!sinc && String(REQ_USR.version_app) === REQ_VER) return;
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.USR);
  sh.getRange(REQ_USR.fila + 2, HDR.Usuarios.indexOf('version_app') + 1, 1, 2)
    .setValues([[REQ_VER, sinc ? new Date() : REQ_USR.ultima_sync]]);
}

/* =================================================================== UTILIDADES */
function hash_(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(s), Utilities.Charset.UTF_8)
    .map(b => ((b + 256) % 256).toString(16).padStart(2, '0')).join('');
}
const up_ = s => String(s == null ? '' : s).trim().toUpperCase();
const sinAcento_ = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
const key_ = (f, l) => up_(f) + '|' + up_(l);
const keyLote_ = (f, l, a) => key_(f, l) + '|' + String(a == null ? '' : a).trim();

function canon_(v, lista) {
  if (v === '' || v == null) return '';
  const s = sinAcento_(v);
  return lista.find(x => sinAcento_(x) === s) || null;
}

function num_(v) {
  if (v === '' || v === null || v === undefined) return '';
  if (typeof v === 'number') return v;
  const n = Number(String(v).trim().replace(/\s/g, '').replace(',', '.'));
  return isNaN(n) ? NaN : n;
}
const isDate_ = v => Object.prototype.toString.call(v) === '[object Date]';
const div_ = (a, b, k) => (a !== '' && b !== '' && b > 0) ? Math.round(a / b * (k || 1) * 1000) / 1000 : '';

function fecha_(v) {
  if (v === '' || v == null) return '';
  if (isDate_(v)) return v;
  if (typeof v === 'number' || /^\d{11,}$/.test(String(v))) return new Date(Number(v));
  const s = String(v).trim();
  let m;
  if ((m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?/)))
    return Utilities.parseDate(`${m[1]}-${m[2]}-${m[3]} ${m[4] || '00'}:${m[5] || '00'}:${m[6] || '00'}`, CONFIG.TZ, 'yyyy-M-d H:mm:ss');
  if ((m = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?/))) {
    const y = m[3].length === 2 ? '20' + m[3] : m[3];
    return Utilities.parseDate(`${y}-${m[2]}-${m[1]} ${m[4] || '00'}:${m[5] || '00'}:${m[6] || '00'}`, CONFIG.TZ, 'yyyy-M-d H:mm:ss');
  }
  throw new Error('fecha inválida: ' + s);
}

function fmtOut_(h, v) {
  if (isDate_(v)) return Utilities.formatDate(v, CONFIG.TZ, F_DATE.includes(h) ? 'yyyy-MM-dd' : 'yyyy-MM-dd HH:mm:ss');
  return v;
}

/* Tabla en memoria: valores + índice por clave */
function tabla_(nombre) {
  let sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(nombre);
  if (!sh && (nombre === SH.RAL || nombre === SH.MAD)) sh = ensureSheet_(SpreadsheetApp.getActiveSpreadsheet(), nombre, HDR[nombre]);   // hojas nuevas (v2.26, v2.39) aunque no se haya corrido setup()
  const h = HDR[nombre];
  const n = sh.getLastRow() - 1;
  const vals = n > 0 ? sh.getRange(2, 1, n, h.length).getValues() : [];
  const idx = new Map();
  const kf = nombre === SH.LOT ? r => keyLote_(r[0], r[1], r[HDR.Lotes.indexOf('anio_plantacion')]) : nombre === SH.USR ? r => String(r[0]).toLowerCase()
    : nombre === SH.FIN ? r => up_(r[0]) : nombre === SH.COS ? r => keyCos_(r[0], r[1]) : r => String(r[0]);
  vals.forEach((r, i) => { if (r[0] !== '') idx.set(kf(r), i); });
  return { sh, h, vals, idx, kf, nuevos: [] };
}
function obj_(T, i) { const o = {}; T.h.forEach((c, j) => o[c] = T.vals[i][j]); return o; }
function fila_(T, o) { return T.h.map(c => (o[c] === undefined || o[c] === null || (typeof o[c] === 'number' && isNaN(o[c]))) ? '' : o[c]); }
function guardar_(T, o) {
  const row = fila_(T, o), k = T.kf(row);
  if (T.idx.has(k)) {
    const i = T.idx.get(k);
    T.vals[i] = row;
    if (i < T.vals.length - T.nuevos.length) T.sh.getRange(i + 2, 1, 1, row.length).setValues([row]);
    else T.nuevos[i - (T.vals.length - T.nuevos.length)] = row;
  } else {
    T.vals.push(row); T.nuevos.push(row); T.idx.set(k, T.vals.length - 1);
  }
}
function flush_(T) {
  if (!T.nuevos.length) return;
  T.sh.getRange(T.sh.getLastRow() + 1, 1, T.nuevos.length, T.h.length).setValues(T.nuevos);
  T.nuevos = [];
}

/* Auditoría */
function aud_(perfil, accion, tabla, id, finca, resultado, detalle) {
  let d = detalle == null ? '' : (typeof detalle === 'string' ? detalle : JSON.stringify(detalle));
  if (d.length > 45000) d = d.slice(0, 45000) + '…';
  AUD_BUF.push([new Date(), perfil ? perfil.usuario : '', perfil ? perfil.rol : '', accion, tabla || '', id || '', finca || '', resultado || 'OK', d, REQ_DISP, REQ_VER]);
}
function flushAud_() {
  if (!AUD_BUF.length) return;
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.AUD);
  sh.getRange(sh.getLastRow() + 1, 1, AUD_BUF.length, HDR.Auditoria.length).setValues(AUD_BUF);
  AUD_BUF = [];
}
function diff_(a, b, campos) {
  const d = {};
  campos.forEach(c => {
    const x = fmtOut_(c, a[c]), y = fmtOut_(c, b[c]);
    if (String(x ?? '') !== String(y ?? '')) d[c] = [x, y];
  });
  return d;
}

/* =================================================================== SESIONES */
function perfilDe_(u) {
  const fincas = String(u.fincas || '').split(/[,;]/).map(up_).filter(Boolean);
  const rol = rolDe_(u.rol);
  return { usuario: String(u.usuario), nombre: u.nombre, rol, fincas: rol === 'CONSULTA' ? [] : fincas, empresa: rol === 'ADMIN' ? '' : String(u.empresa || '').trim() };
}
/* Roles: ADMIN (todo) · USUARIO (carga y edita sus fincas) · CONSULTA (desde v2.21: solo ve Consulta de su empresa; no carga, no edita, no exporta)
   · LABORATORIO (v2.42: carga y edita solo Madurez en sus fincas y la tabla de conversión de su empresa; ve y exporta; no toca lotes ni pronósticos) */
const ROLES = ['ADMIN', 'USUARIO', 'LABORATORIO', 'CONSULTA'];
function rolDe_(r) { const x = up_(r); return ROLES.includes(x) ? x : 'USUARIO'; }
const SOLO_LECTURA = ['logout', 'cambiar_pin', 'catalogo', 'consulta', 'lotes_vigentes', 'poligonos', 'pronosticos', 'conversiones'];
function soloLectura_(p, b) {
  if (p && p.rol === 'USUARIO' && b.action === 'conversiones_guardar') return 'La tabla de conversión la cargan solo el laboratorio y el administrador';
  if (p && p.rol === 'LABORATORIO')      // sync: aSync_ acepta solo la tabla Madurez
    return [...SOLO_LECTURA, 'sync', 'conversiones_guardar'].includes(b.action) ? '' : 'Usuario de laboratorio: solo puede cargar datos de Madurez';
  if (!p || p.rol !== 'CONSULTA') return '';
  if (!SOLO_LECTURA.includes(b.action)) return 'Usuario de consulta: no puede cargar ni modificar datos';
  if (b.action === 'consulta' && (b.filtros || {}).exportar) return 'Usuario de consulta: no puede exportar datos';
  return '';
}

/* =================================================================== EMPRESAS
   Cada finca pertenece a una empresa (hoja Fincas; códigos de finca únicos en todo el sistema).
   USUARIO: ve (consulta, comparativas, lotes activos) las fincas de SU empresa y edita solo las suyas.
   ADMIN: administrador general, ve todo. Si la hoja Fincas no existe (setup sin correr), todo es una sola empresa. */
let FIN_CACHE;
function fincas_() {
  if (FIN_CACHE !== undefined) return FIN_CACHE;
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.FIN)) return (FIN_CACHE = null);
  const T = tabla_(SH.FIN), m = new Map();
  T.vals.forEach((r, i) => { const o = obj_(T, i); if (o.finca !== '') m.set(up_(o.finca), o); });
  return (FIN_CACHE = m);
}
function empresaDe_(finca) {
  const m = fincas_(); if (!m) return CONFIG.EMPRESA_INICIAL;
  const f = m.get(up_(finca)); return f ? String(f.empresa || '').trim() : '';
}
function empresas_() { const m = fincas_(); return m ? [...new Set([...m.values()].map(f => String(f.empresa || '').trim()).filter(Boolean))].sort() : [CONFIG.EMPRESA_INICIAL]; }
function ve_(p, finca) {
  if (p.rol === 'ADMIN' || !fincas_()) return true;
  const e = empresaDe_(finca); return e !== '' && e === p.empresa;
}
/* Finca nueva al cargar un lote: empresa indicada; si no, la única existente; si no hay ninguna, la inicial */
function asegurarFinca_(p, finca, empresa) {
  const m = fincas_(); if (!m || m.has(up_(finca))) return;
  let e = String(empresa || '').trim();
  if (!e) { const es = empresas_(); if (es.length > 1) throw new Error(`Finca nueva ${finca}: indicá la empresa (Admin › Fincas)`); e = es[0] || CONFIG.EMPRESA_INICIAL; }
  const T = tabla_(SH.FIN), o = { finca: String(finca).trim(), empresa: e, nombre: '', activo: 'SI', actualizado_por: p.usuario, fecha_actualizacion: new Date() };
  guardar_(T, o); flush_(T); m.set(up_(finca), o);
  aud_(p, 'FINCA_ALTA', SH.FIN, o.finca, o.finca, 'OK', { empresa: e });
}
function migrarEmpresas_() {
  const F = tabla_(SH.FIN), ahora = new Date();
  const fincas = new Set();
  [SH.LOT, SH.FEN, SH.EQU].forEach(n => { const T = tabla_(n), i = T.h.indexOf('finca'); T.vals.forEach(r => { if (String(r[i]).trim()) fincas.add(String(r[i]).trim()); }); });
  fincas.forEach(f => { if (!F.idx.has(up_(f))) guardar_(F, { finca: f, empresa: CONFIG.EMPRESA_INICIAL, nombre: '', activo: 'SI', actualizado_por: 'setup', fecha_actualizacion: ahora }); });
  flush_(F);
  const U = tabla_(SH.USR);
  U.vals.forEach((r, i) => { const u = obj_(U, i); if (u.usuario !== '' && up_(u.rol) !== 'ADMIN' && !String(u.empresa || '').trim()) { u.empresa = CONFIG.EMPRESA_INICIAL; guardar_(U, u); } });
  FIN_CACHE = undefined;
}

function auth_(token) {
  if (!token) return null;
  const th = hash_(token);
  const S = tabla_(SH.SES);
  const i = S.idx.get(th);
  if (i === undefined) return null;
  const s = obj_(S, i);
  if (s.activa !== 'SI' || !isDate_(s.expira) || s.expira < new Date()) return null;
  const U = tabla_(SH.USR);
  const j = U.idx.get(String(s.usuario).toLowerCase());
  if (j === undefined) return null;
  const u = obj_(U, j);
  if (u.activo !== 'SI') return null;
  REQ_USR = { fila: j, version_app: u.version_app, ultima_sync: u.ultima_sync };
  return perfilDe_(u);
}

function puede_(p, finca) {
  if (p.rol === 'CONSULTA') return false;
  return p.rol === 'ADMIN' || (ve_(p, finca) && (p.fincas.includes('*') || p.fincas.includes(up_(finca))));
}

function aLogin_(_, b) {
  const U = tabla_(SH.USR);
  const usuario = String(b.usuario || '').trim().toLowerCase();
  const i = U.idx.get(usuario);
  const fake = { usuario: usuario, rol: '' };
  if (i === undefined) { aud_(fake, 'LOGIN', '', '', '', 'ERROR', 'usuario inexistente'); throw new Error('Usuario o PIN incorrecto'); }
  const u = obj_(U, i);
  if (u.activo !== 'SI') { aud_(fake, 'LOGIN', '', '', '', 'ERROR', 'usuario inactivo'); throw new Error('Usuario inactivo'); }
  if (Number(u.intentos_fallidos || 0) >= CONFIG.MAX_INTENTOS) { aud_(fake, 'LOGIN', '', '', '', 'ERROR', 'bloqueado'); throw new Error('Usuario bloqueado: pedir desbloqueo al administrador'); }
  if (hash_(u.sal + String(b.pin || '')) !== u.pin_hash) {
    u.intentos_fallidos = Number(u.intentos_fallidos || 0) + 1;
    guardar_(U, u);
    aud_(fake, 'LOGIN', '', '', '', 'ERROR', 'PIN incorrecto (' + u.intentos_fallidos + ')');
    throw new Error('Usuario o PIN incorrecto');
  }
  u.intentos_fallidos = 0; u.ultimo_acceso = new Date();
  if (REQ_VER) u.version_app = REQ_VER;
  guardar_(U, u);
  const token = Utilities.getUuid() + Utilities.getUuid();
  const exp = new Date(Date.now() + CONFIG.SESION_DIAS * 864e5);
  const S = tabla_(SH.SES);
  guardar_(S, { token_hash: hash_(token), usuario: u.usuario, creada: new Date(), expira: exp, dispositivo: REQ_DISP, activa: 'SI' });
  flush_(S);
  const p = perfilDe_(u);
  aud_(p, 'LOGIN', '', '', '', 'OK', '');
  return { token, perfil: p, expira: exp.getTime(), catalogo: catalogoPara_(p) };
}

function aLogout_(p, b) {
  const S = tabla_(SH.SES), i = S.idx.get(hash_(b.token));
  if (i !== undefined) { const s = obj_(S, i); s.activa = 'NO'; guardar_(S, s); }
  aud_(p, 'LOGOUT');
  return {};
}

function aCambiarPin_(p, b) {
  const U = tabla_(SH.USR), u = obj_(U, U.idx.get(p.usuario.toLowerCase()));
  if (hash_(u.sal + String(b.pin_actual || '')) !== u.pin_hash) { aud_(p, 'CAMBIO_PIN', SH.USR, p.usuario, '', 'ERROR', 'PIN actual incorrecto'); throw new Error('PIN actual incorrecto'); }
  validaPin_(b.pin_nuevo);
  u.sal = Utilities.getUuid(); u.pin_hash = hash_(u.sal + b.pin_nuevo);
  u.actualizado_por = p.usuario; u.fecha_actualizacion = new Date();
  guardar_(U, u);
  aud_(p, 'CAMBIO_PIN', SH.USR, p.usuario);
  return {};
}
function validaPin_(pin) { if (!/^\d{4,8}$/.test(String(pin || ''))) throw new Error('El PIN debe tener 4 a 8 dígitos'); }

/* =================================================================== CATÁLOGO */
function catalogoPara_(p) {
  const out = [];
  lotesHist_().forEach(arr => {
    const o = arr[arr.length - 1];                                  // plantación vigente
    if (up_(o.activo) !== 'NO' && puede_(p, o.finca))
      out.push({ finca: String(o.finca), lote: String(o.lote), variedad: String(o.variedad), seleccion: String(o.seleccion || ''),
        anio_plantacion: String(o.anio_plantacion || ''), empresa: empresaDe_(o.finca), cultivo: cultivoDe_(o) });
  });
  return out;
}
function aCatalogo_(p) { return { catalogo: catalogoPara_(p) }; }

/* =================================================================== REGISTROS */
function normRec_(tabla, d, lotes) {
  const r = {};
  INPUT[tabla].forEach(k => { if (d[k] !== undefined) r[k] = typeof d[k] === 'string' ? d[k].trim() : d[k]; });
  if (!r.finca || !r.lote) throw new Error('Finca y lote obligatorios');
  const arr = lotes.get(key_(r.finca, r.lote));
  if (!arr) throw new Error(`Lote inexistente: ${r.finca} / ${r.lote}`);
  r.finca = arr[0].finca; r.lote = arr[0].lote;
  ['fecha_hora_registro', 'fecha_hora_gps', ...F_DATE].forEach(k => { if (k in r) r[k] = fecha_(r[k]); });
  const pl = plantacionDe_(arr, r[tabla === SH.FEN ? 'fecha_inicio' : 'fecha_medicion'] || null);
  Object.assign(r, datosPlantacion_(pl));
  ['lat', 'lon', 'error_h_m', 'altitud_m'].forEach(k => { if (k in r) { r[k] = num_(r[k]); if (Number.isNaN(r[k])) throw new Error('Número inválido en ' + k); } });

  if (tabla === SH.FEN) {
    const f = canon_(r.fase, FASES); if (!f) throw new Error('Fase inválida: ' + r.fase); r.fase = f;
    if (!r.fecha_inicio) throw new Error('Fecha de inicio obligatoria');
    if (r.fecha_fin && r.fecha_fin < r.fecha_inicio) throw new Error('Fecha fin anterior a inicio');
    r.duracion_dias = (r.fecha_inicio && r.fecha_fin) ? Math.round((r.fecha_fin - r.fecha_inicio) / 864e5) : '';
  } else if (tabla === SH.RAL) {
    if (!r.fecha_medicion) throw new Error('Fecha de medición obligatoria');
    NUM_RAL.forEach(k => { r[k] = num_(r[k]); if (Number.isNaN(r[k]) || r[k] < 0) throw new Error('Valor inválido en ' + k); });
    Object.assign(r, derivadosRal_(r));
  } else if (tabla === SH.MAD) {
    if (!r.fecha_medicion) throw new Error('Fecha de la muestra obligatoria');
    if (r.fecha_medicion.getTime() > Date.now() + 864e5) throw new Error('Fecha de la muestra posterior a hoy');
    NUM_MAD.forEach(k => { r[k] = num_(r[k]); if (Number.isNaN(r[k]) || r[k] < 0) throw new Error('Valor inválido en ' + k); });
    if (r.cantidad_racimos !== '' && (r.cantidad_racimos < 1 || Math.round(r.cantidad_racimos) !== r.cantidad_racimos)) throw new Error('Cantidad de racimos inválida (número entero)');
    if (!NUM_MAD.some(k => k !== 'cantidad_racimos' && r[k] !== '')) throw new Error('Sin datos: cargá al menos un parámetro');
    Object.assign(r, derivadosMad_(r));
  } else {
    const m = canon_(r.momento, MOMENTOS); if (!m) throw new Error('Momento inválido: ' + r.momento); r.momento = m;
    const u = canon_(r.unidad, UNIDADES); if (!u) throw new Error('Unidad inválida: ' + r.unidad); r.unidad = u;
    if (!r.fecha_medicion) throw new Error('Fecha de medición obligatoria');
    NUM_EQU.forEach(k => { r[k] = num_(r[k]); if (Number.isNaN(r[k]) || r[k] < 0) throw new Error('Valor inválido en ' + k); });
    if (m === 'Invierno' && r.mts_totales === '') throw new Error('Mts totales obligatorio en Invierno');
    Object.assign(r, derivados_(r));
  }
  return r;
}

/* Variables numéricas de un registro de Equilibrio (o de Raleo) tal como están en la hoja (vacío o no numérico → '') */
function numsEqu_(o, campos) {
  const v = {};
  (campos || NUM_EQU).forEach(k => { const x = o[k]; v[k] = typeof x === 'number' ? x : (x === '' || x == null || isDate_(x) || isNaN(Number(x)) ? '' : Number(x)); });
  return v;
}

function derivados_(v) {
  const rp = v.racimos_cosechados !== '' ? v.racimos_cosechados : v.racimos_totales;
  return {
    cobertura_pct: div_(v.mts_cubiertos, v.mts_totales, 100),
    yemas_m: div_(v.yemas, v.mts_totales),
    yemas_piton: div_(v.yemas, v.pitones),
    brotes_m: div_(v.brotes_totales, v.mts_totales),
    fertilidad_rac_brote: div_(v.racimos_totales, v.brotes_totales),          // fertilidad bruta (racimos / brotes totales)
    fertilidad_neta: div_(v.racimos_totales, v.brotes_racimos),              // racimos / brotes con racimos (columna al final, v2.18)
    brotes_fertiles_pct: div_(v.brotes_racimos, v.brotes_totales, 100),
    chupones_pct: div_(v.chupones, v.brotes_totales, 100),
    racimos_m: div_(v.racimos_totales, v.mts_totales),
    peso_racimo_kg: div_(v.peso_cosecha_kg, rp),
    kg_m: div_(v.peso_cosecha_kg, v.mts_totales)
  };
}

/* Evaluación de raleo: tasa de raleo = % de los racimos de preraleo que se quitaron */
function derivadosRal_(v) {
  const pre = v.racimos_preraleo, pos = v.racimos_posraleo;
  return {
    raleo_pct: pre !== '' && pos !== '' ? div_(pre - pos, pre, 100) : '',
    racimos_pre_m: div_(pre, v.mts_totales),
    racimos_pos_m: div_(pos, v.mts_totales),
    brotes_m: div_(v.brotes_totales, v.mts_totales),
    brotes_m_cordon: div_(v.brotes_totales, v.mts_cordon),
    fertilidad_bruta: div_(pre, v.brotes_totales),
    fertilidad_neta: div_(pre, v.brotes_racimos),
    brotes_fertiles_pct: div_(v.brotes_racimos, v.brotes_totales, 100),
    racimos_pre_planta: div_(pre, v.plantas_medidas),
    racimos_pos_planta: div_(pos, v.plantas_medidas),
    cordon_pct: div_(v.mts_cordon, v.mts_totales, 100)
  };
}

/* Madurez: peso medio de racimo de la muestra. °Baumé y alcohol potencial los calcula la app con la tabla de conversión vigente */
function derivadosMad_(v) { return { peso_racimo_g: div_(v.peso_racimos_g, v.cantidad_racimos) }; }

/* Plantaciones por cuartel: Map finca|lote → filas de Lotes ordenadas por año (sin año = la más vieja) */
function lotesHist_() {
  const T = tabla_(SH.LOT), m = new Map();
  T.vals.forEach((r, i) => {
    const o = obj_(T, i); if (o.finca === '') return;
    const k = key_(o.finca, o.lote); if (!m.has(k)) m.set(k, []); m.get(k).push(o);
  });
  m.forEach(a => a.sort((x, y) => (Number(x.anio_plantacion) || 0) - (Number(y.anio_plantacion) || 0)));
  return m;
}
const INI_PL = {};
const inicioPlantacion_ = a => INI_PL[a] || (INI_PL[a] = fecha_(a + INICIO_PLANTACION));
/* Plantación a la que pertenece un registro según su fecha (null = anterior a todas las plantaciones con año) */
function plantacionDe_(arr, fecha) {
  for (let i = arr.length - 1; i >= 0; i--) {
    const a = Number(arr[i].anio_plantacion) || 0;
    if (!a || !isDate_(fecha) || fecha >= inicioPlantacion_(a)) return arr[i];
  }
  return null;
}
function datosPlantacion_(pl) {
  return pl ? { variedad: pl.variedad, seleccion: String(pl.seleccion || ''), anio_plantacion: pl.anio_plantacion || '' }
            : { variedad: '', seleccion: '', anio_plantacion: '' };
}

/* Reescribe variedad / selección / año de plantación de todos los registros según Lotes (después de cambiar lotes y en setup).
   Si un registro es anterior a toda plantación conocida, conserva lo que tenía. */
function recalcPlantaciones_() {
  const hist = lotesHist_(), ss = SpreadsheetApp.getActiveSpreadsheet();
  let cambios = 0;
  [SH.FEN, SH.EQU, SH.RAL, SH.MAD].forEach(n => {
    const sh = ss.getSheetByName(n), h = HDR[n], nr = sh ? sh.getLastRow() - 1 : 0;
    if (nr < 1) return;
    const vals = sh.getRange(2, 1, nr, h.length).getValues();
    const ix = c => h.indexOf(c), iF = ix('finca'), iL = ix('lote'), iD = ix(n === SH.FEN ? 'fecha_inicio' : 'fecha_medicion');
    const cols = ['variedad', 'seleccion', 'anio_plantacion'], nuevos = cols.map(() => []);
    let hay = false;
    vals.forEach(r => {
      const arr = r[ix('id')] !== '' ? hist.get(key_(r[iF], r[iL])) : null;
      const pl = arr ? plantacionDe_(arr, r[iD]) : null;
      const d = pl ? datosPlantacion_(pl) : null;
      cols.forEach((c, j) => {
        const v = d ? d[c] : r[ix(c)];
        if (String(v) !== String(r[ix(c)])) { hay = true; cambios++; }
        nuevos[j].push([v]);
      });
    });
    if (hay) cols.forEach((c, j) => sh.getRange(2, ix(c) + 1, nr, 1).setValues(nuevos[j]));
  });
  return cambios;
}

/* Recalcula los índices de Equilibrio de todos los registros (en setup). Solo escribe si algo cambió. */
function recalcDerivados_() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.EQU), h = HDR[SH.EQU], nr = sh.getLastRow() - 1;
  if (nr < 1) return 0;
  const vals = sh.getRange(2, 1, nr, h.length).getValues(), ix = c => h.indexOf(c);
  const cols = [...DER_EQU, 'fertilidad_neta'], nuevos = cols.map(() => []);
  let cambios = 0;
  vals.forEach(r => {
    const d = r[ix('id')] !== '' ? derivados_(numsEqu_(Object.fromEntries(NUM_EQU.map(k => [k, r[ix(k)]])))) : null;
    cols.forEach((c, j) => {
      const nv = d ? d[c] : r[ix(c)];
      if (String(nv) !== String(r[ix(c)])) cambios++;
      nuevos[j].push([nv]);
    });
  });
  if (cambios) cols.forEach((c, j) => sh.getRange(2, ix(c) + 1, nr, 1).setValues(nuevos[j]));
  return cambios;
}

const CREACION = ['fecha_hora_registro', 'relevador', 'recibido_servidor', 'origen', 'creado_por', ...GPS, 'dispositivo'];

/** ops: [{qid, op:'alta'|'mod'|'baja', tabla, id, data}] */
function aSync_(p, b) {
  const T = { Fenologia: tabla_(SH.FEN), Equilibrio: tabla_(SH.EQU), Raleo: tabla_(SH.RAL), Madurez: tabla_(SH.MAD) };
  const lotes = lotesHist_();
  const res = [];
  (b.ops || []).forEach(op => {
    const t = T[op.tabla];
    try {
      if (!t) throw new Error('Tabla inválida');
      if (p.rol === 'LABORATORIO' && op.tabla !== SH.MAD) throw new Error('Usuario de laboratorio: solo puede cargar datos de Madurez');
      if (!op.id) throw new Error('Falta id');
      const i = t.idx.get(String(op.id));
      const prev = i === undefined ? null : obj_(t, i);

      if (op.op === 'baja') {
        if (!prev) throw new Error('Registro inexistente');
        if (!puede_(p, prev.finca)) throw new Error('Sin permiso sobre la finca ' + prev.finca);
        if (prev.estado === 'BAJA') { res.push({ qid: op.qid, ok: true }); return; }
        const nuevo = Object.assign({}, prev, { estado: 'BAJA', modificado_por: p.usuario, fecha_modificacion: new Date() });
        guardar_(t, nuevo);
        aud_(p, 'BAJA', op.tabla, op.id, prev.finca, 'OK', { motivo: (op.data && op.data.motivo) || '' });

      } else if (op.op === 'alta' || op.op === 'mod') {
        const rec = normRec_(op.tabla, op.data || {}, lotes);
        rec.id = String(op.id);
        if (!puede_(p, rec.finca)) throw new Error('Sin permiso sobre la finca ' + rec.finca);
        if (prev) {
          if (!puede_(p, prev.finca)) throw new Error('Sin permiso sobre la finca ' + prev.finca);
          if (prev.estado === 'BAJA') throw new Error('Registro dado de baja');
          CREACION.forEach(k => rec[k] = prev[k]);           // conserva datos de creación y posición original
          rec.estado = prev.estado || 'ACTIVO';
          rec.modificado_por = p.usuario; rec.fecha_modificacion = new Date();
          const d = diff_(prev, rec, t.h.filter(c => !['modificado_por', 'fecha_modificacion'].includes(c)));
          if (!Object.keys(d).length) { res.push({ qid: op.qid, ok: true }); return; }  // reintento sin cambios
          guardar_(t, rec);
          aud_(p, 'MODIFICACION', op.tabla, rec.id, rec.finca, 'OK', d);
        } else {
          if (op.op === 'mod') throw new Error('Registro inexistente');
          if (!rec.fecha_hora_registro) rec.fecha_hora_registro = new Date();
          Object.assign(rec, { relevador: p.nombre, creado_por: p.usuario, origen: 'APP', estado: 'ACTIVO',
            recibido_servidor: new Date(), modificado_por: '', fecha_modificacion: '' });
          guardar_(t, rec);
          aud_(p, 'ALTA', op.tabla, rec.id, rec.finca, 'OK', '');
        }
      } else throw new Error('Operación inválida');
      res.push({ qid: op.qid, ok: true });
    } catch (err) {
      aud_(p, 'RECHAZO_' + up_(op.op || '?'), op.tabla, op.id, (op.data && op.data.finca) || '', 'ERROR', String(err.message || err));
      res.push({ qid: op.qid, ok: false, error: String(err.message || err) });
    }
  });
  flush_(T.Fenologia); flush_(T.Equilibrio); flush_(T.Raleo); flush_(T.Madurez);
  return { resultados: res };
}

/** Consulta de todos los registros (lectura para todos los roles) */
function aConsulta_(p, b) {
  const f = b.filtros || {};
  const desde = f.desde ? fecha_(f.desde) : null, hasta = f.hasta ? fecha_(f.hasta) : null;
  const max = f.exportar ? CONFIG.MAX_EXPORTAR : CONFIG.MAX_CONSULTA;
  const out = {}, lotes = lotesHist_();
  [SH.FEN, SH.EQU, SH.RAL, SH.MAD].forEach(n => {
    if (f.tabla && f.tabla !== n) return;
    const t = tabla_(n), campoF = n === SH.FEN ? 'fecha_inicio' : 'fecha_medicion';
    const rows = [];
    for (let i = t.vals.length - 1; i >= 0 && rows.length < max; i--) {
      const o = obj_(t, i);
      if (o.id === '') continue;
      if (!f.incluirBajas && o.estado === 'BAJA') continue;
      if (f.finca && up_(o.finca) !== up_(f.finca)) continue;
      if (f.lote && up_(o.lote) !== up_(f.lote)) continue;
      if (f.exportar ? !puede_(p, o.finca) : !ve_(p, o.finca)) continue;   // exportar: solo sus fincas habilitadas · consulta: su empresa
      if (f.empresa && p.rol === 'ADMIN' && empresaDe_(o.finca) !== f.empresa) continue;
      if (desde && isDate_(o[campoF]) && o[campoF] < desde) continue;
      if (hasta && isDate_(o[campoF]) && o[campoF] > hasta) continue;
      const arr0 = lotes.get(key_(o.finca, o.lote));
      if (f.cosecha === 'actual' && isDate_(o[campoF]) && o[campoF] < inicioCosechaActual_(o.finca, arr0 ? cultivoDe_(arr0[arr0.length - 1]) : '')) continue;
      const r = {};
      t.h.forEach(c => { if (c !== 'dispositivo') r[c] = fmtOut_(c, o[c]); });
      if (n === SH.EQU) Object.assign(r, derivados_(numsEqu_(o)));
      if (n === SH.RAL) Object.assign(r, derivadosRal_(numsEqu_(o, NUM_RAL)));   // índices recalculados: no dependen del formato de las celdas
      if (n === SH.MAD) { const v = numsEqu_(o, NUM_MAD); Object.assign(r, v, derivadosMad_(v)); }
      // plantación según la fecha: variedad/selección de esa plantación; las anteriores no cuentan para el lote actual
      const arr = lotes.get(key_(o.finca, o.lote)), pl = arr ? plantacionDe_(arr, o[campoF]) : null;
      if (pl) Object.assign(r, datosPlantacion_(pl));
      r.plantacion_actual = !arr || pl === arr[arr.length - 1];
      r.empresa = empresaDe_(o.finca);
      r.en_cosecha = !isDate_(o[campoF]) || o[campoF] >= inicioCosechaActual_(o.finca, arr0 ? cultivoDe_(arr0[arr0.length - 1]) : '');
      r.cultivo = arr ? cultivoDe_(pl || arr[arr.length - 1]) : CONFIG.CULTIVO_DEFECTO;
      rows.push(r);
    }
    out[n] = rows;
  });
  aud_(p, f.exportar ? 'EXPORTAR' : 'CONSULTA', f.tabla || 'todas', '', f.finca || '', 'OK', f);
  return { datos: out, truncado: Object.values(out).some(r => r.length >= max) };
}

/* =================================================================== ADMIN: LOTES */
function aLotesListar_() {
  const T = tabla_(SH.LOT);
  return { lotes: T.vals.map((r, i) => obj_(T, i)).filter(o => o.finca !== '').map(o => { const r = {}; T.h.forEach(c => r[c] = fmtOut_(c, o[c])); r.empresa = empresaDe_(o.finca); r.cultivo = cultivoDe_(o); return r; })
    .sort((a, b) => key_(a.finca, a.lote).localeCompare(key_(b.finca, b.lote)) || (Number(a.anio_plantacion) || 0) - (Number(b.anio_plantacion) || 0)) };
}

function loteNorm_(d) {
  const o = {};
  INPUT.Lotes.forEach(k => o[k] = d[k] === undefined ? '' : (typeof d[k] === 'string' ? d[k].trim() : d[k]));
  if (!o.finca || !o.lote) throw new Error('Finca y lote obligatorios');
  ['superficie_ha', 'dist_hileras_m', 'dist_plantas_m'].forEach(k => { o[k] = num_(o[k]); if (Number.isNaN(o[k])) throw new Error('Número inválido en ' + k); });
  o.activo = up_(o.activo) === 'NO' ? 'NO' : 'SI';
  o.lote = String(o.lote); o.seleccion = String(o.seleccion); o.cultivo = cultivoNorm_(o.cultivo);
  if (o.anio_plantacion !== '') {
    const a = Number(String(o.anio_plantacion).trim());
    if (!Number.isInteger(a) || a < 1900 || a > 2100) throw new Error('Año de plantación inválido: ' + o.anio_plantacion);
    o.anio_plantacion = a;
  }
  return o;
}

/* Alta / modificación de una plantación.
   d.nueva_plantacion = true → replante: agrega una fila nueva (año obligatorio y posterior al vigente).
   d.anio_original (desde Admin › Lotes) → modifica esa fila (puede corregirle el año).
   Sin año en el pedido (app ≤ 2.5) → modifica la plantación vigente y conserva su año.
   Con año (CSV) → modifica la fila de ese año; si el cuartel tiene una sola fila sin año, le completa el año. */
function upsertLote_(p, T, d, accion) {
  const o = loteNorm_(d), IA = HDR.Lotes.indexOf('anio_plantacion');
  asegurarFinca_(p, o.finca, d.empresa);
  const filas = T.vals.map((r, i) => i).filter(i => T.vals[i][0] !== '' && key_(T.vals[i][0], T.vals[i][1]) === key_(o.finca, o.lote));
  const anioDe = i => String(T.vals[i][IA] === '' ? '' : T.vals[i][IA]);
  const vigente = filas.slice().sort((a, b) => (Number(anioDe(a)) || 0) - (Number(anioDe(b)) || 0)).pop();
  let i;
  if (d.nueva_plantacion === true || up_(d.nueva_plantacion) === 'SI') {
    if (o.anio_plantacion === '') throw new Error('Nueva plantación: indicá el año de plantación');
    if (vigente !== undefined && (Number(anioDe(vigente)) || 0) >= o.anio_plantacion)
      throw new Error(`Nueva plantación: el año debe ser posterior a la plantación vigente (${anioDe(vigente) || 'sin año'})`);
  } else if (d.anio_original !== undefined && filas.length) {
    i = filas.find(j => anioDe(j) === String(d.anio_original).trim());
    if (i === undefined) throw new Error('No se encontró la plantación a modificar: actualizá el listado');
  } else if (d.anio_plantacion === undefined) {
    i = vigente; if (i !== undefined) o.anio_plantacion = T.vals[i][IA];
  } else {
    i = filas.find(j => anioDe(j) === String(o.anio_plantacion));
    if (i === undefined && filas.length === 1 && anioDe(filas[0]) === '') i = filas[0];
  }
  if (i !== undefined && String(o.anio_plantacion) !== anioDe(i) && filas.some(j => j !== i && anioDe(j) === String(o.anio_plantacion)))
    throw new Error(`Ya existe la plantación ${o.anio_plantacion || 'sin año'} de ${o.finca} / ${o.lote}`);
  const prev = i === undefined ? null : obj_(T, i);
  if (prev) { o.finca = prev.finca; o.lote = prev.lote; }   // finca y lote no se renombran (evita huérfanos)
  if (d.seleccion === undefined) o.seleccion = prev ? prev.seleccion : '';   // app vieja / CSV sin la columna: se conserva
  if (d.cultivo === undefined) o.cultivo = prev ? cultivoNorm_(prev.cultivo) : '';   // app vieja / CSV sin la columna: se conserva
  o.actualizado_por = p.usuario; o.fecha_actualizacion = new Date();
  const k = keyLote_(o.finca, o.lote, o.anio_plantacion);
  if (prev) {
    const d2 = diff_(prev, o, INPUT.Lotes);
    if (!Object.keys(d2).length) return 'sin cambios';
    const row = fila_(T, o);
    T.idx.delete(T.kf(T.vals[i])); T.vals[i] = row; T.idx.set(k, i);
    const base = T.vals.length - T.nuevos.length;
    if (i < base) T.sh.getRange(i + 2, 1, 1, row.length).setValues([row]); else T.nuevos[i - base] = row;
    aud_(p, accion + '_MOD', SH.LOT, k, o.finca, 'OK', d2); return 'mod';
  }
  guardar_(T, o); aud_(p, accion + (filas.length ? '_REPLANTE' : '_ALTA'), SH.LOT, k, o.finca, 'OK', o); return 'alta';
}

/* Lotes vigentes (plantación vigente de cada cuartel) de todas las fincas: lectura para todos los roles */
function aLotesVigentes_(p) {
  const out = [];
  lotesHist_().forEach(arr => {
    const o = arr[arr.length - 1];
    if (!ve_(p, o.finca)) return;
    out.push({ finca: String(o.finca), lote: String(o.lote), variedad: String(o.variedad), seleccion: String(o.seleccion || ''),
      anio_plantacion: String(o.anio_plantacion || ''), superficie_ha: o.superficie_ha, activo: up_(o.activo) === 'NO' ? 'NO' : 'SI',
      puede: p.rol !== 'LABORATORIO' && puede_(p, o.finca), empresa: empresaDe_(o.finca), cultivo: cultivoDe_(o),
      portainjerto: String(o.portainjerto || ''), dist_hileras_m: o.dist_hileras_m, dist_plantas_m: o.dist_plantas_m });   // ficha varietal (v2.28)
  });
  out.sort((a, b) => key_(a.finca, a.lote).localeCompare(key_(b.finca, b.lote)));
  return { lotes: out };
}

/* Inactivar un cuartel (su plantación vigente) desde Consulta: usuarios sobre sus fincas, con motivo. Reactivar: solo admin (Admin › Lotes). */
function aLoteInactivar_(p, b) {
  const motivo = String(b.motivo || '').trim();
  if (!motivo) throw new Error('Indicá el motivo');
  const arr = lotesHist_().get(key_(b.finca, b.lote));
  if (!arr) throw new Error(`Lote inexistente: ${b.finca} / ${b.lote}`);
  const o = Object.assign({}, arr[arr.length - 1]);
  if (!puede_(p, o.finca)) { aud_(p, 'DENEGADO', SH.LOT, key_(o.finca, o.lote), o.finca, 'ERROR', { action: 'lote_inactivar' }); throw new Error('Sin permiso sobre la finca ' + o.finca); }
  if (up_(o.activo) === 'NO') return { resultado: 'sin cambios' };
  const T = tabla_(SH.LOT), k = keyLote_(o.finca, o.lote, o.anio_plantacion), i = T.idx.get(k);
  o.activo = 'NO'; o.actualizado_por = p.usuario; o.fecha_actualizacion = new Date();
  const row = fila_(T, o); T.vals[i] = row; T.sh.getRange(i + 2, 1, 1, row.length).setValues([row]);
  aud_(p, 'LOTE_INACTIVAR', SH.LOT, k, o.finca, 'OK', { motivo, plantacion: o.anio_plantacion || 'sin año', variedad: o.variedad });
  return { resultado: 'inactivado' };
}

/* Reactivar un cuartel (plantación vigente): solo admin */
function aLoteActivar_(p, b) {
  const arr = lotesHist_().get(key_(b.finca, b.lote));
  if (!arr) throw new Error(`Lote inexistente: ${b.finca} / ${b.lote}`);
  const o = Object.assign({}, arr[arr.length - 1]);
  if (up_(o.activo) !== 'NO') return { resultado: 'sin cambios' };
  const T = tabla_(SH.LOT), k = keyLote_(o.finca, o.lote, o.anio_plantacion), i = T.idx.get(k);
  o.activo = 'SI'; o.actualizado_por = p.usuario; o.fecha_actualizacion = new Date();
  const row = fila_(T, o); T.vals[i] = row; T.sh.getRange(i + 2, 1, 1, row.length).setValues([row]);
  aud_(p, 'LOTE_REACTIVAR', SH.LOT, k, o.finca, 'OK', { plantacion: o.anio_plantacion || 'sin año', variedad: o.variedad });
  return { resultado: 'reactivado' };
}

function aLoteGuardar_(p, b) {
  const T = tabla_(SH.LOT);
  const r = upsertLote_(p, T, b.lote || {}, 'LOTE');
  flush_(T);
  if (r !== 'sin cambios') recalcPlantaciones_();
  return { resultado: r };
}

/* =================================================================== ADMIN: USUARIOS */
function aUsuariosListar_() {
  const T = tabla_(SH.USR);
  return { usuarios: T.vals.map((r, i) => obj_(T, i)).filter(o => o.usuario !== '').map(o => ({
    usuario: o.usuario, nombre: o.nombre, rol: o.rol, fincas: o.fincas, activo: o.activo, empresa: String(o.empresa || ''),
    bloqueado: Number(o.intentos_fallidos || 0) >= CONFIG.MAX_INTENTOS, ultimo_acceso: fmtOut_('ultimo_acceso', o.ultimo_acceso),
    version_app: String(o.version_app || ''), ultima_sync: fmtOut_('ultima_sync', o.ultima_sync) })), version_min: CONFIG.VERSION_MIN, empresas: empresas_(), roles: ROLES };
}

function aUsuarioGuardar_(p, b) {
  const d = b.usuario || {};
  const T = tabla_(SH.USR);
  const id = String(d.usuario || '').trim().toLowerCase();
  if (!/^[a-z0-9._-]{3,30}$/.test(id)) throw new Error('Usuario: 3-30 caracteres (a-z, 0-9, . _ -)');
  const prev = T.idx.has(id) ? obj_(T, T.idx.get(id)) : null;
  const o = prev ? Object.assign({}, prev) : { usuario: id, intentos_fallidos: 0 };
  o.nombre = String(d.nombre || '').trim(); if (!o.nombre) throw new Error('Nombre obligatorio');
  o.rol = rolDe_(d.rol);
  o.fincas = o.rol === 'CONSULTA' ? '' : String(d.fincas || '').split(/[,;]/).map(s => s.trim()).filter(Boolean).join(', ');
  if (['USUARIO', 'LABORATORIO'].includes(o.rol) && !o.fincas) throw new Error('Asignar al menos una finca');
  // empresa: obligatoria para USUARIO (el admin es general); sus fincas tienen que ser de esa empresa
  // (app anterior sin el campo: conserva la que tenía o, si hay una sola empresa, usa esa)
  o.empresa = o.rol === 'ADMIN' ? '' : String(d.empresa === undefined || d.empresa === '' ? (o.empresa || (empresas_().length === 1 ? empresas_()[0] : '')) : d.empresa).trim();
  if (o.rol !== 'ADMIN' && fincas_()) {
    if (!o.empresa) throw new Error('Indicá la empresa del usuario');
    if (!empresas_().includes(o.empresa)) throw new Error(`Empresa inexistente: ${o.empresa} (cargá primero una finca de esa empresa en Admin › Fincas)`);
    const ajenas = o.fincas.split(',').map(s => s.trim()).filter(f => f && f !== '*' && empresaDe_(f) !== o.empresa);
    if (ajenas.length) throw new Error(`Estas fincas no son de ${o.empresa}: ${ajenas.join(', ')}`);
  }
  o.activo = up_(d.activo) === 'NO' ? 'NO' : 'SI';
  if (d.pin) { validaPin_(d.pin); o.sal = Utilities.getUuid(); o.pin_hash = hash_(o.sal + d.pin); }
  else if (!prev) throw new Error('PIN obligatorio para usuario nuevo');
  if (d.desbloquear || d.pin) o.intentos_fallidos = 0;
  o.actualizado_por = p.usuario; o.fecha_actualizacion = new Date();

  // no dejar el sistema sin administrador activo
  const admins = T.vals.map((r, i) => obj_(T, i)).filter(u => u.usuario !== id && up_(u.rol) === 'ADMIN' && u.activo === 'SI').length;
  if (!(o.rol === 'ADMIN' && o.activo === 'SI') && admins === 0) throw new Error('Debe quedar al menos un administrador activo');

  const det = prev ? diff_(prev, o, ['nombre', 'rol', 'fincas', 'activo', 'intentos_fallidos', 'empresa']) : { nombre: o.nombre, rol: o.rol, fincas: o.fincas, activo: o.activo, empresa: o.empresa };
  if (d.pin) det.pin = 'reseteado';
  guardar_(T, o); flush_(T);
  aud_(p, prev ? 'USUARIO_MOD' : 'USUARIO_ALTA', SH.USR, id, '', 'OK', det);
  return {};
}

/* =================================================================== ADMIN: FINCAS / EMPRESAS */
function aFincasListar_() {
  if (!fincas_()) throw new Error('Falta la hoja Fincas: ejecutá setup() en Apps Script');
  const T = tabla_(SH.FIN);
  return { fincas: T.vals.map((r, i) => obj_(T, i)).filter(o => o.finca !== '').map(o => { const r = {}; T.h.forEach(c => r[c] = fmtOut_(c, o[c])); return r; })
    .sort((a, b) => String(a.empresa).localeCompare(String(b.empresa)) || up_(a.finca).localeCompare(up_(b.finca))), empresas: empresas_(),
    cosechas: cosechasListar_(), inicio_defecto: CONFIG.INICIO_COSECHA, cultivo_defecto: CONFIG.CULTIVO_DEFECTO };
}
function aFincaGuardar_(p, b) {
  if (!fincas_()) throw new Error('Falta la hoja Fincas: ejecutá setup() en Apps Script');
  const d = b.finca || {}, T = tabla_(SH.FIN);
  const finca = String(d.finca || '').trim(), empresa = String(d.empresa || '').trim();
  if (!finca) throw new Error('Código de finca obligatorio');
  if (!empresa) throw new Error('Empresa obligatoria');
  const prev = T.idx.has(up_(finca)) ? obj_(T, T.idx.get(up_(finca))) : null;
  const o = { finca: prev ? prev.finca : finca, empresa, nombre: String(d.nombre || '').trim(), activo: up_(d.activo) === 'NO' ? 'NO' : 'SI',
    actualizado_por: p.usuario, fecha_actualizacion: new Date() };
  if (prev) {
    const det = diff_(prev, o, ['empresa', 'nombre', 'activo']);
    if (!Object.keys(det).length) return { resultado: 'sin cambios' };
    guardar_(T, o); aud_(p, 'FINCA_MOD', SH.FIN, o.finca, o.finca, 'OK', det);
  } else { guardar_(T, o); aud_(p, 'FINCA_ALTA', SH.FIN, o.finca, o.finca, 'OK', { empresa, nombre: o.nombre }); }
  flush_(T); FIN_CACHE = undefined;
  return { resultado: prev ? 'mod' : 'alta' };
}

/* =================================================================== COSECHAS (temporadas)
   La cosecha va desde el inicio (día/mes) hasta el día anterior del año siguiente. El inicio se define por
   finca + cultivo en la hoja Cosechas; sin fila → CONFIG.INICIO_COSECHA. Cultivo del cuartel: columna cultivo de
   Lotes (vacío = CONFIG.CULTIVO_DEFECTO). Sin hoja Cosechas (setup sin correr) todo usa el inicio por defecto. */
const cultivoNorm_ = c => String(c == null ? '' : c).trim().replace(/\s+/g, ' ');   // se guarda como lo escribe el administrador
/* Clave finca + cultivo: sin distinguir mayúsculas ni acentos ('Maíz' = 'maiz') */
const keyCos_ = (f, c) => up_(f) + '|' + sinAcento_(cultivoNorm_(c) || CONFIG.CULTIVO_DEFECTO);
const cultivoDe_ = lote => cultivoNorm_(lote && lote.cultivo) || CONFIG.CULTIVO_DEFECTO;
/* '1/7', '01/07' o una fecha de la planilla → 'DD/MM' (null si no es válido) */
function diaMes_(v) {
  if (isDate_(v)) return Utilities.formatDate(v, CONFIG.TZ, 'dd/MM');
  const m = String(v == null ? '' : v).trim().match(/^(\d{1,2})[\/\-.](\d{1,2})$/);
  if (!m) return null;
  const d = Number(m[1]), mes = Number(m[2]), max = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mes - 1];
  if (!max || d < 1 || d > max) return null;
  return String(d).padStart(2, '0') + '/' + String(mes).padStart(2, '0');
}
let COS_CACHE;
function cosechas_() {
  if (COS_CACHE !== undefined) return COS_CACHE;
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.COS)) return (COS_CACHE = new Map());
  const T = tabla_(SH.COS), m = new Map();
  T.vals.forEach((r, i) => { const o = obj_(T, i), dm = diaMes_(o.inicio); if (o.finca !== '' && dm) m.set(keyCos_(o.finca, o.cultivo), dm); });
  return (COS_CACHE = m);
}
const inicioCosecha_ = (finca, cultivo) => cosechas_().get(keyCos_(finca, cultivo)) || CONFIG.INICIO_COSECHA;
/* Fecha de inicio de la cosecha en curso (hoy) para una finca + cultivo */
const INI_COS = {};
function inicioCosechaActual_(finca, cultivo) {
  const dm = inicioCosecha_(finca, cultivo);
  if (INI_COS[dm]) return INI_COS[dm];
  const hoy = Utilities.formatDate(new Date(), CONFIG.TZ, 'yyyy-MM-dd').split('-').map(Number);
  const [d, m] = dm.split('/').map(Number);
  const y = (hoy[1] > m || (hoy[1] === m && hoy[2] >= d)) ? hoy[0] : hoy[0] - 1;
  return (INI_COS[dm] = fecha_(`${y}-${m}-${d}`));
}
function cosechasListar_() {
  const vistos = new Set(), out = [];
  cosechas_().forEach((ini, k) => vistos.add(k));
  if (SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.COS)) {
    const T = tabla_(SH.COS);
    T.vals.forEach((r, i) => { const o = obj_(T, i); if (o.finca !== '') out.push({ finca: String(o.finca), cultivo: cultivoNorm_(o.cultivo) || CONFIG.CULTIVO_DEFECTO, inicio: diaMes_(o.inicio) || String(o.inicio), definido: 'SI' }); });
  }
  // combinaciones finca + cultivo que existen en Lotes y no tienen fila: usan el inicio por defecto
  lotesHist_().forEach(arr => {
    const o = arr[arr.length - 1], c = cultivoDe_(o), k = keyCos_(o.finca, c);
    if (!vistos.has(k)) { vistos.add(k); out.push({ finca: String(o.finca), cultivo: c, inicio: CONFIG.INICIO_COSECHA, definido: 'NO (por defecto)' }); }
  });
  return out.sort((a, b) => up_(a.finca).localeCompare(up_(b.finca)) || up_(a.cultivo).localeCompare(up_(b.cultivo)));
}
function aCosechaGuardar_(p, b) {
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.COS)) throw new Error('Falta la hoja Cosechas: ejecutá setup() en Apps Script');
  const d = b.cosecha || {}, finca = String(d.finca || '').trim(), cultivo = cultivoNorm_(d.cultivo) || CONFIG.CULTIVO_DEFECTO, inicio = diaMes_(d.inicio);
  if (!finca) throw new Error('Finca obligatoria');
  if (!inicio) throw new Error('Inicio inválido: escribilo como día/mes, por ejemplo 01/07');
  const T = tabla_(SH.COS), k = keyCos_(finca, cultivo);
  const prev = T.idx.has(k) ? obj_(T, T.idx.get(k)) : null;
  const o = { finca: prev ? prev.finca : finca, cultivo, inicio, actualizado_por: p.usuario, fecha_actualizacion: new Date() };
  if (prev) {
    if (diaMes_(prev.inicio) === inicio && String(prev.cultivo) === cultivo) return { resultado: 'sin cambios' };
    guardar_(T, o); aud_(p, 'COSECHA_MOD', SH.COS, k, o.finca, 'OK', { cultivo, inicio: [diaMes_(prev.inicio) || String(prev.inicio), inicio] });
  } else { guardar_(T, o); aud_(p, 'COSECHA_ALTA', SH.COS, k, o.finca, 'OK', { cultivo, inicio }); }
  flush_(T); COS_CACHE = undefined;
  return { resultado: prev ? 'mod' : 'alta' };
}

/* =================================================================== POLÍGONOS (mapa de Consulta)
   Hoja Poligonos: una fila por cuartel (finca, lote, geometría GeoJSON en texto, WGS84). Se cargan por finca desde
   Consulta (admin o usuario con la finca habilitada): cada carga reemplaza los polígonos de esa finca. */
const MAX_GEOM = 45000;   // caracteres por celda (límite de Sheets: 50000)
function aPoligonos_(p, b) {
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.POL)) return { poligonos: [] };
  const T = tabla_(SH.POL), finca = String(b.finca || '').trim(), out = [];
  T.vals.forEach((r, i) => {
    const o = obj_(T, i);
    if (o.finca === '' || (finca && up_(o.finca) !== up_(finca)) || !ve_(p, o.finca)) return;
    out.push({ finca: String(o.finca), lote: String(o.lote), geometria: String(o.geometria), fecha: fmtOut_('fecha_actualizacion', o.fecha_actualizacion) });
  });
  return { poligonos: out };
}
/* Carga desde Admin (solo admin). b.items: [{empresa, finca, lote, geometria}] (geometría GeoJSON WGS84, un cuartel por item).
   Todo o nada: si un item no coincide con Lotes / Fincas no se guarda ninguno. Merge: cada cuartel cargado reemplaza
   su polígono anterior; los demás cuarteles quedan como estaban. */
function aPoligonosGuardar_(p, b) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss.getSheetByName(SH.POL)) throw new Error('Falta la hoja Poligonos: ejecutá setup() en Apps Script');
  const items = Array.isArray(b.items) ? b.items : [];
  if (!items.length) throw new Error('El archivo no tiene polígonos para cargar');
  const lotes = lotesHist_(), ahora = new Date(), nuevas = new Map(), errores = [];
  items.forEach((it, n) => {
    const ref = `${it.finca || '?'} / ${it.lote || '?'}`;
    const arr = lotes.get(key_(it.finca, it.lote));
    if (!arr) { errores.push(`${ref}: cuartel inexistente en Lotes`); return; }
    const emp = empresaDe_(arr[0].finca);
    if (String(it.empresa || '').trim() !== emp) { errores.push(`${ref}: empresa "${it.empresa || ''}" no coincide (es "${emp}")`); return; }
    const g = typeof it.geometria === 'string' ? it.geometria : JSON.stringify(it.geometria);
    let geo; try { geo = JSON.parse(g); } catch (e) { errores.push(`${ref}: geometría inválida`); return; }
    if (!geo || !/^(Multi)?Polygon$/.test(geo.type)) { errores.push(`${ref}: no es un polígono`); return; }
    if (g.length > MAX_GEOM) { errores.push(`${ref}: polígono demasiado detallado (simplificalo en QGIS)`); return; }
    const k = key_(arr[0].finca, arr[0].lote);
    if (nuevas.has(k)) { errores.push(`${ref}: repetido en el archivo`); return; }
    nuevas.set(k, [arr[0].finca, String(arr[0].lote), g, p.usuario, ahora]);
  });
  if (errores.length) { aud_(p, 'POLIGONOS_CARGA', SH.POL, '', '', 'ERROR', { errores: errores.slice(0, 20), archivo: String(b.archivo || '') }); throw new Error('No se cargó nada. ' + errores.slice(0, 10).join(' · ') + (errores.length > 10 ? ` · y ${errores.length - 10} más` : '')); }
  const sh = ss.getSheetByName(SH.POL), h = HDR.Poligonos, n = sh.getLastRow() - 1;
  const viejas = (n > 0 ? sh.getRange(2, 1, n, h.length).getValues() : []).filter(r => r[0] !== '' && !nuevas.has(key_(r[0], r[1])));
  const todas = viejas.concat([...nuevas.values()]), filas = Math.max(n, todas.length);
  if (filas > 0) sh.getRange(2, 1, filas, h.length).setValues(todas.concat(Array.from({ length: filas - todas.length }, () => h.map(() => ''))));
  const fincas = [...new Set([...nuevas.values()].map(r => r[0]))];
  aud_(p, 'POLIGONOS_CARGA', SH.POL, '', fincas.join(', '), 'OK', { cuarteles: nuevas.size, archivo: String(b.archivo || '') });
  return { guardados: nuevas.size, fincas };
}

/* =================================================================== PRONÓSTICO DE COSECHA (v2.34; correcciones e historial v2.45)
   Hoja Pronosticos: cada carga por Excel (origen IMPORTACION) y cada corrección en la app (origen CORRECCION) agrega una fila; nada se
   pisa: las filas de un cuartel son su historial. Rige la más nueva de la cosecha en curso (fecha_pronostico ≥ inicio de la cosecha de su
   finca + cultivo; desempate por fecha de carga). Carga y corrección: ADMIN todas las fincas; USUARIO solo sus fincas habilitadas (puede_).
   En la carga, las filas de otras fincas o de cuarteles inexistentes se rechazan y se informan, las demás se guardan. CONSULTA solo lee. */
/* Por cuartel (finca|lote): sus versiones de la cosecha en curso, de la más nueva (la vigente) a la más vieja */
function pronHist_(T, lotes, filtro) {
  const m = new Map();
  T.vals.forEach((r, i) => {
    const o = obj_(T, i);
    if (o.finca === '' || !filtro(o.finca) || !isDate_(o.fecha_pronostico)) return;
    const k = key_(o.finca, o.lote), arr = lotes.get(k); if (!arr) return;
    const vig = arr[arr.length - 1];
    if (o.fecha_pronostico.getTime() < inicioCosechaActual_(vig.finca, cultivoDe_(vig)).getTime()) return;   // de cosechas anteriores
    const tc = isDate_(o.fecha_carga) ? o.fecha_carga.getTime() : 0;
    // un pronóstico con fecha futura rige desde el día en que se cargó: si no, taparía las correcciones posteriores
    const tp = tc && o.fecha_pronostico.getTime() > tc ? fecha_(Utilities.formatDate(o.fecha_carga, CONFIG.TZ, 'yyyy-MM-dd')).getTime() : o.fecha_pronostico.getTime();
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(Object.assign(o, { finca: vig.finca, lote: String(vig.lote), _o: [tp, tc, i] }));
  });
  m.forEach(a => a.sort((x, y) => y._o[0] - x._o[0] || y._o[1] - x._o[1] || y._o[2] - x._o[2]));
  return m;
}
/* Lista de calidades de cada empresa: todas las que aparecen en sus pronósticos, sin repetir por mayúsculas, acentos o espacios
   (queda la primera forma en que se escribió). canon() devuelve la forma de la lista y, si es nueva, la agrega. */
const keyCal_ = c => sinAcento_(c).replace(/\s+/g, ' ');
function calidades_(T) {
  const m = new Map();
  const canon = (finca, cal) => {
    const c = textoLibre_(cal).replace(/\s+/g, ' ').trim(); if (!c) return '';
    const e = empresaDe_(finca); if (!m.has(e)) m.set(e, new Map());
    const l = m.get(e), k = keyCal_(c); if (!l.has(k)) l.set(k, c);
    return l.get(k);
  };
  T.vals.forEach((r, i) => { const o = obj_(T, i); if (o.finca !== '') canon(o.finca, o.calidad); });
  return { canon, lista: e => [...(m.get(e) || new Map()).values()].sort((a, b) => a.localeCompare(b)), empresas: () => [...m.keys()] };
}
/* Texto que escribe el usuario: la planilla no lo tiene que tomar como fórmula */
function textoLibre_(v) { return String(v == null ? '' : v).trim().replace(/^[=+]+\s*/, ''); }

function aPronosticos_(p, b) {
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.PRO)) return { pronosticos: [], calidades: {} };
  const T = tabla_(SH.PRO), C = calidades_(T), out = [], calidades = {};
  pronHist_(T, lotesHist_(), f => ve_(p, f)).forEach(h => {
    const o = h[0];
    out.push({ id: String(o.id), empresa: empresaDe_(o.finca), finca: String(o.finca), lote: String(o.lote), fecha_pronostico: fmtOut_('fecha_pronostico', o.fecha_pronostico),
      plantas_inventario: o.plantas_inventario, kg_totales: o.kg_totales, calidad: C.canon(o.finca, o.calidad), cargado_por: String(o.cargado_por || ''),
      fecha_carga: fmtOut_('fecha_carga', o.fecha_carga), versiones: h.length,
      historial: h.map(x => ({ fecha: fmtOut_('fecha_pronostico', x.fecha_pronostico), usuario: String(x.cargado_por || ''), kg_totales: x.kg_totales, calidad: C.canon(x.finca, x.calidad),
        observaciones: String(x.observaciones || ''), correccion: x.origen === 'CORRECCION' })) });
  });
  C.empresas().forEach(e => { if (p.rol === 'ADMIN' || !fincas_() || e === p.empresa) calidades[e] = C.lista(e); });
  return { pronosticos: out, calidades };
}
/* Corrección del pronóstico vigente (v2.45): solo kilos y calidad, con observaciones obligatorias (v2.47). Agrega una versión con fecha de hoy (hora de la
   planilla) a nombre de quien la hace; las plantas de inventario pasan igual. Sin pronóstico en la cosecha en curso, no: primero el Excel.
   b: {id (la versión que vio la app), data: {kg_totales, calidad, observaciones}} */
function aPronosticoModificar_(p, b) {
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.PRO)) throw new Error('Falta la hoja Pronosticos: ejecutá setup() en Apps Script');
  const T = tabla_(SH.PRO), id = String(b.id || ''), i = id ? T.idx.get(id) : undefined, d = b.data || {};
  if (i === undefined) throw new Error('Pronóstico inexistente: cancelá y volvé a abrirlo');
  const visto = obj_(T, i);
  if (!puede_(p, visto.finca)) { aud_(p, 'DENEGADO', SH.PRO, id, visto.finca, 'ERROR', { action: 'pronostico_modificar' }); throw new Error('Sin permiso sobre la finca ' + visto.finca); }
  const h = pronHist_(T, lotesHist_(), f => up_(f) === up_(visto.finca)).get(key_(visto.finca, visto.lote));
  if (!h) throw new Error('Este cuartel no tiene pronóstico para la cosecha en curso: primero cargalo con el Excel');
  const v = h[0];
  if (String(v.id) !== id) throw new Error(`${v.cargado_por || 'Otro usuario'} ya cambió este pronóstico: cancelá y volvé a abrirlo para ver el dato nuevo`);
  const C = calidades_(T), antes = C.canon(v.finca, v.calidad), nCal = C.lista(empresaDe_(v.finca)).length;
  const kg = num_(d.kg_totales), cal = C.canon(v.finca, String(d.calidad == null ? '' : d.calidad).slice(0, 60)), obs = textoLibre_(d.observaciones).slice(0, 500);
  if (Number.isNaN(kg) || kg < 0) throw new Error('kilos totales inválidos');
  if (kg === '' && v.kg_totales !== '') throw new Error('faltan los kilos totales');
  if (!cal && antes) throw new Error('falta la calidad');
  if (String(kg) === String(v.kg_totales) && cal === antes) return { resultado: 'sin cambios' };
  if (!obs) throw new Error('faltan las observaciones: escribí el motivo del ajuste');
  const ahora = new Date(), o = { id: Utilities.getUuid(), finca: v.finca, lote: v.lote, fecha_pronostico: fecha_(Utilities.formatDate(ahora, CONFIG.TZ, 'yyyy-MM-dd')),
    plantas_inventario: v.plantas_inventario, kg_totales: kg, calidad: cal, cargado_por: p.usuario, fecha_carga: ahora, archivo: '', observaciones: obs, origen: 'CORRECCION' };
  guardar_(T, o); flush_(T);
  aud_(p, 'PRONOSTICO_MOD', SH.PRO, o.id, o.finca, 'OK', { lote: o.lote, version_anterior: id, cambios: diff_(Object.assign({}, v, { calidad: antes }), o, ['kg_totales', 'calidad', 'fecha_pronostico']), observaciones: obs,
    calidad_nueva: C.lista(empresaDe_(v.finca)).length > nCal ? cal : undefined });
  return { resultado: 'modificado', id: o.id };
}
/* b.filas: [{finca, lote, fecha_pronostico, plantas_inventario, kg_totales, calidad, fila}] · b.archivo: nombre del archivo */
function aPronosticosGuardar_(p, b) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss.getSheetByName(SH.PRO)) throw new Error('Falta la hoja Pronosticos: ejecutá setup() en Apps Script');
  const filas = Array.isArray(b.filas) ? b.filas : [];
  if (!filas.length) throw new Error('El archivo no tiene pronósticos para cargar');
  const lotes = lotesHist_(), ahora = new Date(), vistos = new Set(), nuevas = [], rech = [], C = calidades_(tabla_(SH.PRO));
  filas.forEach((f, j) => {
    const ref = `Fila ${f.fila || j + 2} (${f.finca || '?'} / ${f.lote || '?'})`;
    try {
      const arr = lotes.get(key_(f.finca, f.lote));
      if (!arr) throw new Error('cuartel inexistente en Lotes');
      const vig = arr[arr.length - 1];
      if (!puede_(p, vig.finca)) throw new Error('finca fuera de tus fincas habilitadas');
      const fp = fecha_(f.fecha_pronostico);
      if (!fp) throw new Error('falta la fecha del pronóstico');
      const kg = num_(f.kg_totales), pl = num_(f.plantas_inventario);
      if (Number.isNaN(kg) || kg < 0) throw new Error('kilos totales inválidos');
      if (Number.isNaN(pl) || pl < 0 || (pl !== '' && Math.round(pl) !== pl)) throw new Error('plantas de inventario inválidas (número entero)');
      if (kg === '' && pl === '' && !textoLibre_(f.calidad)) throw new Error('sin datos: completá kilos, plantas o calidad');
      const k = key_(vig.finca, vig.lote);
      if (vistos.has(k)) throw new Error('cuartel repetido en el archivo');
      vistos.add(k);
      nuevas.push([Utilities.getUuid(), vig.finca, String(vig.lote), fp, pl, kg, C.canon(vig.finca, f.calidad), p.usuario, ahora, String(b.archivo || '').slice(0, 200), '', 'IMPORTACION']);
    } catch (e) { rech.push(`${ref}: ${String(e.message || e)}`); }
  });
  if (!nuevas.length) {
    aud_(p, 'PRONOSTICO_CARGA', SH.PRO, '', '', 'ERROR', { rechazadas: rech.slice(0, 30), archivo: String(b.archivo || '') });
    throw new Error('No se cargó nada. ' + rech.slice(0, 10).join(' · ') + (rech.length > 10 ? ` · y ${rech.length - 10} más` : ''));
  }
  const sh = ss.getSheetByName(SH.PRO);
  sh.getRange(sh.getLastRow() + 1, 1, nuevas.length, HDR.Pronosticos.length).setValues(nuevas);
  const fincas = [...new Set(nuevas.map(r => r[1]))];
  aud_(p, 'PRONOSTICO_CARGA', SH.PRO, '', fincas.join(', '), rech.length ? 'PARCIAL' : 'OK', { guardados: nuevas.length, rechazadas: rech.slice(0, 30), archivo: String(b.archivo || '') });
  return { guardados: nuevas.length, rechazadas: rech, fincas };
}

/* =================================================================== CONVERSIÓN °BRIX → °BAUMÉ / ALCOHOL (v2.39)
   Una tabla por empresa + cultivo (cultivo sin mayúsculas ni acentos). La sube un USUARIO para SU empresa o el ADMIN para la que elija.
   Cada carga agrega filas con el mismo código de carga (historial); rige la última. Lectura: la empresa propia (ADMIN: todas). */
function aConversiones_(p) {
  if (!SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SH.CNV)) return { conversiones: [] };
  const T = tabla_(SH.CNV), ult = new Map();
  T.vals.forEach((r, i) => {
    const o = obj_(T, i); if (o.carga === '' || (p.rol !== 'ADMIN' && String(o.empresa) !== p.empresa)) return;
    const k = String(o.empresa) + '|' + sinAcento_(o.cultivo);
    if (!ult.has(k) || ult.get(k).carga !== o.carga) ult.set(k, { carga: o.carga, empresa: String(o.empresa), cultivo: String(o.cultivo),
      cargado_por: String(o.cargado_por), fecha_carga: fmtOut_('fecha_carga', o.fecha_carga), archivo: String(o.archivo || ''), puntos: [] });
    const v = numsEqu_(o, ['brix', 'baume', 'alcohol']);
    ult.get(k).puntos.push([v.brix, v.baume, v.alcohol]);
  });
  ult.forEach(t => t.puntos.sort((a, b) => a[0] - b[0]));
  return { conversiones: [...ult.values()] };
}
/* b: {empresa (solo admin), cultivo, filas: [{fila, brix, baume, alcohol}], archivo}. Todo o nada. */
function aConversionesGuardar_(p, b) {
  const ss = SpreadsheetApp.getActiveSpreadsheet(), sh = ss.getSheetByName(SH.CNV);
  if (!sh) throw new Error('Falta la hoja Conversiones: ejecutá setup() en Apps Script');
  const empresa = p.rol === 'ADMIN' ? String(b.empresa || '').trim() : p.empresa;
  if (!empresa || !empresas_().includes(empresa)) throw new Error('Empresa inválida: ' + (empresa || '(vacía)'));
  let cultivo = '';
  lotesHist_().forEach(arr => arr.forEach(l => { if (!cultivo && empresaDe_(l.finca) === empresa && sinAcento_(cultivoDe_(l)) === sinAcento_(b.cultivo || '')) cultivo = cultivoDe_(l); }));
  if (!cultivo) throw new Error(`La empresa ${empresa} no tiene cuarteles con el cultivo "${b.cultivo || ''}"`);
  const carga = Utilities.getUuid(), ahora = new Date(), vistos = new Set(), archivo = String(b.archivo || '').slice(0, 200);
  const nuevas = (Array.isArray(b.filas) ? b.filas : []).map((f, j) => {
    const ref = `Fila ${f.fila || j + 2}: `, [bx, be, al] = ['brix', 'baume', 'alcohol'].map(k => num_(f[k]));
    if (bx === '' || Number.isNaN(bx) || bx < 0 || bx > 60) throw new Error(ref + 'Brix inválido');
    if ([be, al].some(x => Number.isNaN(x) || x < 0 || x > 60)) throw new Error(ref + 'Baumé o alcohol inválido');
    if (be === '' && al === '') throw new Error(ref + 'falta Baumé o alcohol');
    if (vistos.has(bx)) throw new Error(ref + `Brix ${bx} repetido`);
    vistos.add(bx);
    return [carga, empresa, cultivo, bx, be, al, p.usuario, ahora, archivo];
  });
  if (nuevas.length < 2) throw new Error('La tabla necesita al menos 2 filas');
  if (nuevas.length > 1000) throw new Error('La tabla tiene más de 1000 filas');
  sh.getRange(sh.getLastRow() + 1, 1, nuevas.length, HDR.Conversiones.length).setValues(nuevas);
  aud_(p, 'CONVERSION_CARGA', SH.CNV, carga, '', 'OK', { empresa, cultivo, filas: nuevas.length, archivo });
  return { guardados: nuevas.length, empresa, cultivo };
}

/* =================================================================== ADMIN: IMPORTACIÓN */
/** b.tabla: Fenologia|Equilibrio|Raleo|Madurez|Lotes · b.filas: [{encabezado: valor}] (máx. ~500 por llamada) · b.inicio: nº de fila inicial (para mensajes) */
function aImportar_(p, b) {
  const tabla = b.tabla, filas = b.filas || [], ini = Number(b.inicio || 2);
  if (![SH.FEN, SH.EQU, SH.RAL, SH.MAD, SH.LOT].includes(tabla)) throw new Error('Tabla no importable');
  let altas = 0, mods = 0, sinCambio = 0; const errores = [];

  if (tabla === SH.LOT) {
    const T = tabla_(SH.LOT);
    filas.forEach((f, j) => {
      try { const r = upsertLote_(p, T, f, 'IMPORT_LOTE'); r === 'alta' ? altas++ : r === 'mod' ? mods++ : sinCambio++; }
      catch (e) { errores.push({ fila: ini + j, error: String(e.message || e) }); }
    });
    flush_(T);
    if (altas || mods) recalcPlantaciones_();
  } else {
    const T = tabla_(tabla), lotes = lotesHist_();
    filas.forEach((f, j) => {
      try {
        const rec = normRec_(tabla, f, lotes);
        rec.id = String(f.id || Utilities.getUuid());
        const prev = T.idx.has(rec.id) ? obj_(T, T.idx.get(rec.id)) : null;
        const ahora = new Date();
        if (!rec.fecha_hora_registro) rec.fecha_hora_registro = prev ? prev.fecha_hora_registro : ahora;
        rec.relevador = rec.relevador || (prev ? prev.relevador : p.nombre);
        if (prev) {
          Object.assign(rec, { creado_por: prev.creado_por, origen: prev.origen, recibido_servidor: prev.recibido_servidor,
            estado: prev.estado || 'ACTIVO', modificado_por: p.usuario, fecha_modificacion: ahora });
          const d = diff_(prev, rec, T.h.filter(c => !['modificado_por', 'fecha_modificacion'].includes(c)));
          if (!Object.keys(d).length) { sinCambio++; return; }
          guardar_(T, rec); mods++;
          aud_(p, 'IMPORT_MOD', tabla, rec.id, rec.finca, 'OK', d);
        } else {
          Object.assign(rec, { creado_por: p.usuario, origen: 'IMPORTACION', estado: 'ACTIVO', recibido_servidor: ahora });
          guardar_(T, rec); altas++;
          aud_(p, 'IMPORT_ALTA', tabla, rec.id, rec.finca, 'OK', '');
        }
      } catch (e) { errores.push({ fila: ini + j, error: String(e.message || e) }); }
    });
    flush_(T);
  }
  aud_(p, 'IMPORTACION', tabla, '', '', errores.length ? 'PARCIAL' : 'OK',
    { filas: filas.length, altas, mods, sinCambio, errores: errores.length, archivo: b.archivo || '' });
  return { altas, mods, sinCambio, errores };
}

/* =================================================================== ADMIN: AUDITORÍA */
function aAuditoria_(p, b) {
  const T = tabla_(SH.AUD), f = b.filtros || {}, out = [];
  for (let i = T.vals.length - 1; i >= 0 && out.length < 300; i--) {
    const o = obj_(T, i);
    if (f.usuario && String(o.usuario).toLowerCase() !== String(f.usuario).toLowerCase()) continue;
    if (f.accion && !String(o.accion).includes(up_(f.accion))) continue;
    const r = {}; T.h.forEach(c => r[c] = fmtOut_(c, o[c])); out.push(r);
  }
  return { auditoria: out };
}
