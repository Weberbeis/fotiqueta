# Fotiqueta – Interfaz

*Parte 03 del manual · Versión: V26.12.08 · volver al [índice](00_Uebersicht.md)*

## La interfaz – visión general

La ventana tiene tres partes: arriba la **cabecera** (carpeta de imágenes, modelo de IA, estado), a la izquierda la
**barra lateral** y a la derecha la **página** elegida. La barra lateral sigue el flujo de trabajo:

| Grupo | Página | Para qué |
|---|---|---|
| **FLUJO DE TRABAJO** | **Etiquetar fotos** | Elegir el modo, revisar opciones, iniciar la pasada, con cuatro subpestañas ([Etiquetar fotos](04_Fotos_taggen.md)). |
| | **Caras** | Aprender caras con nombre, buscar caras, confirmar sugerencias ([Caras y mascotas](05_Gesichter.md)). El indicador numérico muestra las caras pendientes en la carpeta de imágenes. |
| | **Mascotas** | Buscar perros y gatos, nombrar y reconocer sus propias mascotas ([Caras y mascotas](05_Gesichter.md)). El indicador numérico muestra los animales pendientes en la carpeta de imágenes. |
| | **Editor de etiquetas** | Editar a mano etiquetas, descripción y lugar de muchas fotos ([Editor de etiquetas](06_Tag_Editor.md)). |
| **HERRAMIENTAS** | **Copias de seguridad** | Recuperar pasadas y fotos sueltas ([Copias de seguridad](11_Sicherungen.md)). El indicador numérico muestra las pasadas que aún se pueden deshacer. |
| | **Limpiar carpeta** | Ordenar nombres de archivo, crear la estructura de carpetas `AAAA\MM` ([Limpiar carpeta](12_Ordner_bereinigen.md)). |
| **SISTEMA** | **Técnica y sistema** | Ajustes de una sola vez: servidor de IA, parámetros del modelo, rutas, programa (idioma, guardar, trasladar, restablecer) ([IA y contexto, modelos, técnica](10_KI.md)). |

Cada página empieza con un icono, un título y una línea que dice para qué sirve. Al lado, **«Ayuda sobre esta página ↗»**
abre la parte correspondiente de este manual, igual que la tecla **F1**, en el idioma del programa. En «Etiquetar fotos»
la ayuda sigue a la subpestaña elegida. Si el manual no está junto al programa, se abre la versión de GitHub.

**Uso general:**

- Para cada ajuste aparece una **sugerencia emergente** al pasar el ratón por encima, también sobre la etiqueta. Un
  **«?»** junto a una opción la explica con más detalle.
- Lo que no puede funcionar en el modo elegido aparece **en gris** (el valor se conserva), p. ej. «Modo comparación:
  nombre» en una pasada normal o todos los campos de IA si en «Técnica y sistema» está elegido «Sin IA».
- Los campos grises sin borde (p. ej. «Bibliotecas») solo muestran algo y no se pueden cambiar.
- Los ajustes se aplican al instante y se guardan por usuario de Windows; no hay botón «Guardar».
- La barra lateral, los botones y los enlaces también se manejan con el teclado: **Tab** cambia, **Enter** o la **barra
  espaciadora** activan.
- Con el tamaño inicial, cada página cabe en la ventana sin desplazarse. Si la ventana se hace más pequeña, la página
  recibe una barra de desplazamiento, solo cuando de verdad algo ya no cabe. La ventana no se puede estrechar demasiado,
  para que los botones, enlaces y textos sigan visibles (también con escala de Windows del 125 % o 150 %); las
  explicaciones largas se ajustan. El tamaño de pantalla necesario se explica en [Puesta en marcha](01_Installation.md),
  «Pantalla y escala de Windows».
- La ventana recuerda su tamaño, su posición y la última página elegida.
- **Idioma del programa:** alemán, inglés o español; se pregunta en el primer inicio y se puede cambiar después en
  **Técnica y sistema › Programa › Idioma** (tiene efecto tras reiniciar).
- Solo puede haber **una** ventana de Fotiqueta abierta; un segundo inicio trae al frente la ventana abierta.

## Cabecera

