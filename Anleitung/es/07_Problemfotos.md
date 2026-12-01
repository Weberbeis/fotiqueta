# Fotiqueta – Fotos problemáticas

*Parte 07 del manual · Versión: V26.12.01 · volver al [índice](00_Uebersicht.md)*

## Ventana «Fotos problemáticas»

La ventana reúne todas las fotos que conviene revisar, de **todas** las pasadas en la carpeta de imágenes, no solo de la
última. Se abre con **Fotos problemáticas** en la barra de acciones de «Etiquetar fotos» o con **Ver fotos problemáticas
(N)** en el resumen al final de una pasada.

Las pasadas de comparación también aportan hallazgos (junto a la fecha de la pasada pone entonces «(comparación)»). Una
pasada de comparación solo añade hallazgos; solo una pasada que escribe saca de la lista una foto ya arreglada. «Solo
analizar» no revisa las fotos y no aporta hallazgos.

| Zona | Contenido |
|---|---|
| Cabecera | «N fotos para revisar», momento del último hallazgo, casilla **Volver a mostrar las fotos revisadas**. |
| Filtro | Botones por motivo con número: **Todas**, **Errores**, **Omitidas sin IA** (demasiado oscura, demasiado clara, de un solo color, totalmente desenfocada), **Pocas etiquetas**, **Solo categorías principales**, **Desenfocadas**. Los motivos sin fotos aparecen en gris. |
| Fotos para revisar (izquierda) | Lista agrupada por motivo, con valor de nitidez y fecha de la pasada. |
| Vista previa (derecha) | La foto seleccionada con motivo, descripción, etiquetas y modelo. |

| Botón / tecla | Efecto |
|---|---|
| Abrir (doble clic) | Abrir la foto en el programa de imágenes predeterminado. |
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
| Omitida (muy pocas etiquetas de IA) | La IA encontró menos etiquetas útiles que el número mínimo; la foto no cambió. Etiquétela usted con **Editor de etiquetas** o vuelva a etiquetarla con otro modelo. |
| La IA casi solo nombra categorías principales | Apenas algo concreto incluso tras volver a preguntar («naturaleza, paisaje, vacaciones»). Complete en el editor de etiquetas. |
| Posiblemente desenfocada | Etiquetada igualmente; solo un aviso con el valor de nitidez; también aparece el desenfoque buscado (niebla, noche). |

Los hallazgos y las marcas «revisada» se guardan de forma permanente en `_Fotiqueta_Problemfotos.json` en la carpeta de
imágenes ([Revisar resultados y solución de problemas](14_Hilfe.md)); las fotos que ya no existen desaparecen solas.

---
