# Fotiqueta – Etiquetar fotos

*Parte 04 del manual · volver al [índice](00_Uebersicht.md)*

## Página «Etiquetar fotos» – subpestaña «Pasada»

La página «Etiquetar fotos» es el corazón de Fotiqueta: aquí elige el **modo**, revisa las opciones en cuatro
subpestañas e inicia la pasada. La estructura, la barra de acciones, los valores de estado y el registro se describen en
[Interfaz](03_Oberflaeche.md); esta parte explica el modo y la subpestaña **Pasada**. Las demás subpestañas:
[IA y contexto](10_KI.md), [Palabras clave](09_Schlagwoerter.md), [Metadatos](08_Metadaten_schreiben.md).

### Modo

| Modo | Efecto |
|---|---|
| **Pasada normal** | La IA analiza y se escriben las etiquetas y la descripción, **siempre con copia de seguridad**; cualquier pasada se puede deshacer en «Copias de seguridad». Indicador a la derecha: verde «Copia activa · se puede deshacer». |
| **Modo comparación** | La IA analiza, los resultados solo van al informe y a `_Modellvergleich_Uebersicht.csv`. **Las fotos no cambian.** Haga una pasada por modelo. En «Desarrollo», opcionalmente un **nombre**, p. ej. «sin plantilla», para comparar ajustes con el mismo modelo. |
| **Solo analizar** | Solo cuenta qué fotos ya tienen etiquetas y escribe un informe. **No se cambia nada** y no hace falta servidor de IA. Si en «Técnica y sistema» está elegido **«Sin IA»**, es el único modo posible; los otros dos aparecen entonces en gris. Las opciones para omitir y los datos de lugar aparecen en gris: solo actúan cuando la IA mira las fotos. |

Lo que no puede funcionar en el modo elegido aparece en gris, p. ej. el nombre fuera del modo comparación.

### Desarrollo

| Ajuste | Efecto / recomendación |
|---|---|
| Modo comparación: nombre (opcional) | Solo en modo comparación: añadido al nombre del modelo en el resumen de comparación. |
| Pasada de prueba: parar tras [N] imágenes procesadas | **Activada** con 3 imágenes en el primer inicio. Se cuentan las fotos realmente procesadas (en modo comparación, las analizadas); las omitidas no cuentan. Desactívela para la carpeta entera. |
| Guardar al final: ✓ Resumen de la pasada ✓ Índice de contenido | Por defecto: ambos activos. El **resumen de la pasada** (HTML junto al informe CSV) muestra lo que la pasada cambió en cada foto; el **índice de contenido** muestra lo que hay ahora en las fotos (vea más abajo «Resumen de la pasada e índice de contenido»). Con «Solo analizar» el resumen de la pasada está en gris; el índice de contenido se crea en todos los modos. |
| Buscar las caras al etiquetar | Busca las caras tras la última foto. Es la misma casilla que en la página «Caras» ([Caras y mascotas](05_Gesichter.md)): un cambio vale en los dos sitios. Con «Solo analizar» está en gris; en modo comparación aparece al lado «no en modo comparación» mientras no se active aparte en la página «Caras». |
| Buscar las mascotas al etiquetar | Lo mismo para perros y gatos: la misma casilla que en la página «Mascotas». |
| Apagar el ordenador al terminar | Para pasadas largas de noche. Vale **solo para la siguiente pasada** (no se guarda). Solo se apaga tras una pasada terminada con normalidad, no si usted pulsa *Detener*, con **2 minutos de aviso** y el botón **Cancelar apagado** (después aparece el resumen). El resultado y el informe quedan guardados. **En el siguiente inicio** Fotiqueta muestra una vez el resumen de esa pasada –«La última pasada terminó esta noche a las 03:12 …»– con los mismos botones que al final de una pasada. |

### ¿Qué imágenes omitir?

| Ajuste | Efecto / recomendación |
|---|---|
| **Omitir imágenes ya etiquetadas con este modelo de IA** | Por defecto: activado. Una pasada repetida con el mismo modelo solo da etiquetas distintas, no mejores. Con un modelo nuevo, las fotos se vuelven a etiquetar automáticamente ([IA y contexto, modelos, técnica](10_KI.md)). Desactívelo si sinónimos o reglas modificados deben aplicarse a fotos ya etiquetadas. En gris en el modo comparación: una comparación revisa a propósito también las fotos ya etiquetadas con este modelo. |
| Omitir todas las imágenes ya etiquetadas | Se omiten las fotos con etiquetas o descripción (también de otros programas); las personas solas y los datos de carpeta solos no cuentan (lo dice la sugerencia de la casilla). Para añadir fotos nuevas. |
| Omitir todas las imágenes editadas por Fotiqueta | Para continuar tras una interrupción. |
| **Omitir sin IA fotos casi negras, blancas, monocolor o totalmente desenfocadas** | Por defecto: activado. Antes de la IA, cada foto pasa una breve comprobación técnica. Las tomas accidentales (p. ej. disparadas en el bolsillo, dedo delante del objetivo) no cambian, van a las fotos problemáticas y no cuentan como errores de IA. |
| **Avisar de imágenes posiblemente desenfocadas** + **límite** | Por defecto: activado, límite 180. Las fotos desenfocadas se etiquetan igualmente, pero aparecen en el informe y en las fotos problemáticas con su valor de nitidez. También puede avisarse de un desenfoque buscado (niebla, noche, fondo). Límite más alto = más avisos. |

