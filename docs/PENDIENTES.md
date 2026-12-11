# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## En prueba (v2.20)
- [x] **Fertilidad neta no aparecía en la app real**: la columna `fertilidad_neta` heredó el formato de fecha de `anio_plantacion` y llegaba como fecha. App: la calcula siempre con los valores originales. Servidor 2.20: recalcula los índices al consultar y `setup()` pone formato número a `fertilidad_neta` (0.000) y `anio_plantacion` (0). *Pegar Code.gs + `setup()` + nueva versión.*

## Para la próxima versión
- [ ] Manual de uso: sección **Consulta › tarjetas de índices** ("Racimos/brote" pasa a "Fertilidad bruta" + nueva "Fertilidad neta").
- [ ] Decidir si los registros viejos sin brotes con racimos deben dejar de marcar "Falta: brotes racimos" (criterio: fecha de corte a definir con Pablo).
- [ ] **Nota de zona horaria en la planilla**: en `setup()`, nota "Hora de Bolivia (UTC−4)" en los encabezados de las columnas con fecha y hora (`fecha_hora_registro`, `fecha_hora_gps`, `recibido_servidor`, `fecha_modificacion`, auditoría). Regla acordada: la app muestra horas en la hora del celular; las fechas de evento nunca se convierten. *Propuesto, falta confirmación de Pablo.* Cambia el servidor.
- [ ] **Revisar el umbral de GPS de 2 m** con la experiencia de campo (casi todos los registros preguntan "¿Guardar igual?"). Opción: subirlo o dejarlo solo como aviso de color.

## Para la próxima sesión
- [ ] Manual de uso: actualizar la sección **Consulta › Descargar** (ahora es automática), agregar **Consulta › Exportar a Excel** y **Consulta › Mapa** y corregir la fila "No veo datos en Consulta" de Problemas frecuentes.

## Documentación
- [ ] `docs/SISTEMA.md`: actualizar el encabezado (dice versión 2.4) y revisar contra la v2.13 (empresas, plantaciones, lotes activos).
- [ ] `docs/DEPLOY_CLOUDFLARE.md`: dejar solo lo vigente (Workers) y pasar la guía vieja de Pages a un anexo.

## Ideas para más adelante
- [ ] Zona horaria por empresa (solo si entra una empresa con mucha diferencia horaria).
- [ ] Publicación automática del servidor con clasp + GitHub (Pablo prefirió seguir pegando a mano; reconsiderar si hay errores de pegado).

## Hecho
- v2.18–v2.19 publicadas en la app real el 11/12/2026 (fertilidad bruta y neta). Servidor 2.18: pegar en la planilla real + `setup()` + nueva versión.
- v2.14 a v2.17 publicadas en la app real el 04/12/2026 (servidor real 2.17): descarga automática de la cosecha en curso con inicio por finca + cultivo, exportar a Excel de las fincas habilitadas, cultivo sin lista fija con filtro, mapa de avance del muestreo con polígonos GeoJSON.
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
