# Fotiqueta – Interfaz

*Parte 03 del manual · volver al [índice](00_Uebersicht.md)*

## La interfaz – visión general

La ventana tiene tres partes: arriba la **cabecera** (carpeta de imágenes, modelo de IA, estado), a la izquierda la
**barra lateral** y a la derecha la **página** elegida. La barra lateral sigue el flujo de trabajo: primero organizar,
luego reconocer y después revisar:

| Grupo | Página | Para qué | Indicador |
|---|---|---|---|
| **ORGANIZACIÓN** | **Comprobar carpeta** | Antes de etiquetar: ¿qué hay que hacer? Fotos duplicadas, nombres de archivo, lugar que falta, etiquetas; con recomendación, no cambia nada ([Comprobar carpeta](12_Ordner_bereinigen.md)). | Número de puntos pendientes tras la comprobación; ✓ cuando no queda ninguno. |
| | **Limpiar carpeta** | Ordenar nombres de archivo, crear la estructura de carpetas `AAAA\MM` ([Limpiar carpeta](12_Ordner_bereinigen.md)). | Número de archivos que aún habría que renombrar (más lo que sobra); ✓ cuando no queda nada por hacer. |
| | **Datos de carpeta** | Etiquetas fijas, álbumes y lugar por carpeta; abre directamente la ventana «Datos de carpeta» ([Datos de carpeta](06_Tag_Editor.md)). | ✓ en cuanto hay datos guardados (este paso es opcional). |
| **RECONOCIMIENTO** | **Etiquetar fotos** | Elegir el modo, revisar opciones, iniciar la pasada, con cuatro subpestañas ([Etiquetar fotos](04_Fotos_taggen.md)). En gris sin IA. | Número de fotos aún sin etiquetar; ✓ cuando todas están etiquetadas. |
| | **Caras** | Aprender caras con nombre, buscar caras, confirmar sugerencias ([Caras y mascotas](05_Gesichter.md)). | Caras pendientes en la carpeta de imágenes; ✓ cuando todo está buscado y asignado. |
| | **Mascotas** | Buscar perros y gatos, nombrar y reconocer sus propias mascotas ([Caras y mascotas](05_Gesichter.md)). | Animales pendientes; ✓ como en las caras. |
| **REVISIÓN** | **Editar etiquetas** | Abre directamente el editor de etiquetas: editar a mano etiquetas, descripción y lugar de muchas fotos ([Editar etiquetas](06_Tag_Editor.md)). | – |
| | **Álbumes** | Álbumes como etiqueta en el archivo: ordenar fotos sueltas, álbumes para carpetas enteras ([Álbumes](17_Alben.md)). | Número de álbumes distintos de los datos de carpeta; **!** amarillo mientras un cambio aún no esté en todas las fotos. |
| | **Índice de contenido** | Archivos HTML para el navegador: lo que hay en las fotos, por subcarpeta o para todas juntas ([Índice de contenido](18_Inhaltsverzeichnis.md)). | – |
| **HERRAMIENTAS** | **Copias de seguridad** | Recuperar pasadas y fotos sueltas ([Copias de seguridad](11_Sicherungen.md)). | Pasadas que aún se pueden deshacer. |
| **SISTEMA** | **Técnica y sistema** | Ajustes de una sola vez: servidor de IA, parámetros del modelo, rutas, programa (idioma, guardar, trasladar, fotos de ejemplo, Fotiqueta Albums, restablecer) ([IA y contexto, modelos, técnica](10_KI.md)). | – |

Los indicadores de la barra lateral muestran en qué punto del flujo está: un **número** para lo que aún queda pendiente
y una **✓** verde cuando el paso está hecho para la carpeta de imágenes. En «Datos de carpeta» y «Álbumes» aparece un **!**
amarillo mientras los datos guardados aún no estén en todas las fotos. Se mantiene también tras reiniciar, hasta que se
escriban con **Escribir en las fotos …** o en la próxima pasada. Un **…** azul indica dónde está trabajando Fotiqueta
en ese momento; después vuelve a aparecer el estado. Si un trabajo está **en pausa**, toda su entrada se ve amarilla con el
símbolo de pausa; así se ve desde cualquier página dónde se ha hecho la pausa (véase más abajo «Iniciar, pausa y
detener»).

