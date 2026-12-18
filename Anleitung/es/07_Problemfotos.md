# Fotiqueta – Fotos problemáticas

*Parte 07 del manual · volver al [índice](00_Uebersicht.md)*

## Ventana «Fotos problemáticas»

La ventana reúne todas las fotos que conviene revisar, de **todas** las pasadas en la carpeta de imágenes, no solo de la
última. Se abre con **Fotos problemáticas** en la barra de acciones de «Etiquetar fotos» o con **Ver fotos problemáticas
(N)** en el resumen al final de una pasada.

Las pasadas de comparación también aportan hallazgos (debajo de la foto aparece entonces una etiqueta azul «Modo
comparación – la foto no se ha modificado»). Una
pasada de comparación solo añade hallazgos; solo una pasada que escribe saca de la lista una foto ya arreglada. «Solo
analizar» no revisa las fotos y no aporta hallazgos.

| Zona | Contenido |
|---|---|
| Cabecera | «N fotos para revisar», momento del último hallazgo, casilla **Volver a mostrar las fotos revisadas**. |
| Filtro | Botones por motivo con número: **Todas**, **Errores**, **Omitidas sin IA** (demasiado oscura, demasiado clara, de un solo color, totalmente desenfocada), **Pocas etiquetas**, **Solo categorías principales**, **Desenfocadas**. Los motivos sin fotos aparecen en gris. |
| Fotos para revisar (izquierda) | Agrupadas por motivo; debajo, las carpetas en forma de árbol con el icono azul de carpeta y, dentro, solo el nombre del archivo. Los niveles con una sola subcarpeta se agrupan (p. ej. `2026\11` y debajo 23, 26, 27). Columna **Pasada del** con la fecha del hallazgo. Si las líneas son más anchas que la lista, aparece abajo una barra de desplazamiento horizontal. |
| Vista previa (derecha) | La foto seleccionada; debajo, etiquetas de color (ver más abajo) y luego nombre del archivo, descripción, etiquetas y modelo. |

| Botón / tecla | Efecto |
|---|---|
| Abrir (doble clic en la lista o en la vista previa) | Abrir la foto en el programa de imágenes predeterminado. |
| Mostrar en el Explorador | Abrir la carpeta y seleccionar la foto en ella. |
| Volver a etiquetar | Volver a etiquetar solo las fotos seleccionadas, aunque ya estén etiquetadas (con copia de seguridad e informe propio; en «Copias de seguridad» con el tipo «Volver a etiquetar fotos problemáticas»). No es posible con la IA desactivada. |
| Editor de etiquetas | Abre el editor de etiquetas para la carpeta de la foto seleccionada, con la foto ya seleccionada. Así añade a mano enseguida las etiquetas que faltan (p. ej. con «Pocas etiquetas») en vez de volver a etiquetar ([Editor de etiquetas](06_Tag_Editor.md)). |
| Marcar como revisada (barra espaciadora) | La foto deja de aparecer. Con «Volver a mostrar las fotos revisadas» aparecen en gris con «✓ revisada». |
| A la papelera (Supr) | Tras una pregunta, a la papelera de Windows (se puede recuperar). |
| Volver a leer, Cerrar (Esc) | |
| Ctrl/Mayús+clic | Seleccionar varias fotos. |

| Motivo | Significado y qué hacer |
|---|---|
| Error de IA / error de imagen / error al escribir | La IA no respondió de forma utilizable o la imagen no se pudo leer o escribir. Suele ayudar **Volver a etiquetar**; si el error persiste, vea [Solución de problemas](14_Hilfe.md). |
| Omitida (demasiado oscura / demasiado clara / de un solo color / totalmente desenfocada) | Omitida sin IA; casi siempre tomas accidentales. Revísela y márquela como revisada o envíela a la papelera. |
| Omitida (muy pocas etiquetas de IA) | La IA encontró menos etiquetas útiles que el número mínimo, también tras preguntar otra vez; la foto no cambió porque ya tenía etiquetas de IA o porque no quedó ninguna. Etiquétela usted con **Editor de etiquetas** o vuelva a etiquetarla con otro modelo. |
| La IA casi solo nombra categorías principales | Apenas algo concreto incluso tras volver a preguntar («naturaleza, paisaje, vacaciones»). Complete en el editor de etiquetas. |
| Posiblemente desenfocada | Etiquetada igualmente; solo un aviso con el valor de nitidez; también aparece el desenfoque buscado (niebla, noche). |

### Las etiquetas debajo de la foto (semáforo)

| Etiqueta | Significado |
|---|---|
| 🔴 roja | El **motivo** por el que la foto está en la lista, igual que el grupo de la izquierda, p. ej. «Omitida (pocas etiquetas de IA: 2, mínimo 3)». Si el motivo es la propia nitidez, se añade el valor medido: «posiblemente desenfocada – Nitidez: 64 (límite 180)». |
| 🟡 amarilla | Un **punto débil más**: la nitidez está por debajo del límite aunque la foto esté en la lista por otro motivo. |
| 🟢 verde | La nitidez es correcta («suficientemente nítida»). Sin valor medido no hay etiqueta de nitidez. |
| 🔵 azul | Solo información: el hallazgo procede de una pasada de comparación; la foto no se ha modificado. |

**Tamaño de la ventana:** Si estrecha la ventana, la lista y la vista previa se reducen a la vez y la foto se hace más
pequeña. La ventana no se puede estrechar más que la barra de botones. Puede mover el separador entre la lista y la
vista previa; la proporción se mantiene después.

Los hallazgos y las marcas «revisada» se guardan de forma permanente en `_Fotiqueta_Problemfotos.json` en la carpeta de
imágenes ([Revisar resultados y solución de problemas](14_Hilfe.md)); las fotos que ya no existen desaparecen solas.

---
