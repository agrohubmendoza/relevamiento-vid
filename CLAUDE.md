# CLAUDE.md — Relevamiento Viñedo (Tarija)

Manual de mantenimiento para Claude. Leer completo antes de cualquier cambio.

## Qué es
App de campo (PWA, funciona sin señal) para relevar viñedos de alta gama en Tarija, Bolivia (fincas Santa Ana y Chaguaya, ~200 ha). Registra **fenología** (fases con fecha inicio/fin) y **mediciones de equilibrio** (invierno, prefloración, cosecha), con GPS y error horizontal automáticos. Los datos van a una planilla de Google Sheets.

- Responsable: Pablo Minatelli (ing. agrónomo, AgroHub Mendoza / Agricultural). Habla español rioplatense; nivel técnico en agronomía/SIG/Excel, **no** es programador: explicarle en pasos simples, sin jerga.
- Usuarios finales: relevadores de campo con celular Android/iPhone, a menudo sin señal.

## Arquitectura

| Parte | Dónde | Notas |
|---|---|---|
| App (HTML/CSS/JS puro, sin build ni dependencias) | Este repo, raíz: `index.html`, `sw.js`, `manifest.webmanifest`, `_headers`, `logo.png`, `logo-mark.png`, `icon-192.png`, `icon-512.png` | Un solo archivo de app (`index.html`) |
| Hosting | **Cloudflare Pages**, proyecto `relevamiento-vid`, cuenta Cloudflare de un tercero. Deploy automático en cada push a `main` | Preset None, sin build, salida `/` |
| Dominio | `https://campo.agricultural.ar` (zona `agricultural.ar` en esa cuenta Cloudflare) | También `relevamiento-vid.pages.dev` |
| Backend | Google Apps Script vinculado a la planilla (Web App, ejecuta como el dueño, acceso "Cualquier usuario"). Código: `servidor/Code.gs` | URL `/exec` = constante `API_URL` en `index.html` |
| Datos | Google Sheet del dueño: hojas `Fenologia`, `Equilibrio`, `Lotes`, `Usuarios`*, `Sesiones`*, `Auditoria`, `Resumen_Fenologia`, `Resumen_Equilibrio` (*ocultas) | Hojas protegidas; solo el script escribe |
| Soporte usuarios | WhatsApp +54 9 261 563-2844 (constante `WHATSAPP` en `index.html`) | |

**El repo es PÚBLICO** y Cloudflare publica la raíz completa: todo archivo del repo es visible en internet.

## Reglas obligatorias
1. **Nunca** subir secretos ni datos: PIN reales, planillas, CSV con datos, listas de usuarios, credenciales (`.clasprc.json`). En `servidor/Code.gs`, `ADMIN_PIN_INICIAL` queda en `'000000'`.
2. **Cada cambio de la app sube la versión en dos lugares**: `VERSION` en `sw.js` (`relev-vid-vX.Y`) y `VERSION` en `index.html` (+ el texto "Versión X.Y" de la pestaña Cuenta). Sin esto los celulares no se actualizan.
3. **Rutas absolutas desde la raíz** (`/sw.js`, `/logo.png`). Recursos nuevos que deban funcionar sin señal → agregarlos a `SHELL` en `sw.js`.
4. **No existe configuración de servidor en la app** (se eliminó "Avanzado" por decisión del responsable). El servidor solo se cambia editando `API_URL` en el código.
5. **Probar antes de publicar**: `node tests/simulador.js 8790 &` y `python tests/e2e.py` deben pasar. Si el cambio es visual, revisar capturas en 390 px de ancho.
6. Textos de la interfaz en **español rioplatense** (voseo: "Ingresá", "Tocá"), cortos y claros.
7. Commits en español, descriptivos, con versión al inicio (`v2.4: …`).
8. Si cambia algo que ve el relevador, avisar a Pablo que hay que actualizar el **Manual de uso** (Claude Docs, fuera del repo) y decirle qué sección.

## Cambios en el servidor (Apps Script)
No hay despliegue automático. Al modificar `servidor/Code.gs`:
1. Entregar a Pablo el archivo completo y pedirle: planilla › Extensiones › Apps Script › reemplazar todo › **volver a poner su PIN en `ADMIN_PIN_INICIAL` solo si es instalación nueva** › guardar.
2. Si cambiaron hojas/columnas/fórmulas: ejecutar `setup()` (es seguro repetirlo: no duplica admin ni borra datos).
3. **Implementar › Gestionar implementaciones › Editar (lápiz) › Versión: Nueva versión › Implementar.** Sin esto la URL `/exec` sigue con el código viejo. La URL no cambia.
4. Cambios de columnas: agregarlas **al final** de `HDR` para no desalinear datos existentes.

## Modelo de datos (resumen)
- Comunes: `id` (UUID), `fecha_hora_registro`, `relevador`, `finca`, `lote`, `variedad` (desde `Lotes`), `hilera`, `planta`, GPS (`lat`, `lon`, `error_h_m`, `altitud_m`, `fecha_hora_gps`), `observaciones`, `dispositivo`, `recibido_servidor`, `estado` (ACTIVO/BAJA), `origen` (APP/IMPORTACION), `creado_por`, `modificado_por`, `fecha_modificacion`.
- Fenologia: `fase` (Brotación, Floración, Cuaje, Envero, Cosecha, Caída de hojas), `fecha_inicio`, `fecha_fin`, `duracion_dias`.
- Equilibrio: `momento` (Invierno: mts_totales*, mts_cubiertos, pitones, yemas · Prefloración: brotes_totales, chupones, brotes_pitones, brotes_racimos, racimos_totales · Cosecha: racimos_totales, racimos_cosechados opc., peso_cosecha_kg), `unidad` (Claro = largo del claro; Planta = distancia entre plantas) + derivados calculados en servidor.
- Roles: `ADMIN` (todo) y `USUARIO` (alta/mod/baja solo en sus fincas; consulta de todas). Permisos validados **en el servidor**; toda gestión queda en `Auditoria`.
- Bajas lógicas (`estado = BAJA`), nunca borrado físico. Las modificaciones conservan fecha, GPS y autor originales.

## Flujo de trabajo
- `main` = producción (se publica sola en Cloudflare).
- Pendiente (acordado, no implementado): rama `pruebas` + planilla y Apps Script de prueba; la app elegiría el servidor según el dominio. No implementarlo sin confirmación de Pablo.

## Pruebas
- `tests/simulador.js`: ejecuta `servidor/Code.gs` con un SpreadsheetApp en memoria y sirve la app imitando Cloudflare Pages (308 de `/index.html`, fallback de subrutas). Reemplaza `API_URL` por el simulador al servir. Admin = `admin` / PIN de `ADMIN_PIN_INICIAL`.
- `tests/e2e.py`: Playwright. Cubre permisos en servidor, login, alta sin señal + sincronización, consulta, edición, baja, rutas, recursos y auditoría.

## Documentación
- `docs/SISTEMA.md`: instalación desde cero y operación (para Pablo).
- `docs/DEPLOY_CLOUDFLARE.md`: configuración de Cloudflare Pages y dominio.