Cada página empieza con un icono, un título y una línea que dice para qué sirve. Al lado, **«Ayuda sobre esta página ↗»**
abre la parte correspondiente de este manual, igual que la tecla **F1**, en el idioma del programa. En «Etiquetar fotos»
la ayuda sigue a la subpestaña elegida. Si el manual no está junto al programa, se abre la versión de GitHub.

**Uso general:**

- Para cada ajuste aparece una **sugerencia emergente** al pasar el ratón por encima, también sobre la etiqueta. Un
  **«?»** junto a una opción la explica con más detalle.
- Lo que no puede funcionar en el modo elegido aparece **en gris** (el valor se conserva), p. ej. «Modo comparación:
  nombre» en una pasada normal o todos los campos de IA si está elegido «Sin IA».
- Los **campos para contenido** (etiquetas, descripción, lugar) son de color azul claro y llevan un lápiz **✎**: ahí se
  escribe lo que va a las fotos.
- Las **ventanas propias** (editor de etiquetas, datos de carpeta, asignar caras o animales, fotos problemáticas,
  resumen de la pasada, revisión posterior) se abren justo encima de la ventana principal y con el mismo tamaño
  (maximizadas si la ventana principal lo está). Al cerrarlas, la ventana principal vuelve a quedar delante. Cada una de
  estas ventanas existe una sola vez: abrirla de nuevo la trae al frente. El **editor de etiquetas y los datos de
  carpeta** nunca están abiertos a la vez: al abrir uno se cierra el otro (con una pregunta si hay datos sin guardar);
  así nada se puede cambiar en dos sitios al mismo tiempo.
- Los **botones** resaltan la acción posible (en azul o verde oscuro). Si un clic no cambiaría nada –p. ej. «Guardar»
  justo después de guardar–, el botón está gris.
- **Pegar con protección:** Fotiqueta pega como máximo 100 caracteres por etiqueta, lugar o nombre. Si el texto copiado es más
  largo (por ejemplo, una página entera), no se pega nada y un mensaje explica por qué.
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
  **Técnica y sistema › Idioma** (tiene efecto tras reiniciar).
- Solo puede haber **una** ventana de Fotiqueta abierta; un segundo inicio trae al frente la ventana abierta.
- Si cierra Fotiqueta mientras todavía hay una tarea en marcha, aparece una pregunta con el nombre de la tarea:
  **Cancelar y cerrar** o **Seguir en marcha** (en la pasada de IA, **Detener y cerrar**; el registro y el CSV se
  guardan). Lo que ya está hecho, hecho queda.

## Cabecera

La cabecera tiene dos filas: arriba la **carpeta de imágenes**, el indicador de ExifTool y, a la derecha, los enlaces
**Manual**, **Novedades** y **Buscar actualizaciones**; debajo, el **modelo de IA** con **Elegir …** y el indicador del
servidor de IA. La fila «Modelo de IA» solo está activa en las páginas que necesitan IA («Etiquetar fotos» y «Técnica y
sistema»); en todas las demás aparece en gris, y el indicador muestra su estado en gris en lugar de en color de semáforo
(sin IA, solo «Sin IA»). El ajuste en sí no cambia.

