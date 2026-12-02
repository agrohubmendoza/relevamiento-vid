# Deploy en Cloudflare — Relevamiento Viñedo

> **Actualización (v2.4):** el proyecto quedó creado como **Worker** (Workers Builds), no como Pages. Hay **dos Workers conectados al mismo repo** (espejos):
>
> | Worker | Rama de producción | Comando de implementación | Dirección |
> |---|---|---|---|
> | `relevamiento-vid` (REAL) | `main` | `npx wrangler deploy` | `relevamiento-vid.agrohub-mendoza.workers.dev` |
> | `relevamiento-vid-pruebas` (PRUEBA) | `pruebas` | `npx wrangler deploy --name relevamiento-vid-pruebas` | `relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` |
>
> - El repo trae `wrangler.jsonc` (`name: relevamiento-vid`, publica la raíz como archivos estáticos, rutas desconocidas → `index.html`) y `.assetsignore` (no publica `servidor/`, `tests/`, `docs/`, `*.md`, `.git`).
> - El `--name` del Worker de prueba es la seguridad para que nunca publique encima del real. Cloudflare muestra un aviso de "nombre distinto" y puede abrir una PR que cambia `name`: **no aceptarla**.
> - La app elige planilla según la dirección (`HOSTS_PROD` en `index.html`): la dirección del Worker de prueba no está en esa lista → usa la planilla de prueba y muestra MODO PRUEBA.
> - Pasar a producción = merge de `pruebas` en `main` (no se copia nada a mano).
> - **No hay dominio propio.** `campo.agricultural.ar` (sección 7) y `relevamiento-vid.pages.dev` nunca se configuraron: eran el plan inicial.
> Las secciones de abajo describen la puesta en marcha original como Pages; los datos de dominio y verificación siguen valiendo.

> Guía de la puesta en marcha (v2.1, 2026-12-02). La configuración sigue vigente; las secciones 1 y 6 describen el estado de ese momento.

**Repo:** `agrohubmendoza/relevamiento-vid` · **Rama de producción:** `main` · **Dominio:** `campo.agricultural.ar` (zona en la cuenta Cloudflare del tercero)
**Fecha:** 2026-12-02

---

## 1. Diagnóstico del repositorio

**Estado actual en GitHub (revisado):** `README.md`, `index.html`, `sw.js`, `manifest.webmanifest`, `icon.svg` en la raíz. 2 commits. `API_URL` todavía con `PEGAR_AQUI_URL_EXEC`.

| Ítem | Valor |
|---|---|
| Stack | HTML + CSS + JavaScript puro (PWA). Sin framework, sin dependencias |
| ¿Requiere build? | **No** |
| Comando de build | ninguno (vacío) |
| Directorio de salida | raíz del repo: `/` |
| Versión de Node | no aplica (no se ejecuta Node en el build) |
| `package.json` | no corresponde; **no crearlo** (dispararía un build innecesario) |
| Backend | Apps Script (Google), fuera de Cloudflare. La app lo llama por HTTPS |

### Problemas encontrados y corregidos (v2.1)

| Problema | Efecto en Cloudflare | Corrección |
|---|---|---|
| `start_url: ./index.html` + Pages redirige `/index.html → /` (308) | La app instalada en el celular puede quedar en blanco (*redirected response*) | `start_url: "/"`, el service worker ya no cachea `index.html` y reconstruye respuestas redirigidas |
| Rutas relativas (`sw.js`, `manifest.webmanifest`, `icon.svg`) | Al refrescar una subruta (`/algo/x`) falla el registro del SW y el manifest | Rutas absolutas desde la raíz (`/sw.js`, etc.) |
| Navegación cache-first | Online no toma la versión nueva hasta cambiar `VERSION` | Navegación red-primero con corte a 4 s → copia local (sirve con señal débil) |
| Sin cabeceras | — | `_headers`: `no-cache` en `sw.js`/manifest, tipo MIME del manifest, `Permissions-Policy` de geolocalización |

> Las rutas absolutas hacen que la copia en `agrohubmendoza.github.io/relevamiento-vid/` deje de funcionar. Es intencional: el sitio oficial pasa a ser Cloudflare. Desactivar GitHub Pages (paso 7.4).