Las fotos muy grandes (p. ej. de 200 megapíxeles de móviles nuevos) se procesan con normalidad; para ello se leen
reducidas.

### Datos de carpeta

Hay cosas que solo sabe quien hizo las fotos: qué se ve en las fotos de una carpeta («atún», no «carpa»), con qué
ocasión se hicieron o dónde, si la cámara no tenía GPS. Eso se indica en los **datos de carpeta**: etiquetas fijas, álbumes y
el lugar para fotos sin GPS, por carpeta y para todas sus subcarpetas. El botón **Datos de carpeta …** del marco «Datos de
carpeta (también subcarpetas)» abre la misma ventana que la página **Datos de carpeta** de la barra lateral; en el
editor de etiquetas, los datos están a la izquierda, debajo del árbol de carpetas.

- Las etiquetas fijas y los álbumes van a **cada** foto de la carpeta en cada pasada, y el lugar, a las fotos **sin
  GPS**; etiquetas y lugar van también a la IA como pista. También las fotos que la pasada omite («ya etiquetadas con
  este modelo», «ya etiquetadas») reciben los datos que les faltan, sin consultar a la IA y solo lo que falta; el
  informe pone «Ordner-Angaben nachgetragen (ohne KI)» (datos de carpeta añadidos sin IA). Un álbum quitado de los datos
  lo vuelve a quitar la pasada. En una prueba con una carpeta llena de fotos de peces, un modelo escribió una
  especie de pez equivocada en 27 fotos sin la pista y en 7 con ella.
- El inicio de la pasada enumera las carpetas con datos (etiquetas fijas, álbumes, lugar, «Se quitará: …») y la
  pregunta de confirmación las menciona.
- Todo lo demás (ventana, campos, cambiar y quitar) está en
  [Editar etiquetas y datos de carpeta](06_Tag_Editor.md).

### Datos de lugar (GPS y OpenStreetMap)

| Ajuste | Efecto / recomendación |
|---|---|
| Usar GPS | Convierte las coordenadas GPS en nombres de lugar: lugar, región y país como etiquetas. **Envía las coordenadas a OpenStreetMap.** Desactivado = todo queda local. Las fotos con las coordenadas de relleno 0, 0 (algunas aplicaciones y mensajeros) cuentan como «sin GPS»: para ellas no se envía nada. |
| *antes de la IA / después de la IA* | **antes de la IA** (por defecto): Fotiqueta consulta primero OpenStreetMap y da el lugar a la IA como pista: puede nombrar con más precisión edificios, animales, plantas o platos y no debe nombrar nada solo porque encaje con el lugar. **después de la IA**: la IA solo describe lo que ve y no conoce el lugar. Las etiquetas de lugar son iguales en los dos casos. Se puede comparar con dos pasadas en modo comparación. |
| *(idioma de los nombres de lugar)* | Los nombres de lugar llegan en el **idioma de las etiquetas** («Oberösterreich» en alemán, «Upper Austria» en inglés, «Alta Austria» en español). Si cambia el idioma de las etiquetas, en una colección ya etiquetada aparecerán después las dos formas juntas; las etiquetas de lugar existentes se quedan como están. |
| Quitar prefijos | Separados por comas. Por defecto: «Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde», p. ej. «Parroquia San José» → «San José». Solo palabras completas al principio («Parroquial» se queda). |
| Desactivar tras errores seguidos | Protección si falla OpenStreetMap (0 = nunca). |

## Inicio, confirmación y resumen