| Elemento | Función |
|---|---|
| Logotipo y nombre | Fotiqueta – el etiquetador de fotos local. |
| Carpeta de imágenes / Examinar … | Carpeta que se procesa, **con todas sus subcarpetas**. Vale para todas las páginas (etiquetar, buscar caras y animales, editor de etiquetas, datos de carpeta, limpiar carpeta, copias de seguridad). |
| Modelo de IA | Modelo de visión del servidor de IA elegido. Un clic en el campo abre la lista; Fotiqueta vuelve a consultar al servidor, así que los modelos recién descargados aparecen sin reiniciar. No se muestran los modelos de solo texto ni de embedding. Sin IA aparece en gris **«Sin IA – no hace falta modelo»**; el modelo elegido se recuerda. Si el servidor **no está accesible** o no tiene ningún modelo, el campo queda vacío; su elección sigue guardada y vuelve a aparecer en cuanto el servidor la ofrezca. |
| Elegir … | Abre la pequeña pregunta **«Elegir la IA»**: LM Studio, Ollama o **Sin IA** y, debajo, el modelo (la lista del servidor elegido se obtiene al momento; en verde «N modelos encontrados» o en rojo «No responde – inicie el servidor»). **Aplicar** cambia el mismo ajuste que en «Técnica y sistema» y vuelve a consultar el servidor de IA y ExifTool. |
| Indicador del servidor de IA | Verde **«LM Studio · 3 modelos»** (u «Ollama · …»), rojo si no se puede acceder al servidor, gris **Sin IA – activar con «Elegir …»** si no hay ninguna IA elegida. |
| Indicador de ExifTool | Verde con el número de versión, rojo si falta ExifTool. |
| Manual / Novedades | Están arriba a la derecha, en la fila de la carpeta de imágenes. Abren este manual o las notas de la versión que están junto al programa; si falta el archivo, la versión de GitHub. |
| Buscar actualizaciones | Solo al hacer clic pregunta a GitHub por una versión más nueva y ofrece abrir la página de la versión. Solo se transmite la identificación del programa, ni fotos ni ajustes. |

## La página «Etiquetar fotos» en resumen

Arriba, el **selector de modo** elige entre *Pasada normal*, *Modo comparación* y *Solo analizar*; la línea de debajo
dice lo que hace el modo. A la derecha, un indicador muestra si las fotos están protegidas: verde **«Copia activa · se
puede deshacer»** en la pasada normal, azul **«Las fotos no cambian»** en el modo comparación y con «Solo analizar». Un
clic sobre él lleva a «Copias de seguridad».

Debajo hay cuatro **subpestañas**: **Pasada**, **IA y contexto**, **Palabras clave** y **Metadatos** (partes
[04](04_Fotos_taggen.md), [10](10_KI.md), [09](09_Schlagwoerter.md), [08](08_Metadaten_schreiben.md)). A la derecha, en
la misma fila, está la selección **«Idioma de las etiquetas»** (Deutsch, English, Español): en ese idioma escribe la IA.
Si el idioma de las etiquetas sigue al del programa (casilla en «Técnica y sistema › Idioma»), la selección queda
bloqueada y aparece en gris «sigue al idioma del programa»; un clic lleva a la casilla ([IA y contexto](10_KI.md),
«Idioma de las etiquetas»).

Abajo sigue la **barra de acciones**:

| Botón | Efecto |
|---|---|
| **▶ Iniciar** / **Pausa** / **▶ Continuar** | El botón grande de la izquierda: inicia la pasada, luego se convierte en **Pausa** (amarillo) y, durante la pausa, en **▶ Continuar**. La pausa actúa antes de la siguiente foto. Justo después de iniciar queda bloqueado un segundo para que un doble clic no haga una pausa enseguida. En las tareas sin pausa (escribir desde el editor de etiquetas, los datos de carpeta o las caras) aparece en gris. |
| **■ Detener** | A la derecha, en rojo, solo durante una pasada: se detiene tras la foto actual (después aparece brevemente en gris «Deteniendo …»), también desde la pausa; el registro y el informe se guardan. |
| **Contraer** / **Expandir** | Contraer o expandir las opciones; contraídas, el registro ocupa toda la altura. Al iniciar una pasada se contraen solas y después se vuelven a expandir. |
| Abrir carpeta | Abre la carpeta de imágenes en el Explorador. |
| Abrir comparación | Abre el resumen de comparación más reciente ([Revisar resultados](14_Hilfe.md)). |
| Índice | Abre en el navegador el **índice de contenido** de la carpeta de imágenes: lo que había en las fotos cuando se creó por última vez. En gris mientras no exista ([Índice de contenido](18_Inhaltsverzeichnis.md)). |
| Ver resumen | Ventana «Resumen de la pasada»: lo que una pasada cambió en cada foto, antes y después ([Etiquetar fotos](04_Fotos_taggen.md)). |
| Fotos problemáticas | Ventana «Fotos problemáticas» ([Fotos problemáticas](07_Problemfotos.md)). |

