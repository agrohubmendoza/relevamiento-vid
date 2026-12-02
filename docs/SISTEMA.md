# Relevamiento Viñedo — Guía del sistema (administrador)

**Versión app:** 2.3 · **Actualizado:** 2026-12-02

## 1. Las piezas

| Pieza | Dónde | Quién la toca |
|---|---|---|
| App | GitHub `agrohubmendoza/relevamiento-vid` → Cloudflare Pages → `https://campo.agricultural.ar` | Claude (sesión de Code); se publica sola |
| Servidor | Apps Script de la planilla (código en `servidor/Code.gs`) | Pablo pega el código que entrega Claude |
| Datos | Google Sheet de Pablo | Nadie a mano: solo la app |
| Usuarios y lotes | Pestaña **Admin** de la app | Administrador |
| Manual de uso | Claude Docs (para entregar a relevadores) | Claude, a pedido |

## 2. Tareas del administrador (desde la app)

- **Alta de usuario:** Admin › Usuarios › usuario, nombre, rol, fincas (separadas por coma; `*` = todas), PIN de 4–8 dígitos › Guardar.
- **Desbloquear / resetear PIN:** Admin › Usuarios › tocar la fila › tildar Desbloquear y/o PIN nuevo › Guardar.
- **Dar de baja un usuario** (celular perdido, se fue): Activo = NO. Cierra todas sus sesiones.
- **Lotes:** Admin › Lotes. Finca + lote no se renombran; para retirar un lote: Activo = NO.
- **Importar datos existentes:** Admin › Importar › tabla › Descargar plantilla › completar en Excel › Guardar como CSV UTF-8 › Importar. Orden: Lotes → Fenología / Equilibrio.
- **Auditoría:** Admin › Auditoría (últimos 300) o la hoja `Auditoria` de la planilla.

## 3. Instalación del servidor desde cero (solo si se rehace)

1. Planilla nueva › Extensiones › Apps Script › pegar `servidor/Code.gs`.
2. Cambiar `ADMIN_PIN_INICIAL` por un PIN propio (no subirlo a GitHub) › Guardar.
3. Elegir `setup` › Ejecutar › autorizar (Configuración avanzada › Ir a… › Permitir).
4. Implementar › Nueva implementación › Aplicación web · Ejecutar como **Yo** · Acceso **Cualquier usuario** › copiar URL `/exec`.
5. Pedir a Claude que cargue esa URL en `API_URL` (`index.html`) y publique.

## 4. Actualizar el servidor (cuando Claude entrega un `Code.gs` nuevo)

1. Apps Script › Ctrl+A › pegar el código nuevo › Guardar.
2. Si Claude lo indica: ejecutar `setup`.
3. **Implementar › Gestionar implementaciones › lápiz › Versión: Nueva versión › Implementar.** (Sin este paso la app sigue usando el código anterior.)

## 5. Cambios en la app

Pedirlos en una **Nueva sesión de Code** (app de escritorio de Claude, o claude.ai/code), modo **Cloud**, repositorio `relevamiento-vid`. Claude lee `CLAUDE.md`, programa, prueba con el simulador y publica en `main`. Cloudflare la pone online en 1–2 min. En los celulares: cerrar y abrir la app 2 veces con señal.

## 6. Seguridad

- El repositorio es público: nunca subir PIN, planillas ni datos.
- La URL `/exec` no da acceso a datos: todo exige usuario + PIN y permisos validados en el servidor.
- PIN guardados con hash SHA-256; 5 intentos fallidos bloquean el usuario.
