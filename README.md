# Relevamiento Viñedo

App offline de relevamiento fenológico y de equilibrio de viñedo (Tarija, Bolivia).

- App en producción: https://relevamiento-vid.agrohub-mendoza.workers.dev
- App de prueba: https://relevamiento-vid-pruebas.agrohub-mendoza.workers.dev (franja MODO PRUEBA, planilla de prueba)
- Soporte: WhatsApp +54 9 261 563-2844

| Carpeta / archivo | Contenido |
|---|---|
| raíz (`index.html`, `sw.js`, …) | La app (PWA, sin build). Cloudflare Workers la publica: rama `main` → app real, rama `pruebas` → app de prueba |
| `servidor/Code.gs` | Backend Google Apps Script (se pega en la planilla; no se despliega desde aquí) |
| `docs/` | Guía del sistema y de despliegue |
| `tests/` | Simulador local y pruebas de punta a punta |
| `CLAUDE.md` | Manual de mantenimiento para Claude |
