# Fotiqueta – Editor de etiquetas

*Parte 06 del manual · Versión: V26.12.08 · volver al [índice](00_Uebersicht.md)*

## Página «Editor de etiquetas» y ventana «Editor de etiquetas»

Con el editor de etiquetas edita a mano las etiquetas de **muchas fotos a la vez**: reemplazar una etiqueta errónea en
todas las fotos de una carpeta, añadir una que falta, corregir el lugar. Es el complemento rápido de la IA: lo que la IA
no puede saber (ocasión, especie animal, lugar sin GPS) lo indica usted aquí, o corrige después lo que reconoció mal.

**Caso típico:** 81 fotos «talar árbol»; la IA escribió en todas «talar árbol», pero era un tilo; en 5 fotos el GPS
impreciso del móvil dio un pueblo vecino. En el editor de etiquetas: seleccionar todas las fotos, reemplazar «talar
árbol» → «talar tilo», seleccionar las 5 fotos, elegir el lugar de la lista y escribir: un minuto en vez de 86 cambios
sueltos.

La página **«Editor de etiquetas»** de la barra lateral (en «Flujo de trabajo») explica el procedimiento en tres pasos y
abre con **Abrir el editor de etiquetas** la ventana para la **carpeta de imágenes** de arriba. Debajo está el botón
**Etiquetas fijas y lugar …** (ver abajo).

## Estructura de la ventana

| Zona | Contenido |
|---|---|
| Cabecera | La ruta completa de la carpeta («¿dónde estoy?»), **Mostrar en el Explorador**, **Abrir otra carpeta …**, **Cerrar**. |
| Carpetas (izquierda) | El árbol de carpetas bajo la carpeta elegida. Las carpetas con etiquetas fijas y lugar llevan un «●». Debajo, **Etiquetas fijas y lugar por carpeta**. |
| Fotos (centro, la parte más grande) | Todas las fotos de la carpeta como miniaturas, si lo desea **con subcarpetas**. Tamaño **Pequeño / Mediano / Grande** (se recuerda). Las fotos con cambios aún sin escribir tienen un **marco verde**. |
| Editar (derecha) | Vista previa de la foto seleccionada (con personas y aviso de GPS), **Etiquetas de la selección**, **Descripción**, **Lugar de la selección** y abajo **Descartar** / **Escribir en las fotos seleccionadas (N)**. |

Los separadores entre las zonas se pueden mover; el espacio adicional (p. ej. maximizada) va a las fotos. Una carpeta
grande se lee en segundo plano y la ventana sigue respondiendo.

**Seleccionar:** clic = una foto, Ctrl+clic = añadir/quitar, Mayús+clic = intervalo, **trazar un marco** = varias,
**Ctrl+A** = todas, **Esc** = quitar selección y filtro. Un **doble clic** en una miniatura o en la vista previa abre la
vista grande (←/→ para pasar, Esc cierra).

## Etiquetas de la selección

La lista muestra todas las etiquetas de las fotos seleccionadas con su número («siluro – 12 de 30»). Las etiquetas
recién añadidas aparecen en **verde**, las marcadas para quitar en **rojo**, las personas en **gris** (esas se editan en
[Caras](05_Gesichter.md)) y las etiquetas protegidas en **negrita**. Los nombres de mascotas («Haustiere/Bello») aparecen
aquí como etiquetas normales y se pueden corregir, aunque es mejor hacerlo en [Mascotas](05_Gesichter.md), porque allí
Fotiqueta aprende. Si añade aquí un nombre de mascota ya existente a más fotos, también va allí bajo «Haustiere/…».

| Acción | Efecto |
|---|---|
| Etiqueta: … **Añadir** | Añade la etiqueta a todas las fotos seleccionadas. Varias etiquetas, con comas. Al escribir, la lista propone etiquetas de la carpeta y del vocabulario. Un clic en una etiqueta de la lista la pasa al campo. |
| **Quitar (Supr)** | Quita las etiquetas seleccionadas de todas las fotos seleccionadas. |
| **Reemplazar …** | Reemplaza exactamente una etiqueta seleccionada en todas las fotos seleccionadas que la llevan, también solo la grafía («siluro» → «Siluro»). La etiqueta mantiene su lugar en la jerarquía de etiquetas. |
| **Fotos con esta etiqueta** (o doble clic en la etiqueta) | Muestra y selecciona solo las fotos con esa etiqueta. Esc vuelve a mostrar todas. |
| Clic derecho → **Proteger etiqueta** / **Quitar protección** | Añade la etiqueta a la biblioteca de etiquetas protegidas (`Etiquetas_protegidas.txt` en la carpeta del idioma de las etiquetas) o la quita. Las etiquetas protegidas nunca desaparecen al reemplazar (ver [Palabras clave y bibliotecas](09_Schlagwoerter.md)); funciona mientras **Lista de protección activa** esté marcada en «Etiquetar fotos › Palabras clave». |

## Descripción y lugar

**Descripción (solo con una foto):** si hay exactamente una foto seleccionada, su descripción se puede cambiar
directamente. Los saltos de línea se convierten en espacios al escribir: la descripción queda en la foto en una sola
línea.

