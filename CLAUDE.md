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
| Config. Cloudflare | `wrangler.jsonc` (`name: relevamiento-vid`, assets = raíz, SPA, `preview_urls`, `previews: {}`) + `.assetsignore` (no publica `servidor/`, `tests/`, `docs/`, `*.md`, `.git`) | Lo usan **las dos** apps. **No cambiar `name`** y **no aceptar** la PR automática de Cloudflare que propone `relevamiento-vid-pruebas`: rompería la real |
| Hosting | **Cloudflare Workers** (Workers Builds conectado a GitHub, *no* Pages), cuenta de un tercero, **dos Workers espejo del mismo repo**: `relevamiento-vid` = app REAL (rama de producción `main`, comando `npx wrangler deploy`) y `relevamiento-vid-pruebas` = app de PRUEBA (rama de producción `pruebas`, comando `npx wrangler deploy --name relevamiento-vid-pruebas`) en `https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` | El resultado de cada build aparece como check "Workers Builds: …" en el commit (`gh api repos/agrohubmendoza/relevamiento-vid/commits/<sha>/check-runs`) |
| Direcciones | App REAL: `https://relevamiento-vid.agrohub-mendoza.workers.dev` · App de PRUEBA: `https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` | **No hay dominio propio**: `campo.agricultural.ar` y `relevamiento-vid.pages.dev` nunca existieron (plan del inicio que quedó en la documentación vieja). GitHub Pages publica una copia vieja en `agrohubmendoza.github.io/relevamiento-vid/` que no se usa |
| Backend | Google Apps Script vinculado a la planilla (Web App, ejecuta como el dueño, acceso "Cualquier usuario"). Código: `servidor/Code.gs`. **Dos instalaciones con el mismo código**: planilla real y planilla `Relevamiento_Vid_PRUEBA` | En `index.html`: `API_URL_PROD` (real) y `API_URL_PRUEBAS` (prueba). La app elige según `location.hostname`: si está en `HOSTS_PROD` (`relevamiento-vid.agrohub-mendoza.workers.dev`) usa la real; cualquier otro dominio (previews) usa la de prueba y muestra la franja **MODO PRUEBA** |
| Datos | Google Sheet del dueño: hojas `Fenologia`, `Equilibrio`, `Lotes`, `Fincas`, `Cosechas`, `Usuarios`*, `Sesiones`*, `Auditoria`, `Resumen_Fenologia`, `Resumen_Equilibrio` (*ocultas) | Hojas protegidas; solo el script escribe |
| Soporte usuarios | WhatsApp +54 9 261 563-2844 (constante `WHATSAPP` en `index.html`) | |

**El repo es PÚBLICO** y Cloudflare publica la raíz completa: todo archivo del repo es visible en internet.

## Reglas obligatorias
1. **Nunca** subir secretos ni datos: PIN reales, planillas, CSV con datos, listas de usuarios, credenciales (`.clasprc.json`). En `servidor/Code.gs`, `ADMIN_PIN_INICIAL` queda en `'000000'`.
2. **`HOSTS_PROD`** debe contener todas las direcciones de producción (hoy solo `relevamiento-vid.agrohub-mendoza.workers.dev`; si algún día se conecta un dominio propio, agregarlo); toda otra dirección cae en MODO PRUEBA.
2b. **Cada cambio de la app sube la versión en dos lugares**: `VERSION` en `sw.js` (`relev-vid-vX.Y`) y `VERSION` en `index.html` (el texto "Versión X.Y" de Cuenta se completa solo). Sin esto los celulares no se actualizan: el cambio de `sw.js` es lo que dispara la actualización automática.
3. **Rutas absolutas desde la raíz** (`/sw.js`, `/logo.png`). Recursos nuevos que deban funcionar sin señal → agregarlos a `SHELL` en `sw.js`.
4. **No existe configuración de servidor en la app** (se eliminó "Avanzado" por decisión del responsable). El servidor solo se cambia editando `API_URL_PROD` / `API_URL_PRUEBAS` en el código. Nunca hacer que un dominio de preview use `API_URL_PROD`.
5. **Probar antes de publicar**: `node tests/simulador.js 8790 &` y `python tests/e2e.py` deben pasar. Si el cambio es visual, revisar capturas en 390 px de ancho.
6. Textos de la interfaz en **español rioplatense** (voseo: "Ingresá", "Tocá"), cortos y claros.
7. Commits en español, descriptivos, con versión al inicio (`v2.4: …`).
8. Si cambia algo que ve el relevador, avisar a Pablo que hay que actualizar el **Manual de uso** (Claude Docs, fuera del repo) y decirle qué sección.