**SPA / `_redirects`:** no hace falta. La app no tiene rutas internas (navega por pestañas). Sin `404.html`, Pages devuelve `index.html` para cualquier ruta desconocida, así que refrescar una subruta igual carga la app (verificado).

### Archivos a subir (reemplazan a los actuales, todos en la raíz del repo)

| Ruta en el repo | Estado |
|---|---|
| `/index.html` | modificado (rutas absolutas, versión 2.1) |
| `/sw.js` | modificado (`VERSION = 'relev-vid-v2.1'`) |
| `/manifest.webmanifest` | modificado (`start_url`, `scope`, `id` = `/`) |
| `/_headers` | **nuevo** |
| `/icon.svg` | sin cambios |

**Antes de subir:** en `index.html`, reemplazar `PEGAR_AQUI_URL_EXEC` por la URL `/exec` de Apps Script.
**Subir:** repo › **Add file › Upload files** › arrastrar los 5 archivos › mensaje `v2.1 Cloudflare` › **Commit changes**.

---

## 2. ¿Pages o Workers?

**Pages:** sitio 100 % estático sin build. Se conecta desde el dashboard sin archivos de configuración y soporta `_headers` en forma nativa. Workers es lo que Cloudflare recomienda para proyectos *full-stack* nuevos, pero acá exigiría agregar `wrangler.jsonc` y no aporta nada. Migrar más adelante es trivial.

---

## 3. Paso a paso en el dashboard (cuenta del tercero)

> Hacerlo en un navegador con **tu** sesión de GitHub (`agrohubmendoza`) abierta: la autorización de GitHub la das vos, con el código del Authenticator.

### 3.1 Crear el proyecto
1. https://dash.cloudflare.com › iniciar sesión con la cuenta del tercero.
2. Menú izquierdo **Compute (Workers) › Workers & Pages** (en algunas cuentas: **Workers & Pages** directo).
3. **Create** (o *Create application*).
4. Elegir la pestaña **Pages**. Si solo aparece la opción Workers, buscar abajo el link *“Looking to deploy Pages? Get started”*.
5. **Import an existing Git repository** › **Get started**.

### 3.2 Autorizar la GitHub App sobre el repo
1. **Connect GitHub** (abre github.com).
2. Pantalla *Install Cloudflare Workers and Pages*: elegir la cuenta **agrohubmendoza**.
3. **Only select repositories** › elegir **relevamiento-vid**.
4. **Install & Authorize** › confirmar con contraseña/código 2FA.
5. Vuelve a Cloudflare: en la lista, cuenta `agrohubmendoza`, repo `relevamiento-vid` › **Begin setup**.

### 3.3 Configuración del build (valor exacto de cada campo)

| Campo | Valor |
|---|---|
| Project name | `relevamiento-vid` (define la URL `relevamiento-vid.pages.dev`) |
| Production branch | `main` |
| Framework preset | **None** |
| Build command | **vacío** (si el formulario lo exige: `exit 0`) |
| Build output directory | `/` |
| Root directory (advanced) | vacío |
| Environment variables | **ninguna** |

6. **Save and Deploy**. El primer deploy tarda 30–60 s. Al terminar: **Success** + link `https://relevamiento-vid.pages.dev`.

### 3.4 Deploy automático
- Cada **push / commit a `main`** (incluidos los “Upload files” desde la web de GitHub) despliega solo.
- La rama **`pruebas`** genera un *preview deployment* en `https://pruebas.relevamiento-vid.pages.dev` (copia de ensayo, usa la planilla de prueba y muestra la franja MODO PRUEBA). **No desactivar los previews.**
- Configuración recomendada: proyecto › **Settings › Builds › Branch control** › Production branch `main` · Automatic deployments **activado** · Preview branches: **Custom branches** › Include: `pruebas` (así las ramas de trabajo de Claude, `claude/…`, no generan previews de más). Con *All non-Production branches* también funciona.
- Cada deploy de preview tiene además una dirección propia (`<código>.relevamiento-vid.pages.dev`); también usa el servidor de prueba.
- Historial y rollback: proyecto › **Deployments** › deploy anterior › **⋯ › Rollback to this deployment**.

---

## 4. Variables de entorno y secrets

**Cloudflare: ninguna.** No crear variables ni secrets en el proyecto.