**Lugar de la selección:** lugar, región y país como listas desplegables con número («Pueblo Ejemplo (76)»); si las fotos
seleccionadas tienen valores distintos, una línea debajo los enumera todos. La última entrada **«✎ escribir …»** admite un
nombre nuevo. **Aplicar lugar (cambiar también las etiquetas de lugar)** pone el lugar en las fotos seleccionadas y
cambia también las etiquetas de lugar (fuera el nombre antiguo, dentro el nuevo). Mientras un lugar cambiado no se haya aplicado, el botón está azul; si
no, **Escribir en las fotos seleccionadas** lo aplica por sí mismo. «(distintos)» deja el valor de cada
foto como está. Las **coordenadas GPS no cambian**: por eso, una pasada posterior con búsqueda de lugar puede volver a
determinar desde el GPS un lugar corregido aquí.

## Etiquetas fijas y lugar por carpeta

Para una carpeta (y todas sus subcarpetas) usted fija lo que va a **cada** foto: **etiquetas fijas** (p. ej. «siluro»,
«confirmación») y el **lugar de la toma para fotos sin GPS**. Lo mismo se puede hacer en la ventana principal con
**Etiquetas fijas y lugar …** (páginas «Editor de etiquetas» y «Etiquetar fotos»).

- **Guardar datos** crea en la carpeta el archivo `_Fotiqueta_Ordner.json`. Vale en **cada pasada posterior**: las
  etiquetas fijas van a cada foto, el lugar a las fotos sin GPS (los datos GPS reales tienen prioridad) y ambas cosas van
  a la IA como pista. Un dato de una subcarpeta tiene allí prioridad sobre el de la carpeta superior.
- **En todas las fotos …** marca las etiquetas fijas para todas las fotos mostradas y el lugar solo para las que no
  tienen GPS; se escribe solo con «Escribir en las fotos seleccionadas».
- Las etiquetas fijas cuentan en la foto como **etiquetas suyas**: «Reemplazar etiquetas de IA anteriores» no las
  quita. Si cambia o borra el dato, la **siguiente pasada** sobre esas fotos vuelve a quitar las etiquetas fijas que una
  **pasada** escribió a partir de los datos (sus demás etiquetas propias se quedan). Lo que haya escrito aquí, en el
  editor de etiquetas, con «En todas las fotos …» cuenta en cambio como etiqueta suya y se queda; quítelo aquí si hace
  falta (Quitar).
- Mejor añada las personas con [Caras](05_Gesichter.md) que como etiqueta fija.

> **Por qué ayuda tanto:** la IA no puede ver muchas cosas, por ejemplo de qué especie de pez se trata. En la prueba, un
> modelo escribió la especie equivocada «carpa» 27 veces cuando el nombre de la carpeta no la mencionaba, y solo 7 veces
> con un nombre de carpeta significativo. Como etiqueta fija, la especie correcta está con seguridad en cada foto. Unas
> pocas buenas pistas antes de la pasada de IA ahorran mucho trabajo posterior.

## Escribir

Todos los cambios quedan primero solo **marcados**. Solo **Escribir en las fotos seleccionadas (N)** (verde oscuro en
cuanto hay algo pendiente) los traslada a las fotos seleccionadas; una pregunta muestra qué cambia en cada foto.

- **Siempre con copia de seguridad**: la pasada aparece en «Copias de seguridad» con el tipo «Editor de etiquetas» y se
  puede deshacer allí ([Copias de seguridad y deshacer](11_Sicherungen.md)).
- Se escribe de forma coherente en todos los campos de etiquetas (Subject, palabras clave IPTC, campos de jerarquía
  TagsList y Lightroom); las etiquetas nuevas van a su lugar en la jerarquía existente. Las personas y el GPS no se
  tocan.
- En las fotos cuyas etiquetas haya cambiado aquí, **todas las etiquetas cuentan después como suyas**: una pasada de IA
  posterior con «Reemplazar etiquetas de IA anteriores» no las vuelve a quitar.
- La escritura se hace en la ventana principal (progreso en el registro de «Etiquetar fotos»); la ventana principal
  pasa al frente, también al cerrar el editor de etiquetas.
- **Descartar** olvida todos los cambios sin escribir. Al cambiar de carpeta o cerrar con cambios pendientes, la
  ventana pregunta.
- **Después, vuelva a leer los metadatos en el gestor de fotos**; si no, seguirá mostrando el estado antiguo
  ([Su gestor de fotos](13_digiKam.md)).
- El editor de etiquetas se abre aunque en otras páginas haya ajustes de IA no válidos: no necesita IA.

> **Consejo:** antes de la pasada de IA, indique unas pocas buenas etiquetas: para toda la carpeta con etiquetas fijas y
> para fotos sueltas en el editor de etiquetas. Con el «contexto» activado (por defecto), la IA las usa y describe con
> más precisión. Excepción: con «Reemplazar TODAS las etiquetas existentes» no va contexto a la IA y las etiquetas
> indicadas desaparecen, salvo las protegidas y las fijas.