## Cambios en el servidor (Apps Script)
No hay despliegue automático. Al modificar `servidor/Code.gs`:
0. **Primero en la planilla de PRUEBA** (`Relevamiento_Vid_PRUEBA`), probar con la preview, y recién después en la real (pasos 1–3 en cada una).
1. Entregar a Pablo el archivo completo y pedirle: planilla › Extensiones › Apps Script › reemplazar todo › **volver a poner su PIN en `ADMIN_PIN_INICIAL` solo si es instalación nueva** › guardar.
2. Si cambiaron hojas/columnas/fórmulas: ejecutar `setup()` (es seguro repetirlo: no duplica admin ni borra datos).
3. **Implementar › Gestionar implementaciones › Editar (lápiz) › Versión: Nueva versión › Implementar.** Sin esto la URL `/exec` sigue con el código viejo. La URL no cambia.
4. Cambios de columnas: agregarlas **al final** de `HDR` para no desalinear datos existentes.
5. **Compatibilidad hacia atrás**: el servidor nuevo debe seguir aceptando la versión anterior de la app (campos nuevos opcionales, respuestas solo con campos agregados). La única forma de cortar versiones viejas es subir `CONFIG.VERSION_MIN`, y solo **después** de que la versión nueva de la app esté publicada en `main`.

## Versiones y actualización automática (desde v2.4)
- La app manda `version` en cada pedido (además del `vX.Y` al inicio de `dispositivo`; las apps ≤ 2.3 solo traen este último y el servidor lo lee de ahí).
- `CONFIG.VERSION_MIN` en `Code.gs` (vacío = acepta todo). App más vieja → respuesta `{ok:false, actualizar:true, error:'Actualizá la app…'}`, sin tocar datos; se registra `RECHAZO_VERSION` en `Auditoria`. La app deja la Cola pendiente, busca la versión nueva, se recarga y reenvía.
- Servidor guarda por usuario `version_app` y `ultima_sync` (columnas al final de `Usuarios`), visibles en Admin › Usuarios. `Auditoria` tiene la columna `version_app`.
- App: busca versión nueva (`reg.update()` del service worker) al volver la señal, al volver a primer plano y cada 30 min. El SW nuevo toma el control (`skipWaiting`), la página le pregunta su versión (`postMessage 'version'`) y, si difiere, recarga **solo** cuando no hay formulario a medio completar (`formSucio`: distinto de como quedó tras el último guardado, sin contar finca/lote/hilera/fase/fechas/momento/unidad), edición ni importación en curso. Antes sincroniza la Cola. Tras recargar restaura pestaña, valores de Fenología/Equilibrio y filtros de Consulta (`sessionStorage 'pantalla'`) y muestra "App actualizada a la versión X.Y" (`localStorage 'verUlt'`).
- Formularios nuevos: llamar `marcarLimpio(form)` después de guardar/resetear, o la app nunca se va a recargar sola mientras exista ese formulario.

