# Fotiqueta – Etiquetar fotos

*Parte 04 del manual · Versión: V26.12.01 · volver al [índice](00_Uebersicht.md)*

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
| **Solo analizar** | Solo cuenta qué fotos ya tienen etiquetas y escribe un informe. **No se cambia nada** y no hace falta servidor de IA. Si en «Técnica y sistema» está elegido **«Sin IA»**, es el único modo posible; los otros dos aparecen entonces en gris. |

Lo que no puede funcionar en el modo elegido aparece en gris, p. ej. el nombre fuera del modo comparación.

### Desarrollo

| Ajuste | Efecto / recomendación |
|---|---|
| Modo comparación: nombre (opcional) | Solo en modo comparación: añadido al nombre del modelo en el resumen de comparación. |
| Pasada de prueba: parar tras [N] imágenes procesadas | **Activada** con 3 imágenes en el primer inicio. Se cuentan las fotos realmente procesadas (en modo comparación, las analizadas); las omitidas no cuentan. Desactívela para la carpeta entera. |
| Apagar el ordenador al terminar | Para pasadas largas de noche. Vale **solo para la siguiente pasada** (no se guarda). Solo se apaga tras una pasada terminada con normalidad, no si usted pulsa *Detener*, con **2 minutos de aviso** y el botón **Cancelar apagado** (después aparece el resumen). El resultado y el informe quedan guardados; si OneDrive aún está subiendo, continúa en el siguiente inicio. |
| Línea «Las caras (no) se buscan · cambiar …» | Indica si se buscan las caras tras la última foto, según el modo. Se ajusta en la página «Caras» («cambiar …» lleva allí, [Caras y mascotas](05_Gesichter.md)). |

### ¿Qué imágenes omitir?

| Ajuste | Efecto / recomendación |
|---|---|
| **Omitir imágenes ya etiquetadas con este modelo de IA** | Por defecto: activado. Una pasada repetida con el mismo modelo solo da etiquetas distintas, no mejores. Con un modelo nuevo, las fotos se vuelven a etiquetar automáticamente ([IA y contexto, modelos, técnica](10_KI.md)). Desactívelo si sinónimos o reglas modificados deben aplicarse a fotos ya etiquetadas. |
| Omitir todas las imágenes ya etiquetadas (incl. digiKam) | Se omiten las fotos con etiquetas o descripción (también de otros programas); las personas solas no cuentan (lo dice la sugerencia de la casilla). Para añadir fotos nuevas. |
| Omitir todas las imágenes editadas por Fotiqueta | Para continuar tras una interrupción. |
| **Omitir sin IA fotos casi negras, blancas, monocolor o totalmente desenfocadas** | Por defecto: activado. Antes de la IA, cada foto pasa una breve comprobación técnica. Las tomas accidentales (p. ej. disparadas en el bolsillo, dedo delante del objetivo) no cambian, van a las fotos problemáticas y no cuentan como errores de IA. |
| **Avisar de imágenes posiblemente desenfocadas** + **límite** | Por defecto: activado, límite 180. Las fotos desenfocadas se etiquetan igualmente, pero aparecen en el informe y en las fotos problemáticas con su valor de nitidez. También puede avisarse de un desenfoque buscado (niebla, noche, fondo). Límite más alto = más avisos. |

Las fotos muy grandes (p. ej. de 200 megapíxeles de móviles nuevos) se procesan con normalidad; para ello se leen
reducidas.

### Etiquetas fijas y lugar por carpeta

Hay cosas que solo sabe quien hizo las fotos: qué se ve en las fotos de una carpeta («siluro», no «carpa»), con qué
ocasión se hicieron o dónde, si la cámara no tenía GPS. Para eso hay dos botones:

- **Etiquetas fijas y lugar …** abre un pequeño diálogo para una carpeta, rápido si solo quiere preparar una carpeta.
- **Editor de etiquetas …** abre el editor de etiquetas; allí están los mismos datos junto al árbol de carpetas y ve
  también las fotos ([Editor de etiquetas](06_Tag_Editor.md)).

| Campo | Efecto |
|---|---|
| Etiquetas fijas (con comas) | Van a **cada** foto de la carpeta, diga lo que diga la IA, como etiquetas suyas (no están en el registro de IA y «Reemplazar etiquetas de IA anteriores» no las quita). También a la lista de etiquetas de la jerarquía (TagsList) si la foto tiene una. Los sinónimos y las palabras no deseadas no se aplican a ellas: se escriben exactamente así. |
| Lugar / Región / País | Se escribe como un lugar determinado con OpenStreetMap (campos de lugar y etiquetas de lugar), **solo en fotos sin GPS**; las coordenadas reales tienen prioridad. No va a internet y por eso vale también con la búsqueda de lugar desactivada. |

- **Vale para la carpeta y todas sus subcarpetas**, también en pasadas posteriores. Una subcarpeta puede tener datos
  propios; en cada campo gana el dato más cercano (p. ej. etiquetas propias en la subcarpeta, lugar de la carpeta
  superior).
- **Ambas cosas van también a la IA como pista**: así tiende a escribir «siluro» en etiquetas y descripción. En una
  prueba con una carpeta llena de fotos de siluros, un modelo escribió «carpa» en 27 fotos sin la pista y en 7 con ella.
- En el diálogo solo vale lo que está en la lista de abajo: aplique primero lo introducido con **Guardar**. Al cerrar o
  al cambiar de carpeta con datos sin guardar, el diálogo pregunta. **Quitar los datos seleccionados** solo funciona si
  hay una entrada seleccionada en la lista.
