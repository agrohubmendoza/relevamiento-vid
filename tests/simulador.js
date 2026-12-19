// Simulador local de la app completa: backend Apps Script en memoria + app estática.
// Uso:  node tests/simulador.js [puerto]   (desde la raíz del repo)
// - Ejecuta servidor/Code.gs con un SpreadsheetApp simulado (setup() incluido; admin PIN = el de CONFIG).
//   Hay DOS servidores independientes: "real" en /exec y "de prueba" en /exec-pruebas.
// - Sirve la app imitando Cloudflare Pages (/index.html -> 308 /, rutas desconocidas -> index.html)
// - Al servir index.html: http://localhost:<puerto> hace de app REAL (relevamiento-vid.agrohub-mendoza.workers.dev) y usa /exec;
//   http://127.0.0.1:<puerto> hace de PREVIEW (relevamiento-vid-pruebas.agrohub-mendoza.workers.dev) y usa /exec-pruebas.
// - Para las pruebas de actualización:
//     GET /__version?v=2.5   publica una "versión nueva" (cambia VERSION en index.html y sw.js servidos)
//     GET /__min?v=2.5       cambia CONFIG.VERSION_MIN del servidor real
//     GET /__dump            hojas del servidor real (?pruebas para el de prueba)
const fs = require('fs'), http = require('http'), path = require('path'), crypto = require('crypto'), vm = require('vm');
const APP = path.resolve(__dirname, '..'), PORT = Number(process.argv[2] || 8790);

function mkSheet(name) {
  const data = []; let hidden = false;
  const sh = {
    name, data,
    getLastRow: () => { for (let i = data.length - 1; i >= 0; i--) if (data[i] && data[i].some(v => v !== '' && v != null)) return i + 1; return 0; },
    getMaxRows: () => 1000,
    getLastColumn: () => Math.max(0, ...data.map(r => r ? r.length : 0)),
    getRange(r, c, nr = 1, nc = 1) {
      if (typeof r === 'string') return { setFormula: f => { sh.formula = f; return this; } };
      return {
        getValues: () => Array.from({ length: nr }, (_, i) => Array.from({ length: nc }, (_, j) => { const row = data[r - 1 + i] || []; const v = row[c - 1 + j]; return v === undefined ? '' : v; })),
        setValues(v) {
          if (v.length !== nr || v.some(row => row.length !== nc)) throw new Error(`setValues: tamaño ${v.length}x${v[0] && v[0].length} distinto del rango ${nr}x${nc}`);
          v.forEach((row, i) => { data[r - 1 + i] = data[r - 1 + i] || []; row.forEach((x, j) => data[r - 1 + i][c - 1 + j] = x); }); return this;
        },
        clearContent() { for (let i = 0; i < nr; i++) if (data[r - 1 + i]) for (let j = 0; j < nc; j++) data[r - 1 + i][c - 1 + j] = ''; return this; },
        setFontWeight() { return this; }, setBackground() { return this; }, setNumberFormat() { return this; }, setFormula(f) { sh.formula = f; return this; }
      };
    },
    appendRow(row) { data[sh.getLastRow()] = row.slice(); },
    setFrozenRows() { }, clear() { }, hideSheet() { hidden = true; },
    getProtections: () => [], protect: () => ({ setDescription() { return this; }, removeEditors() { }, getEditors: () => [], canDomainEdit: () => false })
  };
  return sh;
}