| Dato | Dónde vive | Para qué | Cómo se obtiene | ¿Secreto? |
|---|---|---|---|---|
| `API_URL` (constante en `index.html`) | código de la app | URL del backend Apps Script | Apps Script › Implementar › Gestionar implementaciones › URL `/exec` | **No**: cualquier navegador la ve. La seguridad está en usuario + PIN y en los permisos que valida el servidor |
| `CONFIG.ADMIN_PIN_INICIAL` | `Code.gs` (Apps Script, no en el repo) | PIN del `admin` en la primera instalación | lo definís vos | Sí, pero solo hasta que lo cambiás en la app (Cuenta › Cambiar PIN). **No subir `Code.gs` con el PIN real al repo público** |
| PIN de usuarios, sesiones | planilla (hojas ocultas, con hash SHA-256) | autenticación | los crea el admin desde la app | Nunca en el repo |

---

## 5. Verificación del deploy

### 5.1 Carga y assets (navegador)
1. Abrir `https://relevamiento-vid.pages.dev` → pantalla bordó de ingreso.
2. **F12 › Network** › tildar *Disable cache* › **Ctrl+F5**: ninguna fila en rojo (404/500). Deben dar 200: `/`, `/manifest.webmanifest`, `/icon.svg`, `/sw.js`.
3. **F12 › Application › Manifest**: nombre *Relevamiento Viñedo*, sin errores.
4. **F12 › Application › Service workers**: `sw.js` en estado *activated and is running*.

### 5.2 Ruteo y offline
| Prueba | Resultado esperado |
|---|---|
| Abrir `/index.html` | redirige a `/` y carga |
| Abrir `/consulta/prueba` y refrescar (F5) | carga la app (no 404) |
| F12 › Network › *Offline* › F5 en `/` y en `/consulta/prueba` | la app carga igual desde la copia local |

### 5.3 Cabeceras (opcional; `cmd` de Windows)
```
curl -I https://relevamiento-vid.pages.dev/sw.js
curl -I https://relevamiento-vid.pages.dev/manifest.webmanifest
curl -I https://relevamiento-vid.pages.dev/index.html
```
Esperado: `sw.js` → `200` + `cache-control: no-cache`; manifest → `content-type: application/manifest+json`; `index.html` → `308` con `location: /`.

### 5.4 Funcional
Login `admin` → Admin › Lotes carga el listado. Si dice *“Falta configurar la URL del servidor”*, `API_URL` sigue con el texto de ejemplo.

---

## 6. Errores probables y solución

| Síntoma | Causa | Solución |
|---|---|---|
| Build falla: *Missing script “build”* / *Could not find package.json* | Se cargó un build command (`npm run build`) o un preset | Framework preset **None**, build command vacío o `exit 0` › Retry deployment |
| *Output directory “X” not found* | Directorio de salida mal escrito (`public`, `dist`) | **Settings › Builds › Build configurations** › Output directory `/` › nuevo deploy |
| El repo no aparece en la lista | La GitHub App no tiene acceso al repo | GitHub › Settings › **Applications › Installed GitHub Apps** › *Cloudflare Workers and Pages* › **Configure** › agregar `relevamiento-vid` |
| Push hecho pero no despliega | Commit en otra rama o deploys automáticos pausados | Verificar rama `main`; Settings › Builds › Branch control: production `main`, deploys habilitados |
| Deploy OK pero el celular muestra la versión vieja | Service worker anterior | Cada versión debe cambiar `VERSION` en `sw.js`; cerrar la app y abrir 2 veces con señal |
| Pantalla en blanco en la app instalada | Versión 2.0 (start_url `/index.html`) | Subir los archivos v2.1; desinstalar e instalar de nuevo el acceso directo si persiste |
| Login: *Failed to fetch* | Apps Script no implementado como *Cualquier usuario*, o URL sin `/exec` | Revisar la implementación; tras cambiar `Code.gs`: Gestionar implementaciones › Editar › **Nueva versión** |
| Custom domain en *Verifying* / *CNAME already exists* | Quedó el CNAME `campo` → `agrohubmendoza.github.io` | Borrar ese registro en DNS y reintentar (7.2) |
| Certificado no se emite | Registros **CAA** en la zona que no autorizan a la CA de Cloudflare | DNS › Records: borrar o ampliar los CAA (o consultar al dueño de la zona) |