El editor de etiquetas y «Asignar caras» se abren desde la barra lateral (**Editar etiquetas**, **Caras**).

## Iniciar, pausa y detener

Allí donde Fotiqueta trabaja durante más tiempo, el manejo es el mismo: a la **izquierda**, el botón **▶ Iniciar**, que
mientras trabaja se convierte en **Pausa** (amarillo) y durante la pausa en **▶ Continuar** (azul); a la **derecha**,
siempre **■ Detener** (rojo). Hay pausa en la pasada de IA, en «Comprobar carpeta», en «Buscar duplicados» y al buscar y
aprender en las páginas «Caras» y «Mascotas» (también en la búsqueda de caras y mascotas al final de una pasada de IA).
Al escribir en las fotos solo existe «Detener»: se hace de una vez.

- Fotiqueta se detiene **antes del siguiente archivo** y continúa exactamente allí. En un portátil ahorra batería, o
  deja libres la tarjeta gráfica y el disco para otras cosas.
- La pausa **no cuenta para el tiempo restante** ni para el tiempo por imagen.
- Durante la pausa, la línea de estado muestra en amarillo **«En pausa · …»** y la entrada de la página en la barra
  lateral aparece entera en amarillo con el símbolo de pausa. En cualquier otra página aparecen junto a la línea de
  estado los botones pequeños **▶ Continuar** y **■ Detener**; así no hace falta volver a la página donde hizo la pausa.
- **■ Detener** termina el trabajo también desde la pausa; lo que ya está terminado, terminado queda.

## Valores de estado, progreso y registro

Debajo de la barra de acciones están los **valores de estado**, del inventario al principio de cada pasada:

| Valor | Significado |
|---|---|
| Imágenes en total | Todas las fotos de la carpeta de imágenes con sus subcarpetas (extensiones según los ajustes). |
| **Pendientes** (azul) | Durante la pasada: cuántas fotos faltan; baja con cada foto (en la pasada de prueba, hasta el objetivo). Antes y después de la pasada, «–». |
| **Tiempo restante / por imagen** (azul) | Durante la pasada: tiempo restante estimado (p. ej. «aprox. 3 min») y media por foto. |
| Con etiquetas (cualquier programa) | Fotos con al menos una etiqueta de contenido o una descripción, sean de Fotiqueta o de otro programa (p. ej. un gestor de fotos). Los nombres de personas, los álbumes y lo que solo procede de los datos de carpeta (lugar, etiquetas fijas) no cuentan. Sin etiquetas + Con etiquetas = Imágenes en total. |
| Sin etiquetas | Fotos sin etiquetas de contenido y sin descripción, es decir, aún sin etiquetar. Es el estado al empezar la pasada, no lo que falta de la pasada. |

Durante la pasada, los tres valores que cambian tienen fondo azul claro y marco azul; «Pendientes» se
ilumina un momento en verde cuando termina una foto. Estos valores también avanzan al escribir sin IA (editor de etiquetas,
datos de carpeta, nombres); el total de imágenes indica entonces las fotos de esa tarea.

Al final de una pasada que cambia fotos, los valores se actualizan al nuevo estado (línea de inventario tras la pasada en
el registro); en el modo comparación y con «Solo analizar» se quedan como estaban. Si después elige otra carpeta de imágenes, los
valores muestran «–» y la salida de la última pasada se borra: pertenecían a la carpeta anterior.