function crearBackend(nombre = 'Relevamiento_Vid', extra = '', otras = {}) {
  const sheets = {}, id = crypto.randomUUID();
  const ss = { getName: () => nombre, getId: () => id, setSpreadsheetTimeZone() { }, getSheetByName: n => sheets[n] || null, insertSheet: n => (sheets[n] = mkSheet(n)) };
  const ctx = {
    SpreadsheetApp: { getActiveSpreadsheet: () => ss, openById: i => { if (!otras[i]) throw new Error('No existe la planilla ' + i); return otras[i]; }, ProtectionType: { SHEET: 1 }, flush() { } },
    LockService: { getScriptLock: () => ({ waitLock() { }, releaseLock() { } }) },
    ContentService: { createTextOutput: s => ({ s, setMimeType() { return this; } }), MimeType: { JSON: 1 } },
    Logger: { log() { } },
    Utilities: {
      getUuid: () => crypto.randomUUID(),
      computeDigest: (_, s) => [...crypto.createHash('sha256').update(s, 'utf8').digest()].map(b => b > 127 ? b - 256 : b),
      DigestAlgorithm: { SHA_256: 1 }, Charset: { UTF_8: 1 },
      parseDate: (s) => { const m = s.match(/^(\d+)-(\d+)-(\d+) (\d+):(\d+):(\d+)/); return new Date(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4] + 4, +m[5], +m[6])); },
      formatDate: (d, tz, f) => { const x = new Date(d.getTime() - 4 * 3600e3).toISOString(); return f === 'yyyy-MM-dd' ? x.slice(0, 10) : x.slice(0, 19).replace('T', ' '); }
    },
    console
  };
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(APP, 'servidor', 'Code.gs'), 'utf8') + '\n' + extra + '\n;this.setup=setup;this.doPost=doPost;this.SH=SH;this.CONFIG=CONFIG;', ctx);
  ctx.setup();
  ctx.sheets = sheets; ctx.ss = ss;
  return ctx;
}
if (require.main !== module) { module.exports = { crearBackend }; return; }
const backends = { '/exec': crearBackend(), '/exec-pruebas': crearBackend() };

let versionServida = null;   // null = la del código
const types = { '.png': 'image/png', '.html': 'text/html', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json' };
http.createServer((req, res) => {
  const [ruta, qs] = req.url.split('?'), q = new URLSearchParams(qs || '');
  if (backends[ruta]) {
    const be = backends[ruta];
    res.setHeader('Access-Control-Allow-Origin', '*');
    if (req.method === 'GET') { res.end(JSON.stringify({ ok: true })); return; }
    let b = ''; req.on('data', c => b += c); req.on('end', () => {
      const o = be.doPost({ postData: { contents: b } });
      res.setHeader('Content-Type', 'application/json'); res.end(o.s);
    });
    return;
  }
  if (ruta === '/__dump') { const be = backends[q.has('pruebas') ? '/exec-pruebas' : '/exec']; res.end(JSON.stringify(Object.fromEntries(Object.entries(be.sheets).map(([k, v]) => [k, v.data])))); return; }
  if (ruta === '/__version') { versionServida = q.get('v') || null; res.end('version ' + versionServida); return; }
  if (ruta === '/__min') { backends['/exec'].CONFIG.VERSION_MIN = q.get('v') || ''; res.end('min ' + q.get('v')); return; }
  if (ruta === '/index.html') { res.writeHead(308, { Location: '/' }); res.end(); return; }
  let p = path.join(APP, ruta === '/' ? 'index.html' : ruta);
  if (!p.startsWith(APP) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) p = path.join(APP, 'index.html');
  res.setHeader('Content-Type', types[path.extname(p)] || 'application/octet-stream');
  res.setHeader('Cache-Control', 'no-cache');
  let body = fs.readFileSync(p);
  if (p.endsWith('index.html')) {
    body = body.toString()
      .replace(/const API_URL_PROD = '[^']*';/, `const API_URL_PROD = 'http://localhost:${PORT}/exec';`)
      .replace(/const API_URL_PRUEBAS = '[^']*';/, `const API_URL_PRUEBAS = 'http://127.0.0.1:${PORT}/exec-pruebas';`)
      .replace(/const HOSTS_PROD = \[[^\]]*\];/, `const HOSTS_PROD = ['localhost'];`);
    if (versionServida) body = body.replace(/const VERSION = '[^']*';/, `const VERSION = '${versionServida}';`);
  }
  if (p.endsWith('sw.js') && versionServida) body = body.toString().replace(/const VERSION = '[^']*';/, `const VERSION = 'relev-vid-v${versionServida}';`);
  res.end(body);
}).listen(PORT, () => console.log(`Simulador listo: http://localhost:${PORT} (app real) · http://127.0.0.1:${PORT} (modo prueba)  (admin / PIN de CONFIG.ADMIN_PIN_INICIAL)`));