| Elemento | Función |
|---|---|
| Logotipo y nombre | Fotiqueta – el etiquetador de fotos local. |
| Carpeta de imágenes / Examinar … | Carpeta que se procesa, **con todas sus subcarpetas**. Vale para todas las páginas (etiquetar, buscar caras y animales, editor de etiquetas, limpiar carpeta, copias de seguridad). |
| Modelo de IA | Modelo de visión del servidor de IA elegido. Un clic en el campo abre la lista; Fotiqueta vuelve a consultar al servidor, así que los modelos recién descargados aparecen sin reiniciar. No se muestran los modelos de solo texto ni de embedding. |
| Comprobar | Vuelve a consultar el servidor de IA y ExifTool y actualiza la lista de modelos. |
| Indicador del servidor de IA | Verde **«LM Studio · 3 modelos»** (u «Ollama · …»), rojo si no se puede acceder al servidor, gris **«IA desactivada»** si en «Técnica y sistema» está elegido «Sin IA». |
| Indicador de ExifTool | Verde con el número de versión, rojo si falta ExifTool. |
| Manual / Novedades | Están a la derecha, en la línea del indicador de ExifTool. Abren este manual o las notas de la versión que están junto al programa; si falta el archivo, la versión de GitHub. |
| Buscar actualizaciones | Solo al hacer clic pregunta a GitHub por una versión más nueva y ofrece abrir la página de la versión. Solo se transmite la identificación del programa, ni fotos ni ajustes. |

## La página «Etiquetar fotos» en resumen

Arriba, el **selector de modo** elige entre *Pasada normal*, *Modo comparación* y *Solo analizar*; la línea de debajo
dice lo que hace el modo. A la derecha, un indicador muestra si las fotos están protegidas: verde **«Copia activa · se
puede deshacer»** en la pasada normal, azul **«Las fotos no cambian»** en el modo comparación y con «Solo analizar». Un
clic sobre él lleva a «Copias de seguridad».

Debajo hay cuatro **subpestañas**: **Pasada**, **IA y contexto**, **Palabras clave** y **Metadatos** (partes
[04](04_Fotos_taggen.md), [10](10_KI.md), [09](09_Schlagwoerter.md), [08](08_Metadaten_schreiben.md)). A la derecha, en
la misma fila, está la selección **«Idioma de las etiquetas»** (Deutsch, English, Español): en ese idioma escribe la IA.
Si el idioma de las etiquetas sigue al del programa (casilla en «Técnica y sistema › Programa»), la selección queda
bloqueada y aparece en gris «sigue al idioma del programa»; un clic lleva a la casilla ([IA y contexto](10_KI.md),
«Idioma de las etiquetas»).

Abajo sigue la **barra de acciones**:

| Botón | Efecto |
|---|---|
| **▶ Iniciar** / **■ Detener** | Un solo botón para ambas cosas. Durante una pasada se detiene tras la foto actual (después aparece brevemente en gris «Deteniendo …»); el registro y el informe se guardan. Justo después de iniciar queda bloqueado un segundo para que un doble clic no detenga de inmediato. |
| **Contraer** / **Expandir** | Contraer o expandir las opciones; contraídas, el registro ocupa toda la altura. Al iniciar una pasada se contraen solas y después se vuelven a expandir. |
| Abrir carpeta | Abre la carpeta de imágenes en el Explorador. |
| Abrir informe / Abrir comparación | Abre el informe más reciente o el resumen de comparación más reciente ([Revisar resultados](14_Hilfe.md)). |
| Fotos problemáticas | Ventana «Fotos problemáticas» ([Fotos problemáticas](07_Problemfotos.md)). |
| Editor de etiquetas | Ventana «Editor de etiquetas» para la carpeta de imágenes ([Editor de etiquetas](06_Tag_Editor.md)). |
| Asignar caras | Ventana «Asignar caras» ([Caras y mascotas](05_Gesichter.md)). |

## Valores de estado, progreso y registro

Debajo de la barra de acciones están los **valores de estado**, del inventario al principio de cada pasada:

| Valor | Significado |
|---|---|
| Imágenes en total | Todas las fotos de la carpeta de imágenes con sus subcarpetas (extensiones según los ajustes). |
| Pendientes | Fotos sin etiquetas de contenido y sin descripción, es decir, aún sin etiquetar. |
| Etiquetadas (cualquier programa) | Fotos con al menos una etiqueta de contenido o una descripción, sean de Fotiqueta o de otro programa (p. ej. un gestor de fotos). Los nombres de personas solos no cuentan. Pendientes + Etiquetadas = Imágenes en total. |
| Tiempo restante / por imagen | Durante la pasada: tiempo restante estimado y media por foto. |