## Modelo de datos (resumen)
- Lotes = **plantaciones** (desde v2.6): cada fila es finca + lote (cuartel) + `anio_plantacion` (clave). Campos: `variedad`, `seleccion` (clon / selección masal), `anio_plantacion`, `portainjerto`, superficie, distancias, `activo`. Plantación **vigente** de un cuartel = la de año más reciente (sin año = la más vieja). Replante = fila nueva (`nueva_plantacion`, año > vigente). Un registro pertenece a la plantación de año más reciente que empezó el **1/10 de su año** o antes de la fecha del evento (`fecha_inicio` / `fecha_medicion`); sin año → todos sus registros. Formularios: solo la plantación vigente. Consulta: filtrando por Lote entra solo la plantación vigente (`plantacion_actual`); por Finca/Variedad/Selección entran todas con la variedad de su plantación. `recalcPlantaciones_()` reescribe `variedad`/`seleccion`/`anio_plantacion` de los registros tras cada cambio de Lotes y en `setup()`. Compatibilidad: pedido sin `anio_plantacion` (app ≤ 2.5 / CSV sin la columna) modifica la plantación vigente y conserva año y selección.
- Comunes: `id` (UUID), `fecha_hora_registro`, `relevador`, `finca`, `lote`, `variedad`, `seleccion` y `anio_plantacion` (de la plantación que corresponde a la fecha; columnas al final), `hilera`, `planta`, GPS (`lat`, `lon`, `error_h_m`, `altitud_m`, `fecha_hora_gps`), `observaciones`, `dispositivo`, `recibido_servidor`, `estado` (ACTIVO/BAJA), `origen` (APP/IMPORTACION), `creado_por`, `modificado_por`, `fecha_modificacion`.
- Fenologia: `fase` (Brotación, Floración, Cuaje, Envero, Cosecha, Caída de hojas), `fecha_inicio`, `fecha_fin`, `duracion_dias`.
- Equilibrio: `momento` (Invierno: mts_totales*, mts_cubiertos, pitones, yemas · Prefloración y Posfloración (desde v2.9, mismas variables): brotes_totales, chupones, brotes_pitones, brotes_racimos, racimos_totales · Cosecha: racimos_totales, racimos_cosechados opc., peso_cosecha_kg), `unidad` (Claro = largo del claro; Planta = distancia entre plantas) + derivados calculados en servidor. Desde v2.10 la app pregunta antes de guardar si `mts_totales` está fuera de rango (`RANGO_MTS`: Claro 2–12 m, Planta 0,5–3 m). Desde v2.12: validación propia de obligatorios en Fenología/Equilibrio (formularios `noValidate`; rojo = falta, naranja = incoherente/fuera de rango/atípico) y `atipicosHistoricos()`: compara los índices **solo con el mismo cuartel** (finca + lote, plantación vigente, mismo momento y unidad; datos descargados + pendientes), Tukey 1,5·RIC, mínimo `MIN_HIST` = 5 datos. Consulta: `revisarEquilibrio()` marca faltantes/atípicos por registro y filtro "Solo con alertas".
- **Empresas** (desde v2.13): hoja `Fincas` (finca, empresa, nombre; código de finca **único** en todo el sistema) y columna `empresa` en `Usuarios`. Una sola planilla para todas las empresas. `ADMIN` = administrador general (sin empresa, ve todo; filtro Empresa en Consulta y Lotes activos; Admin › Fincas y empresas). `USUARIO`: consulta / comparativas / lotes activos solo de las fincas de **su empresa** (`ve_()`), edita solo sus fincas (`puede_()` exige además su empresa); no se le pueden asignar fincas de otra empresa. Finca nueva sin empresa (lote/CSV): la única empresa existente o `CONFIG.EMPRESA_INICIAL` ('Bodega Aranjuez'); con varias, error. `setup()` → `migrarEmpresas_()` asigna fincas y usuarios sin empresa a la inicial. Sin hoja Fincas (setup sin correr) todo funciona como una sola empresa.
- **Cosechas** (desde v2.14): la cosecha (temporada) va de un inicio día/mes hasta el día anterior del año siguiente. Columna `cultivo` al final de `Lotes` (vacío = `CONFIG.CULTIVO_DEFECTO` 'Vid'; se normaliza 'olivo' → 'Olivo'; pedido sin el campo conserva el anterior) y hoja `Cosechas` (finca, cultivo, inicio 'DD/MM' en texto; clave finca|cultivo). Sin fila → `CONFIG.INICIO_COSECHA` ('01/07'). Admin › Fincas y empresas › Inicio de cosecha (`cosecha_guardar`, auditado `COSECHA_ALTA`/`COSECHA_MOD`; `fincas_listar` devuelve `cosechas`). Consulta con `filtros.cosecha = 'actual'`: cada registro entra si su fecha es ≥ inicio de la cosecha en curso de su finca + cultivo (`inicioCosechaActual_`). App: al entrar a Consulta con señal descarga sola la cosecha en curso (`autoDescarga()`: si nunca se descargó, si la automática tiene más de 10 min o la manual más de 12 h); manda además `desde` = hace un año como respaldo para un servidor anterior. `espejo.modo` = 'cosecha' | 'manual'. Descarga manual ("Descargar otras temporadas") con fecha Desde, y botón "Volver a la cosecha en curso".
- **Exportar a Excel** (desde v2.15): Consulta › Exportar a Excel (Desde, Hasta, Empresa solo admin, Finca). Alcance: **solo las fincas habilitadas del usuario** (`puede_()`; admin todas), distinto de Consulta que muestra toda su empresa. Servidor: `consulta` con `filtros.exportar = true` usa `puede_` en vez de `ve_`, límite `CONFIG.MAX_EXPORTAR` (20000) y audita `EXPORTAR`; `filtros.hasta` (también en consulta). El `.xlsx` lo arma la app (`libroXL()`: ZIP sin compresión + XML, sin dependencias; hojas Fenologia, Equilibrio, Info; fechas como fechas de Excel; encabezado fijo y autofiltro). Sin señal exporta lo descargado (`vista()` filtrado por `puede()`). Bajar archivos: `descargar(nombre, texto)` = CSV, `bajarArchivo(nombre, blob)` = cualquier blob; la descarga de datos del servidor es `bajarDatos(modo)` (**no** reutilizar el nombre `descargar`: en v2.14 se pisó y rompió los CSV).
- Roles: `ADMIN` (todo) y `USUARIO` (alta/mod/baja solo en sus fincas; consulta de todas; desde v2.7 puede **inactivar** lotes de sus fincas desde Consulta › Lotes activos con motivo obligatorio → `LOTE_INACTIVAR` en Auditoría; reactivar solo ADMIN, con la llave en Consulta › Lotes activos (tilde "Incluir inactivos") o en Admin › Lotes → `LOTE_REACTIVAR`). Permisos validados **en el servidor**; toda gestión queda en `Auditoria`.
- Bajas lógicas (`estado = BAJA`), nunca borrado físico. Las modificaciones conservan fecha, GPS y autor originales.