**Antes de una pasada que escribe**, Fotiqueta pregunta, **solo** en la pasada normal; en el modo comparación y con «Solo
analizar» no se escribe nada y por eso no hay pregunta. Es breve a propósito: arriba en verde **«LA COPIA DE
SEGURIDAD ESTÁ ACTIVADA»**, debajo la **carpeta** (abreviada; la ruta completa aparece al pasar el ratón) y una lista con
marcas – **✓** activado, **–** desactivado: pasada de prueba (si está activa), nombres de lugares desde el GPS, buscar
también caras y mascotas, **todo lo que cambia contenido existente** (reemplazar etiquetas de IA y descripciones
anteriores, palabras no deseadas y sinónimos también en etiquetas existentes, reemplazar todas las etiquetas),
datos de carpeta (si hay), resumen de la pasada e índice de contenido, apagar el
ordenador (si está activo); las opciones de omitir solo si difieren del valor por
defecto. Después el **idioma de las etiquetas**. Si está activado **«Reemplazar TODAS las
etiquetas existentes»**, aparece además un recuadro rojo. Si una carpeta nueva aún tiene nombres de archivo poco limpios
(«(1)», espacios), aparece un **consejo** amarillo con el botón **«Primero limpiar carpeta»**. Botones: **Iniciar**
(preseleccionado), en su caso **Primero limpiar carpeta**, **Cancelar**.

Fotiqueta nunca empieza sin copia de seguridad. «Reemplazar TODAS las etiquetas existentes» solo empieza con carpeta de
copias, porque también quita sus propias etiquetas ([Escribir metadatos](08_Metadaten_schreiben.md)).

**Durante la pasada**, **▶ Iniciar** se convierte en **Pausa**: Fotiqueta se detiene antes de la siguiente foto (la
actual todavía se termina) y **▶ Continuar** sigue desde allí. Así se puede interrumpir una pasada larga en el portátil
para ahorrar batería o liberar un rato la tarjeta gráfica para otra cosa. La pausa no cuenta para el tiempo restante.
**■ Detener**, a su derecha, termina la pasada después de la foto actual, también desde la pausa; el registro y el
informe se guardan y todo lo escrito se puede deshacer como siempre. La pausa vale también para la búsqueda de caras y
mascotas al final de la pasada. Más: [Interfaz](03_Oberflaeche.md), «Iniciar, pausa y detener».

**Al final de cada pasada** aparece el resumen: duración, resultado (p. ej. «Actualizadas: 12, Omitidas: 3»), cómo se
puede deshacer la pasada, lugar y el nombre del informe. Lo que hay que hacer lo indican recuadros y etiquetas con los
colores de un semáforo:

| Color | Significado |
|---|---|
| 🔴 rojo | **Fotos con error** (de IA, de imagen o de escritura) o una **interrupción**; la lista con el motivo está al final de la salida. |
| 🟡 amarillo | **Revisar** (p. ej. pocas etiquetas, posiblemente desenfocada; sin los errores, que ya aparecen en rojo encima) y avisos de la **ortografía**. |
| 🟢 verde | **Terminado sin errores**: solo si no hubo errores ni nada que revisar y la pasada no se detuvo. |
| 🔵 azul | Información, p. ej. «Modo comparación – no se ha cambiado ninguna foto» o «Pasada detenida tras …»: detener no es una advertencia; solo pasa a amarillo o rojo si hay algo que revisar o hubo errores. Al cerrar el mensaje, la línea de estado de abajo vuelve a mostrar «Listo.»; si elige otra carpeta de imágenes, también se borran las cifras y la salida de la última pasada. |

Si hay fotos problemáticas, **«Ver fotos problemáticas (N)»** es el botón destacado; al lado, **Ver resumen** (ventana
«Resumen de la pasada» con justo esa pasada), **Ver índice** y **Aceptar**. Tras una pasada de comparación, **Abrir
comparación** abre la tabla comparativa; el resultado dice entonces p. ej. «Comparadas: 10 fotos». El mensaje queda
abierto hasta que pulse **Aceptar**, así que puede ver uno tras otro el resumen y el índice. Con errores o una
interrupción, el título aparece en rojo.

Si la IA da a una foto muy pocas etiquetas, Fotiqueta pregunta una vez más. Si sigue sin bastar y la foto aún no tenía
etiquetas de IA, la descripción y las etiquetas se escriben de todos modos y la foto aparece entre las fotos
problemáticas con «pocas etiquetas de IA».

Las fotos que la IA deja fuera (p. ej. totalmente desenfocadas o sin etiquetas útiles) reciben igualmente los **datos de
carpeta**: álbum, etiquetas fijas y lugar, solo que sin etiquetas de IA ni descripción. Siguen apareciendo en las fotos
problemáticas. El resumen final indica cuántas son («3 fotos sin etiquetas nuevas de IA recibieron los datos de
carpeta») y el resumen de la pasada muestra lo que se añadió.

## Resumen de la pasada e índice de contenido

Dos resúmenes responden a dos preguntas distintas:

| | Resumen de la pasada | Índice de contenido |
|---|---|---|
| **Pregunta** | ¿Qué hizo **esta pasada**? | ¿Qué hay **ahora** en mis fotos? |
| **Archivo** | Uno por pasada, junto al informe CSV (`_Tagging_Auswertung_<hora>.html`) | Uno por carpeta: `Fotiqueta_Inhaltsverzeichnis.html` (se sustituye) |
| **Origen** | El informe CSV de la pasada | Las propias fotos, también lo que se cambió después en el editor de etiquetas |
| **Contenido** | Resumen, fotos problemáticas, etiquetas y descripción de cada foto **antes / después** (lo nuevo en verde, lo quitado tachado en rojo) | Fotos, con/sin etiquetas, personas, mascotas, **fotos por álbum**, lugares, etiquetas más frecuentes, fotos sin etiquetas, cada foto por carpeta |
| **Abrir** | Botón **Ver resumen** en la barra de acciones y al final de la pasada | Botón **Índice** en la barra de acciones o **Ver índice** al final de la pasada, página «Álbumes», en el editor de etiquetas **Índice de contenido …** (lo crea de nuevo) |

Los dos son archivos HTML sencillos para cualquier navegador, sin scripts y con enlaces a las fotos que siguen
funcionando aunque la carpeta cambie de sitio. Las vistas previas solo se incluyen si usted quiere («con vistas
previas»; el archivo crece).

**Ventana «Resumen de la pasada»:** arriba se elige la pasada (todos los informes de la carpeta de imágenes, el más
reciente arriba). Debajo, el resumen con el indicador de fotos problemáticas (clic = mostrar solo esas) y las nuevas
etiquetas más frecuentes, contenido y lugares por separado. Filtros: Todas, Fotos problemáticas, modificadas, sin
cambios, omitidas, errores. A la izquierda las fotos por carpeta; a la derecha la vista previa, las etiquetas antes y
después como fichas y la descripción. Botones: **Abrir en el editor de etiquetas** (también Intro), **Abrir foto**
(también doble clic), **Mostrar en el Explorador**, **Abrir en el navegador** (escribe el archivo HTML, con vistas
previas si se desea, con indicación de progreso) y **Abrir informe CSV**. Tras una pasada de comparación la columna se
llama «Propuesta»: no se escribió nada.

**Limpiar:** los resúmenes de pasada antiguos se pueden borrar junto con los informes en «Limpiar carpeta › Limpiar
informes antiguos …» ([Limpiar carpeta](12_Ordner_bereinigen.md)); el índice de contenido nunca es «antiguo» y se
queda.

## Flujo de trabajo recomendado

1. **Cierre el gestor de fotos** (p. ej. digiKam). Inicie el servidor de IA (LM Studio: cargar el modelo, activar el
   servidor).
2. En Fotiqueta elija la carpeta de imágenes y el modelo (servidor de IA con **Elegir …**). La carpeta de copias viene predefinida
   (`Fotiqueta_Sicherung` en la carpeta de usuario); se cambia en «Técnica y sistema».
3. **Limpiar carpeta**, antes del primer etiquetado ([Limpiar carpeta](12_Ordner_bereinigen.md)).
4. **Dar buenas pistas:** datos de carpeta para las carpetas cuya ocasión, especie animal o lugar conoce; fotos
   sueltas en «Editar etiquetas». Los nombres de carpeta significativos («Atún Mediterráneo») también ayudan a la IA.
5. **Pasada de prueba en modo comparación**, p. ej. 50 fotos: no se cambia nada. Vea el resultado con *Ver resumen* o
   *Abrir comparación*.
6. Si encaja: **Pasada normal**, pasada de prueba con p. ej. 20 fotos; ahora sí se escribe.
7. Revise algunas muestras. Si todo encaja: pasada de prueba desactivada y etiquetar la carpeta entera. Si necesita el
   ordenador entretanto (o el portátil funciona con batería), pulse **Pausa** y más tarde **▶ Continuar**.
8. Revise el **resumen de la pasada** y las **fotos problemáticas**, corrija en el **editor de etiquetas**, ordene fotos
   en **álbumes**, confirme las sugerencias en **Asignar
   caras** y **Asignar animales** y pulse **Escribir en las fotos**.
9. En su gestor de fotos, **vuelva a leer los metadatos de los archivos** ([Su gestor de fotos](13_digiKam.md)).

> **Etiquetar fotos nuevas más adelante:** simplemente vuelva a ejecutarlo; «Omitir imágenes ya etiquetadas con este
> modelo de IA» deja fuera las fotos ya etiquetadas. Si solo quiere fotos totalmente vacías, active «Omitir todas las
> imágenes ya etiquetadas».

---