Debajo aparece durante la pasada una **barra de progreso** estrecha con la línea «Imagen x de y»; el tiempo restante y
el tiempo por imagen están en las casillas de arriba. Tras el mensaje del final de la pasada la barra desaparece y la
línea muestra «Listo». El tiempo por imagen es la media desde la primera imagen; las imágenes omitidas van rápido y no
cuentan. También tareas como escribir desde el editor de etiquetas o desde los datos de carpeta pliegan las opciones y
luego las vuelven a desplegar. Al escribir nombres («Escribir en las fotos») la línea dice «Foto x de y». En tareas largas (aprender y buscar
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
| Lugar: … (datos de carpeta) | Foto sin GPS, lugar de los datos de carpeta ([Datos de carpeta](06_Tag_Editor.md)). |
| foto sin GPS | La foto no trae coordenadas (p. ej. cámara sin GPS, imagen de un mensajero). Las coordenadas de relleno 0, 0 de algunas aplicaciones también cuentan como «sin GPS». |
| búsqueda de lugar desactivada | La foto tiene coordenadas, pero la búsqueda de lugar está desactivada. |
| Lugar: OpenStreetMap no conoce ningún lugar aquí | OpenStreetMap respondió, pero no conoce ningún lugar en esas coordenadas (p. ej. en el mar); estado CSV «kein Ort gefunden». |
| Lugar: sin respuesta de OpenStreetMap | Sin conexión o tiempo agotado. |
| búsqueda de lugar desactivada tras errores | Desactivada para el resto de la pasada tras varios errores seguidos. |

Al final de la pasada, una línea resume cuántas fotos tenían GPS, cuántas recibieron un lugar y si la búsqueda de lugar
estaba desactivada; la columna CSV `Ortsdaten_Status` da el motivo por foto. Otros añadidos: «(reemplazadas: …)» para
etiquetas de IA anteriores que desaparecen y «(ajustadas: atún → Atún)» para sinónimos propios aplicados a etiquetas
existentes.

Al final de la pasada, el registro muestra en **«Revisar (N)»** la lista de fotos que conviene revisar; es más cómodo
hacerlo en la ventana [Fotos problemáticas](07_Problemfotos.md). La línea final informa «… terminado sin errores»
(verde) o el número de errores (rojo); una línea con «errores: 0» nunca es roja.

Además aparece un **resumen** en su propia ventana, bien estructurado: el resultado grande y en negrita, «Revisar» o una
interrupción como recuadro de color, la copia de seguridad en verde, lugar y ortografía cada uno en su línea y el informe
pequeño y en gris. Desde allí un botón le lleva directamente a las fotos problemáticas. Si la ventana estaba minimizada
al terminar la pasada, Fotiqueta parpadea en la barra de tareas. Más sobre el resumen, el resumen de la pasada y el
índice de contenido: [Etiquetar fotos](04_Fotos_taggen.md).

**Registro de las herramientas:** las páginas «Comprobar carpeta», «Limpiar carpeta», «Caras», «Mascotas» y «Copias de seguridad» tienen
abajo su propio registro plegable («▸ Mostrar registro»). Si hay suficiente sitio debajo del contenido, se despliega
solo. Cuando está plegado, el resultado de la última tarea aparece al lado. Los mensajes de progreso («Buscando caras: 1.250/17.788 fotos …») aparecen allí en **una sola** línea por fase,
que se va actualizando; así los avisos y el resultado no se pierden. Lo que está en curso se muestra siempre en la página
donde se inició; cambiar de página no interrumpe nada.

> **Los valores CSV se quedan en alemán:** los informes conservan sus nombres de columna y valores de estado en alemán
> (p. ej. «kein Ort gefunden»), para que Fotiqueta pueda volver a leerlos en cualquier idioma. Solo se traduce lo que se
> muestra en el programa.

---
