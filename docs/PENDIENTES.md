# Pendientes — Relevamiento Viñedo

Lista única de ideas y pedidos. Pablo puede agregar líneas acá en cualquier momento (o pedírselo a Claude).
Al empezar una versión, se toman **varios pendientes del mismo tema juntos** y se marcan con la versión.
Cuando algo se publica en la app real, se mueve a "Hecho".

## Para la próxima versión
- [ ] **v2.42** (en `pruebas`; **cambia el servidor a 2.42**, sin `setup()`): rol **LABORATORIO** (carga solo Madurez y la tabla Brix; ve todo), la tabla Brix la suben solo LABORATORIO y ADMIN, Exportar a Excel solo con datos cargados, Ubicación muestra toda la empresa a todos.
- [ ] Manual de uso (v2.42): **Usuarios y permisos**, **Exportar a Excel**, **Tabla de conversión** y **Ubicación**.
- [ ] **v2.41** (en `pruebas`): después de importar, Consulta se actualiza sola; botón **Actualizar** junto a la fecha de descarga (sumarlo al manual, Consulta).
- [ ] **v2.40** (en `pruebas`, falta que Pablo la pruebe y "publicalo"): curva por cuartel, filtro Calidad y proyección a 14 días en Consulta › Seguimiento de madurez. No cambia el servidor (sigue el 2.39).
- [ ] Manual de uso (v2.40): en **Consulta › Seguimiento de madurez** agregar curva del cuartel, filtro Calidad y proyección.
- [ ] **v2.39** (falta probar en `pruebas` y "publicalo"): **Seguimiento de madurez**. Pestaña Madurez, tabla de conversión Brix → Baumé / alcohol por empresa y cultivo, y en Consulta tarjeta, gráfico de cajas por fecha y mapa con los cuarteles sin muestra en la semana. **Cambia el servidor (2.39)**: pegar en la planilla de prueba + `setup()` + nueva versión.
- [ ] Confirmar con Pablo (madurez): peso de racimos = total de la muestra en gramos; AT y AM en g/L; sin GPS.
- [ ] Manual de uso (v2.39): sección nueva **Madurez**, **Consulta › Tabla de conversión** y **Consulta › Seguimiento de madurez**.
- [ ] **v2.34 en `pruebas`** (falta "publicalo"): **Pronóstico de cosecha**. Hoja nueva `Pronosticos`; carga en Consulta › Pronóstico de cosecha con la planilla Excel que baja la app (cuarteles activos de las fincas habilitadas en filas; se completan plantas_inventario, kg_totales, calidad, fecha_pronostico). Se aceptan solo cuarteles de las fincas habilitadas (el resto se rechaza fila por fila). Cada carga es una versión nueva; la ficha del cuartel (Ubicación) muestra la última de la cosecha en curso: calidad, rendimiento (kg/ha, qq/ha, qq bolivianos/ha, kg/planta), kilos totales, plantas teóricas (según el marco), plantas de inventario y fecha. No se edita en la app. **Cambia el servidor (2.34)**: pegar en la planilla de prueba + `setup()` + nueva versión. Si se publica antes que Raleo, hay que armar el servidor real sin Raleo (como con la 2.31).
- [ ] **v2.35 en `pruebas`** (con la 2.34; sin cambios de servidor): en Ubicación, **tarjeta resumen del pronóstico** de la finca dibujada (producción total y rendimiento medio ponderado en kg, qq o qq bolivianos según la unidad, cuarteles y superficie con pronóstico, plantas, reparto por calidad) con **diagrama de cajas** del rendimiento por cuartel y atípicos; filtro nuevo **Calidad** (junto a Buscar variedad, pinta en azul en el mapa); con variedad y/o calidad elegidas, la tarjeta es de esa selección.
- [ ] **v2.36 en `pruebas`** (sin cambios de servidor): con un cuartel tocado se ve **solo su ficha** (se oculta la tarjeta de la finca); la ficha dice en qué **cuartil** cae su rendimiento entre los cuarteles de la misma finca, **variedad y calidad** (mínimo 3), con caja y marca naranja. Las cajas usan la unidad elegida (por superficie o por planta).
- [ ] **v2.37 en `pruebas`** (sin cambios de servidor): la ficha del cuartel estima el **peso de racimo (g)** = kilos pronosticados ÷ (racimos/m medidos × metros de hilera = superficie·10.000/distancia entre hileras), con el **error** de la media de racimos/m (IC 95%, ±%) y una barra con el intervalo. Usa el último momento medido con racimos (Prefloración, Posfloración, Posraleo o Cosecha) de la cosecha en curso. Ubicación ahora también descarga sola los datos de la cosecha (como Consulta).
- [ ] **v2.38 en `pruebas`** (sin cambios de servidor): en Ubicación el mapa pinta cada cuartel de la selección (finca y/o variedad y/o calidad) según el cuartil de su rendimiento en la unidad elegida: **rojo** mín.–Q1, **amarillo** Q1–mediana, **verde** mediana–Q3, **azul** Q3–máx. (mínimo 3 cuarteles con pronóstico, como la caja); blanco = de la selección sin pronóstico; punteado = fuera de la selección. Leyenda con los rangos bajo el mapa.
- [ ] Confirmar con Pablo: qq = 100 kg y **qq boliviano = 46 kg** (100 libras); kg/planta usa plantas de inventario y, si faltan, las teóricas.
- [ ] Manual de uso (v2.34–v2.35): **Consulta › Pronóstico de cosecha** (bajar planilla, completar, cargar) y **Ubicación** (tabla del pronóstico en la ficha, tarjeta resumen de la finca con diagrama de cajas, filtro Calidad, colores del mapa por cuartil, cuartil y peso de racimo en la ficha).
- [ ] **v2.33 en `pruebas`** (falta "publicalo"; se puede publicar sin Raleo como se hizo con la 2.31): la ficha del cuartel muestra siempre Portainjerto y Marco ("sin cargar en Lotes" si están vacíos); si no llegan del servidor avisa y ofrece **Actualizar datos**; al entrar a Ubicación vuelve a pedir la lista si la guardada es de un servidor viejo. Caso 19/12: en la de prueba no aparecían portainjerto ni marco. Sin cambios de servidor.
- [ ] Manual de uso (v2.27–v2.31): sección nueva **Ubicación** (tarjeta, mapa, Ver finca, Buscar variedad, ficha del cuartel, zoom, botones Cargar en este cuartel).
- [ ] **Raleo en `pruebas` como v2.32** (Pablo pidió **no publicarlo todavía**; v2.26 + Ubicación). Al publicarlo: pegar el `Code.gs` de `pruebas` (servidor 2.32, incluye Raleo y la ficha) en la real + `setup()` + nueva versión, y recién después merge de `pruebas` en `main`. Contenido original de la v2.26: momento **Posraleo** en Equilibrio (metros, brotes, brotes con racimos, racimos; Claro o Planta) y pestaña nueva **Raleo** (Evaluación de raleo, hoja `Raleo` aparte, muestra la tasa de raleo al cargar). Las dos con tarjetas y cajas en Consulta, Excel e importación. **Cambia el servidor (2.26)**: pegar en la planilla de prueba + `setup()` + nueva versión; con el "publicalo", lo mismo en la real antes de `main`.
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
- v2.27–v2.31 publicadas en la app real el 18/12/2026 **sin Raleo** (pestaña Ubicación: ficha varietal, Buscar variedad, Ver finca, zoom, solo fincas habilitadas). Servidor real 2.31 = 2.21 + portainjerto y marco en `lotes_vigentes`. `pruebas` siguió como v2.32 (= lo mismo + Raleo).
- v2.24–v2.25 publicadas en la app real el 12/12/2026 (lista de cuarteles activos se actualiza sola; botón Instalar la app en el celular). Sin cambios de servidor.
- v2.23 publicada en la app real el 12/12/2026 (mapa por cuartiles; Empresa en la carga del admin). Sin cambios de servidor.
- v2.21–v2.22 publicadas en la app real el 12/12/2026 (CV, error y n necesario; filtro Indicador con atípicos en el mapa; nombre del lote en el mapa; usuario de solo consulta). Servidor 2.21 pegado en las dos planillas.
- v2.20 publicada en la app real el 11/12/2026 (fertilidad neta: columna con formato de fecha en la planilla real). Servidor 2.20: pegar en la planilla real + `setup()` + nueva versión.
- v2.18–v2.19 publicadas en la app real el 11/12/2026 (fertilidad bruta y neta). Servidor 2.18: pegar en la planilla real + `setup()` + nueva versión.
- v2.14 a v2.17 publicadas en la app real el 04/12/2026 (servidor real 2.17): descarga automática de la cosecha en curso con inicio por finca + cultivo, exportar a Excel de las fincas habilitadas, cultivo sin lista fija con filtro, mapa de avance del muestreo con polígonos GeoJSON.
- v2.4 a v2.13 publicadas en la app real el 03/12/2026 (entorno de prueba, actualización automática, selección, plantaciones, lotes activos, posfloración, rangos, cajas, faltantes/atípicos, empresas).
