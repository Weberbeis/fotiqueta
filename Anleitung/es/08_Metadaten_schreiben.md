# Fotiqueta – Escribir metadatos

*Parte 08 del manual · volver al [índice](00_Uebersicht.md)*

## Subpestaña «Metadatos»

En «Etiquetar fotos › Metadatos» se fija **qué** se escribe en las fotos y cómo se trata lo que ya contienen.

| Marco | Ajuste | Efecto / recomendación |
|---|---|---|
| Metadatos existentes | Reemplazar etiquetas de IA anteriores en vez de acumularlas | En una pasada nueva solo se cambian las etiquetas de IA anteriores; las suyas se quedan. **Recomendación: activado.** |
| | Reemplazar descripciones escritas por Fotiqueta | Para cambiar a un modelo mejor ([IA y contexto, modelos, técnica](10_KI.md)). Las descripciones propias o cambiadas en otro programa se quedan siempre. |
| | Reconocer etiquetas de IA antiguas de informes CSV anteriores | Para fotos etiquetadas antes de que existiera el registro de IA. |
| | Carpetas copiadas: tratar contenido anterior de Fotiqueta como contenido de IA | Por defecto: activado. Si una foto lleva la marca de Fotiqueta pero en la carpeta no hay registro de IA (p. ej. una copia), las etiquetas de contenido existentes y una descripción escrita antes cuentan como contenido de IA anterior y se reemplazan. Las etiquetas propias añadidas después de aquella pasada también se reemplazarían; la copia de seguridad lo cubre. Las personas se quedan siempre. |
| Archivo, norma e informe | Acortar los valores IPTC según la norma (XMP conserva el texto completo) | IPTC solo permite longitudes limitadas. |
| | Guardar informe CSV en la carpeta de imágenes | `_Tagging_Auswertung_FECHA.csv`, en modo comparación `_Tagging_Vergleich_FECHA.csv` ([Revisar resultados y solución de problemas](14_Hilfe.md)). |
| Reemplazar todas las etiquetas existentes | **Reemplazar TODAS las etiquetas existentes (también las propias)** | Por defecto: desactivado. **Atención:** todas las etiquetas de contenido de una foto se reemplazan por las nuevas etiquetas de IA, también las puestas por usted y la jerarquía de etiquetas (TagsList, Lightroom). Solo se quedan las **personas**, los **nombres de mascotas** («Haustiere/…»), las **etiquetas de lugar** (lugar, región, país, rama «Orte/…») y las **etiquetas protegidas** (lista de protección); las etiquetas fijas por carpeta vuelven a añadirse. Solo con carpeta de copias; ver abajo. |
| Jerarquía de etiquetas | Añadir también las etiquetas de IA a la jerarquía | Los campos de jerarquía TagsList (lo lee p. ej. digiKam) y HierarchicalSubject (lo lee p. ej. Lightroom). Solo en fotos que ya tienen una jerarquía de etiquetas. |
| | Etiqueta padre | Las etiquetas de IA aparecen debajo en la jerarquía, p. ej. «KI-Tags/perro»: fáciles de encontrar y de borrar juntas. |
| | Usar la jerarquía de etiquetas existente | En vez de «KI-Tags/perro», una ruta existente como «Animales/perro». |

La fecha de toma y la fecha de modificación de los archivos **siempre** se conservan, y las fotos sin cambios nunca se
reescriben (ahorra trabajo al NAS y al almacenamiento en la nube); no hay ningún ajuste para ello.

**Única excepción – Nextcloud:** el cliente de Nextcloud solo sube un archivo modificado si ha cambiado su tamaño o su
fecha de modificación. Si una foto conserva el mismo tamaño después de escribir (p. ej. una etiqueta cambiada por otra
de la misma longitud), Fotiqueta desplaza por eso la fecha de modificación **un segundo** en las carpetas que sincroniza
el cliente de Nextcloud, alternando hacia delante y hacia atrás, de modo que siempre se queda en la fecha original. La
fecha de toma dentro de la foto no cambia nunca.

Las personas se editan en «Caras»; después de escribir, vuelva a leer los metadatos en su gestor de fotos
([Su gestor de fotos](13_digiKam.md)).

### Qué se escribe

| Contenido | Campos |
|---|---|
| Etiquetas | XMP `dc:Subject`, IPTC `Keywords`; según la foto y el ajuste, también los campos de jerarquía `TagsList` (digiKam, con etiqueta padre) y `HierarchicalSubject` (Lightroom) |
| Descripción | XMP `dc:Description`, IPTC `Caption-Abstract`, solo donde aún no hay una descripción propia |
| Lugar | Ciudad, región y país XMP/IPTC junto con las etiquetas de lugar (Fotiqueta nunca cambia las coordenadas GPS) |
| Marca | «ExifTool (Fotiqueta)» en el historial de edición (XMP); así reconoce Fotiqueta más tarde sus propias fotos; se pone solo una vez |

## Reemplazar todas las etiquetas

Pensado para colecciones cuyas etiquetas antiguas (también de otros programas) ya no son correctas. Lo mejor es proceder
así:

1. Añada antes a la **lista de protección** las etiquetas que la IA no puede ver (ocasiones como «fiesta de empresa»,
   «viaje de trabajo», asociaciones) ([Palabras clave y bibliotecas](09_Schlagwoerter.md)); si no, desaparecen.
2. Elija una **copia** de una carpeta pequeña y active la casilla.
3. Ejecútelo en **modo comparación**: el informe muestra lo que desaparecería y lo que se añadiría. Las fotos no
   cambian.
4. En «Pasada», desactive **«Omitir imágenes ya etiquetadas con este modelo de IA»** y **«Omitir todas las imágenes ya
   etiquetadas»**; si no, las fotos ya etiquetadas ni se procesan.
5. Después inicie la **pasada normal**. Sin **carpeta de copias**, la casilla aparece en gris y la pasada no empieza:
   solo así se puede deshacer la pasada entera en «Copias de seguridad». La pregunta de confirmación menciona la casilla
   expresamente.
6. Después, **vuelva a leer los metadatos** en su gestor de fotos (digiKam: «Volver a leer los metadatos de los
   archivos»); si no, seguirá mostrando las etiquetas antiguas de su base de datos.

Mientras la casilla esté activada, las etiquetas existentes **no** van a la IA como contexto (si no, repetiría las
erróneas). También desaparecen las etiquetas que haya puesto antes en el editor de etiquetas, salvo la lista de
protección y las etiquetas fijas por carpeta. Las descripciones no se reemplazan: para eso está la casilla «Reemplazar
descripciones escritas por Fotiqueta». Si el resultado no encaja, la pasada se puede deshacer en «Copias de seguridad».

---