- **Cambiar y quitar:** si saca una etiqueta fija de los datos (o quita los datos por completo), la **siguiente pasada**
  sobre esas fotos vuelve a quitar exactamente esa etiqueta, solo las etiquetas que vienen de forma demostrable de los
  datos; sus propias etiquetas se quedan. En el editor de etiquetas funciona al momento.
- Se guarda como un pequeño archivo `_Fotiqueta_Ordner.json` en la carpeta correspondiente
  ([Revisar resultados y solución de problemas](14_Hilfe.md)). El inicio de la pasada enumera las carpetas con datos y
  la pregunta de confirmación las menciona.
- Mejor nombre a las **personas** con el reconocimiento facial ([Caras y mascotas](05_Gesichter.md)) que como etiqueta
  fija. El nombre de la carpeta sigue yendo a la IA como pista: una carpeta «Max Molinero» puede leerse como nombre de
  persona.

### Datos de lugar (GPS y OpenStreetMap)

| Ajuste | Efecto / recomendación |
|---|---|
| Convertir coordenadas GPS en nombres de lugar | Lugar, región y país como etiquetas. **Envía las coordenadas a OpenStreetMap.** Desactivado = todo queda local. Las fotos con las coordenadas de relleno 0, 0 (algunas aplicaciones y mensajeros) cuentan como «sin GPS»: para ellas no se envía nada. |
| *(idioma de los nombres de lugar)* | Los nombres de lugar llegan en el **idioma de las etiquetas** («Oberösterreich» en alemán, «Upper Austria» en inglés, «Alta Austria» en español). Si cambia el idioma de las etiquetas, en una colección ya etiquetada aparecerán después las dos formas juntas; las etiquetas de lugar existentes se quedan como están. |
| Quitar prefijos | Separados por comas. Por defecto: «Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde», p. ej. «Parroquia San José» → «San José». Solo palabras completas al principio («Parroquial» se queda). |
| Desactivar tras errores seguidos | Protección si falla OpenStreetMap (0 = nunca). |

## Inicio, confirmación y resumen

**Antes de una pasada que escribe**, Fotiqueta pregunta, **solo** en la pasada normal; en el modo comparación y con «Solo
analizar» no se escribe nada y por eso no hay pregunta. Arriba indica en verde que la **copia de seguridad está activa**
y adónde se guarda; debajo, carpeta, modelo, **idioma de las etiquetas**, alcance (pasada de prueba o todo), búsqueda de
lugar, si después de etiquetar se buscan las **caras** y las **mascotas**, qué **etiquetas fijas y lugares** valen y si
está activado **«Reemplazar TODAS las etiquetas existentes»**. Si una carpeta nueva aún tiene nombres de archivo poco
limpios («(1)», espacios), aparece un **consejo** con el botón **«Primero limpiar carpeta»**. Botones: **Iniciar**
(preseleccionado), en su caso **Primero limpiar carpeta**, **Cancelar**.

Fotiqueta nunca empieza sin copia de seguridad. «Reemplazar TODAS las etiquetas existentes» solo empieza con carpeta de
copias, porque también quita sus propias etiquetas ([Escribir metadatos](08_Metadaten_schreiben.md)).

**Al final de cada pasada** aparece el resumen: duración, resultado (p. ej. «Actualizadas: 12, Omitidas: 3»), cuántas
fotos conviene revisar, cómo se puede deshacer la pasada, lugar, ortografía y el nombre del informe. Si hay fotos
problemáticas, **«Ver fotos problemáticas (N)»** es el botón destacado; al lado, **Abrir informe** y **Aceptar**. Con
errores o una interrupción, el título aparece en rojo.

## Flujo de trabajo recomendado

1. **Cierre el gestor de fotos** (p. ej. digiKam). Inicie el servidor de IA (LM Studio: cargar el modelo, activar el
   servidor).
2. En Fotiqueta elija la carpeta de imágenes y el modelo y pulse **Comprobar**. La carpeta de copias viene predefinida
   (`Fotiqueta_Sicherung` en la carpeta de usuario); se cambia en «Técnica y sistema».
3. **Limpiar carpeta**, antes del primer etiquetado ([Limpiar carpeta](12_Ordner_bereinigen.md)).
4. **Dar buenas pistas:** etiquetas fijas y lugar para carpetas cuya ocasión, especie animal o lugar conoce; fotos
   sueltas en el editor de etiquetas. Los nombres de carpeta significativos («Siluro Danubio») también ayudan a la IA.
5. **Pasada de prueba en modo comparación**, p. ej. 50 fotos: no se cambia nada. Vea el resultado con *Abrir informe* o
   *Abrir comparación*.
6. Si encaja: **Pasada normal**, pasada de prueba con p. ej. 20 fotos; ahora sí se escribe.
7. Revise algunas muestras. Si todo encaja: pasada de prueba desactivada y etiquetar la carpeta entera.
8. Revise las **fotos problemáticas**, corrija en el **editor de etiquetas**, confirme las sugerencias en **Asignar
   caras** y **Asignar animales** y pulse **Escribir en las fotos**.
9. En su gestor de fotos, **vuelva a leer los metadatos de los archivos** ([digiKam y otros programas de fotos](13_digiKam.md)).

> **Etiquetar fotos nuevas más adelante:** simplemente vuelva a ejecutarlo; «Omitir imágenes ya etiquetadas con este
> modelo de IA» deja fuera las fotos ya etiquetadas. Si solo quiere fotos totalmente vacías, active «Omitir todas las
> imágenes ya etiquetadas».

---
