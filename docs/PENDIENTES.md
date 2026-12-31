# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## Para la próxima versión
- [ ] Manuales (los cuatro), sección Consulta: agregar Descargar pronóstico de cosecha (Excel), con las unidades y el historial (v2.50).
- [ ] Manuales operario y administrador, secciones Pronóstico de cosecha y Ubicación: agregar Corregir pronóstico, lista de calidades e historial (v2.45). Laboratorio y consulta, sección Ubicación: el historial en la ficha.
- [ ] Manual del administrador, sección Usuarios: agregar el botón Descargar Excel (v2.43).
- [x] Manuales de uso v2.42 (28/12/2026): uno por rol (operario, laboratorio, consulta, administrador), en Word con la plantilla de Pablo y PDF, entregados a Pablo; no están en el repo. Reemplazan al manual único de Claude Docs. Anotar acá, por rol y sección, lo que cambie desde v2.43.
- [ ] Confirmar con Pablo (madurez): peso de racimos = total de la muestra en gramos; AT y AM en g/L; sin GPS.
- [ ] Confirmar con Pablo: qq = 100 kg y **qq boliviano = 46 kg** (100 libras); kg/planta usa plantas de inventario y, si faltan, las teóricas.
- [ ] Confirmar con Pablo: en Raleo los índices por metro usan **metros totales** (y aparte "Brotes/m de cordón"); la fertilidad usa racimos **preraleo**.
- [ ] Propuesto: comparar el cultivo sin mayúsculas en los filtros (hoy "VID" y "Vid" salen como dos opciones). Falta que Pablo confirme.
- [ ] Decidir si los registros viejos sin brotes con racimos deben dejar de marcar "Falta: brotes racimos" (criterio: fecha de corte a definir con Pablo).
- [ ] **Nota de zona horaria en la planilla**: en `setup()`, nota "Hora de Bolivia (UTC−4)" en los encabezados de las columnas con fecha y hora (`fecha_hora_registro`, `fecha_hora_gps`, `recibido_servidor`, `fecha_modificacion`, auditoría). Regla acordada: la app muestra horas en la hora del celular; las fechas de evento nunca se convierten. *Propuesto, falta confirmación de Pablo.* Cambia el servidor.
- [ ] **Revisar el umbral de GPS de 2 m** con la experiencia de campo (casi todos los registros preguntan "¿Guardar igual?"). Opción: subirlo o dejarlo solo como aviso de color.

## Documentación
- [ ] `docs/SISTEMA.md`: actualizar el encabezado (dice versión 2.4) y revisar contra la v2.13 (empresas, plantaciones, lotes activos).
- [ ] `docs/DEPLOY_CLOUDFLARE.md`: dejar solo lo vigente (Workers) y pasar la guía vieja de Pages a un anexo.

## Ideas para más adelante
- [ ] Zona horaria por empresa (solo si entra una empresa con mucha diferencia horaria).
- [ ] Publicación automática del servidor con clasp + GitHub (Pablo prefirió seguir pegando a mano; reconsiderar si hay errores de pegado).

## Hecho
- v2.48–v2.50 publicadas en la app real el 31/12/2026: **descargar el pronóstico de cosecha en Excel**, vigente + historial de los cuarteles con cambios, en las unidades elegidas, para todos los usuarios de la empresa. Sin cambios de servidor (2.47).
- v2.44–v2.47 publicadas en la app real el 31/12/2026: **corregir el pronóstico de cosecha** (kilos y calidad, observaciones obligatorias, permiso por finca), lista de calidades por empresa con "Otra", historial en la ficha y carga inicial obligatoria con Excel. Servidor 2.47: necesita `setup()` en la planilla real (columnas nuevas en Pronosticos).
- v2.43 publicada en la app real el 29/12/2026: Admin › Usuarios › **Descargar Excel** (usuario, nombre, empresa, rol, fincas, activo, bloqueado, versión, última sincronización, último acceso; sin PIN). Sin cambios de servidor.
- v2.32–v2.42 publicadas en la app real el 28/12/2026, **con Raleo**: momento Posraleo y Evaluación de raleo, Pronóstico de cosecha (carga por Excel, ficha, resumen por finca, cuartiles, mapa y peso de racimo), Seguimiento de madurez con tabla Brix y proyección a 14 días, rol LABORATORIO, Excel solo con datos cargados y botón Actualizar en Consulta. Servidor 2.42 pegado en la planilla real (confirmado por Pablo).
- v2.27–v2.31 publicadas en la app real el 18/12/2026 **sin Raleo** (pestaña Ubicación: ficha varietal, Buscar variedad, Ver finca, zoom, solo fincas habilitadas). Servidor real 2.31 = 2.21 + portainjerto y marco en `lotes_vigentes`. `pruebas` siguió como v2.32 (= lo mismo + Raleo).
- v2.24–v2.25 publicadas en la app real el 12/12/2026 (lista de cuarteles activos se actualiza sola; botón Instalar la app en el celular). Sin cambios de servidor.
- v2.23 publicada en la app real el 12/12/2026 (mapa por cuartiles; Empresa en la carga del admin). Sin cambios de servidor.
- v2.21–v2.22 publicadas en la app real el 12/12/2026 (CV, error y n necesario; filtro Indicador con atípicos en el mapa; nombre del lote en el mapa; usuario de solo consulta). Servidor 2.21 pegado en las dos planillas.
- v2.20 publicada en la app real el 11/12/2026 (fertilidad neta: columna con formato de fecha en la planilla real). Servidor 2.20: pegar en la planilla real + `setup()` + nueva versión.
- v2.18–v2.19 publicadas en la app real el 11/12/2026 (fertilidad bruta y neta). Servidor 2.18: pegar en la planilla real + `setup()` + nueva versión.
- v2.14 a v2.17 publicadas en la app real el 04/12/2026 (servidor real 2.17): descarga automática de la cosecha en curso con inicio por finca + cultivo, exportar a Excel de las fincas habilitadas, cultivo sin lista fija con filtro, mapa de avance del muestreo con polígonos GeoJSON.
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