## Flujo de trabajo (obligatorio)
1. **Todo cambio va primero a la rama `pruebas`** → la publica el Worker `relevamiento-vid-pruebas` en `https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` (planilla de prueba, franja MODO PRUEBA). Verificar el check "Workers Builds: relevamiento-vid-pruebas" del commit.
2. Pablo lo prueba en su celular. **Recién cuando escribe "publicalo"** se pasa a `main` (merge de `pruebas` en `main`, sin cambios nuevos en el medio) y se publica en `relevamiento-vid.agrohub-mendoza.workers.dev`.
3. Cambios de servidor: se pegan primero en la planilla de prueba (con la preview), y con el "publicalo" en la planilla real. Orden al publicar: primero el servidor real (es compatible con la app anterior), después `main`.
4. `main` = producción. Nunca hacer push directo a `main` sin el "publicalo".

## Forma de trabajo (sesiones)
- **Una sesión de Claude Code por versión o tema.** Al empezar: leer este archivo y `docs/PENDIENTES.md`. Al terminar (versión publicada en `pruebas`): actualizar `docs/PENDIENTES.md` y este archivo si cambió algo, y sugerir a Pablo **cerrar la sesión**.
- Sugerir sesión nueva también al cambiar de tema, después de una pausa de más de 1 hora o pasados ~15–20 pedidos (el contexto releído en cada llamada es lo que más consume).
- Pedidos: agrupar en una sola versión todo lo del mismo tema (un solo `Code.gs` para pegar). Si un pedido llega suelto y hay pendientes del mismo tema, proponer sumarlos.
- **Verificar antes de afirmar** datos de infraestructura (direcciones, dominios, configuración de Cloudflare o Google): pedir una captura o comprobarlo; no dar nada por supuesto desde documentación vieja.
- Lecturas: buscar con `grep` y leer por partes; no leer `index.html` o `Code.gs` enteros salvo que haga falta.
- Entregables para Pablo (manuales, informes): preguntar el formato al principio. Plantilla Word de Pablo: `PabloMinatellli__Eucalyptus.dotx` (la pasa él; no está en el repo).
- Consultas agronómicas, análisis de datos e informes van en el chat de claude.ai (proyecto "Tarija"), no en Claude Code.

## Pruebas
- `tests/simulador.js`: ejecuta `servidor/Code.gs` con un SpreadsheetApp en memoria (dos instancias: real en `/exec`, prueba en `/exec-pruebas`) y sirve la app imitando Cloudflare Pages (308 de `/index.html`, fallback de subrutas). `http://localhost:8790` hace de app real y `http://127.0.0.1:8790` de preview (MODO PRUEBA). Controles: `/__version?v=X` (publica una versión nueva), `/__min?v=X` (VERSION_MIN del servidor real), `/__dump`. Admin = `admin` / PIN de `ADMIN_PIN_INICIAL`.
- Pestaña "Sincronización" = id interno `cola` (antes se llamaba Cola). GPS: error horizontal máximo por defecto 2 m (`pref.accMax`, por equipo; quien tenía 15 pasa a 2).
- `tests/e2e.py`: Playwright. Cubre plantaciones/replante, selección, permisos en servidor, login, alta sin señal + sincronización, consulta, edición, baja, rutas, recursos, auditoría, franja MODO PRUEBA y servidor por dominio, actualización automática (no recarga con formulario a medio completar), versión mínima (rechazo, autoactualización y reenvío) y compatibilidad con la app 2.3.
- Encabezado de `servidor/Code.gs` y `doGet()` llevan la versión del servidor (hoy 2.15): actualizarla cuando cambie el servidor.
- Python Playwright debe ser la misma versión que el Playwright de Node instalado (`pip install playwright==<versión>`), así usa el Chromium que ya está en el entorno.

## Documentación
- `docs/SISTEMA.md`: instalación desde cero y operación (para Pablo).
- `docs/PENDIENTES.md`: lista única de pedidos e ideas, agrupados por versión.
- `docs/DEPLOY_CLOUDFLARE.md`: configuración de Cloudflare (el recuadro inicial es lo vigente; el resto es la guía original como Pages, con un dominio que nunca se conectó).
