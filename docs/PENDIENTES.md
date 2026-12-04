# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## Para la próxima versión
- [ ] **Nota de zona horaria en la planilla**: en `setup()`, nota "Hora de Bolivia (UTC−4)" en los encabezados de las columnas con fecha y hora (`fecha_hora_registro`, `fecha_hora_gps`, `recibido_servidor`, `fecha_modificacion`, auditoría). Regla acordada: la app muestra horas en la hora del celular; las fechas de evento nunca se convierten. *Propuesto, falta confirmación de Pablo.* Cambia el servidor.
- [ ] **Revisar el umbral de GPS de 2 m** con la experiencia de campo (casi todos los registros preguntan "¿Guardar igual?"). Opción: subirlo o dejarlo solo como aviso de color.

## En prueba (v2.14 a v2.17, se publican juntas)
- [x] **Mapa de avance del muestreo** en Consulta (v2.17): polígonos por GeoJSON (Admin, campos EMPRESA/FINCA/LOTE, todo o nada, merge por cuartel), lleno = con datos de la cosecha en curso, borde = sin datos, punteado = fuera de la selección, zoom a la selección.
- [x] **Cultivo sin lista fija** (lo escribe el administrador), sugerencias por finca y filtro Cultivo en Consulta, Lotes activos y Exportar a Excel (v2.16).
- [x] **Exportar a Excel** (.xlsx) del período elegido, solo de las fincas habilitadas del usuario (v2.15). Arregla además la exportación de pendientes a CSV y la plantilla CSV, rotas en la v2.14 de prueba.
- [x] **Descarga automática de la cosecha en curso** en Consulta, con inicio de cosecha por finca + cultivo (hoja Cosechas, columna cultivo en Lotes). *En `pruebas`, falta que Pablo lo pruebe y diga "publicalo". Cambia el servidor: pegar Code.gs, `setup()` y nueva versión.*
- [x] Manual de uso (hecho 04/12/2026): actualizar la sección **Consulta › Descargar** (ahora es automática), agregar **Consulta › Exportar a Excel** y **Consulta › Mapa** y corregir la fila "No veo datos en Consulta" de Problemas frecuentes.

## Documentación
- [ ] `docs/SISTEMA.md`: actualizar el encabezado (dice versión 2.4) y revisar contra la v2.13 (empresas, plantaciones, lotes activos).
- [ ] `docs/DEPLOY_CLOUDFLARE.md`: dejar solo lo vigente (Workers) y pasar la guía vieja de Pages a un anexo.

## Ideas para más adelante
- [ ] Zona horaria por empresa (solo si entra una empresa con mucha diferencia horaria).
- [ ] Publicación automática del servidor con clasp + GitHub (Pablo prefirió seguir pegando a mano; reconsiderar si hay errores de pegado).

## Hecho
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
