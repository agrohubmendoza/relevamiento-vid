# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## Para la próxima versión
- [ ] **v2.27 en `pruebas`** (falta "publicalo"): pestaña nueva **Ubicación** (navegación con el GPS): dice en qué finca y cuartel estás (variedad, selección, año, ha, distancia al borde), avisa si el borde está más cerca que el error del GPS, fuera de los cuarteles indica el más cercano con metros y rumbo, mapa de la finca con tu punto (Acercar / Ver finca entera) y botones para cargar Fenología/Equilibrio/Raleo en ese cuartel. Funciona sin señal (polígonos guardados en el equipo); mantiene la pantalla encendida. La ven todos los roles (también CONSULTA). Sin cambios de servidor. Se monta sobre la v2.26.
- [ ] **v2.28 en `pruebas`** (falta "publicalo"): en **Ubicación**, tocando un cuartel del mapa aparece su **ficha varietal** (cultivo, variedad, selección/clon, portainjerto, año y edad, superficie, marco y densidad, estado) y filtro **Buscar variedad** (sus cuarteles en azul, el resto con borde punteado, con cantidad y ha). El punto del GPS pasa a naranja. **Cambia el servidor (2.28)**: `lotes_vigentes` devuelve además portainjerto y distancias (sin esto la ficha sale sin portainjerto ni marco). Incluye lo de la 2.26: pegar en la planilla de prueba + `setup()` + nueva versión; con el "publicalo", lo mismo en la real antes de `main`.
- [ ] **v2.31 en `pruebas`** (falta "publicalo"): **Ubicación** con zoom: botones **+** y **−**, pellizcar con dos dedos, arrastrar para mover y rueda del mouse. El botón de arriba vuelve a la vista normal. Sin cambios de servidor.
- [ ] Manual de uso (v2.27–v2.31): sección **Ubicación** completa (tarjeta, mapa, Ver finca, Buscar variedad, ficha del cuartel, zoom, botones Cargar en este cuartel).
- [ ] **v2.30 en `pruebas`** (falta "publicalo"): **Ubicación** con selector **Ver finca** (Según el GPS o una finca habilitada; aparece con 2 o más fincas). Fuera de la finca muestra la distancia y el rumbo al cuartel más cercano de esa finca y **no achica la finca** para incluir el punto (si el punto queda fuera del mapa no se ve; una línea punteada marca hacia dónde estás). "Acercar a mi ubicación" solo dentro de un cuartel o a menos de 150 m. La ficha se abre también tocando cuarteles sin relleno (punteados). Sin cambios de servidor.
- [ ] **v2.29 en `pruebas`** (falta "publicalo"): **Ubicación** muestra solo las **fincas habilitadas** del usuario (admin: todas; rol CONSULTA: las de su empresa, porque no tiene fincas asignadas). Sin cambios de servidor.
- [ ] Manual de uso (v2.28): **Ubicación** › ficha del cuartel y Buscar variedad.
- [ ] Manual de uso (v2.27): sección nueva **Ubicación** (qué muestra, aviso de borde, botones "Cargar en este cuartel", hace falta abrirla una vez con señal).
- [ ] **v2.26 en `pruebas`** (falta "publicalo"): momento **Posraleo** en Equilibrio (metros, brotes, brotes con racimos, racimos; Claro o Planta) y pestaña nueva **Raleo** (Evaluación de raleo, hoja `Raleo` aparte, muestra la tasa de raleo al cargar). Las dos con tarjetas y cajas en Consulta, Excel e importación. **Cambia el servidor (2.26)**: pegar en la planilla de prueba + `setup()` + nueva versión; con el "publicalo", lo mismo en la real antes de `main`.
- [ ] Manual de uso (v2.26): **Equilibrio** (momento Posraleo), sección nueva **Raleo** y **Consulta** (Tabla "Evaluación de raleo").
- [ ] Confirmar con Pablo: en Raleo los índices por metro usan **metros totales** (y aparte "Brotes/m de cordón"); la fertilidad usa racimos **preraleo**.
- [ ] Manual de uso (v2.25): sección **Instalar la app** (botón en el ingreso y en Cuenta, franja arriba).
- [ ] Manual de uso (v2.23): **Consulta › Mapa** (colores por cuartiles: rojo < Q1, amarillo > Q3) y **Fenología/Equilibrio** (selector Empresa del admin).
- [ ] Propuesto: comparar el cultivo sin mayúsculas en los filtros (hoy "VID" y "Vid" salen como dos opciones). Falta que Pablo confirme.
- [ ] Manual de uso (v2.18–v2.22): **Consulta › tarjetas** ("Racimos/brote" → "Fertilidad bruta", nueva "Fertilidad neta", CV, error, n necesario), **Consulta › Filtros › Indicador**, **Consulta › Mapa** (colores de atípicos) y **Admin › Usuarios** (rol CONSULTA).
- [ ] Manual de uso: **Consulta › Mapa**: tocando un cuartel se ve su nombre y sus datos (v2.22).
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
- v2.24–v2.25 publicadas en la app real el 12/12/2026 (lista de cuarteles activos se actualiza sola; botón Instalar la app en el celular). Sin cambios de servidor.
- v2.23 publicada en la app real el 12/12/2026 (mapa por cuartiles; Empresa en la carga del admin). Sin cambios de servidor.
- v2.21–v2.22 publicadas en la app real el 12/12/2026 (CV, error y n necesario; filtro Indicador con atípicos en el mapa; nombre del lote en el mapa; usuario de solo consulta). Servidor 2.21 pegado en las dos planillas.
- v2.20 publicada en la app real el 11/12/2026 (fertilidad neta: columna con formato de fecha en la planilla real). Servidor 2.20: pegar en la planilla real + `setup()` + nueva versión.
- v2.18–v2.19 publicadas en la app real el 11/12/2026 (fertilidad bruta y neta). Servidor 2.18: pegar en la planilla real + `setup()` + nueva versión.
- v2.14 a v2.17 publicadas en la app real el 04/12/2026 (servidor real 2.17): descarga automática de la cosecha en curso con inicio por finca + cultivo, exportar a Excel de las fincas habilitadas, cultivo sin lista fija con filtro, mapa de avance del muestreo con polígonos GeoJSON.
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