Al final de una pasada que cambia fotos, los valores se actualizan al nuevo estado (línea de inventario tras la pasada en
el registro); en el modo comparación y con «Solo analizar» se quedan como estaban. Si después elige otra carpeta de imágenes, los
valores muestran «–» y la salida de la última pasada se borra: pertenecían a la carpeta anterior.

Debajo aparece durante la pasada una **barra de progreso** estrecha con la línea «Imagen x de y – aprox. … por imagen –
aprox. … restantes»; tras el mensaje del final de la pasada desaparece y la línea muestra «Listo». El tiempo por imagen es la media desde la primera imagen; las imágenes omitidas van rápido y no
cuentan. Al escribir nombres («Escribir en las fotos») la línea dice «Foto x de y». En tareas largas (aprender y buscar
caras, buscar animales) el tiempo restante se estima al principio con algo de margen y luego baja; poco antes del final
pone «casi terminado». A partir de 60 minutos el tiempo aparece en horas («1 h 12 min»). Los números grandes llevan punto
de millar (34.527); en los informes CSV, sin él.

El **registro** muestra el resultado de cada foto: [Hecho], [Comparación], [Omitida …], [Sin cambios] o [Error …]. Las
líneas largas se parten y se sangran para que las etiquetas y el lugar se lean sin desplazarse en horizontal.

**Lugar por foto:** cada línea termina claramente con uno de estos añadidos, así queda claro si a la **foto** le faltan
las coordenadas o si la **búsqueda de lugar** está desactivada:

| Añadido | Significado |
|---|---|
| Lugar: Pueblo Ejemplo, Austria | Lugar determinado a partir de los datos GPS. |
| Lugar: … (datos de carpeta) | Foto sin GPS, lugar de «Etiquetas fijas y lugar por carpeta» ([Editor de etiquetas](06_Tag_Editor.md)). |
| foto sin GPS | La foto no trae coordenadas (p. ej. cámara sin GPS, imagen de un mensajero). Las coordenadas de relleno 0, 0 de algunas aplicaciones también cuentan como «sin GPS». |
| búsqueda de lugar desactivada | La foto tiene coordenadas, pero la búsqueda de lugar está desactivada. |
| Lugar: OpenStreetMap no conoce ningún lugar aquí | OpenStreetMap respondió, pero no conoce ningún lugar en esas coordenadas (p. ej. en el mar); estado CSV «kein Ort gefunden». |
| Lugar: sin respuesta de OpenStreetMap | Sin conexión o tiempo agotado. |
| búsqueda de lugar desactivada tras errores | Desactivada para el resto de la pasada tras varios errores seguidos. |

Al final de la pasada, una línea resume cuántas fotos tenían GPS, cuántas recibieron un lugar y si la búsqueda de lugar
estaba desactivada; la columna CSV `Ortsdaten_Status` da el motivo por foto. Otros añadidos: «(reemplazadas: …)» para
etiquetas de IA anteriores que desaparecen y «(ajustadas: waller → Waller)» para sinónimos propios aplicados a etiquetas
existentes.

Al final de la pasada, el registro muestra en **«Revisar (N)»** la lista de fotos que conviene revisar; es más cómodo
hacerlo en la ventana [Fotos problemáticas](07_Problemfotos.md). La línea final informa «… terminado sin errores»
(verde) o el número de errores (rojo); una línea con «errores: 0» nunca es roja.

Además aparece un **resumen** en su propia ventana, bien estructurado: el resultado grande y en negrita, «Revisar» o una
interrupción como recuadro de color, la copia de seguridad en verde, lugar y ortografía cada uno en su línea y el informe
pequeño y en gris. Desde allí un botón le lleva directamente a las fotos problemáticas. Si la ventana estaba minimizada
al terminar la pasada, Fotiqueta parpadea en la barra de tareas.

**Registro de las herramientas:** las páginas «Caras», «Mascotas», «Copias de seguridad» y «Limpiar carpeta» tienen
abajo su propio registro plegable («▸ Mostrar registro»). Si hay suficiente sitio debajo del contenido, se despliega
solo. Los mensajes de progreso («Buscando caras: 1.250/17.788 fotos …») aparecen allí en **una sola** línea por fase,
que se va actualizando; así los avisos y el resultado no se pierden. Lo que está en curso se muestra siempre en la página
donde se inició; cambiar de página no interrumpe nada.

> **Los valores CSV se quedan en alemán:** los informes conservan sus nombres de columna y valores de estado en alemán
> (p. ej. «kein Ort gefunden»), para que Fotiqueta pueda volver a leerlos en cualquier idioma. Solo se traduce lo que se
> muestra en el programa.

---
