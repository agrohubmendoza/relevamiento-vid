# Relevamiento Viñedo — Guía del sistema (administrador)

**Versión app:** 2.4 · **Actualizado:** 2026-12-02

## 1. Las piezas

| Pieza | Dónde | Quién la toca |
|---|---|---|
| App | GitHub `agrohubmendoza/relevamiento-vid` (rama `main`) → Cloudflare Worker `relevamiento-vid` → `https://relevamiento-vid.agrohub-mendoza.workers.dev` | Claude (sesión de Code); se publica sola |
| Copia de ensayo | Worker `relevamiento-vid-pruebas` en Cloudflare, toma la rama `pruebas` → `https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` (franja amarilla MODO PRUEBA) | Claude publica ahí primero; Pablo prueba |
| Servidor | Apps Script de la planilla (código en `servidor/Code.gs`) | Pablo pega el código que entrega Claude |
| Servidor de ensayo | Planilla `Relevamiento_Vid_PRUEBA` con el mismo Apps Script | Pablo; datos inventados, se puede borrar |
| Datos | Google Sheet de Pablo | Nadie a mano: solo la app |
| Usuarios y lotes | Pestaña **Admin** de la app | Administrador |
| Manuales de uso (uno por rol) | Word y PDF, los guarda Pablo (no están en el repo) | Claude, a pedido |

## 2. Tareas del administrador (desde la app)

- **Alta de usuario:** Admin › Usuarios › usuario, nombre, rol, fincas (separadas por coma; `*` = todas), PIN de 4–8 dígitos › Guardar.
- **Desbloquear / resetear PIN:** Admin › Usuarios › tocar la fila › tildar Desbloquear y/o PIN nuevo › Guardar.
- **Dar de baja un usuario** (celular perdido, se fue): Activo = NO. Cierra todas sus sesiones.
- **Lotes:** Admin › Lotes. Finca + lote no se renombran; para retirar un lote: Activo = NO.
- **Importar datos existentes:** Admin › Importar › tabla › Descargar plantilla › completar en Excel › Guardar como CSV UTF-8 › Importar. Orden: Lotes → Fenología / Equilibrio.
- **Auditoría:** Admin › Auditoría (últimos 300) o la hoja `Auditoria` de la planilla.
- **¿Quién tiene la app vieja?** Admin › Usuarios: columnas *versión* (en rojo si es anterior a la tuya) y *última sincronización*.

## 3. Instalación del servidor desde cero (solo si se rehace)

1. Planilla nueva › Extensiones › Apps Script › pegar `servidor/Code.gs`.
2. Cambiar `ADMIN_PIN_INICIAL` por un PIN propio (no subirlo a GitHub) › Guardar.
3. Elegir `setup` › Ejecutar › autorizar (Configuración avanzada › Ir a… › Permitir).
4. Implementar › Nueva implementación › Aplicación web · Ejecutar como **Yo** · Acceso **Cualquier usuario** › copiar URL `/exec`.
5. Pedir a Claude que cargue esa URL en `API_URL` (`index.html`) y publique.

## 4. Actualizar el servidor (cuando Claude entrega un `Code.gs` nuevo)

**Siempre primero en la planilla de PRUEBA**, probar con `relevamiento-vid-pruebas.agrohub-mendoza.workers.dev`, y recién con todo OK repetir en la planilla real.

1. Apps Script › Ctrl+A › pegar el código nuevo › Guardar.
2. Si Claude lo indica: ejecutar `setup`.
3. **Implementar › Gestionar implementaciones › lápiz › Versión: Nueva versión › Implementar.** (Sin este paso la app sigue usando el código anterior.)

## 5. Cambios en la app

Pedirlos en una **Nueva sesión de Code** (app de escritorio de Claude, o claude.ai/code), modo **Cloud**, repositorio `relevamiento-vid`. Claude lee `CLAUDE.md`, programa, prueba con el simulador y:

1. Publica en la rama **`pruebas`** → en 1–2 min está en `https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev` (franja amarilla MODO PRUEBA, planilla de prueba).
2. Vos probás en el celular con un usuario de la planilla de prueba.
3. Si está bien, le escribís **"publicalo"** y Claude lo pasa a `main` → `relevamiento-vid.agrohub-mendoza.workers.dev`.

**Los celulares se actualizan solos** (desde la 2.4): al recuperar señal, al volver a la app y cada 30 min. Si el relevador está a mitad de un formulario, espera a que lo guarde. Antes de actualizar envía la Cola; no se pierden registros, sesión ni datos descargados. Al terminar aparece "App actualizada a la versión X.Y".

**Obligar a todos a actualizar** (solo si hace falta): en el Apps Script real, `VERSION_MIN` = la versión nueva (ej. `'2.5'`) › Guardar › Nueva versión de la implementación. Hacerlo solo **después** de publicar esa versión de la app. Las apps viejas reciben "Actualizá la app", guardan todo en la Cola, se actualizan solas y reenvían. Queda registrado en Auditoría como `RECHAZO_VERSION`.

## 6. Seguridad

- El repositorio es público: nunca subir PIN, planillas ni datos.
- La URL `/exec` no da acceso a datos: todo exige usuario + PIN y permisos validados en el servidor.
- PIN guardados con hash SHA-256; 5 intentos fallidos bloquean el usuario.
