# Pruebas

1. `node tests/simulador.js 8790` (deja corriendo el simulador)
2. En otra consola: `python tests/e2e.py`

Requisitos: Node.js 18+, Python 3, `pip install playwright` y `python -m playwright install chromium`.
El simulador no toca ninguna planilla: todo corre en memoria, con dos servidores (real en `/exec` y de prueba en `/exec-pruebas`).

- `http://localhost:8790` se comporta como la app real (`relevamiento-vid.agrohub-mendoza.workers.dev`).
- `http://127.0.0.1:8790` se comporta como la preview (`relevamiento-vid-pruebas.agrohub-mendoza.workers.dev`): franja MODO PRUEBA y servidor de prueba.
- `GET /__version?v=2.5` simula publicar una versión nueva; `GET /__min?v=2.5` cambia la versión mínima del servidor real.