---

## 7. Dominio propio: `campo.agricultural.ar`

La zona `agricultural.ar` está en la **misma cuenta** que el proyecto Pages, así que Cloudflare crea el registro DNS automáticamente.

### 7.1 Antes
DNS › Records de `agricultural.ar`: si existe un registro **`campo`** (por ejemplo CNAME → `agrohubmendoza.github.io` de la etapa GitHub Pages), **borrarlo**. El TXT `_github-pages-challenge-agrohubmendoza`, si existe, puede quedar o borrarse.

### 7.2 Agregar el dominio
1. Workers & Pages › proyecto **relevamiento-vid** › pestaña **Custom domains**.
2. **Set up a custom domain** › escribir `campo.agricultural.ar` › **Continue**.
3. Cloudflare propone el registro: **Activate domain**.

### 7.3 Registro DNS resultante (lo crea Cloudflare)
| Tipo | Nombre | Destino | Proxy |
|---|---|---|---|
| CNAME | `campo` | `relevamiento-vid.pages.dev` | Proxied (nube naranja: correcto en Pages) |

El estado pasa de *Verifying* a **Active** (minutos; certificado SSL incluido). Probar `https://campo.agricultural.ar` y repetir la verificación del punto 5.

> Si algún día el proyecto Pages quedara en **otra** cuenta que la zona: en la cuenta de la zona, crear a mano el CNAME `campo` → `relevamiento-vid.pages.dev`, y después agregar el custom domain en el proyecto.

### 7.4 Apagar la copia de GitHub Pages
GitHub › repo › **Settings › Pages** › si hay *Custom domain*, **Remove** › *Build and deployment* › Source: **None** (o *Unpublish site*). El repo sigue siendo la fuente: Cloudflare despliega desde ahí.

### 7.5 Recién entonces
Repartir `https://campo.agricultural.ar` a los relevadores. Quien ya hubiera instalado la versión de github.io debe borrar ese acceso directo e instalar el nuevo.

---

## Checklist

- [ ] `API_URL` con la URL `/exec` real en `index.html`
- [ ] Subidos `index.html`, `sw.js`, `manifest.webmanifest`, `_headers` (v2.1)
- [ ] Proyecto Pages creado (preset None, build vacío, salida `/`, sin variables)
- [ ] `relevamiento-vid.pages.dev`: sin 404, SW activo, subruta y offline OK
- [ ] CNAME viejo `campo` borrado › custom domain `campo.agricultural.ar` en **Active**
- [ ] GitHub Pages desactivado
- [ ] Login admin y alta de prueba → fila en la planilla + registro en Auditoría

---

## Bibliografía

- Cloudflare. *Git integration (Pages)* — https://developers.cloudflare.com/pages/get-started/git-integration/
- Cloudflare. *Build configuration* — https://developers.cloudflare.com/pages/configuration/build-configuration/
- Cloudflare. *Static HTML (deploy anything)* — https://developers.cloudflare.com/pages/framework-guides/deploy-anything/
- Cloudflare. *GitHub integration* — https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/
- Cloudflare. *Headers (`_headers`)* — https://developers.cloudflare.com/pages/configuration/headers/
- Cloudflare. *Serving Pages (redirects, SPA, 404)* — https://developers.cloudflare.com/pages/configuration/serving-pages/
- Cloudflare. *Custom domains* — https://developers.cloudflare.com/pages/configuration/custom-domains/
- Cloudflare. *Rollbacks* — https://developers.cloudflare.com/pages/configuration/rollbacks/
- Cloudflare. *Branch deployment controls* — https://developers.cloudflare.com/pages/configuration/branch-build-controls/
- Cloudflare. *Workers vs. Pages (compatibility matrix)* — https://developers.cloudflare.com/workers/static-assets/compatibility-matrix/
- Cloudflare. *CAA records* — https://developers.cloudflare.com/ssl/edge-certificates/caa-records/
- MDN. *Service Worker API* — https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API
- MDN. *Web app manifest: start_url* — https://developer.mozilla.org/en-US/docs/Web/Manifest/start_url
- Google. *Apps Script — Web apps / deployments* — https://developers.google.com/apps-script/guides/web
