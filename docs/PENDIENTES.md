# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## En prueba (v2.21–v2.22) — falta que Pablo pegue el servidor 2.21 (incluye lo de la v2.18 y la v2.20)
- [x] **CV, error de estimación y n necesario** (±10%, IC 95%) en cada tarjeta de Equilibrio.
- [x] **Filtro Indicador** en Consulta: una sola tarjeta y mapa con cuarteles atípicos (rojo = bajo, amarillo = alto) y leyenda con CV y error.
- [x] **Nombre del lote al tocar o pasar el mouse** por un cuartel del mapa (v2.22; con indicador, también su media, CV, error y n).
- [x] **Usuario de solo consulta** (rol CONSULTA): solo Consulta y Cuenta, sin exportar, sin registros, sin edición.
- *Servidor 2.21: pegar Code.gs en las dos planillas, `setup()` y nueva implementación. Hacerlo **antes** de publicar la app: el rol CONSULTA lo valida el servidor.*
- [ ] Manual de uso: **Consulta › tarjetas** ("Racimos/brote" → "Fertilidad bruta", nueva "Fertilidad neta", CV, error, n necesario), **Consulta › Filtros › Indicador**, **Consulta › Mapa** (colores de atípicos) y **Admin › Usuarios** (rol CONSULTA).

## Para la próxima versión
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
- v2.20 publicada en la app real el 11/12/2026 (fertilidad neta: columna con formato de fecha en la planilla real). Servidor 2.20: pegar en la planilla real + `setup()` + nueva versión.
- v2.18–v2.19 publicadas en la app real el 11/12/2026 (fertilidad bruta y neta). Servidor 2.18: pegar en la planilla real + `setup()` + nueva versión.
- v2.14 a v2.17 publicadas en la app real el 04/12/2026 (servidor real 2.17): descarga automática de la cosecha en curso con inicio por finca + cultivo, exportar a Excel de las fincas habilitadas, cultivo sin lista fija con filtro, mapa de avance del muestreo con polígonos GeoJSON.
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
